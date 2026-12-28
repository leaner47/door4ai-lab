"""文章里那段 30 来行的网关：原样执行，拿到真的账本。模型是假的（按剧本成功、429、超时），时钟也是假的。
toy.py 导入 CODE（文章里贴的就是它）、LEDGER（四个请求的账本）、body_hash（请求正文的 SHA-256）。"""
import hashlib, json

CODE = '''ROUTES = {"assistant": ["main", "backup"]}    # 应用写的名字 → 依次试谁
RETRIES, TIMEOUT, TTL = 2, 10, 3600
cache, ledger = {}, []

def gateway(req, key):
    start, tried = now(), []
    h = sha256(json.dumps(req, ensure_ascii=False).encode()).hexdigest()
    if h in cache and now() - cache[h]["at"] < TTL:    # ① 有没有存过
        return record(key, h, start, ["cache"], cache[h]["out"])
    for model in ROUTES[req["model"]]:    # ② 选模型
        for i in range(1 + RETRIES):
            if i: sleep(0.5 * 2 ** (i - 1))    # 等 0.5 s，再等 1 s
            try:
                out = PROVIDERS[model](req, timeout=TIMEOUT)
            except RateLimited:    # ③ 429：等一等，再试
                tried.append(model + " 429")
                continue
            except Timeout:    # ④ 超时：不等了，换下一个
                tried.append(model + " timeout")
                break
            cache[h] = {"at": now(), "out": out}
            return record(key, h, start, tried + [model + " ok"], out)
    record(key, h, start, tried, None)
    raise AllFailed

def record(key, h, start, tried, out):    # ⑤ 记账
    hit = tried == ["cache"]
    ledger.append({"key": key, "hash": h[:8], "tried": tried,
                   "seconds": round(now() - start, 2),
                   "usd": 0 if hit or out is None else out["usd"]})
    return out
'''
clock = [0.0]
class RateLimited(Exception): pass
class Timeout(Exception): pass
class AllFailed(Exception): pass
def now(): return clock[0]
def sleep(s): clock[0] += s
SCRIPT = {'main': ['ok', '429', 'ok', 'timeout'], 'backup': ['ok']}     # 每个模型依次发生什么
def provider(name, usd):
    def call(req, timeout):
        what = SCRIPT[name].pop(0)
        if what == '429': clock[0] += 0.2; raise RateLimited
        if what == 'timeout': clock[0] += timeout; raise Timeout
        clock[0] += 1.5
        return {'text': '…', 'usd': usd}
    return call
PROVIDERS = {'main': provider('main', 0.007), 'backup': provider('backup', 0.007)}   # 1,000 读 + 500 写，每百万 $2 / $10
sha256 = hashlib.sha256
def ask(q): return {"model": "assistant", "messages": [{"role": "user", "content": q}]}
def body_hash(req): return sha256(json.dumps(req, ensure_ascii=False).encode()).hexdigest()

ns = dict(json=json, sha256=sha256, now=now, sleep=sleep, PROVIDERS=PROVIDERS, RateLimited=RateLimited, Timeout=Timeout, AllFailed=AllFailed)
exec(CODE, ns)
QS = [(0, '上海现在天气怎么样？'), (60, '上海现在天气怎么样？'), (120, '合肥明天要带伞吗？'), (180, '北京周末冷不冷？')]
for at, q in QS:
    clock[0] = float(at); ns['gateway'](ask(q), 'team-travel')
LEDGER = ns['ledger']
assert not SCRIPT['main'] and not SCRIPT['backup'] and LEDGER[0]['hash'] == body_hash(ask(QS[0][1]))[:8]
if __name__ == '__main__':
    for r in LEDGER: print(json.dumps(r, ensure_ascii=False))
    for q in ('上海现在天气怎么样？', '上海现在天气怎么样'): print(q, body_hash(ask(q)))
