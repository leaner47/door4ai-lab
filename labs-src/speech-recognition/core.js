/* 语音识别一讲的计算核心：CTC 的合并、求和、填表、梯度，编辑距离，合成音调与小网络训练。
   文章的图（toy.py 用 node 调用）和实验页（toy.py 把本文件填进 CORE 标记之间）用的是同一份代码。 */
const Core = (() => {
  // ———— CTC：符号 0 永远是空白 ————
  const collapse = (path) => { const m = path.filter((c, i) => i === 0 || c !== path[i - 1]); return { merged: m, out: m.filter((c) => c !== 0) }; };
  // 列出所有写法，按压缩后的文字归类；P[t][c] 是第 t 帧写符号 c 的概率
  function enumerate(P) {
    const T = P.length, K = P[0].length, by = new Map(); const path = new Array(T).fill(0);
    (function rec(t, p) {
      if (t === T) { const k = collapse(path).out.join(','); if (!by.has(k)) by.set(k, { text: k === '' ? [] : k.split(',').map(Number), sum: 0, paths: [] }); const g = by.get(k); g.sum += p; g.paths.push({ path: path.slice(), p }); return; }
      for (let c = 0; c < K; c++) { path[t] = c; rec(t + 1, p * P[t][c]); }
    })(0, 1);
    const all = [...by.values()]; all.forEach((g) => g.paths.sort((a, b) => b.p - a.p)); return all.sort((a, b) => b.sum - a.sum);
  }
  const extend = (text) => { const z = [0]; text.forEach((c) => z.push(c, 0)); return z; };
  // 第 s 行这一格能从上一帧的哪几行来
  const froms = (z, s) => { const f = [s]; if (s >= 1) f.push(s - 1); if (s >= 2 && z[s] !== 0 && z[s] !== z[s - 2]) f.push(s - 2); return f; };
  // 填表：A[t][s] = 前 t+1 帧、写到第 s 行，所有写法的概率之和
  function table(P, text) {
    const z = extend(text), S = z.length, T = P.length, A = [];
    for (let t = 0; t < T; t++) { A.push(new Array(S).fill(0)); for (let s = 0; s < S; s++) A[t][s] = (t === 0 ? (s < 2 ? 1 : 0) : froms(z, s).reduce((a, r) => a + A[t - 1][r], 0)) * P[t][z[s]]; }
    const total = S === 1 ? A[T - 1][0] : A[T - 1][S - 1] + A[T - 1][S - 2];
    return { z, A, total };
  }
  // 前后各填一遍（每列除以列和，免得数太小），得到损失和每一帧每个符号的份额 G[t][c]
  function shares(P, text) {
    const z = extend(text), S = z.length, T = P.length, K = P[0].length, A = [], B = [], cs = []; let loss = 0;
    for (let t = 0; t < T; t++) { const a = new Float64Array(S); let c = 0; for (let s = 0; s < S; s++) { let v = 0; if (t === 0) v = s < 2 ? 1 : 0; else for (const r of froms(z, s)) v += A[t - 1][r]; a[s] = v * P[t][z[s]]; c += a[s]; } if (!(c > 0)) return null; for (let s = 0; s < S; s++) a[s] /= c; loss -= Math.log(c); A.push(a); cs.push(c); }
    const end = A[T - 1][S - 1] + (S > 1 ? A[T - 1][S - 2] : 0); if (!(end > 0)) return null; loss -= Math.log(end);
    for (let t = T - 1; t >= 0; t--) { const b = new Float64Array(S); if (t === T - 1) { b[S - 1] = 1; if (S > 1) b[S - 2] = 1; } else { for (let s = 0; s < S; s++) for (const r of froms(z, s)) b[r] += B[t + 1][s] * P[t + 1][z[s]]; for (let s = 0; s < S; s++) b[s] /= cs[t + 1]; } B[t] = b; }
    const G = P.map((_, t) => { const g = new Array(K).fill(0); let n = 0; for (let s = 0; s < S; s++) { const v = A[t][s] * B[t][s]; g[z[s]] += v; n += v; } return g.map((v) => v / n); });
    return { loss, G };
  }
  const greedy = (P) => { const path = P.map((r) => r.indexOf(Math.max(...r))); return { path, out: collapse(path).out }; };

  // ———— 错误率：E[i][j] = 正确文字前 i 个对识别结果前 j 个，最少几处错 ————
  function align(ref, hyp) {
    const n = ref.length, m = hyp.length, E = Array.from({ length: n + 1 }, (_, i) => Array.from({ length: m + 1 }, (_, j) => (i === 0 ? j : j === 0 ? i : 0)));
    for (let i = 1; i <= n; i++) for (let j = 1; j <= m; j++) E[i][j] = ref[i - 1] === hyp[j - 1] ? E[i - 1][j - 1] : 1 + Math.min(E[i - 1][j - 1], E[i - 1][j], E[i][j - 1]);
    const ops = [], route = [[n, m]]; let i = n, j = m;
    while (i || j) {
      if (i && j && ref[i - 1] === hyp[j - 1]) { ops.push(['=', ref[i - 1], hyp[j - 1]]); i--; j--; }
      else if (i && j && E[i][j] === E[i - 1][j - 1] + 1) { ops.push(['换', ref[i - 1], hyp[j - 1]]); i--; j--; }
      else if (i && E[i][j] === E[i - 1][j] + 1) { ops.push(['漏', ref[i - 1], '']); i--; }
      else { ops.push(['多', '', hyp[j - 1]]); j--; }
      route.push([i, j]);
    }
    ops.reverse(); route.reverse(); const c = (k) => ops.filter((o) => o[0] === k).length;
    return { E, ops, route, S: c('换'), D: c('漏'), I: c('多'), N: n, errors: E[n][m] };
  }

  // ———— 合成音调：三种音当三个「字」，每 20 ms 一帧 ————
  const SR = 8000, HOP = 160, TT = 32, TONE = [0, 400, 800, 1600], PROBE = [200, 400, 600, 800, 1200, 1600, 2400, 3200], NF = PROBE.length;
  const rng = (seed) => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  const WAVES = PROBE.map((f) => { const c = new Float64Array(HOP), s = new Float64Array(HOP); for (let i = 0; i < HOP; i++) { c[i] = Math.cos(2 * Math.PI * f * i / SR); s[i] = Math.sin(2 * Math.PI * f * i / SR); } return [c, s]; });
  function clip(R) {
    const n = 2 + Math.floor(R() * 3), text = [], spans = []; let t = 1 + Math.floor(R() * 4);
    for (let k = 0; k < n; k++) {
      const c = 1 + Math.floor(R() * 3), len = 4 + Math.floor(R() * 5); if (k && c === text[k - 1]) t += 3; else if (k) t += Math.floor(R() * 4);
      if (t + len > TT - 1) break; text.push(c); spans.push([t, t + len]); t += len;
    }
    const x = new Float32Array(TT * HOP);
    text.forEach((c, k) => { const [a, b] = spans[k], f = TONE[c] * (0.96 + 0.08 * R()), g = 0.4 + 0.6 * R(), n0 = a * HOP, N = (b - a) * HOP; for (let i = 0; i < N; i++) x[n0 + i] += g * Math.sin(2 * Math.PI * f * i / SR) * Math.min(1, i / 80, (N - i) / 80); });
    for (let i = 0; i < x.length; i++) x[i] += 0.12 * (R() + R() + R() - 1.5);
    const F = []; for (let t2 = 0; t2 < TT; t2++) F.push(WAVES.map(([c, s]) => { let a = 0, b = 0; for (let i = 0; i < HOP; i++) { const v = x[t2 * HOP + i]; a += v * c[i]; b += v * s[i]; } return (Math.log10((a * a + b * b) / 6400 + 1e-4) + 3.5) / 1.2; }));
    return { x, F, text, spans };
  }
  // ———— 小网络：看前后各 CTX 帧 → 隐藏层 tanh → 4 个分数 → softmax ————
  const CTX = 3, IN = (2 * CTX + 1) * NF, HID = 24, OUT = 4, NP = IN * HID + HID + HID * OUT + OUT;
  function net(seed) { const R = rng(seed), w = new Float64Array(NP); for (let i = 0; i < NP; i++) w[i] = (R() * 2 - 1) * (i < IN * HID ? 0.1 : i < IN * HID + HID ? 0 : i < IN * HID + HID + HID * OUT ? 0.2 : 0); return { w, m: new Float64Array(NP), v: new Float64Array(NP), t: 0 }; }
  function forward(w, F) {
    const T = F.length, X = [], H = [], P = [], o1 = IN * HID, o2 = o1 + HID, o3 = o2 + HID * OUT;
    for (let t = 0; t < T; t++) {
      const x = new Float64Array(IN); for (let d = -CTX; d <= CTX; d++) { const f = F[t + d]; for (let k = 0; k < NF; k++) x[(d + CTX) * NF + k] = f ? f[k] : 0; }
      const h = new Float64Array(HID); for (let j = 0; j < HID; j++) { let a = w[o1 + j]; for (let k = 0; k < IN; k++) a += w[j * IN + k] * x[k]; h[j] = Math.tanh(a); }
      const z = []; for (let c = 0; c < OUT; c++) { let a = w[o3 + c]; for (let j = 0; j < HID; j++) a += w[o2 + c * HID + j] * h[j]; z.push(a); }
      const mx = Math.max(...z), e = z.map((v) => Math.exp(v - mx)), s = e.reduce((a, b) => a + b, 0); X.push(x); H.push(h); P.push(e.map((v) => v / s));
    }
    return { X, H, P };
  }
  // 一个训练步：每段声音求 份额 → 分数的梯度是 P − G → 反向传播 → Adam
  function step(M, clips, lr) {
    const { w, m, v } = M, g = new Float64Array(NP), o1 = IN * HID, o2 = o1 + HID, o3 = o2 + HID * OUT; let L = 0, n = 0;
    for (const c of clips) {
      const f = forward(w, c.F), r = shares(f.P, c.text); if (!r) continue; L += r.loss; n++;
      for (let t = 0; t < TT; t++) { const d = f.P[t].map((p, k) => p - r.G[t][k]), h = f.H[t], x = f.X[t];
        for (let k = 0; k < OUT; k++) { g[o3 + k] += d[k]; for (let j = 0; j < HID; j++) g[o2 + k * HID + j] += d[k] * h[j]; }
        for (let j = 0; j < HID; j++) { let e = 0; for (let k = 0; k < OUT; k++) e += d[k] * w[o2 + k * HID + j]; e *= 1 - h[j] * h[j]; g[o1 + j] += e; const b = j * IN; for (let k = 0; k < IN; k++) g[b + k] += e * x[k]; } }
    }
    M.t++; const b1 = 1 - Math.pow(0.9, M.t), b2 = 1 - Math.pow(0.999, M.t);
    for (let i = 0; i < NP; i++) { const q = g[i] / n; m[i] = 0.9 * m[i] + 0.1 * q; v[i] = 0.999 * v[i] + 0.001 * q * q; w[i] -= lr * (m[i] / b1) / (Math.sqrt(v[i] / b2) + 1e-8); }
    return L / n;
  }
  function test(w, clips) { let e = 0, n = 0, ok = 0; for (const c of clips) { const a = align(c.text, greedy(forward(w, c.F).P).out); e += a.errors; n += a.N; ok += a.errors === 0; } return { err: e / n, ok, n: clips.length }; }
  // 文章和实验 04 共用的一套数据：200 段用来训练，50 段用来考，再留一段专门画图
  function setup(seed) { const R = rng(100), pool = Array.from({ length: 200 }, () => clip(R)), exam = Array.from({ length: 50 }, () => clip(R)); return { M: net(seed), pool, exam, at: 0, step: 0, loss: null }; }
  function advance(S) { const b = []; for (let i = 0; i < 16; i++) b.push(S.pool[S.at++ % S.pool.length]); S.loss = step(S.M, b, 0.01); S.step++; return S.loss; }
  const SHOW = 14, SEED = 2;
  return { collapse, enumerate, extend, froms, table, shares, greedy, align, rng, clip, net, forward, step, test, setup, advance, SHOW, SEED, SR, HOP, TT, TONE, PROBE, NP, CTX, HID, NF };
})();
