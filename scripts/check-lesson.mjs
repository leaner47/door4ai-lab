// 用法：node scripts/check-lesson.mjs <仓库或 worktree 根目录> <slug> [--no-build] [--shots <目录>]
// 退出码 0 = 全部通过，2 = 有问题（逐条列出），1 = 构建失败。需要本机有 Chrome 或 Playwright 的 chromium。
// 构建 → 起 dist 静态服务 → 检查文章页与实验页（1440×900 浅色、390×844 深色、1512×860 浅色）→ 截图
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, existsSync, statSync, mkdirSync, readdirSync } from 'node:fs';
import { join, extname, resolve } from 'node:path';
import { execFileSync } from 'node:child_process';
const args = process.argv.slice(2);
const ROOT = resolve(args[0]); const slug = args[1];
const noBuild = args.includes('--no-build');
const shotDir = args.includes('--shots') ? resolve(args[args.indexOf('--shots') + 1]) : null;
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
// 不许出现的个人信息关键词以 skill 第 7 节写的那一串为准，这里不另存一份
const PII = new RegExp((readFileSync(join(ROOT, '.claude/skills/write-lesson/SKILL.md'), 'utf8').match(/检索一遍个人信息（`([^`]+)`）/) || [, '(?!)'])[1], 'gi');
const problems = []; const info = [];
const bad = (m) => problems.push(m);
if (!noBuild) { try { execFileSync('npm', ['run', 'build'], { cwd: ROOT, stdio: 'pipe' }); info.push('build ok'); } catch (e) { console.log(String(e.stdout).slice(-3000), String(e.stderr).slice(-3000)); console.log('BUILD FAILED'); process.exit(1); } }
// ---- 源码静态检查 ----
const md = readFileSync(join(ROOT, 'src/content/blog', slug + '.md'), 'utf8');
const lab = (md.match(/^lab:\s*(\S+)/m) || [])[1];
const labFile = lab ? join(ROOT, 'public', lab, 'index.html') : null;
const strip = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/```[\s\S]*?```/g, '');
const lint = (name, s, isMd) => {
  const pii = s.match(PII); if (pii) bad(`${name}: 个人信息 ${[...new Set(pii)]}`);
  const t = isMd ? strip(s) : s;
  for (const [re, why] of [[/<video|class="clip"/g, '还有视频'], [/显然|(?<!容)易得|不难看出|同理可得|略去推导/g, '跳步用语'], [/词元/g, 'token 被翻译'], [/\d\s*(毫秒|微秒|纳秒|公里|千米|赫兹|千克|公斤|瓦特)/g, '单位没用英文缩写'], [/\d+(\.\d+)?\s*秒(?!级)/g, '「N 秒」应写 s'], [/ᵀ|√d|<sub>[^<]*<\/sub>\s*[·×]/g, '纯文本公式']]) {
    const m = t.match(re); if (m) (why === '纯文本公式' ? info : problems).push(`${name}: ${why} ×${m.length} 例 ${JSON.stringify([...new Set(m)].slice(0, 5))}`);
  }
  if (isMd && /\{\{/.test(t)) bad(`${name}: 残留占位符`);
};
lint('文章', md, true); if (labFile) lint('实验页', readFileSync(labFile, 'utf8'), false);
if (/max-width:\s*(68ch|892px)/.test(labFile ? readFileSync(labFile, 'utf8') : '')) bad('实验页给文字设了 max-width');
const figs = (md.match(/<figure class="fig"/g) || []).length, pauses = (md.match(/<details class="pause"/g) || []).length;
info.push(`文章 ${md.length} 字符，图 ${figs}，停一下 ${pauses}`);
for (const m of md.matchAll(/<summary>([\s\S]*?)<\/summary>/g)) if (m[1].includes('$')) bad('summary 里有 $：' + m[1].slice(0, 60));
for (const d of ['public/videos/' + slug, 'manim-src/' + slug]) if (existsSync(join(ROOT, d))) bad(`${d} 还在`);
// ---- 静态服务 ----
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.png': 'image/png', '.woff2': 'font/woff2', '.xml': 'text/xml' };
const srv = createServer((q, r) => { let p = join(ROOT, 'dist', decodeURIComponent(new URL(q.url, 'http://x').pathname)); try { if (statSync(p).isDirectory()) p = join(p, 'index.html'); const b = readFileSync(p); r.writeHead(200, { 'content-type': types[extname(p)] || 'application/octet-stream' }); r.end(b); } catch { r.writeHead(404); r.end('404'); } });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`;
let browser; try { browser = await chromium.launch(); } catch { browser = await chromium.launch({ channel: 'chrome' }); }
const probe = () => {
  const o = { sw: document.documentElement.scrollWidth, iw: innerWidth, kerr: [...document.querySelectorAll('.katex-error')].map((e) => e.textContent.slice(0, 80)), eqOver: [], svgOver: [], svgOut: [], svgTall: [], rawTex: [], n: document.querySelectorAll('.katex').length };
  document.querySelectorAll('.katex-display').forEach((e) => { const box = e.closest('.eq') || e; if (box.scrollWidth > box.clientWidth + 1 && box.clientWidth > 0) o.eqOver.push(e.textContent.slice(0, 60) + ` (${box.scrollWidth}>${box.clientWidth})`); });
  const ign = (e) => !e.checkVisibility || e.checkVisibility();
  document.querySelectorAll('figure svg, .lab svg').forEach((svg, i) => {
    if (svg.parentElement.closest('svg') || svg.closest('.katex,button')) return; const R = svg.getBoundingClientRect(); if (!R.width) return;
    if (R.height > Math.min(innerHeight * .62, 620) + 2) o.svgTall.push(`#${i} ${svg.id || svg.getAttribute('aria-label') || ''} 高 ${Math.round(R.height)}`);
    const ts = [...svg.querySelectorAll('text')].filter((t) => ign(t) && t.textContent.trim() && !t.closest('defs')).map((t) => [t, t.getBoundingClientRect()]).filter(([, r]) => r.width);
    const nm = (svg.id || svg.getAttribute('aria-label') || '#' + i).slice(0, 40);
    for (const [t, r] of ts) if (r.left < R.left - 1.5 || r.right > R.right + 1.5 || r.top < R.top - 2 || r.bottom > R.bottom + 2.5) o.svgOut.push(`${nm}: 「${t.textContent.slice(0, 30)}」出画布`);
    if (ts.length < 260) for (let a = 0; a < ts.length; a++) for (let b = a + 1; b < ts.length; b++) { const p = ts[a][1], q = ts[b][1]; const w = Math.min(p.right, q.right) - Math.max(p.left, q.left), h = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top); if (w > 3 && h > Math.min(p.height, q.height) * .35) o.svgOver.push(`${nm}: 「${ts[a][0].textContent.slice(0, 24)}」×「${ts[b][0].textContent.slice(0, 24)}」`); }
  });
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let nd; while ((nd = w.nextNode())) { if (nd.parentElement.closest('script,style,code,pre,.katex,textarea')) continue; const m = nd.textContent.match(/\\[([][^\n]{0,40}|\\(frac|text|times|cdot|sqrt)[^\n]{0,30}|\$[^$\n]{1,40}\$|\*\*[^*\n]{1,30}\*\*/); if (m) o.rawTex.push(m[0]); }
  for (const k of ['kerr', 'eqOver', 'svgOver', 'svgOut', 'svgTall', 'rawTex']) o[k] = [...new Set(o[k])].slice(0, 12);
  return o;
};
const report = (tag, o) => { if (o.sw > o.iw) bad(`${tag}: 横向滚动 ${o.sw} > ${o.iw}`); if (o.kerr.length) bad(`${tag}: KaTeX 报错 ${o.kerr.join(' | ')}`); if (o.eqOver.length) bad(`${tag}: 公式溢出 ${o.eqOver.join(' | ')}`); if (o.rawTex.length) bad(`${tag}: 未渲染的公式/标记 ${o.rawTex.join(' | ')}`); if (o.svgTall.length) bad(`${tag}: 图高于一屏 62% ${o.svgTall.join(' | ')}`); if (o.svgOut.length) bad(`${tag}: ${o.svgOut.join(' | ')}`); if (o.svgOver.length) bad(`${tag}: 图内文字重叠 ${o.svgOver.join(' | ')}`); };
if (shotDir) mkdirSync(shotDir, { recursive: true });
const infoBy = {};
await Promise.all([[1440, 900, 'light'], [390, 844, 'dark'], [1512, 860, 'light']].map(async ([w, h, scheme]) => {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, colorScheme: scheme, deviceScaleFactor: w < 500 ? 2 : 1 });
  await Promise.all([['文章', `/posts/${slug}/`], ...(lab ? [['实验', lab]] : [])].map(async ([kind, path]) => {
    const pg = await ctx.newPage(); const errs = [];
    pg.on('pageerror', (e) => errs.push('pageerror ' + e.message.slice(0, 200)));
    pg.on('console', (m) => { if (m.type() === 'error' && !/api\/me|cdn-cgi|Failed to load resource/.test(m.text() + m.location().url)) errs.push('console ' + m.text().slice(0, 200)); });
    pg.on('response', (r) => { if (r.status() >= 400 && !/api\/me|cdn-cgi|\/api\//.test(r.url())) errs.push(`${r.status()} ${r.url().replace(base, '')}`); });
    await pg.goto(base + path, { waitUntil: 'load' }); await pg.waitForTimeout(1500);
    const tag = `${kind} ${w}${scheme === 'dark' ? '深' : '浅'}`;
    if (kind === '文章') { await pg.evaluate(() => document.querySelectorAll('details').forEach((d) => (d.open = true))); await pg.waitForTimeout(200); }
    const o = await pg.evaluate(probe); report(tag, o); info.push(`${tag}: scrollWidth ${o.sw}/${o.iw}，katex ${o.n}`);
    if (errs.length) bad(`${tag}: 脚本/资源错误 ${[...new Set(errs)].join(' | ')}`);
    if (shotDir && w !== 1512) {
      const pre = `${kind === '文章' ? 'post' : 'lab'}-${w}`; const step = w < 500 ? 2400 : 1800;
      if (kind === '文章') { let i = 0; for (const f of await pg.$$('.prose figure.fig')) { i++; try { await f.screenshot({ path: join(shotDir, `fig-${w}-${String(i).padStart(2, '0')}.png`) }); } catch {} } }
      // 整页切片：把视口拉高后滚动截图（整页长截图超过 16384 px 会重复拼贴）
      await pg.setViewportSize({ width: w, height: step }); await pg.waitForTimeout(400);
      const [top, H] = await pg.evaluate((k) => { const e = k ? document.querySelector('.post-body') : null; return e ? [e.getBoundingClientRect().top + scrollY, e.scrollHeight] : [0, document.documentElement.scrollHeight]; }, kind === '文章');
      const max = await pg.evaluate(() => document.documentElement.scrollHeight - innerHeight);
      for (let y = 0, i = 1; y < H && i <= 40; y += step, i++) { await pg.evaluate((v) => scrollTo(0, v), Math.min(top + y, Math.max(max, 0))); await pg.waitForTimeout(120); await pg.screenshot({ path: join(shotDir, `${pre}-${String(i).padStart(2, '0')}.png`) }); }
    }
    await pg.close();
  }));
  await ctx.close();
}));
await browser.close(); srv.close();
console.log(info.join('\n')); console.log(problems.length ? `\n问题 ${problems.length} 条：\n- ` + problems.join('\n- ') : '\n全部通过');
process.exit(problems.length ? 2 : 0);
