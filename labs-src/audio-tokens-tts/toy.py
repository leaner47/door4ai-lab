"""《音频 token 与语音合成》一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/audio-tokens-tts/toy.py
  → 生成 src/content/blog/audio-tokens-tts.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/audio-tokens-tts/toy.json，并把它和 core.js、demo.js 写进 public/labs/audio-tokens-tts/index.html
合成语音的码本和写编号的小模型由 train.mjs 训练（写出 codec.js），文章里引用的结果由 verify.mjs 重新算（写出 verify.json）。
颜色整讲固定：蓝 = 原来的向量，绿 = 码字，橙 = 剩下的（误差）。
"""
import itertools, json, math, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
VER = json.loads((HERE / 'verify.json').read_text(encoding='utf-8'))

# ———— 三张小码本：四个点，编号都从右上角开始逆时针数 ————
SG = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
BOOKS = [[(s * a, s * b) for a, b in SG] for s in (2, 1, 0.5)]
X0 = (2.3, -0.8)
R1 = lambda v: round(v, 10)
def d2(a, b): return R1(sum((u - v) ** 2 for u, v in zip(a, b)))
def nearest(x, book): return min(range(len(book)), key=lambda j: (d2(x, book[j]), j))
def rvq(x, books):
    r = x; codes = []; res = [r]; errs = []; dist = []
    for b in books:
        dist.append([d2(r, c) for c in b]); j = nearest(r, b); codes.append(j)
        r = tuple(R1(u - v) for u, v in zip(r, b[j])); res.append(r); errs.append(R1(sum(v * v for v in r)))
    return dict(codes=codes, res=res, errs=errs, dist=dist, q=tuple(R1(u - v) for u, v in zip(x, r)))
Q = rvq(X0, BOOKS)
assert Q['codes'] == [3, 0, 1] and Q['errs'] == [1.53, 0.53, 0.13] and Q['q'] == (2.5, -0.5)
XP = (-1.2, 3.4); QP = rvq(XP, BOOKS)

# ———— 16 个向量：三层码本正好都是它们的 k-means 结果 ————
MUL2 = {0: 0, 1: 2, 2: 3, 3: 1}; TAIL = [(-.2, -.3), (.4, -.1), (-.3, .1), (.1, .3)]
PTS = []
for c in range(4):
    for q in range(4):
        a, b = c ^ 3, q; g = (a ^ b) ^ 1; h = a ^ MUL2[b]
        PTS.append(tuple(round(2 * SG[c][i] + SG[q][i] + .5 * SG[g][i] + TAIL[h][i], 1) for i in (0, 1)))
        assert rvq(PTS[-1], BOOKS)['codes'] == [c, q, g]
assert PTS[12] == X0
def km(X, B):
    own = [nearest(x, B) for x in X]; err = sum(d2(x, B[o]) for x, o in zip(X, own)) / len(X); nx = []
    for j in range(len(B)):
        g = [x for x, o in zip(X, own) if o == j]
        nx.append(tuple(R1(sum(v) / len(g)) for v in zip(*g)) if g else B[j])
    return own, err, nx
START = [(0.5, 1.2), (-0.1, 1.2), (-0.5, 0.0), (1.6, 0.1)]
ROUNDS = [START]; HIST = []
while True:
    own, err, nx = km(PTS, ROUNDS[-1]); HIST.append((own, err))
    if nx == ROUNDS[-1]: break
    ROUNDS.append(nx)
assert ROUNDS[-1] == BOOKS[0] and len(ROUNDS) == 3
def km_end(B):                                     # 换一组起点，走到不动为止，返回停下时的误差
    while True:
        _, err, nx = km(PTS, B)
        if max(d2(a, b) for a, b in zip(nx, B)) < 1e-12: return err
        B = nx
KENDS = [km_end([PTS[i] for i in c]) for c in itertools.combinations(range(16), 4)]   # 从 16 个向量里挑 4 个当起点，全部 1820 种
LAYER_ERR = [sum(sum(v * v for v in x) for x in PTS) / 16]; res = PTS
for bk in BOOKS:                                   # 第二、三张表：剩下的向量按这张表分组，平均值正好就是表里的点
    own, err, nx = km(res, bk); assert all(d2(a, b) < 1e-12 for a, b in zip(nx, bk)); LAYER_ERR.append(err)
    res = [tuple(R1(u - v) for u, v in zip(x, bk[o])) for x, o in zip(res, own)]

# ———— 错开写：4 格 × 3 层的小例子，和 2 s、10 s 的真实规模 ————
FR = [PTS[12], PTS[0], PTS[4], PTS[9]]; CODES = [rvq(x, BOOKS)['codes'] for x in FR]
T_, L_ = 4, 3
flat = {(t, k): t * L_ + k + 1 for t in range(T_) for k in range(L_)}
dly = {(t, k): t + k + 1 for t in range(T_) for k in range(L_)}
STEPMS = 12

# ———— 文中数字 ————
def m(v, d=2):
    s = f'{v:.{d}f}'; s = s.rstrip('0').rstrip('.') if '.' in s else s
    return '0' if s in ('-0', '') else s
sq = lambda d: f'{m(d*d)}'
def par(v): return f'({m(v[0])},\\ {m(v[1])})'
def drow(r, book):
    out = []
    for j, c in enumerate(book):
        a, b = R1(r[0] - c[0]), R1(r[1] - c[1])
        out.append(f'| {j} | ${par(c)}$ | ${par((a, b))}$ | ${sq(a)} + {sq(b)} = {m(a*a+b*b)}$ |')
    return '\n'.join(out)
V = VER; hi, tk, be = V['high']['rows'], V['talk']['rows'], V['bell']['rows']
mid = lambda a: sorted(a)[len(a) // 2 - 1] / 2 + sorted(a)[len(a) // 2] / 2
N = {
    'dt1': drow(Q['res'][0], BOOKS[0]), 'dt2': drow(Q['res'][1], BOOKS[1]), 'dt3': drow(Q['res'][2], BOOKS[2]),
    'hz_low': m(V['tts']['low']['prompt'], 0), 'hz_high': m(V['tts']['high']['prompt'], 0),
    'lo_a': m(min(V['tts']['low']['hz']), 0), 'lo_b': m(max(V['tts']['low']['hz']), 0),
    'hi_a': m(min(V['tts']['high']['hz']), 0), 'hi_b': m(max(V['tts']['high']['hz']), 0),
    'no_a': m(min(V['tts']['none']['hz']), 0), 'no_b': m(max(V['tts']['none']['hz']), 0),
    'len_a': str(min(V['tts']['low']['len'])), 'len_b': str(max(V['tts']['low']['len'])),
    'w_ok': str(V['words']['ok']), 'w_n': str(V['words']['n']),
    'h1db': m(hi[0][0], 1), 'h1st': m(hi[0][1], 1), 'h3db': m(hi[2][0], 1), 'h3st': m(hi[2][1], 1), 'h8db': m(hi[7][0], 1), 'h8st': m(hi[7][1], 1),
    'b1db': m(be[0][0], 0), 'b8db': m(be[7][0], 0),
    'x64': f'{2**88:.2e}'.split('e')[0], 'raw': f'{24000*16:,}', 'ratio': f'{24000*16/1100:.0f}',
    'km0': m(HIST[0][1]), 'km1': m(HIST[1][1]), 'km2': m(HIST[2][1], 3),
    'le0': m(LAYER_ERR[0], 3), 'le1': m(LAYER_ERR[1], 3), 'le2': m(LAYER_ERR[2], 3), 'le3': m(LAYER_ERR[3], 3),
    'tkbest': m(min(KENDS), 3), 'tkworst': m(max(KENDS), 3),
    'cmprows': '\n'.join(f"| {r['bits']} | {r['big']} | {r['eBig']:.2f} | {r['small']} | {r['eSmall']:.2f} |" for r in V['cmp']),
    'r1c0': f'$({ROUNDS[1][0][0]:.2f},\\ {ROUNDS[1][0][1]:.2f})$', 'k2a': m(d2(PTS[3], ROUNDS[1][0])), 'k2b': m(d2(PTS[3], ROUNDS[1][3])),
    'kmends': '、'.join(f'{e[-1]:.2f}' for e in V['km'][:4]),
}
assert PTS[3] == (2.2, 1.6)
assert V['cmp'][2]['big'] == 64 and V['cmp'][2]['small'] == 12

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, o=None): return f'style="fill:var(--{v}){f";opacity:{o}" if o is not None else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def mt(x, y, parts, col='fg', size=16, anchor='start'):    # 变量用斜体：[('x','i'),(' = 3','')]
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" {C(col)}>' + ''.join(f'<tspan font-style="italic">{s}</tspan>' if k == 'i' else esc(s) for s, k in parts) + '</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.6, L=10):
    ang = math.atan2(y2-y1, x2-x1); a = 0.42; bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=3, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {C(col, o)}/>'
def box(x, y, w, h, col, sw=1.6, rx=5, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def dot(x, y, r, col): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def ring(x, y, r, col, w=1.8): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {S_(col, w)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
nm = lambda v: m(v).replace('-', '−')
def pt(v): return f'({nm(v[0])}, {nm(v[1])})'
class Plane:                                        # 一块平面：以 (ox, oy) 为左上角，边长 side，坐标从 −lim 到 lim
    def __init__(s, ox, oy, side, lim): s.ox, s.oy, s.side, s.lim = ox, oy, side, lim
    def X(s, v): return s.ox + (v + s.lim) / (2 * s.lim) * s.side
    def Y(s, v): return s.oy + (s.lim - v) / (2 * s.lim) * s.side
    def P(s, p): return s.X(p[0]), s.Y(p[1])
    def axes(s): return line(s.ox, s.Y(0), s.ox + s.side, s.Y(0)) + line(s.X(0), s.oy, s.X(0), s.oy + s.side)

figs = {}
# 图 1：波形切成 80 ms 一格，每格压成一个向量
W = V['wave']; b = ''; x0, wd, y0, amp = 12, 456, 62, 50; n = len(W)
b += f'<polyline points="' + ' '.join(f'{x0 + wd * i / (n - 1):.1f},{y0 - amp * v / max(map(abs, W)):.1f}' for i, v in enumerate(W)) + f'" {S_("fg", 1.1)}/>'
for i in range(4): b += line(x0 + wd * i / 3, 8, x0 + wd * i / 3, 128, 'muted', 1.2, '4 4')
for i, v in enumerate((PTS[1], X0, PTS[0])):
    cx = x0 + wd * (i + .5) / 3; b += text(cx, 130, '80 ms', 'muted', 15, 'middle')
    b += arrow(cx, 140, cx, 168, 'muted', 1.8, 9); b += box(cx - 58, 174, 116, 32, 'accent', 2.4 if i == 1 else 1.4) + text(cx, 196, pt(v), 'accent', 16, 'middle', weight=600 if i == 1 else None)
figs['fig1'] = fig(480, 214, '一段波形切成 80 ms 一格，每格压成一个向量', b, '图 1　一段波形切成 80 ms 一格，每格压成一个向量。波形取自实验 04 的低嗓音，一共 240 ms；向量里的数是示意。')

def book_dots(pl, book, hit=None, r=7, labels=True, size=15):
    s = ''
    for j, c in enumerate(book):
        x, y = pl.P(c); s += dot(x, y, r, 'ok') if j == hit else ring(x, y, r - 1, 'ok', 2)
        if labels: s += text(x + (12 if c[0] > 0 else -12), y + (-8 if c[1] > 0 else 20), f'{j} 号', 'ok', size, 'start' if c[0] > 0 else 'end', weight=600 if j == hit else None)
    return s
# 图 2：第一张表
pl = Plane(80, 10, 320, 4); b = pl.axes(); b += box(pl.ox, pl.oy, pl.side, pl.side, 'line', 1.2, 0)
xx, xy = pl.P(X0); cx, cy = pl.P(BOOKS[0][3]); b += line(xx, xy, cx, cy, 'warn', 3) + book_dots(pl, BOOKS[0], 3, labels=False) + dot(xx, xy, 6, 'accent')
for j, c in enumerate(BOOKS[0]): x, y = pl.P(c); b += text(x, y + 28, f'{j} 号 {pt(c)}', 'ok', 16, 'middle', weight=600 if j == 3 else None)
b += text(xx, xy - 13, pt(X0), 'accent', 16, 'middle') + text(cx - 6, (xy + cy) / 2 + 5, '剩下的', 'warn', 15, 'end')
figs['fig2'] = fig(480, 340, '平面上的四个码字和要编码的向量，最近的是 3 号', b, '图 2　绿色圆圈是码本里的四个点，蓝点是要编码的向量。它落在右下角那一格，离 3 号最近；橙线是没表示出来的部分。')

# 图 3：一张表，点越来越多
b = ''; sd = 144
for i, (step, cnt) in enumerate(((4, 4), (2, 16), (1, 64))):
    pl = Plane(8 + i * 160, 34, sd, 4); b += box(pl.ox, pl.oy, sd, sd, 'line', 1.2, 0); k = int(8 / step); grid = [(-4 + step * (u + .5), -4 + step * (v + .5)) for v in range(k) for u in range(k)]
    j = nearest(X0, grid); e = d2(X0, grid[j])
    for q, c in enumerate(grid): x, y = pl.P(c); b += dot(x, y, (4.5, 4.5, 2.8)[i], 'ok') if q == j else ring(x, y, (4.5, 4, 2.6)[i], 'ok', (1.6, 1.5, 1.2)[i])
    xx, xy = pl.P(X0); cx, cy = pl.P(grid[j]); b += line(xx, xy, cx, cy, 'warn', 2.4) + dot(xx, xy, (3.6, 3.6, 2.4)[i], 'accent')
    b += text(pl.ox + sd / 2, 22, f'{cnt} 个点', 'ok', 16, 'middle', weight=600) + text(pl.ox + sd / 2, 34 + sd + 24, f'误差 {m(e)}', 'warn', 16, 'middle')
    if i: assert abs(e - (0.53, 0.13)[i - 1]) < 1e-9
figs['fig3'] = fig(480, 212, '同一个平面用 4、16、64 个点的表去覆盖', b, '图 3　间隔缩小一半，点数就变成 4 倍。蓝点还是 (2.3, −0.8)，橙线越来越短，到第三块已经短得快看不出来；表越来越大。')

# 图 4：第二层、第三层
b = ''; sd = 204
for i, (k, lim) in enumerate(((1, 2), (2, 1))):
    pl = Plane(16 + i * 244, 34, sd, lim); r = Q['res'][k]; j = Q['codes'][k]; b += box(pl.ox, pl.oy, sd, sd, 'line', 1.2, 0) + pl.axes()
    ox, oy = pl.P((0, 0)); rx, ry = pl.P(r); cx, cy = pl.P(BOOKS[k][j])
    b += line(rx, ry, cx, cy, 'warn', 2, '5 4') + book_dots(pl, BOOKS[k], j, 6, True, 14) + arrow(ox, oy, rx, ry, 'warn', 2.8)
    b += text(pl.ox + sd / 2, 22, f'第{"二三"[k-1]}层：−{lim} 到 {lim}', 'fg', 15, 'middle', weight=600)
    b += text(ox - 7, ry + 34, pt(r), 'warn', 15, 'end') if k == 1 else text((ox + rx) / 2, oy + 21, pt(r), 'warn', 15, 'middle')
figs['fig4'] = fig(480, 250, '第二层对剩下的部分挑最近的点，第三层再挑一次', b, '图 4　橙色箭头是上一层剩下的。左：剩下 (0.3, 1.2)，离 0 号最近。右图放大了一倍（方框只从 −1 画到 1）：又剩下 (−0.7, 0.2)，离 1 号最近。虚线是这一层还没补上的。')

# 图 5：三个码字首尾相接
u = 92; ox, oy = 60, 40
P5 = lambda p: (ox + p[0] * u, oy - p[1] * u); b = line(20, oy, 460, oy) + line(ox, 10, ox, 292)
cur = (0, 0); lab = [('3 号 (2, −2)', -14, 6, 'end'), ('0 号 (1, 1)', 14, 26, 'start'), ('1 号 (−0.5, 0.5)', 12, -2, 'start')]
for k in range(3):
    c = BOOKS[k][Q['codes'][k]]; nx = (cur[0] + c[0], cur[1] + c[1]); a, z = P5(cur), P5(nx); b += arrow(*a, *z, 'ok', 3.2 - .4 * k, 11)
    t, dx, dy, an = lab[k]; b += text((a[0] + z[0]) / 2 + dx, (a[1] + z[1]) / 2 + dy, t, 'ok', 15, an); cur = nx
xx, xy = P5(X0); zx, zy = P5(cur); b += line(xx, xy, zx, zy, 'warn', 3) + dot(xx, xy, 6.5, 'accent') + dot(zx, zy, 5, 'ok')
b += text(xx - 10, xy + 22, '原来 (2.3, −0.8)', 'accent', 15, 'end') + text(zx + 12, zy - 6, '加起来 (2.5, −0.5)', 'ok', 15)
figs['fig5'] = fig(480, 296, '三个码字首尾相接，终点离原来的向量很近', b, '图 5　三个码字首尾相接。走一步近一步，终点 (2.5, −0.5) 离蓝点只差橙色那一小截。')

# 图 6：表要存多少个点
b = ''; cs = 21
b += text(8 + 4 * cs, 22, '一张大表：64 个点', 'fg', 16, 'middle', weight=600)
for v in range(8):
    for w_ in range(8): b += box(8 + w_ * cs + 1.5, 34 + v * cs + 1.5, cs - 3, cs - 3, 'ok', 1.3, 3)
b += text(350, 22, '三张小表：12 个点', 'fg', 16, 'middle', weight=600)
for k in range(3):
    ox = 228 + k * 84
    for v in range(2):
        for w_ in range(2): b += box(ox + w_ * cs + 1.5, 62 + v * cs + 1.5, cs - 3, cs - 3, 'ok', 1.3, 3)
    b += text(ox + cs, 128, f'第{"一二三"[k]}层', 'muted', 15, 'middle')
    if k < 2: b += text(ox + cs * 2 + 21, 89, '+', 'fg', 20, 'middle')
b += mt(350, 166, [('4 × 4 × 4 = 64 种组合', '')], 'ok', 16, 'middle')
figs['fig6'] = fig(480, 210, '一张 64 个点的大表和三张 4 个点的小表要存的点数', b, '图 6　一个方格是一个要存的点。能表示的位置一样多，都是 64 个，都用 6 bit；要存的点，一边 64 个，一边 12 个。')

# 图 7：k-means 三步
b = ''; sd = 148
for i, (B, own, ttl, e) in enumerate(((ROUNDS[0], HIST[0][0], '起点', HIST[0][1]), (ROUNDS[1], HIST[1][0], '搬一轮', HIST[1][1]), (ROUNDS[2], HIST[2][0], '搬两轮', HIST[2][1]))):
    pl = Plane(6 + i * 159, 32, sd, 4.2); b += box(pl.ox, pl.oy, sd, sd, 'line', 1.2, 0)
    for x, o in zip(PTS, own): b += line(*pl.P(x), *pl.P(B[o]), 'warn' if o == 3 else 'line', 1.4 if o == 3 else 1.1)
    for x in PTS: b += dot(*pl.P(x), 2.8, 'accent')
    for j, c in enumerate(B): b += dot(*pl.P(c), 5.6, 'ok')
    b += text(pl.ox + sd / 2, 21, ttl, 'fg', 15, 'middle', weight=600) + text(pl.ox + sd / 2, 32 + sd + 22, f'误差 {m(e, 3)}', 'warn', 15, 'middle')
figs['fig7'] = fig(480, 208, 'k-means：四个码字搬两轮就停在四组点的正中间', b, '图 7　蓝点是 16 个向量，绿点是四个码字，细线连着每个向量和它选的码字，橙色的是选了 3 号的。每一轮，码字搬到自己那组的平均位置。')

# 图 8：真的压一遍（频带强弱 + 音高）
SH = ['line', 'ok']; b = ''; HT = V['heat']; names = ['原来', '只用 1 层', '用 8 层']; pick = [0, 1, 3]; F = len(HT[0]); cw, ch = 5.6, 5.0; gw = F * cw
for i, hidx in enumerate(pick):
    ox = 8 + i * 160; H = HT[hidx]; b += text(ox + gw / 2, 18, names[i], 'fg', 16, 'middle', weight=600)
    base = 92; hz = lambda v: 150 * 2 ** (v[24] / 3); yv = lambda f: base - (f - 170) / 160 * 56
    for src, col, w in (((HT[0], 'accent', 2.2),) if i == 0 else ((HT[0], 'accent', 1.3), (H, 'warn', 2.4))):
        seg = []
        for t in range(F):
            if HT[0][t][25] > .75 and src[t][25] > .75: seg.append(f'{ox + (t + .5) * cw:.1f},{yv(hz(src[t])):.1f}')
            else:
                if len(seg) > 1: b += f'<polyline points="{" ".join(seg)}" {S_(col, w)}/>'
                seg = []
        if len(seg) > 1: b += f'<polyline points="{" ".join(seg)}" {S_(col, w)}/>'
    paths = {}
    for t in range(F):
        for k in range(24):
            s = max(0, min(5, int((H[t][k] + 9) / 5.6 * 6)))
            if s: paths.setdefault(s, []).append(f'M{ox + t * cw:.1f} {106 + (23 - k) * ch:.0f}h{cw}v{ch}h-{cw}z')
    b += box(ox, 106, gw, 24 * ch, 'line', 1, 0)
    for s, p in sorted(paths.items()): b += f'<path d="{"".join(p)}" {C("ok", round(s / 5, 2))}/>'
figs['fig8'] = fig(480, 232, '同一段合成声：原来、用一层码本还原、用八层码本还原', b, f'图 8　同一段 {F} 格（2 s）的合成声。上面的折线是音高，蓝线是原来的，橙线是还原的；下面每一列是一格，24 个频带从低到高，越绿越强。')

# 图 9：文字接在前面，编号往后写
def strip(y, items, h=34):
    s = ''; x = 8
    for t, col, w, dash in items:
        s += box(x, y, w, h, col, 1.8, 5, dash) + text(x + w / 2, y + 22.5, t, col, 15, 'middle'); x += w + 5
    return s
b = text(8, 18, '不给样本', 'fg', 15, weight=600)
b += strip(28, [('今天', 'muted', 46, None), ('天气', 'muted', 46, None), ('不错', 'muted', 46, None), ('开始', 'fg', 46, None)] + [(str(v), 'ok', 26, None) for v in (3, 0, 1, 0, 0, 2)] + [('…', 'ok', 26, '4 4'), ('停', 'fg', 28, None)])
b += text(8, 94, '前面放 3 s 样本', 'fg', 15, weight=600)
b += strip(104, [('样本说的字', 'muted', 88, None), ('今天天气不错', 'muted', 102, None), ('开始', 'fg', 42, None), ('样本的编号', 'accent', 88, None)] + [(str(v), 'ok', 24, None) for v in (3, 0, 1)] + [('…', 'ok', 24, '4 4')])
b += text(8, 164, '灰：文字　蓝：别人给的编号　绿：模型一个个写出来的编号', 'muted', 14)
figs['fig9'] = fig(480, 174, '语音合成的序列：文字在前，声音编号在后', b, '图 9　一整串 token 从左往右写。绿色的每三个是一格：3、0、1 是第一格，0、0、2 是第二格。想要谁的嗓音，就把谁的编号放在绿色的前面。')

# 图 10：逐个写与错开写
b = ''; cw, ch = 46, 34
ox = 60
b += text(8, 18, f'一个个写：{T_*L_} 步', 'fg', 16, weight=600)
cw1 = 34
for (t, k), s in flat.items():
    x = ox + (s - 1) * cw1; y = 30 + k * ch; b += box(x + 1.5, y + 1.5, cw1 - 3, ch - 3, 'ok', 1.6, 4) + text(x + cw1 / 2, y + 22, str(CODES[t][k]), 'ok', 16, 'middle')
for k in range(L_): b += text(ox - 8, 30 + k * ch + 22, f'第 {k+1} 层', 'muted', 14, 'end')
for s in range(1, 13): b += text(ox + (s - .5) * cw1, 30 + 3 * ch + 18, str(s), 'muted', 14, 'middle')
y1 = 196; b += text(8, y1 - 12, f'错开写：{T_+L_-1} 步', 'fg', 16, weight=600)
hs = 3; b += rect(ox + (hs - 1) * cw1, y1, cw1, 3 * ch + 24, 'accent', 5, .16)
for (t, k), s in dly.items():
    x = ox + (s - 1) * cw1; y = y1 + k * ch; b += box(x + 1.5, y + 1.5, cw1 - 3, ch - 3, 'ok', 1.6, 4) + text(x + cw1 / 2, y + 22, str(CODES[t][k]), 'ok', 16, 'middle')
for k in range(L_): b += text(ox - 8, y1 + k * ch + 22, f'第 {k+1} 层', 'muted', 14, 'end')
for s in range(1, 7): b += text(ox + (s - .5) * cw1, y1 + 3 * ch + 18, str(s), 'muted', 14, 'middle')
b += text(ox + 6 * cw1 + 18, y1 + 42, '第 3 步同时写三个：', 'accent', 15) + text(ox + 6 * cw1 + 18, y1 + 66, '第 3 格的第 1 层', 'accent', 15) + text(ox + 6 * cw1 + 18, y1 + 88, '第 2 格的第 2 层', 'accent', 15) + text(ox + 6 * cw1 + 18, y1 + 110, '第 1 格的第 3 层', 'accent', 15)
figs['fig10'] = fig(480, y1 + 3 * ch + 28, '四格三层的编号：一个个写要 12 步，错开写要 6 步', b, '图 10　四格声音、每格三个编号，横轴是模型走到第几步。错开写时，每往下一层就晚一步。')

# 图 11：先定长度，一次画完
b = ''
def cells(y, fills, col='ok'):
    s = ''
    for i, o in enumerate(fills): s += box(98 + i * 45, y, 41, 28, col if o else 'line', 1.6, 4, None if o else '4 4') + (rect(98 + i * 45 + 3, y + 3, 35, 22, col, 2, o) if o else '')
    return s
b += text(8, 18, '往后写：写到自己觉得念完，写下「停」', 'fg', 15, weight=600)
for r, nfill in enumerate((2, 5, 7)):
    y = 30 + r * 36; b += text(90, y + 20, ('先', '再', '最后')[r], 'muted', 15, 'end') + cells(y, [.75] * nfill + [0] * (8 - nfill))
    if nfill == 7: b += text(98 + 7 * 45 + 20.5, y + 20, '停', 'fg', 15, 'middle', weight=600)
b += text(8, 164, '一次画完：先定好 7 格，全部格子一起从噪声变清楚', 'fg', 15, weight=600)
for r, o in enumerate((.15, .4, .75)):
    y = 176 + r * 36; b += text(90, y + 20, ('噪声', '一半', '画完')[r], 'muted', 15, 'end') + cells(y, [o] * 7)
figs['fig11'] = fig(480, 288, '两条路：一格格往后写，或者先定长度再一次画完', b, '图 11　上：一格一格往右长，多长由「停」决定。下：格子数一开始就定死，每一步所有格子一起变清楚。')

# 图 12：边写边放，跟不跟得上
b = ''; msx = lambda t: 70 + t * 0.62
def track(y0, ttl, per, first, col, show=6):
    s = text(8, y0, ttl, 'fg', 15, weight=600); yw, yp = y0 + 12, y0 + 46
    s += text(62, yw + 18, '写', 'muted', 15, 'end') + text(62, yp + 18, '放', 'muted', 15, 'end')
    free = 0
    for f in range(show):
        done = first + f * per; a = done - (first if f == 0 else per); x1, x2 = msx(a), min(msx(done), 474)
        if x1 < 474: s += rect(x1 + 1, yw, x2 - x1 - 2, 26, 'ok', 3, .55) + (text((x1 + x2) / 2, yw + 18.5, str(f + 1), 'fg', 14, 'middle') if x2 - x1 > 12 else '')
        st = max(done, free)
        if f and st > free + 1e-9 and msx(free) < 474: s += rect(msx(free), yp, min(msx(st), 474) - msx(free), 26, 'warn', 0)
        free = st + 80; x1, x2 = msx(st), min(msx(free), 474)
        if x1 < 474: s += box(x1 + 1, yp, x2 - x1 - 2, 26, 'accent', 1.6, 3) + (text((x1 + x2) / 2, yp + 18.5, str(f + 1), 'accent', 14, 'middle') if x2 - x1 > 12 else '')
    return s
b += track(18, f'一个个写：每格 8 步，8 × {STEPMS} = {8*STEPMS} ms', 8 * STEPMS, 8 * STEPMS, 'ok')
b += track(124, f'错开写：第一格 {8*STEPMS} ms，之后每格只要 {STEPMS} ms', STEPMS, 8 * STEPMS, 'ok', 6)
b += line(70, 212, 474, 212, 'muted', 1.2)
for t in range(0, 601, 100): b += line(msx(t), 208, msx(t), 216, 'muted', 1.2) + (text(msx(t), 232, f'{t}' + (' ms' if t == 600 else ''), 'muted', 14, 'middle'))
figs['fig12'] = fig(480, 238, '边写边放：一个个写会断音，错开写不会', b, f'图 12　每一步 {STEPMS} ms（示意）。绿色是写第几格，蓝框是放第几格。上面写一格要 96 ms，放一格只有 80 ms，每放完一格就有一小段没声音（橙色）。下面那几根细条是第 2 到第 6 格。')

# ———— 输出 ————
toy = {'x': X0, 'books': BOOKS, 'pts': PTS, 'start': START, 'codes4': CODES, 'stepms': STEPMS}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
LAB = ROOT / 'public/labs/audio-tokens-tts/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8')
    core = (HERE / 'core.js').read_text(encoding='utf-8') + (HERE / 'demo.js').read_text(encoding='utf-8')
    lab = re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda _: '/*CORE*/\n' + core + '/*ENDCORE*/', lab, flags=re.S)
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    assert '/*CORE*/' in lab and '/*TOY*/' in lab; LAB.write_text(lab, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/audio-tokens-tts.md').write_text(src, encoding='utf-8')
print({k: v for k, v in N.items() if not k.startswith('dt')}); print('练习', XP, QP); print('四格的编号', CODES); print('起点', START, 'ROUND1', ROUNDS[1])
