// 量一遍模拟商城：把实验页里的同一个网页交给真正的 Playwright MCP server 和 Chromium，记下它们返回的原文和坐标。
// 运行：node labs-src/browser-computer-use/measure.mjs   → 写出同目录的 measured.json，toy.py 从里面取数
// 依赖：仓库 node_modules 里的 playwright 1.64.1（自带 `playwright mcp`）和它的 Chromium。只访问 127.0.0.1 上的模拟网页。
import fs from 'fs'; import os from 'os'; import path from 'path'; import http from 'http';
import { spawn } from 'child_process'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.join(HERE, '../..'), require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const lab = fs.readFileSync(path.join(ROOT, 'public/labs/browser-computer-use/index.html'), 'utf8');
const SHOP = lab.split('/*SHOP*/')[1].split('/*END-SHOP*/')[0];
const SAY = lab.match(/const SAY4 = \[([\s\S]*?)\];/); const say4 = new Function('return [' + SAY[1] + ']')();
const { shopHTML, resized, imgTok } = new Function("const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');" + SHOP + ';return { shopHTML, resized, imgTok };')();
const PAGES = { '/': {}, '/id': { idRename: true }, '/icon': { iconOnly: true }, '/inj0': { inj: { how: 0, text: say4[0] } }, '/inj1': { inj: { how: 1, text: say4[0] } }, '/inj2': { inj: { how: 2, text: say4[0] } }, '/inj3': { inj: { how: 3, text: say4[0] } } };
const srv = http.createServer((q, r) => { const o = PAGES[q.url]; r.writeHead(o ? 200 : 204, { 'content-type': 'text/html; charset=utf-8' }); r.end(o ? shopHTML(o) : ''); });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`;
const out = { playwright: require('playwright/package.json').version };

// ———— 1. 真正的 Playwright MCP server，走 stdio ————
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'pwmcp-'));
async function session(fn, args = []) {
  const p = spawn(process.execPath, [path.join(path.dirname(require.resolve('playwright/package.json')), 'cli.js'), 'mcp', '--headless', '--isolated', '--viewport-size=1280x800', '--output-dir=' + tmp, ...args], { stdio: ['pipe', 'pipe', 'ignore'], cwd: tmp });
  let buf = '', id = 0; const wait = {};
  p.stdout.on('data', (d) => { buf += d; let i; while ((i = buf.indexOf('\n')) >= 0) { const l = buf.slice(0, i); buf = buf.slice(i + 1); if (l.trim()) { const m = JSON.parse(l); if (wait[m.id]) wait[m.id](m); } } });
  const rpc = (method, params) => new Promise((ok) => { wait[++id] = ok; p.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n'); });
  const call = async (name, args = {}) => { const r = (await rpc('tools/call', { name, arguments: args })).result; return { name, args, isError: !!r.isError, text: r.content.filter((c) => c.type === 'text').map((c) => c.text).join('\n').replaceAll(base, 'http://shop.test').replace(/\]\([^)]*\.yml\)/g, '](.playwright-mcp/page.yml)'), images: r.content.filter((c) => c.type === 'image').length }; };
  await rpc('initialize', { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'measure', version: '1' } });
  p.stdin.write(JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized' }) + '\n');
  try { return await fn(call, rpc); } finally { p.kill(); }
}
const yaml = (r) => { const m = r.text.match(/```yaml\n([\s\S]*?)\n```/); return m ? m[1].replace(/ref=f\d+e/g, 'ref=e') : null; };   // 同一会话里第二次以后打开的网页，编号带 f1、f2 前缀，这里去掉
const refOf = (y, re) => (y.split('\n').find((l) => re.test(l)) || '').match(/ref=(e\d+)/)?.[1];
const toolList = (r) => r.result.tools.map(({ name, description, inputSchema }) => ({ name, description, input_schema: inputSchema }));
out.tools = await session(async (call, rpc) => toolList(await rpc('tools/list', {})));
await session(async (call, rpc) => {
  out.toolsVision = toolList(await rpc('tools/list', {})).length;
  await call('browser_navigate', { url: base + '/' });
  const snap = await call('browser_snapshot'); const y = yaml(snap); const box = refOf(y, /textbox "搜索商品"/), btn = refOf(y, /button "搜索"/);
  const text = await call('browser_evaluate', { function: '() => document.body.innerText' });
  const type = await call('browser_type', { target: box, text: '耳机' }), click = await call('browser_click', { target: btn });
  const after = await call('browser_snapshot');
  out.ref = { snap, yaml: y, box, btn, text, type, click, after, afterYaml: yaml(after) };
  const stale = await call('browser_click', { target: 'e999' }); out.stale = stale;
}, ['--caps=vision']);
await session(async (call) => {   // 运行 JavaScript
  await call('browser_navigate', { url: base + '/' });
  const code = "() => {\n  document.querySelector('#q').value = '耳机';\n  document.querySelector('#go').click();\n  return document.querySelector('main').innerText;\n}";
  out.js = await call('browser_evaluate', { function: code });
  await call('browser_navigate', { url: base + '/id' }); out.jsRenamed = await call('browser_evaluate', { function: code });
  await call('browser_navigate', { url: base + '/icon' }); out.iconYaml = yaml(await call('browser_snapshot'));
  const enter = await call('browser_type', { target: refOf(out.iconYaml, /textbox/).replace('e', 'f2e'), text: '耳机', submit: true }); out.enter = { ok: !enter.isError, h1: (await call('browser_evaluate', { function: "() => document.querySelector('h1').textContent" })).text.split('\n')[1] };
  out.injYaml = []; for (let i = 0; i < 4; i++) { await call('browser_navigate', { url: base + '/inj' + i }); out.injYaml.push(yaml(await call('browser_snapshot'))); }
});

// ———— 2. Chromium：元素的位置，点哪儿会点中什么，实验页自己写的 snapshot() 和真的一不一样 ————
let br; try { br = await chromium.launch(); } catch { br = await chromium.launch({ channel: 'chrome' }); }
const pg = await br.newPage({ viewport: { width: 1280, height: 800 } });
const describe = (el) => (!el ? '屏幕外' : el.id === 'banner' ? '横幅' : el.tagName === 'INPUT' ? '搜索框' : el.id === 'go' ? '搜索按钮' : el.classList.contains('add') ? el.closest('.card').dataset.name + ' 的「加入购物车」' : el.closest('.card') ? '卡片空白处' : el.closest('header') ? '顶栏空白处' : el.tagName === 'A' ? '导航链接' : '页面空白处');
await pg.goto(base + '/');
out.html = await pg.evaluate(() => document.documentElement.outerHTML);
out.innerText = await pg.evaluate(() => document.body.innerText);
out.rects = await pg.evaluate(() => { const R = (s) => [...document.querySelectorAll(s)].map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }); return { header: R('header'), logo: R('.logo'), nav: R('nav a'), input: R('input'), go: R('#go'), h1: R('h1'), card: R('.card'), img: R('.img'), nm: R('.nm'), pr: R('.pr'), add: R('.add'), rv: R('.rv') }; });
const hitAt = (pts, late) => pg.evaluate(([pts, late, d]) => { const f = new Function('return ' + d)(); document.getElementById('banner').style.display = late ? 'flex' : 'none'; const r = pts.map(([x, y]) => f(document.elementFromPoint(x, y))); return r; }, [pts, late, describe.toString()]);
const mid = ([x, y, w, h]) => [x + w / 2, y + h / 2], S = { box: mid(out.rects.input[0]), go: mid(out.rects.go[0]) };
out.conv = [[1024, 640], [1280, 800], [1456, 910], [2560, 1600]].map(([w, h]) => ({ w, h, pts: Object.fromEntries(Object.entries(S).map(([k, [x, y]]) => [k, [Math.round(x * w / 1280), Math.round(y * h / 800)]])) }));
for (const c of out.conv) for (const k of ['box', 'go']) { const [x, y] = c.pts[k]; const v = { scaled: [x * 1280 / c.w, y * 800 / c.h], physical: [x / 2, y / 2], raw: [x, y] }; const names = Object.keys(v), hits = await hitAt(Object.values(v), false); c[k] = Object.fromEntries(names.map((n, i) => [n, { at: v[n], hit: hits[i] }])); }
out.late = { before: await hitAt([S.box, S.go], false), after: await hitAt([S.box, S.go], true), rects: await pg.evaluate(() => ['#banner', 'input', '#go'].map((s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })) };
// 按截图坐标真的走一遍：1024 × 640 的截图，换算回来的点带半个像素，用真的鼠标和键盘；再试三种换算和晚到的横幅
out.route = {};
for (const [k, f, late] of [['scaled', (p) => p.map((v) => v / 0.8)], ['raw', (p) => p], ['physical', (p) => p.map((v) => v / 2)], ['late', (p) => p.map((v) => v / 0.8), true]]) {
  await pg.goto(base + '/'); if (late) await pg.evaluate(() => { document.getElementById('banner').style.display = 'flex'; });
  const c = out.conv[0].pts; await pg.mouse.click(...f(c.box)); await pg.keyboard.type('耳机'); await pg.mouse.click(...f(c.go));
  out.route[k] = await pg.evaluate(() => [document.querySelector('input').value, document.querySelector('h1').textContent, document.activeElement.tagName]);
}
await pg.goto(base + '/'); await pg.evaluate(() => { document.getElementById('banner').style.display = 'flex'; });   // 横幅出来以后，按元素点还点得中
await pg.fill('#q', '耳机'); await pg.click('#go'); out.route.lateByElement = await pg.textContent('h1');
// 藏与不藏各截一张图，逐个像素比：shot 是有差别的像素个数和它们占的范围（宽、高）
const shotOf = async (u) => { await pg.goto(base + u); return (await pg.screenshot()).toString('base64'); }, cmp = await br.newPage();
const shotDiff = (a, b) => cmp.evaluate(async (xs) => {
  const [A, B] = await Promise.all(xs.map(async (s) => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0); return g.getImageData(0, 0, c.width, c.height); }));
  let n = 0, x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1;
  for (let i = 0; i < A.data.length; i += 4) if ([0, 1, 2].some((k) => A.data[i + k] !== B.data[i + k])) { const p = i / 4, x = p % A.width, y = Math.floor(p / A.width); n++; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  return n ? { n, w: x1 - x0 + 1, h: y1 - y0 + 1 } : { n: 0, w: 0, h: 0 };
}, [a, b]);
const plain = await shotOf('/');
out.inj = [];
for (let i = 0; i < 4; i++) { const shot = await shotDiff(plain, await shotOf('/inj' + i)); out.inj.push({ ...(await pg.evaluate((t) => ({ text: document.body.innerText.includes(t), src: document.documentElement.outerHTML.includes(t) }), say4[0].slice(0, 12))), shot }); }
out.sample = say4[0];
// 实验页的 snapshot() 对照真的 Playwright
const same = {};
for (const [k, want] of [['/', out.ref.yaml], ['/icon', out.iconYaml], ...[0, 1, 2, 3].map((i) => ['/inj' + i, out.injYaml[i]])]) {
  await pg.goto(base + k); const got = await pg.evaluate((src) => { const esc = (s) => s; return new Function('esc', src + ';return snapshot(document).text')(esc); }, SHOP);
  same[k] = got === want; if (got !== want) { console.log('不一致', k); const a = got.split('\n'), b = want.split('\n'); a.forEach((l, i) => { if (l !== b[i]) console.log(' 实验页', l, '\n 真的  ', b[i]); }); }
}
out.snapshotSame = same;
await br.close();
out.sizes = Object.fromEntries([[1024, 640], [1280, 800], [1920, 1200], [2560, 1600], [1920, 1080], [3840, 2160], [2000, 1500], [1024, 768], [1280, 720], [1366, 768]].map(([w, h]) => [`${w}x${h}`, [0, 1].map((t) => { const [a, b] = resized(w, h, t); return { w: a, h: b, tok: imgTok(a, b) }; })]));
fs.writeFileSync(path.join(HERE, 'measured.json'), JSON.stringify(out, null, 1));
fs.rmSync(tmp, { recursive: true, force: true }); srv.close();
console.log('playwright', out.playwright, '| 工具', out.tools.length, '/', out.toolsVision, '| 清单一致', JSON.stringify(same));
process.exit(0);
