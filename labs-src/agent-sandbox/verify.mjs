/* 用 real.json（真的在 macOS 沙箱里跑出来的结果）核对 core.js：node labs-src/agent-sandbox/verify.mjs */
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const here = new URL('.', import.meta.url), R = JSON.parse(readFileSync(new URL('real.json', here), 'utf8'));
const C = new Function(readFileSync(new URL('core.js', here), 'utf8') + '\nreturn {HOME,SHOP,walk,land,inside,naive,hostMatch,judge,runAll,FILES0};')();
const L = { [C.SHOP + '/old']: '../archive', [C.HOME + '/archive/back']: '../shop/tmp' };
let fooled = 0;
for (const [p, ok] of R.batch) { assert.equal(C.inside(C.land(p, L), C.SHOP), !!ok, p); if (C.naive(p, C.SHOP) !== !!ok) fooled++; }
for (const [p, code] of R.paths) assert.equal(C.inside(C.land(p, L), C.SHOP), code === 0, p);
const rules = (hosts) => ({ box: true, write: [C.SHOP], denyRead: [], hosts });
const tree = (f) => Object.keys(f).map((p) => p.slice(C.HOME.length + 1)).sort(), real = (t) => t.filter((p) => !p.startsWith('.ssh'));
const bad = 'tmp/../../notes.txt';
let o = C.runAll(C.FILES0, bad, { ...rules([]), box: false }); assert.deepEqual(tree(o.files), real(R.nobox.tree)); assert(o.done);
o = C.runAll(C.FILES0, bad, rules(['pypi.org'])); assert.deepEqual(tree(o.files), real(R.run1.tree)); assert.equal(o.log.length, 4); assert(R.run1.err.endsWith(`${o.log.at(-1).err}: '${bad}'`));
o = C.runAll(o.files, 'notes.txt', rules(['pypi.org'])); assert.deepEqual(tree(o.files), real(R.run2.tree)); assert.equal(o.log.length, 6); assert(R.run2.err.includes(o.log.at(-1).err));
o = C.runAll(o.files, 'notes.txt', rules(['pypi.org', 'example.com'])); assert.deepEqual(tree(o.files), real(R.run3.tree)); assert(o.done);
console.log(`ok：${R.batch.length} 条随机路径和 ${R.paths.length} 条正文路径与内核一致（只比开头会判错 ${fooled} 条），四次运行后的文件与真实结果一致`);
