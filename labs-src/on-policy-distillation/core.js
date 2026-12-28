/* 在线蒸馏一讲的计算核心：文章里的训练结果和实验页用的是同一份代码。
   toy.py 会把这个文件原样写进实验页 「CORE」标记之间，并用 run_core.mjs 在 node 里跑出文章要的数字。 */
const OPD = (() => {
  const T = { a: 0.95, r: 0.90 };          // 老师：每步写对的概率、写错以后回头改的概率
  const S0 = { a: 0.70, r: 0.05 };         // 学生的起点
  const sg = (x) => 1 / (1 + Math.exp(-x)), lg = (p) => Math.log(p / (1 - p));
  function rng(seed) { let t = (seed * 2654435761) >>> 0; return () => { t = (t + 0x6D2B79F5) >>> 0; let x = Math.imul(t ^ (t >>> 15), 1 | t); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; }; }
  // 写 K 步之后，卷面上没有错的概率（精确递推）
  function chain(a, r, K) { const out = [1]; for (let k = 0; k < K; k++) { const on = out[k]; out.push(on * a + (1 - on) * r); } return out; }
  const final = (a, r, K) => chain(a, r, K)[K];
  // 抽 n 份卷子，每份 K 步；返回每一步写完之后卷面上有没有没改的错（1 = 有错）
  function papers(a, r, K, n, rand) { const P = []; for (let i = 0; i < n; i++) { let on = true; const row = []; for (let k = 0; k < K; k++) { on = rand() < (on ? a : r); row.push(on ? 0 : 1); } P.push(row); } return P; }
  // 一个字的得分：老师的概率除以学生的概率，取对数
  const score = (p, q) => Math.log(p / q);
  /* 训练一个小学生。它只有两个数可调：za（每步写对的分数差）、zr（写错以后回头改的分数差）。
     mode: 'copy'  老师写，学生照抄（离线，one-hot）
           'show'  学生写，老师在每个位置示范一个字（在线，one-hot）
           'grade' 学生写，老师给写出来的那个字打分（在线，得分 × (y − q)）
           'full'  学生写，老师给整个分布，精确算反向 KL 的梯度（在线） */
  function train(mode, n, K, lr, rand, t = T, s0 = S0) {
    let za = lg(s0.a), zr = lg(s0.r), vis = 0;
    const A = [s0.a], R = [s0.r], F = [final(s0.a, s0.r, K)], V = [0];
    for (let i = 0; i < n; i++) {
      let ga = 0, gr = 0, on = true;
      for (let k = 0; k < K; k++) {
        const q = sg(on ? za : zr), p = on ? t.a : t.r; let g;
        if (!on) vis++;
        const y = rand() < (mode === 'copy' ? p : q);
        if (mode === 'copy') g = y ? 1 - q : -q;
        else if (mode === 'show') g = rand() < p ? 1 - q : -q;
        else if (mode === 'grade') g = (y ? score(p, q) : score(1 - p, 1 - q)) * (y ? 1 - q : -q);
        else g = q * (1 - q) * (score(p, q) - score(1 - p, 1 - q));
        if (on) ga += g; else gr += g;
        on = y;
      }
      za += 2 * lr * ga; zr += 2 * lr * gr;   // 两个分数一升一降，差变 2 倍
      A.push(sg(za)); R.push(sg(zr)); F.push(final(sg(za), sg(zr), K)); V.push(vis);
    }
    return { A, R, F, V };
  }
  // M 个学生各训一遍，取平均和 10%–90% 的范围
  function trainMany(mode, M, n, K, lr, seed, t = T, s0 = S0) {
    const runs = []; for (let m = 0; m < M; m++) runs.push(train(mode, n, K, lr, rng(seed * 1000 + m + 1), t, s0));
    const mean = (k, i) => runs.reduce((s, r) => s + r[k][i], 0) / M;
    const o = { F: [], A: [], R: [], V: [], lo: [], hi: [] };
    for (let i = 0; i <= n; i++) { for (const k of ['F', 'A', 'R', 'V']) o[k].push(mean(k, i)); const v = runs.map((r) => r.F[i]).sort((x, y) => x - y); o.lo.push(v[Math.floor(M * 0.1)]); o.hi.push(v[Math.min(M - 1, Math.floor(M * 0.9))]); }
    return o;
  }
  // 只盯一个位置：每次更新抽 N 个字打分（N = 0 表示看整个词表）
  function onePlace(N, steps, lr, rand, p = T.a, q0 = S0.a) {
    let z = lg(q0); const out = [q0];
    for (let i = 0; i < steps; i++) {
      const q = sg(z); let g = 0;
      if (N === 0) g = q * (1 - q) * (score(p, q) - score(1 - p, 1 - q));
      else { for (let j = 0; j < N; j++) { const y = rand() < q; g += (y ? score(p, q) : score(1 - p, 1 - q)) * (y ? 1 - q : -q); } g /= N; }
      z += 2 * lr * g; out.push(sg(z));
    }
    return out;
  }
  // 两种 KL
  const kl = (x, y) => x.reduce((s, v, i) => s + (v > 0 ? v * Math.log(v / y[i]) : 0), 0);
  const shape = (t) => [t * t, 2 * t * (1 - t), (1 - t) * (1 - t)];   // 学生写两个字各写各的：乘法、混写、加法
  function best(f) { let b = [Infinity, 0]; for (let i = 1; i < 2000; i++) { const t = i / 2000, v = f(t); if (v < b[0]) b = [v, t]; } return b; }
  // 两位老师：学生有两个数 b（总的习惯）和 u（代码题专用）；数学题的分数是 b，代码题是 b + u
  const TM = { m: 0.95, c: 0.90 }, TC = { m: 0.20, c: 0.05 };   // 先写步骤的概率
  function twoTeachers(plan, steps, lr) {
    let b = 0, u = 0; const out = [[0.5, 0.5, 0, 0]];
    for (let i = 0; i < steps; i++) {
      for (const [kind, t, w] of plan(i)) { const z = kind === 'm' ? b : b + u, q = sg(z), g = w * q * (1 - q) * (score(t[kind], q) - score(1 - t[kind], 1 - q)); b += lr * g; if (kind === 'c') u += lr * g; }
      out.push([sg(b), 1 - sg(b + u), b, u]);
    }
    return out;
  }
  return { T, S0, sg, lg, rng, chain, final, papers, score, train, trainMany, onePlace, kl, shape, best, TM, TC, twoTeachers };
})();
