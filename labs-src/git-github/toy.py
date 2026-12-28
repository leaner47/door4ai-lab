"""Git 一讲的贯穿算例：文章里的命令输出、哈希、分镜图与实验页共用这一份。
运行：python3 labs-src/git-github/toy.py
  → 真的跑一遍 git（临时目录，不碰全局配置，不联网，见 gitrun.py），并用 hashlib 独立算一遍 13 个提交的哈希，两边必须逐个相等
  → 调 figs.mjs 画图（figs.mjs 又用实验页的迷你 Git 核对一遍哈希）
  → 生成 src/content/blog/git-github.md（把 article.src.md 里的 {{figN}}、{{n:名字}}、{{out:命令}} 填好）
  → 写出 toy.json，并把 core.js 与数据抄进实验页的 CORE、TOY 标记之间
{{out:key}} 是 gitrun.py 里记下的「$ 命令 + 输出」。命令输出随 git 版本可能有细微差别，哈希不会变。
"""
import json, math, pathlib, re, subprocess
import gitrun as g
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

IDS, LOG = g.check()
s7 = {k: v[:7] for k, v in IDS.items()}
TREE = {k: g.tree(c[3]) for k, c in g.C.items()}

# ———— 哈希一节 ————
CONTENT = g.H1.encode(); HEAD = f'blob {len(CONTENT)}\0'.encode()
B_HELLO, B_CAP = g.blob('hello\n'), g.blob('Hello\n')
assert B_HELLO == LOG['hash_hello']['out'] == LOG['shasum']['out'].split()[0] and B_CAP == LOG['hash_Hello']['out']
DIFF = sum(a != b for a, b in zip(B_HELLO, B_CAP))
C1TEXT = g.commit_text(TREE[1], [], g.ME, g.when(1), g.C[1][2])
assert C1TEXT.rstrip('\n') == LOG['cat_c1']['out'] and str(len(C1TEXT.encode())) == LOG['size_c1']['out']

# ———— 把第 1 个提交里的 hello 换成 Hello，其余不动 ————
CA = {k: (ps, who, msg, ({'hello.txt': 'Hello\n'} if k == 1 else files)) for k, (ps, who, msg, files) in g.C.items() if k <= 3}
ALT = g.model(CA); ALT_TREE = {k: g.tree(c[3]) for k, c in CA.items()}
assert ALT_TREE[2] == TREE[2] and ALT_TREE[3] == TREE[3] and ALT_TREE[1] != TREE[1] and all(ALT[k] != IDS[k] for k in ALT)

who = lambda w: 'you' if w == g.ME else 'mate'
toy = {'commits': {k: {'h': IDS[k], 'tree': TREE[k], 'parents': ps, 'who': who(w), 'msg': msg, 'files': files} for k, (ps, w, msg, files) in g.C.items()},
       'alt': {k: {'h': ALT[k], 'tree': ALT_TREE[k]} for k in ALT},
       'out': {k: LOG[k]['out'] for k in ('sw_fix', 'c10', 'push10', 'c11', 'push11', 'sw_main3', 'pull13', 'del_fix', 'del_remote', 'rejected', 'rejected2', 'pull_bad', 'push1', 'diff10', 'prdiff')}}

N = {
    **{f'c{k}': v for k, v in s7.items()}, **{f'C{k}': v for k, v in IDS.items()}, **{f't{k}': v[:7] for k, v in TREE.items()},
    'b1': B_HELLO, 'b1s': B_HELLO[:7], 'bcap': B_CAP, 'bcaps': B_CAP[:7], 'b2s': g.blob(g.H2)[:7],
    'diff': str(DIFF), 'same': str(40 - DIFF), 'len1': str(len(CONTENT)), 'lenh': str(len(HEAD)), 'len13': str(len(CONTENT) + len(HEAD)),
    'c1len': LOG['size_c1']['out'], 'n7': f'{16**7:,}', 'n7yi': f'{16**7/1e8:.1f}', 'n40': f'{16**40/10**48:.2f}', 'exp_same': f'{40/16:.1f}',
    'a1': ALT[1][:7], 'a2': ALT[2][:7], 'a3': ALT[3][:7], 'at1': ALT_TREE[1][:7], 't0': str(g.when(1)), 'gitver': LOG['version'].split()[-1],
}
print(json.dumps(N, ensure_ascii=False))

(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False), encoding='utf-8')
r = subprocess.run(['node', str(HERE / 'figs.mjs')], input=json.dumps(toy, ensure_ascii=False), capture_output=True, text=True)
assert not r.returncode, r.stderr
figs = json.loads(r.stdout)

LAB = ROOT / 'public/labs/git-github/index.html'
lab = LAB.read_text(encoding='utf-8')
core = (HERE / 'core.js').read_text(encoding='utf-8')
lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False).replace('</', '<\\/') + '/*END*/', lab, flags=re.S)
lab2 = re.sub(r'/\*CORE\*/.*?/\*ENDCORE\*/', lambda m: '/*CORE*/\n' + core + '/*ENDCORE*/', lab2, flags=re.S)
if '/*TOY*/' in lab2 and '/*CORE*/' in lab2: LAB.write_text(lab2, encoding='utf-8')
else: print('!! 实验页里没有 TOY / CORE 标记')

SRC = HERE / 'article.src.md'
if SRC.exists():
    src = SRC.read_text(encoding='utf-8')
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
    def shell(m):
        keys = m.group(1).split('+')
        return '\n'.join('$ ' + LOG[k]['cmd'] + ('\n' + LOG[k]['out'] if LOG[k]['out'] else '') for k in keys)
    src = re.sub(r'\{\{out:([a-z0-9_+A-Z]+)\}\}', shell, src)
    left = re.findall(r'\{\{[^}]*\}\}', src); assert not left, left
    used = [f'fig{i}' for i in range(1, len(figs) + 1)]; assert all(SRC.read_text(encoding='utf-8').count('{{' + f + '}}') == 1 for f in used), '有图没用上或用了两次'
    (ROOT / 'src/content/blog/git-github.md').write_text(src, encoding='utf-8')
else:
    (HERE / 'toy.figs.json').write_text(json.dumps(figs, ensure_ascii=False), encoding='utf-8')
