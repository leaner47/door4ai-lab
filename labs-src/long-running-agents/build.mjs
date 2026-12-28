// 按标记拼出记账网页在某一步的源码，并在它上面跑检查。
// 输入：stdin 一个数组，每项 {upto: 做到第几项, flags: ['half'|'sort'|'nosave'|'nobom']}；输出：每项的源码、行数、两套检查的结果和页面上的样子。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const src = fs.readFileSync(path.join(here, 'ledger.js'), 'utf8').split('\n').slice(3).join('\n');
const checks = fs.readFileSync(path.join(here, 'checks.js'), 'utf8');
export function build(upto, flags = []) {
  const out = [];
  for (const line of src.split('\n')) {
    const m = line.match(/^(.*?)\s*\/\/@(.+)$/);
    if (!m) { out.push(line); continue; }
    const keep = m[2].split(' ').every((t) => {
      if (/^\d/.test(t)) { const [a, b] = t.split('-').map(Number); const half = flags.includes('half'); return upto >= a && upto <= (b || 99) && !(half && /shown = \(\) => rows;/.test(line)); }
      return t[0] === '!' ? !flags.includes(t.slice(1)) : flags.includes(t);
    });
    if (keep) out.push(m[1]);
  }
  return out.join('\n').trimEnd() + '\n';
}
const req = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(req.map(({ upto, flags }) => {
  const code = build(upto, flags);
  const f = new Function(code + checks + `
    const page = buy(open({}));
    return { e2e: run(CHECKS), unit: run(UNITS), lines: page.lines(), totals: page.totals ? page.totals() : [], csv: page.csv ? page.csv() : '', sum: 0.1 + 0.2, reopen: (() => { const s = {}; buy(open(s)); return open(s).lines(); })() };`);
  return { code, n: code.trimEnd().split('\n').length, ...f() };
})));
