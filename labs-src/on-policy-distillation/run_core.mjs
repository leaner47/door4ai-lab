// 在 node 里跑 core.js（和实验页同一份代码），把文章要用的训练结果打印成 JSON。toy.py 会调用它。
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'core.js'), 'utf8');
const C = new Function(src + ';return OPD;')();
const o = { T: C.T, S0: C.S0, TM: C.TM, TC: C.TC };
o.train = {}; for (const m of ['copy', 'show', 'grade', 'full']) o.train[m] = C.trainMany(m, 200, 200, 10, 0.1, 1);
o.fan = { one: Array.from({ length: 20 }, (_, i) => C.onePlace(1, 20, 1, C.rng(i + 1))), full: C.onePlace(0, 20, 1, C.rng(1)) };
o.step = C.onePlace(0, 12, 1, C.rng(1));
const M = (i) => [['m', C.TM, 1]], K = (i) => [['c', C.TC, 1]];
o.seq = C.twoTeachers((i) => (i < 50 ? M() : K()), 100, 1);
o.mix = C.twoTeachers(() => [['m', C.TM, 0.5], ['c', C.TC, 0.5]], 100, 1);
o.fix = C.twoTeachers((i) => (i < 50 ? M() : i < 100 ? K() : [['m', C.TM, 0.5], ['c', C.TC, 0.5]]), 150, 1);
o.onlyM = C.twoTeachers(() => [['m', C.TM, 0.5], ['c', C.TM, 0.5]], 100, 1);
const P = [0.48, 0.04, 0.48];
o.bestF = C.best((t) => C.kl(P, C.shape(t))); o.bestR = C.best((t) => C.kl(C.shape(1 - t), P));
o.bestR[1] = 1 - o.bestR[1];
console.log(JSON.stringify(o));
