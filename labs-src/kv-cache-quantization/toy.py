"""KV Cache 一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/kv-cache-quantization/toy.py
  → 读 labs-src/attention-qkv/toy.json（注意力讲的 4 个 token：q、k、v，只读不改）
  → 写 labs-src/kv-cache-quantization/toy.json，并填进 public/labs/kv-cache/index.html 的 /*TOY*/…/*END*/
  → 把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好，写到 src/content/blog/kv-cache-quantization.md
量化部分全用分数（Fraction）精确计算；正好落在两条线中间时往上取，和实验页的 JS 一致。
"""
import json, math, pathlib, re
from fractions import Fraction as F
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 贯穿算例 ————
A = json.loads((ROOT / 'labs-src/attention-qkv/toy.json').read_text(encoding='utf-8'))
fr = lambda v: F(str(round(v, 6)))
T = A['tokens']                                           # 粮油 店 买了 小米
X = [tuple(fr(v) for v in A['x'][t]) for t in T]
K = [tuple(fr(v) for v in A['k'][t]) for t in T]
V = [tuple(fr(v) for v in A['v'][t]) for t in T]
QV = tuple(fr(v) for v in A['q'])                         # 「小米」的 q
R2 = math.sqrt(2)
ALL = [a for r in K for a in r] + [a for r in V for a in r]
KIND = ['k'] * 8 + ['v'] * 8

def rnd(a): return math.floor(a + F(1, 2))                # 四舍五入，正好一半往上
def quant(vals, b):
    lo, hi = min(vals), max(vals); s = (hi - lo) / (2 ** b - 1)
    pos = [(a - lo) / s if s else F(0) for a in vals]; n = [rnd(p) for p in pos]
    return dict(scale=s, zero=lo, pos=pos, n=n, hat=[lo + s * i for i in n], b=b, hi=hi)
def attend(q, k, v, x=(0.5, 0.5)):
    s = [float(sum(a * c for a, c in zip(q, r))) for r in k]
    e = [math.exp(t / R2) for t in s]; Z = sum(e); w = [t / Z for t in e]
    d = [sum(w[i] * float(v[i][j]) for i in range(len(v))) for j in (0, 1)]
    return dict(s=s, ss=[t / R2 for t in s], e=e, Z=Z, w=w, d=d, xp=[x[0] + d[0], x[1] + d[1]])
ang = lambda p: math.degrees(math.atan2(p[1], p[0]))
split = lambda h: ([(h[2*i], h[2*i+1]) for i in range(4)], [(h[8+2*i], h[9+2*i]) for i in range(4)])

BASE = attend(QV, K, V)
Q = {b: quant(ALL, b) for b in (1, 2, 3, 4, 8)}
ATT = {b: attend(QV, *split(Q[b]['hat'])) for b in Q}
K2, V2 = split(Q[2]['hat'])
ONLYV = attend(QV, K, V2)

# ———— 离群值 ————
OUT = F(8)
QO = quant(ALL + [OUT], 4)

# ———— K：多一个大通道（示意） ————
K3 = [r + (F(c),) for r, c in zip(K, ('8', '7.7', '8.6', '8.1'))]
Q3 = QV + (F(0),)
def by_row(M, b): qs = [quant(list(r), b) for r in M]; return [tuple(q['hat']) for q in qs], qs
def by_col(M, b):
    qs = [quant([r[c] for r in M], b) for c in range(len(M[0]))]
    return [tuple(q['hat'][i] for q in qs) for i in range(len(M))], qs
KR, KRq = by_row(K3, 2); KC, KCq = by_col(K3, 2)
AR, AC = attend(Q3, KR, V), attend(Q3, KC, V)

# ———— V：多一个大 token（示意，份额当作 0） ————
V5 = [(F(6), F(9))] + V
VC, VCq = by_col(V5, 2); VR, VRq = by_row(V5, 2)
assert VR == V5                                           # 每组只有 2 个数，正好是两端
dVC = [sum(BASE['w'][i] * float(VC[i+1][j]) for i in range(4)) for j in (0, 1)]

# ———— MLA：c 只有 2 个数 ————
WD = ((1, 1), (0, 1)); WUK = ((1, 0), (1, -2)); WUV = ((1, -1), (0, 2))
mv = lambda W, x: tuple(sum(a * b for a, b in zip(r, x)) for r in W)
Cc = [mv(WD, x) for x in X]
assert [mv(WUK, c) for c in Cc] == K and [mv(WUV, c) for c in Cc] == V
QT = tuple(WUK[0][j] * QV[0] + WUK[1][j] * QV[1] for j in (0, 1))   # q 先乘展开矩阵的转置
ST = [sum(a * b for a, b in zip(QT, c)) for c in Cc]
assert [float(s) for s in ST] == BASE['s']

# ———— 真实规模（config.json / 官方规格） ————
CTX = 128 * 1024
N8 = 2 * 32 * 8 * 128                                     # Llama-3.1-8B 每 token 的数
B8 = N8 * 2; TOT8 = B8 * CTX
W8 = 16e9                                                 # 硬件讲的 80 亿参数 × 2 B
GPU, RAM, SSD = 1008e9, 89.6e9, 7.45e9                    # 硬件讲核实过的带宽
ms = lambda byt, bw: byt / bw * 1000
N70 = 2 * 80 * 8 * 128; N70M = 2 * 80 * 64 * 128
NV2 = 60 * (512 + 64); N67 = 2 * 95 * 8 * 128             # DeepSeek-V2 / DeepSeek 67B
MHA, GQA, MLA = 2 * 128 * 128, 2 * 8 * 128, 512 + 64

# ———— 数字格式 ————
def g(v, d=2):
    t = f'{float(v):.{d}f}'
    if '.' in t: t = t.rstrip('0').rstrip('.')
    return ('0' if t in ('-0', '') else t).replace('-', '−')
m = lambda v, d=2: g(v, d).replace('−', '-')              # 公式里用 ASCII 减号
f3 = lambda v: f'{float(v):.3f}'
pc = lambda v: f'{v*100:.1f}%'
pcm = lambda v: f'{v*100:.1f}\\%'
vec = lambda r, d=2: '$(' + ',\\ '.join(m(a, d) for a in r) + ')$'
GB = lambda b, d=1: f'{b/1e9:.{d}f}'
N = {
    'z2': f3(ATT[2]['Z']), 'd1': f3(ATT[2]['d'][0]), 'd2': f3(ATT[2]['d'][1]), 'x1': f3(ATT[2]['xp'][0]), 'x2': f3(ATT[2]['xp'][1]),
    'ang0': f'{ang(BASE["xp"]):.0f}', 'ang2': f'{ang(ATT[2]["xp"]):.0f}',
    'n8': f'{N8:,}', 'b8': f'{B8:,}', 'tot8': GB(TOT8), 'nt': f'{CTX:,}',
    'tw': f'{ms(W8, GPU):.1f}', 'tkv': f'{ms(TOT8, GPU):.1f}', 'tsum': f'{ms(W8, GPU)+ms(TOT8, GPU):.1f}',
    'tram': f'{ms(TOT8, RAM):.0f}', 'tssd': f'{TOT8/SSD:.1f}', 'need': GB(W8 + TOT8),
    'room': f'{(24e9 - W8)/B8:,.0f}',
    'q8': GB(TOT8 * 5 / 16), 'q8need': GB(W8 + TOT8 * 5 / 16), 'tq8': f'{ms(TOT8*5/16, GPU):.1f}', 'tqsum': f'{ms(W8, GPU)+ms(TOT8*5/16, GPU):.1f}',
    'n67': f'{N67:,}', 'nv2': f'{NV2:,}', 'rn': pcm(NV2 / N67), 'rall': pcm(NV2 * 6 / (N67 * 16)), 'cut': pcm(1 - NV2 * 6 / (N67 * 16)), 'cut_t': pc(1 - NV2 * 6 / (N67 * 16)),
    'mha': f'{MHA:,}', 'gqa': f'{GQA:,}', 'mla': str(MLA), 'xmha': f'{MHA/MLA:.0f}', 'xgqa': f'{GQA/MLA:.1f}', 'xh': f'{MHA/5120:.1f}',
    'dvc': f3(dVC[1]), 'qo_scale': g(QO['scale']),
}
for i in range(4):
    N[f'w0{i}'] = pc(BASE['w'][i]); N[f'w2{i}'] = pc(ATT[2]['w'][i]); N[f'wr{i}'] = pc(AR['w'][i]); N[f'wc{i}'] = pc(AC['w'][i])
# 表：8 种不同的取值，2 位
WHERE = {'-1': '粮油的 $k$', '0': '小米的 $k$、粮油的 $v$、买了的 $v$', '1/5': '店的 $k$、买了的 $k$（两个）、买了的 $v$', '2/5': '店的 $v$（两个）',
         '1/2': '小米的 $v$', '3/5': '店的 $k$', '1': '粮油的 $k$、小米的 $k$、小米的 $v$', '2': '粮油的 $v$'}
def qtable(b):
    s = Q[b]; rows = []
    for a in sorted(set(ALL)):
        i = ALL.index(a); e = s['hat'][i] - a
        es = '0' if e == 0 else ('+' if e > 0 else '') + m(e)
        rows.append(f'| ${m(a)}$ | {WHERE[str(a)]} | ${m(s["pos"][i])}$ | ${s["n"][i]}$ | ${m(s["hat"][i])}$ | ${es}$ |')
    return '\n'.join(rows)
assert sum(ALL.count(a) for a in set(ALL)) == 16
N['qtable2'] = qtable(2)
N['kv2'] = '\n'.join(f'| {T[i]} | {vec(K[i])} | {vec(K2[i])} | {vec(V[i])} | {vec(V2[i])} |' for i in range(4))
sg = lambda v: m(v) if v >= 0 else f'({m(v)})'
N['score2'] = '\n'.join(f'| {T[i]} | {vec(K2[i])} | $1.0 \\times {sg(K2[i][0])} + (-0.6) \\times {sg(K2[i][1])} = {m(ATT[2]["s"][i])}$ | ${m(BASE["s"][i])}$ |' for i in range(4))
N['soft2'] = '\n'.join(f'| {T[i]} | ${m(ATT[2]["s"][i])}$ | ${f3(ATT[2]["ss"][i])}$ | ${f3(ATT[2]["e"][i])}$ | {pc(ATT[2]["w"][i])} | {pc(BASE["w"][i])} |' for i in range(4))
def brow(b):
    a = BASE if b == 16 else ATT[b]
    return (f'| {"16（原来）" if b == 16 else b} | {"—" if b == 16 else "$"+m(Q[b]["scale"], 3)+"$"} | ' + ' | '.join(f'{w*100:.1f}' for w in a['w'])
            + f' | ${ang(a["xp"]):.0f}^\\circ$ |')
N['bits'] = '\n'.join(brow(b) for b in (16, 4, 3, 2, 1))
errV = [[float(V2[i][j] - V[i][j]) for i in range(4)] for j in (0, 1)]
N['ev1'] = f'{sum(BASE["w"][i]*errV[0][i] for i in range(4)):+.3f}'; N['ev2'] = f'{sum(BASE["w"][i]*errV[1][i] for i in range(4)):+.3f}'
tight = lambda t: t.replace(',\\ ', ',')                         # 手机上表格要放得下：逗号后不另加空格
N['krow'] = '\n'.join(f'| {T[i]} | {tight(vec(K3[i], 1))} | $({m(K3[i][2],1)} - {sg(KRq[i]["zero"])}) \\div 3 = {m(KRq[i]["scale"])}$ | {tight(vec(KR[i], 1))} |' for i in range(4))
N['kcol'] = '\n'.join(f'| {c+1} | ${",".join(m(r[c],1) for r in K3)}$ | $({m(KCq[c]["hi"],1)} - {sg(KCq[c]["zero"])}) \\div 3 = {m(KCq[c]["scale"],3)}$ | ${",".join(m(r[c],2) for r in KC)}$ |' for c in range(3))
N['kcmp'] = '\n'.join(f'| {T[i]} | {pc(BASE["w"][i])} | {pc(AR["w"][i])} | {pc(AC["w"][i])} |' for i in range(4))
N['ctable'] = '\n'.join(f'| {T[i]} | {vec(X[i])} | {vec(Cc[i])} | {vec(K[i])}，{vec(V[i])} |' for i in range(4))
N['stilde'] = '\n'.join(f'| {T[i]} | {vec(Cc[i])} | $0.4 \\times {m(Cc[i][0])} + 1.2 \\times {m(Cc[i][1])} = {m(ST[i])}$ | ${m(BASE["s"][i])}$ |' for i in range(4))
def real(name, n, bits, extra=''): return f'| {name} | {n:,} | {bits} | {GB(n*bits/8*CTX)} GB |'
N['real'] = '\n'.join([real('Llama-3.1-8B，GQA', N8, 16), real('Llama-3.1-70B，假设 64 个头各存一份', N70M, 16), real('Llama-3.1-70B，GQA（实际）', N70, 16),
                       real('Llama-3.1-70B，GQA + 4 位', N70, 4), real('DeepSeek-V2，MLA', NV2, 16), real('DeepSeek-V2，MLA + 平均 6 位', NV2, 6)])

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 约定：k = accent 蓝，v = ok 绿，误差 / 离群值 / 白算的 = warn 橙，MLA 的 c = fg，压过之后的结果 = 同色变浅
def C(v, op=None): return f'style="fill:var(--{v}){";opacity:"+str(op) if op else ""}"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{";opacity:"+str(op) if op else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def mt(x, y, parts, col='fg', size=16, anchor='start', weight=None):
    """parts: [(字, 'i' 斜体 | 'sub' 下标 | '' 正体)]"""
    o, sub = '', False
    for s, k in parts:
        dy = ''
        if k == 'sub' and not sub: dy = ' dy="4"'; sub = True
        elif k != 'sub' and sub: dy = ' dy="-4"'; sub = False
        a = ' font-style="italic"' if k == 'i' else (f' font-size="{size*0.72:.1f}"' if k == 'sub' else '')
        o += f'<tspan{a}{dy}>{esc(s)}</tspan>'
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{o}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None, op=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash, op)}/>'
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=5, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def dot(x, y, r, col): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def ring(x, y, r, col): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:var(--paper);stroke:var(--{col});stroke-width:2"/>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None, op=None):
    a = math.atan2(y2-y1, x2-x1); L, h = 10, 0.42
    bx, by = x2 - L*math.cos(a)*0.8, y2 - L*math.sin(a)*0.8
    p1 = (x2 - L*math.cos(a-h), y2 - L*math.sin(a-h)); p2 = (x2 - L*math.cos(a+h), y2 - L*math.sin(a+h))
    return (line(x1, y1, bx, by, col, w, dash, op) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col, op)}/>')
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
KCOL = {'k': 'accent', 'v': 'ok'}
figs = {}

# 图 1：不存与存，每一步要算哪几组
def tri(x0, title, cache):
    cw, ch, y0 = 38, 34, 62
    b = text(x0, 20, title, 'fg', 16, weight=600)
    for j, t in enumerate(T): b += text(x0 + j*cw + cw/2, 48, t, 'muted', 14, 'middle')
    tot = 0
    for i in range(4):
        for j in range(i + 1):
            x, y = x0 + j*cw + 3, y0 + i*ch + 2; new = i == j
            if new: b += rect(x, y, cw - 6, ch - 6, 'accent'); tot += 1
            elif cache: b += box(x + .8, y + .8, cw - 7.6, ch - 7.6, 'accent', 1.6, 4)
            else: b += rect(x, y, cw - 6, ch - 6, 'warn'); tot += 1
    return b, tot, y0 + 4*ch
b = ''
for i in range(4): b += text(92, 62 + i*34 + 21, f'写第 {i+2} 个', 'muted', 14, 'end')
b1, t1, yb = tri(104, '不存', False); b2, t2, _ = tri(306, '存下来', True)
assert (t1, t2) == (10, 4)
b += b1 + b2 + text(104, yb + 22, f'一共算 {t1} 组', 'warn', 16) + text(306, yb + 22, f'一共算 {t2} 组', 'accent', 16)
yl = yb + 46
b += rect(104, yl - 12, 14, 14, 'accent', 3) + text(123, yl, '新算', 'muted', 14) + rect(180, yl - 12, 14, 14, 'warn', 3) + text(199, yl, '重算', 'muted', 14)
b += box(256, yl - 11, 12, 12, 'accent', 1.6, 3) + text(274, yl, '已经存着，直接读', 'muted', 14)
figs['fig1'] = fig(480, yl + 10, '不存与存下来，写每个 token 时要算哪几组 k、v', b,
                   '图 1　一行是写一个新 token，一格是一个 token 的一组 <i>k</i>、<i>v</i>。左边橙色的 6 格都是算过又重算；右边它们变成空心，只读不算。')

# 图 2：cache 里的 16 个数
def cellrow(x, y, vals, col, w=52, h=32, fill=False):
    s = ''
    for i, a in enumerate(vals):
        s += (rect(x + i*w + 1, y + 1, w - 2, h - 2, col, 4, .16) if fill else '') + box(x + i*w + 1, y + 1, w - 2, h - 2, col, 1.5, 4)
        s += text(x + i*w + w/2, y + h/2 + 5.5, g(a), 'fg', 16, 'middle')
    return s
b = mt(112, 22, [('k', 'i')], 'accent', 18, 'middle', 600) + mt(228, 22, [('v', 'i')], 'ok', 18, 'middle', 600)
for i, t in enumerate(T):
    y = 34 + i*38; new = i == 3
    b += text(50, y + 21, t, 'fg', 16, 'end', weight=600 if new else None) + cellrow(60, y, K[i], 'accent', fill=new) + cellrow(176, y, V[i], 'ok', fill=new)
b += line(294, 36, 294, 34 + 3*38 - 8, 'muted', 1.5) + text(304, 34 + 1.5*38 + 2, '前几步已经存好，', 'muted', 15) + text(304, 34 + 1.5*38 + 22, '直接读', 'muted', 15)
b += line(294, 34 + 3*38 + 2, 294, 34 + 3*38 + 30, 'fg', 1.5) + text(304, 34 + 3*38 + 21, '这一步新算，存进去', 'fg', 15)
figs['fig2'] = fig(480, 34 + 4*38 + 4, 'KV cache 里存的 16 个数', b, '图 2　写第 5 个 token 时，cache 里的 16 个数。蓝色是 <i>k</i>，绿色是 <i>v</i>，后面的图都用这两种颜色。')

# 图 3：读一遍要多久
x0, y0, wd, hd = 52, 214, 380, 176; XX = lambda t: x0 + wd * t / CTX; YY = lambda v: y0 - hd * v / 20
b = line(x0, y0, x0 + wd, y0) + line(x0, y0, x0, y0 - hd - 6)
for v in (5, 10, 15, 20): b += line(x0, YY(v), x0 + wd, YY(v), 'line', 1, '3 4') + text(x0 - 8, YY(v) + 5, str(v), 'muted', 14, 'end')
for t in (0, 32, 64, 96, 128): b += text(XX(t*1024), y0 + 19, f'{t}K' if t else '0', 'muted', 14, 'middle')
b += text(x0 - 40, 16, '读一遍要多久（ms）', 'muted', 14) + text(x0 + wd, y0 + 40, '上下文里有多少个 token', 'muted', 14, 'end')
b += line(XX(0), YY(ms(W8, GPU)), XX(CTX), YY(ms(W8, GPU)), 'fg', 2.4) + line(XX(0), YY(0), XX(CTX), YY(ms(TOT8, GPU)), 'accent', 3)
b += text(XX(20*1024), YY(ms(W8, GPU)) - 8, f'模型参数 {ms(W8, GPU):.1f} ms', 'fg', 15) + text(XX(56*1024), YY(1.9), f'KV cache，到 128K 是 {ms(TOT8, GPU):.1f} ms', 'accent', 15, 'start')
b += dot(XX(CTX), YY(ms(TOT8, GPU)), 4.5, 'accent')
figs['fig3'] = fig(480, y0 + 48, '上下文越长，读一遍 KV cache 越久', b, '图 3　Llama-3.1-8B 在 RTX 4090 上，每写一个 token 读一遍参数和读一遍 KV cache 各要多久（推算，假设显存放得下）。平的那条是参数，不变；蓝线一直涨，到 ' + f'{W8/B8/1024:.0f}' + 'K 附近超过了它。')

# 图 4：一个数怎么吸附
L0, L1 = 46, 434; X4 = lambda a: L0 + (float(a) + 1) / 3 * (L1 - L0)
yy = 104; b = line(L0, yy, L1, yy, 'muted', 1.5)
for i, a in enumerate((-1, 0, 1, 2)):
    hit = i == 2
    b += line(X4(a), yy - 26, X4(a), yy + 26, 'accent' if hit else 'line', 2.6 if hit else 2) + text(X4(a), yy + 46, g(a), 'fg', 16, 'middle') + text(X4(a), yy + 68, f'编号 {i}', 'accent' if hit else 'muted', 15, 'middle', weight=600 if hit else None)
b += arrow(X4(0.6), yy, X4(1) - 3, yy, 'warn', 3) + dot(X4(0.6), yy, 6, 'accent')
b += text(X4(0.6) - 6, yy - 12, '0.6', 'accent', 16, 'end', weight=600) + text(X4(1) + 8, yy - 12, '误差 0.4', 'warn', 15)
yb = 40; b += line(X4(-1), yb, X4(0.6), yb, 'muted', 1.5) + line(X4(-1), yb - 5, X4(-1), yb + 5, 'muted', 1.5) + line(X4(0.6), yb - 5, X4(0.6), yb + 5, 'muted', 1.5)
b += text((X4(-1) + X4(0.6))/2, yb - 10, '离起点 1.6 格', 'muted', 15, 'middle')
figs['fig4'] = fig(480, yy + 78, '0.6 被吸附到最近的一条格线上', b, '图 4　−1 到 2 之间铺 4 条线。0.6 离起点 1.6 格，最近的线是编号 2 的那条，也就是 1。')

# 图 5 / 6 / 9：一组数整体吸附（和实验 01 同一套画法）
def swarm(items, r=5):
    """items: [(x, 颜色)]，从小到大放，撞上了就往上叠；返回 [(x, 层, 颜色, 序号)]"""
    out = []
    for idx, (x, c) in sorted(enumerate(items), key=lambda t: (t[1][0], t[0])):
        lv = 0
        while any(l == lv and abs(x - px) < 2*r + 0.6 for px, l, _, _ in out): lv += 1
        out.append((x, lv, c, idx))
    return out
def snap(q, vals, kinds, ticks, top, ya=96):
    lo, hi = q['zero'], q['hi']; XF = lambda a: 40 + float((a - lo) / (hi - lo)) * 400
    yb = ya + 82; cols = ['warn' if k == 'o' else KCOL[k] for k in kinds]
    up = swarm([(XF(a), c) for a, c in zip(vals, cols)]); dn = swarm([(XF(a), c) for a, c in zip(q['hat'], cols)])
    P = {i: (x, ya - 6 - l*11, c) for x, l, c, i in up}; D = {i: (x, yb + 6 + l*11, c) for x, l, c, i in dn}
    b = text(8, 18, '原值', 'muted', 15) + line(40, ya, 440, ya, 'muted', 1.5) + line(40, yb, 440, yb, 'muted', 1.5)
    for i in range(2 ** q['b']): x = XF(q['zero'] + q['scale']*i); b += line(x, yb - 22, x, yb + 4, 'line', 2)
    for i in P: b += line(P[i][0], ya, D[i][0], yb, 'warn' if q['hat'][i] != vals[i] else 'muted', 1.4, None, .75)
    for i in P: b += dot(P[i][0], P[i][1], 5, P[i][2]) + ring(D[i][0], D[i][1], 4.4, D[i][2])
    for a, dy in top: n = max(l for x, l, c, i in up if abs(x - XF(a)) < .5) + 1; b += text(XF(a), ya - 6 - n*11 - dy, g(a), 'fg', 14, 'middle')
    mxl = max(l for _, l, _, _ in dn); yt = yb + 6 + (mxl + 1)*11 + 13
    for a in ticks:                                       # 每条格线的数值写在自己那一串圆点下面
        x = XF(F(str(a))); n = max((l + 1 for px, l, _, _ in dn if abs(px - x) < .5), default=0); b += text(x, yb + 6 + n*11 + 13, g(a), 'muted', 14, 'middle')
    return b, yt, XF, ya
TOP = [(F(-1), 0), (F(0), 0), (F('0.2'), 0), (F('0.4'), 0), (F('0.5'), 24), (F('0.6'), 0), (F(1), 0), (F(2), 0)]
b, yt, _, _ = snap(Q[2], ALL, KIND, (-1, 0, 1, 2), TOP)
b += text(8, yt, '还原值', 'muted', 15)
figs['fig5'] = fig(480, yt + 10, '16 个数吸附到 4 条格线上', b, '图 5　2 位：4 条线。上排实心点是原值，下排空心圆是还原值，橙色连线是挪动了位置的。16 个数最后只剩 4 种取值。')
b, yt, _, _ = snap(Q[4], ALL, KIND, (-1, 0, 1, 2), TOP)
b += text(8, yt, '还原值', 'muted', 15)
figs['fig6'] = fig(480, yt + 10, '16 个数吸附到 16 条格线上', b, '图 6　4 位：16 条线，相邻两条只差 0.2。只有 0.5 要挪动，挪到 0.6。')
b, yt, XF, ya = snap(QO, ALL + [OUT], KIND + ['o'], (-1, 0.2, 0.8, 2, 8), [(OUT, 0)], 124)
b += line(XF(-1), 24, XF(2), 24, 'muted', 1.5) + line(XF(-1), 19, XF(-1), 29, 'muted', 1.5) + line(XF(2), 19, XF(2), 29, 'muted', 1.5) + text(XF(2) + 10, 29, '原来的 16 个数都挤在这一段', 'muted', 15)
b = b.replace(text(8, 18, '原值', 'muted', 15), '')
figs['fig9'] = fig(480, yt + 10, '加入一个离群值之后的格线', b, '图 9　还是 4 位、16 条线，多了一个 8（橙点），格线就被撑到 0.6 一格。左边 16 个数只用到其中 4 条。')

# 图 7：份额前后（和实验 02 同一套画法）
x0, y0, hd, mx = 46, 190, 150, .45; bw = 106
b = ''
for v in (0, .1, .2, .3, .4): y = y0 - hd*v/mx; b += line(x0, y, 474, y, 'line', 1) + text(x0 - 6, y + 5, f'{v*100:.0f}%', 'muted', 13, 'end')
for i, t in enumerate(T):
    x = x0 + i*bw + 9
    for d, (w, op) in enumerate(((BASE['w'][i], None), (ATT[2]['w'][i], .4))):
        h = hd*w/mx; b += rect(x + d*46, y0 - h, 42, h, 'accent', 3, op) + text(x + d*46 + 21, y0 - h - 6, f'{w*100:.1f}', 'fg' if not d else 'muted', 14, 'middle')
    b += text(x + 44, y0 + 20, t, 'fg', 16, 'middle')
b += rect(150, y0 + 34, 13, 13, 'accent', 3) + text(169, y0 + 46, '原来', 'muted', 14) + rect(240, y0 + 34, 13, 13, 'accent', 3, .4) + text(259, y0 + 46, '压到 2 位之后', 'muted', 14)
figs['fig7'] = fig(480, y0 + 56, '压缩前后的注意力份额', b, '图 7　「小米」分给每个 token 的份额。每一对里，左边是原来的，右边是用 2 位的 <i>k</i> 重算的。「粮油」仍然第一，「店」多分到 6.4 个百分点。')

# 图 8：x′ 前后
ox, oy, u = 60, 312, 160
b = arrow(ox, oy, ox + 1.35*u, oy, 'line', 1.5) + arrow(ox, oy, ox, oy - 1.86*u, 'line', 1.5) + text(ox + 1.35*u, oy + 20, '像手机', 'muted', 15, 'end') + text(ox + 10, oy - 1.86*u + 8, '像粮食', 'muted', 15)
P = lambda p: (ox + p[0]*u, oy - p[1]*u)
b += arrow(ox, oy, *P((.5, .5)), 'muted', 3)
b += arrow(ox, oy, *P(BASE['xp']), 'accent', 3.4) + arrow(ox, oy, *P(ATT[2]['xp']), 'accent', 3.4, None, .45)
b += mt(P((.5, .5))[0] + 10, P((.5, .5))[1] + 6, [('x', 'i'), (' (0.5, 0.5)，45°', '')], 'muted', 16)
pa, pb = P(BASE['xp']), P(ATT[2]['xp'])
b += mt(pa[0] + 14, pa[1] + 2, [('x', 'i'), (f'′ (0.74, 1.66)，{ang(BASE["xp"]):.0f}°，原来', '')], 'accent', 16)
b += mt(pb[0] + 14, pb[1] + 14, [('x', 'i'), (f'′ ({ATT[2]["xp"][0]:.2f}, {ATT[2]["xp"][1]:.2f})，{ang(ATT[2]["xp"]):.0f}°，2 位', '')], 'fg', 16)
figs['fig8'] = fig(480, oy + 30, '用压过的 k、v 算出来的小米向量', b, '图 8　灰色是注意力之前的「小米」，长的蓝箭头是原来算出的 <i>x</i>′，短一点的是用 2 位的 <i>k</i>、<i>v</i> 算出来的。两个方向几乎一样。')

# 图 10 / 11：两种分组
def grid(x0, y0, orig, hat, groups, cw, ch, names, title, colnames=None, hibig=None):
    b = text(x0, y0 - (34 if colnames else 14), title, 'fg', 15, weight=600); R_, C_ = len(orig), len(orig[0])
    if colnames:
        for c, n in enumerate(colnames): b += text(x0 + c*cw + cw/2, y0 - 10, n, 'muted', 13, 'middle')
    for r in range(R_):
        if names: b += text(x0 - 8, y0 + r*ch + ch/2 + 5, names[r], 'fg', 15, 'end')
        for c in range(C_):
            e = abs(float(hat[r][c] - orig[r][c])); x, y = x0 + c*cw, y0 + r*ch
            if e > 1e-9: b += rect(x + 5, y + 5, cw - 10, ch - 10, 'warn', 3, f'{min(.12 + e*.5, .62):.2f}')
            same = e < 1e-9
            if same: b += text(x + cw/2, y + ch/2 + 5.5, g(orig[r][c]), 'fg', 16, 'middle')
            else: b += text(x + cw/2, y + ch/2 - 3, g(orig[r][c]), 'fg', 13, 'middle') + text(x + cw/2, y + ch/2 + 14, '→ ' + g(hat[r][c]), 'fg', 15, 'middle', weight=600)
    if groups == 'row':
        for r in range(R_): b += box(x0 + 1.5, y0 + r*ch + 2, C_*cw - 3, ch - 4, 'accent' if hibig == 'k' else 'ok', 2, 7)
    else:
        for c in range(C_): b += box(x0 + c*cw + 2, y0 + 1.5, cw - 4, R_*ch - 3, 'accent' if hibig == 'k' else 'ok', 2, 7)
    return b
CN = ['通道 1', '通道 2', '通道 3']
b = grid(50, 50, K3, KR, 'row', 64, 44, T, '按 token 分组（一行一组）', CN, 'k') + grid(276, 50, K3, KC, 'col', 64, 44, None, '按通道分组（一列一组）', CN, 'k')
figs['fig10'] = fig(480, 50 + 4*44 + 8, 'K 的两种分组方式和各自的误差', b, '图 10　同一张 <i>K</i> 表、同样 2 位，一个蓝框是一组。小字是原值，箭头后面是还原值，橙色越浓误差越大。左边每个框里都有一个 8 左右的大数；右边大数自己待在一个框里。')
NV = ['我'] + T
b = grid(56, 50, V5, VC, 'col', 76, 42, NV, '按通道分组', CN[:2], 'v') + grid(296, 50, V5, VR, 'row', 76, 42, None, '按 token 分组', CN[:2], 'v')
figs['fig11'] = fig(480, 50 + 5*42 + 8, 'V 的两种分组方式和各自的误差', b, '图 11　多了一行「我」的 <i>V</i> 表。左边「我」的大数撑开了整列的格线，下面 4 个 token 全跟着错；右边它自己一组，影响不到别人。')

# 图 12：小米的 x → c → k、v
def vcol(x, y, vals, col, w=58, h=32):
    return ''.join(rect(x, y + i*(h + 4), w, h, col, 4, .16) + box(x, y + i*(h + 4), w, h, col, 1.8, 4) + text(x + w/2, y + i*(h + 4) + 21.5, g(a), 'fg', 16, 'middle') for i, a in enumerate(vals))
ym = 78
b = vcol(20, ym, X[3], 'muted') + mt(49, ym - 10, [('x', 'i')], 'muted', 18, 'middle', 600)
b += arrow(86, ym + 34, 172, ym + 34, 'muted') + mt(128, ym + 24, [('W', 'i'), ('D', 'sub')], 'muted', 16, 'middle')
b += vcol(182, ym, Cc[3], 'fg') + mt(211, ym - 10, [('c', 'i')], 'fg', 18, 'middle', 600) + text(211, ym + 92, '只存这 2 个数', 'fg', 15, 'middle')
b += arrow(248, ym + 24, 352, 54, 'accent') + mt(290, 48, [('W', 'i'), ('UK', 'sub')], 'accent', 16, 'middle')
b += arrow(248, ym + 44, 352, 150, 'ok') + mt(306, 164, [('W', 'i'), ('UV', 'sub')], 'ok', 16, 'middle')
b += vcol(362, 18, K[3], 'accent') + mt(434, 58, [('k', 'i')], 'accent', 18, 'start', 600) + vcol(362, 114, V[3], 'ok') + mt(434, 154, [('v', 'i')], 'ok', 18, 'start', 600)
figs['fig12'] = fig(480, 194, '小米的 x 先压成 c，再展开成 k 和 v', b, '图 12　「小米」这一行：<i>x</i> 先乘 <i>W</i><sub>D</sub> 变成 <i>c</i>，存下来；要用时乘 <i>W</i><sub>UK</sub> 得到 <i>k</i>，乘 <i>W</i><sub>UV</sub> 得到 <i>v</i>。')

# 图 13：每层每个 token 存多少个数（和实验 05 同一套画法）
b = ''; x0, wmax = 116, 280
for i, (nm, sub, n) in enumerate((('MHA', '每个头各存一份', MHA), ('GQA', '8 个 KV 头', GQA), ('MLA', '512 + 64', MLA))):
    y = 14 + i*56; w = wmax*n/MHA
    b += text(x0 - 10, y + 15, nm, 'fg', 16, 'end', weight=600) + text(x0 - 10, y + 33, sub, 'muted', 13, 'end')
    if n == MLA: b += rect(x0, y, w, 34, 'fg', 2)
    else: b += rect(x0, y, w/2, 34, 'accent', 2) + rect(x0 + w/2, y, w/2, 34, 'ok', 2)
    b += text(x0 + w + 10, y + 23, f'{n:,}', 'fg', 16)
figs['fig13'] = fig(480, 176, '每层每个 token 要存多少个数', b, '图 13　128 个头、每头 128 个数时，每层每个 token 要存的数。蓝色是 <i>k</i>，绿色是 <i>v</i>，MLA 只存一份合在一起的。')

# ———— 输出 ————
fl = lambda M: [[float(a) for a in r] for r in M]
toy = {'t': T, 'x': fl(X), 'k': fl(K), 'v': fl(V), 'q': [float(a) for a in QV], 'out': float(OUT), 'k3': fl(K3), 'v5': fl(V5), 'v5t': NV,
       'wd': WD, 'wuk': WUK, 'wuv': WUV}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/kv-cache/index.html'
lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab:
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
else: print('!! 实验页里没有 /*TOY*/ 占位')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{([a-z0-9:_]+)\}\}', src))
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
print('没用到：', sorted((set(figs) | {'n:' + k for k in N}) - used))
(ROOT / 'src/content/blog/kv-cache-quantization.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if '\n' not in v}, ensure_ascii=False))
for k in ('qtable2', 'score2', 'soft2', 'bits', 'krow', 'kcol', 'kcmp', 'stilde', 'real'): print(k); print(N[k])
