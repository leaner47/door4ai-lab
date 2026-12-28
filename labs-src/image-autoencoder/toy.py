"""自编码器一讲的贯穿算例：文章里的数字、分镜图，以及实验页里的共用常量与计算核心。
运行（只有改了 core.js 才需要先跑 train.mjs）：
  node labs-src/image-autoencoder/train.mjs     → train.json（页内同一份 core.js 训练出来的结果）
  python3 labs-src/image-autoencoder/toy.py     → src/content/blog/image-autoencoder.md（填 article.src.md 里的 {{figN}} 与 {{n:名字}}）
                                                → toy.json，并写进 public/labs/image-autoencoder/index.html 的 /*TOY*/…/*END*/ 与 /*CORE*/…/*ENDCORE*/
"""
import json, math, pathlib, random, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TR = json.loads((HERE / 'train.json').read_text())

# ———— 贯穿算例：四张两像素的训练图（左像素, 右像素），−1 黑，1 白 ————
NAMES = ['甲', '乙', '丙', '丁']
IM = [(0.75, -0.66), (0.65, -0.72), (-0.62, 0.70), (-0.78, 0.68)]
S2 = math.sqrt(2)
U = (1 / S2, -1 / S2)                                   # 斜线方向，长度 1
dot = lambda a, b: a[0] * b[0] + a[1] * b[1]
sq = lambda a: dot(a, a)
sub = lambda a, b: (a[0] - b[0], a[1] - b[1])
enc = lambda x, u=U: dot(x, u)
dec = lambda z, u=U: (z * u[0], z * u[1])
err = lambda x, u=U: sq(sub(x, dec(enc(x, u), u)))
Z = [enc(x) for x in IM]; XH = [dec(z) for z in Z]; ER = [err(x) for x in IM]
mean = lambda v: sum(v) / len(v)
FULL, HALF = (0.7, 0.7), (0.9, -0.2)                    # 两张「不在斜线上」的图

# ———— 压缩方向由角度 θ 决定：u = (cos θ, sin θ)；平均还原误差 L(θ) 与它的斜率 ————
uu = lambda t: (math.cos(t), math.sin(t))
L = lambda t: mean([err(x, uu(t)) for x in IM])
def dL(t):
    u, p = uu(t), (-math.sin(t), math.cos(t))
    return -2 * mean([dot(x, u) * dot(x, p) for x in IM])
ETA = 0.5
TH = [0.0]
for _ in range(6): TH.append(TH[-1] - ETA * dL(TH[-1]))
sxx, syy, sxy = sum(x[0]**2 for x in IM), sum(x[1]**2 for x in IM), sum(x[0]*x[1] for x in IM)
TBEST = 0.5 * math.atan2(2 * sxy, sxx - syy)           # 四张图最合适的方向（误差最小的角度，有公式可以直接算）
assert all(L(TBEST) <= L(k / 100) + 1e-12 for k in range(-157, 158))
deg = math.degrees

# ———— VAE 的那一项：q = N(μ, σ²) 对 N(0, 1) ————
KL = lambda m, s: 0.5 * (m * m + s * s - 1 - math.log(s * s))
def vae(z, b): return z * 2 / (2 + b), math.sqrt(b / (2 + b))      # 解码器固定为沿 u 放回去时的最优 μ、σ
BETAS = [0.1, 1, 10]
VAE = {b: [vae(z, b) for z in Z] for b in BETAS}

# ———— 平方误差为什么发糊：窄腰里什么都没剩时，只能对四张图猜同一张 ————
C2 = [mean(Z[:2]), mean(Z[2:])]                          # 两个码字：两组 z 的平均
GRAY = (mean([x[0] for x in IM]), mean([x[1] for x in IM]))
SHARP = dec(C2[0])
pixerr = lambda g: mean([sq(sub(x, g)) for x in IM])
edge = lambda x: abs(x[0] - x[1])                        # 示意的「特征」：左右差多少
feaerr = lambda g: mean([(edge(x) - edge(g)) ** 2 for x in IM])

# ———— 码本：一个数的版本 ————
near = lambda z, C: min(range(len(C)), key=lambda k: abs(z - C[k]))
CB0 = [0.4, -0.2]; ETAC = 0.25
def cb_step(C):
    G = [[z for z in Z if near(z, C) == k] for k in range(len(C))]
    return [c - ETAC * 2 * (c - mean(g)) if g else c for c, g in zip(C, G)]
CBS = [CB0]
for _ in range(6): CBS.append(cb_step(CBS[-1]))
EQ = [sq(sub(x, dec(C2[near(z, C2)]))) for x, z in zip(IM, Z)]

# ———— 码本：两个数的版本，4 个码字；图 A、B、C 就是看图那一讲的三张 ————
CODES = [(0.7, -0.7), (-0.7, 0.7), (0.7, 0.7), (-0.7, -0.7)]
CNAME = ['左亮右暗', '左暗右亮', '全亮', '全暗']
PA = [[1,1,0,0],[1,1,0,0],[1,0,0,0],[1,0,0,0]]
PB = [r[::-1] for r in PA]; PC = [[1]*4 for _ in range(4)]
def ids(P):
    out = []
    for r in P:
        for c in range(0, 4, 2):
            b = tuple(0.7 if v else -0.7 for v in r[c:c+2]); out.append(min(range(4), key=lambda k: sq(sub(b, CODES[k]))))
    return out
SA, SB, SC = ids(PA), ids(PB), ids(PC)
CNT = [[0]*4 for _ in range(4)]
for s in (SA, SB, SC):
    for a, b in zip(s, s[1:]): CNT[a][b] += 1
WRITE = [2, 3, 2, 3, 1, 3, 0, 3]                         # 正文里照着表抽出来的一张新图
assert all(CNT[a][b] > 0 for a, b in zip(WRITE, WRITE[1:])) and WRITE not in (SA, SB, SC)

# ———— 真实规模 ————
RAW256, RAW512 = 256*256*3*8, 512*512*3*8
SDN = 64*64*4

# ———— 数字格式 ————
def f(v, d=3, strip=True):
    s = f'{v:.{d}f}'
    if strip and '.' in s: s = s.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s
def g(v, d=3): return f(v, d, False)
mi = lambda s: s.replace('-', '−')
vec = lambda v, d=3: f'({f(v[0], d)},\\ {f(v[1], d)})'
vt = lambda v, d=3: mi(f'({f(v[0], d)}, {f(v[1], d)})')
big = lambda n: f'{n:,}' if n >= 10000 else str(n)       # 四位数不加逗号
tex = lambda n: big(n).replace(',', '{,}')
pct = lambda v, d=1: f'{v*100:.{d}f}%'

N = {}
for i, k in enumerate('abcd'):
    N[f'z{k}'] = g(Z[i]); N[f'zd{k}'] = f(IM[i][0] - IM[i][1], 2); N[f'xh{k}'] = vec(XH[i]); N[f'er{k}'] = f(ER[i], 5); N[f'eq{k}'] = g(EQ[i], 5)
N.update({
  'ermean': g(mean(ER), 4), 'zfull': f(enc(FULL)), 'erfull': f(err(FULL), 3), 'zhalf': g(enc(HALF)), 'xhhalf': vec(dec(enc(HALF)), 2), 'erhalf': f(err(HALF), 3),
  'n2': f(sq(IM[0]), 4), 'z2': g(Z[0]**2, 5), 'n2mz2': g(sq(IM[0]) - Z[0]**2, 5),
  'L0': g(L(0), 4), 'Lm1': g(L(math.radians(-1)), 4), 'Lp1': g(L(math.radians(1)), 4), 'dLm1': g(L(0) - L(math.radians(-1)), 4),
  'mxy': g(sxy / 4, 4), 'dL0': g(dL(0), 4), 'dL0half': g(ETA * dL(0), 3), 'perdeg': g(dL(0) * math.pi / 180, 4),
  'Lworst': g(max(L(k / 100) for k in range(-157, 158)), 3), 'tbest': g(deg(TBEST), 1), 'Lbest': g(L(TBEST), 4), 'L45': g(L(-math.pi/4), 4),
  'c0': g(C2[0]), 'c1': g(C2[1]), 'dsame': g(Z[0] - C2[0]), 'dother': g(Z[0] - C2[1]), 'xc0': vec(dec(C2[0])), 'xc1': vec(dec(C2[1])),
  'eqmean': g(mean(EQ), 4), 'eqgain': g(mean(EQ) - mean(ER), 4),
  'gray': g(pixerr(GRAY), 3), 'sharp': g(pixerr(SHARP), 3), 'fgray': g(feaerr(GRAY), 3), 'fsharp': g(feaerr(SHARP), 3), 'sumgray': g(pixerr(GRAY) + feaerr(GRAY), 3), 'sumsharp': g(pixerr(SHARP) + feaerr(SHARP), 3),
  'gm0': g(mean(Z[:2])), 'c0s1': g(CBS[1][0]), 'c1s1': g(CBS[1][1]), 'c0s6': g(CBS[6][0]), 'c1s6': g(CBS[6][1]), 'gap0': g(C2[0] - CB0[0]), 'gap1': g(C2[0] - CBS[1][0]),
  'cg0': g(2 * (CB0[0] - C2[0])), 'vq': g((Z[0] - C2[0])**2, 5), 'vqc': g(0.25 * (Z[0] - C2[0])**2, 5), 'vqsum': g(EQ[0] + 1.25 * (Z[0] - C2[0])**2, 5), 'stg': g(2 * (C2[0] - Z[0]), 4),
  'seqA': '\\ '.join(map(str, SA)), 'seqB': '\\ '.join(map(str, SB)), 'seqC': '\\ '.join(map(str, SC)), 'seqAt': ' '.join(map(str, SA)), 'seqBt': ' '.join(map(str, SB)), 'seqCt': ' '.join(map(str, SC)), 'seqWt': ' '.join(map(str, WRITE)),
  'raw256': tex(RAW256), 'raw512': tex(RAW512), 'vq256': tex(256 * 14), 'r256': f(RAW256 / (256 * 14), 0), 'sdn': tex(SDN), 'sdbit': tex(SDN * 16), 'sdr': f(RAW512 / SDN / 16, 1), 'chbit': tex(1024 * 13), 'chr': f(RAW512 / 1024 / 13, 0),
  'raw512t': big(RAW512), 'sdnt': big(SDN), 'sdbitt': big(SDN * 16), 'chbitt': big(1024 * 13), 'sdstd': g(1 / 0.18215, 2),
})
for i in range(4):
    d = sq(sub(IM[0], CODES[i])); N[f'dq{i}'] = g(d, 4)
for a in range(4):
    tot = sum(CNT[a])
    for b in range(4): N[f'p{a}{b}'] = '0' if not CNT[a][b] else f'${CNT[a][b]}/{tot}$'
N['p23loss'] = g(-math.log(CNT[2][3] / sum(CNT[2])))
fix0 = lambda t: '0' if float(t) == 0 else t
N['gdrows'] = '\n'.join(f'| {k} | ${fix0(g(deg(TH[k]), 1))}°$ | {g(L(TH[k]), 4)} | ${fix0(g(dL(TH[k]), 3))}$ | ${fix0(g(deg(-ETA * dL(TH[k])), 1))}°$ |' for k in range(5))
N['th1'] = g(TH[1], 3); N['th1d'] = g(deg(TH[1]), 1); N['L1'] = g(L(TH[1]), 4); N['dL1'] = g(dL(TH[1]), 3); N['th4d'] = g(deg(TH[4]), 1); N['L4'] = g(L(TH[4]), 4)
# VAE：甲
m1, s1 = vae(Z[0], 1)
N.update({'kls01': g(KL(Z[0], 0.1)), 'kl00': '0', 'mu1': g(m1), 'sg1': g(s1), 'ln01': g(-math.log(0.01)), 'z2s': g(Z[0]**2), 'kls01in': g(Z[0]**2 + 0.01 - 1 - math.log(0.01)), 'za2': g(2 * Z[0], 3)})
for b in BETAS:
    m, s = vae(Z[0], b); k = str(b).replace('.', '_')
    N[f'v{k}m'] = g(m); N[f'v{k}s'] = g(s); N[f'v{k}r'] = g(ER[0] + (m - Z[0])**2 + s * s, 3); N[f'v{k}k'] = g(KL(m, s))
N['vzdraw'] = g(round(m1, 3) + round(s1, 3) * 0.6); N['vzdraw2'] = g(round(m1, 3) - round(s1, 3) * 1.2)   # 用正文里写出来的三位小数算，读者按计算器能对上
assert N['vzdraw'] == '1.011' and N['vzdraw2'] == '-0.027'
# 页内训练的结果
for k in ('1', '2', '3', '4', '8', '16'): N[f'net{k}'] = g(TR['net'][k], 4); N[f'lin{k}'] = g(TR['linear'][int(k)], 4)
N['lin0'] = g(TR['linear'][0], 4)
N['linneed'] = str(next(k for k, v in enumerate(TR['linear']) if v <= TR['net']['3'])); N['linneed_e'] = g(TR['linear'][int(N['linneed'])], 4)
V3 = {b: TR['vae'][f'3_{b}'] for b in ('0', '0.05', '0.3', '1', '3')}
for s_ in (4, 5):
    for b in ('0', '1'): N[f'rec{s_}_{b}'] = g(TR['vae'][f'{s_}_{b}']['rec'], 4)
N.update({'feats': '、'.join(f(edge(x), 2) for x in IM), 'fs': f(edge(SHARP), 2), 'featsq': ' + '.join(f'{f(edge(x), 2)}^2' for x in IM), 'fds': '、'.join(g(abs(edge(x) - edge(SHARP)), 2) for x in IM)})
assert all(TR['vae'][f'{s_}_1']['rec'] > TR['vae'][f'{s_}_0']['rec'] for s_ in (4, 5)) and V3['1']['rec'] < V3['0']['rec']
v1 = lambda v: '(' + ',\\ '.join(fix0(g(t, 1)) for t in v) + ')'
N['vaerows'] = '\n'.join(f'| {b} | {g(v["rec"], 4)} | ${v1(v["mean"])}$ | ${v1(v["sd"])}$ | {pct(v["ok"], 0)} |' for b, v in V3.items())
for b, k in (('0', '0'), ('1', '1'), ('3', '3')):
    R_ = [TR['vae'][f'{s}_{b}'] for s in (3, 4, 5)]
    N[f'vok{k}'] = f'{min(r["ok"] for r in R_)*100:.0f}% 到 {max(r["ok"] for r in R_)*100:.0f}%'; N[f'vrec{k}'] = f'{min(r["rec"] for r in R_):.4f} 到 {max(r["rec"] for r in R_):.4f}'
N['vok1one'] = pct(V3['1']['ok'], 0); N['vok0one'] = pct(V3['0']['ok'], 0)
for n in ('1', '3', '4', '5', '8'): N[f'lm{n}'] = pct(TR['lm'][n]['ok']); N[f'lmn{n}'] = pct(TR['lm'][n]['nw'])
N['nall'] = str(TR['nAll'])

# ———— SVG 小工具：界面颜色只用 CSS 变量；像素用固定灰度，深浅两色下一样 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.5, L_=10):
    an = math.atan2(y2-y1, x2-x1); a = 0.42; bx, by = x2 - L_*0.9*math.cos(an), y2 - L_*0.9*math.sin(an)
    p1 = (x2 - L_*math.cos(an-a), y2 - L_*math.sin(an-a)); p2 = (x2 - L_*math.cos(an+a), y2 - L_*math.sin(an+a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, halo=False):
    st = f'fill:var(--{col})' + (';paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round' if halo else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} style="{st}">{s}</text>'
def mt(x, y, parts, col='fg', size=16, anchor='start', weight=None, halo=False):
    """parts：[('z','i'),(' = 0.997','')]，i 斜体，sub 下标，hat 斜体带帽"""
    s = ''
    for p, k in parts:
        if k == 'i': s += f'<tspan font-style="italic">{p}</tspan>'
        elif k == 'sub': s += f'<tspan font-size="{size*0.72:.1f}" dy="4">{p}</tspan><tspan dy="-4">&#8203;</tspan>'
        else: s += f'<tspan>{p}</tspan>'
    return text(x, y, s, col, size, anchor, weight, halo)
def rect(x, y, w, h, col=None, rx=4, stroke=None, sw=1.5, op=None):
    st = f'fill:var(--{col})' if col else 'fill:none'
    if op is not None: st += f';fill-opacity:{op}'
    if stroke: st += f';stroke:var(--{stroke});stroke-width:{sw}'
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{st}"/>'
def circ(x, y, r, col, op=1, ring=False):
    if ring: return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:var(--bg);stroke:var(--{col});stroke-width:2"/>'
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:var(--{col});fill-opacity:{op}"/>'
gray = lambda v: round(255 * (max(-1, min(1, v)) + 1) / 2)
def pix(x, y, rows, s, border='muted', bw=1, grid=True):
    """像素图：rows 是一行行的亮度（−1 到 1）。同一档灰度并成一条 path，灰度取 52 档，省体积"""
    lv = {}
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            w, h = (1.06 if c < len(row) - 1 else 1), (1.06 if r < len(rows) - 1 else 1)
            lv.setdefault(round(gray(v) / 5) * 5, []).append(f'M{c} {r}h{w}v{h}h-{w}z')
    b = f'<g transform="translate({x:.1f} {y:.1f}) scale({s})" shape-rendering="crispEdges">' + ''.join(f'<path d="{"".join(p)}" fill="#{k:02x}{k:02x}{k:02x}"/>' for k, p in lv.items()) + '</g>'
    W, H = s*len(rows[0]), s*len(rows)
    if grid:
        for c in range(1, len(rows[0])): b += line(x+c*s, y, x+c*s, y+H, 'muted', 0.6)
        for r in range(1, len(rows)): b += line(x, y+r*s, x+W, y+r*s, 'muted', 0.6)
    return b + rect(x, y, W, H, None, 0, border, bw)
sw = lambda x, y, p, s=22: pix(x, y, [p], s)
sq8 = lambda v: [v[i*8:i*8+8] for i in range(8)]
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
class Plane:
    """左像素为横轴、右像素为纵轴（和扩散模型那一讲同一个平面）"""
    def __init__(s, ox, oy, u, lim=1.25, labels=True, size=14):
        s.ox, s.oy, s.u, s.lim = ox, oy, u, lim; W = lim * u
        s.b = rect(ox-W, oy-W, 2*W, 2*W, None, 4, 'line', 1) + line(ox-W, oy, ox+W, oy, 'line', 1) + line(ox, oy-W, ox, oy+W, 'line', 1)
        if labels == 'left': s.b += text(ox-W+4, oy+16, '左像素', 'muted', size) + text(ox+6, oy+W-6, '右像素', 'muted', size)
        elif labels: s.b += text(ox+W-4, oy+16, '左像素', 'muted', size, 'end') + text(ox+6, oy-W+16, '右像素', 'muted', size)
    def p(s, v): return s.ox + v[0]*s.u, s.oy - v[1]*s.u
    def axis(s, u, col='accent', w=2, dash=None):
        k = s.lim / max(abs(u[0]), abs(u[1])) * 0.97; a, b = s.p((-k*u[0], -k*u[1])), s.p((k*u[0], k*u[1])); return line(*a, *b, col, w, dash)
figs = {}
def add(n, w, h, label, body, cap): figs[f'fig{n}'] = fig(w, h, label, body, f'图 {n}　{cap}')

# 图 1：四张训练图和那条斜线
rnd = random.Random(3); pl = Plane(150, 150, 112)
cloud = [(c*0.7 + rnd.gauss(0, 0.1), -c*0.7 + rnd.gauss(0, 0.1)) for c in (1, -1) for _ in range(70)]
b = pl.b + pl.axis(U, 'muted', 1.6, '6 5') + ''.join(circ(*pl.p(c), 2.2, 'muted', 0.45) for c in cloud)
off = [(12, -4, 'start'), (-10, 16, 'end'), (12, -4, 'start'), (-12, 4, 'end')]
for n_, x, (dx, dy, an) in zip(NAMES, IM, off): b += circ(*pl.p(x), 5, 'fg') + text(pl.p(x)[0]+dx, pl.p(x)[1]+dy, n_, 'fg', 16, an, 600, True)
for i, (n_, x) in enumerate(zip(NAMES, IM)):
    y = 56 + i*58; b += text(316, y+17, n_, 'fg', 16, 'start', 600) + sw(340, y, x, 24) + text(396, y+17, mi(f'({x[0]:.2f}, {x[1]:.2f})'), 'fg', 15)
add(1, 480, 300, '四张两像素的训练图画在平面上，都在一条斜线附近', b, '每个点是一张图，横坐标是左像素，纵坐标是右像素。标了字的四个大点是我们要手算的四张；灰色小点是照同样的规律随机造的别的图，做个示意。所有的点都挤在虚线附近。')

# 图 2：甲怎么压、怎么还原
ux, oy_, ox_ = 270, 34, 40
P = lambda v: (ox_ + v[0]*ux, oy_ - v[1]*ux)
b = line(ox_-20, oy_, ox_+0.98*ux, oy_, 'line', 1) + line(ox_, oy_-20, ox_, oy_+0.98*ux, 'line', 1) + line(*P((0,0)), *P((0.92,-0.92)), 'muted', 1.6, '6 5')
a, h_ = P(IM[0]), P(XH[0])
b += arrow(*P((0, 0)), *h_, 'accent', 3) + line(*a, *h_, 'warn', 3) + circ(*a, 6, 'fg') + circ(*h_, 6, 'ok')
b += mt(94, 158, [('z', 'i'), (f' = {g(Z[0])}', '')], 'accent', 17, 'middle', 600)
b += text(a[0]+12, a[1]-6, '甲 ' + vt(IM[0], 2), 'fg', 15) + text(h_[0]+22, h_[1]+5, '还原 ' + vt(XH[0]), 'ok', 15)
b += text(300, 60, '沿斜线方向走多远，', 'muted', 15) + mt(300, 82, [('就记成 ', ''), ('z', 'i')], 'muted', 15) + text(300, 116, '橙色这一小段，', 'warn', 15) + text(300, 138, '就是丢掉的部分', 'warn', 15)
add(2, 480, 310, '把甲压成一个数再还原', b, '蓝色箭头从原点出发，沿斜线走到离甲最近的地方，长度就是 z。绿点是只凭 z 还原出来的图，它和甲之间的橙色小段就是误差。')

# 图 3：还原不好的图
pl = Plane(118, 138, 86, 1.25, 'left'); b = pl.b + pl.axis(U, 'accent', 2)
TRI = [('甲', IM[0]), ('全亮', FULL), ('左亮右灰', HALF)]
pos = [(-14, 20, 'end'), (-8, -9, 'end'), (20, -12, 'end')]
for (n_, x), (dx, dy, an) in zip(TRI, pos):
    h_ = dec(enc(x)); b += line(*pl.p(x), *pl.p(h_), 'warn', 2.5) + circ(*pl.p(h_), 4.5, 'ok') + circ(*pl.p(x), 5, 'fg')
    b += text(pl.p(x)[0]+dx, pl.p(x)[1]+dy, n_, 'fg', 14, an, None, True)
b += text(250, 22, '原图', 'muted', 14) + mt(318, 22, [('z', 'i')], 'muted', 14, 'middle') + text(352, 22, '还原', 'muted', 14) + text(414, 22, '误差', 'muted', 14)
for i, (n_, x) in enumerate(TRI):
    y = 40 + i*78; h_ = dec(enc(x)); e = err(x)
    b += sw(250, y, x, 20) + text(270, y+38, n_, 'muted', 14, 'middle') + text(318, y+15, mi(g(enc(x))) if abs(enc(x)) > 1e-9 else '0', 'accent', 15, 'middle') + sw(352, y, h_, 20)
    b += text(414, y+15, f(e, 3), 'warn', 15) + rect(352, y+26, max(118*e/1.0, 1.5), 9, 'warn', 2)
add(3, 480, 276, '三张图压缩再还原，离斜线越远误差越大', b, '橙色线段是图到斜线的距离。甲几乎就在线上，还原得很像；「全亮」离线最远，还原出来是一片中灰。')

# 图 4：误差随角度的曲线与梯度下降
X0, X1, Y0, Y1 = 56, 464, 220, 30
px = lambda t: X0 + (deg(t) + 90) / 180 * (X1 - X0); py = lambda v: Y0 - v / 1.05 * (Y0 - Y1)
b = line(X0, Y0, X1, Y0, 'line') + line(X0, Y0, X0, Y1-8, 'line')
for d_ in (-90, -45, 0, 45, 90): b += line(px(math.radians(d_)), Y0, px(math.radians(d_)), Y0+5, 'line') + text(px(math.radians(d_)), Y0+22, mi(f'{d_}°'), 'muted', 14, 'middle')
for v in (0.5, 1.0): b += text(X0-8, py(v)+5, f'{v:.1f}', 'muted', 14, 'end') + line(X0-4, py(v), X0, py(v), 'line')
b += text(X0+8, Y1+2, '平均还原误差', 'muted', 14) + mt(X1, Y0+42, [('角度 ', ''), ('θ', 'i')], 'muted', 14, 'end')
b += '<polyline points="' + ' '.join(f'{px(math.radians(k)):.1f},{py(L(math.radians(k))):.1f}' for k in range(-90, 91, 2)) + f'" {S_("fg", 2.5)}/>'
for k in range(3): b += arrow(px(TH[k]), py(L(TH[k])) - (0 if k < 2 else 0), px(TH[k+1]), py(L(TH[k+1])), 'warn', 2.2, 9) if k < 2 else ''
for k in range(4): b += circ(px(TH[k]), py(L(TH[k])), 5, 'accent')
b += text(px(0)+12, py(L(0))+6, '第 0 步：只记左像素', 'accent', 15) + text(px(TH[1])+14, py(L(TH[1]))+4, '第 1 步', 'accent', 15) + text(px(math.radians(-49)), py(0)-28, '第 2 步', 'accent', 15, 'middle')
add(4, 480, 268, '平均还原误差随压缩方向的角度变化，梯度下降走到谷底', b, f'横轴是压缩方向的角度，曲线是四张图的平均还原误差。从 0° 出发，两步就到了谷底附近，谷底在 {mi(g(deg(TBEST), 1))}°。')

# 图 5：三个时刻的方向
b = ''
for j, k in enumerate((0, 1, 4)):
    pl = Plane(80 + j*160, 108, 58, 1.25, False); u = uu(TH[k]); b += pl.b + pl.axis(u, 'accent', 2.5)
    for x in IM: h_ = dec(enc(x, u), u); b += line(*pl.p(x), *pl.p(h_), 'warn', 2.2) + circ(*pl.p(h_), 3.4, 'ok') + circ(*pl.p(x), 3.8, 'fg')
    b += text(80 + j*160, 22, f'第 {k} 步　' + mi(f(deg(TH[k]), 1)) + '°', 'accent', 15, 'middle') + text(80 + j*160, 204, f'误差 {g(L(TH[k]), 4)}', 'warn', 15, 'middle')
add(5, 480, 216, '第 0、1、4 步的压缩方向和四张图的误差', b, '蓝线是当前的压缩方向。每条橙色线段一头是原图，另一头的绿点是还原出来的图，线段越长误差越大。方向转到和那些点一致，橙色线段就几乎看不见了。')

# 图 6：沙漏
def funnel(x0, x1, cy, h0, h1): return f'<path d="M{x0} {cy-h0/2} L{x1} {cy-h1/2} L{x1} {cy+h1/2} L{x0} {cy+h0/2} z" style="fill:var(--line);fill-opacity:.45;stroke:var(--line);stroke-width:1.5"/>'
b = text(12, 22, '两像素的图', 'muted', 15)
b += sw(14, 58, IM[0], 24) + arrow(68, 70, 92, 70, 'muted', 1.8, 8) + funnel(98, 206, 70, 56, 20) + text(152, 75, '编码器', 'fg', 15, 'middle')
b += rect(214, 58, 52, 24, 'accent', 4) + f'<text x="240" y="75" font-size="15" text-anchor="middle" fill="#fff">{g(Z[0])}</text>' + funnel(274, 382, 70, 20, 56) + text(328, 75, '解码器', 'fg', 15, 'middle')
b += arrow(388, 70, 412, 70, 'muted', 1.8, 8) + sw(418, 58, XH[0], 24)
b += text(38, 104, '2 个数', 'muted', 14, 'middle') + text(240, 104, '1 个数', 'accent', 14, 'middle') + text(442, 104, '2 个数', 'muted', 14, 'middle')
cy = 196; b += text(12, 142, '8 × 8 的图', 'muted', 15)
b += pix(6, cy-36, sq8(TR['show'][0]), 9, grid=False) + funnel(98, 206, cy, 84, 26) + text(152, cy+5, '编码器', 'fg', 15, 'middle')
b += rect(214, cy-18, 52, 36, 'accent', 4) + f'<text x="240" y="{cy+6}" font-size="15" text-anchor="middle" fill="#fff">3 个数</text>' + funnel(274, 382, cy, 26, 84) + text(328, cy+5, '解码器', 'fg', 15, 'middle')
b += pix(402, cy-36, sq8(TR['recon']['3'][0]), 9, grid=False) + arrow(82, cy, 94, cy, 'muted', 1.8, 7) + arrow(386, cy, 398, cy, 'muted', 1.8, 7)
b += text(42, cy+56, '64 个数', 'muted', 14, 'middle') + text(240, cy+56, '窄腰', 'accent', 15, 'middle', 600) + text(438, cy+56, '64 个数', 'muted', 14, 'middle')
add(6, 480, 262, '自编码器的形状：编码器、窄腰、解码器', b, '两头宽、中间窄。上面是刚才手算的那个；下面是真的在网页里训练的小网络，64 个像素先压成 3 个数，右边的图是只凭这 3 个数还原出来的。')

# 图 7：窄腰留几个数
b = ''; cols = [('原图', None), ('1 个数', '1'), ('2 个数', '2'), ('3 个数', '3'), ('8 个数', '8')]
for j, (t, k) in enumerate(cols):
    x = 8 + j*95; b += text(x+40, 20, t, 'fg' if k is None else 'accent', 15, 'middle')
    for r in range(3): b += pix(x, 32 + r*88, sq8(TR['show'][r] if k is None else TR['recon'][k][r]), 10, grid=False)
    if k: e = TR['net'][k]; b += rect(x, 300, max(80*e/0.1076, 1.5), 9, 'warn', 2) + text(x+40, 330, g(e, 4), 'warn', 15, 'middle')
b += text(48, 330, '平均误差', 'warn', 15, 'middle')
add(7, 480, 340, '窄腰里留 1、2、3、8 个数时的还原图', b, '三张训练时没见过的图，窄腰里留的数越多，还原得越清楚。留到 3 个数以后，再多也只是稍微清楚一点。最下面是 100 张新图上每个像素的平均平方误差。')

# 图 8：每张图占一小片
X0, X1 = 22, 462; zx = lambda z: X0 + (z + 2.6) / 5.2 * (X1 - X0)
gs = lambda z, m, s: math.exp(-(z-m)**2 / (2*s*s)) / (s*math.sqrt(2*math.pi))
b = ''
for r, (bt, ttl) in enumerate(((0, '力度 0：每张图是一个点'), (0.1, '力度 0.1'), (1, '力度 1'), (10, '力度 10'))):
    y0 = 78 + r*92; b += line(X0, y0, X1, y0, 'line') + text(X0, y0-52, ttl, 'fg', 15)
    pk = 1.9
    if bt:
        b += '<polyline points="' + ' '.join(f'{zx(-2.6+k*0.052):.1f},{y0 - 58*gs(-2.6+k*0.052, 0, 1)/pk:.1f}' for k in range(101)) + f'" {S_("muted", 1.5, "4 4")}/>'
        for m, s in VAE[bt]: b += '<polyline points="' + ' '.join(f'{zx(-2.6+k*0.026):.1f},{y0 - 58*gs(-2.6+k*0.026, m, s)/pk:.1f}' for k in range(201)) + f'" {S_("accent", 1.8)}/>'
    else:
        for z in Z: b += line(zx(z), y0, zx(z), y0-46, 'accent', 2.2)
    if r == 3:
        for z in (-2, -1, 0, 1, 2): b += text(zx(z), y0+20, mi(str(z)), 'muted', 14, 'middle')
        b += mt(X1, y0+20, [('z', 'i')], 'muted', 15, 'end')
b += text(X1, 26, '虚线：标准正态', 'muted', 14, 'end')
add(8, 480, 384, '力度不同时四张图在 z 轴上占的位置和宽度', b, '每条蓝线是一张训练图占的那一小片，线越高的地方越常被抽到。力度为 0 时各占一个点；力度变大，每一片变宽、往 0 靠拢；力度 10 时四片叠在一起，已经分不出是哪张图。')

# 图 9：真的训练出来的潜空间
b = ''
for j, (bt, ttl) in enumerate((('0', '力度 0'), ('1', '力度 1'))):
    V_ = V3[bt]; x0, w, lim = 10 + j*242, 218, 6.0; cx, cy_, u_ = x0 + w/2, 32 + w/2, w/2/lim
    b += text(cx, 20, ttl, 'accent', 16, 'middle', 600) + rect(x0, 32, w, w, None, 4, 'line', 1) + line(x0, cy_, x0+w, cy_, 'line', 1) + line(cx, 32, cx, 32+w, 'line', 1)
    for q in V_['q']:
        assert max(abs(q[0]), abs(q[1])) < lim, q
        b += circ(cx + q[0]*u_, cy_ - q[1]*u_, 2.1, 'accent', 0.65)
    b += f'<circle cx="{cx}" cy="{cy_}" r="{2*u_:.1f}" {S_("fg", 1.8, "5 4")}/>'
    for i in range(8):
        s_ = V_['samp'][i]; k_ = 'ok' if s_['ok'] else 'warn'; b += f'<circle cx="{cx + s_["z"][0]*u_:.1f}" cy="{cy_ - s_["z"][1]*u_:.1f}" r="4.2" style="fill:var(--bg);stroke:var(--{k_});stroke-width:2.4"/>'; b += pix(x0 + (i % 4)*55.3, 284 + (i // 4)*58, sq8(s_['y']), 6.5, 'ok' if s_['ok'] else 'warn', 2.5, False)
b += text(240, 272, '从标准正态里随便抽 8 个点（圆环），解码：', 'muted', 15, 'middle')
add(9, 480, 400, '两种力度下训练出来的潜空间和随机抽点解码的图', b, '蓝点是 200 张训练图压出来的两个数，虚线圆的半径是 2，小圆环是从标准正态里抽到的 8 个点。绿色表示解出来像一个亮斑，橙色表示不像。左边没有那一项，抽到的点常常落在空地上；右边有那一项，圈里几乎处处有图。')

# 图 10：平方误差发糊
b = text(10, 22, '四张图里只知道是其中一张，猜哪张最划算？', 'fg', 15)
for i, x in enumerate(IM): b += sw(10 + i*62, 38, x, 26)
b += arrow(262, 51, 290, 51, 'muted', 1.8, 8) + text(300, 56, '平均', 'muted', 15) + sw(340, 38, GRAY, 26)
for r, (ttl, g_, ) in enumerate((('猜灰', GRAY), ('猜左边亮', SHARP))):
    y = 92 + r*86; e1, e2 = pixerr(g_), feaerr(g_); k = 300 / 2.05
    b += sw(10, y+4, g_, 26) + text(36, y+52, ttl, 'muted', 14, 'middle')
    b += rect(150, y, max(k*e1*0.8, 1.5), 22, 'warn', 3) + text(150 + k*e1*0.8 + 6, y+17, g(e1, 3), 'warn', 15) + text(142, y+17, '像素', 'muted', 14, 'end')
    b += rect(150, y+30, max(k*e2*0.8, 1.5), 22, 'muted', 3) + text(150 + k*e2*0.8 + 6, y+47, g(e2, 3), 'fg', 15) + text(142, y+47, '左右差', 'muted', 14, 'end')
add(10, 480, 256, '猜灰和猜左边亮的两种误差', b, '只看像素的平方误差（橙条），猜灰更划算，可训练图里从来没有灰图。再比一比「左右差多少」这个特征（灰条），灰图就露馅了。')

# 图 11：码字怎么挪
X0, X1 = 26, 454; zx = lambda z: X0 + (z + 1.25) / 2.5 * (X1 - X0)
b = ''
for r, k in enumerate((0, 1, 6)):
    y0 = 62 + r*84; b += line(X0, y0, X1, y0, 'line') + text(X0, y0-34, f'第 {k} 步' if k else '起点', 'fg', 15)
    for z in Z: b += circ(zx(z), y0, 5.5, 'accent', 1, True)
    for i, c in enumerate(CBS[k]):
        b += f'<rect x="{zx(c)-10:.1f}" y="{y0+9}" width="20" height="20" rx="3" style="fill:var(--accent)"/><text x="{zx(c):.1f}" y="{y0+24.5}" font-size="15" text-anchor="middle" fill="#fff">{i}</text>'
        if k < 6: c2 = CBS[k+1][i]; s_ = 1 if c2 > c else -1; b += arrow(zx(c) + s_*14, y0+19, zx(c2) + s_*2, y0+19, 'warn', 2.2, 8) if abs(zx(c2)-zx(c)) > 22 else ''
        b += text(zx(c), y0-12 if k == 0 else y0-14, mi(g(c)), 'muted', 14, 'middle') if k < 6 else ''
    if k == 6: b += text(zx(CBS[6][0])-18, y0+25, mi(g(CBS[6][0])), 'muted', 14, 'end') + text(zx(CBS[6][1])+18, y0+25, mi(g(CBS[6][1])), 'muted', 14)
for z in (-1, 0, 1): b += text(zx(z), 62+2*84+50, mi(str(z)), 'muted', 14, 'middle')
b += mt(X1, 62+2*84+50, [('z', 'i')], 'muted', 15, 'end')
add(11, 480, 288, '两个码字一步步挪到自己那组点的中间', b, '空心圆是四张图的 z，蓝色方块是码字，里面写的是编号。每一步，码字往挑中自己的那几个点的平均位置挪一半。')

# 图 12：图 A 换成编号
to = lambda P_: [[0.7 if v else -0.7 for v in r] for r in P_]
b = text(10, 22, '码本', 'fg', 15)
for k in range(4): b += text(26 + k*112, 58, str(k), 'accent', 18, 'middle', 600) + sw(42 + k*112, 40, CODES[k], 24) + text(66 + k*112, 84, CNAME[k], 'muted', 14, 'middle')
b += text(10, 122, '图 A', 'fg', 15) + pix(10, 134, to(PA), 36)
for r in range(1, 4): b += line(10, 134 + r*36, 154, 134 + r*36, 'accent', 2)
b += line(82, 134, 82, 278, 'accent', 2) + rect(10, 134, 144, 144, None, 0, 'accent', 2) + arrow(166, 206, 196, 206, 'muted', 2, 9)
b += text(206, 122, '最近的编号', 'fg', 15)
for i, s_ in enumerate(SA): b += rect(206 + (i % 2)*42, 134 + (i//2)*36, 42, 36, None, 0, 'line', 1.2) + text(227 + (i % 2)*42, 158 + (i//2)*36, str(s_), 'accent', 18, 'middle', 600)
b += arrow(300, 206, 326, 206, 'muted', 2, 9) + text(336, 122, '一行行接起来', 'fg', 15)
for i, s_ in enumerate(SA): b += rect(336 + (i % 4)*34, 170 + (i//4)*38, 30, 32, None, 4, 'accent', 1.5) + text(351 + (i % 4)*34, 192 + (i//4)*38, str(s_), 'accent', 17, 'middle', 600)
add(12, 480, 292, '图 A 切成八块，每块换成码本里最近的编号', b, '看图那一讲的图 A，按左右两个像素一块切成 8 块（蓝线），每块换成码本里最近的那个编号，再按行接成一串：2 3 2 3 0 3 0 3。')

# 图 13：一个编号一个编号地写
b = ''
def part(x, y, s_, n, cell=17):
    o = ''
    for i in range(8):
        r, c = i // 2, i % 2
        if i < n: o += pix(x + c*2*cell, y + r*cell, [CODES[s_[i]]], cell)
        else: o += rect(x + c*2*cell, y + r*cell, 2*cell, cell, None, 0, 'line', 1)
    return o
for j, n_ in enumerate((1, 2, 4, 6, 8)): b += part(8 + j*96, 34, WRITE, n_) + text(42 + j*96, 22, f'写了 {n_} 个', 'fg', 14, 'middle') + text(42 + j*96, 122, ' '.join(map(str, WRITE[:n_][-4:])) if n_ <= 4 else '… ' + ' '.join(map(str, WRITE[:n_][-2:])), 'accent', 15, 'middle')
b += mt(8, 160, [('刚写完一个 ', ''), ('3', ''), ('，下一个写几？', '')], 'fg', 15)
tot = sum(CNT[3])
for k in range(4):
    x = 8 + k*118; v = CNT[3][k] / tot; b += rect(x, 224 - 44*v/0.5, 40, max(44*v/0.5, 1.5), 'accent' if v else 'line', 3) + text(x+20, 244, f'{k} 号', 'fg', 15, 'middle') + text(x+48, 220, pct(v) if v else '0', 'accent' if v else 'muted', 15)
add(13, 480, 256, '照着表抽签，八个编号写出一张新图', b, '上排：每写一个编号，图就多出一块。下排：写完 3 之后，下一个编号的概率，来自上面那张表。')

# 图 14：两条路
b = text(10, 88, '512 × 512 的图', 'fg', 15) + pix(10, 104, [[TR['show'][0][r*8+c] for c in range(8)] for r in range(8)], 11, grid=False) + text(54, 212, f'{big(512*512*3)} 个数', 'muted', 14, 'middle')
b += arrow(106, 128, 152, 84, 'muted', 2, 9) + arrow(106, 168, 152, 208, 'muted', 2, 9)
for r, (t1, t2, t3, t4, y) in enumerate((('连续：Stable Diffusion v1', '64 × 64 格，每格 4 个小数', f'{big(SDN)} 个数', '交给扩散：整张一起去噪', 14), ('离散：Chameleon', '32 × 32 格，每格 1 个编号', '1024 个编号', '交给大模型：一个个往下写', 136))):
    col = 'accent'
    b += rect(160, y, 312, 104, None, 8, col, 1.8) + text(174, y+25, t1, 'fg', 15, 'start', 600) + text(174, y+49, t2, 'muted', 15) + text(174, y+72, t3, col, 16, 'start', 600) + text(174, y+94, t4, 'fg', 15)
add(14, 480, 254, '同一张图的两种压法：连续的小图和离散的编号', b, '两条路都把长宽先缩小，差别在每一格里放什么：几个小数，或者一个编号。')

# ———— 输出 ————
toy = {'names': NAMES, 'im': IM, 'codes2': [round(c, 6) for c in C2], 'cb0': CB0, 'eta': ETA, 'linear': [round(v, 5) for v in TR['linear']], 'net': {k: round(v, 5) for k, v in TR['net'].items()},
       'codes': CODES, 'cname': CNAME, 'z': Z, 'th': TH, 'er': ER}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
LAB = ROOT / 'public/labs/image-autoencoder/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); core = (HERE / 'core.js').read_text(encoding='utf-8'); core = re.sub(r"if \(typeof module[^\n]*\n?", '', core).strip()
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    lab = re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda m: '/*CORE*/\n' + core + '\n/*ENDCORE*/', lab, flags=re.S)
    LAB.write_text(lab, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([A-Za-z0-9_]+)\}\}', src))
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[^}]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/image-autoencoder.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if 'rows' not in k}, ensure_ascii=False)); print(N['gdrows']); print(N['vaerows'])
