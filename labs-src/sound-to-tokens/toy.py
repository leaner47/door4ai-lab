"""《模型是怎么听的》一讲的贯穿算例。只用 Python 标准库；数文字 token 时调用同目录的 count_tokens.mjs（需要 node）。
运行：python3 labs-src/sound-to-tokens/toy.py
  → 算出 8 个采样点的全部中间数、合成一段声音并算出频谱图，画全部分镜图
  → 填好 article.src.md 里的 {{figN}} 与 {{n:名字}}，生成 src/content/blog/sound-to-tokens.md
  → 写出 toy.json，并把它和 core.js 填进实验页的 /*TOY*/…/*END*/ 与 /*CORE*/…/*ENDCORE*/
颜色约定（文章与实验一致）：蓝 accent = 声音本身；橙 warn = 拿去问的余弦、正弦；绿 ok = 问出来的结果（每种快慢有多强）。
"""
import base64, json, math, os, pathlib, re, struct, subprocess, zlib
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TAU = 2 * math.pi

# ———— 8 个采样点的小例子：先有两条波，合成 x；文章里读者先只看到 x ————
N8 = 8
WAVES = [(2, 1), (1, 3)]                       # （幅度，1 ms 里转几圈）
cosk = lambda k, n=N8: [math.cos(TAU * k * i / n) for i in range(n)]
sink = lambda k, n=N8: [math.sin(TAU * k * i / n) for i in range(n)]
wave = lambda t, sh=0: sum(A * math.cos(TAU * k * (t + sh) / N8) for A, k in WAVES)
X = [wave(i) for i in range(N8)]
shifted = lambda s: [X[(i + s) % N8] for i in range(N8)]
dot = lambda a, b: sum(p * q for p, q in zip(a, b))
A5 = [dot(X, cosk(k)) for k in range(5)]
assert [round(v, 9) + 0 for v in A5] == [0, 8, 0, 4, 0]
assert abs(dot(X, shifted(2))) < 1e-9 and abs(dot(cosk(1), cosk(3))) < 1e-9 and abs(dot(cosk(1), cosk(1)) - 4) < 1e-9
AB = {s: (dot(shifted(s), cosk(1)), dot(shifted(s), sink(1))) for s in range(8)}
assert all(abs(math.hypot(*v) - 8) < 1e-9 for v in AB.values())
assert all(abs(math.hypot(dot(shifted(s), cosk(3)), dot(shifted(s), sink(3))) - 4) < 1e-9 for s in range(8))
assert all(abs(dot(cosk(i), cosk(j))) < 1e-9 for i in range(5) for j in range(5) if i != j)
assert all(abs(a - b) < 1e-9 for a, b in zip(cosk(5), cosk(3)))          # 混叠

# ———— 合成声音（与 core.js 同一份配方，各写一遍，互相核对） ————
SR = 16000
def rng(seed):
    a = seed & 0xffffffff
    imul = lambda p, q: (p * q) & 0xffffffff
    def u():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xffffffff; t = a
        t = imul(t ^ (t >> 15), t | 1); t ^= (t + imul(t ^ (t >> 7), t | 61)) & 0xffffffff
        return ((t ^ (t >> 14)) & 0xffffffff) / 4294967296
    return u
FORM = [(800, 90, 1), (1200, 110, 0.7), (2600, 160, 0.22), (3600, 220, 0.1)]
gain = lambda f: 0.004 + sum(g / (1 + ((f - F) / B) ** 2) for F, B, g in FORM)
fade = lambda i, n, m: min(1, i / m, (n - 1 - i) / m)
def norm(x, peak):
    m = max(abs(v) for v in x); return [v * peak / m for v in x]
def vowel(sec, fa, fb):
    n = round(sec * SR); H = int(7600 // max(fa, fb)); ph = 0; x = []
    const = [gain(h * fa) / math.sqrt(h) for h in range(1, H + 1)] if fa == fb else None
    for i in range(n):
        f0 = fa + (fb - fa) * i / n
        g = const or [gain(h * f0) / math.sqrt(h) for h in range(1, H + 1)]
        x.append(sum(g[h - 1] * math.cos(h * ph) for h in range(1, H + 1)) * fade(i, n, 320)); ph += TAU * f0 / SR
    return norm(x, 0.8)
def hiss(sec, seed=3):
    n = round(sec * SR); R = rng(seed); w = TAU * 5500 / SR; al = math.sin(w) / 2.4; a0 = 1 + al
    a1, a2, b = -2 * math.cos(w) / a0, (1 - al) / a0, al / a0; x1 = x2 = y1 = y2 = 0; x = []
    for i in range(n):
        u = R() * 2 - 1; y = b * (u - x2) - a1 * y1 - a2 * y2; x2, x1, y2, y1 = x1, u, y1, y; x.append(y * fade(i, n, 640))
    return norm(x, 0.4)
def clap(sec, seed=5):
    n = round(sec * SR); R = rng(seed); return norm([(R() * 2 - 1) * math.exp(-i / (0.004 * SR)) for i in range(n)], 0.8)
def place(sec, parts):
    x = [0.0] * round(sec * SR)
    for t, y in parts:
        o = round(t * SR)
        for i, v in enumerate(y):
            if o + i < len(x): x[o + i] += v
    return x
F1, F2, CK = 1000, 1160, (0.185, 0.215)
snd_all = place(1, [(0.08, vowel(0.34, 125, 125)), (0.5, hiss(0.26)), (0.86, clap(0.08))])
snd_down = place(0.8, [(0.1, vowel(0.6, 170, 110))]); snd_up = place(0.8, [(0.1, vowel(0.6, 110, 190))])
snd_pair = [0.2 * (math.cos(TAU * F1 * i / SR) + math.cos(TAU * F2 * i / SR)) * fade(i, 6400, 960) for i in range(6400)]
for t in CK: snd_pair[round(t * SR)] += 0.6

def fft(x):                                    # 长度能拆成 2 和 5 的乘积时递归拆开；结果与逐条做点积相同
    n = len(x)
    if n == 1: return x
    p = 2 if n % 2 == 0 else 5 if n % 5 == 0 else n; m = n // p
    sub = [fft(x[r::p]) if m > 1 else x[r::p] for r in range(p)]
    W = [complex(math.cos(TAU * i / n), -math.sin(TAU * i / n)) for i in range(n)]
    return [sum(W[r * k % n] * sub[r][k % m] for r in range(p)) for k in range(n)]
def stft(x, win, hop):                         # 第 f 段正中间在 f·hop；先乘 Hann 窗；返回每段 win/2+1 个「长度的平方」
    w = [0.5 - 0.5 * math.cos(TAU * i / win) for i in range(win)]; out = []
    for f in range(len(x) // hop):
        o = f * hop - win // 2
        z = fft([x[o + i] * w[i] if 0 <= o + i < len(x) else 0.0 for i in range(win)])
        out.append([abs(z[k]) ** 2 for k in range(win // 2 + 1)])
    return out
def level(S, dec=8):                           # 取对数，低于最响处 dec 个数量级的一律当作低 dec 个数量级，换成 0–1；Whisper 用 8，上色用 5（对比更清楚）
    L = [[math.log10(max(v, 1e-10)) for v in r] for r in S]; m = max(map(max, L)); lo = max(m - dec, -10)
    return [[max(0, (v - lo) / (m - lo)) for v in r] for r in L]
LS = math.log(6.4) / 27                        # librosa 默认（Slaney）刻度，Whisper 官方那张表用的就是它
to_mel = lambda f: f * 3 / 200 if f < 1000 else 15 + math.log(f / 1000) / LS
to_hz = lambda m: m * 200 / 3 if m < 15 else 1000 * math.exp((m - 15) * LS)
def bank(n, kind):
    M = to_mel(8000) if kind == 'mel' else 8000
    pts = [to_hz(M * i / (n + 1)) if kind == 'mel' else M * i / (n + 1) for i in range(n + 2)]
    W = [[max(0, min((k * 40 - l) / (c - l), (r - k * 40) / (r - c))) * 2 / (r - l) for k in range(201)] for l, c, r in zip(pts, pts[1:], pts[2:])]
    return W, pts[1:-1]
def apply(S, W): return [[sum(a * b for a, b in zip(w, r) if a) for w in W] for r in S]
mel = lambda f: 2595 * math.log10(1 + f / 700)   # 教科书上最常见的 mel 公式
hz = lambda m: 700 * (10 ** (m / 2595) - 1)
S_all = stft(snd_all, 400, 160)
MW, MC = bank(80, 'mel'); EW, EC = bank(80, 'eq')

# ———— SVG 小工具（与注意力一讲同一套），颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def ST(v, w=2, dash=None, op=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""}{";opacity:"+str(op) if op else ""};fill:none"'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None, op=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {ST(col, w, dash, op)}/>'
def arrow(x1, y1, x2, y2, col, w=2.5, L=11):
    ang = math.atan2(y2-y1, x2-x1); a = 0.42; bx, by = x2 - L*math.cos(ang), y2 - L*math.sin(ang)
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>'
def text(x, y, s, col='fg', anchor='start', size=16, weight=None):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{f" font-weight={chr(34)}{weight}{chr(34)}" if weight else ""} {C(col)}>{s}</text>'
it = lambda s: f'<tspan font-style="italic">{s}</tspan>'
def poly(pts, col, w=2.5, dash=None, op=None): return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" {ST(col, w, dash, op)}/>'
def dotc(x, y, col, r=5): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {C(col)}/>'
def rect(x, y, w, h, col, rx=3, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0):.1f}" height="{max(h,0):.1f}" rx="{rx}" style="fill:var(--{col}){";opacity:"+str(op) if op else ""}"/>'
def fig(w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
def num(v, d=3):
    if abs(v) < 10 ** -d / 2: return '0'
    t = f'{v:.{d}f}'.rstrip('0').rstrip('.') if '.' in f'{v:.{d}f}' else f'{v:.0f}'
    return t.replace('-', '−')
def png(L):                                    # L[列][行]，0–1 → 8 位灰度 PNG，行 0 在最下面；只当作透明度用，颜色仍由 CSS 变量给
    W, H = len(L), len(L[0]); raw = b''.join(b'\0' + bytes(round(255 * L[c][r]) for c in range(W)) for r in range(H - 1, -1, -1))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return base64.b64encode(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 0, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b'')).decode()
_id = [0]
def heat(L, x, y, w, h):                       # 频谱图：绿色越深越响
    _id[0] += 1; i = f'heat{_id[0]}'
    return (f'<mask id="{i}" maskUnits="userSpaceOnUse" x="{x}" y="{y}" width="{w}" height="{h}" style="mask-type:luminance"><image href="data:image/png;base64,{png(L)}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" style="image-rendering:pixelated"/></mask>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" style="fill:var(--ok);opacity:.12"/><rect x="{x}" y="{y}" width="{w}" height="{h}" style="fill:var(--ok)" mask="url(#{i})"/>')

figs = {}
# 图 1：1 ms 的声音，8 个采样点
ox, sx, cy, uy = 40, 52, 125, 30
px = lambda n: ox + n * sx
b = line(ox - 10, cy, 466, cy) + text(466, cy - 10, '时间', 'muted', 'end')
b += poly([(px(i / 20), cy - uy * wave(i / 20)) for i in range(0, 160)], 'accent', 2, op=.45)
OFF = {0: (-10, 6, 'end'), 1: (12, -8, 'start'), 2: (6, -12, 'start'), 3: (-10, 20, 'end'), 4: (14, 4, 'start'), 5: (12, 18, 'start'), 6: (-6, -12, 'end'), 7: (-6, -14, 'end')}
for n in range(8):
    x, y = px(n), cy - uy * X[n]; b += line(x, cy, x, y, 'accent', 1.5) + dotc(x, y, 'accent')
    dx, dy, an = OFF[n]; b += text(x + dx, y + dy, num(X[n]), 'accent', an)
b += arrow(px(1) - 2, 234, px(0), 234, 'muted', 1.5, 8) + arrow(px(0) + 2, 234, px(1), 234, 'muted', 1.5, 8) + line(px(0), 222, px(0), 240, 'muted', 1) + line(px(1), 60 + 160, px(1), 240, 'muted', 1) + text(px(1) + 10, 240, '相邻两个点隔 0.125 ms', 'muted')
figs['fig1'] = fig(480, 254, '一段 1 ms 的声音和它的 8 个采样点', b, '图 1　浅蓝色曲线是麦克风处气压的起伏，蓝点是量下来的 8 个数。电脑里只有这 8 个数，没有曲线。')

# 图 2：指针转圈，横坐标随时间画出余弦
cx, cyy, R = 100, 118, 72
b = f'<circle cx="{cx}" cy="{cyy}" r="{R}" {ST("line", 1.5)}/>' + line(cx - R - 14, cyy, cx + R + 14, cyy, 'line') + line(cx, cyy - R - 10, cx, cyy + R + 10, 'line')
for n in range(8):
    a = TAU * n / 8; b += dotc(cx + R * math.cos(a), cyy - R * math.sin(a), 'warn', 3.5)
a = TAU / 8; ex, ey = cx + R * math.cos(a), cyy - R * math.sin(a)
b += line(cx, cyy, ex, ey, 'warn', 3) + line(ex, ey, ex, cyy, 'muted', 1.5, '4 3') + line(cx, cyy, ex, cyy, 'ok', 4) + text(ex + 8, ey - 6, '45°', 'warn')
b += text(cx + 25, cyy + 22, '0.707', 'ok', 'middle')
ox, sx, uy = 230, 28, 72
b += line(ox - 8, cyy, 472, cyy) + poly([(ox + i / 10 * sx, cyy - uy * math.cos(TAU * i / 80)) for i in range(81)], 'warn', 2, op=.5)
for n in range(8):
    y = cyy - uy * math.cos(TAU * n / 8); b += line(ox + n * sx, cyy, ox + n * sx, y, 'warn', 1.5) + dotc(ox + n * sx, y, 'warn', 4.5)
b += text(ox + 10, cyy - uy - 6, '1', 'warn') + text(ox + sx + 8, cyy - uy * .707 - 8, '0.707', 'warn') + text(ox + 4 * sx + 12, cyy + uy + 10, '−1', 'warn')
b += text(cx, 222, '指针每次转 45°', 'muted', 'middle') + text(ox + 112, 222, '只记它的横坐标', 'muted', 'middle')
figs['fig2'] = fig(480, 236, '指针匀速转圈，横坐标随时间画出一条余弦', b, '图 2　左：指针从正右方出发，每个采样点转 45°，8 个点正好一圈。绿色线段是第 1 个点的横坐标 0.707。右：把 8 个横坐标按时间排开，就是一条余弦。')

# 图 3：混叠
ox, sx, cy, uy = 40, 52, 96, 60
b = line(ox - 10, cy, 466, cy)
b += poly([(ox + i / 20 * sx, cy - uy * math.cos(TAU * 5 * i / 160)) for i in range(161)], 'muted', 1.8, '5 4') + poly([(ox + i / 20 * sx, cy - uy * math.cos(TAU * 3 * i / 160)) for i in range(161)], 'accent', 2.5)
for n in range(8): b += dotc(ox + n * sx, cy - uy * math.cos(TAU * 3 * n / 8), 'accent', 5.5)
b += line(60, 192, 94, 192, 'muted', 1.8, '5 4') + text(102, 197, '转 5 圈（5,000 Hz）', 'muted') + line(262, 192, 296, 192, 'accent', 2.5) + text(304, 197, '转 3 圈（3,000 Hz）', 'accent')
figs['fig3'] = fig(480, 210, '转 5 圈和转 3 圈的两条余弦穿过同样的 8 个采样点', b, '图 3　真正的声音是灰色虚线，1 ms 起伏 5 次。但 8 个蓝点也全都落在蓝色曲线上，它只起伏 3 次。只看点，分不出是哪一条。')

# 柱子：一行 8 根
def bars8(vals, x0, y0, u, col, lab=True, sx=41, w=20, d=3, fmt=None):
    s = line(x0 - 6, y0, x0 + 8 * sx - 8, y0)
    for i, v in enumerate(vals):
        v = 0 if abs(v) < 1e-9 else v              # 浮点误差里的 ±1e-16 当 0，标签统一放在上面
        h = abs(v) * u; s += rect(x0 + i * sx, y0 - h if v > 0 else y0, w, h, col, 2)
        if lab: s += text(x0 + i * sx + w / 2, (y0 - h - 5) if v >= 0 else (y0 + h + 16), (fmt or (lambda q: num(q, d)))(v), col, 'middle', 14)
    return s
# 图 4：起点晚 0.25 ms
X2 = shifted(2)
b = text(8, 82, '原来', 'fg') + bars8(X, 84, 76, 16, 'accent', sx=49) + text(8, 222, '晚 2 个点', 'fg') + text(8, 242, '开始录', 'fg') + bars8(X2, 84, 216, 16, 'accent', sx=49)
figs['fig4'] = fig(480, 290, '同一个声音晚两个采样点开始录，8 个数里有 6 个变了', b, '图 4　同一个声音，上面从头录，下面晚 2 个采样点（0.25 ms）开始录。听起来一样，8 个数里却有 6 个对不上。')

# 图 5、6：拿余弦去问
def ask(k, total, cap, lab):
    c = cosk(k); p = [a * q for a, q in zip(X, c)]
    s = text(8, 72, '声音', 'accent') + text(8, 92, it('x'), 'accent') + bars8(X, 76, 72, 14, 'accent', sx=42)
    s += text(8, 178, '转', 'warn') + text(8, 198, f'{k} 圈', 'warn') + bars8(c, 76, 184, 20, 'warn', sx=42)
    s += text(8, 288, '相乘', 'ok') + bars8(p, 76, 290, 14, 'ok', sx=42, fmt=lambda q: num(q, 2))
    s += text(472, 268, '加起来', 'ok', 'end') + text(472, 296, num(total), 'ok', 'end', 26, 600)
    return fig(480, 352, lab, s, cap)
figs['fig5'] = ask(1, 8, '图 5　上下两排对应位置相乘，得到第三排。声音高的时候余弦也高，声音低的时候余弦也低，所以乘积没有一个是负的，加起来是 8。', '声音和转 1 圈的余弦做点积')
figs['fig6'] = ask(2, 0, '图 6　换成转 2 圈的余弦。第一个 3 被后面的 −3 抵消，加起来是 0。', '声音和转 2 圈的余弦做点积')

# 图 7：五个结果
b = line(56, 190, 456, 190)
for k in range(5):
    x = 76 + k * 80; h = A5[k] * 18; b += rect(x, 190 - h, 44, max(h, 2), 'ok' if A5[k] > .5 else 'line', 3)
    b += text(x + 22, 190 - h - 10, num(A5[k]), 'ok' if A5[k] > .5 else 'muted', 'middle', 18, 600) + text(x + 22, 212, f'{k} 圈', 'fg', 'middle') + text(x + 22, 234, f'{k*1000:,} Hz', 'muted', 'middle', 15)
figs['fig7'] = fig(480, 246, '五条余弦各问一遍得到的五个数', b, '图 7　横轴是拿去问的余弦转几圈，柱高是点积。只有转 1 圈和转 3 圈有回应。')

# 图 8：拆出来的两条波
b = ''
ox, sx = 96, 46
for j, (f, lab1, lab2, col) in enumerate([(lambda t: 2 * math.cos(TAU * t / 8), '转 1 圈', '幅度 2', 'warn'), (lambda t: math.cos(TAU * 3 * t / 8), '转 3 圈', '幅度 1', 'warn'), (wave, '加起来', '就是 x', 'accent')]):
    y0, u = (52, 18) if j == 0 else (132, 18) if j == 1 else (232, 18)
    b += line(ox - 8, y0, 466, y0) + poly([(ox + i / 20 * sx, y0 - u * f(i / 20)) for i in range(161)], col, 2, op=.55)
    for n in range(8): b += dotc(ox + n * sx, y0 - u * f(n), col, 4)
    b += text(8, y0 - 4, lab1, col) + text(8, y0 + 17, lab2 if j < 2 else '就是 ' + it('x'), col)
b += text(44, 98, '+', 'fg', 'middle', 20) + text(44, 186, '=', 'fg', 'middle', 20)
figs['fig8'] = fig(480, 296, '两条余弦加起来就是原来的 8 个数', b, '图 8　上面两条是点积问出来的，每个时刻上下相加，正好是最初那 8 个数。')

# 图 9：起点挪动，箭头转，长度不变
cx, cy, u = 196, 160, 16
b = line(cx - 160, cy, cx + 176, cy) + line(cx, cy - 150, cx, cy + 150) + f'<circle cx="{cx}" cy="{cy}" r="{8*u}" {ST("line", 1.5, "4 4")}/>'
b += text(cx + 142, cy + 22, '和余弦的点积', 'muted') + text(cx + 8, 20, '和正弦的点积', 'muted')
for s, lab, dx, dy, an in ((0, '原来：(8, 0)', 8, -10, 'start'), (1, '晚 1 个点：(5.66, −5.66)', 8, 14, 'start'), (2, '晚 2 个点：(0, −8)', -12, 8, 'end')):
    a_, b_ = AB[s]; x, y = cx + a_ * u, cy - b_ * u; b += arrow(cx, cy, x, y, 'ok', 3.5 if s == 0 else 2.5) + text(x + dx, y + dy, lab, 'ok', an)
figs['fig9'] = fig(480, 318, '起点不同时两个点积组成的箭头', b, '图 9　横坐标是和余弦的点积，纵坐标是和正弦的点积。起点每晚一个采样点，箭头就转 45°，长度一直是 8。')

# 图 10：切窗
t0, ms = 0.200, 60; seg = snd_all[int(t0 * SR):int((t0 + ms / 1000) * SR)]
sxm = 440 / ms; ox = 20; y0, u = 74, 60
b = line(ox, y0, ox + 440, y0) + poly([(ox + i / 16 * sxm, y0 - u * v) for i, v in enumerate(seg) if i % 2 == 0], 'accent', 1.5)
for j in range(4):
    x = ox + (j * 10 + 2) * sxm; yb = 176 + j * 34; w = 25 * sxm
    b += f'<path d="M{x:.1f} {yb} ' + ' '.join(f'L{x + w*i/40:.1f} {yb - 26*(0.5-0.5*math.cos(TAU*i/40)):.1f}' for i in range(41)) + f' z" style="fill:var(--ok);opacity:.28"/>' + line(x, yb, x + w, yb, 'ok', 2)
    b += text(x + w / 2 + 14, yb - 5, f'第 {j + 1} 段', 'fg', 'middle', 14)
xa, xb = ox + 2 * sxm, ox + 12 * sxm
b += line(xa, 140, xa, 278, 'muted', 1, '3 3') + line(xb, 140, xb, 184, 'muted', 1, '3 3') + arrow(xb - 14, 146, xb, 146, 'muted', 1.5, 7) + arrow(xa + 14, 146, xa, 146, 'muted', 1.5, 7) + text((xa + xb) / 2, 138, '10 ms', 'muted', 'middle')
b += line(xa, 292, xa + 25 * sxm, 292, 'muted', 1.5) + line(xa, 286, xa, 298, 'muted', 1.5) + line(xa + 25 * sxm, 286, xa + 25 * sxm, 298, 'muted', 1.5) + text(xa + 25 * sxm + 8, 298, '一段 25 ms，400 个采样点', 'muted')
figs['fig10'] = fig(480, 308, '把声音切成 25 ms 一段，每 10 ms 切一次', b, '图 10　蓝色是 60 ms 的合成元音「啊」。绿色每一条是一段：长 25 ms，比上一条晚 10 ms，前后互相重叠。中间高、两头低的形状，表示这一段两头的采样点要先压低。')

# 图 11：频谱图
def freq_axis(x, y, h, top, ticks, eps=5):
    return ''.join(text(x - 6, y + h - h * f / top + eps, f'{f:,}', 'muted', 'end', 14) + line(x - 3, y + h - h * f / top, x, y + h - h * f / top, 'muted', 1) for f in ticks)
x0, w0 = 56, 412
b = poly([(x0 + w0 * i / 16000, 36 - 30 * snd_all[i]) for i in range(0, 16000, 12)], 'accent', 1)
L_all = level(S_all)
b += heat(level(S_all, 5), x0, 76, w0, 220) + freq_axis(x0, 76, 220, 8000, (0, 2000, 4000, 6000, 8000)) + text(6, 60, 'Hz', 'muted', size=14)
for a_, b_, s in ((.08, .42, '啊'), (.5, .76, '嘶'), (.84, .92, '拍手')): b += text(x0 + w0 * (a_ + b_) / 2, 318, s, 'fg', 'middle')
b += text(x0 + w0, 336, '1 s', 'muted', 'end', 14) + text(x0, 336, '0', 'muted', 'middle', 14)
figs['fig11'] = fig(480, 344, '一秒合成声音的波形和它的频谱图', b, '图 11　上：1 s 的合成声音。下：它的频谱图，100 列，每列 201 个数。横轴是时间，纵轴是频率，绿色越浓，这一刻这种快慢的振动越强（上色前取了对数，第十步会讲）。')

# 图 12：窗长的取舍
b = ''; Ls = {}
for j, (win, hop, lab) in enumerate(((80, 40, '5 ms'), (400, 160, '25 ms'), (1600, 160, '100 ms'))):
    S = stft(snd_pair, win, hop); K = 2000 * win // SR + 1; L = level([r[:K] for r in S], 5); a_, z = round(len(L) * .3), round(len(L) * .7)
    x = 50 + j * 146; b += heat(L[a_:z], x, 30, 130, 190) + text(x + 65, 20, lab, 'fg', 'middle')
    b += text(x + 65, 242, ('两声分开', '两声挨着', '两声糊了')[j], 'fg', 'middle') + text(x + 65, 264, ('两音糊了', '两音分开', '两音很细')[j], 'fg', 'middle')
b += ''.join(text(44, 220 - 190 * f / 2000 + 5, f'{f:,}', 'muted', 'end', 14) for f in (0, 1000, 2000)) + text(6, 13, 'Hz', 'muted', size=14)
figs['fig12'] = fig(480, 276, '同一段声音用三种窗长画出的频谱图', b, '图 12　同一段合成声音：1,000 Hz 和 1,160 Hz 两个音一直响着，中间有隔 30 ms 的两声「咔」。横轴是 160 ms，纵轴 0 到 2,000 Hz。')

# 图 13：mel 刻度：纵轴等分，横轴越来越疏
ox, oy, W, H = 64, 222, 392, 196; M8 = mel(8000)
fx = lambda f: ox + W * f / 8000; my = lambda m: oy - H * m / M8
b = line(ox, oy, ox + W + 8, oy) + line(ox, oy, ox, oy - H - 8)
steps = [M8 * i / 8 for i in range(9)]; HZ8 = [hz(m) for m in steps]
for m, f in zip(steps[1:], HZ8[1:]): b += line(ox, my(m), fx(f), my(m), 'line', 1) + line(fx(f), my(m), fx(f), oy, 'ok', 1.5)
b += poly([(fx(f), my(mel(f))) for f in range(0, 8001, 80)], 'fg', 2.5)
b += ''.join(text(fx(f), oy + 20, f'{f:,}', 'muted', 'middle', 14) for f in (0, 2000, 4000, 6000, 8000)) + ''.join(text(ox - 6, my(m) + 5, f'{m:,.0f}', 'muted', 'end', 14) for m in steps[1:])
b += text(ox + W, oy + 40, '频率（Hz）', 'muted', 'end', 14) + text(ox + 6, 16, 'mel', 'muted', size=14)
figs['fig13'] = fig(480, 268, '频率换成 mel 的曲线，纵轴等分 8 份对应的频率', b, '图 13　粗线把频率换成 mel。纵轴平均切成 8 份，每份 ' + f'{M8/8:.0f}' + ' mel，绿线是对应的切点：低音那边挤在一起，最低的一份只有 ' + f'{HZ8[1]:.0f}' + ' Hz 宽；高音那边隔得很开，最高的一份有 ' + f'{HZ8[8]-HZ8[7]:,.0f}' + ' Hz 宽。')

# 图 14：等宽频带与 mel 频带
b = text(50, 14, 'Hz', 'muted', 'end', 14)
LM = level(apply(S_all, MW))
for j, (L, cen, lab) in enumerate(((level(apply(S_all, EW), 5), EC, '每份一样宽'), (level(apply(S_all, MW), 5), MC, '按 mel 分'))):
    x = 56 + j * 236; b += heat(L, x, 30, 180, 230) + text(x + 90, 20, lab, 'fg', 'middle')
    for f in (1000, 2000, 4000, 8000):
        i = sum(c < f for c in cen); y = 260 - 230 * i / 80; b += line(x - 4, y, x, y, 'muted', 1) + text(x - 6, y + 5, f'{f:,}', 'muted', 'end', 14)
    for a_, s in ((.25, '啊'), (.63, '嘶'), (.88, '拍手')): b += text(x + 180 * a_, 282, s, 'fg', 'middle', 15)
figs['fig14'] = fig(480, 292, '同一段声音分别用等宽频带和 mel 频带画出的图', b, '图 14　同一段声音，都是 80 行。左边每行宽度相同，1,000 Hz 以下只有 10 行；右边按 mel 分，1,000 Hz 以下占 26 行，「啊」的一道道横线看得清楚。')

# 图 15：两层卷积
b = ''; bw = 38; gx = lambda i: 60 + i * 66
b += text(6, 30, '6 帧', 'ok') + text(6, 140, '第一层', 'accent') + text(6, 250, '第二层', 'accent')
for i in range(6):
    for r in range(5): b += rect(gx(i) + 20, 8 + r * 9, bw, 8, 'ok', 1, (.25, .85, .55, .7, .35)[(r + i * 2) % 5])
    b += text(gx(i) + 20 + bw / 2, 72, f'{(i + 1) * 10} ms', 'muted', 'middle', 14)
    hl = i in (1, 2, 3); b += rect(gx(i) + 20, 126, bw, 20, 'accent', 3, None if hl else .35)
for i in (1, 2, 3): b += line(gx(i) + 39, 78, gx(2) + 39, 124, 'muted', 1.5)
for j, i in enumerate((0, 2, 4)):
    b += rect(gx(i) + 20, 236, bw, 20, 'accent', 3, None if i == 2 else .35)
    b += text(gx(i) + 39, 278, f'位置 {j + 1}', 'fg', 'middle', 15)
for i in (1, 2, 3): b += line(gx(i) + 39, 148, gx(2) + 39, 234, 'muted', 1.5)
figs['fig15'] = fig(480, 290, '两层卷积把 6 帧并成 3 个位置', b, '图 15　每个蓝块只看上一排挨着的三个，两头缺的用 0 补。第一层一帧一个，第二层隔一个取一个，6 帧变成 3 个位置。')

# 图 16：1 s 的四种切法，按真实数量画
b = ''; x0, w0 = 24, 440
b += poly([(x0 + w0 * i / 16000, 42 - 26 * snd_all[i]) for i in range(0, 16000, 12)], 'accent', 1) + text(x0, 92, '16,000 个采样点', 'accent')
b += ''.join(rect(x0 + w0 * i / 100 + .5, 108, w0 / 100 - 1, 22, 'ok', 0) for i in range(100)) + text(x0, 150, '100 帧，每帧 80 个数', 'ok')
b += ''.join(rect(x0 + w0 * i / 50 + .8, 168, w0 / 50 - 1.6, 22, 'accent', 1) for i in range(50)) + text(x0, 210, '50 个 token（向量）', 'accent')
b += ''.join(rect(x0 + w0 * i / 4 + 2, 228, w0 / 4 - 4, 26, 'line', 4) + text(x0 + w0 * (i + .5) / 4, 247, c, 'fg', 'middle') for i, c in enumerate('今天下午')) + text(x0, 274, '约 4 个字', 'fg')
figs['fig16'] = fig(480, 284, '1 s 的声音在每一步各有多少个', b, '图 16　1 s 的声音，每一步各剩多少个，按真实数量画。最后一行是同样 1 s 里说出的字（按每秒 4 个字示意）。')

# 图 17：同一个字，两种语气
b = ''
for j, (x_, lab) in enumerate(((snd_down, '「啊。」往下走'), (snd_up, '「啊？」往上走'))):
    S = stft(x_, 400, 160); L = level([r[:26] for r in S], 5); x = 56 + j * 214
    b += heat(L, x, 30, 196, 190) + text(x + 98, 20, lab, 'fg', 'middle')
b += ''.join(text(50, 220 - 190 * f / 1000 + 5, f'{f:,}', 'muted', 'end', 14) for f in (0, 500, 1000)) + text(6, 13, 'Hz', 'muted', size=14)
figs['fig17'] = fig(480, 236, '同一个啊字两种语气的频谱图', b, '图 17　同一个「啊」，两种语气（合成），只画 1,000 Hz 以下。左边的横线一起往下弯，右边一起往上翘。写成文字，两边都是「啊」。')

# ———— 文章里的数字 ————
SPEECH = '今天下午三点在上海的会议室开会，先过一遍上个月的数据，再讨论新版本什么时候上线。小王负责准备投影，小李把客户的意见整理成一页纸。会后请大家把自己的任务写进表格，周五之前发给我。路上可能堵车，请提前半小时出门，到了楼下给我打电话，我下来接你们。请记得带门禁卡和电脑。'
NCH = len(re.findall(r'[\u4e00-\u9fff]', SPEECH)); assert NCH == 120, NCH
NTK = int(subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=SPEECH, capture_output=True, text=True, check=True).stdout)
f3 = lambda v: num(v, 3); f2 = lambda v: num(v, 2)
def row(cells): return '| ' + ' | '.join(cells) + ' |'
def ctab(k):                                   # 逐点相乘的表
    c = cosk(k); return '\n'.join(['| 第几个点 | 声音 $x$ | 转 ' + str(k) + ' 圈的余弦 | 相乘 |', '| --- | --- | --- | --- |'] + [row([str(i), f'${f3(a)}$'.replace('−', '-'), f'${f3(q)}$'.replace('−', '-'), f'${f3(a*q)}$'.replace('−', '-')]) for i, (a, q) in enumerate(zip(X, c))])
N = {
  'tabk1': ctab(1),
  'tab5': '\n'.join(['| 拿去问的余弦 | 逐点相乘再相加 | 点积 |', '| --- | --- | --- |'] + [
      row([f'转 {k} 圈', '$' + ' + '.join(num(p, 3) for p in [a * q for a, q in zip(X, cosk(k))]).replace('+ −', '- ').replace('−', '-') + '$', f'${num(A5[k])}$']) for k in range(5)]),
  'mel100': f'{mel(100):,.1f}', 'mel200': f'{mel(200):,.1f}', 'mel4000': f'{mel(4000):,.1f}', 'mel4100': f'{mel(4100):,.1f}',
  'mel4000x': f'{mel(4000):.1f}', 'mel4100x': f'{mel(4100):.1f}',
  'dlow': f'{mel(200) - mel(100):.1f}', 'dhigh': f'{mel(4100) - mel(4000):.1f}', 'dratio': f'{(mel(200) - mel(100)) / (mel(4100) - mel(4000)):.1f}',
  'l100': f'{math.log10(1 + 100/700):.4f}', 'l200': f'{math.log10(1 + 200/700):.4f}', 'l4000': f'{math.log10(1 + 4000/700):.4f}', 'l4100': f'{math.log10(1 + 4100/700):.4f}',
  'mlow': f'{MC[1] - MC[0]:.0f}', 'mhigh': f'{MC[-1] - MC[-2]:.0f}', 'nmel1k': str(sum(c < 1000 for c in MC)), 'neq1k': '10', 'nmel4k': str(sum(c >= 4000 for c in MC)), 'neq4k': str(sum(c >= 4000 for c in EC)),
  'nch': str(NCH), 'ntk': str(NTK), 'ptk': f'{1500 / NTK:.0f}', 'pch': f'{1500 / NCH:.1f}', 'speech': SPEECH,
  'lg64': f'{math.log10(64):.3f}', 'lg16': f'{math.log10(16):.3f}',
}
N['save'] = str(int(N['neq4k']) - int(N['nmel4k'])); N['savemid'] = str(int(N['save']) - (int(N['nmel1k']) - int(N['neq1k'])))
assert sum(c < 1000 for c in EC) == 10 and sum(1000 <= c < 4000 for c in MC) - sum(1000 <= c < 4000 for c in EC) == int(N['savemid'])
assert sum(abs(p - q) > 1e-9 for p, q in zip(X, shifted(2))) == 6

# ———— 写出 toy.json、实验页、文章 ————
toy = {'waves': [{'A': A, 'k': k} for A, k in WAVES], 'x': [round(v, 6) + 0 for v in X], 'dots': [round(v, 6) + 0 for v in A5], 'speech': SPEECH, 'ntk': NTK, 'nch': NCH}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False) + '\n', encoding='utf-8')
LAB = ROOT / 'public/labs/sound-to-tokens/index.html'
if LAB.exists():
    h = LAB.read_text(encoding='utf-8')
    h, a_ = re.subn(r'/\*TOY\*/.*?/\*END\*/', lambda _: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', h, flags=re.S)
    h, b_ = re.subn(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda _: '/*CORE*/\n' + (HERE / 'core.js').read_text(encoding='utf-8') + '/*ENDCORE*/', h, flags=re.S)
    assert a_ == 1 and b_ == 1, '实验页缺 TOY 或 CORE 标记'; LAB.write_text(h, encoding='utf-8')
src = HERE / 'article.src.md'
if src.exists():
    s = src.read_text(encoding='utf-8')
    used = set(re.findall(r'\{\{(fig\d+)\}\}', s)); miss = set(figs) - used
    if miss: print('没用上的图：', sorted(miss))
    for k, v in figs.items(): s = s.replace('{{' + k + '}}', v)
    for k, v in N.items(): s = s.replace('{{n:' + k + '}}', v)
    left = re.findall(r'\{\{[^}]+\}\}', s); assert not left, left
    assert not re.search(r'<svg[^>]*>(?:(?!</svg>)[\s\S])*\n\s*\n(?:(?!</svg>)[\s\S])*</svg>', s), 'SVG 里有空行'
    (ROOT / 'src/content/blog/sound-to-tokens.md').write_text(s, encoding='utf-8'); print('文章', len(s), '字符')
print('ok', [num(v) for v in A5], '文字', NCH, '字', NTK, 'token', {k: v for k, v in N.items() if len(v) < 12})
if os.environ.get('FIGS'): pathlib.Path(os.environ['FIGS']).write_text(json.dumps(figs, ensure_ascii=False), encoding='utf-8')
if os.environ.get('SPEC'): pathlib.Path(os.environ['SPEC']).write_text(json.dumps({'all': L_all, 'x': snd_all, 'mel': LM}), encoding='utf-8')
