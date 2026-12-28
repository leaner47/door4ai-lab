/* 真的跑一遍：在临时文件夹里建出文章里的小项目，用真的 Node 进程、curl、bash 和转发器把关键结论各跑一次，写出 real.json。
   运行：node labs-src/deployment/real_run.mjs   （约 40 s；要有 node、curl、bash、python3；机器不同，个别措辞和时间会不一样）
   本机的内网地址写进结果前换成文章里的 192.168.1.10，端口换成 3000，临时路径去掉。 */
import { createRequire } from 'node:module';
import { mkdtempSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { spawn, spawnSync } from 'node:child_process';
import { createServer, request } from 'node:http';
import { networkInterfaces, tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = dirname(fileURLToPath(import.meta.url));
const C = createRequire(import.meta.url)('./core.cjs');
const dir = mkdtempSync(join(tmpdir(), 'deploy-'));
const lan = Object.values(networkInterfaces()).flat().find((i) => i && i.family === 'IPv4' && !i.internal)?.address;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const freePort = () => new Promise((ok) => { const s = createServer().listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => ok(p)); }); });
const clean = (s, port) => { let t = String(s); if (lan) t = t.replaceAll(lan, '192.168.1.10'); if (port) t = t.replaceAll(String(port), '3000'); return t.replaceAll(dir, '…').trimEnd(); };
/* ———— 小项目 ———— */
const SERVER = C.SERVER_JS + `
// BOOT_MS 用来模拟启动要做的准备（读文件、连数据库）
await new Promise((ok) => setTimeout(ok, +(process.env.BOOT_MS ?? 0)));
createServer((req, res) => {
  if (req.url === '/key') return res.end(key);
  res.end(process.env.VERSION ?? 'ok');
}).listen(port, host, () => console.log(\`在 \${host}:\${port} 等着\`));
`;
writeFileSync(join(dir, 'server.js'), SERVER);
writeFileSync(join(dir, 'limit.js'), C.LIMIT_JS);
writeFileSync(join(dir, 'package.json'), JSON.stringify({ name: 'guestbook', version: '1.0.0', type: 'module', scripts: { test: 'node test.js', build: 'echo build-ran' } }, null, 2));
writeFileSync(join(dir, 'test.js'), `import { canPolish } from './limit.js';
let bad = 0;
function check(name, got, want) {
  const ok = got === want;
  if (!ok) bad++;
  console.log(ok ? '✓ ' + name : \`✗ \${name}（应该是 \${want}，得到 \${got}）\`);
}
${C.TESTS.map(([n, x, w]) => `check('${n}', canPolish(${x.length > 100 ? `'好'.repeat(${x.length})` : `'${x}'`}), ${w});`).join('\n')}
process.exit(bad ? 1 : 0);
`);
const kids = [];
const start = (env, args = ['server.js']) => { const p = spawn('node', args, { cwd: dir, env: { PATH: process.env.PATH, HOME: process.env.HOME, ...env } }); p.log = ''; p.stdout.on('data', (d) => (p.log += d)); p.stderr.on('data', (d) => (p.log += d)); kids.push(p); return p; };
const curl = (url) => { const r = spawnSync('curl', ['-sS', '--noproxy', '*', '-m', '5', url], { encoding: 'utf8' }); return { code: r.status, text: (r.stdout + r.stderr).trim() }; };
const out = { node: process.version };

/* ———— 1. 谁能连上 ———— */
{
  const p = await freePort(); const none = curl(`http://localhost:${p}`);
  const a = start({ API_KEY: C.KEY, PORT: p }); await sleep(900);
  const a1 = curl(`http://127.0.0.1:${p}`), a2 = lan ? curl(`http://${lan}:${p}`) : null; a.kill(); await sleep(200);
  const f = (x) => x && { code: x.code, text: clean(x.text, p) };
  out.listen = { none: f(none), loop_self: f(a1), loop_lan: f(a2), log_loop: clean(a.log, p) };   // 不实测 0.0.0.0：会惊动系统防火墙弹窗
}
/* ———— 2. 环境变量 ———— */
{
  const r = spawnSync('node', ['server.js'], { cwd: dir, env: { PATH: process.env.PATH }, encoding: 'utf8' });
  const p = await freePort(); writeFileSync(join(dir, '.env'), `API_KEY=${C.KEY}\nPORT=${p}\n`);
  const e = start({}, ['--env-file=.env', 'server.js']); await sleep(900); const e1 = curl(`http://127.0.0.1:${p}/key`);
  writeFileSync(join(dir, '.env'), `API_KEY=sk-demo-5678\nPORT=${p}\n`); await sleep(300); const e2 = curl(`http://127.0.0.1:${p}/key`);   // 改了文件，没有重启
  e.kill(); await sleep(200); const e4 = start({}, ['--env-file=.env', 'server.js']); await sleep(900); const e3 = curl(`http://127.0.0.1:${p}/key`); e4.kill();
  out.env = { missing: { code: r.status, text: r.stderr.trim() }, file: e1.text, edited_no_restart: e2.text, restarted: e3.text };
}
/* ———— 3. 流水线：测试没过就停；接了管道就停不住 ———— */
{
  const sh = (s) => { const r = spawnSync('bash', ['-c', s], { cwd: dir, encoding: 'utf8', env: { PATH: process.env.PATH, HOME: process.env.HOME } }); return { code: r.status, text: clean(r.stdout + r.stderr) }; };
  const good = sh('npm test --silent');
  writeFileSync(join(dir, 'limit.js'), C.LIMIT_JS.replace('<= 200', '>= 200'));
  const bad = sh('npm test --silent'), chain = sh('npm test --silent && npm run build --silent');
  writeFileSync(join(dir, 'ci.sh'), 'npm test --silent\nnpm run build --silent\n'); writeFileSync(join(dir, 'ci2.sh'), 'npm test --silent | tail -n 1\nnpm run build --silent\n');
  const run = (a) => { const r = spawnSync('bash', a, { cwd: dir, encoding: 'utf8', env: { PATH: process.env.PATH, HOME: process.env.HOME } }); return { code: r.status, built: r.stdout.includes('build-ran'), text: clean(r.stdout) }; };
  out.ci = { good, bad, chain, e: run(['-e', 'ci.sh']), e_pipe: run(['-e', 'ci2.sh']), e_pipefail: run(['--noprofile', '--norc', '-eo', 'pipefail', 'ci2.sh']) };
  writeFileSync(join(dir, 'limit.js'), C.LIMIT_JS);
}
/* ———— 4. 改表：真的 SQLite ———— */
{
  const py = `
import sqlite3, json
def db():
    c = sqlite3.connect(':memory:'); c.execute('CREATE TABLE messages(id INTEGER PRIMARY KEY, name TEXT, body TEXT)')
    c.executemany('INSERT INTO messages(name, body) VALUES(?, ?)', [('小陈','求拍摄地点'),('小林','照片拍得真好！')]); return c
def t(c, q, *a):
    try: return [list(r) for r in c.execute(q, a)]
    except sqlite3.OperationalError as e: return str(e)
R = {}
c = db(); c.execute('ALTER TABLE messages RENAME COLUMN body TO original'); c.execute('ALTER TABLE messages ADD COLUMN polished TEXT')
R['rename_v2_read'] = t(c, 'SELECT name, body FROM messages'); R['rename_v2_write'] = t(c, 'INSERT INTO messages(name, body) VALUES(?, ?)', 'a', 'b'); R['rename_v3_read'] = t(c, 'SELECT name, original, polished FROM messages')
c = db(); c.execute('ALTER TABLE messages ADD COLUMN polished TEXT'); t(c, 'INSERT INTO messages(name, body, polished) VALUES(?, ?, ?)', '小周', '晚霞好看', None)
R['add_v2_read'] = t(c, 'SELECT name, body FROM messages'); R['add_v2_write'] = t(c, 'INSERT INTO messages(name, body) VALUES(?, ?)', 'a', 'b'); R['add_v3_read'] = t(c, 'SELECT name, body, polished FROM messages')
R['version'] = sqlite3.sqlite_version
print(json.dumps(R, ensure_ascii=False))`;
  out.sql = JSON.parse(spawnSync('python3', ['-c', py], { encoding: 'utf8' }).stdout);
}
/* ———— 5. 真的换一次版本：每秒 5 个请求，新版本启动要 8 s ———— */
const BOOT = 8000, R = 5;
const ask = (port, path = '/') => new Promise((ok) => { const q = request({ host: '127.0.0.1', port, path, agent: false, timeout: 3000 }, (r) => { let s = ''; r.on('data', (d) => (s += d)); r.on('end', () => ok({ status: r.statusCode, body: s })); }); q.on('error', () => ok({ status: 502, body: '' })); q.on('timeout', () => q.destroy()); q.end(); });
async function release({ n, health, boots }) {
  const ports = []; for (let i = 0; i < n; i++) ports.push(await freePort());
  const env = (i, v, boot) => ({ API_KEY: C.KEY, PORT: ports[i], VERSION: v, BOOT_MS: boot });
  const old = ports.map((_, i) => start(env(i, 'v1', 0))); await sleep(1200);
  const pool = new Set(ports); let rr = 0;
  const fwd = createServer(async (q, r) => { const up = [...pool]; const a = up.length ? await ask(up[rr++ % up.length]) : { status: 502, body: '' }; r.writeHead(a.status); r.end(a.body); });
  await new Promise((ok) => fwd.listen(0, '127.0.0.1', ok)); const front = fwd.address().port;
  const res = []; const t0 = performance.now() + 1100; const wait = [];
  const total = (n === 1 || !health ? 12 : 20) * R;      // 从换版本前 1 s 开始，一个一个发；每个请求排在两个整格的中间
  for (let i = -R; i < total; i++) wait.push((async () => { const at = ((i + .5) / R) * 1000; await sleep(Math.max(0, t0 + at - performance.now())); const a = await ask(front); res.push({ t: at / 1000, s: a.status, v: a.body }); })());
  await sleep(Math.max(0, t0 - performance.now()));
  let upAt = null;                                       // 新版本实际隔了多久才真的开始收请求（设定的 8 s 再加上进程自己启动的时间）
  for (let i = 0; i < n; i++) {
    if (n > 1) pool.delete(ports[i]);
    old[i].kill('SIGKILL'); await new Promise((ok) => (old[i].exitCode !== null || old[i].signalCode ? ok() : old[i].once('exit', ok)));
    const e = env(i, 'v2', BOOT); if (!boots) delete e.API_KEY; start(e);
    if (!health) { pool.add(ports[i]); if (i === n - 1) (async () => { while (upAt === null) { if ((await ask(ports[i])).status === 200) upAt = (performance.now() - t0) / 1000; else await sleep(20); } })(); continue; }
    const by = performance.now() + 12000; let up = false;
    while (performance.now() < by) { if ((await ask(ports[i])).status === 200) { up = true; break; } await sleep(250); }
    if (!up) break; pool.add(ports[i]);
  }
  await Promise.all(wait); fwd.close();
  return { sent: res.length, fail: res.filter((q) => q.s !== 200).length, v1: res.filter((q) => q.v === 'v1').length, v2: res.filter((q) => q.v === 'v2').length, up: upAt && +upAt.toFixed(2) };
}
{
  const [stop, roll, nohealth, dead] = await Promise.all([release({ n: 1, health: false, boots: true }), release({ n: 2, health: true, boots: true }), release({ n: 2, health: false, boots: true }), release({ n: 2, health: true, boots: false })]);
  out.release = { stop, roll, nohealth, dead };
}
kids.forEach((k) => { try { k.kill('SIGKILL'); } catch {} });
rmSync(dir, { recursive: true, force: true });
writeFileSync(join(HERE, 'real.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify(out, null, 1));
process.exit(0);
