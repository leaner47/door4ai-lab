/* 部署一讲的计算核心：文章的图和数字（toy.py 用 node 跑它）与实验页（toy.py 把这一段原样抄进去）共用。
   直接运行 `node labs-src/deployment/core.cjs` 会打印 toy.py 需要的全部结果（JSON）。 */
'use strict';
const KEY = 'sk-demo-1234';

/* ———— 小网站的源文件 ———— */
const SRC = {
  'index.html': `<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<title>留言板</title>
<link rel="stylesheet" href="style.css">
<ul id="list"></ul>
<textarea id="text"></textarea>
<button id="polish">AI 帮我润色</button>
<button id="send">提交</button>
<script type="module" src="app.js"></script>
</html>
`,
  'style.css': `/* 留言框占满一行，字大一点 */
textarea {
  width: 100%;
  font-size: 18px;
}

/* 等待的时候按钮变淡 */
button:disabled {
  opacity: 0.5;
}
`,
  'app.js': `// 网页的入口：把按钮和函数接起来
import { polish } from './api.js';

const box = document.querySelector('#text');
const button = document.querySelector('#polish');

// 点一下，就把框里的话换成润色后的
button.addEventListener('click', async () => {
  button.disabled = true;
  box.value = await polish(box.value);
  button.disabled = false;
});
`,
  'api.js': `// 网页和自己的后端说话，都从这里走
export async function polish(text) {
  // 只把原文发过去，别的什么都不带
  const res = await fetch('/api/polish', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  const data = await res.json();
  return data.text;
}
`,
};
/* 同一个 api.js，密钥放在四种地方 */
const direct = (auth, note) => `// ${note}
export async function polish(text) {
  const res = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer ' + ${auth},
      'anthropic-version': '2026-10-21',
      'anthropic-dangerous-direct-browser-access': 'true',
    },
    body: JSON.stringify({
      model: 'claude-sonnet-5-5',
      max_tokens: 200,
      messages: [{ role: 'user', content: '润色：' + text }],
    }),
  });
  const data = await res.json();
  return data.content.find((c) => c.type === 'text').text;
}
`;
const KEYWAYS = {
  plain: direct(`'${KEY}'`, '网页自己带着密钥去问模型'),
  vite: direct('import.meta.env.VITE_API_KEY', '密钥从「环境变量」里来'),
  split: direct(`['sk', 'demo', '1234'].join('-')`, '把密钥拆开，运行时再拼'),
  server: SRC['api.js'],
};
/* 留在服务器上、不会送给访问者的那一半 */
const SERVER_JS = `import { createServer } from 'node:http';
import { canPolish } from './limit.js';

const key = process.env.API_KEY;
const port = process.env.PORT ?? 3000;
const host = process.env.HOST ?? '127.0.0.1';

if (!key) {
  console.error('缺少 API_KEY，退出');
  process.exit(1);
}
`;
const LIMIT_JS = `// 空的不问模型，太长的也不问
export function canPolish(text) {
  return text.length > 0 && text.length <= 200;
}
`;
/* 测试：三条检查，和《AI 写代码》那一讲的 test.js 一个写法 */
const TESTS = [
  ['空的留言，不去问模型', '', false],
  ['7 个字的留言，可以问', '照片拍得真好！', true],
  ['201 个字的留言，不去问', '好'.repeat(201), false],
];

/* ———— 字节与指纹 ———— */
const enc = (s) => new TextEncoder().encode(s);
const nbytes = (s) => enc(s).length;
function sha256(str) {
  const K = [], H = []; const frac = (x) => ((x - Math.floor(x)) * 4294967296) | 0;
  for (let n = 2; K.length < 64; n++) { let p = true; for (let i = 2; i * i <= n; i++) if (n % i === 0) { p = false; break; } if (p) { if (H.length < 8) H.push(frac(Math.sqrt(n))); K.push(frac(Math.cbrt(n))); } }
  const m = enc(str), L = m.length, N = ((L + 8) >> 6) + 1, w = new Uint32Array(N * 16);
  for (let i = 0; i < L; i++) w[i >> 2] |= m[i] << (24 - (i % 4) * 8);
  w[L >> 2] |= 0x80 << (24 - (L % 4) * 8); w[N * 16 - 1] = L * 8;
  const rr = (x, n) => (x >>> n) | (x << (32 - n)), W = new Uint32Array(64); let h = H.slice();
  for (let b = 0; b < N; b++) {
    for (let i = 0; i < 64; i++) W[i] = i < 16 ? w[b * 16 + i] : (W[i - 16] + (rr(W[i - 15], 7) ^ rr(W[i - 15], 18) ^ (W[i - 15] >>> 3)) + W[i - 7] + (rr(W[i - 2], 17) ^ rr(W[i - 2], 19) ^ (W[i - 2] >>> 10))) | 0;
    let [a, c, d, e, f, g, i2, j] = h;
    for (let i = 0; i < 64; i++) {
      const t1 = (j + (rr(f, 6) ^ rr(f, 11) ^ rr(f, 25)) + ((f & g) ^ (~f & i2)) + K[i] + W[i]) | 0;
      const t2 = ((rr(a, 2) ^ rr(a, 13) ^ rr(a, 22)) + ((a & c) ^ (a & d) ^ (c & d))) | 0;
      j = i2; i2 = g; g = f; f = (e + t1) | 0; e = d; d = c; c = a; a = (t1 + t2) | 0;
    }
    h = [a, c, d, e, f, g, i2, j].map((v, i) => (v + h[i]) | 0);
  }
  return h.map((v) => (v >>> 0).toString(16).padStart(8, '0')).join('');
}

/* ———— 构建：合并、去掉注释和空白、给文件名加指纹 ———— */
/* 把 JavaScript 切成小块；注释丢掉，字符串、模板和正则原样留着，记下两块之间有没有换行 */
function jsTokens(s) {
  const out = []; let i = 0, nl = false;
  const id = /[\w$\u0080-\uffff]/;
  while (i < s.length) {
    const c = s[i], c2 = s.slice(i, i + 2);
    if (/\s/.test(c)) { if (c === '\n') nl = true; i++; continue; }
    if (c2 === '//') { while (i < s.length && s[i] !== '\n') i++; continue; }
    if (c2 === '/*') { const e = s.indexOf('*/', i + 2); const t = s.slice(i, e < 0 ? s.length : e + 2); if (t.includes('\n')) nl = true; i += t.length; continue; }
    let j = i + 1;
    const prev = out.length ? out[out.length - 1].t : '';
    if (c === '"' || c === "'") { while (j < s.length && s[j] !== c && s[j] !== '\n') j += s[j] === '\\' ? 2 : 1; j++; }
    else if (c === '`') { let d = 0; while (j < s.length && (d || s[j] !== '`')) { if (s[j] === '\\') j++; else if (s.slice(j, j + 2) === '${') { d++; j++; } else if (d && s[j] === '}') d--; j++; } j++; }
    else if (c === '/' && (!prev || /^(?:[({[,;:=!&|?+\-*%<>~^]|=>|return|typeof)$/.test(prev) || /[=(,&|!?:]$/.test(prev))) { let cls = false; while (j < s.length && (cls || s[j] !== '/') && s[j] !== '\n') { if (s[j] === '\\') j++; else if (s[j] === '[') cls = true; else if (s[j] === ']') cls = false; j++; } j++; while (/[a-z]/.test(s[j] || '')) j++; }
    else if (id.test(c)) { while (j < s.length && id.test(s[j])) j++; if (/^\d+$/.test(s.slice(i, j)) && s[j] === '.' && /\d/.test(s[j + 1] || '')) { j++; while (j < s.length && id.test(s[j])) j++; } }
    else if (c2 === '=>' || c2 === '++' || c2 === '--') j++;
    out.push({ t: s.slice(i, j), nl }); nl = false; i = j;
  }
  return out;
}
function minJS(s) {
  const T = jsTokens(s), id = /[\w$\u0080-\uffff]/; let r = '';
  T.forEach((x, k) => {
    if (k) {
      const a = T[k - 1].t, la = a[a.length - 1], b = x.t, fb = b[0];
      if (id.test(la) && id.test(fb)) r += x.nl ? '\n' : ' ';
      else if ((la === '+' && fb === '+') || (la === '-' && fb === '-')) r += ' ';
      else if (x.nl && (/[\w$)\]}'"`\u0080-\uffff]/.test(la) || /^(?:\+\+|--|\/.*\/[a-z]*)$/.test(a)) && !/[)\]};,.?:=*%&|<>]/.test(fb)) r += '\n';   // 这里的换行可能顶替了分号，留着
    }
    r += x.t;
  });
  return r + (r ? '\n' : '');
}
const minCSS = (s) => { const r = s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\s+/g, ' ').replace(/\s*([{};,])\s*/g, '$1').replace(/:\s+/g, ':').replace(/;}/g, '}').trim(); return r + (r ? '\n' : ''); };
/* 从入口开始，把 import 的文件接到前面 */
function merge(files, entry, seen = new Set()) {
  if (seen.has(entry)) return ''; seen.add(entry);
  if (!(entry in files)) throw new Error(`Cannot find module './${entry}'`);
  let deps = '';
  const body = files[entry].replace(/^import\s*\{[^}]*\}\s*from\s*'\.\/([\w.-]+)';?[ \t]*\n?/gm, (_, f) => { deps += merge(files, f, seen); return ''; }).replace(/^export\s+/gm, '');
  return deps + body;
}
function build(files, opt = {}) {
  const o = Object.assign({ merge: true, min: true, hash: true, env: {} }, opt);
  const f = Object.assign({}, files);
  for (const k in f) if (k.endsWith('.js')) f[k] = f[k].replace(/import\.meta\.env\.(\w+)/g, (_, n) => (n in o.env ? JSON.stringify(o.env[n]).replace(/^"|"$/g, "'") : 'undefined'));
  let js = o.merge ? { 'app.js': merge(f, 'app.js') } : Object.fromEntries(Object.entries(f).filter(([k]) => k.endsWith('.js')));
  const css = { 'style.css': f['style.css'] || '' };
  const out = {}; let html = f['index.html'];
  for (const [k, v] of Object.entries({ ...js, ...css })) {
    let t = v; if (o.min) t = k.endsWith('.js') ? minJS(v) : minCSS(v);
    let name = k;
    if (o.hash && (o.merge || !k.endsWith('.js'))) { name = k.replace(/\.(\w+)$/, `.${sha256(t).slice(0, 8)}.$1`); html = html.replace(`"${k}"`, `"${name}"`); }
    out[name] = t;
  }
  out['index.html'] = html;
  return out;
}
/* 浏览器要跑几趟来回才拿全：一层一层读到才知道下一层 */
function trips(files) {
  const names = Object.keys(files); let seen = new Set(['index.html']), layer = ['index.html'], n = 0;
  while (layer.length) {
    n++; const next = [];
    for (const f of layer) for (const m of (files[f] || '').matchAll(/(?:src|href)="([^"]+)"|from\s*'\.\/([^']+)'/g)) { const t = m[1] || m[2]; if (names.includes(t) && !seen.has(t)) { seen.add(t); next.push(t); } }
    layer = next;
  }
  return { n, files: seen.size };
}

/* ———— 谁能打开：从访问者的地址栏一路走到程序 ———— */
const NAMES = { 'localhost': '127.0.0.1', 'example.com': '198.51.100.25' };
const HOMEIP = '203.0.113.7', SRVIP = '198.51.100.25', MEIP = '192.168.1.10', CHENIP = '192.168.1.23';
const PC = { me: '你的电脑', wifi: '小陈的电脑', out: '小陈的电脑', server: '服务器' };
/* who: me 你自己 / wifi 同一个 Wi-Fi / out 外面；where: me 程序在你的电脑 / server 在服务器；listen: 监听的地址；lport: 监听的端口 */
function reach(who, url, where, listen, lport = 3000) {
  const steps = []; const say = (t, ok = true) => { steps.push({ t, ok }); return ok; };
  const fail = (t, at) => { say(t, false); return { ok: false, steps, at }; };
  const m = String(url).trim().replace(/^https?:\/\//, '').match(/^([\w.-]+)(?::(\d+))?(?:\/.*)?$/);
  if (!m) return fail('看不懂这个地址', who);
  const name = m[1].toLowerCase(), port = m[2] ? +m[2] : 80;
  let ip = name;
  if (!/^\d+(\.\d+){3}$/.test(name)) { ip = NAMES[name]; if (!ip) return fail(`${name} 查不到对应的地址`, who); say(`${name} 就是 ${ip}`); }
  if (ip === '0.0.0.0') return fail('0.0.0.0 是写给程序看的「全部」，不是能去的地方', who);
  let box;
  if (ip.startsWith('127.')) { box = who; say(`${ip} 是「这台电脑自己」：还在${PC[who]}里`); }
  else if (/^192\.168\./.test(ip)) {
    if (who === 'out') return fail('这是内网地址，只在你家里有效，他那边找不到', 'out');
    box = ip === MEIP ? 'me' : ip === CHENIP ? 'wifi' : null;
    if (!box) return fail(`家里没有哪台设备是 ${ip}`, 'router');
    say(`${ip} 是${PC[box]}，在家里的 Wi-Fi 上找到了`);
  } else if (ip === HOMEIP) return fail(`到了你家的路由器，它的表里没有 ${port} 这一行，丢掉`, 'router');
  else if (ip === SRVIP) { box = 'server'; say(`${ip} 是公网地址，找到了服务器`); }
  else return fail(`${ip} 不是这几台机器里的任何一台`, 'net');
  if (box !== where) return fail(`${PC[box]}上没有程序在听 ${port} 端口`, box);
  if (port !== lport) return fail(`程序听的是 ${lport}，不是 ${port}`, box);
  if (listen !== '0.0.0.0' && listen !== ip) return fail(`程序只收寄到 ${listen} 的，这一份寄到 ${ip}，不收`, box);
  say(`程序在 ${listen}:${lport} 等着，收下了`);
  return { ok: true, steps, at: box };
}

/* ———— 流水线 ———— */
const evalModule = (code, name) => new Function(code.replace(/^export\s+/gm, '') + `\nreturn ${name};`)();
/* 在页内真的跑一遍网页代码：点一下「润色」，看它往哪发、带了什么 */
function clickPolish(js, text = '照片拍得真好！') {
  const calls = []; let handler = null;
  const el = { value: text, disabled: false, addEventListener: (_, f) => { handler = f; } };
  const doc = { querySelector: () => el };
  const fetchStub = (url, o = {}) => { calls.push({ url, headers: o.headers || {}, body: o.body || '' }); return { ok: true, status: 200, json: async () => ({ text: '', content: [{ type: 'text', text: '' }] }) }; };
  new Function('document', 'fetch', js)(doc, fetchStub);
  if (handler) handler();
  return calls;
}
const STEP_S = [3, 15, 6, 8, 16];      // 每一步花多少 s（示意）
function pipeline(p) {
  /* p: {files, limit, committed, lock, envKey, stopOnError} → 每一步的退出码和日志 */
  const log = []; let bad = false;
  const run = (name, cmd, f) => { if (bad && p.stopOnError) { log.push({ name, cmd, skipped: true, code: null, out: [] }); return; } const out = []; let code = 0; try { code = f(out) || 0; } catch (e) { out.push(String(e.name === 'Error' ? 'Error: ' + e.message : e)); code = 1; } if (code) bad = true; log.push({ name, cmd, code, out }); };
  let ship = null, limit = null;
  run('取代码', 'git clone', (o) => { o.push('取到最新的提交'); });
  run('装依赖', 'npm ci', (o) => { if (!p.lock) { o.push('npm error `npm ci` can only install packages when your package.json and package-lock.json are in sync.'); return 1; } o.push('added 42 packages'); });
  run('跑测试', 'npm test', (o) => {
    if (!p.committed) { o.push("Error [ERR_MODULE_NOT_FOUND]: Cannot find module './limit.js'"); return 1; }
    limit = evalModule(p.limit, 'canPolish'); let n = 0;
    for (const [t, x, want] of TESTS) { const got = limit(x); const ok = got === want; if (!ok) n++; o.push(`${ok ? '✓' : '✗'} ${t}${ok ? '' : `（应该是 ${want}，得到 ${got}）`}`); }
    return n ? 1 : 0;
  });
  run('构建', 'npm run build', (o) => { const d = build(p.files); const js = Object.keys(d).find((k) => k.endsWith('.js')); new Function(d[js]); ship = { js: d[js], name: js }; for (const k in d) o.push(`dist/${k}  ${nbytes(d[k])} B`); });
  run('替换', '启动新版本，等健康检查', (o) => { if (!p.committed) { o.push("Error [ERR_MODULE_NOT_FOUND]: Cannot find module './limit.js'"); return 1; } if (!p.envKey) { o.push('缺少 API_KEY，退出'); return 1; } if (!ship) { o.push('dist/ 是空的，没有网页可发'); return 1; } o.push('GET /health 200，流量切过去'); });
  const last = log[4];
  return { log, live: last.code === 0, forced: !p.stopOnError && log.slice(0, 4).some((s) => s.code), ship, secs: STEP_S.reduce((a, s, i) => a + (log[i].skipped ? 0 : s), 0) };
}
/* 新版本上线以后，访问者点「润色」会怎样 */
function visitorSees(ship, limitCode) {
  let c; try { c = clickPolish(ship.js); } catch (e) { return { ok: false, t: '网页脚本报错，按钮没反应' }; }
  if (!c.length) return { ok: false, t: '点了没反应' };
  if (c[0].url !== '/api/polish') return { ok: false, t: `404：后端没有 ${c[0].url} 这个地址` };
  try { if (!evalModule(limitCode, 'canPolish')('照片拍得真好！')) return { ok: false, t: '后端说这句不能润色' }; } catch (e) { return { ok: false, t: '500：后端代码出错' }; }
  return { ok: true, t: '正常' };
}

/* ———— 换版本：逐个请求模拟 ———— */
/* r 每秒几个请求，T 新版本启动要几 s，n 几份，cap 每份每秒最多接几个，mode: stop 停旧开新 / roll 一份一份换 / surge 先多开一份再停旧的，
   health 有没有健康检查，boots 新版本起不起得来。t = 0 开始换。 */
function rollout({ r, T, n, cap, mode, health, boots, from = -2, tail = 4, giveup = 20 }) {
  const N = mode === 'surge' ? n + 1 : n;
  /* 每一份的时间线：iv = [开始, 结束, 状态]，状态 old 旧版本在接 / boot 正在启动 / new 新版本在接 / dead 起不来 / off 不存在；pool = 转发器什么时候把它算在名单里 */
  const lanes = Array.from({ length: N }, () => ({ iv: [], pool: [] })); const INF = 1e9; let end = 0, stuck = false;
  const see = health ? Math.ceil(T) : 0;                  // 每 1 s 问一次「好了吗」，第几 s 问到「好了」；没有健康检查就当它一开始就好了
  if (mode === 'stop') {
    lanes.forEach((L) => { L.iv = [[from, 0, 'old'], [0, boots ? T : INF, boots ? 'boot' : 'dead']]; if (boots) L.iv.push([T, INF, 'new']); L.pool = [[from, 0], [health && boots ? see : health ? INF : 0, INF]]; });
    end = boots ? Math.max(T, see) : giveup;
  } else {
    let t = 0;
    const order = mode === 'surge' ? [n, ...Array.from({ length: n - 1 }, (_, i) => i)] : lanes.map((_, i) => i);
    if (mode === 'surge') lanes[n].iv.push([from, 0, 'off']);
    order.forEach((k) => {
      const L = lanes[k], isNew = mode === 'surge' && k === n;
      if (stuck) { L.iv = [[from, INF, 'old']]; L.pool = [[from, INF]]; return; }
      if (!isNew) { L.iv.push([from, t, 'old']); L.pool.push([from, t]); }
      if (!boots) { L.iv.push([t, INF, 'dead']); if (health) { stuck = true; end = t + giveup; } else L.pool.push([t, INF]); return; }
      L.iv.push([t, t + T, 'boot'], [t + T, INF, 'new']); L.pool.push([t + see, INF]); t += see;
    });
    if (mode === 'surge') { const last = lanes[n - 1]; if (stuck) { last.iv = [[from, INF, 'old']]; last.pool = [[from, INF]]; } else { last.iv = [[from, t, 'old'], [t, INF, 'off']]; last.pool = [[from, t]]; } }
    if (!stuck) end = boots ? Math.max(t, T) : giveup;
  }
  const until = end + tail, reqs = []; const used = {}; let rr = 0;
  const inn = (iv, t) => iv.some(([a, b]) => t >= a && t < b), st = (L, t) => (L.iv.find(([a, b]) => t >= a && t < b) || [0, 0, 'off'])[2];
  for (let i = Math.ceil(from * r - 1e-9); i < until * r - 1e-9; i++) {
    const t = i / r, up = lanes.map((L, k) => k).filter((k) => inn(lanes[k].pool, t));
    if (!up.length) { reqs.push({ t, ok: false, why: 'none' }); continue; }
    const k = up[rr++ % up.length], s = st(lanes[k], t);
    if (s !== 'old' && s !== 'new') { reqs.push({ t, ok: false, why: 'boot', k }); continue; }
    const key = k + ':' + Math.floor(t + 1e-9); used[key] = (used[key] || 0) + 1;
    if (used[key] > cap) { reqs.push({ t, ok: false, why: 'full', k }); continue; }
    reqs.push({ t, ok: true, k, v: s });
  }
  const minUp = Math.min(...reqs.filter((q) => q.t >= 0 && q.t < Math.max(end, 1)).map((q) => lanes.filter((L) => ['old', 'new'].includes(st(L, q.t)) && inn(L.pool, q.t)).length));
  return { lanes, reqs, end, until, from, stuck, fail: reqs.filter((q) => !q.ok).length, full: reqs.filter((q) => q.why === 'full').length, minUp };
}

/* ———— 退回：一张会改结构的小表 ———— */
class Table {
  constructor(cols, rows) { this.cols = cols.slice(); this.rows = rows.map((r) => ({ ...r })); }
  need(c) { if (!this.cols.includes(c)) throw new Error('no such column: ' + c); }
  select(cs) { cs.forEach((c) => this.need(c)); return this.rows.map((r) => cs.map((c) => (c in r ? r[c] : null))); }
  insert(o) { for (const c in o) if (!this.cols.includes(c)) throw new Error(`table messages has no column named ${c}`); const r = {}; this.cols.forEach((c) => { r[c] = c in o ? o[c] : null; }); r.id = this.rows.length + 1; this.rows.push(r); }
  rename(a, b) { this.need(a); this.cols = this.cols.map((c) => (c === a ? b : c)); this.rows = this.rows.map((r) => { const q = {}; for (const k in r) q[k === a ? b : k] = r[k]; return q; }); }
  add(c) { if (this.cols.includes(c)) return; this.cols.push(c); this.rows.forEach((r) => { r[c] = null; }); }
}
const ROWS0 = [{ id: 1, name: '小陈', body: '求拍摄地点' }, { id: 2, name: '小林', body: '照片拍得真好！' }];

const CORE = { KEY, SRC, KEYWAYS, SERVER_JS, LIMIT_JS, TESTS, STEP_S, ROWS0, nbytes, sha256, minJS, minCSS, merge, build, trips, reach, evalModule, clickPolish, pipeline, visitorSees, rollout, Table };
if (typeof module !== 'undefined' && typeof require !== 'undefined' && require.main === module) {
  const gz = (s) => require('zlib').gzipSync(Buffer.from(s)).length;
  const zj = (d) => Object.fromEntries(Object.entries(d).map(([k, v]) => [k, { text: v, b: nbytes(v), gz: gz(v) }]));
  const stages = { src: SRC, merged: build(SRC, { min: false, hash: false }), min: build(SRC, { hash: false }), dist: build(SRC) };
  const edit = { ...SRC, 'app.js': SRC['app.js'].replace("'click'", "'dblclick'") }, note = { ...SRC, 'app.js': SRC['app.js'].replace('网页的入口', '入口') };
  const name = (d) => Object.keys(d).find((k) => k.endsWith('.js'));
  const sit = [['me', '127.0.0.1'], ['me', '0.0.0.0'], ['server', '0.0.0.0']];
  const best = (w, where) => (where === 'server' ? 'example.com:3000' : w === 'me' ? 'localhost:3000' : w === 'wifi' ? MEIP + ':3000' : HOMEIP + ':3000');
  const roll = (o) => { const q = rollout(o); return { ...q, lanes: q.lanes.map((L) => L.iv.map(([a, b, s]) => [a, Math.min(b, q.until), s])) }; };
  const base = { r: 5, T: 8, n: 2, cap: 8, health: true, boots: true };
  console.log(JSON.stringify({
    key: KEY, src: SRC, keyways: KEYWAYS, server: SERVER_JS, limit: LIMIT_JS,
    build: Object.fromEntries(Object.entries(stages).map(([k, d]) => [k, zj(d)])),
    trips: { src: trips(SRC), dist: trips(stages.dist) },
    names: { base: name(stages.dist), edit: name(build(edit)), note: name(build(note)) },
    keys: Object.fromEntries(Object.entries(KEYWAYS).map(([k, v]) => { const d = build({ ...SRC, 'api.js': v }, { env: { VITE_API_KEY: KEY } }), js = name(d); return [k, { js: d[js], name: js, at: d[js].indexOf(KEY), call: clickPolish(d[js])[0] }]; })),
    who: sit.map(([where, listen]) => ['me', 'wifi', 'out'].map((w) => ({ url: best(w, where), ...reach(w, best(w, where), where, listen) }))),
    roll: { stop: roll({ ...base, n: 1, mode: 'stop', health: false }), roll: roll({ ...base, mode: 'roll' }), nohealth: roll({ ...base, mode: 'roll', health: false }), dead: roll({ ...base, mode: 'roll', boots: false }), deadstop: roll({ ...base, n: 1, mode: 'stop', health: false, boots: false }), surge1: roll({ ...base, n: 1, mode: 'surge' }), low: roll({ ...base, cap: 4, mode: 'roll' }), low3: roll({ ...base, n: 3, cap: 4, mode: 'roll' }) },
    steps: STEP_S,
    pipes: [{}, { limit: LIMIT_JS.replace('<= 200', '>= 200') }, { files: { ...SRC, 'app.js': SRC['app.js'].replace('box.value);', 'box.value;') } }, { envKey: false }].map((o) => { const q = pipeline({ files: SRC, limit: LIMIT_JS, committed: true, lock: true, envKey: true, stopOnError: true, ...o }); return { live: q.live, log: q.log.map((s) => ({ name: s.name, cmd: s.cmd, code: s.code, skipped: !!s.skipped, out: s.out })) }; }),
  }));
}
if (typeof module !== 'undefined') module.exports = CORE;
