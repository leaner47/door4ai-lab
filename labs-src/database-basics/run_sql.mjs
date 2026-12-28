// 在 node 里跑实验页的小执行器。stdin：{spec, cases:[{sql:[…], params?:[…], script?:bool}]}；每个 case 用一份新的数据
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/database-basics/sql.js'), 'utf8'));
const { spec, cases } = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(cases.map((c) => {
  const db = new MiniSQL.DB(spec), out = [];
  for (const s of c.sql) {
    try {
      const r = c.script ? { op: 'script', n: db.script(s).length } : db.exec(s, c.params);
      out.push({ op: r.op, cols: r.cols, rows: r.rows, changes: r.changes, looked: (r.looked || []).length, idx: (r.idx || []).length, written: r.written, plan: r.plan });
    } catch (e) { out.push({ error: e.message, js: !(e instanceof MiniSQL.SqlError) }); }
  }
  const t = {}; for (const k in db.tables) t[k] = db.tables[k].rows; return { out, t };
})));
