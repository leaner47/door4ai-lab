"""把正文里引用的真实输出重新跑一遍（macOS / Linux，只用标准库）。
运行：python3 labs-src/program-process/real_demo.py
只启动自己的小进程，结束时全部收回；临时文件放系统临时目录。进程编号每次都不同。
"""
import os, signal, socket, subprocess, sys, tempfile, textwrap, time
PY = sys.executable
tmp = tempfile.TemporaryDirectory(); os.chdir(tmp.name)
def put(name, body): open(name, 'w').write(textwrap.dedent(body).lstrip('\n'))
def run(*a, **k): return subprocess.run([PY, *a], capture_output=True, text=True, **k)
def title(s): print('\n## ' + s, flush=True)

put('count.py', '''
    n = 0
    while n < 3:
        n = n + 1
    print(n)
''')
title('count.py 的字节'); raw = open('count.py', 'rb').read(); print(len(raw), '字节；第 1 行', list(raw[:6]))
title('运行 count.py'); print(run('count.py').stdout.strip())

title('ps 看编号和父进程编号')
p = subprocess.Popen([PY, '-c', 'import time; time.sleep(5)']); time.sleep(.3)
print('\n'.join(' '.join(x.split()[:2]) for x in subprocess.run(['ps', '-o', 'pid,ppid,command', '-p', str(p.pid)], capture_output=True, text=True).stdout.splitlines()), '（父进程就是本脚本', os.getpid(), '）'); p.kill(); p.wait()

title('一份变两份：同一个地址，两个值')
put('two.py', '''
    import ctypes, os
    n = ctypes.c_int(0); addr = hex(ctypes.addressof(n))
    pid = os.fork()                       # 复制出一个一模一样的进程
    if pid == 0:
        while n.value < 3: n.value += 1
        print('第二份：地址', addr, ' n =', n.value, flush=True); os._exit(0)
    os.waitpid(pid, 0)
    print('第一份：地址', addr, ' n =', n.value)
''')
print(run('two.py').stdout.strip())

title('去读不属于自己的地址')
r = run('-c', 'import ctypes; ctypes.c_int.from_address(0).value'); print('退出码', r.returncode, '（负数 = 被内核用这个编号的信号停掉，11 是段错误）')

title('父进程与子进程')
put('main.py', '''
    import os, subprocess, sys
    print('我是父进程', os.getpid())
    p = subprocess.Popen(
        [sys.executable, 'count.py'],
        stdout=subprocess.PIPE, text=True)
    print('我启动了子进程', p.pid)
    words = p.stdout.read().strip()
    print('它交回来的话：', words)
    print('它结束了，退出码', p.wait())
''')
print(run('main.py').stdout.strip())

title('父进程先走了，子进程归谁')
put('orphan.py', '''
    import os, time
    r, w = os.pipe(); mid = os.fork()
    if mid == 0:
        if os.fork() == 0:
            a = os.getppid(); time.sleep(.6); os.write(w, f'原来的父进程 {a}，现在的父进程 {os.getppid()}'.encode()); os._exit(0)
        time.sleep(.2); os._exit(0)
    os.waitpid(mid, 0); print(os.read(r, 200).decode())
''')
print(run('orphan.py').stdout.strip())

title('存进文件，被强行停掉，再接着数')
put('save.py', '''
    import os, signal, sys
    n = 0
    if os.path.exists('n.txt'):
        n = int(open('n.txt').read())
    print('从', n, '开始')
    while n < 3:
        n = n + 1
        with open('n.txt', 'w') as f:
            f.write(str(n))
        if sys.argv[1:] == [str(n)]: os.kill(os.getpid(), signal.SIGKILL)
    print('数完了：', n)
''')
r = run('save.py', '2'); print('第一次：退出码', r.returncode, '，n.txt 里是', open('n.txt').read()); print('第二次：', run('save.py').stdout.strip().replace('\n', ' / '))

title('写了但还没交给内核，就被强行停掉')
for flush in ('', 'f.flush(); '):
    if os.path.exists('m.txt'): os.remove('m.txt')
    run('-c', f"import os, signal; f = open('m.txt', 'w'); f.write('2'); {flush}os.kill(os.getpid(), signal.SIGKILL)")
    print('交给内核了' if flush else '没有交出去', '→ 文件里有', os.path.getsize('m.txt'), '字节')

title('抢端口')
with socket.socket() as s: s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
cmd = ['-m', 'http.server', str(port), '--bind', '127.0.0.1']
a = subprocess.Popen([PY, *cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
r = run(*cmd); print('第二个：', r.stderr.strip().splitlines()[-1], '，退出码', r.returncode)
q = subprocess.run(['lsof', '-i', f':{port}'], capture_output=True, text=True).stdout.splitlines()
print('查谁占着：', [' '.join(x.split()[:2]) for x in q])
a.send_signal(signal.SIGTERM); a.wait(); time.sleep(.2)
c = subprocess.Popen([PY, *cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
print('停掉第一个以后，再启动：', '成功' if c.poll() is None else '失败'); c.terminate(); c.wait()

title('数数的速度，写文件的速度')
t = time.process_time(); n = 0
while n < 20_000_000: n = n + 1
add = (time.process_time() - t) / 2e7
t = time.perf_counter()
for i in range(3000):
    with open('n.txt', 'w') as f: f.write(str(i))
wr = (time.perf_counter() - t) / 3000
print(f'加 1 约 {add*1e9:.0f} ns，写一次小文件约 {wr*1e6:.0f} μs，差 {wr/add:,.0f} 倍')
