// 把实验页 public/labs/agent-memory/index.html 里 /*CORE*/ … /*ENDCORE*/ 之间的打分与半年模拟原样取出来跑一遍，
// 输出文章要用的数字（JSON）。toy.py 调用它：stdin 是四条记忆，stdout 是打分结果和模拟结果。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(here, '../../public/labs/agent-memory/index.html'), 'utf8');
const src = html.slice(html.indexOf('/*CORE*/'), html.indexOf('/*ENDCORE*/'));
const { scoreAll, simulate } = new Function(src + ';return {scoreAll,simulate}')();
const mem = JSON.parse(fs.readFileSync(0, 'utf8')), miss = (o) => simulate(o).filter((r) => r > 5).length;
const base = { n: 3 }, W2 = [3, 0.5, 2];
let sum = 0; for (let s = 1; s <= 200; s++) sum += miss({ ...base, seed: s });
console.log(JSON.stringify({
  score: scoreAll(mem, 0.995, [1, 1, 1]).map((x) => x.s),
  ranks: simulate(base), miss: miss(base), missavg: sum / 200,
  missw: miss({ ...base, w: W2 }), missw30: miss({ ...base, w: W2, cos: 0.3 }), miss30: miss({ ...base, cos: 0.3 }),
}));
