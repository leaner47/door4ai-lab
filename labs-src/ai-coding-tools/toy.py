"""《AI 写代码是怎么回事》的贯穿算例：一个小仓库 demo，两个文件，一个算错的平均分。
运行：python3 labs-src/ai-coding-tools/toy.py（需要本机有 git 和 Node.js；不联网，不读写全局 git 配置）
  → 在临时目录里真的跑一遍：node test.js、git commit、git diff、git restore，记下每条命令的输出（{{out:名字}}）
  → 用 hashlib 另算一遍提交编号，和 git 给出的逐个相等
  → 算 LCS 表格，画全部分镜图（{{figN}}），填好文中数字（{{n:名字}}），生成 src/content/blog/ai-coding-tools.md
  → 把同一份代码和提交写进实验页的 /*TOY*/…/*END*/，再调 verify.mjs 核对：实验页里的 diff、测试输出、提交编号和上面真跑出来的一样
模型说的话是为讲课写的示意；代码、测试输出、diff、提交编号都是跑出来的。
"""
import hashlib, json, math, os, pathlib, re, shutil, subprocess, tempfile
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 一、代码 ————
def score(divisor): return ('export function average(list) {\n  let sum = 0;\n  for (const x of list) sum += x;\n'
                            f'  return sum / {divisor};\n}}\n')
BUG, TRY, FIX = score('2'), score('3'), score('list.length')
COMMENT = '// 平均分\n' + FIX                              # 顺手在最上面多加一行注释
HIGHEST = '\nexport function highest(list) {\n  return Math.max(...list);\n}\n'
MINE = FIX + HIGHEST                                      # 你自己又写了一个函数
AI2 = 'export const average = (list) =>\n  list.reduce((a, b) => a + b) / list.length;\n'   # AI 把 average 写短，顺手删掉 highest
TEST = """import { average } from './score.js';

check([4, 6], 5);
check([3, 5, 4], 4);

function check(list, want) {
  const got = average(list);
  const mark = got === want ? '✓' : '✗';
  console.log(mark, list, '得到', got, '应该是', want);
}
"""
PROMPT = ('score.js 里的 average 算错了：average([3, 5, 4]) 得到 6，应该是 4。请找出原因并修好。只改 score.js，函数名不变，不要引入新的库。'
          '先读文件，告诉我你打算怎么改，我同意后再动手。改完运行 node test.js，两条都通过才算完成。')
VAGUE = '平均分不对，修一下'
MSG = {1: '初版：算平均分', 2: '修复平均分：除以实际个数', 3: '加 highest：最高分'}
T0 = 1796004000                                           # 2026-11-30 10:00:00 +0800；之后每个提交晚 20 min
WHEN = lambda k: T0 + 1200 * (k - 1)
WHO = 'your-name <you@example.com>'

# ———— 二、真跑 ————
W = pathlib.Path(tempfile.mkdtemp(prefix='aidemo-')).resolve()
REPO = W / 'demo'; REPO.mkdir()
ENV = {'PATH': os.environ['PATH'], 'HOME': str(W), 'LC_ALL': 'en_US.UTF-8', 'LANGUAGE': 'en', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': str(W / '.gitconfig'),
       'GIT_PAGER': 'cat', 'GIT_CEILING_DIRECTORIES': str(W), 'NO_COLOR': '1'}
OUT = {}
def sh(cmd, key=None, k=1, ok=True):
    t = f'{WHEN(k)} +0800'
    r = subprocess.run(cmd, shell=True, cwd=REPO, env=ENV | {'GIT_AUTHOR_DATE': t, 'GIT_COMMITTER_DATE': t}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert (r.returncode == 0) == ok, (cmd, r.returncode, r.stdout)
    out = r.stdout.rstrip('\n')
    if key: OUT[key] = {'cmd': cmd, 'out': out}
    return out
def write(s): (REPO / 'score.js').write_text(s, encoding='utf-8')
IDS = {}
sh('git config --global user.name "your-name" && git config --global user.email "you@example.com" && git config --global core.quotepath false')
sh('git init -q -b main')
write(BUG); (REPO / 'test.js').write_text(TEST, encoding='utf-8')
sh('git add score.js test.js && git commit -q -m "' + MSG[1] + '"', k=1); IDS[1] = sh('git rev-parse HEAD')
sh('node test.js', 'test_bug')
write(TRY); sh('node test.js', 'test_try'); sh('git diff', 'diff_try')
write(FIX); sh('node test.js', 'test_fix'); sh('git diff', 'diff_fix')
write(COMMENT); sh('git diff', 'diff_comment')
write(FIX); sh(f'git commit -am "{MSG[2]}"', 'commit2', k=2); IDS[2] = sh('git rev-parse HEAD')
sh('git log --oneline', 'log2')
# 边界：没有人打分
OUT['empty'] = {'cmd': 'average([])', 'out': sh("node --input-type=module -e \"import { average } from './score.js'; console.log(average([]))\"")}
# 编造一个不存在的函数
write(score('0').replace('return sum / 0;', 'return list.average();'))
OUT['fake'] = {'cmd': 'node test.js', 'out': next(l for l in sh('node test.js', ok=False).split('\n') if l.startswith('TypeError'))}
# 路线 B：没存档就让 AI 改
write(MINE); write(AI2)
sh('node test.js', 'b_test'); sh('git diff', 'b_diff'); sh('git restore score.js', 'b_restore'); sh('cat score.js', 'b_cat')
assert (REPO / 'score.js').read_text() == FIX
# 路线 A：先存档
write(MINE); sh(f'git commit -am "{MSG[3]}"', 'a_commit', k=3); IDS[3] = sh('git rev-parse HEAD')
write(AI2); sh('node test.js', 'a_test'); sh('git diff', 'a_diff'); sh('git restore score.js', 'a_restore'); sh('cat score.js', 'a_cat')
assert (REPO / 'score.js').read_text() == MINE
assert OUT['a_test']['out'] == OUT['b_test']['out'] == OUT['test_fix']['out']
OUT['cat_score'] = {'cmd': 'cat score.js', 'out': BUG.rstrip('\n')}; OUT['cat_test'] = {'cmd': 'cat test.js', 'out': TEST.rstrip('\n')}

# 提交编号另算一遍
def obj(kind, body): return hashlib.sha1(kind.encode() + b' ' + str(len(body)).encode() + b'\0' + body).hexdigest()
def tree(files): return obj('tree', b''.join(b'100644 ' + n.encode() + b'\0' + bytes.fromhex(obj('blob', t.encode())) for n, t in sorted(files.items())))
parent = None
for k, src in ((1, BUG), (2, FIX), (3, MINE)):
    a = f'{WHO} {WHEN(k)} +0800'
    text_ = f'tree {tree({"score.js": src, "test.js": TEST})}\n' + (f'parent {parent}\n' if parent else '') + f'author {a}\ncommitter {a}\n\n{MSG[k]}\n'
    parent = obj('commit', text_.encode()); assert parent == IDS[k], (k, parent, IDS[k])

# 从临时目录里把 git / node 版本记下来，给报告用
VER = {'git': sh('git --version').split()[-1], 'node': sh('node --version')}
shutil.rmtree(W)

# ———— 三、LCS ————
def lcs(A, B):
    n, m = len(A), len(B); L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1): L[i][j] = L[i+1][j+1] + 1 if A[i] == B[j] else max(L[i+1][j], L[i][j+1])
    ops, i, j = [], 0, 0
    while i < n or j < m:
        if i < n and j < m and A[i] == B[j]: ops.append((' ', i, j)); i += 1; j += 1
        elif j >= m or (i < n and L[i+1][j] >= L[i][j+1]): ops.append(('-', i, j)); i += 1
        else: ops.append(('+', i, j)); j += 1
    return L, ops
def lines(s): return s.rstrip('\n').split('\n')
A_, B_, Bc = lines(BUG), lines(FIX), lines(COMMENT)
T1, OPS1 = lcs(A_, B_); T2, OPS2 = lcs(A_, Bc)
def pm(ops): return sum(o[0] == '+' for o in ops), sum(o[0] == '-' for o in ops)
ADD1, DEL1 = pm(OPS1); ADD2, DEL2 = pm(OPS2)
SAMEPOS1 = sum(a == b for a, b in zip(A_, B_)); SAMEPOS2 = sum(a == b for a, b in zip(A_, Bc))
assert (len(A_), len(B_), T1[0][0], ADD1, DEL1) == (5, 5, 4, 1, 1) and (len(Bc), T2[0][0], ADD2, DEL2) == (6, 4, 2, 1) and (SAMEPOS1, SAMEPOS2) == (4, 0)
def pmtext(t): b = [l for l in t.split('\n') if not l.startswith(('+++', '---'))]; return sum(l.startswith('+') for l in b), sum(l.startswith('-') for l in b)
for key, want in (('diff_fix', (1, 1)), ('diff_comment', (2, 1)), ('a_diff', (2, 9)), ('b_diff', (2, 5))): assert pmtext(OUT[key]['out']) == want, key
assert 'highest' in OUT['a_diff']['out'] and 'highest' not in OUT['b_diff']['out']

# ———— 四、示意权限规则下，这一次修改要问几次（与实验 02 的规则相同） ————
CALLS = [('读文件', 2, ('auto', 'auto', 'auto')), ('改文件', 2, ('ask', 'auto', 'auto')), ('跑 node test.js', 3, ('ask', 'ask', 'auto'))]
ASKS = [sum(n for _, n, r in CALLS if r[m] == 'ask') for m in range(3)]
NCALL = sum(n for _, n, _ in CALLS)
N = {'n': '5', 'm': '5', 'L': str(T1[0][0]), 'asks0': str(ASKS[0]), 'asks1': str(ASKS[1]), 'asks2': str(ASKS[2]), 'ncall': str(NCALL),
     'c1': IDS[1][:7], 'c2': IDS[2][:7], 'c3': IDS[3][:7], 'prompt': PROMPT, 'vague': VAGUE, 'third': OUT['test_try']['out'].split('得到 ')[1].split(' ')[0]}

exec((HERE / 'figs.py').read_text(encoding='utf-8'))

# ———— 五、写实验页与文章 ————
toy = {'files': {'bug': BUG, 'try': TRY, 'fix': FIX, 'comment': COMMENT, 'mine': MINE, 'test': TEST}, 'msg': MSG, 't0': T0, 'step': 1200, 'who': WHO,
       'ids': IDS, 'prompt': PROMPT, 'vague': VAGUE}
(HERE / 'toy.json').write_text(json.dumps(toy | {'out': OUT, 'ai2': AI2, 'lcs': [T1, T2], 'asks': ASKS}, ensure_ascii=False, indent=1), encoding='utf-8')
LAB = ROOT / 'public/labs/ai-coding-tools/index.html'
lab = LAB.read_text(encoding='utf-8')
if '/*TOY*/' in lab:
    lab = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False).replace('</', '<\\/') + '/*END*/', lab, flags=re.S)
    LAB.write_text(lab, encoding='utf-8')
    r = subprocess.run(['node', str(HERE / 'verify.mjs')], capture_output=True, text=True); assert not r.returncode, r.stdout + r.stderr
    print(r.stdout.strip())
else: print('!! 实验页里还没有 TOY 标记')
SRC = HERE / 'article.src.md'
if SRC.exists():
    raw = src = SRC.read_text(encoding='utf-8')
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
    src = re.sub(r'\{\{out:([a-z0-9_+]+)\}\}', lambda m: '\n'.join('$ ' + OUT[k]['cmd'] + ('\n' + OUT[k]['out'] if OUT[k]['out'] else '') for k in m.group(1).split('+')), src)
    src = re.sub(r'\{\{only:([a-z0-9_]+)\}\}', lambda m: OUT[m.group(1)]['out'], src)
    left = re.findall(r'\{\{[^}]*\}\}', src); assert not left, left
    order = re.findall(r'\{\{(fig\d+)\}\}', raw); assert order == [f'fig{i}' for i in range(1, len(figs) + 1)], ('图没用全或顺序不对', order)
    (ROOT / 'src/content/blog/ai-coding-tools.md').write_text(src, encoding='utf-8')
if os.environ.get('FIGS'): pathlib.Path(os.environ['FIGS']).write_text(json.dumps(figs, ensure_ascii=False), encoding='utf-8')
print(json.dumps(N, ensure_ascii=False), VER)
for r in T1: print(r)
for r in T2: print(r)
