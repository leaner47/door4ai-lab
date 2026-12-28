// 用实验页里同一份核心代码（小网络、Adam、SVD）在 node 里跑一遍，把正文引用的数字写进 smallnet.json。
// 运行：node labs-src/lora/smallnet.mjs   （toy.py 读取 smallnet.json，改了实验页的核心代码后要重跑）
import { readFileSync, writeFileSync } from 'node:fs';
const root = new URL('../../', import.meta.url);
const html = readFileSync(new URL('public/labs/lora/index.html', root), 'utf8');
const a = html.indexOf('// ======== 共用核心'), b = html.indexOf('// ======== 页面 ========');
if (a < 0 || b < 0) throw new Error('找不到核心代码');
const C = new Function(html.slice(a, b) + '\nreturn {rng,gauss,H,XS,TASKS,makeNet,cloneNet,makeLora,params,count,merged,forward,mse,trainer,svd,energyCurve,lowRank};')();
const { H, XS, TASKS } = C, PRE = 1500, FT = 400;
const run = (t, n) => { for (let i = 0; i < n; i++) t.step(); return t; };
const base = C.makeNet(1); run(C.trainer(base, 'full', TASKS.A, 0.01), PRE);
const W0 = base.W[0].slice();
const full = run(C.trainer(C.cloneNet(base), 'full', TASKS.B, 0.003), FT);
const dW = Float64Array.from(W0, (v, i) => full.net.W[0][i] - v);
const g = C.rng(9), R = Float64Array.from({ length: H * H }, () => C.gauss(g));
const spec = (M) => { const s = C.svd(M, H, H).s, e = C.energyCurve(s); return { s: s.map((v) => +(v / s[0]).toFixed(4)), e: e.map((v) => +v.toFixed(4)), k90: e.findIndex((v) => v >= 0.9) + 1 }; };
const lora = (r, task) => { const n = C.cloneNet(base); n.lora = C.makeLora(r, 7); return run(C.trainer(n, 'lora', task, 0.03), FT); };
const L = [1, 2, 4].map((r) => lora(r, TASKS.B));
const diff = (net) => { const u = C.forward(net, XS), m = C.forward(C.merged(net), XS); return Math.max(...u.map((v, i) => Math.abs(v - m[i]))); };
const out = {
  nFull: C.count(full.ps), nLora: L.map((t) => C.count(t.ps)),
  dW: spec(dW), W: spec(W0), R: spec(R),
  mse: { base_A: C.mse(base, XS, TASKS.A.ys), base_B: C.mse(base, XS, TASKS.B.ys), full: C.mse(full.net, XS, TASKS.B.ys), lora: L.map((t) => C.mse(t.net, XS, TASKS.B.ys)), loraC: C.mse(lora(4, TASKS.C).net, XS, TASKS.C.ys) },
  mergeDiff: diff(L[2].net),
};
writeFileSync(new URL('smallnet.json', import.meta.url), JSON.stringify(out) + '\n');
console.log(JSON.stringify(out));
