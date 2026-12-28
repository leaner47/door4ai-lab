"""多头注意力与 GQA 一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/multihead-gqa/toy.py
  → 生成 src/content/blog/multihead-gqa.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/multihead-gqa/toy.json，并把同一份数据写进实验页 /*TOY*/…/*END*/ 之间
头 1 的数字原样取自注意力一讲（labs-src/attention-qkv/toy.json）：每个 x 的前两个数、头 1 的 W_Q、W_K、W_V 都不改，
只在 x 后面多加两个数（像动作、像商品），矩阵相应多出两列 0。头 2 的矩阵、W_O 是本讲为手算设计的示意值。
"""
import math, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BASE = json.loads((ROOT / 'labs-src/attention-qkv/toy.json').read_text(encoding='utf-8'))

# ———— 第一部分：两个头的小例子 ————
T = BASE['tokens']; ME = '小米'
EXTRA = {'粮油': (0, 1), '店': (0, 0), '买了': (1, 0), '小米': (0, 0.5)}          # (像动作, 像商品)，本讲新加
DIMS = ['像手机', '像粮食', '像动作', '像商品']
X = {t: tuple(BASE['x'][t]) + EXTRA[t] for t in T}
pad = lambda W: [list(r) + [0, 0] for r in W]
WQ = pad(BASE['WQ']) + [[1, 1, 0, 2], [0, 0, 0, -2]]
WK = pad(BASE['WK']) + [[0, 0, 1, 0], [0, 0, 0, 0.5]]
WV = pad(BASE['WV']) + [[0, 0, 1, 0], [0, 0, 0, 1]]
WO = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 0], [0, 0.5, 1, 1]]
dot = lambda a, b: sum(p * q for p, q in zip(a, b))
mv = lambda W, x: [dot(r, x) for r in W]
Q = mv(WQ, X[ME]); K = {t: mv(WK, X[t]) for t in T}; V = {t: mv(WV, X[t]) for t in T}
assert all(abs(a - b) < 1e-9 for a, b in zip(Q[:2], BASE['q']))                       # 头 1 与注意力一讲完全一致
assert all(abs(a - b) < 1e-9 for t in T for a, b in zip(K[t][:2], BASE['k'][t]))
assert all(abs(a - b) < 1e-9 for t in T for a, b in zip(V[t][:2], BASE['v'][t]))

def attend(q, K, V):
    """一个头：分数、÷√d、指数、总和、份额、输出。K、V 是 {token: 向量}"""
    s = {t: dot(q, K[t]) for t in T}; z = {t: s[t] / math.sqrt(len(q)) for t in T}
    e = {t: math.exp(z[t]) for t in T}; tot = sum(e.values()); w = {t: e[t] / tot for t in T}
    o = [sum(w[t] * V[t][i] for t in T) for i in range(len(V[T[0]]))]
    return dict(s=s, z=z, e=e, sum=tot, w=w, o=o)
part = lambda D, h: {t: D[t][2*h:2*h+2] for t in T}
H1 = attend(Q[:2], part(K, 0), part(V, 0)); H2 = attend(Q[2:], part(K, 1), part(V, 1))
ONE = attend(Q, K, V)                                                                  # 不切：同样的矩阵当一个 4 维的头用
r3 = lambda v: math.floor(v * 1000 + 0.5) / 1000 if v >= 0 else -math.floor(-v * 1000 + 0.5) / 1000
# 正文按三位小数的份额手算（和注意力一讲同样的写法）
def hand(H, V):
    rows = {t: [r3(r3(H['w'][t]) * c) for c in V[t]] for t in T}
    return rows, [r3(sum(rows[t][i] for t in T)) for i in range(2)]
R1, O1 = hand(H1, part(V, 0)); R2, O2 = hand(H2, part(V, 1))
assert O1 == [0.236, 1.157], O1                                                        # 注意力一讲的 Δx
O = O1 + O2
DX = [r3(v) for v in mv(WO, O)]
FROM1 = [r3(dot(r[:2], O1)) for r in WO]; FROM2 = [r3(dot(r[2:], O2)) for r in WO]     # 每个头写进去的部分
XP = [r3(a + b) for a, b in zip(X[ME], DX)]
assert all(abs(a - b) < 0.0021 for a, b in zip(O, H1['o'] + H2['o']))
assert max(ONE['w'], key=ONE['w'].get) == '买了' and max(H1['w'], key=H1['w'].get) == '粮油'

# ———— 第二部分：共用一组 k、v ————
avg = lambda D: {t: [(D[t][i] + D[t][i + 2]) / 2 for i in (0, 1)] for t in T}
KA, VA = avg(K), avg(V)                                                                # 直接取平均（GQA 论文的初始化办法）
A1 = attend(Q[:2], KA, VA); A2 = attend(Q[2:], KA, VA)
KS = {t: [X[t][1], X[t][2]] for t in T}; VS = {t: [2 * X[t][1], X[t][2]] for t in T}     # 示意：继续训练之后的共用 k、v
QS1, QS2 = [1.6, 0], [-0.5, 2]
S1 = attend(QS1, KS, VS); S2 = attend(QS2, KS, VS)
assert max(A2['w'], key=A2['w'].get) == '粮油'                                         # 平均之后头 2 认错
NUM_MHA = 2 * 1 * 2 * 2 * len(T); NUM_GQA = 2 * 1 * 1 * 2 * len(T)

# ———— 第三部分：公开模型（Hugging Face config.json；Llama 的 config 里没有 head_dim，d_h = hidden_size / num_attention_heads） ————
MODELS = {'Llama-2-70B': dict(L=80, d=8192, h=64, g=8, dh=128, ff=28672, vocab=32000, ctx=4096),
          'Llama-3-8B': dict(L=32, d=4096, h=32, g=8, dh=128, ff=14336, vocab=128256, ctx=8192),
          'Llama-3-70B': dict(L=80, d=8192, h=64, g=8, dh=128, ff=28672, vocab=128256, ctx=8192)}
for m in MODELS.values(): assert m['d'] // m['h'] == m['dh']
kv = lambda m, g: 2 * m['L'] * g * m['dh'] * 2                                         # 每 token 字节数，bf16
params = lambda m: 2 * m['vocab'] * m['d'] + m['L'] * (2 * m['d'] * m['h'] * m['dh'] + 2 * m['d'] * m['g'] * m['dh'] + 3 * m['d'] * m['ff'])
M8 = MODELS['Llama-3-8B']; BW = 3.35e12; NREQ = 8; CTX = 8192
W8 = params(M8) * 2
def step(g): k = kv(M8, g) * CTX * NREQ; return dict(kv=k, tw=W8 / BW * 1e3, tk=k / BW * 1e3, t=(W8 + k) / BW * 1e3, v=BW / (W8 + k))
ST = {'MHA': step(32), 'GQA': step(8), 'MQA': step(1)}
# GQA 论文 Table 1（T5，5% uptraining）：每个样本的推理时间 s、7 个任务的平均分
PAPER = {'MHA-Large': (0.37, 46.0), 'MHA-XXL': (1.51, 47.2), 'MQA-XXL': (0.24, 46.6), 'GQA-8-XXL': (0.28, 47.1)}

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, o=None): return f'style="fill:var(--{v})' + (f';fill-opacity:{o}' if o is not None else '') + '"'
def S_(v, w=2, dash=None, o=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{f";stroke-opacity:{o}" if o is not None else ""};fill:none"'
def arrow(x1, y1, x2, y2, col, w=2.5, L=11, o=None):
    ang = math.atan2(y2-y1, x2-x1); a = 0.42
    bx, by = x2 - L*math.cos(ang)*.9, y2 - L*math.sin(ang)*.9
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, None, o)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col, o)}/>')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{s}</text>'
def mt(x, y, parts, col='fg', size=16, anchor='start', weight=None):
    """带斜体和上下标的文字：parts = [(文字, '' | 'i' | 'sub' | 'sup'), …]"""
    out, dy = '', 0
    for s, k in parts:
        want = {'sub': 4, 'sup': -6}.get(k, 0); at = ''
        if want != dy: at += f' dy="{want - dy}"'; dy = want
        if k == 'i': at += ' font-style="italic"'
        if k in ('sub', 'sup'): at += f' font-size="{size * .72:.1f}"'
        out += f'<tspan{at}>{s}</tspan>'
    return text(x, y, out, col, size, anchor, False, weight)
def rect(x, y, w, h, col, rx=4, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {C(col, o)}/>'
def box(x, y, w, h, col='line', sw=1.5, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
def num(v, nd=3):
    """去掉末尾的 0，负号用 −"""
    t = f'{v:.{nd}f}'.rstrip('0').rstrip('.') if nd else f'{v:.0f}'
    return ('0' if t in ('-0', '') else t).replace('-', '−')
pct = lambda v: f'{v*100:.1f}%'
HC = ['accent', 'warn']                                                                # 头 1 蓝、头 2 橙；共用的一组绿
figs = {}

# 句子上的弧线：小米看每个词，线越粗份额越大
def sentence(heads, H, ytok):
    cx = {'粮油': 66, '店': 182, '买了': 292, '小米': 404}; b = ''
    for hi, w in heads:
        up = hi == 0; col = HC[hi]; y0 = ytok if up else ytok + 32; sg = -1 if up else 1
        for t in T:
            lw = 1 + 20 * w[t]
            if t == ME:
                b += f'<path d="M{cx[t]+10} {y0} C {cx[t]+14} {y0+sg*44}, {cx[t]+58} {y0+sg*42}, {cx[t]+27} {y0}" {S_(col, round(lw,1), None, .55)}/>'
                b += text(cx[t] + 40, y0 + sg * 44 + (0 if up else 12), pct(w[t]), col, 16, 'middle', weight=600)
            else:
                dist = cx[ME] - cx[t]; h = 26 + dist * .27
                b += f'<path d="M{cx[ME]-6} {y0} C {cx[ME]-dist*.25:.1f} {y0+sg*h*1.33:.1f}, {cx[t]+dist*.25:.1f} {y0+sg*h*1.33:.1f}, {cx[t]} {y0}" {S_(col, round(lw,1), None, .55)}/>'
                b += text(cx[t] - 12, y0 + (-9 if up else 21), pct(w[t]), col, 16, 'end', weight=600)
    for t in T:
        me = t == ME
        b += f'<rect x="{cx[t]-34}" y="{ytok}" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--{"fg" if me else "muted"});stroke-width:{2 if me else 1.2}"/>'
        b += text(cx[t], ytok + 22, t, 'fg', 16, 'middle', weight=600 if me else None)
    return b
figs['fig1'] = fig(480, 190, '一个头里小米分给四个词的份额', sentence([(0, H1['w'])], 190, 146),
                   '图 1　注意力一讲那个头的结果。「小米」看每个词（也看自己），线越粗，分到的份额越大。')

# 图 2：头 2 的线索平面
ox, oy, u = 92, 132, 150
b = arrow(ox - 20, oy, ox + 2.42*u, oy, 'muted', 1.2, 9) + arrow(ox, oy + 1.1*u, ox, oy - .5*u - 38, 'muted', 1.2, 9)
b += text(ox + 2.42*u, oy - 12, '第 1 个数：是动作', 'muted', 16, 'end') + text(ox + 12, oy - .5*u - 26, '第 2 个数：是商品', 'muted', 16)
for t, dx, dy, an in (('粮油', 12, 8, 'start'), ('小米', 12, 8, 'start'), ('店', -10, 24, 'end'), ('买了', 10, 26, 'middle')):
    k = K[t][2:]; px, py = ox + k[0]*u, oy - k[1]*u
    if t == '店': b += f'<circle cx="{ox}" cy="{oy}" r="5" {C("warn")}/>'
    else: b += arrow(ox, oy, px, py, 'warn', 2.2)
    b += text(px + dx, py + dy, f'{t} ({num(k[0])}, {num(k[1])})', 'warn', 16, an)
px, py = ox + Q[2]*u, oy - Q[3]*u
b += arrow(ox, oy, px, py, 'warn', 4.5)
b += mt(px + 10, py - 4, [('q', 'i'), ('(2)', 'sup')], 'warn', 18, weight=600) + text(px + 10, py + 18, f'({num(Q[2])}, {num(Q[3])})', 'warn', 16, weight=600)
figs['fig2'] = fig(480, 312, '头 2 的线索平面：小米的查询和四个词的键', b, '图 2　头 2 的线索平面。粗箭头是「小米」的查询，细箭头是每个词的键；「买了」的键和查询最靠近。')

# 图 3：两个头各看各的
figs['fig3'] = fig(480, 306, '两个头里小米分给四个词的份额', sentence([(0, H1['w']), (1, H2['w'])], 306, 137),
                   '图 3　上面蓝色是头 1，和图 1 一样；下面橙色是头 2。同一个「小米」，同一句话，两种分法。')

# 矩阵 × 列向量 = 列向量
def cells(x, y, rows, cw, ch, colf, size=16, lastgap=0):
    s = ''
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            col, op = colf(i, j)
            s += f'<rect x="{x+j*cw+1:.1f}" y="{y+i*ch+1:.1f}" width="{cw-2}" height="{ch-2}" rx="3" style="fill:var(--{col});fill-opacity:{op}"/>'
            s += text(x + j*cw + cw/2, y + i*ch + ch/2 + 5.5, v if isinstance(v, str) else num(v), 'fg', size, 'middle')
    return s
# 图 4：拼接 × W_O
y0, ch = 44, 38
b = cells(12, y0, WO, 42, ch, lambda i, j: (HC[j // 2], .2))
b += text(192, y0 + 2*ch + 5, '×', 'fg', 18, 'middle') + cells(206, y0, [[v] for v in O], 62, ch, lambda i, j: (HC[i // 2], .42))
b += text(281, y0 + 2*ch + 5, '=', 'fg', 18, 'middle') + cells(294, y0, [[v] for v in DX], 62, ch, lambda i, j: ('line', .6))
for i, n in enumerate(DIMS): b += text(366, y0 + i*ch + 24.5, '加到「' + n + '」', 'muted', 15)
b += mt(96, 30, [('W', 'i'), ('O', 'sub')], 'fg', 17, 'middle') + text(237, 30, '拼接', 'fg', 16, 'middle') + mt(325, 30, [('Δ', ''), ('x', 'i')], 'fg', 17, 'middle')
b += text(54, y0 + 4*ch + 20, '头 1 用', 'accent', 15, 'middle') + text(138, y0 + 4*ch + 20, '头 2 用', 'warn', 15, 'middle')
figs['fig4'] = fig(480, y0 + 4*ch + 30, '两个头的输出拼接后乘 W_O', b, '图 4　拼接起来的 4 个数，上面两个蓝色来自头 1，下面两个橙色来自头 2。<i>W</i><sub>O</sub> 的前两列只和蓝色相乘，后两列只和橙色相乘。')

# 图 5：x′ 的四个数是怎么攒出来的
b = ''; x0 = 82; sc = 330 / 2.0
for i, n in enumerate(DIMS):
    y = 34 + i*44; cur = x0
    b += text(x0 - 10, y + 19, n, 'fg', 16, 'end')
    for v, col, op in ((X[ME][i], 'muted', .55), (FROM1[i], 'accent', .85), (FROM2[i], 'warn', .85)):
        if v > 0: b += rect(cur, y, v*sc - 1.5, 28, col, 3, op); cur += v*sc
    b += f'<line x1="{x0}" y1="{y-3}" x2="{x0}" y2="{y+31}" {S_("muted", 1.2)}/>'
    b += text(cur + 8, y + 20, num(XP[i]), 'fg', 16, weight=600)
b += rect(x0, 8, 14, 14, 'muted', 3, .55) + mt(x0 + 20, 20, [('原来的 ', ''), ('x', 'i')], 'muted', 15)
b += rect(x0 + 110, 8, 14, 14, 'accent', 3, .85) + text(x0 + 130, 20, '头 1 加的', 'accent', 15) + rect(x0 + 220, 8, 14, 14, 'warn', 3, .85) + text(x0 + 240, 20, '头 2 加的', 'warn', 15)
figs['fig5'] = fig(480, 34 + 4*44, '注意力之后小米的四个数由哪几部分组成', b, '图 5　「小米」的新向量 <i>x</i>′，按来源上色。头 1 主要加在「像粮食」，头 2 只加在「像商品」。')

# 图 6：W_Q 横着切成两块
y0, ch = 44, 38
b = cells(66, y0, WQ, 46, ch, lambda i, j: (HC[i // 2], .22))
b += text(264, y0 + 2*ch + 5, '×', 'fg', 18, 'middle') + cells(278, y0, [[v] for v in X[ME]], 54, ch, lambda i, j: ('line', .6))
b += text(347, y0 + 2*ch + 5, '=', 'fg', 18, 'middle') + cells(362, y0, [[v] for v in Q], 60, ch, lambda i, j: (HC[i // 2], .42))
for h in (0, 1):
    b += text(56, y0 + (2*h + 1)*ch + 5, f'头 {h+1}', HC[h], 16, 'end', weight=600)
    b += mt(430, y0 + (2*h + 1)*ch + 5, [('q', 'i'), (f'({h+1})', 'sup')], HC[h], 17, weight=600)
b += f'<line x1="60" y1="{y0+2*ch}" x2="256" y2="{y0+2*ch}" {S_("fg", 1.8, "5 4")}/>'
b += mt(158, 30, [('W', 'i'), ('Q', 'sub')], 'fg', 17, 'middle') + mt(305, 30, [('x', 'i')], 'fg', 17, 'middle') + mt(392, 30, [('q', 'i')], 'fg', 17, 'middle')
figs['fig6'] = fig(480, y0 + 4*ch + 10, 'W_Q 按行切成两块，每个头一块', b, '图 6　沿虚线把 <i>W</i><sub>Q</sub> 横着切开，上半归头 1，下半归头 2。灰色的 <i>x</i> 没有切，两个头都读完整的 4 个数。')

# 图 7：不切 vs 切成两个头
def cols_bars(x, y, w, col, bw=78, rh=30):
    s = ''; mx = .62
    top = max(w, key=w.get)
    for i, t in enumerate(T):
        s += rect(x, y + i*rh, max(w[t]/mx*bw, 1), 21, col, 3, .9 if t == top else .4)
        s += text(x + w[t]/mx*bw + 5, y + i*rh + 16.5, pct(w[t]), col, 15, weight=600 if t == top else None)
    return s
b = ''
for i, t in enumerate(T): b += text(50, 44 + i*34 + 17, t, 'fg', 16, 'end')
for x, title, w, col in ((60, '不切：1 个头', ONE['w'], 'muted'), (206, '切开：头 1', H1['w'], 'accent'), (346, '切开：头 2', H2['w'], 'warn')):
    b += text(x, 24, title, col, 16, weight=600) + cols_bars(x, 44, w, col, 80, 34)
figs['fig7'] = fig(480, 44 + 4*34 + 2, '同样的矩阵，不切成头与切成两个头的份额', b, '图 7　三组份额用的是同一套矩阵。不切时，「粮油」和「买了」都没有自己那个头里分到的多。')

# 图 8：整条流水线（原动画 SplitHeads 的内容）
b = ''
def cellrow(x, y, n, col, op=.75, cw=20, chh=22): return ''.join(f'<rect x="{x+i*cw+.8:.1f}" y="{y:.1f}" width="{cw-1.6}" height="{chh}" rx="2.5" {C(col, op)}/>' for i in range(n))
xm = 240
b += cellrow(xm - 40, 8, 4, 'muted', .55) + mt(xm + 52, 25, [('x', 'i'), ('：4 个数', '')], 'muted', 16)
for h, cx in ((0, 120), (1, 360)):
    col = HC[h]
    b += arrow(xm + (-14 if h == 0 else 14), 34, cx, 62, 'muted', 1.6, 10)
    b += box(cx - 100, 64, 200, 32, col, 1.8) + mt(cx, 85.5, [('自己的 ', ''), ('q', 'i'), ('、', ''), ('k', 'i'), ('、', ''), ('v', 'i'), ('：各 2 个数', '')], col, 16, 'middle')
    b += arrow(cx, 98, cx, 120, 'muted', 1.6, 10)
    b += box(cx - 100, 122, 200, 32, col, 1.8) + text(cx, 143.5, '自己的分数和份额', col, 16, 'middle')
    b += arrow(cx, 156, cx, 178, 'muted', 1.6, 10)
    b += cellrow(cx - 20, 182, 2, col) + text(cx + (-30 if h == 0 else 30), 199, f'头 {h+1} 的输出', col, 16, 'end' if h == 0 else 'start')
    b += arrow(cx + (24 if h == 0 else -24), 204, xm + (-22 if h == 0 else 22), 230, 'muted', 1.6, 10)
b += cellrow(xm - 40, 234, 2, 'accent') + cellrow(xm, 234, 2, 'warn') + text(xm + 52, 251, '拼接：又是 4 个数', 'fg', 16)
b += arrow(xm, 258, xm, 276, 'muted', 1.6, 10) + box(xm - 40, 278, 80, 30, 'fg', 1.6) + mt(xm, 299, [('× ', ''), ('W', 'i'), ('O', 'sub')], 'fg', 17, 'middle')
b += arrow(xm, 310, xm, 328, 'muted', 1.6, 10) + cellrow(xm - 40, 331, 4, 'fg', .75) + mt(xm + 52, 348, [('Δ', ''), ('x', 'i'), ('，加回 ', ''), ('x', 'i')], 'fg', 16)
figs['fig8'] = fig(480, 360, '多头注意力的完整流程', b, '图 8　从上往下：同一个 <i>x</i> 进两个头，各算各的，拼起来，乘 <i>W</i><sub>O</sub>，加回 <i>x</i>。中间两列互不来往。')

# 图 9、10：要存下来的 k、v
def pair(v): return f'({num(v[0], 4)}, {num(v[1], 4)})'
def store(rows, label, cap, name):
    s = ''; x0, cw, ch, y0 = 68, 82, 34, 34
    for j, t in enumerate(T + ['下一个']):
        s += text(x0 + j*cw + cw/2, 23, t, 'fg' if j < 4 else 'muted', 16, 'middle')
    for i, (nm, sy, D, col) in enumerate(rows):
        y = y0 + i*(ch + 5)
        s += mt(x0 - 8, y + 22, [(nm + ' ', ''), (sy, 'i')], col, 16, 'end', 600)
        for j, t in enumerate(T):
            s += rect(x0 + j*cw + 2, y, cw - 4, ch, col, 4, .24 if sy == 'k' else .42) + text(x0 + j*cw + cw/2, y + 22, pair(D[t]), 'fg', 14 if len(pair(D[t])) > 11 else 15, 'middle')
        s += box(x0 + 4*cw + 2, y + .8, cw - 6, ch - 1.6, 'muted', 1.2, 4, '4 4')
    figs[name] = fig(480, y0 + len(rows)*(ch + 5) + 2, label, s, cap)
store([('头 1', 'k', part(K, 0), 'accent'), ('头 1', 'v', part(V, 0), 'accent'), ('头 2', 'k', part(K, 1), 'warn'), ('头 2', 'v', part(V, 1), 'warn')],
      '两个头各存一份 k、v', '图 9　两个头各存各的：4 个词 × 4 行 × 每格 2 个数 = 32 个数。虚线格是下一个词来了之后要添的。', 'fig9')
store([('共用', 'k', KA, 'ok'), ('共用', 'v', VA, 'ok')], '两个头共用一份 k、v',
      '图 10　两个头共用一组：只剩 2 行，4 × 2 × 2 = 16 个数。格子里是把两个头原来的 <i>k</i>、<i>v</i> 直接取平均的结果。', 'fig10')

# 图 11：各用各的 / 直接平均 / 继续训练之后
b = ''
for j, (x, title) in enumerate(((60, '各用各的'), (204, '直接取平均'), (346, '再训练之后'))): b += text(x, 20, title, 'fg' if j == 0 else 'ok', 16, weight=600)
for hi, trio in enumerate(((H1, A1, S1), (H2, A2, S2))):
    y = 34 + hi*134
    for i, t in enumerate(T): b += text(50, y + i*29 + 16.5, t, 'fg', 16, 'end')
    for x, H in zip((60, 204, 346), trio): b += cols_bars(x, y, H['w'], HC[hi], 80, 29)
figs['fig11'] = fig(480, 34 + 134 + 4*29, '共用 k、v 前后两个头的份额', b, '图 11　上半蓝色是头 1，下半橙色是头 2，颜色最实的一条是第一名。直接取平均，两个头都糊了，头 2 还认错了词；继续训练之后又各看各的。')

# 图 12：8 个 Q 头，分成 8 / 2 / 1 组（原动画 GroupedKV 的内容）
b = ''; x0, cw, sz = 96, 47, 26
for r, (g, name, note) in enumerate(((8, 'MHA', '8 组'), (2, 'GQA', '2 组'), (1, 'MQA', '1 组'))):
    y = 6 + r*108; per = 8 // g; col = 'fg' if g == 8 else 'ok'
    b += text(8, y + 46, name, 'ok' if name == 'GQA' else 'fg', 18, weight=600) + text(8, y + 68, note, 'muted', 16)
    for i in range(8):
        qx = x0 + i*cw + cw/2; gx = x0 + ((i // per) + .5) * per * cw
        b += f'<line x1="{qx:.1f}" y1="{y+sz}" x2="{gx:.1f}" y2="{y+58}" {S_("muted", 1.6)}/>'
        b += rect(qx - sz/2, y, sz, sz, 'muted', 4, .35) + text(qx, y + 19, 'q', 'fg', 16, 'middle', True)
    for k in range(g):
        gx = x0 + (k + .5) * per * cw
        b += rect(gx - 19, y + 58, 38, 28, 'ok', 4, .3) + mt(gx, y + 77, [('k', 'i'), (' ', ''), ('v', 'i')], 'fg', 16, 'middle')
figs['fig12'] = fig(480, 6 + 2*108 + 92, '8 个查询头分成 8 组、2 组、1 组共用 k、v', b, '图 12　灰色方块是查询头，始终 8 个；绿色方块是要存下来的 <i>k</i>、<i>v</i>。从上到下，几个查询头连到同一组，绿色方块越来越少。')

# 图 13：每写一个 token 读显存的时间
b = ''; x0 = 62; sc = 330 / ST['MHA']['t']
b += rect(x0, 8, 14, 14, 'muted', 3, .5) + text(x0 + 20, 20, '读参数', 'muted', 15) + rect(x0 + 96, 8, 14, 14, 'ok', 3, .85) + mt(x0 + 116, 20, [('读存下来的 ', ''), ('k', 'i'), ('、', ''), ('v', 'i')], 'ok', 15)
for i, n in enumerate(('MHA', 'GQA', 'MQA')):
    y = 36 + i*44; s_ = ST[n]
    b += text(x0 - 10, y + 20, n, 'fg', 16, 'end', weight=600 if n == 'GQA' else None)
    b += rect(x0, y, s_['tw']*sc - 1, 28, 'muted', 3, .5) + rect(x0 + s_['tw']*sc, y, max(s_['tk']*sc, 2), 28, 'ok', 3, .85)
    b += text(x0 + s_['t']*sc + 8, y + 20, f"{s_['t']:.2f} ms", 'fg', 16, weight=600)
figs['fig13'] = fig(480, 36 + 3*44, 'Llama-3-8B 每写一个 token 读显存的时间', b, '图 13　Llama-3-8B，H100 SXM，8 条请求、每条 8192 个 token，每写一个 token 要读多久显存。灰色部分三种方案一样。')

# 图 14：GQA 论文的取舍
b = ''; ox, oy, pw, ph = 62, 226, 400, 196
PX = lambda t: ox + t / 1.75 * pw; PY = lambda v: oy - (v - 45.8) / 1.6 * ph
b += arrow(ox, oy, ox + pw + 10, oy, 'muted', 1.2, 9) + arrow(ox, oy, ox, oy - ph - 14, 'muted', 1.2, 9)
for v in (46, 46.5, 47): b += f'<line x1="{ox}" y1="{PY(v):.1f}" x2="{ox+pw}" y2="{PY(v):.1f}" {S_("line", 1, "3 5")}/>' + text(ox - 8, PY(v) + 5, f'{v:.1f}', 'muted', 15, 'end')
for t in (.5, 1.0, 1.5): b += text(PX(t), oy + 20, f'{t:.1f} s', 'muted', 15, 'middle')
b += text(ox + 8, 16, '7 个任务的平均分', 'muted', 15) + text(ox + pw + 8, oy + 40, '每个样本的推理时间', 'muted', 15, 'end')
for n, col, dx, dy, an in (('MHA-XXL', 'fg', 20, -16, 'end'), ('GQA-8-XXL', 'ok', 13, 4, 'start'), ('MQA-XXL', 'muted', 13, -2, 'start'), ('MHA-Large', 'muted', 13, -8, 'start')):
    t, v = PAPER[n]
    b += f'<circle cx="{PX(t):.1f}" cy="{PY(v):.1f}" r="7" {C(col)}/>' + text(PX(t) + dx, PY(v) + dy, f'{n}　{t} s，{v}', col, 15, an, weight=600 if n == 'GQA-8-XXL' else None)
figs['fig14'] = fig(480, oy + 46, 'GQA 论文里四个模型的推理时间与平均分', b, '图 14　越靠左越快，越靠上越好。GQA 几乎和最左的 MQA 一样快，又几乎和最高的 MHA-XXL 一样高。纵轴只画了 45.8 到 47.4 这一段，差距看上去被放大了。数据：Ainslie 等，2023，表 1。')

# ———— 正文里的数字 ————
N = {}
f3 = lambda v: f'{v:.3f}'.replace('-', '−')
tx = lambda v, nd=3: num(v, nd).replace('−', '-')                                       # LaTeX 里用普通负号
vec = lambda v, nd=3: '(' + ',\\ '.join(tx(c, nd) for c in v) + ')'
mat = lambda W: '\\begin{pmatrix} ' + ' \\\\ '.join(' & '.join(tx(c) for c in r) for r in W) + ' \\end{pmatrix}'
for nm, W in (('WQ', WQ), ('WK', WK), ('WV', WV)): N[nm + '1'] = mat(W[:2]); N[nm + '2'] = mat(W[2:]); N[nm] = mat(W)
N['WO'] = mat(WO)
par = lambda v: f'({tx(v)})' if v < 0 else tx(v)
N['tab_x'] = '| token | ' + ' | '.join(DIMS) + ' |\n| --- | --- | --- | --- | --- |\n' + '\n'.join(f'| {t} | ' + ' | '.join(f'${tx(c)}$' for c in X[t]) + ' |' for t in T)
N['tab_k2'] = '| token | $x$ | 第 1 个数：$x_3$ | 第 2 个数：$0.5\\,x_4$ | $k^{(2)}$ |\n| --- | --- | --- | --- | --- |\n' + '\n'.join(
    f'| {t} | ${vec(X[t])}$ | ${tx(K[t][2])}$ | $0.5 \\times {tx(X[t][3])} = {tx(K[t][3])}$ | ${vec(K[t][2:])}$ |' for t in T)
N['tab_s2'] = '| token | $k^{(2)}$ | 第 1 项 | 第 2 项 | 分数 $s$ |\n| --- | --- | --- | --- | --- |\n' + '\n'.join(
    f'| {t} | ${vec(K[t][2:])}$ | ${tx(Q[2])} \\times {tx(K[t][2])} = {tx(Q[2]*K[t][2])}$ | $({tx(Q[3])}) \\times {tx(K[t][3])} = {tx(Q[3]*K[t][3])}$ | ${tx(H2["s"][t])}$ |' for t in T)
def tab_w(H, root):
    return (f'| token | 分数 $s$ | $s / {root}$ | 取指数 | 份额 |\n| --- | --- | --- | --- | --- |\n' + '\n'.join(
        f'| {t} | ${tx(H["s"][t])}$ | ${tx(r3(H["z"][t]))}$ | ${H["e"][t]:.3f}$ | ${H["e"][t]:.3f} / {r3(sum(r3(v) for v in H["e"].values())):.3f} = {H["w"][t]*100:.1f}\\%$ |' for t in T))
N['tab_w2'] = tab_w(H2, '\\sqrt{2}')
N['sum2'] = ' + '.join(f'{H2["e"][t]:.3f}' for t in T) + f' = {r3(sum(r3(v) for v in H2["e"].values())):.3f}'
N['tab_o2'] = '| token | 份额 $w$ | $v^{(2)}$ | $w \\times v^{(2)}$ |\n| --- | --- | --- | --- |\n' + '\n'.join(
    f'| {t} | ${r3(H2["w"][t]):.3f}$ | ${vec(V[t][2:])}$ | ${vec(R2[t])}$ |' for t in T)
N['o1'], N['o2'], N['o'] = vec(O1), vec(O2), vec(O)
N['dx'], N['xp'], N['x'] = vec(DX), vec(XP), vec(X[ME])
N['from1'], N['from2'] = vec(FROM1), vec(FROM2)
# 不切成头
N['tab_one'] = '| token | 头 1 的分数 | 头 2 的分数 | 相加 | 除以 $\\sqrt{4} = 2$ | 取指数 | 份额 |\n| --- | --- | --- | --- | --- | --- | --- |\n' + '\n'.join(
    f'| {t} | ${tx(H1["s"][t])}$ | ${tx(H2["s"][t])}$ | ${tx(ONE["s"][t])}$ | ${tx(r3(ONE["z"][t]))}$ | ${ONE["e"][t]:.3f}$ | ${ONE["w"][t]*100:.1f}\\%$ |' for t in T)
N['one_sum'] = f'{sum(r3(v) for v in ONE["e"].values()):.3f}'
for t, a in zip(T, ('ly', 'd', 'm', 'x')):
    for nm, H in (('h1', H1), ('h2', H2), ('one', ONE), ('a1', A1), ('a2', A2), ('s1', S1), ('s2', S2)): N[f'{nm}{a}'] = f'{H["w"][t]*100:.1f}'
    N[f'sa1{a}'] = tx(A1['s'][t]); N[f'sa2{a}'] = tx(A2['s'][t])
N['one_o2'] = f'{ONE["o"][1]:.3f}'; N['one_o3'] = f'{ONE["o"][2]:.3f}'
N['r_liang'] = f'{ONE["o"][1]/O1[1]*100:.0f}'; N['r_mai'] = f'{ONE["o"][2]/O2[0]*100:.0f}'
# 共用
shead = '| token | 头 1 的 $k$ | 头 2 的 $k$ | 平均之后的 $k$ | 头 1 的分数 | 头 2 的分数 |\n| --- | --- | --- | --- | --- | --- |\n'
N['tab_avg'] = shead + '\n'.join(f'| {t} | ${vec(K[t][:2])}$ | ${vec(K[t][2:])}$ | ${vec(KA[t])}$ | ${tx(A1["s"][t])}$ | ${tx(A2["s"][t])}$ |' for t in T)
N['tab_tr'] = '| token | 共用的 $k = (x_2,\\ x_3)$ | 头 1：$1.6\\,k_1$ | 头 1 份额 | 头 2：$-0.5\\,k_1 + 2\\,k_2$ | 头 2 份额 |\n| --- | --- | --- | --- | --- | --- |\n' + '\n'.join(
    f'| {t} | ${vec(KS[t])}$ | ${tx(S1["s"][t])}$ | ${S1["w"][t]*100:.1f}\\%$ | ${tx(S2["s"][t])}$ | ${S2["w"][t]*100:.1f}\\%$ |' for t in T)
N['qs1'], N['qs2'] = vec(QS1), vec(QS2)
N['s1o'] = f'{S1["o"][0]:.3f}'; N['s2o'] = f'{S2["o"][1]:.3f}'
# 真实模型
def B(v): return f'{v/1e9:.3g} GB' if v >= 1e9 else (f'{v/1e6:.3g} MB' if v >= 1e6 else f'{v/1e3:.3g} KB')
N['tab_models'] = ('| 模型 | 层数 $L$ | 查询头 $h$ | KV 头 $g$ | $d_h$ | 每 token（实际，GQA） | 若是 MHA | 若是 MQA |\n| --- | --- | --- | --- | --- | --- | --- | --- |\n' + '\n'.join(
    f'| {n} | {m["L"]} | {m["h"]} | {m["g"]} | {m["dh"]} | {B(kv(m, m["g"]))} | {B(kv(m, m["h"]))} | {B(kv(m, 1))} |' for n, m in MODELS.items()))
m70 = MODELS['Llama-3-70B']
N['kv70n'] = f'{kv(m70, 8)//2:,}'.replace(',', '{,}'); N['kv70b'] = f'{kv(m70, 8):,}'.replace(',', '{,}')
N['kv70n_mha'] = f'{kv(m70, 64)//2:,}'.replace(',', '{,}'); N['kv70b_mha'] = f'{kv(m70, 64):,}'.replace(',', '{,}')
N['kv70ctx'] = f'{kv(m70, 8)*8192/1e9:.2f}'; N['kv70ctx_mha'] = f'{kv(m70, 64)*8192/1e9:.1f}'
N['kv8b'] = f'{kv(M8, 8):,}'.replace(',', '{,}'); N['kv8b_mha'] = f'{kv(M8, 32):,}'.replace(',', '{,}')
N['kv8r'] = f'{kv(M8, 8)*CTX/1e9:.2f}'; N['kv8r_mha'] = f'{kv(M8, 32)*CTX/1e9:.2f}'; N['kv8r_mqa'] = f'{kv(M8, 1)*CTX/1e9:.3f}'
N['p8'] = f'{params(M8)/1e9:.2f}'; N['w8'] = f'{W8/1e9:.2f}'; N['left8'] = f'{80 - W8/1e9:.2f}'
N['fit_gqa'] = str(int((80e9 - W8) // (kv(M8, 8)*CTX))); N['fit_mha'] = str(int((80e9 - W8) // (kv(M8, 32)*CTX)))
for n, s_ in ST.items():
    a = n.lower(); N['kvs_'+a] = f'{s_["kv"]/1e9:.2f}'; N['tk_'+a] = f'{s_["tk"]:.1f}'; N['t_'+a] = f'{s_["t"]:.2f}'; N['ts_'+a] = f'{s_["t"]/1e3:.5f}'; N['v_'+a] = f'{s_["v"]:.0f}'; N['sum_'+a] = f'{(W8 + s_["kv"])/1e9:.1f}'
N['tw8'] = f'{ST["GQA"]["tw"]:.1f}'
N['spd'] = f'{PAPER["MHA-XXL"][0]/PAPER["GQA-8-XXL"][0]:.1f}'; N['spdq'] = f'{PAPER["MHA-XXL"][0]/PAPER["MQA-XXL"][0]:.1f}'

N['squeeze'] = f'{H1["w"]["粮油"]/(1 - H1["w"]["买了"])*40:.1f}'                               # 「买了」占 60% 时「粮油」还剩多少
# 停一下：头 2 的 q 放大一倍
D2 = attend([2*Q[2], 2*Q[3]], part(K, 1), part(V, 1)); N['dbl_m'] = f'{D2["w"]["买了"]*100:.1f}'; N['dbl_e'] = '、'.join(f'${D2["e"][x]:.3f}$' for x in T); N['dbl_em'] = f'{D2["e"]["买了"]:.3f}'; N['dbl_sum'] = f'{sum(r3(v) for v in D2["e"].values()):.3f}'
assert r3(.436*2 + .176*.4 + .247) == r3(S1['o'][0]) and [f'{S1["w"][x]:.3f}' for x in T] == ['0.436', '0.176', '0.141', '0.247']  # 正文里手写的这两行算式
assert [f'{ONE["w"][x]:.3f}' for x in T] == ['0.238', '0.174', '0.388', '0.200'] and f'{S2["w"]["买了"]:.3f}' == '0.625'
SH = {g: (W8 + kv(M8, g)*100*NREQ) / BW * 1e3 for g in (8, 32)}                          # 每条请求只有 100 个 token
N['short_gqa'] = f'{SH[8]:.1f}'; N['short_mha'] = f'{SH[32]:.1f}'; N['short_kv'] = f'{kv(M8, 8)*100*NREQ/1e9:.2f}'; N['short_kvm'] = f'{kv(M8, 32)*100*NREQ/1e9:.2f}'
N['short_pct'] = f'{(SH[32]/SH[8] - 1)*100:.0f}'
# ———— 输出 ————
toy = {'tokens': T, 'dims': DIMS, 'x': X, 'WQ': WQ, 'WK': WK, 'WV': WV, 'WO': WO, 'KS': KS, 'VS': VS, 'QS': [QS1, QS2], 'models': MODELS}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/multihead-gqa/index.html'
lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab:
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8') if (HERE / 'article.src.md').exists() else ''
used = set(re.findall(r'\{\{(fig\d+)\}\}', src))
for k_, v_ in figs.items(): src = src.replace('{{' + k_ + '}}', v_)
for k_, v_ in N.items(): src = src.replace('{{n:' + k_ + '}}', v_)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src)
assert not left, left
if src:
    assert used == set(figs), set(figs) - used
    (ROOT / 'src/content/blog/multihead-gqa.md').write_text(src, encoding='utf-8')
if __name__ == '__main__':
    import sys
    if '--figs' in sys.argv:                                                             # 只看图：输出一页 HTML
        out = pathlib.Path(sys.argv[sys.argv.index('--figs') + 1]); out.write_text('\n'.join(figs.values()), encoding='utf-8')
    print({k_: v_ for k_, v_ in N.items() if not k_.startswith('tab') and not k_.startswith('W')})
    for k_ in ('tab_x', 'tab_k2', 'tab_s2', 'tab_w2', 'tab_o2', 'tab_one', 'tab_avg', 'tab_tr', 'tab_models'): print(N[k_], '\n')
