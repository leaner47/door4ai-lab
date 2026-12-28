"""拿真的 SQLite 逐条核对实验页的小执行器：手写的查询 + 随机生成的查询，结果和报错文字都比。
运行：python3 labs-src/text-to-sql/test_sql.py"""
import json, random, subprocess, pathlib, sqlite3
from data import *
HERE = pathlib.Path(__file__).resolve().parent
def js(db, qs):
    r = subprocess.run(['node', str(HERE / 'run_sql.mjs')], input=json.dumps({'db': db, 'queries': qs}), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)
def lite(c, q):
    try: cur = c.execute(q); return {'rows': [list(r) for r in cur.fetchall()]}
    except sqlite3.Error as e: return {'error': str(e)}
hand = list(Q.values()) + ["SELECT * FROM orders", "SELECT * FROM orders LIMIT 2", "SELECT o.*, i.product FROM orders o JOIN order_items i ON o.id=i.order_id", "SELECT order_id, SUM(price) AS s FROM order_items GROUP BY order_id ORDER BY s DESC, order_id",
    "SELECT product, COUNT(*) n FROM order_items GROUP BY product HAVING n > 1", "SELECT city, status, SUM(amount) FROM orders GROUP BY city, status", "SELECT COUNT(DISTINCT customer) FROM orders", "SELECT DISTINCT customer FROM orders ORDER BY customer",
    "SELECT AVG(amount), MIN(amount), MAX(amount) FROM orders WHERE status='paid'", "SELECT id FROM orders WHERE customer LIKE '小%'", "SELECT id FROM orders WHERE amount BETWEEN 50 AND 90", "SELECT id, amount*2+1 FROM orders WHERE NOT status='paid' OR id=1",
    "SELECT o.id, i.product FROM orders o LEFT JOIN order_items i ON o.id=i.order_id AND i.price>50 ORDER BY o.id, i.product", "SELECT SUM(amount) FROM sales", "SELECT SUM(amount FROM orders", "SELECT * FROM orders WHERE", "SELECT product, SUM(amount) FROM orders", "SELECT o.foo FROM orders o", "SELECT x.amount FROM orders o",
    'SELECT SUM(amount) FROM orders WHERE status = "paid"', "SELCT 1", "SELECT", "SELECT id FROM orders a JOIN orders b ON a.id=b.id", "SELECT nosuch(1)", "SELECT SUM(SUM(amount)) FROM orders", "SELECT amount FROM orders WHERE SUM(amount) > 3", "SELECT amount, FROM orders", "SELECT o.amount FROM orders", "SELECT SUM(amount) FROM orders WHERE status = 'Paid'",
    "SELECT status, SUM(amount) FROM orders GROUP BY status ORDER BY SUM(amount) DESC LIMIT 1", "SELECT SUM(amount)/COUNT(*) FROM orders", "SELECT id FROM orders WHERE city IS NOT NULL", "SELECT id FROM orders WHERE status IN ('paid','pending')", "SELECT SUM(amount) FROM orders WHERE id > 99", "SELECT COUNT(*) FROM orders WHERE id > 99",
    "SELECT order_id FROM order_items GROUP BY 1 ORDER BY 1 DESC", "SELECT s.n FROM (SELECT COUNT(*) AS n FROM order_items) AS s", "select sum(amount) from ORDERS where STATUS='paid'", "SELECT 1+2*3", "SELECT -amount FROM orders"]
R = random.Random(7)
def rq():
    j = R.random() < .5; O = 'o.' if j else ''
    f = 'FROM orders AS o JOIN order_items AS i ON i.order_id = o.id' if j and R.random() < .8 else ('FROM orders o, order_items i' if j else 'FROM orders')
    cols = [O + c for c in ORDERS_COLS] + (['i.product', 'i.price'] if j else [])
    nums = [O + 'amount', O + 'id'] + (['i.price'] if j else [])
    def cond():
        k = R.randrange(6)
        if k == 0: return f"{O}status {R.choice(['=','<>'])} '{R.choice(['paid','refunded','pending'])}'"
        if k == 1: return f"{R.choice(nums)} {R.choice(['<','<=','>','>=','='])} {R.choice([1,2,3,15,40,55,60,80])}"
        if k == 2: return f"{O}city = '{R.choice(['上海','北京'])}'"
        if k == 3: return f"{O}customer IN ('小林','老吴')"
        if k == 4: return f"NOT {O}status = 'paid'"
        return f"{R.choice(nums)} BETWEEN {R.randrange(1,60)} AND {R.randrange(40,110)}"
    w = '' if R.random() < .3 else ' WHERE ' + R.choice([' AND ', ' OR ']).join(cond() for _ in range(R.randrange(1, 4)))
    aggs = [f"SUM({R.choice(nums)})", 'COUNT(*)', f"COUNT(DISTINCT {R.choice(cols)})", f"SUM(DISTINCT {R.choice(nums)})", f"AVG({R.choice(nums)})", f"MAX({R.choice(nums)})", f"MIN({R.choice(cols)})"]
    if R.random() < .5: return f"SELECT {', '.join(R.sample(aggs, 2))} {f}{w}"
    if R.random() < .7: g = R.choice(cols); return f"SELECT {g}, {', '.join(R.sample(aggs, 2))} {f}{w} GROUP BY {g} ORDER BY {g}"
    c = R.sample(cols, 2); return f"SELECT {', '.join(c)} {f}{w} ORDER BY {', '.join(c)} LIMIT {R.randrange(1, 9)}"
qs = hand + [rq() for _ in range(3000)]
bad = 0
for extra in (None, EXTRA_B, EXTRA_C):
    o = ORDERS + ([extra[0]] if extra else []); it = ITEMS + ([extra[1]] if extra else [])
    c = make(o, it); a = js({'orders': {'cols': ORDERS_COLS, 'rows': o}, 'order_items': {'cols': ITEMS_COLS, 'rows': it}}, qs)
    for q, x in zip(qs, a):
        y = lite(c, q); same = (x.get('error') == y.get('error')) if 'error' in y or 'error' in x else (len(x['rows']) == len(y['rows']) and all(all((p == r) or (isinstance(p, (int, float)) and isinstance(r, (int, float)) and abs(p - r) < 1e-9) for p, r in zip(m, n)) for m, n in zip(x['rows'], y['rows'])))
        if not same: bad += 1; print('不一致', q, '\n  js ', str(x)[:200], '\n  sql', str(y)[:200])
        if bad > 12: raise SystemExit(1)
print(f'{len(qs)} 条查询 × 3 份数据，不一致 {bad} 条')
