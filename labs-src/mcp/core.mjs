// 在 node 里跑实验页 public/labs/mcp/index.html 里 CORE-START…CORE-END 之间的那段代码，供 toy.py 核对和取数。
// 输入：stdin 一段 JSON { lines: [原始请求, …] }；输出：实验页里各个函数的真实结果。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(here, '../../public/labs/mcp/index.html'), 'utf8');
const core = html.slice(html.indexOf('/*CORE-START*/'), html.indexOf('/*CORE-END*/'));
const { lines } = JSON.parse(fs.readFileSync(0, 'utf8'));
const run = new Function('lines', core + `
  const bytes = (ver, tr, discover) => { const L = buildSession(ver, false, 'weather', discover); return L.map((_, i) => frame(L, i, ver, tr, false)[1]); };
  return {
    presets: EXW.map(([t, x]) => [t, typeof x === 'string' ? x : JSON.stringify(x)]),
    replies: lines.map((l) => JSON.stringify(WEATHER.handle(l)) ?? null),
    tools: JSON.stringify(toAnthropicTools('weather', WEATHER.tools.map((t) => t.def))),
    session: { new: buildSession('new', false).map((m) => JSON.stringify(m.obj)), old: buildSession('old', false).map((m) => JSON.stringify(m.obj)) },
    bytes: { newStdio: bytes('new', 'stdio'), oldStdio: bytes('old', 'stdio'), newHttp: bytes('new', 'http'), oldHttp: bytes('old', 'http') },
    approvals: Object.fromEntries(['auto', 'write', 'all'].map((p) => [p, approvals('fix', p, false)])),
    route: { old: routeSim('old', 2, false, 6), new: routeSim('new', 2, false, 6) },
    hash: { clean: fnv1a(DESC5.clean), bad: fnv1a(DESC5.bad) }, desc: DESC5
  };`);
console.log(JSON.stringify(run(lines)));
