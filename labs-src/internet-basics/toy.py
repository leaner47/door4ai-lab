"""网络一讲的贯穿算例：在上海的一台电脑上，打开放在洛杉矶一台服务器上的 https://blog.example.com 。
文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/internet-basics/toy.py
  → 生成 src/content/blog/internet-basics.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/internet-basics/toy.json，并填进实验页 public/labs/internet-basics/index.html 的 /*TOY*/…/*END*/
真实计算的部分：两城大圆距离、光纤里的光速、每条线路的延迟、最短路径、切包、来回趟数。
示意取值（正文里都写明）：绕远系数 1.5、网页 12,000 B、服务器处理 40 ms、解析器 / 根 / .com 的往返 10 / 20 / 30 ms、家到机房 1 ms。
"""
import math, json, pathlib, re, heapq
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 角色与地址（RFC 2606 / RFC 5737 / RFC 1918 留给举例和内网的） ————
HOST = 'blog.example.com'
PC, PC_PORT = '192.168.1.10', 52001
PUB, PUB_PORT = '203.0.113.7', 40001
RESOLVER = '203.0.113.53'
AUTH = '198.51.100.53'
SRV = '198.51.100.25'

# ———— 距离与延迟 ————
C_VAC = 299792.458           # km/s
N_FIBER = 1.4682             # Corning SMF-28 Ultra，1550 nm 的有效群折射率
FIBER = round(C_VAC / N_FIBER / 1000)   # km/ms
assert FIBER == 204
F = 1.5                      # 绕远系数（示意）
GEO = {'合肥': [31.82, 117.23], '南京': [32.06, 118.80], '上海': [31.23, 121.47], '北京': [39.90, 116.40], '广州': [23.13, 113.26], '香港': [22.32, 114.17],
       '东京': [35.68, 139.69], '新加坡': [1.35, 103.82], '洛杉矶': [34.05, -118.24]}
def hav(a, b):
    (la1, lo1), (la2, lo2) = GEO[a], GEO[b]; r = math.pi / 180; R = 6371
    h = math.sin((la2-la1)*r/2)**2 + math.cos(la1*r)*math.cos(la2*r)*math.sin((lo2-lo1)*r/2)**2
    return 2 * R * math.asin(math.sqrt(h))
def r1(v): return math.floor(v * 10 + 0.5) / 10
D_LA = round(hav('上海', '洛杉矶'))                  # km
ONE = D_LA / FIBER                                   # 单程，直线
ONE_F = D_LA * F / FIBER                             # 单程，按实际线路
RTT_SRV = round(2 * ONE_F)                           # 上海 ↔ 洛杉矶
MEASURED = 167                                       # wondernetwork.com 上海 → 洛杉矶 ping 平均值，2026-12-28 查

# ———— 路由网络（和实验 04 同一张图） ————
HOME_MS = 1.0
EDGES = [('家', '上海'), ('合肥', '南京'), ('南京', '上海'), ('南京', '北京'), ('上海', '广州'), ('北京', '广州'), ('北京', '东京'), ('上海', '东京'),
         ('广州', '香港'), ('香港', '东京'), ('香港', '新加坡'), ('东京', '洛杉矶'), ('上海', '洛杉矶'), ('新加坡', '洛杉矶')]
W = {e: (HOME_MS if e[0] == '家' else max(.3, r1(hav(*e) * F / FIBER))) for e in EDGES}
def path(src, dst, cut=()):
    adj = {}
    for (a, b), w in W.items():
        if (a, b) in cut: continue
        adj.setdefault(a, []).append((b, w)); adj.setdefault(b, []).append((a, w))
    q, seen = [(0, src, [src])], set()
    while q:
        d, u, p = heapq.heappop(q)
        if u in seen: continue
        seen.add(u)
        if u == dst: return d, p
        for v, w in adj.get(u, []):
            if v not in seen: heapq.heappush(q, (d + w, v, p + [v]))
    return None, None
ew = lambda a, b: W.get((a, b), W.get((b, a)))
P0D, P0 = path('家', '洛杉矶'); assert P0 == ['家', '上海', '洛杉矶']
CUT1 = [('上海', '洛杉矶')]; P1D, P1 = path('家', '洛杉矶', CUT1); assert P1 == ['家', '上海', '东京', '洛杉矶']
CUT2 = CUT1 + [('东京', '洛杉矶')]; P2D, P2 = path('家', '洛杉矶', CUT2); assert P2 == ['家', '上海', '广州', '香港', '新加坡', '洛杉矶'], P2
RTT = round(2 * P0D)                                 # 你家 ↔ 洛杉矶，后面握手都用它
assert RTT == 155 and RTT_SRV == 153

# ———— DNS ————
DNS = [('res', 10), ('root', 20), ('com', 30), ('auth', RTT_SRV)]
DNS_T = sum(v for _, v in DNS)
DNS_EXP = 10 + RTT_SRV
DNS_CDN = 10 + 20 + 30 + 15
TTL = 300

# ———— 切包 ————
MTU, IPH, TCPH = 1500, 20, 20
MSS = MTU - IPH - TCPH
PAGE, PAGE2, PAGE3 = 12000, 100000, 300000
def npk(b): return math.ceil(b / MSS)
def trips(n, iw=10):
    out, w = [], iw
    while n > 0: k = min(n, w); out.append(k); n -= k; w *= 2
    return out
NP, NP2, NP3 = npk(PAGE), npk(PAGE2), npk(PAGE3)
T2, T3 = trips(NP2), trips(NP3)
assert len(trips(NP)) == 1

# ———— 握手与总账 ————
SRV_MS = 40; CDN_RTT, CDN_MS = 20, 5
CONN = {k: n * RTT + SRV_MS for k, n in (('tls12', 4), ('tls13', 3), ('h3', 2))}
TOTAL = DNS_T + CONN['tls13']
CDN_TOTAL = DNS_CDN + 3 * CDN_RTT + CDN_MS

# ———— DNS 污染（查询从上海经广州出境，假设 8.8.8.8 落在香港节点；境外 DNS 处理 1 ms） ————
DEX, pe = path('家', '广州'); DHK, ph = path('家', '香港'); assert ph == ['家', '上海', '广州', '香港']
DEX, DHK = r1(DEX), r1(DHK); PROC = 1.0
T_FAKE = 2 * DEX; T_REAL = 2 * DHK + PROC
RES1 = 5.0; RES_EX = ew('上海', '广州')              # 国内解析器：单程 5 ms；它到出口
T_FAKE_RES = 2 * RES1 + 2 * RES_EX

# ———— 文中数字 ————
f1 = lambda v: f'{v:.1f}'
tex = lambda v: f'{v:,}'.replace(',', '{,}')
octs = [int(x) for x in SRV.split('.')]
def bits(v): return format(v, '08b')
def parts(v): return [1 << (7 - i) for i, b in enumerate(bits(v)) if b == '1']
N = {
    'dla': f'{D_LA:,}', 'dla_t': tex(D_LA), 'one': f1(ONE), 'rttmin': f1(2 * r1(ONE)), 'dlaf_t': f'{D_LA * F:,.1f}'.replace(',', '{,}'),
    'onef': f1(ONE_F), 'rttf': f1(2 * r1(ONE_F)), 'rttsrv': str(RTT_SRV), 'measured': str(MEASURED), 'mfac': f'{MEASURED / (2 * ONE):.2f}',
    'vglass': f'{C_VAC / N_FIBER:,.0f}', 'vglass_t': tex(round(C_VAC / N_FIBER)),
    'dbj': f'{hav("北京", "上海"):,.0f}', 'dbj_t': tex(round(hav('北京', '上海'))), 'bjone': f1(round(hav('北京', '上海')) * F / FIBER), 'bjrtt': f1(2 * r1(round(hav('北京', '上海')) * F / FIBER)),
    'homems': f1(HOME_MS), 'p0one': f1(P0D), 'p0rtt': f1(2 * P0D), 'rtt': str(RTT),
    'p1one': f1(P1D), 'p1rtt': f1(2 * P1D), 'p2one': f1(P2D), 'p2rtt': f1(2 * P2D), 'p1more': f1(2 * P1D - 2 * P0D), 'p2more': f'{2 * P2D - 2 * P0D:.0f}',
    'w_sh_la': f1(ew('上海', '洛杉矶')), 'w_sh_tk': f1(ew('上海', '东京')), 'w_tk_la': f1(ew('东京', '洛杉矶')), 'w_sh_gz': f1(ew('上海', '广州')),
    'w_gz_hk': f1(ew('广州', '香港')), 'w_hk_sg': f1(ew('香港', '新加坡')), 'w_sg_la': f1(ew('新加坡', '洛杉矶')),
    'via_tk': f'{round(hav("上海", "东京") + hav("东京", "洛杉矶")):,}', 'via_tk_more': f'{round(hav("上海", "东京") + hav("东京", "洛杉矶")) - D_LA}',
    'dnst': str(DNS_T), 'dnsexp': str(DNS_EXP), 'dnscdn': str(DNS_CDN),
    'page_t': tex(PAGE), 'np': str(NP), 'npraw': f'{PAGE / MSS:.2f}', 'full': str(PAGE // MSS), 'fullb': f'{PAGE // MSS * MSS:,}', 'fullb_t': tex(PAGE // MSS * MSS), 'rest': str(PAGE % MSS), 'restb': str(PAGE % MSS + IPH + TCPH),
    'np2': str(NP2), 'np2raw': f'{PAGE2 / MSS:.1f}', 'np3': str(NP3), 'np3raw': f'{PAGE3 / MSS:.1f}', 'nt2': str(len(T2)), 'nt3': str(len(T3)), 't2last': str(T2[-1]), 't3last': str(T3[-1]),
    'p2extra': str((len(T2) - 1) * RTT), 'p2total': f'{TOTAL + (len(T2) - 1) * RTT:,}', 'p2total_t': tex(TOTAL + (len(T2) - 1) * RTT), 'p3extra': str((len(T3) - 1) * RTT), 'p3total': f'{TOTAL + (len(T3) - 1) * RTT:,}',
    'c12': str(CONN['tls12']), 'c13': str(CONN['tls13']), 'ch3': str(CONN['h3']), 'c13rtt': str(3 * RTT), 'c12rtt': str(4 * RTT), 'h3rtt': str(2 * RTT),
    'srvms': str(SRV_MS), 'shrtt': f1(2 * HOME_MS), 'total': str(TOTAL), 'cdn': str(CDN_TOTAL), 'cdnx': f1(TOTAL / CDN_TOTAL), 'cdnnear': str(3 * CDN_RTT + SRV_MS),
    'far': str(RTT_SRV + 3 * RTT), 'farpc': f'{(RTT_SRV + 3 * RTT) / TOTAL * 100:.0f}',
    'dex': f1(DEX), 'dhk': f1(DHK), 'tfake': f1(T_FAKE), 'treal': f1(T_REAL), 'tgap': f1(T_REAL - T_FAKE), 'dexhk': f1(r1(DHK - DEX)),
    'tfakeres': f1(T_FAKE_RES), 'treala': f1(2 * P0D + PROC), 'gapla': f1(2 * P0D + PROC - 2 * HOME_MS),
    'ip32': tex(sum(o << (24 - 8 * i) for i, o in enumerate(octs))), 'pow32_t': tex(2 ** 32), 'pow32': f'{2**32:,}', 'perhead': f'{2**32 / 6e9:.2f}',
}

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None, halo=False):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    st = f'fill:var(--{col})' + (';paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round' if halo else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} style="{st}">{esc(s)}</text>'
def along(x1, y1, x2, y2, s, col, size=14, off=7, frac=.5):   # 沿着斜线写字，写在线的上方
    if x2 < x1: x1, y1, x2, y2 = x2, y2, x1, y1; frac = 1 - frac
    a = math.atan2(y2 - y1, x2 - x1); mx, my = x1 + (x2 - x1) * frac + off * math.sin(a), y1 + (y2 - y1) * frac - off * math.cos(a)
    return f'<text transform="translate({mx:.1f} {my:.1f}) rotate({math.degrees(a):.1f})" font-size="{size}" text-anchor="middle" style="fill:var(--{col})">{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=4): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None, fill='none'):
    fl = 'none' if fill == 'none' else f'var(--{fill[:-5]});fill-opacity:.15'      # 浅底 = 同色 15% 不透明度，深浅两色通用
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:{fl};stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')

figs = {}
# 图 1：全景
b = ''; Y = 118
ST = [('你的电脑', 44, 78, PC, 'accent'), ('家用路由器', 142, 88, PUB, 'fg'), ('上海', 226, 50, '', 'fg'), ('洛杉矶', 352, 60, '', 'fg'), ('服务器', 438, 62, SRV, 'ok')]
for i in range(4):
    x1 = ST[i][1] + ST[i][2] / 2; x2 = ST[i+1][1] - ST[i+1][2] / 2
    if i == 2:
        n = 60; pts = ' '.join(f'{x1 + (x2-x1)*k/n:.1f},{Y + 5*math.sin(k/n*math.pi*6):.1f}' for k in range(n+1))
        b += f'<polyline points="{pts}" {S_("accent", 2.4)}/>'
    else: b += line(x1, Y, x2, Y, 'accent', 2.4)
for nm, x, w, ip, col in ST:
    b += box(x - w/2, Y - 18, w, 36, col, 1.8) + text(x, Y + 6, nm, col, 15, 'middle', weight=600)
    if ip: b += text(min(x, 480 - 44), Y + 40, ip, 'muted', 14, 'middle')
b += text(289, Y - 14, '海底光缆', 'muted', 14, 'middle')
b += text(289, Y + 26, f'{D_LA:,} km', 'muted', 14, 'middle')
b += box(166, 12, 120, 34, 'ok', 1.8) + text(226, 34, 'DNS 解析器', 'ok', 15, 'middle', weight=600) + text(294, 34, RESOLVER, 'muted', 14)
b += line(226, 46, 226, Y - 18, 'ok', 2, '4 4')
b += text(150, 34, '① 问地址', 'fg', 15, 'end') + text(142, Y - 32, '② 换地址', 'fg', 15, 'middle') + text(352, Y - 36, '③ 一站一站转发', 'fg', 15, 'middle')
yb = Y + 72
b += arrow(14, yb, 466, yb, 'accent', 2) + arrow(466, yb + 8, 14, yb + 8, 'ok', 2)
b += text(240, yb + 30, '④ 握手　⑤ 请求网页，网页回来', 'fg', 15, 'middle')
figs['fig1'] = fig(480, yb + 40, '一次访问经过的设备：电脑、路由器、上海、海底光缆、洛杉矶、服务器', b,
                   '图 1　一次访问要经过的地方和要做的五件事。上面是设备，下面的灰字是它们的地址。')

# 图 2：切包
b = text(8, 20, f'网页 {PAGE:,} B', 'fg', 15, weight=600)
x0, Wd = 8, 464; sc = Wd / PAGE; x = x0
for i in range(NP):
    n = min(MSS, PAGE - i * MSS); w = n * sc
    b += box(x + 1, 32, w - 2, 32, 'accent', 2.2 if i == 0 else 1.4, 3, fill='accent-soft' if i == 0 else 'none')
    if w > 20: b += text(x + w/2, 53, str(i + 1), 'accent', 14, 'middle')
    x += w
b += text(x0 + Wd - 5, 84, f'第 {NP} 块只有 {PAGE % MSS} B', 'muted', 14, 'end')
b += line(9, 66, 8, 112, 'line', 1.5, '3 4') + line(8 + MSS * sc, 66, 472, 112, 'line', 1.5, '3 4')
cells = [('IP 头', IPH, 84, 'fg'), ('TCP 头', TCPH, 84, 'fg'), ('网页的第 1 块', MSS, 296, 'accent')]
x = 8
for nm, n, w, col in cells:
    b += box(x, 114, w, 52, col, 2, 4, fill='accent-soft' if col == 'accent' else 'none')
    b += text(x + w/2, 137, nm, col, 15, 'middle', weight=600) + text(x + w/2, 157, f'{n:,} B', 'muted', 14, 'middle'); x += w
b += text(8, 190, '写着从哪来、到哪去', 'muted', 14) + text(472, 190, f'一个包共 {MTU:,} B', 'fg', 15, 'end')
figs['fig2'] = fig(480, 200, '一个 12000 字节的网页切成 9 个包，每个包前面有 IP 头和 TCP 头', b,
                   f'图 2　上：{PAGE:,} B 的网页切成 {NP} 块。下：第 1 块放大，前面贴上 40 B 的「运单」，合起来是一个包（下面一排没有按比例画）。')

# 图 3：32 位怎么写成四段
b = ''; cw = 13.2; gap = 14
for k, o in enumerate(octs):
    x = 8 + k * (8 * cw + gap)
    hot = k == 0
    b += text(x + 4 * cw, 24, str(o), 'accent' if hot else 'fg', 20, 'middle', weight=600)
    if k < 3: b += text(x + 8 * cw + gap / 2, 24, '.', 'muted', 20, 'middle')
    for j, c in enumerate(bits(o)):
        on = c == '1'
        b += box(x + j * cw, 36, cw, 24, 'accent' if hot else 'line', 1.2, 0, fill='accent-soft' if (on and hot) else 'none')
        b += text(x + (j + .5) * cw, 53, c, ('accent' if hot else 'fg') if on else 'muted', 14, 'middle')
b += line(8, 62, 8, 96, 'line', 1.5, '3 4') + line(8 + 8 * cw, 62, 472, 96, 'line', 1.5, '3 4')
cw2 = 464 / 8
for j, c in enumerate(bits(octs[0])):
    x = 8 + j * cw2; on = c == '1'; v = 1 << (7 - j)
    b += text(x + cw2/2, 114, str(v), 'accent' if on else 'muted', 15, 'middle', weight=600 if on else None)
    b += box(x, 122, cw2, 34, 'accent' if on else 'line', 2 if on else 1.2, 0, fill='accent-soft' if on else 'none') + text(x + cw2/2, 145, c, 'accent' if on else 'muted', 18, 'middle')
b += text(240, 182, ' + '.join(map(str, parts(octs[0]))) + f' = {octs[0]}', 'accent', 17, 'middle', weight=600)
figs['fig3'] = fig(480, 194, '198.51.100.25 的 32 个二进制位，和第一段 198 的算法', b,
                   f'图 3　上：{SRV} 的 32 个位，每 8 位一段。下：把第一段放大，每个位置代表一个数，是 1 的位置才加上。')

# 图 4：端口
b = box(8, 8, 186, 150, 'accent', 1.8) + text(101, 32, '你的电脑', 'accent', 16, 'middle', weight=600) + text(101, 52, PC, 'muted', 14, 'middle')
b += box(286, 8, 186, 150, 'ok', 1.8) + text(379, 32, '服务器', 'ok', 16, 'middle', weight=600) + text(379, 52, SRV, 'muted', 14, 'middle')
L_ = [('浏览器', PC_PORT, True), ('邮件程序', 52002, False)]; R_ = [('网页服务', 443, True), ('远程登录', 22, False)]
for i, (nm, p, on) in enumerate(L_):
    y = 66 + i * 44; b += box(20, y, 162, 34, 'accent' if on else 'line', 2 if on else 1.3, 5, fill='accent-soft' if on else 'none')
    b += text(30, y + 22, nm, 'fg' if on else 'muted', 15) + text(172, y + 22, str(p), 'accent' if on else 'muted', 15, 'end', weight=600 if on else None)
for i, (nm, p, on) in enumerate(R_):
    y = 66 + i * 44; b += box(298, y, 162, 34, 'ok' if on else 'line', 2 if on else 1.3, 5, fill='ok-soft' if on else 'none')
    b += text(308, y + 22, str(p), 'ok' if on else 'muted', 15, weight=600 if on else None) + text(450, y + 22, nm, 'fg' if on else 'muted', 15, 'end')
b += arrow(186, 78, 294, 78, 'accent', 2.2) + arrow(294, 90, 186, 90, 'ok', 2.2)
figs['fig4'] = fig(480, 168, '电脑上的浏览器用 52001 端口，连到服务器的 443 端口', b,
                   f'图 4　IP 地址找到机器，端口找到机器上的程序。这次访问是 {PC_PORT} 和 443 这两扇门之间的一问一答。')

# 图 5：距离换成时间
b = ''; x0 = 168; sc = 236 / MEASURED
ROWS = [('单程，走直线', r1(ONE), f'{f1(ONE)} ms', 'line', 'fg'), ('往返，走直线', 2 * r1(ONE), f'{f1(2 * r1(ONE))} ms，下限', 'accent', 'accent'),
        (f'往返，绕远 {F} 倍', 2 * r1(ONE_F), f'{f1(2 * r1(ONE_F))} ms', 'accent', 'accent'), ('往返，实测', MEASURED, f'{MEASURED} ms', 'line', 'fg')]
for i, (nm, v, s, col, tc) in enumerate(ROWS):
    y = 10 + i * 40
    b += text(x0 - 10, y + 19, nm, 'fg', 15, 'end') + rect(x0, y, v * sc, 26, col) + text(x0 + v * sc + 8, y + 19, s, tc if tc != 'fg' else 'muted', 15)
figs['fig5'] = fig(480, 10 + 4 * 40, '上海到洛杉矶的四个时间：单程直线、往返直线、往返绕远、往返实测', b,
                   f'图 5　上海到洛杉矶一趟要多久。前三条是算出来的；最后一条是公开的 ping 测量（2026-12-28 查到的平均值）。')

# 图 6：DNS 逐级查询
LX = {'pc': 46, 'res': 172, 'root': 272, 'com': 362, 'auth': 440}
LN = {'pc': '电脑', 'res': '解析器', 'root': '根', 'com': '.com', 'auth': '权威'}
b = ''; HH = 352
for k, x in LX.items():
    col = {'pc': 'accent', 'res': 'fg'}.get(k, 'ok')
    b += line(x, 40, x, HH - 8, 'line', 1.5, '4 4') + box(x - 32, 8, 64, 30, col, 1.8) + text(x, 28, LN[k], col, 15, 'middle', weight=600)
def ask(y, a, c, s, col, dy=-7, anchor='middle'):
    x1, x2 = LX[a], LX[c]; sg = 1 if x2 > x1 else -1
    return arrow(x1 + 4 * sg, y, x2 - 4 * sg, y, col) + text((x1 + x2) / 2, y + dy, s, col, 14, anchor, halo=True)
b += ask(70, 'pc', 'res', f'{HOST}？', 'accent')
y = 112
for k, ans, ms in (('root', '去问 .com', 20), ('com', f'去问 {AUTH}', 30), ('auth', f'它在 {SRV}，记 {TTL} s', RTT_SRV)):
    b += ask(y, 'res', k, '', 'accent') + ask(y + 28, k, 'res', ans, 'ok')
    b += text(LX['res'] - 12, y + 20, f'{ms} ms', 'fg', 16, 'end', weight=600)
    y += 66
b += ask(y + 12, 'res', 'pc', SRV, 'ok') + text(LX['pc'] + 63, y + 34, '10 ms', 'fg', 16, 'middle', weight=600)
b += text(LX['res'] + 14, y + 34, f'一共 10 + 20 + 30 + {RTT_SRV} = {DNS_T} ms', 'fg', 16, weight=600, halo=True)
figs['fig6'] = fig(480, HH, '电脑问解析器，解析器依次问根、.com、权威服务器', b,
                   '图 6　从上往下读。蓝色是问，绿色是答，左边的数是这一问一答花的时间（10 ms 是电脑和解析器之间的那一趟，包括最上和最下两个箭头）。')

# 图 7：TTL 与缓存
b = ''; x0 = 210; sc = 190 / DNS_T
for i, (nm, v, note) in enumerate((('第一次查', DNS_T, ''), (f'{TTL} s 内再打开', 0, ''), ('过期了，别人刚查过', 10, ''), ('过期了，没人查过', DNS_EXP, ''))):
    y = 10 + i * 40; col = 'accent' if v else 'ok'
    b += text(x0 - 10, y + 19, nm, 'fg', 15, 'end') + rect(x0, y, max(v * sc, 2), 26, col) + text(x0 + max(v * sc, 2) + 8, y + 19, f'{v} ms', col, 15)
figs['fig7'] = fig(480, 10 + 4 * 40, '四种情况下查一次域名要多久', b, '图 7　同一个域名，查四次，花的时间差很多。差别全在「谁还记着答案」。')

# 图 8：NAT 改写
def packet(y, title, src, dst, sc_, dc_, hot):
    s = text(8, y + 14, title, 'fg', 15, weight=600)
    for i, (lab, v, col) in enumerate((('发件人', src, sc_), ('收件人', dst, dc_))):
        x = 8 + i * 234; h = hot == i
        s += box(x, y + 22, 230, 34, col if h else 'line', 2.4 if h else 1.4, 4, fill='warn-soft' if (h and col == 'warn') else ('accent-soft' if h else 'none'))
        s += text(x + 10, y + 44, lab, 'muted', 14) + text(x + 220, y + 44, v, col, 15, 'end', weight=600 if h else None)
    return s
a_pc, a_pub, a_srv = f'{PC}:{PC_PORT}', f'{PUB}:{PUB_PORT}', f'{SRV}:443'
b = packet(4, '① 电脑发出的包，到达家里的路由器', a_pc, a_srv, 'accent', 'ok', -1)
b += packet(76, '② 路由器改写发件人，再发出去', a_pub, a_srv, 'warn', 'ok', 0)
b += box(8, 150, 464, 38, 'warn', 1.6, 6, '5 4') + text(18, 174, 'NAT 表记下', 'muted', 14) + text(462, 174, f'{PUB_PORT}  ↔  {a_pc}', 'warn', 15, 'end', weight=600)
b += packet(200, '③ 服务器的回信，寄到路由器', a_srv, a_pub, 'ok', 'warn', -1)
b += packet(272, '④ 路由器查表，把收件人改回来，转进家里', a_srv, a_pc, 'ok', 'accent', 1)
figs['fig8'] = fig(480, 336, 'NAT 改写前后的发件人与收件人地址', b,
                   '图 8　同一个包的运单，改写前后对照。蓝色是电脑的内网地址，橙色是路由器换上去的公网地址，绿色是服务器，从头到尾没变过。')

# 图 9：逐跳查路由表
RT = [('家用路由器', [('192.168.1.0/24', '家里', 0), ('其他所有地址', '上海', 1)], f'+ {f1(HOME_MS)} ms'),
      ('上海路由器', [('203.0.113.0/24', '本地用户', 0), ('192.0.2.0/24', '东京', 0), ('198.51.100.0/24', '洛杉矶', 1)], f'+ {f1(ew("上海", "洛杉矶"))} ms'),
      ('洛杉矶路由器', [('198.51.100.0/24', '本机房的服务器', 1), ('其他所有地址', '上海', 0)], '几乎不花时间')]
b = text(60, 18, 'TTL 64', 'accent', 15, 'middle', weight=600); y = 26; ttl = 64
for i, (nm, rows, ms) in enumerate(RT):
    h = 12 + 26 * len(rows)
    b += box(8, y, 104, h, 'accent', 1.8, 8) + text(60, y + h/2 + 5, nm, 'accent', 15, 'middle', weight=600)
    b += box(132, y, 340, h, 'line', 1.4, 6)
    for j, (pre, nx, on) in enumerate(rows):
        yy = y + 6 + j * 26
        if on: b += f'<rect x="136" y="{yy}" width="332" height="26" rx="4" style="fill:var(--accent);fill-opacity:.15"/>'
        b += text(146, yy + 18, pre, 'accent' if on else 'muted', 15, weight=600 if on else None) + text(300, yy + 18, f'→ {nx}', 'accent' if on else 'muted', 15, weight=600 if on else None)
    y += h; ttl -= 1
    b += arrow(60, y + 2, 60, y + 40, 'accent', 2.4) + text(74, y + 26, f'TTL {ttl}　{ms}', 'fg', 15)
    y += 44
b += box(8, y, 104, 32, 'ok', 1.8, 8) + text(60, y + 21, '服务器', 'ok', 15, 'middle', weight=600) + text(132, y + 21, SRV, 'ok', 15)
figs['fig9'] = fig(480, y + 40, '家用路由器、上海、洛杉矶三台路由器依次查表转发', b,
                   f'图 9　收件地址 {SRV} 一路没变。每台路由器只查自己的表，蓝底那一行是它选中的一行。')

# 图 10 / 11：断线绕路
MP = {'家': (34, 112), '上海': (130, 112), '东京': (236, 48), '广州': (112, 206), '香港': (206, 218), '新加坡': (300, 232), '洛杉矶': (436, 118)}
LAB = {('上海', '东京'): (170, 70), ('上海', '洛杉矶'): (318, 106), ('东京', '洛杉矶'): (348, 72), ('上海', '广州'): (100, 164), ('广州', '香港'): (160, 232), ('香港', '东京'): (240, 150), ('香港', '新加坡'): (250, 246), ('新加坡', '洛杉矶'): (390, 190), ('家', '上海'): (82, 104)}
def netmap(cut, p):
    s = ''; on = {frozenset(p[i:i+2]) for i in range(len(p) - 1)}
    for (a, c), w in W.items():
        if a not in MP or c not in MP: continue
        (x1, y1), (x2, y2) = MP[a], MP[c]; iscut = (a, c) in cut; hot = frozenset((a, c)) in on
        s += line(x1, y1, x2, y2, 'warn' if iscut else ('accent' if hot else 'line'), 3.4 if hot else 2, '2 5' if iscut else None)
        lx, ly = LAB[(a, c)]
        if iscut: s += text((x1 + x2) / 2, (y1 + y2) / 2 + 6, '✕', 'warn', 18, 'middle', weight=700, halo=True)
        else: s += text(lx, ly, f1(w), 'accent' if hot else 'muted', 14, 'middle', halo=True)
    for n, (x, y) in MP.items():
        col = 'ok' if n == '洛杉矶' else ('accent' if n in p else 'line')
        s += f'<circle cx="{x}" cy="{y}" r="9" style="fill:var(--{"bg" if col == "line" else col});stroke:var(--{"muted" if col == "line" else col});stroke-width:1.6"/>'
        dx, dy, an = {'东京': (0, -16, 'middle'), '洛杉矶': (0, -17, 'middle'), '上海': (12, 25, 'start')}.get(n, (0, 28, 'middle'))
        s += text(x + dx, y + dy, '你家' if n == '家' else n, 'fg' if n in p else 'muted', 15, an)
    return s
figs['fig10'] = fig(480, 268, '上海到洛杉矶的线路断开后，改走东京', netmap(CUT1, P1),
                    f'图 10　线上的数字是单程延迟（ms）。橙色虚线是断掉的线路，蓝色是新的路：绕到东京，往返从 {f1(2*P0D)} ms 变成 {f1(2*P1D)} ms。')
figs['fig11'] = fig(480, 268, '东京到洛杉矶也断开后，改走广州、香港、新加坡', netmap(CUT2, P2),
                    f'图 11　再断一条。蓝色的路绕到了赤道边上，往返 {f1(2*P2D)} ms，网页照样能打开，只是慢。')

# 图 12：握手时间线
xl, xr = 92, 326; y0 = 48; sc = 0.60; half = RTT / 2
Yt = lambda t: y0 + t * sc
TT = 3 * RTT + SRV_MS
b = ''
for x, nm, col in ((xl, '电脑', 'accent'), (xr, '服务器', 'ok')):
    b += line(x, 36, x, Yt(TT) + 10, 'line', 1.5, '4 4') + box(x - 36, 6, 72, 28, col, 1.8) + text(x, 26, nm, col, 15, 'middle', weight=600)
def msg(t, dirn, s, extra=0):
    y1, y2 = Yt(t), Yt(t + half); x1, x2 = (xl, xr) if dirn > 0 else (xr, xl); col = 'accent' if dirn > 0 else 'ok'
    return arrow(x1 + 4 * dirn, y1, x2 - 4 * dirn, y2, col) + along(x1, y1, x2, y2, s, col, frac=.56)
b += msg(0, 1, '听得到吗？（SYN）') + msg(half, -1, '听得到，你呢（SYN-ACK）')
b += msg(RTT, 1, '听得到。我要访问 blog…') + msg(RTT + half, -1, '证书、算钥匙的材料')
b += msg(2 * RTT, 1, '请给我首页（已加密）') + msg(2 * RTT + half + SRV_MS, -1, f'{NP} 个包的网页（已加密）')
b += f'<rect x="{xr-5}" y="{Yt(2*RTT+half):.1f}" width="10" height="{SRV_MS*sc:.1f}" {C("muted")}/>'
for t in (0, RTT, 2 * RTT, TT): b += text(xl - 12, Yt(t) + 5, f'{t} ms', 'muted', 14, 'end')
def brace(t1, t2, l1, l2):
    x = xr + 24; m = (Yt(t1) + Yt(t2)) / 2
    return (f'<path d="M{x-6} {Yt(t1)+3:.1f} h6 V{Yt(t2)-3:.1f} h-6" {S_("muted", 1.5)}/>' + text(x + 10, m - 3, l1, 'fg', 15, weight=600) + text(x + 10, m + 17, l2, 'muted', 14))
b += brace(0, RTT, 'TCP 握手', f'{RTT} ms') + brace(RTT, 2 * RTT, 'TLS 握手', f'{RTT} ms') + brace(2 * RTT, TT, '请求网页', f'{RTT} + {SRV_MS} ms')
figs['fig12'] = fig(480, round(Yt(TT)) + 16, '电脑和服务器之间三次来回：TCP 握手、TLS 握手、请求网页', b,
                    f'图 12　从上往下是时间。每根斜线是一个单程，{f1(half)} ms；三个来回加上服务器的 {SRV_MS} ms，第 {TT} ms 网页到手。')

# 图 13：三种协议
b = ''; x0 = 112; sc = 0.44
for i, (nm, segs, tot) in enumerate((('TLS 1.2', ['TCP', 'TLS', 'TLS', '请求'], CONN['tls12']), ('TLS 1.3', ['TCP', 'TLS', '请求'], CONN['tls13']), ('HTTP/3', ['握手', '请求'], CONN['h3']))):
    y = 10 + i * 46; x = x0
    b += text(x0 - 12, y + 22, nm, 'fg', 16, 'end', weight=600 if i == 1 else None)
    for s_ in segs:
        w = RTT * sc; b += box(x + 1, y, w - 2, 32, 'accent', 1.8, 4, fill='accent-soft') + text(x + w/2, y + 21, s_, 'accent', 15, 'middle'); x += w
    b += rect(x + 1, y, SRV_MS * sc - 2, 32, 'line') ; x += SRV_MS * sc
    b += text(x + 8, y + 22, f'{tot} ms', 'fg', 15)
figs['fig13'] = fig(480, 10 + 3 * 46, '三种协议各要几个来回', b, f'图 13　一个蓝框是一个来回（{RTT} ms），灰块是服务器处理的 {SRV_MS} ms。协议越新，框越少。')

# 图 14：总账（瀑布图）
def waterfall(rows, tmax, x0, w, y0=8, rh=34):
    s = ''; t = 0; sc = w / tmax
    for nm, ms, col in rows:
        s += text(x0 - 10, y0 + 20, nm, 'fg', 15, 'end') + rect(x0 + t * sc, y0 + 3, ms * sc, 24, col, 3)
        end = x0 + (t + ms) * sc
        s += text(end + 6, y0 + 20, f'{ms}', 'muted', 15) if end < x0 + w * .86 else text(x0 + t * sc - 6, y0 + 20, f'{ms}', 'muted', 15, 'end')
        t += ms; y0 += rh
    return s, y0, t
ROW_T = [('问 DNS', DNS_T, 'accent'), ('TCP 握手', RTT, 'accent'), ('TLS 握手', RTT, 'accent'), ('请求与回来', RTT, 'accent'), ('服务器处理', SRV_MS, 'muted')]
b, ye, t = waterfall(ROW_T, TOTAL, 100, 366); assert t == TOTAL
b += line(100, ye + 4, 466, ye + 4, 'line', 1.5) + text(100, ye + 24, '0', 'muted', 14, 'middle') + text(466, ye + 24, f'{TOTAL} ms', 'accent', 16, 'end', weight=600)
figs['fig14'] = fig(480, ye + 34, '五段耗时首尾相接，一共 718 ms', b, f'图 14　从回车到网页到手的总账（单位 ms）。每一段都要等上一段做完才能开始，所以是首尾相接地加。')

# 图 15：大网页的三趟
b = ''; sq = 9.6
for i, n in enumerate(T2):
    y = 10 + i * 42
    b += text(66, y + 19, f'第 {i+1} 趟', 'fg', 15, 'end')
    for k in range(n): b += f'<rect x="{76 + k*sq:.1f}" y="{y+3}" width="{sq-2:.1f}" height="22" rx="1.5" {C("ok")}/>'
    xt = 76 + n * sq + 6
    b += text(xt, y + 19, f'{n} 个', 'ok', 15) if xt < 430 else text(474, y - 4, f'{n} 个', 'ok', 15, 'end')
figs['fig15'] = fig(480, 10 + 3 * 42 - 6, '69 个包分三趟送完：10、20、39', b, f'图 15　{PAGE2:,} B 的网页是 {NP2} 个包，一个绿块一个包。每收到一轮确认，服务器下一趟就敢多发一倍。')

# 图 16：DNS 污染时序
xs = {'pc': 96, 'ex': 290, 'dns': 420}; y0 = 58; sc = 11.2; Yt = lambda t: y0 + t * sc; TM = T_REAL
b = ''
for k, l1, l2, col in (('pc', '你的电脑', '上海', 'accent'), ('ex', '国际出口', '防火长城在旁听', 'warn'), ('dns', '8.8.8.8', '假设在香港', 'ok')):
    x = xs[k]; b += line(x, 46, x, Yt(TM) + 12, 'line', 1.5, '4 4') + text(x, 18, l1, col, 15, 'middle', weight=600) + text(x, 38, l2, 'muted', 13, 'middle')
def ev(a, c, t1, t2, col, s='', off=7, dash=None, frac=.5):
    x1, x2 = xs[a], xs[c]; r = arrow(x1, Yt(t1), x2, Yt(t2), col, 2.4, dash)
    return r + (along(x1, Yt(t1), x2, Yt(t2), s, col, 15, off, frac) if s else '')
b += ev('pc', 'ex', 0, DEX, 'accent', 'www.google.com？') + ev('ex', 'dns', DEX, DHK, 'accent')
b += ev('ex', 'pc', DEX, T_FAKE, 'warn', '伪造的回复')
tb = DHK + PROC; te = tb + (DHK - DEX)
b += line(xs['dns'], Yt(tb), xs['ex'], Yt(te), 'ok', 2.4) + ev('ex', 'pc', te, T_REAL, 'ok', '真的回复', off=-18)
b += text(xs['pc'] - 10, Yt(0) + 5, '0 ms', 'muted', 14, 'end') + text(xs['pc'] - 10, Yt(T_FAKE) + 2, f'{f1(T_FAKE)} ms', 'warn', 14, 'end', weight=600) + text(xs['pc'] - 10, Yt(T_REAL) + 9, f'{f1(T_REAL)} ms', 'ok', 14, 'end')
b += text(xs['ex'] + 12, Yt(DEX) - 14, f'{f1(DEX)} ms', 'muted', 14) + text(xs['dns'] + 8, Yt(DHK) - 6, f'{f1(DHK)} ms', 'muted', 14)
b += text(xs['ex'] + 9, Yt(T_FAKE) - 14, '假的先到，被收下', 'warn', 14, weight=600) + text(xs['ex'] + 9, Yt(T_FAKE) + 10, '真的晚到，被丢弃', 'ok', 14)
figs['fig16'] = fig(480, round(Yt(TM)) + 22, '查询在国际出口被看到，伪造的回复比真回复先到', b,
                    f'图 16　从上往下是时间。橙线从半路就折返，所以在第 {f1(T_FAKE)} ms 先到；绿线多走了出口到香港的来回，第 {f1(T_REAL)} ms 才到。')

# 图 17：出口设备看到什么
def env(y, title, port, body, readable):
    s = text(8, y + 14, title, 'fg', 15, weight=600)
    s += box(8, y + 22, 178, 40, 'line', 1.4, 4) + text(18, y + 47, '收件人', 'muted', 14) + text(176, y + 47, f'8.8.8.8:{port}', 'fg', 15, 'end')
    col = 'warn' if readable else 'ok'
    s += box(190, y + 22, 282, 40, col, 2.2, 4, fill=f'{col}-soft')
    s += text(331, y + 47, body, col, 15, 'middle', weight=600)
    return s
b = env(4, '普通 DNS：内容是明文', 53, 'www.google.com 的地址？', True)
b += env(84, '加密 DNS：只有解析器能解开', 443, 'a7 3f 0c 91 5e d2 88 1b 6d …', False)
figs['fig17'] = fig(480, 154, '出口设备看到的普通 DNS 查询和加密 DNS 查询', b,
                    '图 17　同一个问题，出口设备看到的两个样子。收件地址总是看得见的，看不看得见问的是什么，取决于有没有加密。')

# ———— 输出 ————
toy = {'fiber': FIBER, 'f': F, 'geo': GEO, 'edges': EDGES, 'homeMs': HOME_MS, 'host': HOST, 'pc': PC, 'pcPort': PC_PORT, 'pub': PUB, 'pubPort': PUB_PORT,
       'resolver': RESOLVER, 'auth': AUTH, 'srv': SRV, 'ttl': TTL, 'dns': dict(DNS), 'dnsCdn': {'res': 10, 'root': 20, 'com': 30, 'auth': 15},
       'dnsT': DNS_T, 'dnsCdnT': DNS_CDN, 'rtt': RTT, 'srvMs': SRV_MS, 'cdnRtt': CDN_RTT, 'cdnMs': CDN_MS, 'page': PAGE, 'mss': MSS, 'iw': 10, 'res1': RES1, 'proc': PROC,
       'expect': {'total': TOTAL, 'cdn': CDN_TOTAL, 'p0': f1(2*P0D), 'p1': f1(2*P1D), 'p2': f1(2*P2D), 'fake': f1(T_FAKE), 'real': f1(T_REAL), 'fakeRes': f1(T_FAKE_RES)}}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
LAB_F = ROOT / 'public/labs/internet-basics/index.html'
lab = LAB_F.read_text(encoding='utf-8')
if '/*TOY*/' in lab:
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
    LAB_F.write_text(lab, encoding='utf-8')
else: print('警告：实验页里没有 /*TOY*/ 标记')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), (set(figs) - used, used - set(figs))
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
# 数字和单位之间用不换行空格，避免「40」和「ms」被拆到两行（代码、公式、图里不动）
SKIP = r'(^---\n.*?\n---\n|```.*?```|\$\$.*?\$\$|\$[^$\n]*\$|`[^`\n]*`|<svg.*?</svg>|<[^>]+>)'
src = re.sub(r'\$ (ms|km|B)(?![A-Za-z])', '$\u00a0\\1', src)
src = ''.join(p if i % 2 else re.sub(r'(\d) (ms|km|B|s|亿)(?![A-Za-z])', '\\1\u00a0\\2', p) for i, p in enumerate(re.split(SKIP, src, flags=re.S)))
left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/internet-basics.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False))
print('T2', T2, 'T3', T3, 'P1', P1, 'P2', P2, {f'{a}-{c}': w for (a, c), w in W.items()})
