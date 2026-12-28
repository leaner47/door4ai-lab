// 核对：实验页 CORE 段里的 diff、测试、提交编号，和 toy.py 真跑 git / node 得到的一样
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, '../../public/labs/ai-coding-tools/index.html'), 'utf8');
const T = JSON.parse(readFileSync(join(here, 'toy.json'), 'utf8'));
const core = html.split('/*CORE-START*/')[1].split('/*CORE-END*/')[0];
const C = new Function(core + '\nreturn { gitDiffText, runTests, testText, commitId, aiEdit, lcsTable, splitLines, diffLines, diffStats, posDiff, classify, KINDS, scorePrompt, CALLS7, EX4 };')();
const f = T.files, bad = [];
const eq = (name, a, b) => { if (JSON.stringify(a) !== JSON.stringify(b)) bad.push(`${name}\n  实验页 ${JSON.stringify(a)}\n  真实   ${JSON.stringify(b)}`); };
for (const [k, a, b] of [['diff_try', f.bug, f.try], ['diff_fix', f.bug, f.fix], ['diff_comment', f.bug, f.comment], ['a_diff', f.mine, T.ai2], ['b_diff', f.fix, T.ai2]]) eq(k, C.gitDiffText('score.js', a, b).trimEnd(), T.out[k].out);
for (const [k, s] of [['test_bug', f.bug], ['test_try', f.try], ['test_fix', f.fix], ['a_test', T.ai2]]) eq(k, C.testText(C.runTests(s)), T.out[k].out);
eq('aiEdit', C.aiEdit(f.mine), T.ai2);
let p = null; [f.bug, f.fix, f.mine].forEach((s, i) => { p = C.commitId(s, p, T.msg[i + 1], i + 1); eq('commit ' + (i + 1), p, T.ids[i + 1]); });
eq('lcs 1', C.lcsTable(C.splitLines(f.bug), C.splitLines(f.fix)), T.lcs[0]); eq('lcs 2', C.lcsTable(C.splitLines(f.bug), C.splitLines(f.comment)), T.lcs[1]);
const pos = C.diffStats(C.posDiff(C.splitLines(f.bug), C.splitLines(f.comment))); eq('按位置比', [pos.add, pos.del, pos.same], [6, 5, 0]);
eq('要问几次', [0, 1, 2].map((m) => C.CALLS7.filter((c) => C.KINDS[C.classify(c)].r[m] === 'ask').length), T.asks);
eq('需求打分', [C.scorePrompt(C.EX4[0]).score, C.scorePrompt(C.EX4[1]).score], [0, 4]);
if (bad.length) { console.log('核对不通过：\n' + bad.join('\n')); process.exit(1); }
console.log('实验页与真实输出核对通过');
