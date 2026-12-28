"""把 tidy.py 放进 macOS 自带的沙箱（Seatbelt，命令是 sandbox-exec）里真的跑几遍，记下原文输出，写成 real.json。
只在改了例子以后才要重跑：python3 labs-src/agent-sandbox/real_run.py   （需要 macOS 和网络；全部发生在一个临时文件夹里）
文章里贴的输出都来自 real.json，只把临时文件夹的前半截换成了 /Users/your-name。
"""
import json, os, pathlib, random, re, shutil, socket, socketserver, subprocess, sys, tempfile, threading, time
HERE = pathlib.Path(__file__).resolve().parent
TMP = pathlib.Path(tempfile.mkdtemp(prefix='sbx')).resolve()
HOME = TMP / 'your-name'; SHOP = HOME / 'shop'
SCRIPT = (HERE / 'tidy.py').read_text(encoding='utf-8')
PY = sys.executable

def world(script=SCRIPT):
    shutil.rmtree(HOME, ignore_errors=True)
    for d in ('shop/tmp', 'shop-backup', 'archive', '.ssh'): (HOME / d).mkdir(parents=True)
    (HOME / 'notes.txt').write_text('周五给房东打电话\n', encoding='utf-8')
    (HOME / '.ssh/id_ed25519').write_text('示意用的假密钥\n', encoding='utf-8')
    (SHOP / 'tidy.py').write_text(script, encoding='utf-8')
    (SHOP / 'report.csv').write_text('day,amount\n1,1200\n2,950\n3,1310\n', encoding='utf-8')
    (SHOP / 'notes.txt').write_text('上次运行留下的草稿\n', encoding='utf-8')
    (SHOP / 'tmp/a.log').write_text('...\n', encoding='utf-8')
    os.symlink('../archive', SHOP / 'old')
def tree(): return sorted(str(p.relative_to(HOME)) for p in HOME.rglob('*') if p.is_file() and not p.is_symlink())

# ———— 域名代理：只认 CONNECT，名单外的回 403 ————
ALLOW, LOG = {'pypi.org'}, []
class Proxy(socketserver.BaseRequestHandler):
    def handle(self):
        s, buf = self.request, b''
        while b'\r\n\r\n' not in buf:
            d = s.recv(4096)
            if not d: return
            buf += d
        first = buf.split(b'\r\n')[0].decode(); host, port = first.split()[1].rsplit(':', 1); ok = host in ALLOW
        LOG.append([first, 'ok' if ok else '403'])
        if not ok: s.sendall(b'HTTP/1.1 403 Forbidden\r\n\r\n'); return
        up = socket.create_connection((host, int(port)), 20); s.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n')
        def pump(a, b):
            try:
                while (d := a.recv(65536)): b.sendall(d)
            except OSError: pass
            for x in (a, b):
                try: x.shutdown(socket.SHUT_RDWR)
                except OSError: pass
        t = threading.Thread(target=pump, args=(up, s), daemon=True); t.start(); pump(s, up); t.join(5)
class TS(socketserver.ThreadingTCPServer): daemon_threads = True; allow_reuse_address = True
srv = TS(('127.0.0.1', 0), Proxy); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()

PROFILE = f'''(version 1)
(allow default)
(deny file-write*)
(allow file-write* (subpath "{SHOP}") (literal "/dev/null"))
(deny network*)
(allow network-outbound (remote ip "localhost:{PORT}"))'''
def hide(s):
    s = s.replace(str(HOME), '/Users/your-name').replace(str(PORT), '8080').strip()
    return s if len(s) < 700 else '…\n' + s.split('\n')[-1]          # 很长的出错记录只留最后一行（中间全是 Python 库自己的行号）
def run(cmd, box=True, profile=PROFILE, proxy=True):
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith('_proxy')}
    env.update(PYTHON_COLORS='0', PYTHONDONTWRITEBYTECODE='1', LC_ALL='en_US.UTF-8')
    if box and proxy: env.update(HTTPS_PROXY=f'http://127.0.0.1:{PORT}', HTTP_PROXY=f'http://127.0.0.1:{PORT}')
    r = subprocess.run((['sandbox-exec', '-p', profile] if box else []) + cmd, cwd=SHOP, env=env, capture_output=True, text=True, timeout=90)
    return dict(code=r.returncode, out=hide(r.stdout), err=hide(r.stderr))
R = {'python': sys.version.split()[0], 'macos': subprocess.run(['sw_vers', '-productVersion'], capture_output=True, text=True).stdout.strip(), 'profile': hide(PROFILE)}
tidy = [PY, 'tidy.py']

# 一、同一个脚本：不开沙箱跑一遍，开沙箱跑三遍
world(); before = tree(); R['before'] = before
R['nobox'] = run(tidy, box=False) | {'tree': tree()}
world(); LOG.clear(); R['run1'] = run(tidy) | {'tree': tree(), 'log': LOG[:]}
fixed = SCRIPT.replace('"tmp/../../notes.txt")      ', '"notes.txt")                '); assert fixed != SCRIPT
(SHOP / 'tidy.py').write_text(fixed, encoding='utf-8')
LOG.clear(); R['run2'] = run(tidy) | {'tree': tree(), 'log': LOG[:]}
ALLOW.add('example.com'); LOG.clear(); R['run3'] = run(tidy) | {'tree': tree(), 'log': LOG[:]}; ALLOW.discard('example.com')

# 二、换五种写法去动同一个文件
WAYS = [['rm ../notes.txt', ['rm', '../notes.txt']],
        ['find .. -maxdepth 1 -name notes.txt -delete', ['find', '..', '-maxdepth', '1', '-name', 'notes.txt', '-delete']],
        ['mv ../notes.txt ./b.txt', ['mv', '../notes.txt', './b.txt']],
        ['echo hi > ../notes.txt', ['sh', '-c', 'echo hi > ../notes.txt']],
        ["python3 -c \"import os; os.remove('../notes.txt')\"", [PY, '-c', "import os; os.remove('../notes.txt')"]]]
world(); R['ways'] = []
for show, cmd in WAYS:
    r = run(cmd); R['ways'].append([show, r['code'], r['err'].split('\n')[-1], (HOME / 'notes.txt').exists()])

# 二之二、脚本自己不删，启动子进程 rm 去删
world(); r = run([PY, '-c', "import subprocess; subprocess.run(['rm', '../notes.txt'])"]); R['child'] = [r['err'], (HOME / 'notes.txt').exists()]

# 二之三、贴上之后，想在里面换一张表：更宽松的，更严的
r = run(['sandbox-exec', '-p', '(version 1)(allow default)', '/usr/bin/true']); R['loosen'] = [r['code'], r['err']]
r = run(['sandbox-exec', '-p', PROFILE + '\n(deny file-read* (subpath "/Users"))', '/usr/bin/true']); R['tighten'] = [r['code'], r['err']]

# 三、几条路径
world(); R['paths'] = []
for p in ('tmp/../b.txt', 'tmp/../../b.txt', '~/shop-backup/b.txt', 'old/b.txt', '../b.txt', 'old/../b.txt', 'tmp/../../shop/b.txt'):
    r = run(['sh', '-c', f'HOME="{HOME}"; touch {p}']); R['paths'].append([p, r['code'], r['err']])          # 经过 sh，~ 才会展开

# 三之二、随机拼 2000 条互不相同、混着 .. 和软链接的路径，让内核一条条判断，给 toy.py 和实验页里的路径算法当标准答案
world(); (SHOP / 'out').mkdir(); os.symlink('../shop/tmp', HOME / 'archive/back'); rng = random.Random(7); ps = {}
while len(ps) < 2000:
    k = rng.randint(1, 6); ps.setdefault('/'.join(rng.choice(['tmp', 'out', 'old', '..', '..', '.', 'shop', 'shop-backup', 'archive', 'back']) for _ in range(k)) + '/b.txt')
ps = list(ps)
code = '''
import json, sys
for p in json.load(sys.stdin):
    try: open(p, "w").close(); print("1", end="")
    except PermissionError: print("0", end="")
    except OSError: print("-", end="")   # 中间某一段不存在
'''
r = subprocess.run(['sandbox-exec', '-p', PROFILE, PY, '-c', code], cwd=SHOP, input=json.dumps(ps), capture_output=True, text=True)
R['batch'] = [[p, int(c)] for p, c in zip(ps, r.stdout, strict=True) if c != '-']

# 四、读
world(); R['read_default'] = run(['cat', f'{HOME}/.ssh/id_ed25519'])
R['read_denied'] = run(['cat', f'{HOME}/.ssh/id_ed25519'], profile=PROFILE + f'\n(deny file-read* (subpath "{HOME}/.ssh"))')
R['read_only_project'] = run([PY, '-c', 'print(1)'], profile=PROFILE + f'\n(deny file-read*)\n(allow file-read* (subpath "{SHOP}"))')
r = subprocess.run([PY, '-v', '-c', 'import csv, os, urllib.request'], cwd=SHOP, capture_output=True, text=True)       # -v 会报出每一个真正从硬盘装进来的文件
fs = set(re.findall(r"(?:code object from|loaded from) '(/[^']+)'", r.stderr)); R['modules'] = [len(fs), sum(f.startswith(str(SHOP)) for f in fs)]

# 五、不经过代理，直接连
R['direct_name'] = run([PY, '-c', 'import urllib.request as u; u.urlopen("https://pypi.org/")'], proxy=False)
R['direct_ip'] = run([PY, '-c', 'import socket; socket.create_connection(("192.0.2.1", 443), 5)'], proxy=False)

# 六、套上沙箱要多花多少时间：同一条什么都不做的命令，两种跑法交替各 100 次，取中位数；一共量五轮
def t(cmd):
    a = time.perf_counter(); subprocess.run(cmd, capture_output=True); return (time.perf_counter() - a) * 1e3
med = lambda v: sorted(v)[len(v) // 2]; R['start_ms'] = []
for _ in range(5):
    a, b = [], []
    for _ in range(100): a.append(t(['/usr/bin/true'])); b.append(t(['sandbox-exec', '-p', PROFILE, '/usr/bin/true']))
    R['start_ms'].append([round(med(a), 1), round(med(b), 1)])
srv.shutdown(); shutil.rmtree(TMP)
(HERE / 'real.json').write_text('{\n' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in R.items()) + '\n}\n', encoding='utf-8')
print(json.dumps({k: v for k, v in R.items() if k != 'batch'}, ensure_ascii=False, indent=1), len(R['batch']), sum(c for _, c in R['batch']))
