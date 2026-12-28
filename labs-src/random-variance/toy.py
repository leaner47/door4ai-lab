"""「随机数、平均与方差」一讲的贯穿算例：一枚硬币，正面 +1、反面 −1。文章分镜图、文中数字与实验页共用。
运行：python3 labs-src/random-variance/toy.py
  → 生成 src/content/blog/random-variance.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/random-variance/toy.json，并抄进实验页的 TOY 常量（各实验控件的默认值）
只用标准库；凡是「真抛一次」的地方都用固定的随机种子，重跑结果不变。
"""
import itertools, json, math, pathlib, random, re
from math import comb
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
mean = lambda v: sum(v) / len(v)

# ———— 1、2：一枚硬币，和一枚 ±3 的 ————
COIN = [1, -1]
VAR = lambda v: mean([(x - mean(v)) ** 2 for x in v])      # 各种可能机会相同时的方差
assert mean(COIN) == 0 and VAR(COIN) == 1 and VAR([3, -3]) == 9
rng = random.Random(1)
ROUNDS = [sum(rng.choice(COIN) for _ in range(100)) for _ in range(10)]   # 开头：10 轮，每轮 100 次
RMS10 = math.sqrt(mean([v * v for v in ROUNDS]))

# ———— 3、4、5：全部列出来 ————
OUT2 = list(itertools.product(COIN, repeat=2)); OUT4 = list(itertools.product(COIN, repeat=4))
V2 = VAR([sum(o) for o in OUT2]); V3 = VAR([sum(o) for o in itertools.product(COIN, repeat=3)]); V4 = VAR([sum(o) for o in OUT4])
assert (V2, V3, V4) == (2, 3, 4)

# ———— 6、7：n 枚硬币的准确机会 ————
def pmf(n): return {2 * k - n: comb(n, k) / 2 ** n for k in range(n + 1)}
def within(n, m): return sum(p for s, p in pmf(n).items() if abs(s) <= m * math.sqrt(n) + 1e-9)
def erf_in(m): return math.erf(m / math.sqrt(2))
DN = 128; SQ = math.sqrt(DN)
WALKS = []
rw = random.Random(4)
for _ in range(20):
    s, path = 0, [0]
    for _ in range(DN): s += rw.choice(COIN); path.append(s)
    WALKS.append(path)
W_IN = sum(abs(p[-1]) <= SQ for p in WALKS); W_FAR = max((p[-1] for p in WALKS), key=abs)

# ———— 9：0 到 1 之间的随机数 = 一串越来越小的硬币 ————
def halves(k): return [sum(c / 2 ** (i + 2) for i, c in enumerate(o)) for o in itertools.product(COIN, repeat=k)]
VH = {k: VAR(halves(k)) for k in range(1, 11)}
assert abs(VH[10] - 1 / 12) < 1e-6 and abs(VH[1] - 1 / 16) < 1e-15

# ———— 10：两串 ±1 的点积 ————
A = [1, -1, 1, 1, -1, -1, 1, -1]; B = [1, 1, -1, 1, -1, 1, 1, -1]
AB = [p * q for p, q in zip(A, B)]; DOT = sum(AB)
SQVALS = [0.5, 1.5]                                          # a² 的两种可能，平均是 1
PROD4 = [p * q for p in SQVALS for q in SQVALS]
assert mean(PROD4) == mean(SQVALS) ** 2 == 1

# ———— 11：随机矩阵一层层乘 ————
D, L = 64, 20
ri = random.Random(7)
x = [ri.choice(COIN) for _ in range(D)]
rms = lambda v: math.sqrt(mean([t * t for t in v]))
UNIT = [1.0]                                                 # σ = 1/√D 时，每层之后「数一般有多大」
for _ in range(L):
    x = [sum(ri.gauss(0, 1 / math.sqrt(D)) * t for t in x) for _ in range(D)]
    UNIT.append(rms(x))
SIGS = [0.25, 0.125, 0.0625]
CURVE = {s: [u * (s * math.sqrt(D)) ** l for l, u in enumerate(UNIT)] for s in SIGS}

f2 = lambda v: f'{v:.2f}'
f3 = lambda v: f'{v:.3f}'
pc = lambda v, d=1: f'{v * 100:.{d}f}%'
def big(v): return f'{round(v):,}'.replace(',', '{,}')
N = {
    'rounds1': ',\\ '.join('{%d}' % v for v in ROUNDS[:5]), 'rounds2': ',\\ '.join('{%d}' % v for v in ROUNDS[5:]),
    'rsq1': ' + '.join(str(v * v) for v in ROUNDS[:5]), 'rsq2': ' + '.join(str(v * v) for v in ROUNDS[5:]),
    'rsum': f'{sum(v * v for v in ROUNDS):,}'.replace(',', '{,}'), 'rmean': str(mean([v * v for v in ROUNDS])).rstrip('0').rstrip('.'), 'rms10': f'{RMS10:.1f}',
    'walk_far': f'${W_FAR}$',
    'sq2': f3(math.sqrt(2)), 'sq128': f'{SQ:.1f}',
    'in100_2': pc(within(100, 2)), 'in10k_2': pc(within(10000, 2)),
    'nin1': pc(erf_in(1)), 'nin2': pc(erf_in(2)), 'nin3': pc(erf_in(3), 2),
    **{f'h{S}c': f3(comb(64, (64 + S) // 2) / comb(64, 32)) for S in (8, 16, 24)},
    **{f'h{S}n': f3(math.exp(-(S / 8) ** 2 / 2)) for S in (8, 16, 24)},
    'v1': f'{VH[1]:.4f}', 'v2': f'{VH[2]:.4f}', 'v3': f'{VH[3]:.4f}', 'v12': f'{1/12:.4f}', 's12': f3(math.sqrt(1 / 12)),
    'init_hi': f'{CURVE[0.25][-1]/1e4:.0f}', 'init_mid': f2(CURVE[0.125][-1]), 'init_lo': f'{CURVE[0.0625][-1]*1e6:.2f}',
    'he30': f'{2**15:,}'.replace(',', '{,}'),
}

# ———— SVG 小工具：颜色只用 CSS 变量。约定：蓝 = 抛出来的数与和，绿 = 平均，橙 = 标准差 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{";opacity:"+str(op) if op else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    """s 里用 _x_ 标斜体变量"""
    extra = f' font-weight="{weight}"' if weight else ''
    parts = re.split(r'_([A-Za-z])_', s)
    body = ''.join(esc(p) if i % 2 == 0 else f'<tspan font-style="italic">{p}</tspan>' for i, p in enumerate(parts))
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{body}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=3): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{max(h, .8):.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col, sw=1.5, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def tri(x, y, col='ok', r=8): return f'<path d="M{x:.1f} {y:.1f} l{r} {r*1.6:.1f} h{-2*r} z" {C(col)}/>'          # 支点：平均
def sbar(x1, x2, y, col='warn', w=3):                                                                          # 标准差：两头带竖线的横杠
    return line(x1, y, x2, y, col, w) + line(x1, y - 6, x1, y + 6, col, w) + line(x2, y - 6, x2, y + 6, col, w)
def coin(x, y, v, r=14, lab=True):                                                                             # 实心 = 正面，空心 = 反面
    t = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:var(--{"accent" if v > 0 else "bg"});stroke:var(--accent);stroke-width:1.6"/>'
    return t + (text(x, y + 5, '+1' if v > 0 else '−1', 'bg' if v > 0 else 'accent', 14, 'middle', 600) if lab else '')
sg = lambda v: f'{v:+d}'.replace('-', '−') if v else '0'
mi = lambda v: str(v).replace('-', '−')
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：一枚硬币，平均是支点
b = ''; ox, u = 240, 110
for v in (-1, 1):
    b += rect(ox + v * u - 34, 50, 68, 72, 'accent') + text(ox + v * u, 40, '机会 1/2', 'fg', 15, 'middle')
    b += text(ox + v * u, 92, ('+1' if v > 0 else '−1'), 'bg', 18, 'middle', 600)
b += line(60, 123, 420, 123, 'fg', 2) + tri(ox, 125, 'ok', 10) + text(ox, 162, '平均 0', 'ok', 16, 'middle', 600)
figs['fig1'] = fig(480, 172, '两种结果各占一半机会，平均在正中间', b, '图 1　两根一样重的柱子放在 −1 和 +1，绿色的支点放在 0，两边正好平衡。这个支点就是平均。')

# 图 2：平均相同，散开不同
b = ''; u = 50
for i, (a, nm) in enumerate(((1, '记 ±1'), (3, '记 ±3'))):
    y = 52 + i * 104
    b += line(ox - 3.6 * u, y, ox + 3.6 * u, y, 'line', 1.5)
    for t in range(-3, 4): b += line(ox + t * u, y - 4, ox + t * u, y + 4, 'line', 1.5)
    for v in (-a, a):
        b += f'<circle cx="{ox + v*u:.1f}" cy="{y}" r="9" {C("accent")}/>' + text(ox + v * u, y - 18, sg(v), 'accent', 16, 'middle', 600)
    b += tri(ox, y + 3, 'ok', 7)
    b += sbar(ox, ox + a * u, y + 30) + text(ox + a * u + 12, y + 35, f'标准差 {a}', 'warn', 16)
    b += text(14, y + 5, nm, 'fg', 16)
figs['fig2'] = fig(480, 204, '两种记法平均都是 0，但一个一般偏离 1，一个一般偏离 3', b, '图 2　两种记法的平均都是 0（绿色支点），散开的程度差 3 倍。橙色横杠是标准差：一般偏离平均多远。')

# 图 3：抛两次，四种结果和平方
b = ''; cw = 92; u3 = 30; base = 150
heads = [(o, sum(o)) for o in OUT2]
for i, (o, s) in enumerate(heads):
    cx = 48 + i * cw
    b += coin(cx - 17, 24, o[0]) + coin(cx + 17, 24, o[1])
    b += text(cx, 64, f'和 {sg(s)}', 'accent', 16, 'middle', 600)
    side = abs(s) * u3
    if s: b += box(cx - side / 2, base - side, side, side, 'warn', 1.8, 2) + text(cx, base - side / 2 + 5, str(s * s), 'warn', 16, 'middle')
    else: b += f'<circle cx="{cx}" cy="{base - 3}" r="3" {C("warn")}/>' + text(cx, base - 14, '0', 'warn', 16, 'middle')
cx = 48 + 4 * cw + 14; side = math.sqrt(V2) * u3
b += text(cx, 29, '四个平方', 'ok', 15, 'middle') + text(cx, 64, '取平均', 'ok', 15, 'middle')
b += f'<rect x="{cx - side/2:.1f}" y="{base - side:.1f}" width="{side:.1f}" height="{side:.1f}" rx="2" style="fill:none;stroke:var(--ok);stroke-width:2.6"/>' + text(cx, base - side / 2 + 5, '2', 'ok', 16, 'middle', 600)
b += sbar(cx - side / 2, cx + side / 2, base + 16) + text(cx, base + 42, '边长 1.41', 'warn', 15, 'middle')
b += text(48 + 1.5 * cw, base + 24, '方块的边长 = 离 0 的距离，面积 = 平方', 'muted', 15, 'middle')
figs['fig3'] = fig(480, 200, '抛两次的四种结果、和、平方，以及平方的平均', b, '图 3　实心圆是正面，空心圆是反面。橙色方块的面积是「离 0 的距离」的平方：4、0、0、4。绿色方块是它们的平均，面积 2 是方差，边长 1.41 是标准差。')

# 图 4：展开 (a+b)²，中间那列抵消
b = ''; X4 = [40, 82, 168, 250, 332, 428]; y0 = 58; rh = 38
for xx, t in zip(X4, ['_a_', '_b_', '_a_²', '2_a__b_', '_b_²', '(_a_+_b_)²']): b += text(xx, 28, t, 'fg', 17, 'middle')
b += text(209, 28, '+', 'muted', 16, 'middle') + text(291, 28, '+', 'muted', 16, 'middle') + text(376, 28, '=', 'muted', 16, 'middle')
b += box(217, 40, 66, 4 * rh + 4, 'fg', 1.6)
for i, (p, q) in enumerate(OUT2):
    y = y0 + i * rh
    b += coin(X4[0], y, p) + coin(X4[1], y, q)
    b += text(X4[2], y + 6, '1', 'fg', 17, 'middle') + text(X4[3], y + 6, sg(2 * p * q), 'fg', 17, 'middle', 600) + text(X4[4], y + 6, '1', 'fg', 17, 'middle') + text(X4[5], y + 6, str((p + q) ** 2), 'fg', 17, 'middle')
y = y0 + 4 * rh + 12
b += text(61, y + 6, '平均', 'ok', 16, 'middle', 600)
for xx, t in zip(X4[2:], ['1', '0', '1', '2']): b += text(xx, y + 6, t, 'ok', 18, 'middle', 600)
b += text(209, y + 6, '+', 'muted', 16, 'middle') + text(291, y + 6, '+', 'muted', 16, 'middle') + text(376, y + 6, '=', 'muted', 16, 'middle')
figs['fig4'] = fig(480, y + 20, '四种结果逐行展开 (a+b) 的平方，再逐列取平均', b, '图 4　四种结果逐行展开，再逐列取平均。看框起来的那一列：两个 +2、两个 −2，平均是 0，只剩左右两列的 1 + 1 = 2。')

# 图 5：互不影响、照抄、相反
b = ''; pan = [('各抛各的', {-2: .25, 0: .5, 2: .25}, 2), ('照抄第一枚', {-2: .5, 2: .5}, 4), ('和第一枚相反', {0: 1.0}, 0)]
for i, (nm, d_, v) in enumerate(pan):
    cx = 80 + i * 160; ub = 26; bs = 150
    b += text(cx, 24, nm, 'fg', 16, 'middle', 600) + line(cx - 66, bs, cx + 66, bs, 'line', 1.5)
    for s in (-2, 0, 2):
        p = d_.get(s, 0)
        if p: b += rect(cx + s * ub - 15, bs - 100 * p, 30, 100 * p, 'accent')
        b += text(cx + s * ub, bs + 19, mi(s), 'muted', 15, 'middle')
    b += text(cx, bs + 48, f'方差 {v}', 'warn', 17, 'middle', 600)
    b += text(cx, bs + 72, {2: '标准差 1.41', 4: '标准差 2', 0: '标准差 0'}[v], 'warn', 15, 'middle')
figs['fig5'] = fig(480, 232, '第二枚硬币和第一枚的三种关系下，和的分布与方差', b, '图 5　柱子的高度是机会，横轴是两枚的和。只有「各抛各的」时，方差才是 1 + 1。')

# 图 6：抛四次的 16 种结果
b = ''; cw = 90; rh = 23; bs = 172
cols = {}
for o in OUT4: cols.setdefault(sum(o), []).append(o)
for s, lst in cols.items():
    cx = 240 + s / 2 * cw
    for j, o in enumerate(lst):
        y = bs - 14 - j * rh
        for k, v in enumerate(o): b += coin(cx - 25.5 + k * 17, y, v, 6.5, False)
    b += text(cx, bs + 20, sg(s), 'accent', 17, 'middle', 600) + text(cx, bs - 14 - len(lst) * rh + 2, f'{len(lst)} 种', 'muted', 15, 'middle')
b += line(14, bs, 466, bs, 'line', 1.5) + tri(240, bs + 26, 'ok', 7)
b += sbar(240 - cw, 240 + cw, bs + 50) + text(240 + cw + 12, bs + 55, '标准差 2', 'warn', 16)
figs['fig6'] = fig(480, bs + 66, '抛四次的十六种结果按和排成五列', b, '图 6　抛 4 次的 16 种结果，按「和」排成 5 列，每行 4 个圆是一种结果。橙色横杠是标准差：左右各 2。')

# 图 7：20 条真实的累加路径
b = ''; x0, xw, ym, uy = 40, 366, 136, 2.75
X = lambda k: x0 + xw * k / DN; Y = lambda s: ym - s * uy
b += line(x0, ym, x0 + xw, ym, 'line', 1.5)
for v in (-40, -20, 20, 40): b += text(x0 - 6, Y(v) + 5, mi(v), 'muted', 14, 'end')
b += text(x0 - 6, ym + 5, '0', 'muted', 14, 'end')
for p in WALKS: b += f'<polyline points="{" ".join(f"{X(k):.1f},{Y(s):.1f}" for k, s in enumerate(p))}" {S_("accent", 1.1, None, .5)}/>'
for sgn in (1, -1):
    b += f'<polyline points="{" ".join(f"{X(k):.1f},{Y(sgn*math.sqrt(k)):.1f}" for k in range(DN+1))}" {S_("warn", 3)}/>'
    b += line(X(0), Y(0), X(43), Y(sgn * 43), 'muted', 1.6, '5 5')
b += text(X(47), Y(41), '次次正面', 'muted', 15) + text(X(47), Y(-41) + 8, '次次反面', 'muted', 15)
b += text(X(DN) + 8, Y(SQ) + 5, '+11.3', 'warn', 16) + text(X(DN) + 8, Y(-SQ) + 5, '−11.3', 'warn', 16)
for k in (32, 64, 96, 128): b += text(X(k), 274, str(k), 'muted', 14, 'middle')
b += text(X(0), 274, '抛了', 'muted', 14, 'middle') + text(X(DN) + 22, 274, '次', 'muted', 14, 'middle')
figs['fig7'] = fig(480, 282, '二十条真实的累加路径和正负根号 n 的曲线', b, f'图 7　20 条蓝线，每条是真的抛 128 次、边抛边加。橙线是 ±√<i>n</i>：抛完 128 次，20 条里有 {W_IN} 条停在 ±11.3 之间。灰色虚线是最坏的情况，除了开头几步，没有一条跟得上它。')

# 图 8：柱子变成钟形
b = ''; ph = 120; bs = 156
for i, n in enumerate((4, 16, 64)):
    cx = 82 + i * 158; us = 20; pm = pmf(n); sd = math.sqrt(n)
    dens = lambda p: p * sd / 2                                     # 机会 ÷ 柱宽（以标准差为单位）
    top = 1 / math.sqrt(2 * math.pi)
    for s, p in pm.items():
        z = s / sd
        if abs(z) > 3.6: continue
        w = 2 / sd * us; h = dens(p) / top * ph * .9
        b += rect(cx + z * us - w / 2 + .6, bs - h, w - 1.2, h, 'accent', 1)
    b += f'<polyline points="{" ".join(f"{cx + z/10*us:.1f},{bs - math.exp(-(z/10)**2/2)*ph*.9:.1f}" for z in range(-35, 36))}" {S_("fg", 1.8)}/>'
    b += line(cx - 72, bs, cx + 72, bs, 'line', 1.5) + text(cx, 24, f'抛 {n} 次', 'fg', 16, 'middle', 600)
    b += sbar(cx - us, cx + us, bs + 14, 'warn', 2.4) + text(cx, bs + 38, f'±{int(sd)}', 'warn', 16, 'middle')
figs['fig8'] = fig(480, 206, '抛 4 次、16 次、64 次的和的分布，越来越贴近钟形曲线', b, '图 8　横轴都按标准差缩放，让三张图的橙色横杠一样宽。抛得越多，柱子越细，顶端越贴近同一条钟形曲线。')

# 图 9：平均越来越集中
b = ''; u9 = 150; cx = 176
for i, n in enumerate((4, 16, 64)):
    bs = 74 + i * 84; pm = pmf(n); mx = max(pm.values()); sd = 1 / math.sqrt(n)
    for s, p in pm.items():
        h = 52 * p / mx
        w9 = min(6, 2 / n * u9 * .8)
        if h > .3: b += rect(cx + s / n * u9 - w9 / 2, bs - h, w9, h, 'accent', 1)
    b += line(cx - u9 - 8, bs, cx + u9 + 8, bs, 'line', 1.5) + sbar(cx - sd * u9, cx + sd * u9, bs + 13, 'warn', 2.6)
    b += text(346, bs - 26, f'抛 {n} 次取平均', 'fg', 16) + text(346, bs - 2, f'标准差 {sd:g}', 'warn', 16)
for v, t in ((-1, '−1'), (0, '0'), (1, '+1')): b += text(cx + v * u9, 280, t, 'muted', 15, 'middle')
figs['fig9'] = fig(480, 288, '抛 4 次、16 次、64 次取平均，越来越集中在 0 附近', b, '图 9　三行用同一把尺子，都是从 −1 到 +1。次数乘 4，平均散开的程度就减半：0.5、0.25、0.125。')

# 图 10：一串越来越小的硬币拼出均匀随机数
b = ''; u10 = 320; cx = 184
rows = [(0, 34)] + [(k, 34 + k * 62) for k in (1, 2, 3)]
pts = {0: [0.0], **{k: sorted(halves(k)) for k in (1, 2, 3)}}
for k, y in rows[1:]:
    step = 1 / 2 ** (k + 1)
    for v in pts[k - 1]:
        for s in (-1, 1): b += line(cx + v * u10, y - 62 + 6, cx + (v + s * step) * u10, y - 6, 'muted', 1.2)
for k, y in rows:
    b += line(cx - u10 / 2, y, cx + u10 / 2, y, 'line', 1)
    for v in pts[k]: b += f'<circle cx="{cx + v*u10:.1f}" cy="{y}" r="5" {C("accent")}/>'
for k, y in rows[1:]:
    b += text(360, y - 6, f'第 {k} 枚：±1/{2**(k+1)}', 'fg', 15) + text(360, y + 15, f'方差加到 {VH[k]:.4f}', 'warn', 15)
y = rows[-1][1]
for v, t in ((-.5, '−0.5'), (0, '0'), (.5, '0.5')): b += text(cx + v * u10, y + 26, t, 'muted', 15, 'middle')
figs['fig10'] = fig(480, y + 36, '用正负四分之一、八分之一、十六分之一的硬币一步步拼出均匀的随机数', b, '图 10　从 0 出发，每抛一枚就往左或往右挪一步，步子一次比一次小一半。每一行的蓝点间隔都相等，越往下越密，最后铺满 −0.5 到 0.5。右边的方差是抛到这一枚为止加起来的。')

# 图 11：点积就是抛硬币
b = ''; X11 = lambda i: 76 + i * 42
for (nm, v, y) in (('_a_', A, 26), ('_b_', B, 68), ('乘积', AB, 132)):
    b += text(32, y + 6, nm, 'fg', 16 if len(nm) == 2 else 18, 'middle')
    for i, t in enumerate(v): b += coin(X11(i), y, t)
for i in range(8): b += text(X11(i), 105, '↓', 'muted', 16, 'middle')
b += text(X11(7) + 34, 138, f'和 {sg(DOT)}', 'accent', 17, 'start', 600)
b += text(X11(3) + 21, 176, '每个乘积是 +1 还是 −1，仍然机会各半：等于抛了 8 次', 'muted', 15, 'middle')
figs['fig11'] = fig(480, 188, '两串各 8 个正负一逐项相乘，乘积还是正负一', b, f'图 11　上下两个数同号，乘积是 +1；异号，乘积是 −1。8 个乘积加起来就是点积，这次是 {sg(DOT)}。')

# 图 12：随机矩阵一层层乘
b = ''; x0, xw, yt, yh = 74, 270, 24, 220
X12 = lambda l: x0 + xw * l / L; Y12 = lambda v: yt + yh * (6.9 - math.log10(v)) / 13.8
SUP = str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹')
for e in (6, 4, 2, 0, -2, -4, -6):
    b += line(x0, Y12(10 ** e), x0 + xw, Y12(10 ** e), 'line', 1, '3 4' if e else None)
    b += text(x0 - 8, Y12(10 ** e) + 5, {6: '100 万', 4: '1 万', 2: '100', 0: '1', -2: '0.01', -4: '万分之一', -6: '百万分之一'}[e] if e >= -2 else f'10{str(e).translate(SUP)}', 'muted', 14, 'end')
for s, col, t in ((0.25, 'muted', '每层 × 2'), (0.125, 'accent', '每层 × 1'), (0.0625, 'muted', '每层 ÷ 2')):
    b += f'<polyline points="{" ".join(f"{X12(l):.1f},{Y12(v):.1f}" for l, v in enumerate(CURVE[s]))}" {S_(col, 2.6)}/>'
    for l in range(0, L + 1, 5): b += f'<circle cx="{X12(l):.1f}" cy="{Y12(CURVE[s][l]):.1f}" r="3.6" {C(col)}/>'
    yy = Y12(CURVE[s][-1])
    b += text(x0 + xw + 10, yy - 3, f'标准差 {s:g}', 'warn', 15) + text(x0 + xw + 10, yy + 16, t, 'fg' if col == 'muted' else 'accent', 15)
for l in (0, 5, 10, 15, 20): b += text(X12(l), yt + yh + 22, f'{l} 层' if l == L else str(l), 'muted', 14, 'middle')
figs['fig12'] = fig(480, yt + yh + 34, '三种初始标准差下，向量里的数随层数的变化', b, '图 12　64 维的向量连过 20 个随机矩阵，纵轴是向量里的数一般有多大，每一格差 100 倍。三条线用的是同一批随机数，只差初始的标准差。')

# ———— 输出 ————
toy = {'enumN': 4, 'askN': 100, 'uniK': 3, 'dotD': DN, 'init': {'d': D, 'L': L, 'sig': SIGS[0]}}      # 实验各控件的默认值
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
LAB = ROOT / 'public/labs/random-variance/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src)
assert not left, left
(ROOT / 'src/content/blog/random-variance.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False, indent=0))
print('walk ends', [p[-1] for p in WALKS]); print('unit', [round(u, 2) for u in UNIT])
