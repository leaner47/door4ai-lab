"""会断电的 Agent。toy.py 把它当成单独的进程一次次启动，走到指定的断点就用 SIGKILL 杀掉（等于断电），再重新启动。
用法：python3 engine.py '<JSON 配置>'，配置见 toy.py 的 start()。
「# >>> 名字」到「# <<<」之间是文章里贴出来的代码；行尾带「# 模拟」的行只为制造断电和对照，贴的时候去掉。
"""
import hashlib, http.client, json, os, signal, sys, urllib.error, urllib.request, uuid

CFG = json.loads(sys.argv[1])
TASK, LOG = CFG["task"], CFG["log"]
KEEP = CFG.get("keep", True)                    # False：不写日志，只在内存里
LOG_NOTES = CFG.get("log_notes", True)          # False：只记工具的结果，不记模型的回复
MARK_FIRST = CFG.get("mark_first", [])          # 这些工具先记「已动手」再做（宁可漏，不可重）
CHECK_FIRST = CFG.get("check_first", [])        # 这些工具在「不知道成没成」时先去查
NEED_OK = CFG.get("need_ok", [])                # 这些工具要等人批准

def die(): os.kill(os.getpid(), signal.SIGKILL)
def cut(where):
    if CFG.get("cut") == where: die()

def show(how, name, v):
    if "text" in v: s = v["text"]
    elif v.get("call") == "search_hotels": s = "便条：查酒店"
    elif v.get("call") == "pay_deposit": s = f"便条：付定金，{v['args']['hotel']}，{v['args']['amount']} 元"
    elif v.get("call") == "send_email": s = f"便条：发邮件，「{v['args']['text']}」"
    elif "hotels" in v: s = f"{len(v['hotels'])} 家酒店"
    elif "receipt" in v: s = f"回执 {v['receipt']}，{v['amount']} 元"
    elif "sent" in v: s = "已发出"
    else: s = v["error"]
    print(f"{how}  {name}  {s}", flush=True)

# 假模型：按规则写便条。pick 是它这一次挑第几家酒店（真模型写字带随机，这里由 toy.py 指定）
def ask_model(messages):
    step = sum("call" in m for m in messages) + 1
    cut(f"{step} 想")
    last = messages[-1]
    if step == 1: return {"call": "search_hotels", "args": {"near": "静安寺"}}
    if "hotels" in last:
        h = last["hotels"][CFG.get("pick", 0)]
        return {"call": "pay_deposit", "args": {"hotel": h["name"], "amount": h["deposit"]}}
    if "error" in last and last["error"].startswith("超时"): return dict(messages[-2])   # 再写一张一样的便条
    if "error" in last and last["error"].startswith("不知道"): return {"text": "酒店订好了。邮件不知道发没发出去，请你看一眼。"}
    if "error" in last: return {"text": f"定金没付成：{last['error']}。"}
    if "receipt" in last:
        said = next(m for m in reversed(messages) if m.get("call") == "pay_deposit")
        return {"call": "send_email", "args": {"to": "客户", "text": f"我住{said['args']['hotel']}"}}
    return {"text": "酒店订好了，邮件也发了。"}

def post(path, body, key):
    req = urllib.request.Request(CFG["url"] + path, json.dumps(body).encode(), {"Idempotency-Key": key})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

def send(note, key):
    name, step = note["call"], NOW["step"]
    if CFG.get("cut") == f"{step} 途中":                      # 请求刚送出去就断电，不等回信
        c = http.client.HTTPConnection(CFG["url"].split("/")[2])
        c.request("POST", "/" + name, json.dumps(note["args"]).encode(), {"Idempotency-Key": key}); die()
    tries = CFG.get("tries", 1)
    for i in range(tries):
        try: return post(name, note["args"], key)
        except urllib.error.HTTPError as e:
            if e.code != 504 or i == tries - 1: return {"error": json.loads(e.read())["error"]}

# 平时就是 send；另外两种做法给第三类工具用
NOW = {}
def run_tool(note, key):
    name, step, log = note["call"], NOW["step"], NOW["log"]
    if log.get(f"{step} 批准") == "不同意": return {"error": "用户不同意"}
    if name in MARK_FIRST:                                   # 先记后做：记过「动手」就不再做
        if f"{step} 动手" in log: return {"error": "不知道成没成，没有重做"}
        append(f"{step} 动手", {}); cut(f"{step} 缝")
    if name in CHECK_FIRST and f"{step} 模型" in NOW["old"]:   # 重启后有便条、没结果：不知道成没成，先查
        paid = post("find_payment", note["args"], key)["paid"]
        print(f"查询  {step} 工具  {'付过了' if paid else '没有这笔'}", flush=True)
        if paid: return {"receipt": "（查到的）", "amount": note["args"]["amount"]}
    return send(note, key)

def load(path):
    log = {}
    if not os.path.exists(path): return log
    raw = open(path, "rb").read()
    whole = raw[:raw.rfind(b"\n") + 1]                      # 断电时只写了半截的最后一行：截掉
    if whole != raw: open(path, "wb").write(whole)
    for line in whole.decode().splitlines():
        row = json.loads(line); log[row["name"]] = row["value"]
    return log

def append(name, value):
    with open(LOG, "a") as f:
        f.write(json.dumps({"name": name, "value": value}, ensure_ascii=False) + "\n")
        f.flush(); os.fsync(f.fileno())

# >>> once
def once(log, name, do):
    if name in log:                       # 日志里有：直接用，不再做
        show("日志", name, log[name])  # 模拟
        return log[name]
    value = do()                          # 日志里没有：真的去做
    show("真做", name, value)  # 模拟
    if name.endswith("工具"): cut(name[0] + " 后")  # 模拟
    if not KEEP or (name.endswith("模型") and not LOG_NOTES): return value  # 模拟
    with open(LOG, "a") as f:             # 做完，往日志末尾加一行
        f.write(json.dumps({"name": name, "value": value}, ensure_ascii=False) + "\n")
        f.flush(); os.fsync(f.fileno())   # 让系统把它交给硬盘，再往下走
    log[name] = value
    return value
# <<<

def pick_key(step, note):
    mode = CFG.get("key", "step")
    if mode == "random": return uuid.uuid4().hex
    if mode == "hash": return hashlib.sha256(json.dumps(note["args"], sort_keys=True).encode()).hexdigest()[:12]
    return f"{TASK}:{step}"

# >>> loop
def agent(goal):
    log = load(LOG)                       # 重启以后，先把日志读回来
    NOW["old"] = dict(log)  # 模拟
    messages, step = [goal], 1
    while True:
        note = once(log, f"{step} 模型", lambda: ask_model(messages))
        messages.append(note)
        if "call" not in note:            # 没有便条，就是回答了
            return note["text"]
        # >>> gate
        if note["call"] in NEED_OK and f"{step} 批准" not in log:
            raise SystemExit("停下，等人批准")
        # <<<
        cut(f"{step} 前")  # 模拟
        key = f"{TASK}:{step}"            # 任务编号加步号，后面讲
        key = pick_key(step, note)  # 模拟
        NOW.update(step=step, log=log)  # 模拟
        result = once(log, f"{step} 工具", lambda: run_tool(note, key))
        messages.append(result)
        step += 1
# <<<

if __name__ == "__main__":
    agent({"goal": CFG.get("goal", "")})
