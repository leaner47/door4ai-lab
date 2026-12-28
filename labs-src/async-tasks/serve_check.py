"""核对用：真的起一个 HTTP 测试服务和一个「一段时间没有数据就断开」的网关，把 code_shown.py 里的代码按 25 倍速跑一遍。
运行：python3 labs-src/async-tasks/serve_check.py（只用标准库，只监听 127.0.0.1，约 30 s，跑完自己退出）
核对的事：直接等在第 60 s 收到 504；断了就重发 3 次会跑出 3 份、拿到 0 份；拿编号后每 10 s / 60 s 问一次各问 13 / 3 次；
第 42 s 与第 124 s 取消各得到什么；任务还在跑时来的假通知不交；同一条通知来两遍，只交给模型一次。
"""
import http.client, json, sys, threading, time, types
sys.dont_write_bytecode = True                       # 别在仓库里留 __pycache__
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from code_shown import CODE_SERVER, CODE_POLL, CODE_TOOL, CODE_HOOK, CODE_CANCEL
SC = 0.04                                            # 真实 1 s = 文中 25 s
RESULT = {"passed": 226, "failed": 2, "failures": ["test_login", "test_refund"]}
slow_time = types.SimpleNamespace(sleep=lambda s: time.sleep(s * SC))
runs = []                                            # 每一份测试的 [开始, 结束]
T0 = time.monotonic()
now = lambda: (time.monotonic() - T0) / SC
def run_tests(cmd):
    r = [now(), None]; runs.append(r); slow_time.sleep(125); r[1] = now(); return RESULT

srv = {'run_tests': run_tests}; exec(CODE_SERVER, srv)
class Service(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        try: self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        except OSError: pass                         # 对面早就不在了：结果没人接
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path == '/run': self.send(200, run_tests(body['command']))        # 直接等：跑完才回
        else: self.send(202, srv['start'](body['command']))                       # 拆成两次：先给编号
    def do_GET(self): self.send(200, srv['get'](self.path.rsplit('/', 1)[1]))
service = ThreadingHTTPServer(('127.0.0.1', 0), Service)

class Gateway(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def relay(self):
        n = int(self.headers.get('Content-Length') or 0); body = self.rfile.read(n) if n else None
        c = http.client.HTTPConnection('127.0.0.1', service.server_port, timeout=60 * SC)      # 60 s 没有数据就断开
        try: c.request(self.command, self.path, body, {'Content-Type': 'application/json'}); r = c.getresponse(); code, data = r.status, r.read()
        except TimeoutError: code, data = 504, b'{"error": "Gateway Timeout"}'
        c.close(); self.send_response(code); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)
    do_GET = do_POST = relay
gateway = ThreadingHTTPServer(('127.0.0.1', 0), Gateway)
for s in (service, gateway): s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start()

asked = []
def call(method, path, body=None):
    c = http.client.HTTPConnection('127.0.0.1', gateway.server_port, timeout=10)
    c.request(method, path, json.dumps(body) if body else None, {'Content-Type': 'application/json'}); r = c.getresponse(); out = r.status, json.loads(r.read()); c.close()
    asked.append((method, path)); return out

# 一、直接等，断了就重发，一共 3 次
t = now(); got = []
for i in range(3): got.append((call('POST', '/run', {'command': 'pytest'}), now() - t))
slow_time.sleep(70)                                     # 等三份都跑完
print('直接等：', [(c, round(at)) for (c, _), at in got]); print('跑了几份：', [(round(a - t), round(b - t)) for a, b in runs])
assert [c for (c, _), _ in got] == [504] * 3 and len(runs) == 3 and all(b for _, b in runs)

# 二、先拿编号，再轮询
for gap, want in ((10, 13), (60, 3)):
    cl = {'time': slow_time, 'json': json, 'http_get': lambda p: call('GET', p)[1], 'http_post': lambda p, b: call('POST', p, b)[1]}
    exec(CODE_POLL.replace('import time', ''), cl); exec(CODE_TOOL.replace(', 10)', f', {gap})'), cl)
    asked.clear(); t = now(); out = json.loads(cl['run_tool']('run_tests', {'command': 'pytest'})); n = sum(m == 'GET' for m, _ in asked)
    print(f'每 {gap} s 问一次：问了 {n} 次，约第 {now() - t:.0f} s 得知，{out["status"]}'); assert n == want and out['result'] == RESULT

# 三、取消
for when, want in ((42, 'cancelled'), (124, 'completed')):
    g = {'tasks': {'t_1': {'id': 't_1', 'status': 'working'}}, 'run_file': lambda f: slow_time.sleep(5)}; exec(CODE_CANCEL, g)
    th = threading.Thread(target=g['work'], args=('t_1', list(range(25)))); t = now(); th.start(); slow_time.sleep(when); g['cancel']('t_1'); th.join()
    print(f'约第 {when} s 取消：', g['tasks']['t_1']['status'], g['tasks']['t_1'].get('message', '')); assert g['tasks']['t_1']['status'] == want

# 四、同一条通知来两遍
state = ['working']
hk = {'http_get': lambda p: {'id': 't_1', 'status': state[0]}, 'threading': threading, 'DONE': cl['DONE']}; exec(CODE_HOOK, hk)
hook = lambda: (hk['on_webhook']({'webhook-id': 'msg_7f3a'}, {'type': 'task.completed', 'data': {'id': 't_1'}}), time.sleep(.2))[0]
print('还在跑就来的假通知：', hook(), '交给模型', len(hk['inbox']), '次'); assert hk['inbox'] == []
state[0] = 'completed'; codes = [hook() for _ in range(2)]
print('通知来两遍：', codes, '交给模型', len(hk['inbox']), '次'); assert codes == [200, 200] and len(hk['inbox']) == 1
print('全部对得上')
