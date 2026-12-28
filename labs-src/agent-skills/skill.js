/* 这一讲的全部计算：文件原文、SKILL.md 解析与规范检查、五次请求的拼法、算工时、示意判断器。
   文章（toy.py 经 run.mjs 调用）和实验页用的是同一份代码。
   改这里之后重跑 python3 labs-src/agent-skills/toy.py，它会把本文件原样写进实验页的 SKILL 标记之间。 */
const SK = (() => {
  /* ---- 数 token：特殊 token 各算 1 个，其余交给 o200k 分词器 ---- */
  const SPLIT = /(<\|im_start\|>|<\|im_end\|>|<tool_call>|<\/tool_call>|<tool_response>|<\/tool_response>)/;
  let encoder = null; const cache = new Map();
  const setEncoder = (f) => { encoder = f; cache.clear(); };
  const partLen = (s) => { let n = cache.get(s); if (n == null) { n = encoder ? encoder(s).length : Math.ceil(s.length / 1.6); cache.set(s, n); } return n; };
  const count = (s) => s.split(SPLIT).reduce((a, p, i) => a + (!p ? 0 : i % 2 ? 1 : partLen(p)), 0);
  const J = (v) => Array.isArray(v) ? '[' + v.map(J).join(', ') + ']' : (v && typeof v === 'object') ? '{' + Object.entries(v).map(([k, x]) => JSON.stringify(k) + ': ' + J(x)).join(', ') + '}' : JSON.stringify(v);

  /* ---- 文件夹 weekly-report 里的三个文件 ---- */
  const DIR = '.agents/skills/';
  const DESC = '把一周的工作记录整理成固定格式的周报。用户要写周报、汇总这周做了什么、向上级汇报这周的工作时使用。修改已经写好的周报、翻译「周报」这个词、写日报或月报这类不是一周的汇报时，不要用。';
  const BODY = `# 写周报

1. 读项目根目录里的工作记录 log.md。没有这个文件就问用户，不要编。
2. 总工时不要自己加。运行 \`python3 scripts/sum.py log.md\`，用它打印的数。
   它报错时，把错误原样告诉用户，不要猜一个数补上。
3. 读 assets/template.md，照它的格式写，不增加也不删掉标题。
4. 每件事写一行：先写结果，再写工时。例：「订单列表可以按日期筛选了（5 h）」。
5. 记录里没有的内容写「待补」。
`;
  const mk = (name, desc, body) => `---\nname: ${name}\ndescription: ${desc}\n---\n\n${body}`;
  const SKILL = mk('weekly-report', DESC, BODY);
  const TEMPLATE = `# 周报 {开始日期} 到 {结束日期}

**总工时**：{总工时} h

## 完成
- {结果}（{工时} h）

## 下周
- {打算}
`;
  const SUMPY = String.raw`"""把工作记录里的工时加起来。用法：python3 sum.py log.md"""
import re
import sys

total = 0
for n, line in enumerate(open(sys.argv[1], encoding="utf-8"), 1):
    if not line.startswith("- "):
        continue                                   # 只看以「- 」开头的行
    m = re.match(r"- \S+ (\d+(?:\.\d+)?) h ", line)  # 例：- 周一 3 h 修登录页
    if m is None:
        sys.exit(f"第 {n} 行没有写工时：{line.strip()}")
    total += float(m.group(1))
print(f"{total:g}")
`;
  const LOG = `# 工作记录 12-21 到 12-25
- 周一 3 h 修登录页，手机上按钮点不动
- 周二 5 h 订单列表加上按日期筛选
- 周三 4 h 给订单列表补测试，写了 6 条
- 周四 6 h 首页图片换小尺寸，打开从 4 s 降到 2 s
- 周五 2 h 和设计核对结算页的新稿
`;
  /* 模型最后写的周报是事先写好的：每件事换成先写结果的说法，日期和工时照抄记录。记录里改成了别的事，就原样照抄 */
  const RESULT = {
    '修登录页，手机上按钮点不动': '登录页在手机上能正常点击了', '订单列表加上按日期筛选': '订单列表可以按日期筛选了', '给订单列表补测试，写了 6 条': '订单列表补了 6 条测试',
    '首页图片换小尺寸，打开从 4 s 降到 2 s': '首页打开从 4 s 降到 2 s，图片换成了小尺寸', '和设计核对结算页的新稿': '结算页的新稿已和设计核对',
  };
  function writeReport(log, total) {
    const days = (/^# 工作记录 (.+)$/m.exec(log) || [])[1] || '待补';
    const done = [...log.matchAll(/^- \S+ (\S+) h (.+)$/gm)].map(([, h, what]) => `- ${RESULT[what.trim()] || what.trim()}（${h} h）`);
    return `# 周报 ${days}\n\n**总工时**：${total} h\n\n## 完成\n${done.join('\n') || '- 待补'}\n\n## 下周\n- 待补`;
  }
  /* 没有 skill 时，每周要打的那段话：和 SKILL.md 正文、模板说的是同一件事 */
  const LONGASK = `帮我写这周的周报。工作记录在 log.md，没有就问我，别编。先写总工时，加的时候别算错。每件事一行，先写结果再写工时，像「订单列表可以按日期筛选了（5 h）」。标题就三个：周报加日期、完成、下周。下周的打算记录里没有，写「待补」。`;

  /* sum.py 的 JavaScript 版本，页面里真的跑它；行为和 Python 版逐条对过 */
  function sumLog(text) {
    let total = 0; const lines = text.split('\n'); const adds = [];
    for (let i = 0; i < lines.length; i++) {
      if (!lines[i].startsWith('- ')) continue;
      const m = /^- \S+ (\d+(?:\.\d+)?) h /.exec(lines[i] + '\n');
      if (!m) return { ok: false, out: `第 ${i + 1} 行没有写工时：${lines[i].trim()}`, adds };
      adds.push(+m[1]); total += +m[1];
    }
    return { ok: true, out: String(+total.toPrecision(6)), total, adds };
  }

  const REPORT = writeReport(LOG, sumLog(LOG).out);

  /* ---- 解析 SKILL.md，按公开规范（agentskills.io/specification）检查 ---- */
  function parse(src) {
    const t = src.replace(/\r/g, ''); const L = t.split('\n'); const r = { ok: false, name: '', description: '', body: t, front: '', err: '' };
    if (L[0].trim() !== '---') { r.err = '第一行不是 ---，读不出开头的名字和说明'; return r; }
    const end = L.findIndex((l, i) => i > 0 && l.trim() === '---');
    if (end < 0) { r.err = '开头缺第二个 ---，不知道说明到哪里结束'; return r; }
    const meta = {}; let key = null, folded = false;
    for (const l of L.slice(1, end)) {
      const m = /^([A-Za-z][\w-]*):(?:\s+(.*)|\s*)$/.exec(l);
      if (m) { key = m[1]; const v = (m[2] || '').trim(); folded = v === '>' || v === '|'; meta[key] = folded ? '' : v; continue; }
      if (key && /^\s+\S/.test(l)) { meta[key] += (meta[key] ? ' ' : '') + l.trim(); continue; }
      if (l.trim()) { r.err = `开头里有一行认不出来：${l.trim()}`; return r; }
    }
    const un = (v = '') => /^".*"$|^'.*'$/.test(v) ? v.slice(1, -1) : v;
    r.colon = /: /.test(meta.description || '') && !/^["']/.test(meta.description);
    r.ok = true; r.name = un(meta.name); r.description = un(meta.description); r.front = L.slice(0, end + 1).join('\n'); r.body = L.slice(end + 1).join('\n').replace(/^\n+/, ''); r.meta = meta;
    return r;
  }
  function check(src, folder) {
    const p = parse(src); const out = [];
    const add = (ok, text) => out.push({ ok, text });
    if (!p.ok) { add(false, p.err); return { p, out }; }
    add(true, '开头两行 --- 之间能读出来');
    add(p.name.length >= 1 && p.name.length <= 64, `name 有 ${p.name.length} 个字符（1 到 64）`);
    add(/^[a-z0-9]+(-[a-z0-9]+)*$/.test(p.name), 'name 只用小写字母、数字和单个短横线，不以短横线开头或结尾');
    add(p.name === folder, `name 和文件夹名一样（文件夹是 ${folder}）`);
    const n = [...p.description].length;
    add(n >= 1 && n <= 1024, `description 有 ${n} 个字符（1 到 1024）`);
    add(!p.colon, 'description 里没有「英文冒号加空格」，有的话整段要加引号');
    const k = p.body.trimEnd().split('\n').length, bt = count(p.body.trimEnd());
    add(k <= 500 && bt <= 5000, `正文 ${k} 行、${bt} 个 token（建议 500 行、5,000 个 token 以内）`);
    return { p, out };
  }

  /* ---- 一次请求怎么拼 ---- */
  const SYS = '你是一个工作助手，在用户的项目目录里工作。回答用中文，简短。';
  const fn = (name, description, properties, required) => ({ type: 'function', function: { name, description, parameters: { type: 'object', properties, required } } });
  const TOOLS = [
    fn('read_file', '读一个文件，返回全文。', { path: { type: 'string' } }, ['path']),
    fn('bash', '在项目目录里执行一条 shell 命令，返回输出。', { command: { type: 'string' } }, ['command']),
  ];
  const TOOLTEXT = '\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\nYou are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + TOOLS.map(J).join('\n')
    + '\n</tools>\n\nFor each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call>';
  const RULE = '\n\n# Skills\n\n下面每个 skill 是一套写好的做法。用户的任务和某一条说明对得上时，先用 read_file 读它的 SKILL.md，再动手。SKILL.md 里的相对路径从它所在的文件夹算起。\n<available_skills>\n';
  const entry = (name, desc) => `<skill>\n<name>${name}</name>\n<description>${desc}</description>\n<location>${DIR}${name}/SKILL.md</location>\n</skill>\n`;
  const OTHERS = [
    ['expense-claim', '按公司格式填差旅报销单。用户提到报销、发票时使用。'],
    ['release-notes', '根据提交记录写发布说明。用户要写更新日志、发布新版本时使用。'],
  ];
  const HEAD = '<|im_start|>assistant\n';
  const user = (t) => `<|im_start|>user\n${t}<|im_end|>\n`;
  const resp = (t) => `<|im_start|>user\n<tool_response>\n${t}\n</tool_response><|im_end|>\n`;
  const callText = (think, name, args) => `${think}\n<tool_call>\n${J({ name, arguments: args })}\n</tool_call>`;
  /* 一次运行：返回每次请求的分块。块的种类：base 其他固定内容，l1 说明，l2 SKILL.md 正文，l3 用到的文件与脚本输出，log 用户的工作记录，note 模型写的，src 脚本源码 */
  function run(o = {}) {
    const p = parse(o.skill ?? SKILL), log = o.log ?? LOG, ask = o.ask ?? '帮我写这周的周报。';
    const D = DIR + 'weekly-report/';
    const base = [['base', '<|im_start|>system\n' + SYS + TOOLTEXT + RULE], ['l1', entry(p.name, p.description)], ['base', OTHERS.map(([n, d]) => entry(n, d)).join('') + '</available_skills><|im_end|>\n' + user(ask)]];
    const items = [], reqs = [];
    const req = (say, note, kind, result) => {
      const blocks = [...base, ...items, ['base', HEAD]].map(([k, t]) => [k, t, count(t)]);
      reqs.push({ blocks, total: blocks.reduce((a, b) => a + b[2], 0), say, note, kind, result, noteTok: count(note + '<|im_end|>'), resultTok: result == null ? 0 : count(result) });
      items.push(['note', note + '<|im_end|>\n']); if (result != null) items.push([kind, resp(result)]);
    };
    if (o.open === false) { req('直接回答', o.answer ?? '', null, null); return { reqs, sum: null, p }; }
    const s = sumLog(log);
    req('读 SKILL.md', callText('这件事有现成的做法，先读它。', 'read_file', { path: D + 'SKILL.md' }), 'l2', (o.skill ?? SKILL).replace(/\n$/, ''));
    req('读 log.md', callText('第 1 步，读工作记录。', 'read_file', { path: 'log.md' }), 'log', log.replace(/\n$/, ''));
    if (o.readSrc) req('读 sum.py', callText('先看看脚本怎么写的。', 'read_file', { path: D + 'scripts/sum.py' }), 'src', SUMPY.replace(/\n$/, ''));
    req('运行 sum.py', callText('第 2 步，算总工时。', 'bash', { command: `python3 ${D}scripts/sum.py log.md` }), 'l3', s.out);
    if (!s.ok) { req('告诉用户', `算不出总工时：${s.out}。补上工时之后我再写。`, null, null); return { reqs, sum: s, p }; }
    req('读 template.md', callText('第 3 步，看格式。', 'read_file', { path: D + 'assets/template.md' }), 'l3', TEMPLATE.replace(/\n$/, ''));
    req('写周报', writeReport(log, s.out), null, null);
    return { reqs, sum: s, p };
  }

  /* ---- 示意判断器：真的模型是读懂意思，这里只认得下面这些词 ---- */
  const GROUPS = {
    '写': /写|整理|汇总|理一理|总结|生成|起草|处理/g,
    '周报': /周报|weekly-report/g,
    '这一周': /这周|本周|上周|一周|这星期|这个星期|这五天|这几天/g,
    '工作': /工作|干的活|做了什么|做的事|进展/g,
    '上级': /老板|上级|领导|经理|主管/g,
    '文档': /文档|文件|合同/g,
    '修改': /修改|改一下|改成|错别字|处理/g,
    '翻译': /翻译|英文|怎么说/g,
    '别的周期': /日报|月报|季报|上个月|这个月/g,
    '客户': /客户|甲方/g,
    '会议': /例会|会议|纪要/g,
    '报销': /报销|发票|差旅/g,
    '发布': /发布|更新日志|新版本/g,
  };
  const NAMES = Object.keys(GROUPS);
  const groupsOf = (t, isSentence) => { const s = new Set(NAMES.filter((g) => t.match(GROUPS[g]))); if (isSentence && s.has('周报')) s.add('文档'); return s; };
  const NEG = /不要用|不用于|不适用|别用|不归它管/;
  const splitDesc = (d) => { const pos = [], neg = []; for (const c of d.split(/(?<=[。；;\n])/)) (NEG.test(c) ? neg : pos).push(c); return { pos: pos.join(''), neg: neg.join('') }; };
  /* 对上「什么时候用」的词组一组加 1 分，对上「不要用」的一组扣 2 分；两边都出现的词组（比如「周报」）只算加分 */
  const NEED = 2, PENALTY = 2;
  function score(desc, sentence) {
    const { pos, neg } = splitDesc(desc), P = groupsOf(pos), Q = groupsOf(sentence, true), N = groupsOf(neg);
    const hit = NAMES.filter((g) => P.has(g) && Q.has(g)), bad = NAMES.filter((g) => N.has(g) && !P.has(g) && Q.has(g));
    const s = hit.length - PENALTY * bad.length;
    return { hit, bad, s, fire: s >= NEED };
  }
  const SENT = [
    ['帮我写这周的周报', 1], ['把 log.md 整理成周报，老板下班前要', 1], ['这周干的活帮我理一理，要发给老板', 1], ['汇总一下我这五天做了什么，每件事花了几小时', 1],
    ['「周报」用英文怎么说？', 0], ['上周那份周报里有错别字，帮我改一下', 0], ['把这份合同里的日期都改成 2027 年', 0], ['给这个函数写一段说明文档', 0], ['这周的例会改到几点了？', 0], ['这个月我一共加班了几小时？', 0],
  ];
  const FRESH = [['给领导写一段这星期的进展', 1], ['周五了，把我这几天做的事总结一下', 1], ['把上个月的工作整理成月报发给老板', 0], ['周报和日报有什么区别？', 0], ['把老板发来的文件翻译成中文', 0]];
  const D3 = '写周报。用户要写周报、汇总这周做了什么、向上级汇报这周的工作时使用。';
  const VERSIONS = [
    ['太含糊', '处理文档。'], ['只写做什么', '写周报。'], ['加上什么时候用', D3],
    ['加上什么时候不用', D3 + '修改已经写好的周报、翻译「周报」这个词时，不要用。'], ['定稿', DESC],
  ];
  function exam(desc, list = SENT) {
    const rows = list.map(([t, y]) => ({ t, y, ...score(desc, t) }));
    const fire = rows.filter((r) => r.fire).length, tp = rows.filter((r) => r.fire && r.y).length, pos = rows.filter((r) => r.y).length;
    return { rows, fire, tp, fp: fire - tp, fn: pos - tp, pos, precision: fire ? tp / fire : null, recall: pos ? tp / pos : null, right: rows.filter((r) => r.fire === !!r.y).length };
  }
  /* 几个 skill 放在一起：分数最高的那个被打开；最高分并列就说不准 */
  const RIVAL = '整理这周的工作进展，发给上级。', RIVAL_FIX = '给客户写项目进展说明。内部的周报不要用。';
  const LIB = [['weekly-report', DESC], ['team-update', RIVAL], ['expense-claim', '填差旅报销单，整理发票。'], ['release-notes', '发布新版本时写更新日志。'], ['meeting-notes', '把会议记录整理成会议纪要。'], ['translate-doc', '翻译文档和合同。']];
  function route(lib, sentence) {
    const all = lib.map(([name, d]) => ({ name, ...score(d, sentence) })); const best = Math.max(...all.map((a) => a.s));
    const win = best >= NEED ? all.filter((a) => a.s === best).map((a) => a.name) : [];
    return { all, best, win };
  }
  return { setEncoder, count, DIR, DESC, BODY, SKILL, TEMPLATE, SUMPY, LOG, REPORT, LONGASK, SYS, TOOLS, TOOLTEXT, RULE, OTHERS, entry, user, resp, HEAD, mk, sumLog, parse, check, writeReport, run, GROUPS, NAMES, groupsOf, splitDesc, score, NEED, PENALTY, SENT, FRESH, VERSIONS, exam, RIVAL, RIVAL_FIX, LIB, route };
})();
