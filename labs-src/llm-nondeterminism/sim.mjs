// 用实验页里的同一份核心代码（<script id="core">）和同一个小模型，算出文章要用的数，打印成 JSON。
// 由 toy.py 调用；单独运行：node labs-src/llm-nondeterminism/sim.mjs
import fs from 'node:fs';
const LAB = new URL('../../public/labs/llm-nondeterminism/', import.meta.url).pathname;
const core = fs.readFileSync(LAB + 'index.html', 'utf8').match(/<script id="core">([\s\S]*?)<\/script>/)[1];
const api = new Function(core + ';return {bf16,rng,loadTiny,write,runMany,margins,makePool,flipRows,newFlip,DOTS}')();
const js = fs.readFileSync(LAB + 'model.js', 'utf8');
const m = api.loadTiny(JSON.parse(js.slice(js.indexOf('window.TINY=') + 12).replace(/;\s*$/, '')));
const P = '上海在', brief = (r) => ({ n: r.kinds.length, counts: r.kinds.map((k) => k[1]), first: r.first, same: r.same, texts: r.kinds.slice(0, 3).map((k) => k[0]) });
const run = (o) => brief(api.runMany(m, P, { seed: 3, n: 200, batchSeed: 1, ...o }));
const base = api.write(m, P, { fixed: 1 });
const tr = []; api.write(m, P, { T: 1, rand: api.rng(8), fixed: 1, acc: 'FP32', trace: tr });
const p1 = tr[0].p.map((v, i) => [m.vocab[i], v]).sort((a, b) => b[1] - a[1]).slice(0, 3);
// 固定种子、切法会变：换 200 个种子，数一数有几个种子仍会分岔
let split = 0; for (let s = 1; s <= 200; s++) if (api.runMany(m, P, { T: 0.7, seed: s, n: 60, batchSeed: s }).kinds.length > 1) split++;
const pool = api.makePool(2), st = api.newFlip(); api.flipRows(pool, 4, 100000, st);
const others = [1, 3, 4, 5].map((q) => { const s = api.newFlip(); api.flipRows(api.makePool(q), 4, 100000, s); return s.d16; });
console.log(JSON.stringify({ params: m.params, perChar: m.H + m.V, p1, base, margins: api.margins(m, P, base, 'BF16'),
  t0: run({}), t0fix: run({ fixed: 4 }), t0fix1: run({ fixed: 1 }), t0fp32: run({ acc: 'FP32' }), t7: run({ T: 0.7, newSeed: true }), t7fix: run({ T: 0.7, newSeed: true, fixed: 4 }),
  t7seed: run({ T: 0.7 }), t7both: run({ T: 0.7, fixed: 4 }), split, flip: { n: st.n, d32: st.d32, d16: st.d16, ex: st.ex, hist: st.hist }, others, dots: api.DOTS }));
