// toy.py 调用它：装上 o200k 分词器，运行 core.js，把文章要用的中间结果全部以 JSON 打印出来。输入 stdin：DATA。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
(0, eval)(fs.readFileSync(path.join(here, 'core.js'), 'utf8') + '\nglobalThis.TD = TD;');
const enc = globalThis.TK.o200k, tk = (s) => enc.encode(s).length;
const DATA = JSON.parse(fs.readFileSync(0, 'utf8')); TD.init(DATA, tk);
const D = TD.DESIGNS, pub = (o) => JSON.parse(JSON.stringify(o, (k, v) => (k[0] === '_' ? undefined : v)));
const pieces = (s) => { const out = []; let buf = []; for (const id of enc.encode(s)) { buf.push(...enc.bytes(id)); const t = new TextDecoder().decode(new Uint8Array(buf)); if (!t.includes('\ufffd')) { out.push(t); buf = []; } } return out; };
const o42 = DATA.orders.find((o) => o._no === 'A-1042'), raw = pub(o42);
const out = { runs: {}, evals: {}, defs: {}, defsN: {} };
for (const v of ['v1', 'v2', 'v3']) {
  out.runs[v] = DATA.tasks.map((t) => TD.runTask(t, D[v], { seed: DATA.seed }));
  const e = TD.evalAll(D[v], { seed: DATA.seed }); out.evals[v] = { ok: e.ok, notes: e.notes, errors: e.errors, read: e.read, returned: e.returned };
  out.defs[v] = TD.toolDefs(D[v]); out.defsN[v] = out.defs[v].map((t) => TD.count(TD.sj(t)));
}
// 换随机种子跑 1,000 遍的平均
out.mean = {}; for (const v of ['v1', 'v2', 'v3']) { const n = v === 'v1' ? 1000 : 1, m = { ok: 0, notes: 0, errors: 0, read: 0 }; for (let s = 1; s <= n; s++) { const e = TD.evalAll(D[v], { seed: s }); for (const k in m) m[k] += e[k] / n; } out.mean[v] = m; }
// 每个改动单独打开（从第二版出发）
out.ablate = {}; for (const [k, f] of [['spec', { spec: true, examples: true }], ['err', { err: 2 }], ['hint', { hint: true }], ['detail', { detail: true }]]) { const e = TD.evalAll({ ...D.v2, ...f }, { seed: DATA.seed }); out.ablate[k] = { ok: e.ok, notes: e.notes, errors: e.errors, read: e.read, fails: e.rs.map((x, i) => (x.ok ? 0 : i + 1)).filter(Boolean) }; }
// 字段逐个数 token：带上键名、引号和后面的逗号
const fieldN = (obj) => Object.entries(obj).map(([k, v]) => [k, tk(JSON.stringify(k) + ':' + JSON.stringify(v) + ',')]);
out.rawText = JSON.stringify(raw); out.rawN = tk(out.rawText); out.rawFields = fieldN(raw);
out.rawEach = DATA.orders.map((o) => tk(JSON.stringify(pub(o))));
out.brief = TD.brief(o42); out.briefN = tk(JSON.stringify(out.brief)); out.briefFields = fieldN(out.brief);
out.full = TD.full(o42); out.fullN = tk(JSON.stringify(out.full)); out.fullFields = fieldN(out.full);
out.uuidPieces = pieces(o42.id); out.noPieces = pieces(o42._no); out.uuidEach = DATA.orders.map((o) => tk(o.id));
out.ship = pub(DATA.shipping[o42.id]); out.shipN = tk(JSON.stringify(out.ship));
out.custN = tk(JSON.stringify(DATA.customers)); out.cust0 = DATA.customers[0]; out.ordersN = tk(JSON.stringify(DATA.orders.map(pub)));
const wk = { since: '2026-12-21' };
out.trunc = { all: TD.find_orders(wk, D.v2, 999), cut: TD.find_orders(wk, D.v2), hint: TD.find_orders(wk, D.v3) };
out.truncN = Object.fromEntries(Object.entries(out.trunc).map(([k, v]) => [k, tk(JSON.stringify(v))])); out.noteN = tk(out.trunc.hint.note);
out.q1full = TD.find_orders({ customer_name: '小王', since: '2026-12-21', detail: 'full' }, D.v3); out.q1fullN = tk(JSON.stringify(out.q1full));
out.q1brief = TD.find_orders({ customer_name: '小王', since: '2026-12-21' }, D.v3); out.q1briefN = tk(JSON.stringify(out.q1brief));
out.errs = [0, 1, 2].map((l) => { const s = TD.errText(l, 'since', '上周'); return [s, tk(s)]; }); out.errStatus = TD.errText(2, 'status', '没发货');
out.noone = [JSON.stringify(TD.find_orders({ customer_name: '小汪' }, D.v2)), JSON.stringify(TD.find_orders({ customer_name: '小汪' }, D.v3))];
// 三种报错，各走一遍第 1 题（从第二版出发，只换报错）
out.errRuns = [0, 1, 2].map((l) => TD.runTask(DATA.tasks[0], { ...D.v2, err: l }, { seed: DATA.seed }));
out.all40 = [tk(JSON.stringify(TD.find_orders({}, D.v2, 999))), tk(JSON.stringify(TD.find_orders({}, D.v2)))];
out.custRow = tk(JSON.stringify(DATA.customers[0]));
const ex = D.v3; out.exampleN = TD.T_DEFS(ex) - TD.T_DEFS({ ...ex, examples: false });
console.log(JSON.stringify(out));
