// 训练文章第九步的两个小模型（与实验页同一份 core.js），把曲线、头的得分、关头的结果写进 trained.json，
// 并把训好的两层模型写成实验页一开始就用的 public/labs/two-layer-induction/model.js。
// 运行：node labs-src/two-layer-induction/train.mjs（约 1 min）；toy.py 在缺 trained.json 时会自动运行它。
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = dirname(fileURLToPath(import.meta.url)), LAB = join(HERE, '../../public/labs/two-layer-induction');
(0, eval)(readFileSync(join(LAB, 'core.js'), 'utf8'));
const TL = globalThis.TL, SEED = 1, STEPS = 400, EVERY = 10, TEST = 9, NTEST = 400;
function train(layers, heads, seed, steps) { const m = TL.make(layers, heads, seed), curve = []; let a = [0, 0, 0]; for (let s = 1; s <= steps; s++) { const r = TL.step(m); a = a.map((v, i) => v + r[i]); if (s % EVERY === 0) { curve.push([s, +(a[0] / a[2]).toFixed(4), +(a[1] / a[2]).toFixed(4)]); a = [0, 0, 0]; } } return { m, curve }; }
const one = train(1, 4, SEED, STEPS), two = train(2, 2, SEED, STEPS);
const long = train(1, 4, SEED, STEPS * 5);
const KEYS = ['0.0', '0.1', '1.0', '1.1'], ev = (m, off) => TL.evaluate(m, TEST, NTEST, off);
const X = [0, 5, 9, 2, 12, 7, 0, 5, 9, 2, 12, 7], c = TL.forward(two.m, X), n = X.length;
const heat = []; for (let l = 0; l < 2; l++) for (let h = 0; h < 2; h++) heat.push(Array.from({ length: n }, (_, i) => Array.from({ length: i + 1 }, (_, j) => +c.A[l][h][i * n + j].toFixed(4))));
// 「看一遍就会」：n 个互不相同的随机字母，再问其中一个（不是最后一个），猜它后面跟的是谁
function ask(m, N, clear) { const r = TL.rng(77); let ok = 0, sp = 0; for (let b = 0; b < N; b++) { const k = 5 + Math.floor(r() * 9), s = TL.draw(r, k), q = Math.floor(r() * (k - 1)), x = clear ? [s[q]] : s.concat([s[q]]), p = TL.probs(TL.forward(m, x), x.length - 1, 16); sp += p[s[q + 1]]; if (TL.top(p) === s[q + 1]) ok++; } return [ok / N, sp / N]; }
// 一层模型把概率给了谁：上文出现过的字母合计多少
function seen(m, N) { const r = TL.rng(78); let s = 0, ct = 0; for (let b = 0; b < N; b++) { const t = TL.sample(r), f = TL.forward(m, t.x); for (let i = t.n; i < 25; i++) { const p = TL.probs(f, i, 16); for (let w = 0; w < t.n; w++) s += p[t.x[w]]; ct++; } } return s / ct; }
// 一层模型怎么猜：按「几个字母一轮」分开考，记下猜对的比例，以及它写的字母上次出现在往回数第几格
function byLen(m, N) { const r = TL.rng(79), o = {}; for (let n = 5; n <= 13; n++) { let ok = 0, ct = 0; const back = Array(26).fill(0); for (let b = 0; b < N; b++) { const a = TL.draw(r, n), x = Array.from({ length: 26 }, (_, i) => a[i % n]), f = TL.forward(m, x); for (let i = n; i < 25; i++) { const t = TL.top(TL.probs(f, i, 16)); if (t === x[i + 1]) ok++; let k = 0; while (k <= i && x[i - k] !== t) k++; if (k <= i) back[k]++; ct++; } } o[n] = [ok / ct, back.map((v) => +(v / ct).toFixed(4))]; } return o; }
// 只给一个字母、没有上文：两层模型是不是把这个字母原样再写一遍（16 个字母里有几个这样）
const selfOnly = (m) => Array.from({ length: 16 }, (_, v) => (TL.top(TL.probs(TL.forward(m, [v]), 0, 16)) === v ? 1 : 0)).reduce((a, v) => a + v, 0);
const others = {}; for (const seed of [2, 3, 4, 5, 6]) { const a = train(1, 4, seed, STEPS), b = train(2, 2, seed, STEPS); others[seed] = { one: ev(a.m), two: ev(b.m), scores: TL.scores(b.m, TEST, 200), off: KEYS.map((k) => ev(b.m, { [k]: 1 })[1]), offL1: ev(b.m, { '0.0': 1, '0.1': 1 })[1] }; }
const out = {
  seed: SEED, steps: STEPS, every: EVERY, params: [TL.count(one.m), TL.count(two.m)],
  curve1: one.curve, curve2: two.curve, test1: ev(one.m), test2: ev(two.m), long1: ev(long.m), seen1: seen(one.m, NTEST),
  scores: TL.scores(two.m, TEST, NTEST), scoresOff: TL.scores(two.m, TEST, NTEST, { '0.0': 1 }),
  off: Object.fromEntries(KEYS.map((k) => [k, ev(two.m, { [k]: 1 })])), offL1: ev(two.m, { '0.0': 1, '0.1': 1 }), offL2: ev(two.m, { '1.0': 1, '1.1': 1 }),
  heatX: X, heat, ask: ask(two.m, 2000), askClear: ask(two.m, 2000, true), selfOnly: selfOnly(two.m), oneLen: byLen(one.m, 400), others,
};
writeFileSync(join(HERE, 'trained.json'), JSON.stringify(out));
const pre = { seed: SEED, steps: STEPS, every: EVERY, curve1: one.curve, curve2: two.curve, test1: out.test1[1], test2: out.test2[1], scores: out.scores, ask: [out.ask[0], out.askClear[0]], w: TL.pack(two.m) };
writeFileSync(join(LAB, 'model.js'), '/* 由 labs-src/two-layer-induction/train.mjs 生成：种子 1 训好的两层模型和两条损失曲线 */\nwindow.PRE=' + JSON.stringify(pre) + ';\n');
const { curve1, curve2, heat: _h, others: ot, oneLen: _n, ...show } = out; console.log(JSON.stringify(show)); console.log(curve1.map((v) => v[1]).join(' ')); console.log(curve2.map((v) => v[1]).join(' ')); console.log(JSON.stringify(ot));
