"""「拆开模型看」一讲的贯穿算例：3 个特征（手机、粮食、汽车）塞进 2 个数，再用稀疏自编码器找回来。
运行：python3 labs-src/superposition-sae/toy.py
  → 用 node 跑 run_core.mjs（和实验页同一份 core.js），拿到两次训练的真实结果
  → 生成 src/content/blog/superposition-sae.md（填 article.src.md 里的 {{figN}} 与 {{n:名字}}）
  → 写出 labs-src/superposition-sae/toy.json，并把训练用的起点等常量写进实验页 /*TOY*/…/*END*/
"""
import math, json, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLUG = 'superposition-sae'

# ———— 三个特征的方向 ————
R3 = math.sqrt(3) / 2
U = [(1.0, 0.0), (-0.5, R3), (-0.5, -R3)]
NAME = ['手机', '粮食', '汽车']; SHORT = ['机', '粮', '车']; COL = ['accent', 'warn', 'ok']
dot = lambda a, b: a[0] * b[0] + a[1] * b[1]
relu = lambda z: max(0.0, z)
def store(s, D=U): return (sum(s[i] * D[i][0] for i in range(3)), sum(s[i] * D[i][1] for i in range(3)))
def read(h, D=U): return [dot(d, h) for d in D]
def sqerr(s, D=U, act=True):
    r = read(store(s, D), D); r = [relu(v) for v in r] if act else r
    return sum((a - b) ** 2 for a, b in zip(r, s))
CASES = {'one': (1, 0, 0), 'two': (1, 1, 0), 'all': (1, 1, 1)}
E1, E2, E3 = (sqerr(CASES[k]) for k in ('one', 'two', 'all'))
assert abs(E1) < 1e-12 and abs(E2 - .5) < 1e-12 and abs(E3 - 3) < 1e-12
def err_tri(p): return 3 * p * p * (1 - p) * E2 + p ** 3 * E3
def err_two(p): return p
lo, hi = .1, .9
for _ in range(80):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if err_tri(mid) < err_two(mid) else (lo, mid)
PX = lo
P0 = 0.05

# ———— 训练：和实验页同一份核心 ————
ARGS = {'pack': {'n': 5, 'ps': [1, 0.3, 0.05], 'seed': 8},
        'data': {'seed': 7, 'p': 0.1, 'N': 600},
        'sae': {'M': 4, 'seed': 2060, 'lam': 0.2, 'snaps': [0, 20, 100, 2300], 'lams': [0, 0.1, 0.2, 0.4, 0.8], 'walk': [[0, 0.8, 0], [1, 1, 0]]}}
RUN = json.loads(subprocess.run(['node', str(HERE / 'run_core.mjs')], input=json.dumps(ARGS), capture_output=True, text=True, check=True).stdout)
FIN = RUN['final']; CELLS = FIN['cells']; LAM = ARGS['sae']['lam']
assert [n['cell'] for n in FIN['near']] == [0, 1, 2]

# ———— 高维：随便两个方向的点积（密度 ∝ (1−t²)^((n−3)/2)） ————
def dens(n, t): return math.exp((n - 3) / 2 * math.log1p(-t * t)) if abs(t) < 1 else 0.0
def tail(n, c, N=40000):
    lc = math.lgamma(n / 2) - math.lgamma((n - 1) / 2) - 0.5 * math.log(math.pi); h = (1 - c) / N
    return 2 * h / 3 * math.exp(lc) * sum(dens(n, c + i * h) * (1 if i in (0, N) else 4 if i % 2 else 2) for i in range(N + 1))
HD, HN = 4096, 65536
PAIRS = HN * (HN - 1) // 2; BADPAIRS = tail(HD, 0.1) * PAIRS

# ———— 一个点的两种拆法 ————
S0 = 0.8; H0 = store((0, S0, 0)); SUM_AX = abs(H0[0]) + abs(H0[1])
LA, LB = LAM * SUM_AX, LAM * S0
FSH = S0 - LAM / 2; LSH = (S0 - FSH) ** 2 + LAM * FSH

# ———— 手算一步：箭头偏了 30°，被一个点往回拉 ————
DEG0 = 30; D0 = (math.cos(math.radians(DEG0)), math.sin(math.radians(DEG0))); PT = (0.8, 0.0); ETA = 0.5
F0 = dot(D0, PT); G0 = (F0 * D0[0], F0 * D0[1]); RES = (PT[0] - G0[0], PT[1] - G0[1])
MV = (ETA * 2 * F0 * RES[0], ETA * 2 * F0 * RES[1]); D1R = (D0[0] + MV[0], D0[1] + MV[1]); L1 = math.hypot(*D1R)
D1 = (D1R[0] / L1, D1R[1] / L1); DEG1 = math.degrees(math.atan2(D1[1], D1[0]))

# ———— 训练好的网络走一遍（用保留两位小数的参数，读者能照着复核） ————
CR = [{'w': [round(v, 2) for v in c['w']], 'b': round(c['b'], 2), 'd': [round(v, 2) for v in c['d']]} for c in CELLS]
HR = (-0.4, 0.69)
ZR = [dot(c['w'], HR) + c['b'] for c in CR]; FR = [relu(z) for z in ZR]
GR = (sum(FR[j] * CR[j]['d'][0] for j in range(4)), sum(FR[j] * CR[j]['d'][1] for j in range(4)))
assert sum(f > 0 for f in FR) == 1

# ———— 按住一个特征：玩具版「下一个词」 ————
WORDS = [('充电', 0), ('熬粥', 1), ('加油', 2)]; KAP = 3; ALPHA = 2
def softmax(z): m = max(z); e = [math.exp(v - m) for v in z]; s = sum(e); return [v / s for v in e]
SH = U[1]; SR = read(SH); SZ = [KAP * v for v in SR]; SP = softmax(SZ)
TH = (SH[0] + ALPHA * U[0][0], SH[1] + ALPHA * U[0][1]); TR = read(TH); TZ = [KAP * v for v in TR]; TP = softmax(TZ)

# ———— 文中用到的数字 ————
mn = lambda s: s.replace('-', '−')          # 图里用的减号；KaTeX 里直接用 -
def fx(v, d=2):
    if abs(v) < 0.5 * 10 ** -d: v = 0.0
    s = f'{v:.{d}f}'
    if '.' in s: s = s.rstrip('0').rstrip('.')
    return s
f2 = lambda v: f'{(0.0 if abs(v) < 5e-3 else v):.2f}'
f3 = lambda v: f'{(0.0 if abs(v) < 5e-4 else v):.3f}'
pc = lambda v, d=1: f'{v * 100:.{d}f}%'
sg = lambda v, d=2: (f'+ {abs(v):.{d}f}' if v >= 0 else f'- {abs(v):.{d}f}')
near = [n['deg'] for n in FIN['near']]
PK = RUN['pack'][2]['arrows']; assert len([a for a in PK if a['len'] > .2]) == 5 and [i for i, a in enumerate(RUN['pack'][1]['arrows']) if a['len'] < .2] == [4]
PL = round(sum(a['len'] for a in PK) / 5, 2); PB = round(-sum(a['b'] for a in PK) / 5, 2); PIN = round(PL * PL * .31 * .5, 2)
N = {
    'p0': fx(P0), 'e_two': fx(err_two(P0)), 'e_tri': f'{err_tri(P0):.4f}', 'e_ta': f'{1.5 * P0 ** 2:.5f}', 'e_tb': f'{1.5 * P0 ** 3:.7f}',
    'e_ratio': f'{err_two(P0) / err_tri(P0):.0f}', 'e_tri5': f'{err_tri(.5):.4f}', 'px': f'{PX:.3f}',
    'lin0': fx(1.5 * P0 + 1.5 * P0 ** 2, 5),
    'pairs': f'{PAIRS / 1e8:.1f}', 'badpairs': f'{BADPAIRS:.1f}', 'degl': f'{math.degrees(math.acos(.1)):.1f}', 'degr': f'{180 - math.degrees(math.acos(.1)):.1f}',
    'inter50': f2(math.sqrt(50) / math.sqrt(HD)), 'sq50': f2(math.sqrt(50)),
    'n1': str(RUN['count'][1]), 'n2': str(RUN['count'][2]), 'n3': str(RUN['count'][3]), 'n23': str(RUN['count'][2] + RUN['count'][3]),
    'h0y': f3(H0[1]), 'sumax': f3(SUM_AX), 'la': f3(LA), 'lb': f2(LB), 'fsh': fx(FSH), 'lsh': f2(LSH),
    'g0x': f3(G0[0]), 'g0y': f3(G0[1]), 'f0': f3(F0), 'rx': f3(RES[0]), 'ry': f3(RES[1]), 'k': f3(ETA * 2 * F0),
    'mx': f3(MV[0]), 'my': f3(MV[1]), 'd1rx': f3(D1R[0]), 'd1ry': f3(D1R[1]), 'l1': f3(L1), 'd1x': f3(D1[0]), 'd1y': f3(D1[1]), 'deg1': f'{DEG1:.1f}',
    'near1': f'{near[0]:.0f}', 'near2': f'{near[1]:.0f}', 'near3': f'{near[2]:.0f}', 'deg4': f"{CELLS[3]['deg']:.0f}",
    'frac4': pc(FIN['frac'][3], 0), 'share4': pc(RUN['share'], 0), 'none': pc(FIN['none'], 0), 'lit': f2(FIN['lit']), 'rel': pc(FIN['rel'], 0),
    'two_f1': f"{RUN['walk'][1]['f'][0]:.1f}", 'two_f2': f"{RUN['walk'][1]['f'][1]:.1f}", 'two_f4': f"{RUN['walk'][1]['f'][3]:.1f}", 'two_sum': f"{sum(RUN['walk'][1]['f']):.1f}",
    'clean': str(RUN['clean']), 'split': str(200 - RUN['clean']), 'split2': str(RUN['split2']), 'near2d': f'{near[1]:.1f}',
    'z0lit': f"{RUN['lams'][0]['lit']:.0f}",
    'pklen': f2(PL), 'pkb': f'−{PB:.2f}', 'pkba': f2(PB), 'pkin': f2(PIN), 'pknet': f'{PIN - PB:.2f}', 'pkone': f2(round(PL * PL * .31, 2) - PB), 'pkself': f2(PL * PL * .8 - PB),
    'fr2': f2(FR[1]), 'grx': f2(GR[0]), 'gry': f2(GR[1]),
    'sp0': pc(SP[0]), 'sp1': pc(SP[1]), 'sp2': pc(SP[2]), 'tp0': pc(TP[0]), 'tp1': pc(TP[1]), 'tp2': pc(TP[2]),
    'saeparam': f'{(2 * HD * HN + HN) / 1e8:.1f}',
}
for i, n in enumerate(RUN['lams'][0]['near']): N[f'z0near{i + 1}'] = f"{n['deg']:.0f}"
# 走一遍的逐格算式
WH = [dot(c['w'], HR) for c in CR]
for j in range(4):
    assert f2(ZR[j]) == f2(round(WH[j], 2) + CR[j]['b'])      # 表里按两位小数相加也对得上
    N[f'wh{j + 1}'] = f2(WH[j]); N[f'wv{j + 1}'] = f2(ZR[j])
assert f2(CR[1]['w'][0]) == '-0.70' and f2(CR[1]['w'][1]) == '0.74' and f2(CR[1]['b']) == '-0.10'
N['walktable'] = '\n'.join(f"| {j + 1} | ${f2(WH[j])}$ | ${CR[j]['b']:.2f}$ | ${f2(ZR[j])}$ | {f2(FR[j]) if FR[j] > 0 else '0'} |" for j in range(4))
N['d2x'] = f2(CR[1]['d'][0]); N['d2y'] = f2(CR[1]['d'][1])
WHO = ['手机', '粮食', '汽车', '手机 + 粮食']
N['celltable'] = '\n'.join(
    f"| {j + 1} | $({c['w'][0]:.2f},\\ {c['w'][1]:.2f})$ | ${c['b']:.2f}$ | $({c['d'][0]:.2f},\\ {c['d'][1]:.2f})$ |" for j, c in enumerate(CR))
N['lamtable'] = '\n'.join(f"| {fx(l['lam'])} | {l['lit']:.2f} | {'小于 0.0001' if l['err'] < 5e-5 else format(l['err'], '.4f')} | {pc(l['none']) if l['lam'] else '0'} |" for l in RUN['lams'])

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 整讲配色：手机 = accent 蓝，粮食 = warn 橙，汽车 = ok 绿；存下来的 h 与自编码器学到的箭头 = fg；参照 = muted / line
def C(v, op=None): return f'style="fill:var(--{v}){";opacity:" + str(op) if op else ""}"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""}{";opacity:" + str(op) if op else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    """s 可以是字符串，或 [(文字, 'i'|'sub'|'')] 列表（斜体变量、下标）。"""
    if isinstance(s, str): body = esc(s)
    else:
        body = ''; down = False
        for t, k in s:
            a = ''
            if k == 'i': a = ' font-style="italic"'
            if k == 'sub': body += f'<tspan font-size=".72em" dy="4">{esc(t)}</tspan>'; down = True; continue
            if down: a += ' dy="-4"'; down = False
            body += f'<tspan{a}>{esc(t)}</tspan>'
    w = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{w} {C(col)}>{body}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None, op=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash, op)}/>'
def arrow(x1, y1, x2, y2, col, w=2.6, dash=None):
    ang = math.atan2(y2 - y1, x2 - x1); L = 11 if w > 2 else 9; a = .42
    if math.hypot(x2 - x1, y2 - y1) < 3: return f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="3" {C(col)}/>'
    bx, by = x2 - L * math.cos(ang) * .8, y2 - L * math.sin(ang) * .8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def dotp(x, y, col='fg', r=6): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw)}/>'
def poly(pts, col, w=2.5, dash=None): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {S_(col, w, dash)}/>'
def fig(w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
class Plane:
    """一块平面：原点在 (ox, oy)，1 个单位 = u 像素；画法和实验页里的一样。"""
    def __init__(s, ox, oy, u, ext=1.15, circle=False):
        s.ox, s.oy, s.u = ox, oy, u; e = ext * u
        s.b = line(ox - e, oy, ox + e, oy) + line(ox, oy - e, ox, oy + e)
        if circle: s.b += f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="{u:.1f}" {S_("line", 1, "3 4")}/>'
    def __call__(s, p): return s.ox + p[0] * s.u, s.oy - p[1] * s.u
    def arrow(s, p, col, w=2.6, frm=(0, 0), dash=None): return arrow(*s(frm), *s(p), col, w, dash)
    def dot(s, p, col='fg', r=6): return dotp(*s(p), col, r)
uname = lambda i: [('u', 'i'), (SHORT[i], 'sub')]
figs = {}

# 图 1：两个特征各占一根轴
P = Plane(170, 180, 130, 1.12)
b = P.b + P.arrow((1, 0), 'accent') + P.arrow((0, 1), 'warn')
hx, hy = P((.5, .5))
b += line(hx, hy, hx, P.oy, 'accent', 1.6, '4 4') + line(hx, hy, P.ox, hy, 'warn', 1.6, '4 4') + dotp(hx, hy)
b += text(P((1, 0))[0] + 10, P.oy - 8, [('u', 'i'), ('机', 'sub'), (' (1, 0)', '')], 'accent') + text(P.ox + 12, P((0, 1))[1] + 4, [('u', 'i'), ('粮', 'sub'), (' (0, 1)', '')], 'warn')
b += text(hx + 12, hy - 6, [('h', 'i'), (' (0.5, 0.5)', '')], 'fg', 16, weight=600)
b += text(hx, P.oy + 22, '0.5', 'accent', 15, 'middle') + text(P.ox - 10, hy + 5, '0.5', 'warn', 15, 'end')
figs['fig1'] = fig(480, 212, '手机和粮食两个特征各占一根坐标轴，小米存成 0.5, 0.5', b,
                   '图 1　两支箭头互相垂直。从 <i>h</i> 往蓝箭头上量是 0.5，往橙箭头上量也是 0.5，和存进去的一样。')

# 图 2：第三支箭头，摆成 120°
P = Plane(240, 142, 112, 1.15, True)
b = P.b
for i in range(3): b += P.arrow(U[i], COL[i], 3)
def arc(P, a0, a1, r, col='muted'):
    pts = [P((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))) for a in range(a0, a1 + 1, 4)]
    return poly(pts, col, 1.4)
b += arc(P, 0, 120, .3) + arc(P, 120, 240, .24) + arc(P, 240, 360, .3)
b += text(P((.3, .32))[0] + 8, P((.3, .32))[1], '120°', 'muted', 15) + text(P((.3, -.32))[0] + 8, P((.3, -.32))[1] + 12, '120°', 'muted', 15) + text(P((-.3, 0))[0] - 6, P((-.3, 0))[1] - 8, '120°', 'muted', 15, 'end')
b += text(P((1, 0))[0] + 14, P.oy - 10, [('u', 'i'), ('机', 'sub'), (' (1, 0)', '')], 'accent')
b += text(P(U[1])[0] - 14, P(U[1])[1] + 6, [('u', 'i'), ('粮', 'sub'), (' (−0.5, 0.866)', '')], 'warn', anchor='end')
b += text(P(U[2])[0] - 14, P(U[2])[1] + 8, [('u', 'i'), ('车', 'sub'), (' (−0.5, −0.866)', '')], 'ok', anchor='end')
figs['fig2'] = fig(480, 284, '三支箭头两两隔 120 度', b, '图 2　三个特征平分一圈，两两隔 120°。每个特征占的是一个方向，不再是一根坐标轴。')

# 图 3：只有手机：存、读、过 ReLU
b = ''
r1 = read(store((1, 0, 0)))
cols = [(120, '存进去', (1, 0, 0)), (262, '点积读出来', r1), (410, '过一遍 ReLU', [relu(v) for v in r1])]
for cx, title, vals in cols:
    b += text(cx, 22, title, 'muted', 15, 'middle') + line(cx - 10, 34, cx - 10, 34 + 3 * 42, 'line')
    for i, v in enumerate(vals):
        y = 40 + i * 42; w = 44 * abs(v); x = cx - 10 if v >= 0 else cx - 10 - w
        if abs(v) > 1e-9: b += rect(x, y, w, 26, COL[i], 3, None if v > 0 else .45)
        b += text(cx - 10 + (w + 6 if v > 0 else 6), y + 19, mn(fx(v)), COL[i], 16)
for i in range(3): b += text(62, 59 + i * 42, NAME[i], COL[i], 16, 'end', 600)
b += arrow(176, 98, 200, 98, 'muted', 1.8) + arrow(330, 98, 354, 98, 'muted', 1.8)
figs['fig3'] = fig(480, 172, '只有手机出现时，读出 1、负 0.5、负 0.5，过 ReLU 后是 1、0、0', b,
                   '图 3　只出现「手机」。中间一列的两个 −0.5（浅色，朝左）是串过来的干扰；ReLU 把负数归零，右边和左边就一模一样了。')

# 图 4：三种情况
b = ''
for k, (key, title) in enumerate((('one', '只有手机'), ('two', '手机 + 粮食'), ('all', '三个都来'))):
    s = CASES[key]; h = store(s); rr = [relu(v) for v in read(h)]; cx = 82 + k * 158
    P = Plane(cx, 104, 56, 1.1); b += P.b + text(cx, 22, title, 'fg', 16, 'middle', 600)
    for i in range(3): b += P.arrow(U[i], COL[i] if s[i] else 'line', 2.6 if s[i] else 1.8)
    if key == 'two': b += line(*P(U[0]), *P(h), COL[1], 1.6, '4 4') + line(*P(U[1]), *P(h), COL[0], 1.6, '4 4')
    b += P.dot(h, 'fg', 6.5)
    hp = P(h)
    if key == 'one': b += text(hp[0] - 4, hp[1] + 24, [('h', 'i')], 'fg', 16, 'middle', 600)
    if key == 'two': b += text(hp[0] + 11, hp[1] + 4, [('h', 'i')], 'fg', 16, 'start', 600)
    if key == 'all': b += text(hp[0] + 9, hp[1] + 20, [('h', 'i')], 'fg', 16, 'start', 600)
    for row, (lab, vals) in enumerate((('存', s), ('读', rr))):
        y = 198 + row * 27; b += text(cx - 66, y, lab, 'muted', 15)
        for i in range(3): b += text(cx - 26 + i * 38, y, fx(vals[i]), COL[i], 16, 'middle')
    b += text(cx - 66, 254, '平方误差', 'muted', 15) + text(cx + 24, 254, fx(sqerr(s)), 'fg', 16, 'start', 600)
figs['fig4'] = fig(480, 266, '一个、两个、三个特征同时出现时存下来的点和读出来的数', b,
                   '图 4　黑点（深色模式下是白点）是存下来的 <i>h</i>。中间那张里，从两支箭头的尖端各接上另一支（虚线），碰头的地方就是 <i>h</i>。下面的三个数依次是手机、粮食、汽车。只来一个全对，来两个各剩一半，来三个正好抵消，什么都不剩。')

# 图 5：两种存法的平均误差
ox, oy, W, H = 56, 236, 380, 200; pm, em = .6, .75
X = lambda p: ox + W * p / pm; Y = lambda e: oy - H * e / em
b = line(ox, oy, ox + W + 8, oy) + line(ox, oy, ox, oy - H - 6)
for p in (0, .1, .2, .3, .4, .5, .6): b += line(X(p), oy, X(p), oy + 5) + text(X(p), oy + 22, fx(p), 'muted', 14, 'middle')
for e in (.25, .5, .75): b += line(ox - 5, Y(e), ox, Y(e)) + text(ox - 9, Y(e) + 5, fx(e), 'muted', 14, 'end')
ps = [pm * i / 120 for i in range(121)]
b += poly([(X(p), Y(err_two(p))) for p in ps], 'muted', 2.2, '7 5') + poly([(X(p), Y(err_tri(p))) for p in ps if err_tri(p) <= .8], 'fg', 2.8)
b += dotp(X(PX), Y(PX), 'fg', 5) + text(X(PX) + 12, Y(PX) + 16, [('p', 'i'), (f' = {PX:.3f}', '')], 'fg', 16)
b += text(X(.2) - 8, Y(.2) - 22, '只存两个', 'muted', 16, 'end') + text(X(.3) + 4, Y(err_tri(.3)) + 34, '挤三个', 'fg', 16, 'start', 600)
b += text(ox + W + 14, oy + 5, [('p', 'i')], 'muted', 16) + text(ox + 8, oy - H + 4, '平均误差', 'muted', 15)
figs['fig5'] = fig(480, 266, '平均误差随特征出现概率的变化，两条曲线在 0.457 处相交', b,
                   f'图 5　横轴 <i>p</i> 是每个特征出现的概率。左边实线贴着底，挤在一起几乎不花代价；过了 {PX:.3f}，挤就不如不挤。')

# 图 6：5 个特征自己学出来的摆法
b = ''
for k, q in enumerate(RUN['pack']):
    cx = 82 + k * 158; P = Plane(cx, 116, 58, 1.24); b += P.b + text(cx, 22, [('p', 'i'), (f" = {fx(q['p'])}", '')], 'fg', 16, 'middle', 600)
    lost = []
    for i, a in enumerate(q['arrows']):
        if a['len'] < .2: lost.append(str(i + 1)); continue
        b += P.arrow((a['x'], a['y']), 'fg', 2.4); rr = 1 + 13 / 58 / a['len']
        tx, ty = P((a['x'] * rr, a['y'] * rr)); b += text(tx, ty + 5, str(i + 1), 'fg', 15, 'middle')
    b += text(cx, 220, ('放弃 ' + '、'.join(lost)) if lost else '五个都留下', 'muted', 15, 'middle')
figs['fig6'] = fig(480, 232, '5 个特征塞进 2 个数，出现概率从 1 降到 0.05 时训练出来的箭头', b,
                   '图 6　训练出来的箭头，数字是特征的编号。从左到右特征越来越少见：先是两支互相垂直，再是两对正反，最后是一个五边形。')

# 图 7：随便两个方向的点积
b = ''
for k, n in enumerate((2, 32, 1024)):
    base = 82 + k * 82; x0, x1 = 130, 460; XX = lambda t: x0 + (x1 - x0) * (t + 1) / 2
    ts = [-.999 + 1.998 * i / 400 for i in range(401)]; ds = [dens(n, t) for t in ts]; top = dens(n, 0) if n > 3 else dens(2, .95)
    pts = [(XX(t), base - 60 * min(d / top, 1.06)) for t, d in zip(ts, ds)]
    b += f'<polygon points="{XX(-.999):.1f},{base} ' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f' {XX(.999):.1f},{base}" style="fill:var(--line);stroke:var(--fg);stroke-width:1.8;opacity:.9"/>'
    b += line(x0, base, x1, base) + text(118, base - 26, f'{n} 维', 'fg', 16, 'end', 600) + text(118, base - 6, f'标准差 {1 / math.sqrt(n):.2f}', 'muted', 14, 'end')
for t in (-1, -.5, 0, .5, 1): b += line(XX(t), 246, XX(t), 252) + text(XX(t), 268, mn(fx(t)), 'muted', 14, 'middle')
figs['fig7'] = fig(480, 276, '2 维、32 维、1024 维里随便两个方向的点积分布', b,
                   '图 7　随便挑两支长度为 1 的箭头，点积落在哪里。2 维时什么值都常见，1024 维时几乎全挤在 0 附近，也就是差不多垂直。三条曲线各自缩放过高度，2 维的两端冲得太高，画的时候截平了。')

# 图 8：只看第 1 个数
x0, x1 = 60, 420; XX = lambda t: x0 + (x1 - x0) * (t + 1) / 2; y0 = 118
b = line(x0 - 24, y0, x1 + 24, y0, 'muted', 1.6)
groups = {}
for m in range(8):
    s = tuple((m >> i) & 1 for i in range(3)); groups.setdefault(round(store(s)[0], 6), []).append(s)
for v, ss in sorted(groups.items()):
    b += line(XX(v), y0 - 6, XX(v), y0 + 6, 'muted', 1.6) + dotp(XX(v), y0, 'fg', 5) + text(XX(v), y0 + 28, mn(fx(v)), 'fg', 16, 'middle', 600)
    for k, s in enumerate(sorted(ss, key=sum)):
        lab = {0: '都没来', 3: '三个都来'}.get(sum(s)) or ' + '.join(SHORT[i] for i in range(3) if s[i])
        if sum(s) == 1: lab = '只有' + NAME[s.index(1)]
        elif sum(s) == 2: lab = ' + '.join(SHORT[i] for i in range(3) if s[i])
        b += text(XX(v), y0 - 20 - 24 * k, lab, COL[s.index(1)] if sum(s) == 1 else 'fg', 15, 'middle')
b += text(240, 30, [('h', 'i'), (' 的第 1 个数，在 8 种情况下的值', '')], 'muted', 15, 'middle')
figs['fig8'] = fig(480, 158, '第一个数在八种情况下的取值', b, '图 8　同一个读数对应好几种情况。看到 −0.5，说不清来的是粮食还是汽车；看到 0，可能都没来，也可能三个都来了。')

# 图 9：只有点
P = Plane(240, 150, 130, 1.1); b = P.b
for q in RUN['points']: b += f'<circle cx="{P(q["h"])[0]:.1f}" cy="{P(q["h"])[1]:.1f}" r="2.6" {C("fg", .5)}/>'
figs['fig9'] = fig(480, 300, '600 个存下来的点，排成三条从原点出发的射线', b, '图 9　600 个存下来的向量，每个是一个点。没有标签，也没有箭头，但能看出三条从中心出发的线。')

# 图 10：两种拆法
b = ''
for k in range(2):
    cx = 176 + k * 240; P = Plane(cx, 176, 150, 0); u = 150
    b += line(cx - 112, 176, cx + 40, 176) + line(cx, 190, cx, 30)
    if k == 0:
        b += P.arrow((H0[0], 0), 'fg', 2.6) + P.arrow(H0, 'fg', 2.6, (H0[0], 0))
        b += text(P((H0[0] / 2, 0))[0], 196, '0.4', 'fg', 16, 'middle') + text(P(H0)[0] - 8, P((0, H0[1] / 2))[1] + 5, f3(H0[1]), 'fg', 16, 'end')
    else:
        b += P.arrow(H0, 'warn', 3) + text(P((H0[0] / 2, H0[1] / 2))[0] - 14, P((0, H0[1] / 2))[1] + 8, '0.8', 'warn', 16, 'end')
    b += P.dot(H0) + text(P(H0)[0], P(H0)[1] - 13, [('h', 'i')], 'fg', 16, 'middle', 600)
    b += text(cx - 40, 24, '沿坐标轴拆' if k == 0 else '沿「粮食」的方向拆', 'fg', 16, 'middle', 600)
    b += text(cx - 40, 224, f'两格，共 {f3(SUM_AX)}' if k == 0 else '一格，共 0.8', 'fg' if k == 0 else 'warn', 16, 'middle')
figs['fig10'] = fig(480, 236, '同一个点沿坐标轴拆要两格共 1.093，沿粮食方向拆只要一格 0.8', b,
                    '图 10　同一个点的两种拆法，都能一点不差地拼回去。左边走两条直角边，右边直接走斜边，斜边更短。')

# 图 11：2 → 4 → 2 的网络，标上走一遍的数
xi, xc, xo = 60, 240, 420; yi = [92, 188]; yc = [38, 104, 170, 236]; CC = ['accent', 'warn', 'ok', 'fg']
b = ''
for j in range(4):
    on = FR[j] > 0; col = CC[j] if on else 'line'
    for i in range(2): b += line(xi + 34, yi[i], xc - 56, yc[j], col, 2.4 if on else 1.2) + line(xc + 56, yc[j], xo - 34, yi[i], col, 2.4 if on else 1.2)
for i in range(2):
    b += box(xi - 34, yi[i] - 20, 68, 40, 'fg', 1.8) + text(xi, yi[i] + 6, mn(f2(HR[i])), 'fg', 16, 'middle')
    b += box(xo - 34, yi[i] - 20, 68, 40, 'fg', 1.8) + text(xo, yi[i] + 6, mn(f2(GR[i])), 'fg', 16, 'middle')
for j in range(4):
    on = FR[j] > 0
    b += box(xc - 56, yc[j] - 22, 112, 44, CC[j] if on else 'line', 2.6 if on else 1.4) + text(xc, yc[j] + 6, f'第 {j + 1} 格　{fx(FR[j])}' if not on else f'第 {j + 1} 格　{f2(FR[j])}', CC[j] if on else 'muted', 16, 'middle', 600 if on else None)
b += text(xi, 58, [('h', 'i')], 'fg', 18, 'middle', 600) + text(xo, 58, [('ĥ', 'i')], 'fg', 18, 'middle', 600)
b += text((xi + xc) / 2 - 8, 276, '编码', 'muted', 15, 'middle') + text((xo + xc) / 2 + 8, 276, '解码', 'muted', 15, 'middle')
figs['fig11'] = fig(480, 286, '稀疏自编码器：两个数进，四格中亮一格，两个数出', b,
                    '图 11　2 个数进来，变成 4 格，再拼回 2 个数。四格里只有第 2 格亮，亮的是 ' + f2(FR[1]) + '。')

# 图 12：手算一步
u = 300; ox, oy = 60, 204; P = lambda p: (ox + p[0] * u, oy - p[1] * u)
b = line(ox - 14, oy, ox + 1.12 * u, oy) + line(ox, oy + 14, ox, 30)
b += arrow(ox, oy, *P(D0), 'muted', 2.4, '6 5') + arrow(ox, oy, *P(D1), 'fg', 3)
b += dotp(*P(PT), 'accent', 6.5) + dotp(*P(G0), 'muted', 5) + arrow(*P(G0), P(PT)[0] - 4, P(PT)[1] - 7, 'accent', 2, '4 4')
b += text(P(PT)[0], oy + 24, [('h', 'i'), (' (0.8, 0)', '')], 'accent', 16, 'middle') + text(P(G0)[0] - 8, P(G0)[1] - 10, f'({f2(G0[0])}, {f2(G0[1])})', 'muted', 15, 'end')
b += text(P(D0)[0] + 8, P(D0)[1] - 2, '原来的箭头 30°', 'muted', 16) + text(P(D1)[0] + 8, P(D1)[1] + 2, f'挪一步 {DEG1:.1f}°', 'fg', 16, 'start', 600)
figs['fig12'] = fig(480, 236, '一支偏了 30 度的箭头被一个点往回拉，剩 14.5 度', b,
                    '图 12　灰虚线是原来的箭头，灰点是它能拼出的最好结果。蓝虚线从灰点指向真正的点，就是差的那一截；箭头朝这个方向挪，一步就从 30° 转到 14.5°。')

# 图 13：训练过程四张
b = ''
for k, q in enumerate(RUN['snaps']):
    cx = 62 + k * 119; P = Plane(cx, 100, 45, 1.05); b += P.b
    for r in RUN['points'][::4]: b += f'<circle cx="{P(r["h"])[0]:.1f}" cy="{P(r["h"])[1]:.1f}" r="1.5" {C("muted", .55)}/>'
    for j, c in enumerate(q['cells']): b += P.arrow(c['d'], 'fg', 2.2); tx, ty = P((c['d'][0] * 1.24, c['d'][1] * 1.24)); b += text(tx, ty + 5, str(j + 1), 'fg', 14, 'middle')
    b += text(cx, 22, '开始' if q['step'] == 0 else f"第 {q['step']} 步", 'fg', 15, 'middle', 600)
figs['fig13'] = fig(480, 166, '训练开始、第 20 步、第 100 步和训练结束时四支箭头的位置', b,
                    '图 13　四支箭头的位置，数字是第几格。灰点是数据（只画了四分之一）。第 1、2、3 支很快落到三条射线上，第 4 支没有射线可去，最后停在两条射线中间。')

# 图 14：不要求稀疏 / 要求稀疏
b = ''
for k, (q, title) in enumerate(((RUN['lams'][0], [('λ', 'i'), (' = 0：只求拼得准', '')]), (FIN, [('λ', 'i'), (' = 0.2：还要亮得少', '')]))):
    cx = 124 + k * 236; P = Plane(cx, 152, 90, 1.08); b += P.b + text(cx, 22, title, 'fg', 16, 'middle', 600)
    for i in range(3): b += line(*P((0, 0)), *P((U[i][0] * 1.08, U[i][1] * 1.08)), COL[i], 5, None, .4)
    for j, c in enumerate(q['cells']):
        b += P.arrow(c['d'], 'fg', 2.4); tx, ty = P((c['d'][0] * 1.2, c['d'][1] * 1.2)); b += text(tx, ty + 5, str(j + 1), 'fg', 15, 'middle')
    b += text(cx, 286, f"误差{'小于 0.0001' if q['err'] < 5e-5 else ' ' + format(q['err'], '.4f')}，平均亮 {q['lit']:.2f} 格", 'muted', 15, 'middle')
figs['fig14'] = fig(480, 298, '不加稀疏时学到两对正反箭头，加上稀疏后三支对准真方向', b,
                    '图 14　彩色粗线是真方向，黑箭头（深色模式下是白箭头）是学到的。左边拼得分毫不差，却没有一支对准；右边前三支都对上了。')

# 图 15：按住一个特征
P = Plane(96, 152, 80, 1.0)
b = line(16, 152, 226, 152) + line(96, 172, 96, 42)
b += P.arrow(SH, 'warn', 3) + P.arrow(TH, 'fg', 3) + P.arrow(TH, 'accent', 2.4, SH, '6 4')
b += text(P(SH)[0] - 6, P(SH)[1] - 10, [('h', 'i')], 'warn', 17, 'middle', 600) + text(P(TH)[0] + 4, P(TH)[1] - 10, [('h′', 'i')], 'fg', 17, 'middle', 600)
b += text((P(SH)[0] + P(TH)[0]) / 2, P(SH)[1] - 10, [('+ 2', ''), ('u', 'i'), ('机', 'sub')], 'accent', 16, 'middle')
b += text(312, 34, '原来', 'muted', 15, 'middle') + text(424, 34, '按住「手机」', 'muted', 15, 'middle')
for k, (w, i) in enumerate(WORDS):
    y = 50 + k * 44; b += text(276, y + 19, w, COL[i], 16, 'end', 600)
    for x0, p in ((286, SP[i]), (392, TP[i])):
        wv = 36 * p; b += rect(x0, y, wv, 26, COL[i]) + text(x0 + wv + 5, y + 19, pc(p), COL[i], 15)
figs['fig15'] = fig(480, 186, '给粮食的向量加上两份手机方向，下一个词从熬粥变成充电', b,
                    '图 15　左：在 <i>h</i> 上加两份「手机」的方向，得到 <i>h</i>′。右：下一个词的概率，最高的从「熬粥」换成了「充电」。')

# ———— 输出 ————
TOY = {'pack': {'n': 5, 'seed': ARGS['pack']['seed']}, 'data': ARGS['data'], 'sae': {k: ARGS['sae'][k] for k in ('M', 'seed', 'lam')}, 'words': [[w, i] for w, i in WORDS], 'kap': KAP, 'alpha': ALPHA}
slim = dict(RUN); slim.pop('points')
(HERE / 'toy.json').write_text(json.dumps({'args': TOY, 'run': slim, 'numbers': N}, ensure_ascii=False, indent=1))
LAB = ROOT / f'public/labs/{SLUG}/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(TOY, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), used ^ set(figs)
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / f'src/content/blog/{SLUG}.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if not k.endswith('table')}, ensure_ascii=False)); print(N['celltable']); print(N['lamtable'])
