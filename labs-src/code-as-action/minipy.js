/* 小 Python：实验页里真的跑正文那段程序用的解释器。只认得读懂这一讲需要的那一小部分 Python：
   赋值、for / while / if、def、try、列表 / 字典 / 元组、推导式、f 字符串、常用内置函数和方法。
   整个解释器写成生成器：碰到工具就 yield 出去，外面把结果 next() 回来，程序再从原地继续。
   它没有 open、没有 import、没有网络：程序能碰到的外面，只有传进来的那几个工具。
   由 toy.py 原样写进实验页；test_minipy.py 拿同一批程序和真的 Python 逐个对输出。 */
const PY = (() => {
  class Flt { constructor(v) { this.v = v; } }
  class Tup { constructor(a) { this.a = a; } }
  class Dict { constructor() { this.m = new Map(); } set(k, v) { this.m.set(hk(k, 'dict key'), [k, v]); } has(k) { return this.m.has(hk(k)); } get(k) { return this.m.get(hk(k))[1]; } del(k) { this.m.delete(hk(k)); } keys() { return [...this.m.values()].map((e) => e[0]); } vals() { return [...this.m.values()].map((e) => e[1]); } items() { return [...this.m.values()].map((e) => new Tup([e[0], e[1]])); } get size() { return this.m.size; } }
  class PSet { constructor(xs = []) { this.d = new Dict(); xs.forEach((x) => (hk(x, 'set element'), this.d.set(x, true))); } }
  class Fn { constructor(name, call, tool) { this.name = name; this.call = call; this.tool = tool; } }
  class PyErr extends Error { constructor(type, msg, arg) { super(msg); this.type = type; this.msg = msg; this.arg = arg; } }
  class Brk {} class Cont {} class Ret { constructor(v) { this.v = v; } }
  const err = (t, m, a) => { throw new PyErr(t, m, a); };
  const tname = (v) => v === null || v === undefined ? 'NoneType' : typeof v === 'boolean' ? 'bool' : typeof v === 'number' ? 'int' : typeof v === 'string' ? 'str' : v instanceof Flt ? 'float' : Array.isArray(v) ? 'list' : v instanceof Tup ? 'tuple' : v instanceof Dict ? 'dict' : v instanceof PSet ? 'set' : v instanceof Fn ? (v.tool || v.user ? 'function' : 'builtin_function_or_method') : 'object';
  function hk(k, as = 'dict key') { const t = tname(k); if (t === 'list' || t === 'dict' || t === 'set') err('TypeError', `cannot use '${t}' as a ${as} (unhashable type: '${t}')`); return t === 'str' ? 's' + k : t === 'tuple' ? 't(' + k.a.map(hk).join() + ')' : t === 'NoneType' ? 'none' : 'n' + num(k); }
  const isNum = (v) => typeof v === 'number' || typeof v === 'boolean' || v instanceof Flt;
  const num = (v) => v instanceof Flt ? v.v : +v;
  const truthy = (v) => v === null || v === undefined ? false : isNum(v) ? num(v) !== 0 : typeof v === 'string' || Array.isArray(v) ? v.length > 0 : v instanceof Tup ? v.a.length > 0 : v instanceof Dict ? v.size > 0 : v instanceof PSet ? v.d.size > 0 : true;
  const fltStr = (x) => { if (!isFinite(x)) return isNaN(x) ? 'nan' : x > 0 ? 'inf' : '-inf'; if (Number.isInteger(x) && Math.abs(x) < 1e16) return x + '.0'; const s = String(x); return s.replace(/e([+-])(\d)$/, 'e$10$2'); };
  const repr = (v) => typeof v === 'string' ? (v.includes("'") && !v.includes('"') ? `"${v}"` : `'${v.replace(/\\/g, '\\\\').replace(/'/g, "\\'").replace(/\n/g, '\\n')}'`) : Array.isArray(v) ? '[' + v.map(repr).join(', ') + ']' : v instanceof Tup ? '(' + v.a.map(repr).join(', ') + (v.a.length === 1 ? ',' : '') + ')' : v instanceof Dict ? '{' + v.items().map((t) => repr(t.a[0]) + ': ' + repr(t.a[1])).join(', ') + '}' : v instanceof PSet ? (v.d.size ? '{' + v.d.keys().map(repr).join(', ') + '}' : 'set()') : v instanceof Fn ? `<function ${v.name}>` : str(v);
  const str = (v) => typeof v === 'string' ? v : v === null || v === undefined ? 'None' : v === true ? 'True' : v === false ? 'False' : typeof v === 'number' ? String(v) : v instanceof Flt ? fltStr(v.v) : v instanceof PyErr ? (v.type === 'KeyError' ? repr(v.arg) : v.msg) : repr(v);
  const eq = (a, b) => isNum(a) && isNum(b) ? num(a) === num(b) : Array.isArray(a) && Array.isArray(b) ? a.length === b.length && a.every((x, i) => eq(x, b[i])) : a instanceof Tup && b instanceof Tup ? eq(a.a, b.a) : a instanceof Dict && b instanceof Dict ? a.size === b.size && a.keys().every((k) => b.has(k) && eq(a.get(k), b.get(k))) : a === b || (a == null && b == null);
  const cmp = (a, b, op) => { if (isNum(a) && isNum(b)) return num(a) - num(b); if (typeof a === 'string' && typeof b === 'string') return a < b ? -1 : a > b ? 1 : 0; const p = a instanceof Tup && b instanceof Tup ? [a.a, b.a] : Array.isArray(a) && Array.isArray(b) ? [a, b] : null; if (p) { for (let i = 0; i < Math.min(p[0].length, p[1].length); i++) if (!eq(p[0][i], p[1][i])) return cmp(p[0][i], p[1][i], op); return p[0].length - p[1].length; } err('TypeError', `'${op}' not supported between instances of '${tname(a)}' and '${tname(b)}'`); };
  const iter = (v) => Array.isArray(v) ? v : v instanceof Tup ? v.a : v instanceof Dict ? v.keys() : v instanceof PSet ? v.d.keys() : typeof v === 'string' ? [...v] : err('TypeError', `'${tname(v)}' object is not iterable`);
  const fromJS = (v) => Array.isArray(v) ? v.map(fromJS) : v && typeof v === 'object' ? Object.entries(v).reduce((d, [k, x]) => (d.set(k, fromJS(x)), d), new Dict()) : v === undefined ? null : typeof v === 'number' && !Number.isInteger(v) ? new Flt(v) : v;

  /* —— 切词 —— */
  const OPS = ['**=', '//=', '**', '//', '==', '!=', '<=', '>=', '+=', '-=', '*=', '/=', '%=', '->', '+', '-', '*', '/', '%', '<', '>', '=', '(', ')', '[', ']', '{', '}', ',', ':', '.', ';', '@'];
  const KW = new Set('and or not in is if elif else for while break continue pass def return import from as try except finally lambda True False None del global with class raise assert yield await async'.split(' '));
  const synt = (line, m) => { const e = new PyErr('SyntaxError', m); e.line = line; throw e; };
  function lex(src) {
    const out = [], ind = [0]; let depth = 0; const lines = src.replace(/\r/g, '').replace(/\t/g, '    ').split('\n');
    for (let ln = 1; ln <= lines.length; ln++) {
      const L = lines[ln - 1]; let i = 0;
      if (!depth) {
        if (!L.trim() || L.trim()[0] === '#') continue;
        while (L[i] === ' ') i++;
        if (i > ind[ind.length - 1]) { ind.push(i); out.push({ t: 'indent', line: ln }); }
        while (i < ind[ind.length - 1]) { ind.pop(); out.push({ t: 'dedent', line: ln }); }
        if (i !== ind[ind.length - 1]) { const e = new PyErr('IndentationError', 'unindent does not match any outer indentation level'); e.line = ln; throw e; }
      }
      while (i < L.length) {
        const c = L[i];
        if (c === ' ' || c === '\u3000') { i++; continue; }
        if (c === '#') break;
        let m;
        if ((m = /^[fF]?(['"])/.exec(L.slice(i)))) {
          const f = m[0].length > 1, q = m[1]; let j = i + m[0].length, s = '';
          while (j < L.length && L[j] !== q) { if (L[j] === '\\') { const n = L[j + 1]; s += n === 'n' ? '\n' : n === 't' ? '\t' : n; j += 2; } else s += L[j++]; }
          if (j >= L.length) synt(ln, `unterminated string literal (detected at line ${ln})`);
          out.push({ t: f ? 'fstr' : 'str', v: s, line: ln }); i = j + 1; continue;
        }
        if ((m = /^(\d[\d_]*\.\d*|\.\d+|\d[\d_]*)([eE][+-]?\d+)?/.exec(L.slice(i)))) { const s = m[0].replace(/_/g, ''); out.push({ t: 'num', v: /[.eE]/.test(s) ? new Flt(+s) : +s, line: ln }); i += m[0].length; continue; }
        if ((m = /^[A-Za-z_\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff]*/.exec(L.slice(i)))) { out.push({ t: KW.has(m[0]) ? 'kw' : 'name', v: m[0], line: ln }); i += m[0].length; continue; }
        const op = OPS.find((o) => L.startsWith(o, i)) || (L.startsWith('!=', i) ? '!=' : null);
        if (!op) synt(ln, `invalid character '${c}' (U+${c.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')})`);
        if ('([{'.includes(op)) depth++; if (')]}'.includes(op)) depth = Math.max(0, depth - 1);
        out.push({ t: 'op', v: op, line: ln }); i += op.length;
      }
      if (!depth) out.push({ t: 'nl', line: ln });
    }
    while (ind.length > 1) { ind.pop(); out.push({ t: 'dedent', line: lines.length }); }
    out.push({ t: 'eof', line: lines.length }); return out;
  }

  /* —— 语法树 —— */
  function parse(src) {
    const T = lex(src); let p = 0;
    const pk = () => T[p], is = (v, t) => T[p].v === v && T[p].t !== 'str' && T[p].t !== 'fstr' && T[p].t !== 'num' && (!t || T[p].t === t), nx = () => T[p++];
    const opt = (v) => is(v) ? (p++, true) : false;
    const need = (v) => { if (!is(v)) synt(T[p].t === 'nl' || T[p].t === 'eof' ? T[Math.max(p - 1, 0)].line : T[p].line, v === ':' ? "expected ':'" : 'invalid syntax'); return nx(); };
    const N = (k, o, line = T[p] ? T[p].line : 0) => ({ k, line, ...o });
    function block() {
      need(':');
      if (pk().t !== 'nl') return simple();
      const at = nx().line; if (pk().t !== 'indent') { const e = new PyErr('IndentationError', 'expected an indented block'); e.line = pk().t === 'eof' ? at : pk().line; throw e; }
      nx(); const b = []; while (pk().t !== 'dedent' && pk().t !== 'eof') b.push(...stmt()); if (pk().t === 'dedent') nx(); return b;
    }
    function simple() { const r = [small()]; while (opt(';')) if (pk().t !== 'nl') r.push(small()); if (pk().t !== 'nl' && pk().t !== 'eof') synt(pk().line, 'invalid syntax'); if (pk().t === 'nl') nx(); return r; }
    function small() {
      const line = pk().line;
      if (opt('pass')) return N('pass', {}, line); if (opt('break')) return N('break', {}, line); if (opt('continue')) return N('continue', {}, line);
      if (opt('return')) return N('return', { v: pk().t === 'nl' ? null : exprs() }, line);
      if (is('import') || is('from')) { const from = nx().v === 'from', a = [nx().v]; while (opt('.')) a.push(nx().v); while (pk().t !== 'nl' && pk().t !== 'eof') nx(); return N('import', { mod: a.join('.'), from }, line); }
      if (['class', 'with', 'global', 'del', 'raise', 'assert', 'yield', 'async'].some((w) => is(w))) synt(line, `这个小解释器不认识 ${pk().v}`);
      const e = exprs();
      for (const o of ['+=', '-=', '*=', '/=', '//=', '%=', '**=']) if (opt(o)) return N('aug', { target: e, op: o.slice(0, -1), v: exprs() }, line);
      if (is('=')) { const ts = [e]; let v; while (opt('=')) { v = exprs(); ts.push(v); } ts.pop(); ts.forEach((t) => { if (!['name', 'sub', 'tuple', 'list'].includes(t.k)) synt(line, `cannot assign to ${t.k === 'call' ? 'function call' : 'expression'} here. Maybe you meant '==' instead of '='?`); }); return N('assign', { ts, v }, line); }
      return N('expr', { v: e }, line);
    }
    function stmt() {
      const line = pk().line;
      if (pk().t === 'indent') { const e = new PyErr('IndentationError', 'unexpected indent'); e.line = line; throw e; }
      if (opt('if')) { const c = expr(), b = block(), els = tail(); return [N('if', { c, b, els }, line)]; }
      if (opt('for')) { const t = targets(); need('in'); const it = exprs(), b = block(); return [N('for', { t, it, b, els: is('else') ? (nx(), block()) : null }, line)]; }
      if (opt('while')) { const c = expr(); return [N('while', { c, b: block() }, line)]; }
      if (opt('def')) { const name = nx().v, ps = []; need('('); while (!is(')')) { const n = nx().v; ps.push([n, opt('=') ? expr() : null]); if (!opt(',')) break; } need(')'); return [N('def', { name, ps, b: block() }, line)]; }
      if (opt('try')) { const b = block(), hs = []; while (is('except')) { const l = nx().line; let ty = null, as = null; if (!is(':')) { ty = expr(); if (opt('as')) as = nx().v; } hs.push({ ty, as, b: block(), line: l }); } const fin = opt('finally') ? block() : null; if (!hs.length && !fin) synt(line, "expected 'except' or 'finally' block"); return [N('try', { b, hs, fin }, line)]; }
      return simple();
    }
    function tail() { const line = pk().line; if (opt('elif')) { const c = expr(), b = block(); return [N('if', { c, b, els: tail() }, line)]; } if (opt('else')) return block(); return null; }
    function targets() { const a = [post()]; while (opt(',')) a.push(post()); return a.length > 1 ? N('tuple', { a }) : a[0]; }
    function exprs() { const line = pk().line, e = expr(); if (!is(',')) return e; const a = [e]; while (opt(',')) { if (['nl', 'eof'].includes(pk().t) || is('=') || is(')')) break; a.push(expr()); } return N('tuple', { a }, line); }
    function expr() {
      if (is('lambda')) { const line = nx().line, ps = []; while (!is(':')) { ps.push([nx().v, null]); if (!opt(',')) break; } need(':'); return N('lambda', { ps, v: expr() }, line); }
      const a = or(); if (is('if')) { const line = nx().line, c = or(); need('else'); return N('tern', { a, c, b: expr() }, line); } return a;
    }
    function or() { let a = and(); while (is('or')) { const line = nx().line; a = N('or', { a, b: and() }, line); } return a; }
    function and() { let a = not(); while (is('and')) { const line = nx().line; a = N('and', { a, b: not() }, line); } return a; }
    function not() { if (is('not')) { const line = nx().line; return N('not', { a: not() }, line); } return comp(); }
    function comp() {
      const a = arith(), ops = [];
      for (;;) { let o = null; for (const x of ['==', '!=', '<=', '>=', '<', '>', 'in']) if (is(x)) { o = x; nx(); break; } if (!o && is('is')) { nx(); o = opt('not') ? 'is not' : 'is'; } if (!o && is('not') && T[p + 1].v === 'in') { p += 2; o = 'not in'; } if (!o) break; ops.push([o, arith()]); }
      return ops.length ? N('cmp', { a, ops }, a.line) : a;
    }
    function arith() { let a = term(); while (is('+') || is('-')) { const o = nx(); a = N('bin', { op: o.v, a, b: term() }, o.line); } return a; }
    function term() { let a = unary(); while (is('*') || is('/') || is('//') || is('%')) { const o = nx(); a = N('bin', { op: o.v, a, b: unary() }, o.line); } return a; }
    function unary() { if (is('-') || is('+')) { const o = nx(); return N('neg', { op: o.v, a: unary() }, o.line); } const a = post(); if (is('**')) { const o = nx(); return N('bin', { op: '**', a, b: unary() }, o.line); } return a; }
    function post() {
      opt('await'); let a = atom();
      for (;;) {
        if (is('(')) { const line = nx().line, args = [], kw = []; while (!is(')')) { if (pk().t === 'name' && T[p + 1].v === '=' && T[p + 1].t === 'op') { const n = nx().v; nx(); kw.push([n, expr()]); } else { const star = opt('*'), e = expr(); if (is('for')) args.push(comps('gen', e)); else args.push(star ? N('star', { v: e }, line) : e); } if (!opt(',')) break; } if (!is(')')) synt(pk().t === 'nl' || pk().t === 'eof' ? line : pk().line, pk().t === 'eof' ? "'(' was never closed" : 'invalid syntax. Perhaps you forgot a comma?'); nx(); a = N('call', { f: a, args, kw }, line); }
        else if (is('[')) { const line = nx().line; let s = null; const lo = is(':') ? null : exprs(); if (opt(':')) { s = { lo, hi: is(']') || is(':') ? null : expr(), st: opt(':') && !is(']') ? expr() : null }; } need(']'); a = s ? N('slice', { a, ...s }, line) : N('sub', { a, i: lo }, line); }
        else if (is('.')) { nx(); const n = nx(); a = N('attr', { a, n: n.v }, n.line); }
        else return a;
      }
    }
    function comps(kind, v, k) { const line = pk().line, cl = []; while (opt('for')) { const t = targets(); need('in'); const it = or(), ifs = []; while (opt('if')) ifs.push(or()); cl.push({ t, it, ifs }); } return N(kind, { v, key: k, cl }, line); }
    function atom() {
      const t = nx(), line = t.line;
      if (t.t === 'num') return N('const', { v: t.v }, line);
      if (t.t === 'str' || t.t === 'fstr') { const parts = [t]; while (pk().t === 'str' || pk().t === 'fstr') parts.push(nx()); return parts.length === 1 && t.t === 'str' ? N('const', { v: t.v }, line) : N('fstr', { parts: parts.flatMap((x) => x.t === 'str' ? [x.v] : fparts(x.v, line)) }, line); }
      if (t.t === 'name') return N('name', { n: t.v }, line);
      if (t.t === 'kw' && ['True', 'False', 'None'].includes(t.v)) return N('const', { v: t.v === 'True' ? true : t.v === 'False' ? false : null }, line);
      if (t.v === '(' && t.t === 'op') { if (opt(')')) return N('tuple', { a: [] }, line); const e = expr(); if (is('for')) { const g = comps('gen', e); need(')'); return g; } if (is(',')) { const a = [e]; while (opt(',')) { if (is(')')) break; a.push(expr()); } need(')'); return N('tuple', { a }, line); } need(')'); return e; }
      if (t.v === '[' && t.t === 'op') { if (opt(']')) return N('list', { a: [] }, line); const e = expr(); if (is('for')) { const g = comps('listc', e); need(']'); return g; } const a = [e]; while (opt(',')) { if (is(']')) break; a.push(expr()); } need(']'); return N('list', { a }, line); }
      if (t.v === '{' && t.t === 'op') { if (opt('}')) return N('dict', { a: [] }, line); const k = expr(); if (!opt(':')) { if (is('for')) { const g = comps('setc', k); need('}'); return g; } const a = [k]; while (opt(',')) { if (is('}')) break; a.push(expr()); } need('}'); return N('set', { a }, line); } const v = expr(); if (is('for')) { const g = comps('dictc', v, k); need('}'); return g; } const a = [[k, v]]; while (opt(',')) { if (is('}')) break; const k2 = expr(); need(':'); a.push([k2, expr()]); } need('}'); return N('dict', { a }, line); }
      synt(t.t === 'nl' || t.t === 'eof' ? (T[p - 2] || t).line : line, 'invalid syntax');
    }
    function fparts(s, line) {
      const out = []; let i = 0, b = '';
      while (i < s.length) {
        if (s[i] === '{' && s[i + 1] === '{') { b += '{'; i += 2; continue; } if (s[i] === '}' && s[i + 1] === '}') { b += '}'; i += 2; continue; }
        if (s[i] === '{') { if (b) out.push(b); b = ''; let d = 1, j = i + 1, spec = -1; while (j < s.length && d) { if ('([{'.includes(s[j])) d++; else if (')]}'.includes(s[j])) d--; else if (s[j] === ':' && d === 1 && spec < 0) spec = j; if (d) j++; } if (d) synt(line, "f-string: expecting '}'"); const e = s.slice(i + 1, spec < 0 ? j : spec), sub = parse(e.trim()); sub.forEach((x) => relabel(x, line)); if (!sub.length || sub[0].k !== 'expr') synt(line, 'f-string: valid expression required before \'}\''); out.push({ e: sub[0].v, spec: spec < 0 ? '' : s.slice(spec + 1, j) }); i = j + 1; continue; }
        b += s[i++];
      }
      if (b) out.push(b); return out;
    }
    const prog = []; while (pk().t !== 'eof') { if (pk().t === 'nl') { nx(); continue; } prog.push(...stmt()); } return prog;
  }
  function relabel(n, line) { if (!n || typeof n !== 'object') return; if ('line' in n) n.line = line; for (const k in n) if (k !== 'line') relabel(n[k], line); }

  /* —— 运算 —— */
  const flt = (a, b, x) => a instanceof Flt || b instanceof Flt ? new Flt(x) : x;
  function bin(op, a, b) {
    if (isNum(a) && isNum(b)) {
      const x = num(a), y = num(b);
      if (op === '+') return flt(a, b, x + y); if (op === '-') return flt(a, b, x - y); if (op === '*') return flt(a, b, x * y);
      if (op === '**') return y < 0 ? new Flt(x ** y) : flt(a, b, x ** y);
      if (y === 0) err('ZeroDivisionError', op === '/' ? (a instanceof Flt || b instanceof Flt ? 'division by zero' : 'division by zero') : op === '%' ? 'division by zero' : 'division by zero');
      if (op === '/') return new Flt(x / y); if (op === '//') return flt(a, b, Math.floor(x / y)); return flt(a, b, x - y * Math.floor(x / y));
    }
    if (op === '+') { if (typeof a === 'string' && typeof b === 'string') return a + b; if (Array.isArray(a) && Array.isArray(b)) return a.concat(b); if (a instanceof Tup && b instanceof Tup) return new Tup(a.a.concat(b.a)); if (typeof a === 'string') err('TypeError', `can only concatenate str (not "${tname(b)}") to str`); if (Array.isArray(a)) err('TypeError', `can only concatenate list (not "${tname(b)}") to list`); }
    if (op === '*') { const [s, n] = typeof b === 'number' ? [a, b] : [b, a]; if (typeof n === 'number' && typeof s === 'string') return s.repeat(Math.max(n, 0)); if (typeof n === 'number' && Array.isArray(s)) return Array.from({ length: Math.max(n, 0) }, () => s).flat(); }
    err('TypeError', `unsupported operand type(s) for ${op === '**' ? '** or pow()' : op}: '${tname(a)}' and '${tname(b)}'`);
  }
  function fmtSpec(v, spec) {
    if (!spec) return str(v);
    const m = /^(.?[<>^])?([+])?(0)?(\d+)?(,)?(?:\.(\d+))?([dfs%])?$/.exec(spec); if (!m) err('ValueError', `Invalid format specifier '${spec}' for object of type '${tname(v)}'`);
    let [, al, sg, zero, w, com, pr, ty] = m, s;
    if (typeof v === 'string') { if (ty && ty !== 's') err('ValueError', `Unknown format code '${ty}' for object of type 'str'`); s = pr ? v.slice(0, +pr) : v; }
    else if (isNum(v)) { if (ty === 'd' && v instanceof Flt) err('ValueError', "Unknown format code 'd' for object of type 'float'"); let x = num(v); if (ty === '%') x *= 100; s = ty === 'f' || ty === '%' ? x.toFixed(pr === undefined ? 6 : +pr) : v instanceof Flt && pr === undefined ? fltStr(x) : pr !== undefined ? x.toFixed(+pr) : String(x); if (com) { const q = s.split('.'); q[0] = q[0].replace(/\B(?=(\d{3})+(?!\d))/g, ','); s = q.join('.'); } if (sg && x >= 0) s = '+' + s; if (ty === '%') s += '%'; }
    else err('TypeError', `unsupported format string passed to ${tname(v)}.__format__`);
    if (w) { const d = Math.max(0, +w - [...s].length), a = al ? al.slice(-1) : isNum(v) ? '>' : '<', f = al && al.length > 1 ? al[0] : zero ? '0' : ' '; s = a === '<' ? s + f.repeat(d) : a === '>' ? f.repeat(d) + s : f.repeat(d >> 1) + s + f.repeat(d - (d >> 1)); }
    return s;
  }
  const norm = (i, n) => (i < 0 ? i + n : i);
  function sub(a, i) {
    if (a instanceof Dict) { if (!a.has(i)) err('KeyError', repr(i), i); return a.get(i); }
    const seq = a instanceof Tup ? a.a : a;
    if (Array.isArray(seq) || typeof seq === 'string') { const t = tname(a); if (typeof i !== 'number') err('TypeError', t === 'str' ? `string indices must be integers, not '${tname(i)}'` : `${t} indices must be integers or slices, not ${tname(i)}`); const cs = typeof seq === 'string' ? [...seq] : seq, j = norm(i, cs.length); if (j < 0 || j >= cs.length) err('IndexError', `${t === 'str' ? 'string' : t} index out of range`); return cs[j]; }
    err('TypeError', `'${tname(a)}' object is not subscriptable`);
  }

  /* —— 内置函数与方法（会回调用户函数的写成生成器） —— */
  const B = {
    print: (a, k, S) => { S.out.push(a.map(str).join('sep' in k ? str(k.sep) : ' ') + ('end' in k ? str(k.end) : '\n')); return null; },
    len: ([v]) => typeof v === 'string' ? [...v].length : Array.isArray(v) ? v.length : v instanceof Tup ? v.a.length : v instanceof Dict ? v.size : v instanceof PSet ? v.d.size : err('TypeError', `object of type '${tname(v)}' has no len()`),
    sum: ([v, s = 0]) => iter(v).reduce((x, y) => bin('+', x, y), s),
    abs: ([v]) => isNum(v) ? (v instanceof Flt ? new Flt(Math.abs(v.v)) : Math.abs(num(v))) : err('TypeError', `bad operand type for abs(): '${tname(v)}'`),
    round: ([v, n]) => { if (!isNum(v)) err('TypeError', `type ${tname(v)} doesn't define __round__ method`); const d = n == null ? 0 : n, m = 10 ** d; let x = num(v) * m, r = Math.round(x); if (Math.abs(x - Math.trunc(x)) === .5) r = 2 * Math.round(x / 2); r /= m; return n == null ? r : v instanceof Flt ? new Flt(r) : r; },
    int: ([v = 0]) => { if (isNum(v)) return Math.trunc(num(v)); if (typeof v !== 'string') err('TypeError', `int() argument must be a string, a bytes-like object or a real number, not '${tname(v)}'`); if (!/^\s*[+-]?\d[\d_]*\s*$/.test(v)) err('ValueError', `invalid literal for int() with base 10: ${repr(v)}`); return parseInt(v.replace(/_/g, ''), 10); },
    float: ([v = 0]) => { if (isNum(v)) return new Flt(num(v)); if (typeof v !== 'string') err('TypeError', `float() argument must be a string or a real number, not '${tname(v)}'`); if (!/^\s*[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?\s*$/i.test(v)) err('ValueError', `could not convert string to float: ${repr(v)}`); return new Flt(parseFloat(v)); },
    str: ([v = '']) => str(v), repr: ([v]) => repr(v), bool: ([v = false]) => truthy(v),
    list: ([v = []]) => [...iter(v)], tuple: ([v = []]) => new Tup([...iter(v)]), set: ([v = []]) => new PSet(iter(v)),
    dict: ([v], k) => { const d = new Dict(); if (v instanceof Dict) v.items().forEach((t) => d.set(t.a[0], t.a[1])); else if (v) iter(v).forEach((t) => { const p = iter(t); d.set(p[0], p[1]); }); for (const n in k) d.set(n, k[n]); return d; },
    range: (a) => { const [s, e, st] = a.length === 1 ? [0, a[0], 1] : [a[0], a[1], a[2] ?? 1], r = []; if ([s, e, st].some((x) => typeof x !== 'number')) err('TypeError', `'${tname([s, e, st].find((x) => typeof x !== 'number'))}' object cannot be interpreted as an integer`); for (let i = s; st > 0 ? i < e : i > e; i += st) { r.push(i); if (r.length > 1e6) err('MemoryError', 'range 太长'); } return r; },
    enumerate: ([v, s = 0], k) => iter(v).map((x, i) => new Tup([i + ('start' in k ? k.start : s), x])),
    zip: (a) => { const xs = a.map(iter), n = Math.min(...xs.map((x) => x.length)); return Array.from({ length: a.length ? n : 0 }, (_, i) => new Tup(xs.map((x) => x[i]))); },
    any: ([v]) => iter(v).some(truthy), all: ([v]) => iter(v).every(truthy),
    isinstance: ([v, t]) => (t instanceof Tup ? t.a : [t]).some((f) => { const n = tname(v), w = f && f.name; return n === w || (w === 'int' && n === 'bool'); }),
    sorted: function* ([v], k, S) { return yield* sortBy([...iter(v)], k, S); },
    min: function* (a, k, S) { return yield* pick(a, k, S, 'min', -1); }, max: function* (a, k, S) { return yield* pick(a, k, S, 'max', 1); },
  };
  function* sortBy(xs, k, S) { const ks = []; for (const x of xs) ks.push(k.key ? yield* callFn(k.key, [x], {}, S) : x); const idx = xs.map((_, i) => i); const rev = truthy(k.reverse ?? false) ? -1 : 1; idx.sort((i, j) => rev * cmp(ks[i], ks[j], '<') || i - j); return idx.map((i) => xs[i]); }
  function* pick(a, k, S, name, sg) { const xs = a.length === 1 ? iter(a[0]) : a; if (!xs.length) { if ('default' in k) return k.default; err('ValueError', `${name}() iterable argument is empty`); } let best = xs[0], bk = k.key ? yield* callFn(k.key, [best], {}, S) : best; for (const x of xs.slice(1)) { const xk = k.key ? yield* callFn(k.key, [x], {}, S) : x; if (sg * cmp(xk, bk, sg > 0 ? '>' : '<') > 0) { best = x; bk = xk; } } return best; }
  const M = {
    str: { replace: (s, [a, b]) => s.split(a).join(b), split: (s, [d]) => d == null ? s.split(/\s+/).filter(Boolean) : s.split(d), strip: (s) => s.trim(), upper: (s) => s.toUpperCase(), lower: (s) => s.toLowerCase(), startswith: (s, [a]) => s.startsWith(a), endswith: (s, [a]) => s.endsWith(a), isdigit: (s) => /^\d+$/.test(s), count: (s, [a]) => s.split(a).length - 1, find: (s, [a]) => s.indexOf(a), splitlines: (s) => s.replace(/\n$/, '').split('\n'), join: (s, [v]) => iter(v).map((x, i) => typeof x === 'string' ? x : err('TypeError', `sequence item ${i}: expected str instance, ${tname(x)} found`)).join(s) },
    list: { append: (l, [x]) => (l.push(x), null), extend: (l, [x]) => (l.push(...iter(x)), null), insert: (l, [i, x]) => (l.splice(i, 0, x), null), pop: (l, [i = -1]) => { if (!l.length) err('IndexError', 'pop from empty list'); return l.splice(norm(i, l.length), 1)[0]; }, index: (l, [x]) => { const i = l.findIndex((y) => eq(x, y)); if (i < 0) err('ValueError', 'list.index(x): x not in list'); return i; }, count: (l, [x]) => l.filter((y) => eq(x, y)).length, sort: function* (l, a, k, S) { const r = yield* sortBy([...l], k, S); l.splice(0, l.length, ...r); return null; } },
    dict: { items: (d) => d.items(), keys: (d) => d.keys(), values: (d) => d.vals(), get: (d, [k, v = null]) => d.has(k) ? d.get(k) : v, pop: (d, [k, v]) => { if (!d.has(k)) { if (v !== undefined) return v; err('KeyError', repr(k), k); } const r = d.get(k); d.del(k); return r; }, update: (d, [e]) => (e.items().forEach((t) => d.set(t.a[0], t.a[1])), null), setdefault: (d, [k, v = null]) => { if (!d.has(k)) d.set(k, v); return d.get(k); } },
    set: { add: (s, [x]) => (s.d.set(x, true), null) }, tuple: {},
  };
  const EXC = ['Exception', 'KeyError', 'TypeError', 'ValueError', 'IndexError', 'NameError', 'AttributeError', 'ZeroDivisionError'];
  function* callFn(f, args, kw, S) {
    if (!(f instanceof Fn)) err('TypeError', `'${tname(f)}' object is not callable`);
    const r = f.call(args, kw, S); return r && typeof r === 'object' && typeof r.next === 'function' ? yield* r : r;
  }

  /* —— 执行 —— */
  const look = (S, n) => { for (let e = S.env; e; e = e.up) if (e.v.has(n)) return e.v.get(n); err('NameError', `name '${n}' is not defined`); };
  function* assign(S, t, v) {
    if (t.k === 'name') { S.env.v.set(t.n, v); return; }
    if (t.k === 'tuple' || t.k === 'list') { const xs = iter(v); if (xs.length < t.a.length) err('ValueError', `not enough values to unpack (expected ${t.a.length}, got ${xs.length})`); if (xs.length > t.a.length) err('ValueError', `too many values to unpack (expected ${t.a.length}, got ${xs.length})`); for (let i = 0; i < t.a.length; i++) yield* assign(S, t.a[i], xs[i]); return; }
    const o = yield* ev(S, t.a), i = yield* ev(S, t.i); if (o instanceof Dict) o.set(i, v); else if (Array.isArray(o)) { const j = norm(i, o.length); if (j < 0 || j >= o.length) err('IndexError', 'list assignment index out of range'); o[j] = v; } else err('TypeError', `'${tname(o)}' object does not support item assignment`);
  }
  function* ev(S, n) {
    if (++S.steps > S.limit) { S.line = n.line || S.line; err('TimeoutError', `已经跑了 ${S.limit.toLocaleString('en-US')} 步还没结束，被外面强行停下`); }
    switch (n.k) {
      case 'const': return n.v;
      case 'name': S.line = n.line; return look(S, n.n);
      case 'fstr': { let s = ''; for (const q of n.parts) s += typeof q === 'string' ? q : fmtSpec(yield* ev(S, q.e), q.spec); return s; }
      case 'tuple': case 'list': case 'set': { const a = []; for (const x of n.a) a.push(yield* ev(S, x)); return n.k === 'list' ? a : n.k === 'set' ? new PSet(a) : new Tup(a); }
      case 'dict': { const d = new Dict(); for (const [k, v] of n.a) { const kk = yield* ev(S, k); d.set(kk, yield* ev(S, v)); } return d; }
      case 'neg': { const a = yield* ev(S, n.a); if (!isNum(a)) err('TypeError', `bad operand type for unary ${n.op}: '${tname(a)}'`); const x = n.op === '-' ? -num(a) : num(a); return a instanceof Flt ? new Flt(x) : x; }
      case 'bin': { const a = yield* ev(S, n.a), b = yield* ev(S, n.b); S.line = n.line; return bin(n.op, a, b); }
      case 'and': { const a = yield* ev(S, n.a); return truthy(a) ? yield* ev(S, n.b) : a; }
      case 'or': { const a = yield* ev(S, n.a); return truthy(a) ? a : yield* ev(S, n.b); }
      case 'not': return !truthy(yield* ev(S, n.a));
      case 'tern': return truthy(yield* ev(S, n.c)) ? yield* ev(S, n.a) : yield* ev(S, n.b);
      case 'cmp': {
        let a = yield* ev(S, n.a);
        for (const [o, e] of n.ops) {
          const b = yield* ev(S, e); let r;
          if (o === '==') r = eq(a, b); else if (o === '!=') r = !eq(a, b); else if (o === 'is') r = a === b || (a == null && b == null); else if (o === 'is not') r = !(a === b || (a == null && b == null));
          else if (o === 'in' || o === 'not in') { if (typeof b === 'string') { if (typeof a !== 'string') err('TypeError', `'in <string>' requires string as left operand, not ${tname(a)}`); r = b.includes(a); } else if (b instanceof Dict) r = b.has(a); else if (b instanceof PSet) r = b.d.has(a); else if (isNum(b) || b == null || b instanceof Fn) err('TypeError', `argument of type '${tname(b)}' is not a container or iterable`); else r = iter(b).some((x) => eq(x, a)); if (o === 'not in') r = !r; }
          else { const c = cmp(a, b, o); r = o === '<' ? c < 0 : o === '>' ? c > 0 : o === '<=' ? c <= 0 : c >= 0; }
          if (!r) return false; a = b;
        } return true;
      }
      case 'sub': { const a = yield* ev(S, n.a), i = yield* ev(S, n.i); S.line = n.line; return sub(a, i); }
      case 'slice': { const a = yield* ev(S, n.a), g = []; for (const e of [n.lo, n.hi, n.st]) g.push(e ? yield* ev(S, e) : null); const seq = a instanceof Tup ? a.a : a; if (!Array.isArray(seq) && typeof seq !== 'string') err(a instanceof Dict ? 'KeyError' : 'TypeError', a instanceof Dict ? 'slice' : `'${tname(a)}' object is not subscriptable`, 'slice'); const cs = [...seq], L = cs.length, st = g[2] ?? 1, cl = (v, lo, hi) => Math.min(Math.max(norm(v, L), lo), hi), r = []; if (st > 0) for (let i = g[0] == null ? 0 : cl(g[0], 0, L), e = g[1] == null ? L : cl(g[1], 0, L); i < e; i += st) r.push(cs[i]); else for (let i = g[0] == null ? L - 1 : cl(g[0], -1, L - 1), e = g[1] == null ? -1 : cl(g[1], -1, L - 1); i > e; i += st) r.push(cs[i]); return typeof seq === 'string' ? r.join('') : a instanceof Tup ? new Tup(r) : r; }
      case 'attr': { const a = yield* ev(S, n.a), t = tname(a), m = M[t] && Object.hasOwn(M[t], n.n) ? M[t][n.n] : null; if (!m) err('AttributeError', `'${t}' object has no attribute '${n.n}'`); return new Fn(n.n, (ar, kw, s) => m(a, ar, kw, s)); }
      case 'lambda': return mkFn(S, '<lambda>', n.ps, null, n.v);
      case 'call': {
        const f = yield* ev(S, n.f), args = [], kw = {};
        for (const x of n.args) if (x.k === 'star') args.push(...iter(yield* ev(S, x.v))); else args.push(yield* ev(S, x));
        for (const [k, x] of n.kw) kw[k] = yield* ev(S, x);
        if (f instanceof Fn && f.tool) { S.line = n.line; const ps = f.tool, pos = {}; if (args.length > ps.length) err('TypeError', `${f.name}() takes ${ps.length} positional argument${ps.length === 1 ? '' : 's'} but ${args.length} ${args.length === 1 ? 'was' : 'were'} given`); args.forEach((v, i) => (pos[ps[i]] = v)); for (const k in kw) { if (!ps.includes(k)) err('TypeError', `${f.name}() got an unexpected keyword argument '${k}'`); pos[k] = kw[k]; } const miss = ps.filter((q) => !(q in pos)); if (miss.length) err('TypeError', `${f.name}() missing ${miss.length} required positional argument${miss.length > 1 ? 's' : ''}: ${miss.map((q) => `'${q}'`).join(' and ')}`); const r = yield { type: 'tool', name: f.name, args: pos, line: n.line }; if (r instanceof PyErr) throw r; return fromJS(r); }
        S.line = n.line; return yield* callFn(f, args, kw, S);
      }
      case 'gen': case 'listc': case 'setc': case 'dictc': {
        const out = n.k === 'dictc' ? new Dict() : []; const sv = S.env; S.env = { v: new Map(), up: sv };
        try { yield* loopC(S, n, 0, out); } finally { S.env = sv; } return n.k === 'setc' ? new PSet(out) : out;
      }
    }
  }
  function* loopC(S, n, i, out) { if (i === n.cl.length) { if (n.k === 'dictc') { const k = yield* ev(S, n.key); out.set(k, yield* ev(S, n.v)); } else out.push(yield* ev(S, n.v)); return; } const c = n.cl[i]; for (const x of iter(yield* ev(S, c.it))) { yield* assign(S, c.t, x); let ok = true; for (const f of c.ifs) if (!truthy(yield* ev(S, f))) { ok = false; break; } if (ok) yield* loopC(S, n, i + 1, out); } }
  function mkFn(S, name, ps, body, ex) {
    const up = S.env, f = new Fn(name, function* (args, kw, S2) {
      const v = new Map(), need = ps.filter((q) => !q[1]).length;
      if (args.length > ps.length) err('TypeError', `${name}() takes ${ps.length} positional argument${ps.length === 1 ? '' : 's'} but ${args.length} ${args.length === 1 ? 'was' : 'were'} given`);
      const miss = []; for (let i = 0; i < ps.length; i++) { if (i < args.length) v.set(ps[i][0], args[i]); else if (ps[i][0] in kw) v.set(ps[i][0], kw[ps[i][0]]); else if (ps[i][1]) v.set(ps[i][0], yield* ev(S2, ps[i][1])); else miss.push(ps[i][0]); }
      if (miss.length) err('TypeError', `${name}() missing ${miss.length} required positional argument${miss.length > 1 ? 's' : ''}: ${miss.map((q) => `'${q}'`).join(' and ')}`); void need;
      const sv = S2.env, fr = S2.frame; S2.env = { v, up }; if (body) S2.frame = name; if (++S2.depth > 200) err('RecursionError', 'maximum recursion depth exceeded');
      const r = ex ? yield* ev(S2, ex) : yield* run(S2, body); S2.env = sv; S2.frame = fr; S2.depth--; return r instanceof Ret ? r.v : ex ? r : null;
    }); f.user = true; return f;
  }
  function* run(S, body) {
    for (const s of body) {
      S.line = s.line; if (S.trace) yield { type: 'line', line: s.line };
      const r = yield* one(S, s); if (r) return r;
    } return null;
  }
  function* one(S, s) {
    switch (s.k) {
      case 'pass': case 'break': case 'continue': S.steps++; return s.k === 'break' ? new Brk() : s.k === 'continue' ? new Cont() : null;
      case 'expr': yield* ev(S, s.v); return null;
      case 'assign': { const v = yield* ev(S, s.v); for (const t of s.ts) yield* assign(S, t, v); return null; }
      case 'aug': { const a = yield* ev(S, s.target); yield* assign(S, s.target, bin(s.op, a, yield* ev(S, s.v))); return null; }
      case 'return': return new Ret(s.v ? yield* ev(S, s.v) : null);
      case 'if': return truthy(yield* ev(S, s.c)) ? yield* run(S, s.b) : s.els ? yield* run(S, s.els) : null;
      case 'while': for (;;) { S.line = s.line; if (!truthy(yield* ev(S, s.c))) return null; const r = yield* run(S, s.b); if (r instanceof Brk) return null; if (r instanceof Ret) return r; }
      case 'for': { const xs = iter(yield* ev(S, s.it)); for (let i = 0; i < xs.length; i++) { S.line = s.line; if (S.trace && i) yield { type: 'line', line: s.line }; yield* assign(S, s.t, xs[i]); const r = yield* run(S, s.b); if (r instanceof Brk) return null; if (r instanceof Ret) return r; } return s.els ? yield* run(S, s.els) : null; }
      case 'def': S.env.v.set(s.name, mkFn(S, s.name, s.ps, s.b)); return null;
      case 'import': err(S.mods.includes(s.mod) ? 'ImportError' : 'ModuleNotFoundError', `No module named '${s.mod}'`); break;
      case 'try': {
        const env = S.env, fr = S.frame, d = S.depth;
        try { const r = yield* run(S, s.b); if (s.fin) yield* run(S, s.fin); return r; } catch (e) {
          if (!(e instanceof PyErr) || e.type === 'TimeoutError') throw e; S.env = env; S.frame = fr; S.depth = d;
          for (const h of s.hs) { const names = h.ty ? (h.ty.k === 'tuple' ? h.ty.a : [h.ty]).map((x) => x.n) : ['Exception']; if (names.includes('Exception') || names.includes(e.type)) { if (h.as) S.env.v.set(h.as, e); const r = yield* run(S, h.b); if (s.fin) yield* run(S, s.fin); return r; } }
          if (s.fin) yield* run(S, s.fin); throw e;
        }
      }
    } return null;
  }

  /* 开一间「屋子」：tools = { 名字: [参数名…] }。返回一个生成器；yield 出 {type:'tool'|'line'}，
     结束时 return { out, error }：out 是 print 出来的全部文字，error 是报错（和真的 Python 一样的写法） */
  function* room(src, tools, { trace = false, limit = 400000, state } = {}) {
    const g = new Map(); const S = Object.assign(state || {}, { out: [], env: { v: g, up: null }, frame: '<module>', depth: 0, steps: 0, line: 0, trace, limit, mods: [] });
    const base = new Map(Object.entries(B).map(([k, f]) => [k, new Fn(k, f)])); EXC.forEach((n) => base.set(n, new Fn(n, () => null))); S.env.up = { v: base, up: null };
    for (const [n, ps] of Object.entries(tools)) g.set(n, new Fn(n, null, ps));
    S.vars = () => [...g].filter(([, v]) => !(v instanceof Fn));
    const done = (error) => ({ out: S.out.join('') + (error || ''), printed: S.out.join(''), error, steps: S.steps });
    let ast; try { ast = parse(src); } catch (e) { if (!(e instanceof PyErr)) throw e; return done(`  File "<string>", line ${e.line}\n${e.type}: ${e.msg}\n`); }
    try { yield* run(S, ast); return done(null); } catch (e) {
      if (e instanceof RangeError) e = new PyErr('RecursionError', 'maximum recursion depth exceeded');
      if (!(e instanceof PyErr)) throw e;
      return done(`Traceback (most recent call last):\n  File "<string>", line ${S.line}, in ${S.frame}\n${e.type}: ${e.type === 'KeyError' ? repr(e.arg) : e.msg}\n`);
    }
  }
  /* 一口气跑完：exec(name, args) 是外面真正执行工具的函数 */
  function runAll(src, tools, exec, opt = {}) { const g = room(src, tools, opt); let r = g.next(), calls = []; while (!r.done) { if (r.value.type === 'tool') { calls.push(r.value); let v; try { v = exec(r.value.name, r.value.args); } catch (e) { v = new PyErr('RuntimeError', e.message); } r = g.next(v); } else r = g.next(); } return { ...r.value, calls }; }
  return { room, runAll, repr, str, parse, PyErr, Dict, Tup, Flt, Fn };
})();
