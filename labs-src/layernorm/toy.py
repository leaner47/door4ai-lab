"""LayerNorm 一讲的贯穿算例：文章分镜图、文中数字与实验 00/03/04/06/07 共用这组数。
运行：python3 labs-src/layernorm/toy.py（只用标准库；会调用 node 跑 lab_numbers.mjs）
  → 把算例写进 public/labs/layernorm/index.html 里 /*TOY*/…/*END*/ 与 <!--FIGNORM-->…<!--/FIGNORM--> 之间
  → 用实验页自己的计算核心算出实验读数（lab_numbers.mjs）
  → 生成 src/content/blog/layernorm.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
"""
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LAB = ROOT / 'public/labs/layernorm/index.html'

# ———— 贯穿算例 ————
X = (5, -1, 7, 5)                                    # 均值 4、标准差 3、均方根 5、长度 10
D = len(X)
def F(h): return (-h[1], h[0], -h[3], h[2])          # 手算用的分支：两两对调，换到前面的数加负号
add = lambda a, b: tuple(p + q for p, q in zip(a, b))
mul = lambda k, a: tuple(k * p for p in a)
dot = lambda a, b: sum(p * q for p, q in zip(a, b))
length = lambda a: math.sqrt(dot(a, a))
mean = lambda a: sum(a) / len(a)
std = lambda a: math.sqrt(sum((v - mean(a)) ** 2 for v in a) / len(a))
rms = lambda a: math.sqrt(sum(v * v for v in a) / len(a))
ln = lambda a: tuple((v - mean(a)) / std(a) for v in a)
rn = lambda a: mul(1 / rms(a), a)
# 第二步：不做 Norm，一层一层加
H = [X]
for _ in range(4): H.append(add(H[-1], F(H[-1])))
assert all(abs(dot(h, F(h))) < 1e-9 and abs(length(h) - length(F(h))) < 1e-9 for h in H)
assert H[4] == mul(-4, X) and mean(X) == 4 and std(X) == 3 and rms(X) == 5 and length(X) == 10
# 第三步：一个神经元走一步
W0 = (0, 0, 0, 0.2); TARGET = 3; ETA = 0.005
Y0 = dot(W0, X); E0 = Y0 - TARGET; G0 = mul(E0, X)
W1 = add(W0, mul(-ETA, G0)); Y1 = dot(W1, X); E1 = Y1 - TARGET
MULT = [1 - ETA * dot(h, h) for h in H]; SHORT = mul(0.1, X); MSHORT = 1 - ETA * dot(SHORT, SHORT)
assert abs(E1 / E0 - MULT[0]) < 1e-12
STEPS_SHORT = math.ceil(math.log(0.5) / math.log(MSHORT))
ETA4 = 0.5 / dot(H[4], H[4]); ETAN = 0.125
# 第四到八步
MU, SD = mean(X), std(X); XC = tuple(v - MU for v in X); XH = ln(X)
GAMMA, BETA = (3, 1, 0.5, 1), (0, 0, 0, 1); YG = tuple(g * v + b for g, v, b in zip(GAMMA, XH, BETA))
X10, XP5 = mul(10, X), tuple(v + 5 for v in X)
assert all(abs(a - b) < 1e-9 for k in (X10, XP5) for a, b in zip(ln(k), XH))
# 第九步：一批三个 token
TB, TC, TC2 = (1, 3, 3, 1), (0, 4, 2, 6), (9, 4, 2, 6)
cols = lambda rows: [tuple(r[j] for r in rows) for j in range(D)]
BC, BC2 = cols((X, TB, TC)), cols((X, TB, TC2))
BNA = tuple((X[j] - mean(BC[j])) / std(BC[j]) for j in range(D)); BNA2 = tuple((X[j] - mean(BC2[j])) / std(BC2[j]) for j in range(D))
# 第十步
XR = rn(X); XR5 = rn(XP5)
# 第十一步：Pre / Post / 不做，从 XR 出发
def run(mode, n):
    h = XR; out = [h]
    for _ in range(n):
        if mode == 'none': h = add(h, F(h))
        elif mode == 'pre': h = add(h, F(rn(h)))
        else: h = rn(add(h, F(h)))
        out.append(h)
    return out
N0, PRE, POST = run('none', 32), run('pre', 32), run('post', 32)
for l in range(33):
    assert abs(length(N0[l]) / (2 * 2 ** (l / 2)) - 1) < 1e-9 and abs(length(PRE[l]) - 2 * math.sqrt(1 + l)) < 1e-9 and abs(length(POST[l]) - 2) < 1e-9
S1 = add(XR, F(XR)); S2 = add(POST[1], F(POST[1]))   # Post-Norm 里归一化之前的和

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
    """s 可以是字符串，也可以是 [(片段, 'i'|'sub'|'')…]，i 斜体，sub 下标"""
    parts = [(s, '')] if isinstance(s, str) else s
    body, back = '', 0
    for t, k in parts:
        at = ' font-style="italic"' if k == 'i' else ''
        if k == 'sub': at = f' font-size="{size*0.7:.0f}" dy="4"'
        elif back: at += ' dy="-4"'
        back = 4 if k == 'sub' else 0
        body += f'<tspan{at}>{esc(t)}</tspan>' if at else esc(t)
    w = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{w} {C(col)}>{body}</text>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=3, op=None):
    o = ' opacity="%s"' % op if op else ''
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{max(h,1):.1f}" rx="{rx}" {C(col)}{o}/>'
def box(x, y, w, h, col, sw=1.6, rx=6): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw)}/>'
def arrow(x1, y1, x2, y2, col, w=2.5, dash=None):
    ang = math.atan2(y2 - y1, x2 - x1); L = 11; a = 0.42
    bx, by = x2 - L * 0.8 * math.cos(ang), y2 - L * 0.8 * math.sin(ang)
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
def bars(x0, y0, w, h, vals, col, lo, hi, size=16, bw=0.56, labels=None, above=None):
    """一组柱子：区域左上 (x0, y0)、宽 w 高 h，纵轴 lo..hi；above 给定时正数的标注至少放到这个高度之上；返回 (svg, 纵坐标函数)"""
    Y = lambda v: y0 + (hi - v) / (hi - lo) * h
    s = line(x0, Y(0), x0 + w, Y(0), 'line', 1.5); step = w / len(vals)
    for i, v in enumerate(vals):
        x = x0 + (i + (1 - bw) / 2) * step
        s += rect(x, min(Y(0), Y(v)), step * bw, abs(Y(v) - Y(0)), col)
        s += text(x + step * bw / 2, Y(max(v, above or 0)) - 6 if v >= 0 else Y(v) + size, labels[i] if labels else num(v), col, size, 'middle')
    return s, Y
def sub(sym, n): return [(sym, 'i'), (str(n), 'sub')]

figs = {}
# 图 1：第 1 层，h + F(h)
b = ''
for k, (title, vals, col) in enumerate((([('h', 'i')], H[0], 'warn'), ([('F', 'i'), ('(', ''), ('h', 'i'), (')', '')], F(H[0]), 'muted'), ([('h', 'i'), (' + ', ''), ('F', 'i'), ('(', ''), ('h', 'i'), (')', '')], H[1], 'warn'))):
    x0 = 8 + k * 160
    s, _ = bars(x0, 44, 144, 170, vals, col, -6.5, 13)
    b += text(x0 + 72, 20, title, 'fg', 17, 'middle') + s + text(x0 + 72, 246, f'长度 {num(length(vals))}', col, 16, 'middle', 600)
b += text(160, 130, '+', 'fg', 22, 'middle') + text(320, 130, '=', 'fg', 22, 'middle')
figs['fig1'] = fig(480, 258, '主干向量、分支输出和两者之和的四个数', b, '图 1　第 1 层做的事：主干上的向量（橙）加上分支的输出（灰）。两边长度都是 10，加起来是 14.14。')

# 图 2：不做 Norm 时的螺线。坐标是在 x 方向与 F(x) 方向上的投影（这张图是精确的，不是示意）
e1, e2 = mul(1 / 10, X), mul(1 / 10, F(X)); P = lambda h: (dot(h, e1), dot(h, e2))
assert all(abs(P(h)[0] ** 2 + P(h)[1] ** 2 - dot(h, h)) < 1e-9 for h in H)
ox, oy, u = 326, 188, 7.4
XY = lambda h: (ox + P(h)[0] * u, oy - P(h)[1] * u)
b = line(ox - 43 * u, oy, ox + 14 * u, oy, 'line', 1.5) + line(ox, oy + 8, ox, oy - 23 * u, 'line', 1.5)
for l in range(4): p, q = XY(H[l]), XY(H[l + 1]); b += line(*p, *q, 'muted', 2, '5 4')
off = {0: (0, 24, 'middle'), 1: (8, -2, 'start'), 2: (10, -4, 'start'), 3: (-6, -10, 'middle'), 4: (-6, 24, 'start')}
for l, h in enumerate(H):
    p = XY(h); b += arrow(ox, oy, *p, 'warn', 3)
    dx, dy, an = off[l]; b += text(p[0] + dx, p[1] + dy, sub('h', l) + [(f'　{num(length(h), 1)}', '')], 'warn', 16, an)
figs['fig2'] = fig(480, 230, '不做 Norm 时主干向量一层比一层长，画出来是一条越转越大的螺线', b,
                   '图 2　箭头是每一层之后主干上的向量，旁边的数是长度；灰色虚线是这一层加上去的 <i>F</i>(<i>h</i>)，每次都和 <i>h</i> 垂直、和 <i>h</i> 一样长。')

# 图 3 / 图 8：每一层走一步，误差乘的倍数
def multfig(rows, col, label, cap):
    pl, xr, rh, y0 = 158, 446, 34, 34; lo, hi = -8, 1.6
    X_ = lambda v: pl + (v - lo) / (hi - lo) * (xr - pl); n = len(rows)
    b = rect(X_(-1), y0 - 6, X_(1) - X_(-1), n * rh + 8, 'line', 4, 0.75) + line(X_(0), y0 - 6, X_(0), y0 + n * rh + 2, 'muted', 1.2)
    b += text(X_(0), 18, '误差变小', 'muted', 15, 'middle') + text(X_(-4.5), 18, '误差变大', 'muted', 15, 'middle')
    for i, (name, m) in enumerate(rows):
        y = y0 + i * rh; a, c = X_(min(0, m)), X_(max(0, m))
        b += text(pl - 8, y + 22, name, 'fg', 15, 'end') + rect(a, y + 6, max(c - a, 3), rh - 12, col)
        b += text(a - 6 if m <= 0 else c + 5, y + 22, num(m, 3), col, 15, 'end' if m <= 0 else 'start', 600)
    for v in (-7, -5, -3, -1, 1): b += text(X_(v), y0 + n * rh + 20, num(v), 'muted', 14, 'middle')
    return fig(480, y0 + n * rh + 28, label, b, cap)
names = [f'第 {l} 层' for l in range(5)] + ['短 10 倍的 token']
figs['fig3'] = multfig(list(zip(names, MULT + [MSHORT])), 'warn', '同一个学习率下，不同层走一步之后误差乘的倍数',
                       f'图 3　学习率都是 {ETA}，走一步之后误差乘的倍数。灰色区域是 −1 到 1，只有落在里面误差才会变小。')
MN = [1 - ETAN * dot(rn(h), rn(h)) for h in H] + [1 - ETAN * dot(rn(SHORT), rn(SHORT))]
MN2 = [1 - ETAN * dot(ln(h), ln(h)) for h in H] + [1 - ETAN * dot(ln(SHORT), ln(SHORT))]
assert all(abs(m - 0.5) < 1e-9 for m in MN + MN2)
figs['fig8'] = multfig(list(zip(names, MN2)), 'accent', '先过归一化之后，每一层走一步误差乘的倍数都相同',
                       f'图 8　还是图 3 那几行，先过归一化，学习率取 {ETAN}：每一行都是 0.5。')

# 图 4–6：减均值、除标准差，三张图同一把纵轴
def frame(vals, col, extra, label, cap, above=None):
    s, Y = bars(66, 22, 300, 176, vals, col, -6.4, 8.4, 17, 0.5, [num(v, 3) for v in vals], above)
    ax = ''.join(line(60, Y(t), 66, Y(t), 'muted', 1.2) + text(54, Y(t) + 5, num(t), 'muted', 14, 'end') for t in (-5, 0, 5))
    return fig(480, 210, label, ax + s + extra(Y), cap)
dash = lambda Y, v, lab, col='fg': line(66, Y(v), 372, Y(v), col, 1.8, '6 4') + text(378, Y(v) + 5, lab, col, 16)
figs['fig4'] = frame(X, 'warn', lambda Y: dash(Y, MU, [('μ', 'i'), (' = 4', '')]), '四个数和它们的均值', '图 4　四根柱子是 <i>x</i> 的四个数，虚线是均值 <i>μ</i>。')
figs['fig5'] = frame(XC, 'warn', lambda Y: dash(Y, SD, [('σ', 'i'), (' = 3', '')]) + dash(Y, -SD, [('−', ''), ('σ', 'i'), (' = −3', '')]), '减去均值之后的四个数和正负一个标准差',
                     '图 5　每根柱子都往下挪了 4，中心到了 0。两条虚线是 ±<i>σ</i>：这四个数一般离 0 有 3 那么远。')
figs['fig6'] = frame(XH, 'accent', lambda Y: dash(Y, 1, '1') + dash(Y, -1, '−1'), '除以标准差之后的四个数', '图 6　每根柱子都缩短到三分之一，两条虚线跟着落到 ±1。变成蓝色，表示已经归一化。', 1)

# 图 7：三个输入，同一个输出
b = ''
for k, (title, v) in enumerate((([('x', 'i')], X), ([('10 ', ''), ('x', 'i')], X10), ([('x', 'i'), (' + 5', '')], XP5))):
    x0 = 10 + k * 158; m = max(v); lo = min(min(v), 0) - 0.16 * m
    s, _ = bars(x0, 44, 144, 92, v, 'warn', lo, m, 15)
    t, _ = bars(x0, 214, 144, 84, ln(v), 'accent', -1.95, 1.05, 14)
    b += text(x0 + 72, 20, title, 'fg', 17, 'middle') + s
    b += text(x0 + 72, 166, [('μ', 'i'), (f' = {num(mean(v))}，', ''), ('σ', 'i'), (f' = {num(std(v))}', '')], 'fg', 15, 'middle')
    b += arrow(x0 + 72, 174, x0 + 72, 196, 'muted', 2) + t
figs['fig7'] = fig(480, 314, '原来的向量、放大 10 倍、整体加 5，归一化之后完全相同', b, '图 7　上排是三个不同的输入（纵轴各自缩放），下排是归一化的结果，三个一模一样。')

# 图 9：γ 和 β
s1, _ = bars(14, 40, 196, 150, XH, 'accent', -2.3, 2.1, 16, 0.5); s2, _ = bars(272, 40, 196, 150, YG, 'accent', -2.3, 2.1, 16, 0.5)
b = text(112, 20, [('x̂', 'i')], 'fg', 17, 'middle') + text(370, 20, [('y', 'i')], 'fg', 17, 'middle') + s1 + s2 + arrow(222, 112, 260, 112, 'muted', 2.2)
for i in range(4): b += text(272 + (i + 0.5) * 49, 214, f'×{num(GAMMA[i])}', 'fg', 16, 'middle') + (text(272 + (i + 0.5) * 49, 234, f'+{num(BETA[i])}', 'fg', 16, 'middle') if BETA[i] else '')
figs['fig9'] = fig(480, 244, '归一化之后每一维各自乘 γ 加 β', b, '图 9　右边每根柱子下面写着这一维的 <i>γ</i> 和 <i>β</i>（<i>β</i> 是 0 的没写）。第 1 个数放大 3 倍，第 3 个缩小一半，第 4 个抬高 1，第 2 个不动。')

# 图 10：LayerNorm 按行、BatchNorm 按列
def grid(x0, byrow):
    cw, ch, y0 = 44, 38, 40; s = text(x0 + 2 * cw, 22, 'LayerNorm：按行' if byrow else 'BatchNorm：按列', 'fg', 16, 'middle', 600)
    for i, (nm, r) in enumerate((('A', X), ('B', TB), ('C', TC))):
        y = y0 + i * ch; s += text(x0 - 12, y + 25, nm, 'fg' if i == 0 else 'muted', 16, 'middle', 600)
        for j, v in enumerate(r): s += box(x0 + j * cw + 2, y + 2, cw - 4, ch - 4, 'line', 1.3, 4) + text(x0 + (j + 0.5) * cw, y + 25, num(v), 'accent' if i == 0 and j == 0 else 'fg', 16, 'middle')
    s += box(x0 - 1, y0 - 1, 4 * cw + 2, ch + 2, 'accent', 2.6, 7) if byrow else box(x0 - 1, y0 - 1, cw + 2, 3 * ch + 2, 'accent', 2.6, 7)
    t = (MU, SD) if byrow else (mean(BC[0]), std(BC[0])); val = XH[0] if byrow else BNA[0]
    s += text(x0 + 2 * cw, y0 + 3 * ch + 26, [('μ', 'i'), (f' = {num(t[0])}，', ''), ('σ', 'i'), (f' = {num(t[1])}', '')], 'fg', 16, 'middle')
    return s + text(x0 + 2 * cw, y0 + 3 * ch + 50, f'5 → {num(val, 3)}', 'accent', 16, 'middle', 600)
figs['fig10'] = fig(480, 212, 'LayerNorm 按行、BatchNorm 按列计算均值和标准差', grid(34, True) + grid(282, False), '图 10　同一张表，两种算法。蓝框是算 A 的第 1 个数时放在一起求 <i>μ</i>、<i>σ</i> 的那几个数：左边全是 A 自己的，右边有 B 和 C 的。')

# 图 11：LayerNorm 与 RMSNorm
b = ''
for k, (title, v, col, lo, hi) in enumerate((([('x', 'i')], X, 'warn', -6.5, 8), ('LayerNorm', XH, 'accent', -2.05, 1.6), ('RMSNorm', XR, 'accent', -2.05, 1.6))):
    x0 = 8 + k * 160; s, _ = bars(x0, 44, 144, 130, v, col, lo, hi, 15)
    b += text(x0 + 72, 20, title, 'fg', 16, 'middle') + s + text(x0 + 72, 204, f'长度 {num(length(v))}', col, 15, 'middle')
figs['fig11'] = fig(480, 214, '同一个向量经过 LayerNorm 和 RMSNorm', b, '图 11　同一个 <i>x</i>，两种归一化。RMSNorm 没有减均值，所以柱子还是大多朝上；两种结果的长度都是 2。')

# 图 12 / 图 14：两种接法，各画两层；图 14 比图 12 多了从上往下的梯度和它乘的倍数
def block(cx, y, name, col, w=66): return f'<rect x="{cx-w/2:.1f}" y="{y:.1f}" width="{w}" height="28" rx="6" style="fill:var(--paper);stroke:var(--{col});stroke-width:2"/>' + text(cx, y + 19.5, name, col, 15, 'middle', 600)
def plus(cx, cy): return f'<circle cx="{cx}" cy="{cy}" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/>' + line(cx - 5, cy, cx + 5, cy, 'fg', 2) + line(cx, cy - 5, cx, cy + 5, 'fg', 2)
def stack(tx, kind, grad):
    post = kind == 'post'; col = 'ok' if post else 'accent'; bx = tx + 84; top, unit = 58, 142; bottom = top + 2 * unit; s = ''
    s += text(tx + 34, 20, 'Post-Norm' if post else 'Pre-Norm', col, 17, 'middle', 600) + arrow(tx, bottom + 14, tx, top - 22, col, 4)
    if grad: s += arrow(tx - 44, top - 22, tx - 44, bottom + 14, 'fg', 2.2)
    for l in range(2):
        yb = bottom - l * unit; ys = yb - 8; yp = yb - (84 if post else 108)       # 分支从 ys 分出去，在 yp 加回来
        s += line(tx, ys, bx, ys, 'muted') + (block(bx, yb - 60, [('F', 'i')], 'muted', 44) if post else block(bx, yb - 48, 'Norm', col, 58) + block(bx, yb - 92, [('F', 'i')], 'muted', 44))
        s += line(bx, ys, bx, yb - (32 if post else 20), 'muted') + ('' if post else line(bx, yb - 48, bx, yb - 64, 'muted'))
        s += line(bx, yb - (60 if post else 92), bx, yp, 'muted') + arrow(bx, yp, tx + 12, yp, 'muted', 1.8) + plus(tx, yp)
        if post: s += block(tx, yb - 132, 'Norm', col, 58)
        if grad:
            s += text(tx - 52, yp + 5, '×1', 'fg', 15, 'end')
            if post: s += text(tx - 52, yb - 112, '×0.707', 'fg', 15, 'end', 600)
    if grad: s += text(tx + 24, bottom + 40, '0.707 × 0.707 = 0.5' if post else '1 × 1 = 1', 'fg', 16, 'middle', 600)
    return s
figs['fig12'] = fig(480, 368, 'Post-Norm 的归一化在主干上，Pre-Norm 的归一化在分支里', stack(100, 'post', False) + stack(320, 'pre', False),
                    '图 12　两种接法各画两层，数据从下往上走。粗线是主干，细线是分支。看 Norm 压在粗线上，还是在细线上。')
svgnorm = stack(120, 'post', True) + stack(346, 'pre', True)
CAP14 = '粗线是主干，数据从下往上走；左边向下的箭头是沿主干往回走的梯度，旁边是它经过每一处要乘的倍数，最下面是乘起来的结果。'
figs['fig14'] = fig(480, 390, '梯度沿主干往回走，Post-Norm 每层乘 0.707，Pre-Norm 每层乘 1', svgnorm, '图 14　在图 12 上加上梯度。向下的箭头是沿主干往回走的梯度，旁边是它经过每一处要乘的倍数，最下面是两层乘起来的结果。')

# 图 13：同一个平面里的三种走法（精确坐标）
f1, f2_ = mul(1 / 2, XR), mul(1 / 2, F(XR)); Q = lambda h: (dot(h, f1), dot(h, f2_))
assert all(abs(Q(h)[0] ** 2 + Q(h)[1] ** 2 - dot(h, h)) < 1e-9 for h in PRE[:5] + POST[:5])
def spiral(ox, oy, u, seq, col, labs):
    s = line(ox - labs['l'], oy, ox + labs['r'], oy, 'line', 1.5) + line(ox, oy + 6, ox, oy - labs['t'], 'line', 1.5)
    for l in range(5):
        p = (ox + Q(seq[l])[0] * u, oy - Q(seq[l])[1] * u); s += arrow(ox, oy, *p, col, 2.6)
        dx, dy, an = labs[l]; s += text(p[0] + dx, p[1] + dy, sub('h', l), col, 16, an)
    return s
u13 = 38; oy = 200
b = f'<path d="M{100+2*u13} {oy} A{2*u13} {2*u13} 0 0 0 {100-2*u13} {oy}" {S_("line", 1.6, "4 4")}/>'
b += spiral(100, oy, u13, POST, 'ok', {'l': 92, 'r': 92, 't': 96, 0: (2, 22, 'middle'), 1: (6, -4, 'start'), 2: (8, -6, 'start'), 3: (-6, -6, 'end'), 4: (0, 22, 'middle')})
b += spiral(368, oy, u13, PRE, 'accent', {'l': 150, 'r': 100, 't': 128, 0: (2, 22, 'middle'), 1: (7, 0, 'start'), 2: (6, -7, 'start'), 3: (-4, -9, 'middle'), 4: (-4, -8, 'end')})
for l in range(4):
    p, q = [(368 + Q(PRE[k])[0] * u13, oy - Q(PRE[k])[1] * u13) for k in (l, l + 1)]; b += line(*p, *q, 'muted', 1.6, '4 4')
b += text(100, 20, 'Post-Norm：长度一直是 2', 'ok', 16, 'middle', 600) + text(356, 20, 'Pre-Norm：2 → 4.47', 'accent', 16, 'middle', 600)
figs['fig13'] = fig(480, 230, 'Post-Norm 的向量在圆上转，Pre-Norm 的向量慢慢变长', b, '图 13　前 4 层里主干上的向量，画法和图 2 一样，两边用同一把尺子。左边每一层都被拉回圆上；右边每一层加上一段长度为 2 的灰色虚线，慢慢变长。')

# ———— 写进实验页，再用实验页自己的核心算读数 ————
toy = {'x': X, 'B': TB, 'C': TC, 'eta': ETA}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
lab = LAB.read_text(encoding='utf-8')
def put(s, a, z, v):
    assert a in s and z in s, a
    return s[:s.index(a) + len(a)] + v + s[s.index(z):]
lab = put(lab, '/*TOY*/', '/*END*/', json.dumps(toy))
lab = put(lab, '<!--FIGNORM-->', '<!--/FIGNORM-->', '\n' + fig(480, 390, 'Post-Norm 的归一化在主干上，Pre-Norm 的归一化在分支里', svgnorm, CAP14) + '\n')
LAB.write_text(lab, encoding='utf-8')
R = json.loads(subprocess.run(['node', str(HERE / 'lab_numbers.mjs')], capture_output=True, text=True, check=True).stdout)
grid5 = R['e5']['grid']; GOOD = 0.1
cnt = {m: (sum(1 for r in grid5[m] if r['loss'] is not None and r['loss'] < GOOD), sum(1 for r in grid5[m] if r['loss'] is None), sum(1 for r in grid5[m] if r['loss'] is not None and r['loss'] >= GOOD)) for m in grid5}
def verdict(m):
    ok, div, slow = cnt[m]
    return f'{ok} 种能用' + (f'、{div} 种发散' if div else '') + (f'、{slow} 种没训好' if slow else '')
# 注释里的例外（最后一种配置：16 层、增益 2）要和实际结果一致
U = R['e5']['usable']; assert U['none'][-1] == 0 and U['post'][-1] == 0 and U['pre'][-1] == 2 and min(U['post'][:7]) >= 2 and sum(U['post'][:7]) >= sum(U['pre'][:7]) and U['none'].count(0) == 4, U
note5 = (f'把两种层数、四种增益的 8 种组合都试一遍，只看学习率 0.003 这一列：不做 Norm 时 {verdict("none")}；Pre-Norm {verdict("pre")}；Post-Norm {verdict("post")}。'
         '有 Norm 时，可用的那几档大体停在同一个位置，不用每换一种网络就重新摸索。例外是 16 层、增益 2：Pre-Norm 只剩两档，Post-Norm 一档都没有；其余 7 种组合里看不出 Post-Norm 吃亏。')
lab = LAB.read_text(encoding='utf-8'); LAB.write_text(put(lab, '/*N5*/', '/*END-N5*/', json.dumps(note5, ensure_ascii=False)), encoding='utf-8')

# ———— 文中用到的数字 ————
f3 = lambda v: f'{v:.3f}'
def sci(v, d=1):
    e = math.floor(math.log10(abs(v))); m = round(v / 10 ** e, d)
    return f'{m:.{d}f} \\times 10^{{{e}}}'
def vec(v, d=3): return ',\\ '.join((num(p, d).replace('−', '-')) for p in v)
LL, PARAMS = 32, 8_030_261_248                        # Llama-3-8B：32 层、每个 RMSNorm 4096 个 γ、总参数 8,030,261,248
NORMP = (2 * LL + 1) * 4096
lo, hi = min(R['e1']['noneSeeds']), max(R['e1']['noneSeeds'])
N = {
    **{f'h{l}': vec(H[l]) for l in range(5)}, **{f'len{l}': f'{length(H[l]):.2f}' for l in range(5)}, 'grow32': f'{2 ** 16:,}'.replace(',', '{,}'), 'shrink': f'{math.sqrt((1 + 1 / 32) ** 32):.2f}',
    'w1': vec(W1), 'mshort': f3(MSHORT), 'sshort': str(STEPS_SHORT), 'eta4': f'{ETA4:.7f}'.rstrip('0'),
    'xh': vec(XH), 'yg': vec(YG), 'xr5': vec(XR5), 'rms5': f3(rms(XP5)),
    'bsd': f3(std(BC[0])), 'bvar': f3(std(BC[0]) ** 2), 'bna1': f3(BNA[0]), 'bsd2': f3(std(BC2[0])), 'bna21': num(BNA2[0], 3),
    's1': vec(S1), 'pre2in': vec(rn(PRE[1])), 'pre2f': vec(F(rn(PRE[1]))), 'pre2': vec(PRE[2]), 'post1': vec(POST[1]), 'post1f': vec(F(POST[1])), 's2': vec(S2), 'post2': vec(POST[2]),
    'lpre32': f'{length(PRE[32]):.2f}', 'lnone32': f'{round(length(N0[32])):,}', 'dir32': sci(2 ** -16), 'lpre2': f'{length(PRE[2]):.2f}',
    'normp': f'{NORMP:,}'.replace(',', '{,}'), 'normpc': f'{NORMP / PARAMS * 100:.4f}\\%', 'totp': f'{PARAMS:,}',
    # 实验读数
    'e1none': f'{R["e1"]["none"] / 1e4:.1f}', 'e1pre': f'{R["e1"]["pre"]:.1f}', 'e1lo': f'{round(lo / 1e3):.0f} 千', 'e1hi': f'{round(hi / 1e4):.0f} 万',
    'e2r': f'{R["e2"]["L32"]:.0f}', 'e2r0': f'{R["e2"]["L0"]:.1f}', 'e2lo': f'{min(R["e2"]["seeds"]):.0f}', 'e2hi': f'{max(R["e2"]["seeds"]):.0f}',
    'e4none': sci(R['e4']['none']['first']), 'e4pre': f'{R["e4"]["pre"]["first"]:.0f}', 'e4post': f'{R["e4"]["post"]["first"]:.1f}', 'e4dir': sci(R['e4']['post']['direct']),
    'e4postlast': f'{R["e4"]["post"]["last"]:.1f}', 'e4rlo': f'{R["e4"]["postRatio"][0]:.2f}', 'e4rhi': f'{R["e4"]["postRatio"][-1]:.1f}',
    'e4dmed': f'{(R["e4"]["postDeep"][9] + R["e4"]["postDeep"][10]) / 2:.2f}', 'e4dmin': f'{R["e4"]["postDeep"][0]:.4f}', 'e4plo': f'{R["e4"]["preDeep"][0]:.1f}', 'e4phi': f'{R["e4"]["preDeep"][-1]:.0f}',
    'v5none': verdict('none'), 'v5pre': verdict('pre'), 'v5post': verdict('post'),
}
rows = []
for l in (0, 1, 2, 4, 8, 32):
    d_ = 2 ** (-l / 2); rows.append(f'| {l} | {num(length(N0[l])) if l < 32 else N["lnone32"]} | {num(length(PRE[l]))} | {num(length(POST[l]))} | {num(d_, 4) if l < 32 else "$" + sci(d_) + "$"} |')
N['lentable'] = '\n'.join(rows)
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src)
assert not left, left
(ROOT / 'src/content/blog/layernorm.md').write_text(src, encoding='utf-8')
unused = [k for k in figs if '{{' + k + '}}' not in (HERE / 'article.src.md').read_text(encoding='utf-8')]
print(json.dumps(N, ensure_ascii=False, indent=0)); print('没用到的图', unused); print(note5)
