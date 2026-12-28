"""Agent 断电恢复一讲的贯穿算例：文章分镜图、文中输出与实验页共用这组数。
运行：python3 labs-src/durable-agent/toy.py（只用标准库；另需 node 跑 core_check.mjs 对账）
  → 在本机起假的酒店 / 付款 / 发信服务（service.py），把 Agent（engine.py）当成单独的进程一次次启动、用 SIGKILL 杀掉、再启动
  → 收集真实的输出、日志和账本，和虚拟时钟版 core.js 逐格对账
  → 生成 src/content/blog/durable-agent.md、labs-src/durable-agent/toy.json，并把 core.js 和对照数据填进实验页
"""
import json, math, os, pathlib, re, signal, subprocess, sys, tempfile
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import service
SRV, URL = service.serve()
TMP = tempfile.TemporaryDirectory(prefix='durable-')                    # 各次运行的日志放这里，跑完自动删

# ———— 时间（示意）：每一圈模型想 1.2 s，请求一来一回 0.6 s；最后写回答 0.6 s ————
THINK, CALL, LAST, N_STEP = 1.2, 0.6, 0.6, 3
TOTAL = N_STEP * (THINK + CALL) + LAST
SEND = [round(k * (THINK + CALL) + THINK, 3) for k in range(N_STEP)]     # 三个请求发出的时刻
DONE = [round(s + CALL, 3) for s in SEND]                                # 三个结果记进日志的时刻
CUT_T = 4.0
DEPOSIT = service.HOTELS[0]['deposit']

# ———— 启动、断电、再启动 ————
class Run:
    """一个任务的一生：一份日志，一个对方，若干次启动。"""
    def __init__(s, task='trip-7', **svc):
        s.svc = service.Service(**svc); s.task = task; s.out = []
        s.log = os.path.join(tempfile.mkdtemp(dir=TMP.name), 'log.jsonl')
    def start(s, cut=None, **cfg):
        service.CURRENT['svc'] = s.svc
        r = subprocess.run([sys.executable, str(HERE / 'engine.py'), json.dumps(dict(task=s.task, log=s.log, url=URL, cut=cut, **cfg))],
                           capture_output=True, text=True, timeout=60)
        killed = r.returncode == -signal.SIGKILL
        assert killed == bool(cut) and r.returncode in (0, 1, -signal.SIGKILL), (cut, r.returncode, r.stderr[-800:])
        assert 'Traceback' not in r.stderr, r.stderr[-800:]
        lines = r.stdout.splitlines() + r.stderr.split()
        s.out.append((lines, killed)); return s
    def text(s, k): return '\n'.join(s.out[k][0])
    @property
    def pays(s): return len(s.svc.ledger)
    @property
    def mails(s): return len(s.svc.outbox)
    def logtext(s): return pathlib.Path(s.log).read_text() if os.path.exists(s.log) else ''
    def book(s): return '\n'.join(f"R-{i + 1}  {o['hotel']}  {o['amount']} 元" for i, o in enumerate(s.svc.ledger))

normal = Run(keys=False).start()
assert (normal.pays, normal.mails) == (1, 1)
again = Run(keys=False).start('3 想', keep=False).start(keep=False)
assert again.pays == 2 and again.mails == 1
replay = Run(keys=False).start('3 想'); LOG4 = replay.logtext(); replay.start()
assert replay.pays == 1 and LOG4.count('\n') == 4
# 半截的最后一行：写到一半断电，重启照样能读
half = Run(keys=False).start('3 想'); open(half.log, 'a').write('{"name": "3 模'); half.start()
assert half.pays == 1 and half.logtext() == replay.logtext()
nonote = Run(keys=False).start('3 想', log_notes=False).start(log_notes=False, pick=1)
assert nonote.svc.ledger[0]['hotel'] == '南风酒店' and nonote.svc.outbox == ['我住北桥酒店']
hole = Run(keys=False).start('2 后').start()
assert hole.pays == 2
key = Run(keys=True).start('2 后').start()
assert key.pays == 1
mismatch = Run(keys=True).start('2 后', log_notes=False).start(log_notes=False, pick=1)
assert mismatch.pays == 1 and '内容却不一样' in mismatch.text(1)
trap = Run(keys=True, lose_first_reply=True).start()
assert trap.pays == 2
trap_ok = Run(keys=True, lose_first_reply=True).start(tries=3)
assert trap_ok.pays == 1
race = Run(keys=False, hold_first=True).start('2 途中', check_first=['pay_deposit']).start(check_first=['pay_deposit'])
race.svc.landed.wait(5); assert race.pays == 2, race.out
seen = Run(keys=False).start('2 后', check_first=['pay_deposit']).start(check_first=['pay_deposit'])
assert seen.pays == 1
mail_gap = Run(keys=True).start('3 缝', mark_first=['send_email']).start(mark_first=['send_email'])
assert mail_gap.mails == 0
mail_after = Run(keys=True).start('3 后', mark_first=['send_email']).start(mark_first=['send_email'])
assert mail_after.mails == 1
mail_dup = Run(keys=True).start('3 后').start()
assert mail_dup.mails == 2
wait = Run(keys=True).start(need_ok=['pay_deposit']); WAIT_LOG = wait.logtext()
OK_LINE = json.dumps({'name': '2 批准', 'value': '同意'}, ensure_ascii=False)
open(wait.log, 'a').write(OK_LINE + '\n'); wait.start(need_ok=['pay_deposit'], pick=1)      # 第二天模型就算改了主意，也还是南风
assert wait.pays == 1 and wait.svc.ledger[0]['hotel'] == '南风酒店'

no = Run(keys=True).start(need_ok=['pay_deposit'])
open(no.log, 'a').write(json.dumps({'name': '2 批准', 'value': '不同意'}, ensure_ascii=False) + '\n'); no.start(need_ok=['pay_deposit'])
assert no.pays == 0 and no.mails == 0

# 6 个断点 × 几种做法，全部由真进程跑出来，再和 core.js 对账
POINTS = ['1 前', '1 后', '2 前', '2 后', '3 前', '3 后']
def grid(svc, **cfg):
    g = {}
    for p in POINTS:
        r = Run(**svc).start(p, **cfg).start(**cfg); g[p] = [r.pays, r.mails]
    return g
GRID = {'restart': grid(dict(keys=False), keep=False), 'log': grid(dict(keys=False)), 'key': grid(dict(keys=True)),
        'allkeys': grid(dict(keys=True, mail_keys=True)), 'mark': grid(dict(keys=True), mark_first=['send_email'])}
GRID['mark']['3 缝'] = [mail_gap.pays, mail_gap.mails]
CORE = json.loads(subprocess.run(['node', str(HERE / 'core_check.mjs')], capture_output=True, text=True, check=True).stdout)
assert CORE == GRID, (CORE, GRID)
bad = {k: sum(v[p][0] != 1 for p in POINTS) for k, v in GRID.items()}
# 时间线最右边的「答」：断在写最后回答的时候
ANS = {k: Run(**svc).start('4 想', **cfg).start(**cfg).pays for k, svc, cfg in (('restart', dict(keys=False), dict(keep=False)), ('log', dict(keys=False), {}), ('key', dict(keys=True), {}))}
assert ANS == {'restart': 2, 'log': 1, 'key': 1}, ANS
assert (bad['restart'], bad['log'], bad['key']) == (3, 1, 0)

# 编号怎么取：两道题
def quiz(mode):
    a = Run('trip-7', keys=True).start('2 后', key=mode).start(key=mode).pays            # 断电后重发
    b = Run('trip-7', keys=True).start(key=mode); svc = b.svc
    c = Run('trip-8', keys=True); c.svc = svc; c.start(key=mode)                          # 另一位同事，同一家、同样的钱
    return a, len(svc.ledger)
QUIZ = {m: quiz(m) for m in ('random', 'hash', 'step')}
assert QUIZ == {'random': (2, 2), 'hash': (1, 1), 'step': (1, 2)}, QUIZ

# ———— 换算规模（示意） ————
NT, Q = 10_000, 0.01
CUTS = NT * Q
W = {'restart': TOTAL - SEND[1], 'log': CALL, 'key': 0.0}
DUP = {k: CUTS * w / TOTAL for k, w in W.items()}
W3 = 1.8; T3 = N_STEP * (THINK + W3) - 2 * (W3 - CALL) + LAST           # 只有付款变慢：T = 6 + 1.2
DUP3 = CUTS * W3 / T3
assert round(DUP['restart'] * DEPOSIT) == 24000 and round(DUP['log'] * DEPOSIT) == 4800      # 正文里写成 24{,}000

# ———— 文章里贴的代码：从真正运行的文件里截 ————
def block(fname, name):
    out, on, depth = [], False, 0
    for ln in (HERE / fname).read_text().split('\n'):
        t = ln.strip()
        if t == f'# >>> {name}': on = True; depth = 0; continue
        if on and t.startswith('# >>>'): depth += 1; continue
        if on and t == '# <<<':
            if depth == 0: break
            depth -= 1; continue
        if on and depth == 0 and not ln.endswith('# 模拟'): out.append(ln)
    pad = min(len(l) - len(l.lstrip()) for l in out if l.strip())
    return '\n'.join(l[pad:] for l in out)
def gate():
    s = (HERE / 'engine.py').read_text(); return '\n'.join(l[8:] for l in s.split('# >>> gate\n')[1].split('        # <<<')[0].rstrip('\n').split('\n'))

CUTMARK = '（断电）'
def lines(run, k, cut_note=None):
    ls = list(run.out[k][0])
    if run.out[k][1]: ls.append(cut_note or CUTMARK)
    return '\n'.join(ls)
def both(run, note=None, t2='—— 重启 ——'): return lines(run, 0, note) + f'\n{t2}\n' + lines(run, 1)
money = lambda v: f'{v:,.0f}'
g1 = lambda v: f'{v:g}'
def row(p, *ks): return ' | '.join(' | '.join(f'<b>{v}</b>' if v != 1 else str(v) for v in GRID[k][p]) for k in ks)
WHERE = {'1 前': '① 查酒店，请求发出前', '1 后': '① 请求发出后', '2 前': '② 付定金，请求发出前', '2 后': '② 请求发出后', '3 前': '③ 发邮件，请求发出前', '3 后': '③ 请求发出后'}
N = {
    'think': g1(THINK), 'call': g1(CALL), 'last': g1(LAST), 'total': g1(TOTAL), 'dep': str(DEPOSIT), 'dep2': str(2 * DEPOSIT),
    'send2': f'{SEND[1]:.1f}', 'done2': f'{DONE[1]:.1f}', 'cut': f'{CUT_T:.1f}',
    'o_normal': lines(normal, 0), 'log4': re.sub(r'\[\{.*\}\]', '[…]', LOG4.strip()), 'o_replay': lines(replay, 1), 'o_nonote': lines(nonote, 1),
    
    'o_trap': lines(trap, 0), 
    'o_race': both(race, '（付款请求刚送出去，断电）'), 'o_wait1': lines(wait, 0), 'o_wait2': lines(wait, 1), 'okline': OK_LINE,
    'code_once': block('engine.py', 'once'), 'code_loop': block('engine.py', 'loop'), 'code_gate': gate(), 'code_pay': block('service.py', 'pay'),
    'tab_restart': '\n'.join(f'| {WHERE[p]} | {row(p, "restart")} |' for p in POINTS),
    **{f'q_{m}': ' | '.join(str(v) if v == ok else f'<b>{v}</b>' for v, ok in zip(QUIZ[m], (1, 2))) for m in QUIZ},
    'nt': f'{NT:,}', 'cuts': money(CUTS), 'd_restart': money(DUP['restart']), 'd_log': money(DUP['log']),
    'm_log': money(DUP['log'] * DEPOSIT), 'w_restart': f"{W['restart']:.1f}",
    't3': f'{T3:.1f}', 'd3': money(DUP3), 'm3': money(DUP3 * DEPOSIT),
}
N['two_mismatch'] = '\n'.join(mismatch.out[1][0][2:5])
N['gap_text'] = mail_gap.out[1][0][-1].split('  ')[-1]
N['tail_hole'] = '\n'.join(hole.out[1][0][2:4])
N['tail_key'] = '\n'.join(key.out[1][0][2:4])

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 颜色约定：蓝 = 已经记在日志里 / 从日志里取的；橙 = 重复的、出错的；绿 = 编号（幂等键）；灰与黑 = 平常做的
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def blk(x, y, w, h, label, col='fg', soft=True, size=15, rx=4, dash=None, sw=1.6, weight=None):
    """圆角块：淡底色 + 描边 + 居中的字"""
    fillc = 'line' if col in ('fg', 'muted') else col
    s = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:{f"var(--{fillc})" if soft else "none"};fill-opacity:{.35 if fillc == "line" else .16};stroke:var(--{"muted" if col == "fg" else col});stroke-width:{sw}{";stroke-dasharray:" + dash if dash else ""}"/>'
    if label: s += text(x + w / 2, y + h / 2 + size * .35, label, col, size, 'middle', weight)
    return s
def bolt(x, y1, y2): return line(x, y1, x, y2, 'warn', 2.6)
def fig(w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
X0, SX = 30, 70
X = lambda t: X0 + SX * t
NAMES = ['查', '付', '发']
def run_row(y, upto=None, cols=(None, None, None), h=34, think='模型'):
    """从 0 s 起的一次运行；upto 断电时刻；cols 给三个请求块指定颜色"""
    b = ''
    for k in range(N_STEP):
        t0 = k * (THINK + CALL)
        for a, z, lab, col in ((t0, t0 + THINK, think, 'muted'), (t0 + THINK, t0 + THINK + CALL, NAMES[k], cols[k] or 'fg')):
            if upto is not None and a >= upto: return b
            z2 = min(z, upto) if upto is not None else z
            b += blk(X(a), y, X(z2) - X(a), h, lab if z2 == z else '', col)
    t0 = N_STEP * (THINK + CALL)
    if upto is None or upto > t0: b += blk(X(t0), y, SX * LAST, h, '答', 'muted')
    return b
def axis(y, ticks):
    b = line(X(0), y, X(TOTAL), y)
    for t in ticks: b += line(X(t), y - 4, X(t), y + 4, 'muted', 1.4) + text(X(t), y + 21, f'{t:g}' + (' s' if t == ticks[-1] else ''), 'muted', 14, 'middle')
    return b

figs = {}
# 图 1：正常跑一遍；下面一排是内存里的消息
b = ''
for k, s in enumerate(['① 查酒店', '② 付定金', '③ 发邮件']):
    b += text(X(k * 1.8) + 63, 20, s, 'fg', 16, 'middle', 600)
b += run_row(32) + axis(82, [0, 1.8, 3.0, 3.6, 5.4, 6])
for i, t in enumerate([0, 1.2, 1.8, 3.0, 3.6, 4.8, 5.4, 6.0]):
    b += line(X(t), 112, X(t), 122, 'line', 1.4) + blk(X(t) - 13, 122, 26, 26, str(i + 1), 'fg')
b += text(X0 - 13, 174, '内存里的消息数组：从 1 条变到 8 条', 'muted', 15)
figs['fig1'] = fig(480, 184, '三步任务的时间线，每步模型想 1.2 秒、请求来回 0.6 秒，消息数组从 1 条变到 8 条', b,
                   '图 1　正常跑一遍，一共 6 s。看下面那排方格：每有一条新消息就多一格，它们全在内存里。')

# 图 2：4.0 s 断电，从头再来
b = text(X0, 20, '第一次', 'fg', 15, weight=600) + run_row(30, CUT_T) + bolt(X(CUT_T), 22, 72) + text(X(CUT_T) + 10, 52, '4.0 s 断电', 'warn', 15)
b += text(X0, 104, '重启以后', 'fg', 15, weight=600) + run_row(114, None, (None, 'warn', None)) + axis(164, [0, 1.8, 3.0, 3.6, 5.4, 6])
b += text(X0, 218, '付款服务的账本', 'fg', 15, weight=600)
b += blk(X0, 230, 200, 32, 'R-1　南风酒店　480 元', 'fg') + blk(X0 + 220, 230, 200, 32, 'R-2　南风酒店　480 元', 'warn')
figs['fig2'] = fig(480, 272, '第 4 秒断电后从头再来，付款做了两遍', b, '图 2　第 4.0 s 断电，从头再来。看橙色那一块：重启后第 3.0 s，又发出一次付款请求，账本上多了一笔。')

# 图 3 / 6 / 9：6 个断点把 6 s 切成几段
SEGS = [('①前', 0, 1.2, '1 前'), ('①后', 1.2, 1.8, '1 后'), ('②前', 1.8, 3.0, '2 前'), ('②后', 3.0, 3.6, '2 后'), ('③前', 3.6, 4.8, '3 前'), ('③后', 4.8, 5.4, '3 后'), ('答', 5.4, 6.0, None)]
ROWS = [('restart', '从头再来'), ('log', '每做完一步记日志'), ('key', '记日志，付款再带编号')]
def points(n, cap, no):
    b = ''.join(text((X(a) + X(z)) / 2, 18, s, 'muted', 14, 'middle') for s, a, z, _ in SEGS)
    y = 28
    for i in range(n):
        k, name = ROWS[i]
        for s, a, z, p in SEGS:
            v = GRID[k][p][0] if p else ANS[k]
            b += blk(X(a), y, X(z) - X(a), 32, f'{v} 笔' if z - a > 1 else str(v), 'warn' if v > 1 else 'fg', rx=2)
        b += text(X0, y + 52, name, 'fg', 15, weight=600)
        nb = bad[k]; b += text(X(TOTAL), y + 52, f'6 个断点里 {nb} 个付两遍', 'warn' if nb else 'muted', 15, 'end')
        y += 74
    figs[f'fig{no}'] = fig(480, y + 22, '断电的时刻和付款笔数', b + axis(y - 6, [0, 1.2, 1.8, 3.0, 3.6, 4.8, 5.4, 6]), cap)
points(1, '图 3　横轴是断电的时刻，格子里是一共付了几笔。从第 3.0 s 发出付款请求起，断在哪里都会付两遍。', 3)

# 图 4：重放
b = text(X0, 20, '第一次', 'fg', 15, weight=600) + run_row(30, CUT_T) + bolt(X(CUT_T), 22, 72) + text(X(CUT_T) + 10, 52, '断电', 'warn', 15)
LOGN = ['1 模型', '1 工具', '2 模型', '2 工具']; LT = [1.2, 1.8, 3.0, 3.6]
for i, (n_, t) in enumerate(zip(LOGN, LT)):
    cx = X0 + 42 + i * 92
    b += arrow(X(t), 66, cx, 100, 'accent', 1.8) + blk(cx - 42, 102, 84, 30, n_, 'accent')
b += text(X0 + 3 * 92 + 94, 122, '日志', 'accent', 15)
b += text(X0, 172, '重启以后', 'fg', 15, weight=600)
for i in range(4): b += blk(X0 + i * 11, 182, 9, 34, '', 'accent', rx=2)
xs = X0 + 46; ww = lambda t: SX * t
b += blk(xs, 182, ww(THINK), 34, '模型', 'muted') + blk(xs + ww(THINK), 182, ww(CALL), 34, '发', 'fg') + blk(xs + ww(THINK + CALL), 182, ww(LAST), 34, '答', 'muted')
b += text(X0, 238, '照抄 4 行', 'accent', 15) + text(xs + ww(2.4) + 10, 204, '只花 2.4 s，没有再付', 'fg', 15)
figs['fig4'] = fig(480, 248, '第一次运行往日志里写了四行，重启后先读四行再从第三步接着做', b, '图 4　蓝色是日志。第一次运行每做完一件事就落下一行；重启以后先把这 4 行照抄一遍，再从第 ③ 步真的往下做。')

# 图 5：模型的回复没记，两次挑了不同的酒店
b = text(14, 30, '第一次', 'fg', 15, weight=600)
b += blk(14, 42, 128, 48, '', 'fg') + text(78, 62, '模型：付给', 'fg', 15, 'middle') + text(78, 81, '南风酒店', 'fg', 15, 'middle') + arrow(144, 66, 172, 66, 'muted')
b += blk(174, 42, 128, 48, '', 'accent') + text(238, 62, '付了，记日志', 'accent', 15, 'middle') + text(238, 81, 'R-1　480 元', 'accent', 15, 'middle')
b += bolt(326, 38, 96) + text(338, 72, '断电', 'warn', 15)
b += text(14, 134, '重启以后', 'fg', 15, weight=600)
b += blk(14, 146, 128, 48, '', 'warn') + text(78, 166, '模型：付给', 'warn', 15, 'middle') + text(78, 185, '北桥酒店', 'warn', 15, 'middle') + arrow(144, 170, 172, 170, 'muted')
b += blk(174, 146, 128, 48, '', 'accent') + text(238, 166, '日志说付过了', 'accent', 15, 'middle') + text(238, 185, 'R-1　480 元', 'accent', 15, 'middle') + arrow(304, 170, 332, 170, 'muted')
b += blk(334, 146, 132, 48, '', 'warn') + text(400, 166, '发邮件：', 'warn', 15, 'middle') + text(400, 185, '我住北桥酒店', 'warn', 15, 'middle')
b += arrow(238, 92, 238, 143, 'accent', 1.8)
figs['fig5'] = fig(480, 206, '没记模型的回复，重启后模型换了一家酒店，钱和邮件对不上', b, '图 5　只记工具的结果，不记模型的回复。看橙色两块：重启后模型换了主意，日志却说钱已经付过，于是钱在南风，邮件写北桥。')

# 图 7：两种历史，同一份日志
def hist(y, title, sent, book, bcol):
    s = text(14, y, title, 'fg', 15, weight=600)
    s += blk(14, y + 12, 100, 32, '模型：付定金', 'accent', size=14)
    if sent: s += arrow(116, y + 28, 148, y + 28, 'fg') + blk(150, y + 12, 62, 32, '付款', 'fg', size=14) + bolt(224, y + 6, y + 50)
    else: s += bolt(126, y + 6, y + 50)
    s += text(236 if sent else 138, y + 33, '断电', 'warn', 14)
    s += text(290, y + 2, '日志最后一行', 'muted', 14) + blk(290, y + 12, 84, 32, '2 模型', 'accent', size=14)
    s += text(392, y + 2, '对方的账本', 'muted', 14) + blk(392, y + 12, 74, 32, book, bcol, size=14)
    return s
b = hist(22, '便条刚记下，请求还没发', False, '空的', 'muted') + hist(104, '第 3.3 s，请求已经发出', True, '480 元', 'fg')
b += text(14, 186, '重启以后：', 'fg', 15) + text(92, 186, '上面那种该付，下面那种不该付，可是日志一模一样', 'warn', 15)
figs['fig7'] = fig(480, 198, '没发出去和发出去了没记，日志完全相同', b, '图 7　同一份日志，两种历史。看右边两列：日志那一列上下相同，账本那一列上下不同，而程序只看得见日志。')
points(2, '图 6　加上日志，③ 前、③ 后和写回答的时候都不再重付，只剩 ② 后这一小段。', 6)

# 图 8：同一个编号来两次
XA, XB = 86, 380
b = blk(XA - 60, 6, 120, 30, '你的程序', 'fg', weight=600) + blk(XB - 60, 6, 120, 30, '付款服务', 'fg', weight=600)
b += line(XA, 36, XA, 330, 'line', 1.5, '4 4') + line(XB, 36, XB, 330, 'line', 1.5, '4 4')
b += arrow(XA + 4, 72, XB - 4, 72, 'fg') + text(233, 62, '付 480 元，编号 trip-7:2', 'ok', 15, 'middle')
b += text(XB + 12, 98, '没见过，', 'fg', 15) + text(XB + 12, 118, '扣款', 'fg', 15)
b += line(XB - 4, 132, 252, 132, 'muted', 2) + text(236, 138, '×', 'warn', 20, 'middle', 700) + text(316, 122, '回执 R-1', 'muted', 15, 'middle')
b += text(XA - 60, 152, '（断电）', 'warn', 15) + text(XA - 60, 188, '重启', 'fg', 15)
b += arrow(XA + 4, 214, XB - 4, 214, 'fg') + text(233, 204, '付 480 元，编号 trip-7:2', 'ok', 15, 'middle')
b += text(XB + 12, 240, '见过，', 'ok', 15) + text(XB + 12, 260, '不扣款', 'ok', 15)
b += arrow(XB - 4, 282, XA + 4, 282, 'fg') + text(233, 272, '还是那张回执 R-1', 'ok', 15, 'middle')
b += text(233, 322, '账本：一笔，480 元', 'fg', 15, 'middle', 600)
figs['fig8'] = fig(480, 336, '同一个编号的付款请求来两次，对方只扣一次款', b, '图 8　同一个请求发了两遍，绿色的编号一样，对方认出来是同一笔，把第一次的回执再还一次。')
points(3, '图 9　付款请求带上编号，最后一段橙色也没有了。', 9)

# 图 10：先查再做的空隙（纵轴是时间）
YT = lambda t: 62 + (t - 3.0) * 420
b = blk(150 - 60, 6, 120, 30, '你的程序', 'fg', weight=600) + blk(XB - 60, 6, 120, 30, '付款服务', 'fg', weight=600)
b += line(150, 36, 150, YT(3.63), 'line', 1.5, '4 4') + line(XB, 36, XB, YT(3.63), 'line', 1.5, '4 4')
def tick(t, s, col='muted'): return text(136, YT(t) + 5, f'{t:.1f} s　{s}', col, 14, 'end')
b += tick(3.0, '发出') + arrow(154, YT(3.0), XB - 4, YT(3.3), 'fg') + text(300, YT(3.13) - 4, '第 1 笔', 'fg', 15, 'middle')
b += tick(3.1, '断电', 'warn') + bolt(150, YT(3.1) - 12, YT(3.1) + 12)
b += tick(3.2, '重启') + arrow(154, YT(3.2), XB - 4, YT(3.225), 'accent', 1.8) + arrow(XB - 4, YT(3.235), 154, YT(3.262), 'accent', 1.8)
b += text(212, YT(3.2) - 5, '付过没有？', 'accent', 14, 'middle') + text(212, YT(3.262) + 22, '没有这笔', 'accent', 14, 'middle')
b += text(XB + 10, YT(3.3) + 5, '480 元', 'fg', 15)
b += tick(3.3, '再付') + arrow(154, YT(3.3), XB - 4, YT(3.6), 'warn') + text(300, YT(3.43) - 4, '第 2 笔', 'warn', 15, 'middle')
b += text(XB + 10, YT(3.6) + 5, '又 480 元', 'warn', 15)
figs['fig10'] = fig(480, YT(3.63) + 6, '查询的时候第一笔还在路上，于是又付了一笔', b, '图 10　从上往下是时间。看第 1 笔那根斜线：3.2 s 去查的时候它还没到，查到「没有」，再付一次，两笔都入了账。')

# 图 11：等人批准
b = text(14, 22, '傍晚', 'fg', 15, weight=600)
U = 34; x = 14
for lab, t, col in (('模型', 1.2, 'accent'), ('查', .6, 'accent'), ('模型', 1.2, 'accent')):
    wv = U * t + 14; b += blk(x, 34, wv, 34, lab, col, size=14); x += wv + 3
b += text(x + 6, 48, '便条写好了，记下，', 'fg', 14) + text(x + 6, 66, '进程退出', 'fg', 14)
b += blk(14, 94, 452, 38, '一整夜：没有程序在跑，只有硬盘上一个文件', 'muted', dash='5 5', sw=1.2)
b += text(14, 162, '第二天早上', 'fg', 15, weight=600)
x = 14
b += blk(x, 174, 116, 34, '有人点「同意」', 'fg', size=14); x += 116 + 6
b += arrow(x, 191, x + 22, 191, 'muted'); x += 26
for i in range(4): b += blk(x + i * 11, 174, 9, 34, '', 'accent', rx=2)
b += text(x + 21, 228, '照抄 4 行', 'accent', 14, 'middle'); x += 47
for lab, t, col in (('付', .6, 'fg'), ('模型', 1.2, 'muted'), ('发', .6, 'fg'), ('答', .6, 'muted')):
    wv = U * t + 14; b += blk(x, 174, wv, 34, lab, col, size=14); x += wv + 3
figs['fig11'] = fig(480, 238, '停下来等人批准时进程退出，第二天重放日志后接着付款', b, '图 11　等人的时候不用开着程序。第二天照抄的 4 行里，前 3 行是昨天写的，最后一行是「同意」。')

# 图 12：三类工具
b = blk(120, 6, 240, 36, '多做一遍，有没有后果？', 'fg', weight=600)
b += arrow(170, 44, 92, 84, 'muted') + text(108, 60, '没有', 'muted', 14, 'end') + arrow(310, 44, 336, 84, 'muted') + text(334, 66, '有', 'muted', 14)
b += blk(8, 86, 168, 52, '', 'fg') + text(92, 107, '第一类', 'fg', 15, 'middle', 600) + text(92, 127, '直接再做一遍', 'fg', 15, 'middle')
b += blk(226, 86, 220, 36, '对方认不认编号？', 'fg', weight=600)
b += arrow(276, 124, 236, 164, 'muted') + text(248, 142, '认', 'muted', 14, 'end') + arrow(376, 124, 384, 164, 'muted') + text(388, 146, '不认', 'muted', 14)
b += blk(140, 166, 160, 52, '', 'ok') + text(220, 187, '第二类', 'ok', 15, 'middle', 600) + text(220, 207, '带同一个编号重发', 'ok', 15, 'middle')
b += blk(316, 166, 150, 72, '', 'warn') + text(391, 187, '第三类', 'warn', 15, 'middle', 600) + text(391, 207, '能查就先查；', 'warn', 15, 'middle') + text(391, 227, '查不了，选一边', 'warn', 15, 'middle')
figs['fig12'] = fig(480, 246, '按能不能重复做给工具分三类', b, '图 12　重启以后，碰到「便条有、结果没有」的一步，按这张图决定怎么办。')

out = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in N.items(): out = out.replace('{{n:' + k + '}}', v)
for k, v in figs.items(): out = out.replace('{{' + k + '}}', v)
left = re.findall(r'\{\{[^}]*\}\}', out)
assert not left, left
(ROOT / 'src/content/blog/durable-agent.md').write_text(out, encoding='utf-8')
TOY = {'grid': GRID, 'quiz': QUIZ, 'dup': DUP, 'total': TOTAL, 'send': SEND, 'done': DONE, 'dup3': DUP3}
(HERE / 'toy.json').write_text(json.dumps(TOY, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
lab = ROOT / 'public/labs/durable-agent/index.html'
if lab.exists():
    s = lab.read_text(encoding='utf-8')
    s = re.sub(r'/\*CORE\*/.*?/\*END CORE\*/', lambda m: '/*CORE*/\n' + (HERE / 'core.js').read_text() + '/*END CORE*/', s, flags=re.S)
    lab.write_text(s, encoding='utf-8')
print('ok', {k: bad[k] for k in bad}, QUIZ, {k: round(v, 2) for k, v in DUP.items()}, 'figs', len(figs))
