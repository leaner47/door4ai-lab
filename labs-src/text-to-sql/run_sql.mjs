// 在 node 里跑实验页的 SQL 执行器。输入 stdin：{db, queries:[…]}；输出每条的 {rows} 或 {error}
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/text-to-sql/sql.js'), 'utf8'));
const { db, queries } = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(queries.map((q) => { try { const r = MiniSQL.run(q, db); return { cols: r.cols, rows: r.rows, nFrom: r.nFrom, nKept: r.nKept }; } catch (e) { return { error: e.message }; } })));
