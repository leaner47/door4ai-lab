"""稀疏注意力一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/sparse-attention/toy.py
  → 生成 src/content/blog/sparse-attention.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/sparse-attention/toy.json，并把同一份数据写进实验页 /*TOY*/…/*END*/ 之间
12 个 token 的 q、k、v 与索引器、合并权重都是为手算设计的示意值；真实模型的层数、窗口、k 取自各自的 config.json 与技术报告。
"""
import math, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 第一部分：12 个 token ————
T = ['你好', '密码 7', '今天', '下雨', '路上', '有点', '堵', '我在', '房间 3', '等你', '对了', '密码是']
N_ = len(T); CLUE, DIS, ME = 1, 8, 11                      # 下标从 0 开始：第 2、9、12 个
# k 的 4 个数：和密码有关 / 有数字 / 和地点有关 / 和天气路况有关（示意）
K = [(0,0,0,0), (2,2,0,0), (0,0,0,1), (0,0,0,2), (0,0,1,1), (0,0,0,0), (0,0,0,2), (0,0,1,0), (0,2,2,0), (0,0,0,0), (0,0,0,0), (0,0,0,0)]
V = [(0,0)] * N_; V[CLUE] = (1, 0); V[DIS] = (0, 1)        # v 的 2 个数：像「7」、像「3」
Q = (2, 2, 0, 0); DK = 4
dot = lambda a, b: sum(p * q for p, q in zip(a, b))
S = [dot(Q, k) / math.sqrt(DK) for k in K]
assert S == [0, 4, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0]

def attend(scores, vals, sink=None):
    """scores、vals 一一对应；返回指数、总和、份额、输出"""
    e = [math.exp(s) for s in scores]; tot = sum(e) + (math.exp(sink) if sink is not None else 0)
    w = [x / tot for x in e]
    return dict(e=e, sum=tot, w=w, o=[sum(p * v[i] for p, v in zip(w, vals)) for i in (0, 1)])
def only(idx, sink=None): return attend([S[i] for i in idx], [V[i] for i in idx], sink)
W = 4; KTOP = 2; M = 4
FULL = only(range(N_)); WIN = only(range(N_ - W, N_))
rank = sorted(range(N_), key=lambda i: -S[i])
TOPK = only(rank[:KTOP]); assert rank[:2] == [CLUE, DIS]
SINK = 3; FULLs = only(range(N_), SINK); WINs = only(range(N_ - W, N_), SINK)
# FlashAttention 式的分块累加：前 6 个、后 6 个各算一遍分子与分母
def part(idx): e = [math.exp(S[i]) for i in idx]; return sum(e), [sum(x * V[i][d] for x, i in zip(e, idx)) for d in (0, 1)]
PA, PB = part(range(6)), part(range(6, 12))
assert abs((PA[1][0] + PB[1][0]) / (PA[0] + PB[0]) - FULL['o'][0]) < 1e-12

# ———— 第二部分：数格子、数份数 ————
tri = lambda n: n * (n + 1) // 2
def win_pairs(n, w): return sum(min(t, w) for t in range(1, n + 1))
assert win_pairs(12, 4) == 42 == 12 * 4 - 4 * 3 // 2 and tri(12) == 78
topk_pairs = lambda n, k: win_pairs(n, k)
def merge_pairs(n, m, k, w): return sum(min(t, w) + min(k, (t - 1) // m) for t in range(1, n + 1))
BIG, BW_ = 100_000, 1024
MIX_P = 5 * win_pairs(12, 4) + tri(12); MIX_S = 5 * W + 12

# ———— 第三部分：叠层传话（每层把窗口里的份额平分，示意） ————
def relay(n, w, L):
    """第 n 个 token 经过 L 层窗口注意力（窗口内平分）后，每个输入 token 占多少"""
    row = [0.0] * n; row[n - 1] = 1.0
    for _ in range(L):
        new = [0.0] * n
        for i, p in enumerate(row):
            if p:
                lo = max(0, i - w + 1)
                for j in range(lo, i + 1): new[j] += p / (i - lo + 1)
        row = new
    return row
RL = {L: relay(12, 4, L) for L in (1, 2, 3, 4)}
assert RL[3][CLUE] == 0 and RL[4][CLUE] > 0
RLX = {L: relay(12, 4, L)[CLUE] for L in range(1, 25)}; BEST = max(RLX, key=RLX.get); assert BEST == 7     # 传到最多的层数
one = 0.25 ** 4; last3 = 0.25 ** 3 / 3
assert abs(RL[4][CLUE] - (9 * one + last3)) < 1e-12

# ———— 第四部分：索引器（每个 token 2 个数，示意） ————
IA = (1.5, 0.5)                                           # 「密码是」的索引查询
IB = [(0.1,0), (2,1), (0.1,0), (0.2,0), (0,0.2), (0,0.1), (0.2,0), (0.1,0.1), (0,2), (0.1,0), (0.2,0.1), (0,0)]
IS = [max(0, dot(IA, b)) for b in IB]
irank = sorted(range(N_), key=lambda i: -IS[i]); assert irank[:2] == [CLUE, DIS]
# 学着像真注意力：直接改 12 个分数，每步朝「份额更接近」的方向走（KL 对分数的梯度 = 自己的份额 − 标准份额）
def softmax(z): e = [math.exp(v - max(z)) for v in z]; s = sum(e); return [v / s for v in e]
z = [0.0] * N_; ETA = 1.0; TRAIN = [softmax(z)]
for _ in range(60):
    p = softmax(z); z = [z[i] - ETA * (p[i] - FULL['w'][i]) for i in range(N_)]; TRAIN.append(softmax(z))

# ———— 第五部分：先合并再挑 ————
Z4 = [0, 4, 0, 0]                                         # 第 1 块四个 token 的合并打分（学好以后，示意）
CW = softmax(Z4)
def merge(idx, ws): return ([sum(w * K[i][d] for w, i in zip(ws, idx)) for d in range(4)], [sum(w * V[i][d] for w, i in zip(ws, idx)) for d in (0, 1)])
def csa(ws):
    k1, v1 = merge(range(4), ws); k2, v2 = merge(range(4, 8), [.25] * 4)
    s1, s2 = dot(Q, k1) / 2, dot(Q, k2) / 2
    idx = list(range(8, 12))
    r = attend([s1] + [S[i] for i in idx], [v1] + [V[i] for i in idx])
    return dict(k=k1, v=v1, s=s1, s2=s2, **r)
AVG, LEARN = csa([.25] * 4), csa(CW)
assert AVG['o'][0] < AVG['o'][1] and LEARN['o'][0] > LEARN['o'][1] and LEARN['s2'] == 0

# ———— 第六部分：真实模型 ————
CTX = 131072; MIL = 1048576
# 层数与参数：各模型 config.json；MiMo 的层排法同时见技术报告表 1；V4 的层排法见 config 的 compress_ratios（末尾一项是多 token 预测层，不算在 43 / 61 层里）
v4f = [0, 0] + [4, 128] * 20 + [4]; assert len(v4f) == 43
v4p = [128, 128] + [4, 128] * 29 + [4]; assert len(v4p) == 61
REAL = {
    'Gemma 3 27B':     dict(L=62, win=52, full=10, w=1024),
    'gpt-oss-120b':    dict(L=36, win=18, full=18, w=128),
    'MiMo-V2-Flash':   dict(L=48, win=39, full=9, w=128),
    'DeepSeek-V3.2':   dict(L=61, pick=61, k=2048),
    'GLM-5':           dict(L=78, pick=78, k=2048),
    'DeepSeek-V4-Flash': dict(L=43, only=v4f.count(0), csa=v4f.count(4), hca=v4f.count(128), k=512, w=128),
    'DeepSeek-V4-Pro': dict(L=61, only=0, csa=v4p.count(4), hca=v4p.count(128), k=1024, w=128)}
def ledger(m, n):
    """最后一个 token 在所有层里合计：认真看几份、便宜扫几份、存几份（单位：份·层）"""
    r = REAL[m]; look = scan = store = 0
    if 'full' in r:
        a = min(n, r['w']); look = r['win'] * a + r['full'] * n; store = look
    elif 'pick' in r:
        look = r['L'] * min(n, r['k']); scan = store = r['L'] * n
    else:
        w = min(n, r['w']); look = r['only'] * w + r['csa'] * (min(r['k'], n // 4) + w) + r['hca'] * (n // 128 + w)
        scan = r['csa'] * (n // 4); store = r['only'] * w + r['csa'] * (n // 4 + w) + r['hca'] * (n // 128 + w)
    return look, scan, store, r['L'] * n
G3 = 2 * 16 * 128 * 2                                     # Gemma 3 27B 每层每 token 字节数（16 个 KV 头 × 128，bf16）
L8 = 2 * 32 * 8 * 128 * 2                                 # Llama-3.1-8B 每 token 字节数
# DSA 一对要做多少次乘法（推算）：索引器 64 个头 × 128 个数；真注意力按 MLA 的共用潜向量算：128 个头 ×（512 + 64）打分，再 × 512 取内容
IX, MAIN = 64 * 128, 128 * 576 + 128 * 512
dsa_full, dsa_pick = tri(CTX) * MAIN, tri(CTX) * IX + topk_pairs(CTX, 2048) * MAIN
# V4-Flash 每 token 的字节数：一份 512 个数，其中 64 个 16 位、448 个 8 位
ENT = 448 + 64 * 2
V4B = v4f.count(4) * ENT / 4 + v4f.count(128) * ENT / 128; GQA8 = 43 * 2 * 8 * 128 * 2

# ———— 数字 ————
f3 = lambda v: f'{v:.3f}'
pt = lambda v, d=1: f'{v*100:.{d}f}%'
ptm = lambda v, d=1: f'{v*100:.{d}f}\\%'
cm = lambda v: f'{v:,}'
cmt = lambda v: f'{v:,}'.replace(',', '{,}')
N = {
    'e4': f3(math.exp(4)), 'e2': f3(math.exp(2)), 'fsum': f3(FULL['sum']), 'fc': pt(FULL['w'][CLUE]), 'fd': pt(FULL['w'][DIS]),
    'f1': pt(FULL['w'][0]), 'f10': pt(10 / FULL['sum']), 'fo1': f3(FULL['o'][0]), 'fo2': f3(FULL['o'][1]),
    'fc_m': ptm(FULL['w'][CLUE]), 'fd_m': ptm(FULL['w'][DIS]), 'f1_m': ptm(FULL['w'][0]),
    'pa0': f3(PA[0]), 'pb0': f3(PB[0]), 'pa1': f3(PA[1][0]), 'pb2': f3(PB[1][1]),
    'wsum': f3(WIN['sum']), 'wd': pt(WIN['w'][0]), 'wd_m': ptm(WIN['w'][0]), 'w1': pt(WIN['w'][1]), 'w1_m': ptm(WIN['w'][1]), 'wo2': f3(WIN['o'][1]),
    'tsum': f3(TOPK['sum']), 'tc': pt(TOPK['w'][0]), 'td': pt(TOPK['w'][1]), 'tc_m': ptm(TOPK['w'][0]), 'td_m': ptm(TOPK['w'][1]), 'to1': f3(TOPK['o'][0]), 'to2': f3(TOPK['o'][1]),
    'e3': f3(math.exp(3)), 'sfsum': f3(FULLs['sum']), 'swsum': f3(WINs['sum']), 'sfc': pt(FULLs['w'][CLUE]), 'swd': pt(WINs['w'][0]), 'sfc_m': ptm(FULLs['w'][CLUE]), 'swd_m': ptm(WINs['w'][0]),
    'big_full': cmt(tri(BIG)), 'big_win': cmt(win_pairs(BIG, BW_)), 'big_x': f'{tri(BIG)/win_pairs(BIG, BW_):.0f}',
    'mixp': str(MIX_P), 'mixp0': str(6 * 78), 'mixppc': pt(MIX_P / (6 * 78)), 'mixs': str(MIX_S), 'mixspc': pt(MIX_S / 72),
    'one': pt(one, 2), 'one_m': ptm(one, 2), 'last3': pt(last3, 2), 'last3_m': ptm(last3, 2), 'nine_m': ptm(9 * one, 2), 'rl4': pt(RL[4][CLUE]), 'rl4_m': ptm(RL[4][CLUE]), 'rl7': pt(RLX[7]),
    'ic': f'{IS[CLUE]:g}', 'id': f'{IS[DIS]:g}', 'imax': f'{max(s for i, s in enumerate(IS) if i not in (CLUE, DIS)):g}',
    'tk_pairs': str(topk_pairs(12, 2)), 'mg_pairs': str(merge_pairs(12, 4, 1, 4)),
    'tr0': pt(TRAIN[0][0]), 'tr0_m': ptm(TRAIN[0][0]), 'tr60': pt(TRAIN[60][CLUE]), 'tr10': pt(TRAIN[10][CLUE]),
    'cw2': pt(CW[1]), 'cw1': pt(CW[0]), 'cw2n': f3(CW[1]), 'cw1n': f3(CW[0]), 'cwsum': f3(sum(math.exp(v) for v in Z4)), 'ck': f3(LEARN['k'][0]), 'cdot': f3(dot(Q, LEARN['k'])), 'cs': f3(LEARN['s']), 'ce': f3(LEARN['e'][0]),
    'csum': f3(LEARN['sum']), 'cshare': pt(LEARN['w'][0]), 'csharen': f3(LEARN['w'][0]), 'co1': f3(LEARN['o'][0]), 'co2': f3(LEARN['o'][1]),
    'asum': f3(AVG['sum']), 'ae': f3(AVG['e'][0]), 'ashare': pt(AVG['w'][0]), 'asharen': f3(AVG['w'][0]), 'ao1': f3(AVG['o'][0]), 'ao2': f3(AVG['o'][1]),
    'gb128': f'{L8*CTX/1e9:.1f}', 'gb1m': f'{L8*MIL/1e9:.0f}', 'pair1m': cmt(tri(MIL)),
    'g_all': cmt(62 * CTX), 'g_mix': cmt(10 * CTX + 52 * 1024), 'g_pc': pt((10 * CTX + 52 * 1024) / (62 * CTX)), 'g_pc_m': ptm((10 * CTX + 52 * 1024) / (62 * CTX)),
    'g_gb0': f'{62*CTX*G3/1e9:.1f}', 'g_gb1': f'{(10*CTX+52*1024)*G3/1e9:.1f}',
    'six_pc': pt((CTX + 5 * 1024) / (6 * CTX)),
    'ix': cmt(IX), 'main': cmt(MAIN), 'ixx': f'{MAIN/IX:.0f}', 'dsax': f'{dsa_full/dsa_pick:.0f}',
    'dk_full': f'{tri(CTX)/1e8:.1f}', 'dk_pick': f'{topk_pairs(CTX, 2048)/1e8:.2f}', 'dk_x': f'{tri(CTX)/topk_pairs(CTX, 2048):.0f}',
    'warm_tok': f'{1000*16*CTX/1e9:.1f}', 'joint_tok': f'{15000*480*CTX/1e9:,.1f}',
    'c4': cmt(MIL // 4), 'c128': cmt(MIL // 128), 'v4b': f'{V4B:,.0f}', 'v4gb': f'{V4B*MIL/1e9:.1f}', 'gqgb': f'{GQA8*MIL/1e9:.0f}', 'v4pc': pt(V4B / GQA8),
    'n_csa': str(v4f.count(4)), 'n_hca': str(v4f.count(128)), 'p_csa': str(v4p.count(4)), 'p_hca': str(v4p.count(128)),
}
lk, sc_, st, al = ledger('DeepSeek-V4-Flash', MIL)
N.update({'v4st': cmt(st), 'v4all': cmt(al), 'v4stpc': pt(st / al), 'v4stpc_m': ptm(st / al), 'v4csa_s': cmt(v4f.count(4) * (MIL // 4 + 128)), 'v4hca_s': cmt(v4f.count(128) * (MIL // 128 + 128)), 'v4only_s': cmt(2 * 128)})
sm = lambda v: ('不到 0.1%' if v < .0005 else pt(v))
def realrow(m):
    a, b, c, d = ledger(m, CTX)
    return f'| {m} | {pt(a/d)} | {pt(c/d)} |'
N['realtable'] = '\n'.join(realrow(m) for m in REAL)
for m, key in (('gpt-oss-120b', 'oss'), ('MiMo-V2-Flash', 'mimo'), ('DeepSeek-V3.2', 'v32'), ('DeepSeek-V4-Flash', 'v4')):
    a, b, c, d = ledger(m, CTX); N[key + '_look'] = pt(a / d); N[key + '_store'] = pt(c / d)

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, o=None): return f'style="fill:var(--{v})' + (f';fill-opacity:{o}' if o is not None else '') + '"'
def S_(v, w=2, dash=None, o=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{f";stroke-opacity:{o}" if o is not None else ""};fill:none"'
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{s}</text>'
def rect(x, y, w, h, col, rx=3, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" rx="{rx}" {C(col, o)}/>'
def box(x, y, w, h, col='line', sw=1.5, rx=3, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def line(x1, y1, x2, y2, col, w=2, dash=None, o=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash, o)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, o=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*.8, y2 - L*math.sin(ang)*.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w, None, o) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col, o)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
TC = lambda i: 'accent' if i == CLUE else 'warn' if i == DIS else 'fg'
figs = {}

# 格子图：行 = 提问的 token，列 = 被看的 token
def grid(seen, col, note, mark=None):
    cs, x0, y0 = 22, 104, 34; b = ''
    b += text(x0 + CLUE*cs + cs/2, 24, T[CLUE], 'accent', 15, 'middle', weight=600) + text(x0 + DIS*cs + cs/2, 24, T[DIS], 'warn', 15, 'middle', weight=600)
    b += text(x0 + 12*cs + 14, 24, '看几个', 'muted', 15)
    for i in range(12):
        y = y0 + i*cs; cnt = 0
        b += text(x0 - 10, y + 16.5, T[i], TC(i), 15, 'end', weight=600 if i in (CLUE, DIS, ME) else None)
        for j in range(i + 1):
            on = seen(i, j); cnt += on
            b += rect(x0 + j*cs + 1.5, y + 1.5, cs - 3, cs - 3, col, 3, .62) if on else box(x0 + j*cs + 2, y + 2, cs - 4, cs - 4, 'line', 1.2)
        b += text(x0 + 12*cs + 38, y + 16.5, str(cnt), col if col == 'ok' else 'fg', 15, 'middle')
    yb = y0 + 12*cs
    b += box(x0 - .5, yb - cs - .5, 12*cs + 1, cs + 1, 'fg', 1.8, 4)
    if mark: b += mark(x0, y0, cs)
    b += text(x0 + 6*cs, yb + 25, note, 'fg', 16, 'middle', weight=600)
    return b, yb + 38
b, h = grid(lambda i, j: 1, 'muted', '1 + 2 + … + 12 = 78 格')
figs['fig1'] = fig(480, h, '12 个 token 的注意力格子图，每行看自己和前面所有 token，一共 78 格', b, '图 1　一行是一个 token 在提问，一列是一个被看的 token，一格就是一对。框起来的是最后一个 token「密码是」，它要看 12 个。')

# 第 12 个 token 的份额
def shares(vis, res, vals_e, tail, cap, label, ghost=None):
    x0, xs, xb, h0, rh = 84, 122, 190, 34, 23; b = ''
    b += text(xs, 22, '分数', 'muted', 15, 'middle') + text(xb, 22, '份额', 'muted', 15)
    wd = dict(zip(vis, res['w']))
    for i in range(12):
        y = h0 + i*rh; on = i in wd
        b += text(x0, y + 16, T[i], TC(i) if on else 'muted', 15, 'end', weight=600 if on and i in (CLUE, DIS) else None)
        if on:
            b += text(xs, y + 16, f'{S[i]:g}', TC(i), 15, 'middle')
            wv = 205 * wd[i]; b += rect(xb, y + 3, max(wv, 2), rh - 7, TC(i) if i in (CLUE, DIS) else 'muted', 3, None if i in (CLUE, DIS) else .6)
            b += text(xb + max(wv, 2) + 7, y + 16, pt(wd[i]), TC(i) if i in (CLUE, DIS) else 'muted', 15, weight=600 if i in (CLUE, DIS) else None)
        else:
            b += text(xs, y + 16, '—', 'muted', 15, 'middle') + text(xb, y + 16, '没看', 'muted', 15)
    H = h0 + 12*rh + 30
    b += text(x0, H - 9, '写出', 'fg', 16, 'end', weight=600) + text(xs, H - 9, tail[0], tail[1], 18, 'middle', weight=700)
    b += text(xb, H - 9, tail[2], 'fg', 15)
    return fig(480, H, label, b, cap)
figs['fig2'] = shares(list(range(12)), FULL, None, ('7', 'accent', f'像 7：{N["fo1"]}　像 3：{N["fo2"]}'),
                      '图 2　全看时，最后一个 token 把份额分给了谁。看蓝色：线索拿走四分之三。', '全看时第 12 个 token 的份额，密码 7 拿 75.8%')

# 图 3：窗口
def mk(x0, y0, cs):
    x, y = x0 + CLUE*cs, y0 + ME*cs
    return box(x + 2, y + 2, cs - 4, cs - 4, 'accent', 2.2) + line(x + 6, y + 6, x + cs - 6, y + cs - 6, 'accent', 2) + line(x + cs - 6, y + 6, x + 6, y + cs - 6, 'accent', 2)
b, h = grid(lambda i, j: i - j < W, 'ok', '1 + 2 + 3 + 4 × 9 = 42 格', mk)
figs['fig3'] = fig(480, h, '窗口为 4 的格子图，每行只看最近 4 个，一共 42 格，最后一行看不到第 2 个 token', b, '图 3　绿色是要算的格子，空心格子不算了。看最后一行打叉的地方：「密码 7」在窗口外面。')
figs['fig4'] = shares([8, 9, 10, 11], WIN, None, ('3', 'warn', f'像 7：0　像 3：{N["wo2"]}'),
                      '图 4　只看最近 4 个。线索没了，橙色的「房间 3」拿走七成，写出来的是 3。', '窗口为 4 时第 12 个 token 的份额，房间 3 拿 71.1%')

# 图 5：叠层传话
x0, dx, y0, dy = 92, 33, 26, 56; b = ''
nx = lambda j: x0 + j*dx; ny = lambda l: y0 + (4 - l)*dy
reach = {4: {11}}
for l in (3, 2, 1, 0): reach[l] = {j for i in reach[l+1] for j in range(max(0, i-3), i+1)}
for l in (4, 3, 2, 1):
    for i in sorted(reach[l]):
        for j in range(max(0, i-3), i+1): b += line(nx(i), ny(l), nx(j), ny(l-1), 'ok', 1.1, None, .38)
path = [11, 10, 7, 4, 1]
for l in range(4): b += line(nx(path[l]), ny(4-l), nx(path[l+1]), ny(3-l), 'accent', 3.4)
for l in range(5):
    b += text(x0 - 22, ny(l) + 5, '输入' if l == 0 else f'第 {l} 层', 'muted', 15, 'end')
    for j in range(12):
        on = j in reach[l]; onp = path[4-l] == j
        c = 'accent' if onp else 'ok' if on else 'line'
        b += f'<circle cx="{nx(j)}" cy="{ny(l)}" r="{6.5 if onp else 5}" {C(c)}/>'
for j in range(12): b += text(nx(j), ny(0) + 26, str(j+1), 'accent' if j == CLUE else 'fg' if j == ME else 'muted', 15, 'middle', weight=600 if j in (CLUE, ME) else None)
b += text(nx(1), ny(0) + 48, '密码 7', 'accent', 15, 'middle', weight=600) + text(nx(11) + 14, ny(0) + 48, '密码是', 'fg', 15, 'end', weight=600)
figs['fig5'] = fig(480, ny(0) + 60, '窗口为 4 时叠 4 层，信息从第 2 个 token 经过第 5、8、11 个传到第 12 个', b,
                   '图 5　每层只能往回看 3 个。绿线是第 4 层的「密码是」能听到的所有来路；蓝线是其中一条：第 2 个传给第 5 个，再传给第 8、第 11、第 12 个。')

# 图 6：六层里各存几份
b = ''; x0, cs, rh = 78, 24, 32
for r in range(6):
    l = 6 - r; y = 12 + r*rh; full = l == 6
    b += text(x0 - 10, y + 18, f'第 {l} 层', 'fg', 15, 'end', weight=600 if full else None)
    for j in range(12):
        on = full or j >= 8
        b += (rect(x0 + j*cs + 1.5, y + 2, cs - 3, 22, 'accent' if full and j == CLUE else 'muted' if full else 'ok', 3, None if full and j == CLUE else .62) if on else box(x0 + j*cs + 2, y + 2.5, cs - 4, 21, 'line', 1.2))
    b += text(x0 + 12*cs + 12, y + 18, f'{12 if full else 4} 份', 'fg' if full else 'ok', 15) + (text(x0 + 12*cs + 54, y + 18, '全看', 'muted', 15) if full else '')
y = 12 + 6*rh
for j in (1, 8, 11): b += text(x0 + j*cs + cs/2, y + 16, str(j+1), TC(j), 15, 'middle', weight=600)
b += text(x0 + 12*cs + 12, y + 16, f'共 {MIX_S} 份', 'fg', 15, weight=600)
figs['fig6'] = fig(480, y + 28, '五层窗口配一层全看时每层存几份 k、v', b, '图 6　写到第 12 个 token 时，每一层手里还留着哪些 k、v。五层窗口各留 4 份，只有第 6 层把 12 份都留着，蓝色的线索就在那里。')

figs['fig7'] = shares([1, 8], TOPK, None, ('7', 'accent', f'像 7：{N["to1"]}　像 3：{N["to2"]}'),
                      '图 7　只留分数最高的 2 个。远处的线索还在，写出来的还是 7。', '只看分数最高的 2 个时的份额，密码 7 拿 88.1%')

# 图 8：索引器 → 挑 → 真注意力
b = ''; x0, dx = 92, 32; base = 122; sc = 78 / max(IS)
b += text(66, base - 40, '便宜的', 'fg', 15, 'end') + text(66, base - 20, '分数', 'fg', 15, 'end')
for i in range(12):
    x = x0 + i*dx; top = i in (CLUE, DIS); hh = max(IS[i]*sc, 1.5)
    b += rect(x - 10, base - hh, 20, hh, TC(i) if top else 'muted', 2, None if top else .6)
    b += text(x, base - hh - 7, f'{IS[i]:.2g}' if IS[i] else '0', TC(i) if top else 'muted', 14, 'middle', weight=600 if top else None)
    b += text(x, base + 20, str(i+1), TC(i) if top else 'muted', 15, 'middle', weight=600 if top else None)
b += line(x0 - 16, base, x0 + 11*dx + 16, base, 'line', 1.5)
yb = 214
b += arrow(x0 + CLUE*dx, base + 28, 190, yb - 6, 'accent') + arrow(x0 + DIS*dx, base + 28, 300, yb - 6, 'warn')
b += text(245, 172, '只留 2 个', 'fg', 15, 'middle')
b += box(120, yb, 250, 62, 'fg', 1.6, 8)
b += text(190, yb + 24, '密码 7', 'accent', 15, 'middle', weight=600) + text(300, yb + 24, '房间 3', 'warn', 15, 'middle', weight=600)
b += text(190, yb + 48, N['tc'], 'accent', 15, 'middle') + text(300, yb + 48, N['td'], 'warn', 15, 'middle')
b += text(108, yb + 26, '真正的', 'fg', 15, 'end') + text(108, yb + 46, '注意力', 'fg', 15, 'end') + arrow(372, yb + 31, 412, yb + 31, 'fg') + text(430, yb + 38, '7', 'accent', 20, 'middle', weight=700)
figs['fig8'] = fig(480, yb + 74, '索引器给 12 个 token 打便宜的分，挑出 2 个再做真正的注意力', b, '图 8　上面一排是索引器打的分，每个 token 都打，但很便宜。只有最高的两个进下面的框，用完整的 k、v 再算一遍。')

# 图 9：索引器学着像真注意力
b = ''; X = lambda s: 62 + s*6.2; Y = lambda p: 232 - p*240
for p in (0, .2, .4, .6, .8): b += line(62, Y(p), 434, Y(p), 'line', 1) + text(54, Y(p) + 5, f'{p*100:.0f}%', 'muted', 15, 'end')
for s in (0, 20, 40, 60): b += text(X(s), 254, str(s), 'muted', 15, 'middle')
b += text(434, 276, '训练步数', 'muted', 15, 'end')
for i in (CLUE, DIS):
    b += line(62, Y(FULL['w'][i]), 434, Y(FULL['w'][i]), TC(i), 1.6, '5 4')
    b += f'<polyline points="{" ".join(f"{X(s):.1f},{Y(TRAIN[s][i]):.1f}" for s in range(61))}" {S_(TC(i), 2.8)}/>'
b += text(300, Y(.8) - 7, f'标准答案 {N["fc"]}', 'accent', 15) + text(300, Y(FULL['w'][DIS]) - 9, f'标准答案 {N["fd"]}', 'warn', 15)
b += text(X(20) + 4, Y(.65), '给「密码 7」的份额', 'accent', 15) + text(X(9), Y(.2) - 7, '给「房间 3」的份额', 'warn', 15)
figs['fig9'] = fig(480, 284, '索引器的份额随训练步数向真注意力的份额靠拢', b, '图 9　虚线是真注意力算出的份额，实线是索引器自己的份额。一开始 12 个 token 各 8.3%，60 步之后，两条实线都贴住了虚线。')

# 图 10：先合并
b = ''; x0, cs = 60, 34; yT = 78
for i in range(12):
    x = x0 + i*cs; c = TC(i) if i in (CLUE, DIS) else ('ok' if i >= 8 else 'muted')
    if i < 4:
        hh = 46 * CW[i]; b += rect(x + 7, yT - 8 - hh, cs - 14, hh, 'accent' if i == CLUE else 'muted', 2, None if i == CLUE else .6)
        if i in (0, 1, 2, 3): b += text(x + cs/2, yT - 14 - hh, f'{CW[i]*100:.1f}%', 'accent' if i == CLUE else 'muted', 13.5, 'middle')
    b += rect(x + 2, yT, cs - 4, 28, c, 4, None if i in (CLUE, DIS) else .55) + f'<text x="{x+cs/2:.1f}" y="{yT+20}" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--{"paper" if i in (CLUE, DIS) else "fg"})">{i+1}</text>'
b += text(52, yT + 19, 'token', 'muted', 15, 'end') + text(52, yT - 22, '权重', 'muted', 15, 'end')
yB = 164
for g, (nm, c) in enumerate((('第 1 块', 'accent'), ('第 2 块', 'muted'))):
    xa = x0 + g*4*cs; xc = xa + 2*cs
    for j in range(4): b += line(xa + j*cs + cs/2, yT + 30, xc + (j - 1.5)*10, yB - 3, c, 1.4, None, .8)
    b += rect(xc - 34, yB, 68, 28, c, 5, .85 if c == 'accent' else .45) + f'<text x="{xc:.1f}" y="{yB+20}" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--{"paper" if c == "accent" else "fg"})">{nm}</text>'
for i in range(8, 12):
    x = x0 + i*cs; b += line(x + cs/2, yT + 30, x + cs/2, yB - 3, 'ok', 1.4, None, .8)
    b += rect(x + 2, yB, cs - 4, 28, 'warn' if i == DIS else 'ok', 4, None if i == DIS else .55) + f'<text x="{x+cs/2:.1f}" y="{yB+20}" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--{"paper" if i == DIS else "fg"})">{i+1}</text>'
b += text(52, yB + 19, '存', 'muted', 15, 'end')
yA = yB + 56
b += text(x0 + 2*cs, yA, f'分数 {LEARN["s"]:.2f}，挑中', 'accent', 15, 'middle', weight=600) + text(x0 + 6*cs, yA, '分数 0，不看', 'muted', 15, 'middle') + text(x0 + 10*cs, yA, '窗口，原样留着', 'ok', 15, 'middle')
figs['fig10'] = fig(480, yA + 14, '前 8 个 token 每 4 个合成一份，最近 4 个原样留着，存 6 份', b, '图 10　前 8 个 token 每 4 个合成 1 份，最近 4 个不合并，12 份变成 6 份。柱子是合并时的权重：「密码 7」占了 94.8%。')

# 图 11：五种办法的答案
rows = [('全看', FULL['o']), ('窗口 4', WIN['o']), ('挑 2 个', TOPK['o']), ('平均合并', AVG['o']), ('学好的合并', LEARN['o'])]
b = text(112, 22, '像 7', 'accent', 15, weight=600) + text(270, 22, '像 3', 'warn', 15, weight=600) + text(432, 22, '写出', 'muted', 15, 'middle')
for r, (nm, o) in enumerate(rows):
    y = 34 + r*36
    b += text(100, y + 18, nm, 'fg', 15, 'end')
    b += rect(112, y + 3, 100*o[0], 21, 'accent') + text(112 + max(100*o[0], 1) + 6, y + 19, f3(o[0]) if o[0] else '0', 'accent', 15)
    b += rect(270, y + 3, 100*o[1], 21, 'warn') + text(270 + 100*o[1] + 6, y + 19, f3(o[1]), 'warn', 15)
    ok = o[0] > o[1]; b += text(432, y + 20, '7' if ok else '3', 'accent' if ok else 'warn', 18, 'middle', weight=700)
figs['fig11'] = fig(480, 34 + 5*36 + 6, '五种办法下最后一个 token 的输出对比', b, '图 11　同一个问题，五种看法各写出什么。蓝条比橙条长就写 7，反过来写 3。')

# 图 12：真实模型两笔账（128K，占全看的比例）
b = text(178, 22, '认真看的', 'accent', 15, weight=600) + text(334, 22, '存下来的', 'ok', 15, weight=600)
for r, m in enumerate(REAL):
    y = 34 + r*34; a, _, c, d = ledger(m, CTX)
    b += text(166, y + 18, m, 'fg', 15, 'end')
    for x, v, col in ((178, a/d, 'accent'), (334, c/d, 'ok')):
        b += box(x, y + 3, 90, 20, 'line', 1.2) + rect(x, y + 3, 90*v, 20, col) + text(x + 97, y + 19, pt(v) if v < .9995 else '100%', col, 15)
figs['fig12'] = fig(480, 34 + 7*34 + 6, '七个公开模型在 128K 长度时认真看的份数和存下来的份数占全看的比例', b, '图 12　长度 128K 时，和「每层都全看」相比还剩多少。空框是 100%。看蓝条和绿条：有的两样一起省，有的只省了一样。')

# ———— 输出 ————
toy = dict(tokens=T, S=S, V=V, K=K, Q=Q, w=W, ktop=KTOP, m=M, clue=CLUE, dis=DIS, z4=Z4, isc=[round(v, 6) for v in IS], sink=SINK, real=REAL, ctx=CTX)
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/sparse-attention/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8') if (HERE / 'article.src.md').exists() else ''
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
if src: (ROOT / 'src/content/blog/sparse-attention.md').write_text(src, encoding='utf-8')
if __name__ == '__main__':
    print(json.dumps(N, ensure_ascii=False, indent=0))
    print('IS', IS, '| relay', [round(v, 4) for v in RL[4]], '| 4B', V4B, GQA8)
    for s in (1, 5, 10, 20, 60): print(s, [round(TRAIN[s][i], 3) for i in (CLUE, DIS, 0)])
