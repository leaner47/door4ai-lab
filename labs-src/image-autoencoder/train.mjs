/* 用实验页同一份 core.js 把文章里要引用的训练结果跑一遍，写到 train.json。
   运行：node labs-src/image-autoencoder/train.mjs   （约 1 min） */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = dirname(fileURLToPath(import.meta.url));
const AE = new Function(readFileSync(join(HERE, 'core.js'), 'utf8').replace(/if \(typeof module[^\n]*\n?/, '') + ';return AE')();
const r3 = (v) => Math.round(v * 1000) / 1000, img = (y) => Array.from(y, r3), out = {};

// 实验 02：窄腰留几个数
const X = AE.dataA(256, 7), V = AE.dataA(100, 8), KS = [1, 2, 3, 4, 8, 16];
out.linear = AE.linearBest(X, V, 16); out.net = {}; out.show = V.slice(0, 3).map(img); out.recon = {};
for (const k of KS) { const t = AE.trainer(X, k, 0, 1200, 3); t.run(1200); out.net[k] = AE.recErr(t.m, V); out.recon[k] = V.slice(0, 3).map((x) => img(AE.decode(t.m, AE.encode(t.m, x)))); }

// 实验 03：那一项的力度 β
const XB = AE.dataB(200, 7); out.vae = {};
for (const seed of [3, 4, 5]) for (const beta of [0, 0.05, 0.3, 1, 3]) {
  const t = AE.trainer(XB, 2, beta, 1500, seed); t.run(1500); const m = t.m, Q = XB.map((x) => AE.encode(m, x)), n = XB.length;
  const mean = [0, 1].map((j) => Q.reduce((s, q) => s + q[j], 0) / n), sd = [0, 1].map((j) => Math.sqrt(Q.reduce((s, q) => s + (q[j] - mean[j]) ** 2, 0) / n));
  const sig = beta ? Q.reduce((s, q) => s + Math.exp(0.5 * q[2]) + Math.exp(0.5 * q[3]), 0) / n / 2 : 0;
  const R = AE.rng(99); let ok = 0; const samp = []; for (let i = 0; i < 300; i++) { const z = [R.n(), R.n()], y = AE.decode(m, z), l = AE.likeness(y); if (l < AE.OK_B) ok++; if (i < 8) samp.push({ z: z.map(r3), y: img(y), ok: l < AE.OK_B }); }
  out.vae[`${seed}_${beta}`] = { rec: AE.recErr(m, XB), mean, sd, sig, ok: ok / 300, ...(seed === 3 ? { q: Q.map((q) => [r3(q[0]), r3(q[1])]), f: XB.map((x) => x.f.map(r3)), samp } : {}) };
}

// 实验 04：码本大小
const P = AE.blocks(AE.picture()); out.cb = {};
for (const K of [1, 2, 4, 8, 16, 32]) { let C = AE.scatter(K, 2); for (let i = 0; i < 60; i++) C = AE.cbStep(P, C, 0.5); out.cb[K] = { err: AE.cbErr(P, C), used: AE.cbUsed(P, C) }; }

// 实验 05：看前面几个编号
const { train, all } = AE.lmData(100, 5), T = AE.lmFit(train, 8), okSet = new Set(all.map((s) => s.join(''))), trSet = new Set(train.map((s) => s.join('')));
out.nAll = all.length; out.lm = {};
for (let n = 0; n <= 8; n++) { const R = AE.rng(21); let ok = 0, nw = 0; const show = []; for (let i = 0; i < 2000; i++) { const s = AE.lmWrite(T, n, R), k = s.join(''); if (okSet.has(k)) { ok++; if (!trSet.has(k)) nw++; } if (i < 6) show.push(k); } out.lm[n] = { loss: AE.lmLoss(T, train, n), ok: ok / 2000, nw: nw / 2000, show }; }

writeFileSync(join(HERE, 'train.json'), JSON.stringify(out));
const brief = (o) => JSON.stringify(o, (k, v) => (['q', 'f', 'samp', 'show', 'recon'].includes(k) ? undefined : typeof v === 'number' ? +v.toFixed(4) : v), 1);
console.log(brief(out));
