/* 读 codec.js，把文章和实验里用到的「真的压缩、真的写编号」的数字重新算一遍，写出 verify.json（toy.py 从这里取数）。
   运行：node labs-src/audio-tokens-tts/verify.mjs */
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.join(HERE, '../..');
const src = fs.readFileSync(path.join(HERE, 'core.js'), 'utf8') + '\n' + fs.readFileSync(path.join(HERE, 'demo.js'), 'utf8');
const w = {}; new Function('window', fs.readFileSync(path.join(ROOT, 'public/labs/audio-tokens-tts/codec.js'), 'utf8'))(w);
const { VOX, DEMO } = new Function('atob', src + ';return {VOX,DEMO}')(atob);
const M = DEMO.load(w.VOXDATA), out = {};
/* 实验 04：同一段声音，用 1–8 层 */
for (const id of ['talk', 'high', 'bell']) { const x = DEMO.SOUND[id](), V = VOX.encode(x), rows = []; for (let L = 1; L <= 8; L++) { const Q = V.map((v) => VOX.rvq(v, M.books.slice(0, L)).q), d = VOX.diff(V, Q); rows.push([+d.db.toFixed(3), +d.semi.toFixed(3)]); } const c = VOX.diff(V, VOX.encode(VOX.decode(V))); out[id] = { frames: V.length, samples: x.length, rows, codec: [+c.db.toFixed(3), +c.semi.toFixed(3)], codes: V.slice(0, 6).map((v) => VOX.rvq(v, M.books).codes) }; }
/* 实验 06：样本嗓音一高一低，写出来的音高跟不跟 */
const med = (a) => { a = a.slice().sort((p, q) => p - q); const n = a.length; return n ? (a[(n - 1) >> 1] + a[n >> 1]) / 2 : 0; }, hz = (v) => 2 ** (v[VOX.NB] / VOX.WP + VOX.PMID), von = (v) => v[VOX.NB + 1] > VOX.WV / 2;
out.tts = {}; for (const id of ['low', 'high', 'none']) { const p = id === 'none' ? null : DEMO.prompt(id, M), r = []; for (let s = 1; s <= 20; s++) { const fr = VOX.write(M, M.books, [0, 3, 4], p ? p.vec : null, s); r.push({ n: fr.length, hz: med(fr.map((f) => f.v).filter(von).map(hz)) }); } out.tts[id] = { prompt: p ? +p.hz.toFixed(1) : null, len: r.map((a) => a.n), hz: r.map((a) => +a.hz.toFixed(1)) }; }
/* 写出来的字对不对：找一批没参加训练的合成语音，记下每个字中间那一格的样子；写出来的每个字，也取中间那一格，看和哪个字最像 */
{ const R = VOX.rng(99), ref = VOX.CHARS.map(() => []), test = VOX.CHARS.map(() => []), rv = () => { const f0 = 85 * (270 / 85) ** R(); return { f0, size: 0.94 + 0.22 * Math.log2(f0 / 85) / 1.67 }; };
  for (let i = 0; i < 260; i++) { const t = [0, 1, 2, 3].map(() => Math.floor(R() * 7)), V = VOX.encode(VOX.speak(t, rv(), [4, 4, 4, 4], R)); t.forEach((c, j) => (i < 200 ? ref : test)[c].push(V[1 + 4 * j + 2])); }
  const near = (v) => { let b = 0, m = Infinity; ref.forEach((L, c) => L.forEach((r) => { let s = 0; for (let i = 0; i < VOX.NB; i++) s += (r[i] - v[i]) ** 2; s += (r[VOX.NB + 1] - v[VOX.NB + 1]) ** 2; if (s < m) { m = s; b = c; } })); return b; };
  let a = 0, b = 0; test.forEach((L, c) => L.forEach((v) => { b++; if (near(v) === c) a++; }));
  let ok = 0, n = 0, ends = 0; const conf = {}; for (const id of ['low', 'high']) for (let s = 1; s <= 50; s++) { const t = [0, 1, 2, 3].map(() => Math.floor(R() * 7)), fr = VOX.write(M, M.books, t, DEMO.prompt(id, M).vec, s); if (fr.length && fr[fr.length - 1].end) ends++; t.forEach((c, i) => { const g = fr.filter((f) => f.i === i); if (!g.length) return; const m = g[g.length >> 1], got = near(m.v); n++; if (got === c) ok++; else { const k = VOX.CHARS[c] + '→' + VOX.CHARS[got]; conf[k] = (conf[k] || 0) + 1; } }); } out.words = { ok, n, ends, conf, real: [a, b] }; }
/* 实验 02：200 个点、8 个码字，一轮一轮的误差；换起点停在哪 */
{ const X = DEMO.cloud(200, 5), run = (seed) => { const R = VOX.rng(seed), b0 = []; const S = new Set(); while (S.size < 8) S.add(Math.floor(R() * 200)); let b = [...S].map((i) => X[i].slice()); const e = []; for (let i = 0; i < 40; i++) { const s = VOX.kmStep(X, b); e.push(+s.err.toFixed(4)); if (i && e[i - 1] - e[i] < 1e-6) break; b = s.next; } return e; }; out.km = [1, 2, 3, 4, 5, 6].map(run); }
/* 实验 03：一张大表对几张小表（2,000 个点训练，另外 1,000 个点算误差） */
{ const X = DEMO.cloud(2000, 5), Y = DEMO.cloud(1000, 6), B = DEMO.trainLayers(X, 4, 4, 1); out.cmp = [1, 2, 3, 4].map((L) => ({ bits: 2 * L, big: 4 ** L, small: 4 * L, eBig: +DEMO.errOf(Y, [DEMO.best(X, 4 ** L, 100 * L)]).toFixed(4), eSmall: +DEMO.errOf(Y, B.slice(0, L)).toFixed(4) })); out.cmp0 = +(Y.reduce((s, p) => s + p[0] ** 2 + p[1] ** 2, 0) / 1000).toFixed(3); }
/* 图 1 的波形、图 8 的两排数 */
{ const x = DEMO.SOUND.talk(), o = 3 * VOX.HOP, a = []; for (let i = 0; i < 3 * VOX.HOP; i += 8) a.push(+x[o + i].toFixed(3)); out.wave = a; const V = VOX.encode(DEMO.SOUND.high()); out.heat = [0, 1, 3, 8].map((L) => V.map((v) => (L ? VOX.rvq(v, M.books.slice(0, L)).q : v).map((t) => +t.toFixed(2)))); }
fs.writeFileSync(path.join(HERE, 'verify.json'), JSON.stringify(out)); delete out.wave; delete out.heat; console.log(JSON.stringify(out));
