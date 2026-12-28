// 用实验页同一份 core.js 和语料，给文章算真实数字。用法：node run_core.mjs（toy.py 会调它，结果打印成 JSON）
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const LAB = join(dirname(fileURLToPath(import.meta.url)), '../../public/labs/ai-text-detection');
const m = { exports: {} }; new Function('module', 'window', readFileSync(join(LAB, 'core.js'), 'utf8'))(m, undefined); const C = m.exports;
for (const f of ['corpus-a.js', 'corpus-b.js']) new Function(readFileSync(join(LAB, f), 'utf8'))();
const A = globalThis.ATD_A, B = globalThis.ATD_B, out = {};
const lm = new C.LM().add(A.text), lmB = new C.LM().add(B.text);
out.nA = A.text.replace(/\n/g, '').length; out.nB = B.text.replace(/\n/g, '').length; out.filesA = A.names.length; out.filesB = B.names.length; out.filesH = B.heldNames.length; out.nHeld = B.held.replace(/\n/g, '').length;
// 名篇：读之前与读一遍之后
const S = '月光如流水一般，静静地泻在这一片叶子和花上。', flat = B.hetang.replace(/\n/g, ''), at = flat.indexOf(S);
const mem = () => { const b = C.bitsOf(lm, B.hetang), s = C.stats(b); return { mean: s.mean, ppl: s.ppl, n: s.n, bits: b.slice(at, at + S.length) }; };
out.sent = S; out.before = mem(); lm.add(B.hetang); out.after = mem(); lm.add(B.hetang, -1);
const again = mem(); if (Math.abs(again.mean - out.before.mean) > 1e-9) throw new Error('忘掉之后没有回到原样');
// 画线：每段 L 个字，检测器只看前 1 个字；线画在误判率 5% 处
const mean = (t, K) => C.stats(C.bitsOf(lm, t, K)).mean, avg = (a) => a.reduce((x, y) => x + y, 0) / a.length;
out.det = {};
for (const L of [10, 20, 40, 80]) {
  const h = C.windows(B.held, L, 200).map((t) => mean(t, 1)), line = C.lineAt(h, 0.05), r = { line, h: avg(h), fpr: avg(h.map((x) => +(x < line))) };
  for (const [k, g] of [['self', lm], ['other', lmB]]) { const a = Array.from({ length: 200 }, (_, i) => mean(C.generate(g, { n: L, seed: i + 1, pmin: 0, nobreak: true }), 1)); r[k] = avg(a.map((x) => +(x < line))); r[k + 'Mean'] = avg(a); }
  out.det[L] = r;
}
// 水印：人写的 z 应该在 0 附近、标准差约 1；加了水印的随长度增大
const G = 0.25, KEY = 11, hz = []; for (const t of C.windows(B.held, 100, 200)) for (let k = 1; k <= 20; k++) { const c = C.countGreen(t, k, G); hz.push(C.zOf(c.g, c.T, G)); }
out.hz = { mean: avg(hz), sd: Math.sqrt(avg(hz.map((x) => (x - avg(hz)) ** 2))), n: hz.length };
// 改写：100 个字，两边的线都定在误判率 5%
const hw = C.windows(B.held, 100, 200).map((t) => mean(t)), th = C.lineAt(hw, 0.05), pool = A.text.replace(/\n/g, '');
const gs = Array.from({ length: 100 }, (_, i) => C.generate(lm, { n: 100, seed: i + 1, pmin: 0.002, nobreak: true, wm: { key: KEY, gamma: G, delta: 2 } }));
out.rw = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6].map((e) => { let p = 0, w = 0, z = 0; gs.forEach((t, i) => { const r = C.replaceSome(t, e, pool, i + 1).text, c = C.countGreen(r, KEY, G); if (mean(r) < th) p++; if (C.tail(c.T, c.g, G) < 0.05) w++; z += C.zOf(c.g, c.T, G); }); return { e, ppl: p / 100, wm: w / 100, z: z / 100 }; });
console.log(JSON.stringify(out));
