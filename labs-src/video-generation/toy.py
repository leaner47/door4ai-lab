"""视频生成一讲的贯穿算例：5 帧 4 × 4 的小视频，文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/video-generation/toy.py
  → 生成 src/content/blog/video-generation.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 toy.json，并把 core.js、toy.json 填进 lab.src.html，写到 public/labs/video-generation/index.html
只用标准库。模型的公开参数写在 WAN / HY / WAN5B 里，出处见文章末尾。
"""
import json, math, pathlib, random, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 第一部分：小视频 ————
RIGHT = [0, 0, 1, 2, 3]                 # 往右走：每帧白点在第几列（从 0 数）
LEFT = [3 - c for c in RIGHT]           # 往左走：左右镜像
ROW = 1                                 # 白点在第 2 行
def frame(c): return [[1.0 if (r, k) == (ROW, c) else 0.0 for k in range(4)] for r in range(4)]
VR = [frame(c) for c in RIGHT]; VL = [frame(c) for c in LEFT]
NUMS = 5 * 16

# ———— 第二部分：每帧单独画，还是一起画 ————
ER = [0.9, -0.4, 0.7, -0.2, 0.6]        # 「往右」会亮的那一格抽到的噪声
EL = [-0.3, 0.5, 0.3, 0.4, -0.2]        # 「往左」会亮的那一格抽到的噪声
D = [round(a - b, 6) for a, b in zip(ER, EL)]; DS = sum(D)
sig = lambda z: 1 / (1 + math.exp(-z))
def share(xr, xl, t):
    """两段视频各占多少份额：配它要的噪声是 (x − (1−t)·x0)/t，份额 ∝ e^(−Σε²/2)。xr、xl 是若干帧里那两格的亮度。"""
    a = sum(((r - (1 - t)) / t) ** 2 + (l / t) ** 2 for r, l in zip(xr, xl))
    b = sum((r / t) ** 2 + ((l - (1 - t)) / t) ** 2 for r, l in zip(xr, xl))
    return sig((b - a) / 2)
def walk(er, el, steps=4):
    """这几帧一起去噪（欧拉法，和流匹配那一讲相同）；返回每个时刻「往右」的份额和两格的亮度"""
    xr, xl, tr = list(er), list(el), []
    for i in range(steps):
        t, t2 = 1 - i / steps, 1 - (i + 1) / steps
        p = share(xr, xl, t); tr.append((t, p, xr[:], xl[:]))
        g = (t - t2) / t
        xr = [x - g * (x - p) for x in xr]; xl = [x - g * (x - (1 - p)) for x in xl]
    return tr, xr, xl
ONE = [walk([a], [b]) for a, b in zip(ER, EL)]; ALL = walk(ER, EL)
P1 = [w[0][1][1] for w in ONE]          # t = 0.75 时每帧单独看，「往右」的份额
PALL = ALL[0][1][1]
for d, p in zip(D, P1): assert abs(p - sig(d / 3)) < 1e-12
assert abs(PALL - sig(DS / 3)) < 1e-12
PICK = ['R' if w[1][0] > w[2][0] else 'L' for w in ONE]
assert PICK == ['R' if d > 0 else 'L' for d in D] and all(r > l for r, l in zip(ALL[1], ALL[2]))
SINGLE = [RIGHT[i] if PICK[i] == 'R' else LEFT[i] for i in range(5)]
rnd = random.Random(7); cnt = [0, 0]    # 抽很多次，核对「谁的差是正的就去哪边」和 93.75%
for _ in range(20000):
    er = [rnd.gauss(0, 1) for _ in range(5)]; el = [rnd.gauss(0, 1) for _ in range(5)]
    s = [walk([a], [b])[1][0] > .5 for a, b in zip(er, el)] if _ < 2000 else [a > b for a, b in zip(er, el)]
    if _ < 2000: assert s == [a > b for a, b in zip(er, el)] and (walk(er, el)[1][0] > .5) == (sum(er) > sum(el))
    cnt[0] += len(set(s)) > 1
FLICK = 1 - 2 * .5 ** 5
assert abs(cnt[0] / 20000 - FLICK) < .01

# ———— 第三部分：时间也压 ————
def block(v, r0, c0): return [[v[f][r][c] for r in (r0, r0 + 1) for c in (c0, c0 + 1)] for f in range(len(v))]
def enc(v4, r0, c0):
    b = block(v4, r0, c0); first = sum(b[0]) + sum(b[1]); last = sum(b[2]) + sum(b[3])
    return ((first + last) / 16, last / 8 - first / 8, first, last)       # 亮度、变化
POS = [(0, 0), (0, 1), (1, 0), (1, 1)]
Z2 = [enc(VR[1:], 2 * r, 2 * c) for r, c in POS]; Z2L = [enc(VL[1:], 2 * r, 2 * c) for r, c in POS]
Z1 = [(sum(block(VR[:1], 2 * r, 2 * c)[0]) / 4, 0.0) for r, c in POS]
def dec(z, use_d=True):
    out = [[[0.0] * 4 for _ in range(4)] for _ in range(4)]
    for (r, c), (m, d, *_ ) in zip(POS, z):
        for f in range(4):
            for i in (0, 1):
                for j in (0, 1): out[f][2 * r + i][2 * c + j] = m + ((d / 2 if f > 1 else -d / 2) if use_d else 0)
    return out
REC1 = dec(Z2, False); REC2 = dec(Z2)
assert Z2[0][:2] == (0.125, -0.25) and Z2[1][:2] == (0.125, 0.25) and Z1[0][0] == 0.25
assert [z[:2] for z in Z2L] == [(z[0], -z[1]) for z in Z2]

# ———— 第四部分：真实尺寸 ————
def grid(F, W, H, vt=4, px=16): return (1 + (F - 1) // vt, math.ceil(H / px), math.ceil(W / px))
def pairs(g): f, h, w = g; s = h * w; return dict(tok=f * s, full=(f * s) ** 2, frame=f * s * s, cell=s * f * f, split=f * s * s + s * f * f)
WAN = dict(h=5120, ffn=13824, layers=40, steps=50, cfg=2)
def own(m): return 8 * m['h'] ** 2 + 4 * m['h'] ** 2 + 4 * m['h'] * m['ffn']       # 每个 token 自己：q k v o、交叉注意力的 q o、MLP 两个矩阵，每次乘加算 2 次运算
OWN = own(WAN); PAIR = 4 * WAN['h']                                                # 每一对：点积 2h 次，按份额加 v 又是 2h 次
H100 = 989.4e12
def cost(g, m=WAN):
    p = pairs(g); a, b = p['full'] * 4 * m['h'], p['tok'] * own(m); k = m['layers'] * m['steps'] * m['cfg']
    return dict(att=a, own=b, layer=a + b, total=(a + b) * k, sec=(a + b) * k / H100, att_s=a * k / H100, own_s=b * k / H100, frac=a / (a + b))
G480 = grid(81, 832, 480); G720 = grid(81, 1280, 720); GIMG = grid(1, 832, 480); GHY = grid(121, 1280, 720); G5B = grid(121, 1280, 704, 4, 32)
P480, P720, PIMG = pairs(G480), pairs(G720), pairs(GIMG)
C480, C720, CIMG = cost(G480), cost(G720), cost(GIMG)
def gdur(s): return grid(16 * s + 1, 832, 480)
DUR = {s: (pairs(gdur(s)), cost(gdur(s))) for s in (5, 10, 15, 30)}
MEAS720 = 1837.9                                                                   # Wan 2.1 官方仓库的实测表：T2V-14B，720P，1 张 H800/H100
GCOG = grid(81, 1360, 768); PCOG = pairs(GCOG)
assert G480 == (21, 30, 52) and G720 == (21, 45, 80) and GHY == (31, 45, 80) and G5B == (31, 22, 40)
assert P480['tok'] == 32760 and P480['full'] == 1073217600 and P480['split'] == 51793560

# ———— 第五部分：三维位置 ————
TH = 60
Q0 = (1, 0, 1); WANT = (-1, 0, -1)                                                 # 提问的 token 在第 1 组、第 0 行、第 1 列；想找「上一组、同一行、左边一格」
def ang(q, k, want=WANT): return [((a - b) + w) * TH for a, b, w in zip(q, k, want)]
def score(q, k, want=WANT): return sum(math.cos(math.radians(a)) for a in ang(q, k, want))
TOK = [(f, r, c) for f in (0, 1) for r in (0, 1) for c in (0, 1)]
SC = {k: score(Q0, k) for k in TOK}
assert max(SC, key=SC.get) == (0, 0, 0) and abs(SC[(0, 0, 0)] - 3) < 1e-9

# ———— 第六部分：声音和续写 ————
OVI_V, OVI_A = 31, 157; ASCALE = OVI_V / OVI_A
DRIFT0 = 0.1; SEG = 4
def drift(n): return DRIFT0 * (1 + SEG * n)

# ———— 第七部分：价格（火山方舟文档 2026-12-27 的单价，元 / 百万 token） ————
def bill(w, h, sec, fps=24): return w * h * fps * sec / 1024
PRICE = [('480p', 854, 480, 70), ('720p', 1280, 720, 70), ('1080p', 1920, 1080, 77)]

# ———— 数字 ————
def f(v, d=3): return f'{v:.{d}f}'.rstrip('0').rstrip('.').replace('-', '−') if d else f'{v:.0f}'
def fx(v, d): return f'{v:.{d}f}'.replace('-', '−')
def c_(v): return f'{round(v):,}'
def pc(v, d=1): return f'{v * 100:.{d}f}%'
def yi(v, d=1): return f'{v / 1e8:.{d}f} 亿'
def wan_(v, d=0): return f'{v / 1e4:,.{d}f} 万'
sgn = lambda v: ('+' if v > 0 else '−') + f'{abs(v):.1f}'
N = {
    'pixwan': c_(81 * 832 * 480 * 3), 'latwan': c_(21 * 60 * 104 * 16), 'ratwan': f(81 * 832 * 480 * 3 / (21 * 60 * 104 * 16), 1),
    'dsum': f(DS), 'p2': pc(P1[1]), 'pall': pc(PALL), 'z2': fx(D[1] / 3, 1), 'zall': fx(DS / 3, 1),
    'noise': '\n'.join(f'| {i + 1} | ${ER[i]}$ | ${EL[i]}$ | ${sgn(D[i]).replace("−", "-")}$ | {"往右" if D[i] > 0 else "往左"} |' for i in range(5)),
    'tok480': c_(P480['tok']), 'tok720': c_(P720['tok']), 'tokhy': c_(pairs(GHY)['tok']), 'tok5b': c_(pairs(G5B)['tok']), 'tokimg': c_(PIMG['tok']),
    'full480': c_(P480['full']), 'full480y': yi(P480['full']), 'frame480': c_(P480['frame']), 'cell480': c_(P480['cell']), 'split480': c_(P480['split']), 'split480w': wan_(P480['split']),
    'ratio480': f(P480['full'] / P480['split'], 1), 'full720y': yi(P720['full'], 1),
    'tr': f(P720['tok'] / P480['tok'], 2), 'pr': f(P720['full'] / P480['full'], 2),
    'cogratio': f(PCOG['full'] / PCOG['split'], 0), 'cogtok': c_(PCOG['tok']),
    'own': c_(OWN), 'owny': yi(OWN, 2), 'pair': c_(PAIR), 'own_a': c_(8 * 5120 ** 2), 'own_b': c_(4 * 5120 ** 2), 'own_c': c_(4 * 5120 * 13824), 'cross': c_(OWN / PAIR),
    'att480': f(C480['att'] / 1e12, 1), 'ownp480': f(C480['own'] / 1e12, 1), 'lay480': f(C480['layer'] / 1e12, 1), 'tot480': f(C480['total'] / 1e17, 2), 'sec480': f(C480['sec'], 0),
    'sec720': f(C720['sec'], 0), 'util720': pc(C720['sec'] / MEAS720, 0), 'min720': f(MEAS720 / 60, 0), 'secimg': f(CIMG['sec'], 1), 'imgx': f(C480['total'] / CIMG['total'], 0),
    'attimg': pc(CIMG['frac'], 0), 'att480p': pc(C480['frac'], 0), 'att720p': pc(C720['frac'], 0), 'imgown': f(P480['tok'] / PIMG['tok'], 0), 'imgatt': f(P480['full'] / PIMG['full'], 0),
    'sc_self': f(SC[Q0]), 'ascale': f(ASCALE, 3), 'a100': f(100 * ASCALE, 1),
    'd1': f(drift(1)), 'd2': f(drift(2)), 'd5': f(drift(5)),
    'bill720': c_(bill(1280, 720, 5)), 'cny720': fx(bill(1280, 720, 5) * 70 / 1e6, 2), 'omni5': c_(5792 * 5), 'omnisec': f(5792 * 12 / 1e6, 3), 'bill1s': c_(bill(1280, 720, 1)),
    'hyx': f(5.5070 / 2.0084, 2), 'hytokx': f(pairs(grid(241, 1280, 720))['tok'] / pairs(GHY)['tok'], 2), 'hysp': f(5.5070 / 2.9475, 2), 'hy241': c_(pairs(grid(241, 1280, 720))['tok']),
    'cogt': f(9.60 / 4.17, 1),
}
N['durtable'] = '\n'.join(f'| {s}&nbsp;s | {gdur(s)[0]} | {c_(p["tok"])} | {f(p["tok"] / P480["tok"], 1)} | {f(k["total"] / C480["total"], 1)} |' for s, (p, k) in DUR.items())
N['dur15'] = f(DUR[15][1]['total'] / C480['total'], 1); N['dur30'] = f(DUR[30][1]['total'] / C480['total'], 0)
N['pricetable'] = '\n'.join(f'| {n} | {w} × {h} | {bill(w, h, 5):,.0f} | {p} | {bill(w, h, 5) * p / 1e6:.2f} |' for n, w, h, p in PRICE)

# ———— SVG 小工具：颜色只用 CSS 变量（像素的灰度除外，深浅两色下一样） ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{f";stroke-opacity:{op}" if op else ""};fill:none"'
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    s = re.sub(r'_([^_]+)_', r'<tspan font-style="italic">\1</tspan>', s)
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight=\"{weight}\"" if weight else ""} {C(col)}>{s}</text>'
def seg(x1, y1, x2, y2, col, w=2, dash=None, op=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash, op)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, L=9, dash=None):
    a = math.atan2(y2 - y1, x2 - x1); k = .42
    p = [(x2 - L * math.cos(a + s), y2 - L * math.sin(a + s)) for s in (-k, k)]
    return seg(x1, y1, x2 - L * .8 * math.cos(a), y2 - L * .8 * math.sin(a), col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .5):.1f}" height="{h:.1f}" rx="{rx}" style="fill:var(--{col}){f";fill-opacity:{op}" if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=4, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def poly(pts, col, w=2.5, dash=None): return f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" {S_(col, w, dash)}/>'
def dot(x, y, col, r=4): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def gray(v): return round(255 * max(0, min(1, v)) ** .5)               # 开方是为了让很暗的格子也看得见
def img(x, y, s, a):
    """一帧：每个像素一格，黑 0 白 1"""
    o = ''.join(f'<rect x="{x + c * s:.1f}" y="{y + r * s:.1f}" width="{s}" height="{s}" fill="rgb({g},{g},{g})" style="stroke:var(--muted);stroke-width:.8"/>'
                for r, row in enumerate(a) for c, v in enumerate(row) for g in [gray(v)])
    return o + box(x, y, s * len(a[0]), s * len(a), 'muted', 1.4, 1)
def fig(w, h, label, body, cap):
    assert '\n\n' not in body
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
figs = {}

# 图 1：五帧
s = 19; W4 = 4 * s; gap = 14; x0 = 22; b = ''
for i in range(5):
    x = x0 + i * (W4 + gap); b += text(x + W4 / 2, 20, f'第 {i + 1} 帧', 'muted', 15, 'middle') + img(x, 30, s, VR[i])
b += arrow(x0, 126, x0 + 5 * W4 + 4 * gap, 126, 'line', 1.6) + text(240, 148, '时间', 'muted', 15, 'middle')
figs['fig1'] = fig(480, 158, '五帧 4 乘 4 的小视频，白点先停一帧，再一帧一格往右走', b, '图 1　贯穿全讲的小视频：5 帧，每帧 4 × 4 个像素，黑是 0，白是 1。')

# 图 2：训练集里的两段视频
def strip(x, y, s, vids, gap=12): return ''.join(img(x + i * (4 * s + gap), y, s, a) for i, a in enumerate(vids))
b = ''.join(text(108 + i * 72 + 30, 18, f'{i + 1}', 'muted', 15, 'middle') for i in range(5))
b += text(12, 18, '第几帧', 'muted', 15) + text(12, 62, '往右走', 'fg', 16) + strip(108, 26, 15, VR) + text(12, 138, '往左走', 'fg', 16) + strip(108, 102, 15, VL)
figs['fig2'] = fig(480, 172, '训练集里的两段视频：白点往右走，白点往左走', b, '图 2　训练集里只有这两段视频，各占一半。')

# 图 3：单独画与一起画
b = text(12, 20, '两格之差', 'muted', 15)
for i, d in enumerate(D): b += text(108 + i * 72 + 30, 20, sgn(d), 'fg', 16, 'middle')
b += text(12, 66, '每帧单独', 'warn', 16) + strip(108, 32, 15, [frame(c) for c in SINGLE])
for i in range(5): b += text(108 + i * 72 + 30, 110, '往右' if PICK[i] == 'R' else '往左', 'warn', 15, 'middle')
b += text(12, 162, '五帧一起', 'accent', 16) + strip(108, 128, 15, VR)
b += text(108 + 2 * 72 + 30, 208, f'五个差加起来是 {sgn(DS)}，全部往右', 'accent', 15, 'middle')
figs['fig3'] = fig(480, 218, '同一份噪声，每帧单独画会前后不一致，五帧一起画就一致', b, '图 3　同一份噪声。上面每帧只看自己那个差，白点从第 1 列跳到第 4 列，又跳回第 2 列；下面五帧共用差的总和。')

# 图 4：两块各记两个数
s = 20; W4 = 4 * s; gap = 14; x0 = 59; b = ''
for i in range(4):
    x = x0 + i * (W4 + gap); b += text(x + W4 / 2, 18, f'第 {i + 2} 帧', 'muted', 15, 'middle') + img(x, 28, s, VR[i + 1])
    b += box(x + 1, 29, 2 * s - 2, 2 * s - 2, 'accent', 3, 2) + box(x + 2 * s + 1, 29, 2 * s - 2, 2 * s - 2, 'ok', 3, 2, '5 3')
for k, (nm, col, z) in enumerate((('左上', 'accent', Z2[0]), ('右上', 'ok', Z2[1]))):
    y = 142 + k * 30
    b += text(12, y, nm, col, 16, weight=600) + text(56, y, f'前两帧 {z[2]:.0f} 格亮，后两帧 {z[3]:.0f} 格亮', 'fg', 16)
    b += arrow(272, y - 5, 295, y - 5, 'muted', 1.8) + text(302, y, f'亮度 {f(z[0])}，变化 {f(z[1])}', col, 16)
figs['fig4'] = fig(480, 186, '第二组四帧里，左上块和右上块各压成亮度和变化两个数', b, '图 4　第 2 到第 5 帧并成一组。蓝框是左上那块，绿虚线框是右上那块，每块 4 帧 × 4 格 = 16 个数，压成 2 个数。')

# 图 5：还原
b = ''
for i in range(4): b += text(132 + i * 70 + 30, 18, f'第 {i + 2} 帧', 'muted', 14, 'middle')
for k, (nm, col, vids, note) in enumerate((('原来', 'fg', VR[1:], '1'), ('只留亮度', 'warn', REC1, f(Z2[0][0])), ('亮度和变化', 'accent', REC2, '0.25'))):
    y = 28 + k * 74; b += text(12, y + 36, nm, col, 16) + strip(132, y, 15, vids, 10) + text(414, y + 36, note, col, 16)
figs['fig5'] = fig(480, 254, '原来的四帧、只用亮度还原的四帧、用亮度和变化还原的四帧', b, '图 5　右边的数是亮着的格子有多亮。只留亮度，四帧全一样；加上变化，看得出先亮左边、后亮右边。为了看得清，灰色画得比实际亮一些。')

# 图 6：因果
s = 34; gp = 8; b = ''; xs = []; x = 20
for i in range(9):
    if i in (1, 5): x += 20
    xs.append(x); b += box(x, 34, s, s, 'muted', 1.6, 3) + text(x + s / 2, 57, str(i + 1), 'fg', 16, 'middle'); x += s + gp
b += text(20, 20, '帧', 'muted', 15)
groups = [(0, 0), (1, 4), (5, 8)]; cx = [(xs[a] + xs[z_] + s) / 2 for a, z_ in groups]
for (a, z_), c in zip(groups, cx):
    b += seg(xs[a], 76, xs[z_] + s, 76, 'accent', 3)
yz = 160
b += arrow(cx[0], 80, cx[1] - 34, yz - 4, 'accent', 1.8) + arrow(cx[1], 80, cx[1], yz - 4, 'accent', 2.8)
b += seg(cx[2], 80, cx[1] + 40, yz - 8, 'warn', 1.8, '5 4')
mx, my = (cx[2] + cx[1] + 40) / 2, (80 + yz - 8) / 2
b += seg(mx - 7, my - 7, mx + 7, my + 7, 'warn', 3) + seg(mx - 7, my + 7, mx + 7, my - 7, 'warn', 3)
for i, c in enumerate(cx):
    b += rect(c - 28, yz, 56, 30, 'accent', 5, None if i == 1 else .22) + text(c, yz + 21, f'第 {i} 组', 'paper' if i == 1 else 'fg', 15, 'middle')
figs['fig6'] = fig(480, 204, '九帧分成三组，压第 1 组时看得见前面的帧，看不见后面的帧', b, '图 6　9 帧分成 1、4、4 三组，组号从 0 数。压第 1 组时，看得见自己这四帧和前面的帧（蓝箭头），看不见后面的（橙色叉）。')

# 图 7：八个 token 与真实尺寸
b = text(110, 20, '小视频：2 × 2 × 2', 'fg', 16, 'middle')
for g in (0, 1):
    x = 14 + g * 104; b += text(x + 44, 48, f'第 {g} 组', 'accent', 15, 'middle')
    for r in (0, 1):
        for c in (0, 1): b += box(x + c * 44, 58 + r * 44, 44, 44, 'muted', 1.6, 2) + text(x + c * 44 + 22, 85 + r * 44, f'{g},{r},{c}', 'fg', 14, 'middle')
b += text(110, 172, '8 个 token', 'muted', 16, 'middle')
X, Y, ww, hh = 268, 62, 118, 68
b += text(364, 20, 'Wan 2.1，480p，5 s', 'fg', 16, 'middle')
for i in range(20, -1, -1): b += f'<rect x="{X + i * 2.9:.1f}" y="{Y + 20 - i * 1.5:.1f}" width="{ww}" height="{hh}" rx="2" style="fill:var(--paper);stroke:var(--accent);stroke-width:1"/>'
b += text(X + ww / 2, Y + 20 + hh / 2 + 6, '30 × 52', 'fg', 16, 'middle') + text(X + 104, 50 - 6, '21 组', 'accent', 15, 'middle')
b += text(364, 172, f'{N["tok480"]} 个 token', 'muted', 16, 'middle')
figs['fig7'] = fig(480, 184, '小视频的八个 token 和真实尺寸的三万多个 token', b, '图 7　格子里是「第几组，第几行，第几列」，都从 0 数。右边是同一件事放大：21 组，每组 30 行 52 列。')

# 图 8：三维位置的分数
b = ''
for g in (0, 1):
    x = 62 + g * 200; b += text(x + 80, 20, f'第 {g} 组', 'accent', 16, 'middle')
    for r in (0, 1):
        for c in (0, 1):
            k = (g, r, c); v = SC[k]; X_, Y_ = x + c * 80, 30 + r * 62
            b += rect(X_, Y_, 80, 62, 'accent', 0, round(max(0, (v - .4) / 2.6) ** 2 * .75, 3)) + box(X_, Y_, 80, 62, 'muted', 1.2, 0)
            b += text(X_ + 40, Y_ + 38, fx(v, 1), 'fg', 18, 'middle', 600)
b += box(62 + 200 + 80 + 2, 32, 76, 58, 'warn', 3.5, 2)
b += text(62 + 200 + 160 - 4, 176, '橙框：提问的 token（1,0,1）', 'warn', 15, 'end') 
figs['fig8'] = fig(480, 188, '提问的 token 给八个 token 打的分，上一组左边一格的分最高', b, '图 8　（1,0,1）想找「上一组、同一行、左边一格」。蓝色越浓分越高，第 0 组左上角正好是 3 分。')

# 图 9：谁看谁
b = ''; s = 14; tt = [('全部互看', '64 对', 'fg', lambda i, j: True), ('只看同一组', '32 对', 'ok', lambda i, j: i // 4 == j // 4), ('只看同一格', '16 对', 'accent', lambda i, j: i % 4 == j % 4)]
for k, (nm, n, col, fn) in enumerate(tt):
    x = 26 + k * 156
    b += text(x + 4 * s, 20, nm, col, 16, 'middle', 600)
    cnt_ = 0
    for i in range(8):
        for j in range(8):
            on = fn(i, j); cnt_ += on
            b += rect(x + j * s + .8, 32 + i * s + .8, s - 1.6, s - 1.6, col if on else 'line', 1.5, None if on else .45)
    assert f'{cnt_} 对' == n
    b += text(x + 4 * s, 164, n, col, 16, 'middle')
figs['fig9'] = fig(480, 176, '八个 token 互相看的三张表：全部互看 64 对，只看同一组 32 对，只看同一格 16 对', b, '图 9　每一行是一个提问的 token，每一列是一个被看的 token，亮着的格子就是要算的一对。前 4 行是第 0 组，后 4 行是第 1 组。')

# 图 10：直接看见与转一手
def grids(x, y, s=40, g=36):
    o = ''
    for q in (0, 1):
        for r in (0, 1):
            for c in (0, 1): o += box(x + q * (2 * s + g) + c * s, y + r * s, s, s, 'muted', 1.4, 2)
        o += text(x + q * (2 * s + g) + s, y + 2 * s + 20, f'第 {q} 组', 'muted', 15, 'middle')
    return o
def ctr(x, y, q, r, c, s=40, g=36): return x + q * (2 * s + g) + c * s + s / 2, y + r * s + s / 2
b = ''
for k, x in enumerate((18, 266)):
    y = 62; b += grids(x, y); a_, z_ = ctr(x, y, 0, 0, 0), ctr(x, y, 1, 0, 1); m_ = ctr(x, y, 0, 0, 1)
    if k == 0:
        b += f'<path d="M{a_[0]:.1f} {a_[1] - 12:.1f} C{a_[0] + 30:.1f} {y - 26:.1f} {z_[0] - 30:.1f} {y - 26:.1f} {z_[0] - 3:.1f} {z_[1] - 17:.1f}" {S_("fg", 2.4)}/>' + arrow(z_[0] - 8, z_[1] - 22, z_[0] - 1, z_[1] - 12, 'fg', 2.4)
    else:
        b += arrow(a_[0] + 10, a_[1], m_[0] - 8, m_[1], 'ok', 2.8) 
        b += f'<path d="M{m_[0] + 4:.1f} {m_[1] - 10:.1f} C{m_[0] + 22:.1f} {y - 14:.1f} {z_[0] - 26:.1f} {y - 14:.1f} {z_[0] - 4:.1f} {z_[1] - 17:.1f}" {S_("accent", 2.4)}/>' + arrow(z_[0] - 9, z_[1] - 21, z_[0] - 1, z_[1] - 12, 'accent', 2.4)
        b += dot(*m_, 'muted', 5)
    b += dot(*a_, 'warn', 8) + dot(*z_, 'warn', 8)
    b += text(x + 98, 22, '全部互看：一步' if k == 0 else '分开看：要转一手', 'fg', 16, 'middle', 600)
b += text(364, 188, '绿：同一组　蓝：同一格', 'muted', 15, 'middle')
figs['fig10'] = fig(480, 198, '白点跨了一格：全部互看时直接看见，分开看时要经过中间一个 token', b, '图 10　两个橙点是白点在前后两组里待的位置。它跨了一格，既不在同一组，也不在同一格。')

# 图 11：条件怎么进来
b = text(20, 24, '第 0 组：给定的首帧', 'ok', 16) + text(262, 24, '第 1 组：噪声', 'fg', 16)
rn = random.Random(3)
b += img(40, 36, 22, VR[0]) + text(84, 146, '_t_ = 0，不动', 'ok', 15, 'middle')
nz = [[max(0, min(1, .35 + .3 * rn.gauss(0, 1))) for _ in range(4)] for _ in range(4)]
b += img(286, 36, 22, nz)
b += text(330, 146, '_t_ 从 1 走到 0', 'fg', 15, 'middle')
b += arrow(140, 80, 274, 80, 'accent', 2.4) + text(206, 70, '提供线索', 'accent', 15, 'middle')
for i, w_ in enumerate(('一个', '白点', '往右', '走')):
    b += box(96 + i * 74, 196, 64, 30, 'warn', 1.6, 6) + text(128 + i * 74, 217, w_, 'warn', 16, 'middle')
b += arrow(150, 192, 112, 156, 'warn', 1.8) + arrow(300, 192, 326, 156, 'warn', 1.8) + text(240, 178, '交叉注意力', 'warn', 15, 'middle')
figs['fig11'] = fig(480, 238, '首帧作为已经干净的一组，和噪声组互相看；文字通过交叉注意力进来', b, '图 11　首帧占着第 0 组的位置，从头到尾不加噪声；其余的组从噪声走起，每一步都能看见它。文字另走交叉注意力。')

# 图 12：声音和画面共用一条时间轴
b = ''; X0, X1 = 30, 450; T = lambda q: X0 + q / 5 * (X1 - X0)
b += text(X0, 22, '画面：31 组', 'accent', 16) + text(X0, 118, '声音：157 个 token', 'ok', 16)
vt_ = [0] + [(4 * k - 1.5) / 24 for k in range(1, 31)]; at_ = [(k + .5) * 512 / 16000 for k in range(157)]
for k, q in enumerate(vt_): b += rect(T(q) - 4, 32, 8, 26, 'accent', 2, None if k == 20 else .3)
for k, q in enumerate(at_): b += rect(T(q) - 1, 128, 2, 26, 'ok', 0, None if k == 100 else .4)
b += rect(T(at_[100]) - 2, 124, 4, 34, 'ok', 0)
b += text(T(vt_[20]), 78, '第 20 组', 'accent', 15, 'middle') + text(T(at_[100]), 178, f'第 100 个 × {N["ascale"]} = {N["a100"]}', 'ok', 15, 'middle')
b += arrow(T(at_[100]), 120, T(vt_[20]), 84, 'fg', 1.8)
b += seg(X0, 196, X1, 196, 'line', 1.6)
for q in range(6): b += seg(T(q), 196, T(q), 201, 'line', 1.6) + text(T(q), 217, f'{q} s', 'muted', 14, 'middle')
figs['fig12'] = fig(480, 226, '五秒视频的 31 组画面和 157 个声音 token 排在同一条时间轴上', b, '图 12　Ovi 的 5 s 视频。声音的编号乘 0.197 以后，和同一时刻的画面编号对上。')

# 图 13：账单
b = ''; rows = [('一张 480p 的图', CIMG), ('480p，5 s', C480), ('720p，5 s', C720)]; mx_ = C720['sec']; WB = 300
for i, (nm, k) in enumerate(rows):
    y = 18 + i * 58; b += text(12, y + 14, nm, 'fg', 16)
    a1, a2 = WB * k['own_s'] / mx_, WB * k['att_s'] / mx_
    b += rect(12, y + 22, a1, 20, 'ok', 0) + rect(12 + a1, y + 22, a2, 20, 'accent', 0) + text(12 + max(a1 + a2, 3) + 10, y + 38, f'{k["sec"]:.0f} s，互看占 {k["frac"] * 100:.0f}%', 'fg', 16)
b += rect(12, 196, 14, 14, 'ok', 2) + text(32, 208, '每个 token 自己的计算', 'ok', 15) + rect(232, 196, 14, 14, 'accent', 2) + text(252, 208, '两两互看', 'accent', 15)
figs['fig13'] = fig(480, 220, '一张图、480p 五秒视频、720p 五秒视频的计算量，分成两部分', b, '图 13　Wan 2.1 14B 走完 50 步、每步两次，在一张 H100 上按峰值算力要多久（推算）。')

# 图 14：时长
b = ''; X0, X1, Y0, Y1 = 46, 430, 204, 26; X = lambda s_: X0 + s_ / 30 * (X1 - X0); Y = lambda v: Y0 - v / 22 * (Y0 - Y1)
b += seg(X0, Y0, X1 + 14, Y0, 'line', 1.6) + seg(X0, Y0, X0, Y1 - 8, 'line', 1.6)
for v in (1, 5, 10, 15, 20): b += seg(X0 - 4, Y(v), X0, Y(v), 'line', 1.6) + text(X0 - 8, Y(v) + 5, str(v), 'muted', 14, 'end')
for q in (5, 10, 15, 30): b += seg(X(q), Y0, X(q), Y0 + 5, 'line', 1.6) + text(X(q), Y0 + 21, f'{q} s', 'muted', 14, 'middle')
qs = [1 + .5 * i for i in range(59)]
def rel(s_):
    n = pairs(((1 + 4 * s_), 30, 52))['tok']; return n / P480['tok'], (n * n * PAIR + n * OWN) / C480['layer']
b += poly([(X(q), Y(rel(q)[1])) for q in qs], 'accent', 3) + poly([(X(q), Y(rel(q)[0])) for q in qs], 'ok', 3)
for q in (5, 10, 15, 30): b += dot(X(q), Y(DUR[q][1]['total'] / C480['total']), 'accent', 5) + dot(X(q), Y(DUR[q][0]['tok'] / P480['tok']), 'ok', 5)
b += text(X(22), Y(14.4), '计算量', 'accent', 16, 'end') + text(X(30) - 4, Y(7.0), 'token 数', 'ok', 16, 'end') + text(X0 + 8, Y1 - 6, '是 5 s 的几倍', 'muted', 15)
figs['fig14'] = fig(480, 232, '时长从 5 秒到 30 秒，token 数按一次方涨，计算量涨得快得多', b, '图 14　480p，全部互看。绿线是 token 数，几乎是直线；蓝线是计算量，越长越陡。')

# 图 15：续写偏差
b = ''; X0, X1, Y0 = 46, 444, 168; X = lambda k: X0 + k / 20 * (X1 - X0); Y = lambda v: Y0 - v / 2.2 * 130
for n in range(6):
    b += seg(X(4 * n), Y0, X(4 * n), 34, 'line', 1.2, '4 4')
    if n < 5: b += text((X(4 * n) + X(4 * n + 4)) / 2, Y0 + 22, f'第 {n + 1} 段', 'muted', 14, 'middle')
b += seg(X0, Y0, X1, Y0, 'fg', 1.8) + text(X0 + 6, 22, '白点偏了几格', 'muted', 15)
for v in (1, 2): b += seg(X0 - 4, Y(v), X0, Y(v), 'line', 1.6) + text(X0 - 8, Y(v) + 5, str(v), 'muted', 14, 'end')
b += text(X0 - 8, Y0 + 5, '0', 'muted', 14, 'end')
b += poly([(X(k), Y(DRIFT0 * (1 + k))) for k in range(21)], 'warn', 2.6) + ''.join(dot(X(k), Y(DRIFT0 * (1 + k)), 'warn', 3) for k in range(21))
for n in (0, 1, 2, 5):
    v = drift(n); b += dot(X(4 * n), Y(v), 'warn', 5.5) + text(X(4 * n) + (8 if n == 0 else -8), Y(v) - (18 if n == 0 else 10), f(v), 'warn', 16, 'start' if n == 0 else 'end')
figs['fig15'] = fig(480, 200, '接了五段以后，白点偏离正确位置的格数一路变大', b, '图 15　一开始只画偏了 0.1 格。每一段都照着前一段的结尾继续，偏差只增不减。')

# ———— 写文件 ————
toy = dict(right=RIGHT, left=LEFT, row=ROW, er=ER, el=EL, d=D, p1=[round(p, 5) for p in P1], pall=round(PALL, 5), z1=Z1, z2=[z[:2] for z in Z2],
           g480=G480, tok480=P480['tok'], full480=P480['full'], split480=P480['split'], sec480=round(C480['sec'], 3), sec720=round(C720['sec'], 3), th=TH, sc=[[*k, round(v, 4)] for k, v in SC.items()], drift0=DRIFT0)
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), used ^ set(figs)
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
def repl(m):
    if m[1] not in N: raise KeyError(m[1])
    return N[m[1]]
src = re.sub(r'\{\{n:([A-Za-z0-9_]+)\}\}', repl, src)
left = re.findall(r'\{\{[^}]+\}\}', src); assert not left, left
# 公式里的千分位逗号写成 {,}，否则 KaTeX 会在逗号后面留一个空
src = re.sub(r'\$\$[\s\S]*?\$\$|\$[^$\n]+\$', lambda m: re.sub(r'(?<=\d),(?=\d{3})', '{,}', m[0]), src)
(ROOT / 'src/content/blog/video-generation.md').write_text(src, encoding='utf-8')
lab_src = HERE / 'lab.src.html'
if lab_src.exists():
    lab = lab_src.read_text(encoding='utf-8'); assert '/*__CORE__*/' in lab and '/*TOY*/' in lab
    lab = lab.replace('/*__CORE__*/', (HERE / 'core.js').read_text(encoding='utf-8'))
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    out = ROOT / 'public/labs/video-generation/index.html'; out.parent.mkdir(parents=True, exist_ok=True); out.write_text(lab, encoding='utf-8')
if __name__ == '__main__':
    print(json.dumps(N, ensure_ascii=False, indent=0)); print('单独看', [round(p, 4) for p in P1], PICK, SINGLE, '一起', [round(x[1], 4) for x in ALL[0]], 'SC', SC)
    print('单独走完', [(round(w[1][0], 3), round(w[2][0], 3)) for w in ONE], '一起走完', round(ALL[1][0], 3))
