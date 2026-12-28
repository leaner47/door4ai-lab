"""HTTP / API / JSON 一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组请求和响应。
运行：python3 labs-src/http-api-json/toy.py
  → 生成 src/content/blog/http-api-json.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/http-api-json/toy.json，并写进实验页 /*TOY*/…/*END*/ 之间的常量
所有字节数都是把真实的请求文字按 UTF-8 编码后数出来的。
同目录的 verify_server.mjs 把同样的请求交给 Node.js 自带的 HTTP 服务器，独立核对一遍。
"""
import math, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CRLF = '\r\n'
B = lambda s: len(s.encode('utf-8'))
dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))

class Msg:
    """一条请求或响应：起始行、头、空行、正文。"""
    def __init__(self, start, headers, body=''):
        self.start, self.headers, self.body = start, headers, body
    @property
    def raw(self): return self.start + CRLF + ''.join(h + CRLF for h in self.headers) + CRLF + self.body
    @property
    def n(self): return B(self.raw)
    @property
    def nbody(self): return B(self.body)
    @property
    def nhead(self): return self.n - self.nbody          # 正文之前的全部字节，含空行
    @property
    def shown(self): return '\n'.join([self.start, *self.headers, '', self.body]).rstrip('\n') + ('' if self.body else '\n')
def with_len(start, headers, body): return Msg(start, headers + [f'Content-Length: {B(body)}'], body)

# ———— 留言网站 ————
HOST = 'example.com'
CHEN = {'name': '小陈', 'body': '求拍摄地点'}
LIN = {'name': '小林', 'body': '照片拍得真好！'}
CT = 'Content-Type: application/json'
GET = Msg('GET /api/messages HTTP/1.1', [f'Host: {HOST}', 'Accept: application/json'])
RES1 = with_len('HTTP/1.1 200 OK', [CT], dump([CHEN]))
POST = with_len('POST /api/post HTTP/1.1', [f'Host: {HOST}', CT], dump(LIN))
RES2 = with_len('HTTP/1.1 201 Created', [CT], dump({'id': 2}))
RES3 = with_len('HTTP/1.1 200 OK', [CT], dump([LIN, CHEN]))
assert (GET.n, RES1.n, POST.nhead, POST.nbody, POST.n) == (75, 115, 98, 48, 146)

FULL = {'id': 2, 'name': '小林', 'body': '照片拍得真好！', 'approved': True, 'photo': None, 'replies': [{'name': '站长', 'body': '谢谢！'}]}

# 正文的字符与字节
BODY = POST.body; NCHAR = len(BODY); NBYTE = B(BODY)
NCJK = sum(1 for c in BODY if B(c) == 3); NASCII = sum(1 for c in BODY if B(c) == 1)
assert NASCII + NCJK == NCHAR and NASCII + 3 * NCJK == NBYTE
CUT = NCHAR; LEFT = NBYTE - CUT                     # 把字符数误当成字节数写进 Content-Length
got = BODY.encode()[:CUT]; rest = BODY.encode()[CUT:]
GOT_WHOLE = got.decode('utf-8', 'ignore'); HALF = len(got) - B(GOT_WHOLE)      # 切在半个字里
CUT_CHAR = BODY[len(GOT_WHOLE)]
REST_TEXT = rest.decode('utf-8', 'ignore')
BIG = 60; WANT = BIG - NBYTE

# 「停一下」：另一条留言
QB = dump({'name': 'Tom', 'body': '好！'}); Q_CJK = sum(1 for c in QB if B(c) == 3)

# 网址里的汉字
PCT = ''.join('%%%02X' % b for b in '小林'.encode())

# ———— JSON 常见错误：从头往后读，第一个不合规矩的字符在第几个（从 1 数起） ————
def json_error_pos(s):
    """只认对错的最小 JSON 读法；返回第一个读不下去的位置（从 0 数），没错返回 None。"""
    n = len(s)
    class Bad(Exception): pass
    def ws(i):
        while i < n and s[i] in ' \t\r\n': i += 1
        return i
    def string(i):
        if i >= n or s[i] != '"': raise Bad(i)
        i += 1
        while True:
            if i >= n: raise Bad(i)
            if s[i] == '"': return i + 1
            if s[i] < ' ': raise Bad(i)
            i += 2 if s[i] == '\\' else 1
    def value(i):
        i = ws(i)
        if i >= n: raise Bad(i)
        if s[i] == '"': return string(i)
        for w in ('true', 'false', 'null'):
            if s.startswith(w, i): return i + len(w)
        m = re.compile(r'-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?').match(s, i)
        if m: return m.end()
        if s[i] == '[':
            i = ws(i + 1)
            if i < n and s[i] == ']': return i + 1
            while True:
                i = ws(value(i))
                if i < n and s[i] == ']': return i + 1
                if i >= n or s[i] != ',': raise Bad(i)
                i += 1
        if s[i] == '{':
            i = ws(i + 1)
            if i < n and s[i] == '}': return i + 1
            while True:
                i = ws(string(ws(i)))
                if i >= n or s[i] != ':': raise Bad(i)
                i = ws(value(i + 1))
                if i < n and s[i] == '}': return i + 1
                if i >= n or s[i] != ',': raise Bad(i)
                i += 1
        raise Bad(i)
    try:
        i = ws(value(0))
        if i < n: raise Bad(i)
    except Bad as e: return e.args[0]
JERR = [
    ("{'name':\"小林\"}", '键要用英文双引号，单引号不行'),
    ('{“name”:"小林"}', '“ 和 ” 是中文引号，JSON 不认'),
    ('{"name":"小林",}', '逗号后面还得有一对，最后一对后面不能留逗号'),
    ('{"name":"小林" "body":"好"}', '两对之间漏了逗号'),
    ('{"body":"他说"好"了"}', '字符串在「说」后面的双引号就结束了，后面多出一个「好」'),
    (GOT_WHOLE, '还没收尾，内容就没了（长度写错、网络断开）'),
    ('<!doctype html>', '根本不是 JSON，是一张网页'),
]
JPOS = [json_error_pos(s) for s, _ in JERR]
for s, p in zip([x for x, _ in JERR], JPOS):
    try: json.loads(s); raise SystemExit('应该报错：' + s)
    except json.JSONDecodeError: pass
assert json_error_pos(dump(FULL)) is None and json_error_pos(dump([LIN, CHEN])) is None

# ———— 重发：每条请求在 0、4、8、12 s 各原样发一次 ————
TIMES = [0, 4, 8, 12]; LIMIT_W = 10; RESTART = 5
def status(kind, t):
    if kind == 'json': return 400                       # 内容不变，判断不变
    if kind == 'bug': return 500                        # 代码没改，错还在
    if kind == 'limit': return 429 if t < LIMIT_W else 201
    if kind == 'restart': return 503 if t < RESTART else 200
LANES = [('json', 'JSON 少了半截'), ('bug', '服务器代码有 bug'), ('limit', '来得太快'), ('restart', '服务器在重启')]

# ———— 一次大模型调用 ————
KEY = 'sk-demo-1234'; MODEL = 'claude-sonnet-5-5'; VER = '2026-10-21'
Q1 = '我叫小林，我养了一只猫，叫年糕。'; A1 = '你好，小林！记住了，你的猫叫年糕。'
Q2 = '我的猫叫什么？'; A2 = '你的猫叫年糕。'; A2_BAD = '你还没有告诉过我，你的猫叫什么。'
def llm(messages):
    return with_len('POST /v1/messages HTTP/1.1', ['Host: api.anthropic.com', f'Authorization: Bearer {KEY}', f'anthropic-version: {VER}', CT],
                    dump({'model': MODEL, 'max_tokens': 100, 'messages': messages}))
U = lambda s: {'role': 'user', 'content': s}
A = lambda s: {'role': 'assistant', 'content': s}
L1 = llm([U(Q1)]); L2_BAD = llm([U(Q2)]); L2 = llm([U(Q1), A(A1), U(Q2)])
LRES = {'id': 'msg_01', 'type': 'message', 'role': 'assistant', 'model': MODEL, 'content': [{'type': 'text', 'text': A1}],
        'stop_reason': 'end_turn', 'usage': {'input_tokens': 16, 'output_tokens': 17}}

pretty = lambda v: json.dumps(v, ensure_ascii=False, indent=2)
code = lambda s: '`' + s + '`'
N = {
    'get': str(GET.n), 'get_raw': GET.shown, 'g1c': str(B(GET.start)), 'g1': str(B(GET.start) + 2),
    'g2c': str(B(GET.headers[0])), 'g2': str(B(GET.headers[0]) + 2), 'g3c': str(B(GET.headers[1])), 'g3': str(B(GET.headers[1]) + 2),
    'res1': str(RES1.n), 'res1_raw': RES1.shown, 'res1b': str(RES1.nbody), 'res1h': str(RES1.nhead),
    'post': str(POST.n), 'post_raw': POST.shown, 'posth': str(POST.nhead), 'postb': str(POST.nbody),
    'res2_raw': RES2.shown, 'res3b': str(RES3.nbody), 'res3_body': RES3.body.replace('},{', '},\n {'),
    'nchar': str(NCHAR), 'ncjk': str(NCJK), 'nascii': str(NASCII), 'cjkb': str(3 * NCJK), 'left': str(LEFT), 'cutchar': CUT_CHAR,
    'got': GOT_WHOLE, 'half': str(HALF), 'rest_text': REST_TEXT, 'big': str(BIG), 'want': str(WANT), 'msg1end': str(POST.nhead + CUT),
    'qb': QB, 'qb_b': str(B(QB)), 'qb_c': str(len(QB)), 'qb_cjk': str(Q_CJK), 'qb_asc': str(len(QB) - Q_CJK),
    'pct': PCT, 'pct1': PCT[:9], 'full': pretty(FULL),
    'jerr': '\n'.join(f'| {code(s)} | {"末尾" if p >= len(s) else f"第 {p + 1} 个"}：{w} |' for (s, w), p in zip(JERR, JPOS)),
    'l1_raw': L1.shown, 'l1': str(L1.n), 'l1b': str(L1.nbody), 'l1h': str(L1.nhead), 'l2bad_b': str(L2_BAD.nbody), 'l2_b': str(L2.nbody),
    'q1': Q1, 'a1': A1, 'q2': Q2, 'a2': A2, 'a2bad': A2_BAD, 'q2b': str(B(Q2)), 'l2_extra': str(L2.nbody - L2_BAD.nbody),
    'l2_ratio': f'{L2.nbody / B(Q2):.0f}', 'lres': pretty(LRES), 'key': KEY, 'ver': VER, 'model': MODEL, 'limitw': str(LIMIT_W),
    'l2_msgs': pretty([U(Q1), A(A1), U(Q2)]), 'post_body': POST.body,
}
assert L2.nbody - L2_BAD.nbody == B(dump(U(Q1))) + B(dump(A(A1))) + 2     # 多出来的正好是两条历史和两个逗号

# ———— SVG 小工具：颜色只用 CSS 变量。整讲的配色：起始行 accent、头 ok、空行 muted、正文 fg、出错 warn ————
C = lambda v: f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"' + (f' font-weight="{weight}"' if weight else '') + f' {C(col)}>{esc(s)}</text>'
def mono(x, y, s, col='fg', size=14, anchor='start', weight=None):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" xml:space="preserve"' + (f' font-weight="{weight}"' if weight else '')
            + f' style="fill:var(--{col});font-family:{MONO}">{esc(s)}</text>')
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:var(--{col}){";opacity:"+str(op) if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def fig(h, label, body, cap, w=480):
    assert '\n\n' not in body
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
PART = {'start': ('起始行', 'accent'), 'head': ('头', 'ok'), 'blank': ('空行', 'muted'), 'body': ('正文', 'fg')}

def message(m, y0, body_lines=None, size=14, lh=27):
    """把一条报文画成一行一行：左边是哪一部分，中间原文，右边字节数。"""
    rows = [('start', m.start, B(m.start) + 2)] + [('head', h, B(h) + 2) for h in m.headers] + [('blank', '', 2)]
    if m.body:
        bl = body_lines or [m.body]
        assert ''.join(bl) == m.body
        rows += [('body', t, m.nbody if i == 0 else None) for i, t in enumerate(bl)]
    s = ''; y = y0; last = None
    for kind, t, n in rows:
        name, col = PART[kind]
        s += rect(62, y + 2, 5, lh - 4, col if kind != 'blank' else 'line', 2)
        if kind != last: s += text(54, y + 19, name, col, 15, 'end', 600)
        s += mono(76, y + 18.5, t, col if kind != 'body' else 'fg', size)
        if kind != 'body':
            wch = sum(size * (1 if ord(c) > 0x2e7f else 0.605) for c in t)
            s += mono(76 + wch + 5, y + 18.5, '⏎', 'muted', 12)
        if n is not None: s += text(472, y + 19, f'{n} B', col if kind != 'blank' else 'muted', 15, 'end')
        last = kind; y += lh
    return s, y
figs = {}

# 图 1：一问一答
def stack(x, y, w, parts):
    s = ''
    for i, (k, t) in enumerate(parts):
        col = PART[k][1] if k != 'blank' else 'line'
        s += rect(x, y + i * 26, 5, 22, col, 2) + text(x + 12, y + 17 + i * 26, t, PART[k][1], 15)
    return box(x - 10, y - 8, w, len(parts) * 26 + 12, 'line', 1.4) + s
b = box(6, 8, 88, 300, 'fg', 1.8, 10) + text(50, 140, '客户端', 'fg', 16, 'middle', 600) + text(50, 164, '小林', 'muted', 14, 'middle') + text(50, 182, '打开的网页', 'muted', 14, 'middle')
b += box(386, 8, 88, 300, 'fg', 1.8, 10) + text(430, 140, '服务器', 'fg', 16, 'middle', 600) + text(430, 164, '管留言的', 'muted', 14, 'middle') + text(430, 182, '程序', 'muted', 14, 'middle')
b += stack(146, 26, 208, [('start', '要办什么：取留言'), ('head', '几行说明'), ('blank', '空行')])
b += arrow(98, 126, 382, 126, 'fg') + text(240, 146, '① 请求', 'fg', 15, 'middle', 600)
b += stack(146, 176, 208, [('start', '结果怎样：办成了'), ('head', '几行说明'), ('blank', '空行'), ('body', '正文：留言在这里')])
b += arrow(382, 302, 98, 302, 'fg') + text(240, 322, '② 响应', 'fg', 15, 'middle', 600)
figs['fig1'] = fig(332, '客户端发出一条请求，服务器回一条响应，各是一段分成几部分的文字', b,
                   '图 1　一次来回。两段文字的结构一样，颜色整讲通用：蓝是第一行，绿是头，灰是空行，黑白的是正文。')

# 图 2：GET 逐行
b, y = message(GET, 6)
b += line(62, y + 6, 472, y + 6) + text(76, y + 27, '合计', 'fg', 15, weight=600) + text(472, y + 27, f'{GET.n} B', 'fg', 16, 'end', 600)
figs['fig2'] = fig(y + 38, '取留言的请求逐行拆开，合计 75 字节', b, f'图 2　取留言的整条请求。⏎ 是每行末尾看不见的两个字节。右边是每行的字节数，加起来 {GET.n} B。')

# 图 3：网址拆开
URL = [('https', '协议', 'muted'), ('://', None, 'muted'), ('example.com', '域名', 'ok'), (':443', '端口', 'muted'), ('/api/messages', '路径', 'accent'), ('?limit=1', '参数', 'accent')]
URL_S = ''.join(p for p, _, _ in URL); cw = 460 / len(URL_S); x = 10; b = ''; mid = {}
for p, name, col in URL:
    w = cw * len(p)
    b += f'<text x="{x:.1f}" y="30" font-size="17" textLength="{w:.1f}" lengthAdjust="spacingAndGlyphs" style="fill:var(--{col});font-family:{MONO}">{esc(p)}</text>'
    if name:
        b += line(x + 2, 40, x + w - 2, 40, col, 2.5) + text(x + w/2, 60, name, col, 15, 'middle', 600); mid[name] = x + w/2
    x += w
b += box(10, 92, 178, 104, 'line', 1.5) + text(22, 116, '怎么连过去', 'fg', 15, weight=600)
b += text(22, 140, '协议：要做 TLS 握手', 'muted', 14) + text(22, 162, '域名：去问 DNS', 'ok', 14) + text(22, 184, '端口：443 可以不写', 'muted', 14)
b += box(204, 92, 268, 104, 'line', 1.5) + text(216, 116, '写进请求', 'fg', 15, weight=600)
b += mono(216, 143, 'GET /api/messages?limit=1 …', 'accent', 14) + mono(216, 169, 'Host: example.com', 'ok', 14)
b += arrow(mid['协议'], 68, mid['协议'] + 8, 90, 'muted', 1.6) + arrow(mid['域名'] - 14, 68, 150, 90, 'ok', 1.6) + arrow(mid['域名'] + 18, 68, 236, 90, 'ok', 1.6)
b += arrow(mid['路径'], 68, 330, 90, 'accent', 1.6) + arrow(mid['参数'], 68, 420, 90, 'accent', 1.6)
figs['fig3'] = fig(204, '把一个网址拆成协议、域名、端口、路径、参数，前三样决定怎么连过去，后两样抄进请求', b,
                   '图 3　一个网址拆成五段。灰和绿决定怎么连过去，蓝色两段原样抄进请求的第一行；绿色的域名用了两次。')

# 图 4：响应逐行
b, y = message(RES1, 6)
b += line(62, y + 6, 472, y + 6) + text(76, y + 27, '合计', 'fg', 15, weight=600) + text(472, y + 27, f'{RES1.n} B', 'fg', 16, 'end', 600)
figs['fig4'] = fig(y + 38, '服务器的响应逐行拆开，合计 115 字节', b, f'图 4　服务器的回答，还是同样四部分。第一行换成了状态码，正文 {RES1.nbody} B 就是留言。')

# 图 5：JSON 树
def tree_rows(v, key=None, depth=0, out=None, parent=None):
    out = [] if out is None else out
    kind = {dict: '对象', list: '数组', str: '字符串', bool: '真假', type(None): '空'}.get(type(v), '数字')
    me = len(out); out.append([depth, key, v if not isinstance(v, (dict, list)) else None, kind, parent])
    if isinstance(v, dict):
        for k, w in v.items(): tree_rows(w, k, depth + 1, out, me)
    elif isinstance(v, list):
        for i, w in enumerate(v): tree_rows(w, i, depth + 1, out, me)
    return out
def tree(rows, y0=6, lh=29, ind=34):
    s = ''; Y = lambda i: y0 + i * lh + 14
    for i, (d, k, v, kind, p) in enumerate(rows):
        x = 12 + d * ind
        if p is not None:
            px = 12 + (d - 1) * ind + 9
            s += line(px, Y(p) + 11, px, Y(i), 'line', 1.5) + line(px, Y(i), x - 2, Y(i), 'line', 1.5)
        box_ = kind in ('对象', '数组'); lab_ = '{ }' if kind == '对象' else '[ ]'
        if k is not None:
            t = f'第 {k} 个' if isinstance(k, int) else f'"{k}"'
            s += text(x + 4, Y(i) + 5, t, 'muted', 14) if isinstance(k, int) else mono(x + 4, Y(i) + 5, t, 'accent', 14)
        kx = x + 4 + (0 if k is None else (52 if isinstance(k, int) else len(t) * 8.6 + 10))
        s += mono(kx, Y(i) + 5, lab_ if box_ else dump(v), 'fg', 14, weight=600 if box_ else None)
        s += text(472, Y(i) + 5, kind, 'fg' if box_ else 'muted', 15, 'end', 600 if box_ else None)
    return s, y0 + len(rows) * lh
ROWS = tree_rows(FULL); b, y = tree(ROWS)
figs['fig5'] = fig(y + 4, '一条完整留言的 JSON 画成树，六种值各在哪', b, '图 5　同一段 JSON 画成树。蓝色是键，右边一列是值的种类；只有对象和数组下面还能再长出东西。')

# 图 6：JSON 数组 ↔ 表格
b = ''
LJ = ['[', '  {"name":"小林",', '   "body":"照片拍得真好！"},', '  {"name":"小陈",', '   "body":"求拍摄地点"}', ']']
for i, t in enumerate(LJ): b += mono(8, 30 + i * 25, t, 'fg', 13.5)
b += box(4, 36, 224, 50, 'accent', 1.6) + box(4, 87, 224, 50, 'accent', 1.6, dash='5 4')
tx = 286; tw = [62, 124]
b += text(tx + 8, 50, 'name', 'accent', 15, weight=600) + text(tx + tw[0] + 8, 50, 'body', 'accent', 15, weight=600) + line(tx, 60, tx + sum(tw), 60, 'muted', 1.5)
for i, r in enumerate((LIN, CHEN)):
    yy = 62 + i * 38
    b += text(tx + 8, yy + 25, r['name'], 'fg', 15) + text(tx + tw[0] + 8, yy + 25, r['body'], 'fg', 15)
    b += box(tx - 2, yy + 2, sum(tw) + 4, 34, 'accent', 1.6, 6, None if i == 0 else '5 4')
b += arrow(236, 61, 280, 78, 'accent', 1.8) + arrow(236, 112, 280, 116, 'accent', 1.8)
figs['fig6'] = fig(166, '数组里的两个对象对应表格的两行，键对应列名', b, '图 6　左边数组里的一个对象，就是右边的一行；键就是列名。实线框对实线框，虚线框对虚线框。')

# 图 7：POST 逐行
b, y = message(POST, 6)
b += line(62, y + 6, 472, y + 6) + text(76, y + 27, '合计', 'fg', 15, weight=600) + text(472, y + 27, f'{POST.nhead} + {POST.nbody} = {POST.n} B', 'fg', 16, 'end', 600)
figs['fig7'] = fig(y + 38, '写留言的请求逐行拆开，头部 98 字节加正文 48 字节', b, f'图 7　写留言的整条请求。比图 2 多了正文，也多了两行说明正文的头。')

# 图 8：30 个字符，48 个字节
def cells(txt, y0, cut=None, per=24, cw=19.4, x0=7, ch=34, gap=36):
    s = ''; pos = 0
    for c in txt:
        n = B(c); r, k = divmod(pos, per); x = x0 + k * cw; y = y0 + r * (ch + gap); assert k + n <= per
        col = 'fg' if cut is None or pos + n <= cut else 'warn'
        if n == 3: s += ''.join(line(x + j * cw, y + ch - 9, x + j * cw, y + ch, 'muted' if col == 'fg' else 'warn', 1) for j in (1, 2))
        s += box(x + .8, y, n * cw - 1.6, ch, 'muted' if col == 'fg' else 'warn', 1.3, 3)
        s += (mono if n == 1 else text)(x + n * cw / 2, y + 22.5, c, col, 15 if n == 1 else 17, 'middle'); pos += n
    return s, lambda p: (x0 + (p % per) * cw, y0 + (p // per) * (ch + gap))
b, at = cells(BODY, 28, CUT)
cx, cy = at(CUT)
b += line(cx, cy - 12, cx, cy + 46, 'warn', 2.6) + text(cx + 7, cy + 53, f'写成 {CUT} 就断在这里：「{CUT_CHAR}」的第 2 个字节后面', 'warn', 15)
for p, t, anc in ((0, '第 1 个字节', 'start'), (23, '24', 'end')):
    xx, yy = at(p); b += text(xx + (0 if anc == 'start' else 19.4), yy - 8, t, 'muted', 14, anc)
xx, yy = at(24); b += text(xx, yy - 8, '25', 'muted', 14); xx, yy = at(47); b += text(xx + 19.4, yy - 8, '48', 'muted', 14, 'end')
figs['fig8'] = fig(166, '正文的 30 个字符占 48 个字节，每个汉字占三格，第 30 个字节落在「片」字中间', b,
                   f'图 8　一格是一个字节。英文符号占 1 格，汉字和全角标点占 3 格。橙线是第 {CUT} 个字节的后面，它把「{CUT_CHAR}」切开了。')

# 图 9：剩下的字节连累下一条
sc = 464 / (POST.n + GET.n); X = lambda n: 8 + n * sc; b = ''
b += text(8, 20, '连接里依次到达的字节', 'muted', 15)
segs = [(0, POST.nhead, 'ok', f'起始行、头、空行 {POST.nhead}'), (POST.nhead, POST.nhead + CUT, 'fg', f'{CUT}'), (POST.nhead + CUT, POST.n, 'warn', f'{LEFT}'), (POST.n, POST.n + GET.n, 'accent', f'下一条请求 {GET.n}')]
for a, c, col, t in segs:
    b += rect(X(a) + 1, 32, (c - a) * sc - 2, 26, col, 3, .18) + box(X(a) + 1, 32, (c - a) * sc - 2, 26, col, 1.6, 3) + text((X(a) + X(c)) / 2, 50, t, col, 14, 'middle')
e = POST.nhead + CUT
b += line(X(0) + 1, 70, X(e) - 2, 70, 'fg', 1.6) + line(X(0) + 1, 65, X(0) + 1, 75, 'fg', 1.6) + line(X(e) - 2, 65, X(e) - 2, 75, 'fg', 1.6)
b += text((X(0) + X(e)) / 2, 90, f'服务器以为的第 1 条：{e} B', 'fg', 15, 'middle')
b += line(X(e) + 2, 70, 471, 70, 'warn', 1.6) + line(X(e) + 2, 65, X(e) + 2, 75, 'warn', 1.6) + line(471, 65, 471, 75, 'warn', 1.6)
b += text((X(e) + 471) / 2, 90, '服务器以为的第 2 条', 'warn', 15, 'middle')
b += text(8, 126, '它读到的「起始行」是', 'muted', 15)
b += box(8, 136, 464, 36, 'warn', 1.6) + mono(18, 159, '▯' + REST_TEXT, 'warn', 14) + mono(18 + 14 * .61 + sum(14 * (1 if ord(c) > 0x2e7f else .61) for c in REST_TEXT) + 4, 159, 'GET /api/messages HTTP/1.1', 'accent', 14)
figs['fig9'] = fig(182, '长度写成 30 之后，剩下的 18 个字节被当成下一条请求的开头', b,
                   f'图 9　长度写小了，橙色的 {LEFT} B 没人认领，粘到了下一条请求前面。▯ 是「{CUT_CHAR}」剩下的那一个字节。')

# 图 10：过关
GATES = [('读得懂吗？', '400', '看不懂'), ('有这个地址吗？', '404', '没有这个地址'), ('你是谁？', '401', '没证明身份'), ('你能办这件事吗？', '403', '身份对，但不允许'), ('是不是来得太快？', '429', '慢一点'), ('我自己没出错吧？', '500', '我这边坏了')]
b = mono(8, 22, 'POST /api/post', 'accent', 14.5); gx = 40; y0 = 40; lh = 40
b += line(gx, 30, gx, y0 + 6 * lh + 6, 'line', 3)
for i, (q, c, t) in enumerate(GATES):
    y = y0 + i * lh
    b += rect(gx - 9, y + 12, 18, 8, 'fg', 2) + text(gx + 20, y + 21, q, 'fg', 15.5)
    b += arrow(214, y + 16, 250, y + 16, 'warn', 1.8) + text(258, y + 21, c, 'warn', 17, weight=600) + text(296, y + 21, t, 'muted', 14)
y = y0 + 6 * lh; b += arrow(gx, y, gx, y + 16, 'accent', 3) + text(gx + 20, y + 14, '办成了：201', 'accent', 16, weight=600)
b += line(424, y0 + 6, 424, y0 + 5 * lh - 8, 'warn', 1.8) + text(432, y0 + 2.5 * lh - 4, '4xx', 'warn', 16, weight=600) + text(432, y0 + 2.5 * lh + 16, '你改', 'warn', 15)
b += line(424, y0 + 5 * lh + 4, 424, y0 + 6 * lh - 8, 'warn', 1.8) + text(432, y0 + 5.5 * lh - 6, '5xx', 'warn', 16, weight=600) + text(432, y0 + 5.5 * lh + 13, '我改', 'warn', 15)
figs['fig10'] = fig(y0 + 6 * lh + 28, '一条请求在服务器里依次过六道检查，每道没过各回一个状态码', b,
                    '图 10　一条请求进了门，一道一道往下过，卡在哪一道就回哪个数（先后顺序是示意，各家服务器不完全一样）。')

# 图 11：原样重发
b = ''; x0 = 152; XT = lambda t: x0 + 24 + t / 12 * 262
for t in TIMES: b += text(XT(t), 20, f'{t} s', 'muted', 14, 'middle') + line(XT(t), 28, XT(t), 28 + 4 * 46, 'line', 1, '3 4')
for i, (k, name) in enumerate(LANES):
    y = 34 + i * 46; b += text(8, y + 23, name, 'fg', 15)
    for t in TIMES:
        c = status(k, t); good = c < 300
        b += (rect(XT(t) - 22, y + 4, 44, 28, 'accent', 5) + f'<text x="{XT(t):.1f}" y="{y+23:.1f}" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">{c}</text>') if good else (
              f'<rect x="{XT(t)-22:.1f}" y="{y+4:.1f}" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/>' + text(XT(t), y + 23, str(c), 'warn', 15, 'middle'))
figs['fig11'] = fig(34 + 4 * 46 + 4, '四条请求在 0、4、8、12 秒原样重发的结果', b,
                    f'图 11　同一条请求原样发四次。上两行怎么发都一样；下两行等一等就好了（示意：限流 {LIMIT_W} s 后解除，重启用了 {RESTART} s）。')

# 图 12：超时重发，办了两次
b = text(70, 20, '小林的程序', 'fg', 16, 'middle', 600) + text(300, 20, '服务器', 'fg', 16, 'middle', 600) + text(424, 20, '小林的留言', 'muted', 15, 'middle')
b += line(70, 30, 70, 292, 'line', 2) + line(300, 30, 300, 292, 'line', 2)
def cross(x, y, r=7): return line(x - r, y - r, x + r, y + r, 'warn', 2.8) + line(x - r, y + r, x + r, y - r, 'warn', 2.8)
b += arrow(74, 48, 296, 76, 'fg') + text(185, 50, '写留言', 'fg', 15, 'middle')
b += text(424, 82, '1 条', 'fg', 16, 'middle', 600)
b += line(296, 92, 190, 105.5, 'accent', 2.2) + cross(184, 106.5) + text(238, 126, '201 丢在路上', 'warn', 15, 'middle')
b += line(56, 48, 56, 176, 'warn', 2) + text(48, 104, '一直', 'warn', 14, 'end') + text(48, 122, '没回音', 'warn', 14, 'end')
b += arrow(74, 184, 296, 212, 'fg') + text(185, 186, '原样再发一次', 'fg', 15, 'middle')
b += text(424, 218, '2 条', 'warn', 16, 'middle', 600) + arrow(296, 230, 74, 258, 'accent') + text(185, 268, '201', 'accent', 15, 'middle', 600)
b += text(424, 238, '一模一样', 'warn', 14, 'middle')
figs['fig12'] = fig(296, '写留言的响应丢了，重发一次，服务器存了两条', b, '图 12　从上往下是时间。第一次其实办成了，只是回答丢在路上；原样再发，就多出一条。')

# 图 13：密钥放哪
b = text(8, 20, '密钥写在网页里', 'warn', 16, weight=600)
def node(x, y, w, t1, t2, col='fg', k=None):
    s = box(x, y, w, 56, col, 1.7, 8) + text(x + w/2, y + 23, t1, 'fg', 15, 'middle', 600) + text(x + w/2, y + 44, t2, k or 'muted', 14, 'middle'); return s
b += node(8, 32, 146, '访问者的浏览器', '网页代码 + 密钥', 'warn', 'warn') + node(330, 32, 142, '收费的接口', '只认密钥，不认人')
b += arrow(158, 60, 326, 60, 'fg') + text(242, 52, '带着密钥', 'warn', 14, 'middle')
b += text(8, 112, '按 F12 就能看到这条请求的头，密钥也在里面。', 'warn', 15)
b += text(8, 158, '密钥留在自己的服务器上', 'accent', 16, weight=600)
b += node(8, 170, 128, '访问者的浏览器', '只有网页代码') + node(176, 170, 128, '你的服务器', '密钥在这里', 'accent', 'accent') + node(344, 170, 128, '收费的接口', '只认密钥')
b += arrow(140, 198, 172, 198, 'fg') + arrow(308, 198, 340, 198, 'fg')
b += text(156, 248, '不带密钥', 'muted', 14, 'middle') + text(324, 248, '带着密钥', 'accent', 14, 'middle')
figs['fig13'] = fig(258, '密钥写在网页里人人看得见，放在自己的服务器上再转发就看不见', b,
                    '图 13　上：密钥跟着网页发到了每个访问者手里。下：中间多一台自己的服务器，密钥只出现在它和收费接口之间。')

# 图 14：大模型调用逐行
bl = ['{"model":"' + MODEL + '",', '"max_tokens":100,', '"messages":[{"role":"user",', f'"content":"{Q1}"}}]}}']
b, y = message(L1, 6, bl, size=13.5)
b += line(62, y + 6, 472, y + 6) + text(76, y + 27, '合计', 'fg', 15, weight=600) + text(472, y + 27, f'{L1.nhead} + {L1.nbody} = {L1.n} B', 'fg', 16, 'end', 600)
figs['fig14'] = fig(y + 38, '调用一次大模型的请求逐行拆开，还是同样四部分', b, '图 14　调用一次大模型，发出去的整条请求。颜色和图 7 一样，四部分一个不多。（正文实际是一行，这里折成四行。）')

# 图 15：带不带历史
b = ''
def bubble(x, y, w, who, t, col='fg', dash=None):
    return box(x, y, w, 48, col, 1.5, 8, dash) + text(x + 10, y + 19, who, 'muted', 13) + text(x + 10, y + 39, t, 'fg', 14)
for x, title, items, ans, n, col in ((6, '只发新问题', [('user', Q2)], ['你还没有告诉过我，', '你的猫叫什么。'], L2_BAD.nbody, 'warn'), (246, '历史一起发', [('user', '我叫小林，…叫年糕。'), ('assistant', '…你的猫叫年糕。'), ('user', Q2)], [A2], L2.nbody, 'accent')):
    b += text(x, 20, title, col, 16, weight=600) + box(x, 32, 228, 184, 'line', 1.4, 10) + text(x + 12, 54, f'messages　正文共 {n} B', 'muted', 14)
    for i, (who, t) in enumerate(items):
        b += box(x + 10, 64 + i * 49, 208, 43, 'fg', 1.3, 7) + text(x + 20, 81 + i * 49, who, 'muted', 13) + text(x + 20, 100 + i * 49, t, 'fg', 14.5)
    b += arrow(x + 114, 220, x + 114, 244, col) + text(x + 114, 264, ans[0], col, 15.5, 'middle', 600)
    if len(ans) > 1: b += text(x + 114, 285, ans[1], col, 15.5, 'middle', 600)
figs['fig15'] = fig(294, '第二句话只发新问题时模型答不出，把历史一起发时答得出', b, f'图 15　同一个问题「{Q2}」。左边模型只看得到这一句；右边三条都看得到。')

# ———— 输出 ————
toy = {'host': HOST, 'chen': CHEN, 'lin': LIN, 'full': FULL, 'jerr': [[s, w] for s, w in JERR], 'jpos': JPOS, 'key': KEY, 'ver': VER, 'model': MODEL,
       'q1': Q1, 'a1': A1, 'q2': Q2, 'a2': A2, 'a2bad': A2_BAD, 'limitW': LIMIT_W, 'restart': RESTART,
       'bytes': {'get': GET.n, 'res1': RES1.n, 'post': POST.n, 'postBody': POST.nbody, 'l1': L1.n, 'l1b': L1.nbody, 'l2bad': L2_BAD.nbody, 'l2': L2.nbody}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/http-api-json/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False).replace('<', '\\u003c') + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), set(figs) ^ used
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
# 数字和单位之间用不换行空格，避免手机上断成两行；代码块不动
src = ''.join(p if p.startswith('```') else re.sub(r'(\d) (B|ms|s)(?![A-Za-z0-9])', '\\1\u00a0\\2', p) for p in re.split(r'(```.*?```)', src, flags=re.S))
(ROOT / 'src/content/blog/http-api-json.md').write_text(src, encoding='utf-8')
print({k: v for k, v in N.items() if len(v) < 40}); print('JSON 错误位置（从 0 数）', JPOS)
