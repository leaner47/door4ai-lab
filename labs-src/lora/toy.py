"""LoRA 一讲的贯穿算例：文章分镜图、文中数字与实验 00、06 共用这组数。
运行（按顺序）：
  node labs-src/lora/smallnet.mjs      # 用实验页的核心代码真训一遍小网络，写出 smallnet.json（第十步与图 9 用）
  python3 labs-src/lora/toy.py         # 只用标准库；生成 src/content/blog/lora.md、toy.json，并把 toy.json 写进实验页的 /*TOY*/…/*END*/
手算部分全部用 Fraction，正文里出现的小数都是精确值或四舍五入。
"""
import math, json, pathlib, re
from fractions import Fraction as F
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
fr = lambda M: [[F(str(v)) for v in r] for r in M]
vec = lambda v: [F(str(a)) for a in v]

# ———— 贯穿算例（示意数字） ————
W = fr([[1, 0, 2, 0], [0, 1, 0, 1], [1, 1, 0, 0], [0, 0, 1, 2]])
X1, T1 = vec([1, 2, -1, 2]), vec([0, 2, 2, 4])
X2, T2 = vec([0, 1, 1, 0]), vec([1, 1, 0, 0])
A0 = fr([[0.2, 0.5, -0.4, 0.2], [0.3, 0.6, 0.3, 0.4]])      # 随手取的随机起点；第二行只在 r = 2 时用
BR = fr([[-0.5, 0.4], [0.6, -0.3], [0.3, 0.5], [-0.4, 0.2]])  # 「B 也随机」时的起点
ETA = F(1, 10)
mv = lambda M, x: [sum(a*b for a, b in zip(r, x)) for r in M]
sub = lambda a, b: [p - q for p, q in zip(a, b)]
add = lambda a, b: [p + q for p, q in zip(a, b)]
outer = lambda u, v: [[a*b for b in v] for a in u]
madd = lambda P, Q: [[a + b for a, b in zip(r, s)] for r, s in zip(P, Q)]
matmul = lambda P, Q: [[sum(P[i][t]*Q[t][j] for t in range(len(Q))) for j in range(len(Q[0]))] for i in range(len(P))]
sq = lambda v: sum(a*a for a in v)

def grads(B, A, S):
    """LoRA 支路 h = Wx + B(Ax) 的损失与梯度；S 是 (x, t) 的列表，几条样本的损失直接相加。"""
    r = len(A); L = F(0); gB = [[F(0)]*r for _ in range(4)]; gA = [[F(0)]*4 for _ in range(r)]; info = []
    for x, t in S:
        s = mv(A, x); h = add(mv(W, x), mv(B, s)); d = sub(h, t); L += sq(d)/2
        back = [sum(B[i][q]*d[i] for i in range(4)) for q in range(r)]          # Bᵀδ
        gB = madd(gB, outer(d, s)); gA = madd(gA, outer(back, x)); info.append(dict(s=s, h=h, d=d, back=back))
    return L, gB, gA, info
def step(B, A, S, eta=ETA):
    L, gB, gA, _ = grads(B, A, S)
    return madd(B, [[-eta*v for v in r] for r in gB]), madd(A, [[-eta*v for v in r] for r in gA])
def losses(B, A, S, n, eta=ETA):                                                # 画曲线用浮点
    B = [[float(v) for v in r] for r in B]; A = [[float(v) for v in r] for r in A]; S = [([float(v) for v in x], [float(v) for v in t]) for x, t in S]; out = []
    for _ in range(n + 1):
        L, gB, gA, _i = grads(B, A, S); out.append(float(L))
        B = [[b - float(eta)*g for b, g in zip(r, s)] for r, s in zip(B, gB)]; A = [[a - float(eta)*g for a, g in zip(r, s)] for r, s in zip(A, gA)]
    return out
Z = lambda n, m: [[F(0)]*m for _ in range(n)]

# 第一、二步：现在的输出、差、全量微调的梯度
H1 = mv(W, X1); D1 = sub(H1, T1); L0 = sq(D1)/2; G1 = outer(D1, X1)
H2 = mv(W, X2); D2 = sub(H2, T2); G2 = outer(D2, X2); G12 = madd(G1, G2)
assert G12 == matmul([[a, b] for a, b in zip(D1, D2)], [X1, X2])
# 第七、八步：r = 1 的两步
S1 = [(X1, T1)]; S2 = [(X1, T1), (X2, T2)]
B_0, A_0 = Z(4, 1), [A0[0]]
Lr0, gB0, gA0, i0 = grads(B_0, A_0, S1); B_1, A_1 = step(B_0, A_0, S1)
Lr1, gB1, gA1, i1 = grads(B_1, A_1, S1); B_2, A_2 = step(B_1, A_1, S1)
Lr2, _, _, i2 = grads(B_2, A_2, S1)
assert Lr0 == L0 and gA0 == Z(1, 4)
DW1 = matmul(B_1, A_1); WP = madd(W, DW1); assert mv(WP, X1) == i1[0]['h']
# 四种起点
CUR = {'ok': losses(B_0, A_0, S1, 6), 'zero': losses(Z(4, 1), Z(1, 4), S1, 6), 'rand': losses([[r[0]] for r in BR], A_0, S1, 6)}
LR0, _, _, ir = grads([[r[0]] for r in BR], A_0, S1)
Q0, qB, qA, qi = grads([[r[0]] for r in BR], Z(1, 4), S1)                       # 停一下：A 为 0、B 随机
assert qB == Z(4, 1)
# 两条样本：r = 1 与 r = 2
ETA2 = F(1, 20)                                                                # 两条样本的梯度相加，步子会变大，学习率减半
C1 = losses(Z(4, 1), [A0[0]], S2, 200, ETA2); C2 = losses(Z(4, 2), A0, S2, 200, ETA2)
assert all(b <= a + 1e-12 for a, b in zip(C2, C2[1:]))
FLOOR = (sq(D1) + sq(D2) - math.sqrt(float((sq(D1) - sq(D2))**2 + 4*sum(a*b for a, b in zip(D1, D2))**2)))/4   # 只有一个方向可用时能做到的最好
assert abs(C1[-1] - float(FLOOR)) < 1e-6 and C2[-1] < 1e-9
# 第十步：能量与奇异值（4 × 4、秩 2，用 BᵀB·AAᵀ 的 2 × 2 特征值求）
EN = sum(sq(r) for r in G12)
dot = lambda u, v: sum(p*q for p, q in zip(u, v))
M2 = matmul([[sq(D1), dot(D1, D2)], [dot(D1, D2), sq(D2)]], [[sq(X1), dot(X1, X2)], [dot(X1, X2), sq(X2)]])
tr, det = float(M2[0][0] + M2[1][1]), float(M2[0][0]*M2[1][1] - M2[0][1]*M2[1][0])
E1, E2 = (tr + math.sqrt(tr*tr - 4*det))/2, (tr - math.sqrt(tr*tr - 4*det))/2; SG1, SG2 = math.sqrt(E1), math.sqrt(E2)
assert abs(E1 + E2 - float(EN)) < 1e-9
# 第十一步：Adam 的第一步每个参数走一个 η
sgn = lambda v: (v > 0) - (v < 0)
s2 = mv(A0, X1); assert s2 == [2, 2]
AD = [[-ETA*sgn(D1[i]*s2[q]) for q in range(2)] for i in range(4)]
OUT1 = [AD[i][0]*s2[0] for i in range(4)]; OUT2 = [AD[i][0]*s2[0] + AD[i][1]*s2[1] for i in range(4)]
# 小网络（实验 02–04 的真实训练）
SN = json.loads((HERE / 'smallnet.json').read_text())

# ———— Llama-3-8B（config.json：hidden 4096，32 层，32 头，8 个 KV 头，每头 128，MLP 14336；参数总数来自 safetensors） ————
P8 = 8030261248; r_ = 16; NL = 32
SH = {'q': (4096, 4096), 'k': (1024, 4096), 'v': (1024, 4096), 'o': (4096, 4096)}      # 输出 × 输入
MLP = (14336, 4096)
lo = lambda s, r=r_: r*(s[0] + s[1])
ATT = sum(lo(s) for s in SH.values()); ATTF = sum(a*b for a, b in SH.values()); ALL = ATT + 3*lo(MLP)
LA, LALL = ATT*NL, ALL*NL
assert (LA, LALL) == (13631488, 41943040)
KEEP = 2*128256*4096 + (2*NL + 1)*4096; LIN = P8 - KEEP                          # QLoRA 不压的：嵌入表、输出矩阵、每层两个 RMSNorm 和末尾一个；其余是层里的矩阵
assert LIN == NL*(ATTF + 3*MLP[0]*MLP[1]) and KEEP == 1050939392                  # 1,050,939,392 也是 unsloth/llama-3-8b-bnb-4bit 的 safetensors 登记的 BF16 参数个数，那个文件 5,702,746,405 B
FULLGB = P8*16/1e9; BASE = P8*2/1e9; NF4 = 4 + 8/64 + 32/(64*256); Q4 = LIN*NF4/8/1e9; QK = KEEP*2/1e9; BASE4 = Q4 + QK; assert abs(BASE4 - 5.702746405) < 0.005; TR = LA*16/1e9; AD_MB = LA*2/1e6

# ———— 数字格式 ————
def dec(v, k=6, minus='-'):
    s = f'{float(v):.{k}f}'
    if '.' in s: s = s.rstrip('0').rstrip('.')
    if s in ('-0', ''): s = '0'
    return s.replace('-', minus)
m = lambda v, k=6: dec(v, k, '−')
pv = lambda v, k=6: ',\\ '.join(dec(a, k) for a in v)                          # 一行数，放进 KaTeX
pm = lambda M, k=6: '\\begin{pmatrix} ' + ' \\\\ '.join(' & '.join(dec(a, k) for a in r) for r in M) + ' \\end{pmatrix}'
col = lambda v: [[a] for a in v]
ci = lambda n: f'{n:,}'; ct = lambda n: f'{n:,}'.replace(',', '{,}')          # ct：公式里的千分位
N = {
    'W': pm(W), 'x1': pm(col(X1)), 'h1': pv(H1), 't1': pv(T1), 'd1': pv(D1), 'L0': dec(L0),
    'M': pm(G12), 'Bm': pm([[a, b] for a, b in zip(D1, D2)]), 'Am': pm([X1, X2]), 'h2': pv(H2), 't2': pv(T2), 'd2': pv(D2),
    'A0': pv(A0[0]), 'gB0': pv([r[0] for r in gB0]), 'B1': pv([r[0] for r in B_1]), 'dh1': pv(sub(i1[0]['h'], H1)), 'h1p': pv(i1[0]['h']), 'd1p': pv(i1[0]['d']), 'Lr1': dec(Lr1),
    'sq1': ' + '.join(dec(v*v) for v in i1[0]['d']), 'gB1': pv([r[0] for r in gB1]), 'B2': pv([r[0] for r in B_2]), 'back1': dec(i1[0]['back'][0]), 'gA1': pv(gA1[0]), 'A2': pv(A_2[0]),
    's2': dec(i2[0]['s'][0]), 'dh2': pv(sub(i2[0]['h'], H1), 3), 'Lr2': dec(Lr2, 3), 'left2': dec(100*abs(i2[0]['d'][0]/D1[0]), 0), 'ds2': ' + '.join(dec(a*b, 3) for a, b in zip(A_2[0], X1)),
    'LR0': dec(LR0), 'BR': pv([r[0] for r in BR]), 'BRs': pv([2*r[0] for r in BR]), 'dR': pv(ir[0]['d']), 'sqR': ' + '.join(dec(v*v) for v in ir[0]['d']), 'qback': dec(qi[0]['back'][0]),
    'L2_0': dec(C1[0]), 'floor': f'{float(FLOOR):.2f}', 'c1_20': f'{C1[20]:.2f}', 'c2_20': f'{C2[20]:.3f}',
    'EN': dec(EN), 'SG1': f'{SG1:.2f}', 'SG2': f'{SG2:.2f}', 'E1': f'{E1:.1f}', 'E2': f'{E2:.1f}', 'E1pc': f'{100*E1/float(EN):.0f}',
    'ad1': pv([r[0] for r in AD]), 'out1': pv(OUT1), 'out2': pv(OUT2),
    'ne4': f"{100*SN['dW']['e'][3]:.1f}", 'nr4': f"{100*SN['R']['e'][3]:.1f}", 'nw4': f"{100*SN['W']['e'][3]:.1f}", 'nkr': str(SN['R']['k90']),
    'nfull': ci(SN['nFull']), 'n1pc': f"{100*SN['nLora'][0]/SN['nFull']:.1f}",
    'mse0': f"{SN['mse']['base_B']:.2f}", 'mse1': f"{SN['mse']['lora'][0]*1e5:.1f}",
    'p8': ci(P8), 'att': ci(ATT), 'attf': ci(ATTF), 'lac': ct(LA), 'lall': ci(LALL), 'lapc': f'{100*LA/P8:.2f}', 'lallpc': f'{100*LALL/P8:.2f}', 'laM': f'{LA/1e6:.1f}', 'lallM': f'{LALL/1e6:.1f}',
    'loq': ci(lo(SH['q'])), 'lok': ci(lo(SH['k'])), 'lomt': ct(lo(MLP)), 'lom3': ci(3*lo(MLP)), 'allc': ci(ALL), 'attc': ct(ATT),
    'admb': f'{AD_MB:.0f}', 'many': f'{BASE + AD_MB*100/1e3:.1f}', 'many_full': f'{100*BASE:,.0f}'.replace(',', '{,}'),
    'full': f'{FULLGB:.1f}', 'base': f'{BASE:.2f}', 'tr': f'{TR:.2f}', 'tr3': f'{TR:.3f}', 'lomem': f'{BASE + TR:.1f}', 'tr64': f'{4*TR:.2f}', 'lomem64': f'{BASE + 4*TR:.1f}',
    'nf4': f'{NF4:.3f}', 'base4': f'{BASE4:.2f}', 'qmem': f'{BASE4 + TR:.1f}', 'keepB': f'{KEEP/1e9:.2f}', 'linB': f'{LIN/1e9:.2f}', 'keepY': f'{KEEP/1e8:.1f}', 'linY': f'{LIN/1e8:.1f}', 'q4': f'{Q4:.2f}', 'qk': f'{QK:.2f}',
}
N['wpchk'] = ' \\\\\n'.join('&' + ' '.join((('+ ' if k else '') if a*b >= 0 else '- ') + dec(abs(a*b)) if not (k == 0 and a*b < 0) else '{-}' + dec(-a*b) for k, (a, b) in enumerate(zip(row, X1))) + ' = ' + dec(sum(a*b for a, b in zip(row, X1))) for row in WP)

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 整讲配色：W 与全量微调 = warn 橙；B、A、ΔW（LoRA）= accent 蓝；差 δ 与梯度 = ok 绿；输入、坐标轴 = muted 灰
def C(v, op=None): return f'style="fill:var(--{v}){f";opacity:{op}" if op is not None else ""}"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{f";stroke-opacity:{op}" if op else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    """s 可以是字符串，或 [(文字, 样式)]：i = 斜体变量，s = 下标，si = 斜体下标，p = 上标，'' = 正体。"""
    extra = f' font-weight="{weight}"' if weight else ''
    if isinstance(s, str): inner = esc(s)
    else:
        inner = ''; off = 0
        for t, k in s:
            want = {'s': 4, 'si': 4, 'p': -6}.get(k, 0); dy = f' dy="{want - off}"' if want != off else ''; off = want
            st = ' font-style="italic"' if k == 'i' else (f' font-size="{size*0.72:.1f}"' + (' font-style="italic"' if k == 'si' else '') if k in ('s', 'si', 'p') else '')
            inner += f'<tspan{dy}{st}>{esc(t)}</tspan>'
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{inner}</text>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{max(h,1):.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None, fill=None):
    f = f'fill:var(--{col});fill-opacity:{fill}' if fill else 'fill:none'
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{f};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def grid(x, y, M, cw, ch, col, size=15, k=3, mx=None):
    """一张带数字的表：底色深浅按 |数| / 最大值，和实验 00、06 同一套画法。"""
    mx = float(mx or max(abs(v) for r in M for v in r) or 1); b = ''
    for i, r in enumerate(M):
        for j, v in enumerate(r):
            b += f'<rect x="{x+j*cw+1:.1f}" y="{y+i*ch+1:.1f}" width="{cw-2:.1f}" height="{ch-2:.1f}" rx="3" style="fill:var(--{col});fill-opacity:{0.06+0.34*abs(float(v))/mx:.2f}"/>'
            b += text(x+(j+.5)*cw, y+(i+.5)*ch+5.3, m(v, k), 'fg', size, 'middle')
    return b
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
i_ = lambda s: (s, 'i')
figs = {}

# 图 1：一层的输入、权重、输出、目标、差
b = ''; y0, c = 40, 40
def colhead(x, w, s, col): return text(x + w/2, 26, s, col, 16, 'middle')
b += colhead(8, 160, [i_('W')], 'warn') + grid(8, y0, W, 40, c, 'warn')
b += text(184, y0 + 86, '×', 'muted', 18, 'middle')
b += colhead(200, 40, [i_('x')], 'muted') + grid(200, y0, [[v] for v in X1], 40, c, 'muted')
b += text(256, y0 + 86, '=', 'muted', 18, 'middle')
b += colhead(272, 44, [('输出 ', ''), i_('h')], 'fg') + grid(272, y0, [[v] for v in H1], 44, c, 'muted')
b += colhead(346, 44, [('目标 ', ''), i_('t')], 'fg') + grid(346, y0, [[v] for v in T1], 44, c, 'muted')
b += colhead(420, 48, [('差 ', ''), i_('δ')], 'ok') + grid(420, y0, [[v] for v in D1], 48, c, 'ok')
figs['fig1'] = fig(480, y0 + 4*c + 8, '4 行 4 列的 W 乘 x 得到输出 h，和目标 t 相减得到差', b, '图 1　一层做的事。橙色是预训练好的 <i>W</i>，最右边绿色的一列是输出和目标的差，微调要把它变成 0。')

# 图 2 / 图 6：外积表（左边一列 × 上边一行）
def outerfig(u, v, un, vn, ucol, vcol, tcol, note, k=3, cw=58, ch=42):
    x0, y0 = 96, 66; b = text(x0 + 2*cw, 20, vn, vcol, 16, 'middle') + text(36, y0 + 2*ch + 6, un, ucol, 16, 'middle')
    b += grid(x0, y0 - 34, [v], cw, 28, vcol, 15, k) + grid(x0 - 46, y0, [[a] for a in u], 40, ch, ucol, 15, k)
    b += grid(x0, y0, outer(u, v), cw, ch, tcol, 15, k)
    for i, a in enumerate(u): b += text(x0 + 4*cw + 14, y0 + (i + .5)*ch + 5.5, note(a), 'fg', 16)
    return b, y0 + 4*ch + 8
b, h = outerfig(D1, X1, [i_('δ')], [i_('x')], 'ok', 'muted', 'ok', lambda a: [('= ', ''), i_('x'), (f' 的 {m(a)} 倍', '')])
figs['fig2'] = fig(480, h, '全量微调的梯度：左边一列是差，上边一行是 x，格子里是乘积，每一行都是 x 的倍数', b, '图 2　全量微调的梯度。每个格子 = 左边那个绿色的数 × 上边那个灰色的数。横着看，四行都是同一行 <i>x</i> 的倍数。')

# 图 3：两张秩 1 的表相加
b = ''; cw, ch, y0 = 34, 34, 40; xs = [8, 172, 336]
for x, M, hd in ((xs[0], G1, '第 1 条样本'), (xs[1], G2, '第 2 条样本'), (xs[2], G12, '加起来')):
    b += text(x + 2*cw, 24, hd, 'fg', 16, 'middle') + grid(x, y0, M, cw, ch, 'ok', 15, 3, 4) + box(x, y0 + 2*ch, 4*cw, ch, 'fg', 2, 4)
b += text(158, y0 + 2*ch + 6, '+', 'muted', 20, 'middle') + text(322, y0 + 2*ch + 6, '=', 'muted', 20, 'middle')
figs['fig3'] = fig(480, y0 + 4*ch + 8, '两条样本各自的梯度表相加', b, '图 3　两张秩 1 的表对应格子相加。看框住的第 3 行：(1, 2, −1, 2) + (0, 1, 1, 0) = (1, 3, 0, 2)。右边这张表的四行不再是同一行的倍数。')

# 图 4：两条路
b = ''; yt, yb = 62, 186
b += box(8, 104, 52, 40, 'muted', 1.6) + text(34, 130, [i_('x')], 'fg', 18, 'middle') + text(34, 164, '4 个数', 'muted', 15, 'middle')
b += box(150, yt - 40, 80, 80, 'warn', 2, 6, None, .16) + text(190, yt + 6, [i_('W')], 'fg', 20, 'middle')
b += text(244, yt - 22, '冻住，一个数都不改', 'warn', 15)
b += box(118, yb - 10, 80, 20, 'accent', 2, 4, None, .28) + text(158, yb + 30, [i_('A'), ('　1 × 4', '')], 'accent', 16, 'middle')
b += box(300, yb - 40, 20, 80, 'accent', 2, 4, None, .28) + text(334, yb + 34, [i_('B'), ('　4 × 1', '')], 'accent', 16)
b += box(230, yb - 16, 36, 32, 'accent', 1.6) + text(248, yb + 6, [i_('s')], 'accent', 17, 'middle') + text(248, yb + 34, '1 个数', 'muted', 15, 'middle')
b += arrow(60, 116, 146, yt + 6, 'muted') + arrow(60, 134, 114, yb - 4, 'accent') + arrow(198, yb, 227, yb, 'accent') + arrow(266, yb, 297, yb, 'accent')
b += f'<circle cx="404" cy="124" r="15" {S_("fg", 1.8)}/>' + text(404, 130, '+', 'fg', 20, 'middle')
b += arrow(230, yt, 392, 113, 'warn') + arrow(320, yb - 12, 392, 135, 'accent') + arrow(419, 124, 446, 124, 'fg') + text(460, 130, [i_('h')], 'fg', 18, 'middle')
b += text(322, yt + 20, [i_('Wx')], 'warn', 16) + text(362, yb - 8, [i_('B'), ('(', ''), i_('Ax'), (')', '')], 'accent', 16)
figs['fig4'] = fig(480, 230, '输入 x 走两条路：上面乘冻住的 W，下面先乘 A 再乘 B，两路相加得到 h', b, '图 4　LoRA 的一层。上面一路是原来的 <i>W</i>；下面蓝色一路先把 4 个数压成 1 个数 <i>s</i>，再展开回 4 个数，加到输出上。')

# 图 5：第一步，B 动、A 不动
b = ''; y0, cw, ch = 64, 54, 36
for x, M, cl, hd in ((8, B_0, 'accent', '起点'), (74, gB0, 'ok', '梯度'), (140, B_1, 'accent', '走一步')):
    b += text(x + cw/2, 52, hd, 'ok' if cl == 'ok' else 'muted', 15, 'middle') + grid(x, y0, M, cw, ch, cl, 15, 3)
b += text(101, 24, [i_('B')], 'accent', 18, 'middle')
xa = 246
b += text(xa + 2*cw, 24, [i_('A')], 'accent', 18, 'middle')
for y, M, cl, hd in ((y0 - 4, A_0, 'accent', '起点'), (y0 + 50, gA0, 'ok', '梯度：全是 0'), (y0 + 104, A_1, 'accent', '走一步：没动')):
    b += text(xa, y - 4, hd, 'ok' if cl == 'ok' else 'muted', 15) + grid(xa, y + 2, M, cw, 32, cl, 15, 3)
figs['fig5'] = fig(480, y0 + 4*ch + 8, '第一步：B 的梯度不是零，A 的梯度是零', b, '图 5　训练的第 1 步。<i>B</i> 收到了梯度，从 0 开始动；<i>A</i> 收到的梯度是 0，原地不动。')

b, h = outerfig([r[0] for r in B_1], A_1[0], [i_('B')], [i_('A')], 'accent', 'accent', 'accent', lambda a: [('= ', ''), i_('A'), (f' 的 {m(a)} 倍', '')])
figs['fig6'] = fig(480, h, '走一步之后 B 乘 A 得到的修正量', b, '图 6　训练走 1 步之后的 Δ<i>W</i> = <i>BA</i>。画法和图 2 一样：左边一列 × 上边一行。这次每一行都是 <i>A</i> 的倍数。')

# 折线图工具
def axes(x0, y0, w, h, xs, ys, X, Y, xl):
    b = ''
    for v in ys: b += f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x0+w}" y2="{Y(v):.1f}" {S_("line", 1)}/>' + text(x0 - 8, Y(v) + 5, m(v), 'muted', 15, 'end')
    for v in xs: b += text(X(v), y0 + h + 21, str(v), 'muted', 15, 'middle')
    return b + text(x0 + w, y0 + h + 42, xl, 'muted', 15, 'end')
def curve(vals, X, Y, col, w=2.6, op=None, dots=False, dash=None):
    b = f'<polyline points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))}" {S_(col, w, dash, op)}/>'
    if dots: b += ''.join(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="3.6" {C(col)}/>' for i, v in enumerate(vals))
    return b
x0, y0, w, h = 40, 38, 420, 190; X = lambda k: x0 + w*k/6; Y = lambda v: y0 + h*(1 - v/11)
b = text(8, 20, '损失', 'muted', 15) + axes(x0, y0, w, h, range(7), (0, 5, 10), X, Y, '走了几步')
b += curve(CUR['rand'], X, Y, 'warn', dots=True) + curve(CUR['zero'], X, Y, 'muted', dots=True) + curve(CUR['ok'], X, Y, 'accent', dots=True)
b += text(X(.5) + 4, Y(CUR['rand'][0]*.72), f'两个都随机：从 {m(CUR["rand"][0], 2)} 开始', 'warn', 15)
b += text(X(6), Y(3.5) - 10, '两个都是 0：一直停在 3.5', 'muted', 15, 'end') + text(X(3.4), Y(0) - 14, [i_('A'), (' 随机、', ''), i_('B'), (' 为 0', '')], 'accent', 15)
figs['fig7'] = fig(480, y0 + h + 48, '三种起点的损失随步数变化', b, '图 7　同一条样本、同样的学习率 0.1，只换起点。蓝线从预训练模型的 3.5 往下走；灰线永远不动；橙线还没开始训，损失就先涨到了 10.02。')

nst = 30; X = lambda k: x0 + w*k/nst; Y = lambda v: y0 + h*(1 - v/5.5)
b = text(8, 20, '损失', 'muted', 15) + axes(x0, y0, w, h, (0, 10, 20, 30), (0, 2.5, 5), X, Y, '走了几步')
b += curve(C1[:nst+1], X, Y, 'accent', 2.6, .5) + curve(C2[:nst+1], X, Y, 'accent', 2.6)
b += text(X(15), Y(C1[15]) - 12, [i_('r'), (f' = 1：停在 {float(FLOOR):.2f} 附近', '')], 'accent', 15) + text(X(20) + 6, Y(0) - 14, [i_('r'), (' = 2：降到 0', '')], 'accent', 15)
figs['fig8'] = fig(480, y0 + h + 48, '两条样本时秩 1 和秩 2 的损失曲线', b, '图 8　两条样本一起训。<i>r</i> = 1 卡在半路，<i>r</i> = 2 一直降到 0。')

# 图 9：小网络的奇异值谱（真实训练）
x0, y0, w, h = 44, 56, 420, 190; X = lambda i: x0 + (i + .5)/32*w; Y = lambda v: y0 + h*(1 - v)
b = rect(X(-.5), y0, X(3.5) - X(-.5), h, 'accent', 0, .1)
for v in (0, .5, 1): b += f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x0+w}" y2="{Y(v):.1f}" {S_("line", 1)}/>' + text(x0 - 8, Y(v) + 5, m(v), 'muted', 15, 'end')
for i in (1, 4, 8, 16, 24, 32): b += text(X(i - 1), y0 + h + 21, str(i), 'muted', 15, 'middle')
for key, cl in (('R', 'muted'), ('W', 'warn'), ('dW', 'accent')):
    s = SN[key]['s']; b += f'<polyline points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(s))}" {S_(cl, 2.2)}/>' + ''.join(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="2.8" {C(cl)}/>' for i, v in enumerate(s))
b += text(8, 20, [i_('σ'), ('i', 'si'), (' / ', ''), i_('σ'), ('1', 's')], 'muted', 16) + text(x0 + w, y0 + h + 42, '第几个奇异值', 'muted', 15, 'end')
b += rect(238, 14, 14, 4, 'accent', 2) + text(258, 21, [('Δ', ''), i_('W')], 'accent', 15) + rect(306, 14, 14, 4, 'warn', 2) + text(326, 21, [i_('W')], 'warn', 15) + rect(362, 14, 14, 4, 'muted', 2) + text(382, 21, '随机矩阵', 'muted', 15)
figs['fig9'] = fig(480, y0 + h + 48, '小网络里微调的改动、原来的权重、随机矩阵三者的奇异值', b, f'图 9　实验 02 里那个小网络的真实结果，每条线除以自己最大的奇异值。蓝线（微调的改动）掉得最快，左边有底色的前 4 个就占了 {N["ne4"]}% 的能量。')

# 图 10：α/r
b = ''; x0 = 150; sc = 600
rows = [([i_('r'), (' = 1', '')], [.2]), ([i_('r'), (' = 2，不除', '')], [.2, .2]), ([i_('r'), (' = 2，除以 2', '')], [.1, .1])]
for k, (hd, segs) in enumerate(rows):
    y = 14 + 50*k; b += text(x0 - 12, y + 21, hd, 'fg', 16, 'end'); x = x0
    for q, v in enumerate(segs):
        b += f'<rect x="{x+1:.1f}" y="{y}" width="{v*sc-2:.1f}" height="30" rx="3" style="fill:var(--accent);fill-opacity:{.75 if q == 0 else .4}"/>'; x += v*sc
    b += text(x + 8, y + 21, m(sum(segs)), 'accent', 16)
b += f'<line x1="{x0+.2*sc:.1f}" y1="6" x2="{x0+.2*sc:.1f}" y2="150" {S_("muted", 1.4, "4 4")}/>'
figs['fig10'] = fig(480, 158, '第一步之后第一个输出改了多少：r 等于 1、r 等于 2 不除、r 等于 2 除以 2', b, '图 10　用 Adam 走完第一步，第 1 个输出改了多少。每一段是一列 <i>B</i> 的贡献：两列就是两段，除以 <i>r</i> = 2 之后又回到虚线的位置。')

# 图 11：合并
b = ''; cw, ch = 46, 34; y1, y2 = 36, 212
b += text(8 + 2*cw, 24, [i_('W')], 'warn', 17, 'middle') + grid(8, y1, W, cw, ch, 'warn') + text(222, y1 + 2*ch + 6, '+', 'muted', 20, 'middle')
b += text(250 + 2*cw, 24, [('Δ', ''), i_('W'), (' = ', ''), i_('BA')], 'accent', 17, 'middle') + grid(250, y1, DW1, cw, ch, 'accent')
b += text(20, y2 + 2*ch + 6, '=', 'muted', 20, 'middle') + text(40 + 2*cw, y2 - 10, [i_('W'), ('′', '')], 'fg', 17, 'middle') + grid(40, y2, WP, cw, ch, 'warn')
b += text(242, y2 + 2*ch + 6, '×', 'muted', 18, 'middle') + text(278, y2 - 10, [i_('x')], 'muted', 17, 'middle') + grid(258, y2, [[v] for v in X1], 40, ch, 'muted')
b += text(316, y2 + 2*ch + 6, '=', 'muted', 20, 'middle') + text(360, y2 - 10, [i_('h')], 'fg', 17, 'middle') + grid(334, y2, [[v] for v in i1[0]['h']], 52, ch, 'muted')
figs['fig11'] = fig(480, y2 + 4*ch + 8, 'W 加上修正量得到合并后的权重，再乘 x', b, '图 11　把修正量逐格加进 <i>W</i>，得到一个同样大小的 <i>W</i>′。它乘 <i>x</i> 的结果，和两条路分开算完全一样。')

# 图 12：真实比例的形状
b = ''; S = 150; x0, y0 = 14, 34
b += text(x0 + S/2, 24, [i_('W')], 'warn', 17, 'middle') + box(x0, y0, S, S, 'warn', 2, 2, None, .18)
b += text(x0 + S/2, y0 + S/2 + 6, '4096 × 4096', 'fg', 16, 'middle') + text(x0 + S/2, y0 + S + 24, '16,777,216 个数', 'warn', 16, 'middle')
b += text(190, y0 + S/2 + 6, '+', 'muted', 22, 'middle') + rect(220, y0, 3, S, 'accent', 1) + text(221, 24, [i_('B')], 'accent', 17, 'middle') + text(221, y0 + S + 24, '4096 × 8', 'accent', 16, 'middle')
b += text(256, y0 + S/2 + 6, '×', 'muted', 20, 'middle') + rect(290, y0 + S/2 - 1.5, S, 3, 'accent', 1) + text(290 + S/2, y0 + S/2 - 14, [i_('A')], 'accent', 17, 'middle') + text(290 + S/2, y0 + S/2 + 26, '8 × 4096', 'accent', 16, 'middle')
b += text(270, y0 + S + 50, [i_('B'), ('、', ''), i_('A'), (' 一共 65,536 个数，是 ', ''), i_('W'), (' 的 0.39%', '')], 'accent', 16, 'middle')
figs['fig12'] = fig(480, y0 + S + 62, '4096 乘 4096 的 W 和 r 等于 8 的 B、A 的形状对比', b, '图 12　一个 4096 × 4096 的矩阵，配 <i>r</i> = 8 的 LoRA。<i>B</i>、<i>A</i> 的粗细已经画粗了约 10 倍，按真实比例，它们细得看不见。')

# 图 13：一个底座，很多个 LoRA
b = ''
b += box(150, 30, 170, 150, 'warn', 2, 8, None, .18) + text(235, 90, [('底座 ', ''), i_('W')], 'fg', 18, 'middle') + text(235, 116, f'{BASE:.2f} GB', 'warn', 17, 'middle') + text(235, 142, '只放一份', 'muted', 15, 'middle')
for k, (nm, y) in enumerate((('客服', 34), ('写 SQL', 90), ('翻译', 146))):
    on = k == 1; cl = 'accent' if on else 'muted'
    b += box(8, y, 84, 32, cl, 2 if on else 1.4, 6) + text(50, y + 21.5, nm, 'fg' if on else 'muted', 15, 'middle')
    b += rect(368, y + 2, 5, 28, 'accent', 1, None if on else .4) + rect(382, y + 13.5, 28, 5, 'accent', 1, None if on else .4) + text(420, y + 21.5, f'{AD_MB:.0f} MB', 'accent' if on else 'muted', 15)
b += arrow(92, 106, 146, 106, 'accent') + arrow(364, 106, 324, 106, 'accent')
b += text(50, 20, '请求', 'muted', 15, 'middle') + text(416, 20, [i_('B'), ('、', ''), i_('A')], 'muted', 15, 'middle')
figs['fig13'] = fig(480, 190, '一个底座配三个任务各自的 LoRA，请求来了选用对应的一对 B、A', b, '图 13　底座只有一份，每个任务带一对自己的 <i>B</i>、<i>A</i>。来了一个「写 SQL」的请求，就接上中间那一对。')

# 图 14：显存
b = ''; x0, sc = 84, 360/130
def bar(y, segs, tot):
    x = x0; s = ''
    for v, cl, op in segs: s += f'<rect x="{x:.1f}" y="{y}" width="{max(v*sc-1, 1.2):.1f}" height="34" rx="2" style="fill:var(--{cl});fill-opacity:{op}"/>'; x += v*sc
    return s + (text(x0 + 24*sc + 9, y + 23, tot, 'fg', 16) if tot else '')
b += text(x0 - 10, 63, '全量微调', 'fg', 16, 'end') + text(x0 - 10, 125, 'LoRA', 'fg', 16, 'end') + text(x0 - 10, 187, 'QLoRA', 'fg', 16, 'end')
b += bar(40, [(BASE, 'warn', .9), (BASE, 'warn', .65), (P8*12/1e9, 'warn', .35)], '')
b += text(x0 + 5, 62, '权重', 'bg', 15) + text(x0 + BASE*sc + 5, 62, '梯度', 'fg', 15) + text(x0 + (2*BASE + 80)/2*sc, 62, '优化器状态', 'fg', 15, 'middle')
b += text(x0 + 360, 30, f'{FULLGB:.1f} GB', 'warn', 16, 'end')
b += bar(102, [(BASE, 'warn', .9), (TR, 'accent', 1)], f'{BASE + TR:.1f} GB') + bar(164, [(BASE4, 'warn', .9), (TR, 'accent', 1)], f'{BASE4 + TR:.1f} GB')
for v, lab in ((24, '24 GB'), (80, '80 GB')):
    b += f'<line x1="{x0+v*sc:.1f}" y1="{84 if v == 24 else 36}" x2="{x0+v*sc:.1f}" y2="212" {S_("muted", 1.6, "5 4")}/>' + text(x0 + v*sc, 230, lab, 'muted', 15, 'middle')
figs['fig14'] = fig(480, 238, '全量微调、LoRA、QLoRA 三种做法的显存', b, f'图 14　Llama-3-8B 训练时的显存，不含激活值。LoRA 的可训练部分只有 {TR:.2f} GB，是橙条右端那一丝蓝色。两条虚线是一张 RTX 4090（24 GB）和一张 H100（80 GB）的容量。')

# ———— 输出 ————
fl = lambda M: [[float(v) for v in r] for r in M]
toy = {'W': fl(W), 'x': [list(map(float, X1)), list(map(float, X2))], 't': [list(map(float, T1)), list(map(float, T2))], 'd': [list(map(float, D1)), list(map(float, D2))], 'A': fl(A0), 'Br': fl(BR), 'eta': float(ETA), 'eta2': float(ETA2)}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False) + '\n')
LAB = ROOT / 'public/labs/lora/index.html'
lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab, '实验页缺 /*TOY*/ 标记'
LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([A-Za-z0-9_]+)\}\}', src))
for k, v in figs.items():
    assert '{{' + k + '}}' in src, k; src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[^}]*\}\}', src); left = [t for t in left if re.match(r'\{\{(n:|fig)', t)]
assert not left, left
(ROOT / 'src/content/blog/lora.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items()}, ensure_ascii=False, indent=0))
print('没用到的占位符：', sorted(set(N) - used))
print('曲线', {k: [round(v, 4) for v in c] for k, c in CUR.items()}, 'r1', [round(v, 3) for v in C1[:31:5]], 'r2', [round(v, 4) for v in C2[:31:5]], 'floor', float(FLOOR))
