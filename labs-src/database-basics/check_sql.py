"""拿同一批语句分别交给实验页的小执行器（sql.js）和真的 SQLite，逐条比：结果行、列名、改了几行、报错原文、最后两张表的内容。
运行：python3 labs-src/database-basics/check_sql.py"""
import json, pathlib, random, sqlite3, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.dont_write_bytecode = True; sys.path.insert(0, str(HERE))
from data import *
SPEC = {'messages': {'cols': [{'n': 'id', 't': 'INTEGER', 'pk': 1}, {'n': 'name', 't': 'TEXT'}, {'n': 'body', 't': 'TEXT'}, {'n': 'likes', 't': 'INTEGER'}], 'rows': MSGS},
        'users': {'cols': [{'n': 'id', 't': 'INTEGER', 'pk': 1}, {'n': 'name', 't': 'TEXT'}, {'n': 'points', 't': 'INTEGER'}], 'rows': USERS}}
one = lambda *s, **k: dict(sql=list(s), **k)
IDX = 'CREATE INDEX idx_name ON messages(name)'
HAND = [
    "SELECT * FROM messages", "SELECT id, body FROM messages WHERE name = '小陈'", "select ID, Body from Messages where NAME='小陈';", "SELECT name, body FROM messages ORDER BY id DESC LIMIT 2",
    "SELECT name, body FROM messages ORDER BY likes DESC LIMIT 2", "SELECT * FROM messages WHERE id = 5", "SELECT * FROM messages WHERE id = '5'", "SELECT * FROM messages WHERE likes = '10'", "SELECT * FROM messages WHERE id > 3 AND id <= 6",
    "SELECT COUNT(*) FROM messages", "SELECT COUNT(*) FROM messages WHERE name = '小陈'", "SELECT SUM(likes), MAX(likes), MIN(likes), COUNT(name) FROM messages", "SELECT SUM(likes) FROM messages WHERE id > 100", "SELECT SUM(likes) + 1 FROM messages",
    "SELECT id, likes * 2 + 1 AS x FROM messages ORDER BY x DESC, id", "SELECT likes / 4, likes % 4, -likes FROM messages", "SELECT name || '说：' || body FROM messages LIMIT 3", "SELECT * FROM messages WHERE body LIKE '%拍%'", "SELECT * FROM messages WHERE NOT name = '小陈' OR likes > 5",
    "SELECT * FROM messages WHERE body NOT LIKE '照片%' AND likes >= 2 ORDER BY name, id DESC", "SELECT id FROM messages WHERE likes IS NULL", "SELECT id FROM messages WHERE likes IS NOT NULL LIMIT 0", "SELECT 1 + 2, 'a'", "SELECT id AS n FROM messages WHERE likes <> 3 ORDER BY n DESC",
    "SELECT users.name, messages.body FROM messages JOIN users ON users.name = messages.name ORDER BY messages.id", "SELECT u.name, m.body, u.points FROM messages AS m JOIN users AS u ON u.name = m.name WHERE u.points > 10 ORDER BY m.id DESC LIMIT 3",
    "SELECT * FROM users JOIN messages ON messages.id = users.id ORDER BY users.id", "SELECT m.id FROM messages m JOIN users u ON u.id = m.likes ORDER BY m.id", "SELECT COUNT(*) FROM messages JOIN users ON users.name = messages.name WHERE users.name = '小林'",
    # 报错
    "SELECT * FROM message", "SELECT nam FROM messages", "SELECT * FROM messages WHERE name = 小陈", "SELECT id name FROM", "SELEC * FROM messages", "SELECT * FROM messages WHERE", "SELECT * FROM messages WHERE name = '小陈", "SELECT id, FROM messages",
    "SELECT name FROM messages JOIN users ON users.name = messages.name", "SELECT * FROM messages WHERE id = 1; SELECT 1", "INSERT INTO messages (name, body) VALUES ('小林', 'It's 好看')", "SELECT id FROM messages WHERE COUNT(*) > 1", "SELECT * FROM messages LIMIT 'a'", "SELECT m.x FROM messages m", "SELECT * FROM messages ORDER id",
    "SELECT * FROM messages，users", "UPDATE messages SET zan = 1", "DELETE messages WHERE id = 1", "INSERT INTO messages VALUES (9, 'a')", "INSERT INTO messages (name, body) VALUES ('a')", "INSERT INTO messages (id, name) VALUES (2, 'a')", "INSERT INTO messages (id, name) VALUES ('x', 'a')", "INSERT INTO messages (nam) VALUES ('a')", "DROP TABLE abc", "DROP INDEX abc",
    "SELECT foo(1) FROM messages", "SELECT * FROM messages WHERE id = ", "UPDATE messages SET id = 1 WHERE id = 2",
]
SEQ = [
    one("INSERT INTO messages (name, body, likes) VALUES ('小林', '再来看看', 0)", "SELECT * FROM messages WHERE id = 9", "UPDATE messages SET likes = likes + 1 WHERE id = 2", "DELETE FROM messages WHERE id = 5", "SELECT * FROM messages"),
    one("DELETE FROM messages", "SELECT COUNT(*) FROM messages", "INSERT INTO messages (name) VALUES ('a')", "SELECT * FROM messages"),
    one("UPDATE messages SET likes = 0", "SELECT SUM(likes) FROM messages"), one("UPDATE users SET points = points - 10 WHERE id = 1", "UPDATE users SET points = points + 10 WHERE id = 2", "SELECT SUM(points) FROM users"),
    one("INSERT INTO messages (name, body) VALUES (?, ?)", params=['小林', "It's 好看"]), one("INSERT INTO messages (name, body) VALUES (?, ?)", params=['小林', "'); DROP TABLE messages; --"]),
    one("SELECT * FROM messages WHERE name = ? AND likes > ?", params=['小陈', 3]), one("SELECT * FROM messages WHERE id = ?", params=['5']),
    one("INSERT INTO messages (id, name, likes) VALUES (20, 7, '8'), (NULL, 'b', 'c')", "SELECT * FROM messages WHERE id > 8", "UPDATE messages SET id = 30 WHERE id = 3", "SELECT id FROM messages"),
    one(IDX, "UPDATE messages SET name = '小陈' WHERE name = '阿敏'", "SELECT id FROM messages WHERE name = '小陈'", "DELETE FROM messages WHERE name = '小陈'", "SELECT * FROM messages", "DROP INDEX idx_name", "DROP TABLE messages", "SELECT * FROM messages"),
    one("INSERT INTO messages (name, body) VALUES ('小林', ''); DROP TABLE messages; --')", script=True), one("INSERT INTO messages (name, body) VALUES ('小林', 'It's 好看')", script=True),
    one("DELETE FROM messages WHERE id = 1; DELETE FROM messages WHER id = 2; DELETE FROM messages", script=True),
]
# 真的 SQLite 能跑、小执行器没做的写法：必须直说「没有做」，不能冒充语法错误
LACK = ['SELECT DISTINCT name FROM messages', 'SELECT * FROM messages WHERE id IN (1, 2)', 'SELECT * FROM messages WHERE id NOT IN (1, 2)', 'SELECT * FROM messages WHERE likes BETWEEN 1 AND 3', 'SELECT name, SUM(likes) FROM messages GROUP BY name', 'SELECT name, SUM(likes) FROM messages WHERE id > 2 GROUP BY name',
        'SELECT * FROM messages LIMIT 2 OFFSET 1', 'SELECT * FROM users LEFT JOIN messages ON messages.name = users.name', 'SELECT * FROM users CROSS JOIN messages', 'SELECT AVG(likes) FROM messages', 'SELECT id FROM users UNION SELECT id FROM messages', 'WITH t AS (SELECT 1) SELECT * FROM t', 'SELECT CASE WHEN likes > 3 THEN 1 ELSE 0 END FROM messages',
        'SELECT * FROM messages, users', 'BEGIN', 'EXPLAIN QUERY PLAN SELECT * FROM messages', 'CREATE TABLE t (id INTEGER PRIMARY KEY)']
rnd = random.Random(7)
def rexpr(d=0):
    c = rnd.choice
    if d < 2 and rnd.random() < .45: return f"({rexpr(d+1)} {c(['AND','OR'])} {rexpr(d+1)})"
    return c([f"id {c(['=','<','>','<=','>=','<>'])} {rnd.randint(0,9)}", f"name {c(['=','<>','<','>'])} '{c(['小陈','小林','阿敏','老周','没有'])}'", f"likes {c(['=','<','>'])} {rnd.randint(0,10)}", f"NOT likes = {rnd.randint(0,6)}", f"body LIKE '%{c(['拍','去','的'])}%'", f"{rnd.randint(1,8)} = id", f"likes - id > {rnd.randint(-4,4)}"])
def rq():
    o = rnd.choice(['', ' ORDER BY id DESC', ' ORDER BY likes, id', ' ORDER BY name DESC, id DESC', ' ORDER BY name', ' ORDER BY likes DESC']); lim = rnd.choice(['', '', f' LIMIT {rnd.randint(0,5)}']) if o else ''
    return f"SELECT id, name, likes FROM messages WHERE {rexpr()}{o}{lim}"
RAND = [rq() for _ in range(400)]
cases = [one(q) for q in HAND + RAND] + [one(IDX, q) for q in HAND[:29] + RAND] + SEQ
res = json.loads(subprocess.run(['node', str(HERE / 'run_sql.mjs')], input=json.dumps({'spec': SPEC, 'cases': cases}, ensure_ascii=False), capture_output=True, text=True, check=True).stdout)
bad = nq = nerr = ndiff = 0; seen = set()
def fix(m): return m.replace(' - should this be a string literal in single-quotes?', '')
for c, r in zip(cases, res):
    db = small()
    for q, o in zip(c['sql'], r['out']):
        nq += 1
        try:
            if c.get('script'): db.executescript(q); real = None
            else:
                cur = db.execute(q, c.get('params', ())); real = {'cols': [d[0] for d in cur.description] if cur.description else [], 'rows': [list(x) for x in cur.fetchall()], 'changes': cur.rowcount}
        except (sqlite3.Error, sqlite3.Warning) as e: real = {'error': fix(str(e))}
        if o.get('js'): print('JS 出错', q, o); bad += 1; continue
        if real is None or 'error' in real or 'error' in o:
            a, b = (real or {}).get('error'), o.get('error')
            if (a is None) != (b is None): print('一边报错', q, a, b); bad += 1
            elif a: nerr += 1; ndiff += a != b; (a != b and (q not in seen)) and print('  报错用词不同：', q, '|', a, '|', b); seen.add(q)
            continue
        srt = (lambda x: x) if 'ORDER BY' in q or c['sql'][0] != IDX else (lambda x: sorted(x, key=str))   # 有目录又没写 ORDER BY 时，先后顺序本来就不保证
        if o['op'] == 'select' and (srt(o['rows']) != srt(real['rows']) or o['cols'] != real['cols']): print('不一致', q, real, o); bad += 1
        if o['op'] in ('insert', 'update', 'delete') and o['changes'] != real['changes']: print('改的行数不一致', q, real, o); bad += 1
    for t in ('messages', 'users'):
        try: want = [list(x) for x in db.execute(f'SELECT * FROM {t} ORDER BY id')]
        except sqlite3.Error: want = None
        if r['t'].get(t) != want: print('表不一致', c['sql'], t, want, r['t'].get(t)); bad += 1
    db.close()
for q, r in zip(LACK, json.loads(subprocess.run(['node', str(HERE / 'run_sql.mjs')], input=json.dumps({'spec': SPEC, 'cases': [one(q) for q in LACK]}, ensure_ascii=False), capture_output=True, text=True, check=True).stdout)):
    small().execute(q).fetchall()
    if not r['out'][0].get('error', '').startswith('这个小执行器没有做'): print('没有直说没做：', q, r['out'][0]); bad += 1
print(f'另有 {len(LACK)} 句是真的 SQLite 能跑、这里没做的，都要直说没做')
print(f'一共 {nq} 句，其中 {nerr} 句两边都报错（用词不同 {ndiff} 句），不一致 {bad} 处')
sys.exit(1 if bad else 0)
