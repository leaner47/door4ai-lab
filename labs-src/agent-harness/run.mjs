// 用实验页同源的 o200k 分词器跑 harness.js，把文章要用的全部数据算成一个 JSON。toy.py 调用它。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
const HX = (0, eval)(fs.readFileSync(path.join(here, 'harness.js'), 'utf8') + '\nHX');
const enc = window.TK.o200k; HX.setEncoder((s) => enc.encode(s), (id) => enc.bytes(id));
const pieces = HX.pieces;
const ALL = { loop: 1, exec: 1, errfb: 1, ctx: 1, perm: 1, mem: 1, night: 0 };
const slim = (r) => ({ result: r.result, pass: r.pass, logAlive: r.logAlive, progress: r.progress, calls: r.calls.map(({ items, ...c }) => c) });
const runs = {}; for (const [k, o] of Object.entries({ full: {}, loop: { loop: 0 }, exec: { exec: 0 }, errfb: { errfb: 0 }, ctx: { ctx: 0 }, perm: { perm: 0 }, mem: { mem: 0 }, night: { night: 1 }, nomem: { night: 1, mem: 0 } })) runs[k] = HX.simulate({ ...ALL, ...o });
const F = runs.full, tk = (s) => HX.count(s);
// 相邻两次请求的公共前缀，以及三种会打碎它的拼法
const VAR = { ok: {}, ts: { ts: true }, rot: { rot: true }, last: { last: true } };
const prefix = {}; for (const [k, o] of Object.entries(VAR)) prefix[k] = F.calls.slice(1).map((c, i) => { const a = HX.reqIds(HX.build(F.calls[i].items, o, i + 1)), b = HX.reqIds(HX.build(c.items, o, i + 2)); return { k: i + 2, total: b.length, hit: HX.lcp(a, b) }; });
// 分块数和整段数必须一致（块的边界正好落在 token 边界上）
for (const r of Object.values(runs)) for (const c of r.calls) for (const o of Object.values(VAR)) { const b = HX.build(c.items, { ...o }); if (HX.reqIds(b).length !== HX.ids(HX.text(b)).length) throw new Error('分块计数和整段计数不一致'); }
const around = (o, k) => { const a = HX.reqIds(HX.build(F.calls[k - 2].items, o, k - 1)), b = HX.reqIds(HX.build(F.calls[k - 1].items, o, k)), n = HX.lcp(a, b); return { n, a: pieces(a.slice(Math.max(0, n - 14), n + 9)), b: pieces(b.slice(Math.max(0, n - 14), n + 9)) }; };
const blk = (b) => { const m = {}; for (const [k, t] of b) m[k] = (m[k] || 0) + tk(t); return m; };
const res1 = F.calls[0].result;
const SUMQ = '下面是一次搜索的输出。用一两句话写下以后还用得上的事实，其余不要。\n\n' + res1;
const SUMA = 'config.json 第 3 行定义了端口（port: 8080）。其余 75 行都是 server.log 里的旧访问日志，每行都带 port=8080，没有别的端口配置。';
console.log(JSON.stringify({
  runs: Object.fromEntries(Object.entries(runs).map(([k, r]) => [k, slim(r)])), prefix,
  align: { ok: around({}, 7), ts: around({ ts: true }, 7) },
  first: HX.text(HX.build(F.calls[0].items)), req1: blk(HX.build(F.calls[0].items)), req5: blk(HX.build(F.calls[4].items)),
  user2: HX.text(HX.build(runs.night.calls[4].items)).split('<|im_start|>user\n')[1].split('<|im_end|>')[0],
  sum: { q: SUMQ, a: SUMA, qt: tk(SUMQ), at: tk(SUMA), res: tk(res1), dw: tk(HX.wrapTool(SUMA)) - tk(HX.wrapTool(F.show.find((m) => m.ph).ph)), ph: tk(F.show.find((m) => m.ph).ph), phText: F.show.find((m) => m.ph).ph },
  tools: { four: tk(HX.TOOLS.map(HX.J).join('\n')), each: HX.TOOLS.map((t) => tk(HX.J(t))), issue: HX.ISSUE.map((t) => tk(HX.J(t))), issueJson: HX.ISSUE[2], search: tk(HX.J(HX.SEARCH)), skill: tk(HX.SKILLDESC), table: HX.TOOLS.map((t) => [t.function.name, t.function.description]) },
  fmt: Object.fromEntries(Object.entries(HX.FMT).map(([k, v]) => [k, { text: v, tok: tk(v) }])),
  errs: HX.ERRS.map(([n, e]) => [n, { whole: e.whole ? { text: e.whole, funcs: HX.funcs(e.whole), tok: tk(e.whole) } : null, str: e.str ? { text: e.str, ...HX.applyStr(e.str, HX.APP), out: undefined } : null, patch: e.patch ? { text: e.patch, ...HX.applyPatch(e.patch, HX.APP), out: undefined } : null }]),
  okstr: HX.applyStr(HX.FMT.str, HX.APP).out === HX.APP_NEW, okpatch: HX.applyPatch(HX.FMT.patch, HX.APP).out === HX.APP_NEW,
  app: HX.APP, appNew: HX.APP_NEW, config: HX.CONFIG, log: HX.LOG, editLine: HX.EDIT_LINE, funcs: HX.funcs(HX.APP), oldLine: HX.OLD_LINE, newLine: HX.NEW_LINE, sys: HX.SYS, task: HX.TASK,
  K: { window: HX.WINDOW, reserve: HX.RESERVE, limit: HX.LIMIT, trigger: HX.TRIGGER, keep: HX.KEEP, big: HX.BIG, loglines: HX.LOG_LINES }
}));
