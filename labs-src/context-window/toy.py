"""上下文窗口一讲：生成文章的分镜图、文中数字，并把同一组数写进实验页的 TOY 常量。
运行：python3 labs-src/context-window/toy.py
  story.py 是对话原文，calc.py 是计算，这里只负责画图和填文字。
"""
import json, math, re
import story as st
from calc import *
ROOT = HERE.parent.parent
f0 = lambda v: f'{v:,.0f}'
pc = lambda v, d=0: f'{v*100:.{d}f}%'

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None, italic=False):
    ex = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{ex} style="fill:var(--{col})">{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" style="stroke:var(--{col});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}"/>'
def poly(pts, col, w=2.5, dash=None): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" style="fill:none;stroke:var(--{col});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}"/>'
def dot(x, y, col, r=5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:var(--{col})"/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2 - y1, x2 - x1); ln = 10; a = .42
    bx, by = x2 - ln * math.cos(ang) * .8, y2 - ln * math.sin(ang) * .8
    p1 = (x2 - ln * math.cos(ang - a), y2 - ln * math.sin(ang - a)); p2 = (x2 - ln * math.cos(ang + a), y2 - ln * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" style="fill:var(--{col})"/>'
# 五类内容的颜色：固定的三样是同一个蓝，深浅不同；历史灰；工具结果绿；超出或丢失橙
CLS = dict(sys=('accent', 1), tools=('accent', .5), rag=('accent', .2), hist=('muted', .8), res=('ok', .85), summ=('fg', .75), over=('warn', 1), read=('accent', .28), write=('warn', .9))
NAME = dict(sys='系统提示', tools='工具定义', rag='检索片段', hist='历史消息', res='工具结果', summ='摘要')
def seg(x, y, w, h, cls, rx=2):
    c, o = CLS[cls]; stroke = f';stroke:var(--{c});stroke-width:1' if o < .6 else ''
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" rx="{rx}" style="fill:var(--{c});fill-opacity:{o}{stroke}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def diamond(x, y, col='fg', r=6): return f'<path d="M{x:.1f} {y-r:.1f} L{x+r:.1f} {y:.1f} L{x:.1f} {y+r:.1f} L{x-r:.1f} {y:.1f} z" style="fill:var(--{col})"/>'
def legend(x, y, items, size=14, gap=12):
    s = ''
    for cls, lab in items:
        s += seg(x, y - 11, 13, 13, cls) + text(x + 18, y, lab, 'muted', size)
        x += 18 + sum(size if ord(ch) > 0x2e7f else size * .55 for ch in lab) + gap
    return s
figs = {}
def fig(k, w, h, label, body, cap): figs[f'fig{k}'] = f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>图 {k}　{cap}</figcaption>\n</figure>'
ORDER = ['sys', 'tools', 'rag', 'hist', 'res']
def strip(x, y, comp_, sc, h):
    s = ''
    for k in ['sys', 'tools', 'rag', 'summ', 'hist', 'res']:
        if comp_.get(k): s += seg(x, y, comp_[k] * sc, h, k); x += comp_[k] * sc
    return s, x

# 图 1：第 1 圈的五类
def rows(comp_, y0, pct=False):
    b = ''; mx = max(comp_[k] for k in ORDER)
    for i, k in enumerate(ORDER):
        y = y0 + i * 36; n = comp_[k]
        b += text(8, y + 18, NAME[k], 'fg', 16) + (seg(88, y + 2, 250 * n / mx, 22, k) if n else '')
        b += text(88 + 250 * n / mx + 8, y + 18, f0(n) + (f'　{pc(n / comp_["total"])}' if pct else ''), 'fg', 16)
    return b, y0 + 5 * 36
b, h = rows(RAW[1], 6)
fig(1, 480, h, '第 1 圈请求里五类内容各有多少 token', b, f'第 1 圈的请求，一共 {f0(INP[1])} 个 token。三条蓝色的每一圈都一字不改；灰色和绿色的会越来越长。')

# 图 2：前三圈
sc = 440 / BUD; b = ''; X0 = 12
for i, t in enumerate((1, 2, 3)):
    y = 34 + i * 74
    b += text(X0, y - 8, f'第 {t} 圈', 'fg', 16, weight=600) + text(X0 + 60, y - 8, f'{f0(INP[t])}' + ('' if t == 1 else f'　（比上一圈多 {f0(INP[t] - INP[t-1])}）'), 'muted', 16)
    s, x = strip(X0, y, RAW[t], sc, 30); b += box(X0, y, 440, 30, 'line', 1.5, 2) + s
b += line(X0 + 440, 14, X0 + 440, 34 + 2 * 74 + 40, 'warn', 2, '5 4') + text(X0 + 432, 34 + 2 * 74 + 56, '输入最多 6,000', 'warn', 15, 'end')
b += legend(X0, 34 + 2 * 74 + 56, [('tools', '固定'), ('hist', '历史'), ('res', '工具结果')])
fig(2, 480, 34 + 2 * 74 + 66, '前三圈输入的长度', b, '前三圈的输入。外框是输入最多能放的 6,000 个 token。看第 3 圈那一大段绿色：一次查车次就多了近一千。')

# 图 3：12 圈堆叠柱
def stack(x0, y0, W, H, series, ymax, bw, limit=BUD):
    n = len(series); Y = lambda v: y0 + H * (1 - v / ymax); s = ''
    for i, cc in enumerate(series):
        x = x0 + W * (i + .5) / n - bw / 2; acc = 0
        for k in ['sys', 'tools', 'rag', 'summ', 'hist', 'res']:
            v = cc.get(k, 0)
            if v: s += seg(x, Y(acc + v), bw, Y(acc) - Y(acc + v), k, 0); acc += v
    return s + line(x0, Y(limit), x0 + W, Y(limit), 'warn', 2, '5 4') + line(x0, y0 + H, x0 + W, y0 + H, 'line', 1.5), Y
ser = RAW[1:OVER + 1]; x0, y0, W, H = 52, 34, 418, 190
b, Y = stack(x0, y0, W, H, ser, 6600, 25)
for v in (0, 2000, 4000, 6000): b += text(x0 - 6, Y(v) + 5, f0(v), 'warn' if v == 6000 else 'muted', 14, 'end')
for t in (1, 3, 5, 7, 9, 11, 12): b += text(x0 + W * (t - .5) / OVER, y0 + H + 19, str(t), 'warn' if t == OVER else 'muted', 14, 'middle')
b += text(x0 + W * (OVER - .5) / OVER + 12, Y(INP[OVER]) - 9, f0(INP[OVER]), 'warn', 15, 'end', 600) + text(x0 + W * .5 / OVER, Y(INP[1]) - 8, f0(INP[1]), 'muted', 14, 'middle')
b += text(x0 + 4, Y(6000) - 9, '输入最多 6,000', 'warn', 15) + text(x0 + W, y0 + H + 40, '第几圈', 'muted', 14, 'end') + legend(x0, y0 + H + 40, [('tools', '固定'), ('hist', '历史'), ('res', '工具结果')])
fig(3, 480, y0 + H + 50, '前 12 圈输入长度的堆叠柱状图', b, '前 12 圈的输入长度。蓝色一直不变，几乎全是绿色在涨。第 12 圈刚刚越过橙色虚线。')

# 图 4：第 12 圈的窗口
sc = 456 / WIN; b = text(12, 20, f'第 12 圈：输入 {f0(INP[OVER])}', 'fg', 16, weight=600); s, x = strip(12, 32, RAW[OVER], sc, 38); b += s
b += box(12 + BUD * sc, 32, RES_OUT * sc, 38, 'muted', 1.5, 2, '4 3') + text(12 + (BUD + RES_OUT / 2) * sc, 56, '留给输出', 'muted', 15, 'middle')
b += line(12 + BUD * sc, 24, 12 + BUD * sc, 82, 'warn', 2) + text(12 + BUD * sc, 98, '6,000', 'warn', 15, 'middle') + text(468, 98, '窗口 8,000', 'muted', 15, 'end')
b2, h = rows(RAW[OVER], 112, True); b += b2
fig(4, 480, h, '第 12 圈的窗口里五类内容各占多少', b, f'第 12 圈的窗口。上面那条是整个窗口，下面是五类各占输入的百分之几：工具结果占了 {pc(RAW[OVER]["res"] / INP[OVER])}。')

# 图 5：两两配对的格子
def grid(x0, y0, n, cell):
    s = ''
    for r in range(n):
        for q in range(n):
            s += f'<rect x="{x0 + q*cell:.1f}" y="{y0 + r*cell:.1f}" width="{cell-2:.1f}" height="{cell-2:.1f}" rx="2" style="fill:var(--{"accent" if q <= r else "line"});fill-opacity:{.85 if q <= r else .6}"/>'
    return s
b = grid(56, 44, 4, 23) + grid(268, 44, 8, 23)
for i in range(4): b += text(48, 44 + i * 23 + 16, str(i + 1), 'muted', 14, 'end') + text(56 + i * 23 + 10, 38, str(i + 1), 'muted', 14, 'middle')
b += text(8, 18, '4 个 token：10 格', 'accent', 16, weight=600) + text(268, 18, '8 个 token：36 格', 'accent', 16, weight=600)
b += text(8, 168, '行：谁在看', 'muted', 15) + text(8, 190, '列：看谁', 'muted', 15)
fig(5, 480, 236, '4 个 token 和 8 个 token 两两配对的格子', b, '每一行是一个 token，它看自己和前面的 token，蓝格是要算的配对，灰格是后面的 token，不看。token 数翻一倍，蓝格从 10 变成 36。')

# 图 6：显存与计算量
XM = 262144; b = ''
def axes(x0, y0, W, H, ymax, ticks, title, unit):
    s = text(x0 - 34, 18, title, 'fg', 15, weight=600) + line(x0, y0 + H, x0 + W, y0 + H) + line(x0, y0, x0, y0 + H)
    for v in ticks: s += text(x0 - 5, y0 + H * (1 - v / ymax) + 5, f'{v:g}', 'muted', 14, 'end')
    for n, l in ((131072, '128K'), (262144, '256K')): s += text(x0 + W * n / XM, y0 + H + 18, l, 'muted', 14, 'middle' if n < XM else 'end')
    return s + text(x0 + 5, y0 + 2, unit, 'muted', 14).replace('^16', '<tspan font-size="10" dy="-5">16</tspan><tspan dy="5">').replace(' 次</text>', ' 次</tspan></text>')
x0, y0, W, H = 40, 40, 178, 160; ym = 92; b += axes(x0, y0, W, H, ym, (0, 40, 80), 'KV cache 的大小', 'GB')
XX = lambda n: x0 + W * n / XM; YY = lambda v: y0 + H * (1 - v / ym)
b += line(x0, YY(80), x0 + W, YY(80), 'muted', 1.5, '5 4') + text(x0 + 6, YY(80) + 18, 'H100 的 80 GB', 'muted', 14)
b += poly([(XX(0), YY(0)), (XX(XM), YY(KVB * XM / 1e9))], 'accent') + dot(XX(131072), YY(KVB * 131072 / 1e9), 'accent') + text(XX(131072) + 10, YY(KVB * 131072 / 1e9) + 14, f'{KVB*131072/1e9:.1f} GB', 'accent', 15)
x0 = 284; ym = 10; b += axes(x0, y0, W, H, ym, (0, 5, 10), '读一遍输入要算多少次', '10^16 次')
XX = lambda n: x0 + W * n / XM; YY = lambda v: y0 + H * (1 - v / 1e16 / ym)
b += poly([(XX(n), YY(MM(n))) for n in (0, XM)], 'ok') + poly([(XX(i * XM / 40), YY(ATTN(i * XM / 40))) for i in range(41)], 'warn') + dot(XX(CROSS), YY(MM(CROSS)), 'fg', 4.5)
b += text(XX(XM) - 30, YY(ATTN(XM)) + 26, '注意力', 'warn', 15, 'end') + text(XX(XM), YY(MM(XM)) + 42, '乘参数', 'ok', 15, 'end') + text(XX(CROSS) - 8, YY(MM(CROSS)) - 14, '10.8 万', 'fg', 15, 'end')
fig(6, 480, 226, 'KV cache 随长度线性增长，注意力的计算量随长度平方增长', b, 'Llama-3-70B，横轴是输入的 token 数。左边是一条直线；右边橙线是平方增长，在圆点处（约 10.8 万个 token）追上绿线。')

# 图 7：Lost in the Middle
x0, y0, W, H = 52, 20, 412, 190; X = lambda p: x0 + W * (p - 1) / 19; Yv = lambda a: y0 + H * (80 - a) / 32; b = ''
for a in (50, 60, 70, 80): b += line(x0, Yv(a), x0 + W, Yv(a), 'line', 1) + text(x0 - 6, Yv(a) + 5, f'{a}%', 'muted', 14, 'end')
b += line(x0, Yv(LIM_CLOSED), x0 + W, Yv(LIM_CLOSED), 'muted', 2, '6 4') + poly([(X(1 + i * 19 / 100), Yv(lim(1 + i * 19 / 100))) for i in range(101)], 'accent')
for p, a in zip(LIM_POS, LIM_ACC):
    up = p in (1, 5, 20); b += dot(X(p), Yv(a), 'warn', 5.5) + text(X(p) + (10 if p == 1 else -8 if p == 20 else 6 if p == 5 else 0), Yv(a) + (5 if p == 1 else -11 if p in (5, 20) else 23), f'{a}%', 'warn', 15, 'start' if p in (1, 5) else 'end' if p == 20 else 'middle')
    b += text(X(p), y0 + H + 19, str(p), 'muted', 14, 'middle')
b += text(X(8), Yv(LIM_CLOSED) - 8, '一篇都不给：56.1%', 'muted', 15) + text(x0 + W, y0 + H + 40, '有答案的那篇排在第几', 'muted', 15, 'end')
fig(7, 480, y0 + H + 50, '答案所在文档的位置与正确率的 U 形曲线', b, '橙点是论文实测的 GPT-3.5-Turbo，蓝线是穿过五个点的示意曲线。看中间两个橙点：比灰色虚线还低。')

# 图 8：两条硬要求在窗口里的位置
T8 = 11; pre = FIX + counts(['<|im_start|>user\n' + st.LAPS[0]['user'][:-len(st.HARD)]])[0]; sc = 440 / INP[T8]
b = text(12, 20, f'第 {T8} 圈的输入，{f0(INP[T8])} 个 token', 'fg', 16, weight=600); s, x = strip(12, 62, dict(sys=SYS, tools=TOOLS, rag=RAG), sc, 34); b += s
for i in range(1, T8):
    if U[i] + O[i]: b += seg(x, 62, (U[i] + O[i]) * sc, 34, 'hist'); x += (U[i] + O[i]) * sc
    if R[i]: b += seg(x, 62, R[i] * sc, 34, 'res'); x += R[i] * sc
b += seg(x, 62, (U[T8] + HDRN) * sc, 34, 'hist'); xk = 12 + pre * sc; xe = 12 + INP[T8] * sc
b += diamond(xk + 1, 50) + text(xk + 12, 46, f'两条硬要求：在 {pc(pre / INP[T8])} 处', 'fg', 15) + text(xe, 118, '最新的问题', 'muted', 15, 'end') + line(xe - 3, 98, xe - 3, 104, 'muted', 1.5)
b += line(xk + 10, 104, xe - 90, 104, 'warn', 2) + text((xk + xe - 80) / 2, 124, f'后面又压了 {f0(INP[T8] - pre - HARDN)} 个 token', 'warn', 15, 'middle')
fig(8, 480, 134, '两条硬要求在第 11 圈输入里的位置', b, '菱形是用户说的那两条硬要求。它不在开头，也不在结尾，后面压着六次查询的结果。')
KEYPOS = pre / INP[T8]; AFTER = INP[T8] - pre - HARDN

# 图 9–12：同一段历史的四种处理
def treat(k, t, cap, label, dropped, new_blocks, summ=0, cleared=(), keep_key=True, note=None):
    sc = 456 / 6300; b = ''; tot = comp(t, range(1, t))['total']
    def row(y, blocks, cr=(), sm=0, mark=()):
        s = seg(12, y, FIX * sc, 34, 'tools') + text(12 + FIX * sc / 2, y + 23, '固定', 'fg', 15, 'middle'); x = 12 + FIX * sc + 2; pos = {}
        if sm: s += seg(x, y, sm * sc, 34, 'summ'); pos['s'] = x; x += sm * sc + 2
        for i in blocks:
            w = (U[i] + O[i]) * sc; rr = (CLRN if i in cr else R[i]) * sc; pos[i] = x
            s += seg(x, y, w, 34, 'hist', 1) + (seg(x + w, y, rr, 34, 'res', 1) if rr else '')
            if w + rr > 24: s += text(x + w + rr / 2, y + 23, str(i), 'fg', 14, 'middle')
            x += w + rr
            if mark and i == max(mark): s += box(pos[min(mark)] - 1, y - 3, x - pos[min(mark)] + 2, 40, 'warn', 2, 3)
        return s, x, pos
    y1 = 62; s, x, pos = row(y1, range(1, t), mark=dropped); b += text(12, 20, f'处理前 {f0(tot)}', 'fg', 16, weight=600) + s
    b += diamond(pos[1] + 4, y1 - 12) + text(pos[1] + 14, y1 - 8, '两条硬要求', 'fg', 15)
    after = comp(t, new_blocks, summ, cleared)['total']; y2 = 160
    s, x, pos = row(y2, new_blocks, cleared, summ); b += text(12, 124, f'处理后 {f0(after)}', 'fg', 16, weight=600) + s
    kx = pos.get('s', pos.get(1)) if keep_key else None
    if kx: b += diamond(kx + 4, y2 - 12) + text(kx + 14, y2 - 8, note or '还在', 'fg', 15)
    else: b += text(12 + FIX * sc + 4, y2 - 8, note or '两条硬要求不在了', 'warn', 15)
    lx = 12 + BUD * sc; b += line(lx, 34, lx, y2 + 42, 'warn', 2, '5 4') + text(lx, y2 + 60, '6,000', 'warn', 15, 'middle')
    b += legend(12, y2 + 60, [('hist', '用户和模型说的'), ('res', '工具结果')] + ([('summ', '摘要')] if summ else []))
    fig(k, 480, y2 + 70, label, b, cap); return after
T12 = treat(9, 12, f'截断，第 12 圈。橙框是删掉的第 1 圈，只有 {BLK[1]} 个 token，两条硬要求正好在里面。', '截断：删掉最早的一圈', [1], range(2, 12), keep_key=False)
RO8 = treat(10, 8, f'滚动窗口（留 6 圈），第 8 圈。离橙色虚线还很远，第 1 圈已经被删了。', '滚动窗口：只留最近 6 圈', [1], range(2, 8), keep_key=False)
SU10 = treat(11, 10, '摘要，第 10 圈。橙框里的 5 圈换成了紧跟在「固定」后面的一小截摘要，硬要求写在里面。', '摘要：把前 5 圈压成一段', [1, 2, 3, 4, 5], range(6, 10), summ=SUMN, note='写在摘要里')
CL10 = treat(12, 10, '清工具结果，第 10 圈。前三次查询的绿色只剩一条细线，灰色的对话一句没少。', '只清掉旧的工具结果', [1, 2, 3], range(1, 10), cleared=(1, 2, 3))
assert (T12, RO8, SU10, CL10) == (SIM['tr'][12]['total'], SIM['ro'][8]['total'], SIM['su'][10]['total'], SIM['cl'][10]['total'])

# 图 13：四种办法 15 圈的占用
b = ''
for q, (k, nm) in enumerate((('tr', '截断'), ('ro', '滚动窗口'), ('su', '摘要'), ('cl', '清工具结果'))):
    x0 = 12 + (q % 2) * 240; y0 = 34 + (q // 2) * 150; s, Y = stack(x0, y0, 216, 92, SIM[k][1:], 6600, 11); lost = next((t for t in range(1, NL + 1) if not SIM[k][t]['key']), None)
    b += text(x0, y0 - 14, nm, 'fg', 16, weight=600) + s
    for t in (1, 5, 10, 15): b += text(x0 + 216 * (t - .5) / NL, y0 + 108, str(t), 'muted', 13, 'middle')
    b += text(x0 + 216, y0 - 14, f'第 {lost} 圈起丢了硬要求' if lost else '硬要求一直在', 'warn' if lost else 'ok', 14, 'end')
fig(13, 480, 34 + 150 + 118, '四种办法下 15 圈的输入长度', b, '横轴是第几圈，橙色虚线是 6,000。四种办法都没有越线，差别在右上角那句话。')

# 图 14：记忆的三层
b = ''
def layer(y, col, t1, t2, dash=None): return box(12, y, 300, 62, col, 2.2, 8, dash) + text(28, y + 26, t1, col, 16, weight=600) + text(28, y + 48, t2, 'fg', 15)
b += layer(10, 'accent', '工作记忆：上下文窗口', '每圈都看得见，会话结束就清空') + layer(132, 'warn', '持久记忆：memory.json', '在窗口外面，下次还在') + layer(254, 'ok', '外部知识：公司资料库', '量很大，每次只取几段')
b += arrow(80, 76, 80, 128, 'warn') + text(90, 108, '结束前写', 'warn', 15) + arrow(200, 128, 200, 76, 'warn') + text(210, 108, '下次开头读', 'warn', 15)
b += line(312, 285, 350, 285, 'ok', 2.2) + line(350, 285, 350, 41, 'ok', 2.2) + arrow(350, 41, 318, 41, 'ok') + text(362, 150, '按问题查，', 'ok', 15) + text(362, 172, '只带回几段', 'ok', 15)
fig(14, 480, 326, '工作记忆、持久记忆、外部知识三层', b, '记忆的三层。模型只能看见最上面一层，下面两层的东西都要先搬进窗口才有用。')

# 图 15：第 7–11 圈，不压缩与滚动窗口各读多少写多少缓存
def usd(w, r): return (w * WR + r * RD) * PRICE / 1e6
def hits(k):
    v = SIM[k]; h_ = [0, 0]
    for t in range(2, NL + 1):
        same = v[t]['frm'] == v[t - 1]['frm'] and not v[t].get('fired')
        h_.append(v[t - 1]['total'] if same else (FIX + U[1] + O[1] if k == 'cl' else FIX))
    return h_
ROH = hits('ro'); sc = 150 / INP[11]; b = text(66, 48, '不压缩', 'fg', 16, weight=600) + text(276, 48, '滚动窗口', 'fg', 16, weight=600)
for i, t in enumerate(range(7, 12)):
    y = 60 + i * 34; b += text(8, y + 17, f'第 {t} 圈', 'fg', 15)
    for x0, tot, rd in ((66, INP[t], INP[t - 1]), (276, SIM['ro'][t]['total'], ROH[t])):
        b += seg(x0, y, rd * sc, 23, 'read', 1) + seg(x0 + rd * sc, y, (tot - rd) * sc, 23, 'write', 1) + text(x0 + tot * sc + 6, y + 17, f0(tot - rd), 'warn', 14)
b += legend(66, 20, [('read', '读缓存，0.05 倍'), ('write', '写缓存，1.25 倍')], 15)
fig(15, 480, 60 + 5 * 34, '第 7 到第 11 圈，不压缩与滚动窗口各读写多少缓存', b, '蓝色是读缓存，橙色是写缓存，右边的数字是写了多少个 token。滚动窗口的总长更短，但从第 8 圈起，大半条都是橙的。')

# 图 16：15 圈总量与费用
COSTS = {'raw': (sum(INP), usd(*cost_cached(INP, [0, 0] + INP[1:NL])))}
for k in SIM:
    tt = [0] + [x['total'] for x in SIM[k][1:]]; COSTS[k] = (sum(tt), usd(*cost_cached(tt, hits(k))))
SU_IN = FIX + sum(BLK[1:6]); SU_EXTRA = SU_IN * PRICE / 1e6 + SUMTXT * 10 / 1e6   # 写摘要的那次调用：输入全价，输出 $10 / 百万
COSTS['su'] = (COSTS['su'][0] + SU_IN, COSTS['su'][1] + SU_EXTRA)
b = text(104, 20, '15 圈一共读多少', 'muted', 15) + text(300, 20, '用缓存，一共花多少', 'muted', 15)
mt, mc = max(v[0] for v in COSTS.values()), max(v[1] for v in COSTS.values())
for i, (k, nm) in enumerate((('raw', '不压缩'), ('cl', '清工具结果'), ('su', '摘要'), ('tr', '截断'), ('ro', '滚动窗口'))):
    y = 34 + i * 36; tk, co = COSTS[k]; hi = k == 'ro'
    b += text(96, y + 17, nm, 'warn' if hi else 'fg', 15, 'end') + seg(104, y, 120 * tk / mt, 23, 'read', 2) + text(104 + 120 * tk / mt + 6, y + 17, f0(tk), 'muted', 14)
    b += seg(300, y, 106 * co / mc, 23, 'write', 2) + text(300 + 106 * co / mc + 6, y + 17, f'${co:.4f}', 'warn' if hi else 'muted', 14)
fig(16, 480, 34 + 5 * 36, '五种做法 15 圈的总输入与总费用', b, '左边是 15 圈输入的总 token 数，右边是用了缓存以后的输入费用。滚动窗口读得最少，花得却最多。')

# ———— 文中数字 ————
N = {}
for k in ('SYS', 'TOOLS', 'RAG', 'FIX', 'OVER', 'BUD', 'TRIG', 'HDRN', 'SUMN', 'SUMTXT', 'CLRN', 'MEMN', 'HARDN', 'SUM_IN', 'W_TOT', 'R_TOT', 'SU_IN', 'AFTER'): N[k.lower()] = f0(globals()[k])
for t in range(1, NL + 1): N[f'i{t}'] = f0(INP[t]); N[f'u{t}'] = f0(U[t]); N[f'o{t}'] = f0(O[t]); N[f'r{t}'] = f0(R[t]); N[f'b{t}'] = f0(BLK[t]); N[f'h{t}'] = f0(RAW[t]['hist']); N[f'd{t}'] = f0(INP[t] - INP[t - 1])
for k in SIM:
    for t in range(1, NL + 1): N[f'{k}{t}'] = f0(SIM[k][t]['total'])
N.update(res12=f0(RAW[12]['res']), res12pc=pc(RAW[12]['res'] / INP[12]), hist12=f0(RAW[12]['hist']), over12=f0(INP[12] - BUD), full12=f0(INP[12] + RES_OUT),
         b1to5=f0(sum(BLK[1:6])), r123=f0(R[1] + R[2] + R[3]), clr3=f0(3 * CLRN), keypos=pc(KEYPOS), avg=f'{(INP[12] - INP[1]) / 11:.0f}',
         c_plain=f'{C_PLAIN:.4f}', c_cache=f'{C_CACHE:.4f}', c_w=f'{W_TOT * WR * PRICE / 1e6:.4f}', c_r=f'{R_TOT * RD * PRICE / 1e6:.4f}', c_broken=f'{C_BROKEN:.4f}', c_save=pc(1 - C_CACHE / C_PLAIN, 1),
         k_plain=f0(C_PLAIN * 1e4), k_cache=f0(C_CACHE * 1e4), su_extra=f'{SU_EXTRA:.4f}', ro_x=f'{COSTS["ro"][1] / COSTS["raw"][1]:.1f}',
         **{f'ct_{k}': f0(v[0]) for k, v in COSTS.items()}, **{f'cc_{k}': f'{v[1]:.4f}' for k, v in COSTS.items()})
# INP 末尾和 O 开头都含那行「助手开头」，加起来要减掉一份
ALL15 = INP[15] + O[15] - HDRN; S2MEM = counts(['# 记忆\n\n' + st.J(st.MEMORY) + '\n\n'])[0]; S2IN = FIX + S2MEM + counts([seg_user(st.SESSION2)])[0] + HDRN
N.update(all15=f0(ALL15), s2in=f0(S2IN), s2mem=f0(S2MEM), s2u=f0(counts([seg_user(st.SESSION2)])[0]), mempc=pc(MEMN / ALL15, 1),
         memory=json.dumps(st.MEMORY, ensure_ascii=False, indent=2), summary=st.SUMMARY, user1=st.LAPS[0]['user'], hard=st.HARD)
SLIM = [{k: x[k] for k in ('train', 'depart', 'arrive', 'second_class_price')} for x in st.GO]
N['slim'] = f0(counts([seg_res(st.J(SLIM))])[0])
N.update(raw8c=f'{usd(INP[8] - INP[7], INP[7]):.4f}', ro8w=f0(SIM['ro'][8]['total'] - ROH[8]), ro8c=f'{usd(SIM["ro"][8]["total"] - ROH[8], ROH[8]):.4f}', ro8x=f'{usd(SIM["ro"][8]["total"] - ROH[8], ROH[8]) / usd(INP[8] - INP[7], INP[7]):.0f}')
# 停一下：第 11 圈前停了 10 分钟
N['cold11'] = f'{INP[11] * WR * PRICE / 1e6:.4f}'; N['warm11'] = f'{usd(INP[11] - INP[10], INP[10]):.4f}'; N['coldx'] = f'{INP[11] * WR / ((INP[11] - INP[10]) * WR + INP[10] * RD):.0f}'
# 显存、计算量
sci = lambda v: f'{v / 10 ** math.floor(math.log10(v)):.2f} \\times 10^{{{math.floor(math.log10(v))}}}'
N.update(kvb=f0(KVB), kv6=f'{KVB * 6000 / 1e9:.2f}', kv128=f'{KVB * 131072 / 1e9:.1f}', kv1m=f'{KVB * 1048576 / 1e9:.0f}', kv1mx=f'{KVB * 1048576 / 80e9:.1f}',
         pair6=f0(6000 * 6001 / 2), pair12=f0(12000 * 12001 / 2), coef=f0(PAIR / 2 * LL['heads'] * LL['layers']), cross=f0(CROSS), sec128=f'{(ATTN(131072) + MM(131072)) / H100:.0f}')
for n, k in ((6000, '6'), (131072, '128'), (1048576, '1m')): N[f'at{k}'] = sci(ATTN(n)); N[f'mm{k}'] = sci(MM(n)); N[f'rt{k}'] = f'{ATTN(n) / MM(n):.2f}' if n < 1e6 else f'{ATTN(n) / MM(n):.1f}'
N['lap30'] = f'{12 + (14000 - INP[12]) / ((INP[12] - INP[1]) / 11):.0f}'; N['left16'] = f0(14000 - INP[12]); N['more16'] = f'{(14000 - INP[12]) / ((INP[12] - INP[1]) / 11):.0f}'
# 表：前 12 圈多了什么
WHAT = {1: '固定三样 + 用户的第一句话'}
for t in range(2, 13):
    l = st.LAPS[t - 2]; p = [(f'便条 {O[t-1]}' if 'call' in l else f'回答 {O[t-1]}')]
    if R[t - 1]: p.append(f'{l["res"]} {f0(R[t-1])}')
    if U[t]: p.append(f'用户 {U[t]}')
    WHAT[t] = ' + '.join(p)
N['laptable'] = '\n'.join(f'| {t} | {WHAT[t]} | {f0(INP[t] - INP[t-1])} | {f0(INP[t])} |' for t in range(1, 13))
top = sorted(st.HOTELS, key=lambda h_: -h_['rating'])[:3]
N['hoteltable'] = '\n'.join(f'| {h_["name"]} | {h_["rating"]} | {f0(h_["price_per_night"])} 元 | {"是" if h_["price_per_night"] <= 500 else "否"} |' for h_ in top)
N['sysfull'] = st.SYSTEM; N['raghead'] = st.RAG.split('\n')[0][:34]

# ———— 写实验页 ————
def show(l):
    out = []
    if 'user' in l: out.append(['user', l['user']])
    out.append(['model', l['text']] if 'text' in l else ['call', f'{l["call"][0]}({", ".join(str(v) for v in l["call"][1].values())})'])
    if 'result' in l: out.append(['tool', l['res'] + '：' + st.J(l['result'])])
    return out
toy = dict(sys=SYS, tools=TOOLS, rag=RAG, hdr=HDRN, U=U, O=O, R=R, clr=CLRN, sumn=SUMN, sumtxt=SUMTXT, win=WIN, out=RES_OUT, k=K, laps=[show(l) for l in L], summary=st.SUMMARY, cleared=st.CLEARED,
           hotels=[[h_['name'], h_['rating'], h_['price_per_night']] for h_ in st.HOTELS], food=[[f_['name'], f_['rating'], f_['note']] for f_ in st.FOOD], later=[x['train'] for x in LATER],
           memory=st.MEMORY, memn=int(N['s2mem']), s2=st.SESSION2, s2u=int(N['s2u']), all15=ALL15, inp=INP)
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1), encoding='utf-8')
LAB = ROOT / 'public/labs/context-window/index.html'; lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab: LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
else: print('实验页里还没有 TOY 标记')
# ———— 写文章 ————
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); print('没用到的图', sorted(set(figs) - used))
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
# 公式里的千分位逗号写成 {,}，否则 KaTeX 会在逗号后面多留一格
fixc = lambda m: re.sub(r'(?<=\d),(?=\d{3})', '{,}', m.group(0))
src = re.sub(r'\$\$.*?\$\$', fixc, src, flags=re.S)
src = re.sub(r'(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$(?!\$)', fixc, src)
# 图最后才放进去：图里的美元符号不是公式，不能让上面两行碰到
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/context-window.md').write_text(src, encoding='utf-8')
if __name__ == '__main__': print({k: v for k, v in N.items() if len(v) < 40})
