/* 迷你 shell：在一个假的文件夹里真的执行命令。按 bash 的规则拆词、展开、接口、查 PATH、算退出码；
   报错文字照 macOS 自带程序的写法。verify.mjs 拿它和真的 bash 逐条对过。改这里，重跑 toy.py 就会抄进实验页。 */
const HOME = '/Users/your-name';
const BUILTIN = ['cd', 'pwd', 'echo', 'export', 'unset', 'type', 'true', 'false', 'printf', 'exit'];
const BINS = { '/bin': ['bash', 'cat', 'cp', 'echo', 'ls', 'mkdir', 'mv', 'pwd', 'rm'], '/usr/bin': ['curl', 'cut', 'env', 'false', 'grep', 'head', 'printenv', 'printf', 'python3', 'sort', 'tail', 'touch', 'true', 'uniq', 'wc', 'which'], '/usr/local/bin': ['python3'], '/usr/sbin': [], '/sbin': [] };
class ShellError extends Error { constructor(msg, code = 2) { super(msg); this.code = code; } }

/* ———— 文件夹 ———— */
function makeFS(files) {
  const fs = new Map([['/', { t: 'd', sys: 1 }]]);
  const dir = (p, sys) => { const parts = p.split('/').filter(Boolean); let q = ''; for (const x of parts) { q += '/' + x; if (!fs.has(q)) fs.set(q, { t: 'd', sys }); } };
  for (const d in BINS) { dir(d, 1); for (const b of BINS[d]) fs.set(d + '/' + b, { t: 'f', prog: b, ver: d === '/usr/local/bin' ? '3.13' : '3.9', s: '', sys: 1 }); }
  dir('/Users', 1); dir(HOME);
  dir(HOME + '/.local/bin'); fs.set(HOME + '/.local/bin/claude', { t: 'f', prog: 'claude', s: '' });
  for (const p in files) { const q = HOME + '/' + p; dir(q.slice(0, q.lastIndexOf('/'))); fs.set(q, { t: 'f', s: files[p] }); }
  return fs;
}
const cloneFS = (fs) => new Map([...fs].map(([k, v]) => [k, { ...v }]));
const bytes = (s) => new TextEncoder().encode(s).length;
const byCode = (a, b) => { const x = [...a], y = [...b]; for (let i = 0; i < Math.min(x.length, y.length); i++) if (x[i] !== y[i]) return x[i].codePointAt(0) - y[i].codePointAt(0); return x.length - y.length; };
function kids(fs, d) { const pre = d === '/' ? '/' : d + '/'; const out = []; for (const k of fs.keys()) if (k !== '/' && k.startsWith(pre) && !k.slice(pre.length).includes('/')) out.push(k.slice(pre.length)); return out.sort(byCode); }
function abs(p, cwd) { const parts = (p.startsWith('/') ? p : cwd + '/' + p).split('/'); const out = []; for (const x of parts) { if (!x || x === '.') continue; if (x === '..') out.pop(); else out.push(x); } return '/' + out.join('/'); }
const parent = (p) => p.slice(0, p.lastIndexOf('/')) || '/';
function diffFS(a, b) {
  const made = [], changed = [], gone = [];
  for (const [k, v] of b) { if (!a.has(k)) made.push(k); else if (v.t === 'f' && a.get(k).s !== v.s) changed.push(k); }
  for (const k of a.keys()) if (!b.has(k)) gone.push(k);
  return { made: made.sort(byCode), changed: changed.sort(byCode), gone: gone.sort(byCode) };
}

/* ———— 第一步：拆。返回 token：word / op / redir ———— */
function lex(line) {
  const out = []; const ch = [...line]; let w = null, i = 0;
  const open = (a) => { if (!w) w = { k: 'word', segs: [], a, quoted: false }; };
  const add = (s, q) => { const L = w.segs[w.segs.length - 1]; if (L && L.q === q) L.s += s; else w.segs.push({ s, q }); };
  const close = (b) => { if (w) { w.b = b; w.raw = ch.slice(w.a, b).join(''); out.push(w); w = null; } };
  while (i < ch.length) {
    const c = ch[i], n = ch[i + 1];
    if (/\s/.test(c)) { close(i); i++; continue; }
    if (c === '#' && !w) break;
    if (c === "'") { open(i); w.quoted = true; const j = ch.indexOf("'", i + 1); if (j < 0) throw new ShellError("单引号没有配对：真的 shell 会换一行等你把它补完"); add(ch.slice(i + 1, j).join(''), 1); i = j + 1; continue; }
    if (c === '"') {
      open(i); w.quoted = true; let j = i + 1, s = '';
      while (j < ch.length && ch[j] !== '"') { if (ch[j] === '\\' && '"\\$`'.includes(ch[j + 1])) { if (s) add(s, 2); s = ''; add(ch[j + 1], 1); j += 2; } else { if (ch[j] === '`' || (ch[j] === '$' && ch[j + 1] === '(')) throw new ShellError('这个页面不支持 $(…) 和反引号'); s += ch[j++]; } }
      if (j >= ch.length) throw new ShellError('双引号没有配对：真的 shell 会换一行等你把它补完');
      if (s) add(s, 2); i = j + 1; continue;
    }
    if (c === '\\') { open(i); w.quoted = true; if (n !== undefined) add(n, 1); i += 2; continue; }
    if (c === '`' || (c === '$' && n === '(')) throw new ShellError('这个页面不支持 $(…) 和反引号');
    if (c === '(' || c === ')') throw new ShellError('这个页面不支持括号');
    if (c === '|' || c === ';' || c === '&') {
      close(i); let v = c;
      if (c === '|' && n === '|') v = '||'; if (c === '&') { if (n === '&') v = '&&'; else throw new ShellError('这个页面不支持把命令放到后台（&）'); }
      out.push({ k: 'op', v, a: i, b: i + v.length }); i += v.length; continue;
    }
    if (c === '>' || c === '<') {
      let fd = c === '>' ? 1 : 0, a = i;
      if (w && !w.quoted && /^\d$/.test(ch.slice(w.a, i).join(''))) { fd = +ch[w.a]; a = w.a; w = null; } else close(i);
      let v = c; if (c === '>' && n === '>') v = '>>'; else if (c === '>' && n === '&') v = '>&'; else if (c === '<' && n === '<') throw new ShellError('这个页面不支持 <<');
      out.push({ k: 'redir', fd, v, a, b: i + v.length }); i += v.length; continue;
    }
    open(i); add(c, 0); i++;
  }
  close(ch.length); return out;
}
/* 把 token 排成：一串管道，管道之间用 && || ; 连着 */
function parse(line) {
  const t = lex(line), list = []; let pipe = [], cmd = { words: [], redirs: [], assigns: [] }, op = null;
  const bad = (x) => { throw new ShellError(`bash: syntax error near unexpected token \`${x}'`); };
  const empty = () => !cmd.words.length && !cmd.redirs.length && !cmd.assigns.length;
  for (let i = 0; i < t.length; i++) {
    const x = t[i];
    if (x.k === 'word') { if (!cmd.words.length && x.segs[0] && x.segs[0].q === 0 && /^[A-Za-z_]\w*=/.test(x.segs[0].s)) cmd.assigns.push(x); else cmd.words.push(x); }
    else if (x.k === 'redir') { const w = t[i + 1]; if (!w || w.k !== 'word') bad(w ? w.v : 'newline'); cmd.redirs.push({ ...x, word: w }); i++; }
    else {
      if (empty()) bad(x.v);
      pipe.push(cmd); cmd = { words: [], redirs: [], assigns: [] };
      if (x.v !== '|') { list.push({ op, pipe, a: 0 }); pipe = []; op = x.v; }
    }
  }
  if (!empty()) { pipe.push(cmd); list.push({ op, pipe }); }
  else if (pipe.length || op === '&&' || op === '||') throw new ShellError('命令没写完：真的 shell 会换一行等你接着写');
  return list;
}

/* ———— 第二步：换。~、$名字、通配符 ———— */
function pieces(segs, sh, note) {
  const out = [];
  segs.forEach((g) => {
    if (g.q === 1) { out.push({ s: g.s, lit: true }); return; }
    let last = 0; const re = /\$(?:\{([A-Za-z_]\w*)\}|([A-Za-z_]\w*)|(\?))/g; let m;
    while ((m = re.exec(g.s))) {
      if (m.index > last) out.push({ s: g.s.slice(last, m.index), lit: g.q === 2 });
      const name = m[1] || m[2]; const v = m[3] ? String(sh.code) : (sh.env[name] ?? sh.vars[name] ?? ''); note.vars.push([m[0], v]);
      out.push({ s: v, lit: g.q === 2, split: g.q === 0 }); last = re.lastIndex;
    }
    if (last < g.s.length) out.push({ s: g.s.slice(last), lit: g.q === 2 });
  });
  return out;
}
function globRe(cs) { let r = '^'; for (let i = 0; i < cs.length; i++) { const { c, g } = cs[i]; if (g && c === '*') r += '[^/]*'; else if (g && c === '?') r += '[^/]'; else if (g && c === '[' && cs.slice(i + 2).some((x) => x.c === ']')) { let j = i + 1, s = ''; if (cs[j].c === '!' || cs[j].c === '^') { s = '^'; j++; } let first = true; while (cs[j].c !== ']' || first) { s += cs[j].c === '\\' || cs[j].c === ']' ? '\\' + cs[j].c : cs[j].c; first = false; j++; } r += `[${s}]`; i = j; } else r += c.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&'); } return new RegExp(r + '$', 'u'); }
function glob(cs, sh) {
  const parts = [[]]; cs.forEach((x) => { if (x.c === '/') parts.push([]); else parts[parts.length - 1].push(x); });
  let found = ['']; const str = (p) => p.map((x) => x.c).join(''); const magic = (p) => p.some((x) => x.g && '*?['.includes(x.c));
  parts.forEach((p, i) => {
    const next = [], end = i === parts.length - 1;
    for (const f of found) {
      if (!magic(p)) { const q = f + str(p); if (end ? (str(p) === '' || sh.fs.has(abs(q, sh.cwd))) : true) next.push(end ? q : q + '/'); continue; }
      const d = abs(f || '.', sh.cwd), node = sh.fs.get(d); if (!node || node.t !== 'd') continue;
      const re = globRe(p); for (const n of kids(sh.fs, d)) if (re.test(n) && (n[0] !== '.' || p[0].c === '.')) { if (!end && sh.fs.get(abs(f + n, sh.cwd)).t !== 'd') continue; next.push(f + n + (end ? '' : '/')); }
    }
    found = next;
  });
  return found.sort(byCode);
}
function expand(word, sh, { one = false } = {}) {
  const note = { raw: word.raw, vars: [], tilde: false, glob: null, quoted: word.quoted }; let segs = word.segs.map((g) => ({ ...g }));
  if (segs[0] && segs[0].q === 0 && /^~(\/|$)/.test(segs[0].s) && (segs[0].s.length > 1 || segs.length === 1)) { note.tilde = true; segs = [{ s: sh.env.HOME || HOME, q: 1 }, { s: segs[0].s.slice(1), q: 0 }, ...segs.slice(1)]; }
  const ps = pieces(segs, sh, note); let fields = [[]], keep = [word.quoted];
  for (const p of ps) for (const c of p.s) {
    if (p.split && !one && /\s/.test(c)) { if (fields[fields.length - 1].length) { fields.push([]); keep.push(false); } } else fields[fields.length - 1].push({ c, g: !p.lit });
  }
  fields = fields.filter((f, i) => f.length || keep[i]); const res = [];
  for (const f of fields) {
    const s = f.map((x) => x.c).join('');
    if (!one && f.some((x) => x.g && '*?['.includes(x.c))) { const hit = glob(f, sh); note.glob = { pattern: s, hit }; if (hit.length) { res.push(...hit); continue; } }
    res.push(s);
  }
  note.out = res; return note;
}

/* ———— 第四步：找。PATH 从左到右，第一个就用 ———— */
function lookup(name, sh) {
  const steps = [];
  if (name.includes('/')) { const p = abs(name, sh.cwd), n = sh.fs.get(p); return { steps, path: n && n.t === 'f' ? p : null, direct: true, dir: n && n.t === 'd' }; }
  for (const d of (sh.env.PATH || '').split(':').filter(Boolean)) { const p = abs(d + '/' + name, sh.cwd), n = sh.fs.get(p); const ok = !!(n && n.t === 'f' && (n.prog || n.exec)); steps.push({ dir: d, ok }); if (ok) return { steps, path: d + '/' + name }; }
  return { steps, path: null };
}

/* ———— 程序 ———— */
const lines = (s) => { if (s === '') return []; const a = s.split('\n'); if (a[a.length - 1] === '') a.pop(); return a; };
const NOENT = 'No such file or directory';
function opts(name, args, flags, withVal, io, usage) { // 返回 {o, rest}；认不出的选项报错
  const o = {}, rest = []; let end = false;
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (end || a === '-' || a[0] !== '-') { rest.push(a); end = end || !['ls', 'grep'].includes(name) ? true : end; continue; }
    if (a === '--') { end = true; continue; }
    if (/^-\d+$/.test(a) && withVal.includes('n')) { o.n = a.slice(1); continue; }
    for (let j = 1; j < a.length; j++) {
      const f = a[j];
      if (withVal.includes(f)) { const v = a.slice(j + 1); o[f] = v !== '' ? v : args[++i]; if (o[f] === undefined) { io.err(`${name}: option requires an argument -- ${f}\n`); return null; } break; }
      if (!flags.includes(f)) { io.err(`${name}: 这个页面里的 ${name} 只认 ${[...flags, ...withVal].map((x) => '-' + x).join(' ')}，不认 -${a.slice(j)}\n`); return null; }
      o[f] = true;
    }
  }
  return { o, rest };
}
function readAll(name, files, io, sh) { // 有文件名读文件，没有就读标准输入
  if (!files.length) return { list: [{ name: null, s: io.stdin() }], code: 0 };
  const list = []; let code = 0;
  for (const f of files) { if (f === '-') { list.push({ name: '-', s: io.stdin() }); continue; } const n = sh.fs.get(abs(f, sh.cwd)); if (!n) { io.err(`${name}: ${f}: ${NOENT}\n`); code = 1; } else if (n.t === 'd') { io.err(`${name}: ${f}: Is a directory\n`); code = 1; } else list.push({ name: f, s: n.s }); }
  return { list, code };
}
const bre = (p) => { let r = '', i = 0; while (i < p.length) { const c = p[i]; if (c === '\\' && i + 1 < p.length) { r += '\\' + p[i + 1]; i += 2; continue; } if ('+?|(){}'.includes(c)) r += '\\' + c; else if (c === '*' && i === 0) r += '\\*'; else r += c; i++; } return r; };
const canRemove = (p, sh) => { for (const [k, v] of sh.fs) if (v.sys && (k === p || k.startsWith(p === '/' ? '/' : p + '/'))) return false; return true; };
const rmTree = (p, fs) => { for (const k of [...fs.keys()]) if (k === p || k.startsWith(p + '/')) fs.delete(k); };
function rmForce(p, sh, io, shown) { // 系统文件删不动，其余照删
  if (canRemove(p, sh)) { rmTree(p, sh.fs); return 0; }
  const n = sh.fs.get(p); if (n.t === 'd' && p !== '/bin' && p !== '/sbin') for (const k of kids(sh.fs, p)) rmForce((p === '/' ? '' : p) + '/' + k, sh, { err() {} }, shown);
  io.err(`rm: ${shown}: ${n.t === 'd' && !['/bin', '/sbin', '/usr'].includes(p) ? 'Permission denied' : 'Operation not permitted'}\n`); return 1;
}
const putFile = (p, s, sh) => { const old = sh.fs.get(p); sh.fs.set(p, { t: 'f', s, ...(old && old.sys ? { sys: 1 } : {}) }); };
const PROG = {
  true: () => 0, false: () => 1,
  pwd: (a, io, sh) => { io.out(sh.cwd + '\n'); return 0; },
  echo: (a, io) => { let nl = '\n'; if (a[0] === '-n') { nl = ''; a = a.slice(1); } io.out(a.join(' ') + nl); return 0; },
  printf: (a, io) => {
    if (!a.length) { io.err('printf: usage: printf format [arguments]\n'); return 2; }
    const [f, ...r] = a; const esc = f.replace(/\\(n|t|\\)/g, (m, c) => ({ n: '\n', t: '\t', '\\': '\\' }[c])); let i = 0, s = '';
    do { s += esc.replace(/%[sd%]/g, (m) => (m === '%%' ? '%' : (r[i++] ?? (m === '%d' ? '0' : '')))); } while (i < r.length && /%[sd]/.test(esc)); io.out(s); return 0;
  },
  cat: (a, io, sh) => { const p = opts('cat', a, ['n'], [], io); if (!p) return 1; let code = 0, k = 0; const files = p.rest.length ? p.rest : ['-']; for (const f of files) { const r = f === '-' ? { list: [{ s: io.stdin() }], code: 0 } : readAll('cat', [f], io, sh); code = code || r.code; for (const x of r.list) io.out(p.o.n ? lines(x.s).map((l) => String(++k).padStart(6) + '\t' + l + '\n').join('') : x.s); } return code; },
  ls: (a, io, sh) => {
    const p = opts('ls', a, ['a', 'A', '1', 'F', 'p'], [], io); if (!p) return 1; let code = 0; const files = [], dirs = [];
    for (const f of (p.rest.length ? p.rest : ['.']).slice().sort(byCode)) { const n = sh.fs.get(abs(f, sh.cwd)); if (!n) { io.err(`ls: ${f}: ${NOENT}\n`); code = 1; } else (n.t === 'd' ? dirs : files).push(f); }
    const show = (v) => { if (v.length) io.out(io.tty && !p.o['1'] ? v.join('    ') + '\n' : v.join('\n') + '\n'); };
    const mark = (n, q) => n + ((p.o.F || p.o.p) && sh.fs.get(q).t === 'd' ? '/' : '');
    show(files); let any = files.length > 0;
    for (const d of dirs) { if (p.rest.length > 1) io.out((any ? '\n' : '') + d + ':\n'); any = true; const D = abs(d, sh.cwd); const v = kids(sh.fs, D).filter((n) => p.o.a || p.o.A || n[0] !== '.').map((n) => mark(n, (D === '/' ? '' : D) + '/' + n)); show(p.o.a ? ['.', '..', ...v] : v); }
    return code;
  },
  grep: (a, io, sh) => {
    const p = opts('grep', a, ['c', 'n', 'v', 'i', 'E', 'F', 'l', 'q', 'r', 'h', 'o', 'w'], [], io); if (!p) return 2;
    if (!p.rest.length) { io.err('usage: grep [-chilnoqrvwEF] pattern [file ...]\n'); return 2; }
    const [pat, ...rest] = p.rest; let re; const src = p.o.F ? pat.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&') : p.o.E ? pat : bre(pat);
    try { re = new RegExp(p.o.w ? `(?<!\\w)(?:${src})(?!\\w)` : src, (p.o.i ? 'i' : '') + 'g'); } catch { io.err('grep: 这个查找式写错了\n'); return 2; }
    let files = rest, code = 0; const multi0 = rest.length > 1; if (p.o.r) { files = []; for (const f of rest.length ? rest : ['.']) { const F = abs(f, sh.cwd), n = sh.fs.get(F); if (n && n.t === 'd') { for (const k of [...sh.fs.keys()].sort(byCode)) if (k.startsWith(F + '/') && sh.fs.get(k).t === 'f') files.push((f === '.' && !rest.length ? '.' : f.replace(/\/$/, '')) + k.slice(F.length)); } else files.push(f); } }
    const r = readAll('grep', files, io, sh); if (r.code) code = 2; let hit = false; const pre = (x) => ((multi0 || p.o.r) && !p.o.h ? x.name + ':' : '');
    for (const x of r.list) {
      let c = 0; lines(x.s).forEach((l, i) => { re.lastIndex = 0; const m = re.test(l) !== !!p.o.v; if (!m) return; hit = true; c++; if (p.o.c || p.o.l || p.o.q) return; const head = pre(x) + (p.o.n ? i + 1 + ':' : ''); if (p.o.o) for (const t of l.match(re) || []) io.out(head + t + '\n'); else io.out(head + l + '\n'); });
      if (p.o.c) io.out(pre(x) + c + '\n'); if (p.o.l && c) io.out((x.name ?? '(standard input)') + '\n');
    }
    return code || (hit ? 0 : 1);
  },
  cut: (a, io, sh) => {
    const p = opts('cut', a, ['s'], ['d', 'f', 'c'], io); if (!p) return 1; const spec = p.o.f ?? p.o.c; if (!spec) { io.err('usage: cut -f list [-d delim] [file ...]\n'); return 1; }
    if (p.o.d !== undefined && [...p.o.d].length !== 1) { io.err('cut: bad delimiter\n'); return 1; }
    const want = (n) => spec.split(',').some((q) => { const m = q.match(/^(\d*)(-?)(\d*)$/); if (!m) return false; const lo = m[1] ? +m[1] : 1, hi = m[2] ? (m[3] ? +m[3] : 1e9) : lo; return n >= lo && n <= hi; }); if (!/^[\d,-]+$/.test(spec)) { io.err('cut: [-bcf] list: illegal list value\n'); return 1; }
    const d = p.o.d ?? '\t', r = readAll('cut', p.rest, io, sh);
    for (const x of r.list) for (const l of lines(x.s)) { if (p.o.c) io.out([...l].filter((_, i) => want(i + 1)).join('') + '\n'); else if (!l.includes(d)) { if (!p.o.s) io.out(l + '\n'); } else io.out(l.split(d).filter((_, i) => want(i + 1)).join(d) + '\n'); }
    return r.code;
  },
  sort: (a, io, sh) => {
    const p = opts('sort', a, ['r', 'n', 'u'], [], io); if (!p) return 2; const miss = p.rest.find((f) => !sh.fs.has(abs(f, sh.cwd))); if (miss !== undefined) { io.err(`sort: ${NOENT}\n`); return 2; }
    const r = readAll('sort', p.rest, io, sh); let v = r.list.flatMap((x) => lines(x.s)); const num = (s) => { const m = s.match(/^\s*-?\d+(\.\d+)?/); return m ? +m[0] : 0; }, cmp = p.o.n ? (x, y) => num(x) - num(y) || (p.o.u ? 0 : byCode(x, y)) : byCode;
    v.sort(cmp); if (p.o.u) v = v.filter((x, i) => !i || cmp(x, v[i - 1])); if (p.o.r) v.reverse(); io.out(v.map((l) => l + '\n').join('')); return r.code ? 2 : 0;
  },
  uniq: (a, io, sh) => {
    const p = opts('uniq', a, ['c', 'd', 'u'], [], io); if (!p) return 1; if (p.rest[0] && !sh.fs.has(abs(p.rest[0], sh.cwd))) { io.err(`uniq: ${p.rest[0]}: ${NOENT}\n`); return 1; } const r = readAll('uniq', p.rest.slice(0, 1), io, sh); if (r.code) return 1;
    const g = []; for (const l of lines(r.list[0].s)) { const L = g[g.length - 1]; if (L && L[0] === l) L[1]++; else g.push([l, 1]); }
    io.out(g.filter(([, n]) => (p.o.d ? n > 1 : p.o.u ? n === 1 : true)).map(([l, n]) => (p.o.c ? String(n).padStart(4) + ' ' : '') + l + '\n').join('')); return 0;
  },
  wc: (a, io, sh) => {
    const p = opts('wc', a, ['l', 'w', 'c', 'm'], [], io); if (!p) return 1; const all = !p.o.l && !p.o.w && !p.o.c && !p.o.m; const r = readAll('wc', p.rest, io, sh), tot = [0, 0, 0, 0];
    const row = (v, name) => io.out([p.o.l || all ? v[0] : null, p.o.w || all ? v[1] : null, p.o.c || all ? v[2] : null, p.o.m && !p.o.c ? v[3] : null].filter((x) => x !== null).map((x) => ' ' + String(x).padStart(7)).join('') + (name ? ' ' + name : '') + '\n');
    for (const x of r.list) { const v = [(x.s.match(/\n/g) || []).length, (x.s.match(/\S+/g) || []).length, bytes(x.s), [...x.s].length]; v.forEach((n, i) => (tot[i] += n)); row(v, x.name); }
    if (p.rest.length > 1) row(tot, 'total'); return r.code;
  },
  head: (a, io, sh) => headTail('head', a, io, sh), tail: (a, io, sh) => headTail('tail', a, io, sh),
  mkdir: (a, io, sh) => { const p = opts('mkdir', a, ['p'], [], io); if (!p) return 1; let code = 0; if (!p.rest.length) { io.err('usage: mkdir [-p] directory_name ...\n'); return 64; } for (const f of p.rest) { const q = abs(f, sh.cwd); if (sh.fs.has(q)) { if (!p.o.p) { io.err(`mkdir: ${f}: File exists\n`); code = 1; } continue; } const parts = q.split('/').filter(Boolean); if (!p.o.p && !sh.fs.has(parent(q))) { io.err(`mkdir: ${parent(f) === '/' ? f : parent(f)}: ${NOENT}\n`); code = 1; continue; } let c = ''; for (const x of parts) { c += '/' + x; if (!sh.fs.has(c)) sh.fs.set(c, { t: 'd' }); } } return code; },
  touch: (a, io, sh) => { let code = 0; for (const f of a) { const q = abs(f, sh.cwd); if (sh.fs.has(q)) continue; if (!sh.fs.has(parent(q))) { io.err(`touch: ${f}: ${NOENT}\n`); code = 1; } else putFile(q, '', sh); } return code; },
  rm: (a, io, sh) => {
    const p = opts('rm', a, ['r', 'R', 'f'], [], io); if (!p) return 64; if (!p.rest.length) { if (p.o.f) return 0; io.err('usage: rm [-f] [-r] file ...\n'); return 64; } let code = 0;
    for (const f of p.rest) {
      const q = abs(f, sh.cwd), n = sh.fs.get(q); if (/^\/+$/.test(f)) { io.err('rm: "/" may not be removed\n'); code = 1; continue; } if (/(^|\/)\.\.?\/?$/.test(f)) { io.err('rm: "." and ".." may not be removed\n'); code = 1; continue; }
      if (!n) { if (!p.o.f) { io.err(`rm: ${f}: ${NOENT}\n`); code = 1; } continue; }
      if (n.t === 'd' && !p.o.r && !p.o.R) { io.err(`rm: ${f}: is a directory\n`); code = 1; continue; }
      if (rmForce(q, sh, io, f)) code = 1;
    } return code;
  },
  cp: (a, io, sh) => copyMove('cp', a, io, sh), mv: (a, io, sh) => copyMove('mv', a, io, sh),
  printenv: (a, io, sh, env) => { if (!a.length) { for (const k in env) io.out(`${k}=${env[k]}\n`); return 0; } if (env[a[0]] === undefined) return 1; io.out(env[a[0]] + '\n'); return 0; },
  env: (a, io, sh, env) => { for (const k in env) io.out(`${k}=${env[k]}\n`); return 0; },
  which: (a, io, sh) => { let code = 0; for (const n of a) { const r = lookup(n, sh); if (r.path) io.out(r.path + '\n'); else code = 1; } return code; },
  python3: (a, io, sh, env, node) => { if (a[0] === '--version' || a[0] === '-V') { io.out(`Python ${node.ver}\n`); return 0; } io.err('python3: 这个页面里只能用 python3 --version\n'); return 1; },
  claude: (a, io) => { io.out('（真的 Claude Code 会在这里启动）\n'); return 0; },
  curl: (a, io, sh) => {
    const p = opts('curl', a, ['s', 'S', 'f', 'L'], ['o'], io); if (!p) return 2; const u = p.rest[0]; if (!u) { io.err("curl: (2) no URL specified\n"); return 2; }
    const host = u.replace(/^https?:\/\//, '').split('/')[0]; const page = (sh.web || {})[u.replace(/^(https?:\/\/)?/, 'https://')];
    if (page === undefined) { if (!p.o.s || p.o.S) io.err(`curl: (6) Could not resolve host: ${host}\n`); return 6; }
    if (p.o.o) putFile(abs(p.o.o, sh.cwd), page, sh); else io.out(page); return 0;
  },
  bash: (a, io, sh) => {
    let src; if (a[0] === '-c') src = a[1] || ''; else if (a.length) { const n = sh.fs.get(abs(a[0], sh.cwd)); if (!n || n.t === 'd') { io.err(`bash: ${a[0]}: ${n ? 'is a directory' : NOENT}\n`); return n ? 126 : 127; } src = n.s; } else src = io.stdin();
    const sub = { ...sh, env: { ...sh.env }, vars: {}, code: 0 }; for (const l of lines(src)) runLine(l, sub, io.rawOut, io.rawErr, io.rawIn); return sub.code;
  },
};
function headTail(name, a, io, sh) { const p = opts(name, a, [], ['n'], io); if (!p) return 1; const k = p.o.n === undefined ? 10 : parseInt(p.o.n, 10); const r = readAll(name, p.rest, io, sh); r.list.forEach((x, i) => { if (p.rest.length > 1) io.out((i ? '\n' : '') + `==> ${x.name} <==\n`); const v = lines(x.s); io.out((name === 'head' ? v.slice(0, k) : k ? v.slice(-k) : []).map((l) => l + '\n').join('')); }); return r.code; }
function copyMove(name, a, io, sh) {
  const p = opts(name, a, name === 'cp' ? ['r', 'R', 'f'] : ['f'], [], io); if (!p) return 64; const v = p.rest; if (v.length < 2) { io.err(`usage: ${name} source_file target_file\n`); return 64; }
  const dst = v[v.length - 1], D = abs(dst, sh.cwd), dn = sh.fs.get(D); let code = 0; if (v.length > 2 && !(dn && dn.t === 'd')) { io.err(name === 'cp' ? `cp: ${dst} is not a directory\n` : `mv: ${dst} is not a directory\n`); return 1; }
  for (const s of v.slice(0, -1)) {
    const S = abs(s, sh.cwd), n = sh.fs.get(S); if (!n) { io.err(name === 'cp' ? `cp: ${s}: ${NOENT}\n` : `mv: rename ${s} to ${dst}: ${NOENT}\n`); code = 1; continue; }
    if (n.sys && name === 'mv') { io.err(`mv: rename ${s} to ${dst}: Operation not permitted\n`); code = 1; continue; }
    if (n.t === 'd' && name === 'cp' && !p.o.r && !p.o.R) { io.err(`cp: ${s} is a directory (not copied).\n`); code = 1; continue; }
    const T = dn && dn.t === 'd' ? D + '/' + S.split('/').pop() : D; if (!sh.fs.has(parent(T))) { io.err(name === 'cp' ? `cp: ${dst}: ${NOENT}\n` : `mv: rename ${s} to ${dst}: ${NOENT}\n`); code = 1; continue; }
    if (T === S) { if (name === 'cp') { io.err(`cp: ${s} and ${dst} are identical (not copied).\n`); code = 1; } continue; }
    for (const [k, x] of [...sh.fs]) if (k === S || k.startsWith(S + '/')) { sh.fs.set(T + k.slice(S.length), { ...x, sys: undefined }); if (name === 'mv') sh.fs.delete(k); }
  } return code;
}
const BI = {
  cd: (a, io, sh) => { const t = a[0] ?? sh.env.HOME; const p = abs(t, sh.cwd), n = sh.fs.get(p); if (!n) { io.err(`bash: cd: ${t}: ${NOENT}\n`); return 1; } if (n.t !== 'd') { io.err(`bash: cd: ${t}: Not a directory\n`); return 1; } sh.cwd = p; return 0; },
  export: (a, io, sh) => { for (const x of a) { const m = x.match(/^([A-Za-z_]\w*)(?:=([\s\S]*))?$/); if (!m) { io.err(`bash: export: \`${x}': not a valid identifier\n`); return 1; } if (m[2] !== undefined) sh.env[m[1]] = m[2]; else if (sh.vars[m[1]] !== undefined) sh.env[m[1]] = sh.vars[m[1]]; delete sh.vars[m[1]]; } return 0; },
  unset: (a, io, sh) => { for (const x of a) { delete sh.env[x]; delete sh.vars[x]; } return 0; },
  type: (a, io, sh) => { let code = 0; for (const n of a) { if (BUILTIN.includes(n)) io.out(`${n} is a shell builtin\n`); else { const r = lookup(n, sh); if (r.path) io.out(`${n} is ${r.path}\n`); else { io.err(`bash: type: ${n}: not found\n`); code = 1; } } } return code; },
  exit: (a, io, sh) => { return +(a[0] ?? sh.code); },
};

/* ———— 第三步：接口；第五步：跑 ———— */
const screen = (log, fd) => ({ tty: true, write: (s) => { if (s) log.push({ fd, s }); } });
function runCmd(cmd, sh, stdin, out, err) {
  const words = cmd.words.map((w) => expand(w, sh)); const argv = words.flatMap((w) => w.out); const fds = { 0: stdin, 1: out, 2: err }; const info = { words, argv, redirs: [] };
  const fail = (m, c = 1) => { fds[2].write(m + '\n'); return { code: c, info }; };
  for (const r of cmd.redirs) { // 从左到右接好，程序还没启动
    const e = expand(r.word, sh); const t = e.out[0] ?? ''; info.redirs.push({ ...r, target: t });
    if (r.v === '>&') { if (!fds[+t]) return fail(`bash: ${t}: Bad file descriptor`); fds[r.fd] = fds[+t]; continue; }
    if (e.out.length !== 1) return fail(`bash: ${r.word.raw}: ambiguous redirect`);
    if (t === '/dev/null') { fds[r.fd] = r.v === '<' ? { read: () => '' } : { write() {} }; continue; }
    const p = abs(t, sh.cwd), n = sh.fs.get(p);
    if (r.v === '<') { if (!n) return fail(`bash: ${t}: ${NOENT}`); fds[0] = { read: () => sh.fs.get(p)?.s ?? '' }; continue; }
    if (n && n.t === 'd') return fail(`bash: ${t}: Is a directory`); if (!sh.fs.has(parent(p))) return fail(`bash: ${t}: ${NOENT}`); if (n ? n.sys : sh.fs.get(parent(p)).sys) return fail(`bash: ${t}: Permission denied`);
    if (r.v === '>' || !n) putFile(p, '', sh); // > 在这一刻就把文件清空
    fds[r.fd] = { write: (s) => { const x = sh.fs.get(p); if (x) x.s += s; } };
  }
  const env = {}; for (const w of cmd.assigns) { const seg = w.segs.map((g) => ({ ...g })), m = seg[0].s.match(/^([A-Za-z_]\w*)=/); seg[0].s = seg[0].s.slice(m[0].length); env[m[1]] = expand({ ...w, segs: seg.filter((g, i) => i || g.s) }, sh, { one: true }).out[0] ?? ''; }
  if (!argv.length) { for (const k in env) { if (k in sh.env) sh.env[k] = env[k]; else sh.vars[k] = env[k]; } return { code: 0, info }; }
  const [name, ...args] = argv;
  const io = { out: (s) => fds[1].write(s), err: (s) => fds[2].write(s), tty: !!fds[1].tty, rawOut: fds[1], rawErr: fds[2], rawIn: fds[0], stdin: () => { if (!fds[0] || !fds[0].read) throw Object.assign(new Error('tty'), { waiting: name }); return fds[0].read(); } };
  try {
    if (BI[name] && BUILTIN.includes(name)) return { code: BI[name](args, io, sh), info, builtin: true };
    if (BUILTIN.includes(name)) return { code: PROG[name](args, io, sh, { ...sh.env, ...env }), info, builtin: true };
    const f = lookup(name, sh); info.lookup = f;
    if (!f.path) return fail(f.dir ? `bash: ${name}: is a directory` : name.includes('/') ? `bash: ${name}: ${NOENT}` : `bash: ${name}: command not found`, f.dir ? 126 : 127);
    const node = sh.fs.get(abs(f.path, sh.cwd)); if (!node.prog) return fail(`bash: ${name}: Permission denied`, 126);
    return { code: PROG[node.prog](args, io, sh, { ...sh.env, ...env }, node), info };
  } catch (e) { if (!e.waiting) throw e; fds[2].write(`（${e.waiting} 没有收到文件名，在等你从键盘输入。真的终端会停在这里，按 Ctrl+C 退出）\n`); return { code: 130, info }; }
}
function runLine(line, sh, out, err, stdin = null) {
  let list; try { list = parse(line); } catch (e) { if (!(e instanceof ShellError)) throw e; err.write(e.message + '\n'); sh.code = e.code; return []; }
  const trace = [];
  for (const { op, pipe } of list) {
    if ((op === '&&' && sh.code) || (op === '||' && !sh.code)) { trace.push({ op, skipped: true, pipe }); continue; }
    if (pipe.length === 1) { const r = runCmd(pipe[0], sh, stdin, out, err); sh.code = r.code; trace.push({ op, code: r.code, cmds: [r] }); continue; }
    // 管道：每一站在自己的小环境里跑；先把每一站的口接好，再让数据流过去
    const cmds = []; let inp = stdin, code = 0; const pre = pipe.map((c) => c.redirs.some((r) => r.v === '>')); pipe.forEach((c, i) => { if (pre[i]) for (const r of c.redirs) if (r.v === '>') { const t = expand(r.word, sh).out[0]; const p = t && abs(t, sh.cwd), n = p && sh.fs.get(p); if (n && n.t === 'f' && !n.sys) n.s = ''; } });
    pipe.forEach((c, i) => { let buf = ''; const last = i === pipe.length - 1; const sub = { ...sh, env: { ...sh.env }, vars: { ...sh.vars } }; const r = runCmd(c, sub, inp, last ? out : { write: (s) => { buf += s; } }, err); code = r.code; cmds.push({ ...r, passed: buf }); const b = buf; inp = { read: () => b }; });
    sh.code = code; trace.push({ op, code, cmds });
  }
  return trace;
}
function newShell(files, web) { return { fs: makeFS(files), cwd: HOME + '/work', env: { HOME, PATH: '/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin' }, vars: {}, code: 0, web }; }
/* 跑一行：log 是屏幕上出现的字（fd 1 或 2），trace 记下每条命令的词表、查找过程和退出码 */
function run(line, sh) { const log = []; const trace = runLine(line, sh, screen(log, 1), screen(log, 2)); return { log, trace, code: sh.code }; }
