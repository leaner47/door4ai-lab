"""模型评测一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/model-evaluation/toy.py（只用标准库；需要 node，用来跑实验页里的同一段计算核心）
  1. 把小考卷、4 个候选等常量写进 public/labs/model-evaluation/index.html 的 /*TOY*/…/*END*/
  2. 用 lab_numbers.mjs 在 node 里跑实验页的计算核心，取默认读数
  3. 填好 article.src.md 里的 {{figN}} 与 {{n:名字}}，写出 src/content/blog/model-evaluation.md，并写出 toy.json
颜色：模型 A 与测出来的数 accent，模型 B 与虚高的榜单分数 warn，真实水平 ok。
"""
import math, json, pathlib, re, subprocess
from fractions import Fraction as F
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
C_ = math.comb

# ———— 一：困惑度（概率为示意） ————
TOKS = ['今天', '下', '雨', '了', '。']
PT = [F(1, 4), F(1, 2), F(4, 5), F(1, 2), F(5, 8)]
LN = [-math.log(p) for p in PT]; LNSUM = sum(LN); LNMEAN = LNSUM / 5; PPL = math.exp(LNMEAN)
PROD = math.prod(PT); assert PROD == F(1, 32) and abs(PPL - 2) < 1e-12
PPL3 = float(PROD) ** (-1 / 3)                                    # 同一句话切成 3 个 token
DIST_TOK = ['的', '今天', '市', '是']; DIST = [0.5, 0.25, 0.125, 0.125]
H = -sum(p * math.log2(p) for p in DIST); PPLD = 2 ** H

# ———— 二：10 道题的小考卷；ha / hb 是人逐题看过的对错 ————
QUIZ = [
    dict(q='12 × 15 = ?', ref='180', num=1, a='180', b='12 乘以 15 等于 170。', ha=1, hb=0),
    dict(q='一个标准大气压下，水的沸点是多少 °C？', ref='100', num=1, a='100 °C', b='100', ha=1, hb=1),
    dict(q='圆周率保留两位小数', ref='3.14', num=1, a='3.14', b='约等于 3.1416', ha=1, hb=0),
    dict(q='Python 里把字符串转成整数的内置函数名', ref='int', num=0, a='int()', b='用 int 函数，例如 int("42")。', ha=1, hb=1),
    dict(q='地球绕太阳一周大约多少天？', ref='365', num=1, a='365.25', b='大约 365 天', ha=1, hb=1),
    dict(q='HTTP 状态码 404 的英文含义', ref='Not Found', num=0, a='Not Found', b='not found（未找到）', ha=1, hb=1),
    dict(q='1 MB 等于多少字节（按 1024 进位）？', ref='1048576', num=1, a='1024000', b='1 MB = 1000000 B', ha=0, hb=0),
    dict(q='光在真空中的速度约为多少 km/s？', ref='300000', num=1, a='3×10^5', b='约 300000 km/s，更精确是 299792 km/s。', ha=1, hb=1),
    dict(q='把字符串 "10"、"9"、"2" 按字典序升序排列', ref='"10", "2", "9"', num=0, a='"2", "9", "10"', b='排好是 "2", "9", "10"', ha=0, hb=0),
    dict(q='英文单词 evaluation 有几个字母？', ref='10', num=1, a='11', b='evaluation 有 10 个字母。', ha=0, hb=1),
]
A = [q['ha'] for q in QUIZ]; B = [q['hb'] for q in QUIZ]
SA, SB = sum(A), sum(B); assert (SA, SB) == (7, 6)
NQ = 10; pA, pB = SA / NQ, SB / NQ

# ———— 三：标准误 ————
VA, VB = pA * (1 - pA), pB * (1 - pB)
SEA = math.sqrt(VA / NQ)
def se(p, n): return math.sqrt(p * (1 - p) / n)
PMF = [C_(10, k) * pA ** k * (1 - pA) ** (10 - k) for k in range(11)]
NEED1 = VA / 0.01 ** 2

# ———— 四：差一道题 ————
D = [a - b for a, b in zip(A, B)]; ONLY_A = [i + 1 for i in range(10) if D[i] > 0]; ONLY_B = [i + 1 for i in range(10) if D[i] < 0]
assert ONLY_A == [1, 3] and ONLY_B == [10]
DM = sum(D) / NQ; SED_U = math.sqrt(VA / NQ + VB / NQ); VD = sum((d - DM) ** 2 for d in D) / NQ; SED_P = math.sqrt(VD / NQ)
NEED_P = 4 * VD / DM ** 2; NEED_1PT = 4 * (0.3 - 0.01 ** 2) / 0.01 ** 2

# ———— 五：同一道题采多次 ————
n_, c_ = 10, 3
def passk(n, c, k): return 1 - C_(n - c, k) / C_(n, k)
QI = [0.9, 0.9, 0.9, 0.9, 0.8, 0.9, 0.3, 0.8, 0.3, 0.3]; assert abs(sum(QI) - 7) < 1e-9     # 示意：A 每道题的真实通过率
V_SAMPLE = sum(q * (1 - q) for q in QI); V_ITEM = sum((q - 0.7) ** 2 for q in QI)
assert abs(V_SAMPLE + V_ITEM - NQ * VA) < 1e-9
def sd_rep(r): return math.sqrt(V_SAMPLE / r + V_ITEM) / NQ

# ———— 六：泄漏三道题 ————
LEAK = [1, 3, 6]; B2 = [1 if i + 1 in LEAK else B[i] for i in range(10)]; SB2 = sum(B2); assert SB2 == 8
CLEAN = [B[i] for i in range(10) if i + 1 not in LEAK]; f_ = len(LEAK) / NQ; EXP_LEAK = (1 - f_) * pB + f_

# ———— 七：N 个里挑最好的 ————
CDF = [sum(PMF[:k + 1]) for k in range(11)]
def exp_max(N): return sum(1 - CDF[m - 1] ** N for m in range(1, 11)) / 10
P9 = PMF[9] + PMF[10]

# ———— 八：Elo ————
K = 16; GAMES = [1, 1, 0]
def elo(games, K=K):
    ra = rb = 1000.0; out = []
    for s in games:
        e = 1 / (1 + 10 ** ((rb - ra) / 400)); d = K * (s - e); out.append((ra, rb, e, d, ra + d, rb - d)); ra += d; rb -= d
    return out
E1 = elo(GAMES); E2 = elo([0, 1, 1])
eloof = lambda p: 400 * math.log10(p / (1 - p)); wr = lambda d: 1 / (1 + 10 ** (-d / 400))
SE500 = se(0.6, 500); LO5, HI5 = 0.6 - 2 * SE500, 0.6 + 2 * SE500
NEED10 = (2 * 0.5 / (wr(10) - 0.5)) ** 2

# ———— 九：裁判换顺序（示意）：每题两次评判的结果，'A' / 'B' = 两次都选它，'1' = 谁在前选谁 ————
JD = ['A', '1', 'A', 'B', '1', 'A', '1', 'B', '1', 'A']
AF = [j in 'A1' for j in JD]; BF = [j == 'A' for j in JD]           # A 在前 / B 在前时，裁判选 A 吗
JA1, JA2 = sum(AF), sum(BF)

# ———— 十：自己的小 eval：50 道题，35 → 41 道，6 道变好、0 道变差 ————
EX_SE = math.sqrt(se(.7, 50) ** 2 + se(.82, 50) ** 2)

# ———— 写常量进实验页，再在 node 里跑默认读数 ————
toy = {'dist': DIST, 'distTok': DIST_TOK, 'quiz': QUIZ, 'eloGames': GAMES}
LAB = ROOT / 'public/labs/model-evaluation/index.html'
lab = LAB.read_text(encoding='utf-8')
lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False).replace('</', '<\\/') + '/*END*/', lab, count=1, flags=re.S)
assert '/*TOY*/{"dist"' in lab2
LAB.write_text(lab2, encoding='utf-8')
L = json.loads(subprocess.run(['node', str(HERE / 'lab_numbers.mjs')], capture_output=True, text=True, check=True).stdout)
J = L['judge']; score = lambda k: (sum(J[k][0]), sum(J[k][1]))
STRICT, CONT = score('strict'), score('contain')
best_n = min(L['ngram'], key=lambda r: r['test'])['n']

# ———— 文中的数字 ————
f1, f2, f3 = (lambda v: f'{v:.1f}'), (lambda v: f'{v:.2f}'), (lambda v: f'{v:.3f}')
pc0, pc1 = (lambda v: f'{v*100:.0f}%'), (lambda v: f'{v*100:.1f}%')
th = lambda v: re.sub(r'\B(?=(\d{3})+(?!\d))', ' ', str(int(round(v))))
N = {}
for i in range(5): N[f'ln{i}'] = f3(LN[i])
N.update(lnsum=f3(LNSUM), lnmean=f3(LNMEAN), ppl3=f2(PPL3), H=f2(H), ppld=f2(PPLD),
         sa_strict=str(STRICT[0]), sb_strict=str(STRICT[1]), sa_cont=str(CONT[0]), sb_cont=str(CONT[1]),
         va=f2(VA), va10=f3(VA / 10), sea=f3(SEA), seapt=f1(SEA * 100), lo=f'{(pA - 2 * SEA) * 100:.0f}', hi=f'{(pA + 2 * SEA) * 100:.0f}', two=f'{200 * SEA:.0f}',
         pmf7m=f3(PMF[7]), aime=f'{100 * se(.726, 30):.0f}', need1=f'{NEED1:.0f}', pmf_range=pc0(sum(PMF[5:10])),
         sedu=f3(SED_U), sedupt=f1(100 * SED_U), vsum=f3(VA / 10 + VB / 10), zu=f2(DM / SED_U), sedp=f3(SED_P), sedppt=f1(100 * SED_P), vd=f2(VD), zp=f2(DM / SED_P), 
         needp=th(math.ceil(NEED_P - 1e-9)), 
         pk2=f3(passk(10, 3, 2)), pk5=f3(passk(10, 3, 5)), naive2=f2(1 - 0.7 ** 2), 
         c72=str(C_(7, 2)), c102=str(C_(10, 2)), c75=str(C_(7, 5)), c105=str(C_(10, 5)), 
         vs=f2(V_SAMPLE), vi=f2(V_ITEM), vt=f2(NQ * VA), sd10=f1(100 * sd_rep(10)), sdinf=f1(100 * math.sqrt(V_ITEM) / NQ), v10=f2(V_SAMPLE / 10 + V_ITEM),
         once_lo=pc0(L['once'][0]), once_hi=pc0(L['once'][1]), ten_lo=pc1(L['ten'][0]), ten_hi=pc1(L['ten'][1]),
         cleanok=str(sum(CLEAN)), 
         lk0=pc0(L['leak'][0]['pub']), lk8=pc0(L['leak'][8]['pub']), lp0=pc1(L['leak'][0]['priv']), lp8=pc1(L['leak'][8]['priv']),
         elou=f'{400 / math.log(10):.0f}', p9=f'{P9:.4f}', p9pcm=pc0(P9).replace('%', '\\%'), p9n=pc0(1 - (1 - P9) ** 10), p9pow=f3((1 - P9) ** 10), em3=pc0(exp_max(3)), em10=pc0(exp_max(10)), em27=pc0(exp_max(27)), 
         elo120=f'{eloof(2/3):.0f}', elo70=f'{eloof(.6):.0f}', wr10=pc1(wr(10)), wr400m=pc0(wr(400)).replace('%', '\\%'), sewin=f3(SE500), lo5=f3(LO5), hi5=f3(HI5), elolo=f'{eloof(LO5):.0f}', elohi=f'{eloof(HI5):.0f}', need10=th(round(NEED10, -2)),
         diff1=f1(E1[2][4] - E1[2][5]), diff2=f1(E2[2][4] - E2[2][5]), se3=f2(se(2 / 3, 3)),
         ja1=str(JA1), ja2=str(JA2), javgm=pc0((JA1 + JA2) / 20).replace('%', '\\%'), jside=str(sum(j == '1' for j in JD)),
         ngbest=str(best_n), ex_se=f3(EX_SE), ex_sept=f1(100 * EX_SE), ex_z=f1(.12 / EX_SE),
         se66=f1(100 * se(.67, 66)), se66x2=f1(200 * se(.67, 66)), tb1=f1(100 / 66), se198=f1(100 * se(.95, 198)))
for i in (2, 3):
    ra, rb, e, d, a2, b2 = E1[i - 1]; N.update({f'g{i}e': f3(e), f'g{i}d': f2(abs(d)), f'g{i}a': f2(a2), f'g{i}b': f2(b2), f'g{i}x': f3(10 ** ((rb - ra) / 400))})
for n in (100, 198, 14000): N[f'se{n}'] = f1(100 * se(.7, n))
code = lambda s: '`' + s + '`'
N['quiztable'] = '\n'.join(f'| {i} | {q["q"]} | {code(q["ref"])} |' for i, q in enumerate(QUIZ, 1))
N['anstable'] = '\n'.join(f'| {i} | {code(q["a"])} | {code(q["b"])} |' for i, q in enumerate(QUIZ, 1))

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, o=None): return f'style="fill:var(--{v}){f";fill-opacity:{o}" if o else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
I = lambda s: f'<tspan font-style="italic">{s}</tspan>'
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, raw=False, halo=False):
    extra = (f' font-weight="{weight}"' if weight else '')
    st = f'style="fill:var(--{col})' + (';stroke:var(--bg);stroke-width:5;paint-order:stroke' if halo else '') + '"'
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {st}>{s if raw else esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=3, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0.5):.1f}" height="{max(h,0.5):.1f}" rx="{rx}" {C(col, o)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def dot(x, y, col, r=5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def poly(pts, col, w=2.5, dash=None): return '<polyline points="' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f'" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2-y1, x2-x1); Ln = 10; a = 0.42; bx, by = x2 - Ln*math.cos(ang)*0.8, y2 - Ln*math.sin(ang)*0.8
    p1 = (x2 - Ln*math.cos(ang-a), y2 - Ln*math.sin(ang-a)); p2 = (x2 - Ln*math.cos(ang+a), y2 - Ln*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def fig(h, label, body, cap, w=480):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
def cells(y, vals, col, x0=108, step=36, r=13, ring=()):   # 一行 10 个格子：对 = 实心勾，错 = 空心叉；ring 里的题加虚线框
    s = ''
    for i, v in enumerate(vals):
        x = x0 + i * step
        s += (f'<circle cx="{x}" cy="{y}" r="{r}" {C(col)}/>' + text(x, y + 5.5, '✓', 'bg', 15, 'middle')) if v else (f'<circle cx="{x}" cy="{y}" r="{r}" {S_(col, 1.8)}/>' + text(x, y + 5.5, '✗', col, 14, 'middle'))
        if i + 1 in ring: s += box(x - 17, y - 17, 34, 34, 'fg', 2, 8, '4 3')
    return s
def qnums(y, x0=108, step=36): return ''.join(text(x0 + i * step, y, str(i + 1), 'muted', 14, 'middle') for i in range(10))
figs = {}

# 图 1：五个位置的损失
b = ''; base = 176; sc = 140 / max(LN)
for i, t in enumerate(TOKS):
    x = 78 + i * 80; h = LN[i] * sc
    b += rect(x, base - h, 54, h, 'accent') + text(x + 27, base - h - 7, f3(LN[i]), 'accent', 15, 'middle')
    b += text(x + 27, base + 21, '→' + t, 'fg', 16, 'middle') + text(x + 27, base + 42, f'{I("p")} = {float(PT[i]):g}', 'muted', 14, 'middle', raw=True)
ym = base - LNMEAN * sc
b += line(66, ym, 464, ym, 'fg', 1.6, '6 4') + text(60, ym - 3, '平均', 'fg', 14, 'end') + text(60, ym + 14, f3(LNMEAN), 'fg', 14, 'end')
figs['fig1'] = fig(226, '五个位置各自的负对数概率和它们的平均', b, f'图 1　模型 A 读「北京今天下雨了。」，5 个位置的 −ln <i>p</i>（概率为示意）。虚线是平均 {f3(LNMEAN)}。')

# 图 2：和抛 5 次硬币一样难
b = ''
fr = ['1/4', '1/2', '4/5', '1/2', '5/8']
for r, (lab_, vals, col) in enumerate((('模型 A', fr, 'accent'), ('抛硬币', ['1/2'] * 5, 'muted'))):
    y = 14 + r * 74
    b += text(8, y + 28, lab_, col, 16, weight=600)
    for i, v in enumerate(vals):
        x = 74 + i * 60
        b += box(x, y, 46, 44, col, 1.8) + text(x + 23, y + 28, v, 'fg', 16, 'middle')
        if i < 4: b += text(x + 53, y + 28, '×', 'muted', 16, 'middle')
    b += text(376, y + 28, '= 1/32', col, 17, weight=600)
figs['fig2'] = fig(146, '五个概率的乘积等于五次二选一', b, '图 2　上排是模型 A 在 5 个位置给正确 token 的概率，下排是每次都在 2 个选项里瞎猜。乘起来一样大，所以困惑度是 2。')

# 图 3：分布 → 等概率选项
b = ''; base = 172; sc = 300
for i, (t, p) in enumerate(zip(DIST_TOK, DIST)):
    x = 14 + i * 50; b += rect(x, base - p * sc, 38, p * sc, 'accent') + text(x + 19, base - p * sc - 7, f'{p:g}', 'accent', 14, 'middle') + text(x + 19, base + 21, t, 'fg', 16, 'middle')
b += arrow(222, 110, 262, 110, 'muted')
for i in range(4):
    w = 38 if i < 3 else 38 * (PPLD - 3); x = 276 + i * 50
    b += rect(x, base - sc / PPLD, w, sc / PPLD, 'accent', o=None if i < 3 else 0.5)
b += text(276, base - sc / PPLD - 9, f'每根 {1/PPLD:.3f}', 'accent', 14) + line(6, base, 216, base) + line(268, base, 470, base)
b += text(110, 206 + 12, f'熵 {f2(H)} bit', 'muted', 15, 'middle') + text(368, 206 + 12, f'{f2(PPLD)} 个等概率选项', 'muted', 15, 'middle')
figs['fig3'] = fig(228, '四个候选的分布折算成 3.36 个等概率选项', b, f'图 3　左：读完「北京」，模型 A 给 4 个候选的概率。右：同样拿不准的程度，相当于在 {f2(PPLD)} 个机会均等的选项里猜（最后一根只有 0.36 根宽）。')

# 图 4：三种判法
b = qnums(18); y = 44
for lab_, ja, jb in (('严格匹配', J['strict'][0], J['strict'][1]), ('包含就对', J['contain'][0], J['contain'][1]), ('人逐题看', A, B)):
    b += text(4, y + 21, lab_, 'fg', 15, weight=600)
    ra = [8] if lab_ == '包含就对' else (); rb = [3] if lab_ == '包含就对' else ()
    b += cells(y, ja, 'accent', ring=ra) + cells(y + 36, jb, 'warn', ring=rb)
    b += text(470, y + 5.5, str(sum(ja)), 'accent', 17, 'end', 600) + text(470, y + 41.5, str(sum(jb)), 'warn', 17, 'end', 600)
    b += text(86, y + 5.5, 'A', 'accent', 15, 'end') + text(86, y + 41.5, 'B', 'warn', 15, 'end')
    y += 88
figs['fig4'] = fig(270, '同样的答案，三种判法判出三组对错', b, '图 4　同样 20 个答案，三种判法。蓝色是 A，橙色是 B，实心是判对，最右是总分。虚线框是「包含就对」判错了的两格。')

# 图 5：一道题的方差
b = ''; x0, x1 = 70, 410; X = lambda v: x0 + (x1 - x0) * v; yb = 96
b += line(x0 - 20, yb, x1 + 20, yb, 'line', 2)
b += dot(X(0), yb, 'accent', 8) + dot(X(1), yb, 'accent', 14) + line(X(.7), yb - 40, X(.7), yb + 16, 'fg', 2.5)
b += text(X(0), yb + 34, '错：0 分', 'fg', 16, 'middle') + text(X(1), yb + 34, '对：1 分', 'fg', 16, 'middle') + text(X(.7), yb + 38, '平均 0.7', 'fg', 16, 'middle')
b += text(X(0), yb + 56, '出现 30%', 'muted', 14, 'middle') + text(X(1), yb + 56, '出现 70%', 'muted', 14, 'middle')
b += arrow(X(.7) - 3, yb - 30, X(0) + 2, yb - 30, 'muted') + arrow(X(.7) + 3, yb - 30, X(1) - 2, yb - 30, 'muted')
b += text(X(.35), yb - 42, '离平均 0.7，平方 0.49', 'fg', 15, 'middle') + text(X(.87), yb - 60, '离平均 0.3，', 'fg', 15, 'middle') + text(X(.87), yb - 42, '平方 0.09', 'fg', 15, 'middle')
figs['fig5'] = fig(164, '一道题的得分离平均有多远', b, '图 5　一道题的得分只有 0 和 1 两种。箭头是每种结果离平均 0.7 的距离。')

# 图 6：10 道题的分布
b = ''; base = 178; sc = 135 / max(PMF); Xk = lambda k: 34 + k * 41.5
for k in range(11):
    h = PMF[k] * sc; b += rect(Xk(k) - 15, base - h, 30, h, 'accent', o=None if k == 7 else 0.45)
    if PMF[k] > .005: b += text(Xk(k), base - h - 6, pc0(PMF[k]), 'accent' if k == 7 else 'muted', 14, 'middle')
    b += text(Xk(k), base + 19, str(k), 'fg', 15, 'middle')
b += line(12, base, 470, base) + text(240, base + 40, '10 道题里做对几道', 'muted', 14, 'middle')
yb = base + 58; b += line(Xk(10 * (pA - 2 * SEA)), yb, Xk(10 * (pA + 2 * SEA)), yb, 'accent', 3)
for v in (pA - 2 * SEA, pA + 2 * SEA): b += line(Xk(10 * v), yb - 7, Xk(10 * v), yb + 7, 'accent', 3)
b += dot(Xk(7), yb, 'accent', 6) + text(Xk(7), yb + 26, '7 ± 2 倍标准误', 'accent', 15, 'middle')
figs['fig6'] = fig(270, '真实正确率 70% 的模型做 10 道题的得分分布', b, f'图 6　一个真实正确率就是 70% 的模型，每次换 10 道同类题，各种得分出现的机会。正好 7 道只有 {pc0(PMF[7])}。')

# 图 7：标准误随题数
b = ''; xl, xr, yt, base = 52, 462, 16, 190; X = lambda n: xl + (math.log10(n) - 1) / 3.3 * (xr - xl); Y = lambda s: base - s / 0.16 * (base - yt)
for v in (0, .05, .10, .15): b += line(xl, Y(v), xr, Y(v)) + text(xl - 8, Y(v) + 5, f'{v*100:.0f}', 'muted', 14, 'end')
b += poly([(X(10 ** (1 + 3.3 * i / 120)), Y(se(.7, 10 ** (1 + 3.3 * i / 120)))) for i in range(121)], 'accent')
for n, t, dx, dy, an in ((10, f'小考卷 10 题：{f1(100*se(.7,10))}', 24, 18, 'start'), (198, f'GPQA Diamond 198 题：{f1(100*se(.7,198))}', 4, -26, 'start'), (1319, f'GSM8K 1319 题：{f1(100*se(.7,1319))}', -2, -14, 'start')):
    b += dot(X(n), Y(se(.7, n)), 'accent', 5.5) + text(X(n) + dx, Y(se(.7, n)) + dy, t, 'fg', 14, an, halo=True)
b += dot(X(14000), Y(se(.7, 14000)), 'accent', 5.5) + text(X(14000) + 4, Y(se(.7, 14000)) - 36 + 26, f'{f1(100*se(.7,14000))}', 'fg', 14, 'middle', halo=True)
for n in (10, 100, 1000, 10000): b += text(X(n), base + 20, th(n), 'muted', 14, 'middle')
b += text((xl + xr) / 2, base + 40, '题数', 'muted', 14, 'middle')
figs['fig7'] = fig(238, '标准误随题数增加而缩小', b, '图 7　正确率 70% 时，标准误（纵轴，单位是分）随题数怎么缩。横轴每一大格题数乘 10。最右边的点是 MMLU 的约 14 000 题。')

# 图 8：逐题比较
b = qnums(18) + text(86, 50, 'A', 'accent', 16, 'end', 600) + cells(44, A, 'accent') + text(86, 86, 'B', 'warn', 16, 'end', 600) + cells(80, B, 'warn')
b += text(86, 126, '差', 'fg', 16, 'end', 600)
for i, d in enumerate(D):
    x = 108 + i * 36; col = 'accent' if d > 0 else ('warn' if d < 0 else 'muted')
    if d: b += box(x - 16, 104, 32, 30, col, 2)
    b += text(x, 125, '+1' if d > 0 else ('−1' if d < 0 else '0'), col, 15, 'middle', 600 if d else None)
figs['fig8'] = fig(146, 'A 和 B 逐题比较', b, '图 8　两个模型做同一套题，逐题相减。10 道题里只有 3 道结果不同：第 1、3 题 A 赢，第 10 题 B 赢。')

# 图 9：分差的误差条随题数
b = ''; xl, xr = 96, 466; X = lambda v: xl + (v + .3) / .8 * (xr - xl)
rows9 = [(10, '10 题'), (40, '40 题'), (116, '116 题'), (400, '400 题')]
for v in (-.2, 0, .2, .4): b += line(X(v), 10, X(v), 172, 'fg' if v == 0 else 'line', 2 if v == 0 else 1.3) + text(X(v), 194, f'{v*100:+.0f}'.replace('-', '−') if v else '0', 'fg' if v == 0 else 'muted', 14, 'middle')
for i, (n, t) in enumerate(rows9):
    y = 30 + i * 40; e = 2 * math.sqrt(VD / n); hit = .1 - e < 1e-3 and n != 116; col = 'accent'
    b += text(84, y + 5.5, t, 'fg', 15, 'end') + line(X(.1 - e), y, X(.1 + e), y, col, 3.5) + dot(X(.1), y, col, 6)
    for v in (.1 - e, .1 + e): b += line(X(v), y - 8, X(v), y + 8, col, 2.5)
b += text((xl + xr) / 2, 216, 'A 比 B 高几分', 'muted', 14, 'middle')
figs['fig9'] = fig(224, '分差的误差条随题数变短', b, '图 9　同样是「A 高 10 分、三成的题结果不同」，题数不同时的误差条（±2 倍标准误，逐题比较）。看它的左端什么时候离开 0。')

# 图 10：45 对里有 21 对全错
b = ''; s = 24; x0, y0 = 132, 34
ok = [1, 1, 1] + [0] * 7
for i in range(10):
    b += text(x0 + i * s + s/2, y0 - 8, '✓' if ok[i] else '✗', 'accent' if ok[i] else 'muted', 15, 'middle') + text(x0 - 10, y0 + i * s + s/2 + 5.5, '✓' if ok[i] else '✗', 'accent' if ok[i] else 'muted', 15, 'end')
    for j in range(i + 1, 10):
        good = ok[i] or ok[j]
        b += (rect(x0 + j * s + 1.5, y0 + i * s + 1.5, s - 3, s - 3, 'accent', 3) if good else box(x0 + j * s + 2.5, y0 + i * s + 2.5, s - 5, s - 5, 'muted', 1.4, 3))
b += rect(140, 208, 18, 18, 'accent') + text(166, 222.5, f'{45-21} 对：至少一次对', 'accent', 15) + box(141, 239, 16, 16, 'muted', 1.4, 3) + text(166, 252.5, '21 对：两次都错', 'muted', 15)
figs['fig10'] = fig(282, '10 次采样两两配对的 45 种挑法', b, '图 10　横竖各是那 10 次采样（3 次对、7 次错），每个格子是挑其中两次。45 格里有 21 格两次都错。')

# 图 11：重复跑能去掉哪部分方差
b = ''; sc = 300 / (NQ * VA); x0 = 92
for i, (t, r) in enumerate((('跑 1 遍', 1), ('跑 3 遍', 3), ('跑 10 遍', 10), ('跑无数遍', None))):
    y = 34 + i * 42; vs = V_SAMPLE / r if r else 0
    b += text(x0 - 10, y + 19, t, 'fg', 15, 'end') + rect(x0, y, V_ITEM * sc, 27, 'muted', 3)
    if vs: b += rect(x0 + V_ITEM * sc, y, vs * sc, 27, 'accent', 3)
    b += text(x0 + (V_ITEM + vs) * sc + 8, y + 19, f'{100*math.sqrt(V_ITEM+vs)/10:.1f} 分', 'fg', 15)
b += rect(x0, 8, 14, 14, 'muted') + text(x0 + 20, 20.5, '抽到哪些题', 'muted', 14) + rect(x0 + 130, 8, 14, 14, 'accent') + text(x0 + 150, 20.5, '作答时的随机', 'accent', 14)
figs['fig11'] = fig(204, '重复作答只能去掉一部分方差', b, '图 11　A 的分数里两种随机各占多少（条长是方差，右边的数是对应的标准误）。多跑几遍只缩短蓝色那段。')

# 图 12：泄漏三道题
b = qnums(18) + text(86, 50, '泄漏前', 'warn', 15, 'end') + cells(44, B, 'warn') + text(470, 50, '6', 'warn', 17, 'end', 600)
b += text(86, 106, '泄漏后', 'warn', 15, 'end') + cells(100, B2, 'warn', ring=LEAK) + text(470, 106, '8', 'warn', 17, 'end', 600)
b += text(86, 156, 'A', 'accent', 16, 'end', 600) + cells(150, A, 'accent') + text(470, 156, '7', 'accent', 17, 'end', 600)
figs['fig12'] = fig(172, '三道题泄漏前后 B 的得分', b, '图 12　虚线框是漏进 B 训练数据的三道题。第 1、3 题从错变对，B 从 6 分变成 8 分，超过了没作弊的 A。')

# 图 13：实验 03 的曲线
b = ''; xl, xr, yt, base = 52, 400, 14, 180; X = lambda i: xl + i / 8 * (xr - xl); Y = lambda v: base - v * (base - yt)
for v in (0, .25, .5, .75, 1): b += line(xl, Y(v), xr, Y(v)) + text(xl - 8, Y(v) + 5, f'{v*100:.0f}%', 'muted', 14, 'end')
for key, col, t in (('priv', 'ok', '私有'), ('pub', 'warn', '公开')):
    b += poly([(X(r['c']), Y(r[key])) for r in L['leak']], col, 3) + dot(X(8), Y(L['leak'][8][key]), col, 5) + text(X(8) + 10, Y(L['leak'][8][key]) + 5.5, f'{t} {L["leak"][8][key]*100:.0f}%', col, 15)
for i in range(0, 9, 2): b += text(X(i), base + 20, str(i), 'muted', 14, 'middle')
b += text((xl + xr) / 2, base + 41, '混进训练集的公开测试题（句）', 'muted', 14, 'middle')
figs['fig13'] = fig(230, '公开与私有测试集上的准确率随泄漏题数的变化', b, '图 13　实验 03 里的 3-gram 模型：公开测试题一句句混进训练集，公开卷的准确率一路涨，没公开过的卷子几乎不动。')

# 图 14：Goodhart（示意曲线）
b = ''; xl, xr, yt, base = 30, 400, 34, 212; X = lambda x: xl + x / 10 * (xr - xl); Y = lambda v: base - v / 1.05 * (base - yt); ts = 4.5
real = lambda x: .9 * (1 - math.exp(-x / 2.4)) - (.03 * (x - ts) if x > ts else 0); sco = lambda x: .9 * (1 - math.exp(-x / 2.4)) + (.02 * (x - ts) if x > ts else 0)
b += line(xl, base, xr, base) + line(xl, base, xl, yt) + line(X(ts), base, X(ts), yt - 4, 'muted', 1.5, '5 4') + text(X(ts), yt - 12, '开始针对榜单优化', 'muted', 14, 'middle')
b += poly([(X(i / 10), Y(real(i / 10))) for i in range(101)], 'ok', 3) + poly([(X(i / 10), Y(sco(i / 10))) for i in range(101)], 'warn', 3)
b += text(X(10) + 8, Y(sco(10)) + 6, '榜单分数', 'warn', 15) + text(X(10) + 8, Y(real(10)) + 6, '真实能力', 'ok', 15) + text(X(1.7), Y(.3), '两条线重合', 'fg', 15)
b += arrow(X(9.4), Y((sco(9.4)+real(9.4))/2), X(9.4), Y(sco(9.4)) + 3, 'fg', 1.8) + arrow(X(9.4), Y((sco(9.4)+real(9.4))/2), X(9.4), Y(real(9.4)) - 3, 'fg', 1.8) + text(X(9.4) - 8, Y((sco(9.4)+real(9.4))/2) + 5, '虚高', 'fg', 15, 'end')
b += text((xl + xr) / 2, base + 22, '投入的训练和调参', 'muted', 14, 'middle')
figs['fig14'] = fig(242, '榜单分数与真实能力在针对榜单优化之后分开', b, '图 14　Goodhart 定律的示意（曲线是画出来的，不是实测）。虚线左边分数能代表能力；右边分数继续涨，能力停住，还可能往回掉一点。')

# 图 15：N 个里挑最好
b = ''; xl, xr, yt, base = 52, 440, 14, 190; X = lambda n: xl + (n - 1) / 29 * (xr - xl); Y = lambda v: base - (v - .6) / .4 * (base - yt)
for v in (.6, .7, .8, .9, 1): b += line(xl, Y(v), xr, Y(v)) + text(xl - 8, Y(v) + 5, f'{v*100:.0f}%', 'muted', 14, 'end')
b += line(xl, Y(.7), xr, Y(.7), 'ok', 3) + text(xr, Y(.7) + 21, '每个变体的真实水平 70%', 'ok', 15, 'end')
b += poly([(X(n), Y(exp_max(n))) for n in range(1, 31)], 'warn', 3)
for n, dx, dy, an in ((3, 4, 29, 'start'), (10, 4, 22, 'start'), (27, 0, 18, 'middle')): b += dot(X(n), Y(exp_max(n)), 'warn', 5.5) + text(X(n) + dx, Y(exp_max(n)) + dy, f'挑 {n} 个：{pc0(exp_max(n))}', 'warn', 15, an, halo=True)
for n in (1, 10, 20, 30): b += text(X(n), base + 20, str(n), 'muted', 14, 'middle')
b += text((xl + xr) / 2, base + 41, '变体个数', 'muted', 14, 'middle')
figs['fig15'] = fig(240, '挑最高分公布时分数随变体个数虚高', b, '图 15　做 <i>N</i> 个水平完全一样的变体，各考一次 10 道题，只公布最高分。橙线是公布出来的分数的平均值。')

# 图 16：分差与胜率
b = ''; xl, xr, yt, base = 52, 460, 14, 190; X = lambda d: xl + (d + 100) / 600 * (xr - xl); Y = lambda p: base - p * (base - yt)
for v in (0, .25, .5, .75, 1): b += line(xl, Y(v), xr, Y(v)) + text(xl - 8, Y(v) + 5, f'{v*100:.0f}%', 'muted', 14, 'end')
b += poly([(X(d), Y(wr(d))) for d in range(-100, 501, 10)], 'accent', 3)
for d, t, dx, dy in ((0, '0 分：50%', 10, 19), (eloof(.6), '70 分：60%', 10, 14), (eloof(2/3), '120 分：67%', -8, -21), (400, '400 分：91%', -6, 24)): b += dot(X(d), Y(wr(d)), 'accent', 5.5) + text(X(d) + dx, Y(wr(d)) + dy, t, 'fg', 14, 'middle' if d > 300 else ('end' if dx < 0 else 'start'), halo=True)
for d in (-100, 0, 100, 200, 300, 400, 500): b += text(X(d), base + 20, str(d).replace('-', '−'), 'muted', 14, 'middle')
b += text((xl + xr) / 2, base + 41, 'A 的分数减 B 的分数', 'muted', 14, 'middle')
figs['fig16'] = fig(240, '分差与预计胜率的曲线', b, '图 16　分差换成 A 的预计胜率。看几个点：差 0 分是五五开，差 400 分大约十场赢九场。')

# 图 17：三场对战
b = ''; xl, xr = 70, 430; X = lambda i: xl + i / 3 * (xr - xl); Y = lambda r: 110 - (r - 1000) * 5.0
ras = [1000] + [e[4] for e in E1]; rbs = [1000] + [e[5] for e in E1]
b += line(xl, Y(1000), xr, Y(1000), 'line', 1.5, '5 4')
b += poly([(X(i), Y(r)) for i, r in enumerate(ras)], 'accent', 3) + poly([(X(i), Y(r)) for i, r in enumerate(rbs)], 'warn', 3)
for i in range(1, 4):
    up = -12; b += dot(X(i), Y(ras[i]), 'accent') + dot(X(i), Y(rbs[i]), 'warn')
    b += text(X(i), Y(ras[i]) - 11, f1(ras[i]), 'accent', 15, 'middle') + text(X(i), Y(rbs[i]) + 22, f1(rbs[i]), 'warn', 15, 'middle')
    b += text(X(i), 240, f'第 {i} 场', 'fg', 15, 'middle') + text(X(i), 260, 'A 赢' if GAMES[i-1] else 'B 赢', 'accent' if GAMES[i-1] else 'warn', 15, 'middle')
b += dot(X(0), Y(1000), 'fg') + text(X(0) - 10, Y(1000) + 5, '1000', 'fg', 15, 'end') + text(X(0), 240, '开始', 'fg', 15, 'middle')
figs['fig17'] = fig(272, '三场对战里两个模型分数的变化', b, f'图 17　三场对战，A 的分数（蓝）和 B 的分数（橙）。第 3 场 A 输掉的 {f2(abs(E1[2][3]))} 分，比第 2 场赢到的 {f2(E1[1][3])} 分多。')

# 图 18：裁判换顺序
b = qnums(18)
def picks(y, vals):
    s = ''
    for i, a in enumerate(vals):
        x = 108 + i * 36; col = 'accent' if a else 'warn'
        s += f'<circle cx="{x}" cy="{y}" r="13" {C(col)}/>' + text(x, y + 5.5, 'A' if a else 'B', 'bg', 15, 'middle', 600)
    return s
b += text(4, 50, 'A 放前面', 'fg', 15) + picks(44, AF) + text(4, 98, 'B 放前面', 'fg', 15) + picks(92, BF)
for i, j in enumerate(JD):
    if j == '1': b += box(108 + i * 36 - 17, 25, 34, 86, 'fg', 2, 8, '4 3')
b += text(470, 50, f'{JA1}', 'accent', 17, 'end', 600) + text(470, 98, f'{JA2}', 'accent', 17, 'end', 600)
figs['fig18'] = fig(120, '同样十对回答，交换先后顺序再评一次', b, '图 18　同样 10 对回答，裁判评两遍，第二遍交换先后。圆圈里是它选的赢家，右边是选 A 的次数。虚线框里的 4 对，谁放前面它就选谁（示意数据）。')

# ———— 输出 ————
(HERE / 'toy.json').write_text(json.dumps({'toy': toy, 'lab': {k: v for k, v in L.items() if k != 'judge'}, 'n': {k: v for k, v in N.items() if not k.endswith('table')}}, ensure_ascii=False, indent=1), encoding='utf-8')
srcp = HERE / 'article.src.md'
if srcp.exists():
    src = srcp.read_text(encoding='utf-8')
    used = set(re.findall(r'\{\{n:([a-zA-Z0-9_]+)\}\}', src)); missing = used - set(N); assert not missing, missing
    unusedf = [k for k in figs if '{{' + k + '}}' not in src]
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k in used: src = src.replace('{{n:' + k + '}}', N[k])
    left = re.findall(r'\{\{[^}]+\}\}', src); assert not left, left
    maths = re.findall(r'\$\$[\s\S]*?\$\$|(?<!\$)\$[^$\n]+\$', re.sub(r'<svg[\s\S]*?</svg>', '', src)); bare = [m for m in maths if re.search(r'(?<!\\)%', m)]; assert not bare, bare   # 公式里裸的 % 会被当成注释
    (ROOT / 'src/content/blog/model-evaluation.md').write_text(src, encoding='utf-8')
    print('没用上的数：', sorted(set(N) - used)); print('没用上的图：', unusedf)
if __name__ == '__main__':
    print(json.dumps({k: v for k, v in N.items() if not k.endswith('table')}, ensure_ascii=False)); print(json.dumps({k: v for k, v in L.items() if k != 'judge'}))
