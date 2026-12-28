/* 数据库一讲用的小 SQL 执行器：只支持这一讲用到的几种语句，全部在页面里真的执行。
   行为和报错照着 SQLite 写，labs-src/database-basics/check_sql.py 拿几百条语句和真的 SQLite 逐条对过。
   会做：SELECT（列、*、表达式、COUNT / SUM / MAX / MIN、JOIN … ON、WHERE、ORDER BY、LIMIT）、INSERT、UPDATE、DELETE、
         CREATE INDEX、DROP INDEX、DROP TABLE；? 参数；-- 注释；分号隔开的多句。
   每次执行都记下：looked = 从表里取出来看过的行，idx = 在目录里翻过的条目。 */
(function (G) {
  class SqlError extends Error { constructor(m, hint) { super(m); this.hint = hint || ''; } }
  const err = (m, h) => { throw new SqlError(m, h); };
  const KW = new Set('SELECT FROM WHERE ORDER BY ASC DESC LIMIT INSERT INTO VALUES UPDATE SET DELETE CREATE INDEX UNIQUE ON DROP TABLE IF EXISTS JOIN INNER LEFT AND OR NOT LIKE IS NULL AS IN GROUP HAVING BEGIN COMMIT ROLLBACK EXPLAIN DISTINCT BETWEEN RIGHT FULL CROSS NATURAL UNION EXCEPT INTERSECT CASE OFFSET WITH'.split(' '));
  // 真的 SQLite 里有、这里没做的写法：直接说没做，不冒充语法错误
  const LACK = new Set('IN EXISTS GROUP HAVING LEFT RIGHT FULL CROSS NATURAL USING UNION EXCEPT INTERSECT CASE OFFSET WITH DISTINCT BETWEEN GLOB RETURNING PRAGMA ALTER REPLACE'.split(' ')), LACKF = new Set('AVG TOTAL GROUP_CONCAT LENGTH LOWER UPPER ROUND ABS SUBSTR TRIM COALESCE IFNULL DATE TIME DATETIME RANDOM CAST'.split(' '));
  const lack = (w, h) => err('这个小执行器没有做 ' + w, h || '真的 SQLite 里有这种写法，只是这一讲用不到');
  const WORD = /[A-Za-z_\u0080-\uffff]/, WORD2 = /[A-Za-z0-9_$\u0080-\uffff]/;
  function tokens(src) {
    const out = []; let i = 0; const n = src.length;
    const push = (t, s, e, v) => out.push({ t, s, e, raw: src.slice(s, e), v });
    while (i < n) {
      const c = src[i];
      if (/\s/.test(c)) { i++; continue; }
      if (c === '-' && src[i + 1] === '-') { let j = src.indexOf('\n', i); if (j < 0) j = n; push('comment', i, j); i = j; continue; }
      if (c === "'" || c === '"') {
        let j = i + 1, v = '';
        for (;;) {
          if (j >= n) { push('bad', i, n); return out; }
          if (src[j] === c) { if (src[j + 1] === c) { v += c; j += 2; continue; } break; }
          v += src[j++];
        }
        push(c === "'" ? 'str' : 'qid', i, j + 1, v); i = j + 1; continue;
      }
      if (/[0-9]/.test(c) || (c === '.' && /[0-9]/.test(src[i + 1] || ''))) {
        let j = i; while (j < n && /[0-9.]/.test(src[j])) j++;
        if (j < n && WORD2.test(src[j])) { while (j < n && WORD2.test(src[j])) j++; push('bad', i, j); return out; }
        push('num', i, j, Number(src.slice(i, j))); i = j; continue;
      }
      if (WORD.test(c)) { let j = i; while (j < n && WORD2.test(src[j])) j++; const w = src.slice(i, j), u = w.toUpperCase(); push(KW.has(u) ? 'kw' : 'id', i, j, KW.has(u) ? u : w); i = j; continue; }
      const two = src.slice(i, i + 2);
      if (['<=', '>=', '<>', '!=', '==', '||'].includes(two)) { push('op', i, i + 2, two); i += 2; continue; }
      if ('()*,;=<>+-/.?%'.includes(c)) { push('op', i, i + 1, c); i++; continue; }
      push('bad', i, i + 1); return out;
    }
    return out;
  }

  function parse(src) {
    const T = tokens(src).filter((t) => t.t !== 'comment'); let p = 0, nparam = 0;
    const peek = () => T[p];
    const syn = (t) => {
      if (!t) err('incomplete input', '话没说完，后面还缺东西');
      if (t.t === 'bad') err(`unrecognized token: "${t.raw}"`, /^['"]/.test(t.raw) ? '这个引号没有配成对，后面的字全被当成了文字' : '数据库不认识这个写法');
      if ((t.t === 'kw' || t.t === 'id') && LACK.has(t.raw.toUpperCase())) lack(t.raw.toUpperCase());
      err(`near "${t.raw}": syntax error`, t.t === 'str' || /[，。；（）]/.test(t.raw) ? '在这里读不下去了：看看前面是不是少了逗号、引号，或者用了全角标点' : '在这里读不下去了：从这个词往前看');
    };
    const is = (v) => { const t = T[p]; return t && (t.t === 'kw' || t.t === 'op') && t.v === v; };
    const eat = (v) => { if (is(v)) { p++; return true; } return false; };
    const need = (v) => { if (!eat(v)) syn(T[p]); };
    const name = () => { const t = T[p]; if (t && (t.t === 'id' || t.t === 'qid')) { p++; return t.v; } syn(t); };
    const orE = () => { let a = andE(); while (eat('OR')) a = { k: 'or', a, b: andE() }; return a; };
    const andE = () => { let a = notE(); while (eat('AND')) a = { k: 'and', a, b: notE() }; return a; };
    const notE = () => eat('NOT') ? { k: 'not', a: notE() } : cmpE();
    function cmpE() {
      let a = addE();
      for (;;) {
        const t = T[p]; if (!t) return a;
        if (t.t === 'op' && ['=', '==', '<>', '!=', '<', '>', '<=', '>='].includes(t.v)) { p++; a = { k: 'cmp', op: t.v === '==' ? '=' : t.v === '!=' ? '<>' : t.v, a, b: addE() }; }
        else if (t.t === 'kw' && t.v === 'LIKE') { p++; a = { k: 'like', a, b: addE() }; }
        else if (t.t === 'kw' && t.v === 'NOT' && T[p + 1] && T[p + 1].v === 'LIKE') { p += 2; a = { k: 'not', a: { k: 'like', a, b: addE() } }; }
        else if (t.t === 'kw' && t.v === 'NOT' && T[p + 1] && LACK.has(T[p + 1].v)) syn(T[p + 1]);
        else if (t.t === 'kw' && t.v === 'IS') { p++; const n = eat('NOT'); need('NULL'); a = { k: 'isnull', a, not: n }; }
        else return a;
      }
    }
    const addE = () => { let a = mulE(); while (is('+') || is('-') || is('||')) { const op = T[p++].v; a = { k: 'ar', op, a, b: mulE() }; } return a; };
    const mulE = () => { let a = unE(); while (is('*') || is('/') || is('%')) { const op = T[p++].v; a = { k: 'ar', op, a, b: unE() }; } return a; };
    const unE = () => eat('-') ? { k: 'neg', a: unE() } : eat('+') ? unE() : prim();
    function prim() {
      const t = T[p]; if (!t) syn(t);
      if (t.t === 'num' || t.t === 'str') { p++; return { k: 'lit', v: t.v }; }
      if (eat('NULL')) return { k: 'lit', v: null };
      if (eat('?')) return { k: 'par', i: nparam++ };
      if (eat('(')) { const e = orE(); need(')'); return e; }
      if (t.t === 'id' || t.t === 'qid') {
        p++;
        if (t.t === 'id' && is('(')) {
          p++; const f = t.v.toUpperCase(); if (LACKF.has(f)) lack(f + '()');
          if (!['COUNT', 'SUM', 'MAX', 'MIN'].includes(f)) err(`no such function: ${t.v}`, '这个小执行器只认 COUNT、SUM、MAX、MIN');
          if (f === 'COUNT' && eat('*')) { need(')'); return { k: 'agg', f, a: null }; }
          const a = orE(); need(')'); return { k: 'agg', f, a };
        }
        if (eat('.')) return { k: 'col', t: t.v, c: name(), q: t.t === 'qid' };
        return { k: 'col', t: null, c: t.v, q: t.t === 'qid' };
      }
      syn(t);
    }
    function one() {
      const t = T[p];
      if (eat('SELECT')) {
        const s = { op: 'select', items: [], join: null, where: null, order: [], limit: null };
        do {
          if (eat('*')) { s.items.push({ star: true }); continue; }
          const a = p, e = orE(), b = p; let as = null;
          if (eat('AS')) as = name(); else if (T[p] && T[p].t === 'id') as = name();
          s.items.push({ e, as, text: src.slice(T[a].s, T[b - 1].e) });
        } while (eat(','));
        if (!eat('FROM')) { if (T[p] && !is(';')) syn(T[p]); s.from = null; return s; }
        s.from = { t: name() }; if (eat('AS')) s.from.as = name(); else if (T[p] && T[p].t === 'id') s.from.as = name();
        if (is(',')) lack('用逗号连接两张表', '这一讲只用到 JOIN … ON');
        eat('INNER');
        if (eat('JOIN')) { s.join = { t: name() }; if (eat('AS')) s.join.as = name(); else if (T[p] && T[p].t === 'id') s.join.as = name(); s.join.on = eat('ON') ? orE() : null; }
        if (eat('WHERE')) s.where = orE();
        if (eat('ORDER')) { need('BY'); do { const e = orE(); let d = 1; if (eat('DESC')) d = -1; else eat('ASC'); s.order.push({ e, d }); } while (eat(',')); }
        if (eat('LIMIT')) s.limit = addE();
        return s;
      }
      if (eat('INSERT')) {
        need('INTO'); const s = { op: 'insert', t: name(), cols: null, rows: [] };
        if (eat('(')) { s.cols = []; do s.cols.push(name()); while (eat(',')); need(')'); }
        need('VALUES'); do { need('('); const r = []; do r.push(orE()); while (eat(',')); need(')'); s.rows.push(r); } while (eat(','));
        return s;
      }
      if (eat('UPDATE')) {
        const s = { op: 'update', t: name(), set: [], where: null }; need('SET');
        do { const c = name(); need('='); s.set.push({ c, e: orE() }); } while (eat(','));
        if (eat('WHERE')) s.where = orE(); return s;
      }
      if (eat('DELETE')) { need('FROM'); const s = { op: 'delete', t: name(), where: null }; if (eat('WHERE')) s.where = orE(); return s; }
      if (eat('CREATE')) {
        const u = eat('UNIQUE');
        if (!is('INDEX') || u) lack('CREATE ' + ((T[p] || {}).raw || ''), '只有 CREATE INDEX');
        p++; const s = { op: 'mkidx', n: name() }; need('ON'); s.t = name(); need('('); s.c = name(); need(')'); return s;
      }
      if (eat('DROP')) { if (eat('INDEX')) return { op: 'rmidx', n: name() }; need('TABLE'); const ie = eat('IF'); if (ie) need('EXISTS'); return { op: 'rmtab', t: name(), ie }; }
      if (t && t.t === 'kw' && ['BEGIN', 'COMMIT', 'ROLLBACK', 'EXPLAIN'].includes(t.v)) lack(t.v, t.v === 'EXPLAIN' ? '它走了哪条路，每次运行后就写在结果下面' : '事务在第 5 个实验里看');
      syn(t);
    }
    const list = [];
    while (p < T.length) {
      if (eat(';')) continue;
      const s0 = p, st = one(); if (p < T.length && !is(';')) syn(T[p]);
      st.text = src.slice(T[s0].s, T[p - 1].e); st.nparam = nparam; list.push(st);
    }
    return list;
  }

  const cpCmp = (a, b) => { const x = Array.from(a), y = Array.from(b); for (let i = 0; i < x.length && i < y.length; i++) { const d = x[i].codePointAt(0) - y[i].codePointAt(0); if (d) return d < 0 ? -1 : 1; } return Math.sign(x.length - y.length); };
  const rank = (v) => v === null ? 0 : typeof v === 'number' ? 1 : 2;
  const cmpV = (a, b) => { const r = rank(a) - rank(b); if (r) return Math.sign(r); if (a === null) return 0; return typeof a === 'number' ? Math.sign(a - b) : cpCmp(a, b); };
  const numLike = (s) => /^\s*[-+]?(\d+\.?\d*|\.\d+)\s*$/.test(s);
  const toNum = (v) => { if (v === null) return null; if (typeof v === 'number') return v; const m = /^\s*[-+]?(\d+\.?\d*|\.\d+)/.exec(v); return m ? Number(m[0]) : 0; };
  const aff = (v, ty) => ty === 'INTEGER' ? (typeof v === 'string' && numLike(v) ? Number(v) : v) : (typeof v === 'number' ? String(v) : v);
  const truthy = (v) => v === null ? null : toNum(v) !== 0;

  class DB {
    constructor(spec) { this.tables = {}; this.indexes = {}; for (const k in spec) this.tables[k] = { cols: spec[k].cols.map((c) => ({ ...c })), pk: spec[k].cols.findIndex((c) => c.pk), rows: spec[k].rows.map((r) => r.slice()) }; }
    clone() { const d = new DB({}); for (const k in this.tables) { const t = this.tables[k]; d.tables[k] = { cols: t.cols, pk: t.pk, rows: t.rows.map((r) => r.slice()) }; } d.indexes = { ...this.indexes }; return d; }
    tab(n) { const k = Object.keys(this.tables).find((x) => x.toLowerCase() === n.toLowerCase()); if (!k) err(`no such table: ${n}`, '没有这张表'); return { ...this.tables[k], name: k, ref: this.tables[k] }; }
    entries(tn, ci) { const t = this.tables[tn]; return t.rows.map((r) => [r[ci], r[t.pk]]).sort((a, b) => cmpV(a[0], b[0]) || a[1] - b[1]); }
    idxOn(tn, c) { return Object.keys(this.indexes).find((n) => this.indexes[n].t === tn && this.indexes[n].c === c); }

    /* 一次执行一句；params 是 ? 的值 */
    run(st, params) {
      params = params || []; const need = st.nparam || 0;
      if (need !== params.length) err(`Incorrect number of bindings supplied. The current statement uses ${need}, and there are ${params.length} supplied.`, '问号的个数和交过来的值对不上');
      const R = { op: st.op, cols: [], rows: [], changes: 0, looked: [], idx: [], plan: [], written: 0 };
      const db = this;
      const find = (src, e) => {                       // 列名 → [第几张表, 第几列]
        const hit = [];
        src.forEach((s, i) => { if (e.t && e.t.toLowerCase() !== s.as.toLowerCase()) return; const j = s.cols.findIndex((c) => c.n.toLowerCase() === e.c.toLowerCase()); if (j >= 0) hit.push([i, j]); });
        const full = (e.t ? e.t + '.' : '') + e.c;
        if (!hit.length) err(`no such column: ${full}`, e.q ? '双引号括起来的是名字。要写文字，用单引号' : /[^\x00-\x7f]/.test(e.c) ? '文字要用单引号括起来，不然会被当成列名' : '没有这一列');
        if (hit.length > 1) err(`ambiguous column name: ${full}`, '两张表都有这一列，要写成「表名.列名」');
        return hit[0];
      };
      const ty = (src, e) => { if (e.k !== 'col') return null; const [i, j] = find(src, e); return src[i].cols[j].t; };
      const bindE = (src, e, agg) => {                 // 先整句检查一遍列名，再执行
        if (!e) return; if (e.k === 'col') find(src, e);
        if (e.k === 'agg' && !agg) err(`misuse of aggregate function ${e.f}()`, 'COUNT 这类函数只能写在 SELECT 后面');
        for (const k of ['a', 'b']) if (e[k]) bindE(src, e[k], agg);
      };
      const ev = (src, row, e) => {
        switch (e.k) {
          case 'lit': return e.v;
          case 'par': return params[e.i];
          case 'col': { const [i, j] = find(src, e); return row[i][j]; }
          case 'and': { const a = truthy(ev(src, row, e.a)), b = truthy(ev(src, row, e.b)); return a === false || b === false ? 0 : a === null || b === null ? null : 1; }
          case 'or': { const a = truthy(ev(src, row, e.a)), b = truthy(ev(src, row, e.b)); return a === true || b === true ? 1 : a === null || b === null ? null : 0; }
          case 'not': { const a = truthy(ev(src, row, e.a)); return a === null ? null : a ? 0 : 1; }
          case 'isnull': return (ev(src, row, e.a) === null) !== e.not ? 1 : 0;
          case 'neg': { const a = toNum(ev(src, row, e.a)); return a === null ? null : -a; }
          case 'like': {
            const a = ev(src, row, e.a), b = ev(src, row, e.b); if (a === null || b === null) return null;
            const re = Array.from(String(b)).map((c) => c === '%' ? '[\\s\\S]*' : c === '_' ? '[\\s\\S]' : /[A-Za-z]/.test(c) ? `[${c.toLowerCase()}${c.toUpperCase()}]` : c.replace(/[.*+?^${}()|[\]\\\/]/g, '\\$&')).join('');
            return new RegExp('^' + re + '$', 'u').test(String(a)) ? 1 : 0;
          }
          case 'cmp': {
            let a = ev(src, row, e.a), b = ev(src, row, e.b); if (a === null || b === null) return null;
            const ta = ty(src, e.a), tb = ty(src, e.b);
            if (ta === 'INTEGER' && tb !== 'INTEGER') b = aff(b, 'INTEGER'); else if (tb === 'INTEGER' && ta !== 'INTEGER') a = aff(a, 'INTEGER');
            else if (ta === 'TEXT' && !tb) b = aff(b, 'TEXT'); else if (tb === 'TEXT' && !ta) a = aff(a, 'TEXT');
            const c = cmpV(a, b); return ({ '=': c === 0, '<>': c !== 0, '<': c < 0, '>': c > 0, '<=': c <= 0, '>=': c >= 0 })[e.op] ? 1 : 0;
          }
          case 'ar': {
            const x = ev(src, row, e.a), y = ev(src, row, e.b); if (x === null || y === null) return null;
            if (e.op === '||') return String(x) + String(y);
            const a = toNum(x), b = toNum(y), int = Number.isInteger(a) && Number.isInteger(b);
            if (e.op === '+') return a + b; if (e.op === '-') return a - b; if (e.op === '*') return a * b;
            if (b === 0) return null; if (e.op === '%') return Math.trunc(a) % Math.trunc(b); return int ? Math.trunc(a / b) : a / b;
          }
        }
        err('?');
      };
      const S = (tr) => { const t = db.tab(tr.t); return { ...t, as: tr.as || t.name }; };
      const conj = (e) => !e ? [] : e.k === 'and' ? [...conj(e.a), ...conj(e.b)] : [e];
      const isConst = (e) => e.k === 'lit' || e.k === 'par' || (e.k === 'neg' && isConst(e.a));
      /* 怎么找到行：主键相等 > 有目录的列相等 > 主键范围 > 从头看到尾 */
      const path = (src, i, terms, constOk, row, order, limited) => {
        const s = src[i], eq = [], rng = [];
        for (const t of terms) {
          if (t.k !== 'cmp') continue;
          for (const [a, b, fl] of [[t.a, t.b, 0], [t.b, t.a, 1]]) {
            if (a.k !== 'col') continue; let h; try { h = find(src, a); } catch (_) { continue; }
            if (h[0] !== i || !constOk(b)) continue;
            const op = fl ? ({ '<': '>', '>': '<', '<=': '>=', '>=': '<=' }[t.op] || t.op) : t.op;
            (op === '=' ? eq : rng).push({ j: h[1], b, op });
          }
        }
        const val = (x) => aff(ev(src, row, x.b), s.cols[x.j].t);
        const pk = eq.find((x) => x.j === s.pk);
        if (pk) return { kind: 'pk', v: val(pk) };
        const ix = eq.find((x) => db.idxOn(s.name, s.cols[x.j].n));
        if (ix) return { kind: 'idx', n: db.idxOn(s.name, s.cols[ix.j].n), j: ix.j, v: val(ix) };
        const pr = rng.filter((x) => x.j === s.pk && x.op !== '<>');
        if (pr.length) return { kind: 'range', f: (id) => pr.every((x) => { const c = cmpV(id, val(x)); return ({ '<': c < 0, '>': c > 0, '<=': c <= 0, '>=': c >= 0 })[x.op]; }) };
        if (order && order.k === 'col' && limited) { const [oi, oj] = find(src, order); const n = oi === i && oj !== s.pk && db.idxOn(s.name, s.cols[oj].n); if (n) return { kind: 'walk', n, j: oj }; }
        return { kind: 'scan' };
      };
      function* visit(s, ph, desc) {                    // 一行一行往外送，并记账
        const see = (r) => { R.looked.push([s.name, r[s.pk]]); return r; };
        if (ph.kind === 'pk') { const r = s.rows.find((x) => x[s.pk] === ph.v); if (r) yield see(r); return; }
        if (ph.kind === 'idx' || ph.kind === 'walk') {
          const E = db.entries(s.name, ph.j), byId = new Map(s.rows.map((r) => [r[s.pk], r]));
          const note = (k, how) => R.idx.push({ n: ph.n, k, how, key: E[k][0], id: E[k][1] });
          if (ph.kind === 'walk') { const o = E.map((_, k) => k); if (desc) o.reverse(); for (const k of o) { note(k, 'read'); yield see(byId.get(E[k][1])); } return; }
          let lo = 0, hi = E.length - 1, at = -1;       // 对半查，找头一条（倒着读时找最后一条）
          while (lo <= hi) { const m = (lo + hi) >> 1, c = cmpV(E[m][0], ph.v); note(m, 'half'); if (c === 0) { at = m; if (desc) lo = m + 1; else hi = m - 1; } else if (c < 0) lo = m + 1; else hi = m - 1; }
          if (at < 0) return;
          for (let k = at; k >= 0 && k < E.length; k += desc ? -1 : 1) { note(k, 'read'); if (cmpV(E[k][0], ph.v)) break; yield see(byId.get(E[k][1])); }
          return;
        }
        const L = s.rows.slice(); if (desc) L.reverse();
        for (const r of L) { if (ph.kind === 'range' && !ph.f(r[s.pk])) continue; yield see(r); }
      }
      const say = (s, ph) => { const c = ph.j != null ? s.cols[ph.j].n : ''; return ({ pk: `${s.name}：按主键 ${s.cols[s.pk].n} 直接翻到`, idx: `${s.name}：先翻目录 ${ph.n}（${c}），再回表里取`, range: `${s.name}：按主键 ${s.cols[s.pk].n} 只看一段`, walk: `${s.name}：顺着目录 ${ph.n} 走`, scan: `${s.name}：从头看到尾` })[ph.kind]; };

      if (st.op === 'select') {
        if (!st.from) { const src = []; st.items.forEach((x) => { if (x.star) err('no tables specified'); bindE(src, x.e); R.cols.push(x.as || x.text); }); R.rows.push(st.items.map((x) => ev(src, [], x.e))); return R; }
        const src = [S(st.from)]; if (st.join) src.push(S(st.join));
        const items = []; for (const x of st.items) { if (x.star) src.forEach((s) => s.cols.forEach((c) => items.push({ e: { k: 'col', t: s.as, c: c.n }, name: c.n }))); else { bindE(src, x.e, true); items.push({ e: x.e, name: x.as || (x.e.k === 'col' ? src[find(src, x.e)[0]].cols[find(src, x.e)[1]].n : x.text) }); } }
        bindE(src, st.where); if (st.join && st.join.on) bindE(src, st.join.on);
        const order = st.order.map((o) => { if (o.e.k === 'lit' && Number.isInteger(o.e.v)) return { ...o, e: items[o.e.v - 1].e }; if (o.e.k === 'col' && !o.e.t) { const a = st.items.find((x) => x.as && x.as.toLowerCase() === o.e.c.toLowerCase()); if (a) return { ...o, e: a.e }; } return o; }); order.forEach((o) => bindE(src, o.e));
        let limit = Infinity; if (st.limit) { limit = ev([], [], st.limit); if (!Number.isInteger(limit)) err('datatype mismatch'); if (limit < 0) limit = Infinity; }
        const agg = items.some((x) => { const f = (e) => e && (e.k === 'agg' || f(e.a) || f(e.b)); return f(x.e); });
        const terms = conj(st.where), first = order[0];
        const isPk = (e) => e.k === 'col' && find(src, e)[0] === 0 && find(src, e)[1] === src[0].pk;
        const p0 = path(src, 0, terms, isConst, [], first && first.e, limit < Infinity && !agg);
        const free = !order.length || (isPk(first.e)) || (p0.kind === 'walk' && order.length === 1);  // 天然就是这个顺序，不用再排
        const desc = free && first ? first.d < 0 : false;
        R.plan.push(say(src[0], p0)); let out = [], p1say = null;
        const ok = (e, row) => !e || truthy(ev(src, row, e)) === true;
        const pre = st.join ? terms.filter((t) => { try { bindE([src[0]], t); return true; } catch (_) { return false; } }) : [];
        if (limit > 0) outer: for (const r0 of visit(src[0], p0, desc)) {
          if (!st.join) { if (!ok(st.where, [r0])) continue; out.push([r0]); if (free && !agg && out.length >= limit) break; continue; }
          if (!pre.every((t) => truthy(ev([src[0]], [r0], t)) === true)) continue;
          const jt = [...conj(st.join.on), ...terms], known = (e) => isConst(e) || (e.k === 'col' && find(src, e)[0] === 0);
          const p1 = path(src, 1, jt, known, [r0, null]); if (!p1say) { p1say = say(src[1], p1); R.plan.push('每拿到一行，再查 ' + p1say); }
          for (const r1 of visit(src[1], p1, false)) { const row = [r0, r1]; if (!ok(st.join.on, row) || !ok(st.where, row)) continue; out.push(row); if (free && !agg && out.length >= limit) break outer; }
        }
        R.cols = items.map((x) => x.name);
        if (agg) {
          const ag = (e) => {
            if (e.k !== 'agg') { if (e.k === 'lit' || e.k === 'par') return e; if (e.k === 'col') return { k: 'lit', v: out.length ? ev(src, out[out.length - 1], e) : null }; return { ...e, a: e.a && ag(e.a), b: e.b && ag(e.b) }; }
            if (!e.a) return { k: 'lit', v: out.length }; const v = out.map((r) => ev(src, r, e.a)).filter((x) => x !== null);
            if (e.f === 'COUNT') return { k: 'lit', v: v.length }; if (!v.length) return { k: 'lit', v: null };
            if (e.f === 'SUM') return { k: 'lit', v: v.reduce((a, b) => a + toNum(b), 0) };
            return { k: 'lit', v: v.reduce((a, b) => (cmpV(b, a) > 0) === (e.f === 'MAX') ? b : a) };
          };
          if (limit > 0) R.rows = [items.map((x) => ev(src, [], ag(x.e)))]; return R;
        }
        if (!free) { const keyed = out.map((r, i) => [order.map((o) => ev(src, r, o.e)), r, i]); keyed.sort((a, b) => { for (let i = 0; i < order.length; i++) { const c = cmpV(a[0][i], b[0][i]) * order[i].d; if (c) return c; } return a[2] - b[2]; }); out = keyed.map((x) => x[1]); R.plan.push('把留下的行重新排一遍'); }
        out = out.slice(0, limit); R.out = out.map((r) => r.map((x, i) => [src[i].name, x[src[i].pk]]));
        R.rows = out.map((r) => items.map((x) => ev(src, r, x.e))); return R;
      }
      const touchIdx = (tn, cols) => Object.values(this.indexes).filter((x) => x.t === tn && (!cols || cols.includes(x.c))).length;
      const pkVal = (s, v) => { v = aff(v, 'INTEGER'); if (!Number.isInteger(v)) err('datatype mismatch', '主键要填整数'); return v; };
      if (st.op === 'insert') {
        const s = db.tab(st.t), cols = st.cols ? st.cols.map((c) => { const j = s.cols.findIndex((x) => x.n.toLowerCase() === c.toLowerCase()); if (j < 0) err(`table ${s.name} has no column named ${c}`, '没有这一列'); return j; }) : s.cols.map((_, j) => j);
        const add = [];
        for (const r of st.rows) {
          if (r.length !== cols.length) { if (st.cols) err(`${r.length} values for ${cols.length} columns`, '列数和值的个数对不上'); err(`table ${s.name} has ${cols.length} columns but ${r.length} values were supplied`, '列数和值的个数对不上'); }
          r.forEach((e) => { if (e.k === 'col' || (e.a && e.a.k === 'col')) bindE([], e); });
          const row = s.cols.map(() => null); cols.forEach((j, i) => { row[j] = aff(ev([], [], r[i]), s.cols[j].t); });
          const all = s.rows.concat(add); if (row[s.pk] === null) row[s.pk] = all.reduce((m, x) => Math.max(m, x[s.pk]), 0) + 1; else row[s.pk] = pkVal(s, row[s.pk]);
          if (all.some((x) => x[s.pk] === row[s.pk])) err(`UNIQUE constraint failed: ${s.name}.${s.cols[s.pk].n}`, '主键不许重复，这个编号已经有人用了');
          add.push(row);
        }
        s.ref.rows.push(...add); s.ref.rows.sort((a, b) => a[s.pk] - b[s.pk]); R.changes = add.length; R.touched = add.map((r) => [s.name, r[s.pk]]); R.written = add.length * (1 + touchIdx(s.name)); return R;
      }
      if (st.op === 'update' || st.op === 'delete') {
        const s = S({ t: st.t }), src = [s]; bindE(src, st.where);
        const set = (st.set || []).map((x) => { const j = s.cols.findIndex((c) => c.n.toLowerCase() === x.c.toLowerCase()); if (j < 0) err(`no such column: ${x.c}`, '没有这一列'); bindE(src, x.e); return { j, e: x.e }; });
        const ph = path(src, 0, conj(st.where), isConst, []); R.plan.push(say(s, ph));
        const hit = []; for (const r of visit(s, ph, false)) if (!st.where || truthy(ev(src, [r], st.where)) === true) hit.push(r);
        R.changes = hit.length; const ids = new Set(hit.map((r) => r[s.pk]));
        if (st.op === 'delete') { s.ref.rows = s.ref.rows.filter((r) => !ids.has(r[s.pk])); R.written = hit.length; R.gone = [...ids].map((i) => [s.name, i]); return R; }
        const next = s.ref.rows.map((r) => { if (!ids.has(r[s.pk])) return r; const q = r.slice(); set.forEach((x) => { const v = ev(src, [r], x.e); q[x.j] = x.j === s.pk ? pkVal(s, v) : aff(v, s.cols[x.j].t); }); return q; });
        if (set.some((x) => x.j === s.pk)) { const seen = new Set(); for (const r of next) { if (seen.has(r[s.pk])) err(`UNIQUE constraint failed: ${s.name}.${s.cols[s.pk].n}`, '主键不许重复，这个编号已经有人用了'); seen.add(r[s.pk]); } next.sort((a, b) => a[s.pk] - b[s.pk]); }
        s.ref.rows = next; R.touched = [...ids].map((i) => [s.name, i]); R.written = hit.length * (1 + touchIdx(s.name, set.map((x) => s.cols[x.j].n))); return R;
      }
      if (st.op === 'mkidx') {
        const s = db.tab(st.t); if (this.indexes[st.n]) err(`index ${st.n} already exists`, '这份目录已经有了');
        const c = s.cols.find((x) => x.n.toLowerCase() === st.c.toLowerCase()); if (!c) err(`table ${s.name} has no column named ${st.c}`, '没有这一列');
        this.indexes[st.n] = { t: s.name, c: c.n }; R.written = s.rows.length; R.looked = s.rows.map((r) => [s.name, r[s.pk]]); return R;
      }
      if (st.op === 'rmidx') { if (!this.indexes[st.n]) err(`no such index: ${st.n}`, '没有这份目录'); delete this.indexes[st.n]; return R; }
      if (st.op === 'rmtab') { let s; try { s = db.tab(st.t); } catch (e) { if (st.ie) return R; throw e; } delete this.tables[s.name]; for (const n in this.indexes) if (this.indexes[n].t === s.name) delete this.indexes[n]; return R; }
    }
    /* 只收一句，多了就拒绝（多数驱动和 D1 的 prepare 都是这样） */
    exec(sql, params) { const L = parse(sql); if (!L.length) err('空的', '一个字都没写'); if (L.length > 1) err('You can only execute one statement at a time.', '一次只收一句'); return this.run(L[0], params); }
    /* 收一整段，分号隔开的每一句都执行 */
    script(sql) {
      const out = []; const bits = tokens(sql); const cut = []; let a = 0;                      // 一句一句读、一句一句做：前面的做完了，后面才报错
      for (const t of bits) { if (t.t === 'op' && t.v === ';') { cut.push(sql.slice(a, t.e)); a = t.e; } } cut.push(sql.slice(a));
      for (const s of cut) { for (const st of parse(s)) out.push({ text: st.text, r: this.run(st) }); }
      return out;
    }
  }
  G.MiniSQL = { DB, tokens, parse, SqlError, cmpV };
})(typeof globalThis !== 'undefined' ? globalThis : this);
