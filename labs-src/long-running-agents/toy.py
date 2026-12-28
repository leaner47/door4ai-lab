"""「一个窗口做不完的活」的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/long-running-agents/toy.py
  → 生成 src/content/blog/long-running-agents.md（把 article.src.md 里的 {{figN}}、{{n:名字}}、{{out:名字}} 填好）
  → 写出 toy.json，并写进实验页 /*TOY*/…/*END*/ 与 /*APP*/…/*END*/ 之间
relay.py：窗口接力的账（千 token 的整数）。handoff.py：三样交接物，和在临时目录里真的跑一遍 git 与检查。
ledger.js / checks.js / build.mjs：记账网页每一步的真实源码，和两套检查。
"""
import json, math, pathlib, re, subprocess, io, contextlib
import handoff as H
from relay import relay, total, parts, stop_line
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLUG = 'long-running-agents'
def count(xs):
    r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps(xs), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

# ———— 窗口接力 ————
A = relay(); B = relay(look=6, clean=0, stop=True)
ONLY_STOP = relay(stop=True); ONLY_NOTE = relay(look=6, clean=0)
TA, TB, TS, TN = (total(w) for w in (A, B, ONLY_STOP, ONLY_NOTE))
assert (TA, TB, len(A), len(B)) == (480, 232, 5, 3)
PA, PB = parts(A), parts(B)
BY_N = [(n, total(relay(n)), total(relay(n, look=6, clean=0, stop=True))) for n in range(1, 11)]
w_ = lambda v: f'{v / 10:.1f}'.rstrip('0').rstrip('.')          # 千 token → 「万」

# ———— 停手线 ————
CURVE = [(T, *stop_line(T)) for T in range(0, 81)]
BEST = min(CURVE, key=lambda t: (round(t[1], 6), t[0])); AT0, AT45, AT70 = CURVE[0], CURVE[45], CURVE[70]

# ———— 记账网页：真的跑 ————
V = H.versions(); O = H.relay_run(V)
OLD = H.feature_list((1, 2, 3, 4)); GOODEDIT = H.feature_list((1, 2, 3, 4, 5))
CUT = OLD[:5]; SOFT = json.loads(json.dumps(GOODEDIT)); SOFT[4]['steps'][1] = '点保存以后没有报错'
GUARD = [('把第 5 项改成 true', H.check_edit(OLD, GOODEDIT)), ('把第 6 项整个删掉', H.check_edit(OLD, CUT)), ('改了第 5 项的步骤，再标成 true', H.check_edit(OLD, SOFT))]
BUGGY = V[(6, 'nosave', 'nobom')]
E2E_OK = sum(r['ok'] for r in BUGGY['e2e']); UNIT_OK = sum(r['ok'] for r in BUGGY['unit'])
assert (E2E_OK, UNIT_OK) == (4, 6)

# ———— 接力的循环：真的跑，agent_loop 换成一个按剧本改清单的假货 ————
LOOP = '''def relay(max_windows=20):
    before = -1
    for n in range(1, max_windows + 1):
        # ①
        prompt = FIRST if n == 1 else NEXT
        messages = [{"role": "user", "content": prompt}]
        # ②
        agent_loop(messages)
        # ③
        features = json.load(open("feature_list.json"))
        now = sum(f["passes"] for f in features)
        print(f"窗口 {n} 结束，通过 {now}/{len(features)}")
        if now == len(features):
            return "全部通过"
        # ④
        if now <= before:
            return "这个窗口没有推进，停下来叫人看"
        before = now
    return "窗口用完了，停下来叫人看"'''
def run_loop(script):
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp()); f = d / 'feature_list.json'; it = iter(script); buf = io.StringIO()
    env = {'json': json, 'FIRST': '', 'NEXT': '', 'open': lambda p: open(d / p, encoding='utf-8'), 'agent_loop': lambda m: f.write_text(H.dump(H.feature_list(next(it))), encoding='utf-8')}
    exec(LOOP, env)
    with contextlib.redirect_stdout(buf): r = env['relay']()
    f.unlink(); d.rmdir(); return buf.getvalue() + r
LOOP_OK = run_loop([(1, 2), (1, 2, 3, 4), (1, 2, 3, 4, 5, 6)]); LOOP_STUCK = run_loop([(1, 2), (1, 2, 3, 4), (1, 2, 3, 4)])
NEXT = '''你在接着做一个记账网页。这是全新的窗口，
前面几个窗口的对话你看不到。

开场，按顺序做：
1. 看目录
2. 读 progress.md、git log、git status，
   有没提交的半成品，先退回上一次提交
3. 跑 node check.mjs --passed，
   有没通过的先修
4. 从 feature_list.json 里挑编号最小的、
   没通过的一项

做事：
一次只做一项。真的跑过检查，才能把它的
passes 改成 true，清单的别处不许动。
每通过一项就提交一次。

收尾：
剩下的窗口不够再做一项时，
改写 progress.md，提交，停下。'''

# ———— 交接单：会话记录里的条目，和下一个窗口会问的六件事 ————
QS = [('哪几项做完了', '功能清单', 10), ('怎么跑检查', '进度文件', 4), ('有没有改了一半的', 'Git', 3), ('金额为什么存 1280', '进度文件', None), ('试过什么不行', '进度文件', 7), ('用户对导出的要求', '功能清单', None)]
LOOK_BASE = 6
assert LOOK_BASE + sum(c for *_, c in QS if c) == 30
ENTRIES = [  # (会话里发生的事, 写进交接单的一句, 答哪个问题)
    ('用户说：导出的文件我要用 Excel 打开', '用户要求：导出的文件要能用 Excel 直接打开，中文不乱码。', 5),
    ('读了 app.js 全文', 'app.js 全文：\n' + V[(4, 'sort')]['code'], None),
    ('决定金额存成整数，单位是分', '金额存成整数，单位是分。存小数的话，0.1 + 0.2 会多出零头。', 3),
    ('按钮颜色改了三次，最后用蓝色', '按钮颜色先试了绿色，又试了灰色，最后定成蓝色。', None),
    ('删除时用屏幕上第几行去删，删错了', '试过不行：删除时把「屏幕上第几行」当成「账本里第几笔」，筛选后会删错。', 4),
    ('写了 check.mjs，跑通了', '怎么检查：node check.mjs 查全部；加 --passed 只查已经通过的。', 1),
    ('查了一篇讲日期写法的网页', '看了一篇讲日期写法的网页，里面介绍了很多种格式，各有优缺点。', None),
    ('第 4 项的检查通过', '第 1 到 4 项通过，第 5、6 项没做。', 0),
    ('一个窗口做了两项，很顺利', '今天进展很顺利，代码结构清晰，整体质量不错。', None),
    ('提交了第 4 项', '最后一次提交是第 4 项，没有改了一半的文件。', 2),
]
TK = count([H.dump(OLD), H.GOOD, H.BAD, O['log4'], NEXT, '\n'.join(BUGGY['lines'])] + [e[1] for e in ENTRIES])
T_LIST, T_GOOD, T_BAD, T_LOG, T_NEXT = TK[:5]; ENT_TK = TK[6:]
T_THREE = T_LIST + T_GOOD + T_LOG
GOODSET = [i for i, e in enumerate(ENTRIES) if e[2] is not None]; T_NOTE = sum(ENT_TK[i] for i in GOODSET)

# ———— 压缩与重置各留下多少（示意） ————
KEEP, WROTE = 0.9, 0.8
RET = [(k, KEEP ** k, WROTE if k else 1.0, 1 - (1 - WROTE) * (1 - KEEP ** k) if k else 1.0) for k in range(0, 9)]

# ———— 三种验收（示意） ————
P1 = 0.7; CATCH = [('自己看一眼', 0.2), ('单元测试', 0.5), ('像用户一样点一遍', 0.9)]
ACC = []
for name, c in CATCH:
    slip = (1 - P1) * (1 - c); acc = P1 + slip
    ACC.append(dict(name=name, c=c, caught=(1 - P1) * c, slip=slip, acc=acc, good=P1 / acc, tries=1 / acc))

# ———— Anthropic 2026-03 文中第二版的花费表 ————
V2 = [('规划', 0.46), ('做', 71.08), ('验收', 3.24), ('做', 36.89), ('验收', 3.09), ('做', 5.88), ('验收', 4.06)]
QA = sum(v for k, v in V2 if k == '验收'); V2T = sum(v for _, v in V2); REDO = 36.89 + 5.88
assert abs(V2T - 124.70) < 1e-9

pc = lambda v, d=1: f'{v * 100:.{d}f}%'
usd = lambda v: f'{v:.2f}'
N = {
    'ta': w_(TA), 'tb': w_(TB), 'ts': w_(TS), 'tn': w_(TN), 'save': w_(TA - TB),
    'pa_item': w_(PA['item']), 'pa_look': w_(PA['look']), 'pa_clean': w_(PA['clean']), 'pa_half': w_(PA['half']), 'pa_waste': w_(PA['look'] + PA['clean'] + PA['half']),
    'pb_look': w_(PB['look']), 'pa_waste_pc': pc((PA['look'] + PA['clean'] + PA['half']) / TA, 0),
    't_list': str(T_LIST), 't_good': str(T_GOOD), 't_bad': str(T_BAD), 't_log': str(T_LOG), 't_three': str(T_THREE), 't_next': str(T_NEXT), 't_note': str(T_NOTE),
    'half_n': str(V[(2, 'half')]['n']), 'full_n': str(V[(6,)]['n']),
    's0': f'{AT0[1]/10:.1f}', 's0b': f'{AT0[2]:.2f}', 's45': f'{AT45[1]/10:.1f}', 's70': f'{AT70[1]/10:.1f}', 's0x': f'{(AT0[1]-AT45[1])/10:.1f}', 's70x': f'{(AT70[1]-AT45[1])/10:.1f}',
    **{f'k{k}{t}': f'{v:.3f}' for k, a, b, c in RET for t, v in zip('abc', (a, b, c))}, **{f'kp{k}{t}': pc(v, 0) for k, a, b, c in RET for t, v in zip('abc', (a, b, c))},
    **{f'ac{i}_{k}': v for i, a in enumerate(ACC) for k, v in dict(caught=f'{a["caught"]*100:.0f}', slip=f'{a["slip"]*100:.0f}', acc=f'{a["acc"]*100:.0f}', good=pc(a['good']), goodm=pc(a['good']).replace('%', '\\%'), goodm0=pc(a['good']), tries=f'{a["tries"]*100:.0f}', tok=f'{a["tries"]*350:.0f}').items()},
    'qa': usd(QA), 'qapc': pc(QA / V2T), 'v2': usd(V2T), 'redo': usd(REDO), 'redopc': pc(REDO / V2T, 0),
    'loop': LOOP, 'loop_ok': LOOP_OK, 'loop_stuck': LOOP_STUCK, 'next': NEXT, 'good': H.GOOD.rstrip(), 'bad': H.BAD.rstrip(), 'list2': H.dump(H.feature_list(()))[:-1],
    'item5': json.dumps(H.feature_list(())[4], ensure_ascii=False, indent=2),
    'guard0': GUARD[0][1], 'guard1': GUARD[1][1], 'guard2': GUARD[2][1],
    'half_err': V[(2, 'half')]['e2e'][0]['why'], 'e5': BUGGY['e2e'][4]['why'], 'e6': BUGGY['e2e'][5]['why'],
    'unit_out': '\n'.join(f'{r["id"]} {r["name"]}  通过' if r['ok'] else '?' for r in BUGGY['unit']),
    'e2e_out': '\n'.join(f'{r["id"]} {r["name"]}  ' + ('通过' if r['ok'] else '没通过：' + r['why']) for r in BUGGY['e2e']),
}
import inspect
N['guard'] = inspect.getsource(H.check_edit).rstrip()
N['ntable'] = '\n'.join(f'| {n} | {w_(a)} | {w_(b)} | {w_(a - b)} |' for n, a, b in BY_N[:6])

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    extra = (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def rect(x, y, w, h, col, rx=4, op=1): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{h:.1f}" rx="{rx}" style="fill:var(--{col}){";opacity:" + str(op) if op != 1 else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:" + dash if dash else ""}"/>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * .8, y2 - L * math.sin(ang) * .8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def tick(x, y, col, ok=True):
    d = f'M{x-6:.1f} {y:.1f} l4.5 5 l8.5 -10' if ok else f'M{x-5:.1f} {y-5:.1f} l10 10 m0 -10 l-10 10'
    return f'<path d="{d}" {S_(col, 2.6)} stroke-linecap="round" stroke-linejoin="round"/>'
def fig(n, w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>图 {n}　{cap}</figcaption>\n</figure>'

# 一段窗口用量：蓝 = 做成的功能，橙 = 浪费，绿 = 读交接物，灰 = 第一次开工
NAME = {'first': '开工', 'look': '摸现场', 'clean': '收拾', 'half': '半成品'}
def seg(x, y, w, h, kind, amt, k, note=False):
    if kind == 'half':
        return box(x + 1, y + 1, w - 2, h - 2, 'warn', 1.8, 4, '5 4') + text(x + w / 2, y + h / 2 + 5, f'第 {k} 项 {w_(amt)}', 'warn', 14, 'middle')
    col, op = {'first': ('muted', 1), 'item': ('accent', 1), 'clean': ('warn', .72), 'look': ('ok' if note else 'warn', 1)}[kind]
    s = rect(x + 1, y, w - 2, h, col, 4, op)
    lab = f'第 {k} 项 {w_(amt)}' if kind == 'item' else ('' if note and kind == 'look' else (f'{NAME[kind]} {w_(amt)}' if kind != 'first' else ''))
    if lab: s += text(x + w / 2, y + h / 2 + 5, lab, 'paper', 14 if kind != 'clean' else 13, 'middle')
    return s
def row(segs, x0, y, sc, h=30, note=False):
    s = ''; x = x0
    for kind, amt, k in segs: s += seg(x, y, amt * sc, h, kind, amt, k, note); x += amt * sc
    return s, x
SC = 3.95; X0 = 66
def rows(wins, y0, note=False, dy=40):
    s = ''
    for i, w in enumerate(wins):
        y = y0 + i * dy
        b, x = row(w, X0, y, SC, 30, note)
        s += text(6, y + 20, f'窗口 {i + 1}', 'fg', 15) + b
    return s
figs = {}

# 图 1：断电和换窗口
b = ''
def strip(x, y, n, full, col='muted', dash=None):
    return ''.join(rect(x + i * 15, y, 12, 26, col, 3) if i < n else box(x + i * 15 + .8, y + .8, 10.4, 24.4, 'line', 1.4, 3) for i in range(full))
for i, (t, sub, n1, n2, col, r) in enumerate((('程序断电', '下一讲', 7, 7, 'muted', '从硬盘读回同一段历史，接着跑'), ('窗口满了', '这一讲', 10, 1, 'muted', '新窗口是空的，只有一句任务'))):
    y = 14 + i * 104
    b += text(8, y + 20, t, 'fg', 16, weight=600) + text(8, y + 42, sub, 'muted', 15)
    b += strip(92, y + 4, n1, 10, col)
    if i == 0: b += tick(217, y + 17, 'warn', False)
    b += arrow(256, y + 17, 300, y + 17, 'fg') + strip(312, y + 4, n2, 10, col)
    b += text(312 + 74, y + 54, r, 'muted', 14, 'middle') if i else text(462, y + 54, r, 'muted', 14, 'end')
figs['fig1'] = fig(1, 480, 180, '断电之后历史还在，换窗口之后历史没了', b, '一格是一圈的内容。上面：断电断的是程序，历史存在硬盘上就能原样读回来。下面：窗口满了，程序好好的，可是新开的窗口里什么都没有。')

# 图 2：第一个窗口
sc = 4.0; x0 = 10; y = 46
s, xe = row(A[0], x0, y, sc, 40)
b = text(x0, 24, '开工 1', 'muted', 15) + s
b += box(xe, y + 1, 15 * sc, 38, 'line', 1.5, 4, '5 4') + text(xe + 30, y + 25, '缺 1.5', 'muted', 14, 'middle')
b += line(xe, y - 14, xe, y + 58, 'fg', 2.2) + text(xe, y - 20, '窗口到头：10', 'fg', 15, 'middle', 600)
b += text(xe - 40, y + 80, '改到一半，断在这里', 'warn', 15, 'middle') + text(x0 + 4 * sc * 11.5, y + 80, '做成了两项', 'accent', 15, 'middle')
figs['fig2'] = fig(2, 480, 142, '第一个窗口的 10 万 token 怎么用掉的', b, '第一个窗口，单位是万 token。蓝色是做成的功能；橙色虚线框是第 3 项，做到一半，窗口用完了。')

# 图 3：下一个窗口看到什么
def page(x, y, w, lines, h, title='记账'):
    s = box(x, y, w, h, 'muted', 1.6, 8) + text(x + 10, y + 21, title, 'fg', 15, weight=600)
    s += box(x + w - 58, y + 7, 48, 21, 'accent', 1.4, 5) + text(x + w - 34, y + 22.5, '保存', 'accent', 13, 'middle')
    for i, t in enumerate(lines): s += text(x + 10, y + 50 + i * 22, t, 'fg', 14) + (text(x + w - 14, y + 50 + i * 22, '删', 'accent', 14, 'end') if t else '')
    return s
KNOWN = ['第 1、2 项做好了，试过', '第 3 项差一个月份的初值', '金额故意存成「分」', '导出要给 Excel 用', '下一步：补上初值，再加按钮']
b = text(8, 22, '上一个窗口知道的', 'fg', 15, weight=600)
b += box(2, 34, 214, 150, 'muted', 1.5, 8, '5 4')
for i, t in enumerate(KNOWN): b += text(12, 58 + i * 28, t, 'muted', 15)
b += line(228, 10, 228, 184, 'line', 1.5, '4 4') + text(244, 22, '硬盘上剩下的', 'fg', 15, weight=600)
b += text(244, 52, f'app.js，{V[(2, "half")]["n"]} 行', 'fg', 15)
b += page(244, 66, 228, [], 118) + text(358, 134, '记了三笔，列表是空的', 'warn', 15, 'middle')
figs['fig3'] = fig(3, 480, 194, '上一个窗口知道的事都没了，硬盘上只剩一个打不开列表的网页', b, '左边虚线框里是第 1 个窗口心里有数的事，都写在它自己的对话里，对话一关就没了。右边是第 2 个窗口能看到的全部。')
assert V[(2, 'half')]['lines'] == []

# 图 4：没有交接的五个窗口
b = rows(A, 6)
b += f'{rect(X0, 212, 13, 13, "accent", 3)}{text(X0 + 19, 224, "做成的功能", "muted", 14)}{rect(176, 212, 13, 13, "warn", 3)}{text(195, 224, "摸现场、收拾", "muted", 14)}{box(300, 212.5, 13, 12, "warn", 1.6, 3, "3 2")}{text(319, 224, "没做完，白费", "muted", 14)}'
figs['fig4'] = fig(4, 480, 234, '没有交接时五个窗口的用量', b, f'没有交接。五个窗口，一共 {w_(TA)} 万 token。最左边的灰色小块是第一次开工的 1 万。')

# 图 5：看着像做完
L3 = [s.replace('  ', ' ') for s in V[(3,)]['lines']]
b = page(8, 8, 236, [t[5:] for t in L3], 168) + text(18, 146, '月份：全部 ▾', 'muted', 14)
b += text(262, 28, '用户要的六项', 'fg', 15, weight=600)
for i, (n, _) in enumerate(H.FEATURES):
    ok = V[(3,)]['e2e'][i]['ok']
    b += tick(270, 48 + i * 24, 'accent' if ok else 'warn', ok) + text(286, 53 + i * 24, n, 'fg' if ok else 'warn', 15)
figs['fig5'] = fig(5, 480, 186, '做好三项的网页看上去像做完了，对照清单还差三项', b, '左边：只做好前 3 项的网页，能记、能删、能筛选。右边拿用户要的六项来对，还差一半。')
assert [r['ok'] for r in V[(3,)]['e2e']] == [True] * 3 + [False] * 3

# 图 6：清单在每个窗口结束时的样子
b = ''; cols = ['开工', '窗口 1', '窗口 2', '窗口 3']; done = [0, 2, 4, 6]
for j, c in enumerate(cols): b += text(218 + j * 72, 22, c, 'muted', 15, 'middle')
for i, (n, _) in enumerate(H.FEATURES):
    y = 36 + i * 32; b += text(8, y + 18, f'{i + 1} {n}', 'fg', 15)
    for j, d in enumerate(done):
        x = 218 + j * 72 - 30
        if i < d: b += rect(x, y, 60, 26, 'accent', 5) + text(x + 30, y + 18, 'true', 'paper', 14, 'middle')
        else: b += box(x + .8, y + .8, 58.4, 24.4, 'line', 1.5, 5) + text(x + 30, y + 18, 'false', 'muted', 14, 'middle')
figs['fig6'] = fig(6, 480, 232, '功能清单里 passes 一栏在各个窗口结束时的值', b, '清单里 passes 那一栏，从左到右是开工时和每个窗口结束时。一开始全是 false；整张表里会变的只有这一栏。')

# 图 7：六个问题，答案在哪一样交接物里
b = ''; cx = {'功能清单': 196, '进度文件': 272, 'Git': 336}
for k, x in cx.items(): b += text(x, 22, k, 'ok', 14, 'middle', 600)
b += text(424, 22, '哪里都没写', 'warn', 14, 'middle', 600)
for i, (q, where, cost) in enumerate(QS):
    y = 48 + i * 30; b += text(8, y + 5, q, 'fg', 15)
    for k, x in cx.items(): b += f'<circle cx="{x}" cy="{y}" r="{7 if k == where else 3}" {C("ok" if k == where else "line")}/>'
    b += text(424, y + 5, f'重新摸 {w_(cost)} 万' if cost else '只能猜', 'warn', 14, 'middle')
figs['fig7'] = fig(7, 480, 214, '接手时的六个问题各由哪一样交接物回答', b, '接手的人最先要问的六件事。绿色大点是答案以哪里为准。右边是哪里都没写时的代价（示意）。')

# 图 8：断在半路，退回最近一次提交
b = ''; y = 58; xs = [40, 140, 240]; ids = [l.split(' ')[0] for l in O['log2'].split('\n')[1:]][::-1]
b += line(xs[0], y, xs[-1], y, 'ok', 3) + line(xs[-1] + 11, y, 372, y, 'warn', 2.4, '6 5')
for x, i, t in zip(xs, ids, ('开工', '第 1 项', '第 2 项')):
    b += f'<circle cx="{x}" cy="{y}" r="10" {C("ok")}/>' + text(x, y - 20, t, 'fg', 15, 'middle') + text(x, y + 32, i, 'muted', 14, 'middle')
b += f'<circle cx="384" cy="{y}" r="10" {S_("warn", 2.2, "4 3")}/>' + text(384, y - 20, '第 3 项，改了一半', 'warn', 15, 'middle') + text(384, y + 32, '没有提交', 'warn', 14, 'middle')
b += f'<path d="M376 {y + 44} C 350 {y + 82}, 280 {y + 82}, 252 {y + 48}" {S_("fg", 2)}/>' + arrow(256, y + 53.5, 248, y + 42, 'fg', 2) + text(314, y + 96, 'git restore app.js', 'fg', 15, 'middle')
figs['fig8'] = fig(8, 480, 164, '每做完一项提交一次，断在半路可以退回上一次提交', b, '绿点是提交，每做完一项打一个。断在第 3 项中间，一条命令退回第 2 项做完时的样子。')

# 图 9：有交接的三个窗口
b = rows(B, 6, True)
b += line(X0 + 1000 * SC / 10, 0, X0 + 1000 * SC / 10, 122, 'line', 1.5, '4 4')
b += text(X0, 146, f'有交接：{w_(TB)}', 'fg', 16, weight=600) + rect(X0, 158, TB * .8, 20, 'accent', 4)
b += text(X0, 206, f'没有交接：{w_(TA)}', 'fg', 16, weight=600) + rect(X0, 218, TA * .8, 20, 'warn', 4)
figs['fig9'] = fig(9, 480, 246, '有交接时三个窗口的用量，以及和没有交接的总量对比', b, '有交接。每个窗口做两项就停，灰虚线是窗口的上限。绿色细条是读交接物的 0.6 万。下面两条是总用量，按比例画。')

# 图 10：停手线
b = ''; gx, gy, gw, gh = 52, 36, 410, 170; lo, hi = 22.5, 27
Xp = lambda T: gx + gw * T / 80; Yp = lambda v: gy + gh * (1 - (v - lo) / (hi - lo))
b += line(gx, gy + gh, gx + gw, gy + gh, 'line') + line(gx, gy, gx, gy + gh, 'line')
for v in (23, 24, 25, 26, 27): b += text(gx - 8, Yp(v) + 5, str(v), 'muted', 14, 'end')
for T in (0, 20, 45, 70): b += text(Xp(T), gy + gh + 20, w_(T) if T else '0', 'fg' if T == 45 else 'muted', 14, 'middle')
b += f'<polyline points="{" ".join(f"{Xp(T):.1f},{Yp(c / 10):.1f}" for T, c, _ in CURVE)}" {S_("accent", 2.6)}/>'
b += line(Xp(45), Yp(AT45[1] / 10), Xp(45), gy + gh, 'accent', 1.4, '4 4')
for t, col in ((AT0, 'warn'), (AT45, 'accent'), (AT70, 'fg')): b += f'<circle cx="{Xp(t[0]):.1f}" cy="{Yp(t[1] / 10):.1f}" r="5.5" {C(col)}/>'
b += text(Xp(0) + 14, Yp(AT0[1] / 10) - 9, f'从不停手 {AT0[1]/10:.1f}', 'warn', 15) + text(Xp(45), Yp(AT45[1] / 10) - 36, '够做最大的一项才开', 'accent', 15, 'middle') + text(Xp(45), Yp(AT45[1] / 10) - 16, f'{AT45[1]/10:.1f}', 'accent', 15, 'middle')
b += text(Xp(70) + 2, Yp(AT70[1] / 10) - 14, f'一个窗口只做一项 {AT70[1]/10:.1f}', 'fg', 15, 'end') + text(gx + gw, gy + gh + 40, '剩多少才开新的一项（万）', 'muted', 14, 'end') + text(8, 15, '总用量（万）', 'muted', 14)
figs['fig10'] = fig(10, 480, 254, '停手线定在不同位置时的平均总用量', b, '横轴是停手线：剩余不到这个数就不开新的一项。纵轴从 22.5 开始，看的是差别。最低点在 4.5，刚好够做最大的一项。')

# 图 11：压缩和重置
b = ''; x0 = 118; k = 34
def bar(y, title, sub, segs):
    s = text(8, y + 15, title, 'fg', 15, weight=600) + text(8, y + 33, sub, 'muted', 13); x = x0
    for w, col, lab, mode in segs:
        s += (rect(x + 1, y, w * k - 2, 30, col, 4) if mode else box(x + 1.5, y + .8, w * k - 3, 28.4, col, 1.6, 4))
        if lab: s += text(x + w * k / 2, y + 20, lab, 'paper' if mode else col, 14, 'middle')
        x += w * k
    return s
b += bar(8, '满了', '10 万', [(1, 'muted', '固定', 1), (6, 'fg', '早一些的对话', 0), (3, 'fg', '最近几圈', 0)])
b += bar(74, '压缩', '同一段对话', [(1, 'muted', '固定', 1), (1.2, 'warn', '摘要', 1), (3, 'fg', '最近几圈', 0)])
b += bar(140, '重置', '全新的窗口', [(1, 'muted', '固定', 1), (1.9, 'ok', '文件', 1)])
b += text(x0 + 5.2 * k + 12, 94, '模型临时写的，只在窗口里', 'warn', 14) + text(x0 + 2.9 * k + 12, 160, '一路写下来的，在硬盘上', 'ok', 14)
figs['fig11'] = fig(11, 480, 180, '窗口满了以后，压缩和重置各留下什么', b, '同一个装满的窗口，两种处理。「固定」是系统提示和工具清单，两种都不动。压缩画的是保留最近几圈原文的那一种。色块的长短是示意。')

# 图 12：留存曲线
b = ''; gx, gy, gw, gh = 52, 34, 400, 176
Xk = lambda q: gx + gw * q / 8; Yk = lambda v: gy + gh * (1 - (v - .4) / .6)
b += line(gx, gy + gh, gx + gw, gy + gh, 'line') + line(gx, gy, gx, gy + gh, 'line')
for v in (1, .8, .6, .4): b += text(gx - 8, Yk(v) + 5, pc(v, 0), 'muted', 14, 'end')
for q in range(0, 9): b += text(Xk(q), gy + gh + 20, str(q), 'muted', 14, 'middle')
for idx, col in ((1, 'warn'), (2, 'ok'), (3, 'accent')):
    b += f'<polyline points="{" ".join(f"{Xk(r[0]):.1f},{Yk(r[idx]):.1f}" for r in RET)}" {S_(col, 2.6)}/>' + ''.join(f'<circle cx="{Xk(r[0]):.1f}" cy="{Yk(r[idx]):.1f}" r="3.6" {C(col)}/>' for r in RET[1:])
b += text(Xk(5.1), Yk(RET[5][3]) - 14, '压缩，同时写文件', 'accent', 15) + text(Xk(5.6), Yk(.8) + 22, '重置，只靠文件', 'ok', 15) + text(Xk(4.6), Yk(RET[6][1]) + 24, '只压缩', 'warn', 15, 'end')
b += text(gx + gw, gy + gh + 40, '换过几次窗口', 'muted', 14, 'end') + text(8, 15, '还留着的事', 'muted', 14)
figs['fig12'] = fig(12, 480, 254, '换窗口次数和还留着的信息比例', b, f'示意：每压一次留住 {pc(KEEP, 0)}；写进文件的有 {pc(WROTE, 0)}，写进去就一直在。前两次压缩留得更多，从第三次起文件反超。')

# 图 13：三种验收，100 次交活
b = ''; x0 = 8; k = 3.95
for i, a in enumerate(ACC):
    y = 14 + i * 74; g, s_, c_ = P1 * 100, a['slip'] * 100, a['caught'] * 100
    b += text(x0, y + 14, a['name'], 'fg', 15, weight=600)
    b += rect(x0, y + 22, g * k - 2, 28, 'accent', 4) + text(x0 + g * k / 2, y + 41, f'做对了 {g:.0f}', 'paper', 14, 'middle')
    b += rect(x0 + g * k, y + 22, s_ * k - 2, 28, 'warn', 4) + (text(x0 + (g + s_ / 2) * k, y + 41, f'漏过 {s_:.0f}', 'paper', 14, 'middle') if s_ > 12 else '')
    b += box(x0 + (g + s_) * k + .8, y + 22.8, c_ * k - 1.6, 26.4, 'muted', 1.4, 4, '4 3') + (text(x0 + (g + s_ + c_ / 2) * k, y + 41, f'打回 {c_:.0f}', 'muted', 14, 'middle') if c_ > 12 else '')
    b += text(472, y + 41, pc(a['good']), 'fg', 16, 'end', 600)
b += text(472, 20, '清单里真对的', 'muted', 14, 'end')
figs['fig13'] = fig(13, 480, 218, '100 次交活在三种验收下，各有多少做对、漏过、打回', b, f'示意：100 次交活，70 次真的做对了。橙色是没做对却被标成通过的，最上面打回 {ACC[0]["caught"]*100:.0f} 次，最下面漏过 {ACC[2]["slip"]*100:.0f} 次。')

# 图 14：项数和总用量
b = ''; gx, gy, gw, gh = 48, 26, 400, 180
Xn = lambda n: gx + gw * (n - .5) / 8; Yn = lambda v: gy + gh * (1 - v / 700)
b += line(gx, gy + gh, gx + gw, gy + gh, 'line') + line(gx, gy, gx, gy + gh, 'line')
for v in (0, 20, 40, 60): b += text(gx - 8, Yn(v * 10) + 5, str(v), 'muted', 14, 'end')
sel = BY_N[:8]
for idx, col in ((1, 'warn'), (2, 'accent')):
    pts = [(n, r[idx]) for r in sel for n in [r[0]] if r[idx] <= 700]
    b += f'<polyline points="{" ".join(f"{Xn(n):.1f},{Yn(v):.1f}" for n, v in pts)}" {S_(col, 2.6)}/>' + ''.join(f'<circle cx="{Xn(n):.1f}" cy="{Yn(v):.1f}" r="4" {C(col)}/>' for n, v in pts)
for n in range(1, 9): b += text(Xn(n), gy + gh + 20, str(n), 'muted', 14, 'middle')
b += text(Xn(6) - 12, Yn(480) - 4, f'没有交接 {w_(TA)}', 'warn', 15, 'end') + text(Xn(6) + 6, Yn(232) + 24, f'有交接 {w_(TB)}', 'accent', 15)
b += text(gx + gw, gy + gh + 40, '一共几项', 'muted', 14, 'end') + text(8, 15, '总用量（万）', 'muted', 14)
figs['fig14'] = fig(14, 480, 250, '功能项数和两种做法的总用量', b, '一项、两项时两个点叠在一起：一个窗口就够，交接没有用武之地。从第三项起才分开。')

# ———— 输出 ————
toy = {'qs': [[q, w, c] for q, w, c in QS], 'lookBase': LOOK_BASE, 'entries': [[a, t, q, k] for (a, t, q), k in zip(ENTRIES, ENT_TK)], 'good': GOODSET,
       'badIdx': [8], 'names': [f[0] for f in H.FEATURES], 'steps': [f[1] for f in H.FEATURES], 'p1': P1, 'catch': [[n, c] for n, c in CATCH], 'keep': KEEP, 'wrote': WROTE,
       'expect': {'ta': TA, 'tb': TB, 'ts': TS, 'tn': TN, 'curve': [round(c, 4) for _, c, _ in CURVE], 'note': T_NOTE}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
PATCH = '''// 补上漏掉的两处：记一笔时存进去，导出时加上 BOM
if (fix) { const old = open; open = (store) => { const p = old(store), { add, csv } = p; p.add = (...x) => { add(...x); p.save(); }; p.csv = () => '\\uFEFF' + csv(); return p; }; }
'''
LAB = ROOT / f'public/labs/{SLUG}/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8')
    app = BUGGY['code'] + '\n' + (HERE / 'checks.js').read_text(encoding='utf-8') + PATCH + 'return { open, CHECKS, UNITS, run };'
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    lab = re.sub(r'/\*APP\*/.*?/\*END\*/', lambda m: '/*APP*/\n' + app + '\n/*END*/', lab, flags=re.S)
    LAB.write_text(lab, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
src = re.sub(r'\{\{out:([a-z0-9_+]+)\}\}', lambda m: '\n'.join(O[k] for k in m[1].split('+')), src)
left = re.findall(r'\{\{[a-z0-9:_+]+\}\}', src)
assert not left, left
(ROOT / f'src/content/blog/{SLUG}.md').write_text(src, encoding='utf-8')
skip = {'loop', 'next', 'good', 'bad', 'list2', 'item5', 'guard', 'ntable', 'unit_out', 'e2e_out'}
print(json.dumps({k: v for k, v in N.items() if k not in skip}, ensure_ascii=False))
print('BEST', BEST, '| entries', ENT_TK, '| figs', len(figs))
