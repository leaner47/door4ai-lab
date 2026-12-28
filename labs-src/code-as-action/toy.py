"""「让模型写代码来调工具」一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/code-as-action/toy.py
  → 三种做法都真的跑一遍 Agent Loop（模型换成按规则写便条的假客户端，工具与程序真的执行），拿到每一圈的消息
  → 生成 src/content/blog/code-as-action.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 toy.json，并把数据与 minipy.js 填进实验页
token 的数法与工具调用、Agent Loop 两讲相同：对话按 Qwen 的 Hermes 式模板写成一串，特殊 token 各算 1 个，
其余文字用实验页同源的 o200k 分词器数（count_tokens.mjs）。
"""
import ast, asyncio, contextlib, copy, io, json, math, pathlib, re, subprocess, traceback
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
J = lambda o: json.dumps(o, ensure_ascii=False)

# ———— 数据：4 个人，每人 3 笔差旅 ————
TEAM = [{"name": "小林", "level": "普通员工"}, {"name": "小陈", "level": "普通员工"}, {"name": "老周", "level": "主管"}, {"name": "阿敏", "level": "主管"}]
LIMITS = {"普通员工": 5000, "主管": 8000}
_rows = {"小林": [("2026-07-08", "机票", 1800), ("2026-07-10", "酒店", 1500), ("2026-09-16", "高铁", 1200)],
         "小陈": [("2026-07-21", "机票", 2600), ("2026-07-24", "酒店", 1900), ("2026-08-12", "高铁", 1100)],
         "老周": [("2026-08-03", "机票", 3000), ("2026-08-06", "酒店", 2800), ("2026-09-02", "高铁", 1900)],
         "阿敏": [("2026-08-17", "机票", 4200), ("2026-08-20", "酒店", 2500), ("2026-09-23", "高铁", 1800)]}
EXPENSES = {n: [dict(zip(("date", "item", "amount"), r)) for r in rs] for n, rs in _rows.items()}
NAMES = [p["name"] for p in TEAM]
TOTAL = {n: sum(r["amount"] for r in EXPENSES[n]) for n in NAMES}
LIMIT = {p["name"]: LIMITS[p["level"]] for p in TEAM}
OVER = {n: TOTAL[n] - LIMIT[n] for n in NAMES if TOTAL[n] > LIMIT[n]}
assert TOTAL == {"小林": 4500, "小陈": 5600, "老周": 7700, "阿敏": 8500} and OVER == {"小陈": 600, "阿敏": 500}
QUESTION, ANSWER = "第三季度谁的差旅超了预算？", "第三季度有两个人超了预算：小陈超了 600 元，阿敏超了 500 元。"
Q_ONE, A_ONE = "小陈第三季度的差旅一共花了多少？", "小陈第三季度的差旅一共花了 5,600 元。"

# ———— 模型写的程序 ————
PROGRAMS = {
'main': '''team = get_team()
limits = get_limits()
for person in team:
    rows = get_expenses(person["name"])
    total = 0
    for row in rows:
        total = total + row["amount"]
    limit = limits[person["level"]]
    if total > limit:
        print(person["name"], total - limit)
''',
'one': '''total = 0
for row in get_expenses("小陈"):
    total = total + row["amount"]
print(total)
''',
'peek': '''print(get_expenses("小林")[0])
''',
'check': '''team = get_team()
limits = get_limits()
for person in team:
    rows = get_expenses(person["name"])
    total = 0
    for row in rows:
        total = total + row["amount"]
        if row["item"] not in ["机票", "酒店", "高铁"] or row["amount"] > 10000:
            print("请核对", person["name"], row)
    limit = limits[person["level"]]
    if total > limit:
        print(person["name"], total - limit)
''',
}
PROGRAMS['money'] = PROGRAMS['main'].replace('row["amount"]', 'row["money"]')
PROGRAMS['forgot'] = PROGRAMS['main'].replace('row["amount"]', 'row')
PROGRAMS['remind'] = PROGRAMS['main'].replace('print(person["name"], total - limit)', 'send_reminder(person["name"], total - limit)\n        print("已提醒", person["name"])')
PROGRAMS['remind_fix'], PROGRAMS['main_fix'] = (PROGRAMS[k].replace('row["amount"]', 'int(str(row["amount"]).replace(",", ""))') for k in ('remind', 'main'))

# ———— 工具：定义、真的函数 ————
def tool(name, desc, props): return {"name": name, "description": desc, "input_schema": {"type": "object", "properties": props, "required": list(props)}}
TOOLS = [tool("get_team", "列出部门里的所有人。返回一个列表，每人有 name（姓名）和 level（级别）。", {}),
         tool("get_limits", "查每个级别一个季度的差旅上限，单位元。返回一个字典，键是级别，值是上限。", {}),
         tool("get_expenses", "查某个人第三季度的差旅报销明细，单位元。返回一个列表，每笔有 date（日期）、item（项目）、amount（金额）。", {"name": {"type": "string", "description": "姓名，例如 小林"}})]
RUN_CODE = tool("run_code", "运行一段 Python 代码，返回它 print 出来的内容，出错时返回报错。代码里可以像调用普通函数一样调用其他工具，例如 get_expenses(\"小林\")，拿到的就是列表或字典。", {"code": {"type": "string", "description": "要运行的 Python 代码"}})
def get_team(): return copy.deepcopy(TEAM)
def get_limits(): return copy.deepcopy(LIMITS)
def get_expenses(name): return copy.deepcopy(EXPENSES[name])
FUNCS = {"get_team": get_team, "get_limits": get_limits, "get_expenses": get_expenses}

CODE_RUN = '''import contextlib, io, traceback

def run_code(code):
    room = {"get_team": get_team, "get_limits": get_limits,
            "get_expenses": get_expenses}    # ①
    out = io.StringIO()
    with contextlib.redirect_stdout(out):    # ②
        try:
            exec(code, room)    # ③
        except Exception:
            traceback.print_exc(limit=-1, file=out)    # ④
    return out.getvalue()    # ⑤
'''
_ns = dict(FUNCS); exec(CODE_RUN, _ns); run_code = _ns['run_code']            # 文章里那段代码原样执行
CALLS = []                                                                    # 工具被真正执行的顺序
def spy(name):
    f = FUNCS[name]
    def g(*a, **k): CALLS.append((name, *a, *k.values())); return f(*a, **k)
    return g
for _n in FUNCS: _ns[_n] = spy(_n)
def run_tool(name, args):
    if name == "run_code": return run_code(args["code"])
    CALLS.append((name, *args.values())); return J(FUNCS[name](**args))

# ———— token 计数（与 Agent Loop 一讲同一套模板） ————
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
def system(tools):
    defs = '\n'.join(J({"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["input_schema"]}}) for t in tools)
    return ('<|im_start|>system\n你是一个乐于助人的助手。\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n'
            'You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + defs + '\n</tools>\n\n'
            'For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n'
            '{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call><|im_end|>\n')
HDR = '<|im_start|>assistant\n'
def note(name, args): return '<tool_call>\n' + J({"name": name, "arguments": args}) + '\n</tool_call>'
def notes_text(calls): return '\n'.join(note(*c) for c in calls) + '<|im_end|>'
def results_text(rs): return '\n<|im_start|>user\n' + '\n'.join('<tool_response>\n' + r + '\n</tool_response>' for r in rs) + '<|im_end|>\n' + HDR
def first_text(tools, q): return system(tools) + '<|im_start|>user\n' + q + '<|im_end|>\n' + HDR

# ———— Agent Loop：script 是「模型」每一圈写的便条，最后一圈是回答 ————
def loop(script, answer, tools, q):
    """返回 blocks：[(谁, token 数, 说明)]，以及每次模型调用读了多长、写了多长"""
    blocks, reads, writes = [('sys', count(first_text(tools, q)), '工具定义和问题')], [], []
    CALLS.clear()
    for calls in script:
        reads.append(sum(b[1] for b in blocks)); w = count(notes_text(calls)); writes.append(w)
        res = [run_tool(*c) for c in calls]
        blocks += [('note', w, calls), ('res', count(results_text(res)), res)]
    reads.append(sum(b[1] for b in blocks)); writes.append(count(answer + '<|im_end|>'))
    return {'blocks': blocks, 'reads': reads, 'writes': writes, 'calls': list(CALLS), 'n': len(reads), 'read': sum(reads), 'write': sum(writes), 'last': reads[-1]}
E1 = [("get_expenses", {"name": n}) for n in NAMES]
SEQ = loop([[("get_team", {})], [("get_limits", {})]] + [[c] for c in E1], ANSWER, TOOLS, QUESTION)
PAR = loop([[("get_team", {}), ("get_limits", {})], E1], ANSWER, TOOLS, QUESTION)
ALLT = TOOLS + [RUN_CODE]
code = lambda k: [("run_code", {"code": PROGRAMS[k]})]
PRG = loop([code('main')], ANSWER, ALLT, QUESTION)
FIX = loop([code('money'), code('main')], ANSWER, ALLT, QUESTION)
ONE_N = loop([[("get_expenses", {"name": "小陈"})]], A_ONE, TOOLS, Q_ONE)
ONE_P = loop([code('one')], A_ONE, ALLT, Q_ONE)


# ———— 放大以后：每一项的长度都按上面数出来的走 ————
K_ = {'c0': SEQ['reads'][0], 'c0p': PRG['reads'][0], 'n1': SEQ['writes'][0], 'n2': SEQ['writes'][1], 'ne': SEQ['writes'][2], 'npar': PAR['writes'][0], 'wrap': count(results_text([J(LIMITS)])) - count(J(LIMITS)), 'wrapn': 4,
      'team': 14, 'lim': count(J(LIMITS)), 'prog': PRG['writes'][0], 'outline': 5, 'ans': SEQ['writes'][-1], 'one0': ONE_N['reads'][0], 'one0p': ONE_P['reads'][0], 'onen': ONE_N['writes'][0], 'onep': ONE_P['writes'][0], 'oneout': ONE_P['blocks'][-1][1], 'onea': ONE_N['writes'][-1]}
def seq_read(P, R, t):
    s = K_['c0']; tot = s; s += K_['n1'] + K_['wrap'] + K_['team'] * P; tot += s; s += K_['n2'] + K_['wrap'] + K_['lim']; tot += s
    for _ in range(P): s += K_['ne'] + K_['wrap'] + R * t; tot += s
    return tot
def par_read(P, R, t):
    s = K_['c0']; tot = s; s += K_['npar'] + K_['wrap'] + K_['wrapn'] + K_['team'] * P + K_['lim']; tot += s
    return tot + s + K_['ne'] * P + K_['wrap'] + K_['wrapn'] * (P - 1) + P * R * t
def prg_read(P, over=2): return 2 * K_['c0p'] + K_['prog'] + K_['wrap'] + K_['outline'] * min(over, P)
def one_note(R, t): return 2 * K_['one0'] + K_['onen'] + K_['wrap'] + R * t
def one_prog(): return 2 * K_['one0p'] + K_['onep'] + K_['oneout']
assert (seq_read(4, 3, 25), par_read(4, 3, 25), prg_read(4)) == (SEQ['read'], PAR['read'], PRG['read']) and (one_note(3, 25), one_prog()) == (ONE_N['read'], ONE_P['read'])
ROW_T = 25; assert all(count(J(EXPENSES[n])) == 3 * ROW_T for n in NAMES)
stair = lambda P: P * (P + 1) // 2
BP, BR = 20, 100; SHARE = BR * ROW_T
ONE_BE = next(R for R in range(1, 999) if one_note(R, ROW_T) > one_prog())                                  # 只看读
ONE_BE5 = next(R for R in range(1, 999) if one_note(R, ROW_T) + 5 * ONE_N['write'] > one_prog() + 5 * ONE_P['write'])   # 写的按 5 倍算
E_ADD = 0.001

# ———— 数据里混进一笔美元；加上核对两行 ————
USD_ROW = {"date": "2026-09-16", "item": "酒店（美元）", "amount": 1200}
def with_data(fn):
    keep = copy.deepcopy(EXPENSES)
    try: return fn()
    finally: EXPENSES.clear(); EXPENSES.update(keep)
def usd_run():
    EXPENSES["小林"][2] = dict(USD_ROW); a = run_code(PROGRAMS['main']); b = run_code(PROGRAMS['check']); return a, b
OUT = run_code(PROGRAMS['main']); ERR = run_code(PROGRAMS['money'])
USD_MAIN, USD_CHECK = with_data(usd_run)
assert OUT == USD_MAIN == '小陈 600\n阿敏 500\n' and USD_CHECK == '请核对 小林 ' + str(USD_ROW) + '\n' + OUT and run_code(PROGRAMS['check']) == OUT

# ———— 程序里发邮件：老周第三笔写成了文字，半路报错，改好重跑 ————
MAIL = []
def send_reminder(name, amount): MAIL.append((name, amount)); return "已发送"
def remind_run():
    EXPENSES["老周"][2]["amount"] = "1,900"; MAIL.clear(); ns = dict(FUNCS, send_reminder=send_reminder); exec(CODE_RUN.replace('"get_expenses": get_expenses}', '"get_expenses": get_expenses, "send_reminder": send_reminder}'), ns)
    a = ns['run_code'](PROGRAMS['remind']); m1 = list(MAIL); b = ns['run_code'](PROGRAMS['remind_fix']); return a, m1, b, MAIL[len(m1):]
RA, RM1, RB, RM2 = with_data(remind_run)
assert RM1 == [("小陈", 600)] and RM2 == [("小陈", 600), ("阿敏", 500)] and RA.endswith("TypeError: unsupported operand type(s) for +: 'int' and 'str'\n") and 'line 7' in RA

# ———— Claude API 里的正式写法：顶层 await，真的用 asyncio 跑，数暂停几次 ————
REAL = """import asyncio, json

team = json.loads(await get_team({}))
limits = json.loads(await get_limits({}))
bills = await asyncio.gather(*[get_expenses({"name": p["name"]}) for p in team])
for person, bill in zip(team, bills):
    total = sum(row["amount"] for row in json.loads(bill))
    limit = limits[person["level"]]
    if total > limit:
        print(person["name"], total - limit)
"""
async def real_run():
    pending, pauses = [], []
    def mk(name):
        def f(args): fut = asyncio.get_running_loop().create_future(); pending.append((name, args, fut)); return fut
        return f
    ns = {n: mk(n) for n in FUNCS}; out = io.StringIO()
    task = asyncio.ensure_future(eval(compile(REAL, '<string>', 'exec', flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), ns))
    with contextlib.redirect_stdout(out):
        while not task.done():
            for _ in range(5): await asyncio.sleep(0)
            if pending:                                                        # 代码停在这里：把等着的调用一起交出去，再把结果一起送回来
                batch = pending[:]; pending.clear(); pauses.append([b[0] for b in batch])
                for n, a, fut in batch: fut.set_result(J(FUNCS[n](**a)))
    task.result(); return out.getvalue(), pauses
REAL_OUT, PAUSES = asyncio.run(real_run())
assert REAL_OUT == OUT and [len(p) for p in PAUSES] == [1, 1, 4]

# ———— SVG 小工具（与 Agent Loop 一讲同一套）：颜色只用 CSS 变量 ————
# 整讲的颜色：模型写的（便条、程序）accent 蓝；工具查到的 ok 绿；程序打印出来的结论与「超出」warn 橙；工具说明和问题 line / muted 灰
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f""" font-weight="{weight}" """ if weight else ""} {C(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def head(x2, y2, ang, col, L=9):
    a = 0.42; p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def arrow(x1, y1, x2, y2, col='muted', w=2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); return line(x1, y1, x2 - 7*math.cos(ang), y2 - 7*math.sin(ang), col, w, dash) + head(x2, y2, ang, col)
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,.5):.1f}" height="{max(h,.5):.1f}" rx="{rx}" style="fill:var(--{col}){f";fill-opacity:{op}" if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def poly(pts, col, w=2.5, dash=None): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {S_(col, w, dash)}/>'
def dot(x, y, col, r=4.5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def cross(x, y, col='warn', r=7, w=2.6): return line(x-r, y-r, x+r, y+r, col, w) + line(x-r, y+r, x+r, y-r, col, w)
def fig(h, label, body, cap, w=480): return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
n0 = lambda v: f'{v:,.0f}'
figs = {}

# 图 1：四个人各花了多少、上限在哪
b, x0, sc = '', 88, 340 / 9000
for i, p in enumerate(TEAM):
    n = p['name']; y = 26 + i * 74; x = x0; lim = LIMIT[n]
    b += text(8, y + 16, n, 'fg', 16, weight=600) + text(8, y + 35, p['level'], 'muted', 13)
    for r in EXPENSES[n]:
        w = r['amount'] * sc; b += rect(x, y, w - 2, 26, 'ok', 3, .75) + text(x + w / 2 - 1, y + 43, n0(r['amount']), 'muted', 13, 'middle'); x += w
    if TOTAL[n] > lim: b += rect(x0 + lim * sc, y, (TOTAL[n] - lim) * sc - 2, 26, 'warn', 3) + text(x + 5, y + 18, f'超 {TOTAL[n]-lim}', 'warn', 15, weight=600)
    b += line(x0 + lim * sc, y - 7, x0 + lim * sc, y + 31, 'fg', 2.2) + text(x0 + lim * sc, y - 11, f'上限 {n0(lim)}', 'fg', 13, 'middle')
figs['fig1'] = fig(26 + 3 * 74 + 52, '四个人第三季度的三笔差旅和各自的上限', b, '图 1　绿条是三笔差旅，下面是每笔多少元。竖线是这个人的上限，伸到竖线右边的橙色部分就是超出的钱。')

# 图 2、3、5：每次调模型读了多长，同一把尺子
X0, SC = 62, 352 / SEQ['last']
def bars(run, y0=8, step=33, h=24, prog=False):
    b = ''
    for i, r in enumerate(run['reads']):
        y = y0 + i * step; x = X0; b += text(4, y + 17.5, f'第 {i+1} 次', 'fg', 14)
        for k, (kind, n, info) in enumerate(run['blocks'][:1 + 2 * i]):
            big = kind == 'res' and not prog and any('amount' in s for s in info)
            if kind == 'res' and big:
                parts = [n / len(info)] * len(info)
                for q in parts: b += rect(x, y, q * SC - 1.4, h, 'ok', 2); x += q * SC
                continue
            col, op = {'sys': ('line', None), 'note': ('accent', None), 'res': (('warn', None) if prog else ('ok', .4))}[kind]
            b += rect(x, y, n * SC - 1.4, h, col, 2, op); x += n * SC
        b += text(x + 7, y + 17.5, n0(r), 'fg', 15, weight=600)
    return b, y0 + len(run['reads']) * step
def legend(y, items):
    b = ''
    for x, col, op, s in items: b += rect(x, y - 11, 13, 13, col, 2, op) + text(x + 18, y + .5, s, 'muted', 13.5)
    return b
LG = [(4, 'line', None, '工具说明和问题'), (134, 'accent', None, '便条'), (198, 'ok', .4, '名单和上限'), (300, 'ok', None, '明细，一段是一个人')]
b, y = bars(SEQ); b += text(4, y + 16, f'一共读了 {n0(SEQ["read"])} 个 token', 'fg', 15, weight=600) + legend(y + 42, LG)
figs['fig2'] = fig(y + 50, '逐张写便条时，7 次模型调用各读了多少 token', b, '图 2　逐张写便条。每一行是一次模型调用读到的全部内容，右边是 token 数。')
b, y = bars(PAR); b += text(4, y + 16, f'一共读了 {n0(PAR["read"])} 个 token', 'fg', 15, weight=600) + legend(y + 42, LG)
figs['fig3'] = fig(y + 50, '一次写几张便条时，3 次模型调用各读了多少 token', b, '图 3　一次写几张，尺子和图 2 一样长。只剩 3 行，但最后一行还是那么长，四段绿色一段没少。')
b, y = bars(PRG, prog=True); b += text(4, y + 16, f'一共读了 {n0(PRG["read"])} 个 token', 'fg', 15, weight=600) + legend(y + 42, [(4, 'line', None, '工具说明和问题'), (134, 'accent', None, '便条，里面是程序'), (270, 'warn', None, '程序打印的两行')])
figs['fig5'] = fig(y + 50, '写一段程序时，2 次模型调用各读了多少 token', b, '图 5　写一段程序，还是同一把尺子。看第 2 次：蓝色是程序，后面那一小条橙色就是结果的全部。')

# 图 4：程序一路跑、一路停
xm, xp, xt = 62, 236, 420; yy = 92
seqs = [('get_team()', '4 个人'), ('get_limits()', '2 个上限')] + [(f'get_expenses("{n}")', '3 行明细') for n in NAMES]
b = box(xm - 46, 10, 92, 34, 'accent', 2) + text(xm, 32, '模型', 'accent', 15, 'middle', 600) + box(xp - 62, 10, 124, 34, 'accent', 2, 6, '5 4') + text(xp, 32, '正在跑的程序', 'fg', 15, 'middle', 600) + box(xt - 52, 10, 104, 34, 'ok', 2) + text(xt, 32, '真正的工具', 'ok', 15, 'middle', 600)
body = arrow(xm + 4, 72, xp - 5, 72, 'accent') + text((xm + xp) / 2, 65, '便条：10 行程序', 'accent', 14, 'middle')
y = yy + 8; top = 72
for c_, r_ in seqs:
    body += arrow(xp + 5, y, xt - 5, y, 'accent', 1.7) + text((xp + xt) / 2, y - 5, c_, 'accent', 13, 'middle')
    y += 20; body += arrow(xt - 5, y, xp + 5, y, 'ok', 1.7) + text((xp + xt) / 2, y - 5, r_, 'ok', 13, 'middle'); y += 21
yo = y + 6; body += arrow(xp - 5, yo, xm + 4, yo, 'warn') + text((xm + xp) / 2, yo - 7, '小陈 600，阿敏 500', 'warn', 14, 'middle')
b += line(xm, 44, xm, 78, 'accent', 3) + line(xm, 78, xm, yo - 6, 'line', 2, '4 5') + line(xm, yo - 6, xm, yo + 30, 'accent', 3) + line(xp, 44, xp, yo + 6, 'accent', 3) + line(xt, 44, xt, yo + 6, 'line', 2, '4 5') + body
ym = (72 + yo) / 2
for i, s in enumerate(('这一段时间', '模型没有', '被调用')): b += text(xm + 10, ym - 16 + i * 20, s, 'muted', 14)
b += text(xm + 10, yo + 27, '第 2 次调用：写回答', 'accent', 14)
figs['fig4'] = fig(yo + 38, '模型写好程序之后，程序六次停下来等工具，最后把两行结果交回模型', b, '图 4　从上往下是时间。蓝箭头是请求，绿箭头是结果。六份结果都只回到中间那一列，最后只有橙色的两行回到模型。')

# 图 6：明细被读了几份
cw, ch = 40, 30; x0, y0 = 62, 62; b = text(4, 20, '逐张写：10 份', 'fg', 15, weight=600)
for j, n in enumerate(NAMES): b += text(x0 + (j + .5) * cw, y0 - 9, n, 'muted', 13, 'middle')
for i in range(4):
    b += text(4, y0 + i * ch + 20, f'第 {i+4} 次', 'fg', 14)
    for j in range(4): b += rect(x0 + j * cw + 2, y0 + i * ch + 2, cw - 4, ch - 4, 'ok', 3) if j <= i else box(x0 + j * cw + 3, y0 + i * ch + 3, cw - 6, ch - 6, 'line', 1.2, 3)
x1 = 306; b += text(x1 - 58, 20, '一次写几张：4 份', 'fg', 15, weight=600) + text(x1 - 58, y0 + 20, '第 3 次', 'fg', 14)
for j, n in enumerate(NAMES): b += text(x1 + (j + .5) * cw, y0 - 9, n, 'muted', 13, 'middle') + rect(x1 + j * cw + 2, y0 + 2, cw - 4, ch - 4, 'ok', 3)
yb = y0 + 3 * ch; b += text(x1 - 58, yb - 14, '写一段程序：0 份', 'fg', 15, weight=600) + text(x1 - 58, yb + 20, '第 2 次', 'fg', 14)
for j in range(4): b += box(x1 + j * cw + 3, yb + 3, cw - 6, ch - 6, 'line', 1.2, 3)
figs['fig6'] = fig(y0 + 4 * ch + 10, '三种做法里，四个人的明细各被读了几遍', b, '图 6　一个绿格子，是一个人的明细被读了一遍。横着看是一次模型调用里有谁的明细，竖着看是这个人的明细被读了几遍。')

# 图 7：人数放大，三种做法一共读多少（与实验 02 同一画法）
def axes(x0, y0, w, h, xs, ys, X, Y):
    return ''.join(line(x0, Y(v), x0 + w, Y(v), 'line', 1) + text(x0 - 7, Y(v) + 5, s, 'muted', 13, 'end') for v, s in ys) + ''.join(text(X(v), y0 + h + 19, s, 'muted', 13, 'middle') for v, s in xs)
x0, y0, w, h = 58, 24, 354, 212; X = lambda p: x0 + w * p / BP; Y = lambda v: y0 + h * (1 - v / 600000)
b = axes(x0, y0, w, h, [(v, str(v)) for v in (0, 5, 10, 15, 20)], [(v * 100000, f'{v*10} 万' if v else '0') for v in (0, 2, 4, 6)], X, Y)
b += poly([(X(p), Y(seq_read(p, BR, ROW_T))) for p in range(1, BP + 1)], 'ok') + poly([(X(p), Y(par_read(p, BR, ROW_T))) for p in range(1, BP + 1)], 'ok', 2.5, '7 5') + poly([(X(p), Y(prg_read(p))) for p in range(1, BP + 1)], 'accent', 3)
VS, VP, VG = seq_read(BP, BR, ROW_T), par_read(BP, BR, ROW_T), prg_read(BP)
b += dot(X(BP), Y(VS), 'ok') + dot(X(BP), Y(VP), 'ok') + dot(X(BP), Y(VG), 'accent')
b += text(X(BP) - 9, Y(VS) - 4, n0(VS), 'ok', 14, 'end', 600) + text(X(12.4), Y(seq_read(13, BR, ROW_T)) - 8, '逐张写', 'ok', 15, 'end') + text(X(BP), Y(VP) - 10, n0(VP), 'ok', 14, 'end', 600) + text(X(11), Y(par_read(11, BR, ROW_T)) - 9, '一次写几张', 'ok', 15, 'middle') + text(X(BP) + 9, Y(VG) - 3, '写程序', 'accent', 15) + text(X(BP) + 9, Y(VG) + 14, n0(VG), 'accent', 14, 'start', 600)
b += text(x0 + w, y0 + h + 38, '人数，每人 100 行', 'muted', 14, 'end') + text(x0 - 50, 13, '一共读的 token', 'muted', 13)
figs['fig7'] = fig(y0 + h + 46, '人数从 1 到 20，三种做法一共读的 token', b, '图 7　每人 100 行，每行 25 个 token。绿色实线越来越陡，绿色虚线匀速往上，蓝线一直贴着横轴。')

# 图 8：心算 n 次全对的可能（与实验 04 同一画法）
x0, y0, w, h = 52, 22, 392, 190; X = lambda n: x0 + w * n / 2000; Y = lambda v: y0 + h * (1 - v); Q = 1 - E_ADD
b = axes(x0, y0, w, h, [(v, n0(v)) for v in (0, 500, 1000, 1500, 2000)], [(v / 4, f'{v*25}%') for v in range(5)], X, Y)
b += poly([(X(n), Y(Q ** n)) for n in range(0, 2001, 20)], 'fg') + line(x0, Y(1), x0 + w, Y(1), 'accent', 3) + text(X(1100), Y(1) + 19, '程序：CPU 来加', 'accent', 15, 'middle')
for n, dx, dy, anc, s in ((99, 24, 7, 'start', f'99 次，{Q**99:.1%}'), (1980, 0, -36, 'end', f'1,980 次，{Q**1980:.1%}')): b += dot(X(n), Y(Q ** n), 'fg', 5) + text(X(n) + dx, Y(Q ** n) + dy, s, 'fg', 14, anc, 600)
b += text(X(790), Y(.53), '模型心算', 'fg', 15) + text(x0 + w, y0 + h + 38, '一共要加几次', 'muted', 14, 'end')
figs['fig8'] = fig(y0 + h + 46, '每次加法出错的可能是千分之一时，连加 n 次全对的概率', b, '图 8　往下弯的线是模型心算：每加一次有千分之一的可能出错，加得越多，全对的可能越小。顶上的蓝线是程序里的加法，金额是整数时，加多少次都一样。')

# 图 9：报错 → 改一处 → 再跑
def run_box(y, title, dots, end, endcol):
    b = box(138, y, 334, 92, 'accent', 1.6, 8, '5 4') + text(150, y + 23, title, 'accent', 14.5)
    for i, s in enumerate(dots): b += dot(162 + i * 36, y + 47, 'ok', 6) + text(162 + i * 36, y + 72, s, 'ok', 13, 'middle')
    if end: b += cross(162 + len(dots) * 36 + 6, y + 47) + text(162 + len(dots) * 36 + 24, y + 52, end, endcol, 14)
    return b
def mbox(y, s): return box(8, y, 92, 44, 'accent', 2) + text(54, y + 19, s[0], 'accent', 14, 'middle', 600) + text(54, y + 36, s[1], 'fg', 13, 'middle')
b = mbox(10, ('第 1 次', '写程序')) + arrow(102, 32, 136, 32, 'accent') + run_box(10, '第 7 行：total + row["money"]', ['名单', '上限', '小林'], '第 7 行 KeyError', 'warn')
b += line(138, 84, 54, 84, 'warn', 2) + arrow(54, 84, 54, 134, 'warn') + text(62, 116, '3 行报错', 'warn', 14)
b += mbox(136, ('第 2 次', '改第 7 行')) + arrow(102, 158, 136, 158, 'accent') + run_box(136, '第 7 行：total + row["amount"]', ['名单', '上限'] + NAMES, None, None)
b += line(138, 210, 54, 210, 'warn', 2) + arrow(54, 210, 54, 256, 'warn') + text(62, 242, '小陈 600，阿敏 500', 'warn', 14)
b += mbox(258, ('第 3 次', '写回答'))
figs['fig9'] = fig(310, '第一段程序在第 7 行报错，模型改一处再跑，第三次写回答', b, '图 9　虚线框是程序在跑，绿点是它真的调过的工具，橙叉是停下的地方。橙色箭头是交回模型的内容。')

# 图 10：小房间
b = box(10, 34, 250, 172, 'accent', 3.5, 8) + text(20, 25, '小房间', 'accent', 15, weight=600)
for i, s in enumerate(('team = get_team()', 'limits = get_limits()', 'for person in team:', '    rows = get_expenses(…)', '    …')): b += f'<text x="{24 + (len(s) - len(s.lstrip())) * 6}" y="{64 + i*24}" font-size="13.5" font-family="ui-monospace,Menlo,Consolas,monospace" {C("fg")}>{esc(s.lstrip())}</text>'
b += text(24, 192, '变量：team、limits、total …', 'muted', 13.5)
b += box(368, 34, 104, 172, 'muted', 2, 8) + text(420, 64, 'harness', 'fg', 15, 'middle', 600) + text(420, 92, '查权限', 'muted', 14, 'middle') + text(420, 114, '调真正的工具', 'muted', 14, 'middle') + text(420, 136, '把结果送回', 'muted', 14, 'middle')
for i, s in enumerate(('get_team', 'get_limits', 'get_expenses')):
    y = 66 + i * 52; b += f'<rect x="254" y="{y-13}" width="12" height="26" rx="2" style="fill:var(--ok)"/>' + arrow(270, y + 4, 364, y + 4, 'ok', 1.8) + arrow(364, y + 13, 270, y + 13, 'ok', 1.8) + text(317, y - 4, s, 'ok', 13, 'middle')
for i, s in enumerate(('你的文件', '网络', '别的程序')):
    x = 52 + i * 84; b += line(x, 208, x, 246, 'muted', 1.6, '4 4') + cross(x, 227) + box(x - 38, 248, 76, 30, 'line', 1.6) + text(x, 268, s, 'muted', 14, 'middle')
figs['fig10'] = fig(286, '小房间里只有代码和变量，三扇门是三个工具，门外是 harness；文件、网络、别的程序都碰不到', b, '图 10　绿色是墙上的三扇门，每一扇是一个工具，外面由 harness 接着。下面打叉的几样，房间里根本没有路通过去。')

# 图 11：程序看到的和模型看到的
b = text(4, 18, '程序经手的 12 行', 'fg', 15, weight=600)
cells = [82, 82, 150]
for i, n in enumerate(NAMES):
    y = 30 + i * 32; x = 48; b += text(4, y + 18, n, 'fg', 14)
    for j, r in enumerate(EXPENSES[n]):
        odd = n == '小林' and j == 2; r = USD_ROW if odd else r
        b += (rect(x, y, cells[j], 26, 'warn', 4, .22) + box(x, y, cells[j], 26, 'warn', 1.8, 4) if odd else box(x, y, cells[j], 26, 'ok', 1.3, 4)) + text(x + cells[j] / 2, y + 18, f'{r["item"]} {n0(r["amount"])}', 'warn' if odd else 'fg', 13.5, 'middle', 600 if odd else None); x += cells[j] + 6
    b += text(x + 4, y + 18, f'合计 {n0(TOTAL[n])}', 'muted', 13.5)
b += arrow(205, 164, 205, 194, 'warn') + text(216, 184, 'print', 'warn', 14)
b += text(4, 216, '模型看到的 2 行', 'fg', 15, weight=600) + box(48, 226, 320, 34, 'warn', 2) + text(208, 248, '小陈 600　　阿敏 500', 'fg', 15, 'middle')
figs['fig11'] = fig(268, '小林第三笔是美元，程序照样当成 1,200 元相加，模型看不到这一行', b, '图 11　橙色那一格写着「美元」。程序只取了后面的 1,200，加完就过去了；模型那边连这一格存在过都不知道。')

# 图 12：检查放在便条那里，还是放在门口
def lock(x, y, s, col='fg'): return f'<path d="M{x-6} {y-4} v-5 a6 6 0 0 1 12 0 v5" {S_(col, 2)}/>' + rect(x - 9, y - 4, 18, 14, col, 3) + text(x, y + 28, s, col, 13.5, 'middle', 600)
def calls_(x, y, asked):
    b = ''
    for i in range(8): mail = i >= 6; b += rect(x + (i % 4) * 27, y + (i // 4) * 27, 22, 22, 'warn' if mail else 'ok', 4) + (text(x + (i % 4) * 27 + 11, y + (i // 4) * 27 + 16.5, '信' if mail else '查', 'bg', 13.5, 'middle', 600))
    return b
b = ''
for k, (y, ttl) in enumerate(((0, '只在便条那里检查'), (150, '在门口逐次检查'))):
    b += text(4, y + 20, ttl, 'fg', 15, weight=600) + box(4, y + 50, 70, 44, 'accent', 2) + text(39, y + 77, '一张便条', 'accent', 14, 'middle')
    b += box(168, y + 38, 126, 70, 'accent', 1.8, 8, '5 4') + calls_(178, y + 46, k)
    b += arrow(76, y + 72, 166, y + 72, 'accent')
    if k == 0: b += rect(108, y + 52, 26, 36, 'bg', 0) + lock(121, y + 70, '问 1 次') + arrow(296, y + 72, 366, y + 72, 'muted') + text(372, y + 66, '6 次查询', 'ok', 14) + text(372, y + 86, '2 封邮件', 'warn', 14) + text(372, y + 106, '全都执行了', 'muted', 14)
    else: b += arrow(296, y + 56, 366, y + 56, 'ok') + text(372, y + 61, '自动放行', 'ok', 14) + arrow(296, y + 92, 366, y + 92, 'warn') + rect(318, y + 74, 26, 36, 'bg', 0) + lock(331, y + 92, '问 2 次', 'warn') + text(372, y + 97, '逐封点头', 'warn', 14)
figs['fig12'] = fig(284, '权限检查放在便条那里只问一次，八次调用全部放行；放在门口则六次查询自动放行，两封邮件逐封询问', b, '图 12　绿块是查询，橙块是发邮件，锁是停下来问你的地方。上面只在进房间之前问了一次，下面在每次出门时都看一眼。')

# ———— 文中用到的数字 ————
tw = '\n'.join(f'| {p["name"]} | {p["level"]} | {" + ".join(n0(r["amount"]) for r in EXPENSES[p["name"]])} | {n0(TOTAL[p["name"]])} | {n0(LIMIT[p["name"]])} |' for p in TEAM)
sig = lambda t: f'`{t["name"]}({", ".join(t["input_schema"]["properties"])})`'
def pj(o, w=76):
    """报文排版：放得下就写一行，放不下就换行缩进"""
    def f(o, ind):
        one = J(o)
        if len(one) + ind <= w or not isinstance(o, (dict, list)) or not o: return one
        pad = ' ' * (ind + 2)
        if isinstance(o, dict): return '{\n' + ',\n'.join(pad + J(k) + ': ' + f(v, ind + 2) for k, v in o.items()) + '\n' + ' ' * ind + '}'
        return '[\n' + ',\n'.join(pad + f(v, ind + 2) for v in o) + '\n' + ' ' * ind + ']'
    return f(o, 0)
P_LINES = PROGRAMS['main'].rstrip('\n').split('\n')
prog_note = '{"name": "run_code", "arguments": {"code":\n  "' + '\\n\n   '.join(J(l)[1:-1] for l in P_LINES) + '\\n"}}'
assert json.loads(re.sub(r'\\n\n   ', r'\\n', prog_note)) == {"name": "run_code", "arguments": {"code": PROGRAMS['main']}}
api_tool = lambda t, extra=None: {"name": t["name"], "description": "…", "input_schema": {"…": "…"}, "allowed_callers": ["code_execution_20260120"]}
api_tools = '{\n  "tools": [\n    {"type": "code_execution_20260120", "name": "code_execution"},\n' + ',\n'.join(f'    {{"name": "{t["name"]}", "description": "…", "input_schema": {{ … }},\n     "allowed_callers": ["code_execution_20260120"]}}' for t in TOOLS) + '\n  ]\n}'
api_out = '''{
  "content": [
    {"type": "server_tool_use", "id": "srvtoolu_01", "name": "code_execution",
     "input": {"code": "import asyncio, json\\\\n\\\\nteam = json.loads(await get_team({}))\\\\n…"}},
    {"type": "tool_use", "id": "toolu_01", "name": "get_team", "input": {},
     "caller": {"type": "code_execution_20260120", "tool_id": "srvtoolu_01"}}
  ],
  "container": {"id": "container_01", … },
  "stop_reason": "tool_use"
}'''.replace('\\\\n', '\\n')
api_end = '{\n  "content": [\n    {"type": "code_execution_tool_result", "tool_use_id": "srvtoolu_01",\n     "content": {"type": "code_execution_result",\n                 "stdout": ' + J(OUT) + ', "stderr": "", "return_code": 0, … }},\n    {"type": "text", "text": ' + J(ANSWER) + '}\n  ],\n  "stop_reason": "end_turn"\n}'
remind_log = '```\n' + '第 1 段程序  小陈 5,600 > 5,000   发邮件：小陈 600\n             老周 第 3 笔          ' + RA.strip().split('\n')[-1] + '\n第 2 段程序  小陈 5,600 > 5,000   发邮件：小陈 600    （又一封）\n             阿敏 8,500 > 8,000   发邮件：阿敏 500\n```'
usd_total = 1800 + 1500 + 1200 * 7
f3 = lambda v: f'{v:.3f}'
N = {'question': QUESTION, 'answer': ANSWER, 'q_one': Q_ONE, 'table': tw, 'tooltable': '\n'.join(f'| {sig(t)} | {t["description"]} |' for t in TOOLS), 'runtable': f'| {sig(RUN_CODE)} | {RUN_CODE["description"]} |'.replace('get_expenses("小林")', '`get_expenses("小林")`'),
     'rows': '[' + ',\n '.join(J(r) for r in EXPENSES['小林']) + ']', 'row3': str(3 * ROW_T), 'prog': PROGRAMS['main'].rstrip(), 'prog_note': prog_note, 'prog_lines': str(len(P_LINES)), 'prog_note_t': str(PRG['writes'][0]),
     'out': OUT.rstrip(), 'out_t': str(PRG['blocks'][-1][1]), 'err': ERR.rstrip(), 'peek': PROGRAMS['peek'].rstrip(), 'peek_out': run_code(PROGRAMS['peek']).rstrip(), 'peek_t': str(count(run_code(PROGRAMS['peek']).rstrip())),
     **{f'{k}_{f}': n0(r[f]) for k, r in dict(seq=SEQ, par=PAR, prg=PRG, fix=FIX, one_n=ONE_N, one_p=ONE_P).items() for f in ('read', 'write', 'last')}, 'seq0': str(SEQ['reads'][0]), 'prg0': str(PRG['reads'][0]), 'def_t': str(PRG['reads'][0] - SEQ['reads'][0]), 'fix_more': n0(FIX['read'] - PRG['read']),
     'big_seq': n0(stair(BP) * SHARE), 'big_par': n0(BP * SHARE), 'big_seq_p2': n0(stair(2 * BP) * SHARE), 'big_par_p2': n0(2 * BP * SHARE), 'big_seq_r2': n0(stair(BP) * SHARE * 2), 'big_par_r2': n0(BP * SHARE * 2), 'p2x': f'{stair(2*BP)/stair(BP):.1f}',
     'k_seq': n0(VS), 'k_par': n0(VP), 'k_prg': n0(VG), 'cache_w': n0(BP * SHARE * 1.25), 'cache_r': n0((stair(BP) - BP) * SHARE * .05), 'cache_all': n0(BP * SHARE * 1.25 + (stair(BP) - BP) * SHARE * .05),
     'p8': f3(Q ** 8), 'p99': f3(Q ** 99), 'p1980': f3(Q ** 1980), 'p1980pc': f'{Q**1980:.1%}', 'code_run': CODE_RUN.rstrip(),
     'usd_row': J(USD_ROW), 'usd_total': n0(usd_total), 'usd_over': n0(usd_total - 5000), 'check_lines': '\n'.join(PROGRAMS['check'].split('\n')[7:9]), 'check_out': USD_CHECK.rstrip(),
     'remind_lines': '\n'.join(PROGRAMS['remind'].rstrip().split('\n')[8:]), 'remind_log': remind_log, 'one_gap': str(ONE_P['read'] - ONE_N['read']), 'one_gapq': f'{(ONE_P["read"]-ONE_N["read"])/ROW_T:.2f}', 'one_be': str(ONE_BE), 'one_be5': str(ONE_BE5),
     'api_tools': api_tools, 'api_out': api_out, 'api_end': api_end, 'real': REAL.rstrip(), 'ant_pc': f'{1-27297/43588:.0%}',
     'notes_w': str(SEQ['write'] - SEQ['writes'][-1]), 'ans_w': str(SEQ['writes'][-1]), 'stair40': str(stair(2 * BP)), 'check_more': str(count(notes_text(code('check'))) - PRG['writes'][0]),
     'def2': str(2 * (PRG['reads'][0] - SEQ['reads'][0])), 'one_note_d': str(ONE_P['writes'][0] - ONE_N['writes'][0]), 'one_res_d': str(ONE_N['blocks'][-1][1] - ONE_P['blocks'][-1][1]), 'one_w5': str(5 * (ONE_P['write'] - ONE_N['write'])),
     'one_gapq5': f'{(ONE_P["read"] - ONE_N["read"] + 5 * (ONE_P["write"] - ONE_N["write"])) / ROW_T:.2f}'}

# ———— 实验页用的数 ————
slim = lambda r: {'blocks': [[k, n, (i if isinstance(i, str) else [list(c) if isinstance(c, tuple) else c for c in i])] for k, n, i in r['blocks']], 'reads': r['reads'], 'writes': r['writes']}
toy = {'team': TEAM, 'limits': LIMITS, 'exp': EXPENSES, 'usd': USD_ROW, 'q': QUESTION, 'a': ANSWER, 'seq': slim(SEQ), 'par': slim(PAR), 'prg': slim(PRG), 'k': K_, 'rowT': ROW_T, 'e': E_ADD, 'prog': PROGRAMS}
(HERE / 'toy.json').write_text(J(toy), encoding='utf-8')
LAB = ROOT / 'public/labs/code-as-action/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); mini = (HERE / 'minipy.js').read_text(encoding='utf-8').strip()
    for a, z, body in (('/*TOY*/', '/*END*/', J(toy)), ('/*MINIPY*/', '/*ENDPY*/', '\n' + mini + '\n')):
        assert lab.count(a) == 1 and lab.count(z) == 1, (a, z); i, j_ = lab.index(a) + len(a), lab.index(z); lab = lab[:i] + body + lab[j_:]
    LAB.write_text(lab, encoding='utf-8')

# ———— 填稿 ————
def build():
    src = (HERE / 'article.src.md').read_text(encoding='utf-8')
    unused = [k for k in figs if '{{' + k + '}}' not in src]; un = [k for k in N if '{{n:' + k + '}}' not in src]
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
    def fix(part):                                                             # 公式里的千分位逗号写成 {,}，否则 KaTeX 会在逗号后多空一格；代码块和图不动
        comma = lambda m: re.sub(r'(?<=\d),(?=\d{3})', '{,}', m.group(0))
        part = re.sub(r'\$\$[\s\S]*?\$\$', comma, part); return re.sub(r'(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$(?!\$)', comma, part)
    src = ''.join(x if x.startswith(('```', '<figure')) else fix(x) for x in re.split(r'(```[\s\S]*?```|<figure[\s\S]*?</figure>)', src))
    left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src); assert not left and not unused, (left, unused)
    (ROOT / 'src/content/blog/code-as-action.md').write_text(src, encoding='utf-8')
    print('没用到的数字：', un)
    print({k: v for k, v in N.items() if len(v) < 40})
if __name__ == '__main__': build()
