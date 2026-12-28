/* 视频生成一讲的计算核心：由 toy.py 内联进实验页 index.html；也可以在 node 里单独加载来核对数字。
   小视频：5 帧，每帧 4 × 4，黑 0 白 1，白点在第 2 行。约定和流匹配那一讲相同：t = 1 是噪声，t = 0 是画好的样子。 */
const VG = (() => {
  /* ———— 随机数：mulberry32 + Box–Muller，固定种子 ———— */
  function rng(seed) {
    let a = seed >>> 0, spare = null;
    const u = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const n = () => { if (spare !== null) { const s = spare; spare = null; return s; } let x = 0; while (x === 0) x = u(); const y = u(), r = Math.sqrt(-2 * Math.log(x)); spare = r * Math.sin(2 * Math.PI * y); return r * Math.cos(2 * Math.PI * y); };
    return { u, n };
  }
  const RIGHT = [0, 0, 1, 2, 3], LEFT = RIGHT.map((c) => 3 - c), ROW = 1;
  const frame = (c) => Array.from({ length: 16 }, (_, i) => (i === ROW * 4 + c ? 1 : 0));
  const video = (cols) => cols.map(frame);

  /* ———— 实验 01：几帧一起去噪。份额 ∝ e^(−Σε²/2)，ε 是「配这段视频要的噪声」，对这一伙帧的全部像素求和 ———— */
  const VR = video(RIGHT), VL = video(LEFT);
  function noise(R, er, el) { return RIGHT.map((c, f) => { const x = Array.from({ length: 16 }, () => R.n()); if (er) { x[ROW * 4 + c] = er[f]; x[ROW * 4 + LEFT[f]] = el[f]; } return x; }); }
  const bunches = (k) => { const o = []; for (let i = 0; i < 5; i += k) o.push(Array.from({ length: Math.min(k, 5 - i) }, (_, j) => i + j)); return o; };
  function shareR(x, fs, t, first) {
    if (first && fs.includes(0)) return 1;                       // 首帧是给定的、没有噪声的：只有「往右走」是这样开头的
    let a = 0, b = 0;
    for (const f of fs) for (let i = 0; i < 16; i++) { a += ((x[f][i] - (1 - t) * VR[f][i]) / t) ** 2; b += ((x[f][i] - (1 - t) * VL[f][i]) / t) ** 2; }
    return 1 / (1 + Math.exp((a - b) / 2));
  }
  function denoise(x0, k, first, N = 4) {
    let x = x0.map((r) => r.slice()); if (first) x[0] = VR[0].slice();
    const B = bunches(k), tr = [];
    for (let s = 0; s <= N; s++) {
      const t = 1 - s / N, p = [];
      if (s < N) B.forEach((fs) => { const q = shareR(x, fs, t, first); fs.forEach((f) => (p[f] = q)); }); else tr[N - 1].p.forEach((q, f) => (p[f] = q));
      tr.push({ t, x: x.map((r) => r.slice()), p });
      if (s < N) { const g = 1 / N / t; x = x.map((r, f) => (first && f === 0 ? r : r.map((v, i) => v - g * (v - (p[f] * VR[f][i] + (1 - p[f]) * VL[f][i]))))); }
    }
    return tr;
  }
  const picks = (tr) => tr[tr.length - 1].p.map((q) => q > 0.5);
  const kind = (pk) => (pk.every((v) => v) ? 'R' : pk.every((v) => !v) ? 'L' : 'X');

  /* ———— 实验 02：时间并 vt 帧、空间并 2 × 2。每块用一组互相垂直的 ±1 图样去量，只留前 C 个：第 1 个是亮度，第 2 个是变化 ———— */
  const TB = { 1: [[1]], 2: [[1, 1], [-1, 1]], 4: [[1, 1, 1, 1], [-1, -1, 1, 1], [1, -1, -1, 1], [1, -1, 1, -1]] };
  const SB = [[1, 1, 1, 1], [1, -1, 1, -1], [1, 1, -1, -1], [1, -1, -1, 1]];
  const ORDER = [[0, 0], [1, 0], [0, 1], [0, 2], [1, 1], [1, 2], [0, 3], [1, 3], [2, 0], [2, 1], [2, 2], [2, 3], [3, 0], [3, 1], [3, 2], [3, 3]];
  const cell = (r, c, s) => (2 * r + (s >> 1)) * 4 + 2 * c + (s & 1);
  function compress(vid, vt, C) {
    const T = TB[vt], ord = ORDER.filter(([a]) => a < vt), K = Math.min(C, ord.length), groups = [[0]];
    for (let i = 1; i < 5; i += vt) groups.push(Array.from({ length: vt }, (_, j) => i + j));
    const rec = vid.map(() => new Array(16).fill(0)), code = [];
    groups.forEach((g, gi) => {
      for (let r = 0; r < 2; r++) for (let c = 0; c < 2; c++) {
        const at = (j, s) => vid[gi === 0 ? 0 : g[j]][cell(r, c, s)], n = vt * 4, z = [];    // 第 0 组只有一帧：当作重复 vt 遍再量，和时间有关的数自然是 0
        for (let q = 0; q < K; q++) { const [a, b] = ord[q]; let v = 0; for (let j = 0; j < vt; j++) for (let s = 0; s < 4; s++) v += T[a][j] * SB[b][s] * at(j, s); v /= n; z.push(v); for (let j = 0; j < (gi ? vt : 1); j++) for (let s = 0; s < 4; s++) rec[g[j]][cell(r, c, s)] += v * T[a][j] * SB[b][s]; }
        code.push(z);
      }
    });
    let e = 0; vid.forEach((f, i) => f.forEach((v, j) => (e += (v - rec[i][j]) ** 2)));
    return { rec, code, nums: groups.length * 4 * K, K, rms: Math.sqrt(e / 80), groups: groups.length };
  }
  const codeGap = (a, b) => Math.max(...a.code.flatMap((z, i) => z.map((v, j) => Math.abs(v - b.code[i][j]))));

  /* ———— 实验 03：三维位置。每份一对，每差一格转 th 度；want 是提问者自带的提前量 ———— */
  const score = (q, k, want, th) => q.reduce((s, a, i) => s + Math.cos(((a - k[i] + want[i]) * th * Math.PI) / 180), 0);

  /* ———— 实验 04：谁看得见谁 ———— */
  const cells = ([F, H, W]) => { const o = []; for (let f = 0; f < F; f++) for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) o.push([f, r, c]); return o; };
  const RULE = {
    full: [() => true], frame: [(a, b) => a[0] === b[0]], cell: [(a, b) => a[1] === b[1] && a[2] === b[2]],
    win: [(a, b) => a.every((v, i) => Math.abs(v - b[i]) <= 1)],
  };
  RULE.split = [RULE.frame[0], RULE.cell[0]];                     // 一层里先看同一组，再看同一格
  /* 叠 L 层以后，提问者能收到谁的消息：从提问者往回找，每一层把可达集合扩一次；返回每个 token 最少要几层（0 是自己），够不到是 Infinity */
  function reach(size, q, mode, L) {
    const all = cells(size), dist = all.map((a) => (a.every((v, i) => v === q[i]) ? 0 : Infinity)); let cur = all.filter((_, i) => dist[i] === 0);
    for (let l = 1; l <= L; l++) {
      for (const rule of [...RULE[mode]].reverse()) { const nx = all.filter((a) => cur.some((b) => rule(b, a))); nx.forEach((a) => { const i = a[0] * size[1] * size[2] + a[1] * size[2] + a[2]; if (dist[i] > l) dist[i] = l; }); cur = nx.concat(cur); cur = [...new Set(cur)]; }
    }
    return { all, dist };
  }
  function pairs([F, H, W], mode) {
    const s = H * W, w = (n) => 3 * n - 2;                         // 滑动窗口：每个方向只看自己和前后各一格，边上的少看一格
    return { full: (F * s) ** 2, frame: F * s * s, cell: s * F * F, split: F * s * s + s * F * F, win: w(F) * w(H) * w(W) }[mode];
  }

  /* ———— 实验 05：账单 ———— */
  const MODELS = {
    wan: { name: 'Wan 2.1 14B', h: 5120, ffn: 13824, L: 40, cross: 1, fps: 16, vt: 4, px: 16, res: { '480p': [832, 480], '720p': [1280, 720] } },
    hy: { name: 'HunyuanVideo 1.5', h: 2048, ffn: 8192, L: 54, cross: 0, fps: 24, vt: 4, px: 16, res: { '480p': [848, 480], '720p': [1280, 720] } },
    wan5: { name: 'Wan 2.2 5B', h: 3072, ffn: 14336, L: 30, cross: 1, fps: 24, vt: 4, px: 32, res: { '480p': [832, 480], '720p': [1280, 704] } },
  };
  const H100 = 989.4e12;
  function bill(m, res, sec, steps, cfg, mode = 'full') {
    const M = MODELS[m], [w, h] = M.res[res], frames = 1 + M.vt * Math.round((M.fps * sec) / M.vt), g = [1 + (frames - 1) / M.vt, Math.ceil(h / M.px), Math.ceil(w / M.px)];
    const tok = g[0] * g[1] * g[2], pr = pairs(g, mode), own = (8 + 4 * M.cross + (mode === 'split' ? 8 : 0)) * M.h ** 2 + 4 * M.h * M.ffn, k = M.L * steps * cfg;
    const att = pr * 4 * M.h * k, self = tok * own * k;
    return { frames, g, tok, pairs: pr, fw: steps * cfg, att, self, ops: att + self, sec: (att + self) / H100, attSec: att / H100, selfSec: self / H100, fee: (w * h * M.fps * sec) / 1024, w, h };
  }

  /* ———— 实验 06：一段接一段地画。真实位置每帧走 1 格；每段用最近 K 帧的位置拟合一条直线，照着再画 4 帧 ———— */
  function chain({ segs, K, sigma, once, R }) {
    const P = []; for (let i = 0; i < 16; i++) P.push(i - 15 + (once ? (i === 15 ? 0.1 : 0) : sigma * R.n()));   // 已有的 16 帧，最后一帧的正确位置是 0
    const off = [P[15]];
    for (let s = 0; s < segs; s++) {
      const y = P.slice(-K), n = y.length, mx = (n - 1) / 2, my = y.reduce((a, b) => a + b, 0) / n; let sl, end;
      if (n === 1) { sl = R.u() < 0.5 ? 1 : -1; end = my; }        // 只有一帧，看不出往哪走：训练集里两个方向各一半
      else { let a = 0, b = 0; y.forEach((v, i) => { a += (i - mx) * (v - my); b += (i - mx) ** 2; }); sl = a / b; end = my + sl * (n - 1 - mx); }
      for (let j = 1; j <= 4; j++) { const p = end + sl * j + (once ? 0 : sigma * R.n()); P.push(p); off.push(p - (s * 4 + j)); }
    }
    return off;
  }
  return { rng, RIGHT, LEFT, ROW, frame, video, VR, VL, noise, bunches, denoise, picks, kind, compress, codeGap, score, cells, RULE, reach, pairs, MODELS, bill, chain, H100 };
})();
if (typeof module !== 'undefined') module.exports = VG;
