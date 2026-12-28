"""异步任务一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/async-tasks/toy.py（只用标准库；需要 node 跑分词器数 token）
  → 用虚拟时钟真的执行 code_shown.py 里的每一段代码（不用真等 125 s），次数和时刻都来自执行结果
  → 生成 src/content/blog/async-tasks.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/async-tasks/toy.json，并填进实验页 /*TOY*/…/*END*/ 之间
serve_check.py 另起一个真的 HTTP 服务和会断线的网关，把同一套代码按 25 倍速再跑一遍，用来核对。
"""
import heapq, json, math, pathlib, re, subprocess, sys, threading, types
sys.dont_write_bytecode = True                       # 别在仓库里留 __pycache__
from code_shown import CODE_SERVER, CODE_POLL, CODE_TOOL, CODE_HOOK, CODE_CANCEL
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 贯穿算例 ————
FILES, PER = 25, 5                       # 25 个测试文件，每个 5 s
T = FILES * PER                          # 125 s
LIMIT = 60                               # 网关：60 s 没有数据就断开
RESULT = {"passed": 226, "failed": 2, "failures": ["test_login", "test_refund"]}
A = 0.4                                  # 问一次的代价，折合成晚几 s（示意）
CAP = 60                                 # 递增间隔的上限
DOCS = 80                                # 改文档要多久（示意）
P_LOST = 0.1                             # 通知丢掉的概率（示意）

# ———— 虚拟时钟：每一刻只有一条线在跑，谁要歇着就排进队里，时钟直接跳到最早该醒的那条 ————
class Clock:
    def __init__(s): s.now, s.heap, s.seq, s.lock = 0.0, [], 0, threading.Lock()
    def _push(s, dt):
        ev = threading.Event(); s.seq += 1; heapq.heappush(s.heap, (s.now + dt, s.seq, ev)); return ev
    def _next(s):
        if s.heap: s.now, _, ev = heapq.heappop(s.heap); ev.set()
    def sleep(s, dt):
        ev = s._push(dt); s._next(); ev.wait()
    def Thread(s, target, args=()):
        def body(ev): ev.wait(); target(*args); s._next()
        class Th:
            def start(_): threading.Thread(target=body, args=(s._push(0),), daemon=True).start()
        return Th()
    def run(s, fn):                      # 主线跑完后，把剩下的后台线也放完
        out = fn(); done = s._push(10 ** 9); s._next(); done.wait(); return out

def world():
    """一个测试服务 + 它的 HTTP 入口。返回 (时钟, 收发记录, 命名空间)。"""
    ck, log = Clock(), []
    g = {'threading': types.SimpleNamespace(Thread=ck.Thread), 'run_tests': lambda cmd: (ck.sleep(T), RESULT)[1]}
    exec(CODE_SERVER.replace('import threading', ''), g)
    def post(path, body): r = g['start'](body['command']); log.append((ck.now, 'POST', path, dict(r))); return dict(r)
    def get(path): r = g['get'](path.rsplit('/', 1)[1]); log.append((ck.now, 'GET', path, dict(r))); return dict(r)
    return ck, log, post, get

def poll_with(gap):
    ck, log, post, get = world()
    c = {'time': types.SimpleNamespace(sleep=ck.sleep), 'http_get': get, 'http_post': post, 'json': json}
    exec(CODE_POLL.replace('import time', ''), c); exec(CODE_TOOL.replace(', 10)', f', {gap})'), c)
    out, t = ck.run(lambda: (c['run_tool']('run_tests', {'command': 'pytest'}), ck.now))
    return t, sum(1 for e in log if e[1] == 'GET'), out, log

T10, N10, OUT10, LOG10 = poll_with(10)
T60, N60, _, _ = poll_with(60)
assert (T10, N10) == (130, 13) and (T60, N60) == (180, 3)
START_JSON, WORK_JSON, DONE_JSON = LOG10[0][3], LOG10[1][3], LOG10[-1][3]

# 固定间隔与递增间隔（任务长度任意）
def fixed(g):
    t = 0
    while True: t += g; yield t
def growing(first=5, cap=CAP):
    t, g = 0, first
    while True: t += g; yield t; g = min(g * 2, cap)
def ask(T_, seq):                        # → (问几次, 晚多久, 每次问的时刻)
    ts = []
    for t in seq:
        ts.append(t)
        if t >= T_: return len(ts), t - T_, ts
G_N, G_LATE, G_TS = ask(T, growing())
assert ask(T, fixed(10))[:2] == (N10, T10 - T) and ask(T, fixed(60))[:2] == (N60, T60 - T)
LONG = 1204                              # 20 min 多一点

# 直接等 + 断了就重发
def direct(T_, limit, sends):
    runs = [(i * limit, i * limit + T_) for i in range(sends)]
    return runs
RUNS = direct(T, LIMIT, 3)

# 价钱：每次问折合 a s，平均晚 g/2 s
cost = lambda g, a=A, T_=T: a * T_ / g + g / 2
G_BEST = math.sqrt(2 * A * T); assert abs(G_BEST - 10) < 1e-9
G_BEST20 = math.sqrt(2 * A * 1200)

# 取消：真的执行 CODE_CANCEL
def cancel_at(when):
    ck, tasks, ran = Clock(), {'t_1': {'id': 't_1', 'status': 'working'}}, []
    g = {'tasks': tasks, 'run_file': lambda f: (ck.sleep(PER), ran.append(f))}
    exec(CODE_CANCEL, g)
    end = {}
    def work(): g['work']('t_1', list(range(FILES))); end['t'] = ck.now
    def main(): ck.Thread(work).start(); ck.sleep(when); g['cancel']('t_1')
    ck.run(main); return end['t'], dict(tasks['t_1']), len(ran)
C1, C2 = cancel_at(42), cancel_at(124)
assert C1[0] == 45 and C1[1]['status'] == 'cancelled' and C1[2] == 9, C1
assert C2[0] == 125 and C2[1]['status'] == 'completed' and C2[2] == 25, C2

# 通知：测试还在跑时先来一条伪造的，跑完后同一条真的送两遍，再加一次兜底轮询
class NowThread:                          # 另开的线在这里当场跑完，好核对
    def __init__(s, target, args=()): s.f = lambda: target(*args)
    def start(s): s.f()
pl = {}; exec(CODE_POLL.replace('import time', ''), pl); state = [WORK_JSON]
hk = {'http_get': lambda p: state[0], 'threading': types.SimpleNamespace(Thread=NowThread), 'DONE': pl['DONE']}; exec(CODE_HOOK, hk)
note = {"type": "task.completed", "data": {"id": "t_1"}}
hook = lambda: hk['on_webhook']({'webhook-id': 'msg_7f3a'}, note)
assert hook() == 200 and hk['inbox'] == [] and not hk['handled']
state[0] = DONE_JSON
codes = [hook() for _ in range(2)]; hk['deliver']('t_1')
assert codes == [200, 200] and hk['inbox'] == [DONE_JSON]
SLOW = 60
ASK_OK = (T - 1) // SLOW; ASK_LOST, LATE_LOST, _ = ask(T, fixed(SLOW))
AVG_ASK = (1 - P_LOST) * ASK_OK + P_LOST * ASK_LOST; AVG_LATE = P_LOST * LATE_LOST

# ———— 让模型来问要多读多少 token：模板和数法与 Agent Loop 一讲相同 ————
SPECIAL = ['<|im_start|>', '<|im_end|>', '<tool_call>', '</tool_call>', '<tool_response>', '</tool_response>']
SP_RE = '(' + '|'.join(map(re.escape, SPECIAL)) + ')'
def count(s):
    p = [x for x in re.split(SP_RE, s) if x]; txt = [x for x in p if x not in SPECIAL]
    r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps(txt), capture_output=True, text=True, check=True)
    return sum(json.loads(r.stdout)) + len(p) - len(txt)
ASK_NOTE = '{"name": "check_task", "arguments": {"id": "t_1"}}'
ask_res = lambda k: '{"id": "t_1", "status": "working", "message": "跑完了 %d/25 个文件"}' % k
M = count('<tool_call>\n' + ASK_NOTE + '\n</tool_call><|im_end|>')
KS = [count('\n<|im_start|>user\n<tool_response>\n' + ask_res(k) + '\n</tool_response><|im_end|>\n<|im_start|>assistant\n') for k in range(2, 25, 2)]
assert len(set(KS)) == 1 and len(KS) == N10 - 1
K = KS[0]; D = M + K
C0 = 10000
S = lambda n: n * C0 + D * n * (n - 1) // 2
W_, R_ = 1.25, 0.05                      # prompt cache 的写入、读取倍率（Agent Loop 一讲查过的价目）
def cached(n): return R_ * (C0 + S(n - 1)) + W_ * D * (n - 1)
TURN = 3; N_NOCLOCK = math.ceil(T / TURN)
USD = 2.0                                # 每百万个输入 token

# ———— 文中用到的数字 ————
c_ = lambda v: f'{v:,.0f}'
mth = lambda v: f'{v:,.0f}'.replace(',', '{,}')
J = lambda o: json.dumps(o, ensure_ascii=False)
def pretty(o): return json.dumps(o, ensure_ascii=False, indent=2)
NW = lambda t: f'<span style="white-space:nowrap">{t}</span>'
trip = lambda T_, seq: (lambda r: NW(f'{r[0]} 次，') + '<wbr>' + NW(f'晚 {r[1]} s'))(ask(T_, seq))
N = {
    'T': T, 'limit': LIMIT, 'files': FILES, 'per': PER,
    'code_server': CODE_SERVER.rstrip(), 'code_poll': CODE_POLL.rstrip(), 'code_tool': CODE_TOOL.rstrip(), 'code_hook': CODE_HOOK.rstrip(), 'code_cancel': CODE_CANCEL.rstrip(),
    'start_json': J(START_JSON), 'done_json': pretty(DONE_JSON).replace('[\n      "test_login",\n      "test_refund"\n    ]', '["test_login", "test_refund"]'),
    'n10': N10, 't10': f'{T10:.0f}', 'l10': f'{T10 - T:.0f}', 'n60': N60, 't60': f'{T60:.0f}', 'l60': f'{T60 - T:.0f}', 'blank': N10 - 1,
    'gn': G_N, 'gt': G_TS[-1], 'gl': G_LATE,
    'r3sum': 3 * T, 'r3a': RUNS[1][1], 'r3b': RUNS[2][1],
    'c5': f'{cost(5):g}', 'c10': f'{cost(10):g}', 'c20': f'{cost(20):g}', 'aT': f'{A * T:g}', 'g1200': f'{G_BEST20:.0f}', 'aT2_1200': f'{2 * A * 1200:g}',
    'tab8': ' | '.join([trip(8, fixed(10)), trip(8, fixed(60)), trip(8, growing())]),
    'tab125': ' | '.join([trip(T, fixed(10)), trip(T, fixed(60)), trip(T, growing())]),
    'tab1204': ' | '.join([trip(LONG, fixed(10)), trip(LONG, fixed(60)), trip(LONG, growing())]),
    'm': M, 'k': K, 'd': D, 'c0': mth(C0), 'tri13': N10 * (N10 - 1) // 2, 'dtri13': mth(D * N10 * (N10 - 1) // 2), 's13': c_(S(N10)), 's13m': mth(S(N10)),
    'd12': c_(D * (N10 - 1)), 'cache13': c_(cached(N10)), 'nclock': N_NOCLOCK,
    'ask_note': ASK_NOTE, 'ask_res': ask_res(2), 's12': mth(S(12)), 'cwm': f'{W_ * D * 12:,.0f}',
    'serial': T + DOCS, 'docs': DOCS,
    'ask_ok': ASK_OK, 'ask_lost': ASK_LOST, 'avg_ask': f'{AVG_ASK:g}', 'avg_late': f'{AVG_LATE:g}',
    'c1': J(C1[1]), 'c1t': f'{C1[0]:.0f}', 'c2t': f'{C2[0]:.0f}',
    'c0s12': mth(C0 + S(12)), 'crm0': mth(R_ * (C0 + S(12))), 'rr': R_, 'ww': W_, 'cache13m': mth(cached(N10)), 'work_json_msg': '"message": "跑完了 2/25 个文件"',
}

# ———— SVG 小工具：颜色只用 CSS 变量。蓝 = 问一次 / 你的程序；橙 = 断开、晚、白跑；绿 = 有结果；灰底 = 任务在跑 ————
def C(v): return f'style="fill:var(--{v})"'
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None, italic=False, raw=False):
    ex = (f' font-weight="{weight}"' if weight else '') + (' font-style="italic"' if italic else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{ex} {C(col)}>{s if raw else esc(s)}</text>'
def it(s): return f'<tspan font-style="italic">{s}</tspan>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" style="stroke:var(--{col});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""}"/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .5):.1f}" height="{h:.1f}" rx="{rx}" style="fill:var(--{col}){f";opacity:{op}" if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:" + dash if dash else ""}"/>'
def dot(x, y, col, r=4.5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def cross(x, y, col='warn', r=6, w=2.6): return line(x - r, y - r, x + r, y + r, col, w) + line(x - r, y + r, x + r, y - r, col, w)
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    a = math.atan2(y2 - y1, x2 - x1); L = 10
    bx, by = x2 - L * .8 * math.cos(a), y2 - L * .8 * math.sin(a)
    p, q = [(x2 - L * math.cos(a + s), y2 - L * math.sin(a + s)) for s in (-.42, .42)]
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p[0]:.1f} {p[1]:.1f} L{q[0]:.1f} {q[1]:.1f} z" {C(col)}/>'
def axis(X, y, ts, unit_last=True):
    s = line(X(0), y, X(ts[-1]), y)
    for t in ts:
        s += line(X(t), y, X(t), y + 5) + text(X(t), y + 20, f'{t} s' if (t == ts[-1] and unit_last) else t, 'muted', 13, 'middle')
    return s
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：直接等
X = lambda t: 88 + t * 2.75
b = text(78, 41, '连接', 'accent', 15, 'end', 600) + rect(X(0), 26, X(60) - X(0), 22, 'accent') + cross(X(60) + 1, 37)
b += text(X(60) + 14, 42, '第 60 s，网关断开', 'warn', 15)
b += text(78, 95, '测试', 'fg', 15, 'end', 600) + rect(X(0), 80, X(T) - X(0), 22, 'line') + text(X(62.5), 96, '在另一台机器上照样跑着', 'fg', 14, 'middle')
b += line(X(60), 48, X(60), 80, 'warn', 1.5, '3 4')
b += text(X(T), 128, '第 125 s 跑完，结果没人接', 'warn', 15, 'end')
b += axis(X, 146, [0, 60, 125])
figs['fig1'] = fig(480, 172, '直接等：连接在第 60 s 被网关断开，测试跑到第 125 s', b, '图 1　蓝条是你和测试服务之间的连接，灰条是测试本身。看橙色的叉：断掉的只是连接，下面的灰条没有停。')

# 图 2：断了就重发，跑成三份
X = lambda t: 70 + t * 1.6
b = text(60, 31, '连接', 'accent', 15, 'end', 600)
for i in range(3):
    b += rect(X(i * 60) + 1, 17, 60 * 1.6 - 10, 20, 'accent') + cross(X(i * 60 + 60) - 5, 27, 'warn', 5)
for i, (s0, e0) in enumerate(RUNS):
    y = 54 + i * 32
    b += text(60, y + 16, f'第 {i + 1} 份', 'fg', 15, 'end') + rect(X(s0), y, X(e0) - X(s0), 22, 'line')
    b += text(X([0, 60, 125][i]) + 8, y + 16, f'{s0} → {e0} s', 'fg', 14)
b += rect(X(120), 50, X(125) - X(120), 98, 'warn', 0, .35)
b += axis(X, 160, [0, 60, 120, 180, 240])
figs['fig2'] = fig(480, 186, '断了就重发：同一套测试跑了三份，没有一份结果送回来', b, f'图 2　断一次就重发一次，一共发了 3 次。每次都在满 60 s 时断开，测试却跑了 3 份；橙色竖条是第 120 到 125 s，三份同时在跑。')

# 图 3：两次请求
XA, XB = 112, 372
def lifelines(y0, y1, a='你的程序', bn='测试服务'):
    s = ''
    for x, n, col in ((XA, a, 'accent'), (XB, bn, 'fg')): s += box(x - 48, 6, 96, 30, col, 1.8) + text(x, 27, n, col, 15, 'middle', 600) + line(x, 36, x, y1, 'line', 1.5, '4 4')
    return s
def msg(y, l2r, col, lab, sub=None):
    x1, x2 = (XA + 5, XB - 5) if l2r else (XB - 5, XA + 5)
    return arrow(x1, y, x2, y, col) + text((XA + XB) / 2, y - 8, lab, col, 14.5, 'middle') + (text((XA + XB) / 2, y + 18, sub, 'muted', 13.5, 'middle') if sub else '')
b = lifelines(36, 300)
b += text(8, 72, '0 s', 'muted', 14) + msg(68, True, 'accent', 'POST /tasks') + msg(104, False, 'fg', '202　编号 t_1，working')
b += rect(XB - 7, 104, 14, 118, 'line', 3) + text(XB + 14, 158, '后台', 'muted', 14) + text(XB + 14, 176, '跑测试', 'muted', 14)
b += text((XA + XB) / 2, 158, '这段时间', 'muted', 14, 'middle') + text((XA + XB) / 2, 177, '没有任何连接开着', 'muted', 14, 'middle')
b += text(XB + 14, 226, '125 s', 'muted', 14)
b += text(8, 256, '130 s', 'muted', 14) + msg(252, True, 'accent', 'GET /tasks/t_1') + msg(288, False, 'ok', '200　completed，结果')
figs['fig3'] = fig(480, 304, '把一次请求拆成两次：先拿编号，再凭编号取结果', b, '图 3　两对箭头就是两次请求，各自一来一回就结束。中间的 100 多 s 里，灰条在跑，但没有连接可断。')

# 图 4：状态图
def node(x, y, w, s, sub, col):
    return box(x, y, w, 46, col, 2) + text(x + w / 2, y + 20, s, col, 15, 'middle', 600) + text(x + w / 2, y + 38, sub, 'muted', 13, 'middle')
b = node(14, 74, 132, 'working', '正在做', 'fg') + node(14, 190, 132, 'input_required', '等你回话', 'accent')
b += arrow(62, 122, 62, 188, 'accent') + arrow(98, 188, 98, 122, 'accent') + text(54, 160, '有问题', 'accent', 13.5, 'end') + text(106, 160, '你答了', 'accent', 13.5)
b += box(300, 8, 172, 218, 'line', 1.6, 10, '5 5')
for y, s, sub, col in ((20, 'completed', '做完了，有结果', 'ok'), (76, 'failed', '没做成', 'warn'), (132, 'cancelled', '取消了', 'muted')): b += node(316, y, 140, s, sub, col)
b += text(386, 212, '到了这里就不再变', 'muted', 14, 'middle')
b += arrow(148, 88, 312, 46, 'fg') + arrow(148, 97, 312, 98, 'fg') + arrow(148, 106, 312, 152, 'fg')
figs['fig4'] = fig(480, 244, '任务的五种状态以及它们之间怎么变', b, '图 4　任务从 working 开始。左边两个还会变，虚线框里三个是终点。（等你回话的时候也可能被取消或者失败，图里省了这几根箭头。）')

# 图 5：两种固定间隔
X = lambda t: 92 + t * 2.0
def ask_row(y, name, ts, sub):
    s = text(82, y + 5, name, 'fg', 15, 'end') + line(X(0), y, X(ts[-1]), y)
    s += line(X(T), y, X(ts[-1]), y, 'warn', 5)
    for t in ts[:-1]: s += dot(X(t), y, 'accent')
    s += dot(X(ts[-1]), y, 'ok', 5.5)
    return s + sub
b = text(82, 30, '测试', 'fg', 15, 'end', 600) + rect(X(0), 16, X(T) - X(0), 20, 'line') + text(X(62), 31, '125 s', 'fg', 14, 'middle')
b += line(X(T), 12, X(T), 134, 'muted', 1.2, '3 4')
b += ask_row(66, '每 10 s', ask(T, fixed(10))[2], text(X(130) + 12, 71, '13 次，晚 5 s', 'warn', 15))
b += ask_row(110, '每 60 s', ask(T, fixed(60))[2], text(X(152), 134, '3 次，晚 55 s', 'warn', 15, 'middle'))
b += axis(X, 150, [0, 60, 120, 180])
figs['fig5'] = fig(480, 176, '每 10 s 问一次与每 60 s 问一次', b, '图 5　蓝点是一次白问，绿点是问到结果的那一次。看橙色横线：从测试跑完到你知道，中间隔了多久。')

# 图 6：晚多久的锯齿
X = lambda t: 56 + (t - 120) * 3.2; Y = lambda v: 172 - v * 2.35
b = line(X(120), Y(0), X(250), Y(0)) + line(X(120), Y(0), X(120), Y(64))
b += text(58, 14, '晚多久（s）', 'muted', 14)
for v in (0, 30, 60): b += text(48, Y(v) + 5, v, 'muted', 13, 'end')
for t in (120, 150, 180, 210, 240): b += line(X(t), Y(0), X(t), Y(0) + 5) + text(X(t), Y(0) + 20, t, 'muted', 13, 'middle')
b += text(468, Y(0) + 38, '任务实际跑了多久（s）', 'muted', 14, 'end')
for k in (0, 1): b += line(X(120 + 60 * k), Y(60), X(180 + 60 * k), Y(0), 'accent', 2.6) + line(X(120 + 60 * k), Y(0), X(120 + 60 * k), Y(60), 'accent', 1.2, '3 4')
b += line(X(120), Y(30), X(240), Y(30), 'warn', 1.8, '6 4') + text(X(240) + 4, Y(30) + 5, '平均', 'warn', 14)
b += dot(X(125), Y(55), 'fg', 5) + text(X(125) + 12, Y(55) + 3, '125 s 跑完，晚 55 s', 'fg', 14.5)
b += dot(X(150), Y(30), 'fg', 4) + dot(X(180), Y(0), 'fg', 4)
figs['fig6'] = fig(480, 214, '每 60 s 问一次时，晚多久随任务时长变化的锯齿线', b, '图 6　每 60 s 问一次。横轴是任务实际跑了多久，蓝线是你会晚多久知道：刚错过一次就晚将近 60 s，刚好赶上就不晚。橙线是平均，30 s。')

# 图 7：花费曲线
X = lambda g: 52 + g * 10; Y = lambda v: 210 - v * 7.4
b = line(X(0), Y(0), X(40), Y(0)) + line(X(0), Y(0), X(0), Y(26))
b += text(54, 14, '花费（折合成晚几 s）', 'muted', 14)
for v in (0, 10, 20): b += text(44, Y(v) + 5, v, 'muted', 13, 'end')
for g in (0, 5, 10, 20, 30, 40): b += line(X(g), Y(0), X(g), Y(0) + 5) + text(X(g), Y(0) + 20, g, 'muted', 13, 'middle')
b += text(468, Y(0) + 38, f'间隔 {it("g")}（s）', 'muted', 14, 'end', raw=True)
gs = [2 + i * .25 for i in range(153)]
pl = lambda f, col, w: f'<polyline points="{" ".join(f"{X(g):.1f},{Y(f(g)):.1f}" for g in gs if f(g) <= 26)}" style="fill:none;stroke:var(--{col});stroke-width:{w}"/>'
b += pl(lambda g: A * T / g, 'accent', 2) + pl(lambda g: g / 2, 'warn', 2) + pl(cost, 'fg', 3)
b += line(X(10), Y(10), X(10), Y(0), 'muted', 1.2, '3 4') + dot(X(10), Y(10), 'ok', 6) + text(X(10), Y(10) - 14, '10 s 最省', 'ok', 15, 'middle', 600)
b += text(X(33), Y(22), '合计', 'fg', 15, 'middle', 600) + text(X(36), Y(13.5), '晚的花费', 'warn', 14.5, 'middle') + text(X(33), Y(3), '问的花费', 'accent', 14.5, 'middle')
figs['fig7'] = fig(480, 252, '间隔与花费：问的花费下降，晚的花费上升，合计在 10 s 处最低', b, '图 7　蓝线是问的花费，间隔越长越少；橙线是晚的花费，间隔越长越多。黑线是两者之和，绿点是最低处，正好在蓝线和橙线相交的地方。')

# 图 8：递增间隔
X = lambda t: 24 + t * 3.1
b = rect(X(0), 14, X(T) - X(0), 20, 'line') + text(X(62), 29, '测试 125 s', 'fg', 14, 'middle') + line(X(T), 10, X(T), 92, 'muted', 1.2, '3 4')
b += line(X(0), 78, X(135), 78) + line(X(T), 78, X(135), 78, 'warn', 5)
prev = 0
for t in G_TS:
    b += dot(X(t), 78, 'ok' if t == G_TS[-1] else 'accent', 5.5 if t == G_TS[-1] else 4.5)
    b += text(X((prev + t) / 2), 64, t - prev, 'accent', 14, 'middle') + text(X(t), 102, t, 'muted', 13, 'middle'); prev = t
b += text(X(135) + 0, 124, '第 135 s 得知，晚 10 s', 'warn', 15, 'end')
figs['fig8'] = fig(480, 134, '间隔一次比一次长：5、10、20、40、60 s', b, '图 8　点与点之间的蓝字是每次歇多久，下面的灰字是问的时刻。前面问得密，后面越来越疏。')

# 图 9：谁去问
X = lambda t: 86 + t * 2.75
HB = 62 / (C0 + D * (N10 - 1)); base = 96
b = text(86, 20, f'13 次请求，每次重发 10,000 个以上，共 {c_(S(13))} 个 token', 'accent', 14)
b += text(76, 62, '模型', 'accent', 15, 'end', 600) + text(76, 81, '来问', 'accent', 15, 'end', 600)
for i, t in enumerate(ask(T, fixed(10))[2]):
    h0, h1 = C0 * HB, D * i * HB
    b += rect(X(t - 10) + 3, base - h0, 21.5, h0, 'line', 1) + (rect(X(t - 10) + 3, base - h0 - h1, 21.5, h1, 'accent', 0) if i else '')
b += line(X(0), base, X(132), base)
b += text(76, 130, '程序来问', 'fg', 15, 'end', 600)
for t in ask(T, fixed(10))[2]: b += dot(X(t), 125, 'muted' if t < 130 else 'ok', 4.5)
b += text(86, 154, '13 个小请求，模型一个 token 都没有读', 'fg', 14)
b += axis(X, 172, [0, 30, 60, 90, 120])
figs['fig9'] = fig(480, 198, '让模型来问和让程序来问，各要重发多少 token', b, '图 9　上面每根柱子是一次模型请求：灰色是原来就有的 10,000 个，蓝色是问出来的，一次比一次厚，整根都要从头发一遍。下面每个点是程序自己发的一次小查询。')

# 图 10：通知
b = lifelines(36, 296)
b += text(8, 72, '0 s', 'muted', 14) + msg(68, True, 'accent', 'POST /tasks，附上回调地址') + msg(104, False, 'fg', '202　编号 t_1')
b += rect(XB - 7, 104, 14, 72, 'line', 3) + text(XB + 14, 145, '跑测试', 'muted', 14)
b += text(8, 184, '125 s', 'muted', 14) + msg(180, False, 'ok', 'POST /hooks：t_1 完成了') + msg(216, True, 'accent', '200　收到')
b += msg(250, True, 'accent', 'GET /tasks/t_1，来取结果') + msg(284, False, 'ok', '200　completed，结果')
figs['fig10'] = fig(480, 300, '回调：做完之后由对方主动发来通知', b, '图 10　绿色箭头反过来了：这一次是测试服务主动找你的程序。')

# 图 11：通知来两遍
b = lifelines(36, 256)
b += text(8, 72, '125 s', 'muted', 14) + msg(68, False, 'ok', 't_1 完成了')
b += text(XA - 10, 98, '交给模型', 'accent', 14, 'end')
b += line(XA + 5, 116, 236, 116, 'accent', 2.2) + cross(248, 116) + text(168, 108, '200　收到', 'accent', 14.5, 'middle') + text(262, 121, '丢在路上', 'warn', 14.5)
b += text(XB + 12, 150, '没回音，', 'muted', 13.5) + text(XB + 12, 168, '再发一次', 'muted', 13.5)
b += text(8, 194, '130 s', 'muted', 14) + msg(190, False, 'ok', 't_1 完成了（同一条）')
b += text(XA - 10, 220, '办过，不交', 'accent', 14, 'end') + msg(240, True, 'accent', '200　收到')
figs['fig11'] = fig(480, 262, '回执丢了，同一条通知又来一遍', b, '图 11　第一次的「收到」丢在路上，测试服务分不清你收到没有，只好再发。第二次认出编号办过，不再交给模型，但照样回「收到」。')

# 图 12：等的时候改文档
X = lambda t: 62 + t * 1.95
b = text(8, 20, '先等完，再改', 'warn', 15, weight=600) + rect(X(0), 30, X(T) - X(0), 24, 'line') + text(X(T / 2), 47, '测试 125 s', 'fg', 14, 'middle')
b += rect(X(T), 30, X(T + DOCS) - X(T), 24, 'accent') + text(X(T + DOCS / 2), 72, '改文档 80 s', 'accent', 14, 'middle')
b += text(8, 104, '边等边改', 'ok', 15, weight=600) + rect(X(0), 114, X(T) - X(0), 24, 'line') + text(X(T / 2), 131, '测试 125 s', 'fg', 14, 'middle')
b += rect(X(0), 144, X(DOCS) - X(0), 24, 'accent') + text(X(DOCS) + 8, 161, '改文档 80 s', 'accent', 14)
b += line(X(T), 108, X(T), 182, 'ok', 1.6, '4 4') + line(X(T + DOCS), 24, X(T + DOCS), 182, 'warn', 1.6, '4 4')
b += axis(X, 182, [0, 80, 125, 205])
figs['fig12'] = fig(480, 208, '先等测试再改文档要 205 s，边等边改只要 125 s', b, '图 12　灰条是测试，蓝条是模型在改文档。下半图里两条叠在同一段时间里，省下的正好是蓝条的长度。')

# 图 13：消息数组
rows = [('用户', '跑一遍测试，顺便改安装文档', 'fg'), ('模型', '便条 A：run_tests', 'accent'), ('程序', 'A 的结果：已开始，编号 t_1', 'warn'),
        ('模型', '便条 B：改文档', 'accent'), ('程序', 'B 的结果：改好了', 'fg'), ('模型', '便条 C：wait，我没别的事了', 'accent'),
        ('程序', 'C 的结果：有结果了', 'fg'), ('', 'A 的结果：226 条过，2 条没过', 'ok'), ('模型', '回答用户', 'accent')]
b = ''; y = 8; cy = []
for i, (who, s, col) in enumerate(rows):
    if i == 7: y -= 4
    b += text(48, y + 20, who, 'muted', 14, 'end') + box(58, y, 292, 28, col if col != 'fg' else 'line', 1.6, 5) + text(70, y + 19.5, s, col, 14.5)
    cy.append(y + 14); y += 34
def link(a, z, x, col, lab):
    return line(352, cy[a], x, cy[a], col, 1.8) + line(x, cy[a], x, cy[z], col, 1.8) + arrow(x, cy[z], 353, cy[z], col, 1.8) + (text(x + 6, (cy[a] + cy[z]) / 2 + 5, lab, col, 14) if lab else '')
b += link(1, 2, 372, 'warn', '马上回') + link(1, 7, 440, 'ok', '')
b += text(446, cy[4] + 5, '后补', 'ok', 14)
figs['fig13'] = fig(480, y + 4, '消息数组里，同一张便条先有一个已开始的结果，后来又补上真正的结果', b, '图 13　从上到下是消息数组。便条 A 有两个结果：橙色的马上回，绿色的等测试跑完再补。')

# 图 14：取消
X = lambda t: 24 + t * 3.45
def crow(y, done, when, title, tail, col):
    s = text(24, y, title, 'fg', 15)
    for i in range(FILES):
        s += rect(X(i * PER) + 1, y + 26, PER * 3.45 - 2, 22, 'ok' if i < done else 'line', 2, None if i < done else .55)
    s += arrow(X(when), y + 6, X(when), y + 24, 'warn', 2.4)
    return s + tail
b = crow(20, C1[2], 42, '第 42 s 要求取消', text(X(45) + 8, 86, '第 45 s 停下：cancelled，跑完了 9/25', 'warn', 14.5), 'warn')
b += line(X(45), 44, X(45), 80, 'warn', 1.6)
b += crow(122, C2[2], 124, '第 124 s 要求取消', text(X(125), 190, '第 125 s 跑完：completed', 'ok', 14.5, 'end'), 'ok')
b += axis(X, 200, [0, 25, 50, 75, 100, 125])
figs['fig14'] = fig(480, 226, '两个时刻发出取消，一个停在第 45 s，一个照样跑完', b, '图 14　一格是一个测试文件，绿色是跑完的，橙色箭头是取消送到的时刻。它只在两格之间看一眼有没有人要取消。')

# ———— 输出 ————
toy = {'T': T, 'limit': LIMIT, 'files': FILES, 'per': PER, 'a': A, 'cap': CAP, 'c0': C0, 'm': M, 'k': K, 'docs': DOCS, 'pLost': P_LOST, 'slow': SLOW,
       'w': W_, 'r': R_, 'usd': USD, 'result': RESULT, 'gts': G_TS}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
LAB = ROOT / 'public/labs/async-tasks/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8')
    lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    assert '/*TOY*/' in lab2
    LAB.write_text(lab2, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([a-z0-9A-Z_]+)\}\}', src))
for k, v in figs.items():
    assert '{{' + k + '}}' in src, k
    src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', str(v))
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src)
assert not left, left
(ROOT / 'src/content/blog/async-tasks.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if not k.startswith('code_')}, ensure_ascii=False, indent=0))
print('没用到的数：', sorted(set(N) - used))
