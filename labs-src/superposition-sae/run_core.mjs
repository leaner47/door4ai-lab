// 用实验页同一份计算核心（public/labs/superposition-sae/core.js）跑出文章要用的训练结果。
// 由 toy.py 调用：stdin 是参数 JSON，stdout 是结果 JSON。
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
vm.runInThisContext(readFileSync(new URL('../../public/labs/superposition-sae/core.js', import.meta.url), 'utf8'));
const C = globalThis.Core, A = JSON.parse(readFileSync(0, 'utf8'));
const pack = A.pack.ps.map((p) => { const S = C.packInit({ n: A.pack.n, p, seed: A.pack.seed }); C.packStep(S, S.total); return { p, arrows: C.packArrows(S) }; });
const D = C.makePoints(A.data.seed, A.data.p, A.data.N);
const count = [0, 0, 0, 0]; D.forEach((q) => count[q.s.filter((v) => v > 0).length]++);
const pick = (S) => { const E = C.saeEval(S, D); return { err: E.err, rel: E.rel, lit: E.lit, none: E.none, frac: E.frac, multi: E.multi, near: E.near, cells: E.cells }; };
const { M, seed, lam } = A.sae;
const snaps = A.sae.snaps.map((k) => { const S = C.saeInit(M, seed, lam); C.saeStep(S, D, k); return { step: S.step, ...pick(S) }; });
const lams = A.sae.lams.map((l) => ({ lam: l, ...pick(C.saeTrain(M, seed, l, D)) }));
const S = C.saeTrain(M, seed, lam, D);
let tot = 0, both = 0; for (const q of D) { const v = C.encode(S, q.h)[M - 1]; tot += v; if (q.s.filter((x) => x > 0).length > 1) both += v; }
const walk = A.sae.walk.map((s) => { const h = C.store(s, C.U), f = C.encode(S, h); return { s, h, f, g: C.decode(S, f) }; });
// 换 200 个起点各训练一次：三个特征都被单独一格对准、没有拆碎的有多少次
// 没做到的里面，某个真方向的两边 30° 以内各有一格在亮（一个特征拆给两格）的有多少次
let clean = 0, split2 = 0; const off = (d, t) => ((d - t + 540) % 360) - 180;
for (let s = 1; s <= 200; s++) { const E = C.saeEval(C.saeTrain(M, s, lam, D), D); if (E.near.every((n) => n.deg < 5) && new Set(E.near.map((n) => n.cell)).size === 3 && E.frac.filter((v) => v > 0.2).length === 3) { clean++; continue; } const live = E.cells.filter((_, j) => E.frac[j] > 0.05).map((c) => c.deg); if ([0, 120, 240].some((t) => live.some((d) => off(d, t) > 0 && off(d, t) < 30) && live.some((d) => off(d, t) < 0 && off(d, t) > -30))) split2++; }
console.log(JSON.stringify({ pack, points: D.map((q) => ({ h: q.h, k: q.s.filter((v) => v > 0).length })), count, final: pick(S), snaps, lams, share: both / tot, walk, clean, split2 }));
