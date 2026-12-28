/* 《模型是怎么听的》一讲的计算核心：实验页（由 toy.py 内联进 index.html）与 node 核对脚本共用同一份代码。
   声音全部是合成的（固定种子），采样率 16,000 Hz；频谱图的切法、mel 频带、取对数的办法与 Whisper 官方代码一致。 */
const SND = (() => {
  const SR = 16000, TAU = 2 * Math.PI;
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

  /* ———— 8 个采样点的小例子 ———— */
  const cosK = (k, N = 8) => Array.from({ length: N }, (_, n) => Math.cos(TAU * k * n / N));
  const sinK = (k, N = 8) => Array.from({ length: N }, (_, n) => Math.sin(TAU * k * n / N));
  const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
  const mix = (waves, shift = 0, N = 8) => Array.from({ length: N }, (_, n) => waves.reduce((s, w) => s + w.A * Math.cos(TAU * w.k * (n + shift) / N), 0));
  /* 频率 f 的音用采样率 fs 去量，从点里看到的频率：和最近的 fs 整数倍差多少 */
  const alias = (f, fs) => Math.abs(f - Math.round(f / fs) * fs);

  /* ———— 合成声音 ———— */
  const FORM = [[800, 90, 1], [1200, 110, 0.7], [2600, 160, 0.22], [3600, 220, 0.1]];   // 口腔放大的几处：中心 Hz、宽 Hz、倍数
  const gain = (f) => 0.004 + FORM.reduce((s, [F, B, g]) => s + g / (1 + ((f - F) / B) ** 2), 0);
  const fade = (i, n, m) => Math.min(1, i / m, (n - 1 - i) / m);
  function vowel(sec, f0a, f0b) {                      // 声带每秒开合 f0 次：f0 的整数倍全都有，再按口腔放大
    const n = Math.round(sec * SR), x = new Float64Array(n), H = Math.floor(7600 / Math.max(f0a, f0b)); let ph = 0;
    for (let i = 0; i < n; i++) { const f0 = f0a + (f0b - f0a) * i / n; for (let h = 1; h <= H; h++) x[i] += gain(h * f0) / Math.sqrt(h) * Math.cos(h * ph); x[i] *= fade(i, n, 320); ph += TAU * f0 / SR; }
    return norm(x, 0.8);
  }
  function hiss(sec, seed = 3) {                       // 「嘶」：随机数过一个中心 5,500 Hz 的带通滤波器
    const n = Math.round(sec * SR), R = rng(seed), x = new Float64Array(n), w = TAU * 5500 / SR, al = Math.sin(w) / 2.4, a0 = 1 + al, a1 = -2 * Math.cos(w) / a0, a2 = (1 - al) / a0, b = al / a0;
    let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
    for (let i = 0; i < n; i++) { const u = R() * 2 - 1, y = b * (u - x2) - a1 * y1 - a2 * y2; x2 = x1; x1 = u; y2 = y1; y1 = y; x[i] = y * fade(i, n, 640); }
    return norm(x, 0.4);
  }
  function clap(sec, seed = 5) {                       // 拍手：一瞬间的随机数，很快衰减
    const n = Math.round(sec * SR), R = rng(seed), x = new Float64Array(n);
    for (let i = 0; i < n; i++) x[i] = (R() * 2 - 1) * Math.exp(-i / (0.004 * SR));
    return norm(x, 0.8);
  }
  function norm(x, peak) { let m = 0; for (const v of x) m = Math.max(m, Math.abs(v)); for (let i = 0; i < x.length; i++) x[i] *= peak / m; return x; }
  function place(sec, parts) { const x = new Float64Array(Math.round(sec * SR)); for (const [t, y] of parts) { const o = Math.round(t * SR); for (let i = 0; i < y.length && o + i < x.length; i++) x[o + i] += y[i]; } return x; }
  const F1 = 1000, F2 = 1160, CK = [0.185, 0.215];
  const SOUNDS = {
    all: () => place(1, [[0.08, vowel(0.34, 125, 125)], [0.5, hiss(0.26)], [0.86, clap(0.08)]]),
    a: () => place(0.8, [[0.1, vowel(0.6, 125, 125)]]),
    down: () => place(0.8, [[0.1, vowel(0.6, 170, 110)]]),
    up: () => place(0.8, [[0.1, vowel(0.6, 110, 190)]]),
    s: () => place(0.8, [[0.1, hiss(0.6)]]),
    clap: () => place(0.8, [[0.2, clap(0.1)], [0.5, clap(0.1, 9)]]),
    pair: () => { const n = 0.4 * SR, x = new Float64Array(n); for (let i = 0; i < n; i++) x[i] = 0.2 * (Math.cos(TAU * F1 * i / SR) + Math.cos(TAU * F2 * i / SR)) * fade(i, n, 960); for (const t of CK) x[Math.round(t * SR)] += 0.6; return x; },
  };

  /* ———— 快速傅里叶变换：长度能拆成 2 和 5 的乘积时，把大的拆成小的算，结果和逐条做点积完全一样 ———— */
  const TW = {};
  function fft(re, im) {
    const n = re.length; if (n === 1) return [re, im];
    const p = n % 2 === 0 ? 2 : n % 5 === 0 ? 5 : n, m = n / p, sub = [];
    for (let r = 0; r < p; r++) { const a = new Float64Array(m), b = new Float64Array(m); for (let i = 0; i < m; i++) { a[i] = re[i * p + r]; b[i] = im[i * p + r]; } sub.push(m === 1 ? [a, b] : fft(a, b)); }
    const T = TW[n] || (TW[n] = [Float64Array.from({ length: n }, (_, i) => Math.cos(TAU * i / n)), Float64Array.from({ length: n }, (_, i) => -Math.sin(TAU * i / n))]);
    const A = new Float64Array(n), B = new Float64Array(n);
    for (let k = 0; k < n; k++) { let s = 0, t = 0; for (let r = 0; r < p; r++) { const c = T[0][(r * k) % n], d = T[1][(r * k) % n], u = sub[r][0][k % m], v = sub[r][1][k % m]; s += u * c - v * d; t += u * d + v * c; } A[k] = s; B[k] = t; }
    return [A, B];
  }
  /* 切窗：每段 win 个采样点，每次往后挪 hop 个；第 i 段的正中间在 i·hop，两头不够的补 0；每段先乘 Hann 窗把两头压低 */
  function stft(x, win, hop) {
    const F = Math.floor(x.length / hop), K = win / 2 + 1, P = new Float64Array(F * K), w = Float64Array.from({ length: win }, (_, i) => 0.5 - 0.5 * Math.cos(TAU * i / win));
    for (let f = 0; f < F; f++) {
      const re = new Float64Array(win), im = new Float64Array(win), o = f * hop - win / 2;
      for (let i = 0; i < win; i++) { const j = o + i; if (j >= 0 && j < x.length) re[i] = x[j] * w[i]; }
      const [a, b] = fft(re, im); for (let k = 0; k < K; k++) P[f * K + k] = a[k] * a[k] + b[k] * b[k];
    }
    return { F, K, P, df: SR / win, dt: hop / SR };
  }
  /* ———— 频带：mel 用 Whisper 官方那张表的刻度（1,000 Hz 以下等距，以上按对数） ———— */
  const LS = Math.log(6.4) / 27, toMel = (f) => (f < 1000 ? f * 3 / 200 : 15 + Math.log(f / 1000) / LS), toHz = (m) => (m < 15 ? m * 200 / 3 : 1000 * Math.exp((m - 15) * LS));
  function bank(n, kind, K = 201) {
    const M = kind === 'mel' ? toMel(SR / 2) : SR / 2, pts = Array.from({ length: n + 2 }, (_, i) => (kind === 'mel' ? toHz(M * i / (n + 1)) : M * i / (n + 1))), df = SR / 2 / (K - 1), W = [];
    for (let b = 0; b < n; b++) { const [l, c, r] = pts.slice(b, b + 3), row = new Float64Array(K); for (let k = 0; k < K; k++) { const f = k * df; row[k] = Math.max(0, Math.min((f - l) / (c - l), (r - f) / (r - c))) * 2 / (r - l); } W.push(row); }
    return { W, centers: pts.slice(1, -1), pts };
  }
  function apply(S, B) { const n = B.W.length, P = new Float64Array(S.F * n); for (let f = 0; f < S.F; f++) for (let b = 0; b < n; b++) { let s = 0; const w = B.W[b]; for (let k = 0; k < S.K; k++) if (w[k]) s += w[k] * S.P[f * S.K + k]; P[f * n + b] = s; } return { F: S.F, K: n, P, dt: S.dt }; }
  /* 取对数：比最响处低 dec 个数量级以下的一律当作低 dec 个数量级，再换成 0–1。Whisper 用 8；页面上色用 5，对比更清楚 */
  function level(S, dec = 8) { const L = new Float64Array(S.P.length); let m = -10; for (let i = 0; i < L.length; i++) { L[i] = Math.log10(Math.max(S.P[i], 1e-10)); if (L[i] > m) m = L[i]; } const lo = Math.max(m - dec, -10), sp = Math.max(m - lo, 1e-9); for (let i = 0; i < L.length; i++) L[i] = Math.max(0, (L[i] - lo) / sp); return L; }
  /* 把 fs 采样的一串点还原成 out 采样率的波形：每个点放一条 sinc 曲线再加起来（两边各取 24 个点） */
  function rebuild(pts, fs, out, sec) { const n = Math.round(sec * out), y = new Float32Array(n), R = 24; for (let i = 0; i < n; i++) { const t = i / out * fs, c = Math.floor(t); let s = 0; for (let j = Math.max(0, c - R + 1); j <= Math.min(pts.length - 1, c + R); j++) { const u = t - j, w = 0.5 + 0.5 * Math.cos(Math.PI * u / (R + 0.5)); s += pts[j] * w * (Math.abs(u) < 1e-9 ? 1 : Math.sin(Math.PI * u) / (Math.PI * u)); } y[i] = s; } return y; }
  /* token 账：秒数 → 采样点、帧、位置 */
  const counts = (sec) => ({ samples: Math.round(sec * SR), frames: Math.round(sec * 100), pos: Math.round(sec * 50) });
  return { SR, rng, cosK, sinK, dot, mix, alias, SOUNDS, fft, stft, bank, apply, level, rebuild, counts, toMel, toHz, F1, F2, CK };
})();
