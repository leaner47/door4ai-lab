// 用虚拟时钟的 core.js 把 6 个断点 × 4 种做法各跑一遍，输出 [付款笔数, 邮件封数]，供 toy.py 和真进程的结果对照。
import { readFileSync } from 'node:fs';
const D = new Function(readFileSync(new URL('./core.js', import.meta.url), 'utf8') + ';return D')();
const plan = { restart: [{}, { keep: false }], log: [{}, {}], key: [{ payKeys: true }, {}], allkeys: [{ payKeys: true, mailKeys: true }, {}], mark: [{ payKeys: true }, { mark: ['mail'] }] };
const out = {};
for (const [k, [w, c]] of Object.entries(plan)) { out[k] = {}; for (const [n, t] of D.POINTS) { const r = D.twice(D.world(w), c, t); out[k][n] = [r.w.ledger.length, r.w.outbox.length]; } }
{ const r = D.twice(D.world({ payKeys: true }), { mark: ['mail'], gap: 3 }, null); out.mark['3 缝'] = [r.w.ledger.length, r.w.outbox.length]; }
console.log(JSON.stringify(out));
