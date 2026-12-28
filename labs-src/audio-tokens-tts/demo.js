/* 实验 04、06 用到的固定素材：三段内置合成音、两个样本嗓音、把 codec.js 里的码本和模型解开 */
const DEMO = (() => {
  const VOICE = { low: { f0: 110, size: 0.97 }, high: { f0: 225, size: 1.13 } };
  const say = (text, v, dur, seed, opt) => VOX.speak(text, VOICE[v], dur, VOX.rng(seed), opt);
  const SOUND = { talk: () => say([0, 3, 4, 6, 1], 'low', [5, 5, 5, 4, 5], 11, { bend: 0.25, acc: 0.1 }), high: () => say([2, 5, 0, -1, 3], 'high', [5, 5, 5, 2, 6], 12, { bend: 0.1, acc: 0.12 }), bell: VOX.bell };
  const PROMPT = { low: () => say([1, 0, 4, 2, 5, 0], 'low', [6, 6, 6, 6, 6, 6], 21, { bend: 0.12 }), high: () => say([1, 0, 4, 2, 5, 0], 'high', [6, 6, 6, 6, 6, 6], 22, { bend: 0.12 }) };
  function load(D) {
    const bytes = (s) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; };
    const w = new Int16Array(bytes(D.books).buffer), books = []; for (let k = 0, o = 0; k < D.layers; k++) { const b = []; for (let c = 0; c < D.K; c++) { const v = []; for (let i = 0; i < VOX.DIM; i++) v.push(w[o++] / 1000); b.push(v); } books.push(b); }
    const M = { K: D.K, H: D.H, books }; for (const [n, [s, t]] of Object.entries(D.model)) M[n] = Float32Array.from(new Int8Array(bytes(t).buffer), (v) => v * s); return M;
  }
  /* 样本：3 s 左右的一段话，编成编号，再翻回向量，取平均当作「这是谁的嗓音」 */
  function prompt(id, M) { const x = PROMPT[id](), V = VOX.encode(x).map((v) => VOX.rvq(v, M.books)), vec = VOX.promptVec(V.map((q) => q.q)); return { x, codes: V.map((q) => q.codes), vec, hz: 2 ** (vec[VOX.NB] / VOX.WP + VOX.PMID) }; }
  /* 实验 02、03 的平面数据：六团点，团有大有小，外加一些散点 */
  const BLOB = [[2.3, 1.6, 0.55, 0.35, 0.3], [-1.9, 2.4, 0.4, 0.7, -0.4], [-2.6, -1.1, 0.6, 0.4, 0.5], [0.4, -2.6, 0.9, 0.35, 0.1], [2.9, -1.4, 0.35, 0.5, 0], [0.2, 0.5, 0.5, 0.5, 0]];
  function cloud(n, seed) { const R = VOX.rng(seed), out = []; while (out.length < n) { let p; if (R() < 0.08) p = [8 * R() - 4, 8 * R() - 4]; else { const [x, y, a, b, t] = BLOB[Math.floor(R() * BLOB.length)], u = a * VOX.gauss(R), v = b * VOX.gauss(R); p = [x + u * Math.cos(t) - v * Math.sin(t), y + u * Math.sin(t) + v * Math.cos(t)]; } if (Math.abs(p[0]) < 4 && Math.abs(p[1]) < 4) out.push(p); } return out; }
  /* 训一张 K 个点的表：从数据里随便挑 K 个当起点，走到不动为止 */
  function train(X, K, seed, iters = 60) { const R = VOX.rng(seed), pick = new Set(); while (pick.size < Math.min(K, X.length)) pick.add(Math.floor(R() * X.length)); let b = [...pick].map((i) => X[i].slice()), e = Infinity; for (let i = 0; i < iters; i++) { const s = VOX.kmStep(X, b); b = s.next; if (e - s.err < 1e-7) break; e = s.err; } return b; }
  /* 换五组起点各训一遍，留误差最小的 */
  const best = (X, K, seed) => { let m = Infinity, r; for (let i = 0; i < 5; i++) { const b = train(X, K, seed + i), e = VOX.kmStep(X, b).err; if (e < m) { m = e; r = b; } } return r; };
  /* 一层一层训 L 张小表：第 k 张只看前面几张剩下的 */
  function trainLayers(X, K, L, seed) { let r = X.map((x) => x.slice()); const books = []; for (let k = 0; k < L; k++) { const b = best(r, K, seed + 10 * k); books.push(b); r = r.map((x) => { const c = b[VOX.nearest(x, b)]; return x.map((v, i) => v - c[i]); }); } return books; }
  const errOf = (X, books) => X.reduce((s, x) => { const q = VOX.rvq(x, books); return s + q.errs[q.errs.length - 1]; }, 0) / X.length;
  return { VOICE, SOUND, PROMPT, load, prompt, cloud, train, best, trainLayers, errOf };
})();
