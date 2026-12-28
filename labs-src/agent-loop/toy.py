"""Agent Loop 一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/agent-loop/toy.py
  → 真的执行文章里的两段循环代码（模型换成一个按规则写便条的假客户端），拿到每一圈的 messages
  → 生成 src/content/blog/agent-loop.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/agent-loop/toy.json，并填进实验页 /*TOY*/…/*END*/ 之间
token 数的数法与工具调用一讲相同：对话按 Qwen 的 Hermes 式模板写成一串，特殊 token 各算 1 个，
其余文字用实验页同源的 o200k 分词器数（count_tokens.mjs）。
"""
import copy, json, math, pathlib, re, subprocess, types
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— token 计数（带缓存，尽量一次批量数完） ————
_cache = {}
def count_many(xs):
    todo = [x for x in dict.fromkeys(xs) if x not in _cache]
    if todo:
        r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps(todo), capture_output=True, text=True, check=True)
        _cache.update(zip(todo, json.loads(r.stdout)))
    return [_cache[x] for x in xs]
SPECIAL = ['<|im_start|>', '<|im_end|>', '<tool_call>', '</tool_call>', '<tool_response>', '</tool_response>']
SP_RE = '(' + '|'.join(map(re.escape, SPECIAL)) + ')'
def count(s):
    parts = [p for p in re.split(SP_RE, s) if p]
    return sum(count_many([p for p in parts if p not in SPECIAL])) + sum(1 for p in parts if p in SPECIAL)

# ———— 工具、天气表、模板（工具与模板和工具调用一讲一字不差） ————
DESC = "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。"
SCHEMA = {"type": "object", "properties": {"city": {"type": "string", "description": "城市名，例如 北京"}}, "required": ["city"]}
TOOL_JSON = json.dumps({"type": "function", "function": {"name": "get_weather", "description": DESC, "parameters": SCHEMA}}, ensure_ascii=False)
TOOLS = [{"name": "get_weather", "description": DESC, "input_schema": SCHEMA}]      # Anthropic 的写法
SYS = ('<|im_start|>system\n你是一个乐于助人的助手。\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n'
       'You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + TOOL_JSON + '\n</tools>\n\n'
       'For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n'
       '{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call><|im_end|>\n')
HDR = '<|im_start|>assistant\n'
CITY = {'北京': (19, '小雨', 86), '上海': (24, '多云', 71), '合肥': (22, '阴', 64), '纽约': (8, '晴', 45), '广州': (30, '雷阵雨', 83), '成都': (19, '多云', 78)}
def result_json(c):
    t, cond, h = CITY[c]
    return json.dumps({"city": c, "temperature": t, "unit": "C", "condition": cond, "humidity": h}, ensure_ascii=False)
TIMEOUT = '{"error": "timeout", "message": "天气接口 10 s 内没有响应，没有查到上海的天气，请稍后重试。"}'
def call_str(c): return '<tool_call>\n{"name": "get_weather", "arguments": {"city": "%s"}}\n</tool_call>' % c
def question(a, b): return f'{a}和{b}现在哪个更热？'
def answer(a, b):
    ta, tb = CITY[a][0], CITY[b][0]
    if ta == tb: return f'两个城市一样热，都是 {ta} ℃。'
    hi, lo = (a, b) if ta > tb else (b, a)
    return f'{hi}更热：{hi} {CITY[hi][0]} ℃，{lo} {CITY[lo][0]} ℃，高 {abs(ta - tb)} ℃。'
def thoughts(a, b):
    return [f'要比较两个城市，先查{a}的气温。', f'{a} {CITY[a][0]} ℃，还差{b}，再查{b}。', '两个气温都齐了，可以回答。']
A, B = '北京', '上海'

# 把一串消息（Anthropic 的写法）按模板排成分段：[(文字, 谁写的)]
def render(messages):
    segs = [(SYS, 'sys')]
    for m in messages:
        c = m['content']
        if m['role'] == 'user' and isinstance(c, str): segs += [('<|im_start|>user\n<|im_end|>\n', 'q'), (c, 'q')]
        elif m['role'] == 'user':
            segs.append(('\n<|im_start|>user\n', 'r'))
            for i, b in enumerate(c): segs += [(('\n' if i else '') + '<tool_response>\n', 'r'), (b['content'], 'r'), ('\n</tool_response>', 'r')]
            segs.append(('<|im_end|>\n', 'r'))
        else:
            segs.append((HDR, 'h'))
            for i, b in enumerate(c):
                g = b if isinstance(b, dict) else vars(b)
                if g['type'] == 'text': segs.append((g['text'] + ('\n' if any((x if isinstance(x, dict) else vars(x))['type'] == 'tool_use' for x in c) else ''), 'm'))
                else: segs.append((('\n' if i and (c[i-1] if isinstance(c[i-1], dict) else vars(c[i-1]))['type'] == 'tool_use' else '') + call_str(g['input']['city']), 'm'))
            segs.append(('<|im_end|>', 'm'))
    return segs
def in_tokens(messages): return sum(count(s) for s, _ in render(messages)) + count(HDR)      # 末尾是程序写好的 assistant 开头

# ———— 文章里的两段代码：原样执行 ————
CODE_PREP = '''import json
import anthropic

client = anthropic.Anthropic()    # API key 从环境变量里读

WEATHER = {    # 示例数据；真的程序在这里请求天气接口
    "北京": {"temperature": 19, "unit": "C", "condition": "小雨", "humidity": 86},
    "上海": {"temperature": 24, "unit": "C", "condition": "多云", "humidity": 71},
}

def run_tool(name, args):
    if name == "get_weather":
        city = args["city"]
        return json.dumps({"city": city, **WEATHER[city]}, ensure_ascii=False)
    return json.dumps({"error": f"没有叫 {name} 的工具"}, ensure_ascii=False)
'''
CODE_LOOP = '''messages = [{"role": "user", "content": "北京和上海现在哪个更热？"}]    # ①

while True:
    out = client.messages.create(    # ②
        model="claude-sonnet-5-6", max_tokens=1024,
        tools=TOOLS, messages=messages)
    messages.append({"role": "assistant", "content": out.content})    # ③
    if out.stop_reason != "tool_use":    # ④
        break
    results = []
    for block in out.content:    # ⑤
        if block.type == "tool_use":
            text = run_tool(block.name, block.input)
            results.append({"type": "tool_result",
                            "tool_use_id": block.id, "content": text})
    messages.append({"role": "user", "content": results})    # ⑥

print(out.content[-1].text)
'''
CODE_STOP = '''MAX_STEPS, BUDGET, SAME = 10, 3000, 3
sent, calls, reason = 0, [], "步数用完"

for step in range(MAX_STEPS):    # 兜底一：最多转 10 圈
    out = client.messages.create(
        model="claude-sonnet-5-6", max_tokens=1024,
        tools=TOOLS, messages=messages)
    sent += out.usage.input_tokens
    messages.append({"role": "assistant", "content": out.content})
    if out.stop_reason != "tool_use":
        reason = "模型写完了"
        break
    if sent > BUDGET:    # 兜底二：累计发送超过 3,000 token
        reason = "预算用完"
        break
    calls.append([(b.name, b.input) for b in out.content if b.type == "tool_use"])
    if calls[-SAME:] == [calls[-1]] * SAME:    # 兜底三：连续 3 圈同一张便条
        reason = "重复"
        break
    results = [{"type": "tool_result", "tool_use_id": b.id,
                "content": run_tool(b.name, b.input)}
               for b in out.content if b.type == "tool_use"]
    messages.append({"role": "user", "content": results})
'''
class Fake:
    """假客户端：形状和 anthropic.Anthropic() 一样，「模型」按规则写便条：还缺哪个城市的气温就查哪个，都有了就回答。"""
    def __init__(self, parallel=False, think=False):
        self.sent, self.log, self.n, self.parallel, self.think = [], [], 0, parallel, think
        self.messages = self
    def create(self, model, max_tokens, tools, messages):
        assert tools is TOOLS
        n_in = in_tokens(messages); self.sent.append(n_in); self.log.append(copy.deepcopy(messages))
        got = {json.loads(b['content']).get('city') for m in messages if isinstance(m['content'], list) and m['role'] == 'user' for b in m['content']}
        need = [c for c in (A, B) if c not in got]
        mk = lambda **k: types.SimpleNamespace(**k)
        blocks = []
        if self.think: blocks.append(mk(type='text', text=thoughts(A, B)[2 - len(need)]))
        if need:
            for c in (need if self.parallel else need[:1]):
                self.n += 1; blocks.append(mk(type='tool_use', id=f'toolu_{self.n:02d}', name='get_weather', input={'city': c}))
        elif self.think: blocks[0].text += answer(A, B)
        else: blocks.append(mk(type='text', text=answer(A, B)))
        return mk(content=blocks, stop_reason='tool_use' if need else 'end_turn', usage=mk(input_tokens=n_in))
def run(code_loop, fake, run_tool=None):
    ns = {'TOOLS': TOOLS, 'print': lambda *a: None}
    import sys
    sys.modules['anthropic'] = types.SimpleNamespace(Anthropic=lambda: fake)
    exec(CODE_PREP, ns)
    if run_tool: ns['run_tool'] = run_tool
    if 'messages = ' not in code_loop.split('\n')[0]: exec(CODE_LOOP.split('\n')[0], ns)
    exec(code_loop, ns)
    return ns
main = Fake(); ns = run(CODE_LOOP, main)
MSGS = [{'role': m['role'], 'content': m['content'] if isinstance(m['content'], str) else [b if isinstance(b, dict) else vars(b) for b in m['content']]} for m in ns['messages']]
SENT3 = main.sent
assert len(SENT3) == 3 and len(MSGS) == 6

# ———— 每一部分的 token 数 ————
T = {'sys': count(SYS), 'qtext': count(question(A, B)), 'hdr': count(HDR), 'uwrap': count('<|im_start|>user\n<|im_end|>\n'),
     'm': count(call_str(A) + '<|im_end|>'), 'res': count(result_json(A)), 'rwrap': count('\n<|im_start|>user\n<tool_response>\n') + count('\n</tool_response><|im_end|>\n')}
assert T['m'] == count(call_str(B) + '<|im_end|>') and T['res'] == count(result_json(B)) == count(TIMEOUT)
T['q'] = T['qtext'] + T['uwrap'] + T['hdr']           # 问题那一行：正文 + user 标记 + 后面的 assistant 开头
T['k'] = T['res'] + T['rwrap'] + T['hdr']             # 工具结果那一行：正文 + 标记 + 后面的 assistant 开头
T['final'] = count(answer(A, B)) + 1
C0, K, M = T['sys'] + T['q'], T['k'], T['m']; D = K + M
c = lambda i, c0=C0, d=D: c0 + (i - 1) * d                                   # 第 i 圈发送
S = lambda n, c0=C0, d=D: n * c0 + d * n * (n - 1) // 2                      # n 圈累计
assert SENT3 == [c(1), c(2), c(3)], (SENT3, C0, D)
assert S(3) == sum(SENT3) and all(S(n) == sum(c(i) for i in range(1, n + 1)) for n in range(1, 101))

# 两张便条写在同一圈
par = Fake(parallel=True); run(CODE_LOOP, par); PAR = par.sent; assert len(PAR) == 2
assert count(call_str(A) + '\n' + call_str(B) + '<|im_end|>') == 2 * M      # 两张便条写在一条回复里，正好还是 2m
# 每圈先写一句想法
thk = Fake(think=True); run(CODE_LOOP, thk); THK = thk.sent; assert len(THK) == 3
TH = thoughts(A, B); TH_T = [count_many([t + '\n'])[0] for t in TH[:2]]
assert THK[1] - THK[0] == D + TH_T[0] and THK[2] - THK[1] == D + TH_T[1]

# ———— prompt cache：写 1.25 倍、读 0.05 倍（Claude Sonnet 5.6 与 GPT-6.2 Sol 的价目，2026-12-28 查） ————
W_, R_ = 1.25, 0.05
PRICE = 2.0                                                                   # 美元 / 百万输入 token
def bill(i, c0=C0, d=D): return W_ * c0 if i == 1 else R_ * c(i - 1, c0, d) + W_ * d
def BL(n, c0=C0, d=D): return W_ * c(n, c0, d) + R_ * (S(n - 1, c0, d) if n > 1 else 0)
assert all(abs(BL(n) - sum(bill(i) for i in range(1, n + 1))) < 1e-6 for n in range(1, 101))
CROSS = next(n for n in range(2, 500) if R_ * S(n - 1) >= W_ * c(n))         # 重读的钱第一次超过写入的钱
BIG_C0, BIG_K, BIG_N = 10_000, 2_000, 50; BIG_D = BIG_K + M

# ———— 兜底：同一条卡住的轨迹（上海的接口一直超时） ————
def stuck_tool(name, args): return result_json(A) if args['city'] == A else TIMEOUT
def stop_run(steps=10**4, budget=10**12, same=10**6):
    code = CODE_STOP.replace('MAX_STEPS, BUDGET, SAME = 10, 3000, 3', f'MAX_STEPS, BUDGET, SAME = {steps}, {budget}, {same}')
    f = Fake(); r = run(code, f, stuck_tool); return len(f.sent), sum(f.sent), r['reason']
MAX_N, BUD, SAME = 10, 3000, 3
ST_MAX, ST_BUD, ST_SAME, ST_ALL = stop_run(steps=MAX_N), stop_run(budget=BUD), stop_run(same=SAME), stop_run(MAX_N, BUD, SAME)
assert ST_MAX == (MAX_N, S(MAX_N), '步数用完') and ST_BUD[2] == '预算用完' and ST_SAME[2] == ST_ALL[2] == '重复'
def recover_run(k, **kw):                                                     # 接口在第 k 圈的调用恢复
    n = [0]
    def tool(name, args):
        n[0] += 1; return result_json(args['city']) if args['city'] == A or n[0] >= k else TIMEOUT
    code = CODE_STOP.replace('MAX_STEPS, BUDGET, SAME = 10, 3000, 3', 'MAX_STEPS, BUDGET, SAME = {steps}, {budget}, {same}'.format(**{'steps': 10**4, 'budget': 10**12, 'same': 10**6, **kw}))
    f = Fake(); r = run(code, f, tool); return len(f.sent), sum(f.sent), r['reason']
REC = {k: recover_run(5, **v) for k, v in {'max': {'steps': MAX_N}, 'bud': {'budget': BUD}, 'same': {'same': SAME}}.items()}

# ———— 失败与重试 ————
P = 0.9; P1 = 1 - (1 - P) ** 2
# ———— workflow 与 agent：两个城市 ————
F4, W4 = 0.3, 0.2                                                             # 题目里已给出气温的比例；查完多走一圈的概率
ONE = {0: F4, 1: (1 - F4) * (1 - W4), 2: (1 - F4) * W4}
def dist(N):
    d = {0: 1.0}
    for _ in range(N):
        e = {}
        for a, pa in d.items():
            for b, pb in ONE.items(): e[a + b] = e.get(a + b, 0) + pa * pb
        d = e
    return {k + 1: v for k, v in d.items()}
DIST = dist(2); MEAN4 = sum(k * v for k, v in DIST.items())
assert abs(sum(DIST.values()) - 1) < 1e-12 and abs(MEAN4 - (1 + 2 * (ONE[1] + 2 * ONE[2]))) < 1e-12

# ———— SVG 小工具（与工具调用一讲同一套）：颜色只用 CSS 变量 ————
# 整讲的颜色：模型写的 accent 蓝；工具返回的 ok 绿；程序拼的 muted / line 灰；用户 fg；发送量（花费）与退出 warn 橙
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f""" font-weight="{weight}" """ if weight else ""} {C(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def head(x2, y2, ang, col):
    L, a = 10, 0.42
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def arrow(x1, y1, x2, y2, col='muted', w=2):
    ang = math.atan2(y2-y1, x2-x1)
    return line(x1, y1, x2 - 8*math.cos(ang), y2 - 8*math.sin(ang), col, w) + head(x2, y2, ang, col)
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,.5):.1f}" height="{max(h,.5):.1f}" rx="{rx}" style="fill:var(--{col}){f";fill-opacity:{op}" if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def poly(pts, col, w=2.5, dash=None): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {S_(col, w, dash)}/>'
def fig(h, label, body, cap, w=480):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
n0 = lambda v: f'{v:,.0f}'
pc = lambda v, d=1: f'{v*100:.{d}f}%'
figs = {}

# 图 1：循环（与实验 00、05 的流程图同一张）
def loop_fig():
    X, W = 250, 200
    ys = {'model': 30, 'check': 122, 'exec': 200, 'append': 278}
    def nb(k, s, col, w=W): return box(X - w/2, ys[k] - 19, w, 38, col, 2) + text(X, ys[k] + 5.5, s, col if col != 'muted' else 'fg', 15, 'middle', 600)
    b = box(10, 57, 460, 257, 'line', 1.5, 10, '5 5') + text(460, 304, '模型外面的程序', 'muted', 14, 'end')
    b += nb('model', '模型写出回复', 'accent') + nb('check', '④ 有便条吗？', 'muted') + nb('exec', '⑤ 程序执行工具', 'ok') + nb('append', '⑥ 结果追加进数组', 'muted')
    b += arrow(X, 49, X, 103) + text(X + 10, 80, '③ 回复追加进数组', 'muted', 14)
    b += arrow(X, 141, X, 181) + text(X + 10, 165, '有', 'muted', 14) + arrow(X, 219, X, 259)
    b += line(X - W/2, 278, 34, 278, 'muted', 2) + line(34, 278, 34, 30, 'muted', 2) + arrow(33, 30, X - W/2, 30)
    b += arrow(34, 4, 34, 27) + text(44, 17, '① 用户的问题', 'muted', 14)
    b += text(44, 172, '② 把整个', 'muted', 14) + text(44, 192, '数组发给', 'muted', 14) + text(44, 212, '模型', 'muted', 14)
    b += arrow(X + W/2, 122, 384, 122, 'warn') + text(366, 112, '没有', 'warn', 14, 'middle')
    b += box(384, 103, 78, 38, 'warn', 2) + text(423, 127.5, '退出', 'warn', 15, 'middle', 600)
    return b
figs['fig1'] = fig(322, '循环的流程图：把整个数组发给模型，有便条就执行并追加结果再转一圈，没有便条就退出', loop_fig(),
                   '图 1　序号和代码里的一一对应。左边那条一直往上的灰线就是「再转一圈」。虚线框里全是程序做的事，模型只负责最上面那一格。')

# 图 2–5：messages 数组，一圈一圈变长
ROWS = [('程序', '系统提示和工具清单', T['sys'], 'muted'), ('用户', question(A, B), T['q'], 'fg'),
        ('模型', f'便条：查{A}', M, 'accent'), ('工具', f'{A} 19 ℃，小雨，湿度 86%', K, 'ok'),
        ('模型', f'便条：查{B}', M, 'accent'), ('工具', f'{B} 24 ℃，多云，湿度 71%', K, 'ok'),
        ('模型', answer(A, B), T['final'], 'accent')]
def array_fig(rnd, sent_n, total_n, marks):
    """sent_n：这一圈发出去的行数（含系统提示）；total_n：这一圈结束时的行数；marks：新行左边写的代码序号"""
    x0, w, h, gap, y0 = 44, 428, 32, 6, 34
    tot = sum(r[2] for r in ROWS[:sent_n]); b = text(x0, 21, f'第 {rnd} 圈发出去：{" + ".join(str(r[2]) for r in ROWS[:sent_n])} = {tot} token', 'warn', 15, weight=600)
    ye = y0 + sent_n * (h + gap) - gap
    b += f'<path d="M36 {y0} H28 V{ye} H36" {S_("warn", 2)}/>'
    for i, (who, what, n, col) in enumerate(ROWS[:total_n]):
        y = y0 + i * (h + gap); new = i >= sent_n
        b += box(x0, y, w, h, col, 2.4) if new else rect(x0, y, w, h, 'line', 6, .38)
        if new: b += text(22, y + 21, marks[i - sent_n], col, 16, 'middle', 600)
        b += text(x0 + 10, y + 21, who, col, 15, weight=600) + text(x0 + 52, y + 21, what, 'fg', 15) + text(x0 + w - 10, y + 21, str(n), 'muted', 14, 'end')
    return b, y0 + total_n * (h + gap)
b, hh = array_fig(1, 2, 3, ['③'])
figs['fig2'] = fig(hh, '第 1 圈模型写完之后的消息数组', b, '图 2　第 1 圈，模型写完。橙色括号圈住的是这一圈发给模型的内容，蓝框是模型刚写的、由第 ③ 行追加进来的那一条。右边的数字是 token 数。')
b, hh = array_fig(1, 2, 4, ['③', '⑥'])
figs['fig3'] = fig(hh, '第 1 圈程序填完结果之后的消息数组', b, '图 3　第 1 圈，程序执行完。比图 2 只多了绿框那一条：工具的结果，由第 ⑥ 行追加。')
b, hh = array_fig(2, 4, 6, ['③', '⑥'])
figs['fig4'] = fig(hh, '第 2 圈结束时的消息数组', b, '图 4　第 2 圈。看橙色括号：第 1 圈新增的两条，这一圈也要一起发出去。')
b, hh = array_fig(3, 6, 7, ['③'])
b += text(22, hh + 17, '④', 'warn', 16, 'middle', 600) + text(54, hh + 17, '没有便条，退出循环', 'warn', 15, weight=600); hh += 28
figs['fig5'] = fig(hh, '第 3 圈模型直接回答，循环退出', b, '图 5　第 3 圈。模型写的这一条里没有便条，第 ④ 行判断成立，循环退出。')

# 图 6：三圈各发了多少
b = ''; x0, sc = 66, 330 / c(3)
for i in range(1, 4):
    y = 12 + (i - 1) * 46; x = x0
    b += text(8, y + 20, f'第 {i} 圈', 'fg', 15)
    b += rect(x, y, C0 * sc, 28, 'line', 3) + text(x + C0 * sc / 2, y + 19.5, str(C0), 'fg', 14, 'middle'); x += C0 * sc
    for j in range(i - 1):
        b += rect(x + 1.5, y, M * sc - 1.5, 28, 'accent', 3) + rect(x + M * sc + 1.5, y, K * sc - 1.5, 28, 'ok', 3); x += D * sc
    b += text(x + 8, y + 20, f'{c(i)}', 'warn', 16, weight=600)
y = 12 + 3 * 46
b += text(8, y + 18, '合计', 'fg', 15) + text(x0, y + 18, f'{c(1)} + {c(2)} + {c(3)} = {S(3)} token', 'warn', 16, weight=600)
yl = y + 44
for x, col, s in ((8, 'line', '系统提示 + 问题'), (158, 'accent', f'便条 {M}'), (258, 'ok', f'结果 {K}')): b += rect(x, yl - 11, 13, 13, col, 2) + text(x + 19, yl + .5, s, 'muted', 14)
figs['fig6'] = fig(yl + 12, '三圈各自发出去的 token', b, '图 6　三圈各发出去多少。每往下一行，右边就多一段蓝加绿（65 个），左边已经发过的部分原样再发一遍。')

# 图 7：等差数列：两个楼梯拼成长方形（5 圈）
n5, cell = 5, 38; x0, y0 = 60, 34; b = ''
for i in range(n5):
    for r in range(n5 - 1):
        x, y = x0 + i * cell, y0 + (n5 - 2 - r) * cell; own = r < i
        b += rect(x + 2, y + 2, cell - 4, cell - 4, 'warn', 4) if own else box(x + 3, y + 3, cell - 6, cell - 6, 'muted', 1.4, 4, '4 3')
    b += text(x0 + (i + .5) * cell, y0 + (n5 - 1) * cell + 20, str(i + 1), 'muted', 14, 'middle')
b += text(x0 - 10, y0 + (n5 - 1) * cell + 20, '第', 'muted', 14, 'end') + text(x0 + n5 * cell + 8, y0 + (n5 - 1) * cell + 20, '圈', 'muted', 14)
xr = x0 + n5 * cell + 26
b += text(xr, 62, f'长方形：{n5} 列 × {n5-1} 行', 'fg', 15) + text(xr, 86, f'一共 {n5*(n5-1)} 格', 'fg', 15)
b += text(xr, 122, f'橙色正好占一半：', 'warn', 15) + text(xr, 146, f'{n5*(n5-1)} ÷ 2 = {n5*(n5-1)//2} 格', 'warn', 15, weight=600)
b += text(x0, 22, '一格 = 65 个 token', 'muted', 14)
figs['fig7'] = fig(y0 + (n5 - 1) * cell + 32, '五圈里多发的份数排成楼梯，两个楼梯拼成长方形', b, '图 7　转 5 圈。橙色：第 1 圈多发 0 份，第 2 圈 1 份……第 5 圈 4 份。虚线是把同样的楼梯倒过来扣上去，正好拼成长方形。')

# 图 8：有 cache 时，三圈各按多少计价
b = ''; x0, sc = 66, 250 / c(3)
for i in range(1, 4):
    y = 12 + (i - 1) * 50; old = c(i - 1) if i > 1 else 0; new = c(i) - old
    b += text(8, y + 20, f'第 {i} 圈', 'fg', 15)
    if old: b += rect(x0, y, old * sc - 1.5, 28, 'line', 3) + text(x0 + old * sc / 2, y + 19.5, f'{old} × {R_}', 'fg', 14, 'middle')
    b += rect(x0 + old * sc, y, new * sc, 28, 'warn', 3)
    b += text(x0 + c(i) * sc + 8, y + 19.5, f'{new} × {W_}', 'warn', 14) + text(472, y + 19.5, f'= {bill(i):.2f}', 'fg', 15, 'end', 600)
yl = 12 + 3 * 50 + 12
b += rect(8, yl - 11, 13, 13, 'line', 2) + text(27, yl + .5, '上一圈发过，从 cache 里读', 'muted', 14) + rect(228, yl - 11, 13, 13, 'warn', 2) + text(247, yl + .5, '这一圈新增，写进 cache', 'muted', 14)
figs['fig8'] = fig(yl + 12, '有 prompt cache 时三圈的计价', b, f'图 8　同样三圈，按 cache 计价。灰色是上一圈已经发过的开头，按 {R_} 倍算；橙色是新增的，按 {W_} 倍算。右边是折合成多少个原价 token。')

# 图 9：累计发送量随圈数的变化
def axes(x0, y0, w, h, xt, yt, X, Y):
    b = ''.join(line(x0, Y(v), x0 + w, Y(v), 'line', 1) + text(x0 - 7, Y(v) + 5, s, 'muted', 13, 'end') for v, s in yt)
    return b + ''.join(text(X(v), y0 + h + 19, s, 'muted', 13, 'middle') for v, s in xt)
x0, y0, w, h = 58, 16, 396, 208; X = lambda n: x0 + w * n / 50; Y = lambda v: y0 + h * (1 - v / 100_000)
b = axes(x0, y0, w, h, [(v, str(v)) for v in (0, 10, 20, 30, 40, 50)], [(v, f'{v//10000} 万' if v else '0') for v in (0, 20_000, 40_000, 60_000, 80_000, 100_000)], X, Y)
b += poly([(X(n), Y(S(n))) for n in range(1, 51)], 'warn') + poly([(X(n), Y(BL(n))) for n in range(1, 51)], 'fg')
for n in (20, 50): b += f'<circle cx="{X(n):.1f}" cy="{Y(S(n)):.1f}" r="4.5" {C("warn")}/><circle cx="{X(n):.1f}" cy="{Y(BL(n)):.1f}" r="4.5" {C("fg")}/>'
b += text(X(20) - 8, Y(S(20)) - 10, n0(S(20)), 'warn', 14, 'end') + text(X(50) - 12, Y(S(50)) + 1, n0(S(50)), 'warn', 14, 'end')
b += text(X(20), Y(BL(20)) - 10, n0(BL(20)), 'fg', 14, 'middle') + text(X(50), Y(BL(50)) - 12, n0(BL(50)), 'fg', 14, 'end') + text(X(29), Y(S(29)) - 26, '没有 cache', 'warn', 15, 'end') + text(X(31), Y(BL(31)) - 12, '有 cache', 'fg', 15, 'middle')
b += text(x0 + w, y0 + h + 38, '圈数', 'muted', 14, 'end')
figs['fig9'] = fig(y0 + h + 46, '累计发送的 token 随圈数的变化，有无 prompt cache', b, '图 9　纵轴是累计要付多少个原价 token。橙线越来越陡；黑线（深色背景下是白线）几乎是直的。')

# 图 10：ReAct 轨迹
TR = [('Question', question(A, B), 'fg'), ('Thought 1', TH[0], 'accent'), ('Action 1', f'get_weather[{A}]', 'accent'), ('Observation 1', '19 ℃，小雨', 'ok'),
      ('Thought 2', TH[1], 'accent'), ('Action 2', f'get_weather[{B}]', 'accent'), ('Observation 2', '24 ℃，多云', 'ok'),
      ('Thought 3', TH[2], 'accent'), ('Action 3', f'Finish[{B}更热，高 5 ℃]', 'warn')]
b = ''; h = 31
for i, (k_, v, col) in enumerate(TR):
    y = 22 + i * h
    b += text(8, y, k_, col, 15, weight=600) + text(116, y, v, 'fg', 15)
for r, (a, z) in enumerate(((1, 3), (4, 6), (7, 8))):
    ya, yz = 22 + a * h - 15, 22 + z * h + 5
    b += f'<path d="M398 {ya} H406 V{yz} H398" {S_("muted", 1.6)}/>' + text(414, (ya + yz) / 2 + 5, f'第 {r+1} 圈', 'muted', 14)
figs['fig10'] = fig(22 + 8 * h + 14, 'ReAct 格式的一条完整轨迹', b, '图 10　同一个任务写成 ReAct 的格式。蓝色两行（想法、动作）是模型一口气写出来的，绿色一行由程序填；最后的 Finish 就是「没有便条」。')

# 图 11：卡住的轨迹与三道兜底（与实验 02 同一画法）
SHOW = 11; x0, w, y0, h = 56, 416, 66, 176; bw = w / SHOW; ymax = 6000
X = lambda i: x0 + (i - .5) * bw; Y = lambda v: y0 + h * (1 - v / ymax)
b = axes(x0, y0, w, h, [(i, str(i)) for i in range(1, SHOW + 1)], [(v, n0(v)) for v in (0, 2000, 4000, 6000)], X, Y)
for i in range(1, SHOW + 1):
    past = i > MAX_N
    b += rect(X(i) - bw * .36, Y(S(i)), bw * .72, y0 + h - Y(S(i)), 'line' if past else 'warn', 2)
    b += text(X(i), y0 + h + 40, A if i == 1 else B, 'accent', 13, 'middle') + text(X(i), y0 + h + 58, '✓' if i == 1 else '超时', 'ok' if i == 1 else 'muted', 13, 'middle')
b += line(x0, Y(BUD), x0 + w, Y(BUD), 'fg', 1.6, '6 4') + text(x0 + 4, Y(BUD) - 7, f'预算 {n0(BUD)}', 'fg', 14)
for at, lab_, yy in ((ST_SAME[0], f'重复 {SAME} 次', 22), (ST_BUD[0], '超预算', 22), (ST_MAX[0], f'{MAX_N} 圈到头', 22)):
    b += line(X(at), yy + 8, X(at), Y(S(at)) - 3, 'fg', 2) + head(X(at), Y(S(at)) - 2, math.pi / 2, 'fg') + text(X(at), yy, lab_, 'fg', 14, 'middle', 600)
b += text(x0 - 8, y0 + h + 40, '便条查', 'muted', 13, 'end') + text(x0 - 8, y0 + h + 58, '结果', 'muted', 13, 'end') + text(x0 - 8, y0 + h + 19, '圈数', 'muted', 13, 'end')
figs['fig11'] = fig(y0 + h + 68, '卡住的轨迹每一圈的累计发送量，以及三道兜底各在哪一圈停下', b, '图 11　橙色柱子是到这一圈为止累计发送的 token。下面两行是每一圈的便条和结果。三个箭头是三道兜底各自单独用时，会在哪一圈停下。')

# 图 12：n 步全对的概率（与实验 03 同一画法）
x0, y0, w, h = 58, 16, 396, 196; X = lambda n: x0 + w * n / 20; Y = lambda v: y0 + h * (1 - v)
b = axes(x0, y0, w, h, [(v, str(v)) for v in (0, 5, 10, 15, 20)], [(v / 4, f'{v*25}%') for v in range(5)], X, Y)
b += poly([(X(n), Y(P ** n)) for n in range(21)], 'warn') + poly([(X(n), Y(P1 ** n)) for n in range(21)], 'accent')
for n in (2, 10, 20):
    b += f'<circle cx="{X(n):.1f}" cy="{Y(P**n):.1f}" r="4.5" {C("warn")}/><circle cx="{X(n):.1f}" cy="{Y(P1**n):.1f}" r="4.5" {C("accent")}/>'
b += text(X(10) + 8, Y(P ** 10) - 6, pc(P ** 10), 'warn', 14) + text(X(20), Y(P ** 20) - 11, pc(P ** 20), 'warn', 14, 'end') + text(X(2) + 9, Y(P ** 2) + 6, pc(P ** 2, 0), 'warn', 14)
b += text(X(10), Y(P1 ** 10) + 21, pc(P1 ** 10), 'accent', 14, 'middle') + text(X(20), Y(P1 ** 20) + 21, pc(P1 ** 20), 'accent', 14, 'end')
b += text(X(5.2), Y(.40), '不重试', 'warn', 15, 'end') + text(X(15), Y(P1 ** 15) - 12, '失败了重试一次', 'accent', 15, 'middle') + text(x0 + w, y0 + h + 37, '要连着做对几步', 'muted', 14, 'end')
figs['fig12'] = fig(y0 + h + 45, '单步成功率 0.9 时，连着做对 n 步的概率', b, '图 12　每一步的成功率都是 0.9。橙线：一步失败就全盘失败；蓝线：每步失败后允许重试一次。')

# 图 13：workflow 与 agent 的步数分布（与实验 04 同一画法）
x0, y0, w, h = 50, 28, 420, 170; ks = [1, 2, 3, 4, 5]; bw = w / 5; Y = lambda v: y0 + h * (1 - v)
b = ''.join(line(x0, Y(v), x0 + w, Y(v), 'line', 1) + text(x0 - 7, Y(v) + 5, f'{v*100:.0f}%', 'muted', 13, 'end') for v in (0, .5, 1))
for i, k_ in enumerate(ks):
    x = x0 + i * bw; v = DIST[k_]
    if k_ == 3: b += rect(x + bw * .06, Y(1), bw * .38, h, 'muted', 3, .75) + text(x + bw * .25, Y(1) - 7, '100%', 'muted', 14, 'middle')
    b += rect(x + bw * .54, Y(v), bw * .38, y0 + h - Y(v), 'accent', 3) + text(x + bw * .73, Y(v) - 7, pc(v), 'accent', 14, 'middle')
    b += text(x + bw / 2, y0 + h + 20, f'{k_} 步', 'fg', 14, 'middle')
b += rect(60, 8, 13, 13, 'muted', 2, .75) + text(79, 20, 'workflow', 'muted', 14) + rect(150, 8, 13, 13, 'accent', 2) + text(169, 20, 'agent', 'accent', 14)
figs['fig13'] = fig(y0 + h + 30, 'workflow 和 agent 完成同一个任务所用步数的分布', b, f'图 13　两个城市的任务。灰色 workflow 永远是 3 步；蓝色 agent 平均 {MEAN4:.2f} 步，但有时 1 步，有时 5 步。')

# ———— 文中用到的数字 ————
f3 = lambda v: f'{v:.3f}'
msg = lambda i: json.dumps(MSGS[i], ensure_ascii=False)
def pretty(i):
    m = MSGS[i]
    if isinstance(m['content'], str): return msg(i)
    return '{"role": "%s", "content": [\n  %s\n]}' % (m['role'], ',\n  '.join(json.dumps(b_, ensure_ascii=False).replace(', "content": ', ',\n   "content": ') for b_ in m['content']))
N = {'code_prep': CODE_PREP.rstrip(), 'code_loop': CODE_LOOP.rstrip(), 'code_stop': CODE_STOP.rstrip(),
     **{f'msg{i+1}': pretty(i) for i in range(6)}, 'timeout': TIMEOUT, 'answer': answer(A, B),
     **{'t_' + k_: str(v) for k_, v in T.items()}, 'c0': str(C0), 'k': str(K), 'm': str(M), 'd': str(D),
     **{f'c{i}': n0(c(i)) for i in (1, 2, 3, 4, 5, 6, 10, 20, 40, 50)}, **{f's{n}': n0(S(n)) for n in (1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 19, 20, 40, 49, 50)},
     **{f'nc{n}': n0(n * C0) for n in (3, 10, 11, 12, 19, 20, 40, 49, 50)}, **{f'tri{n}': n0(n * (n - 1) // 2) for n in (3, 5, 10, 11, 12, 19, 20, 40, 49, 50)}, **{f'dt{n}': n0(D * n * (n - 1) // 2) for n in (3, 11, 12, 19, 20, 40, 49, 50)},
     's20_s3': f'{S(20)/S(3):.0f}', 's40_s20': f'{S(40)/S(20):.1f}', 's50_c50': f'{S(50)/c(50):.0f}', 'tri_ratio': f'{780/190:.1f}',
     'par1': str(PAR[0]), 'par2': str(PAR[1]), 'parsum': n0(sum(PAR)), 'parsave': n0(S(3) - sum(PAR)), 'par_m': str(2 * M), 'par_k': str(PAR[1] - PAR[0] - 2 * M), 'par_k2': str(2 * K), 'par_kd': str(2 * K - (PAR[1] - PAR[0] - 2 * M)),
     'th': str(TH_T[0]), 'dth': str(D + TH_T[0]), 'thk2': str(THK[1]), 'thk3': str(THK[2]), 's20th': n0(S(20, C0, D + 12)), 'th20': n0(12 * 190), 'th20pc': pc(12 * 190 / S(20), 0).replace('%', '\\%'), 'thought1': TH[0], 'thought2': TH[1],
     'w': f'{W_}', 'r': f'{R_}', 'wd': f'{W_*D:.2f}', 'b1': f'{bill(1):.2f}', 'b2': f'{bill(2):.2f}', 'b3': f'{bill(3):.2f}', 'b3sum': f'{BL(3):.1f}', 'bw3': f'{W_*c(3):.2f}', 'br3': f'{R_*S(2):.2f}',
     **{f'bl{n}': n0(BL(n)) for n in (20, 40, 50)}, **{f'blw{n}': n0(W_ * c(n)) for n in (20, 40, 50)}, **{f'blr{n}': n0(R_ * S(n - 1)) for n in (20, 40, 50)},
     **{f'blp{n}': pc(BL(n) / S(n)).replace('%', '\\%') for n in (3, 20, 50)}, 'blr20x': f'{R_*S(19):,.1f}', 'blw50x': f'{W_*c(50):,.1f}', 'blr50x': f'{R_*S(49):,.2f}', 'cross': str(CROSS), 'bl40_20': f'{BL(40)/BL(20):.1f}', 'x50': f'{S(50)/BL(50):.0f}',
     'big_d': n0(BIG_D), 'big_s': n0(S(BIG_N, BIG_C0, BIG_D)), 'big_a': n0(BIG_N * BIG_C0), 'big_b': n0(BIG_D * 1225), 'big_cn': n0(c(BIG_N, BIG_C0, BIG_D)), 'big_s49': n0(S(49, BIG_C0, BIG_D)),
     'big_bl': n0(BL(BIG_N, BIG_C0, BIG_D)), 'big_blw': n0(W_ * c(BIG_N, BIG_C0, BIG_D)), 'big_blr': n0(R_ * S(49, BIG_C0, BIG_D)),
     'big_usd': f'{S(BIG_N, BIG_C0, BIG_D) * PRICE / 1e6:.2f}', 'big_busd': f'{BL(BIG_N, BIG_C0, BIG_D) * PRICE / 1e6:.2f}', 'big_wan': f'{S(BIG_N, BIG_C0, BIG_D)/1e4:.0f}',
     'st_max_s': n0(ST_MAX[1]), 'st_bud_n': str(ST_BUD[0]), 'st_bud_s': n0(ST_BUD[1]), 'st_bud_over': n0(ST_BUD[1] - BUD), 'st_same_n': str(ST_SAME[0]), 'st_same_s': n0(ST_SAME[1]), 'rec_n': str(REC['max'][0]), 'rec_s': n0(REC['max'][1]),
     **{f'p{n}': f3(P ** n) for n in (2, 5, 10, 20)}, **{f'pp{n}': pc(P ** n) for n in (2, 5, 10, 20)}, **{f'r{n}': f3(P1 ** n) for n in (2, 5, 10, 20)}, **{f'rp{n}': pc(P1 ** n) for n in (2, 5, 10, 20)},
     's11_12': n0(S(12) - S(11)), 's11_12pc': pc((S(12) - S(11)) / S(11), 0).replace('%', '\\%'),
     'p95_10': f3(.95 ** 10), 'r95': f'{1-.05**2:.4f}', 'r95_10': f3((1 - .05 ** 2) ** 10),
     **{f'd{k_}': f'{v:.4f}'.rstrip('0') for k_, v in DIST.items()}, **{f'dp{k_}': pc(v) for k_, v in DIST.items()}, 'mean4': f'{MEAN4:.2f}', 'over3': pc(DIST[4] + DIST[5]), 'one0': f'{ONE[0]:.2f}', 'one1': f'{ONE[1]:.2f}', 'one2': f'{ONE[2]:.2f}', 'onemean': f'{ONE[1] + 2*ONE[2]:.2f}'}

# ———— 实验页用的数 ————
pairs = {}
allq = [(a, b_) for a in CITY for b_ in CITY if a != b_]
count_many([question(*p) for p in allq] + [answer(*p) for p in allq] + [t + '\n' for p in allq for t in thoughts(*p)] + [result_json(x) for x in CITY])
for a, b_ in allq:
    th = thoughts(a, b_); pairs[a + b_] = {'q': count(question(a, b_)), 'f': count(answer(a, b_)) + 1, 'th': [count(th[0] + '\n'), count(th[1] + '\n'), count(th[2])]}
toy = {'c0': C0, 'k': K, 'm': M, 'sys': T['sys'], 'uwrap': T['uwrap'], 'hdr': T['hdr'], 'rwrap': T['rwrap'], 'w': W_, 'r': R_, 'price': PRICE,
       'cities': {x: {'t': v[0], 'cond': v[1], 'h': v[2], 'call': count(call_str(x) + '<|im_end|>'), 'res': count(result_json(x))} for x, v in CITY.items()},
       'pairs': pairs, 'maxSteps': MAX_N, 'budget': BUD, 'same': SAME, 'p': P, 'f4': F4, 'w4': W4}
# 循环代码逐行标上它属于哪一步，实验 00 按步高亮
stages, st = [], 'start'
for l in CODE_LOOP.rstrip().split('\n'):
    if '②' in l: st = 'model'
    elif '④' in l: st = 'check'
    elif 'results = []' in l: st = 'exec'
    elif '⑥' in l: st = 'append'
    elif l.startswith('print'): st = 'done'
    stages.append(['' if not l or l.startswith('while') else st, l])
toy['code'] = stages
assert toy['sys'] + toy['uwrap'] + pairs[A + B]['q'] + toy['hdr'] == C0
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/agent-loop/index.html'; lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab: LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m_: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
else: raise SystemExit('实验页里没有 /*TOY*/ 标记')

# ———— 填稿 ————
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
unused = [k_ for k_ in figs if '{{' + k_ + '}}' not in src]
for k_, v in figs.items(): src = src.replace('{{' + k_ + '}}', v)
for k_, v in N.items(): src = src.replace('{{n:' + k_ + '}}', v)
# 公式里的千分位逗号写成 {,}，否则 KaTeX 会在逗号后多空一格；代码块和图不动
def fix(part):
    comma = lambda m_: re.sub(r'(?<=\d),(?=\d{3})', '{,}', m_.group(0))
    part = re.sub(r'\$\$[\s\S]*?\$\$', comma, part)
    return re.sub(r'(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$(?!\$)', comma, part)
src = ''.join(x if x.startswith(('```', '<figure')) else fix(x) for x in re.split(r'(```[\s\S]*?```|<figure[\s\S]*?</figure>)', src))
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src)
assert not left and not unused, (left, unused)
(ROOT / 'src/content/blog/agent-loop.md').write_text(src, encoding='utf-8')
print({k_: v for k_, v in N.items() if not k_.startswith(('msg', 'code', 'timeout'))})
