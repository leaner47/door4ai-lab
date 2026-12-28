"""网关与编排一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/gateway-orchestration/toy.py
  → 真的执行文章里那段网关代码（gateway.py），拿到四个请求的账本
  → 把「比较三城周末天气」的消息真的拼出来数 token（team.py + count_tokens.mjs）
  → 取出实验页的计算部分跑一遍（run.mjs），和这里的手算逐项核对
  → 生成 src/content/blog/gateway-orchestration.md，写出 toy.json，并填进实验页 /*TOY*/…/*END*/
前半讲：每天 10,000 个请求，七成简单三成难，三档模型（价格取自 Claude 价目表，正确率是示意）。
后半讲：北京、上海、合肥三座城市各要 8、10、12 s。
"""
import json, math, pathlib, re, subprocess
import gateway as G, team as M
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# ———— 一、路由 ————
DAY = 10000; EASY, HARD = 7000, 3000
PRICE = {'s': (0.10, 0.50), 'm': (2, 10), 'b': (4, 20)}             # 美元 / 百万 token：Haiku 5.5、Sonnet 5.6、Opus 5.6
ACC = {'s': (0.95, 0.40), 'm': (0.98, 0.75), 'b': (0.99, 0.90)}      # 示意：简单、难
TIN, TOUT = 1000, 500
ONE = {k: (TIN * a + TOUT * b) / 1e6 for k, (a, b) in PRICE.items()}
COST = {k: DAY * v for k, v in ONE.items()}
OKE = {k: EASY * a for k, (a, _) in ACC.items()}; OKH = {k: HARD * b for k, (_, b) in ACC.items()}
OK = {k: OKE[k] + OKH[k] for k in ACC}
# 事前分：全分对；分错一成
PF_COST = EASY * ONE['s'] + HARD * ONE['b']; PF_OK = OKE['s'] + OKH['b']
MIS = 0.1
E2B, H2S = EASY * MIS, HARD * MIS
MS_COST = (EASY - E2B + H2S) * ONE['s'] + (HARD - H2S + E2B) * ONE['b']
MS_PARTS = [(EASY - E2B) * ACC['s'][0], E2B * ACC['b'][0], (HARD - H2S) * ACC['b'][1], H2S * ACC['s'][1]]
MS_OK = sum(MS_PARTS)
# 级联：把握的分布（答对的、答错的各落在五格里的比例，示意），阈值 0.6
CONF_R = [0.01, 0.03, 0.06, 0.25, 0.65]; CONF_W = [0.25, 0.30, 0.25, 0.12, 0.08]
FA = sum(CONF_R[:3]); CATCH = sum(CONF_W[:3])
RIGHT, WRONG = OK['s'], DAY - OK['s']
G_ = {'er': OKE['s'], 'ew': EASY - OKE['s'], 'hr': OKH['s'], 'hw': HARD - OKH['s']}
UP = {k: v * (FA if k[1] == 'r' else CATCH) for k, v in G_.items()}
KEEP_OK = (G_['er'] - UP['er']) + (G_['hr'] - UP['hr'])
UP_OK = {k: v * ACC['b'][0 if k[0] == 'e' else 1] for k, v in UP.items()}
NUP = sum(UP.values()); CA_COST = COST['s'] + NUP * ONE['b']; CA_OK = KEEP_OK + sum(UP_OK.values())
RND_OK = OK['s'] * (1 - NUP / DAY) + OK['b'] * NUP / DAY             # 同样升级这么多，但随便挑
KEEP_N = DAY - NUP

# ———— 二、重试与备用 ————
A, Q = 0.99, 0.10
S0 = A * (1 - Q); S1 = A * (1 - Q**2); S2 = A * (1 - Q**3); SB = 1 - (1 - S2)**2
GWA = 0.999; SG = GWA * SB
# ———— 三、缓存 ————
REP, IN1H = 0.30, 2 / 3
HITS = DAY * REP * IN1H; CALLS = DAY - HITS
C_RESP = CALLS * ONE['m']; ONE_PC = (800 * 0.10 + 200 * 2 + 500 * 10) / 1e6; C_PC = CALLS * ONE_PC
EASY_ONE = ONE['s'] + (UP['er'] + UP['ew']) / EASY * ONE['b']
# ———— 四、三座城市 ————
CT = {'北京': (2, 6), '上海': (2, 8), '合肥': (2, 10)}
SUMT = {c: sum(v) for c, v in CT.items()}
PLAN, SUMM, FINAL = 3, 2, 5
T_SER = sum(SUMT.values()) + FINAL; T_MUL = PLAN + max(SUMT.values()) + SUMM + FINAL
T_PAR = max(v[0] for v in CT.values()) + max(v[1] for v in CT.values()) + FINAL
T_CHAIN = sum(PLAN + t + SUMM for t in SUMT.values()) + FINAL
# ———— 五、放大：每圈 10,000 ————
C0, D, LAPS = 1000, 10000, 10
S = lambda n: n * C0 + D * n * (n - 1) // 2
ctx = lambda i: C0 + (i - 1) * D
N1 = 3 * LAPS + 1; N2 = LAPS + 1
LEADC = [C0, C0 + 3 * 500]
B = lambda n: 1.25 * ctx(n) + 0.05 * S(n - 1)
OVER = next(i for i in range(1, 99) if ctx(i) > 150000)
IN_ONE = S(N1); IN_MUL = 3 * S(N2) + sum(LEADC)
LEADB = 1.25 * LEADC[1] + 0.05 * LEADC[0]

# ———— 和实验页的计算核对 ————
lab_src = (ROOT / 'public/labs/gateway-orchestration/index.html').read_text(encoding='utf-8')
toy = {'n': [{k: list(v) for k, v in t.items()} for t in M.TOT_N]}
LAB = json.loads(subprocess.run(['node', str(HERE / 'run.mjs')], capture_output=True, text=True, check=True).stdout)
near = lambda a, b, e=1e-6: abs(a - b) <= e * max(1, abs(b))
for a, b in [(LAB['small']['ok'], OK['s']), (LAB['mid']['ok'], OK['m']), (LAB['big']['ok'], OK['b']), (LAB['small']['usd'], COST['s']), (LAB['mid']['usd'], COST['m']), (LAB['big']['usd'], COST['b']),
             (LAB['casc']['usd'], CA_COST), (LAB['casc']['ok'], CA_OK), (LAB['casc']['ups'][0], NUP), (LAB['noisy']['ok'], RND_OK), (LAB['noisy']['usd'], CA_COST),
             (LAB['tl']['serial'], T_SER), (LAB['tl']['multi'], T_MUL), (LAB['tl']['par'], T_PAR), (LAB['chain']['wall'], T_CHAIN), (LAB['free']['wall'], T_MUL),
             (LAB['iso']['inOne'], IN_ONE), (LAB['iso']['inMulti'], IN_MUL), (LAB['iso']['over'], OVER), (LAB['iso']['costOne'][1], B(N1) * 2 / 1e6), (LAB['iso']['costMulti'][1], (3 * B(N2) + LEADB) * 2 / 1e6),
             (LAB['down']['one'], 31.5), (LAB['down']['two'], 11.5)]:
    assert near(a, b), (a, b)
assert near(LAB['succ']['one'], S2, 1e-5) and near(LAB['succ']['two'], SB, 1e-5)
assert near(LAB['cache']['c1'], C_RESP, 0.01) and near(LAB['cache']['c2'], C_PC, 0.01), LAB['cache']

# ———— 文中用到的数字 ————
i_ = lambda v: f'{v:,.0f}'
im = lambda v: f'{v:,.0f}'.replace(',', '{,}')                     # 公式里的千位逗号
u2 = lambda v: f'{v + 1e-9:,.2f}'
p1 = lambda v: f'{v*100:.1f}%'
pm = lambda v, d=1: f'{v*100:.{d}f}\\%'
tj = lambda o: json.dumps(o, ensure_ascii=False)
N = {
    'one_s': '0.00035', 'one_m': '0.007', 'one_b': '0.014', 'price_x': f"{ONE['b']/ONE['s']:.0f}",
    **{f'cost_{k}': u2(v) if k == 's' else i_(v) for k, v in COST.items()}, **{f'ok_{k}': i_(v) for k, v in OK.items()}, **{f'okp_{k}': p1(v / DAY) for k, v in OK.items()},
    **{f'oke_{k}': i_(v) for k, v in OKE.items()}, **{f'okh_{k}': i_(v) for k, v in OKH.items()}, **{f'okem_{k}': im(v) for k, v in OKE.items()}, **{f'okhm_{k}': im(v) for k, v in OKH.items()}, **{f'okm_{k}': im(v) for k, v in OK.items()},
    'more_ok': i_(OK['b'] - OK['s']), 'more_usd': f"{COST['b'] - COST['s']:.2f}",
    'pf_cost': u2(PF_COST), 'pf_ok': i_(PF_OK), 'pf_okm': im(PF_OK), 'pf_okp': p1(PF_OK / DAY), 'pf_easy': u2(EASY * ONE['s']),
    'ms_cost': u2(MS_COST), 'ms_ok': i_(MS_OK), 'ms_okp': p1(MS_OK / DAY), 'ms_extra': u2(E2B * (ONE['b'] - ONE['s'])), 'ms_diff': f"{ONE['b'] - ONE['s']:.5f}", 'ms_lost': i_(H2S * (ACC['b'][1] - ACC['s'][1])), 'ms_gain': i_(E2B * (ACC['b'][0] - ACC['s'][0])), 'ms_save': u2(H2S * (ONE['b'] - ONE['s'])),
    'right': i_(RIGHT), 'wrong': i_(WRONG), 'rightm': im(RIGHT), 'wrongm': im(WRONG),
    'up_right': i_(RIGHT * FA), 'up_wrong': i_(WRONG * CATCH), 'nup': i_(NUP), 'nupm': im(NUP), 'nup_pc': p1(NUP / DAY), 'keep_n': i_(KEEP_N), 'keep_ok': i_(KEEP_OK), 'keep_okm': im(KEEP_OK), 'keep_bad': i_(KEEP_N - KEEP_OK),
    'up_usd': u2(NUP * ONE['b']), 'ca_cost': u2(CA_COST), 'ca_ok': i_(CA_OK), 'ca_okm': im(CA_OK), 'ca_okp': p1(CA_OK / DAY), 'upok': i_(sum(UP_OK.values())), 'upokm': im(sum(UP_OK.values())),
    **{f'up_{k}': i_(v) for k, v in UP.items()}, **{f'upm_{k}': im(v) for k, v in UP.items()}, **{f'uo_{k}': i_(v) for k, v in UP_OK.items()}, **{f'uom_{k}': im(v) for k, v in UP_OK.items()}, **{f'g_{k}': i_(v) for k, v in G_.items()}, **{f'gm_{k}': im(v) for k, v in G_.items()},
    'up_e': i_(UP['er'] + UP['ew']), 'up_h': i_(UP['hr'] + UP['hw']), 'upm_e': im(UP['er'] + UP['ew']), 'upm_h': im(UP['hr'] + UP['hw']),
    'ca_save': f'{(1 - CA_COST / COST["b"]) * 100:.0f}%', 'ca_less': i_(OK['b'] - round(CA_OK)), 'rnd_ok': i_(RND_OK), 'rnd_okp': p1(RND_OK / DAY), 'rnd_gap': i_(round(CA_OK) - round(RND_OK)),
    'per_more': f"{(COST['b'] - CA_COST) / (OK['b'] - CA_OK):.2f}", 'dusd': u2(COST['b'] - CA_COST),
    'be_s': pm(1 - ONE['s'] / ONE['b']), 'be_m': pm(1 - ONE['m'] / ONE['b'], 0),
    'three_cost': u2(LAB['three']['usd']), 'three_ok': i_(LAB['three']['ok']),
    # 重试
    's0': f'{S0:.3f}', 's1': f'{S1:.4f}', 's2': f'{S2:.5f}', 'f0': i_(DAY * (1 - S0)), 'f1': i_(DAY * (1 - S1)), 'f2': i_(DAY * (1 - S2)), 'fb': f'{DAY * (1 - SB):.1f}', 'f2m': f'{1 - S2:.5f}', 'fbm': f'{(1 - S2)**2:.6f}', 'sb': f'{SB*100:.3f}%', 'sbm': f'{SB:.6f}',
    'sg': f'{SG:.6f}', 'fg': f'{DAY * (1 - SG):.1f}', 'slow3': f"{LAB['slow3'] * 100:.0f}%", 'via10': p1(LAB['simTwo']['viaB']), 'via3': p1(LAB['simTwo3']['viaB']),
    # 缓存
    'hits': i_(HITS), 'calls': i_(CALLS), 'c_resp': i_(C_RESP), 'c_pc': u2(C_PC), 'one_pc': f'{ONE_PC:.5f}', 'c_ca_resp': u2(CA_COST * 0.8), 'easy_one': f'{EASY_ONE:.5f}', 'easy_save': u2(HITS * EASY_ONE), 'avg_save': u2(CA_COST * 0.2), 'easy_up': f"{(UP['er'] + UP['ew']) / EASY:.3f}",
    'lab_hits': i_(LAB['cache']['hits']),
    'code_gateway': G.CODE.rstrip('\n'), 'ledger': '\n'.join(tj(r) for r in G.LEDGER), 'body': json.dumps(G.ask('上海现在天气怎么样？'), ensure_ascii=False, indent=2), 'body1': tj(G.ask('上海现在天气怎么样？')),
    # 编排
    'q': M.QUESTION, 'q2': M.QUESTION.replace('比较', '比较', 1), 'note_station': tj({'name': 'find_station', 'arguments': {'city': '北京'}}), 'res_station': M.station_json('北京'), 'note_hourly': tj({'name': 'get_hourly', 'arguments': {'station': '54511'}}),
    'res_hourly': '{"station": "54511", "unit": "C", "hours": [\n      ' + ',\n      '.join(tj(x) for x in M.hourly('北京')[8:10]) + ',\n      … 一共 48 行 …]}',
    'notes_del': '\n'.join(tj({'name': 'delegate', 'arguments': {'task': M.task_text(c)}}) for c in M.CITIES), 'task_bj': M.task_text('北京'), **{f'concl{i}': M.CONCL[c] for i, c in enumerate(M.CITIES)}, 'report': M.REPORT,
    'hr_tok': i_(M.count(M.hourly_json('北京'))), 'cc_tok': str(M.count(M.CONCL['北京'])), 'sh_tok': i_(M.count(M.hourly_json('上海'))), 'shc_tok': str(M.count(M.CONCL['上海'])),
    **{f't_{k}': str(v) for k, v in dict(ser=T_SER, mul=T_MUL, par=T_PAR, chain=T_CHAIN).items()}, 'spd': f'{T_SER/T_MUL:.1f}', 'chain_x': f'{T_CHAIN/T_SER:.1f}',
    **{f'{k}_{w}': i_(v[j]) for k, v in M.TOT.items() for j, w in enumerate(('in', 'out'))}, **{f'{k}_sum': i_(sum(v)) for k, v in M.TOT.items()},
    'ser_first': i_(M.TEAM['serial'][0][0]), 'ser_last': i_(M.TEAM['serial'][-1][0]), 'sub_last': i_(max(s[-1][0] for s in M.TEAM['subs'])), 'lead_last': i_(M.TEAM['lead'][-1][0]), 'lead_first': i_(M.TEAM['lead'][0][0]), 'par_last': i_(M.TEAM['par'][-1][0]), 'ser_mul': f"{M.TOT['serial'][0] / M.TOT['multi'][0]:.1f}",
    'subs_in': ' + '.join(im(M.tot(s)[0]) for s in M.TEAM['subs']), 'lead_in': im(M.tot(M.TEAM['lead'])[0]), 'multi_inm': im(M.TOT['multi'][0]),
    'ser_terms': ' + '.join(im(a) for a, _ in M.TEAM['serial'][:4]), 'ser_terms2': ' + '.join(im(a) for a, _ in M.TEAM['serial'][4:]), 'serial_inm': im(M.TOT['serial'][0]),
    'n1': str(N1), 'n2': str(N2), 'ctx1': i_(ctx(N1)), 'ctx1m': im(ctx(N1)), 'ctx2': i_(ctx(N2)), 'ctx2m': im(ctx(N2)), 'over': str(OVER), 'overc': i_(ctx(OVER)), 'overcm': im(ctx(OVER)), 'lead2': i_(LEADC[1]), 'lead2m': im(LEADC[1]),
    'in1': i_(IN_ONE), 'in1m': im(IN_ONE), 'in2': i_(IN_MUL), 'in2m': im(IN_MUL), 'sn1a': im(N1 * C0), 'sn1b': im(D * N1 * (N1 - 1) // 2), 'tri1': str(N1 * (N1 - 1) // 2), 'sn2a': im(N2 * C0), 'sn2b': im(D * N2 * (N2 - 1) // 2), 'tri2': str(N2 * (N2 - 1) // 2), 'sn2': im(S(N2)), 'sn23': im(3 * S(N2)), 'leadsum': im(sum(LEADC)),
    'u1': u2(IN_ONE * 2 / 1e6), 'u2': u2(IN_MUL * 2 / 1e6), 's30': im(S(N1 - 1)), 's10': im(S(N2 - 1)), 'b1': im(B(N1)), 'b2': im(B(N2)), 'b2all': im(3 * B(N2) + LEADB), 'leadb': im(LEADB), 'ub1': u2(B(N1) * 2 / 1e6), 'ub2': u2((3 * B(N2) + LEADB) * 2 / 1e6),
    **{f'sub{i+1}': i_(M.tot(v)[0]) for i, v in enumerate(M.TEAM['subs'])}, 'sn23p': i_(3 * S(N2)), 'leadsump': i_(sum(LEADC)), 'b2allp': i_(3 * B(N2) + LEADB),
    'small_ctx': im(C0 + 30 * 1500), 'big_x': f'{IN_ONE/IN_MUL:.1f}',
}
assert abs(LAB['iso15']['maxOne'] - (C0 + 30 * 1500)) < 1 and LAB['iso15']['over'] is None

# ———— SVG 小工具：颜色只用 CSS 变量 ————
# 蓝 accent：大档模型、主 Agent；绿 ok：小档模型、子 Agent；橙 warn：答错、失败、白等；黑 fg：备用模型、写结论写报告；灰 muted：中档、单 Agent 查东西
def Cl(v, op=None): return f'style="fill:var(--{v}){f";fill-opacity:{op}" if op else ""}"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', weight=None, italic=False):
    extra = (f' font-weight="{weight}"' if weight else '') + (' font-style="italic"' if italic else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {Cl(col)}>{esc(s)}</text>'
def line(x1, y1, x2, y2, col='line', w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1_ = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2_ = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return line(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p1_[0]:.1f} {p1_[1]:.1f} L{p2_[0]:.1f} {p2_[1]:.1f} z" {Cl(col)}/>'
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 1):.1f}" height="{h:.1f}" rx="{rx}" {Cl(col, op)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" {S_(col, sw, dash)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h:.0f}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
usd = lambda v: f'${v:,.0f}' if v >= 50 and abs(v - round(v)) < 1e-9 else f'${v + 1e-9:,.2f}'
figs = {}

# 图 1：一个请求走进网关
b = box(8, 96, 74, 44, 'fg') + text(45, 124, '应用', 'fg', 16, 'middle')
b += box(152, 22, 124, 192, 'fg', 2.4, 8) + text(214, 46, '网关', 'fg', 17, 'middle', 600)
for k, t in enumerate(('① 存过没有', '② 发给谁', '③ 失败怎么办', '④ 记一笔账')): b += text(166, 80 + k * 38, t, 'fg', 15)
b += arrow(82, 110, 150, 110, 'fg') + arrow(152, 128, 84, 128, 'muted') + text(117, 100, '请求', 'fg', 14, 'middle') + text(117, 148, '回答', 'muted', 14, 'middle')
for k, (t, c, d) in enumerate((('小档模型', 'ok', None), ('中档模型', 'muted', None), ('大档模型', 'accent', None), ('备用模型', 'fg', '5 4'))):
    y = 18 + k * 52
    b += box(366, y, 106, 40, c, 2, 6, d) + text(419, y + 26, t, c, 16, 'middle') + arrow(278, 118, 363, y + 20, c, 1.8)
figs['fig1'] = fig(480, 228, '应用只连网关，网关再连小档、中档、大档和备用模型', b, '图 1　应用只认网关一个入口。网关收到请求，从上到下做四件事。')

# 图 2：三档各花多少、答对多少
b = text(62, 20, '一天的费用', 'muted', 15) + text(268, 20, '10,000 个里答对', 'muted', 15)
for k, (key, t, c) in enumerate((('s', '小档', 'ok'), ('m', '中档', 'muted'), ('b', '大档', 'accent'))):
    y = 34 + k * 46
    b += text(8, y + 21, t, c, 16, weight=600)
    w1 = 130 * COST[key] / COST['b']; w2 = 140 * OK[key] / DAY
    b += rect(62, y, w1, 30, c) + text(62 + w1 + 7, y + 21, usd(COST[key]), c, 15)
    b += rect(268, y, w2, 30, c) + box(268, y, 140, 30, 'line', 1.2, 4) + text(416, y + 21, i_(OK[key]), c, 15)
figs['fig2'] = fig(480, 34 + 3 * 46, '三档模型一天的费用和答对的个数', b, f"图 2　左边差 {ONE['b']/ONE['s']:.0f} 倍，右边只差两成。空着的一截是答错的。")

# 图 3：事前分，分错一成
def ribbon(x1, y1, x2, y2, h, col, op=0.35):
    mx = (x1 + x2) / 2
    return f'<path d="M{x1} {y1:.1f} C{mx} {y1:.1f} {mx} {y2:.1f} {x2} {y2:.1f} L{x2} {y2+h:.1f} C{mx} {y2+h:.1f} {mx} {y1+h:.1f} {x1} {y1+h:.1f} z" {Cl(col, op)}/>'
sc = 190 / DAY; yE, yH = 14, 14 + EASY * sc + 26; yS, yB = 14, 14 + (EASY - E2B + H2S) * sc + 26
b = rect(110, yE, 10, EASY * sc, 'fg', 2) + rect(110, yH, 10, HARD * sc, 'fg', 2)
b += ribbon(120, yE, 350, yS, (EASY - E2B) * sc, 'muted', 0.22) + ribbon(120, yH + H2S * sc, 350, yB + E2B * sc, (HARD - H2S) * sc, 'muted', 0.22)
b += ribbon(120, yE + (EASY - E2B) * sc, 350, yB, E2B * sc, 'warn', 0.85) + ribbon(120, yH, 350, yS + (EASY - E2B) * sc, H2S * sc, 'warn', 0.85)
b += rect(350, yS, 10, (EASY - E2B + H2S) * sc, 'ok', 2) + rect(350, yB, 10, (HARD - H2S + E2B) * sc, 'accent', 2)
b += text(102, yE + 62, '简单的', 'fg', 16, 'end') + text(102, yE + 84, '7,000', 'fg', 16, 'end') + text(102, yH + 24, '难的', 'fg', 16, 'end') + text(102, yH + 46, '3,000', 'fg', 16, 'end')
b += text(368, yS + 58, '小档', 'ok', 16, weight=600) + text(368, yS + 80, i_(EASY - E2B + H2S), 'ok', 16) + text(368, yB + 28, '大档', 'accent', 16, weight=600) + text(368, yB + 50, i_(HARD - H2S + E2B), 'accent', 16)
b += text(150, yE + 62, i_(EASY - E2B), 'fg', 15) + text(150, yH + 46, i_(HARD - H2S), 'fg', 15)
b += text(330, yS + (EASY - E2B) * sc - 14, f'{i_(H2S)} 个难的', 'warn', 15, 'end') + text(330, yB + 32, f'{i_(E2B)} 个简单的', 'warn', 15, 'end')
figs['fig3'] = fig(480, 14 + DAY * sc + 26 + 12, '事前分流，一成分错时四股请求的去向', b, '图 3　橙色是分错的两股。往下走的多花钱，往上走的多答错。')

# 图 4：把握的分布与阈值
b = ''
for r, (bins, t, n, c) in enumerate(((CONF_R, '答对的', RIGHT, 'ok'), (CONF_W, '答错的', WRONG, 'warn'))):
    base = 134 + r * 138; x0 = 118; bw = 68
    b += text(8, base - 42, t, c, 16, weight=600) + text(8, base - 20, f'{i_(n)} 个', 'fg', 15)
    for i, v in enumerate(bins):
        h = 92 * v / 0.65
        b += rect(x0 + i * bw + 3, base - h, bw - 6, h, c, 3, None if i < 3 else 0.35) + text(x0 + i * bw + bw / 2, base - h - 6, f'{v*100:.0f}%', c if i < 3 else 'muted', 15, 'middle')
    b += line(x0, base, x0 + 5 * bw, base, 'line')
xt = 118 + 3 * 68
b += line(xt, 26, xt, 278, 'fg', 2, '6 4') + text(xt - 8, 18, '← 升级给大档', 'fg', 15, 'end') + text(xt + 8, 18, '直接返回 →', 'fg', 15)
for i in range(6): b += text(118 + i * 68, 292, f'{i*0.2:.1f}' if i else '0', 'muted', 14, 'middle')
b += text(8, 292, '自报的把握', 'muted', 14)
figs['fig4'] = fig(480, 300, '小档答对和答错的请求，自报把握的分布，阈值 0.6', b, f'图 4　虚线是阈值，它左边的几根会被升级：下排抓住了 {CATCH*100:.0f}% 的错，上排陪着重答的有 {FA*100:.0f}%。（比例是示意。）')

# 图 5：级联的账
b = box(8, 84, 116, 62, 'ok', 2) + text(66, 110, '小档先答', 'ok', 16, 'middle', 600) + text(66, 133, '10,000 个', 'fg', 15, 'middle')
b += arrow(124, 100, 186, 52, 'ok') + arrow(124, 130, 186, 178, 'accent')
b += box(188, 14, 128, 70, 'ok', 1.6) + text(252, 40, '有把握', 'ok', 16, 'middle') + text(252, 64, f'{i_(KEEP_N)} 个', 'fg', 15, 'middle')
b += box(188, 144, 128, 70, 'accent', 2) + text(252, 170, '大档重答', 'accent', 16, 'middle', 600) + text(252, 194, f'{i_(NUP)} 个', 'fg', 15, 'middle')
b += arrow(316, 49, 350, 49, 'ok') + arrow(316, 179, 350, 179, 'accent')
b += text(356, 44, f'答对 {i_(KEEP_OK)}', 'fg', 16) + text(356, 66, f'答错 {i_(KEEP_N - KEEP_OK)}', 'warn', 15) + text(356, 174, f'答对 {i_(sum(UP_OK.values()))}', 'fg', 16) + text(356, 196, f'答错 {i_(NUP - sum(UP_OK.values()))}', 'warn', 15)
b += text(66, 168, usd(COST['s']), 'ok', 16, 'middle') + text(252, 236, usd(NUP * ONE['b']), 'accent', 16, 'middle')
figs['fig5'] = fig(480, 246, '级联：小档先答一万个，没把握的交给大档', b, f'图 5　先小后大。两边答对的加起来 {i_(CA_OK)} 个，一共花 {usd(CA_COST)}。')

# 图 6：费用—正确率
X = lambda c: 52 + c / 150 * 412; Y = lambda a: 20 + (100 - a) / 25 * 230
b = ''
for a in (75, 80, 85, 90, 95, 100): b += line(52, Y(a), 464, Y(a), 'line', 1) + text(46, Y(a) + 5, f'{a}%', 'muted', 14, 'end')
for c in (0, 50, 100, 150): b += text(X(c), 272, f'${c}', 'muted', 14, 'middle')
b += '<polyline points="' + ' '.join(f'{X(u):.1f},{Y(o/100):.1f}' for u, o in LAB['sweep']) + f'" {S_("muted", 1.8, "5 4")}/>'
dot = lambda x, y, c, r=6: f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" {Cl(c)}/>'
b += dot(X(COST['s']), Y(78.5), 'ok') + text(X(COST['s']) + 11, Y(78.5) + 6, '全用小档', 'ok', 15)
b += dot(X(COST['m']), Y(91.1), 'muted') + text(X(COST['m']) + 11, Y(91.1) + 6, '全用中档', 'muted', 15)
b += dot(X(COST['b']), Y(96.3), 'accent') + text(X(COST['b']) + 4, Y(96.3) - 12, '全用大档', 'accent', 15, 'end')
b += dot(X(CA_COST), Y(CA_OK / 100), 'fg', 7) + text(X(CA_COST) - 6, Y(CA_OK / 100) - 13, '先小后大', 'fg', 16, 'end', 600)
b += dot(X(CA_COST), Y(RND_OK / 100), 'warn') + text(X(CA_COST) + 11, Y(RND_OK / 100) + 6, '先小后大，把握是瞎报的', 'warn', 15)
b += arrow(X(CA_COST), Y(CA_OK / 100) + 10, X(CA_COST), Y(RND_OK / 100) - 9, 'warn', 1.8)
figs['fig6'] = fig(480, 280, '各种策略一天的费用和正确率', b, '图 6　横轴是一天的费用，纵轴是答对的比例，越靠左上越好。虚线是阈值从 0 拖到 1 走过的路，实验 00 可以自己拖。')

# 图 7：10,000 个里失败几个
b = ''; x0 = 118; sc = 290 / (DAY * (1 - S0)); rows = [('不重试', DAY * (1 - S0)), ('重试 1 次', DAY * (1 - S1)), ('重试 2 次', DAY * (1 - S2)), ('再加备用', DAY * (1 - SB))]
for k, (t, v) in enumerate(rows):
    y = 34 + k * 42; b += text(x0 - 10, y + 20, t, 'fg', 16, 'end') + rect(x0, y, v * sc, 28, 'warn', 3)
    b += text(x0 + max(v * sc, 100 * sc) + 10, y + 20, f'{v:,.0f}' if v > 10 else f'{v:.1f}', 'warn', 16)
xx = x0 + 100 * sc
b += line(xx, 28, xx, 34 + 4 * 42 - 6, 'accent', 2, '5 4') + text(xx + 6, 20, '主模型挂掉的 100 个', 'accent', 15)
figs['fig7'] = fig(480, 34 + 4 * 42 + 2, '一万个请求里失败的个数，随重试次数和备用模型变化', b, '图 7　橙条是 10,000 个里失败的个数。重试能把它压到蓝线，压不过去。蓝线左边的那 100 个，要靠备用模型。')

# 图 8：主模型挂掉时，一个请求的四种遭遇
b = ''; x0 = 104; sc = 330 / 31.5
def seg_(a, c, y, col, dash=False): return box(x0 + a * sc + 1, y + 1, (c - a) * sc - 2, 24, col, 1.6, 3, '4 3') if dash else rect(x0 + a * sc, y, max((c - a) * sc - 1, 2), 26, col, 3)
def row(k, t1_, t2_, segs, total, okk):
    y = 10 + k * 62; s = text(x0 - 10, y + 12, t1_, 'fg', 15, 'end') + text(x0 - 10, y + 32, t2_, 'muted', 14, 'end')
    for a, c, col, d in segs: s += seg_(a, c, y + 4, col, d)
    return s + text(x0 + segs[-1][1] * sc + (6 if okk else 0), y + 23 if okk else y + 48, total, 'fg' if okk else 'warn', 15, 'start' if okk else 'end')
b += row(0, '只重试', '超时 10 s', [(0, 10, 'warn', True), (10.5, 20.5, 'warn', True), (21.5, 31.5, 'warn', True)], '31.5 s，失败', False)
b += row(1, '超时就换', '超时 10 s', [(0, 10, 'warn', True), (10, 11.5, 'fg', False)], '11.5 s，成功', True)
b += row(2, '超时就换', '超时 3 s', [(0, 3, 'warn', True), (3, 4.5, 'fg', False)], '4.5 s，成功', True)
b += row(3, '熔断', '直接找备用', [(0, 1.5, 'fg', False)], '1.5 s，成功', True)
figs['fig8'] = fig(480, 250, '主模型挂掉时，同一个请求在四种做法下要等多久', b, '图 8　橙色虚框是白等，实心的一小段是备用模型在回答。')

# 图 9：请求正文的指纹
b = ''
items = [('「上海现在天气怎么样？」', G.body_hash(G.ask('上海现在天气怎么样？')), '没有这个编号，去调模型，存下来', 'muted'),
         ('「上海现在天气怎么样？」', G.body_hash(G.ask('上海现在天气怎么样？')), '有，直接返回上次的回答', 'ok'),
         ('「上海现在天气怎么样」', G.body_hash(G.ask('上海现在天气怎么样')), '没有，又要调一次模型', 'warn')]
for k, (q, h, r, c) in enumerate(items):
    y = 8 + k * 66
    b += text(8, y + 20, q, 'fg', 16) + arrow(210, y + 14, 250, y + 14, 'muted', 1.8)
    b += box(256, y, 118, 28, c, 1.8) + text(315, y + 20, h[:8], c, 17, 'middle', 600) + text(256, y + 47, r, c, 14)
b = b.replace('没有这个编号，去调模型，存下来', '没存过：调模型，存下来').replace('有，直接返回上次的回答', '存过：直接返回').replace('没有，又要调一次模型', '没存过：再调一次模型')
figs['fig9'] = fig(480, 192, '三个请求的指纹：前两个相同，第三个少一个问号就完全不同', b, '图 9　三个请求先后到达。第三个只少了一个问号，指纹从第一位起就不一样。')

# 图 10：缓存省多少
b = ''
for k, (t, v, c) in enumerate((('不缓存', COST['m'], 'muted'), ('响应缓存', C_RESP, 'muted'), ('再加 prompt cache', C_PC, 'muted'))):
    y = 8 + k * 46; w_ = 240 * v / COST['m']; x0 = 150
    b += text(x0 - 10, y + 21, t, 'fg', 15, 'end') + rect(x0, y, w_, 30, c) + (box(x0 + w_, y, 240 - w_, 30, 'line', 1.4, 4, '4 3') if k else '') + text(x0 + 250, y + 21, usd(v), 'fg', 16)
figs['fig10'] = fig(480, 8 + 3 * 46, '全用中档时，两种缓存各省多少', b, '图 10　全用中档的一天。两种缓存省的是不同的部分，可以叠加。')

# 图 11：派活
def agent(x, y, w, h, t, c, sub=None): return box(x, y, w, h, c, 2.2) + text(x + w / 2, y + (h / 2 + 6 if not sub else 24), t, c, 16, 'middle', 600) + (text(x + w / 2, y + 45, sub, 'fg', 14, 'middle') if sub else '')
XS = [84, 240, 396]
b = agent(160, 8, 160, 54, '主 Agent', 'accent', '用户的问题')
for x, c in zip(XS, M.CITIES):
    b += arrow(240 + (x - 240) * 0.35, 64, x, 128, 'accent') + agent(x - 62, 130, 124, 54, '子 Agent', 'ok', f'只知道查{c}')
    b += text(x, 208, 'find_station', 'muted', 14, 'middle') + text(x, 228, 'get_hourly', 'muted', 14, 'middle')
b += text(100, 92, '便条 ①', 'accent', 15, 'middle') + text(256, 100, '②', 'accent', 15) + text(352, 92, '③', 'accent', 15)
figs['fig11'] = fig(480, 238, '主 Agent 写三张便条，派给三个子 Agent', b, '图 11　三张便条，三个新的循环。子 Agent 只看得到自己那张便条，看不到用户的原话，也看不到彼此。')

# 图 12：交回来
b = agent(160, 8, 160, 34, '主 Agent', 'accent') + text(330, 31, f"写报告时读 {M.TEAM['lead'][-1][0]} 个 token", 'fg', 14)
sc = 92 / 1900
for x, c, s in zip(XS, M.CITIES, M.TEAM['subs']):
    h = s[-1][0] * sc; y = 232 - h
    b += rect(x - 30, y, 60, h, 'ok', 3, 0.4) + text(x, 252, f'{c}：{i_(s[-1][0])}', 'fg', 15, 'middle')
    b += box(x - 40, 96, 80, 26, 'ok', 2) + text(x, 114, f'结论 {s[-1][1] - 1}', 'ok', 15, 'middle') + arrow(x, 94, 240 + (x - 240) * 0.35, 46, 'ok')
b += line(8, 232, 472, 232, 'line') + text(8, 272, '子 Agent 写结论之前，窗口里有多少 token', 'muted', 14)
figs['fig12'] = fig(480, 280, '每个子 Agent 读了一千八百多个 token，只交回二十几个', b, '图 12　每个子 Agent 的窗口里都有整整 48 行预报（绿色柱子），交回去的只有上面那一小段结论。')

# 图 13 / 14 / 16：甘特图
GX0 = 78
def gantt(rows, T, y0=8, rh=34, axis=10):
    sc_ = (468 - GX0) / T; s = ''; y = y0
    for name, col, segs in rows:
        if name is None: y += 14; continue
        s += text(GX0 - 8, y + 19, name, col, 15, 'end')
        for a, c, k, lab in segs:
            x, w_ = GX0 + a * sc_, (c - a) * sc_
            if k == 'wait': s += box(x + 1, y + 3, w_ - 2, 20, 'warn', 1.5, 3, '4 3') + (text(x + w_ / 2, y + 18, lab, 'warn', 14, 'middle') if lab else '')
            else: s += rect(x, y + 1, w_ - 1.5, 24, k, 3, 0.45 if lab else None) + (text(x + w_ / 2, y + 19, lab, 'fg', 14, 'middle') if lab else '')
        y += rh
    s += line(GX0, y + 2, 468, y + 2, 'line')
    for v in range(0, int(T) + 1, axis): s += text(GX0 + v * sc_, y + 20, f'{v}' + (' s' if v == 0 else ''), 'muted', 14, 'middle')
    return s, y + 26, sc_
B_, S_h, H_ = SUMT['北京'], SUMT['上海'], SUMT['合肥']
rows = [('单 Agent', 'fg', [(0, B_, 'muted', '北京 8'), (B_, B_ + S_h, 'muted', '上海 10'), (B_ + S_h, 30, 'muted', '合肥 12'), (30, 35, 'fg', None)]), (None, None, None),
        ('主 Agent', 'accent', [(0, 3, 'accent', None), (3, 17, 'wait', '等子 Agent'), (17, 22, 'fg', None)])]
for k, c in enumerate(M.CITIES):
    t = SUMT[c]; sg = [(3, 3 + t, 'ok', f'{c} {t}'), (3 + t, 5 + t, 'fg', None)]
    if 5 + t < 17: sg.append((5 + t, 17, 'wait', None))
    rows.append((f'子 {k+1}', 'ok', sg))
b, h, sc_ = gantt(rows, 35)
b += line(GX0 + 22 * sc_, 48, GX0 + 22 * sc_, h - 24, 'accent', 1.6, '3 4') + text(GX0 + 22 * sc_ + 8, 75, '22 s 交报告', 'accent', 15)
figs['fig13'] = fig(480, h, '单 Agent 逐个查与主从并行的时间线', b, '图 13　蓝色是派活 3 s，绿色后面那一小段是写结论 2 s，单 Agent 和主 Agent 末尾那段是写报告 5 s，橙色虚框是在等。最慢的合肥决定了主 Agent 什么时候能动笔。')
b, h, sc_ = gantt([('逐个查', 'fg', rows[0][2]), ('主从', 'accent', [(0, 3, 'accent', None), (3, 15, 'ok', '最慢的合肥 12'), (15, 17, 'fg', None), (17, 22, 'fg', None)]),
                   ('一圈三城', 'fg', [(0, 2, 'muted', None), (2, 12, 'muted', '一起等 10'), (12, 17, 'fg', None)])], 35)
b += text(GX0 + 22 * sc_ + 8, 8 + 34 + 19, '22 s', 'fg', 15) + text(GX0 + 17 * sc_ + 8, 8 + 68 + 19, '17 s', 'fg', 15)
figs['fig14'] = fig(480, h, '三种做法的总时间', b, '图 14　第三行：一个 Agent，第 1 圈查三个站号（2 s），第 2 圈查三份预报（10 s），第 3 圈写报告（5 s）。')

# 图 15：放大以后谁先满
X = lambda i: 62 + (i - 1) / 30 * 398; Y = lambda c: 18 + (320000 - c) / 320000 * 216
b = ''
for c in (0, 100000, 200000, 300000): b += line(62, Y(c), 460, Y(c), 'line', 1) + text(56, Y(c) + 5, f'{c//1000}K' if c else '0', 'muted', 14, 'end')
b += line(62, Y(150000), 460, Y(150000), 'warn', 2, '6 4') + text(66, Y(150000) - 7, '150K', 'warn', 15)
b += line(X(1), Y(ctx(1)), X(N1), Y(ctx(N1)), 'fg', 3) + line(X(1), Y(ctx(1)), X(N2), Y(ctx(N2)), 'ok', 6)
b += dot(X(OVER), Y(ctx(OVER)), 'warn', 6) + text(X(OVER) + 12, Y(ctx(OVER)) + 18, f'第 {OVER} 次就超了', 'warn', 15)
b += dot(X(N1), Y(ctx(N1)), 'fg', 5) + text(X(N1) - 12, Y(ctx(N1)) + 2, f'单 Agent {i_(ctx(N1))}', 'fg', 15, 'end')
b += dot(X(N2), Y(ctx(N2)), 'ok', 7) + text(X(N2) + 14, Y(ctx(N2)) + 16, f'每个子 Agent {i_(ctx(N2))}', 'ok', 15)
b += dot(X(2), Y(LEADC[1]), 'accent', 5) + text(X(5) + 2, Y(LEADC[1]) - 1, f'主 Agent {i_(LEADC[1])}', 'accent', 15)
for i in (1, 11, 21, 31): b += text(X(i), 254, str(i), 'muted', 14, 'middle')
figs['fig15'] = fig(480, 262, '每次调用要读多少 token，单 Agent 与主从', b, '图 15　横轴是第几次调用，纵轴是这一次要读多少 token。三个子 Agent 走的是同一条绿线。')

# 图 16：一个等一个
segs1 = []; sub_rows = []; t0 = 0
names = ['挑城市', '排行程', '算预算']
for k, c in enumerate(M.CITIES):
    t = SUMT[c]; segs1.append((t0, t0 + 3, 'accent', None)); segs1.append((t0 + 3, t0 + 5 + t, 'wait', None))
    sub_rows.append((f'子 {k+1}', 'ok', [(t0 + 3, t0 + 3 + t, 'ok', f'{names[k]} {t}'), (t0 + 3 + t, t0 + 5 + t, 'fg', None)])); t0 += 5 + t
segs1.append((t0, t0 + 5, 'fg', None))
b, h, sc_ = gantt([('单 Agent', 'fg', [(0, 8, 'muted', '城市 8'), (8, 18, 'muted', '行程 10'), (18, 30, 'muted', '预算 12'), (30, 35, 'fg', None)]), (None, None, None), ('主 Agent', 'accent', segs1)] + sub_rows, 50)
b += text(GX0 + 35 * sc_ + 8, 27, '35 s', 'fg', 15)
figs['fig16'] = fig(480, h, '三个子任务一个等一个时的时间线', b, f'图 16　子任务排成一串，没有任何两个同时在跑。拆开反而用了 {T_CHAIN} s。')

# 图 17：结论里没有的东西
hr = [x for x in M.hourly('上海') if x['time'].startswith('周日')]; x0 = 20; cw = 440 / 24
b = text(x0, 20, '子 Agent 1 看到的：上海周日逐小时预报', 'ok', 15)
for i, x in enumerate(hr): b += rect(x0 + i * cw + 1, 32, cw - 2, 30, 'warn' if x['rain_mm'] else 'line', 2)
for i in (0, 6, 12, 18, 24): b += text(x0 + i * cw, 80, f'{i}:00', 'muted', 14, 'middle' if 0 < i < 24 else ('start' if i == 0 else 'end'))
b += arrow(240, 88, 240, 116, 'fg') + text(252, 108, '交回一句「周日下午有雨」', 'fg', 15)
b += text(x0, 140, '子 Agent 2 知道的', 'ok', 15)
for i in range(24):
    b += (box(x0 + i * cw + 1.5, 152, cw - 3, 28, 'warn', 1.4, 2, '3 3') if 12 <= i < 18 else rect(x0 + i * cw + 1, 151, cw - 2, 30, 'line', 2))
b += text(x0 + 15 * cw, 200, '哪几个小时？', 'warn', 15, 'middle')
wet = [i for i, x in enumerate(hr) if x['rain_mm']]; assert wet == [14, 15, 16, 17]
figs['fig17'] = fig(480, 208, '逐小时预报里下雨是 14 点到 18 点，结论里只剩下午有雨', b, f"图 17　橙色是下雨的钟点。原始数据 {i_(M.count(M.hourly_json('上海')))} 个 token，写明了 14:00 到 18:00 下雨；结论 {M.count(M.CONCL['上海'])} 个 token，只剩「下午」。")

# ———— 输出 ————
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
out = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab_src, flags=re.S)
assert '/*TOY*/' in out
(ROOT / 'public/labs/gateway-orchestration/index.html').write_text(out, encoding='utf-8')
if __name__ == '__main__':
    src = (HERE / 'article.src.md').read_text(encoding='utf-8')
    used = set(re.findall(r'\{\{(fig\d+)\}\}', src)); assert used == set(figs), (set(figs) - used, used - set(figs))
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
    left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
    plain = re.sub(r'\$\$.*?\$\$|(?<!\\)\$(?:\\.|[^$\\])+\$', '', re.sub(r'```.*?```|<figure.*?</figure>', '', src, flags=re.S), flags=re.S); assert '{,}' not in plain, [plain[m.start()-40:m.start()+20] for m in re.finditer(r'\{,\}', plain)][:5]
    (ROOT / 'src/content/blog/gateway-orchestration.md').write_text(src, encoding='utf-8')
    print(json.dumps({k: v for k, v in N.items() if len(v) < 60}, ensure_ascii=False))
