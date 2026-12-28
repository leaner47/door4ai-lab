/* 训练实验 04、06 用的码本和写编号的小模型，写出 public/labs/audio-tokens-tts/codec.js。
   运行：node labs-src/audio-tokens-tts/train.mjs（几分钟；种子固定，结果可重复；文章里的数字由 verify.mjs 读 codec.js 重新算）
   训练语音全部用 core.js 的 speak() 合成：随机的字、随机的嗓音、随机的快慢。 */
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.join(HERE, '../..'), OUT = path.join(ROOT, 'public/labs/audio-tokens-tts/codec.js');
const VOX = new Function(fs.readFileSync(path.join(HERE, 'core.js'), 'utf8') + ';return VOX')();
const { DIM, NB } = VOX, LAYERS = 8, K = +(process.env.K || 16), NU = +(process.env.NU || 900), EP = +(process.env.EP || 16), H = 128;
const R = VOX.rng(20261228), log = (...a) => console.log(((Date.now() - T0) / 1000).toFixed(0) + ' s', ...a), T0 = Date.now();
const pick = (a) => a[Math.floor(R() * a.length)];
/* 一种嗓音：声带每秒开合 85–270 次；开合越快，口腔往往越小，共振峰越高 */
export const voice = (R) => { const f0 = 85 * Math.pow(270 / 85, R()); return { f0, size: 0.94 + 0.22 * Math.log2(f0 / 85) / 1.67 + 0.05 * (R() - 0.5) }; };
const utter = (v) => { const n = 3 + Math.floor(R() * 5), text = []; for (let i = 0; i < n; i++) text.push(i && i < n - 1 && R() < 0.12 && text[i - 1] >= 0 ? -1 : Math.floor(R() * 7)); if (text.every((c) => c === 6 || c < 0)) text[0] = 0; const sp = R() * 2; const dur = text.map((c) => (c < 0 ? 2 + Math.floor(R() * 2) : 3 + Math.floor(sp + R() * 2)));
  return { text, dur, x: VOX.speak(text, v, dur, R, { bend: 0.05 + 0.25 * R(), acc: 0.12 * R(), level: 0.45 + 0.4 * R(), lead: 1, tail: 1 }) }; };
const U = []; for (let i = 0; i < NU; i++) { const v = voice(R), a = utter(v), b = utter(v); a.V = VOX.encode(a.x); b.V = VOX.encode(b.x); a.x = b.x = null; a.other = b; U.push(a); }
const all = []; for (const u of U) for (const V of [u.V, u.other.V]) for (const v of V) all.push(v); log('语音', NU * 2, '段，', all.length, '格');
/* ———— 八张码本，一层一层训：第 k 层只看前面几层剩下的 ———— */
const pool = []; for (let i = 0; i < Math.min(16000, all.length); i++) pool.push(all[Math.floor(R() * all.length)]);
let res = pool.map((v) => Float64Array.from(v)); const books = [];
for (let k = 0; k < LAYERS; k++) {
  let b = [res[Math.floor(R() * res.length)]]; const dmin = res.map((r) => VOX.d2(r, b[0]));               // 起点：离已有码字越远的越容易被选中
  while (b.length < K) { let s = 0; for (const d of dmin) s += d; let u = R() * s, i = 0; for (; i < res.length - 1 && u > dmin[i]; i++) u -= dmin[i]; const c = res[i]; b.push(c); res.forEach((r, j) => { dmin[j] = Math.min(dmin[j], VOX.d2(r, c)); }); }
  let st; for (let it = 0; it < 25; it++) { st = VOX.kmStep(res, b); b = st.next; }
  b = b.map((c) => Array.from(c, (v) => Math.round(v * 1000) / 1000)); books.push(b); res = res.map((r) => { const c = b[VOX.nearest(r, b)]; return r.map((v, i) => v - c[i]); });
  log('第', k + 1, '层  每格平均误差', st.err.toFixed(3));
}
/* ———— 写编号的小模型 ———— */
const S = []; for (const u of U) for (const [a, b] of [[u, u.other], [u.other, u]]) { const p = VOX.promptVec(b.V), q = a.V.map((v) => VOX.rvq(v, books)); let f = 1; const seq = []; a.text.forEach((c, i) => { for (let j = 0; j < a.dur[i]; j++, f++) seq.push([f, c, i + 1 < a.text.length ? a.text[i + 1] : null, j, j === a.dur[i] - 1 ? 1 : 0]); }); let prev = null; for (const [f, c, n, j, e] of seq) { S.push({ c, n, j, prev, p, codes: q[f].codes, e }); prev = q[f].q; } }
log('训练格数', S.length);
const IN = VOX.IN, P = {}; const mk = (name, n, s) => { const w = new Float32Array(n); for (let i = 0; i < n; i++) w[i] = VOX.gauss(R) * s; P[name] = { w, g: new Float32Array(n), m: new Float32Array(n), v: new Float32Array(n) }; };
mk('W1', IN * H, 0.12); mk('b1', H, 0); mk('Wk', LAYERS * DIM * H, 0.1); mk('bk', LAYERS * H, 0); mk('Wo', LAYERS * H * K, 0.05); mk('bo', LAYERS * K, 0); mk('We', H, 0.02); mk('be', 1, 0);
let step = 0; const adam = (lr) => { step++; const a1 = 1 - 0.9 ** step, a2 = 1 - 0.999 ** step; for (const q of Object.values(P)) { const { w, g, m, v } = q; for (let i = 0; i < w.length; i++) { const d = g[i]; m[i] = 0.9 * m[i] + 0.1 * d; v[i] = 0.999 * v[i] + 0.001 * d * d; w[i] -= lr * (m[i] / a1) / (Math.sqrt(v[i] / a2) + 1e-8); g[i] = 0; } } };
const idx = S.map((_, i) => i), BS = 64, LR = 0.003, total = EP * Math.ceil(S.length / BS); const dh = new Float32Array(H), g = new Float32Array(H), dg = new Float32Array(H), z = new Float32Array(K);
for (let ep = 0; ep < EP; ep++) {
  for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; } const L = new Float64Array(LAYERS + 1); let n = 0;
  for (let b0 = 0; b0 < idx.length; b0 += BS) {
    const bs = Math.min(BS, idx.length - b0);
    for (let b = 0; b < bs; b++) {
      const s = S[idx[b0 + b]], x = VOX.ctx(s.c, s.n, s.j, s.prev, R() < 0.12 ? null : s.p), W1 = P.W1.w, h = new Float32Array(H), nz = []; for (let i = 0; i < IN; i++) if (x[i]) nz.push(i);
      for (let j = 0; j < H; j++) h[j] = P.b1.w[j]; for (const i of nz) { const o = i * H, xi = x[i]; for (let j = 0; j < H; j++) h[j] += xi * W1[o + j]; } for (let j = 0; j < H; j++) h[j] = Math.tanh(h[j]); dh.fill(0);
      let e = P.be.w[0]; for (let j = 0; j < H; j++) e += h[j] * P.We.w[j]; const pe = 1 / (1 + Math.exp(-e)), de = (pe - s.e) / bs; L[LAYERS] -= Math.log(s.e ? pe : 1 - pe); P.be.g[0] += de; for (let j = 0; j < H; j++) { P.We.g[j] += de * h[j]; dh[j] += de * P.We.w[j]; }
      const part = new Float64Array(DIM);
      for (let k = 0; k < LAYERS; k++) {
        const Wk = P.Wk.w, Wo = P.Wo.w, bk = P.bk.w, bo = P.bo.w; for (let j = 0; j < H; j++) g[j] = h[j] + bk[k * H + j]; for (let i = 0; i < DIM; i++) { const o = (k * DIM + i) * H, a = part[i]; if (a) for (let j = 0; j < H; j++) g[j] += a * Wk[o + j]; } for (let j = 0; j < H; j++) g[j] = Math.tanh(g[j]);
        for (let c = 0; c < K; c++) z[c] = bo[k * K + c]; for (let j = 0; j < H; j++) { const o = (k * H + j) * K, a = g[j]; for (let c = 0; c < K; c++) z[c] += a * Wo[o + c]; }
        let m = -1e9; for (let c = 0; c < K; c++) if (z[c] > m) m = z[c]; let t = 0; for (let c = 0; c < K; c++) { z[c] = Math.exp(z[c] - m); t += z[c]; } const y = s.codes[k]; L[k] -= Math.log(z[y] / t); for (let c = 0; c < K; c++) z[c] = (z[c] / t - (c === y ? 1 : 0)) / bs;
        const gWo = P.Wo.g, gbo = P.bo.g, gWk = P.Wk.g, gbk = P.bk.g; for (let c = 0; c < K; c++) gbo[k * K + c] += z[c]; for (let j = 0; j < H; j++) { const o = (k * H + j) * K, a = g[j]; let d = 0; for (let c = 0; c < K; c++) { gWo[o + c] += a * z[c]; d += Wo[o + c] * z[c]; } dg[j] = d * (1 - a * a); }
        for (let j = 0; j < H; j++) { gbk[k * H + j] += dg[j]; dh[j] += dg[j]; } for (let i = 0; i < DIM; i++) { const o = (k * DIM + i) * H, a = part[i]; if (a) for (let j = 0; j < H; j++) gWk[o + j] += a * dg[j]; }
        const c = books[k][y]; for (let i = 0; i < DIM; i++) part[i] += c[i];
      }
      for (let j = 0; j < H; j++) dh[j] *= 1 - h[j] * h[j]; for (let j = 0; j < H; j++) P.b1.g[j] += dh[j]; const g1 = P.W1.g; for (const i of nz) { const o = i * H, xi = x[i]; for (let j = 0; j < H; j++) g1[o + j] += xi * dh[j]; } n++;
    }
    adam(LR * 0.5 * (1 + Math.cos(Math.PI * step / total)) + 1e-5);
  }
  log('第', ep + 1, '遍  每层损失', Array.from(L.slice(0, LAYERS), (v) => (v / n).toFixed(2)).join(' '), ' 念完没有', (L[LAYERS] / n).toFixed(3));
}
/* ———— 存盘：码本每个数 16 位，模型参数每个数 8 位，每组各记一个倍数 ———— */
const b64 = (ta) => Buffer.from(ta.buffer, ta.byteOffset, ta.byteLength).toString('base64');
const q = (w) => { let m = 0; for (const v of w) m = Math.max(m, Math.abs(v)); const s = m / 127 || 1; return [s, b64(Int8Array.from(w, (v) => Math.round(v / s)))]; };
const data = { layers: LAYERS, K, H, books: b64(Int16Array.from(books.flat(2), (v) => Math.round(v * 1000))), model: Object.fromEntries(Object.entries(P).map(([n, p]) => [n, q(p.w)])) };
fs.mkdirSync(path.dirname(OUT), { recursive: true }); fs.writeFileSync(OUT, `/* 由 labs-src/audio-tokens-tts/train.mjs 生成：8 张码本（各 ${K} 个码字）和写编号的小模型 */\nwindow.VOXDATA=` + JSON.stringify(data) + ';\n'); log('写出', fs.statSync(OUT).size, '字节');
