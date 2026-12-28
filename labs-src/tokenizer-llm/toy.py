"""Token 一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。只用标准库。
运行：python3 labs-src/tokenizer-llm/toy.py
  → 生成 src/content/blog/tokenizer-llm.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/tokenizer-llm/toy.json，并抄进实验页 /*TOY*/…/*END*/ 之间
两条线：
  ① 四个英文词 low ×5 / lower ×2 / newest ×6 / widest ×3（Sennrich 等 2016 论文里的例子），真的跑 BPE；
  ② 「小猫坐在」走进 Llama-3-8B：编号由 llama3_ranks.json（公开词表的摘录）真算；GPT-2 与 GPT-4o 的切法由 tok.mjs 真算；
     参数量按公开 config.json 逐项乘出来；5 个候选的分数是示意。
"""
import math, json, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 第一条线：BPE 训练 ————
CORPUS = [('low', 5), ('lower', 2), ('newest', 6), ('widest', 3)]
def count_pairs(words):
    """words = [(片段列表, 次数)]；返回按先数到的顺序排的 {(a, b): {词序号: 次数}}"""
    where = {}
    for wi, (seg, f) in enumerate(words):
        for a, b in zip(seg, seg[1:]):
            where.setdefault((a, b), {}); where[(a, b)][wi] = where[(a, b)].get(wi, 0) + f
    return where
def merge(seg, a, b):
    out = []; i = 0
    while i < len(seg):
        if i + 1 < len(seg) and seg[i] == a and seg[i + 1] == b: out.append(a + b); i += 2
        else: out.append(seg[i]); i += 1
    return out
STATES = [[(list(w), f) for w, f in CORPUS]]; RULES = []; PAIRS = []
while True:
    wh = count_pairs(STATES[-1])
    PAIRS.append(wh)
    if not wh: break
    tot = {k: sum(v.values()) for k, v in wh.items()}
    best = max(tot, key=tot.get)                       # 并列时取先数到的（和论文附的程序一样）
    RULES.append((*best, tot[best]))
    STATES.append([(merge(s, best[0], best[1]), f) for s, f in STATES[-1]])
total = lambda st: sum(len(s) * f for s, f in st)
TOTALS = [total(s) for s in STATES]
LETTERS = sorted({c for w, _ in CORPUS for c in w})
assert [r[:2] for r in RULES[:5]] == [('e', 's'), ('es', 't'), ('l', 'o'), ('lo', 'w'), ('n', 'e')]
VOC4 = LETTERS + [a + b for a, b, _ in RULES[:4]]
def encode_trace(word, rules):
    seg = list(word); rows = [(None, seg)]
    for i, (a, b, _) in enumerate(rules):
        s2 = merge(seg, a, b)
        if s2 != seg: seg = s2; rows.append((i + 1, seg))
    return rows
TR_LOWEST = encode_trace('lowest', RULES[:4]); TR_SLOW = encode_trace('slow', RULES[:4])
assert TR_LOWEST[-1][1] == ['low', 'est'] and TR_SLOW[-1][1] == ['s', 'low']

# ———— 第二条线：「小猫坐在」 ————
SENT = '小猫坐在'; GEN = ['地', '上', '。']
R3 = {bytes.fromhex(k): v for k, v in json.loads((HERE / 'llama3_ranks.json').read_text())['ranks'].items()}
def show(b):
    try: return b.decode('utf-8')
    except UnicodeDecodeError: return ' '.join(f'{x:02X}' for x in b)
def llama_encode(s):
    parts = [bytes([c]) for c in s.encode()]; rows = [(None, parts[:])]
    while True:
        cand = [(R3[parts[i] + parts[i + 1]], i) for i in range(len(parts) - 1) if parts[i] + parts[i + 1] in R3]
        if not cand: return [(R3[p], p) for p in parts], rows
        r, i = min(cand); parts[i:i + 2] = [parts[i] + parts[i + 1]]; rows.append((r, parts[:]))
LL, LL_ROWS = llama_encode(SENT)
assert [show(b) for _, b in LL] == ['小', '猫', '坐在']
IDS = [i for i, _ in LL]; GEN_IDS = [R3[g.encode()] for g in GEN]; EOS = 128001
STRAW = 'strawberry'
tk = json.loads(subprocess.run(['node', str(HERE / 'tok.mjs')], input=json.dumps({'texts': [SENT, STRAW], 'ids': IDS}), capture_output=True, text=True, check=True).stdout)
SPLIT = {'gpt2': [(i, bytes.fromhex(h)) for i, h in tk['enc']['gpt2'][SENT]], 'o200k': [(i, bytes.fromhex(h)) for i, h in tk['enc']['o200k'][SENT]], 'llama3': LL}
NB = len(SENT.encode())

# UTF-8：把「猫」拆成 3 个字节
CH = '猫'; CP = ord(CH); BITS = f'{CP:016b}'; GRP = [BITS[:4], BITS[4:10], BITS[10:]]
PRE = ['1110', '10', '10']; BYTES = [int(p + g, 2) for p, g in zip(PRE, GRP)]
assert bytes(BYTES) == CH.encode()
assert [1 << (15 - i) for i, c in enumerate(BITS) if c == '1'] == [16384, 8192, 4096, 512, 256, 32, 8, 2, 1]   # 正文里逐项写出来的那一行

# 参数量（公开 config.json）
L8 = dict(V=128256, d=4096, L=32, KV=8, hd=128, ff=14336); G2 = dict(V=50257, d=768, L=12, pos=1024, ff=3072)
kvd = L8['KV'] * L8['hd']
P_EMB = L8['V'] * L8['d']; P_Q = L8['d'] ** 2; P_K = L8['d'] * kvd; P_ATT = 2 * P_Q + 2 * P_K
P_FF1 = L8['d'] * L8['ff']; P_FFN = 3 * P_FF1; P_LAYER = P_ATT + P_FFN; P_ALL = P_LAYER * L8['L']
P_NORM = (2 * L8['L'] + 1) * L8['d']; P_TOT = 2 * P_EMB + P_ALL + P_NORM
assert P_TOT == 8030261248
G_EMB = G2['V'] * G2['d']
G_TOT = G_EMB + G2['pos'] * G2['d'] + G2['L'] * (4 * G2['d'] ** 2 + 4 * G2['d'] + 2 * G2['d'] * G2['ff'] + G2['ff'] + G2['d'] + 4 * G2['d']) + 2 * G2['d']
assert G_TOT == 124439808
KV_N = 2 * kvd * L8['L']; KV_B = KV_N * 2

# 输出投影（示意，3 个数）与 5 个候选的分数
CAND = ['地', '床', '窗', '门', '月']; H = [1.0, 2.0, -1.0]
ROWS = [[0.4, 1.0, 0.4], [0.5, 0.5, 0.0], [0.0, 0.2, -0.6], [0.5, 0.0, 0.0], [0.2, 0.1, 0.4]]
Z = [round(sum(a * b for a, b in zip(H, r)), 10) for r in ROWS]
assert Z == [2.0, 1.5, 1.0, 0.5, 0.0]
def soft(z, T=1.0):
    e = [math.exp(v / T) for v in z]; s = sum(e); return e, s, [v / s for v in e]
def topp(p, P):
    cum = 0; keep = []
    for v in p: keep.append(cum < P); cum += v
    return keep
TS = [1.0, 0.5, 2.0]; SM = {T: soft(Z, T) for T in TS}; TOPP = 0.9
KEEP = {T: topp(SM[T][2], TOPP) for T in TS}; NK = {T: sum(KEEP[T]) for T in TS}
assert NK == {1.0: 4, 0.5: 3, 2.0: 5}
P1 = SM[1.0][2]; KS = sum(p for p, k in zip(P1, KEEP[1.0]) if k); Q1 = [p / KS if k else 0 for p, k in zip(P1, KEEP[1.0])]
RND = 0.30; assert RND < Q1[0]
RND2 = 0.80; c = 0; PICK2 = None
for t, q_ in zip(CAND, Q1):
    c += q_
    if RND2 < c: PICK2 = t; break
assert PICK2 == '窗'

# prefill / decode：每一遍要算几个 token
T0 = len(LL); M = len(GEN) + 1
NOKV = [T0 + i for i in range(M)]; WITHKV = [T0] + [1] * (M - 1)
BIGN, BIGM = 1000, 500
BIG_NO = BIGM * BIGN + BIGM * (BIGM - 1) // 2; BIG_KV = BIGN + BIGM - 1

# ———— 文中用到的数字 ————
cm = lambda v: f'{v:,}'
km = lambda v: f'{v:,}'.replace(',', '{,}')          # KaTeX 里的千分位
f3 = lambda v: f'{v:.3f}'; f4 = lambda v: f'{v:.4f}'
pc = lambda v: f'{v*100:.1f}%'; pcm = lambda v: f'{v*100:.1f}\\%'
yi = lambda v: f'{v/1e8:.2f}'.rstrip('0').rstrip('.')
N = {
    **{f'tot{i}': str(v) for i, v in enumerate(TOTALS)}, 'nmerge': str(len(RULES)), 'vocend': str(len(LETTERS) + len(RULES)), 'totend': str(TOTALS[-1]),
    'letters': '、'.join(LETTERS), 'nlet': str(len(LETTERS)), 'voc4': str(len(VOC4)),
    'sumc4': ' + '.join(str(c) for _, _, c in RULES[:4]), 'sumc4v': str(sum(c for _, _, c in RULES[:4])),
    'id_low': str(VOC4.index('low')), 'id_est': str(VOC4.index('est')), 'id_s': str(VOC4.index('s')),
    'cp': str(CP), 'bits': BITS, 'g0': GRP[0], 'g1': GRP[1], 'g2': GRP[2], 'b0': str(BYTES[0]), 'b1': str(BYTES[1]), 'b2': str(BYTES[2]),
    'x0': f'{BYTES[0]:02X}', 'x1': f'{BYTES[1]:02X}', 'x2': f'{BYTES[2]:02X}', 'nb': str(NB),
    'i0': str(IDS[0]), 'i1': str(IDS[1]), 'i2': str(IDS[2]), 'ids': ', '.join(map(str, IDS)), 'idsm': ',\\ '.join(map(str, IDS)),
    'i0gpt4o': tk['dec']['o200k'][str(IDS[0])], 'i1gpt4o': tk['dec']['o200k'][str(IDS[1])],
    'gi0': str(GEN_IDS[0]), 'gi1': str(GEN_IDS[1]), 'gi2': str(GEN_IDS[2]), 'eos': str(EOS),
    'n_gpt2': str(len(SPLIT['gpt2'])), 'n_o200k': str(len(SPLIT['o200k'])), 'n_llama': str(len(LL)), 'nmg': str(len(LL_ROWS) - 1),
    'han2': cm(tk['han']['gpt2']), 'han4o': cm(tk['han']['o200k']), 'v2': cm(tk['vocab']['gpt2']), 'v4o': cm(tk['vocab']['o200k']),
    'ratio2': f"{len(SPLIT['gpt2'])/len(LL):.1f}",
    'straw': ' | '.join(show(bytes.fromhex(h)) for _, h in tk['enc']['o200k'][STRAW]), 'strawid': '、'.join(str(i) for i, _ in tk['enc']['o200k'][STRAW]), 'nstraw': str(len(tk['enc']['o200k'][STRAW])),
    'pemb': cm(P_EMB), 'pembm': km(P_EMB), 'pembyi': yi(P_EMB), 'pembgb': f'{P_EMB*2/1e9:.2f}', 'pqm': km(P_Q), 'pkm': km(P_K), 'pattm': km(P_ATT), 'pff1m': km(P_FF1), 'pffnm': km(P_FFN),
    'playerm': km(P_LAYER), 'pallm': km(P_ALL), 'patt32': cm(P_ATT * 32), 'pffn32': cm(P_FFN * 32), 'pnorm': cm(P_NORM), 'pnormm': km(P_NORM), 'ptot': cm(P_TOT), 'ptotm': km(P_TOT),
    'ptotgb': f'{P_TOT*2/1e9:.2f}', 'ptotyi': yi(P_TOT), 'pallyi': yi(P_ALL),
    'sh_emb': pc(P_EMB / P_TOT), 'sh_att': pc(P_ATT * 32 / P_TOT), 'sh_ffn': pc(P_FFN * 32 / P_TOT), 'ffx': f'{P_FFN/P_ATT:.1f}',
    'kvn': cm(KV_N), 'kvnm': km(KV_N), 'kvb': cm(KV_B), 'kvbm': km(KV_B), 'kvkb': f'{KV_B/1e3:.0f}', 'kv6': cm(KV_B * 6), 'kv6mb': f'{KV_B*6/1e6:.2f}', 'kv100k': f'{KV_B*1e5/1e9:.1f}',
    'nokv': ' + '.join(map(str, NOKV)), 'nokvs': str(sum(NOKV)), 'wkv': ' + '.join(map(str, WITHKV)), 'wkvs': str(sum(WITHKV)),
    'bigno': cm(BIG_NO), 'bignom': km(BIG_NO), 'bigkv': cm(BIG_KV), 'bigkvm': km(BIG_KV), 'bigx': f'{BIG_NO/BIG_KV:.0f}',
    'keepsum': f3(KS), 'q0': f3(Q1[0]), 'q1': f3(Q1[1]), 'q2': f3(Q1[2]), 'q3': f3(Q1[3]), 'q01': f3(Q1[0] + Q1[1]), 'q012': f3(sum(Q1[:3])),
    'q0pc': pc(Q1[0]), 'notfirst': pc(1 - P1[0]),
}
for T, tag in ((1.0, 'a'), (0.5, 'b'), (2.0, 'c')):
    e, s, p = SM[T]; c = 0
    N[tag + 's'] = f3(s); N[tag + 'r01'] = f'{p[0]/p[4]:.1f}'
    for i in range(5): c += p[i]; N.update({f'{tag}e{i}': f3(e[i]), f'{tag}p{i}': f3(p[i]), f'{tag}pc{i}': pc(p[i]), f'{tag}c{i}': f3(c)})
def pair_table(k, note=True):
    rows = []; wh = PAIRS[k]; a0, b0, c0 = RULES[k]
    for (a, b), w in sorted(wh.items(), key=lambda kv: -sum(kv[1].values())):
        t = sum(w.values()); src = ' + '.join(f'{CORPUS[i][0]} {n}' for i, n in w.items()); hit = (a, b) == (a0, b0)
        rows.append(f'| {"**" if hit else ""}{a} + {b}{"**" if hit else ""} | {src} | {"**" if hit else ""}{t}{"**" if hit else ""} |')
    return '\n'.join(rows)
for k in range(4): N[f'pt{k+1}'] = pair_table(k)
N['splitrows'] = '\n'.join(f"| {name} | {len(SPLIT[k])} | {'、'.join(str(i) for i, _ in SPLIT[k])} |" for k, name in (('gpt2', 'GPT-2（2019）'), ('o200k', 'GPT-4o（2024）'), ('llama3', 'Llama 3（2024）')))

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, o=None): return f'style="fill:var(--{v}){";fill-opacity:"+str(o) if o else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, italic=False):
    ex = (f' font-weight="{weight}"' if weight else '') + (' font-style="italic"' if italic else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{ex} {C(col)}>{esc(s)}</text>\n'
def rich(x, y, parts, size=16, anchor='start'):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}">' + ''.join(f'<tspan {C(c)}{" font-style=" + chr(34) + "italic" + chr(34) if it else ""}>{esc(s)}</tspan>' for s, c, it in parts) + '</text>\n'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>\n'
def arrow(x1, y1, x2, y2, col='muted', w=2):
    ang = math.atan2(y2 - y1, x2 - x1); L = 9; a = 0.42
    bx, by = x2 - L * math.cos(ang) * .8, y2 - L * math.sin(ang) * .8
    p = [(x2 - L * math.cos(ang + s * a), y2 - L * math.sin(ang + s * a)) for s in (-1, 1)]
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" {C(col)}/>\n'
def rect(x, y, w, h, col, rx=3, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" rx="{rx}" {C(col, o)}/>\n'
def box(x, y, w, h, col='line', sw=1.5, rx=5, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>\n'
def tw(s, size=16): return sum(size if ord(c) > 0x2e7f else size * .54 for c in s)
def tile(x, y, w, h, s, st='plain', size=16):
    """一块 token。plain 灰框 = 没合并过的最小单位；old 蓝框 = 已经有的整块；new 橙底 = 这一步新出现的"""
    col = {'plain': 'line', 'old': 'accent', 'new': 'warn', 'kv': 'ok'}[st]
    b = rect(x, y, w, h, col, 5, .16) if st in ('new', 'kv') else ''
    return b + box(x, y, w, h, col, 2 if st != 'plain' else 1.5) + text(x + w / 2, y + h / 2 + size * .35, s, 'warn' if st == 'new' else 'fg', size, 'middle')
figs = {}; FN = [0]
def fig(name, h, label, body, cap, w=480):
    FN[0] += 1
    assert name == f'fig{FN[0]}', name
    figs[name] = (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{esc(label)}">\n{body.strip()}\n</svg>\n<figcaption>图 {FN[0]}　{cap}</figcaption>\n</figure>')

# 图 1：一圈
b = text(66, 20, '文字', 'muted', 15, 'middle') + tile(8, 30, 116, 42, SENT, 'plain', 18)
b += arrow(130, 51, 206, 51) + text(168, 42, '切开', 'muted', 14, 'middle')
b += text(342, 20, 'token 编号', 'muted', 15, 'middle') + box(212, 30, 260, 42, 'accent', 2) + text(342, 57, '　'.join(map(str, IDS)), 'fg', 17, 'middle')
b += arrow(342, 76, 342, 112) + box(212, 116, 260, 46, 'fg', 2) + text(342, 145, '模型（Llama-3-8B）', 'fg', 17, 'middle')
b += arrow(342, 166, 342, 202) + text(352, 190, '打分，变成概率', 'muted', 14)
b += box(212, 206, 260, 42, 'accent', 2) + text(342, 233, '　'.join(f'{t} {p*100:.0f}%' for t, p in zip(CAND[:3], P1)) + '　…', 'fg', 17, 'middle')
b += arrow(206, 227, 130, 227) + text(168, 218, '抽一个', 'muted', 14, 'middle')
b += tile(8, 206, 116, 42, GEN[0], 'new', 18)
b += arrow(66, 202, 66, 78, 'warn') + text(76, 145, '接到后面，再来', 'warn', 14)
fig('fig1', 256, '文字切成编号，进模型，得到概率，抽出一个 token，接回文字后面，循环', b,
    '一圈只写出一个 token。token 编号是真实的，概率是示意数字，橙色是这一圈新写出来的。')

# 图 2–5：四个词的切分
def words_fig(k, new=(), mark=None):
    st = STATES[k]; b = text(8, 18, '词 × 次数', 'muted', 14) + text(112, 18, '切分', 'muted', 14) + text(472, 18, '块数 × 次数', 'muted', 14, 'end')
    for r, ((seg, f), (w, _)) in enumerate(zip(st, CORPUS)):
        y = 30 + r * 42; x = 112
        b += text(8, y + 21, f'{w} ×{f}', 'fg', 16); pos = []
        for t in seg:
            wd = 27 if len(t) == 1 else 12 + tw(t, 17)
            b += tile(x, y, wd, 30, t, 'new' if t in new else ('old' if len(t) > 1 else 'plain'), 17); pos.append((x, wd)); x += wd + 5
        if mark:
            for i in range(len(seg) - 1):
                if (seg[i], seg[i + 1]) == mark: b += box(pos[i][0] - 3, y - 4, pos[i + 1][0] + pos[i + 1][1] - pos[i][0] + 6, 38, 'warn', 2, 7, '5 3')
        b += text(472, y + 21, f'{len(seg)} × {f} = {len(seg)*f}', 'fg', 16, 'end')
    b += text(472, 30 + 4 * 42 + 18, f'合计 {total(st)}', 'accent', 17, 'end', 600)
    return b, 30 + 4 * 42 + 28
b, h = words_fig(0, mark=('e', 's')); fig('fig2', h, '四个词拆成字母，e 和 s 相邻的两处用虚线框出', b, '起点：每个字母一块。橙色虚线框是马上要合并的 e + s。')
b, h = words_fig(1, new=('es',), mark=('es', 't')); fig('fig3', h, '合并 e 和 s 之后的切分', b, f'第 1 次合并之后：两个词里的 e、s 变成了一块 es，合计从 {TOTALS[0]} 降到 {TOTALS[1]}。虚线框是下一次要合并的 es + t。')
b, h = words_fig(2, new=('est',)); fig('fig4', h, '合并 es 和 t 之后的切分', b, f'第 2 次合并之后：est 成了一块，合计 {TOTALS[2]}。')
b, h = words_fig(4, new=('low',)); fig('fig5', h, '四次合并之后的切分', b, f'第 3、4 次合并之后：low 也成了一块，合计 {TOTALS[4]}。蓝框的 est 是前面合并好的。')

# 图 6：词表越大，token 越少
X0, X1, Y0, Y1 = 40, 456, 48, 236
sx = lambda m: X0 + (X1 - X0) * m / len(RULES); sy = lambda v: Y1 - (Y1 - Y0) * v / 80
b = ''.join(line(X0, sy(v), X1, sy(v), 'line', 1) + text(X0 - 8, sy(v) + 5, str(v), 'muted', 14, 'end') for v in (0, 20, 40, 60, 80))
b += ''.join(text(sx(m), Y1 + 22, str(len(LETTERS) + m), 'muted', 14, 'middle') for m in (0, 4, 8, 12))
b += text(X1, Y1 + 44, '词表大小（10 个字母 + 合并次数）', 'muted', 14, 'end') + text(8, 16, '总 token 数', 'muted', 14)
b += f'<polyline points="{" ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(TOTALS))}" {S_("accent", 2.5)}/>\n'
b += ''.join(f'<circle cx="{sx(i):.1f}" cy="{sy(v):.1f}" r="{6 if i == 4 else 3.5}" {C("warn" if i == 4 else "accent")}/>\n' for i, v in enumerate(TOTALS))
b += text(sx(4) + 10, sy(TOTALS[4]) - 10, f'4 次合并：词表 14，token {TOTALS[4]}', 'warn', 15) + text(sx(0) + 6, sy(80) - 6, f'{TOTALS[0]}：一个字母一块', 'accent', 15) + text(sx(12), sy(TOTALS[-1]) + 24, f'{TOTALS[-1]}：每个词一整块', 'accent', 15, 'end')
fig('fig6', 288, '词表大小与总 token 数的关系', b, f'把合并一直做到底：词表从 {len(LETTERS)} 涨到 {len(LETTERS)+len(RULES)}，总 token 数从 {TOTALS[0]} 降到 {TOTALS[-1]}。橙点是我们停下的地方。')

# 图 7：切 lowest
b = ''
for r, (ru, seg) in enumerate(TR_LOWEST):
    y = 8 + r * 42; x = 232
    b += text(8, y + 21, '起点：一个字母一块' if ru is None else f'规则 {ru}：{RULES[ru-1][0]} + {RULES[ru-1][1]} → {RULES[ru-1][0]+RULES[ru-1][1]}', 'muted' if ru is None else 'fg', 16)
    newt = None if ru is None else RULES[ru - 1][0] + RULES[ru - 1][1]
    for t in seg:
        wd = 27 if len(t) == 1 else 12 + tw(t, 17)
        b += tile(x, y, wd, 30, t, 'new' if t == newt else ('old' if len(t) > 1 else 'plain'), 17); x += wd + 5
fig('fig7', 8 + 42 * len(TR_LOWEST), '按顺序套用四条规则，把 lowest 切成 low 和 est', b, 'lowest 从 6 块合并到 2 块。每一行只套用一条规则，橙色是这一行刚合并出来的。')

# 图 8：UTF-8
cx = [84, 240, 396]; b = tile(8, 6, 44, 40, CH, 'plain', 22) + text(64, 33, f'Unicode 编号 {CP}，写成 16 位二进制：', 'fg', 16)
for i in range(3):
    b += text(cx[i], 80, GRP[i], 'accent', 20, 'middle') + arrow(cx[i], 88, cx[i], 118, 'accent')
    b += box(cx[i] - 74, 122, 148, 38, 'line', 1.6)
    b += f'<text x="{cx[i]}" y="148" font-size="20" text-anchor="middle"><tspan {C("muted")}>{PRE[i]}</tspan><tspan {C("accent")}>{GRP[i]}</tspan></text>\n'
    b += text(cx[i], 182, f'= {BYTES[i]}', 'fg', 16, 'middle') + text(cx[i], 206, f'写作 {BYTES[i]:02X}', 'warn', 17, 'middle', 600)
fig('fig8', 214, '猫字的 Unicode 编号按 4、6、6 位分到三个字节里', b, '「猫」变成 3 个字节。蓝色是字本身的 16 位，灰色是固定的开头。')

# 图 9：Llama 3 的合并过程
def byte_row(parts, x0, y, cw, h, prev=None, size=16):
    b = ''; x = x0
    for p in parts:
        full = True
        try: s = p.decode('utf-8')
        except UnicodeDecodeError: full = False; s = ' '.join(f'{v:02X}' for v in p)
        st = 'new' if prev is not None and p not in prev else ('old' if full else 'plain')
        w = cw * len(p)
        b += tile(x + 1.5, y, w - 3, h, s, st, size if full else 14); x += w
    return b
b = text(8, 16, '第几次', 'muted', 14) + text(472, 16, '编号', 'muted', 14, 'end')
for r, (rk, parts) in enumerate(LL_ROWS):
    y = 26 + r * 33
    b += text(8, y + 19, '起点' if rk is None else str(r), 'muted', 15)
    b += byte_row(parts, 48, y, 30, 27, None if rk is None else LL_ROWS[r - 1][1])
    if rk is not None: b += text(472, y + 19, str(rk), 'warn', 15, 'end')
fig('fig9', 26 + 33 * len(LL_ROWS), '12 个字节经过 9 次合并变成 3 个 token', b, f'「{SENT}」的 {NB} 个字节，按 Llama 3 的公开词表合并 {len(LL_ROWS)-1} 次，剩下 {len(LL)} 块。橙色是这一次合并出来的，右边是它的编号；蓝框是已经凑成完整汉字的块。')

# 图 10：三个分词器
b = ''
for r, (k, nm) in enumerate((('gpt2', 'GPT-2'), ('o200k', 'GPT-4o'), ('llama3', 'Llama 3'))):
    y = 8 + r * 68
    b += rich(12, y + 14, [(nm, 'fg', False), (f'　{len(SPLIT[k])} 个 token', 'accent', False)], 16) + byte_row([p for _, p in SPLIT[k]], 12, y + 24, 38, 30)
fig('fig10', 8 + 68 * 3, '同一句话在三个分词器里的切法', b, f'同一句「{SENT}」，三个分词器切出三种结果。灰框是凑不成整字的字节碎片。')

# 图 11：查表
b = text(66, 18, 'token', 'muted', 15, 'middle') + text(226, 18, '表：128,256 行', 'muted', 15, 'middle') + text(408, 18, '取出来的 3 行', 'muted', 15, 'middle')
TY, TH = 28, 236; b += box(166, TY, 120, TH, 'line', 1.6, 3) + ''.join(line(166, TY + TH * i / 24, 286, TY + TH * i / 24, 'line', .6) for i in range(1, 24))
CY = [44, 136, 214]; RY = [58, 140, 222]
for i, ((idn, by), yc, yr) in enumerate(zip(LL, CY, RY)):
    yt = TY + TH * idn / L8['V']
    b += tile(8, yc, 116, 34, f'{show(by)} {idn}', 'old', 16) + arrow(126, yc + 17, 164, yt, 'accent', 1.8) + rect(166, yt - 3, 120, 6, 'accent', 1) + arrow(288, yt, 344, yr, 'accent', 1.8)
    b += box(346, yr - 13, 126, 26, 'accent', 1.8, 3) + ''.join(line(346 + 126 * j / 9, yr - 13, 346 + 126 * j / 9, yr + 13, 'accent', .7) for j in range(1, 9))
b += text(226, TY + TH + 22, '每行 4096 个数', 'muted', 15, 'middle') + text(408, TY + TH + 22, '3 × 4096', 'accent', 16, 'middle')
fig('fig11', TY + TH + 32, '三个编号各自到表里取出一行', b, '查表：编号是几，就取第几行。三条蓝线的高低按真实编号画。')

# 图 12：一层里的两件事
cx = [128, 262, 396]; b = ''
for i, (_, by) in enumerate(LL): b += tile(cx[i] - 38, 6, 76, 30, show(by), 'old', 17)
b += text(8, 98, '注意力', 'fg', 16, weight=600) + text(8, 119, '往前看', 'muted', 14)
for i in range(3):
    for j in range(i, 3): b += arrow(cx[i], 40, cx[j] + (0 if i == j else (-14 if j - i == 1 else -26)), 146, 'muted' if i == j else 'accent', 2 if i != j else 1.6)
b += ''.join(rect(cx[i] - 38, 150, 76, 10, 'accent', 3) for i in range(3))
b += text(8, 196, 'FFN', 'fg', 16, weight=600) + text(8, 217, '各算各的', 'muted', 14)
for i in range(3): b += arrow(cx[i], 164, cx[i], 184, 'muted') + box(cx[i] - 38, 188, 76, 34, 'fg', 1.8) + text(cx[i], 211, 'FFN', 'fg', 16, 'middle') + arrow(cx[i], 226, cx[i], 246, 'muted') + rect(cx[i] - 38, 250, 76, 10, 'accent', 3)
b += text(262, 286, '还是 3 × 4096，交给下一层，一共 32 层', 'muted', 15, 'middle')
fig('fig12', 296, '一层里先做注意力再做 FFN', b, '一层里的两件事。蓝色箭头是从前面的 token 取信息，只朝右，没有一根朝左；灰色竖箭头是从自己取。FFN 那一段，三列互不相干。')

# 图 13：输出投影只看最后一个
b = ''; ys = [36, 92, 148]
for i, (_, by) in enumerate(LL):
    last = i == 2; b += text(8, ys[i] + 17, show(by), 'fg' if last else 'muted', 16) + rect(48, ys[i] + 4, 88, 16, 'accent' if last else 'line', 3)
b += text(8, 18, '第 32 层出来的 3 行', 'muted', 14)
b += arrow(140, 160, 178, 160, 'accent') + box(182, 100, 118, 78, 'accent', 2) + text(241, 134, '输出投影', 'fg', 17, 'middle') + text(241, 158, '128,256 行', 'muted', 14, 'middle') + arrow(304, 139, 344, 139, 'accent')
b += text(352, 18, '候选', 'muted', 14) + text(472, 18, '分数', 'muted', 14, 'end')
for i, (t, z) in enumerate(zip(CAND, Z)): b += text(356, 48 + i * 32, t, 'fg', 17) + text(472, 48 + i * 32, f'{z:.1f}', 'fg', 17, 'end', 600)
b += text(356, 48 + 5 * 32, f'… 另外 {L8["V"]-5:,} 个', 'muted', 14)
fig('fig13', 222, '只用最后一个位置的向量，算出每个候选的分数', b, '输出投影只用最后一行（蓝色），前面两行不参与。5 个候选的分数是示意数字。')

# 图 14：分数 → 概率
b = text(52, 18, '分数', 'muted', 15) + text(252, 18, '概率', 'muted', 15)
for i in range(5):
    y = 30 + i * 36
    b += text(16, y + 18, CAND[i], 'fg', 17) + rect(52, y + 2, 130 * Z[i] / 2, 22, 'line') + text(52 + 130 * Z[i] / 2 + 8, y + 19, f'{Z[i]:.1f}', 'muted', 16)
    b += rect(252, y + 2, 150 * P1[i] / P1[0], 22, 'accent') + text(252 + 150 * P1[i] / P1[0] + 8, y + 19, pc(P1[i]), 'accent', 16)
fig('fig14', 214, '五个候选的分数和概率', b, '左边分数每次少 0.5，是一级一级往下走；右边概率每次缩到上一个的 0.607 倍（4.482 ÷ 7.389 = 0.607），越往下降得越慢。')

# 图 15：三种温度
b = ''
for c_, T in enumerate((0.5, 1.0, 2.0)):
    x = 26 + c_ * 156; p = SM[T][2]
    b += rich(x, 18, [('T', 'fg', True), (f' = {T:g}', 'fg', False)], 17)
    for i in range(5):
        y = 30 + i * 34; w = 78 * p[i] / SM[0.5][2][0]
        b += text(x - 22, y + 17, CAND[i], 'muted', 16) + rect(x, y + 2, w, 20, 'accent') + text(x + w + 5, y + 17, f'{p[i]*100:.1f}', 'accent', 15)
fig('fig15', 204, '同一组分数在三种温度下的概率', b, '同一组分数，三种温度（数字单位是 %）。从左到右，第一名越来越矮，最后一名越来越高，名次没有变。')

# 图 16：top-p 与抽签
X, Wd = 14, 452
def stack(y, ps, keep, h=34):
    s = ''; x = X
    for t, p, k in zip(CAND, ps, keep):
        if p <= 0: continue
        w = Wd * p; s += (rect(x + 1, y, w - 2, h, 'accent', 3, .22) if k else '') + box(x + 1, y, w - 2, h, 'accent' if k else 'line', 1.6, 3, None if k else '4 3') + text(x + w / 2, y + 23, t, 'fg' if k else 'muted', 16, 'middle'); x += w
    return s
b = text(X, 18, '第 1 步：从高到低排开，过了 0.9 就停', 'fg', 15) + stack(52, P1, KEEP[1.0])
x9 = X + Wd * TOPP; b += line(x9, 42, x9, 52, 'warn', 2.4) + line(x9, 86, x9, 92, 'warn', 2.4) + text(x9, 38, '0.9', 'warn', 15, 'middle')
cum = 0
for i in range(4): cum += P1[i]; b += text(X + Wd * cum, 108, f'{cum:.3f}', 'muted', 13, 'middle')
b += text(X, 146, '第 2 步：剩下 4 个撑满 0 到 1，抽一个随机数', 'fg', 15) + stack(180, Q1, KEEP[1.0])
xr = X + Wd * RND; b += arrow(xr, 246, xr, 218, 'warn', 2.4) + text(xr + 8, 246, f'抽到 {RND:.2f}，落在「{CAND[0]}」', 'warn', 15) + text(X, 172, '0', 'muted', 13) + text(X + Wd, 172, '1', 'muted', 13, 'end')
cum = 0
for i in range(3): cum += Q1[i]; b += text(X + Wd * cum, 172, f'{cum:.3f}', 'muted', 13, 'middle')
fig('fig16', 256, 'top-p 截断与按概率抽签', b, f'格子的宽度就是概率。上面橙线标的是 0.9：「门」跨过了它，留下；「月」整个在它右边，去掉。')

# 图 17：prefill 与 decode
cw = 28; XA, XB = 54, 249; toks = [show(p) for _, p in LL] + GEN; b = ''
b += text(XA + cw * 3, 18, '每遍都从头算', 'fg', 15, 'middle', 600) + text(XB + cw * 3, 18, '有 KV Cache', 'fg', 15, 'middle', 600)
for X_ in (XA, XB): b += ''.join(text(X_ + cw * (i + .5), 42, t, 'muted', 14, 'middle') for i, t in enumerate(toks))
b += text(472, 42, '写出', 'muted', 14, 'end')
for r in range(M):
    y = 52 + r * 36; b += text(8, y + 20, f'第 {r+1} 遍', 'fg', 14)
    for i in range(T0 + r):
        col = 'accent' if i < T0 else 'warn'
        b += rect(XA + cw * i + 1.5, y, cw - 3, 28, col, 4, .75)
        b += rect(XB + cw * i + 1.5, y, cw - 3, 28, col, 4, .75) if (r == 0 or i == T0 + r - 1) else box(XB + cw * i + 2.5, y + 1, cw - 5, 26, 'ok', 1.6, 4)
    b += text(XA + cw * (T0 + r) + 6, y + 20, str(NOKV[r]), 'fg', 15) + text(XB + cw * (T0 + r) + 6, y + 20, str(WITHKV[r]), 'fg', 15)
    b += text(472, y + 20, (GEN + ['结束'])[r], 'warn', 15, 'end')
yb = 52 + M * 36 + 18
b += text(XA, yb, f'合计 {sum(NOKV)} 个', 'fg', 15, weight=600) + text(XB, yb, f'合计 {sum(WITHKV)} 个', 'ok', 15, weight=600)
fig('fig17', yb + 10, '四遍计算里每遍要算哪些 token', b, '实心格是这一遍要算的 token（蓝色是输入，橙色是模型自己写的），绿框是直接取用上一遍存下的结果。')

# ———— 输出 ————
toy = {'sent': SENT, 'llama': [[show(p), i, p.hex()] for i, p in LL], 'gen': GEN + ['结束'], 'genIds': GEN_IDS + [EOS], 'cand': CAND, 'z': Z, 'ch': CH}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/tokenizer-llm/index.html'; lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab: LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
else: print('!! 实验页里没有 TOY 标记')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items():
    assert src.count('{{' + k + '}}') == 1, k
    src = src.replace('{{' + k + '}}', v)
used = set(re.findall(r'\{\{n:([a-zA-Z0-9_]+)\}\}', src))
for k in used: src = src.replace('{{n:' + k + '}}', N[k])
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/tokenizer-llm.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if '\n' not in v}, ensure_ascii=False))
