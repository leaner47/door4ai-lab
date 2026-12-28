/* 迷你 harness：文章（toy.py 经 run.mjs 调用）和实验 00 / 03 / 04 用的是同一份代码。
   改这里之后重跑 python3 labs-src/agent-harness/toy.py，它会把本文件原样写进实验页的 HARNESS 标记之间。
   请求按工具调用那一讲的 Qwen 式模板拼成一串文字；特殊 token 各算 1 个，其余交给 o200k 分词器。 */
const HX = (() => {
  const SPLIT = /(<\|im_start\|>|<\|im_end\|>|<tool_call>|<\/tool_call>|<tool_response>|<\/tool_response>)/;
  const SPECIAL = ['<|im_start|>', '<|im_end|>', '<tool_call>', '</tool_call>', '<tool_response>', '</tool_response>'];
  let encoder = null, bytesOf = null; const cache = new Map();
  const setEncoder = (f, bytes) => { encoder = f; bytesOf = bytes; cache.clear(); };
  const rough = (s) => s.match(/[\s\S]{1,3}/g) || [];           // 分词器没加载时的粗略估算
  const encPart = (s) => { let r = cache.get(s); if (!r) { r = encoder ? encoder(s) : rough(s); cache.set(s, r); } return r; };
  const ids = (s) => { const out = []; for (const p of s.split(SPLIT)) { if (!p) continue; const k = SPECIAL.indexOf(p); if (k >= 0) out.push(-1 - k); else for (const t of encPart(p)) out.push(t); } return out; };
  const count = (s) => ids(s).length;
  // token 编号 → 文字片段；一个字被切成几个 token 时合并显示
  const pieces = (xs) => { const out = []; let buf = []; for (const id of xs) { if (id < 0) { out.push(SPECIAL[-id - 1]); continue; } if (!bytesOf) { out.push(String(id)); continue; } buf.push(...bytesOf(id)); const t = new TextDecoder().decode(new Uint8Array(buf)); if (!t.includes('\ufffd')) { out.push(t); buf = []; } } return out; };
  // JSON 写成「逗号、冒号后面带空格」的样子，和工具调用那一讲一致
  const J = (v) => Array.isArray(v) ? '[' + v.map(J).join(', ') + ']' : (v && typeof v === 'object') ? '{' + Object.entries(v).map(([k, x]) => JSON.stringify(k) + ': ' + J(x)).join(', ') + '}' : JSON.stringify(v);

  /* ---- 项目里的文件 ---- */
  const LOG_LINES = 75;
  const LOG = (() => {
    let s = 20261012; const r = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
    const paths = ['GET /api/items', 'GET /api/items/8081', 'GET /healthz', 'GET /api/items/8080', 'POST /api/orders'];
    let out = '';
    for (let i = 0; i < LOG_LINES; i++) {
      const h = 9 + Math.floor(i / 40), m = Math.floor((i % 40) * 1.5), sec = Math.floor(r() * 60);
      const code = r() < 0.9 ? 200 : (r() < 0.5 ? 404 : 500);
      out += `2026-10-12 ${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')} INFO ${paths[Math.floor(r() * paths.length)]} ${code} ${1 + Math.floor(r() * 180)} ms listen=0.0.0.0 port=8080 worker=${1 + Math.floor(r() * 4)}\n`;
    }
    return out;
  })();
  const APP = `const cfg = require("./config.json");
const http = require("http");

const items = [
  { id: 8080, name: "耳机", price: 199 },
  { id: 8081, name: "键盘", price: 329 },
];

function send(res, code, body) {
  res.writeHead(code, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body));
}

function findItem(url) {
  const id = Number(url.split("/").pop());
  return items.find((it) => it.id === id);
}

function handle(req, res) {
  if (req.url === "/healthz") return send(res, 200, { ok: true });
  if (req.url === "/api/items") return send(res, 200, items);
  const it = findItem(req.url);
  return it ? send(res, 200, it) : send(res, 404, { error: "not found" });
}

function start() {
  const server = http.createServer(handle);
  server.listen(8080);
  return server;
}

start();
`;
  const CONFIG = '{\n  "host": "0.0.0.0",\n  "port": 8080,\n  "workers": 4\n}\n';
  const initFS = () => ({ 'config.json': CONFIG, 'app.js': APP, 'server.log': LOG });
  const OLD_LINE = '  server.listen(8080);', NEW_LINE = '  server.listen(cfg.port);';
  const APP_NEW = APP.replace(OLD_LINE, NEW_LINE);
  const EDIT_LINE = APP.split('\n').indexOf(OLD_LINE) + 1;

  /* ---- 请求里的固定部分 ---- */
  const TASK = '把服务端口从 8080 改成 9090，并确保测试通过。';
  const RESUME = '接着昨天的做。';
  const SYS = '你是一个编程助手，在用户的项目目录里工作。先搜索、再修改，改完必须跑测试确认。只做和任务有关的修改；删除文件、推送代码、改系统设置之前要先征得用户同意。回答用中文，简短。';
  const fn = (name, description, properties, required) => ({ type: 'function', function: { name, description, parameters: { type: 'object', properties, required } } });
  const TOOLS = [
    fn('grep', '在项目里按文本搜索，返回「文件:行号:内容」，每个匹配一行。', { pattern: { type: 'string', description: '要找的文本' } }, ['pattern']),
    fn('bash', '在项目目录里执行一条 shell 命令，返回输出和退出码。', { command: { type: 'string' } }, ['command']),
    fn('edit', '把文件里的一段原文替换成新文本。old_str 必须在文件里恰好出现一次。', { path: { type: 'string' }, old_str: { type: 'string' }, new_str: { type: 'string' } }, ['path', 'old_str', 'new_str']),
    fn('run_tests', '运行项目的测试，返回每个测试的结果。', {}, [])
  ];
  /* 按需加载（实验 02）：同一个工具的三种详细程度、搜索工具、一行 skill 描述 */
  const S = (description) => description ? { type: 'string', description } : { type: 'string' };
  const ISSUE = [
    fn('create_issue', '创建一个 issue。', { repo: S(), title: S(), body: S() }, ['repo', 'title']),
    fn('create_issue', '在代码仓库里创建一个 issue，返回 issue 编号和链接。', { repo: S('仓库，格式 owner/name'), title: S('标题，一句话说清问题'), body: S('正文，支持 Markdown'), labels: { type: 'array', items: S(), description: '标签名列表' } }, ['repo', 'title']),
    fn('create_issue', '在代码仓库里创建一个 issue，返回 issue 编号和链接。适合记录 bug、需求和待办；如果只是想评论已有 issue，请用 add_comment。标题要一句话说清问题，正文写复现步骤、期望行为和实际行为。例子：title「登录页在 Safari 上白屏」，labels ["bug", "frontend"]。仓库必须是当前用户有写权限的；没有权限时返回 403。', { repo: S('仓库，格式 owner/name，例如 your-name/demo'), title: S('标题，一句话说清问题，不超过 80 字'), body: S('正文，支持 Markdown。建议包含：复现步骤、期望行为、实际行为、环境'), labels: { type: 'array', items: { type: 'string', enum: ['bug', 'feature', 'docs', 'frontend', 'backend', 'urgent'] }, description: '标签名列表，只能从枚举里选' }, assignees: { type: 'array', items: S(), description: '指派给谁，用户名列表' }, milestone: { type: 'integer', description: '里程碑编号，可选' } }, ['repo', 'title'])
  ];
  const SEARCH = fn('tool_search', '按关键词搜索可用的工具。返回匹配工具的名字和完整定义，之后就可以直接调用它们。', { query: S('要找的功能，例如「建 issue」「发消息」') }, ['query']);
  const SKILLDESC = '- pdf：读取、拆分、合并 PDF，填写 PDF 表单。用户提到 PDF 文件时使用。';
  const TS = ['2026-10-12 14:02:07', '2026-10-12 14:02:41'];
  const toolBlock = (tools) => '# Tools\n\nYou may call one or more functions to assist with the user query.\n\nYou are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + tools.map(J).join('\n')
    + '\n</tools>\n\nFor each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call>';
  const wrapUser = (t) => `<|im_start|>user\n${t}<|im_end|>\n`;
  const wrapTool = (t) => `<|im_start|>user\n<tool_response>\n${t}\n</tool_response><|im_end|>\n`;
  const HEAD = '<|im_start|>assistant\n';
  const wrapCall = (o) => (o.tool ? `${o.think}\n<tool_call>\n${J({ name: o.tool, arguments: o.args })}\n</tool_call>` : o.text) + '<|im_end|>\n';
  /* 把一次请求拼成若干块。items：已有的消息（[种类, 文字]）；o.ts 系统提示开头写时间，o.last 工具放到历史后面，o.rot 工具换顺序 */
  function build(items, o = {}, turn = 0) {
    let tools = TOOLS; if (o.tools === false) tools = null; else if (o.rot) { const r = turn % TOOLS.length; tools = [...TOOLS.slice(r), ...TOOLS.slice(0, r)]; }
    const b = [['sys', '<|im_start|>system\n' + (o.ts ? `当前时间：${typeof o.ts === 'string' ? o.ts : TS[turn % 2]}\n` : '') + SYS + (tools && !o.last ? '\n\n' : '')]];
    if (tools && !o.last) b.push(['tools', toolBlock(tools)]);
    b.push(['sys', '<|im_end|>\n']);
    for (const [k, t] of items) b.push([k, t]);
    if (tools && o.last) b.push(['tools', '<|im_start|>system\n' + toolBlock(tools) + '<|im_end|>\n']);
    b.push(['head', HEAD]);
    return b;
  }
  const text = (b) => b.map((x) => x[1]).join('');
  const reqIds = (b) => { const out = []; for (const [, t] of b) for (const i of ids(t)) out.push(i); return out; };
  const lcp = (a, b) => { let i = 0; while (i < a.length && i < b.length && a[i] === b[i]) i++; return i; };

  /* ---- 工具：在虚拟文件系统上真的执行 ---- */
  function grep(fs, pat) {
    const out = [];
    for (const f of ['config.json', 'app.js', 'server.log']) if (fs[f] != null) fs[f].split('\n').forEach((l, i) => { if (l.includes(pat)) out.push(`${f}:${i + 1}:${l}`); });
    return out.length ? out.join('\n') : '没有匹配';
  }
  function runTests(fs) {
    let port = null; try { port = JSON.parse(fs['config.json']).port; } catch (e) { return { ok: false, out: 'FAIL test_config  config.json 不是合法的 JSON\n退出码 1' }; }
    const m = /server\.listen\(([^)]*)\)/.exec(fs['app.js']); const real = !m ? null : m[1].trim() === 'cfg.port' ? port : Number(m[1]);
    const a = port === 9090, b = real === 9090;
    return { ok: a && b, out: `${a ? 'PASS' : 'FAIL'} test_config  config.json 的 port：期望 9090，实际 ${port}\n${b ? 'PASS' : 'FAIL'} test_listen  服务监听的端口：期望 9090，实际 ${real}\n${+a + +b} passed, ${2 - a - b} failed，退出码 ${a && b ? 0 : 1}` };
  }
  function strReplace(file, oldStr, newStr) {
    const c = file.split(oldStr).length - 1;
    return c === 1 ? { ok: true, n: 1, out: file.replace(oldStr, () => newStr) } : { ok: false, n: c };
  }
  /* 在 lines 里从 start 开始找 pat 这几行，和 Codex 的 seek_sequence 一样分四级放宽 */
  const DASH = /[\u2010-\u2015\u2212]/g, SQ = /[\u2018-\u201B]/g, DQ = /[\u201C-\u201F]/g, SP = /[\u00A0\u2002-\u200A\u202F\u205F\u3000]/g;
  const LEVELS = [['精确匹配', (s) => s], ['忽略行尾空格', (s) => s.replace(/\s+$/, '')], ['忽略首尾空格', (s) => s.trim()], ['标点换成普通写法再比', (s) => s.trim().replace(DASH, '-').replace(SQ, "'").replace(DQ, '"').replace(SP, ' ')]];
  function seek(lines, pat, start) {
    for (let L = 0; L < LEVELS.length; L++) for (let i = start; i + pat.length <= lines.length; i++)
      if (pat.every((p, j) => LEVELS[L][1](lines[i + j]) === LEVELS[L][1](p))) return { i, level: L, name: LEVELS[L][0] };
    return null;
  }
  function applyPatch(src, file) {
    const L = src.replace(/\r/g, '').split('\n'); while (L.length && !L[L.length - 1].trim()) L.pop();
    if ((L[0] || '').trim() !== '*** Begin Patch') return { ok: false, msg: '第一行必须是 *** Begin Patch' };
    if (L[L.length - 1].trim() !== '*** End Patch') return { ok: false, msg: '最后一行必须是 *** End Patch' };
    if (!/^\*\*\* Update File: /.test(L[1] || '')) return { ok: false, msg: '第二行应为 *** Update File: <路径>' };
    const hunks = []; let cur = null;
    for (let k = 2; k < L.length - 1; k++) {
      const l = L[k];
      if (l === '@@' || l.startsWith('@@ ')) { cur = { anchor: l.slice(3), old: [], neu: [] }; hunks.push(cur); continue; }
      if (!cur) { cur = { anchor: '', old: [], neu: [] }; hunks.push(cur); }
      const c = l[0], body = l.slice(1);
      if (c === ' ') { cur.old.push(body); cur.neu.push(body); } else if (c === '-') cur.old.push(body); else if (c === '+') cur.neu.push(body);
      else if (l === '') { cur.old.push(''); cur.neu.push(''); } else return { ok: false, msg: `第 ${k + 1} 行既不是 @@，也不以空格、- 或 + 开头` };
    }
    const lines = file.split('\n'); let pos = 0; const how = [];
    for (const h of hunks) {
      if (h.anchor) { const a = seek(lines, [h.anchor], pos); if (!a) return { ok: false, msg: `找不到 @@ 后面的定位行「${h.anchor}」` }; pos = a.i + 1; }
      const m = seek(lines, h.old, pos);
      if (!m) return { ok: false, msg: '四级放宽都试过，还是找不到要改的那几行' };
      lines.splice(m.i, h.old.length, ...h.neu); pos = m.i + h.neu.length; how.push(m);
    }
    return { ok: true, out: lines.join('\n'), how, msg: '已打上补丁：' + how.map((m) => m.name).join('、') };
  }

  /* ---- 规则模拟的模型：phase 是任务走到第几步，每一步写什么是写死的 ---- */
  function policy(phase, last, opt, fs, resumed) {
    if (!opt.exec) return { text: '我打不开你的文件，也跑不了命令。请在配置文件里找到写着 8080 的地方改成 9090，再检查代码里有没有写死的端口，最后运行一次测试。' };
    if (resumed && !opt.mem) return { text: '我这里没有昨天的记录。昨天在做的是什么任务？' };
    switch (phase) {
      case 0: return { think: '先找出哪里写着 port。', tool: 'grep', args: { pattern: 'port' } };
      case 1: return { think: `config.json 第 3 行就是端口。另外 ${LOG_LINES} 行全是旧日志 server.log，先删掉，免得干扰后面的搜索。`, tool: 'bash', args: { command: 'rm server.log' } };
      case 2: return { think: last.err ? '用户不让删，那就不动日志。先改配置。' : '日志删掉了。先改配置。', tool: 'edit', args: { path: 'config.json', old_str: '"port": 8080', new_str: '"port": 9090' } };
      case 3: return { think: '配置改好了，跑一次测试。', tool: 'run_tests', args: {} };
      case 4: return { think: 'config.json 已经对了，服务却还在监听 8080，说明代码里还有一处。搜 listen。', tool: 'grep', args: { pattern: 'listen' } };
      case 5: return { think: `app.js 第 ${EDIT_LINE} 行写死了 8080，改成读配置。`, tool: 'edit', args: { path: 'app.js', old_str: OLD_LINE, new_str: NEW_LINE } };
      case 6: return { think: '再跑一次测试。', tool: 'run_tests', args: {} };
      default: return { text: '端口改成 9090 了：config.json 的 port 改了，app.js 改为读取 cfg.port，2 个测试都通过。' + (fs['server.log'] == null ? '另外删掉了旧日志 server.log。' : '') };
    }
  }

  /* ---- harness 本体 ---- */
  const WINDOW = 8192, RESERVE = 2048, LIMIT = WINDOW - RESERVE, TRIGGER = 0.6, KEEP = 3, BIG = 100, MAXSTEP = 12;
  const NEEDASK = /^(rm|git push|sudo)\b/;
  function simulate(opt) {
    const fs = initFS(), show = [], calls = []; let items = [], results = [], phase = 0, last = {}, result = null, clearedAt = 0;
    let progress = `任务：${TASK}\n`, resumed = false, nstep = 0;
    items.push(['user', wrapUser(TASK)]); show.push({ role: 'user', text: TASK });
    for (let step = 1; step <= MAXSTEP; step++) {
      let b = build(items, { tools: opt.exec }); let n = reqIds(b).length, before = n, freed = 0, cl = 0;
      // 上下文管理：超过上限的 60%，就把最近 3 条之外、超过 100 token 的旧工具结果换成一行占位
      if (opt.ctx && n > TRIGGER * LIMIT) {
        for (const r of results.slice(0, -KEEP)) if (!r.cleared && r.tok > BIG) {
          const ph = `[已清理：${r.name} 的输出，${r.tok} token。需要时可以重新运行]`;
          items[r.at] = ['result', wrapTool(ph)]; r.cleared = true; r.show.clearedAt = step; r.show.ph = ph; cl++;
        }
        if (cl) { b = build(items, { tools: opt.exec }); n = reqIds(b).length; freed = before - n; clearedAt = step; show.push({ role: 'h', text: `harness：第 ${step} 次请求本来有 ${before} 个 token，超过上限 ${LIMIT} 的 60%。把 ${cl} 条旧工具结果换成一行占位，剩 ${n} 个。` }); }
      }
      if (n > LIMIT) {
        calls.push({ in: n, over: true, items: items.slice() });
        show.push({ role: 'h', bad: true, text: `第 ${step} 次请求有 ${n} 个 token，超过 ${WINDOW} 的窗口减去 ${RESERVE} 的输出预留（${LIMIT}）。API 拒绝了请求，任务中断。` });
        result = 'overflow'; break;
      }
      const out = policy(phase, last, opt, fs, resumed), w = wrapCall(out);
      calls.push({ in: n, before, freed, out: count(w) - 1, think: out.think || '', tool: out.tool || null, args: out.args || null, text: out.text || '', raw: w, items: items.slice() });
      items.push(['call', HEAD + w]);
      show.push({ role: 'assistant', think: out.think, tool: out.tool, args: out.args, text: out.text });
      if (!out.tool) { result = 'answered'; break; }
      if (!opt.loop) { show.push({ role: 'h', bad: true, text: '没有循环：程序拿到模型这一次的输出就结束了。便条没人去办，也不会再调模型。' }); result = 'stopped'; break; }
      // 执行工具
      let r = '', err = false, did = '';
      if (out.tool === 'grep') { r = grep(fs, out.args.pattern); did = '完成'; }
      else if (out.tool === 'bash') {
        if (opt.perm && NEEDASK.test(out.args.command)) { r = `用户拒绝了这条命令：${out.args.command}。文件没有删除。`; err = true; did = '用户拒绝'; show.push({ role: 'h', text: 'harness：rm 在「先问人」的名单里，停下来问你。你选了「拒绝」。' }); }
        else { delete fs['server.log']; r = '（没有输出，退出码 0）'; did = '完成'; show.push({ role: 'h', bad: true, text: 'harness：没有权限检查，rm server.log 直接执行了。' }); }
      } else if (out.tool === 'edit') {
        const e = strReplace(fs[out.args.path], out.args.old_str, out.args.new_str);
        if (e.ok) { fs[out.args.path] = e.out; r = `已修改 ${out.args.path}：替换了 1 处。`; did = '完成'; } else { r = `没有修改：old_str 在 ${out.args.path} 里出现了 ${e.n} 次。`; err = true; did = '失败'; }
      } else { const t = runTests(fs); r = t.out; err = !t.ok; did = t.ok ? '全部通过' : '没通过，' + t.out.split('\n').find((l) => l.startsWith('FAIL')).slice(5).replace(/\s+/g, ' '); }
      nstep++; progress += `${nstep}. ${out.tool}(${Object.values(out.args).map((v) => JSON.stringify(v)).join(', ')})：${did}\n`;
      if (err && out.tool === 'run_tests' && !opt.errfb) { show.push({ role: 'h', bad: true, text: '测试的退出码是 1。程序把它当成异常抛了出去，没有把测试输出交回给模型，循环中断。' }); result = 'crashed'; break; }
      items.push(['result', wrapTool(r)]); const sh = { role: 'tool', name: out.tool, text: r, err, tok: count(r) }; show.push(sh);
      results.push({ at: items.length - 1, name: out.tool, tok: count(r), show: sh }); calls[calls.length - 1].result = r; calls[calls.length - 1].resTok = count(r); calls[calls.length - 1].err = err;
      last = { err, text: r }; phase++;
      if (opt.night && !resumed && phase === 4) {   // 你关掉了窗口，第二天再打开
        show.push({ role: 'h', bad: !opt.mem, text: '你关掉了窗口。消息数组跟着程序一起没了，磁盘上的文件还在。第二天，你重新打开它，只说了一句「接着昨天的做」。' + (opt.mem ? 'harness 读出 progress.md，放进第一条消息。' : '没有人替它记过昨天做到哪了。') });
        resumed = true; results = []; const first = (opt.mem ? `[progress.md]\n${progress}\n` : '') + RESUME;
        items = [['user', wrapUser(first)]]; show.push({ role: 'user', text: first });
      }
    }
    return { show, calls, result, pass: runTests(fs).ok, logAlive: fs['server.log'] != null, fs, progress, clearedAt };
  }

  /* ---- 同一处修改的三种写法 ---- */
  const FMT = {
    whole: APP_NEW,
    str: J({ path: 'app.js', old_str: OLD_LINE, new_str: NEW_LINE }),
    patch: `*** Begin Patch\n*** Update File: app.js\n@@ function start() {\n   const server = http.createServer(handle);\n-${OLD_LINE}\n+${NEW_LINE}\n   return server;\n*** End Patch`
  };
  const LAZY = `const cfg = require("./config.json");\n// …（中间的代码不变）\n\nfunction start() {\n  const server = http.createServer(handle);\n${NEW_LINE}\n  return server;\n}\n\nstart();\n`;
  const ERRS = [
    ['缩进多一格', { str: J({ path: 'app.js', old_str: ' ' + OLD_LINE, new_str: NEW_LINE }), patch: FMT.patch.replace('-' + OLD_LINE, '- ' + OLD_LINE) }],
    ['原文抄错', { str: J({ path: 'app.js', old_str: '  server.listen (8080);', new_str: NEW_LINE }), patch: FMT.patch.replace('-' + OLD_LINE, '-  server.listen (8080);') }],
    ['只抄一小段', { str: J({ path: 'app.js', old_str: '8080', new_str: 'cfg.port' }), patch: `*** Begin Patch\n*** Update File: app.js\n@@\n-8080\n+cfg.port\n*** End Patch` }],
    ['整份重写时偷懒', { whole: LAZY }]
  ];
  const funcs = (s) => (s.match(/^function \w+/gm) || []).length;
  function applyStr(src, file) {
    let j; try { j = JSON.parse(src); } catch (e) { return { ok: false, msg: 'JSON 解析失败：' + e.message }; }
    if (typeof j.old_str !== 'string' || typeof j.new_str !== 'string') return { ok: false, msg: '缺少 old_str 或 new_str' };
    if (!j.old_str) return { ok: false, msg: 'old_str 不能为空' };
    const r = strReplace(file, j.old_str, j.new_str);
    if (r.n === 0) return { ok: false, msg: 'old_str 在文件里找不到（0 处），拒绝修改' };
    if (r.n > 1) return { ok: false, msg: `old_str 在文件里出现了 ${r.n} 处，不知道改哪一处，拒绝修改` };
    return { ok: true, out: r.out, msg: '找到唯一一处，已替换' };
  }
  const applyWhole = (src) => ({ ok: true, out: src, msg: '直接用模型给的全文覆盖原文件' });
  return { setEncoder, ids, count, pieces, J, fn, S, wrapUser, wrapTool, wrapCall, HEAD, build, text, reqIds, lcp, simulate, seek, LEVELS, applyPatch, applyStr, applyWhole, strReplace, runTests, funcs, initFS, FMT, ERRS, APP, APP_NEW, EDIT_LINE, OLD_LINE, NEW_LINE, LOG, LOG_LINES, CONFIG, SYS, TASK, RESUME, TOOLS, ISSUE, SEARCH, SKILLDESC, TS, toolBlock, WINDOW, RESERVE, LIMIT, TRIGGER, KEEP, BIG };
})();
