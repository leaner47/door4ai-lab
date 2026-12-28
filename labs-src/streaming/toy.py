"""流式输出一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/streaming/toy.py（只用标准库；需要 node 跑分词器和接收代码）
  → 生成 src/content/blog/streaming.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/streaming/toy.json，并填进实验页 /*TOY*/…/*END*/ 之间
句子、便条和 token 数沿用工具调用一讲（labs-src/tool-calling/toy.json）；时间是示意数，取整是为了好算。
接收代码 client.js 就是文章里那一段，由 run.mjs 真的跑一遍。
"""
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
def node(script, payload):
    r = subprocess.run(['node', str(HERE / script)], input=json.dumps(payload), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

# ———— 第一部分：句子和 token ————
TC = json.loads((ROOT / 'labs-src/tool-calling/toy.json').read_text())
ANS = '上海现在多云，气温 24 ℃，相对湿度 71%。'
CALL_JSON = '{"city": "上海"}'
MD = '气温 **24 ℃**'
r_ans, r_call, r_md = node('tokens.mjs', [ANS, CALL_JSON, MD])
PIECES = [p for p, _ in r_ans['pieces']]; NVIS = r_ans['n']
assert len(PIECES) == NVIS == 18
N_OUT = NVIS + 1                                         # 加上结尾的 <|im_end|>
assert N_OUT == TC['tokens']['final']
JP = [p for p, _ in r_call['pieces']]
P_IN = TC['tokens']['req2']; P_REQ1 = TC['tokens']['req1']; N_CALL = TC['tokens']['call']

# ———— 第二部分：时间（示意） ————
QUEUE = 246; T_READ = 1; TPOT = 50                       # ms
TTFT = QUEUE + P_IN * T_READ
assert TTFT == 500
at = lambda k, ttft=TTFT: ttft + (k - 1) * TPOT           # 第 k 个 token 写完的时刻
END = at(N_OUT); LAST = at(NVIS)
shown_at = lambda t: ''.join(PIECES[:max(0, min(NVIS, (t - TTFT) // TPOT + 1))]) if t >= TTFT else ''
CASES = [('问得短，答得短', P_IN, N_OUT), ('答得长', P_IN, 500), ('问得长', 20000, N_OUT)]
def case(p, n): a = QUEUE + p * T_READ; return a, a + (n - 1) * TPOT

# Agent：先写便条，工具查 320 ms，再写回答
TOOL_MS = 320
A1 = QUEUE + P_REQ1 * T_READ                              # 第一次请求的首 token
CP = TC['callPieces']; NAME_K = CP.index('_weather') + 1  # 工具名写完是第几个 token
A_NAME = at(NAME_K, A1); A_CALL = at(N_CALL, A1); A_TOOL = A_CALL + TOOL_MS
A_FIRST = A_TOOL + TTFT; A_END = A_FIRST + (N_OUT - 1) * TPOT

# ———— 第三部分：SSE 报文 ————
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
ev = lambda name, o: f'event: {name}\ndata: {J({"type": name, **o})}\n\n'
delta = lambda s: ev('content_block_delta', {'index': 0, 'delta': {'type': 'text_delta', 'text': s}})
EV = [ev('message_start', {'message': {'id': 'msg_01', 'type': 'message', 'role': 'assistant', 'content': [], 'model': 'claude-sonnet-5-5',
                                       'stop_reason': None, 'stop_sequence': None, 'usage': {'input_tokens': P_IN, 'output_tokens': 1}}}),
      ev('content_block_start', {'index': 0, 'content_block': {'type': 'text', 'text': ''}}), ev('ping', {})]
EV += [delta(p) for p in PIECES]
EV += [ev('content_block_stop', {'index': 0}),
       ev('message_delta', {'delta': {'stop_reason': 'end_turn', 'stop_sequence': None}, 'usage': {'output_tokens': N_OUT}}), ev('message_stop', {})]
FULL = ''.join(EV); nb = lambda s: len(s.encode())
B_FULL = nb(FULL); B_ANS = nb(ANS); B_DELTA = nb(delta('上海'))
N3 = sum(1 for c in ANS if len(c.encode()) == 3); INNER = 2 * N3
P_CUT = INNER / (B_FULL - 1); P_CUT10 = 1 - (1 - P_CUT) ** 10
# OpenAI Chat Completions：同一句话
def oai(d, fin=None):
    return 'data: ' + J({'id': 'chatcmpl-123', 'object': 'chat.completion.chunk', 'created': 1798423200, 'model': 'gpt-6.2-sol',
                         'choices': [{'index': 0, 'delta': d, 'logprobs': None, 'finish_reason': fin}]})
OAI = [oai({'role': 'assistant', 'content': ''}), oai({'content': '上海'}), oai({'content': '现在'}), oai({}, 'stop'), 'data: [DONE]']

# ———— 第四部分：两个事件切成三块。第一刀切在「海」的第 2、3 个字节之间，第二刀切在第二个事件的 JSON 中间 ————
TWO = delta(PIECES[0]) + delta(PIECES[1])
CUT1 = nb(TWO[:TWO.index('海')]) + 2
CUT2 = nb(delta(PIECES[0])) + nb(delta(PIECES[1])[:delta(PIECES[1]).index('text_delta') + len('text_del')])
RUN = node('run.mjs', {'stream': TWO, 'cuts': [CUT1, CUT2], 'json': JP, 'full': FULL})
ST = RUN['steps']
assert RUN['shown'] == ['上海', '现在'] and RUN['oneByOne'] == ANS, RUN
assert [s['evs'] for s in ST] == [[], ['上海'], ['现在']] and ST[2]['after'] == ''
assert RUN['parse'] == [False] * (len(JP) - 1) + [True]
HAI = ['E6', 'B5', 'B7']; assert '海'.encode().hex().upper() == ''.join(HAI)
SHANG = ['E4', 'B8', '8A']; assert '上'.encode().hex().upper() == ''.join(SHANG)

# ———— 第五部分：取消 ————
STOP = 920; LAG = 200
K_SHOWN = (STOP - TTFT) // TPOT + 1; K_GEN = (STOP + LAG - TTFT) // TPOT + 1
SCREEN_STOP = ''.join(PIECES[:K_SHOWN])

# ———— 文中用到的数字 ————
c_ = lambda v: f'{v:,}'
s2 = lambda ms: f'{ms / 1000:.2f}'
LL_READ = 0.194; LL_WRITE = 15.9                          # 硬件一讲：Llama-3-8B 在 RTX 4090 上，算一个 token / 搬一遍参数，ms
CPS = 1000 / TPOT * len(ANS) / NVIS; ORAL = 295 / 60
(ca, cb), (cc, cd), (ce, cf) = [case(p, n) for _, p, n in CASES]
N = {
    'p_in': P_IN, 'nvis': NVIS, 'nout': N_OUT, 'queue': QUEUE, 'pread': P_IN * T_READ, 'tpot': TPOT, 'ttft': TTFT, 'last': c_(LAST), 'end': c_(END),
    'saved': END - TTFT, 't2': at(2), 't9': at(9), 'gap': f'{N_OUT - 1} \\times {TPOT} = {(N_OUT - 1) * TPOT}',
    'long_total': c_(cd), 'long_total_s': s2(cd), 'long_saved_s': s2(cd - cc), 'big_ttft': c_(ce), 'big_ttft_s': s2(ce), 'big_total': c_(cf), 'big_total_s': s2(cf),
    'fast_total': c_(TTFT + 499 * 10), 'fast_saved_s': s2(499 * 10),
    'll_read': LL_READ, 'll_write': LL_WRITE, 'll_ratio': round(LL_WRITE / LL_READ), 'my_ratio': TPOT // T_READ,
    'chars': len(ANS), 'tps': 1000 // TPOT, 'cps': f'{CPS:.1f}', 'cpt': f'{len(ANS) / NVIS:.2f}', 'oral': f'{ORAL:.1f}', 'cps_x': f'{CPS / ORAL:.1f}',
    'req1': P_REQ1, 'ncall': N_CALL, 'a1': A1, 'name_k': NAME_K, 'a_name': A_NAME, 'a_call': c_(A_CALL), 'a_tool': c_(A_TOOL), 'a_first': c_(A_FIRST), 'a_end': c_(A_END), 'tool_ms': TOOL_MS,
    'a_slow_first': c_(A_FIRST - TOOL_MS + 3000), 'a_slow_gap': c_(A_FIRST - TOOL_MS + 3000 - A_NAME), 'a_gap': c_(A_FIRST - A_NAME),
    'nev': len(EV), 'nskip': NVIS - 3 - 1, 'b_full': c_(B_FULL), 'b_ans': B_ANS, 'b_ratio': round(B_FULL / B_ANS), 'b_delta': B_DELTA,
    'n3': N3, 'inner': INNER, 'npos': c_(B_FULL - 1), 'pcut': f'{P_CUT * 100:.1f}', 'pcut_d': f'{P_CUT:.4f}', 'pcut10': f'{P_CUT10 * 100:.0f}', 'pcut10_d': f'{P_CUT10:.2f}',
    'b1': ST[0]['bytes'], 'b2': ST[1]['bytes'], 'b3': ST[2]['bytes'], 'b_two': nb(TWO), 'outB': RUN['outB'], 'failA': RUN['failA'],
    'njson': len(JP), 'stop': STOP, 'lag': LAG, 'k_shown': K_SHOWN, 'k_gen': K_GEN, 'k_waste': K_GEN - K_SHOWN, 'k_saved': N_OUT - K_GEN, 'stop_lag': c_(STOP + LAG), 'screen_stop': SCREEN_STOP,
    'sse_head': ''.join(EV[:6]).rstrip('\n'), 'sse_tail': ''.join(EV[-4:]).rstrip('\n'), 'oai': '\n\n'.join(OAI),
    'client': (HERE / 'client.js').read_text(encoding='utf-8').rstrip('\n'),
    'chunk1': ST[0]['got'], 'chunk2': RUN['chunkText'][1], 'chunk3': RUN['chunkText'][2],
    'tool_sse': (ev('content_block_start', {'index': 0, 'content_block': {'type': 'tool_use', 'id': 'toolu_01', 'name': 'get_weather', 'input': {}}})
                 + ''.join(ev('content_block_delta', {'index': 0, 'delta': {'type': 'input_json_delta', 'partial_json': p}}) for p in JP[:2])).rstrip('\n'),
    'tool_sse_end': (ev('content_block_stop', {'index': 0}) + ev('message_delta', {'delta': {'stop_reason': 'tool_use', 'stop_sequence': None}, 'usage': {'output_tokens': N_CALL}})).rstrip('\n'),
}

N['screen_full'] = ANS; N['njson5'] = len(JP) - 1; N['cpt'] = f'{len(ANS) / NVIS:.2f}'
for k in ('last', 'end', 'long_total', 'big_ttft', 'big_total', 'fast_total', 'a_call', 'a_tool', 'a_first', 'a_slow_first', 'stop_lag', 'npos'): N[k + '_m'] = str(N[k]).replace(',', '{,}')

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'fill:var(--{v})'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None, mono=False, raw=False):
    st = C(col) + (';font-family:var(--mono)' if mono else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} xml:space="preserve" style="{st}">{s if raw else esc(s)}</text>'
def span(s, col, weight=None): return f'<tspan style="{C(col)}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""}>{esc(s)}</tspan>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" style="stroke:var(--{col});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""}"/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{h:.1f}" rx="{rx}" style="{C(col)}{f";fill-opacity:{op}" if op else ""}"/>'
def box(x, y, w, h, col='line', sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:" + dash if dash else ""}"/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" style="{C(col)}"/>'
def tri(x, y, col): return f'<path d="M{x:.1f} {y:.1f} l-6 10 h12 z" style="{C(col)}"/>'
def fig(w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
vis = lambda s: s.replace(' ', '␣').replace('\n', '↵')
def mw(s, size=13): return sum(size if ord(c) > 0x2e7f else size * 0.602 for c in s)   # 等宽字体的宽度
figs = {}

# 图 1：服务器做的事
X = lambda t: 20 + t * 440 / 1500
b = rect(X(0), 46, X(QUEUE) - X(0), 28, 'line') + rect(X(QUEUE), 46, X(TTFT) - X(QUEUE), 28, 'muted')
b += text(X(QUEUE / 2), 34, '排队', 'muted', 15, 'middle') + text(X((QUEUE + TTFT) / 2), 34, '读入', 'muted', 15, 'middle')
b += text(X((TTFT + END) / 2), 34, f'一个一个写，每 {TPOT} ms 一个', 'accent', 15, 'middle')
b += line(X(TTFT), 60, X(END), 60, 'line', 1.5)
for k in range(1, N_OUT + 1): b += line(X(at(k)), 46, X(at(k)), 74, 'accent', 4)
b += text(X(QUEUE / 2), 94, f'{QUEUE} ms', 'muted', 15, 'middle') + text(X((QUEUE + TTFT) / 2) - 6, 94, f'{P_IN} ms', 'muted', 15, 'middle')
b += tri(X(TTFT), 78, 'accent') + tri(X(END), 78, 'accent')
b += text(X(TTFT) - 8, 116, f'{TTFT} ms：第 1 个', 'accent', 15) + text(X(END) + 8, 116, f'{END:,} ms：第 {N_OUT} 个', 'accent', 15, 'end')
figs['fig1'] = fig(480, 128, '服务器处理一次请求的时间线：排队、读入、逐个写出', b,
                   f'图 1　服务器做的事。灰色两段在等和读；从 {TTFT} ms 开始，每条蓝线是写完一个 token 的时刻，一共 {N_OUT} 条。')

# 图 2：阶梯图，每个 token 什么时候到
X = lambda t: 34 + (t - TTFT) * 0.378; Y = lambda k: 22 + (k - 1) * 17
yb = Y(NVIS) + 20
b = line(X(TTFT) - 14, yb, 466, yb)
for t in (500, 800, 1100, 1400): b += line(X(t), yb, X(t), yb + 5, 'muted') + text(X(t), yb + 21, f'{t:,} ms', 'muted', 14, 'middle')
b += line(X(END), 8, X(END), yb, 'warn', 3)
b += text(X(END) - 10, 24, '不开流式：', 'warn', 15, 'end', 600) + text(X(END) - 10, 45, f'{END:,} ms 整句一次到', 'warn', 15, 'end')
b += text(22, yb - 38, '开流式：', 'accent', 15, 'start', 600) + text(22, yb - 17, f'{TTFT} ms 起，每 {TPOT} ms 到一个', 'accent', 15)
for k, p in enumerate(PIECES, 1):
    b += f'<circle cx="{X(at(k)):.1f}" cy="{Y(k) - 5:.1f}" r="4" style="{C("accent")}"/>' + (text(X(at(k)) - 9, Y(k), vis(p), 'fg', 15, 'end') if k == NVIS else text(X(at(k)) + 9, Y(k), vis(p), 'fg', 15))
figs['fig2'] = fig(480, yb + 32, '每个 token 到达屏幕的时刻', b,
                   f'图 2　横轴是时间，每个蓝点是一个 token 送到的时刻（␣ 是空格）。橙线是不开流式时整句话到达的时刻。')

# 图 3：四个时刻的屏幕
b = text(168, 20, '不开流式', 'warn', 15, 'middle', 600) + text(374, 20, '开流式', 'accent', 15, 'middle', 600)
TS = (600, 900, 1200, 1400)
for i, t in enumerate(TS):
    y = 32 + i * 62
    b += text(60, y + 32, f'{t:,}', 'muted', 15, 'end') + box(72, y, 192, 52, 'warn' if t >= END else 'line') + box(274, y, 200, 52, 'accent')
    def two(x, s):
        i_ = s.find('，') + 1
        ls = [s[:i_], s[i_:]] if i_ and s[i_:] else [s]
        return ''.join(text(x, y + (32 if len(ls) == 1 else 22 + 20 * j), l, 'fg', 14) for j, l in enumerate(ls))
    b += two(80, ANS) if t >= END else text(168, y + 31, '（还在等）', 'muted', 14, 'middle')
    b += two(282, shown_at(t))
figs['fig3'] = fig(480, 32 + 4 * 62, '四个时刻两种方式下屏幕上的内容', b, '图 3　左边的数字是时刻（ms）。同一时刻，两块屏幕上各有什么。')

# 图 4：三种情况
b = ''; mxs = 26000; X = lambda t: 14 + t * 452 / mxs
for i, (name, p, n) in enumerate(CASES):
    y = 8 + i * 88; a, e = case(p, n)
    b += text(14, y + 14, f'{name}：读 {p:,} 个，写 {n} 个', 'fg', 15)
    b += rect(X(0), y + 24, X(a) - X(0), 22, 'muted', 2) + rect(X(a), y + 24, X(e) - X(a), 22, 'accent', 2)
    b += tri(X(a), y + 48, 'accent') + tri(X(e), y + 48, 'warn')
    if i == 0: b += text(X(e) + 14, y + 41, f'流式 {s2(a)} s　', 'accent', 15) + text(X(e) + 110, y + 41, f'不开流式 {s2(e)} s', 'warn', 15)
    elif i == 1: b += text(X(a) + 12, y + 62, f'流式 {s2(a)} s', 'accent', 15) + text(X(e) - 12, y + 62, f'不开流式 {s2(e)} s', 'warn', 15, 'end')
    else: b += text(X(a) - 12, y + 62, span(f'流式 {s2(a)} s', 'accent') + span('　', 'fg') + span(f'不开流式 {s2(e)} s', 'warn'), 'fg', 15, 'end', raw=True)
figs['fig4'] = fig(480, 8 + 3 * 88 - 14, '三种情况下看到第一个字的时刻', b,
                   '图 4　三种情况用同一把时间尺。灰色是排队加读入，蓝色是写。蓝三角：开流式时看到第一个字；橙三角：不开流式时看到第一个字。')

# 图 5：Agent 的第一个字
X = lambda t: 58 + t * 408 / 3200
def run(t0, ttft_end, n):
    s = rect(X(t0), 22, X(ttft_end) - X(t0), 24, 'muted')
    for k in range(1, n + 1): s += line(X(at(k, ttft_end)), 22, X(at(k, ttft_end)), 46, 'accent', 2.4)
    return s
b = text(48, 39, '模型', 'accent', 15, 'end', 600) + text(48, 87, '工具', 'ok', 15, 'end', 600) + text(48, 137, '屏幕', 'fg', 15, 'end', 600)
b += run(0, A1, N_CALL) + run(A_TOOL, A_FIRST, N_OUT)
b += text(X((A1 + A_CALL) / 2), 14, f'便条 {N_CALL} 个', 'accent', 14, 'middle') + text(X((A_FIRST + A_END) / 2), 14, f'回答 {N_OUT} 个', 'accent', 14, 'middle')
b += rect(X(A_CALL), 70, X(A_TOOL) - X(A_CALL), 24, 'ok') + text(X(A_TOOL) + 8, 87, f'查天气 {TOOL_MS} ms', 'ok', 14)
b += box(X(0), 118, X(A_NAME) - X(0) - 3, 30, 'line', 1.5, 4, '4 4') + text(X(A_NAME / 2), 138, '空白', 'muted', 14, 'middle')
b += box(X(A_NAME), 118, X(A_FIRST) - X(A_NAME) - 3, 30, 'muted', 1.6, 4) + text(X((A_NAME + A_FIRST) / 2), 138, '正在查天气…', 'fg', 14, 'middle')
b += box(X(A_FIRST), 118, X(A_END) - X(A_FIRST), 30, 'accent', 2, 4) + text(X((A_FIRST + A_END) / 2), 138, '上海现在…', 'accent', 14, 'middle')
for t, anc in ((A_NAME, 'middle'), (A_FIRST, 'middle'), (A_END, 'end')):
    b += line(X(t), 150, X(t), 158, 'muted') + text(X(t) + (8 if anc == 'end' else 0), 174, f'{t:,} ms', 'muted', 14, anc)
figs['fig5'] = fig(480, 184, '带一次工具调用时，屏幕上依次出现什么', b,
                   f'图 5　从用户按下回车算起。「模型」那一行里，灰色是排队加读入，每条蓝线是写完一个 token。回答的第一个字要到 {A_FIRST:,} ms 才有；工具名一到就显示「正在查天气…」，{A_NAME} ms 就有动静。')

# 图 6：字节流 → 事件 → 句子
b = ''
for i, p in enumerate(PIECES[:3]):
    y = 12 + i * 86
    b += box(8, y, 268, 48, 'accent', 1.5)
    b += text(18, y + 20, 'event: content_block_delta', 'muted', 13, mono=True)
    b += text(18, y + 39, span('data: {…"text":"', 'muted') + span(p, 'accent', 700) + span('"}}', 'muted'), 'fg', 13, mono=True, raw=True)
    b += rect(18, y + 58, 60, 8, 'ok', 2) + text(86, y + 67, '空行：这个事件结束', 'ok', 14)
    b += arrow(282, y + 24, 330, y + 24, 'accent') + box(336, y + 6, 62, 36, 'accent', 2) + text(367, y + 30, p, 'fg', 16, 'middle')
b += arrow(367, 12 + 2 * 86 + 48, 367, 12 + 3 * 86 + 2, 'muted', 1.8)
b += text(326, 12 + 3 * 86 + 22, '拼起来：', 'muted', 15, 'end') + text(330, 12 + 3 * 86 + 22, ''.join(PIECES[:3]), 'accent', 18, 'start', 600)
figs['fig6'] = fig(480, 12 + 3 * 86 + 34, '原始文本按空行切成事件，再把事件里的文字拼起来', b,
                   '图 6　左边是连接上流过来的原始文本，每遇到一个绿色的空行，就切出一个事件；右边是从每个事件里取出的文字。')

# 图 7：三块
def cell(x, y, h, col): return box(x, y, 30, 24, col, 1.8, 4) + text(x + 15, y + 17, h, col, 13, 'middle', mono=True)
b = ''
R1 = 'event: … ↵ data: {…"text":"上'; R2 = '"}} ↵ ↵ event: … ↵ data: {…"text_del'; R3 = 'ta","text":"现在"}} ↵ ↵'
for i, (r_, st) in enumerate(((R1, ST[0]), (R2, ST[1]), (R3, ST[2]))):
    y = 8 + i * 48
    b += text(8, y + 23, f'第 {i + 1} 块', 'fg', 15, weight=600) + box(66, y, 350, 36, 'line') + text(426, y + 23, f'{st["bytes"]} B', 'muted', 15)
    x = 76
    if i == 1: b += cell(x, y + 6, HAI[2], 'warn'); x += 38
    b += text(x, y + 23, r_, 'fg', 13, mono=True)
    if i == 0: b += cell(x + mw(r_) + 8, y + 6, HAI[0], 'warn') + cell(x + mw(r_) + 42, y + 6, HAI[1], 'warn')
y = 180
for j, h in enumerate(SHANG + HAI):
    x = 110 + j * 40 + (18 if j >= 5 else 0); b += box(x, y, 36, 28, 'line' if j < 3 else 'warn', 1.8, 4) + text(x + 18, y + 19, h, 'muted' if j < 3 else 'warn', 14, 'middle', mono=True)
b += text(168, y - 10, '上', 'muted', 17, 'middle') + text(297, y - 10, '海', 'warn', 17, 'middle')
b += line(317, y - 8, 317, y + 38, 'warn', 2.5, '5 3') + text(317, y + 54, '第一刀', 'warn', 15, 'middle')
figs['fig7'] = fig(480, y + 64, '两个事件的字节被切成三块到达', b,
                   f'图 7　两个事件一共 {nb(TWO)} B，分三块到达（↵ 是换行，… 是省略）。第一刀切在「海」的第 2 个和第 3 个字节之间，第二刀切在 text_delta 这个词中间。')

# 图 8–10：每来一块之后的状态
def state(i, pend, buf_parts, screen, new, capn, cap):
    b = text(8, 27, f'第 {i} 块之后', 'fg', 15, weight=600)
    b += text(8, 65, '解码器里留着', 'muted', 14)
    if pend:
        for j, h in enumerate(pend): b += cell(112 + j * 36, 48, h, 'warn')
        b += text(112 + len(pend) * 36 + 8, 65, '半个字，先不交出来', 'warn', 14)
    else: b += text(112, 65, '（空）', 'muted', 14)
    b += text(8, 108, '缓冲区', 'muted', 14) + box(106, 86, 366, 34, 'line')
    b += text(116, 108, ''.join(span(s, c) for s, c in buf_parts), 'fg', 13, mono=True, raw=True) if buf_parts else text(116, 108, '（空）', 'muted', 14)
    b += text(8, 156, '屏幕', 'muted', 14) + box(106, 134, 366, 36, 'accent', 1.8)
    b += text(116, 158, span(screen[:len(screen) - len(new)], 'fg') + span(new, 'accent', 700), 'fg', 18, raw=True) if screen else text(116, 158, '（什么都没有）', 'muted', 14)
    figs[capn] = fig(480, 180, f'第 {i} 块处理完之后，解码器、缓冲区和屏幕各有什么', b, cap)
state(1, HAI[:2], [('event: … ↵ data: {…"text":"上', 'fg')], '', '', 'fig8', '图 8　第 1 块处理完。没有空行，一个事件都切不出来，屏幕不动。')
state(2, [], [('event: … ↵ data: {…"text_del', 'fg')], '上海', '上海', 'fig9', '图 9　第 2 块处理完。「海」凑齐了，空行也到了，第一个事件切走，屏幕上出现「上海」；后半截留在缓冲区。')
state(3, [], [], '上海现在', '现在', 'fig10', '图 10　第 3 块处理完。第二个事件也凑齐了，缓冲区清空。')

# 图 11：便条的参数
b = text(8, 18, '这一截', 'muted', 14) + text(108, 18, '拼到现在', 'muted', 14) + text(330, 18, '能解析成 JSON 吗', 'muted', 14); acc = ''
for i, p in enumerate(JP):
    y = 28 + i * 32; prev = acc; acc += p; ok = RUN['parse'][i]
    w = mw(vis(p), 14) + 14
    b += box(8, y, w, 25, 'accent') + text(15, y + 17.5, vis(p), 'accent', 14, mono=True)
    b += text(108, y + 17.5, span(vis(prev), 'fg') + span(vis(p), 'accent', 700), 'fg', 14, mono=True, raw=True)
    b += text(330, y + 17.5, '能' if ok else '不能', 'ok' if ok else 'warn', 15)
y = 28 + len(JP) * 32 + 6
b += rect(8, y + 6, 60, 8, 'ok', 2) + text(76, y + 15, 'content_block_stop', 'ok', 14, mono=True) + text(330, y + 15, '现在解析', 'ok', 15)
figs['fig11'] = fig(480, y + 26, '参数一截一截到达，拼到最后才是合法的 JSON', b,
                    f'图 11　参数分 {len(JP)} 截到达（␣ 是空格）。前 {len(JP) - 1} 截拼出来的都不是合法的 JSON，等到 content_block_stop 再解析。')

# 图 12：半截 Markdown
b = text(8, 18, '收到的文字', 'muted', 14) + text(262, 18, '页面上看到的', 'muted', 14)
rows = [('气温 **', '气温 **', None), ('气温 **24 ℃', '气温 **24 ℃', None), ('气温 **24 ℃**', '气温 ', '24 ℃')]
for i, (raw_, a_, bold) in enumerate(rows):
    y = 28 + i * 42
    b += box(8, y, 206, 32, 'line') + text(18, y + 21, ''.join(span(q, 'warn' if q == '**' and not bold else 'fg', 700 if q == '**' else None) for q in re.split(r'(\*\*)', raw_) if q), 'fg', 14, mono=True, raw=True) + arrow(220, y + 16, 254, y + 16, 'muted', 1.8)
    b += box(262, y, 210, 32, 'accent' if bold else 'warn', 1.8)
    i_ = a_.find('**')
    b += text(272, y + 22, (span(a_, 'fg') + span(bold, 'fg', 700)) if bold else (span(a_[:i_], 'fg') + span('**', 'warn', 700) + span(a_[i_ + 2:], 'fg')), 'fg', 16, raw=True)
figs['fig12'] = fig(480, 28 + 3 * 42, '加粗标记没有闭合之前和之后，页面渲染的结果', b,
                    '图 12　同一段加粗文字的三个时刻。前两行里两个星号被当成普通字符显示出来；最后两个星号一到，它们突然消失，字变粗。')

# 图 13：取消
b = ''; cw = 24; X = lambda k: 10 + (k - 1) * cw
for k in range(1, N_OUT + 1):
    col = 'accent' if k <= K_SHOWN else ('warn' if k <= K_GEN else 'line')
    b += (rect(X(k), 44, cw - 3, 30, col, 3) if col != 'line' else box(X(k), 44, cw - 3, 30, 'line', 1.6, 3, '3 3'))
    b += f'<text x="{X(k) + (cw - 3) / 2:.1f}" y="64" font-size="13" text-anchor="middle" style="fill:var(--{"muted" if col == "line" else "paper"})">{k}</text>'
mid = lambda a, c: (X(a) + X(c) + cw - 3) / 2
b += text(mid(1, K_SHOWN), 32, f'已经显示 {K_SHOWN} 个', 'accent', 15, 'middle')
b += text(mid(K_SHOWN + 1, K_GEN), 32, f'白写 {K_GEN - K_SHOWN} 个', 'warn', 15, 'middle') + text(mid(K_GEN + 1, N_OUT), 32, f'没写 {N_OUT - K_GEN} 个', 'muted', 15, 'middle')
xs, xg = X(K_SHOWN + 1) - 1.5, X(K_GEN + 1) - 1.5
b += line(xs, 40, xs, 88, 'fg', 2) + line(xg, 40, xg, 88, 'fg', 2)
b += text(xs + 4, 106, f'{STOP} ms 点停止', 'fg', 15, 'end') + text(xg - 26, 106, f'{STOP + LAG:,} ms 服务器停下', 'fg', 15)
figs['fig13'] = fig(480, 116, '点停止之后，已显示、白写和没写的 token', b,
                    f'图 13　{N_OUT} 个 token 按次序排开。点停止到服务器停下隔了 {LAG} ms，橙色这几个写了，但你没看到。')

# ———— 输出 ————
toy = {'ans': ANS, 'pieces': PIECES, 'pIn': P_IN, 'nOut': N_OUT, 'queue': QUEUE, 'readMs': T_READ, 'tpot': TPOT, 'callPieces': JP, 'cut1': CUT1, 'cut2': CUT2,
       'req1': P_REQ1, 'nCall': N_CALL, 'nameK': NAME_K, 'reqStep': P_IN - P_REQ1, 'toolMs': TOOL_MS, 'stop': STOP, 'lag': LAG}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/streaming/index.html'
lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab: LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
else: print('!! 实验页里没有 /*TOY*/')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', str(v))
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/streaming.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if len(str(v)) < 60}, ensure_ascii=False))
print(RUN['logA'], repr(RUN['outA']), [(s['bytes'], s['after']) for s in ST])
