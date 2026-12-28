"""梯度下降一讲的贯穿算例：四次排队买奶茶的记录，文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/gradient-descent/toy.py
  → 生成 src/content/blog/gradient-descent.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/gradient-descent/toy.json，并写进实验页 public/labs/gradient-descent/index.html 里 /*TOY*/…/*END*/ 之间
颜色：参数与普通梯度下降走的路 accent，斜率 / 梯度 / 这一步 warn，Momentum ok，Adam 与曲线本身 fg，谷底与误差 muted。
"""
import math, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 算例：四条记录（前面的人数 x，等了 y min） ————
XS, YS = (1, 1, 2, 2), (3, 5, 5, 7)
M = len(XS); mean = lambda v: sum(v) / len(v)
def close(a, b, tol=1e-9): return abs(a - b) < tol
# 一个参数：y^ = w x
err = lambda w, b=0: [w * x + b - y for x, y in zip(XS, YS)]
L1 = lambda w: mean([e * e for e in err(w)])
each1 = lambda w: [2 * e * x for e, x in zip(err(w), XS)]            # 每条记录的 2 e x
S1 = lambda w: mean(each1(w))
A = 2 * mean([x * x for x in XS]); W1 = mean([x * y for x, y in zip(XS, YS)]) / mean([x * x for x in XS]); LMIN1 = L1(W1)
assert A == 5 and close(W1, 3.2) and close(LMIN1, 1.4)
for w in (0, 1, 2.7, 4): assert close(L1(w), 2.5 * w * w - 16 * w + 27) and close(S1(w), 5 * w - 16)
def descend(eta, w=0.0, n=5):
    p = [w]
    for _ in range(n): p.append(p[-1] - eta * S1(p[-1]))
    return p
ETA = 0.1; PATH = descend(ETA)
assert all(close(a, b) for a, b in zip(PATH, (0, 1.6, 2.4, 2.8, 3.0, 3.1)))
# 小批量：每一批是记录的下标
def mini(batches, eta=ETA, w=0.0, epochs=1):
    p = [w]
    for _ in range(epochs):
        for idx in batches: p.append(p[-1] - eta * mean([each1(p[-1])[i] for i in idx]))
    return p
B4, B2, B1 = [(0, 1, 2, 3)], [(1, 2), (0, 3)], [(0,), (1,), (2,), (3,)]
P4, P2, P1 = mini(B4, epochs=4), mini(B2, epochs=4), mini(B1, epochs=4)
def orbit(eta):                                                       # 一条一条走，走很多轮之后，一轮之内在哪个范围里晃
    p = mini(B1, eta, epochs=400)[-4:]; return min(p), max(p)
ORB = {e: orbit(e) for e in (.1, .02)}
PAIRS = [(i, j) for i in range(4) for j in range(i + 1, 4)]
# 两个参数：y^ = w x + b
L2 = lambda w, b: mean([e * e for e in err(w, b)])
def grad(w, b):
    e = err(w, b); return mean([2 * v * x for v, x in zip(e, XS)]), mean([2 * v for v in e])
WB = (2, 2); H = ((5, 3), (3, 2))                                     # 谷底，曲率矩阵
assert grad(*WB) == (0, 0) and L2(*WB) == 1 and grad(0, 0) == (-16, -10) and grad(0, 5) == (-1, 0) and L2(0, 5) == 2
_tr, _det = 7, 1; LAM = ((_tr + math.sqrt(45)) / 2, (_tr - math.sqrt(45)) / 2)
def opt(kind, start, n, eta=ETA, b1=.9, b2=.999, eps=1e-8):
    p = [start]; u = [0, 0]; m = [0, 0]; v = [0, 0]; log = []
    for t in range(1, n + 1):
        g = grad(*p[-1])
        if kind == 'gd': d = g; extra = {}
        elif kind == 'mom': u = [b1 * a + c for a, c in zip(u, g)]; d = u; extra = dict(u=tuple(u))
        else:
            m = [b1 * a + (1 - b1) * c for a, c in zip(m, g)]; v = [b2 * a + (1 - b2) * c * c for a, c in zip(v, g)]
            mh = [a / (1 - b1 ** t) for a in m]; vh = [a / (1 - b2 ** t) for a in v]
            d = [a / (math.sqrt(c) + eps) for a, c in zip(mh, vh)]; extra = dict(m=tuple(m), v=tuple(v), mh=tuple(mh), vh=tuple(vh))
        p.append((p[-1][0] - eta * d[0], p[-1][1] - eta * d[1])); log.append(dict(g=g, d=tuple(d), **extra))
    return p, log
def hit(p, tol=1e-3): return next((i for i, q in enumerate(p) if L2(*q) - 1 < tol), None)
GD0, _ = opt('gd', (0, 0), 600); GD5, G5LOG = opt('gd', (0, 5), 600); MO5, MLOG = opt('mom', (0, 5), 600); AD5, ALOG = opt('adam', (0, 5), 600)
GDB, _ = opt('gd', (0, 0), 600, .28)
HIT = {('gd', 0): hit(GD0), ('gd', 5): hit(GD5), ('mom', 5): hit(MO5), ('adam', 5): hit(AD5),
       ('mom', 0): hit(opt('mom', (0, 0), 600)[0]), ('adam', 0): hit(opt('adam', (0, 0), 600)[0])}
# 同样长的一步，朝不同方向
STEP = .1; G0 = grad(0, 0); GN = math.hypot(*G0)
def move(p, q): return G0[0] * p + G0[1] * q, L2(p, q) - L2(0, 0)
DIRS = [('只动 $w$', (1, 0)), ('只动 $b$', (0, 1)), ('$w$、$b$ 各一半', (math.sqrt(.5), math.sqrt(.5))),
        ('沿 $-\\nabla L$', (-G0[0] / GN, -G0[1] / GN)), ('和 $\\nabla L$ 垂直', (-G0[1] / GN, G0[0] / GN)), ('沿 $+\\nabla L$', (G0[0] / GN, G0[1] / GN))]
# 两个坑的曲线（实验 01 的「起伏」）
F2 = lambda w: .1 * w ** 4 - .8 * w * w + .3 * w + 2.5; D2 = lambda w: .4 * w ** 3 - 1.6 * w + .3
def wavy(w, n=200, eta=ETA):
    p = [w]
    for _ in range(n): p.append(p[-1] - eta * D2(p[-1]))
    return p
WR, WL = wavy(2.8), wavy(-2.8)

# ———— 数字格式 ————
def num(v, n=3, strip=True):
    s = f'{v + 0:.{n}f}'
    if strip and '.' in s: s = s.rstrip('0').rstrip('.')
    return '0' if float(s) == 0 else s
t_ = lambda v, n=3, strip=True: num(v, n, strip).replace('-', '−')          # 图和正文里用
sgn = lambda v, n=3: ('+' if v > 0 else '') + num(v, n)
par = lambda v, n=3: f'({num(v, n)})' if v < 0 else num(v, n)                # 算式里负数加括号
N = {}

# ———— SVG 小工具（和前几讲同一套画法） ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{f";stroke-opacity:{op}" if op else ""};fill:none"'
def arrow(x1, y1, x2, y2, col, w=2.5, dash=None, head=11):
    ang = math.atan2(y2 - y1, x2 - x1); L = min(head, math.hypot(x2 - x1, y2 - y1) * .8); a = .42; bx, by = x2 - L * .8 * math.cos(ang), y2 - L * .8 * math.sin(ang)
    q1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); q2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{q1[0]:.1f} {q1[1]:.1f} L{q2[0]:.1f} {q2[1]:.1f} z" {C(col)}/>')
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None, op=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash, op)}/>'
def poly(pts, col='fg', w=2.5, dash=None, op=None, clip=None):
    return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"{f" clip-path=\"url(#{clip})\"" if clip else ""} {S_(col, w, dash, op)} stroke-linejoin="round"/>'
def dot(x, y, r=6, col='accent', op=None): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:var(--{col}){f";fill-opacity:{op}" if op else ""}"/>'
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, halo=False):
    st = f'fill:var(--{col})' + (';paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round' if halo else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight=\"{weight}\"" if weight else ""} style="{st}">{s}</text>'
ht = lambda *a, **k: text(*a, halo=True, **k)                           # 压在等高线上的字，带一圈底色
it = lambda v: f'<tspan font-style="italic">{v}</tspan>'
def rect(x, y, w, h, fill=None, stroke=None, rx=0, sw=1.5, op=None):
    st = f'fill:{"var(--"+fill+")" if fill else "none"}' + (f';fill-opacity:{op}' if op else '') + (f';stroke:var(--{stroke});stroke-width:{sw}' if stroke else '')
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{st}"/>'
def cross(x, y, r=7, col='fg', w=2): return line(x - r, y, x + r, y, col, w) + line(x, y - r, x, y + r, col, w)
def fig(h, label, body, cap, w=480):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
class Ax:
    """一维图：横轴 lo..hi，纵轴 0..top"""
    def __init__(s, x0, y0, w, h, lo, hi, bot, top): s.x0, s.y0, s.w, s.h, s.lo, s.hi, s.bot, s.top = x0, y0, w, h, lo, hi, bot, top
    def X(s, v): return s.x0 + (v - s.lo) / (s.hi - s.lo) * s.w
    def Y(s, v): return s.y0 + (s.top - v) / (s.top - s.bot) * s.h
    def frame(s, xt, yt=(), xl='', yl='', size=14, grid=False):
        o = line(s.x0, s.y0 + s.h, s.x0 + s.w, s.y0 + s.h) + line(s.x0, s.y0, s.x0, s.y0 + s.h)
        for v in xt: o += text(s.X(v), s.y0 + s.h + 18, t_(v), 'muted', size, 'middle')
        for v in yt:
            o += text(s.x0 - 7, s.Y(v) + 5, t_(v), 'muted', size, 'end')
            if grid: o += line(s.x0, s.Y(v), s.x0 + s.w, s.Y(v), 'line', 1, '3 4')
        if xl: o += text(s.x0 + s.w, s.y0 + s.h + 38, xl, 'muted', 15, 'end')
        if yl: o += text(8, s.y0 - 15, yl, 'muted', 15)
        return o
    def curve(s, f, a=None, b=None, col='fg', w=2.5, n=120, clip=True, op=None):
        a = s.lo if a is None else a; b = s.hi if b is None else b
        pts = [(a + (b - a) * i / n) for i in range(n + 1)]
        return poly([(s.X(v), s.Y(f(v))) for v in pts if not clip or s.bot - 1e-9 <= f(v) <= s.top + 1e-9], col, w, op=op)
class Map:
    """两个参数的地形，从正上方看：横轴 w、纵轴 b，两轴同一比例，等高线是以谷底为中心的椭圆"""
    def __init__(s, cid, w0, w1, b0, b1, x0=34, y0=12, wd=434):
        s.id, s.w0, s.w1, s.b0, s.b1, s.x0, s.y0, s.wd = cid, w0, w1, b0, b1, x0, y0, wd; s.k = wd / (w1 - w0); s.hd = s.k * (b1 - b0)
    def X(s, w): return s.x0 + (w - s.w0) * s.k
    def Y(s, b): return s.y0 + (s.b1 - b) * s.k
    def P(s, q): return s.X(q[0]), s.Y(q[1])
    def base(s, levels, ticks=True):
        o = f'<defs><clipPath id="{s.id}"><rect x="{s.x0}" y="{s.y0}" width="{s.wd}" height="{s.hd:.1f}"/></clipPath></defs><g clip-path="url(#{s.id})">'
        th = math.degrees(math.atan2(-1.618, 1)); cx, cy = s.P(WB)
        for lv in sorted(levels, reverse=True):
            c = lv - 1; r1, r2 = math.sqrt(2 * c / LAM[1]) * s.k, math.sqrt(2 * c / LAM[0]) * s.k
            o += f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{r1:.1f}" ry="{r2:.1f}" transform="rotate({-th:.2f} {cx:.1f} {cy:.1f})" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/>'
        o += '</g>' + rect(s.x0, s.y0, s.wd, s.hd, None, 'line', sw=1.2)
        if ticks:
            for v in range(math.ceil(s.w0), math.floor(s.w1) + 1): o += text(s.X(v), s.y0 + s.hd + 18, t_(v), 'muted', 14, 'middle')
            for v in range(math.ceil(s.b0), math.floor(s.b1) + 1): o += text(s.x0 - 7, s.Y(v) + 5, t_(v), 'muted', 14, 'end')
            o += text(s.x0 + s.wd, s.y0 + s.hd + 36, it('w'), 'muted', 16, 'end') + text(s.x0 + 8, s.y0 + 18, it('b'), 'muted', 16)
        return o
    def path(s, pts, col='accent', w=2, r=0, dash=None):
        o = f'<g clip-path="url(#{s.id})">' + poly([s.P(q) for q in pts], col, w, dash)
        if r: o += ''.join(dot(*s.P(q), r, col) for q in pts)
        return o + '</g>'
figs = {}

# 图 1：四条记录和 w=1 的直线
a = Ax(44, 38, 420, 214, 0, 2.6, 0, 8); b_ = a.frame((0, 1, 2), (0, 2, 4, 6, 8), '前面的人数 ' + it('x'), '等待时间 ' + it('y') + '（min）')
b_ += line(a.X(0), a.Y(0), a.X(2.6), a.Y(2.6), 'accent', 2.5)
for i, (x, y) in enumerate(zip(XS, YS)):
    dx = -7 if i % 2 == 0 else 7
    b_ += line(a.X(x) + dx, a.Y(y), a.X(x) + dx, a.Y(x), 'muted', 2, '4 3') + dot(a.X(x) + dx, a.Y(y), 6, 'fg')
    b_ += text(a.X(x) + dx + (-9 if dx < 0 else 9), a.Y((x + y) / 2) + 5, f'差 {y - x}', 'muted', 15, 'end' if dx < 0 else 'start')
b_ += text(a.X(2.6), a.Y(2.6) + 32, it('w') + ' = 1：' + it('ŷ') + ' = ' + it('x'), 'accent', 16, 'end')
figs['fig1'] = fig(294, '四条排队记录和 w 等于 1 的直线，虚线是每条记录差多少', b_, '图 1　圆点是四条记录，蓝线是 <i>w</i> = 1 时模型的猜测。虚线是每一次差了几 min，全都猜少了。（同一个人数的两条记录左右错开了一点，免得虚线重叠。）')

# 图 2：损失曲线
a = Ax(44, 38, 420, 220, 0, 6, 0, 28); b_ = a.frame((0, 1, 2, 3, 4, 5), (0, 10, 20), '参数 ' + it('w'), '损失 ' + it('L')) + a.curve(L1)
for w in range(6):
    v = L1(w); b_ += dot(a.X(w), a.Y(v)) + text(a.X(w) + (12 if w < 3 else -12 if w == 5 else 0), a.Y(v) + (4 if w < 3 else -4 if w == 5 else -14), t_(v), 'accent', 16, 'start' if w < 3 else 'end' if w == 5 else 'middle')
b_ += line(a.X(W1), a.Y(LMIN1) + 4, a.X(W1), a.Y(0), 'muted', 1.5, '3 3') + text(a.X(W1) + 4, a.Y(0) + 38, '谷底 3.2', 'muted', 15, 'middle')
figs['fig2'] = fig(302, '损失随 w 变化的曲线，是一个开口向上的碗', b_, '图 2　横轴是参数 <i>w</i>，纵轴是损失 <i>L</i>。六个蓝点是表里算过的，把所有 <i>w</i> 的损失连起来，是一个碗。')

# 图 3：割线 → 切线
a = Ax(44, 38, 420, 230, .4, 2.6, 0, 22); b_ = a.frame((1, 1.5, 2, 2.5), (0, 10, 20), '参数 ' + it('w'), '损失 ' + it('L')) + a.curve(L1)
l1 = L1(1); b_ += line(a.X(.55), a.Y(l1 - 11 * -.45), a.X(2.1), a.Y(l1 - 11 * 1.1), 'warn', 2.5)
b_ += line(a.X(1), a.Y(l1), a.X(2), a.Y(5), 'muted', 2, '6 4') + line(a.X(1), a.Y(l1), a.X(2), a.Y(l1), 'muted', 1.5) + line(a.X(2), a.Y(l1), a.X(2), a.Y(5), 'muted', 1.5)
b_ += text(a.X(1.5), a.Y(l1) - 9, '往右 1', 'muted', 15, 'middle') + text(a.X(2) + 8, a.Y(9.6) + 5, '往下 8.5', 'muted', 15)
b_ += dot(a.X(1), a.Y(l1)) + dot(a.X(2), a.Y(5), 5, 'muted') + text(a.X(1) - 10, a.Y(l1) + 19, it('w') + ' = 1', 'accent', 16, 'end') + text(a.X(1.56) - 14, a.Y(7.34) + 24, '斜率 −11', 'warn', 16, 'end', 600)
figs['fig3'] = fig(310, '从 w 等于 1 往右挪 1 的割线，和紧贴曲线的切线', b_, '图 3　灰色虚线是挪了 1 的结果：往右 1，往下 8.5。挪得越少，灰线就越贴近橙线。橙线刚好擦过 <i>w</i> = 1 这一点，它的斜率是 −11。')

# 图 4：第一步
def bowl(x0=44, y0=38, w=420, h=214, lo=-.4, hi=5, top=30, xt=(0, 1, 2, 3, 4, 5), yt=(0, 10, 20, 30), lab=True):
    a = Ax(x0, y0, w, h, lo, hi, 0, top); return a, a.frame(xt, yt, '参数 ' + it('w') if lab else '', '损失 ' + it('L') if lab else '') + a.curve(L1)
a, b_ = bowl(); yy = a.Y(0) + 36
b_ += line(a.X(-.18), a.Y(27 + 16 * .18), a.X(.55), a.Y(27 - 16 * .55), 'warn', 2.5) + text(a.X(.36) + 10, a.Y(27 - 16 * .3) - 2, '斜率 −16：往右是下坡', 'warn')
b_ += line(a.X(0), a.Y(27), a.X(0), a.Y(0), 'line', 1.5, '3 3') + line(a.X(1.6), a.Y(7.8), a.X(1.6), yy + 8, 'line', 1.5, '3 3')
b_ += dot(a.X(0), a.Y(27)) + dot(a.X(1.6), a.Y(7.8)) + arrow(a.X(0), yy, a.X(1.6), yy, 'warn', 3) + text(a.X(.8), yy + 23, '往右走 1.6', 'warn', 16, 'middle')
b_ += text(a.X(1.6) + 11, a.Y(7.8) - 5, it('w') + ' = 1.6，损失 7.8', 'accent')
figs['fig4'] = fig(320, '从 w 等于 0 出发，沿下坡方向迈出第一步', b_, '图 4　看橙线：<i>w</i> = 0 处斜率是 −16，右边是下坡。橙色箭头是这一步，0.1 × 16 = 1.6，走到第二个蓝点。')

# 图 5：五步
a, b_ = bowl(); yy = a.Y(0) + 36
for i, w in enumerate(PATH):
    b_ += dot(a.X(w), a.Y(L1(w)), 6 if i in (0, 5) else 5)
    if i: b_ += line(a.X(PATH[i - 1]), a.Y(L1(PATH[i - 1])), a.X(w), a.Y(L1(w)), 'accent', 1.5, '4 3') + arrow(a.X(PATH[i - 1]) + 1, yy, a.X(w) - 1, yy, 'warn', 3, head=9)
for i, (dx, dy, an) in {0: (12, 2, 'start'), 1: (11, -4, 'start'), 2: (6, -12, 'start')}.items(): b_ += text(a.X(PATH[i]) + dx, a.Y(L1(PATH[i])) + dy, t_(PATH[i]), 'accent', 16, an)
for i in (1, 2, 3): b_ += text((a.X(PATH[i - 1]) + a.X(PATH[i])) / 2, yy + 23, t_(PATH[i] - PATH[i - 1]), 'warn', 15, 'middle')
b_ += text(a.X(3.25), a.Y(9), '2.8、3.0、3.1', 'accent', 16) + line(a.X(3.25) + 6, a.Y(8.2), a.X(2.86), a.Y(3), 'line', 1.5)
figs['fig5'] = fig(320, '连走五步，步子越来越短，停在谷底附近', b_, '图 5　还是同一条规则，连走五步。看下面一排橙色箭头：1.6、0.8、0.4、0.2、0.1，学习率没变，步子自己变短了。')

# 图 6：两个坑
a = Ax(44, 38, 420, 214, -3.1, 3.1, 0, 4.6); b_ = a.frame((-3, -2, -1, 0, 1, 2, 3), (0, 2, 4), '参数 ' + it('w'), '损失 ' + it('L'))
b_ += a.curve(F2)
for p, side in ((WL, -1), (WR, 1)):
    for i in range(1, 12): b_ += line(a.X(p[i - 1]), a.Y(F2(p[i - 1])), a.X(p[i]), a.Y(F2(p[i])), 'accent', 1.5, '4 3')
    b_ += ''.join(dot(a.X(v), a.Y(F2(v)), 4) for v in p[1:8]) + dot(a.X(p[0]), a.Y(F2(p[0]))) + dot(a.X(p[-1]), a.Y(F2(p[-1])))
    b_ += text(a.X(p[0]) - side * 12, a.Y(F2(p[0])) - 8, '出发', 'accent', 16, 'start' if side < 0 else 'end')
b_ += text(a.X(-1.55), a.Y(.12) + 1, f'停在 {t_(F2(WL[-1]), 2)}', 'accent', 16) + text(a.X(WR[-1]), a.Y(F2(WR[-1])) + 24, f'停在 {t_(F2(WR[-1]), 2)}', 'accent', 16, 'middle')
figs['fig6'] = fig(294, '有两个坑的损失曲线，从左右两边出发停在不同的坑里', b_, '图 6　另造的一条有两个坑的曲线。规则和学习率都一样，只是出发点不同：从左边出发停在深坑，从右边出发停在浅坑。')

# 图 7：四种学习率
b_ = ''; ETAS = [(.02, '太小', 6), (.1, '合适', 5), (.3, '来回跳，越跳越近', 5), (.44, '越跳越远', 3)]
for k, (e, lab, n) in enumerate(ETAS):
    x0, y0 = 14 + (k % 2) * 238, 34 + (k // 2) * 196; a = Ax(x0, y0, 216, 140, -3.7, 10.1, 0, 84)
    b_ += line(x0, y0 + 140, x0 + 216, y0 + 140) + a.curve(L1, w=2) + text(x0, y0 - 12, it('η') + f' = {e}　{lab}', 'fg', 16, weight=600)
    b_ += line(a.X(W1), a.Y(0), a.X(W1), a.Y(LMIN1) - 6, 'muted', 1.5, '3 3') + text(a.X(0), y0 + 157, '0', 'muted', 14, 'middle') + text(a.X(W1), y0 + 157, '3.2', 'muted', 14, 'middle')
    p = descend(e, n=n); pts = [(a.X(w), a.Y(L1(w))) for w in p]
    b_ += ''.join(arrow(*pts[i - 1], *pts[i], 'accent', 1.8, head=8) if math.dist(pts[i - 1], pts[i]) > 14 else line(*pts[i - 1], *pts[i], 'accent', 1.8) for i in range(1, len(pts))) + ''.join(dot(*q, 4.5) for q in pts)
figs['fig7'] = fig(392, '同一个碗上四种学习率的前几步', b_, '图 7　同一个碗、同一个出发点 <i>w</i> = 0，只换学习率。右下角每一步都跨到对面更高的地方。')

# 图 8：三种批量，横轴是看过的记录条数
b_ = ''
for k, (p, sz, lab) in enumerate(((P4, 4, '全量：每步 4 条'), (P2, 2, '小批量：每步 2 条'), (P1, 1, 'SGD：每步 1 条'))):
    a = Ax(40, 34 + k * 126, 424, 78, 0, 16, 0, 4.2); b_ += text(40, a.y0 - 10, lab, 'fg', 16, weight=600)
    b_ += line(40, a.Y(0), 464, a.Y(0)) + line(40, a.Y(W1), 464, a.Y(W1), 'muted', 1.5, '3 3') + text(33, a.Y(0) + 5, '0', 'muted', 14, 'end') + text(33, a.Y(W1) + 5, '3.2', 'muted', 14, 'end')
    b_ += poly([(a.X(i * sz), a.Y(w)) for i, w in enumerate(p)], 'accent', 2) + ''.join(dot(a.X(i * sz), a.Y(w), 4) for i, w in enumerate(p))
    if k == 2: b_ += ''.join(text(a.X(v), a.Y(0) + 18, str(v), 'muted', 14, 'middle') for v in (0, 4, 8, 12, 16)) + text(464, a.Y(0) + 37, '看过的记录条数', 'muted', 15, 'end')
figs['fig8'] = fig(406, '全量、每批 2 条、每批 1 条三种做法里 w 随看过的记录条数的变化', b_, '图 8　纵轴是 <i>w</i>，灰色虚线是谷底 3.2，横轴是一共看过多少条记录。每个蓝点是一步。看同样多的记录，批量越小，走的步数越多，也抖得越厉害。')

# 图 9：只有 w 与 w、b 都有
a = Ax(44, 38, 420, 214, 0, 2.6, 0, 8); b_ = a.frame((0, 1, 2), (0, 2, 4, 6, 8), '前面的人数 ' + it('x'), '等待时间 ' + it('y') + '（min）')
b_ += line(a.X(0), a.Y(0), a.X(2.5), a.Y(8), 'accent', 2, '6 4') + line(a.X(0), a.Y(2), a.X(2.6), a.Y(7.2), 'accent', 2.8) + ''.join(dot(a.X(x), a.Y(y), 6, 'fg') for x, y in zip(XS, YS))
b_ += text(a.X(.1), a.Y(3.55), it('ŷ') + ' = 2' + it('x') + ' + 2', 'accent', 16) + text(a.X(.5) + 16, a.Y(1.6) + 14, it('ŷ') + ' = 3.2' + it('x'), 'accent', 16)
figs['fig9'] = fig(294, '只有 w 的直线必须过原点，加上 b 之后可以整条抬高', b_, '图 9　虚线是只有 <i>w</i> 时最好的直线，它被迫从 0 出发。实线多了一个 <i>b</i>，可以整条抬高，从四个点的正中间穿过去。')

# 图 10：等高线、两个斜率、梯度
LV = (1.25, 2, 5, 10, 18, 27, 40, 60)
m = Map('gd10', -2.3, 4.3, -1.5, 3.4); b_ = m.base(LV); o = m.P((0, 0)); s = (1.6, 1.0)
b_ += arrow(*o, *m.P((-s[0], -s[1])), 'muted', 2.5) + arrow(*o, *m.P((s[0], 0)), 'warn', 2, '5 4') + arrow(*o, *m.P((0, s[1])), 'warn', 2, '5 4') + arrow(*o, *m.P(s), 'warn', 3.5)
b_ += line(*m.P((s[0], 0)), *m.P(s), 'line', 1.5, '3 3') + line(*m.P((0, s[1])), *m.P(s), 'line', 1.5, '3 3')
b_ += ht(m.X(.8), m.Y(0) + 20, it('w') + ' 加 1.6', 'warn', 16, 'middle') + ht(m.X(0) - 8, m.Y(.62), it('b') + ' 加 1', 'warn', 16, 'end') + ht(m.X(1.0), m.Y(1.02) - 4, '−∇' + it('L'), 'warn', 17, 'end', 600)
b_ += ht(m.X(-1.5) - 4, m.Y(-1.0) + 24, '∇' + it('L') + '（上坡）', 'muted', 16, 'middle') + dot(*o) + cross(*m.P(WB)) + ht(m.X(2) + 12, m.Y(2) - 8, '谷底 (2, 2)', 'fg', 16)
figs['fig10'] = fig(round(m.y0 + m.hd + 42), '从正上方看两个参数的损失地形，梯度是一支箭', b_, '图 10　从正上方看这片地形，横轴是 <i>w</i>，纵轴是 <i>b</i>，同一条灰线上损失一样大，越往里越低。蓝点是现在的位置 (0, 0)。两支虚线箭头是 <i>w</i>、<i>b</i> 各自该走的，合成一支就是橙色实线；灰色箭头是它的反方向，也就是梯度的方向。箭头的长度都已经乘过学习率 0.1。')

# 图 11：同样长的一步，朝八个方向
m = Map('gd11', -1.75, 1.75, -1.3, 1.3); b_ = m.base((10, 14, 18, 22, 27, 33, 40, 48, 57), ticks=False); R = .78
b_ += ht(m.x0 + m.wd, m.y0 + m.hd + 20, '往右：' + it('w') + ' 变大', 'muted', 15, 'end') + ht(m.x0, m.y0 + m.hd + 20, '往上：' + it('b') + ' 变大', 'muted', 15)
gang = math.atan2(-G0[1], -G0[0])
for j in range(8):
    an = gang + j * math.pi / 4; c, sn = math.cos(an), math.sin(an); v = move(STEP * c, STEP * sn)[0]; best = j == 0
    b_ += arrow(*m.P((0, 0)), *m.P((R * c, R * sn)), 'warn' if best else 'muted', 4 if best else 2) + ht(m.X(1.03 * c), m.Y(1.0 * sn) + 5, '0' if abs(v) < 1e-9 else ('+' if v > 0 else '') + t_(v, 2), 'warn' if best else 'fg', 17, 'middle', 600 if best else None)
b_ += dot(*m.P((0, 0)))
figs['fig11'] = fig(round(m.y0 + m.hd + 30), '从同一点朝八个方向各走同样长的一步，损失变化不同', b_, '图 11　站在 (0, 0)，朝八个方向各走 0.1 那么长（箭头放大画了），数字是损失大约变多少。橙色是 −∇<i>L</i> 的方向，降得最多。标 0 的两支正好顺着灰色等高线。')

# 图 12：变化随角度
a = Ax(52, 40, 412, 210, 0, 360, -2.9, 2.2); f12 = lambda d: GN * STEP * math.cos(math.radians(d))
b_ = line(52, a.Y(0), 464, a.Y(0)) + line(52, 40, 52, 250) + ''.join(text(45, a.Y(v) + 5, ('+' if v > 0 else '') + t_(v), 'muted', 14, 'end') for v in (-2, -1, 0, 1, 2)) + a.curve(f12, clip=False)
for d in (0, 90, 180, 270, 360): b_ += text(a.X(d), 270, f'{d}°', 'muted', 14, 'middle')
b_ += text(464, 291, '这一步和 ∇' + it('L') + ' 的夹角 ' + it('θ'), 'muted', 15, 'end') + text(8, 20, '损失的变化', 'muted', 15)
b_ += dot(a.X(180), a.Y(f12(180)), 7, 'warn') + text(a.X(180), a.Y(f12(180)) + 25, '正对着下坡：−1.89', 'warn', 16, 'middle', 600) + ''.join(dot(a.X(d), a.Y(f12(d)), 5, 'muted') for d in (0, 90, 270, 360))
b_ += text(a.X(90) + 10, a.Y(0) - 10, '顺着等高线：0', 'fg', 15)
figs['fig12'] = fig(298, '同样长的一步，损失变化随方向与梯度夹角变化，是一条余弦曲线', b_, '图 12　把方向转一整圈。损失的变化是一条余弦曲线：0° 正对上坡，涨得最多；180° 正对下坡，降得最多。')

# 图 13：窄谷
m = Map('gd13', -1.6, 5.4, -.5, 4.3); b_ = m.base(LV); far = GD0[:61]
b_ += m.path(far, r=2.6) + ''.join(dot(*m.P(q), 5) for q in GD0[:4]) + cross(*m.P(WB), 7, 'fg', 2)
b_ += ht(m.X(0) + 4, m.Y(0) + 22, '出发 (0, 0)', 'accent', 16, 'middle') + ht(m.X(1.6) + 12, m.Y(1.0) + 12, '第 1 步', 'accent', 16) + ht(m.X(2.35) + 10, m.Y(1.38) + 6, '第 3 步', 'accent', 16) + ht(m.X(2) + 14, m.Y(2) + 1, '谷底', 'fg', 16)
figs['fig13'] = fig(round(m.y0 + m.hd + 42), '从零点出发，三步冲到谷底线，然后沿谷底慢慢挪', b_, '图 13　从 (0, 0) 出发走 60 步，每个蓝点是一步。头三步就冲进了谷里，剩下 57 步挤在一起，沿着又长又平的谷底往十字那里挪，还没到。')

# 图 14：学习率加大到 0.28，在谷壁之间来回弹
m = Map('gd14', -1.3, 5.7, -.5, 4.1); b_ = m.base(LV); q = GDB[:9]
for i in range(1, len(q)): b_ += arrow(*m.P(q[i - 1]), *m.P(q[i]), 'accent', 1.8, head=9)
b_ += ''.join(dot(*m.P(v), 4.5) for v in q) + cross(*m.P(WB), 7, 'fg', 2) + ht(m.X(0) + 4, m.Y(0) + 22, '出发 (0, 0)', 'accent', 16, 'middle') + ht(m.X(q[1][0]) - 4, m.Y(q[1][1]) - 14, '第 1 步', 'accent', 16, 'middle') + ht(m.X(q[2][0]) - 10, m.Y(q[2][1]) - 10, '第 2 步', 'accent', 16, 'end') + ht(m.X(2) - 12, m.Y(2) - 8, '谷底', 'fg', 16, 'end')
figs['fig14'] = fig(round(m.y0 + m.hd + 42), '学习率 0.28 时在两边谷壁之间来回弹', b_, '图 14　还是从 (0, 0) 出发，学习率换成 0.28，走 8 步。每一步都横跨山谷落到对面的谷壁上，沿着谷底的方向却只挪了一点点。')

# 图 15：速度怎么攒
b_ = ''
for k, (gs, lab) in enumerate(((lambda i: 1, '梯度一直是 1'), (lambda i: (-1) ** i, '梯度在 1 和 −1 之间来回'))):
    x0 = 12 + k * 240; u = 0; base = 170 if k == 0 else 170; sc = 22; b_ += text(x0, 20, lab, 'fg', 16, weight=600) + line(x0, base, x0 + 216, base)
    for i in range(8):
        u = .9 * u + gs(i); x = x0 + 6 + i * 26; h = abs(u) * sc; b_ += rect(x, base - h if u >= 0 else base, 18, h, 'ok', rx=2)
        if (k == 0 and i in (0, 1, 7)) or (k == 1 and i in (0, 6, 7)): b_ += text(x + 9, (base - h - 7) if u >= 0 else (base + h + 18), t_(u, 2), 'fg', 14, 'middle')
    b_ += text(x0 + 216, base + 44, '第 1 到 8 步', 'muted', 14, 'end')
figs['fig15'] = fig(222, '梯度方向不变时速度越攒越大，方向来回变时互相抵消', b_, '图 15　绿柱是每一步的速度 <i>u</i>。左边方向不变，越攒越快；右边一正一负，攒不起来。')

# 图 16：三种走法的路线，三格并排
b_ = ''; n = 40
for k, (p, c, lab) in enumerate(((GD5, 'accent', '普通梯度下降'), (MO5, 'ok', 'Momentum'), (AD5, 'fg', 'Adam'))):
    m = Map(f'gd16{k}', -.75, 3.35, -.15, 5.55, 14 + k * 156, 32, 140); b_ += text(m.x0, 20, lab, c, 16, weight=600) + m.base(LV, ticks=False)
    b_ += m.path(p[:n + 1], c, 1.8, 2.4) + cross(*m.P(WB), 7, 'fg', 2) + dot(*m.P((0, 5)), 5, c) + text(m.x0, m.y0 + m.hd + 22, f'到 ({t_(p[n][0], 2)}, {t_(p[n][1], 2)})', 'fg', 15)
figs['fig16'] = fig(round(m.y0 + m.hd + 34), '三种走法从同一点出发走 40 步的路线', b_, '图 16　都从左上角的 (0, 5) 出发，学习率都是 0.1，各走 40 步，十字是谷底 (2, 2)。普通梯度下降走了不到一半；Momentum 冲过了谷底，正在折返；Adam 已经到谷底边上。')

# 图 17：离最低点还差多少，对数坐标
a = Ax(56, 36, 408, 210, 0, 240, -4, 0.3); b_ = line(56, 246, 464, 246) + line(56, 36, 56, 246) + text(8, 20, '损失比最低点高出多少', 'muted', 15)
for v, s in ((0, '1'), (-1, '0.1'), (-2, '0.01'), (-3, '0.001'), (-4, '0.0001')): b_ += text(50, a.Y(v) + 5, s, 'muted', 14, 'end') + (line(56, a.Y(v), 464, a.Y(v), 'muted' if v == -3 else 'line', 1.5 if v == -3 else 1, '4 4') if v > -4 else '')
for v in (0, 60, 120, 180, 240): b_ += text(a.X(v), 264, str(v), 'muted', 14, 'middle')
b_ += text(464, 284, '步数', 'muted', 15, 'end') + '<defs><clipPath id="gd17"><rect x="56" y="36" width="408" height="210"/></clipPath></defs>'
for p, c in ((GD5, 'accent'), (MO5, 'ok'), (AD5, 'fg')): b_ += poly([(a.X(i), a.Y(math.log10(max(L2(*q) - 1, 1e-9)))) for i, q in enumerate(p[:241])], c, 2, clip='gd17')
b_ += text(a.X(128), a.Y(-1.42), '普通梯度下降', 'accent', 16) + line(a.X(78), a.Y(-2.3), a.X(90), a.Y(-2.3), 'ok', 3) + text(a.X(94), a.Y(-2.3) + 5, 'Momentum', 'ok', 16) + line(a.X(78), a.Y(-2.72), a.X(90), a.Y(-2.72), 'fg', 3) + text(a.X(94), a.Y(-2.72) + 5, 'Adam', 'fg', 16)
figs['fig17'] = fig(292, '三种走法离最低损失还差多少，随步数变化', b_, f'图 17　纵轴每格差 10 倍。第一次碰到虚线 0.001，普通梯度下降要 {HIT["gd", 5]} 步，Momentum {HIT["mom", 5]} 步，Adam {HIT["adam", 5]} 步；后两条线碰到以后又翘起来一下，是冲过头再折返。')

# ———— 文中数字 ————
rows = lambda r: '\n'.join('| ' + ' | '.join(c) + ' |' for c in r)
N['t_err'] = rows([(str(i + 1), str(x), str(y), f'$1 \\times {x} = {x}$', f'${x} - {y} = {x - y}$', f'${(x - y) ** 2}$') for i, (x, y) in enumerate(zip(XS, YS))])
N['t_curve'] = rows([['损失 $L$'] + [f'${num(L1(w))}$' for w in range(6)]])
N['t_delta'] = rows([(f'${num(d)}$', f'${num(L1(1 + d), 7)}$', f'${num(L1(1 + d) - L1(1), 7)}$', f'${num((L1(1 + d) - L1(1)) / d, 4)}$') for d in (1, .1, .01, .001)])
N['t_vote'] = rows([(str(i + 1), str(x), f'${x - y}$', f'$2 \\times ({x - y}) \\times {x} = {2 * (x - y) * x}$') for i, (x, y) in enumerate(zip(XS, YS))])
N['t_path'] = rows([(str(i), f'${num(PATH[i])}$', f'${num(L1(PATH[i]), 4)}$', f'$5 \\times {num(PATH[i])} - 16 = {num(S1(PATH[i]))}$', f'$-0.1 \\times ({num(S1(PATH[i]))}) = +{num(-ETA * S1(PATH[i]))}$') for i in range(5)] + [('5', f'${num(PATH[5])}$', f'${num(L1(PATH[5]), 4)}$', '', '')])
RES = {.02: '太慢', .1: '合适', .2: '一步到位', .3: '来回跳，越跳越近', .4: '在 0 和 6.4 之间来回，永远停不下', .44: '越跳越远（发散）'}
N['t_eta'] = rows([(f'${num(e)}$', f'${num(1 - A * e)}$', '、'.join(f'${num(w, 2)}$' for w in descend(e, n=4)[1:]), r) for e, r in RES.items()])
N['wr'] = num(WR[-1], 2); N['wl'] = num(WL[-1], 2); N['fr'] = num(F2(WR[-1]), 2); N['fl'] = num(F2(WL[-1]), 2)
for v in (WR, WL): assert abs(D2(v[-1])) < 1e-6
N['steps02'] = str(math.ceil(math.log(.01) / math.log(.9))); N['steps10'] = str(math.ceil(math.log(.01) / math.log(.5)))
v0 = each1(0); N['pairs'] = '、'.join(f'${num((v0[i] + v0[j]) / 2)}$' for i, j in PAIRS); assert close(mean([(v0[i] + v0[j]) / 2 for i, j in PAIRS]), -16)
assert close(P2[1], 1.5) and close(P2[2], 2.45)
p1 = P1; r_ = []
for k in range(4):
    x, y, w = XS[k], YS[k], p1[k]; r_.append((str(k + 1), f'${num(w, 4)}$', f'$2 \\times ({num(w * x, 4)} - {y}) \\times {x} = {num(each1(w)[k], 4)}$', f'${num(p1[k + 1], 4)}$'))
N['t_sgd'] = rows(r_); N['sgd4'] = num(p1[4], 2); N['sgd_lo'] = num(min(p1[4:]), 2); N['sgd_hi'] = num(max(p1[4:]), 2)
N['orb1'] = f'{num(ORB[.1][0], 2, False)} 到 {num(ORB[.1][1], 2, False)}'; N['orb2'] = f'{num(ORB[.02][0], 2, False)} 到 {num(ORB[.02][1], 2, False)}'
v32 = each1(W1); assert close(sum(v32), 0); N['v32'] = '、'.join(f'${num(v, 2)}$' for v in v32)
e0 = err(0, 0); N['t_g0'] = rows([(str(i + 1), str(x), f'${num(e)}$', f'${num(2 * e * x)}$', f'${num(2 * e)}$') for i, (x, e) in enumerate(zip(XS, e0))] + [('平均', '', '', f'${num(G0[0])}$', f'${num(G0[1])}$')])
N['gn'] = num(GN, 2); N['t_dir'] = rows([(lab, f'$({num(STEP * c, 4)},\\ {num(STEP * s_, 4)})$', f'${num(move(STEP * c, STEP * s_)[0])}$', f'${num(move(STEP * c, STEP * s_)[1])}$') for lab, (c, s_) in DIRS]); N['best'] = num(GN * STEP, 2)
r_ = []
for i in range(5):
    q = GD0[i]; g = grad(*q); r_.append((str(i), f'$({num(q[0])},\\ {num(q[1])})$', f'${num(L2(*q), 3)}$', f'$({num(g[0])},\\ {num(g[1])})$'))
N['t_gd0'] = rows(r_)
for k, v in HIT.items(): N[f'hit_{k[0]}{k[1]}'] = str(v)
N['hit_gd28'] = str(hit(opt('gd', (0, 5), 600, .28)[0])); N['b1w'], N['b1b'], N['b2w'], N['b2b'] = (num(v, 2) for v in GDB[1] + GDB[2]); N['b1l'] = num(L2(*GDB[1]), 1); N['b2l'] = num(L2(*GDB[2]), 1); N['mulb'] = num(1 - .28 * 6.85, 2); N['hit_b'] = str(hit(GDB)); N['rest'] = str(HIT['gd', 0] - 3); N['l3'] = num(L2(*GD0[3]), 2)
UP, FLAT = L2(3.5, 3) - 1, L2(3, .5) - 1; assert close(UP, 11.125) and close(FLAT, .25)
N['ratio'] = num(UP / FLAT, 1); AUP, AFL = 2 * UP / 3.25, 2 * FLAT / 3.25; N['aup'] = num(AUP, 2); N['afl'] = num(AFL, 2, False); N['lim2'] = num(2 / AUP, 2); N['keep'] = num(1 - .1 * AFL, 3); N['n10'] = str(int(round(math.log(.1) / math.log(1 - .1 * AFL), -1)))
N['lam1'] = num(LAM[0], 2); N['lam2'] = num(LAM[1], 2)
r_ = []
for i in range(3):
    g, u, q, qg = MLOG[i]['g'], MLOG[i]['u'], MO5[i + 1], GD5[i + 1]
    r_.append((str(i + 1), f'$({num(g[0])},\\ {num(g[1])})$', f'$({num(u[0])},\\ {num(u[1])})$', f'$({num(q[0])},\\ {num(q[1])})$')); N[f'gd5_{i + 1}'] = f'$({num(qg[0])},\\ {num(qg[1])})$'
N['t_mom'] = rows(r_)
a1, a2 = ALOG[0], ALOG[1]
def adam_row(sym, k, j): return f'${num(a1[k][j], 6)}$', f'${num(a2[k][j], 6)}$'
N.update({'m2w': num(a2['m'][0]), 'v2w': num(a2['v'][0], 6), 'mh2w': num(a2['mh'][0], 4), 'vh2w': num(a2['vh'][0], 4), 'rt2w': num(math.sqrt(round(a2['vh'][0], 4)), 4), 'r2w': num(a2['d'][0], 4), 'w2': num(AD5[2][0], 4),
          'm2b': num(a2['m'][1]), 'v2b': num(a2['v'][1], 6), 'mh2b': num(a2['mh'][1], 4), 'vh2b': num(a2['vh'][1], 5), 'rt2b': num(math.sqrt(round(a2['vh'][1], 5)), 4), 'r2b': num(a2['d'][1], 4), 'b2': num(AD5[2][1], 4)})
assert close(AD5[1][0], .1, 1e-6) and AD5[1][1] == 5 and all(close(a, b, 1e-6) for a, b in zip(a2['g'], (-.5, .3)))
assert close(1 - .999 ** 2, .001999, 1e-12)
N['l40'] = num(L2(*GD5[40]), 2); N['nocorr'] = num(.1 / math.sqrt(.001), 2)
xs_ = [q[0] for q in MO5[:60]]; N['mom_over'] = num(max(xs_), 2)

# ———— 输出 ————
toy = dict(x=XS, y=YS, eta=ETA, w1=W1, lmin1=LMIN1, a=A, wb=WB, path=[round(v, 6) for v in PATH], hits={f'{k[0]}{k[1]}': v for k, v in HIT.items()})
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/gradient-descent/index.html'; lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab: LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
else: print('!! 实验页里没有 /*TOY*/ 占位')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([a-zA-Z0-9_]+)\}\}', src))
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/gradient-descent.md').write_text(src, encoding='utf-8')
print({k: v for k, v in N.items() if not k.startswith('t_')}); print('没用到的数：', sorted(set(N) - used)); print('图', len(figs), '没用到的图', [k for k in figs if '{{' + k + '}}' not in (HERE / 'article.src.md').read_text(encoding='utf-8')])
