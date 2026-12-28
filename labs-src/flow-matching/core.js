/* 流匹配一讲的计算核心：由 toy.py 内联进实验页 index.html；也可以在 node 里单独加载来核对数字。
   约定和扩散那一讲相同：t = 1 是噪声，t = 0 是图，x_t = (1 − t) x0 + t ε，速度 v = ε − x0。
   数据是「一个像素的图」：若干个固定的数 m，各占比例 w；噪声是标准正态。随机数用固定种子。 */
const FM = (() => {
  /* ———— 随机数：mulberry32 + Box–Muller ———— */
  function rng(seed) {
    let a = seed >>> 0;
    const u = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    let spare = null;
    const n = () => { if (spare !== null) { const s = spare; spare = null; return s; } let x = 0; while (x === 0) x = u(); const y = u(); const r = Math.sqrt(-2 * Math.log(x)); spare = r * Math.sin(2 * Math.PI * y); return r * Math.cos(2 * Math.PI * y); };
    return { u, n };
  }
  /* ———— 训练集：每张图只有一个像素 ———— */
  const DATA = {
    one: { name: '只有白图', imgs: [[1, 1]] },
    two: { name: '黑、白各半', imgs: [[-1, 0.5], [1, 0.5]] },
    skew: { name: '黑 80%、白 20%', imgs: [[-1, 0.8], [1, 0.2]] },
    four: { name: '黑、深灰、浅灰、白各四分之一', imgs: [[-1, .25], [-1 / 3, .25], [1 / 3, .25], [1, .25]] },
  };
  const pick = (data, R) => { let u = R.u(), k = 0; while (k < data.imgs.length - 1 && u > data.imgs[k][1]) { u -= data.imgs[k][1]; k++; } return data.imgs[k][0]; };

  /* ———— 经过 (x, t) 的每一条训练直线：要的噪声 ε = (x − (1 − t) m) / t，份额 ∝ w · e^(−ε²/2) ———— */
  function through(data, x, t) {
    const e = data.imgs.map(([m]) => (x - (1 - t) * m) / t), l = data.imgs.map(([, w], k) => Math.log(w) - e[k] * e[k] / 2);
    const M = Math.max(...l), ex = l.map((v) => Math.exp(v - M)), S = ex.reduce((a, b) => a + b, 0);
    return data.imgs.map(([m, w], k) => ({ m, w, eps: e[k], v: e[k] - m, r: ex[k] / S }));
  }
  const guess = (data, x, t) => through(data, x, t).reduce((s, L) => s + L.r * L.m, 0);      // 猜的图：x̂0 = Σ 份额 × 图
  const vel = (data, x, t) => (x - guess(data, x, t)) / t;                                    // 平均速度 v̂ = (x − x̂0) / t

  /* ———— 欧拉法：从 t = 1 到 0，走 N 步；f(x, t) 给速度；ts 可以自己指定 ———— */
  const times = (N, s = 1) => Array.from({ length: N + 1 }, (_, i) => { const u = 1 - i / N; return s * u / (1 + (s - 1) * u); });
  function euler(f, x, N, ts = times(N)) {
    const tr = [[1, x]];
    for (let i = 0; i < ts.length - 1; i++) { x = x - (ts[i] - ts[i + 1]) * f(x, ts[i]); tr.push([ts[i + 1], x]); }
    return tr;
  }
  const land = (f, x, N, ts) => { const tr = euler(f, x, N, ts); return tr[tr.length - 1][1]; };
  /* 步子取到非常小时的路（当作准确的路）：按 t 等分 M 小步的中点法，最后贴到猜的图上 */
  function path(data, x, M = 400) {
    const f = (a, t) => vel(data, a, t), tr = [[1, x]];
    for (let i = 0; i < M; i++) {
      const t = 1 - i / M, h = 1 / M;
      if (i === M - 1) { x = guess(data, x, t); } else { const k = f(x, t); x -= h * f(x - h / 2 * k, t - h / 2); }
      tr.push([1 - (i + 1) / M, x]);
    }
    return tr;
  }
  /* 落点离最近的一张图不到 tol 的比例 */
  const near = (data, xs, tol = 0.1) => xs.filter((x) => data.imgs.some(([m]) => Math.abs(x - m) < tol)).length / xs.length;

  /* ———— 页内训练的小网络：输入 (x, t) → H → H → 1，SiLU，Adam ———— */
  function mlp(seed = 11, H = 48) {
    const R = rng(seed), I = 2, P = { W1: new Float64Array(H * I), b1: new Float64Array(H), W2: new Float64Array(H * H), b2: new Float64Array(H), W3: new Float64Array(H), b3: new Float64Array(1) };
    for (let i = 0; i < P.W1.length; i++) P.W1[i] = R.n() * 1.5;
    for (let i = 0; i < H; i++) P.b1[i] = R.n();
    for (let i = 0; i < P.W2.length; i++) P.W2[i] = R.n() * Math.sqrt(2 / H);
    for (let i = 0; i < H; i++) P.W3[i] = R.n() * 0.3 / Math.sqrt(H);
    const M = {}, V = {}, G = {}; for (const k in P) { M[k] = new Float64Array(P[k].length); V[k] = new Float64Array(P[k].length); G[k] = new Float64Array(P[k].length); }
    const h1 = new Float64Array(H), h2 = new Float64Array(H), d1 = new Float64Array(H), d2 = new Float64Array(H), g1 = new Float64Array(H);
    let step = 0;
    function fwd(x, t) {
      const a = x, b = 2 * t - 1;
      for (let i = 0; i < H; i++) { const s = P.b1[i] + P.W1[2 * i] * a + P.W1[2 * i + 1] * b, q = 1 / (1 + Math.exp(-s)); h1[i] = s * q; d1[i] = q + s * q * (1 - q); }
      let o = P.b3[0];
      for (let i = 0; i < H; i++) { let s = P.b2[i]; const r = i * H; for (let j = 0; j < H; j++) s += P.W2[r + j] * h1[j]; const q = 1 / (1 + Math.exp(-s)); h2[i] = s * q; d2[i] = q + s * q * (1 - q); o += P.W3[i] * h2[i]; }
      return o;
    }
    /* 一步：batch 给出 [x, t, 目标速度]；损失是平方误差的平均 */
    function train(batch, lr) {
      for (const k in G) G[k].fill(0);
      let L = 0; const B = batch.length;
      for (const [x, t, y] of batch) {
        const d = fwd(x, t) - y; L += d * d; const g = 2 * d / B;
        G.b3[0] += g; g1.fill(0);
        for (let i = 0; i < H; i++) { G.W3[i] += g * h2[i]; const gi = g * P.W3[i] * d2[i]; G.b2[i] += gi; const r = i * H; for (let j = 0; j < H; j++) { G.W2[r + j] += gi * h1[j]; g1[j] += gi * P.W2[r + j]; } }
        for (let i = 0; i < H; i++) { const gi = g1[i] * d1[i]; G.b1[i] += gi; G.W1[2 * i] += gi * x; G.W1[2 * i + 1] += gi * (2 * t - 1); }
      }
      step++;
      const c1 = 1 - 0.9 ** step, c2 = 1 - 0.999 ** step;
      for (const k in P) { const p = P[k], m = M[k], v = V[k], g = G[k]; for (let i = 0; i < p.length; i++) { m[i] = 0.9 * m[i] + 0.1 * g[i]; v[i] = 0.999 * v[i] + 0.001 * g[i] * g[i]; p[i] -= lr * (m[i] / c1) / (Math.sqrt(v[i] / c2) + 1e-8); } }
      return L / B;
    }
    return { f: fwd, train, get steps() { return step; } };
  }
  /* 抽一批训练题。pairs 为空：噪声和图随便配；给了 pairs：用「噪声和它自己走到的图」。mid = true 时 t 多取中间 */
  function batch(data, R, B, pairs = null, mid = false) {
    const out = [];
    for (let i = 0; i < B; i++) {
      let e, m; if (pairs) { const p = pairs[Math.floor(R.u() * pairs.length)]; e = p[0]; m = p[1]; } else { e = R.n(); m = pick(data, R); }
      const t = mid ? 1 / (1 + Math.exp(-R.n())) : R.u();
      out.push([(1 - t) * m + t * e, t, e - m]);
    }
    return out;
  }
  /* 平方误差的下限：对 t 均匀取，E[(v − v̂)²]，数值积分 */
  function floor(data, K = 60) {
    let L = 0;
    for (let i = 0; i < K; i++) {
      const t = (i + 0.5) / K, n = 800, lo = -1 - 7 * t, h = (2 + 14 * t) / n; let s = 0;
      for (let j = 0; j <= n; j++) { const x = lo + j * h; let p = 0; data.imgs.forEach(([m, w]) => { const e = (x - (1 - t) * m) / t; p += w * Math.exp(-e * e / 2); }); if (p < 1e-14) continue; p /= t * Math.sqrt(2 * Math.PI); const q = through(data, x, t), g = q.reduce((a, l) => a + l.r * l.m, 0); s += p * q.reduce((a, l) => a + l.r * (l.m - g) ** 2, 0) * h; }
      L += s / (t * t) / K;
    }
    return L;
  }
  /* ———— 很多像素、但每个像素都一样的图（纯黑或纯白）：只要看 n 个像素的平均 a。
     平均之后噪声的标准差是 1/√n；猜的图 = tanh(n a (1 − t) / t²) ———— */
  const guessN = (n, a, t) => Math.tanh(n * a * (1 - t) / (t * t));
  const velN = (n) => (a, t) => (a - guessN(n, a, t)) / t;
  return { rng, DATA, pick, through, guess, vel, times, euler, land, path, near, mlp, batch, floor, guessN, velN };
})();
if (typeof module !== 'undefined') module.exports = FM;
