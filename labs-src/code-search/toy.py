"""《几千个文件里，Agent 怎么找到该改的那一行》的贯穿算例：文章分镜图、文中数字、搜索输出与实验页共用一份数据。
运行：python3 labs-src/code-search/toy.py（需要 node）
  → run.mjs 用实验页同源的 o200k 分词器真的跑一遍 core.js（小网店仓库、grep、三字母索引、符号表、代码地图、哈希树、小向量模型）
  → 生成 src/content/blog/code-search.md（填好 article.src.md 里的 {{figN}} 与 {{n:名字}}）
  → 写出 labs-src/code-search/toy.json，并把 core.js 原样写进实验页的 CORE 标记之间
"""
import json, math, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
D = json.loads(subprocess.run(['node', str(HERE / 'run.mjs')], capture_output=True, text=True, check=True).stdout)
REPO = D['repo']; F = list(REPO); G = D['grep']; FI = {x['f']: x for x in D['files']}
cm = lambda v: f'{v:,}'
tm = lambda v: f'{v:,}'.replace(',', '{,}')          # 公式里的千分位
L = {f: REPO[f].rstrip('\n').split('\n') for f in F}

# ———— 核对：正文写到的情节，数据里必须真的如此 ————
at = lambda k: [f"{h['file']}:{h['line']}" for h in G[k]['hits']]
assert at('port') == ['config.json:3', 'order.js:17', 'price.js:14'] and at('portw') == ['config.json:3']
assert at('listen') == ['app.js:32'] and at('n8080') == ['config.json:3', 'app.js:6', 'app.js:32']
assert len(at('total')) == 12 and len(at('totalw')) == 9 and at('ge200') == ['price.js:7'] and G['yh']['n'] == G['disc']['n'] == 0
assert at('n200') == ['app.js:21', 'app.js:22', 'app.js:25', 'app.js:27', 'price.js:7']
I3 = D['idx']['3']
assert I3['q']['8080']['cand'] == ['config.json', 'app.js', 'test.js'] and I3['q']['8080']['real'] == ['config.json', 'app.js'] and I3['q']['total']['cand'] == ['order.js', 'price.js', 'test.js'] and I3['q']['listen']['cand'] == ['app.js']
assert D['idx']['4']['q']['8080']['cand'] == ['config.json', 'app.js']
SY = D['sym']; assert SY['total']['def'] == 5 and [f"{c['file']}:{c['line']}" for c in SY['total']['calls']] == ['order.js:8', 'test.js:7', 'test.js:8']
VR = D['vec']['rank']; nm = lambda c: f"{c['file']} {c['name']}"
assert nm(VR[0][0]) == 'config.json 全文' and nm(VR[0][1]) == 'app.js start' and [nm(c) for c in VR[1][:4]] == ['price.js total', 'test.js 全文', 'order.js createOrder', 'order.js receipt'] and nm(VR[2][0]) == 'price.js total'
T = D['tree']; assert T['diff']['files'] == ['price.js'] and T['diff']['chunks'] == ['price.js total'] and D['stale']['hits'] == 0 and D['stale']['fhits'] == 2
RT = D['routes']

# ———— 文中用到的数字 ————
N = {}
lineno = lambda f, a=1, b=None, src=None: '\n'.join(f'{i:>2}  {l}'.rstrip() for i, l in list(enumerate((src or L[f]), 1))[a-1:b])
N |= {'config': REPO['config.json'].rstrip('\n'), 'app': lineno('app.js'), 'order': lineno('order.js'), 'price': lineno('price.js'), 'test': lineno('test.js')}
TOTL, TOTB = sum(x['lines'] for x in D['files']), sum(x['bytes'] for x in D['files'])
N |= {'lines': str(TOTL), 'bytes': cm(TOTB), 'bytesm': tm(TOTB), 'whole': str(D['whole']), 'appb': cm(FI['app.js']['bytes'])}
for k in G: N |= {f'g_{k}': G[k]['text'], f'g_{k}_n': str(G[k]['n']), f'g_{k}_t': str(G[k]['tok'])}
N |= {'cx_listen': D['ctx']['listen']['text'], 'cx_listen_t': str(D['ctx']['listen']['tok']), 'app_t': str(D['fileTok']['app.js'])}
for k, v in D['modes'].items(): N[f'm_{k}'] = str(v)
# 扫描速度（GitHub 工程博客 2023：8 核，13 GB 在内存里，2.769 s）
SP = 13 / 2.769; N |= {'speed': f'{SP:.1f}', 'percore': f'{SP/8:.1f}', 'big_mb': f'{TOTB*1000/1e6:.2f}', 'big_ms': f'{TOTB*1000/(SP*1e9)*1000:.1f}', 'big_x': cm(5000)}
N['avgb'] = str(round(TOTB / 5)); N['big20'] = f'{5000*20e3/(SP*1e9)*1000:.0f}'; N['cxl'] = str(D['ctx']['total']['lines']); N['cxall'] = str(sum(FI[f]['lines'] for f in ('order.js', 'price.js', 'test.js')))
for n in '234':
    x = D['idx'][n]; N |= {f'k{n}': cm(x['keys']), f'avg{n}': f"{x['avg']:.2f}", f'c8080_{n}': str(len(x['q']['8080']['cand'])), f'cstart_{n}': str(len(x['q']['start']['cand']))}
N |= {'p2': tm(256**2), 'p3': tm(256**3), 'p4': tm(256**4), 'read_listen': cm(I3['q']['listen']['read']), 'read_total': cm(I3['q']['total']['read']), 'read_8080': cm(I3['q']['8080']['read']), 'rl_pc': f"{I3['q']['listen']['read']/TOTB*100:.0f}"}
N |= {'linux_pc': f'{77/420*100:.0f}', 'sym_t': str(SY['tok']), 'symtext': SY['text'], 'ndefs': str(len(SY['defs']))}
MP = D['map']; N |= {'mapfull': MP['full'], 'map_t': str(MP['fullTok']), 'map20r': MP['fit']['20']['refs']['text'], 'map20r_t': str(MP['fit']['20']['refs']['tok']), 'map20p': MP['fit']['20']['pr']['text'], 'map20p_t': str(MP['fit']['20']['pr']['tok']), 'map30p': MP['fit']['30']['pr']['text'], 'map30p_t': str(MP['fit']['30']['pr']['tok'])}
N |= {'map_x': f"{D['whole']/MP['fullTok']:.0f}"}
RK = MP['rank']; S_ORDER, S_TEST, S_APP, S_PRICE = (RK[f] for f in ('order.js', 'test.js', 'app.js', 'price.js'))
assert abs(S_APP - .15) < 1e-9 and abs(S_ORDER - (.15 + .85*.15)) < 1e-9 and abs(S_PRICE - (.15 + .85*(S_ORDER + S_TEST))) < 1e-9
PR = {x['name']: x['pr'] for x in MP['pr']}; N |= {f'pr_{k}': f'{v:.3f}' for k, v in PR.items()}
N |= {'s_order': f'{S_ORDER:.4f}', 's_price': f'{S_PRICE:.3f}'}
N |= {'vk': str(D['vec']['k']), 'vn': str(D['vec']['n']), 'vvoc': str(D['vec']['vocab'])}
for i, r in enumerate(VR):
    for j, c in enumerate(r[:5]): N[f'v{i+1}_{j+1}'] = f"{c['cos']:.2f}"
s7 = lambda h: h[:7]
ta = {f['file']: f for f in T['a']['files']}; tb = {f['file']: f for f in T['b']['files']}
kid = lambda t, f, n: next(k for k in t[f]['kids'] if k['name'] == n)
NCH = sum(len(f['kids']) for f in T['a']['files'])
N |= {'h_t0': s7(kid(ta, 'price.js', 'total')['h']), 'h_t1': s7(kid(tb, 'price.js', 'total')['h']), 'h_p0': s7(ta['price.js']['h']), 'h_p1': s7(tb['price.js']['h']), 'h_r0': s7(T['a']['h']), 'h_r1': s7(T['b']['h']),
      'nch': str(NCH), 'cmp': str(T['diff']['cmp']), 'aftertotal': kid(tb, 'price.js', 'total')['text'], 'nkid': str(len(ta['price.js']['kids'])), 'g_add': str(len(D['reidx']['add'])), 'g_del': str(len(D['reidx']['del']))}
import hashlib
gitblob = lambda s: hashlib.sha1(b'blob %d\0' % len(s.encode()) + s.encode()).hexdigest()
for t in (T['a'], T['b']):
    for f in t['files']:
        for k in f['kids']: assert gitblob(k['text']) == k['h']
        assert hashlib.sha1(''.join(f"{k['name']} {k['h']}\n" for k in f['kids']).encode()).hexdigest() == f['h']
    assert hashlib.sha1(''.join(f"{f['file']} {f['h']}\n" for f in t['files']).encode()).hexdigest() == t['h']
# 三条路线
def step(c, i):
    out = f"第 {i+1} 次调用（输入 {cm(c['in'])} token）\n模型  " + (c.get('text') or c['think'])
    if c.get('name'):
        a = c['args']; arg = f"\"{a['pattern']}\"" if 'pattern' in a else f"\"{a['path']}\", {a['from']}, {a['to']}"
        out += f"\n模型  {c['name']}({arg})\n" + '\n'.join('工具  ' + l for l in c['res'].split('\n'))
    return out
for k in RT: N[f'r_{k}'] = '\n\n'.join(step(c, i) for i, c in enumerate(RT[k]['calls'])); N |= {f'r_{k}_sum': cm(RT[k]['sum']), f'r_{k}_summ': tm(RT[k]['sum']), f'r_{k}_n': str(len(RT[k]['calls']))}
N |= {f'rg{i+1}': str(c['in']) for i, c in enumerate(RT['grep']['calls'])} | {f'rm{i+1}': str(c['in']) for i, c in enumerate(RT['map']['calls'])}
FIX = 476; PER = D['whole'] / 5; CROSS = (RT['grep']['sum'] - FIX) / PER
N |= {'fix': str(FIX), 'per': f'{PER:.0f}', 'cross': f'{CROSS:.1f}', 'crossn': str(math.ceil(CROSS)), 'big_tok': tm(D['whole']*1000), 'big_tokt': cm(D['whole']*1000), 'crossd': tm(RT['grep']['sum'] - FIX), 'whole1': tm(FIX + D['whole'])}
assert RT['whole']['sum'] == FIX + D['whole']
_mr = RT['map']['calls'][1]['in'] - RT['map']['calls'][0]['in']; N |= {'mapread': str(_mr), 'mapcap': tm(2*(FIX + 1000) + _mr)}
N['read_rest'] = cm(TOTB - I3['q']['total']['read'])
assert MP['fullTok'] == 62 and D['whole'] == 607 and FIX == 476 and f'{PER:.1f}' == '121.4' and _mr == 133 and 2*(FIX + 62/5*7) + _mr < FIX + PER*7 and 2*(FIX + 62/5*6) + _mr > FIX + PER*6 and SY['tok'] < G['total']['tok']   # 正文公式里直接写了这几个数

# ———— SVG 小工具：颜色只用 CSS 变量。命中 / 查询 = accent，真正要找的 = ok，白跑的、漏掉的、要重算的 = warn ————
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'
def C(v, op=None): return f'style="fill:var(--{v}){f";fill-opacity:{op}" if op else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{esc(s)}</text>'
CW = 7.8   # 等宽字一个字符的宽度；用 textLength 固定住，框才对得准
cells = lambda s: sum(2 if ord(c) > 0x2e7f else 1 for c in s)
def mono(x, y, s, col='fg', size=13, cw=CW, anchor='start', weight=None):
    n = len(s); lead = n - len(s.lstrip(' ')); t = s.strip(' '); w = cells(t)*cw
    if anchor == 'middle': x -= w/2
    if anchor == 'end': x -= w
    return f'<text x="{x+lead*cw:.1f}" y="{y:.1f}" font-size="{size}" textLength="{w:.1f}" lengthAdjust="spacingAndGlyphs"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} style="fill:var(--{col});font-family:{MONO}">{esc(t)}</text>' if t else ''
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); Ln = 9; a = 0.42
    bx, by = x2 - Ln*math.cos(ang)*0.8, y2 - Ln*math.sin(ang)*0.8
    p1 = (x2 - Ln*math.cos(ang-a), y2 - Ln*math.sin(ang-a)); p2 = (x2 - Ln*math.cos(ang+a), y2 - Ln*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None, tint=None, op=.14):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="{f"fill:var(--{tint});fill-opacity:{op}" if tint else "fill:none"};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def dot(x, y, col, r=5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def cross(x, y, col='warn', r=6, w=2.6): return line(x-r, y-r, x+r, y+r, col, w) + line(x-r, y+r, x+r, y-r, col, w)
def tick(x, y, col='ok', r=7, w=2.8): return f'<path d="M{x-r:.1f} {y:.1f} L{x-r*.25:.1f} {y+r*.7:.1f} L{x+r:.1f} {y-r*.75:.1f}" {S_(col, w)}/>'
def tw(s, size=15): return sum(size if ord(c) > 0x2e7f else size * 0.52 for c in s)
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：四种办法看同一个函数
b = box(8, 8, 464, 98, 'line', 1.4, 8) + text(462, 28, 'price.js', 'muted', 14, 'end')
for i, l in enumerate(L['price.js'][4:8]): b += text(38, 32 + i*21, str(5+i), 'muted', 13, 'end') + mono(48, 32 + i*21, l, 'fg', 13.5, 8)
WAYS = [('grep', '一串字符', f"t-o-t-a-l，5 个文件里有 {G['total']['n']} 行出现它"), ('符号表', '一个名字', f"1 处定义，{len(SY['total']['calls'])} 处调用"), ('代码地图', '一行签名', 'function total(cart)'), ('向量', '一串数', f"和「优惠在哪算」的余弦 {VR[2][0]['cos']:.2f}，第 1 名")]
for i, (a, k, v) in enumerate(WAYS):
    y = 122 + i*38; b += box(8, y, 82, 30, 'accent', 1.6, 6, tint='accent') + text(49, y+20.5, a, 'accent', 15, 'middle', 600) + text(104, y+20.5, k, 'fg', 15) + (mono(186, y+20.5, v, 'fg', 13.5, 8) if v.startswith('function') else text(186, y+20.5, v, 'muted', 15))
figs['fig1'] = fig(480, 276, '四种办法各把同一个函数看成什么', b, '图 1　同一个函数，四种办法看到的是四样东西。数字都来自这一讲的小仓库，后面逐个算。')

# 图 2：搜 port，五个文件的缩略图
PW, GAP, LH = 84, 12, 5.8
hit = {(h['file'], h['line']) for h in G['port']['hits']}
def pages(hits, target, y0=26):
    s = ''
    for j, f in enumerate(F):
        x = 6 + j*(PW+GAP); s += text(x + PW/2, y0-10, f, 'fg', 14, 'middle') + box(x, y0, PW, len(L[f])*LH + 10, 'line', 1.2, 4)
        for i, l in enumerate(L[f], 1):
            y = y0 + 5 + (i-1)*LH; ind = len(l) - len(l.lstrip()); w = min(len(l.strip())*1.15, PW - 10 - ind*1.15)
            if (f, i) in hits: s += rect(x+2, y-.8, PW-4, LH-.4, 'accent', 1)
            elif (f, i) in target: s += box(x+2.5, y-.8, PW-5, LH-.2, 'warn', 1.6, 1)
            elif l.strip(): s += rect(x+5+ind*1.15, y+.6, w, 2.6, 'muted', 1, .45)
    return s
b = pages(hit, {('app.js', 32)}); y = 26 + 3*0 + (31)*LH + 8
b += arrow(262, y+1, 191, y+1, 'warn') + text(268, y-3, 'app.js 第 32 行才是', 'warn', 15) + text(268, y+17, '要找的，没有被搜到', 'warn', 15)
figs['fig2'] = fig(480, 26 + 36*LH + 16, '搜 port 时五个文件里命中的行', b, '图 2　五个文件的缩略图，每根灰条是一行代码。蓝色是搜 port 命中的 3 行；橙框是漏掉的那一行，端口写死在那里，可是它里面没有 port 这几个字母。')

# 图 3：交回去多少 token（listen）
BA = [('整个仓库', D['whole'], 'muted'), ('整个 app.js', D['fileTok']['app.js'], 'muted'), ('那一行，上下各带 2 行', D['ctx']['listen']['tok'], 'accent'), ('只有那一行', G['listen']['tok'], 'accent')]
b = ''; sc = 262 / D['whole']
for i, (n, v, col) in enumerate(BA): y = 8 + i*38; b += text(160, y+20, n, 'fg', 15, 'end') + rect(170, y, v*sc, 28, col, 3, .7 if col == 'muted' else None) + text(170 + max(v*sc, 1) + 8, y+20, str(v), col if col != 'muted' else 'fg', 15)
figs['fig3'] = fig(480, 160, '四种交回方式的 token 数', b, '图 3　搜 listen 之后，交回给模型多少 token。都是用 o200k 分词器数的，全文前面各带一行文件名。')

# 图 4：listen 拆成四个片段
b = ''; U = 40; X0 = 24
for i, c in enumerate('listen'): b += box(X0 + i*U, 10, U-4, 34, 'accent', 1.8, 5, tint='accent') + mono(X0 + i*U + (U-4)/2, 33, c, 'fg', 17, 10, 'middle')
for i, g in enumerate(('lis', 'ist', 'ste', 'ten')):
    y = 58 + i*36
    for j, c in enumerate(g): b += box(X0 + (i+j)*U, y, U-4, 28, 'fg', 1.3, 5) + mono(X0 + (i+j)*U + (U-4)/2, y+19.5, c, 'fg', 15.5, 9.5, 'middle')
    b += arrow(X0 + 6*U + 8, y+14, X0 + 6*U + 44, y+14, 'accent') + text(X0 + 6*U + 54, y+19.5, '、'.join(I3['q']['listen']['lists'][i]['files']), 'accent', 15)
b += text(X0 + 6*U + 54, 33, '在哪些文件里', 'muted', 14.5)
figs['fig4'] = fig(480, 204, 'listen 拆成四个三字母片段', b, '图 4　三个字母一段，每次往右挪一个。右边是目录里查到的名单：这四段都只在 app.js 里出现。')

# 图 5、6：名单求交集
def grid(q, note, extra=None):
    Q_ = I3['q'][q]; XS = [160 + j*70 for j in range(5)]; s = ''.join(text(x, 20, f.replace('config.json', 'config'), 'muted', 14, 'middle') for x, f in zip(XS, F)); y = 30
    for l in Q_['lists']:
        s += mono(66, y+21, l['g'], 'fg', 15.5, 9.5, 'middle')
        for x, f in zip(XS, F): s += box(x-31, y, 62, 30, 'accent' if f in l['files'] else 'line', 1.6 if f in l['files'] else 1.1, 5, tint='accent' if f in l['files'] else None, op=.3)
        y += 36
    y += 6; s += text(66, y+21, '三段都有' if len(Q_['lists']) == 3 else '两段都有', 'fg', 15, 'middle', 600)
    for x, f in zip(XS, F):
        c = f in Q_['cand']; s += box(x-31, y, 62, 30, 'accent' if c else 'line', 2.2 if c else 1.1, 5) + (text(x, y+20.5, '候选', 'accent', 15, 'middle') if c else '')
    y += 42; s += text(66, y+21, '回原文核对', 'fg', 15, 'middle', 600)
    for x, f in zip(XS, F):
        if f in Q_['cand']: ok = f in Q_['real']; n = sum(1 for h in G[note]['hits'] if h['file'] == f); s += box(x-31, y, 62, 30, 'ok' if ok else 'warn', 2, 5, tint='ok' if ok else 'warn') + text(x, y+20.5, f'{n} 行', 'ok' if ok else 'warn', 15, 'middle')
    return s, y + 40
b, h = grid('total', 'total')
figs['fig5'] = fig(480, h, '搜 total 时三张名单求交集', b, '图 5　蓝格表示这个片段的名单里有这个文件。三行都是蓝的才算候选，app.js 和 config.json 不用打开。最后一行是回原文逐行核对的结果。')
b, h = grid('8080', 'n8080')
h += 14; b += text(66, h+13, 'test.js 里', 'fg', 15, 'middle')
def frag(x, s, sub, col):
    i = s.index(sub); return box(x + i*9.5 - (2 if i == 0 or s[i-1] == ' ' else .3), h-5, len(sub)*9.5 + (2 if i == 0 or s[i-1] == ' ' else .3) + (2 if i + len(sub) == len(s) else .1), 25, col, 1.4, 3, tint=col, op=.3) + mono(x, h+13, s, 'fg', 15.5, 9.5)
b += frag(128, 'id: 8081', '808', 'warn') + frag(252, 'subtotal(cart), 1080', '080', 'warn')
figs['fig6'] = fig(480, h + 28, '搜 8080 时 test.js 是一个假候选', b, '图 6　test.js 两段都有，却不是同一处的：808 来自 8081，080 来自 1080。拼不成 8080，核对时剔掉。')

# 图 7：12 行 total 各是什么
CL = {(c['file'], c['line']): [] for c in SY['cls']}
for c in SY['cls']: CL[(c['file'], c['line'])].append(c['kind'])
NAME = {'def': '定义', 'call': '调用', 'import': '导入', 'export': '导出', 'comment': '注释', 'prop': '属性名', 'part': '更长的词'}
ORDER = ['def', 'call', 'import', 'export', 'comment', 'prop', 'part']
tag = lambda ks: next(k for k in ORDER if k in ks)
TAGS = [(f, n, tag(ks)) for (f, n), ks in CL.items()]; cnt = {k: sum(1 for t in TAGS if t[2] == k) for k in ORDER}; assert cnt == {'def': 1, 'call': 3, 'import': 2, 'export': 1, 'comment': 1, 'prop': 1, 'part': 3}, cnt
N |= {f'c_{k}': str(v) for k, v in cnt.items()}
b = ''
for i, (f, n, k) in enumerate(TAGS):
    y = 6 + i*25; good = k in ('def', 'call'); col = 'ok' if good else 'muted'
    if good: b += rect(4, y, 472, 23, 'ok', 4, .13)
    full = L[f][n-1].strip(); s = '… ' + full[full.index('cart, total:'):] if (f, n) == ('order.js', 8) else full; keep = s
    while cells(s) > 37: s = s[:-1]
    s = s if s == keep else s[:-1] + '…'
    b += text(72, y+17, NAME[k], col, 14.5, 'end', 600 if good else None) + text(86, y+17, f'{f}:{n}', 'muted', 13.5) + mono(170, y+17, s, 'fg' if good else 'muted', 13, CW)
figs['fig7'] = fig(480, 6 + 12*25 + 2, '搜 total 得到的 12 行各是什么', b, '图 7　搜 total 得到的 12 行。改参数时真正要动的只有绿色的 4 行：1 处定义，3 处调用。「更长的词」是 subtotal。')

# 图 8：看左右邻居
def toks(x, y, ps, marks):
    s = ''; pos = {}
    for i, t in enumerate(ps):
        w = len(t)*8.4 + 12; col = marks.get(i); s += box(x, y, w, 30, col or 'line', 2.2 if col else 1.2, 5, tint=col) + mono(x + w/2, y+20.5, t, 'fg', 14.5, 8.4, 'middle'); pos[i] = (x, w); x += w + 4
    return s, pos
lx = [t for _, t in D['lex']]; seg = lx[lx.index('{'):lx.index('}')+1]; ia, ib = [i for i, t in enumerate(seg) if t == 'total']
b = text(8, 20, 'order.js 第 8 行', 'muted', 14.5); s, p = toks(8, 30, seg, {ia: 'warn', ib: 'ok'}); b += s
xa, xb = p[ia][0] + p[ia][1]/2, p[ib][0] + p[ib][1]/2
b += line(xa, 62, xa, 80, 'warn', 1.6) + text(xa + 6, 98, '后面是冒号：属性名', 'warn', 15, 'end') + line(xb, 62, xb, 80, 'ok', 1.6) + text(xb - 6, 98, '后面是左括号：调用', 'ok', 15)
b += text(8, 138, 'order.js 第 14 行', 'muted', 14.5); s, p = toks(8, 148, ['format', '(', 'order', '.', 'total', ')'], {4: 'warn'}); b += s
xc = p[4][0] + p[4][1]/2; b += line(xc, 180, xc, 198, 'warn', 1.6) + text(xc, 216, '前面是点：取一个属性', 'warn', 15, 'middle')
figs['fig8'] = fig(480, 226, '同样写作 total，看左右邻居就知道是什么', b, '图 8　代码先被切成一个个词，再看每个 total 的左右邻居。同一行里的两个 total，一个是属性名，一个才是调用。')

# 图 9：谁调用了 total
b = box(302, 78, 170, 62, 'ok', 2.4, 8, tint='ok') + text(387, 102, '定义', 'ok', 15, 'middle', 600) + text(387, 126, 'price.js 第 5 行', 'fg', 15, 'middle')
for i, (t1, t2) in enumerate((('order.js 第 8 行', '在 createOrder 里'), ('test.js 第 7 行', '不在函数里'), ('test.js 第 8 行', '不在函数里'))):
    y = 8 + i*74; b += box(8, y, 158, 54, 'ok', 1.6, 8) + text(87, y+22, t1, 'fg', 15, 'middle') + text(87, y+42, t2, 'muted', 14, 'middle')
    b += arrow(170, y+27, 298, 109 + (i-1)*17, 'ok')
b += text(230, 34, '调用', 'ok', 15)
figs['fig9'] = fig(480, 214, 'total 的一处定义和三处调用', b, '图 9　符号表里 total 的定义和调用：一处定义，三处调用。改了定义，就顺着箭头往回找。')

# 图 10：向量排名
def vbars(y0, title, r, n, good):
    s = text(8, y0+16, title, 'fg', 15, weight=600)
    for i, c in enumerate(r[:n]):
        y = y0 + 26 + i*27; g_ = nm(c) in good; s += text(170, y+17, nm(c).replace(' 全文', '（全文）').replace(' 函数外', '（函数外）').replace('.js ', '.js：'), 'ok' if g_ else 'muted', 14.5, 'end') + rect(180, y, c['cos']*240, 21, 'ok' if g_ else 'muted', 3, None if g_ else .5) + text(188 + c['cos']*240, y+16, f"{c['cos']:.2f}", 'ok' if g_ else 'muted', 14.5)
    return s
b = vbars(0, '问题三：满 200 减 20 的优惠是在哪算的？', VR[2], 4, {'price.js total'}) + vbars(150, '问题二：要给 total 加一个运费参数，哪些地方要跟着改？', VR[1], 5, {'price.js total', 'test.js 全文', 'order.js createOrder'})
figs['fig10'] = fig(480, 150 + 26 + 5*27, '两个问题下各代码块的余弦排名', b, '图 10　每个函数算一块，按余弦从高到低排。绿色是真正相关的块。上面：第 1 名就是答案。下面：前 3 名碰巧全对，但第 4 名紧跟在后面，分数上看不出该在哪里停。')

# 图 11：文件之间谁用谁
P_ = {'app.js': (56, 44), 'order.js': (236, 44), 'price.js': (412, 110), 'test.js': (56, 176)}
b = ''.join(box(x-50, y-28, 100, 56, 'accent' if f == 'price.js' else 'fg', 2.2 if f == 'price.js' else 1.6, 8, tint='accent' if f == 'price.js' else None) + text(x, y-5, f, 'fg', 15.5, 'middle', 600) + text(x, y+17, f'{RK[f]:.3f}'.rstrip('0'), 'accent', 15.5, 'middle') for f, (x, y) in P_.items())
b += arrow(108, 44, 183, 44, 'fg') + text(146, 30, '2 次', 'muted', 14.5, 'middle') + arrow(288, 54, 359, 92, 'fg') + text(332, 58, '2 次', 'muted', 14.5) + arrow(108, 170, 359, 122, 'fg') + text(236, 172, '3 次', 'muted', 14.5, 'middle')
figs['fig11'] = fig(480, 212, '四个代码文件之间的调用和各自的分数', b, '图 11　箭头是「谁调用了谁」，旁边是调用次数，方框里是算出来的分数。price.js 收到的最多，分数最高。')

# 图 12：代码地图按分数装进预算
b = text(8, 20, '按分数从高到低', 'muted', 14.5) + text(330, 20, '分数', 'muted', 14.5, 'end') + text(472, 20, '累计 token', 'muted', 14.5, 'end')
mxp = max(PR.values()); cut = MP['fit']['30']['pr']['k']
for i, x in enumerate(MP['pr']):
    y = 30 + i*27 + (14 if i >= cut else 0); on = i < cut
    b += mono(8, y+17, x['sig'].replace('function ', ''), 'fg' if on else 'muted', 13.5, 8) + (rect(212, y+2, x['pr']/mxp*70, 19, 'accent', 3, None if on else .4) if x['pr'] else '') + text(330, y+17, f"{x['pr']:.3f}" if x['pr'] else '0', 'accent' if on and x['pr'] else 'muted', 14.5, 'end') + text(472, y+17, str(x['cum']), 'fg' if on else 'muted', 14.5, 'end')
yb = 30 + cut*27 + 5; b += line(8, yb, 372, yb, 'warn', 1.8, '5 4') + text(472, yb+5, '预算 30', 'warn', 14.5, 'end')
figs['fig12'] = fig(480, 30 + 9*27 + 16, '九个函数签名按分数排序后装进 30 token 的预算', b, f"图 12　从分数最高的开始往里装，再装一行就会超过 30 时停下。留下 {cut} 个，后面 {9-cut} 个被挤掉。token 数包含文件名那几行。")

# 图 13：哈希树
b = box(170, 6, 140, 46, 'warn', 2.2, 8, tint='warn') + text(240, 25, '整个仓库', 'fg', 14.5, 'middle') + mono(240, 44, s7(T['b']['h']), 'warn', 13, 8, 'middle')
FX = [50, 145, 240, 335, 430]
OD = ['config.json', 'app.js', 'price.js', 'order.js', 'test.js']
for x, f in zip(FX, OD):
    ch = f == 'price.js'; b += line(240, 52, x, 84, 'warn' if ch else 'line', 2.2 if ch else 1.5) + box(x-44, 84, 88, 46, 'warn' if ch else 'ok', 2.2 if ch else 1.4, 8, tint='warn' if ch else None) + text(x, 103, f, 'fg', 14.5, 'middle') + mono(x, 122, s7(tb[f]['h']), 'warn' if ch else 'ok', 13, 8, 'middle')
    if not ch: b += text(x, 147, f"{len(tb[f]['kids'])} 块", 'muted', 14.5, 'middle')
KX = [66, 182, 298, 414]
for x, k in zip(KX, tb['price.js']['kids']):
    ch = k['name'] == 'total'; b += line(240, 130, x, 192, 'warn' if ch else 'line', 2.2 if ch else 1.5) + box(x-52, 192, 104, 46, 'warn' if ch else 'ok', 2.2 if ch else 1.4, 8, tint='warn' if ch else None) + text(x, 211, k['name'], 'fg', 14.5, 'middle') + mono(x, 230, s7(k['h']), 'warn' if ch else 'ok', 13, 8, 'middle')
figs['fig13'] = fig(480, 246, '改了 total 之后哈希树里哪几个编号变了', b, '图 13　改完 total 之后的编号。橙色的三个变了，绿色的和改之前一样。从上往下比，绿色的整枝都不用再看。')

# 图 14：四种办法 × 三个问题
COLS = ['问题一', '问题二', '问题三']; SUB = ['端口写死在哪', 'total 改参数', '优惠在哪算']
MT = [('grep', [('ok', '搜 8080', '3 行里有它'), ('part', '搜 total', '12 行里有 4 行'), ('part', '搜 200', '5 行里有它')]),
      ('符号表', [('no', '没有名字可查', ''), ('ok', '正好 4 行', '不多不少'), ('no', '没有名字可查', '')]),
      ('代码地图', [('no', '签名里没有', '端口'), ('part', '只看到定义', ''), ('ok', '看名字猜到', 'price.js 的 total')]),
      ('向量', [('part', '排第 2', '第 1 是配置'), ('part', '前 3 块全对', '但不知道停在 3'), ('ok', '排第 1', '')])]
b = ''.join(text(140 + j*132, 20, a, 'fg', 15.5, 'middle', 600) + text(140 + j*132, 39, s_, 'muted', 14, 'middle') for j, (a, s_) in enumerate(zip(COLS, SUB)))
for i, (n, cs_) in enumerate(MT):
    y = 50 + i*58; b += text(66, y+31, n, 'fg', 15.5, 'end', 600)
    for j, (k, t1, t2) in enumerate(cs_):
        x = 140 + j*132 - 62; col = {'ok': 'ok', 'part': 'accent', 'no': 'line'}[k]; b += box(x, y, 124, 50, col, 2 if k == 'ok' else 1.4, 7, tint=col if k == 'ok' else None)
        tc = 'muted' if k == 'no' else 'fg'; b += text(x+62, y+(21 if t2 else 30), t1, tc, 14.5, 'middle') + (text(x+62, y+40, t2, tc if k != 'ok' else 'fg', 14, 'middle') if t2 else '')
figs['fig14'] = fig(480, 50 + 4*58, '四种办法回答三个问题的结果', b, '图 14　绿格是这个问题上最省事的办法，蓝框是找得到但要再读、再筛，灰框是帮不上忙。没有哪一行三格全绿。')

# 图 15：三条路线
b = ''; mxs = max(r['sum'] for r in RT.values()); sc = 300 / mxs
for i, (k, n, col) in enumerate((('grep', '边搜边读', 'accent'), ('map', '先给地图', 'accent'), ('whole', '整仓塞进去', 'accent'))):
    y = 10 + i*50; x = 96; b += text(88, y+22, n, 'fg', 15, 'end')
    for j, c in enumerate(RT[k]['calls']):
        w = c['in']*sc; b += box(x, y, w, 32, 'accent', 1.4, 3, tint='accent', op=.25) + (text(x + w/2, y+21.5, str(c['in']) if c['in'] < 1000 else cm(c['in']), 'fg', 14, 'middle')); x += w
    b += text(x + 8, y+21.5, cm(RT[k]['sum']), 'accent', 15.5, weight=600)
figs['fig15'] = fig(480, 154, '三条路线累计输入的 token', b, '图 15　回答问题三，三条路线各发了几次请求、每次输入多少 token，右边是合计。这时仓库只有 5 个文件。')

# ———— 输出 ————
toy = {'files': D['files'], 'whole': D['whole'], 'grep': {k: {'n': v['n'], 'tok': v['tok']} for k, v in G.items()}, 'modes': D['modes'], 'idx': {k: {a: v[a] for a in ('keys', 'avg', 'entries')} for k, v in D['idx'].items()},
       'map': {'pr': [{k: x[k] for k in ('name', 'refs', 'pr', 'cum')} for x in MP['pr']], 'rank': RK}, 'vec': [[{'chunk': nm(c), 'cos': round(c['cos'], 4)} for c in r[:5]] for r in VR], 'tree': {'before': T['a']['h'], 'after': T['b']['h'], 'diff': T['diff']}, 'routes': {k: {'sum': v['sum'], 'in': [c['in'] for c in v['calls']]} for k, v in RT.items()}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/code-search/index.html'
if LAB.exists():
    lab_ = LAB.read_text(encoding='utf-8'); core = (HERE / 'core.js').read_text(encoding='utf-8').rstrip('\n'); assert '</script' not in core and '/*CORE*/' in lab_
    lab_ = re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda m: '/*CORE*/\n' + core + '\n/*ENDCORE*/', lab_, flags=re.S)
    rt = {'fix': FIX, 'whole': D['whole'], 'map': MP['fullTok'], 'mapRead': RT['map']['calls'][1]['in'] - RT['map']['calls'][0]['in'], 'grepSum': RT['grep']['sum'], 'grepLast': RT['grep']['calls'][-1]['in'], 'hit': round(G['n200']['tok'] / G['n200']['n'])}
    assert 2*(FIX + rt['map']) + rt['mapRead'] == RT['map']['sum']
    lab_ = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/const RT = ' + json.dumps(rt) + ';/*END*/', lab_, flags=re.S); LAB.write_text(lab_, encoding='utf-8')
else: print('!! 还没有实验页')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), used ^ set(figs)
order = re.findall(r'\{\{fig(\d+)\}\}', src); assert order == sorted(order, key=int), order
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/code-search.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if len(v) < 40}, ensure_ascii=False))
