/* 只有注意力的小模型：前向、反向、Adam 全部手写，浏览器和 node 共用同一份。
   数据：一段互不相同的随机字母，从头再来一遍，截到 T 个；只在第二遍开始之后算损失。
   每个头有 Q、K、V、O 四个矩阵，另有一张「隔几格加几分」的表 B，代替位置编码。 */
(function (root) {
  function rng(seed) { let a = seed >>> 0; return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function gauss(r) { return Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r()); }
  const BASE = { V: 16, d: 24, dh: 12, T: 26, lo: 5, hi: 13 }, B = 16, LR = 0.005;
  function make(layers, heads, seed) {
    const cfg = Object.assign({ L: layers, H: heads }, BASE), { V, d, dh, L, H, T } = cfg, r = rng(seed), P = {};
    const init = (n, s) => { const a = new Float64Array(n); for (let i = 0; i < n; i++) a[i] = s * gauss(r); return a; };
    P.E = init(V * d, 0.3);
    for (let l = 0; l < L; l++) { for (const k of ['Q', 'K', 'V', 'O']) P[k + l] = init(H * dh * d, 0.2); P['B' + l] = new Float64Array(H * T); }
    P.U = init(V * d, 0.1);
    const zero = () => { const o = {}; for (const k in P) o[k] = new Float64Array(P[k].length); return o; };
    return { cfg, P, G: zero(), M: zero(), S: zero(), t: 0, data: rng(1000 + seed) };
  }
  const count = (m) => Object.values(m.P).reduce((a, p) => a + p.length, 0);
  /* 前向。off 是要关掉的头，如 { '0.0': 1 } 表示第 1 层第 1 个头什么也不写 */
  function forward(m, x, off) {
    const { V, d, H, L, T: TM, dh } = m.cfg, n = x.length, P = m.P, sc = 1 / Math.sqrt(dh), c = { X: [], Q: [], K: [], W: [], A: [], Z: [] };
    let X = new Float64Array(n * d); for (let i = 0; i < n; i++) for (let a = 0; a < d; a++) X[i * d + a] = P.E[x[i] * d + a];
    for (let l = 0; l < L; l++) {
      c.X.push(X); const N = X.slice(), qs = [], ks = [], vs = [], As = [], zs = [], WQ = P['Q' + l], WK = P['K' + l], WV = P['V' + l], WO = P['O' + l], Bd = P['B' + l];
      for (let h = 0; h < H; h++) {
        const o0 = h * dh * d, q = new Float64Array(n * dh), k = new Float64Array(n * dh), v = new Float64Array(n * dh), A = new Float64Array(n * n), z = new Float64Array(n * dh);
        for (let i = 0; i < n; i++) for (let b = 0; b < dh; b++) { let s1 = 0, s2 = 0, s3 = 0; const o = o0 + b * d, xi = i * d; for (let a = 0; a < d; a++) { const u = X[xi + a]; s1 += WQ[o + a] * u; s2 += WK[o + a] * u; s3 += WV[o + a] * u; } q[i * dh + b] = s1; k[i * dh + b] = s2; v[i * dh + b] = s3; }
        for (let i = 0; i < n; i++) {
          let mx = -1e9, su = 0; const r = i * n;
          for (let j = 0; j <= i; j++) { let s = 0; for (let b = 0; b < dh; b++) s += q[i * dh + b] * k[j * dh + b]; s = s * sc + Bd[h * TM + i - j]; A[r + j] = s; if (s > mx) mx = s; }
          for (let j = 0; j <= i; j++) su += (A[r + j] = Math.exp(A[r + j] - mx));
          for (let j = 0; j <= i; j++) { const w = (A[r + j] /= su); for (let b = 0; b < dh; b++) z[i * dh + b] += w * v[j * dh + b]; }
        }
        if (!(off && off[l + '.' + h])) for (let i = 0; i < n; i++) for (let b = 0; b < dh; b++) { const u = z[i * dh + b], o = o0 + b * d; for (let a = 0; a < d; a++) N[i * d + a] += WO[o + a] * u; }
        qs.push(q); ks.push(k); vs.push(v); As.push(A); zs.push(z);
      }
      c.Q.push(qs); c.K.push(ks); c.W.push(vs); c.A.push(As); c.Z.push(zs); X = N;
    }
    c.X.push(X); const lg = new Float64Array(n * V);
    for (let i = 0; i < n; i++) for (let w = 0; w < V; w++) { let s = 0; for (let a = 0; a < d; a++) s += P.U[w * d + a] * X[i * d + a]; lg[i * V + w] = s; }
    c.lg = lg; return c;
  }
  function probs(c, i, V) { const p = new Float64Array(V); let mx = -1e9, s = 0; for (let w = 0; w < V; w++) mx = Math.max(mx, c.lg[i * V + w]); for (let w = 0; w < V; w++) s += (p[w] = Math.exp(c.lg[i * V + w] - mx)); for (let w = 0; w < V; w++) p[w] /= s; return p; }
  const top = (p) => { let b = 0; for (let w = 1; w < p.length; w++) if (p[w] > p[b]) b = w; return b; };
  /* 反向：把梯度累加进 m.G，返回 [损失之和, 猜对几个, 一共几个] */
  function backward(m, x, from, scale) {
    const { V, d, H, L, T: TM, dh } = m.cfg, n = x.length, P = m.P, G = m.G, sc = 1 / Math.sqrt(dh), c = forward(m, x), XL = c.X[L]; let loss = 0, hit = 0, D = new Float64Array(n * d);
    for (let i = from; i < n - 1; i++) { const p = probs(c, i, V), y = x[i + 1]; loss -= Math.log(p[y] + 1e-300); if (top(p) === y) hit++; for (let w = 0; w < V; w++) { const g = (p[w] - (w === y ? 1 : 0)) * scale; for (let a = 0; a < d; a++) { G.U[w * d + a] += g * XL[i * d + a]; D[i * d + a] += g * P.U[w * d + a]; } } }
    for (let l = L - 1; l >= 0; l--) {
      const X = c.X[l], ND = D.slice(), WO = P['O' + l], GO = G['O' + l], GB = G['B' + l];
      for (let h = 0; h < H; h++) {
        const o0 = h * dh * d, q = c.Q[l][h], k = c.K[l][h], v = c.W[l][h], A = c.A[l][h], z = c.Z[l][h], dz = new Float64Array(n * dh), dq = new Float64Array(n * dh), dk = new Float64Array(n * dh), dv = new Float64Array(n * dh), ds = new Float64Array(n);
        for (let i = 0; i < n; i++) for (let b = 0; b < dh; b++) { let s = 0; const o = o0 + b * d, u = z[i * dh + b]; for (let a = 0; a < d; a++) { const g = D[i * d + a]; s += g * WO[o + a]; GO[o + a] += g * u; } dz[i * dh + b] = s; }
        for (let i = 0; i < n; i++) {
          let av = 0; for (let j = 0; j <= i; j++) { let s = 0; for (let b = 0; b < dh; b++) s += dz[i * dh + b] * v[j * dh + b]; ds[j] = s; av += A[i * n + j] * s; }
          for (let j = 0; j <= i; j++) { const w = A[i * n + j], g = w * (ds[j] - av), gs = g * sc; GB[h * TM + i - j] += g; for (let b = 0; b < dh; b++) { dv[j * dh + b] += w * dz[i * dh + b]; dq[i * dh + b] += gs * k[j * dh + b]; dk[j * dh + b] += gs * q[i * dh + b]; } }
        }
        for (const [nm, dd] of [['Q', dq], ['K', dk], ['V', dv]]) { const Wm = P[nm + l], Gm = G[nm + l]; for (let i = 0; i < n; i++) for (let b = 0; b < dh; b++) { const g = dd[i * dh + b]; if (g === 0) continue; const o = o0 + b * d; for (let a = 0; a < d; a++) { Gm[o + a] += g * X[i * d + a]; ND[i * d + a] += g * Wm[o + a]; } } }
      }
      D = ND;
    }
    for (let i = 0; i < n; i++) for (let a = 0; a < d; a++) G.E[x[i] * d + a] += D[i * d + a];
    return [loss, hit, n - 1 - from];
  }
  function adam(m, lr) { m.t++; const b1 = 0.9, b2 = 0.99, c1 = 1 - Math.pow(b1, m.t), c2 = 1 - Math.pow(b2, m.t); for (const key in m.P) { const p = m.P[key], g = m.G[key], M = m.M[key], S = m.S[key]; for (let i = 0; i < p.length; i++) { M[i] = b1 * M[i] + (1 - b1) * g[i]; S[i] = b2 * S[i] + (1 - b2) * g[i] * g[i]; p[i] -= lr * (M[i] / c1) / (Math.sqrt(S[i] / c2) + 1e-8); g[i] = 0; } } }
  function draw(r, n) { const V = BASE.V, a = []; for (let i = 0; i < V; i++) a.push(i); for (let i = 0; i < n; i++) { const j = i + Math.floor(r() * (V - i)), t = a[i]; a[i] = a[j]; a[j] = t; } return a.slice(0, n); }
  function sample(r) { const { lo, hi, T } = BASE, n = lo + Math.floor(r() * (hi - lo + 1)), a = draw(r, n), x = []; for (let i = 0; i < T; i++) x.push(a[i % n]); return { x, n }; }
  /* 训练一步：抽 16 条新串，先猜（记下成绩）再改参数 */
  function step(m) { let ls = 0, ht = 0, ct = 0; for (let b = 0; b < B; b++) { const s = sample(m.data), [l, h, c] = backward(m, s.x, s.n, 1 / (B * 8)); ls += l; ht += h; ct += c; } adam(m, LR); return [ls, ht, ct]; }
  function evaluate(m, seed, N, off) { const r = rng(seed); let ls = 0, ht = 0, ct = 0; for (let b = 0; b < N; b++) { const s = sample(r), c = forward(m, s.x, off); for (let i = s.n; i < s.x.length - 1; i++) { const p = probs(c, i, BASE.V), y = s.x[i + 1]; ls -= Math.log(p[y] + 1e-300); if (top(p) === y) ht++; ct++; } } return [ls / ct, ht / ct]; }
  /* 每个头三项得分：第一遍里给前一个 token 的平均份额；第二遍里给「上次出现自己的地方，后面那一个」的平均份额；第一遍里给自己的平均份额 */
  function scores(m, seed, N, off) { const r = rng(seed), { T, H, L } = m.cfg, out = []; for (let i = 0; i < L * H; i++) out.push([0, 0, 0]); for (let b = 0; b < N; b++) { const s = sample(r), c = forward(m, s.x, off); for (let l = 0; l < L; l++) for (let h = 0; h < H; h++) { const A = c.A[l][h], o = out[l * H + h]; for (let i = 1; i < s.n; i++) { o[0] += A[i * T + i - 1] / (s.n - 1); o[2] += A[i * T + i] / (s.n - 1); } for (let i = s.n; i < T - 1; i++) for (let j = i + 1 - s.n; j > 0; j -= s.n) o[1] += A[i * T + j] / (T - 1 - s.n); } } return out.map((a) => a.map((v) => v / N)); }
  /* 参数存成 base64（float32），给实验页一开始就能用的那份模型 */
  function pack(m) { const o = {}; for (const k in m.P) { const u = new Uint8Array(new Float32Array(m.P[k]).buffer); let s = ''; for (const b of u) s += String.fromCharCode(b); o[k] = btoa(s); } return o; }
  function unpack(m, o) { for (const k in o) { const s = atob(o[k]), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); m.P[k] = Float64Array.from(new Float32Array(u.buffer)); } return m; }
  root.TL = { rng, make, count, forward, backward, probs, top, draw, sample, step, evaluate, scores, pack, unpack, BASE };
})(typeof window !== 'undefined' ? window : globalThis);
