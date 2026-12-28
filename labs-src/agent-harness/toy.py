"""Harness 一讲的贯穿算例：文章分镜图、文中数字、报文与实验页共用一份数据。
运行：python3 labs-src/agent-harness/toy.py（需要 node）
  → run.mjs 用实验页同源的 o200k 分词器真的跑一遍 harness.js（迷你 harness、三种编辑格式、前缀比对）
  → 生成 src/content/blog/agent-harness.md（填好 article.src.md 里的 {{figN}} 与 {{n:名字}}）
  → 写出 labs-src/agent-harness/toy.json，并把 harness.js 原样写进实验页的 HARNESS 标记之间
"""
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
D = json.loads(subprocess.run(['node', str(HERE / 'run.mjs')], capture_output=True, text=True, check=True).stdout)
R = D['runs']; FULL = R['full']['calls']; K = D['K']; PF = D['prefix']; T = D['tools']
cm = lambda v: f'{v:,}'
tm = lambda v: f'{v:,}'.replace(',', '{,}')          # 公式里的千分位
J = lambda v: json.dumps(v, ensure_ascii=False)

# ———— 核对：正文写到的情节，数据里必须真的如此 ————
assert [c['tool'] for c in FULL] == ['grep', 'bash', 'edit', 'run_tests', 'grep', 'edit', 'run_tests', None]
assert R['full']['pass'] and R['full']['logAlive']
assert R['loop']['result'] == 'stopped' and len(R['loop']['calls']) == 1
assert R['exec']['result'] == 'answered' and not R['exec']['pass']
assert R['errfb']['result'] == 'crashed' and len(R['errfb']['calls']) == 4
assert R['ctx']['result'] == 'overflow' and len(R['ctx']['calls']) == 6 and R['ctx']['calls'][5]['in'] > K['limit']
assert R['perm']['pass'] and not R['perm']['logAlive']
assert R['night']['pass'] and len(R['night']['calls']) == 8 and not R['nomem']['pass'] and len(R['nomem']['calls']) == 5
assert FULL[4]['freed'] > 0 and sum(1 for c in FULL if c['freed']) == 1
assert D['okstr'] and D['okpatch'] and D['funcs'] == 4

# ———— 文中用到的数字 ————
N = {f'in{i+1}': cm(c['in']) for i, c in enumerate(FULL)}
N |= {f'out{i+1}': str(c['out']) for i, c in enumerate(FULL)}
N |= {f'res{i+1}': cm(c['resTok']) for i, c in enumerate(FULL) if c.get('resTok')}
N['insum'] = cm(sum(c['in'] for c in FULL)); N['outsum'] = cm(sum(c['out'] for c in FULL))
r1 = D['req1']; assert r1['sys'] + r1['tools'] + r1['user'] + r1['head'] == FULL[0]['in']
N |= {'r_sys': str(r1['sys']), 'r_tools': str(r1['tools']), 'r_user': str(r1['user']), 'r_head': str(r1['head'])}
WRAP2 = FULL[1]['in'] - FULL[0]['in'] - FULL[0]['out'] - FULL[0]['resTok']
N |= {'wrap2': str(WRAP2), 'in1m': tm(FULL[0]['in']), 'in2m': tm(FULL[1]['in']), 'res1m': tm(FULL[0]['resTok'])}
N |= {'window': cm(K['window']), 'reserve': cm(K['reserve']), 'limit': cm(K['limit']), 'windowm': tm(K['window']), 'reservem': tm(K['reserve']), 'limitm': tm(K['limit'])}
TRIG = K['trigger'] * K['limit']; N['trig'] = cm(math.floor(TRIG)); N['trigm'] = tm(math.floor(TRIG))
N['before5'] = cm(FULL[4]['before']); N['over6'] = cm(R['ctx']['calls'][5]['in']); N['freed5'] = cm(FULL[4]['freed'])
N['over6x'] = cm(R['ctx']['calls'][5]['in'] - K['limit'])
N['permin5'] = cm(R['perm']['calls'][4]['in']); N['permmsg'] = R['perm']['calls'][7]['text']
N['nightin5'] = cm(R['night']['calls'][4]['in']); N['nomemin5'] = cm(R['nomem']['calls'][4]['in'])
S = D['sum']; N |= {'ph': str(S['ph']), 'phtext': S['phText'], 'sumtext': S['a'], 'sumq': cm(S['qt']), 'suma': str(S['at']), 'sumafter': cm(FULL[4]['in'] + S['dw'])}
SUMAFTER = FULL[4]['in'] + S['dw']   # dw：摘要连同标记，比占位连同标记多几个 token
N |= {'before5m': tm(FULL[4]['before']), 'sub5': str(FULL[4]['before'] - FULL[0]['resTok'] + S['ph'])}; assert int(N['sub5']) - FULL[4]['in'] == 1
# 前缀
pf = {k: {r['k']: r for r in v} for k, v in PF.items()}
RD, WR = 0.05, 1.25   # Claude Sonnet 5.6：读缓存、写缓存是普通输入价的几倍（2026-12-28 官方价格页，和上一讲一致）
dec = lambda v: f'{v:,.2f}'.rstrip('0').rstrip('.').replace(',', '{,}')
for k in ('ok', 'ts', 'rot', 'last'):
    r = pf[k][7]; miss = r['total'] - r['hit']; cost = (r['hit'] * RD + miss * WR) / r['total']
    N |= {f'{k}7t': cm(r['total']), f'{k}7h': cm(r['hit']), f'{k}7m': cm(miss), f'{k}7c': f'{cost*100:.1f}%', f'{k}7hm': tm(r['hit']), f'{k}7mm': tm(miss), f'{k}7tm': tm(r['total']),
          f'{k}7eq': f'{r["hit"]*RD + miss*WR:,.0f}'.replace(',', '{,}'), f'{k}7a': dec(r['hit']*RD), f'{k}7b': dec(miss*WR), f'{k}7hp': f'{r["hit"]/r["total"]*100:.0f}%'}
r = pf['ok'][5]; N |= {'ok5h': cm(r['hit']), 'ok5m': cm(r['total'] - r['hit']), 'ok5c': f'{r["hit"]*RD + (r["total"]-r["hit"])*WR:.0f}', 'ok5a': dec(r['hit']*RD), 'ok5b': dec((r['total']-r['hit'])*WR)}
nc = R['ctx']['calls']; h5 = nc[3]['in']; m5 = nc[4]['in'] - h5
N |= {'nc5t': cm(nc[4]['in']), 'nc5h': cm(h5), 'nc5hm': tm(h5), 'nc5m': str(m5), 'nc5a': dec(h5*RD), 'nc5b': f'{m5*WR:.1f}', 'nc5c': f'{h5*RD + m5*WR:.0f}'}
clr5 = r['hit']*RD + (r['total']-r['hit'])*WR; raw5 = h5*RD + m5*WR; per = FULL[4]['freed']*RD
assert clr5 > raw5 and clr5 - raw5 < per      # 清理这一次贵一点，下一次就赚回来
small = 50; back = ((h5 - r['hit'] - small) * (WR - RD)) / (small * RD)
N |= {'smrest': tm(h5 - r['hit'] - small), 'smcost': tm(round((h5 - r['hit'] - small) * (WR - RD))), 'smtimes': cm(int(round(back, -2)))}
N['ts7eqc'] = N['ts7eq'].replace('{,}', ',')
N |= {'clrdiff': f'{clr5 - raw5:.0f}', 'clrper': f'{per:.0f}', 'freed5m': tm(FULL[4]['freed'])}
assert R['night']['calls'][4]['in'] - R['nomem']['calls'][4]['in'] == 100 and len(FULL[0]['result'].splitlines()) == 76 and D['config'].split('\n')[2].strip() == '"port": 8080,'
assert D['app'].split('\n')[4].strip().startswith('{ id: 8080')
# 按需加载
fn_ = T['issueJson']['function']; pr_ = fn_['parameters']
ISSJ = ('{"type": "function", "function": {\n  "name": ' + J(fn_['name']) + ',\n  "description": ' + J(fn_['description']) + ',\n  "parameters": {"type": "object", "properties": {\n'
        + ',\n'.join(f'    {J(k)}: {J(v)}' for k, v in pr_['properties'].items()) + '\n  }, "required": ' + J(pr_['required']) + '}\n}}')
assert json.loads(ISSJ) == T['issueJson']
NT = 58; ISS = T['issue'][2]; PRE = NT * ISS
N |= {'issue': str(ISS), 'pre': cm(PRE), 'prem': tm(PRE), 'preall': cm(PRE + FULL[0]['in']), 'preallm': tm(PRE + FULL[0]['in']), 'search': str(T['search']), 'lazy1': cm(FULL[0]['in'] + T['search']),
      'skill': str(T['skill']), 'skpre': cm(12 * 2000), 'sklazy': cm(12 * T['skill'] + 2000), 'skidx': str(12 * T['skill']), 'issuejson': ISSJ,
      'avgmcp': f'{55000/58:.0f}', 'nt': str(NT), 'sklazym': tm(12 * T['skill'] + 2000)}
# 编辑格式
F = D['fmt']; N |= {'tw': str(F['whole']['tok']), 'ts': str(F['str']['tok']), 'tp': str(F['patch']['tok']), 'twx': f'{F["whole"]["tok"]/F["str"]["tok"]:.0f}', 'patchtext': F['patch']['text'], 'el': str(D['editLine']), 'applines': str(len(D['app'].rstrip('\n').split('\n')))}
E = {n: e for n, e in D['errs']}; N['lazylost'] = str(D['funcs'] - E['整份重写时偷懒']['whole']['funcs']); N['lazytext'] = E['整份重写时偷懒']['whole']['text'].rstrip('\n'); N['lazytok'] = str(E['整份重写时偷懒']['whole']['tok'])

# ———— 报文 ————
def lab(who, s): return '\n'.join(f'{who}  {l}' for l in s.split('\n'))
def toolres(i):
    ls = FULL[i]['result'].split('\n')
    if FULL[i]['tool'] == 'bash': return lab('程序', FULL[i]['result'])
    if len(ls) < 10: return lab('工具', FULL[i]['result'])
    n = sum(1 for l in ls if l.startswith('server.log'))
    return lab('工具', '\n'.join(ls[:3])) + f'\n工具  …（后面还有 {n-2} 行 server.log，样子都一样）'
def step(i, note=None, pre=None):
    c = FULL[i]; out = f'第 {i+1} 次调用（输入 {cm(c["in"])} token）\n' + (f'程序  {pre}\n' if pre else '')
    if c['tool']: out += lab('模型', c['think']) + f'\n模型  {c["tool"]}({J(c["args"]) if c["args"] else ""})\n' + (f'程序  {note}\n' if note else '') + toolres(i)
    else: out += lab('模型', c['text'])
    return out
N['s1'] = step(0)
N['s2'] = step(1, '（bash 命令以 rm 开头，在「先问人」的名单里。停下，问你。你选了「拒绝」）')
N['s34'] = step(2) + '\n\n' + step(3)
N['s56'] = step(4, pre=f'（发请求之前：{cm(FULL[4]["before"])} 个 token 太多了，先把第 1 次的搜索结果换成一行占位，剩 {cm(FULL[4]["in"])} 个）') + '\n\n' + step(5)
N['s78'] = step(6) + '\n\n' + step(7)
N['first'] = D['first'].rstrip('\n'); N['config'] = D['config'].rstrip('\n')
N['app'] = '\n'.join(f'{i+1:>2}  {l}'.rstrip() for i, l in enumerate(D['app'].rstrip('\n').split('\n')))
N['log3'] = '\n'.join(D['log'].split('\n')[:3]) + f'\n…（一共 {K["loglines"]} 行）'
N['tooltable'] = '\n'.join(f'| `{n}` | {d} |' for n, d in T['table'])
N['progress'] = D['user2']; N['task'] = D['task']; N['callraw1'] = FULL[0]['raw'].rstrip('\n')
N['strjson'] = F['str']['text']

# ———— SVG 小工具：颜色只用 CSS 变量。模型 = accent，程序（harness）= fg，环境与工具结果 = ok，出错与拦下 = warn ————
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
def C(v, op=None): return f'style="fill:var(--{v}){f";fill-opacity:{op}" if op else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{esc(s)}</text>'
CW = 7.5   # 等宽字一个字符的宽度；用 textLength 固定住，框才对得准
def mono(x, y, s, col='fg', size=12.5):
    n = len(s); lead = n - len(s.lstrip(' ')); t = s.strip(' ')
    return f'<text x="{x+lead*CW:.1f}" y="{y:.1f}" font-size="{size}" textLength="{len(t)*CW:.1f}" lengthAdjust="spacingAndGlyphs" style="fill:var(--{col});font-family:{MONO}">{esc(t)}</text>' if t else ''
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 9; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None, tint=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{f"fill:var(--{tint});fill-opacity:.14" if tint else "fill:none"};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def dot(x, y, col, r=5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def cross(x, y, col='warn', r=6, w=2.6): return line(x-r, y-r, x+r, y+r, col, w) + line(x-r, y+r, x+r, y-r, col, w)
def tw(s, size=15): return sum(size if ord(c) > 0x2e7f else size * 0.52 for c in s)
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：模型、harness、环境
def chip(x, y, w, s, col='fg', h=32): return box(x, y, w, h, col, 1.5, 6, tint=col) + text(x + w/2, y + h/2 + 5.5, s, 'fg', 15, 'middle')
b = text(10, 22, 'harness（一段程序）', 'fg', 16, weight=600) + box(8, 32, 330, 232, 'fg', 2, 12)
b += chip(24, 48, 70, '循环') + chip(206, 48, 116, '上下文管理') + chip(24, 216, 116, '状态与记忆') + chip(262, 216, 60, '权限')
b += box(24, 118, 92, 60, 'accent', 2.4, 10, tint='accent') + text(70, 154, '模型', 'accent', 18, 'middle', 600)
b += box(214, 112, 108, 72, 'fg', 1.5, 6, tint='fg') + text(268, 143, '工具执行与', 'fg', 15, 'middle') + text(268, 165, '错误回填', 'fg', 15, 'middle')
b += arrow(120, 136, 208, 136, 'accent') + text(164, 126, '便条', 'accent', 14, 'middle') + arrow(208, 162, 122, 162, 'ok') + text(164, 182, '结果', 'ok', 14, 'middle')
b += text(424, 22, '环境', 'ok', 16, 'middle', 600) + box(382, 32, 90, 232, 'ok', 2, 12)
for i, s in enumerate(('文件', '终端', '测试')): b += chip(394, 52 + i*74, 66, s, 'ok', 36)
b += arrow(326, 138, 379, 138, 'fg') + arrow(379, 160, 328, 160, 'ok')
figs['fig1'] = fig(480, 272, '模型在 harness 里面，harness 连着环境，模型和环境之间没有线', b, '图 1　蓝色是模型，它的线只到「工具执行」为止；再往外，去碰文件、终端和测试的是 harness。绿色是从外面带回来的结果。')

# 图 2：八次调用
LED = [('grep("port")', '直接执行', f'{len(FULL[0]["result"].splitlines())} 行，{cm(FULL[0]["resTok"])} token', 'ok'), ('bash("rm server.log")', '先问你，你拒绝', '没有删除', 'warn'),
       ('edit(config.json)', '恰好 1 处，替换', '已修改', 'ok'), ('run_tests()', '执行', '1 过 1 没过', 'warn'), ('grep("listen")', '先清旧结果再执行', f'{len(FULL[4]["result"].splitlines())} 行，{cm(FULL[4]["resTok"])} token', 'ok'),
       ('edit(app.js)', '恰好 1 处，替换', '已修改', 'ok'), ('run_tests()', '执行', '2 个都过', 'ok'), ('最终回答', '没有便条，结束', '', 'fg')]
b = text(30, 22, '模型写的', 'accent', 15, weight=600) + text(196, 22, 'harness 做的', 'fg', 15, weight=600) + text(336, 22, '交回去的', 'ok', 15, weight=600)
for i, (a, h, r_, col) in enumerate(LED):
    y = 34 + i*34; b += text(10, y+21, str(i+1), 'muted', 14)
    b += box(26, y, 156, 28, 'accent', 1.4, 5) + text(34, y+19.5, a, 'accent', 14) + text(196, y+19.5, h, 'fg', 14) + text(336, y+19.5, r_, col, 14)
figs['fig2'] = fig(480, 34 + 8*34 + 4, '改端口任务的八次模型调用', b, '图 2　完整的一次运行。每一行是一次模型调用：蓝框是模型写的，中间是 harness 做的，右边是交回给模型的结果。橙色两行不顺利，但都被写成结果交了回去。')

# 图 3：拆掉一个部件
ROWS = [('完整', 'full', 8, None, '通过', 'ok'), ('去掉循环', 'loop', 1, 1, '停在第 1 次', 'warn'), ('去掉工具执行', 'exec', 1, 1, '只会说，没动手', 'warn'), ('去掉错误回填', 'errfb', 4, 4, '第 4 次后崩溃', 'warn'),
        ('去掉上下文管理', 'ctx', 6, 6, '第 6 次被拒收', 'warn'), ('去掉权限', 'perm', 8, None, '通过，日志没了', 'warn'), ('去掉记忆', 'nomem', 5, 5, '第二天接不上', 'warn')]
b = ''.join(text(134 + j*29, 20, str(j+1), 'muted', 14, 'middle') for j in range(8))
for i, (name, key, n, brk, msg, col) in enumerate(ROWS):
    y = 30 + i*35; b += text(8, y+19, name, 'fg', 14.5, weight=600 if i == 0 else None)
    assert len(R[key]['calls']) == n
    for j in range(8):
        x = 122 + j*29
        if brk and j+1 == brk: b += box(x, y, 24, 26, 'warn', 1.8, 4) + cross(x+12, y+13, r=5, w=2.2)
        elif j < n:
            hot = key == 'perm' and j == 1
            b += rect(x, y, 24, 26, 'warn' if hot else 'accent', 4, None if hot else .75)
        else: b += box(x, y, 24, 26, 'line', 1.2, 4)
    if key == 'nomem': b += line(122 + 4*29 - 2.5, y-3, 122 + 4*29 - 2.5, y+29, 'fg', 2)
    b += text(364, y+19, msg, col, 14.5)
figs['fig3'] = fig(480, 30 + 7*35, '拆掉一个部件之后任务在第几次调用坏掉', b, '图 3　横着数是第几次模型调用。蓝色是正常走完的，× 是坏在这里，空框是没走到。「去掉权限」那行的橙块是真的执行了删除；「去掉记忆」那行的竖线是你关掉窗口的地方。')

# 图 4：一张便条过五道关
GX = [52, 146, 240, 334, 428]
b = ''.join(box(x-40, 10, 80, 32, 'fg', 1.5, 6, tint='fg') + text(x, 31, s, 'fg', 15, 'middle') + line(x, 42, x, 262, 'line', 1.2, '3 4') for x, s in zip(GX, ('解析', '查参数', '查权限', '执行', '交回模型')))
for i, (name, stop, why) in enumerate((('edit(app.js)', None, '已修改'), ('bash("rm server.log")', 2, '你拒绝了'), ('run_tests()', 3, '退出码 1'))):
    y = 92 + i*72; b += rect(10, y-28, tw(name, 14.5) + 6, 19, 'bg', 0) + text(12, y-14, name, 'accent', 14.5)
    end = GX[4] if stop is None else GX[stop]
    b += line(12, y, end, y, 'fg', 2.4) + ''.join(dot(x, y, 'fg', 4) for x in GX[:4] if x < end)
    if stop is None: b += arrow(GX[3], y, GX[4], y, 'ok', 2.4) + rect(GX[4] - tw(why, 14.5)/2 - 2, y+8, tw(why, 14.5) + 4, 19, 'bg', 0) + text(GX[4], y+22, why, 'ok', 14.5, 'middle')
    else:
        b += arrow(end + 4, y, GX[4], y, 'warn', 2.2, '5 4') + dot(end, y, 'warn', 6.5) + rect(end - tw(why, 14.5)/2 - 2, y+10, tw(why, 14.5) + 4, 19, 'bg', 0) + text(end, y+24, why, 'warn', 14.5, 'middle')
figs['fig4'] = fig(480, 268, '一张便条在 harness 里依次经过的五道关', b, '图 4　每张便条都从左往右过关。第一条一路通过；第二条停在权限；第三条执行了，但命令失败。看橙色虚线：不管停在哪一关，最后都到了「交回模型」。')

# 图 5：每次请求的 token
X0, XW, Y0, YH = 46, 424, 24, 226; YM = 8192
Y = lambda v: Y0 + YH * (1 - v / YM); bw = XW / 8
b = rect(X0, Y(8192), XW, Y(K['limit']) - Y(8192), 'warn', 0, .13) + text(X0+8, Y(8192)+22, f'留给输出 {cm(K["reserve"])}', 'muted', 14)
for v in (0, 2048, 4096, 6144, 8192): b += text(X0-6, Y(v)+5, '0' if not v else f'{v//1024}K', 'muted', 13, 'end')
for i, c in enumerate(FULL):
    x = X0 + i*bw + 9; w = bw - 18
    b += rect(x, Y(c['in']), w, Y(0) - Y(c['in']), 'accent', 2)
    if i in (4, 5):
        g = nc[i]['in']; b += box(x-3, Y(g), w+6, Y(0)-Y(g), 'warn', 1.6, 2, '4 3')
        b += text(x+w/2, Y(g)-6, cm(g), 'warn', 14, 'middle')
    b += text(x+w/2, Y(c['in'])-6, cm(c['in']), 'accent', 13.5, 'middle')
    b += text(x+w/2, Y(0)+18, str(i+1), 'muted', 14, 'middle')
b += line(X0, Y(K['limit']), X0+XW, Y(K['limit']), 'warn', 1.8) + text(X0+8, Y(K['limit'])+18, f'输入上限 {cm(K["limit"])}', 'warn', 14)
b += line(X0, Y(TRIG), X0+XW, Y(TRIG), 'fg', 1.2, '2 4') + line(X0, Y(0), X0+XW, Y(0), 'line', 1.5) + text(X0+XW/2, Y(0)+38, '第几次请求', 'muted', 14, 'middle')
figs['fig5'] = fig(480, Y(0)+46, '每次请求的输入 token 与窗口上限', b, f'图 5　蓝柱是完整运行时每次请求的大小；点线是 60% 的清理线（{cm(math.floor(TRIG))}）。橙色虚框是「不清理」时的第 5、6 次：第 6 次越过了上限。')

# 图 6：规则清理与模型摘要
b5 = D['req5']; fixed = r1['sys'] + r1['tools'] + r1['user'] + r1['head']; tot = FULL[4]['before']; sc = 290 / tot; x0 = 100
rest = tot - fixed - FULL[0]['resTok']
b = text(8, 20, '第 5 次请求', 'muted', 14)
for i, (name, mid, col, total, tcol) in enumerate((('清理前', FULL[0]['resTok'], 'ok', tot, 'fg'), ('换成占位', S['ph'], 'fg', FULL[4]['in'], 'fg'), ('写成摘要', S['at'], 'accent', SUMAFTER, 'accent'))):
    y = 34 + i*50; b += text(x0-10, y+20, name, 'fg', 15, 'end')
    b += rect(x0, y, fixed*sc, 28, 'line', 2) + rect(x0+fixed*sc, y, max(mid*sc, 3.5), 28, col, 1) + rect(x0+fixed*sc+max(mid*sc, 3.5), y, rest*sc, 28, 'muted', 2, .55)
    b += text(x0 + fixed*sc + max(mid*sc, 3.5) + rest*sc + 8, y+20, cm(total), tcol, 15)
b += text(x0 + fixed*sc + FULL[0]['resTok']*sc/2, 54, '第 1 次的搜索结果', 'bg', 15, 'middle')
b += text(220, 104, '一条规则，不用调模型', 'fg', 14) + text(220, 154, f'多调一次模型：读 {cm(S["qt"])}，写 {S["at"]}', 'accent', 14)
figs['fig6'] = fig(480, 172, '同一段旧结果用规则清掉和用模型写成摘要的对比', b, '图 6　同一段旧结果的两种处理。中间一行由程序换成一句占位；最下面一行另外调了一次模型，由它读完再写成摘要。')

# 图 7：逐 token 对齐
def show(t): return t.replace('\n', '↵').replace(' ', '␣')
def cells(x, y, ps, ncommon, colA='ok', colB='warn', dim=False):
    s = ''
    for i, t in enumerate(ps):
        t = show(t); w = 12 + tw(t, 14); same = i < ncommon
        s += box(x, y, w, 28, colA if same else colB, 1.5 if same else 2, 4, tint=None if same else colB) + text(x + w/2, y+19.5, t, 'fg' if same else colB, 14, 'middle'); x += w + 4
    return s, x
al = D['align']; b = text(8, 20, '只在末尾追加', 'fg', 15, weight=600)
okA, okB = al['ok']['a'][-3:], al['ok']['b'][11:18]
s, xe = cells(64, 32, okA, 3); b += text(8, 51, '第 6 次', 'muted', 14) + s + text(xe + 8, 51, '到这里结束', 'muted', 14)
s, _ = cells(64, 68, okB, 3); b += text(8, 87, '第 7 次', 'muted', 14) + s
b += text(8, 134, '系统提示开头写当前时间', 'fg', 15, weight=600)
tsA, tsB = al['ts']['a'][9:19], al['ts']['b'][9:19]; nc_ = 5
assert tsA[:nc_] == tsB[:nc_] and tsA[nc_] != tsB[nc_], (tsA, tsB)
s, _ = cells(64, 146, tsA, nc_); b += text(8, 165, '第 6 次', 'muted', 14) + s
s, _ = cells(64, 182, tsB, nc_); b += text(8, 201, '第 7 次', 'muted', 14) + s
figs['fig7'] = fig(480, 218, '第 6 次和第 7 次请求逐 token 对齐', b, f'图 7　两次请求逐个 token 对齐，绿框是相同的，橙框从第一个不同的 token 开始。上面：前 {cm(pf["ok"][7]["hit"])} 个都相同。下面：第 {pf["ts"][7]["hit"]+1} 个就不同了，后面的文字虽然一样，也全部不算。')

# 图 8：四种拼法
b = ''; sc = 230 / pf['last'][7]['total']
for i, (k, name) in enumerate((('ok', '稳定的放前面'), ('ts', '开头写时间'), ('rot', '工具换了顺序'), ('last', '工具放到最后'))):
    r = pf[k][7]; y = 10 + i*40; miss = r['total'] - r['hit']
    b += text(108, y+20, name, 'fg', 15, 'end') + rect(118, y, r['hit']*sc, 28, 'ok', 2) + rect(118 + r['hit']*sc, y, miss*sc, 28, 'warn', 2)
    b += text(118 + r['total']*sc + 8, y+20, f'重算 {cm(miss)}', 'warn' if miss > 200 else 'ok', 15)
figs['fig8'] = fig(480, 172, '第 7 次请求在四种拼法下有多少能直接用缓存', b, '图 8　第 7 次请求的四种拼法。绿色和上一次完全相同，可以直接用缓存；橙色要重新算。')

# 图 9：按需加载
b = ''; mx = PRE + FULL[0]['in']; x0 = 126; sc = 270 / mx; xl = x0 + K['limit']*sc
for i, (name, base, extra, total, col) in enumerate((('只有 4 个工具', FULL[0]['in'], 0, FULL[0]['in'], 'fg'), (f'再加 {NT} 个', FULL[0]['in'], PRE, mx, 'warn'), ('只加搜索工具', FULL[0]['in'], T['search'], FULL[0]['in'] + T['search'], 'ok'))):
    y = 34 + i*44; b += text(x0-10, y+20, name, 'fg', 15, 'end') + rect(x0, y, base*sc, 28, 'accent', 1) + (rect(x0+base*sc, y, max(extra*sc, 2), 28, col, 1) if extra else '')
    b += text((x0 + total*sc if total > 6144 else x0 + (base+extra)*sc) + 9, y+20, cm(total), col, 15)
b += line(xl, 26, xl, 34 + 3*44, 'warn', 1.8, '5 4') + text(xl, 18, f'输入上限 {cm(K["limit"])}', 'warn', 14, 'middle')
figs['fig9'] = fig(480, 34 + 3*44 + 4, '第一次请求在三种情况下的大小', b, f'图 9　第一次请求有多大。橙色是 {NT} 个工具的完整定义，还没开始干活就超过了上限；换成一个搜索工具，只多出 {T["search"]} 个 token。')

# 图 10：str_replace 数几处
appl = D['app'].split('\n'); el = D['editLine']; i5 = next(i for i, l in enumerate(appl) if '8080' in l) + 1
def codeline(x, y, n, s, col='fg', maxc=44): s = s if len(s) <= maxc else s[:maxc-1] + '…'; return text(x+18, y, str(n), 'muted', 12.5, 'end') + mono(x+28, y, s, col)
def shortline(n):
    s = appl[n-1]
    return s.split(', name')[0] + ', … }' + (',' if s.endswith(',') else '') if 'name:' in s else s
b = text(8, 22, 'old_str 写 8080', 'fg', 15, weight=600) + text(470, 22, '2 处：拒绝', 'warn', 15, 'end')
def hot(x, y, s, sub, col): i = s.index(sub); return box(x + 28 + i*CW - 1.2, y-13, len(sub)*CW + 2.4, 18, col, 1.6, 3, tint=col)
L1 = [(i5-1, 46), (i5, 66), (i5+1, 86), (el-1, 118), (el, 138), (el+1, 158)]
for n, y in L1:
    s = shortline(n); b += (hot(8, y, s, '8080', 'warn') if n in (i5, el) else '') + codeline(8, y, n, s)
b += text(26, 103, '⋮', 'muted', 13, 'end')
b += text(8, 196, 'old_str 写整行', 'fg', 15, weight=600) + text(470, 196, '1 处：替换', 'ok', 15, 'end')
for n, y in ((el-1, 220), (el, 240), (el+1, 260)):
    s = shortline(n); b += (hot(8, y, s, s, 'ok') if n == el else '') + codeline(8, y, n, s)
figs['fig10'] = fig(480, 270, '精确替换先数原文在文件里出现几次', b, f'图 10　程序先数 old_str 在 app.js 里出现几次。上面：第 {i5} 行的商品编号和第 {el} 行的端口都是 8080，分不清该改哪处。下面：整行只有一处。')

# 图 11：apply_patch 怎么定位
b = ''
PL = [(el-2, 'fg', '① @@ 找到这一行'), (el-1, 'fg', '② 上文，对上'), (el, 'warn', '③ 要删的，对上'), (el+1, 'fg', '④ 下文，对上')]
for i, (n, col, note) in enumerate(PL):
    y = 28 + i*32; s = appl[n-1]
    b += rect(4, y-17, 472, 25, col if n == el else 'fg', 4, .16 if n == el else .06) + codeline(4, y, n, s, col) + text(472, y, note, 'warn' if n == el else 'muted', 14, 'end')
b += arrow(46, 138, 46, 160, 'ok') + text(58, 154, '全部对上了，才动手换', 'ok', 14)
b += rect(4, 164, 472, 25, 'ok', 4, .18) + codeline(4, 181, el, D['newLine'], 'ok')
figs['fig11'] = fig(480, 196, '补丁先用 @@ 行定位，再逐行核对上下文', b, '图 11　程序拿着补丁在 app.js 里找位置：先跳到 @@ 指的那一行，再往下逐行核对。四行都对上，才把第 28 行换掉。')

# 图 12：三种格式 × 四种错
COLS = ['写对了', '缩进错', '原文抄错', '只抄一段', '偷懒']
def verdict(kind, e):
    v = E[e][kind]
    return None if v is None else ('改成了' if v.get('ok') else '拒绝')
GR = [('整份重写', F['whole']['tok'], ['改成了', None, None, None, '悄悄丢代码']), ('精确替换', F['str']['tok'], ['改成了', verdict('str', '缩进多一格'), verdict('str', '原文抄错'), verdict('str', '只抄一小段'), None]),
      ('补丁', F['patch']['tok'], ['改成了', verdict('patch', '缩进多一格'), verdict('patch', '原文抄错'), verdict('patch', '只抄一小段'), None])]
assert GR[1][2][1:4] == ['拒绝']*3 and GR[2][2][1:4] == ['改成了', '拒绝', '拒绝']
b = ''.join(text(128 + j*76, 22, c, 'muted', 14, 'middle') for j, c in enumerate(COLS))
for i, (name, tok, vs) in enumerate(GR):
    y = 34 + i*54; b += text(8, y+18, name, 'fg', 15, weight=600) + text(8, y+37, f'{tok} token', 'muted', 13.5)
    for j, v in enumerate(vs):
        x = 128 + j*76 - 35; col = {'改成了': 'ok', '拒绝': 'fg', '悄悄丢代码': 'warn', None: 'line'}[v]
        b += box(x, y, 70, 44, col, 1.5, 6, tint=None if v is None else col)
        if v == '悄悄丢代码': b += text(x+35, y+19, '悄悄', col, 14, 'middle') + text(x+35, y+36, '丢代码', col, 14, 'middle')
        elif v: b += text(x+35, y+27, v, col, 14.5, 'middle')
figs['fig12'] = fig(480, 34 + 3*54, '三种编辑格式遇到四种常见错误时的结果', b, '图 12　每一格是真解析器的结果。空着的是没有这一项：整份重写不用抄原文去匹配，另两种不会整段省略。「拒绝」不是坏事：文件没动，模型还能看到原因再写一次。橙色那格才危险：程序报成功，代码却少了。')

# 图 13：SWE-agent 的对照
SW = [('只给命令行', 11.0, 'line'), ('没有编辑工具', 10.3, 'line'), ('编辑出错不提示', 15.0, 'line'), ('保留全部历史', 15.0, 'line'), ('SWE-agent 完整版', 18.0, 'accent')]
b = ''
for i, (n, v, col) in enumerate(SW):
    y = 8 + i*36; b += text(140, y+19, n, 'accent' if col == 'accent' else 'fg', 15, 'end', 600 if col == 'accent' else None) + rect(150, y, v*13.6, 26, col, 3) + text(150 + v*13.6 + 8, y+19, f'{v:.1f}%', 'accent' if col == 'accent' else 'muted', 15)
figs['fig13'] = fig(480, 8 + 5*36, '同一个模型换不同的 harness，解决 GitHub 问题的比例', b, '图 13　同一个 GPT-4 Turbo，在 SWE-bench Lite 的 300 个真实 GitHub 问题上修好的比例。中间三根各去掉或换掉完整版的一处。数据来自 SWE-agent 论文（2024）的表 1 和表 3。')

# ———— 输出 ————
toy = {'calls': [{k: c.get(k) for k in ('in', 'out', 'resTok', 'tool', 'before', 'freed')} for c in FULL], 'runs': {k: {'result': v['result'], 'pass': v['pass'], 'calls': len(v['calls'])} for k, v in R.items()}, 'prefix': PF,
       'tools': {k: T[k] for k in ('four', 'each', 'issue', 'search', 'skill')}, 'fmt': {k: v['tok'] for k, v in F.items()}, 'sum': {k: S[k] for k in ('qt', 'at', 'ph', 'res')}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/agent-harness/index.html'; lab_ = LAB.read_text(encoding='utf-8')
hx = (HERE / 'harness.js').read_text(encoding='utf-8').rstrip('\n'); assert '</script' not in hx
if '/*HARNESS*/' in lab_:
    lab_ = re.sub(r'/\*HARNESS\*/.*?/\*ENDHARNESS\*/', lambda m: '/*HARNESS*/\n' + hx + '\n/*ENDHARNESS*/', lab_, flags=re.S); LAB.write_text(lab_, encoding='utf-8')
else: print('!! 实验页里没有 HARNESS 标记')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), used ^ set(figs)
order = re.findall(r'\{\{fig(\d+)\}\}', src); assert order == sorted(order, key=int), order
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/agent-harness.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if len(v) < 40}, ensure_ascii=False))
