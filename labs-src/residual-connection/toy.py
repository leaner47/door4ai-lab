"""残差连接一讲的贯穿算例：每层只有一个数的网络，w = 0.5、b = 0.5、输入 x = 1，挪动 0.1。
运行（只用标准库）：
  node labs-src/residual-connection/real.mjs      # 只在改了实验页的网络代码后才需要，写出 real.json
  python3 labs-src/residual-connection/toy.py     # 写出 toy.json、src/content/blog/residual-connection.md，并更新实验页里的 TOY 常量
"""
import math, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
REAL = json.loads((HERE / 'real.json').read_text())
TV = REAL['tvar']

# ———— 贯穿算例 ————
w, b, x0, dx, L = 0.5, 0.5, 1.0, 0.1, 3
y_t, eta = 2.0, 0.1                      # 第四步的目标值与学习率
relu = lambda v: max(0.0, v)
plain = lambda h, w=w, b=b: w*h + b
resid = lambda h, w=w, b=b: h + (w*h + b)
def run(f, x, n):
    hs = [x]
    for _ in range(n): hs.append(f(hs[-1]))
    return hs
P0, P1 = run(plain, x0, L), run(plain, x0 + dx, L)
R0, R1 = run(resid, x0, L), run(resid, x0 + dx, L)
DP = [q - p for p, q in zip(P0, P1)]; DR = [q - p for p, q in zip(R0, R1)]
assert all(abs(DP[l] - dx*w**l) < 1e-12 and abs(DR[l] - dx*(1+w)**l) < 1e-12 for l in range(L+1))
# 第四步：三个权重各自的梯度，再用「挪一点点」核对
dLdy = 2*(P0[-1] - y_t)
G3 = [dLdy * w**(L-1-i) * P0[i] for i in range(L)]
def loss_w(ws, x=x0):
    h = x
    for v in ws: h = v*h + b
    return (h - y_t)**2
for i in range(L):
    e = 1e-6; up = [w]*L; dn = [w]*L; up[i] += e; dn[i] -= e
    assert abs((loss_w(up) - loss_w(dn))/(2*e) - G3[i]) < 1e-6
G10 = [abs(dLdy) * w**(10-l) for l in range(1, 11)]
# 第七步：100 层，分支 ±s
s100 = w/math.sqrt(100)
pm = lambda s, n: ((1+s)*(1-s))**(n/2)
prod = lambda s, k, n=100: (1+s)**k * (1-s)**(n-k)
p4060 = sum(math.comb(100, k) for k in range(40, 61)) / 2**100
# 第九步：10 层，三个输入，带 ReLU
INP = [3.0, 1.0, -1.0]; s10 = w/math.sqrt(10)
def info(kind):
    out = []
    for x in INP:
        hs = [x]
        for l in range(1, 11):
            h = hs[-1]
            if kind == 'plain': hs.append(relu(w*h + b))
            else:
                sg = 1 if l % 2 else -1; hs.append(h + sg*s10*relu(h) + sg*s10)
        out.append(hs)
    return out
IP, IR = info('plain'), info('res')
# 第十二步：注意力讲、MLP 讲的「小米」
XM, DA = (0.5, 0.5), (0.236, 1.157)
XA = (XM[0]+DA[0], XM[1]+DA[1]); DM = (-relu(-XA[0]+XA[1]-0.5), relu(XA[1]-1)); XF = (XA[0]+DM[0], XA[1]+DM[1])

# ———— 数字格式 ————
def f(v, n=4):
    t = f'{v:.{n}f}'
    if '.' in t: t = t.rstrip('0').rstrip('.')
    return t if t not in ('-0', '') else '0'
def u(v, n=4): return f(v, n).replace('-', '−')            # SVG、普通文字里用真正的负号
def tex(v, d=1):                                            # 科学计数法，给 KaTeX
    m, e = f'{v:.{d}e}'.split('e'); return f'{m} \\times 10^{{{int(e)}}}'

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, sw=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def it(s): return f'<tspan font-style="italic">{s}</tspan>'
def sub(s): return f'<tspan font-size="0.72em" dy="4">{s}</tspan>'
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    ex = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{ex} {C(col)}>{s}</text>'
def line(x1, y1, x2, y2, col='line', sw=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, sw, dash)}/>'
def arrow(x1, y1, x2, y2, col, sw=2.5):
    a = math.atan2(y2-y1, x2-x1); Lh = 8 + sw; k = 0.42
    bx, by = x2 - (Lh-1)*math.cos(a), y2 - (Lh-1)*math.sin(a)
    q = [(x2 - Lh*math.cos(a+t), y2 - Lh*math.sin(a+t)) for t in (-k, k)]
    return line(x1, y1, bx, by, col, sw) + f'<path d="M{x2:.1f} {y2:.1f} L{q[0][0]:.1f} {q[0][1]:.1f} L{q[1][0]:.1f} {q[1][1]:.1f} z" {C(col)}/>'
def path(pts, col, sw=2.5, dash=None): return '<path d="' + ' '.join(('M' if i == 0 else 'L') + f'{x:.1f} {y:.1f}' for i, (x, y) in enumerate(pts)) + f'" {S_(col, sw, dash)}/>'
def rrect(x, y, ww, h, stroke='line', fill='paper', r=7, sw=1.5): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{ww:.1f}" height="{h:.1f}" rx="{r}" style="fill:var(--{fill});stroke:var(--{stroke});stroke-width:{sw}"/>'
def bar(x, y, ww, h, col, r=3): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{ww:.1f}" height="{max(h, 1):.1f}" rx="{min(r, max(h, 1)/2):.1f}" {C(col)}/>'
def dot(x, y, col, r=5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def fig(n, wd, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {wd} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>图 {n}　{cap}</figcaption>\n</figure>'
p10 = lambda e: '1' if e == 0 else '10<tspan font-size="0.72em" dy="-6">' + str(e).replace('-', '−') + '</tspan>'
figs = {}

# 图 1：两种层
B = text(95, 22, '普通层', 'warn', 16, 'middle', 600) + rrect(50, 36, 90, 30) + text(95, 57, f'{it("h")} = 1', 'fg', 16, 'middle')
B += arrow(95, 66, 95, 102, 'muted', 2) + rrect(35, 104, 120, 36, 'muted') + text(95, 127, f'0.5 {it("h")} + 0.5', 'fg', 16, 'middle')
B += arrow(95, 140, 95, 206, 'warn', 3) + rrect(35, 208, 120, 30, 'warn') + text(95, 229, f'新的 {it("h")} = 1', 'fg', 16, 'middle')
B += text(95, 262, '旧的被换掉', 'muted', 16, 'middle')
B += text(325, 22, '残差层', 'accent', 16, 'middle', 600) + line(250, 82, 392, 82, 'muted', 2) + arrow(391, 82, 391, 102, 'muted', 2)
B += line(250, 66, 250, 150, 'accent', 5) + arrow(250, 140, 250, 160, 'accent', 5) + rrect(205, 36, 90, 30) + text(250, 57, f'{it("h")} = 1', 'fg', 16, 'middle')
B += rrect(331, 104, 120, 36, 'muted') + text(391, 127, f'0.5 {it("h")} + 0.5', 'fg', 16, 'middle')
B += line(391, 140, 391, 174, 'ok', 3) + arrow(392, 174, 266, 174, 'ok', 3) + text(328, 165, '修正量 1', 'ok', 16, 'middle')
B += f'<circle cx="250" cy="174" r="13" style="fill:var(--paper);stroke:var(--accent);stroke-width:2.5"/>' + line(243, 174, 257, 174, 'accent', 2.5) + line(250, 167, 250, 181, 'accent', 2.5)
B += arrow(250, 187, 250, 207, 'accent', 3) + rrect(175, 208, 150, 30, 'accent') + text(250, 229, f'新的 {it("h")} = 1 + 1 = 2', 'fg', 16, 'middle')
B += text(236, 118, '主干', 'accent', 16, 'end') + text(325, 262, '旧的还在，再加上修正量', 'muted', 16, 'middle')
figs['fig1'] = fig(1, 480, 274, '普通层把旧的数换掉，残差层把算出来的数加回旧的数上', B, '同一个 <i>h</i> = 1 各过一层。普通层只有一条路，旧的 <i>h</i> 被换掉；残差层多了一条蓝色的主干，旧的 <i>h</i> 沿主干直接下来，绿色的修正量加上去。')

# 图 2、图 5：挪一点点，逐层看变化
CX = [140, 240, 340, 440]
def nudge(h0, h1, d, scale, H, stacked):
    B = ''
    for c, t in zip(CX, ['输入', '第 1 层', '第 2 层', '第 3 层']): B += text(c, 22, t, 'muted', 16, 'middle')
    B += text(6, 52, '原来', 'fg') + text(6, 80, '挪动后', 'fg') + text(6, H-14, '变化', 'fg')
    base = H - 8
    for i, c in enumerate(CX):
        B += text(c, 52, u(h0[i]), 'fg', 16, 'middle') + text(c, 80, u(h1[i]), 'fg', 16, 'middle')
        hh = d[i]*scale; col = 'accent' if stacked else 'warn'
        if stacked and i: B += bar(c-22, base - d[i-1]*scale, 44, d[i-1]*scale, 'accent', 0) + bar(c-22, base - hh, 44, (d[i]-d[i-1])*scale, 'ok', 0)
        else: B += bar(c-22, base - hh, 44, hh, col, 0)
        B += text(c, base - hh - 8, u(d[i]), col, 16, 'middle', 600)
        if i: B += text(c - 50, base - 6, '×1.5' if stacked else '×0.5', 'muted', 16, 'middle')
    return B + line(100, base, 474, base, 'line')
figs['fig2'] = fig(2, 480, 260, '普通网络：输入多 0.1，三层之后只多 0.0125', nudge(P0, P1, DP, 1250, 260, False), '三层普通网络。柱子是「挪动后 − 原来」，每过一层矮一半，三层之后只剩 0.0125。')
figs['fig5'] = fig(5, 480, 290, '残差网络：输入多 0.1，三层之后多 0.3375', nudge(R0, R1, DR, 470, 290, True), '三层残差网络，<i>w</i>、<i>b</i> 和图 2 一样。蓝色是主干原样带下来的变化，绿色是这一层的修正量新加的变化。')

# 图 3：不同倍数连乘 100 层
def logframe(wd, H, pl, pr, pt, pb, lo, hi, step, xmax, xl):
    X = lambda v: pl + v/xmax*(wd-pl-pr); Y = lambda e: pt + (hi-e)/(hi-lo)*(H-pt-pb)
    B = ''
    e = math.ceil(lo/step)*step
    while e <= hi: B += line(pl, Y(e), wd-pr, Y(e), 'line', 1) + text(pl-7, Y(e)+5, p10(e), 'muted', 16, 'end'); e += step
    for v in (0, xmax//2, xmax): B += text(X(v), H-pb+21, str(v), 'muted', 16, 'middle')
    if xl: B += text(X(xmax*0.75), H-pb+21, xl, 'muted', 16, 'middle')
    return X, Y, B
X, Y, B = logframe(480, 310, 52, 56, 12, 30, -32, 19, 10, 100, '层数')
for k, col, sw in ((1.5, 'muted', 2), (1.1, 'muted', 2), (1.0, 'accent', 3), (0.9, 'muted', 2), (0.5, 'warn', 3)):
    e = 100*math.log10(k); B += path([(X(0), Y(0)), (X(100), Y(e))], col, sw) + text(X(100)+7, Y(e)+5, f'×{f(k)}', col, 16)
figs['fig3'] = fig(3, 480, 310, '每层乘 0.5、0.9、1、1.1、1.5，连乘 100 层', B, '每层乘同一个数，100 层以后变成多少（纵轴每一格差 100 亿倍）。只有每层正好乘 1 的那条蓝线是平的。')

# 图 4：10 层普通网络，每层 w 的梯度大小
B = ''; base = 206
for l in range(1, 11):
    c = 26 + (l-0.5)*44; hh = G10[l-1]*84
    B += bar(c-14, base-hh, 28, hh, 'warn') + text(c, base-hh-7, f(G10[l-1], 3 if G10[l-1] < 0.02 or G10[l-1] == 0.125 else 2), 'warn', 16, 'middle')
    B += text(c, base+22, it('w') + sub(l), 'fg', 16, 'middle')
B += line(20, base, 472, base, 'line')
figs['fig4'] = fig(4, 480, 236, '10 层普通网络里每一层权重的梯度大小', B, '10 层普通网络，每个权重收到的梯度大小（负号没画）。看左边：前五个权重的柱子几乎贴着横轴。')

# 图 6：两层残差的四条路
B = ''
rows = [((0, 0), '1 × 1', '1'), ((1, 0), '0.5 × 1', '0.5'), ((0, 1), '1 × 0.5', '0.5'), ((1, 1), '0.5 × 0.5', '0.25')]
for r, (sel, a, v) in enumerate(rows):
    y = 62 + r*66
    B += line(20, y, 290, y, 'line', 2)
    for j, xx in enumerate((92, 208)):
        B += rrect(xx-28, y-42, 56, 26, 'line') if not sel[j] else rrect(xx-28, y-42, 56, 26, 'ok', sw=2.5)
        B += text(xx, y-24, f'第 {j+1} 层', 'fg' if sel[j] else 'muted', 14, 'middle')
    segs = [(20, y)]
    for j, xx in enumerate((92, 208)):
        if sel[j]: segs += [(xx-42, y), (xx-42, y-29), (xx-28, y-29), None, (xx+28, y-29), (xx+42, y-29), (xx+42, y)]
    segs.append((280, y)); col = 'accent' if not any(sel) else 'warn' if all(sel) else 'ok'
    cur = []
    for p in segs + [None]:
        if p is None:
            if len(cur) > 1: B += path(cur, col, 3.5)
            cur = []
        else: cur.append(p)
    B += arrow(272, y, 292, y, col, 3.5) + text(306, y+5, a, 'fg', 16) + text(384, y+5, '=', 'fg', 16) + text(402, y+5, v, col, 16, 'start', 600)
figs['fig6'] = fig(6, 480, 276, '两层残差网络的四条通路', B, '两层残差网络里，变化从左走到右的 4 条路。横线是主干（乘 1），方框是分支（乘 0.5）。最上面那条一个方框都不进；最下面那条两个都进，普通网络只有这一条。')

# 图 7：三层残差的八条路
B = ''; base = 190
names = [('1', 1, 'accent'), *[(it('w')+sub(i), w, 'ok') for i in (1, 2, 3)], *[(it('w')+sub(i)+f'<tspan dy="-4">{it("w")}</tspan>'+sub(j), w*w, 'ok') for i, j in ((1, 2), (1, 3), (2, 3))], (it('w')+sub(1)+f'<tspan dy="-4">{it("w")}</tspan>'+sub(2)+f'<tspan dy="-4">{it("w")}</tspan>'+sub(3), w**3, 'warn')]
for i, (nm, v, col) in enumerate(names):
    c = 34 + i*59; B += bar(c-19, base - v*140, 38, v*140, col) + text(c, base - v*140 - 8, f(v), col, 16, 'middle', 600) + text(c, base+22, nm, 'fg', 16, 'middle')
B += line(6, base, 474, base, 'line')
for a_, b_, t in ((0, 0, '0 个'), (1, 3, '过 1 个分支'), (4, 6, '过 2 个分支'), (7, 7, '3 个')): B += text((34+a_*59 + 34+b_*59)/2, base+50, t, 'muted', 16, 'middle')
figs['fig7'] = fig(7, 480, 250, '三层残差网络的八条通路各自的贡献', B, '三层残差网络的 8 条路各贡献多少，加起来是 3.375。最右边橙色的 0.125 就是普通网络唯一的那条路，最左边蓝色的 1 是一个分支都不过的直达通路。')

# 图 8：100 层，分支大小
X, Y, B = logframe(480, 310, 52, 12, 12, 30, -32, 19, 10, 100, '层数')
alt = lambda s: [(X(n), Y(sum(math.log10(1 + (s if i % 2 == 0 else -s)) for i in range(n)))) for n in range(101)]
B += path([(X(0), Y(0)), (X(100), Y(100*math.log10(1.5)))], 'accent', 2, '6 4') + text(X(60), Y(60*math.log10(1.5))-12, '残差，全是 +0.5', 'accent', 16, 'end')
B += path(alt(0.5), 'accent', 2, '2 4') + text(X(100), Y(-10)+19, '残差，±0.5 各一半', 'accent', 16, 'end')
B += path(alt(s100), 'accent', 3.5) + text(X(100), Y(0)-10, '残差，±0.05 各一半', 'accent', 16, 'end')
B += path([(X(0), Y(0)), (X(100), Y(100*math.log10(0.5)))], 'warn', 3) + text(X(46), Y(-17), '普通，0.5', 'warn', 16, 'end')
figs['fig8'] = fig(8, 480, 310, '100 层里变化被放大或缩小的倍数', B, '变化传过 100 层之后是开头的几倍。加了主干，分支太大照样失控（两条虚线）；分支缩小到 0.05，实线一直贴着 1。')

# 图 9：什么都不做
def panel(ox, title, col, fn, H=230):
    X = lambda v: ox + (v+2)/5.5*200; Y = lambda v: 214 - (v+2)/5.5*176
    B = text(ox+100, 20, title, col, 16, 'middle', 600) + line(X(-2), Y(0), X(3.5), Y(0), 'line') + line(X(0), Y(-2), X(0), Y(3.5), 'line')
    B += path([(X(-1.9), Y(-1.9)), (X(3.4), Y(3.4))], 'muted', 2, '5 4') + path([(X(v/20), Y(fn(v/20))) for v in range(-38, 69)], col, 3)
    for v in (3, 1, -1): B += dot(X(v), Y(fn(v)), col) + text(*{3: (X(3)-8, Y(3)-6), 1: (X(1)+10, Y(1)+15), -1: (X(-1), Y(0)-10) if fn(-1) == 0 else (X(-1)-9, Y(-1)-4)}[v], f'{u(v)} → {u(fn(v))}', col, 16, 'start' if v == 1 else 'middle' if fn(-1) == 0 and v == -1 else 'end')
    return B, X, Y
B1, X1, Y1 = panel(14, '普通层最好也只能这样', 'warn', relu); B2, _, _ = panel(262, '残差层，修正量 = 0', 'accent', lambda v: v)
B1 += text(X1(-1.2), Y1(-1.2)+24, '目标', 'muted', 16, 'start')
figs['fig9'] = fig(9, 480, 224, '让一层什么都不做：普通层做不到，残差层把修正量设成 0 就行', B1 + B2, '横轴是输入，纵轴是输出，灰虚线是「输出 = 输入」。左：普通层取 <i>w</i> = 1、<i>b</i> = 0，正数对了，负数全被 ReLU 压成 0。右：残差层的修正量为 0，处处都对。')

# 图 10：三个输入走 10 层
def lanes(ox, title, col, data):
    X = lambda l: ox + l/10*172; Y = lambda v: 206 - (v+1.6)/5.8*168
    B = text(ox+86, 20, title, col, 16, 'middle', 600)
    for v in (-1, 1, 3): B += line(X(0), Y(v), X(10), Y(v), 'line', 1)
    for l in (0, 5, 10): B += text(X(l), 230, str(l), 'muted', 16, 'middle')
    for hs in data: B += path([(X(l), Y(h)) for l, h in enumerate(hs)], col, 2.5) + dot(X(0), Y(hs[0]), col, 4) + dot(X(10), Y(hs[-1]), col, 4)
    return B, X, Y
B1, X1, Y1 = lanes(32, '普通网络', 'warn', IP); B2, X2, Y2 = lanes(256, '残差网络', 'accent', IR)
for v in (-1, 1, 3): B1 += text(24, Y1(v)+5, u(v), 'muted', 16, 'end')
B1 += text(X1(10), Y1(1)-14, '都成了 1', 'warn', 16, 'end')
for hs in IR: B2 += text(X2(10)+8, Y2(hs[-1])+5, u(hs[-1], 2), 'accent', 16)
figs['fig10'] = fig(10, 480, 240, '三个不同的输入走过 10 层', B1 + B2, '三个输入 3、1、−1 走过 10 层，横轴是第几层。普通网络里三条线并成一条，残差网络里一直分得开。')

# 图 11：真实 100 层网络刚初始化时的梯度
gp, gr = REAL['init']['plain']['gn'], REAL['init']['res']['gn']
X, Y, B = logframe(480, 270, 52, 14, 12, 30, -5.5, 1.4, 1, 100, '第几层')
B += path([(X(l), Y(math.log10(v))) for l, v in enumerate(gp)], 'warn', 2.5) + path([(X(l), Y(math.log10(v))) for l, v in enumerate(gr)], 'accent', 2.5)
B += text(X(78), Y(math.log10(gr[70]))-8, '残差', 'accent', 16, 'middle', 600) + text(X(66), Y(math.log10(gp[60]))+34, '普通', 'warn', 16, 'middle', 600)
figs['fig11'] = fig(11, 480, 270, '真实的 100 层网络里每一层的梯度大小', B, '真的 100 层网络，刚初始化时每一层收到的梯度大小（实验 01 的默认设置）。从右往左看，橙线一路掉到十万分之一，蓝线基本是平的。')

# 图 12：100 层训练 800 步之后拟合的曲线
B = ''; X = lambda v: 40 + (v+1)/2*428; Y = lambda v: 118 - v*62
B += line(40, Y(0), 468, Y(0), 'line', 1) + ''.join(text(33, Y(v)+5, u(v), 'muted', 16, 'end') for v in (-1, 0, 1)) + ''.join(text(X(v), 236, u(v), 'muted', 16, 'middle') for v in (-1, 0, 1))
tgt = lambda x: math.sin(5*x) + 0.5*math.sin(13*x)
B += path([(X(k/100-1), Y(tgt(k/100-1))) for k in range(201)], 'muted', 2, '5 4')
B += path([(X(a), Y(v)) for a, v in zip(REAL['xs'], REAL['train']['res100']['pred'])], 'accent', 2.5) + path([(X(a), Y(v)) for a, v in zip(REAL['xs'], REAL['train']['plain100']['pred'])], 'warn', 3)
B += text(X(-0.35), Y(0)-10, '普通', 'warn', 16, 'middle', 600) + text(X(0.5), Y(1.36), '残差', 'accent', 16, 'start', 600)
figs['fig12'] = fig(12, 480, 244, '两个 100 层网络训练 800 步之后拟合出的曲线', B, '两个 100 层网络训练 800 步之后的输出。灰虚线是目标，蓝线（残差）基本贴着它；橙线（普通）是一条平线，对所有输入都给同一个答案。')

# 图 13：删掉一层
pl, pr = 52, 8; bw = (480-pl-pr)/30; lo, hi = -3, 1; Y = lambda v: 12 + (hi-math.log10(v))/(hi-lo)*210
B = ''.join(line(pl, Y(10.0**e), 472, Y(10.0**e), 'line', 1) + text(pl-7, Y(10.0**e)+5, p10(e), 'muted', 16, 'end') for e in range(lo, hi+1))
for i in range(30):
    for j, (k, col) in enumerate((('plain', 'warn'), ('res', 'accent'))):
        v = REAL['del'][k]['del'][i]; B += bar(pl + i*bw + 1 + j*(bw/2-0.6), Y(v), bw/2-1.4, 222-Y(v), col, 0)
B += line(pl, Y(TV), 472, Y(TV), 'fg', 1.5, '5 4') + ''.join(text(pl+(i-0.5)*bw, 244, str(i), 'muted', 16, 'middle') for i in (1, 10, 20, 30))
figs['fig13'] = fig(13, 480, 252, '训练好的 30 层网络删掉每一层之后的误差', B, f'训练好的两个 30 层网络，每次只删第几层（横轴），剩下的误差多大（纵轴）。橙色是普通网络，蓝色是残差网络，虚线是只猜平均值的误差 {TV:.3f}。')

# 图 14：残差流
B = line(14, 150, 200, 150, 'accent', 7) + arrow(190, 150, 470, 150, 'accent', 7)
for c, v, t in ((52, XM, '查表之后'), (236, XA, '过了注意力'), (414, XF, '过了 MLP')):
    B += dot(c, 150, 'accent', 7) + text(c, 182, f'({u(v[0], 3)}, {u(v[1], 3)})', 'accent', 16, 'middle', 600) + text(c, 206, t, 'muted', 16, 'middle')
for c, nm, d in ((144, '注意力', DA), (325, 'MLP', DM)):
    B += rrect(c-44, 32, 88, 34, 'muted') + text(c, 55, nm, 'fg', 16, 'middle')
    B += arrow(c-26, 145, c-26, 68, 'muted', 2) + arrow(c+26, 66, c+26, 143, 'ok', 3)
    B += text(c-34, 112, '读', 'muted', 16, 'end') + text(c+34, 100, '写', 'ok', 16)
    B += text(c, 22, f'+ ({u(d[0], 3)}, {u(d[1], 3)})', 'ok', 16, 'middle')
figs['fig14'] = fig(14, 480, 216, '小米的向量沿着残差流走过注意力和 MLP', B, '「小米」的向量走过一层 Transformer。蓝色横线是残差流，注意力和 MLP 各从里面读一次，再把绿色的修正量写回去。')

# ———— 正文里的数字 ————
N = {}
for i in range(1, 4): N[f'p{i}'] = f(P1[i]); N[f'r{i}'] = f(R0[i]); N[f'q{i}'] = f(R1[i]); N[f'dp{i}'] = f(DP[i]); N[f'dr{i}'] = f(DR[i]); N[f'f{i}'] = f(w*R1[i-1] + b)
N |= {'p10': f(w**10, 6), 'p30': tex(w**30), 'p100': tex(w**100), 'k09_10': f(0.9**10, 3), 'k09_100': tex(0.9**100), 'k11_100': f'{1.1**100:.0f}', 'k15_100': tex(1.5**100),
      'g1': f(abs(G3[0])), 'g10': f(G10[0], 4), 'g10s': f(G10[0]*eta, 5), 'g100': tex(2*w**99), 'g100s': tex(2*w**99*eta), 'nw1': f(w-eta*G3[0]), 'nw2': f(w-eta*G3[1]), 'nw3': f(w-eta*G3[2]),
      'pm05': tex(pm(0.5, 100)), 'pm005': f(pm(s100, 100), 3), 'c40': f(prod(s100, 40), 2), 'c60': f(prod(s100, 60), 1), 'p4060': f(p4060*100, 0),
      'decay1000': f(0.998**1000, 3), 'w1000': f(0.5*0.998**1000, 3),
      's10': f(s10, 3), 'ir3': f(IR[0][-1], 2), 'ir1': f(IR[1][-1], 2), 'irm': f(IR[2][-1], 2), 'ip3': f(IP[0][-1], 4), 'ipm': f(IP[2][-1], 4), 'ird': f(IR[0][-1]-IR[2][-1], 2), 'ipd': f(IP[0][-1]-IP[2][-1], 4),
      'n24': f(1/math.sqrt(24), 3), 'ia1': f(IR[0][1], 2), 'ia2': f(IR[0][2], 2)}
I = REAL['init']; TR = REAL['train']; SD = REAL['seeds']; DL = REAL['del']
N |= {'tv': f'{TV:.3f}', 'rgp': tex(gp[0]/gp[100], 1), 'rgr': f(gr[0]/gr[100], 1), 'sdmin': tex(SD['plain']['min'], 1), 'sdmax': f(SD['plain']['max'], 3), 'srmin': f(SD['res']['min'], 1), 'srmax': f(SD['res']['max'], 1),
      'unl': tex(I['resUnscaled']['len'], 1), 'lenr': f(I['res']['len'][100], 1),
      'cos0': f(I['plain']['cos'][0], 2), 'cp10': f(I['plain']['cos'][10], 2), 'cp30': f(I['plain']['cos'][30], 4), 'cr100': f(I['res']['cos'][100], 2),
      'gw1': tex(I['plain']['gw'][0], 1), 'gw100': tex(TR['plain100']['gw1at100'], 0).replace('.0', ''), 'sp100': tex(I['plain']['outStd'], 1), 'sr100': f(I['res']['outStd'], 1), 'sp30': f(I['plain30']['outStd'], 2), 'rg30': f(I['plain30']['ratio'], 2), 'lp0': f(I['plain']['len'][0], 1), 'lp100': tex(I['plain']['len'][100], 1), 'sp100s': tex(TR['plain100']['outStdAt100'], 0).replace('.0', ''),
      'dbase_p': tex(DL['plain']['base'], 1), 'dbase_r': tex(DL['res']['base'], 1),
      'dmed_p': f(DL['plain']['median'], 2), 'dmed_r': f(DL['res']['median'], 3), 'dover_p': str(DL['plain']['over']), 'dmax_r': f(DL['res']['max'], 2),
      'xf1': f(XF[0], 3), 'xf2': f(XF[1], 3), 'dm1': f(-DM[0], 3), 'dm2': f(DM[1], 3)}
def e1(v): return f'${tex(v, 1)}$' if v < 0.01 else f'${v:.3f}$'
N['trtable'] = '\n'.join(f'| {L_} | {e1(TR[f"plain{L_}"]["final"])} | {e1(TR[f"res{L_}"]["final"])} |' for L_ in (6, 30, 100))
i3 = max(range(30), key=lambda i: DL['res']['del'][i]) + 1; N['dworst'] = str(i3)
assert (f(XF[0], 3), f(XF[1], 3)) == ('0.315', '2.314')   # 和 MLP 那一讲的 x'' 一致
T6 = REAL['train100seeds']['res']; N |= {'t6min': tex(min(T6), 1), 't6max': f(max(T6), 3)}
h100 = TR['res100']['hist']; k100 = min(h100, key=lambda t: t[1]); N['r100min'] = tex(k100[1], 1)
# 正文里写成文字的判断，数字变了要跟着改
assert T6[0] == max(T6) and k100[0] >= 720
assert all(abs(v - TV) < 1e-4 for v in REAL['train100seeds']['plain'])
assert DL['plain']['over'] > 15 and DL['plain']['median'] > TV and DL['res']['over'] == 0 and i3 <= 5
assert TR['plain100']['gw1at100'] < 1e-10 and TR['plain100']['outStdAt100'] < I['plain']['outStd']
assert I['plain30']['cos'] > 0.999 and TR['plain30']['final'] < 1e-3   # 30 层：方向挤到一起了，仍然训得好

D6 = REAL['del30seeds']; N |= {'d6pmin': str(min(d['over'] for d in D6['plain'])), 'd6pmax': str(max(d['over'] for d in D6['plain'])), 'd6rmin': str(min(d['over'] for d in D6['res'])), 'd6rmax': str(max(d['over'] for d in D6['res'])),
      'd6mmin': f(min(d['median'] for d in D6['res']), 2), 'd6mmax': f(max(d['median'] for d in D6['res']), 2)}
assert all(d['front'] > d['rest'] for d in D6['res'])
assert max(d['worst'] for d in D6['res']) <= 4 and max(d['median'] for d in D6['res']) < TV < min(d['median'] for d in D6['plain'])

toy = {'w': w, 'b': b, 'x': x0, 'dx': dx, 'L': L}
(HERE / 'toy.json').write_text(json.dumps(toy) + '\n')
lab = ROOT / 'public/labs/residual-connection/index.html'; html = lab.read_text(encoding='utf-8'); assert '/*TOY*/' in html
lab.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy) + '/*END*/', html, flags=re.S), encoding='utf-8')

src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([a-z0-9_]+)\}\}', src))
for k in used: src = src.replace('{{n:' + k + '}}', N[k])
for k, v in figs.items(): assert '{{' + k + '}}' in src, k; src = src.replace('{{' + k + '}}', v)
assert not re.findall(r'\{\{[a-z0-9:_]+\}\}', src)
(ROOT / 'src/content/blog/residual-connection.md').write_text(src, encoding='utf-8')
print('ok，图', len(figs), '张；没用到的数字：', sorted(set(N) - used))
print({k: N[k] for k in sorted(N) if k != 'trtable'})
