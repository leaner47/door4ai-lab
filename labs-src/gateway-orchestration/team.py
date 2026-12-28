"""「比较北京、上海、合肥这个周末的天气，写一份报告」：真的把消息一条条拼出来，数每次调用读多少、写多少 token。
三种做法：① 单 Agent 一个城市一个城市查；② 主 Agent 派三个子 Agent；③ 单 Agent 一圈里三个城市一起查。
「模型」是按规则写便条的脚本（站号、预报都是示例数据）；token 的数法和工具调用那一讲一样：
对话按 Qwen 的 Hermes 式模板写成一串，特殊 token 各算 1 个，其余用 o200k 分词器数（count_tokens.mjs）。
"""
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
_cache = {}; DRY = [False]; WANT = set()
def count_many(xs):
    if DRY[0]: WANT.update(xs); return [0 for _ in xs]          # 空跑：只收集要数的字符串，最后一次交给 node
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

ALL = ['北京', '上海', '合肥', '广州', '成都', '武汉', '西安', '深圳']       # 正文只用前三个，后五个给实验 03 加城市用
CITIES = ALL[:3]
STATION = {'北京': '54511', '上海': '58362', '合肥': '58321', '广州': '59287', '成都': '56294', '武汉': '57494', '西安': '57036', '深圳': '59493'}
def question(cs): return f'比较{"、".join(cs)}这个周末的天气，写一份报告，推荐去哪个城市。'
QUESTION = question(CITIES)
# 每天 (最低, 最高, 下雨的钟点)，示例数据
DAYS = {'北京': [(11, 19, range(8, 21)), (9, 16, ())],
        '上海': [(18, 25, ()), (17, 22, range(14, 18))],
        '合肥': [(15, 24, ()), (16, 25, ())],
        '广州': [(22, 30, range(15, 19)), (22, 29, ())], '成都': [(15, 21, ()), (14, 20, range(0, 7))],
        '武汉': [(14, 23, ()), (15, 21, range(9, 20))], '西安': [(9, 20, ()), (10, 21, ())], '深圳': [(23, 29, range(13, 17)), (23, 30, ())]}
def hourly(city):
    rows = []
    for (lo, hi, rain), day in zip(DAYS[city], ('周六', '周日')):
        for h in range(24):
            t = lo + (hi - lo) * (0.5 - 0.5 * math.cos((h - 5) / 9.5 * math.pi)) if 5 <= h <= 14 else \
                lo + (hi - lo) * (0.5 + 0.5 * math.cos((((h - 14.5) % 24) / 14.5) * math.pi))
            rows.append({'time': f'{day} {h:02d}:00', 'temp': round(t), 'rain_mm': round(0.4 + 0.3 * ((h * 7) % 5), 1) if h in rain else 0, 'wind': 2 + (h * 5) % 3})
    return rows
def hourly_json(city): return json.dumps({'station': STATION[city], 'unit': 'C', 'hours': hourly(city)}, ensure_ascii=False)
def station_json(city): return json.dumps({'city': city, 'station': STATION[city]}, ensure_ascii=False)
def stat(city):
    out = []
    for d in ('周六', '周日'):
        r = [x for x in hourly(city) if x['time'].startswith(d)]
        wet = [int(x['time'][3:5]) for x in r if x['rain_mm'] > 0]
        out.append((min(x['temp'] for x in r), max(x['temp'] for x in r), (wet[0], wet[-1] + 1) if wet else None))
    return out
for c in ALL:
    for (lo, hi, _), (a, b, _r) in zip(DAYS[c], stat(c)): assert (lo, hi) == (a, b), (c, lo, hi, a, b)

CONCL = {'北京': '北京：周六 11–19 ℃，白天有雨；周日 9–16 ℃，无雨。',
         '上海': '上海：周六 18–25 ℃，无雨；周日 17–22 ℃，下午有雨。',
         '合肥': '合肥：周六 15–24 ℃，周日 16–25 ℃，两天都无雨。'}
for c in ALL[3:]:
    CONCL[c] = f'{c}：' + '；'.join(f'{d} {lo}–{hi} ℃，{"有雨" if w else "无雨"}' for d, (lo, hi, w) in zip(('周六', '周日'), stat(c))) + '。'
REPORT = '''周末天气比较

- 北京：周六 11–19 ℃，白天有雨；周日 9–16 ℃，无雨。三地里最冷。
- 上海：周六 18–25 ℃，无雨；周日 17–22 ℃，下午有雨。
- 合肥：周六 15–24 ℃，周日 16–25 ℃，两天都无雨。

推荐合肥：只有它两天都不下雨，白天 24 ℃ 上下，适合在外面走。'''

def tool(name, desc, arg, argdesc):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": {arg: {"type": "string", "description": argdesc}}, "required": [arg]}}}
T_STATION = tool('find_station', '查某个城市的气象站编号。', 'city', '城市名，例如 北京')
T_HOURLY = tool('get_hourly', '按气象站编号查这个周末逐小时的预报，返回 48 行：时间、气温、降水、风力。', 'station', '气象站编号，例如 54511')
T_DELEGATE = tool('delegate', '把一件独立的小任务交给一个子 Agent。它看不到这里的对话，需要知道的都要写进 task。它做完会交回一段结论。', 'task', '任务说明：要查什么、交回什么、多长')
def system(tools):
    return ('<|im_start|>system\n你是一个乐于助人的助手。\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n'
            'You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + '\n'.join(json.dumps(t, ensure_ascii=False) for t in tools) + '\n</tools>\n\n'
            'For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n'
            '{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call><|im_end|>\n')
HDR = '<|im_start|>assistant\n'
def note(name, **args): return '<tool_call>\n' + json.dumps({'name': name, 'arguments': args}, ensure_ascii=False) + '\n</tool_call>'
def task_text(c): return f'查{c}这个周末的天气。交回两天各自的最低和最高气温、有没有雨，不超过 50 字，不要贴原始数据。'

def run(tools, user, laps):
    """laps: [(模型写的, [工具结果…] 或 None)]。返回每次调用的 (读, 写)。"""
    s = system(tools) + '<|im_start|>user\n' + user + '<|im_end|>\n' + HDR
    n = count(s); calls = []
    for out, results in laps:
        o = count(out + '<|im_end|>'); calls.append((n, o))
        if results is None: break
        n += o + count('\n<|im_start|>user\n' + '\n'.join('<tool_response>\n' + r + '\n</tool_response>' for r in results) + '<|im_end|>\n' + HDR)
    return calls

T_AG = [T_STATION, T_HOURLY]
city_laps = lambda c: [(note('find_station', city=c), [station_json(c)]), (note('get_hourly', station=STATION[c]), [hourly_json(c)])]
def report(cs): return REPORT if cs == CITIES else REPORT + '\n' + '\n'.join('- ' + CONCL[c] for c in cs[3:]) if len(cs) > 3 else '周末天气比较\n\n' + '\n'.join('- ' + CONCL[c] for c in cs)
def team(cs):
    q = question(cs) if len(cs) > 1 else f'查{cs[0]}这个周末的天气，写一份报告。'
    serial = run(T_AG, q, [l for c in cs for l in city_laps(c)] + [(report(cs), None)])
    subs = [run(T_AG, task_text(c), city_laps(c) + [(CONCL[c], None)]) for c in cs]
    lead = run([T_DELEGATE], q, [('\n'.join(note('delegate', task=task_text(c)) for c in cs), [CONCL[c] for c in cs]), (report(cs), None)])
    par = run(T_AG, q, [('\n'.join(note('find_station', city=c) for c in cs), [station_json(c) for c in cs]),
                        ('\n'.join(note('get_hourly', station=STATION[c]) for c in cs), [hourly_json(c) for c in cs]), (report(cs), None)])
    return dict(serial=serial, subs=subs, lead=lead, par=par)
tot = lambda calls: (sum(a for a, _ in calls), sum(b for _, b in calls))
def totals(t):
    m = [tot(t['lead'])] + [tot(v) for v in t['subs']]
    return dict(serial=tot(t['serial']), multi=(sum(a for a, _ in m), sum(b for _, b in m)), par=tot(t['par']))
DRY[0] = True
for _n in range(1, 9): team(ALL[:_n])
for _c in CITIES: count(hourly_json(_c)); count(CONCL[_c]); count(task_text(_c))
count(REPORT); DRY[0] = False; count_many(sorted(WANT))
TEAM = team(CITIES); TOT = totals(TEAM); TOT_N = [totals(team(ALL[:_n])) for _n in range(1, 9)]
if __name__ == '__main__':
    print(TEAM); print(TOT)
    for n in range(1, 9): print(n, TOT_N[n - 1])
    print({c: (count(hourly_json(c)), count(CONCL[c]), len(hourly_json(c))) for c in CITIES}); print(count(REPORT), [count(task_text(c)) for c in CITIES])
