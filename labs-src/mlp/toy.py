"""MLP 一讲的贯穿算例：文章分镜图、文中数字与实验 04 共用这组数。
运行：python3 labs-src/mlp/toy.py（只用标准库）
  → 生成 src/content/blog/mlp.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/mlp/toy.json，并填进 public/labs/mlp/index.html 里 /*TOY*/…/*END*/ 之间的常量
输入取自注意力一讲：x 从 labs-src/attention-qkv/toy.json 读；x′ 用那一讲正文手算的 (0.736, 1.657)，并用 toy.json 重算一遍核对。
真实神经元的数据来自 public/labs/mlp/mlp-data.js（由 mlp_neurons.py 在 Qwen3-0.6B 上算出，这里只读）。
"""
import json, math, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 输入：注意力一讲算完的「小米」 ————
ATT = json.loads((HERE.parent / 'attention-qkv' / 'toy.json').read_text(encoding='utf-8'))
_e = {t: math.exp(ATT['s'][t] / math.sqrt(2)) for t in ATT['tokens']}; _s = sum(_e.values())
SHARE = {t: _e[t] / _s for t in ATT['tokens']}
X0 = tuple(ATT['x']['小米'])                                     # 查表得到的 x
XP = (0.736, 1.657)                                              # 注意力一讲正文里手算的 x′（每一步都取三位小数）
_exact = tuple(X0[i] + sum(SHARE[t] * ATT['v'][t][i] for t in ATT['tokens']) for i in (0, 1))
assert X0 == (0.5, 0.5) and all(abs(p - q) < 0.002 for p, q in zip(XP, _exact)), (X0, _exact)
LIANG, SHUMA = tuple(ATT['x']['粮油']), (1.0, 0.0)               # 「数码」取自注意力一讲的「停一下」

# ———— ReLU 版：2 → 4 → 2（示意，手工选的数） ————
NAMES = ['是粮食、不是手机？', '是手机、不是粮食？', '粮食的意思够足？', '手机的意思够足？']
WUP = ((-1, 1), (1, -1), (0, 1), (1, 0)); B = (-0.5, -0.5, -1.0, -1.0)
WDN = ((-1, 0, 0, 1), (0, -1, 1, 0))
dot = lambda a, b: sum(p * q for p, q in zip(a, b))
mv = lambda W, x: tuple(dot(r, x) for r in W)
relu = lambda z: max(0.0, z)
sig = lambda z: 1 / (1 + math.exp(-z))
silu = lambda z: z * sig(z)
gelu = lambda z: z * 0.5 * (1 + math.erf(z / math.sqrt(2)))
def run(x, act=relu, b=B):
    d = mv(WUP, x); z = tuple(p + q for p, q in zip(d, b)); a = tuple(act(v) for v in z); m = mv(WDN, a)
    return dict(x=x, d=d, z=z, a=a, m=m, y=tuple(p + q for p, q in zip(x, m)))
RP, R0, RL, RS = run(XP), run(X0), run(LIANG), run(SHUMA)
assert R0['a'] == (0, 0, 0, 0) and R0['y'] == X0
# 去掉激活函数：两个矩阵合成一个
M = tuple(tuple(sum(WDN[i][k] * WUP[k][j] for k in range(4)) for j in range(2)) for i in range(2))
MB = mv(WDN, B)
assert M == ((2, -1), (-1, 2)) and MB == (-0.5, -0.5)
LIN = mv(WDN, mv(WUP, XP)); assert all(abs(p - q) < 1e-12 for p, q in zip(LIN, mv(M, XP)))

# ———— SwiGLU 版（示意）：门问同样的问题但放大 4 倍，内容缩到 0.1 倍，W_down 不变，没有偏置 ————
WG = ((-4, 4), (4, -4), (-4, 4), (4, -4)); WU = tuple(tuple(v * 0.1 for v in r) for r in WUP)
def srun(x):
    g = mv(WG, x); s = tuple(silu(v) for v in g); u = mv(WU, x); a = tuple(p * q for p, q in zip(s, u)); m = mv(WDN, a)
    return dict(x=x, g=g, s=s, u=u, a=a, m=m, y=tuple(p + q for p, q in zip(x, m)))
SP, S0 = srun(XP), srun(X0)
assert all(abs(v) < 1e-12 for v in S0['m'])

# ———— 参数量（官方 config.json） ————
MODELS = [dict(n='Qwen3-0.6B', d=1024, L=28, h=16, kv=8, dh=128, ff=3072, m=3, V=151936, emb=1),
          dict(n='Llama-3-8B', d=4096, L=32, h=32, kv=8, dh=128, ff=14336, m=3, V=128256, emb=2),
          dict(n='Llama-3-70B', d=8192, L=80, h=64, kv=8, dh=128, ff=28672, m=3, V=128256, emb=2),
          dict(n='GPT-3 175B', d=12288, L=96, h=96, kv=96, dh=128, ff=49152, m=2, V=50257, emb=1)]
for o in MODELS:
    o['wq'] = o['d'] * o['h'] * o['dh']; o['wk'] = o['d'] * o['kv'] * o['dh']
    o['attn'] = 2 * o['wq'] + 2 * o['wk']; o['mat'] = o['d'] * o['ff']; o['mlp'] = o['m'] * o['mat']
    o['layer'] = o['attn'] + o['mlp']; o['vocab'] = o['V'] * o['d'] * o['emb']; o['tot'] = o['layer'] * o['L'] + o['vocab']
Q = MODELS[0]
Q_NORM = Q['L'] * (2 * Q['d'] + 2 * Q['dh']) + Q['d']            # 每层两个 RMSNorm、q_norm 与 k_norm，加最后一个 RMSNorm
assert Q['tot'] + Q_NORM + Q['vocab'] == 751632384               # Hugging Face 上 safetensors 的参数个数（输出投影另存了一份）

# ———— 真实神经元 ————
MN = json.loads(re.search(r'window\.MLPN=(.*?);?\s*$', (ROOT / 'public/labs/mlp/mlp-data.js').read_text(encoding='utf-8'), re.S).group(1))
XM, CC = MN[0], MN[1]
def neuron(pair, layer, n): return next(t for t in pair['layers'][layer - 1]['top'] if t['n'] == n)
N2190, N637 = neuron(XM, 9, 2190), neuron(XM, 9, 637)
N2094X, N2094C = neuron(XM, 22, 2094), neuron(CC, 22, 2094)

# ———— 文中用到的数字 ————
def fx(v, k=3):
    t = f'{v:.{k}f}'
    return t[1:] if t.startswith('-') and float(t) == 0 else t
deg = lambda v: math.degrees(math.atan2(v[1], v[0]))
c = lambda n: f'{n:,}'.replace(',', '{,}')                        # KaTeX 里的千分位
N = {'xp0': fx(XP[0]), 'xp1': fx(XP[1]), 'ang1': f'{deg(XP):.0f}', 'ang2': f'{deg(RP["y"]):.0f}'}
for i in range(4):
    N[f'd{i+1}'] = fx(RP['d'][i]); N[f'z{i+1}'] = fx(RP['z'][i]); N[f'a{i+1}'] = fx(RP['a'][i])
    N[f'g{i+1}'] = fx(SP['g'][i]); N[f'sg{i+1}'] = fx(sig(SP['g'][i]), 4)
    N[f's{i+1}'] = fx(SP['s'][i], 3 if SP['s'][i] > 1 else 4); N[f'u{i+1}'] = fx(SP['u'][i], 4); N[f'sa{i+1}'] = fx(SP['a'][i], 4)
N.update({'m1': fx(RP['m'][0]), 'm2': fx(RP['m'][1]), 'y1': fx(RP['y'][0]), 'y2': fx(RP['y'][1]),
          'lin1': fx(LIN[0]), 'lin2': fx(LIN[1]),
          'sm1': fx(SP['m'][0], 4), 'sm2': fx(SP['m'][1], 4), 'sy1': fx(SP['y'][0]), 'sy2': fx(SP['y'][1]),
          'e_neg': f'{math.exp(-SP["g"][0]):.4f}', 'e_pos': f'{math.exp(SP["g"][0]):.1f}',
          'sg1pc': f'{sig(SP["g"][0])*100:.1f}%', 'sg2pc': f'{sig(SP["g"][1])*100:.1f}%', 'half1pc': f'{sig(RP["d"][0])*100:.1f}%', 'half2pc': f'{sig(-RP["d"][0])*100:.1f}%',
          'sig05': fx(sig(-0.5), 4), 'silu05': fx(silu(-0.5), 4), 'sig042': fx(sig(RP['z'][0]), 4), 'silu042': fx(silu(RP['z'][0]), 4),
          'e042': f'{math.exp(-RP["z"][0]):.4f}', 'e05': f'{math.exp(0.5):.4f}',
          'tcross': f'{0.5 / RP["d"][0] * 100:.0f}%',
          'q_wq': c(Q['wq']), 'q_wk': c(Q['wk']), 'q_attn': c(Q['attn']), 'q_mat': c(Q['mat']), 'q_mlp': c(Q['mlp']), 'q_layer': c(Q['layer']),
          'q_share': f'{Q["mlp"]/Q["layer"]*100:.0f}', 'q_all': c(Q['layer'] * Q['L']), 'q_vocab': c(Q['vocab']), 'q_tot': c(Q['tot']),
          'q_norm': c(Q_NORM), 'q_neurons': c(Q['ff'] * Q['L']),
          'q_mlptot': f'{Q["mlp"]*Q["L"]/Q["tot"]*100:.0f}%', 'q_attntot': f'{Q["attn"]*Q["L"]/Q["tot"]*100:.0f}%', 'q_embtot': f'{Q["vocab"]/Q["tot"]*100:.0f}%',
          'l8_mat': c(MODELS[1]['mat']), 'l8_mlp': c(MODELS[1]['mlp']), 'l8_attn': c(MODELS[1]['attn']), 'l8_layer': c(MODELS[1]['layer']), 'l8_share': f'{MODELS[1]["mlp"]/MODELS[1]["layer"]*100:.1f}',
          'glu_a': c(2 * 768 * 3072), 'glu_b': c(3 * 768 * 2048),
          'n2190a': f'{N2190["a"]:.2f}', 'n2190b': f'{N2190["b"]:.2f}', 'n637b': f'{N637["b"]:.2f}'.replace('-', '−'),
          'n2094x': f'{N2094X["b"]:.1f}', 'n2094c': f'{N2094C["b"]:.1f}', 'n2094xa': f'{N2094X["a"]:.1f}'.replace('-', '−'), 'n2094ca': f'{N2094C["a"]:.1f}'.replace('-', '−'),
          'w2190': '、'.join(N2190['promote'][:3]), 'w637': '、'.join(N637['promote'][:3]), 'w2094': '、'.join(N2094X['promote'][:3]),
          })
assert 2 * 768 * 3072 == 3 * 768 * 2048
big = lambda n: f'{n/1e8:.2f} 亿' if n >= 1e8 else f'{n/1e4:,.0f} 万'
N['modeltable'] = '\n'.join(f'| {o["n"]} | {o["d"]} | {o["ff"]} | {o["m"]} | {big(o["attn"])} | {big(o["mlp"])} | {o["mlp"]/o["layer"]*100:.0f}% |' for o in MODELS)

# 每个矩阵除以 d × d：注意力四个矩阵各几份、MLP 几份
g_ = lambda v: f'{v:g}'
def ratio(o):
    q, k, f = o['wq'] / o['d']**2, o['wk'] / o['d']**2, o['ff'] / o['d']; A, F_ = 2*q + 2*k, o['m']*f
    assert abs(F_ / (A + F_) - o['mlp'] / o['layer']) < 1e-12
    return (f'| {o["n"]} | ${g_(q)} + {g_(q)} + {g_(k)} + {g_(k)} = {g_(A)}$ | ${o["m"]} \\times {g_(f)} = {g_(F_)}$ '
            f'| ${g_(F_)} / ({g_(A)} + {g_(F_)}) = {F_/(A+F_)*100:.0f}\\%$ |')
N['ratiotable'] = '\n'.join(ratio(o) for o in MODELS)

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 整讲配色：输入向量 = warn 橙；神经元（问题、激活）= accent 蓝；写进向量的修改 = ok 绿；没经过注意力的 x、参照线 = muted 灰
def C(v, op=None): return f'style="fill:var(--{v}){f";opacity:{op}" if op else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def mn(s): return s.replace('-', '−')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    """s 可以是字符串，或 [(文字, 样式)] 列表：样式 i = 斜体变量，s = 下标，'' = 正体。"""
    extra = f' font-weight="{weight}"' if weight else ''
    if isinstance(s, str): inner = esc(s)
    else:
        inner = ''; down = False
        for t, k in s:
            dy = ''
            if k == 's' and not down: dy, down = ' dy="4"', True
            elif k != 's' and down: dy, down = ' dy="-4"', False
            st = ' font-style="italic"' if k == 'i' else (f' font-size="{size*0.72:.1f}"' if k == 's' else '')
            inner += f'<tspan{dy}{st}>{esc(t)}</tspan>'
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{inner}</text>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.5):
    ang = math.atan2(y2-y1, x2-x1); L = 11; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw)}/>'
def dotp(x, y, col, r=6): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def poly(pts, col, op): return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {C(col, op)}/>'
def curve(pts, col, w=2.5, dash=None): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {S_(col, w, dash)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
def axes(ox, oy, u, xmax, ymax, x0=0.0, y0=0.0):
    return (arrow(ox + x0*u, oy, ox + xmax*u + 16, oy, 'line', 1.5) + arrow(ox, oy - y0*u, ox, oy - ymax*u - 16, 'line', 1.5)
            + text(ox + xmax*u + 16, oy + 22, '像手机', 'muted', 16, 'end') + text(ox + 8, oy - ymax*u - 14, '像粮食', 'muted', 16))
figs = {}

# 图 1：注意力横着走，MLP 竖着走
cols = [96, 200, 304, 418]; b = ''
toks = ATT['tokens']
for x, t in zip(cols, toks):
    me = t == '小米'
    b += text(x, 22, t, 'fg', 16, 'middle', 600 if me else None) + arrow(x, 32, x, 62, 'line', 2)
b += text(8, 100, '注意力', 'fg', 16)
for x, t in zip(cols, toks):
    b += dotp(x, 74, 'muted', 5)
    if t != '小米': b += arrow(x + 7, 76, cols[3] - 12, 128, 'fg', 1 + 4*SHARE[t])
b += arrow(cols[3], 80, cols[3], 118, 'fg', 1 + 4*SHARE['小米']) + dotp(cols[3], 130, 'warn', 7)
for x in cols[:3]: b += line(x, 80, x, 190, 'line', 2, '4 4')
b += arrow(cols[3], 138, cols[3], 190, 'warn', 2.5) + text(cols[3] + 14, 168, [('x′', 'i')], 'warn', 18, 'start', 600)
b += text(8, 218, 'MLP', 'fg', 16)
for x in cols: b += box(x - 34, 194, 68, 38, 'accent', 2) + text(x, 218, 'MLP', 'accent', 16, 'middle') + (arrow(x, 232, x, 262, 'ok' if x == cols[3] else 'line', 2.5 if x == cols[3] else 2))
b += text(cols[3] + 14, 256, [('x″', 'i')], 'ok', 18, 'start', 600)
figs['fig1'] = fig(480, 272, '一层 Transformer：注意力的箭头横着从别的词指向小米，MLP 的箭头只竖着走', b,
                   '图 1　一层 Transformer 的两半。注意力那一排，箭头从别的词指向「小米」（粗细是份额；别的词同样会做，这里只画「小米」）；MLP 那一排，每个词各进各的，词和词之间没有线。「小米」先变成橙色的 <i>x′</i>，再变成绿色的 <i>x″</i>。')

# 图 2：神经元 1 的问题是一支箭头
ox, oy, u = 222, 262, 122; b = axes(ox, oy, u, 1.35, 1.75, -1.35)
P = lambda v: (ox + v[0]*u, oy - v[1]*u)
f = RP['d'][0] / 2; foot = (-f, f)
b += line(*P((-0.0, 0.0)), *P((1.3, 1.3)), 'line', 1.5, '5 5') + text(P((1.3, 1.3))[0] + 4, P((1.3, 1.3))[1] + 4, '点积 = 0', 'muted', 16)
b += arrow(*P((0, 0)), *P((-1, 1)), 'accent', 3) + text(P((-1, 1))[0] - 6, P((-1, 1))[1] - 10, [('w', 'i'), (' (−1, 1)', '')], 'accent', 16, 'middle', 600)
b += arrow(*P((0, 0)), *P(X0), 'muted', 2.5) + text(P(X0)[0] + 12, P(X0)[1] + 18, [('x', 'i'), (' (0.5, 0.5)', '')], 'muted')
b += arrow(*P((0, 0)), *P(XP), 'warn', 3) + text(P(XP)[0] + 10, P(XP)[1] + 2, [('x′', 'i'), (f' ({fx(XP[0])}, {fx(XP[1])})', '')], 'warn', 16, 'start', 600)
b += line(*P(XP), *P(foot), 'warn', 1.5, '4 4') + dotp(*P(foot), 'warn', 5)
figs['fig2'] = fig(480, 290, '神经元 1 的权重箭头 w，和两个小米向量', b,
                   '图 2　蓝色是神经元 1 的权重 <i>w</i>。灰色的 <i>x</i> 和它垂直，点积是 0；橙色的 <i>x′</i> 往它那一侧偏，投影落在 <i>w</i> 上（橙点），点积是正的。')

# 图 3：偏置把门槛线推高
ox, oy, u = 120, 276, 122; b = ''
top = 1.95; P = lambda v: (ox + v[0]*u, oy - v[1]*u)
b += poly([P((0, 0.5)), P((0, top)), P((top - 0.5, top))], 'accent', 0.16)
b += axes(ox, oy, u, 2.05, top)
b += line(*P((0, 0)), *P((1.6, 1.6)), 'line', 1.5, '5 5') + text(P((1.6, 1.6))[0] + 6, P((1.6, 1.6))[1] + 6, '没有偏置', 'muted')
b += line(*P((0, 0.5)), *P((top - 0.5, top)), 'accent', 2.2) + text(P((top - 0.5, top))[0] + 8, P((top - 0.5, top))[1] + 6, [('b', 'i'), (' = −0.5', '')], 'accent', 16, 'start', 600)
b += text(P((0.1, 1.45))[0], P((0.1, 1.45))[1], '亮', 'accent', 16, 'start', 600)
for v, nm, col, dx, dy, an in ((LIANG, '粮油', 'muted', -10, 5, 'end'), (SHUMA, '数码', 'muted', 0, -12, 'middle')):
    b += dotp(*P(v), col, 5) + text(P(v)[0] + dx, P(v)[1] + dy, nm, col, 16, an)
b += dotp(*P(X0), 'muted') + text(P(X0)[0] + 12, P(X0)[1] + 14, [('x', 'i')], 'muted')
b += dotp(*P(XP), 'warn') + text(P(XP)[0] - 10, P(XP)[1] - 10, [('x′', 'i')], 'warn', 16, 'end', 600)
figs['fig3'] = fig(480, 304, '偏置把亮与不亮的分界线从对角线往上推了 0.5', b,
                   '图 3　虚线是没有偏置时的分界线，蓝线是加上 <i>b</i> = −0.5 之后的。只有落在蓝色区域里的向量，这个神经元才说「是」：<i>x′</i> 和「粮油」在里面，<i>x</i> 和「数码」在外面。')

# 图 4：ReLU
ox, oy, u = 240, 206, 88; b = arrow(ox - 2.4*u, oy, ox + 2.5*u, oy, 'line', 1.5) + arrow(ox, oy + 20, ox, oy - 2.15*u, 'line', 1.5)
b += text(ox + 2.5*u, oy + 22, [('z', 'i')], 'muted', 16, 'end') + text(ox + 8, oy - 2.05*u, '激活', 'muted')
b += curve([(ox - 2.3*u, oy), (ox, oy), (ox + 2.05*u, oy - 2.05*u)], 'accent', 3)
z1, z0 = RP['z'][0], R0['z'][0]
b += line(ox + z1*u, oy, ox + z1*u, oy - z1*u, 'warn', 1.5, '4 4') + dotp(ox + z1*u, oy - z1*u, 'warn') + text(ox + z1*u + 14, oy - z1*u + 8, [('x′', 'i'), (f'：{fx(z1)} 原样留下', '')], 'warn')
b += dotp(ox + z0*u, oy, 'muted') + text(ox + z0*u + 6, oy + 24, [('x', 'i'), ('：−0.5 变成 0', '')], 'muted', 16, 'end')
b += text(ox - 1.3*u, oy - 14, '不亮', 'accent', 16, 'middle', 600) + text(ox + 1.25*u, oy - 1.62*u, '亮', 'accent', 16, 'end', 600)
figs['fig4'] = fig(480, 240, 'ReLU：负数变成 0，正数原样输出', b, '图 4　ReLU 在 0 处折了一下：左边全部压平成 0，右边原样输出。')

# 图 5：四个神经元一起问
b = ''; bx, bw, bh, gap = 196, 276, 56, 10
yi = [94, 196]; ny = [8 + i*(bh + gap) for i in range(4)]
for i in range(4):
    for j in range(2):
        w = WUP[i][j]
        if w: b += line(112, yi[j], bx, ny[i] + bh/2, 'warn' if RP['a'][i] > 0 else 'line', 2, '6 5' if w < 0 else None)
for j, (nm, v) in enumerate((('像手机', XP[0]), ('像粮食', XP[1]))):
    b += box(8, yi[j] - 26, 104, 52, 'warn', 2) + text(60, yi[j] - 4, nm, 'fg', 16, 'middle') + text(60, yi[j] + 17, fx(v), 'warn', 16, 'middle', 600)
for i in range(4):
    on = RP['a'][i] > 0; y = ny[i]
    if on: b += rect(bx, y, bw, bh, 'accent', 6, 0.16)
    b += box(bx, y, bw, bh, 'accent' if on else 'line', 2.2 if on else 1.5)
    b += text(bx + 12, y + 23, f'{i+1}　{NAMES[i]}', 'fg' if on else 'muted', 16, 'start', 600 if on else None)
    b += text(bx + 12, y + 45, [('z', 'i'), (f' = {mn(fx(RP["z"][i]))} → ' + (f'亮，{fx(RP["a"][i])}' if on else '不亮，0'), '')], 'accent' if on else 'muted')
figs['fig5'] = fig(480, 8 + 4*(bh + gap), '两个输入数字连到四个神经元，关于粮食的两个亮了', b,
                   f'图 5　2 个数进去，4 个神经元各问各的。实线的权重是 1，虚线是 −1，没有线是 0。蓝底的 1 和 3 亮了。')

# 图 6：亮起的神经元往向量里写
ox, oy, u = 150, 300, 108; P = lambda v: (ox + v[0]*u, oy - v[1]*u); b = axes(ox, oy, u, 1.5, 2.45)
mid = (RP['y'][0], XP[1])
b += arrow(*P((0, 0)), *P(X0), 'muted', 2) + text(P(X0)[0] + 10, P(X0)[1] + 12, [('x', 'i'), ('　45°', '')], 'muted')
b += arrow(*P((0, 0)), *P(XP), 'warn', 3) + text(P(XP)[0] + 12, P(XP)[1] + 14, [('x′', 'i'), (f' ({fx(XP[0])}, {fx(XP[1])})　{N["ang1"]}°', '')], 'warn', 16, 'start', 600)
b += arrow(*P(XP), *P(mid), 'ok', 2.5) + arrow(*P(mid), *P(RP['y']), 'ok', 2.5)
b += text(P(mid)[0] + 10, P(mid)[1] - 9, '← 神经元 1', 'ok') + text(P(mid)[0] + 10, P(mid)[1] - 34, '↑ 神经元 3', 'ok')
b += arrow(*P((0, 0)), *P(RP['y']), 'ok', 3.5) + text(P(RP['y'])[0] + 12, P(RP['y'])[1] + 4, [('x″', 'i'), (f' ({fx(RP["y"][0])}, {fx(RP["y"][1])})　{N["ang2"]}°', '')], 'ok', 16, 'start', 600)
figs['fig6'] = fig(480, 326, '神经元 1 把向量往左推，神经元 3 把向量往上推', b,
                   '图 6　从橙色的 <i>x′</i> 尖端出发：神经元 1 往左推（压低「像手机」），神经元 3 往上推（抬高「像粮食」），走到绿色的 <i>x″</i>。')

# 图 7：四条分界线把平面切成很多块
ox, oy, u = 40, 284, 122; P = lambda v: (ox + v[0]*u, oy - v[1]*u); XM_, YM_ = 1.6, 2.0; b = ''
b += poly([P((0, 0.5)), P((0, YM_)), P((1.5, YM_))], 'accent', 0.16)                              # 1
b += poly([P((0.5, 0)), P((XM_, 0)), P((XM_, 1.1))], 'accent', 0.16)                              # 2
b += poly([P((0, 1)), P((0, YM_)), P((XM_, YM_)), P((XM_, 1))], 'accent', 0.16)                   # 3
b += poly([P((1, 0)), P((XM_, 0)), P((XM_, YM_)), P((1, YM_))], 'accent', 0.16)                   # 4
b += axes(ox, oy, u, XM_, YM_)
b += line(*P((0, 0.5)), *P((1.5, YM_)), 'accent', 1.5) + line(*P((0.5, 0)), *P((XM_, 1.1)), 'accent', 1.5) + line(*P((0, 1)), *P((XM_, 1)), 'accent', 1.5) + line(*P((1, 0)), *P((1, YM_)), 'accent', 1.5)
for v, s in (((0.12, 1.55), '1、3'), ((0.06, 0.74), '1'), ((0.68, 1.06), '3'), ((1.17, 0.30), '2、4'), ((0.72, 0.06), '2'), ((1.05, 0.77), '4'), ((1.13, 1.27), '3、4')):
    b += text(*P(v), s, 'accent', 16, 'start', 600)
b += dotp(*P(X0), 'muted') + text(P(X0)[0] - 10, P(X0)[1] + 20, [('x', 'i')], 'muted', 16, 'end')
b += dotp(*P(XP), 'warn') + text(P(XP)[0] - 10, P(XP)[1] + 3, [('x′', 'i')], 'warn', 16, 'end', 600)
lx = 282
b += text(lx, 48, '数字 = 亮着的神经元', 'fg')
for i, s in enumerate(NAMES): b += text(lx, 80 + i*27, f'{i+1}　{s}', 'accent')
b += dotp(lx + 6, 204, 'warn') + text(lx + 20, 210, [('x′', 'i'), ('：1 和 3 亮', '')], 'warn') + dotp(lx + 6, 232, 'muted') + text(lx + 20, 238, [('x', 'i'), ('：一个都不亮', '')], 'muted')
figs['fig7'] = fig(480, 312, '四条分界线把平面切成很多块，每块里亮着的神经元不同', b,
                   '图 7　每个神经元用一条线把平面切成两半，颜色越深，亮着的神经元越多（右上角最深的一块是 1、3、4 三个都亮）。<i>x</i> 落在中间那块空白里，没有一个神经元亮。')

# 图 8：有没有「折」
ox, oy, sx, sy = 70, 142, 340, 200; b = ''
b += arrow(ox, oy, ox + sx + 26, oy, 'line', 1.5) + arrow(ox, oy + 112, ox, oy - 122, 'line', 1.5)
tc = 0.5 / RP['d'][0]; Z = lambda t: -0.5 + RP['d'][0]*t
b += curve([(ox, oy - Z(0)*sy), (ox + sx, oy - Z(1)*sy)], 'muted', 2.2, '6 5')
b += curve([(ox, oy), (ox + tc*sx, oy), (ox + sx, oy - Z(1)*sy)], 'accent', 3)
b += dotp(ox, oy, 'muted') + dotp(ox + sx, oy - Z(1)*sy, 'warn') + text(ox + sx - 12, oy - Z(1)*sy - 8, [('x′', 'i'), (f'：{fx(Z(1))}', '')], 'warn', 16, 'end', 600)
b += text(ox - 12, oy + 6, [('x', 'i')], 'muted', 16, 'end') + text(ox + 14, oy - 12, '有 ReLU：先平后升', 'accent', 16, 'start', 600)
b += text(ox + 76, oy + 78, '没有 ReLU：一条直线', 'muted') + text(ox - 8, oy + 0.5*sy + 6, '−0.5', 'muted', 16, 'end')
b += text(ox + 8, oy - 112, '神经元 1 的输出', 'muted')
figs['fig8'] = fig(480, 262, '输入从 x 慢慢走到 x′，有 ReLU 时输出先平后升，没有时是一条直线', b,
                   f'图 8　让输入从 <i>x</i> 沿直线慢慢走到 <i>x′</i>（横轴），看神经元 1 输出多少。蓝线在走到 {N["tcross"]} 时才开始升，这个折角就是「满足条件才输出」；灰色虚线没有折角，后半段和蓝线重合。')

# 图 9：SiLU 与 ReLU
ox, oy, ux, uy = 240, 196, 44, 40; b = arrow(ox - 5.2*ux, oy, ox + 5.2*ux, oy, 'line', 1.5) + arrow(ox, oy + 30, ox, oy - 4.6*uy, 'line', 1.5)
b += text(ox + 5.2*ux, oy + 22, [('z', 'i')], 'muted', 16, 'end')
X = lambda z: ox + z*ux; Y = lambda v: oy - v*uy
b += curve([(X(-5), Y(0)), (X(0), Y(0)), (X(4.5), Y(4.5))], 'fg', 1.8, '6 5')
b += curve([(X(-5 + 9.5*i/120), Y(silu(-5 + 9.5*i/120))) for i in range(121)], 'accent', 3)
for z, s, dx, dy, an in ((SP['g'][0], fx(SP['s'][0]), 12, 14, 'start'), (0, '0', 10, 22, 'start'), (SP['g'][1], mn(fx(SP['s'][1], 4)), 0, 28, 'middle')):
    b += dotp(X(z), Y(silu(z)), 'warn', 5.5) + text(X(z) + dx, Y(silu(z)) + dy, s, 'warn', 16, an, 600)
b += text(X(2.3), Y(3.6), 'ReLU', 'fg', 16, 'end') + text(X(-1.3), Y(0) + 30, 'SiLU', 'accent', 16, 'middle', 600)
figs['fig9'] = fig(480, 236, 'SiLU 和 ReLU 两条曲线', b,
                   f'图 9　蓝色是 SiLU，虚线是 ReLU。离 0 远的地方两条线几乎重合，0 附近 SiLU 的折角被磨圆，负数一侧留了一点点。橙点是表里 <i>z</i> = {fx(SP["g"][0])}、0、−{fx(SP["g"][0])} 三行。')

# 图 10：SwiGLU 的四路
b = text(40, 24, [('SiLU(', ''), ('g', 'i'), (')　门', '')], 'fg') + text(196, 24, [('u', 'i'), ('　内容', '')], 'fg') + text(352, 24, [('a', 'i'), (' = 门 × 内容', '')], 'accent', 16, 'start', 600)
for i in range(4):
    y = 40 + i*46; on = SP['s'][i] > 1; col = 'accent' if on else 'muted'
    b += text(14, y + 24, str(i+1), col, 16, 'start', 600)
    b += rect(40, y + 4, 60*max(SP['s'][i], 0)/SP['s'][0], 28, 'fg', 4, 0.75) + text(46 + 60*max(SP['s'][i], 0)/SP['s'][0], y + 24, mn(fx(SP['s'][i], 3 if on else 2)), 'fg')
    b += text(168, y + 24, '×', 'muted', 16, 'middle')
    b += rect(196, y + 4, 60*abs(SP['u'][i])/SP['u'][2], 28, 'warn', 4, 1 if SP['u'][i] > 0 else 0.45) + text(202 + 60*abs(SP['u'][i])/SP['u'][2], y + 24, mn(fx(SP['u'][i], 4)), 'warn')
    b += text(334, y + 24, '=', 'muted', 16, 'middle')
    b += rect(352, y + 4, 60*abs(SP['a'][i])/SP['a'][2], 28, 'accent', 4, 1 if SP['a'][i] > 0 else 0.45) + text(358 + 60*abs(SP['a'][i])/SP['a'][2], y + 24, mn(fx(SP['a'][i], 4)), 'accent')
figs['fig10'] = fig(480, 40 + 4*46, 'SwiGLU 的四路：门乘内容得到激活', b,
                    '图 10　<i>x′</i> 走 SwiGLU 的四路，每一列各自按最大值画长短，浅色是负数。1、3 两路的门开着，内容送了出去；2、4 两路的门几乎关死，内容再多也只剩一点点。')

# 图 11：一层的参数
b = ''; sc = 440 / Q['mlp']
def strip(y, segs, col, title):
    s = text(20, y - 10, title, col, 16, 'start', 600); x = 20
    for lab, n in segs:
        w = n*sc; s += rect(x, y, w - 2, 44, col, 3) + text(x + w/2 - 1, y + 28, lab, 'bg', 16, 'middle'); x += w
    return s
W_ = lambda s: [('W', 'i'), (s, 's')]
b += strip(34, [(W_('Q'), Q['wq']), (W_('K'), Q['wk']), (W_('V'), Q['wk']), (W_('O'), Q['wq'])], 'warn', f'注意力 {Q["attn"]:,}')
b += strip(118, [(W_('gate'), Q['mat']), (W_('up'), Q['mat']), (W_('down'), Q['mat'])], 'accent', f'MLP {Q["mlp"]:,}')
figs['fig11'] = fig(480, 172, 'Qwen3-0.6B 一层里注意力四个矩阵和 MLP 三个矩阵的参数量', b,
                    f'图 11　Qwen3-0.6B 一层的参数，长度按个数画。MLP 三个矩阵占这一层的 {N["q_share"]}%。')

# 图 12：真实神经元
b = text(8, 22, 'A　' + XM['a'], 'warn') + text(8, 46, 'B　' + XM['b'], 'accent')
tops = XM['layers'][8]['top'][:5]; mx = max(max(abs(t['a']), abs(t['b'])) for t in tops)
for i, t in enumerate(tops):
    y = 64 + i*50
    b += text(8, y + 25, f'#{t["n"]}', 'fg', 16, 'start', 600 if t['n'] == 2190 else None)
    for k, (v, col) in enumerate(((t['a'], 'warn'), (t['b'], 'accent'))):
        w = 140*abs(v)/mx; b += rect(66, y + k*20, w, 17, col, 3, None if v > 0 else 0.5) + text(66 + max(w, 1) + 6, y + k*20 + 14, mn(f'{v:.2f}'), 'muted', 15)
    b += text(268, y + 25, '、'.join(t['promote'][:3]), 'fg' if t['n'] == 2190 else 'muted', 16, 'start', 600 if t['n'] == 2190 else None)
figs['fig12'] = fig(480, 64 + 5*50, 'Qwen3-0.6B 第 9 层里两句话激活差别最大的五个神经元', b,
                    '图 12　Qwen3-0.6B 第 9 层，在「小米」这个位置上两句话差得最多的 5 个神经元。条形是激活（浅色为负），右边是它写进去的方向最接近的词。')

# ———— 写出 ————
toy = dict(names=NAMES, wup=WUP, b=B, wdn=WDN, wg=WG, wu=[[round(v, 1) for v in r] for r in WU],
           inputs=[dict(n='小米（注意力之后）', x=XP), dict(n='小米（查表之后）', x=X0), dict(n='粮油', x=LIANG), dict(n='数码', x=SHUMA)])
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
labp = ROOT / 'public/labs/mlp/index.html'; lab = labp.read_text(encoding='utf-8')
lab2, k = re.subn(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
if k: labp.write_text(lab2, encoding='utf-8')
else: print('实验页里还没有 /*TOY*/ 常量')

src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:(\w+)\}\}', src))
for k_ in used: src = src.replace('{{n:' + k_ + '}}', N[k_])
for k_, v in figs.items():
    assert '{{' + k_ + '}}' in src, k_
    src = src.replace('{{' + k_ + '}}', v)
left = re.findall(r'\{\{[a-z][\w:]*\}\}', src); assert not left, left
assert not re.search(r'<svg[^>]*>(?:(?!</svg>)[\s\S])*\n\s*\n(?:(?!</svg>)[\s\S])*</svg>', src), 'svg 里有空行'
(ROOT / 'src/content/blog/mlp.md').write_text(src, encoding='utf-8')
print('ok  x″ =', tuple(round(v, 3) for v in RP['y']), ' SwiGLU x″ =', tuple(round(v, 3) for v in SP['y']))
