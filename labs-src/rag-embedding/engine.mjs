// 把实验页 public/labs/rag-embedding/index.html 里 /*CORE*/ … /*ENDCORE*/ 之间的语料和检索代码原样取出来跑一遍，
// 输出文章要用的全部真实数字（JSON，写到 stdout）。toy.py 调用它，所以文章和实验页用的是同一份计算。
// token 数用同源的 o200k 分词器（public/labs/tokenizer-llm/tiktoken.js）。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url)), pub = path.join(here, '../../public/labs');
const html = fs.readFileSync(path.join(pub, 'rag-embedding/index.html'), 'utf8');
const src = html.slice(html.indexOf('/*CORE*/'), html.indexOf('/*ENDCORE*/'));
const names = 'DOCS,BG,SENTS,QUERIES,tokenize,makeBM25,dot,norm,cos,rank,rrf,E,bm25,DV,vecScores,bestPos,threeWays,twoStage,PASS,MANUAL,chunkText,LIMFIT,limAccX,LIM,SYS_TXT,ctxText,title';
const C = new Function(src + `;return {${names}}`)();
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(pub, 'tokenizer-llm/tiktoken.js'), 'utf8'));
const tok = (s) => window.TK.o200k.encode(s).length;
const { DOCS, BG, SENTS, QUERIES, tokenize, dot, norm, cos, rank, rrf, E, bm25, DV, vecScores, bestPos, threeWays, twoStage, PASS, MANUAL, chunkText, LIMFIT, limAccX, LIM, SYS_TXT, ctxText } = C;
const arr = (v) => Array.from(v), inf = (p) => (p === Infinity ? null : p);
const Q = '牛奶开封后能放多久', qv = E.embed(Q), qb = E.bow(Q), toks = tokenize(Q);
const out = { Q, sys: SYS_TXT, docs: DOCS, manualLen: MANUAL.length, bgN: BG.length, vocab: E.vocab, dim: E.k };
// 问题的 8 个词：权重与各自的 24 维向量
const raw = toks.map((t) => E.word(t).idf), rn = Math.sqrt(raw.reduce((a, x) => a + x * x, 0));
out.words = toks.map((t, i) => ({ t, df: E.word(t).df, idf: raw[i], w: raw[i] / rn, vec: arr(E.word(t).vec) }));
out.qv = arr(qv); out.qn = norm(qv);
out.dv = Object.fromEntries([4, 5, 8].map((i) => [i, { v: arr(DV[i]), n: norm(DV[i]), dot: dot(qv, DV[i]), cos: cos(qv, DV[i]) }]));
out.cosAll = DOCS.map((_, i) => cos(qv, DV[i])); out.vrank = rank(out.cosAll);
const wc = (a, b) => cos(E.word(a).vec, E.word(b).vec);
out.wordcos = [['牛奶', '鲜奶'], ['牛奶', '豆奶'], ['牛奶', '冷藏'], ['工资', '薪水'], ['牛奶', '报修'], ['牛奶', '灭火']].map(([a, b]) => [a, b, wc(a, b)]);
// 9 句话的 2 维截面（与实验 00 同一算法）
const unit = (v) => { const n = norm(v) || 1; return arr(v).map((x) => x / n); };
const SU = SENTS.map(([s]) => unit(E.embed(s)));
const cent = [0, 1, 2].map((t) => unit(SU.reduce((a, u, i) => (SENTS[i][1] === t ? a.map((x, j) => x + u[j]) : a), new Array(E.k).fill(0))));
const e0 = unit(cent[0].map((x, j) => x - cent[1][j])); let e1 = cent[0].map((x, j) => x + cent[1][j] - 2 * cent[2][j]); const d01 = dot(e1, e0); e1 = unit(e1.map((x, j) => x - d01 * e0[j]));
const pj = (u) => [dot(u, e0), dot(u, e1)];
out.sents = SENTS.map(([s, t], i) => ({ s, t, p: pj(SU[i]), cos: cos(qv, SU[i]) })); out.qp = pj(unit(qv));
out.pair = { a: SENTS[0][0], b: SENTS[1][0], share: tokenize(SENTS[0][0]).filter((t) => tokenize(SENTS[1][0]).includes(t)), cos: cos(SU[0], SU[1]) };
// BM25
const sb = bm25(Q);
out.bm = { avg: bm25.avg, N: bm25.N, rank: rank(sb), docs: Object.fromEntries([4, 5, 8].map((i) => [i, { len: bm25.len[i], score: sb[i], parts: bm25.explain(Q, i) }])) };
// RRF
const look = (q, ids) => { const { rb, rv, rh } = threeWays(q), s = rrf(rb, rv, DOCS.length), sv = vecScores(q), b = bm25(q); return { q, top: rh.slice(0, 5), vtop: rv.slice(0, 5), btop: rb.slice(0, 5), nb: rb.length, nv: rv.length, vs: rv.slice(0, 5).map((i) => sv[i]), bs: rb.slice(0, 5).map((i) => b[i]), items: ids.map((i) => ({ i, b: rb.indexOf(i) + 1, v: rv.indexOf(i) + 1, h: rh.indexOf(i) + 1, s: s[i], cos: sv[i] })) }; };
out.look = { run: look(Q, [4, 5, 8]), cp: look('差评怎么处理', [24, 21]), sop: look('SOP', [2]), fire: look('着火了怎么办', [28]), fix: look('机器坏了找谁修', [37, 17]), card: look('刷卡刷不了怎么办', [17, 28]), hyde: look('刷卡失败时先检查网络，再重启收银机', [17, 28]), park: look('停车场在哪里', []), pay: look('发薪日是哪天', [16, 15]), tool: look('鲜奶开封后冷藏保存，几天内用完', [4, 5]) };
out.sopKnown = E.known('SOP'); out.cardWords = E.known('刷卡刷不了怎么办');
out.howdf = BG.filter((s) => s.includes('怎么办'));
// 多条相关
const M = QUERIES.find((x) => x.q === '闭店要做哪些事'), mr = rank(vecScores(M.q)), ms = vecScores(M.q);
out.multi = { q: M.q, rel: M.rel, vr: M.rel.map((d) => mr.indexOf(d) + 1), hr: M.rel.map((d) => threeWays(M.q).rh.indexOf(d) + 1), scores: mr.map((i) => ms[i]), order: mr, k: Object.fromEntries([1, 3, 5, 12, 17].map((k) => [k, { got: M.rel.filter((d) => mr.slice(0, k).includes(d)).length, noise: mr.slice(0, k).filter((d) => !M.rel.includes(d)).length }])) };
// rerank
const ts = twoStage(Q); out.rr = { order: ts.rr.slice(0, 5), parts: Object.fromEntries([4, 5, 8].map((i) => [i, ts.parts.get(i)])) };
const stat = (f) => { let a = 0, b = 0; QUERIES.forEach((x) => { const p = bestPos(f(x.q), x.rel); if (p === 1) a++; if (p <= 5) b++; }); return [a, b]; };
out.stat = { n: QUERIES.length, bm: stat((q) => threeWays(q).rb), vec: stat((q) => threeWays(q).rv), rrf: stat((q) => threeWays(q).rh), vrr: stat((q) => twoStage(q).rr), hrr: stat((q) => twoStage(q, threeWays(q).rh.slice(0, 20)).rr) };
// RRF 里「相关条目与无关条目并列第一、靠编号小的在前才排第 1」的问题
out.stat.ties = QUERIES.filter(({ q, rel }) => { const { rb, rv, rh } = threeWays(q), x = rrf(rb, rv, DOCS.length), top = rh.filter((i) => Math.abs(x[i] - x[rh[0]]) < 1e-12); return rel.includes(rh[0]) && top.some((i) => !rel.includes(i)); }).map((x) => x.q);
// 切块：整本手册连成一篇，按 60 字硬切
const a0 = MANUAL.indexOf('牛奶：鲜奶'), a1 = MANUAL.indexOf('48 小时内用完') + '48 小时内用完'.length;
out.chunk = { a0, a1, runs: [[60, 0], [60, 10], [60, 20], [60, 30]].map(([S, o]) => { const ch = chunkText(MANUAL, S, o, 'char'), sc = ch.map(([s, e]) => cos(qv, E.embed(MANUAL.slice(s, e)))), r = rank(sc); return { S, o, n: ch.length, chars: ch.reduce((a, [s, e]) => a + e - s, 0), near: ch.map(([s, e], i) => ({ i, s, e, text: MANUAL.slice(s, e), cos: sc[i], rank: r.indexOf(i) + 1, hit: Math.max(0, Math.min(e, a1) - Math.max(s, a0)) })).filter((c) => c.hit > 0 || (c.rank && c.rank <= 3)) }; }) };
// 一个字一个字挪起点：60 字的块、重叠 o，答案 21 字完整落进某一块的比例
const L = a1 - a0; out.chunk.frac = [0, 10, 20].map((o) => { const st = 60 - o; let ok = 0; for (let p = 0; p < st; p++) if (p + L <= 60) ok++; return [o, ok, st]; });
// Lost in the Middle
out.lim = { fit: LIMFIT, k3: [0, 0.5, 1].map(limAccX), k10: arr({ length: 10 }).map((_, i) => limAccX(i / 9)), pts: LIM, curve: arr({ length: 101 }).map((_, i) => limAccX(i / 100)) };
// 请求的 token
const Qm = Q + '？'; const req = (ids) => { const c = ctxText(ids); return { ids, ctx: c, sys: tok(SYS_TXT), ctxTok: tok(c), q: tok(Qm), each: ids.map((i) => tok(DOCS[i])), total: tok(SYS_TXT) + tok(c) + tok(Qm) }; };
out.req = { k1: req(out.vrank.slice(0, 1)), k3: req(out.vrank.slice(0, 3)), all: req(DOCS.map((_, i) => i)) }; out.manualTok = tok(MANUAL);
out.passLen = PASS.length;
console.log(JSON.stringify(out, (k, v) => (v === Infinity ? null : v)));
