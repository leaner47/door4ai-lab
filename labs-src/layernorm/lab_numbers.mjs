// 把实验页里 /*CORE*/ … /*END-CORE*/ 之间的计算核心原样拿出来，在 node 里算出文章要引用的实验读数。
// 由 toy.py 调用：node labs-src/layernorm/lab_numbers.mjs  → 标准输出一个 JSON
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, '../../public/labs/layernorm/index.html'), 'utf8');
const core = html.split('/*CORE*/')[1].split('/*END-CORE*/')[0];
const { rng, gauss, vnorm, layerNorm, streamNorms, makeNet, backward, sgdStep, TASK } =
  new Function(core + '\nreturn { rng, gauss, vnorm, layerNorm, streamNorms, makeNet, backward, sgdStep, TASK };')();
const out = {};
// 实验 01：默认 32 层、增益 1；另取 10 个随机种子看波动
const H01 = (() => { const r = rng(42); return [Array.from({ length: 64 }, () => gauss(r))]; })();
const ratio = (m, seed, L = 32) => { const n = streamNorms(64, L, 1, m, seed, H01)[0].ns; return n[L] / n[0]; };
out.e1 = { none: ratio('none', 1), pre: ratio('pre', 1), post: ratio('post', 1), noneSeeds: Array.from({ length: 10 }, (_, i) => ratio('none', i + 1)) };
// 实验 02：256 个 token，默认 32 层
const TOK = (() => { const r = rng(11); return Array.from({ length: 256 }, () => Array.from({ length: 64 }, () => gauss(r))); })();
const spread = (seed, L) => { const b = streamNorms(64, L, 1, 'none', seed, TOK).map((o) => o.ns[L]).sort((x, y) => x - y); return b[255] / b[0]; };
out.e2 = { L32: spread(1, 32), L1: spread(1, 1), L8: spread(1, 8), seeds: Array.from({ length: 10 }, (_, i) => spread(i + 1, 32)), L0: (() => { const b = TOK.map(vnorm).sort((x, y) => x - y); return b[255] / b[0]; })() };
// 实验 04：第 1 层梯度；默认 32 层、增益 1；以及换 20 个随机种子，第 1 层 ÷ 最后一层
const g4 = (m, L, g, seed = 1) => { const n = makeNet(m, L, 16, seed, g, TASK.xs.length); backward(n, TASK.xs, TASK.ys); let d = 1; for (let l = 0; l < L; l++) d /= n.sig[l]; return { first: n.pg[0], last: n.pg[L - 1], direct: d }; };
out.e4 = { none: g4('none', 32, 1), pre: g4('pre', 32, 1), post: g4('post', 32, 1) };
const ratios = (m, L, g) => Array.from({ length: 20 }, (_, i) => { const r = g4(m, L, g, i + 1); return r.first / r.last; }).sort((a, b) => a - b);
out.e4.postRatio = ratios('post', 32, 1); out.e4.postDeep = ratios('post', 64, 2); out.e4.preDeep = ratios('pre', 64, 2);
// 实验 05：学习率 0.003 时 8 种配置（2 种层数 × 4 种增益）的结果；以及每种配置 7 档学习率里有几档能用（误差低于 0.1）
const LRS = [0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3];
const train = (m, L, g, lr) => { const net = makeNet(m, L, 16, 1, g, TASK.xs.length); let l = 0; for (let t = 0; t < 200; t++) { l = backward(net, TASK.xs, TASK.ys); if (!isFinite(l) || l > 1e3) return null; sgdStep(net, lr); } return l; };
out.e5 = { lrs: LRS, usable: {}, grid: {} };
for (const m of ['none', 'pre', 'post']) {
  const all = [8, 16].flatMap((L) => [0.25, 0.5, 1, 2].map((g) => ({ L, g, res: LRS.map((lr) => train(m, L, g, lr)) })));
  out.e5.usable[m] = all.map((c) => c.res.filter((v) => v !== null && v < 0.1).length);
  out.e5.grid[m] = all.map(({ L, g, res }) => ({ L, g, loss: res[2] }));
}
process.stdout.write(JSON.stringify(out));
