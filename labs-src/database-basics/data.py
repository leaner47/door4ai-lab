"""数据库一讲的贯穿数据：8 条留言、4 个用户，和「放大到 100 万条」的造法。
toy.py（文章与图）、measure.py（实测）、check_sql.py（核对实验页的小执行器）共用这一份。"""
import sqlite3
MCOLS = ['id', 'name', 'body', 'likes']
MSGS = [
    (1, '小陈', '求拍摄地点', 3),
    (2, '小林', '照片拍得真好！', 10),
    (3, '阿敏', '是用手机拍的吗？', 1),
    (4, '小陈', '天空的颜色真好看', 6),
    (5, '老周', '路过，点个赞', 0),
    (6, '小林', '下次一起去拍', 2),
    (7, '小陈', '周末去过了，很值', 5),
    (8, '阿敏', '等更新', 4),
]
UCOLS = ['id', 'name', 'points']
USERS = [(1, '小陈', 30), (2, '小林', 5), (3, '阿敏', 12), (4, '老周', 8)]
DDL_M = 'CREATE TABLE messages (\n  id    INTEGER PRIMARY KEY,\n  name  TEXT,\n  body  TEXT,\n  likes INTEGER\n);'
DDL_U = 'CREATE TABLE users (\n  id     INTEGER PRIMARY KEY,\n  name   TEXT,\n  points INTEGER\n);'
DDL_I = 'CREATE INDEX idx_name ON messages(name);'

def small(path=':memory:', index=False, users=True):
    c = sqlite3.connect(path, isolation_level=None)
    c.execute(DDL_M); c.executemany('INSERT INTO messages VALUES(?,?,?,?)', MSGS)
    if users: c.execute(DDL_U); c.executemany('INSERT INTO users VALUES(?,?,?)', USERS)
    if index: c.execute(DDL_I)
    return c

# 放大：N 条留言，5 万个用户，每人正好 20 条（7919 与 50000 互质，余数各出现 20 次）；余数 17 的那位叫小陈
BIG_N, BIG_U = 1_000_000, 50_000
def big_name(i):
    r = i * 7919 % BIG_U
    return '小陈' if r == 17 else f'用户{r:05d}'
def big_rows(n=BIG_N):
    return ((i, big_name(i), f'第 {i} 条，照片拍得真好！', i % 11) for i in range(1, n + 1))
