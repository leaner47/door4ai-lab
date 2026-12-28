/* 《给模型写工具》一讲的计算核心：文章（toy.py 经 run_core.mjs 调用）和实验页（toy.py 原样嵌进去）用的是同一份。
   工具和数据是真的执行；「模型」是一段写死的规则（示意），规则写在 runTask 上面。不碰 DOM。 */
const TD = (() => {
  let DATA = null, tk = (s) => Math.ceil(s.length / 2);
  const LIMIT = 10, CAP = 10;
  const STATUS = ['未发货', '运输中', '已签收'];
  const PINYIN = { 王: 'wang', 汪: 'wang', 李: 'li', 黎: 'li', 陈: 'chen', 程: 'cheng', 赵: 'zhao', 周: 'zhou', 孙: 'sun', 吴: 'wu', 武: 'wu', 郑: 'zheng', 林: 'lin', 何: 'he', 贺: 'he', 高: 'gao', 马: 'ma' };

  /* ---------- token 计数：特殊 token 各算 1 个，其余交给分词器（与工具调用那一讲相同） ---------- */
  const SPECIAL = ['<|im_start|>', '<|im_end|>', '<tool_call>', '</tool_call>', '<tool_response>', '</tool_response>'];
  const SP = new RegExp('(' + SPECIAL.map((s) => s.replace(/[|/]/g, '\\$&')).join('|') + ')');
  const memo = new Map();
  function count(s) {
    if (memo.has(s)) return memo.get(s);
    let n = 0; for (const p of s.split(SP)) if (p) n += SPECIAL.includes(p) ? 1 : tk(p);
    memo.set(s, n); return n;
  }
  /* 带空格的 JSON（和对话模板里便条的写法一致）；工具返回用紧凑写法 JSON.stringify */
  function sj(o) {
    if (Array.isArray(o)) return '[' + o.map(sj).join(', ') + ']';
    if (o && typeof o === 'object') return '{' + Object.entries(o).map(([k, v]) => JSON.stringify(k) + ': ' + sj(v)).join(', ') + '}';
    return JSON.stringify(o);
  }

  /* ---------- 三个现成接口 ---------- */
  const api = {
    list_customers: () => DATA.customers,
    list_orders: () => DATA.orders,
    get_shipping: ({ id }) => { const s = DATA.shipping[id]; if (!s) throw new Error('404 Not Found'); return s; },
  };

  /* ---------- 合并后的工具。design：spec 说明写清格式；err 报错级别 0/1/2；hint 截断与空结果说清楚；detail 有详细档 ---------- */
  const isDate = (s) => /^\d{4}-\d{2}-\d{2}$/.test(s) && !isNaN(Date.parse(s)) && new Date(s + 'T00:00:00Z').toISOString().slice(0, 10) === s;
  const similar = (name) => { const p = [...name].map((c) => PINYIN[c] || c).join(''); return DATA.customers.map((c) => c.name).filter((n) => n !== name && [...n].map((c) => PINYIN[c] || c).join('') === p); };
  function errText(level, param, got) {
    if (level === 0) return '400 Bad Request';
    if (level === 1) return param === 'since' ? '400 invalid date' : '400 invalid status';
    return param === 'since' ? `since 要写成 YYYY-MM-DD，例如 2026-12-21。你写的是「${got}」。今天是 ${DATA.today}，周一。`
      : `status 只能是 ${STATUS.join('、')} 之一。你写的是「${got}」。`;
  }
  function brief(o) {
    const s = DATA.shipping[o.id], c = DATA.customers.find((x) => x.id === o.customer_id);
    return { order_id: o._no, customer: c.name, item: o.product_name, ordered_on: o.created_at.slice(0, 10), status: s.status, latest: s._latest };
  }
  const full = (o) => { const s = DATA.shipping[o.id]; return { ...brief(o), quantity: o.quantity, amount: o.total, tracking_no: s.tracking_no, events: s.events.map((e) => e.time.slice(5) + ' ' + e.text) }; };
  function query(a) {   // a：{name, since, status}，都已经合法
    let rows = [...DATA.orders].reverse();                       // 从新到旧
    if (a.name != null) { const c = DATA.customers.find((x) => x.name === a.name); rows = c ? rows.filter((o) => o.customer_id === c.id) : []; }
    if (a.since != null) rows = rows.filter((o) => o.created_at.slice(0, 10) >= a.since);
    if (a.status != null) rows = rows.filter((o) => DATA.shipping[o.id].status === a.status);
    return rows;
  }
  function find_orders(args, d, limit = LIMIT) {
    const name = args.customer_name ?? args.user;
    if (args.since != null && !isDate(args.since)) { const e = new Error(errText(d.err, 'since', args.since)); e.param = 'since'; throw e; }
    if (args.status != null && !STATUS.includes(args.status)) { const e = new Error(errText(d.err, 'status', args.status)); e.param = 'status'; throw e; }
    const rows = query({ name, since: args.since, status: args.status });
    const shape = d.detail && args.detail === 'full' ? full : brief;
    const out = rows.slice(0, limit).map(shape);
    if (!d.hint) return out;
    const r = { total: rows.length };
    if (name != null && !DATA.customers.some((c) => c.name === name)) { const s = similar(name); r.note = `没有叫「${name}」的顾客。` + (s.length ? `名字相近的有：${s.join('、')}。` : ''); }
    else if (rows.length > limit) r.note = `这里只列了最近的 ${limit} 张，一共 ${rows.length} 张。要看其余的，用 customer_name、since、status 缩小范围。`;
    r.orders = out; return r;
  }

  /* ---------- 工具清单 ---------- */
  const fn = (name, description, properties, required, extra) => ({ type: 'function', function: { name, description, parameters: { type: 'object', properties, required: required || [] }, ...(extra || {}) } });
  const str = (description, more) => ({ type: 'string', ...(more || {}), ...(description ? { description } : {}) });
  function toolDefs(d) {
    if (!d.merge) return [fn('list_customers', '返回全部顾客。', {}), fn('list_orders', '返回全部订单。', {}), fn('get_shipping', '查询物流。', { id: str('') }, ['id'])];
    if (!d.spec) {
      const p = { user: str(''), since: str(''), status: str('') };
      if (d.detail) p.detail = str('填 full 时多给数量、金额、快递单号和全部物流记录', { enum: ['brief', 'full'] });
      return [fn('find_orders', '查询订单。', p)];
    }
    const p = { customer_name: str('顾客登记的名字，例如 小王。不填就查所有顾客'), since: str('从哪天起下的单，写成 YYYY-MM-DD，例如 2026-12-21'), status: str('只看这种状态的订单', { enum: STATUS }) };
    if (d.detail) p.detail = str('默认 brief。填 full 时多给数量、金额、快递单号和全部物流记录', { enum: ['brief', 'full'] });
    return [fn('find_orders', `查订单和它的最新物流，从新到旧，最多列 ${LIMIT} 张${d.hint ? '，total 是符合条件的总数' : ''}。几个条件可以只填一部分，同时填就是都要满足。只能查，不能改订单。`, p, [],
      d.examples ? { input_examples: [{ customer_name: '小王', since: '2026-12-21' }, { status: '未发货' }] } : null)];
  }
  const DESIGNS = {
    v1: { merge: false, spec: false, err: 0, hint: false, detail: false, examples: false },
    v2: { merge: true, spec: false, err: 1, hint: false, detail: false, examples: false },
    v3: { merge: true, spec: true, err: 2, hint: true, detail: true, examples: true },
  };

  /* ---------- 对话模板（Qwen 的 Hermes 式，和工具调用那一讲相同） ---------- */
  const SYS_HEAD = () => `你是一家网店的客服助手。今天是 ${DATA.today}，周一。`;
  const sysText = (defs) => '<|im_start|>system\n' + SYS_HEAD() + '\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n'
    + 'You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + defs.map(sj).join('\n') + '\n</tools>\n\n'
    + 'For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n'
    + '{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call><|im_end|>\n';
  const HDR = '<|im_start|>assistant\n';
  const callText = (name, args) => '<tool_call>\n' + sj({ name, arguments: args }) + '\n</tool_call><|im_end|>';
  const T_DEFS = (d) => toolDefs(d).reduce((n, t) => n + count(sj(t)), 0);

  /* ---------- 随机数：固定种子，可复现 ---------- */
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

  /* ---------- 正确答案：直接从数据里算 ---------- */
  function truth(t) {
    if (t.want === 'none') return 'no-tool';
    const c = t.customer ? DATA.customers.find((x) => x.name === t.customer) : null;
    if (t.customer && !c) return 'no-customer';
    const rows = DATA.orders.filter((o) => (!c || o.customer_id === c.id) && (!t.item || o.product_name === t.item) && (!t.since || o.created_at.slice(0, 10) >= t.since[1]) && (!t.status || DATA.shipping[o.id].status === t.status[1]));
    if (t.want === 'count') return rows.length;
    if (t.want === 'max') { const m = rows.reduce((a, b) => (b.total > a.total ? b : a)); return DATA.customers.find((x) => x.id === m.customer_id).name; }
    const o = rows[rows.length - 1], s = DATA.shipping[o.id];
    return { where: s._place, signed: s.status === '已签收', eta: s.eta, total: o.total }[t.want];
  }

  /* ---------- 示意模型：五条写死的规则，三版工具都用同一套 ----------
     1 填参数：说明里写了格式就照格式写，没写就照用户的原话写。
     2 读报错：写了怎么改，就照着改；只说哪里错，就换一种写法再猜；什么都没说，就原样再试一次，还不行就放弃。
     3 抄 32 位编号：每抄一个 token，有 p 的可能抄错。
     4 返回里没写的事，它不知道：没说截断就当作全部，没说查无此人就当作没下过单，没有金额就答不出金额。
     5 一次写一张便条，一个任务最多写 10 张。 */
  function runTask(t, d, opt = {}) {
    const p = opt.p ?? 0.01, r = rng((opt.seed ?? 1) * 1000 + (t.no || 0)), cap = opt.cap ?? CAP;
    const defs = toolDefs(d), steps = [], S = { notes: 0, errors: 0, returned: 0, reads: [], read: 0 };
    let ctx = count(sysText(defs)) + count('<|im_start|>user\n') + count(t.q) + count('<|im_end|>\n') + count(HDR);
    const ask = () => { S.reads.push(ctx); S.read += ctx; };
    class Stop extends Error {}
    function call(name, args, run) {
      if (S.notes >= cap) throw new Stop(`便条写满 ${cap} 张，还没查完`);
      ask(); S.notes++;
      const note = callText(name, args); let text, err = null, val;
      try { val = run(); text = JSON.stringify(val, (k, v) => (k[0] === '_' ? undefined : v)); } catch (e) { err = e; text = e.message; S.errors++; }
      const tr = count(text); S.returned += tr;
      ctx += count(note) + count('\n<|im_start|>user\n<tool_response>\n') + tr + count('\n</tool_response><|im_end|>\n') + count(HDR);
      steps.push({ kind: 'call', name, args, text: sj({ name, arguments: args }), tokens: count(note) }, { kind: 'result', err: !!err, text, tokens: tr, rows: Array.isArray(val) ? val.length : (val && val.orders ? val.orders.length : null) });
      return { val, err };
    }
    let key = null, say = '';
    try {
      if (t.want === 'none') { key = 'no-tool'; say = '感谢您的支持，祝您新年快乐！'; }
      else if (!d.merge) [key, say] = playRaw(t, call, r, p, Stop);
      else [key, say] = playMerged(t, d, call, Stop);
    } catch (e) { if (!(e instanceof Stop)) throw e; key = null; say = '没有查到：' + e.message + '。'; }
    ask();
    const ans = truth(t);
    steps.push({ kind: 'answer', text: say, ok: key === ans });
    return { steps, ok: key === ans, key, truth: ans, defs: T_DEFS(d), ...S };
  }
  const sayOf = (t, k) => ({
    where: () => `${t.customer}上周买的${t.item}在运输中，已经到${k}。`, signed: () => (k ? '已经签收了。' : '还没有签收。'), eta: () => `预计 ${k} 送达。`,
    count: () => `一共 ${k} 张。`, total: () => `花了 ${k} 元。`, max: () => `最贵的一张是${k}买的。`,
  }[t.want]());
  function playRaw(t, call, r, p, Stop) {
    let cid = null, people = null;
    if (t.customer) {
      people = call('list_customers', {}, api.list_customers).val;
      const c = people.find((x) => x.name === t.customer);
      if (!c) return ['no-customer', `顾客名单里没有叫${t.customer}的，请确认一下名字。`];
      cid = c.id;
    }
    let rows = call('list_orders', {}, api.list_orders).val.filter((o) => (!cid || o.customer_id === cid) && (!t.item || o.product_name === t.item) && (!t.since || o.created_at.slice(0, 10) >= t.since[1]));
    if (t.want === 'max') { const m = rows.reduce((a, b) => (b.total > a.total ? b : a)); people = call('list_customers', {}, api.list_customers).val; const k = people.find((x) => x.id === m.customer_id).name; return [k, sayOf(t, k)]; }
    if (t.want === 'total') { const k = rows[rows.length - 1].total; return [k, sayOf(t, k)]; }
    if (t.want === 'count' && !t.status) return [rows.length, sayOf(t, rows.length)];
    if (t.want !== 'count') rows = rows.slice(-1);
    const ships = rows.map((o) => {
      for (let k = 0; k < 2; k++) {
        const id = r() < 1 - Math.pow(1 - p, count(o.id)) ? miscopy(o.id, r) : o.id;
        const x = call('get_shipping', { id }, () => api.get_shipping({ id })); if (!x.err) return x.val;
      }
      throw new Stop('接口两次都说 404');
    });
    if (t.want === 'count') { const k = ships.filter((s) => s.status === t.status[1]).length; return [k, sayOf(t, k)]; }
    const s = ships[0], k = { where: s._place, signed: s.status === '已签收', eta: s.eta }[t.want]; return [k, sayOf(t, k)];
  }
  function miscopy(id, r) { const i = Math.floor(r() * id.length), h = '0123456789abcdef', c = h[(h.indexOf(id[i]) + 1 + Math.floor(r() * 15)) % 16]; return id.slice(0, i) + c + id.slice(i + 1); }
  /* 猜的顺序：先照原话写，再写月日，再写全 */
  const guesses = (pair, param) => (param === 'since' ? [pair[0], pair[1].slice(5), pair[1]] : [pair[0], pair[1]]);
  function playMerged(t, d, call, Stop) {
    const G = {}, at = { since: 0, status: 0 }, tries = { since: 0, status: 0 };
    for (const k of ['since', 'status']) if (t[k]) G[k] = guesses(t[k], k).filter((v, i, a) => a.indexOf(v) === i);
    if (d.spec) for (const k in G) at[k] = G[k].length - 1;
    const build = () => { const a = {}; if (t.customer) a[d.spec ? 'customer_name' : 'user'] = t.customer; for (const k in G) a[k] = G[k][at[k]]; if (d.detail && (t.want === 'total' || t.want === 'max')) a.detail = 'full'; return a; };
    let x;
    for (;;) {
      const a = build(); x = call('find_orders', a, () => find_orders(a, d)); if (!x.err) break;
      const k = x.err.param; tries[k]++;
      if (d.err === 2) at[k] = G[k].length - 1; else if (d.err === 1) at[k] = Math.min(at[k] + 1, G[k].length - 1); else if (tries[k] >= 2) throw new Stop('接口两次都说 400');
    }
    const v = x.val, rows = Array.isArray(v) ? v : v.orders, total = Array.isArray(v) ? null : v.total;
    if (v.note && /没有叫/.test(v.note)) return ['no-customer', `没有叫${t.customer}的顾客。${v.note.includes('相近') ? '您说的是不是' + v.note.split('：')[1].replace('。', '') + '？' : ''}`];
    const hit = rows.filter((o) => !t.item || o.item === t.item);
    if (t.want === 'count') { const k = total ?? rows.length; return [k, sayOf(t, k)]; }
    if (!hit.length) return ['none-found', `${t.customer}没有下过订单。`];
    if (t.want === 'total' || t.want === 'max') {
      if (hit[0].amount === undefined) return [null, '返回的订单里没有金额，查不到。'];
      if (t.want === 'max') { if (total != null && total > rows.length) return [null, `只看到最近 ${rows.length} 张，共 ${total} 张，没法确定哪张最贵。`]; const m = hit.reduce((a, b) => (b.amount > a.amount ? b : a)); return [m.customer, sayOf(t, m.customer)]; }
      return [hit[0].amount, sayOf(t, hit[0].amount)];
    }
    const o = hit[0], k = { where: (/(?:到达|离开)(.+?)，/.exec(o.latest) || [])[1], signed: o.status === '已签收', eta: (/预计 (\d\d-\d\d) 送达/.exec(o.latest) || [])[1] }[t.want];
    const kk = t.want === 'eta' && k ? DATA.today.slice(0, 5) + k : k;
    return [kk, sayOf(t, kk)];
  }
  function evalAll(d, opt = {}) {
    const rs = DATA.tasks.map((t) => runTask(t, d, opt)); const sum = (f) => rs.reduce((a, x) => a + f(x), 0);
    return { rs, ok: sum((x) => +x.ok), notes: sum((x) => x.notes), errors: sum((x) => x.errors), read: sum((x) => x.read), returned: sum((x) => x.returned) };
  }
  return { init(data, tokenizer) { DATA = data; if (tokenizer) { tk = tokenizer; memo.clear(); } }, setTokenizer(f) { tk = f; memo.clear(); }, get data() { return DATA; }, set data(v) { DATA = v; },
    count, sj, api, find_orders, query, brief, full, toolDefs, DESIGNS, sysText, callText, T_DEFS, truth, runTask, evalAll, rng, errText, isDate, similar, guesses, STATUS, LIMIT, CAP };
})();
