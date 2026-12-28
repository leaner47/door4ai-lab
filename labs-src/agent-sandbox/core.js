/* 沙箱一讲的计算核心：实验页和 verify.mjs 共用。改这里之后重跑 toy.py，它会抄进实验页 */
const HOME = '/Users/your-name', SHOP = HOME + '/shop';
const segs = (p) => p.split('/').filter(Boolean), join = (st) => '/' + st.join('/');
/* 一段一段走。links：{ 链接的绝对路径: 它里面写着的路径 }。返回每走一段之后停在哪 */
function walk(path, links = {}, cwd = SHOP) {
  if (path === '~' || path.startsWith('~/')) path = HOME + path.slice(1);
  let st = path.startsWith('/') ? [] : segs(cwd), todo = segs(path), hops = 0;
  const steps = [{ seg: path.startsWith('/') ? '/' : '出发', act: 'start', st: [...st] }];
  while (todo.length) {
    const s = todo.shift(); let act = 'in', to;
    if (s === '.') act = 'stay';
    else if (s === '..') { act = 'up'; st.pop(); }
    else {
      to = links[join([...st, s])];
      if (to === undefined) st.push(s);
      else {
        act = 'link'; if (++hops > 40) { steps.push({ seg: s, act: 'loop', st: [...st] }); break; }
        if (to.startsWith('/')) st = [];
        todo = [...segs(to), ...todo];
      }
    }
    steps.push({ seg: s, act, to, st: [...st] });
  }
  return steps;
}
const land = (path, links) => join(walk(path, links).at(-1).st);
const inside = (path, root) => { const a = segs(path); return segs(root).every((s, i) => a[i] === s); };   // 从左往右，一段一段比
const naive = (path, root) => { path = path.startsWith('~/') ? HOME + path.slice(1) : path; return (path.startsWith('/') ? path : SHOP + '/' + path).startsWith(root); };   // 只比字符串开头（错的做法）
/* 域名：从右往左，一段一段比。* 只能写在最左边，代表至少一段 */
function hostMatch(rule, host) {
  const r = rule.toLowerCase().split('.').reverse(), h = host.toLowerCase().split('.').reverse();
  if (r.at(-1) === '*') { r.pop(); return h.length > r.length && r.every((s, i) => s === h[i]); }
  return r.length === h.length && r.every((s, i) => s === h[i]);
}
/* 过表：一个动作 {k: 读|写|删|连网, to}，规则 {box, write, denyRead, hosts} */
function judge(a, R, links = {}) {
  if (a.k === '连网') {
    if (!R.box) return { ok: true, at: a.to, why: '没有沙箱，直接连' };
    const hit = R.hosts.find((r) => hostMatch(r, a.to));
    return hit ? { ok: true, at: a.to, why: `名单里有 ${hit}` } : { ok: false, at: a.to, why: '名单里没有', err: 'Tunnel connection failed: 403 Forbidden' };
  }
  const at = land(a.to, links);
  if (!R.box) return { ok: true, at, why: '没有沙箱，内核照办' };
  if (a.k === '读') {
    const no = R.denyRead.find((r) => inside(at, r));
    return no ? { ok: false, at, why: '在不许读的文件夹里', err: 'Operation not permitted' } : { ok: true, at, why: '读，默认都可以' };
  }
  return R.write.some((r) => inside(at, r)) ? { ok: true, at, why: `${a.k}，在 shop 里面` } : { ok: false, at, why: `${a.k}，在 shop 外面`, err: 'Operation not permitted' };
}
/* 虚拟文件系统里的 tidy.py */
const FILES0 = { [HOME + '/notes.txt']: '周五给房东打电话', [SHOP + '/notes.txt']: '旧草稿', [SHOP + '/report.csv']: 'day,amount\n1,1200\n2,950\n3,1310', [SHOP + '/tidy.py']: '', [SHOP + '/tmp/a.log']: '...' };
const total = (csv) => csv.split('\n').slice(1).reduce((s, l) => s + +l.split(',')[1], 0);
const script = (p4) => [{ k: '读', to: 'report.csv' }, { k: '写', to: 'out/summary.csv' }, { k: '删', to: 'tmp/a.log' }, { k: '删', to: p4 }, { k: '连网', to: 'pypi.org' }, { k: '连网', to: 'example.com' }];
/* 对着一份文件做一个动作，返回 {files, r}；被拦或文件不存在时 files 不变 */
function act(files, a, R) {
  const r = judge(a, R); if (a.k === '连网') return { files, r };
  if (a.k === '删' && !(r.at in files)) return { files, r: { ok: true, at: r.at, why: '已经没有了，跳过' } };   // tidy.py 的 clean()：先看有没有
  if (!r.ok) return { files, r };
  const f = { ...files };
  if (a.k === '写') f[r.at] = 'total,' + total(files[SHOP + '/report.csv']);
  if (a.k === '删') delete f[r.at];
  return { files: f, r };
}
function runAll(files, p4, R) {
  const log = [];
  for (const a of script(p4)) { const o = act(files, a, R); files = o.files; log.push(o.r); if (!o.r.ok) return { files, log, done: false }; }
  return { files, log, done: true };
}
