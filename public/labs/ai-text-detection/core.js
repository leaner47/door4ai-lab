/* AI 检测一讲的计算核心：一个按字计数的小语言模型、绿名单水印、检验。
   实验页直接用；labs-src/ai-text-detection/run_core.mjs 也用同一份代码给文章算数。 */
(function (root) {
  'use strict';
  const ORDER = 4;          // 最多看前 3 个字
  const VBASE = 8000;       // 从没见过的字，也留一点概率：1/8000

  /* 小语言模型：数「前面几个字后面跟过谁、各几次」。
     长的上下文见得少，就按 Witten–Bell 的办法和短的混起来。 */
  function LM() { this.t = Array.from({ length: ORDER }, () => new Map()); this.n = 0; }
  LM.prototype.add = function (text, times) {
    times = times || 1;
    for (const para of text.split('\n')) {
      if (!para) continue;
      const s = '\n' + para + '\n';
      for (let i = 1; i < s.length; i++) for (let k = 0; k < ORDER; k++) {
        if (i - k < 0) break;
        const h = s.slice(i - k, i); let e = this.t[k].get(h);
        if (!e) { e = { n: 0, m: new Map() }; this.t[k].set(h, e); }
        const v = (e.m.get(s[i]) || 0) + times; e.n += times;
        if (v > 0) e.m.set(s[i], v); else e.m.delete(s[i]);        // times 为负：把读过的忘掉
        if (e.n <= 0) this.t[k].delete(h);
      }
      this.n += (s.length - 1) * times;
    }
    return this;
  };
  LM.prototype.p = function (ctx, ch) {            // 读完 ctx 之后，下一个字是 ch 的概率
    let p = 1 / VBASE;
    for (let k = 0; k < ORDER && k <= ctx.length; k++) {
      const e = this.t[k].get(ctx.slice(ctx.length - k)); if (!e) break;
      const u = e.m.size; p = ((e.m.get(ch) || 0) + u * p) / (e.n + u);
    }
    return p;
  };
  LM.prototype.draw = function (ctx, r) {          // 按上面的概率抽一个字：先看长上下文，没抽中就退到短一点的
    for (;;) for (let k = Math.min(ORDER - 1, ctx.length); k >= 0; k--) {
      const e = this.t[k].get(ctx.slice(ctx.length - k)); if (!e) continue;
      let u = r() * (e.n + e.m.size); if (u >= e.n) continue;
      for (const [c, n] of e.m) { u -= n; if (u < 0) return c; }
    }
  };

  /* 逐字的意外程度，单位 bit。每段从头读起；K = 最多看前几个字（不写就用满） */
  function bitsOf(lm, text, K) {
    if (K == null) K = ORDER - 1; const out = [];
    for (const para of text.split('\n')) { const s = '\n' + para; for (let i = 1; i < s.length; i++) out.push(-Math.log2(lm.p(s.slice(Math.max(0, i - K), i), s[i]))); }
    return out;
  }
  function stats(a) {
    const n = a.length || 1, mean = a.reduce((x, y) => x + y, 0) / n;
    return { n: a.length, mean, ppl: Math.pow(2, mean), sd: Math.sqrt(a.reduce((x, y) => x + (y - mean) * (y - mean), 0) / n) };
  }

  function rng(seed) { let a = seed >>> 0; return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  /* 绿名单：密钥、前一个字、这个字一起过一遍固定的哈希，落在前 gamma 就是绿的 */
  function hash3(a, b, c) { let h = 2166136261 ^ a; for (const v of [b, c]) { h = Math.imul(h ^ v, 0x5bd1e995); h ^= h >>> 15; h = Math.imul(h, 0x85ebca6b); h ^= h >>> 13; } h = Math.imul(h, 0xc2b2ae35); h ^= h >>> 16; return (h >>> 0) / 4294967296; }
  function isGreen(key, prev, cur, gamma) { return hash3(key, prev.codePointAt(0), cur.codePointAt(0)) < gamma; }

  /* 让小模型写 n 个字。概率不到 pmin 的字不写。
     wm = {key, gamma, delta} 时给绿名单里的字分数加 delta：抽到不绿的，只以 e^(-delta) 的机会留下，否则重抽。
     这和「绿的概率都乘 e^delta 再归一」是同一回事。 */
  function generate(lm, o) {
    const r = rng(o.seed || 1), pmin = o.pmin == null ? 0.01 : o.pmin; let s = '\n' + (o.start || '');
    const keep = o.wm ? Math.exp(-o.wm.delta) : 1, end = 1 + o.n;
    while (s.length < end) {
      const ctx = s.slice(Math.max(0, s.length - ORDER + 1)), pv = s[s.length - 1]; let c = '', tries = 0;
      do { c = lm.draw(ctx, r); tries++; }
      while (tries < 4000 && ((c === '\n' && (pv === '\n' || o.nobreak)) || (tries < 400 && lm.p(ctx, c) < pmin) || (o.wm && !isGreen(o.wm.key, pv, c, o.wm.gamma) && r() > keep)));
      s += c;
    }
    return s.slice(1);
  }
  /* 数绿：同一对「前一个字 + 这个字」只算一次 */
  function countGreen(text, key, gamma) {
    const seen = new Set(); let g = 0, T = 0; const marks = [];
    for (let i = 0; i < text.length; i++) {
      if (i === 0) { marks.push(null); continue; }
      const pair = text[i - 1] + text[i], gr = isGreen(key, text[i - 1], text[i], gamma), dup = seen.has(pair); seen.add(pair);
      marks.push(dup ? null : gr); if (!dup) { T++; if (gr) g++; }
    }
    return { g, T, marks };
  }
  const zOf = (g, T, gamma) => T ? (g - gamma * T) / Math.sqrt(T * gamma * (1 - gamma)) : 0;
  function tail(T, k, p) {                         // T 次里至少 k 次的机会（逐项加，用对数防溢出）
    if (k <= 0) return 1; let lc = 0, s = 0; const L = (x) => Math.log(x);
    for (let i = 1; i <= k; i++) lc += L(T - k + i) - L(i);
    for (let j = k; j <= T; j++) { s += Math.exp(lc + j * L(p) + (T - j) * L(1 - p)); lc += L(T - j) - L(j + 1); }
    return Math.min(1, s);
  }
  function replaceSome(text, eps, pool, seed) {    // 随机把 eps 比例的字换成语料里随便一个字
    const r = rng(seed || 7), idx = [...text].map((_, i) => i), a = [...text];
    for (let i = idx.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
    const hit = new Set(idx.slice(0, Math.round(eps * a.length)));
    for (const i of hit) a[i] = pool[Math.floor(r() * pool.length)];
    return { text: a.join(''), hit };
  }
  function windows(text, L, max) {                 // 把人写的文章切成一段段 L 个字，最多取 max 段，均匀地取
    const s = text.replace(/\n/g, ''), all = []; for (let i = 0; i + L <= s.length; i += L) all.push(s.slice(i, i + L));
    if (all.length <= max) return all; return Array.from({ length: max }, (_, i) => all[Math.floor(i * all.length / max)]);
  }
  function lineAt(human, f) {                      // 把线画在哪，刚好有 f 比例的人写文章落在线下
    const q = [...human].sort((x, y) => x - y), k = Math.floor(f * q.length); return k > 0 ? (q[k - 1] + q[k]) / 2 : q[0] - 0.01;
  }
  const api = { LM, ORDER, VBASE, bitsOf, stats, rng, isGreen, generate, countGreen, zOf, tail, replaceSome, windows, lineAt };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.ATD = api;
})(typeof window === 'undefined' ? globalThis : window);
