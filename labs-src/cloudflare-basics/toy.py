"""Cloudflare 一讲的贯穿算例：一个个人小网站（首页 + 一张照片 + 一个留言接口），访问者在合肥，源站在洛杉矶。
运行：python3 labs-src/cloudflare-basics/toy.py
  → 生成 src/content/blog/cloudflare-basics.md（把 article.src.md 里的 {{fig:名字}} {{ref:名字}} {{n:名字}} 填好）
  → 写出 labs-src/cloudflare-basics/toy.json（全部中间数字，便于核对）
往返时间的算法、光纤光速 204 km/ms、绕远系数 1.5、城市坐标都与网络那一讲的实验页相同。
价格与免费额度查自 developers.cloudflare.com、cloudflare.com/plans 与 AWS 公开价目，查证日期 2026-12-28；价格变了只改这里的常量。
"""
import math, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 一、往返时间 ————
FIBER, DETOUR = 204, 1.5                       # 光纤里的光速 km/ms；绕远系数
GEO = {'合肥': (31.82, 117.23), '香港': (22.32, 114.17), '东京': (35.68, 139.69), '洛杉矶': (34.05, -118.24)}
def dist(a, b):
    (p1, l1), (p2, l2) = GEO[a], GEO[b]; p1, l1, p2, l2 = map(math.radians, (p1, l1, p2, l2))
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
    return round(2 * 6371 * math.asin(math.sqrt(h)))
def rtt(a, b, k=DETOUR): return round(2 * dist(a, b) / FIBER * k)
D_VO, D_VE, D_EO, D_ED, D_LD = dist('合肥', '洛杉矶'), dist('合肥', '香港'), dist('香港', '洛杉矶'), dist('香港', '东京'), dist('洛杉矶', '东京')
VO, VE, EO, ED, LD = rtt('合肥', '洛杉矶'), rtt('合肥', '香港'), rtt('香港', '洛杉矶'), rtt('香港', '东京'), rtt('洛杉矶', '东京')
SRV, EDGE, QRY = 40, 5, 5                      # 源站处理、节点处理、D1 查询，单位 ms（示意；前两个与网络那一讲的实验相同）

# ———— 二、一次访问在每一步要多久 ————
# 每一行：(名字, 起点, [(时长, 颜色)…])；accent = 访问者与节点之间，warn = 去源站，ok = 节点去 D1
def visit(hand, home, photo, msg):
    """hand：一次握手；home/photo/msg：三样东西各自的分段耗时"""
    s = lambda seg: sum(v for v, _ in seg)
    t1, t2 = s(hand), 2 * s(hand); t3 = t2 + s(home)
    rows = [('TCP 握手', 0, hand), ('TLS 握手', t1, hand), ('首页', t2, home), ('照片', t3, photo), ('留言', t3, msg)]
    return rows, t3 + max(s(photo), s(msg)), t3 + s(photo)
O_ = [(VO, 'warn')]; OS = [(VO + SRV, 'warn')]
BACK = [(VE + EDGE, 'accent'), (EO + SRV, 'warn')]; HIT = [(VE + EDGE, 'accent')]
MSG_W = [(VE + EDGE, 'accent'), (ED + QRY, 'ok')]
V0 = visit(O_, OS, OS, OS)
V2 = visit([(VE, 'accent')], BACK, BACK, BACK)
V3 = visit([(VE, 'accent')], BACK, HIT, BACK)
V4 = visit([(VE, 'accent')], HIT, HIT, BACK)
V6 = visit([(VE, 'accent')], HIT, HIT, MSG_W)
# 同样是第 6 步的配置，但访问者被带到洛杉矶节点
HIT_L = [(VO + EDGE, 'accent')]; MSG_L = [(VO + EDGE, 'accent'), (LD + QRY, 'ok')]
VL = visit([(VO, 'accent')], HIT_L, HIT_L, MSG_L)
T0, T2, T3, T4, T6, TL = V0[1], V2[1], V3[1], V4[1], V6[1], VL[1]
REQ0, REQB, REQH, REQW, REQL = VO + SRV, VE + EDGE + EO + SRV, VE + EDGE, VE + EDGE + ED + QRY, VO + EDGE + LD + QRY

# ———— 三、回源次数与流量 ————
KB = {'home': 20, 'photo': 400, 'msg': 2}; PER = sum(KB.values())
VISITS, DAYS, TIMES = 10_000, 30, 50           # 每天访问次数（示意）、一个月按 30 天、「涨到 50 倍」
TTL = 120                                       # 源站没有给缓存头时，200 响应默认缓存 120 min
FILL = 24 * 60 // TTL                           # 一个节点、一个文件，一天最多回源几次
HITRATE = (VISITS - FILL) / VISITS
REQDAY = {0: 3 * VISITS, 1: 3 * VISITS, 2: 3 * VISITS, 3: 2 * VISITS + FILL, 4: VISITS + 2 * FILL, 6: 2 * FILL}
def egress(step, times=1):                      # 源站一个月流出多少 GB（1 GB = 1,000,000 KB）
    v = VISITS * DAYS * times; f = FILL * DAYS
    kb = {0: v * PER, 3: v * (KB['home'] + KB['msg']) + f * KB['photo'],
          4: v * KB['msg'] + f * (KB['photo'] + KB['home']), 6: f * (KB['photo'] + KB['home'])}[step]
    return kb / 1e6
AWS_FREE, AWS_GB = 100, 0.09                    # AWS 北加州：每月前 100 GB 免费，之后首档（10 TB 内）每 GB 0.09 美元
def aws(gb): return max(0, gb - AWS_FREE) * AWS_GB
EG = {(s, t): egress(s, t) for s in (0, 3, 4, 6) for t in (1, TIMES)}
COST = {k: aws(v) for k, v in EG.items()}
assert max(EG.values()) < 10_000, '超出首档，要按分档算'
# Workers 与 D1
W_FREE_DAY, ROWS, D1_FREE_ROWS = 100_000, 20, 5_000_000
W_BASE, W_INC, W_PRICE, CPU_AVG, CPU_INC, CPU_PRICE = 5, 10, 0.30, 2.2, 30, 0.02   # 次数与 CPU ms 都以「百万」计
W_M = VISITS * TIMES * DAYS / 1e6; CPU_M = W_M * CPU_AVG
W_REQ_COST = max(0, W_M - W_INC) * W_PRICE; W_CPU_COST = max(0, CPU_M - CPU_INC) * CPU_PRICE
W_COST = W_BASE + W_REQ_COST + W_CPU_COST
# R2：留言附图
UP_DAY = 200; R2_FREE, R2_PRICE = 10, 0.0185
R2_DAYGB = UP_DAY * KB['photo'] / 1e6; R2_YEAR = R2_DAYGB * 365; R2_BILL = math.ceil(R2_YEAR - R2_FREE); R2_COST = R2_BILL * R2_PRICE

# ———— 四、限流 ————
ATK_RATE, ATK_SEC, LIM, WIN, BLOCK = 20, 60, 10, 10, 10
def ratelimit():
    passed, t_block, cnt, t0 = [], -1.0, 0, 0.0
    for k in range(ATK_RATE * ATK_SEC):
        t = k / ATK_RATE
        if t < t_block - 1e-9: continue
        if t_block > 0 and cnt >= LIM: cnt, t0, t_block = 0, t, -1.0
        if t - t0 >= WIN: cnt, t0 = 0, t
        if cnt < LIM: passed.append(t); cnt += 1
        else: t_block = t + BLOCK
    return passed
PASS = ratelimit(); ATK = ATK_RATE * ATK_SEC
BATCH = [t for i, t in enumerate(PASS) if i % LIM == 0]
assert len(PASS) == LIM * len(BATCH)
REDIR = 20                                      # Fetch 标准：同一个请求最多跟随 20 次重定向，加上最初那次共 21 个请求

# ———— 文中用到的数字 ————
th = lambda v: f'{v:,}'
g2 = lambda v: f'{v:,.2f}'
def gb(v): return f'{v:,.3f}'.rstrip('0').rstrip('.')
N = {
    'dvo': th(D_VO), 'dve': th(D_VE), 'deo': th(D_EO), 'ded': th(D_ED), 'dld': th(D_LD),
    'vo': VO, 've': VE, 'eo': EO, 'ed': ED, 'ld': LD, 'srv': SRV, 'edge': EDGE, 'qry': QRY,
    'vo_raw': f'{2*D_VO/FIBER*DETOUR:.1f}', 've_raw': f'{2*D_VE/FIBER*DETOUR:.1f}', 'eo_raw': f'{2*D_EO/FIBER*DETOUR:.1f}', 'ed_raw': f'{2*D_ED/FIBER*DETOUR:.1f}', 'ld_raw': f'{2*D_LD/FIBER*DETOUR:.1f}',
    'req0': REQ0, 'reqb': REQB, 'reqh': REQH, 'reqw': REQW, 'reql': REQL, 'lhit': VO + EDGE,
    't0': T0, 't2': T2, 't3': T3, 't4': T4, 't6': T6, 'tl': TL, 'tl_more': TL - T0,
    'photo2': V2[2], 'photo3': V3[2], 'photo4': V4[2],
    'save_hand1': VO - VE, 'save_hand': 2 * (VO - VE), 'extra1': REQB - REQ0, 'extra': 2 * (REQB - REQ0), 'save2': T0 - T2, 'save4': T3 - T4, 'save6': T4 - T6,
    'ratio': f'{T6/T0*100:.0f}%',
    'home': KB['home'], 'photo': KB['photo'], 'msg': KB['msg'], 'per': PER, 'per3': KB['home'] + KB['msg'],
    'visits': th(VISITS), 'vmonth': th(VISITS * DAYS), 'vtimes': th(VISITS * TIMES), 'times': TIMES,
    'r0': th(REQDAY[0]), 'r3': th(REQDAY[3]), 'r4': th(REQDAY[4]), 'r6': th(REQDAY[6]), 'fill': FILL, 'ttl': TTL,
    'fillmonth': FILL * DAYS, 'fill5': FILL * 5, 'hitrate': f'{HITRATE*100:.2f}%', 'hitrate_m': f'{HITRATE*100:.2f}\\%', 'r2x': th(2 * VISITS),
    'kbmonth': th(VISITS * DAYS * PER), 'dayGB': gb(VISITS * PER / 1e6), 'eg0': gb(EG[0, 1]), 'eg3': gb(EG[3, 1]), 'eg4': gb(EG[4, 1]), 'eg0x': gb(EG[0, TIMES]), 'eg3x': gb(EG[3, TIMES]), 'eg4x': gb(EG[4, TIMES]),
    'photomonth': gb(VISITS * DAYS * KB['photo'] / 1e6), 'photofill': gb(FILL * DAYS * KB['photo'] / 1e6), 'dyn3': gb(VISITS * DAYS * (KB['home'] + KB['msg']) / 1e6),
    'c0': g2(COST[0, 1]), 'c0x': g2(COST[0, TIMES]), 'c3x': g2(COST[3, TIMES]), 'over0': gb(EG[0, 1] - AWS_FREE), 'over0x': gb(EG[0, TIMES] - AWS_FREE), 'over3x': gb(EG[3, TIMES] - AWS_FREE),
    'rowsday': th(VISITS * ROWS), 'rowspc': f'{VISITS*ROWS/D1_FREE_ROWS*100:.0f}%', 'wmonth': gb(W_M), 'wover': gb(W_M - W_INC), 'wreq': g2(W_REQ_COST),
    'cpum': gb(CPU_M), 'cpuover': gb(CPU_M - CPU_INC), 'wcpu': g2(W_CPU_COST), 'wcost': g2(W_COST), 'rowsmonth': th(int(W_M * ROWS)),
    'poll_per': 1 + 6, 'poll_max': th(W_FREE_DAY // 7),
    'atk': th(ATK), 'batches': len(BATCH), 'pass': len(PASS), 'passpc': f'{len(PASS)/ATK*100:.0f}%', 'batchlist': '、'.join(f'{t:g}' for t in BATCH),
    'loop': REDIR, 'loopreq': REDIR + 1, 'loopms': th((REDIR + 1) * REQB), 'loops': f'{(REDIR+1)*REQB/1000:.1f}',
    'l_home': REQ0 - (VO + EDGE), 'l_msg': REQL - REQ0,
    'argo': round(2 * D_EO / FIBER * 1.3), 'r2day': gb(R2_DAYGB), 'r2free': f'{R2_FREE/R2_DAYGB:.0f}', 'r2year': gb(R2_YEAR), 'r2over': gb(R2_YEAR - R2_FREE), 'r2bill': R2_BILL, 'r2cost': g2(R2_COST),
}
assert N['c0'] == '2.39' and round(COST[4, 1], 2) == round(COST[3, 1], 2) == round(COST[4, TIMES], 2) == round(COST[6, TIMES], 2) == 0

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=15, anchor='start', weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w, dash) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def rect(x, y, w, h, col, rx=3): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col, sw=1.8, rx=7, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def soft(x, y, w, h, col): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" style="fill:var(--{col});fill-opacity:.24;stroke:var(--{col});stroke-width:1.4"/>'
def node(x, y, w, h, s, col, size=15): return box(x, y, w, h, col) + text(x + w / 2, y + h / 2 + 5.5, s, col, size, 'middle', 600)
def dot(x, y, col, r=6): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def cross(x, y, col='warn', r=7): return line(x - r, y - r, x + r, y + r, col, 3) + line(x - r, y + r, x + r, y - r, col, 3)
FIGS = {}
def fig(name, h, label, body, cap): FIGS[name] = (h, label, body, cap)

# ———— 瀑布图：一次访问的五行 ————
def waterfall(name, V, label, cap, hi=(), ghost=None, legend=(('warn', '去洛杉矶源站'),)):
    rows, total, _ = V; x0, sc, y0, rh = 86, (472 - 86) / 800, 40, 34
    X = lambda ms: x0 + ms * sc; yb = y0 + 5 * rh + 4
    b = ''; lx = x0
    for col, s in legend:
        b += rect(lx, 8, 14, 14, col) + text(lx + 20, 20.5, s, 'muted', 14); lx += 36 + sum(14 if ord(c) > 0x2e7f else 7.2 for c in s) + 8
    for ms in (0, 200, 400, 600, 800):
        b += line(X(ms), y0 - 6, X(ms), yb, 'line', 1) + text(X(ms), yb + 18, f'{ms}' if ms < 800 else '800 ms', 'muted', 13, 'middle' if ms < 800 else 'end')
    if ghost: b += line(X(ghost), y0 - 6, X(ghost), yb + 24, 'muted', 1.6, '3 4')
    b += line(X(total), y0 - 6, X(total), yb + (24 if X(800) - X(total) > 46 else 2), 'fg', 1.8, '6 4')
    for i, (nm, st, segs) in enumerate(rows):
        y = y0 + i * rh; on = nm in hi
        b += text(x0 - 10, y + 17.5, nm, 'fg', 15, 'end', 700 if on else None)
        x = X(st); dur = sum(v for v, _ in segs)
        for v, col in segs: b += rect(x, y + 2, v * sc, 22, col, 2); x += v * sc
        s = f'{dur} ms'; w = 8 + len(s) * 7.6
        wt = 700 if on else None
        if x + 6 + w < X(total) - 4 or x > X(total) - 2 and x + 7 + w < 476: b += text(x + 7, y + 18, s, 'fg', 14, weight=wt)
        elif X(st) - 7 - w > x0 - 4: b += text(X(st) - 7, y + 18, s, 'fg', 14, 'end', wt)
        else: b += text(X(total) + 7, y + 18, s, 'fg', 14, weight=wt)
    lab = f'共 {total} ms'; tx = min(max(X(total), x0 + 40), 436)
    b += text(tx, yb + 42, lab, 'fg', 16, 'middle', 700)
    if ghost: b += text(min(max(X(ghost), tx + 92), 430), yb + 42, f'上一步 {ghost} ms', 'muted', 14, 'middle')
    fig(name, yb + 50, label, b, cap)
LEG2 = (('accent', '和香港节点之间'), ('warn', '节点去洛杉矶源站'))
waterfall('wf0', V0, '没有 Cloudflare 时一次访问的时间线', f'每一行是一件事，横轴是从点开网址算起的时间。照片和留言同时出发，所以并排。五段全是橙色：每一趟都要跨太平洋。', hi=())
waterfall('wf2', V2, '打开代理后一次访问的时间线', f'两次握手从 {VO} ms 缩成 {VE} ms（左上角两小段蓝色）。每个请求反而长了一点，因为要在香港中转。', hi=('TCP 握手', 'TLS 握手'), ghost=T0, legend=LEG2)
waterfall('wf3', V3, '照片被缓存后一次访问的时间线', f'只有「照片」这一行变了：橙色那段消失，从 {REQB} ms 变成 {REQH} ms。总时间没变，因为还要等留言。', hi=('照片',), legend=LEG2)
waterfall('wf4', V4, '首页也被缓存后一次访问的时间线', f'「首页」这一行也没有橙色了，后面的照片和留言因此提前 {REQB-REQH} ms 出发。只剩留言还要跨太平洋。', hi=('首页',), ghost=T3, legend=LEG2)
waterfall('wf6', V6, '留言接口搬到 Workers 后一次访问的时间线', f'留言那一行的橙色换成了绿色：不再去洛杉矶，只去东京的数据库。整次访问 {T6} ms。', hi=('留言',), ghost=T4, legend=(('accent', '和香港节点之间'), ('ok', '节点去东京 D1')))
waterfall('wfl', VL, '访问者被带到洛杉矶节点时一次访问的时间线', f'网站一个字没改，只是访问者被带到了洛杉矶节点：{TL} ms，比不用 Cloudflare 的 {T0} ms 还慢。', hi=(), legend=(('accent', '和洛杉矶节点之间'), ('ok', '节点去东京 D1')))

# ———— 路线图：四座城市的相对位置（示意） ————
P = {'合肥': (62, 62), '香港': (118, 158), '东京': (232, 74), '洛杉矶': (418, 118)}
def city(k, s, col, dx=0, dy=-14, anchor='middle'): return dot(*P[k], col) + text(P[k][0] + dx, P[k][1] + dy, s, col, 15, anchor, 600)
def seg(a, b, col, off=11):
    (x1, y1), (x2, y2) = P[a], P[b]; L = math.hypot(x2 - x1, y2 - y1); ux, uy = (x2 - x1) / L, (y2 - y1) / L
    return arrow(x1 + ux * off, y1 + uy * off, x2 - ux * off, y2 - uy * off, col, 2.6)
b = seg('合肥', '洛杉矶', 'warn') + city('合肥', '合肥：访问者', 'fg', 0) + city('洛杉矶', '洛杉矶：源站', 'warn', 0, 28)
b += text(250, 70, f'{D_VO:,} km', 'warn', 15, 'middle') + text(232, 116, f'一个来回 {VO} ms', 'warn', 15, 'middle')
fig('p0', 160, '访问者在合肥，源站在洛杉矶', b, f'没有 Cloudflare：合肥的访问者直接和洛杉矶的源站说话，一个来回 {VO} ms。')
def base2(): return city('合肥', '合肥：访问者', 'fg', 0) + city('香港', '香港：Cloudflare 节点', 'accent', 0, 30) + city('洛杉矶', '洛杉矶：源站', 'warn', 0, 28)
b = seg('合肥', '香港', 'accent') + seg('香港', '洛杉矶', 'warn') + base2()
b += text(100, 108, f'{D_VE:,} km，来回 {VE} ms', 'accent', 15) + text(280, 171, f'{D_EO:,} km，来回 {EO} ms', 'warn', 15, 'middle')
fig('p2', 200, '打开代理后，路分成两段', b, f'打开代理之后路分成两段：短的一段（蓝）{VE} ms，长的一段（橙）{EO} ms。访问者只和香港节点说话。')
b = seg('合肥', '香港', 'accent') + seg('香港', '东京', 'ok') + city('合肥', '合肥：访问者', 'fg', 0) + city('香港', '香港：运行 Worker', 'accent', 0, 30) + city('东京', '东京：D1 数据库', 'ok', 0, -14)
b += dot(*P['洛杉矶'], 'line') + text(418, 146, '洛杉矶：不用去了', 'muted', 15, 'middle')
b += text(62, 116, f'{VE} ms', 'accent', 15, 'middle') + text(196, 134, f'{D_ED:,} km，来回 {ED} ms', 'ok', 15)
fig('p6', 200, '留言请求只到香港和东京', b, f'取留言的路：合肥到香港，香港的 Worker 去东京查数据库。最长的那段跨太平洋的路没有了。')

# ———— 灰云与橙云 ————
def cloud(x, y, col): return f'<path d="M{x} {y+13} a6 6 0 0 1 1 -11.6 a8 8 0 0 1 15 -1.6 a6.6 6.6 0 0 1 4 13.2 z" {C(col)}/>'
def panel(y, col, title, ans, acol, via):
    s = cloud(14, y + 6, col) + text(44, y + 20, title, 'fg', 15, weight=700) + text(16, y + 46, 'DNS 回答：', 'muted', 15) + text(104, y + 46, ans, acol, 15)
    s += node(12, y + 60, 84, 34, '访问者', 'fg')
    if via: s += arrow(98, y + 77, 158, y + 77, 'accent') + node(160, y + 60, 140, 34, 'Cloudflare 节点', 'accent') + arrow(302, y + 77, 378, y + 77, 'warn')
    else: s += arrow(98, y + 77, 378, y + 77, 'warn')
    return s + node(380, y + 60, 84, 34, '源站', 'warn')
b = panel(2, 'muted', '灰色云：仅 DNS', '198.51.100.25（源站的 IP）', 'warn', False) + panel(120, 'warn', '橙色云：代理', '104.16.1.1（Cloudflare 的 IP）', 'accent', True)
fig('cloud', 222, '同一条 DNS 记录在灰色云和橙色云下的两种回答', b, '同一条记录，两种回答。灰色云说出源站的 IP，访问者直接过去；橙色云说出 Cloudflare 的 IP，访问者先到节点。')

# ———— 节点上的三站 ————
b = f'<defs></defs>' + node(20, 6, 150, 34, '请求来了', 'fg') + box(8, 58, 464, 214, 'accent', 2, 10) + text(462, 80, 'Cloudflare 节点', 'accent', 15, 'end', 700)
ST = [('① 安全检查', '恶意请求：拦下', '第 5 步'), ('② Workers', '有代码接手：当场回答', '第 6 步'), ('③ 缓存', '有副本：直接返回', '第 3、4 步')]
prev = 40
for i, (nm, out, stp) in enumerate(ST):
    y = 88 + i * 62
    b += arrow(95, prev, 95, y - 2, 'muted', 1.8) + node(20, y, 150, 38, nm, 'accent') + arrow(172, y + 19, 206, y + 19, 'muted', 1.8)
    b += box(208, y, 166, 38, 'line', 1.6, 7, '5 4') + text(291, y + 24.5, out, 'fg', 14.5, 'middle') + text(462, y + 24.5, stp, 'muted', 14.5, 'end'); prev = y + 38
b += arrow(95, prev, 95, 306, 'warn', 2.2) + node(20, 308, 150, 36, '源站', 'warn') + text(182, 331, '三站都没办成的，才回源', 'warn', 15)
b = b.replace('<defs></defs>', '')
fig('stations', 350, '一个请求在节点上依次经过安全检查、Workers 和缓存', b, '请求从上往下走。虚线框是在节点上就结束的三种结局；只有三站都没办成的请求，才沿橙色箭头去源站。')

# ———— 缓存时间线 ————
b = ''; X = lambda h: 60 + (h - 10) * 98
def lane(y, title, parts, marks):
    s = text(8, y, title, 'fg', 15, weight=700)
    for a, c, col, lab in parts: s += soft(X(a), y + 12, (c - a) * 98 - 3, 26, col) + (text((X(a) + X(c)) / 2, y + 30, lab, 'fg', 14, 'middle') if lab else '')
    for h, lab in marks: s += arrow(X(h), y + 62, X(h), y + 41, 'warn', 2) + text(X(h), y + 78, lab, 'warn', 14, 'middle')
    return s
b += lane(22, '不管它', [(10, 12, 'muted', '返回旧照片'), (12, 14, 'ok', '返回新照片')], [(10, '回源'), (12, '过期，回源')])
b += lane(132, '点了 Purge', [(10, 10.5, 'muted', '旧'), (10.5, 12.5, 'ok', '返回新照片'), (12.5, 14, 'ok', '返回新照片')], [(10, '回源'), (10.5, '回源'), (12.5, '过期，回源')])
b += line(X(10.5), 26, X(10.5), 172, 'fg', 1.6, '5 4') + text(X(10.5) + 8, 24, '10:30 你换了照片', 'fg', 14)
for h in (10, 11, 12, 13, 14): b += text(X(h), 236, f'{h}:00', 'muted', 13, 'middle')
fig('cache', 244, '缓存副本什么时候过期、清除缓存有什么用', b, f'一个节点上那份照片的一生。副本存 {TTL} min；中途换了照片，节点并不知道，要等过期，或者你主动清除。')

# ———— 限流 ————
b = ''; X = lambda t: 24 + t * 7.2
b += text(24, 20, f'没有规则：{ATK:,} 个全部到达源站', 'warn', 15, weight=700) + rect(X(0), 30, X(60) - X(0), 28, 'warn', 3)
b += text(24, 92, f'有规则：只放过 {len(BATCH)} 批，每批 {LIM} 个', 'fg', 15, weight=700) + rect(X(0), 102, X(60) - X(0), 28, 'line', 3)
for t in BATCH: b += rect(X(t), 102, LIM / ATK_RATE * 7.2, 28, 'warn', 1) + text(X(t) + 1.8, 148, f'{t:g}', 'warn', 13, 'middle')
for i, t in enumerate(BATCH[:-1]): b += text((X(t) + X(BATCH[i + 1])) / 2 + 2, 121, f'拦 {BLOCK} s', 'muted', 13, 'middle')
b += text(X(60), 148, '60 s', 'muted', 13, 'middle')
fig('limit', 156, '限流规则下，60 s 的攻击里有哪些请求被放过', b, f'横轴是攻击开始后的时间。橙色是到达源站的请求：有了规则之后只剩 {len(BATCH)} 条细缝，共 {len(PASS)} 个。')

# ———— 六步总表图 ————
SUM = [('0 没有 Cloudflare', T0, REQDAY[0]), ('1 只用 DNS', T0, REQDAY[1]), ('2 打开代理', T2, REQDAY[2]), ('3 缓存照片', T3, REQDAY[3]), ('4 缓存首页', T4, REQDAY[4]), ('6 留言搬到 Worker', T6, REQDAY[6])]
b = text(140, 20, '一次访问等多久', 'accent', 15, weight=700) + text(312, 20, '源站每天收到的请求', 'warn', 15, weight=700)
for i, (nm, t, r) in enumerate(SUM):
    y = 32 + i * 34
    b += text(132, y + 17, nm, 'fg', 14, 'end')
    b += rect(140, y, 104 * t / T0, 22, 'accent') + text(146 + 104 * t / T0, y + 17, f'{t} ms', 'fg', 14)
    b += rect(312, y, 104 * r / REQDAY[0], 22, 'warn') + text(318 + 104 * r / REQDAY[0], y + 17, f'{r:,}', 'fg', 14)
fig('sum', 32 + 6 * 34 + 2, '每一步的等待时间与源站请求数', b, '左边是访问者等的时间，右边是源站每天要接的请求。第 5 步的防护规则不影响正常访问者，所以没有单列。')

# ———— SSL 四种模式 ————
b = text(132, 20, '访问者', 'fg', 15, 'middle', 700) + text(286, 20, 'Cloudflare', 'accent', 15, 'middle', 700) + text(440, 20, '源站', 'warn', 15, 'middle', 700)
MODES = [('Off', 0, 0, '明文', '明文'), ('Flexible', 1, 0, '加密', '明文'), ('Full', 1, 1, '加密', '加密，不查证书'), ('Full (strict)', 1, 2, '加密', '加密，查证书')]
for i, (nm, a, c, la, lc) in enumerate(MODES):
    y = 58 + i * 46
    b += text(6, y + 5, nm, 'fg', 15, weight=700)
    for x1, x2, enc, lab in ((132, 286, a, la), (286, 440, c, lc)):
        b += line(x1 + 9, y, x2 - 9, y, 'ok' if enc else 'muted', 4 if enc == 2 or (enc and x1 == 132) else 2.4, None if enc else '5 5') + text((x1 + x2) / 2, y - 9, lab, 'ok' if enc else 'muted', 14, 'middle')
    b += dot(132, y, 'fg', 5) + dot(286, y, 'accent', 5) + dot(440, y, 'warn', 5)
fig('ssl', 58 + 3 * 46 + 16, 'SSL 四种模式下两段路各自是否加密', b, '一次访问有两段路，每种模式就是对这两段路的四种安排。绿色实线是加密，灰色虚线是明文。')

# ———— 重定向循环 ————
XS = (60, 246, 420); b = ''
for x, s, col in zip(XS, ('浏览器', '香港节点', '源站'), ('fg', 'accent', 'warn')): b += node(x - 48, 6, 96, 32, s, col) + line(x, 38, x, 262, 'line', 1.5, '4 4')
def msg(y, i, j, s, col, sub=None):
    d = 5 if XS[j] > XS[i] else -5
    r = arrow(XS[i] + d, y, XS[j] - d, y, col) + text((XS[i] + XS[j]) / 2, y - 9, s, col, 14.5, 'middle')
    return r + (text((XS[i] + XS[j]) / 2, y + 18, sub, 'muted', 13.5, 'middle') if sub else '')
b += msg(76, 0, 1, '① 我要 https 版的首页', 'fg', '加密') + msg(122, 1, 2, '② 我要 http 版的首页', 'accent', '明文') + msg(172, 2, 1, '③ 请改用 https', 'warn') + msg(214, 1, 0, '④ 请改用 https', 'accent')
b += f'<path d="M{XS[0]-5} 218 C 14 214, 14 84, {XS[0]-14} 77" {S_("warn", 2.2, "5 4")}/>' + f'<path d="M{XS[0]-6} 76 l-12 -3 l3 10 z" {C("warn")}/>'
b += text(70, 246, '浏览器照做，又回到 ①', 'warn', 15)
fig('loop', 268, 'Flexible 模式遇到强制 HTTPS 的源站时的重定向循环', b, 'Flexible 模式遇上强制 HTTPS 的源站。问题出在 ②：浏览器明明用的是 https，节点却用 http 去问源站。')

# ———— KV 最终一致 ————
b = ''; X = lambda t: 108 + t * 3.9
for y, nm, parts in ((44, '东京节点', [(0, 90, 'ok', '读到「维护中」')]), (92, '纽约节点', [(0, 60, 'muted', '还是读到「正常」'), (60, 90, 'ok', '「维护中」')])):
    b += text(X(-3) , y + 19, nm, 'fg', 15, 'end', 600)
    for a, c, col, lab in parts: b += soft(X(a), y, (c - a) * 3.9 - 3, 28, col) + text((X(a) + X(c)) / 2, y + 19, lab, 'fg', 14, 'middle')
b += line(X(0), 30, X(0), 128, 'fg', 1.8, '6 4') + text(X(0), 22, '0 s：在东京把公告改成「维护中」', 'fg', 14.5)
b += text(X(60), 146, '60 s：旧副本过期', 'fg', 14, 'middle') + line(X(60), 122, X(60), 130, 'fg', 1.6)
fig('kv', 156, 'KV 写入之后，另一个节点要过一段时间才读到新值', b, '同一个键，两个节点。写入之前纽约刚读过一次，手里那份副本要到 60 s 才过期，这段时间读到的是旧值。')

# ———— 家里的电脑：外面进不来，里面出得去 ————
b = node(8, 34, 104, 34, '外面的人', 'fg') + box(236, 8, 232, 144, 'muted', 1.6, 10, '6 5') + text(352, 30, '家里的网络', 'muted', 15, 'middle') + node(300, 82, 156, 38, 'localhost:8080', 'warn', 14.5)
b += rect(228, 8, 12, 144, 'muted', 3) + text(220, 146, '路由器', 'muted', 14, 'end')
b += arrow(114, 51, 200, 51, 'warn') + cross(212, 51) + text(158, 40, '想主动连进来', 'warn', 14, 'middle')
b += node(8, 87, 104, 34, 'Cloudflare', 'accent') + arrow(298, 104, 116, 104, 'accent') + text(170, 126, '由里向外：可以', 'accent', 14, 'middle')
fig('nat', 160, '路由器挡住外面主动进来的连接，但不挡里面主动出去的连接', b, '粗竖条是家里的路由器。外面主动进来的连接找不到该交给谁（橙色叉）；家里主动连出去没有问题（蓝色箭头）。')

# ———— Tunnel + Access ————
XS = (66, 246, 418); b = ''
for x, s, col in zip(XS, ('你，在外面', 'Cloudflare', '家里的电脑'), ('fg', 'accent', 'warn')): b += node(x - 54, 6, 108, 32, s, col, 14.5) + line(x, 38, x, 338, 'line', 1.5, '4 4')
b += msg(76, 2, 1, '① cloudflared 连出去', 'warn') + f'<rect x="{XS[1]+4}" y="84" width="{XS[2]-XS[1]-8}" height="218" {C("accent")} opacity=".10"/>' + text((XS[1] + XS[2]) / 2, 108, '隧道一直开着', 'accent', 14, 'middle')
b += msg(130, 0, 1, '② 打开后台网址', 'fg') + msg(174, 1, 0, '③ 先证明你是谁', 'accent') + msg(218, 0, 1, '④ 邮箱验证码', 'fg')
b += msg(256, 1, 2, '⑤ 对了，送进去', 'accent') + msg(294, 2, 1, '⑥ 后台页面', 'warn') + msg(326, 1, 0, '⑦ 转给你', 'accent')
fig('tunnel', 344, 'Tunnel 加 Access 的七步', b, '第 ① 步最先发生，而且是由家里连出去的。身份检查（③④）在 Cloudflare 那里做完，没通过的人走不到右边。')

# ———— 选型 ————
b = ''
QS = [('只给自己人用？', '是', 'Tunnel + Access'), ('已经有自己的服务器？', '有', '橙色云 + 缓存 + WAF'), ('要跑代码、存数据？', '不要', 'Workers 静态资源 / Pages')]
for i, (q, yes, ans) in enumerate(QS):
    y = 8 + i * 72
    b += node(8, y, 186, 40, q, 'fg') + arrow(196, y + 20, 268, y + 20, 'accent') + text(230, y + 12, yes, 'accent', 14.5, 'middle')
    b += node(270, y, 202, 40, ans, 'accent') + arrow(101, y + 42, 101, y + 70, 'fg') + text(112, y + 62, '不是' if i == 0 else ('没有' if i == 1 else '要'), 'muted', 14.5)
b += node(8, 224, 464, 40, 'Workers + 按数据类型选存储：D1 / R2 / KV / DO', 'accent')
fig('pick', 272, '从三个问题选出该用哪一类', b, '从左上角开始往下问，答案在右边就停下。')

# ———— 输出 ————
toy = {'dist': dict(vo=D_VO, ve=D_VE, eo=D_EO, ed=D_ED, ld=D_LD), 'rtt': dict(vo=VO, ve=VE, eo=EO, ed=ED, ld=LD),
       'total': dict(s0=T0, s2=T2, s3=T3, s4=T4, s6=T6, la=TL), 'reqday': REQDAY, 'egressGB': {f'{s}x{t}': v for (s, t), v in EG.items()},
       'costUSD': {f'{s}x{t}': round(v, 2) for (s, t), v in COST.items()}, 'workersUSD': round(W_COST, 2), 'pass': len(PASS), 'batches': BATCH, 'checked': '2026-12-28'}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
order = re.findall(r'\{\{fig:([a-z0-9]+)\}\}', src)
assert len(order) == len(set(order)) and set(order) == set(FIGS), (set(FIGS) ^ set(order))
num = {k: i + 1 for i, k in enumerate(order)}
for k, (h, label, body, cap) in FIGS.items():
    src = src.replace('{{fig:' + k + '}}', f'<figure class="fig">\n<svg viewBox="0 0 480 {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>图 {num[k]}　{cap}</figcaption>\n</figure>')
    src = src.replace('{{ref:' + k + '}}', f'图 {num[k]}')
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', str(v))
comma = lambda m: re.sub(r'(?<=\d),(?=\d{3})', '{,}', m.group(0))        # 公式里的千分位逗号不要多出空格
src = re.sub(r'\$\$.+?\$\$', comma, src, flags=re.S)
src = re.sub(r'(?<![\\$])\$(?!\$)[^$\n]+?(?<!\\)\$(?!\$)', comma, src)
left = re.findall(r'\{\{[^}]*\}\}', src)
assert not left, left
(ROOT / 'src/content/blog/cloudflare-basics.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False)); print(len(order), '张图')
