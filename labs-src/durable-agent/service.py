"""对方：酒店、付款、发信三个接口，跑在另一条线程里，Agent 断电它不受影响。
keys=True 时付款接口认 Idempotency-Key；mail_keys=True 时发信接口也认。
「# >>> 名字」到「# <<<」之间是文章里贴出来的代码。"""
import json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOTELS = [{"name": "南风酒店", "rating": 4.7, "deposit": 480}, {"name": "北桥酒店", "rating": 4.6, "deposit": 450}]

def make_pay(ledger, seen):
    def charge(order):
        ledger.append(dict(order)); return {"receipt": f"R-{len(ledger)}", "amount": order["amount"]}
# >>> pay
    def pay(key, order):
        if key in seen:                       # 这个编号来过
            old_order, receipt = seen[key]
            if order != old_order:
                return 422, {"error": "同一个编号，内容却不一样"}
            return 200, receipt               # 还回第一次的回执，不再扣款
        receipt = charge(order)               # 没来过：真的扣款
        seen[key] = (order, receipt)          # 记下编号和回执
        return 200, receipt
# <<<
    def pay_no_key(key, order): return 200, charge(order)
    return pay, pay_no_key

class Service:
    def __init__(s, keys=True, mail_keys=False, lose_first_reply=False, hold_first=False):
        s.ledger, s.outbox, s.seen, s.mail_seen, s.raw = [], [], {}, set(), []
        s.pay, s.pay_no_key = make_pay(s.ledger, s.seen)
        s.keys, s.mail_keys, s.lose, s.hold = keys, mail_keys, lose_first_reply, hold_first
        s.asked, s.landed, s.n_pay = threading.Event(), threading.Event(), 0
    def handle(s, path, key, body):
        if path == "search_hotels": return 200, {"hotels": HOTELS}
        if path == "pay_deposit":
            s.n_pay += 1; first = s.n_pay == 1
            if first and s.hold: s.asked.wait(20)            # 第一笔请求还在路上：等到有人来查过，才入账
            if not first and s.hold: s.landed.wait(20)       # 第二笔到得更晚
            st, rep = (s.pay if s.keys else s.pay_no_key)(key, body)
            s.raw.append((key, body, st, rep))
            if first and s.hold: s.landed.set()
            if first and s.lose: return 504, {"error": "超时，没有收到回音"}   # 扣了款，回信丢了
            return st, rep
        if path == "send_email":
            if s.mail_keys and key in s.mail_seen: return 200, {"sent": True}
            s.mail_seen.add(key); s.outbox.append(body["text"]); return 200, {"sent": True}
        if path == "find_payment":
            hit = [i for i, o in enumerate(s.ledger) if o["hotel"] == body["hotel"]]
            if s.hold: threading.Timer(0.05, s.asked.set).start()   # 查完以后，路上那一笔才入账
            return 200, {"paid": bool(hit)}
        return 404, {"error": "没有这个接口"}

CURRENT = {"svc": None}
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        st, rep = CURRENT["svc"].handle(self.path.strip("/"), self.headers.get("Idempotency-Key"), body)
        out = json.dumps(rep, ensure_ascii=False).encode()
        try:
            self.send_response(st); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
        except (BrokenPipeError, ConnectionResetError): pass   # 对面已经断电，回信没人收
    def log_message(self, *a): pass

def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"
