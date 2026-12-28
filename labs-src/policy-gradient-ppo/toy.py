"""策略梯度与 PPO 一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/policy-gradient-ppo/toy.py
  → 生成 src/content/blog/policy-gradient-ppo.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/policy-gradient-ppo/toy.json，并填进实验页 /*TOY*/…/*END*/ 之间
四个答案、四个分数、固定的一组 (51, 41, 51, 54) 都与后训练那一讲（labs-src/post-training/toy.py）相同，改一处要两处一起改。
"""
import itertools, json, math, pathlib, random, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

def softmax(z):
    m = max(z); e = [math.exp(v - m) for v in z]; s = sum(e); return [v / s for v in e]

# ———— 贯穿算例：17 × 3，四个答案 ————
ANS = ['51', '41', '54', '21']
Z0 = [0.4, 0.2, 0.0, -0.6]
R = [1.0, 0.0, 0.0, 0.0]                       # 只有 51 得 1 分
P = softmax(Z0)
AVG = sum(p * r for p, r in zip(P, R))         # 平均奖励
one = lambda k, j: 1.0 if k == j else 0.0
vote = lambda k, b=0.0, c=0.0: [(R[k] + c - b) * (one(k, j) - P[j]) for j in range(4)]   # 抽到 k 投的票
TRUE = [sum(P[k] * vote(k)[j] for k in range(4)) for j in range(4)]

# 第一步：挪一点点
def nudge(j, d):
    z = Z0[:]; z[j] += d; return (softmax(z)[0] - P[0]) / d
P41 = softmax([.41, .2, 0, -.6])[0]            # 51 的分数从 0.40 挪到 0.41
NUDGE = {d: nudge(0, d) for d in (0.1, 0.01, 0.001)}
for j in range(4): assert abs(nudge(j, 1e-6) - TRUE[j]) < 1e-5

# 第五、六步：一票的平均与方差
def stats(b=0.0, c=0.0):
    out = []
    for j in range(4):
        v = [vote(k, b, c)[j] for k in range(4)]; m = sum(p * x for p, x in zip(P, v))
        out.append((m, sum(p * (x - m) ** 2 for p, x in zip(P, v))))
    return out
tot = lambda b, c=0.0: sum(v for _, v in stats(b, c))
V51_0, V51_b = stats(0)[0][1], stats(AVG)[0][1]
SD0, SDb = math.sqrt(V51_0), math.sqrt(V51_b)
S2 = sum(p * p for p in P)
BSTAR = P[0] * (1 - 2 * P[0] + S2) / (1 - S2)  # 四格方差之和最小的 b
assert all(tot(BSTAR) <= tot(BSTAR + d) for d in (-.01, .01))

# 第七步：一组 G 个回答，把 4^4 = 256 种组合全列出来
def group(kind, G=4, c=0.0):
    acc = [[] for _ in range(4)]; W = []
    for g in itertools.product(range(4), repeat=G):
        r = [R[k] + c for k in g]; m = sum(r) / G; sd = math.sqrt(sum((x - m) ** 2 for x in r) / G)
        A = {'raw': r, 'V': [x - AVG - c for x in r], 'mean': [(x - m) * G / (G - 1) for x in r],
             'grpo': [(x - m) / sd if sd > 1e-12 else 0.0 for x in r]}[kind]
        W.append(math.prod(P[k] for k in g))
        for j in range(4): acc[j].append(sum(a * (one(k, j) - P[j]) for a, k in zip(A, g)) / G)
    ms = [sum(w * v for w, v in zip(W, a)) for a in acc]
    return ms, sum(sum(w * (v - m) ** 2 for w, v in zip(W, a)) for a, m in zip(acc, ms))
GV = {(k, c): group(k, 4, c)[1] for k in ('raw', 'V', 'mean') for c in (0.0, 10.0)}
GRPO_SCALE = group('grpo')[0][0] / TRUE[0]
# 除以 σ 之后放大几倍：0 / 1 奖励时平均票 = E[σ] × (1, −p_j/(1−p)…)，真实梯度 = p(1−p) × 同一个方向，所以倍数是 E[σ] / (p(1−p))
def sigma_scale(p, G): return sum(math.comb(G, k) * p ** k * (1 - p) ** (G - k) * math.sqrt(k / G * (1 - k / G)) for k in range(G + 1)) / (p * (1 - p))
assert abs(sigma_scale(P[0], 4) - GRPO_SCALE) < 1e-9
assert all(abs(a / b - GRPO_SCALE) < 1e-9 for a, b in zip(group('grpo')[0], TRUE))      # 四格同一个倍数，方向不变
# 组平均当基准线（乘回 G/(G−1)）比「准确的平均」多出来的方差倍数
def ratio_mean(G): return 1 + (P[0] * (1 - P[0]) * (1 - S2) + sum(t * t for t in TRUE)) / ((G - 1) * tot(AVG))
assert abs(ratio_mean(4) - GV[('mean', 0.0)] / GV[('V', 0.0)]) < 1e-9
binom = lambda G: [math.comb(G, k) * P[0] ** k * (1 - P[0]) ** (G - k) for k in range(G + 1)]

# 第八步到第十步：同一组 (51, 41, 51, 54) 反复走 k 步
GRP = [0, 1, 0, 2]; ADV = [1.0, -1.0, 1.0, -1.0]
C7 = [0.0, 0.0, 0.0, 1.5]                      # 第二道题 7 × 3 的分数（示意），正确答案 21
SHARE = 0.5                                    # 第一道题的分数每变 1，第二道题跟着变 0.5（示意）
def walk(eta, eps, K):
    z = Z0[:]; out = []
    for _ in range(K + 1):
        p = softmax(z); rho = [a / b for a, b in zip(p, P)]
        q = softmax([c + SHARE * (a - b) for c, a, b in zip(C7, z, Z0)])
        out.append({'z': z[:], 'p': p, 'rho': rho, 'est': sum(rho[k] * R[k] for k in GRP) / 4, 'q': q})
        g = [0.0] * 4
        for a, k in zip(ADV, GRP):
            if eps is not None and ((a > 0 and rho[k] > 1 + eps) or (a < 0 and rho[k] < 1 - eps)): continue
            for j in range(4): g[j] += a * rho[k] * (one(k, j) - p[j]) / 4
        z = [v + eta * u for v, u in zip(z, g)]
    return out
W0, W1 = walk(1.0, None, 10), walk(1.0, 0.2, 10)
W3 = walk(0.3, 0.2, 10)
P1, RHO1 = W0[1]['p'], W0[1]['rho']
v2a = RHO1[0] * (1 - P1[0]); v2b = RHO1[1] * P1[0]; v2 = (2 * v2a + 2 * v2b) / 4   # 第 2 步在 51 那一格的四票

# 第十一步：逐段的优势（示意的 V）
VSEG = [0.35, 0.50, 0.80, 0.0]
DSEG = [VSEG[i + 1] - VSEG[i] for i in range(3)]

# ———— 文中用到的数字 ————
f2 = lambda v: f'{v:.2f}'
f3 = lambda v: f'{v:.3f}'
f4 = lambda v: f'{v:.4f}'
pt = lambda v: f'{v*100:.1f}%'
N = {
    'nd1': f4(NUDGE[.1]), 'nd2': f4(NUDGE[.01]), 'nd3': f4(NUDGE[.001]),
    'pn': f'{P41:.5f}', 'p5': f'{P[0]:.5f}',
    'sdr': f3(math.sqrt(P[0] * (1 - P[0]))), 'err100': f3(math.sqrt(P[0] * (1 - P[0]) / 100)),
    'lnp51': f3(-math.log(P[0])),
    'var0': f4(V51_0), 'varb': f4(V51_b), 'sd0': f3(SD0), 'vratio': f'{V51_0/V51_b:.1f}',
    'n0': f'{V51_0/(TRUE[0]*.1)**2:.0f}', 'nb': f'{V51_b/(TRUE[0]*.1)**2:.0f}', 'sd100': f3(SD0 / 10),
    'sd10': f'{math.sqrt(stats(0, 10)[0][1]):.1f}', 'sd10x': f'{math.sqrt(stats(0, 10)[0][1])/TRUE[0]:.0f}',
    'n10': f'{stats(0, 10)[0][1]/(TRUE[0]*.1)**2/1e4:.0f}',
    'bstar': f2(BSTAR), 'tot0': f3(tot(0)), 'totb': f3(tot(AVG)), 'tots': f3(tot(BSTAR)), 'tot1': f3(tot(1)), 'totx': f'{(tot(AVG)/tot(BSTAR)-1)*100:.0f}%',
    'gr0': f4(GV[('raw', 0.0)]), 'gr10': f'{GV[("raw", 10.0)]:.1f}', 'gv0': f4(GV[('V', 0.0)]), 'gv10': f4(GV[('V', 10.0)]), 'gm0': f4(GV[('mean', 0.0)]), 'gm10': f4(GV[('mean', 10.0)]),
    'gx4': f'{ratio_mean(4):.0f}', 'gx16': f'{ratio_mean(16):.1f}', 'gx64': f'{ratio_mean(64):.2f}', 'gscale': f'{GRPO_SCALE:.2f}', 'sc35': f'{sigma_scale(.35, 16):.1f}', 'sc95': f'{sigma_scale(.95, 16):.1f}',
    'g4a': pt(binom(4)[0]), 'g4b': pt(binom(4)[1]), 'g4c': pt(binom(4)[2]), 'g4d': pt(binom(4)[3]), 'g4e': pt(binom(4)[4]),
    'rh0': f4(RHO1[0]), 'rh1': f4(RHO1[1]), 'pn0': f4(P1[0]), 'v2a': f4(v2a), 'v2b': f4(v2b), 'v2': f4(v2), 'z2': f3(W0[2]['z'][0]), 'pstep2': f3(W0[2]['p'][0]),
    'e1': f3(W0[1]['est']), 'e10': f3(W0[10]['est']), 'e3': f3(W0[3]['est']),
    'luck': f3(W0[10]['est'] - W0[10]['p'][0]), 'p10': f3(W0[10]['p'][0]), 'r10': f3(W0[10]['rho'][0]),
    'q0': f3(W0[0]['q'][3]), 'q1': f3(W0[1]['q'][3]), 'q10': f3(W0[10]['q'][3]), 'q0pc': pt(W0[0]['q'][3]), 'q1pc': pt(W0[1]['q'][3]), 'q10pc': pt(W0[10]['q'][3]), 'q51': pt(W0[10]['q'][0]),
    'cp10': f3(W1[10]['p'][0]), 'cr10': f3(W1[10]['rho'][0]), 'cq10': f3(W1[10]['q'][3]),
    's1': f3(W3[1]['rho'][0]), 's2': f3(W3[2]['rho'][0]), 's3': f3(W3[3]['rho'][0]), 's2b': f3(W3[2]['rho'][1]),
    'ent': f2(-sum(p * math.log(p) for p in P)), 'long': f'{1.01**300:.1f}',
}
for j in range(4):
    N[f'p{j}'] = f3(P[j]); N[f'pp{j}'] = f4(P[j]); N[f't{j}'] = f4(abs(TRUE[j])); N[f'q1_{j}'] = f3(P1[j]); N[f'rho{j}'] = f3(RHO1[j])

# ———— SVG 小工具：颜色只用 CSS 变量；真实值蓝、抽样估计橙、答对绿 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    """s 可以是字符串，也可以是 [(片段, 'i' 或 ''), …]，'i' 为斜体变量。"""
    body = esc(s) if isinstance(s, str) else ''.join(f'<tspan font-style="italic">{esc(a)}</tspan>' if k == 'i' else esc(a) for a, k in s)
    w = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{w} {C(col)}>{body}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.5):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang), y2 - L*math.sin(ang)
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=4): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{max(h,1):.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col='line', sw=1.5): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="6" {S_(col, sw)}/>'
def dot(x, y, r, col): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" {C(col)}/>'
def poly(pts, col, w=2.5, dash=None, op=None):
    xy = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts); o = f' opacity="{op}"' if op else ''
    return f'<polyline points="{xy}" {S_(col, w, dash)}{o}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
sg = lambda v, d=4: (f'+{v:.{d}f}' if v > 0 else f'−{-v:.{d}f}')
figs = {}

# 图 1：概率与真实梯度
b = text(52, 24, [('概率 ', ''), ('p', 'i')], 'muted') + text(350, 24, '平均奖励的梯度', 'muted', anchor='middle')
for i, a in enumerate(ANS):
    y = 40 + i * 42; hi = i == 0
    b += text(42, y + 18, a, 'ok' if hi else 'fg', anchor='end', weight=600 if hi else None)
    w = 100 * P[i] / P[0]; b += rect(52, y, w, 24, 'ok' if hi else 'line') + text(52 + w + 6, y + 18, f3(P[i]), 'muted')
    w = 60 * abs(TRUE[i]) / TRUE[0]
    b += rect(350 if TRUE[i] > 0 else 350 - w, y, w, 24, 'accent') + text(350 + (w + 6 if TRUE[i] > 0 else -w - 6), y + 18, sg(TRUE[i]), 'accent', anchor='start' if TRUE[i] > 0 else 'end')
b += line(350, 34, 350, 40 + 4 * 42 - 10, 'muted', 1.2)
figs['fig1'] = fig(480, 40 + 4 * 42, '四个答案的概率，以及平均奖励对四个分数的梯度', b,
                   '图 1　左边是四个答案现在的概率，右边是平均奖励对四个分数的梯度。往右（正）表示这个分数该升，往左（负）表示该降。')

# 图 2：SFT 的链条能一路求导，抽样那一步断开
b = text(10, 22, 'SFT：示范就是 51', 'muted')
bw, g = 92, 30.7
def chain(y, items, colr):
    s = ''
    for i, (t, c) in enumerate(items):
        x = 10 + i * (bw + g); s += box(x, y, bw, 38, c, 2.2 if c != 'line' else 1.5) + text(x + bw / 2, y + 25, t, 'fg' if c == 'line' else c, 16, 'middle')
        if i < len(items) - 1: s += arrow(x + bw + 3, y + 19, x + bw + g - 3, y + 19, colr[i], 2)
    return s
b += chain(36, [([('分数 ', ''), ('z', 'i')], 'line'), ([('概率 ', ''), ('p', 'i')], 'line'), ([('−ln ', ''), ('p', 'i'), ('(51)', '')], 'accent')], ['accent', 'accent'])
b += text(10, 100, '每个箭头都是算式，挪一点点分数，损失就跟着变一点点', 'accent', 15)
b += text(10, 146, '强化学习：自己写，写完打分', 'muted')
b += chain(160, [([('分数 ', ''), ('z', 'i')], 'line'), ([('概率 ', ''), ('p', 'i')], 'line'), ('抽到 51', 'warn'), ('得 1 分', 'warn')], ['accent', 'warn', 'warn'])
xc = 10 + 2 * bw + 1.5 * g
b += line(xc - 7, 164, xc + 3, 194, 'warn', 3)
b += text(10, 224, '抽签这一步断开：分数挪一点点，抽到的还是 51，还是 1 分', 'warn', 15)
figs['fig2'] = fig(480, 236, 'SFT 的损失能一路求导回到分数，抽样得到的奖励不能', b,
                   '图 2　上面一行，损失是分数算出来的，能一路求导回去。下面一行，中间隔着一次抽签：抽到哪个就是哪个，奖励和分数之间没有算式相连。')

# 图 3：四种票按概率平均
X = [200, 276, 352, 428]; k_ = 62 / 0.65
b = ''.join(text(x, 20, f'{a} 那格', 'muted', 15, 'middle') for x, a in zip(X, ANS))
y0 = 112
b += text(10, y0 - 4, '抽到 51', 'ok', weight=600) + text(10, y0 + 17, f'机会 {pt(P[0])}', 'muted', 15)
b += line(165, y0, 465, y0, 'muted', 1)
for x, v in zip(X, vote(0)):
    h = abs(v) * k_; b += rect(x - 15, y0 - h if v > 0 else y0, 30, h, 'warn', 3)
    b += text(x, (y0 - h - 6) if v > 0 else y0 + h + 17, sg(v, 3), 'warn', 15, 'middle')
y1 = 184
for i in (1, 2, 3):
    y = y1 + (i - 1) * 28
    b += text(10, y, f'抽到 {ANS[i]}', 'fg') + text(72, y, f'机会 {pt(P[i])}', 'muted', 15)
    for x in X: b += text(x, y, '0', 'muted', 15, 'middle')
y2 = 306
b += text(10, y2 - 4, '按机会平均', 'accent', weight=600) + line(165, y2, 465, y2, 'muted', 1)
for x, v in zip(X, TRUE):
    h = abs(v) * k_; b += rect(x - 15, y2 - h if v > 0 else y2, 30, h, 'accent', 3)
    b += text(x, (y2 - h - 6) if v > 0 else y2 + h + 17, sg(v), 'accent', 15, 'middle')
figs['fig3'] = fig(480, y2 + 34, '抽到每个答案投的票，以及按概率平均之后的结果', b,
                   '图 3　橙色是抽到 51 时投的一票；抽到另外三个得 0 分，票全是 0。把四种票按抽到的机会平均，得到蓝色的四根，和图 1 右边完全一样。')

# 图 4：抽 N 次的平均，8 条真实模拟
rnd = random.Random(5); NM = 300; X0, X1, Y0, Y1 = 48, 466, 232, 34
px = lambda n: X0 + (X1 - X0) * n / NM; py = lambda v: Y0 - (Y0 - Y1) * v / 0.65
b = line(X0, Y0, X1, Y0) + line(X0, Y0, X0, Y1 - 8)
for v in (0, .2, .4, .6): b += text(X0 - 6, py(v) + 5, f'{v:.1f}', 'muted', 14, 'end')
for n in (0, 100, 200, 300): b += text(px(n), Y0 + 20, str(n), 'muted', 14, 'middle' if n < 300 else 'end')
for r_ in range(8):
    s = 0; pts = []
    for n in range(1, NM + 1):
        s += (1 - P[0]) if rnd.random() < P[0] else 0.0
        if n <= 40 or n % 4 == 0: pts.append((px(n), py(s / n)))
    b += poly(pts, 'warn', 1.5, op='.75')
b += line(X0, py(TRUE[0]), X1, py(TRUE[0]), 'accent', 2.5)
b += text(X1, py(.40), f'真实梯度 {f4(TRUE[0])}', 'accent', 16, 'end') + text(X0 + 8, 24, '抽到第 N 个回答为止的平均（51 那格）', 'muted', 15)
b += line(X1 - 70, py(.385), X1 - 70, py(TRUE[0]) - 5, 'accent', 1.2)
b += text(X1, Y0 + 40, '抽了几个回答', 'muted', 15, 'end')
figs['fig4'] = fig(480, Y0 + 48, '八次独立的抽样，51 那一格的平均随抽样次数靠近真实梯度', b,
                   f'图 4　八条橙线是八次真实的随机抽样。抽几十个时还上下乱晃，抽到 300 个才大致收拢到蓝线附近，几条线之间仍差着一截。')

# 图 5：一票的两种取值，减基准线前后
sx = lambda v: 60 + 380 * v / 0.65
b = ''
for y, bb, name in ((74, 0.0, '不减'), (196, AVG, f'减去 {f2(AVG)}')):
    b += text(10, y - 48, name, 'fg', weight=600) + line(40, y, 466, y, 'muted', 1.2)
    lo, hi = vote(1, bb)[0], vote(0, bb)[0]
    sd = SD0 if bb == 0 else SDb
    b += line(sx(TRUE[0]), y - 34, sx(TRUE[0]), y + 26, 'accent', 2.5)
    b += dot(sx(lo), y, 20 * math.sqrt(1 - P[0]), 'line') + dot(sx(hi), y, 20 * math.sqrt(P[0]), 'ok')
    b += text(sx(lo), y + 38, f'{lo:.4f}' if bb else '0', 'fg', 16, 'middle') + text(sx(hi), y + 38, f'{hi:.4f}' if bb else f'{hi:.2f}', 'ok', 16, 'middle')
    if bb == 0: b += text(sx(lo), y - 22, '抽到错的 65%', 'muted', 15, 'middle') + text(474, y - 22, '抽到 51，35%', 'ok', 15, 'end')
b += text(sx(TRUE[0]), 74 + 44, f'平均 {f4(TRUE[0])}', 'accent', 16, 'middle') + text(sx(TRUE[0]), 196 + 44 + 16, f'平均 {f4(TRUE[0])}', 'accent', 16, 'middle')
figs['fig5'] = fig(480, 268, '51 那一格的一票只有两种取值，减去基准线之后两种取值都靠近平均', b,
                   '图 5　51 那一格的一票只有两种取值，圆的面积是抽到的机会。减去基准线之后，两个圆都往蓝线靠，蓝线自己一动不动。')

# 图 6：方差随基准线变化
X0, X1, Y0, Y1 = 52, 462, 226, 40; mx = 0.46
px = lambda v: X0 + (X1 - X0) * v; py = lambda v: Y0 - (Y0 - Y1) * v / mx
b = line(X0, Y0, X1, Y0) + line(X0, Y0, X0, Y1 - 8)
for v in (0, .2, .4): b += text(X0 - 6, py(v) + 5, f'{v:.1f}', 'muted', 14, 'end')
for v in (0, .5, 1): b += text(px(v), Y0 + 20, f'{v:g}', 'muted', 14, 'middle')
b += poly([(px(i / 100), py(tot(i / 100))) for i in range(101)], 'fg', 2.6)
b += poly([(px(i / 100), py(stats(i / 100)[0][1])) for i in range(101)], 'ok', 2, '6 4')
b += dot(px(AVG), py(tot(AVG)), 6, 'warn') + dot(px(BSTAR), py(tot(BSTAR)), 4.5, 'fg') + dot(px(0), py(tot(0)), 5, 'fg')
b += line(px(AVG), py(tot(AVG)) - 8, px(AVG) + 6, py(.255), 'warn', 1.2)
b += text(px(AVG) - 72, py(.27), f'平均奖励 0.35：{f3(tot(AVG))}', 'warn', 15)
b += text(px(0) + 10, py(tot(0)) - 12, f'{f3(tot(0))}', 'fg', 15)
b += text(px(.80), py(.36), '四格合计', 'fg', 15, 'end') + text(px(.99), py(.055), '只看 51 那格', 'ok', 15, 'end')
b += text(X0 + 8, 24, '一票的方差', 'muted', 15) + text(X1, Y0 + 40, [('基准线 ', ''), ('b', 'i')], 'muted', 15, 'end')
figs['fig6'] = fig(480, Y0 + 48, '一票的方差随基准线的取值变化', b,
                   f'图 6　粗实线是四格方差之和，最低点在 {f2(BSTAR)}；橙点是用平均奖励 0.35 当基准线，只比最低点高一点点。绿色虚线只看 51 那格，最低点在 0.65。')

# 图 7：同组平均自己也在晃
b = ''; X0, X1 = 96, 462
px = lambda v: X0 + (X1 - X0) * v
for i, G in enumerate((4, 16, 64)):
    yb = 84 + i * 84; pm = binom(G); m = max(pm)
    b += text(10, yb - 22, f'一组 {G} 个', 'fg', 15) + line(X0 - 14, yb, X1 + 14, yb, 'muted', 1.2)
    w = min(26, (X1 - X0) / G * .8)
    for k, q in enumerate(pm):
        if q > .002: b += rect(px(k / G) - w / 2, yb - 56 * q / m, w, 56 * q / m, 'warn', 2)
yb = 84 + 2 * 84
b += line(px(AVG), 22, px(AVG), yb + 6, 'accent', 2.2)
b += text(px(AVG) + 8, 18, '真实的平均 0.35', 'accent', 15)
for v in (0, .25, .5, .75, 1): b += text(px(v), yb + 22, f'{v:g}', 'muted', 14, 'middle')
b += text(X1 + 14, yb + 42, '同组回答的平均奖励', 'muted', 15, 'end')
figs['fig7'] = fig(480, yb + 50, '一组 4 个、16 个、64 个回答时，同组平均奖励的分布', b,
                   '图 7　横轴是「同组平均」会算成多少，橙柱越高，算成这个数的机会越大（每一行各按自己最高的一根画）。一组只有 4 个时，它散在 0 到 1 之间；64 个时才紧紧围着蓝线。')

# 图 8：旧概率 × 比值 = 新概率
b = text(52, 24, '旧概率', 'muted') + text(222, 24, '比值', 'muted') + text(318, 24, '新概率', 'muted')
for i, a in enumerate(ANS):
    y = 40 + i * 42; hi = i == 0; col = 'ok' if hi else 'line'
    b += text(42, y + 18, a, 'ok' if hi else 'fg', anchor='end', weight=600 if hi else None)
    w = 150 * P[i] * 1.3; b += rect(52, y, w, 24, col) + text(52 + w + 6, y + 18, f3(P[i]), 'muted')
    b += text(222, y + 18, f'× {f3(RHO1[i])}', 'warn') + arrow(288, y + 12, 312, y + 12, 'warn', 1.8)
    w = 150 * P1[i] * 1.3; b += rect(318, y, w, 24, col) + text(318 + w + 6, y + 18, f3(P1[i]), 'muted')
figs['fig8'] = fig(480, 40 + 4 * 42, '走一步前后的概率和它们的比值', b,
                   '图 8　后训练那一讲走过的那一步：左边是抽样时的旧概率，右边是走完之后的新概率，中间橙色的是新概率除以旧概率，也就是比值。')

# 图 9：同一组走 10 步，不裁剪
X0, X1, Y0, Y1 = 44, 380, 252, 36; mx = 1.42
px = lambda k: X0 + (X1 - X0) * k / 10; py = lambda v: Y0 - (Y0 - Y1) * v / mx
b = line(X0, Y0, X1, Y0) + line(X0, Y0, X0, Y1 - 8)
for v in (0, .5, 1): b += text(X0 - 6, py(v) + 5, f'{v:g}', 'muted', 14, 'end')
for k in (0, 5, 10): b += text(px(k), Y0 + 20, str(k), 'muted', 14, 'middle')
b += line(X0, py(1), X1, py(1), 'muted', 1.2, '4 4')
for key, col, dash in ((lambda w: w['est'], 'warn', None), (lambda w: w['p'][0], 'accent', None), (lambda w: w['q'][3], 'accent', '6 4')):
    b += poly([(px(k), py(key(w))) for k, w in enumerate(W0)], col, 2.6, dash) + ''.join(dot(px(k), py(key(w)), 3, col) for k, w in enumerate(W0))
b += text(X1 + 8, py(W0[10]['est']) + 5, f'估计 {f2(W0[10]["est"])}', 'warn', 15)
b += text(X1 + 8, py(W0[10]['p'][0]) + 14, f'17 × 3：{f2(W0[10]["p"][0])}', 'accent', 15)
b += text(X1 + 8, py(W0[10]['q'][3]) + 5, f'7 × 3：{f2(W0[10]["q"][3])}', 'accent', 15)
b += text(X0 + 8, 22, '平均奖励', 'muted', 15) + text(px(0) + 8, py(1) - 8, '满分 1', 'muted', 14)
b += text(X1, Y0 + 40, '同一组回答用了几步', 'muted', 15, 'end')
figs['fig9'] = fig(480, Y0 + 48, '同一组回答反复用十步：估计出的平均奖励、两道题真实的平均奖励', b,
                   '图 9　同一组 4 个回答反复用 10 步。蓝实线是「17 × 3」真实的平均奖励；橙线是拿旧回答估出来的，第 3 步就超过了满分；蓝虚线是没出现在这组里的「7 × 3」，一路往下掉。')

# 图 10：裁剪的两种折线
def panel(x0, A):
    X0, X1, Yt, Yb = x0 + 24, x0 + 224, 48, 238
    px = lambda r: X0 + (X1 - X0) * r / 2
    lo, hi = (0, 2) if A > 0 else (-2, 0)
    py = lambda v: Yb - (Yb - Yt) * (v - lo) / 2
    f = lambda r: min(r * A, max(.8, min(1.2, r)) * A)
    s = line(X0, py(0), X1, py(0), 'line') + line(X0, Yt - 6, X0, Yb, 'line')
    s += text(x0 + 124, 20, [('优势为正（' if A > 0 else '优势为负（', ''), ('A', 'i'), (' = +1）' if A > 0 else ' = −1）', '')], 'ok' if A > 0 else 'warn', 16, 'middle')
    for r in (.8, 1.2): s += line(px(r), Yt, px(r), Yb, 'muted', 1, '3 4')
    s += line(px(0), py(0), px(2), py(2 * A), 'muted', 1.8, '6 4')
    s += poly([(px(r), py(f(r))) for r in (0, .8, 1.2, 2)], 'fg', 3)
    r_ = RHO1[0] if A > 0 else RHO1[1]
    s += dot(px(1), py(f(1)), 4.5, 'fg') + dot(px(r_), py(f(r_)), 6.5, 'ok' if A > 0 else 'warn')
    s += (text(px(1.26), py(f(r_)) + 26, '51：1.483', 'ok', 15) if A > 0 else text(px(.74), py(f(r_)) + 26, '41：0.700', 'warn', 15, 'end'))
    for v in ((1.2, 0) if A > 0 else (0, -.8)): s += text(X0 - 5, py(v) + 5, f'{v:g}'.replace('-', '−'), 'muted', 13, 'end')
    ylab = Yb + 20
    for r in (.8, 1, 1.2): s += text(px(r) + (-4 if r == .8 else 4 if r == 1.2 else 0), ylab, f'{r:g}', 'muted', 14, 'middle')
    return s
b = panel(0, 1) + panel(240, -1) + text(464, 278, [('比值 ', ''), ('ρ', 'i')], 'muted', 15, 'end') + text(24, 278, '虚线：不裁剪', 'muted', 15)
figs['fig10'] = fig(480, 286, '裁剪之后的目标随比值变化的两条折线', b,
                    '图 10　粗线是裁剪之后的目标，虚线是不裁剪的，小点是起点（比值为 1）。左：好回答的比值超过 1.2，粗线变平。右：差回答的比值低于 0.8，粗线变平。平的地方斜率是 0，不再推。')

# 图 11：每一段各自的优势
SEG = ['10 × 3 = 30', '7 × 3 = 21', '和是 41']
XS = [80, 215, 350]; bw = 118
b = text(10, 24, '回答', 'muted', 15)
for x, t, c in zip(XS, SEG, ('fg', 'fg', 'warn')): b += box(x, 6, bw, 28, 'line' if c == 'fg' else 'warn') + text(x + bw / 2, 26, t, c, 15, 'middle')
b += text(10, 66, [('V', 'i')], 'muted', 15)
VX = [74, 206, 341, 474]
for i, v in enumerate(VSEG):
    b += text([80, 206, 341, 468][i], 66, f2(v) if i < 3 else '得 0 分', 'accent' if i < 3 else 'warn', 15, ['start', 'middle', 'middle', 'end'][i])
def bars(y, vals, name, d):
    s = text(10, y + 5, name, 'fg', 15, weight=600) + line(70, y, 472, y, 'muted', 1)
    for x, v in zip(XS, vals):
        h = 50 * abs(v); s += rect(x + bw / 2 - 20, y - h if v > 0 else y, 40, h, 'ok' if v > 0 else 'warn', 3)
        s += text(x + bw / 2 + 26, y + (-6 if v > 0 else 18), sg(v, d), 'ok' if v > 0 else 'warn', 15)
    return s
b += bars(110, DSEG, 'PPO', 2) + bars(190, [-1.0] * 3, 'GRPO', 0)
figs['fig11'] = fig(480, 250, '同一个错回答的三段，PPO 每段各算优势，GRPO 三段共用一个', b,
                    '图 11　一个错回答的三段。<i>V</i> 是写到这里为止预计能得几分（示意数字）。PPO 用前后两次预计之差当这一段的优势，只有最后写错的一段是负的；GRPO 整个回答共用一个优势 −1。')

# ———— 输出 ————
toy = {'ans': ANS, 'z0': Z0, 'r': R, 'group': GRP, 'adv': ADV, 'c7': C7, 'share': SHARE}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/policy-gradient-ppo/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m_: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([a-zA-Z0-9_]+)\}\}', src)); print('没用到的数字：', sorted(set(N) - used))
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/policy-gradient-ppo.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False))
