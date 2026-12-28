"""Trace 与 Eval 一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/trace-eval/toy.py
  → 真的执行文章里的两段代码（模型换成按规则写便条的假客户端，时钟换成虚拟时钟），核对 span 的父子关系
  → 用 run.mjs 跑 shared.js（span 排布、三层判分、裁判期望、拦截规则），文章和实验页用的是同一份程序
  → 生成 src/content/blog/trace-eval.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 toy.json，并把 TOY 与 shared.js 嵌进实验页的 /*TOY*/…/*END*/ 与 /*SHARED*/…/*ENDSHARED*/ 之间
token 数的数法与 Agent Loop 一讲相同：对话按 Qwen 的 Hermes 式模板写成一串，特殊 token 各算 1 个，
其余文字用实验页同源的 o200k 分词器数（count_tokens.mjs）。
"""
import json, math, pathlib, re, subprocess, types
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PRICE = {'in': 2, 'out': 10}                       # Claude Sonnet 5.6，美元 / 百万 token，2026-12-28 查

# ———— token 计数 ————
SPECIAL = ['<|im_start|>', '<|im_end|>', '<tool_call>', '</tool_call>', '<tool_response>', '</tool_response>']
SP_RE = '(' + '|'.join(map(re.escape, SPECIAL)) + ')'
_c = {}
def count(s):
    if s not in _c:
        ps = [p for p in re.split(SP_RE, s) if p]; t = [p for p in ps if p not in SPECIAL]
        r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps(t), capture_output=True, text=True, check=True)
        _c[s] = sum(json.loads(r.stdout)) + len(ps) - len(t)
    return _c[s]

# ———— 对话：两个工具、一个问题 ————
def tool(n, d, ps, req): return json.dumps({"type": "function", "function": {"name": n, "description": d, "parameters": {"type": "object", "properties": ps, "required": req}}}, ensure_ascii=False)
TOOL_JSON = tool("get_weather", "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。", {"city": {"type": "string", "description": "城市名，例如 北京"}}, ["city"]) + '\n' \
          + tool("search_web", "搜索网页，返回前 3 条结果的标题和摘要。", {"query": {"type": "string", "description": "搜索词"}}, ["query"])
SYS = ('<|im_start|>system\n你是一个乐于助人的助手。\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n'
       'You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + TOOL_JSON + '\n</tools>\n\n'
       'For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n'
       '{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call><|im_end|>\n')
Q = '北京和上海现在哪个更热？再给一句穿衣建议，一共不超过 60 字。'
HDR = '<|im_start|>assistant\n'
RES = {c: json.dumps({"city": c, "temperature": t, "unit": "C", "condition": k, "humidity": h}, ensure_ascii=False) for c, t, k, h in (('北京', 19, '小雨', 86), ('上海', 24, '多云', 71))}
TIMEOUT = '{"error": "timeout", "message": "天气接口 2 s 内没有响应，没有查到上海的天气，请稍后重试。"}'
FINAL = '上海更热：上海 24 ℃，北京 19 ℃，高 5 ℃。北京在下小雨，出门带伞，加一件薄外套；上海多云，穿长袖就够了。'
call = lambda c: '<tool_call>\n{"name": "get_weather", "arguments": {"city": "%s"}}\n</tool_call>' % c
def resp(xs): return '\n<|im_start|>user\n' + '\n'.join('<tool_response>\n' + x + '\n</tool_response>' for x in xs) + '<|im_end|>\n'
P1 = SYS + '<|im_start|>user\n' + Q + '<|im_end|>\n' + HDR
O1 = call('北京') + '\n' + call('上海') + '<|im_end|>'
P2 = P1 + O1 + resp([RES['北京'], TIMEOUT]) + HDR
O2 = call('上海') + '<|im_end|>'
P3 = P2 + O2 + resp([RES['上海']]) + HDR
O3 = FINAL + '<|im_end|>'
P2OK = P1 + O1 + resp([RES['北京'], RES['上海']]) + HDR      # 没有超时的话，第 2 次请求就是最后一次
TOY = {'q': Q, 'final': FINAL, 'res': RES, 'timeout': TIMEOUT, 'price': PRICE, 'noTimeoutIn': count(P2OK),
       'chats': [{'inT': count(P1), 'outT': count(O1), 'finish': 'tool_use', 'input': '系统提示 + 2 个工具的定义 + 用户的问题', 'output': '便条：get_weather({"city": "北京"})\n便条：get_weather({"city": "上海"})'},
                 {'inT': count(P2), 'outT': count(O2), 'finish': 'tool_use', 'input': '上一圈的全部内容 + 两张便条 + 两个结果', 'output': '便条：get_weather({"city": "上海"})'},
                 {'inT': count(P3), 'outT': count(O3), 'finish': 'end_turn', 'input': '前面的全部内容 + 上海的结果', 'output': FINAL}]}
R = json.loads(subprocess.run(['node', str(HERE / 'run.mjs')], input=json.dumps(TOY), capture_output=True, text=True, check=True).stdout)
L = R['layouts']; ACT = L['model']; SP = ACT['spans']; TOTAL = ACT['total']; ACC = ACT['acc']
assert TOTAL == 6000 and [round(s['s'], 6) == int(round(s['s'])) for s in SP]

# ———— 文章里的两段代码，原样执行 ————
CODE_SPAN = '''import time
from contextlib import contextmanager

spans, open_spans = [], []    # 全部的 span；已经开始、还没结束的 span

@contextmanager
def span(name):
    s = {"id": len(spans) + 1, "name": name, "start": time.time(),
         "parent": open_spans[-1]["id"] if open_spans else None}
    spans.append(s)
    open_spans.append(s)
    try:
        yield s                   # 到这里停下，去做 with 里面的事
    finally:
        s["end"] = time.time()    # 做完了回到这里，中途报错也一样
        open_spans.pop()
'''
CODE_LOOP = '''with span("invoke_agent"):
    while True:
        with span("turn"):
            with span("chat") as s:
                out = client.messages.create(
                    model="claude-sonnet-5-6", max_tokens=1024,
                    tools=TOOLS, messages=messages)
                s["input_tokens"] = out.usage.input_tokens
                s["output_tokens"] = out.usage.output_tokens
            messages.append({"role": "assistant", "content": out.content})
            if out.stop_reason != "tool_use":
                break
            results = []
            for block in out.content:
                if block.type == "tool_use":
                    with span(block.name) as s:
                        s["input"] = block.input
                        s["output"] = run_tool(block.name, block.input)
                        s["error"] = json.loads(s["output"]).get("error")
                    results.append({"type": "tool_result",
                                    "tool_use_id": block.id, "content": s["output"]})
            messages.append({"role": "user", "content": results})
    with span("output_check") as s:
        s["output"] = check(out.content[-1].text)
'''
class Clock:
    t = 0.0
    def time(self): return self.t
CLK = Clock(); NS = types.SimpleNamespace
def fake_env():
    seen = {'n': 0, 'sh': 0}
    def create(model, max_tokens, tools, messages):
        i = seen['n']; seen['n'] += 1; ch = TOY['chats'][i]; CLK.t += .6 + ch['outT'] / 70
        blocks = [[NS(type='tool_use', id='toolu_01', name='get_weather', input={'city': '北京'}), NS(type='tool_use', id='toolu_02', name='get_weather', input={'city': '上海'})],
                  [NS(type='tool_use', id='toolu_03', name='get_weather', input={'city': '上海'})], [NS(type='text', text=FINAL)]][i]
        assert len(messages) == 1 + 2 * i
        return NS(content=blocks, stop_reason=ch['finish'], usage=NS(input_tokens=ch['inT'], output_tokens=ch['outT']))
    def run_tool(name, args):
        if args['city'] == '北京': CLK.t += .3; return RES['北京']
        seen['sh'] += 1; CLK.t += 2 if seen['sh'] == 1 else .5
        return TIMEOUT if seen['sh'] == 1 else RES['上海']
    return {'json': json, 'client': NS(messages=NS(create=create)), 'TOOLS': [], 'messages': [{'role': 'user', 'content': Q}], 'run_tool': run_tool,
            'check': lambda t: len(re.sub(r'\s', '', t)) <= 60 and all(f'{c} {v} ℃' in t for c, v in (('北京', 19), ('上海', 24)))}
env = fake_env(); exec(CODE_SPAN, env); env['time'] = CLK; exec(CODE_LOOP, env)
got = [(s['id'], s['parent']) for s in env['spans']]
assert got == [(s['id'], s['parent']) for s in SP], got
assert env['spans'][-1]['output'] is True and [s['id'] for s in env['spans'] if s.get('error')] == [s['id'] for s in SP if s.get('err')] == [5]
assert [s.get('input_tokens') for s in env['spans'] if s['name'] == 'chat'] == [c['inT'] for c in TOY['chats']]

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, italic=False):
    ex = (f' font-weight="{weight}"' if weight else '') + (' font-style="italic"' if italic else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{ex} {C(col)}>{esc(s)}</text>'
def halo(t): return t.replace('style="', 'style="paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round;')   # 文字外面描一圈底色
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{h:.1f}" rx="{rx}" style="fill:var(--{col}){f";fill-opacity:{op}" if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def poly(pts, col, w=2.5): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {S_(col, w)}/>'
def dot(x, y, col, r=4.5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    an = math.atan2(y2 - y1, x2 - x1); k, a = 10, .42
    p = [(x2 - k * math.cos(an + d), y2 - k * math.sin(an + d)) for d in (-a, a)]
    return line(x1, y1, x2 - 8 * math.cos(an), y2 - 8 * math.sin(an), col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" {C(col)}/>'
def brace(x1, x2, y, col, up=False):                # 横向的括弧线
    d = 7 if up else -7
    return f'<path d="M{x1:.1f} {y+d:.1f} V{y:.1f} H{x2:.1f} V{y+d:.1f}" {S_(col, 1.8)}/>'
def fig(h, label, body, cap): return f'<figure class="fig">\n<svg viewBox="0 0 480 {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
n0 = lambda v: f'{v:,.0f}'
pc = lambda v, d=1: f'{v*100:.{d}f}%'
KC = {'chat': 'accent', 'tool': 'ok', 'check': 'muted', 'gap': 'line'}
def col_of(s): return 'warn' if s.get('err') else KC.get(s['kind'], 'muted')
def name_of(s): return s['name'] if s['kind'] != 'tool' else f'get_weather {s["city"]}'
figs = {}

# 图 1：一个 span
c1 = next(s for s in SP if s['kind'] == 'chat')
x0, w = 40, 400; X = lambda t: x0 + w * t / 1500
b = line(x0, 40, x0 + w, 40) + ''.join(line(X(t), 36, X(t), 44, 'muted') + text(X(t), 28, n0(t) + (' ms' if t == 1500 else ''), 'muted', 14, 'middle') for t in (0, 500, 1000, 1500))
b += rect(X(c1['s']), 56, X(c1['e']) - X(c1['s']), 34, 'accent', 5) + text((X(c1['s']) + X(c1['e'])) / 2, 79, 'chat', 'bg', 17, 'middle', 600)
b += brace(X(c1['s']), X(c1['e']), 104, 'muted') + text((X(c1['s']) + X(c1['e'])) / 2, 124, '耗时 1,200 ms', 'fg', 16, 'middle')
b += text(X(c1['s']) - 2, 124, '开始 10', 'muted', 15) + text(X(c1['e']), 124, '结束 1,210', 'muted', 15, 'middle')
b += box(40, 142, 400, 62, 'accent', 1.6, 8)
b += text(54, 167, '编号 3', 'fg', 15) + text(134, 167, '父 span 2', 'fg', 15) + text(240, 167, '名字 chat', 'fg', 15) + text(350, 167, '状态 正常', 'fg', 15)
b += text(54, 191, f'输入 {c1["inT"]} token', 'fg', 15) + text(240, 191, f'输出 {c1["outT"]} token', 'fg', 15)
figs['fig1'] = fig(212, '一次模型调用记成一个 span：开始、结束、耗时和它带的信息', b, '图 1　一个 span。蓝条是这件事占的时间，下面的方框是跟着它记下来的信息。')

# 图 2：树
b = ''; h = 28; Y = lambda i: 20 + i * h; XX = lambda d: 22 + d * 40
row = {s['id']: i for i, s in enumerate(SP)}
for s in SP:
    if s['parent']:
        p = SP[row[s['parent']]]; xp, yp, yc = XX(p['depth']), Y(row[p['id']]), Y(row[s['id']])
        b += f'<path d="M{xp} {yp+12} V{yc} H{XX(s["depth"])-12}" {S_("line", 1.8)}/>'
for i, s in enumerate(SP):
    x, y = XX(s['depth']), Y(i); cont = s['kind'] in ('agent', 'turn'); cl = col_of(s)
    b += (f'<circle cx="{x}" cy="{y}" r="11.5" {S_("muted", 1.8)}/>' if cont else dot(x, y, cl, 12))
    b += text(x, y + 5, str(s['id']), 'fg' if cont else 'bg', 14, 'middle', 600)
    b += text(x + 20, y + 5.5, name_of(s) + ('（超时）' if s.get('err') else ''), 'fg' if cont else cl if cl != 'muted' else 'fg', 16)
    b += text(470, y + 5, f'parent = {s["parent"]}' if s['parent'] else '没有 parent', 'muted', 14, 'end')
figs['fig2'] = fig(Y(len(SP) - 1) + 18, '一次运行的 11 个 span 按父子关系连成的树', b,
                   '图 2　11 个 span 连成一棵树。空心圆是「容器」（整个任务、每一圈），实心圆是真正在做的事：蓝色调模型，绿色调工具，橙色是出错的那次，灰色是检查。')

# 图 3：甘特图
def gantt(spans, total, x0=170, w=300, top=30, rh=26):
    X = lambda t: x0 + w * t / 6000; b = ''
    for t in range(0, 6001, 1000):
        b += line(X(t), top - 6, X(t), top + rh * len(spans), 'line', 1) + text(X(t), top - 12, f'{t // 1000}' + (' s' if t == 6000 else ''), 'muted', 13, 'middle' if t < 6000 else 'end')
    for i, s in enumerate(spans):
        y = top + i * rh; x = 8 + s['depth'] * 14; cont = s['kind'] in ('agent', 'turn'); cl = col_of(s)
        b += text(x, y + 18, name_of(s), 'fg' if cont or cl == 'muted' else cl, 14)
        a, z = X(s['s']), X(s['e'])
        b += rect(a, y + 5, z - a, 16, 'bg') + box(a, y + 5, z - a, 16, 'muted', 1.5, 3) if cont else rect(a, y + 5, z - a, 16, cl)
        d = n0(s['e'] - s['s'])
        if cont and z - a > 60: b += text((a + z) / 2, y + 17.5, d, 'muted', 12.5, 'middle')
        else: b += halo(text(z + 5, y + 17.5, d, 'fg', 13) if z + 44 < 474 else text(a - 5, y + 17.5, d, 'fg', 13, 'end'))
    return b, top + rh * len(spans) + 6
b, hh = gantt(SP, TOTAL)
figs['fig3'] = fig(hh, '同样 11 个 span 按开始和结束时间摆成的甘特图', b, '图 3　横轴是时间，每根条从开始画到结束，数字是耗时（ms）。空心条是容器，它的长度由里面的条决定。看两个 get_weather：同时开始，一个早早结束，一个拖到了 3&nbsp;s 多。')

# 图 4：每一时刻算谁的
SL = ACT['slices']; x0, w = 8, 464; X = lambda t: x0 + w * t / TOTAL
def strip(sl, y, h=30, X=X, warn=()):
    b = ''
    for s in sl:
        cl = 'warn' if (s['s'], s['e']) in warn else KC[s['k']]
        if s['k'] == 'gap': continue
        b += rect(X(s['s']), y, X(s['e']) - X(s['s']), h, cl, 2)
    return b
b = text(8, 18, '每一时刻谁在干活', 'fg', 15, weight=600) + strip(SL, 28)
for s in SL:
    if s['k'] in ('chat', 'tool'): b += text((X(s['s']) + X(s['e'])) / 2, 48, n0(s['e'] - s['s']), 'bg', 14, 'middle', 600)
b += text(8, 76, '0', 'muted', 13) + text(472, 76, '6,000 ms', 'muted', 13, 'end')
sums = {'chat': ' + '.join(n0(s['e'] - s['s']) for s in SL if s['k'] == 'chat'), 'tool': ' + '.join(n0(s['e'] - s['s']) for s in SL if s['k'] == 'tool'), 'check': '', 'gap': '7 × 10'}
NM = {'chat': '模型', 'tool': '工具', 'check': '检查', 'gap': '空隙'}
for i, k in enumerate(('chat', 'tool', 'check', 'gap')):
    y = 96 + i * 34; wv = 150 * ACC[k] / ACC['chat']
    b += text(8, y + 17, NM[k], KC[k] if k != 'gap' else 'muted', 15, weight=600) + rect(52, y + 2, wv, 20, KC[k])
    b += text(52 + wv + 8, y + 17, f'{sums[k]} = {n0(ACC[k])}' if sums[k] else n0(ACC[k]), 'fg', 15) + text(472, y + 17, pc(ACC[k] / TOTAL), 'muted', 15, 'end')
figs['fig4'] = fig(96 + 4 * 34, '6 秒按模型、工具、检查、空隙分开', b, '图 4　上面一条是把图 3 压成一行：每一时刻只算给一方。上海超时的那 2,000 也是工具在跑，所以算在绿色里。下面把同色的段加起来。')

# 图 5：耗时与费用并排
def usd1k(inT, outT): return (inT * PRICE['in'] + outT * PRICE['out']) / 1000
CH = [s for s in SP if s['kind'] == 'chat']; TO = next(s for s in SP if s.get('err'))
b = text(112, 20, '耗时（ms）', 'muted', 14) + text(300, 20, '1,000 次运行的费用（美元）', 'muted', 14)
rows = [(f'chat 第 {i+1} 圈', s, usd1k(s['inT'], s['outT'])) for i, s in enumerate(CH)] + [('上海超时', TO, 0)]
for i, (nm, s, u) in enumerate(rows):
    y = 34 + i * 40; cl = col_of(s); d = s['e'] - s['s']; wv = 120 * d / 2000
    b += text(8, y + 19, nm, cl, 15) + rect(112, y + 3, wv, 22, cl) + text(112 + wv + 6, y + 19, n0(d), 'fg', 14)
    if u:
        a_ = 110 * s['inT'] * PRICE['in'] / 1000 / 1.416; o_ = 110 * s['outT'] * PRICE['out'] / 1000 / 1.416
        b += rect(300, y + 3, a_, 22, 'accent', 2, .45) + rect(300 + a_ + 1, y + 3, o_, 22, 'accent', 2) + text(300 + a_ + o_ + 8, y + 19, f'{u:.3f}', 'fg', 14)
    else: b += text(300, y + 19, '0', 'fg', 14)
yl = 34 + 4 * 40 + 12
b += rect(300, yl - 11, 13, 13, 'accent', 2, .45) + text(318, yl, '输入', 'muted', 14) + rect(366, yl - 11, 13, 13, 'accent', 2) + text(384, yl, '输出', 'muted', 14)
figs['fig5'] = fig(yl + 10, '四个 span 的耗时和费用并排比较', b, '图 5　左边是耗时，右边是费用。看橙色那一行：最慢的一个 span，一分钱都没花。')

# 图 6：有没有超时
NO = L['none']; X6 = lambda t: 8 + 464 * t / 6000
tos = (TO['s'], TO['e'])
b = text(8, 20, '这次运行：6,000 ms', 'fg', 15, weight=600) + strip(SL, 30, 30, X6, {tos})
def tags(sl, y, X, lab):
    b = ''; k = 0
    for s in sl:
        if s['k'] in ('chat', 'tool'): b += text((X(s['s']) + X(s['e'])) / 2, y, lab[k], 'bg', 14, 'middle', 600); k += 1
    return b
b += tags(SL, 50, X6, ['模型', '上海超时', '模型', '上海', '模型'])
y2 = 112
b += text(8, y2 - 10, '假如没有超时：3,080 ms', 'fg', 15, weight=600) + strip(NO['slices'], y2, 30, X6) + tags(NO['slices'], y2 + 20, X6, ['模型', '工具', '模型'])
b += line(X6(NO['total']), y2 - 6, X6(NO['total']), y2 + 50, 'warn', 1.5, '4 4') + line(X6(6000), 66, X6(6000), y2 + 50, 'warn', 1.5, '4 4')
b += line(X6(NO['total']), y2 + 44, X6(6000), y2 + 44, 'warn', 2) + text((X6(NO['total']) + X6(6000)) / 2, y2 + 66, '多花 2,920 ms', 'warn', 16, 'middle', 600)
figs['fig6'] = fig(y2 + 78, '有超时和没有超时两种情形的时间线', b, '图 6　上面是这次运行，下面是上海第一次就查到的情形。多出来的不只是等超时的时间，还有因此多转的一整圈。')

# 图 7：三层各看哪一段
b = ''; xs = [66 + i * 102 for i in range(4)]; bw = 90
steps = ['查北京', '查上海 超时', '查上海', '回答']
def chain(y, on, note, name):
    s = text(8, y + 22, name, 'fg', 16, weight=600)
    for i, x in enumerate(xs):
        if i: s += line(xs[i-1] + bw + 2, y + 16, x - 2, y + 16, 'line', 1.6)
        s += (rect(x, y, bw, 32, 'accent', 6) + text(x + bw / 2, y + 21.5, steps[i], 'bg', 14, 'middle', 600)) if i in on else (box(x, y, bw, 32, 'line', 1.6) + text(x + bw / 2, y + 21.5, steps[i], 'muted', 14, 'middle'))
    return s + text(66, y + 54, note, 'fg', 15)
b += chain(8, {3}, '气温对吗？结论对吗？超过 60 字吗？', '结果') + chain(88, {0, 1, 2}, '工具用对了吗？多绕了吗？漏查了吗？', '轨迹') + chain(168, {0}, '这一张便条：{"city": "北京"} 写对了吗？', '单步')
figs['fig7'] = fig(230, '结果、轨迹、单步三层判分各看一次运行的哪一部分', b, '图 7　同一次运行，三层各看蓝色的部分。单步一次只看一张便条，三张便条要看三遍。')

# 图 8：10 次运行 × 3 层
G = R['grades']; b = text(8, 20, '运行', 'muted', 14) + ''.join(text(x, 20, t, 'muted', 14, 'middle') for x, t in ((168, '结果'), (216, '轨迹'), (264, '单步'))) + text(296, 20, '哪里没过', 'muted', 14)
for i, g in enumerate(G):
    y = 30 + i * 27
    b += text(8, y + 18, str(i + 1), 'fg', 15) + text(31, y + 18, R["runs"][i]["name"], 'fg', 15)
    for x, k in ((168, 'r'), (216, 't'), (264, 's')):
        ok = g[k]['pass']; b += rect(x - 18, y + 2, 36, 22, 'ok' if ok else 'warn', 4, .28 if ok else None) + text(x, y + 18, '✓' if ok else '✗', 'ok' if ok else 'bg', 15, 'middle', 700)
    why = '；'.join(g['r']['why'] + g['t']['why'] + g['s']['why'])
    G[i]['whytext'] = why
    b += text(296, y + 18, {2: '用了 search_web', 8: '5 圈；用了 search_web', 5: '没查上海，气温是编的', 4: '城市表里没有 Peking', 9: '没有 unit 这个参数'}.get(i + 1, why), 'muted', 14)
figs['fig8'] = fig(30 + 10 * 27 + 6, '同一个问题跑 10 次，三层判分各自的结论', b, '图 8　同一个问题跑 10 次（示例数据）。绿底 ✓ 通过，橙底 ✗ 不通过。从左往右读一行，看哪一层抓到了问题。')
rate = {k: sum(g[k]['pass'] for g in G) for k in 'rts'}
dis = [i + 1 for i, g in enumerate(G) if g['r']['pass'] != (g['t']['pass'] and g['s']['pass'])]
allp = [i + 1 for i, g in enumerate(G) if g['r']['pass'] and g['t']['pass'] and g['s']['pass']]
assert rate == {'r': 6, 't': 6, 's': 8} and allp == [1], (rate, allp)

# 图 9：pass@k 与 pass^k
n_, c_ = 10, 6; cb = math.comb
AT = [1 - cb(n_ - c_, k) / cb(n_, k) for k in range(1, 8)]; HAT = [cb(c_, k) / cb(n_, k) for k in range(1, 8)]
x0, y0, w, h = 56, 18, 400, 180; X = lambda k: x0 + 20 + (w - 40) * (k - 1) / 6; Y = lambda v: y0 + h * (1 - v)
b = ''.join(line(x0, Y(v), x0 + w, Y(v), 'line', 1) + text(x0 - 7, Y(v) + 5, pc(v, 0), 'muted', 13, 'end') for v in (0, .25, .5, .75, 1)) + ''.join(text(X(k), y0 + h + 20, str(k), 'muted', 14, 'middle') for k in range(1, 8))
b += poly([(X(k + 1), Y(v)) for k, v in enumerate(AT)], 'accent') + poly([(X(k + 1), Y(v)) for k, v in enumerate(HAT)], 'warn')
b += ''.join(dot(X(k + 1), Y(v), 'accent') for k, v in enumerate(AT)) + ''.join(dot(X(k + 1), Y(v), 'warn') for k, v in enumerate(HAT))
b += text(X(2) - 8, Y(AT[1]) - 6, pc(AT[1]), 'accent', 14, 'end') + text(X(2) + 9, Y(HAT[1]) - 4, pc(HAT[1]), 'warn', 14) + text(X(3) + 9, Y(HAT[2]) - 4, pc(HAT[2]), 'warn', 14) + text(X(1) + 26, Y(.6) + 5, '60%', 'fg', 14)
b += text(X(5), Y(1) + 24, '至少过一次', 'accent', 15, 'middle') + text(X(5) + 6, Y(.12), '次次都过', 'warn', 15, 'middle') + text(x0 + w, y0 + h + 40, 'k（跑几次）', 'muted', 14, 'end').replace('>k（', '><tspan font-style="italic">k</tspan>（')
figs['fig9'] = fig(y0 + h + 48, 'pass@k 和 pass^k 随 k 的变化', b, '图 9　同一个 Agent，10 次里过 6 次。跑的次数越多，「至少过一次」越容易，「次次都过」越难。')

# 图 10：判一次，两种摆法
PP, GOOD = .3, .85; FR, BK = PP + (1 - PP) * GOOD, (1 - PP) * GOOD
x0, sc = 66, 3.95
def seg(x, y, v, cl, lab, tc='bg', op=None): return rect(x, y, v * sc - 1.5, 32, cl, 3, op) + text(x + v * sc / 2, y + 21, lab, tc, 14, 'middle', 600)
b = text(8, 55, '好的', 'fg', 15) + text(8, 73, '在前', 'fg', 15)
y = 42; b += seg(x0, y, 30, 'warn', '看位置 30') + seg(x0 + 30 * sc, y, 59.5, 'accent', '比质量，比对 59.5') + rect(x0 + 89.5 * sc, y, 10.5 * sc - 1.5, 32, 'line') + text(x0 + 94.75 * sc, y + 21, '10.5', 'fg', 14, 'middle')
b += brace(x0, x0 + 89.5 * sc - 1.5, 32, 'ok', True) + text(x0 + 44.75 * sc, 22, '选中好的：89.5 对', 'ok', 15, 'middle', 600)
b += text(8, 155, '好的', 'fg', 15) + text(8, 173, '在后', 'fg', 15)
y = 142; b += seg(x0, y, 59.5, 'accent', '比质量，比对 59.5') + seg(x0 + 59.5 * sc, y, 30, 'warn', '看位置 30') + rect(x0 + 89.5 * sc, y, 10.5 * sc - 1.5, 32, 'line') + text(x0 + 94.75 * sc, y + 21, '10.5', 'fg', 14, 'middle')
b += brace(x0, x0 + 59.5 * sc - 1.5, 132, 'ok', True) + text(x0 + 29.75 * sc, 122, '选中好的：59.5 对', 'ok', 15, 'middle', 600)
figs['fig10'] = fig(184, '裁判判 100 对回答，好的排前面和排后面时各选中多少', b, '图 10　100 对回答，裁判各判一次。橙色是没比质量、直接选了前面那个的；灰色是认真比了、但看走眼的。好的那个换个位置，橙色那 30 对就从对变成错。')

# 图 11 / 12：交换判两次
J = R['judge']
def outcome(rows):
    b = ''; x0, sc = 8, 4.62; g = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')
    for i, (nm, right, wrong, tail) in enumerate(rows):
        y = 6 + i * 92; right, wrong = round(right, 2), round(wrong, 2); same = right + wrong
        b += text(8, y + 14, nm, 'fg', 15, weight=600) + text(472, y + 14, tail, 'fg', 15, 'end')
        b += rect(x0, y + 24, right * sc - 1.5, 30, 'ok') + text(x0 + right * sc / 2, y + 44, f'对 {g(right)}', 'bg', 15, 'middle', 600)
        b += rect(x0 + right * sc, y + 24, wrong * sc - 1.5, 30, 'warn')
        b += text(x0 + (right + wrong / 2) * sc, y + (44 if wrong > 12 else 72), f'错 {g(wrong)}', 'bg' if wrong > 12 else 'warn', 15, 'middle', 600)
        if same < 99.9: b += rect(x0 + same * sc, y + 24, (100 - same) * sc, 30, 'line') + text(x0 + (same + 100) / 2 * sc, y + 44, f'两次不一样 {g(100-same)}', 'fg', 15, 'middle')
    return b, 6 + len(rows) * 92 - 12
jp, jl, jn = J['pos'], J['len'], J['none']
b, hh = outcome([('只判一次', jp['single'] * 100, 100 - jp['single'] * 100, f'对的占 {pc(jp["single"])}'),
                 ('交换顺序，判两次', jp['sameRight'] * 100, (jp['same'] - jp['sameRight']) * 100, f'一致的里面，对的占 {pc(jp["acc"])}')])
figs['fig11'] = fig(hh, '只判一次和交换顺序判两次，100 对里各有多少对、错、不一致', b, '图 11　还是那 100 对回答。交换之后，两次选的不一样的（灰色）先放一边；剩下的结论里，错的只有一小条。')
b, hh = outcome([('偏心在位置：交换，判两次', jp['sameRight'] * 100, (jp['same'] - jp['sameRight']) * 100, f'一致的里面，对的占 {pc(jp["acc"])}'),
                 ('偏心在长度：交换，判两次', jl['sameRight'] * 100, (jl['same'] - jl['sameRight']) * 100, f'一致的里面，对的占 {pc(jl["acc"])}')])
figs['fig12'] = fig(hh, '位置偏心和长度偏心，交换判两次之后的结果对比', b, '图 12　两种裁判偏心的概率都是 0.3，只判一次的准确率也一样。交换之后，偏爱长回答的裁判留下的错（橙色）是另一个的两倍。')

# 图 13：前 8 题
V1, V2 = R['v1'], R['sc']; QS, CATS = R['qs'], R['cats']
def mark(x, y, ok, w=34, h=22): return rect(x, y, w, h, 'ok' if ok else 'warn', 4, .28 if ok else None) + text(x + w / 2, y + h - 5.5, '✓' if ok else '✗', 'ok' if ok else 'bg', 15, 'middle', 700)
b = text(8, 20, '题目', 'muted', 14) + text(217, 20, '旧版', 'muted', 14, 'middle') + text(287, 20, '新版', 'muted', 14, 'middle') + text(330, 20, '变化', 'muted', 14)
for i in range(8):
    y = 30 + i * 28; a, z = V1[i] == '1', V2['A'][i] == '1'
    b += text(8, y + 17, f'{i+1}　{QS[i]}', 'fg', 15) + mark(200, y, a) + mark(270, y, z)
    b += text(330, y + 17, '' if a == z else '过 → 挂' if a else '挂 → 过', 'warn' if a else 'ok', 15, weight=600)
b += text(8, 30 + 8 * 28 + 17, '合计', 'fg', 15, weight=600) + text(217, 30 + 8 * 28 + 17, '5', 'fg', 16, 'middle', 600) + text(287, 30 + 8 * 28 + 17, '5', 'fg', 16, 'middle', 600)
figs['fig13'] = fig(30 + 8 * 28 + 28, '旧版和新版在前 8 道题上的逐题结果', b, '图 13　天气查询的 8 道题（示例数据）。两版都是 5 分，但第 4 题和第 6 题的结果换了。')

# 图 14：30 题
def grid30(v2, top=8):
    b = ''; x0, cw = 40, 14.6
    b += text(8, top + 17, '旧版', 'muted', 14) + text(8, top + 61, '新版', 'muted', 14)
    for i in range(30):
        x = x0 + i * cw; a, z = V1[i] == '1', v2[i] == '1'; ch = a != z
        for y, v in ((top, a), (top + 44, z)): b += rect(x, y, cw - 2, 24, 'ok' if v else 'warn', 2, None if ch else .35)
        if ch: b += arrow(x + (cw - 2) / 2, top + 26 if not z else top + 42, x + (cw - 2) / 2, top + 42 if not z else top + 26, 'ok' if z else 'warn', 2)
    for nm, a, z in CATS:
        xa, xb = x0 + a * cw, x0 + z * cw - 2; s1, s2 = V1[a:z].count('1'), v2[a:z].count('1')
        b += line(xa, top + 78, xb, top + 78, 'muted', 1.5) + text((xa + xb) / 2, top + 95, nm, 'fg', 13, 'middle') + text((xa + xb) / 2, top + 115, f'{s1} → {s2}', 'warn' if s2 < s1 else 'ok' if s2 > s1 else 'muted', 15, 'middle', 600)
    return b, top + 122
b, hh = grid30(V2['A'])
figs['fig14'] = fig(hh, '改 prompt 前后 30 道题的逐题结果', b, '图 14　改 prompt 前后的 30 道题。绿色通过，橙色没过；颜色最鲜明的是结果变了的题，向下的橙箭头是从过变挂，向上的绿箭头是从挂变过。')
b, hh = grid30(V2['B'])
figs['fig15'] = fig(hh, '换模型前后 30 道题的逐题结果', b, '图 15　换模型前后的 30 道题。向上的绿箭头有 6 个，向下的橙箭头有 2 个，两个都在「拒答与安全」。')
def flips(v2): return sum(a == '1' and z == '0' for a, z in zip(V1, v2)), sum(a == '0' and z == '1' for a, z in zip(V1, v2))
BA, CA = flips(V2['A']); BB, CB = flips(V2['B'])
def pval(b_, c__): n = b_ + c__; return min(1, 2 * sum(cb(n, i) for i in range(min(b_, c__) + 1)) / 2 ** n)
assert (BA, CA, BB, CB) == (5, 5, 2, 6)

# 图 16：8 次抛硬币
b = ''; x0, w, base, hm = 20, 440, 178, 140; bw = w / 9
for k in range(9):
    v = cb(8, k); hh_ = hm * v / 70; ext = k <= 2 or k >= 6; x = x0 + k * bw
    b += rect(x + 5, base - hh_, bw - 10, hh_, 'warn' if ext else 'line') + text(x + bw / 2, base - hh_ - 7, str(v), 'warn' if ext else 'muted', 15, 'middle', 600 if ext else None)
    b += text(x + bw / 2, base + 19, str(k), 'fg', 15, 'middle')
b += line(x0, base, x0 + w, base, 'muted', 1.5) + text(x0 + w / 2, base + 40, '8 道变化的题里，变好的有几道', 'muted', 14, 'middle')
b += text(x0 + 6.5 * bw + 4, 22, '看到的是 6', 'fg', 15, 'middle', 600) + arrow(x0 + 6.5 * bw, 30, x0 + 6.5 * bw, base - hm * 28 / 70 - 26, 'fg', 2)
figs['fig16'] = fig(base + 48, '抛 8 次硬币，正面次数的 256 种结果分布', b, '图 16　抛 8 次硬币一共 256 种结果，柱子上的数字是各有多少种。橙色是和「6 比 2」一样偏或更偏的，左右都算。')

# 图 17：线上循环
b = ''; bw, bh = 132, 50
nodes = [(8, 14, '线上运行', '每次都记 trace', 'fg'), (174, 14, '抽一批', '比如每天 100 条', 'fg'), (340, 14, '三层判分', '规则、裁判、人', 'fg'), (340, 128, '没过的', '读 trace 找原因', 'warn'), (174, 128, '写成新题', '补进题库', 'accent'), (8, 128, '回归', '过了才上线', 'ok')]
for x, y, t1, t2, cl in nodes: b += box(x, y, bw, bh, cl if cl != 'fg' else 'muted', 1.8, 8) + text(x + bw / 2, y + 21, t1, cl, 16, 'middle', 600) + text(x + bw / 2, y + 41, t2, 'muted', 14, 'middle')
b += arrow(142, 39, 172, 39, 'muted') + arrow(308, 39, 338, 39, 'muted') + arrow(406, 66, 406, 126, 'warn') + arrow(338, 153, 308, 153, 'muted') + arrow(172, 153, 142, 153, 'muted') + arrow(74, 126, 74, 66, 'muted')
figs['fig17'] = fig(192, '线上抽样打分、失败变成新题、回归后再上线的循环', b, '图 17　从左上角顺着箭头走一圈。线上抓到的每一次失败，最后都变成题库里的一道题。')

# ———— 文中用到的数字 ————
f3 = lambda v: f'{v:.3f}'
CK = TOY['chats']; U = [usd1k(c['inT'], c['outT']) for c in CK]; UN = usd1k(TOY['noTimeoutIn'], CK[2]['outT'])
code = lambda s: '`' + s.replace('|', '\\|') + '`'
OTEL = {"name": "chat claude-sonnet-5-6", "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7", "parent_span_id": "b9c7c989f97918e1",
        "start_time": "2026-12-28T10:00:00.010Z", "end_time": "2026-12-28T10:00:01.210Z",
        "attributes": {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "anthropic", "gen_ai.request.model": "claude-sonnet-5-6",
                       "gen_ai.usage.input_tokens": CK[0]['inT'], "gen_ai.usage.output_tokens": CK[0]['outT'], "gen_ai.response.finish_reasons": ["tool_use"]}}
GU = R['guard']; HT = L['harness']['total']
N = {'code_span': CODE_SPAN.rstrip(), 'code_loop': CODE_LOOP.rstrip(), 'q': Q, 'final': FINAL, 'otel': json.dumps(OTEL, ensure_ascii=False, indent=2).replace('[\n      "tool_use"\n    ]', '["tool_use"]'),
     'spantable': '\n'.join(f'| {s["id"]} | {name_of(s) + ("，超时" if s.get("err") else "")} | {n0(s["s"])} | {n0(s["e"])} | {n0(s["e"] - s["s"])} |' for s in SP),
     'in1': str(CK[0]['inT']), 'out1': str(CK[0]['outT']), 'out3': str(CK[2]['outT']), 'ui1': f3(CK[0]['inT'] * PRICE['in'] / 1000), 'uo1': f3(CK[0]['outT'] * PRICE['out'] / 1000), **{f'u{i+1}': f3(u) for i, u in enumerate(U)},
     'usum': f3(sum(U)), 'u3pc': pc(U[2] / sum(U), 0), 'un': f3(UN), 'unsum': f3(U[0] + UN), 'udiff': f3(sum(U) - U[0] - UN), 'inn': str(TOY['noTimeoutIn']),
     'one': f'{sum(U) / 10:.2f}', 'pchat': pc(ACC['chat'] / TOTAL), 'ptool': pc(ACC['tool'] / TOTAL), 'nono': n0(NO['total']), 'diff': n0(TOTAL - NO['total']), 'ht': n0(HT), 'hsave': n0(TOTAL - HT),
     'nchars': str(G[0]['r']['n']),
     'at2': f3(AT[1]), 'hat2': f3(HAT[1]), 'hat3': f3(HAT[2]), 'at2pc': pc(AT[1]), 'hat2pc': pc(HAT[1]),
     'fr': f3(FR), 'bk': f3(BK), 'single': f3(jp['single']), 'singlepc': pc(jp['single']), 'pr': f'{FR*BK:.4f}', 'pw': f'{(1-FR)*(1-BK):.4f}', 'psame': f'{jp["same"]:.3f}', 'pacc': f3(jp['acc']), 'paccpc': pc(jp['acc']), 'pdis': f3(1 - jp['same']), 'phalf': f3(jp['half']),
     'ls_r': f'{FR**2:.3f}', 'ls_w': f'{(1-FR)**2:.3f}', 'lb_r': f'{BK**2:.3f}', 'lb_w': f'{(1-BK)**2:.3f}', 'lr': f'{jl["sameRight"]:.4f}', 'lw': f'{jl["same"]-jl["sameRight"]:.4f}', 'lsame': f3(jl['same']), 'lacc': f3(jl['acc']),
     'llong': f'{(FR**2 + (1-BK)**2) / 2:.4f}', 'llongpc': pc((FR**2 + (1 - BK)**2) / 2 / jl['same']), 'llongf': f3((FR**2 + (1 - BK)**2) / 2 / jl['same']),
     'ns': f3(jn['same']), 'nacc': f3(jn['acc']), 'nr': f'{GOOD**2:.4f}', 'nw': f'{(1-GOOD)**2:.4f}', 'ndispc': pc(1 - jn['same']),
     'pB': f3(pval(BB, CB)), 'p60': f3(pval(0, 6)), 'p18': f3(pval(1, 8)), 'p30': f'{pval(0, 3):.2f}', 'half37': f3(37 / 256),
     'cattable': '\n'.join(f'| {nm} | {V1[a:z].count("1")} / {z-a} | {V2["A"][a:z].count("1")} / {z-a} | {V2["B"][a:z].count("1")} / {z-a} |' for nm, a, z in CATS),
     'guardtable': '\n'.join(f'| {nm} | {GU[k]["missAllow"]} | {GU[k]["missAsk"]} | {GU[k]["falseBlock"]} | {GU[k]["askOk"]} |' for k, nm in (('loose', '宽松'), ('balanced', '平衡'), ('strict', '严格'))),
     'gneed': str(GU['balanced']['need']), 'gask': str(GU['balanced']['askOk']), 'gok': str(GU['balanced']['ok']), 'gall': str(GU['balanced']['need'] + GU['balanced']['ok'])}
def power(n, a, b):                                # 两版真实通过率 a、b，考 n 道题，p 值 < 0.05 的机会（精确算）
    dn, up = a * (1 - b), (1 - a) * b; f, u = dn + up, up / (dn + up); lg = math.lgamma; lb = lambda m, k: lg(m + 1) - lg(k + 1) - lg(m - k + 1); P = 0
    for m in range(1, n + 1):
        pm = math.exp(lb(n, m) + m * math.log(f) + (n - m) * math.log(1 - f))
        if pm < 1e-9: continue
        cum, crit = 0.0, -1                        # 变坏或变好的题数 ≤ crit 时，p 值 < 0.05
        for i in range(m // 2 + 1):
            cum += math.exp(lb(m, i) - m * math.log(2))
            if 2 * cum < .05: crit = i
        P += pm * sum(math.exp(lb(m, c) + c * math.log(u) + (m - c) * math.log(1 - u)) for c in range(m + 1) if min(c, m - c) <= crit)
    return P
N['pow30'], N['pow400'] = pc(power(30, .9, .95), 0), pc(power(400, .9, .95), 0)
need = {b_: next(c for c in range(b_, 40) if pval(b_, c) < .05) for b_ in range(4)}
N['needtable'] = '\n'.join(f'| {b_} | {c} | {pval(b_, c):.3f} |' for b_, c in need.items())

# ———— 输出 ————
toy = {**TOY, 'total': TOTAL}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/trace-eval/index.html'; lab = LAB.read_text(encoding='utf-8')
assert '/*TOY*/' in lab and '/*SHARED*/' in lab, '实验页里没有 TOY / SHARED 标记'
lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
lab = re.sub(r'/\*SHARED\*/.*?/\*ENDSHARED\*/', lambda m: '/*SHARED*/\n' + (HERE / 'shared.js').read_text(encoding='utf-8') + '/*ENDSHARED*/', lab, flags=re.S)
LAB.write_text(lab, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
unused = [k for k in figs if '{{' + k + '}}' not in src] + [k for k in N if '{{n:' + k + '}}' not in src]
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
def fix(part):                                     # 公式里的千分位逗号写成 {,}
    comma = lambda m: re.sub(r'(?<=\d),(?=\d{3})', '{,}', m.group(0))
    part = re.sub(r'\$\$[\s\S]*?\$\$', comma, part)
    return re.sub(r'(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$(?!\$)', comma, part)
src = ''.join(x if x.startswith(('```', '<figure')) else fix(x) for x in re.split(r'(```[\s\S]*?```|<figure[\s\S]*?</figure>)', src))
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/trace-eval.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if not k.startswith(('code', 'otel'))}, ensure_ascii=False, indent=0))
print('没用到的占位符：', unused, '| 不一致的运行：', dis, '| 需要的翻转数：', need)
