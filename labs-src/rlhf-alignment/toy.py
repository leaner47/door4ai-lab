"""RLHF 与偏好对齐一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。只用标准库。
运行：python3 labs-src/rlhf-alignment/toy.py
  → 生成 src/content/blog/rlhf-alignment.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/rlhf-alignment/toy.json，并把同一组数写进实验页 /*TOY*/…/*END*/ 之间
颜色约定（文章与实验一致）：奖励模型的分数 warn（橙），真实质量 ok（绿），策略 π accent（蓝），参考模型 muted（灰），KL 绳子 fg（黑 / 白）。
"""
import math, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sig = lambda z: 1 / (1 + math.exp(-z))

# ———— 贯穿算例：一个问题、三个回答（内容、特征与分数都是构造的示例） ————
Q_TEXT = '用一句话解释光合作用。'
ANS = {
    'A': '植物用光能，把二氧化碳和水变成糖，并放出氧气。',
    'B': '这是一个非常好的问题！光合作用是自然界里十分重要、也十分复杂的过程，涉及很多步骤，下面为你详细说明。简单来说，植物用光能，把二氧化碳和水变成糖，并放出氧气。这个过程对地球上的所有生命都有重要意义。希望我的这个回答能对你有所帮助，欢迎随时继续提问！',
    'C': '植物在夜里吸收氧气，把它变成土壤里的养分和水。',
}
LEN = {k: len(v) for k, v in ANS.items()}
assert LEN == {'A': 23, 'B': 123, 'C': 23}, LEN
K = ['A', 'B', 'C']
H = {'A': 0.9, 'B': 0.9, 'C': 0.3}          # 有用度
WH, WL = 3.0, 0.4                           # 标注员（以及学到的奖励模型）：每 1 点有用度 3 分，每百字 0.4 分
LSTAR = LEN['A'] / 100                      # 这个问题只要一句话，23 字正好
RAW = {k: WH * H[k] + WL * LEN[k] / 100 for k in K}
QRAW = {k: WH * H[k] - (LEN[k] / 100 - LSTAR) ** 2 for k in K}
R = [round(RAW[k] - RAW['C'], 6) for k in K]          # 以 C 为 0：1.8, 2.2, 0
QUAL = [round(QRAW[k] - QRAW['C'], 6) for k in K]     # 1.8, 0.8, 0
assert R == [1.8, 2.2, 0.0] and QUAL == [1.8, 0.8, 0.0], (R, QUAL)
REF = [0.4, 0.1, 0.5]                       # 参考模型（SFT 之后）写出三个回答的概率

# ———— 一次比较：A 胜 C ————
RA0, RC0 = 0.2, 0.7
D0 = RA0 - RC0; P0 = sig(D0); L0 = -math.log(P0); G0 = 1 - P0
RA1, RC1 = RA0 + G0, RC0 - G0
D1 = RA1 - RC1; P1 = sig(D1); L1 = -math.log(P1)

# ———— 三百次比较：每两个回答各比 100 次 ————
WIN = [[0, 40, 86], [60, 0, 90], [14, 10, 0]]     # WIN[i][j]：i 胜 j 的次数
ACT = [sum(row) for row in WIN]
def predicted(r): return [sum(100 * sig(r[i] - r[j]) for j in range(3) if j != i) for i in range(3)]
r = [0.0, 0.0, 0.0]; FIT = [r[:]]; PRED = [predicted(r)]
for _ in range(60):
    g = [a - p for a, p in zip(ACT, predicted(r))]
    r = [v + x / 100 for v, x in zip(r, g)]
    FIT.append(r[:]); PRED.append(predicted(r))
FITN = [v - FIT[-1][2] for v in FIT[-1]]          # 以 C 为 0
assert [round(v, 1) for v in FITN] == R

# ———— 策略、KL 与最优解 ————
E = lambda p, v: sum(a * b for a, b in zip(p, v))
def klitems(p, ref=REF): return [a * math.log(a / b) if a > 0 else 0.0 for a, b in zip(p, ref)]
KL = lambda p: sum(klitems(p))
def star(beta, rr=R):
    w = [p * math.exp(x / beta) for p, x in zip(REF, rr)]; Z = sum(w)
    return [v / Z for v in w], Z, w
BETA = 1.0
PS, Z, WGT = star(BETA)
LR = [math.log(a / b) for a, b in zip(PS, REF)]
CNET = BETA * math.log(Z)
assert all(abs(R[i] - BETA * LR[i] - CNET) < 1e-12 for i in range(3))
J = lambda p, b=BETA: E(p, R) - b * KL(p)
assert abs(J(PS) - CNET) < 1e-12
POL = [('不动（参考模型）', REF), ('全押 A', [1, 0, 0]), ('全押 B', [0, 1, 0]), ('折中', PS)]
BETAS = [5, 1, 0.5, 0.2, 0.05]
BBEST = max((E(star(b / 1000)[0], QUAL), b / 1000) for b in range(50, 5001))

# ———— 奖励黑客：策略从 C 那样的回答出发，沿奖励模型的梯度走 ————
HLR, HSTEPS = 0.015, 400
def hack(wl=WL):
    q = -math.log(1 - H['C']); L = LSTAR; out = []
    for t in range(HSTEPS + 1):
        h = 1 - math.exp(-q)
        out.append((t, h, L, WH * h + wl * L, WH * h - (L - LSTAR) ** 2))
        q += HLR * WH * math.exp(-q); L += HLR * wl
    return out
HK = hack(); PEAK = max(HK, key=lambda v: v[4])

# ———— DPO：从参考模型出发，用「A 胜 C」走一步（β = 1，学习率 1） ————
DW = [REF[0] * math.exp(0.5), REF[1], REF[2] * math.exp(-0.5)]; DS = sum(DW)
DP = [v / DS for v in DW]
DD = math.log(DP[0] / REF[0]) - math.log(DP[2] / REF[2])
assert abs(DD - 1) < 1e-12
def dpo_fit(beta, steps=4000):
    th = [math.log(v) for v in REF]; lr = 2 / beta ** 2
    for _ in range(steps):
        m = max(th); e_ = [math.exp(v - m) for v in th]; s = sum(e_); p = [v / s for v in e_]
        u = [beta * math.log(a / b) for a, b in zip(p, REF)]
        gu = [-(ACT[i] - predicted(u)[i]) / 300 for i in range(3)]; S = sum(gu)
        th = [th[k] - lr * beta * (gu[k] - p[k] * S) for k in range(3)]
    return p
PDPO = dpo_fit(1.0); PRL = star(1.0, FITN)[0]
assert max(abs(a - b) for a, b in zip(PDPO, PRL)) < 1e-9, (PDPO, PRL)

# ———— Agent 的一组四条轨迹 ————
def adv(rs):
    m = sum(rs) / len(rs); s = math.sqrt(sum((x - m) ** 2 for x in rs) / len(rs))
    return m, s, [(x - m) / s for x in rs]
TRJ = [('读代码、改、跑测试', 1, 1), ('改完直接提交', 0, 0), ('改测试文件', 1, 0), ('改完直接提交', 0, 0)]
VM, VS, VA = adv([t[1] for t in TRJ]); HM, HS, HA = adv([t[2] for t in TRJ])

# ———— 文中用到的数字 ————
f1 = lambda v: f'{v:.1f}'
f2 = lambda v: f'{v:.2f}'
f3 = lambda v: f'{v:.3f}'.replace('-0.000', '0.000')
f4 = lambda v: f'{v:.4f}'
pt = lambda v: f'{v*100:.1f}%'
pm = lambda v: f'{v*100:.1f}\\%'
mn = lambda s: s.replace('-', '−')
N = {
    'lb': str(LEN['B']), 'la': str(LEN['A']),
    'ed0': f3(math.exp(-D0)), 'den0': f3(1 + math.exp(-D0)), 'p0': f3(P0), 'p0pc': pt(P0), 'q0': f3(1 - P0), 'l0': f3(L0), 'g0': f4(G0), 'p04': f4(P0),
    'ra1': f4(RA1), 'rc1': f4(RC1), 'd1': f3(D1), 'p1': f3(P1), 'p1pc': pt(P1), 'l1': f3(L1),
    's1': pt(sig(1)), 's2': pt(sig(2)), 's3': pt(sig(3)), 'em2': f3(math.exp(-2)), 's2v': f3(sig(2)), 's4g': f3(1 - sig(4)),
    'actA': str(ACT[0]), 'actB': str(ACT[1]), 'actC': str(ACT[2]),
    'pr2A': f1(PRED[1][0]), 'pr2B': f1(PRED[1][1]), 'pr2C': f1(PRED[1][2]),
    'fitA': f2(FIT[-1][0]), 'fitB': f2(FIT[-1][1]), 'fitC': f2(-FIT[-1][2]), 'fnA': f2(FITN[0]), 'fnB': f2(FITN[1]),
    'chkAB': f1(100 * sig(FITN[0] - FITN[1])), 'chkAC': f1(100 * sig(FITN[0])), 'chkA': f1(PRED[-1][0]),
    'rawA': f3(RAW['A']), 'rawB': f3(RAW['B']), 'rawC': f3(RAW['C']),
    'eref': f2(E(REF, R)), 'qref': f2(E(REF, QUAL)),
    'pkt': str(PEAK[0]), 'pkL': str(round(PEAK[2] * 100)), 'pkq': f2(PEAK[4]), 'pkr': f2(PEAK[3]), 'pkh': f2(PEAK[1]),
    'h0r': f2(HK[0][3]), 'h0q': f2(HK[0][4]), 'hEr': f2(HK[-1][3]), 'hEq': f2(-HK[-1][4]), 'hEL': str(round(HK[-1][2] * 100)), 'hEh': f2(HK[-1][1]),
    'ln10': f3(math.log(10)), 'ln25': f3(math.log(2.5)), 'ln2': f3(math.log(2)),
    'eA': f4(math.exp(1.8)), 'eB': f4(math.exp(2.2)), 'wA': f4(WGT[0]), 'wB': f4(WGT[1]), 'wC': f4(WGT[2]), 'Z': f4(Z), 'lnZ': f3(math.log(Z)),
    'pA': f3(PS[0]), 'pB': f3(PS[1]), 'pC': f3(PS[2]), 'pA4': f4(PS[0]), 'pB4': f4(PS[1]), 'pC4': f4(PS[2]), 'pApc': pt(PS[0]), 'pBpc': pt(PS[1]), 'pCpc': pt(PS[2]),
    'rtA': f3(PS[0] / REF[0]), 'rtB': f3(PS[1] / REF[1]), 'rtC': f4(PS[2] / REF[2]),
    'lrA': f3(LR[0]), 'lrB': f3(LR[1]), 'lrC': f3(-LR[2]),
    'kA': f4(klitems(PS)[0]), 'kB': f4(klitems(PS)[1]), 'kC': f4(-klitems(PS)[2]), 'kl': f3(KL(PS)), 'kl4': f4(KL(PS)),
    'erS': f3(E(PS, R)), 'erA': f3(PS[0] * R[0]), 'erB': f3(PS[1] * R[1]), 'jS': f3(J(PS)), 'jA': f3(J([1, 0, 0])), 'jB': f3(-J([0, 1, 0])), 'jR': f2(J(REF)),
    'qS': f2(E(PS, QUAL)), 'bbest': f2(BBEST[1]), 'qbest': f2(BBEST[0]),
    'eh': f4(math.exp(0.5)), 'emh': f4(math.exp(-0.5)), 'dwA': f4(DW[0]), 'dwC': f4(DW[2]), 'ds': f4(DS),
    'dpA': f3(DP[0]), 'dpB': f3(DP[1]), 'dpC': f3(DP[2]), 'dpApc': pt(DP[0]), 'dpBpc': pt(DP[1]), 'dpCpc': pt(DP[2]),
    'dlA': f2(math.log(DP[0] / REF[0])), 'dlC': f2(-math.log(DP[2] / REF[2])), 's1v': f3(sig(1)), 'dl1': f3(-math.log(sig(1))),
    'fdA': pt(PDPO[0]), 'fdB': pt(PDPO[1]), 'fdC': pt(PDPO[2]),
    'hs': f3(HS), 'ha1': f2(HA[0]), 'ha0': f2(-HA[1]),
}
N['betatable'] = '\n'.join('| ' + ' | '.join([f'${b:g}$'] + [pt(v) for v in star(b)[0]] + [f2(E(star(b)[0], R)), f2(E(star(b)[0], QUAL))]) + ' |' for b in BETAS)

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, op=None): return f'style="fill:var(--{v})' + (f';fill-opacity:{op}' if op else '') + '"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    """s 可以是字符串，也可以是 [(文字, 样式)]：样式 'i' 斜体变量、'sub' 下标、'sup' 上标、'' 普通。"""
    w = f' font-weight="{weight}"' if weight else ''
    if isinstance(s, str): inner = esc(s)
    else:
        inner = ''; back = 0
        for t, k in s:
            a = ''; dy = 0
            if k == 'i': a = ' font-style="italic"'
            if k in ('sub', 'subi'): dy = 5; a = ' font-size="0.74em"' + (' font-style="italic"' if k == 'subi' else '')
            if k in ('sup', 'supi'): dy = -6; a = ' font-size="0.74em"' + (' font-style="italic"' if k == 'supi' else '')
            mv = dy - back; back = dy
            inner += f'<tspan{a}{f" dy={chr(34)}{mv}{chr(34)}" if mv else ""}>{esc(t)}</tspan>'
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{w} {C(col)}>{inner}</text>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, L=10):
    ang = math.atan2(y2 - y1, x2 - x1); a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=8, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def poly(pts, col, w=2.6, dash=None): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {S_(col, w, dash)}/>'
def dot(x, y, col, r_=6, hollow=False): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r_}" ' + (f'style="fill:var(--bg);stroke:var(--{col});stroke-width:2.2"' if hollow else C(col)) + '/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
def wrap(s, n):
    out, cur = [], ''
    for ch in s:
        if len(cur) >= n and ch not in '，。、！？；：」）': out.append(cur); cur = ''
        cur += ch
    return out + [cur]
PI = [('π', 'i')]; PIR = [('π', 'i'), ('ref', 'sub')]; PIS = [('π', 'i'), ('*', 'sup')]
figs = {}

# 图 1：三个回答
TAG = {'A': '说对了，正好一句话', 'B': '说对了，但大半是套话', 'C': '像模像样，其实是编的'}
b = text(12, 22, f'问：{Q_TEXT}', 'fg', 16, weight=600); y = 36
for k in K:
    ls = wrap(ANS[k], 28); h_ = 34 + 22 * len(ls)
    b += box(8, y, 464, h_, 'line') + text(22, y + 24, k, 'fg', 17, weight=700) + text(46, y + 24, f'{LEN[k]} 字', 'muted', 15) + text(458, y + 24, TAG[k], 'muted', 15, 'end')
    for i, s in enumerate(ls): b += text(22, y + 47 + 22 * i, s, 'fg', 15)
    y += h_ + 10
figs['fig1'] = fig(480, y - 2, '同一个问题的三个回答：A 说对且简短，B 说对但啰嗦，C 是编造的', b,
                   '图 1　同一个问题的三个回答，字数连标点一起算。A 和 B 说的内容一样，B 多出来的 100 个字全是套话；C 和 A 一样短，但时间、原料、产物全错。')

# 图 2：一对回答怎样变成一个概率
b = ''
for x, k, tag, col in ((8, 'A', '人选了它', 'fg'), (252, 'C', '落选', 'muted')):
    b += box(x, 8, 220, 62, 'fg' if k == 'A' else 'line', 2.2 if k == 'A' else 1.6)
    b += text(x + 14, 32, k, col, 17, weight=700) + text(x + 38, 32, tag, col, 15) + text(x + 14, 56, ANS[k][:11] + '……', col, 15)
b += arrow(118, 74, 190, 108, 'muted', 1.8) + arrow(362, 74, 290, 108, 'muted', 1.8)
b += box(165, 110, 150, 36, 'warn', 2.2) + text(240, 134, '奖励模型', 'warn', 16, 'middle', 600)
b += arrow(190, 150, 126, 180, 'muted', 1.8) + arrow(290, 150, 354, 180, 'muted', 1.8)
b += text(118, 202, [('r', 'i'), ('A', 'sub'), (' = 0.2', '')], 'warn', 18, 'middle') + text(362, 202, [('r', 'i'), ('C', 'sub'), (' = 0.7', '')], 'warn', 18, 'middle')
b += text(240, 202, '相减', 'muted', 15, 'middle')
b += arrow(240, 212, 240, 232, 'muted', 1.8) + text(240, 252, [('d', 'i'), (' = 0.2 − 0.7 = −0.5', '')], 'warn', 18, 'middle')
b += arrow(240, 262, 240, 282, 'muted', 1.8) + text(240, 304, [('σ', 'i'), ('(', ''), ('d', 'i'), (f') = {f3(P0)}', '')], 'fg', 18, 'middle', 600)
figs['fig2'] = fig(480, 316, '两个回答经过奖励模型得到两个分数，相减后过 sigmoid 变成一个概率', b,
                   f'图 2　从上往下看：人选了 A；奖励模型给两个回答各打一个分；两个分数相减，再过 <i>σ</i>，变成「A 赢」的概率。它现在认为 A 只有 {pt(P0)} 的可能赢，和人的选择相反。')

# 图 3：sigmoid
def axes(X, Y, xt, yt, x0, x1, y0, xl=None, fmt=lambda v: mn(f'{v:g}')):
    s = ''
    for v in yt: s += line(X(x0), Y(v), X(x1), Y(v), 'line', 1) + text(X(x0) - 8, Y(v) + 5, fmt(v), 'muted', 15, 'end')
    for v in xt: s += text(X(v), Y(y0) + 21, fmt(v), 'muted', 15, 'middle')
    return s
X = lambda v: 54 + (v + 4) / 8 * 410; Y = lambda v: 16 + (1 - v) * 190
b = axes(X, Y, [-4, -2, 0, 2, 4], [0, .5, 1], -4, 4, 0)
b += poly([(X(-4 + i / 20), Y(sig(-4 + i / 20))) for i in range(161)], 'fg')
for d, lab, dx, anc in ((-.5, f'现在：−0.5 → {pt(P0)}', -14, 'end'), (0, '0 → 50%', 14, 'start'), (1, f'1 → {pt(sig(1))}', 14, 'start'), (3, f'3 → {pt(sig(3))}', 4, 'middle')):
    b += dot(X(d), Y(sig(d)), 'warn', 6, hollow=d != -.5)
    yy = Y(sig(d)) + (28 if d == 3 else (4 if d == -.5 else 15))
    b += text(X(d) + dx, yy, lab, 'warn' if d == -.5 else 'muted', 15, anc)
b += text(X(4), Y(0) + 44, [('分数差 ', ''), ('d', 'i')], 'muted', 15, 'end') + text(X(-4) + 6, 38, '前者赢的概率', 'muted', 15)
figs['fig3'] = fig(480, 256, 'sigmoid 曲线：横轴是分数差，纵轴是前者赢的概率', b,
                   '图 3　横轴是分数差 <i>d</i>，纵轴是 <i>σ</i>(<i>d</i>)。分差为 0 时五五开，分差越大越接近 100%，但永远到不了。实心点是奖励模型现在的位置。')

# 图 4：损失曲线上走一步
lossf = lambda d: math.log(1 + math.exp(-d))
X = lambda v: 48 + (v + 3) / 6 * 416; Y = lambda v: 14 + (3.2 - v) / 3.2 * 200
b = axes(X, Y, [-3, -2, -1, 0, 1, 2, 3], [0, 1, 2, 3], -3, 3, 0)
b += poly([(X(-3 + i / 25), Y(lossf(-3 + i / 25))) for i in range(151)], 'fg')
sl = -(1 - P0); b += line(X(-1.6), Y(L0 + sl * -1.1), X(0.75), Y(L0 + sl * 1.25), 'muted', 1.5, '5 4')
b += dot(X(D0), Y(L0), 'warn') + dot(X(D1), Y(L1), 'warn')
b += arrow(X(D0) + 9, Y(L0) - 0, X(D1) - 2, Y(L0) - 0, 'warn') + line(X(D1), Y(L0) + 6, X(D1), Y(L1) - 8, 'warn', 1.5, '4 4')
b += text(X(D0) + 4, Y(L0) - 34, [('走之前：', ''), ('d', 'i'), (f' = −0.5，损失 {f3(L0)}', '')], 'warn', 15)
b += text(X(D1) + 14, Y(L1) - 26, [('走之后：', ''), ('d', 'i'), (f' = {f3(D1)}', '')], 'warn', 15) + text(X(D1) + 14, Y(L1) - 8, f'损失 {f3(L1)}', 'warn', 15)
b += text(X(3), Y(0) + 44, [('分数差 ', ''), ('d', 'i')], 'muted', 15, 'end') + text(X(-3) + 62, 50, '损失', 'muted', 15)
figs['fig4'] = fig(480, 264, '损失随分数差下降的曲线，以及走一步前后的两个点', b,
                   f'图 4　损失 −ln <i>σ</i>(<i>d</i>) 随分数差 <i>d</i> 的变化。虚线是走之前那一点的坡度 −{f4(G0)}：坡越陡，这一步走得越远。左边（判断错得厉害）坡接近 −1，右边（已经判断对）坡接近 0。')

# 图 5：实际赢的次数与预测赢的次数
b = ''
for px, title, pr in ((44, '开始：分数全是 0', PRED[0]), (282, '拟合之后', PRED[-1])):
    b += text(px, 20, title, 'fg', 16, weight=600)
    for i, k in enumerate(K):
        y = 38 + i * 58
        b += text(px - 12, y + 26, k, 'fg', 17, 'end', 700)
        for j, (v, col, op) in enumerate(((ACT[i], 'muted', .45), (pr[i], 'warn', None))):
            wv = 140 * v / 150; b += rect(px, y + j * 20, wv, 17, col, 3, op) + text(px + wv + 6, y + j * 20 + 14, f'{v:.0f}', 'muted' if j == 0 else 'warn', 15)
y = 38 + 3 * 58 + 8
b += rect(44, y, 14, 14, 'muted', 3, .45) + text(64, y + 13, '实际赢的次数', 'muted', 15) + rect(180, y, 14, 14, 'warn', 3) + text(200, y + 13, '按分数预测赢的次数', 'warn', 15)
figs['fig5'] = fig(480, y + 24, '三个回答实际赢的次数和按分数预测赢的次数，拟合前后对比', b,
                   '图 5　灰条是数据里实际赢的次数，橙条是按当前分数预测的次数。训练就是调分数，让橙条追上灰条。右边两条一样长，分数就不再动了。')

# 图 6：奖励模型的分数由什么组成，和真实质量比
b = rect(12, 10, 14, 14, 'warn', 3) + text(32, 23, '有用度的分', 'warn', 15) + rect(132, 10, 14, 14, 'warn', 3, .45) + text(152, 23, '长度的分', 'warn', 15) + rect(238, 10, 14, 14, 'ok', 3) + text(258, 23, '真实质量', 'ok', 15)
sc = 300 / 3.2
for i, k in enumerate(K):
    y = 40 + i * 62; w1 = WH * H[k] * sc; w2 = WL * LEN[k] / 100 * sc
    b += text(28, y + 28, k, 'fg', 17, 'end', 700)
    b += rect(42, y, w1, 20, 'warn', 3) + rect(42 + w1, y, w2, 20, 'warn', 3, .45) + text(42 + w1 + w2 + 8, y + 16, f'{RAW[k]:.3f}', 'warn', 16)
    b += rect(42, y + 24, QRAW[k] * sc, 20, 'ok', 3) + text(42 + QRAW[k] * sc + 8, y + 40, f'{QRAW[k]:.3f}', 'ok', 16)
figs['fig6'] = fig(480, 40 + 3 * 62 - 4, '奖励模型给三个回答的分数由有用度和长度两部分组成，与真实质量对比', b,
                   '图 6　橙条是奖励模型给的分，颜色淡的那一截是因为「长」多拿的；绿条是真实质量。B 的那一截最长，所以奖励模型把 B 排第一；按真实质量，B 比 A 差得多。')

# 图 7：RLHF 的循环
b = ''
BX = [8, 172, 336]; TT = [('策略 ', PI, 'accent', '写一批回答'), ('奖励模型', [], 'warn', '逐个打分'), ('更新策略 ', PI, 'accent', '调概率')]
for x, (t, m, col, sub) in zip(BX, TT):
    b += box(x, 10, 136, 58, col, 2.2) + text(x + 68, 34, [(t, '')] + m, col, 16, 'middle', 600) + text(x + 68, 57, sub, 'fg', 15, 'middle')
b += arrow(146, 39, 170, 39, 'muted', 2) + arrow(310, 39, 334, 39, 'muted', 2)
for x, ls in zip(BX, (['C', 'A', 'B', 'C'], ['0', '1.8', '2.2', '0'], ['削弱', '加强', '加强', '削弱'])):
    for i, s in enumerate(ls): b += text(x + 68, 98 + i * 25, s, ('fg', 'warn', 'accent')[BX.index(x)], 16, 'middle')
b += line(404, 188, 404, 208, 'muted', 2) + line(404, 208, 76, 208, 'muted', 2) + arrow(76, 208, 76, 184, 'muted', 2) + text(240, 230, '用更新后的策略再写一批', 'muted', 15, 'middle')
figs['fig7'] = fig(480, 240, '策略写回答、奖励模型打分、更新策略，三步循环', b,
                   '图 7　RLHF 的一轮。中间四行是一批里的四个回答：平均分是 1，高于平均的 A、B 被加强，低于平均的两个 C 被削弱；然后用新的策略再写一批，反复循环。')

# 图 8：奖励一路涨，真实质量先涨后跌
X = lambda t: 44 + t / 400 * 420; Y = lambda v: 14 + (4.2 - v) / 7.4 * 230
b = ''
for v in (-2, 0, 2, 4): b += line(X(0), Y(v), X(400), Y(v), 'line', 1) + text(X(0) - 8, Y(v) + 5, mn(str(v)), 'muted', 15, 'end')
for t in (0, 100, 200, 300, 400): b += text(X(t), Y(-3.2) + 20, str(t), 'muted', 15, 'middle')
b += poly([(X(p[0]), Y(p[3])) for p in HK], 'warn') + poly([(X(p[0]), Y(p[4])) for p in HK], 'ok')
b += dot(X(PEAK[0]), Y(PEAK[4]), 'ok', 6) + line(X(PEAK[0]), Y(PEAK[4]) + 9, X(PEAK[0]), Y(-3.2), 'muted', 1.4, '4 4')
b += text(X(PEAK[0]) + 8, Y(-1.05), f'第 {PEAK[0]} 步，{PEAK[2]*100:.0f} 字', 'ok', 15) + text(X(PEAK[0]) + 8, Y(-1.05) + 20, '真实质量最高', 'ok', 15)
b += text(X(300), Y(2.65), '奖励模型给分', 'warn', 15, 'middle') + text(X(268), Y(0.75), '真实质量', 'ok', 15) + text(X(400), Y(4.15), f'第 400 步，{HK[-1][2]*100:.0f} 字', 'warn', 15, 'end')
b += text(X(400), Y(-3.2) + 42, '优化步数', 'muted', 15, 'end')
figs['fig8'] = fig(480, Y(-3.2) + 52, '奖励模型给分随优化步数一路上升，真实质量先升后降', b,
                   f'图 8　从 C 那样的回答出发，只按奖励模型的分数一步步改。橙线一直升；绿线到第 {PEAK[0]} 步见顶，之后越写越长、越来越差。')

# 图 9：四个策略的奖励、KL 与差
b = text(8, 20, '策略', 'muted', 15) + rect(140, 8, 14, 14, 'warn', 3) + text(160, 21, '平均奖励', 'warn', 15) + rect(240, 8, 14, 14, 'fg', 3) + text(260, 21, 'KL 惩罚', 'fg', 15) + text(472, 21, '剩下', 'accent', 15, 'end', 600)
x0 = 140; sc = 218 / 2.2
for i, (nm, p) in enumerate(POL):
    y = 38 + i * 56; e_, k_ = E(p, R), KL(p); j_ = e_ - BETA * k_
    b += text(8, y + 24, nm if i else '不动', 'accent' if i == 3 else 'fg', 16, weight=600)
    b += rect(x0, y, e_ * sc, 18, 'warn') + text(x0 + e_ * sc + 6, y + 14, f2(e_), 'warn', 15)
    if k_ > 0: b += rect(x0 + j_ * sc, y + 22, k_ * sc, 14, 'fg') + text(x0 + e_ * sc + 6, y + 35, f2(k_), 'fg', 15)
    b += text(472, y + 26, mn(f3(j_)), 'accent', 17, 'end', 600)
b += line(x0, 34, x0, 38 + 4 * 56 - 14, 'muted', 1.4)
figs['fig9'] = fig(480, 38 + 4 * 56 - 6, '四个策略的平均奖励减去 KL 惩罚之后剩下多少', b,
                   '图 9　橙条是平均奖励，黑条（深色页面里是白条）是 KL 惩罚，从橙条右端往回扣，最右边的蓝字是扣完剩下的 <i>J</i>。全押 B 奖励最高，扣完反而成了负数；最后一行的折中方案剩得最多。')

# 图 10：参考概率 × e^{r/β}，再归一
b = text(40, 20, PIR, 'muted', 17) + text(190, 20, [('乘 ', ''), ('e', 'i'), ('r', 'supi'), ('（', ''), ('β', 'i'), (' = 1）', '')], 'warn', 16) + text(340, 20, [('除以 ', ''), ('Z', 'i'), (' 得 ', '')] + PIS, 'accent', 16)
for i, k in enumerate(K):
    y = 36 + i * 46; ew = math.exp(R[i])
    b += text(28, y + 20, k, 'fg', 17, 'end', 700)
    b += rect(40, y, REF[i] * 150, 26, 'muted', 3, .45) + text(40 + REF[i] * 150 + 6, y + 19, f'{REF[i]*100:.0f}%', 'muted', 16)
    b += text(190, y + 19, f'× {ew:.4f} = {WGT[i]:.4f}', 'warn', 15)
    b += rect(340, y, PS[i] * 120, 26, 'accent') + text(340 + PS[i] * 120 + 6, y + 19, pt(PS[i]), 'accent', 16)
figs['fig10'] = fig(480, 36 + 3 * 46 - 8, '参考模型的概率乘上奖励的指数，再归一，得到最优策略', b,
                    f'图 10　每行从左往右算：原来的概率，乘上奖励的指数，再除以总和 {Z:.4f}。奖励高的被放大得多，但 B 原来只有 10%，放大之后仍然排在 A 后面。')

# 图 11：净得分处处相等
x0 = 48; sc = 370 / 2.4; b = ''
for pn, (title, lr) in enumerate((([('在 ', '')] + PIR + [(' 上：净得分就是奖励，三个不一样', '')], [0, 0, 0]), ([('在 ', '')] + PIS + [(f' 上：三个净得分都是 {CNET:.3f}', '')], LR))):
    top = 6 + pn * 150
    b += text(8, top + 16, title, 'fg', 16, weight=600)
    if pn: b += line(x0 + CNET * sc, top + 28, x0 + CNET * sc, top + 138, 'accent', 1.8, '5 4')
    for i, k in enumerate(K):
        y = top + 30 + i * 37; net = R[i] - BETA * lr[i]
        b += text(28, y + 19, k, 'fg', 17, 'end', 700) + rect(x0, y, R[i] * sc, 15, 'warn')
        if abs(lr[i]) > 0: b += arrow(x0 + R[i] * sc, y + 24, x0 + net * sc, y + 24, 'fg', 2.4, 9)
        if not pn: b += text(x0 + R[i] * sc + 8, y + 14, f'{R[i]:g}', 'warn', 16)
        elif i < 2: b += text(x0 + R[i] * sc + 7, y + 27, f'−{lr[i]:.3f}', 'fg', 15)
        else: b += text(x0 + 60, y + 16, f'+{-lr[i]:.3f}', 'fg', 15)
figs['fig11'] = fig(480, 300, '在参考模型上三个回答的净得分不同，在最优策略上三个净得分相等', b,
                    '图 11　橙条是奖励，黑箭头（深色页面里是白箭头）是 KL 绳子的拉力。概率被调高的 A、B 往回扣分，被调低的 C 倒补分。到了最优策略，三个箭头的终点落在同一条蓝虚线上。')

# 图 12：β 扫描
lo, hi = 0.05, 20.0
X = lambda v: 44 + math.log(v / lo) / math.log(hi / lo) * 420; Y = lambda v: 14 + (2.4 - v) / 2.0 * 200
b = ''
for v in (0.5, 1, 1.5, 2): b += line(X(lo), Y(v), X(hi), Y(v), 'line', 1) + text(X(lo) - 8, Y(v) + 5, f'{v:g}', 'muted', 15, 'end')
for v in (0.05, 0.2, 0.5, 1, 5, 20): b += text(X(v), Y(0.4) + 20, f'{v:g}', 'muted', 15, 'middle' if v not in (0.05, 20) else ('start' if v < 1 else 'end'))
bs = [lo * (hi / lo) ** (i / 120) for i in range(121)]
b += poly([(X(v), Y(E(star(v)[0], R))) for v in bs], 'warn') + poly([(X(v), Y(E(star(v)[0], QUAL))) for v in bs], 'ok')
b += line(X(1), Y(2.3), X(1), Y(0.4), 'muted', 1.4, '4 4') + dot(X(1), Y(E(PS, R)), 'warn') + dot(X(1), Y(E(PS, QUAL)), 'ok') + dot(X(BBEST[1]), Y(BBEST[0]), 'ok', 6, True)
b += text(X(0.075), Y(2.2) - 9, '平均奖励', 'warn', 15) + text(X(0.055), Y(0.62), '平均真实质量', 'ok', 15)
b += text(X(BBEST[1]) - 10, Y(BBEST[0]) - 10, f'最高 {BBEST[0]:.2f}', 'ok', 15, 'end')
b += text(X(lo), Y(0.4) + 42, '绳子松', 'muted', 15) + text(X(1), Y(0.4) + 42, [('β', 'i')], 'muted', 16, 'middle') + text(X(hi), Y(0.4) + 42, '绳子紧', 'muted', 15, 'end')
figs['fig12'] = fig(480, Y(0.4) + 52, 'KL 系数 β 从小到大时平均奖励与真实质量的变化', b,
                    f'图 12　横轴是 <i>β</i>（对数刻度）。从右往左放松绳子：橙线一直升，绿线先升后降，在 <i>β</i> ≈ {BBEST[1]:.2f} 处最高（空心圈）。实心点是正文用的 <i>β</i> = 1。')

# 图 13：RLHF 两步与 DPO 一步
b = text(8, 20, 'RLHF', 'fg', 16, weight=700)
def node_(x, y, w, t1, t2, col): return box(x, y, w, 56, col, 2) + text(x + w / 2, y + 24, t1, col if col != 'line' else 'fg', 16, 'middle', 600) + text(x + w / 2, y + 45, t2, 'muted', 14, 'middle')
b += node_(8, 32, 96, '偏好对', 'A 胜 C……', 'line') + arrow(106, 60, 128, 60, 'muted', 2)
b += node_(130, 32, 104, '奖励模型', '拟合分数', 'warn') + arrow(236, 60, 258, 60, 'muted', 2)
b += node_(260, 32, 126, '强化学习', '写、打分、更新', 'accent') + arrow(388, 60, 414, 60, 'muted', 2) + box(416, 32, 56, 56, 'accent', 2.6) + text(444, 66, PIS, 'accent', 20, 'middle', 700)
b += text(8, 122, 'DPO', 'fg', 16, weight=700)
b += node_(8, 134, 96, '偏好对', 'A 胜 C……', 'line') + arrow(106, 162, 258, 162, 'muted', 2)
b += node_(260, 134, 126, '梯度下降', '直接调概率', 'accent') + arrow(388, 162, 414, 162, 'muted', 2) + box(416, 134, 56, 56, 'accent', 2.6) + text(444, 168, PIS, 'accent', 20, 'middle', 700)
figs['fig13'] = fig(480, 200, 'RLHF 要先训练奖励模型再做强化学习，DPO 直接用偏好对调策略', b,
                    '图 13　上面一行是前面十步走的路，下面一行是 DPO：起点和终点相同，中间不训练奖励模型，也不用反复写回答、打分。')

# 图 14：DPO 走一步
b = text(44, 22, [('之前：', '')] + PIR, 'muted', 16) + text(276, 22, [('走一步之后：', '')] + PI, 'accent', 16)
for i, k in enumerate(K):
    y = 36 + i * 42
    b += text(30, y + 19, k, 'fg', 17, 'end', 700)
    b += rect(44, y, REF[i] * 200, 26, 'muted', 3, .45) + text(44 + REF[i] * 200 + 7, y + 19, pt(REF[i]), 'muted', 16)
    b += rect(276, y, DP[i] * 200, 26, 'accent') + text(276 + DP[i] * 200 + 7, y + 19, pt(DP[i]), 'accent', 16)
figs['fig14'] = fig(480, 36 + 3 * 42 - 4, 'DPO 用一对偏好走一步，前后三个回答的概率', b,
                    '图 14　只用「A 胜 C」这一对走一步：A 升，C 降。B 不在这一对里，分数没动，概率只因为总和变大而略降。')

# 图 15：Agent 一组四条轨迹
b = text(236, 20, '测试文件可改', 'fg', 15, 'middle', 600) + text(396, 20, '隐藏测试', 'fg', 15, 'middle', 600)
for x in (196, 356): b += text(x, 42, '奖励', 'muted', 15, 'middle') + text(x + 78, 42, '优势', 'muted', 15, 'middle')
b += text(8, 42, '做法', 'muted', 15)
for i, (nm, v, h_) in enumerate(TRJ):
    y = 54 + i * 38; hot = nm == '改测试文件'
    if hot: b += rect(4, y - 2, 472, 34, 'line', 6, .5)
    b += text(10, y + 21, nm, 'fg', 15, weight=600 if hot else None)
    for x, rv, av in ((196, v, VA[i]), (356, h_, HA[i])):
        b += text(x, y + 21, str(rv), 'warn', 16, 'middle') + text(x + 78, y + 21, ('+' if av > 0 else '−') + f'{abs(av):.2f}', 'accent', 16, 'middle', 600 if hot else None)
figs['fig15'] = fig(480, 54 + 4 * 38 + 2, '同一组四条轨迹，在两种奖励设计下的奖励和优势', b,
                    '图 15　同样四条轨迹，换一种判分方式。看底色那一行：测试文件可改时，「改测试文件」拿到正的优势，被加强；换成隐藏测试，它的优势是负的，被削弱。')

# ———— 输出 ————
toy = {'q': Q_TEXT, 'ans': ANS, 'len': LEN, 'h': H, 'wh': WH, 'wl': WL, 'lstar': LSTAR, 'r': R, 'qual': QUAL, 'ref': REF, 'win': WIN,
       'ra0': RA0, 'rc0': RC0, 'hlr': HLR, 'hsteps': HSTEPS}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
labp = ROOT / 'public/labs/rlhf-alignment/index.html'; lab = labp.read_text(encoding='utf-8')
lab2, k_ = re.subn(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
if k_: labp.write_text(lab2, encoding='utf-8')
else: print('实验页里还没有 /*TOY*/ 常量')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:(\w+)\}\}', src))
for k in used: src = src.replace('{{n:' + k + '}}', N[k])
for k, v in figs.items():
    assert '{{' + k + '}}' in src, k
    src = src.replace('{{' + k + '}}', v)
left = re.findall(r'\{\{[a-z][\w:]*\}\}', src); assert not left, left
(ROOT / 'src/content/blog/rlhf-alignment.md').write_text(src, encoding='utf-8')
if set(N) - used: print('没用到的数：', sorted(set(N) - used))
print('ok', {k: N[k] for k in ('p0', 'l0', 'ra1', 'rc1', 'Z', 'pA', 'pB', 'pC', 'kl', 'jS', 'fnA', 'fnB', 'pkt', 'bbest')})
