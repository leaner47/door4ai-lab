"""独立核对：把「长度写成 30」的写留言请求和紧跟着的取留言请求，交给 Python 自带的 http.server，看它怎么回。
运行：python3 labs-src/http-api-json/verify_server.py   （只在本机 127.0.0.1 上开一个临时端口，跑完就退出）"""
import http.server, json, socket, threading, time
BODY = '{"name":"小林","body":"照片拍得真好！"}'.encode()
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def do_GET(self): self.out(200, [])
    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        try: json.loads(raw.decode('utf-8')); self.out(201, {'id': 2})
        except ValueError as e: self.out(400, {'error': f'{type(e).__name__}: {e}'})
    def out(self, code, v):
        b = json.dumps(v, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
for n in (48, 30):
    c = socket.create_connection(srv.server_address)
    c.sendall(f'POST /api/post HTTP/1.1\r\nHost: example.com\r\nContent-Type: application/json\r\nContent-Length: {n}\r\n\r\n'.encode() + BODY
              + b'GET /api/messages HTTP/1.1\r\nHost: example.com\r\nAccept: application/json\r\n\r\n')
    time.sleep(.4); got = c.recv(9000).decode('utf-8', 'replace'); c.close()
    print(f'—— Content-Length: {n}'); print('\n'.join(l for l in got.splitlines() if 'HTTP/1.1 ' in l or l.startswith('{') or '<p>Message' in l))
