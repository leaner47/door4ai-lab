/* 「拆开模型看」一讲的计算核心：实验页和 labs-src/superposition-sae/toy.py（经 run_core.mjs）共用这一份，
   所以文章里的训练结果和实验默认读数是同一次计算。 */
(function (root) {
  'use strict';
  // 可复现的随机数（mulberry32）
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  // Adam（梯度下降那一讲讲过的更新方法）
  function adam(n, lr) { const m = new Float64Array(n), v = new Float64Array(n); let t = 0; return (p, g) => { t++; const c1 = 1 - Math.pow(0.9, t), c2 = 1 - Math.pow(0.999, t); for (let i = 0; i < n; i++) { m[i] = 0.9 * m[i] + 0.1 * g[i]; v[i] = 0.999 * v[i] + 0.001 * g[i] * g[i]; p[i] -= lr * (m[i] / c1) / (Math.sqrt(v[i] / c2) + 1e-8); } }; }
  const rad = Math.PI / 180, relu = (z) => (z > 0 ? z : 0);
  // 三个真方向：手机 0°、粮食 120°、汽车 240°
  const U = [[1, 0], [-0.5, Math.sqrt(3) / 2], [-0.5, -Math.sqrt(3) / 2]];
  // 只存前两个：手机、粮食各占一根轴，汽车不存
  const U2 = [[1, 0], [0, 1], [0, 0]];
  const store = (s, D) => [0, 1].map((k) => D.reduce((a, d, i) => a + s[i] * d[k], 0));
  const readRaw = (h, D) => D.map((d) => d[0] * h[0] + d[1] * h[1]);

  /* ---------- 玩具一：n 个特征塞进 2 个数，箭头和偏置都靠训练 ---------- */
  const PACK_A = 2000, PACK_B = 1000;
  function packInit(o) {
    const r = rng(o.seed), n = o.n, P = new Float64Array(3 * n);
    for (let i = 0; i < n; i++) { const a = 2 * Math.PI * r(), l = 0.1 + 0.2 * r(); P[2 * i] = l * Math.cos(a); P[2 * i + 1] = l * Math.sin(a); }
    return { n, p: o.p, imp: Array.from({ length: n }, (_, i) => Math.pow(0.9, i)), P, r, opt: adam(3 * n, 0.02), step: 0, total: PACK_A + PACK_B, loss: NaN };
  }
  function packStep(S, k) {
    const { n, p, imp, P, r } = S, B = 256, g = new Float64Array(3 * n), s = new Float64Array(n), e = new Float64Array(n);
    for (let q = 0; q < k && S.step < S.total; q++) {
      if (S.step === PACK_A) S.opt = adam(3 * n, 0.003);
      g.fill(0); let L = 0;
      for (let b = 0; b < B; b++) {
        let hx = 0, hy = 0;
        for (let i = 0; i < n; i++) { s[i] = r() < p ? r() : 0; hx += s[i] * P[2 * i]; hy += s[i] * P[2 * i + 1]; }
        let gx = 0, gy = 0;
        for (let i = 0; i < n; i++) {
          const z = hx * P[2 * i] + hy * P[2 * i + 1] + P[2 * n + i], d = relu(z) - s[i]; L += imp[i] * d * d;
          const on = z > 0 ? 2 * imp[i] * d : 0; e[i] = on; g[2 * i] += on * hx; g[2 * i + 1] += on * hy; g[2 * n + i] += on; gx += on * P[2 * i]; gy += on * P[2 * i + 1];
        }
        for (let i = 0; i < n; i++) if (s[i]) { g[2 * i] += gx * s[i]; g[2 * i + 1] += gy * s[i]; }
      }
      for (let i = 0; i < 3 * n; i++) g[i] /= B;
      S.opt(P, g); S.step++; S.loss = L / B;
    }
  }
  const packArrows = (S) => Array.from({ length: S.n }, (_, i) => ({ x: S.P[2 * i], y: S.P[2 * i + 1], len: Math.hypot(S.P[2 * i], S.P[2 * i + 1]), deg: Math.atan2(S.P[2 * i + 1], S.P[2 * i]) / rad, b: S.P[2 * S.n + i] }));

  /* ---------- 玩具二：一堆点，和从点里找方向的稀疏自编码器 ---------- */
  // 每个特征以概率 p 出现，出现时强度在 0 到 1 之间随机；三个都没出现的点丢掉不要
  function makePoints(seed, p, N) { const r = rng(seed), D = []; while (D.length < N) { const s = [0, 0, 0].map(() => (r() < p ? r() : 0)); if (!s.some((v) => v > 0)) continue; D.push({ h: store(s, U), s }); } return D; }
  const SAE_A = 1500, SAE_B = 800;
  // 参数：编码 w（2M）、偏置 b（M）、还原箭头 d（2M，长度固定为 1）
  function saeInit(M, seed, lam) {
    const r = rng(seed), P = new Float64Array(5 * M);
    for (let j = 0; j < M; j++) { const a = 2 * Math.PI * r(); P[2 * j] = P[3 * M + 2 * j] = Math.cos(a); P[2 * j + 1] = P[3 * M + 2 * j + 1] = Math.sin(a); }
    return { M, lam, P, r, opt: adam(5 * M, 0.02), step: 0, total: SAE_A + SAE_B };
  }
  const encode = (S, h) => Array.from({ length: S.M }, (_, j) => relu(h[0] * S.P[2 * j] + h[1] * S.P[2 * j + 1] + S.P[2 * S.M + j]));
  const decode = (S, f) => [0, 1].map((k) => f.reduce((a, v, j) => a + v * S.P[3 * S.M + 2 * j + k], 0));
  function saeStep(S, D, k) {
    const { M, P, r, lam } = S, g = new Float64Array(5 * M), f = new Float64Array(M), o = 3 * M;
    for (let q = 0; q < k && S.step < S.total; q++) {
      if (S.step === SAE_A) S.opt = adam(5 * M, 0.003);
      const B = S.step < SAE_A ? 64 : 128; g.fill(0);
      for (let b = 0; b < B; b++) {
        const h = D[Math.floor(r() * D.length)].h; let x = 0, y = 0;
        for (let j = 0; j < M; j++) { f[j] = relu(h[0] * P[2 * j] + h[1] * P[2 * j + 1] + P[2 * M + j]); x += f[j] * P[o + 2 * j]; y += f[j] * P[o + 2 * j + 1]; }
        const ex = x - h[0], ey = y - h[1];
        for (let j = 0; j < M; j++) { if (f[j] <= 0) continue; const df = 2 * (ex * P[o + 2 * j] + ey * P[o + 2 * j + 1]) + lam; g[2 * j] += df * h[0]; g[2 * j + 1] += df * h[1]; g[2 * M + j] += df; g[o + 2 * j] += 2 * ex * f[j]; g[o + 2 * j + 1] += 2 * ey * f[j]; }
      }
      for (let i = 0; i < 5 * M; i++) g[i] /= B;
      for (let j = 0; j < M; j++) { const a = o + 2 * j, t = g[a] * P[a] + g[a + 1] * P[a + 1]; g[a] -= t * P[a]; g[a + 1] -= t * P[a + 1]; }
      S.opt(P, g);
      for (let j = 0; j < M; j++) { const a = o + 2 * j, l = Math.hypot(P[a], P[a + 1]); P[a] /= l; P[a + 1] /= l; }
      S.step++;
    }
  }
  const cells = (S) => Array.from({ length: S.M }, (_, j) => ({ w: [S.P[2 * j], S.P[2 * j + 1]], b: S.P[2 * S.M + j], d: [S.P[3 * S.M + 2 * j], S.P[3 * S.M + 2 * j + 1]], deg: Math.atan2(S.P[3 * S.M + 2 * j + 1], S.P[3 * S.M + 2 * j]) / rad }));
  const angle = (a, b) => Math.acos(Math.max(-1, Math.min(1, (a[0] * b[0] + a[1] * b[1]) / Math.hypot(...a) / Math.hypot(...b)))) / rad;
  function saeEval(S, D) {
    let err = 0, lit = 0, none = 0, pow = 0; const cnt = new Array(S.M).fill(0), multi = new Array(S.M).fill(0);
    for (const q of D) { const f = encode(S, q.h), g = decode(S, f); let n = 0; const two = q.s.filter((v) => v > 0).length > 1; f.forEach((v, j) => { if (v > 1e-9) { n++; cnt[j]++; if (two) multi[j]++; } }); lit += n; if (!n) none++; err += (g[0] - q.h[0]) ** 2 + (g[1] - q.h[1]) ** 2; pow += q.h[0] ** 2 + q.h[1] ** 2; }
    const cs = cells(S), N = D.length;
    const near = U.map((u) => { let best = 0, a = 1e9; cs.forEach((c, j) => { const t = angle(u, c.d); if (cnt[j] > 0 && t < a) { a = t; best = j; } }); return { cell: best, deg: a }; });
    return { err: err / N, rel: err / pow, lit: lit / N, none: none / N, frac: cnt.map((c) => c / N), multi: multi.map((m, j) => (cnt[j] ? m / cnt[j] : 0)), near, cells: cs };
  }
  function saeTrain(M, seed, lam, D) { const S = saeInit(M, seed, lam); saeStep(S, D, S.total); return S; }

  /* ---------- 给定几支长度为 1 的箭头，把一个点拆成最省的几格 ----------
     最小化 |h − Σ f_j d_j|² + λ Σ f_j，f_j ≥ 0。平面上最多亮两格就够，逐个组合试。 */
  function split(h, dict, lam) {
    const M = dict.length, dot = (a, b) => a[0] * b[0] + a[1] * b[1]; let best = null;
    const tryF = (f) => { const g = [0, 1].map((k) => f.reduce((a, v, j) => a + v * dict[j][k], 0)), err = (g[0] - h[0]) ** 2 + (g[1] - h[1]) ** 2, sum = f.reduce((a, b) => a + b, 0), L = err + lam * sum; if (!best || L < best.L - 1e-12) best = { f, g, err, sum, L, lit: f.filter((v) => v > 1e-9).length }; };
    tryF(new Array(M).fill(0));
    for (let i = 0; i < M; i++) {
      const c = dot(dict[i], h) - lam / 2; if (c > 0) { const f = new Array(M).fill(0); f[i] = c; tryF(f); }
      for (let j = i + 1; j < M; j++) { const G = dot(dict[i], dict[j]), det = 1 - G * G; if (det < 1e-9) continue; const a = dot(dict[i], h) - lam / 2, b = dot(dict[j], h) - lam / 2, fi = (a - G * b) / det, fj = (b - G * a) / det; if (fi > 0 && fj > 0) { const f = new Array(M).fill(0); f[i] = fi; f[j] = fj; tryF(f); } }
    }
    return best;
  }
  const softmax = (z) => { const m = Math.max(...z), e = z.map((v) => Math.exp(v - m)), s = e.reduce((a, b) => a + b, 0); return e.map((v) => v / s); };
  root.Core = { rng, adam, U, U2, store, readRaw, relu, packInit, packStep, packArrows, makePoints, saeInit, saeStep, saeEval, saeTrain, encode, decode, cells, angle, split, softmax };
})(typeof globalThis !== 'undefined' ? globalThis : this);
