"""这一讲的两张表、几份数据和全部查询。toy.py 与 test_sql.py 共用。"""
import sqlite3
ORDERS_COLS = ['id', 'customer', 'city', 'amount', 'status']
ITEMS_COLS = ['order_id', 'product', 'price']
ORDERS = [[1, '小林', '上海', 100, 'paid'], [2, '小林', '上海', 60, 'paid'], [3, '阿敏', '北京', 80, 'refunded'], [4, '老吴', '上海', 40, 'paid']]
ITEMS = [[1, '咖啡豆', 55], [1, '滤纸', 15], [1, '马克杯', 30], [2, '手冲壶', 60], [3, '咖啡豆', 55], [3, '挂耳', 25], [4, '电子秤', 40]]
EXTRA_B = ([5, '阿敏', '北京', 60, 'paid'], [5, '手冲壶', 60])          # 第二份数据多出来的一张
EXTRA_C = ([5, '老吴', '上海', 30, 'pending'], [5, '马克杯', 30])       # 第三份数据多出来的一张
DDL = ('CREATE TABLE orders (\n  id INTEGER, customer TEXT, city TEXT,\n  amount INTEGER, status TEXT\n);\n'
       'CREATE TABLE order_items (\n  order_id INTEGER, product TEXT, price INTEGER\n);')
def make(orders=ORDERS, items=ITEMS, path=':memory:'):
    c = sqlite3.connect(path)
    c.executescript(DDL)
    c.executemany('INSERT INTO orders VALUES(?,?,?,?,?)', orders); c.executemany('INSERT INTO order_items VALUES(?,?,?)', items)
    c.commit(); return c
JOIN = 'FROM orders AS o JOIN order_items AS i ON i.order_id = o.id'
Q = {
    'err': 'SELECT SUM(total) FROM orders;',
    'raw': 'SELECT SUM(amount) FROM orders;',
    'good': "SELECT SUM(amount) FROM orders WHERE status = 'paid';",
    'null': "SELECT SUM(amount) FROM orders WHERE status = '已付款';",
    'join': f'SELECT SUM(o.amount) {JOIN};',
    'joinpaid': f"SELECT SUM(o.amount) {JOIN} WHERE o.status = 'paid';",
    'distinct': f"SELECT SUM(DISTINCT o.amount) {JOIN} WHERE o.status = 'paid';",
    'city': "SELECT SUM(amount) FROM orders WHERE city = '上海';",
    'notref': "SELECT SUM(amount) FROM orders WHERE status <> 'refunded';",
    'items': f"SELECT SUM(i.price) {JOIN} WHERE o.status = 'paid';",
    'itemsall': f'SELECT SUM(i.price) {JOIN};',
    'pre': "SELECT SUM(o.amount), SUM(c.n)\nFROM orders AS o\nJOIN (SELECT order_id, COUNT(*) AS n\n      FROM order_items GROUP BY order_id) AS c\n  ON c.order_id = o.id\nWHERE o.status = 'paid';",
    'cross': 'SELECT SUM(amount) FROM orders, order_items;',
    'count': f'SELECT COUNT(*), COUNT(DISTINCT o.id) {JOIN};',
    'bystatus': 'SELECT status, COUNT(*), SUM(amount) FROM orders GROUP BY status;',
    'rewrite': "SELECT SUM(o.amount) FROM orders AS o WHERE o.status IN ('paid');",
}
