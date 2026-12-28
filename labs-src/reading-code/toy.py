"""「读懂代码」一讲的贯穿算例：文章里的程序、输出、报错、分镜图与实验页共用这一份。
运行：python3 labs-src/reading-code/toy.py            用 runs.json 里录好的真实输出生成文章与图
      python3 labs-src/reading-code/toy.py --record   重新运行每个小程序（要 Python 3.13 以上和 node），把真实输出录进 runs.json
  → src/content/blog/reading-code.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → labs-src/reading-code/toy.json，并写进实验页 /*TOY*/…/*END*/ 之间
只用标准库。
"""
import io, json, math, pathlib, re, subprocess, sys, tempfile, types
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
HOME = '/home/your-name/'                        # 报错里的文件夹：换成中性的名字

# ———— 第一部分：贯穿的程序 ————
ORDER = '''orders = [
    {"name": "奶茶", "price": 12, "qty": 2},
    {"name": "咖啡", "price": 15, "qty": 1},
    {"name": "果汁", "price": 10, "qty": 3},
]

def total(items):
    s = 0
    for it in items:
        s = s + it["price"] * it["qty"]
    if s >= 60:
        s = s - 8
    return s

print(total(orders))
'''
ORDER_JS = '''const orders = [
  { name: "奶茶", price: 12, qty: 2 },
  { name: "咖啡", price: 15, qty: 1 },
  { name: "果汁", price: 10, qty: 3 },
];

function total(items) {
  let s = 0;
  for (const it of items) {
    s = s + it.price * it.qty;
  }
  if (s >= 60) {
    s = s - 8;
  }
  return s;
}

console.log(total(orders));
'''
WHILE = '''s = 39
n = 0
while True:
    if s >= 60:
        break
    s = s + 10
    n = n + 1
print(n, s)
'''
def edit(src, line, old, new):
    L = src.split('\n'); assert old in L[line - 1], (line, old, L[line - 1])
    L[line - 1] = L[line - 1].replace(old, new, 1); return '\n'.join(L)
def drop(src, line): L = src.split('\n'); del L[line - 1]; return '\n'.join(L)
L15 = 'print(total(orders))'
TRY = ORDER.replace(L15, 'try:\n    print(total(orders))\nexcept KeyError as e:\n    print("单子里少了一栏：", e)')
PROGS = {                                        # 名字 → (文件名, 源码)
    'order': ('order.py', ORDER),
    'two': ('order.py', drop(ORDER, 4)),
    'swap': ('order.py', edit(ORDER, 8, 's = 0', 's = 0').replace('    s = 0\n    for it in items:\n', '    for it in items:\n        s = 0\n')),
    'label': ('label.py', 'a = 3\nb = a\na = a + 1\nprint(a, b)\n'),
    'strs': ('strs.py', 'print(12 + 3)\nprint("12" + "3")\n'),
    'lists': ('lists.py', 'prices = [12, 15, 10]\nprint(prices[0])\nprint(prices[2])\nprint(prices[-1])\nprint(len(prices))\nprices.append(8)\nprint(prices)\n'),
    'json': ('json_.py', 'import json\n' + ORDER.split('\n\n')[0] + '\nprint(json.dumps(orders, ensure_ascii=False))\n'),
    'noret': ('order.py', drop(ORDER, 13)),
    'peek': ('order.py', ORDER.replace('it["qty"]\n', 'it["qty"]\n        print(s)\n', 1)),
    'local': ('order.py', ORDER + 'print(s)\n'),
    'while': ('add.py', WHILE),
    # 五种常见的报错：每个只改一处
    'key': ('order.py', edit(ORDER, 10, '"price"', '"prise"')),
    'type': ('order.py', edit(ORDER, 3, '15', '"15"')),
    'index': ('order.py', edit(ORDER, 15, L15, 'print(orders[3]["name"])')),
    'name': ('order.py', edit(ORDER, 9, 'items', 'item')),
    'indent': ('order.py', edit(ORDER, 10, '        s', '    s')),
    'datakey': ('order.py', edit(ORDER, 3, '"price"', '"prise"')),
    'try': ('order.py', edit(TRY, 10, '"price"', '"prise"')),
    'js': ('order.js', ORDER_JS),
    'jsbad': ('order.js', edit(ORDER_JS, 10, 'it.price', 'it.prise')),
    # 毕业题后面那张「以后会碰到的记号」
    'fstr': ('f.py', 'name = "get_time"\nprint(f"没有叫 {name} 的工具")\n'),
    'star': ('g.py', 'w = {"temperature": 19, "unit": "C"}\nprint({"city": "北京", **w})\n'),
    'comp': ('h.py', 'orders = [{"name": "奶茶", "qty": 2}, {"name": "咖啡", "qty": 1}, {"name": "果汁", "qty": 3}]\nprint([it["name"] for it in orders if it["qty"] > 1])\n'),
}
RUNS = HERE / 'runs.json'
if '--record' in sys.argv or not RUNS.exists():
    assert sys.version_info >= (3, 13), '录报错要 Python 3.13 以上（更早的版本报错里没有 ~~^^ 那一行）'
    rec = {'python': '.'.join(map(str, sys.version_info[:3])), 'node': subprocess.run(['node', '--version'], capture_output=True, text=True).stdout.strip().lstrip('v'), 'out': {}}
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d).resolve()
        for k, (fn, src) in PROGS.items():
            (d / fn).write_text(src, encoding='utf-8')
            r = subprocess.run([sys.executable if fn.endswith('.py') else 'node', str(d / fn)], capture_output=True, text=True, cwd=d)
            rec['out'][k] = {'src': src, 'out': r.stdout.replace(str(d) + '/', HOME), 'err': r.stderr.replace(str(d) + '/', HOME), 'code': r.returncode}
    RUNS.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')
REC = json.loads(RUNS.read_text(encoding='utf-8'))
for k, (_, src) in PROGS.items(): assert REC['out'][k]['src'] == src, f'{k} 的源码改过了：加 --record 重跑一次'
out = lambda k: (REC['out'][k]['out'] + REC['out'][k]['err']).rstrip('\n')
assert out('order') == '61' and out('two') == '39' and out('js') == '61' and out('while') == '3 69'

# ———— 第二部分：用 Python 自己的跟踪功能，记下走过的每一步 ————
def steps(src):
    """一步 = 执行一句话；第 1–5 行是一句话，算一步；从函数回到第 15 行，另算一步。
    返回 [[行, 在不在函数里面, 走完这一步之后函数里面的变量]] 和打印出来的字。"""
    ev = []
    def tr(f, e, a):
        if f.f_code.co_filename != 'order.py': return None
        inside = f.f_code.co_name == 'total'; ln = 1 if not inside and f.f_lineno <= 5 else f.f_lineno
        now = {k: v for k, v in f.f_locals.items() if k != 'items'} if inside else {}
        if inside and ev[-1][1]: ev[-1][2] = now            # 走到下一句时的变量，就是上一句走完之后的变量
        if e == 'line' and not (ev and ev[-1][0] == ln == 1): ev.append([ln, inside, now])
        if e == 'return' and inside: ev.append([f.f_back.f_lineno, False, {}])
        return tr
    so, buf = sys.stdout, io.StringIO(); code = compile(src, 'order.py', 'exec')
    sys.stdout = buf; sys.settrace(tr)
    try: exec(code, {})
    finally: sys.settrace(None); sys.stdout = so
    return ev, buf.getvalue().strip()
ST, printed = steps(ORDER)
assert printed == '61' and len(ST) == 15, (printed, len(ST))
ST2, p2 = steps(drop(ORDER, 4)); assert p2 == '39' and len(ST2) == 12
S_AFTER = [r[2].get('s') for r in ST if r[0] == 10]
assert S_AFTER == [24, 39, 69]
ns = {}; exec(ORDER.split('\n\n')[0], ns); ORD = ns['orders']

# ———— 第三部分：Agent Loop 那一讲的循环，一个字不改地跑 ————
AGENT = '''messages = [{"role": "user", "content": "北京和上海现在哪个更热？"}]    # ①

while True:
    out = client.messages.create(    # ②
        model="claude-sonnet-5-6", max_tokens=1024,
        tools=TOOLS, messages=messages)
    messages.append({"role": "assistant", "content": out.content})    # ③
    if out.stop_reason != "tool_use":    # ④
        break
    results = []
    for block in out.content:    # ⑤
        if block.type == "tool_use":
            text = run_tool(block.name, block.input)
            results.append({"type": "tool_result",
                            "tool_use_id": block.id, "content": text})
    messages.append({"role": "user", "content": results})    # ⑥

print(out.content[-1].text)
'''
other = ROOT / 'labs-src/agent-loop/toy.py'
if other.exists(): assert "CODE_LOOP = '''" + AGENT + "'''" in other.read_text(encoding='utf-8'), 'Agent Loop 那一讲的代码改过了，这里要跟着改'
WX = {'北京': (19, '小雨', 86), '上海': (24, '多云', 71)}
class Fake:
    """假模型：问题里还缺哪个城市的气温，就写一张查它的便条；都有了就回答。"""
    def __init__(self, cities): self.cities, self.messages, self.log = cities, self, []
    def create(self, model, max_tokens, tools, messages):
        done = sum(len(m['content']) for m in messages if m['role'] == 'user' and isinstance(m['content'], list))
        self.log.append(len(messages)); NS = types.SimpleNamespace
        if done < len(self.cities):
            return NS(stop_reason='tool_use', content=[NS(type='tool_use', id=f'toolu_0{done+1}', name='get_weather', input={'city': self.cities[done]})])
        txt = '上海更热：上海 24 ℃，北京 19 ℃，高 5 ℃。' if len(self.cities) == 2 else '标准大气压下是 100 ℃。'
        return NS(stop_reason='end_turn', content=[NS(type='text', text=txt)])
def run_tool(name, args):
    t, c, h = WX[args['city']]
    return json.dumps({'city': args['city'], 'temperature': t, 'unit': 'C', 'condition': c, 'humidity': h}, ensure_ascii=False)
def agent(cities):
    cl = Fake(cities); g = {'client': cl, 'TOOLS': [], 'run_tool': run_tool}; buf = io.StringIO()
    so = sys.stdout; sys.stdout = buf
    try: exec(AGENT, g)
    finally: sys.stdout = so
    return cl.log, g['messages'], buf.getvalue().strip()
SENT, MSGS, ANS = agent(['北京', '上海'])
assert SENT == [1, 3, 5] and len(MSGS) == 6
SENT0, MSGS0, ANS0 = agent([]); assert SENT0 == [1] and len(MSGS0) == 2

# ———— 文中用到的字 ————
num = lambda src: '\n'.join(f'{i+1:>2}  {l}'.rstrip() for i, l in enumerate(src.rstrip('\n').split('\n')))
N = {'order': num(ORDER), 'order_js': num(ORDER_JS), 'while': num(WHILE), 'agent': num(AGENT),
     'python': '.'.join(REC['python'].split('.')[:2]), 'node': REC['node'].split('.')[0], 'nsteps': str(len(ST)), 'nsteps2': str(len(ST2)), 'ans': ANS, 'ans0': ANS0,
     'try_tail': '\n'.join(f'{i+1:>2}  {l}' for i, l in enumerate(TRY.rstrip('\n').split('\n')) if i >= 14)}
for k in REC['out']: N['out_' + k] = out(k)
for k in ('key', 'index', 'name', 'type', 'indent', 'datakey'): N['last_' + k] = out(k).split('\n')[-1]
assert out('noret') == 'None' and out('peek') == '24\n39\n69\n61' and N['last_key'] == "KeyError: 'prise'"
sums = [o['price'] * o['qty'] for o in ORD]; cum = [sum(sums[:i + 1]) for i in range(3)]
assert cum == S_AFTER and cum[-1] - 8 == 61
WHAT = {1: '`orders` 贴到整张单子上', 7: '记下 `total` 这个函数，里面一行都不跑', 8: '`s` 贴到 0 上', 11: '69 够 60，成立', 12: '减 8', 13: '交回 61，离开函数'}
rows, seen9, prev = [], 0, 0
for i, (ln, ins, v) in enumerate(ST):
    if ln == 9: seen9 += 1; w = f'`it` 贴到「{ORD[seen9-1]["name"]}」那个字典上' if seen9 <= 3 else '没有下一样了，循环结束'
    elif ln == 10: o = ORD[seen9 - 1]; w = f'${prev} + {o["price"]} \\times {o["qty"]} = {v["s"]}$'
    elif ln == 15: w = '要打印 `total(orders)`，先得算出它，于是进入函数' if i < 10 else '拿着 61 回到这里，打印出来'
    else: w = WHAT[ln]
    if ins: prev = v.get('s', prev)
    no = '<span style="white-space:nowrap">1–5</span>' if ln == 1 else ln
    rows.append(f'| {i+1} | {no} | {w} | {v["s"] if ins else ""} |')
N['walk'] = '\n'.join(rows)

# ———— SVG 小工具：颜色只用 CSS 变量 ————
CW = 0.602                                       # 等宽字体里一个英文字符的宽度（占字号的比例），汉字按 1
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def mw(s, size=15): return sum(size if ord(c) > 0x2e7f else size * CW for c in s)
def mono(x, y, s, col='fg', size=15, anchor='start', weight=None, parts=None):
    """等宽文字；行首空格换算成 x 偏移。parts = {子串: 颜色} 给某几段上色。"""
    ind = len(s) - len(s.lstrip(' ')); x += ind * size * CW if anchor == 'start' else 0; s = s.lstrip(' ')
    body = esc(s)
    for k, c in (parts or {}).items():
        assert k in s, (k, s); body = body.replace(esc(k), f'<tspan {C(c)}>{esc(k)}</tspan>', 1)
    w = f' font-weight="{weight}"' if weight else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{w} style="fill:var(--{col});font-family:var(--mono);white-space:pre">{body}</text>'
def arrow(x1, y1, x2, y2, col, w=2.2, dash=None):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w, dash)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def line(x1, y1, x2, y2, col, w=2, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def rect(x, y, w, h, col, rx=4): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def tag(x, y, name, col='accent', size=16):        # 名字标签：左上角 (x,y)，高 28，返回 (svg, 宽)
    w = mw(name, size) + 20
    return box(x, y, w, 28, col, 2, 14) + mono(x + w/2, y + 19.5, name, col, size, 'middle', 600), w
def val(x, y, s, col='fg', w=56, h=34, sw=1.6, dash=None, size=17):   # 值：方框
    return box(x, y, w, h, col, sw, 5, dash) + mono(x + w/2, y + h/2 + size*0.36, s, col, size, 'middle')
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
figs = {}

# 图 1：名字和值
b = ''
for i, (t1, t2) in enumerate((('s = 0', '名字贴到 0 上'), ('s + 24', '先算右边，得 24'), ('s = s + 24', '再把名字挪过去'))):
    x = 8 + i * 160
    b += mono(x + 72, 22, t1, 'fg', 16, 'middle', 600) + text(x + 72, 46, t2, 'muted', 15, 'middle')
    zx, nx = x + 8, x + 82
    if i == 0: t, w = tag(x + 72 - 14.8, 66, 's'); b += t + arrow(x + 72, 96, x + 72, 128, 'accent') + val(x + 72 - 28, 130, '0')
    if i == 1:
        t, w = tag(zx + 28 - w/2, 66, 's'); b += t + arrow(zx + 28, 96, zx + 28, 128, 'accent') + val(zx, 130, '0') + val(nx, 130, '24', 'warn', sw=2.2)
        b += text(x + 72, 188, '0 + 24 = 24', 'warn', 16, 'middle')
    if i == 2:
        t, w = tag(nx + 28 - w/2, 66, 's'); b += t + arrow(nx + 28, 96, nx + 28, 128, 'accent') + val(zx, 130, '0', 'muted', dash='4 3') + val(nx, 130, '24', 'warn', sw=2.2)
figs['fig1'] = fig(480, 200, '名字 s 先贴在 0 上，算出 24 之后挪到 24 上', b, '图 1　蓝色圆角的是名字，方框是值，橙色是这一步刚出现的。名字从 0 挪到 24，0 没有名字指着它，就没人再用了。')

# 图 2：列表
def cells(x0, y, vals, new=None):
    s = ''
    for i, v in enumerate(vals):
        col = 'warn' if i == new else 'fg'
        s += val(x0 + i*66, y, v, col, 66, 38, 2.2 if i == new else 1.6) + text(x0 + i*66 + 33, y + 60, str(i), 'accent', 16, 'middle')
    return s
P = ['12', '15', '10']
b = mono(8, 24, 'prices = [12, 15, 10]', 'fg', 16)
t, w = tag(8, 50, 'prices'); b += t + arrow(8 + w + 3, 64, 132, 64, 'accent') + cells(136, 45, P) + text(8, 105, '位置', 'accent', 15)
b += mono(8, 152, 'prices.append(8)', 'fg', 16)
t, w = tag(8, 178, 'prices'); b += t + arrow(8 + w + 3, 192, 132, 192, 'accent') + cells(136, 173, P + ['8'], 3) + text(8, 233, '位置', 'accent', 15)
figs['fig2'] = fig(480, 246, '列表 prices 的三个格子和它们的位置，追加之后变成四个格子', b, '图 2　方框下面的蓝色数字是位置，从 0 数起。append 把新的值接在队尾，前面三个的位置都没变。')

# 图 3：字典
b = ''; t, w = tag(8, 58, 'it'); b += t + arrow(8 + w + 3, 72, 88, 72, 'accent')
for i, (k, v) in enumerate((('"name"', '"奶茶"'), ('"price"', '12'), ('"qty"', '2'))):
    y = 12 + i * 40; hot = i == 1
    b += box(92, y, 100, 36, 'warn' if hot else 'line', 2.2 if hot else 1.6, 5) + mono(142, y + 23.5, k, 'warn' if hot else 'accent', 16, 'middle')
    b += box(196, y, 90, 36, 'warn' if hot else 'fg', 2.2 if hot else 1.6, 5) + mono(241, y + 23.5, v, 'warn' if hot else 'fg', 16, 'middle')
b += arrow(290, 70, 326, 70, 'warn') + mono(332, 75.5, 'it["price"]', 'warn', 16) + text(332, 98, '取到 12', 'warn', 16)
figs['fig3'] = fig(480, 136, '一个字典有三栏，按名字 price 取到 12', b, '图 3　左边一列是栏目的名字，右边一列是值。橙色是 <code>it["price"]</code> 走的那一栏。')

# 图 4：列表里装字典
CX = [92, 222, 352]; b = ''
for x, k in zip(CX, ('"name"', '"price"', '"qty"')): b += mono(x + 56, 22, k, 'warn' if 'price' in k else 'accent', 16, 'middle')
for r, o in enumerate(ORD):
    y = 36 + r * 46
    b += mono(20, y + 24, f'[{r}]', 'accent', 16, weight=600 if r == 0 else None)
    for c, (x, v) in enumerate(zip(CX, (f'"{o["name"]}"', str(o['price']), str(o['qty'])))):
        hot = r == 0 and c == 1; b += val(x, y, v, 'warn' if hot else 'fg', 112, 36, 2.6 if hot else 1.4, size=16)
b += box(84, 30, 388, 48, 'accent', 2.4, 8)
b += mono(8, 196, 'orders[0]', 'accent', 16) + text(8 + mw('orders[0]', 16) + 12, 196, '先选中位置 0（蓝框）', 'accent', 16)
b += mono(8, 224, 'orders[0]["price"]', 'fg', 16, parts={'["price"]': 'warn'}) + text(8 + mw('orders[0]["price"]', 16) + 12, 224, '再取 price 那一栏：12', 'warn', 16)
figs['fig4'] = fig(480, 236, '三行三栏的单子，先选行再选栏取到 12', b, '图 4　把 orders 画成一张表：每一行是一个字典，每一栏是一个名字。先看蓝框，再看橙框。')

# 图 5：for 走三圈
b = text(100, 20, 'name', 'muted', 14, 'middle') + text(162, 20, 'price', 'muted', 14, 'middle') + text(216, 20, 'qty', 'muted', 14, 'middle') + text(268, 20, '这一圈算出的 s', 'muted', 14)
p = 0
for r, o in enumerate(ORD):
    y = 32 + r * 52; q = p + o['price'] * o['qty']
    t, w = tag(8, y + 4, 'it'); b += t + arrow(8 + w + 2, y + 18, 66, y + 18, 'accent', 2)
    for x, wd, v in ((70, 60, o['name']), (134, 56, str(o['price'])), (194, 44, str(o['qty']))): b += val(x, y, v, 'fg', wd, 36, 1.4, size=16)
    b += f'<text x="268" y="{y+24}" font-size="18" {C("fg")}><tspan {C("warn" if r else "fg")}>{p}</tspan> + {o["price"]} × {o["qty"]} =</text>' + text(398, y + 24, str(q), 'warn', 18, weight=700)
    if r < 2: b += arrow(396, y + 31, 279, y + 60, 'warn', 1.6)
    p = q
figs['fig5'] = fig(480, 178, '循环三圈，it 依次指向三行，s 依次变成 24、39、69', b, '图 5　<code>it</code> 一圈往下挪一行。橙色箭头：这一圈算出的 s，是下一圈的起点。')

# 图 6：缩进
SRC = ORDER.split('\n'); b = ''; sz = 14; gx = 40
for i in range(7, 14):
    y = 26 + (i - 7) * 30; b += text(26, y, str(i), 'muted', 14, 'end') + mono(gx, y, SRC[i-1], 'fg', sz)
ch = sz * CW
b += box(gx + 4*ch - 7, 36, 400 - (gx + 4*ch - 7), 182, 'accent', 1.8) + box(gx + 8*ch - 6, 96, 392 - (gx + 8*ch - 6), 28, 'warn', 1.8) + box(gx + 8*ch - 6, 156, 392 - (gx + 8*ch - 6), 28, 'warn', 1.8)
b += text(408, 56, 'total 管', 'accent', 15) + text(408, 115, 'for 管', 'warn', 15) + text(408, 175, 'if 管', 'warn', 15)
figs['fig6'] = fig(480, 226, '第 8 到 13 行归函数管，第 10 行归 for 管，第 12 行归 if 管', b, '图 6　往里缩一层，就归上面带冒号的那一行管。蓝框是函数的一段，两个橙框分别是 for 和 if 的一段。')

# 图 7：if 的两条路
def fork(x, s0, ok):
    s1 = s0 - 8 if ok else s0; ys = (58, 110, 162); o = text(x + 104, 22, f's 是 {s0}', 'fg', 16, 'middle', weight=600)
    for y, l, on in zip(ys, ('if s >= 60:', '    s = s - 8', 'return s'), (True, ok, True)):
        o += box(x + 34, y - 21, 172, 32, 'line' if not on else 'fg', 1.4, 5, None if on else '4 3') + mono(x + 44, y, l, 'fg' if on else 'muted', 15)
    if ok: o += arrow(x + 120, 70, x + 120, 88, 'warn') + arrow(x + 120, 122, x + 120, 140, 'warn') + text(x + 130, 84, '成立', 'warn', 15) + text(x + 130, 136, f's 变成 {s1}', 'warn', 15)
    else: o += line(x + 34, 53, x + 14, 53, 'warn', 2.2) + line(x + 14, 53, x + 14, 157, 'warn', 2.2) + arrow(x + 14, 157, x + 33, 157, 'warn') + text(x + 130, 84, '不成立', 'warn', 15) + text(x + 130, 136, '跳过', 'muted', 15)
    return o + arrow(x + 120, 174, x + 120, 196, 'ok') + text(x + 120, 215, f'交回 {s1}', 'ok', 16, 'middle')
b = fork(8, 69, True) + fork(256, 39, False)
figs['fig7'] = fig(480, 224, '同样三行代码，s 是 69 时减 8，s 是 39 时跳过', b, '图 7　同样三行代码的两种走法，橙色是程序走的路。左边是完整的单子，右边是只买前两样。')

# 图 8：函数里外两间屋子
b = box(8, 8, 150, 226, 'line', 1.6, 10) + box(322, 8, 150, 226, 'line', 1.6, 10) + text(83, 32, '外面', 'muted', 15, 'middle') + text(397, 32, 'total 里面', 'muted', 15, 'middle')
t, w = tag(30, 52, 'orders'); b += t + arrow(30 + w + 2, 66, 180, 82, 'accent')
t, w2 = tag(364, 52, 'items'); b += t + arrow(362, 66, 300, 82, 'accent')
for r, o in enumerate(ORD): b += val(184, 56 + r*30, f'{o["name"]} {o["price"]} {o["qty"]}', 'fg', 112, 28, 1.3, size=14)
b += text(240, 168, '同一张单子', 'muted', 15, 'middle')
t, w = tag(30, 104, 'total'); b += t
t, w = tag(346, 112, 's'); b += t + arrow(346 + w + 2, 126, 402, 126, 'accent') + val(406, 109, '61', 'fg', 46)
t, w = tag(346, 156, 'it'); b += t + arrow(344, 168, 300, 134, 'accent')
b += arrow(396, 206, 104, 206, 'ok') + text(240, 226, 'return s：交回 61', 'ok', 15, 'middle') + mono(20, 211, 'print(…)', 'fg', 15)
figs['fig8'] = fig(480, 242, '函数外面有 orders 和 total，函数里面有 items、s、it，两边指着同一张单子', b, '图 8　快要 <code>return</code> 的那一刻。左边是函数外面的名字，右边是函数里面的名字。<code>orders</code> 和 <code>items</code> 是两个名字，指着同一张单子；<code>it</code> 还指着最后一样。绿色是唯一送出来的东西。')

# 图 9：15 步走过的路
ROWS = [(1, 'orders = […]'), (7, 'def total'), (8, 's = 0'), (9, 'for it in items'), (10, 's = s + …'), (11, 'if s >= 60'), (12, 's = s - 8'), (13, 'return s'), (15, 'print(…)')]
yy = {ln: 24 + i * 29 for i, (ln, _) in enumerate(ROWS)}; X = lambda k: 188 + (k - 1) * 19.9; b = ''
for ln, l in ROWS: b += text(26, yy[ln] + 5, '1–5' if ln == 1 else str(ln), 'muted', 14, 'end') + mono(36, yy[ln] + 5, l, 'fg', 14) + line(180, yy[ln], 474, yy[ln], 'line', 1)
b += f'<polyline points="{" ".join(f"{X(i+1):.1f},{yy[r[0]]}" for i, r in enumerate(ST))}" {S_("warn", 2.2)}/>'
for i, r in enumerate(ST):
    b += f'<circle cx="{X(i+1):.1f}" cy="{yy[r[0]]}" r="5" {C("warn")}/>' + text(X(i+1), yy[15] + 26, str(i+1), 'muted', 13, 'middle')
    if r[0] == 10: b += text(X(i+1), yy[10] + 20, str(r[2]['s']), 'fg', 14, 'middle', weight=700)
    if r[0] == 12: b += text(X(i+1) - 7, yy[12] + 19, str(r[2]['s']), 'fg', 14, 'end', weight=700)
b += text(36, yy[15] + 26, '第几步', 'muted', 13)
figs['fig9'] = fig(480, yy[15] + 36, '横轴是第几步，纵轴是第几行，折线是程序走过的路', b, '图 9　横着看是第几步，竖着看是第几行，橙线是程序走过的路。线旁边的 24、39、69、61 是走完那一步之后的 <code>s</code>。')

# 图 10：while 转到够为止
b = ''; base = 176; sc = 1.9; xs = [100, 200, 300, 400]
b += line(56, base, 470, base, 'line', 1.5); s = 39
for i, x in enumerate(xs):
    hot = s >= 60; h = s * sc; b += rect(x - 26, base - h, 52, h, 'warn' if hot else 'accent', 3) + text(x, base - h/2 + 6, str(s), 'paper', 18, 'middle', weight=600)
    b += text(x, base + 22, f'第 {i+1} 圈', 'fg', 15, 'middle') + text(x, base + 43, 'break' if hot else '不够，加 10', 'warn' if hot else 'muted', 15, 'middle'); s += 10
b += line(56, base - 60*sc, 470, base - 60*sc, 'fg', 1.5, '5 4') + text(50, base - 60*sc + 5, '60', 'fg', 16, 'end') + text(50, base + 5, '0', 'muted', 14, 'end')
figs['fig10'] = fig(480, base + 52, '每圈开头检查 s，39、49、59 都不够 60，69 够了就跳出', b, '图 10　每一圈走到 <code>if</code> 时 s 是多少，虚线是 60。前三圈不够，第 4 圈够了，跳出循环。')

# 图 11：报错的三段
Z = [('③', '谁叫它来的', ['File "order.py", line 15, in <module>', '  print(total(orders))'], 'fg', {'line 15': 'accent'}),
     ('②', '停在哪一行', ['File "order.py", line 10, in total', '  s = s + it["prise"] * it["qty"]'], 'warn', {'line 10': 'warn'}),
     ('①', '出了什么错', ["KeyError: 'prise'"], 'warn', {'KeyError': 'warn'})]
b = ''; y = 8
for n, lab, ls, col, parts in Z:
    h = 14 + 25 * len(ls); hot = n == '①'
    b += box(32, y, 330, h, 'warn' if hot else 'line', 2.4 if hot else 1.6, 6)
    for i, l in enumerate(ls): b += mono(42, y + 24 + i * 25, l, 'fg', 14, parts=parts if i == 0 else ({'"prise"': 'warn'} if 'prise' in l else None))
    b += text(372, y + h/2 + 6, n + ' ' + lab, 'warn' if hot else 'fg', 15); y += h + 10
b += arrow(17, y - 14, 17, 14, 'warn', 2.6)
figs['fig11'] = fig(480, y, '报错分三段，从最后一行往上读', b, '图 11　报错从下往上读（左边的箭头）。① 先看出了什么错，② 再看停在哪一行，③ 需要时再看是谁调用了它。')

# 图 12：缩进与花括号
b = text(8, 22, 'Python：缩进说明归谁管', 'fg', 15, weight=600); PY = SRC[8:10]; JS = [l[2:] for l in ORDER_JS.split('\n')[8:11]]
PY = [l[4:] for l in PY]; ch = 15 * CW
b += rect(16, 62, 4*ch, 24, 'accent-soft', 2)
for i, l in enumerate(PY): b += mono(16, 50 + i*30, l, 'fg', 15, parts={':': 'warn'} if i == 0 else None)
b += text(8, 124, 'JavaScript：花括号说明归谁管', 'fg', 15, weight=600)
for i, l in enumerate(JS): b += mono(16, 152 + i*30, l, 'fg', 15, parts={'{': 'warn'} if i == 0 else ({'}': 'warn'} if l.strip() == '}' else None), weight=None)
figs['fig12'] = fig(480, 224, '同一个循环，Python 用缩进，JavaScript 用花括号', b, '图 12　同一个循环的两种写法。Python 看蓝色的缩进，JavaScript 看橙色的一对花括号。')

# 图 13：messages 每圈多几条
KIND = {'q': ('问题', 'fg'), 'm': ('模型回复', 'accent'), 't': ('工具结果', 'ok')}
seq = ['q'] + ['m' if m['role'] == 'assistant' else 't' for m in MSGS[1:]]
cols = [('开始', 1, 0), ('第 1 圈后', 3, 1), ('第 2 圈后', 5, 3), ('第 3 圈后', 6, 5)]; b = ''
for i, (lab, n, old) in enumerate(cols):
    x = 12 + i * 118
    for j in range(n):
        nm, col = KIND[seq[j]]; y = 56 + j * 31; new = j >= old
        b += box(x, y, 102, 26, col if new else 'line', 2.2 if new else 1.4, 5) + text(x + 51, y + 18.5, nm, col if new else 'muted', 14, 'middle')
    b += text(x + 51, 20, lab, 'fg', 15, 'middle') + text(x + 51, 42, f'{n} 条', 'fg', 15, 'middle', weight=600)
figs['fig13'] = fig(480, 246, 'messages 从 1 条变成 3 条、5 条、6 条', b, '图 13　messages 里有几条，从上往下排，新的接在最下面。彩色的是这一圈新加的：蓝色是模型的回复，绿色是工具的结果。最后一圈只加了一条。')

# ———— 输出 ————
ERR = {k: {'src': PROGS[k][1].rstrip('\n'), 'err': REC['out'][k]['err'].rstrip('\n')} for k in ('key', 'type', 'index', 'name', 'indent')}
toy = {'order': ORDER.rstrip('\n'), 'js': ORDER_JS.rstrip('\n'), 'agent': AGENT.rstrip('\n'), 'orders': ORD, 'steps': [[r[0], r[2].get('s')] for r in ST],
       'errs': ERR, 'python': N['python']}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
LAB = ROOT / 'public/labs/reading-code/index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    js = json.dumps(toy, ensure_ascii=False).replace('</', '<\\/')
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + js + '/*END*/', lab, flags=re.S), encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), set(figs) ^ used
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
(ROOT / 'src/content/blog/reading-code.md').write_text(src, encoding='utf-8')
print(N['walk']); print({k: out(k) for k in PROGS})
