"""命令行一讲的贯穿算例：文章里的命令输出、分镜图与实验页共用这一份。
运行：python3 labs-src/command-line/toy.py
  → 在临时文件夹里按 world.json 摆好文件，用真的 bash 把文中每条命令跑一遍（只碰临时文件夹，不联网）
  → 画 SVG 分镜图，把 article.src.md 里的 {{figN}}、{{n:名字}}、{{out:命令}} 填好，写出 src/content/blog/command-line.md
  → 写出 toy.json，并把 world.json 与 core.js 抄进实验页的 TOY、CORE 标记之间
命令输出是 macOS 自带程序的；Linux 上个别空格和报错措辞会不同。
迷你 shell（core.js）和真的 bash 是否一致：node labs-src/command-line/verify.mjs
"""
import json, math, pathlib, re, shlex, shutil, subprocess, tempfile
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WORLD = json.loads((HERE / 'world.json').read_text(encoding='utf-8'))
FILES = WORLD['files']
HOME = '/Users/your-name'
PATH = '/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'
GREP = "grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c"
CURL = '''curl https://example.com/api/post \\
  -H 'Content-Type: application/json' \\
  -d '{"name": "小林"}\''''
LONG = f'cd ~/work && {GREP} > report.txt && rm -rf old'

# ———— 真的跑一遍：每一幕从同样的文件夹开始，同一幕里的命令在同一个 bash 里接着跑 ————
# (名字, 文章里写的命令[, 实际执行的命令])；终端里 ls 会把名字排成一行，这里用 -C 得到同样的样子
SCENES = [
    [('intro', GREP), ('cat_log', 'cat app.log')],
    [('pwd', 'pwd'), ('ls', 'ls', 'ls -C'), ('cd_old', 'cd old'), ('cat_no', 'cat todo.txt'), ('cat_up', 'cat ../todo.txt')],
    [('grep', 'grep ERROR app.log'), ('grep_c', 'grep -c ERROR app.log')],
    [('sp_bad', 'cat 我的 笔记.txt'), ('sp_rc', 'echo $?'), ('sp_ok', "cat '我的 笔记.txt'")],
    [('gq_bad', 'grep ERROR db app.log'), ('gq_ok', "grep 'ERROR db' app.log")],
    [('ls_star', 'ls *.txt', 'ls -C *.txt'), ('echo_star', 'echo *.txt'), ('echo_q', "echo '*.txt'")],
    [('rm_star', 'rm * .txt'), ('rm_star_ls', 'ls', 'ls -C')],
    [('echo_path', 'echo $PATH'), ('which', 'which grep'), ('gerp', 'gerp ERROR app.log'), ('gerp_rc', 'echo $?'), ('type_cd', 'type cd')],
    [('home', 'echo $HOME'), ('home_d', 'echo "家在 $HOME"'), ('home_s', "echo '家在 $HOME'"), ('exp', 'export API_KEY=demo-123'), ('penv', 'printenv API_KEY'), ('penv1', 'API_KEY=demo-456 printenv API_KEY'), ('penv2', 'printenv API_KEY')],
    [('note_exp', "export NOTE='我的 笔记.txt'"), ('note_bad', 'cat $NOTE'), ('note_ok', 'cat "$NOTE"'), ('noexp', 'DEMO=1; printenv DEMO')],
    [('two', 'cat todo.txt missing.txt'), ('two_o', 'cat todo.txt missing.txt > out.txt'), ('two_oc', 'cat out.txt'),
     ('two_e', 'cat todo.txt missing.txt > out.txt 2> err.txt'), ('two_ec', 'cat err.txt')],
    [('nosort', "grep ERROR app.log | cut -d' ' -f3 | uniq -c"), ('p2', "grep ERROR app.log | cut -d' ' -f3"), ('p3', "grep ERROR app.log | cut -d' ' -f3 | sort"),
     ('wcl', 'grep ERROR app.log | wc -l'), ('info', GREP.replace('ERROR', 'INFO')), ('info_rn', GREP.replace('ERROR', 'INFO') + ' | sort -rn'), ('levels', "cut -d' ' -f2 app.log | sort | uniq -c")],
    [('g0', 'grep ERROR app.log > out.txt'), ('g0_rc', 'echo $?'), ('g1', 'grep FATAL app.log'), ('g1_rc', 'echo $?'), ('orelse', 'grep FATAL app.log || echo 没有致命错误'),
     ('pf', 'grep FATAL app.log | wc -l'), ('pf_rc', 'echo $?')],
    [('semi', 'cd build ; rm -rf *'), ('semi_ls', 'ls', 'ls -C')],
    [('and', 'cd build && rm -rf *'), ('and_ls', 'ls', 'ls -C')],
    [('wc0', 'wc -c app.log'), ('trunc', 'sort app.log > app.log'), ('trunc_wc', 'wc -c app.log')],
    [('save', GREP + ' > report.txt'), ('typo', GREP.replace('uniq', 'uinq') + ' > report.txt'), ('typo_wc', 'wc -c report.txt')],
    [('curl', "printf '<%s>\\n' " + CURL)],
    [('long', LONG), ('long_cat', 'cat report.txt'), ('long_ls', 'ls', 'ls -C')],
]
LOG = {}
for scene in SCENES:
    T = pathlib.Path(tempfile.mkdtemp(prefix='cmdline-')).resolve(); H = T / 'Users/your-name'
    for f, s in FILES.items(): (H / f).parent.mkdir(parents=True, exist_ok=True); (H / f).write_text(s, encoding='utf-8')
    cwd = H / 'work'
    sc = f'[ "$PWD" = "{cwd}" ] || exit 99\nexec 2>&1\n' + ''.join(f'{c[-1]}\n__r=$?; printf "\\001$__r\\001"; (exit $__r)\n' for c in scene)
    env = {'HOME': str(H), 'PATH': PATH, 'LC_CTYPE': 'en_US.UTF-8', 'LC_COLLATE': 'C', 'PWD': str(cwd), 'COLUMNS': '200'}
    argv = ['/bin/bash', '--norc', '--noprofile', '-c', sc]
    if shutil.which('sandbox-exec'): argv = ['sandbox-exec', '-p', f'(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "{T}") (literal "/dev/null"))'] + argv
    r = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    parts = r.stdout.split('\x01'); assert len(parts) == 2 * len(scene) + 1, r
    for i, c in enumerate(scene):
        out = parts[2 * i].replace(str(H), HOME).expandtabs(8).rstrip('\n')
        out = re.sub(r'^(?:/bin/)?bash: (?:line \d+: )?', 'bash: ', out, flags=re.M)
        if c[-1].startswith('ls -C'): out = re.sub(r' {2,}', '   ', out).strip()
        LOG[c[0]] = {'cmd': c[1], 'out': out, 'code': int(parts[2 * i + 1])}
    shutil.rmtree(T)

# ———— 文中的数，逐个核对 ————
APP = FILES['work/app.log']; ROWS = APP.splitlines(); ERR = [l for l in ROWS if 'ERROR' in l]; MOD = [l.split(' ')[2] for l in ERR]
def uniq(v):
    g = []
    for x in v:
        if g and g[-1][0] == x: g[-1][1] += 1
        else: g.append([x, 1])
    return g
assert len(APP.encode()) == 91 and len(ROWS) == 6 and MOD == ['db', 'net', 'db']
assert [l.split() for l in LOG['intro']['out'].splitlines()] == [[str(n), x] for x, n in uniq(sorted(MOD))] == [['2', 'db'], ['1', 'net']]
assert [l.split() for l in LOG['nosort']['out'].splitlines()] == [[str(n), x] for x, n in uniq(MOD)] and len(uniq(MOD)) == 3
assert LOG['trunc_wc']['out'].split()[0] == '0' and LOG['typo_wc']['out'].split()[0] == '0' and LOG['typo']['code'] == 127
assert LOG['long']['code'] == 0 and 'old' not in LOG['long_ls']['out'] and 'app.log' in LOG['and_ls']['out'] and LOG['semi_ls']['out'] == ''
assert (LOG['sp_bad']['code'], LOG['gerp']['code'], LOG['g0']['code'], LOG['g1']['code'], LOG['pf']['code']) == (1, 127, 0, 1, 0)
assert LOG['noexp']['out'] == '' and LOG['noexp']['code'] == 1 and LOG['note_bad']['code'] == 1 and LOG['note_ok']['code'] == 0
assert [l.split() for l in LOG['info']['out'].splitlines()] == [['1', 'app'], ['2', 'web']] and [l.split() for l in LOG['info_rn']['out'].splitlines()] == [['2', 'web'], ['1', 'app']]
CURLW = [l[1:-1] for l in LOG['curl']['out'].splitlines()]; assert len(CURLW) == 6
N = {'curlwords': '\n'.join(f'{i}  {w}' for i, w in enumerate(CURLW)), 'bytes': str(len(APP.encode())), 'intro': GREP, 'long': LONG, 'app': APP.rstrip('\n'), 'nl': str(len(GREP))}
# 开头那 51 个字符里，shell 用掉几个、交给程序几个
GIVE = [shlex.split(c) for c in GREP.split(' | ')]; CNT = [[len(w) for w in g] for g in GIVE]; ngive = sum(map(sum, CNT)); npipe = GREP.count('|'); nquote = GREP.count("'"); nsp = GREP.count(' '); inq = sum(w.count(' ') for g in GIVE for w in g)
assert npipe + nquote + (nsp - inq) + ngive == len(GREP) and inq == 1
show = lambda w: f'`{w}`' if w == w.strip() else f'`{w.strip()}` 加一个空格'
N.update(npipe=str(npipe), nquote=str(nquote), nsp=str(nsp), nspace=str(nsp - inq), nshell=str(npipe + nquote + nsp - inq), ngive=str(ngive), gsum=' + '.join(str(sum(c)) for c in CNT),
         gives='\n'.join('| ' + '、'.join(map(show, g)) + ' | ' + (f"${' + '.join(map(str, c))} = {sum(c)}$" if len(c) > 1 else str(sum(c))) + ' |' for g, c in zip(GIVE, CNT)))

# ———— SVG 小工具：颜色只用 CSS 变量。蓝 = 命令（程序），绿 = 标准输出，橙 = 标准错误和危险，灰底 = shell 自己收走的符号 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight=\"{weight}\"" if weight else ""} {C(col)}>{esc(s)}</text>'
def mono(x, y, s, col='fg', size=14, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight=\"{weight}\"" if weight else ""} xml:space="preserve" style="fill:var(--{col});font-family:var(--mono)">{esc(s)}</text>'
def mw(s, size=14): return sum(size if ord(c) > 0x2e7f else size * 0.602 for c in s)
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42; bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def box(x, y, w, h, col='line', sw=1.6, rx=6, dash=None, fill='none'):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:{fill if fill == "none" else f"var(--{fill})"};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def fig(k, w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>图 {k}　{cap}</figcaption>\n</figure>'
def words(x, y, ws, size=14, first='accent', cols=None, num=True, h=30, gap=8):
    """一张词表：第 0 个是命令名（蓝），其余是参数。返回 (svg, 右边界, 每个框的中心)"""
    b = ''; mid = []
    for i, s in enumerate(ws):
        w = mw(s, size) + 18; c = (cols or {}).get(i, first if i == 0 else 'muted')
        b += box(x, y, w, h, c, 2 if i == 0 or c != 'muted' else 1.6) + mono(x + 9, y + h / 2 + 5, s, c if c != 'muted' else 'fg', size)
        if num: b += text(x + w / 2, y + h + 17, str(i), c, 13, 'middle')
        mid.append(x + w / 2); x += w + gap
    return b, x - gap, mid
def pill(x, y, s, size=14, h=26):
    w = mw(s, size) + 14
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="13" {C("line")}/>' + mono(x + w / 2, y + h / 2 + 5, s, 'fg', size, 'middle'), x + w
figs = {}

# 图 1：终端、shell、程序
b = text(8, 20, '终端：一个窗口', 'muted') + box(8, 32, 210, 178, 'muted', 1.8, 10)
b += ''.join(f'<circle cx="{22 + 14*i}" cy="46" r="4" {C("line")}/>' for i in range(3))
b += mono(20, 78, '$ ', 'muted') + mono(20 + mw('$ '), 78, 'grep ERROR app.log', 'fg')
for i, l in enumerate(ERR): b += mono(20, 104 + 24*i, l, 'ok')
b += mono(20, 104 + 24*3, '$', 'muted')
b += box(352, 50, 118, 44, 'accent', 2) + text(411, 78, 'shell', 'accent', 17, 'middle', 600)
b += box(352, 160, 118, 44, 'accent', 2) + mono(411, 187, 'grep', 'accent', 16, 'middle', 600)
b += arrow(222, 73, 348, 73, 'fg') + text(285, 62, '① 你打的字', 'fg', 15, 'middle')
b += arrow(411, 96, 411, 157, 'accent') + text(402, 132, '② 找到并启动', 'accent', 15, 'end')
b += arrow(348, 183, 222, 183, 'ok') + text(285, 172, '③ 结果', 'ok', 15, 'middle')
figs['fig1'] = fig(1, 480, 218, '终端窗口、shell 和 grep 三者的关系', b, '左边是窗口，右边是两个程序。shell 读懂你打的字，再去启动 <code>grep</code>；<code>grep</code> 的结果直接打在窗口里。')

# 图 2：文件夹树与两种路径
TREE = [('/', 0, None), ('Users', 1, 0), ('your-name', 2, 1), ('photos', 3, 2), ('work', 3, 2), ('app.log', 4, 4), ('old', 4, 4), ('last.log', 5, 6), ('todo.txt', 4, 4), ('我的 笔记.txt', 4, 4)]
X0, DX, Y0, DY = 24, 46, 24, 27
tx = lambda i: X0 + DX * TREE[i][1]; ty = lambda i: Y0 + DY * i
b = ''
def elbow(i, col, w, off=0):
    p = TREE[i][2]; x = tx(p) + 6 + off
    return f'<path d="M{x:.1f} {ty(p) + 9 + (0 if off == 0 else 1):.1f} V{ty(i) + off:.1f} H{tx(i) - 7:.1f}" {S_(col, w)}/>'
for i in range(1, len(TREE)): b += elbow(i, 'line', 1.6)
for i in (1, 2, 4, 5): b += elbow(i, 'accent', 2.6)
b += elbow(5, 'ok', 2.6, 5)
b += f'<rect x="{tx(4) - 5:.1f}" y="{ty(4) - 12:.1f}" width="{mw("work", 15) + 10:.1f}" height="23" rx="5" {C("accent-soft")}/>'
for i, (n, d, p) in enumerate(TREE): b += mono(tx(i), ty(i) + 5, n, 'fg', 15, weight=600 if n in ('work', 'app.log') else None)
b += text(tx(4) + 52, ty(4) + 5, '你在这里', 'fg', 15) + text(tx(2) + 96, ty(2) + 5, '也写作 ~', 'muted', 15)
b += mono(212, 24, HOME + '/work/app.log', 'accent', 14) + text(212, 46, '绝对路径：从最外层走过来', 'accent', 14)
b += mono(300, ty(5) + 5, 'app.log', 'ok', 14) + text(300, ty(5) + 26, '相对路径：从这里走', 'ok', 14)
figs['fig2'] = fig(2, 480, Y0 + DY * len(TREE) - 6, '文件夹一层套一层，同一个文件有绝对路径和相对路径两种写法', b, '蓝线从最外层的 <code>/</code> 一路走到 <code>app.log</code>，绿线从你站的地方走过去。两种写法指的是同一个文件。')

# 图 3：按空格切成词
s = 'grep ERROR app.log'; cw = 25; x0 = 15
b = ''
for i, ch in enumerate(s):
    sp = ch == ' '; b += box(x0 + i*cw, 10, cw, 28, 'line', 1.2, 0, fill='line' if sp else 'none') + mono(x0 + (i + .5)*cw, 29, '␣' if sp else ch, 'muted' if sp else 'fg', 16, 'middle')
starts = [(0, 4, 'grep', '命令名', 'accent'), (5, 5, 'ERROR', '参数', 'fg'), (11, 7, 'app.log', '参数', 'fg')]
for i, (a, n, w, kind, col) in enumerate(starts):
    m = x0 + (a + n/2) * cw; bw = mw(w, 16) + 26
    b += arrow(m, 44, m, 74, 'accent' if i == 0 else 'muted', 2) + box(m - bw/2, 80, bw, 34, 'accent' if i == 0 else 'muted', 2 if i == 0 else 1.6)
    b += mono(m, 102, w, col, 16, 'middle') + text(m, 136, f'{i}　{kind}', 'accent' if i == 0 else 'muted', 15, 'middle')
figs['fig3'] = fig(3, 480, 146, '一行 18 个字符按空格切成三个词', b, f'{len(s)} 个字符，在两个空格处切开，得到 3 个词。第 0 个是命令名，后面的是交给它的参数。')

# 图 4：引号
b = ''
for r, (raw, ws, note, col) in enumerate([('cat 我的 笔记.txt', ['cat', '我的', '笔记.txt'], 'cat 去找两个文件', 'warn'), ("cat '我的 笔记.txt'", ['cat', '我的 笔记.txt'], 'cat 去找一个文件', 'ok')]):
    y = 8 + r*92; b += mono(8, y + 20, raw, 'fg', 15) + arrow(184, y + 15, 212, y + 15, 'muted', 2)
    g, xe, _ = words(222, y, ws, 15, cols={i: col for i in range(1, len(ws))}); b += g + text(222, y + 66, note, col, 15)
figs['fig4'] = fig(4, 480, 172, '有没有引号，切出来的词不一样', b, '上：空格把文件名切成两半。下：引号里的空格不切，引号本身切完就被拿掉。')

# 图 5：通配符
b = text(8, 27, '切好的词', 'muted'); g, _, m = words(96, 8, ['ls', '*.txt'], 15, num=False, cols={1: 'warn'}); b += g
b += arrow(m[1], 44, m[1], 66, 'warn')
b += box(96, 70, 250, 112, 'line', 1.6) + text(8, 90, 'shell 去看', 'muted') + text(8, 110, '当前文件夹', 'muted')
for i, (n, ok) in enumerate([('app.log', 0), ('old', 0), ('todo.txt', 1), ('我的 笔记.txt', 1)]):
    y = 92 + i*25; b += mono(110, y, n, 'ok' if ok else 'muted', 15) + text(262, y, '对得上' if ok else '对不上', 'ok' if ok else 'muted', 14)
b += arrow(m[1], 186, m[1], 208, 'ok')
g, _, _ = words(96, 212, ['ls', 'todo.txt', '我的 笔记.txt'], 15, cols={1: 'ok', 2: 'ok'}); b += text(8, 232, 'ls 收到的', 'muted') + g
figs['fig5'] = fig(5, 480, 266, 'shell 把星号换成对得上的文件名', b, '<code>*.txt</code> 在 <code>ls</code> 启动之前就被换成了两个文件名。<code>ls</code> 从头到尾没见过星号。')

# 图 6：PATH
DIRS = PATH.split(':')
def path_row(y, name, hit):
    b = mono(8, y + 14, name, 'accent', 16, weight=600) + text(8 + mw(name, 16) + 10, y + 14, '在不在这里面？', 'muted'); x = 8
    for i, d in enumerate(DIRS):
        w = mw(d, 14) + 12; done = hit is not None and i > hit; col = 'ok' if i == hit else 'line' if done else 'muted'
        b += box(x, y + 28, w, 32, col, 2.2 if i == hit else 1.5, dash='3 4' if done else None) + mono(x + 6, y + 49, d, col if col != 'line' else 'muted', 14)
        b += text(x + w/2, y + 80, '有' if i == hit else '' if done else '没有', col, 15, 'middle', 600 if i == hit else None)
        x += w + 10
    return b
b = path_row(2, 'grep', 1) + text(212, 82, '停，后面不用看', 'ok') + path_row(108, 'gerp', None) + text(8, 218, '找完了都没有：', 'warn') + mono(116, 218, 'command not found', 'warn', 15)
figs['fig6'] = fig(6, 480, 228, 'shell 按 PATH 的顺序逐个文件夹找命令', b, '从左到右逐个文件夹问。<code>grep</code> 在第 2 个里找到就停；打错成 <code>gerp</code>，问完 5 个都没有。')

# 图 7：顺序决定用哪一个
b = ''
for r, order in enumerate([[('/usr/local/bin', '3.13'), ('/usr/bin', '3.9')], [('/usr/bin', '3.9'), ('/usr/local/bin', '3.13')]]):
    y = 8 + r*92; x = 8
    for i, (d, v) in enumerate(order):
        w = 140; b += box(x, y, w, 76, 'ok' if i == 0 else 'line', 2.2 if i == 0 else 1.5, dash=None if i == 0 else '3 4') + text(x + w/2, y + 65, '有，就用它' if i == 0 else '不用问了', 'ok' if i == 0 else 'muted', 14, 'middle') + mono(x + w/2, y + 22, d, 'ok' if i == 0 else 'muted', 14, 'middle') + mono(x + w/2, y + 44, f'python3', 'ok' if i == 0 else 'muted', 14, 'middle')
        x += w + 12
    b += arrow(x - 4, y + 38, x + 24, y + 38, 'ok') + text(x + 32, y + 43, f'用到 {order[0][1]} 版', 'ok', 16, weight=600)
figs['fig7'] = fig(7, 480, 184, '两个文件夹里都有 python3，排在左边的那个被用到', b, '文件一个没动，只是把两个文件夹的先后换了一下，同样打 <code>python3</code>，跑起来的就不是同一个（版本号是示意）。')

# 图 8：环境变量抄一份
ENVL = [f'HOME={HOME}', 'PATH=/usr/local/bin:…', 'API_KEY=demo-123']
def table(x, title, col): return box(x, 34, 202, 100, col, 2) + mono(x + 101, 24, title, col, 16, 'middle', 600) + ''.join(mono(x + 10, 62 + 28*i, l, 'warn' if i == 2 else 'fg', 14) for i, l in enumerate(ENVL))
b = table(2, 'shell', 'accent') + table(276, 'printenv', 'accent') + arrow(208, 84, 272, 84, 'fg') + text(240, 74, '抄一份', 'fg', 15, 'middle')
b += text(105, 158, '关掉窗口，这张表就没了', 'muted', 15, 'middle') + text(375, 158, '改这一份，左边不变', 'muted', 15, 'middle')
figs['fig8'] = fig(8, 480, 168, 'shell 启动程序时把环境变量表抄一份给它', b, 'shell 启动程序时，把整张表抄一份交过去。橙色那行是刚才 <code>export</code> 加进去的。')

# 图 9、10：三个口
def ports(k, tofile):
    b = box(176, 30, 112, 120, 'accent', 2.2) + mono(232, 95, 'cat', 'accent', 18, 'middle', 600)
    b += box(8, 72, 66, 36, 'muted') + text(41, 95, '键盘', 'fg', 15, 'middle') + arrow(78, 90, 172, 90, 'fg') + text(124, 80, '0 标准输入', 'fg', 14, 'middle')
    yf = 52; ys = 128
    b += arrow(292, yf, 392, yf, 'ok') + text(340, yf - 10, '1 标准输出', 'ok', 14, 'middle') + arrow(292, ys, 392, ys, 'warn') + text(340, ys - 10, '2 标准错误', 'warn', 14, 'middle')
    if tofile:
        b += box(396, 32, 76, 40, 'ok', 2.2, 3) + mono(434, 57, 'out.txt', 'ok', 14, 'middle') + box(396, 108, 76, 40, 'muted') + text(434, 133, '屏幕', 'fg', 15, 'middle')
    else: b += box(396, 32, 76, 116, 'muted') + text(434, 95, '屏幕', 'fg', 15, 'middle')
    return b
figs['fig9'] = fig(9, 480, 162, '一个程序有三个口：标准输入、标准输出、标准错误', ports(9, 0), '每个程序都有三个口。平时 1 号和 2 号都接在屏幕上，所以看不出是两个口。')
figs['fig10'] = fig(10, 480, 162, '大于号把标准输出改接到文件', ports(10, 1), '加上 <code>&gt; out.txt</code>：只有绿色的 1 号口被改接到文件，橙色的 2 号口还接在屏幕上。')

# 图 11：grep 与 cut
LH = 25
def col(x, y, rows, head, size=14): return text(x, y - 24, head, 'muted', 14) + ''.join(r if r.startswith('<') else mono(x, y + LH*i, r, 'fg', size) for i, r in enumerate(rows))
b = ''; y0 = 46
b += text(8, 20, '6 行', 'muted') + text(222, 20, '3 行', 'muted') + text(434, 20, '3 行', 'muted')
for i, l in enumerate(ROWS): b += mono(8, y0 + LH*i, l, 'ok' if l in ERR else 'muted', 14)
for i, l in enumerate(ERR):
    p = l.rsplit(' ', 1); b += mono(222, y0 + LH*(i + 1.5), p[0] + ' ', 'muted', 14) + mono(222 + mw(p[0] + ' '), y0 + LH*(i + 1.5), p[1], 'ok', 14)
    b += mono(434, y0 + LH*(i + 1.5), p[1], 'ok', 14)
ym = y0 + LH*2.5 - 5
b += arrow(144, ym, 214, ym, 'accent') + mono(179, ym - 28, 'grep', 'accent', 14, 'middle', 600) + mono(179, ym - 11, 'ERROR', 'accent', 14, 'middle')
b += arrow(356, ym, 426, ym, 'accent') + mono(391, ym - 28, 'cut', 'accent', 14, 'middle', 600) + mono(391, ym - 11, '-f3', 'accent', 14, 'middle')
figs['fig11'] = fig(11, 480, y0 + LH*5 + 12, 'grep 留下三行，cut 留下第三列', b, '前两站。绿色是留下来往右走的内容：<code>grep</code> 留下 3 行，<code>cut</code> 只留每行的第 3 段。')

# 图 12、13：sort、uniq
def stage(x, rows, cols, head): return text(x, 20, head, 'muted', 14) + ''.join(mono(x, 48 + LH*i, r, cols[i], 16) for i, r in enumerate(rows))
def names(v): return ['accent' if x == 'db' else 'ok' for x in v]
SM = sorted(MOD); U = uniq(SM); U2 = uniq(MOD)
gc = lambda v: ['ok'] * len(v)
b = stage(20, MOD, gc(MOD), '3 行') + arrow(84, 68, 164, 68, 'accent') + mono(124, 56, 'sort', 'accent', 15, 'middle', 600)
b += stage(184, SM, gc(SM), '3 行') + arrow(256, 68, 346, 68, 'accent') + mono(301, 56, 'uniq -c', 'accent', 15, 'middle', 600) + stage(372, [f'{n} {x}' for x, n in U], gc(U), f'{len(U)} 行')
b += f'<path d="M218 37 h8 v38 h-8" {S_("ok", 2)}/>'
figs['fig12'] = fig(12, 480, 112, 'sort 让相同的行挨在一起，uniq 把它们并成一行', b, '后两站。<code>sort</code> 让两个 <code>db</code> 挨在一起，<code>uniq -c</code> 才能把它们并成一行，写上 2。')
b = stage(20, MOD, gc(MOD), '3 行') + arrow(256, 68, 346, 68, 'accent') + mono(301, 56, 'uniq -c', 'accent', 15, 'middle', 600) + stage(372, [f'{n} {x}' for x, n in U2], ['warn', 'fg', 'warn'], f'{len(U2)} 行')
for i in range(2): b += f'<path d="M64 {42 + LH*i} h10 v{LH - 1} h-10" {S_("muted", 1.6)}/>' + text(84, 59 + LH*i, '不一样，不并', 'muted', 14)
figs['fig13'] = fig(13, 480, 112, '不排序时两个 db 不相邻，uniq 并不起来', b, '去掉 <code>sort</code>：<code>uniq</code> 只和上一行比，两个 <code>db</code> 中间隔着 <code>net</code>，结果 <code>db</code> 出现了两次。')

# 图 14：管道的退出码
b = ''
for i, (c1, c2, r) in enumerate([('grep FATAL app.log', 'wc -l', (1, 0))]):
    w1 = mw(c1, 15) + 22; w2 = mw(c2, 15) + 22
    b += box(8, 10, w1, 38, 'accent', 2) + mono(8 + w1/2, 34, c1, 'accent', 15, 'middle'); g, xe = pill(8 + w1 + 12, 16, '|'); b += g
    x2 = xe + 12; b += box(x2, 10, w2, 38, 'accent', 2) + mono(x2 + w2/2, 34, c2, 'accent', 15, 'middle')
    b += arrow(8 + w1/2, 52, 8 + w1/2, 78, 'warn') + text(8 + w1/2, 98, '退出码 1', 'warn', 15, 'middle') + text(8 + w1/2, 118, '（没找到）', 'warn', 15, 'middle')
    b += arrow(x2 + w2/2, 52, x2 + w2/2, 78, 'ok') + text(x2 + w2/2, 98, '退出码 0', 'ok', 15, 'middle')
    b += arrow(x2 + w2/2 + 40, 93, 372, 93, 'ok') + text(380, 98, '整条命令 0', 'ok', 16, weight=600)
figs['fig14'] = fig(14, 480, 126, '管道的退出码是最后一个程序的退出码', b, '管道里每个程序都有自己的退出码，整条命令只报最后一个。前面那个 1 被丢掉了。')

# 图 15：> 先清空
b = ''
CARDS = [('原来', ['app.log', '6 行', f'{len(APP.encode())} B'], 'ok', '① 还没按回车'), ('shell 接口', ['app.log', '0 行', '0 B'], 'warn', '② shell 接好口'), ('sort 跑', ['app.log', '0 行', '0 B'], 'warn', '③ sort 启动')]
for i, (t, ls_, c, cap) in enumerate(CARDS):
    x = 8 + i*166; b += text(x + 66, 22, cap.strip(), 'fg', 15, 'middle') + box(x, 34, 132, 92, c, 2.2, 4)
    b += mono(x + 66, 60, ls_[0], c, 15, 'middle', 600) + text(x + 66, 86, ls_[1], c, 15, 'middle') + text(x + 66, 110, ls_[2], c, 15, 'middle')
    if i < 2: b += arrow(x + 136, 80, x + 162, 80, 'muted')
b += text(8 + 166 + 66, 150, '文件先被清空', 'warn', 15, 'middle') + text(8 + 332 + 66, 150, '读到空文件，写出空', 'warn', 14, 'middle')
figs['fig15'] = fig(15, 480, 160, '大于号先把文件清空，sort 启动时已经没有内容可读', b, '<code>sort app.log &gt; app.log</code> 的三个时刻。第 ② 步发生在 <code>sort</code> 启动之前，91 B 已经没了。')

# 图 16：读一条长命令
b = ''; y = 8
SEG = [(['cd ~/work'], '换位置', 'fg', 36), (["grep ERROR app.log | cut -d' ' -f3", '| sort | uniq -c > report.txt'], '读 app.log，写 report.txt', 'ok', 60), (['rm -rf old'], '删掉整个 old', 'warn', 36)]
for i, (ls_, note, c, h) in enumerate(SEG):
    if i: g, _ = pill(8, y, '&&'); b += g + text(54, y + 18, '上一段成功才往下', 'muted', 14); y += 34
    w = max(mw(l, 14) for l in ls_) + 20; b += box(8, y, w, h, c if c != 'fg' else 'muted', 2)
    for j, l in enumerate(ls_): b += mono(18, y + 23 + 23*j, l, c if c == 'warn' else 'fg', 14)
    if i == 1: b += text(328, y + 26, '读 app.log', 'ok', 15) + text(328, y + 48, '写 report.txt', 'ok', 15)
    else: b += text(8 + w + 14, y + 23, note, c if c != 'fg' else 'muted', 15)
    y += h + 8
figs['fig16'] = fig(16, 480, y, '把一条长命令按两个与号切成三段', b, '先在 <code>&amp;&amp;</code> 处切开，得到三段。第三段和「统计报错」没有关系。')

# 图 17：一行字的完整旅程
b = ''; y = 6; DYR = 44
def row(k, name, body): return f'<circle cx="20" cy="{y + 16}" r="13" {C("line")}/>' + text(20, y + 21, str(k), 'fg', 15, 'middle', 600) + text(42, y + 21, name, 'fg', 16, weight=600) + body
g, xe, _ = words(84, y, ['sort', '*.log'], 14, num=False, cols={1: 'warn'}); p, xe = pill(xe + 14, y + 2, '> s.txt'); b += row(1, '拆', g + p + text(xe + 10, y + 21, '灰的归 shell', 'muted', 14)); y += DYR
g, xe, _ = words(84, y, ['sort', 'app.log'], 14, num=False, cols={1: 'ok'}); b += row(2, '换', g + text(xe + 14, y + 21, '星号换成文件名', 'muted', 14)); y += DYR
b += row(3, '接', text(84, y + 21, '1 号口接到', 'ok', 15) + mono(162, y + 21, 's.txt', 'ok', 15) + text(212, y + 21, '，先把它清空', 'fg', 15)); y += DYR
b += row(4, '找', mono(84, y + 21, '/usr/bin/sort', 'accent', 15) + text(212, y + 21, '，在 PATH 的第 2 个文件夹里', 'fg', 15)); y += DYR
b += row(5, '跑', text(84, y + 21, '把词表和环境变量交给它，等它结束', 'fg', 15)); y += DYR
b += row(6, '记', text(84, y + 21, '退出码 0，决定', 'fg', 15) + mono(188, y + 21, '&&', 'fg', 15) + text(214, y + 21, '后面的要不要跑', 'fg', 15)); y += DYR - 6
figs['fig17'] = fig(17, 480, y, 'shell 处理一行字的六步', b, '<code>sort *.log &gt; s.txt</code> 从按下回车到结束的六步。前四步都发生在程序启动之前。')

# ———— 输出 ————
toy = {'files': FILES, 'web': WORLD['web'], 'greeting': GREP, 'long': LONG, 'out': {k: v for k, v in LOG.items() if k in ('intro', 'nosort', 'semi', 'and')}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1), encoding='utf-8')
LAB = ROOT / 'public/labs/command-line/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); data = json.dumps({'files': FILES, 'web': WORLD['web']}, ensure_ascii=False).replace('</', '<\\/')
    core = (HERE / 'core.js').read_text(encoding='utf-8')
    assert '/*TOY*/' in lab and '/*CORE*/' in lab
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + data + '/*END*/', lab, flags=re.S)
    lab = re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda m: '/*CORE*/\n' + core + '/*ENDCORE*/', lab, flags=re.S)
    LAB.write_text(lab, encoding='utf-8')
SRC = HERE / 'article.src.md'
if SRC.exists():
    src = SRC.read_text(encoding='utf-8')
    for k in figs: assert src.count('{{' + k + '}}') == 1, k
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
    src = re.sub(r'\{\{out:([a-z0-9_+]+)\}\}', lambda m: '\n'.join('$ ' + LOG[k]['cmd'] + ('\n' + LOG[k]['out'] if LOG[k]['out'] else '') for k in m.group(1).split('+')), src)
    left = re.findall(r'\{\{[^}]*\}\}', src); assert not left, left
    (ROOT / 'src/content/blog/command-line.md').write_text(src, encoding='utf-8')
if __name__ == '__main__':
    import sys
    for k, v in LOG.items(): print(f'[{k}] $ {v["cmd"]}  → {v["code"]}\n{v["out"]}')
    if '--figs' in sys.argv: pathlib.Path(sys.argv[sys.argv.index('--figs') + 1]).write_text(json.dumps(figs, ensure_ascii=False))
