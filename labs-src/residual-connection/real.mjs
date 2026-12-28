// 用实验页 public/labs/residual-connection/index.html 里 /*NET*/…/*ENDNET*/ 之间的同一份网络代码，
// 在 node 里算出正文第十、十一步引用的真实数字 → real.json。只用随机种子固定的初始化，结果可复现。
// 运行：node labs-src/residual-connection/real.mjs   （约 1.5 min）
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = join(HERE, '..', '..');
const html = readFileSync(join(ROOT, 'public/labs/residual-connection/index.html'), 'utf8');
const code = html.slice(html.indexOf('/*NET*/'), html.indexOf('/*ENDNET*/'));
const { makeNet, forwardBatch, predict, loss, backward, adamStep, TASK } = new Function(code + ';return {makeNet,forwardBatch,predict,loss,backward,adamStep,TASK}')();
const XS = TASK.xs, YS = TASK.ys, N = XS.length, W = 16, KINDS = ['plain', 'res'];
const mean = YS.reduce((a, b) => a + b, 0) / N, tvar = YS.reduce((a, b) => a + (b - mean) ** 2, 0) / N;
const rms = (a) => Math.sqrt(a.reduce((s, v) => s + v * v, 0) / a.length);
const median = (a) => { const b = [...a].sort((x, y) => x - y), n = b.length; return n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2; };
const cosAt = (net, l) => { const H = net.H[l]; let t = 0, c = 0; for (let a = 0; a < N; a++) for (let b = a + 1; b < N; b++) { let d = 0, na = 0, nb = 0; for (let i = 0; i < W; i++) { const p = H[a * W + i], q = H[b * W + i]; d += p * q; na += p * p; nb += q * q; } t += na * nb > 0 ? d / Math.sqrt(na * nb) : 1; c++; } return t / c; };
const len = (net, l) => { const H = net.H[l]; let t = 0; for (let k = 0; k < N; k++) { let s = 0; for (let i = 0; i < W; i++) s += H[k * W + i] ** 2; t += Math.sqrt(s); } return t / N; };
const std = (a) => { const m = a.reduce((x, y) => x + y, 0) / a.length; return Math.sqrt(a.reduce((s, v) => s + (v - m) ** 2, 0) / a.length); };
const out = { tvar, params100: 100 * (W * W + W), init: {}, seeds: {}, train: {}, train100seeds: {}, del: {} };

// 刚初始化的 100 层网络（种子 1）：每层的梯度、两两余弦相似度、向量长度、权重梯度、64 个输出之间的标准差
for (const k of KINDS) {
  const n = makeNet(k, 100, W, 1); backward(n, XS, YS);
  out.init[k] = { gn: [...n.gn], cos: Array.from({ length: 101 }, (_, l) => cosAt(n, l)), len: Array.from({ length: 101 }, (_, l) => len(n, l)), gw: [1, 25, 50, 75, 100].map((l) => rms([...n.grads[1 + l]])), outStd: std([...n.Y]) };
}
// 刚初始化的 30 层普通网络：为什么它还训得动
{ const n = makeNet('plain', 30, W, 1); backward(n, XS, YS); out.init.plain30 = { ratio: n.gn[0] / n.gn[30], cos: cosAt(n, 30), outStd: std([...n.Y]) }; }
// 不把分支除以 √L
{ const n = makeNet('res', 100, W, 1, N, false); backward(n, XS, YS); out.init.resUnscaled = { ratio: n.gn[0] / n.gn[100], len: len(n, 100) }; }
// 20 个随机种子下，最前面 ÷ 最后一层 的梯度比
for (const k of KINDS) { const r = []; for (let s = 1; s <= 20; s++) { const n = makeNet(k, 100, W, s); backward(n, XS, YS); r.push(n.gn[0] / n.gn[100]); } out.seeds[k] = { min: Math.min(...r), median: median(r), max: Math.max(...r) }; }
// 训练 800 步
const train = (k, L, seed, hook) => { const n = makeNet(k, L, W, seed), h = []; for (let i = 0; i < 800; i++) { const l = backward(n, XS, YS); if (hook) hook(i, n); if (i % 10 === 0) h.push([i, l]); adamStep(n, 0.003); } h.push([800, loss(n, XS, YS)]); return [n, h]; };
for (const L of [6, 30, 100]) for (const k of KINDS) {
  let gw100 = null, sd100 = null; const [n, h] = train(k, L, 1, (i, m) => { if (i === 100) { gw100 = rms([...m.grads[2]]); sd100 = std([...m.Y]); } });
  out.train[`${k}${L}`] = { final: h.at(-1)[1], gw1at100: gw100, outStdAt100: sd100, hist: L === 100 ? h : undefined, pred: L === 100 ? predict(n, XS) : undefined };
  if (L === 30) { const base = loss(n, XS, YS), del = []; for (let i = 0; i < L; i++) { n.skip = i; del.push(loss(n, XS, YS)); } out.del[k] = { base, del, median: median(del), min: Math.min(...del), max: Math.max(...del), over: del.filter((v) => v > tvar).length }; }
}
for (const k of KINDS) { out.train100seeds[k] = []; for (let s = 1; s <= 6; s++) out.train100seeds[k].push(train(k, 100, s)[1].at(-1)[1]); }
// 删掉一层：换 6 组随机数各做一遍，看结论稳不稳；front / rest 是前 4 层、其余层的修正量长度 ÷ h 的长度（平均）
out.del30seeds = {};
for (const k of KINDS) out.del30seeds[k] = [1, 2, 3, 4, 5, 6].map((s) => { const n = train(k, 30, s)[0], del = []; loss(n, XS, YS); const chg = Array.from({ length: 30 }, (_, l) => { let t = 0; for (let j = 0; j < N; j++) { let a = 0, b = 0; for (let i = 0; i < W; i++) { const h = n.H[l][j * W + i], d = n.H[l + 1][j * W + i] - h; a += d * d; b += h * h; } t += Math.sqrt(a / b); } return t / N; }), avg = (a) => a.reduce((x, y) => x + y, 0) / a.length; for (let i = 0; i < 30; i++) { n.skip = i; del.push(loss(n, XS, YS)); } const max = Math.max(...del); return { median: median(del), max, worst: del.indexOf(max) + 1, over: del.filter((v) => v > tvar).length, ...(k === 'res' ? { front: avg(chg.slice(0, 4)), rest: avg(chg.slice(4)) } : {}) }; });
out.xs = XS; out.ys = YS;
const round = (_, v) => (typeof v === 'number' ? +v.toPrecision(6) : v);
writeFileSync(join(HERE, 'real.json'), JSON.stringify(out, round) + '\n');
console.log('写入 real.json：', KINDS.map((k) => `${k}: 梯度比 ${(out.init[k].gn[0] / out.init[k].gn[100]).toExponential(2)}，30 层删层中位数 ${out.del[k].median.toFixed(3)}（超过方差 ${out.del[k].over} 层）`).join('；'));
