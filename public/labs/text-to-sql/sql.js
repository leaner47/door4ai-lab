/* 一个只读的小 SQL 执行器：只支持这一讲用到的写法，报错文字照 SQLite 的原话。
   MiniSQL.run(sql, db) → { cols, rows, from, kept, trace }；db = { 表名: { cols:[…], rows:[[…]] } }
   和真的 SQLite 逐条对过：labs-src/text-to-sql/test_sql.py */
(function (root) {
  const err = (m) => { throw new Error(m); };
  const KW = new Set('SELECT DISTINCT FROM JOIN INNER LEFT OUTER ON WHERE GROUP BY HAVING ORDER ASC DESC LIMIT AS AND OR NOT IN IS NULL LIKE BETWEEN'.split(' '));
  const AGG = new Set(['SUM', 'COUNT', 'AVG', 'MIN', 'MAX']);

  function lex(src) {
    const out = []; let i = 0;
    while (i < src.length) {
      const c = src[i];
      if (/\s/.test(c)) { i++; continue; }
      if (src.startsWith('--', i)) { while (i < src.length && src[i] !== '\n') i++; continue; }
      if (c === "'" || c === '"') {
        let s = ''; let j = i + 1;
        for (;;) { if (j >= src.length) err('unrecognized token: "' + src.slice(i) + '"'); if (src[j] === c) { if (src[j + 1] === c) { s += c; j += 2; continue; } break; } s += src[j++]; }
        out.push({ t: c === "'" ? 'str' : 'id', v: s, raw: src.slice(i, j + 1), q: c === '"' }); i = j + 1; continue;
      }
      let m = /^\d+(\.\d+)?/.exec(src.slice(i));
      if (m) { out.push({ t: 'num', v: +m[0], raw: m[0], int: !m[1] }); i += m[0].length; continue; }
      m = /^[A-Za-z_\u0080-\uffff][A-Za-z0-9_\u0080-\uffff]*/.exec(src.slice(i));
      if (m) { const u = m[0].toUpperCase(); out.push(KW.has(u) ? { t: 'kw', v: u, raw: m[0] } : { t: 'id', v: m[0], raw: m[0] }); i += m[0].length; continue; }
      m = /^(<>|!=|<=|>=|==|[-+*/%=<>(),.;])/.exec(src.slice(i));
      if (m) { out.push({ t: 'op', v: m[0], raw: m[0] }); i += m[0].length; continue; }
      err('unrecognized token: "' + c + '"');
    }
    return out;
  }

  function parse(src) {
    const T = lex(src); let p = 0; let nAgg = 0;
    while (T.length && T[T.length - 1].v === ';' && T[T.length - 1].t === 'op') T.pop();
    if (!T.length) err('incomplete input');
    const head = T[0].raw.toUpperCase();
    if (['INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER', 'REPLACE'].includes(head)) err('attempt to write a readonly database');
    if (T.some((x) => x.t === 'op' && x.v === ';')) err('You can only execute one statement at a time.');
    const bad = () => (p >= T.length ? err('incomplete input') : err('near "' + T[p].raw + '": syntax error'));
    const is = (v, t = 'kw') => p < T.length && T[p].t === t && T[p].v === v;
    const eat = (v, t = 'kw') => (is(v, t) ? (p++, true) : false);
    const need = (v, t = 'kw') => eat(v, t) || bad();
    const ident = () => (p < T.length && T[p].t === 'id' ? T[p++].v : bad());

    function select() {
      need('SELECT'); const q = { distinct: eat('DISTINCT'), items: [], from: [], where: null, group: [], having: null, order: [], limit: null };
      do {
        if (eat('*', 'op')) { q.items.push({ star: true }); continue; }
        if (p + 2 < T.length && T[p].t === 'id' && T[p + 1].v === '.' && T[p + 2].v === '*') { q.items.push({ star: true, tab: T[p].v }); p += 3; continue; }
        const a = p; const e = expr(); const text = src2(a, p);
        let as = null; if (eat('AS')) as = ident(); else if (p < T.length && T[p].t === 'id') as = ident();
        q.items.push({ e, as, text });
      } while (eat(',', 'op'));
      if (eat('FROM')) {
        q.from.push(source(null));
        for (;;) {
          if (eat(',', 'op')) { q.from.push(source('CROSS')); continue; }
          let kind = null;
          if (is('JOIN')) { p++; kind = 'INNER'; } else if (is('INNER')) { p++; need('JOIN'); kind = 'INNER'; } else if (is('LEFT')) { p++; eat('OUTER'); need('JOIN'); kind = 'LEFT'; }
          if (!kind) break;
          const s = source(kind); if (eat('ON')) s.on = expr(); q.from.push(s);
        }
      }
      if (eat('WHERE')) q.where = expr();
      if (eat('GROUP')) { need('BY'); do q.group.push(expr()); while (eat(',', 'op')); }
      if (eat('HAVING')) q.having = expr();
      if (eat('ORDER')) { need('BY'); do { const e = expr(); const d = eat('DESC'); if (!d) eat('ASC'); q.order.push({ e, d }); } while (eat(',', 'op')); }
      if (eat('LIMIT')) { if (p < T.length && T[p].t === 'num') q.limit = T[p++].v; else bad(); }
      return q;
    }
    const src2 = (a, b) => { let s = ''; for (let i = a; i < b; i++) { const r = T[i].raw; const pv = i > a ? T[i - 1].raw : ''; s += (i === a || r === ')' || r === ',' || r === '.' || pv === '(' || pv === '.' || (r === '(' && T[i - 1].t === 'id')) ? r : ' ' + r; } return s; };
    function source(kind) {
      let s;
      if (eat('(', 'op')) { const q = select(); need(')', 'op'); s = { sub: q, name: null }; } else { const n = ident(); s = { table: n, name: n }; }
      if (eat('AS')) s.name = ident(); else if (p < T.length && T[p].t === 'id') s.name = ident();
      s.kind = kind; return s;
    }
    const expr = () => { let l = and(); while (eat('OR')) l = { k: 'or', l, r: and() }; return l; };
    const and = () => { let l = not(); while (eat('AND')) l = { k: 'and', l, r: not() }; return l; };
    const not = () => (eat('NOT') ? { k: 'not', l: not() } : cmp());
    function cmp() {
      let l = add();
      for (;;) {
        if (eat('IS')) { const n = eat('NOT'); need('NULL'); l = { k: 'isnull', l, n }; continue; }
        const n = is('NOT') && T[p + 1] && ['IN', 'LIKE', 'BETWEEN'].includes(T[p + 1].v) ? (p++, true) : false;
        if (eat('IN')) { need('(', 'op'); const list = []; if (!is(')', 'op')) do list.push(expr()); while (eat(',', 'op')); need(')', 'op'); l = { k: 'in', l, list, n }; continue; }
        if (eat('LIKE')) { l = { k: 'like', l, r: add(), n }; continue; }
        if (eat('BETWEEN')) { const a = add(); need('AND'); l = { k: 'between', l, a, b: add(), n }; continue; }
        const o = p < T.length && T[p].t === 'op' && ['=', '==', '<>', '!=', '<', '<=', '>', '>='].includes(T[p].v) ? T[p++].v : null;
        if (!o) return l;
        l = { k: 'cmp', o, l, r: add() };
      }
    }
    const add = () => { let l = mul(); while (p < T.length && T[p].t === 'op' && (T[p].v === '+' || T[p].v === '-')) { const o = T[p++].v; l = { k: 'ar', o, l, r: mul() }; } return l; };
    const mul = () => { let l = prim(); while (p < T.length && T[p].t === 'op' && (T[p].v === '*' || T[p].v === '/')) { const o = T[p++].v; l = { k: 'ar', o, l, r: prim() }; } return l; };
    function prim() {
      if (p >= T.length) bad();
      const t = T[p];
      if (t.t === 'num') { p++; return { k: 'lit', v: t.v }; }
      if (t.t === 'str') { p++; return { k: 'lit', v: t.v }; }
      if (eat('NULL')) return { k: 'lit', v: null };
      if (eat('-', 'op')) { const e = prim(); return { k: 'ar', o: '-', l: { k: 'lit', v: 0 }, r: e }; }
      if (eat('(', 'op')) { if (is('SELECT')) bad(); const e = expr(); need(')', 'op'); return e; }
      if (t.t === 'id') {
        p++;
        if (eat('(', 'op')) {
          const f = t.v.toUpperCase();
          if (f === 'COUNT' && eat('*', 'op')) { need(')', 'op'); return { k: 'agg', f, star: true, id: nAgg++ }; }
          const d = eat('DISTINCT'); const a = expr(); need(')', 'op');
          if (!AGG.has(f)) err('no such function: ' + t.v);
          return { k: 'agg', f, d, a, id: nAgg++, raw: t.v };
        }
        if (eat('.', 'op')) return { k: 'col', tab: t.v, col: ident() };
        return { k: 'col', col: t.v, q: t.q };
      }
      return bad();
    }
    const q = select(); if (p < T.length) bad(); return q;
  }

  // 三值逻辑：null 表示「不知道」
  const cmpv = (a, b) => { const ta = typeof a, tb = typeof b; if (ta !== tb) return ta === 'number' ? -1 : 1; return a < b ? -1 : a > b ? 1 : 0; };
  const truth = (v) => (v === null ? null : typeof v === 'number' ? v !== 0 : !!parseFloat(v));
  const b2 = (v) => (v === null ? null : v ? 1 : 0);
  const walk = (e, f) => { if (!e || typeof e !== 'object') return; f(e); for (const k of ['l', 'r', 'a', 'b']) if (e[k] && typeof e[k] === 'object') walk(e[k], f); if (e.list) e.list.forEach((x) => walk(x, f)); };
  const hasAgg = (e) => { let h = false; walk(e, (x) => { if (x.k === 'agg') h = true; }); return h; };

  function run(sql, db) { const q = typeof sql === 'string' ? parse(sql) : sql; return exec(q, db); }
  function exec(q, db) {
    // —— 1. FROM / JOIN：把几张表拼成一张中间表 ——
    const tabs = []; const cols = []; // cols: {tab, col}
    let rows = [{ v: [], ids: [] }];
    const find = (e) => {
      const hit = []; cols.forEach((c, i) => { if (c.col.toLowerCase() === e.col.toLowerCase() && (!e.tab || c.tab.toLowerCase() === e.tab.toLowerCase())) hit.push(i); });
      if (!hit.length) { if (e.q) return -1; err('no such column: ' + (e.tab ? e.tab + '.' : '') + e.col); }
      if (hit.length > 1) err('ambiguous column name: ' + (e.tab ? e.tab + '.' : '') + e.col);
      return hit[0];
    };
    const srcs = q.from.map((s) => {
      let c, r;
      if (s.sub) { const o = exec(s.sub, db); c = o.cols; r = o.rows; } else { const k = Object.keys(db).find((x) => x.toLowerCase() === s.table.toLowerCase()); if (!k) err('no such table: ' + s.table); c = db[k].cols; r = db[k].rows; }
      return { ...s, name: s.name || '子查询', cols: c, rows: r };
    });
    for (const s of srcs) {
      tabs.push(s.name); s.cols.forEach((c) => cols.push({ tab: s.name, col: c }));
      if (s.on) { walk(s.on, (e) => { if (e.k === 'col') find(e); if (e.k === 'agg') err('misuse of aggregate function ' + e.f + '()'); }); }
      const next = [];
      for (const L of rows) {
        let hit = false;
        s.rows.forEach((r, i) => { const row = { v: L.v.concat(r), ids: L.ids.concat(i) }; if (!s.on || truth(ev(s.on, row, null))) { next.push(row); hit = true; } });
        if (!hit && s.kind === 'LEFT') next.push({ v: L.v.concat(s.cols.map(() => null)), ids: L.ids.concat(null) });
      }
      rows = next;
    }
    // 先把所有列名对一遍：写错的列名，表里一行没有也要报
    const alias = {}; q.items.forEach((it) => { if (it.as) alias[it.as.toLowerCase()] = it.e; });
    const chk = (e, noAgg) => walk(e, (x) => { if (x.k === 'col') find(x); if (x.k === 'agg') { if (noAgg) err('misuse of aggregate function ' + x.f + '()'); if (x.a && hasAgg(x.a)) err('misuse of aggregate function ' + (function f(y) { let r = null; walk(y, (z) => { if (!r && z.k === 'agg') r = z.f; }); return r; })(x.a) + '()'); } });
    q.items.forEach((it) => { if (!it.star) chk(it.e, false); });
    if (q.where) chk(q.where, true);
    const sub = (e) => (e.k === 'col' && !e.tab && alias[e.col.toLowerCase()] && !cols.some((c) => c.col.toLowerCase() === e.col.toLowerCase()) ? alias[e.col.toLowerCase()] : e.k === 'lit' && Number.isInteger(e.v) && q.items[e.v - 1] && !q.items[e.v - 1].star ? q.items[e.v - 1].e : e);
    const deep = (e) => { if (!e || typeof e !== 'object') return e; const s = e.k === 'col' ? sub(e) : e; if (s !== e) return s; const o = { ...e }; for (const k of ['l', 'r', 'a', 'b']) if (o[k] && typeof o[k] === 'object') o[k] = deep(o[k]); return o; };
    const group = q.group.map(sub); const order = q.order.map((o) => ({ e: deep(sub(o.e)), d: o.d })); const having = q.having ? deep(q.having) : null;
    group.forEach((e) => chk(e, true)); order.forEach((o) => chk(o.e, false)); if (having) chk(having, false);

    function ev(e, row, g) {
      switch (e.k) {
        case 'lit': return e.v;
        case 'col': { const i = find(e); return i < 0 ? e.col : row ? row.v[i] : null; }
        case 'agg': {
          if (!g) err('misuse of aggregate function ' + e.f + '()');
          if (e.star) return g.length;
          let xs = g.map((r) => ev(e.a, r, null)).filter((v) => v !== null);
          if (e.d) xs = [...new Set(xs)];
          if (e.f === 'COUNT') return xs.length;
          if (!xs.length) return null;
          const nums = xs.map((v) => (typeof v === 'number' ? v : parseFloat(v) || 0));
          if (e.f === 'SUM') return nums.reduce((a, b) => a + b, 0);
          if (e.f === 'AVG') return nums.reduce((a, b) => a + b, 0) / nums.length;
          return xs.reduce((a, b) => (e.f === 'MIN' ? (cmpv(b, a) < 0 ? b : a) : cmpv(b, a) > 0 ? b : a));
        }
        case 'and': { const a = truth(ev(e.l, row, g)), b = truth(ev(e.r, row, g)); return b2(a === false || b === false ? false : a === null || b === null ? null : true); }
        case 'or': { const a = truth(ev(e.l, row, g)), b = truth(ev(e.r, row, g)); return b2(a === true || b === true ? true : a === null || b === null ? null : false); }
        case 'not': { const a = truth(ev(e.l, row, g)); return b2(a === null ? null : !a); }
        case 'isnull': return b2((ev(e.l, row, g) === null) !== e.n);
        case 'in': { const a = ev(e.l, row, g); if (a === null) return null; let r = false; for (const x of e.list) { const b = ev(x, row, g); if (b === null) { if (!r) r = null; } else if (cmpv(a, b) === 0) { r = true; break; } } return b2(r === null ? null : r !== e.n); }
        case 'like': { const a = ev(e.l, row, g), b = ev(e.r, row, g); if (a === null || b === null) return null; const re = new RegExp('^' + String(b).replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/%/g, '[\\s\\S]*').replace(/_/g, '[\\s\\S]') + '$', 'i'); return b2(re.test(String(a)) !== e.n); }
        case 'between': { const v = ev(e.l, row, g), a = ev(e.a, row, g), b = ev(e.b, row, g); if (v === null || a === null || b === null) return null; return b2((cmpv(v, a) >= 0 && cmpv(v, b) <= 0) !== e.n); }
        case 'cmp': { const a = ev(e.l, row, g), b = ev(e.r, row, g); if (a === null || b === null) return null; const c = cmpv(a, b); return b2({ '=': c === 0, '==': c === 0, '<>': c !== 0, '!=': c !== 0, '<': c < 0, '<=': c <= 0, '>': c > 0, '>=': c >= 0 }[e.o]); }
        case 'ar': { const a = ev(e.l, row, g), b = ev(e.r, row, g); if (a === null || b === null) return null; const x = +a || 0, y = +b || 0; if (e.o === '+') return x + y; if (e.o === '-') return x - y; if (e.o === '*') return x * y; if (y === 0) return null; return Number.isInteger(x) && Number.isInteger(y) ? Math.trunc(x / y) : x / y; }
      }
      return err('syntax error');
    }

    // —— 2. WHERE：一行一行问，答「是」的才留下 ——
    const keep = rows.map((r) => (q.where ? truth(ev(q.where, r, null)) === true : true));
    const kept = rows.filter((_, i) => keep[i]);
    // —— 3. 汇总或逐行输出 ——
    const items = []; q.items.forEach((it) => { if (it.star) cols.forEach((c, i) => { if (!it.tab || c.tab.toLowerCase() === it.tab.toLowerCase()) items.push({ name: c.col, idx: i }); }); else items.push({ name: it.as || (it.e.k === 'col' ? it.e.col : it.text), e: it.e }); });
    const agg = q.group.length > 0 || q.items.some((it) => !it.star && hasAgg(it.e)) || (having && hasAgg(having)) || order.some((o) => hasAgg(o.e));
    let units;
    if (agg) {
      if (q.group.length) { const m = new Map(); for (const r of kept) { const k = JSON.stringify(group.map((e) => ev(e, r, null))); if (!m.has(k)) m.set(k, []); m.get(k).push(r); } units = [...m.entries()].sort((a, b) => { const x = JSON.parse(a[0]), y = JSON.parse(b[0]); for (let i = 0; i < x.length; i++) { const c = x[i] === null ? (y[i] === null ? 0 : -1) : y[i] === null ? 1 : cmpv(x[i], y[i]); if (c) return c; } return 0; }).map(([, g]) => ({ row: g[0], g })); } else units = [{ row: kept[0] || null, g: kept }];
      if (having) units = units.filter((u) => truth(ev(having, u.row, u.g)) === true);
    } else units = kept.map((r) => ({ row: r, g: null }));
    if (order.length) units = units.map((u, i) => ({ u, i, k: order.map((o) => ev(o.e, u.row, u.g)) })).sort((a, b) => { for (let i = 0; i < order.length; i++) { const x = a.k[i], y = b.k[i]; const c = x === null ? (y === null ? 0 : -1) : y === null ? 1 : cmpv(x, y); if (c) return order[i].d ? -c : c; } return a.i - b.i; }).map((x) => x.u);
    let out = units.map((u) => items.map((it) => (it.e ? ev(it.e, u.row, u.g) : u.row ? u.row.v[it.idx] : null)));
    if (q.distinct) { const s = new Set(); out = out.filter((r) => { const k = JSON.stringify(r); if (s.has(k)) return false; s.add(k); return true; }); }
    if (q.limit !== null) out = out.slice(0, q.limit);
    return { cols: items.map((i) => i.name), rows: out, tabs, fromCols: cols, from: rows, keep, nFrom: rows.length, nKept: kept.length, agg };
  }
  root.MiniSQL = { run, parse };
})(typeof window !== 'undefined' ? window : globalThis);
