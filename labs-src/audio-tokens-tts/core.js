/* 《音频 token 与语音合成》一讲的计算核心：实验页（由 toy.py 内联进 index.html）与 node 脚本（train.mjs、verify.mjs）共用同一份代码。
   声音全部是用公式合成的，采样率 16,000 Hz。编码器和解码器是手写的，不是训练出来的网络：
   编码器把每 80 ms 的声音变成 26 个数（24 个 mel 频带的强弱、音高、声带有没有在振），解码器按这 26 个数把声音重新发出来。
   码本是用 k-means 在另一批合成语音上训练的；写编号的小模型也是。 */
const VOX = (() => {
  const SR = 16000, HOP = 1280, FPS = SR / HOP, TAU = 2 * Math.PI, NB = 24, DIM = NB + 2;
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const gauss = (R) => Math.sqrt(-2 * Math.log(R() + 1e-12)) * Math.cos(TAU * R());

  /* ———— 码本：找最近的、逐层量化、k-means。平面上的例子和真的声音用的是同一段 ———— */
  const d2 = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) { const d = a[i] - b[i]; s += d * d; } return s; };
  function nearest(v, book) { let j = 0, m = Infinity; if (v.length === 2) { const a = v[0], b = v[1]; for (let i = 0; i < book.length; i++) { const p = a - book[i][0], q = b - book[i][1], d = p * p + q * q; if (d < m - 1e-12) { m = d; j = i; } } return j; } for (let i = 0; i < book.length; i++) { const d = d2(v, book[i]); if (d < m - 1e-12) { m = d; j = i; } } return j; }
  /* 逐层：每层挑离「剩下的」最近的一个，记编号，再减掉 */
  function rvq(v, books) {
    let r = Array.from(v), q = r.map(() => 0); const codes = [], res = [r], errs = [];
    for (const b of books) { const j = nearest(r, b), c = b[j]; codes.push(j); q = q.map((x, i) => x + c[i]); r = r.map((x, i) => x - c[i]); res.push(r); errs.push(r.reduce((s, x) => s + x * x, 0)); }
    return { codes, q, res, errs };
  }
  const sumCodes = (codes, books, L = codes.length) => { const q = new Array(books[0][0].length).fill(0); for (let k = 0; k < L; k++) { const c = books[k][codes[k]]; for (let i = 0; i < q.length; i++) q[i] += c[i]; } return q; };
  /* k-means 走一轮：先分组，再把每个码字搬到自己那组的平均位置；没人选的码字原地不动 */
  function kmStep(X, book) {
    const D = book[0].length, s = book.map(() => new Float64Array(D)), n = new Array(book.length).fill(0), own = new Array(X.length); let e = 0;
    X.forEach((x, i) => { const j = nearest(x, book); own[i] = j; e += d2(x, book[j]); n[j]++; for (let k = 0; k < D; k++) s[j][k] += x[k]; });
    return { own, n, err: e / X.length, next: book.map((c, j) => (n[j] ? Array.from(s[j], (v) => v / n[j]) : Array.from(c))) };
  }

  /* ———— 合成原声：声带的脉冲过四个共振峰；「嘶」是随机数过一个带通 ———— */
  const CHARS = ['啊', '喔', '鹅', '咿', '呜', '吁', '嘶'];
  const FORM = [[800, 1200, 2500, 3500], [480, 820, 2500, 3500], [480, 1250, 2450, 3500], [290, 2250, 2950, 3600], [330, 740, 2400, 3400], [290, 1900, 2300, 3400], null];
  const BW = [90, 110, 160, 220];
  /* text：字的下标数组（−1 是停顿）；voice：{f0 声带每秒开合几次, size 口腔大小（共振峰乘几倍）}；dur：每个字几格（每格 80 ms） */
  function speak(text, voice, dur, R, opt = {}) {
    const lead = opt.lead ?? 1, tail = opt.tail ?? 1, F = lead + dur.reduce((a, b) => a + b, 0) + tail, n = F * HOP, x = new Float64Array(n);
    const seg = []; let t = lead; text.forEach((c, i) => { seg.push([c, t * HOP, (t + dur[i]) * HOP]); t += dur[i]; });
    const T0 = lead * HOP, T1 = t * HOP, st = seg.length; let ph = 0, cur = 0; const z1 = [0, 0, 0, 0], z2 = [0, 0, 0, 0]; let hx1 = 0, hx2 = 0, hy1 = 0, hy2 = 0, lp = 0;
    const acc = opt.acc ?? 0.06, bend = opt.bend ?? 0.14, vib = opt.vib ?? 0.01;
    const fm = FORM[text.find((c) => c >= 0 && FORM[c]) ?? 0].slice(); let av = 0, an = 0, co = [];
    const w = TAU * 5200 / SR, al = Math.sin(w) / 2, a0 = 1 + al, na1 = -2 * Math.cos(w) / a0, na2 = (1 - al) / a0, nb = al / a0;
    for (let i = 0; i < n; i++) {
      while (cur < st - 1 && i >= seg[cur][2]) cur++;
      const [c, s, e] = seg[cur], on = i >= T0 && i < T1, voiced = on && c >= 0 && FORM[c], fric = on && c === 6;
      const inb = Math.min((i - s) / (0.02 * SR), (e - i) / (0.02 * SR), 1);
      av += ((voiced ? 1 : 0) - av) * 0.0035; an += ((fric ? Math.max(0, inb) : 0) - an) * 0.004;
      if (i % 40 === 0) {
        if (voiced) for (let k = 0; k < 4; k++) fm[k] += (FORM[c][k] * (k < 3 ? voice.size : 1) - fm[k]) * 0.09;
        co = fm.map((f, k) => { const r = Math.exp(-Math.PI * BW[k] / SR), b = 2 * r * Math.cos(TAU * f / SR), d = -r * r; return [1 - b - d, b, d]; });
      }
      const u = (i - T0) / (T1 - T0), pos = c >= 0 ? (i - s) / (e - s) : 0;
      const f0 = voice.f0 * Math.pow(2, bend * (0.5 - u) + acc * Math.sin(Math.PI * Math.min(1, Math.max(0, pos))) + vib * Math.sin(TAU * 5 * i / SR));
      ph += f0 / SR; if (ph >= 1) ph -= 1;
      const g = ph < 0.4 ? 0.5 - 0.5 * Math.cos(Math.PI * ph / 0.4) : ph < 0.56 ? Math.cos(Math.PI / 2 * (ph - 0.4) / 0.16) : 0, src = g + 0.01 * (R() - 0.5);   // 声带慢慢打开、很快合上，放出一团气
      let y = (src - lp) * 6 * av; lp = src;
      for (let k = 0; k < 4; k++) { const v = co[k][0] * y + co[k][1] * z1[k] + co[k][2] * z2[k]; z2[k] = z1[k]; z1[k] = v; y = v; }
      const nz = R() * 2 - 1, h = nb * (nz - hx2) - na1 * hy1 - na2 * hy2; hx2 = hx1; hx1 = nz; hy2 = hy1; hy1 = h;
      x[i] = y + h * 0.12 * an;
    }
    let m = 0; for (const v of x) m = Math.max(m, Math.abs(v)); const lv = opt.level ?? 0.7; for (let i = 0; i < n; i++) x[i] *= lv / m;
    return x;
  }
  /* 不是说话的声音：三声铃 */
  function bell() { const n = 3 * SR - 0 | 0, N = Math.floor(n / HOP) * HOP, x = new Float64Array(N); for (const [t, f] of [[0.1, 660], [0.9, 880], [1.7, 1320]]) { const o = Math.round(t * SR); for (let i = o; i < N; i++) { const u = (i - o) / SR; for (const [r, a, d] of [[1, 1, 2.2], [2.76, 0.6, 4], [5.4, 0.35, 7]]) if (f * r < 7600) x[i] += a * Math.exp(-u * d) * Math.sin(TAU * f * r * u) * Math.min(1, u * 400); } } let m = 0; for (const v of x) m = Math.max(m, Math.abs(v)); return x.map((v) => v * 0.7 / m); }

  /* ———— 编码器 ———— */
  function fft(re, im) { const n = re.length; for (let i = 1, j = 0; i < n; i++) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } } for (let L = 2; L <= n; L <<= 1) { const a = -TAU / L, wr = Math.cos(a), wi = Math.sin(a); for (let i = 0; i < n; i += L) { let cr = 1, ci = 0; for (let k = 0; k < L / 2; k++) { const p = i + k, q = p + L / 2, r = re[q] * cr - im[q] * ci, s = re[q] * ci + im[q] * cr; re[q] = re[p] - r; im[q] = im[p] - s; re[p] += r; im[p] += s; const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t; } } } }
  const LS = Math.log(6.4) / 27, toMel = (f) => (f < 1000 ? f * 3 / 200 : 15 + Math.log(f / 1000) / LS), toHz = (m) => (m < 15 ? m * 200 / 3 : 1000 * Math.exp((m - 15) * LS));
  const WIN = 512, KB = WIN / 2 + 1, HANN = Float64Array.from({ length: WIN }, (_, i) => 0.5 - 0.5 * Math.cos(TAU * i / WIN));
  const PTS = Array.from({ length: NB + 2 }, (_, i) => toHz(toMel(80) + (toMel(7800) - toMel(80)) * i / (NB + 1))), CEN = PTS.slice(1, -1);
  const BANK = CEN.map((c, b) => { const l = PTS[b], r = PTS[b + 2], row = []; let s = 0; for (let k = 0; k < KB; k++) { const f = k * SR / WIN, w = Math.max(0, Math.min((f - l) / (c - l), (r - f) / (r - c))); if (w > 0) { row.push([k, w]); s += w; } } return row.map(([k, w]) => [k, w / s]); });
  const FLOOR = -9, PMID = Math.log2(150);        // 强度取以 10 为底的对数，低于 −9 的当作 −9
  const HE = HANN.reduce((s, v) => s + v * v, 0);
  function pitchAt(x, c) {                          // 音高：声音和挪了几格的自己比，最像的那个间隔就是声带开合一次的时间
    const L = 640, o = Math.max(0, Math.min(x.length - L - 260, c - L / 2 - 130)); let e0 = 0; for (let i = 0; i < L; i++) e0 += x[o + i] ** 2; if (e0 < 1e-4) return [0, 0];
    const lo = 48, hi = 230, ac = []; let best = 0; for (let g = lo; g <= hi; g++) { let s = 0, e = 0; for (let i = 0; i < L; i++) { s += x[o + i] * x[o + i + g]; e += x[o + i + g] ** 2; } ac[g] = s / Math.sqrt(e0 * e + 1e-12); if (ac[g] > best) best = ac[g]; }
    let g = lo; for (; g <= hi; g++) if (ac[g] > best * 0.93 && ac[g] >= (ac[g - 1] ?? -1) && ac[g] >= (ac[g + 1] ?? -1)) break; if (g > hi) return [0, 0];
    const a = ac[g - 1] ?? ac[g], b = ac[g], d = ac[g + 1] ?? ac[g], off = a - 2 * b + d ? 0.5 * (a - d) / (a - 2 * b + d) : 0;
    return [SR / (g + Math.max(-0.5, Math.min(0.5, off))), best];
  }
  /* 26 个数：0–23 频带强弱（取对数），24 音高（倍频程 × 3），25 声带振不振（0 或 1）×1.5。乘的倍数决定各项在「最近」里占多大分量 */
  const WP = 3, WV = 1.5;
  function encode(x) {
    const F = Math.floor(x.length / HOP), out = [], re = new Float64Array(WIN), im = new Float64Array(WIN); let last = 0; const raw = [];
    for (let f = 0; f < F; f++) {
      const P = new Float64Array(KB); let cnt = 0;
      for (let o = f * HOP + 64; o + WIN <= (f + 1) * HOP + 64 + 160; o += 160) { for (let i = 0; i < WIN; i++) { re[i] = (x[o + i] ?? 0) * HANN[i]; im[i] = 0; } fft(re, im); for (let k = 0; k < KB; k++) P[k] += (re[k] * re[k] + im[k] * im[k]) / (HE * SR) * 2; cnt++; }
      const v = BANK.map((row) => Math.max(FLOOR, Math.log10(row.reduce((s, [k, w]) => s + w * P[k], 0) / cnt + 1e-12)));
      const [p, q] = pitchAt(x, f * HOP + HOP / 2); const on = q > 0.8 && p > 65; if (on) last = Math.log2(p); raw.push([v, on ? Math.log2(p) : null, on ? 1 : 0]);
    }
    let nx = null; const bk = raw.map((r) => r[1]); for (let f = F - 1; f >= 0; f--) { if (bk[f] !== null) nx = bk[f]; else if (nx !== null) bk[f] = nx; } let pv = PMID; for (let f = 0; f < F; f++) { if (bk[f] === null) bk[f] = pv; else pv = bk[f]; }
    raw.forEach(([v, , on], f) => out.push([...v, (bk[f] - PMID) * WP, on * WV])); return out;
  }
  /* ———— 解码器：音高决定哪些整数倍的振动，频带强弱决定每一条多响；声带没在振的部分用随机数补 ———— */
  const MC = CEN.map(toMel);
  function envAt(v, f) { const m = toMel(f); if (m <= MC[0]) return v[0]; if (m >= MC[NB - 1]) return v[NB - 1]; const u = (m - MC[0]) / (MC[1] - MC[0]), i = Math.min(NB - 2, Math.floor(u)), a = (m - MC[i]) / (MC[i + 1] - MC[i]); return v[i] + (v[i + 1] - v[i]) * a; }
  function decode(V, seed = 7) {
    const F = V.length, n = F * HOP, y = new Float32Array(n), R = rng(seed), ST = 80, blocks = n / ST, H = 90, ph = new Float64Array(H + 1), A = new Float64Array(H + 1); for (let h = 0; h <= H; h++) ph[h] = TAU * R();
    const at = (t) => { const p = t / HOP - 0.5, i = Math.max(0, Math.min(F - 1, Math.floor(p))), j = Math.min(F - 1, i + 1), a = Math.max(0, Math.min(1, p - i)); return V[i].map((v, k) => v + (V[j][k] - v) * a); };
    for (let b = 0; b < blocks; b++) {
      const v = at((b + 0.5) * ST), f0 = Math.pow(2, v[NB] / WP + PMID), vc = Math.max(0, Math.min(1, (v[NB + 1] / WV - 0.25) * 2));
      for (let h = 1; h <= H; h++) {
        const f = h * f0, a = f < 7600 ? Math.sqrt(2 * Math.pow(10, envAt(v, f)) * f0) * vc : 0, a0 = A[h]; A[h] = a; if (a0 < 1e-5 && a < 1e-5) { ph[h] += TAU * f / SR * ST; continue; }
        const dw = TAU * f / SR; let p = ph[h]; for (let i = 0; i < ST; i++) { p += dw; y[b * ST + i] += (a0 + (a - a0) * i / ST) * Math.sin(p); } ph[h] = p % TAU;
      }
    }
    const NW = 512, NH = 128; for (let o = -NW + NH; o < n; o += NH) { const v = at(Math.max(0, o + NW / 2)), un = Math.max(0, Math.min(1, 1 - (v[NB + 1] / WV - 0.25) * 2)); if (un < 0.01) continue; const re = new Float64Array(NW), im = new Float64Array(NW); for (let k = 1; k < NW / 2; k++) { const f = k * SR / NW, a = f > 60 && f < 7900 ? Math.sqrt(Math.pow(10, envAt(v, f)) * SR / 2 * NW) * un : 0, p = TAU * R(); re[k] = a * Math.cos(p); im[k] = a * Math.sin(p); re[NW - k] = re[k]; im[NW - k] = -im[k]; } fft(re, im); for (let i = 0; i < NW; i++) if (o + i >= 0 && o + i < n) y[o + i] += re[i] / NW * HANN[i] * 0.8165; }
    let m = 0; for (const v of y) m = Math.max(m, Math.abs(v)); if (m > 0.98) for (let i = 0; i < n; i++) y[i] *= 0.98 / m; return y;
  }
  /* 两组向量平均差多少（都是取绝对值再求平均）：频带用 dB（能量的对数差 × 10），音高用半音 */
  function diff(A, B) { let s = 0, n = 0, p = 0, m = 0; A.forEach((a, f) => { const b = B[f]; for (let i = 0; i < NB; i++) { s += Math.abs(a[i] - b[i]); n++; } if (a[NB + 1] > WV / 2) { p += Math.abs(a[NB] - b[NB]) / WP * 12; m++; } }); return { db: 10 * s / n, semi: m ? p / m : 0 }; }

  /* ———— 写编号的小模型：一个看上文的大网络，每格走一次；一个小网络，每格走 8 次，一层层把 8 个编号写完 ———— */
  const NC = CHARS.length + 1, NP = 7, IN = NC + NC + 1 + NP + DIM + DIM + 1;   // 当前字、下一个字（多一格是「没有了」）、念到第几格、上一格的声音、样本嗓音、有没有样本
  const cid = (c) => (c < 0 ? CHARS.length : c);
  function ctx(cur, nxt, pos, prev, prompt) { const x = new Float32Array(IN); x[cid(cur)] = 1; x[NC + (nxt === null ? NC : cid(nxt))] = 1; let o = NC + NC + 1; x[o + Math.min(NP - 1, pos)] = 1; o += NP; for (let i = 0; i < DIM; i++) x[o + i] = prev ? prev[i] / (i < NB ? 3 : 1) + (i < NB ? 2 : 0) : 0; o += DIM; if (prompt) { for (let i = 0; i < DIM; i++) x[o + i] = prompt[i] / (i < NB ? 3 : 1) + (i < NB ? 2 : 0); x[o + DIM] = 1; } return x; }
  function trunk(M, x) { const H = M.H, h = new Float32Array(H); for (let j = 0; j < H; j++) h[j] = M.b1[j]; for (let i = 0; i < x.length; i++) if (x[i]) for (let j = 0; j < H; j++) h[j] += x[i] * M.W1[i * H + j]; for (let j = 0; j < H; j++) h[j] = Math.tanh(h[j]); return h; }
  function depth(M, k, h, part) { const H = M.H, K = M.K, g = new Float32Array(H), z = new Float64Array(K); for (let j = 0; j < H; j++) { let s = h[j] + M.bk[k * H + j]; for (let i = 0; i < DIM; i++) s += part[i] * M.Wk[(k * DIM + i) * H + j]; g[j] = Math.tanh(s); } for (let c = 0; c < K; c++) { let s = M.bo[k * K + c]; for (let j = 0; j < H; j++) s += g[j] * M.Wo[(k * H + j) * K + c]; z[c] = s; } return z; }
  const endP = (M, h) => { let s = M.be[0]; for (let j = 0; j < M.H; j++) s += h[j] * M.We[j]; return 1 / (1 + Math.exp(-s)); };
  function softmax(z, T = 1) { let m = -Infinity; for (const v of z) m = Math.max(m, v); let s = 0; const p = Array.from(z, (v) => { const e = Math.exp((v - m) / T); s += e; return e; }); return p.map((v) => v / s); }
  const draw = (p, u) => { let s = 0; for (let i = 0; i < p.length; i++) { s += p[i]; if (u < s) return i; } return p.length - 1; };
  /* 样本嗓音：把样本里声带在振的那些格子取平均 */
  function promptVec(V) { const on = V.filter((v) => v[NB + 1] > WV / 2); const u = on.length ? on : V; return u[0].map((_, i) => u.reduce((s, v) => s + v[i], 0) / u.length); }
  /* 照着文字一格一格往下写，直到模型自己写出「念完了」 */
  function write(M, books, text, prompt, seed, T = 0.7) {
    const R = rng(seed), out = []; let i = 0, pos = 0, prev = null;
    while (i < text.length && out.length < 200) {
      const h = trunk(M, ctx(text[i], i + 1 < text.length ? text[i + 1] : null, pos, prev, prompt)); let part = new Array(DIM).fill(0); const codes = [], ps = [];
      for (let k = 0; k < books.length; k++) { const p = softmax(depth(M, k, h, part), T), c = draw(p, R()); codes.push(c); ps.push(p[c]); part = part.map((v, q) => v + books[k][c][q]); }
      const pe = endP(M, h), end = R() < pe; out.push({ i, char: text[i], pos, codes, ps, pe, end, v: part }); prev = part; if (end) { i++; pos = 0; } else pos++;
    }
    return out;
  }
  return { SR, HOP, FPS, NB, DIM, WP, WV, PMID, CEN, CHARS, rng, gauss, d2, nearest, rvq, sumCodes, kmStep, speak, bell, encode, decode, diff, ctx, trunk, depth, endP, softmax, draw, promptVec, write, IN, NC, NP };
})();
