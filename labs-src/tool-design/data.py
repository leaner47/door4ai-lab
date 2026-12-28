"""造这一讲用的示例数据：12 位顾客、40 张订单、每张订单的物流，全部是编的，种子固定。toy.py 导入它。"""
import hashlib, random
TODAY = '2026-12-28'          # 周一；上周 = 12-21（周一）到 12-27（周日）；今天还没有新订单
NAMES = ['小王', '小李', '小陈', '小赵', '小周', '小孙', '小吴', '小郑', '小林', '小何', '小高', '小马']
CITY = ['上海', '北京', '合肥', '广州', '成都', '武汉']
ITEMS = {'耳机': (299, 'EP-220-BK'), '手机壳': (39, 'PC-104-CL'), '键盘': (259, 'KB-087-WH'), '鼠标垫': (35, 'MP-300-GY'), '台灯': (129, 'LP-012-WH'), '充电宝': (99, 'PB-100-BK'),
         '数据线': (25, 'CB-001-WH'), '音箱': (199, 'SP-050-BK'), '鼠标': (89, 'MS-031-BK'), '支架': (45, 'ST-008-SV'), '水杯': (69, 'CP-500-GN'), '背包': (189, 'BG-020-NV')}
hid = lambda s: hashlib.md5(s.encode()).hexdigest()       # 32 位十六进制，充当数据库里的内部编号
rnd = random.Random(20261228)

def build():
    customers = [{'id': hid('customer-' + n), 'name': n, 'phone': f'138****{1000 + rnd.randrange(9000)}', 'city': CITY[i % 6],
                  'created_at': f'2025-{1 + i % 12:02d}-{3 + i * 2:02d}T{9 + i % 9:02d}:{(i * 7) % 60:02d}:{(i * 13) % 60:02d}+08:00'} for i, n in enumerate(NAMES)]
    cid = {c['name']: c['id'] for c in customers}
    # 固定的订单：题目会问到的（编号, 顾客, 商品, 数量, 优惠, 日, 状态）
    fixed = {1015: ('小王', '耳机', 1, 0, 3, '已签收'), 1019: ('小高', '音箱', 3, 0, 8, '已签收'), 1031: ('小孙', '鼠标垫', 2, 5, 18, '已签收'),
             1013: ('小吴', '水杯', 1, 0, 2, '已签收'), 1024: ('小吴', '数据线', 2, 0, 12, '已签收'), 1033: ('小吴', '支架', 1, 0, 19, '已签收'),
             1037: ('小陈', '充电宝', 1, 0, 21, '已签收'), 1038: ('小王', '手机壳', 1, 0, 21, '已签收'), 1039: ('小吴', '背包', 1, 20, 22, '运输中'),
             1040: ('小李', '键盘', 1, 0, 22, '已签收'), 1041: ('小何', '数据线', 3, 0, 23, '已签收'), 1042: ('小王', '耳机', 1, 0, 24, '运输中'),
             1043: ('小赵', '台灯', 1, 0, 24, '运输中'), 1044: ('小周', '鼠标', 1, 0, 25, '运输中'), 1045: ('小吴', '键盘', 1, 10, 25, '运输中'),
             1046: ('小林', '水杯', 2, 0, 26, '未发货'), 1047: ('小马', '手机壳', 1, 0, 26, '未发货'), 1048: ('小陈', '支架', 1, 0, 26, '未发货'),
             1049: ('小郑', '耳机', 1, 0, 27, '未发货'), 1050: ('小周', '充电宝', 1, 0, 27, '未发货')}
    old_days = sorted(rnd.randrange(1, 21) for _ in range(26))
    # 固定的旧订单要放在自己那一天附近：先按编号排日期，再把固定的日子写进去，保证从旧到新不乱
    days = {1011 + i: d for i, d in enumerate(old_days)}
    for no, f in fixed.items(): days[no] = f[4]
    for no in range(1012, 1037):
        if no not in fixed: days[no] = max(days[no], days[no - 1])
        nxt = min([fixed[k][4] for k in fixed if k > no])
        days[no] = min(days[no], nxt)
    pool = [n for n in NAMES if n not in ('小王', '小李', '小赵', '小孙', '小吴')]     # 题目点名的几位不再随机加单
    orders, shipping = [], {}
    clock = {}
    for no in range(1011, 1051):
        if no in fixed: who, item, qty, off, _, st = fixed[no]
        else: who, item, qty, off, st = rnd.choice(pool), rnd.choice(list(ITEMS)), rnd.choice([1, 1, 1, 2]), 0, '已签收'
        day = days[no]; price, sku = ITEMS[item]
        t = clock.get(day, 9 * 60 + rnd.randrange(40)); clock[day] = t + 45 + rnd.randrange(120)
        oid = hid(f'order-{no}'); date = f'2026-12-{day:02d}'
        up = min(day + 3, 27) if st != '未发货' else day
        orders.append({'id': oid, 'customer_id': cid[who], 'sku': sku, 'product_name': item, 'quantity': qty, 'unit_price': price, 'discount': off, 'total': price * qty - off,
                       'currency': 'CNY', 'warehouse_id': f'WH-{1 + no % 4:02d}', 'channel': ['mini_app', 'web', 'store'][no % 3], 'image_url': f'https://img.example.com/p/{sku.lower()}_256.jpg',
                       'created_at': f'{date}T{t // 60:02d}:{t % 60:02d}:{rnd.randrange(60):02d}+08:00', 'updated_at': f'2026-12-{up:02d}T{12 + no % 8:02d}:{(no * 7) % 60:02d}:{(no * 11) % 60:02d}+08:00', '_no': f'A-{no}'})
        track = f'YT{hid("t" + str(no))[:12].translate(str.maketrans("abcdef", "123456"))}' if st != '未发货' else None
        city = CITY[NAMES.index(who) % 6]
        ev = [{'time': f'{date} 20:00', 'text': '已下单'}]
        if st == '未发货': eta = None; latest = '还没有揽收，预计 12-29 发货'; place = None
        else:
            ev.append({'time': f'2026-12-{day + 1:02d} 16:30', 'text': '快递已揽收'})
            if st == '运输中':
                e = max(29, day + 5); eta = f'2026-12-{e:02d}'; place = f'{city}转运中心'
                ev.append({'time': '2026-12-27 21:10', 'text': f'到达{place}'}); latest = f'12-27 到达{place}，预计 {eta[5:]} 送达'
            else:
                s = day + 3 if day <= 24 else 27; eta = f'2026-12-{s:02d}'; place = None
                ev.append({'time': f'{eta} 11:20', 'text': '已签收'}); latest = f'{eta[5:]} 已签收'
        shipping[oid] = {'order_id': oid, 'tracking_no': track, 'status': st, 'eta': eta, 'events': ev, '_latest': latest, '_place': place}
    assert [o['created_at'] for o in orders] == sorted(o['created_at'] for o in orders), '订单要按时间从旧到新'
    return customers, orders, shipping

WEEK = ['上周', '2026-12-21']
TASKS = [
    dict(q='小王上周买的耳机到哪了？', customer='小王', item='耳机', since=WEEK, want='where'),
    dict(q='小李的键盘签收了吗？', customer='小李', item='键盘', want='signed'),
    dict(q='小赵买的台灯什么时候能到？', customer='小赵', item='台灯', want='eta'),
    dict(q='小王上周一共下了几张订单？', customer='小王', since=WEEK, want='count'),
    dict(q='上周一共有多少张订单？', since=WEEK, want='count'),
    dict(q='现在没发货的订单有几张？', status=['没发货', '未发货'], want='count'),
    dict(q='上周的订单里，签收了几张？', since=WEEK, status=['签收', '已签收'], want='count'),
    dict(q='小吴在路上的订单有几张？', customer='小吴', status=['在路上', '运输中'], want='count'),
    dict(q='小孙的鼠标垫花了多少钱？', customer='小孙', item='鼠标垫', want='total'),
    dict(q='小汪的耳机到哪了？', customer='小汪', item='耳机', want='where'),
    dict(q='最贵的一张订单是谁买的？', want='max'),
    dict(q='帮我写一句感谢顾客的话。', want='none'),
]
for i, t in enumerate(TASKS): t['no'] = i + 1

if __name__ == '__main__':
    c, o, s = build()
    for x in o: print(x['_no'], x['created_at'][:16], [k['name'] for k in c if k['id'] == x['customer_id']][0], x['product_name'], x['quantity'], x['total'], s[x['id']]['status'], s[x['id']]['_latest'])
