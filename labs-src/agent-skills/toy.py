"""Skill 一讲的贯穿算例：一个写周报的 skill，文章的分镜图、数字、报文与实验页共用。
运行：python3 labs-src/agent-skills/toy.py
  → run.mjs 用实验页同源的 o200k 分词器跑 skill.js（五次请求的拼法、规范检查、示意判断器）
  → 真的执行 sum.py 和一段 hook 脚本，拿到原样的输出
  → 生成 src/content/blog/agent-skills.md（填好 {{figN}} 与 {{n:名字}}）、toy.json
  → 把 skill.js 原样写进实验页的 SKILL 标记之间
"""
import json, math, pathlib, re, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
D = json.loads(subprocess.run(['node', str(HERE / 'run.mjs')], capture_output=True, text=True, check=True).stdout)
F, T = D['files'], D['tok']

# ———— 真的跑一遍 sum.py，和页面里的 JavaScript 版逐条对上 ————
def runpy(code, args=(), stdin=None, files=None):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d); (d / 'x.py').write_text(code, encoding='utf-8')
        for k, v in (files or {}).items(): (d / k).write_text(v, encoding='utf-8')
        r = subprocess.run([sys.executable, 'x.py', *args], cwd=d, input=stdin, capture_output=True, text=True)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
for k, log in D['logs'].items():
    code, out, err = runpy(F['SUMPY'], ['log.md'], files={'log.md': log})
    js = D['sums'][k]
    assert (code == 0) == js['ok'] and (out if js['ok'] else err) == js['out'], (k, code, out, err, js)
OUT, BADOUT = D['sums']['ok']['out'], D['sums']['bad']['out']

HOOK = '''import json
import sys

call = json.load(sys.stdin)                     # harness 把这张便条交给它
text = json.dumps(call, ensure_ascii=False)
if "客户甲" in text:
    print("周报里出现了客户的名字，先去掉再写", file=sys.stderr)
    sys.exit(2)                                 # 2：别执行，把上面那句话交回模型
'''
call = lambda t: json.dumps({'tool_name': 'Write', 'tool_input': {'file_path': 'report.md', 'content': t}}, ensure_ascii=False)
HOOK_OK, HOOK_BAD = runpy(HOOK, stdin=call('订单列表可以按日期筛选了（5 h）'))[0], runpy(HOOK, stdin=call('给客户甲的订单列表加了筛选（5 h）'))[0]
assert (HOOK_OK, HOOK_BAD) == (0, 2)

# ———— 五次请求 ————
R = D['runs']['full']; RS = D['runs']['src']; assert [q['total'] for q in D['runs']['idle']] == [R[0]['total']]
B1 = [n for _, n in R[0]['blocks']]; assert sum(B1) == R[0]['total'] and len(B1) == 4
def blk(q, kind): return [n for k, n in q['blocks'] if k == kind]
L2, LOGB, (OUTB, TPLB) = blk(R[1], 'l2')[0], blk(R[2], 'log')[0], blk(R[4], 'l3')
SRC_EXTRA = RS[-1]['total'] - R[-1]['total']; assert not any(k == 'src' for q in R for k, _ in q['blocks'])
V = D['versions']; pc = lambda x: f'{x*100:.0f}%'
P202 = [88.0 + 0.0, 80.3 + 0.9, 64.4 + 1.4, 52.6 + 1.6]           # 论文表 2：只开对的 + 混着开但开了对的
PAPER = [('只装有用的', P202[0], 0.0, 12.0), ('共 52 个', P202[1], 2.8, 16.1), ('共 102 个', P202[2], 5.9, 28.3), ('共 202 个', P202[3], 7.3, 38.5)]

m_ = lambda v: f'{v:,}'.replace(',', '{,}')
N = {
    'log': F['LOG'].rstrip(), 'longask': F['LONGASK'], 'skill': F['SKILL'].rstrip(), 'template': F['TEMPLATE'].rstrip(), 'sumpy': F['SUMPY'].rstrip(),
    'report': F['REPORT'].rstrip(), 'catalog': D['catalog'], 'hook': HOOK.rstrip(), 'hook_ok': str(HOOK_OK), 'hook_bad': str(HOOK_BAD),
    'desclen': str(D['descLen']), 'note1': R[0]['note'], 'note3': R[2]['note'], 'out': OUT, 'badout': BADOUT,
    **{f't_{k}': str(v) for k, v in T.items() if isinstance(v, int)},
    'b0': str(B1[0]), 'b2': str(B1[2]), 'b3': str(B1[3]), 'r1': str(R[0]['total']), 'r5': m_(R[4]['total']).replace('{,}', ','), 'r5src': m_(RS[-1]['total']).replace('{,}', ','),
    'l2': str(L2), 'log_blk': str(LOGB), 'out_blk': str(OUTB), 'tpl_blk': str(TPLB), 'src_extra': str(SRC_EXTRA), 'agentsmd': str(T['body'] + T['template']),
    'rival': D['rival'], 'rivalfix': D['rivalFix'], 'p202': f'{P202[3]:.1f}',
}
for key, v in zip(('va', 'vb', 'vc', 'vd'), V):
    e = v['exam']; N.update({f'{key}_fire': str(e['fire']), f'{key}_tp': str(e['tp'])})
    for s, x in (('p', e['precision']), ('r', e['recall'])): N[f'{key}_{s}'] = pc(x)
for k in ('va_p', 'va_r'): N[k] = N[k].replace('%', '\\%')        # 这两个写在公式里
N['freshtable'] = '\n'.join(f'| {r["t"]} | {"该打开" if r["y"] else "不该"} | {"打开了" if r["fire"] else "没打开"}{"" if r["fire"] == bool(r["y"]) else "，**错**"} |' for r in V[3]['fresh']['rows'])
assert V[3]['fresh']['right'] == 4 and V[4]['fresh']['right'] == 5 and V[4]['exam']['right'] == 10

# 有长句子的原文用会自动换行的 <pre>，样子和代码块一样，不用横着拖
def pre(t): return '<pre class="astro-code github-dark" style="background-color:#24292e;color:#e1e4e8;white-space:pre-wrap;overflow-wrap:anywhere"><code>' + t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;') + '</code></pre>'
for k in ('skill', 'catalog', 'note1', 'note3', 'badout'): N[k + '_pre'] = pre(N.pop(k))

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, op=None): return f'style="fill:var(--{v}){";opacity:"+str(op) if op else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight=\"{weight}\"" if weight else ""} {C(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def dot(x, y, on, col='accent', r=8): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col) if on else S_("line", 2)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：文件夹 → 上下文，三个时刻
b = text(8, 20, '磁盘上的文件夹', 'muted', 15) + text(306, 20, '模型的上下文', 'muted', 15)
rows = [('SKILL.md 的一行说明', 'accent', '启动时', '一行说明'), ('SKILL.md 全文', 'ok', '任务对得上时', 'SKILL.md 全文'),
        ('assets/template.md', 'fg', '用到时', '模板'), ('scripts/sum.py', 'fg', '运行', '打印的结果「20」')]
for i, (l, c, when, r_) in enumerate(rows):
    y = 34 + i * 56; src = i == 3
    b += box(8, y, 172, 38, c, 1.8, dash='5 4' if src else None) + text(18, y + 25, l, c, 15)
    b += arrow(188, y + 19, 300, y + 19, c, 2) + text(242, y + 11, when, c, 14, 'middle')
    b += box(306, y, 166, 38, c, 1.8) + text(316, y + 25, r_, c, 15)
figs['fig1'] = fig(480, 34 + 4*56 - 10, '文件夹里的三个文件在三个时刻进入上下文', b,
                   '图 1　一个写周报的 skill。左边是文件，右边是模型看得见的内容。最下面一行，进去的不是文件，是它运行的结果。')

# 图 2：每样东西多少 token
items = [('一行说明', T['entry'], 'accent', 0), ('SKILL.md 全文', T['skill'], 'ok', 0), ('template.md', T['template'], 'fg', 0), ('sum.py 源码', T['sumpy'], 'muted', 1), ('sum.py 的输出', T['out'], 'fg', 0)]
b = ''; x0 = 124; sc = 230 / T['skill']
for i, (n, v, c, ds) in enumerate(items):
    y = 8 + i * 40
    b += text(x0 - 10, y + 19, n, c, 15, 'end') + (box(x0, y, v * sc, 26, c, 1.6, 3, '5 4') if ds else rect(x0, y, v * sc, 26, c))
    b += text(x0 + v * sc + 9, y + 19, f'{v}' + ('　不进上下文' if ds else ''), c, 15)
figs['fig2'] = fig(480, 8 + 5*40, '三个文件各有多少 token', b,
                   f'图 2　各有多少 token。一行说明按它在清单里的样子数，连同名字和路径。虚线框是源码，{T["sumpy"]} 个，留在磁盘上。')

# 图 3、4、6：同一张图，一次请求一行，逐行往下添
COL = {'base': 'line', 'l1': 'accent', 'l2': 'ok', 'log': 'muted', 'note': None, 'l3': 'fg'}
def reqfig(n, marks, legend):
    b = ''; x0 = 62; sc = 362 / R[4]['total']; rh = 58; y0 = 30
    for i in range(n):
        y = y0 + i * rh; x = x0; q = R[i]
        b += text(8, y + 19, f'第 {i+1} 次', 'fg', 15)
        for k, v in q['blocks']:
            w = v * sc
            b += box(x + 1, y + .6, w - 2, 24.8, 'muted', 1.1, 2) if k == 'note' else rect(x, y, w, 26, COL[k], 1.5)
            x += w
        b += text(x + 7, y + 19, f'{q["total"]:,}', 'fg', 15, weight=600)
        for (kind, idx, s, c, anc) in marks.get(i, []):
            xs = x0; seen = 0
            for k, v in q['blocks']:
                if k == kind:
                    if seen == idx: break
                    seen += 1
                xs += v * sc
            mid = xs + v * sc / 2; b += text({'start': xs, 'middle': mid, 'end': xs + v * sc}[anc], y - 7, s, c, 14, anc)
    y = y0 + n * rh - 18; x = 8
    for c, s in legend:
        w = 19 + sum(13.5 if ord(ch) > 0x2e7f else 7.6 for ch in s)
        if x + w > 474: x = 8; y += 24
        b += (box(x, y + 1, 13, 12, 'muted', 1.2, 2) if c is None else rect(x, y, 14, 14, c, 2)) + text(x + 19, y + 12, s, 'muted', 13.5)
        x += w + 16
    return b, y + 22
LG = [('line', '系统提示、工具、你的话'), ('accent', '说明'), ('ok', 'SKILL.md')]
M1 = [('l1', 0, f'说明 {T["entry"]}', 'accent', 'middle')]; M2 = [('l2', 0, f'SKILL.md {L2}', 'ok', 'middle')]
body, h = reqfig(1, {0: M1}, LG[:2])
figs['fig3'] = fig(480, h, '第一次请求里有什么', body, f'图 3　第一次请求，{R[0]["total"]} 个 token。蓝色是 weekly-report 的那一行说明，此刻它只有这么多在上下文里。')
body, h = reqfig(2, {0: M1, 1: M2}, LG + [(None, '模型写的便条')])
figs['fig4'] = fig(480, h, '第二次请求比第一次多了 SKILL.md', body, f'图 4　第二次请求，{R[1]["total"]} 个 token。前面和第一次一模一样，后面多了一张便条和绿色的 SKILL.md。')
body, h = reqfig(5, {0: M1, 1: M2, 2: [('log', 0, f'log.md {LOGB}', 'muted', 'middle')], 3: [('l3', 0, f'输出「{OUT}」{OUTB}', 'fg', 'end')], 4: [('l3', 1, f'模板 {TPLB}', 'fg', 'end')]}, LG + [(None, '模型写的便条'), ('muted', '你的记录'), ('fg', '第三级：输出和模板')])
figs['fig6'] = fig(480, h, '五次请求依次多了什么', body, '图 6　五次请求。每行标出这一次新多出来的东西，空心的是模型自己写的便条。最细的那一条就是脚本的输出。')

# 图 5：脚本这一步，什么经过模型，什么没有
b = ''
for x, s_ in ((8, '模型'), (180, 'harness')): b += box(x, 20, 92, 78, 'fg', 1.8) + text(x + 46, 64, s_, 'fg', 16, 'middle', 600)
b += arrow(104, 42, 176, 42, 'fg') + text(140, 32, '便条', 'fg', 14, 'middle')
b += arrow(176, 78, 104, 78, 'fg') + text(140, 98, f'「{OUT}」', 'fg', 15, 'middle')
b += box(352, 20, 120, 78, 'muted', 1.6, dash='5 4') + text(412, 54, 'sum.py 源码', 'muted', 15, 'middle') + text(412, 77, f'{T["sumpy"]} token', 'muted', 14, 'middle')
b += arrow(276, 42, 348, 42, 'fg') + text(312, 32, '运行', 'fg', 14, 'middle')
b += arrow(348, 78, 276, 78, 'fg') + text(312, 98, f'「{OUT}」', 'fg', 15, 'middle')
b += box(352, 140, 120, 34, 'muted', 1.6) + text(412, 162, 'log.md', 'muted', 15, 'middle')
b += arrow(412, 136, 412, 102, 'muted', 2) + text(424, 124, '读', 'muted', 14)
figs['fig5'] = fig(480, 184, '运行脚本时，源码不经过模型', b,
                   f'图 5　运行 sum.py。经过模型的只有两样：它写的便条，和收到的「{OUT}」。源码在右边被运行，没有送过来。')

# 图 7：第一版说明，10 句逐句看
ex = V[0]['exam']
b = text(8, 20, '说明：「处理文档。」', 'accent', 15) + text(376, 20, '该打开', 'muted', 14, 'middle') + text(444, 20, '打开了', 'muted', 14, 'middle')
for i, r in enumerate(ex['rows']):
    y = 34 + i * 29 + (8 if i >= 4 else 0)
    wrong = r['fire'] != bool(r['y'])
    b += text(24, y + 16, str(i + 1), 'muted', 13, 'end') + text(32, y + 16, r['t'], 'warn' if wrong else 'fg', 14)
    b += text(376, y + 16, '是' if r['y'] else '—', 'fg' if r['y'] else 'muted', 14, 'middle') + dot(444, y + 11, r['fire'], 'accent', 8)
figs['fig7'] = fig(480, 34 + 10*29 + 12, '第一版说明在十句话上的表现', b,
                   f'图 7　蓝点是打开了，空圈是没打开。橙色的 {sum(r["fire"] != bool(r["y"]) for r in ex["rows"])} 句是错的：3、4 该开没开，6、7、8 不该开却开了。')

# 图 8：四版说明并排
b = text(124 + 1.5*22 + 6, 20, '该打开', 'fg', 14, 'middle') + text(124 + 4*22 + 14 + 2.5*22 + 6, 20, '不该打开', 'fg', 14, 'middle')
b += text(398, 40, '精确率', 'muted', 14, 'middle') + text(452, 40, '召回率', 'muted', 14, 'middle')
xs = [130 + i*22 + (14 if i >= 4 else 0) for i in range(10)]
for i, x in enumerate(xs): b += text(x, 40, str(i + 1), 'muted', 13, 'middle')
for j, v in enumerate(V[:4]):
    y = 66 + j * 42; nm = ['处理文档', '写周报', '＋什么时候用', '＋什么时候不用'][j]
    b += text(112, y + 5, nm, 'fg', 15, 'end')
    for x, r in zip(xs, v['exam']['rows']):
        b += dot(x, y, r['fire'], 'accent', 7)
        if r['fire'] != bool(r['y']): b += f'<circle cx="{x}" cy="{y}" r="10.2" {S_("warn", 1.8)}/>'
    for x, val in ((398, v['exam']['precision']), (452, v['exam']['recall'])): b += text(x, y + 6, pc(val), 'ok' if val == 1 else 'fg', 16, 'middle', 600)
figs['fig8'] = fig(480, 66 + 4*42 - 14, '四版说明在同样十句话上的结果', b,
                   '图 8　一行是一版说明，一列是一句话，蓝点是打开了。套着橙圈的是错的。每往下一行，说明只改一处。')

# 图 9：两个 skill 抢前四句
b = ''; names = ['weekly-report', 'team-update']; x0 = 196; sc = 42
for i, r in enumerate(D['route']['rows']):
    y = 8 + i * 74; tie = len(r['win']) > 1
    short = ['1　帮我写这周的周报', '2　把 log.md 整理成周报，老板下班前要', '3　这周干的活帮我理一理，要发给老板', '4　汇总一下我这五天做了什么，每件事……'][i]
    b += text(8, y + 14, short, 'warn' if tie else 'fg', 14.5)
    for j, n in enumerate(names):
        s = next(a['s'] for a in r['all'] if a['name'] == n); yy = y + 22 + j * 21; won = n in r['win']; c = 'warn' if tie else ('accent' if won else 'line')
        b += text(x0 - 8, yy + 13, n, 'muted', 14, 'end') + rect(x0, yy, s * sc, 16, c) + text(x0 + s * sc + 7, yy + 13, str(s), c if c != 'line' else 'muted', 14)
    b += text(472, y + 45, '说不准' if tie else '选 weekly-report', 'warn' if tie else 'accent', 14, 'end')
figs['fig9'] = fig(480, 8 + 4*74, '两个说明相近的 skill 在前四句话上的得分', b,
                   '图 9　示意判断器给两个 skill 的分数，高的被打开。橙色两句同分：它们没有提「周报」两个字，而两条说明里判断器认得的其余词组，正好一样。')

# 图 10：论文表 2
b = ''; x0 = 96; W = 322
for x, c, s in ((96, 'accent', '打开了该用的'), (222, 'warn', '只打开了别的'), (348, 'line', '一个都没打开')): b += rect(x, 6, 14, 14, c, 2) + text(x + 20, 18, s, 'fg', 14)
for i, (n, a, w, z) in enumerate(PAPER):
    y = 34 + i * 42; b += text(x0 - 10, y + 19, n, 'fg', 14.5, 'end'); x = x0
    for v, c in ((a, 'accent'), (w, 'warn'), (z, 'line')):
        if v: b += f'<rect x="{x:.1f}" y="{y}" width="{v/100*W:.1f}" height="28" {C(c)}/>'
        x += v / 100 * W
    b += f'<text x="{x0+10}" y="{y+20}" font-size="15" style="fill:var(--bg)" font-weight="600">{a:.1f}%</text>' + text(x0 + W + 8, y + 20, f'{z:.1f}%', 'muted', 15)
figs['fig10'] = fig(480, 34 + 4*42 - 6, 'skill 库变大时模型打开了什么', b,
                    '图 10　skill 装得越多，模型越少打开该用的那个。蓝色里包括打开了该用的、同时还多开了别的，最多占 1.6%。橙色是只打开了别的，从 0 到 7.3%；灰色是一个都没打开，从 12.0% 到 38.5%。（Haiku 4.5 与 Sonnet 4.6 合计。）')

# 图 11：什么时候进上下文
b = ''; x0, x1 = 112, 466; ev = [(x0, '启动'), (182, '你提问'), (262, '工具 ①'), (346, '工具 ②'), (x1, '回答')]
for i, (x, s) in enumerate(ev):
    b += text(x, 18, s, 'muted', 14, 'start' if i == 0 else 'end' if i == 4 else 'middle') + line(x, 26, x, 246, 'line', 1.2, '3 4')
LANE = [('AGENTS.md', [(x0, x1, 14, 'muted')]), ('skill', [(x0, 262, 5, 'accent'), (262, x1, 14, 'ok')]), ('MCP 工具', [(x0, x1, 5, 'muted'), (346, x1, 14, 'muted')]), ('RAG', [(200, x1, 14, 'muted')])]
for i, (n, bars) in enumerate(LANE):
    y = 48 + i * 32; b += text(x0 - 12, y + 5, n, 'accent' if n == 'skill' else 'fg', 15, 'end')
    for a, z, hh, c in bars: b += rect(a, y - hh/2, z - a, hh, c, 2)
b += f'<rect x="4" y="170" width="472" height="84" rx="8" style="fill:none;stroke:var(--line);stroke-width:1.4;stroke-dasharray:5 4"/>'
b += text(x0 - 12, 197, '子 Agent', 'fg', 15, 'end') + box(262, 186, 158, 14, 'muted', 1.6, 2) + rect(430, 184, x1 - 430, 18, 'muted', 2)
b += text(x0 - 12, 233, 'hook', 'fg', 15, 'end')
for x in (262, 346): b += f'<path d="M{x-14} 228 l8 -8 l8 8 l-8 8 z" {C("fg")}/>'
b += text(476, 272, '虚线框里的过程不占这边的上下文，进来的只有总结，和 hook 交回的话', 'muted', 13.5, 'end')
figs['fig11'] = fig(480, 280, '几种东西各在什么时候进入上下文', b,
                    '图 11　条的粗细表示占多少（示意，没有按比例）。看第二行：skill 开头细，打开之后变粗。hook 的菱形在每次工具执行之前。')

# ———— 输出 ————
(HERE / 'toy.json').write_text(json.dumps({'tok': T, 'requests': [q['total'] for q in R], 'requestsReadSrc': [q['total'] for q in RS], 'versions': [{'name': v['name'], 'desc': v['desc'], 'fire': v['exam']['fire'], 'tp': v['exam']['tp'], 'fresh': v['fresh']['right']} for v in V], 'paper': PAPER}, ensure_ascii=False, indent=1), encoding='utf-8')
LAB = ROOT / 'public/labs/agent-skills/index.html'
if LAB.exists():
    js = (HERE / 'skill.js').read_text(encoding='utf-8').rstrip('\n'); assert '</script' not in js
    lab, n = re.subn(r'/\*SKILL\*/.*?/\*ENDSKILL\*/', lambda m: '/*SKILL*/\n' + js + '\n/*ENDSKILL*/', LAB.read_text(encoding='utf-8'), flags=re.S); assert n == 1
    LAB.write_text(lab, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), used ^ set(figs)
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/agent-skills.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if len(v) < 60}, ensure_ascii=False))
