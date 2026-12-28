"""硬件入门一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/computer-anatomy/toy.py
  → 生成 src/content/blog/computer-anatomy.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/computer-anatomy/toy.json（build.mjs 读它，实验页用同一组规格）
规格出处（2026-12-28 查）：
  RTX 4090：NVIDIA Ada GPU Architecture 白皮书（16384 个 CUDA 核心、2520 MHz、24 GB、384 bit × 21 Gbps = 1008 GB/s、L2 73728 KB、82.6 TFLOPS）
  Ryzen 7 9700X：AMD 产品页（8 核、最高 5.5 GHz、双通道 DDR5-5600）；Zen 5 每拍 2 条 512 bit 乘加、延迟 4 拍：uops.info
  GPU 单次乘加延迟 4 拍：NVIDIA Volta 白皮书（Ada 官方没有单独公布，按同样的 4 拍算）
  M4 Max：Apple 新闻稿（128 GB、546 GB/s）；990 PRO：Samsung 数据表（7450 MB/s）；RTX 5090：RTX Blackwell 白皮书（32 GB、1792 GB/s）
  DGX H100：NVIDIA DGX H100 用户指南（8 × 80 GB、2 TB 内存）；H100 显存带宽 3.35 TB/s：NVIDIA H100 产品页
"""
import math, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 模型 ————
PARAMS = 8e9; BYTES = 2; S = PARAMS * BYTES / 1e9                      # 80 亿个参数 × 2 字节 = 16 GB
SIZES = {'a': (80, 16), 'b': (120, 24), 'c': (150, 30), 'd': (200, 40), 'e': (700, 140)}   # 亿个参数 → GB
for n, gb in SIZES.values(): assert n * 1e8 * BYTES / 1e9 == gb

# ———— 芯片 ————
CPU = dict(cores=8, lanes=32, ghz=5.5, lat=4)
GPU = dict(cores=16384, lanes=1, ghz=2.52, lat=4, cacheMB=72)
def rate(c): return c['cores'] * c['lanes'] * c['ghz'] * 1e9           # 每秒多少次乘加（全部核心一起上）
R_CPU, R_GPU = rate(CPU), rate(GPU)
T_CPU, T_GPU = PARAMS / R_CPU, PARAMS / R_GPU                          # 并行：80 亿次互不相干的乘加，s
Q_CPU, Q_GPU = (PARAMS * c['lat'] / (c['ghz'] * 1e9) for c in (CPU, GPU))   # 接力：每次都要等上一次，s

# ———— 存放的地方：容量 GB、带宽 GB/s ————
VRAM = dict(gb=24, wires=384, gbit=21); VRAM['bw'] = VRAM['wires'] * VRAM['gbit'] / 8
RAM = dict(gb=64, wires=128, gbit=5.6); RAM['bw'] = RAM['wires'] * RAM['gbit'] / 8
MAC = dict(gb=128, bw=546)
SSD = dict(gb=2000, bw=7.45)
PCIE = 16 * 16 * 128 / 130 / 8
R5090 = dict(gb=32, bw=1792)
SRV = dict(n=8, gb=80, bw=3350)
assert VRAM['bw'] == 1008 and abs(RAM['bw'] - 89.6) < 1e-9
def pc(s):
    v = min(s, VRAM['gb']); r = min(max(s - VRAM['gb'], 0), RAM['gb']); d = max(s - VRAM['gb'] - RAM['gb'], 0)
    tv, tr, td = v / VRAM['bw'] * 1e3, r / RAM['bw'] * 1e3, d / SSD['bw'] * 1e3
    return dict(v=v, r=r, d=d, tv=tv, tr=tr, td=td, t=tv + tr + td, tps=1e3 / (tv + tr + td))
def mac(s):
    m = min(s, MAC['gb']); d = max(s - MAC['gb'], 0); t = m / MAC['bw'] * 1e3 + d / SSD['bw'] * 1e3
    return dict(m=m, d=d, t=t, tps=1e3 / t)
def ram_only(s): t = s / RAM['bw'] * 1e3; return dict(t=t, tps=1e3 / t)

# ———— Docker：10 个服务（每个 0.2 GB、每台虚拟机的系统 2 GB 都是示意） ————
SVC = dict(n=10, app=0.2, os=2.0)

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def C(v, op=None): return f'style="fill:var(--{v}){";fill-opacity:"+str(op) if op else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, mono=False):
    extra = (f' font-weight="{weight}"' if weight else '')
    st = f'fill:var(--{col})' + (';font-family:var(--mono)' if mono else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} style="{st}">{esc(s)}</text>'
def rect(x, y, w, h, col, r=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" {C(col, op)}/>'
def box(x, y, w, h, col='line', sw=1.5, r=6, op=.12, dash=None):
    f = f'fill:var(--{col});fill-opacity:{op}' if op else 'fill:none'
    d = f';stroke-dasharray:{dash}' if dash else ''
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" style="{f};stroke:var(--{col});stroke-width:{sw}{d}"/>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2):
    ang = math.atan2(y2-y1, x2-x1); L = 9; a = 0.45
    p = [(x2 - L*math.cos(ang+k*a), y2 - L*math.sin(ang+k*a)) for k in (-1, 1)]
    return line(x1, y1, x2 - (L-2)*math.cos(ang), y2 - (L-2)*math.sin(ang), col, w) + \
        f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" {C(col)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
f0 = lambda v: f'{v:.0f}'; f1 = lambda v: f'{v:.1f}'; f2 = lambda v: f'{v:.2f}'
def sp(v):                       # 速度：≥10 取整数位，<10 留一位，<1 留两位
    return f'{v:.0f}' if v >= 10 else f'{v:.1f}' if v >= 1 else f'{v:.2f}'
figs = {}

# 图 1 / 图 13：五个零件与通道
def machine(bw=False):
    b = ''; W1, X1, X2 = 176, 24, 280
    b += box(8, 10, 208, 318, 'line', 1.5, 10, 0, '5 4') + box(264, 10, 208, 204, 'line', 1.5, 10, 0, '5 4')
    b += text(112, 34, '主板', 'muted', 15, 'middle') + text(368, 34, '显卡', 'muted', 15, 'middle')
    sc = 84 / 1008
    def pipe(x1, y1, x2, y2, col, v):
        return line(x1, y1, x2, y2, col, max(v * sc, 1) if bw else 3)
    b += pipe(112, 104, 112, 150, 'accent', RAM['bw']) + pipe(368, 104, 368, 150, 'warn', VRAM['bw'])
    b += pipe(200, 76, 280, 76, 'muted', PCIE) + pipe(112, 206, 112, 264, 'muted', SSD['bw'])
    parts = [(X1, 48, 56, 'accent', 'CPU', '8 个大核心'), (X2, 48, 56, 'warn', 'GPU', '16,384 个小核心'),
             (X1, 150, 56, 'accent', '内存', '64 GB'), (X2, 150, 56, 'warn', '显存', '24 GB'), (X1, 264, 52, 'muted', '硬盘 SSD', '2 TB')]
    for x, y, h, col, t1, t2 in parts:
        b += box(x, y, W1, h, col, 2)
        b += text(x + W1/2, y + 24, t1, col if col != 'muted' else 'fg', 17, 'middle', 600) + text(x + W1/2, y + 44, t2, 'fg', 14, 'middle')
    if bw:
        b += text(122, 132, f'{RAM["bw"]:.1f} GB/s', 'accent', 14) + text(368, 132, '1008 GB/s', 'bg', 14, 'middle', 600)
        b += text(240, 66, f'{PCIE:.1f}', 'muted', 14, 'middle') + text(240, 96, 'GB/s', 'muted', 14, 'middle') + text(122, 240, f'{SSD["bw"]:.2f} GB/s', 'muted', 14)
    else:
        b += text(240, 66, 'PCIe', 'muted', 14, 'middle')
    return b
figs['fig1'] = fig(480, 338, '一台带独立显卡的台式机里的五个零件和它们之间的通道', machine(),
    '图 1　蓝色是 CPU 和它的内存，橙色是 GPU 和它的显存，灰色是硬盘。线是搬数据的通道，这张图先不管粗细。')

# 图 2：四次乘加
xs, ws = [2, 1, 3, 4], [0.5, -1, 2, 0.25]
num = lambda v: (f'{v:g}').replace('-', '−')
b = text(66, 41, '输入', 'muted', 15, 'end') + text(66, 91, '× 参数', 'muted', 15, 'end') + text(66, 141, '= 乘积', 'muted', 15, 'end') + text(66, 207, '累计', 'muted', 15, 'end')
acc = 0; SUMS = [0]
for i, (x, w) in enumerate(zip(xs, ws)):
    cx = 124 + i * 96
    b += box(cx - 30, 20, 60, 32, 'line', 1.5) + text(cx, 41.5, num(x), 'fg', 16, 'middle')
    b += box(cx - 30, 70, 60, 32, 'fg', 1.8) + text(cx, 91.5, num(w), 'fg', 16, 'middle', 600)
    b += text(cx, 141, num(x * w), 'fg', 16, 'middle') + arrow(cx, 150, cx, 182, 'muted', 1.6)
    acc += x * w; SUMS.append(acc)
    b += text(cx, 207, num(acc), 'fg', 17 if i < 3 else 19, 'middle', 600)
    if i < 3: b += arrow(cx + 22, 201, cx + 72, 201, 'muted', 1.6)
assert SUMS == [0, 1, 0, 6, 7]
figs['fig2'] = fig(480, 226, '四个参数做四次乘加，累计从 1、0、6 到 7', b,
    '图 2　粗框里是模型的参数。从左往右，每次用掉一个参数：先乘，再加到累计上。4 个参数，4 次乘加。')

# 图 3：从一个开关到 16 GB
bits = [0, 1, 1, 0, 1, 0, 0, 1]
b = ''; cell = 22
def cells(x, y, bs):
    s = ''
    for i, v in enumerate(bs):
        s += f'<rect x="{x+i*cell}" y="{y}" width="{cell-3}" height="26" rx="3" style="fill:var(--fg);fill-opacity:{.75 if v else .06};stroke:var(--fg);stroke-width:1"/>'
        s += text(x + i*cell + (cell-3)/2, y + 18.5, str(v), 'bg' if v else 'fg', 14, 'middle')
    return s
b += cells(110, 14, bits[:1]) + text(98, 32, '1 位', 'fg', 15, 'end') + text(142, 32, '一个开关，0 或 1', 'muted', 15)
b += cells(110, 62, bits) + text(98, 80, '1 字节', 'fg', 15, 'end') + text(296, 80, '8 位', 'muted', 15)
b += cells(110, 110, bits + bits[::-1]) + text(98, 128, '1 个参数', 'fg', 15, 'end') + text(110, 156, '16 位 = 2 字节', 'muted', 15)
b += text(98, 197, '1 个模型', 'fg', 15, 'end')
for i in range(32): b += rect(110 + i * 11, 178, 9, 28, 'fg', 2, .75)
b += text(110, 228, '80 亿个参数 × 2 字节 = 16 GB', 'fg', 16, weight=600)
figs['fig3'] = fig(480, 242, '从 1 位到 1 字节，到一个参数，到整个模型', b,
    '图 3　从上往下，每一行是下一行的零件。最后一行放不下 80 亿个，只画了 32 小格示意。')

# 图 4 / 图 5：并行与接力（同一把尺：1 拍 = 11 px）
u = 11; x0 = 104
def lane(y, spans, col, h=13):
    s = f'<rect x="{x0}" y="{y}" width="{32*u}" height="{h}" rx="3" style="fill:var(--line);fill-opacity:.35"/>'
    for a, c in spans: s += f'<rect x="{x0+a*u+.8:.1f}" y="{y}" width="{(c-a)*u-1.6:.1f}" height="{h}" rx="2.5" {C(col, .85)}/>'
    return s
def axis(y):
    s = line(x0, y, x0 + 32*u, y, 'line', 1.5)
    for t in (0, 4, 8, 16, 24, 32): s += line(x0+t*u, y, x0+t*u, y+5, 'line', 1.5) + text(x0+t*u, y+20, str(t), 'muted', 13, 'middle')
    return s + text(x0 - 12, y + 20, '拍', 'muted', 14, 'end')
def mark(y1, y2, t, s, col): return line(x0+t*u, y1, x0+t*u, y2, col, 1.8, '4 3') + text(x0+t*u+8, y1+15, s, col, 15, weight=600)
b = text(92, 32, '1 个快手', 'accent', 15, 'end') + lane(20, [(i, i+1) for i in range(16)], 'accent') + mark(36, 58, 16, '16 拍做完', 'accent')
for r in range(8): b += lane(70 + r*17, [(0, 2), (2, 4)], 'warn')
b += text(92, 140, '8 个慢手', 'warn', 15, 'end') + mark(66, 204, 4, '', 'warn') + rect(x0 + 4*u + 4, 128, 76, 26, 'bg', 6) + text(x0 + 4*u + 10, 146, '4 拍做完', 'warn', 15, weight=600) + axis(212)
figs['fig4'] = fig(480, 240, '16 件互不相干的活，1 个快手要 16 拍，8 个慢手只要 4 拍', b,
    '图 4　16 件互不相干的活。每一格是一件活，格子越长做得越慢。橙色的 8 个人同时开工，4 拍就做完了。')
b = text(92, 32, '1 个快手', 'accent', 15, 'end') + lane(20, [(i, i+1) for i in range(16)], 'accent') + mark(36, 58, 16, '16 拍做完', 'accent')
b += lane(70, [(i*2, i*2+2) for i in range(16)], 'warn')
for r in range(1, 8): b += lane(70 + r*17, [], 'warn')
b += text(92, 140, '8 个慢手', 'warn', 15, 'end') + rect(x0 + 100, 128, 172, 28, 'bg', 6) + text(x0 + 186, 147.5, '另外 7 个人没有活可干', 'muted', 15, 'middle') + rect(x0 + 32*u - 82, 87, 84, 24, 'bg', 6) + text(x0 + 32*u, 105, '32 拍做完', 'warn', 15, 'end', 600) + axis(212)
figs['fig5'] = fig(480, 240, '16 件接力的活，1 个快手要 16 拍，8 个慢手要 32 拍', b,
    '图 5　同样 16 件活，改成接力：每件都要等上一件的结果。橙色只有第一行在动，反而最慢。')

# 图 6：搬 vs 算
a16 = pc(16); mx = 330
b = text(8, 24, '从显存搬 16 GB 参数', 'fg', 15) + rect(8, 34, mx, 26, 'warn', 4, .85) + text(8 + mx + 10, 53, f'{a16["t"]:.1f} ms', 'warn', 16, weight=600)
wg = T_GPU*1e3/a16['t']*mx
b += text(8, 94, '做 80 亿次乘加', 'fg', 15) + rect(8, 104, wg, 26, 'warn', 2, .85) + text(8 + wg + 10, 123, f'{T_GPU*1e3:.3f} ms', 'warn', 16, weight=600)
figs['fig6'] = fig(480, 142, '搬参数要 15.9 ms，做乘加只要 0.194 ms', b,
    f'图 6　RTX 4090 写一个 token 的两笔时间，按同一把尺画。下面那根细条就是「算」，大约是「搬」的 {a16["t"]/(T_GPU*1e3):.0f} 分之一。')

# 图 7：带宽从哪来（每根 = 32 根数据线，长度 = 每根每秒传的位数）
sc = 330 / 21; b = text(8, 22, '显存：384 根，每根 21 Gbit/s', 'warn', 15, weight=600)
for i in range(12): b += rect(8, 32 + i*11, 21*sc, 8, 'warn', 2, .85)
b += text(8 + 21*sc + 12, 92, '1008', 'warn', 18, weight=600) + text(8 + 21*sc + 12, 112, 'GB/s', 'warn', 15)
b += text(8, 194, '内存：128 根，每根 5.6 Gbit/s', 'accent', 15, weight=600)
for i in range(4): b += rect(8, 204 + i*11, 5.6*sc, 8, 'accent', 2, .85)
b += text(8 + 5.6*sc + 12, 230, '89.6 GB/s', 'accent', 18, weight=600)
figs['fig7'] = fig(480, 256, '显存有 384 根数据线、每根 21 Gbit/s，内存有 128 根、每根 5.6 Gbit/s', b,
    '图 7　每一条代表 32 根数据线，条越长，每根线每秒传得越多。整片颜色的面积就是带宽：橙色是蓝色的 11.25 倍。')

# 图 9：三个地方各读一遍 16 GB
rows = [('RTX 4090 显存', a16['t'], a16['tps'], 'warn'), ('M4 Max 统一内存', mac(16)['t'], mac(16)['tps'], 'ok'), ('双通道 DDR5 内存', ram_only(16)['t'], ram_only(16)['tps'], 'accent')]
b = ''; mx = 330
for i, (nm, t, v, col) in enumerate(rows):
    y = 10 + i*62
    b += text(8, y + 14, nm, 'fg', 15) + text(472, y + 14, f'每秒最多 {sp(v)} 个 token', col, 15, 'end')
    w = t / ram_only(16)['t'] * mx
    b += rect(8, y + 22, w, 24, col, 4, .85) + text(8 + w + 10, y + 40, f'{t:.1f} ms', col, 16, weight=600)
figs['fig9'] = fig(480, 190, '把 16 GB 参数读一遍：显存 15.9 ms，统一内存 29.3 ms，内存 178.6 ms', b,
    '图 9　把同一个 16 GB 的模型读一遍要多久。条越短越快。')

# 图 8：分开的两池与统一内存
b = text(116, 20, '独立显卡：两个池子', 'fg', 15, 'middle') + text(368, 20, '统一内存：一个池子', 'fg', 15, 'middle')
b += box(8, 34, 100, 44, 'accent', 2) + text(58, 61, 'CPU', 'accent', 16, 'middle', 600) + box(124, 34, 100, 44, 'warn', 2) + text(174, 61, 'GPU', 'warn', 16, 'middle', 600)
s9 = 40/1008; b += line(108, 56, 124, 56, 'muted', PCIE*s9)
b += line(58, 78, 58, 112, 'accent', RAM['bw']*s9) + line(174, 78, 174, 112, 'warn', 40)
b += box(8, 112, 100, 82, 'accent', 2) + text(58, 148, '内存', 'accent', 16, 'middle', 600) + text(58, 172, '64 GB', 'fg', 15, 'middle')
b += box(124, 112, 100, 82, 'warn', 2) + text(174, 148, '显存', 'warn', 16, 'middle', 600) + text(174, 172, '24 GB', 'fg', 15, 'middle')
b += box(264, 34, 208, 44, 'line', 1.5, 6, .25) + text(316, 61, 'CPU', 'accent', 16, 'middle', 600) + text(420, 61, 'GPU', 'warn', 16, 'middle', 600)
b += line(368, 78, 368, 112, 'ok', MAC['bw']*s9)
b += box(264, 112, 208, 82, 'ok', 2) + text(368, 148, '统一内存', 'ok', 16, 'middle', 600) + text(368, 172, '128 GB', 'fg', 15, 'middle')
figs['fig8'] = fig(480, 204, '左边 CPU 和 GPU 各有自己的内存，右边 CPU 和 GPU 共用一池内存', b,
    '图 8　左边是独立显卡的电脑：GPU 要用的数得先放进它自己的 24 GB。右边是统一内存：CPU 和 GPU 在同一颗芯片上，共用 128 GB。竖线的粗细是带宽的真实比例。')

# 图 10：30 GB 时，参数占比与时间占比
c30 = pc(30); W_ = 464
def share(y, title, a, bb, la, lb):
    wa = W_*a/(a+bb)
    s = text(8, y, title, 'fg', 15) + rect(8, y + 10, wa - 1.5, 38, 'warn', 4, .85) + rect(8 + wa + 1.5, y + 10, W_ - wa - 1.5, 38, 'accent', 4, .85)
    return s + text(8 + wa/2, y + 34, la, 'bg', 15, 'middle', 600) + text(8 + wa + (W_-wa)/2, y + 34, lb, 'bg', 15, 'middle', 600)
b = share(20, '参数放在哪（共 30 GB）', c30['v'], c30['r'], '显存 24 GB', '内存 6 GB')
b += share(98, f'时间花在哪（共 {c30["t"]:.1f} ms）', c30['tv'], c30['tr'], f'{c30["tv"]:.1f} ms', f'{c30["tr"]:.1f} ms')
figs['fig10'] = fig(480, 156, '30 GB 的模型：内存里只有 6 GB 参数，却花掉大部分时间', b,
    f'图 10　上面一条是参数，下面一条是时间，各占满一整条。蓝色只有 {c30["r"]/30*100:.0f}% 的参数，却花了 {c30["tr"]/c30["t"]*100:.0f}% 的时间。')

# 图 11：每个 token 的时间随模型大小变化（折线在 24 GB 处拐弯）
def chart11(marks=True):
    x0, y0, w, h, xm, ym = 58, 268, 396, 236, 44, 250
    X = lambda s: x0 + w*s/xm; Y = lambda t: y0 - h*t/ym
    s = line(x0, y0, x0 + w + 8, y0, 'line', 1.5) + line(x0, y0, x0, y0 - h - 8, 'line', 1.5)
    for t in (50, 100, 150, 200, 250): s += line(x0, Y(t), x0 + w, Y(t), 'line', 1, '2 5') + text(x0 - 8, Y(t) + 5, str(t), 'muted', 13, 'end')
    for g in (0, 8, 16, 24, 32, 40): s += text(X(g), y0 + 20, str(g), 'muted', 13, 'middle')
    s += text(x0 + 8, y0 - h - 6, '每个 token 的时间（ms）', 'muted', 14) + text(x0 + w, y0 + 40, '模型大小（GB）', 'muted', 14, 'end')
    s += line(X(24), y0, X(24), Y(205), 'muted', 1.2, '4 4') + text(X(24) - 8, Y(168), '显存满了', 'muted', 14, 'end')
    s += line(X(0), Y(0), X(44), Y(mac(44)['t']), 'ok', 2.8)
    s += line(X(0), Y(0), X(24), Y(pc(24)['t']), 'warn', 3.2) + line(X(24), Y(pc(24)['t']), X(44), Y(pc(44)['t']), 'accent', 3.2)
    for g, col, dx, dy, an in ((16, 'warn', 2, 22, 'middle'), (24, 'warn', 8, 21, 'start'), (30, 'accent', -10, -4, 'end'), (40, 'accent', -10, -4, 'end')):
        p = pc(g); s += f'<circle cx="{X(g):.1f}" cy="{Y(p["t"]):.1f}" r="4.5" {C(col)}/>'
        if g >= 30: s += text(X(g) + dx, Y(p['t']) + dy, f'{p["t"]:.0f}', col, 15, an, 600)
    s += text(X(9), Y(30), '独立显卡', 'warn', 14, 'middle') + text(X(43.6), Y(mac(40)['t']) + 40, '统一内存', 'ok', 14, 'end')
    return s
figs['fig11'] = fig(480, 316, '每个 token 的时间随模型大小变化，独立显卡的折线在 24 GB 处突然变陡', chart11(),
    '图 11　横轴是模型大小，纵轴是写一个 token 的时间，越低越快。看 24 GB 那条虚线：过了它，独立显卡的线从橙色变成蓝色，突然变陡。绿线是统一内存，一直不拐弯。')

# 图 12：带宽图（与图 1 同一张底图，线的粗细按比例）
figs['fig12'] = fig(480, 338, '四条通道的带宽，线的粗细按比例画', machine(True),
    '图 12　还是图 1 那台电脑，线的粗细按带宽的真实比例画。硬盘那条只有显存的 135 分之一，已经细得快看不见了。')

# 图 13：同一份程序，两台电脑
def pcbox(x, title, py, ok):
    col = 'ok' if ok else 'warn'
    s = box(x, 10, 220, 176, 'line', 1.5, 10, .15) + text(x + 110, 34, title, 'fg', 15, 'middle', 600)
    s += box(x + 16, 46, 188, 34, 'ok', 1.8) + text(x + 110, 68.5, 'chat.py', 'ok', 15, 'middle', 600)
    s += line(x + 110, 80, x + 110, 94, 'muted', 2) + box(x + 16, 94, 188, 34, 'fg' if ok else 'warn', 1.8) + text(x + 110, 116.5, py, 'fg' if ok else 'warn', 15, 'middle', 600)
    return s + text(x + 110, 164, '读到配置，正常启动' if ok else '报错：没有 tomllib', col, 15, 'middle', 600)
figs['fig13'] = fig(480, 196, '同一份 chat.py，在 Python 3.13 上正常，在 Python 3.9 上报错', pcbox(8, '你的电脑', 'Python 3.13', True) + pcbox(252, '服务器', 'Python 3.9', False),
    '图 13　上面的 chat.py 完全一样，下面垫着的东西不一样，结果就不一样。')

# 图 14：清单 → 镜像 → 仓库 → 容器
b = ''
def stage(x, y, w, t1, t2, col): return box(x, y, w, 58, col, 2) + text(x + w/2, y + 25, t1, col if col != 'muted' else 'fg', 16, 'middle', 600) + text(x + w/2, y + 46, t2, 'fg', 13, 'middle')
b += text(8, 22, '你的电脑', 'muted', 15) + stage(8, 34, 120, '清单', 'Dockerfile', 'muted') + arrow(130, 63, 178, 63, 'fg') + text(154, 52, 'build', 'fg', 14, 'middle') + stage(180, 34, 120, '镜像', '只读的箱子', 'ok')
b += arrow(302, 63, 350, 63, 'fg') + text(325, 52, 'push', 'fg', 14, 'middle') + stage(352, 34, 120, '仓库', '存镜像的网站', 'muted')
b += arrow(412, 94, 412, 150, 'fg') + text(402, 128, 'pull', 'fg', 14, 'end')
b += text(8, 144, '服务器', 'muted', 15) + stage(352, 152, 120, '镜像', '一模一样', 'ok') + arrow(350, 181, 302, 181, 'fg') + text(326, 170, 'run', 'fg', 14, 'middle')
b += stage(180, 152, 120, '容器', '正在运行', 'ok') + stage(8, 152, 120, '容器', '再开一个', 'ok')
b += line(130, 181, 178, 181, 'line', 1.5, '4 4')
figs['fig14'] = fig(480, 222, '从 Dockerfile 到镜像，推到仓库，服务器拉下来，运行成容器', b,
    '图 14　先看上排从左到右，再沿右边往下，最后看下排从右到左。绿色的箱子从头到尾没有变过。')

# 图 15：虚拟机与容器
b = text(116, 20, '3 台虚拟机', 'fg', 15, 'middle', 600) + text(364, 20, '3 个容器', 'fg', 15, 'middle', 600)
for i, n in enumerate('ABC'):
    x = 8 + i*74
    b += box(x, 32, 68, 40, 'ok', 1.8) + text(x + 34, 57, f'应用 {n}', 'ok', 14, 'middle', 600)
    b += box(x, 76, 68, 76, 'accent', 1.8) + text(x + 34, 108, '整套系统', 'accent', 14, 'middle') + text(x + 34, 130, '+ 内核', 'accent', 14, 'middle')
    x = 256 + i*74
    b += box(x, 116, 68, 40, 'ok', 1.8) + text(x + 34, 141, f'应用 {n}', 'ok', 14, 'middle', 600)
b += box(8, 156, 216, 34, 'line', 1.5, 6, .3) + text(116, 178, '虚拟机管理程序', 'fg', 14, 'middle')
b += box(256, 160, 216, 30, 'accent', 1.8) + text(364, 180.5, '一个共用的内核', 'accent', 14, 'middle', 600)
b += box(8, 194, 216, 32, 'line', 1.5, 6, .3) + text(116, 215, '硬件', 'fg', 14, 'middle') + box(256, 194, 216, 32, 'line', 1.5, 6, .3) + text(364, 215, '硬件', 'fg', 14, 'middle')
figs['fig15'] = fig(480, 236, '虚拟机每台带一整套系统和内核，容器共用一个内核', b,
    '图 15　绿色是应用和它自己的文件。左边每台虚拟机都背着一整套蓝色的系统和内核；右边三个容器踩在同一个蓝色内核上。')

# 图 16：140 GB 的模型，个人电脑与服务器
e = pc(140); W_ = 464
b = text(8, 20, '你的电脑：一个 token 要 7.7 s', 'fg', 15, weight=600); x = 8
for g, col, l1, l2 in ((e['v'], 'warn', '显存', '24'), (e['r'], 'accent', '内存', '64'), (e['d'], 'muted', '硬盘', '52')):
    w = W_*g/140; b += rect(x, 32, w - 3, 44, col, 4, .85) + text(x + w/2 - 1, 51, l1, 'bg', 15, 'middle', 600) + text(x + w/2 - 1, 69, l2 + ' GB', 'bg', 14, 'middle'); x += w
t8 = 140 / SRV['n'] / SRV['bw'] * 1e3
b += text(8, 114, f'8 块 H100 的服务器：一个 token 最快 {t8:.1f} ms', 'fg', 15, weight=600)
for i in range(8):
    x = 8 + i*58; b += rect(x, 126, 55, 44, 'warn', 4, .85) + text(x + 27.5, 145, f'GPU {i+1}', 'bg', 13, 'middle', 600) + text(x + 27.5, 163, '17.5 GB', 'bg', 13, 'middle')
figs['fig16'] = fig(480, 182, '140 GB 的模型：个人电脑要放到显存、内存、硬盘三处，服务器平分到 8 块 GPU 的显存', b,
    '图 16　同一个 140 GB 的模型。上面大部分落在内存和硬盘里；下面把每一层都切成 8 份，每份都在显存里，8 块一起读。')
assert f'{e["t"]/1e3:.1f}' == '7.7'

# ———— 文中用到的数字 ————
P = {k: pc(v[1]) for k, v in SIZES.items()}; M = {k: mac(v[1]) for k, v in SIZES.items()}
q4 = pc(35); r30 = 30 / R5090['bw'] * 1e3; ram16 = ram_only(16)
thin = lambda v: f'{v:,.0f}'
N = {
    'vb': f0(VRAM['bw']), 'rb': f1(RAM['bw']), 'mb': f0(MAC['bw']), 'sb': f2(SSD['bw']), 'pb': f1(PCIE),
    'rcpu': f'{R_CPU/1e12:.3f}', 'rgpu': f1(R_GPU/1e12), 'tflops': f1(2*R_GPU/1e12), 'tcpu': f2(T_CPU*1e3), 'tgpu': f'{T_GPU*1e3:.3f}',
    'par': f0(T_CPU/T_GPU), 'beat': f0(GPU['cores']/(CPU['cores']*CPU['lanes'])), 'clk': f2(GPU['ghz']/CPU['ghz']), 'clkinv': f1(CPU['ghz']/GPU['ghz']),
    'qcpu': f2(Q_CPU), 'qgpu': f1(Q_GPU), 'qratio': f1(Q_GPU/Q_CPU), 'gslow': thin(Q_GPU/T_GPU), 'cslow': thin(Q_CPU/T_CPU),
    'cachex': f0(16000/GPU['cacheMB']), 'movecalc': f0(P['a']['t']/(T_GPU*1e3)), 'idle': f1((1 - T_GPU*1e3/P['a']['t'])*100),
    'ram16t': f1(ram16['t']), 'ram16v': f1(ram16['tps']), 'ramx': f2(VRAM['bw']/RAM['bw']), 'ram_calc': f0(ram16['t']/(T_CPU*1e3)),
    'v1': f2(1e3/VRAM['bw']), 'r1': f1(1e3/RAM['bw']), 'm1': f2(1e3/MAC['bw']),
    'c_rpc': f0(P['c']['tr']/P['c']['t']*100), 'c_rpg': f0(P['c']['r']/30*100), 'cx': f1(P['c']['t']/P['b']['t']),
    'pcie6': f1(6/round(PCIE, 1)*1e3), 'load16': f1(16/SSD['bw']), 'ssdx': f0(VRAM['bw']/SSD['bw']),
    'q4tr': f1(q4['tr']), 'q4t': f1(q4['t']), 'q4v': f1(q4['tps']), 'r30t': f1(r30), 'r30v': f0(1e3/r30),
    'm26': f1(mac(26)['t']), 'p26': f1(pc(26)['t']), 'm27': f1(mac(27)['t']), 'p27': f1(pc(27)['t']), 'p26r': f1(pc(26)['tr']), 'p27r': f1(pc(27)['tr']),
    's8t': f1(t8), 's8v': f0(1e3/t8), 's8x': thin(round(P['e']['t']/t8, -2)), 'esec': f1(P['e']['t']/1e3),
    'vmn': f0(64/(SVC['app']+SVC['os'])-.5), 'ctn': f0(64/SVC['app']), 'd999': f2(8760*.001), 'd9999': f1(8760*.0001*60),
}
for k in SIZES:
    N[k+'gb'] = str(SIZES[k][1]); N[k+'tv'] = f1(P[k]['tv']); N[k+'tr'] = f1(P[k]['tr']); N[k+'td'] = f1(P[k]['td'])
    N[k+'t'] = f1(P[k]['t']); N[k+'v'] = sp(P[k]['tps']); N[k+'mt'] = f1(M[k]['t']); N[k+'mv'] = sp(M[k]['tps'])

toy = dict(params=PARAMS, bytes=BYTES, size=S, sizes=SIZES, cpu=CPU, gpu=GPU, vram=VRAM, ram=RAM, mac=MAC, ssd=SSD, pcie=PCIE, r5090=R5090, srv=SRV, svc=SVC)
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{n:([a-z0-9_]+)\}\}', src))
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/computer-anatomy.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False)); print('未用到的数字：', sorted(set(N) - used)); print('图', len(figs))
