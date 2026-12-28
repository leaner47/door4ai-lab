"""拿同一批程序分别交给真的 Python 和实验页里的小解释器（minipy.js），逐个比对输出和报错，一字不差才算过。
运行：python3 labs-src/code-as-action/test_minipy.py"""
import contextlib, io, json, pathlib, subprocess, traceback
HERE = pathlib.Path(__file__).resolve().parent
from toy import TEAM, LIMITS, EXPENSES, PROGRAMS     # noqa: E402  正文用到的程序也在里面
CASES = [v for k, v in PROGRAMS.items() if not k.startswith('remind')]      # 发邮件那两段另外测
CASES = CASES + [
    'print(1 + 2 * 3, 7 / 2, 7 // 2, -7 // 2, -7 % 3, 2 ** 10, 10 / 5)',
    'x = 5\nx += 2\nx *= 3\nprint(x, -x, not x, x > 3 and x < 30, 1 < x <= 21)',
    'a = [3, 1, 2]\na.append(9)\nprint(a, a[0], a[-1], a[1:3], a[::-1], len(a), sum(a), max(a), min(a), sorted(a, reverse=True))',
    'd = {"b": 2, "a": 1}\nd["c"] = [1, "x"]\nprint(d, d["a"], "a" in d, d.get("z", 0), list(d.items()))\nfor k, v in d.items():\n    print(k, v)',
    'print("a,b".split(","), "x".join(["1", "2"]), "abc".upper(), "1,900".replace(",", ""), int("12") + 1, float("1.5"), str(3) + "!")',
    'n = 1234567.891\nprint(f"{n:,.2f} {n:.0f} {5:>4}|{5:<4}|{5:03d} {0.256:.1%} {\'ab\'}")',
    'name = "小陈"\nprint(f"{name} 超 {5600 - 5000} 元", f"{1 + 1}", "a" + "b", "ab" * 2)',
    'def f(a, b=2):\n    return a * b\nprint(f(3), f(3, 4), f(b=5, a=1))',
    'def g(n):\n    if n <= 1:\n        return 1\n    return n * g(n - 1)\nprint(g(10))',
    'print([x * x for x in range(6) if x % 2 == 0], {k: len(k) for k in ["a", "bb"]}, sum(x for x in range(5)))',
    'i = 0\nwhile True:\n    i = i + 1\n    if i == 3:\n        continue\n    if i > 5:\n        break\n    print(i)',
    'for i, (a, b) in enumerate(zip([1, 2], ["x", "y"])):\n    print(i, a, b)',
    'try:\n    print(1 / 0)\nexcept ZeroDivisionError as e:\n    print("出错", e)\nprint("继续")',
    'try:\n    print({"a": 1}["b"])\nexcept KeyError as e:\n    print("没有", e)',
    'team = get_team()\nprint(max(team, key=lambda p: len(p["level"]))["name"], sorted(team, key=lambda p: p["name"])[0])',
    'print(round(2.5), round(3.14159, 2), abs(-3), int(3.9), 1e3, 0.1 + 0.2, 1 == 1.0, None, True)',
    'print("a", "b", sep="-", end="!\\n")\nprint()\nprint("完")',
    'xs = []\nif not xs:\n    print("空")\nelif len(xs) > 1:\n    print("多")\nelse:\n    print("一")',
    'a, b = 1, 2\na, b = b, a\nprint(a, b, (a, b), [(1, "x")], (1,))',
    'big = {}\nfor p in get_team():\n    big.setdefault(p["level"], []).append(p["name"])\nprint(big)',
    'print(any([0, 1]), all([1, 0]), isinstance(3, int), isinstance("3", (int, str)))',
    'x = [1, 2]\ny = x\ny.append(3)\nprint(x, x == [1, 2, 3], 2 in x, 5 not in x)',
    'print("a\\"b", \'c\\\'d\', ["it\'s"])',
    # —— 报错 ——
    'print(foo)', 'x = {"a": 1}\nprint(x["b"])', 'print("a" + 1)', 'print(1 + "a")', 'print([1, 2][5])', 'x = None\nx["a"]', '"abc".foo()',
    'x = 3\nfor i in x:\n    print(i)', 'print(1 / 0)', 'int("1,900")', 'print("a" < 1)', '[1]["a"]', '"abc"["a"]',
    'get_expenses()', 'get_expenses("小林", "Q3")', 'get_team("研发部")', 'a, b = [1]', 'a, b = [1, 2, 3]', 'len(5)', 'sum([1, "2"])', '3()', '{[1]: 2}', 'max([])',
    'def f(x):\n    y = x["k"]\n    return y\nprint("前")\nprint(f({}))',
    'print("先打印一行")\nfor p in get_team():\n    print(p["nmae"])',
    'print("abc"[10])', 'x = 5\nx["a"] = 1', '"%s" - 1', 'None + 1', '-"a"',
]
def get_expenses(name): return json.loads(json.dumps(EXPENSES[name]))
def get_team(): return json.loads(json.dumps(TEAM))
def get_limits(): return json.loads(json.dumps(LIMITS))
def truth(src):
    out = io.StringIO()
    room = {"get_team": get_team, "get_limits": get_limits, "get_expenses": get_expenses}
    with contextlib.redirect_stdout(out):
        try: exec(src, room)
        except Exception: traceback.print_exc(limit=-1, file=out)
    s = out.getvalue()
    if 'Traceback' in s and 'File "<string>"' not in s:                  # 参数个数写错时，真的 Python 也算在 <string> 这一行，limit=-1 正好取到
        raise SystemExit('意外的报错位置：\n' + s)
    return s
JS = '''
const fs = require('fs'); const PY = (0, eval)(fs.readFileSync(process.argv[1], 'utf8') + '\\nPY');
const { cases, team, limits, exp } = JSON.parse(fs.readFileSync(0, 'utf8'));
const T = { get_team: [], get_limits: [], get_expenses: ['name'] };
const X = (n, a) => JSON.parse(JSON.stringify(n === 'get_team' ? team : n === 'get_limits' ? limits : exp[a.name]));
console.log(JSON.stringify(cases.map((c) => PY.runAll(c, T, X).out)));
'''
if __name__ == '__main__':
    r = subprocess.run(['node', '-e', JS, str(HERE / 'minipy.js')], input=json.dumps({"cases": CASES, "team": TEAM, "limits": LIMITS, "exp": EXPENSES}), capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr)
    bad = 0
    for src, got in zip(CASES, json.loads(r.stdout)):
        want = truth(src)
        if got != want: bad += 1; print('—— 不一致 ——\n' + src + '\n[Python]\n' + want + '[小解释器]\n' + got)
    print(f'{len(CASES)} 段程序，{len(CASES) - bad} 段一字不差')
    raise SystemExit(1 if bad else 0)
