"""实时语音对话一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/realtime-voice/toy.py（只用标准库；需要 node 跑 core.js 和分词器）
  → 生成 src/content/blog/realtime-voice.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/realtime-voice/toy.json，并把它和 core.js 填进实验页 /*TOY*/…/*END*/ 与 /*CORE*/…/*ENDCORE*/ 之间
句子、停顿、链路里的几个耗时都是示意数。能算的地方 Python 和 core.js 各算一遍，对不上就报错。
"""
import json, math, pathlib, random, re, subprocess
from sentences import TRAIN, TEST
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLUG = 'realtime-voice'

# ———— 第一部分：那句话 ————
PARTS = ['我想订', '一张去', '上海的票']; SPEAK = [600, 500, 700]; GAPS = [180, 420]      # ms
AMP = [.25, .28, .24, .27, .24, .22, .27, .24, .17, .12]                                   # 每个字多响，越说越轻
T_ON = [0, SPEAK[0] + GAPS[0], SPEAK[0] + GAPS[0] + SPEAK[1] + GAPS[1]]; T_OFF = [a + d for a, d in zip(T_ON, SPEAK)]
DONE = T_OFF[-1]; assert DONE == 2400
SYL = []; k = 0
for part, a, d in zip(PARTS, T_ON, SPEAK):
    for i in range(len(part)):
        t0 = a + d * i // len(part); SYL.append({'t': t0, 'd': a + d * (i + 1) // len(part) - t0, 'a': AMP[k]}); k += 1
SR = 16000; FRAME = 20; NF = SR * FRAME // 1000; assert NF == 320
THR = .05; NEED = 3; HANGS = [100, 300, 500]
rms = lambda xs: math.sqrt(sum(x * x for x in xs) / len(xs))
MINI = [('没人说话', [.01, -.02, .01, 0]), ('在说话', [.3, -.5, .4, -.2]), ('敲键盘', [0, .6, -.3, .1])]
cuts = lambda gaps, w: sum(g >= w for g in gaps)
assert [cuts(GAPS, w) for w in HANGS] == [2, 1, 0]

# ———— 第二部分：说完了没有，五个特征的小分类器（先学权重，再舍到一位小数，全讲都用舍过的） ————
TONE = '吗吧呢啊呀啦了'; OPEN1 = '的去把给在和到想要从跟让对比是有找写个张一两首家条件双本位些再第封段辆班'
OPEN2 = ['如果', '因为', '所以', '然后', '但是', '今天', '明天', '昨天', '后天', '下午', '上午', '早上', '晚上', '一下', '告诉', '提醒', '会不会', '能不能', '有没有', '可不可以', '为什么', '怎么', '突然', '帮我']
ASK = ['几', '多少', '什么', '怎么', '哪', '多久', '多长', '多远', '会不会', '能不能', '有没有', '吗']
def feats(s):
    tone = s[-1] in TONE; op = not tone and (s[-1] in OPEN1 or any(s.endswith(w) for w in OPEN2)); ask = not op and any(w in s for w in ASK)
    return [int(v) for v in (tone, op, ask, len(s) <= 4, len(s) >= 8)]
def examples(lines):
    for l in lines:
        p = l.split('|')
        for i in range(1, len(p) + 1): yield ''.join(p[:i]), int(i == len(p))
assert not set(TRAIN) & set(TEST)
sig = lambda z: 1 / (1 + math.exp(-z))
def learn():
    XY = [(feats(s), y) for s, y in examples(TRAIN)]; w = [0.0] * 5; b0 = 0.0
    for _ in range(3000):
        g = [0.0] * 5; gb = 0.0
        for f, y in XY:
            e = sig(b0 + sum(a * c for a, c in zip(w, f))) - y; gb += e / len(XY)
            for i in range(5): g[i] += e * f[i] / len(XY)
        b0 -= gb; w = [a - (c + .003 * a) for a, c in zip(w, g)]
    return {'w': [round(a, 1) for a in w], 'b': round(b0, 1)}
M = learn()
prob = lambda s: sig(M['b'] + sum(a * c for a, c in zip(M['w'], feats(s))))
LO, HI = 100, 1000
wait = lambda p: round((LO + (HI - LO) * (1 - p)) / 20) * 20
PRE = [''.join(PARTS[:i + 1]) for i in range(3)]; TICKET = '我想订一张票'
PP = [prob(s) for s in PRE]; WW = [wait(p) for p in PP]; assert GAPS[0] < WW[0] and GAPS[1] < WW[1]
acc = lambda lines: [sum(1 for s, y in examples(lines) if y == t and (prob(s) >= .5) == bool(t)) for t in (1, 0)]
cnt = lambda lines: [sum(1 for s, y in examples(lines) if y == t) for t in (1, 0)]
assert sorted(feats(PRE[0])) == [0, 0, 0, 0, 1]

# ———— 第三部分：40 句没学过的话，停顿随机生成（示意） ————
MED, SIG = 300, .7
def gaps_for(r): return [[max(60, round(MED * math.exp(SIG * r.gauss(0, 1)) / 20) * 20) for _ in l.split('|')[1:]] for l in TEST]
B = gaps_for(random.Random(4)); B[0] = GAPS[:]
SENTS = [{'p': l.split('|'), 'gaps': g} for l, g in zip(TEST, B)]
NS, NP = len(SENTS), sum(len(s['gaps']) for s in SENTS)
def hit_fixed(S, t): return sum(any(g >= t for g in s) for s in S)
PREP = [[prob(''.join(l.split('|')[:i + 1])) for i in range(len(l.split('|')))] for l in TEST]
def hit_content(S): return sum(any(g >= wait(p) for g, p in zip(s, ps)) for s, ps in zip(S, PREP))
C_WAIT = sum(wait(ps[-1]) for ps in PREP) / NS; C_HIT = hit_content(B)
THS = list(range(100, 1220, 20)); CURVE = [(t, hit_fixed(B, t)) for t in THS]
EQ = next(t for t, h in CURVE if h <= C_HIT)
R1000 = random.Random(2026); many = [gaps_for(R1000) for _ in range(1000)]
AVG_C = sum(map(hit_content, many)) / 1000; avgf = lambda t: sum(hit_fixed(S, t) for S in many) / 1000
AVG500 = avgf(500); EQ1000 = next(t for t in THS if avgf(t) <= AVG_C)

# 词表是人列的：把 TRAIN 里从没在停顿处出现过的词删掉，分数重新学，再考一遍同样的 40 句
_ends = [s for s, y in examples(TRAIN) if not y]; _all = (OPEN1, OPEN2, M)
OPEN1 = ''.join(c for c in OPEN1 if any(s[-1] == c for s in _ends)); OPEN2 = [c for c in OPEN2 if any(s.endswith(c) for s in _ends)]; M = learn()
P2 = [[prob(''.join(l.split('|')[:i + 1])) for i in range(len(l.split('|')))] for l in TEST]
C2_HIT = sum(any(g >= wait(p) for g, p in zip(s, ps)) for s, ps in zip(B, P2)); C2_WAIT = sum(wait(ps[-1]) for ps in P2) / NS; EQ2 = next(t for t, h in CURVE if h <= C2_HIT)
OPEN1, OPEN2, M = _all

# ———— 第四部分：链路（示意） ————
WAIT, NET, ASR, LLM, TTS, TPOT = 500, 80, 150, 350, 120, 50
REPLY = '好的，去上海的票还有三班：上午九点、中午十二点、下午三点，您要哪一班？'; PER = 200     # 每个字（连标点）放 200 ms
STOP0 = 3500; DET = NEED * FRAME; STOP = STOP0 + DET

# ———— 第五部分：回声 ————
X = [1, 0, -1, 0, 1, 1]; H = [.5, .25]; ETA = .25
prev = lambda xs, i, before=0: xs[i - 1] if i else before
Y = [H[0] * x + H[1] * prev(X, i) for i, x in enumerate(X)]; assert Y == [.5, .25, -.5, -.25, .5, .75]
h = [0.0, 0.0]; LMS = []
for i, x in enumerate(X):
    x1 = prev(X, i); p = h[0] * x + h[1] * x1; r = Y[i] - p; h = [h[0] + 2 * ETA * r * x, h[1] + 2 * ETA * r * x1]; LMS.append({'x': x, 'x1': x1, 'y': Y[i], 'p': p, 'r': r, 'h': h[:]})
assert LMS[-1]['h'] == H
X2 = [1, 1, 0, -1, -1, 0]; V = [0, 0, .3, -.2, .3, -.1]
E2 = [H[0] * x + H[1] * prev(X2, i, X[-1]) for i, x in enumerate(X2)]; MIC2 = [a + v for a, v in zip(E2, V)]

# ———— 用 core.js 再算一遍，核对 ————
CH = [dict(wait=WAIT, net=NET, asr=ASR, llm=LLM, tts=TTS, tpot=TPOT, asrLive=a, speakEarly=s, guess=g, guessAt=200) for s, a, g in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1))]
def node(): return json.loads(subprocess.run(['node', str(HERE / 'run.mjs')], input=json.dumps(dict(
    reply=REPLY, syl=SYL, total=DONE + 1000, hangs=HANGS, thr=THR, need=NEED, clicks=[2600, 2820, 3100], texts=PRE + [TICKET], M=M, ths=THS, sents=SENTS,
    chains=[{**c, 'n': NT[0]} for c in CH], stopAt=STOP, R=dict(tts=TTS, tpot=TPOT, perChar=PER), X=X, Y=Y, eta=ETA)), capture_output=True, text=True, check=True).stdout)
NT = [1]; NT[0] = len(node()['pieces']); O = node(); PIECES = O['pieces']; NTOK = NT[0]
assert ''.join(PIECES) == REPLY and '\ufffd' not in ''.join(PIECES)
assert [len(s) for s in O['seg']] == [3, 2, 1] and [s['cut'] for s in O['seg'][1]] == [T_OFF[1] // 20 + 14, DONE // 20 + 14]
assert all(abs(a - prob(s)) < 1e-9 for a, s in zip(O['p'], PRE + [TICKET]))
assert [[t, h_] for t, h_ in CURVE] == [r[:2] for r in O['batch']] and O['content'][0] == C_HIT and abs(O['content'][2] - C_WAIT) < 1e-9
assert [l['h'] for l in O['lms']] == [l['h'] for l in LMS]
TAIL = (NTOK - 1) * TPOT; BASE = WAIT + NET + ASR + LLM + TTS; WHOLE = BASE + TAIL; LIVE = BASE - ASR; GUESS = 200 + NET + LLM + TTS
assert O['chain'] == [WHOLE, BASE, LIVE, GUESS] and BASE == 1200
HEARD = REPLY[:STOP // PER]; UNHEARD = REPLY[len(HEARD):]; assert O['barge']['heard'] == HEARD and HEARD.endswith('上午九点') and O['barge']['wrote'] == REPLY
WROTE_AT = TAIL - TTS                                                                       # 整段写完的时刻，从开始放音算起

# ———— 文中用到的数字 ————
c_ = lambda v: f'{v:,}'.replace(',', '{,}')
f2 = lambda v: f'{v:.2f}'
def sg(v): return ('+' if v >= 0 else '-') + f'{abs(v):g}'
N = {
    'nf': NF, 'bytes': NF * 2, 'thr': THR, 'wmin': GAPS[1] + 20, 'cut3': c_(T_OFF[1] + 300), 'resume3': c_(T_ON[2]), 'snd3': c_(T_OFF[1] + 300 + BASE - WAIT),
    'b': f'{M["b"]:g}', 'w_tone': sg(M['w'][0]), 'w_open': sg(M['w'][1]), 'w_ask': sg(M['w'][2]), 'w_short': sg(M['w'][3]), 'w_long': sg(M['w'][4]),
    'ntrain': len(TRAIN), 'ntest': NS, 'npause': NP,
    'acc1': acc(TEST)[0], 'acc0': acc(TEST)[1], 'cnt1': cnt(TEST)[0], 'cnt0': cnt(TEST)[1],
    'h100': hit_fixed(B, 100), 'h300': hit_fixed(B, 300), 'h500': hit_fixed(B, 500), 'h800': hit_fixed(B, 800), 'h1000': hit_fixed(B, 1000), 'h760': hit_fixed(B, 760),
    'starts': NS + cuts([g for s in B for g in s], 200), 'over500': cuts([g for s in B for g in s], 500), 'g200': cuts([g for s in B for g in s], 200),
    'c_hit': C_HIT, 'c_wait': round(C_WAIT), 'eq': EQ, 'c2_hit': C2_HIT, 'c2_wait': round(C2_WAIT), 'eq2': EQ2, 'avg_c': f'{AVG_C:.1f}', 'avg500': f'{AVG500:.1f}', 'eq1000': EQ1000,
    'ntok': NTOK, 'tail': c_(TAIL), 'whole': c_(WHOLE), 'base': c_(BASE), 'live': c_(LIVE), 'guess': GUESS, 'fix_part': GUESS - 200, 'reply': REPLY, 'heard': HEARD, 'unheard': UNHEARD, 'nheard': len(HEARD), 'nreply': len(REPLY),
    'dur': c_(len(REPLY) * PER), 'wrote_at': c_(WROTE_AT), 'stop': c_(STOP), 'stop_raw': STOP, 'stop0': c_(STOP0), 'det': DET,
    'erms': f2(rms(Y)), 'cells': DONE // 80, 'cjk': len([1 for c in REPLY]),
}
N['wt_fixed'] = WAIT; N['ntok1'] = NTOK - 1; N['left24'] = NTOK - 24; assert (1000 + DET + TTS) // TPOT + 1 == 24 and (1000 + DET) // PER == 5
N['lms_rows'] = '\n'.join('| ' + ' | '.join(f'{v:g}'.replace('-', '−') for v in (l['x'], l['x1'], l['y'], l['p'], l['r'], l['h'][0], l['h'][1])) + ' |' for l in LMS)
for i, (nm, xs) in enumerate(MINI): N[f'm{i}'] = f'{rms(xs):.3f}'
for i in range(3): N[f'p{i}'] = f2(PP[i]); N[f'z{i}'] = f'{math.log(PP[i] / (1 - PP[i])):.1f}'; N[f'wt{i}'] = WW[i]
PT = prob(TICKET); N['pt'] = f2(PT); N['wt'] = wait(PT); N['ez0'] = f'{math.exp(-float(N["z0"])):.2f}'; N['ez1'] = f'{math.exp(-float(N["z1"])):.2f}'; N['ez2'] = f'{math.exp(-float(N["z2"])):.2f}'
for i in range(3): assert wait(float(N[f'p{i}'])) == WW[i]
assert wait(float(N['pt'])) == wait(PT)

for k_ in [k_ for k_, v in N.items() if '{,}' in str(v)]: N[k_ + '_t'] = N[k_].replace('{,}', ',')                        # 公式外面用的写法

# ———— SVG 小工具：颜色只用 CSS 变量。蓝 = 你的声音，绿 = 助手，橙 = 出错，灰 = 静音和等待 ————
def C(v): return f'fill:var(--{v})'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None, raw=False):
    wt = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{wt} style="{C(col)}">{s if raw else esc(s)}</text>'
def span(s, col=None, it=False, sub=False):
    a = f' style="{C(col)}"' if col else ''
    return f'<tspan{a}{" font-style=" + chr(34) + "italic" + chr(34) if it else ""}{" font-size=" + chr(34) + ".72em" + chr(34) + " dy=" + chr(34) + "4" + chr(34) if sub else ""}>{esc(s)}</tspan>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None):
    d = f';stroke-dasharray:{dash}' if dash else ''
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" style="stroke:var(--{col});stroke-width:{w}{d}"/>'
def rect(x, y, w, h, col, rx=2, op=None):
    o = f';fill-opacity:{op}' if op else ''
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" rx="{rx}" style="{C(col)}{o}"/>'
def box(x, y, w, h, col='line', sw=1.6, rx=5, dash=None):
    d = f';stroke-dasharray:{dash}' if dash else ''
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{d}"/>'
def dot(x, y, col, r=5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="{C(col)}"/>'
def poly(pts, col, w=2.4): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" style="fill:none;stroke:var(--{col});stroke-width:{w};stroke-linejoin:round"/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = .42; bx, by = x2 - L * math.cos(ang) * .8, y2 - L * math.sin(ang) * .8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" style="{C(col)}"/>'
def fig(w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
num = lambda v: f'{v:g}'.replace('-', '−')
figs = {}
XT = lambda t: 14 + t * 452 / 2940                                                         # 图 1、3、4 共用的时间轴

# 图 1：那句话，每条竖线是一格 20 ms 的响度
b = ''; mid = 74; sc = 170
for i, e in enumerate(O['rms'][:145]): b += line(XT(i * 20 + 10), mid - e * sc, XT(i * 20 + 10), mid + e * sc, 'accent' if e >= THR else 'muted', 2.3)
for p, a, d in zip(PARTS, T_ON, SPEAK): b += text(XT(a + d / 2), 20, p, 'accent', 16, 'middle', 600) + text(XT(a + d / 2), 142, f'说 {d}', 'accent', 14, 'middle')
for a, g in zip(T_OFF, GAPS): b += text(XT(a + g / 2), 142, f'停 {g}', 'muted', 14, 'middle')
b += line(XT(DONE), 30, XT(DONE), 122, 'fg', 1.6, '4 3') + text(XT(DONE) + 6, 40, '说完了', 'fg', 14)
figs['fig1'] = fig(480, 152, '一句带两次停顿的话，每 20 ms 的响度', b, f'图 1　贯穿整讲的一句话，时间单位是 ms。每条竖线是一格（20 ms），越长越响。中间停了两次，说完是在 {DONE:,} ms。')

# 图 2：三格声音的响度
b = ''
for i, (nm, xs) in enumerate(MINI):
    x0 = 14 + i * 156; col = ('muted', 'accent', 'warn')[i]; base = 82
    b += text(x0 + 66, 18, nm, col, 15, 'middle', 600) + line(x0, base, x0 + 132, base, 'line')
    for j, v in enumerate(xs):
        x = x0 + 18 + j * 32; b += line(x, base, x, base - v * 56, col, 5) + dot(x, base - v * 56, col, 3.5)
        b += text(x, (base - v * 56 - 9) if v > 0 else (base - v * 56 + 18), num(v), 'muted', 13, 'middle')
    r = rms(xs); y0 = 244; b += line(x0, y0, x0 + 132, y0, 'line') + rect(x0 + 46, y0 - r * 200, 40, r * 200, col) + text(x0 + 66, y0 - max(r, THR) * 200 - 8, f'{r:.3f}', col, 15, 'middle', 600)
b += line(8, 244 - THR * 200, 470, 244 - THR * 200, 'fg', 1.5, '5 4') + text(472, 264, f'虚线：门槛 {THR}', 'fg', 14, 'end')
figs['fig2'] = fig(480, 272, '三格声音各取四个数，算出的响度和门槛比较', b, '图 2　上排是一格里的数（只画 4 个），下排是算出来的响度。中间和右边都过了门槛：光看响度，分不出人声和键盘声。')

# 图 3：静音计数
b = ''; Y0 = 206; SY = .29; Yc = lambda v: Y0 - v * SY
for p, a, d in zip(PARTS, T_ON, SPEAK): b += rect(XT(a), 8, XT(a + d) - XT(a), 24, 'accent', 3, .2) + text(XT(a + d / 2), 25, p, 'accent', 14, 'middle')
b += line(XT(0), Y0, 468, Y0)
for hgt in HANGS: b += line(XT(0), Yc(hgt), 468, Yc(hgt), 'muted', 1.3, '5 4') + text(XT(0) + 2, Yc(hgt) - 5, f'{hgt} ms', 'muted', 14)
pts = [(XT(0), Y0)]
for i, v in enumerate(O['cnt']):
    if v is not None: pts.append((XT(i * 20 + 20), Yc(v)))
b += poly(pts, 'fg', 2.4)
for hgt in HANGS:
    for a, g in zip(T_OFF, GAPS + [9999]):
        if g >= hgt: b += dot(XT(a + hgt), Yc(hgt), 'ok' if g == 9999 else 'warn')
figs['fig3'] = fig(480, 222, '静音计数随时间的变化，和三条门槛的交点', b, '图 3　粗线是「已经静了多久」：你一出声就归零，一停就往上爬。橙点是话没说完就撞上门槛的地方，绿点是真的说完之后。')

# 图 4：三个门槛的结果
b = ''
for r, hgt in enumerate(HANGS):
    y = 8 + r * 78; n = cuts(GAPS, hgt); b += text(XT(0), y + 14, f'等 {hgt} ms：', 'fg', 15, weight=600) + text(XT(0) + 92, y + 14, f'切成 {n + 1} 段，误切 {n} 次' if n else '一次也没误切', 'warn' if n else 'ok', 15)
    for p, a, d in zip(PARTS, T_ON, SPEAK): b += rect(XT(a), y + 26, XT(a + d) - XT(a), 28, 'accent', 3, .2) + text(XT(a + d / 2), y + 46, p, 'accent', 15, 'middle')
    for a, g in zip(T_OFF, GAPS + [9999]):
        if g >= hgt: b += line(XT(a + hgt), y + 20, XT(a + hgt), y + 60, 'ok' if g == 9999 else 'warn', 3)
    b += rect(XT(DONE), y + 38, XT(DONE + hgt) - XT(DONE), 4, 'muted', 2)
figs['fig4'] = fig(480, 8 + 3 * 78 - 10, '三个门槛各把那句话切在哪里', b, '图 4　竖线是程序认定「说完了」的时刻，橙色是切早了，绿色是切对了。右边的灰条是真说完之后还要白等的时间。')

# 图 5、图 7：两难曲线；图 7 多一个点
def axes():
    X = lambda t: 46 + (t - 100) * 412 / 1100; Yh = lambda v: 226 - v * 4.9
    b = line(46, 226, 466, 226) + line(46, 226, 46, 24)
    for t in (100, 300, 500, 700, 900, 1100): b += line(X(t), 226, X(t), 231, 'muted') + text(X(t), 247, f'{t:,}', 'muted', 14, 'middle')
    for v in (0, 10, 20, 30, 40): b += text(38, Yh(v) + 5, str(v), 'muted', 14, 'end') + (line(46, Yh(v), 466, Yh(v), 'line', .8) if v else '')
    b += text(466, 268, '静多久算说完（ms），也是每次白等的时间', 'muted', 14, 'end') + text(54, 18, f'{NS} 句里有几句被抢话', 'muted', 14)
    return X, Yh, b
for name in ('fig5', 'fig7'):
    X, Yh, b = axes(); b += poly([(X(t), Yh(v)) for t, v in CURVE], 'fg' if name == 'fig5' else 'muted', 2.4)
    if name == 'fig5':
        for t, dx, dy in ((100, 52, 20), (300, 12, -6), (500, 10, -8), (1000, 0, -12)):
            v = hit_fixed(B, t); b += dot(X(t), Yh(v), 'warn') + text(X(t) + dx, Yh(v) + dy, f'{t:,} ms：{v} 句', 'warn', 15, 'start' if dx else 'middle')
        figs[name] = fig(480, 276, '等待门槛和被抢话的句子数的关系', b, f'图 5　{NS} 句带停顿的话，每个门槛都真的切一遍。越往右抢话越少，等得越久。停顿的长短是随机生成的示意。')
    else:
        v = hit_fixed(B, 500); b += dot(X(500), Yh(v), 'warn') + text(X(500) + 10, Yh(v) - 8, f'只看静音，500 ms：{v} 句', 'warn', 15)
        b += line(X(C_WAIT) + 8, Yh(C_HIT), X(EQ) - 7, Yh(C_HIT), 'muted', 1.4, '4 4') + dot(X(EQ), Yh(C_HIT), 'warn') + text(X(EQ) + 8, Yh(C_HIT) - 7, f'{EQ} ms 才做得到', 'warn', 15)
        b += dot(X(C_WAIT), Yh(C_HIT), 'ok', 7) + text(X(C_WAIT) - 12, Yh(C_HIT) + 6, '看内容', 'ok', 15, 'end', 600)
        figs[name] = fig(480, 276, '看内容的做法在同一张图上的位置', b, f'图 7　绿点是看内容的做法：平均只等 {round(C_WAIT)} ms，{NS} 句里 {C_HIT} 句被抢话。灰线还是图 5 那条曲线。')

# 图 6：三个停顿处的概率和等待
b = text(10, 18, '说到这里', 'muted', 14) + text(186, 18, '像说完了吗', 'muted', 14) + text(300, 18, '等多久 / 真的停了多久', 'muted', 14)
for i, s in enumerate(PRE):
    y = 32 + i * 58; ok = i == 2; sx = .158
    b += text(10, y + 21, s, 'accent', 15) + box(186, y + 6, 96, 20, 'line', 1.4, 3) + rect(186, y + 6, 96 * PP[i], 20, 'ok' if ok else 'muted', 3) + text(234, y + 45, f'{PP[i]:.2f}', 'ok' if ok else 'muted', 15, 'middle', 600)
    g = GAPS[i] if i < 2 else WW[i]
    b += rect(300, y + 6, g * sx, 20, 'muted', 2) + line(300 + WW[i] * sx, y, 300 + WW[i] * sx, y + 32, 'ok' if ok else 'fg', 3)
    b += text(300 + WW[i] * sx, y + 47, f'等 {WW[i]}', 'ok' if ok else 'fg', 14, 'middle') + text(300 + g * sx + (6 if i < 2 else 12), y + 21, f'停 {g}' if i < 2 else '等满，判定说完', 'muted' if i < 2 else 'ok', 14)
figs['fig6'] = fig(480, 206, '三个停顿处，说完的概率和据此决定的等待时间', b, '图 6　每停一次，就问一遍「说到这里，像说完了吗」。竖线是据此决定的等待时间，灰条是真的停了多久（ms）。前两次灰条没碰到竖线，就不会切。')

# 图 8：1,200 ms
STG = [('等静音', WAIT, 'muted', .45), ('网络', NET, 'fg', .55), ('识别', ASR, 'accent', None), ('模型第一个 token', LLM, 'ok', None), ('合成', TTS, 'ok', .5)]
X = lambda t: 14 + t * 452 / 1260; b = ''; t = 0
for i, (nm, d, col, op) in enumerate(STG):
    b += rect(X(t), 58, X(t + d) - X(t) - 1.5, 34, col, 2, op); cx = (X(t) + X(t + d)) / 2
    up = i in (1,); b += text(cx, 24 if up else 48, nm, 'fg', 15, 'middle') + (line(cx, 30, cx, 56, 'line', 1.2) if up else '') + text(cx, 112, str(d), 'muted', 15, 'middle'); t += d
b += line(X(200), 52, X(200), 134, 'fg', 2, '5 3') + text(X(200), 150, '人与人对话：约 200 ms', 'fg', 15, 'middle')
b += line(X(1200), 52, X(1200), 134, 'ok', 2.4) + text(X(1200) + 6, 150, f'{BASE:,} ms，出第一个声音', 'ok', 15, 'end')
figs['fig8'] = fig(480, 160, '从说完到出声的五段等待', b, '图 8　从你说完那一刻算起。五段接在一起（示意数，单位 ms），最长的一段是在等静音。')

# 图 9：叠起来
X = lambda t: 10 + t * 460 / 2640; b = ''
rows = [('整段写完再念', CH[0], WHOLE), ('写出几个字就念', CH[1], BASE), ('再加上：边听边认', CH[2], LIVE), ('再加上：静了 200 ms 就先猜着写', CH[3], GUESS)]
for r, (nm, c, tot) in enumerate(rows):
    y = 6 + r * 62; b += text(10, y + 15, nm, 'fg', 15); t = 0; st = 200 if c['guess'] else WAIT
    seq = [(st, 'muted', .45), (NET, 'fg', .55)] + ([] if c['asrLive'] else [(ASR, 'accent', None)]) + [(LLM, 'ok', None)] + ([] if c['speakEarly'] else [(TAIL, 'ok', .75)]) + [(TTS, 'ok', .5)]
    for d, col, op in seq: b += rect(X(t), y + 23, X(t + d) - X(t) - 1.2, 24, col, 2, op); t += d
    assert t == tot; b += (text(X(t) + 8, y + 41, f'{tot:,} ms', 'ok', 15, weight=600) if r else text(X(t), y + 15, f'{tot:,} ms', 'ok', 15, 'end', 600))
figs['fig9'] = fig(480, 4 * 62 + 2, '四种做法各在什么时候出第一个声音', b, '图 9　颜色和图 8 一样。每一行比上一行多用一个办法。')

# 图 10：插话
cw = 26; b = text(8, 18, '每格一个字，放 200 ms', 'muted', 14)
for i, ch in enumerate(REPLY):
    r, c = divmod(i, 18); x, y = 6 + c * cw, 28 + r * 40; hd = i < len(HEARD)
    b += (rect(x, y, cw - 3, 32, 'ok', 3, .22) if hd else box(x, y, cw - 3, 32, 'line', 1.3, 3, '3 3')) + text(x + (cw - 3) / 2, y + 22, ch, 'ok' if hd else 'muted', 16, 'middle')
xs = 6 + STOP / PER * cw; b += line(xs, 22, xs, 66, 'accent', 3)
b += text(xs, 16, '你插话，它停下', 'accent', 15, 'end')
y = 122; b += text(8, y + 14, '历史里留整段', 'warn', 15, weight=600) + text(116, y + 14, '最后提到的是「下午三点」', 'fg', 15) + text(8, y + 40, '历史里留到这里', 'ok', 15, weight=600) + text(124, y + 40, '最后提到的是「上午九点」', 'fg', 15)
figs['fig10'] = fig(480, 172, '助手的回答，你听到了哪些字，哪些没放出来', b, f'图 10　绿格是你听到的 {len(HEARD)} 个字，虚线格早就写好了，但还没放出来。你说「这班多少钱？」，指的是绿格里最后那一班。')

# 图 11：回声
S = 34; YA, YB = 62, 190; XS = [118 + i * 60 for i in range(6)]
b = text(8, YA + 5, '喇叭放的', 'ok', 15, weight=600) + line(94, YA, 442, YA) + text(8, YB + 5, '麦克风收到', 'fg', 15, weight=600) + line(94, YB, 442, YB)
for i, l in enumerate(LMS):
    x = XS[i]; b += (line(x, YA, x, YA - l['x'] * S, 'ok', 14) if l['x'] else dot(x, YA, 'ok', 3)) + text(x, YA - l['x'] * S - 8 if l['x'] >= 0 else YA - l['x'] * S + 18, num(l['x']), 'ok', 15, 'middle')
    a1, b1 = H[0] * l['x'] * 60, H[1] * l['x1'] * 60; b += line(x, YB, x, YB - a1, 'ok', 14) if a1 else ''
    if b1: b += f'<rect x="{x - 7:.1f}" y="{min(YB - a1, YB - a1 - b1):.1f}" width="14" height="{abs(b1):.1f}" style="{C("ok")};fill-opacity:.4"/>'
    top = YB - (a1 + b1); b += text(x + (8 if i == 5 else 0), top - 8 if l['y'] > 0 else top + 18, num(l['y']), 'fg', 15, 'middle')     # 最后一个让开斜箭头
    if i < 5 and l['x']: b += arrow(x + 14, YA + 8 if l['x'] > 0 else YA + 40, XS[i + 1] - 10, YB - 42 if l['x'] > 0 else YB - 8, 'muted', 1.2)
b += text(8, 264, '实心：当前这个数的一半　半透明：上一个数的四分之一', 'muted', 14)
figs['fig11'] = fig(480, 274, '喇叭放出的六个数和麦克风收到的六个数', b, '图 11　麦克风收到的每个数，由两份拼成：喇叭当前这个数的一半，加上喇叭上一个数的四分之一（斜箭头：晚一步才到的那一份）。')

# 图 12：两个系数怎么学出来
X = lambda i: 50 + i * 66; Yh = lambda v: 200 - v * 320; b = line(50, 200, 456, 200)
for i in range(7): b += text(X(i), 220, str(i), 'muted', 14, 'middle')
b += text(456, 240, '听过几个数', 'muted', 14, 'end')
for v in H: b += line(50, Yh(v), 456, Yh(v), 'muted', 1.3, '5 4') + text(42, Yh(v) + 5, num(v), 'muted', 14, 'end')
for j in (0, 1):
    seq = [0.0] + [l['h'][j] for l in LMS]; b += poly([(X(i), Yh(v)) for i, v in enumerate(seq)], 'ok' if j == 0 else 'fg', 2.4)
    for i, v in enumerate(seq): b += dot(X(i), Yh(v), 'ok' if j == 0 else 'fg', 4)
b += text(X(2) + 4, Yh(.375) - 12, span('a', None, True) + span('（当前这个数）'), 'ok', 15, 'end', raw=True) + text(X(4) + 8, Yh(.1875) + 22, span('b', None, True) + span('（上一个数）'), 'fg', 15, raw=True)
figs['fig12'] = fig(480, 248, '两个系数从零开始，听过六个数之后各自到达真实值', b, '图 12　每听到一个数就调一次。虚线是这间屋子真正的系数，6 个数之后两条线都到了。')

# 图 13：减掉回声，剩下你
b = ''
for r, (nm, xs, col) in enumerate((('麦克风收到', MIC2, 'fg'), ('减去预测的回声', E2, 'ok'), ('剩下的', V, 'accent'))):
    y0 = 54 + r * 92; b += text(8, y0 + 5, nm, col, 15, weight=600) + line(126, y0, 470, y0)
    for i, v in enumerate(xs):
        x = 150 + i * 59; b += (line(x, y0, x, y0 - v * 40, col, 14) if v else dot(x, y0, col, 3)) + text(x, y0 - v * 40 - 7 if v >= 0 else y0 - v * 40 + 17, num(round(v, 3)), col, 14, 'middle')
figs['fig13'] = fig(480, 272, '麦克风信号减去预测的回声，剩下你的声音', b, '图 13　系数学好之后，助手一边放，你一边开口（后 4 个数）。上排减中排，剩下的正好是你的声音。')

# 图 14：双工，一格 80 ms
NC = 27; cw = 15.6; x0 = 48; b = text(8, 52, '你', 'accent', 15, weight=600) + text(8, 118, '它', 'ok', 15, weight=600)
you = set(range(0, 5)) | set(range(11, 14)) | set(range(18, 23)); it = set(range(7, 21))
for i in range(NC):
    x = x0 + i * cw
    for y, on, col in ((36, i in you, 'accent'), (102, i in it, 'ok')): b += (rect(x, y, cw - 2.4, 24, col, 2) if on else box(x + .6, y + .6, cw - 3.6, 22.8, 'line', 1.2, 2))
cx = lambda a, c: x0 + (a + c + 1) / 2 * cw - 1.2
b += text(cx(0, 4), 26, '…上海的票', 'accent', 14, 'middle') + text(cx(11, 13), 26, '嗯', 'accent', 14, 'middle') + text(cx(18, 22), 26, '等等，', 'accent', 14, 'middle') + text(cx(7, 20), 146, '好的，去上海的票……', 'ok', 14, 'middle')
b += line(x0 + 5 * cw - 1, 66, x0 + 5 * cw - 1, 96, 'muted', 1.2) + line(x0 + 7 * cw - 1, 66, x0 + 7 * cw - 1, 96, 'muted', 1.2) + text(x0 + 7 * cw + 6, 87, '两格 = 160 ms', 'muted', 14)
figs['fig14'] = fig(480, 156, '两条声音流按 80 ms 一格并排前进', b, '图 14　每格 80 ms，两条流从头到尾都在走。空格也是它写的：这一格不出声。「嗯」没有让它停，「等等」让它停了。')

# ———— 输出 ————
toy = {'parts': PARTS, 'speak': SPEAK, 'gaps': GAPS, 'syl': SYL, 'done': DONE, 'thr': THR, 'need': NEED, 'M': M, 'sents': SENTS, 'cHit': C_HIT,
       'chain': dict(wait=WAIT, net=NET, asr=ASR, llm=LLM, tts=TTS, tpot=TPOT, n=NTOK), 'reply': REPLY, 'pieces': PIECES, 'perChar': PER, 'stop0': STOP0, 'det': DET, 'X': [l['x'] for l in LMS], 'H': H, 'eta': ETA}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False) + '\n', encoding='utf-8')
LAB = ROOT / f'public/labs/{SLUG}/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab and '/*CORE*/' in lab
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    lab = re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda m: '/*CORE*/\n' + (HERE / 'core.js').read_text(encoding='utf-8') + '/*ENDCORE*/', lab, flags=re.S)
    LAB.write_text(lab, encoding='utf-8')
else: print('!! 还没有实验页')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', str(v))
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
assert '{,}' not in re.sub(r'\$\$.*?\$\$|\$[^$\n]*\$', '', src, flags=re.S), '公式外面有 {,}'
(ROOT / f'src/content/blog/{SLUG}.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False))
