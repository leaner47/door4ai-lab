/* 小网店仓库和五样找代码的工具：文章（toy.py 经 run.mjs 调用）和实验页用的是同一份代码。
   改这里之后重跑 python3 labs-src/code-search/toy.py，它会把本文件原样写进实验页的 CORE 标记之间。 */
const CS = (() => {
  /* ---- 仓库：在 Harness 那一讲的小网店上多了下单、算价和测试 ---- */
  const REPO = {
    'config.json': '{\n  "host": "0.0.0.0",\n  "port": 8080,\n  "workers": 4\n}\n',
    'app.js': `const cfg = require("./config.json");
const http = require("http");
const { createOrder, receipt } = require("./order.js");

const items = [
  { id: 8080, name: "耳机", price: 199 },
  { id: 8081, name: "键盘", price: 329 },
];

function send(res, code, body) {
  res.writeHead(code, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body));
}

function findItem(url) {
  const id = Number(url.split("/").pop());
  return items.find((it) => it.id === id);
}

function handle(req, res) {
  if (req.url === "/healthz") return send(res, 200, { ok: true });
  if (req.url === "/api/items") return send(res, 200, items);
  const it = findItem(req.url);
  if (!it) return send(res, 404, { error: "not found" });
  if (!req.url.startsWith("/buy/")) return send(res, 200, it);
  const order = createOrder([{ ...it, qty: 1 }]);
  return send(res, 200, { text: receipt(order) });
}

function start() {
  const server = http.createServer(handle);
  server.listen(8080);
  return server;
}

start();
`,
    'order.js': `const { total, format } = require("./price.js");

const orders = [];

// 下单。total 由 price.js 算，这里只管存
function createOrder(cart) {
  const id = orders.length + 1;
  const order = { id, cart, total: total(cart) };
  orders.push(order);
  return order;
}

function receipt(order) {
  return "共 " + format(order.total);
}

module.exports = { createOrder, receipt };
`,
    'price.js': `function subtotal(cart) {
  return cart.reduce((s, it) => s + it.price * it.qty, 0);
}

function total(cart) {
  const s = subtotal(cart);
  return s >= 200 ? s - 20 : s;
}

function format(yuan) {
  return "¥" + yuan.toFixed(2);
}

module.exports = { subtotal, total, format };
`,
    'test.js': `const assert = require("assert");
const { subtotal, total } = require("./price.js");

const cart = [{ id: 8081, price: 540, qty: 2 }];

assert.equal(subtotal(cart), 1080);
assert.equal(total(cart), 1060);
assert.equal(total([{ id: 8081, price: 90, qty: 1 }]), 90);
console.log("3 passed");
`
  };
  const NAMES = Object.keys(REPO);
  const linesOf = (t) => t.replace(/\n$/, '').split('\n');
  const utf8 = (s) => new TextEncoder().encode(s);
  const bytes = (s) => utf8(s).length;

  /* ---- 1. grep：每个文件、每一行都比一遍 ---- */
  const isWord = (c) => c !== undefined && /[A-Za-z0-9_$]/.test(c);
  function hitsInLine(line, pat, word) {
    const out = []; if (!pat) return out;
    for (let i = line.indexOf(pat); i >= 0; i = line.indexOf(pat, i + 1)) if (!word || (!isWord(line[i - 1]) && !isWord(line[i + pat.length]))) out.push(i);
    return out;
  }
  function grep(repo, pat, o = {}) {
    const hits = []; let read = 0, nl = 0; const files = o.files || Object.keys(repo);
    for (const f of files) { read += bytes(repo[f]); linesOf(repo[f]).forEach((t, i) => { nl++; const at = hitsInLine(t, pat, o.word); if (at.length) hits.push({ file: f, line: i + 1, text: t, at }); }); }
    return { hits, read, files: files.length, lines: nl };
  }
  const showHits = (h) => h.map((x) => `${x.file}:${x.line}:${x.text}`).join('\n');
  /* 匹配行加上下各 c 行 */
  function withContext(repo, hits, c) {
    const out = [];
    for (const f of Object.keys(repo)) { const L = linesOf(repo[f]), on = new Set(); hits.filter((h) => h.file === f).forEach((h) => { for (let i = h.line - c; i <= h.line + c; i++) if (i >= 1 && i <= L.length) on.add(i); }); [...on].sort((a, b) => a - b).forEach((i) => out.push(`${f}:${i}:${L[i - 1]}`)); }
    return out.join('\n');
  }

  /* ---- 2. n 字母索引（文章里 n = 3）：片段 → 哪些文件里有 ---- */
  const grams = (s, n = 3) => { const c = [...s], out = []; for (let i = 0; i + n <= c.length; i++) out.push(c.slice(i, i + n).join('')); return out; };
  function buildIndex(repo, n = 3) {
    const map = new Map();
    for (const f of Object.keys(repo)) for (const g of new Set(grams(repo[f], n))) { if (!map.has(g)) map.set(g, []); map.get(g).push(f); }
    let sum = 0; for (const l of map.values()) sum += l.length;
    return { n, map, keys: map.size, avg: sum / map.size, entries: sum };
  }
  function searchIndex(repo, idx, pat) {
    const gs = [...new Set(grams(pat, idx.n))], lists = gs.map((g) => ({ g, files: idx.map.get(g) || [] }));
    const all = Object.keys(repo), short = !gs.length;
    const cand = short ? all : all.filter((f) => lists.every((l) => l.files.includes(f)));
    const r = grep(repo, pat, { files: cand }), real = cand.filter((f) => r.hits.some((h) => h.file === f));
    return { gs, lists, short, cand, hits: r.hits, read: r.read, real, fake: cand.filter((f) => !real.includes(f)) };
  }

  /* ---- 3. 符号表：先把代码切成一个个词，再认出定义、调用、导入 ---- */
  function lex(src) {
    const T = []; let i = 0, line = 1, m; const n = src.length;
    while (i < n) {
      const c = src[i];
      if (c === '\n') { line++; i++; continue; }
      if (/\s/.test(c)) { i++; continue; }
      if (src.startsWith('//', i)) { let j = src.indexOf('\n', i); if (j < 0) j = n; T.push({ k: 'comment', v: src.slice(i, j), i, line }); i = j; continue; }
      if (src.startsWith('/*', i)) { let j = src.indexOf('*/', i + 2); j = j < 0 ? n : j + 2; const v = src.slice(i, j); T.push({ k: 'comment', v, i, line }); line += v.split('\n').length - 1; i = j; continue; }
      if (c === '"' || c === "'" || c === '`') { let j = i + 1; while (j < n && src[j] !== c && (c === '`' || src[j] !== '\n')) j += src[j] === '\\' ? 2 : 1; const v = src.slice(i, j + 1); T.push({ k: 'str', v, i, line }); line += v.split('\n').length - 1; i = j + 1; continue; }
      if ((m = /^[A-Za-z_$][\w$]*/.exec(src.slice(i, i + 80)))) { T.push({ k: 'id', v: m[0], i, line }); i += m[0].length; continue; }
      if ((m = /^\d[\w.]*/.exec(src.slice(i, i + 40)))) { T.push({ k: 'num', v: m[0], i, line }); i += m[0].length; continue; }
      const op = src.startsWith('...', i) ? '...' : src.startsWith('=>', i) ? '=>' : c;
      T.push({ k: 'p', v: op, i, line }); i += op.length;
    }
    return T;
  }
  const matchTo = (T, a, open, close) => { let d = 0; for (let j = a; j < T.length; j++) { if (T[j].k === 'p' && T[j].v === open) d++; else if (T[j].k === 'p' && T[j].v === close && --d === 0) return j; } return T.length - 1; };
  function parseFile(file, src) {
    const all = lex(src), T = all.filter((t) => t.k !== 'comment'), defs = [], imports = new Map(), mods = new Map(), role = new Map();
    const is = (j, v) => T[j] && T[j].k !== 'str' && T[j].v === v;
    for (let j = 0; j < T.length; j++) {
      if (is(j, 'function') && T[j + 1] && T[j + 1].k === 'id' && is(j + 2, '(')) {
        const p = matchTo(T, j + 2, '(', ')'), b = is(p + 1, '{') ? matchTo(T, p + 1, '{', '}') : p;
        defs.push({ file, name: T[j + 1].v, sig: src.slice(T[j].i, T[p].i + 1).replace(/\s+/g, ' '), line: T[j].line, end: T[b].line, from: j, to: b }); role.set(j + 1, 'def');
      }
      if ((is(j, 'const') || is(j, 'let')) && T[j + 1] && T[j + 1].k === 'id' && is(j + 2, '=') && is(j + 3, '(')) {
        const p = matchTo(T, j + 3, '(', ')'); if (is(p + 1, '=>')) { let b = is(p + 2, '{') ? matchTo(T, p + 2, '{', '}') : p + 2; while (!is(p + 2, '{') && b + 1 < T.length && !is(b, ';')) b++; defs.push({ file, name: T[j + 1].v, sig: src.slice(T[j].i, T[p].i + 1).replace(/\s+/g, ' '), line: T[j].line, end: T[b].line, from: j, to: b }); role.set(j + 1, 'def'); }
      }
      if (is(j, 'require') && is(j + 1, '(') && T[j + 2] && T[j + 2].k === 'str' && is(j - 1, '=')) {
        const from = T[j + 2].v.slice(1, -1).replace(/^\.\//, '');
        if (is(j - 2, '}')) { let a = j - 2; while (a > 0 && !is(a, '{')) a--; for (let q = a + 1; q < j - 2; q++) if (T[q].k === 'id') { if (is(q + 1, ':')) { imports.set(T[q + 2].v, { from, name: T[q].v }); role.set(q, 'import'); role.set(q + 2, 'import'); q += 2; } else { imports.set(T[q].v, { from, name: T[q].v }); role.set(q, 'import'); } } }
        else if (T[j - 2] && T[j - 2].k === 'id') { mods.set(T[j - 2].v, from); role.set(j - 2, 'import'); }
      }
      if (is(j, 'module') && is(j + 1, '.') && is(j + 2, 'exports') && is(j + 4, '{')) { const e = matchTo(T, j + 4, '{', '}'); for (let q = j + 5; q < e; q++) if (T[q].k === 'id') role.set(q, 'export'); }
    }
    return { file, src, all, T, defs, imports, mods, role };
  }
  const LEX_OK = (f) => /\.(js|mjs|cjs|jsx|ts|tsx)$/.test(f);
  function buildSymbols(repo) {
    const P = {}; for (const f of Object.keys(repo)) if (LEX_OK(f)) P[f] = parseFile(f, repo[f]);
    const defs = Object.values(P).flatMap((p) => p.defs), find = (f, n) => defs.find((d) => d.file === f && d.name === n) || null;
    const uses = [];
    for (const p of Object.values(P)) p.T.forEach((t, j) => {
      if (t.k !== 'id') return; const prev = p.T[j - 1], next = p.T[j + 1], nm = t.v; let d = null;
      const dot = prev && prev.k === 'p' && prev.v === '.', key = next && next.k === 'p' && next.v === ':' && prev && prev.k === 'p' && (prev.v === '{' || prev.v === ',');
      if (dot) { const o = p.T[j - 2]; if (o && o.k === 'id' && p.mods.has(o.v)) d = find(p.mods.get(o.v), nm); }
      else if (!key || p.role.get(j) === 'import') d = p.imports.has(nm) ? find(p.imports.get(nm).from, p.imports.get(nm).name) : find(p.file, nm);
      const kind = p.role.get(j) || (dot && !d ? 'prop' : key ? 'prop' : next && next.k === 'p' && next.v === '(' ? 'call' : 'ref');
      const inn = p.defs.find((x) => j > x.from && j <= x.to && p.role.get(j) !== 'def');
      uses.push({ file: p.file, line: t.line, name: nm, kind, def: d, inside: inn ? inn.name : null, col: t.i - (p.src.lastIndexOf('\n', t.i - 1) + 1) });
    });
    return { P, defs, uses, find, callers: (d) => uses.filter((u) => u.def === d && u.kind === 'call'), of: (d, k) => uses.filter((u) => u.def === d && u.kind === k) };
  }
  /* 把 grep 到的每一处归类：是定义、调用、导入、导出、同名的属性、注释、字符串，还是更长的词的一部分 */
  function classify(repo, sym, name) {
    const out = [];
    for (const h of grep(repo, name).hits) for (const col of h.at) {
      const u = sym.uses.find((x) => x.file === h.file && x.line === h.line && x.col === col && x.name === name); let kind;
      if (u) kind = u.kind;
      else { const p = sym.P[h.file], abs = linesOf(repo[h.file]).slice(0, h.line - 1).reduce((a, l) => a + l.length + 1, 0) + col, t = p && p.all.find((x) => abs >= x.i && abs < x.i + x.v.length); kind = !p ? 'text' : !t ? 'text' : t.k === 'comment' ? 'comment' : t.k === 'str' ? 'str' : 'part'; }
      out.push({ file: h.file, line: h.line, col, kind, text: h.text });
    }
    return out;
  }

  /* ---- 4. 代码地图：每个函数只留签名，按重要程度排，塞进 token 预算 ---- */
  function fileGraph(sym) {
    const E = new Map(); // 「谁用了谁的哪个函数」→ 几次；只算跨文件的调用
    for (const u of sym.uses) if (u.kind === 'call' && u.def && u.def.file !== u.file) { const k = `${u.file}|${u.def.file}|${u.def.name}`; E.set(k, (E.get(k) || 0) + 1); }
    return [...E].map(([k, w]) => { const [src, dst, name] = k.split('|'); return { src, dst, name, w }; });
  }
  function pagerank(files, edges, d = 0.85, rounds = 60) {
    const out = Object.fromEntries(files.map((f) => [f, edges.filter((e) => e.src === f).reduce((a, e) => a + e.w, 0)])); let r = Object.fromEntries(files.map((f) => [f, 1])); const hist = [r];
    for (let k = 0; k < rounds; k++) { const nx = Object.fromEntries(files.map((f) => [f, 1 - d])); for (const e of edges) nx[e.dst] += d * r[e.src] * e.w / out[e.src]; r = nx; hist.push(r); }
    return { rank: r, out, hist };
  }
  function rankDefs(sym, mode) {
    const files = Object.keys(sym.P), E = fileGraph(sym), pr = pagerank(files, E);
    const S = sym.defs.map((d, i) => { const inn = E.filter((e) => e.dst === d.file && e.name === d.name); return { d, i, refs: inn.reduce((a, e) => a + e.w, 0), pr: inn.reduce((a, e) => a + pr.rank[e.src] * e.w / pr.out[e.src], 0) }; });
    if (mode !== 'file') S.sort((a, b) => (mode === 'refs' ? b.refs - a.refs : b.pr - a.pr) || a.i - b.i);
    return { S, E, pr };
  }
  function mapText(list) { const by = new Map(); for (const { d } of list) { if (!by.has(d.file)) by.set(d.file, []); by.get(d.file).push(d); } return [...by].map(([f, ds]) => f + ':\n' + ds.sort((a, b) => a.line - b.line).map((d) => '  ' + d.sig).join('\n')).join('\n'); }
  function fitMap(S, budget, count) { let k = 0, t = 0; while (k < S.length) { const n = count(mapText(S.slice(0, k + 1))); if (n > budget) break; t = n; k++; } return { k, tok: t, text: mapText(S.slice(0, k)) }; }

  /* ---- 5. 切块、SHA-1、哈希树 ---- */
  function sha1(msg) {
    const b = typeof msg === 'string' ? utf8(msg) : msg, l = b.length, N = ((l + 8 >> 6) + 1) * 64, M = new Uint8Array(N); M.set(b); M[l] = 128; const dv = new DataView(M.buffer); dv.setUint32(N - 8, Math.floor(l / 536870912)); dv.setUint32(N - 4, (l << 3) >>> 0);
    let h = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0]; const w = new Uint32Array(80), rol = (x, n) => (x << n) | (x >>> (32 - n));
    for (let o = 0; o < N; o += 64) {
      for (let i = 0; i < 16; i++) w[i] = dv.getUint32(o + i * 4); for (let i = 16; i < 80; i++) w[i] = rol(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);
      let [a, bb, c, d, e] = h;
      for (let i = 0; i < 80; i++) { const [f, k] = i < 20 ? [(bb & c) | (~bb & d), 0x5A827999] : i < 40 ? [bb ^ c ^ d, 0x6ED9EBA1] : i < 60 ? [(bb & c) | (bb & d) | (c & d), 0x8F1BBCDC] : [bb ^ c ^ d, 0xCA62C1D6]; const t = (rol(a, 5) + f + e + k + w[i]) | 0; e = d; d = c; c = rol(bb, 30); bb = a; a = t; }
      h = [h[0] + a, h[1] + bb, h[2] + c, h[3] + d, h[4] + e].map((x) => x >>> 0);
    }
    return h.map((x) => x.toString(16).padStart(8, '0')).join('');
  }
  /* 一个函数一块（连同紧挨在上面的注释），函数外面的合成一块「函数外」 */
  function chunks(file, src) {
    const L = linesOf(src); if (!LEX_OK(file)) return [{ file, name: '全文', text: L.join('\n'), line: 1, end: L.length, at: L.map((_, i) => i + 1) }];
    const used = new Set(), out = parseFile(file, src).defs.filter((d, _, a) => !a.some((x) => x !== d && x.from < d.from && x.to >= d.to)).map((d) => { let s = d.line; while (s > 1 && /^\s*\/\//.test(L[s - 2])) s--; for (let i = s; i <= d.end; i++) used.add(i); return { file, name: d.name, text: L.slice(s - 1, d.end).join('\n'), line: s, end: d.end, at: L.slice(s - 1, d.end).map((_, i) => s + i) }; });
    const at = L.map((l, i) => (!used.has(i + 1) && l.trim() ? i + 1 : 0)).filter(Boolean); if (at.length) out.push({ file, name: out.length ? '函数外' : '全文', text: at.map((i) => L[i - 1]).join('\n'), line: 0, end: 0, at });
    return out;
  }
  const blob = (s) => sha1(`blob ${bytes(s)}\0${s}`);          // 和 git hash-object 同一种算法
  function hashTree(repo) {
    const files = Object.keys(repo).map((f) => { const kids = chunks(f, repo[f]).map((c) => ({ ...c, h: blob(c.text) })); return { file: f, kids, h: sha1(kids.map((k) => `${k.name} ${k.h}\n`).join('')) }; });
    return { files, h: sha1(files.map((f) => `${f.file} ${f.h}\n`).join('')) };
  }
  /* 从根往下比，编号相同的整枝跳过 */
  function diffTree(A, B) {
    let cmp = 1; const chFiles = [], chunksNew = []; if (A.h === B.h) return { cmp, root: false, files: [], chunks: [] };
    for (const f of B.files) { cmp++; const o = A.files.find((x) => x.file === f.file); if (o && o.h === f.h) continue; chFiles.push(f.file); for (const k of f.kids) { cmp++; if (!o || !o.kids.some((x) => x.h === k.h)) chunksNew.push(`${f.file} ${k.name}`); } }
    return { cmp, root: true, files: chFiles, chunks: chunksNew };
  }
  /* ---- 6. 小向量模型：做法和 RAG 那一讲一样（TF-IDF + SVD，也就是 LSA），训练语料是下面这些写代码时的日常句子，都不是仓库里的原文 ---- */
  const VCORPUS = [
    '端口 port 是服务监听的门牌号，server 启动后 listen 这个端口', '启动服务 start，创建 server，然后监听端口', '把写死的端口改成从配置 config 里读', '端口被占用了，server 监听失败，换一个 port', '配置文件 config 里写着 host、port 和 workers', 'workers 是进程数，写在配置里', 'http 服务启动以后等请求进来',
    '满减：金额满一定数就减掉一点，应付的钱变少', '优惠就是少收钱，折扣和满减都是优惠', '订单合计 total 是优惠以后应付的钱', '促销打折，total 要减去折扣金额', '满 100 减 10，不够 100 就不减', '先求小计 subtotal，再扣掉优惠，才是总价 total',
    '小计 subtotal 是单价 price 乘数量 qty 再加起来', '购物车 cart 里每件商品的价格乘数量，求和得到小计', 'cart 里有几件商品，qty 是件数', '数量 qty 改了，小计跟着变', '用 reduce 把 price 乘 qty 累加起来',
    '金额显示成两位小数，前面加上货币符号', '格式化价格 format，把数字变成带 ¥ 的文字', 'toFixed 2 保留两位小数', '人民币 yuan 按元显示', '显示金额用 format 格式化',
    '下单就是把购物车变成一张订单 order 存起来', '创建订单 create order，给它一个编号 id', '新订单 push 进 orders 列表', '订单 order 里存着 cart 和 total', '下单以后返回订单编号',
    '收据 receipt 上写着一共多少钱', '小票 receipt 打印订单合计', '给顾客看收据，上面是订单的金额',
    '找商品：按编号 id 在商品列表 items 里 find', '商品 item 有编号、名字和价格', '从网址 url 里取出商品编号', '找不到商品就返回 null', '商品列表 items 写在最前面',
    '处理请求 handle：看 url 是什么，决定返回什么', '请求 req 进来，响应 res 出去', '成功返回状态码 200，找不到返回 404', '状态码 200 表示成功，send 把结果发回去', '响应内容写成 json 发回去 send', '写响应头 write head，内容类型 content type 是 json', '健康检查 healthz 返回 ok',
    '测试 test 检查结果对不对，用 assert 比较', '断言 assert equal：期望值和实际值相等', '跑测试，通过了打印 passed', '测试里准备一个购物车，检查合计', '改了函数以后测试没通过'
  ];
  const vtok = (s) => { const out = []; for (const m of s.matchAll(/[A-Za-z]+|\d+|¥|[一-鿿]+/g)) { const t = m[0]; if (/^[A-Za-z]/.test(t)) out.push(...t.replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(' ')); else if (/^[\d¥]/.test(t) || t.length === 1) out.push(t); else for (let i = 0; i + 1 < t.length; i++) out.push(t.slice(i, i + 2)); } return out; };
  function jacobi(A) {
    const n = A.length, V = A.map((_, i) => A.map((_, j) => +(i === j))); A = A.map((r) => r.slice());
    for (let sw = 0; sw < 30; sw++) { let off = 0; for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) off += A[p][q] ** 2; if (off < 1e-18) break;
      for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) { if (Math.abs(A[p][q]) < 1e-14) continue; const th = (A[q][q] - A[p][p]) / (2 * A[p][q]), t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
        for (let k = 0; k < n; k++) { const x = A[k][p], y = A[k][q]; A[k][p] = c * x - s * y; A[k][q] = s * x + c * y; } for (let k = 0; k < n; k++) { const x = A[p][k], y = A[q][k]; A[p][k] = c * x - s * y; A[q][k] = s * x + c * y; } for (let k = 0; k < n; k++) { const x = V[k][p], y = V[k][q]; V[k][p] = c * x - s * y; V[k][q] = s * x + c * y; } } }
    const o = [...Array(n).keys()].sort((a, b) => A[b][b] - A[a][a]); return { vals: o.map((i) => A[i][i]), vecs: o.map((i) => V.map((r) => r[i])) };
  }
  function makeVectors(K = 16) {
    const cnt = (s) => { const c = new Map(); vtok(s).forEach((t) => c.set(t, (c.get(t) || 0) + 1)); return c; }, tf = VCORPUS.map(cnt), N = tf.length, df = new Map(); tf.forEach((c) => { for (const t of c.keys()) df.set(t, (df.get(t) || 0) + 1); });
    const voc = [...df.keys()], col = new Map(voc.map((t, i) => [t, i])), idf = voc.map((t) => Math.log((N + 1) / (df.get(t) + 1)) + 1);
    const bow = (s) => { const v = new Map(); for (const [t, f] of cnt(s)) { const i = col.get(t); if (i !== undefined) v.set(i, (1 + Math.log(f)) * idf[i]); } let n = 0; for (const x of v.values()) n += x * x; n = Math.sqrt(n) || 1; for (const [i, x] of v) v.set(i, x / n); return v; };
    const X = VCORPUS.map(bow), G = X.map((a) => X.map((b) => { let s = 0; for (const [i, x] of a) s += x * (b.get(i) || 0); return s; })), { vals, vecs } = jacobi(G), k = Math.min(K, vals.filter((v) => v > 1e-9).length), U = voc.map(() => new Float64Array(k));
    for (let j = 0; j < k; j++) for (let d = 0; d < N; d++) { const w = vecs[j][d] / Math.sqrt(vals[j]); for (const [i, x] of X[d]) U[i][j] += x * w; }
    const embed = (s) => { const e = new Float64Array(k); for (const [i, x] of bow(s)) for (let j = 0; j < k; j++) e[j] += x * U[i][j]; return e; };
    const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0), cos = (a, b) => { const n = Math.sqrt(dot(a, a) * dot(b, b)); return n ? dot(a, b) / n : 0; };
    return { embed, cos, k, vocab: voc.length, known: (s) => vtok(s).filter((t) => col.has(t)), toks: vtok, search: (repo, q) => { const v = embed(q); return Object.keys(repo).flatMap((f) => chunks(f, repo[f])).map((c) => ({ ...c, cos: cos(v, embed(c.text)) })).sort((a, b) => b.cos - a.cos); } };
  }
  /* ---- 三个问题和它们的答案（文件:行） ---- */
  const QUESTIONS = [
    { q: '端口是在哪写死的？', ans: ['app.js:32'], grep: '8080', sym: '' },
    { q: '要给 total 加一个运费参数，哪些地方要跟着改？', ans: ['price.js:5', 'order.js:8', 'test.js:7', 'test.js:8'], grep: 'total', sym: 'total' },
    { q: '满 200 减 20 的优惠是在哪算的？', ans: ['price.js:7'], grep: '200', sym: '' }
  ];
  const SHIP = REPO['price.js'].replace('function total(cart) {', 'function total(cart, ship) {').replace('return s >= 200 ? s - 20 : s;', 'return (s >= 200 ? s - 20 : s) + ship;');
  const wholeText = (repo) => Object.keys(repo).map((f) => f + '\n' + repo[f]).join('\n');

  /* ---- 三条路线回答第三个问题。FIX：系统提示、工具说明和问题，借用 Harness 那一讲第一次请求的 476 ---- */
  const FIX = 476;
  const ANSWER = 'price.js 第 7 行，在 total 里：小计 s 满 200 就返回 s - 20，不满就返回 s。';
  function routes(repo, tok) {
    const g = (p) => showHits(grep(repo, p).hits) || '没有匹配', L = linesOf(repo['price.js']), rd = (a, b) => L.slice(a - 1, b).map((l, i) => `${a + i}  ${l}`).join('\n');
    const map = mapText(rankDefs(buildSymbols(repo), 'pr').S);
    const P = {
      grep: { extra: '', steps: [['先按用户的原话搜。', 'grep', { pattern: '优惠' }, g('优惠')], ['代码里多半写英文，换个词。', 'grep', { pattern: 'discount' }, g('discount')], ['那就搜数字：满 200，代码里总要写出 200。', 'grep', { pattern: '200' }, g('200')], ['前 4 行的 200 都是 HTTP 状态码。price.js 第 7 行像是答案，读它所在的函数。', 'read', { path: 'price.js', from: 5, to: 8 }, rd(5, 8)]] },
      map: { extra: map, steps: [['地图里 price.js 有 total(cart)，打开看。', 'read', { path: 'price.js', from: 1, to: 14 }, rd(1, 14)]] },
      whole: { extra: wholeText(repo), steps: [] }
    };
    return Object.fromEntries(Object.entries(P).map(([k, { extra, steps }]) => {
      const base = FIX + (extra ? tok(extra) : 0), calls = []; let ctx = base;
      for (const [think, name, args, res] of steps) { const w = `${think}\n${name}(${JSON.stringify(args)})`; calls.push({ in: ctx, think, name, args, res, out: tok(w), resTok: tok(res) }); ctx += tok(w) + tok(res); }
      calls.push({ in: ctx, text: ANSWER, out: tok(ANSWER) });
      return [k, { base, extra: extra ? tok(extra) : 0, calls, sum: calls.reduce((a, c) => a + c.in, 0) }];
    }));
  }
  return { QUESTIONS, SHIP, wholeText, FIX, ANSWER, routes, REPO, NAMES, linesOf, bytes, hitsInLine, grep, showHits, withContext, grams, buildIndex, searchIndex, lex, buildSymbols, classify, fileGraph, pagerank, rankDefs, mapText, fitMap, sha1, blob, chunks, hashTree, diffTree, makeVectors, VCORPUS };
})();
