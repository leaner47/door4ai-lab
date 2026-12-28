"""Muon 一讲的贯穿算例：文章分镜图、文中数字与实验 01/03/04/06 共用这组数。
运行：python3 labs-src/muon-optimizer/toy.py（只用标准库；会调用 node 跑 lab_numbers.mjs）
  → 把算例写进 public/labs/muon-optimizer/index.html 里 /*TOY*/…/*END*/ 与 <!--N5-->…<!--/N5--> 之间
  → 用实验页自己的计算核心算出实验读数（lab_numbers.mjs）
  → 生成 src/content/blog/muon-optimizer.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
"""
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LAB = ROOT / 'public/labs/muon-optimizer/index.html'

# ———— 贯穿算例：两条样本，输出应该等于输入，W 从全 0 出发 ————
A, B = (3, 3), (1, -1)
outer = lambda u, v: [[p * q for q in v] for p in u]
mv = lambda W, x: tuple(sum(w * t for w, t in zip(r, x)) for r in W)
mm = lambda P, Q: [[sum(P[i][k] * Q[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
tr_ = lambda P: [list(c) for c in zip(*P)]
lin = lambda a, P, b, Q: [[a * p + b * q for p, q in zip(r, s)] for r, s in zip(P, Q)]
fro = lambda P: math.sqrt(sum(v * v for r in P for v in r))
SA, SB = outer(A, A), outer(B, B)            # W = 0 时 t − y 就是 t，下坡方向是 (t − y) xᵀ
M = lin(.5, SA, .5, SB); assert M == [[5, 4], [4, 5]]
assert mv(M, (1, 1)) == (9, 9) and mv(M, (1, -1)) == (1, -1)
NORM = fro(M); assert abs(NORM ** 2 - 82) < 1e-12
stretch = lambda P: (P[0][0] + P[0][1], P[0][0] - P[0][1])      # 只用于 (p, q; q, p) 这种表
loss = lambda a, b: (9 * (a - 1) ** 2 + (b - 1) ** 2) / 2
# 迭代：一个数，和矩阵
C3, KJ, P2 = (1.5, -.5, 0), (3.4445, -4.7750, 2.0315), (2, -1.5, .5)
f = lambda c, x: c[0] * x + c[1] * x ** 3 + c[2] * x ** 5
def iters(x, rec):
    o = [x]
    for c in rec: o.append(f(c, o[-1]))
    return o
V4 = [KJ] * 8 + [P2] * 2
S9, S1 = 9 / NORM, 1 / NORM
SLOW9, SLOW1, FAST9, FAST1 = iters(S9, [C3] * 10), iters(S1, [C3] * 10), iters(S9, V4), iters(S1, V4)
X = [[v / NORM for v in r] for r in M]; XS = [X]
for _ in range(8): X = lin(1.5, X, -.5, mm(mm(X, tr_(X)), X)); XS.append(X)
for k, P in enumerate(XS):                                       # 矩阵迭代和逐个数迭代必须是同一回事
    a, b = stretch(P); assert abs(a - SLOW9[k]) < 1e-9 and abs(b - SLOW1[k]) < 1e-9
XXT = mm(XS[0], tr_(XS[0])); XXX = mm(XXT, XS[0])
N_ = [[5, 4], [-4, -5]]; assert mv(N_, (1, 1)) == (9, -9) and mv(N_, (1, -1)) == (1, 1) and mv(tr_(N_), (1, -1)) == (9, 9) and mv(tr_(N_), (1, 1)) == (1, -1)
assert mv(mm(mm(N_, tr_(N_)), N_), (1, 1)) == (729, -729) and mv(mm(mm(N_, N_), N_), (1, 1)) == (81, -81)
# 普通梯度下降
def gd(eta, n, s2=9):
    a = b = 0; o = [(a, b)]
    for _ in range(n): a, b = a + eta * s2 * (1 - a), b + eta * (1 - b); o.append((a, b))
    return o
hit = lambda t: next((i for i, (a, b) in enumerate(t) if abs(a - 1) <= .1 + 1e-9 and abs(b - 1) <= .1 + 1e-9), None)
GD1, GD2 = gd(.1, 40), gd(.2, 40); assert hit(GD1) == 22 and hit(GD2) == 11 and hit(gd(2 / 101, 400, 100)) == 116
best = min((hit(gd(e / 1000, 60)) or 999, e / 1000) for e in range(1, 222)); assert best[0] == 11    # 没有更快的学习率

# ———— 写进实验页，再用实验页自己的核心算读数 ————
toy = {'A': A, 'B': B, 'M': [5, 4, 4, 5], 'eta': .1}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
def put(s, a, z, v):
    assert a in s and z in s, a
    return s[:s.index(a) + len(a)] + v + s[s.index(z):]
LAB.write_text(put(LAB.read_text(encoding='utf-8'), '/*TOY*/', '/*END*/', json.dumps(toy)), encoding='utf-8')
R = json.loads(subprocess.run(['node', str(HERE / 'lab_numbers.mjs')], capture_output=True, text=True, check=True).stdout)
E4 = R['e4']
assert E4['gd']['hit'] == 22 and E4['gd2']['hit'] == 11 and E4['muon']['hit'] == 9 and E4['muon100']['hit'] == 9 and E4['gd100']['hit'] == 116
ADAMHIT = E4['adam']['hit']; assert ADAMHIT == 31
for i, (a, b) in enumerate(E4['gd']['tr'][:23]): assert abs(a - GD1[i][0]) < 1e-9 and abs(b - GD1[i][1]) < 1e-9
def bests(dec): return {k: [min(v for v in r[k] if v is not None) * 100 for r in R['e5'][dec]] for k in ('sgd', 'adam', 'muon')}
B1, B0 = bests('1'), bests('0')
rng_ = lambda v: f'{min(v):.1f}% 到 {max(v):.1f}%'
for D in (B1, B0): assert all(m < a < s for m, a, s in zip(D['muon'], D['adam'], D['sgd']))    # 三组随机数里排名都一样
RAT1 = [a / m for a, m in zip(B1['adam'], B1['muon'])]; RAT0 = [a / m for a, m in zip(B0['adam'], B0['muon'])]
half = {k: [sum(1 for x in v if x > .5) for v in s.values()] for k, s in R['spec'].items()}
note5 = (f'换 3 组随机数、每种优化器只取 6 档里最好的一档，训练完的误差（在全部 512 条训练数据上算）：输入差 16 倍时，SGD {rng_(B1["sgd"])}，Adam {rng_(B1["adam"])}，Muon {rng_(B1["muon"])}；'
         f'输入一样强时，依次是 {rng_(B0["sgd"])}、{rng_(B0["adam"])}、{rng_(B0["muon"])}。输入一样强，更新量照样又扁又长，所以差距只小了一点。'
         '三个权重矩阵都用 Muon（动量 0.9，快系数 5 次），偏置用 Adam。步数相同，但 Muon 每步要多算几次矩阵乘法。这是一个 1,208 个参数的小网络，倍数不能搬到大模型上。')
assert 16 * 24 + 24 + 24 * 24 + 24 + 24 * 8 + 8 == 1208
LAB.write_text(put(LAB.read_text(encoding='utf-8'), '<!--N5-->', '<!--/N5-->', note5), encoding='utf-8')

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def num(v, d=2):
    if abs(v) < 0.5 * 10 ** -d: return '0'
    t = f'{v:.{d}f}'
    if '.' in t: t = t.rstrip('0').rstrip('.')
    return t.replace('-', '−')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    parts = [(s, '')] if isinstance(s, str) else s
    body = ''.join((f'<tspan{" font-style=" + chr(34) + "italic" + chr(34) if k == "i" else ""}{" font-size=" + chr(34) + "11" + chr(34) + " dy=" + chr(34) + "-6" + chr(34) if k == "sup" else ""}>{esc(t)}</tspan>' if k else esc(t)) for t, k in parts)
    w = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{w} {C(col)}>{body}</text>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{max(h, 1):.1f}" rx="{rx}" {C(col)}' + (f' opacity="{op}"' if op else '') + '/>'
def box(x, y, w, h, col, sw=1.6, rx=6): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw)}/>'
def dot(x, y, col, r=4.5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def poly(pts, col, w=2.5, dash=None, close=False, fill=None):
    d = 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + ('Z' if close else '')
    st = f'stroke:var(--{col});stroke-width:{w};stroke-linejoin:round{";stroke-dasharray:" + dash if dash else ""};fill:' + (f'var(--{fill});fill-opacity:.12' if fill else 'none')
    return f'<path d="{d}" style="{st}"/>'
def arrow(x1, y1, x2, y2, col, w=2.5, dash=None):
    ang = math.atan2(y2 - y1, x2 - x1); L = min(11, .7 * math.hypot(x2 - x1, y2 - y1)); a = 0.42
    bx, by = x2 - L * 0.8 * math.cos(ang), y2 - L * 0.8 * math.sin(ang)
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def fig(w, h, label, body, cap): return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
RING = [(math.cos(i * math.pi / 36), math.sin(i * math.pi / 36)) for i in range(72)]
def ellipse(P, cx, cy, u, col='fg', w=2.2): return poly([(cx + p[0] * u, cy - p[1] * u) for p in (mv(P, r) for r in RING)], col, w, None, True, col)
def circ(cx, cy, r, col='muted'): return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" {S_(col, 1.4, "4 4")}/>'
H2 = math.sqrt(.5)
def cells(x, y, P, cw=44, ch=34, size=17, cols=None):
    s = ''
    for i in range(len(P)):
        for j in range(2):
            v = P[i][j]; c = cols[i][j] if cols else 'fg'
            s += box(x + j * cw, y + i * ch, cw, ch, 'line', 1.4, 0) + text(x + j * cw + cw / 2, y + i * ch + ch / 2 + 6, v if isinstance(v, str) else num(v), c, size, 'middle')
    return s
figs = {}

# 图 1：两条样本
ox, oy, u = 150, 172, 46
b = arrow(ox - 60, oy, ox + 3.7 * u, oy, 'line', 1.5) + arrow(ox, oy + 62, ox, oy - 3.4 * u, 'line', 1.5)
for k in (1, 2, 3): b += text(ox + k * u, oy + 20, str(k), 'muted', 14, 'middle') + text(ox - 10, oy - k * u + 5, str(k), 'muted', 14, 'end')
b += arrow(ox, oy, ox + 3 * u, oy - 3 * u, 'warn', 3.5) + arrow(ox, oy, ox + u, oy + u, 'accent', 3.5)
b += text(ox + 3 * u + 14, oy - 3 * u + 10, '样本 A：(3, 3)', 'warn', 16, weight=600) + text(ox + u + 12, oy + u + 8, '样本 B：(1, −1)', 'accent', 16, weight=600)
figs['fig1'] = fig(480, 240, '两条样本的输入画成箭头，样本 A 长，样本 B 短，互相垂直', b, '图 1　两条样本的输入。A 沿着「两个数一起变大」的方向，很长；B 沿着「一个大一个小」的方向，很短。')

# 图 2：两张外积表平均成 M
b = text(62, 22, '样本 A', 'warn', 16, 'middle', 600) + cells(18, 36, SA, cols=[['warn'] * 2] * 2) + text(126, 76, '+', 'fg', 20, 'middle')
b += text(190, 22, '样本 B', 'accent', 16, 'middle', 600) + cells(146, 36, SB, cols=[['accent'] * 2] * 2) + text(290, 76, '÷ 2　=', 'fg', 18, 'middle')
b += text(392, 22, [('更新量 ', ''), ('M', 'i')], 'fg', 16, 'middle', 600) + cells(348, 36, M)
b += text(8, 78, '(', 'muted', 30) + text(238, 78, ')', 'muted', 30)
figs['fig2'] = fig(480, 116, '两条样本的外积表相加除以二，得到更新量 5 4 4 5', b, '图 2　每条样本给出一张表，平均起来就是这一步的更新量。A 要四格都加大；B 要对角线加大、另外两格减小，但它的声音小得多。')

# 图 3：圆被 M 拉成椭圆
cx, cy, u = 190, 142, 14.5; b = line(cx - 170, cy, cx + 270, cy, 'line') + line(cx, 8, cx, 276, 'line') + ellipse(M, cx, cy, u) + circ(cx, cy, u)
b += arrow(cx, cy, cx + 5 * u, cy - 4 * u, 'muted', 2.2) + text(cx + 5 * u + 34, cy - 4 * u + 20, '(1, 0) 变成 (5, 4)', 'muted', 15)
b += line(cx + 5 * u + 4, cy - 4 * u + 3, cx + 5 * u + 30, cy - 4 * u + 14, 'muted', 1)
b += arrow(cx, cy, cx + 9 * H2 * u, cy - 9 * H2 * u, 'warn', 3.5) + text(cx + 9 * H2 * u + 10, cy - 9 * H2 * u + 2, '(1, 1) 方向：9 倍', 'warn', 16, weight=600)
b += arrow(cx, cy, cx + H2 * u, cy + H2 * u, 'accent', 3.5) + line(cx + H2 * u + 4, cy + H2 * u + 4, cx + 46, cy + 46, 'accent', 1) + text(cx + 50, cy + 58, '(1, −1) 方向：1 倍', 'accent', 16, weight=600)
figs['fig3'] = fig(480, 284, '虚线小圆经过 M 之后变成又扁又长的椭圆', b, '图 3　虚线小圆是一圈长度为 1 的箭头，椭圆是它们乘上 <i>M</i> 之后的尖端。长的一头 9，短的一头 1。')

# 图 4：普通梯度下降两个方向的进度
def prog(x0, y0, w, h, tr, n, ymax=1.1, r=3.2, ticks=(0, 10, 20), size=14, ybase=0):
    X_ = lambda t: x0 + t / n * w; Y_ = lambda v: y0 + (ymax - v) / (ymax - ybase) * h
    s = line(x0, Y_(0), x0 + w, Y_(0), 'line') + line(x0, Y_(1), x0 + w, Y_(1), 'muted', 1.3, '5 4') + text(x0 - 6, Y_(1) + 5, '1', 'muted', size, 'end') + text(x0 - 6, Y_(0) + 5, '0', 'muted', size, 'end')
    for t in ticks: s += text(X_(t), y0 + h + 20, str(t), 'muted', size, 'middle')
    for j, c in ((0, 'warn'), (1, 'accent')):
        s += poly([(X_(t), Y_(p[j])) for t, p in enumerate(tr[:n + 1])], c, 3.6 if j == 0 else 2)
        if r: s += ''.join(dot(X_(t), Y_(p[j]), c, r + .6 if j == 0 else r) for t, p in enumerate(tr[:n + 1]))
    return s, X_, Y_
s, X_, Y_ = prog(40, 26, 410, 176, GD1, 24, ticks=(0, 1, 2, 5, 10, 15, 22))
b = s + text(X_(2.6), Y_(.84), '方向 (1, 1)：一步就到 0.9', 'warn', 16) + text(X_(9.2), Y_(.36), '方向 (1, −1)：22 步才到 0.9', 'accent', 16) + text(450, 238, '第几步', 'muted', 14, 'end') + line(X_(22), Y_(GD1[22][1]) + 8, X_(22), Y_(0), 'accent', 1.2, '3 4')
figs['fig4'] = fig(480, 244, '普通梯度下降时，两个方向学到的倍数随步数变化', b, '图 4　普通梯度下降，学习率 0.1。纵轴是学到几倍，虚线 1 是正确答案。橙线第 1 步就到 0.9，蓝线每步只补上差距的十分之一。')

# 图 5、图 6：表 → 椭圆，左右对照
def pair(P, Q, mid, tl, trt, lp, lq):
    s = ''
    for x, W, t, (l1, l2) in ((112, P, tl, lp), (368, Q, trt, lq)):
        s += text(x, 20, t, 'fg', 16, 'middle', 600) + cells(x - 40, 32, W, 40, 28, 16)
        a, bb = stretch(W); u = 78 / a; cy = 196; s += line(x - 96, cy, x + 96, cy, 'line') + line(x, cy - 90, x, cy + 90, 'line') + ellipse(W, x, cy, u) + circ(x, cy, 78)
        s += arrow(x, cy, x + a * H2 * u, cy - a * H2 * u, 'warn', 3.4) + text(x + a * H2 * u + 8, cy - a * H2 * u - 4, l1, 'warn', 16, 'start', 600)
        e = bb * H2 * u
        s += arrow(x, cy, x + e, cy + e, 'accent', 3.4) if e > 2 else dot(x, cy, 'accent', 5)
        far = max(e, 14); s += text(x + far + 8, cy + far + 16, l2, 'accent', 16, 'start', 600)
    return s + arrow(204, 60, 280, 60, 'muted', 2) + text(242, 48, mid[0], 'muted', 14, 'middle') + text(242, 82, mid[1], 'muted', 14, 'middle')
figs['fig5'] = fig(480, 292, 'Adam 第一步把四个数都变成 1，椭圆被压成一条线段', pair(M, [[1, 1], [1, 1]], ('每个数除以', '自己的大小'), [('更新量 ', ''), ('M', 'i')], 'Adam 的第一步', ('9 倍', '1 倍'), ('2 倍', '0 倍')),
                   '图 5　左边的四个数各除以自己的大小，变成右边的四个 1。椭圆被压成一条线段，蓝色方向没了。两边都按长的方向缩放，只看形状。')
figs['fig6'] = fig(480, 292, 'Muon 要的更新量是单位矩阵，椭圆变回圆', pair(M, [[1, 0], [0, 1]], ('方向不变', '倍数都改成 1'), [('更新量 ', ''), ('M', 'i')], [('想要的更新量 ', ''), ('O', 'i')], ('9 倍', '1 倍'), ('1 倍', '1 倍')),
                   '图 6　方向一个不丢，两个倍数都改成 1，椭圆变回一个圆。')

# 图 7：1.5x − 0.5x³ 的曲线和阶梯
x0, y0, W = 92, 18, 300; Xc = lambda v: x0 + v / 1.12 * W; Yc = lambda v: y0 + (1.12 - v) / 1.12 * W
b = line(x0, Yc(0), x0 + W, Yc(0), 'line') + line(x0, y0, x0, Yc(0), 'line') + poly([(Xc(0), Yc(0)), (Xc(1.12), Yc(1.12))], 'muted', 1.5, '5 4')
b += poly([(Xc(i / 100), Yc(f(C3, i / 100))) for i in range(113)], 'fg', 2.6)
pts = [(Xc(SLOW1[0]), Yc(0))]
for k in range(8): pts += [(Xc(SLOW1[k]), Yc(SLOW1[k + 1])), (Xc(SLOW1[k + 1]), Yc(SLOW1[k + 1]))]
b += poly(pts, 'accent', 2) + dot(Xc(SLOW1[0]), Yc(0), 'accent', 5) + dot(Xc(1), Yc(1), 'ok', 6)
b += text(Xc(SLOW1[0]), Yc(0) + 22, '0.110', 'accent', 16, 'middle', 600) + text(Xc(1), Yc(0) + 22, '1', 'ok', 16, 'middle') + line(Xc(1), Yc(1) + 8, Xc(1), Yc(0), 'ok', 1.2, '3 4') + text(x0 - 8, Yc(1) + 6, '1', 'ok', 16, 'end')
b += line(x0, Yc(1), Xc(1) - 8, Yc(1), 'ok', 1.2, '3 4')
b += text(Xc(.63), Yc(.46), '输出 = 输入', 'muted', 15) + text(Xc(.045), Yc(.80), '新的数', 'fg', 15) + text(Xc(.045), Yc(.73), [('= 1.5', ''), ('x', 'i'), (' − 0.5', ''), ('x', 'i'), ('³', '')], 'fg', 15)
figs['fig7'] = fig(480, 348, '曲线 1.5x 减 0.5x 立方，从 0.110 出发沿阶梯走到 1', b, '图 7　横轴是套之前，纵轴是套之后。从 0.110 往上走到曲线，得到新的数，再横走到虚线，拿它当下一次的输入。蓝色阶梯一路爬到绿点 1。')

# 图 8：矩阵迭代，椭圆变圆
b = ''
for i, k in enumerate((0, 2, 4, 6, 8)):
    cx, cy, u = 50 + i * 95, 76, 38; P = XS[k]; a_, b_ = stretch(P)
    b += text(cx, 20, f'{k} 次' if k else '开始', 'fg', 16, 'middle', 600) + circ(cx, cy, u) + ellipse(P, cx, cy, u, 'fg', 2) + arrow(cx, cy, cx + a_ * H2 * u, cy - a_ * H2 * u, 'warn', 2.8) + (arrow(cx, cy, cx + b_ * H2 * u, cy + b_ * H2 * u, 'accent', 2.8))
    b += text(cx, 140, f'{a_:.3f}', 'warn', 16, 'middle') + text(cx, 162, f'{b_:.3f}', 'accent', 16, 'middle')
figs['fig8'] = fig(480, 172, '做 0、2、4、6、8 次之后的椭圆，越来越圆', b, '图 8　同一张更新表做了几次之后的样子，虚线圆的半径是 1。下面两行是两个方向的倍数：橙色一次就到 1，蓝色从 0.110 爬到 0.999。')

# 图 9：N、Nᵀ、N
b = ''; xs = (56, 178, 300, 422)
for i, (x, d, t) in enumerate(zip(xs, ((1, 1), (1, -1), (1, 1), (1, -1)), ('1', '9', '81', '729'))):
    b += circ(x, 70, 36, 'line') + arrow(x - d[0] * 25 * .5, 70 + d[1] * 25 * .5, x + d[0] * 25 * .9, 70 - d[1] * 25 * .9, 'warn', 3.4) + text(x, 132, f'({d[0]}, {num(d[1])})', 'fg', 15, 'middle') + text(x, 154, f'{t} 倍' if i else '送进去', 'warn', 16, 'middle', 600)
    if i < 3:
        m = (xs[i] + xs[i + 1]) / 2; b += arrow(m - 20, 70, m + 20, 70, 'muted', 2) + text(m, 56, [('N', 'i')] if i != 1 else [('N', 'i'), ('⊤', 'sup')], 'fg', 16, 'middle')
figs['fig9'] = fig(480, 166, '箭头依次经过 N、N 的转置、N，方向来回换，倍数每次乘 9', b, '图 9　<i>N</i> 把 (1, 1) 变到 (1, −1) 方向，转置把它送回 (1, 1)，再乘 <i>N</i> 又过去。每一步都乘 9，最后正好是 9 的立方。箭头只画方向，倍数写在下面。')

# 图 10：快系数
x0, y0, w, h = 44, 24, 412, 200; X_ = lambda k: x0 + k / 10 * w; Y_ = lambda v: y0 + (1.35 - v) / 1.35 * h
b = rect(x0, Y_(1.3), w, Y_(.7) - Y_(1.3), 'ok', 0, '.10') + line(x0, Y_(0), x0 + w, Y_(0), 'line') + line(x0, Y_(1), x0 + w, Y_(1), 'ok', 1.4, '5 4') + text(x0 - 6, Y_(1) + 5, '1', 'ok', 15, 'end') + text(x0 - 6, Y_(0) + 5, '0', 'muted', 15, 'end')
b += poly([(X_(k), Y_(v)) for k, v in enumerate(SLOW1)], 'muted', 2, '3 4') + poly([(X_(k), Y_(v)) for k, v in enumerate(FAST9)], 'warn', 2.4) + poly([(X_(k), Y_(v)) for k, v in enumerate(FAST1)], 'accent', 2.4)
b += ''.join(dot(X_(k), Y_(v), 'warn', 4) for k, v in enumerate(FAST9)) + ''.join(dot(X_(k), Y_(v), 'accent', 4) for k, v in enumerate(FAST1))
for k in range(0, 11, 2): b += text(X_(k), y0 + h + 20, str(k), 'muted', 15, 'middle')
b += text(X_(4.6), Y_(.42), '慢系数从 0.110 出发', 'muted', 15) + text(X_(.4), Y_(.025), '从 0.110 出发', 'accent', 15) + text(X_(.1), Y_(1.19), '从 0.994 出发', 'warn', 15) + line(X_(8), Y_(0), X_(8), Y_(.62), 'muted', 1.2, '4 4') + text(X_(8.1), Y_(.12), '最后 2 次收尾', 'muted', 15)
figs['fig10'] = fig(480, 250, '快系数让两个倍数两次就到 1 附近，然后来回跳，最后两次收拢', b, '图 10　横轴是做了几次。快系数（实线）两次就到 1 附近，然后在绿色带子（0.7 到 1.3）附近来回跳；最后两次换系数，收到 1 上。灰色虚线是第八步的慢系数。')

# 图 11：三种走法
b = ''
for i, (k, t, c, n) in enumerate((('gd', '普通梯度下降', 'fg', 22), ('adam', 'Adam', 'fg', ADAMHIT), ('muon', 'Muon', 'ok', 9))):
    s, X_, Y_ = prog(26 + i * 156, 32, 132, 150, E4[k]['tr'], 32, 1.45, 0, (0, 16, 32)); b += text(92 + i * 156, 20, t, c, 16, 'middle', 600) + s
    b += line(X_(n), Y_(0), X_(n), Y_(.86), 'muted', 1.2, '3 4') + text(X_(n) + (5 if i == 2 else -5), Y_(.08), f'第 {n} 步', 'fg', 14, 'start' if i == 2 else 'end')
figs['fig11'] = fig(480, 212, '三种走法中两个方向学到的倍数随步数变化', b, f'图 11　三种走法，学习率都是 0.1，不另加动量。橙线是方向 (1, 1)，蓝线是方向 (1, −1)，竖虚线标出两条线第一次都到九成的那一步。Muon 的两条线重合着往上走，到 1 之后来回跳。')

# 图 12：Llama-3-8B 的参数按形状分
P_ALL, P_EMB, P_NORM = 8_030_261_248, 128256 * 4096, 65 * 4096; P_MAT = P_ALL - 2 * P_EMB - P_NORM
assert P_MAT == 32 * (4096 * 4096 * 2 + 4096 * 1024 * 2 + 3 * 4096 * 14336)
sh = lambda v: v / P_ALL * 100
b = ''
for i, (t, v, c, o) in enumerate((('注意力和 MLP 的矩阵', P_MAT, 'ok', 'Muon'), ('嵌入表', P_EMB, 'fg', 'AdamW'), ('输出头', P_EMB, 'fg', 'AdamW'), ([('Norm 的 ', ''), ('γ', 'i')], P_NORM, 'fg', 'AdamW'))):
    y = 12 + i * 40; wv = 190 * v / P_MAT; pct = f'{sh(v):.1f}%' if sh(v) > .1 else f'{sh(v):.3f}%'
    b += text(158, y + 18, t, 'fg', 16, 'end') + rect(168, y + 3, wv, 20, c, 3, None if c == 'ok' else '.75') + text(168 + wv + 8, y + 19, f'{pct}　{o}', c, 16)
figs['fig12'] = fig(480, 172, 'Llama-3-8B 的参数里，矩阵占 86.9%，嵌入表和输出头各占 6.5%', b, '图 12　按 Llama-3-8B 的公开形状算：如果用 Muon 训它，交给 Muon 的占 86.9%。（Llama 3 实际用的是 AdamW，这里只借它的形状。）')

# 图 13：两个头
H6 = R['e6']; b = ''
for i, (t, D, top) in enumerate((('拉平之前', H6['raw'], 9), ('一起拉平', H6['whole'], 1), ('各自拉平', H6['split'], 1))):
    xx = 10 + i * 160; base = 168; b += text(xx + 70, 20, t, 'fg', 16, 'middle', 600) + line(xx, base, xx + 140, base, 'line')
    for h_ in (0, 1):
        for j, c in ((0, 'warn'), (1, 'accent')):
            v = D[h_][j]; x = xx + 4 + h_ * 72 + j * 32; ht = 108 * v / top
            b += rect(x, base - ht, 27, ht, c)
            if abs(D[h_][0] - D[h_][1]) > .01: b += text(x + 13.5, base - max(ht, 1) - 6, num(v), c, 14, 'middle')
        if abs(D[h_][0] - D[h_][1]) <= .01: b += text(xx + 33.5 + h_ * 72, base - ht - 7, '各 ' + num(D[h_][0], 3 if D[h_][0] > .2 else 4), 'fg', 14, 'middle')
        b += text(xx + 34 + h_ * 72, base + 21, f'头 {h_ + 1}', 'fg', 15, 'middle')
figs['fig13'] = fig(480, 198, '两个头一起拉平时，小的头仍然小十倍；各自拉平时一样大', b, '图 13　橙柱是方向 (1, 1)，蓝柱是方向 (1, −1)。中间：4 行一起拉平，头 2 还是只有头 1 的十分之一。右边：每个头各自拉平，两个头一样大。')

# ———— 文中用到的数字 ————
d3 = lambda v: f'{v:.3f}'; d4 = lambda v: f'{v:.4f}'
def sci(v): e = math.floor(math.log10(v)); return f'{v / 10 ** e:.2f} \\times 10^{{{e}}}'
# MoE 专家矩阵的账。DeepSeek-V4-Pro：config.json 里专家 3072 × 7168、384 个专家每个 token 选 6 个；技术报告 4.2.2 节一批最大 94.4M token，2.4 节迭代 10 次
MOE_B = 94_400_000 * 6 / 384; MOE_1 = 2 * 3072 ** 2 * 7168 + 3072 ** 3; MOE_T = 3 * 3072 * 7168 * MOE_B
assert MOE_B == 1_475_000
N = {
    'norm': d3(NORM), 's9': d3(S9), 's1': d3(S1), 's1l': d4(S1), 'x0p': d4(XS[0][0][0]), 'x0q': d4(XS[0][0][1]), 'xxp': d4(XXT[0][0]), 'xxq': d4(XXT[0][1]), 'cp': d4(XXX[0][0]), 'cq': d4(XXX[0][1]),
    'x1p': d4(XS[1][0][0]), 'x1q': d4(XS[1][0][1]), 'cube': f'{S1 ** 3:.4f}', 'near': f'{f(C3, .99):.5f}',
    'slow': '\n'.join(f'| {k} | {d3(SLOW9[k])} | {d3(SLOW1[k])} | {d4(XS[k][0][0])} | {d4(XS[k][0][1])} |' for k in range(9)),
    'fast9': ' → '.join(d3(v) for v in FAST9), 'fast1': ' → '.join(d3(v) for v in FAST1), 'f1a': d4(FAST1[1]), 'f1b': d4(FAST1[2]), 'fmin': d3(min(FAST1[2:9] + FAST9[1:9])), 'fmax': d3(max(FAST1[2:9] + FAST9[1:9])),
    'f91': d3(FAST9[8]), 'f92': d3(FAST9[9]), 'f93': d3(FAST9[10]), 'f11': d3(FAST1[8]), 'f12': d3(FAST1[9]), 'f13': d3(FAST1[10]),
    'adamhit': str(ADAMHIT), 'sgd1': rng_(B1['sgd']), 'adam1': rng_(B1['adam']), 'muon1': rng_(B1['muon']), 'sgd0': rng_(B0['sgd']), 'adam0': rng_(B0['adam']), 'muon0': rng_(B0['muon']),
    'r1': f'{min(RAT1):.1f} 到 {max(RAT1):.1f}', 'r0': f'{min(RAT0):.1f} 到 {max(RAT0):.1f}', 'hs': f'{min(half["sgd"])} 到 {max(half["sgd"])}', 'ha': f'{min(half["adam"])} 到 {max(half["adam"])}', 'hm': f'{min(half["muon"])} 到 {max(half["muon"])}',
    'pmat': f'{P_MAT / 1e8:.1f}', 'pmatpc': f'{sh(P_MAT):.1f}', 'save': f'{P_MAT * 4 / 1e9:.1f}', 'w1': d3(H6['whole'][0][0]), 'w2': d4(H6['whole'][1][0]), 'cost': f'{5 * 16384 / 16e6 * 100:.2f}',
    'moeb': f'{MOE_B:,.0f}'.replace(',', '{,}'), 'moe1': sci(MOE_1), 'moe10': sci(10 * MOE_1), 'moet': sci(MOE_T), 'moec': f'{10 * MOE_1 / MOE_T * 100:.1f}',
    'momtop': f'{max(a for a, _ in E4["muonMom"]["tr"]):.1f}',
}
src = (HERE / 'article.src.md').read_text(encoding='utf-8'); used = set(re.findall(r'\{\{(?:n:)?([A-Za-z0-9_]+)\}\}', src))
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/muon-optimizer.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False, indent=0)); print('没用到的图', [k for k in figs if k not in used], '没用到的数', [k for k in N if k not in used]); print(B1, B0, RAT1, RAT0); print(R['ms'], 'ms')
