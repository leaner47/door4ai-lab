// 用实验页同源的 o200k 分词器跑 core.js，把文章要用的全部数据算成一个 JSON。toy.py 调用它。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
const CS = (0, eval)(fs.readFileSync(path.join(here, 'core.js'), 'utf8') + '\nCS');
const tok = (s) => window.TK.o200k.encode(s).length, R = CS.REPO, F = CS.NAMES;
const out = {};
out.repo = R; out.files = F.map((f) => ({ f, lines: CS.linesOf(R[f]).length, bytes: CS.bytes(R[f]), tok: tok(R[f]) }));
out.whole = tok(CS.wholeText(R)); out.fileTok = Object.fromEntries(F.map((f) => [f, tok(CS.wholeText({ [f]: R[f] }))]));
const g = (p, o) => { const r = CS.grep(R, p, o); return { n: r.hits.length, hits: r.hits.map(({ file, line, text }) => ({ file, line, text })), text: CS.showHits(r.hits), tok: tok(CS.showHits(r.hits)), read: r.read }; };
out.grep = { port: g('port'), portw: g('port', { word: true }), listen: g('listen'), n8080: g('8080'), total: g('total'), totalw: g('total', { word: true }), n200: g('200'), ge200: g('>= 200'), yh: g('优惠'), disc: g('discount') };
const cx = (p, c) => { const h = CS.grep(R, p).hits, t = CS.withContext(R, h, c); return { lines: t.split('\n').length, tok: tok(t), text: t }; };
out.ctx = { listen: cx('listen', 2), total: cx('total', 2) };
const byFile = (p) => { const m = {}; CS.grep(R, p).hits.forEach((h) => m[h.file] = (m[h.file] || 0) + 1); return m; };
out.modes = { files: tok(Object.keys(byFile('total')).join('\n')), count: tok(Object.entries(byFile('total')).map(([f, n]) => `${f}:${n}`).join('\n')), content: out.grep.total.tok, ctx: out.ctx.total.tok, whole: tok(CS.wholeText(Object.fromEntries(Object.keys(byFile('total')).map((f) => [f, R[f]])))) };
// n 字母索引
out.idx = {}; for (const n of [2, 3, 4]) { const x = CS.buildIndex(R, n); out.idx[n] = { keys: x.keys, avg: x.avg, entries: x.entries, q: Object.fromEntries(['listen', 'total', '8080', 'start'].map((q) => { const s = CS.searchIndex(R, x, q); return [q, { lists: s.lists, cand: s.cand, real: s.real, read: s.read, hits: s.hits.length }]; })) }; }
// 符号表
const S = CS.buildSymbols(R), T = S.find('price.js', 'total');
out.sym = { defs: S.defs.map(({ file, name, sig, line, end }) => ({ file, name, sig, line, end })), total: { def: T.line, calls: S.callers(T).map((u) => ({ file: u.file, line: u.line, inside: u.inside })) }, cls: CS.classify(R, S, 'total') };
out.sym.text = CS.showHits(out.grep.total.hits.filter((h) => (h.file === 'price.js' && h.line === T.line) || S.callers(T).some((u) => u.file === h.file && u.line === h.line))); out.sym.tok = tok(out.sym.text);
out.lex = CS.lex(R['order.js']).filter((t) => t.line === 8).map((t) => [t.k, t.v]);
// 代码地图
const pick = (r) => r.S.map((x, i) => ({ name: x.d.name, file: x.d.file, sig: x.d.sig, refs: x.refs, pr: x.pr, cum: tok(CS.mapText(r.S.slice(0, i + 1))) }));
const rr = CS.rankDefs(S, 'refs'), rp = CS.rankDefs(S, 'pr'); out.map = { refs: pick(rr), pr: pick(rp), E: rp.E, rank: rp.pr.rank, out: rp.pr.out, full: CS.mapText(CS.rankDefs(S, 'file').S), fit: Object.fromEntries([15, 20, 30].map((b) => [b, { refs: CS.fitMap(rr.S, b, tok), pr: CS.fitMap(rp.S, b, tok) }])) }; out.map.fullTok = tok(out.map.full);
// 向量
const V = CS.makeVectors(), Q = CS.QUESTIONS.map((q) => q.q); out.q = CS.QUESTIONS; out.vec = { k: V.k, vocab: V.vocab, n: CS.VCORPUS.length, rank: Q.map((q) => V.search(R, q).map(({ file, name, line, end, cos }) => ({ file, name, line, end, cos }))), known: Q.map((q) => V.known(q)) };
// 哈希树：给 total 加一个运费参数
const R2 = { ...R, 'price.js': CS.SHIP }; const A = CS.hashTree(R), B = CS.hashTree(R2), slim = (t) => ({ h: t.h, files: t.files.map((f) => ({ file: f.file, h: f.h, kids: f.kids.map((k) => ({ name: k.name, h: k.h, text: k.text })) })) });
out.tree = { a: slim(A), b: slim(B), diff: CS.diffTree(A, B), after: CS.SHIP };
const ga = new Set(CS.grams(R['price.js'])), gb = new Set(CS.grams(CS.SHIP)); out.reidx = { before: ga.size, after: gb.size, add: [...gb].filter((x) => !ga.has(x)), del: [...ga].filter((x) => !gb.has(x)) };
const old = CS.buildIndex(R), stale = CS.searchIndex(R2, old, 'ship'), fresh = CS.searchIndex(R2, CS.buildIndex(R2), 'ship'); out.stale = { cand: stale.cand, hits: stale.hits.length, lists: stale.lists, fcand: fresh.cand, fhits: fresh.hits.length };
// 三条路线：同一个问题（第三个），逐圈累计输入
out.routes = CS.routes(R, tok);
console.log(JSON.stringify(out));
