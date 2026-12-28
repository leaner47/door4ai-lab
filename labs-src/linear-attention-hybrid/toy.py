"""线性注意力与混合架构一讲的贯穿算例：文章的图、文中数字与实验页共用这组数。
运行：python3 labs-src/linear-attention-hybrid/toy.py
  → 生成 src/content/blog/linear-attention-hybrid.md（由 article.src.md 填入图和数字）、toy.json，
    并把正文的数据写进 public/labs/linear-attention-hybrid/index.html 的 /*TOY*/…/*END*/ 之间。
只用 Python 标准库；几个随机写入的小模拟固定了随机种子，每次结果相同。
"""
import json, math, pathlib, random, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLUG = 'linear-attention-hybrid'

# ———— 贯穿算例：三条消息，两个问题 ————
NOTES = ['会议在 3 楼', '坐 2 号桌', '会议改到 5 楼']
K = [(1.0, 0.0), (0.6, 0.8), (1.0, 0.0)]            # 键：在说哪件事（长度都是 1）
V = [(3.0, 0.0), (0.0, 2.0), (5.0, 0.0)]            # 值：(楼层, 桌号)
Q = {'会议在几楼': (1.0, 0.0), '坐几号桌': (0.6, 0.8)}
TRUE = {'会议在几楼': (5.0, 0.0), '坐几号桌': (0.0, 2.0)}

dot = lambda a, b: sum(x*y for x, y in zip(a, b))
def read(S, q): return tuple(sum(q[i]*S[i][j] for i in range(len(S))) for j in range(len(S[0])))
def add(S, k, u): return [[S[i][j] + k[i]*u[j] for j in range(len(u))] for i in range(len(k))]
def outer(k, u): return [[ki*uj for uj in u] for ki in k]
def step(S, k, v, rule='delta', alpha=1.0, beta=1.0):
    """写一条：先整本乘 alpha；delta 规则再减掉这个 k 原来读出的旧值。返回 (新本子, 旧值, 写进去的差)"""
    S = [[alpha*x for x in r] for r in S]
    old = read(S, k) if rule == 'delta' else (0.0,)*len(v)
    u = tuple(beta*(a - b) for a, b in zip(v, old))
    return add(S, k, u), old, u
def run(rule, alpha=1.0):
    S = [[0.0, 0.0], [0.0, 0.0]]; log = [S]
    for k, v in zip(K, V): S, old, u = step(S, k, v, rule, alpha); log.append((S, old, u))
    return log
ADD = run('add'); DEL = run('delta')
A1, A2, A3 = (ADD[i][0] for i in (1, 2, 3)); D1, D2, D3 = (DEL[i][0] for i in (1, 2, 3))
q1, q2 = Q['会议在几楼'], Q['坐几号桌']
assert read(A3, q1) == (8.0, 1.2) and all(abs(a-b) < 1e-9 for a, b in zip(read(D3, q1), (5, 0))) and all(abs(a-b) < 1e-9 for a, b in zip(read(D3, q2), (1.848, 1.28)))
GATE = .2; DG = [[GATE*x for x in r] for r in D3]
G4 = {(r, a): run(r, a)[3][0] for r in ('add', 'delta') for a in (1.0, .9)}

# 训练时按块算：只用 k 之间的点积求出「真正写进去的差」u
U = []
for i in range(3):
    u = list(V[i])
    for j in range(i): c = dot(K[i], K[j]); u = [a - c*b for a, b in zip(u, U[j])]
    U.append(tuple(u))
assert all(abs(a - b) < 1e-9 for i in range(3) for a, b in zip(U[i], DEL[i+1][2]))

# ———— 两本账：乘法次数、要存的数 ————
tri = lambda n: n*(n+1)//2
mul_full = lambda n, d: tri(n)*2*d
mul_book = lambda n, d: n*2*d*d
CTX, MIL = 131072, 1048576
HEAD = 128; BOOK = HEAD*HEAD; PER = 2*HEAD

# ———— 公开模型（config.json）：线性层数、其余层数、其余层是全看还是挑着看 ————
REAL = [('MiniMax-Text-01', '2025-01', 70, 10, 'full'), ('Kimi Linear 48B', '2025-10', 20, 7, 'full'), ('Nemotron 3 Nano', '2025-12', 23, 6, 'full'),
        ('Qwen3.5-397B', '2026-02', 45, 15, 'full'), ('Kimi K3', '2026-07', 69, 24, 'full'), ('GLM-5.3-Flash', '2026-08', 34, 11, 'pick'), ('Qwen4-35B-A3B', '2026-12', 30, 10, 'pick')]
KL = {'L': 27, 'lin': 20, 'full': 7, 'heads': 32, 'd': 128, 'per': 576}       # Kimi Linear：7 层 MLA，每个 token 存 512 + 64 个数（kv_lora_rank + qk_rope_head_dim）
KLBOOK = KL['heads']*KL['d']**2
def kl_nums(n): return KL['L']*KL['per']*n, KL['full']*KL['per']*n + KL['lin']*KLBOOK

# ———— 随机写入的小模拟 ————
def unit(rng, d):
    x = [rng.gauss(0, 1) for _ in range(d)]; n = math.sqrt(dot(x, x)); return [a/n for a in x]
DV = 10     # v 是 0–9 里的一个数字：10 个数，只有一个是 1
def write(S, k, lab, rule, alpha=1.0):
    """S 是 d×10 的本子，原地写一条"""
    if alpha != 1.0:
        for r in S: r[:] = [alpha*x for x in r]
    u = [0.0]*DV
    if rule == 'delta':
        for ki, r in zip(k, S): u = [a - ki*b for a, b in zip(u, r)]
    u[lab] += 1.0
    for ki, r in zip(k, S): r[:] = [a + ki*b for a, b in zip(r, u)]
def look(S, q):
    o = [0.0]*DV
    for qi, r in zip(q, S): o = [a + qi*b for a, b in zip(o, r)]
    return o
argmax = lambda o: max(range(len(o)), key=o.__getitem__)
def sim_fresh(d, N, rule, trials, seed):
    """每条都是新的 k：写 N 条，平均每条还能读对几成"""
    rng = random.Random(seed); ok = 0
    for _ in range(trials):
        ks = [unit(rng, d) for _ in range(N)]; ls = [rng.randrange(DV) for _ in range(N)]; S = [[0.0]*DV for _ in range(d)]
        for k, l in zip(ks, ls): write(S, k, l, rule)
        ok += sum(argmax(look(S, k)) == l for k, l in zip(ks, ls))
    return ok/(trials*N)
def sim_revise(d, M, marks, rule, trials, seed):
    """只有 M 件事，反复改口：写到第 n 条时，M 件事的最新值能读对几成"""
    rng = random.Random(seed); ok = {n: 0 for n in marks}
    for _ in range(trials):
        ks = [unit(rng, d) for _ in range(M)]; last = [0]*M; S = [[0.0]*DV for _ in range(d)]
        for n in range(1, max(marks)+1):
            m = n-1 if n <= M else rng.randrange(M); last[m] = rng.randrange(DV); write(S, ks[m], last[m], rule)
            if n in ok: ok[n] += sum(argmax(look(S, ks[j])) == last[j] for j in range(M))
    return [ok[n]/(trials*M) for n in marks]
AGES = [0, 2, 4, 8, 16, 32, 64, 127]
def sim_hybrid(d, N, nfull, alpha, trials, seed, layers=4):
    """4 层读出来的加在一起：其中 nfull 层全看（softmax），其余是带遗忘的 delta 本子。按「隔了几条」统计读对率"""
    rng = random.Random(seed); ok = [0]*len(AGES); tau = 2*math.sqrt(d)
    for _ in range(trials):
        ls = [rng.randrange(DV) for _ in range(N)]; out = [[0.0]*DV for _ in AGES]
        for l in range(layers):
            ks = [unit(rng, d) for _ in range(N)]
            if l >= layers - nfull:
                for a, g in enumerate(AGES):
                    e = [math.exp(tau*(dot(ks[N-1-g], k) - 1)) for k in ks]; t = sum(e)
                    for w, lab in zip(e, ls): out[a][lab] += w/t
            else:
                S = [[0.0]*DV for _ in range(d)]
                for k, lab in zip(ks, ls): write(S, k, lab, 'delta', alpha)
                for a, g in enumerate(AGES): out[a] = [x + y for x, y in zip(out[a], look(S, ks[N-1-g]))]
        for a, g in enumerate(AGES): ok[a] += argmax(out[a]) == ls[N-1-g]
    return [x/trials for x in ok]
NS = [4, 8, 16, 32, 64, 128, 256]
FRESH = {d: [sim_fresh(d, n, 'delta', max(3, 1600//(n*(1 + d//64))), 100*d + n) for n in NS] for d in (32, 64, 128)}
FADD = sim_fresh(32, 128, 'add', 40, 5); FDEL = sim_fresh(32, 128, 'delta', 40, 5)
RM = [8, 16, 32, 64, 128, 200]
REV = {r: sim_revise(32, 8, RM, r, 80, 11) for r in ('add', 'delta')}
HYB = {g: sim_hybrid(32, 128, g, .95, 400, 21) for g in (0, 1)}

# ———— 正文里要填的数字 ————
def f3(v): return '0' if abs(v) < 5e-4 else f'{v:.3f}'.rstrip('0').rstrip('.').replace('-', '−')
def f2(v): return '0' if abs(v) < 5e-3 else f'{v:.2f}'.rstrip('0').rstrip('.').replace('-', '−')
cmt = lambda v: f'{round(v):,}'
pc0 = lambda v: f'{v*100:.0f}%'
gb = lambda n: f'{n*2/1e9:.2f}'
kf, kh = kl_nums(CTX); kf1, kh1 = kl_nums(MIL); kf8, kh8 = kl_nums(8192); kfk, khk = kl_nums(1024)
N = {
    'm12f': cmt(mul_full(12, 2)), 'm12b': cmt(mul_book(12, 2)), 'm24f': cmt(mul_full(24, 2)), 'm24b': cmt(mul_book(24, 2)),
    'mbf': f'{mul_full(CTX, HEAD)/1e8:,.0f}', 'mbb': f'{mul_book(CTX, HEAD)/1e8:.0f}', 'mbx': f'{mul_full(CTX, HEAD)/mul_book(CTX, HEAD):.0f}',
    'hc': cmt(PER*CTX), 'hcx': cmt(PER*CTX/BOOK),
    'a10': f'{.9**10:.2f}', 'a50': f'{.9**50:.3f}', 'b10': f'{.99**10:.2f}', 'b100': f'{.99**100:.2f}', 'b1000': f'{.99**1000:.5f}',
    'half9': f'{math.log(.5)/math.log(.9):.0f}', 'half99': f'{math.log(.5)/math.log(.99):.0f}',
    'klbook': cmt(KLBOOK), 'klbooks': cmt(KL['lin']*KLBOOK), 'klf': cmt(kf), 'klh': cmt(kh), 'klr': f'{kh/kf*100:.1f}\\%', 'klrt': f'{kh/kf*100:.1f}%', 'klgf': gb(kf), 'klgh': gb(kh),
    'klmla': cmt(KL['full']*KL['per']*CTX), 'klgf1': f'{kf1*2/1e9:.1f}', 'klgh1': f'{kh1*2/1e9:.1f}', 'klr1': f'{kh1/kf1*100:.1f}%', 'klr8': f'{kh8/kf8*100:.1f}%', 'klrk': f'{khk/kfk*100:.1f}%', 'klx': f'{KLBOOK/KL["per"]:.0f}',
    'ra200': pc0(REV['add'][-1]), 'rd200': pc0(REV['delta'][-1]), 'ra8': pc0(REV['add'][0]), 'ra16': pc0(REV['add'][1]), 'rd8': pc0(REV['delta'][0]),
    'fadd': pc0(FADD), 'fdel': pc0(FDEL),
    **{f'f{d}_{n}': pc0(FRESH[d][i]) for d in FRESH for i, n in enumerate(NS)},
    **{f'h{g}_{a}': pc0(HYB[g][i]) for g in HYB for i, a in enumerate(AGES)},
}
for (r, a), S in G4.items():
    for nm, q in (('1', q1), ('2', q2)):
        o = read(S, q); N[f'g_{r}_{int(a*10)}_{nm}'] = f'({f2(o[0])}, {f2(o[1])})'

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, o=None): return f'style="fill:var(--{v})' + (f';fill-opacity:{o}' if o is not None else '') + '"'
def S_(v, w=2, dash=None, o=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{f";stroke-opacity:{o}" if o is not None else ""};fill:none"'
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{s}</text>'
def var(x, y, parts, col='fg', size=16, anchor='start', weight=None):
    """parts：字母前加 / 表示斜体变量，_ 开头是下标"""
    s, dy = '', 0
    for p in parts:
        it = p.startswith('/'); sub = p.startswith('_'); t = p[1:] if it or sub else p; want = 4 if sub else 0
        s += f'<tspan{f" dy={chr(34)}{want-dy}{chr(34)}" if want != dy else ""}{" font-style=" + chr(34) + "italic" + chr(34) if it else ""}{f" font-size={chr(34)}{size*.72:.1f}{chr(34)}" if sub else ""}>{t}</tspan>'; dy = want
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{s}</text>'
def rect(x, y, w, h, col, rx=3, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" rx="{rx}" {C(col, o)}/>'
def box(x, y, w, h, col='line', sw=1.5, rx=3, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def line(x1, y1, x2, y2, col, w=2, dash=None, o=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash, o)}/>'
def circ(x, y, r, col): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def poly(pts, col, w=2.6, dash=None): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.4, o=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*.8, y2 - L*math.sin(ang)*.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w, None, o) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col, o)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
def book(x, y, M, cw=54, ch=38, hl=None, fmt=f2, size=16, col='fg'):
    """画一个本子：外框 fg，格线 line；hl 是要染底色的格子 {(i,j): 颜色}"""
    r, c = len(M), len(M[0]); b = ''
    for (i, j), cc in (hl or {}).items(): b += rect(x + j*cw + 1, y + i*ch + 1, cw - 2, ch - 2, cc, 2, .2)
    for i in range(1, r): b += line(x, y + i*ch, x + c*cw, y + i*ch, 'line', 1.2)
    for j in range(1, c): b += line(x + j*cw, y, x + j*cw, y + r*ch, 'line', 1.2)
    b += box(x, y, c*cw, r*ch, 'fg', 1.6, 4)
    for i in range(r):
        for j in range(c): b += text(x + (j+.5)*cw, y + (i+.5)*ch + size*.35, M[i][j] if isinstance(M[i][j], str) else fmt(M[i][j]), col, size, 'middle')
    return b
vec = lambda v: f'({f2(v[0])}, {f2(v[1])})'
figs = {}

# 图 1：底稿越攒越多，本子一直这么大
b = text(18, 78, '留底稿', 'fg', 16, weight=600) + text(18, 206, '改本子', 'fg', 16, weight=600)
for c in range(3):
    xc = 158 + c*122
    b += text(xc, 22, f'写完第 {c+1} 条', 'muted', 15, 'middle')
    for r in range(c+1):
        y = 34 + r*36; b += box(xc - 48, y, 96, 30, 'line', 1.4, 4) + rect(xc - 42, y + 6, 38, 18, 'accent', 3, .22) + rect(xc + 4, y + 6, 38, 18, 'ok', 3, .22)
        b += var(xc - 23, y + 20, ['/k'], 'accent', 16, 'middle') + var(xc + 23, y + 20, ['/v'], 'ok', 16, 'middle')
    b += book(xc - 34, 170, [['', ''], ['', '']], 34, 30)
    if c < 2: b += arrow(xc + 40, 200, xc + 80, 200, 'muted', 1.8)
figs['fig1'] = fig(480, 240, '留底稿的办法每写一条多一份，改本子的办法大小不变', b, '图 1　上面一排：每来一条就多留一份 k、v。下面一排：只有一个本子，来一条就改一次里面的数，大小不变。')

# 写一条：左边原来的本子 + k 乘 u 的小表 = 新本子
def writefig(before, k, u, after, uname, cap, label, ucol='ok'):
    cw, ch, y0 = 54, 38, 74; b = ''
    x1, x2, x3 = 8, 178, 364
    b += text(x1 + cw, 22, '原来的本子', 'muted', 15, 'middle') + book(x1, y0, before, cw, ch)
    b += text(x1 + 2*cw + 14, y0 + ch + 6, '+', 'fg', 20, 'middle')
    b += var(x2 + cw, 22, uname, ucol, 15, 'middle', weight=600)
    M = [[f'{f2(ki*uj)}' for uj in u] for ki in k]
    for j in range(2): b += text(x2 + (j+.5)*cw, y0 - 12, f2(u[j]), ucol, 16, 'middle', weight=600)
    for i in range(2): b += text(x2 - 8, y0 + (i+.5)*ch + 6, f2(k[i]), 'accent', 16, 'end', weight=600)
    b += book(x2, y0, M, cw, ch)
    b += text(x2 + 2*cw + 38, y0 + ch + 6, '=', 'fg', 20, 'middle')
    hl = {(i, j): 'warn' for i in range(2) for j in range(2) if abs(k[i]*u[j]) > 1e-9}
    b += text(x3 + cw, 22, '新的本子', 'muted', 15, 'middle') + book(x3, y0, after, cw, ch, hl)
    return fig(480, y0 + 2*ch + 14, label, b, cap)
Z = [[0.0, 0.0], [0.0, 0.0]]
figs['fig2'] = writefig(Z, K[0], V[0], A1, ['第 1 条的 ', '/v'], '图 2　写第 1 条「会议在 3 楼」。蓝色的 k 竖着放，绿色的 v 横着放，每一格是行首乘列首；右边染色的是这次改动的格子。', '写第一条：k 的每个数乘 v 的每个数，得到一张小表，加到空本子上')
figs['fig3'] = writefig(A1, K[1], V[1], A2, ['第 2 条的 ', '/v'], '图 3　写第 2 条「坐 2 号桌」。小表加到同一个本子上，第一条的 3 还在原处。', '写第二条：小表加到同一个本子上')

# 图 4：读
def readfig(S, items, cap, label):
    cw, ch = 54, 34; b = ''; y0 = 40
    for n, (nm, q, extra) in enumerate(items):
        y = y0 + n*122; o = read(S, q)
        b += text(8, y - 14, nm, 'fg', 15, weight=600)
        for i in range(2):
            yy = y + (i+.5)*ch + 6
            b += text(46, yy, f2(q[i]), 'warn', 16, 'end', weight=600) + text(57, yy, '×', 'muted', 16, 'middle')
            b += arrow(68 + 2*cw + 4, y + (i+.5)*ch, 68 + 2*cw + 30, y + (i+.5)*ch, 'muted', 1.6)
            b += text(68 + 2*cw + 38, yy, vec([q[i]*x for x in S[i]]), 'fg', 16)
        b += book(68, y, S, cw, ch)
        b += text(68 + 2*cw + 116, y + ch + 6, '相加', 'muted', 15) + arrow(68 + 2*cw + 150, y + ch, 68 + 2*cw + 176, y + ch, 'muted', 1.6)
        b += text(68 + 2*cw + 184, y + ch + 6, vec(o), 'warn', 18, weight=700)
    return fig(480, y0 + (len(items)-1)*122 + 2*ch + 14, label, b, cap)
figs['fig4'] = readfig(A2, [('问：会议在几楼', q1, ''), ('问：坐几号桌', q2, '')], '图 4　写完两条以后来读。橙色的 q 有两个数，当作两行的权重：每行乘一个数，再把两行加起来。', '读本子：用 q 的两个数给两行加权，再相加')

# 图 5：两种次序，同一个答案
b = text(118, 22, '先对底稿打分', 'fg', 16, 'middle', weight=600) + text(362, 22, '先把底稿并成本子', 'fg', 16, 'middle', weight=600)
b += line(240, 12, 240, 232, 'line', 1.2, '4 5')
for i in range(2):
    y = 58 + i*70; c = dot(q2, K[i])
    b += text(10, y - 6, f'第 {i+1} 条', 'muted', 14) + box(10, y, 104, 44, 'line', 1.4, 5) + var(20, y + 19, ['/k', f' {vec(K[i])}'], 'accent', 15) + var(20, y + 37, ['/v', f' {vec(V[i])}'], 'ok', 15)
    b += arrow(118, y + 22, 142, y + 22, 'muted', 1.6) + text(148, y + 19, f'分数 {f2(c)}', 'warn', 15) + text(148, y + 38, vec([c*x for x in V[i]]), 'fg', 15)
b += arrow(176, 176, 176, 196, 'muted', 1.6) + text(166, 192, '两份相加', 'muted', 15, 'end') + text(176, 220, vec(read(A2, q2)), 'warn', 18, 'middle', weight=700)
b += book(312, 58, A2, 54, 38)
for i in range(2): b += text(302, 58 + (i+.5)*38 + 6, f'{f2(q2[i])} ×', 'warn', 15, 'end', weight=600)
b += arrow(366, 140, 366, 196, 'muted', 1.6) + text(376, 173, '两行相加', 'muted', 15) + text(366, 220, vec(read(A2, q2)), 'warn', 18, 'middle', weight=700)
figs['fig5'] = fig(480, 236, '先对每份底稿打分再加权，和先并成本子再读，结果相同', b, '图 5　问「坐几号桌」。左边每来一个问题，都要把每份底稿翻一遍；右边只翻本子。两边都得到 (1.8, 2)。')

# 图 6：要存几个数
b = ''; X = lambda n: 70 + n*2.9; Y = lambda v: 212 - v/33000*186
for v in (0, 16384, 32768): b += line(70, Y(v), 442, Y(v), 'line', 1) + text(62, Y(v) + 5, f'{v:,}', 'muted', 14, 'end')
for n in (0, 32, 64, 96, 128): b += text(X(n), 234, str(n), 'muted', 15, 'middle')
b += text(442, 258, '写了几个 token', 'muted', 15, 'end')
b += line(X(0), Y(0), X(128), Y(128*PER), 'muted', 2.8) + line(X(0), Y(BOOK), X(128), Y(BOOK), 'accent', 2.8)
b += line(X(64), Y(BOOK), X(64), Y(0), 'fg', 1.2, '4 4') + circ(X(64), Y(BOOK), 5, 'fg')
b += text(X(88), Y(88*PER) - 26, '留底稿', 'fg', 16, 'end', weight=600) + text(X(6), Y(BOOK) - 10, '本子', 'accent', 16, weight=600)
figs['fig6'] = fig(480, 268, '每头 128 维时，底稿随长度增长，本子固定 16384 个数，第 64 个 token 时相等', b, '图 6　一个头要存几个数。底稿每个 token 加 256 个，本子一直是 16,384 个，到第 64 个 token 一样多。')

# 图 7：只加不减，读出 (8, 1.2)
b = ''; ox, oy, u = 44, 176, 46
def vplane(ox, oy, u, xm, ym, yn=0):
    s = arrow(ox, oy, ox + xm*u + 16, oy, 'line', 1.5) + arrow(ox, oy + yn*u, ox, oy - ym*u - 14, 'line', 1.5)
    s += text(ox + xm*u + 16, oy + 40, '楼层', 'muted', 15, 'end') + text(ox + 9, oy - ym*u - 6, '桌号', 'muted', 15)
    for i in range(1, int(xm)+1): s += line(ox + i*u, oy - 3, ox + i*u, oy + 3, 'line', 1.2) + text(ox + i*u, oy + 20, str(i), 'muted', 14, 'middle')
    return s
b += vplane(ox, oy, u, 8.6, 2.4)
P = lambda x, y: (ox + x*u, oy - y*u)
for s, e, c in (((0, 0), (3, 0), 'muted'), ((3, 0), (3, 1.2), 'muted'), ((3, 1.2), (8, 1.2), 'muted')): b += arrow(*P(*s), *P(*e), c, 2.2)
b += arrow(*P(0, 0), *P(8, 1.2), 'warn', 3.2) + circ(*P(5, 0), 6, 'ok')
b += text(P(5, 0)[0] + 10, P(5, 0)[1] - 10, '应该是 (5, 0)', 'ok', 16, weight=600) + text(P(8, 1.2)[0] + 8, P(8, 1.2)[1] - 12, '读出 (8, 1.2)', 'warn', 16, 'end', weight=600)
b += text(P(3, .6)[0] - 8, P(3, .85)[1], '漏进来 1.2', 'muted', 15, 'end') + text(P(5, 1.2)[0] - 20, P(5, 1.2)[1] - 12, '新值 5', 'muted', 15, 'middle')
figs['fig7'] = fig(480, 222, '只加不减时，问会议在几楼读出 (8, 1.2)，应该是 (5, 0)', b, '图 7　问「会议在几楼」。灰色箭头是三条各贡献的一段：旧值 3、从第 2 条漏进来的 1.2、新值 5，首尾相接就到了橙色的 (8, 1.2)。绿点是正确答案。')

# 图 8、9：delta 规则写第 2、第 3 条
figs['fig8'] = writefig(D1, K[1], DEL[2][2], D2, ['差 = 新值 − 旧值'], '图 8　改用「先减再写」写第 2 条。和图 3 只差在绿色那一行：写进去的不是 (0, 2)，是差 (−1.8, 2)。', '先减旧值再写第二条')
figs['fig9'] = writefig(D2, K[2], DEL[3][2], D3, ['差 = 新值 − 旧值'], '图 9　写第 3 条「会议改到 5 楼」。差是 (3.08, −1.2)，加上去以后第一行正好变成 (5, 0)。', '先减旧值再写第三条')

# 图 10：反复改口
b = ''; X = lambda n: 70 + n/200*350; Y = lambda p: 206 - p*176
for p in (0, .25, .5, .75, 1): b += line(70, Y(p), 420, Y(p), 'line', 1) + text(62, Y(p) + 5, pc0(p), 'muted', 15, 'end')
for n in (8, 50, 100, 150, 200): b += text(X(n), 228, str(n), 'muted', 15, 'middle')
b += text(420, 252, '一共写了几条', 'muted', 15, 'end')
b += line(70, Y(.1), 420, Y(.1), 'muted', 1.3, '4 5')
b += poly([(X(n), Y(p)) for n, p in zip(RM, REV['add'])], 'muted', 2.8) + poly([(X(n), Y(p)) for n, p in zip(RM, REV['delta'])], 'accent', 2.8)
for n, p in zip(RM, REV['add']): b += circ(X(n), Y(p), 3.6, 'muted')
for n, p in zip(RM, REV['delta']): b += circ(X(n), Y(p), 3.6, 'accent')
b += text(X(96), Y(.86), '先减再写', 'accent', 16, 'middle', weight=600) + text(X(82), Y(.4), '只加不减', 'fg', 16, weight=600) + text(X(22), Y(.1) - 7, '瞎猜 10%', 'muted', 15)
figs['fig10'] = fig(480, 262, '8 件事反复改口，写到 200 条时只加不减读对两成左右，先减再写几乎全对', b, '图 10　只有 8 件事，但反复改口，最后问每件事的最新值（32 × 10 的本子，随机生成，平均 80 次）。')

# 图 11：改一条，碰坏另一条
b = ''; ox, oy, u = 26, 176, 118
b += arrow(ox - 8, oy, ox + 1.2*u, oy, 'line', 1.5) + arrow(ox, oy + 12, ox, oy - 1.08*u, 'line', 1.5)
p2 = (ox + .6*u, oy - .8*u)
b += arrow(ox, oy, ox + u, oy, 'accent', 3) + arrow(ox, oy, *p2, 'accent', 3) + line(p2[0], p2[1], p2[0], oy, 'muted', 1.4, '4 4')
b += line(ox, oy + 9, ox + .6*u, oy + 9, 'warn', 4) + text(ox + .3*u, oy + 30, '0.6', 'warn', 16, 'middle', weight=600)
b += text(p2[0] + 8, p2[1] - 2, '桌号的 k', 'accent', 15) + text(ox + u - 4, oy + 24, '楼层的 k', 'accent', 15, 'middle')
ox, oy, u = 214, 194, 62
b += vplane(ox, oy, u, 3.5, 2.55)
P = lambda x, y: (ox + x*u, oy - y*u); d = DEL[3][2]; o2 = read(D3, q2)
b += arrow(*P(0, 2), *P(d[0], 2 + d[1]), 'muted', 2, .75) + arrow(*P(0, 2), *P(*o2), 'warn', 3.4) + circ(*P(0, 2), 6, 'ok')
b += text(P(0, 2)[0] + 12, P(0, 2)[1] - 8, '写的是 (0, 2)', 'ok', 15, weight=600) + text(P(*o2)[0] + 12, P(*o2)[1] - 6, '读出 (1.85, 1.28)', 'warn', 15, 'start', weight=600) + text(P(3.08, .8)[0] + 4, P(3.08, .8)[1] + 20, '全部的差', 'muted', 15, 'middle')
figs['fig11'] = fig(480, 240, '桌号的 k 在楼层的 k 方向上占 0.6，所以改楼层时，桌号读数跟着挪了差的 0.6 倍', b.replace('桌号的 k<', '桌号的 <tspan font-style="italic">k</tspan><').replace('楼层的 k<', '楼层的 <tspan font-style="italic">k</tspan><'), '图 11　左：桌号的 k 沿着楼层的 k 有 0.6 那么长。右：改楼层时写进去的差是灰色箭头，桌号的读数跟着走了它的 0.6 倍，从绿点挪到橙色箭头的尖上。')

# 图 12：遗忘
b = ''; X = lambda n: 66 + n*3.7; Y = lambda p: 206 - p*176
for p in (0, .25, .5, .75, 1): b += line(66, Y(p), 436, Y(p), 'line', 1) + text(58, Y(p) + 5, pc0(p), 'muted', 15, 'end')
for n in (0, 25, 50, 75, 100): b += text(X(n), 228, str(n), 'muted', 15, 'middle')
b += text(436, 252, '又写了几条', 'muted', 15, 'end')
for a, c, tx in ((.99, 'accent', 50), (.95, 'ok', 22), (.9, 'warn', 5)):
    b += poly([(X(n), Y(a**n)) for n in range(101)], c, 2.8)
b += var(X(52), Y(.99**52) - 10, ['/α', ' = 0.99'], 'accent', 16, weight=600) + var(X(22), Y(.95**22) - 8, ['/α', ' = 0.95'], 'ok', 16, weight=600) + var(X(13), Y(.9**13) + 30, ['/α', ' = 0.9'], 'warn', 16, 'end', weight=600)
figs['fig12'] = fig(480, 262, '每写一条整本乘 α，旧内容按 α 的 n 次方变淡', b, '图 12　每写一条就把整个本子乘 α，原来的内容还剩几成。α 只差一点，记性差很多。')

# 图 13：四种写法
b = ''
names = {('add', 1.0): ('只加不减', '最早的线性注意力'), ('delta', 1.0): ('先减再写', 'DeltaNet'), ('add', .9): ('打折 + 只加', 'RetNet、Mamba-2'), ('delta', .9): ('打折 + 先减再写', 'Gated DeltaNet、KDA')}
for c, r in enumerate(('add', 'delta')):
    for w, a in enumerate((1.0, .9)):
        x, y = 6 + c*238, 6 + w*170; S = G4[(r, a)]; o1, o2 = read(S, q1), read(S, q2)
        b += box(x, y, 230, 160, 'line', 1.4, 8) + text(x + 12, y + 24, names[(r, a)][0], 'accent' if (r, a) == ('delta', .9) else 'fg', 16, weight=600) + text(x + 12, y + 45, names[(r, a)][1], 'muted', 14)
        b += book(x + 12, y + 58, S, 58, 26, None, f2, 14)
        b += text(x + 12, y + 132, '几楼', 'muted', 14) + text(x + 48, y + 132, vec(o1), 'warn', 15) + text(x + 12, y + 151, '几号桌', 'muted', 14) + text(x + 62, y + 151, vec(o2), 'warn', 15)
figs['fig13'] = fig(480, 342, '四种写法写同样三条之后的本子和读数', b, '图 13　同样三条、四种写法，写完以后的本子和两个问题读出的数。正确答案是 (5, 0) 和 (0, 2)。下面一排每写一条先整本乘 0.9。')

# 图 14：能记多少条
b = ''; X = lambda n: 70 + (math.log2(n) - 2)*58; Y = lambda p: 206 - p*176
for p in (0, .25, .5, .75, 1): b += line(70, Y(p), 418, Y(p), 'line', 1) + text(62, Y(p) + 5, pc0(p), 'muted', 15, 'end')
for n in NS: b += text(X(n), 228, str(n), 'muted', 15, 'middle')
b += text(418, 252, '写了几条，每条都是新的', 'muted', 15, 'end') + line(70, Y(.1), 418, Y(.1), 'muted', 1.3, '4 5') + text(76, Y(.1) - 7, '瞎猜 10%', 'muted', 15)
for d, c in ((32, 'muted'), (64, 'ok'), (128, 'accent')):
    b += poly([(X(n), Y(p)) for n, p in zip(NS, FRESH[d])], c, 2.8)
    for n, p in zip(NS, FRESH[d]): b += circ(X(n), Y(p), 3.4, c)
    b += text(426, Y(FRESH[d][-1]) + 5, f'{d} 维', c if c != 'muted' else 'fg', 15, weight=600)
figs['fig14'] = fig(480, 262, '写的条数接近维数以后，读对的比例很快往下掉', b, '图 14　k 有几维，本子就有几行。每条都用一个随机的新 k，写完以后挨个问，平均读对几成（先减再写，v 是 0 到 9 里的一个数字）。')

# 图 15：四层一组
b = ''
rows = [('第 4 层', 1), ('第 3 层', 0), ('第 2 层', 0), ('第 1 层', 0)]
for r, (nm, full) in enumerate(rows):
    y = 12 + r*46; b += text(62, y + 24, nm, 'fg', 15, 'end', weight=600 if full else None)
    if full:
        for j in range(12): b += rect(76 + j*21, y + 4, 17, 13, 'accent', 2, .5) + rect(76 + j*21, y + 20, 17, 13, 'ok', 2, .5)
        b += text(340, y + 24, '底稿，越写越多', 'fg', 15)
    else: b += book(76, y + 3, [['', ''], ['', '']], 16, 15.5) + text(124, y + 24, '本子，大小不变', 'muted', 15)
figs['fig15'] = fig(480, 196, '四层一组，三层用本子，一层留全部底稿', b, '图 15　写到第 12 个 token 时，四层手里各有什么。下面三层各一个本子，第 4 层把 12 份 k、v 都留着。')

# 图 16：混合之后，多早的内容还找得回来
b = ''; xs = [70 + i*50 for i in range(8)]; Y = lambda p: 206 - p*176
for p in (0, .25, .5, .75, 1): b += line(70, Y(p), 420, Y(p), 'line', 1) + text(62, Y(p) + 5, pc0(p), 'muted', 15, 'end')
for x, a in zip(xs, AGES): b += text(x, 228, str(a), 'muted', 15, 'middle')
b += text(420, 252, '问的那条，后面又写了几条', 'muted', 15, 'end') + line(70, Y(.1), 420, Y(.1), 'muted', 1.3, '4 5') + text(76, Y(.1) - 7, '瞎猜 10%', 'muted', 15)
for g, c in ((0, 'muted'), (1, 'accent')):
    b += poly(list(zip(xs, map(Y, HYB[g]))), c, 2.8)
    for x, p in zip(xs, HYB[g]): b += circ(x, Y(p), 3.6, c)
b += text(206, Y(.42), '4 层都是本子', 'fg', 16, weight=600) + text(xs[-1], Y(1) - 10, '3 层本子 + 1 层全看', 'accent', 16, 'end', weight=600)
figs['fig16'] = fig(480, 262, '四层都是本子时，早写的内容读不回来；换一层全看以后都找得回来', b, '图 16　128 条里挑一条来问，四层读出来的加在一起作答（示意：32 维，α = 0.95，每层的 k 各自随机，平均 400 次）。')

# 图 17：按块并行
b = ''; cs = 17; y0 = 34
for c in range(3):
    x = 74 + c*142; b += text(x + 2*cs, 20, f'第 {c+1} 块', 'fg', 15, 'middle', weight=600)
    for i in range(4):
        for j in range(4): b += rect(x + j*cs + 1, y0 + i*cs + 1, cs - 2, cs - 2, 'ok', 2, .6) if j <= i else box(x + j*cs + 1.5, y0 + i*cs + 1.5, cs - 3, cs - 3, 'line', 1, 2)
    b += arrow(x + 2*cs, y0 + 4*cs + 6, x + 2*cs, y0 + 4*cs + 34, 'muted', 1.8)
    b += text(x + 2*cs, y0 + 4*cs + 104, f'{c*4+1} – {c*4+4}', 'muted', 15, 'middle')
for c in range(4):
    x = 20 + c*142 if c else 14; xb = 74 + (c-1)*142 + 2*cs - 17 if c else 14
    b += book(xb, y0 + 4*cs + 40, [['', ''], ['', '']], 17, 17)
    if c < 3: b += arrow(xb + 38, y0 + 4*cs + 57, 74 + c*142 + 2*cs - 21, y0 + 4*cs + 57, 'accent', 2)
b += text(31, y0 + 4*cs + 104, '空的', 'muted', 15, 'middle')
figs['fig17'] = fig(480, y0 + 4*cs + 118, '12 个 token 分成 3 块，块内一次算完，块之间只传一个本子', b, '图 17　12 个 token 分成 3 块。绿格子是块内要两两算的，可以同时算；块与块之间只递一个本子（蓝箭头）。')

# 图 18：公开模型的层数
b = text(150, 20, '本子', 'accent', 15, weight=600) + text(438, 20, '全看', 'fg', 15, 'end', weight=600) + text(396, 20, '挑着看', 'ok', 15, 'end', weight=600)
for r, (nm, dt, l, f, kind) in enumerate(REAL):
    y = 32 + r*34; w = 288; wl = w*l/(l+f)
    b += text(142, y + 18, nm, 'fg', 15, 'end') + rect(150, y + 2, wl - 1, 22, 'accent', 3, .75) + rect(150 + wl + 1, y + 2, w - wl - 1, 22, 'muted' if kind == 'full' else 'ok', 3, .75)
    b += f'<text x="158" y="{y+18}" font-size="15" font-weight="600" style="fill:var(--paper)">{l} 层</text>' + text(446, y + 18, str(f), 'fg', 15)
figs['fig18'] = fig(480, 32 + len(REAL)*34 + 6, '七个公开模型里本子层与其余层的层数', b, '图 18　按时间从早到晚。蓝色是用本子的层，右边是另外那几层：灰色把每个 token 都看一遍，绿色只挑一部分看（上一讲的办法）。右边的数是它的层数。')

# ———— 写出 ————
toy = {'notes': NOTES, 'K': K, 'V': V, 'qs': [{'n': a, 'q': Q[a], 't': TRUE[a]} for a in Q],
       'real': {'Kimi Linear 48B': {'L': 27, 'lin': 20, 'book': KLBOOK, 'per': 576}, 'Nemotron 3 Nano': {'L': 29, 'lin': 23, 'book': 64*64*128, 'per': 2*2*128}, 'Qwen3.5-397B': {'L': 60, 'lin': 45, 'book': 64*128*128, 'per': 2*2*256}, 'Kimi K3': {'L': 93, 'lin': 69, 'book': 96*128*128, 'per': 576}}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
labp = ROOT / 'public/labs' / SLUG / 'index.html'
if labp.exists():
    h = labp.read_text(encoding='utf-8')
    h2 = re.sub(r'/\*TOY\*/[\s\S]*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', h)
    if h2 != h: labp.write_text(h2, encoding='utf-8')
srcp = HERE / 'article.src.md'
if srcp.exists():
    src = srcp.read_text(encoding='utf-8')
    for k in sorted(figs, key=lambda s: -len(s)): src = src.replace('{{' + k + '}}', figs[k])
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', str(v)).replace('{{m:' + k + '}}', str(v).replace(',', '{,}'))   # m: 放在公式里的，千分位逗号不留空
    left = re.findall(r'\{\{[^}]*\}\}', src); assert not left, left
    (ROOT / 'src/content/blog' / f'{SLUG}.md').write_text(src, encoding='utf-8')
if __name__ == '__main__':
    print('ok'); print(json.dumps(N, ensure_ascii=False))
