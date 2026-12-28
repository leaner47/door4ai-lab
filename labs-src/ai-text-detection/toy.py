"""AI 检测一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/ai-text-detection/toy.py
  → 调 node 跑 run_core.mjs（和实验页同一份 core.js、同一份语料），得到页内小模型的真实数字
  → 生成 src/content/blog/ai-text-detection.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 toy.json，并把同一组数写进实验页的 TOY 常量
两句话的概率、20 篇作文的分数、绿名单的候选分数都是示意数字；真实出处的数字单独列在「公开数据」一节。
"""
import math, json, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 贯穿算例一：两句各 5 个 token 的话（概率为示意） ————
JIA = [('今天', 2), ('天气', 4), ('非常', 2), ('好', 2), ('。', 4)]          # (token, 1/概率)
YI = [('今天', 2), ('楼下', 16), ('的', 4), ('桂花', 64), ('开了', 8)]
bits = lambda s: [math.log2(d) for _, d in s]
mean = lambda a: sum(a) / len(a)
def sd(a): m = mean(a); return math.sqrt(sum((x - m) ** 2 for x in a) / len(a))
BJ, BY = bits(JIA), bits(YI); MJ, MY = mean(BJ), mean(BY); SJ, SY = sd(BJ), sd(BY)
assert BJ == [1, 2, 1, 1, 2] and BY == [1, 4, 2, 6, 3]

# ———— 同一个位置，三个人写（「北京」后面的 4 个候选，概率取自模型评测那一讲） ————
CAND4 = [('的', .5), ('今天', .25), ('市', .125), ('是', .125)]
CB = [-math.log2(p) for _, p in CAND4]
WHO = {'ai': [.5, .25, .125, .125], 'free': [.25] * 4, 'stock': [1, 0, 0, 0]}
WAVG = {k: sum(f * b for f, b in zip(v, CB)) for k, v in WHO.items()}

# ———— 贯穿算例二：20 篇作文的平均意外程度（示意） ————
AI20 = [1.2, 1.4, 1.5, 1.7, 1.8, 2.0, 2.2, 2.4, 2.7, 3.1]
HU20 = [1.6, 2.1, 2.5, 2.6, 2.8, 3.0, 3.2, 3.4, 3.7, 4.1]
LINES = [1.55, 1.95, 2.65]
HITS = [(sum(x < t for x in AI20), sum(x < t for x in HU20)) for t in LINES]

# ———— 贯穿算例三：1000 篇作文 ————
TPR, FPR = .26, .09                                      # OpenAI 2023 年检测器自己公布的数
def ledger(n, share, tpr, fpr):
    ai = n * share; hu = n - ai; a, b = ai * tpr, hu * fpr
    return dict(ai=ai, hu=hu, hit=a, miss=ai - a, wrong=b, ok=hu - b, prec=a / (a + b), flagged=a + b, left=(ai - a) / (n - a - b))
L10, L60 = ledger(1000, .1, TPR, FPR), ledger(1000, .6, TPR, FPR)
L99 = ledger(1000, .01, .99, .01)
NEWT, NEWF = 1 - 2 / 297, .0054                          # Epoch AI 2026：直接写的漏掉 2/297；0/495 误判的 90% 区间上端 0.54%
LNEW = ledger(1000, .1, NEWT, NEWF)
F3 = 19 / 495; LD3 = ledger(1000, .1, 1 - 1 / 297, F3)      # 同一次测试的检测器三

# ———— 贯穿算例四：绿名单水印 ————
CW = [('很好', 2.0), ('不错', 1.5), ('真热', 1.0), ('转凉', 0.5)]; GREEN_I = 1; DELTA = 2.0
E0 = [math.exp(z) for _, z in CW]; S0 = sum(E0); P0 = [e / S0 for e in E0]
E1 = [math.exp(z + (DELTA if i == GREEN_I else 0)) for i, (_, z) in enumerate(CW)]; S1 = sum(E1); P1 = [e / S1 for e in E1]
GAM = .25
TOK17 = ['今天', '天气', '不错', '，', '楼下', '的', '桂花', '开', '了', '，', '风', '一', '吹', '，', '满', '院', '香']
GR = [None, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1]
T16 = len(TOK17) - 1; G16 = sum(g for g in GR if g)
assert (T16, G16) == (16, 11) and len(set(zip(TOK17, TOK17[1:]))) == 16      # 16 个「前后对」互不重复
VAR16 = T16 * GAM * (1 - GAM); SD16 = math.sqrt(VAR16); EXP16 = T16 * GAM
def z(g, T): return (g - T * GAM) / math.sqrt(T * GAM * (1 - GAM))
def tail(T, k, p=GAM): return sum(math.comb(T, j) * p ** j * (1 - p) ** (T - j) for j in range(k, T + 1))
Z16 = z(G16, T16); P16 = tail(T16, G16)
Z64 = z(44, 64); Z300 = z(105, 300); Z5 = z(5, 5); P5 = tail(5, 5)
P200 = tail(200, math.ceil(50 + 4 * math.sqrt(200 * .1875))); 
KEEP = {e: (1 - e) ** 2 for e in (.10, .25)}

# ———— 公开数据（出处见文末延伸阅读与交回报告） ————
LIANG = [('托福作文，外语学习者写', 61.22), ('同一批，用词改得丰富', 11.77), ('美国八年级学生作文', 5.19), ('同一批，用词改得简单', 56.65)]
PAPER = [('AI 写的第一篇', 'accent', (99.9, 24.68, 49.97)), ('AI 写的第二篇', 'accent', (67.6, 7.15, 69.8)), ('学生自己写的', 'warn', (30.1, 25.22, 35.94))]
PLAT = ['知网', '万方', '维普']

# ———— 页内小模型的真实数字 ————
CORE = json.loads(subprocess.run(['node', str(HERE / 'run_core.mjs')], capture_output=True, text=True, check=True).stdout)

# ———— 文中用到的数字 ————
f2 = lambda v: f'{v:.2f}'
f3 = lambda v: f'{v:.3f}'
pt = lambda v, d=1: f'{v * 100 + 1e-9:.{d}f}%'          # 加一点点，让 81.25 进成 81.3
ptm = lambda v, d=1: pt(v, d).replace('%', '\\%')
wan = lambda n: f'{n / 10000:.0f} 万'
N = {
    'mj': f'{MJ:.1f}', 'my': f'{MY:.1f}', 'pj': f2(2 ** MJ), 'py': f2(2 ** MY), 'sj': f2(SJ), 'sy': f2(SY),
    'vj': f2(SJ ** 2), 'vy': f2(SY ** 2), 'ssj': f'{SJ ** 2 * 5:.1f}', 'ssy': f'{SY ** 2 * 5:.1f}',
    'w_ai': f2(WAVG['ai']), 'w_free': f2(WAVG['free']), 'w_stock': f'{WAVG["stock"]:.0f}',
    'hit': f'{L10["hit"]:.0f}', 'miss': f'{L10["miss"]:.0f}', 'wrong': f'{L10["wrong"]:.0f}', 'ok': f'{L10["ok"]:.0f}', 'flag': f'{L10["flagged"]:.0f}',
    'prec': pt(L10['prec']), 'prec_m': ptm(L10['prec']), 'left': pt(L10['left']), 'left_m': ptm(L10['left']), 'unflag': f'{1000 - L10["flagged"]:.0f}',
    'hit6': f'{L60["hit"]:.0f}', 'wrong6': f'{L60["wrong"]:.0f}', 'flag6': f'{L60["flagged"]:.0f}', 'prec6': pt(L60['prec']), 'prec6_m': ptm(L60['prec']),
    'h99': f'{L99["hit"]:.1f}', 'w99': f'{L99["wrong"]:.1f}',
    'nhit': f'{LNEW["hit"]:.0f}', 'nwrong': f'{LNEW["wrong"]:.1f}', 'nprec': pt(LNEW['prec'], 0), 'nprec_m': ptm(LNEW['prec'], 0),
    'f3_m': ptm(F3), 'hit3': f'{LD3["hit"]:.0f}', 'wrong3': f'{LD3["wrong"]:.0f}', 'prec3': pt(LD3['prec'], 0),
    **{f'e{i}': f3(v) for i, v in enumerate(E0)}, 's0': f3(S0), 'eg': f3(E1[GREEN_I]), 's1': f3(S1),
    **{f'p{i}': pt(v) for i, v in enumerate(P0)}, **{f'q{i}': pt(v) for i, v in enumerate(P1)}, 'pg_m': ptm(P0[GREEN_I]), 'qg_m': ptm(P1[GREEN_I]), 'q0_m': ptm(P1[0]),
    'sure': f'{math.exp(DELTA - 10) * 100:.2f}%', 'sure_m': f'{math.exp(DELTA - 10):.5f}',
    'sd16': f3(SD16), 'z16': f2(Z16), 'p16': pt(P16, 3), 'p16one': f'{round(1 / P16, -2):.0f}', 'z64': f2(Z64), 'z300': f'{Z300:.0f}', 'z5': f2(Z5), 'sd5': f3(math.sqrt(5 * .1875)), 'p5one': f'{1 / P5:.0f}',
    'p200': f'{P200 * 1e5:.0f}',
    'k10': f2(KEEP[.10]), 'k25': f'{KEEP[.25]:.4f}', 'zk10': f2(Z16 * KEEP[.10]), 'zk25': f2(Z16 * KEEP[.25]),
    'li0': '61%', 'li1': '12%', 'li2': '5%', 'li3': '57%',
    'nA': wan(CORE['nA']), 'fA': str(CORE['filesA']), 'fB': str(CORE['filesB']), 'fH': str(CORE['filesH']),
    'ht0': f'{CORE["before"]["mean"]:.1f}', 'ht1': f'{CORE["after"]["mean"]:.1f}', 'htp0': f'{CORE["before"]["ppl"]:.0f}', 'htp1': f'{CORE["after"]["ppl"]:.1f}', 'htn': f'{CORE["before"]["n"]:,}',
    'd20s': pt(CORE['det']['20']['self'], 0), 'd20o': pt(CORE['det']['20']['other'], 1), 'd80s': pt(CORE['det']['80']['self'], 1), 'd80o': pt(CORE['det']['80']['other'], 1), 'd40s': pt(CORE['det']['40']['self'], 0),
    **{f'rp{i}': pt(r['ppl'], 0) for i, r in enumerate(CORE['rw'])}, **{f'rw{i}': pt(r['wm'], 0) for i, r in enumerate(CORE['rw'])},
}
N['linetable'] = '\n'.join(f'| {t:.2f} bit | {a} / 10 | {h} / 10 |' for t, (a, h) in zip(LINES, HITS))

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, op=None): return f'style="fill:var(--{v}){";fill-opacity:"+str(op) if op else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None, raw=False):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{s if raw else esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{max(h, 0.8):.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
def tw(s, size=15): return sum(size if ord(c) > 0x2e7f else size * 0.56 for c in s)
figs = {}

# 两句话的柱子：图 1、2、4 共用
def sent(x0, toks, col, base, u, bw, gap, prob=False, size=16, below=False):
    b = ''
    for i, (t, d) in enumerate(toks):
        x = x0 + i * (bw + gap); h = math.log2(d) * u
        b += rect(x, base - h, bw, h, col, 3) + text(x + bw / 2, base + 43 if below else base - h - 8, f'{math.log2(d):.0f}', col, 16, 'middle', weight=600)
        b += text(x + bw / 2, base + 21, t, 'fg', size, 'middle')
        if prob: b += text(x + bw / 2, base + 45, f'1/{d}', 'muted', 15, 'middle')
    return b
b = text(8, 24, '意外程度（bit）', 'muted', 15) + sent(70, JIA, 'accent', 150, 40, 56, 22, prob=True) + line(58, 150, 462, 150, 'line') + text(50, 195, '概率', 'muted', 15, 'end')
figs['fig1'] = fig(480, 206, '甲句五个 token 各自的意外程度', b, '图 1　甲句逐 token 读一遍。柱子是意外程度，下面一行是语言模型事先给它的概率：1/2 换成 1 bit，1/4 换成 2 bit。')

def pair(extra):
    b = ''; base = 166; u = 21; bw = 30; gap = 13
    for x0, toks, col, name, m, s in ((14, JIA, 'accent', '甲句（模型写的）', MJ, SJ), (258, YI, 'warn', '乙句（人写的）', MY, SY)):
        wd = 5 * bw + 4 * gap
        b += text(x0, 22, name, col, 16, weight=600) + extra(x0, wd, base, u, m, s, col)
        b += sent(x0, toks, col, base, u, bw, gap, size=15, below=True) + line(x0 - 6, base, x0 + wd + 6, base, 'line')
    return b
def meanline(x0, wd, base, u, m, s, col): return ''
b = pair(meanline)
for x0, m in ((14, MJ), (258, MY)):
    y = 166 - m * 21; b += line(x0 - 6, y, x0 + 210, y, 'fg', 1.8, '6 4')
    b += text(x0, 238, f'平均 {m:.1f} bit，困惑度 {2 ** m:.2f}', 'fg', 15)
figs['fig2'] = fig(480, 248, '两句话的意外程度与平均值', b, '图 2　token 下面的数是它的意外程度，虚线是各自的平均。甲句的柱子又矮又齐，乙句到「桂花」突然跳高，平均线也跟着抬高。')

# 图 3：同一个位置，三种写法
b = text(8, 24, '候选', 'muted', 15) + text(66, 24, '意外', 'muted', 15)
cols3 = [(126, '模型自己写', 'accent', 'ai'), (248, '人随手写', 'warn', 'free'), (364, '人写套话', 'warn', 'stock')]
for x, n, c, _ in cols3: b += text(x, 24, n, c, 16, weight=600)
for i, ((t, p), bt) in enumerate(zip(CAND4, CB)):
    y = 40 + i * 36
    b += text(8, y + 19, t, 'fg', 16) + text(66, y + 19, f'{bt:.0f} bit', 'muted', 15)
    for x, n, c, k in cols3:
        f = WHO[k][i]
        if f: b += rect(x, y + 4, 66 * f, 20, c, 3) + text(x + 66 * f + 6, y + 20, f'{f * 100:g}%', c, 14)
        else: b += text(x, y + 20, '0', 'muted', 14)
y = 40 + 4 * 36 + 24
b += text(8, y, '平均意外', 'fg', 16, weight=600)
for x, n, c, k in cols3: b += text(x, y, f'{WAVG[k]:g} bit', c, 17, weight=600)
figs['fig3'] = fig(480, y + 14, '同一个位置三种写法各自的平均意外程度', b, '图 3　「北京」后面的同一个位置，模型给四个候选的概率是 1/2、1/4、1/8、1/8。三列是三种写法各自选它们的比例，最后一行是平均下来有多意外。')

# 图 4：起伏
b = pair(lambda x0, wd, base, u, m, s, col: rect(x0 - 6, base - (m + s) * u, wd + 12, 2 * s * u, 'fg', 0, .12))
for x0, m, s in ((14, MJ, SJ), (258, MY, SY)):
    y = 166 - m * 21; b += line(x0 - 6, y, x0 + 210, y, 'fg', 1.8, '6 4') + text(x0, 238, f'平均 {m:.1f}，起伏 {s:.2f} bit', 'fg', 15)
figs['fig4'] = fig(480, 248, '两句话的起伏', b, '图 4　灰带是平均值上下各一个「起伏」。甲句的带子窄，每个 token 都差不多；乙句的带子宽，有的平，有的跳。')

# 图 5：荷塘月色，读之前与读一遍之后
SENT, B0, B1 = CORE['sent'], CORE['before']['bits'], CORE['after']['bits']
b = ''; n = len(SENT); step = 460 / n; bw = step - 4; u = 4.4
for r, (bb, name) in enumerate(((B0, f'没读过：全文平均 {CORE["before"]["mean"]:.1f} bit'), (B1, f'读过一遍：全文平均 {CORE["after"]["mean"]:.1f} bit'))):
    base = 132 + r * 124
    b += text(10, 20 if r == 0 else base - 66, name, 'warn', 16, weight=600)
    for i, (c, v) in enumerate(zip(SENT, bb)):
        x = 10 + i * step
        b += rect(x, base - v * u, bw, v * u, 'warn', 2) + text(x + bw / 2, base + 18, c, 'fg', 15, 'middle')
    k = SENT.index('泻'); b += text(10 + k * step + bw / 2, base - bb[k] * u - 7, f'{bb[k]:.1f}', 'warn', 15, 'middle', weight=600) + line(6, base, 474, base, 'line')
figs['fig5'] = fig(480, 286, '同一句话在小模型读过之前与之后的逐字意外程度', b, f'图 5　实验页里的小模型真算出来的数，上下两排用同一把尺子。文字一个没变，只是让模型先读过一遍原文，柱子就塌了下去，比如「泻」从 {B0[SENT.index("泻")]:.1f} bit 降到 {B1[SENT.index("泻")]:.1f}。')

# 图 6：Liang 等人
b = ''
for i, (t, v) in enumerate(LIANG):
    y = 10 + i * 40 + (14 if i > 1 else 0); strong = i % 2 == 0
    b += text(8, y + 20, t, 'fg' if strong else 'muted', 16) + rect(216, y + 3, 200 * v / 65, 24, 'warn', 3, None if strong else .55) + text(216 + 200 * v / 65 + 8, y + 20, f'{v:.0f}%', 'warn', 16, weight=600)
figs['fig6'] = fig(480, 190, '七个检测器对四组人写作文的平均误判率', b, '图 6　条形是 7 个检测器平均把多少篇判成 AI 写的。颜色醒目的两条是人写的原稿，颜色淡的两条是同一批作文让 ChatGPT 换过用词。只换用词，误判率就从一头到了另一头。')

# 图 7：20 篇作文，三个位置的线
X = lambda v: 30 + (v - 1) * 420 / 3.3
b = text(466, 74, 'AI 写的 10 篇', 'accent', 16, 'end', weight=600) + text(466, 146, '人写的 10 篇', 'warn', 16, 'end', weight=600)
for t, lab in zip(LINES, 'ABC'): b += line(X(t), 32, X(t), 180, 'fg', 1.8, '5 4') + text(X(t), 24, lab, 'fg', 16, 'middle', weight=600)
for v in AI20: b += f'<circle cx="{X(v):.1f}" cy="96" r="6" {C("accent")}/>'
for v in HU20: b += f'<circle cx="{X(v):.1f}" cy="168" r="6" {C("warn")}/>'
b += line(24, 196, 466, 196, 'line')
for v in (1, 2, 3, 4): b += line(X(v), 192, X(v), 200, 'muted', 1.4) + text(X(v), 218, v, 'muted', 15, 'middle')
b += text(466, 240, '平均意外程度（bit）', 'muted', 15, 'end') + text(24, 240, '← 判成 AI　　判成人写 →', 'muted', 15)
figs['fig7'] = fig(480, 250, '20 篇作文的平均意外程度和三条判定线', b, '图 7　一个点是一篇作文。落在线左边的都判成 AI。两排点有一段是重叠的，A、B、C 三条线，没有一条能把蓝点和橙点分干净。')

# 图 8：1000 篇作文
def cells(x0, y0, idx, cols=50, c=9.2, s=7.2): return ''.join(f'M{x0 + (i % cols) * c:.1f} {y0 + (i // cols) * c:.1f}h{s}v{s}h-{s}z' for i in idx)
b = text(10, 22, 'AI 写的 100 篇', 'accent', 16, weight=600) + f'<path d="{cells(10, 32, range(26))}" {C("accent")}/><path d="{cells(10, 32, range(26, 100))}" {C("accent", .25)}/>'
b += text(10, 80, '人写的 900 篇', 'warn', 16, weight=600) + f'<path d="{cells(10, 90, range(81))}" {C("warn")}/><path d="{cells(10, 90, range(81, 900))}" {C("warn", .22)}/>'
y = 282
b += rect(10, y - 12, 14, 14, 'accent', 2) + text(30, y, f'标红，抓对了 {L10["hit"]:.0f} 篇', 'fg', 15) + rect(250, y - 12, 14, 14, 'accent', 2, .25) + text(270, y, f'漏掉 {L10["miss"]:.0f} 篇', 'fg', 15)
b += rect(10, y + 14, 14, 14, 'warn', 2) + text(30, y + 26, f'标红，冤枉了 {L10["wrong"]:.0f} 篇', 'fg', 15) + rect(250, y + 14, 14, 14, 'warn', 2, .22) + text(270, y + 26, f'放过 {L10["ok"]:.0f} 篇', 'fg', 15)
figs['fig8'] = fig(480, y + 38, '1000 篇作文被检测之后的四种结果', b, f'图 8　一格是一篇作文，颜色醒目的是被标红的，颜色淡的没有标红。醒目的橙格（冤枉的 {L10["wrong"]:.0f} 篇）是醒目的蓝格（抓对的 {L10["hit"]:.0f} 篇）的三倍多。')

# 图 9：占比与可信度
def prec(a, t=TPR, f=FPR): return a * t / (a * t + (1 - a) * f) if a else 0
X9 = lambda a: 56 + a * 390; Y9 = lambda p: 236 - p * 200
b = ''
for v in (0, .25, .5, .75, 1): b += line(56, Y9(v), 446, Y9(v), 'line', 1) + text(48, Y9(v) + 5, f'{v * 100:.0f}%', 'muted', 14, 'end')
for v in (0, .1, .2, .4, .6, .8, 1): b += text(X9(v), 256, f'{v * 100:.0f}%', 'muted', 14, 'middle')
b += line(X9(0), Y9(0), X9(1), Y9(1), 'muted', 1.6, '5 4')
b += '<polyline points="' + ' '.join(f'{X9(i / 100):.1f},{Y9(prec(i / 100)):.1f}' for i in range(101)) + f'" {S_("accent", 2.6)}/>'
for a, L, anc, dx, dy in ((.1, L10, 'end', 6, -14), (.6, L60, 'end', -10, -10)):
    b += line(X9(a), Y9(0), X9(a), Y9(L['prec']), 'fg', 1.2, '3 4') + f'<circle cx="{X9(a):.1f}" cy="{Y9(L["prec"]):.1f}" r="6" {C("accent")}/>' + text(X9(a) + dx, Y9(L['prec']) + dy, pt(L['prec']), 'accent', 16, anc, weight=600)
b += text(8, 18, '标红的里面，真是 AI 写的占多少', 'muted', 15) + text(446, 280, '这堆作文里 AI 写的占多少', 'muted', 15, 'end') + text(X9(.80), Y9(.60), '随手抽一篇', 'muted', 15, 'middle')
figs['fig9'] = fig(480, 290, '标红的可信度随 AI 稿占比的变化', b, f'图 9　蓝线是同一个检测器（认出率 26%，误判率 9%）。横轴从 10% 走到 60%，标红的可信度从 {pt(L10["prec"])} 走到 {pt(L60["prec"])}。灰色虚线是不用检测器、随手抽一篇的情况。')

# 图 10：绿名单加分
b = ''; h = 40; lx = 70
b += text(lx, 24, '原来', 'muted', 16) + text(lx + 200, 24, '绿的加 2 分之后', 'muted', 16)
mx = max(P0 + P1)
for i, (t, zz) in enumerate(CW):
    y = 38 + i * h; g = i == GREEN_I; c = 'ok' if g else 'muted'; ct = 'ok' if g else 'muted'
    b += text(lx - 10, y + 19, t, 'ok' if g else 'fg', 16, 'end', weight=600 if g else None)
    for x0, p in ((lx, P0[i]), (lx + 200, P1[i])): b += rect(x0, y, 130 * p / mx, 26, c, 3, None if g else .45) + text(x0 + 130 * p / mx + 7, y + 19, pt(p), ct, 15)
figs['fig10'] = fig(480, 38 + 4 * h + 2, '绿名单里的候选加分前后的概率', b, '图 10　「今天天气」后面的四个候选。这一步抽到的绿名单里只有「不错」。加分之后它更容易被抽中，其余三个仍然可能。')

# 图 11：16 个 token 数绿
def strip17(hi=None, y0=10):
    b = ''; x = 8; y = y0
    for i, (t, g) in enumerate(zip(TOK17, GR)):
        w = 18 + tw(t, 17)
        if x + w > 474: x = 8; y += 46
        if g is None: b += box(x, y, w, 34, 'line', 1.4, dash='4 3') + text(x + w / 2, y + 23, t, 'muted', 17, 'middle')
        elif g: b += rect(x, y, w, 34, 'ok', 6, .22) + box(x, y, w, 34, 'ok', 2) + text(x + w / 2, y + 23, t, 'fg', 17, 'middle')
        else: b += box(x, y, w, 34, 'line', 1.6) + text(x + w / 2, y + 23, t, 'fg', 17, 'middle')
        x += w + 7
    return b, y + 34
body, yb = strip17()
figs['fig11'] = fig(480, yb + 10, '一段话里 16 个 token 的颜色', body, f'图 11　绿框是落在绿名单里的 token。第一个「今天」前面没有 token，查不出名单，不算。剩下 {T16} 个里，绿的有 {G16} 个。')

# 图 12：碰巧能有几个绿的
PM = [math.comb(16, k) * GAM ** k * (1 - GAM) ** (16 - k) for k in range(17)]
b = ''; base = 190; step = 26.4; x0 = 18; u = 140 / max(PM)
for k, p in enumerate(PM):
    x = x0 + k * step; b += rect(x, base - p * u, step - 6, p * u, 'ok' if k >= G16 else 'muted', 2, None if k >= G16 else .45) + text(x + (step - 6) / 2, base + 19, k, 'ok' if k == G16 else 'muted', 14, 'middle', weight=600 if k == G16 else None)
cx = lambda k: x0 + k * step + (step - 6) / 2
b += line(14, base, 466, base, 'line')
b += text(cx(4), 24, '碰巧，平均 4 个', 'muted', 16, 'middle')
b += arrow(cx(G16), 112, cx(G16), base - 8, 'ok') + text(cx(G16) - 6, 82, f'数出来 {G16} 个', 'ok', 16, 'middle', weight=600) + text(cx(G16) - 6, 103, f'离平均 {Z16:.2f} 个标准差', 'ok', 15, 'middle')
b += text(466, base + 42, '16 个 token 里绿的个数', 'muted', 15, 'end')
figs['fig12'] = fig(480, base + 52, '没有水印时 16 个 token 里绿的个数的分布', b, f'图 12　没加水印的话，绿的个数按二项分布散开，绝大多数落在 1 到 7 之间。{G16} 个及以上加起来只有 {pt(P16, 3)}，柱子矮得看不见。')

# 图 13：z 随长度
X13 = lambda T: 50 + T * 400 / 330; Y13 = lambda v: 222 - v * 19
b = ''
for v in (0, 2, 4, 6, 8, 10): b += text(42, Y13(v) + 5, v, 'fg' if v == 4 else 'muted', 14, 'end') + (line(50, Y13(v), 450, Y13(v), 'line', 1) if v != 4 else line(50, Y13(4), 450, Y13(4), 'fg', 1.6, '6 4'))
for T in (16, 64, 128, 200, 300): b += text(X13(T), 242, T, 'muted', 14, 'middle')
sA, sB = (11 / 16 - GAM) / math.sqrt(.1875), (.35 - GAM) / math.sqrt(.1875)
b += '<polyline points="' + ' '.join(f'{X13(T):.1f},{Y13(sA * math.sqrt(T)):.1f}' for T in range(0, 99, 2)) + f'" {S_("ok", 2.8)}/>'
b += '<polyline points="' + ' '.join(f'{X13(T):.1f},{Y13(sB * math.sqrt(T)):.1f}' for T in range(0, 331, 5)) + f'" {S_("ok", 2.2, "2 4")}/>'
for T, v, s, dx, dy, anc in ((16, Z16, f'{Z16:.2f}', 8, 19, 'start'), (64, Z64, f'{Z64:.2f}', 10, 16, 'start'), (300, Z300, f'{Z300:.0f}', 0, 25, 'middle')):
    b += f'<circle cx="{X13(T):.1f}" cy="{Y13(v):.1f}" r="5.5" {C("ok")}/>' + text(X13(T) + dx, Y13(v) + dy, s, 'ok', 15, anc, weight=600)
b += text(X13(104), Y13(8.75), '绿的占 11/16', 'ok', 15) + text(X13(170), Y13(.75), '绿的占 35%', 'ok', 15, 'middle') + text(8, 18, 'z', 'muted', 16, italic=True) + text(450, 264, '数了多少个 token', 'muted', 15, 'end')
figs['fig13'] = fig(480, 274, 'z 随文字长度增大', b, '图 13　绿的比例不变，文字越长，<i>z</i> 越大。虚线是 <i>z</i> = 4。水印加得重（实线），16 个 token 就到；加得轻（点线），要 300 个。')

# 图 14：改一个 token，断两处
TK = ['不错', '，', '楼下', '的', '桂花', '开']
def chain(y, toks, new=None):
    b = ''; x = 14; pos = []
    for t in toks: w = 20 + tw(t, 17); pos.append((x, w)); x += w + 30
    for i, t in enumerate(toks):
        x, w = pos[i]; c = 'warn' if i == new else 'line'
        b += box(x, y, w, 34, c, 2.2 if i == new else 1.6) + text(x + w / 2, y + 23, t, 'warn' if i == new else 'fg', 17, 'middle')
        if i: px, pw = pos[i - 1]; bad = new is not None and i in (new, new + 1); b += arrow(px + pw + 4, y + 17, x - 4, y + 17, 'warn' if bad else 'ok', 2, '4 3' if bad else None)
    return b
b = text(14, 22, '原来：每个箭头是一次「前一个定下一个的颜色」', 'fg', 15) + chain(34, TK) + text(14, 106, '把「楼下」换成「门口」：两个箭头都作废', 'warn', 15) + chain(118, ['不错', '，', '门口', '的', '桂花', '开'], 2)
figs['fig14'] = fig(480, 164, '改动一个 token 影响两处判断', b, '图 14　改一个 token，它自己的颜色和它后面那个 token 的颜色都要重新算，回到四分之一的机会。没碰到的箭头照旧。')

# 图 15：三篇文章，三个平台
b = ''; y = 8
for name, col, vals in PAPER:
    b += text(8, y + 18, name, col, 16, weight=600); y += 28
    for pl, v in zip(PLAT, vals):
        hi = pl == '万方'
        b += text(62, y + 16, pl, 'fg' if hi else 'muted', 15, 'end') + rect(72, y + 1, 330 * v / 100, 20, col, 3, None if hi else .4) + text(72 + 330 * v / 100 + 8, y + 16, f'{v:g}%', 'fg' if hi else 'muted', 15, weight=600 if hi else None); y += 27
    y += 12
figs['fig15'] = fig(480, y, '同样三篇文章在三个平台上的 AI 率', b, '图 15　澎湃新闻 2026 年 11 月的实测。蓝色两篇整篇由 AI 写，橙色一篇是学生自己写的。看颜色醒目的三条，它们来自同一个平台。')

# ———— 输出 ————
toy = {'jia': [[t, d] for t, d in JIA], 'yi': [[t, d] for t, d in YI], 'ai20': AI20, 'hu20': HU20, 'line': LINES[1], 'tpr': TPR, 'fpr': FPR, 'newT': round(NEWT, 4), 'newF': NEWF,
       'tok17': TOK17, 'gr': GR, 'gamma': GAM}
(HERE / 'toy.json').write_text(json.dumps({**toy, 'core': CORE}, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/ai-text-detection/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_A-Z]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/ai-text-detection.md').write_text(src, encoding='utf-8')
unused = [k for k in figs if '{{' + k + '}}' not in (HERE / 'article.src.md').read_text(encoding='utf-8')]; assert not unused, unused
print(json.dumps(N, ensure_ascii=False))
