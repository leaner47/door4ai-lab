"""反向传播一讲的贯穿算例：文章分镜图、文中数字与实验页的默认值共用这组数。
运行：python3 labs-src/backpropagation/toy.py（只用标准库）
  → 生成 src/content/blog/backpropagation.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/backpropagation/toy.json，并填进 public/labs/backpropagation/index.html 里 /*TOY*/…/*END*/ 之间的常量
两组数：小算式 y = (a·b + c)²（a=2, b=3, c=1，实验 00）；2→3→1 的小网络（实验 02、05）。
全部用分数（Fraction）精确计算，打印时才取小数，所以图、表、正文不会有舍入不一致。
"""
import json, math, pathlib, re
from fractions import Fraction as F
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 小算式 ————
A, B, C0 = F(2), F(3), F(1)
def expr(a=A, b=B, c=C0): u = a*b; v = u + c; return dict(a=a, b=b, c=c, u=u, v=v, y=v*v)
E0 = expr()
EG = dict(y=F(1), v=2*E0['v']); EG['u'] = EG['v']*1; EG['c'] = EG['v']*1; EG['a'] = EG['u']*B; EG['b'] = EG['u']*A

# ———— 小网络 2 → 3 → 1，单个样本（参数随手取的，示意） ————
D = lambda s: F(s)
W1 = [[D('0.5'), D('-0.3')], [D('-0.2'), D('0.4')], [D('0.1'), D('0.1')]]; B1 = [D('0.2'), D('0'), D('-0.5')]
W2 = [D('0.8'), D('-0.5'), D('0.3')]; B2 = D('0.1'); X = [D('1'), D('2')]; Y = D('1')
relu = lambda z: z if z > 0 else F(0)
def forward(W1=W1, B1=B1, W2=W2, B2=B2, x=X, y=Y):
    z = [W1[i][0]*x[0] + W1[i][1]*x[1] + B1[i] for i in range(3)]; h = [relu(v) for v in z]
    yh = sum(W2[i]*h[i] for i in range(3)) + B2
    return dict(z=z, h=h, yh=yh, L=(yh - y)**2 / 2)
P0 = forward()
def backward(W1=W1, B1=B1, W2=W2, B2=B2, x=X, y=Y):
    p = forward(W1, B1, W2, B2, x, y); d = p['yh'] - y
    gW2 = [d*h for h in p['h']]; gh = [d*w for w in W2]; gz = [g if z > 0 else F(0) for g, z in zip(gh, p['z'])]
    gW1 = [[g*xj for xj in x] for g in gz]; gx = [sum(W1[i][j]*gz[i] for i in range(3)) for j in range(2)]
    return dict(d=d, W2=gW2, B2=d, h=gh, z=gz, W1=gW1, B1=gz, x=gx)
G0 = backward()

def params(): return [('w', i, j) for i in range(3) for j in range(2)] + [('b', i) for i in range(3)] + [('v', i) for i in range(3)] + [('c',)]
def bumped(k, h):
    w1, b1, w2, b2 = [r[:] for r in W1], B1[:], W2[:], B2
    if k[0] == 'w': w1[k[1]][k[2]] += h
    elif k[0] == 'b': b1[k[1]] += h
    elif k[0] == 'v': w2[k[1]] += h
    else: b2 += h
    return w1, b1, w2, b2
def value(k): return {'w': lambda: W1[k[1]][k[2]], 'b': lambda: B1[k[1]], 'v': lambda: W2[k[1]], 'c': lambda: B2}[k[0]]()
def grad(k): return {'w': lambda: G0['W1'][k[1]][k[2]], 'b': lambda: G0['B1'][k[1]], 'v': lambda: G0['W2'][k[1]], 'c': lambda: G0['B2']}[k[0]]()
def texname(k):
    if k[0] == 'w': return f'w^{{(1)}}_{{{k[1]+1}{k[2]+1}}}'
    return {'b': lambda: f'b^{{(1)}}_{{{k[1]+1}}}', 'v': lambda: f'w^{{(2)}}_{{{k[1]+1}}}', 'c': lambda: 'b^{(2)}'}[k[0]]()
HN = F(1, 1000)
NUM = {k: (forward(*bumped(k, HN))['L'] - P0['L']) / HN for k in params()}
assert len(params()) == 13 and all(abs(NUM[k] - grad(k)) < F(1, 100) for k in params())

# 拿梯度走一步
ETA = F(1, 10)
NW1 = [[W1[i][j] - ETA*G0['W1'][i][j] for j in range(2)] for i in range(3)]; NB1 = [B1[i] - ETA*G0['B1'][i] for i in range(3)]
NW2 = [W2[i] - ETA*G0['W2'][i] for i in range(3)]; NB2 = B2 - ETA*G0['B2']
P1 = forward(NW1, NB1, NW2, NB2)
# 「停一下」：b3 从 −0.5 改成 0
QB = [B1[0], B1[1], F(0)]; QP = forward(B1=QB); QG = backward(B1=QB)

# ———— 数字格式 ————
def dec(v, k=6, minus='-'):
    """最多 k 位小数，去掉末尾的 0；负号默认用 -（放进 KaTeX），图和表里换成 −。"""
    v = F(v); s = f'{float(v):.{k}f}'
    if '.' in s: s = s.rstrip('0').rstrip('.')
    if s in ('-0', ''): s = '0'
    return s.replace('-', minus)
m = lambda v, k=6: dec(v, k, '−')
sg = lambda v, k=6: ('+' if v >= 0 else '−') + dec(abs(F(v)), k)
par = lambda v, k=6: f'({dec(v, k)})' if v < 0 else dec(v, k)         # 负数加括号，用在乘号后面
N = {}
# 小算式：挪一点点
for nm, h in (('1', F(1, 100)), ('2', F(1, 1000)), ('3', F(1, 10000))):
    e = expr(a=A + h); N['ea'+nm] = dec(e['a'], 8); N['eu'+nm] = dec(e['u'], 8); N['ev'+nm] = dec(e['v'], 8); N['ey'+nm] = dec(e['y'], 8)
    N['ed'+nm] = dec(e['y'] - E0['y'], 8); N['er'+nm] = dec((e['y'] - E0['y'])/h, 8)
for k in 'bc':
    e = expr(**{k: E0[k] + F(1, 100)}); N['n'+k+'y'] = dec(e['y'], 8); N['n'+k+'v'] = dec(e['v'], 8); N['n'+k+'d'] = dec(e['y'] - E0['y'], 8); N['n'+k+'r'] = dec((e['y'] - E0['y'])*100, 8)
for k in 'abcuvy': N['g'+k] = dec(EG[k])
# 网络前向与反向
for i in range(3):
    N[f'z{i+1}'] = dec(P0['z'][i]); N[f'h{i+1}'] = dec(P0['h'][i]); N[f'gh{i+1}'] = dec(G0['h'][i]); N[f'gz{i+1}'] = dec(G0['z'][i])
    N[f'gv{i+1}'] = dec(G0['W2'][i])
    for j in range(2): N[f'gw{i+1}{j+1}'] = dec(G0['W1'][i][j])
N.update(yh=dec(P0['yh']), L=dec(P0['L']), d=dec(G0['d']), gx1=dec(G0['x'][0]), gx2=dec(G0['x'][1]), err2=dec(G0['d']**2))
# 挪 ŷ、挪 w2_2 核对
t = (P0['yh'] + F(1, 100) - Y)**2/2; N['Lyh'] = dec(t); N['dLyh'] = dec(t - P0['L']); N['rLyh'] = dec((t - P0['L'])*100)
q = forward(*bumped(('v', 1), F(1, 100))); N['v2yh'] = dec(q['yh']); N['v2L'] = dec(q['L'], 8); N['v2d'] = dec(q['L'] - P0['L'], 8); N['v2r'] = dec((q['L'] - P0['L'])*100, 8)
# 挪 x1：三条路
q = forward(x=[X[0] + F(1, 100), X[1]]); N['x1yh'] = dec(q['yh']); N['x1L'] = dec(q['L'], 8); N['x1d'] = dec(q['L'] - P0['L'], 8); N['x1r'] = dec((q['L'] - P0['L'])*100, 8)
for i in range(3):
    dz = W1[i][0]/100; N[f'fz{i+1}'] = ('+' if dz >= 0 else '') + dec(dz); N[f'fl{i+1}'] = dec(G0['z'][i]*dz); N[f'fc{i+1}'] = dec(G0['z'][i]*W1[i][0]); N[f'fc2{i+1}'] = dec(G0['z'][i]*W1[i][1])
for i in range(2): N[f'fy{i+1}'] = dec(W2[i]*W1[i][0]/100)            # z1、z2 是正数，h 跟着动；第三条路被 ReLU 截住
N['fysum'] = dec(sum(W2[i]*W1[i][0] for i in range(2))/100); assert F(N['fysum'])*G0['d'] == sum(G0['z'][i]*W1[i][0] for i in range(3))/100
N['flsum'] = dec(sum(G0['z'][i]*W1[i][0] for i in range(3))/100)
# 13 个梯度的表
N['gradtable'] = '\n'.join(f'| ${texname(k)}$ | ${dec(value(k))}$ | ${dec(grad(k))}$ | ${dec(NUM[k], 5)}$ |' for k in params())
# 走一步之后
for i in range(3):
    for j in range(2): N[f'nw{i+1}{j+1}'] = dec(NW1[i][j]); N[f'sw{i+1}{j+1}'] = dec(abs(ETA*G0['W1'][i][j]))
    N[f'sb{i+1}'] = dec(abs(ETA*G0['B1'][i])); N[f'sv{i+1}'] = dec(abs(ETA*G0['W2'][i]))
    N[f'nb{i+1}'] = dec(NB1[i]); N[f'nv{i+1}'] = dec(NW2[i]); N[f'nz{i+1}'] = dec(P1['z'][i]); N[f'nh{i+1}'] = dec(P1['h'][i])
    N[f'nt{i+1}'] = dec(NW2[i]*P1['h'][i], 4)
N.update(nc=dec(NB2), nyh=dec(P1['yh'], 4), nL=dec(P1['L'], 4), nerr=dec(P1['yh'] - Y, 4))
# 停一下：b3 = 0
N.update(qz3=dec(QP['z'][2]), qyh=dec(QP['yh']), qd=dec(QG['d']), qgh3=dec(QG['h'][2]), qw31=dec(QG['W1'][2][0]), qw32=dec(QG['W1'][2][1]), qv3=dec(QG['W2'][2]), qv3h=dec(QP['h'][2]*W2[2]))
# 代价：参数个数来自 Hugging Face 上各模型 safetensors 的登记（GPT-2 small 扣掉 12 个 1024×1024 的注意力遮罩）
GPT2 = 137022720 - 12*1024*1024; L8 = 8030261248; L70 = 70553706496
assert GPT2 == 124439808
MODELS = [('本讲的小网络', 13), ('GPT-2 small', GPT2), ('Llama-3-8B', L8), ('Llama-3-70B', L70)]
def tsec(s):
    if s < 60: return f'{s:.3g} s'
    if s < 86400: return f'{s/3600:.1f} h'
    if s < 86400*365.25: return f'{s/86400:.0f} 天' if s > 864000 else f'{s/86400:.1f} 天'
    return f'{s/86400/365.25:.1f} 年'
def sci(v):
    e = int(math.floor(math.log10(v))); return f'{v/10**e:.2f} \\times 10^{{{e}}}'
N['t8'] = tsec(2*L8/1000); N['n8raw'] = f'{L8:,}'; N['n8x2'] = sci(2*L8); N['t70'] = tsec(2*L70/1000)
N['p60'] = sci(0.3**60).replace('.00', ''); N['r60'] = f'{0.91**30:.3f}'

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 整讲配色：前向的值 = accent 蓝；局部导数 = ok 绿；反向传来的梯度 = warn 橙；还没轮到的 = muted / line 灰
def C(v, op=None): return f'style="fill:var(--{v}){f";opacity:{op}" if op else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
CW = {'.': .25, ' ': .25, '(': .33, ')': .33, '−': .56, '×': .56, '+': .56, '=': .56, '∂': .5, '/': .28}
def width(s, size):
    s = s if isinstance(s, str) else ''.join(t for t, _ in s)
    return size*sum(CW.get(ch, 1 if ord(ch) > 0x2e80 else .52) for ch in s)
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, halo=False, plate=False):
    """s 可以是字符串，或 [(文字, 样式)] 列表：i = 斜体变量，s = 下标，p = 上标，'' = 正体。halo = 用页面底色描边；plate = 字下面垫一块页面底色，把穿过去的线挡断。"""
    extra = f' font-weight="{weight}"' if weight else ''
    if isinstance(s, str): inner = esc(s)
    else:
        inner = ''; off = 0
        for t, k in s:
            want = {'s': 4, 'p': -6}.get(k, 0); dy = f' dy="{want - off}"' if want != off else ''; off = want
            st = ' font-style="italic"' if k == 'i' else (f' font-size="{size*0.72:.1f}"' if k in ('s', 'p') else '')
            inner += f'<tspan{dy}{st}>{esc(t)}</tspan>'
    sty = f'style="fill:var(--{col})' + (';stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke' if halo else '') + '"'
    w = width(s, size) + 6; x0 = x - 3 if anchor == 'start' else x - w/2 if anchor == 'middle' else x - w + 3
    back = f'<rect x="{x0:.1f}" y="{y - size*0.76:.1f}" width="{w:.1f}" height="{size*0.9:.1f}" style="fill:var(--bg)"/>' if plate else ''
    return back + f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {sty}>{inner}</text>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.5):
    ang = math.atan2(y2-y1, x2-x1); L = 10 if w >= 2 else 8; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="stroke:var(--{col});stroke-width:{sw};fill:var(--bg)"/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
def node(x, y, w, name, val=None, gr=None, new=None, h=32):
    """计算图的一个节点：框里是名字，上方蓝色是前向的值，下方橙色是反向传来的梯度。new：None / 'accent' / 'warn' 表示这张图刚亮起来。"""
    s = box(x - w/2, y - h/2, w, h, new or 'line', 2.6 if new else 1.6) + text(x, y + 5.5, name, 'fg', 16, 'middle')
    if val is not None: s += text(x, y - h/2 - 7, val, 'accent', 16, 'middle', 600 if new == 'accent' else None, halo=True)
    if gr is not None: s += text(x, y + h/2 + 19, gr, 'warn', 16, 'middle', 600 if new == 'warn' else None, halo=True)
    return s
figs = {}
i_ = lambda s: (s, 'i')
KEY = lambda y, items: ''.join(rect(x, y - 9, 16, 4, col, 2) + text(x + 22, y, t, 'muted', 15) for x, col, t in items)

# 图 1：两段放大
u_ = 8.0; b = ''
rows = [('a', '0.01', 1, 'accent'), ('v', '0.03', 3, 'accent'), ('y', '0.42', 42, 'accent')]
for k, (nm, s, n, col) in enumerate(rows):
    y = 16 + k*74
    b += text(14, y + 21, [i_(nm), (' 动了', '')], 'fg') + rect(92, y, n*u_, 30, col, 3) + text(92 + n*u_ + 8 if n < 20 else 92 + n*u_ - 8, y + 21, s, 'accent' if n < 20 else 'bg', 16, 'start' if n < 20 else 'end', 600)
    if k < 2: b += arrow(98, y + 35, 98, y + 69, 'ok', 2.5) + text(112, y + 58, f'× {(3, 14)[k]}', 'ok', 16, 'start', 600)
figs['fig1'] = fig(480, 210, 'a 动 0.01，v 动 0.03，y 动 0.42，两段放大倍数是 3 和 14', b,
                   '图 1　蓝条是每个量动了多少，按真实比例画。<i>a</i> 动一点点，经过第一段放大 3 倍，再经过第二段放大 14 倍，<i>y</i> 动的一共是 <i>a</i> 的 42 倍。')

# 图 2–5：小算式的计算图
SP = dict(a=(46, 62, 40), b=(46, 172, 40), u=(176, 117, 76), c=(176, 216, 40), v=(306, 166, 80), y=(432, 166, 72))
SN = dict(a=[i_('a')], b=[i_('b')], c=[i_('c')], u=[i_('u'), (' = ', ''), i_('ab')], v=[i_('v'), (' = ', ''), i_('u'), (' + ', ''), i_('c')], y=[i_('y'), (' = ', ''), i_('v'), ('2', 'p')])
SE = [('a', 'u', B), ('b', 'u', A), ('u', 'v', F(1)), ('c', 'v', F(1)), ('v', 'y', 2*E0['v'])]
SL = {('a', 'u'): (116, 72, 'start'), ('b', 'u'): (116, 168, 'start'), ('u', 'v'): (243, 128, 'start'), ('c', 'v'): (236, 208, 'start'), ('v', 'y'): (371, 156, 'middle')}
def small(done, new, grads, vals=True, locs=True):
    """done：已经往回走过的边；new：这张图刚亮的节点；grads：已有梯度的节点。"""
    s = ''
    for p, q, d in SE:
        (x1, y1, w1), (x2, y2, w2) = SP[p], SP[q]; a_, b_ = (x1 + w1/2 + 1, y1), (x2 - w2/2 - 1, y2)
        hot = (p, q) in done
        s += arrow(*b_, *a_, 'warn', 3 if p in new else 2) if hot else arrow(*a_, *b_, 'line', 2)
    for p, q, d in SE:
        x, y, an = SL[(p, q)]
        if locs is True or (p, q) in locs: s += text(x, y, f'×{m(d)}', 'ok', 16, an, 600, halo=True)
    for k, (x, y, w) in SP.items():
        g = [('∂', ''), i_('y'), ('/∂', ''), i_(k), (f' = {m(EG[k])}', '')] if k in grads else None
        s += node(x, y, w, SN[k], m(E0[k]) if vals else None, g, new.get(k))
    return s
all_new = {k: 'accent' for k in ('u', 'v', 'y')}
figs['fig2'] = fig(480, 262, 'y = (ab+c) 的平方的计算图：前向的值和每条边的局部导数', small([], all_new, []),
                   '图 2　前向：从左往右算出每个节点的值（蓝色，在框的上方）。每条线上的绿色数字是局部导数，也就是这一步的放大倍数。')
E = [(p, q) for p, q, _ in SE]
figs['fig3'] = fig(480, 262, '反向第一站：从 y 走到 v，梯度 14', small([('v', 'y')], {'v': 'warn'}, ['y', 'v']),
                   '图 3　反向第一站。从 <i>y</i> 出发，手里是 1；沿着橙色箭头退到 <i>v</i>，乘上绿色的 14。橙色数字写在框的下方。')
figs['fig4'] = fig(480, 262, '反向第二站：从 v 走到 u 和 c，梯度都是 14', small([('v', 'y'), ('u', 'v'), ('c', 'v')], {'u': 'warn', 'c': 'warn'}, ['y', 'v', 'u', 'c']),
                   '图 4　反向第二站。从 <i>v</i> 退到 <i>u</i> 和 <i>c</i>，两条线上都是 ×1，14 原样交过去。')
figs['fig5'] = fig(480, 262, '反向第三站：从 u 走到 a 和 b，梯度 42 和 28', small(E, {'a': 'warn', 'b': 'warn'}, list('yvucab')),
                   '图 5　反向第三站。从 <i>u</i> 退到 <i>a</i> 乘 3，退到 <i>b</i> 乘 2。左边三个数的梯度到齐了。')

# 图 6 起：小网络。五列：x、z、h、ŷ、L
RY = (62, 152, 242); CX = dict(x=28, z=160, h=234, y=348, L=450); BW = 40; NH = 292
pos = {'x1': (CX['x'], 107), 'x2': (CX['x'], 197), **{f'z{i+1}': (CX['z'], RY[i]) for i in range(3)}, **{f'h{i+1}': (CX['h'], RY[i]) for i in range(3)}, 'yh': (CX['y'], 152), 'L': (CX['L'], 152)}
VAL = {'x1': X[0], 'x2': X[1], **{f'z{i+1}': P0['z'][i] for i in range(3)}, **{f'h{i+1}': P0['h'][i] for i in range(3)}, 'yh': P0['yh'], 'L': P0['L']}
GRD = {'x1': G0['x'][0], 'x2': G0['x'][1], **{f'z{i+1}': G0['z'][i] for i in range(3)}, **{f'h{i+1}': G0['h'][i] for i in range(3)}, 'yh': G0['d'], 'L': F(1)}
nm = {k: ([i_('ŷ')] if k == 'yh' else [i_('L')] if k == 'L' else [i_(k[0]), (k[1], 's')]) for k in pos}
EDG = [(f'x{j+1}', f'z{i+1}') for i in range(3) for j in range(2)] + [(f'z{i+1}', f'h{i+1}') for i in range(3)] + [(f'h{i+1}', 'yh') for i in range(3)] + [('yh', 'L')]
# 标注位置：每条边一个，手工挑在空处
LP = {('z1', 'h1'): (198, 55, 'middle'), ('z2', 'h2'): (198, 145, 'middle'), ('z3', 'h3'): (198, 235, 'middle'),
      ('h1', 'yh'): (299, 99, 'start'), ('h2', 'yh'): (283, 145, 'middle'), ('h3', 'yh'): (300, 214, 'start'), ('yh', 'L'): (398, 144, 'middle')}
for (p, q) in EDG[:6]:                                           # x → z：六个标注竖着排在 z 的左边，压在各自的线上
    (x1, y1), (x2, y2) = pos[p], pos[q]; t = 0.70; LP[(p, q)] = (x1 + BW/2 + t*(x2 - x1 - BW), y1 + t*(y2 - y1) + 5, 'middle')
pm = lambda v: f'×{m(v)}' if v >= 0 else f'×({m(v)})'
def net(vals, new=None, grads=(), back=(), labels=None, lcol='ok', extra='', off=0):
    """vals / grads：已经亮起的节点；back：往回走过的边（橙色反向箭头）；labels：{边: 文字}。"""
    s = ''; new = new or {}
    for e in EDG:
        (x1, y1), (x2, y2) = pos[e[0]], pos[e[1]]; a_, b_ = (x1 + BW/2 + 1, y1), (x2 - BW/2 - 1, y2)
        lit = e[1] in vals and e[1] in new and new[e[1]] == 'accent'
        s += arrow(*b_, *a_, 'warn', 2.6 if e[0] in new else 1.8) if e in back else arrow(*a_, *b_, 'accent' if lit else 'line', 2 if lit else 1.6)
    for e, t in (labels or {}).items():
        x, y, an = LP[e]; s += text(x, y, t, lcol, 15 if e[0][0] == 'x' or len(t) > 6 else 16, an, 600, plate=e[0][0] == 'x')
    for k, (x, y) in pos.items():
        s += node(x, y, BW, nm[k], m(VAL[k]) if k in vals else None, m(GRD[k]) if k in grads else None, new.get(k))
    return s + extra
W1L = {(f'x{j+1}', f'z{i+1}'): m(W1[i][j]) for i in range(3) for j in range(2)}
xs, zs, hs = ['x1', 'x2'], ['z1', 'z2', 'z3'], ['h1', 'h2', 'h3']
ew1, ere, ew2, eL = EDG[:6], EDG[6:9], EDG[9:12], [EDG[12]]
allv = xs + zs + hs + ['yh', 'L']
bias = ''.join(text(CX['z'], RY[i] + 35, sg(B1[i]) if B1[i] else '+0', 'fg', 16, 'middle', halo=True) for i in range(3))
figs['fig6'] = fig(480, NH, '前向第一步：由 x、权重和偏置算出三个 z', net(xs + zs, {k: 'accent' for k in zs}, labels=W1L, lcol='fg', extra=bias),
                   '图 6　前向第一步，算 <i>z</i>。每个 <i>z</i> 左边的两个数是权重，上面的乘 <i>x</i><sub>1</sub>，下面的乘 <i>x</i><sub>2</sub>；<i>z</i> 下面的数是偏置。')
L7 = {(f'h{i+1}', 'yh'): m(W2[i]) for i in range(3)}
figs['fig7'] = fig(480, NH, '前向第二步：过 ReLU 得到 h，再算出 ŷ 和损失 L', net(allv, {k: 'accent' for k in hs + ['yh', 'L']}, labels=L7, lcol='fg', extra=text(CX['y'], 152 + 35, '+0.1', 'fg', 16, 'middle', halo=True)),
                   '图 7　前向第二步。<i>z</i><sub>3</sub> 是负数，过 ReLU 变成 0；三个 <i>h</i> 按权重合成 <i>ŷ</i>，再算出损失 <i>L</i>。')
figs['fig8'] = fig(480, NH, '反向第一站：从 L 到 ŷ，梯度 -1.12', net(allv, {'yh': 'warn'}, ['L', 'yh'], eL, {eL[0]: pm(G0['d'])}),
                   '图 8　反向第一站。从 <i>L</i> 出发，手里是 1，退到 <i>ŷ</i> 乘 −1.12。')

# 图 9 / 12 / 13：放大一层，左端的值 × 右端的梯度
def zoom(left, right, lvals, rgr, labels, H, extra='', lgr=None, back=True, lnew=None, rnames=None, lnames=None, plate=False):
    """left/right：[(名字, y)]；labels：{(左, 右): (文字列表或字符串, x, y, 锚点)}"""
    xl, xr = 60, 408; s = ''
    for (l, r), v in labels.items():
        (yl, yr) = dict(left)[l], dict(right)[r]; hot = v[4] if len(v) > 4 else 'warn'
        s += arrow(xr - 23, yr, xl + 23, yl, hot, 2.4 if hot == 'warn' else 1.6)
    for (l, r), v in labels.items(): s += text(v[1], v[2], v[0], 'warn', 16, v[3], 600, plate=plate)
    for k, y in left: s += node(xl, y, 44, lnames[k] if lnames else nm[k], lvals.get(k), (lgr or {}).get(k), (lnew or {}).get(k))
    for k, y in right: s += node(xr, y, 44, rnames[k] if rnames else nm[k], None, rgr.get(k))
    return s + extra
left = [('h1', 46), ('h2', 136), ('h3', 226)]
lab = {('h1', 'yh'): (f'{m(P0["h"][0])} × (−1.12) = {m(G0["W2"][0])}', 236, 62, 'middle'), ('h2', 'yh'): (f'{m(P0["h"][1])} × (−1.12) = {m(G0["W2"][1])}', 206, 125, 'middle'), ('h3', 'yh'): (f'0 × (−1.12) = 0', 236, 217, 'middle')}
figs['fig9'] = fig(480, 262, '输出层三个权重的梯度：左端的 h 乘右端的 -1.12', zoom(left, [('yh', 136)], {k: m(VAL[k]) for k in hs}, {'yh': m(G0['d'])}, lab, 262),
                   '图 9　只看输出层。每条线是一个权重，线上的橙色数字是这个权重的梯度 = 左端的蓝色值 × 右端的橙色梯度。')
figs['fig10'] = fig(480, NH, '反向传到 h：每个 h 的梯度是 -1.12 乘上它的权重', net(allv, {k: 'warn' for k in hs}, ['L', 'yh'] + hs, eL + ew2, {(f'h{i+1}', 'yh'): pm(W2[i]) for i in range(3)}),
                    '图 10　梯度从 <i>ŷ</i> 退到三个 <i>h</i>，各自乘上那条线的权重。')
figs['fig11'] = fig(480, NH, '反向过 ReLU：前两个原样通过，第三个变成 0', net(allv, {k: 'warn' for k in zs}, ['L', 'yh'] + hs + zs, eL + ew2 + ere, {(f'z{i+1}', f'h{i+1}'): f'×{1 if P0["z"][i] > 0 else 0}' for i in range(3)}),
                    '图 11　退过 ReLU。前两个 <i>z</i> 是正数，乘 1，原样通过；第三个 <i>z</i> 是负数，乘 0，梯度到这里就断了。')
left, right = [('x1', 82), ('x2', 212)], [('z1', 46), ('z2', 146), ('z3', 246)]
g = G0['W1']
lab = {}
for i in range(3):
    for j in range(2):
        yl, yr = left[j][1], right[i][1]; lab[(f'x{j+1}', f'z{i+1}')] = (m(g[i][j]), 312, yr + (385 - 312)/302*(yl - yr) + 5.5, 'middle', 'warn' if g[i][j] else 'line')
figs['fig12'] = fig(480, 286, '第一层六个权重的梯度：左端的 x 乘右端的 z 的梯度', zoom(left, right, {k: m(VAL[k]) for k in xs}, {k: m(GRD[k]) for k in zs}, lab, 286, plate=True),
                    '图 12　只看第一层，读法和图 9 一样：线上的梯度 = 左端的蓝 × 右端的橙。连到 <i>z</i><sub>3</sub> 的两条全是 0。')
lab = {('x1', 'z1'): (f'{m(G0["z"][0])} × 0.5 = {N["fc1"].replace("-", "−")}', 236, 58, 'middle'), ('x1', 'z2'): (f'{m(G0["z"][1])} × (−0.2) = {N["fc2"].replace("-", "−")}', 250, 134, 'middle'), ('x1', 'z3'): ('0 × 0.1 = 0', 236, 236, 'middle')}
figs['fig13'] = fig(480, 286, 'x1 分到三条路，反向时三条路传回来的梯度相加', zoom([('x1', 146)], right, {'x1': m(X[0])}, {k: m(GRD[k]) for k in zs}, lab, 286, lgr={'x1': m(G0['x'][0])}, lnew={'x1': 'warn'}),
                    f'图 13　<i>x</i><sub>1</sub> 分头进了三个 <i>z</i>。反向时三条路各带回一份梯度，在 <i>x</i><sub>1</sub> 这里加起来：−0.448 − 0.112 + 0 = {m(G0["x"][0])}。')
figs['fig14'] = fig(480, NH, '前向和反向都走完：每个节点上方是值，下方是梯度', net(allv, {}, allv, EDG),
                    '图 14　走完一趟。每个节点上方的蓝色是前向的值，下方的橙色是 <i>L</i> 对它的梯度。实验 02 打开时就停在这一步。')

# 图 15：外积
b = ''; x0, y0, cw, ch = 178, 66, 128, 56
b += text(x0 + cw, 20, [i_('x'), ('（这一层的输入）', '')], 'accent', 16, 'middle')
b += text(20, y0 + ch + 6, [i_('δ'), ('（右端', '')], 'warn') + text(20, y0 + ch + 28, '的梯度）', 'warn')
for j in range(2): b += text(x0 + cw*(j + .5), 50, m(X[j]), 'accent', 18, 'middle', 600)
for i in range(2):
    b += text(x0 - 14, y0 + ch*(i + .5) + 6, m(G0['z'][i]), 'warn', 18, 'end', 600)
    for j in range(2):
        b += box(x0 + cw*j + 2, y0 + ch*i + 2, cw - 4, ch - 4, 'warn', 1.6) + text(x0 + cw*(j + .5), y0 + ch*(i + .5) + 6, m(G0['W1'][i][j]), 'warn', 18, 'middle', 600)
figs['fig15'] = fig(480, 192, '外积：左边一列是 δ，上边一行是 x，格子里是两者的乘积', b,
                    '图 15　左边竖着放 <i>δ</i>，上边横着放 <i>x</i>，每个格子 = 这一行的 <i>δ</i> × 这一列的 <i>x</i>。填满的 2 × 2 格子就是这四个权重的梯度。')

# 图 16：代价（对数横轴）
b = ''; x0, x1_, top = 118, 440, 14; X_ = lambda v: x0 + math.log10(v)/12*(x1_ - x0); H = 254
for e in range(0, 13, 3):
    b += line(X_(10**e), top, X_(10**e), H - 34, 'line', 1.2) + text(X_(10**e), H - 12, [('10', ''), (str(e), 'p')], 'muted', 16, 'middle')
for k, (n, cnt) in enumerate(MODELS[:3]):
    y = top + 8 + k*68
    b += text(x0 - 10, y + 27, ['小网络', 'GPT-2 small', 'Llama-3-8B'][k], 'fg', 16, 'end')
    v = 2*cnt; lab_ = '26 次' if k == 0 else [(f'{v/10**int(math.log10(v)):.1f} × 10', ''), (str(int(math.log10(v))), 'p'), (' 次', '')]
    b += rect(x0, y, X_(v) - x0, 20, 'accent', 3) + (text(X_(v) + 7, y + 15.5, lab_, 'accent', 16, 'start', 600, plate=True) if k == 0 else text(X_(v) - 8, y + 15.5, lab_, 'bg', 16, 'end', 600))
    b += rect(x0, y + 24, X_(3) - x0, 20, 'warn', 3) + text(X_(3) + 7, y + 39.5, '相当于 3 次', 'warn', 16, 'start', 600, plate=True)
figs['fig16'] = fig(480, H, '数值微分和反向传播需要的前向次数，对数坐标', b,
                    '图 16　求一遍全部梯度要多少次前向。横轴每一大格是 1000 倍。蓝色是数值微分（每个参数两次），橙色是反向传播。')

# ———— 写出 ————
fl = lambda v: float(v)
toy = dict(expr=dict(a=fl(A), b=fl(B), c=fl(C0)),
           net=dict(w11=fl(W1[0][0]), w12=fl(W1[0][1]), w21=fl(W1[1][0]), w22=fl(W1[1][1]), w31=fl(W1[2][0]), w32=fl(W1[2][1]), b1=fl(B1[0]), b2=fl(B1[1]), b3=fl(B1[2]),
                    v1=fl(W2[0]), v2=fl(W2[1]), v3=fl(W2[2]), c=fl(B2), x1=fl(X[0]), x2=fl(X[1]), y=fl(Y)),
           models=dict(gpt2=GPT2, l8=L8, l70=L70))
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
labp = ROOT / 'public/labs/backpropagation/index.html'; page = labp.read_text(encoding='utf-8')
page2, k = re.subn(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', page, flags=re.S)
if k: labp.write_text(page2, encoding='utf-8')
else: print('实验页里还没有 /*TOY*/ 常量')

srcp = HERE / 'article.src.md'
if srcp.exists():
    src = srcp.read_text(encoding='utf-8')
    for k_ in set(re.findall(r'\{\{n:(\w+)\}\}', src)): src = src.replace('{{n:' + k_ + '}}', N[k_])
    for k_, v in figs.items():
        assert '{{' + k_ + '}}' in src, k_
        src = src.replace('{{' + k_ + '}}', v)
    rest = re.findall(r'\{\{[a-z][\w:]*\}\}', src); assert not rest, rest
    assert not re.search(r'<svg[^>]*>(?:(?!</svg>)[\s\S])*\n\s*\n(?:(?!</svg>)[\s\S])*</svg>', src), 'svg 里有空行'
    (ROOT / 'src/content/blog/backpropagation.md').write_text(src, encoding='utf-8')
if __name__ == '__main__':
    print('ok  L =', N['L'], ' 走一步后 L =', N['nL'], ' 13 个梯度最大差', float(max(abs(NUM[k]-grad(k)) for k in params())))
