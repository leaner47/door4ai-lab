// 从实验页抽出 CORE 计算核心，在 node 里按默认控件值跑一遍，输出正文引用的实验读数（JSON）。
// 由 toy.py 调用；单独跑：node labs-src/model-evaluation/lab_numbers.mjs
import { readFileSync } from 'node:fs';
const page = readFileSync(new URL('../../public/labs/model-evaluation/index.html', import.meta.url), 'utf8');
const core = page.slice(page.indexOf('/*CORE*/'), page.indexOf('/*ENDCORE*/'));
const area = (id) => page.match(new RegExp(`<textarea id="${id}"[^>]*>([^<]*)<`))[1];
const f = new Function(core + `;return { TOY, run1, sim2, run3, sim4, eloOf, judge, passAtK, expMax, binomCdf, mean, sdev, se6 };`)();
const r1 = f.run1(area('tr1'), area('te1'), 0.1);
const s1 = f.sim2(0.3, 1, 100), s10 = f.sim2(0.3, 10, 100), r3 = f.run3(), e4 = f.sim4(0.6, 500, 16, 1);
const rule = (r) => ['a', 'b'].map((k) => f.TOY.quiz.map((q) => +f.judge(q, q[k], r)));
console.log(JSON.stringify({
  ngram: r1.res.map((r) => ({ n: r.n, train: r.trainPPL, test: r.testPPL })), V: r1.V,
  once: [s1.lo95, s1.hi95, s1.sd1], ten: [s10.lo95, s10.hi95], passk: [s10.truth[0], s10.truth[4]],
  leak: r3.map((r) => ({ c: r.c, pub: r.pub.acc, priv: r.priv.acc, ppub: r.pub.ppl, ppriv: r.priv.ppl })),
  elo: { truth: f.eloOf(0.6), final: e4.finals[0], sd: f.sdev(e4.finals), lo: e4.lo95, hi: e4.hi95, wins: e4.wins0 },
  judge: { strict: rule({}), norm: rule({ norm: true }), contain: rule({ contain: true }), num: rule({ num: true }), len: rule({ contain: true, len: true }), all3: rule({ norm: true, contain: true, num: true }) },
}));
