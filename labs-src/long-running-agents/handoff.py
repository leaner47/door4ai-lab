"""三样交接物的真实内容，和一次真的接力：在临时目录里建一个 Git 仓库，按三个窗口的顺序写代码、跑检查、改清单、提交，记下每条命令的真实输出。
「模型」是写死的剧本（每个窗口做哪几项、写出哪一版代码事先定好），其余都真的执行：git、node check.mjs、改清单的检查。"""
import json, os, pathlib, shutil, subprocess, tempfile
HERE = pathlib.Path(__file__).resolve().parent

FEATURES = [
    ('记一笔', ['填日期、金额、分类、备注，点保存', '列表最下面多出这一行，四样都对']),
    ('删一笔', ['连记三笔，删掉第 2 行', '剩下第 1、3 行，顺序不变']),
    ('按月份筛选', ['选 2026-12，只剩 12 月的', '这时删第 1 行，删掉的是屏幕上那一行']),
    ('分类合计', ['记三笔，两笔餐饮、一笔交通', '每一类显示总数，列表顺序不变']),
    ('关掉再打开，账还在', ['记三笔，关掉网页', '重新打开，三笔都在']),
    ('导出 CSV', ['点导出', '用户要求：Excel 能直接打开，中文不乱码']),
]
def feature_list(passed=()):
    return [{'id': i + 1, 'name': n, 'steps': s, 'passes': (i + 1) in passed} for i, (n, s) in enumerate(FEATURES)]
def dump(fl):
    """一项一段，steps 单独成行，方便人看，也方便 git 比较。"""
    out = []
    for f in fl:
        out.append('  {"id": %d, "name": %s, "passes": %s,\n   "steps": [%s,\n             %s]}' % (
            f['id'], json.dumps(f['name'], ensure_ascii=False), json.dumps(f['passes']),
            *[json.dumps(s, ensure_ascii=False) for s in f['steps']]))
    return '[\n' + ',\n'.join(out) + '\n]\n'

GOOD = '''# 进度（收尾时改写，只留现在还成立的）
状态：第 1 到 4 项通过，第 5、6 项没做。
没有改了一半的文件。
下一步：第 5 项，关掉再打开，账还在。

怎么检查：
node check.mjs           查全部
node check.mjs --passed  只查已经通过的

定下来的：金额存成整数，单位是分，
12.80 元存 1280。存小数的话，
0.1 + 0.2 会得到 0.30000000000000004。

试过不行的：删除时把「屏幕上第几行」
当成「账本里第几笔」。筛选以后，
两个对不上，会删错。
'''
BAD = '''今天进展很顺利！记一笔和删除都做好了，
筛选和合计也基本完成了。
代码结构清晰，整体质量不错。
后面继续完善剩下的功能，争取早日上线！
'''

def check_edit(old, new):
    if len(new) != len(old):
        return f"拒绝：原来 {len(old)} 项，现在 {len(new)} 项"
    for a, b in zip(old, new):
        if {**a, "passes": None} != {**b, "passes": None}:
            return f"拒绝：第 {a['id']} 项除了 passes，还改了别的"
    return "可以"

CHECK_TAIL = '''
import fs from 'fs';
const list = JSON.parse(fs.readFileSync('feature_list.json', 'utf8'));
const code = fs.readFileSync('app.js', 'utf8');
const all = new Function(code + CHECKS_SRC + '; return run(CHECKS);')();
const only = process.argv.includes('--passed') ? list.filter(f => f.passes).map(f => f.id) : all.map(r => r.id);
for (const r of all) if (only.includes(r.id)) console.log(`${r.id} ${r.name}  ${r.ok ? '通过' : '没通过：' + r.why}`);
process.exit(all.some(r => only.includes(r.id) && !r.ok) ? 1 : 0);
'''

def versions():
    want = [(0, []), (1, []), (2, []), (2, ['half']), (3, []), (4, ['sort']), (4, []), (5, []), (6, []), (6, ['nosave', 'nobom'])]
    r = subprocess.run(['node', str(HERE / 'build.mjs')], input=json.dumps([{'upto': u, 'flags': f} for u, f in want]), capture_output=True, text=True, check=True)
    return {(u, *f): v for (u, f), v in zip(want, json.loads(r.stdout))}

def relay_run(V):
    """返回 {名字: 命令与输出}。提交时间、作者写死，所以编号每次都一样。"""
    d = pathlib.Path(tempfile.mkdtemp(prefix='ledger-')); O = {}; tick = [0]
    env = {'PATH': os.environ['PATH'], 'HOME': str(d), 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_PAGER': 'cat', 'LC_ALL': 'en_US.UTF-8',
           'GIT_AUTHOR_NAME': 'your-name', 'GIT_AUTHOR_EMAIL': 'you@example.com', 'GIT_COMMITTER_NAME': 'your-name', 'GIT_COMMITTER_EMAIL': 'you@example.com'}
    def sh(cmd, name=None, ok=(0,)):
        t = f'2026-12-28T{9 + tick[0] // 60:02d}:{tick[0] % 60:02d}:00+0800'
        r = subprocess.run(cmd, shell=True, cwd=d, env={**env, 'GIT_AUTHOR_DATE': t, 'GIT_COMMITTER_DATE': t}, capture_output=True, text=True)
        assert r.returncode in ok, (cmd, r.stdout, r.stderr)
        if name: O[name] = f'$ {cmd}\n{r.stdout.rstrip()}'.rstrip()
        return r.stdout
    def put(v): (d / 'app.js').write_text(V[v]['code'], encoding='utf-8')
    def commit(msg, passed=None, files='app.js feature_list.json progress.md'):
        if passed is not None: (d / 'feature_list.json').write_text(dump(feature_list(passed)), encoding='utf-8')
        tick[0] += 20; sh(f'git add {files} && git commit -q -m "{msg}"')
    src = (HERE / 'checks.js').read_text(encoding='utf-8')
    (d / 'check.mjs').write_text('const CHECKS_SRC = ' + json.dumps(src, ensure_ascii=False) + ';' + CHECK_TAIL, encoding='utf-8')
    (d / 'progress.md').write_text('# 进度\n还没开始。\n', encoding='utf-8')
    # 窗口 1
    sh('git init -q -b main'); put((0,)); commit('开工：功能清单、检查脚本、进度文件', (), 'app.js feature_list.json progress.md check.mjs')
    put((1,)); sh('node check.mjs', ok=(0, 1)); commit('第 1 项：记一笔', (1,)); put((2,)); commit('第 2 项：删一笔', (1, 2))
    # 假如断在第 3 项中间
    put((2, 'half')); sh('git log --oneline', 'log2'); sh('git status --short', 'st_half'); sh('node check.mjs --passed', 'ck_half', (1,))
    sh('git restore app.js', 'restore'); sh('git status --short', 'st_clean'); sh('node check.mjs --passed', 'ck_restored')
    # 窗口 2：第 4 项算合计时直接给账本排了序，只查了第 4 项，没发现碰坏了 1、2
    put((3,)); commit('第 3 项：按月份筛选', (1, 2, 3))
    put((4, 'sort')); (d / 'progress.md').write_text(GOOD, encoding='utf-8'); commit('第 4 项：分类合计', (1, 2, 3, 4))
    # 窗口 3 开场
    sh('ls', 'ls'); sh('cat progress.md', 'progress'); sh('git log --oneline', 'log4'); sh('git status --short', 'st4')
    sh('node check.mjs --passed', 'ck4', (1,))
    put((4,)); sh('git diff', 'fixdiff'); sh('node check.mjs --passed', 'ck4b'); commit('修第 1、2 项：算合计前先复制一份再排序')
    put((5,)); commit('第 5 项：关掉再打开，账还在', (1, 2, 3, 4, 5)); put((6,)); commit('第 6 项：导出 CSV', (1, 2, 3, 4, 5, 6))
    sh('node check.mjs', 'ck6'); sh('git log --oneline', 'log6')
    shutil.rmtree(d)
    return O

if __name__ == '__main__':
    V = versions(); O = relay_run(V)
    for k, v in O.items(): print(f'—— {k}\n{v}')
    old = feature_list((1, 2, 3, 4)); a = feature_list((1, 2, 3, 4, 5)); b = old[:5]; c = json.loads(json.dumps(a)); c[4]['steps'][1] = '点保存以后没有报错'
    print([check_edit(old, x) for x in (a, b, c)]); print(dump(old))
