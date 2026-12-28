"""「为什么要叠很多层」一讲的贯穿算例：文章分镜图、文中数字与实验页 01–03 共用这组数。
运行：python3 labs-src/two-layer-induction/toy.py
  → 生成 src/content/blog/two-layer-induction.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/two-layer-induction/toy.json，并填进实验页的 /*TOY*/…/*END*/
第八、九、十步的训练结果来自 trained.json，由 train.mjs（和实验页同一份 core.js）算出；文件不在时会自动运行一次。
加 --retrain 强制重训（约 1 min）。
"""
import json, math, pathlib, re, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LAB = ROOT / 'public/labs/two-layer-induction/index.html'

# ———— 手搭的两层注意力 ————
# 每个 token 的向量分三格：我是谁 / 我前面是谁 / 下一个猜谁。每格给每个不同的字留一个数。
# 命中得 HIT 分，不命中 0 分（示意；已经算上除以 √d_k）。第 1 层只认「隔 1 格」，第 2 层拿第一格去对第二格。
HIT = 4.0
def softmax(s):
    e = [math.exp(v) for v in s]; t = sum(e); return e, t, [v / t for v in e]
def vocab(sent): return list(dict.fromkeys(sent))
def onehot(voc, c): return [1.0 if c == v else 0.0 for v in voc]
def mix(w, vs): return [sum(a * v[i] for a, v in zip(w, vs)) for i in range(len(vs[0]))]
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
def layer1(sent, hit=HIT, like=1.0):
    """like：末尾那个字和「张」有几成像（1 就是同一个字）。"""
    voc = vocab(sent); me = [onehot(voc, c) for c in sent]; me[-1] = [like * v for v in me[-1]]; share, prev = [], []
    for i in range(len(sent)):
        _, _, w = softmax([hit if i - j == 1 else 0.0 for j in range(i + 1)])
        share.append(w); prev.append(mix(w, me[:i + 1]))
    return voc, me, share, prev
def two(sent, hit=HIT, like=1.0):
    voc, me, share, prev = layer1(sent, hit, like)
    q = [hit * v for v in me[-1]]
    s = [dot(q, k) for k in prev]; e, t, w = softmax(s)
    return dict(voc=voc, me=me, share=share, prev=prev, q=q, s=s, e=e, sum=t, w=w, vote=mix(w, me))
def one(sent, hit=HIT):
    voc = vocab(sent); me = [onehot(voc, c) for c in sent]
    s = [dot([hit * v for v in me[-1]], k) for k in me]; e, t, w = softmax(s)
    return dict(voc=voc, me=me, s=s, e=e, sum=t, w=w, vote=mix(w, me))
SENT = list('叫张伟来了张')
A, O = two(SENT), one(SENT)
SW = {k: two(list(k)) for k in ('叫李娜来了李', '叫麦柚来了麦')}
LONG = list('叫张伟来了又叫李娜来了张'); L_ = two(LONG)
DBL = list('叫张伟叫张敏来张'); D_ = two(DBL)
FZ = two(SENT, like=0.8)                       # 末尾的字和「张」只有八成像
# 只有一层、但 k 直接用前一个字的（把「前面是谁」塞进 k）
_, _, SM = softmax([HIT if (i > 0 and SENT[i - 1] == '张') else 0.0 for i in range(6)])
assert max(range(5), key=lambda i: A['vote'][i]) == 2 and max(range(5), key=lambda i: O['vote'][i]) == 1

# ———— 真训的小模型 ————
TJ = HERE / 'trained.json'
if '--retrain' in sys.argv or not TJ.exists(): subprocess.run(['node', str(HERE / 'train.mjs')], check=True)
TR = json.loads(TJ.read_text())

# ———— 文中数字 ————
f2 = lambda v: f'{v:.2f}'; f3 = lambda v: f'{v:.3f}'; pc = lambda v: f'{v*100:.1f}%'; pcm = lambda v: f'{v*100:.1f}\\%'
wei = 2
N = {
    'e4': f3(math.exp(4)), 'o_sum': f3(O['sum']), 'o_w': f3(O['w'][1]), 'o_w4': f'{O["w"][1]:.4f}', 'o_wpc': pc(O['w'][1]), 'o_low': pc(O['w'][0]), 'o_lowf': f'{O["w"][0]:.4f}', 'o_vote': f3(O['vote'][1]),
    'o_2e4': f3(2 * math.exp(4)), 'o_vlow': f3(O['vote'][0]),
    'l1_sum': f3(math.exp(4) + 2), 'l1_w': f3(A['share'][wei][1]), 'l1_w4': f'{A["share"][wei][1]:.4f}', 'l1_wpc': pc(A['share'][wei][1]), 'l1_o': f3(A['share'][wei][0]), 'l1_opc': pc(A['share'][wei][0]),
    'l1_last': f3(A['share'][5][4]), 'l1_lastpc': pc(A['share'][5][4]), 'l1_last_zhang': f3(A['prev'][5][1]), 'l1_last1': f3(A['share'][5][0]),
    's_wei': f3(A['s'][wei]), 'e_wei': f3(A['e'][wei]), 'a_sum': f3(A['sum']), 'a_w': f3(A['w'][wei]), 'a_wpc': pc(A['w'][wei]), 'a_vote': f3(A['vote'][wei]), 'a_zhang': f3(A['vote'][1]),
    'a_sumterms': ' + '.join(f3(v) for v in A['e'][:3]), 'a_sumterms2': ' + '.join(f3(v) for v in A['e'][3:]),
    'li': pc(SW['叫李娜来了李']['w'][2]), 'mai': pc(SW['叫麦柚来了麦']['w'][2]), 'long': pc(L_['w'][2]), 'long_s': f3(L_['s'][2]), 'long_na': pc(L_['w'][8]), 'long_rest': f'{(1 - L_["w"][2])*100:.1f}%',
    'dbl_a': pc(D_['w'][2]), 'dbl_b': pc(D_['w'][5]), 'dbl_s1': f3(D_['s'][2]), 'dbl_s2': f3(D_['s'][5]), 'dbl_e1': f3(D_['e'][2]), 'dbl_e2': f3(D_['e'][5]), 'dbl_sum': f3(D_['sum']),
    'dbl_p1': f3(D_['prev'][2][1]), 'dbl_p2': f3(D_['prev'][5][1]),
    'fz_s': f3(FZ['s'][wei]), 'fz_e': f3(FZ['e'][wei]), 'fz_sum': f3(FZ['sum']), 'fz_rest': f3(FZ['sum'] - FZ['e'][wei]), 'fz_w': pc(FZ['w'][wei]), 'fz_wm': pcm(FZ['w'][wei]), 'fz_q': f'{HIT*0.8:.1f}',
    'sm': pc(SM[2]), 'sm_m': pcm(SM[2]),
}
def layer2_rows():
    out = []
    for i, c in enumerate(SENT):
        nm = c + ('（第一个）' if i == 1 else '（末尾）' if i == 5 else '')
        out.append(f'| {nm} | ${f3(A["prev"][i][1])}$ | ${f3(A["s"][i])}$ | ${f3(A["e"][i])}$ | {pc(A["w"][i])} |')
    return '\n'.join(out)
N['tab2'] = layer2_rows()
t1, t2 = TR['test1'], TR['test2']
at = lambda c, s: next(v for v in c if v[0] == s)
ot = TR['others']
N.update({
    'par': f'{TR["params"][0]:,}', 'acc1': pc(t1[1]), 'acc2': pc(t2[1]), 'loss1': f2(t1[0]), 'loss2': f2(t2[0]), 'long1': pc(TR['long1'][1]), 'seen1': pc(TR['seen1']),
    'c1_100': f2(at(TR['curve1'], 100)[1]), 'c2_100': f2(at(TR['curve2'], 100)[1]), 'c1_200': f2(at(TR['curve1'], 200)[1]), 'c2_200': f2(at(TR['curve2'], 200)[1]), 'c2_250': f2(at(TR['curve2'], 250)[1]),
    'ln16': f2(math.log(16)), 'chance': pc(1 / 16),
    'one_lo': pc(min([t1[1]] + [v['one'][1] for v in ot.values()])), 'one_hi': pc(max([t1[1]] + [v['one'][1] for v in ot.values()])), 'two_lo': pc(min([t2[1]] + [v['two'][1] for v in ot.values()])),
    'prev': pc(TR['scores'][0][0]), 'ind1': pc(TR['scores'][2][1]), 'ind2': pc(TR['scores'][3][1]), 'indoff1': pc(TR['scoresOff'][2][1]), 'indoff2': pc(TR['scoresOff'][3][1]),
    'off00': pc(TR['off']['0.0'][1]), 'off01': pc(TR['off']['0.1'][1]), 'off10': pc(TR['off']['1.0'][1]), 'off11': pc(TR['off']['1.1'][1]), 'offL2': pc(TR['offL2'][1]),
    'ask': pc(TR['ask'][0]), 'askp': pc(TR['ask'][1]), 'clear': pc(TR['askClear'][0]),
    'n5': f'{16*15*14*13*12:,}', 'h_prev_j': pc(TR['heat'][0][2][1]), 'h_ind': pc(TR['heat'][2][8][3]),
})
LN = TR['oneLen']; allseed = {TR['seed']: dict(scores=TR['scores'], off=[TR['off'][k][1] for k in ('0.0', '0.1', '1.0', '1.1')], offL1=TR['offL1'][1]), **ot}
both = [v for v in allseed.values() if min(v['scores'][0][0], v['scores'][1][0]) > .4]          # 第 1 层两个头都在看前一个的起点
assert len(allseed) == 6 and len(both) == 2 and all(min(v['scores'][2][1], v['scores'][3][1]) > .85 for v in allseed.values())
top_off = max(v['offL1'] for v in allseed.values())
N.update({'len10': pc(LN['10'][0]), 'len11': pc(LN['11'][0]), 'len10b9': pc(LN['10'][1][9]), 'len11b9': pc(LN['11'][1][9]),
          'bk_lo': pc(min(o for v in both for o in v['off'][:2])), 'bk_hi': pc(max(o for v in both for o in v['off'][:2])), 'l1off_hi': f'{math.ceil(top_off * 100)}%'})
assert max(range(26), key=lambda k: LN['10'][1][k]) == max(range(26), key=lambda k: LN['11'][1][k]) == 9 and min(LN['10'][1][9], LN['11'][1][9]) > .5 and LN['11'][0] < 1 / 16
assert TR['askClear'][0] == 0 and TR['selfOnly'] == 16      # 清空上文以后，16 个字母都是原样再写一遍
assert TR['params'][0] == TR['params'][1] == 16*24*2 + 4*4*12*24 + 4*26

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v, op=None): return f'style="fill:var(--{v})' + (f';fill-opacity:{op:.3f}' if op is not None else '') + '"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{s}</text>'
def rect(x, y, w, h, col, r=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{h:.1f}" rx="{r}" {C(col, op)}/>'
def box(x, y, w, h, col='line', sw=1.5, r=6): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" {S_(col, sw)}/>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arc(x1, y1, x2, y2, h, col, w=2.2):
    """从 (x1,y1) 向上拱 h 到 (x2,y2) 的箭头；箭头沿曲线末端的方向。"""
    cx1, cy1, cx2, cy2 = x1 + (x2 - x1) * .18, y1 - h * 1.33, x2 - (x2 - x1) * .18, y2 - h * 1.33
    ang = math.atan2(y2 - cy2, x2 - cx2); L = 10; a = .42
    bx, by = x2 - L * math.cos(ang), y2 - L * math.sin(ang)
    p = [(x2 - L * math.cos(ang + d), y2 - L * math.sin(ang + d)) for d in (-a, a)]
    return (f'<path d="M{x1:.1f} {y1:.1f} C{cx1:.1f} {cy1:.1f} {cx2:.1f} {cy2:.1f} {bx:.1f} {by:.1f}" {S_(col, w)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" {C(col)}/>')
def arrowh(x1, y, x2, col, w=2.2): return line(x1, y, x2 - 9, y, col, w) + f'<path d="M{x2:.1f} {y:.1f} l-10 -4.5 v9 z" {C(col)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
def num(v): return '1' if v > .9995 else f'{v:.2f}'
def grid(x0, y0, rows, heads, col, cw, ch, gap=4, size=15, hi=None):
    b = ''
    for j, c in enumerate(heads): b += text(x0 + j * (cw + gap) + cw / 2, y0 - 8, c, 'muted', 16, 'middle')
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            x, y = x0 + j * (cw + gap), y0 + i * (ch + gap)
            b += rect(x, y, cw, ch, 'line', 4, .28) if v < .005 else rect(x, y, cw, ch, col, 4, .12 + .38 * v) + text(x + cw / 2, y + ch / 2 + 5.5, num(v), 'fg' if v > .5 else 'muted', size, 'middle', weight=600 if v > .5 else None)
    return b
def bars(rows, tl, vl, fl, cl, tr, vr, fr, cr, hl, hr, x1=78, x2=296, w=112, h=38):
    b = text(x1, 22, tl, 'muted') + text(x2, 22, tr, 'muted')
    for i, t in enumerate(rows):
        y = 40 + i * h; b += text(66, y + 17, t, 'fg', 16, 'end')
        for x0, vals, fmt, col, hs in ((x1, vl, fl, cl, hl), (x2, vr, fr, cr, hr)):
            wv = w * vals[i] / max(vals); on = i in hs
            b += rect(x0, y, max(wv, 1.5), 24, col if on else 'line') + text(x0 + max(wv, 1.5) + 7, y + 17.5, fmt(vals[i]), col if on else 'muted', 16, weight=600 if on else None)
    return b, 40 + len(rows) * h + 2
ROWS = ['叫', '张', '伟', '来', '了', '张']

figs = {}
# 图 1：每个字只带着「我是谁」
b = grid(66, 34, A['me'], A['voc'], 'fg', 74, 26)
for i, c in enumerate(ROWS): b += text(40, 34 + i * 30 + 18.5, c, 'fg', 17, 'middle')
figs['fig1'] = fig(480, 34 + 6 * 30 + 4, '六个字的向量，每个字只在自己那一列是 1', b, '图 1　六个 token 的向量，一行一个。每一列管一个字：是它就填 1，不是就填 0（图里空着的都是 0）。两个「张」的向量完全相同。')

# 图 2：一层，找和自己一样的
b, h = bars(ROWS, '分数', O['s'], lambda v: f'{v:.0f}', 'warn', '份额', O['w'], pc, 'warn', (1, 5), (1, 5))
figs['fig2'] = fig(480, h, '末尾的张去找和自己一样的字，两个张各得 4 分，各分到 48.2%', b, '图 2　末尾的「张」去找「张」。两个「张」平分了几乎全部份额，「伟」和其他字一样，只有 0.9%。')

# 图 3：伟的分数不随它前面是谁而变
b = ''
for r, (s, tag, ok) in enumerate((('叫张伟来了张', '写「伟」', 'ok'), ('叫李伟来了张', '还是写「伟」', 'warn'))):
    y = 74 + r * 142
    for i, c in enumerate(s):
        x = 14 + i * 58; hot = (r == 1 and i == 1)
        b += box(x, y, 46, 34, 'warn' if i == 5 else ('accent' if i == 2 else 'line'), 2 if i in (2, 5) else 1.5) + text(x + 23, y + 23, c, 'fg', 18, 'middle', weight=600 if hot else None)
    b += arc(14 + 5 * 58 + 23, y - 3, 14 + 2 * 58 + 23, y - 3, 34, 'warn') + text(14 + 3.5 * 58 + 23, y - 45, '4 分', 'warn', 16, 'middle', weight=600)
    b += text(14 + 2 * 58 + 23, y + 56, '伟的 k = (0, 0, 1, 0, 0)' if r == 0 else '伟的 k 还是 (0, 0, 1, 0, 0)', 'accent', 15, 'middle')
    b += text(372, y + 23, tag, ok, 16, weight=600)
figs['fig3'] = fig(480, 290, '伟前面换成李，伟的键不变，得分也不变', b, '图 3　橙色箭头从提问的「张」指向被看的「伟」。下面一行把「伟」前面的「张」换成「李」：「伟」的 k 只由它自己算出来，所以一点没变，分数也还是 4 分，可这句话里并没有「张伟」。')

# 图 4：第 1 层的头，每个字看前一个
b = ''; y = 96
for i, c in enumerate(ROWS):
    x = 22 + i * 76; b += box(x, y, 50, 36, 'accent' if i == 2 else 'line', 2.2 if i == 2 else 1.5) + text(x + 25, y + 24, c, 'fg', 18, 'middle')
    if i: b += arc(x - 76 + 31, y - 3, x + 19, y - 3, 30, 'accent', 2.6 if i == 2 else 1.8) + text(x - 13, y - 44, pc(A['share'][i][i-1]), 'accent', 15, 'middle', weight=600 if i == 2 else None)
b += text(22, 176, '「伟」的三个份额', 'muted')
for j in range(3):
    yy = 190 + j * 32; v = A['share'][2][j]
    b += text(102, yy + 17, ROWS[j] + ('（自己）' if j == 2 else ''), 'fg', 16, 'end')
    b += rect(114, yy, max(270 * v, 2), 22, 'accent' if j == 1 else 'line') + text(114 + max(270 * v, 2) + 7, yy + 17, pc(v), 'accent' if j == 1 else 'muted', 16, weight=600 if j == 1 else None)
figs['fig4'] = fig(480, 288, '第 1 层的头：每个字把最大的份额给前一个字', b, '图 4　第 1 层的头。箭头从前一个字指向后一个字，表示内容往哪边搬；上面是份额。下面是「伟」分出去的三份。')

# 图 5：第 1 层之后，每行两格
b = text(46, 20, '第一格：我是谁', 'fg', 16) + text(270, 20, '第二格：我前面是谁', 'accent', 16)
b += grid(46, 54, A['me'], A['voc'], 'fg', 37, 27, 4, 14) + grid(270, 54, A['prev'], A['voc'], 'accent', 37, 27, 4, 14)
for i, c in enumerate(ROWS): b += text(24, 54 + i * 31 + 19, c, 'fg', 17, 'middle')
b += box(42, 54 + 2 * 31 - 3, 434, 33, 'fg', 1.5, 7)
figs['fig5'] = fig(480, 54 + 6 * 31 + 4, '第 1 层算完以后，每个字的向量多了一格，写着前面是谁', b, '图 5　第 1 层算完之后的向量。灰色那一格和图 1 一样，蓝色那一格是新写上去的。看框起来的「伟」：它现在既知道自己是「伟」，又知道前面是「张」。图里只留两位小数。')

# 图 6：第 2 层
b, h = bars(ROWS, '第二格里「张」的数', [p[1] for p in A['prev']], f3, 'accent', '份额', A['w'], pc, 'warn', (2,), (2,))
figs['fig6'] = fig(480, h, '第 2 层：末尾的张去问谁的前面是张，伟得到 89.8%', b, '图 6　末尾的「张」问：谁的前面是「张」？左边是每个字第二格里「张」那一个数，乘 4 就是分数；右边是份额。「伟」拿走了 89.8%。')

# 图 7：两种做法写出来的票
b, h = bars(A['voc'], '只用一层', O['vote'], f3, 'fg', '两层配合', A['vote'], f3, 'ok', (1,), (2,))
figs['fig7'] = fig(480, h, '只用一层得票最多的是张，两层配合得票最多的是伟', b, '图 7　写进「下一个猜谁」那一格的五个数。只用一层，最高的是「张」；两层配合，最高的是「伟」。')

# 图 8：归纳头的一般形状
b = ''; y = 132; xs = [16, 92, 178, 300, 412]; labs = ['A', 'B', '…', 'A', 'B']
for i, (x, t) in enumerate(zip(xs, labs)):
    if t == '…': b += text(x + 38, y + 25, '… …', 'muted', 18, 'middle'); continue
    b += (f'<rect x="{x}" y="{y}" width="50" height="38" rx="6" {S_("ok", 2, "5 4")}/>' if i == 4 else box(x, y, 50, 38, 'line' if i < 3 else 'warn', 1.5 if i < 3 else 2.2)) + text(x + 25, y + 26, t, 'ok' if i == 4 else 'fg', 19, 'middle', italic=True)
b += arc(xs[0] + 25, y - 3, xs[1] + 14, y - 3, 26, 'accent') + arc(xs[1] + 32, y - 3, xs[3] + 25, y - 3, 74, 'warn') + arrowh(xs[3] + 55, y + 19, xs[4] - 5, 'ok')
b += text(12, y - 44, '第 1 层', 'accent', 16, weight=600) + text(222, 24, '第 2 层：抄回 B', 'warn', 16, 'middle', weight=600)
b += text(12, y + 66, '第 1 层在 B 身上写下「我前面是 A」', 'accent', 16) + text(12, y + 92, '第 2 层问「谁的前面是 A」，找到 B，把它抄过来', 'warn', 16)
figs['fig8'] = fig(480, y + 104, '归纳头：前面出现过 A B，再看到 A 就写 B', b, '图 8　归纳头做的事：上文出现过「A 后面跟着 B」，再遇到 A，就写 B。箭头和图 4 一样，表示内容往哪边搬。A、B 可以是任何 token。')

# 图 9：两条损失曲线
x0, y0, pw, ph = 46, 236, 414, 206; X = lambda s: x0 + s / 400 * pw; Y = lambda v: y0 - v / 3 * ph
b = ''
for v in (0, 1, 2, 3): b += line(x0, Y(v), x0 + pw, Y(v), 'line', 1) + text(x0 - 8, Y(v) + 5.5, str(v), 'muted', 15, 'end')
for s in (0, 100, 200, 300, 400): b += text(X(s), y0 + 21, str(s), 'muted', 15, 'middle')
b += text(x0 + pw, y0 + 41, '训练步数', 'muted', 15, 'end') + text(4, 16, '损失', 'muted', 15)
for cv, col in ((TR['curve1'], 'muted'), (TR['curve2'], 'warn')): b += f'<polyline points="{" ".join(f"{X(s):.1f},{Y(l):.1f}" for s, l, _ in cv)}" {S_(col, 2.8)}/>'
b += text(X(400), Y(2.0) - 26, f'一层：猜对 {t1[1]*100:.1f}%', 'muted', 16, 'end', weight=600) + text(X(400), Y(0.2), f'两层：猜对 {t2[1]*100:.1f}%', 'warn', 16, 'end', weight=600)
figs['fig9'] = fig(480, y0 + 48, '一层模型和两层模型的损失曲线', b, '图 9　灰线是一层、4 个头，橙线是两层、每层 2 个头，参数一样多。前 110 步两条线几乎重合，然后两层的那条突然掉下去，一层的一直停在 2 附近。')

# 图 10：四个头的热力图
LET = 'ABCDEFGHIJKLMNOP'; hx = TR['heatX']; n = len(hx); cs = 16.4; b = ''
tt = ['第 1 层，头 1', '第 1 层，头 2', '第 2 层，头 1', '第 2 层，头 2']
for g, M in enumerate(TR['heat']):
    ox, oy = 26 + (g % 2) * 240, 48 + (g // 2) * 262; col = 'accent' if g < 2 else 'warn'
    b += text(ox, oy - 28, tt[g], col, 16, weight=600)
    for i in range(n):
        b += text(ox - 11, oy + i * cs + 12.5, LET[hx[i]], 'muted', 12, 'middle') + text(ox + i * cs + cs / 2, oy - 6, LET[hx[i]], 'muted', 12, 'middle')
        for j in range(i + 1): b += rect(ox + j * cs, oy + i * cs, cs - 1.4, cs - 1.4, col, 2, .07 + .93 * M[i][j])
figs['fig10'] = fig(480, 48 + 262 + n * cs + 6, '训好的两层模型里四个头的注意力热力图', b, '图 10　训好的两层模型读「AFJCMHAFJCMH」。每一行是一个字母，看它把份额分给左边哪些字母，颜色越深份额越大。')

# 图 11：关掉一个头
rows = [('都开着', t2[1], 'ok'), ('关第 1 层头 1', TR['off']['0.0'][1], 'accent'), ('关第 1 层头 2', TR['off']['0.1'][1], 'line'), ('关第 2 层头 1', TR['off']['1.0'][1], 'line'), ('关第 2 层头 2', TR['off']['1.1'][1], 'line'), ('第 2 层全关', TR['offL2'][1], 'warn')]
b = text(126, 20, '猜对的比例', 'muted')
for i, (t, v, col) in enumerate(rows):
    yy = 34 + i * 36; b += text(114, yy + 18, t, 'fg', 16, 'end') + rect(126, yy, 280 * v, 25, col) + text(126 + 280 * v + 8, yy + 18, pc(v), 'muted' if col == 'line' else col, 16, weight=None if col == 'line' else 600)
figs['fig11'] = fig(480, 34 + 6 * 36 + 2, '分别关掉每个头以后猜对的比例', b, '图 11　每次关掉一个头再考。关掉「看前一个」的那个头，第 2 层还在，成绩却掉到 ' + pc(TR['off']['0.0'][1]) + '。')

# 图 12：GPT-2 small 里的两类头
b = ''; mk = {(2, 2): 'accent', (4, 11): 'accent', (5, 5): 'warn', (6, 9): 'warn'}; gx, gy, cw, rh = 48, 34, 34.5, 15.5
for l in range(12):
    b += text(gx + l * cw + 14, gy - 10, str(l), 'muted', 15, 'middle')
    for hh in range(12): b += rect(gx + l * cw, gy + hh * rh, 28, 12, mk.get((l, hh), 'line'), 3, None if (l, hh) in mk else .45)
b += text(4, gy - 10, '层', 'muted', 15)
for hh in (0, 5, 11): b += text(gx - 10, gy + hh * rh + 11, str(hh), 'muted', 14, 'end')
yy = gy + 12 * rh + 22; b += rect(48, yy - 12, 16, 13, 'accent', 3) + text(71, yy, '看前一个 token', 'accent', 16) + rect(238, yy - 12, 16, 13, 'warn', 3) + text(261, yy, '归纳头', 'warn', 16)
figs['fig12'] = fig(480, yy + 10, 'GPT-2 small 的 144 个头里，两类头所在的层', b, '图 12　GPT-2 small 有 12 层，每层 12 个头（都从 0 编号）。一列是一层，一格是一个头。蓝色的在前，橙色的在后，相差一到四层。')

# ———— 输出 ————
toy = {'hit': HIT, 'sent': ''.join(SENT), 'sents': [''.join(SENT), '叫李娜来了李', '叫麦柚来了麦', ''.join(LONG), ''.join(DBL)], 'share': round(A['w'][2], 6), 'one': round(O['w'][1], 6)}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([a-zA-Z0-9_]+)\}\}', src))
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-zA-Z0-9:_]+\}\}', src)
assert not left, left
(ROOT / 'src/content/blog/two-layer-induction.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if k != 'tab2'}, ensure_ascii=False)); print(N['tab2']); print('没用到的数字:', sorted(set(N) - used))
