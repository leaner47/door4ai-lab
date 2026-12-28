"""Git 一讲的贯穿算例：同一个仓库 your-name/demo 的 13 个提交。
两条互相独立的路：
  1. model()：只用 hashlib，从文件内容一路算出每个 blob / tree / commit 的哈希；
  2. real()：在临时目录里真的跑一遍 git，记下每条命令和它的输出。
check() 核对两边的哈希逐个相等。不读写任何全局 git 配置（HOME、GIT_CONFIG_* 都指到临时目录），不联网：
GitHub 由临时目录里的一个裸仓库代替，GIT_SSH_COMMAND 指到一个本地小脚本，所以 git@github.com:… 的地址和输出是真实的样子。
"""
import hashlib, os, pathlib, re, shutil, stat, subprocess, tempfile

NAME, MAIL = 'your-name', 'you@example.com'
NAME2, MAIL2 = 'classmate', 'classmate@example.com'
URL = 'git@github.com:your-name/demo.git'
T0 = 1767578400                      # 2026-01-05 10:00:00 +0800，第 1 个提交的时间；之后每个提交晚 10 min
TZ = '+0800'
when = lambda k: T0 + 600 * (k - 1)

# ———— 对象的哈希：类型 + 空格 + 长度 + \0 + 内容，送进 SHA-1 ————
def obj(kind, body): return hashlib.sha1(kind.encode() + b' ' + str(len(body)).encode() + b'\0' + body).hexdigest()
def blob(text): return obj('blob', text.encode())
def tree_body(files): return b''.join(b'100644 ' + n.encode() + b'\0' + bytes.fromhex(blob(t)) for n, t in sorted(files.items()))
def tree(files): return obj('tree', tree_body(files))
def commit_text(tree_id, parents, who, t, msg, committer=None):
    a = f'{who[0]} <{who[1]}> {t} {TZ}'
    c = a if committer is None else f'{committer[0]} <{committer[1]}> {t} {TZ}'
    return f'tree {tree_id}\n' + ''.join(f'parent {p}\n' for p in parents) + f'author {a}\ncommitter {c}\n\n{msg}\n'
def commit(*a, **k): return obj('commit', commit_text(*a, **k).encode())

H1, H2, H4, H8, H12 = 'hello\n', 'hello\nworld\n', 'hello\nGit\n', 'hello\nGit\nbye\n', 'hello\nGit\nsee you\n'
R0 = '# demo\n'
R3 = '# demo\n练习 Git 用的仓库\n'
R5 = R3 + '作者：your-name\n'
R7 = R5 + '用法：打开 helo.txt\n'
R10 = R5 + '用法：打开 hello.txt\n'
R11 = R10.replace('仓库\n', '仓库。\n')
ME, FR = (NAME, MAIL), (NAME2, MAIL2)
# 编号: (父提交, 作者, 说明, 文件)
C = {
    1: ([], ME, '加入 hello.txt', {'hello.txt': H1}),
    2: ([1], ME, '加上第二行 world', {'hello.txt': H2}),
    3: ([2], ME, '加入 README', {'hello.txt': H2, 'README.md': R3}),
    4: ([3], ME, '把 world 换成 Git', {'hello.txt': H4, 'README.md': R3}),
    5: ([3], ME, 'README 写上作者', {'hello.txt': H2, 'README.md': R5}),
    6: ([5, 4], ME, "Merge branch 'greet'", {'hello.txt': H4, 'README.md': R5}),
    7: ([6], FR, 'README 写上用法', {'hello.txt': H4, 'README.md': R7}),
    8: ([6], ME, '加上第三行 bye', {'hello.txt': H8, 'README.md': R5}),
    9: ([8, 7], ME, "Merge branch 'main' of github.com:your-name/demo", {'hello.txt': H8, 'README.md': R7}),
    10: ([9], ME, '修正 README 的文件名', {'hello.txt': H8, 'README.md': R10}),
    11: ([10], ME, '补上句号', {'hello.txt': H8, 'README.md': R11}),
    12: ([9], FR, '把 bye 换成 see you', {'hello.txt': H12, 'README.md': R7}),
    13: ([12, 11], ME, 'Merge pull request #1 from your-name/fix-readme', {'hello.txt': H12, 'README.md': R11}),
}
def model(C=C):
    ids = {}
    for k, (ps, who, msg, files) in C.items():
        ids[k] = commit(tree(files), [ids[p] for p in ps], who, when(k), msg)
    return ids

def real():
    W = pathlib.Path(tempfile.mkdtemp(prefix='gitdemo-')).resolve()
    (W / 'home').mkdir(); (W / 'mate').mkdir(); (W / 'remote/your-name').mkdir(parents=True)
    ssh = W / 'ssh.sh'; ssh.write_text(f'#!/bin/sh\nfor a; do last=$a; done\ncd "{W}/remote" && eval "$last"\n'); ssh.chmod(ssh.stat().st_mode | stat.S_IXUSR)
    base = {'PATH': os.environ['PATH'], 'LC_ALL': 'en_US.UTF-8', 'LANGUAGE': 'en', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_TERMINAL_PROMPT': '0', 'GIT_EDITOR': 'true',
            'GIT_SSH_COMMAND': str(ssh), 'GIT_SSH_VARIANT': 'simple', 'GIT_PAGER': 'cat', 'GIT_CEILING_DIRECTORIES': str(W)}
    envs = {'you': base | {'HOME': str(W / 'home'), 'GIT_CONFIG_GLOBAL': str(W / 'home/.gitconfig')},
            'mate': base | {'HOME': str(W / 'mate'), 'GIT_CONFIG_GLOBAL': str(W / 'mate/.gitconfig')}}
    cwd = {'you': W / 'home', 'mate': W / 'mate'}
    log = {}
    clean = lambda s: (s.replace(str(W / 'home'), '/Users/your-name').replace(str(W / 'mate'), '/Users/classmate').replace(str(W), '').rstrip('\n'))
    def sh(cmd, who='you', k=None, ok=True, at=None, extra=None):
        """跑一条命令；k 是它会产生的提交编号，用来固定时间。"""
        env = dict(envs[who])
        t = f'{when(k or 13)} {TZ}'; env |= {'GIT_AUTHOR_DATE': t, 'GIT_COMMITTER_DATE': t} | (extra or {})
        r = subprocess.run(cmd, shell=True, cwd=at or cwd[who], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        out = clean(r.stdout)
        if ok and r.returncode: raise RuntimeError(f'{cmd}\n{out}')
        if not ok and not r.returncode: raise RuntimeError(f'本应失败却成功了：{cmd}\n{out}')
        return out
    ids = {}
    def rec(key, cmd, **kw):
        log[key] = {'cmd': cmd, 'out': sh(cmd, **kw)}
    def tip(k, ref='HEAD', who='you', at=None): ids[k] = sh(f'git rev-parse {ref}', who=who, at=at)
    demo = W / 'home/demo'
    def put(name, text, who='you'): (cwd[who] / name).write_text(text)
    try:
        log['version'] = sh('git --version')
        sh(f'git config --global user.name "{NAME}"'); sh(f'git config --global user.email "{MAIL}"')
        sh(f'git config --global user.name "{NAME2}"', who='mate'); sh(f'git config --global user.email "{MAIL2}"', who='mate')
        for w in ('you', 'mate'): sh('git config --global log.decorate short', who=w)      # 终端里默认就带 (HEAD -> main)，这里不是终端，要写明
        demo.mkdir(); cwd['you'] = demo
        rec('init', 'git init -b main')
        rec('st0', 'git status')
        sh('echo "hello" > hello.txt'); assert (demo / 'hello.txt').read_text() == H1
        rec('st1', 'git status')
        rec('add1', 'git add hello.txt')
        rec('objs1', 'find .git/objects -type f')
        rec('st2', 'git status')
        rec('c1', f'git commit -m "{C[1][2]}"', k=1); tip(1)
        rec('st3', 'git status')
        put('hello.txt', H2); put('README.md', R0)
        rec('st4', 'git status'); rec('diff4', 'git diff')
        rec('add2', 'git add hello.txt'); rec('st5', 'git status')
        rec('c2', f'git commit -m "{C[2][2]}"', k=2); tip(2)
        rec('st6', 'git status'); rec('log2', 'git log'); rec('log2o', 'git log --oneline')
        c1, c2 = ids[1][:7], ids[2][:7]
        rec('show_old', f'git show {c1}:hello.txt')
        rec('restore_old', f'git restore --source={c1} hello.txt'); rec('cat_old', 'cat hello.txt'); rec('st_old', 'git status --short')
        rec('restore_back', 'git restore hello.txt'); rec('cat_back', 'cat hello.txt')
        # 哈希
        rec('hash_hello', 'echo "hello" | git hash-object --stdin'); rec('hash_Hello', 'echo "Hello" | git hash-object --stdin')
        rec('shasum', "printf 'blob 6\\0hello\\n' | shasum")
        rec('cat_c1', f'git cat-file -p {c1}'); rec('cat_c2', f'git cat-file -p {c2}')
        rec('tree1', f'git cat-file -p {c1}^{{tree}}'); rec('tree2', f'git cat-file -p {c2}^{{tree}}')
        rec('size_c1', f'git cat-file -s {c1}')
        # 分支：快进
        rec('sw_readme', 'git switch -c readme'); rec('br3', 'git branch -v')
        put('README.md', R3); sh('git add README.md')
        rec('c3', f'git commit -m "{C[3][2]}"', k=3); tip(3)
        rec('br3b', 'git branch -v')
        rec('sw_main', 'git switch main'); rec('ls_main', 'ls')
        rec('ff', 'git merge readme'); rec('ls_ff', 'ls'); rec('del_readme', 'git branch -d readme')
        rec('nobj3', 'git count-objects')
        rec('kinds3', "git cat-file --batch-all-objects --batch-check='%(objecttype)' | sort | uniq -c")
        # 分支：分叉与合并
        rec('sw_greet', 'git switch -c greet'); put('hello.txt', H4)
        rec('c4', f'git commit -am "{C[4][2]}"', k=4); tip(4)
        rec('sw_main2', 'git switch main'); put('README.md', R5)
        rec('c5', f'git commit -am "{C[5][2]}"', k=5); tip(5)
        # 冲突：在副本里把第 5 个提交换成「也改 hello.txt 第二行」
        shutil.copytree(demo, W / 'home/clash'); cl = W / 'home/clash'
        sh(f'git reset -q --hard {ids[3]}', at=cl); (cl / 'hello.txt').write_text('hello\neveryone\n')
        sh('git commit -qam "把 world 换成 everyone"', at=cl, k=5)
        rec('clash', 'git merge greet --no-edit', at=cl, ok=False); rec('clash_cat', 'cat hello.txt', at=cl); rec('clash_st', 'git status', at=cl)
        (cl / 'hello.txt').write_text('hello\nGit everyone\n'); sh('git add hello.txt', at=cl); rec('clash_done', 'git commit --no-edit', at=cl, k=6); rec('clash_msg', 'git log -1 --format=%B', at=cl)
        rec('merge', 'git merge greet --no-edit', k=6); tip(6)
        rec('graph6', 'git log --oneline --graph'); rec('cat_c6', 'git cat-file -p HEAD'); rec('del_greet', 'git branch -d greet')
        rec('cat_m1', 'cat hello.txt'); rec('cat_m2', 'cat README.md')
        # 远程
        sh('git init -q --bare -b main remote/your-name/demo.git', at=W)
        rec('remote_add', f'git remote add origin {URL}'); rec('push1', 'git push -u origin main')
        rec('br6', 'git branch -avv')
        rec('clone', f'git clone {URL}', who='mate'); cwd['mate'] = W / 'mate/demo'
        put('README.md', R7, 'mate'); rec('c7', f'git commit -am "{C[7][2]}"', who='mate', k=7); tip(7, who='mate'); rec('push7', 'git push', who='mate')
        put('hello.txt', H8); rec('c8', f'git commit -am "{C[8][2]}"', k=8); tip(8)
        rec('st8', 'git status')
        rec('rejected', 'git push', ok=False)
        rec('fetch', 'git fetch'); rec('st8b', 'git status'); rec('rejected2', 'git push', ok=False)
        rec('pull_bad', 'git pull', ok=False)
        rec('pull', 'git pull --no-rebase --no-edit', k=9); tip(9)
        rec('graph9', 'git log --oneline --graph -5'); rec('push9', 'git push')
        rec('pull_mate', 'git pull', who='mate')
        # Pull Request
        rec('sw_fix', 'git switch -c fix-readme'); put('README.md', R10); rec('diff10', 'git diff')
        rec('c10', f'git commit -am "{C[10][2]}"', k=10); tip(10)
        rec('push10', 'git push -u origin fix-readme')
        put('README.md', R11); rec('c11', f'git commit -am "{C[11][2]}"', k=11); tip(11); rec('push11', 'git push')
        rec('prdiff', 'git diff main...fix-readme')
        put('hello.txt', H12, 'mate'); rec('c12', f'git commit -am "{C[12][2]}"', who='mate', k=12); tip(12, who='mate'); rec('push12', 'git push', who='mate')
        gh = W / 'gh'; sh(f'git clone -q "{W}/remote/your-name/demo.git" gh', at=W)     # GitHub 上点「Merge pull request」：等价于 merge --no-ff
        sh(f'git merge -q --no-ff -m "{C[13][2]}" origin/fix-readme', at=gh, k=13); tip(13, at=gh); sh('git push -q', at=gh)
        rec('sw_main3', 'git switch main'); rec('pull13', 'git pull'); rec('del_fix', 'git branch -d fix-readme')
        rec('del_remote', 'git push origin --delete fix-readme')
        rec('graph13', 'git log --oneline --graph -6'); rec('graphall', 'git log --oneline --graph'); rec('fsck', 'git fsck --strict')
        rec('final_h', 'cat hello.txt'); rec('final_r', 'cat README.md')
    finally:
        shutil.rmtree(W, ignore_errors=True)
    return log, ids

def check():
    m = model(); log, r = real()
    assert m == r, {k: (m[k], r.get(k)) for k in m if m[k] != r.get(k)}
    return m, log

if __name__ == '__main__':
    m, log = check()
    for k, v in log.items():
        print(f'=== {k}'); print(v if isinstance(v, str) else '$ ' + v['cmd'] + '\n' + v['out'])
    for k, h in m.items(): print(k, h, C[k][2])
