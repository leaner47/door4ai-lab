"""数据库一讲：文章分镜图、文中数字、查询结果与实验页共用这组数。
运行：python3 labs-src/database-basics/toy.py
  → 用真的 SQLite 在 8 行留言上跑文中每一句 SQL，算出对半查、B+ 树、6 种先后、日志 5 个时刻
  → 生成 src/content/blog/database-basics.md（填好 article.src.md 里的 {{figN}} 与 {{n:名字}}）
  → 写出 toy.json，并写进实验页 /*TOY*/…/*END*/ 之间
实测的时间、文件大小、两个进程抢写、强行停掉，来自 measured.json（measure.py）；D1 的读写行数来自 d1_rows.json（d1_rows.mjs）。
"""
import bisect, itertools, json, math, pathlib, re, sqlite3, sys
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent; sys.dont_write_bytecode = True; sys.path.insert(0, str(HERE))
from data import *
ME = json.loads((HERE / 'measured.json').read_text(encoding='utf-8')); D1 = json.loads((HERE / 'd1_rows.json').read_text(encoding='utf-8'))

# ———— 第一部分：文中的 SQL，逐句在真的 SQLite 里跑 ————
Q = {
    'name': "SELECT id, body\nFROM messages\nWHERE name = '小陈';",
    'new': 'SELECT name, body FROM messages\nORDER BY id DESC LIMIT 2;',
    'ins': "INSERT INTO messages (name, body, likes)\nVALUES ('小林', '再来看看', 0);",
    'upd': 'UPDATE messages SET likes = 11 WHERE id = 2;',
    'del': 'DELETE FROM messages WHERE id = 5;',
    'join': 'SELECT users.name, messages.body\nFROM messages\nJOIN users ON users.id = messages.user_id\nORDER BY messages.id DESC LIMIT 3;',
}
wide = lambda s: sum(2 if ord(c) > 0x2e7f else 1 for c in str(s))
def show(cur):
    rows = [[d[0] for d in cur.description]] + [['' if v is None else str(v) for v in r] for r in cur.fetchall()]
    w = [max(wide(r[j]) for r in rows) for j in range(len(rows[0]))]
    return '\n'.join('  '.join(v + ' ' * (w[j] - wide(v)) for j, v in enumerate(r)).rstrip() for r in rows)
def fails(c, q, *a):
    try: c.execute(q, *a)
    except sqlite3.Error as e: return str(e)
    raise AssertionError('这句本来应该报错：' + q)
db = small()
N = {'ddl_m': DDL_M, 'ddl_i': DDL_I, 'out_name': show(db.execute(Q['name'])), 'out_new': show(db.execute(Q['new'])),
     'err_nocol': fails(db, "INSERT INTO messages (nam, body) VALUES ('小林', '再来看看')"), **{'q_' + k: v for k, v in Q.items()}}
assert [db.execute(Q[k]).rowcount for k in ('ins', 'upd', 'del')] == [1, 1, 1]
AFTER = db.execute('SELECT * FROM messages ORDER BY id').fetchall(); assert AFTER[-1] == (9, '小林', '再来看看', 0) and len(AFTER) == 8
db = small(); assert db.execute('DELETE FROM messages').rowcount == 8 and db.execute('SELECT COUNT(*) FROM messages').fetchone()[0] == 0
# 拼接与参数化
db = small(); BODY = "It's 好看"
N['inj_sql'] = "INSERT INTO messages (name, body) VALUES ('小林', '" + BODY + "')"; N['inj_err'] = fails(db, N['inj_sql'])
db.execute('INSERT INTO messages (name, body) VALUES (?, ?)', ('小林', BODY)); assert db.execute('SELECT body FROM messages WHERE id = 9').fetchone()[0] == BODY
# 名字只存一份：留言表改记 user_id
UID = {n: i for i, n, _ in USERS}; MSGS2 = [(i, UID[n], b) for i, n, b, _ in MSGS]
c2 = sqlite3.connect(':memory:'); c2.execute('CREATE TABLE messages (id INTEGER PRIMARY KEY, user_id INTEGER, body TEXT)'); c2.execute(DDL_U)
c2.executemany('INSERT INTO messages VALUES(?,?,?)', MSGS2); c2.executemany('INSERT INTO users VALUES(?,?,?)', USERS); N['out_join'] = show(c2.execute(Q['join']))
assert sum(m[1] == '小陈' for m in MSGS) == 3
c2.execute('CREATE TABLE replies (id INTEGER PRIMARY KEY, message_id INTEGER, name TEXT, body TEXT)'); c2.executemany('INSERT INTO replies(message_id,name,body) VALUES(2,?,?)', [('站长', '谢谢！')] * 3)
likes2 = [m[3] for m in MSGS if m[0] == 2][0]
assert len(c2.execute('SELECT 1 FROM messages JOIN replies ON replies.message_id = messages.id').fetchall()) * likes2 == 30

# ———— 第二部分：索引与对半查 ————
key = lambda s: [ord(c) for c in s]                          # SQLite 默认按 UTF-8 字节比，和按字的编号比是同一个顺序
IDX = sorted(((m[1], m[0]) for m in MSGS), key=lambda t: (key(t[0]), t[1]))
di = small(index=True)
assert [i for (i,) in di.execute('SELECT id FROM messages INDEXED BY idx_name WHERE name > \'\' ORDER BY name, id')] == [i for _, i in IDX]
def halve(want):
    lo, hi, tr, at = 0, len(IDX) - 1, [], None
    while lo <= hi:
        m = (lo + hi) // 2; k = IDX[m][0]; tr.append((lo, hi, m))
        if key(k) >= key(want): hi = m - 1; at = m if k == want else at
        else: lo = m + 1
    return tr, at
TR, AT = halve('小陈'); assert [t[2] + 1 for t in TR] == [4, 2, 3] and AT == 2
assert max(len(halve(n)[0]) for n in {m[1] for m in MSGS} | {'鿿'}) == 4
def halvings(n):
    k = 0
    while n: n //= 2; k += 1
    return k
assert halvings(8) == 4 and halvings(BIG_N) == math.floor(math.log2(BIG_N)) + 1 == 20
order = list(dict.fromkeys(n for n, _ in IDX)); assert order == ['小林', '小陈', '老周', '阿敏']
N['codes'] = '「林」是 {:,} 号，「陈」是 {:,} 号；「小」是 {:,} 号，「老」是 {:,} 号，「阿」是 {:,} 号'.format(*map(ord, '林陈小老阿'))
N['sorder'] = '、'.join(order)
PAGES = [IDX[i:i + 3] for i in range(0, 8, 3)]
want = '老周'; hit = next(i for i, p in enumerate(PAGES) if key(p[-1][0]) >= key(want)); assert hit == 1 and PAGES[1][-1] == ('老周', 5)

# ———— 第三部分：两个人点赞的 6 种先后 ————
def play(seq):
    v = likes2; hand = {}
    for who, what in seq:
        if what == '读': hand[who] = v + 1
        else: v = hand[who]
    return v
SEQS = [s for s in itertools.permutations([('敏', '读'), ('敏', '写'), ('周', '读'), ('周', '写')]) if s.index(('敏', '读')) < s.index(('敏', '写')) and s.index(('周', '读')) < s.index(('周', '写'))]
SEQS.sort(key=lambda s: [w != '敏' for w, _ in s]); RES = [play(s) for s in SEQS]
assert len(SEQS) == 6 and RES == [12, 11, 11, 11, 11, 12]
f = '敏读 周读 敏写 周写'.split(); assert play([(x[0], x[1]) for x in f]) == 11

# ———— 第四部分：日志的 5 个时刻（每个时刻停电，重开后是什么） ————
A0, B0 = USERS[0][2], USERS[1][2]; TIP = 10
MOM = [('开始', None, A0, B0), ('抄旧值', (A0, B0), A0, B0), ('改小陈', (A0, B0), A0 - TIP, B0), ('改小林', (A0, B0), A0 - TIP, B0 + TIP), ('删日志', None, A0 - TIP, B0 + TIP)]
REO = [j if j else (a, b) for _, j, a, b in MOM]
assert [sum(r) for r in REO] == [35] * 5 and set(REO) == {(30, 5), (20, 15)}
assert ME['tip_plain'] == [20, 5] and ME['tip_tx'] == [30, 5] and ME['hot_points'] == [30, 5] and ME['hot_same_after'] and ME['hot_changed_pages'] > 0

# ———— 文中用到的数字 ————
g = lambda v, k=0: f'{v:,.{k}f}'
assert ME['hits'] == 20 and ME['json_after_kill'] == 0 and len(ME['idx_layers']) == 3 and set(ME['race_one']) == {2010} and all(v < 2010 for v in ME['race_rmw'])
assert D1['s_name']['read'] == 8 and D1['s_id']['read'] == 1 and D1['s_new']['read'] == 2 and D1['b_name'] == {'back': 20, 'read': BIG_N, 'written': 0} and D1['b_idx']['read'] == 21 and D1['i_ins']['written'] == 2 and D1['i_upd']['written'] == 1 and D1['b_mk']['written'] >= BIG_N
scan = round(ME['scan_s'] * 1000); idx = ME['idx_s'] * 1000; sp = ME['scan_s'] / ME['idx_s']; sp = round(sp, -int(math.log10(sp)) + 1)
N.update({'json8': g(ME['json8']), 'json1m': g(ME['json1m'] / 1e6), 'json1ms': g(ME['json1m_cpu'], 1), 'json_err': ME['json_err'], 'hits': g(ME['hits']), 'scan': str(scan), 'scan100': g(scan * 100), 'scan100s': g(scan / 10, 1),
          'halves': str(halvings(BIG_N)), 'idx': f'{idx:.3f}', 'speed': g(sp), 'plan_scan': ME['scan_plan'], 'plan_idx': ME['idx_plan'], 'layers': '、'.join(g(v) for v in ME['idx_layers']),
          'mb_t': g(ME['size_table'] / 1e6, 1), 'mb_b': g(ME['size_both'] / 1e6, 1), 'mb_i': g(round(ME['size_both'] / 1e6, 1) - round(ME['size_table'] / 1e6, 1), 1),
          'race_lo': g(min(ME['race_rmw'])), 'race_hi': g(max(ME['race_rmw'])), 'race_n': str(len(ME['race_rmw'])), 'race_one': g(ME['race_one'][0]), 'plain_a': str(ME['tip_plain'][0]), 'plain_b': str(ME['tip_plain'][1]), 'tx_a': str(ME['tip_tx'][0]), 'tx_b': str(ME['tip_tx'][1]),
          'd1_scan': g(D1['b_name']['read']), 'd1_idx': str(D1['b_idx']['read']), 'd1_like': str(D1['s_like']['read']), 'd1_free': g(5_000_000 // D1['b_idx']['read']), 'd1_day': g(10_000 * D1['b_idx']['read'])})

# ———— SVG 小工具：颜色只用 CSS 变量。蓝 = 找到的行、生效的改动；绿 = 数据库另外存的那一份（索引、日志）；橙 = 丢了、错了 ————
def C(v, o=None): return f'style="fill:var(--{v}){";fill-opacity:"+str(o) if o else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None, op=None, strike=False):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""}{f" opacity={chr(34)}{op}{chr(34)}" if op else ""}{" text-decoration=" + chr(34) + "line-through" + chr(34) if strike else ""} {C(col)}>{esc(s)}</text>'
def rect(x, y, w, h, col, op=None, rx=4): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2, dash=None):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, x2 - L * math.cos(ang) * .8, y2 - L * math.sin(ang) * .8, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def tw(s, size=15): return sum(size if ord(c) > 0x2e7f else size * .5 for c in str(s))
def fig(w, h, label, body, cap): return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
def table(x, y, cols, rows, H=27, size=15, head='muted', frame='line', style=lambda i, j: {}):
    """cols = [(列名, 宽, 对齐)]；style(行, 列) 返回 text() 的参数。返回 svg、每一行中线的 y、右边界"""
    W = sum(c[1] for c in cols); b = box(x, y, W, H * (len(rows) + 1), frame, 1.4)
    xs = [x + sum(c[1] for c in cols[:j]) for j in range(len(cols))]
    def cell(j, yy, s, **k):
        al = cols[j][2]; return text(xs[j] + (cols[j][1] / 2 if al == 'm' else 9), yy, s, size=size, anchor='middle' if al == 'm' else 'start', **k)
    b += rect(x + .7, y + .7, W - 1.4, H - .7, frame, .35 if frame == 'line' else .16)
    for j, c in enumerate(cols): b += cell(j, y + H / 2 + 5, c[0], **({'col': head} | style(-1, j)))
    ym = []
    for i, r in enumerate(rows):
        yy = y + H * (i + 1); ym.append(yy + H / 2)
        for j, v in enumerate(r): b += cell(j, yy + H / 2 + 5, v, **style(i, j))
    return b, ym, x + W
figs = {}

# 图 1：直接改文件 / 都交给数据库
def doc(cx, y, s, col='fg'): return f'<path d="M{cx-44} {y} h72 l16 16 v44 h-88 z" {S_(col, 1.8)}/><path d="M{cx+28} {y} v16 h16" {S_(col, 1.4)}/>' + text(cx, y + 40, s, col, 15, 'middle')
b = text(112, 20, '几个程序直接改文件', 'warn', 16, 'middle', 600) + text(360, 20, '都先交给数据库', 'accent', 16, 'middle', 600)
for x0, col in ((112, 'warn'), (360, 'accent')):
    for dx, nm in ((-56, '程序 A'), (56, '程序 B')): b += box(x0 + dx - 44, 36, 88, 34, 'fg', 1.6) + text(x0 + dx, 58, nm, 'fg', 15, 'middle')
b += arrow(66, 74, 92, 190, 'warn') + arrow(158, 74, 132, 190, 'warn') + doc(112, 194, '文件')
b += arrow(312, 74, 336, 112, 'fg') + arrow(408, 74, 384, 112, 'fg') + text(318, 100, '一句话', 'muted', 14, 'end') + text(402, 100, '一句话', 'muted', 14)
b += rect(296, 114, 128, 38, 'accent', .14, 6) + box(296, 114, 128, 38, 'accent', 2) + text(360, 138, '数据库', 'accent', 16, 'middle', 600) + arrow(360, 154, 360, 190, 'accent') + doc(360, 194, '文件')
figs['fig1'] = fig(480, 266, '左边两个程序直接改同一个文件，右边两个程序都把要求交给数据库，只有数据库碰文件', b, '图 1　看箭头：左边谁都能直接改文件；右边只有数据库碰文件，别的程序只能递话。')

# 图 2：表
TC = [('id', 44, 'm'), ('name', 72, 'l'), ('body', 164, 'l'), ('likes', 62, 'm')]
def st2(i, j): return {'col': 'accent', 'weight': 600} if j == 0 else {}
t, ym, xr = table(58, 44, TC, MSGS, style=st2)
b = rect(59, 44 + 27 * 4, 340, 27, 'accent', .14, 0) + t
b += text(80, 32, '主键', 'accent', 15, 'middle', 600) + line(174, 36, 338, 36, 'muted') + line(174, 36, 174, 41, 'muted') + line(338, 36, 338, 41, 'muted') + text(256, 28, '一列', 'muted', 15, 'middle')
b += text(410, ym[3] + 5, '一行', 'accent', 15)
figs['fig2'] = fig(480, 44 + 27 * 9 + 6, '8 条留言存成一张 4 列 8 行的表', b, '图 2　留言表 <code>messages</code>。横着读是一条留言，竖着读是同一种信息；蓝色的编号不重复。')

# 图 3：FROM → WHERE → SELECT
R3 = [(m[0], m[1], m[2]) for m in MSGS]; hitr = [i for i, m in enumerate(MSGS) if m[1] == '小陈']
t, ym, xr = table(8, 34, [('id', 32, 'm'), ('name', 54, 'l'), ('body', 140, 'l')], R3, size=14, style=lambda i, j: {} if i < 0 else ({'col': 'accent', 'weight': 600 if j == 1 else None} if i in hitr else {'col': 'muted', 'op': .75}))
b = ''.join(rect(9, 34 + 27 * (i + 1), 224, 27, 'accent', .14, 0) for i in hitr) + t
out3 = [(MSGS[i][0], MSGS[i][2]) for i in hitr]
t2, ym2, _ = table(296, 88, [('id', 32, 'm'), ('body', 140, 'l')], out3, size=14, frame='accent', style=lambda i, j: {} if i < 0 else {'col': 'fg'})
b += t2 + text(8, 22, '① FROM：这张表', 'fg', 15) + text(296, 58, '③ SELECT：', 'fg', 15) + text(296, 78, '只要这两列', 'fg', 15)
b += arrow(238, ym2[1], 290, ym2[1], 'accent') + text(8, 34 + 27 * 9 + 22, '② WHERE：只留 name 是「小陈」的行（蓝色）', 'accent', 15)
figs['fig3'] = fig(480, 34 + 27 * 9 + 34, '查询的三步：选定一张表，留下名字是小陈的三行，只取编号和内容两列', b, '图 3　三步把一张大表变成一张小表：先选表，再留行，最后留列。')

# 图 4：加、改、删之后
R4 = [list(m) for m in MSGS] + [list(AFTER[-1])]; R4[1][3] = 11
def st4(i, j): return {'col': 'warn', 'strike': True} if i == 4 else {'col': 'accent', 'weight': 600} if i == 8 or (i == 1 and j == 3) else {}
t, ym, xr = table(20, 8, TC, R4, style=st4)
b = rect(21, 8 + 27 * 5, 340, 27, 'warn', .12, 0) + rect(21, 8 + 27 * 9, 340, 26, 'accent', .14, 0) + rect(21 + 280, 8 + 27 * 2, 60, 27, 'accent', .14, 0) + t
b += text(372, ym[1] + 5, '改：10 → 11', 'accent', 15) + text(372, ym[4] + 5, '删', 'warn', 15) + text(372, ym[8] + 5, '加', 'accent', 15)
figs['fig4'] = fig(480, 8 + 27 * 10 + 6, '三句话之后的表：编号 2 的赞变成 11，编号 5 被删掉，末尾多了编号 9', b, '图 4　三句话各动了一处。编号 5 删掉以后，后面的编号不会往前挪。')

# 图 5：看了几行
def eye(cx, cy, col): return f'<path d="M{cx-9} {cy} Q{cx} {cy-9} {cx+9} {cy} Q{cx} {cy+9} {cx-9} {cy} z" {S_(col, 1.5)}/><circle cx="{cx}" cy="{cy}" r="2.6" {C(col)}/>'
b = ''
for x0, ttl, seen, good, tot in ((8, "WHERE name = '小陈'", range(8), hitr, '看 8 行，交回 3 行'), (258, 'WHERE id = 5', [4], [4], '看 1 行，交回 1 行')):
    b += text(x0, 20, ttl, 'fg', 15, weight=600)
    t, ym, xr = table(x0 + 34, 32, [('id', 40, 'm'), ('name', 74, 'l')], [(m[0], m[1]) for m in MSGS], H=26, style=lambda i, j: {} if i < 0 else {'col': 'accent', 'weight': 600} if i in good else {'col': 'fg' if i in seen else 'muted', 'op': None if i in seen else .5})
    b += ''.join(rect(x0 + 35, 32 + 26 * (i + 1), 112, 26, 'accent', .14, 0) for i in good) + t
    for i in seen: b += eye(x0 + 15, ym[i], 'accent' if i in good else 'muted')
    for i in seen:
        b += text(xr + 8, ym[i] + 5, '是' if i in good else '不是', 'accent' if i in good else 'muted', 14)
    b += text(x0, 32 + 26 * 9 + 24, tot, 'accent' if len(seen) == 1 else 'warn', 15, weight=600)
figs['fig5'] = fig(480, 32 + 26 * 9 + 34, '按名字找要把 8 行全看一遍，按主键找只看一行', b, '图 5　数一数眼睛：按名字找，8 行都要看；按主键找，直接翻到第 5 行。')

# 图 6：索引和表
def pos_col(x, y, H, n, col='muted'): return ''.join(text(x, y + H * (i + 1) + H / 2 + 5, i + 1, col, 13, 'end') for i in range(n))
H = 28; good = [i for i, (n, _) in enumerate(IDX) if n == '小陈']
b = text(28, 20, '索引 idx_name', 'ok', 15, weight=600) + text(250, 20, '表 messages', 'fg', 15, weight=600)
b += ''.join(rect(29, 30 + H * (i + 1), 118, H, 'accent', .14, 0) for i in good) + ''.join(rect(251, 30 + H * (i + 1), 218, H, 'accent', .14, 0) for i in hitr)
t, y6, x6 = table(28, 30, [('name', 70, 'l'), ('id', 50, 'm')], IDX, H=H, frame='ok', style=lambda i, j: {} if i < 0 else {'col': 'accent', 'weight': 600} if i in good else {}); b += t + pos_col(20, 30, H, 8)
t, y7, _ = table(250, 30, [('id', 32, 'm'), ('name', 52, 'l'), ('body', 136, 'l')], R3, H=H, size=14, style=lambda i, j: {} if i < 0 else {'col': 'accent'} if i in hitr else {'col': 'muted'}); b += t
for i in good: b += arrow(x6 + 3, y6[i], 247, y7[IDX[i][1] - 1], 'accent', 1.8)
figs['fig6'] = fig(480, 30 + H * 9 + 6, '左边是按名字排好序的索引，右边是原来的表，小陈的三条索引各指向表里的一行', b, '图 6　左边的索引（绿框）按名字排好序。同名的挨在一起，顺着编号回到右边的表。')

# 图 7：对半查 3 次
b = ''; H = 28
for k, (lo, hi, m) in enumerate(TR):
    x0 = 30 + k * 156
    b += text(x0 + 56, 20, f'第 {k+1} 次', 'fg', 15, 'middle', 600)
    for i, (nm, idn) in enumerate(IDX):
        y = 32 + i * H; on = lo <= i <= hi
        if i == m: b += rect(x0, y + 2, 112, H - 4, 'accent', .16) + box(x0, y + 2, 112, H - 4, 'accent', 2, 4)
        elif on: b += box(x0, y + 2, 112, H - 4, 'ok', 1.3, 4)
        b += text(x0 + 14, y + 19, f'{nm} {idn}', 'accent' if i == m else 'fg' if on else 'muted', 15, weight=600 if i == m else None, op=None if on else .45)
        b += text(x0 - 6, y + 19, i + 1, 'muted', 13, 'end', op=None if on else .45)
        if i == m: b += text(x0 + 104, y + 19, '看', 'accent', 13, 'end')
    b += text(x0 + 56, 32 + 8 * H + 20, ['小陈，往上找', '小林，往下找', '小陈，就是它'][k], 'accent' if k == 2 else 'muted', 14, 'middle')
figs['fig7'] = fig(480, 32 + 8 * H + 30, '对半查找头一条小陈：先看第 4 条，再看第 2 条，最后看第 3 条', b, '图 7　绿框是还没排除的部分，蓝框是正在看的那一条。每看一次，至少扔掉一半。')

# 图 8：每页 3 条的树
def page(x, y, items, hi=None, fr='ok', w=126):
    s = box(x, y, w, 26 * len(items) + 8, fr, 1.8 if fr != 'line' else 1.4)
    for i, v in enumerate(items):
        if i == hi: s += rect(x + 4, y + 5 + 26 * i, w - 8, 24, 'accent', .16)
        s += text(x + 14, y + 22 + 26 * i, v, 'accent' if i == hi else 'fg', 15, weight=600 if i == hi else None)
    return s
lab_ = lambda e: f'{e[0]} {e[1]}'
xs = [8, 177, 346]
b = page(167, 8, [f'…到 {lab_(p[-1])}' for p in PAGES], hit, 'accent', 146) + text(328, 46, '第 1 层', 'muted', 14) + text(8, 134, '第 2 层', 'muted', 14)
for i, p in enumerate(PAGES): b += page(xs[i], 146, [lab_(e) for e in p], 2 if i == hit else None, 'accent' if i == hit else 'ok')
b += arrow(192, 97, 96, 143, 'line', 1.5) + arrow(288, 97, 384, 143, 'line', 1.5) + arrow(240, 97, 240, 143, 'accent', 2.4)
b += text(71, 254, '第 1 页', 'muted', 14, 'middle') + text(240, 254, '第 2 页', 'accent', 14, 'middle') + text(409, 254, '第 3 页', 'muted', 14, 'middle')
figs['fig8'] = fig(480, 264, '8 条索引分成 3 页，上面再加一页记着每一页的最后一条，找老周只要读两页', b, '图 8　最上面一页记着「每一页到哪里为止」。找老周：先看上面，再进第 2 页，一共读 2 页。')

# 图 9：每页 100 条，三层
b = ''
def pg(x, y, w, col, s, op=None): return (rect(x, y, w, 36, col, op) if op else '') + box(x, y, w, 36, col, 2 if op else 1.4) + text(x + w / 2, y + 23, s, 'accent' if op else 'muted', 14, 'middle')
b += pg(130, 10, 70, 'accent', '1', .16) + text(330, 26, '1 页', 'fg', 15, weight=600) + text(330, 46, '管 100 条', 'muted', 14)
for x, s, on in ((20, '1', 0), (80, '2', 0), (150, '37', 1), (262, '100', 0)): b += pg(x, 96, 44, 'accent' if on else 'ok', s, .16 if on else None)
b += text(137, 119, '…', 'muted', 15, 'middle') + text(228, 119, '…', 'muted', 15, 'middle') + text(330, 112, '100 页', 'fg', 15, weight=600) + text(330, 132, '管 10,000 条', 'muted', 14)
for x, s, w, on in ((8, '1', 40, 0), (92, '3,642', 60, 1), (240, '10,000', 70, 0)): b += pg(x, 182, w, 'accent' if on else 'ok', s, .16 if on else None)
b += text(70, 205, '…', 'muted', 15, 'middle') + text(196, 205, '…', 'muted', 15, 'middle') + text(330, 198, '10,000 页', 'fg', 15, weight=600) + text(330, 218, '管 1,000,000 条', 'muted', 14)
b += arrow(165, 48, 171, 93, 'accent', 2.4) + arrow(164, 134, 128, 179, 'accent', 2.4)
for x in (42, 102, 284): b += line(165, 48, x, 94, 'line', 1.2)
figs['fig9'] = fig(480, 226, '每页放 100 条时，三层就能管一百万条，查找一次只读三页', b, '图 9　蓝色是一次查找走过的路：每层只读 1 页，共 3 页，其余的页碰都不用碰。')
assert (37 - 1) * 100 < 3642 <= 37 * 100

# 图 10、12：时间线
LX, MX, RX = 66, 240, 414
def lanes(h):
    s = ''
    for x, n, col in ((LX, '阿敏', 'fg'), (MX, '数据库', 'accent'), (RX, '老周', 'fg')): s += box(x - 42, 8, 84, 30, col, 1.8) + text(x, 29, n, col, 16, 'middle', 600) + line(x, 38, x, h, 'line', 1.5, '4 4')
    return s
def val(y, v, col='fg', strong=False): return f'<rect x="{MX-22}" y="{y-14}" width="44" height="28" rx="5" style="fill:var(--{"bg"});stroke:var(--{col});stroke-width:{2.2 if strong else 1.5}"/>' + text(MX, y + 5.5, v, col, 16, 'middle', 600)
def msg(y, x1, x2, col, s):
    a, c = (x1 + 26, x2 - 6) if x1 == MX and x2 > x1 else (x1 - 26, x2 + 6) if x1 == MX else (x1 + 6, x2 - 26) if x2 > x1 else (x1 - 6, x2 + 26)
    return arrow(a, y, c, y, col) + text((a + c) / 2, y - 8, s, col, 15, 'middle')
b = lanes(322) + val(66, 10)
b += msg(66, MX, LX, 'fg', '读到 10') + text(LX, 92, '10 + 1 = 11', 'muted', 14, 'middle') + msg(116, MX, RX, 'fg', '读到 10') + val(116, 10) + text(RX, 142, '10 + 1 = 11', 'muted', 14, 'middle')
b += msg(180, LX, MX, 'warn', '改成 11') + val(180, 11, 'warn') + msg(244, RX, MX, 'accent', '改成 11') + val(244, 11, 'accent') + text(MX + 30, 206, '盖住了', 'warn', 15) + arrow(MX, 228, MX, 197, 'warn', 1.8)
b += text(MX, 300, '两个人点赞，只多了 1 个', 'warn', 16, 'middle', 600)
b = b.replace(line(MX, 38, MX, 322, 'line', 1.5, '4 4'), line(MX, 38, MX, 278, 'line', 1.5, '4 4'))
for x in (LX, RX): b = b.replace(line(x, 38, x, 322, 'line', 1.5, '4 4'), line(x, 38, x, 278, 'line', 1.5, '4 4'))
b = b.replace(text(LX, 92, '10 + 1 = 11', 'muted', 14, 'middle'), text(LX + 8, 92, '10 + 1 = 11', 'muted', 14)).replace(text(RX, 142, '10 + 1 = 11', 'muted', 14, 'middle'), text(RX - 8, 142, '10 + 1 = 11', 'muted', 14, 'end'))
figs['fig10'] = fig(480, 314, '阿敏和老周都读到 10，都写回 11，第二次写盖住了第一次', b, '图 10　从上往下是时间，中间方框是格子里的数。橙色的 11 刚写进去，就被另一个 11 盖住。')
b = lanes(214) + val(66, 10)
b += msg(110, LX, MX, 'accent', 'likes + 1') + val(110, 11, 'accent') + msg(110, RX, MX, 'fg', 'likes + 1') + text(RX - 8, 136, '等前一句做完', 'muted', 14, 'end') + arrow(MX, 126, MX, 164, 'accent', 1.8) + text(MX - 12, 152, '再加 1', 'accent', 15, 'end') + val(180, 12, 'accent', True)
figs['fig12'] = fig(480, 222, '两句加一先后执行，10 变 11 再变 12', b, '图 12　两句同时送到，数据库一句一句做。第二句看到的已经是 11。')

# 图 11：6 种先后
b = text(94, 18, '先 → 后', 'muted', 14) + text(400, 18, '最后', 'muted', 14, 'middle')
for i, (s, r) in enumerate(zip(SEQS, RES)):
    y = 28 + i * 36
    b += text(16, y + 20, i + 1, 'muted', 14)
    for k, (w, a) in enumerate(s):
        x = 40 + k * 78; me = w == '敏'
        b += (rect(x, y, 70, 28, 'line', .5) if not me else '') + box(x, y, 70, 28, 'fg' if me else 'line', 1.4) + text(x + 35, y + 19.5, ('阿敏' if me else '老周') + a, 'fg', 14, 'middle')
    b += text(400, y + 20, r, 'accent' if r == 12 else 'warn', 16, 'middle', 600) + text(424, y + 20, '对' if r == 12 else '丢了', 'accent' if r == 12 else 'warn', 14)
figs['fig11'] = fig(480, 28 + 6 * 36, '两个人读和写的 6 种先后，只有头尾两种得到 12', b, '图 11　两人各读一次、写一次，一共 6 种先后。中间 4 种，两次读都在两次写之前，都丢了一个赞。')

# 图 13：日志的 5 个时刻
b = ''; X = [8, 116, 214, 332]
for x, s in zip(X, ('做完这一步', '日志', '数据文件', '停在这里，重开后')): b += text(x, 20, s, 'muted', 14)
for i, ((nm, j, a, c), r) in enumerate(zip(MOM, REO)):
    y = 32 + i * 42
    b += text(X[0], y + 21, f'{i+1} {nm}', 'fg', 15)
    b += (rect(X[1], y, 80, 32, 'ok', .14) + box(X[1], y, 80, 32, 'ok', 1.8) + text(X[1] + 40, y + 21, f'{j[0]}、{j[1]}', 'ok', 15, 'middle', 600)) if j else (box(X[1], y, 80, 32, 'line', 1.3, dash='4 4') + text(X[1] + 40, y + 21, '没有', 'muted', 14, 'middle'))
    bad_ = a + c != A0 + B0; pr = MOM[i - 1] if i else MOM[0]
    b += box(X[2], y, 100, 32, 'warn' if bad_ else 'line', 1.6) + text(X[2] + 28, y + 21, a, 'warn' if bad_ else 'fg', 15, 'middle', 600 if a != pr[2] else None) + text(X[2] + 72, y + 21, c, 'warn' if bad_ else 'fg', 15, 'middle', 600 if c != pr[3] else None)
    b += text(X[3], y + 21, f'{r[0]} 和 {r[1]}', 'accent', 15, weight=600) + text(X[3] + 66, y + 21, '照日志退回' if j else '', 'ok', 14)
figs['fig13'] = fig(480, 32 + 5 * 42, '事务的五个时刻，每个时刻停电后重开得到的积分', b, '图 13　数字依次是小陈、小林的积分。绿色是日志里抄着的旧值；日志还在，就照它退回。')

# 图 14：两张表用编号连起来
b = text(8, 20, '留言 messages', 'fg', 15, weight=600) + text(316, 20, '用户 users', 'fg', 15, weight=600)
last = (5, 6, 7); H = 27; cols_ = {5: 'fg', 6: 'fg', 7: 'accent'}
b += ''.join(rect(9, 30 + H * (i + 1), 238, H, 'accent', .14, 0) for i in last[2:]) + rect(317, 30 + H * 3 + 27, 154, H, 'accent', .14, 0)
t, ya, xa = table(8, 30, [('id', 30, 'm'), ('user_id', 66, 'm'), ('body', 144, 'l')], MSGS2, H=H, size=14, style=lambda i, j: {} if i < 0 else {'col': 'accent' if i == 7 else 'fg' if i in last else 'muted', 'weight': 600 if j == 1 and i in last else None}); b += t
t, yb, _ = table(316, 57, [('id', 34, 'm'), ('name', 58, 'l'), ('points', 64, 'm')], USERS, H=H, size=14, style=lambda i, j: {} if i < 0 else {'col': 'accent' if i == 2 else 'fg'}); b += t
for i in last: b += arrow(xa + 3, ya[i], 313, yb[MSGS2[i][1] - 1], 'accent' if i == 7 else 'muted', 2.2 if i == 7 else 1.5)
figs['fig14'] = fig(480, 30 + H * 9 + 6, '留言表里记着用户编号，顺着编号到用户表里找到名字', b, '图 14　看蓝色那一行：8 号留言的 <code>user_id</code> 是 3，顺着箭头找到 3 号用户，是阿敏。')

# 图 15：拼接 / 参数化
MF = 14; ch = lambda s: sum(MF if ord(c) > 0x2e7f or c == '…' else MF * (.7 if c.isupper() else .24 if c in " ',." else .36 if c in '()' else .52) for c in s)
def seg(x, y, parts):
    s = ''
    for v, col, bg in parts:
        w = ch(v) + (10 if bg else 6)
        s += (rect(x, y, w, 28, col, .15) if bg else '') + text(x + (5 if bg else 3), y + 19.5, v, col, MF, weight=600 if bg else None); x += w + 2
    return s, x
b = text(8, 20, '拼在一起送', 'warn', 16, weight=600)
s, _ = seg(8, 32, [("… VALUES ('小林', '", 'fg', 0), ('It', 'accent', 1), ("'s 好看", 'warn', 1), ("')", 'fg', 0)]); b += s
b += text(8, 84, '数据库以为：', 'muted', 14) + text(100, 84, '内容是 It，', 'accent', 14) + text(176, 84, '后面都是命令，可是看不懂，报错', 'warn', 14)
b += text(8, 132, '分开送', 'accent', 16, weight=600)
b += box(8, 144, 236, 32, 'fg', 1.5) + text(18, 165, '… VALUES (?, ?)', 'fg', 15) + text(8, 200, '先读命令，意思定死', 'muted', 14)
b += rect(300, 144, 56, 32, 'accent', .15) + box(300, 144, 56, 32, 'accent', 1.6) + text(328, 165, '小林', 'accent', 15, 'middle') + rect(368, 144, 100, 32, 'accent', .15) + box(368, 144, 100, 32, 'accent', 1.6) + text(418, 165, BODY, 'accent', 15, 'middle')
b += arrow(296, 160, 250, 160, 'accent') + text(300, 200, '再填空，全是内容', 'accent', 14)
figs['fig15'] = fig(480, 210, '拼接时用户的话有一半被当成命令，参数化时命令和内容分开送', b, "图 15　蓝色是数据库当成内容的，橙色是本来是内容、却被当成命令的。分开送，就不会有橙色。")

# ———— 输出 ————
toy = {'msgs': MSGS, 'users': USERS, 'idx': IDX, 'hits': ME['hits'], 'big': BIG_N, 'tip': TIP, 'moments': MOM, 'body': BODY}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/database-basics/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    assert '/*TOY*/' in lab2; LAB.write_text(lab2, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items():
    assert '\n\n' not in v and '{{' + k + '}}' in src, k
    src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
# 公式里的千分位逗号写成 {,}，不然 KaTeX 会在逗号后面多空一截（代码块和图不动）
def comma(m): return re.sub(r'(?<=\d),(?=\d{3})', '{,}', m.group(0))
src = ''.join(b if b.startswith(('```', '<figure')) else re.sub(r'(?<!\\)\$\$.*?\$\$|(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$', comma, b, flags=re.S) for b in re.split(r'(```.*?```|<figure.*?</figure>)', src, flags=re.S))
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/database-basics.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False, indent=1))
