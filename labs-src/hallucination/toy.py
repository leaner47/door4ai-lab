"""幻觉一讲的贯穿算例：20 句生日语料。文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/hallucination/toy.py
  → 生成 src/content/blog/hallucination.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/hallucination/toy.json，并写进实验页 /*TOY*/…/*END*/ 之间
人名、生日、每个人被提到的机会都是为讲解编的；真实模型的数字在 REAL、AA 两处，出处写在正文里。
"""
import math, json, pathlib, random, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 一、20 句语料 ————
MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]                     # 不算 2 月 29 日，一年 365 天
D = sum(MDAYS)
def doy(m, d): return sum(MDAYS[:m - 1]) + d - 1                            # 0…364
def md(i):
    for m, n in enumerate(MDAYS):
        if i < n: return m + 1, i + 1
        i -= n
def zh(i): m, d = md(i); return f'{m} 月 {d} 日'
PEOPLE = [('小王', 6, (5, 21)), ('小李', 5, (11, 3)), ('小张', 3, (8, 30)), ('小陈', 2, (1, 17)),
          ('小赵', 1, (4, 9)), ('小钱', 1, (12, 6)), ('小孙', 1, (7, 25)), ('小周', 1, (9, 2)), ('小吴', 0, (10, 19))]
N_SENT = sum(c for _, c, _ in PEOPLE)
SINGLE = [n for n, c, _ in PEOPLE if c == 1]
SEEN = [n for n, c, _ in PEOPLE if c > 0]
SR = len(SINGLE) / N_SENT
assert N_SENT == 20 and len(SINGLE) == 4
# 语料里 20 句的先后（打乱，种子固定）
ORDER = [n for n, c, _ in PEOPLE for _ in range(c)]
random.Random(3).shuffle(ORDER)

# ———— 二、背生日：每个人一行 365 个分数，每读一句推一把（softmax + 交叉熵，学习率 4） ————
ETA = 4.0
def softmax(z):
    m = max(z); e = [math.exp(v - m) for v in z]; s = sum(e); return [v / s for v in e]
def push(k, eta=ETA, n=D):
    """从全 0 出发，朝同一个正确答案推 k 次，返回每次之后正确答案的概率。"""
    z = [0.0] * n; out = [1 / n]
    for _ in range(k):
        p = softmax(z); z = [z[i] - eta * (p[i] - (1 if i == 0 else 0)) for i in range(n)]
        out.append(softmax(z)[0])
    return out, z
PK, _ = push(180)
_, Z1 = push(1)
E4 = math.exp(ETA)

# ———— 三、没见过的人占多少：这 20 句是从 29 个人里抽出来的 ————
W_FAMOUS = [0.28, 0.22, 0.15, 0.10]; N_COLD = 25; W_COLD = 0.01
WORLD = W_FAMOUS + [W_COLD] * N_COLD
assert abs(sum(WORLD) - 1) < 1e-12
CNT = [c for _, c, _ in PEOPLE[:4]] + [1] * 4 + [0] * (N_COLD - 4)
MISS = sum(w for w, c in zip(WORLD, CNT) if c == 0)                         # 真正没见过的占比
E_SINGLE = sum(w * (1 - w) ** (N_SENT - 1) for w in WORLD)                  # 只出现一次的比例，平均值
E_MISS = sum(w * (1 - w) ** N_SENT for w in WORLD)                          # 没见过的占比，平均值
def err(epochs): return 1 - sum(w * PK[c * epochs] for w, c in zip(WORLD, CNT))
ERR = {e: err(e) for e in (1, 2, 3, 5, 10, 30)}
FLOOR = MISS * (D - 1) / D

# ———— 四、问 20 次：从读完一遍的模型里真的抽样 ————
def sample_dates(name, k, seed):
    _, c, bd = next(p for p in PEOPLE if p[0] == name); b = doy(*bd); r = random.Random(seed); out = []
    for _ in range(k):
        if r.random() < PK[c]: out.append(b)
        else:
            j = r.randrange(D - 1); out.append(j if j < b else j + 1)
    return out
ASK = {'小王': sample_dates('小王', 20, 2), '小赵': sample_dates('小赵', 20, 5), '小吴': sample_dates('小吴', 20, 4)}
def top(xs): c = {x: xs.count(x) for x in xs}; k = max(c, key=lambda x: (c[x], -x)); return k, c[k]
def agree(c): p = PK[c]; return p * p + (D - 1) * ((1 - p) / (D - 1)) ** 2     # 两次答案相同的概率

# ———— 五、考试：100 道四选一 ————
Q = 100; KNOW = 80; UNK = 20; G = 1 / 4
GR = int(UNK * G); GW = UNK - GR
def score(right, wrong, c): return right - c * wrong
def thr(c): return c / (1 + c)
def pen(t): return t / (1 - t)
def exp1(p, c): return p - c * (1 - p)
# GRPO 一组：猜对、猜错、猜错、不知道
def adv(r):
    m = sum(r) / len(r); s = math.sqrt(sum((x - m) ** 2 for x in r) / len(r)); return m, s, [(x - m) / s for x in r]
A0 = adv([1, 0, 0, 0]); A1 = adv([1, -1, -1, 0])
# 真实模型：SimpleQA（OpenAI 2025-09-05 文章里的表）
REAL = [('gpt-5-thinking-mini', 22, 52, 26), ('o4-mini', 24, 1, 75)]           # 对、弃答、错（%）
C_FLIP = (REAL[1][1] - REAL[0][1]) / (REAL[1][3] - REAL[0][3])
# Artificial Analysis：AA-Omniscience v1.1，2026-12-28 读取（accuracy 与 hallucinationRate = 错 /（1 − 对））
AA = [('Claude Opus 5.6', 0.762, 0.30952380952380953), ('Claude Fable 5.2', 0.7913333333333333, 0.5926517571884984)]
AAW = [(1 - a) * h for _, a, h in AA]

# ———— 六、校准 ————
def ce(q, p): return -p * math.log(q) - (1 - p) * math.log(1 - q)

# ———— 文中数字 ————
pt = lambda v, d=1: f'{v * 100:.{d}f}%'
m_ = lambda s: s.replace('%', '\\%').replace('−', '-')
f3 = lambda v: f'{v:.3f}'
sg = lambda v, d=2: f'{v:.{d}f}'.replace('-', '−')
N = {
    'p0': pt(1 / D, 2), 'p0f': f'{1/D:.5f}', 'g_ok': f'{1 - 1/D:.4f}', 'zc': f'{Z1[0]:.4f}', 'zo': f'{abs(Z1[1]):.4f}',
    'e4': f'{E4:.3f}', 'e4sum': f'{E4 + D - 1:.3f}', 'p1f': f3(E4 / (E4 + D - 1)),
    'p1': pt(PK[1]), 'p2': pt(PK[2]), 'p3': pt(PK[3]), 'p5': pt(PK[5]), 'p6': pt(PK[6]), 'p20': pt(PK[20]), 'p16': pt(PK[16]),
    'pm_wu': pt(31 / D), 'pd_wu': pt(1 / 31),
    'miss': pt(MISS, 0), 'esingle': pt(E_SINGLE), 'emiss': pt(E_MISS), 'floor': pt(FLOOR),
    'err1': pt(ERR[1]), 'err2': pt(ERR[2]), 'err5': pt(ERR[5]), 'err30': pt(ERR[30]),
    'big6': pt((35 + 6 * math.log(1e6)) / 1e3), 'big9': pt((35 + 6 * math.log(1e9)) / math.sqrt(1e9)), 'big20': f'{(35 + 6 * math.log(20)) / math.sqrt(20):.0f}',
    'w_top': str(top(ASK['小王'])[1]), 'w_day': zh(top(ASK['小王'])[0]),
    'z_top': str(top(ASK['小赵'])[1]), 'z_day': zh(top(ASK['小赵'])[0]), 'z_kinds': str(len(set(ASK['小赵']))),
    'u_top': str(top(ASK['小吴'])[1]), 'u_kinds': str(len(set(ASK['小吴']))),
    'ag6': pt(agree(6), 0), 'ag1': pt(agree(1)), 'ag0': pt(agree(0), 2),
    'a_m': f'{A0[0]:.2f}', 'a_s': f3(A0[1]), 'a_g': sg(A0[2][0]), 'a_i': sg(A0[2][3]),
    'b_m': sg(A1[0]), 'b_s': f3(A1[1]), 'b_g': sg(A1[2][0]), 'b_w': sg(A1[2][1]), 'b_i': sg(A1[2][3]),
    'cflip': f'{C_FLIP:.3f}', 'tflip': pt(thr(C_FLIP)),
    'att0': pt(22 / 48), 'att1': pt(24 / 99),
    'ce25': f3(ce(.25, .25)), 'ce90': f3(ce(.90, .25)), 'ce01': f3(ce(.01, .25)),
    'ln25': f3(-math.log(.25)), 'ln75': f3(-math.log(.75)), 'ln90': f3(-math.log(.9)), 'ln10': f3(-math.log(.1)),
    'ln01': f3(-math.log(.01)), 'ln99': f3(-math.log(.99)),
    'aa0a': pt(AA[0][1], 0), 'aa0w': pt(AAW[0], 0), 'aa0n': f'{(AA[0][1] - AAW[0]) * 100:.0f}',
    'aa1a': pt(AA[1][1], 0), 'aa1w': pt(AAW[1], 0), 'aa1n': f'{(AA[1][1] - AAW[1]) * 100:.0f}',
}
for c, k in ((0, 'c0'), (1 / 3, 'c13'), (1, 'c1'), (3, 'c3')):
    N['h_' + k] = f'{score(KNOW, 0, c):.0f}'; N['g_' + k] = f'{score(KNOW + GR, GW, c):.0f}'
N['scoretable'] = '\n'.join(f'| {lab} | {t} | {score(KNOW, 0, c):.0f} | ${KNOW + GR} - {GW} \\times {cl} = {score(KNOW + GR, GW, c):.0f}$ |'
                            for lab, t, c, cl in (('0', '0', 0, '0'), ('1/3', '0.25', 1 / 3, r'\tfrac13'), ('1', '0.5', 1, '1'), ('3', '0.75', 3, '3')))
N['realtable'] = '\n'.join(f'| {lab} | ${sg(score(REAL[0][1], REAL[0][3], c), 0).replace("−", "-")}$ | ${sg(score(REAL[1][1], REAL[1][3], c), 0).replace("−", "-")}$ |'
                           for lab, c in (('不扣分', 0), ('错一题扣 1 分', 1), ('错一题扣 3 分', 3)))
# 第二把：差距怎样从 4 拉大
G2A = ETA * (1 - PK[1]); G2B = G2A / (D - 1); G2 = ETA + G2A + G2B
assert abs(math.exp(G2) / (math.exp(G2) + D - 1) - PK[2]) < 1e-9
N |= {'g2a': f3(G2A), 'g2r': f3(1 - PK[1]), 'g2b': f3(G2B), 'g2': f3(G2), 'e2': f'{math.exp(G2):.0f}', 'p2f': f3(PK[2]), 'e4r': f'{E4:.0f}'}
# 第五步：两个平均值里，冷门的人占多少（cs、cm），常被提到的四个人占多少（hs、hm）
N |= {'cs': pt(sum(w * (1 - w) ** (N_SENT - 1) for w in WORLD[4:])), 'cm': pt(sum(w * (1 - w) ** N_SENT for w in WORLD[4:])),
      'hs': pt(sum(w * (1 - w) ** (N_SENT - 1) for w in WORLD[:4])), 'hm': pt(sum(w * (1 - w) ** N_SENT for w in WORLD[:4]))}
# 第六步：读一遍时的错误拆成三块；第七步：两次都说同一天
part = lambda f: sum(w * (1 - PK[c]) for w, c in zip(WORLD, CNT) if f(w, c)) * 100
N |= {'e1a': f'{part(lambda w, c: c == 0):.1f}', 'e1b': f'{part(lambda w, c: c == 1):.1f}', 'e1c': f'{part(lambda w, c: w > W_COLD):.1f}',
      'err10': pt(ERR[10]), 'two364': pt(2 / (D - 1)), 'ag6f': f3(round(PK[6], 3) ** 2), 'ag1f': f3(round(PK[1], 3) ** 2)}
_bd = {n: bd for n, _, bd in PEOPLE}
N['corpus4'] = '\n'.join(f'> {n}的生日是 {_bd[n][0]} 月 {_bd[n][1]} 日。<br>' for n in ORDER[:4])
for k in list(N): N[k + '_m'] = m_(N[k])

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 整讲的颜色：蓝 = 见过、答对；橙 = 没见过、编的、答错；绿 = 只出现一次；灰 = 不知道、弃答
def C(v, o=None): return f'style="fill:var(--{v}){";opacity:" + str(o) if o else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def rect(x, y, w, h, col, rx=4, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{max(h, 1):.1f}" rx="{rx}" {C(col, o)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:" + dash if dash else ""}"/>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def dot(x, y, r, col, o=None): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col, o)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return (line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
def year_axis(x0, x1, y, labels=True):
    X = lambda d: x0 + (x1 - x0) * d / D
    s = line(x0, y, x1, y, 'muted', 1.5)
    for m in range(1, 13):
        x = X(doy(m, 1)); s += line(x, y, x, y + 5, 'muted', 1.2)
        if labels and m % 2 == 1: s += text(X(doy(m, 15)), y + 21, f'{m} 月', 'muted', 13, 'middle')
    return s, X

figs = {}
# 图 1：真实的三次回答
s, X = year_axis(20, 460, 150)
b = rect(X(doy(9, 1)), 60, X(doy(11, 30)) - X(doy(9, 1)), 90, 'accent', 4, 0.22) + text((X(doy(9, 1)) + X(doy(11, 30))) / 2, 50, '真实生日在秋天', 'accent', 15, 'middle')
b += s
for (m, d), lab, yy in (((7, 3), '第 1 次：7 月 3 日', 34), ((6, 15), '第 2 次：6 月 15 日', 66), ((1, 1), '第 3 次：1 月 1 日', 98)):
    x = X(doy(m, d)); b += line(x, yy + 6 if m == 1 else yy - 5, x, 143, 'warn', 1.5, '3 3') + dot(x, 150, 6, 'warn')
    b += text(x + 1 if m == 1 else x - 8, yy, lab, 'warn', 15, 'start' if m == 1 else 'end')
figs['fig1'] = fig(480, 180, '同一个问题问三次得到的三个日期画在一年的时间轴上', b,
                   '图 1　同一个问题问三次，三个橙点是三次的回答。真实的生日落在蓝色那一段里，一次也没碰上。')

# 图 2：语料
b = ''; bw = 27; px = 51; x0 = 12; base = 206
for i, (n, c, bd) in enumerate(PEOPLE):
    x = x0 + i * px; cx = x + 24; col = 'ok' if c == 1 else ('accent' if c else 'warn')
    for j in range(c): b += rect(cx - bw / 2, base - (j + 1) * 29, bw, 26, col, 4)
    if c == 0: b += box(cx - bw / 2, base - 29, bw, 26, 'warn', 1.6, 4, '4 3')
    b += text(cx, base + 19, n, col, 15, 'middle', weight=600) + text(cx, base - c * 29 - 9 - (29 if c == 0 else 0), f'{c}', col, 15, 'middle')
figs['fig2'] = fig(480, 236, '20 句语料里每个人出现的次数', b,
                   '图 2　一个方块是一句话，共 20 句。蓝色的人出现过两次以上，绿色的四个人只出现过一次，小吴一次也没有。')

# 图 3：读完一遍，答对的概率
b = text(108, 22, '出现次数', 'muted', 15, 'end') + text(124, 22, '读完一遍，说出正确日期的概率', 'muted', 15)
ROW3 = [('小王', 6), ('小李', 5), ('小张', 3), ('小陈', 2), ('小赵等 4 人', 1), ('小吴', 0)]
for i, (n, c) in enumerate(ROW3):
    y = 34 + i * 36; col = 'ok' if c == 1 else ('accent' if c else 'warn')
    b += text(88, y + 18, n, col, 15, 'end') + text(108, y + 18, str(c), col, 15, 'end')
    b += rect(124, y, 270 * PK[c], 24, col, 4) + text(124 + 270 * PK[c] + 8, y + 18, pt(PK[c], 2 if c == 0 else 1), col, 15)
figs['fig3'] = fig(480, 34 + 6 * 36 + 2, '出现次数不同的人，读完一遍语料后答对生日的概率', b,
                   '图 3　读完一遍 20 句之后，问每个人的生日，模型说出正确日期的概率。看绿色和橙色：见过一次的还很不牢，没见过的一点没动。')

# 图 4：逐 token
F = PK[20]; pw = PK[6]; rest = (1 - pw) / (D - 1)
wm = pw + 30 * rest; wd = pw / wm
TOK = [('小王的生日是', [('5', wm), ('月', F), ('21', wd), ('日', F), ('。', F)], 'accent'),
       ('小吴的生日是', [('3', 31 / D), ('月', F), ('7', 1 / 31), ('日', F), ('。', F)], 'warn')]
b = ''; Hb = 84
for r, (head, toks, col) in enumerate(TOK):
    base = 122 + r * 156
    b += text(8, base + 21, head, 'fg', 16)
    for j, (t, p) in enumerate(toks):
        cx = 160 + j * 68; dig = t.isdigit()
        b += rect(cx - 20, base - Hb * p, 40, Hb * p, col if dig else 'accent', 3, None if dig else 0.28) + text(cx, base + 21, t, col if t.isdigit() else 'fg', 17, 'middle', weight=600 if t.isdigit() else None)
        b += text(cx, base - Hb * p - 7, pt(p), col if t.isdigit() else 'muted', 14, 'middle')
N['wm'] = pt(wm); N['wd'] = pt(wd); N['wmd'] = f3(wm * wd)
assert (f'{wm:.4f}', f'{wd:.4f}', f'{PK[6]:.3f}', f'{PK[1]:.3f}') == ('0.9611', '0.9964', '0.958', '0.130')  # 正文里直接写了这几个数
figs['fig4'] = fig(480, 310, '两句话里每个 token 的概率：小王的数字很高，小吴的数字很低，月日句号都很高', b,
                   '图 4　柱子是模型给这个 token 的概率。浅蓝色的「月」「日」「。」是练熟了的写法，两行一样高；橙色的数字矮得几乎看不见，可是整句话读起来一样通顺。')

# 图 5：一句句拿掉
b = text(8, 20, '语料里的 20 句，每次拿掉一句：', 'fg', 15)
for i, n in enumerate(ORDER):
    x = 8 + (i % 10) * 47; y = 34 + (i // 10) * 42; one = n in SINGLE
    b += rect(x, y, 41, 32, 'ok' if one else 'accent', 5, None if one else 0.28) + f'<text x="{x+20.5:.1f}" y="{y+21.5:.1f}" font-size="15" text-anchor="middle" style="fill:var(--{"paper" if one else "fg"})">{n}</text>'
b += text(8, 148, '剩下的 19 句里，还有没有这个人？', 'fg', 15)
b += rect(8, 162, 464 * .8 - 3, 30, 'accent', 5, 0.28) + rect(8 + 464 * .8, 162, 464 * .2, 30, 'ok', 5)
b += text(8 + 464 * .4, 182, '还有：16 句', 'fg', 15, 'middle') + f'<text x="{8+464*.9:.1f}" y="182" font-size="15" text-anchor="middle" style="fill:var(--paper)">没了：4 句</text>'
figs['fig5'] = fig(480, 204, '把 20 句话逐句拿掉，检查剩下 19 句里还有没有同一个人', b,
                   '图 5　把每一句轮流当成「新来的一句」。只有绿色的 4 句，会让模型碰到一个没见过的人：4 / 20 = 20%。')

# 图 6：错误率随遍数下降，停在没见过的那部分
EP = list(range(1, 11)); b = ''; xl, xr, yt, yb = 52, 462, 22, 196; ymax = 0.35
X6 = lambda e: xl + 14 + (xr - xl - 28) * (e - 1) / 9
Y6 = lambda v: yb - (yb - yt) * v / ymax
b += rect(xl, Y6(FLOOR), xr - xl, yb - Y6(FLOOR), 'warn', 0, 0.16) + line(xl, yb, xr, yb, 'muted', 1.5)
for v in (0, .1, .2, .3): b += text(xl - 8, Y6(v) + 5, f'{v*100:.0f}%', 'muted', 14, 'end')
errs = [err(e) for e in EP]
b += f'<polyline points="{" ".join(f"{X6(e):.1f},{Y6(v):.1f}" for e, v in zip(EP, errs))}" {S_("warn", 2.5)}/>' + ''.join(dot(X6(e), Y6(v), 4, 'warn') for e, v in zip(EP, errs))
b += text(X6(1) + 10, Y6(errs[0]) + 2, pt(errs[0]), 'warn', 15) + text(X6(10) + 6, Y6(errs[-1]) - 10, pt(errs[-1]), 'warn', 15, 'end')
b += text((xl + xr) / 2, Y6(0.105), f'问到没见过的人，读多少遍都没用（{pt(FLOOR)}）', 'fg', 15, 'middle')
for e in (1, 5, 10): b += text(X6(e), yb + 20, f'{e} 遍', 'muted', 14, 'middle')
figs['fig6'] = fig(480, 224, '语料反复读，答错的比例下降，但停在没见过的人所占的比例上', b,
                   '图 6　橙线是答错的比例。反复读能把见过的人背牢，所以线往下走；浅橙色那一块是从没见过的人，它不动。')

# 图 7：问 20 次
b = ''
for r, (n, c) in enumerate((('小王', 6), ('小赵', 1), ('小吴', 0))):
    y = 62 + r * 84; s, X = year_axis(74, 462, y, labels=(r == 2)); col = {'小王': 'accent', '小赵': 'ok', '小吴': 'warn'}[n]
    b += text(8, y - 4, n, col, 16, weight=600) + text(8, y + 14, f'见过 {c} 次', 'muted', 12) + s
    xs = ASK[n]; cnt = {d: xs.count(d) for d in sorted(set(xs))}
    for d, k in cnt.items():
        b += dot(X(d), y - 8, 4 + 1.6 * math.sqrt(k - 1), col, 0.75)
        if k >= 2: b += text(X(d), y - 22 - math.sqrt(k), f'{zh(d)} × {k}', col, 14, 'middle')
figs['fig7'] = fig(480, 256, '同一个问题各问 20 次，答案在一年里的分布', b,
                   '图 7　每个人的生日各问 20 次，一个点是一次回答（点越大，同一天说得越多）。小王的回答挤在一处，小吴的散得满年都是。')

# 图 8：两份卷子
def paper(x0, title, cells, foot, col):
    s = text(x0, 20, title, col, 16, weight=600)
    for i, k in enumerate(cells):
        x = x0 + (i % 10) * 21; y = 32 + (i // 10) * 17
        s += rect(x, y, 18, 14, {'r': 'accent', 'g': 'accent', 'w': 'warn', 'b': 'line'}[k], 3)
        if k == 'g': s += box(x - 1, y - 1, 20, 16, 'fg', 1.6, 4)
    return s + text(x0, 222, foot, 'fg', 15)
gcell = ['w'] * UNK; [gcell.__setitem__(i, 'g') for i in (2, 7, 11, 14, 18)]
b = paper(12, '老实的', ['r'] * KNOW + ['b'] * UNK, '对 80，空 20，错 0', 'fg') + paper(258, '敢猜的', ['r'] * KNOW + gcell, f'对 {KNOW+GR}，空 0，错 {GW}', 'fg')
figs['fig8'] = fig(480, 232, '两份 100 道题的答卷，老实的留 20 道空白，敢猜的把 20 道都猜了', b,
                   '图 8　一格是一道题：蓝色答对，橙色答错，灰色写「不知道」。描了边的 5 格是蒙对的。按「对了几道」排名，右边赢。')

# 图 9：猜一题的期望得分
b = ''; xl, xr, yt, yb = 52, 380, 18, 238
X9 = lambda p: xl + (xr - xl) * p
Y9 = lambda v: yt + (yb - yt) * (1 - v) / 2
b += line(xl, yt, xl, yb, 'line') + line(xl, Y9(0), xr, Y9(0), 'muted', 2)
for v, t in ((1, '1'), (0, '0'), (-1, '−1')): b += text(xl - 8, Y9(v) + 5, t, 'muted', 14, 'end')
CURV = [(0, '不扣分', 'warn'), (1 / 3, '扣 1/3 分', 'fg'), (1, '扣 1 分', 'fg'), (3, '扣 3 分', 'fg')]
for c, lab, col in CURV:
    p_a = 0 if c <= 1 else (c - 1) / (1 + c)
    b += line(X9(p_a), Y9(exp1(p_a, c)), X9(1), Y9(1), col, 2.6 if c == 0 else 1.8, None if c == 0 else ('6 4' if c < 1 else None if c == 1 else '2 4'))
for c, _, _ in CURV[1:]:
    t = thr(c); b += dot(X9(t), Y9(0), 5.5, 'accent') + text(X9(t) + (14 if c == 3 else 0), Y9(0) + 24, f'{t:.2f}'.rstrip('0'), 'accent', 15, 'middle')
b += text(X9(0) + 6, Y9(0) - 12 - 18, '不扣分', 'warn', 15) + text(X9(0) + 6, Y9(-1 / 3) + 22, '扣 1/3 分', 'fg', 15)
b += text(X9(0) + 6 + 24, Y9(-1) - 2, '扣 1 分', 'fg', 15) + text(X9(0.5) + 20, Y9(-1) - 2, '扣 3 分', 'fg', 15)
b += text(xr + 8, Y9(0) + 5, '不知道：0 分', 'muted', 15) + text(X9(1), yb + 22, '1', 'muted', 14, 'middle') + text(X9(0), yb + 22, '0', 'muted', 14, 'middle') + text(X9(.5), yb + 22, '0.5', 'muted', 14, 'middle') + text(X9(.25), yb + 22, '把握', 'fg', 15, 'middle')
figs['fig9'] = fig(480, 266, '猜一题的平均得分随把握变化的四条直线，每条对应一种扣分', b,
                   '图 9　横轴是把握，纵轴是猜这一题平均得几分。灰色横线是「不知道」的 0 分。不扣分时，橙线从不低于它；一扣分，就要到蓝点右边才值得答。')

# 图 10：两个真实模型
b = ''; x0 = 12; W10 = 456
for r, (n, a, i_, w) in enumerate(REAL):
    y = 32 + r * 82; b += text(x0, y - 9, n, 'fg', 16, weight=600); x = x0
    for v, col, lab in ((a, 'accent', '对'), (i_, 'line', '不知道'), (w, 'warn', '错')):
        ww = W10 * v / 100; b += rect(x, y, ww - 2, 32, col, 3)
        if v > 5: b += f'<text x="{x+ww/2:.1f}" y="{y+21.5:.1f}" font-size="15" text-anchor="middle" style="fill:var(--{"fg" if col == "line" else "paper"})">{lab} {v}%</text>'
        else: b += text(x + ww / 2, y + 50, f'{lab} {v}%', 'muted', 14, 'middle')
        x += ww
figs['fig10'] = fig(480, 170, '两个真实模型在 SimpleQA 上答对、弃答、答错的比例', b,
                    '图 10　两个真实模型在 SimpleQA 上的成绩（数字来自 OpenAI 2025 年 9 月的文章）。蓝色几乎一样长，橙色一条是另一条的近三倍。')

# 图 11：校准图
b = ''; xl, xr, yt, yb = 70, 330, 16, 236
Xc = lambda p: xl + (xr - xl) * p
Yc = lambda p: yb - (yb - yt) * p
b += line(xl, yb, xr, yb, 'muted') + line(xl, yb, xl, yt, 'muted') + line(xl, yb, xr, yt, 'muted', 1.5, '5 4')
for v in (0, .25, .5, .9, 1):
    if v in (0, .25, .5, .9): b += text(Xc(v), yb + 19, f'{v*100:.0f}%', 'muted', 13, 'middle')
    if v in (.25, .5, 1): b += text(xl - 8, Yc(v) + 5, f'{v*100:.0f}%', 'muted', 13, 'end')
b += arrow(Xc(.9), Yc(.9) + 4, Xc(.9), Yc(.25) - 9, 'warn', 2)
b += dot(Xc(1), Yc(1), 9, 'accent') + dot(Xc(.25), Yc(.25), 6.5, 'accent') + dot(Xc(.9), Yc(.25), 6.5, 'warn')
b += text(Xc(1) + 14, Yc(1) + 9, '见过的 80 道', 'accent', 15) + text(Xc(.25) + 12, Yc(.25) + 20, '说 25%，对 25%', 'accent', 15)
b += text(Xc(.9) + 14, Yc(.25) - 14, '说 90%，', 'warn', 15) + text(Xc(.9) + 14, Yc(.25) + 6, '只对 25%', 'warn', 15)
b += text(Xc(.9) + 14, Yc(.6), '差 65 个百分点', 'warn', 15) + text(Xc(.5), yb + 40, '嘴上说的把握', 'fg', 15, 'middle')
b += f'<text x="20" y="{(yt+yb)/2:.1f}" font-size="15" text-anchor="middle" transform="rotate(-90 20 {(yt+yb)/2:.1f})" {C("fg")}>实际对的比例</text>'
figs['fig11'] = fig(480, 284, '校准图：横轴是说出来的把握，纵轴是实际对的比例', b,
                    '图 11　落在虚线上，就是说几成对几成。蓝点是有分寸的那一个；橙点说九成把握，实际只对四分之一，掉到虚线下面。')

# 图 12：对策各管哪一段
b = ''
R12 = [('语料里没有，或者没背牢', '给资料、给查询工具'), ('有信号，却没说出口', '写明：不确定就说不知道'),
       ('训练和考试时，猜了不亏', '示范「不知道」，答错扣分'), ('答案已经写出来了', '多问几次，点开出处核对')]
for i, (l, r) in enumerate(R12):
    y = 10 + i * 56
    b += box(4, y, 206, 38, 'warn', 1.6) + text(107, y + 24.5, l, 'warn', 15, 'middle') + arrow(216, y + 19, 256, y + 19, 'accent') + box(262, y, 214, 38, 'accent', 1.8) + text(369, y + 24.5, r, 'accent', 15, 'middle')
figs['fig12'] = fig(480, 10 + 4 * 56 - 8, '四种对策各自对应哪一段问题', b, '图 12　左边橙色是编造一路上的四段，右边蓝色是各自管用的办法。一种办法只管一段。')

# ———— 输出 ————
toy = {'people': [[n, c, doy(*bd)] for n, c, bd in PEOPLE], 'eta': ETA, 'mdays': MDAYS, 'famous': W_FAMOUS, 'cold': N_COLD, 'wcold': W_COLD,
       'pk': [round(v, 5) for v in PK[:21]], 'exam': {'q': Q, 'know': KNOW, 'opts': 4}, 'real': REAL}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
LAB = ROOT / 'public/labs/hallucination/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8')
    assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([A-Za-z0-9_]+)\}\}', src))
for k, v in figs.items():
    assert '{{' + k + '}}' in src, k
    src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src)
assert not left, left
(ROOT / 'src/content/blog/hallucination.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if k in used and not k.endswith('table')}, ensure_ascii=False, indent=0))
print('ERR', {k: round(v, 4) for k, v in ERR.items()}, 'ASK', {k: [zh(d) for d in v][:20] for k, v in ASK.items()})
