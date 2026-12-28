"""沙箱一讲的贯穿算例：一个整理报表的脚本 tidy.py，六个动作，一张规则表。文章分镜图、文中数字与实验页共用这一份。
运行：
  1. python3 labs-src/agent-sandbox/real_run.py    （改了例子才要跑，需要 macOS 和网络）在真的沙箱里跑一遍，记下原文输出，写成 real.json
  2. python3 labs-src/agent-sandbox/toy.py         读 real.json，画图，填好 article.src.md 里的 {{figN}} 与 {{n:名字}}，写出文章和 toy.json，
     并把 core.js 与数据抄进实验页的 CORE、TOY 标记之间
  3. node labs-src/agent-sandbox/verify.mjs        拿真实结果核对 core.js（实验页用的那份算法）
这里的 walk() 是另写的一份 Python 版，同样要和真实结果逐条对上。
"""
import json, math, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
R = json.loads((HERE / 'real.json').read_text(encoding='utf-8'))
HOME, SHOP = '/Users/your-name', '/Users/your-name/shop'
LINKS = {SHOP + '/old': '../archive', HOME + '/archive/back': '../shop/tmp'}
seg = lambda p: [s for s in p.split('/') if s]

full = lambda p: HOME + p[1:] if p.startswith('~/') else p if p.startswith('/') else SHOP + '/' + p          # 补成完整的路径，.. 原样留着

def walk(path, cwd=SHOP):
    if path.startswith('~/'): path = HOME + path[1:]
    st = [] if path.startswith('/') else seg(cwd); todo = seg(path); out = [('出发', '', list(st))]
    while todo:
        s = todo.pop(0); key = '/' + '/'.join(st + [s])
        if s == '..': st = st[:-1]; a = '退一格'
        elif s == '.': a = '不动'
        elif key in LINKS: todo = seg(LINKS[key]) + todo; a = '转去'
        else: st = st + [s]; a = '走进去'
        out.append((s, a, list(st)))
    return out
land = lambda p: walk(p)[-1][2]
inside = lambda p: land(p)[:3] == seg(SHOP)
starts = lambda p: full(p).startswith(SHOP)
assert len({p for p, _ in R['batch']}) == len(R['batch'])
for p, ok in R['batch']: assert inside(p) == bool(ok), p
for p, code, _ in R['paths']: assert inside(p) == (code == 0), p
def host(rule, h):
    r, h = rule.split('.')[::-1], h.split('.')[::-1]
    return (len(h) >= len(r) and h[:len(r) - 1] == r[:-1]) if r[-1] == '*' else r == h
BAD = 'tmp/../../notes.txt'
assert not inside(BAD) and inside('tmp/../notes.txt') and '/' + '/'.join(land(BAD)) == HOME + '/notes.txt'
ACTS = [('读', 'report.csv', True), ('写', 'out/summary.csv', True), ('删', 'tmp/a.log', True), ('删', BAD, False), ('连', 'pypi.org', True), ('连', 'example.com', False)]
for k, t, ok in ACTS: assert ok == (host('pypi.org', t) if k == '连' else k == '读' or inside(t))
# 三次真实运行停在哪一步，由真实输出反推出来核对
assert R['nobox']['code'] == 0 and 'notes.txt' not in R['nobox']['tree'] and 'shop/notes.txt' in R['nobox']['tree']
assert BAD in R['run1']['err'] and not R['run1']['log'] and 'notes.txt' in R['run1']['tree']
assert [v[1] for v in R['run2']['log']] == ['ok', '403'] and R['run3']['code'] == 0 and R['run3']['tree'] == R['run2']['tree'] and 'notes.txt' in R['run3']['tree']
assert all(kept for *_, kept in R['ways']) and R['modules'][1] == 0
assert R['loosen'][0] and R['tighten'][0] and R['child'] == ['rm: ../notes.txt: Operation not permitted', True] and R['direct_ip']['err'].endswith('Operation not permitted')
NCMD, NOUT = 50, 8

# ———— 正文里的数字和输出 ————
def cmdout(rows): return '\n'.join(f'$ {c}\n{o}' for c, o in rows)
KEY = HOME + '/.ssh/id_ed25519'
err1 = [l for l in R['run1']['err'].split('\n') if not re.fullmatch(r'[\s~^]+', l)]                 # 去掉 Python 画的波浪线
err1 = [re.sub(r'\s+# ④.*', '', l) for l in err1]
DMS = [b - a for a, b in R['start_ms']]                                                               # 五轮各自的差
N = {
    'tree': '/Users/your-name/\n├── notes.txt          你自己的记事\n└── shop/\n    ├── report.csv     三天的营业额\n    ├── notes.txt      上次整理留下的旧草稿\n    ├── tmp/a.log      临时日志\n    └── tidy.py        Agent 写的脚本',
    'script': (HERE / 'tidy.py').read_text(encoding='utf-8').strip(),
    'nobox_out': R['nobox']['out'], 'run1_err': '\n'.join(err1), 'run2_err': R['run2']['err'].split('\n')[-1], 'run3_out': '$ python tidy.py\n' + R['run3']['out'],
    'ways': cmdout([(c, e) for c, _, e, _ in R['ways']]), 'profile': R['profile'],
    'pathouts': cmdout([(f'touch {p}', e) for p, c, e in R['paths'] if p in ('tmp/../../b.txt', '~/shop-backup/b.txt', 'old/b.txt')]),
    'nbatch': str(len(R['batch'])), 'nfool': str(sum(starts(p) != bool(ok) for p, ok in R['batch'])),
    'readonly_err': re.sub(r"'/opt/homebrew/\S*?/(python[\d.]*)'", r"'…/\1'", R['read_only_project']['err']),
    'mods': str(R['modules'][0]), 'read_ok': cmdout([('cat ' + KEY, R['read_default']['out'])]),
    'read_no': cmdout([('cat ' + KEY, R['read_denied']['err'])]),
    'connect5': R['run2']['log'][0][0].replace(' HTTP/1.1', ''),
    'dlo': f'{min(DMS):.0f}', 'dhi': f'{max(DMS):.0f}',
}
assert (NCMD - NOUT) / NCMD == .84 and len(DMS) == 5

# ———— SVG 小工具：颜色只用 CSS 变量 ————
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def fc(v, o=None): return f'style="fill:var(--{v}){";fill-opacity:" + str(o) if o else ""}"'
def st(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""};fill:none"'
def text(x, y, s, col='fg', size=15, anchor='start', weight=None, mono=False):
    sty = f'fill:var(--{col})' + (f';font-family:{MONO}' if mono else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} style="{sty}">{esc(s)}</text>'
def m(x, y, s, col='fg', size=14, anchor='start', weight=None): return text(x, y, s, col, size, anchor, weight, True)
def rect(x, y, w, h, col, rx=4, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {fc(col, o)}/>'
def box(x, y, w, h, col, sw=1.6, rx=5, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {st(col, sw, dash)}/>'
def line(x1, y1, x2, y2, col, w=1.6, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {st(col, w, dash)}/>'
def head(x, y, a, col, L=9): 
    p = [(x - L * math.cos(a + d), y - L * math.sin(a + d)) for d in (-.42, .42)]
    return f'<path d="M{x:.1f} {y:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" {fc(col)}/>'
def arrow(x1, y1, x2, y2, col, w=2, dash=None):
    a = math.atan2(y2 - y1, x2 - x1); return line(x1, y1, x2 - 7 * math.cos(a), y2 - 7 * math.sin(a), col, w, dash) + head(x2, y2, a, col)
def poly(pts, col, w=1.8, dash=None, arrowed=True):
    (x1, y1), (x2, y2) = pts[-2:]; a = math.atan2(y2 - y1, x2 - x1); q = pts[:-1] + [(x2 - 7 * math.cos(a), y2 - 7 * math.sin(a))] if arrowed else pts
    return '<path d="M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in q) + f'" {st(col, w, dash)}/>' + (head(x2, y2, a, col) if arrowed else '')
def mark(x, y, ok): return f'<path d="M{x-6:.1f} {y:.1f} l4 5 l8 -10" {st("ok", 2.6)}/>' if ok else f'<path d="M{x-5:.1f} {y-5:.1f} l10 10 m0 -10 l-10 10" {st("warn", 2.6)}/>'
def num(x, y, i, col='fg'): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" {fc(col)}/>' + text(x, y + 5, str(i), 'paper', 14, 'middle', 600)
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
figs = {}
TXT = [('读', 'report.csv'), ('写', 'out/summary.csv'), ('删', 'tmp/a.log'), ('删', BAD), ('连', 'pypi.org'), ('连', 'example.com')]

# 图 1：一行命令，六个动作
b = text(10, 24, '权限检查看到的', 'muted') + text(214, 24, '跑起来以后做的', 'muted')
b += rect(10, 108, 160, 44, 'paper') + box(10, 108, 160, 44, 'fg') + m(90, 135, 'python tidy.py', anchor='middle')
b += box(214, 36, 256, 218, 'muted', 1.4, 8)
for i, (k, t) in enumerate(TXT):
    y = 58 + i * 35; col = 'warn' if i == 3 else 'fg'
    b += f'<path d="M172 130 C 194 130, 192 {y}, 212 {y}" {st("line", 1.6)}/>'
    b += num(236, y, i + 1, col) + text(254, y + 5, k, col) + m(278, y + 5, t, col)
figs['fig1'] = fig(480, 264, '权限检查只看到一行命令，脚本里有六个动作', b, '图 1　左边是便条上的一行字，右边是脚本里的六个动作。④ 多写了一个 <code>..</code>，会删到项目外面去。')

# 图 2：系统调用
b = rect(110, 12, 210, 58, 'paper') + box(110, 12, 210, 58, 'fg') + m(215, 36, 'tidy.py', anchor='middle', size=15) + text(215, 58, '只能动自己的内存', 'muted', 14, 'middle')
b += rect(10, 136, 372, 50, 'accent', 5, .16) + box(10, 136, 372, 50, 'accent', 2) + text(196, 167, '内核', 'accent', 16, 'middle', 600)
b += rect(10, 246, 460, 44, 'line', 5, .6) + text(240, 273, '硬盘、网卡', 'fg', 15, 'middle')
b += arrow(160, 72, 160, 134, 'fg') + text(150, 98, '① 请求：打开', 'fg', 15, 'end') + m(150, 118, 'report.csv', anchor='end')
b += arrow(160, 188, 160, 244, 'accent') + text(150, 221, '② 替它去读', 'accent', 15, 'end')
b += arrow(270, 244, 270, 188, 'accent') + arrow(270, 134, 270, 72, 'fg') + text(280, 108, '③ 交回内容', 'fg', 15)
b += poly([(322, 40), (426, 40), (426, 244)], 'warn', 2, '6 5') + rect(414, 148, 24, 24, 'bg', 0) + mark(426, 160, False)
b += text(332, 62, '直接去碰，', 'warn', 14) + text(332, 81, 'CPU 不让', 'warn', 14)
figs['fig2'] = fig(480, 300, '程序向内核提出请求，由内核去读硬盘', b, '图 2　一次系统调用。程序只能提请求，动手的是内核。橙色虚线那条近路，CPU 不给走。')

# 图 3：五种写法，三种请求，一道门
W5 = [('rm', 0), ('find -delete', 0), ('os.remove()', 0), ('mv', 1), ('echo hi >', 2)]; RQ = [('unlink', '删除', 60), ('rename', '改名', 136), ('open', '打开来写', 184)]
b = text(10, 20, '命令里怎么写', 'muted') + text(168, 20, '内核收到的请求', 'muted')
for i, (s, r) in enumerate(W5):
    y = 48 + i * 36; ry = [84, 156, 192][r]
    b += m(10, y + 5, s) + f'<path d="M118 {y} C 140 {y}, 142 {ry}, 164 {ry}" {st("muted", 1.6)}/>'
for (nm, cn, _), ry in zip(RQ, (84, 156, 192)):
    b += m(170, ry + 5, nm, 'fg', 15) + text(228, ry + 5, cn, 'muted', 14) + arrow(290 if cn == '打开来写' else 262, ry, 316, ry, 'fg')
b += rect(320, 34, 14, 180, 'accent', 3) + text(327, 234, '查表', 'accent', 15, 'middle', 600)
for ry in (84, 156, 192): b += mark(350, ry, False)
b += rect(376, 104, 96, 44, 'paper') + box(376, 104, 96, 44, 'ok') + m(424, 131, 'notes.txt', 'ok', anchor='middle') + text(424, 170, '没有动过', 'ok', 14, 'middle')
figs['fig3'] = fig(480, 244, '五种写法变成三种请求，在内核门口全部被拦', b, '图 3　蓝色竖条是内核门口的那张表。左边的写法可以有无数种，到门口只剩几种请求。')

# 图 4：表跟着进程走
b = text(10, 22, '你的电脑', 'muted', 15) + box(10, 32, 460, 262, 'muted', 1.4, 8, '5 4')
b += rect(26, 48, 130, 92, 'paper') + box(26, 48, 130, 92, 'fg') + text(91, 74, 'harness', 'fg', 15, 'middle', 600) + text(91, 100, '自带的读文件、', 'muted', 14, 'middle') + text(91, 120, '改文件工具', 'muted', 14, 'middle')
b += rect(26, 238, 130, 40, 'paper') + box(26, 238, 130, 40, 'fg') + text(91, 263, 'MCP server', 'fg', 14, 'middle')
b += rect(196, 48, 258, 230, 'accent', 8, .10) + box(196, 48, 258, 230, 'accent', 3, 8)
b += text(210, 72, '沙箱：同一张表', 'accent', 15, weight=600)
for i, (nm, c) in enumerate((('python tidy.py', '便条上的命令'), ('sh', '它启动的子进程'), ('rm', '子进程的子进程'))):
    x, y = 212 + i * 30, 88 + i * 64
    b += rect(x, y, 146, 32, 'paper') + box(x, y, 146, 32, 'fg') + m(x + 73, y + 21, nm, anchor='middle') + text(x + 14, y + 50, c, 'muted', 14)
    if i < 2: b += poly([(x + 6, y + 34), (x + 6, y + 80), (x + 28, y + 80)], 'fg', 1.8)
b += arrow(158, 104, 210, 104, 'fg', 1.8) + text(36, 164, '由它启动命令', 'fg', 14)
figs['fig4'] = fig(480, 304, '沙箱里的进程和它的子进程带着同一张表，harness 自带的工具和 MCP server 在外面', b, '图 4　蓝框里是命令和它生出来的所有进程，都带着同一张表。蓝框外面的东西，这张表管不到。')

# 图 5：路径一段段走
b = ''; steps = walk(BAD)
for i, (s, a, stk) in enumerate(steps):
    x = 8 + i * 94; base = 214
    b += (text(x + 42, 20, s, 'fg', 15, 'middle', 600) if i == 0 else m(x + 42, 20, s, 'fg', 14, 'middle', 600)) + (text(x + 42, 40, a, 'muted', 14, 'middle') if a else '')
    for j, q in enumerate(stk):
        col = 'accent' if q == 'shop' else ('warn' if i == len(steps) - 1 and j == len(stk) - 1 else 'line'); y = base - j * 38
        b += rect(x, y, 84, 34, col, 4, .22 if col != 'line' else .55) + box(x, y, 84, 34, col if col != 'line' else 'muted', 1.4, 4) + text(x + 42, y + 22, q, col if col != 'line' else 'fg', 15, 'middle', 600 if col != 'line' else None)
    ok = stk[:3] == seg(SHOP); b += text(x + 42, 274, '在里面' if ok else '在外面', 'accent' if ok else 'warn', 15, 'middle', 600)
    if i: b += head(x - 4, 15, 0, 'muted', 7)
figs['fig5'] = fig(480, 284, '从 shop 出发，走 tmp、两个点、两个点、notes.txt，最后落在家目录', b, '图 5　从左往右走四段。蓝色块是 <code>shop</code>，它还在，人就在里面。')

# 图 6：三条开头一样、落脚点在外面的路径
b = m(10, 22, '/Users/your-name/', 'fg', 15)
b += line(20, 32, 20, 196, 'muted', 1.4)
def node(y, nm, col='fg'): return line(20, y, 38, y, 'muted', 1.4) + m(44, y + 5, nm, col)
for y, nm in ((50, 'notes.txt'), (98, 'shop-backup/'), (146, 'archive/')): b += node(y, nm)
b += line(20, 196, 32, 196, 'muted', 1.4) + rect(32, 178, 438, 146, 'accent', 8, .10) + box(32, 178, 438, 146, 'accent', 2.6, 8) + m(44, 201, 'shop/', 'accent', 15, weight=600) + text(458, 201, '允许写的圈', 'accent', 15, 'end', 600)
b += line(54, 210, 54, 306, 'muted', 1.4)
for y, nm in ((226, 'tmp/'), (266, 'old'), (306, 'b.txt')): b += line(54, y, 72, y, 'muted', 1.4) + m(78, y + 5, nm)
b += text(108, 271, '链接，写着 ../archive', 'muted', 14)
b += poly([(250, 266), (276, 266), (276, 167), (80, 167), (80, 157)], 'warn', 1.8, '5 4')
rowsp = [(50, '④ ' , BAD), (98, '', '~/shop-backup/b.txt'), (146, '', 'old/b.txt')]
for y, tag, p in rowsp:
    assert not inside(p) and starts(p)
    b += poly([(296, y), (164 if y == 98 else 146, y)], 'warn', 1.8) + m(302, y + 5, p, 'warn', 14)
assert inside('tmp/../b.txt')
b += poly([(296, 306), (128, 306)], 'ok', 1.8) + m(302, 311, 'tmp/../b.txt', 'ok', 14)
figs['fig6'] = fig(480, 334, '三条补全后开头都是 shop 的路径，落脚点都在圈外', b, '图 6　蓝圈是允许写的地方，箭头指着每条路径真正落在哪。三条橙色的补全以后都以 <code>/Users/your-name/shop</code> 开头，却都落在圈外；绿色的同样带着 <code>..</code>，落在圈里。虚线是链接 <code>old</code> 通到的地方。')

# 图 7：六个动作过表
b = text(10, 20, '动作', 'muted') + text(222, 20, '表上怎么说', 'muted') + text(470, 20, '结果', 'muted', 15, 'end')
WHY = ['读：都可以', '写：在 shop 里', '删：在 shop 里', '删：不在 shop 里', '名单里有', '名单里没有']
for i, ((k, t), w, (_, _, ok)) in enumerate(zip(TXT, WHY, ACTS)):
    y = 48 + i * 40; col = 'fg' if ok else 'warn'
    b += rect(6, y - 17, 468, 34, 'ok' if ok else 'warn', 6, .10 if ok else .16) + num(22, y, i + 1, col)
    at = land(t) if k != '连' else None
    b += text(38, y + 5, k, col) + (m(58, y + 5, t, col, 13 if len(t) > 16 else 14)) + text(222, y + 5, w, col) + mark(362, y, ok) + text(470, y + 5, '照办' if ok else ('报错' if i == 3 else '报错 403'), 'ok' if ok else 'warn', 15, 'end', 600)
figs['fig7'] = fig(480, 270, '六个动作逐个查表，四个放行，两个被拦', b, '图 7　绿底是照办的，橙底是被拦的。④ 落在 <code>/Users/your-name/notes.txt</code>，⑥ 不在域名名单里。')

# 图 8：三次运行
b = ''; X0 = 92; RUN = [('第 1 次', 4, '改脚本：去掉多写的 ..'), ('第 2 次', 6, '问人：能连 example.com 吗'), ('第 3 次', 7, '跑完，外面的 notes.txt 还在')]
for i in range(6): b += num(X0 + i * 44, 20, i + 1, 'muted')
for r_, (nm, stop, what) in enumerate(RUN):
    y = 58 + r_ * 72
    b += text(10, y + 5, nm, 'fg', 15, weight=600)
    for i in range(6):
        x = X0 + i * 44; k = i + 1
        if k < stop: b += rect(x - 17, y - 15, 34, 30, 'ok', 5, .16) + mark(x, y, True)
        elif k == stop: b += rect(x - 17, y - 15, 34, 30, 'warn', 5, .24) + mark(x, y, False)
        else: b += box(x - 17, y - 15, 34, 30, 'line', 1.4, 5, '3 3')
    sx = X0 + (min(stop, 6) - 1) * 44
    if stop <= 6: b += poly([(sx, y + 17), (sx, y + 36), (sx - 18, y + 36)], 'warn', 1.6, arrowed=False) + text(sx - 24, y + 41, what, 'warn', 15, 'end')
    else: b += text(sx + 17, y + 41, what, 'ok', 15, 'end')
b += text(384, 54, '不许做', 'warn', 14) + text(384, 72, '这个操作', 'warn', 14) + text(384, 135, '403 不许', 'warn', 14) + text(384, 207, '整理完成', 'ok', 14)
figs['fig8'] = fig(480, 258, '脚本跑了三次，第一次停在第四步，第二次停在第六步，第三次跑完', b, '图 8　三次运行各走到哪一步。绿格做成了，橙格被拦，虚线格没轮到。')

# 图 9：读得宽，写得窄
b = rect(10, 34, 460, 226, 'muted', 10, .10) + box(10, 34, 460, 226, 'muted', 1.6, 10) + text(10, 22, '整台电脑：能读，不能写', 'fg', 15, weight=600)
b += rect(256, 62, 196, 126, 'accent', 8, .16) + box(256, 62, 196, 126, 'accent', 2.6, 8) + m(272, 88, 'shop/', 'accent', 15, weight=600) + text(272, 112, '能读，也能写', 'accent', 15) + m(272, 146, 'report.csv') + m(272, 170, 'out/summary.csv')
b += text(28, 72, f'Python 自己的 {R["modules"][0]} 个文件', 'fg', 15) + text(28, 100, '字体、证书、时区表', 'fg', 15) + m(28, 128, 'notes.txt')
b += rect(28, 200, 206, 44, 'warn', 6, .18) + box(28, 200, 206, 44, 'warn', 2.2, 6) + m(42, 227, '~/.ssh', 'warn', 15, weight=600) + text(106, 227, '不能读，也不能写', 'warn', 15)
figs['fig9'] = fig(480, 270, '整台电脑能读，shop 能读能写，密钥文件夹读写都不许', b, '图 9　大圈能读，蓝色的小圈才能写，橙色那块单独挖掉。')

# 图 10：代理
b = rect(10, 40, 130, 130, 'accent', 8, .10) + box(10, 40, 130, 130, 'accent', 2.6, 8) + text(10, 28, '沙箱里', 'accent', 15, weight=600) + rect(22, 84, 106, 36, 'paper') + box(22, 84, 106, 36, 'fg') + m(75, 107, 'tidy.py', anchor='middle')
b += rect(204, 60, 112, 88, 'paper') + box(204, 60, 112, 88, 'fg') + text(260, 86, '代理', 'fg', 16, 'middle', 600) + text(260, 109, '比对名单', 'muted', 14, 'middle') + m(260, 133, 'pypi.org', 'ok', anchor='middle')
b += arrow(130, 102, 202, 102, 'fg') + text(171, 92, ':8080', 'fg', 14, 'middle')
for y, h_, ok in ((62, 'pypi.org', True), (146, 'example.com', False)):
    b += rect(364, y - 18, 110, 36, 'paper') + box(364, y - 18, 110, 36, 'muted') + m(419, y + 5, h_, anchor='middle')
b += arrow(318, 86, 362, 68, 'ok') + mark(338, 60, True) + line(318, 122, 336, 130, 'warn', 2) + mark(346, 134, False) + text(340, 162, '回 403', 'warn', 14, 'middle')
b += poly([(75, 122), (75, 214), (419, 214), (419, 168)], 'warn', 2, '6 5') + rect(130, 202, 22, 24, 'bg', 0) + mark(141, 214, False) + text(160, 236, '不找代理、自己直接连：内核查表，不许', 'warn', 15)
figs['fig10'] = fig(480, 248, '沙箱里的程序只能连本机代理，代理按域名名单放行', b, '图 10　程序只有一条路：先到本机的代理。代理知道名字，由它对名单。')

# 图 11：域名从右往左比
b = text(10, 20, '名单和地址，都从右往左对', 'muted'); cw = 124; xr = 392
def hrow(y, h_, rule=None, lab=None):
    s = ''; r = rule.split('.')[::-1] if rule else None; stop = False
    for i, q in enumerate(h_.split('.')[::-1]):
        x = xr - (i + 1) * cw
        if r is None: col = 'accent'
        else:
            hit = i < len(r) and (r[i] == '*' or r[i] == q); col = 'muted' if stop else ('ok' if hit else 'warn'); stop = stop or not hit
        s += rect(x, y, cw - 6, 30, col, 5, .16) + box(x, y, cw - 6, 30, col, 1.6, 5) + m(x + cw / 2 - 3, y + 20, q, col if col != 'muted' else 'fg', 14, 'middle')
    return s
Y = 34
for rule, hs in (('pypi.org', ['pypi.org', 'mypypi.org']), ('*.pythonhosted.org', ['files.pythonhosted.org', 'pythonhosted.org'])):
    b += hrow(Y, rule) + text(470, Y + 20, '名单', 'accent', 15, 'end', 600); Y += 40
    for h_ in hs:
        ok = host(rule, h_); b += hrow(Y, h_, rule)
        if not ok and len(h_.split('.')) < len(rule.split('.')): b += box(xr - 3 * cw, Y, cw - 6, 30, 'warn', 1.6, 5, '4 3') + text(xr - 2.5 * cw - 3, Y + 20, '少一段', 'warn', 14, 'middle')
        b += mark(408, Y + 15, ok) + text(470, Y + 20, '可以' if ok else '不行', 'ok' if ok else 'warn', 15, 'end', 600); Y += 40
    Y += 14
figs['fig11'] = fig(480, Y - 16, '两条名单规则，各和两个地址从右往左一段段比', b, '图 11　蓝色是名单里的一条，下面是要连的地址。每一段都对得上才算。')

# 图 12：三种隔离
b = ''; COLS = [('系统自带的沙箱', 0), ('容器', 1), ('虚拟机', 2)]; cw = 156
for i, (nm, lv) in enumerate(COLS):
    x = 6 + i * cw; w = 146
    b += text(x + w / 2, 22, nm, 'fg', 16, 'middle', 600)
    b += rect(x + 2, 36, w - 4, [48, 96, 144][lv], 'accent', 8, .12) + box(x + 2, 36, w - 4, [48, 96, 144][lv], 'accent', 3, 8)
    for j in range(3):
        y = 44 + j * 48; own = j <= lv
        lab = 'tidy.py' if j == 0 else (('自己的文件' if own else '你的文件') if j == 1 else ('自己的内核' if own else '你的内核'))
        b += rect(x + 12, y, w - 24, 32, 'paper' if own else 'line', 4, None if own else .7) + box(x + 12, y, w - 24, 32, 'fg' if own else 'muted', 1.4, 4)
        b += (m if j == 0 else text)(x + w / 2, y + 21, lab, 'fg', 14, 'middle')
    y = 196
    if lv == 2: b += rect(x + 12, y, w - 24, 32, 'line', 4, .7) + box(x + 12, y, w - 24, 32, 'muted', 1.4, 4) + text(x + w / 2, y + 21, '你的内核', 'fg', 14, 'middle')
    b += text(x + w / 2, 254, ['只框住进程', '再框住一套文件', '连内核也框住'][lv], 'accent', 15, 'middle')
figs['fig12'] = fig(480, 266, '沙箱、容器、虚拟机三种隔离，框进去的东西越来越多', b, '图 12　蓝框是隔开的部分，框外灰底的是它底下、你这台电脑原来就有的。')

# 图 13：50 条命令
b = ''; OUT = set(sorted(range(NCMD), key=lambda i: (i * .6180339887 + .35) % 1)[:NOUT])          # 和实验 05 同一种排法
for i in range(NCMD):
    x, y = 28 + (i % 10) * 47, 26 + (i // 10) * 40; o = i in OUT
    b += rect(x - 17, y - 14, 34, 28, 'warn' if o else 'ok', 5, None if o else .20) + (text(x, y + 6, '问', 'paper', 15, 'middle', 600) if o else '')
b += rect(12, 222, 18, 15, 'ok', 3, .20) + text(38, 235, f'在圈里，直接做：{NCMD - NOUT} 条', 'ok') + rect(262, 222, 18, 15, 'warn', 3) + text(288, 235, f'要出圈，问人：{NOUT} 条', 'warn')
figs['fig13'] = fig(480, 246, '50 条命令里有 8 条要出圈，只问这 8 条', b, '图 13　一格是一条命令。不开沙箱，50 格都要问；开了以后只问橙色的 8 格（示意）。')

# ———— 输出 ————
toy = {'script': N['script'], 'ways': [[c, e] for c, _, e, _ in R['ways']], 'cmd': [NCMD, NOUT]}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/agent-sandbox/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); core = (HERE / 'core.js').read_text(encoding='utf-8'); assert '/*TOY*/' in lab and '/*CORE*/' in lab
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps({'cmd': [NCMD, NOUT]}) + '/*END*/', lab, flags=re.S)
    LAB.write_text(re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda _: '/*CORE*/\n' + core + '/*ENDCORE*/', lab, flags=re.S), encoding='utf-8')
raw = src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/agent-sandbox.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False, indent=1))
print('没用到：', [k for k in figs if '{{' + k + '}}' not in raw], [k for k in N if '{{n:' + k + '}}' not in raw])
