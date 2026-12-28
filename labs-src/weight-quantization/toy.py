"""模型量化一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/weight-quantization/toy.py
  → 写 labs-src/weight-quantization/toy.json，并填进 public/labs/weight-quantization/index.html 的 /*TOY*/…/*END*/
  → 把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好，写到 src/content/blog/weight-quantization.md
只用标准库。量化部分全用分数（Fraction）精确计算；正好落在两条线中间时往上取，和 KV Cache 那一讲、实验页的 JS 一致。
"""
import json, math, pathlib, random, re, struct
from fractions import Fraction as F
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 贯穿算例 ————
W = [[F('0.49'), F('-0.32'), F('1.40'), F('-0.62')],
     [F('0.14'), F('0.08'), F('-0.21'), F('0.17')]]
X = [F(2), F(1), F(-1), F(3)]
BIG = F(7)                                                 # 离群值：1.40 换成 7.00
XB = [F(2), F(20), F(-1), F(3)]                            # 激活里的大数：x2 换成 20
W7 = [[W[0][0], W[0][1], BIG, W[0][3]], W[1]]

def rnd(a): return math.floor(a + F(1, 2))
def qgroup(vals, bits):
    m = 2 ** (bits - 1) - 1; s = max(abs(v) for v in vals) / m
    n = [max(-m, min(m, rnd(v / s))) for v in vals]
    return dict(scale=s, n=n, hat=[k * s for k in n], pos=[v / s for v in vals])
def quant(M, bits, mode):
    """mode: tensor / channel / group（每行再切成 2 个一组）。返回还原矩阵、编号、每格所用的 scale、各组 scale。"""
    H, N, S, scales = [[None] * 4 for _ in M], [[None] * 4 for _ in M], [[None] * 4 for _ in M], []
    if mode == 'tensor': gs = [[(i, j) for i in range(2) for j in range(4)]]
    elif mode == 'channel': gs = [[(i, j) for j in range(4)] for i in range(2)]
    else: gs = [[(i, j) for j in r] for i in range(2) for r in ((0, 1), (2, 3))]
    for g in gs:
        q = qgroup([M[i][j] for i, j in g], bits); scales.append(q['scale'])
        for (i, j), h, n in zip(g, q['hat'], q['n']): H[i][j], N[i][j], S[i][j] = h, n, q['scale']
    return dict(hat=H, n=N, s=S, scales=scales)
def mul(M, x): return [sum(a * b for a, b in zip(r, x)) for r in M]
def con(M, H, x): return [[(h - w) * c for w, h, c in zip(r, k, x)] for r, k in zip(M, H)]

Y = mul(W, X); Y7 = mul(W7, X); YB = mul(W, XB)
Q4, Q8 = quant(W, 4, 'tensor'), quant(W, 8, 'tensor')
C4 = con(W, Q4['hat'], X)
G = {m: quant(W, 4, m) for m in ('tensor', 'channel', 'group')}
G7 = {m: quant(W7, 4, m) for m in ('tensor', 'channel', 'group')}
assert Y == [F('-2.60'), F('1.08')] and Y7 == [F('-8.20'), F('1.08')] and YB[0] == F('-8.68')
assert mul(Q4['hat'], X) == [F('-2.80'), F('1.20')]

# AWQ：第一行，第 2 列的权重乘 2、x2 除以 2
S1 = Q4['scales'][0]
AW = [W[0][0], W[0][1] * 2, W[0][2], W[0][3]]; AX = [XB[0], XB[1] / 2, XB[2], XB[3]]
AQ = qgroup(AW, 4); assert AQ['scale'] == S1
Y_RTN_B = sum(a * b for a, b in zip(Q4['hat'][0], XB)); Y_AWQ = sum(a * b for a, b in zip(AQ['hat'], AX))
# GPTQ 的示意：误差由下一个还没压的权重补
acc, GP = F(0), []
for j in range(4):
    want = W[0][j] - acc / X[j]; n = max(-7, min(7, rnd(want / S1))); h = n * S1
    acc += (h - W[0][j]) * X[j]; GP.append(dict(want=want, pos=want / S1, n=n, hat=h, acc=acc))
Y_GPTQ = sum(g['hat'] * x for g, x in zip(GP, X)); assert Y_GPTQ == Y[0]
NAIVE = [sum(C4[0][:k + 1]) for k in range(4)]

# ———— 浮点位模式（struct 真转换；BF16 = FP32 就近舍入，平局取偶） ————
def f32(v): return struct.unpack('>I', struct.pack('>f', v))[0]
def b_fp32(v): b = f32(v); return format(b, '032b'), struct.unpack('>f', struct.pack('>I', b))[0]
def b_bf16(v):
    b = f32(v); r = ((b + 0x7FFF + ((b >> 16) & 1)) >> 16) & 0xFFFF
    return format(r, '016b'), struct.unpack('>f', struct.pack('>I', r << 16))[0]
def b_fp16(v):
    try: b = struct.pack('>e', float(v))
    except OverflowError: return ('1' if v < 0 else '0') + '11111' + '0' * 10, math.inf
    return format(struct.unpack('>H', b)[0], '016b'), struct.unpack('>e', b)[0]
A32, ABF, A16 = b_fp32(-0.32), b_bf16(-0.32), b_fp16(-0.32)
assert ABF == ('1011111010100100', -0.3203125) and b_bf16(70000)[1] == 70144 and b_fp16(70000)[1] == math.inf

# ———— 4096 项误差相加的模拟（单位：格） ————
D = 4096; rg = random.Random(12); TR = 5000
SIM = [sum(map(lambda _: rg.random(), range(D))) - D / 2 for _ in range(TR)]
SIMSD = math.sqrt(sum(v * v for v in SIM) / TR); SIMMAX = max(map(abs, SIM))

# ———— 真实规模（config.json 逐矩阵算；规格见文末出处） ————
def params(d, L, h, kv, ff, V): return L * (2 * d * d + 2 * d * kv * (d // h) + 3 * d * ff + 2 * d) + 2 * V * d + d
P8, P70 = params(4096, 32, 32, 8, 14336, 128256), params(8192, 80, 64, 8, 28672, 128256)
assert P8 == 8030261248 and P70 == 70553706496
gb = lambda P, b: P * b / 8 / 1e9
BITS = [('BF16', 16), ('INT8', 8), ('INT4', 4.125)]
CALC = P8 / (16384 * 2.52e9) * 1000                         # 硬件那一讲：4090 每秒 41.3e12 次乘加

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 整讲颜色：原来的权重 accent；还原的权重与误差 warn；格线 line/muted；标准答案 ok。浮点三段：符号 warn、指数 ok、尾数 accent
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;')
def t(x, y, s, col='fg', size=16, a='start', b=False, raw=False):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{a}"{" font-weight=%s600%s" % (chr(34), chr(34)) if b else ""} style="fill:var(--{col})">{s if raw else esc(s)}</text>'
def ln(x1, y1, x2, y2, col='line', w=1.5, dash='', op=1):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" style="stroke:var(--{col});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""}{f";opacity:{op}" if op != 1 else ""}"/>'
def rect(x, y, w, h, col='line', op=1, rx=4, stroke='', sw=1.5):
    st = f'fill:var(--{col});fill-opacity:{op}' if col else 'fill:none'
    if stroke: st += f';stroke:var(--{stroke});stroke-width:{sw}'
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{st}"/>'
def dot(x, y, col, r=5.5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:var(--{col})"/>'
def arrow(x1, y1, x2, y2, col, w=2, L=8):
    an = math.atan2(y2 - y1, x2 - x1); bx, by = x2 - L * math.cos(an), y2 - L * math.sin(an)
    p = [(x2 - L * math.cos(an + k * .45), y2 - L * math.sin(an + k * .45)) for k in (1, -1)]
    return ln(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" style="fill:var(--{col})"/>'
it = lambda s: f'<tspan font-style="italic">{s}</tspan>'
sub = lambda s: f'<tspan font-size="11.5" dy="4">{s}</tspan><tspan dy="-4">&#8203;</tspan>'
sup = lambda s: f'<tspan font-size="11.5" dy="-6">{s}</tspan><tspan dy="6">&#8203;</tspan>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
def d2(v, k=2, plus=False):
    v = float(v); s = f'{abs(v):.{k}f}'
    neg = v < 0 and float(s) != 0
    return ('−' if neg else '+' if plus and float(s) != 0 else '') + s
tx = lambda v, k=2: d2(v, k).replace('−', '-')               # KaTeX 里用的负号
figs = {}

# 图 1：矩阵乘向量
def cells(M, x0, y0, cw, ch, col, fmt=d2, op=.13, hot=()):
    b = ''
    for i, r in enumerate(M):
        for j, v in enumerate(r):
            h = (i, j) in hot
            b += rect(x0 + j * cw + 1.5, y0 + i * ch + 1.5, cw - 3, ch - 3, 'warn' if h else col, .3 if h else op) + t(x0 + j * cw + cw / 2, y0 + i * ch + ch / 2 + 5.5, fmt(v), 'fg', 16, 'middle')
    return b
b = cells(W, 14, 62, 58, 40, 'accent') + t(130, 48, it('W') + '（8 个权重）', 'accent', 16, 'middle', raw=True)
b += t(262, 108, '×', 'muted', 18, 'middle') + cells([[v] for v in X], 280, 22, 52, 40, 'muted', lambda v: d2(v, 0)) + t(306, 200, it('x'), 'muted', 16, 'middle', raw=True)
b += t(352, 108, '=', 'muted', 18, 'middle') + cells([[v] for v in Y], 372, 62, 70, 40, 'ok', op=.2) + t(407, 48, it('y'), 'ok', 16, 'middle', raw=True)
figs['fig1'] = fig(480, 210, '2 行 4 列的权重矩阵乘上 4 个数的输入，得到 2 个数的输出', b, '图 1　整讲的例子。<i>W</i> 的每一行和 <i>x</i> 对应相乘再相加，得到 <i>y</i> 的一个数。')

# 图 2–4：浮点位模式
CW, SG = 26.4, 9
def xcell(i, ne): return 14 + i * CW + (SG if i >= 1 else 0) + (SG if i > ne else 0)
def bitrow(bits, ne, y):
    b = ''
    for k, c in enumerate(bits):
        col = 'warn' if k == 0 else 'ok' if k <= ne else 'accent'; x = xcell(k, ne)
        b += rect(x, y, CW - 2, 28, col, .2, 3) + t(x + CW / 2 - 1, y + 19.5, c, col, 16, 'middle')
    return b
def tailrow(bits, y):                                       # FP32 的后 16 位全是尾数，连着排，两端和上一行对齐
    w = (16 * CW + 2 * SG) / 16
    return ''.join(rect(14 + k * w, y, w - 2, 28, 'accent', .2, 3) + t(14 + k * w + w / 2 - 1, y + 19.5, c, 'accent', 16, 'middle') for k, c in enumerate(bits))
mid = lambda a, c, ne: (xcell(a, ne) + xcell(c, ne) + CW - 2) / 2
b = bitrow(ABF[0], 8, 14)
for a, c, col, l1, l2 in ((0, 0, 'warn', '1', '负数'), (1, 8, 'ok', '125', '125 − 127 = −2'), (9, 15, 'accent', '36', '1 + 36/128 = 1.28125')):
    m = mid(a, c, 8); b += ln(xcell(a, 8) + 1, 50, xcell(c, 8) + CW - 3, 50, col, 2)
    b += t(m if a else m - 11, 72, l1, col, 16, 'middle' if a else 'start') + t(m if a else m - 11, 95, l2, col, 16, 'middle' if a else 'start')
b += t(240, 134, '−&#8202;1.28125 × 2' + sup('−2') + ' = −0.3203125', 'fg', 17, 'middle', True, raw=True)
figs['fig2'] = fig(480, 148, '负 0.32 的 BF16 位模式：1 位符号、8 位指数、7 位尾数', b, '图 2　−0.32 存成 16 位。橙色是符号，绿色是指数，蓝色是尾数。最下面一行是反着读回来的结果。')

r32 = f'{A32[1]:.9f}'.replace('-', '−'); r16 = f'{A16[1]:.7f}'.replace('-', '−')
b = t(14, 20, 'FP32') + t(466, 20, f'读回 {r32}', 'muted', 16, 'end') + bitrow(A32[0][:16], 8, 30) + tailrow(A32[0][16:], 61)
b += t(14, 122, 'BF16') + t(466, 122, '读回 −0.3203125', 'muted', 16, 'end') + bitrow(ABF[0], 8, 132)
b += t(14, 193, 'FP16') + t(466, 193, f'读回 {r16}', 'muted', 16, 'end') + bitrow(A16[0], 5, 203)
figs['fig3'] = fig(480, 240, '同一个负 0.32 分别用 FP32、BF16、FP16 存', b, '图 3　同一个 −0.32。FP32 有 32 位，折成两行。BF16 和 FP32 的指数一样长，只是蓝色的尾数短得多；FP16 的指数短 3 位，尾数长 3 位。')

b7, h7 = b_bf16(70000), b_fp16(70000)
b = t(14, 20, 'BF16') + t(466, 20, '读回 70144', 'ok', 16, 'end') + bitrow(b7[0], 8, 30) + t(mid(1, 8, 8), 78, '143 − 127 = 16', 'ok', 16, 'middle') + t(mid(9, 15, 8), 78, '9', 'accent', 16, 'middle')
b += t(14, 116, 'FP16') + t(466, 116, '读回 ∞', 'warn', 16, 'end') + bitrow(h7[0], 5, 126) + t(mid(1, 5, 5), 174, '全 1：装不下', 'ok', 16, 'middle')
figs['fig4'] = fig(480, 184, '70000 用 BF16 存读回 70144，用 FP16 存变成无穷大', b, '图 4　70000。BF16 差了 144，但装得下；FP16 的指数不够用，只能记成 ∞。')

# 图 5：8 个权重吸附到 15 条格线
XM = lambda v, u=150.: 240 + float(v) * u
def snap(row, hat, y0, y1, labs):
    b = ''.join(ln(XM(k * .2), y0 - 12, XM(k * .2), y1 + 12, 'muted' if k == 0 else 'line', 1.5) for k in range(-7, 8))
    for v, h in zip(row, hat): b += ln(XM(v), y0, XM(h), y1, 'warn', 1.8)
    for v, h in zip(row, hat): b += dot(XM(h), y1, 'warn', 4.5)
    for v, (dx, dy, a) in zip(row, labs):
        if dy < -20: b += ln(XM(v), y0 - 6, XM(v), y0 + dy + 4, 'accent', 1)
        b += dot(XM(v), y0, 'accent') + t(XM(v) + dx, y0 + dy, d2(v), 'accent', 16, a)
    return b
b = snap(W[0], Q4['hat'][0], 66, 116, [(0, -18, 'middle'), (0, -18, 'middle'), (6, -18, 'end'), (0, -18, 'middle')])
b += snap(W[1], Q4['hat'][1], 212, 262, [(-1, -40, 'start'), (1, -40, 'end'), (0, -18, 'middle'), (4, -18, 'start')])
for k in range(-7, 8): b += t(XM(k * .2), 294, str(k).replace('-', '−'), 'muted', 16, 'middle')
b += t(14, 20, '第一行', 'muted') + t(14, 158, '第二行', 'muted')
figs['fig5'] = fig(480, 302, '8 个权重各自挪到最近的一条格线上', b, '图 5　竖线是 15 条格线，下面是编号，相邻两条差 0.20。蓝点是原来的权重，橙点是还原出来的数，橙线越斜，误差越大。')

# 图 6：误差贡献
def bars(rows, tot, y0, u=440, zero=262):
    b = ''; n = len(rows)
    b += ln(zero, y0 - 4, zero, y0 + (n + 1) * 27 + 4, 'muted', 1.2)
    for i, (lab, v) in enumerate(rows + [('合计', tot)]):
        y = y0 + i * 27 + (4 if i == n else 0); w = abs(float(v)) * u; col = 'fg' if i == n else 'warn'
        b += t(14, y + 16, lab, col if i == n else 'muted', 16, b=i == n)
        if w: b += rect(zero if v > 0 else zero - w, y + 2, w, 18, col, .8 if i < n else .75, 3)
        b += t(zero + (w + 7) * (1 if v >= 0 else -1), y + 16, d2(v, 2, True), col, 16, 'start' if v >= 0 else 'end', i == n)
    return b
mk = lambda i: [(f'{d2(a)} → {d2(h)}', c) for a, h, c in zip(W[i], Q4['hat'][i], C4[i])]
b = t(14, 20, '第一行') + bars(mk(0), sum(C4[0]), 30) + t(14, 196, '第二行') + bars(mk(1), sum(C4[1]), 206)
figs['fig6'] = fig(480, 350, '每个权重的误差给输出带来多少偏差', b, '图 6　橙条是每个权重的误差乘上 <i>x</i> 之后，给输出带来的偏差。往左是负，往右是正，加起来就是「合计」那一条。')

# 图 7：4096 项误差相加
def histo(lo, hi, nb, x0, x1, yb, H, col='warn'):
    c = [0] * nb
    for v in SIM:
        k = int((v - lo) / (hi - lo) * nb)
        if 0 <= k < nb: c[k] += 1
    m = max(c); w = (x1 - x0) / nb
    return ''.join(rect(x0 + k * w, yb - H * v / m, max(w - 1, 1.2), H * v / m, col, .85, 0) for k, v in enumerate(c) if v)
b = t(14, 20, '横轴画到最坏情况：±2048 格', 'muted') + ln(20, 110, 460, 110, 'muted', 1.5) + histo(-2048, 2048, 128, 20, 460, 110, 72)
b += t(20, 130, '−2048', 'muted') + t(240, 130, '0', 'muted', 16, 'middle') + t(460, 130, '2048', 'muted', 16, 'end')
b += t(14, 172, '只放大中间：±75 格', 'muted') + ln(20, 272, 460, 272, 'muted', 1.5) + histo(-75, 75, 30, 20, 460, 272, 82)
b += t(20, 292, '−75', 'muted') + t(240, 292, '0', 'muted', 16, 'middle') + t(460, 292, '75', 'muted', 16, 'end')
figs['fig7'] = fig(480, 300, '4096 个随机误差相加的总和，绝大多数落在正负几十格以内', b, f'图 7　随机生成 4096 个误差加起来，重复 {TR} 次，橙条是总和落在各处的次数。总和一般在 18 格左右，最大的一次也只有 {SIMMAX:.0f} 格。')

# 图 8：离群值
U = 31.
b = t(14, 20, '1.40 时：scale = 0.20') + ''.join(ln(XM(k * .2, U), 34, XM(k * .2, U), 74, 'muted' if k == 0 else 'line', 1.2) for k in range(-7, 8))
def pts(M, H, y0, y1):
    b = ''.join(ln(XM(v, U), y0, XM(h, U), y1, 'warn', 1.6) for r, q in zip(M, H) for v, h in zip(r, q))
    return b + ''.join(dot(XM(h, U), y1, 'warn', 3.6) for q in H for h in q) + ''.join(dot(XM(v, U), y0, 'accent', 3.6) for r in M for v in r)
b += pts(W, Q4['hat'], 40, 68) + t(XM(1.4, U) + 10, 45, '1.40', 'accent')
b += t(14, 118, '换成 7.00：scale = 1.00')
for k in range(-7, 8): b += ln(XM(k, U), 132, XM(k, U), 202, 'muted' if k == 0 else 'line', 1.5) + t(XM(k, U), 222, str(k).replace('-', '−'), 'muted', 16, 'middle')
b += pts(W7, G7['tensor']['hat'], 146, 194) + t(XM(7, U), 126, '7.00', 'accent', 16, 'middle')
figs['fig8'] = fig(480, 232, '最大的数变成 7 以后，格线间距变成 1，其余的数几乎都落到 0', b, '图 8　上下两半用同一把横轴。上面 15 条线挤在 −1.40 到 1.40 之间；下面 15 条线铺到 ±7，原来的小数全挤在 0 旁边，6 个被吸到 0。')

# 图 9：三种粒度
def badcell(w, h): return abs(h - w) > abs(w) * F(3, 10)
b = t(240, 20, '还原出来的权重', 'muted', 16, 'middle') + t(462, 20, 'scale', 'muted', 16, 'end')
for k, (m, nm) in enumerate((('tensor', '按张量'), ('channel', '按通道'), ('group', '按组'))):
    y0 = 34 + k * 92; g = G7[m]
    b += t(14, y0 + 40, nm)
    for i in range(2):
        for j in range(4):
            bad = badcell(W7[i][j], g['hat'][i][j])
            b += rect(96 + j * 64 + 5, y0 + i * 36 + 5, 54, 26, 'warn' if bad else 'accent', .3 if bad else .13, 3) + t(96 + j * 64 + 32, y0 + i * 36 + 23.5, d2(g['hat'][i][j]), 'warn' if bad else 'fg', 16, 'middle')
    boxes = [(0, 0, 4, 2)] if m == 'tensor' else [(0, 0, 4, 1), (0, 1, 4, 1)] if m == 'channel' else [(0, 0, 2, 1), (2, 0, 2, 1), (0, 1, 2, 1), (2, 1, 2, 1)]
    for (c, r, w, h) in boxes: b += rect(96 + c * 64 + 1.5, y0 + r * 36 + 1.5, w * 64 - 3, h * 36 - 3, None, 1, 6, 'muted', 1.5)
    ss = [d2(s) for s in g['scales']]
    if m == 'tensor': b += t(462, y0 + 41, ss[0], 'muted', 16, 'end')
    else:
        rr = ss if m == 'channel' else [f'{ss[0]}，{ss[1]}', f'{ss[2]}，{ss[3]}']
        for i in range(2): b += t(462, y0 + i * 36 + 23.5, rr[i], 'muted', 16, 'end')
nbad = {m: sum(badcell(W7[i][j], G7[m]['hat'][i][j]) for i in range(2) for j in range(4)) for m in G7}
figs['fig9'] = fig(480, 306, '按张量、按通道、按组三种分法下还原出来的权重', b, f'图 9　一个方框里的数共用一个 scale。橙色的格子偏离原值三成以上：按张量 {nbad["tensor"]} 个，按通道 {nbad["channel"]} 个，按组只剩 {nbad["group"]} 个。')

# 图 10：AWQ
XA = lambda v: 60 + (float(v) + 1) * 360
def seg10(y, v, h, xv, title, res):
    b = t(14, y, title)
    for k in range(-5, 1): b += ln(XA(k * .2), y + 14, XA(k * .2), y + 62, 'line', 1.5) + t(XA(k * .2), y + 82, d2(k * .2, 1), 'muted', 16, 'middle')
    b += ln(XA(v), y + 24, XA(h), y + 52, 'warn', 2) + dot(XA(h), y + 52, 'warn') + dot(XA(v), y + 24, 'accent')
    return b + t(14, y + 110, res, 'warn', 16, raw=True)
e0, e1 = Q4['hat'][0][1] - W[0][1], AQ['hat'][1] - AW[1]
b = seg10(20, W[0][1], Q4['hat'][0][1], XB[1], '直接压：−0.32 → −0.40', f'误差 {d2(e0)} × 20 = {d2(e0 * 20)}')
b += seg10(168, AW[1], AQ['hat'][1], AX[1], '先放大 2 倍：−0.64 → −0.60', f'误差 {d2(e1, 2, True)} × 10 = {d2(e1 * 10, 2, True)}')
figs['fig10'] = fig(480, 290, '第 2 列的权重放大 2 倍再压，误差乘上的 x 小了一半', b, '图 10　格线没变，还是 0.20 一格。下面的权重放大了 2 倍，它要乘的 <i>x</i>₂ 从 20 变成了 10。')

# 图 11：误差往后传
px = lambda k: 96 + k * 96; py = lambda v: 40 - float(v) * 620
b = ln(60, py(0), 440, py(0), 'ok', 1.8) + t(452, py(0) - 10, '不偏', 'ok', 16, 'end')
for col, arr in (('warn', NAIVE), ('accent', [g['acc'] for g in GP])):
    p = [(60, py(0))] + [(px(k), py(v)) for k, v in enumerate(arr)]
    b += f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in p)}" style="fill:none;stroke:var(--{col});stroke-width:2.5"/>'
    b += ''.join(dot(x, y, col) for x, y in p[1:])
for k, v in enumerate(NAIVE):
    b += t(px(k) + (-10 if k == 0 else 0), py(v) + (6 if k == 0 else 24), d2(v), 'warn', 16, 'end' if k == 0 else 'middle')
for k, g in enumerate(GP):
    if k: b += t(px(k) + (0, 16, 0, 0)[k], py(g['acc']) + 24, d2(g['acc']) if g['acc'] else '0', 'accent', 16, 'middle')   # 第 2 个往右让开蓝线
for k in range(4): b += t(px(k), 262, f'第 {k + 1} 个', 'muted', 16, 'middle')
b += t(px(1) + 48, py(NAIVE[1]) - 9, '各压各的', 'warn', 16, 'middle') + t(px(1) + 48, py(GP[1]['acc']) - 9, '后面补前面', 'accent', 16, 'middle')
figs['fig11'] = fig(480, 272, '逐个压 4 个权重时，输出累计偏了多少', b, '图 11　横轴是压完第几个权重，纵轴是输出累计偏了多少。橙线各压各的，最后偏 −0.20；蓝线每次都让下一个权重补上，最后回到 0。')

# 图 12：读一遍参数的时间
TM = [(n, gb(P8, bt), gb(P8, bt) / 1008 * 1000) for n, bt in BITS]
b = t(76, 20, '读一遍参数', 'muted') + t(466, 20, '每秒最多', 'muted', 16, 'end')
for k, (n, g, ms) in enumerate(TM):
    y = 34 + k * 40; w = ms * 17
    b += t(14, y + 21, n) + rect(76, y + 3, w, 26, 'accent', .8 if k else .55, 3)
    inside = w > 200
    b += t(76 + w + (-8 if inside else 8), y + 21, f'{ms:.1f} ms', 'fg', 16, 'end' if inside else 'start') + t(466, y + 21, f'{1000 / ms:.0f} 个', 'ok', 16, 'end')
b += t(14, 175, '计算') + rect(76, 157, max(CALC * 17, 3), 26, 'muted', 1, 1) + t(88, 175, f'约 {CALC:.1f} ms，三种情况都差不多', 'muted')
figs['fig12'] = fig(480, 194, '8B 模型在 RTX 4090 上读一遍参数的时间和每秒 token 上限', b, '图 12　Llama-3-8B 在 RTX 4090 上写一个 token。蓝条是搬参数的时间，灰条是计算的时间（都是推算）。')

# 图 13：困惑度（Huang 等 2024 表 1，LLaMA3-8B，WikiText2；4 位、3 位每 128 个一组，8 位不分组）
PPL = {8: (6.2, 6.1, 6.1), 4: (8.5, 6.5, 6.6), 3: (27.9, 8.2, 8.2)}; BASE = 6.1
yb, u13 = 214, 17.5
b = ''
for k, (bt, v) in enumerate(PPL.items()):
    x0 = 44 + k * 146
    for j, (p, col, op) in enumerate(zip(v, ('warn', 'accent', 'ok'), (.85, .85, .85))):
        h = min(p, 10.6) * u13; x = x0 + j * 41
        b += rect(x, yb - h, 35, h, col, op, 3)
        if p > 10.6: b += f'<path d="M{x - 3:.1f} {yb - 158:.1f} l10.5 -8 l10 8 l10 -8 l10.5 8 l0 7 l-10.5 -8 l-10 8 l-10 -8 l-10.5 8 z" style="fill:var(--bg)"/>'
        b += t(x + 17.5, yb - h - 6, f'{p:.1f}', 'fg', 16, 'middle')
    b += t(x0 + 58, yb + 22, f'{bt} 位', 'muted', 16, 'middle')
b += ln(30, yb - BASE * u13, 462, yb - BASE * u13, 'fg', 1.5, '5 4') + ln(30, yb, 462, yb, 'muted', 1.5)
for x, col, nm in ((44, 'warn', '直接舍入'), (150, 'accent', 'GPTQ'), (232, 'ok', 'AWQ')): b += rect(x, 254, 14, 14, col, .85, 3) + t(x + 20, 266, nm, 'muted')
b += ln(306, 261, 330, 261, 'fg', 1.5, '5 4') + t(336, 266, '16 位：6.1', 'muted')
figs['fig13'] = fig(480, 276, 'Llama-3-8B 压到 8 位、4 位、3 位之后的困惑度', b, '图 13　Llama-3-8B 压到不同位数后的困惑度，越低越好。虚线是不压时的 6.1。3 位的橙柱太高，截断了。')

# ———— 文中数字 ————
N = {}
N['toy_rows'] = '\n'.join(f'| ${tx(v)}$ | ${tx(p, 2)}$ | ${n}$ | ${tx(h)}$ | ${tx(h - v)}$ |' for r, k, q in zip(W, Q4['n'], Q4['hat']) for v, n, h in zip(r, k, q) for p in [v / S1])
N['s8'] = f'{float(Q8["scales"][0]):.6f}'
y8 = mul(Q8['hat'], X); N['y8a'], N['y8b'] = tx(y8[0], 3), tx(y8[1], 3)
N['e8a'], N['e8b'] = tx(y8[0] - Y[0], 3), tx(y8[1] - Y[1], 3)
N['n8'] = str(Q8['n'][0][1]); N['h8'] = tx(Q8['hat'][0][1], 4); N['p8'] = tx(W[0][1] / Q8['scales'][0], 2)
for k in ('channel', 'group', 'tensor'):
    a, c = mul(G[k]['hat'], X), mul(G7[k]['hat'], X)
    N[f'g_{k}'] = f'${tx(c[0])}$ | ${tx(c[0] - Y7[0])}$ | ${tx(c[1])}$ | ${tx(c[1] - Y7[1])}$'
    N[f'o_{k}'] = f'${tx(a[0])}$ | ${tx(a[0] - Y[0])}$ | ${tx(a[1])}$ | ${tx(a[1] - Y[1])}$'
N['yrtnb'], N['yawq'] = tx(Y_RTN_B), tx(Y_AWQ); N['ertnb'], N['eawq'] = tx(Y_RTN_B - YB[0]), tx(Y_AWQ - YB[0])
for n, bt in BITS:
    for tag, P in (('8', P8), ('70', P70)):
        N[f'gb{tag}_{n}'] = f'{gb(P, bt):.2f}' if gb(P, bt) < 100 else f'{gb(P, bt):.0f}'
    N[f'ms8_{n}'] = f'{gb(P8, bt) / 1008 * 1000:.1f}'; N[f'v8_{n}'] = f'{1008 / gb(P8, bt):.0f}'
    N[f'v70_{n}'] = f'{3350 / gb(P70, bt):.0f}'; N[f'm70_{n}'] = f'{546 / gb(P70, bt):.1f}'
N['calc'] = f'{CALC:.1f}'; N['simsd'] = f'{SIMSD:.1f}'; N['simmax'] = f'{SIMMAX:.0f}'; N['trials'] = str(TR)
N['nb_t'], N['nb_c'], N['nb_g'] = (str(nbad[k]) for k in ('tensor', 'channel', 'group'))
N['fp32'], N['fp16'] = f'{A32[1]:.9f}', f'{A16[1]:.7f}'

# ———— 实验页共用的数 ————
fl = lambda M: [[float(v) for v in r] for r in M]
toy = dict(W=fl(W), x=[float(v) for v in X], big=float(BIG), xbig=float(XB[1]), y=[float(v) for v in Y])
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/weight-quantization/index.html'
lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab:
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
else: print('实验页里没有 /*TOY*/ 标记，未写入')

# ———— 填充文章 ————
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items():
    assert '\n\n' not in v; src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/weight-quantization.md').write_text(src, encoding='utf-8')
if __name__ == '__main__':
    print('y', [float(v) for v in Y], 'INT4', [float(v) for v in mul(Q4['hat'], X)], 'INT8', [round(float(v), 4) for v in y8])
    for k, v in N.items(): print(k, '=', v.replace('\n', ' ⏎ '))
