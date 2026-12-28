"""程序与进程一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/program-process/toy.py
  → 生成 src/content/blog/program-process.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/program-process/toy.json，并把同一组数写进实验页的 /*TOY*/…/*END*/
真实运行的输出（两份进程同一个地址、端口被占用、子进程、没交给内核的内容）来自同目录的 real_demo.py。
进程编号每次运行都不同，文中统一换成了 4101 这样的小号码。
"""
import json, math, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 玩具 CPU：7 条指令，2 个寄存器（指针、比较结果），n 住在地址 7 ————
CODE = ['n = 0', 'while n < 3:', '    n = n + 1', 'print(n)']
FILE = '\n'.join(CODE) + '\n'
NAMES = ['赋值', '比较', '跳走', '加 1', '跳回', '打印', '停机']
N_ADDR = 7
def descs(N): return ['把 n 设成 0', f'比较 n 和 {N}', f'不小于 {N}，就跳到 5', 'n 加 1', '跳到 1', '打印 n', '停']

def fresh(): return {'ip': 0, 'less': None, 'n': None, 'done': False, 'out': None, 'count': 0}
def step(s, N):
    """做一条指令，返回 (做的是哪条, 新状态)。"""
    s = dict(s); i = s['ip']; s['ip'] = i + 1; s['count'] += 1
    if i == 0: s['n'] = 0
    elif i == 1: s['less'] = s['n'] < N
    elif i == 2:
        if not s['less']: s['ip'] = 5
    elif i == 3: s['n'] += 1
    elif i == 4: s['ip'] = 1
    elif i == 5: s['out'] = s['n']
    elif i == 6: s['done'] = True; s['ip'] = 6
    return i, s
def run(N):
    s = fresh(); tr = []
    while not s['done']:
        i, s = step(s, N); tr.append((i, s))
    return tr
TR = run(3); TOTAL = len(TR)
for N_ in range(0, 40): assert len(run(N_)) == 4 * N_ + 5
assert TOTAL == 17 and TR[-1][1]['out'] == 3

# ———— 两个进程轮流用一个核 ————
def sched(Ns, slice_, cost):
    """轮流：每次最多做 slice_ 条，两段之间花 cost 条的时间切换。返回 [(谁, 开始, 结束, 停下时的状态)] 与切换次数。"""
    st = [fresh() for _ in Ns]; t = 0; segs = []; q = list(range(len(Ns))); sw = 0
    while q:
        p = q.pop(0); t0 = t; k = 0
        while k < slice_ and not st[p]['done']:
            _, st[p] = step(st[p], Ns[p]); k += 1; t += 1
        segs.append((p, t0, t, st[p]))
        if not st[p]['done']: q.append(p)
        if q: sw += 1; t += cost
    return segs, sw, t
SLICE, COST = 4, 1
SEGS, NSW, TEND = sched([3, 3], SLICE, COST)
assert NSW == 9 and TEND == 43
DONE_A = max(e for p, s, e, _ in SEGS if p == 0)
SEGS17, NSW17, TEND17 = sched([3, 3], 17, COST)
SEGS1, NSW1, TEND1 = sched([3, 3], 1, COST)
CTX_US = 2.0                                              # 切换一次约 2 μs（公开实测 1.2–2.2 μs）
def waste(t_us): return CTX_US / (t_us + CTX_US)
NP = 10
SL = [(10, '10 μs'), (100, '100 μs'), (2800, '2.8 ms'), (20000, '20 ms'), (200000, '200 ms')]

# ———— 关掉再开 ————
STOP, K, GOAL = 13, 5, 20
def saved(n, k): return n - n % k
SAVED = saved(STOP, K); LOST = STOP - SAVED; WRITES = STOP // K

# ———— 两份内存 ————
A0, B0, SIZE = 100, 200, 8
PID_A, PID_B, PID_SH = 4101, 4102, 3900
PID_MAIN, PID_CHILD = 4200, 4201
PID_WEB, PID_WEB2 = 4300, 4301
SID = 1868                                                # 与 MCP 那一讲的会话编号相同

# ———— 两台机器，请求轮流分 ————
REQS = 6
def route(i, m=2): return i % m
HITS = [route(i) == route(0) for i in range(REQS)]

# ———— 实测（各跑两三次取中间，见 real_demo.py 与文中说明） ————
T_C, T_PY = 0.07, '4–5'                                   # 数到 1 亿的 CPU 时间，s（Python 在 4.2–5.3 之间）
T_WRITE_US, T_ADD_US = 116, 0.057

GHZ = 5.5                                                 # 电脑那一讲的 CPU
f1 = lambda v: f'{v:.1f}'
f2 = lambda v: f'{v:.2f}'
pc = lambda v, d=1: f'{v*100:.{d}f}%'
def tex(n): return f'{n:,}'.replace(',', '{,}')
BIG = 4 * 10**9 + 5
N = {
    'bytes': str(len(FILE.encode())), 'b1': str(len((CODE[0] + '\n').encode())), 'brest': str(len(FILE.encode()) - len(CODE[0]) - 1),
    'total': str(TOTAL), 'tot10': str(len(run(10))), 'tot100': str(4 * 100 + 5),
    'big': tex(BIG), 'bigs': f2(BIG / (GHZ * 1e9)),
    'addpc': pc(100 / 405).replace('%', '\\%'),
    'tpy': T_PY, 'tc': str(T_C),
    'nsw': str(NSW), 'tend': str(TEND), 'twork': str(2 * TOTAL), 'wastetoy': pc(NSW * COST / TEND), 'wastetoy_m': pc(NSW * COST / TEND).replace('%', '\\%'),
    'nsw17': str(NSW17), 'tend17': str(TEND17), 'waste17': pc(NSW17 / TEND17), 'nsw1': str(NSW1), 'tend1': str(TEND1), 'waste1': pc(NSW1 / TEND1),
    'donea': str(DONE_A),
    'w28': pc(waste(2800), 2), 'w28_m': pc(waste(2800), 2).replace('%', '\\%'), 'w10_m': pc(waste(10)).replace('%', '\\%'),
    'stop': str(STOP), 'k': str(K), 'saved': str(SAVED), 'lost': str(LOST), 'writes': str(WRITES), 'goal': str(GOAL),
    'writex': f'{round(T_WRITE_US / T_ADD_US, -3):,.0f}',
    'pa': str(A0 + N_ADDR), 'pb': str(B0 + N_ADDR),
    'hits': str(sum(HITS)), 'miss': str(REQS - sum(HITS)),
}
rows = []
for k, (i, s) in enumerate(TR[:6]):
    prev = TR[k - 1][1]['ip'] if k else 0
    note = {0: '把 0 写进 n', 1: f'{TR[k][1]["n"]} 小于 3，记下「小于」', 2: '结果是「小于」，不跳', 3: '把 n 加 1', 4: '指针直接改成 1'}[i]
    rows.append(f'| {k+1} | {prev} | {NAMES[i]}：{note} | {s["n"]} | {s["ip"]} |')
N['tracetable'] = '\n'.join(rows)
def ms(v): return f'{v:.2f} ms' if v < 1 else (f'{v:.0f} ms' if v < 1000 else f'{v/1000:.1f} s')
def wp(v): return pc(v, 1) if v > .01 else (pc(v, 2) if v > .00005 else pc(v, 3))
N['slicetable'] = '\n'.join(f'| {lab} | {wp(waste(t))} | {ms((NP - 1) * (t + CTX_US) / 1000)} |' for t, lab in SL)

# ———— SVG 小工具：颜色只用 CSS 变量。进程 A 蓝、进程 B 绿、丢失 / 报错 / 切换 橙 ————
def C(v, o=None): return f'style="fill:var(--{v})' + (f';fill-opacity:{o}' if o else '') + '"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, mono=False, italic=False):
    st = f'fill:var(--{col})' + (';font-family:var(--mono);white-space:pre' if mono else '')
    ex = (f' font-weight="{weight}"' if weight else '') + (' font-style="italic"' if italic else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{ex} style="{st}">{esc(s)}</text>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=4, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, o)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None, fill=None):
    f = f'fill:var(--{fill});fill-opacity:.14' if fill else 'fill:none'
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{f};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def dot(x, y, col, r=4): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def num(x, y, k, col='accent'): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" {C(col)}/>' + f'<text x="{x:.1f}" y="{y+5:.1f}" font-size="15" text-anchor="middle" style="fill:var(--bg)">{k}</text>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
F = {}

# 图 1：第一行代码的 6 个字节
chars = list(CODE[0]) + ['↵']; vals = list((CODE[0] + '\n').encode())
b = text(8, 47, '你看到的', 'muted', 15) + text(8, 107, '硬盘上的', 'muted', 15)
for i, (c, v) in enumerate(zip(chars, vals)):
    x = 82 + i * 66
    b += box(x, 22, 58, 38, 'line', 1.6) + text(x + 29, 48, '空格' if c == ' ' else c, 'muted' if c in ' ↵' else 'fg', 15 if c == ' ' else 20, 'middle', mono=c != ' ')
    b += line(x + 29, 63, x + 29, 78, 'line', 1.5)
    b += box(x, 81, 58, 38, 'accent', 1.6, fill='accent') + text(x + 29, 106, str(v), 'accent', 17, 'middle')
F['fig1'] = fig(480, 128, 'count.py 第一行的 6 个字符和对应的 6 个字节', b,
                f'图 1　<code>count.py</code> 第 1 行在硬盘上的样子：6 个字符，6 个数，每个数占 1 字节（↵ 是换行）。')

# 图 2：4 行代码 ↔ 7 条指令
R0, RH = 34, 37; b = text(12, 20, '你写的 4 行', 'muted', 15) + text(226, 20, 'CPU 要做的 7 条', 'muted', 15)
D = descs(3)
for i in range(7):
    y = R0 + i * RH
    b += box(226, y, 246, 30, 'accent', 1.6) + num(244, y + 15, i) + text(264, y + 21, NAMES[i], 'accent', 15, weight=600) + text(308, y + 21, D[i], 'fg', 15)
def src(y, s, col='fg', mono=True, span=1, dash=None):
    h = 30 + (span - 1) * RH
    return box(10, y, 178, h, 'line', 1.6, dash=dash) + text(20, y + h/2 + 5.5, s, col, 15 if mono else 15, mono=mono)
b += src(R0, CODE[0]) + src(R0 + RH, CODE[1], span=2) + src(R0 + 3*RH, CODE[2]) + src(R0 + 4*RH, '缩进结束，回到 while', 'muted', False, dash='4 4') + src(R0 + 5*RH, CODE[3]) + src(R0 + 6*RH, '没有下一行了', 'muted', False, dash='4 4')
for i in range(7): b += arrow(190, R0 + i*RH + 15, 223, R0 + i*RH + 15, 'muted', 1.6)
F['fig2'] = fig(480, R0 + 7*RH, '四行代码翻译成七条指令的对应关系', b, '图 2　左边是代码，右边是翻译出来的指令。虚线框是代码里没有写出来、但必须有人做的动作。')

# 图 3：提前翻 / 边跑边翻
def node(x, y, w, s, col='line', tcol='fg', fill=None, h=36): return box(x, y, w, h, col, 1.8, fill=fill) + text(x + w/2, y + h/2 + 5.5, s, tcol, 15, 'middle')
b = text(8, 20, '提前翻好', 'accent', 15, weight=600) + text(76, 20, '（C、Rust、Swift）', 'muted', 14)
b += node(8, 32, 88, '源代码') + arrow(98, 50, 126, 50, 'muted') + node(128, 32, 88, '编译器', 'accent', 'accent') + arrow(218, 50, 246, 50, 'muted') + node(248, 32, 104, '指令文件') + arrow(354, 50, 388, 50, 'accent') + node(390, 32, 80, 'CPU', 'fg')
b += text(172, 88, '翻一次', 'muted', 14, 'middle') + text(372, 88, '以后直接跑', 'muted', 14, 'middle')
b += text(8, 128, '边跑边翻', 'ok', 15, weight=600) + text(76, 128, '（Python）', 'muted', 14)
b += node(8, 140, 88, '源代码') + arrow(98, 158, 162, 158, 'muted') + node(164, 140, 154, 'python 这个程序', 'ok', 'ok') + arrow(320, 158, 388, 158, 'ok') + node(390, 140, 80, 'CPU', 'fg')
b += text(241, 196, '每次运行，都由它看一步、做一步', 'muted', 14, 'middle')
F['fig3'] = fig(480, 206, '两种翻译方式：提前翻好和边跑边翻', b, '图 3　上面：翻译在运行之前就做完了。下面：每次运行，都由 <code>python</code> 这个程序现场翻。')

# 图 4：内存里的 8 格 + CPU
def cells(x0, y, w, h, labels, col='line', hi=None, hicol='accent', addr0=0, size=15, addr=True):
    s = ''
    for i, t in enumerate(labels):
        on = i == hi
        s += box(x0 + i*w, y, w, h, hicol if on else col, 2.4 if on else 1.5, rx=0, fill=hicol if on else None)
        if t: s += text(x0 + i*w + w/2, y + h/2 + 5.5, t, hicol if on else 'fg', size, 'middle', weight=600 if on else None)
        if addr: s += text(x0 + i*w + w/2, y + h + 18, str(addr0 + i), 'muted', 14, 'middle')
    return s
b = box(12, 10, 190, 74, 'fg', 1.8) + text(22, 30, 'CPU', 'muted', 14)
b += text(22, 52, '指令指针', 'fg', 15) + text(110, 52, '0', 'accent', 17, weight=600) + text(22, 74, '比较结果', 'fg', 15) + text(110, 74, '还没有', 'muted', 15)
b += arrow(41, 87, 41, 117, 'accent')
CW = 57
x0 = 12
s = ''
for i in range(8):
    last = i == 7
    if not last: s += box(x0 + i*CW, 120, CW, 40, 'line', 1.5, rx=0) + text(x0 + i*CW + CW/2, 145.5, NAMES[i], 'fg', 15, 'middle')
b += s + box(x0 + 7*CW, 120, CW, 40, 'accent', 2.4, rx=0, fill='accent') + text(x0 + 7*CW + CW/2, 145.5, 'n：空', 'accent', 15, 'middle', weight=600)
for i in range(8): b += text(x0 + i*CW + CW/2, 178, str(i), 'accent' if i == 7 else 'muted', 14, 'middle')
b += text(x0 + 3.5*CW, 198, '七条指令', 'muted', 14, 'middle') + text(x0 + 7.5*CW, 198, '留给 n', 'accent', 14, 'middle') + text(466, 112, '内存', 'muted', 14, 'end')
F['fig4'] = fig(480, 206, '程序装进内存后的八个格子和 CPU 的两个小格子', b, '图 4　装好、还没开始的样子。下面的数字是地址。看蓝色两处：指针停在 0，n 住在 7 号格。')

# 图 5：17 次的轨迹
X = lambda k: 82 + (k - 1) * 23.6                          # 第 k 次（1 起）
Y = lambda i: 62 + i * 26
grp = [('开头', 1, 1), ('第 1 圈', 2, 5), ('第 2 圈', 6, 9), ('第 3 圈', 10, 13), ('收尾', 14, 17)]
b = ''
for j, (nm, a, c) in enumerate(grp):
    if j % 2: b += rect(X(a) - 11.8, 34, X(c) - X(a) + 23.6, Y(6) - 34 + 14, 'line', 0, .45)
    b += text((X(a) + X(c))/2 - (9 if j == 0 else 0), 24, nm, 'fg', 14, 'middle')
for i in range(7): b += text(60, Y(i) + 5, f'{i} {NAMES[i]}', 'muted', 14, 'end') + line(X(1) - 11.8, Y(i), X(17) + 11.8, Y(i), 'line', 1)
pts = ' '.join(f'{X(k+1):.1f},{Y(i):.1f}' for k, (i, _) in enumerate(TR))
b += f'<polyline points="{pts}" {S_("accent", 1.8)}/>'
for k, (i, _) in enumerate(TR): b += dot(X(k+1), Y(i), 'accent', 4.6)
yn = Y(6) + 26
b += text(60, yn + 16, 'n', 'fg', 15, 'end')
runs = []; 
for k, (_, s) in enumerate(TR):
    if runs and runs[-1][0] == s['n']: runs[-1][2] = k + 1
    else: runs.append([s['n'], k + 1, k + 1])
for v, a, c in runs:
    b += box(X(a) - 10.8, yn, X(c) - X(a) + 21.6, 22, 'accent', 1.6, fill='accent') + text((X(a)+X(c))/2, yn + 16.5, str(v), 'accent', 15, 'middle')
for k in (1, 5, 9, 13, 17): b += text(X(k), yn + 42, str(k), 'muted', 14, 'middle')
b += text(60, yn + 42, '第几次', 'muted', 14, 'end')
F['fig5'] = fig(480, yn + 50, '十七次执行中每一次做的是哪条指令以及 n 的值', b, f'图 5　从左到右一共 {TOTAL} 次，每个点是这一次做的那条指令。往上跳的长线就是「跳回」。底下一行是 n 的值。')

# 图 6：启动一个程序，内核做的五步
b = text(8, 20, '硬盘', 'muted', 14) + box(8, 28, 112, 108, 'line', 1.6) + text(18, 50, 'count', 'fg', 15, mono=True)
for i in range(7): b += rect(18, 60 + i*10, [70, 84, 92, 60, 66, 74, 40][i], 5, 'line', 2)
b += text(8, 160, '程序：一份文件', 'fg', 14)
b += text(176, 20, '内存', 'muted', 14) + box(176, 28, 108, 184, 'accent', 2.2, rx=0)
for i in range(8):
    y = 28 + i*23
    if i: b += line(176, y, 284, y, 'line', 1.2)
    b += text(188, y + 16.5, str(i), 'muted', 13) + text(236, y + 16.5, NAMES[i] if i < 7 else 'n：空', 'accent' if i == 7 else 'fg', 14, 'middle')
b += text(340, 20, '内核的登记表', 'muted', 14) + box(340, 28, 132, 88, 'line', 1.6) + text(350, 50, f'编号　{PID_A}', 'accent', 15, weight=600) + text(350, 74, '内存　8 格', 'fg', 14) + text(350, 98, '打开的文件　无', 'fg', 14)
b += text(340, 144, 'CPU', 'muted', 14) + box(340, 152, 132, 60, 'fg', 1.8) + text(350, 188, '指令指针　0', 'fg', 15)
b += arrow(122, 82, 173, 82, 'accent') + arrow(338, 180, 287, 41, 'accent', 1.8)
b += text(176, 236, '进程：正在跑的这一份', 'accent', 14)
b += num(268, 14, 1) + num(147, 62, 2) + num(456, 14, 3) + num(456, 138, 4)
F['fig6'] = fig(480, 246, '启动程序时内核做的事：划内存、抄指令、登记编号、设好指针', b, '图 6　启动一次 <code>count</code>（翻译好的那份指令文件）。蓝色圆圈和正文里的步骤号对应，第 5 步是排队等 CPU。')

# 图 7：两份内存
b = ''
CW = 36
for r, (pid, col, a0, nv) in enumerate(((PID_A, 'accent', A0, 2), (PID_B, 'ok', B0, 0))):
    y = 46 + r*120; x0 = 184; xt = x0 + 7.5*CW
    b += box(8, y - 24, 136, 62, col, 2) + text(18, y - 2, f'进程 {pid}', col, 15, weight=600) + text(18, y + 23, '「地址 7 加 1」', 'fg', 15)
    b += cells(x0, y, CW, 34, NAMES + [str(nv)], hi=7, hicol=col, size=14, addr=False)
    for i in (0, 7): b += text(x0 + i*CW + CW/2, y + 52, str(a0 + i), col if i == 7 else 'muted', 14, 'middle')
    b += line(145, y - 12, xt, y - 12, col, 2) + arrow(xt, y - 13, xt, y - 1, col, 2)
    b += text(x0 + 3.5*CW, y - 21, f'起点 {a0}，{a0} + 7 = {a0+7}', col, 15, 'middle')
F['fig7'] = fig(480, 226, '两个进程各自的内存，同一个地址 7 落在两个不同的真实位置', b, f'图 7　两个进程写的都是「地址 7」。内核给它们不同的起点，于是一个落在 {A0+7}，一个落在 {B0+7}。最右边那一格是 n。')

# 图 8：一个核轮流
x0 = 62; sc = 404 / TEND; b = ''
lanes = [(PID_A, 'accent', 30), (PID_B, 'ok', 66)]
for pid, col, y in lanes: b += text(54, y + 18, str(pid), col, 15, 'end', weight=600) + line(x0, y + 26, x0 + 404, y + 26, 'line', 1)
b += text(54, 120, '换人', 'warn', 15, 'end') + line(x0, 128, x0 + 404, 128, 'line', 1)
prev = None
for p, s, e, st in SEGS:
    pid, col, y = lanes[p]
    b += rect(x0 + s*sc, y, (e - s)*sc - 1, 26, col, 3)
    if e - s >= 3: b += f'<text x="{x0 + (s+e)/2*sc:.1f}" y="{y+18.5}" font-size="14" text-anchor="middle" style="fill:var(--bg)">{e-s} 条</text>'
    if e < TEND: b += rect(x0 + e*sc, 104, COST*sc - 1, 24, 'warn', 2)
s0 = SEGS[0]
b += line(x0 + 4*sc, 58, x0 + 4*sc, 150, 'muted', 1.2, '3 3') + text(x0 + 4*sc - 2, 166, f'这一刻内核替 {PID_A} 记下：指针 {s0[3]["ip"]}，比较结果「小于」', 'fg', 14)
for v in (0, TEND): b += text(x0 + v*sc, 20, str(v), 'muted', 14, 'middle' if v == 0 else 'end')
b += text(x0 + 404/2, 20, '时间（一格 = 做一条指令）', 'muted', 14, 'middle')
F['fig8'] = fig(480, 176, '一个核轮流执行两个进程的时间线', b, f'图 8　一个核，每人一次最多做 {SLICE} 条。任何一个时刻只有一条在动。橙色是换人花掉的时间，一共 {NSW} 次。')

# 图 9：关掉前后
def panel(x, title, on):
    s = text(x, 20, title, 'fg' if on else 'warn', 15, weight=600)
    s += text(x, 44, '内存', 'muted', 14)
    s += box(x, 52, 96, 56, 'accent' if on else 'line', 2 if on else 1.5, dash=None if on else '4 4', fill='accent' if on else None)
    s += text(x + 48, 86, 'n = 2' if on else '收回了', 'accent' if on else 'muted', 16, 'middle', weight=600 if on else None)
    s += text(x + 114, 44, '硬盘', 'muted', 14) + box(x + 114, 52, 96, 56, 'fg', 1.8) + text(x + 162, 76, 'n.txt', 'fg', 14, 'middle', mono=True) + text(x + 162, 97, '2', 'fg', 16, 'middle', weight=600)
    s += text(x, 132, f'编号 {PID_A}' if on else '编号收回', 'fg' if on else 'muted', 15)
    s += text(x, 156, '指针：做到哪了' if on else '指针没了', 'fg' if on else 'muted', 15)
    return s
b = panel(10, '关掉之前', True) + arrow(228, 80, 256, 80, 'warn') + panel(264, '关掉之后', False)
F['fig9'] = fig(480, 166, '进程关掉前后内存和硬盘各剩下什么', b, '图 9　数到 2 时关掉。内存里的 n 跟着进程一起没了，硬盘上 <code>n.txt</code> 里的 2 还在。')

# 图 10：每 5 次存一次
PX = lambda k: 48 + k * 19.6; PY = lambda v: 186 - v * 10.2
b = line(48, PY(0), 470, PY(0), 'line', 1.5) + line(48, PY(0), 48, 40, 'line', 1.5)
for v in (0, 5, 10, 13): b += text(40, PY(v) + 5, str(v), 'muted', 14, 'end')
for v in (5, 10): b += line(48, PY(v), 470, PY(v), 'line', 1, '3 4')
p1 = [(k, k) for k in range(STOP + 1)]
b += f'<polyline points="{" ".join(f"{PX(k):.1f},{PY(v):.1f}" for k, v in p1)}" {S_("accent", 2.4)}/>'
stair = []
for k in range(K, STOP + 1):                                # 第一次存之前还没有文件
    if k > K: stair.append((k, saved(k - 1, K)))
    stair.append((k, saved(k, K)))
stair.append((15.5, SAVED))
b += f'<polyline points="{" ".join(f"{PX(k):.1f},{PY(v):.1f}" for k, v in stair)}" {S_("fg", 2.2)}/>'
b += dot(PX(STOP), PY(STOP), 'accent', 5) + line(PX(STOP), 40, PX(STOP), PY(0), 'warn', 1.6, '4 4') + text(PX(STOP), 32, '关掉', 'warn', 15, 'middle')
b += line(PX(15.5), 40, PX(15.5), PY(0), 'muted', 1.6, '4 4') + text(PX(15.5) + 4, 32, '重开', 'fg', 15, 'middle')
b += line(PX(15.5), PY(SAVED), PX(15.5) + 5*19.6, PY(SAVED + 5), 'accent', 2.4) + dot(PX(15.5), PY(SAVED), 'accent', 5)
b += line(PX(STOP), PY(SAVED), PX(STOP), PY(STOP), 'warn', 4.5) + dot(PX(STOP), PY(STOP), 'accent', 5) + text(PX(15.5) + 8, PY(SAVED) + 20, f'从 {SAVED} 接着数', 'accent', 14) + text(PX(STOP) + 7, PY(11.5) + 5, f'丢 {LOST}', 'warn', 15)
b += text(PX(6.2), PY(8.6), '内存里的 n', 'accent', 14, 'end') + text(PX(6.4), PY(2.6), '文件里的 n', 'fg', 14) + text(PX(6.5), PY(0) + 20, '做了几次加 1', 'muted', 14, 'middle') + text(PX(STOP), PY(0) + 20, str(STOP), 'muted', 14, 'middle')
F['fig10'] = fig(480, 214, '每数五次存一次文件，数到十三时关掉，重开后从十接着数', b, f'图 10　蓝线是内存里的 n，深色台阶是文件里存着的 n。关掉那一刻两条线差多少，就丢多少。')

# 图 11：写文件的三站
b = ''
for i, (t1, t2, col) in enumerate((('程序自己的内存', '攒着，还没交出去', 'accent'), ('内核的内存', '收下了，等着写', 'fg'), ('硬盘', '真的写上了', 'fg'))):
    x = 6 + i*166
    b += box(x, 26, 134, 58, col, 1.9) + text(x + 67, 51, t1, col, 15, 'middle', weight=600) + text(x + 67, 73, t2, 'muted', 13, 'middle')
    if i < 2: b += arrow(x + 136, 55, x + 164, 55, 'muted')
for i, (a, c) in enumerate((('强行停掉：没了', '断电：没了'), ('强行停掉：还在', '断电：没了'), ('强行停掉：还在', '断电：还在'))):
    x = 73 + i*166
    b += text(x, 112, a, 'warn' if '没' in a else 'ok', 15, 'middle') + text(x, 136, c, 'warn' if '没' in c else 'ok', 15, 'middle')
F['fig11'] = fig(480, 148, '写文件经过的三站和每一站在进程停掉或断电时会不会丢', b, '图 11　从写下一个数，到它真的躺在硬盘上，中间有两次交接。走到哪一站，决定了出事时丢不丢。')

# 图 12：父进程与子进程
b = box(8, 40, 160, 92, 'accent', 2) + text(18, 62, f'父进程 {PID_MAIN}', 'accent', 15, weight=600) + text(18, 86, 'main.py', 'fg', 15, mono=True) + text(18, 114, '有自己的内存', 'muted', 14)
b += box(312, 40, 160, 92, 'ok', 2) + text(322, 62, f'子进程 {PID_CHILD}', 'ok', 15, weight=600) + text(322, 86, 'count.py', 'fg', 15, mono=True) + text(322, 114, '有自己的内存', 'muted', 14)
b += arrow(171, 60, 309, 60, 'accent') + text(240, 52, '启动它', 'fg', 15, 'middle')
b += arrow(309, 88, 171, 88, 'ok') + text(240, 80, '交回结果：3', 'fg', 15, 'middle')
b += arrow(171, 116, 309, 116, 'warn') + text(240, 108, '不要了，停掉它', 'fg', 15, 'middle')
F['fig12'] = fig(480, 142, '父进程启动子进程、收结果、停掉它', b, '图 12　两个进程各有各的内存。它们之间只有这几根箭头，父进程看不见子进程的 n。')

# 图 13：端口登记表
b = text(176, 20, '内核的端口登记表', 'muted', 14)
b += box(176, 28, 128, 34, 'line', 1.6, rx=0) + text(200, 50, '端口', 'muted', 14) + text(254, 50, '进程', 'muted', 14)
b += box(176, 100, 128, 38, 'line', 1.6, rx=0)
b += box(176, 62, 128, 38, 'accent', 2.2, rx=0, fill='accent') + text(200, 87, '8080', 'accent', 16) + text(254, 87, str(PID_WEB), 'accent', 16)
b += box(8, 56, 118, 48, 'accent', 2) + text(18, 76, f'进程 {PID_WEB}', 'accent', 15, weight=600) + text(18, 96, '我要 8080', 'fg', 14) + arrow(128, 80, 173, 80, 'accent')
b += box(8, 130, 118, 48, 'warn', 2) + text(18, 150, f'进程 {PID_WEB2}', 'warn', 15, weight=600) + text(18, 170, '我也要 8080', 'fg', 14)
b += arrow(128, 154, 173, 104, 'warn', 2, '5 4') + text(140, 170, '不行，8080 已被占用', 'warn', 15)
b += text(472, 60, '外面来的数据', 'muted', 14, 'end') + box(376, 68, 96, 28, 'fg', 1.6) + text(424, 87, '送到 8080', 'fg', 15, 'middle') + arrow(374, 82, 307, 82, 'fg')
F['fig13'] = fig(480, 188, '内核的端口登记表：一个端口只登记给一个进程', b, '图 13　右边来的数据只写着 8080，内核要靠这张表查出该交给谁，所以一个端口只能有一行。')

# 图 14：两台机器
b = text(8, 22, '第几次请求', 'muted', 14)
RX = lambda i: 196 + i*48
for i in range(REQS): b += text(RX(i), 22, str(i + 1), 'fg', 15, 'middle')
for r, (nm, col, mem) in enumerate((('机器 A', 'accent', f'内存里有 {SID}'), ('机器 B', 'ok', '内存里没有'))):
    y = 40 + r*62
    b += box(8, y, 128, 48, col, 2) + text(18, y + 20, nm, col, 15, weight=600) + text(18, y + 40, mem, 'fg', 14) + line(150, y + 24, 468, y + 24, 'line', 1)
for i, h in enumerate(HITS):
    y = 64 + route(i)*62; col = 'accent' if route(i) == 0 else 'warn'
    b += line(RX(i), 30, RX(i), y - 14, 'line', 1.2, '3 3')
    b += f'<circle cx="{RX(i)}" cy="{y}" r="14" {C(col)}/>' + (f'<path d="M{RX(i)-6} {y} l4.5 5 l8 -10" style="stroke:var(--bg);stroke-width:2.6;fill:none"/>' if h else f'<path d="M{RX(i)-5} {y-5} l10 10 M{RX(i)+5} {y-5} l-10 10" style="stroke:var(--bg);stroke-width:2.6;fill:none"/>')
    b += text(RX(i), 178, '登录' if i == 0 else ('认得' if h else '不认得'), 'fg' if h else 'warn', 14, 'middle')
F['fig14'] = fig(480, 188, '请求轮流分给两台机器，会话只记在机器 A 的内存里', b, f'图 14　登录落在 A，会话 {SID} 记在 A 的内存里。轮到 B 的那几次，B 都不认得你。')

# ———— 输出 ————
toy = {'code': CODE, 'names': NAMES, 'slice': SLICE, 'cost': COST, 'a0': A0, 'b0': B0, 'size': SIZE, 'nAddr': N_ADDR, 'pidA': PID_A, 'pidB': PID_B,
       'pidWeb': PID_WEB, 'stop': STOP, 'k': K, 'goal': GOAL, 'ctxUs': CTX_US, 'np': NP, 'reqs': REQS, 'sid': SID, 'total': TOTAL, 'tend': TEND, 'nsw': NSW}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/program-process/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src_ = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in F.items(): src_ = src_.replace('{{' + k + '}}', v)
for k, v in N.items(): src_ = src_.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src_); assert not left, left
for k in F: assert F[k] in src_, k
(ROOT / 'src/content/blog/program-process.md').write_text(src_, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if not k.endswith('table')}, ensure_ascii=False)); print(N['tracetable']); print(N['slicetable'])
print([(p, s, e, st['ip'], st['n'], st['less']) for p, s, e, st in SEGS])
