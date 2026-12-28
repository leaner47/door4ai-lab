// 跑 shared.js，把文章要用的数字以 JSON 输出。输入：stdin 里的 TOY（toy.py 传来）。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.TOY = JSON.parse(fs.readFileSync(0, 'utf8'));
const src = fs.readFileSync(path.join(here, 'shared.js'), 'utf8');
const tail = `
;({ layouts: Object.fromEntries(['model', 'harness', 'none'].flatMap((s) => [true, false].map((p) => { const { root, spans } = layout(s, p);
      return [s + (p ? '' : '_serial'), { spans: spans.map(({ children, ...x }) => x), slices: slices(root, spans), acc: attribute(root, spans), total: root.e }]; }))),
   runs: RUNS.map((r) => ({ name: r.name, calls: r.rounds.flat().length, text: r.text })), grades: gradeAll(), grades3: gradeAll(4, false),
   qs: QS, cats: CATS, v1: V1, sc: SC, guard: Object.fromEntries(['loose', 'balanced', 'strict'].map((m) => [m, guardScore(m)])),
   reqs: REQS.map((r) => [...r, ...['loose', 'balanced', 'strict'].map((m) => decide(r[0], r[1], m)[0])]),
   judge: { pos: judgeExact(.3, 0, .85), len: judgeExact(0, .3, .85), none: judgeExact(0, 0, .85) } })`;
console.log(JSON.stringify((0, eval)(src + tail)));
