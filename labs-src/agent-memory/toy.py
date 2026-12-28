"""长期记忆一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/agent-memory/toy.py
  → 生成 src/content/blog/agent-memory.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 toy.json，并写进实验页 public/labs/agent-memory/index.html 的 /*TOY*/…/*END*/
三项打分在这里用 Python 算，再和实验页里的 JS（engine.mjs 原样取出来跑）对账；半年模拟只用实验页那一份。
token 数用实验页同源的 o200k 分词器（count_tokens.mjs）。只用标准库。
"""
import datetime, json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LAB = ROOT / 'public/labs/agent-memory/index.html'

def node(script, payload):
    r = subprocess.run(['node', str(HERE / script)], input=json.dumps(payload), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

# ———— 四条记忆：第 0 天 = 2026-11-07，每次会话隔 10 天，第 30 天提问 ————
D0 = datetime.date(2026, 11, 7); NOW = 30; DECAY = 0.995
WD = '一二三四五六日'
for day, wd in ((0, '六'), (10, '二'), (20, '五'), (25, '三'), (30, '一'), (39, '三'), (17, '二')):   # 正文里写到的星期几
    assert WD[(D0 + datetime.timedelta(day)).weekday()] == wd, (day, wd)
assert (D0 + datetime.timedelta(25)).isoformat() == '2026-12-02' and (D0 + datetime.timedelta(39)).isoformat() == '2026-12-16'
iso = lambda day: (D0 + datetime.timedelta(day)).isoformat()
# to：从第几天起不再成立（None = 还成立）；cos 是和「帮我订今晚的餐厅」的余弦（示意）
MEM = [dict(id='al', name='过敏', text='对花生过敏', day=0, imp=9, cos=0.62, to=None),
       dict(id='sh', name='上海', text='住在上海', day=0, imp=6, cos=0.70, to=10),
       dict(id='hz', name='杭州', text='住在杭州', day=10, imp=6, cos=0.71, to=None),
       dict(id='bj', name='出差', text='12 月 2 日去北京出差，住一晚', day=20, imp=3, cos=0.35, to=26)]
for m in MEM: m['h'] = (NOW - m['day']) * 24; m['rc'] = DECAY ** m['h']; m['line'] = f"- {m['text']}（{iso(m['day'])}）"
def minmax(xs):
    a, b = min(xs), max(xs); return [(x - a) / (b - a) for x in xs]
for key, out in (('cos', 'nc'), ('rc', 'nr'), ('imp', 'ni')):
    for m, v in zip(MEM, minmax([m[key] for m in MEM])): m[out] = v
for m in MEM: m['s2'] = m['nc'] + m['nr']; m['s'] = m['nc'] + m['nr'] + m['ni']; m['w'] = 3 * m['nc'] + 0.5 * m['nr'] + 2 * m['ni']
B = {m['id']: m for m in MEM}
rank = lambda key: [m['id'] for m in sorted(MEM, key=lambda m: -m[key])]
assert rank('cos')[:2] == ['hz', 'sh'] and rank('s2') == ['hz', 'bj', 'sh', 'al'] and rank('s') == ['al', 'hz', 'sh', 'bj'] and rank('w') == ['al', 'hz', 'sh', 'bj']
S_SH8 = B['sh']['nc'] + B['sh']['nr'] + (8 - 3) / (9 - 3); assert S_SH8 > B['al']['s'] > B['hz']['s']

ENG = node('engine.mjs', [dict(cos=m['cos'], h=m['h'], imp=m['imp']) for m in MEM])
assert all(abs(a - m['s']) < 1e-12 for a, m in zip(ENG['score'], MEM)), '实验页的打分和这里不一致'

# ———— token ————
RAW1 = '我住上海，对花生过敏。今天下雨不想出门，晚上在家做什么菜好？'
SUMM = '一位注意饮食的上海用户'
HEAD = '关于用户的记忆：\n'
L1 = ['住在上海', '对花生过敏', '下雨天不想出门', '推荐过番茄牛腩', '住在杭州', '周末收拾新家', '12 月 2 日去北京出差，住一晚', '北京最低 −4 ℃', '出差只带登机箱']   # 实验 01
texts = [m['line'] + '\n' for m in MEM] + [HEAD, RAW1, SUMM] + L1
cnt = dict(zip(texts, node('count_tokens.mjs', texts)))
for m in MEM: m['tok'] = cnt[m['line'] + '\n']
AVG = round(sum(m['tok'] for m in MEM) / 4)
NHALF = 1 + 180 * 3

f2 = lambda v: f'{v:.2f}'
f3 = lambda v: f'{v:.3f}'
N = {
    'need2': cnt['对花生过敏'] + cnt['住在杭州'], 'tkraw': cnt[RAW1], 'tkfact': cnt['对花生过敏'] + cnt['住在上海'], 'tksum': cnt[SUMM],
    'd2': f3(DECAY ** 2), 'd24': f3(DECAY ** 24), 'hl138': f3(DECAY ** 138), 'd30': f'{0.5 ** (1 / 720):.5f}',
    'rc_hz4': f'{B["hz"]["rc"]:.4f}', 'rc_al4': f'{B["al"]["rc"]:.4f}', 'rc_bj4': f'{B["bj"]["rc"]:.4f}',
    'nrm_num': f'{B["hz"]["rc"] - B["al"]["rc"]:.4f}', 'nrm_den': f'{B["bj"]["rc"] - B["al"]["rc"]:.4f}',
    's_sh8': f3(S_SH8), 'tokhead': cnt[HEAD], 'tok_al': B['al']['tok'], 'tok_hz': B['hz']['tok'], 'memblock': cnt[HEAD] + B['al']['tok'] + B['hz']['tok'],
    'avgtok': AVG, 'allhalf': f'{NHALF * AVG:,}'.replace(',', '{,}'), 'top5': 5 * AVG, 'pin': 5 * AVG + B['al']['tok'] + B['hz']['tok'],
    'miss': ENG['miss'], 'missavg': f'{ENG["missavg"]:.0f}', 'missw30': ENG['missw30'],
    'gap1': f3(B['hz']['s'] - B['sh']['s']), 'gap1p': f'{(B["hz"]["s"] - B["sh"]["s"]) / B["hz"]["s"] * 100:.0f}%',
    'gap3': f3(B['hz']['w'] - B['sh']['w']), 'gap3p': f'{(B["hz"]["w"] - B["sh"]["w"]) / B["hz"]["w"] * 100:.0f}%',
}
trim = lambda v: f'{v:.3f}'.rstrip('0').rstrip('.')
for k, m in B.items():
    N['c_' + k] = f2(m['cos']); N['rc_' + k] = f3(m['rc'])
    for a, b in (('nc_', 'nc'), ('nr_', 'nr'), ('ni_', 'ni')): N[a + k] = trim(m[b])
    N['s_' + k] = f3(m['s']); N['s2_' + k] = f3(m['s2']); N['w_' + k] = trim(m['w'])
assert ENG['missw'] == 0   # 正文写的是「一天都没漏」
assert N['rc_al'] == '0.027' and N['nc_al'] == '0.75' and AVG * 5 < 200

# ———— SVG 小工具：颜色只用 CSS 变量。相关 = accent 蓝，时近 = ok 绿，重要 = warn 橙；其余一律中性色 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col='muted', w=2):
    ang = math.atan2(y2 - y1, x2 - x1); L = 9; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=3): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col='muted', sw=1.5, dash=None, rx=6, fill='none'):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:{fill};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
SOFT = 'color-mix(in srgb,var(--fg) 7%,transparent)'
def shade(x, y, w, h, rx=6): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:{SOFT}"/>'
def card(x, y, w, h, lines, off=False, size=15, bold=False):
    b = box(x, y, w, h, 'line' if off else 'fg', 1.4, '5 4' if off else None, fill='none' if off else SOFT)
    lh = size * 1.4; y0 = y + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for i, s in enumerate(lines): b += text(x + w / 2, y0 + i * lh, s, 'muted' if off or (i and not bold) else 'fg', size if i == 0 else size - 1, 'middle')
    return b
def fig(w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
figs = {}

# 图 1：四次会话，四个窗口，外面一份笔记
b = ''; SES = [('11 月 7 日', ['我住上海，', '对花生过敏']), ('11 月 17 日', ['我搬到', '杭州了']), ('11 月 27 日', ['下周三去', '北京出差']), ('12 月 7 日', ['帮我订今晚', '的餐厅'])]
for i, (d, ls) in enumerate(SES):
    x = 6 + i * 119; b += text(x + 55, 18, d, 'muted', 15, 'middle') + box(x, 28, 110, 74, 'fg' if i == 3 else 'muted', 1.8 if i == 3 else 1.4, None if i == 3 else '5 4')
    b += text(x + 55, 60, ls[0], 'fg', 16, 'middle') + text(x + 55, 84, ls[1], 'fg', 16, 'middle')
    b += arrow(x + 55, 106, x + 55, 148) if i < 3 else arrow(x + 55, 148, x + 55, 106, 'fg')
    b += text(x + 64, 132, '写' if i < 3 else '读', 'muted' if i < 3 else 'fg', 15)
b += box(6, 152, 467, 50, 'fg', 1.6, fill=SOFT) + text(240, 183, '窗口外面的笔记：长期记忆', 'fg', 16, 'middle')
figs['fig1'] = fig(480, 208, '四次会话各是一个独立的窗口，窗口外面有一份共用的笔记', b, '图 1　上面四个框是四个窗口，聊完就清空，彼此看不见。能从左边传到右边的，只有下面那份笔记。')

# 图 2：抽取
b = text(8, 20, '11 月 7 日的对话', 'muted', 15) + text(268, 20, '写进笔记的', 'muted', 15)
rows = [('我住上海', '住在上海', '重要 6'), ('对花生过敏', '对花生过敏', '重要 9'), ('今天下雨不想出门', None, '不记：明天就没用了'), ('番茄牛腩吧（模型）', None, '不记：不是用户的事')]
for i, (src, m, note) in enumerate(rows):
    y = 34 + i * 48; b += shade(6, y, 178, 36) + text(16, y + 23.5, src, 'fg' if m else 'muted', 16)
    if m: b += arrow(192, y + 18, 258, y + 18, 'fg') + card(266, y, 122, 36, [m], size=16) + text(400, y + 23.5, note, 'warn', 16)
    else: b += text(268, y + 23.5, note, 'muted', 16)
figs['fig2'] = fig(480, 224, '一段对话里的四句，两句写成记忆，两句不记', b, '图 2　用户一口气说的前两句，拆成了两条。橙色是模型给的重要分，后面排序要用。')

# 图 3 / 6 / 7：打分条。行的顺序三张图不变，被取中的两条垫浅底
def bars(keys, total, top, label_total=True, scale=None):
    cols = {'cos': 'accent', 'nc': 'accent', 'nr': 'ok', 'ni': 'warn'}; b = ''; order = rank(total)
    for i, m in enumerate(MEM):
        y = 6 + i * 48; sel = m['id'] in order[:top]
        if sel: b += shade(0, y, 480, 42)
        b += text(12, y + 27, m['name'], 'fg' if sel else 'muted', 17, weight=600 if sel else None); x = 62
        for k in keys:
            w = m[k] * scale; b += rect(x, y + 9, w, 24, cols[k], 2) if w > 0.5 else ''; x += w
        b += text(x + 8, y + 27, f2(m[total]) if total == 'cos' else f3(m[total]), 'fg' if sel else 'muted', 16)
        b += text(470, y + 27, f'第 {order.index(m["id"]) + 1}', 'fg' if sel else 'muted', 16, 'end', 600 if sel else None)
    return b, 6 + 4 * 48
def legend(y, items):
    b = ''; x = 62
    for name, col in items: b += rect(x, y, 14, 14, col, 3) + text(x + 20, y + 12.5, name, 'muted', 15); x += 92
    return b
bd, h = bars(['cos'], 'cos', 2, scale=370)
figs['fig3'] = fig(480, h, '只按相关度给四条记忆排序，取前两条', bd, '图 3　蓝条是和「帮我订今晚的餐厅」的余弦（示意）。浅底是取中的两条：两个互相矛盾的住址。')
bd, h = bars(['nc', 'nr'], 's2', 2, scale=165)
figs['fig6'] = fig(480, h + 26, '相关加时近之后的四条得分', bd + legend(h + 6, [('相关', 'accent'), ('时近', 'ok')]), '图 6　加上绿色的时近。上海没有绿条，被挤到第三；出差只靠绿条就进了前两名。')
bd, h = bars(['nc', 'nr', 'ni'], 's', 2, scale=165)
figs['fig7'] = fig(480, h + 26, '相关、时近、重要三项相加之后的四条得分', bd + legend(h + 6, [('相关', 'accent'), ('时近', 'ok'), ('重要', 'warn')]), '图 7　再加上橙色的重要。过敏没有绿条，靠最长的橙条升到第一；出差没有橙条，掉到最后。')

# 图 4：衰减曲线
x0, y0, W, H = 44, 24, 420, 180; X = lambda h_: x0 + W * h_ / 760; Y = lambda v: y0 + H * (1 - v)
b = line(x0, y0 + H, x0 + W, y0 + H) + line(x0, y0, x0, y0 + H)
for v in (0, 0.5, 1): b += text(x0 - 8, Y(v) + 5, f'{v:g}', 'muted', 15, 'end')
for h_, s in ((240, '10 天'), (480, '20 天'), (720, '30 天')): b += text(X(h_), y0 + H + 21, s, 'muted', 15, 'middle') + line(X(h_), y0 + H, X(h_), y0 + H + 5)
b += line(x0, Y(.5), X(138), Y(.5), 'line', 1.2, '4 4') + line(X(138), Y(.5), X(138), y0 + H, 'line', 1.2, '4 4')
b += f'<polyline points="{" ".join(f"{X(k * 4):.1f},{Y(DECAY ** (k * 4)):.1f}" for k in range(191))}" {S_("ok", 2.6)}/>'
b += f'<circle cx="{X(138):.1f}" cy="{Y(.5):.1f}" r="4.5" {C("fg")}/>' + text(X(138) + 12, Y(.5) - 4, '138 h，剩一半', 'fg', 16)
for m, dx, anc in ((B['bj'], 10, 'start'), (B['hz'], 0, 'middle'), (B['al'], 4, 'end')):
    b += f'<circle cx="{X(m["h"]):.1f}" cy="{Y(m["rc"]):.1f}" r="5.5" {C("ok")}/>'
b += text(X(240) + 10, Y(B['bj']['rc']) - 6, f'出差 {f3(B["bj"]["rc"])}', 'ok', 16) + text(X(480), Y(B['hz']['rc']) - 13, f'杭州 {f3(B["hz"]["rc"])}', 'ok', 16, 'middle') + text(x0 + W + 12, Y(B['al']['rc']) - 34, '过敏、上海', 'ok', 16, 'end') + text(x0 + W + 12, Y(B['al']['rc']) - 14, f3(B['al']['rc']), 'ok', 16, 'end')
figs['fig4'] = fig(480, 234, '时近随时间衰减的曲线', b, '图 4　横轴是说过之后过了多久，纵轴是时近。前几天掉得快，后面越来越平。')

# 图 5：把时近拉到 0–1。上下两条线同一把尺子，都是 0 到 1
b = ''; Xa = Xb = lambda v: 60 + 380 * v
b += text(320, 48, '原来的时近', 'muted', 15, 'middle') + line(60, 62, 440, 62, 'muted', 1.5) + text(50, 67, '0', 'muted', 15, 'end') + text(450, 67, '1', 'muted', 15) + text(292, 160, '拉到 0 到 1 以后', 'muted', 15, 'middle') + line(60, 172, 440, 172, 'muted', 1.5)
for m, name, anc in ((B['al'], '过敏、上海', 'end'), (B['hz'], '杭州', 'start'), (B['bj'], '出差', 'middle')):
    xa, xb = Xa(m['rc']), Xb(m['nr'])
    b += line(xa, 68, xb, 166, 'line', 1.4, '4 4') + f'<circle cx="{xa:.1f}" cy="62" r="6" {C("ok")}/><circle cx="{xb:.1f}" cy="172" r="6" {C("ok")}/>'
    b += text(xa + {'end': 4, 'start': -4, 'middle': 0}[anc], 48, f3(m['rc']), 'ok', 16, anc) + text(xb, 197, trim(m['nr']), 'ok', 16, 'middle') + text(xb, 217, name, 'fg', 15, 'middle')
figs['fig5'] = fig(480, 226, '把三个时近值按比例拉到 0 到 1 之间', b, '图 5　上面三个点挤在 0 到 0.3 之间，拉开以后占满 0 到 1。先后没变，间隔的比例也没变。')

# 图 8：对账
b = text(8, 26, '新来的一条', 'muted', 15) + card(150, 6, 150, 34, ['住在杭州'], size=16)
b += arrow(225, 44, 225, 68) + text(236, 61, '找相近的', 'muted', 15)
b += text(8, 92, '已有的', 'muted', 15) + card(100, 72, 150, 34, ['[1] 住在上海'], size=16) + card(262, 72, 150, 34, ['[2] 对花生过敏'], size=16)
b += arrow(225, 110, 225, 134) + text(236, 127, '问模型：作废 [1]，再加新的', 'muted', 15)
b += text(8, 160, '笔记变成', 'muted', 15)
for i, (s, off, note) in enumerate((('住在上海', True, '到 11 月 17 日为止'), ('对花生过敏', False, ''), ('住在杭州', False, '11 月 17 日起'))):
    y = 140 + i * 40; b += card(100, y, 150, 34, [s], off, 16) + (text(264, y + 22.5, note, 'muted', 16) if note else '')
figs['fig8'] = fig(480, 260, '新的一条住在杭州写入之前先和旧条目对账', b, '图 8　写入之前多走两步：找相近的，问怎么处理。虚线框的那条作废了，但还留着。')

# 图 9：覆盖 与 标失效日期
def axis(x0, x1, d0, d1): return lambda d: x0 + (x1 - x0) * (d - d0) / (d1 - d0)
XD = axis(96, 462, 0, 32)
def bar(y, a, c, name, off=False, openend=False):
    xa, xc = XD(a), XD(c); fill = 'none' if off else 'color-mix(in srgb,var(--fg) 16%,transparent)'
    s = f'<rect x="{xa:.1f}" y="{y}" width="{xc - xa:.1f}" height="26" rx="4" style="fill:{fill};stroke:var(--{"muted" if off else "fg"});stroke-width:1.3"/>'
    return s + (text(xc - 6, y + 18.5, '→', 'fg', 15, 'end') if openend else '')
b = text(8, 20, '盖掉旧的：只剩一条', 'fg', 16, weight=600)
b += text(8, 74, '住在杭州', 'fg', 16) + bar(56, 10, 32, '', openend=True) + text(XD(3) + 8, 74.5, '没有记录', 'muted', 15)
b += text(8, 128, '标上失效日期：两条都在', 'fg', 16, weight=600)
b += text(8, 182, '住在上海', 'fg', 16) + bar(164, 0, 10, '', True) + text(8, 218, '住在杭州', 'fg', 16) + bar(200, 10, 32, '', openend=True)
for y1, y2, lab in ((50, 88, True), (158, 232, True)):
    for d, s, anc in ((3, '11 月 10 日', 'middle'), (30, '12 月 7 日', 'middle')):
        b += line(XD(d), y1 - 4, XD(d), y2, 'fg', 2) + (text(XD(d), y1 - 10, s, 'fg', 15, anc) if lab else '')
b += line(XD(10), 226, XD(10), 238, 'muted', 1.4) + text(XD(10), 254, '11 月 17 日搬家', 'muted', 15, 'middle')
figs['fig9'] = fig(480, 262, '盖掉旧地址和给旧地址标失效日期两种做法的对比', b, '图 9　两条竖线是两个问题问的日子。上半边，11 月 10 日那条线什么也碰不到；下半边，它碰到的是上海。带箭头的表示还没有截止日期。')

# 图 10：四条的有效期
b = ''
for i, (m, a, c) in enumerate(((B['al'], 0, 32), (B['sh'], 0, 10), (B['hz'], 10, 32), (B['bj'], 25, 26))):
    y = 34 + i * 40; dead = m['to'] is not None
    b += text(8, y + 19, m['name'], 'muted' if dead else 'fg', 17) + bar(y, a, c, '', dead, not dead)
    if m['id'] == 'bj': b += text(XD(a) - 8, y + 18.5, '12 月 2 日到 3 日', 'muted', 15, 'end')
    if m['id'] == 'sh': b += text(XD(c) + 8, y + 18.5, '到 11 月 17 日', 'muted', 15)
b += line(XD(30), 26, XD(30), 188, 'fg', 2) + text(XD(30), 18, '12 月 7 日', 'fg', 15, 'middle')
figs['fig10'] = fig(480, 194, '四条记忆各自成立的时间段，12 月 7 日只剩两条', b, '图 10　每一横条是这条记忆成立的时间。在竖线左边就到头的两条，今天不参加排名。')

# 图 11：半年里过敏的排名
R = ENG['ranks']; ym = max(R); x0, y0, W, H = 58, 16, 412, 180; X = lambda d: x0 + W * (d - 1) / 179; Y = lambda r: y0 + H * (r - 1) / (ym - 1)
b = shade(x0, y0 - 8, W, Y(5.5) - y0 + 8, 3) + line(x0, Y(5.5), x0 + W, Y(5.5), 'fg', 1.2, '5 4')
for r in (1, 3, 5, 7, 9): b += text(x0 - 8, Y(r) + 5, f'第 {r}', 'muted', 15, 'end') if r <= ym else ''
b += f'<polyline points="{" ".join(f"{X(i + 1):.1f},{Y(r):.1f}" for i, r in enumerate(R))}" {S_("line", 1)}/>'
for i, r in enumerate(R): b += f'<circle cx="{X(i + 1):.1f}" cy="{Y(r):.1f}" r="{3.2 if r > 5 else 2.2}" {C("fg" if r > 5 else "muted")}/>'
for d, anc in ((1, 'start'), (60, 'middle'), (120, 'middle'), (180, 'end')): b += text(X(d), y0 + H + 26, f'第 {d} 天', 'muted', 15, anc)
figs['fig11'] = fig(480, 228, '半年里过敏这条记忆每天的排名', b, f'图 11　每个点是一天。虚线以上进了前 5，虚线以下的 {ENG["miss"]} 个大点，是没取到过敏的日子。')

# 图 12：常驻与按需。常驻紧跟系统提示，再是按需，最后是用户的话
b = box(8, 12, 178, 84, 'fg', 1.8, fill=SOFT) + text(97, 38, '常驻', 'fg', 17, 'middle', 600) + text(97, 62, '对花生过敏', 'fg', 16, 'middle') + text(97, 84, '住在杭州', 'fg', 16, 'middle')
b += box(8, 114, 178, 124, 'muted', 1.5) + text(97, 140, '按需', 'fg', 17, 'middle', 600) + text(97, 167, '其余几百条', 'fg', 16, 'middle') + text(97, 193, '先去掉失效的', 'muted', 15, 'middle') + text(97, 217, '再打分排名', 'muted', 15, 'middle')
b += arrow(192, 60, 310, 107, 'fg') + text(248, 62, '整份读', 'fg', 15, 'middle') + arrow(192, 176, 310, 151, 'muted') + text(248, 192, '取前 5 条', 'fg', 15, 'middle')
b += box(302, 12, 170, 226, 'fg', 1.8) + text(387, 38, '这次的窗口', 'fg', 17, 'middle', 600)
for y, s, f_ in ((52, '系统提示', 0), (95, '常驻的 2 条', 1), (138, '取来的 5 条', 0), (181, '用户的话', 0)):
    b += box(316, y, 142, 34, 'fg' if f_ else 'muted', 1.3, fill=SOFT if f_ else 'none') + text(387, y + 22.5, s, 'fg', 16, 'middle')
figs['fig12'] = fig(480, 246, '常驻的几条整份读进窗口，按需的几百条打分取前五条', b, '图 12　上面一路不打分，每次都在；下面一路参加排名，取到哪几条看问题。')

# 图 13：一条错笔记
b = text(8, 26, '原话', 'muted', 15) + shade(74, 6, 300, 34) + text(86, 29, '给我妈订个蛋糕，她不吃芒果', 'fg', 16)
b += arrow(150, 44, 150, 72) + text(162, 64, '抽取时丢了「我妈」', 'muted', 15)
b += text(8, 98, '笔记', 'muted', 15) + card(74, 76, 152, 36, ['不吃芒果'], size=16)
for i, s in enumerate(('11 月 27 日', '12 月 1 日', '12 月 7 日')):
    x = 74 + i * 134; b += arrow(150 + i * 26, 116, x + 60, 150) + card(x, 154, 124, 54, [s, '替用户避开芒果'], size=15)
b += f'<path d="M382 23 H440 V94 H240" {S_("fg", 1.8, "6 4")}/>' + f'<path d="M232 94 l10 -5 v10 z" {C("fg")}/>' + text(336, 86, '后台对照原话', 'fg', 15, 'middle')
b += text(8, 240, '改成', 'muted', 15) + card(74, 220, 152, 34, ['妈妈不吃芒果'], size=16)
figs['fig13'] = fig(480, 260, '一条抽错的记忆怎样一次次被用到，又怎样靠对照原话改过来', b, '图 13　从上往下看：抽错一次，后面每次都照着错。虚线是补救的办法：拿笔记回去对原话。')

# ———— 输出 ————
toy = {'mem': [{k: m[k] for k in ('id', 'name', 'text', 'day', 'imp', 'cos', 'to', 'tok')} for m in MEM], 'lines': {m['id']: m['line'] for m in MEM},
       'avg': AVG, 'memhead': cnt[HEAD], 'tok': {s: cnt[s] for s in L1}, 'score': {m['id']: round(m['s'], 6) for m in MEM}, 'sim': {k: ENG[k] for k in ('miss', 'missavg', 'missw', 'missw30', 'miss30')}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
lab = LAB.read_text(encoding='utf-8')
lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
assert '/*TOY*/' in lab2
if lab2 != lab: LAB.write_text(lab2, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', str(v))
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/agent-memory.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False)); print({m['id']: m['tok'] for m in MEM}, 'miss30', ENG['miss30'], 'max rank', ym)
