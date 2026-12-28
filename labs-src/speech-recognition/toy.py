"""《语音识别》一讲的贯穿算例。只用 Python 标准库；小网络训练调用同目录的 snap.mjs（需要 node）。
运行：python3 labs-src/speech-recognition/toy.py
  → 列出 81 种写法、填表、算份额、填错误率的表，画全部分镜图
  → 填好 article.src.md 里的 {{figN}} 与 {{n:名字}}，生成 src/content/blog/speech-recognition.md
  → 写出 toy.json，并把它和 core.js 填进实验页的 /*TOY*/…/*END*/ 与 /*CORE*/…/*ENDCORE*/
颜色约定（文章与实验一致）：灰 = 空白；蓝 accent =「你」（第一个字）；橙 warn =「好」（第二个字）；绿 ok = 加起来的结果。
"""
import itertools, json, math, pathlib, re, subprocess
from collections import defaultdict
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 贯穿算例：4 帧，每帧在「空、你、好」里给概率 ————
SYM = '空你好'
P = [(.1, .8, .1), (.3, .5, .2), (.2, .2, .6), (.5, .1, .4)]
TARGET = (1, 2)
def collapse(w):
    out, last = [], None
    for c in w:
        if c != last and c != 0: out.append(c)
        last = c
    return tuple(out)
prob = lambda w: math.prod(P[t][c] for t, c in enumerate(w))
ALL = defaultdict(list)
for w in itertools.product(range(3), repeat=4): ALL[collapse(w)].append((prob(w), w))
for v in ALL.values(): v.sort(key=lambda x: -x[0])
SUM = {k: sum(p for p, _ in v) for k, v in ALL.items()}
WAYS = ALL[TARGET]; TOT = SUM[TARGET]
assert len(WAYS) == 15 and abs(TOT - .5686) < 1e-12 and abs(sum(SUM.values()) - 1) < 1e-12 and sum(map(len, ALL.values())) == 81
SHARE = [[sum(p for p, w in WAYS if w[t] == c) / TOT for c in range(3)] for t in range(4)]
# 填表
Z = [0, 1, 0, 2, 0]; ROWN = ['空', '你', '空', '好', '空']
def table(P, z):
    A = [[0.0] * len(P) for _ in z]
    for t in range(len(P)):
        for s in range(len(z)):
            if t == 0: v = 1.0 if s < 2 else 0.0
            else:
                v = A[s][t-1] + (A[s-1][t-1] if s else 0)
                if s > 1 and z[s] != 0 and z[s] != z[s-2]: v += A[s-2][t-1]
            A[s][t] = v * P[t][z[s]]
    return A
A = table(P, Z)
assert abs(A[3][3] + A[4][3] - TOT) < 1e-12
def count(T, N):                               # 每格概率都当成 1，同一张表数出来的就是写法条数（相邻的字都不同）
    S = 2 * N + 1; a = [1, 1] + [0] * (S - 2)
    for _ in range(T - 1): a = [a[s] + (a[s-1] if s else 0) + (a[s-2] if s > 1 and s % 2 else 0) for s in range(S)]
    return a[-1] + a[-2]
assert count(4, 2) == 15
C50, C1500 = count(50, 4), count(1500, 120)
# 挪一点点核对梯度
def loss_nudge(t, c, d):
    Q = [list(r) for r in P]; e = [math.exp(math.log(v) + (d if k == c else 0)) for k, v in enumerate(P[t])]; Q[t] = [v / sum(e) for v in e]
    B = table(Q, Z); return -math.log(B[3][3] + B[4][3])
L0, L1 = loss_nudge(1, 1, 0), loss_nudge(1, 1, .01)
assert abs((L1 - L0) / .01 - (P[1][1] - SHARE[1][1])) < 2e-3
def one_step():
    Q = []
    for t in range(4):
        e = [math.exp(math.log(P[t][c]) - (P[t][c] - SHARE[t][c])) for c in range(3)]; Q.append([v / sum(e) for v in e])
    B = table(Q, Z); return B[3][3] + B[4][3], Q
AFTER, QAFTER = one_step()
# 交叉注意力：k = (p(你), p(好))，写第二个字时 q = (0, 6)
def cross(q):
    s = [q[0] * p[1] + q[1] * p[2] for p in P]; x = [v / math.sqrt(2) for v in s]; e = [math.exp(v) for v in x]; S = sum(e)
    return s, x, e, S, [v / S for v in e]
XA1, XA2 = cross((6, 0)), cross((0, 6))
# 错误率的表
REF, HYP = '明天下午三点见', '天下五三点钟见'
def edit(r, h):
    E = [[i + j if i * j == 0 else 0 for j in range(len(h) + 1)] for i in range(len(r) + 1)]
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1): E[i][j] = E[i-1][j-1] if r[i-1] == h[j-1] else 1 + min(E[i-1][j-1], E[i-1][j], E[i][j-1])
    return E
E_ = edit(REF, HYP); assert E_[7][7] == 3 and edit('好', '谢谢观看')[1][4] == 4 and edit('3点见', '三点见')[3][3] == 1
def back(E, r, h):
    i, j, ops, route = len(r), len(h), [], [(len(r), len(h))]
    while i or j:
        if i and j and r[i-1] == h[j-1]: ops.append(('', r[i-1], h[j-1])); i -= 1; j -= 1
        elif i and j and E[i][j] == E[i-1][j-1] + 1: ops.append(('换', r[i-1], h[j-1])); i -= 1; j -= 1
        elif i and E[i][j] == E[i-1][j] + 1: ops.append(('漏', r[i-1], '')); i -= 1
        else: ops.append(('多', '', h[j-1])); j -= 1
        route.append((i, j))
    return ops[::-1], route[::-1]
OPS, ROUTE = back(E_, REF, HYP)
# 小网络训练的快照（与实验 04 是同一份 core.js）
STEPS = [0, 20, 100, 400]
SN = json.loads(subprocess.run(['node', str(HERE / 'snap.mjs'), ','.join(map(str, STEPS))], capture_output=True, text=True, check=True).stdout)
assert abs(SN['toy']['table']['total'] - TOT) < 1e-12 and SN['toy']['wer']['errors'] == 3
assert all(abs(SN['toy']['shares']['G'][t][c] - SHARE[t][c]) < 1e-9 for t in range(4) for c in range(3))
assert all(abs(SN['toy']['table']['A'][t][s] - A[s][t]) < 1e-12 for t in range(4) for s in range(5))
snap = {s['step']: s for s in SN['snaps']}

# ———— SVG 小工具（与注意力一讲同一套），颜色只用 CSS 变量 ————
def CL(v): return f'style="fill:var(--{v})"'
def ST(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{";opacity:"+str(op) if op else ""};fill:none"'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None, op=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {ST(col, w, dash, op)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, L=9):
    ang = math.atan2(y2-y1, x2-x1); a = 0.42; bx, by = x2 - L*math.cos(ang), y2 - L*math.sin(ang)
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {CL(col)}/>'
def text(x, y, s, col='fg', anchor='start', size=16, weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {CL(col)}>{s}</text>'
it = lambda s: f'<tspan font-style="italic">{s}</tspan>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0):.1f}" height="{max(h,0):.1f}" rx="{rx}" style="fill:var(--{col}){";opacity:"+str(op) if op else ""}"/>'
def box(x, y, w, h, col='line', sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def poly(pts, col, w=2.2): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {ST(col, w)}/>'
def fig(n, w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>图 {n}　{cap}</figcaption>\n</figure>'
COL = {'空': 'muted', '你': 'accent', '好': 'warn', '妈': 'accent'}
def cell(x, y, ch, w=34, h=34, size=17, col=None):          # 一格：空白是灰框灰字，字是彩框彩字
    c = col or COL.get(ch, 'fg'); dash = '3 3' if ch == '空' else None
    return box(x, y, w, h, 'line' if ch == '空' else c, 1.8, 5, dash) + text(x + w/2, y + h/2 + size*0.36, ch, c, 'middle', size if ch != '空' else size - 2)
def cells(x, y, s, gap=4, **k):
    w = k.get('w', 34); return ''.join(cell(x + i*(w+gap), y, c, **k) for i, c in enumerate(s))
def num(v, d=4):
    t = f'{v:.{d}f}'.rstrip('0').rstrip('.'); return '0' if t in ('0', '-0', '') else t.replace('-', '−')
pct = lambda v, d=1: f'{v*100:.{d}f}%'
F = {}

# 图 1：1 s 的 50 帧，四个字，中间没有连线
b = text(20, 24, '1 s 的声音：50 帧', 'muted', size=15)
for i in range(50): b += rect(20 + i*8.8, 36, 7.2, 30, 'line', 1.5)
b += text(20, 190, '说的话：4 个字', 'muted', size=15)
for i, c in enumerate('今天下午'): b += box(96 + i*80, 128, 40, 40, 'accent', 1.8) + text(116 + i*80, 155, c, 'accent', 'middle', 20)
b += ''.join(line(116 + i*80, 124, 116 + i*80, 108, 'muted', 1.5, '3 4') for i in range(4))
b += text(240, 98, '哪几帧是哪个字？没有人标过', 'fg', 'middle', 16)
F[1] = fig(1, 480, 204, '一秒声音有五十帧，只对应四个字，中间的对应关系没有人标过', b, '上面一格是一帧，管 20 ms。训练数据只有上下两排，中间的连线是缺的。')

# 图 2：规则一
b = text(82, 22, '每帧写一个字', 'muted', 'middle', 15) + text(352, 22, '并掉重复之后', 'muted', 'middle', 15)
for r, s in enumerate(('你你好好', '你你你好', '你好好好')):
    y = 36 + r*52; b += cells(8, y, s) + arrow(176, y+17, 300, y+17, 'muted', 1.8) + cells(316, y, '你好')
    g = [len(list(v)) for _, v in itertools.groupby(s)]; x = 8
    for n, c in zip(g, '你好'):
        if n > 1: b += line(x + 4, y + 40, x + n*38 - 8, y + 40, COL[c], 2.5)
        x += n*38
F[2] = fig(2, 480, 196, '四帧各写一个字，把连着重复的并成一个，三种写法都得到你好', b, '下面画了横线的，是连着重复、要并成一个的。「你」拖长一点或「好」拖长一点，压出来都是「你好」。')

# 图 3：空白符
b = text(82, 22, '每帧写一个', 'muted', 'middle', 15) + text(268, 22, '先并重复', 'muted', 'middle', 15) + text(420, 22, '再删空白', 'muted', 'middle', 15)
for r, (s, m, o) in enumerate((('妈妈妈妈', '妈', '妈'), ('妈空妈妈', '妈空妈', '妈妈'))):
    y = 36 + r*60; b += cells(8, y, s) + arrow(166, y+17, 204, y+17, 'muted', 1.8) + cells(213, y, m) + arrow(332, y+17, 372, y+17, 'muted', 1.8) + cells(384, y, o)
F[3] = fig(3, 480, 146, '没有空白时四个妈只能压成一个妈，中间隔一个空白就能留下两个妈', b, '上面一行没有空白，四个「妈」并成一个。下面一行中间隔了一个空白，前后两个「妈」不挨着，就不会被并掉。')

# 图 4、5：概率表
def ptable(path=None):
    b = ''; X, Y, W, H, CW = 76, 34, 98, 46, 70
    for t in range(4): b += text(X + t*W + CW/2, 22, f'第 {t+1} 帧', 'muted', 'middle', 15)
    for c in range(3):
        b += text(56, Y + c*H + 25, SYM[c], COL[SYM[c]], 'end', 18, 600)
        for t in range(4):
            x, y = X + t*W, Y + c*H; on = path is None or path[t] == c
            b += rect(x, y, CW, 38, COL[SYM[c]], 5, round(0.08 + 0.42*P[t][c], 3) if on else 0.06)
            b += box(x, y, CW, 38, 'ok', 2.6, 5) if path and on else box(x, y, CW, 38, 'line', 1, 5)
            b += text(x + CW/2, y + 25, num(P[t][c], 1), 'fg' if on else 'muted', 'middle', 17, 600 if path and on else None)
    if path:
        for t in range(3): b += arrow(X + t*W + CW + 2, Y + path[t]*H + 19, X + (t+1)*W - 2, Y + path[t+1]*H + 19, 'ok', 2.2, 8)
    return b
F[4] = fig(4, 480, 176, '四帧各自给空、你、好的概率', ptable(), '一列是一帧，加起来是 1。颜色越浓，概率越大。前两帧偏向「你」，第 3 帧偏向「好」，第 4 帧在「空」和「好」之间犹豫。')
F[5] = fig(5, 480, 176, '一种写法就是在表里从左走到右的一条路', ptable((1, 1, 2, 0)), '「你 你 好 空」这种写法，就是每一列挑一格。绿框里的四个数相乘，是这种写法的概率。')

# 图 6：15 种写法
b = ''; mx = WAYS[0][0]
for i, (p, w) in enumerate(WAYS):
    y = 6 + i*27; b += cells(8, y, ''.join(SYM[c] for c in w), gap=3, w=26, h=22, size=14)
    b += rect(136, y + 2, 260*p/mx, 18, 'ok', 3, 0.75) + text(142 + 260*p/mx, y + 17, num(p), 'fg', size=15)
b += line(8, 6 + 15*27 + 2, 472, 6 + 15*27 + 2, 'line', 1.5) + text(136, 6 + 15*27 + 24, f'15 种加起来 = {num(TOT)}', 'ok', size=17, weight=600)
F[6] = fig(6, 480, 440, '能压成你好的十五种写法和各自的概率', b, '能压成「你好」的全部 15 种写法，从大到小排。绿条的长度是这种写法的概率。')

# 图 7：现在的概率与该占的份额
b = ''; Y0, HH = 200, 160
for t in range(4):
    x0 = 22 + t*116
    for k, (vals, lab) in enumerate(((P[t], '现在'), (SHARE[t], '份额'))):
        x, y = x0 + k*48, Y0
        for c in range(3):
            h = HH*vals[c]
            if h > 0.5: b += rect(x, y - h, 42, h, 'line' if c == 0 else COL[SYM[c]], 0, 1 if c == 0 else 0.8)
            y -= h
        b += text(x + 21, Y0 + 18, lab, 'muted', 'middle', 14)
    b += text(x0 + 45, Y0 + 42, f'第 {t+1} 帧', 'fg', 'middle', 15)
for i, (c, n) in enumerate((('line', '空'), ('accent', '你'), ('warn', '好'))): b += rect(150 + i*66, 6, 14, 14, c, 3) + text(170 + i*66, 19, n, 'fg', size=15)
F[7] = fig(7, 480, 252, '每一帧现在的概率和该占的份额对比', b, '每一帧两根柱子：左边是模型现在给的概率，右边是 15 种写法算出来的份额。训练就是让左边往右边靠。看第 1 帧：橙色没有了；第 4 帧：蓝色没有了。')

# 图 8：一格从哪几格来
def fromto(x0, title, tgt, srcs, bad, res):
    b = text(x0 + 104, 20, title, 'fg', 'middle', 15); X1, X2, H = x0 + 34, x0 + 152, 42
    b += text(X1 + 27, 44, '第 2 帧', 'muted', 'middle', 14) + text(X2 + 27, 44, '第 3 帧', 'muted', 'middle', 14)
    for s in range(5):
        y = 54 + s*H; on = s in srcs
        b += text(x0 + 24, y + 22, ROWN[s], COL[ROWN[s]], 'end', 16)
        b += box(X1, y, 54, 32, 'fg' if on else 'line', 1.8 if on else 1.2, 5) + text(X1 + 27, y + 21, num(A[s][1], 2), 'fg' if on else 'muted', 'middle', 15)
        if s == tgt: b += box(X2, y, 54, 32, 'ok', 2.6, 5) + text(X2 + 27, y + 21, num(A[s][2], 3), 'ok', 'middle', 15, 600)
        else: b += box(X2, y, 54, 32, 'line', 1.2, 5)
    for s in srcs: b += arrow(X1 + 56, 70 + s*H, X2 - 3, 70 + tgt*H + (s - tgt)*5, 'ok', 2.2)
    for s in bad:
        ax, ay, bx, by = X1 + 56, 70 + s*H, X2 - 3, 70 + tgt*H - 9; mx, my = ax + (bx-ax)*.42, ay + (by-ay)*.42
        b += line(ax, ay, bx, by, 'muted', 1.6, '4 4') + line(mx-6, my-6, mx+6, my+6, 'warn', 2.6) + line(mx-6, my+6, mx+6, my-6, 'warn', 2.6)
    return b
b = fromto(4, '这一行是字：最多三格', 3, (1, 2, 3), (), None) + fromto(250, '这一行是空：最多两格', 2, (1, 2), (0,), None)
F[8] = fig(8, 480, 268, '填表时一格的数从上一列的哪几格来', b, '绿框是正在填的一格，绿箭头指出它从上一列的哪几格来。左边是「好」这一行，三格都能来。右边是中间的「空」，最上面那格不能来：那样就把「你」跳过去了。')

# 图 9：填满的表
b = ''; X, Y, W, H = 66, 34, 88, 44
for t in range(4): b += text(X + t*W + W/2 - 3, 22, f'第 {t+1} 帧', 'muted', 'middle', 15)
for s in range(5):
    b += text(48, Y + s*H + 26, ROWN[s], COL[ROWN[s]], 'end', 17)
    for t in range(4):
        x, y = X + t*W, Y + s*H; end = t == 3 and s >= 3; v = A[s][t]
        b += (rect(x, y, W-6, H-6, 'ok', 5, 0.16) if end else '') + box(x, y, W-6, H-6, 'ok' if end else 'line', 2.4 if end else 1.3, 5)
        b += text(x + W/2 - 3, y + 25, num(v), 'ok' if end else ('muted' if v == 0 else 'fg'), 'middle', 16, 600 if end else None)
xr = X + 4*W; b += poly([(xr, Y + 3*H + 19), (xr + 9, Y + 3*H + 19), (xr + 9, Y + 4*H + 19), (xr, Y + 4*H + 19)], 'ok', 2)
b += text(X + 4*W - 6, Y + 5*H + 18, f'{num(A[3][3])} + {num(A[4][3])} = {num(TOT)}', 'ok', 'end', 17, 600)
F[9] = fig(9, 480, 284, '填满的五行四列表格，最后两格相加得到 0.5686', b, '一列一列从左往右填。最后一列里，停在「好」或停在「好」后面的「空」，都算把话写完了，两格加起来就是答案。')

# 图 10：小网络训练的四个时刻
TT = SN['TT']; CH = '空低中高'; TC = ['muted', 'accent', 'warn', 'ok']; b = ''; X, W = 60, 408; px = lambda i: X + W*i/TT
b += text(52, 24, '真实', 'muted', 'end', 14)
for (a, z), c in zip(SN['spans'], SN['text']): b += rect(px(a), 8, px(z) - px(a), 24, TC[c], 4, 0.85) + f'<text x="{(px(a)+px(z))/2:.1f}" y="26" font-size="16" text-anchor="middle" style="fill:var(--bg)">{CH[c]}</text>'
for k, s in enumerate(STEPS):
    y0 = 44 + k*84; h = 62; PP = snap[s]['P']
    b += line(X, y0 + h, X + W, y0 + h, 'line', 1.3) + line(X, y0, X + W, y0, 'line', 1, '2 4')
    b += text(52, y0 + 28, f'{s} 步', 'fg', 'end', 15) + text(52, y0 + h + 2, '0', 'muted', 'end', 14) + text(52, y0 + 8, '1', 'muted', 'end', 14)
    for c in (0, 1, 2, 3): b += poly([(px(i + .5), y0 + h - h*PP[i][c]) for i in range(TT)], TC[c] if c else 'muted', 1.4 if c == 0 else 2.6)
F[10] = fig(10, 480, 384, '训练到四个时刻时，每一帧写空、低、中、高的概率', b, '最上面是这段声音真实的样子，模型看不到。下面四格是训练到 0、20、100、400 步时，32 帧各自的概率：灰线是「空」，蓝、橙、绿是低、中、高。到 400 步，每个音只在一小段里冒出一个尖峰。')

# 图 11：逐帧挑与整句求和
b = text(96, 22, '两帧的概率', 'muted', 'middle', 15) + text(330, 22, '两句话各占多少', 'muted', 'middle', 15)
for t in range(2):
    b += text(80 + t*62, 48, f'第 {t+1} 帧', 'muted', 'middle', 14)
    for c, (n, v) in enumerate((('空', .6), ('好', .4))):
        x, y = 53 + t*62, 58 + c*44; b += rect(x, y, 54, 36, 'line' if c == 0 else 'warn', 5, 0.55 if c == 0 else 0.3) + (box(x, y, 54, 36, 'fg', 2.2, 5) if c == 0 else '') + text(x + 27, y + 24, f'{v}', 'fg', 'middle', 16)
b += text(40, 82, '空', 'muted', 'end', 16) + text(40, 126, '好', 'warn', 'end', 16)
x0, u = 270, 230; y = 58
b += text(x0 - 8, y + 24, '没字', 'muted', 'end', 15) + rect(x0, y, .36*u, 36, 'line', 3) + text(x0 + .36*u + 6, y + 24, '0.36', 'fg', size=16)
y = 102; x = x0
b += text(x0 - 8, y + 24, '好', 'warn', 'end', 16)
for v, n in ((.24, '好空'), (.24, '空好'), (.16, '好好')): b += rect(x + 0.5, y, v*u - 1.5, 36, 'warn', 3, 0.45) + text(x + v*u/2, y + 23, n, 'fg', 'middle', 14); x += v*u
b += text(x + 6, y + 24, '0.64', 'warn', size=16, weight=600)
F[11] = fig(11, 480, 152, '逐帧挑最大的得到空，按整句求和好占 0.64', b, '左边粗框是逐帧挑的结果，两帧都挑了「空」。右边按整句算：「好」有三种写法，加起来 0.64，比什么都没有的 0.36 大。')

# 图 12：各写各的与接着写
b = text(136, 22, '每帧各写各的', 'fg', 'middle', 15) + text(376, 22, '看着前一个字往下写', 'fg', 'middle', 15)
W12 = [('树木', .5*.5, .5*.98, True), ('数目', .5*.5, .5*.98, True), ('树目', .5*.5, .5*.02, False), ('数木', .5*.5, .5*.02, False)]
for i, (w, p, q, ok) in enumerate(W12):
    y = 38 + i*40; b += text(50, y + 21, w, 'fg' if ok else 'muted', 'end', 17)
    for x0, v in ((62, p), (302, q)): b += rect(x0, y, max(v*240, 1.5), 28, 'ok' if ok else 'line', 4, 0.8 if ok else None) + text(x0 + v*240 + 7, y + 20, f'{v:.2f}', 'fg' if ok else 'muted', size=16)
F[12] = fig(12, 480, 200, '同音的四种组合，各写各的时四种一样多，接着写时只剩两种', b, '绿色是真有的词，灰色是凑出来的。左边每帧各写各的，四种组合一样多。右边第二个字看着第一个字写，凑出来的两种几乎没有了。')

# 图 13：交叉注意力
def xpanel(x0, sh, written, title, col):
    b = text(x0 + 110, 20, title, 'fg', 'middle', 15); xs = [x0 + 6 + i*54 for i in range(4)]
    for i, x in enumerate(xs): b += box(x, 34, 46, 34, 'fg', 1.6, 5) + text(x + 23, 56, f'{i+1}', 'fg', 'middle', 16)
    xx = x0 + 110 - (len(written)*38 + 34)/2
    for c in written: b += cell(xx, 176, c, col=COL.get(c, 'muted')); xx += 38
    b += box(xx, 176, 34, 34, 'fg', 2.2, 5, '4 3'); qx = xx + 17
    for i, x in enumerate(xs): b += line(x + 23, 94, qx, 174, col, 0.8 + 9*sh[i], None, 0.85) + text(x + 23, 86, f'{sh[i]*100:.1f}%', 'fg', 'middle', 14)
    return b
b = xpanel(4, XA1[4], '', '写第一个字时', 'accent') + xpanel(250, XA2[4], '你', '写第二个字时', 'warn')
F[13] = fig(13, 480, 222, '写第一个字和第二个字时，注意力分给四帧的份额', b, '上面是 4 帧声音，下面的虚线框是正要写的那个字。线越粗，分到的注意力越多。写第一个字时多看第 1 帧，写完「你」再写下一个时，多看第 3 帧。')

# 图 14：三条路
b = ''
def node(x, y, w, s, col='line', tc='fg', h=34): return box(x, y, w, h, col, 1.8, 7) + text(x + w/2, y + h/2 + 5.5, s, tc, 'middle', 15)
for r, (t, parts) in enumerate((('CTC', (('每帧给概率', 120), ('并重复、删空白', 152))), ('编码器 + 解码器', (('解码器，用交叉注意力去听', 294),)), ('编码器 + 大模型', (('投影', 82), ('大模型接着写', 190))))):
    y = 8 + r*78; b += text(4, y + 14, t, 'fg', size=15, weight=600); yy = y + 24
    b += node(4, yy, 90, '编码器') ; x = 94
    for s, w in parts: b += arrow(x + 2, yy + 17, x + 20, yy + 17, 'muted', 1.8, 8); b += node(x + 22, yy, w, s); x += 22 + w
    b += arrow(x + 2, yy + 17, x + 20, yy + 17, 'muted', 1.8, 8) + text(x + 25, yy + 23, '文字', 'accent', size=16)
F[14] = fig(14, 480, 230, '三条路：CTC、编码器加解码器、编码器加大模型', b, '三条路都先用编码器把声音变成向量，差别在后半段由谁写字、怎么写。')

# 图 15：对齐
b = text(8, 44, '正确', 'muted', size=15) + text(8, 100, '识别', 'muted', size=15)
for i, (o, r, h) in enumerate(OPS):
    x = 58 + i*52; bad = o != ''
    for y, c in ((22, r), (78, h)):
        b += (box(x, y, 40, 34, 'warn' if bad else 'line', 2.2 if bad else 1.4, 5) + text(x + 20, y + 23, c, 'warn' if bad else 'fg', 'middle', 18)) if c else box(x, y, 40, 34, 'line', 1.4, 5, '3 3')
    b += line(x + 20, 58, x + 20, 76, 'warn' if bad else 'line', 2) if r and h else ''
    if o: b += text(x + 20, 134, o, 'warn', 'middle', 16, 600)
F[15] = fig(15, 480, 146, '正确文字和识别结果对齐，漏一个、换一个、多一个', b, '同一个字上下对上。橙色是三处错：漏了「明」，「午」换成了「五」，多了「钟」。')

# 图 16：填错误率的表
b = ''; X, Y, W, H = 88, 58, 47, 30
b += text(X + 4*W, 18, '识别结果', 'muted', 'middle', 14) + text(6, 30, '正确文字', 'muted', size=14)
RS = set(ROUTE)
for j in range(8): b += text(X + j*W + W/2, 46, HYP[j-1] if j else '无', 'fg' if j else 'muted', 'middle', 16)
for i in range(8):
    b += text(X - 12, Y + i*H + 20, REF[i-1] if i else '无', 'fg' if i else 'muted', 'end', 16)
    for j in range(8):
        x, y = X + j*W, Y + i*H; on = (i, j) in RS; k = ROUTE.index((i, j)) if on else 0; bad = on and k > 0 and OPS[k-1][0] != ''
        b += (rect(x + 2, y + 2, W-4, H-4, 'warn' if bad else 'line', 4, 0.35 if bad else 0.75) if on else '') + text(x + W/2, y + 20.5, str(E_[i][j]), 'fg' if on else 'muted', 'middle', 16, 600 if on else None)
F[16] = fig(16, 480, 302, '八行八列的最少错误数表和走到右下角的路线', b, '每格是「正确文字的前几个字，对上识别结果的前几个字，最少几处错」。从左上走到右下，灰底是没错的一步，橙底是多错一处的一步，一共三处。')

# ———— 正文里的数 ————
i4 = lambda v: f'{v:,}'
top = WAYS[0][0]
f2 = [(''.join(SYM[c] for c in w), p) for p, w in WAYS if w[1] == 1]
assert len(f2) == 8
n = {'tot': num(TOT), 'loss': f'{-math.log(TOT):.3f}', 'topshare': pct(top/TOT), 'rest': num(1 - TOT), 'nother': str(len(ALL) - 1),
     'ni': num(SUM[(1,)]), 'nhn': num(SUM[(1, 2, 1)]), 'nn': str(len(ALL[(1, 1)])),
     'c50': i4(C50), 'dig': str(len(str(C1500))), 'cells': i4(241*1500), 'ops': i4(241*1500*3),
     'f2sum': num(sum(p for _, p in f2)), 'f2list': ' + '.join(num(p) for _, p in f2), 'l0': f'{L0:.5f}', 'l1': f'{L1:.5f}', 'dl': f'{L0-L1:.5f}', 'after': f'{AFTER:.3f}',
     'np': i4(SN['NP']), 'ok0': str(snap[0]['ok']), 'ok20': str(snap[20]['ok']), 'ok100': str(snap[100]['ok']), 'ok400': str(snap[400]['ok']), 'nex': str(snap[400]['n'])}
for t in range(4):
    for c in range(3): n[f'g{t+1}{c}'] = f'{SHARE[t][c]:.3f}'; n[f'd{t+1}{c}'] = f'{P[t][c]-SHARE[t][c]:.3f}'
for s in range(5):
    for t in range(4): n[f'a{s+1}{t+1}'] = num(A[s][t])
for i in range(4): n[f'x{i+1}'] = f'{XA2[1][i]:.3f}'; n[f'e{i+1}'] = f'{XA2[2][i]:.3f}'; n[f'w{i+1}'] = pct(XA2[4][i]); n[f's{i+1}'] = num(XA2[0][i], 1)
n['es'] = f'{XA2[3]:.3f}'; n['u1'] = pct(XA1[4][0])
for c in range(3): n[f'q2{c}'] = f'{QAFTER[1][c]:.3f}'
n['even'] = f"{SN['flat']['even']:.1f}"; n['flat'] = f"{SN['flat']['best'][0]:.1f}"; n['flatb'] = f"{SN['flat']['best'][1]:.2f}"
gr = snap[400]['greedy']['path']; n['spk'] = '、'.join(str(len(list(g))) for c, g in itertools.groupby(gr) if c); n['dur'] = '、'.join(str(z - a) for a, z in SN['spans'])
assert [SN['spans'][k][0] - s for k, s in enumerate(i for i in range(len(gr)) if gr[i] and (i == 0 or gr[i-1] != gr[i]))] == [-2, 1, 0]   # 正文：第二个音的尖峰早了 1 帧
n['out100'] = ''.join(CH[c] for c in snap[100]['greedy']['out']) or '（什么都没有）'

toy = {'P': P, 'sum': TOT, 'ways': [[''.join(SYM[c] for c in w), round(p, 6)] for p, w in WAYS], 'ref': REF, 'hyp': HYP}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False) + '\n', encoding='utf-8')
lab = ROOT / 'public/labs/speech-recognition/index.html'
if lab.exists():
    h = lab.read_text(encoding='utf-8'); core = (HERE / 'core.js').read_text(encoding='utf-8').strip()
    h = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', h, flags=re.S)
    h = re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda m: '/*CORE*/\n' + core + '\n/*ENDCORE*/', h, flags=re.S); lab.write_text(h, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{fig(\d+)\}\}', src)); assert used == {str(k) for k in F}, used ^ {str(k) for k in F}
src = re.sub(r'\{\{fig(\d+)\}\}', lambda m: F[int(m[1])], src); src = re.sub(r'\{\{n:(\w+)\}\}', lambda m: n[m[1]], src)
assert '{{' not in src, re.findall(r'\{\{.*?\}\}', src)
(ROOT / 'src/content/blog/speech-recognition.md').write_text(src, encoding='utf-8')
print('ok', len(F), '图', {k: n[k] for k in ('tot', 'loss', 'topshare', 'c50', 'dig', 'cells', 'ops', 'after', 'ok0', 'ok20', 'ok100', 'ok400', 'nex', 'spk', 'dur', 'out100', 'even', 'flat', 'flatb')})
