// 训练实验 01、06 用的小模型：按字切 token，看前 8 个字，猜下一个字。
// 运行：node labs-src/llm-nondeterminism/train_tiny.mjs  → 写出 public/labs/llm-nondeterminism/model.js（BF16 权重，base64）
// 语料是自己写的几段介绍上海的话，花括号里是几种写法和它们的次数比。
import fs from 'node:fs';
const HERE = new URL('.', import.meta.url).pathname;
const TEXT = [
  '上海在', [['中国东部', 5], ['长江入海口', 3], ['东海边上', 2]], '，是中国人口最多的城市之一。',
  '黄浦江从城里流过，西岸是外滩，东岸是陆家嘴。',
  '这里夏天', [['又热又湿', 1], ['闷热多雨', 1]], '，冬天', [['湿冷', 1], ['阴冷', 1]], '，', [['春天', 1], ['秋天', 1]], '最舒服。',
  '想看老房子，可以去', [['武康路', 1], ['思南路', 1]], '；想看江景，可以坐', [['轮渡', 1], ['游船', 1]], '。',
];
const K = 8, D = 8, H = 64, STEPS = +(process.argv[2] || 1500), SEED = +(process.argv[3] || 4), LR = 0.01;
// 展开成所有写法（带次数）
let docs = [['', 1]];
for (const part of TEXT) docs = typeof part === 'string' ? docs.map(([s, w]) => [s + part, w]) : docs.flatMap(([s, w]) => part.map(([t, u]) => [s + t, w * u]));
const END = '␄', PAD = '␂';
const vocab = [PAD, END, ...[...new Set('上海在中长东' + docs.map(([s]) => s).join(''))]];   // 中、长、东排在一起，概率条上的次序就和文章一样
const id = Object.fromEntries(vocab.map((c, i) => [c, i])); const V = vocab.length;
// 相同的开头合在一起，目标是「下一个字各出现几次」
const ctx = new Map();
for (const [s, w] of docs) { const a = [...Array(K).fill(0), ...[...s].map((c) => id[c]), 1]; for (let i = K + 3; i < a.length; i++) { const key = a.slice(i - K, i).join(','); if (!ctx.has(key)) ctx.set(key, new Map()); const m = ctx.get(key); m.set(a[i], (m.get(a[i]) || 0) + w); } }
const data = [...ctx].map(([k, m]) => { const tot = [...m.values()].reduce((a, b) => a + b, 0); return { x: k.split(',').map(Number), y: [...m].map(([t, w]) => [t, w / tot]), w: Math.sqrt(tot) }; });
const wsum = data.reduce((s, d) => s + d.w, 0);
let r = SEED >>> 0; const rnd = () => { r = (r + 0x6D2B79F5) >>> 0; let t = r; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const gauss = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd());
const mk = (n, s) => Float64Array.from({ length: n }, () => gauss() * s);
const P = { E: mk(V * D, 0.5), W: mk(H * K * D, 1 / Math.sqrt(K * D)), b: new Float64Array(H), U: mk(V * H, 1 / Math.sqrt(H)), c: new Float64Array(V) };
const G = {}, M = {}, S = {}; for (const k in P) { G[k] = new Float64Array(P[k].length); M[k] = new Float64Array(P[k].length); S[k] = new Float64Array(P[k].length); }
const N = K * D; const x = new Float64Array(N), h = new Float64Array(H), z = new Float64Array(V), dh = new Float64Array(H), dx = new Float64Array(N);
let loss;
for (let step = 1; step <= STEPS; step++) {
  loss = 0; for (const k in G) G[k].fill(0);
  for (const d of data) {
    for (let i = 0; i < K; i++) for (let j = 0; j < D; j++) x[i * D + j] = P.E[d.x[i] * D + j];
    for (let i = 0; i < H; i++) { let s = P.b[i]; for (let j = 0; j < N; j++) s += P.W[i * N + j] * x[j]; h[i] = s > 0 ? s : 0; }
    let mx = -1e9; for (let i = 0; i < V; i++) { let s = P.c[i]; for (let j = 0; j < H; j++) s += P.U[i * H + j] * h[j]; z[i] = s; if (s > mx) mx = s; }
    let tot = 0; for (let i = 0; i < V; i++) { z[i] = Math.exp(z[i] - mx); tot += z[i]; } for (let i = 0; i < V; i++) z[i] /= tot;
    const w = d.w / wsum; for (const [t, p] of d.y) { loss -= w * p * Math.log(z[t] / p); } for (const [t, p] of d.y) z[t] -= p;
    dh.fill(0); for (let i = 0; i < V; i++) { const g = z[i] * w; G.c[i] += g; for (let j = 0; j < H; j++) { G.U[i * H + j] += g * h[j]; dh[j] += g * P.U[i * H + j]; } }
    dx.fill(0); for (let i = 0; i < H; i++) if (h[i] > 0) { const g = dh[i]; G.b[i] += g; for (let j = 0; j < N; j++) { G.W[i * N + j] += g * x[j]; dx[j] += g * P.W[i * N + j]; } }
    for (let i = 0; i < K; i++) for (let j = 0; j < D; j++) G.E[d.x[i] * D + j] += dx[i * D + j];
  }
  const lr = LR * (step < STEPS * .7 ? 1 : 0.1);
  for (const k in P) { const p = P[k], g = G[k], m = M[k], s = S[k]; for (let i = 0; i < p.length; i++) { m[i] = .9 * m[i] + .1 * g[i]; s[i] = .999 * s[i] + .001 * g[i] * g[i]; p[i] -= lr * (m[i] / (1 - .9 ** step)) / (Math.sqrt(s[i] / (1 - .999 ** step)) + 1e-8); } }
}
const bf16bits = (v) => { const a = new Uint32Array(new Float32Array([v]).buffer)[0], low = a & 0xffff; let hi = a >>> 16; if (low > 0x8000 || (low === 0x8000 && hi & 1)) hi++; return hi; };
const enc = (a) => { const o = Buffer.alloc(a.length * 2); a.forEach((v, i) => o.writeUInt16LE(bf16bits(v), i * 2)); return o.toString('base64'); };
const params = Object.values(P).reduce((s, a) => s + a.length, 0);
const model = { K, D, H, V, params, vocab: vocab.join(''), E: enc(P.E), W: enc(P.W), b: enc(P.b), U: enc(P.U), c: enc(P.c) };
fs.writeFileSync(HERE + '../../public/labs/llm-nondeterminism/model.js', '/* 由 labs-src/llm-nondeterminism/train_tiny.mjs 生成：按字猜下一个字的小模型，权重是 BF16 */\nwindow.TINY=' + JSON.stringify(model) + ';\n');
console.log({ docs: docs.length, contexts: data.length, V, params, loss });
