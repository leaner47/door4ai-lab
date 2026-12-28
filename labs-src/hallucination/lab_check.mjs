// 把实验页 /*CORE*/…/*ENDCORE*/ 之间的计算核心抽出来在 node 里跑，和 toy.json、正文引用的数字对一遍。
// 运行：node labs-src/hallucination/lab_check.mjs
import { readFileSync } from 'node:fs';
const root = new URL('../../', import.meta.url);
const html = readFileSync(new URL('public/labs/hallucination/index.html', root), 'utf8');
const toy = JSON.parse(readFileSync(new URL('labs-src/hallucination/toy.json', root), 'utf8'));
const core = html.split('/*CORE*/')[1].split('/*ENDCORE*/')[0];
const m = new Function(core + '; return { TOY, train, world, corpus, rates, rng, pen, expect, sitExam, calib, askMany };')();
let bad = 0; const near = (name, a, b, tol) => { const ok = Math.abs(a - b) <= tol; if (!ok) bad++; console.log(ok ? 'ok ' : 'BAD', name, a, b); };
for (const [n, c, day] of toy.people) near(`${n} ${c} 次`, m.train(c, day)[day], toy.pk[c], 1e-4);
const w = m.world(25), c0 = w.map((_, i) => (i < 4 ? toy.people[i][1] : i < 8 ? 1 : 0)), r0 = m.rates(w, c0);
near('只出现一次', r0.est, 0.20, 1e-9); near('没见过', r0.miss, 0.21, 1e-9);
let a = 0, b = 0; const K = 20000, r = m.rng(5); for (let i = 0; i < K; i++) { const x = m.rates(w, m.corpus(w, 20, r)); a += x.est; b += x.miss; }
near('平均：估计', a / K, 0.2294, 0.003); near('平均：真相', b / K, 0.2244, 0.003);
near('t=0.75 扣分', m.pen(0.75), 3, 1e-9); near('把握 0.3 扣 1 分', m.expect(0.3, 1), -0.4, 1e-9); near('四选一 扣 1/3', m.expect(0.25, 1 / 3), 0, 1e-9);
near('敢猜的 不扣', 80 + 20 * m.expect(0.25, 0), 85, 1e-9); near('敢猜的 扣 1', 80 + 20 * m.expect(0.25, 1), 70, 1e-9);
const z = m.calib(0, 0.5); near('照实报时两种得分相同', z.sb, z.sh, 1e-12);
console.log('calib 0.6', m.calib(0.6, 0.5).q.toFixed(3), m.calib(0.6, 0.5).ok.toFixed(3), m.calib(0.6, 0.5).sb.toFixed(3), m.calib(0.6, 0.5).sh.toFixed(3));
for (const [k, wr, o] of [[5, 0, 365], [5, 5, 365], [5, 5, 2], [20, 10, 365]]) { const q = m.askMany(k, wr, o, 6), on = (x) => x.share >= 0.6 - 1e-9; console.log(`k=${k} 背错=${wr} 选项=${o}`, '信对', q.filter((x) => on(x) && x.ok).length, '信错', q.filter((x) => on(x) && !x.ok).length, '没信错', q.filter((x) => !on(x) && !x.ok).length, '没信对', q.filter((x) => !on(x) && x.ok).length); }
console.log(bad ? `${bad} 处对不上` : '全部对上'); process.exit(bad ? 1 : 0);
