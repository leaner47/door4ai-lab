"""Embedding 与 RAG 一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/rag-embedding/toy.py
  → engine.mjs 把实验页 /*CORE*/ 段里的语料与检索代码原样跑一遍，得到全部真实数字
  → 生成 src/content/blog/rag-embedding.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/rag-embedding/toy.json，并把 2 维算例写进实验页的 TOY 常量
只用标准库；token 数用同源的 o200k 分词器真算。
"""
import math, json, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
R = json.loads(subprocess.run(['node', str(HERE / 'engine.mjs')], capture_output=True, text=True, check=True).stdout)
DOCS = R['docs']; Q = R['Q']; QM = Q + '？'
name = lambda i: DOCS[i].split('：')[0]
no = lambda i: f'第 {i+1} 条'

# ———— 第一部分：2 维手算版（示意：第 1 个数 = 有多像在讲「奶」，第 2 个数 = 有多像在讲「能放多久」） ————
q2 = (3, 4)
D2 = [(4, '牛奶', (8, 6)), (8, '咖啡豆', (0, 5)), (12, '奶泡', (5, 0)), (27, '灭火器', (-4, 3))]
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
norm = lambda a: math.sqrt(dot(a, a))
cos = lambda a, b: dot(a, b) / (norm(a) * norm(b))
C2 = [cos(q2, v) for _, _, v in D2]
assert [round(c, 6) for c in C2] == [0.96, 0.8, 0.6, 0.0]

# ———— 第二部分：对比学习，用上面 4 个余弦当例子 ————
TAU = 0.1
z = [c / TAU for c in C2]; e_ = [math.exp(v) for v in z]; P = [v / sum(e_) for v in e_]
rel = [math.exp(v - z[0]) for v in z]; REL_SUM = sum(rel)
LOSS = -math.log(P[0])
unit = lambda v: tuple(x / norm(v) for x in v)
def loss(vs):
    c = [cos(vs[0], d) / TAU for d in vs[1:]]; m = max(c)
    return -(c[0] - m - math.log(sum(math.exp(x - m) for x in c)))
vs = [list(unit(q2))] + [list(unit(v)) for _, _, v in D2]
ETA, STEPS = 0.02, 20
for _ in range(STEPS):
    g = [[0, 0] for _ in vs]
    for i in range(len(vs)):
        for j in range(2):
            h = 1e-6; vs[i][j] += h; a = loss(vs); vs[i][j] -= 2 * h; b = loss(vs); vs[i][j] += h
            g[i][j] = (a - b) / (2 * h)
    vs = [[v[j] - ETA * gi[j] for j in range(2)] for v, gi in zip(vs, g)]
AFTER = [cos(vs[0], d) for d in vs[1:]]; VA = [unit(v) for v in vs]
za = [c / TAU for c in AFTER]; PA = math.exp(za[0]) / sum(math.exp(v) for v in za)

# ———— 第三部分：真实的 24 维 ————
qv, qn = R['qv'], R['qn']; d5 = R['dv']['4']; d6 = R['dv']['5']
K4 = max(range(24), key=lambda j: abs(qv[j]))                       # 问题向量里绝对值最大的一维
assert K4 == 3
W = [(w['t'], w['df'], w['w'], w['vec'][K4]) for w in R['words']]
assert abs(sum(w * v for _, _, w, v in W) - qv[K4]) < 1e-9
prod = [a * b for a, b in zip(qv, d5['v'])]
assert abs(sum(prod) / (qn * d5['n']) - d5['cos']) < 1e-9
CA = R['cosAll']; VR = R['vrank']

# ———— 第四部分：BM25，「牛奶开封后能放多久」 ————
bm = R['bm']; B5, B6, B9 = (bm['docs'][k] for k in ('4', '5', '8'))
part = lambda b, t: next(x for x in b['parts'] if x['t'] == t)
kf = part(B5, '开封'); nn = part(B5, '牛奶')
K1, B = 1.5, 0.75
Kchk = K1 * (1 - B + B * B5['len'] / bm['avg']); assert abs(Kchk - kf['K']) < 1e-9
rr = lambda *ranks: sum(1 / (60 + r) for r in ranks)

# ———— 文中用到的数字 ————
f2 = lambda v: f'{v:.2f}'
f3 = lambda v: f'{v:.3f}'
f4 = lambda v: f'{v:.4f}'
pt = lambda v: f'{v*100:.1f}%'
neg = lambda s: s.replace('-', '−')
LK = R['look']; ST = R['stat']; CH = {c['o']: c for c in R['chunk']['runs']}; REQ = R['req']; LIM = R['lim']
item = lambda key, i: next(x for x in LK[key]['items'] if x['i'] == i)
near = lambda o, i: next(c for c in CH[o]['near'] if c['i'] == i)
N = {
    'chars': f"{R['manualLen']:,}", 'mtok': f"{R['manualTok']:,}", 'alltok': f"{REQ['all']['total']:,}", 'bgn': str(R['bgN']), 'vocab': f"{R['vocab']:,}",
    'd5': DOCS[4], 'd6': DOCS[5], 'd9': DOCS[8], 'd13': DOCS[12], 'd28': DOCS[27], 'sys': R['sys'],
    # 24 维
    'q4': f4(qv[K4]), 'w0': f3(W[0][2]), 'w0raw': f3(R['words'][0]['idf']), 'w7raw': f3(R['words'][7]['idf']), 'wnorm': f"{R['words'][0]['idf'] / W[0][2]:.2f}", 'qn': f4(qn), 'd5n': f4(d5['n']), 'd6n': f3(d6['n']), 'dot5': f4(d5['dot']), 'dot6': f4(d6['dot']), 'cos5': f3(d5['cos']), 'cos6': f3(d6['cos']), 'cos9': f3(R['dv']['8']['cos']),
    'nn5': f4(qn * d5['n']), 'nn6': f4(qn * d6['n']), 'p1a': f3(qv[0]), 'p1b': f3(d5['v'][0]), 'p4a': f4(qv[3]), 'p4b': f4(d5['v'][3]), 'p4p': f4(prod[3]), 'p4pc': f"{prod[3] / sum(prod) * 100:.0f}",
    'c4th': f3(CA[VR[3]]), 'n4th': name(VR[3]),
    'pcos': f3(R['pair']['cos']), 'pa': R['pair']['a'], 'pb': R['pair']['b'], 'pshare': '、'.join(R['pair']['share']),
    'cos13': neg(f3(CA[12])), 'cos28': neg(f3(CA[27])),
    # 请求
    'r3sys': str(REQ['k3']['sys']), 'r3ctx': str(REQ['k3']['ctxTok']), 'r3q': str(REQ['k3']['q']), 'r3tot': str(REQ['k3']['total']), 'r1tot': str(REQ['k1']['total']),
    'r3pct': f"{REQ['k3']['total'] / REQ['all']['total'] * 100:.0f}",
    # 对比学习
    'tau': f'{TAU:g}', **{f'z{i}': f'{v:.1f}' for i, v in enumerate(z)}, **{f'rel{i}': f4(v) if i else '1' for i, v in enumerate(rel)}, 'rels': f4(REL_SUM), **{f'P{i}': f3(v) for i, v in enumerate(P)}, 'loss': f3(LOSS),
    'steps': str(STEPS), 'eta': f'{ETA:g}', **{f'af{i}': neg(f2(v)) for i, v in enumerate(AFTER)}, 'paf': f3(PA),
    # 切块
    'c0n': str(CH[0]['n']), 'c20n': str(CH[20]['n']), 'c20chars': f"{CH[20]['chars']:,}", 'c20more': f"{(CH[20]['chars'] / R['manualLen'] - 1) * 100:.0f}", 'cA': f3(near(0, 2)['cos']), 'cB': f3(near(0, 3)['cos']), 'cBtext': near(0, 3)['text'], 'cF': f3(near(20, 4)['cos']), 'cFr': str(near(20, 4)['rank']),
    'anslen': str(R['chunk']['a1'] - R['chunk']['a0']),
    # top-k
    'park1': f3(LK['park']['vs'][0]), 'card28': f3(item('card', 28)['cos']), 'card18': f3(item('card', 17)['cos']), 'hyde18': f3(item('hyde', 17)['cos']), 'hyde29': f3(item('hyde', 28)['cos']), 'hyde29r': str(item('hyde', 28)['v']),
    'toolq': LK['tool']['q'], 'tool5': f3(item('tool', 4)['cos']), 'tool6': f3(item('tool', 5)['cos']),
    'cp25': f3(item('cp', 24)['cos']), 'cp22': f3(item('cp', 21)['cos']),
    # BM25
    'avg': f"{bm['avg']:.3f}", 'len5': str(B5['len']), 'len6': str(B6['len']), 'lr5': f"{B5['len'] / bm['avg']:.4f}", 'K5': f3(kf['K']), 'brk5': f"{1 - B + B * B5['len'] / bm['avg']:.4f}",
    'idf_nn': f3(nn['idf']), 'idf_kf': f3(kf['idf']), 'odds_kf': f3((40 - 3 + .5) / (3 + .5)), 'odds_nn': f3((40 - 1 + .5) / 1.5), 'odds_kf1': f3(1 + 37.5 / 3.5), 'odds_nn1': f3(1 + 39.5 / 1.5), 'mult_kf': f3(2 * 2.5 / (2 + kf['K'])), 'den_kf': f3(2 + kf['K']), 'mult_1': f3(2.5 / (1 + kf['K'])), 'den_1': f3(1 + kf['K']),
    'bk_kf': f3(kf['part']), 'bk_nn': f3(nn['part']), 'bk_nk': f3(part(B5, '奶开')['part']), 'bk_fh': f3(part(B5, '封后')['part']), 'b5': f3(B5['score']), 'b6': f3(B6['score']), 'b9': f3(B9['score']),
    # RRF
    'r61': f4(1 / 61), 'r62': f4(1 / 62), 'r63': f4(1 / 63), 'rs12': f4(rr(1, 2)), 'rs33': f4(rr(3, 3)), 'rs13': f4(rr(1, 3)),
    # LIM
    'lim1': f"{LIM['k10'][0]:.1f}", 'lim5': f"{LIM['k10'][4]:.1f}", 'lim10': f"{LIM['k10'][9]:.1f}", 'lim3m': f"{LIM['k3'][1]:.1f}",
}
for k, v in ST.items():
    if k not in ('n', 'ties'): N[f'{k}1'], N[f'{k}5'] = str(v[0]), str(v[1])
for i, tag in ((4, '5'), (5, '6'), (8, '9')):
    p = R['rr']['parts'][str(i)]
    N.update({f'rr{tag}c': f3(p['cos']), f'rr{tag}e': f3(p['exact']), f'rr{tag}v': f3(p['cov']), f'rr{tag}n': f2(p['num']), f'rr{tag}t': f3(p['total'])})
N['wordtable'] = '\n'.join(f'| <span style="white-space:nowrap">{t}</span> | {df} | {w:.3f} | {v:.3f} | {w*v:.4f} |' for t, df, w, v in W)
N['wordsum'] = ' + '.join(f'{w*v:.4f}' for _, _, w, v in W[:4]); N['wordsum2'] = ' + '.join(f'{w*v:.4f}' for _, _, w, v in W[4:])
N['wordcos'] = '\n'.join(f'| {a} 和 {b} | {neg(f3(c))} |' for a, b, c in R['wordcos'])
def reqtext(ids): return '<资料>\n' + '\n'.join(f'[{no(i)}] {DOCS[i]}' for i in ids) + '\n</资料>\n\n' + QM
assert reqtext(VR[:3]) == REQ['k3']['ctx'] + QM
N['ctx3'] = reqtext(VR[:3])
SHORT = '<资料>\n' + '\n'.join(f'[{no(i)}] {name(i)}：…' for i in VR[:3]) + '\n</资料>\n\n' + QM   # 排版用的缩略，完整内容是 ctx3
N['reqjson'] = json.dumps({"model": "claude-sonnet-5-6", "max_tokens": 1024, "system": R['sys'], "messages": [{"role": "user", "content": SHORT}]}, ensure_ascii=False, indent=2)
assert ST['ties'] == [Q], ST['ties']   # 只有贯穿的那个问题是并列第一
mk = R['multi']['k']
N['ktable'] = '\n'.join(f"| {k} | {mk[str(k)]['got']} / 5 = {mk[str(k)]['got'] / 5 * 100:.0f}% | {mk[str(k)]['noise']} |" for k in (3, 5, 12, 17))
assert R['multi']['vr'] == [1, 2, 4, 12, 17] and sorted(R['multi']['hr']) == [1, 2, 3, 4, 5]   # 混合之后 5 条相关正好是前 5 名
assert [item('tool', 4)[x] for x in ('b', 'v', 'h')] == [1, 1, 1] and abs(R['words'][0]['idf'] - (math.log(85 / 7) + 1)) < 1e-9

# ———— SVG 小工具：颜色只用 CSS 变量。问题 = accent，答案/相关 = ok，出错 = warn ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None, raw=False):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{s if raw else esc(s)}</text>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{max(h,1):.1f}" rx="{rx}" style="fill:var(--{col}){";fill-opacity:"+str(op) if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
def span(s, col, bold=False): return f'<tspan style="fill:var(--{col})"{" font-weight=\"600\"" if bold else ""}>{esc(s)}</tspan>'
figs = {}

# 图 1：流水线
def node(x, y, a, b_, col, w=100):
    return box(x, y, w, 54, col, 1.8) + text(x + w/2, y + 23, a, col, 15, 'middle', weight=600) + text(x + w/2, y + 43, b_, 'muted', 13, 'middle', raw=True)
X4 = [6, 128, 250, 372]
b = text(6, 20, '离线：资料入库，只做一次', 'muted', 14)
for x, (a, c) in zip(X4, (('手册', f'{R["manualLen"]:,} 字'), ('① 切块', '40 条'), ('② 向量化', '40 个向量'), ('③ 入库', '向量 + 原文'))): b += node(x, 32, a, c, 'fg')
for i in range(3): b += arrow(X4[i] + 102, 59, X4[i+1] - 3, 59, 'muted', 1.8)
b += text(6, 126, '在线：每问一次，做一遍', 'muted', 14)
b += node(X4[0], 138, '问题', '牛奶能放多久', 'accent') + node(X4[1], 138, '④ 向量化', '1 个向量', 'accent') + node(X4[3], 138, '⑤ 比对排序', '取前 <tspan font-style="italic">k</tspan> 条', 'accent')
b += arrow(X4[0] + 102, 165, X4[1] - 3, 165, 'accent', 1.8) + arrow(X4[1] + 102, 165, X4[3] - 3, 165, 'accent', 1.8) + arrow(422, 88, 422, 135, 'muted', 1.8)
b += node(X4[3], 226, '⑥ 拼上下文', '资料 + 问题', 'accent') + node(X4[1], 226, '⑦ 模型回答', '48 小时内用完', 'ok')
b += arrow(422, 194, 422, 223, 'accent', 1.8) + arrow(X4[3] - 2, 253, X4[1] + 103, 253, 'accent', 1.8)
figs['fig1'] = fig(480, 286, 'RAG 流水线：离线切块、向量化、入库，在线向量化问题、排序、拼上下文、回答', b,
                   '图 1　RAG 的七步。上面一行是离线做的，资料不变就不用重做；下面蓝色的路每问一次走一遍。②和④用的是同一个模型。')

# 图 2：2 维箭头
sc = 30; ox, oy = 166, 222
X = lambda v: ox + v * sc
Y = lambda v: oy - v * sc
b = ''
for v in range(-5, 11): b += line(X(v), Y(-0.6), X(v), Y(7), 'line', 0.8)
for v in range(0, 8): b += line(X(-5.3), Y(v), X(10.2), Y(v), 'line', 0.8)
b += line(X(-5.3), Y(0), X(10.2), Y(0), 'muted', 1.4) + line(X(0), Y(-0.6), X(0), Y(7), 'muted', 1.4)
b += text(X(10.2), Y(0) + 20, '讲「奶」', 'muted', 14, 'end') + text(X(0) - 8, Y(7) + 12, '讲「能放多久」', 'muted', 14, 'end')
for i, nm, v in D2: b += arrow(X(0), Y(0), X(v[0]), Y(v[1]), 'ok' if i == 4 else 'muted', 3 if i == 4 else 2)
b += arrow(X(0), Y(0), X(q2[0]), Y(q2[1]), 'accent', 3)
a1, a2 = math.atan2(6, 8), math.atan2(4, 3); r_ = 2.4 * sc
b += f'<path d="M{X(0)+r_*math.cos(a1):.1f} {Y(0)-r_*math.sin(a1):.1f} A{r_:.1f} {r_:.1f} 0 0 0 {X(0)+r_*math.cos(a2):.1f} {Y(0)-r_*math.sin(a2):.1f}" {S_("warn", 2.4)}/>'
am = (a1 + a2) / 2; b += text(X(0) + (r_ + 14) * math.cos(am) - 6, Y(0) - (r_ + 14) * math.sin(am) + 4, 'θ', 'warn', 17, 'middle', italic=True)
b += text(X(3), Y(4) - 12, '问题 (3, 4)', 'accent', 15, 'middle', weight=600)
b += text(X(8) + 6, Y(6) - 10, '第 5 条 牛奶 (8, 6)', 'ok', 15, 'middle', weight=600)
b += text(X(0) - 8, Y(5) + 2, '第 9 条 咖啡豆 (0, 5)', 'fg', 14, 'end')
b += text(X(5) + 4, Y(0) - 12, '第 13 条 奶泡 (5, 0)', 'fg', 14, 'start')
b += text(X(-5.3) + 2, Y(3) - 12, '第 28 条 灭火器 (−4, 3)', 'fg', 14)
figs['fig2'] = fig(480, 250, '问题和四条资料的 2 维向量画成箭头', b,
                   '图 2　问题（蓝）和四条资料的 2 维向量（示意数字）。看蓝色和绿色两支箭头之间的夹角 <i>θ</i>：它最小，所以第 5 条和问题最近。')

# 图 3：24 维逐项相乘
def row24(vals, y0, h, col, mx):
    s = line(12, y0, 468, y0, 'line', 1.2)
    for j, v in enumerate(vals):
        hh = h * abs(v) / mx; c = col if v >= 0 else 'warn'
        s += rect(14 + j * 18.9, y0 - hh if v >= 0 else y0, 14, hh, c, 1.5)
    return s
mxv = max(max(map(abs, qv)), max(map(abs, d5['v'])))
b = text(12, 18, '', raw=True).replace('</text>', '') + span('问题 ', 'accent', True) + f'<tspan font-style="italic" style="fill:var(--accent)">q</tspan>' + span(f'，长度 {f3(qn)}', 'accent') + '</text>'
b += row24(qv, 76, 48, 'accent', mxv)
b += text(12, 146, '', raw=True).replace('</text>', '') + span('第 5 条 ', 'ok', True) + f'<tspan font-style="italic" style="fill:var(--ok)">d</tspan>' + span(f'，长度 {f3(d5["n"])}', 'ok') + '</text>'
b += row24(d5['v'], 204, 48, 'ok', mxv)
b += text(12, 268, f'逐项相乘，24 个乘积加起来 = {f4(d5["dot"])}', 'fg', 15, weight=600)
b += row24(prod, 322, 44, 'fg', max(map(abs, prod)))
b += text(14 + 3 * 18.9 + 22, 296, f'第 4 个：{f4(prod[3])}', 'muted', 14)
figs['fig3'] = fig(480, 336, '问题与第 5 条的 24 维向量和逐项乘积', b,
                   '图 3　真实的 24 维向量，一根柱子是一个数，橙色是负数。看上下对应的位置：两边同高同低，乘积就是正的，加起来就大。')

# 图 4：9 句话的投影
CX, CY, RR = 236, 176, 130
PX = lambda p: (CX + p[0] * RR, CY - p[1] * RR)
b = f'<circle cx="{CX}" cy="{CY}" r="{RR}" {S_("line", 1.2, "3 4")}/>' + line(CX - RR - 12, CY, CX + RR + 12, CY, 'line', 1.2) + line(CX, CY - RR - 8, CX, CY + RR + 8, 'line', 1.2)
COLS = ['ok', 'warn', 'muted']
for s in R['sents']:
    x, y = PX(s['p']); b += line(CX, CY, x, y, COLS[s['t']], 1.6) + f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" {C(COLS[s["t"]])}/>'
x, y = PX(R['qp']); b += arrow(CX, CY, x, y, 'accent', 3)
LAB4 = {0: (290, 26, 'start'), 1: (8, 26, 'start'), 2: (CX, 330, 'middle')}
for t, (lx, ly, an) in LAB4.items():
    for j, s in enumerate([s for s in R['sents'] if s['t'] == t]): b += text(lx, ly + j * 19, s['s'], COLS[t], 13, an)
b += text(x + 10, y + 5, '问题', 'accent', 15, weight=600)
figs['fig4'] = fig(480, 378, '九句话的 24 维向量投影到一个平面上，分成三簇', b,
                   '图 4　9 句话的 24 维向量，投影到其中一个平面上。绿色在讲牛奶，橙色在讲报修，灰色在讲消防。同一件事的不同说法挤在一起，蓝色的问题落在绿色那一簇里。')

# 图 5：排序
b = ''; TOP = 8
for r, i in enumerate(VR[:TOP]):
    y = 10 + r * 32 + (14 if r >= 3 else 0); c = 'ok' if i == 4 else 'line'
    b += text(8, y + 17, f'{r+1}', 'muted', 14) + text(30, y + 17, f'{no(i)} {name(i)}', 'ok' if i == 4 else 'fg', 15, weight=600 if i == 4 else None)
    b += rect(172, y, 236 * CA[i], 23, c) + text(172 + 236 * CA[i] + 8, y + 17, f3(CA[i]), 'ok' if i == 4 else 'muted', 15)
yk = 10 + 3 * 32 + 2; b += line(8, yk, 472, yk, 'warn', 1.8, '6 5') + text(472, yk - 6, '<tspan font-style="italic">k</tspan> = 3', 'warn', 14, 'end', raw=True)
figs['fig5'] = fig(480, 10 + TOP * 32 + 14, '40 条按余弦相似度排序的前 8 名', b,
                   f'图 5　40 条手册按和问题的余弦相似度排序，这里是前 8 名。绿色是真正的答案，它排在第 2。橙色虚线以上是取走的 3 条。')

# 图 6：对比学习前后
def circ(cx, title, q_, ds, cs):
    cy, r = 142, 84; s = f'<circle cx="{cx}" cy="{cy}" r="{r}" {S_("line", 1.2, "3 4")}/>' + text(cx, 22, title, 'fg', 15, 'middle', weight=600)
    for k, ((i, nm, _), d) in enumerate(zip(D2, ds)):
        c = 'ok' if i == 4 else 'muted'; x, y = cx + r * d[0], cy - r * d[1]
        s += arrow(cx, cy, x, y, c, 2.6 if i == 4 else 1.8)
    x, y = cx + r * q_[0], cy - r * q_[1]; s += arrow(cx, cy, x, y, 'accent', 2.8)
    return s, cy, r
def lab6(cx, cy, r, d, s, col, dx=0, dy=0):
    x, y = cx + (r + 8) * d[0], cy - (r + 8) * d[1]
    return text(x + dx, y + dy + 4, s, col, 14, 'start' if d[0] > 0.25 else 'end' if d[0] < -0.25 else 'middle')
U = [unit(q2)] + [unit(v) for _, _, v in D2]
s1, cy, r = circ(116, '训练前', U[0], U[1:], C2); s2, _, _ = circ(356, f'走 {STEPS} 步之后', VA[0], VA[1:], AFTER)
b = s1 + s2 + arrow(216, 206, 254, 206, 'fg', 2)
b += lab6(116, cy, r, U[0], '问题', 'accent', 0, -8) + lab6(116, cy, r, U[1], '牛奶', 'ok', 2, 2) + lab6(116, cy, r, U[2], '咖啡豆', 'muted', -6, -4) + lab6(116, cy, r, U[3], '奶泡', 'muted', -2, 14) + lab6(116, cy, r, U[4], '灭火器', 'muted', 6, -8)
b += lab6(356, cy, r, VA[0], '问题', 'accent', 0, -8) + lab6(356, cy, r, VA[1], '牛奶', 'ok', 2, 10) + lab6(356, cy, r, VA[2], '咖啡豆', 'muted', -6, -4) + lab6(356, cy, r, VA[3], '奶泡', 'muted', -2, 14) + lab6(356, cy, r, VA[4], '灭火器', 'muted', 6, -8)
b += text(116, 254, f'和牛奶 {f2(C2[0])}，和咖啡豆 {f2(C2[1])}', 'fg', 14, 'middle') + text(356, 254, f'和牛奶 {f2(AFTER[0])}，和咖啡豆 {f2(AFTER[1])}', 'fg', 14, 'middle')
b += text(116, 274, f'选对的概率 {f3(P[0])}', 'muted', 14, 'middle') + text(356, 274, f'选对的概率 {f3(PA)}', 'muted', 14, 'middle')
figs['fig6'] = fig(480, 284, '对比学习前后，问题与四条资料的方向', b,
                   '图 6　同一组箭头（都缩放到长度 1）按对比损失走 20 步的前后。蓝和绿靠拢，灰色的几支被推开。')

# 图 7：硬切把答案切成两半
c3, c4, c5 = near(0, 2), near(0, 3), near(20, 4); A0, A1 = R['chunk']['a0'], R['chunk']['a1']; M = ''.join(DOCS)
def cutrow(y, label, s, e, score, col, x0, head, tail):
    segs = [(s, min(e, A0), 'muted', False), (max(s, A0), min(e, A1), 'ok', True), (max(s, A1), e, 'muted', False)]
    body = ('……' if head else '')
    t = span('……', 'muted') if head else ''
    for a_, b_, c_, bd in segs:
        if b_ > a_: t += span(M[a_:b_], c_, bd)
    if tail: t += span('……', 'muted')
    return box(6, y, 468, 58, col, 2) + text(16, y + 20, label, col, 14, weight=600) + text(464, y + 20, score, col, 14, 'end') + f'<text x="{x0}" y="{y+45:.1f}" font-size="14">{t}</text>'
b = text(6, 18, '每 60 字一刀，不重叠', 'fg', 15, weight=600)
b += cutrow(28, '第 3 块的结尾', A0 - 17, c3['e'], f'余弦 {f3(c3["cos"])}，排第 {c3["rank"]}', 'warn', 14, True, False)
b += cutrow(94, '第 4 块的开头', c4['s'], A1 + 12, f'余弦 {f3(c4["cos"])}，排第 {c4["rank"]}', 'warn', 14, False, True)
b += text(6, 182, '每 60 字一刀，下一块往回退 20 字', 'fg', 15, weight=600)
b += cutrow(192, '第 5 块的中间', A0 - 5, A1 + 3, f'余弦 {f3(c5["cos"])}，排第 {c5["rank"]}', 'ok', 14, True, True)
figs['fig7'] = fig(480, 256, '按 60 字硬切，答案被切成两半；重叠 20 字后答案完整', b,
                   '图 7　整本手册连成一篇，按 60 字硬切。绿字是答案那句。上面两块各拿到半句；重叠 20 字之后，有一块拿到了完整的一句。')

# 图 8：闭店 5 条相关的名次
ms, mo = R['multi']['scores'], R['multi']['order']; nb = 17; bw = 25.4; x0 = 40; base = 186; H8 = 140
b = ''
for v in (0, 0.4, 0.8): b += line(x0, base - H8 * v / 0.8, 474, base - H8 * v / 0.8, 'line', 1) + text(x0 - 6, base - H8 * v / 0.8 + 5, f'{v:g}', 'muted', 13, 'end')
for r in range(nb):
    c = 'ok' if mo[r] in R['multi']['rel'] else 'line'
    b += rect(x0 + 3 + r * bw, base - H8 * ms[r] / 0.8, bw - 6, H8 * ms[r] / 0.8, c, 2) + text(x0 + (r + .5) * bw, base + 18, str(r + 1), 'ok' if c == 'ok' else 'muted', 13, 'middle')
for k in (3, 12):
    xk = x0 + k * bw; b += line(xk, 26, xk, base, 'warn', 1.8, '6 5') + text(xk, 18, f'<tspan font-style="italic">k</tspan> = {k}', 'warn', 14, 'middle', raw=True)
figs['fig8'] = fig(480, 212, '「闭店要做哪些事」的检索结果排序，5 条相关分散在前 17 名', b,
                   '图 8　「闭店要做哪些事」的前 17 名，横轴是名次，纵轴是余弦相似度。绿色是 5 条真正相关的。看两条橙色虚线：往右挪能多盖住绿色，也多盖住灰色。')

# 图 9：问法带偏与 HyDE
def panel(y, head, ids, sc_, col):
    s = text(8, y, head, col, 15, weight=600)
    for r, (i, v) in enumerate(zip(ids, sc_)):
        yy = y + 12 + r * 30; good = i == 17
        s += text(8, yy + 16, f'{no(i)} {name(i)}', 'ok' if good else 'fg', 15, weight=600 if good else None) + rect(150, yy, 240 * v, 21, 'ok' if good else 'line') + text(150 + 240 * v + 8, yy + 16, f3(v), 'ok' if good else 'muted', 14)
    return s
b = panel(20, '拿问题去搜：「刷卡刷不了怎么办」', LK['card']['vtop'][:3], LK['card']['vs'][:3], 'accent')
b += panel(148, '拿假想的答案去搜：「刷卡失败时先检查网络……」', LK['hyde']['vtop'][:3], LK['hyde']['vs'][:3], 'accent')
figs['fig9'] = fig(480, 254, '用问题检索与用假想答案检索的前三名对比', b,
                   '图 9　同一件事，两种写法去搜的前 3 名。绿色是正确的条目：拿问题搜排第 2，换成像答案的一句话去搜排第 1。')

# 图 10：Lost in the Middle（上一讲的示意曲线）
x0, x1, y0, y1 = 52, 466, 22, 196; lo, hi = 45, 80
LX = lambda t: x0 + (x1 - x0) * t
LY = lambda v: y0 + (hi - v) / (hi - lo) * (y1 - y0)
b = ''
for v in (50, 60, 70, 80): b += line(x0, LY(v), x1, LY(v), 'line', 1) + text(x0 - 6, LY(v) + 5, f'{v}%', 'muted', 13, 'end')
b += line(x0, LY(56.1), x1, LY(56.1), 'muted', 1.5, '5 4')
b += '<polyline points="' + ' '.join(f'{LX(i/100):.1f},{LY(v):.1f}' for i, v in enumerate(LIM['curve'])) + f'" {S_("warn", 2.6)}/>'
for i, v in enumerate(LIM['k10']):
    b += f'<circle cx="{LX(i/9):.1f}" cy="{LY(v):.1f}" r="{6 if i in (0, 4, 9) else 3.5}" {C("ok" if i in (0, 4, 9) else "warn")}/>'
b += text(LX(0) + 12, LY(LIM['k10'][0]) + 6, f'排第 1：{LIM["k10"][0]:.1f}%', 'ok', 15, weight=600)
b += text(LX(4/9), LY(50) + 18, f'排第 5：{LIM["k10"][4]:.1f}%', 'ok', 15, 'middle', weight=600)
b += text(LX(1) - 6, LY(LIM['k10'][9]) - 14, f'排第 10：{LIM["k10"][9]:.1f}%', 'ok', 15, 'end', weight=600)
b += text(LX(.5), LY(56.1) - 5, '不给任何资料：56.1%', 'muted', 14, 'middle')
b += text(x0, y1 + 22, '上下文开头', 'muted', 13) + text(x1, y1 + 22, '上下文末尾', 'muted', 13, 'end')
figs['fig10'] = fig(480, 226, '答案在 10 条资料里的位置与示意命中率', b,
                    '图 10　上一讲那条示意曲线（拟合 GPT-3.5-Turbo 在 20 篇文档上的五个实测点），换成 10 条资料来看。绿点是答案排第 1、第 5、第 10 时的命中率。')

# 图 11：BM25 逐词堆叠
b = ''; sc_ = 326 / B5['score']
for r, (i, bb) in enumerate(((4, B5), (5, B6), (8, B9))):
    y = 34 + r * 62; x = 84; b += text(8, y + 24, name(i), 'ok' if i == 4 else 'fg', 15, weight=600 if i == 4 else None)
    for x_ in [p for p in bb['parts'] if p['f']]:
        w = x_['part'] * sc_; hi_ = x_['t'] == '牛奶'
        b += rect(x, y, w - 2, 34, 'ok' if hi_ else 'line') + text(x + w/2 - 1, y - 6, x_['t'], 'ok' if hi_ else 'muted', 14, 'middle') + (f'<text x="{x + w/2 - 1:.1f}" y="{y + 22}" font-size="14" text-anchor="middle" style="fill:var(--{"paper" if hi_ else "fg"})">{x_["part"]:.3f}</text>')
        x += w
    b += text(x + 6, y + 23, f3(bb['score']), 'ok' if i == 4 else 'fg', 15, weight=600)
figs['fig11'] = fig(480, 200, '三条资料的 BM25 得分按词拆开', b,
                    '图 11　三条资料的 BM25 总分，按词拆开。看绿色那一块：「牛奶」这个词只有第 5 条里有，差距就是它拉开的。')

# 图 12：RRF
b = ''; colx = [54, 190]; ys = {1: 62, 2: 108, 3: 154}
b += text(colx[0], 24, '关键词名次', 'muted', 14, 'middle') + text(colx[1], 24, '向量名次', 'muted', 14, 'middle') + text(362, 24, '两份得分相加', 'muted', 14, 'middle')
ORD = {4: (1, 2), 5: (2, 1), 8: (3, 3)}
for i, (a_, v_) in ORD.items():
    c = 'ok' if i == 4 else 'fg'; lc = 'ok' if i == 4 else 'muted'
    b += line(colx[0] + 48, ys[a_], colx[1] - 48, ys[v_], lc, 1.8)
    for cx_, r in ((colx[0], a_), (colx[1], v_)):
        b += box(cx_ - 46, ys[r] - 17, 92, 34, lc, 1.8) + text(cx_, ys[r] + 5, f'{r}　{name(i)}', c, 15, 'middle')
for i, y in ((4, 62), (5, 108), (8, 154)):
    a_, v_ = ORD[i]; c = 'ok' if i == 4 else 'fg'; wt = 600 if i == 4 else None
    b += text(258, y + 5, name(i), c, 15, weight=wt) + text(318, y + 5, f'1/{60+a_} + 1/{60+v_} = {rr(a_, v_):.4f}', c, 15, weight=wt)
figs['fig12'] = fig(480, 182, '两份名次用 RRF 合并', b,
                    '图 12　左边两列是两份名次，连线两头是同一条资料；右边是合并后的得分。牛奶和植物奶的两个名次正好互换，得分一样。')

# 图 13：分开读与一起读
b = text(118, 20, 'embedding：分开读', 'fg', 15, 'middle', weight=600) + text(362, 20, 'reranker：一起读', 'fg', 15, 'middle', weight=600)
def nb_(x, y, w, h, s, col, dash=None): return box(x, y, w, h, col, 1.8, dash=dash) + text(x + w/2, y + h/2 + 5, s, col, 14, 'middle')
b += nb_(10, 36, 100, 32, '问题', 'accent') + nb_(126, 36, 100, 32, '一条资料', 'fg') + nb_(10, 94, 100, 32, '模型', 'muted') + nb_(126, 94, 100, 32, '模型', 'muted') + nb_(10, 152, 100, 32, '一个向量', 'accent') + nb_(126, 152, 100, 32, '一个向量', 'fg')
for x in (60, 176): b += arrow(x, 69, x, 92, 'muted', 1.8) + arrow(x, 127, x, 150, 'muted', 1.8)
b += arrow(60, 185, 104, 214, 'muted', 1.8) + arrow(176, 185, 132, 214, 'muted', 1.8) + text(118, 232, '夹角的余弦', 'fg', 15, 'middle')
b += nb_(262, 36, 90, 32, '问题', 'accent') + nb_(358, 36, 108, 32, '一条资料', 'fg') + nb_(262, 94, 204, 90, '', 'muted')
b += text(364, 134, '模型', 'muted', 14, 'middle') + text(364, 156, '两边的 token 互相看', 'muted', 13, 'middle')
b += arrow(307, 69, 307, 92, 'muted', 1.8) + arrow(412, 69, 412, 92, 'muted', 1.8) + arrow(364, 185, 364, 214, 'muted', 1.8) + text(364, 232, '一个分数', 'fg', 15, 'middle')
figs['fig13'] = fig(480, 242, 'embedding 模型分开读问题和资料，reranker 把两者拼在一起读', b,
                    '图 13　左：资料的向量可以提前算好，但算的时候不知道会被问什么。右：问题和资料一起进模型，看得更细，但每一条都要现读一遍。')

# ———— 输出 ————
toy = {'q': list(q2), 'docs': [{'i': i, 'name': nm, 'v': list(v)} for i, nm, v in D2]}
(HERE / 'toy.json').write_text(json.dumps({**toy, 'n': N}, ensure_ascii=False, indent=1), encoding='utf-8')
LAB = ROOT / 'public/labs/rag-embedding/index.html'
lab = LAB.read_text(encoding='utf-8')
lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
assert '/*TOY*/{"q"' in lab2
if lab2 != lab: LAB.write_text(lab2, encoding='utf-8')
if __name__ == '__main__':
    src = (HERE / 'article.src.md').read_text(encoding='utf-8')
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
    left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
    (ROOT / 'src/content/blog/rag-embedding.md').write_text(src, encoding='utf-8')
    print(json.dumps({k: v for k, v in N.items() if not k.endswith('table') and k not in ('reqjson', 'ctx3')}, ensure_ascii=False))
