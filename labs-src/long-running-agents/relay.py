"""窗口接力的账。单位一律是「千 token」的整数（10 万 = 100），避免小数误差。toy.py 与实验 01、03 用同一套规则。"""
from functools import lru_cache

def relay(n=6, W=100, item=35, first=10, look=30, clean=15, stop=False, cap=40):
    """n 项功能逐项做。look：每个新窗口开场要读多少；clean：上一个窗口断在半路时，收拾半成品要多少；
    stop：剩下的不够做一项就停手。返回每个窗口的分段 [(种类, 用量, 第几项)]。做不完时返回 None。"""
    wins = []; todo = 1; broken = False
    while todo <= n:
        if len(wins) >= cap: return None
        segs = []; left = W
        def use(kind, amt, k=None):
            nonlocal left
            amt = min(amt, left); left -= amt
            if amt: segs.append((kind, amt, k))
        use('first' if not wins else 'look', first if not wins else look)
        if broken: use('clean', clean)
        broken = False
        while todo <= n:
            if left < item:
                fresh = all(s[0] != 'item' for s in segs)
                if left > 0 and (not stop or fresh): use('half', left, todo); broken = True
                break
            use('item', item, todo); todo += 1
        wins.append(segs)
    return wins
def total(wins): return sum(a for w in wins for _, a, _ in w)
def parts(wins):
    out = {}
    for w in wins:
        for k, a, _ in w: out[k] = out.get(k, 0) + a
    return out

def stop_line(T, n=6, W=100, first=10, look=6, clean=0, sizes=(25, 30, 35, 40, 45)):
    """每项用量事先不知道，只知道在 sizes 里等可能。剩余不少于 T 才开新的一项。返回（平均总用量，平均断掉几次），逐种情况加权，不是抽样。"""
    P = 1 / len(sizes)
    @lru_cache(None)
    def go(k, r, fresh):
        if k == 0: return (0.0, 0.0)
        if (r < T or r == 0) and not fresh:
            c, b = go(k, W - look, True); return (look + c, b)
        C = B = 0.0
        for s in sizes:
            if s <= r: c, b = go(k - 1, r - s, False); c += s
            else:                                  # 断在半路：剩下的全白费，下个窗口重做这一项
                left = W - look - clean - s
                c, b = go(k - 1, left, False); c += r + look + clean + s; b += 1
            C += P * c; B += P * b
        return (C, B)
    c, b = go(n, W - first, True)
    return first + c, b

if __name__ == '__main__':
    for nm, kw in (('都没有', {}), ('只停手', dict(stop=True)), ('只交接', dict(look=6, clean=0)), ('都有', dict(look=6, clean=0, stop=True))):
        w = relay(**kw); print(nm, total(w), parts(w)); [print('   ', x) for x in w]
    print([(n, total(relay(n)), total(relay(n, look=6, clean=0, stop=True))) for n in range(1, 13)])
    print(relay(W=70), total(relay(W=70, look=6, clean=0, stop=True)))
    for T in range(0, 100, 5): print(T, [round(v, 2) for v in stop_line(T)])
