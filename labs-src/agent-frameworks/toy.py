"""Agent 框架全景一讲的贯穿算例：文章分镜图、代码块与文中数字都从这里来。
运行：python3 labs-src/agent-frameworks/toy.py
  → 真的执行文章里的手写循环、和那段十行的「画成图」的循环（模型换成一个按规则写便条的假客户端），核对两边的消息数组一字不差
  → 模拟第 4 步挂掉、从存档接着跑，数出重做了几步、多发多少 token
  → 按各框架源码里的规则，从同一个 Python 函数推出各自发给模型的工具清单
  → 生成 src/content/blog/agent-frameworks.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好），写出 toy.json
框架的类名、默认值、提示词长度由 check_sources.py 联网对照官方源码核对，这里只记结果（FACTS）。
token 数的数法与工具调用、Agent Loop 两讲相同：按 Qwen 的 Hermes 式模板写成一串，特殊 token 各算 1 个，其余用 o200k 数。
"""
import ast, copy, inspect, json, math, pathlib, re, subprocess, sys, types
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FACTS = {'todo_sys': 285, 'todo_tool': 824, 'summ_trim': 4000, 'summ_keep': 20}

# ———— token 计数 ————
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

# ———— 工具与模板（和工具调用、Agent Loop 两讲一字不差） ————
DESC = "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。"
PARAM = "城市名，例如 北京"
SCHEMA = {"type": "object", "properties": {"city": {"type": "string", "description": PARAM}}, "required": ["city"]}
TOOL_JSON = json.dumps({"type": "function", "function": {"name": "get_weather", "description": DESC, "parameters": SCHEMA}}, ensure_ascii=False)
SYS = ('<|im_start|>system\n你是一个乐于助人的助手。\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n'
       'You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + TOOL_JSON + '\n</tools>\n\n'
       'For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n'
       '{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call><|im_end|>\n')
HDR = '<|im_start|>assistant\n'
def call_str(c): return '<tool_call>\n{"name": "get_weather", "arguments": {"city": "%s"}}\n</tool_call>' % c
Q = '北京和上海现在哪个更热？'
ANSWER = '上海更热：上海 24 ℃，北京 19 ℃，高 5 ℃。'
def in_tokens(messages):                                       # 逐段数再相加，分段方式与 Agent Loop 一讲相同，数字才对得上
    segs = [SYS]
    for m in messages:
        c = m['content']
        if m['role'] == 'user' and isinstance(c, str): segs += ['<|im_start|>user\n<|im_end|>\n', c]
        elif m['role'] == 'user':
            segs.append('\n<|im_start|>user\n')
            for i, b in enumerate(c): segs += [('\n' if i else '') + '<tool_response>\n', b['content'], '\n</tool_response>']
            segs.append('<|im_end|>\n')
        else:
            b = c[0] if isinstance(c[0], dict) else vars(c[0])
            segs += [HDR, b['text'] if b['type'] == 'text' else call_str(b['input']['city']), '<|im_end|>']
    return sum(count(x) for x in segs) + count(HDR)

# ———— 文章里的手写版：三段代码，原样执行 ————
CODE_TOOL = '''WEATHER = {    # 示例数据；真的程序在这里请求天气接口
    "北京": {"temperature": 19, "unit": "C", "condition": "小雨", "humidity": 86},
    "上海": {"temperature": 24, "unit": "C", "condition": "多云", "humidity": 71},
}

def get_weather(city):
    return json.dumps({"city": city, **WEATHER[city]}, ensure_ascii=False)
'''
CODE_SCHEMA = '''TOOLS = [{
    "name": "get_weather",
    "description": "%s",
    "input_schema": {
        "type": "object",
        "properties": {"city": {"type": "string", "description": "%s"}},
        "required": ["city"],
    },
}]
''' % (DESC, PARAM)
CODE_RUN = '''def run_tool(name, args):
    if name == "get_weather":
        return get_weather(**args)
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
class Fake:
    """假客户端：形状和 anthropic.Anthropic() 一样，「模型」按规则写便条：还缺哪个城市的气温就查哪个，都有了就回答。"""
    def __init__(self): self.sent, self.n, self.messages = [], 0, self
    def create(self, model, max_tokens, tools, messages):
        assert tools[0]['name'] == 'get_weather'
        n_in = in_tokens(messages); self.sent.append(n_in)
        got = {json.loads(b['content']).get('city') for m in messages if isinstance(m['content'], list) and m['role'] == 'user' for b in m['content']}
        need = [c for c in ('北京', '上海') if c not in got]
        mk = lambda **k: types.SimpleNamespace(**k)
        if need: self.n += 1; blocks = [mk(type='tool_use', id=f'toolu_{self.n:02d}', name='get_weather', input={'city': need[0]})]
        else: blocks = [mk(type='text', text=ANSWER)]
        return mk(content=blocks, stop_reason='tool_use' if need else 'end_turn', usage=mk(input_tokens=n_in))
def plain(ms): return [{'role': m['role'], 'content': m['content'] if isinstance(m['content'], str) else [b if isinstance(b, dict) else vars(b) for b in m['content']]} for m in ms]
def env():
    ns = {'json': json, 'client': Fake(), 'print': lambda *a: None}
    for c in (CODE_TOOL, CODE_SCHEMA, CODE_RUN): exec(c, ns)
    return ns
hand = env(); exec(CODE_LOOP, hand); MSGS = plain(hand['messages']); SENT = hand['client'].sent
assert hand['TOOLS'][0]['input_schema'] == SCHEMA and hand['TOOLS'][0]['description'] == DESC
assert len(MSGS) == 6 and MSGS[-1]['content'][0]['text'] == ANSWER
assert SENT == [193, 258, 323], SENT              # 和 Agent Loop 一讲的 c_1、c_2、c_3 一样

# ———— 同一个循环写成「节点 + 边」：文章里那十行，原样执行 ————
CODE_NODES = '''def call_model(state):    # 节点 model：②③
    out = client.messages.create(
        model="claude-sonnet-5-6", max_tokens=1024,
        tools=TOOLS, messages=state["messages"])
    return {"messages": [{"role": "assistant", "content": out.content}]}

def call_tools(state):    # 节点 tools：⑤⑥
    notes = [b for b in state["messages"][-1]["content"] if b.type == "tool_use"]
    results = [{"type": "tool_result", "tool_use_id": b.id,
                "content": run_tool(b.name, b.input)} for b in notes]
    return {"messages": [{"role": "user", "content": results}]}

def next_step(state):    # model 后面的条件边：④
    last = state["messages"][-1]["content"]
    return "tools" if any(b.type == "tool_use" for b in last) else "END"
'''
CODE_MINI = '''nodes = {"model": call_model, "tools": call_tools}
edges = {"model": next_step, "tools": lambda state: "model"}

def run_graph(state, at):
    while at != "END":
        update = nodes[at](state)    # 跑当前这个节点
        state["messages"] += update["messages"]    # 把它交回来的并进 state
        at = edges[at](state)    # 问边：下一站去哪
        save(state, at)    # 存一份
    return state

run_graph({"messages": [{"role": "user", "content": "北京和上海现在哪个更热？"}]}, at="model")
'''
class Crash(Exception): pass
def graph_env(crash_at=None):
    """crash_at：第几次执行工具时进程挂掉。saves 相当于磁盘，挂了也还在。"""
    ns = env(); ns['saves'] = []; ns['tool_calls'] = 0
    ns['save'] = lambda state, at: ns['saves'].append((copy.deepcopy(state), at))
    real = ns['run_tool']
    def run_tool(name, args):
        ns['tool_calls'] += 1
        if ns['tool_calls'] == crash_at: raise Crash
        return real(name, args)
    ns['run_tool'] = run_tool
    return ns
g = graph_env(); exec(CODE_NODES, g); exec(CODE_MINI, g)
assert plain(g['saves'][-1][0]['messages']) == MSGS and g['client'].sent == SENT      # 两种写法，数组一字不差
STEPS = [(len(s['messages']), at) for s, at in g['saves']]
assert STEPS == [(2, 'tools'), (3, 'model'), (4, 'tools'), (5, 'model'), (6, 'END')], STEPS
# 把 tools → model 这条边写错成 tools → END 会怎样
cut = graph_env(); exec(CODE_NODES, cut); exec(CODE_MINI.replace('"tools": lambda state: "model"', '"tools": lambda state: "END"'), cut)
assert len(cut['saves'][-1][0]['messages']) == 3
# 查上海（第 4 步）时挂掉
h = env(); n_ = [0]; real_ = h['run_tool']
def dying(name, args):
    n_[0] += 1
    if n_[0] == 2: raise Crash
    return real_(name, args)
h['run_tool'] = dying
try: exec(CODE_LOOP, h); raise SystemExit('应该挂掉')
except Crash: pass
h2 = env(); exec(CODE_LOOP, h2); HAND_CALLS = len(h['client'].sent) + len(h2['client'].sent); HAND_TOK = sum(h['client'].sent) + sum(h2['client'].sent)
d = graph_env(crash_at=2); exec(CODE_NODES, d)
try: exec(CODE_MINI, d); raise SystemExit('应该挂掉')
except Crash: pass
state, at = copy.deepcopy(d['saves'][-1]); assert (len(state['messages']), at) == (4, 'tools')
d['run_graph'](state, at); assert plain(d['saves'][-1][0]['messages']) == MSGS
CK_CALLS, CK_TOK = len(d['client'].sent), sum(d['client'].sent)
assert (HAND_CALLS, CK_CALLS, HAND_TOK - CK_TOK) == (5, 3, SENT[0] + SENT[1])

# ———— 三家（四种）写法：只检查语法，没有安装运行 ————
DOC_FN = '''def get_weather(city: str) -> str:
    """%s

    Args:
        city: %s
    """
    return json.dumps({"city": city, **WEATHER[city]}, ensure_ascii=False)
''' % (DESC, PARAM)
CODE_DECO = '@tool\n' + DOC_FN
CODE_LC = '''from langchain.agents import create_agent
from langchain.tools import tool

@tool
''' + DOC_FN + '''
agent = create_agent("anthropic:claude-sonnet-5-6", tools=[get_weather])
result = agent.invoke({"messages": [{"role": "user", "content": "北京和上海现在哪个更热？"}]})
print(result["messages"][-1].text)
'''
CODE_OA = '''from agents import Agent, Runner
from agents.decorators import tool

@tool
''' + DOC_FN + '''
agent = Agent(name="天气助手", model="gpt-6.2-sol", tools=[get_weather])
result = Runner.run_sync(agent, "北京和上海现在哪个更热？")
print(result.final_output)
'''
CODE_CA = '''from claude_agent_sdk import (ClaudeAgentOptions, ResultMessage,
                              create_sdk_mcp_server, query, tool)

@tool("get_weather", "%s", {"city": str})
async def get_weather(args):
    city = args["city"]
    text = json.dumps({"city": city, **WEATHER[city]}, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}]}

options = ClaudeAgentOptions(
    model="claude-sonnet-5-6",
    mcp_servers={"weather": create_sdk_mcp_server("weather", tools=[get_weather])},
    allowed_tools=["mcp__weather__get_weather"],
)

async def main():
    async for msg in query(prompt="北京和上海现在哪个更热？", options=options):
        if isinstance(msg, ResultMessage):
            print(msg.result)

asyncio.run(main())
''' % DESC
CODE_LG = '''from langchain.chat_models import init_chat_model
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

model = init_chat_model("anthropic:claude-sonnet-5-6").bind_tools([get_weather])

def call_model(state):
    return {"messages": [model.invoke(state["messages"])]}

def next_step(state):
    return "tools" if state["messages"][-1].tool_calls else END

graph = StateGraph(MessagesState)
graph.add_node("model", call_model)
graph.add_node("tools", ToolNode([get_weather]))
graph.add_edge(START, "model")
graph.add_conditional_edges("model", next_step, ["tools", END])
graph.add_edge("tools", "model")
agent = graph.compile()
'''
CODE_CKPT = '''import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

db = sqlite3.connect("weather.db", check_same_thread=False)
agent = graph.compile(checkpointer=SqliteSaver(db))
config = {"configurable": {"thread_id": "q-001"}}    # 这次对话的编号

agent.invoke({"messages": [{"role": "user", "content": "北京和上海现在哪个更热？"}]}, config)
# 进程在半路挂了。重启以后，用同一个编号、不给新输入：
agent.invoke(None, config)
'''
CODE_ASK = '''from langgraph.types import Command, interrupt

@tool
def get_weather(city: str) -> str:
    """……（和前面一样）"""
    answer = interrupt(f"要花钱查{city}的天气，同意吗？")    # 停在这里等人
    if answer != "同意":
        return "用户没有同意这次查询。"
    return json.dumps({"city": city, **WEATHER[city]}, ensure_ascii=False)
'''
CODE_RESUME = '''agent.invoke({"messages": [{"role": "user", "content": "北京和上海现在哪个更热？"}]}, config)
# 走到 interrupt 就返回了。可以关机，明天再来：
agent.invoke(Command(resume="同意"), config)
'''
for c in (CODE_LC, CODE_OA, CODE_CA, CODE_LG, CODE_CKPT, CODE_ASK, CODE_RESUME, CODE_DECO): ast.parse(c)
# 「你要写的行数」：去掉空行、import、天气数据，只数工具 + 清单 + 循环 / 配置
def nlines(*cs):
    n = 0
    for c in cs:
        body = [l for l in re.sub(r'^from [^\n]*\([^)]*\)|^(from|import) [^\n]*', '', c, flags=re.M).split('\n') if l.strip()]
        n += len(body)
    return n
WEATHER_LINES = 4
LINES = {'hand': nlines(CODE_TOOL, CODE_SCHEMA, CODE_RUN, CODE_LOOP) - WEATHER_LINES, 'lc': nlines(CODE_LC), 'oa': nlines(CODE_OA), 'ca': nlines(CODE_CA)}

# ———— 同一个函数，各家生成的工具清单（规则照各家源码：langchain-core 的 function_calling.py、openai-agents 的 function_schema.py 与 strict_schema.py、claude-agent-sdk 的 __init__.py） ————
ns_ = {'json': json, 'WEATHER': {}}; exec(DOC_FN, ns_); fn = ns_['get_weather']; doc = inspect.getdoc(fn)
head_, args_ = doc.split('\n\nArgs:\n'); pdesc = args_.strip().split(': ', 1)[1]
assert head_ == DESC and pdesc == PARAM
JS_LC = {"name": fn.__name__, "description": doc, "input_schema": {"properties": {"city": {"type": "string"}}, "required": ["city"], "type": "object"}}
JS_OA = {"type": "function", "name": fn.__name__, "description": head_, "strict": True,
         "parameters": {"properties": {"city": {"description": pdesc, "title": "City", "type": "string"}}, "required": ["city"],
                        "title": f"{fn.__name__}_args", "type": "object", "additionalProperties": False}}
def pretty(o):
    s = json.dumps(o, ensure_ascii=False, indent=2)
    s = re.sub(r'\[\s*"city"\s*\]', '["city"]', s)
    return re.sub(r'"city": \{\s*([^{}]*?)\s*\}', lambda m: '"city": {' + re.sub(r'\s*\n\s*', ' ', m.group(1)) + '}', s)
json.loads(pretty(JS_LC)); json.loads(pretty(JS_OA))

# ———— 加一行 TodoListMiddleware()：每次请求多两段英文 ————
E_ = FACTS['todo_sys'] + FACTS['todo_tool']
S3 = sum(SENT)
WITH = [c + E_ for c in SENT]

# ———— SVG 小工具（与 Agent Loop 一讲同一套）：颜色只用 CSS 变量 ————
# 整讲的颜色：模型 accent 蓝；工具与工具结果 ok 绿；程序的其他部分 muted / line 灰；用户 fg；出错、停止与多花的量 warn 橙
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
def arrow(x1, y1, x2, y2, col='muted', w=2, dash=None):
    ang = math.atan2(y2-y1, x2-x1)
    return line(x1, y1, x2 - 8*math.cos(ang), y2 - 8*math.sin(ang), col, w, dash) + head(x2, y2, ang, col)
def path(pts, col='muted', w=2, dash=None):                     # 折线，末段带箭头
    (x1, y1), (x2, y2) = pts[-2:]; ang = math.atan2(y2-y1, x2-x1)
    q = pts[:-1] + [(x2 - 8*math.cos(ang), y2 - 8*math.sin(ang))]
    return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in q)}" {S_(col, w, dash)}/>' + head(x2, y2, ang, col)
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,.5):.1f}" height="{max(h,.5):.1f}" rx="{rx}" style="fill:var(--{col}){f";fill-opacity:{op}" if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def node(x, y, w, h, col, s, size=15, weight=600, sw=2, op=.12, rx=6):    # 带浅底的框 + 居中的字
    return rect(x, y, w, h, col, rx, op) + box(x, y, w, h, col, sw, rx) + text(x + w/2, y + h/2 + size*.36, s, 'fg', size, 'middle', weight)
def fig(h, label, body, cap, w=480):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
n0 = lambda v: f'{v:,.0f}'
figs = {}

# 图 1–5：五块，一次搬走一块
LX, RX, BW, RH, GAP, Y0 = 8, 254, 214, 34, 9, 44
ROWS = [('ok', '工具函数', None), ('ok', '工具清单', '@tool'), ('ok', '⑤⑥ 执行，追加结果', 'ToolNode'),
        ('accent', '②③④ 调模型，判断停', 'create_agent'), ('muted', '① 消息数组', 'state')]
def moved(k):                                                   # 前 k 块已在右边，第 k 块是刚搬的
    H = Y0 + 5 * (RH + GAP) + 6
    b = rect(RX - 10, 30, 480 - RX + 6, H - 34, 'line', 10, .45)
    b += text(LX + BW/2, 20, '你写的', 'fg', 16, 'middle', 700) + text(RX + BW/2, 20, '框架写的', 'fg', 16, 'middle', 700)
    for i, (col, l, r) in enumerate(ROWS):
        y = Y0 + i * (RH + GAP)
        if i == 0 or i > k: b += node(LX, y, BW, RH, col, l)
        else:
            b += box(LX, y, BW, RH, 'muted', 1.2, 6, '3 5') + node(RX, y, BW, RH, col, r, 15, 600, 3 if i == k else 1.6)
            if i == k: b += text(LX + BW/2 - 14, y + RH/2 + 5.4, l, 'muted', 14, 'middle') + arrow(LX + BW - 22, y + RH/2, RX - 2, y + RH/2, 'fg', 2.4)
    return H, b
MCAP = ['手写版：五块都在左边。右边灰色的那一栏是框架，现在是空的。', '工具清单搬走了：从函数生成，不用再手写 JSON。', '执行和追加结果搬走了。', '调模型和判断停搬走了，<code>while</code> 也跟着走了。', '消息数组搬走了。左边只剩工具函数。']
for k in range(5):
    H, b = moved(k); figs[f'fig{k+1}'] = fig(H, ['手写版的五块代码', '搬走工具清单', '搬走执行工具', '搬走调模型和判断停', '搬走消息数组'][k], b, MCAP[k])

# 图 6：剩下的部件
REST = [('上下文窗口', '压缩历史', 'SummarizationMiddleware'), ('RAG', '检索', 'as_retriever()'), ('MCP', '连外面的工具', 'MCPAdapter'), ('流式输出', '一段段送出去', 'stream()'),
        ('Trace 与 Eval', '记下每一步', 'LangSmith'), ('Harness', '动手前问人', 'HumanInTheLoopMiddleware'), ('网关与编排', '换备用模型', 'ModelFallbackMiddleware')]
b = rect(258, 30, 222, 7 * 36 + 12, 'line', 10, .45) + text(124, 20, '前面几讲讲过的', 'fg', 16, 'middle', 700) + text(369, 20, 'LangChain 里的名字', 'fg', 16, 'middle', 700)
for i, (l1, l2, r) in enumerate(REST):
    y = 40 + i * 36
    b += text(8, y + 19, l1, 'muted', 14) + text(114, y + 19, l2, 'fg', 15, weight=600) + arrow(222, y + 14, 262, y + 14, 'muted', 1.6) + node(266, y, 208, 28, 'muted', r, 14, 600, 1.4)
yb = 40 + 7 * 36 + 22
b += node(8, yb, 466, 32, 'accent', '模型 API：两边最后发出去的是同一种请求', 15)
figs['fig6'] = fig(yb + 38, '其余七个部件在 LangChain 里的名字', b, '左边两列：哪一讲、讲的是什么。右边：LangChain 里对应的类或函数。')

# 图 7：同一个循环画成图
def graph_fig():
    mx, my, tx, ty, ex = 240, 92, 116, 214, 370
    b = box(mx - 42, 12, 84, 30, 'muted', 1.6, 15) + text(mx, 32, 'START', 'fg', 15, 'middle', 600)
    b += arrow(mx, 42, mx, my - 2, 'muted')
    b += node(mx - 60, my, 120, 40, 'accent', 'model', 17) + node(tx - 60, ty, 120, 40, 'ok', 'tools', 17)
    b += rect(ex - 42, ty + 4, 84, 32, 'warn', 16, .12) + box(ex - 42, ty + 4, 84, 32, 'warn', 2, 16) + text(ex, ty + 25.5, 'END', 'fg', 15, 'middle', 600)
    b += arrow(mx - 22, my + 40, tx + 34, ty - 2, 'fg', 2, '6 4') + arrow(mx + 22, my + 40, ex - 16, ty + 2, 'fg', 2, '6 4')
    b += text(mx - 6, 178, '有便条', 'fg', 15, 'middle') + text(ex + 4, 178, '没有便条', 'fg', 15, 'middle')
    b += path([(tx - 60, ty + 20), (22, ty + 20), (22, my + 20), (mx - 62, my + 20)], 'fg')
    b += text(34, my + 12, '固定的边', 'muted', 14) + text(mx + 74, my + 25, '虚线：条件边', 'muted', 14)
    return 264, b
H, b = graph_fig(); figs['fig7'] = fig(H, 'model 和 tools 两个节点，model 后面是条件边', b, '蓝框和绿框是节点，箭头是边。<code>model</code> 后面的两条虚线合起来是一条条件边：走哪条，看 <code>state</code> 里的最后一条消息。')

# 图 8：五步，每一步 state 里多一条
LAB = [('问题', 'fg'), ('查北京', 'accent'), ('19 ℃', 'ok'), ('查上海', 'accent'), ('24 ℃', 'ok'), ('回答', 'accent')]
WHO = ['开始', 'model', 'tools', 'model', 'tools', 'model']; NXT = ['model'] + [at for _, at in STEPS]
cw, x0 = 70, 58; b = ''
for i in range(6):
    x = x0 + i * cw; colw = {'model': 'accent', 'tools': 'ok'}.get(WHO[i], 'muted')
    b += text(x + 31, 20, '开始' if i == 0 else f'第 {i} 步', 'muted', 14, 'middle') + text(x + 31, 41, '' if i == 0 else WHO[i], colw, 15, 'middle', 700).replace('></text>', '> </text>')
    for j in range(i + 1):
        s, col = LAB[j]; y = 54 + j * 27
        b += (node(x, y, 62, 23, col, s, 14, 700, 2.2, .22, 4) if j == i else box(x, y, 62, 23, 'line', 1.2, 4) + text(x + 31, y + 16.5, s, 'muted', 14, 'middle'))
    b += text(x + 31, 240, NXT[i], {'model': 'accent', 'tools': 'ok', 'END': 'warn'}[NXT[i]], 15, 'middle', 700)
b += text(4, 72, 'state', 'fg', 15, weight=600) + text(4, 240, '下一站', 'fg', 15, weight=600)
b = b.replace(text(x0 + 31, 41, '', 'muted', 15, 'middle', 700).replace('></text>', '> </text>'), '')
figs['fig8'] = fig(252, '五步里 state 的变化', b, '每一列是跑完那一步以后的 <code>state</code>。描粗的是这一步新加的那条，最下面是边给出的下一站。')

# 图 9：第 4 步挂掉以后
def crash_fig():
    bw, bh, gp = 45, 34, 4; b = ''
    seq = [('模型', 'accent'), ('北京', 'ok'), ('模型', 'accent'), ('上海', 'ok')]
    xr = 8 + 4 * (bw + gp) + 24
    for li, (y, title, rest, redo) in enumerate([(40, '手写：数组只在内存里', seq + [('模型', 'accent')], 3), (152, '有存档：每一步之后存一份', [seq[3], ('模型', 'accent')], 0)]):
        b += text(8, y - 12, title, 'fg', 15, weight=700)
        for i, (s, col) in enumerate(seq):
            x = 8 + i * (bw + gp); last = i == 3
            b += (box(x, y, bw, bh, 'warn', 2, 6, '4 3') + text(x + bw/2, y + 22, s, 'muted', 14, 'middle')) if last else node(x, y, bw, bh, col, s, 14)
            if li == 1 and not last: b += rect(x + bw/2 - 9, y + bh + 6, 18, 14, 'muted', 2, .8) + line(x + bw/2 - 5, y + bh + 11, x + bw/2 + 5, y + bh + 11, 'bg', 1.6) + line(x + bw/2 - 5, y + bh + 15, x + bw/2 + 5, y + bh + 15, 'bg', 1.6)
        for i, (s, col) in enumerate(rest): b += node(xr + i * (bw + gp), y, bw, bh, col, s, 14)
        if redo:
            xb = xr + redo * (bw + gp) - gp
            b += f'<path d="M{xr} {y+bh+6} v6 H{xb} v-6" {S_("warn", 2)}/>' + text((xr + xb)/2, y + bh + 29, f'重做，多发 {HAND_TOK - CK_TOK} token', 'warn', 14, 'middle', 600)
    xc = xr - 14
    b += line(xc, 34, xc, 212, 'warn', 2, '5 4') + text(xc, 230, '进程挂了，重启', 'warn', 14, 'middle', 600)
    return 240, b
H, b = crash_fig(); figs['fig9'] = fig(H, '进程挂掉以后，手写版从头来，有存档的从第 4 步接着跑', b, '虚线框是正做到一半、没做完的那一步。灰色小方块是存档。')

# 图 10：工具抛异常，模型读到什么
def err_fig():
    b = node(60, 8, 360, 36, 'ok', '工具抛出：天气接口 10 s 内没有响应', 15) + arrow(240, 44, 240, 68, 'muted')
    b += text(8, 88, '框架', 'muted', 14) + text(150, 88, '模型读到的', 'muted', 14)
    rows = [('LangChain', '什么都没有，整次运行停下', 'warn'), ('OpenAI', 'An error occurred while running the tool.', 'fg'), ('Claude', '天气接口 10 s 内没有响应', 'ok'), ('LlamaIndex', '天气接口 10 s 内没有响应', 'ok')]
    for i, (a, s, col) in enumerate(rows):
        y = 98 + i * 40
        b += text(8, y + 21, a, 'fg', 15, weight=700) + rect(142, y, 330, 32, col if col != 'fg' else 'muted', 6, .12) + box(142, y, 330, 32, col if col != 'fg' else 'muted', 1.6, 6) + text(152, y + 21, s, 'fg', 15)
    return 262, b
H, b = err_fig(); figs['fig10'] = fig(H, '同一个异常，四家默认让模型读到的内容', b, '全是默认设置。LangChain 那一行，LangGraph 的 <code>ToolNode</code> 也一样。')

# 图 11：加一行中间件
def todo_fig():
    sc = 330 / WITH[-1]; x0 = 62; b = ''
    for i, (c0, c1) in enumerate(zip(SENT, WITH)):
        y = 14 + i * 74
        b += text(4, y + 31, f'第 {i+1} 圈', 'fg', 15, weight=600)
        b += rect(x0, y, c0*sc, 22, 'muted', 3, .75) + text(x0 + c0*sc + 8, y + 16.5, n0(c0), 'fg', 15)
        b += rect(x0, y + 26, c0*sc, 22, 'muted', 3, .75) + rect(x0 + c0*sc, y + 26, E_*sc, 22, 'warn', 3, .85) + text(x0 + c1*sc + 8, y + 42.5, n0(c1), 'fg', 15, weight=700)
    y = 14 + 3 * 74 + 8
    b += rect(x0, y - 11, 14, 14, 'muted', 2, .75) + text(x0 + 20, y + 1, '原来的请求', 'fg', 14) + rect(x0 + 120, y - 11, 14, 14, 'warn', 2, .85) + text(x0 + 140, y + 1, f'中间件加的两段英文，{n0(E_)}', 'fg', 14)
    return y + 12, b
H, b = todo_fig(); figs['fig11'] = fig(H, '加一行中间件前后，每圈发送的 token 数', b, '每圈两条：上面是原来的，下面是加了 <code>TodoListMiddleware()</code> 之后的。')

# 图 12：出问题时要穿过几层
def layers_fig():
    cols = [('手写', [('你的代码', 'fg'), ('anthropic 包', 'muted')]),
            ('LangChain', [('你的代码', 'fg'), ('LangGraph 引擎', 'muted'), ('create_agent 的节点', 'muted'), ('中间件', 'muted'), ('langchain-core', 'muted'), ('langchain-anthropic', 'muted'), ('anthropic 包', 'muted')]),
            ('Claude Agent SDK', [('你的代码', 'fg'), ('claude_agent_sdk', 'muted'), ('Claude Code', 'muted')])]
    b = ''; w = 148; yb = 34 + 7 * 34
    for i, (t, ls) in enumerate(cols):
        x = 4 + i * 162
        b += text(x + w/2, 20, t, 'fg', 15, 'middle', 700)
        for j, (s, col) in enumerate(ls): b += node(x, 34 + j * 34, w, 27, col, s, 14, 600, 1.5)
        b += arrow(x + w/2, 34 + len(ls) * 34 - 7, x + w/2, yb + 5, 'muted', 1.6)
    x = 4 + 2 * 162; y = 34 + 2 * 34 - 3.5
    b += line(x - 6, y, x + w + 4, y, 'warn', 2, '5 4')
    b += text(x + w/2 + 8, y + 52, '橙线以下是', 'warn', 14) + text(x + w/2 + 8, y + 70, '另一个进程', 'warn', 14)
    b += node(4, yb + 6, 472, 30, 'accent', '发给模型 API 的请求', 15)
    return yb + 42, b
H, b = layers_fig(); figs['fig12'] = fig(H, '你的代码和模型请求之间隔着几层', b, '从上往下，是一次调用要经过的层。')

# 图 13：怎么选
def choose_fig():
    qs = [('问一句，转几圈，答一句就完？', '手写循环'), ('只用 Claude，主要读写文件、跑命令？', 'Claude Agent SDK'), ('只用 OpenAI 的模型？', 'OpenAI Agents SDK'),
          ('核心是在大量文档里检索？', 'LlamaIndex'), ('要停下来等人、断点续跑、分支？', 'LangGraph')]
    b = ''
    for i, (q, a) in enumerate(qs):
        y = 8 + i * 58
        b += box(6, y, 270, 36, 'muted', 1.6) + text(141, y + 23.5, q, 'fg', 15, 'middle') + arrow(276, y + 18, 324, y + 18, 'fg') + text(298, y + 12, '是', 'fg', 14, 'middle') + node(326, y, 150, 36, 'fg', a, 15, op=.08)
        b += arrow(141, y + 36, 141, y + 56, 'fg') + text(151, y + 51, '否', 'fg', 14)
    y = 8 + 5 * 58
    b += node(6, y, 270, 36, 'fg', 'LangChain 的 create_agent', 15, op=.08)
    return y + 44, b
H, b = choose_fig(); figs['fig13'] = fig(H, '从上往下问五个问题，选一个框架', b, '从上往下问，第一个答「是」的就停。')

# 图 14：整个 Agent 篇在一张图上
def recap_fig():
    b = box(108, 8, 236, 196, 'muted', 1.8, 12) + text(226, 30, '模型外面的程序', 'fg', 15, 'middle', 700) + text(226, 49, 'Harness', 'muted', 14, 'middle')
    for y, a, l in [(60, '消息数组', '上下文窗口'), (108, 'while 循环', 'Agent Loop'), (156, '执行工具', '工具调用')]:
        b += node(120, y, 104, 34, 'ok' if a == '执行工具' else 'muted', a, 15) + text(234, y + 22, l, 'muted', 14)
    b += node(390, 60, 84, 60, 'accent', '模型', 17) + arrow(346, 78, 388, 78, 'muted') + arrow(388, 102, 346, 102, 'accent')
    b += text(476, 48, 'Prompt 工程', 'muted', 14, 'end') + text(476, 140, '网关与编排', 'muted', 14, 'end')
    b += node(6, 60, 62, 60, 'fg', '用户', 16) + arrow(68, 78, 106, 78, 'muted') + arrow(106, 102, 68, 102, 'accent') + text(4, 140, '流式输出', 'muted', 14)
    b += arrow(172, 204, 172, 234, 'ok') + node(6, 236, 468, 34, 'ok', '外面的世界：资料库、别人的工具、网页', 15)
    b += text(6, 290, 'RAG', 'muted', 14) + text(150, 290, 'MCP', 'muted', 14) + text(270, 290, 'AI 怎么浏览网页、操作电脑', 'muted', 14)
    b += rect(6, 304, 468, 26, 'line', 6, .8) + text(240, 322, 'Trace 与 Eval：把上面的每一步都记下来，再打分', 'fg', 14, 'middle')
    return 336, b
H, b = recap_fig(); figs['fig14'] = fig(H, '整个 Agent 篇的各讲在一个 Agent 里的位置', b, '灰字是讲名，写在它讲的那个部件旁边。')

# ———— 文中数字 ————
js = lambda i: json.dumps(MSGS[i], ensure_ascii=False)
N = {'code_tool': CODE_TOOL, 'code_schema': CODE_SCHEMA, 'code_run': CODE_RUN, 'code_loop': CODE_LOOP, 'code_deco': CODE_DECO, 'code_lc': CODE_LC, 'code_oa': CODE_OA, 'code_ca': CODE_CA,
     'code_nodes': CODE_NODES, 'code_mini': CODE_MINI, 'code_lg': CODE_LG, 'code_ckpt': CODE_CKPT, 'code_ask': CODE_ASK, 'code_resume': CODE_RESUME, 'js_lc': pretty(JS_LC), 'js_oa': pretty(JS_OA)}
N = {k: v.rstrip() for k, v in N.items()}
N |= {'c1': n0(SENT[0]), 'c2': n0(SENT[1]), 'c3': n0(SENT[2]), 's3': n0(S3), 'redo': n0(HAND_TOK - CK_TOK), 'hand_calls': str(HAND_CALLS), 'ck_calls': str(CK_CALLS),
      'l_hand': str(LINES['hand']), 'l_lc': str(LINES['lc']), 'l_oa': str(LINES['oa']), 'l_ca': str(LINES['ca']), 'l_diff': str(LINES['hand'] - LINES['lc']),
      'ts': n0(FACTS['todo_sys']), 'tt': n0(FACTS['todo_tool']), 'e': n0(E_), 'w1': n0(WITH[0]), 'w1x': f'{WITH[0]/SENT[0]:.1f}', 'e3': n0(3*E_), 'ws3': n0(S3 + 3*E_), 'wsx': f'{(S3 + 3*E_)/S3:.1f}', 'e20': n0(20*E_),
      'trim': n0(FACTS['summ_trim']), 'keep': str(FACTS['summ_keep']), 'unread': n0(10000 - FACTS['summ_trim'])}
(HERE / 'toy.json').write_text(json.dumps({'sent': SENT, 'with': WITH, 'steps': STEPS, 'lines': LINES, 'hand_calls': HAND_CALLS, 'ck_calls': CK_CALLS, 'redo': HAND_TOK - CK_TOK, 'facts': FACTS, 'messages': MSGS}, ensure_ascii=False, indent=1), encoding='utf-8')

# ———— 填稿 ————
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
unused = [k_ for k_ in figs if '{{' + k_ + '}}' not in src]
unused_n = [k_ for k_ in N if '{{n:' + k_ + '}}' not in src]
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
(ROOT / 'src/content/blog/agent-frameworks.md').write_text(src, encoding='utf-8')
print({k_: v for k_, v in N.items() if not k_.startswith(('js_', 'code'))}, '没用到：', unused_n, LINES)
