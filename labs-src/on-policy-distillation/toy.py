"""在线蒸馏一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/on-policy-distillation/toy.py
  → 生成 src/content/blog/on-policy-distillation.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/on-policy-distillation/toy.json，并把它和 core.js 写进实验页 /*TOY*/…/*END*/、/*CORE*/…/*END CORE*/ 之间
训练类的结果（图 7、8、12）由 run_core.mjs 在 node 里跑 core.js 得到，和实验页是同一份代码。
记号：p 是老师，q 是学生（和蒸馏那一讲相同）。只用 Python 标准库。
"""
import math, json, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLUG = 'on-policy-distillation'
ln = math.log
def softmax(z):
    m = max(z); e = [math.exp(v - m) for v in z]; s = sum(e); return [v / s for v in e]
def kl(x, y): return sum(a * ln(a / b) for a, b in zip(x, y) if a > 0)
CORE = json.loads(subprocess.run(['node', str(HERE / 'run_core.mjs')], capture_output=True, text=True, check=True).stdout)

# ———— 第一到三步：一个位置，两个候选 ————
CAND = ['36', '32']
P = [0.95, 0.05]            # 老师（示意）
Q = [0.70, 0.30]            # 学生（示意）
NP = 100                    # 各写 100 篇
A_T, R_T = P[0], 0.90       # 老师每步写对的概率、写错以后回头改的概率
R_S = 0.05                  # 学生写错以后回头改的概率
assert (CORE['T']['a'], CORE['T']['r'], CORE['S0']['a'], CORE['S0']['r']) == (A_T, R_T, Q[0], R_S)
def chain(a, r, K):
    out = [1.0]
    for _ in range(K): out.append(out[-1] * a + (1 - out[-1]) * r)
    return out
CH_NO = chain(A_T, 0.0, 20); CH_T = chain(A_T, R_T, 20)

# ———— 第四、五步：得分 ————
S = [ln(P[i] / Q[i]) for i in range(2)]
# 学生写的一整篇（切分和推理模型那一讲相同；概率为示意，32 与它后面的「。」取自上面的数）
SENT = [('3', .90, .88), ('箱', .99, .98), ('是', .80, .78), ('12', .97, .95), ('×', .96, .92), ('3', .99, .97), ('=', .99, .98), ('32', P[1], Q[1]), ('。', round(1 - R_T, 2), round(1 - R_S, 2)),
        ('吃掉', .92, .90), ('7', .99, .98), ('个', .99, .98), ('，', .95, .94), ('32', .93, .91), ('−', .98, .95), ('7', .99, .97), ('=', .99, .98), ('25', .97, .93), ('。', .96, .95),
        ('答案', .92, .90), ('是', .98, .97), ('25', .98, .96)]
SC = [ln(p / q) for _, p, q in SENT]
I_BAD, I_GO, I_ANS = 7, 8, 17
REST = [s for i, s in enumerate(SC) if i not in (I_BAD, I_GO)]

# ———— 第六步：平均与两个方向的 KL ————
MEAN = sum(Q[i] * S[i] for i in range(2)); REV = kl(Q, P); FWD = kl(P, Q)
assert abs(MEAN + REV) < 1e-12

# ———— 第七步：走一步 ————
Z0 = [ln(Q[0] / Q[1]), 0.0]
VOTE = [S[0] * (1 - Q[0]), S[1] * (0 - Q[0])]        # 写出 36 / 写出 32 时，投给「36」那一格的票
G = Q[0] * VOTE[0] + Q[1] * VOTE[1]
Z1 = [Z0[0] + G, Z0[1] - G]; Q1 = softmax(Z1)
STEP = CORE['step']; assert abs(STEP[1] - Q1[0]) < 1e-9
ONE = [softmax([Z0[0] + v, -v])[0] for v in VOTE]    # 只抽到一个字就更新

# ———— 第十步：两个方向的脾气 ————
OPT = ['乘法', '混写', '加法']
PP = [0.48, 0.04, 0.48]
def shape(t): return [t * t, 2 * t * (1 - t), (1 - t) ** 2]
T1, T2 = 0.5, 0.9
QA, QB = shape(T1), shape(T2)
FA = [PP[i] * ln(PP[i] / QA[i]) for i in range(3)]; FB = [PP[i] * ln(PP[i] / QB[i]) for i in range(3)]
RA = [QA[i] * ln(QA[i] / PP[i]) for i in range(3)]; RB = [QB[i] * ln(QB[i] / PP[i]) for i in range(3)]
TBEST = CORE['bestR'][1]; QBEST = shape(TBEST)

# ———— 数字 ————
f2 = lambda v: f'{v:.2f}'
f3 = lambda v: f'{v:.3f}'
f4 = lambda v: f'{v:.4f}'
pt = lambda v: f'{v*100:.1f}%'
pi = lambda v: f'{v*100:.0f}%'
TR = CORE['train']
N = {
    'nT': f'{NP*P[1]:.0f}', 'nS': f'{NP*Q[1]:.0f}',
    'no2': f4(CH_NO[2]), 'no10': f3(CH_NO[10]), 'no20': f3(CH_NO[20]), 'no10pc': pt(CH_NO[10]), 'no20pc': pt(CH_NO[20]),
    't2': f4(CH_T[2]), 't3': f4(CH_T[3]), 't3a': f4(CH_T[2] * A_T), 't3b': f4((1 - CH_T[2]) * R_T), 't2off': f4(1 - CH_T[2]), 'tinf': pt(CH_T[20]),
    'tok100': pt(0.99 ** 100), 'tok100f': f3(0.99 ** 100),
    's36': f3(S[0]), 's32': f3(-S[1]), 'ratio36': f3(P[0] / Q[0]), 'ratio32': f3(P[1] / Q[1]), 'over': f3(-ln(.95 / .99)),
    'sgo': f3(-SC[I_GO]), 'sans': f3(SC[I_ANS]), 'pgo': f2(SENT[I_GO][1]), 'qgo': f2(SENT[I_GO][2]), 'pans': f2(SENT[I_ANS][1]), 'qans': f2(SENT[I_ANS][2]),
    'restmax': f2(max(REST)), 'restmin': f2(min(REST)), 'nsent': str(len(SENT)), 'nrest': str(len(REST)),
    'm36': f3(Q[0] * S[0]), 'm32': f3(-Q[1] * S[1]), 'mean': f3(-MEAN), 'rev': f3(REV), 'fwd': f4(FWD),
    'fw36': f4(P[0] * S[0]), 'fw32': f4(-P[1] * S[1]),
    'z36': f3(Z0[0]), 'v36': f3(VOTE[0]), 'v32': f3(VOTE[1]), 'gv36': f3(Q[0] * VOTE[0]), 'gv32': f3(Q[1] * VOTE[1]), 'g': f3(G),
    'z36x': f4(Z0[0]), 'gx': f4(G), 'z36bx': f4(Z1[0]), 'ez36b': f3(math.exp(Z1[0])), 'ez32b': f3(math.exp(Z1[1])), 'ezsum': f3(math.exp(Z1[0]) + math.exp(Z1[1])), 'ez36': f3(math.exp(Z0[0])),
    'q1': f3(Q1[0]), 'q1pc': pt(Q1[0]), 'w1pc': pt(Q1[1]), 'q5pc': pt(STEP[5]), 'q10pc': pt(STEP[10]),
    'one36': pt(ONE[0]), 'one32': pt(ONE[1]), 'one36z': f3(Z0[0] + VOTE[0]), 'one36y': f3(VOTE[0]),
    # 训练
    'q_rs': f2(R_S), 'f0': pt(TR['copy']['F'][0]),
    **{f'{k}{i}': pt(TR[m]['F'][i]) for k, m in (('cp', 'copy'), ('gr', 'grade'), ('sh', 'show'), ('fu', 'full')) for i in (10, 20, 50, 100, 200)},
    **{f'{k}{i}{x}': pt(TR[m][c][i]) for k, m in (('cp', 'copy'), ('gr', 'grade')) for i in (20, 200) for x, c in (('a', 'A'), ('r', 'R'), ('lo', 'lo'), ('hi', 'hi'))},
    'cp20v': f'{TR["copy"]["V"][20]:.1f}', 'gr20v': f'{TR["grade"]["V"][20]:.1f}',
    # 两个方向
    'r_fa': f3(sum(FA)), 'r_fb': f3(sum(FB)), 'r_ra': f3(sum(RA)), 'r_rb': f3(sum(RB)),
    'tbest': f3(TBEST), 'tbmix': pt(QBEST[1]), 'tbmul': pt(QBEST[0]), 'tbadd': pt(QBEST[2]), 'tbkl': f3(CORE['bestR'][0]),
    'lt1': f2(T1), 'lt2': f2(T2),
    # 两位老师
    'sq50m': pt(CORE['seq'][50][0]), 'sq50c': pt(CORE['seq'][50][1]), 'sq100m': pt(CORE['seq'][100][0]), 'sq100c': pt(CORE['seq'][100][1]),
    'sq50b': f3(CORE['seq'][50][2]), 'sq100z': f3(-(CORE['seq'][100][2] + CORE['seq'][100][3])), 'sq100b': f3(CORE['seq'][100][2]).replace('-', '−'), 'sq100u': f2(-CORE['seq'][100][3]),
    'sqdrop': f3(CORE['seq'][50][2] - (CORE['seq'][100][2] + CORE['seq'][100][3])), 'sqhalf': f3((CORE['seq'][50][2] - (CORE['seq'][100][2] + CORE['seq'][100][3])) / 2),
    'mx100m': pt(CORE['mix'][100][0]), 'mx100c': pt(CORE['mix'][100][1]), 'mx100b': f2(CORE['mix'][100][2]), 'mx100u': f2(-CORE['mix'][100][3]),
    'fx100m': pt(CORE['fix'][100][0]), 'fx150m': pt(CORE['fix'][150][0]), 'fx150c': pt(CORE['fix'][150][1]),
    'omc': pt(CORE['onlyM'][100][1]),
    'gpu': f'{17920/1800:.1f}',
}
def rows(a, b):
    return '\n'.join(f'| {OPT[i]} | ${a[i]:.2f}$ | $\\ln({a[i]:.2f}/{b[i]:.2f}) = {ln(a[i]/b[i]):.3f}$ | ${a[i]*ln(a[i]/b[i]):.3f}$ |' for i in range(3))
for nm, a, b in (('tfa', PP, QA), ('tfb', PP, QB), ('tra', QA, PP), ('trb', QB, PP)): N[nm] = rows(a, b)
for nm, arr in (('fa', FA), ('fb', FB), ('ra', RA), ('rb', RB)):
    for i in range(3): N[f'{nm}{i}'] = f'{arr[i]:.3f}'
    N[f'{nm}sum'] = ' '.join((('+ ' if arr[i] >= 0 else '- ') if i else ('' if arr[i] >= 0 else '-')) + f'{abs(arr[i]):.3f}' for i in range(3))

# ———— SVG 小工具：颜色只用 CSS 变量。老师 = accent 蓝，学生 = ok 绿，写错 / 扣分 = warn 橙 ————
TC, SCOL, BAD = 'accent', 'ok', 'warn'
def C(v, op=None): return f'style="fill:var(--{v}){";fill-opacity:"+str(op) if op else ""}"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{";stroke-opacity:"+str(op) if op else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def mt(x, y, parts, col='fg', size=16, anchor='start', weight=None):   # 变量斜体：[('KL(', ''), ('p', 'i'), …]
    b = ''.join(f'<tspan font-style="italic">{esc(s)}</tspan>' if k == 'i' else f'<tspan>{esc(s)}</tspan>' for s, k in parts)
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{b}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0.8):.1f}" height="{max(h,0.8):.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.8, rx=8, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def tbox(x, y, w, h, s, col): return box(x, y, w, h, col) + text(x + w/2, y + h/2 + 5.5, s, col, 15, 'middle')
def poly(pts, col, w=2.5, dash=None, op=None): return f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" {S_(col, w, dash, op)}/>'
def dot(x, y, col, r=4.5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
def sg(v, d=3): return (f'{v:+.{d}f}').replace('-', '−')
figs = {}

# 图 1：各写 100 篇，橙色是写成 32 的
b = ''
for x0, name, nbad, col in ((22, '老师写 100 篇', round(NP*P[1]), TC), (258, '学生写 100 篇', round(NP*Q[1]), SCOL)):
    b += text(x0, 22, name, col, 16, weight=600)
    for i in range(100):
        r, c = divmod(i, 10); isbad = i >= 100 - nbad
        b += rect(x0 + c*20, 36 + r*20, 16, 16, BAD if isbad else 'line', 3)
    b += text(x0, 262, f'写成「32」的：{nbad} 篇', BAD, 16)
figs['fig1'] = fig(480, 274, '老师和学生各写一百篇，写成 32 的分别是五篇和三十篇', b,
                   f'图 1　一格是一篇，橙色是第一步写成「32」的。右边学生会遇到 {NP*Q[1]:.0f} 次的情形，左边的范文里只有 {NP*P[1]:.0f} 次。')

# 图 2：没有错的概率随步数
X0, X1, Y0, Y1 = 52, 392, 20, 190
X = lambda k: X0 + (X1 - X0) * k / 20
Y = lambda v: Y1 - (Y1 - Y0) * v
b = line(X0, Y1, X1, Y1) + line(X0, Y0, X0, Y1)
for v, t in ((1, '100%'), (.5, '50%'), (0, '0')): b += text(X0 - 6, Y(v) + 5, t, 'muted', 14, 'end')
b += line(X0, Y(.5), X1, Y(.5), 'line', 1, '3 4')
for k in (0, 5, 10, 15, 20): b += text(X(k), Y1 + 20, str(k), 'muted', 14, 'middle')
b += text(X1 + 14, Y1 + 20, '步', 'muted', 14)
for ch, col, lab in ((CH_T, TC, '会回头改'), (CH_NO, SCOL, '不会回头改')):
    b += poly([(X(k), Y(v)) for k, v in enumerate(ch)], col)
    b += ''.join(dot(X(k), Y(v), col, 2.6) for k, v in enumerate(ch))
    b += text(X1 + 8, Y(ch[20]) - 4, pt(ch[20]), col, 16, weight=600) + text(X1 + 8, Y(ch[20]) + 15, lab, col, 14)
figs['fig2'] = fig(480, 218, '两条曲线：会回头改的稳在百分之九十四点七，不会回头改的一路降到百分之三十五点八', b,
                   f'图 2　纵轴是「写到第几步，卷面上还没有错」的概率。两条线每一步写对的概率都是 95%，差别只在写错以后会不会回头改。')

# 图 3：两种分工
b = text(10, 24, '离线：老师写，学生抄', TC, 16, weight=600)
b += tbox(10, 38, 118, 40, '老师写范文', TC) + arrow(132, 58, 176, 58, 'muted') + tbox(180, 38, 118, 40, '学生照抄', SCOL)
b += text(10, 122, '在线：学生写，老师批', SCOL, 16, weight=600)
b += tbox(10, 136, 118, 40, '学生自己写', SCOL) + arrow(132, 156, 176, 156, 'muted') + tbox(180, 136, 118, 40, '老师逐字打分', TC)
b += arrow(302, 156, 346, 156, 'muted') + tbox(350, 136, 118, 40, '学生改一点', SCOL)
b += line(409, 180, 409, 206, 'muted', 2.2) + line(409, 206, 69, 206, 'muted', 2.2) + arrow(69, 206, 69, 181, 'muted')
b += text(239, 226, '改完接着写，再批', 'muted', 14, 'middle')
figs['fig3'] = fig(480, 236, '离线蒸馏是老师写学生抄，在线蒸馏是学生写老师打分学生改再写', b,
                   '图 3　蓝框是老师做的事，绿框是学生做的事。下面一行是一个圈：学生每改一次，写出来的东西就变一点，老师批的永远是它现在的样子。')

# 图 4：两个字的得分
b = rect(76, 10, 14, 14, TC, 3) + text(95, 22, '老师', TC, 14) + rect(140, 10, 14, 14, SCOL, 3) + text(159, 22, '学生', SCOL, 14) + text(386, 22, '得分', 'muted', 14, 'middle')
cx, sc_ = 386, 44
for i, t in enumerate(CAND):
    y = 38 + i*70
    b += text(62, y + 28, t, 'fg', 18, 'end', weight=600)
    for j, (v, col) in enumerate(((P[i], TC), (Q[i], SCOL))):
        b += rect(76, y + j*23, 150*v, 19, col) + text(76 + 150*v + 7, y + j*23 + 15, f2(v), col, 15)
    w_ = abs(S[i]) * sc_; col = TC if S[i] > 0 else BAD
    b += rect(cx if S[i] > 0 else cx - w_, y + 9, w_, 24, col, 3)
    b += text(cx + w_ + 7 if S[i] > 0 else cx + 8, y + 27, sg(S[i]), col, 16, 'start', weight=600)
b += line(cx, 30, cx, 158, 'muted', 1.4)
figs['fig4'] = fig(480, 166, '36 和 32 两个字上老师和学生的概率，以及算出来的得分', b,
                   '图 4　左边是老师和学生写这个字的概率，右边是得分 ln(<i>p</i>/<i>q</i>)。蓝色向右是加分，橙色向左是扣分。')

# 图 5：一整句逐字的得分，灰色是强化学习给的
b = text(8, 20, '老师打的分：', 'fg', 14) + rect(94, 8, 14, 14, BAD, 3) + text(113, 20, '扣', BAD, 14) + rect(136, 8, 14, 14, TC, 3) + text(155, 20, '加', TC, 14) + rect(196, 8, 14, 14, 'line', 3) + text(215, 20, '强化学习：整篇一个 −1', 'muted', 14)
cw = 42.4
def sentrow(i0, i1, ytok, scale=34):
    s = ''; base = ytok + 12
    s += line(6, base, 474, base, 'line', 1.2)
    for c, i in enumerate(range(i0, i1)):
        x = 6 + c*cw; mid = x + cw/2; t, p, q = SENT[i]; big = i in (I_BAD, I_GO)
        s += text(mid, ytok, t, BAD if big else 'fg', 16, 'middle', weight=600 if big else None)
        s += rect(mid + 1, base, 12, scale*1.0, 'line', 2)
        v = SC[i]; hgt = max(abs(v)*scale, 1.5)
        s += rect(mid - 13, base if v < 0 else base - hgt, 12, hgt, BAD if v < 0 else TC, 2)
        if big: s += text(mid + 1, base + hgt + 16, sg(v, 2), BAD, 14, 'middle')
        if i == I_ANS: s += text(mid + 1, base + scale + 16, sg(v, 2), TC, 14, 'middle')
    return s
b += sentrow(0, 11, 56) + sentrow(11, 22, 192)
figs['fig5'] = fig(480, 268, '学生写的一篇解答，每个字的得分画成一根柱子', b,
                   f'图 5　学生写错的一篇，{len(SENT)} 个字，每个字左边一根是老师打的分，右边灰色一根是强化学习给的。老师的分几乎全落在「32」和它后面的句号上；灰色的每根都一样长（各字的概率是示意数字）。')

# 图 6：走一步
b = text(92, 22, '更新前', 'muted', 15) + text(292, 22, '走一步之后', 'muted', 15)
for i, t in enumerate(CAND):
    y = 36 + i*50; b += text(76, y + 20, t, 'fg', 18, 'end', weight=600)
    for x0, q in ((92, Q[i]), (292, Q1[i])):
        col = SCOL if i == 0 else BAD
        b += rect(x0, y, 120*q, 28, col)
        b += line(x0 + 120*P[i], y - 5, x0 + 120*P[i], y + 33, TC, 2.4)
        b += text(x0 + 120*q - 8, y + 20, pt(q), 'bg', 15, 'end', weight=600) if q > .5 else text(x0 + max(120*q, 120*P[i]) + 8, y + 20, pt(q), col, 15)
b += line(92, 148, 92, 164, TC, 2.4) + text(100, 162, '老师的概率', TC, 14)
figs['fig6'] = fig(480, 172, '更新前后学生写 36 和 32 的概率', b,
                   f'图 6　学生写「36」和「32」的概率，竖线是老师的概率。走一步，写错的概率从 {pt(Q[1])} 降到 {pt(Q1[1])}。')

# 图 7：只看抽到的字 vs 整个词表（20 个学生）
def fanpanel(x0, title, runs, w, op):
    Wd, top, bot = 176, 44, 184; ylo, yhi = 0.65, 1.0
    XX = lambda k: x0 + Wd*k/20; YY = lambda v: bot - (bot - top)*(v - ylo)/(yhi - ylo)
    s = text(x0, 22, title, 'fg', 15, weight=600) + line(x0, bot, x0 + Wd, bot) + line(x0, top, x0, bot)
    for v in (.7, .8, .9, 1.0): s += text(x0 - 6, YY(v) + 5, pi(v), 'muted', 13, 'end')
    s += line(x0, YY(P[0]), x0 + Wd, YY(P[0]), TC, 1.6, '5 4')
    for r in runs: s += poly([(XX(k), YY(v)) for k, v in enumerate(r)], SCOL, w, None, op)
    s += text(x0, bot + 19, '0', 'muted', 13, 'middle') + text(x0 + Wd, bot + 19, '20 步', 'muted', 13, 'end')
    return s
b = fanpanel(46, '只看写出来的那个字', CORE['fan']['one'], 1.4, .75) + fanpanel(292, '看整个词表', [CORE['fan']['full']], 2.8, 1)
figs['fig7'] = fig(480, 212, '二十个学生各走二十步，只看写出来的字时曲线散开，看整个词表时只有一条线', b,
                   '图 7　20 个学生从 70% 出发，每步只写一个字。纵轴是写「36」的概率，虚线是老师的 95%。左边每个学生走的路都不一样，有的一步冲过头；右边 20 条线完全重合。')

# 图 8：真的训一次
NMAX = 100
X0, X1, Y0, Y1 = 52, 460, 16, 206
X = lambda k: X0 + (X1 - X0) * k / NMAX
Y = lambda v: Y1 - (Y1 - Y0) * v
b = line(X0, Y1, X1, Y1) + line(X0, Y0, X0, Y1)
for v, t in ((1, '100%'), (.5, '50%'), (0, '0')): b += text(X0 - 6, Y(v) + 5, t, 'muted', 14, 'end')
for k in (0, 20, 50, 100): b += text(X(k), Y1 + 20, str(k) if k < 100 else '100 篇', 'muted', 14, 'middle' if k < 100 else 'end')
for md, col in (('copy', TC), ('grade', SCOL)):
    tr = TR[md]; up = [(X(k), Y(tr['hi'][k])) for k in range(NMAX + 1)]; dn = [(X(k), Y(tr['lo'][k])) for k in range(NMAX, -1, -1)]
    b += f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in up + dn)}" {C(col, .16)}/>'
for md, col in (('copy', TC), ('grade', SCOL)):
    b += poly([(X(k), Y(TR[md]['F'][k])) for k in range(NMAX + 1)], col, 2.8) + dot(X(20), Y(TR[md]['F'][20]), col)
b += line(X(20), Y(TR['copy']['F'][20]) + 8, X(20), Y1, 'line', 1.2, '3 4')
b += text(X(20) + 12, Y(.70), f'20 篇：抄范文 {pt(TR["copy"]["F"][20])}', TC, 15)
b += text(X(20) + 12, Y(.58), f'20 篇：在线批改 {pt(TR["grade"]["F"][20])}', SCOL, 15)
figs['fig8'] = fig(480, 234, '两种训法下十步题做对率随篇数的变化', b,
                   '图 8　横轴是练过的篇数，纵轴是 10 步的题最后做对的概率。蓝线抄老师的范文，绿线自己写、老师逐字打分。线是 200 个学生的平均，浅色带是中间 80% 的学生。')

# 图 9：老师和两种学生
def tri(x0, title, vals, col, sub):
    s = text(x0 + 66, 20, title, col, 16, 'middle', weight=600)
    base = 176
    s += line(x0 - 4, base, x0 + 136, base)
    for i, v in enumerate(vals):
        x = x0 + i*46; hgt = 160*v; c = BAD if i == 1 else col
        s += rect(x + 3, base - hgt, 36, hgt, c, 3) + text(x + 21, base - hgt - 6, f2(v), c, 15, 'middle')
        s += text(x + 21, base + 19, OPT[i], BAD if i == 1 else 'muted', 14, 'middle')
    return s
b = tri(8, '老师', PP, TC, '') + tri(172, '学生甲', QA, SCOL, '') + tri(336, '学生乙', QB, SCOL, '')
figs['fig9'] = fig(480, 204, '老师、学生甲、学生乙三种写法各自的概率', b,
                   '图 9　三种写法的概率，中间橙色的「混写」是错的。老师几乎不混写；甲两种都想照顾，一半的时候写混了；乙认准乘法。')

# 图 10：两条 KL 曲线
X0, X1, Y0, Y1, VM = 44, 462, 34, 214, 2.2
X = lambda t: X0 + (X1 - X0) * t
Y = lambda v: Y1 - (Y1 - Y0) * v / VM
b = line(X0, Y1, X1, Y1) + line(X0, Y0, X0, Y1)
for v in (0, 1, 2): b += text(X0 - 8, Y(v) + 5, str(v), 'muted', 14, 'end')
for f, col in ((lambda t: kl(PP, shape(t)), TC), (lambda t: kl(shape(t), PP), SCOL)):
    pts = [(t, f(t)) for t in [i/200 for i in range(1, 200)]]
    b += poly([(X(t), Y(v)) for t, v in pts if v <= VM], col, 2.8)
b += dot(X(.5), Y(CORE['bestF'][0]), TC, 6) + dot(X(TBEST), Y(CORE['bestR'][0]), SCOL, 6) + dot(X(1 - TBEST), Y(CORE['bestR'][0]), SCOL, 6)
b += text(X(.5), Y(CORE['bestF'][0]) + 24, f'最低 {CORE["bestF"][0]:.3f}', TC, 14, 'middle')
b += text(X(TBEST) + 4, Y(CORE['bestR'][0]) + 24, f'最低 {CORE["bestR"][0]:.3f}', SCOL, 14, 'end') + text(X(1 - TBEST) - 4, Y(CORE['bestR'][0]) + 24, f'最低 {CORE["bestR"][0]:.3f}', SCOL, 14, 'start')
b += mt(X(.5), Y(1.36), [('正向 KL(', ''), ('p', 'i'), (' ‖ ', ''), ('q', 'i'), (')', '')], TC, 15, 'middle')
b += mt(X(.5), Y(1.03), [('反向 KL(', ''), ('q', 'i'), (' ‖ ', ''), ('p', 'i'), (')', '')], SCOL, 15, 'middle')
b += text(X0, Y1 + 20, '全写加法', 'muted', 14, 'start') + text(X(.5), Y1 + 20, '各一半（甲）', 'muted', 14, 'middle') + text(X1, Y1 + 20, '全写乘法', 'muted', 14, 'end')
b += mt(X(.75), Y1 + 20, [('t', 'i'), (' →', '')], 'muted', 14, 'middle')
figs['fig10'] = fig(480, 242, '两个方向的 KL 随学生的写法变化，正向最低在中间，反向最低在两头', b,
                    '图 10　横轴是 <i>t</i>，学生按乘法写的倾向。蓝线（正向）的最低点在正中间；绿线（反向）的最低点在两头，中间反而是一个坎。')

# 图 11：一科一位老师
b = tbox(8, 40, 86, 40, '数学题', 'muted') + tbox(8, 132, 86, 40, '代码题', 'muted')
b += arrow(98, 64, 146, 96, 'muted') + arrow(98, 148, 146, 118, 'muted') + tbox(150, 86, 104, 42, '学生写', SCOL)
b += arrow(258, 98, 306, 66, 'muted') + arrow(258, 116, 306, 148, 'muted')
b += tbox(310, 40, 162, 40, '数学老师打分', TC) + tbox(310, 132, 162, 40, '代码老师打分', TC)
b += line(391, 36, 391, 12, 'muted', 2.2) + line(391, 12, 202, 12, 'muted', 2.2) + arrow(202, 12, 202, 81, 'muted')
b += line(391, 176, 391, 200, 'muted', 2.2) + line(391, 200, 202, 200, 'muted', 2.2) + arrow(202, 200, 202, 133, 'muted')
b += text(296, 220, '按得分改同一个学生', 'muted', 14, 'middle')
figs['fig11'] = fig(480, 230, '数学题由数学老师打分，代码题由代码老师打分，改的是同一个学生', b,
                    '图 11　题目是哪一科，就请哪一科的老师打分。改的始终是中间那一个学生。')

# 图 12：先后练 vs 混着练
def two(x0, title, data, split):
    Wd, top, bot = 178, 44, 184
    XX = lambda k: x0 + Wd*k/100; YY = lambda v: bot - (bot - top)*v
    s = text(x0, 22, title, 'fg', 15, weight=600) + line(x0, bot, x0 + Wd, bot) + line(x0, top, x0, bot)
    for v, t in ((1, '100%'), (.5, '50%'), (0, '0')): s += text(x0 - 5, YY(v) + 5, t, 'muted', 13, 'end')
    if split: s += line(XX(50), top, XX(50), bot, 'line', 1.4, '3 4') + text(XX(25), bot + 19, '练数学', 'muted', 13, 'middle') + text(XX(75), bot + 19, '练代码', 'muted', 13, 'middle')
    else: s += text(x0 + Wd, bot + 19, '100 步', 'muted', 13, 'end')
    s += poly([(XX(k), YY(d[0])) for k, d in enumerate(data)], SCOL, 2.8) + poly([(XX(k), YY(d[1])) for k, d in enumerate(data)], SCOL, 2.4, '6 4')
    return s, XX, YY
s1, XX, YY = two(44, '先后练', CORE['seq'], True); b = s1
b += text(XX(66), YY(.38), f'数学 {pi(CORE["seq"][100][0])}', SCOL, 14) + text(XX(14), YY(.15), f'代码 {pi(CORE["seq"][50][1])}', SCOL, 14)
s2, XX, YY = two(294, '混着练，各找各的老师', CORE['mix'], False); b += s2
b += text(XX(40), YY(.62), f'数学 {pi(CORE["mix"][100][0])}', SCOL, 14) + text(XX(40), YY(.47), f'代码 {pi(CORE["mix"][100][1])}', SCOL, 14)
b += line(150, 226, 180, 226, SCOL, 2.8) + text(186, 231, '数学题', SCOL, 14) + line(250, 226, 280, 226, SCOL, 2.4, '6 4') + text(286, 231, '代码题', SCOL, 14)
figs['fig12'] = fig(480, 240, '先后练两科时数学掉回一半，混着练时两科一起涨', b,
                    '图 12　纵轴是做对率，实线是数学题，虚线是代码题。左边先练 50 步数学、再练 50 步代码，数学掉回一半；右边两科混在一起练，各由自己的老师打分。')

# 图 13：MiMo-V2-Flash 表 7
MIMO = [('AIME 2025', 89.3, 93.9, 94.1), ('LiveCodeBench', 77.5, 82.6, 83.2), ('SWE-Bench Verified', 67.8, 74.2, 73.4), ('BrowseComp', 42.5, 51.7, 45.4)]
b = rect(150, 8, 14, 14, 'line', 3) + text(169, 20, '合并前', 'muted', 14) + rect(232, 8, 14, 14, TC, 3) + text(251, 20, '最强的老师', TC, 14) + rect(342, 8, 14, 14, SCOL, 3) + text(361, 20, '合并后', SCOL, 14)
for i, (nm, *v) in enumerate(MIMO):
    y = 38 + i*62
    b += text(142, y + 31, nm, 'fg', 15, 'end')
    for j, (x, col) in enumerate(zip(v, ('line', TC, SCOL))):
        b += rect(150, y + j*17, 270*x/100, 14, col, 3) + text(150 + 270*x/100 + 6, y + j*17 + 12, f'{x:.1f}', 'muted' if col == 'line' else col, 14)
figs['fig13'] = fig(480, 38 + 4*62, 'MiMo-V2-Flash 多老师在线蒸馏前后四项分数', b,
                    '图 13　MiMo-V2-Flash 技术报告表 7 里的四项分数。蓝条是这一项上最强的那位老师，绿条是合并之后的学生。')

# ———— 输出 ————
toy = {'P': P, 'Q': Q, 'R_T': R_T, 'R_S': R_S, 'sent': SENT, 'iBad': I_BAD, 'iGo': I_GO, 'iAns': I_ANS, 'PP': PP, 'opt': OPT}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
LAB = ROOT / 'public/labs' / SLUG / 'index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8')
    assert '/*TOY*/' in lab and '/*CORE*/' in lab
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    lab = re.sub(r'/\*CORE\*/.*?/\*END CORE\*/', lambda _: '/*CORE*/\n' + (HERE / 'core.js').read_text(encoding='utf-8') + '/*END CORE*/', lab, flags=re.S)
    LAB.write_text(lab, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
used = set(re.findall(r'\{\{n:([a-zA-Z0-9_]+)\}\}', src))
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src)
assert not left, left
(ROOT / 'src/content/blog' / f'{SLUG}.md').write_text(src, encoding='utf-8')
if __name__ == '__main__':
    print(json.dumps({k: N[k] for k in N if k in used and '\n' not in N[k]}, ensure_ascii=False))
    print('没用到的图：', [k for k in figs if ('{{' + k + '}}') not in (HERE / 'article.src.md').read_text(encoding='utf-8')])
