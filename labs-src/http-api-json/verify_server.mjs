// 独立核对：把文章里的几条请求原样写进真正的 TCP 连接，交给 Node.js 自带的 HTTP 服务器，看它怎么读、怎么回。
// 运行：node labs-src/http-api-json/verify_server.mjs   （只在本机 127.0.0.1 上开一个临时端口，跑完就关）
// 再用本机的 curl 发同样的两条请求，把 curl 真正送出的字节原样打出来。
import http from 'node:http'; import net from 'node:net'; import { execFile } from 'node:child_process';
const BODY = '{"name":"小林","body":"照片拍得真好！"}';
const rows = [{ name: '小陈', body: '求拍摄地点' }];
const log = [];
const srv = http.createServer((q, r) => {
  const parts = []; q.on('data', (b) => parts.push(b));
  q.on('end', () => {
    const raw = Buffer.concat(parts); log.push(`服务器读到 ${q.method} ${q.url}，正文 ${raw.length} 字节`);
    const send = (code, v) => { const b = Buffer.from(JSON.stringify(v)); r.writeHead(code, { 'Content-Type': 'application/json', 'Content-Length': b.length }); r.end(b); };
    const path = new URL(q.url, 'http://x').pathname;
    if (path === '/api/messages' && q.method === 'GET') return send(200, rows);
    if (path === '/api/post' && q.method === 'POST') {
      let v; try { v = JSON.parse(raw.toString('utf8')); } catch (e) { log.push('JSON.parse 报错：' + e.message); return send(400, { error: 'JSON 解析失败' }); }
      rows.unshift({ name: v.name, body: v.body }); return send(201, { id: rows.length });
    }
    send(404, { error: '没有这个地址' });
  });
});
srv.requestTimeout = 1500; srv.headersTimeout = 1000; srv.connectionsCheckingInterval = 200;
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const port = srv.address().port;
const raw = (buf, ms = 400) => new Promise((ok) => { const s = net.connect(port, '127.0.0.1'); const got = []; let closed = false; s.on('data', (b) => got.push(b)); s.on('close', () => { closed = true; }); s.on('error', () => {}); s.write(buf); setTimeout(() => { s.destroy(); ok({ text: Buffer.concat(got).toString('utf8'), closed }); }, ms); });
const show = (t, x) => { console.log('\n== ' + t); console.log(log.splice(0).join('\n')); console.log(x.text.replace(/\r\n/g, '⏎\n')); console.log(x.closed ? '（服务器主动断开了连接）' : '（连接还开着）'); };
const GET = 'GET /api/messages HTTP/1.1\r\nHost: example.com\r\nAccept: application/json\r\n\r\n';
const POST = (n) => `POST /api/post HTTP/1.1\r\nHost: example.com\r\nContent-Type: application/json\r\nContent-Length: ${n}\r\n\r\n${BODY}`;
console.log('GET', Buffer.byteLength(GET), 'POST', Buffer.byteLength(POST(48)), '正文字符', BODY.length, '正文字节', Buffer.byteLength(BODY));
show('取留言', await raw(GET)); show('写留言（长度 48）', await raw(POST(48)));
show('长度写成 30，后面紧跟一条取留言', await raw(POST(30) + GET));
show('长度写成 60，后面什么都没有', await raw(POST(60), 3500));
show('长度写成 60，后面紧跟一条取留言', await raw(POST(60) + GET));
show('没有 Host', await raw('GET /api/messages HTTP/1.1\r\nAccept: application/json\r\n\r\n'));
srv.close();
// curl 真正送出的字节
const cap = net.createServer((s) => { s.on('data', (b) => { console.log('\n== curl 送出的原文\n' + b.toString('utf8').replace(/\r\n/g, '⏎\n')); s.end('HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'); }); });
await new Promise((ok) => cap.listen(0, '127.0.0.1', ok)); const cp = cap.address().port;
const run = (a) => new Promise((ok) => execFile('curl', ['-s', ...a], () => ok()));
await run([`http://127.0.0.1:${cp}/api/messages`]);
await run([`http://127.0.0.1:${cp}/api/post`, '-H', 'Content-Type: application/json', '-d', BODY]);
cap.close();
