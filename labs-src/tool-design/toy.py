"""《给模型写工具》一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/tool-design/toy.py
  data.py      造示例数据（12 位顾客、40 张订单、物流、12 个小任务），种子固定
  core.js      三版工具和「示意模型」的规则；文章和实验页用同一份，本脚本把它原样嵌进实验页
  run_core.mjs 装上 o200k 分词器运行 core.js，把中间结果交回来
  → 生成 src/content/blog/tool-design.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 toy.json，并更新实验页里 /*TOY*/…/*END*/ 与 /*CORE*/…/*ENDCORE*/ 之间的内容
"""
import sys; sys.dont_write_bytecode = True
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import data as D_

SEED = 1
customers, orders, shipping = D_.build()
DATA = dict(today=D_.TODAY, customers=customers, orders=orders, shipping=shipping, tasks=D_.TASKS, seed=SEED)
r = subprocess.run(['node', str(HERE / 'run_core.mjs')], input=json.dumps(DATA), capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr)
R = json.loads(r.stdout)
RUN = {v: R['runs'][v][0] for v in ('v1', 'v2', 'v3')}          # 第 1 题：小王上周买的耳机到哪了？
EV = R['evals']; VS = ('v1', 'v2', 'v3')

# ———— 手算要用的数 ————
c = lambda v: f'{v:,}'
pc = lambda v, d=1: f'{v*100:.{d}f}%'
rd1 = RUN['v1']['reads']; res1 = [s for s in RUN['v1']['steps'] if s['kind'] == 'result']
T_CUST, T_ORD, T_404, T_SHIP = [s['tokens'] for s in res1]
assert T_CUST == R['custN'] and T_ORD == R['ordersN'] and T_SHIP == R['shipN'] and len(rd1) == 5
USED = R['custRow'] + R['rawN'] + T_SHIP
k_long, k_short = len(R['uuidPieces']), len(R['noPieces']); P_ERR = 0.01
p10 = 0.99 ** 10; p_long, p_short = 0.99 ** k_long, 0.99 ** k_short
rawF = dict(R['rawFields']); HEAVY = rawF['id'] + rawF['customer_id'] + rawF['image_url'] + rawF['created_at'] + rawF['updated_at']; RAWSUM = sum(rawF.values())
E = R['errRuns']
o42 = next(o for o in orders if o['_no'] == 'A-1042'); o43 = next(o for o in orders if o['_no'] == 'A-1043')
cname = {x['id']: x['name'] for x in customers}
wrong_id = json.loads(RUN['v1']['steps'][4]['text'])['arguments']['id']
diff = [i for i in range(32) if wrong_id[i] != o42['id'][i]]; assert len(diff) == 1; DI = diff[0]
pub = lambda o: {k: v for k, v in o.items() if k[0] != '_'}
wk_n = sum(o['created_at'][:10] >= '2026-12-21' for o in orders)

def pretty(o, ind=0, lead=0, W=62):
    """窄一点的 JSON：连同缩进和字段名放得下，就写在一行，放不下才拆开。"""
    one = json.dumps(o, ensure_ascii=False)
    if not isinstance(o, (dict, list)) or ind + lead + len(one) + sum(ord(x) > 0x2e7f for x in one) <= W: return one
    pad = ' ' * (ind + 2); br = '{}' if isinstance(o, dict) else '[]'
    items = [f'{json.dumps(k)}: ' + pretty(v, ind + 2, len(k) + 4) for k, v in o.items()] if isinstance(o, dict) else [pretty(v, ind + 2) for v in o]
    return br[0] + '\n' + ',\n'.join(pad + x for x in items) + '\n' + ' ' * ind + br[1]
inner = lambda defs: [d['function'] for d in defs]
ab = R['ablate']
runrow = lambda v: (R['defsN'][v], RUN[v])
N = {
    'n_ord': str(len(orders)), 'n_cust': str(len(customers)), 't_cust': c(T_CUST), 't_ord': c(T_ORD), 't_ship': c(T_SHIP), 't_404': str(T_404),
    'ret1': c(RUN['v1']['returned']), 'custrow': str(R['custRow']), 'raw': str(R['rawN']), 'used': c(USED), 'usedpc': pc(USED / RUN['v1']['returned']).replace('%', '\\%'),
    **{f'rd{i+1}': c(v) for i, v in enumerate(rd1)}, 'rd_d': c(rd1[1] - rd1[0]), 'rd_rest': c(rd1[1] - rd1[0] - T_CUST), 'd32': str(R['defsN']['v3'][0] - R['defsN']['v2'][0]), 'read1': c(RUN['v1']['read']), 'read2': c(RUN['v2']['read']), 'read3': c(RUN['v3']['read']),
    'ord3': c(3 * T_ORD), 'ord3pc': pc(3 * T_ORD / RUN['v1']['read'], 0).replace('%', '\\%'), 'ord400': c(10 * T_ORD), 'ord400x3': c(30 * T_ORD),
    'rawjson': json.dumps(pub(o42), ensure_ascii=False, indent=2), 'briefjson': json.dumps(R['brief'], ensure_ascii=False, indent=2),
    'cid8': o42['customer_id'][:8], 'oid': o42['id'], 'oidwrong': wrong_id, 'dright': o42['id'][DI], 'dwrong': wrong_id[DI], 'dpos': str(DI + 1),
    'brief': str(R['briefN']), 'full': str(R['fullN']), 'ratio': f"{R['rawN'] / R['briefN']:.1f}", 'rawsum': str(RAWSUM), 'heavy': str(HEAVY), 'heavypc': pc(HEAVY / RAWSUM, 0).replace('%', '\\%'),
    'f_id': str(rawF['id']), 'f_cid': str(rawF['customer_id']), 'f_img': str(rawF['image_url']), 'f_ca': str(rawF['created_at']), 'f_ua': str(rawF['updated_at']),
    'klong': str(k_long), 'kshort': str(k_short), 'p10': f'{p10:.4f}', 'plong': f'{p_long:.3f}', 'pshort': f'{p_short:.3f}', 'plongerr': pc(1 - p_long).replace('%', '\\%'), 'pshorterr': pc(1 - p_short).replace('%', '\\%'),
    'onein': f'{1 / (1 - p_long):.1f}', 'onein_s': f'{1 / (1 - p_short):.0f}',
    'n1043': cname[o43['customer_id']], 'i1043': o43['product_name'],
    'defs1': '\n'.join(json.dumps(d, ensure_ascii=False) for d in inner(R['defs']['v1'])), 'defs2': pretty(inner(R['defs']['v2'])[0]), 'defs3': pretty(inner(R['defs']['v3'])[0]),
    'd1': str(sum(R['defsN']['v1'])), 'd2': str(R['defsN']['v2'][0]), 'd3': str(R['defsN']['v3'][0]), 'exn': str(R['exampleN']),
    **{f'v2r{i+1}': c(v) for i, v in enumerate(RUN['v2']['reads'])}, **{f'v3r{i+1}': c(v) for i, v in enumerate(RUN['v3']['reads'])},
    'save2': pc(1 - RUN['v2']['read'] / RUN['v1']['read'], 0),
    'ret2ok': c([s for s in RUN['v2']['steps'] if s['kind'] == 'result'][-1]['tokens']), 'ret2': c(RUN['v2']['returned']), 'ret3': c(RUN['v3']['returned']), 'q1full': c(R['q1fullN']), 'q1brief': c(R['q1briefN']),
    'err0': R['errs'][0][0], 'err1': R['errs'][1][0], 'err2': R['errs'][2][0], 'errn1': str(R['errs'][1][1]), 'errn2': str(R['errs'][2][1]), 'errnd': str(R['errs'][2][1] - R['errs'][1][1]),
    'er1read': c(E[1]['read']), 'er2read': c(E[2]['read']), 'er1last': c(E[1]['reads'][2]), 'ersave': c(E[1]['read'] - E[2]['read']),
    'errstatus': R['errStatus'].replace('没发货', '在路上'), 'noone': json.loads(R['noone'][1])['note'],
    'wk': str(wk_n), 'tr_all': c(R['truncN']['all']), 'tr_cut': c(R['truncN']['cut']), 'tr_hint': c(R['truncN']['hint']), 'tr_d': c(R['truncN']['hint'] - R['truncN']['cut']), 'note': R['trunc']['hint']['note'],
    'answer': RUN['v1']['steps'][-1]['text'],
    **{f'ok{v}': str(EV[v]['ok']) for v in VS}, **{f'nt{v}': str(EV[v]['notes']) for v in VS}, **{f'er{v}': str(EV[v]['errors']) for v in VS}, **{f'tk{v}': c(EV[v]['read']) for v in VS},
    'tkratio': f"{EV['v1']['read'] / EV['v3']['read']:.0f}", 'm_ok': f"{R['mean']['v1']['ok']:.1f}", 'm_nt': f"{R['mean']['v1']['notes']:.1f}", 'm_er': f"{R['mean']['v1']['errors']:.1f}",
    **{f'ab_{k}_{f}': (c(v[f]) if f == 'read' else str(v[f])) for k, v in ab.items() for f in ('ok', 'notes', 'errors', 'read')},
}
KEYSHOW = {True: '签收了', 'no-customer': '没有这位顾客', 'no-tool': '不用查'}
def ansshow(t, x):
    k = x['truth']
    if t['want'] == 'total': return f'{k} 元'
    if t['want'] == 'count': return f'{k} 张'
    if t['want'] == 'eta': return k[5:] + ' 送达'
    return KEYSHOW.get(k, k) if not (k is not True and k in (1, 0)) else str(k)
N['tasktable'] = '\n'.join(f"| {t['no']} | {t['q']} | {ansshow(t, x)} |" for t, x in zip(D_.TASKS, R['runs']['v1']))
bad = lambda v: '、'.join(str(i + 1) for i, x in enumerate(R['runs'][v]) if not x['ok'])
N.update({f'bad{v}': bad(v) for v in VS})

# ———— SVG 小工具：颜色只用 CSS 变量。蓝 = 模型写的便条，绿 = 工具返回，橙 = 出错，灰 = 读了用不上 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    fw = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{fw} {C(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col, w=2, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=4): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
def tw(s, size=15): return sum(size if ord(ch) > 0x2e7f else size * 0.53 for ch in s)
figs = {}

# 图 1 / 图 6：一次运行，左边模型、右边程序
def lanes(trips, final):
    XM, XP = 62, 418; y = 38; b = ''
    H = 70 + (len(trips) - 1) * 88 + 40 + 18
    for x, name, col in ((XM, '模型', 'accent'), (XP, '程序', 'ok')):
        b += box(x - 38, 6, 76, 30, col, 1.8) + text(x, 27, name, col, 16, 'middle', 600) + line(x, 36, x, H, 'line', 1.5, '4 4')
    for i, (note, res, err) in enumerate(trips):
        y1 = 70 + i * 88; y2 = y1 + 40
        b += arrow(XM + 8, y1, XP - 8, y1, 'accent') + text(240, y1 - 9, '①②③④⑤'[i] + ' ' + note, 'accent', 15, 'middle')
        b += arrow(XP - 8, y2, XM + 8, y2, 'warn' if err else 'ok') + text(240, y2 - 9, res, 'warn' if err else 'ok', 15, 'middle')
    b += text(XM - 38, H + 24, final, 'accent', 15)
    return b, H + 34
b, h = lanes([('list_customers()', f'{len(customers)} 位顾客，{c(T_CUST)} token', 0), ('list_orders()', f'{len(orders)} 张订单，{c(T_ORD)} token', 0),
              (f'get_shipping("{wrong_id[:10]}…")', '404 Not Found', 1), (f'get_shipping("{o42["id"][:10]}…")', f'这张订单的物流，{T_SHIP} token', 0)], '回答：' + RUN['v1']['steps'][-1]['text'])
figs['fig1'] = fig(480, h, '第一版工具完整跑一遍，四张便条和四次返回', b, '图 1　第一版跑一遍。蓝色是模型写的便条，绿色是工具返回，橙色是出错。看第 ③ 张：编号抄错了一位。')

# 图 2：五次请求各读多少
b = ''; x0 = 96; sc = 300 / max(rd1)
for i, v in enumerate(rd1):
    y = 40 + i * 36; has = i >= 2; rest = v - (T_ORD if has else 0)
    b += text(x0 - 10, y + 18, f'第 {i+1} 次', 'fg', 15, 'end') + rect(x0, y, rest * sc, 24, 'muted', 3)
    if has: b += rect(x0 + rest * sc + 1.5, y, T_ORD * sc, 24, 'ok', 3)
    b += text(x0 + v * sc + 10, y + 18, c(v), 'fg', 15)
b += rect(x0, 8, 14, 14, 'ok', 3) + text(x0 + 20, 20, f'{len(orders)} 张订单，每次 {c(T_ORD)}', 'fg', 15) + rect(x0 + 226, 8, 14, 14, 'muted', 3) + text(x0 + 246, 20, '其余内容', 'fg', 15)
figs['fig2'] = fig(480, 40 + 5 * 36 + 2, '五次请求各读了多少 token，其中订单列表占多少', b, '图 2　五次请求各读了多少 token。看绿色那一段：同一份订单列表，后三次请求各读了一遍。')

# 图 3：合并之后，程序里面一步步挑
own = [cname[o['customer_id']] == '小王' for o in orders]; wk = [o['created_at'][:10] >= '2026-12-21' for o in orders]
def cells(y, keep, on='ok'):
    s = ''
    for i, k in enumerate(keep):
        x = 24 + i * 10.8; s += rect(x, y, 8.6, 18, on, 2) if k else f'<rect x="{x+.5:.1f}" y="{y+.5}" width="7.6" height="17" rx="2" {S_("line", 1.2)}/>'
    return s
n_own, n_both = sum(own), sum(a and b_ for a, b_ in zip(own, wk))
b = box(8, 8, 464, 262, 'line', 1.6, 10)
b += text(24, 34, f'list_orders()：{len(orders)} 张', 'fg', 15) + cells(44, [True] * 40, 'muted')
b += text(24, 98, f'list_customers() 换出编号，只留小王的：{n_own} 张', 'fg', 15) + cells(108, own)
b += text(24, 162, f'只留从 12-21 起的：{n_both} 张', 'fg', 15) + cells(172, [a and b_ for a, b_ in zip(own, wk)])
b += text(24, 226, f'get_shipping() 调 {n_both} 次，补上物流，删掉用不上的字段', 'fg', 15) + text(456, 256, '以上都在程序里做', 'muted', 15, 'end')
b += arrow(240, 272, 240, 306, 'ok') + text(240, 328, f'交给模型：{n_both} 张，{N["ret2ok"]} token', 'ok', 16, 'middle', 600)
figs['fig3'] = fig(480, 338, '合并后的工具在程序里从 40 张订单挑到 2 张', b, f'图 3　find_orders 的里面。一格是一张订单，从旧到新排。{len(orders)} 张在程序里挑到只剩 {n_both} 张，模型只看见最后这 {n_both} 张。')

# 图 4：14 个字段
ACT = {'id': '换成 A-1042', 'customer_id': '换成名字「小王」', 'sku': '去掉', 'product_name': '留下', 'quantity': '去掉', 'unit_price': '去掉', 'discount': '去掉', 'total': '去掉', 'currency': '去掉', 'warehouse_id': '去掉', 'channel': '去掉', 'image_url': '去掉', 'created_at': '只留日期', 'updated_at': '去掉'}
b = ''
for i, (k, n) in enumerate(R['rawFields']):
    y = 8 + i * 25; keep = ACT[k] != '去掉'; col = 'ok' if keep else 'line'
    b += text(108, y + 15, k, 'fg' if keep else 'muted', 15, 'end') + rect(118, y, n * 7, 19, col, 3) + text(118 + n * 7 + 7, y + 15, str(n), 'ok' if keep else 'muted', 15)
    b += text(330, y + 15, ACT[k], 'ok' if keep else 'muted', 15)
figs['fig4'] = fig(480, 8 + 14 * 25 + 2, '一张原始订单的 14 个字段各占多少 token，以及怎么处理', b, '图 4　A-1042 这张订单的 14 个字段各占多少 token（连同字段名和标点）。绿色的留下或换个写法，灰色的去掉。')

# 图 5：两种编号切成 token
def strip(pieces, y0, col, hi=(), maxw=464):
    b = ''; x = 10; y = y0
    for i, t in enumerate(pieces):
        w = 13 + tw(t, 15)
        if x + w > maxw + 8: x = 10; y += 38
        b += box(x, y, w, 30, 'warn' if i in hi else col, 1.6) + text(x + w / 2, y + 20.5, t, 'fg', 15, 'middle'); x += w + 5
    return b, y + 30
b = text(10, 22, f'32 位内部编号：{k_long} 个 token', 'accent', 16); s, y = strip(R['uuidPieces'], 34, 'accent'); b += s
b += text(10, y + 26, f'全部抄对的概率 0.99 连乘 {k_long} 次 = {p_long:.3f}', 'accent', 15)
y += 58; b += text(10, y, f'短编号：{k_short} 个 token', 'ok', 16); s, y = strip(R['noPieces'], y + 12, 'ok'); b += s
b += text(10, y + 26, f'全部抄对的概率 0.99 连乘 {k_short} 次 = {p_short:.3f}', 'ok', 15)
figs['fig5'] = fig(480, y + 36, '32 位编号和短编号各切成多少 token，以及抄对的概率', b, '图 5　同一张订单的两种编号，一个框是一个 token。框越多，抄错的机会越多（每个 token 抄对的概率取 0.99，示意）。')

# 图 6：第二版跑一遍
a2 = [json.loads(s['text'])['arguments'] for s in RUN['v2']['steps'] if s['kind'] == 'call']
b, h = lanes([(f'user: 小王，since: {a["since"]}', R['errs'][1][0] if i < 2 else f'{n_both} 张订单，{N["ret2ok"]} token', i < 2) for i, a in enumerate(a2)], '回答：' + RUN['v2']['steps'][-1]['text'])
figs['fig6'] = fig(480, h, '第二版工具完整跑一遍，日期写错两次', b, '图 6　第二版跑一遍，三张便条调的都是 find_orders。看两条橙色箭头：日期写错两次，多跑了两个来回。')

# 图 7：参数名
ph = next(x['phone'] for x in customers if x['name'] == '小王')
b = box(10, 62, 110, 34, 'accent', 2) + text(65, 85, 'user', 'accent', 16, 'middle', 600)
for i, (s, col) in enumerate((('小王　（顾客的名字）', 'ok'), (f'{o42["customer_id"][:8]}…　（顾客编号）', 'warn'), (f'{ph}　（手机号）', 'warn'), ('正在问话的店员自己', 'warn'))):
    y = 24 + i * 38; b += line(120, 79, 190, y - 5, col, 1.8, None if col == 'ok' else '5 4') + text(198, y, s, col, 16)
b += box(10, 176, 140, 34, 'accent', 2) + text(80, 199, 'customer_name', 'accent', 16, 'middle', 600) + line(150, 193, 190, 193, 'ok', 1.8) + text(198, 199, '小王　（顾客的名字）', 'ok', 16)
figs['fig7'] = fig(480, 220, '参数叫 user 时可能填四种东西，叫 customer_name 时只剩一种', b, '图 7　同一个参数的两个名字，和读到它的人可能会填的东西。绿色是程序要的那种，橙色都会查不到。')

# 图 8：三种报错，下一张便条怎么写
def chain(y, items):
    x = 20; s = ''
    for i, (t, col) in enumerate(items):
        w = 16 + tw(t, 15); s += box(x, y, w, 30, col, 1.8) + text(x + w / 2, y + 20.5, t, col, 15, 'middle'); x += w
        if i < len(items) - 1: s += arrow(x + 3, y + 15, x + 25, y + 15, 'muted', 1.6); x += 28
    return s
b = text(20, 22, f'报错写「{R["errs"][0][0]}」', 'fg', 16, weight=600) + chain(34, [('上周', 'warn'), ('上周', 'warn'), ('放弃：查不到', 'warn')])
b += text(20, 102, f'报错写「{R["errs"][1][0]}」', 'fg', 16, weight=600) + chain(114, [('上周', 'warn'), ('12-21', 'warn'), ('2026-12-21', 'ok')])
b += text(20, 182, '报错写「since 要写成 YYYY-MM-DD，例如 2026-12-21。', 'fg', 16, weight=600) + text(52, 204, '你写的是「上周」。今天是 2026-12-28，周一。」', 'fg', 16, weight=600)
b += chain(216, [('上周', 'warn'), ('2026-12-21', 'ok')])
figs['fig8'] = fig(480, 254, '三种报错文字之后，模型的下一张便条各写成什么', b, '图 8　第一张便条都把 since 写成「上周」，只换报错的文字。框里是每张便条填的日期，橙色被退回，绿色查到了（示意模型）。')

# 图 9：三种截法
b = ''
for i, (name, k, shown, ans, good) in enumerate((('全给', 'all', wk_n, wk_n, 1), ('悄悄截到 10 张', 'cut', 10, 10, 0), ('截到 10 张，并写明一共 14 张', 'hint', 10, wk_n, 1))):
    y = 8 + i * 76; b += text(10, y + 16, f'{name}：{c(R["truncN"][k])} token', 'fg', 16)
    for j in range(wk_n): b += rect(10 + j * 19, y + 28, 15, 24, 'ok', 3) if j < shown else f'<rect x="{10.5+j*19:.1f}" y="{y+28.5}" width="14" height="23" rx="3" {S_("line", 1.4, "3 3")}/>'
    b += text(290, y + 46, f'模型答：{ans} 张　{"对" if good else "错"}', 'ok' if good else 'warn', 16, weight=600)
figs['fig9'] = fig(480, 8 + 3 * 76 - 14, '全给、悄悄截、截了说清楚三种返回和模型的回答', b, f'图 9　「上周一共有多少张订单？」一格是一张订单，绿色是返回了的，虚线是没返回的。正确答案是 {wk_n} 张。')

# 图 10：两个像的工具
def pair(y, title, amb):
    s = text(10, y + 14, title, 'fg', 16, weight=600); q = ['小王的耳机到哪了', '单号 YT9615… 到哪了']; tl = ['find_orders', 'track_package']; ys = [y + 44, y + 92]
    for i in (0, 1): s += text(10, ys[i] + 5, q[i], 'fg', 16) + box(340, ys[i] - 16, 130, 32, 'ok', 1.8) + text(405, ys[i] + 5.5, tl[i], 'ok', 16, 'middle')
    for i in (0, 1):
        for j in (0, 1):
            if amb or i == j: s += arrow(182, ys[i], 334, ys[j], 'warn' if amb else 'accent', 1.8, '5 4' if amb else None)
    return s
figs['fig10'] = fig(480, 256, '两个工具说明太像和划清界线之后，问题各会走到哪个工具', pair(6, '说明写「查询订单信息」「查询包裹信息」', 1) + pair(136, '说明写清各自什么时候用', 0), '图 10　上半边，两个问题走哪个工具都说得通；下半边，一个问题只有一条路。')

# 图 11：12 个任务 × 三版
SHORT = ['小王上周的耳机到哪了', '小李的键盘签收了吗', '小赵的台灯几时到', '小王上周几张订单', '上周一共几张', '没发货的有几张', '上周的签收了几张', '小吴在路上的几张', '小孙的鼠标垫多少钱', '小汪的耳机到哪了', '最贵的一张是谁买的', '写一句感谢的话']
b = ''; X = [258, 340, 422]
for x, t in zip(X, ('第一版', '第二版', '第三版')): b += text(x, 20, t, 'fg', 15, 'middle', 600)
for i, s in enumerate(SHORT):
    y = 46 + i * 25; b += text(26, y, str(i + 1), 'muted', 15, 'end') + text(34, y, s, 'fg', 15)
    for x, v in zip(X, VS):
        g = R['runs'][v][i]['ok']; nn = R['runs'][v][i]['notes']
        b += text(x, y, ('对' if g else '错') + f'　{nn} 张', 'ok' if g else 'warn', 15, 'middle', None if g else 600)
y0 = 46 + 12 * 25 + 14
for j, (lab, f) in enumerate((('做对几个', 'ok'), ('便条一共几张', 'notes'), ('报错几次', 'errors'), ('读了多少 token', 'read'))):
    y = y0 + j * 26; b += text(34, y, lab, 'fg', 15, weight=600)
    for x, v in zip(X, VS): b += text(x, y, c(EV[v][f]), 'fg', 15, 'middle', 600)
figs['fig11'] = fig(480, y0 + 3 * 26 + 10, '12 个小任务上三版工具各自的对错、便条数、报错数和 token', b, '图 11　12 个小任务，三版工具各跑一遍（示意模型，不是真模型的成绩）。「对 / 错」后面是这一题写了几张便条。')

# 图 12：什么都管的工具
PARAMS = ['customer_name', 'since', 'status', 'detail', 'tracking_no', 'order_id', 'amount', 'reason', 'new_address', 'item', 'quantity']
ACTS = {'查订单': PARAMS[:4], '查包裹': ['tracking_no'], '退款': ['order_id', 'amount', 'reason'], '改地址': ['order_id', 'new_address'], '补货': ['item', 'quantity']}
used = sum(len(v) for v in ACTS.values()); allc = len(PARAMS) * len(ACTS)
b = ''
for j, a in enumerate(ACTS): b += text(166 + j * 68, 20, a, 'fg', 15, 'middle', 600)
for i, p in enumerate(PARAMS):
    y = 32 + i * 24; b += text(122, y + 14, p, 'fg', 15, 'end')
    for j, a in enumerate(ACTS):
        x = 136 + j * 68; b += rect(x, y, 60, 18, 'ok', 3) if p in ACTS[a] else f'<rect x="{x+.5}" y="{y+.5}" width="59" height="17" rx="3" {S_("line", 1.2)}/>'
figs['fig12'] = fig(480, 32 + 11 * 24 + 2, '一个什么都管的工具，每个动作用得上哪些参数', b, f'图 12　把五件事合成一个工具，每个动作（一列）用得上的参数是绿格。{allc} 格里只有 {used} 格有用。')
N.update({'mx_all': str(allc), 'mx_used': str(used), 'mx_pc': pc(used / allc, 0).replace('%', '\\%'), 'mx_np': str(len(PARAMS)), 'mx_na': str(len(ACTS))})

# ———— 输出 ————
toy = {**DATA, 'check': {'evals': EV, 'reads': {v: RUN[v]['reads'] for v in VS}}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/tool-design/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8')
    lab, n1 = re.subn(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(DATA, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    lab, n2 = re.subn(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda m: '/*CORE*/\n' + (HERE / 'core.js').read_text(encoding='utf-8') + '/*ENDCORE*/', lab, flags=re.S)
    assert n1 == 1 and n2 == 1; LAB.write_text(lab, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): assert '{{' + k + '}}' in src, k; src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/tool-design.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if len(v) < 60}, ensure_ascii=False)); print(N['tasktable'])
