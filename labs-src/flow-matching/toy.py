"""「流匹配」一讲的贯穿算例：文章里的手算数字、分镜图，以及实验页的组装。只用标准库。
运行：python3 labs-src/flow-matching/toy.py
  → src/content/blog/flow-matching.md（由 article.src.md 填入 {{figN}} 与 {{n:名字}}）
  → labs-src/flow-matching/toy.json（实验页用的同一组数）
  → public/labs/flow-matching/index.html（lab.src.html 里的 /*__CORE__*/ 换成 core.js，/*TOY*/…/*END*/ 换成 toy.json）
约定和扩散那一讲相同：t = 1 是噪声，t = 0 是图，x_t = (1 − t) x0 + t ε，速度 v = ε − x0。
"""
import json, math, pathlib, random, re
from statistics import NormalDist
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ND = NormalDist()

# ———— 贯穿全讲的例子：一张图只有一个像素，−1 是黑，1 是白；训练集里黑、白各一半；噪声起点 0.5 ————
WHITE, BLACK, EPS = 1.0, -1.0, 0.5
TWO = [(BLACK, 0.5), (WHITE, 0.5)]
SKEW = [(BLACK, 0.8), (WHITE, 0.2)]

line = lambda x0, e, t: (1 - t) * x0 + t * e
def through(x, t, data=TWO):
    """经过 (x, t) 的训练直线：每张图要配的噪声、速度、份额"""
    rows = [dict(m=m, w=w, eps=(x - (1 - t) * m) / t) for m, w in data]
    for r in rows: r['v'] = r['eps'] - r['m']; r['e'] = math.exp(-r['eps'] ** 2 / 2)
    top = min(r['eps'] ** 2 / 2 for r in rows)                      # 先减去最大的指数再取 e 的幂，免得两个都变成 0
    for r in rows: r['lik'] = r['w'] * math.exp(top - r['eps'] ** 2 / 2)
    S = sum(r['lik'] for r in rows)
    for r in rows: r['r'] = r['lik'] / S
    return rows
def guess(x, t, data=TWO): return sum(r['r'] * r['m'] for r in through(x, t, data))
def vel(x, t, data=TWO): return sum(r['r'] * r['v'] for r in through(x, t, data))
def euler(x, ts, f=vel):
    tr = [(ts[0], x)]
    for a, b in zip(ts, ts[1:]):
        x = x - (a - b) * f(x, a); tr.append((b, x))
    return tr
uni = lambda N: [1 - i / N for i in range(N + 1)]
def fine(x, t1, M=4000, data=TWO):
    """步子非常小的路（中点法），当作准确的路"""
    t = 1.0; h = (1 - t1) / M; tr = [(t, x)]
    for i in range(M):
        k = vel(x, t, data); x -= h * vel(x - h / 2 * k, t - h / 2, data); t -= h; tr.append((t, x))
    return tr

# 一条线
LINE = [(t, line(WHITE, EPS, t)) for t in (1, .75, .5, .25, 0)]
# 第一次出发：t = 1，两条线各一半
# 中途的点：四步里的第二站
P = (0.375, 0.75)
PR = through(*P); PB, PW = PR
PX0, PV = guess(*P), vel(*P)
assert abs(PV - (P[0] - PX0) / P[1]) < 1e-12
# 走一趟
WALK = {N: euler(EPS, uni(N)) for N in (1, 2, 4, 8, 16, 50)}
assert abs(WALK[4][1][1] - P[0]) < 1e-12
FINE = fine(EPS, 0.02)
def at(tr, t): return min(tr, key=lambda p: abs(p[0] - t))[1]
EXH = fine(EPS, 0.5)[-1][1]
ERR = {N: EXH - euler(EPS, [1 - 0.5 * i / N for i in range(N + 1)])[-1][1] for N in (1, 2, 4, 8, 16, 32)}
LOWT, LOWX = min(FINE, key=lambda p: p[1])
# 落在 ±1 附近（差不到 0.1）的比例：落点随起点单调增加，解出 land(ε*) = 0.9，比例 = P(|ε| > ε*)
def land(e, N, data=TWO): return euler(e, uni(N), lambda x, t: vel(x, t, data))[-1][1]
def share(N, tol=0.1):
    if land(8, N) < 1 - tol: return 0.0
    lo, hi = 0.0, 8.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if land(mid, N) > 1 - tol: hi = mid
        else: lo = mid
    return 2 * (1 - ND.cdf(hi))
SH = {N: share(N) for N in (1, 2, 3, 4, 8, 16, 50)}
EDGE4 = ND.inv_cdf(1 - SH[4] / 2)                               # 四步没落好的，起点都在 ±EDGE4 以内
# 比例不会走乱：黑 80%、白 20% 时，起点小于多少的走到黑
def split(data, N=200):
    lo, hi = -5.0, 5.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if land(mid, N, data) > 0: hi = mid
        else: lo = mid
    return hi
SPL = split(SKEW); SPL_P = ND.cdf(SPL)

# 掰直：四个噪声和它们各自走到的图
RN = [1.2, 0.5, -0.3, -0.8]
RP = [(e, land(e, 50)) for e in RN]
REV = 0.5 - 1.0
rnd = random.Random(4)
R40 = [(rnd.gauss(0, 1), rnd.choice((-1.0, 1.0))) for _ in range(40)]
R40B = [(e, 1.0 if land(e, 50) > 0 else -1.0) for e, _ in R40]
def crossings(L): return sum((a[0] - b[0]) * (a[1] - b[1]) < 0 for i, a in enumerate(L) for b in L[i + 1:])
CR, CRB = crossings(R40), crossings(R40B)
# 少步蒸馏：老师 4 步 → 学生 2 步 → 1 步
W4 = [x for _, x in WALK[4]]
ST2A, ST2B, ST1 = (W4[0] - W4[2]) / 0.5, (W4[2] - W4[4]) / 0.5, (W4[0] - W4[4]) / 1.0

# 还猜不准的程度 D(t) = E[(x0 − x̂0)²]；n 个一样的像素时只看平均：等于一个像素、噪声小 √n 倍
def leftover(t, n=1, K=1600):
    if t >= 1: return 1.0
    s = t / math.sqrt(n); mu = 1 - t; lo, hi = mu - 8 * s, mu + 8 * s; h = (hi - lo) / K; S = 0     # 对称：只算真图是白的那一半
    for i in range(K + 1):
        a = lo + i * h; w = (1 if i in (0, K) else (4 if i % 2 else 2)); g = math.tanh(max(-300, min(300, a * mu / (s * s))))
        S += w * math.exp(-((a - mu) / s) ** 2 / 2) * (1 - g) ** 2
    return S * h / 3 / (s * math.sqrt(2 * math.pi))
def solve_t(d, n=1):
    lo, hi = 0.02, 0.9999
    for _ in range(50):
        m = (lo + hi) / 2
        if leftover(m, n) > d: hi = m
        else: lo = m
    return hi
D = {t: leftover(t) for t in (1, .75, .5, .25)}
shift = lambda t, s: s * t / (1 + (s - 1) * t)
D_HI, D_LO = solve_t(0.9), solve_t(0.1)
HALF = {n: solve_t(0.5, n) for n in (1, 4, 16, 64)}
assert all(abs(shift(HALF[1], math.sqrt(n)) - HALF[n]) < 1e-6 for n in HALF)
LN_MID = ND.cdf(math.log(3)) - ND.cdf(-math.log(3))          # t = 1/(1+e^{-z})，t 落在 0.25 到 0.75 的比例

# 换算
PE = P[0] + (1 - P[1]) * PV
DDIM = (1 - 0.5) * PX0 + 0.5 * PE
assert abs(DDIM - W4[2]) < 1e-12

# ———— 文中用到的数字 ————
def f(v, d=4):
    s = f'{v:.{d}f}'
    return s[1:] if float(s) == 0 and s.startswith('-') else s
pct = lambda v, d=1: f'{v * 100:.{d}f}%'
def par(v, d=4): return f'({f(v, d)})' if v < 0 else f(v, d)
N = {
  'pe_w': f(PW['eps']), 'pe_b': f(PB['eps']), 'pv_w': f(PW['v']), 'pv_b': f(PB['v']), 'pexp_w': f(PW['e']), 'pexp_b': f(PB['e']), 'psum': f(PW['e'] + PB['e']),
  'pr_w': f(PW['r']), 'pr_b': f(PB['r']), 'prp_w': pct(PW['r']), 'prp_b': pct(PB['r']), 'pv_w_par': par(PW['v']),
  'pvw_w': f(PW['r'] * PW['v']), 'pvw_b': f(PB['r'] * PB['v']), 'pv': f(PV), 'px0': f(PX0), 'pe': f(PE), 'pdiff': f(P[0] - PX0),
  'x4_2': f(W4[2]), 'x4_3': f(W4[3]), 'x4_4': f(W4[4]), 'x4_2s': f(W4[2], 3), 'x4_3s': f(W4[3], 3), 'x4_4s': f(W4[4], 3),
  'x2_2': f(WALK[2][2][1]), 'x2_2s': f(WALK[2][2][1], 3),
  'exh': f(EXH), 'lowt': f(LOWT, 2), 'lowx': f(LOWX, 3), 'x25': f(at(FINE, .25), 3),
  'sh2': pct(SH[2]), 'sh3': pct(SH[3]), 'sh4': pct(SH[4]), 'sh8': pct(SH[8]), 'sh1': pct(SH[1], 0), 'sh50': pct(SH[50], 0),
  'edge4': f(EDGE4, 3), 'spl': f(SPL, 3), 'splp': pct(SPL_P, 1), 'cr': str(CR), 'crb': str(CRB), 'crp': pct(CR / 780, 0),
  'st2a': f(ST2A), 'st2b': f(ST2B), 'st1': f(ST1), 'st1t': '−' + f(-ST1), 'st2b_abs': f(-ST2B), 'st1_abs': f(-ST1),
  'd75': f(D[.75], 3), 'd5': f(D[.5], 3), 'd25': f(D[.25], 3), 'dmid': pct(D[.75] - D[.25], 0), 'lnmid': pct(LN_MID, 0),
  'half1': f(HALF[1], 2), 'half4': f(HALF[4], 2), 'half16': f(HALF[16], 2), 'half64': f(HALF[64], 2), 'd_hi': f(D_HI, 2), 'd_lo': f(D_LO, 2),
  'g75': f(guess(.5, .75), 3), 'g5': f(guess(.5, .5), 3), 'g25': f(guess(.5, .25), 3),
}
q = through(0.25, 0.5); N.update({'q_ew': f(q[1]['e']), 'q_eb': f(q[0]['e']), 'q_rw': f(q[1]['r']), 'q_rb': f(q[0]['r']), 'q_sum': f(q[0]['e'] + q[1]['e'])})
rows = []
for (t, x), (t2, x2) in zip(WALK[4], WALK[4][1:]):
    rows.append(f'| {t:g} | ${f(x)}$ | ${f(guess(x, t))}$ | ${f(vel(x, t))}$ | ${f(x2)}$ |')
N['walk4'] = '\n'.join(rows)
N['errtable'] = '\n'.join(f'| {k} | ${f(EXH - ERR[k], 3)}$ | ${f(ERR[k], 3)}$ |' for k in (1, 2, 4, 8, 16, 32))
N['reflowtable'] = '\n'.join(f'| ${e:g}$ | {"白，$1$" if y > 0 else "黑，$-1$"} | ${f(e - (1 if y > 0 else -1), 1)}$ |' for e, y in RP)

# ———— SVG 小工具：颜色只用 CSS 变量（像素的灰度除外） ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{f";stroke-opacity:{op}" if op else ""};fill:none"'
def text(x, y, s, col='fg', size=16, anchor='start', halo=False, weight=None):
    """s 里的 _x_ 表示斜体变量 x，_x_{0} 表示带下标"""
    st = f'fill:var(--{col})' + (';paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round' if halo else '')
    def var(m):
        b = f'<tspan font-style="italic">{m[1]}</tspan>'
        if m[2]: b += f'<tspan font-size="{size*.72:.1f}" dy="4">{m[2]}</tspan><tspan dy="-4">&#8203;</tspan>'
        return b
    s = re.sub(r'_([^_{}]+)_(?:\{([^}]*)\})?', var, s.replace('&', '&amp;').replace('<', '&lt;').replace('-', '−'))
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} style="{st}">{s}</text>'
def seg(x1, y1, x2, y2, col, w=2, dash=None, op=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash, op)}/>'
def arrow(x1, y1, x2, y2, col, w=2.5, L=10):
    ang = math.atan2(y2 - y1, x2 - x1); a = 0.42; bx, by = x2 - L * math.cos(ang) * .8, y2 - L * math.sin(ang) * .8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return seg(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def dot(x, y, col, r=4): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def rect(x, y, w, h, col, rx=2, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,.5):.1f}" height="{h:.1f}" rx="{rx}" style="fill:var(--{col}){f";fill-opacity:{op}" if op else ""}"/>'
def poly(pts, col, w=2.5, dash=None): return f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" {S_(col, w, dash)}/>'
def px(x, y, v, s=22):
    """一个像素：−1 黑，1 白；灰度固定，深浅色下一样"""
    g = round(255 * (max(-1, min(1, v)) + 1) / 2)
    return f'<rect x="{x - s/2:.1f}" y="{y - s/2:.1f}" width="{s}" height="{s}" fill="rgb({g},{g},{g})" style="stroke:var(--muted);stroke-width:1.2"/>'
def fig(w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
class Plane:
    """横轴是 t（左边 t = 1 噪声，右边 t = 0 图），纵轴是像素值 x"""
    def __init__(s, x0, x1, mid, u, top=2.0, bot=-2.0, ends=True, ticks=(1, .75, .5, .25, 0), size=15, imgs=(1, -1), names=True):
        s.x0, s.x1, s.mid, s.u = x0, x1, mid, u
        b = ''
        for m in imgs: b += seg(x0, s.Y(m), x1, s.Y(m), 'line', 1, '3 4')
        yb = s.Y(bot)
        b += seg(x0, yb, x1, yb, 'line', 1.5)
        for t in ticks:
            b += seg(s.X(t), yb, s.X(t), yb + 5, 'line', 1.5) + text(s.X(t), yb + 20, f'{t:g}', 'muted', size - 1, 'middle')
        if names: b += text(x0, yb + 39, '_t_ = 1：噪声', 'muted', size, 'middle' if x0 > 50 else 'start') + text(x1, yb + 39, '_t_ = 0：图', 'muted', size, 'middle')
        if ends:
            for m in imgs: b += px(x1 + 18, s.Y(m), m) + text(x1 + 35, s.Y(m) + 5.5, f'{m:g}', 'fg', size)
        s.b = b
    def X(s, t): return s.x0 + (1 - t) * (s.x1 - s.x0)
    def Y(s, x): return s.mid - x * s.u
    def pt(s, t, x): return (s.X(t), s.Y(x))

figs = {}
# 图 1：起点和终点
b = ''; mid, u = 128, 52
Y = lambda x: mid - x * u
bell = [(150 - 105 * math.exp(-x * x / 2), Y(x)) for x in [i / 20 for i in range(-46, 47)]]
b += f'<path d="M150 {Y(-2.3):.1f} ' + ' '.join(f'L{a:.1f} {c:.1f}' for a, c in bell) + f' L150 {Y(2.3):.1f} z" style="fill:var(--accent);fill-opacity:.16;stroke:var(--accent);stroke-width:1.5"/>'
b += seg(150, Y(2.4), 150, Y(-2.4), 'line', 1.5)
for v in (2, 1, 0, -1, -2): b += seg(150, Y(v), 155, Y(v), 'line', 1.5) + text(160, Y(v) + 5, f'{v}', 'muted', 14)
b += dot(150, Y(EPS), 'accent', 5.5) + text(140, Y(EPS) + 5, '_ε_ = 0.5', 'accent', 16, 'end', halo=True)
b += f'<path d="M162 {Y(.5):.1f} C 220 {Y(.5):.1f}, 250 {Y(1):.1f}, 316 {Y(1):.1f}" {S_("muted", 1.8, "5 5")}/><path d="M162 {Y(.5):.1f} C 220 {Y(.5):.1f}, 236 {Y(-1):.1f}, 316 {Y(-1):.1f}" {S_("muted", 1.8, "5 5")}/>'
b += text(292, Y(0) + 5, '怎么走？', 'muted', 16, 'middle')
for m, nm in ((1, '全白，占一半'), (-1, '全黑，占一半')): b += px(338, Y(m), m, 30) + text(362, Y(m) - 3, f'_x_{{0}} = {m}', 'fg', 16) + text(362, Y(m) + 17, nm, 'muted', 15)
b += text(100, 278, '噪声', 'muted', 16, 'middle') + text(338, 278, '图', 'muted', 16, 'middle')
figs['fig1'] = fig(480, 290, '左边是噪声的钟形分布，右边是训练集里的两张一个像素的图', b, '图 1　左边是噪声，越靠近 0 越常抽到；右边是训练集里仅有的两张图。蓝点是这一讲一直用的出发点 0.5。')

# 图 2：一条直线
p = Plane(56, 400, 118, 78, bot=-.35, imgs=(1,), names=False); b = p.b
b += poly([p.pt(1, .5), p.pt(0, 1)], 'fg', 2)
for t, x in LINE:
    a, c = p.pt(t, x)
    if t > 0: b += px(a, c + 52, x, 20) + seg(a, c + 8, a, c + 40, 'line', 1)
    b += dot(a, c, 'accent', 5)
    b += text(a if t < 1 else a - 20, c - 13, f'{x:g}', 'accent', 16, 'middle' if t < 1 else 'start', halo=True)
b += text(56, 184, '_t_ = 1：噪声', 'muted', 15, 'middle') + text(400, 184, '_t_ = 0：图', 'muted', 15, 'middle')
figs['fig2'] = fig(480, 194, '噪声 0.5 和图 1 之间的直线，标出五个时刻的值和灰度', b, '图 2　从噪声 0.5 到白图 1 的直线。横轴是 <i>t</i>，从左往右减小。蓝点下面的小方块是那个时刻的像素：越往右越白，最后就是白图。')

# 图 3：只有一条线时，一步、两步、四步
b = ''
for i, n in enumerate((1, 2, 4)):
    x0 = 22 + i * 154; p = Plane(x0, x0 + 112, 122, 82, bot=.2, ends=False, imgs=(1,), names=False, ticks=(1, 0), size=15); b += p.b
    tr = euler(EPS, uni(n), lambda x, t: -0.5)
    for (t, x), (t2, x2) in zip(tr, tr[1:]):
        b += arrow(*p.pt(t, x), *p.pt(t2, x2), 'warn', 2.6, 9)
    for t, x in tr[:-1]: b += dot(*p.pt(t, x), 'accent', 4.5)
    b += px(p.x1 + 12, p.Y(1), 1, 18) + text(x0 + 56, 22, f'{n} 步', 'fg', 16, 'middle', weight=600)
    b += text(x0 + 4, p.Y(.5) + 22, '0.5', 'accent', 15, 'start')
figs['fig3'] = fig(480, 136, '同一条直线分一步、两步、四步走，都准确落在 1', b, '图 3　橙色箭头是走的每一步。只有一条直线时，分几步走都准确落在白图上。')

# 图 4：同一个噪声，两条线
p = Plane(70, 400, 138, 56, bot=-1.6); b = p.b
b += poly([p.pt(1, .5), p.pt(0, 1)], 'fg', 2) + poly([p.pt(1, .5), p.pt(0, -1)], 'fg', 2)
for m in (1, -1):
    v = .5 - m; a, c = p.pt(1, .5); t2 = .72
    b += arrow(a, c, *p.pt(t2, .5 - (1 - t2) * v), 'warn', 3)
b += text(p.X(.6), p.Y(.7) - 14, '配白图：_v_ = -0.5', 'warn', 16, 'start', halo=True) + text(p.X(.6), p.Y(-.1) - 8, '配黑图：_v_ = 1.5', 'warn', 16, 'start', halo=True)
b += dot(*p.pt(1, .5), 'accent', 5.5) + text(p.X(1) - 10, p.Y(.5) + 5, '0.5', 'accent', 16, 'end')
figs['fig4'] = fig(480, 272, '从同一个噪声 0.5 出发的两条直线，一条到白图，一条到黑图', b, '图 4　同一个噪声 0.5，配白图和配黑图各有一条直线。两条线在起点重合，速度却不同。')

# 图 5：很多直线
p = Plane(56, 400, 138, 50, bot=-2.35); b = p.b
r5 = random.Random(11)
for _ in range(60):
    e = max(-2.3, min(2.3, r5.gauss(0, 1))); m = r5.choice((1, -1))
    b += seg(*p.pt(1, e), *p.pt(0, m), 'muted', 1, None, .5)
b += f'<circle cx="{p.X(P[1]):.1f}" cy="{p.Y(P[0]):.1f}" r="7" style="fill:var(--accent);stroke:var(--bg);stroke-width:2"/>'
b += text(p.X(P[1]) + 2, p.Y(P[0]) - 17, '_t_ = 0.75，_x_ = 0.375', 'accent', 16, 'start', halo=True)
figs['fig5'] = fig(480, 304, '60 条噪声与图之间的直线互相交叉', b, '图 5　60 对随机配对的噪声和图，60 条直线。它们到处交叉：站在蓝点上，有的线往白图去，有的线往黑图去。')

# 图 6：平方误差最小的猜法是平均
x0_, y0_ = 62, 214; X = lambda g: x0_ + (g + 1) * 124; Yl = lambda L: y0_ - L * 62
b = seg(x0_ - 8, y0_, 452, y0_, 'line', 1.5) + seg(x0_, y0_ + 6, x0_, 22, 'line', 1.5)
for g in (-.5, 0, .5, 1, 1.5, 2): b += seg(X(g), y0_, X(g), y0_ + 5, 'line', 1.5) + text(X(g), y0_ + 21, f'{g:g}', 'muted', 14, 'middle')
for L in (1, 2, 3): b += text(x0_ - 10, Yl(L) + 5, f'{L}', 'muted', 14, 'end') + seg(x0_, Yl(L), x0_ + 4, Yl(L), 'line', 1.5)
b += text(X(.5), 26, '两种答案的平均损失', 'muted', 15, 'middle') + text(452, y0_ + 42, '网络猜的速度', 'muted', 15, 'end')
b += poly([(X(g), Yl(1 + (g - .5) ** 2)) for g in [-.92 + i * .02 for i in range(0, 143)]], 'fg', 2.5)
for g, L, s, an, dx, dy in ((-.5, 2, '只信白图：2', 'start', 12, -2), (1.5, 2, '只信黑图：2', 'end', -12, -2)): b += dot(X(g), Yl(L), 'warn', 5) + text(X(g) + dx, Yl(L) + dy, s, 'warn', 15, an, halo=True)
b += seg(X(.5), Yl(1), X(.5), y0_, 'warn', 1.5, '4 4') + dot(X(.5), Yl(1), 'warn', 6) + text(X(.5), Yl(1) - 14, '取平均 0.5：1', 'warn', 16, 'middle', halo=True)
figs['fig6'] = fig(480, 264, '平均损失随猜测的速度变化的抛物线，最低点在 0.5', b, '图 6　真实速度有一半机会是 −0.5，一半机会是 1.5。曲线最低的地方正好是两者的平均 0.5。')

# 图 7：经过中途一点的两条线
p = Plane(96, 410, 142, 58, bot=-1.75, ends=True); b = p.b
prof = [(96 - 62 * math.exp(-x * x / 2), p.Y(x)) for x in [i / 20 for i in range(-34, 45)]]
b += poly(prof, 'accent', 1.5) + seg(96, p.Y(2.2), 96, p.Y(-1.7), 'line', 1.5)
for r, nm in ((PW, '白'), (PB, '黑')):
    b += poly([p.pt(1, r['eps']), p.pt(0, r['m'])], 'fg', 1 + 5 * r['r'])
    b += seg(96, p.Y(r['eps']), 96 - 62 * r['e'], p.Y(r['eps']), 'accent', 3) + dot(96, p.Y(r['eps']), 'accent', 4)
b += text(88 - 62 * PB['e'] + 40, p.Y(PB['eps']) - 9, f(PB['eps'], 3), 'accent', 14, 'middle', halo=True) + text(88 - 62 * PW['e'] + 56, p.Y(PW['eps']) + 20, f(PW['eps'], 3), 'accent', 14, 'middle', halo=True)
b += dot(*p.pt(P[1], P[0]), 'accent', 6)
b += text(p.X(.42), p.Y(.93) - 10, f'配白图 {pct(PW["r"])}', 'fg', 15, 'middle', halo=True) + text(p.X(.335), p.Y(-.38) - 10, f'配黑图 {pct(PB["r"])}', 'fg', 15, 'start', halo=True)
ang = p.pt(P[1], P[0]); t2 = .42; b += arrow(*ang, *p.pt(t2, P[0] - (P[1] - t2) * PV), 'warn', 3)
b += text(p.X(t2) + 8, p.Y(P[0] - (P[1] - t2) * PV) + 5, f'平均 {f(PV, 3)}', 'warn', 16, 'start', halo=True)
figs['fig7'] = fig(480, 292, '经过 t 等于 0.75、x 等于 0.375 的两条直线，粗细表示份额，橙色箭头是平均速度', b, f'图 7　经过蓝点的两条线。左边蓝色横条是各自需要的噪声有多常见；越常见，线画得越粗。橙色箭头是按份额平均出来的方向。')

# 图 8：猜的图随 x、t 变化
x0_, y0_, uu, h_ = 240, 118, 88, 84; b = ''
X = lambda x: x0_ + x * uu; Yg = lambda g: y0_ - g * h_
for m in (1, -1): b += seg(X(-2), Yg(m), X(2), Yg(m), 'line', 1, '3 4') + px(X(-2) - 42, Yg(m), m, 20) + text(X(-2) - 27, Yg(m) + 5, f'{m}', 'fg', 14)
b += seg(X(-2), Yg(0), X(2), Yg(0), 'line', 1) + seg(X(0), Yg(1.2), X(0), Yg(-1.2), 'line', 1)
for v in (-2, -1, 0, 1, 2): b += text(X(v), Yg(-1.2) + 20, f'{v}', 'muted', 14, 'middle')
b += text(X(2) + 12, Yg(-1.2) + 20, '_x_', 'muted', 16)
cols = {1: 'muted', .75: 'ok', .5: 'ok', .25: 'ok'}; ws = {1: 2, .75: 1.6, .5: 2.4, .25: 3.4}
for t in (1, .75, .5, .25): b += poly([(X(x), Yg(guess(x, t) if t < 1 else 0)) for x in [i / 50 for i in range(-100, 101)]], cols[t], ws[t])
b += seg(X(.5), Yg(1.08), X(.5), Yg(-.12), 'accent', 1.2, '4 4')
for t in (1, .75, .5, .25): b += dot(X(.5), Yg(guess(.5, t) if t < 1 else 0), 'accent', 4.5)
b += text(X(-1.95), Yg(0) - 7, '_t_ = 1', 'muted', 15, halo=True) + text(X(1.5), Yg(guess(1.5, .75)) + 22, '_t_ = 0.75', 'ok', 15, halo=True) + text(X(.72), Yg(guess(.62, .5)) + 14, '_t_ = 0.5', 'ok', 15, halo=True) + text(X(.1), Yg(1) - 8, '_t_ = 0.25', 'ok', 15, 'end', halo=True)
figs['fig8'] = fig(480, 254, '四个时刻下，猜的图随位置 x 变化的曲线', b, '图 8　横轴是现在的位置，纵轴是猜的图。蓝点是 <i>x</i> = 0.5 这一处：<i>t</i> 越小，猜得越肯定。')

# 图 9：一步、两步、四步与准确的路
p = Plane(56, 400, 134, 108, bot=-.2, imgs=(1,), ends=True); b = p.b
b += seg(p.x0, p.Y(0), p.x1, p.Y(0), 'line', 1, '3 4')
full = FINE + [(0, 1.0)]
b += poly([p.pt(t, x) for t, x in full[::40] + [full[-1]]], 'muted', 2.2, '6 4')
for n, col, w in ((1, 'line', 2.6), (2, 'fg', 2.2), (4, 'accent', 3)):
    b += poly([p.pt(t, x) for t, x in WALK[n]], 'warn' if n == 1 else col, w)
    for t, x in WALK[n][1:]: b += dot(*p.pt(t, x), 'warn' if n == 1 else col, 4)
b += dot(*p.pt(1, .5), 'accent', 5.5) + text(p.X(1) - 8, p.Y(.5) + 5, '0.5', 'accent', 15, 'end')
b += px(418, p.Y(0), 0) + text(435, p.Y(0) + 5.5, '0', 'fg', 15) + px(418, p.Y(WALK[2][2][1]), WALK[2][2][1]) + text(435, p.Y(WALK[2][2][1]) + 5.5, f(WALK[2][2][1], 2), 'fg', 15)
b += text(p.X(.40), p.Y(.045), '1 步', 'warn', 16, 'middle') + text(p.X(.22), p.Y(.19), '2 步', 'fg', 16, 'middle') + text(p.X(.055), p.Y(.56), '4 步', 'accent', 16, 'middle')
figs['fig9'] = fig(480, 210, '从 0.5 出发走一步、两步、四步的折线，和步子非常小时的弯路', b, '图 9　同一个出发点 0.5。灰色虚线是步子非常小时的路，它先往下、再往上拐。步数越多，折线贴得越紧；最右边的小方块是落点。')

# 图 10：1000 个噪声的落点
b = ''; Q = [ND.inv_cdf((i + .5) / 1000) for i in range(1000)]
bins = 41; W_ = 300; xl = 74
for i, n in enumerate((1, 2, 4, 8)):
    y = 62 + i * 62; cnt = [0] * bins
    for e in Q: cnt[min(bins - 1, max(0, int((land(e, n) + 1.025) / 2.05 * bins)))] += 1
    b += seg(xl, y, xl + W_, y, 'line', 1.5) + text(xl - 12, y - 6, f'{n} 步', 'fg', 16, 'end')
    for k, c in enumerate(cnt):
        if c: hh = 46 * min(1, c / 500) ** .5; ce = -1.025 + (k + .5) * 2.05 / bins; ok = abs(abs(ce) - 1) < .1; b += rect(xl + k * W_ / bins + .7, y - hh, W_ / bins - 1.4, hh, 'accent' if ok else 'muted', 1, None if ok else .45)
    b += text(xl + W_ + 12, y - 6, pct(SH[n]) if SH[n] else '0', 'accent', 16)
yb = 62 + 3 * 62
for v in (-1, 0, 1): b += px(xl + (v + 1.025) / 2.05 * W_, yb + 18, v, 18) + text(xl + (v + 1.025) / 2.05 * W_, yb + 44, f'{v}', 'muted', 14, 'middle')
figs['fig10'] = fig(480, yb + 52, '一千个噪声分别走 1、2、4、8 步后的落点分布', b, '图 10　1,000 个噪声的落点（柱高按个数开平方画，矮柱才看得见）。蓝色是合格的，右边是合格的比例，按整个正态分布算。')

# 图 11：掰直前后
b = ''
for i, (L, ttl) in enumerate(((R40, '随便配对'), (R40B, '重新配对'))):
    x0 = 30 + i * 236; p = Plane(x0, x0 + 172, 128, 42, bot=-2.2, ends=False, names=False, ticks=(1, 0)); b += p.b
    for e, m in L: b += seg(*p.pt(1, max(-2.15, min(2.15, e))), *p.pt(0, m), 'accent' if i else 'muted', 1.1, None, .75 if i else .6)
    for m in (1, -1): b += px(p.x1 + 13, p.Y(m), m, 18)
    b += text(x0 + 86, 22, ttl, 'fg', 16, 'middle', weight=600)
    b += text(x0 + 86, 262, f'交叉 {crossings(L)} 处', 'accent' if i else 'muted', 16, 'middle')
figs['fig11'] = fig(480, 274, '左边是随便配对的 40 条直线，右边是重新配对后的 40 条直线', b, '图 11　同样 40 个噪声。左边每个噪声随便配一张图；右边每个噪声配它自己走到的那张图，直线就不再交叉。')

# 图 12：少步蒸馏
p = Plane(56, 400, 142, 112, bot=0, imgs=(1,)); b = p.b
b += poly([p.pt(t, x) for t, x in WALK[4]], 'accent', 3)
b += poly([p.pt(1, W4[0]), p.pt(.5, W4[2]), p.pt(0, W4[4])], 'ok', 2.4) + poly([p.pt(1, W4[0]), p.pt(0, W4[4])], 'warn', 2.4, '7 4')
for t, x in WALK[4]: b += dot(*p.pt(t, x), 'accent', 4.5)
b += text(p.X(.66), p.Y(.79), '学生 1 步', 'warn', 16, 'middle') + text(p.X(.60), p.Y(.47), '学生 2 步', 'ok', 16, 'middle') + text(p.X(.25), p.Y(.20), '老师 4 步', 'accent', 16, 'middle')
b += text(p.X(1) - 8, p.Y(.5) + 5, '0.5', 'accent', 15, 'end')
figs['fig12'] = fig(480, 184, '老师走四步的折线，学生两步和一步的直线', b, '图 12　老师的 4 步（蓝）、学生的 2 步（绿）、再合并成的 1 步（橙）。学生只要求在自己的落脚点上和老师重合。')

# 图 13：什么时候在做决定
x0_, x1_, y0_, h_ = 50, 440, 196, 150; X = lambda t: x0_ + (1 - t) * (x1_ - x0_); Yd = lambda d: y0_ - d * h_
b = seg(x0_, y0_, x1_, y0_, 'line', 1.5) + seg(x0_, y0_, x0_, Yd(1.08), 'line', 1.5)
b += text(x0_ - 8, Yd(1) + 5, '1', 'muted', 14, 'end') + text(x0_ - 8, y0_ + 5, '0', 'muted', 14, 'end') + text(x0_ + 6, 22, '还猜不准的程度', 'muted', 15)
for t in (1, .75, .5, .25, 0): b += seg(X(t), y0_, X(t), y0_ + 5, 'line', 1.5) + text(X(t), y0_ + 21, f'{t:g}', 'muted', 14, 'middle')
ts = [1 - i / 160 for i in range(0, 158)]
for n, w, col in ((1, 3.2, 'ok'), (4, 2.4, 'ok'), (16, 1.8, 'ok'), (64, 1.2, 'ok')): b += poly([(X(t), Yd(leftover(t, n))) for t in ts], col, w)
b += text(X(HALF[1]) + 9, Yd(.5) + 4, '1 个像素', 'ok', 15, 'start', halo=True)
for n in (4, 16, 64): b += text(X(HALF[n]) - 7, Yd(.5) + 12, f'{n}', 'ok', 15, 'end')
b += text(X(1), y0_ + 42, '_t_ = 1：噪声', 'muted', 15, 'middle' if x0_ > 60 else 'start') + text(X(0), y0_ + 42, '_t_ = 0：图', 'muted', 15, 'middle')
figs['fig13'] = fig(480, 246, '像素数不同时，还猜不准的程度随 t 变化的曲线', b, '图 13　纵轴是猜的图和真图的平均平方误差，1 是完全不知道，0 是已经确定。图越大（数字是像素数），曲线越往左靠：在噪声还很多的时候就定下来了。')

# ———— 写文件 ————
toy = dict(eps=EPS, p=P, walk4=[round(x, 6) for x in W4], pr=[round(PW['r'], 6), round(PB['r'], 6)], pv=round(PV, 6), px0=round(PX0, 6), pe=round(PE, 6),
           share={str(k): round(v, 5) for k, v in SH.items()}, reflow=RN, l40=[[round(e, 4), m] for e, m in R40], half={str(k): round(v, 5) for k, v in HALF.items()}, dhi=round(D_HI, 5), dlo=round(D_LO, 5))
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items():
    assert '\n\n' not in v
    src = src.replace('{{' + k + '}}', v)
def repl(m):
    if m[1] not in N: raise KeyError(m[1])
    return N[m[1]]
src = re.sub(r'\{\{n:([A-Za-z0-9_]+)\}\}', repl, src)
left = re.findall(r'\{\{[^}]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/flow-matching.md').write_text(src, encoding='utf-8')
lab_src = HERE / 'lab.src.html'
if lab_src.exists():
    lab = lab_src.read_text(encoding='utf-8'); assert '/*__CORE__*/' in lab and '/*TOY*/' in lab
    lab = lab.replace('/*__CORE__*/', (HERE / 'core.js').read_text(encoding='utf-8'))
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    out = ROOT / 'public/labs/flow-matching/index.html'; out.parent.mkdir(parents=True, exist_ok=True); out.write_text(lab, encoding='utf-8')
if __name__ == '__main__':
    print(json.dumps({k: v for k, v in N.items() if 'table' not in k and k != 'walk4'}, ensure_ascii=False)); print(N['walk4']); print(N['errtable']); print(N['reflowtable'])
