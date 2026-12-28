"""部署一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/deployment/toy.py      （要有 node：它先跑 core.cjs，得到构建、流水线、换版本的全部结果）
  → 生成 src/content/blog/deployment.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/deployment/toy.json，并把 core.cjs 与这组数抄进实验页的 /*CORE*/ 与 /*TOY*/ 两处
real.json 是 real_run.mjs 用真的进程、curl、bash、SQLite 跑出来的结果，这里只读取它。
"""
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
D = json.loads(subprocess.run(['node', str(HERE / 'core.cjs')], capture_output=True, text=True, check=True).stdout)
REAL = json.loads((HERE / 'real.json').read_text(encoding='utf-8'))
RTT = 157                                             # 合肥—洛杉矶一个来回，取自 Cloudflare 那一讲
ESB = (331, 252)                                      # esbuild 0.27.7 --bundle --minify --charset=utf8 --format=esm 打包 app.js、api.js：字节、gzip 后
KTX = (618563, 272537, 76171)                         # npm 包 katex@0.16.47 的 dist/katex.js、katex.min.js、后者用 Node 的 zlib.gzipSync 压缩

B = D['build']; one = lambda st: next(v for k, v in B[st].items() if k.endswith('.js'))
SRC2 = (B['src']['app.js']['b'], B['src']['api.js']['b'])
CHAIN = [sum(SRC2), one('merged')['b'], one('min')['b'], one('min')['gz']]
IMP = len("import { polish } from './api.js';\n"); EXP = len('export '); assert IMP + EXP == CHAIN[0] - CHAIN[1]      # 合并省下的两处
NM = D['names']; CSSNM = next(k for k in B['dist'] if k.endswith('.css'))
K = D['keys']; assert K['plain']['js'] == K['vite']['js'] and K['plain']['name'] == K['vite']['name']
assert NM['base'] == NM['note'] != NM['edit']
R = D['roll']; RR = REAL['release']; S = D['steps']
f = lambda v: f'{v:,}'
fm = lambda v: f'{v:,}'.replace(',', '{,}')
N = {
    'log_loop': REAL['listen']['log_loop'], 'curl_none': REAL['listen']['none']['text'], 'curl_lan': REAL['listen']['loop_lan']['text'],
    'b_app': str(SRC2[0]), 'b_api': str(SRC2[1]), 'b_src': str(CHAIN[0]), 'b_merged': str(CHAIN[1]), 'b_min': str(CHAIN[2]), 'b_gz': str(CHAIN[3]),
    'b_saved': str(CHAIN[0] - CHAIN[1]), 'b_imp': str(IMP), 'b_exp': str(EXP),
    'b_ratio_m': f'{CHAIN[3] / CHAIN[0] * 100:.0f}\\%', 'esb_b': str(ESB[0]), 'esb_gz': str(ESB[1]),
    'ktx_src': f(KTX[0]), 'ktx_min': f(KTX[1]), 'ktx_gz': f(KTX[2]), 'rtt': str(RTT),
    'nm_base': NM['base'], 'nm_edit': NM['edit'], 'nm_css': CSSNM, 'nm_key': K['plain']['name'], 'key_at': str(K['plain']['at'] + 1),
    'env_missing': REAL['env']['missing']['text'], 'ci_bad': REAL['ci']['bad']['text'], 'ci_code': str(REAL['ci']['bad']['code']),
    'f_stop': str(R['stop']['fail']), 'f_roll': str(R['roll']['fail']), 'f_nohealth': str(R['nohealth']['fail']), 'f_dead': str(R['dead']['fail']),
    'f_low': str(R['low']['fail']), 'f_low3': str(R['low3']['fail']), 'e_low3': str(R['low3']['end']), 'f_surge': str(R['surge1']['fail']),
    'r_stop': str(RR['stop']['fail']), 'r_roll': str(RR['roll']['fail']), 'r_nohealth': str(RR['nohealth']['fail']), 'r_dead': str(RR['dead']['fail']),
    'r_up': f"{RR['stop']['up']:.2f}", 'r_calc': f"{5 * RR['stop']['up']:.1f}",
    'secs_sum': ' + '.join(map(str, S)), 'secs': str(sum(S)), 'sql_err': REAL['sql']['rename_v2_read'],
    'type_err': "TypeError: Cannot read properties of undefined (reading 'trim')",
}
assert R['stop']['fail'] == 5 * 8 == R['nohealth']['fail'] and R['roll']['end'] == 16 and R['roll']['fail'] == R['dead']['fail'] == R['surge1']['fail'] == R['low3']['fail'] == 0
assert R['low']['fail'] == 16 and REAL['env']['edited_no_restart'] == D['key'] and REAL['env']['restarted'] == 'sk-demo-5678'
assert REAL['ci']['e_pipe']['built'] and not REAL['ci']['e_pipefail']['built'] and not REAL['ci']['e']['built']
assert round(KTX[0] / KTX[2]) == 8

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, mono=False):
    st = f'fill:var(--{col})' + (';font-family:var(--mono)' if mono else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} xml:space="preserve" style="{st}">{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,.8):.1f}" height="{h:.1f}" rx="{rx}"{f" opacity={chr(34)}{op}{chr(34)}" if op else ""} {C(col)}/>'
def box(x, y, w, h, col, sw=1.6, rx=8, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def tick(x, y, s=1): return f'<path d="M{x-7*s:.1f} {y:.1f} l{5*s:.1f} {6*s:.1f} l{10*s:.1f} {-12*s:.1f}" {S_("ok", 2.8)}/>'
def cross(x, y, s=1): return f'<path d="M{x-6*s:.1f} {y-6*s:.1f} l{12*s:.1f} {12*s:.1f} M{x+6*s:.1f} {y-6*s:.1f} l{-12*s:.1f} {12*s:.1f}" {S_("warn", 2.8)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：localhost 各指各的
b = ''
for x, who, ok in ((6, '你的电脑', True), (246, '小陈的电脑', False)):
    b += text(x + 114, 20, who, 'fg', 16, 'middle', 600) + box(x, 32, 228, 186, 'line', 1.6, 12)
    b += text(x + 114, 58, '浏览器打开', 'muted', 14, 'middle') + box(x + 34, 68, 160, 30, 'fg', 1.4, 15) + text(x + 114, 88, 'localhost:3000', 'fg', 15, 'middle')
    col = 'ok' if ok else 'warn'
    b += arrow(x + 114, 102, x + 114, 142, col)
    b += text(x + 124, 128, '自己的 3000 号', col, 14)
    if ok: b += box(x + 34, 146, 160, 54, 'accent', 2) + text(x + 114, 169, '留言板', 'accent', 16, 'middle', 600) + text(x + 114, 189, '在 3000 等着', 'accent', 14, 'middle')
    else: b += box(x + 34, 146, 160, 54, 'warn', 1.8, 8, '5 4') + text(x + 114, 178, '这里没有程序', 'warn', 15, 'middle')
figs['fig1'] = fig(480, 226, '同一个 localhost:3000，在两台电脑上打开，各自找的是自己', b, '图 1　两台电脑之间没有任何连线：同一个地址，各找各的。')

# 图 2：两扇门
b = ''
for k, listen in enumerate(('127.0.0.1', '0.0.0.0')):
    y = 30 + k * 158; both = listen == '0.0.0.0'
    b += text(100, y - 10, f'程序听 {listen}:3000', 'accent', 16, weight=600)
    b += box(96, y, 378, 116, 'line', 1.6, 12) + text(464, y + 20, '你的电脑', 'muted', 14, 'end')
    b += box(352, y + 28, 112, 76, 'accent', 2) + text(408, y + 72, '留言板', 'accent', 16, 'middle', 600)
    b += text(110, y + 45, '你自己', 'fg', 15) + text(162, y + 45, '127.0.0.1', 'fg', 15) + arrow(236, y + 40, 348, y + 40, 'ok')
    b += text(8, y + 91, '小陈', 'fg', 15) + line(44, y + 86, 96, y + 86, 'ok' if both else 'warn', 2.2)
    b += rect(92, y + 74, 8, 24, 'ok' if both else 'warn', 2) + text(110, y + 91, '192.168.1.10', 'fg', 15)
    if both: b += arrow(206, y + 86, 348, y + 86, 'ok')
    else: b += line(206, y + 86, 262, y + 86, 'warn', 2.2, '5 4') + cross(276, y + 86) + text(292, y + 91, '没人应', 'warn', 14)
figs['fig2'] = fig(480, 312, '程序只听 127.0.0.1 时小陈进不来，改听 0.0.0.0 后两条路都通', b, '图 2　上：只守着里屋的门，小陈敲朝街的门没人应。下：两扇门都守着。')

# 图 3：三种情况 × 三个人
b = ''; X = [208, 317, 426]; heads = [('你自己', ''), ('同一个', 'Wi-Fi 的人'), ('外面的人', '')]
for x, (h1, h2) in zip(X, heads): b += text(x, 32 if not h2 else 22, h1, 'fg', 15, 'middle', 600) + (text(x, 40, h2, 'fg', 15, 'middle', 600) if h2 else '')
rows = [('在你的电脑上', '听 127.0.0.1'), ('在你的电脑上', '听 0.0.0.0'), ('在服务器上', '听 0.0.0.0')]
why = {(0, 1): '那扇门没人应', (0, 2): '路由器丢掉', (1, 2): '路由器丢掉'}
for i, ((t1, t2), cells) in enumerate(zip(rows, D['who'])):
    y = 54 + i * 72
    b += text(8, y + 27, t1, 'accent' if i == 2 else 'fg', 15, weight=600) + text(8, y + 48, t2, 'muted', 14)
    for j, (x, c) in enumerate(zip(X, cells)):
        col = 'ok' if c['ok'] else 'warn'
        b += box(x - 52, y, 104, 62, col, 1.6)
        b += (tick if c['ok'] else cross)(x, y + 17, .85) + text(x, y + 39, c['url'].split(':')[0], 'fg', 14, 'middle') + text(x, y + 56, '打开了' if c['ok'] else why[(i, j)], col, 14, 'middle')
figs['fig3'] = fig(480, 274, '程序在哪、听哪个地址，决定三个人各能不能打开', b, '图 3　每一格是这个人该用的地址（端口都是 3000）和结果。每改一处，绿色多一格。')

# 图 4：字节数
b = ''; lab4 = [('写给人看的', '2 个文件'), ('合并', '1 个文件'), ('去掉注释和空白', ''), ('压缩，上路', '')]
for i, ((t1, t2), v) in enumerate(zip(lab4, CHAIN)):
    y = 10 + i * 46; w = 236 * v / CHAIN[0]
    b += text(134, y + (15 if t2 else 22), t1, 'fg', 15, 'end') + (text(134, y + 33, t2, 'muted', 14, 'end') if t2 else '')
    b += rect(146, y, w, 32, 'accent' if i == 3 else 'line') + text(146 + w + 8, y + 22, f'{v} B', 'accent' if i == 3 else 'fg', 16)
figs['fig4'] = fig(480, 192, '两个 JavaScript 文件经过合并、去空白、压缩后的字节数', b, f'图 4　app.js 和 api.js 走完三个动作，从 {CHAIN[0]} B 变成 {CHAIN[3]} B。')

# 图 5：来回次数
b = ''; T3, T2 = D['trips']['src']['n'], D['trips']['dist']['n']; assert (T3, T2) == (3, 2)
sc = 288 / (T3 * RTT); x0 = 136
for title, y, layers, col in (('分开的文件', 8, [['index.html'], ['app.js', 'style.css'], ['api.js']], 'line'), ('构建之后', 142, [['index.html'], [NM['base'], CSSNM]], 'accent')):
    b += text(8, y + 18, title, 'fg' if col == 'line' else 'accent', 15, weight=600); yy = y + 26
    for k, names in enumerate(layers):
        for nm in names:
            b += text(x0 - 8, yy + 15, nm, 'muted', 14, 'end') + rect(x0 + k * RTT * sc, yy, RTT * sc - 2, 19, col, 3); yy += 24
    n = len(layers); b += line(x0 + n * RTT * sc, y + 24, x0 + n * RTT * sc, yy, 'fg', 1.4, '4 4') + text(x0 + n * RTT * sc - 4 if n == 3 else x0 + n * RTT * sc + 8, y + 18 if n == 3 else y + 60, f'{n} 个来回，{n * RTT} ms', 'fg', 15, 'end' if n == 3 else 'start')
figs['fig5'] = fig(480, 246, '分开的文件要三个来回，合并之后两个来回', b, '图 5　每一条从发出请求画到拿到文件。api.js 要等 app.js 到了才知道要取，合并之后这一层就没有了。')

# 图 6：两种写法，同一个文件
js = K['plain']['js']; at = K['plain']['at']; key = D['key']; seg0 = js.index("headers:"); seg1 = js.index("body:")
b = ''
for x, t1, t2 in ((6, '直接写', "'Bearer ' + 'sk-demo-1234'"), (246, '写成「环境变量」', "… + import.meta.env.VITE_API_KEY")):
    b += text(x + 114, 20, t1, 'fg', 15, 'middle', 600) + box(x, 30, 228, 34, 'line', 1.5) + text(x + 114, 51, t2, 'fg', 14 if x < 10 else 13, 'middle')
b += arrow(120, 70, 170, 98, 'muted') + arrow(360, 70, 310, 98, 'muted') + text(240, 88, '构建', 'muted', 15, 'middle')
b += box(28, 102, 424, 128, 'accent', 1.8, 10) + text(42, 125, 'dist/' + K['plain']['name'], 'accent', 15, weight=600)
chunk = js[seg0:seg1]; pre = chunk[:chunk.index("'Authorization'")]; mid = chunk[chunk.index("'Authorization'"):chunk.index("'" + key)]; post = chunk[chunk.index(key) + len(key) + 1:]
b += text(42, 151, '…' + pre, 'muted', 14, mono=True) + text(42, 176, mid, 'muted', 14, mono=True)
b += rect(40, 185, 14 * 8.6 + 6, 22, 'warn', 4, .22) + text(43, 201, f"'{key}'", 'warn', 14, weight=600, mono=True) + text(43 + 14 * 8.6 + 6, 201, post[:20] + '…', 'muted', 14, mono=True)
b += arrow(240, 234, 240, 262, 'warn') + text(240, 281, '每一个访问者', 'warn', 16, 'middle', 600)
figs['fig6'] = fig(480, 290, '两种写法构建出同一个文件，密钥原样在里面，送给每一个访问者', b, '图 6　两种写法，构建出来是同一个文件。橙色的是密钥，每个访问者都会拿到。')

# 图 7：同一份代码，两张表
b = ''
for x, t, rows7 in ((6, '你的电脑', [('API_KEY', 'sk-demo-1234'), ('PORT', '3000'), ('DATABASE', 'dev.db')]), (246, '服务器', [('API_KEY', '另一把密钥'), ('PORT', '8080'), ('DATABASE', '线上的数据库')])):
    b += text(x + 114, 20, t, 'fg', 16, 'middle', 600) + box(x, 32, 228, 96, 'line', 1.6)
    for i, (k_, v) in enumerate(rows7): b += text(x + 12, 56 + i * 28, k_, 'muted', 14) + text(x + 104, 56 + i * 28, v, 'warn' if i == 0 else 'fg', 15)
    b += arrow(x + 114, 134, x + (154 if x < 10 else 74), 172, 'muted')
b += box(90, 176, 300, 62, 'accent', 2) + text(240, 201, 'server.js', 'accent', 16, 'middle', 600) + text(240, 224, 'process.env.API_KEY', 'accent', 14, 'middle', mono=True)
figs['fig7'] = fig(480, 246, '同一份 server.js，在两台机器上读到两张不同的环境变量表', b, '图 7　代码一个字不改，读到的值跟着机器走。这几行只是示意。')

# 图 8：流水线
b = ''; X8 = [128 + i * 58 for i in range(5)]
for x, s in zip(X8, ('取代码', '装依赖', '测试', '构建', '替换')): b += text(x, 22, s, 'fg', 15, 'middle', 600)
b += text(446, 22, '线上', 'fg', 15, 'middle', 600)
for i, (t, p) in enumerate(zip(('没问题', '测试没过', '网页写错', '起不来'), D['pipes'])):
    y = 36 + i * 50; b += text(8, y + 26, t, 'fg', 15)
    for j, (x, s) in enumerate(zip(X8, p['log'])):
        if j < 4: b += line(x + 21, y + 20, x + 37, y + 20, 'line', 2)
        if s['skipped']: b += box(x - 20, y + 2, 40, 36, 'line', 1.5, 6, '4 4')
        else: b += box(x - 20, y + 2, 40, 36, 'warn' if s['code'] else 'ok', 1.8, 6) + (cross if s['code'] else tick)(x, y + 20, .85)
    b += rect(418, y + 3, 56, 34, 'accent' if p['live'] else 'line', 6) + f'<text x="446" y="{y + 26}" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--{"paper" if p["live"] else "fg"})">{"v2" if p["live"] else "v1"}</text>'
figs['fig8'] = fig(480, 240, '四次推送：只有五步全过，线上才换成 v2', b, '图 8　四次推送。橙叉是出错的那一步，虚线框是没有做的。')

# 图 9–12：时间线
STN = {'old': 'v1', 'boot': 'v2 启动', 'new': 'v2', 'dead': 'v2 起不来', 'off': ''}
def timeline(r, names, t0, t1, marks, W=480, foot=None):
    x0 = 44; sx = (W - x0 - 10) / (t1 - t0); X_ = lambda t: x0 + (t - t0) * sx; o = ''
    o += text(8, 34, '请求', 'muted', 14)
    for q in r['reqs']:
        if t0 <= q['t'] < t1 - 1e-9: o += f'<line x1="{X_(q["t"] + .1):.1f}" y1="{12 if not q["ok"] else 18}" x2="{X_(q["t"] + .1):.1f}" y2="46" {S_("ok" if q["ok"] else "warn", 2.4)}/>'
    y = 62
    for nm, L in zip(names, r['lanes']):
        o += text(8, y + 25, nm, 'fg', 16, weight=600)
        for a, e, s in L:
            a, e = max(a, t0), min(e, t1)
            if e <= a: continue
            w = (e - a) * sx
            if s in ('old', 'new'): o += rect(X_(a) + .8, y, w - 1.6, 38, 'line' if s == 'old' else 'accent', 5) + f'<text x="{X_(a) + w / 2:.1f}" y="{y + 25}" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--{"fg" if s == "old" else "paper"})">{STN[s]}</text>'
            elif s != 'off': o += box(X_(a) + 1.6, y + 1, w - 3.2, 36, 'accent' if s == 'boot' else 'warn', 1.6, 5, '5 4') + text(X_(a) + w / 2, y + 25, STN[s], 'accent' if s == 'boot' else 'warn', 15, 'middle')
        y += 48
    o += line(x0, y + 2, W - 10, y + 2, 'line', 1.5)
    for t in marks: o += line(X_(t), y - 2, X_(t), y + 7, 'muted', 1.5) + text(X_(t), y + 24, f'{t} s', 'muted', 14, 'middle')
    return o, y + 32
b, h = timeline(R['stop'], [''], -2, 12, (0, 4, 8)); assert sum(not q['ok'] for q in R['stop']['reqs']) == 40
figs['fig9'] = fig(480, h, '停旧开新：v2 启动的 8 s 里 40 个请求全部失败', b, '图 9　每根竖线是一个请求。第 0 s 停掉 v1，第 8 s v2 才接上，中间的橙色竖线正好 40 根。')
b, h = timeline(R['roll'], 'AB', -2, 20, (0, 8, 16))
figs['fig10'] = fig(480, h, '两份轮流换：任何时刻都有一份在接请求', b, '图 10　A 换的时候 B 在接，B 换的时候 A 在接。竖线全是绿的。')
b, h = timeline(R['nohealth'], 'AB', -2, 12, (0, 4, 8))
figs['fig11'] = fig(480, h, '没有健康检查：两份同时在启动，8 s 里请求全部失败', b, '图 11　没有问「好了吗」，A、B 同时在启动，又空出了 8 s。')
b, h = timeline(R['dead'], 'AB', -2, 20, (0, 8, 16))
figs['fig12'] = fig(480, h, 'v2 起不来：A 一直没有通过检查，B 上的 v1 接下全部请求', b, '图 12　v2 起不来，流量一直没有切过去，访问者什么都没察觉。')

# 图 13：退回
b = text(240, 24, '访问者', 'fg', 16, 'middle', 600) + arrow(240, 32, 240, 54, 'muted') + box(160, 58, 160, 36, 'fg', 1.8) + text(240, 82, '转发器', 'fg', 16, 'middle', 600)
for x, v, t, col in ((84, 'v1', '最早的一版', 'muted'), (240, 'v2', '上一版，好的', 'accent'), (396, 'v3', '润色出错', 'warn')):
    b += box(x - 66, 154, 132, 62, col, 2 if v != 'v1' else 1.6) + text(x, 180, v, col, 18, 'middle', 600) + text(x, 203, t, col, 14, 'middle')
b += line(296, 98, 372, 144, 'warn', 2.2, '5 4') + cross(334, 121) + arrow(240, 98, 240, 150, 'ok', 2.6) + text(230, 130, '指回来', 'ok', 15, 'end')
figs['fig13'] = fig(480, 224, '退回：转发器从 v3 指回 v2', b, '图 13　退回，就是让转发器重新指向 v2。v1、v2 的文件一直都在。')

# 图 14：两种改表的办法
b = ''
for i, (t, cols, newc, ok2) in enumerate((('改名，再加一列', ['id', 'name', 'original', 'polished'], ('original', 'polished'), False), ('只加一列', ['id', 'name', 'body', 'polished'], ('polished',), True))):
    y = 8 + i * 118; b += text(8, y + 16, t, 'fg', 16, weight=600)
    x = 8
    for c in cols:
        w = {'id': 32, 'name': 54, 'body': 70, 'original': 74, 'polished': 76}[c]; nw = c in newc
        b += box(x, y + 28, w, 32, 'accent' if nw else 'line', 1.8 if nw else 1.5, 4) + text(x + w / 2, y + 49, c, 'accent' if nw else 'fg', 15, 'middle'); x += w + 4
    for x, v, good, why_ in ((282, 'v3', True, '查得到'), (382, 'v2', ok2, '查得到' if ok2 else '找不到 body')):
        col = 'ok' if good else 'warn'; b += box(x, y + 4, 92, 82, col, 1.8) + text(x + 46, y + 26, v, 'fg', 16, 'middle', 600) + (tick if good else cross)(x + 46, y + 46, .9) + text(x + 46, y + 75, why_, col, 14, 'middle')
assert REAL['sql']['rename_v2_read'].endswith('body') and len(REAL['sql']['add_v2_read']) == 3 and isinstance(REAL['sql']['rename_v3_read'], list)
figs['fig14'] = fig(480, 218, '两种改表的办法：改名之后 v2 找不到 body，只加一列两个版本都能用', b, '图 14　蓝色是 v3 动过的列。右边两格：这张表，v3 和 v2 各能不能用。')

# ———— 输出 ————
toy = {'key': D['key'], 'rtt': RTT, 'chain': CHAIN, 'names': NM, 'keyFile': K['plain']['name'], 'keyAt': K['plain']['at'], 'r': 5, 'T': 8, 'fail': {k: v['fail'] for k, v in R.items()}, 'end': {k: v['end'] for k, v in R.items()}, 'secs': S}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/deployment/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab and '/*CORE*/' in lab
    core = (HERE / 'core.cjs').read_text(encoding='utf-8'); core = core[core.index("const KEY"):core.index("const CORE = ")].replace('</script', '<\\/script')
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    lab = re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda m: '/*CORE*/\n' + core + '/*ENDCORE*/', lab, flags=re.S)
    LAB.write_text(lab, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), set(figs) ^ used
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
un = set(re.findall(r'\{\{n:(\w+)\}\}', src)); assert un <= set(N), un - set(N)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
# 数字和单位之间用不换行空格，避免手机上断成两行；代码块和图不动
src = ''.join(p if p.startswith(('```', '<svg')) else re.sub(r'(\d) (B|ms|s|min)(?![A-Za-z0-9])', '\\1\u00a0\\2', p) for p in re.split(r'(```.*?```|<svg.*?</svg>)', src, flags=re.S))
(ROOT / 'src/content/blog/deployment.md').write_text(src, encoding='utf-8')
print('没用到的数', sorted(set(N) - un)); print({k: v for k, v in N.items() if len(v) < 60})
