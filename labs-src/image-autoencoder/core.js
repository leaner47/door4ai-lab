/* 自编码器一讲的计算核心：实验页（由 toy.py 内联进 index.html）与 node 脚本 train.mjs 共用同一份代码。
   所有结果都是当场算出来的；随机数用固定种子，所以同一档设置每次训练的结果相同。 */
const AE = (() => {
  /* ———— 随机数：mulberry32 + Box–Muller ———— */
  function rng(seed) {
    let a = seed >>> 0, spare = null;
    const u = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const n = () => { if (spare !== null) { const s = spare; spare = null; return s; } let x = 0; while (x === 0) x = u(); const y = u(), r = Math.sqrt(-2 * Math.log(x)); spare = r * Math.sin(2 * Math.PI * y); return r * Math.cos(2 * Math.PI * y); };
    return { u, n };
  }

  /* ———— 8 × 8 的小图：暗底上一个亮斑。像素从 −1（黑）到 1（白），(cx, cy) 是亮斑中心，s 是大小 ———— */
  const SIDE = 8, D = 64;
  function blob(cx, cy, s) {
    const o = new Float64Array(D);
    for (let r = 0; r < SIDE; r++) for (let c = 0; c < SIDE; c++) o[r * SIDE + c] = -1 + 2 * Math.exp(-((c - cx) ** 2 + (r - cy) ** 2) / (2 * s * s));
    return o;
  }
  /* 数据 A：左右位置、上下位置、大小三样都在变（实验 02）；数据 B：大小固定，只有位置在变（实验 03） */
  function dataA(n, seed) { const R = rng(seed); return Array.from({ length: n }, () => { const f = [1 + 5 * R.u(), 1 + 5 * R.u(), 0.9 + 1.1 * R.u()]; const x = blob(...f); x.f = f; return x; }); }
  const S_B = 1.2;
  function dataB(n, seed) { const R = rng(seed); return Array.from({ length: n }, () => { const f = [1 + 5 * R.u(), 1 + 5 * R.u()]; const x = blob(f[0], f[1], S_B); x.f = f; return x; }); }

  /* ———— 自编码器：64 → 32（tanh）→ k → 32（tanh）→ 64。beta > 0 时是 VAE：编码器给每个数输出中心 μ 和 ln σ²，
     损失 = 每张图的平方误差之和 + beta × KL。手写反向传播，Adam。 ———— */
  const H = 32;
  function lin(ni, no, R) { const W = new Float64Array(ni * no), s = 1 / Math.sqrt(ni); for (let i = 0; i < W.length; i++) W[i] = R.n() * s; const z = () => new Float64Array(ni * no), v = () => new Float64Array(no); return { ni, no, W, b: v(), gW: z(), gb: v(), mW: z(), vW: z(), mb: v(), vb: v() }; }
  function fwd(L, x, y) { const { ni, no, W, b } = L; for (let j = 0, o = 0; j < no; j++, o += ni) { let s = b[j]; for (let i = 0; i < ni; i++) s += W[o + i] * x[i]; y[j] = s; } return y; }
  function bwd(L, x, gy, gx) { const { ni, no, W, gW, gb } = L; if (gx) gx.fill(0); for (let j = 0, o = 0; j < no; j++, o += ni) { const g = gy[j]; gb[j] += g; for (let i = 0; i < ni; i++) { gW[o + i] += g * x[i]; if (gx) gx[i] += g * W[o + i]; } } return gx; }
  function make(k, beta, seed) {
    const R = rng(seed), q = beta > 0 ? 2 * k : k, v = (n) => new Float64Array(n);
    return { k, beta, R, t: 0, L: [lin(D, H, R), lin(H, q, R), lin(k, H, R), lin(H, D, R)], h1: v(H), q: v(q), z: v(k), e: v(k), s: v(k), h2: v(H), y: v(D), gy: v(D), gh2: v(H), gz: v(k), gq: v(q), gh1: v(H) };
  }
  const tanh = (h) => { for (let i = 0; i < h.length; i++) h[i] = Math.tanh(h[i]); return h; };
  function encode(m, x) { return Float64Array.from(fwd(m.L[1], tanh(fwd(m.L[0], x, new Float64Array(H))), new Float64Array(m.q.length))); }   // 前 k 个是中心 μ
  function decode(m, z) { return fwd(m.L[3], tanh(fwd(m.L[2], z, new Float64Array(H))), new Float64Array(D)); }
  function step(m, batch, lr) {
    const { L, k, beta, h1, q, z, e, s, h2, y, gy, gh2, gz, gq, gh1 } = m, B = batch.length; let rec = 0, kl = 0;
    for (const l of L) { l.gW.fill(0); l.gb.fill(0); }
    for (const x of batch) {
      tanh(fwd(L[0], x, h1)); fwd(L[1], h1, q);
      for (let i = 0; i < k; i++) { if (beta > 0) { s[i] = Math.exp(0.5 * q[k + i]); e[i] = m.R.n(); z[i] = q[i] + s[i] * e[i]; kl += 0.5 * (q[i] * q[i] + s[i] * s[i] - 1 - q[k + i]); } else z[i] = q[i]; }
      tanh(fwd(L[2], z, h2)); fwd(L[3], h2, y);
      for (let i = 0; i < D; i++) { const d = y[i] - x[i]; rec += d * d; gy[i] = 2 * d / B; }
      bwd(L[3], h2, gy, gh2); for (let i = 0; i < H; i++) gh2[i] *= 1 - h2[i] * h2[i];
      bwd(L[2], z, gh2, gz);
      for (let i = 0; i < k; i++) { gq[i] = gz[i]; if (beta > 0) { gq[i] += beta * q[i] / B; gq[k + i] = 0.5 * gz[i] * e[i] * s[i] + 0.5 * beta * (s[i] * s[i] - 1) / B; } }
      bwd(L[1], h1, gq, gh1); for (let i = 0; i < H; i++) gh1[i] *= 1 - h1[i] * h1[i];
      bwd(L[0], x, gh1, null);
    }
    m.t++; const c1 = 1 - Math.pow(0.9, m.t), c2 = 1 - Math.pow(0.999, m.t);
    for (const l of L) for (const [P, G, M, V] of [[l.W, l.gW, l.mW, l.vW], [l.b, l.gb, l.mb, l.vb]]) for (let i = 0; i < P.length; i++) { M[i] = 0.9 * M[i] + 0.1 * G[i]; V[i] = 0.999 * V[i] + 0.001 * G[i] * G[i]; P[i] -= lr * (M[i] / c1) / (Math.sqrt(V[i] / c2) + 1e-8); }
    return { rec: rec / B, kl: kl / B };
  }
  /* 一次训练：每步随机取 32 张，学习率分三段。run(n) 往前走 n 步 */
  function trainer(X, k, beta, T, seed) {
    const m = make(k, beta, seed), R = rng(seed + 100), batch = new Array(32); let i = 0;
    return { m, T, get i() { return i; }, get done() { return i >= T; }, run(n) { for (; n > 0 && i < T; n--, i++) { for (let j = 0; j < 32; j++) batch[j] = X[Math.floor(R.u() * X.length)]; step(m, batch, 0.004 * (i < T * 0.6 ? 1 : i < T * 0.85 ? 0.4 : 0.1)); } return m; } };
  }
  const mse = (a, b) => { let s = 0; for (let i = 0; i < D; i++) s += (a[i] - b[i]) ** 2; return s / D; };       // 平均每个像素的平方误差
  const recErr = (m, X) => X.reduce((s, x) => s + mse(decode(m, encode(m, x)), x), 0) / X.length;

  /* ———— 只用一次矩阵乘法（没有 tanh）的最好结果：逐个找「剩下的误差里最主要的方向」 ———— */
  function linearBest(X, V, kmax) {
    const mean = new Float64Array(D); for (const x of X) for (let i = 0; i < D; i++) mean[i] += x[i] / X.length;
    const sub = (S) => S.map((x) => Float64Array.from(x, (v, i) => v - mean[i])), E = sub(X), F = sub(V), R = rng(1), out = [];
    const err = () => F.reduce((s, y) => s + y.reduce((a, v) => a + v * v, 0), 0) / F.length / D; out.push(err());
    for (let k = 1; k <= kmax; k++) {
      let u = Float64Array.from({ length: D }, () => R.n());
      for (let it = 0; it < 200; it++) { const w = new Float64Array(D); for (const y of E) { let p = 0; for (let i = 0; i < D; i++) p += y[i] * u[i]; for (let i = 0; i < D; i++) w[i] += p * y[i]; } const n = Math.hypot(...w); u = w.map((v) => v / n); }
      for (const S of [E, F]) for (const y of S) { let p = 0; for (let i = 0; i < D; i++) p += y[i] * u[i]; for (let i = 0; i < D; i++) y[i] -= p * u[i]; }
      out.push(err());
    }
    return out;
  }

  /* ———— 解出来的图像不像「一个亮斑」：和所有位置的标准亮斑比，取最小的平均平方误差 ———— */
  let G = null;
  function likeness(y) { if (!G) { G = []; for (let a = 0; a <= 28; a++) for (let b = 0; b <= 28; b++) G.push(blob(a / 4, b / 4, S_B)); } let best = 1e9; for (const g of G) { const d = mse(y, g); if (d < best) best = d; } return best; }
  const OK_B = 0.03;                                         // 小于它就算「像训练图」

  /* ———— 码本：点和码字都是两个数 ———— */
  const d2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2;
  const nearest = (p, C) => { let k = 0; for (let i = 1; i < C.length; i++) if (d2(p, C[i]) < d2(p, C[k])) k = i; return k; };
  const scatter = (K, seed) => { const R = rng(seed); return Array.from({ length: K }, () => [2 * R.u() - 1, 2 * R.u() - 1]); };
  function cbStep(P, C, frac) {                              // 每个码字往挑中它的点的平均位置挪 frac；没人挑的不动
    const S = C.map(() => [0, 0, 0]); for (const p of P) { const s = S[nearest(p, C)]; s[0] += p[0]; s[1] += p[1]; s[2]++; }
    return C.map((c, k) => S[k][2] ? [c[0] + frac * (S[k][0] / S[k][2] - c[0]), c[1] + frac * (S[k][1] / S[k][2] - c[1])] : c.slice());
  }
  const cbErr = (P, C) => P.reduce((s, p) => s + d2(p, C[nearest(p, C)]), 0) / P.length;
  const cbUsed = (P, C) => new Set(P.map((p) => nearest(p, C))).size;
  /* 实验 04 的图：16 × 16，一个打着光的球放在桌面上 */
  function picture() {
    const o = [];
    for (let r = 0; r < 16; r++) { const row = []; for (let c = 0; c < 16; c++) {
      let v = r < 11 ? -0.05 - 0.035 * r : 0.25 - 0.03 * (r - 11);                          // 墙和桌面
      const sx = (c - 9.6) / 5.2, sy = (r - 12.6) / 1.3; if (sx * sx + sy * sy < 1) v = -0.75;  // 影子
      const x = (c - 7.2) / 4.9, y = (r - 7.6) / 4.9, q = x * x + y * y;
      if (q < 1) { const z = Math.sqrt(1 - q); v = -0.8 + 1.75 * Math.max(0, (-0.5 * x - 0.6 * y + 0.62 * z) / Math.hypot(0.5, 0.6, 0.62)); }
      row.push(Math.max(-1, Math.min(1, v))); } o.push(row); }
    return o;
  }
  const blocks = (img) => { const P = []; for (const row of img) for (let c = 0; c < row.length; c += 2) P.push([row[c], row[c + 1]]); return P; };

  /* ———— 一个编号接一个编号地写：8 × 8 的图切成 1 × 2 的块，32 个编号；0 左亮 1 右亮 2 全亮 3 全暗 ———— */
  const code = (a, b) => (a ? (b ? 2 : 0) : (b ? 1 : 3));
  function rects() {                                          // 全部「一个实心长方形」：宽和高都不小于 3
    const all = [];
    for (let x0 = 0; x0 < 8; x0++) for (let x1 = x0 + 2; x1 < 8; x1++) for (let y0 = 0; y0 < 8; y0++) for (let y1 = y0 + 2; y1 < 8; y1++) {
      const s = []; for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c += 2) { const on = (q) => r >= y0 && r <= y1 && q >= x0 && q <= x1; s.push(code(on(c), on(c + 1))); } all.push(s);
    }
    return all;
  }
  function lmData(n, seed) { const all = rects(), R = rng(seed), idx = all.map((_, i) => i); for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(R.u() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; } return { all, train: idx.slice(0, n).map((i) => all[i]) }; }
  const ctx = (s, i, n) => { let k = (i & 3) + ':'; for (let j = 1; j <= n; j++) k += i - j >= 0 ? s[i - j] : 'E'; return k; };
  function lmFit(train, nmax) { const T = []; for (let n = 0; n <= nmax; n++) { const t = {}; for (const s of train) for (let i = 0; i < 32; i++) { const k = ctx(s, i, n); (t[k] = t[k] || [0, 0, 0, 0])[s[i]]++; } T.push(t); } return T; }
  function lmNext(T, s, i, n) { for (let m = n; m >= 0; m--) { const c = T[m][ctx(s, i, m)]; if (c) { const S = c[0] + c[1] + c[2] + c[3]; return { p: c.map((v) => v / S), n: m, c }; } } return null; }   // 没见过的前文就少看一个
  function draw(p, R) { let u = R.u(), k = 0; while (k < 3 && u >= p[k]) { u -= p[k]; k++; } while (p[k] === 0 && k > 0) k--; return k; }
  function lmWrite(T, n, R) { const s = []; for (let i = 0; i < 32; i++) s.push(draw(lmNext(T, s, i, n).p, R)); return s; }
  function lmLoss(T, train, n) { let L = 0; for (const s of train) for (let i = 0; i < 32; i++) L -= Math.log(lmNext(T, s, i, n).p[s[i]]); return L / train.length / 32; }

  return { rng, SIDE, D, H, blob, dataA, dataB, S_B, OK_B, make, encode, decode, step, trainer, mse, recErr, linearBest, likeness, nearest, d2, scatter, cbStep, cbErr, cbUsed, picture, blocks, code, rects, lmData, lmFit, lmNext, draw, lmWrite, lmLoss };
})();
if (typeof module !== 'undefined') module.exports = AE;
