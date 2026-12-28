"""MoE 一讲的贯穿算例：文章分镜图、文中数字与实验 00 / 01 / 02 / 04 / 06 共用这组数。
运行：python3 labs-src/mixture-of-experts/toy.py
  → 生成 src/content/blog/mixture-of-experts.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/mixture-of-experts/toy.json，并写进实验页 public/labs/mixture-of-experts/index.html 里 /*TOY*/…/*END*/ 之间
四个 token 的 x 来自注意力一讲（labs-src/attention-qkv/toy.json），路由器和专家的矩阵是本讲手工选的示意值。
"""
import math, json, pathlib, random, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 算例：4 个 token、4 个专家、每个 token 选 2 个 ————
ATT = json.loads((ROOT / 'labs-src/attention-qkv/toy.json').read_text(encoding='utf-8'))
T = ATT['tokens']; X = {t: tuple(ATT['x'][t]) for t in T}
assert X == {'粮油': (0, 1), '店': (.4, .2), '买了': (.2, 0), '小米': (.5, .5)}, X
E, K, D = 4, 2, 2
WG = ((3, 1), (0, 2), (2, -1), (1, -2))                       # 路由器：每个专家一行
UP = (((1, 1), (1, -2)), ((2, 0), (0, 1)), ((1, 0), (0, -1)), ((0, 1), (-1, 1)))
DN = (((1, 0), (.2, 1)), ((.2, 0), (.6, .8)), ((.5, 0), (0, .5)), ((0, .5), (.3, 0)))
mv = lambda W, x: tuple(sum(a * b for a, b in zip(r, x)) for r in W)
def softmax(z):
    e = [math.exp(v) for v in z]; s = sum(e); return e, s, [v / s for v in e]
def top(z, k=K): return sorted(range(len(z)), key=lambda i: -z[i])[:k]
def expert(i, x):
    h = mv(UP[i], x); a = tuple(max(0, v) for v in h); return h, a, mv(DN[i], a)
S = {t: [round(v, 10) for v in mv(WG, X[t])] for t in T}
SEL = {t: top(S[t]) for t in T}
P = {t: softmax(S[t])[2] for t in T}
def load(sel): return [sum(i in sel[t] for t in T) for i in range(E)]
LOAD0 = load(SEL); TOT = len(T) * K; AVG = TOT / E
assert LOAD0 == [4, 2, 2, 0]
XM = '小米'; s = S[XM]; assert SEL[XM] == [0, 1]
ex2, sum2, g = softmax([s[0], s[1]])
ex4, sum4, p4 = softmax(s)
H1, A1, O1 = expert(0, X[XM]); H2, A2, O2 = expert(1, X[XM])
Y = tuple(g[0] * a + g[1] * b for a, b in zip(O1, O2)); XY = tuple(a + b for a, b in zip(X[XM], Y))
PAR_EX = 8; PAR_R = E * D; PAR_TOT = E * PAR_EX + PAR_R; PAR_ACT = K * PAR_EX + PAR_R

# 辅助损失
F = [v / TOT for v in LOAD0]; PM = [sum(P[t][i] for t in T) / len(T) for i in range(E)]
FP = [a * b for a, b in zip(F, PM)]; AUX = E * sum(FP)
# 偏置调节
GAMMA = .25; b = [0.0] * E; STEPS = [dict(b=b[:], load=LOAD0, sel=SEL)]
while STEPS[-1]['load'] != [2, 2, 2, 2]:
    L = STEPS[-1]['load']; b = [v - GAMMA if l > AVG else v + GAMMA if l < AVG else v for v, l in zip(b, L)]
    sel = {t: top([a + c for a, c in zip(S[t], b)]) for t in T}; STEPS.append(dict(b=b[:], load=load(sel), sel=sel)); assert len(STEPS) < 9
assert [q['load'] for q in STEPS] == [[4, 2, 2, 0], [3, 2, 2, 1], [3, 2, 2, 1], [3, 2, 1, 2], [2, 2, 2, 2]]
assert STEPS[-1]['b'] == [-1, 0, .25, .75]
SEL1 = STEPS[-1]['sel']
# 容量：按 token 在句子里的先后，先到先得
def cap(sel, cf):
    C = math.floor(cf * AVG); box = [[] for _ in range(E)]; drop = [[] for _ in range(E)]
    for t in T:
        for i in sorted(sel[t]): (box if len(box[i]) < C else drop)[i].append(t)
    used = sum(map(len, box)); nd = sum(map(len, drop)); return dict(C=C, box=box, drop=drop, used=used, nd=nd, slots=E * C, empty=E * C - used)
CAP = {c: cap(SEL, c) for c in (1, 1.5, 2)}; CAPB = cap(SEL1, 1)
assert CAP[1]['drop'][0] == ['买了', '小米'] and CAPB['nd'] == 0 and CAPB['empty'] == 0
YD = tuple(g[1] * v for v in O2)                              # 小米丢掉专家 1 之后
union = lambda e, k, B: e * (1 - ((e - k) / e) ** B)

# ———— 真实模型：全部由官方 config 逐项乘出来 ————
def dense_layer(d, h, hkv, dh, ff): return d * h * dh + 2 * d * hkv * dh + h * dh * d, 3 * d * ff
L8_ATT, L8_MLP = dense_layer(4096, 32, 8, 128, 14336); L8 = 32 * (L8_ATT + L8_MLP + 2 * 4096) + 2 * 128256 * 4096 + 4096
assert L8 == 8_030_261_248                                    # Hugging Face safetensors 元数据
L8x8 = L8 + 7 * 32 * L8_MLP
# Mixtral 8x7B：config.json（d 4096、32 层、32 头 8 KV 头、专家中间维 14336、8 选 2、词表 32000）
MX = dict(L=32, d=4096, ff=14336, E=8, k=2, S=0); MX['ex'] = 3 * MX['d'] * MX['ff']
MX['att'] = 32 * L8_ATT; MX['emb'] = 2 * 32000 * 4096; MX['router'] = 32 * 8 * 4096; MX['norm'] = 65 * 4096
MX['rest'] = MX['att'] + MX['emb'] + MX['router'] + MX['norm']; MX['routed'] = 32 * 8 * MX['ex']
MX['total'] = MX['rest'] + MX['routed']; MX['active'] = MX['rest'] + 32 * 2 * MX['ex']
assert MX['ex'] == L8_MLP and MX['total'] == 46_702_792_704   # 与 Hugging Face safetensors 元数据逐个相等
MISTRAL7 = 32 * (L8_ATT + L8_MLP + 2 * 4096) + 2 * 32000 * 4096 + 4096
# DeepSeek-V3：config.json（61 层，前 3 层稠密；MLA：q 1536、kv 512、头 128、qk 128+64、v 128）
d = 7168; mla = d * 1536 + 1536 + 1536 * 128 * 192 + d * 576 + 512 + 512 * 128 * 256 + 128 * 128 * d
V3 = dict(L=58, d=d, ff=2048, E=256, k=8, S=1, ex=3 * d * 2048); V3['att'] = 61 * mla; V3['dense'] = 3 * 3 * d * 18432
V3['emb'] = 2 * 129280 * d; V3['router'] = 58 * 256 * d; V3['norm'] = 61 * 2 * d + d
V3['rest'] = sum(V3[k] for k in ('att', 'dense', 'emb', 'router', 'norm'))
V3['total'] = V3['rest'] + 58 * 257 * V3['ex']; V3['active'] = V3['total'] - 58 * 248 * V3['ex']; V3['active_noemb'] = V3['active'] - 129280 * d
assert round(V3['total'] / 1e9) == 671 and f"{V3['active_noemb'] / 1e9:.1f}" == '36.6'   # README_WEIGHTS.md：671B / 36.6B
# DeepSeek-V4-Flash：专家部分按 config.json；其余部分是官方权重文件头里主模型张量逐个相加（v4flash_headers.py）
V4 = dict(L=43, d=4096, ff=2048, E=256, k=6, S=1, ex=3 * 4096 * 2048); V4['other'] = 5_120_558_679; V4['emb'] = 2 * 129280 * 4096; V4['router'] = 43 * 256 * 4096 + 40 * 256
V4['rest'] = V4['other'] + V4['emb'] + V4['router']; V4['total'] = V4['rest'] + 43 * 257 * V4['ex']; V4['active'] = V4['total'] - 43 * 250 * V4['ex']; V4['active_noemb'] = V4['active'] - 129280 * 4096
assert round(V4['total'] / 1e9) == 284 and round(V4['active_noemb'] / 1e9) == 13
BW = 3.35e12                                                  # H100 SXM，和推理服务那一讲同一张卡
def mxread(B): u = union(8, 2, B); return u, MX['rest'] + 32 * u * MX['ex']   # FP8：1 个参数 1 字节

# ———— SVG 小工具（和注意力一讲同一套画法） ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def arrow(x1, y1, x2, y2, col, w=2.5, dash=None):
    ang = math.atan2(y2 - y1, x2 - x1); L = 11; a = .42; bx, by = x2 - L * math.cos(ang), y2 - L * math.sin(ang)
    q1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); q2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{q1[0]:.1f} {q1[1]:.1f} L{q2[0]:.1f} {q2[1]:.1f} z" {C(col)}/>')
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight=\"{weight}\"" if weight else ""} {C(col)}>{s}</text>'
it = lambda v, sub='': f'<tspan font-style="italic">{v}</tspan>' + (f'<tspan font-size="12" dy="4">{sub}</tspan><tspan dy="-4">&#8203;</tspan>' if sub else '')
def rect(x, y, w, h, fill=None, stroke=None, rx=5, sw=1.5, dash=None, op=None):
    st = f'fill:{"var(--"+fill+")" if fill else "none"}' + (f';fill-opacity:{op}' if op else '') + (f';stroke:var(--{stroke});stroke-width:{sw}' if stroke else '') + (f';stroke-dasharray:{dash}' if dash else '')
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{st}"/>'
def box(x, y, w, h, s, col='fg', stroke='line', fill=None, dash=None, op=None, weight=None):
    return rect(x, y, w, h, fill, stroke, dash=dash, op=op) + text(x + w / 2, y + h / 2 + 6, s, col, anchor='middle', weight=weight)
def fig(h, label, body, cap, w=480):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
def f2(v, n=2):
    t = f'{v + 0:.{n}f}'
    if float(t) == 0: t = t.lstrip('-')
    return t.replace('-', '−')
f1 = lambda v: f2(v, 1)
def vec(v, n=1): return '(' + ', '.join(f2(a, n) for a in v) + ')'
figs = {}; EX = ['专家 1', '专家 2', '专家 3', '专家 4']

# 图 1：一个 MLP → 四个专家加一个路由器
b_ = text(10, 45, '稠密', 'muted') + text(82, 45, it('x'), 'fg', anchor='middle') + arrow(96, 40, 186, 40, 'accent') + box(190, 18, 120, 44, 'MLP', 'accent', 'accent', 'accent', op=.12, weight=600) + arrow(314, 40, 436, 40, 'accent') + text(450, 45, it('y'), 'fg', anchor='middle')
b_ += text(10, 187, 'MoE', 'muted') + text(82, 187, it('x'), 'fg', anchor='middle') + arrow(94, 182, 116, 182, 'fg', 2) + box(120, 160, 72, 44, '路由器', 'fg', 'fg')
for i, y in enumerate((96, 142, 188, 234)):
    on = i < 2; cy = y + 18
    b_ += (arrow(194, 182, 246, cy, 'accent') if on else line(194, 182, 246, cy, 'line', 1.5, '4 4'))
    b_ += box(250, y, 96, 36, EX[i], 'accent' if on else 'muted', 'accent' if on else 'line', 'accent' if on else None, op=.12 if on else None, weight=600 if on else None, dash=None if on else '4 4')
    if on: b_ += arrow(350, cy, 397, 182 - (10 if i == 0 else 5), 'accent')
b_ += f'<circle cx="410" cy="182" r="13" {S_("fg", 1.5)}/>' + text(410, 188, '+', 'fg', 18, 'middle') + arrow(425, 182, 446, 182, 'fg', 2) + text(460, 187, it('y'), 'fg', anchor='middle')
figs['fig1'] = fig(284, '稠密模型的一个 MLP，换成一个路由器加四个专家，每个 token 只走其中两个', b_, '图 1　上：稠密模型，每个 token 都走同一个 MLP。下：MoE，路由器给这个 token 挑了 2 个专家（蓝色），虚线的专家这次不用算。')

# 图 2：小米的四个分数；图 3：取前 2 名、分份额
def scorebars(x0, unit, hi=None, w=22, gap=44, y0=44):
    o = line(x0, y0 - 8, x0, y0 + 4 * gap - 14, 'line')
    for i, v in enumerate(s):
        y = y0 + i * gap; col = 'muted' if hi is None else ('accent' if i in hi else 'line'); tc = 'fg' if hi is None else ('accent' if i in hi else 'muted')
        x = x0 if v >= 0 else x0 + v * unit; o += f'<rect x="{x:.1f}" y="{y}" width="{abs(v)*unit:.1f}" height="{w}" rx="3" {C(col)}/>'
        o += text(x0 + max(v, 0) * unit + 8, y + 17, f1(v), tc, weight=600 if hi and i in hi else None)
    return o
b_ = text(150, 24, '「小米」的分数 ' + it('s'), 'muted') + ''.join(text(72, 61 + i * 44, EX[i], 'fg', anchor='end') for i in range(E)) + scorebars(150, 125)
figs['fig2'] = fig(216, '小米对四个专家的分数', b_, '图 2　路由器给出的四个分数：专家 1 最高，专家 4 是负的。')
b_ = text(100, 24, '分数 ' + it('s'), 'muted') + ''.join(text(66, 61 + i * 44, EX[i], 'accent' if i < 2 else 'muted', anchor='end') for i in range(E)) + scorebars(110, 58, (0, 1))
b_ += text(300, 24, '份额 ' + it('g'), 'muted') + line(300, 36, 300, 206, 'line')
for i in range(E):
    y = 44 + i * 44
    if i < 2: b_ += arrow(262, y + 11, 290, y + 11, 'accent', 2) + f'<rect x="300" y="{y}" width="{g[i]*150:.1f}" height="22" rx="3" {C("accent")}/>' + text(300 + g[i] * 150 + 8, y + 17, f2(g[i], 3), 'accent', weight=600)
    else: b_ += text(308, y + 17, '不参与', 'muted')
figs['fig3'] = fig(216, '取分数最高的两个专家，在它们之间做 softmax 得到份额', b_, '图 3　左边四个分数里只留最大的两个（蓝色），右边是在这两个之间做 softmax 得到的份额，加起来是 1。')

# 图 4：两个专家各算各的
b_ = ''
for r, (i, h, a, o) in enumerate(((0, H1, A1, O1), (1, H2, A2, O2))):
    y = 40 + r * 96; b_ += text(8, y - 12, EX[i], 'accent', weight=600)
    xs = (8, 132, 262, 386); ws = (84, 90, 84, 86); tx = (vec(X[XM]), vec(h), vec(a), vec(o))
    for j in range(4): b_ += box(xs[j], y, ws[j], 36, tx[j], 'accent' if j == 3 else 'fg', 'accent' if j == 3 else 'line', 'accent' if j == 3 else None, op=.12 if j == 3 else None)
    for j, lab in enumerate((it('W', 'up'), 'ReLU', it('W', 'down'))):
        x1, x2 = xs[j] + ws[j] + 2, xs[j + 1] - 2; b_ += arrow(x1, y + 18, x2, y + 18, 'accent', 2) + text((x1 + x2) / 2, y - 10, lab, 'muted', 14, 'middle')
for r, i in enumerate((2, 3)): b_ += box(8 + r * 238, 212, 226, 36, EX[i] + '：不用算', 'muted', 'line', dash='4 4')
figs['fig4'] = fig(256, '专家 1 和专家 2 各自把小米的向量算一遍，专家 3 和 4 不动', b_, '图 4　每一行从左到右是一个专家的完整计算，最右边是它的输出。看专家 1 的第三格：−0.5 被 ReLU 变成了 0。')

# 图 5：按份额缩短，首尾相接
ox, oy, u = 60, 240, 200
b_ = arrow(ox, oy, 462, oy, 'line', 1.5) + arrow(ox, oy, ox, 14, 'line', 1.5) + text(462, oy + 22, '像手机', 'muted', anchor='end') + text(ox + 8, 22, '像粮食', 'muted')
pt = lambda v: (ox + v[0] * u, oy - v[1] * u)
q1 = tuple(g[0] * v for v in O1); e1, e2, c1, cy_ = pt(O1), pt(O2), pt(q1), pt(Y)
for i, e in ((0, e1), (1, e2)): b_ += line(ox, oy, *e, 'line', 1.5, '4 4') + f'<circle cx="{e[0]:.1f}" cy="{e[1]:.1f}" r="4" {C("muted")}/>'
b_ += text(e1[0] + 8, e1[1] + 20, '专家 1 ' + vec(O1), 'muted') + text(e2[0] + 10, e2[1] + 8, '专家 2 ' + vec(O2), 'muted')
figs5_h = 268
b_ += arrow(ox, oy, *c1, 'accent', 3) + arrow(*c1, *cy_, 'accent', 3) + arrow(ox, oy, *cy_, 'fg', 3.5)
b_ += text((ox + c1[0]) / 2 + 20, oy + 21, '×' + f2(g[0], 3), 'accent', anchor='middle') + text((c1[0] + cy_[0]) / 2 + 14, (c1[1] + cy_[1]) / 2 + 6, '×' + f2(g[1], 3), 'accent')
b_ += text(cy_[0] + 10, cy_[1] - 4, it('y') + ' ' + vec(Y, 3), 'fg', weight=600)
figs['fig5'] = fig(figs5_h, '两个专家的输出按份额缩短后首尾相接，得到 y', b_, '图 5　灰色虚线是两个专家各自的输出，蓝色是按份额缩短之后的，首尾相接；黑色（深色模式下是白色）的 <i>y</i> 就是这一层 MoE 的输出。')

# 图 6：每个小方块是一个参数
q = 22; pit = 25; b_ = ''
def grid(x, y, rows, cols, col, op=None): return ''.join(rect(x + c * pit, y + r * pit, q, q, col, None, 3, op=op) for r in range(rows) for c in range(cols))
b_ += text(38, 24, '路由器', 'fg', anchor='middle') + grid(14, 38, 4, 2, 'accent') + text(38, 172, '8 个', 'accent', anchor='middle', weight=600)
for i in range(E):
    x = 112 + i * 94; on = i < 2; c = 'accent' if on else 'line'
    b_ += text(x + 24, 24, EX[i], 'accent' if on else 'muted', anchor='middle', weight=600 if on else None) + grid(x, 38, 2, 2, c) + grid(x, 98, 2, 2, c) + text(x + 24, 172, '8 个', 'accent' if on else 'muted', anchor='middle', weight=600 if on else None)
figs['fig6'] = fig(184, '路由器 8 个参数、每个专家 8 个参数，小米只用到其中 24 个', b_, f'图 6　每个小方块是一个参数，一共 {PAR_TOT} 个。蓝色是「小米」用到的 {PAR_ACT} 个：路由器全部，加上专家 1 和专家 2。每个专家的上面四块是 <i>W</i><sub>up</sub>，下面四块是 <i>W</i><sub>down</sub>。')

# 图 7：四个 token 各挑各的
def heat(sel, sc, y0=40, rh=36):
    o = ''.join(text(134 + i * 92, 24, EX[i], 'muted', anchor='middle') for i in range(E))
    for r, t in enumerate(T):
        y = y0 + r * rh; o += text(70, y + 22, t, 'fg', anchor='end')
        for i in range(E):
            on = i in sel[t]; o += rect(90 + i * 92, y, 88, rh - 4, 'accent' if on else 'line', None, 4, op=None if on else .45) + text(134 + i * 92, y + 22, f1(sc[t][i]), 'bg' if on else 'muted', anchor='middle', weight=600 if on else None)
    return o
b_ = heat(SEL, S) + text(70, 208, '负载', 'fg', anchor='end', weight=600)
for i, n in enumerate(LOAD0): b_ += text(134 + i * 92, 208, f'{n} 个', 'warn' if n > AVG else 'muted' if n == 0 else 'fg', anchor='middle', weight=600)
figs['fig7'] = fig(222, '四个 token 对四个专家的分数，每行最高的两个被选中，最下面一行是每个专家的负载', b_, '图 7　每行一个 token，格子里是分数，蓝色是这一行最大的两个。竖着数蓝格子，就是每个专家的负载：专家 1 有 4 个，专家 4 一个也没有。')

# 图 8：偏置一步步把负载调平
b_ = ''; base = 150; uh = 26
for j, st in enumerate(STEPS):
    x0 = 8 + j * 95; b_ += text(x0 + 41, 24, '开始' if j == 0 else f'第 {j} 步', 'fg', anchor='middle') + line(x0, base - AVG * uh, x0 + 82, base - AVG * uh, 'muted', 1.5, '4 3')
    for i, n in enumerate(st['load']):
        x = x0 + 3 + i * 20; col = 'warn' if n > AVG else 'accent' if n else 'line'
        b_ += rect(x, base - max(n * uh, 2), 16, max(n * uh, 2), col, None, 3) + text(x + 8, base - n * uh - 5, n, 'warn' if n > AVG else 'muted', 14, 'middle') + text(x + 8, base + 18, i + 1, 'muted', 14, 'middle')
b_ += text(240, 194, '横轴：专家编号　虚线：平均负载 2', 'muted', 14, 'middle')
figs['fig8'] = fig(204, '每一步按负载调一次偏置，四步之后四个专家的负载都是 2', b_, '图 8　柱子是每个专家的负载，橙色表示超过平均。每一步把超过平均的减 0.25、低于平均的加 0.25，四步之后全部落在虚线上。')

# 图 9：容量的格子
def slots(x0, c, title, rows=4):
    cw = 36; h = 28; yb = 172; o = text(x0 + 2 * cw, 24, title, 'fg', anchor='middle')
    for i in range(E):
        x = x0 + i * cw + 1; col = c['box'][i] + c['drop'][i]
        for r in range(max(c['C'], len(col))):
            y = yb - (r + 1) * h
            if r < len(c['box'][i]): o += rect(x, y + 1, cw - 2, h - 2, 'accent', None, 3) + text(x + cw / 2 - 1, y + 19, col[r], 'bg', 14, 'middle')
            elif r < len(col): o += rect(x, y + 1, cw - 2, h - 2, None, 'warn', 3) + text(x + cw / 2 - 1, y + 19, col[r], 'warn', 14, 'middle')
            else: o += rect(x, y + 1, cw - 2, h - 2, None, 'line', 3, dash='4 3')
        o += text(x + cw / 2 - 1, yb + 20, i + 1, 'muted', 14, 'middle')
    o += line(x0 - 3, yb - c['C'] * h - .5, x0 + E * cw + 3, yb - c['C'] * h - .5, 'fg', 1.8, '6 4')
    return o + text(x0 + 2 * cw, yb + 46, f"丢 {c['nd']}，空 {c['empty']}", 'warn' if c['nd'] else 'fg', anchor='middle', weight=600)
b_ = slots(6, CAP[1], '容量 2') + slots(168, CAP[2], '容量 4') + slots(330, CAPB, '调平后，容量 2')
figs['fig9'] = fig(230, '容量为 2 时丢两次，容量为 4 时空一半，负载调平之后容量 2 正好放满', b_, '图 9　每一列是一个专家，虚线是容量。蓝格子是收下的 token，橙框是放不下、被丢掉的，灰虚框是空着的位置。')

# 图 10：总参数与激活参数
b_ = ''; sc = 300 / 671.0
for r, (nm, m) in enumerate((('Mixtral 8x7B', MX), ('DeepSeek-V3', V3), ('DeepSeek-V4-Flash', V4))):
    y = 34 + r * 72; tw = m['total'] / 1e9 * sc; aw = m['active'] / 1e9 * sc
    b_ += text(10, y - 8, nm, 'fg', weight=600) + rect(10, y, tw, 28, 'line', None, 3) + rect(10, y, aw, 28, 'accent', None, 3)
    lab = f"总 {m['total']/1e9:.{1 if m is MX else 0}f}B，激活 <tspan style=\"fill:var(--accent)\" font-weight=\"600\">{m['active']/1e9:.1f}B</tspan>"
    b_ += text(10 + tw + 10, y + 20, lab, 'fg')
figs['fig10'] = fig(222, '三个 MoE 模型的总参数与激活参数，按同一比例尺', b_, '图 10　三个模型按同一把尺子画：整条是总参数，左端蓝色是激活参数。总参数最多差 14 倍，激活参数只差不到 3 倍。')

# 图 11：256 个专家，1 个 token 与 64 个 token
want = round(union(256, 8, 64))
for seed in range(999):
    r_ = random.Random(seed); picks = [r_.sample(range(256), 8) for _ in range(64)]
    if len(set().union(*picks)) == want: break
b_ = ''
for x0, on, t1, t2 in ((14, set(picks[0]), '1 个 token', '用到 8 个'), (264, set().union(*picks), '64 个 token', f'用到 {want} 个')):
    b_ += text(x0, 22, t1, 'fg', weight=600) + text(x0 + 202, 22, t2, 'accent', anchor='end', weight=600)
    b_ += ''.join(rect(x0 + (i % 16) * 12.7, 34 + (i // 16) * 12.7, 11, 11, 'accent' if i in on else 'line', None, 2) for i in range(256))
    b_ += rect(x0, 250, 16, 16, 'ok', None, 3) + text(x0 + 24, 264, '共享专家，都要用', 'ok')
figs['fig11'] = fig(276, 'DeepSeek-V3 一层的 256 个路由专家，一个 token 用 8 个，64 个 token 合起来用 222 个', b_, '图 11　DeepSeek-V3 的一层：每个小方块是一个路由专家，蓝色是被用到的。左边只有 1 个 token，右边是 64 个 token 各选 8 个，合起来几乎全亮（按均匀随机选抽样一次）。')

# 图 12：Mixtral 每一步要读多少权重
b_ = ''; x0, xw, y0, uy = 58, 372, 206, 3.5; LX = lambda B: x0 + math.log2(B) / 6 * xw; LY = lambda gb: y0 - gb * uy
for v in (0, 20, 40): b_ += line(x0, LY(v), x0 + xw + 10, LY(v), 'line') + text(x0 - 8, LY(v) + 5, v, 'muted', anchor='end')
b_ += text(10, 22, 'GB', 'muted') + ''.join(text(LX(B), 230, B, 'muted', anchor='middle') for B in (1, 2, 4, 8, 16, 32, 64))
b_ += text(x0 + xw / 2, 254, 'batch（同时生成的 token 数）', 'muted', anchor='middle')
pts = ' '.join(f'{LX(2**(k/10)):.1f},{LY(mxread(2**(k/10))[1]/1e9):.1f}' for k in range(61)); da = MX['active'] / 1e9
b_ += f'<polyline points="{pts}" {S_("accent", 3)}/>' + line(LX(1), LY(da), LX(64), LY(da), 'muted', 2.5)
for B in (1, 2, 8, 64): b_ += f'<circle cx="{LX(B):.1f}" cy="{LY(mxread(B)[1]/1e9):.1f}" r="5" {C("accent")}/>'
b_ += text(LX(64), LY(MX['total'] / 1e9) - 12, 'Mixtral 8x7B：46.7 GB', 'accent', anchor='end', weight=600) + text(LX(64), LY(da) + 22, '12.9B 的稠密模型：一直是 12.9 GB', 'muted', anchor='end')
figs['fig12'] = fig(264, '每一步要读的权重随 batch 变化：稠密模型不变，Mixtral 从 12.9 GB 涨到 46.7 GB', b_, '图 12　每一步要从显存读多少权重（FP8）。灰线是激活参数相同的稠密模型，batch 多大都读那么多；蓝线是 Mixtral，batch 到 8 左右就几乎要读全部专家。')

# 图 13：两张卡，一层要等最慢的那张
CARD0 = dict(A=[0, 1], B=[2, 3]); b_ = ''
def cards(y, title, rows, note):
    m = max(len(r) for r in rows); o = text(8, y, title, 'fg', weight=600) + text(472, y, note, 'warn' if m > 4 else 'fg', anchor='end', weight=600)
    for j, r in enumerate(rows):
        yy = y + 10 + j * 32; o += text(50, yy + 19, '卡 ' + 'AB'[j], 'muted', anchor='end')
        for k_, e in enumerate(r): o += rect(62 + k_ * 58, yy, 54, 26, 'warn' if k_ >= 4 else 'accent', None, 3) + text(62 + k_ * 58 + 27, yy + 19, f'专家 {e}', 'bg', 14, 'middle')
    return o + line(62 + m * 58, y + 6, 62 + m * 58, y + 74, 'fg', 1.8, '4 3')
L0, L1 = STEPS[0]['load'], STEPS[-1]['load']; rep = lambda l, es: [e + 1 for e in es for _ in range(l[e])]
b_ += cards(20, '调平前', [rep(L0, (0, 1)), rep(L0, (2, 3))], '要等 6 份') + cards(120, '用偏置调平后', [rep(L1, (0, 1)), rep(L1, (2, 3))], '要等 4 份') + cards(220, '不调偏置，专家 1 两张卡各放一份', [[1, 1, 2, 2], [1, 1, 3, 3]], '要等 4 份')
figs['fig13'] = fig(300, '两张卡分着放四个专家时，每张卡要算几份，一层要等最慢的那张卡', b_, '图 13　卡 A 放专家 1、2，卡 B 放专家 3、4，第三组里专家 1 两张卡都有。每个方块是一份「一个 token 过一个专家」的计算，橙色是超出平均 4 份的部分。竖虚线是这一层算完的时刻，由排得最长的那张卡决定。')

# ———— 文中的数字 ————
B9 = lambda v, n=1: f'{v/1e9:.{n}f}'; cm = lambda v: f'{v:,}'.replace(',', '{,}')
def ms(bytes_): return bytes_ / BW * 1e3
n = dict(l8att=cm(L8_ATT), l8mlp=cm(L8_MLP), l8share=f'{L8_MLP/(L8_ATT+L8_MLP)*100:.1f}\\%', l8x8=B9(L8x8), l8x8gb=B9(2 * L8x8), l8ms=f2(ms(2 * L8)), l8x8ms=f2(ms(2 * L8x8), 1), l8x=f'{L8x8/L8:.1f}',
    e0=f'{ex2[0]:.3f}', e1=f'{ex2[1]:.3f}', e2=f'{ex4[2]:.3f}', e3=f'{ex4[3]:.3f}', sum2=f'{sum2:.3f}', sum4=f'{sum4:.3f}', g1=f2(g[0], 3), g2=f2(g[1], 3), p1=f2(p4[0], 3), p2=f2(p4[1], 3), p12=f2(round(p4[0], 3) + round(p4[1], 3), 3),
    y1=f2(Y[0], 3), y2=f2(Y[1], 3), xy1=f2(XY[0], 3), xy2=f2(XY[1], 3), partot=PAR_TOT, paract=PAR_ACT,
    aux=f2(AUX, 2), auxa=f2(AUX * .01, 4), yd1=f2(YD[0], 3), yd2=f2(YD[1], 3),
    mxex=cm(MX['ex']), mxrouted=B9(MX['routed'], 3), mxatt=B9(MX['att'], 4), mxemb=B9(MX['emb'], 4), mxrn=B9(MX['router'] + MX['norm'], 4), mxrest4=B9(MX['rest'], 4), mxrest=B9(MX['rest'], 3), mxtot=B9(MX['total']), mxtot3=B9(MX['total'], 3), mxact=B9(MX['active']), mxact3=B9(MX['active'], 3), mxactex=B9(64 * MX['ex'], 3), mx1=B9(MX['rest'] + 32 * MX['ex'], 3), mis7=B9(MISTRAL7, 2),
    v3ex=cm(V3['ex']), v3tot=B9(V3['total']), v3off=B9(58 * 248 * V3['ex'], 3), v3tot2=B9(V3['total'], 3), v3act2=B9(V3['active'], 3), v3act=B9(V3['active']), v3emb=B9(129280 * 7168, 3), v3actn=f"{float(B9(V3['active'], 3)) - float(B9(129280 * 7168, 3)):.3f}", v3ex2=B9(58 * 257 * V3['ex'], 3), v3rest=B9(V3['rest'], 3),
    v4tot=B9(V4['total']), v4act=B9(V4['active']), v4actn=B9(V4['active_noemb']), v4emb=B9(129280 * 4096),
    comb8=math.comb(8, 2), comb32=f'{math.comb(32, 8)/1e4:.0f}', comb256=f'{math.comb(256, 8)/1e14:.1f}', v3cards=math.ceil(V3['total'] / 80e9), v3u64=f'{union(256, 8, 64):.0f}', v3per=f'{512/union(256, 8, 64):.1f}',
    ratio=f"{MX['total']/MX['active']:.1f}", knee=cm(int(round(295 * 46.7 / 12.9, -1))))
for j in (1, 3, 4): n[f'dian{j}'] = '、'.join(f'{a + c:.2f}'.rstrip('0').rstrip('.') for a, c in zip(S['店'], STEPS[j]['b']))   # 「店」加上偏置后的四个数
for i in range(E): n[f'P{i+1}'] = f2(PM[i], 3); n[f'fp{i+1}'] = f2(F[i] * float(f2(PM[i], 3)) + 1e-9, 4)
for t, k in zip(T, 'abcd'):
    for i in range(E): n[f'p{k}{i+1}'] = f2(P[t][i], 3)
for B in (1, 2, 8, 64):
    u_, by = mxread(B); n[f'u{B}'] = f'{u_:.1f}'; n[f'gb{B}'] = B9(by, 2); n[f'ms{B}'] = f2(ms(by))
e_ = [math.exp(.6), 1.0]; n['sh3'] = f2(e_[0] / sum(e_), 3); n['sh4'] = f2(e_[1] / sum(e_), 3)
n['sumfp'] = f2(sum(float(n[f'fp{i+1}']) for i in range(E)), 4); assert f2(4 * float(n['sumfp']), 2) == n['aux']

toy = dict(tokens=T, x=[X[t] for t in T], WG=WG, UP=UP, DN=DN, k=K, gamma=GAMMA, load0=LOAD0, bias=STEPS[-1]['b'],
           v4other=V4['other'], v4gatebias=40 * 256)
js = json.dumps(toy, ensure_ascii=False); (HERE / 'toy.json').write_text(js + '\n', encoding='utf-8')
lab = ROOT / 'public/labs/mixture-of-experts/index.html'; h_ = lab.read_text(encoding='utf-8')
if '/*TOY*/' in h_: lab.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + js + '/*END*/', h_, flags=re.S), encoding='utf-8')

src_f = HERE / 'article.src.md'
if src_f.exists():
    src = src_f.read_text(encoding='utf-8')
    used = set(re.findall(r'\{\{n:(\w+)\}\}', src)); assert used <= set(n), used - set(n)
    src = re.sub(r'\{\{n:(\w+)\}\}', lambda m: str(n[m[1]]), src)
    for k, v in figs.items(): assert '{{' + k + '}}' in src, k; src = src.replace('{{' + k + '}}', v)
    assert not re.findall(r'\{\{\w+\}\}', src)
    (ROOT / 'src/content/blog/mixture-of-experts.md').write_text(src, encoding='utf-8')
    print('没用到的数字：', sorted(set(n) - used))
if __name__ == '__main__': print(json.dumps(n, ensure_ascii=False, indent=0).replace('\n', ' ')); print({t: S[t] for t in T}, SEL)
