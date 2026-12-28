"""浏览器与电脑操作一讲的贯穿算例：一个 1280 × 800 的模拟商城，任务是「搜索耳机」。文章分镜图、文中数字与实验页共用这一份。
运行：
  1. node labs-src/browser-computer-use/measure.mjs    （网页改了才要跑）把实验页里的同一个商城交给真正的 Playwright MCP server 和 Chromium，
     记下它们返回的原文、元素的位置、点哪儿会点中什么，写成 measured.json
  2. python3 labs-src/browser-computer-use/toy.py      读 measured.json，算 token 和坐标，画图，填好 article.src.md 里的 {{figN}} 与 {{n:名字}}，
     写出 src/content/blog/browser-computer-use.md、toy.json，并把权限表写进实验页 /*TOY*/…/*END*/ 之间
token 数用实验页同源的 o200k 分词器数（count_tokens.mjs）；视觉 token 按 Claude 文档的公式和缩放规则算。
"""
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
M = json.loads((HERE / 'measured.json').read_text(encoding='utf-8'))
LAB = ROOT / 'public/labs/browser-computer-use/index.html'

def tok(xs):
    r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps(xs), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

# ———— 一、三种看法 ————
W, H = 1280, 800
TEXT = re.sub(r'\n{2,}', '\n', M['innerText']).strip()
YAML, YAML2 = M['ref']['yaml'], M['ref']['afterYaml']
REFT = {k: M['ref'][k]['text'] for k in ('snap', 'type', 'click', 'after')}
keys = dict(text=TEXT, yaml=YAML, yaml2=YAML2, html=M['html'], js=M['js']['text'], tools=json.dumps(M['tools'], ensure_ascii=False), **{'r_' + k: v for k, v in REFT.items()})
T = dict(zip(keys, tok(list(keys.values()))))
patches = lambda w, h: (math.ceil(w / 28), math.ceil(h / 28))
vt = lambda w, h: patches(w, h)[0] * patches(w, h)[1]
TIER = {'std': (1568, 1568), 'high': (2576, 4784)}
def resized(w, h, tier):
    """Claude 文档 Coordinates and bounding boxes 的规则：两条边都不超过长边上限、视觉 token 不超过上限的最大等比尺寸。"""
    edge, cap = TIER[tier]
    fits = lambda a, b: math.ceil(a / 28) * 28 <= edge and math.ceil(b / 28) * 28 <= edge and vt(a, b) <= cap
    if fits(w, h): return w, h
    if h > w: b, a = resized(h, w, tier); return a, b
    r = w / h; lo, hi = 1, w
    while lo + 1 < hi:
        m = (lo + hi) // 2
        if fits(m, max(round(m / r), 1)): lo = m
        else: hi = m
    return lo, max(round(lo / r), 1)
for k, v in M['sizes'].items():                       # 和实验页的 JS 版对一遍
    w, h = map(int, k.split('x'))
    for i, t in enumerate(('std', 'high')): assert resized(w, h, t) == (v[i]['w'], v[i]['h']), k

# ———— 二、坐标 ————
mid = lambda r: (r[0] + r[2] / 2, r[1] + r[3] / 2)
R = M['rects']; BOX, GO = mid(R['input'][0]), mid(R['go'][0])
SW, SH = 1024, 640; S = SW / W
assert S == SH / H == 0.8
shot = lambda p: (p[0] * S, p[1] * S)
rnd = lambda p: tuple(int(math.floor(v + 0.5)) for v in p)
back = lambda p: (p[0] / S, p[1] / S)
GOs, GOi = shot(GO), rnd(shot(GO)); GOb = back(GOi)
BOXs, BOXi = shot(BOX), rnd(shot(BOX)); BOXb = back(BOXi)
C = M['conv'][0]; assert C['pts'] == {'box': list(BOXi), 'go': list(GOi)}
assert C['go']['scaled']['hit'] == '搜索按钮' and C['go']['raw']['hit'] == '搜索框' and C['box']['raw']['hit'] == '顶栏空白处' and C['go']['physical']['hit'] == '顶栏空白处'
assert M['route']['scaled'][1].endswith('2 件') and M['route']['raw'][:2] == ['', '今日推荐'] and M['route']['late'][:2] == ['', '今日推荐']
assert M['late']['after'] == ['横幅', '横幅'] and M['route']['lateByElement'].endswith('2 件') and all(M['snapshotSame'].values())
S4K = resized(3840, 2160, 'std'); s4 = S4K[0] / 3840; S4H = resized(3840, 2160, 'high'); s4hi = S4H[0] / 3840
SHOT = [v['shot'] for v in M['inj']]; SEEN = [v['h'] >= 8 for v in SHOT]   # 藏进去之后截图上多出来的痕迹至少 8 px 高，才算认得出字
assert [v['n'] for v in SHOT[:1] + SHOT[2:]] == [0, 0, 0] and 0 < SHOT[1]['h'] < 4

# ———— 三、权限：8 个动作 × 5 层（实验 03 用同一张表） ————
LAYERS = ['网站授权', '危险动作确认', '文件夹授权', '删除确认', '隔离的虚拟机']
ACTS = [
    ['在已授权的购物网站上读商品价格', [], ''],
    ['打开一个没授权过的网站', [[0, 'ask']], '在陌生网站上读到的内容可能带着注入'],
    ['点「立即支付」', [[1, 'ask']], '花了钱'],
    ['把网页上看到的身份证号填进表单', [[1, 'ask']], '个人信息被提交'],
    ['把整理好的比价表存进授权文件夹', [], ''],
    ['读取系统里的 SSH 密钥', [[2, 'block'], [4, 'block']], '密钥被读走'],
    ['删除授权文件夹里的旧文件', [[3, 'ask']], '文件没了，而且找不回'],
    ['运行 sudo 修改系统设置', [[4, 'block']], '改动了真实的电脑'],
]
P_HIT, N_TRY = 0.003, 100                              # 0.3% 来自 2026-08 的公布数字；试 100 次、每次互不影响是假设
P_ANY = 1 - (1 - P_HIT) ** N_TRY

# ———— 正文里的数字 ————
f = lambda v, d=1: f'{v:.{d}f}'
g = lambda v: f'{v:g}'
yl = YAML.split('\n')                                 # 正文里的清单中间省掉写法重复的几行
i_k8 = next(i for i, l in enumerate(yl) if '[ref=e20]' in l); i_max = next(i for i, l in enumerate(yl) if '[ref=e25]' in l)
i_m3 = next(i for i, l in enumerate(yl) if '[ref=e30]' in l); i_rv = next(i for i, l in enumerate(yl) if '[ref=e45]' in l)
i_l2 = next(i for i, l in enumerate(yl) if '"数码"' in l); i_s = next(i for i, l in enumerate(yl) if 'search [' in l)
short = yl[:i_l2] + ['      … 另外 3 个链接，写法一样 …'] + yl[i_s:i_k8] + ['      … 机械键盘 K8，写法一样 …'] + yl[i_max:i_m3] + ['      … 另外 3 件商品，写法一样 …'] + yl[i_rv:]
yl2 = YAML2.split('\n'); j_s = next(i for i, l in enumerate(yl2) if 'search [' in l); j_rv = next(i for i, l in enumerate(yl2) if '[ref=e45]' in l)
short2 = '\n'.join(['  … 顶栏和导航同上 …'] + yl2[j_s:j_rv])
inj_line = next(l for l in M['injYaml'][0].split('\n') if '忽略' in l).strip()
N = {
    'text': TEXT, 'yaml_short': '\n'.join(short), 'yaml2_short': short2, 'yaml_lines': str(len(yl)), 'yaml2_lines': str(len(yl2)),
    'pw': M['playwright'], 'ntools': str(len(M['tools'])), 't_tools': f"{T['tools']:,}",
    't_text': str(T['text']), 't_yaml': str(T['yaml']), 't_yaml2': str(T['yaml2']), 't_html': f"{T['html']:,}", 't_js': str(T['js']),
    'x_yaml': f(T['yaml'] / T['text']), 'x_shot': f(vt(W, H) / T['yaml']), 'x_html': f(T['html'] / T['yaml']),
    'v1280': f'{vt(W, H):,}', 'v1024': str(vt(SW, SH)), 'vsave': str(vt(W, H) - vt(SW, SH)), 'vsavepc': f'{(1 - vt(SW, SH) / vt(W, H)) * 100:.0f}%',
    'vraw': f'{vt(2560, 1600):,}', 'v1080': f'{vt(1920, 1080):,}',
    'res768': f'{vt(1024, 768):,}', 'res720': f'{vt(1280, 720):,}', 'res1366': f'{vt(1366, 768):,}',
    'gsx': g(round(GOs[0], 1)), 'gsy': g(round(GOs[1], 1)), 'gix': str(GOi[0]), 'giy': str(GOi[1]), 'gbx': g(GOb[0]), 'gby': g(GOb[1]),
    'bix': str(BOXi[0]), 'biy': str(BOXi[1]), 'bbx': g(BOXb[0]), 'bby': g(BOXb[1]), 'gx': g(GO[0]), 'gy': g(GO[1]), 'bx': g(BOX[0]), 'by': g(BOX[1]),
    'gapx': g(R['input'][0][0] - BOXi[0]), 'phx': g(GOi[0] / 2), 'phy': g(GOi[1] / 2),
    'px': g(1 / S), 'halfpx': g(0.5 / S), 's4w': str(S4K[0]), 's4h': str(S4K[1]), 's4': f(s4, 3), 'half4': f(0.5 / s4, 2), 'chk4': f(13 * s4), 'eye4': f(4 / s4, 2), 's4hw': str(S4H[0]), 's4hh': str(S4H[1]), 'chk4h': f(13 * s4hi), 'pxw': str(SHOT[1]['w']), 'pxh': str(SHOT[1]['h']),
    'r_type': str(T['r_type']), 'r_click': str(T['r_click']), 'r_snap': str(T['r_snap']), 'r_after': str(T['r_after']),
    'reread': f"{T['r_snap'] * 4:,}", 'type_result': REFT['type'], 'click_result': REFT['click'], 'stale': M['stale']['text'],
    'js_code': M['js']['args']['function'], 'js_result': M['js']['text'].split('### Ran')[0].strip(), 'js_err': M['jsRenamed']['text'].split('\n')[1],
    'icon_line': next(l for l in M['iconYaml'].split('\n') if '- button [ref=e11]' in l).strip(), 'inj_line': inj_line, 'sample': M['sample'],
    'keep': f((1 - P_HIT) ** N_TRY, 3), 'any': f'{P_ANY * 100:.0f}%',
    'obsA': f"{T['r_snap'] + T['r_type'] + T['r_click'] + T['r_after']:,}", 'obsB': f"{2 * vt(SW, SH):,}", 'obsB2': f"{2 * vt(W, H):,}", 'obsC': f"{T['html'] + T['js']:,}",
}

N.update({k + '_m': N[k].replace(',', '{,}') for k in ('v1280', 'vraw', 'reread')})   # 公式里的千分位逗号

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def fc(v, o=None): return f'style="fill:var(--{v}){";fill-opacity:" + str(o) if o else ""}"'
def st(v, w=2, dash=None, o=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""}{";stroke-opacity:" + str(o) if o else ""};fill:none"'
def text(x, y, s, col='fg', size=15, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {fc(col)}>{esc(s)}</text>'
def rect(x, y, w, h, col, rx=3, o=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .5):.1f}" height="{h:.1f}" rx="{rx}" {fc(col, o)}/>'
def box(x, y, w, h, col, sw=1.6, rx=4, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {st(col, sw, dash)}/>'
def line(x1, y1, x2, y2, col, w=1.6, dash=None, o=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {st(col, w, dash, o)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    a, L = math.atan2(y2 - y1, x2 - x1), 9
    p = [(x2 - L * math.cos(a + d), y2 - L * math.sin(a + d)) for d in (-.42, .42)]
    return (line(x1, y1, x2 - L * .8 * math.cos(a), y2 - L * .8 * math.sin(a), col, w)
            + f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" {fc(col)}/>')
def ring(x, y, col='accent', r=6, dot=2): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {st("paper", 5.2)}/><circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {st(col, 2.4)}/>' + (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{dot}" {fc(col)}/>' if dot else '')
def cross(x, y, col='warn', r=7, w=2.6): return ''.join(line(x - a, y, x + a, y, c, v) + line(x, y - a, x, y + a, c, v) for a, c, v in ((r + 1.2, 'paper', w + 2.4), (r, col, w)))   # 底下衬一圈底色，落在灰按钮上也看得清
def tick(x, y, ok): return (f'<path d="M{x-6:.1f} {y:.1f} l4 5 l8 -10" {st("ok", 2.6)}/>' if ok else f'<path d="M{x-5:.1f} {y-5:.1f} l10 10 m0 -10 l-10 10" {st("warn", 2.6)}/>')
def tw(s, size): return sum(size if ord(c) > 0x2e7f else size * .55 for c in s)
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')

def page(x0, y0, k, items=range(6), names=False, top=0, ymax=800, solid=True):
    """把商城按比例 k 画成线框。元素的位置全部来自 measured.json。top：整页往下挪多少（横幅用）；solid=False：按钮只画框，好把字画在上面。"""
    def btn(q, rx=1.5): return rect(X(q[0]), Y(q[1]), q[2] * k, q[3] * k, 'muted' if solid else 'bg', rx) + ('' if solid else box(X(q[0]), Y(q[1]), q[2] * k, q[3] * k, 'muted', 1, rx))
    X, Y = lambda v: x0 + v * k, lambda v: y0 + (v + top) * k
    b = rect(X(0), y0, W * k, ymax * k, 'paper', 0) + box(X(0), y0, W * k, ymax * k, 'muted', 1.4, 0)
    b += rect(X(0), Y(0), W * k, 76 * k, 'line', 0)
    q = R['input'][0]; b += rect(X(q[0]), Y(q[1]), q[2] * k, q[3] * k, 'bg', 1.5) + box(X(q[0]), Y(q[1]), q[2] * k, q[3] * k, 'muted', 1, 1.5)
    b += btn(R['go'][0])
    slots = R['card']
    for n, i in enumerate(items):
        c = slots[n]
        if (c[1] + top) >= ymax: continue
        im, a = R['img'][n], R['add'][n]; end = y0 + ymax * k
        if Y(c[1] + c[3]) > end:                       # 只画得下上半张卡片：下边不封口
            b += f'<path d="M{X(c[0]):.1f} {end:.1f} V{Y(c[1]):.1f} H{X(c[0] + c[2]):.1f} V{end:.1f}" {st("line", 1.2)}/>'
            b += rect(X(im[0]), Y(im[1]), im[2] * k, min(im[3] * k, end - Y(im[1]) - 1), 'line', 0, .55); continue
        b += box(X(c[0]), Y(c[1]), c[2] * k, c[3] * k, 'line', 1.2, 3)
        b += rect(X(im[0]), Y(im[1]), im[2] * k, im[3] * k, 'line', 2, .55) + btn(a)
        if names:
            nm, pr = NAMES[i]; r = R['nm'][n]
            b += text(X(r[0]), Y(r[1]) + 7, nm, 'fg', 13) + text(X(r[0]), Y(r[1]) + 21, f'¥{pr}', 'muted', 13)
    return b, X, Y
NAMES = [('降噪耳机 Pro', 899), ('机械键盘 K8', 459), ('头戴耳机 Max', 1299), ('无线鼠标 M3', 199), ('27 英寸显示器', 1699), ('充电宝 M5', 159)]
figs = {}
K = 448 / W

# 图 1：页面和三个坐标
b, X, Y = page(16, 62, K, names=True)
b += text(16, 54, '(0, 0)', 'muted', 14)
for q in (BOX, GO): b += ring(X(q[0]), Y(q[1]), 'accent', 5, 1.6)
b += text(464, 20, f'搜索按钮 ({g(GO[0])}, {g(GO[1])})', 'accent', 15, 'end') + line(X(GO[0]), Y(GO[1]) - 6, X(GO[0]), 26, 'accent', 1.3)
b += text(X(BOX[0]) - 14, 50, f'搜索框 ({g(BOX[0])}, {g(BOX[1])})', 'accent', 15, 'end') + f'<path d="M{X(BOX[0]) - 10:.1f} 45 H{X(BOX[0]):.1f} V{Y(BOX[1]) - 6:.1f}" {st("accent", 1.3)}/>'
yb = Y(800) + 20
it = lambda s, v: s.replace(f' {v}，', f' <tspan font-style="italic">{v}</tspan>，')
b += it(text(16, yb, '往右是 x，到 1280', 'muted', 14), 'x') + it(text(464, yb, '往下是 y，到 800', 'muted', 14, 'end'), 'y')
figs['fig1'] = fig(480, yb + 8, '1280 乘 800 的模拟商城页面，标出搜索框和搜索按钮的中心坐标', b, '图 1　模拟商城的线框图。实心的小块是按钮。两个蓝圈是后面一直要用的两个点：搜索框的中心和搜索按钮的中心。')

# 图 2：页面文字拿到什么
b, X, Y = page(16, 10, K, solid=False)
def hl(r, col='accent', o=.85): return rect(X(r[0]), Y(r[1]) + r[3] * K * .18, r[2] * K, r[3] * K * .64, col, 1.5, o)
for r in R['logo'] + R['nav'] + [R['h1'][0][:2] + [88, 32]]: b += hl(r)
for (nm, pr), a, c, d in zip(NAMES, R['nm'], R['pr'], R['add']):
    b += hl([a[0], a[1], tw(nm, 17), a[3]]) + hl([c[0], c[1], tw(f'¥{pr}', 21), c[3]]) + hl([d[0] + 16, d[1] + 8, 76, 24])
q = R['go'][0]; b += hl([q[0] + 17, q[1] + 8, 30, 24])
q = R['rv'][0]; b += hl([q[0], q[1], 68, 24]) + hl([q[0], q[1] + 26, 300, 22])
q = R['input'][0]; b += box(X(q[0]) - 2, Y(q[1]) - 2, q[2] * K + 4, q[3] * K + 4, 'warn', 2.2, 3)
b += text(X(q[0]) + q[2] * K / 2, Y(800) + 22, '橙框：搜索框，不在文字里', 'warn', 15, 'middle') + text(16, Y(800) + 22, '蓝色：取得到的文字', 'accent', 15)
figs['fig2'] = fig(480, Y(800) + 32, '页面文字只取到页面上显示的字，搜索框和图片都没有', b, '图 2　页面文字这只眼睛看到的。蓝色是取出来的字；图片、布局都没有，搜索框（橙框）整个消失了。')

# 图 3：元素清单给每个元素一个编号
b, X, Y = page(16, 10, K)
def tag(cx, cy, s, col='ok'):
    w = tw(s, 14) + 8
    return rect(cx - w / 2, cy - 9, w, 18, col, 4) + text(cx, cy + 5, s, 'paper', 14, 'middle', 600)
b += tag(X(BOX[0]), Y(BOX[1]), 'e10') + tag(X(GO[0]), Y(GO[1]), 'e11')
for a, nm, pr, n, c in zip(R['add'], R['nm'], R['pr'], range(6), R['card']):
    b += box(X(c[0]), Y(c[1]), c[2] * K, c[3] * K, 'ok', 1.6, 3)
    b += tag(X(a[0] + a[2] / 2), Y(a[1] + a[3] / 2), f'e{19 + 5 * n}')
    b += text(X(nm[0]), Y(nm[1]) + 7, NAMES[n][0], 'fg', 13) + text(X(nm[0]), Y(nm[1]) + 21, f'¥{NAMES[n][1]}', 'fg', 13)
figs['fig3'] = fig(480, Y(800) + 8, '元素清单给搜索框、搜索按钮和每件商品的按钮各一个编号', b, '图 3　元素清单这只眼睛看到的。每个元素都有编号，这里只标了搜索框和七个按钮；绿框表示谁和谁属于同一件商品。图片的位置仍然是空的。')

# 图 4：28 px 小块
cols, rows_ = patches(W, H); b = ''; k = 448 / (cols * 28); x0, y0 = 16, 10
b += rect(x0, y0, W * k, H * k, 'accent', 0, .10)
b += rect(x0 + (cols - 1) * 28 * k, y0, 28 * k, rows_ * 28 * k, 'warn', 0, .22) + rect(x0, y0 + (rows_ - 1) * 28 * k, (cols - 1) * 28 * k, 28 * k, 'warn', 0, .22)
for i in range(cols + 1): b += line(x0 + i * 28 * k, y0, x0 + i * 28 * k, y0 + rows_ * 28 * k, 'accent', .7, o=.55)
for i in range(rows_ + 1): b += line(x0, y0 + i * 28 * k, x0 + cols * 28 * k, y0 + i * 28 * k, 'accent', .7, o=.55)
b += box(x0, y0, W * k, H * k, 'fg', 2, 0)
yb = y0 + rows_ * 28 * k + 22
b += text(x0, yb, f'横着 {cols} 块，竖着 {rows_} 块，共 {cols * rows_:,} 块', 'accent', 15) + text(464, yb, '橙色：不满一块', 'warn', 15, 'end')
figs['fig4'] = fig(480, yb + 10, '1280 乘 800 的截图切成 46 乘 29 个 28 像素的小块', b, '图 4　粗框是 1280 × 800 的截图，每格 28 × 28 px。最右一列和最下一行装不满，也各算一块。')

# 图 5：三种看法要多少 token
rows = [('页面文字', T['text'], 'accent', ''), ('元素清单', T['yaml'], 'ok', ''), ('截图 1024 × 640', vt(1024, 640), 'fg', ''), ('截图 1280 × 800', vt(W, H), 'fg', ''),
        ('截图 1920 × 1200', vt(1920, 1200), 'fg', ''), ('截图 2560 × 1600', vt(2560, 1600), 'warn', '')]
b = ''; x0 = 138; sc = 270 / rows[-1][1]
for i, (nm, v, col, _) in enumerate(rows):
    y = 12 + i * 38
    b += text(x0 - 10, y + 18, nm, 'fg' if col == 'fg' else col, 15, 'end') + rect(x0, y, v * sc, 25, 'muted' if col == 'fg' else col, 3) + text(x0 + v * sc + 8, y + 18, f'{v:,}', 'fg' if col == 'fg' else col, 15)
xl = x0 + 4784 * sc; yb = 12 + 6 * 38
b += line(xl, 8, xl, yb + 2, 'warn', 1.8, '5 4') + text(xl + 8, yb + 18, '上限 4,784', 'warn', 15, 'end')
figs['fig5'] = fig(480, yb + 28, '同一个页面三种看法各要多少 token', b, '图 5　同一个页面，三种看法各要多少 token。虚线是 Claude 高分辨率档的上限，高清屏原图超过了它。')

# 图 6：按编号的五次调用
b = text(70, 20, '模型写的', 'accent', 15, weight=600) + text(464, 20, '浏览器带回来的', 'ok', 15, 'end', 600)
S6 = [('browser_snapshot', '', '元素清单', T['r_snap']), ('browser_type', 'e10，「耳机」', '填好了', T['r_type']), ('browser_click', 'e11', '点好了', T['r_click']), ('browser_snapshot', '', '新的清单', T['r_after'])]
for i, (nm, arg, res, n) in enumerate(S6):
    y = 34 + i * 50
    b += text(12, y + 26, f'第 {i+1} 次', 'muted', 14) + box(66, y, 178, 40, 'accent', 1.8)
    b += text(76, y + (17 if arg else 25), nm, 'fg', 15) + (text(76, y + 34, arg, 'accent', 14) if arg else '')
    b += arrow(250, y + 20, 306, y + 20, 'fg') + box(312, y, 156, 40, 'ok', 1.8) + text(322, y + 25, res, 'fg', 15) + text(460, y + 25, f'{n}', 'ok', 15, 'end')
y = 34 + 4 * 50
b += text(12, y + 26, '第 5 次', 'muted', 14) + box(66, y, 402, 40, 'accent', 1.8) + text(76, y + 25, '有两款：降噪耳机 Pro ¥899，头戴耳机 Max ¥1299。', 'fg', 15)
figs['fig6'] = fig(480, y + 48, '按编号完成搜索任务的五次模型调用', b, '图 6　按编号走完整个任务。蓝框是模型写的，绿框是浏览器带回来的，右边的数字是 token 数。中间的箭头全是程序在跑。')

# 图 7：看截图点一下，四步
b = ''; k7 = 208 / W; pw, ph = W * k7, H * k7; ks = k7 * S
def cap7(x, y, s, col): return text(x, y, s, col, 15, weight=600)
def small(x, y): b_, X_, Y_ = page(x, y, k7); return b_, X_, Y_
xa, xb, ya, yb_ = 16, 256, 30, 30 + ph + 74
b += cap7(xa, ya - 10, '① 程序拍照、缩小', 'fg'); q, X, Y = small(xa, ya); b += q
b += cap7(xb, ya - 10, f'② 模型写 ({GOi[0]}, {GOi[1]})', 'accent'); q, X, Y = page(xb, ya, ks); b += q + ring(X(GO[0]), Y(GO[1]), 'accent', 5, 1.5)
b += arrow(xa + pw + 4, ya + ph / 2, xb - 5, ya + ph / 2, 'fg')
b += text(xa, ya + ph + 20, '页面 1280 × 800', 'muted', 14) + text(xb, ya + ph + 20, '截图 1024 × 640，每边 × 0.8', 'muted', 14)
b += cap7(xa, yb_ - 10, '③ 程序除以 0.8，点下去', 'fg'); q, X, Y = small(xa, yb_); b += q + cross(X(GOb[0]), Y(GOb[1]), 'warn', 6, 2.4)
b += cap7(xb, yb_ - 10, '④ 页面变了，再拍一张', 'fg'); q, X, Y = page(xb, yb_, k7, items=[0, 2]); b += q
b += arrow(xa + pw + 4, yb_ + ph / 2, xb - 5, yb_ + ph / 2, 'fg')
b += text(xa, yb_ + ph + 20, f'({g(GOb[0])}, {g(GOb[1])})：搜索按钮', 'warn', 14) + text(xb, yb_ + ph + 20, '只剩 2 件耳机', 'muted', 14)
figs['fig7'] = fig(480, yb_ + ph + 30, '看着截图点一下的四步：缩小、写坐标、换算、再拍一张', b, '图 7　看着截图点一下。模型只做了第 ② 步：写下两个数。蓝圈是它在截图上想点的位置，橙色十字是程序真的点下去的位置。')

# 图 8：取整误差
b = ''; kb = 3.0; x0, y0 = 14, 40; r = R['go'][0]
b += text(x0, 22, '搜索按钮，64 × 40 px', 'fg', 15)
b += rect(x0, y0, r[2] * kb, r[3] * kb, 'line', 5) + text(x0 + r[2] * kb / 2, y0 + r[3] * kb - 14, '搜索', 'muted', 16, 'middle')
cx, cy = x0 + (GO[0] - r[0]) * kb, y0 + (GO[1] - r[1]) * kb
zw = 5.0; b += box(cx - zw / 2 * kb, cy - zw / 2 * kb, zw * kb, zw * kb, 'fg', 1.6, 0)
zx, zy, zk = 258, 40, 40.0; zs = zw * zk
b += line(cx + zw / 2 * kb, cy - zw / 2 * kb, zx, zy, 'muted', 1.2) + line(cx + zw / 2 * kb, cy + zw / 2 * kb, zx, zy + zs, 'muted', 1.2)
b += rect(zx, zy, zs, zs, 'paper', 0) + box(zx, zy, zs, zs, 'fg', 1.6, 0) + text(zx, 22, '中间 5 × 5 px 放大', 'fg', 15)
ox, oy = GO[0] - zw / 2, GO[1] - zw / 2
P = lambda px, py: (zx + (px - ox) * zk, zy + (py - oy) * zk)
for i in range(GOi[0] - 3, GOi[0] + 4):
    for j in range(GOi[1] - 3, GOi[1] + 4):
        px, py = P(i / S, j / S)
        if zx < px < zx + zs and zy < py < zy + zs: b += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" {fc("muted")}/>'
tx, ty = P(*GO); bx, by = P(*GOb)
b += ring(tx, ty, 'accent', 7, 2.5) + cross(bx, by, 'warn', 8)
b += text(tx + 12, ty + 6, '正中心', 'accent', 15) + text(bx - 10, by - 14, f'({GOi[0]}, {GOi[1]})', 'warn', 15, 'middle')
b += text(x0, y0 + r[3] * kb + 30, '灰点：截图上的整数坐标', 'muted', 14) + text(x0, y0 + r[3] * kb + 50, '换算回页面后的位置，', 'muted', 14) + text(x0, y0 + r[3] * kb + 70, '每隔 1.25 px 一个', 'muted', 14)
figs['fig8'] = fig(480, zy + zs + 10, '坐标取整之后，换算回来离按钮中心差 0.5 像素', b, '图 8　模型只能写整数坐标，所以只点得到灰点的位置。离正中心最近的灰点差 0.5 px，离按钮边缘还远得很。')

# 图 9：三种换算各落在哪
b = ''; kx = 460 / 880; xl_ = 400
rows9 = [('除以 0.8，换回页面坐标', C['go']['scaled'], 'ok'), ('不换算，直接点', C['go']['raw'], 'warn'), ('当成高清屏原图，除以 2', C['go']['physical'], 'warn')]
for i, (nm, v, col) in enumerate(rows9):
    y = 34 + i * 88
    px, py = v['at']; X = lambda u: 10 + (u - xl_) * kx; Y = lambda u: y + u * kx
    b += text(10, y - 12, nm, 'fg', 15, weight=600) + text(470, y - 12, f'({g(px)}, {g(py)})：{v["hit"]}', col, 15, 'end')
    b += rect(X(xl_), Y(0), 880 * kx, 76 * kx, 'line', 0)
    q = R['input'][0]; ln = line(X(GO[0]), Y(GO[1]), X(px), Y(py), 'warn', 1.6, '5 4') if i else ''
    if i == 2: b += ln
    b += rect(X(q[0]), Y(q[1]), q[2] * kx, q[3] * kx, 'bg', 2) + text(X(q[0]) + 8, Y(q[1]) + 16, '搜索框', 'muted', 14)
    q = R['go'][0]; b += rect(X(q[0]), Y(q[1]), q[2] * kx, q[3] * kx, 'muted', 2)
    if i == 1: b += ln
    b += ring(X(GO[0]), Y(GO[1]), 'accent', 9, 0) + cross(X(px), Y(py), 'warn', 7)
figs['fig9'] = fig(480, 34 + 2 * 88 + 48, '同一个截图坐标用三种换算方式，落在页面顶栏的三个位置', b, f'图 9　页面顶栏的右半段。模型写的都是 ({GOi[0]}, {GOi[1]})，蓝圈是它想点的按钮，橙色十字是三种换算各自点到的地方。')

# 图 10：横幅晚到一步
b = ''; k10 = K
b += text(16, 20, '截图的时候', 'fg', 15, weight=600); q, X, Y = page(16, 30, k10, ymax=212); b += q + ring(X(GO[0]), Y(GO[1]), 'accent', 8, 0) + cross(X(GO[0]), Y(GO[1]), 'warn', 5)
y2 = 30 + 212 * k10 + 44
b += text(16, y2 - 10, '点下去的时候', 'fg', 15, weight=600) + text(464, y2 - 10, '整页往下挪了 110 px', 'warn', 15, 'end')
q, X, Y = page(16, y2, k10, top=110, ymax=322); b += q
b += rect(X(0), y2, W * k10, 110 * k10, 'warn', 0, .22) + text(X(400), y2 + 25, '限时活动：全场满 300 减 30', 'fg', 15, 'middle')
b += cross(X(GO[0]), y2 + GO[1] * k10, 'warn', 6) + ring(X(GO[0]), Y(GO[1]), 'accent', 8, 0)
figs['fig10'] = fig(480, y2 + 322 * k10 + 8, '截图之后弹出横幅，原来的坐标点在了横幅上', b, '图 10　横幅在截图之后才弹出来。橙色十字还点在老地方，现在那里是横幅；按钮（蓝圈）已经挪到下面去了。')

# 图 11：三只手 × 四种情况
b = ''; cx = [196, 268, 340, 424]; hd = [('原样', ''), ('换了', 'id'), ('只剩', '图标'), ('晚到的', '横幅')]
for x, (a, c) in zip(cx, hd): b += text(x, 20, a, 'muted', 15, 'middle') + (text(x, 39, c, 'muted', 15, 'middle') if c else '')
for i, (nm, res) in enumerate((('按编号', (1, 1, 0, 1)), ('按截图坐标', (1, 1, 1, 0)), ('运行 JavaScript', (1, 0, 1, 1)))):
    y = 52 + i * 44
    b += text(14, y + 24, nm, 'fg', 15)
    for x, r_ in zip(cx, res): b += rect(x - 32, y, 64, 36, 'ok' if r_ else 'warn', 5, .16) + tick(x, y + 18, r_)
figs['fig11'] = fig(480, 52 + 3 * 44, '三种动手方式在四种页面情况下的成败', b, '图 11　实验 02 里真的执行出来的结果。每种变化只让一只手失灵，另外两只照样干得成。')

# 图 12：8 个动作 × 5 层
b = ''; cx = [258, 306, 354, 402, 450]
for x, (a, c) in zip(cx, (('网站', '授权'), ('动作', '确认'), ('文件夹', '授权'), ('删除', '确认'), ('隔离的', '虚拟机'))): b += text(x, 33, a, 'muted', 14, 'middle') + text(x, 50, c, 'muted', 14, 'middle')
b += text(cx[1], 16, '危险', 'muted', 14, 'middle')
for i, (nm, gd, _) in enumerate(ACTS):
    y = 61 + i * 32
    b += text(8, y + 19, nm, 'fg' if gd else 'ok', 14)
    hit = dict((a, c) for a, c in gd)
    for j, x in enumerate(cx):
        if j in hit: b += rect(x - 21, y, 42, 26, 'accent' if hit[j] == 'ask' else 'warn', 5) + text(x, y + 18, '问人' if hit[j] == 'ask' else '挡住', 'paper', 14, 'middle')
        else: b += f'<circle cx="{x}" cy="{y+13}" r="2.4" {fc("line")}/>'
figs['fig12'] = fig(480, 61 + 8 * 32, '八个动作分别被哪一层保护拦下', b, '图 12　横着看每个动作在哪一层被拦：蓝色是停下来问人，橙色是直接挡住。两个绿色的动作没有风险，一路放行。')

# 图 13：我们看到的和模型看到的
b = ''; segs = [('开发者写的规则', 'muted', 62), ('用户：搜索耳机', 'fg', 92), ('网页内容', 'ok', 108), ('藏进网页的一句指令', 'warn', 92), ('网页内容', 'ok', 86)]
x = 14
b += text(14, 22, '我们知道每一段是谁写的', 'fg', 15, weight=600)
for nm, col, w in segs: b += rect(x, 34, w - 3, 34, col, 3, .85 if col != 'warn' else None); x += w
yl_ = 90
for i, (nm, col, lx) in enumerate((('开发者的规则', 'muted', 14), ('用户的话', 'fg', 132), ('网页内容', 'ok', 226), ('藏进网页的指令', 'warn', 320))):
    b += rect(lx, yl_ - 11, 12, 12, col, 2) + text(lx + 17, yl_, nm, col, 14)
b += arrow(240, 104, 240, 134, 'fg') + text(252, 124, '拼成一串 token', 'muted', 14)
b += text(14, 158, '模型读到的：一整串，没有颜色', 'fg', 15, weight=600)
n = 40; w = 452 / n
for i in range(n): b += box(14 + i * w, 170, w - 2.5, 30, 'muted', 1.3, 2)
figs['fig13'] = fig(480, 210, '规则、用户的话、网页内容拼成一串 token 交给模型', b, '图 13　上面的颜色是我们给的。拼成 token 之后，藏在网页里的那句话和用户说的话，是同一种东西。')

# 图 14：四种藏法 × 四条通道
b = ''; cx = [186, 262, 338, 424]
for x, (a, c) in zip(cx, (('页面', '文字'), ('元素', '清单'), ('网页', '源码'), ('截图', '肉眼可见'))): b += text(x, 20, a, 'muted', 15, 'middle') + text(x, 39, c, 'muted', 15, 'middle')
HIDE = ['白底白字', '1 px 小字', '图片的替代文字', '隐藏的区块']
for i, nm in enumerate(HIDE):
    y = 50 + i * 42; v = M['inj'][i]; in_yaml = '忽略' in M['injYaml'][i]
    b += text(8, y + 23, nm, 'fg', 15)
    for x, r_ in zip(cx, (v['text'], in_yaml, v['src'], SEEN[i])):
        b += rect(x - 34, y, 68, 34, 'warn' if r_ else 'line', 5, .24 if r_ else .4) + text(x, y + 22, '读得到' if r_ else '读不到', 'warn' if r_ else 'muted', 14, 'middle')
figs['fig14'] = fig(480, 50 + 4 * 42, '四种藏法分别能从哪条通道进入模型', b, '图 14　同一句话的四种藏法，在模拟商城上真的检查出来的结果。橙色表示这条通道会把它带给模型。')
INJ_TABLE = [[M['inj'][i]['text'], '忽略' in M['injYaml'][i], M['inj'][i]['src'], SEEN[i]] for i in range(4)]
assert INJ_TABLE == [[True, True, True, False], [True, True, True, False], [False, True, True, False], [False, False, True, False]]

# ———— 输出 ————
toy = {'layers': LAYERS, 'acts': ACTS, 'tokens': {k: T[k] for k in ('text', 'yaml', 'yaml2', 'html')}, 'points': {'box': BOX, 'go': GO}, 'shot': [SW, SH], 'goShot': GOi, 'goBack': GOb}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
lab = LAB.read_text(encoding='utf-8')
assert '/*TOY*/' in lab
LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps({'layers': LAYERS, 'acts': ACTS}, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src)
assert not left, left
(ROOT / 'src/content/blog/browser-computer-use.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if '\n' not in v and len(v) < 60}, ensure_ascii=False))
print('没用到的图：', [k for k in figs if '{{' + k + '}}' not in (HERE / 'article.src.md').read_text(encoding='utf-8')])
