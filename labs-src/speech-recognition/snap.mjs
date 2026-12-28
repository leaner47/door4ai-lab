// 供 toy.py 调用：跑一遍 core.js 里的小网络训练，把几个时刻的快照打成 JSON；并用同一份代码算一遍正文的小例子，给 toy.py 核对
import { readFileSync } from 'node:fs';
const C = new Function(readFileSync(new URL('core.js', import.meta.url), 'utf8') + ';return Core')();
const at = process.argv[2].split(',').map(Number), S = C.setup(C.SEED), show = C.clip(C.rng(C.SHOW)), snaps = [];
for (let s = 0; s <= Math.max(...at); s++) { if (at.includes(s)) { const P = C.forward(S.M.w, show.F).P; snaps.push({ step: s, loss: S.loss, P, greedy: C.greedy(P), ...C.test(S.M.w, S.exam) }); } C.advance(S); }
const P = [[.1, .8, .1], [.3, .5, .2], [.2, .2, .6], [.5, .1, .4]];
// 对照：完全不听声音，每一帧都给同一组固定概率，200 段的平均损失能低到多少
const pool = C.setup(C.SEED).pool, flat = (b) => { const row = [b, (1 - b) / 3, (1 - b) / 3, (1 - b) / 3]; let L = 0; for (const c of pool) L += C.shares(Array(C.TT).fill(row), c.text).loss; return L / pool.length; };
let best = [Infinity, 0]; for (let b = 50; b < 100; b++) { const L = flat(b / 100); if (L < best[0]) best = [L, b / 100]; }
console.log(JSON.stringify({ flat: { even: flat(.25), best }, snaps, text: show.text, spans: show.spans, TT: C.TT, NP: C.NP, toy: { table: C.table(P, [1, 2]), shares: C.shares(P, [1, 2]), wer: C.align([...'明天下午三点见'], [...'天下五三点钟见']) } }));
