/* 实时语音一讲的计算核心。toy.py 用 node 跑它，也把它原样填进实验页里，两边是同一份代码。 */
const RV = (() => {
  const SR = 16000, FR = 320;                                    // 每秒 16,000 个数；20 ms 一格，320 个数
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

  /* 合成一段像说话的声音：syl = [{t, d, a}]（开始 ms、时长 ms、响度），每个音节一串谐波，过两个共振峰 */
  function synth(syl, total, o = {}) {
    const n = Math.round(total * SR / 1000), x = new Float32Array(n), f0 = o.f0 || 150, r = rng(o.seed || 7);
    syl.forEach((s, i) => {
      const F1 = 300 + 500 * r(), F2 = 1000 + 1300 * r(), up = 0.94 + 0.16 * r(), dn = 0.86 + 0.14 * r();
      const N = Math.round(s.d * SR / 1000), i0 = Math.round(s.t * SR / 1000), first = !i || syl[i - 1].t + syl[i - 1].d < s.t, last = i === syl.length - 1 || s.t + s.d < syl[i + 1].t;
      let ph = 0; const H = 18, amp = []; let e2 = 0;
      for (let k = 1; k <= H; k++) { const f = k * f0, a = 1 / Math.sqrt(k) * (Math.exp(-(((f - F1) / 160) ** 2)) + 0.6 * Math.exp(-(((f - F2) / 260) ** 2)) + 0.05); amp.push(a); e2 += a * a / 2; }
      const g = s.a / Math.sqrt(e2);
      for (let j = 0; j < N && i0 + j < n; j++) {
        const u = j / N, f = f0 * (up + (dn - up) * u); ph += 2 * Math.PI * f / SR;
        let v = 0; for (let k = 1; k <= H; k++) v += amp[k - 1] * Math.sin(k * ph);
        let env = 0.45 + 0.75 * Math.sin(Math.PI * Math.min(1, u * 1.05)) ** 0.8; const ed = 0.004 * SR;
        if (first && j < ed) env *= j / ed; if (last && N - j < ed) env *= (N - j) / ed;
        x[i0 + j] += g * v * env * 0.8;
      }
    });
    const nz = o.noise == null ? 0.004 : o.noise, q = rng(99); for (let i = 0; i < n; i++) x[i] += nz * (q() * 2 - 1) * 1.7;
    return x;
  }
  /* 键盘声：10 ms 的一小下 */
  function addClicks(x, ts, a = 0.6) { const q = rng(5); ts.forEach((t) => { const i0 = Math.round(t * SR / 1000); for (let j = 0; j < 160 && i0 + j < x.length; j++) x[i0 + j] += a * (q() * 2 - 1) * Math.exp(-j / 50); }); return x; }
  function rms(a, i0 = 0, n = a.length) { let s = 0; for (let i = 0; i < n; i++) s += a[i0 + i] * a[i0 + i]; return Math.sqrt(s / n); }
  function frames(x, n = FR) { const out = []; for (let i = 0; i + n <= x.length; i += n) out.push(rms(x, i, n)); return out; }

  /* 一格一格往前走的端点检测。thr 音量门槛，need 连响几格才算开口，hang 静多少 ms 算说完。
     返回：seg = [{on, last, cut}]（格号：开口、最后一格有声、判定说完），cnt = 每一格走完时已经静了多少 ms */
  class Endpoint {
    constructor(thr, need, hang, ms = 20) { Object.assign(this, { thr, need, hang, ms }); this.i = -1; this.talking = false; this.run = 0; this.sil = 0; this.seg = []; this.cnt = []; }
    push(e) {
      this.i++; let ev = null; const loud = e >= this.thr; this.run = loud ? this.run + 1 : 0;
      if (!this.talking) { if (this.run >= this.need) { this.talking = true; this.sil = 0; this.seg.push({ on: this.i - this.need + 1, last: this.i, cut: null }); ev = 'start'; } }
      else {
        const s = this.seg[this.seg.length - 1];
        if (this.run >= this.need) { this.sil = 0; s.last = this.i; }
        else if (!loud) this.sil++;                                                  // 响了但还不够 need 格：先停表，不清零
        if (this.sil * this.ms >= this.hang) { s.cut = this.i; this.talking = false; ev = 'stop'; }
      }
      this.cnt.push(this.talking || ev === 'stop' ? this.sil * this.ms : null); return ev;
    }
  }
  function endpoint(es, thr, need, hang) { const d = new Endpoint(thr, need, hang); es.forEach((e) => d.push(e)); return d; }

  /* 「说完了没有」小分类器：五个看得见的特征，权重由 toy.py 用 TRAIN 学出 */
  const TONE = '吗吧呢啊呀啦了', OPEN1 = '的去把给在和到想要从跟让对比是有找写个张一两首家条件双本位些再第封段辆班';
  const OPEN2 = ['如果', '因为', '所以', '然后', '但是', '今天', '明天', '昨天', '后天', '下午', '上午', '早上', '晚上', '一下', '告诉', '提醒', '会不会', '能不能', '有没有', '可不可以', '为什么', '怎么', '突然', '帮我'];
  const ASK = ['几', '多少', '什么', '怎么', '哪', '多久', '多长', '多远', '会不会', '能不能', '有没有', '吗'];
  function feats(s) {
    s = s.replace(/[\s，。？！、,.?!…]/g, ''); if (!s) return [0, 0, 0, 0, 0];
    const tone = TONE.includes(s[s.length - 1]), open = !tone && (OPEN1.includes(s[s.length - 1]) || OPEN2.some((w) => s.endsWith(w))), ask = !open && ASK.some((w) => s.includes(w));
    return [tone, open, ask, s.length <= 4, s.length >= 8].map(Number);
  }
  const score = (s, M) => feats(s).reduce((z, f, i) => z + f * M.w[i], M.b);
  const prob = (s, M) => 1 / (1 + Math.exp(-score(s, M)));
  const waitOf = (p, lo = 100, hi = 1000) => Math.round((lo + (hi - lo) * (1 - p)) / 20) * 20;

  /* 一批带停顿的句子：每个停顿处等多久由 rule(前面说了什么) 给出，停顿 ≥ 等待 就被抢话 */
  function batch(sents, scale, rule) {
    let cutSent = 0, cutPause = 0, nPause = 0, wait = 0; const rows = sents.map((s) => {
      let pre = '', hit = -1; const cuts = [];
      s.p.forEach((part, i) => { pre += part; if (i < s.gaps.length) { nPause++; const g = Math.round(s.gaps[i] * scale / 20) * 20, w = rule(pre), c = g >= w; cuts.push({ g, w, c, pre }); if (c) { cutPause++; if (hit < 0) hit = i; } } });
      const w = rule(pre); wait += w; if (hit >= 0) cutSent++; return { cuts, hit, w, full: pre };
    });
    return { rows, cutSent, cutPause, nPause, wait: wait / sents.length };
  }

  /* 延迟：返回第一个声音的时刻（从你说完算起，ms）和每一段的起止 */
  function chain(c) {
    const s = [], t0 = c.guess ? Math.min(c.guessAt, c.wait) : c.wait; let t = t0;
    const add = (k, d) => { if (d > 0) s.push({ k, a: t, b: t + d }); t += d; };
    add('net', c.net); if (!c.asrLive) add('asr', c.asr); add('llm', c.llm); if (!c.speakEarly) add('rest', (c.n - 1) * c.tpot); add('tts', c.tts);
    return { segs: s, start: t0, ready: t, first: Math.max(t, c.wait) };
  }

  /* 插话：放音从 0 算起，第一个 token 早 tts ms 写完 */
  function barge(t, r) {
    const nTok = Math.max(0, Math.min(r.pieces.length, Math.floor((t + r.tts) / r.tpot) + 1)), chars = [...r.pieces.join('')].length;
    return { nTok, wrote: r.pieces.slice(0, nTok).join(''), heard: [...r.pieces.join('')].slice(0, Math.max(0, Math.min(chars, Math.floor(t / r.perChar)))).join('') };
  }

  /* 回声消除：h 是猜的系数，一步 = 预测、相减、按梯度挪一小步 */
  function lmsStep(h, xs, y, eta) { let p = 0; for (let i = 0; i < h.length; i++) p += h[i] * xs[i]; const r = y - p; return { p, r, h: h.map((v, i) => v + 2 * eta * r * xs[i]) }; }
  function convolve(x, h) { const y = new Float32Array(x.length); for (let n = 0; n < x.length; n++) { let s = 0; for (let k = 0; k < h.length && k <= n; k++) s += h[k] * x[n - k]; y[n] = s; } return y; }
  /* 长一点的版本，给真的声音用：步子按最近这段喇叭声的响度除一下，freeze(n) 为真时只减不学 */
  function cancel(x, mic, K, mu, freeze, at = {}) {
    const h = new Float32Array(K), out = new Float32Array(x.length); let e = 0;
    for (let n = 0; n < x.length; n++) {
      if (at[n]) at[n](h);
      e += x[n] * x[n] - (n >= K ? x[n - K] * x[n - K] : 0); let p = 0; const m = Math.min(K, n + 1);
      for (let k = 0; k < m; k++) p += h[k] * x[n - k];
      const r = mic[n] - p; out[n] = r;
      if (!freeze || !freeze(n)) { const g = mu * r / (Math.max(e, 0) + 0.05); for (let k = 0; k < m; k++) h[k] += g * x[n - k]; }
    }
    return { out, h };
  }
  return { SR, FR, rng, synth, addClicks, rms, frames, Endpoint, endpoint, feats, score, prob, waitOf, batch, chain, barge, lmsStep, convolve, cancel };
})();
