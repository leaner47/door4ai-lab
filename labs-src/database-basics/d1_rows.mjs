// 在本机模拟的 D1（miniflare，和 Cloudflare 线上同一套 workerd）里，量每句 SQL 被记了几行读、几行写。
// 运行：node labs-src/database-basics/d1_rows.mjs（约 20 s；只用内存，不联网）。结果写进 d1_rows.json，toy.py 会读
import fs from 'fs'; import os from 'os'; import path from 'path'; import { fileURLToPath } from 'url'; import { createRequire } from 'module';
const here = path.dirname(fileURLToPath(import.meta.url));
const { Miniflare, convertV4MiniflareOptions } = createRequire(import.meta.url)('miniflare');
process.chdir(fs.mkdtempSync(path.join(os.tmpdir(), 'd1-')));           // miniflare 会在当前目录留一个 .wrangler，别留在仓库里
const mf = new Miniflare(convertV4MiniflareOptions({ workers: [{ name: 'w', modules: true, script: 'export default {fetch(){return new Response("x")}}', d1Databases: { DB: 't' }, compatibilityDate: '2026-10-01' }] }));
const db = await mf.getD1Database('DB'), out = {};
const go = async (key, q, ...b) => { const r = await db.prepare(q).bind(...b).run(); out[key] = { back: r.results.length, read: r.meta.rows_read, written: r.meta.rows_written }; };
const DDL = 'CREATE TABLE messages (id INTEGER PRIMARY KEY, name TEXT, body TEXT, likes INTEGER)';
await db.exec(DDL);
for (const [i, n, l] of [[1, '小陈', 3], [2, '小林', 10], [3, '阿敏', 1], [4, '小陈', 6], [5, '老周', 0], [6, '小林', 2], [7, '小陈', 5], [8, '阿敏', 4]]) await db.prepare('INSERT INTO messages VALUES (?,?,?,?)').bind(i, n, '…', l).run();
const Q = "SELECT id, body FROM messages WHERE name = '小陈'";
await go('s_name', Q); await go('s_id', 'SELECT * FROM messages WHERE id = 5'); await go('s_new', 'SELECT name, body FROM messages ORDER BY id DESC LIMIT 2'); await go('s_like', 'SELECT name, body FROM messages ORDER BY likes DESC LIMIT 2');
await go('s_ins', "INSERT INTO messages (name, body, likes) VALUES ('小林', '…', 0)"); await db.exec('DELETE FROM messages WHERE id = 9');
await db.exec('CREATE INDEX idx_name ON messages(name)');
await go('i_name', Q); await go('i_ins', "INSERT INTO messages (name, body, likes) VALUES ('小林', '…', 0)"); await go('i_upd', 'UPDATE messages SET likes = likes + 1 WHERE id = 2');
await db.exec('DROP TABLE messages'); await db.exec(DDL);
// 100 万行：和 data.py 的 big_rows 同一个造法，每人 20 条
await db.prepare("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 1000000) INSERT INTO messages SELECT x, CASE x * 7919 % 50000 WHEN 17 THEN '小陈' ELSE printf('用户%05d', x * 7919 % 50000) END, '第 ' || x || ' 条，照片拍得真好！', x % 11 FROM c").run();
await go('b_name', Q); await go('b_mk', 'CREATE INDEX idx_name ON messages(name)'); await go('b_idx', Q); await go('b_new', 'SELECT name, body FROM messages ORDER BY id DESC LIMIT 20');
await mf.dispose();
fs.writeFileSync(path.join(here, 'd1_rows.json'), JSON.stringify(out, null, 1)); console.log(out);
