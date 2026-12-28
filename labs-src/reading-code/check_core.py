"""核对实验页里的 Python 小解释器：同一段代码，真的 Python 和页内解释器各跑一遍，输出、走过的行、变量、报错都要一样。
运行：python3 labs-src/reading-code/check_core.py    （要 node；报错的措辞按 Python 3.13 以上核对；「Did you mean …」这半句要用到 Python 全部自带的名字，页内只猜代码里有的，所以不比）
"""
import contextlib, io, json, pathlib, random, re, subprocess, sys, traceback
HERE = pathlib.Path(__file__).resolve().parent
LAB = (HERE.parent.parent / 'public/labs/reading-code/index.html').read_text(encoding='utf-8')
CORE = re.search(r'/\*CORE\*/.*?/\*ENDCORE\*/', LAB, re.S).group(0)
TOY = json.loads((HERE / 'toy.json').read_text(encoding='utf-8')); ORDER = TOY['order']; L = ORDER.split('\n')
def mk(ord_, body=None, need=60, cut=8):
    b = body or L[6:13]
    b = [x.replace('60', str(need)).replace('- 8', f'- {cut}') for x in b]
    return '\n'.join(['orders = ['] + [f'    {{"name": "{n}", "price": {p}, "qty": {q}}},' for n, p, q in ord_] + [']', ''] + b + ['', L[14]])
rnd = random.Random(7); progs = [ORDER] + [e['src'] for e in TOY['errs'].values()]
d, s0, fr, add, iff, cut, ret = L[6:13]; I = '    '
VARS = [[d, s0, fr, add, iff.replace('>=', '>'), cut, ret], [d, fr, I + s0, add, iff, cut, ret], [d, s0, fr, add, I + iff, I + cut, ret], [d, s0, fr, add, iff, cut, I + ret], [d, s0, fr, add, I + ret, iff, cut]]
B = [('奶茶', 12, 2), ('咖啡', 15, 1), ('果汁', 10, 3)]
DATA = [B, B[:2], [('奶茶', 12, 5)], [('奶茶', 12, 5)] + B[1:]]
progs += [mk(x, v) for v in VARS for x in DATA]
progs += [mk([(n, rnd.randrange(100), rnd.randrange(10)) for n, _, _ in B], need=rnd.randrange(300), cut=rnd.randrange(50)) for _ in range(300)]
HEAD = '\n'.join(L[:5]) + '\n'
EXPRS = [f'orders[{i}]["{k}"]' for i in range(-4, 5) for k in ('name', 'price', 'qty', 'prise')] + [f'orders[{i}]' for i in range(-4, 5)] + ['orders', 'orders["price"]', 'orders[0][price]', 'orders[0][0]', 'orders[0]["name"][0]', 'orders[0]["price"][0]',
         'order[0]', 'len(orders)', 'orders[0]["price"] * orders[0]["qty"]', 'orders[1]["price"] >= 15', 'orders[0]["name"] + 1', 'orders[0]["price"] + "1"', 'orders[0]["name"] * 2', 'orders[0].name', 'orders[1]["qty"] == 1 and not orders[0]["qty"] == 1', '(1 + 2) * 3 - 10 // 4 + 7 % 4', 'orders()', '-orders[0]["name"]']
progs += [HEAD + f'print({e})' for e in EXPRS]
progs += ['s = 39\nn = 0\nwhile True:\n    if s >= 60:\n        break\n    s = s + 10\n    n = n + 1\nprint(n, s)', 'x = [12, 15, 10]\nx.append(8)\nprint(x, x[-1], len(x))\nfor i in range(3):\n    if x[i] > 11:\n        print("a", i)\n    else:\n        print("b", i)',
          'a = 3\nb = a\na = a + 1\nprint(a, b)', ORDER + '\nprint(s)', 'x = [1\nprint(x)', 'if 1 == 1\n    print(1)', 'print(1)\n  print(2)']
def real(src):
    ev, buf, err = [], io.StringIO(), None
    def tr(f, e, a):
        if f.f_code.co_filename != 'p.py': return None
        if e == 'line' and f.f_code.co_name == 'total': ev.append([f.f_lineno, {k: v for k, v in f.f_locals.items() if k in ('s', 'it')}])
        return tr
    with contextlib.redirect_stdout(buf):
        try: code = compile(src, 'p.py', 'exec')
        except SyntaxError as x: return {'out': '', 'ev': [], 'err': f'{type(x).__name__}: {x.msg}', 'line': x.lineno}
        sys.settrace(tr)
        try: exec(code, {})
        except Exception as x:
            sys.settrace(None); t = x.__traceback__
            while t.tb_next: t = t.tb_next
            err = [''.join(traceback.TracebackException.from_exception(x).format_exception_only()).strip(), t.tb_lineno]
        finally: sys.settrace(None)
    return {'out': buf.getvalue(), 'ev': ev, 'err': err and err[0], 'line': err and err[1]}
JS = CORE + '''
const S=JSON.parse(require('fs').readFileSync(0,'utf8'));const un=v=>v instanceof Map?Object.fromEntries([...v].map(([k,x])=>[k,un(x)])):v;
console.log(JSON.stringify(S.map(src=>{const r=Py.run(src),ev=[];let prev={};for(const s of r.steps){const f=s.frames[0];if(!f)continue;const now={};for(const[k,v]of f.vars)if(k==='s'||k==='it')now[k]=un(v);if(s.kind!=='call')ev.push([s.line,prev]);prev=now}
return{out:r.out.map(x=>x+'\\n').join(''),ev,err:r.err&&r.err.last,line:r.err&&r.err.line}})))'''
mine = json.loads(subprocess.run(['node', '-e', JS], input=json.dumps(progs), capture_output=True, text=True, check=True).stdout)
cutq = lambda e: e and re.sub(r"\. Did you mean: .*", '', e)
bad = 0
for src, m in zip(progs, mine):
    r = real(src)
    if r['err'] and m['err'] and m['ev'] != r['ev']: r['ev'] = r['ev'][:len(m['ev'])]      # 出错的那一行，真 Python 会先记「走到这一行」
    if (r['out'], cutq(r['err']), r['line']) != (m['out'], cutq(m['err']), m['line']) or r['ev'] != m['ev']:
        bad += 1; print('不一样：', src.split('\n')[-1], '\n  Python', r['out'], r['err'], r['line'], '\n  页内  ', m['out'], m['err'], m['line'])
print(f'{len(progs)} 段代码，{bad} 段不一样'); sys.exit(bool(bad))
