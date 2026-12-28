"""贯穿算例的全部计算：每条消息的 token 数（同源 o200k 分词器）、每一圈的输入长度、四种压缩办法、缓存费用、显存与计算量、U 形曲线拟合。
只算数，不画图；toy.py 引用它。直接运行会打印主要数字。"""
import json, math, pathlib, re, subprocess
import story as st
HERE = pathlib.Path(__file__).resolve().parent

# ———— token 计数：特殊 token 各算 1 个，其余文字用实验页同源的 o200k 分词器 ————
SPECIAL = ['<|im_start|>', '<|im_end|>', '<tool_call>', '</tool_call>', '<tool_response>', '</tool_response>']
SP_RE = '(' + '|'.join(map(re.escape, SPECIAL)) + ')'
def counts(strings):
    parts = [[p for p in re.split(SP_RE, s) if p] for s in strings]
    flat = [p for ps in parts for p in ps if p not in SPECIAL]
    r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps(flat), capture_output=True, text=True, check=True)
    it = iter(json.loads(r.stdout))
    return [sum(1 if p in SPECIAL else next(it) for p in ps) for ps in parts]

# ———— 拼请求 ————
HDR = '<|im_start|>assistant\n'
SEG_SYS = '<|im_start|>system\n' + st.SYSTEM + '\n\n'
SEG_TOOLS = ('# Tools\n\nYou may call one or more functions to assist with the user query.\n\n'
             'You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + '\n'.join(st.J(t) for t in st.TOOLS) + '\n</tools>\n\n'
             'For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n'
             '{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call>\n\n')
SEG_RAG = '# 参考资料\n\n' + st.RAG + '<|im_end|>\n'
def seg_user(t): return '<|im_start|>user\n' + t + '<|im_end|>\n'
def seg_out(l): return HDR + (l['text'] if 'text' in l else '<tool_call>\n' + st.J({'name': l['call'][0], 'arguments': l['call'][1]}) + '\n</tool_call>') + '<|im_end|>\n'
def seg_res(r): return '<|im_start|>user\n<tool_response>\n' + r + '\n</tool_response><|im_end|>\n'
L = st.LAPS; NL = len(L)
strs = [SEG_SYS, SEG_TOOLS, SEG_RAG, HDR, seg_user(st.SUMMARY), seg_res(st.CLEARED), st.J(st.MEMORY), st.SESSION2, st.SUMMARY, st.HARD]
base = len(strs)
for l in L: strs += [seg_user(l['user']) if 'user' in l else '', seg_out(l), seg_res(st.J(l['result'])) if 'result' in l else '']
c = counts(strs)
SYS, TOOLS, RAG, HDRN, SUMN, CLRN, MEMN, S2N, SUMTXT, HARDN = c[:base]
U = [0] + [c[base + 3 * i] for i in range(NL)]       # 下标从 1 起：第 i 圈用户说的话
O = [0] + [c[base + 3 * i + 1] for i in range(NL)]   # 第 i 圈模型写的
R = [0] + [c[base + 3 * i + 2] for i in range(NL)]   # 第 i 圈工具返回的
FIX = SYS + TOOLS + RAG
BLK = [U[i] + O[i] + R[i] for i in range(NL + 1)]
WIN, RES_OUT = 8000, 2000; BUD = WIN - RES_OUT; TRIG = int(BUD * .8)

def comp(t, blocks, summ=0, cleared=()):
    """第 t 圈的输入：固定三样 + blocks 里那些圈的内容 + 这一圈用户的话 + 助手开头。cleared 里的圈，工具结果换成占位。"""
    hist = sum(U[i] + O[i] for i in blocks) + U[t] + HDRN
    res = sum((CLRN if i in cleared else R[i]) for i in blocks if R[i])
    return dict(sys=SYS, tools=TOOLS, rag=RAG, hist=hist, res=res, summ=summ, total=FIX + hist + res + summ)
RAW = [None] + [comp(t, range(1, t)) for t in range(1, NL + 1)]
INP = [0] + [RAW[t]['total'] for t in range(1, NL + 1)]
OVER = next(t for t in range(1, NL + 1) if INP[t] > BUD)

K = 6
def simulate(bud=BUD, trig=None, k=K, keep=3):
    trig = trig or int(bud * .8)
    tr, ro, su, cl = [None], [None], [None], [None]
    i0 = 1; frm = 1; has = False; cleared = set()
    for t in range(1, NL + 1):
        # 截断：从最早的一圈开始，整圈整圈地删，删到装得下（删掉的不再回来）
        x = comp(t, range(i0, t))
        while x['total'] > bud and i0 < t: i0 += 1; x = comp(t, range(i0, t))
        tr.append(dict(x, frm=i0, key=i0 == 1, cars=i0 <= 3))
        # 滚动窗口：只留最近 k 圈
        j = max(1, t - k); ro.append(dict(comp(t, range(j, t)), frm=j, key=j == 1, cars=j <= 3))
        # 摘要：超过八成就把还留着的圈里较早的一半压成一段（正文只触发一次，文字见 story.SUMMARY）
        x = comp(t, range(frm, t), SUMN if has else 0)
        fired = False
        if x['total'] > trig:
            n = t - frm; frm += math.ceil(n / 2); has = fired = True; x = comp(t, range(frm, t), SUMN)
        su.append(dict(x, frm=frm, key=True, cars=frm <= 3, fired=fired, has=has))
        # 清工具结果：超过八成就只留最近 keep 次的工具结果，其余换成占位
        x = comp(t, range(1, t), 0, cleared); fired = False
        if x['total'] > trig:
            withr = [i for i in range(1, t) if R[i]]; new = set(withr[:-keep]) if keep else set(withr)
            fired = new != cleared; cleared = cleared | new; x = comp(t, range(1, t), 0, cleared)
        cl.append(dict(x, frm=1, key=True, cars=3 not in cleared, cleared=sorted(cleared), fired=fired))
    return dict(tr=tr, ro=ro, su=su, cl=cl)
SIM = simulate()

# ———— 规则模拟：窗口里看得到什么，就只能按什么来选 ————
def pick_hotel(sees_limit): return max((h for h in st.HOTELS if not sees_limit or h['price_per_night'] <= 500), key=lambda h: h['rating'])
def pick_food(sees_allergy): return max((f for f in st.FOOD if not sees_allergy or '花生' not in f['note']), key=lambda f: f['rating'])
LATER = [x for x in st.BACK if x['depart'] > '16:00']
assert pick_hotel(True)['id'] == 'H2' and pick_food(True)['name'] == '弄堂小馆' and [x['train'] for x in LATER] == ['G9038', 'G9042', 'G9046']

# ———— 缓存费用（Claude Sonnet 5.6：输入 $2 / 百万 token，写 1.25 倍，读 0.05 倍；2026-12-28 官方价格页） ————
PRICE, WR, RD = 2.0, 1.25, 0.05
NC = OVER - 1                                       # 用装得下的那几圈算
def cost_cached(n, prefix_hit):
    """n：每圈输入长度（下标从 1 起）；prefix_hit[t]：第 t 圈有多少 token 命中上一圈存下的前缀。返回 (写, 读)。"""
    w = r = 0
    for t in range(1, len(n)):
        r += prefix_hit[t]; w += n[t] - prefix_hit[t]
    return w, r
n11 = INP[:NC + 1]
SUM_IN = sum(n11); W_TOT, R_TOT = cost_cached(n11, [0, 0] + [INP[t - 1] for t in range(2, NC + 1)])
C_PLAIN = SUM_IN * PRICE / 1e6; C_CACHE = (W_TOT * WR + R_TOT * RD) * PRICE / 1e6; C_BROKEN = SUM_IN * WR * PRICE / 1e6

# 注：上一圈存下的前缀含有它末尾的助手开头，这一圈模型写的内容接在它后面，所以上一圈的整段输入都能命中。
# ———— Llama-3-70B：显存与计算量 ————
LL = dict(layers=80, heads=64, kv=8, dh=128, params=70.6e9)
KVB = 2 * LL['layers'] * LL['kv'] * LL['dh'] * 2
PAIR = 4 * LL['dh']                                  # 一对 token 在一个头里：点积 2·128 次，加权 v 又 2·128 次
ATTN = lambda n: PAIR * n * n / 2 * LL['heads'] * LL['layers']
MM = lambda n: 2 * LL['params'] * n
CROSS = 2 * LL['params'] / (PAIR / 2 * LL['heads'] * LL['layers'])
H100 = 989e12

# ———— Lost in the Middle：Liu 等 2023 表 6 的 GPT-3.5-Turbo 一行，拟合方法与实验 02 完全相同 ————
LIM_POS, LIM_ACC, LIM_CLOSED = [1, 5, 10, 15, 20], [75.8, 57.2, 53.8, 55.4, 63.2], 56.1
def solve3(A, b):
    M = [r[:] + [v] for r, v in zip(A, b)]
    for i in range(3):
        p = max(range(i, 3), key=lambda r: abs(M[r][i])); M[i], M[p] = M[p], M[i]
        if abs(M[i][i]) < 1e-12: return None
        for r in range(3):
            if r != i:
                f = M[r][i] / M[i][i]
                for q in range(i, 4): M[r][q] -= f * M[i][q]
    return [M[i][3] / M[i][i] for i in range(3)]
def fit():
    xs = [(p - 1) / 19 for p in LIM_POS]; best = None; t1 = .05
    while t1 <= .6:
        t2 = .05
        while t2 <= .6:
            F = [[1, math.exp(-x / t1), math.exp(-(1 - x) / t2)] for x in xs]
            A = [[sum(f[r] * f[q] for f in F) for q in range(3)] for r in range(3)]; b = [sum(f[r] * y for f, y in zip(F, LIM_ACC)) for r in range(3)]
            s = solve3(A, b)
            if s:
                e = sum((sum(a * v for a, v in zip(f, s)) - y) ** 2 for f, y in zip(F, LIM_ACC))
                if best is None or e < best[0]: best = (e, *s, t1, t2)
            t2 += .01
        t1 += .01
    return best
FIT = fit()
def lim(pos): x = (pos - 1) / 19; _, c0, p, r, t1, t2 = FIT; return c0 + p * math.exp(-x / t1) + r * math.exp(-(1 - x) / t2)

if __name__ == '__main__':
    print('固定', SYS, TOOLS, RAG, FIX, '| hdr', HDRN, 'summary', SUMN, SUMTXT, 'cleared', CLRN, 'memory', MEMN, 's2', S2N, 'hard', HARDN)
    for i in range(1, NL + 1): print(i, 'U', U[i], 'O', O[i], 'R', R[i], 'blk', BLK[i], 'inp', INP[i], {k: v for k, v in RAW[i].items() if k in ('hist', 'res')})
    print('over', OVER, 'trig', TRIG)
    for k, v in SIM.items(): print(k, [(t, x['total'], x['frm'], x['key'], x['cars'], x.get('fired')) for t, x in enumerate(v) if x])
    print('sum', SUM_IN, 'W', W_TOT, 'R', R_TOT, C_PLAIN, C_CACHE, C_BROKEN, 1 - C_CACHE / C_PLAIN)
    print('KVB', KVB, 'cross', CROSS, [(n, KVB * n / 1e9, ATTN(n), MM(n), ATTN(n) / MM(n), (ATTN(n) + MM(n)) / H100) for n in (6000, 131072, 1048576)])
    print('fit', FIT, [round(lim(p), 1) for p in LIM_POS], min((lim(p), p) for p in range(1, 21)))
