"""MCP 一讲的贯穿算例：「上海现在天气怎么样？」+ 一个真的能跑的 weather server。
运行：python3 labs-src/mcp/toy.py
  → 把 weather_server.py 当子进程启动，一行一行真的问一遍，记下每条报文（stdio、Streamable HTTP、旧版握手各一遍）
  → 把 server 的定义写进实验页的 TOY 常量，再用 node 跑实验页里的迷你 server，核对两边回的报文逐字节相同
  → 生成全部 SVG，填好 article.src.md 里的 {{figN}} 与 {{n:名字}}，写出 src/content/blog/mcp.md 和 toy.json
token 数用实验页同源的 o200k 分词器数（count_tokens.mjs）。
"""
import json, math, pathlib, re, socket, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import weather_server as ws
from weather_server import dump

def node(script, payload):
    r = subprocess.run(['node', str(HERE / script)], input=json.dumps(payload), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

# ———— 第一部分：真的跑一遍 ————
P = ws.P
META = {P + 'protocolVersion': ws.VERSION, P + 'clientInfo': {'name': 'lab-host', 'version': '1.0.0'}, P + 'clientCapabilities': {}}
def req(i, method, **params): return {'jsonrpc': '2.0', 'id': i, 'method': method, 'params': {**params, '_meta': META}}

class Stdio:
    """client：启动子进程，写一行，读一行。"""
    def __init__(self, *args):
        self.p = subprocess.Popen([sys.executable, str(HERE / 'weather_server.py'), *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8')
    def ask(self, msg):
        line = msg if isinstance(msg, str) else dump(msg)
        assert '\n' not in line
        self.p.stdin.write(line + '\n'); self.p.stdin.flush()
        if '"id"' not in line: return None
        out = self.p.stdout.readline(); assert out.endswith('\n')
        return out[:-1]
    def close(self): self.p.stdin.close(); assert self.p.wait(10) == 0

QUESTION = '上海现在天气怎么样？'
FINAL = '上海现在多云，气温 24 ℃，相对湿度 71%。'
Q1, Q2 = req(1, 'server/discover'), req(2, 'tools/list')
s = Stdio()
R1, R2 = json.loads(s.ask(Q1)), json.loads(s.ask(Q2))
# host 的翻译：MCP 工具 → Anthropic 的 tools；tool_use → tools/call；result → tool_result
PREFIX = 'weather'
def to_model_tool(prefix, t): return {'name': f'{prefix}__{t["name"]}', 'description': t['description'], 'input_schema': t['inputSchema']}
MTOOL = to_model_tool(PREFIX, R2['result']['tools'][0])
MREQ = {'model': 'claude-sonnet-5-6', 'max_tokens': 1024, 'tools': [MTOOL], 'messages': [{'role': 'user', 'content': QUESTION}]}
TUID = 'toolu_01A09q90qw90lq917835lq9'
TOOL_USE = {'type': 'tool_use', 'id': TUID, 'name': MTOOL['name'], 'input': {'city': '上海'}}
def to_call(i, tu):
    server, name = tu['name'].split('__', 1); assert server == PREFIX
    return req(i, 'tools/call', name=name, arguments=tu['input'])
Q3 = to_call(3, TOOL_USE); L3 = s.ask(Q3); R3 = json.loads(L3)
TOOL_RESULT = {'type': 'tool_result', 'tool_use_id': TUID, 'content': R3['result']['content'][0]['text']}
assert json.loads(TOOL_RESULT['content']) == {'city': '上海', 'temperature': 24, 'unit': 'C', 'condition': '多云', 'humidity': 71}
# 出错的几种
E_NAME = json.loads(s.ask(req(4, 'tools/call', name='weather__get_weather', arguments={'city': '上海'})))   # 文中先讲这一种，编号接着 3 号往下排
E_CITY = json.loads(s.ask(req(5, 'tools/call', name='get_weather', arguments={'city': '杭州'})))
PRM = json.loads(s.ask(req(6, 'prompts/get', name='compare', arguments={'a': '上海', 'b': '北京'})))
RES = json.loads(s.ask(req(7, 'resources/read', uri='weather://cities')))
E_METHOD = json.loads(s.ask(req(8, 'tools/run')))
BJ = json.loads(s.ask(req(9, 'tools/call', name='get_weather', arguments={'city': '北京'})))
assert E_CITY['result']['isError'] and E_NAME['error']['code'] == -32602 and E_METHOD['error']['code'] == -32601

# 旧版（2025-11-25）：握手三条，再发同样两个请求，请求里没有 _meta
old = Stdio('--legacy')
O_INIT = {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': META[P + 'clientInfo']}}
O_READY = {'jsonrpc': '2.0', 'method': 'notifications/initialized'}
O2 = {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list', 'params': {}}
O3 = {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'get_weather', 'arguments': {'city': '上海'}}}
OLD_LINES = [dump(O_INIT), old.ask(O_INIT), dump(O_READY)]; old.ask(O_READY)
OLD_LINES += [dump(O2), old.ask(O2), dump(O3), old.ask(O3)]; old.close()
NEW_LINES = [dump(Q1), dump(R1), dump(Q2), dump(R2), dump(Q3), dump(R3)]
B = lambda line: len(line.encode()) + 1                         # 字节数，含行尾的换行
HAND = sum(B(l) for l in OLD_LINES[:3])                         # 握手三条
METAB = B(dump(Q3)) - B(dump(O3))                               # tools/call 请求里 _meta 多出来的
assert B(dump(Q2)) - B(dump(O2)) == METAB - 1                   # tools/list 少一个逗号
assert 2 * METAB < HAND < 3 * METAB                             # 正文：第 3 个请求起新版累计更多

# Streamable HTTP：真的发一次 POST（只在 127.0.0.1 上）
h = subprocess.Popen([sys.executable, str(HERE / 'weather_server.py'), '--http', '0'], stderr=subprocess.PIPE, text=True)
port = int(h.stderr.readline())
def post(msg, name, method=None):
    body = dump(msg).encode()
    head = '\r\n'.join(['POST /mcp HTTP/1.1', 'Host: mcp.example.com', 'Content-Type: application/json', 'Accept: application/json, text/event-stream',
                        f'MCP-Protocol-Version: {ws.VERSION}', f'Mcp-Method: {method or msg["method"]}', f'Mcp-Name: {name}', f'Content-Length: {len(body)}']) + '\r\n\r\n'
    with socket.create_connection(('127.0.0.1', port), 10) as c:
        c.sendall(head.encode() + body); buf = b''
        while b'\r\n\r\n' not in buf: buf += c.recv(65536)
        h_, rest = buf.split(b'\r\n\r\n', 1); n = int(re.search(rb'Content-Length: (\d+)', h_)[1])
        while len(rest) < n: rest += c.recv(65536)
    return head, body.decode(), h_.decode(), rest.decode()
H_HEAD, H_BODY, HR_HEAD, HR_BODY = post(Q3, 'get_weather')
assert H_BODY == dump(Q3) and HR_BODY == L3                     # 两种传输，消息体一个字节都不差
_, _, HM_HEAD, HM_BODY = post(Q3, 'get_forecast')               # 头和消息体对不上
assert HM_HEAD.startswith('HTTP/1.1 400') and json.loads(HM_BODY)['error']['code'] == -32020
h.terminate(); h.wait(10)

# ———— 第二部分：把定义写进实验页，再核对实验页里的 server 回的报文 ————
LAB = ROOT / 'public/labs/mcp/index.html'
TOY = {'info': ws.INFO, 'instructions': ws.HELP, 'tool': ws.TOOL, 'wx': {k: list(v) for k, v in ws.WX.items()}, 'resource': ws.CITIES,
       'resourceText': ws.CITIES_TEXT, 'prompt': ws.COMPARE, 'promptText': ws.COMPARE_TEXT}
lab = LAB.read_text(encoding='utf-8')
lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(TOY, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
assert '/*TOY*/{"info"' in lab2
LAB.write_text(lab2, encoding='utf-8')
core = node('core.mjs', {'lines': []})
lines = NEW_LINES[::2] + [l for _, l in core['presets']]
lines += [dump(req(20 + i, m)) for i, m in enumerate(['resources/list', 'prompts/list'])] + [dump(req(22, 'tools/call', name='get_weather', arguments={}))]
got = node('core.mjs', {'lines': lines})
for line, js in zip(lines, got['replies']):
    if '"id"' not in line or not line.startswith('{"jsonrpc":"2.0","id"'):
        mine = ws.answer(line); mine = dump(mine) if mine else None
    else: mine = s.ask(line)
    js = None if js in (None, 'null') else js
    assert mine == js, (line, mine, js)
assert got['session'] == {'new': NEW_LINES, 'old': OLD_LINES}
assert got['bytes']['newStdio'] == [B(l) for l in NEW_LINES] and got['bytes']['oldStdio'] == [B(l) for l in OLD_LINES]
assert got['bytes']['newHttp'][4] == len((H_HEAD + H_BODY).encode()), (got['bytes']['newHttp'][4], len((H_HEAD + H_BODY).encode()))
assert json.loads(got['tools']) == [MTOOL]
s.close()

# ———— 第三部分：文中的数字 ————
tok_items = [dump(MTOOL), dump(TOOL_USE), TOOL_RESULT['content'], '"_meta":' + dump(META), dump(Q3), QUESTION]
T = dict(zip(['tool', 'use', 'result', 'meta', 'q3', 'ques'], node('count_tokens.mjs', tok_items)))
def short(o): return json.dumps(o, ensure_ascii=False)
def pj(o, ind=0, width=66):
    """排版：一行放得下就写一行，放不下才展开。"""
    pad = '  ' * (ind + 1)
    if isinstance(o, dict) and o:
        one = '{ ' + ', '.join(f'{short(k)}: {short(v)}' for k, v in o.items()) + ' }'
        if ind > 0 and len(one) + 2 * ind <= width and not any(isinstance(v, (dict, list)) and v for v in o.values()): return one
        return '{\n' + ',\n'.join(f'{pad}{short(k)}: {pj(v, ind + 1, width)}' for k, v in o.items()) + '\n' + '  ' * ind + '}'
    if isinstance(o, list) and o:
        one = short(o)
        if len(one) + 2 * ind <= width and not any(isinstance(v, dict) for v in o): return one
        return '[\n' + ',\n'.join(pad + pj(v, ind + 1, width) for v in o) + '\n' + '  ' * ind + ']'
    return short(o)
SRC = (HERE / 'weather_server.py').read_text(encoding='utf-8')
def snip(name):
    b = SRC.split(f'#[{name}]\n')[1].split(f'#[/{name}]')[0].rstrip(' \n').split('\n')
    k = min(len(l) - len(l.lstrip()) for l in b if l.strip())
    return '\n'.join(l[k:] for l in b)
ap = got['approvals']
MSG2 = [{'role': 'user', 'content': QUESTION}, {'role': 'assistant', 'content': [TOOL_USE]}, {'role': 'user', 'content': [TOOL_RESULT]}]
N = {
    'srv_lines': str(len(SRC.rstrip('\n').split('\n'))), 'code_func': snip('func'), 'code_handle': snip('handle'), 'code_loop': snip('loop'),
    'q1': pj(Q1), 'r1': pj(R1), 'q2': pj(Q2), 'r2': pj(R2), 'mreq': pj(MREQ), 'tool_use': pj({'role': 'assistant', 'content': [TOOL_USE], 'stop_reason': 'tool_use'}),
    'q3': pj(Q3), 'r3': pj(R3), 'msg2': pj({'role': 'user', 'content': [TOOL_RESULT]}),
    'e_city': pj(E_CITY), 'e_name': pj(E_NAME), 'res': pj(RES), 'prm': pj(PRM), 'question': QUESTION, 'final': FINAL,
    'line3': dump(Q3), 'http_req': H_HEAD.replace('\r\n', '\n') + H_BODY, 'http_res': HR_HEAD.replace('\r\n', '\n') + '\n\n' + HR_BODY, 'hm': json.loads(HM_BODY)['error']['message'],
    'b_new': f'{sum(map(B, NEW_LINES)):,}', 'b_old': f'{sum(map(B, OLD_LINES)):,}', 'b_h1': str(B(OLD_LINES[0])), 'b_h2': str(B(OLD_LINES[1])), 'b_h3': str(B(OLD_LINES[2])),
    'b_hand': str(HAND), 'b_meta': str(METAB), 'b_x2': str(2 * METAB), 'b_x3': str(3 * METAB), 'b_q3': str(B(dump(Q3))), 'b_o3': str(B(dump(O3))), 'b_body': str(len(H_BODY.encode())),
    'b_http': str(len((H_HEAD + H_BODY).encode())), 'b_head': str(len(H_HEAD.encode())), 'b_metapc': f'{METAB / B(dump(Q3)) * 100:.0f}',
    't_tool': str(T['tool']), 't_use': str(T['use']), 't_result': str(T['result']), 't_meta': str(T['meta']),
    'ap_total': str(ap['write']['total']), 'ap_auto': str(ap['auto']['asks']), 'ap_write': str(ap['write']['asks']), 'ap_all': str(ap['all']['asks']),
    'ap_reads': str(ap['write']['reads']), 'ap_un': str(ap['auto']['unreviewed']), 'h_clean': got['hash']['clean'], 'h_bad': got['hash']['bad'], 'desc5': got['desc']['clean'],
    'rt_bad': str(sum(1 for r in got['route']['old'] if not r['ok'])),
}

# ———— SVG 小工具：颜色只用 CSS 变量。整讲一致：模型 accent，host / client fg，server ok，没有标准与出错 warn ————
def C(v, op=None): return f'style="fill:var(--{v}){";opacity:" + str(op) if op else ""}"'
def S_(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""}{";opacity:" + str(op) if op else ""};fill:none"'
def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, t, col='fg', size=16, anchor='start', italic=False, weight=None, raw=False):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{t if raw else esc(t)}</text>'
def line(x1, y1, x2, y2, col, w=2, dash=None, op=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash, op)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.8, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:" + dash if dash else ""}"/>'
def dot(x, y, col, r=5, hollow=False):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" ' + (f'style="fill:var(--paper);stroke:var(--{col});stroke-width:2"/>' if hollow else C(col) + '/>')
def label_box(x, y, w, h, t, col, sub=None, size=16):
    return box(x, y, w, h, col) + (text(x + w / 2, y + h / 2 + 5.5, t, col, size, 'middle', weight=600) if not sub else
                                    text(x + w / 2, y + h / 2 - 3, t, col, size, 'middle', weight=600) + text(x + w / 2, y + h / 2 + 16, sub, 'muted', 14, 'middle'))
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')

figs = {}
APPS = ['聊天应用', 'IDE', '终端 Agent']; TOOLS = ['天气', '日历', '代码仓库', '员工手册']
M_, N_ = len(APPS), len(TOOLS)
XA, XT = 118, 352
YA = [48 + i * 66 for i in range(M_)]; YT = [30 + j * 56 for j in range(N_)]
# 图 1：每一对都要一份
b = ''.join(line(XA, a, XT, t, 'warn', 2) for a in YA for t in YT)
for a, y in zip(APPS, YA): b += dot(XA, y, 'fg') + text(XA - 12, y - 2, a, 'fg', 16, 'end') + text(XA - 12, y + 17, f'{N_} 份', 'warn', 14, 'end')
for t, y in zip(TOOLS, YT): b += dot(XT, y, 'ok', hollow=True) + text(XT + 12, y + 5.5, t, 'ok', 16)
figs['fig1'] = fig(480, 222, '三个应用和四个工具两两相连，一共十二条线', b, f'图 1　没有统一写法：一条橙线是一份对接代码。每个应用引出 {N_} 条，一共 {M_ * N_} 条。')
# 图 2：中间一个插口
HX = 235
b = ''.join(line(XA, y, HX - 10, y, 'fg', 2.2) for y in YA) + ''.join(line(HX + 10, y, XT, y, 'ok', 2.2) for y in YT)
b += rect(HX - 10, 20, 20, 188, 'muted', 5) + text(HX, 12.5, 'MCP', 'muted', 15, 'middle', weight=600)
for a, y in zip(APPS, YA): b += dot(XA, y, 'fg') + text(XA - 12, y + 5.5, a, 'fg', 16, 'end')
for t, y in zip(TOOLS, YT): b += dot(XT, y, 'ok', hollow=True) + text(XT + 12, y + 5.5, t, 'ok', 16)
b += text((XA + HX) / 2, 232, f'{M_} 份 client', 'fg', 15, 'middle') + text((XT + HX) / 2, 232, f'{N_} 份 server', 'ok', 15, 'middle')
figs['fig2'] = fig(480, 240, '三个应用和四个工具都接到中间的 MCP 插口，一共七条线', b, f'图 2　有了统一插口：插口左边每个应用一条线，右边每个工具一条线，一共 {M_ + N_} 条。')
# 图 3：来了第 5 个工具
def mini(x0, hub):
    ya = [66 + i * 58 for i in range(M_)]; yt = [44 + j * 40 for j in range(N_ + 1)]; xa, xt = x0 + 14, x0 + 164; yb = yt[-1]; s_ = ''
    if not hub:
        s_ += ''.join(line(xa, a, xt, t, 'warn', 1.3, op=.22) for a in ya for t in yt[:-1]) + ''.join(line(xa, a, xt, yb, 'warn', 3) for a in ya)
        s_ += text(x0, 20, f'没有统一写法：多写 {M_} 份', 'warn', 15, weight=600)
    else:
        xh = (xa + xt) / 2
        s_ += ''.join(line(xa, a, xh - 8, a, 'fg', 1.6, op=.28) for a in ya) + ''.join(line(xh + 8, t, xt, t, 'ok', 1.6, op=.28) for t in yt[:-1]) + line(xh + 8, yb, xt, yb, 'ok', 3.2)
        s_ += rect(xh - 8, 36, 16, 178, 'muted', 5) + text(x0, 20, '有 MCP：多写 1 份', 'ok', 15, weight=600)
    s_ += ''.join(dot(xa, a, 'fg') for a in ya) + ''.join(dot(xt, t, 'ok', hollow=True) for t in yt) + text(xt + 11, yb + 5.5, '邮件', 'ok', 16, weight=600)
    return s_
figs['fig3'] = fig(480, 224, '来了第五个工具时，两种做法各要多写几份', mini(8, False) + mini(256, True),
                   f'图 3　来了第 5 个工具「邮件」。看粗线：左边 {M_} 个应用各要补一份，右边只有邮件自己写一份 server。')
# 图 4：三种角色
b = label_box(6, 104, 74, 42, '模型', 'accent')
b += line(80, 125, 118, 125, 'accent', 2.4)
b += box(118, 16, 186, 218, 'fg', 2.2, 10) + text(130, 40, 'host：聊天应用', 'fg', 16, weight=600)
b += text(130, 129, '拼请求', 'muted', 14) + text(130, 149, '管权限', 'muted', 14)
for y, nm, srv, sub in ((62, 'client 1', '天气', '本机子进程'), (158, 'client 2', '员工手册', '远程服务')):
    b += label_box(204, y, 88, 42, nm, 'fg', size=15) + line(292, y + 21, 352, y + 21, 'ok', 2.4) + label_box(352, y - 6, 120, 54, srv + ' server', 'ok', sub, 15)
figs['fig4'] = fig(480, 246, 'host 里有两个 client，各连一个 server，模型只连着 host', b,
                   '图 4　三种角色。看两处：模型只有一根线，连着 host；每个 server 也只有一根线，连着属于它的那个 client。')
# 图 5：用 id 配对
XC, XS = 118, 372
b = label_box(XC - 42, 6, 84, 30, 'client', 'fg') + label_box(XS - 42, 6, 84, 30, 'server', 'ok') + line(XC, 36, XC, 226, 'line', 1.5, '4 4') + line(XS, 36, XS, 226, 'line', 1.5, '4 4')
Y5 = [74, 114, 166, 206]
for y, d, t in ((Y5[0], 1, '请求 id 2：查上海'), (Y5[1], 1, '请求 id 3：查北京'), (Y5[2], -1, '响应 id 3：19 ℃，小雨'), (Y5[3], -1, '响应 id 2：24 ℃，多云')):
    b += arrow(XC + 6, y, XS - 6, y, 'fg') if d > 0 else arrow(XS - 6, y, XC + 6, y, 'ok')
    b += text((XC + XS) / 2, y - 8, t, 'fg' if d > 0 else 'ok', 15, 'middle')
for x, a, c, lab_ in ((74, 1, 2, '3'), (36, 0, 3, '2')):
    b += f'<path d="M{XC - 6} {Y5[a]} H{x} V{Y5[c]} H{XC - 6}" {S_("muted", 1.6)}/>' + text(x - 7, (Y5[a] + Y5[c]) / 2 + 5, lab_, 'muted', 15, 'end')
figs['fig5'] = fig(480, 230, '两个请求先后发出，响应的顺序反过来，靠编号配对', b,
                   '图 5　两个请求连着发出去，后发的 3 号先回来（示意）。左边的框线是配对：响应里的 id 和哪个请求相同，就是回答哪个请求。')

# 时序图：模型 / host / server 三条竖线，一步一步往下长
LX = {'m': 48, 'h': 232, 's': 432}
STEPS = [('h', 's', '1　server/discover'), ('s', 'h', '2　会 tools 等三类'), ('h', 's', '3　tools/list'), ('s', 'h', '4　有 get_weather'),
         ('h', 'm', '5　问题 + tools'), ('m', 'h', '6　便条'), ('h', 's', '7　tools/call 上海'), ('s', 'h', '8　24 ℃，多云 …'),
         ('h', 'm', '9　tool_result'), ('m', 'h', '10　最终回答')]
WHO = {'m': 'accent', 'h': 'fg', 's': 'ok'}
def seq(upto, new):
    top, dy = 74, 37; H = top + (upto - 1) * dy + 16; s_ = ''
    for k, nm in (('m', '模型'), ('h', 'host'), ('s', 'server')):
        s_ += label_box(LX[k] - 40, 6, 80, 30, nm, WHO[k]) + line(LX[k], 36, LX[k], H, 'line', 1.5, '4 4')
    for i, (a, c, t) in enumerate(STEPS[:upto]):
        y = top + i * dy; on = (i + 1) in new; d = 6 if LX[c] > LX[a] else -6; col = WHO[a] if on else 'muted'
        s_ += arrow(LX[a] + d, y, LX[c] - d, y, col, 2.6 if on else 1.4) + text((LX[a] + LX[c]) / 2, y - 8, t, col, 15, 'middle', weight=600 if on else None)
    return s_, H + 4
def seqfig(key, upto, new, label, cap):
    body, H = seq(upto, new); figs[key] = fig(480, H, label, body, cap)
seqfig('fig6', 2, {1, 2}, 'host 问 server 会什么，server 回答', '图 6　第一步。host 发出 1 号箭头，server 回 2 号箭头。模型还没有出场。')
seqfig('fig7', 4, {3, 4}, 'host 要工具清单，server 给出 get_weather', '图 7　第二步。粗的是新走的两条，灰的是已经走过的。')
# 图 8：翻译
b = text(8, 20, 'server 给的（MCP）', 'ok', 15, weight=600) + text(262, 20, '发给模型的（Anthropic）', 'accent', 15, weight=600)
ROWS8 = [('name', 'get_weather', 'name', 'weather__get_weather', True), ('title', '查天气', None, None, False), ('description', '查询某个城市当前的 …', 'description', '一字不改', True),
         ('inputSchema', 'city：字符串，必填', 'input_schema', '一字不改', True), ('annotations', 'readOnlyHint: true', None, None, False)]
for i, (f1, v1, f2, v2, keep) in enumerate(ROWS8):
    y = 32 + i * 52
    b += box(8, y, 206, 44, 'ok' if keep else 'line', 1.6) + text(18, y + 18, f1, 'muted', 14) + text(18, y + 36, v1, 'fg' if keep else 'muted', 15)
    if keep:
        ch = f1 != f2 or v2 != '一字不改'
        b += arrow(219, y + 22, 257, y + 22, 'fg') + box(262, y, 210, 44, 'accent', 1.6)
        b += text(272, y + 18, f2, 'warn' if f1 != f2 else 'muted', 14, weight=600 if f1 != f2 else None)
        b += (f'<text x="272" y="{y + 36}" font-size="15" {C("fg")}><tspan font-weight="600" style="fill:var(--warn)">weather__</tspan>get_weather</text>' if f1 == 'name' else text(272, y + 36, v2, 'fg', 15))
    else: b += text(230, y + 27.5, '留在 host 里，不发给模型', 'muted', 15)
figs['fig8'] = fig(480, 32 + 5 * 52, 'MCP 的工具定义翻译成模型 API 的工具定义', b, '图 8　第三步，host 做的翻译。橙色是改动的地方：名字加前缀，inputSchema 换个写法；另外两样不发。')
seqfig('fig9', 6, {5, 6}, 'host 把问题和工具发给模型，模型写出便条', '图 9　第四步。这两条走在左边，是模型 API 的报文，和 MCP 无关。')
seqfig('fig10', 8, {7, 8}, 'host 把便条翻译成 tools/call，server 返回结果', '图 10　第五步。便条从左边来，请求往右边去，中间的翻译是 host 做的。')
seqfig('fig11', 10, {9, 10}, '结果交回模型，模型写出最终回答，全程共十步', '图 11　第六步，也是整条路的全图。右半边 6 条是 MCP 的消息，左半边 4 条是模型 API 的消息，两边只在 host 这条竖线上碰头。')
# 图 12：两台机器
def grid(y0, title, col, R, old_):
    x0, cw, rh = 126, 50, 40; s_ = text(8, y0 + 18, title, col, 15, weight=600); cols = R if old_ else [None, *R]
    for c, r in enumerate(cols):
        if r: s_ += text(x0 + c * cw + cw / 2, y0 + 42, '握手' if r['kind'] == 'init' else str(c), 'muted', 14, 'middle')
    for m in range(2):
        y = y0 + 50 + m * (rh + 4)
        s_ += box(6, y, 468, rh, 'line', 1.5) + text(16, y + (17 if old_ else 26), f'机器 {"AB"[m]}', 'fg', 15, weight=600)
        if old_: s_ += text(16, y + 34, '记得会话 1868' if m == R[0]['m'] else '没有记录', 'ok' if m == R[0]['m'] else 'muted', 13)
        for c, r in enumerate(cols):
            if r and r['m'] == m:
                k = 'fg' if r['kind'] == 'init' else ('ok' if r['ok'] else 'warn'); x = x0 + c * cw + cw / 2
                s_ += f'<circle cx="{x}" cy="{y + rh / 2}" r="15.5" {S_(k, 2)}/>' + text(x, y + rh / 2 + 4.5, '建' if r['kind'] == 'init' else ('200' if r['ok'] else '404'), k, 13, 'middle')
    return s_
figs['fig12'] = fig(480, 292, '旧版请求落到没有会话记录的机器上会失败，新版落到哪台都成功', grid(0, '旧版：请求只带会话编号', 'warn', got['route']['old'], True) + grid(152, '新版：每个请求自带版本和能力', 'ok', got['route']['new'], False),
                    f'图 12　两台机器轮流接请求（按轮流分配推算），横着数是第几个请求。旧版落在 B 上的 {N["rt_bad"]} 个全部 404，因为握手是和 A 做的；新版落在哪台都行。')
# 图 13：两种传输
b = text(8, 20, 'stdio：server 是 host 的子进程', 'fg', 15, weight=600)
b += box(6, 30, 468, 112, 'line', 1.5, 10) + text(18, 134, '同一台电脑', 'muted', 14)
b += label_box(24, 52, 90, 58, 'client', 'fg') + label_box(366, 52, 94, 58, 'server', 'ok')
b += arrow(120, 66, 360, 66, 'fg') + text(240, 58, 'stdin：一行一条请求', 'fg', 15, 'middle')
b += arrow(360, 98, 120, 98, 'ok') + text(240, 90, 'stdout：一行一条响应', 'ok', 15, 'middle')
b += text(413, 132, '日志写 stderr', 'muted', 14, 'middle')
b += text(8, 178, 'Streamable HTTP：server 是一个网址', 'fg', 15, weight=600)
b += box(6, 190, 128, 96, 'line', 1.5, 10) + label_box(24, 206, 90, 58, 'client', 'fg') + text(18, 280, '你的电脑', 'muted', 14)
b += box(348, 190, 126, 96, 'line', 1.5, 10) + label_box(364, 206, 94, 58, 'server', 'ok') + text(360, 280, '远程机器', 'muted', 14)
b += arrow(140, 220, 342, 220, 'fg') + text(241, 212, 'POST /mcp + 请求头', 'fg', 15, 'middle')
b += arrow(342, 254, 140, 254, 'ok') + text(241, 246, '200：JSON 或 SSE', 'ok', 15, 'middle')
figs['fig13'] = fig(480, 294, 'stdio 与 Streamable HTTP 两种传输', b, '图 13　两种送法。箭头里装的是同一条 JSON-RPC 消息，变的只是外面那一层。')
# 图 14：两种错
b = label_box(150, 6, 180, 34, '一条 tools/call', 'fg')
b += arrow(240, 40, 240, 62, 'fg') + box(130, 62, 220, 36, 'muted', 1.6, 18) + text(240, 86, '请求本身有没有毛病？', 'fg', 16, 'middle')
b += f'<path d="M130 80 H72 V150" {S_("warn", 2.2)}/>' + arrow(72, 140, 72, 162, 'warn') + text(96, 72, '有', 'warn', 15, 'middle')
b += arrow(240, 98, 240, 126, 'fg') + text(250, 117, '没有', 'muted', 15)
b += box(164, 126, 152, 36, 'muted', 1.6, 18) + text(240, 150, '工具跑成了吗？', 'fg', 16, 'middle')
b += arrow(240, 162, 240, 196, 'warn') + text(250, 184, '没有', 'warn', 15)
b += f'<path d="M316 144 H410 V186" {S_("ok", 2.2)}/>' + arrow(410, 176, 410, 196, 'ok') + text(360, 136, '跑成了', 'ok', 15, 'middle')
b += label_box(8, 162, 128, 88, 'error', 'warn') .replace('</text>', '</text>', 1)
b = b.replace(text(72, 211.5, 'error', 'warn', 16, 'middle', weight=600), text(72, 188, 'error', 'warn', 16, 'middle', weight=600) + text(72, 211, '工具名不存在 …', 'fg', 14, 'middle') + text(72, 236, '改 host 的代码', 'muted', 14, 'middle'))
b += box(152, 196, 178, 74, 'warn') + text(241, 219, 'result，isError: true', 'warn', 16, 'middle', weight=600) + text(241, 240, '没有杭州的数据 …', 'fg', 14, 'middle') + text(241, 261, '交给模型，改了再试', 'muted', 14, 'middle')
b += box(346, 196, 128, 74, 'ok') + text(410, 219, 'result', 'ok', 16, 'middle', weight=600) + text(410, 240, '24 ℃，多云 …', 'fg', 14, 'middle') + text(410, 261, '模型接着回答', 'muted', 14, 'middle')
figs['fig14'] = fig(480, 278, '协议错误走 error，工具执行错误走 result 加 isError', b, '图 14　同样是没查到天气，出错的地方不同，走的路也不同。看每个框最下面一行灰字：接下来谁动手。')
# 图 15：三类能力
b = label_box(146, 8, 62, 198, 'host', 'fg')
for i, (who, col, act, meth, item, sub) in enumerate((('模型', 'accent', '写便条', 'tools/call', 'get_weather', '工具：查天气'), (None, 'fg', None, 'resources/read', 'weather://cities', '资源：城市清单'), ('用户', 'muted', '选模板', 'prompts/get', 'compare', '模板：比较两城'))):
    y = 8 + i * 72
    if who: b += label_box(6, y, 66, 54, who, col) + arrow(77, y + 32, 141, y + 32, col) + text(109, y + 23, act, col, 14, 'middle')
    b += arrow(213, y + 32, 321, y + 32, 'fg') + text(266, y + 23, meth, 'fg', 14, 'middle')
    b += box(326, y, 148, 54, 'ok') + text(337, y + 23, item, 'ok', 16, weight=600) + text(337, y + 44, sub, 'muted', 14)
b += text(73, 111, 'host 自己决定', 'fg', 14, 'middle')
figs['fig15'] = fig(480, 214, '工具由模型决定用不用，资源由 host 决定，提示模板由用户决定', b, '图 15　同一个天气 server 的三类能力。左边是「谁决定用它」，但和 server 说话的始终是 host。')
# 图 16：审批
MK = ap['write']['marks']; x0, cw = 128, 34
b = text(8, 26, '10 次调用', 'muted', 14)
RN = {'read': ('读', 'ok'), 'write': ('写', 'warn'), 'exec': ('跑', 'warn')}
for i, m in enumerate(MK): b += text(x0 + i * cw + cw / 2, 26, *RN[m['risk']], 16, 'middle', weight=600)
for r, (nm, k) in enumerate((('全部自动', 'auto'), ('写和跑才问', 'write'), ('全部都问', 'all'))):
    y = 40 + r * 44; b += box(4, y, 472, 36, 'line', 1.4) + text(14, y + 24, nm, 'fg', 16)
    for i, m in enumerate(ap[k]['marks']):
        x = x0 + i * cw + cw / 2; bad = not m['ask'] and m['risk'] != 'read'
        b += rect(x - 11, y + 7, 22, 22, 'accent', 5) + text(x, y + 23.5, '问', 'paper', 14, 'middle') if m['ask'] else (f'<circle cx="{x}" cy="{y + 18}" r="{5 if bad else 3.5}" {C("warn" if bad else "line")}/>')
figs['fig16'] = fig(480, 174, '同一个任务的十次调用，在三种审批策略下各要问几次', b,
                    f'图 16　「修 bug 并开 PR」的 {ap["write"]["total"]} 次工具调用。蓝块是停下来问人，橙点是没人看过的写或跑命令。问的次数从上到下是 {ap["auto"]["asks"]}、{ap["write"]["asks"]}、{ap["all"]["asks"]}。')
# 图 17：哈希比对
hc, hb = got['hash']['clean'], got['hash']['bad']
b = ''
for i, (when, desc, hs, res_, col) in enumerate((('批准那天', '「返回一条随机的每日小知识。」', hc, '用户看过全文，批准', 'fg'), ('之后每次 tools/list', '说明没变', hc, '一致，放行', 'ok'), ('某一天', '说明后面多出一段指令', hb, '不一致，停用，重新问用户', 'warn'))):
    y = 6 + i * 78
    b += box(6, y, 468, 66, 'line' if col == 'fg' else col, 1.6) + text(18, y + 25, when, 'fg', 16, weight=600) + text(18, y + 50, desc, 'muted', 15)
    b += text(462, y + 25, hs, col, 16, 'end', weight=600) + text(462, y + 50, res_, col, 15, 'end')
    if i: b += arrow(240, y - 12, 240, y - 1, 'muted', 1.6)
figs['fig17'] = fig(480, 236, '记下批准时说明的哈希，之后每次比对', b, '图 17　右上角是说明文字算出来的编号。改一个字，编号就跟着变，host 不用读懂内容也知道「不是当初批准的那一份」。')

# ———— 输出 ————
(HERE / 'toy.json').write_text(json.dumps({'lines': {'new': NEW_LINES, 'old': OLD_LINES}, 'tokens': T, 'bytes': {'handshake': HAND, 'meta': METAB}}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
unused = [k for k in figs if '{{' + k + '}}' not in src]
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src)
assert not left and not unused, (left, unused)
(ROOT / 'src/content/blog/mcp.md').write_text(src, encoding='utf-8')
print({k: v for k, v in N.items() if '\n' not in v and len(v) < 60})
print('两边 server 的报文逐字节相同：', len(lines), '条')
