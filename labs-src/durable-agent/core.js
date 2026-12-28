/* 会断电的 Agent（虚拟时钟版），规则和 engine.py 相同：每圈 模型想 1.2 s → 请求一来一回 0.6 s → 记日志；最后一圈写回答 0.6 s。
   请求一发出就收不回来，对方照办；断电只让自己这边消失。toy.py 用 node 跑它，和真进程的结果逐格对过。 */
const D = (() => {
  const HOTELS = [{ name: '南风酒店', deposit: 480 }, { name: '北桥酒店', deposit: 450 }];
  const THINK = 1.2, CALL = 0.6, LAST = 0.6, TASK = 'trip-7';
  class Cut extends Error {}
  const world = (o = {}) => ({ payKeys: false, mailKeys: false, ledger: [], outbox: [], seen: {}, mailSeen: {}, ...o });
  // 对方：付款服务与发信服务
  function pay(w, key, order) {
    if (w.payKeys && key in w.seen) {
      const s = w.seen[key];
      if (s.order.hotel !== order.hotel || s.order.amount !== order.amount) return { status: 422, error: '同一个编号，内容却不一样' };
      return { status: 200, receipt: s.receipt, amount: order.amount, again: true };
    }
    w.ledger.push({ ...order }); const receipt = 'R-' + w.ledger.length;
    if (w.payKeys) w.seen[key] = { order: { ...order }, receipt };
    return { status: 200, receipt, amount: order.amount };
  }
  function mail(w, key, m) {
    if (w.mailKeys && w.mailSeen[key]) return { status: 200, sent: true, again: true };
    w.mailSeen[key] = 1; w.outbox.push(m.text); return { status: 200, sent: true };
  }
  function model(messages, pick) {
    const last = messages[messages.length - 1], n = messages.filter((m) => m.call).length;
    if (!n) return { call: 'search' };
    if (last.hotels) { const h = HOTELS[pick]; return { call: 'pay', hotel: h.name, amount: h.deposit }; }
    if (last.receipt) { const p = [...messages].reverse().find((m) => m.call === 'pay'); return { call: 'mail', text: '我住' + p.hotel }; }
    if (last.error) return { text: last.error.startsWith('不知道') ? '酒店订好了。邮件不知道发没发出去，请你看一眼。' : '定金没付成：' + last.error + '。' };
    return { text: '酒店订好了，邮件也发了。' };
  }
  /* 启动一次。cfg：keep 写日志；notes 模型的回复也记；mark 先记后做的工具；pick 这次挑第几家；cutT 第几 s 断电（null 不断） */
  function start(w, log, cfg, cutT = null) {
    const c = { keep: true, notes: true, mark: [], pick: 0, payCall: CALL, ...cfg }, bars = [], trace = []; let t = 0, cut = null;
    const spend = (d, bar) => { if (cutT !== null && cutT < t + d - 1e-9) { bars.push({ ...bar, t0: t, t1: cutT, cut: true }); throw new Cut(); } bars.push({ ...bar, t0: t, t1: t + d }); t = +(t + d).toFixed(6); };
    const get = (name) => log.find((r) => r.name === name);
    const write = (name, value) => { if (c.keep && (c.notes || !name.endsWith('模型'))) log.push({ name, value, t }); };
    const msgs = [{ goal: 1 }];
    try {
      for (let step = 1; ; step++) {
        let r = get(step + ' 模型'), note;
        if (r) { note = r.value; bars.push({ step, kind: 'think', from: 'log', t0: t, t1: t }); trace.push(['日志', step + ' 模型', note]); }
        else {
          note = model(msgs, c.pick); const last = !note.call;
          spend(last ? LAST : THINK, { step, kind: last ? 'answer' : 'think', from: 'do' });
          trace.push(['真做', step + ' 模型', note]); write(step + ' 模型', note);
        }
        msgs.push(note); if (!note.call) return { bars, trace, end: t, done: true, text: note.text };
        r = get(step + ' 工具'); let res;
        if (r) { res = r.value; bars.push({ step, kind: note.call, from: 'log', t0: t, t1: t }); trace.push(['日志', step + ' 工具', res]); }
        else if (c.mark.includes(note.call) && get(step + ' 动手')) { res = { error: '不知道成没成，没有重做' }; bars.push({ step, kind: note.call, from: 'skip', t0: t, t1: t }); trace.push(['跳过', step + ' 工具', res]); write(step + ' 工具', res); }
        else {
          if (c.mark.includes(note.call)) { write(step + ' 动手', {}); if (c.gap === step) { bars.push({ step, kind: note.call, from: 'do', t0: t, t1: t, cut: true }); throw new Cut(); } }
          const key = c.key ? c.key(step, note) : TASK + ':' + step;
          const before = w.ledger.length + w.outbox.length;                       // 请求一发出，对方就会办
          res = note.call === 'search' ? { hotels: 2 } : note.call === 'pay' ? pay(w, key, { hotel: note.hotel, amount: note.amount }) : mail(w, key, note);
          const hit = w.ledger.length + w.outbox.length > before;
          const nth = note.call === 'pay' ? w.ledger.length : note.call === 'mail' ? w.outbox.length : 1;
          spend(note.call === 'pay' ? c.payCall : CALL, { step, kind: note.call, from: 'do', dup: hit && nth > 1, again: !!res.again });
          trace.push(['真做', step + ' 工具', res]); write(step + ' 工具', res);
        }
        msgs.push(res);
      }
    } catch (e) { if (!(e instanceof Cut)) throw e; return { bars, trace, end: cutT ?? t, done: false }; }
  }
  /* 断一次电再重启到跑完 */
  function twice(w, cfg, cutT) {
    const log = [], a = start(w, log, { ...cfg, pick: cfg.pick1 ?? 0 }, cutT), atCut = log.length;
    if (a.done) return { a, b: null, log, atCut, w };
    const b = start(w, log, { ...cfg, gap: null, pick: cfg.pick2 ?? 0 }, null);
    return { a, b, log, atCut, w };
  }
  const POINTS = [['1 前', .6], ['1 后', 1.5], ['2 前', 2.4], ['2 后', 3.3], ['3 前', 4.2], ['3 后', 5.1]];
  return { HOTELS, THINK, CALL, LAST, TASK, world, pay, mail, start, twice, POINTS };
})();
