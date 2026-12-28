// 用实验页自己的计算核心（<script id="core">）算出默认读数，供 toy.py 填进正文；node labs-src/muon-optimizer/lab_numbers.mjs
import { readFileSync } from 'node:fs';
const html = readFileSync(new URL('../../public/labs/muon-optimizer/index.html', import.meta.url), 'utf8');
const code = html.match(/<script id="core">([\s\S]*?)<\/script>/)[1];
const c = new Function(code + '\nreturn {CO,recipe,poly,orth,stretches,randM,race,data5,train5,heads6,LR5,mul};')();
const out = {};
// 03：16×16，三种做法各次迭代后的最大、最小倍数（6 个种子）
out.e3 = [1, 2, 3, 4, 5, 6].map((s) => { const M = c.randM(s); const r = {}; for (const k of ['c3', 'kj', 'v4']) r[k] = [0, 5, 8, 10].map((n) => { const S = c.stretches(c.orth(M, 16, 16, c.recipe(k).slice(0, n)), 16, 16); return [S[0], S[15], S.filter((v) => v >= 0.7 && v <= 1.3).length]; }); return r; });
// 04
const R = (kind, o) => { const r = c.race(kind, { s: 3, beta: 0, cos: false, tb: 1, eta: 0.1, ...o }); return { hit: r.hit, loss: r.loss, tr: r.tr }; };
out.e4 = { gd: R('gd', {}), gd2: R('gd', { eta: 0.2 }), adam: R('adam', {}), muon: R('muon', {}), muonCos: R('muon', { cos: true }), muonMom: R('muon', { beta: 0.9 }), muonMomCos: R('muon', { beta: 0.9, cos: true }), muon100: R('muon', { s: 10 }), muonHalf: R('muon', { tb: 0.5 }), muonHalfCos: R('muon', { tb: 0.5, cos: true }), adam100: R('adam', { s: 10 }), gdMom100: R('gd', { s: 10, beta: 0.9, eta: 0.01 }), gd100: R('gd', { s: 10, eta: 2 / 101, n: 400 }) };
// 05：三组随机数 × 两种输入 × 三种优化器 × 6 档学习率
out.e5 = {}; const t0 = Date.now();
for (const dec of [1, 0]) out.e5[dec] = [1, 2, 3].map((sd) => { const D = c.data5(sd, dec), r = {}; for (const k of ['sgd', 'adam', 'muon']) r[k] = c.LR5[k].map((lr) => { const f = c.train5(k, lr, D, sd, false).final; return isFinite(f) ? f : null; }); return r; });
out.ms = Date.now() - t0;
{ const D = c.data5(1, 1); out.spec = {}; for (const [k, i] of [['sgd', 4], ['adam', 4], ['muon', 4]]) { const S = c.train5(k, c.LR5[k][i], D, 1, true).spec; out.spec[k] = Object.fromEntries(Object.entries(S).map(([t, v]) => [t, v.map((x) => x / v[0])])); } }
out.e6 = c.heads6(0.1, false); out.e6b = c.heads6(0.1, true);
console.log(JSON.stringify(out));
