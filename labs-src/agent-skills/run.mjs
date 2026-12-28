// 用实验页同源的 o200k 分词器跑 skill.js，把文章要用的数据算成一个 JSON。toy.py 调用它。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
const SK = (0, eval)(fs.readFileSync(path.join(here, 'skill.js'), 'utf8') + '\nSK');
SK.setEncoder((s) => window.TK.o200k.encode(s));
const tk = SK.count;
const full = SK.run(), src = SK.run({ readSrc: true }), idle = SK.run({ open: false, ask: '「周报」用英文怎么说？', answer: 'Weekly report。' });
// 分块数之和必须等于整段一起数（块的边界正好落在 token 边界上）
for (const r of [full, src, idle]) for (const q of r.reqs) { const whole = tk(q.blocks.map((b) => b[1]).join('')); if (whole !== q.total) throw new Error(`分块 ${q.total} 和整段 ${whole} 不一致`); }
const badLog = SK.LOG.replace('周三 4 h', '周三');
const logs = { ok: SK.LOG, bad: badLog, half: SK.LOG.replace('周五 2 h', '周五 1.5 h') };
console.log(JSON.stringify({
  files: { SKILL: SK.SKILL, BODY: SK.BODY, TEMPLATE: SK.TEMPLATE, SUMPY: SK.SUMPY, LOG: SK.LOG, REPORT: SK.REPORT, LONGASK: SK.LONGASK, DESC: SK.DESC },
  tok: { skill: tk(SK.SKILL.trimEnd()), body: tk(SK.BODY.trimEnd()), entry: tk(SK.entry('weekly-report', SK.DESC)), desc: tk(SK.DESC), template: tk(SK.TEMPLATE.trimEnd()), sumpy: tk(SK.SUMPY.trimEnd()), log: tk(SK.LOG.trimEnd()), out: tk(SK.sumLog(SK.LOG).out), long: tk(SK.LONGASK), short: tk('帮我写这周的周报。'), report: tk(SK.REPORT), sys: tk('<|im_start|>system\n' + SK.SYS), tools: tk(SK.TOOLTEXT), rule: tk(SK.RULE), others: SK.OTHERS.map(([n, d]) => tk(SK.entry(n, d))), ask: tk(SK.user('帮我写这周的周报。')), head: tk(SK.HEAD) },
  catalog: SK.RULE.trimStart() + SK.entry('weekly-report', SK.DESC) + SK.OTHERS.map(([n, d]) => SK.entry(n, d)).join('') + '</available_skills>',
  runs: Object.fromEntries(Object.entries({ full, src, idle }).map(([k, r]) => [k, r.reqs.map((q) => ({ say: q.say, note: q.note, noteTok: q.noteTok, resultTok: q.resultTok, total: q.total, blocks: q.blocks.map(([k, , n]) => [k, n]) }))])),
  logs, sums: Object.fromEntries(Object.entries(logs).map(([k, v]) => [k, SK.sumLog(v)])),
  descLen: [...SK.DESC].length, lint: SK.check(SK.SKILL, 'weekly-report').out,
  versions: SK.VERSIONS.map(([n, d]) => ({ name: n, desc: d, exam: SK.exam(d), fresh: SK.exam(d, SK.FRESH) })),
  route: { lib: SK.LIB, rows: SK.SENT.slice(0, 4).map(([t]) => ({ t, ...SK.route(SK.LIB, t) })), fixed: SK.SENT.slice(0, 4).map(([t]) => ({ t, ...SK.route(SK.LIB.map(([n, d]) => n === 'team-update' ? [n, SK.RIVAL_FIX] : [n, d]), t) })) },
  rival: SK.RIVAL, rivalFix: SK.RIVAL_FIX, need: SK.NEED, penalty: SK.PENALTY, sent: SK.SENT, fresh: SK.FRESH, groups: Object.fromEntries(SK.NAMES.map((g) => [g, SK.GROUPS[g].source])),
}));
