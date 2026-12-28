"""weather：一个真的能跑的迷你 MCP server（规范 2026-07-28 版，只用 Python 标准库）。
文章里的每一条报文都是 toy.py 把它当子进程启动、真的问一遍记下来的；#[名字] 与 #[/名字] 之间的代码原样贴进文章。

  python3 labs-src/mcp/weather_server.py            stdio：一行一条 JSON-RPC 消息
  python3 labs-src/mcp/weather_server.py --http 0   Streamable HTTP：只监听 127.0.0.1，端口打印在 stderr
  python3 labs-src/mcp/weather_server.py --legacy   stdio，旧版 2025-11-25 的握手式流程（只为对照字节数）
"""
import json, sys

VERSION = "2026-07-28"
P = "io.modelcontextprotocol/"
INFO = {"name": "weather", "version": "0.1.0"}

#[func]
WX = {"上海": (24, "多云", 71), "北京": (19, "小雨", 86), "合肥": (22, "阴", 64),
      "纽约": (8, "晴", 45), "广州": (30, "雷阵雨", 83), "成都": (19, "多云", 78)}

def get_weather(city):
    t, cond, h = WX[city]
    return {"city": city, "temperature": t, "unit": "C", "condition": cond, "humidity": h}
#[/func]

TOOL = {
    "name": "get_weather",
    "title": "查天气",
    "description": "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。",
    "inputSchema": {
        "type": "object",
        "properties": {"city": {"type": "string", "description": "城市名，例如 北京"}},
        "required": ["city"],
    },
    "annotations": {"readOnlyHint": True},
}
CITIES = {"uri": "weather://cities", "name": "cities", "title": "能查的城市", "mimeType": "text/plain"}
CITIES_TEXT = "、".join(WX)
COMPARE = {"name": "compare", "title": "比较两个城市", "description": "比较两个城市现在的天气",
           "arguments": [{"name": "a", "description": "第一个城市", "required": True},
                         {"name": "b", "description": "第二个城市", "required": True}]}
COMPARE_TEXT = "比较{a}和{b}现在的天气：分别用 get_weather 查，再说哪个更热、差几度。"
CAPS = {"tools": {}, "resources": {}, "prompts": {}}
HELP = "查询城市当前的天气。能查的城市见 weather://cities。"
DISCOVER = {"supportedVersions": [VERSION], "capabilities": CAPS, "instructions": HELP, "ttlMs": 3600000, "cacheScope": "public"}
LIST = {"ttlMs": 300000, "cacheScope": "public"}


class RpcError(Exception):
    def __init__(self, code, message, data=None): self.code, self.message, self.data = code, message, data


def text(s, is_error=False): return {"content": [{"type": "text", "text": s}], "isError": is_error}

def call_tool(params):
    if params.get("name") != "get_weather": raise RpcError(-32602, f"Unknown tool: {params.get('name')}")
    args = params.get("arguments", {})
    if "city" not in args: return text("参数不符合 inputSchema：arguments.city 缺少必填字段", True)
    if not isinstance(args["city"], str):
        kind = "integer" if isinstance(args["city"], int) else type(args["city"]).__name__
        return text(f"参数不符合 inputSchema：arguments.city 应为 string，实际是 {kind}", True)
    if args["city"] not in WX: return text(f"没有「{args['city']}」的数据。能查的城市：{CITIES_TEXT}。", True)
    return text(json.dumps(get_weather(args["city"]), ensure_ascii=False))

def read_resource(params):
    if params.get("uri") != CITIES["uri"]: raise RpcError(-32602, "Resource not found", {"uri": params.get("uri")})
    return {"contents": [{"uri": CITIES["uri"], "mimeType": "text/plain", "text": CITIES_TEXT}], "ttlMs": 60000, "cacheScope": "public"}

def get_prompt(params):
    if params.get("name") != "compare": raise RpcError(-32602, f"Unknown prompt: {params.get('name')}")
    a = params.get("arguments", {})
    for k in ("a", "b"):
        if not isinstance(a.get(k), str): raise RpcError(-32602, f"Missing required argument: {k}")
    return {"description": COMPARE["description"],
            "messages": [{"role": "user", "content": {"type": "text", "text": COMPARE_TEXT.format(**a)}}]}

#[handle]
def handle(method, params):
    if   method == "server/discover": result = DISCOVER                    # 你会什么
    elif method == "tools/list":      result = {"tools": [TOOL], **LIST}   # 有哪些工具
    elif method == "tools/call":      result = call_tool(params)           # 替我跑一个
    elif method == "resources/list":  result = {"resources": [CITIES], **LIST}
    elif method == "resources/read":  result = read_resource(params)
    elif method == "prompts/list":    result = {"prompts": [COMPARE], **LIST}
    elif method == "prompts/get":     result = get_prompt(params)
    else: raise RpcError(-32601, "Method not found", {"method": method})
    return {"resultType": "complete", **result, "_meta": {P + "serverInfo": INFO}}
#[/handle]


def check_meta(params):
    """每个请求都要自带协议版本和 client 能力，缺了就拒收。"""
    m = params.get("_meta", {})
    for k in ("protocolVersion", "clientCapabilities"):
        if P + k not in m: raise RpcError(-32602, f"Invalid params: missing _meta {P}{k}")
    if m[P + "protocolVersion"] != VERSION:
        raise RpcError(-32022, "Unsupported protocol version", {"supported": [VERSION], "requested": m[P + "protocolVersion"]})

def answer(line, legacy=False):
    """收一条消息（一行 JSON），返回要回的那条消息；通知没有 id，返回 None。"""
    try: msg = json.loads(line)
    except ValueError: return {"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}}
    if "id" not in msg: return None
    try:
        params = msg.get("params", {})
        if legacy: result = legacy_handle(msg["method"], params)
        else:
            if msg["method"] in METHODS: check_meta(params)
            result = handle(msg["method"], params)
        return {"jsonrpc": "2.0", "id": msg["id"], "result": result}
    except RpcError as e:
        err = {"code": e.code, "message": e.message}
        if e.data is not None: err["data"] = e.data
        return {"jsonrpc": "2.0", "id": msg["id"], "error": err}

METHODS = {"server/discover", "tools/list", "tools/call", "resources/list", "resources/read", "prompts/list", "prompts/get"}

def legacy_handle(method, params):
    """2025-11-25：先 initialize 握手，之后的请求不带 _meta，结果里也没有 resultType、ttlMs、serverInfo。"""
    if method == "initialize":
        return {"protocolVersion": "2025-11-25", "capabilities": CAPS, "serverInfo": INFO, "instructions": HELP}
    r = handle(method, params)
    return {k: v for k, v in r.items() if k not in ("resultType", "ttlMs", "cacheScope", "_meta")}


def dump(o): return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

def serve_stdio():
    #[loop]
    for line in sys.stdin:                  # 一行就是一条消息
        reply = answer(line)                # 解析、检查 _meta、调 handle、配上 id
        if reply: print(dump(reply), flush=True)
    #[/loop]

def serve_legacy():
    for line in sys.stdin:
        reply = answer(line, legacy=True)
        if reply: print(dump(reply), flush=True)


def serve_http(port):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def send(self, status, body=b""):
            self.send_response_only(status)
            if body: self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_POST(self):
            line = self.rfile.read(int(self.headers["Content-Length"])).decode()
            if self.headers.get("Origin", "http://127.0.0.1") != "http://127.0.0.1": return self.send(403)
            msg = json.loads(line); p = msg.get("params", {})
            want = {"MCP-Protocol-Version": p.get("_meta", {}).get(P + "protocolVersion"), "Mcp-Method": msg["method"]}
            if msg["method"] in ("tools/call", "prompts/get", "resources/read"): want["Mcp-Name"] = p.get("name") or p.get("uri")
            for h, v in want.items():
                if self.headers.get(h) != v:
                    r = {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32020, "message": f"Header mismatch: {h} header value '{self.headers.get(h)}' does not match body value '{v}'"}}
                    return self.send(400, dump(r).encode())
            r = answer(line); code = r.get("error", {}).get("code")
            self.send({None: 200, -32601: 404, -32022: 400}.get(code, 400 if "_meta" in r.get("error", {}).get("message", "") else 200), dump(r).encode())
    s = HTTPServer(("127.0.0.1", port), H)
    print(s.server_address[1], file=sys.stderr, flush=True); s.serve_forever()


if __name__ == "__main__":
    if "--http" in sys.argv: serve_http(int(sys.argv[sys.argv.index("--http") + 1]))
    elif "--legacy" in sys.argv: serve_legacy()
    else: serve_stdio()
