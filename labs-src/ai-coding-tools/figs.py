# 由 toy.py 用 exec 载入：分镜图。颜色只用 CSS 变量，整讲一致：
#   模型 = accent，你 = fg，程序与文件 = muted，删掉的行 / 出错 = warn，新增的行 / 通过 = ok
def C(v): return f'style="fill:var(--{v})"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', mono=False, weight=None):
    st = f'fill:var(--{col})' + (';font-family:var(--mono)' if mono else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} style="{st}">{esc(s)}</text>'
def seg(x1, y1, x2, y2, col='muted', w=1.8, dash=None):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" style="stroke:var(--{col});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}"/>'
def head(x2, y2, ang, col, L=10, a=0.42):
    p = [(x2 - L*math.cos(ang+s*a), y2 - L*math.sin(ang+s*a)) for s in (-1, 1)]
    return f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" {C(col)}/>'
def arrow(x1, y1, x2, y2, col='muted', w=2, dash=None):
    ang = math.atan2(y2-y1, x2-x1)
    return seg(x1, y1, x2 - 8*math.cos(ang), y2 - 8*math.sin(ang), col, w, dash) + head(x2, y2, ang, col)
def curve(x1, y1, cx, cy, x2, y2, col='muted', w=2, dash=None):
    ang = math.atan2(y2-cy, x2-cx); ex, ey = x2 - 7*math.cos(ang), y2 - 7*math.sin(ang)
    return (f'<path d="M{x1:.1f} {y1:.1f} Q{cx:.1f} {cy:.1f} {ex:.1f} {ey:.1f}" style="fill:none;stroke:var(--{col});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}"/>' + head(x2, y2, ang, col))
def box(x, y, w, h, col='line', sw=1.6, rx=6, dash=None, fill=None, op=1):
    f = f'fill:var(--{fill});fill-opacity:{op}' if fill else 'fill:none'
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{f};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def tbox(x, y, w, h, s, col='line', tcol=None, size=15, mono=False, weight=None, **k):
    return box(x, y, w, h, col, **k) + text(x + w/2, y + h/2 + size*0.36, s, tcol or (col if col != 'line' else 'fg'), size, 'middle', mono, weight)
def fig(no, w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>图 {no}　{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：平均分怎么算错的
b = ''
for r, (ls, want) in enumerate((([4, 6], 5), ([3, 5, 4], 4))):
    y = 12 + r * 66; got = sum(ls) / 2; ok = got == want
    for i, v in enumerate(ls): b += tbox(10 + i*40, y, 34, 36, str(v), 'line', size=17)
    b += arrow(136, y+18, 164, y+18) + text(172, y+24, f'和 {sum(ls)}', 'fg', 16)
    b += arrow(222, y+18, 250, y+18) + tbox(258, y, 48, 36, '÷ 2', 'warn' if not ok else 'line', size=16)
    b += arrow(314, y+18, 342, y+18) + tbox(350, y, 36, 36, f'{got:.0f}', 'ok' if ok else 'warn', size=17, weight=600)
    b += text(396, y+24, f'应该是 {want}', 'muted', 15)
figs['fig1'] = fig(1, 480, 128, '两组分数各自怎么算：两个数时除以 2 正好对，三个数时除以 2 就错', b,
                   '看橙色的「÷ 2」。上面一组正好两个数，除以 2 是对的；下面一组有三个数，还是除以 2，就算成了 6。')

# 图 2：在聊天框里修，和让工具修
b = text(8, 20, '在聊天框里修：每一趟都是你在搬', 'fg', 16, weight=600)
H = 186; y0 = 34
b += box(8, y0, 104, H, 'accent') + text(60, y0+H/2-4, '聊天框', 'accent', 16, 'middle') + text(60, y0+H/2+18, '里的 AI', 'accent', 16, 'middle')
b += box(368, y0, 104, H, 'muted') + text(420, y0+H/2-4, '你的项目', 'fg', 16, 'middle') + text(420, y0+H/2+18, '文件夹', 'fg', 16, 'middle')
for i, (d, s) in enumerate(((-1, '① 复制代码，贴过去'), (1, '② 把答案贴回文件'), (0, '③ 自己运行，出错了'), (-1, '④ 复制报错，贴过去'), (1, '⑤ 再贴回文件'), (0, '⑥ 自己再运行一次'))):
    y = y0 + 17 + i*30
    b += text(240, y, s, 'fg', 15, 'middle')
    if d: b += arrow(*( (120, y+7, 360, y+7) if d > 0 else (360, y+7, 120, y+7)), 'fg', 1.6)
yb = y0 + H + 34
b += text(8, yb, '交给工具修：来回由程序跑', 'fg', 16, weight=600)
y = yb + 14
b += tbox(8, y, 104, 56, '模型', 'accent', size=16) + box(188, y, 104, 56, 'muted') + text(240, y+24, '程序', 'fg', 16, 'middle') + text(240, y+45, '读 · 改 · 跑', 'muted', 14, 'middle') + box(368, y, 104, 56, 'muted') + text(420, y+34, '你的项目', 'fg', 16, 'middle')
for a, z in ((118, 182), (298, 362)): b += arrow(a, y+19, z, y+19, 'accent' if a == 118 else 'muted') + arrow(z, y+38, a, y+38, 'muted')
b += text(240, y+84, '你：说需求，点同意，最后看 diff', 'fg', 15, 'middle')
figs['fig2'] = fig(2, 480, int(y+96), '在聊天框里修代码时人要来回搬六次，用工具时来回由程序完成', b,
                   '上半边的六趟全是你的手工活；下半边同样的来回还在，只是换成了程序在跑。')

# 图 3 / 5 / 6：循环
def ring(no, notes, cap, label, inner=''):
    cx, cy = 240, 140; b = ''
    P = {'读': (240, 32), '改': (396, 140), '跑': (240, 248), '看': (84, 140)}; nm = {'读': '读文件', '改': '改文件', '跑': '跑命令', '看': '看结果'}
    on = lambda k: k in notes
    dn = lambda k: 164 + 20*len(notes[k][1]) + 6 if on(k) else 166          # 左右两个框下面的注释有几行，弧线就从几行之后接上
    for (x1, y1, qx, qy, x2, y2, k) in ((300, 36, 386, 42, 394, 114, '改'), (394, dn('改'), 384, 246, 302, 250, '跑'), (178, 250, 92, 246, 84, dn('看'), '看'), (84, 114, 92, 42, 178, 36, '读')):
        lit = on(k) and not (inner and k == '改'); b += curve(x1, y1, qx, qy, x2, y2, 'muted' if lit else 'line', 2.2 if lit else 1.6)
    b += f'<circle cx="{cx}" cy="{cy}" r="33" style="fill:none;stroke:var(--accent);stroke-width:2"/>' + text(cx, cy+6, '模型', 'accent', 17, 'middle', weight=600)
    if inner: b += arrow(279, 140, 339, 140, 'accent', 2.4)
    else:                                                                  # 图 3：四样东西都和模型来回，短双向箭头
        for x1, y1, x2, y2 in ((143, 140, 202, 140), (278, 140, 337, 140), (240, 78, 240, 103), (240, 177, 240, 200)):
            a = math.atan2(y2-y1, x2-x1); b += seg(x1+6*math.cos(a), y1+6*math.sin(a), x2-6*math.cos(a), y2-6*math.sin(a), 'accent', 1.8) + head(x2, y2, a, 'accent', 8) + head(x1, y1, a+math.pi, 'accent', 8)
    for k, (x, y) in P.items():
        col = notes[k][0] if on(k) else 'line'
        b += tbox(x-52, y-20, 104, 38, nm[k], col, 'fg' if on(k) else 'muted', 16, sw=2 if on(k) else 1.5, weight=600 if on(k) else None)
        if on(k):
            for i, t in enumerate(notes[k][1]):
                yy = {'读': y+38, '改': y+40, '跑': y-30 - 20*(len(notes[k][1])-1), '看': y+40}[k] + i*20
                b += text(x, yy, t, notes[k][0] if notes[k][0] != 'line' else 'muted', 15, 'middle')
    return fig(no, 480, 276, label, b, cap)
figs['fig3'] = ring(3, {'读': ('line', ['看清现状']), '改': ('line', ['动手']), '跑': ('line', ['真的运行一次']), '看': ('accent', ['对了就停，', '不对再来一圈'])},
                    '工具的工作循环。看蓝色的双向箭头：读、改、跑由程序去做，每做完一样，结果都交回给中间的模型，由它决定下一步。', '读文件、改文件、跑命令、看结果组成的循环，模型在中间')

# 图 4：一次修改 = 找到这一段，换成那一段
b = text(10, 24, '找到这一段', 'muted', 15) + box(10, 34, 206, 40, 'warn', fill='warn', op=.1) + text(24, 60, 'return sum / 2;', 'warn', 16, mono=True)
b += arrow(224, 54, 256, 54, 'muted', 2.2)
b += text(264, 24, '换成这一段', 'muted', 15) + box(264, 34, 206, 40, 'ok', fill='ok', op=.1) + text(278, 60, 'return sum / 3;', 'ok', 16, mono=True)
figs['fig4'] = fig(4, 480, 84, '模型提出的修改由两段文字组成：要找的原文和要换成的新文', b, '模型提出的修改只有两段文字。程序在 `score.js` 里找到左边这段，换成右边这段，其余地方一个字不动。'.replace('`score.js`', '<code>score.js</code>'))
figs['fig5'] = ring(5, {'改': ('warn', ['÷ 2 换成 ÷ 3']), '跑': ('warn', ['[4, 6] 得到 3.33', '应该是 5']), '看': ('accent', ['÷ 3 也不对，', '再改'])},
                    '第 7 步到第 9 步。改成除以 3 之后，原来对的那一条反而错了，模型看到结果，决定再改。', '第二圈：改成除以 3，运行后第一条检查出错', '改')
figs['fig6'] = ring(6, {'改': ('ok', ['÷ 3 换成', '÷ 数的个数']), '跑': ('ok', ['两条都对']), '看': ('ok', ['都对了，', '停下来汇报'])},
                    '第 10 步和第 11 步。这一圈两条检查都通过，循环停下。', '第三圈：改成除以个数，两条检查都通过', '改')

# 图 7：整个过程
X = (62, 218, 399); W3 = (116, 146, 150)
b = ''
for x, n, c in zip(X, ('你', '模型', '程序'), ('fg', 'accent', 'muted')):
    b += text(x, 20, n, c if c != 'muted' else 'fg', 16, 'middle', weight=600) + seg(x, 30, x, 30 + 11*38 - 4, 'line', 1.2, '3 5')
def row(i, l=None, m=None, r=None, rc='muted', no=None):
    y = 36 + i*38; s = ''
    bg = lambda k, t, c: (lambda x, w: f'<rect x="{x-w/2}" y="{y}" width="{w}" height="28" rx="6" style="fill:var(--bg);stroke:var(--{c});stroke-width:1.6"/>' + text(x, y+19.5, t, c if c not in ('muted',) else 'fg', 14, 'middle'))(X[k], W3[k])
    if l: s += bg(0, l, 'fg')
    if m: s += bg(1, m, 'accent')
    if r: s += bg(2, r, rc)
    if m and r: s += arrow(X[1]+W3[1]/2+3, y+14, X[2]-W3[2]/2-3, y+14, 'muted', 1.8)
    if l and m: s += arrow(*((X[0]+W3[0]/2+3, y+14, X[1]-W3[1]/2-3, y+14) if no == 'lr' else (X[1]-W3[1]/2-3, y+14, X[0]+W3[0]/2+3, y+14)), 'muted', 1.8)
    return s
b += row(0, '1 说需求') + row(1, m='2 读 score.js', r='交回 5 行代码') + row(2, m='3 读 test.js', r='交回 10 行代码') + row(3, m='4 跑检查', r='6，应该是 4', rc='warn')
b += row(4, l='6 可以，改吧', m='5 说打算怎么改') + row(5, m='7 改成 ÷ 3', r='已改') + row(6, m='8 跑检查', r='3.33，应该是 5', rc='warn')
b += row(7, m='9 想，10 改成 ÷ 个数', r='已改') + row(8, m='11 跑检查', r='两条都对', rc='ok') + row(9, l='13 看 diff', m='12 汇报') + row(10, l='14 commit')
assert len(lines(TEST)) == 10
figs['fig7'] = fig(7, 480, 36 + 11*38 + 2, '一次修改的 14 步，按你、模型、程序三方排列', b, '')

# 图 8 / 9：按位置比，与最长公共子序列的对齐
LAB_A = ['1 function', '2 sum = 0', '3 for', '4 ÷ 2', '5 }']; LAB_B = ['1 function', '2 sum = 0', '3 for', '4 ÷ 个数', '5 }']; LAB_C = ['1 // 平均分', '2 function', '3 sum = 0', '4 for', '5 ÷ 个数', '6 }']
def col(x, w, labs, state, y0, h=30, p=38, size=14, good='line'):
    s = ''
    for i, t in enumerate(labs):
        c = state(i); s += box(x, y0+i*p, w, h, c, fill=c if c != 'line' else None, op=.1) + text(x+10, y0+i*p+h/2+5, t, 'fg' if c == 'line' else c, size, mono=True)
    return s
def pospanel(x, new, title, src_new):
    same = [i < len(A_) and i < len(src_new) and A_[i] == src_new[i] for i in range(6)]
    s = text(x, 20, title, 'fg', 15, weight=600) + text(x, 44, '旧', 'muted', 14) + text(x+122, 44, '新', 'muted', 14)
    s += col(x, 100, LAB_A, lambda i: 'line' if same[i] else 'warn', 52) + col(x+122, 100, new, lambda i: 'line' if same[i] else 'ok', 52)
    for i in range(len(new)):
        if i < 5: s += text(x+111, 52+i*38+20, '=' if same[i] else '≠', 'muted' if same[i] else 'warn', 16, 'middle')
    n = sum(same); return s + text(x, 52+6*38+16, f'{n} 行相同', 'fg' if n else 'warn', 15)
b = pospanel(4, LAB_B, '只改了一行', B_) + pospanel(254, LAB_C, '又多了一行注释', Bc)
figs['fig8'] = fig(8, 480, 306, '按位置逐行比较：只改一行时有四行相同，顶上多一行注释后没有一行相同', b,
                   '按位置比。左边没问题：只有第 4 行不同。右边在最上面多了一行，下面每一行都错开一格，明明没动过的四行全被判成「不同」。')
b = text(110, 22, '旧', 'muted', 15) + text(270, 22, '新', 'muted', 15)
pairs = [(i, j) for t, i, j in OPS2 if t == ' ']; pa, pb_ = {i for i, _ in pairs}, {j for _, j in pairs}
for i, j in pairs: b += seg(212, 32+i*38+15, 268, 32+j*38+15, 'accent', 2)
b += col(110, 100, LAB_A, lambda i: 'line' if i in pa else 'warn', 32) + col(270, 100, LAB_C, lambda j: 'line' if j in pb_ else 'ok', 32)
b += text(100, 32+3*38+20, '删 −', 'warn', 15, 'end') + text(380, 32+20, '＋ 加', 'ok', 15) + text(380, 32+4*38+20, '＋ 加', 'ok', 15)
figs['fig9'] = fig(9, 480, 262, '把相同的四行按顺序连起来，剩下旧文件一行、新文件两行没有连上', b,
                   '同样两份代码，允许错开来连。蓝线连着没变的四行；剩下没连上的，旧的那行是删掉的，新的两行是加上的。')

# 图 10 / 11：表格
CW, CH, X0, Y0 = 54, 36, 128, 34
RL = ['旧 1 function', '旧 2 sum = 0', '旧 3 for', '旧 4 ÷ 2', '旧 5 }']; CL = ['新 1', '新 2', '新 3', '新 4', '新 5', '']
def table(show, hi, extra=''):
    b = ''
    for j, t in enumerate(CL): b += text(X0 + j*CW + CW/2, 24, t, 'ok' if j == 3 else 'fg', 15, 'middle')
    for i, t in enumerate(RL): b += text(8, Y0 + i*CH + CH/2 + 5, t, 'warn' if i == 3 else 'fg', 14)
    for i in range(6):
        for j in range(6):
            c = hi.get((i, j)); edge = i == 5 or j == 5
            b += box(X0+j*CW, Y0+i*CH, CW, CH, 'line', 1.2, 0, fill=c, op=.22) if c else box(X0+j*CW, Y0+i*CH, CW, CH, 'line', 1.2, 0)
            if edge or show(i, j): b += text(X0+j*CW+CW/2, Y0+i*CH+CH/2+6, str(T1[i][j]), 'muted' if edge else 'fg', 16, 'middle', weight=600 if c else None)
    return b + extra
ctr = lambda i, j: (X0+j*CW+CW/2, Y0+i*CH+CH/2)
def mv(a, z, col, off=0):
    (x1, y1), (x2, y2) = ctr(*a), ctr(*z); d = math.hypot(x2-x1, y2-y1); ux, uy = (x2-x1)/d, (y2-y1)/d
    r1 = 13 if a[0] != z[0] and a[1] != z[1] else 11
    return arrow(x1+ux*r1, y1+uy*r1, x2-ux*r1, y2-uy*r1, col, 2)
b = table(lambda i, j: i > 2 or (i == 2 and j >= 2), {(2, 2): 'accent', (2, 3): 'muted'}, mv((3, 3), (2, 2), 'accent') )
figs['fig10'] = fig(10, 480, Y0 + 6*CH + 8, '表格从右下角填起，填到旧第 3 行、新第 3 列', b,
                    '填到一半的样子，顺序是从下往上、每行从右往左。蓝格：两行相同，用斜下方的 1 再加 1，得 2。灰格：两行不同，右边是 1，下边是 1，取大的，得 1。')
path = {(0, 0): 'accent', (1, 1): 'accent', (2, 2): 'accent', (3, 3): 'warn', (4, 3): 'ok', (4, 4): 'accent'}
b = table(lambda i, j: True, path, ''.join(mv(a, z, c) for a, z, c in (((0, 0), (1, 1), 'accent'), ((1, 1), (2, 2), 'accent'), ((2, 2), (3, 3), 'accent'), ((3, 3), (4, 3), 'warn'), ((4, 3), (4, 4), 'ok'), ((4, 4), (5, 5), 'accent'))))
figs['fig11'] = fig(11, 480, Y0 + 6*CH + 8, '填满的表格和从左上角走到右下角的路线', b,
                    '填满之后，从左上角的 4 出发往右下走。蓝色斜着走是「没变」，橙色往下走是「删掉旧 4」，绿色往右走是「加上新 4」。')

# 图 12：哪些动作要问
b = ''; XC = (222, 312, 402); lab_ = {'auto': ('自动', 'ok'), 'ask': ('问你', 'accent'), 'deny': ('拒绝', 'warn')}
for x, t in zip(XC, ('每步都问', '自动改文件', '放手干')): b += text(x+36, 20, t, 'fg', 15, 'middle')
ROWS = [(f'{n} × {k}', r) for n, k, r in CALLS] + [('git push', ('ask', 'ask', 'ask')), ('rm -rf ~/', ('deny', 'deny', 'deny'))]
for i, (t, r) in enumerate(ROWS):
    y = 34 + i*38 + (44 if i >= 3 else 0)
    b += text(8, y+20, t, 'fg', 15)
    for x, v in zip(XC, r): s_, c = lab_[v]; b += tbox(x, y, 72, 28, s_, c, size=15, rx=14, fill=c, op=.12)
y = 34 + 3*38
b += text(8, y+22, '这次修改一共问你', 'fg', 15, weight=600)
for x, a in zip(XC, ASKS): b += text(x+36, y+22, f'{a} 次', 'accent' if a else 'ok', 17, 'middle', weight=600)
figs['fig12'] = fig(12, 480, 34 + 5*38 + 44, '三种模式下，各种动作是自动执行、先问你还是拒绝', b,
                    '前三行是这次修改里的 7 次工具调用，它们在三种模式下分别要问你 5 次、3 次、0 次。最后两行是另外两种动作，做错了退不回来。')

# 图 13：两条路线
def chips(x, y, a, h, cur):
    s = box(x, y, 84, 70, cur, 1.8) + tbox(x+7, y+8, 70, 24, 'average', a, size=13, mono=True, sw=1.3, rx=4)
    if h == 1: return s + tbox(x+7, y+38, 70, 24, 'highest', 'fg', size=13, mono=True, sw=1.8, rx=4, weight=600)
    return s + box(x+7, y+38, 70, 24, 'warn' if h < 0 else 'line', 1.4, 4, '3 4') + (text(x+42, y+55, '没了', 'warn', 14, 'middle') if h < 0 else '')
XS = [6, 102, 198, 294, 390]
def route(y, title, lbs, st, frm, note, last):
    s = text(6, y, title, 'fg', 15, weight=600)
    for i, (x, l, (a, h)) in enumerate(zip(XS, lbs, st)):
        if l is None: s += seg(x-4, y+68, x+88, y+68, 'line', 1.8, '4 5') + text(x+42, y+58, '没存档', 'warn', 15, 'middle'); continue
        s += text(x+42, y+26, l, 'fg', 14, 'middle') + chips(x, y+34, a, h, last if i == 4 else ('muted' if '存档' in l else 'line'))
        if i and lbs[i-1] is not None: s += seg(XS[i-1]+85, y+69, x-1, y+69, 'line', 1.6)
    x1 = XS[frm]+42; s += curve(x1, y+107, (x1+432)/2, y+148, 428, y+107, last, 2) + text((x1+432)/2, y+148, note, last, 14, 'middle')
    return s
b = route(20, '路线 A：先 commit，再让 AI 改', ['存档 2', '你写完', '存档 3', 'AI 改完', 'restore'], [('line', 0), ('line', 1), ('line', 1), ('accent', -1), ('line', 1)], 2, '取回存档 3', 'ok')
b += route(200, '路线 B：没存档，直接让 AI 改', ['存档 2', '你写完', None, 'AI 改完', 'restore'], [('line', 0), ('line', 1), (0, 0), ('accent', -1), ('line', -1)], 0, '只能取回存档 2', 'warn')
figs['fig13'] = fig(13, 480, 356, '先存档和不存档两条路线，AI 改坏之后回退的结果', b,
                    '每个方框是那一刻的 <code>score.js</code>，加粗的 <code>highest</code> 是你自己写的，蓝色的 <code>average</code> 是 AI 改过的。看最右边：路线 A 回得来，路线 B 回不来。')
figs['fig7'] = figs['fig7'].replace('<figcaption>图 7　</figcaption>', '<figcaption>图 7　整个过程 14 步，从上往下读，编号和实验 00 一样。箭头从中间往右，是模型请程序做一件事，一共 7 次；右边框里是程序交回的结果。</figcaption>')
