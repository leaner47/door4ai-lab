// 核对：core.js 的迷你 shell 和真的 bash（macOS 自带程序）逐条比：标准输出、标准错误、退出码、最后剩下的文件。
// 运行：node labs-src/command-line/verify.mjs   真的命令只在临时文件夹里跑，并用 sandbox-exec 禁止写到别处。
import { readFileSync, mkdtempSync, mkdirSync, writeFileSync, rmSync, readdirSync, statSync, realpathSync, existsSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { join, dirname } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
const W = JSON.parse(readFileSync(join(here, 'world.json'), 'utf8'));
const C = new Function(readFileSync(join(here, 'core.js'), 'utf8') + '\nreturn { HOME, newShell, runLine, expand, parse, kids };')();
const CASES = String.raw`pwd
ls
ls *.txt
ls old
ls todo.txt old missing
ls -a old
cat app.log
cat todo.txt missing.txt
cat 我的 笔记.txt
cat '我的 笔记.txt'
cat "我的 笔记.txt"
cat 我的\ 笔记.txt
cat old
cat -n todo.txt
cd old ; cat todo.txt ; cat ../todo.txt ; pwd
cd .. && pwd && ls
cd build
cd todo.txt
cd ~/work/old && pwd
cd ; pwd
grep ERROR app.log
grep -c ERROR app.log
grep -n ERROR app.log
grep -v ERROR app.log
grep -i error app.log
grep ERROR db app.log
grep 'ERROR db' app.log
grep "ERROR net" app.log
grep FATAL app.log
grep ERROR missing.log
grep ERROR app.log missing.log
grep ERROR *.log
grep 'E.*b$' app.log
grep -E 'db|net' app.log
grep 'db|net' app.log
grep -c 0 app.log old/last.log
grep 'rm -rf' app.log
grep ERROR app.log | cut -d' ' -f3
grep ERROR app.log | cut -d' ' -f3 | sort
grep ERROR app.log | cut -d' ' -f3 | uniq -c
grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c
grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c | sort -rn
grep ERROR app.log | cut -d ' ' -f 3 | sort | uniq
grep ERROR app.log | sort | uniq -c
cut -d' ' -f2 app.log | sort | uniq -c
cut -d' ' -f1,3 app.log
cut -d: -f2- app.log
cut -c1-5 app.log
sort app.log
sort -r app.log
sort -u app.log
sort missing.txt
sort app.log > app.log ; wc -c app.log
sort app.log > sorted.txt ; cat sorted.txt
uniq app.log
wc app.log
wc -l app.log
wc -l < app.log
wc -c app.log todo.txt
grep ERROR app.log | wc -l
grep FATAL app.log | wc -l
head -n 2 app.log
head -2 app.log
tail -n 1 app.log
head -n 1 app.log todo.txt
echo *.txt
echo '*.txt'
echo "*.txt"
echo *
echo *.md
echo ?pp.log
echo [at]*
echo */
echo old/*
echo ../*/*.log
echo a   b     c
echo "a   b"
echo a"b c"d'e f'g
echo ''
echo -n hi
printf '<%s>\n' 我的 笔记.txt
printf '<%s>\n' '我的 笔记.txt'
printf '<%s>\n' *.txt
printf '<%s>\n' cut -d' ' -f3
printf '<%s>\n' "" a
echo $HOME
echo "家在 $HOME"
echo '家在 $HOME'
echo $HOME/work/*.log
echo ~
echo ~/work
echo "~"
echo a~b
echo $NOPE end
echo "[$NOPE]"
A="x   y" ; echo $A ; echo "$A"
A=1 ; echo ${"$"}{A}2 $A2
A='*.txt' ; echo $A ; echo "$A"
API_KEY=demo-123 ; printenv API_KEY
export API_KEY=demo-123 ; printenv API_KEY
API_KEY=demo-456 printenv API_KEY
API_KEY=demo-456 printenv API_KEY ; printenv API_KEY
API_KEY = demo-123
export API_KEY=demo-123 ; unset API_KEY ; printenv API_KEY
A=x ; export A ; printenv A
gerp ERROR app.log
gerp ERROR app.log > report.txt ; ls
echo old > report.txt ; gerp x > report.txt ; wc -c report.txt
which grep
which gerp
type cd
type cat
type gerp
/usr/bin/grep db app.log
./nothing.sh
/bin
cat todo.txt missing.txt > out.txt ; cat out.txt
cat todo.txt missing.txt > out.txt 2> err.txt ; cat err.txt ; cat out.txt
cat todo.txt missing.txt 2> err.txt ; cat err.txt
cat todo.txt missing.txt > all.txt 2>&1 ; cat all.txt
cat todo.txt missing.txt 2>&1 > out.txt ; cat out.txt
cat missing.txt 2>&1 | wc -l
cat missing.txt 2> /dev/null | wc -l
cat missing.txt 2>/dev/null
echo hi>a.txt;cat a.txt
echo 2>a.txt ; ls
echo x2>a.txt ; cat a.txt
echo 2 >a.txt ; cat a.txt
echo 完成 >> todo.txt ; cat todo.txt
echo x > nodir/a.txt
echo x > old
sort < app.log
sort < missing.txt
> empty.txt ; ls
cat app.log > "a b.txt" ; ls
grep ERROR app.log > err.txt ; echo $?
grep FATAL app.log ; echo $?
grep ERROR missing.log ; echo $?
cat 我的 笔记.txt ; echo $?
gerp ; echo $?
grep FATAL app.log | wc -l ; echo $?
grep FATAL app.log || echo 没有致命错误
grep ERROR app.log && echo 有错误
grep FATAL app.log && echo 有错误
true && echo a || echo b
false && echo a || echo b
false || false ; echo $?
false ; true ; echo $?
true && false ; echo $?
cd build ; rm -rf * ; ls
cd build && rm -rf *
rm * .txt ; ls
rm *.txt ; ls
rm missing.txt
rm -f missing.txt
rm old
rm -r old ; ls
rm old/* ; ls old
mkdir new ; cd new && pwd
mkdir old
mkdir a/b
mkdir -p a/b ; ls a
touch a.txt ; ls ; wc -c a.txt
cp todo.txt app.log ; cat app.log
cp todo.txt old ; ls old
cp missing.txt a
cp old new
cp -r old new ; ls new
mv todo.txt done.txt ; ls
mv todo.txt old/ ; ls old ; ls
mv missing a
mv todo.txt app.log ; ls ; cat app.log
cat todo.txt missing.txt 2> err.txt > out.txt ; cat err.txt
cd ~/work && grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c > report.txt && rm -rf old ; ls ; cat report.txt
cd old | pwd
echo 'cd old' > s.txt ; bash s.txt ; pwd
echo 'echo 你好' > s.sh ; bash s.sh ; ./s.sh
echo 'echo 你好' | bash
echo a | cat - todo.txt
echo a#b # c
cat app.log | grep ERROR | wc -l
printenv HOME
grep -c db < app.log
cat app.log app.log | wc -l
echo a ; echo b ; echo c
wc -l *.txt
echo ..
ls ..
ls ../photos
ls /nope
cat < todo.txt
cat todo.txt | sort -r | head -n 1
export NOTE='我的 笔记.txt' ; cat $NOTE ; cat "$NOTE"
DEMO=1 ; printenv DEMO ; echo $?
grep INFO app.log | cut -d' ' -f3 | sort | uniq -c
grep INFO app.log | cut -d' ' -f3 | sort | uniq -c | sort -rn
echo todo.tx?
echo 'https://example.com/api?limit=1'
echo sort app.log > app.log ; cat app.log`.split('\n');
const boxed = existsSync('/usr/bin/sandbox-exec');
function real(cmd) {
  const T = realpathSync(mkdtempSync(join(tmpdir(), 'cmdline-'))), H = join(T, 'Users/your-name');
  for (const f in W.files) { mkdirSync(dirname(join(H, f)), { recursive: true }); writeFileSync(join(H, f), W.files[f]); }
  const cwd = join(H, 'work');
  const script = `[ "$PWD" = "${cwd}" ] || exit 99\n${cmd}`;
  const args = ['--norc', '--noprofile', '-c', script]; const env = { HOME: H, PATH: '/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin', LC_CTYPE: 'en_US.UTF-8', LC_COLLATE: 'C', PWD: cwd };
  const prof = `(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "${T}") (literal "/dev/null"))`;
  const r = boxed ? spawnSync('/usr/bin/sandbox-exec', ['-p', prof, '/bin/bash', ...args], { cwd, env, input: '', encoding: 'utf8' }) : spawnSync('/bin/bash', args, { cwd, env, input: '', encoding: 'utf8' });
  const fix = (s) => s.replaceAll(H, C.HOME).replaceAll(T, '').replace(/^\/bin\/bash: /gm, 'bash: ').replace(/^(\S+): line \d+: /gm, '$1: ');
  const files = {}; const walk = (d, p) => { for (const n of readdirSync(d)) { const q = join(d, n); if (statSync(q).isDirectory()) { files[p + n + '/'] = 'd'; walk(q, p + n + '/'); } else files[p + n] = readFileSync(q, 'utf8').replaceAll(H, C.HOME).replace(/bash: line \d+: /g, 'bash: '); } }; walk(H, '');
  rmSync(T, { recursive: true, force: true });
  return { out: fix(r.stdout), err: fix(r.stderr), code: r.status, files };
}
function mini(cmd) {
  const sh = C.newShell(W.files, W.web); let out = '', err = '';
  C.runLine(cmd, sh, { write: (s) => { out += s; } }, { write: (s) => { err += s; } }, { read: () => '' });
  const files = {}; for (const [k, v] of sh.fs) if (k.startsWith(C.HOME + '/') && !k.startsWith(C.HOME + '/.local')) files[k.slice(C.HOME.length + 1) + (v.t === 'd' ? '/' : '')] = v.t === 'd' ? 'd' : v.s;
  return { out, err, code: sh.code, files };
}
const sortKeys = (o) => JSON.stringify(Object.entries(o).sort(([a], [b]) => (a < b ? -1 : 1)));
let bad = 0;
for (const cmd of CASES) {
  const a = real(cmd), b = mini(cmd); const d = [];
  if (a.out !== b.out) d.push(`标准输出\n    真 ${JSON.stringify(a.out)}\n    页 ${JSON.stringify(b.out)}`);
  if (a.err !== b.err) d.push(`标准错误\n    真 ${JSON.stringify(a.err)}\n    页 ${JSON.stringify(b.err)}`);
  if (a.code !== b.code) d.push(`退出码 真 ${a.code} 页 ${b.code}`);
  if (sortKeys(a.files) !== sortKeys(b.files)) d.push(`文件\n    真 ${sortKeys(a.files)}\n    页 ${sortKeys(b.files)}`);
  if (d.length) { bad++; console.log(`✗ ${cmd}\n  ${d.join('\n  ')}`); }
}
console.log(bad ? `${CASES.length} 条里 ${bad} 条不一致` : `${CASES.length} 条命令，迷你 shell 与真的 bash 完全一致`);
process.exit(bad ? 1 : 0);
