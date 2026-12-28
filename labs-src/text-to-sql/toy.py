"""「用大白话查数据库」一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/text-to-sql/toy.py
  → 用 Python 自带的 SQLite 真的执行每一条查询，把结果填进 article.src.md，写出 src/content/blog/text-to-sql.md
  → 写出 toy.json，并把同一份数据写进实验页 /*TOY*/…/*END*/ 之间
模型写的查询是为这一讲安排好的（示意）；表、执行结果、报错文字、token 数都是真的跑出来的。
"""
import json, math, os, pathlib, re, sqlite3, subprocess, tempfile
from data import *
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLUG = 'text-to-sql'

# ———— 第一部分：真的执行 ————
db = make()
def run(q, c=db):
    try: return {'rows': [list(r) for r in c.execute(q).fetchall()]}
    except sqlite3.Error as e: return {'error': str(e)}
def one(q, c=db): return run(q, c)['rows'][0][0]
R = {k: run(q) for k, q in Q.items()}
V = {k: (v['rows'][0][0] if 'rows' in v else None) for k, v in R.items()}
assert (V['raw'], V['good'], V['join'], V['joinpaid']) == (280, 200, 560, 400)
assert V['distinct'] == V['city'] == V['notref'] == V['items'] == V['rewrite'] == 200 and V['null'] is None and V['cross'] == 1960
assert R['pre']['rows'] == [[200, 5]] and R['count']['rows'] == [[7, 4]]
N_ITEMS = {o[0]: sum(1 for i in ITEMS if i[0] == o[0]) for o in ORDERS}
assert all(sum(i[2] for i in ITEMS if i[0] == o[0]) == o[3] for o in ORDERS)      # 明细的价钱加起来等于订单金额
# 再来一张已付款、但还没录明细的订单：普通 JOIN 把它整张丢掉，LEFT JOIN 留得住
bare = make(ORDERS + [EXTRA_B[0]], ITEMS)
LJ = [one(q, bare) for q in (Q['good'], Q['pre'], Q['pre'].replace('\nJOIN', '\nLEFT JOIN'))]; assert LJ == [260, 200, 260]
AMT = {o[0]: o[3] for o in ORDERS}; PAID = [o[0] for o in ORDERS if o[4] == 'paid']
# 只读打开同一个数据库文件，再试着删
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, 'shop.db'); make(path=p).close()
    ro = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
    RO_ERR = run('DELETE FROM orders;', ro)['error']; assert one(Q['good'], ro) == 200
    ro.close()

# ———— 第二部分：模型看见的东西，和它占多少 token ————
def toks(xs):
    r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps(xs), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)
P_BASE = '数据库里有两张表：orders、order_items。'
P_COLS = DDL
P_ROWS = ('orders 的前 3 行：\n' + '\n'.join('  ' + ' | '.join(map(str, r)) for r in ORDERS[:3]) +
          '\norder_items 的前 3 行：\n' + '\n'.join('  ' + ' | '.join(map(str, r)) for r in ITEMS[:3]))
P_DEF = '口径：「卖了多少」只算已付款的订单，把订单金额加起来；已退款的、还没付款的都不算。'
P_GRAIN = 'orders 一行是一张订单；order_items 一行是订单里的一样商品。'
def prompt(c, s, d): return '\n'.join([P_BASE] + ([P_COLS] if c else []) + ([P_ROWS] if s else []) + ([P_DEF] if d else []))
COMBO = {}
for m in range(8):
    c, s, d = bool(m & 1), bool(m & 2), bool(m & 4)
    if not c: q = Q['err'] if not d else ("SELECT SUM(total) FROM orders WHERE state = '%s';" % ('paid' if s else '已付款'))
    elif not d: q = Q['raw']
    else: q = Q['good'] if s else Q['null']
    COMBO[m] = {'c': c, 's': s, 'd': d, 'q': q, 'res': run(q), 'prompt': prompt(c, s, d)}
for (m, x), t in zip(COMBO.items(), toks([x['prompt'] for x in COMBO.values()])): x['tok'] = t
T_BASE, T_COLS, T_ROWS, T_DEF, T_GRAIN = toks([P_BASE, P_COLS, P_ROWS, P_DEF, P_GRAIN])
ROWTOK = sum(toks([' | '.join(map(str, r)) + '\n' for r in ORDERS])) / len(ORDERS)
BIG_O, BIG_I, SPEED = 100_000, 300_000, 10_000_000
BIG_TOK = BIG_O * ROWTOK
CROSS_ROWS = BIG_O * BIG_I; CROSS_S = CROSS_ROWS / SPEED
MANY = 500; MANY_TOK = COMBO[7]['tok'] / 2 * MANY

# ———— 第三部分：三道自查 ————
F_O, F_J = 'FROM orders AS o', JOIN
CHK = [  # 名字、FROM、WHERE、求和的写法、对不对
    ('raw', '直接加', F_O, '', 'SUM(o.amount)'),
    ('join', '连明细', F_J, '', 'SUM(o.amount)'),
    ('joinpaid', '连明细，去退款', F_J, "o.status = 'paid'", 'SUM(o.amount)'),
    ('distinct', '连明细，DISTINCT', F_J, "o.status = 'paid'", 'SUM(DISTINCT o.amount)'),
    ('city', '只看上海', F_O, "o.city = '上海'", 'SUM(o.amount)'),
    ('good', '去退款', F_O, "o.status = 'paid'", 'SUM(o.amount)'),
]
CHECKS = {}
for key, name, frm, wh, agg in CHK:
    w = f' WHERE {wh}' if wh else ''
    val = one(f'SELECT {agg} {frm}{w}'); assert val == V[key], key
    n, nd = run(f'SELECT COUNT(*), COUNT(DISTINCT o.id) {frm}{w}')['rows'][0]
    other = one(f'SELECT SUM(i.price) {F_J}{w}')
    split = run(f'SELECT o.status, {agg} {frm}{w} GROUP BY o.status')['rows']
    assert sum(v for _, v in split) == val
    CHECKS[key] = {'name': name, 'val': val, 'n': n, 'nd': nd, 'other': other, 'split': split,
                   'c1': n == nd, 'c2': val == other, 'c3': all(s == 'paid' for s, _ in split)}
assert [(c['c1'], c['c2'], c['c3']) for c in CHECKS.values()] == [(True, True, False), (False, False, False), (False, False, True), (False, True, True), (True, True, True), (True, True, True)]

# ———— 第四部分：三份数据上比结果 ————
DATAS = [('原来的 4 张', None), ('多一张：北京 60 已付款', EXTRA_B), ('多一张：上海 30 待付款', EXTRA_C)]
EV = [('rewrite', '换个写法'), ('city', '只看上海'), ('distinct', '连明细，DISTINCT'), ('notref', '只排除退款')]
EVAL = []; GOLD = []
for _, ex in DATAS:
    c = make(ORDERS + ([ex[0]] if ex else []), ITEMS + ([ex[1]] if ex else []))
    GOLD.append(one(Q['good'], c)); EVAL.append([one(Q[k], c) for k, _ in EV])
assert GOLD == [200, 260, 200] and EVAL == [[200] * 4, [260, 200, 200, 260], [200, 230, 200, 230]], EVAL
# 只加一张订单，三条错的能不能同时露馅：把金额 1–300、两个城市、三种状态全试一遍
best = 0
for a in range(1, 301):
    for city in ('上海', '北京'):
        for st in ('paid', 'refunded', 'pending'):
            am = [(o[3], o[2], o[4]) for o in ORDERS] + [(a, city, st)]
            g = sum(x for x, _, s in am if s == 'paid')
            w = [sum(x for x, c, _ in am if c == '上海'), sum({x for x, _, s in am if s == 'paid'}), sum(x for x, _, s in am if s != 'refunded')]
            best = max(best, sum(v != g for v in w))
assert best == 2

# ———— 文中用到的数字 ————
f0 = lambda v: f'{v:,.0f}'
fx = lambda v: '是空的' if v is None else str(v)
def cn(v): return f'{v/10000:g}' + ' 万'
wrong1 = {**N_ITEMS, 1: 1}
N = {**{'v_' + k: str(v) for k, v in V.items() if v is not None},
     'err_total': R['err']['error'], 'ro_err': RO_ERR, 'ddl': DDL, 'p_rows': P_ROWS, 'p_def': P_DEF, 'p_grain': P_GRAIN, 'p_base': P_BASE,
     'q_pre': Q['pre'], 'lj_good': str(LJ[0]), 'lj_pre': str(LJ[1]), 'lj_left': str(LJ[2]),
     't_base': str(COMBO[0]['tok']), 't_c': str(COMBO[1]['tok']), 't_cs': str(COMBO[3]['tok']), 't_all': str(COMBO[7]['tok']), 't_def': str(COMBO[7]['tok'] - COMBO[3]['tok']),
     'rowtok': f'{ROWTOK:g}', 'bigtok': cn(BIG_TOK), 'crossrows': '3 \\times 10^{10}', 'cross_s': f0(CROSS_S), 'cross_min': f0(CROSS_S / 60),
     'manytok': f0(MANY_TOK), 't_tabs': str(MANY), 'pertab': f'{COMBO[7]["tok"]/2:g}',
     'v_one': str(sum(AMT[i] * wrong1[i] for i in AMT)),
     'over': str(V['join'] - V['raw'])}
assert CROSS_ROWS == 3 * 10**10

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None, op=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '') + (f' opacity="{op}"' if op else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def line(x1, y1, x2, y2, col, w=1.6, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def cell(x, y, w, h, col, dash=None, fill=.16, sw=1.6, rx=5):   # 浅底色加同色边框：深浅两色下字都看得清
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'style="fill:var(--{col});fill-opacity:{fill};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>')
def mark(x, y, ok):   # 勾和叉用线画，不靠字体
    if ok: return f'<path d="M{x-6:.1f} {y:.1f} L{x-1.5:.1f} {y+5:.1f} L{x+7:.1f} {y-6:.1f}" {S_("ok", 2.4)}/>'
    return f'<path d="M{x-5:.1f} {y-5:.1f} L{x+5:.1f} {y+5:.1f} M{x+5:.1f} {y-5:.1f} L{x-5:.1f} {y+5:.1f}" {S_("warn", 2.4)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：检索交回 3 行；查询把每一行都过一遍
b = text(8, 24, '检索：交回最像的 3 行', 'fg', 16, weight=600)
for i, o in enumerate(ORDERS):
    seen = i < 3; x = 8 + i * 86 if seen else 394
    b += cell(x, 38, 78, 40, 'accent' if seen else 'line', None if seen else '4 4', .16 if seen else 0)
    b += text(x + 39, 64, f'{o[0]} 号 {o[3]}', 'fg' if seen else 'muted', 15, 'middle')
b += arrow(266, 58, 298, 58, 'muted') + text(306, 64, '总数？', 'warn', 16)
b += text(472, 100, '这一行没交回来', 'warn', 15, 'end')
b += text(8, 146, '查询：每一行都过一遍', 'fg', 16, weight=600)
for i, o in enumerate(ORDERS):
    x = 8 + i * 86
    b += cell(x, 160, 78, 40, 'accent') + text(x + 39, 186, f'{o[0]} 号 {o[3]}', 'fg', 15, 'middle')
b += arrow(352, 180, 384, 180, 'muted') + text(392, 186, '一个数', 'fg', 16)
figs['fig1'] = fig(480, 210, '检索只交回三行，查询会把四行都过一遍', b,
                   '图 1　上面是检索：取前 3 行，第 4 行模型根本没看见。下面是查询：由数据库把 4 行全部过一遍，只交回一个数。')

# 图 2：一条查询分三步
xa, xb, wa = 6, 206, 164
b = text(xa, 22, '① FROM orders', 'fg', 15, weight=600) + text(xb, 22, '② WHERE 留下已付款的', 'fg', 15, weight=600) + text(396, 22, '③ SUM', 'fg', 15, weight=600)
for i, o in enumerate(ORDERS):
    y = 36 + i * 40; ok_ = o[4] == 'paid'
    b += cell(xa, y, wa, 32, 'accent') + text(xa + 10, y + 21.5, f'{o[0]} 号', 'fg', 15) + text(xa + 82, y + 21.5, str(o[3]), 'fg', 15, 'end') + text(xa + 94, y + 21.5, o[4], 'fg', 15)
    b += arrow(xa + wa + 4, y + 16, xb - 4, y + 16, 'muted' if ok_ else 'line', 1.8)
    if ok_: b += cell(xb, y, wa, 32, 'accent') + text(xb + 10, y + 21.5, f'{o[0]} 号', 'fg', 15) + text(xb + 82, y + 21.5, str(o[3]), 'fg', 15, 'end') + text(xb + 94, y + 21.5, o[4], 'fg', 15)
    else: b += cell(xb, y, wa, 32, 'line', '4 4', 0) + text(xb + wa / 2, y + 21.5, '拿掉了', 'muted', 15, 'middle')
b += arrow(xb + wa + 4, 112, 402, 112, 'muted', 1.8) + cell(406, 92, 66, 40, 'ok', None, .16, 2) + text(439, 118, str(V['good']), 'ok', 19, 'middle', weight=600)
figs['fig2'] = fig(480, 202, '一条查询的三步：四行、三行、一个数', b,
                   f"图 2　同一条查询分三步看：4 行，留下 3 行，加成 1 个数。中间那个虚线框就是被 <code>WHERE</code> 拿掉的 3 号订单。")

# 图 3：看见什么，写出什么
rows3 = [COMBO[0], COMBO[1], COMBO[3], COMBO[5], COMBO[7]]
hx = [40, 98, 156]
b = ''.join(text(x, 22, t, 'muted', 15, 'middle') for x, t in zip(hx, ('列名', '样例', '口径'))) + text(200, 22, 'token', 'muted', 15) + text(268, 22, '数据库交回', 'muted', 15)
for i, x in enumerate(rows3):
    y = 34 + i * 40; good = x['res'].get('rows') == [[200]]
    b += cell(8, y, 464, 34, 'ok' if good else 'line', None, .12 if good else 0, 1.8 if good else 1.2)
    for h, k in zip(hx, ('c', 's', 'd')):
        b += mark(h, y + 17, True) if x[k] else line(h - 6, y + 17, h + 6, y + 17, 'line', 2)
    b += text(200, y + 22.5, str(x['tok']), 'fg', 15)
    if 'error' in x['res']: s, col = '报错：没有 total 这一列', 'muted'
    else:
        v = x['res']['rows'][0][0]
        s, col = {280: ('280　混进了退款', 'warn'), None: ('空的　没有一行对得上', 'warn'), 200: ('200', 'ok')}[v]
    b += text(268, y + 22.5, s, col, 15, weight=600 if good else None)
figs['fig3'] = fig(480, 34 + 5 * 40 + 4, '看见的东西越全，查询结果越接近对', b,
                   '图 3　打勾的是给模型看的东西。五行里只有最下面一行对，中间三行都没有报错。')

# 图 4：4 行变 7 行
xl, wl, xr, wr = 6, 132, 262, 212
b = text(xl, 22, 'orders：4 行', 'fg', 15, weight=600) + text(xr, 22, '连起来以后：7 行', 'fg', 15, weight=600)
yr = {}; k = 0
for o in ORDERS:
    ys = []
    for it in [i for i in ITEMS if i[0] == o[0]]:
        ys.append(34 + k * 36); k += 1
    yr[o[0]] = ys
k = 0
for o in ORDERS:
    ys = yr[o[0]]; y0 = sum(ys) / len(ys); dash = '4 3' if o[4] != 'paid' else None
    b += cell(xl, y0, wl, 30, 'muted' if dash else 'accent', dash) + text(xl + 10, y0 + 20.5, f'{o[0]} 号', 'fg', 15) + text(xl + 80, y0 + 20.5, str(o[3]), 'fg', 15, 'end') + (text(xl + 90, y0 + 20.5, '退款', 'muted', 14) if dash else '')
    for j, (y, it) in enumerate(zip(ys, [i for i in ITEMS if i[0] == o[0]])):
        col = 'warn' if j else ('muted' if dash else 'accent')
        b += line(xl + wl + 2, y0 + 15, xr - 2, y + 15, col, 1.8)
        b += cell(xr, y, wr, 30, col, dash) + text(xr + 10, y + 20.5, f'{o[0]} 号', 'fg', 15) + text(xr + 60, y + 20.5, it[1], 'fg', 15) + text(xr + wr - 12, y + 20.5, str(o[3]), 'warn' if j else 'fg', 15, 'end', weight=600 if j else None)
figs['fig4'] = fig(480, 34 + 7 * 36 + 2, '四张订单连上明细以后变成七行，金额跟着重复', b,
                   '图 4　每张订单有几样商品，就被抄成几行，金额也跟着抄几遍。橙色的三行是多抄出来的，灰色虚线框是退款的那张。')

# 图 5：四种写法，蓝色该算、橙色多算
def strip(joined, paid):
    out = []
    for o in ORDERS:
        if paid and o[4] != 'paid': continue
        for j in range(N_ITEMS[o[0]] if joined else 1): out.append((o[3], 'warn' if j else ('accent' if o[4] == 'paid' else 'muted'), o[4] != 'paid'))
    return out
b = ''; sc = 464 / 560
for i, (jn, pd, nm) in enumerate(((0, 1, '去掉退款'), (0, 0, '没去退款'), (1, 1, '连了明细，去掉退款'), (1, 0, '连了明细，没去退款'))):
    y = 6 + i * 66; bl = strip(jn, pd); tot = sum(v for v, _, _ in bl); x = 8
    b += text(8, y + 14, f'{nm}：', 'fg', 15) + text(8 + 15 * (len(nm) + 1), y + 14, str(tot), 'ok' if tot == 200 else 'warn', 16, weight=600)
    for v, col, rf in bl:
        b += cell(x + .8, y + 22, v * sc - 1.6, 28, col, '4 3' if rf else None) + text(x + v * sc / 2, y + 41.5, str(v), 'fg', 14, 'middle'); x += v * sc
    assert tot == {(0, 1): 200, (0, 0): 280, (1, 1): 400, (1, 0): 560}[(jn, pd)] and sum(v for v, c, _ in bl if c == 'accent') == 200
figs['fig5'] = fig(480, 6 + 4 * 66 - 8, '四种写法各加了哪些数', b,
                   '图 5　每一格是加进去的一个数，长度和金额成比例。蓝色是该算的，四条里都正好是 200；灰色虚线是没去掉的退款，橙色是连表抄出来的重复。')

# 图 6：先数成一行一张，再连
xs = (6, 176, 340); ws = (118, 110, 134)
b = text(xs[0], 22, '明细：7 行', 'fg', 15, weight=600) + text(xs[1], 22, '先数好：4 行', 'fg', 15, weight=600) + text(xs[2], 22, '再连：还是 4 行', 'fg', 15, weight=600)
k = 0
for o in ORDERS:
    its = [i for i in ITEMS if i[0] == o[0]]; ys = [34 + (k + j) * 34 for j in range(len(its))]; k += len(its); y0 = sum(ys) / len(ys); dash = '4 3' if o[4] != 'paid' else None
    for y, it in zip(ys, its):
        b += cell(xs[0], y, ws[0], 28, 'muted', None, .08, 1.2) + text(xs[0] + 8, y + 19.5, f'{o[0]} 号', 'fg', 14) + text(xs[0] + 48, y + 19.5, it[1], 'fg', 14)
        b += line(xs[0] + ws[0] + 2, y + 14, xs[1] - 2, y0 + 14, 'muted', 1.4)
    b += cell(xs[1], y0, ws[1], 28, 'muted', None, .08, 1.2) + text(xs[1] + 10, y0 + 19.5, f'{o[0]} 号　{len(its)} 样', 'fg', 14)
    b += arrow(xs[1] + ws[1] + 4, y0 + 14, xs[2] - 4, y0 + 14, 'accent', 1.8)
    b += cell(xs[2], y0, ws[2], 28, 'muted' if dash else 'accent', dash) + text(xs[2] + 10, y0 + 19.5, f'{o[0]} 号', 'fg', 14) + text(xs[2] + 76, y0 + 19.5, str(o[3]), 'fg', 14, 'end') + text(xs[2] + 88, y0 + 19.5, f'{len(its)} 样', 'fg', 14)
figs['fig6'] = fig(480, 34 + 7 * 34 + 2, '先把明细按订单数成四行，再和订单表连接，仍然是四行', b,
                   '图 6　先在明细表里把每张订单数成一行，再去连。每张订单只对上一行，金额就只出现一次。')

# 图 7：三道自查抓到什么
b = text(8, 22, '查询', 'muted', 15) + ''.join(text(x, 22, t, 'muted', 15, 'middle') for x, t in ((206, '数行数'), (288, '换条路'), (370, '拆分项'), (444, '得数')))
for i, (key, c) in enumerate(CHECKS.items()):
    y = 34 + i * 40
    b += text(8, y + 22, c['name'], 'fg', 15)
    for x, ok_ in ((206, c['c1']), (288, c['c2']), (370, c['c3'])):
        b += cell(x - 36, y, 72, 32, 'line' if ok_ else 'warn', None, 0 if ok_ else .16, 1.2 if ok_ else 1.8) + text(x, y + 21.5, '没事' if ok_ else '抓到', 'muted' if ok_ else 'warn', 15, 'middle', weight=None if ok_ else 600)
    right = c['val'] == 200
    b += text(444, y + 22, str(c['val']), 'ok' if right else 'warn', 16, 'middle', weight=600)
figs['fig7'] = fig(480, 34 + 6 * 40, '六条查询过三道自查的结果', b,
                   '图 7　六条查询都不报错。「抓到」说明这道自查发现了问题。留意倒数第二行：三道都说没事，可它答的是另一个问题。')

# 图 8：查开头 和 只读账号
GATE = [('SELECT …', True, False), ('DELETE …', False, True), ('SELECT …; DELETE …', True, True), ('WITH … DELETE … SELECT …', True, True)]   # 语句、开头是 SELECT/WITH、会改数据
b = text(8, 22, '模型写的语句', 'muted', 15) + text(312, 22, '只查开头', 'muted', 15, 'middle') + text(420, 22, '只读账号', 'muted', 15, 'middle')
for i, (s, head, writes) in enumerate(GATE):
    y = 34 + i * 42
    b += text(8, y + 22, s, 'fg', 15)
    for x, passes in ((312, head), (420, not writes)):
        leak = passes and writes
        b += cell(x - 48, y, 96, 34, 'warn' if leak else 'line', None, .16 if leak else 0, 1.8 if leak else 1.2)
        b += text(x, y + 22.5, '放过去了' if leak else ('放行' if passes else '拦下'), 'warn' if leak else ('ok' if not writes else 'fg'), 15, 'middle', weight=600 if leak else None)
figs['fig8'] = fig(480, 34 + 4 * 42, '四种语句分别遇到查开头和只读账号两种防护', b,
                   '图 8　只看开头是不是 <code>SELECT</code> 或 <code>WITH</code>，下面两条会被放过去，数据就没了。只读账号不看写法，图里这几种改数据的都执行不了。')

# 图 9：三份数据
b = text(8, 22, '查询', 'muted', 15) + ''.join(text(x, 22, t, 'muted', 15, 'middle') for x, t in ((212, '原来的'), (316, '多一张 60'), (420, '多一张待付')))
rows9 = [('标准查询', GOLD)] + [(nm, [EVAL[d][j] for d in range(3)]) for j, (_, nm) in enumerate(EV)]
for i, (nm, vals) in enumerate(rows9):
    y = 34 + i * 40
    b += text(8, y + 22, nm, 'fg', 15, weight=600 if i == 0 else None)
    for x, v, g in zip((212, 316, 420), vals, GOLD):
        same = v == g
        b += cell(x - 46, y, 92, 32, 'accent' if i == 0 else ('line' if same else 'warn'), None, .16 if (i == 0 or not same) else 0, 1.2 if same and i else 1.8)
        b += text(x, y + 22, str(v), 'fg' if same else 'warn', 16, 'middle', weight=None if same else 600)
figs['fig9'] = fig(480, 34 + 5 * 40, '同样的查询在三份数据上的结果', b,
                   '图 9　橙色的格子和标准查询的结果不一样。第一份数据上四条全对；换两份数据，三条错的都露出来了，写法不同但意思一样的那条始终对。')

# ———— 输出 ————
toy = {'ordersCols': ORDERS_COLS, 'itemsCols': ITEMS_COLS, 'orders': ORDERS, 'items': ITEMS, 'q': Q,
       'combo': [{k: x[k] for k in ('c', 's', 'd', 'q', 'tok')} for x in COMBO.values()],
       'parts': {'base': P_BASE, 'cols': P_COLS, 'rows': P_ROWS, 'def': P_DEF}, 'rowtok': ROWTOK, 'speed': SPEED,
       'checks': [{'key': k, 'name': n, 'from': f, 'where': w, 'agg': a} for k, n, f, w, a in CHK], 'ev': [{'key': k, 'name': n} for k, n in EV],
       'gate': [{'s': s, 'head': h, 'w': w} for s, h, w in GATE]}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
LAB = ROOT / f'public/labs/{SLUG}/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8')
    lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False).replace('</', '<\\/') + '/*END*/', lab, flags=re.S)
    assert '/*TOY*/' in lab2; LAB.write_text(lab2, encoding='utf-8')
if (HERE / 'article.src.md').exists():
    src = (HERE / 'article.src.md').read_text(encoding='utf-8')
    for k, v in figs.items():
        assert '{{' + k + '}}' in src, k + ' 没有用到'; src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
    left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
    (ROOT / f'src/content/blog/{SLUG}.md').write_text(src, encoding='utf-8')
if __name__ == '__main__':
    print(json.dumps({k: v for k, v in N.items() if k not in ('ddl', 'p_rows', 'q_pre')}, ensure_ascii=False, indent=0))
    for m, x in COMBO.items(): print(m, x['c'], x['s'], x['d'], x['tok'], x['q'], x['res'])
    for c in CHECKS.values(): print(c)
