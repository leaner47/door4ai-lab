"""「同一个问题，为什么每次答案不一样」一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/llm-nondeterminism/toy.py
  → 生成 src/content/blog/llm-nondeterminism.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/llm-nondeterminism/toy.json，并把同一组数写进实验页的 /*TOY*/…/*END*/
小模型与 FP32 模拟的数由 sim.mjs 用实验页里的同一份代码算出（约 10 s）；小模型的权重由 train_tiny.mjs 训练得到。
"""
import itertools, json, math, pathlib, re, subprocess
from collections import Counter
from fractions import Fraction as Fr
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLUG = 'llm-nondeterminism'

# ———— 第一部分：抽签 ————
CAND = ['中国', '长江', '东海']; REST = ['东部', '入海口', '边上']
Z = [9, 8.5, 8.0625]                                   # 三个候选的分数（示意）
P = [0.5, 0.3, 0.2]                                    # softmax 之后取整，前半讲用
def softmax(z, T=1):
    m = max(z); e = [math.exp((v - m) / T) for v in z]; s = sum(e); return [v / s for v in e]
EZ = [math.exp(v - 9) for v in Z]; PZ = softmax(Z)
assert [round(p, 1) for p in PZ] == P
def lcg(seed, n):                                       # x ← (5x + 3) 除以 16 的余数
    out = []; x = seed
    for _ in range(n): x = (5 * x + 3) % 16; out.append(x)
    return out
SEEDS = {3: lcg(3, 3), 5: lcg(5, 3), 2: lcg(2, 3)}
def pick(u): return 0 if u < P[0] else (1 if u < P[0] + P[1] else 2)
def temp(p, T): a = [v ** (1 / T) for v in p]; s = sum(a); return [v / s for v in a]
def same(p): return sum(v * v for v in p)
S1 = same(P); P05 = temp(P, 0.5); TT = {T: temp(P, T) for T in (1, 0.5, 0.2, 0.1)}

# ———— 第二部分：BF16 加法（用分数精确计算，再舍入） ————
def rnd(x, bits):
    """舍入到 1 + bits 位有效数字，正中间取偶数。"""
    x = Fr(x)
    if x == 0: return x
    s = 1 if x > 0 else -1; a = abs(x); e = 0
    while a >= 2: a /= 2; e += 1
    while a < 1: a *= 2; e -= 1
    q = a * 2 ** bits; n = q.numerator // q.denominator; r = q - n
    if r > Fr(1, 2) or (r == Fr(1, 2) and n % 2): n += 1
    return s * Fr(n, 2 ** bits) * Fr(2) ** e
bf16 = lambda x: rnd(x, 7)
def addup(v):
    t = Fr(0); steps = []
    for i, x in enumerate(v):
        ex = t + Fr(x); t = bf16(ex); steps.append((float(ex), float(t)))
    return float(t), steps
TERMS4 = [128, 0.5, 0.5, -120]; TERMS8 = [128, 0, 0.5, 0.5, -120, 0, 0, 0]; RIVAL = 8.5
LR, LR_STEPS = addup(TERMS4); MID, MID_STEPS = addup([0.5, 0.5, 128, -120])
assert (LR, MID) == (8, 9)
PERM = Counter(addup(p)[0] for p in itertools.permutations(TERMS4))
def segsum(v, k):
    n = len(v) // k; parts = [addup(v[i * n:(i + 1) * n])[0] for i in range(k)]
    return addup(parts)[0], parts
UNITS = 4
SEG = {k: segsum(TERMS8, k) for k in (1, 2, 4)}
assert [SEG[k][0] for k in (1, 2, 4)] == [8, 8, 9]
PLO = softmax([LR] + Z[1:])

# ———— 第三部分：小模型与真实长度的模拟（同一份 JS 核心） ————
SIM = json.loads(subprocess.run(['node', str(HERE / 'sim.mjs')], capture_output=True, text=True, check=True).stdout)
MG = SIM['margins']; EX = SIM['flip']['ex']
flip_all = [SIM['flip']['d16']] + SIM['others']

# ———— 文中用到的数字 ————
f3 = lambda v: f'{v:.3f}'
f4 = lambda v: f'{v:.4f}'
pt = lambda v, d=1: f'{v * 100:.{d}f}%'
def f7(v): return f'{v:.7f}'
def num(v): s = f'{v:g}' if abs(v) < 1e5 else f'{v}'; return s.replace('-', '−')
near = [m for m in MG if m['gap'] < 1 and len(set(m['top'])) > 1]
big = [m['gap'] for m in MG if m['gap'] >= 1]
N = {
    'e1': f4(EZ[1]), 'e2': f4(EZ[2]), 'esum': f4(sum(EZ)), 'pz0': f4(PZ[0]), 'pz1': f4(PZ[1]), 'pz2': f4(PZ[2]),
    's1': f'{S1:.2f}', 's1p3': f'{S1 ** 3:.4f}', 's1p2': f4(S1 ** 2), 's1p3pc': pt(S1 ** 3), 's99': f'{0.99 ** 500:.4f}',
    'h0': f3(P05[0]), 'h1': f3(P05[1]), 'h2': f3(P05[2]), 'hs0': f3(P05[0] ** 2), 'hs1': f3(P05[1] ** 2), 'hs2': f3(P05[2] ** 2), 'hs': f3(same(P05)),
    **{f't{str(T).replace(".", "")}p': pt(p[0]) for T, p in TT.items()}, **{f't{str(T).replace(".", "")}s': pt(same(p)) for T, p in TT.items()},
    **{f't{str(T).replace(".", "")}c': pt(same(p) ** 3) for T, p in TT.items()},
    'plo0': pt(PLO[0]), 'phi0': pt(PZ[0]),
    'perm9': str(PERM[9.0]), 'perm85': str(PERM[8.5]), 'perm8': str(PERM[8.0]),
    'exa': f7(EX[0]), 'exb': f7(EX[1]), 'exA': str(EX[2]), 'exB': str(EX[3]), 'exmid': str((EX[2] + EX[3]) / 2), 'exdiff': f'{abs(EX[0] - EX[1]):.7f}',
    'fn': f'{SIM["flip"]["n"]:,}', 'fd32': pt(SIM['flip']['d32'] / SIM['flip']['n']), 'fd16': str(SIM['flip']['d16']),
    'flo': str(min(flip_all)), 'fhi': str(max(flip_all)), 'dots': f'{SIM["dots"]:,}'.replace(',', '{,}'), 'dotsest': f'{round(SIM["dots"] * SIM["flip"]["d16"] / SIM["flip"]["n"] / 10) * 10:,}',
    'params': f'{SIM["params"]:,}', 'perchar': str(SIM['perChar']), 'nchar': str(len(SIM['base']) - 3),
    'k0': str(SIM['t0']['n']), 'k0top': str(SIM['t0']['counts'][0]), 'k0first': str(SIM['t0']['first']), 'k0pre': str(SIM['t0']['first'] - 1),
    'k0fix': str(SIM['t0fix']['n']), 'k7': str(SIM['t7']['n']), 'k7seed': str(SIM['t7seed']['n']), 'k7both': str(SIM['t7both']['n']), 
    'split': str(SIM['split']), 'bigmin': f'{min(big):.0f}',
    'near1': str(near[0]['i']), 'nearrest': '、'.join(str(m['i']) for m in near[1:]), 'gn0': num(near[0]['gaps'][0]), 'gn1': num(near[0]['gaps'][1]),
    'gaps1': '、'.join(num(g) for g in MG[0]['gaps']), 'wob': num(max(max(m['gaps']) - min(m['gaps']) for m in MG)),
}
# 正文写死的几句话：换切法时谁反超、第 82 个字打平、第 52 个字没翻、两种固定切法写出的话从哪里开始不同
assert near[0]['top'] == ['又', '闷', '闷'] and near[0]['gaps'][1] == near[0]['gaps'][2] < 0 and all(m['gap'] < 0.2 for m in near)
assert MG[81]['gap'] == 0 and MG[51]['gaps'][1:] == [0, 0] and len(set(MG[51]['top'])) == 1 and len(set(MG[0]['top'])) == 1
assert SIM['t0fix']['n'] == SIM['t0fix1']['n'] == 1 and SIM['t0fix1']['texts'][0] == SIM['base'] and next(i for i, (a, b) in enumerate(zip(SIM['base'], SIM['t0fix']['texts'][0])) if a != b) - 2 == near[0]['i']
assert SIM['t0fp32']['n'] == 1 and MG[0]['gap'] < 1 and len(set(MG[0]['top'])) == 1 and min(big) >= 10

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    w = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{w} {C(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    a = math.atan2(y2 - y1, x2 - x1); L = 10; q = 0.42
    p1 = (x2 - L * math.cos(a - q), y2 - L * math.sin(a - q)); p2 = (x2 - L * math.cos(a + q), y2 - L * math.sin(a + q))
    return (line(x1, y1, x2 - 8 * math.cos(a), y2 - 8 * math.sin(a), col, w)
            + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=3): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def dot(x, y, col, r=5, hollow=False):
    st = f'style="fill:var(--bg);stroke:var(--{col});stroke-width:2"' if hollow else C(col)
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {st}/>'
def on(x, y, s, size=16): return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="middle" style="fill:var(--bg)">{esc(s)}</text>'
def fig(h, label, body, cap): return f'<figure class="fig">\n<svg viewBox="0 0 480 {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
COL = ['accent', 'warn', 'ok']
figs = {}

# 图 1：两遍对齐
def toks(y, who, words, k, col):
    s = text(8, y + 23, who, 'muted', 15); x = 66
    for i, t in enumerate(words):
        w = 16 * len(t) + 18; c = col if i >= k else 'line'
        s += box(x, y, w, 34, c, 2.4 if i == k else 1.5) + text(x + w / 2, y + 23, t, col if i >= k else 'fg', 16, 'middle'); x += w + 6
    return s
xa = 66 + 2 * 6 + 50 + 34; b = toks(12, '第一遍', ['上海', '在', '中国', '东部', '。'], 2, 'accent') + toks(62, '第二遍', ['上海', '在', '长江', '入海口', '。'], 2, 'warn')
b += arrow(xa + 25, 132, xa + 25, 102, 'fg') + text(xa + 40, 131, '第一个不同的位置', 'fg', 16)
figs['fig1'] = fig(144, '同一个问题的两遍回答逐个 token 对齐', b, '图 1　两遍回答逐个 token 对齐（一个框当作一个 token，真实的切法会更碎）。前两个相同，从第三个开始不同。')

# 图 2：概率条与三个种子
X0, XW = 20, 440; b = ''; c = 0
for i, p in enumerate(P): b += rect(X0 + c * XW + 1, 64, p * XW - 2, 38, COL[i]) + on(X0 + (c + p / 2) * XW, 89, CAND[i]); c += p
for v, lab in ((0, '0'), (0.5, '0.5'), (0.8, '0.8'), (1, '1')): b += text(X0 + v * XW, 122, lab, 'muted', 15, 'middle')
for sd, dy, anc, dx in ((3, 0, 'middle', 0), (5, 0, 'end', 8), (2, 0, 'start', -8)):
    u = SEEDS[sd][0] / 16; x = X0 + u * XW; col = COL[pick(u)]
    b += arrow(x, 32, x, 61, col) + text(x + dx, 24, f'种子 {sd}：{u:g}', col, 15, anc)
figs['fig2'] = fig(132, '三个候选按概率排成一条，三个种子的第一个随机数各落在一格里', b, '图 2　横条的宽度就是概率。三个种子算出三个不同的随机数，落进三个不同的格子，抽中的字也就不同。')

# 图 3：正方形
A, X0, Y0 = 250, 96, 46; b = text(X0 + A / 2, 18, '第一遍抽中谁', 'muted', 15, 'middle') + text(8, 20, '第二遍', 'muted', 15) + text(8, 40, '抽中谁', 'muted', 15); x = 0
for i in range(3):
    b += text(X0 + (x + P[i] / 2) * A, Y0 - 8, CAND[i], COL[i], 15, 'middle') + text(X0 - 8, Y0 + (x + P[i] / 2) * A + 5, CAND[i], COL[i], 15, 'end'); y = 0
    for j in range(3):
        if i == j: b += rect(X0 + x * A + 1, Y0 + y * A + 1, P[i] * A - 2, P[j] * A - 2, COL[i], 1) + on(X0 + (x + P[i] / 2) * A, Y0 + (y + P[j] / 2) * A + 5, f'{P[i] * P[j]:.2f}')
        else: b += box(X0 + x * A + 1, Y0 + y * A + 1, P[i] * A - 2, P[j] * A - 2, 'line', 1.2, 1)
        y += P[j]
    x += P[i]
b += text(362, 150, '有颜色的', 'fg', 15) + text(362, 172, '三块加起来', 'fg', 15) + text(362, 200, f'{S1:.2f}', 'fg', 22, weight=600)
figs['fig3'] = fig(Y0 + A + 8, '边长为 1 的正方形，对角线上三块的面积就是两遍抽中同一个的机会', b, '图 3　正方形的边长是 1，每条边都按 0.5、0.3、0.2 切开。只有对角线上的三块，两遍抽中的是同一个。')

# 图 4：连乘
b = ''
for k in range(4):
    v = S1 ** k; y = 10 + k * 40
    b += text(112, y + 20, ['还没到岔口', '过 1 个岔口', '过 2 个岔口', '过 3 个岔口'][k], 'fg', 16, 'end') + rect(122, y, 270 * v, 28, 'accent') + text(122 + 270 * v + 8, y + 20, pt(v) if k else '100%', 'accent', 16)
figs['fig4'] = fig(172, '过每个岔口之后两遍仍然完全相同的机会', b, '图 4　两遍到这里仍然一字不差的机会。每过一个岔口，蓝条就只剩下原来的 38%。')

# 图 5：温度与两次相同的机会
X = lambda T: 56 + 400 * T / 2; Y = lambda v: 206 - 176 * v; b = ''
for v in (0, .25, .5, .75, 1): b += line(56, Y(v), 456, Y(v), 'line', 1.5 if v == 0 else 1, None if v == 0 else '3 4') + text(48, Y(v) + 5, f'{v * 100:.0f}%', 'muted', 14, 'end')
for T in (0, .5, 1, 1.5, 2): b += text(X(T), 226, f'{T:g}', 'muted', 14, 'middle')
pts = [(0, 1.0)] + [(T / 50, same(temp(P, T / 50))) for T in range(2, 101)]
b += '<polyline points="' + ' '.join(f'{X(t):.1f},{Y(v):.1f}' for t, v in pts) + f'" {S_("accent", 2.6)}/>'
for T, v, lab in ((0, 1, '温度 0：100%'), (.5, .5, '温度 0.5：50%'), (1, .38, '温度 1：38%')): b += dot(X(T), Y(v), 'accent', 5.5) + text(X(T) + (0 if T == 0 else 12), Y(v) - (13 if T == 0 else 9), lab, 'fg', 15)
b += text(456, 246, '温度', 'muted', 14, 'end')
figs['fig5'] = fig(254, '一个岔口两遍相同的机会随温度变化', b, '图 5　一个岔口上，两遍选中同一个的机会。温度往左降到 0，机会升到 100%。')

# 图 6：真实数据，横向按 token 数、纵向按次数成比例
X0, XW, H = 14, 330, 100; x103 = X0 + XW * 102 / 1000; b = rect(X0, 40, x103 - X0, H, 'line', 2)
b += rect(x103 + 3, 40, X0 + XW - x103 - 3, H * .992, 'accent', 2) + rect(x103 + 3, 40 + H * .992 + 12, X0 + XW - x103 - 3, H * .008, 'warn', 0)
b += text(X0, 24, '前 102 个 token：1000 遍全相同', 'fg', 15) + on((x103 + X0 + XW) / 2, 96, '992 遍：Queens, New York') + text(x103 + 6, 40 + H + 34, '8 遍：New York City', 'warn', 16)
b += text(358, 72, '写完时', 'fg', 16) + text(358, 104, '80 种', 'fg', 24, weight=600) + text(358, 130, '不同的回答', 'fg', 16)
figs['fig6'] = fig(184, '温度 0 时同一句提示跑 1000 遍的结果', b, '图 6　温度 0，同一句提示跑 1000 遍（数据来自 Thinking Machines，2025 年 9 月）。横向是 token 的位置，纵向是遍数，都按比例画；橙色那条细线就是 8 遍。')

# 图 7：两段格线，同一比例
U = 146; b = ''
def grid(y, lo, ticks, labels, title):
    s = text(12, y - 34, title, 'fg', 15) + line(12, y, 12 + 3 * U + 14, y)
    for t in ticks: s += line(19 + (t - lo) * U, y - 9, 19 + (t - lo) * U, y + 9, 'muted', 1.3)
    for t in labels: s += text(19 + (t - lo) * U, y + 28, num(t), 'muted', 15, 'middle')
    return s
b += grid(62, 8, [8 + i / 16 for i in range(49)], [8, 9, 10, 11], '8 到 16 之间：一格 0.0625')
b += grid(172, 126.5, [126.5, 127, 127.5, 128, 129], [127, 128, 129], '128 到 256 之间：一格 1')
xh = 19 + 2 * U; b += dot(19 + 1.5 * U, 172, 'accent', 6) + dot(xh, 172, 'warn', 6, True) + f'<path d="M{xh:.1f} 160 Q{xh - U / 4:.1f} 132 {xh - U / 2 + 12:.1f} 154" {S_("warn", 2.2)}/><path d="M{xh - U / 2 + 4:.1f} 161 l3 -11.5 l7.5 8 z" {C("warn")}/>' + text(xh, 150, '128.5', 'warn', 15, 'start')
figs['fig7'] = fig(208, 'BF16 在 8 附近和 128 附近的格线，按同一比例画', b, '图 7　两条线用同一把尺子画，每根竖线是 BF16 存得下的一个数。128 左边一格还是 0.5，右边一格就是 1，所以 128.5 没有自己的格线。')

# 图 8：两种顺序
def lane(x, title, rows, col):
    s = text(x + 110, 22, title, 'fg', 16, 'middle', 600)
    for i, (l, r, lost) in enumerate(rows):
        y = 38 + i * 56; s += box(x, y, 220, 40, 'warn' if lost else 'line', 2 if lost else 1.5) + text(x + 12, y + 26, l, 'fg', 16) + text(x + 208, y + 26, r, 'warn' if lost else 'muted', 16, 'end')
        if i < 2: s += arrow(x + 110, y + 41, x + 110, y + 55, 'muted', 1.6)
    return s
b = lane(8, '从左往右加', [('128 + 0.5 = 128.5', '存成 128', True), ('128 + 0.5 = 128.5', '存成 128', True), ('128 − 120 = 8', '存成 8', False)], 'warn')
b += lane(252, '先加两个 0.5', [('0.5 + 0.5 = 1', '存成 1', False), ('128 + 1 = 129', '存成 129', False), ('129 − 120 = 9', '存成 9', False)], 'accent')
b += text(118, 224, '得 8', 'accent', 20, 'middle', 600) + text(362, 224, '得 9', 'accent', 20, 'middle', 600)
figs['fig8'] = fig(236, '同样四个数按两种顺序相加，每一步存成 BF16', b, '图 8　同样四个数，两种顺序。橙色的两步各丢掉了一个 0.5；右边先把两个 0.5 凑成 1，一点没丢。')

# 图 9：名次
def rank(y, title, a, win):
    X = lambda v: 30 + (v - 7.75) * 420 / 1.5; s = text(8, y - 48, title, 'fg', 15) + line(20, y, 460, y)
    for t in (8, 8.5, 9): s += line(X(t), y - 6, X(t), y + 6, 'muted', 1.3) + text(X(t), y + 26, f'{t:g}', 'muted', 14, 'middle')
    s += dot(X(8.0625), y, 'ok', 6) + text(X(8.0625) + 6, y - 14, '东海', 'ok', 15) + dot(X(8.5), y, 'warn', 6) + text(X(8.5), y - 14, '长江' + ('：第一名' if win == 1 else ''), 'warn', 15, 'middle', 600 if win == 1 else None)
    s += dot(X(a), y, 'accent', 6) + text(X(a) - (6 if a == 8 else 0), y - 14, '中国' + ('：第一名' if win == 0 else ''), 'accent', 15, 'end' if a == 8 else 'middle', 600 if win == 0 else None)
    return s
figs['fig9'] = fig(218, '两种加法顺序下三个候选的分数位置', rank(72, '从左往右加：「中国」得 8', 8, 1) + rank(178, '先加两个 0.5：「中国」得 9', 9, 0), '图 9　横轴是分数。「长江」和「东海」没有动，只有「中国」从 8 跳到 9，第一名就换了人。')

# 图 10、11：四个单元
def units(owner, y0=30):
    s = ''
    for u in range(4):
        x = 6 + u * 119; s += text(x + 55, 20, f'单元 {u + 1}', 'muted', 15, 'middle') + box(x, y0, 110, 176, 'line', 1.5)
        s += owner(u, x)
    return s
def cells(x, y, vals): return box(x + 7, y, 96, len(vals) * 19 + 10, 'accent', 2, 4) + ''.join(text(x + 55, y + 19 + i * 19, num(v), 'accent', 15, 'middle') for i, v in enumerate(vals))
def o10(u, x): return cells(x, 38, TERMS8) + text(x + 55, 228, '得 8', 'accent', 17, 'middle', 600) if u == 0 else rect(x + 7, 38, 96, 30, 'line', 4) + text(x + 55, 58, f'{u + 1} 号的整行', 'muted', 14, 'middle')
figs['fig10'] = fig(240, '一批四个人时，每个单元负责一个人的一整行', units(o10), '图 10　这一批有 4 个人（你是 1 号）。4 个单元一人管一整行，你的 8 个数由单元 1 从头加到尾。')
def o11(u, x): return cells(x, 38, TERMS8[u * 2:u * 2 + 2]) + text(x + 55, 228, f'得 {num(SEG[4][1][u])}', 'accent', 17, 'middle', 600)
figs['fig11'] = fig(278, '一批只有你一个人时，你的一行被切成四段分给四个单元', units(o11) + text(240, 264, '合并：128 + 1 − 120 + 0 = 9', 'fg', 17, 'middle', 600), '图 11　这一批只有你一个人。你的 8 个数切成 4 段，每个单元加一段，最后合并。两个 0.5 正好分在同一段里。')

# 图 12：FP32 的两个和跨在格线正中间的两边
b = text(12, 20, 'BF16 的两条相邻格线', 'fg', 15); x0, x1, y = 60, 420, 62; mid = (x0 + x1) / 2
b += line(20, y, 460, y) + ''.join(line(x, y - 10, x, y + 10, 'muted', 1.6) for x in (x0, x1)) + text(x0, y + 30, N['exA'], 'muted', 15, 'middle') + text(x1, y + 30, N['exB'], 'muted', 15, 'middle') + line(mid, y - 16, mid, y + 16, 'fg', 1.6, '4 3') + text(mid, y - 24, f'正中间 {N["exmid"]}', 'fg', 15, 'middle')
y2 = 176; W = 12e-6; X = lambda v: mid + (v - float(N['exmid'])) / W * 200
b += line(mid - 4, y + 18, 30, y2 - 34, 'line', 1.2, '3 4') + line(mid + 4, y + 18, 450, y2 - 34, 'line', 1.2, '3 4') + text(240, y2 - 40, f'放大约 {round(200 / W / (360 / (EX[3] - EX[2])) / 100) * 100:,} 倍', 'muted', 14, 'middle')
b += line(20, y2, 460, y2) + line(mid, y2 - 16, mid, y2 + 16, 'fg', 1.6, '4 3')
for v, lab, anc in ((EX[0], '不切', 'middle'), (EX[1], '切 4 段', 'middle')): b += dot(X(v), y2, 'accent', 6) + text(X(v), y2 - 14, lab, 'accent', 15, anc) + text(X(v), y2 + 30, f7(v), 'fg', 15, 'middle')
b += arrow(X(EX[0]) - 14, y2 + 46, X(EX[0]) - 58, y2 + 46, 'warn') + text(X(EX[0]) - 66, y2 + 51, N['exA'], 'warn', 15, 'end') + arrow(X(EX[1]) + 14, y2 + 46, X(EX[1]) + 54, y2 + 46, 'warn') + text(X(EX[1]) + 60, y2 + 51, N['exB'], 'warn', 15)
figs['fig12'] = fig(y2 + 62, '两个几乎相同的和落在 BF16 两条格线正中间的两侧', b, f'图 12　模拟出来的一行，4096 项。两种切法的和只差 {N["exdiff"]}，却落在正中间的两边，存成 BF16 就差了整整一格。')

# 图 13：小模型每一步的领先幅度
X = lambda i: 50 + 418 * (i - .5) / len(MG); Y = lambda g: 196 - 160 * (math.log2(max(g, 1 / 64)) + 6) / 10.4; b = text(8, 18, '第一名领先多少分', 'muted', 15)
for g in (1 / 16, 1 / 4, 1, 4, 16): b += line(50, Y(g), 468, Y(g), 'line', 1, '3 4') + text(44, Y(g) + 5, f'{g:g}', 'muted', 13, 'end')
b += line(50, 196, 468, 196)
for m in MG:
    n_ = m in near; b += line(X(m['i']), 196, X(m['i']), Y(m['gap']), 'warn' if n_ else 'accent', 2.4 if n_ else 1.1) + dot(X(m['i']), Y(m['gap']), 'warn' if n_ else 'accent', 4.5 if n_ else 2.4)
for m in near + [MG[0]]:
    c_ = 'warn' if m in near else 'accent'
    b += text(X(m['i']), 216, str(m['i']), c_, 14, 'middle')
b += text(468, 238, '第几个字', 'muted', 14, 'end')
figs['fig13'] = fig(246, '小模型写每个字时第一名领先第二名多少分', b, f'图 13　小模型写 {N["nchar"]} 个字（加最后的结束），每一步第一名领先第二名多少分。纵轴每一格差 4 倍。橙色的几步，换一种切法第一名就换人；第 82 个字两名打平，点落在最底下。')

# 图 14：固定切法
b = ''
segs = ['128, 0', '0.5, 0.5', '−120, 0', '0, 0']
for r, (B, who) in enumerate(((1, [1, 2, 3, 4]), (2, [1, 1, 2, 2]), (4, [1, 1, 1, 1]))):
    y = 34 + r * 62; b += text(8, y + 12, f'{B} 个人', 'fg', 16)
    for i, s in enumerate(segs):
        x = 70 + i * 88; b += box(x, y - 8, 80, 30, 'accent', 1.8, 4) + text(x + 40, y + 12, s, 'accent', 15, 'middle') + text(x + 40, y + 38, f'单元 {who[i]}', 'muted', 13, 'middle')
    b += text(430, y + 13, '= 9', 'fg', 18, weight=600)
figs['fig14'] = fig(212, '不管一批有几个人，一律切成同样四段，按同样次序合并', b, '图 14　固定切法。三种人数下，段的边界和合并的次序都一样，变的只是哪个单元来算，所以都得 9。')

# ———— 输出 ————
toy = {'terms4': TERMS4, 'terms8': TERMS8, 'rival': RIVAL, 'poolSeed': 2}
(HERE / 'toy.json').write_text(json.dumps({**toy, 'scores': Z, 'p': P, 'sim': SIM}, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / f'public/labs/{SLUG}/index.html'; lab = LAB.read_text(encoding='utf-8')
lab2, cnt = re.subn(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S); assert cnt == 1
LAB.write_text(lab2, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
unused = [k for k in list(figs) + ['n:' + k for k in N] if '{{' + k + '}}' not in src]
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / f'src/content/blog/{SLUG}.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False)); print('没用到的占位符', unused); print('种子', SEEDS)
