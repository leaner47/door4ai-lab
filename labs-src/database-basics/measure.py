"""数据库一讲的实测部分：慢，而且每次的时间不一样（时间都取多次里最快的一次），所以和 toy.py 分开跑，结果写进 measured.json，toy.py 只读它。
运行：python3 labs-src/database-basics/measure.py（约 1 min，临时文件用完就删）"""
import json, pathlib, sqlite3, struct, subprocess, sys, tempfile, time
HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True; sys.path.insert(0, str(HERE))
from data import *
PY = sys.executable
R = {'sqlite': sqlite3.sqlite_version, 'python': sys.version.split()[0]}
tmp = tempfile.TemporaryDirectory(); T = pathlib.Path(tmp.name)
def child(code, *a): return subprocess.run([PY, '-c', code, *map(str, a)], capture_output=True, text=True, cwd=T)

# ———— 1. 一个 JSON 文件 ————
objs = [dict(zip(MCOLS, m)) for m in MSGS]
(T / 'messages.json').write_text(json.dumps(objs, ensure_ascii=False), encoding='utf-8')
R['json8'] = (T / 'messages.json').stat().st_size
# 1a 写到一半被强行停掉：open(…, "w") 那一刻文件已经清空
r = child('''
import json, os, signal
msgs = json.load(open("messages.json", encoding="utf-8"))
msgs.append({"id": 9, "name": "小林", "body": "再来看看", "likes": 0})
with open("messages.json", "w", encoding="utf-8") as f:
    os.kill(os.getpid(), signal.SIGKILL)          # 就在这里断电
    json.dump(msgs, f, ensure_ascii=False)
''')
R['json_kill_exit'] = r.returncode; R['json_after_kill'] = (T / 'messages.json').stat().st_size
R['json_err'] = child('import json; json.load(open("messages.json", encoding="utf-8"))').stderr.strip().splitlines()[-1]
# 1b 100 万条：为了多一个赞，整份读进来、整份写回去
big = [dict(zip(MCOLS, m)) for m in big_rows()]
p = T / 'big.json'; p.write_text(json.dumps(big, ensure_ascii=False), encoding='utf-8'); del big
R['json1m'] = p.stat().st_size
ts, cp = [], []                                     # 墙上时间受别的程序影响，另记这个进程自己用掉的 CPU 时间
for _ in range(4):
    t0 = time.perf_counter(); u0 = time.process_time(); d = json.load(open(p, encoding='utf-8')); d[1]['likes'] += 1
    with open(p, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False)
    ts.append(time.perf_counter() - t0); cp.append(time.process_time() - u0); del d
R['json1m_s'] = min(ts); R['json1m_cpu'] = min(cp); p.unlink()

# ———— 2. 100 万行的 SQLite ————
def build(path, index):
    c = sqlite3.connect(path, isolation_level=None); c.execute(DDL_M)
    if index: c.execute(DDL_I)
    t0 = time.perf_counter(); c.execute('BEGIN'); c.executemany('INSERT INTO messages VALUES(?,?,?,?)', big_rows()); c.execute('COMMIT')
    return c, time.perf_counter() - t0
c, R['ins_noidx_s'] = build(T / 'a.db', False)
R['size_table'] = (T / 'a.db').stat().st_size
Q = "SELECT id, body FROM messages WHERE name = '小陈'"
def timed(c, q, n):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter(); rows = c.execute(q).fetchall(); ts.append(time.perf_counter() - t0)
    return min(ts), len(rows)
def steps(c, q):
    k = [0]
    def h(): k[0] += 1
    c.set_progress_handler(h, 1); c.execute(q).fetchall(); c.set_progress_handler(None, 0); return k[0]
R['scan_s'], R['hits'] = timed(c, Q, 60); R['scan_steps'] = steps(c, Q); R['scan_plan'] = c.execute('EXPLAIN QUERY PLAN ' + Q).fetchall()[0][3]
t0 = time.perf_counter(); c.execute(DDL_I); R['mkidx_s'] = time.perf_counter() - t0
R['size_both'] = (T / 'a.db').stat().st_size
R['idx_s'], h2 = timed(c, Q, 200); assert h2 == R['hits']; R['idx_steps'] = steps(c, Q); R['idx_plan'] = c.execute('EXPLAIN QUERY PLAN ' + Q).fetchall()[0][3]
R['pk_s'], _ = timed(c, 'SELECT id, body FROM messages WHERE id = 777777', 200)
R['pk_plan'] = c.execute('EXPLAIN QUERY PLAN SELECT * FROM messages WHERE id = 777777').fetchall()[0][3]
t0 = time.perf_counter(); c.execute('UPDATE messages SET likes = likes + 1 WHERE id = 2'); R['upd_s'] = time.perf_counter() - t0
R['page'] = c.execute('PRAGMA page_size').fetchone()[0]
roots = dict(c.execute('SELECT name, rootpage FROM sqlite_master').fetchall()); c.close()
# 直接按文件格式数树有几层、每层几页（https://sqlite.org/fileformat2.html 1.6 节）
raw = (T / 'a.db').read_bytes(); PG = R['page']
def layers(root):
    level, out = [root], []
    while level:
        out.append(len(level)); nxt = []
        for n in level:
            base = (n - 1) * PG; h = base + (100 if n == 1 else 0); t = raw[h]
            if t in (0x02, 0x05):
                cells = struct.unpack('>H', raw[h + 3:h + 5])[0]
                for i in range(cells):
                    off = struct.unpack('>H', raw[h + 12 + 2 * i:h + 14 + 2 * i])[0]
                    nxt.append(struct.unpack('>I', raw[base + off:base + off + 4])[0])
                nxt.append(struct.unpack('>I', raw[h + 8:h + 12])[0])
        level = nxt
    return out
R['idx_layers'] = layers(roots['idx_name']); R['tab_layers'] = layers(roots['messages']); del raw
(T / 'a.db').unlink()
c, R['ins_idx_s'] = build(T / 'b.db', True); c.close(); (T / 'b.db').unlink()

# ———— 3. 两个进程抢着点赞，各点 1,000 次 ————
RMW = '''
import sqlite3, sys, time
c = sqlite3.connect("likes.db", isolation_level=None, timeout=60)
while time.time() < float(sys.argv[1]): pass
for _ in range(1000):
    n = c.execute("SELECT likes FROM messages WHERE id = 2").fetchone()[0]
    c.execute("UPDATE messages SET likes = ? WHERE id = 2", (n + 1,))
'''
ONE = '''
import sqlite3, sys, time
c = sqlite3.connect("likes.db", isolation_level=None, timeout=60)
while time.time() < float(sys.argv[1]): pass
for _ in range(1000):
    c.execute("UPDATE messages SET likes = likes + 1 WHERE id = 2")
'''
def race(code):
    f = T / 'likes.db'; f.unlink(missing_ok=True); small(str(f)).close(); t = time.time() + 1
    ps = [subprocess.Popen([PY, '-c', code, str(t)], cwd=T) for _ in range(2)]
    assert all(q.wait() == 0 for q in ps)
    c = sqlite3.connect(f); v = c.execute('SELECT likes FROM messages WHERE id = 2').fetchone()[0]; c.close(); return v
R['race_rmw'] = [race(RMW) for _ in range(6)]; R['race_one'] = [race(ONE) for _ in range(6)]

# ———— 4. 打赏两句之间强行停掉 ————
TIP = '''
import sqlite3, os, signal, sys
c = sqlite3.connect("tip.db", isolation_level=None)
if sys.argv[1] == "tx": c.execute("BEGIN")
c.execute("UPDATE users SET points = points - 10 WHERE id = 1")
os.kill(os.getpid(), signal.SIGKILL)
'''
for mode in ('plain', 'tx'):
    f = T / 'tip.db'; f.unlink(missing_ok=True); small(str(f)).close(); child(TIP, mode)
    c = sqlite3.connect(f); R['tip_' + mode] = [x[0] for x in c.execute('SELECT points FROM users WHERE id <= 2 ORDER BY id')]; c.close()
# 数据文件已经被改了一半、日志还在：把缓存压到最小，逼它提前往数据文件里写，再强行停掉
HOT = '''
import sqlite3, os, signal
c = sqlite3.connect("hot.db", isolation_level=None)
c.execute("PRAGMA cache_size = 2"); c.execute("PRAGMA cache_spill = 1"); c.execute("BEGIN")
c.execute("UPDATE users SET points = points - 10 WHERE id = 1")
c.execute("UPDATE pad SET x = zeroblob(3000)")
os.kill(os.getpid(), signal.SIGKILL)
'''
f = T / 'hot.db'; c = small(str(f)); c.execute('CREATE TABLE pad(x)'); c.executemany('INSERT INTO pad VALUES(?)', [(b'\x01' * 3000,)] * 200); c.close()
before = f.read_bytes(); child(HOT); mid = f.read_bytes(); j = T / 'hot.db-journal'
R['hot_changed_pages'] = sum(before[i:i + 4096] != mid[i:i + 4096] for i in range(0, len(before), 4096)); R['hot_journal'] = j.exists() and j.stat().st_size
c = sqlite3.connect(f); R['hot_points'] = [x[0] for x in c.execute('SELECT points FROM users WHERE id <= 2 ORDER BY id')]
c.close(); R['hot_same_after'] = f.read_bytes() == before; R['hot_journal_after'] = j.exists()

(HERE / 'measured.json').write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(R, ensure_ascii=False, indent=1))
