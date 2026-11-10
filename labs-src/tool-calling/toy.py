"""工具调用一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/tool-calling/toy.py
  → 生成 src/content/blog/tool-calling.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/tool-calling/toy.json（实验 06–08 用的同一组数，抄在实验页的 TOY 常量里）
token 数：特殊 token（<|im_start|> <|im_end|> <tool_call> </tool_call> <tool_response> </tool_response>）各算 1 个，
其余文字用实验页同源的 o200k 分词器数（count_tokens.mjs / tok_pieces.mjs）。
"""
import math, json, pathlib, re, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

def softmax(z):
    m = max(z); e = [math.exp(v - m) for v in z]; s = sum(e); return [v / s for v in e]
def sig(z): return 1 / (1 + math.exp(-z))
def node(script, payload):
    r = subprocess.run(['node', str(HERE / script)], input=json.dumps(payload), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

# ———— 第一部分：整段对话按 Qwen 的 Hermes 式模板写成一串 token ————
QUESTION = '上海现在天气怎么样？'
TOOL = {"type": "function", "function": {"name": "get_weather",
        "description": "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。",
        "parameters": {"type": "object", "properties": {"city": {"type": "string", "description": "城市名，例如 北京"}}, "required": ["city"]}}}
TOOL_JSON = json.dumps(TOOL, ensure_ascii=False)
SYS_HEAD = '你是一个乐于助人的助手。'
SYS = ('<|im_start|>system\n' + SYS_HEAD + '\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n'
       'You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n' + TOOL_JSON + '\n</tools>\n\n'
       'For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:\n<tool_call>\n'
       '{"name": <function-name>, "arguments": <args-json-object>}\n</tool_call><|im_end|>\n')
CALL_BODY = '\n{"name": "get_weather", "arguments": {"city": "上海"}}\n'
CALL = '<tool_call>' + CALL_BODY + '</tool_call><|im_end|>'
RESULT = json.dumps({"city": "上海", "temperature": 24, "unit": "C", "condition": "多云", "humidity": 71}, ensure_ascii=False)
FINAL_TEXT = '上海现在多云，气温 24 ℃，相对湿度 71%。'
FINAL = FINAL_TEXT + '<|im_end|>'
HDR = '<|im_start|>assistant\n'
USER_WRAP = '<|im_start|>user\n<|im_end|>\n'
RESP_WRAP = '\n<|im_start|>user\n<tool_response>\n\n</tool_response><|im_end|>\n'
SPECIAL = ['<|im_start|>', '<|im_end|>', '<tool_call>', '</tool_call>', '<tool_response>', '</tool_response>']
SP_RE = '(' + '|'.join(map(re.escape, SPECIAL)) + ')'
def count(s):
    parts = [p for p in re.split(SP_RE, s) if p]
    txt = [p for p in parts if p not in SPECIAL]
    return sum(node('count_tokens.mjs', txt)) + sum(1 for p in parts if p in SPECIAL)
T = {k: count(v) for k, v in dict(sys=SYS, tooljson=TOOL_JSON, userwrap=USER_WRAP, user=QUESTION, hdr=HDR, call=CALL,
                                  resp=RESULT, final=FINAL).items()}
T['respwrap'] = count('\n<|im_start|>user\n<tool_response>\n') + count('\n</tool_response><|im_end|>\n')
T['notool'] = count('<|im_start|>system\n' + SYS_HEAD + '<|im_end|>\n') + T['userwrap'] + T['user'] + T['hdr']
T['wraps'] = T['userwrap'] + 2 * T['hdr'] + T['respwrap']
T['program'] = T['sys'] + T['wraps']
T['model'] = T['call'] + T['final']
T['total'] = T['program'] + T['user'] + T['model'] + T['resp']
T['req1'] = T['sys'] + T['userwrap'] + T['user'] + T['hdr']                      # 第一次请求的输入
T['req2'] = T['req1'] + T['call'] + T['respwrap'] + T['resp'] + T['hdr']         # 第二次请求的输入
assert T['req2'] + T['final'] == T['total']
CALL_PIECES = ['<tool_call>'] + [p for p, _ in node('tok_pieces.mjs', [CALL_BODY])[0]['pieces']] + ['</tool_call>', '<|im_end|>']
assert len(CALL_PIECES) == T['call'], (len(CALL_PIECES), T['call'])

# ———— 第二部分：读完问题后，下一个 token 的四个候选 ————
CAND = ['上海', '<tool_call>', '抱歉', '请']
CAND_NOTE = ['凭印象直接答', '写便条，请程序去查', '说自己查不了', '反问用户']
Z0 = [2.0, 0.5, 1.0, 0.0]                         # 还没专门学过调工具的模型（示意）
TARGET = 1
EXPZ = [math.exp(v) for v in Z0]; SUMZ = sum(EXPZ)
P0 = [v / SUMZ for v in EXPZ]
LOSS0 = -math.log(P0[TARGET])
G0 = [P0[i] - (1 if i == TARGET else 0) for i in range(4)]
ETA = 1.0
Z1 = [Z0[i] - ETA * G0[i] for i in range(4)]
P1 = softmax(Z1); LOSS1 = -math.log(P1[TARGET])
z = Z0[:]; STEPS_P = [P0[TARGET]]
for _ in range(10):
    p = softmax(z); z = [z[i] - ETA * (p[i] - (1 if i == TARGET else 0)) for i in range(4)]
    STEPS_P.append(softmax(z)[TARGET])

# ———— 第三部分：便条里 21 个 token，模型各给多大概率（示意；第 1 个取自上面的 P0） ————
CALL_P = [P0[TARGET], 0.90, 0.85, 0.80, 0.95, 0.95, 0.60, 0.97, 0.95, 0.90, 0.85, 0.97, 0.90, 0.75, 0.97, 0.95, 0.85, 0.80, 0.90, 0.85, 0.50]
assert len(CALL_P) == len(CALL_PIECES)
CALL_L = [-math.log(p) for p in CALL_P]
DECIDE = {0: '要不要调', 6: '调哪个工具', 16: '参数填什么', 20: '写完就停'}
L_CALL_SUM = sum(CALL_L); L_DECIDE = sum(CALL_L[i] for i in DECIDE)

# ———— 第四部分：Toolformer 的筛选（概率为示意） ————
TF_TEXT = '上海现在的气温是 24 ℃，多云。'
TF_PIECES = [p for p, _ in node('tok_pieces.mjs', [TF_TEXT])[0]['pieces']]
TF_I = TF_PIECES.index('是') + 1                    # 在「是」后面插入调用
TF_NEXT = TF_PIECES[TF_I:TF_I + 5]
assert TF_NEXT == [' ', '24', ' ℃', '，', '多'], TF_NEXT
W_RAW = [max(0, 1 - 0.2 * t) for t in range(5)]; W_SUM = sum(W_RAW); W = [v / W_SUM for v in W_RAW]
TF_P = {'none': [0.95, 0.02, 0.90, 0.60, 0.25],     # 不插调用
        'call': [0.95, 0.03, 0.90, 0.60, 0.25],     # 只插调用，不给结果
        'full': [0.97, 0.90, 0.95, 0.65, 0.90]}     # 调用 + 结果
def wloss(ps): return sum(w * -math.log(p) for w, p in zip(W, ps))
TF_L = {k: wloss(v) for k, v in TF_P.items()}
TF_MINUS = min(TF_L['none'], TF_L['call']); TF_PLUS = TF_L['full']; TF_GAIN = TF_MINUS - TF_PLUS
TAU_F = 1.0
# 反例：结果帮不上忙的位置
TF2_TEXT = '上海是中国人口最多的城市之一。'
TF2_PIECES = [p for p, _ in node('tok_pieces.mjs', [TF2_TEXT])[0]['pieces']]
TF2_NEXT = TF2_PIECES[2:7]
TF2_P = {'none': [0.40, 0.30, 0.55, 0.70, 0.60], 'call': [0.40, 0.30, 0.55, 0.70, 0.60], 'full': [0.38, 0.30, 0.55, 0.70, 0.60]}
TF2_L = {k: wloss(v) for k, v in TF2_P.items()}
TF2_GAIN = min(TF2_L['none'], TF2_L['call']) - TF2_L['full']

# ———— 第五部分：教时机。两类 softmax：写便条 vs 直接答；分数 z = b + w·x ————
B0 = math.log(P0[TARGET] / (1 - P0[TARGET])); W0 = 0.0
def train(pos, neg, steps, eta=1.0):
    """pos 条正例（x=1，该调），neg 条反例（x=0，不该调）；每步把所有样本的梯度加起来。"""
    w, b = W0, B0; traj = [(w, b, sig(w + b), sig(b))]
    for _ in range(steps):
        pa, pb = sig(w + b), sig(b)
        gw = pos * (pa - 1); gb = pos * (pa - 1) + neg * (pb - 0)
        w -= eta * gw; b -= eta * gb
        traj.append((w, b, sig(w + b), sig(b)))
    return traj
TR_POS = train(1, 0, 10); TR_BOTH = train(1, 1, 10); TR_BOTH50 = train(1, 1, 50)

# ———— 第六部分：强化学习的一组 ————
RL_Q = '上海和北京现在哪个更热？'
RL = [('两个城市都查', '上海更热', 1.0), ('只查上海，北京凭印象', '北京更热', 0.0), ('一个都不查', '北京更热', 0.0), ('两个城市都查', '上海更热', 1.0)]
RL_R = [r for _, _, r in RL]; RL_MEAN = sum(RL_R) / 4
RL_STD = math.sqrt(sum((r - RL_MEAN) ** 2 for r in RL_R) / 4)
RL_ADV = [(r - RL_MEAN) / RL_STD for r in RL_R]


# ———— 实验 08 用：整段对话逐 token（谁写的；模型与工具部分的示意概率） ————
def pieces(s):
    out = []
    for part in [x for x in re.split(SP_RE, s) if x]:
        if part in SPECIAL: out.append(part)
        else: out += [q for q, _ in node('tok_pieces.mjs', [part])[0]['pieces']]
    return out
CTX = []
for seg_, who in [(SYS, 'p'), ('<|im_start|>user\n', 'p'), (QUESTION, 'u'), ('<|im_end|>\n', 'p'), (HDR, 'p'), (CALL, 'm'),
                  ('\n<|im_start|>user\n<tool_response>\n', 'p'), (RESULT, 't'), ('\n</tool_response><|im_end|>\n', 'p'), (HDR, 'p'), (FINAL, 'm')]:
    ps = pieces(seg_)
    if seg_ is CALL: pr = CALL_P
    elif seg_ is FINAL: pr = [0.60] + [0.90] * (len(ps) - 1)
    elif who == 't': pr = [0.03 if q.strip().isdigit() else (0.15 if any(ord(c) > 0x2e7f for c in q) else 0.80) for q in ps]
    else: pr = [None] * len(ps)
    CTX += [[q, who, (round(x, 4) if x is not None else None)] for q, x in zip(ps, pr)]
assert len(CTX) == T['total'], (len(CTX), T['total'])

# ———— 第七部分：并行（与实验 03 的默认值相同） ————
PAR_T = [('get_weather', 320), ('search_flights', 880), ('get_fx_rate', 160)]; PAR_M = 600
SERIAL = PAR_M * 4 + sum(ms for _, ms in PAR_T); PARALLEL = PAR_M * 2 + max(ms for _, ms in PAR_T)

# ———— 文中用到的数字 ————
f2 = lambda v: f'{v:.2f}'
f3 = lambda v: f'{v:.3f}'
pt = lambda v: f'{v*100:.1f}%'
N = {
    'e0': f3(EXPZ[0]), 'e1': f3(EXPZ[1]), 'e2': f3(EXPZ[2]), 'e3': f3(EXPZ[3]), 'sum': f3(SUMZ),
    'p0': f3(P0[0]), 'p1': f3(P0[1]), 'p2': f3(P0[2]), 'p3': f3(P0[3]),
    'p0pc': pt(P0[0]), 'p1pc': pt(P0[1]), 'p2pc': pt(P0[2]), 'p3pc': pt(P0[3]),
    'loss0': f3(LOSS0), 'g0': f3(G0[0]), 'g1': f3(-G0[1]), 'g2': f3(G0[2]), 'g3': f3(G0[3]),
    'z10': f3(Z1[0]), 'z11': f3(Z1[1]), 'z12': f3(Z1[2]), 'z13': f3(Z1[3]),
    'q0pc': pt(P1[0]), 'q1pc': pt(P1[1]), 'loss1': f3(LOSS1),
    'step3pc': pt(STEPS_P[3]), 'step5pc': pt(STEPS_P[5]), 'step10pc': pt(STEPS_P[10]),
    'onein': f'{1/P0[1]:.1f}',
    # token
    **{'t_' + k: str(v) for k, v in T.items()},
    't_tmpl': str(T['sys'] - T['tooljson']), 't_modelpc': pt(T['model'] / T['total']), 't_modelpc_m': pt(T['model'] / T['total']).replace('%', '\\%'),
    't_calltext': str(T['call'] - 3), 't_reqsum': str(T['req1'] + T['req2']),
    't_userall': str(T['user'] + T['userwrap']), 't_respall': str(T['resp'] + T['respwrap']),
    't_notmodel': str(T['total'] - T['model']), 't_extra': str(T['req1'] + T['req2'] - T['notool']),
    # 便条逐 token
    'lcallsum': f3(L_CALL_SUM), 'ldecide': f3(L_DECIDE), 'ldecidepc': pt(L_DECIDE / L_CALL_SUM), 'ldecidepc_m': pt(L_DECIDE / L_CALL_SUM).replace('%', '\\%'),
    'lc0': f3(CALL_L[0]), 'lc6': f3(CALL_L[6]), 'lc16': f3(CALL_L[16]), 'lc20': f3(CALL_L[20]), 'lc1': f3(CALL_L[1]),
    'lc0pc': pt(CALL_L[0] / L_CALL_SUM), 'lcmean': f3(L_CALL_SUM / len(CALL_L)),
    # Toolformer
    'w0': f3(W[0]), 'w1': f3(W[1]), 'w2': f3(W[2]), 'w3': f3(W[3]), 'w4': f3(W[4]),
    'tfnone': f3(TF_L['none']), 'tfcall': f3(TF_L['call']), 'tffull': f3(TF_L['full']),
    'tfminus': f3(TF_MINUS), 'tfgain': f3(TF_GAIN), 'tf2gain': f3(TF2_GAIN),
    'tf2none': f3(TF2_L['none']), 'tf2full': f3(TF2_L['full']),
    # 时机
    'b0': f3(B0), 'pnot': f3(1 - P0[1]),
    'rl_mean': f'{RL_MEAN:.1f}', 'rl_std': f'{RL_STD:.1f}',
    'serial': f'{SERIAL:,}', 'parallel': f'{PARALLEL:,}', 'saved': f'{SERIAL-PARALLEL:,}',
    'saved_model': f'{PAR_M*2:,}', 'saved_tool': f'{SERIAL-PARALLEL-PAR_M*2:,}',
}
sgn = lambda v, d=3: f'{v:.{d}f}'
for name, tr in (('pos', TR_POS), ('both', TR_BOTH)):
    for k in (0, 1, 2, 3, 5, 10):
        w, b, pa, pb = tr[k]
        N[f'{name}{k}w'] = sgn(w); N[f'{name}{k}b'] = sgn(b); N[f'{name}{k}pa'] = pt(pa); N[f'{name}{k}pb'] = pt(pb)
N['both50pa'] = pt(TR_BOTH50[50][2]); N['both50pb'] = pt(TR_BOTH50[50][3])
# 时机第一步的手算
pa0 = sig(W0 + B0); N.update({'tm_pa0': f3(pa0), 'tm_gA': f3(1 - pa0), 'tm_gbsum': sgn((pa0 - 1) + pa0), 'tm_gbabs': f3(abs((pa0 - 1) + pa0)),
                              'tm_ez': f3(math.exp(B0))})

# 表：便条逐 token
def code(t): return '`' + t.replace('\n', '↵').replace(' ', '␣').replace('|', '\\|') + '`'
rows = []
for i, (t, p, l) in enumerate(zip(CALL_PIECES, CALL_P, CALL_L)):
    rows.append(f'| {i+1} | {code(t)} | {p:.3f} | {l:.3f} | {DECIDE.get(i, "")} |')
N['calltable'] = '\n'.join(rows)
# 表：Toolformer
def tfrows(next_, P_):
    out = []
    for i, t in enumerate(next_):
        out.append(f'| {code(t) if t.strip() else "空格"} | ${W[i]:.3f}$ | ${P_["none"][i]:.2f}$ | ${P_["call"][i]:.2f}$ | ${P_["full"][i]:.2f}$ |')
    return '\n'.join(out)
N['tftable'] = tfrows(TF_NEXT, TF_P)
N['tf_none_terms'] = ' + '.join(f'{W[i]:.3f} \\times {-math.log(TF_P["none"][i]):.3f}' for i in range(5))
N['tf_ln_none'] = '、'.join(f'{-math.log(p):.3f}' for p in TF_P['none'])
N['tf_ln_full'] = '、'.join(f'{-math.log(p):.3f}' for p in TF_P['full'])
N['tf_none_prod'] = ' + '.join(f'{W[i] * -math.log(TF_P["none"][i]):.3f}' for i in range(5))
N['tf_full_prod'] = ' + '.join(f'{W[i] * -math.log(TF_P["full"][i]):.3f}' for i in range(5))
for k_ in ('none', 'full'):
    terms = [f'{W[i] * -math.log(TF_P[k_][i]):.3f}' for i in range(5)]
    N[f'tf_{k_}_prod_a'] = ' + '.join(terms[:3]); N[f'tf_{k_}_prod_b'] = ' + '.join(terms[3:])
N['tf_24_none'] = f3(W[1] * -math.log(TF_P['none'][1])); N['tf_24_full'] = f3(W[1] * -math.log(TF_P['full'][1]))
# 表：时机训练轨迹
def trrows(tr, ks=(0, 1, 2, 3, 5, 10)):
    return '\n'.join(f'| {k} | ${sgn(tr[k][0])}$ | ${sgn(tr[k][1])}$ | {pt(tr[k][2])} | {pt(tr[k][3])} |' for k in ks)
N['trpos'] = trrows(TR_POS); N['trboth'] = trrows(TR_BOTH)
N['rendered_sys'] = SYS.rstrip('\n')
N['tool_json_pretty'] = json.dumps(TOOL, ensure_ascii=False, indent=2)

# ———— SVG 小工具：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def arrow(x1, y1, x2, y2, col, w=2.2):
    ang = math.atan2(y2-y1, x2-x1); L = 10; a = 0.42
    bx, by = x2 - L*math.cos(ang)*0.8, y2 - L*math.sin(ang)*0.8
    p1 = (x2 - L*math.cos(ang-a), y2 - L*math.sin(ang-a)); p2 = (x2 - L*math.cos(ang+a), y2 - L*math.sin(ang+a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=4): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" {C(col)}/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n'
            f'<figcaption>{cap}</figcaption>\n</figure>')
def tw(s, size=15):   # 估算文字宽度：汉字按 1 个字宽，其余按 0.56
    return sum(size if ord(c) > 0x2e7f else size * 0.56 for c in s)
def bars2(labels, title_l, vals_l, title_r, vals_r, hi, hicol='accent', h=40, lx=118):
    b = text(lx, 24, title_l, 'muted', 16) + text(lx + 190, 24, title_r, 'muted', 16)
    mx = max(max(vals_l), max(vals_r))
    for i, t in enumerate(labels):
        y = 44 + i*h
        b += text(lx - 10, y + 18, t, hicol if i == hi else 'fg', 15, 'end')
        for x0, vals in ((lx, vals_l), (lx + 190, vals_r)):
            wv = 100 * vals[i] / mx; col = hicol if i == hi else 'line'
            b += rect(x0, y, wv, 24, col)
            b += text(x0 + wv + 6, y + 18, pt(vals[i]), hicol if i == hi else 'muted', 15)
    return b

figs = {}
# 图 1：四个候选
b = ''
for i, t in enumerate(CAND):
    y = 12 + i*44
    b += text(108, y + 19, t, 'accent' if i == TARGET else 'fg', 16, 'end', weight=600 if i == TARGET else None)
    wv = 150 * P0[i] / max(P0); col = 'accent' if i == TARGET else 'line'
    b += rect(118, y, wv, 26, col)
    b += text(118 + wv + 8, y + 19, f'{pt(P0[i])}　{CAND_NOTE[i]}', 'accent' if i == TARGET else 'muted', 15)
figs['fig1'] = fig(480, 12 + 4*44, '读完问题后下一个 token 的四个候选和各自的概率', b,
                   f'图 1　读完「{QUESTION}」之后，下一个 token 的四个候选。蓝色那一行是「写便条」，只有 {pt(P0[1])}（示意数字）。')

# 图 2：便条的 21 个 token
def strip(pieces, y0, hi=(), maxw=466, col='accent'):
    b = ''; x = 8; y = y0; lineh = 44
    for i, t in enumerate(pieces):
        s = t.replace('\n', '↵').replace(' ', '␣')
        w = 14 + tw(s, 15)
        if x + w > maxw + 8: x = 8; y += lineh
        c = 'warn' if i in hi else col
        b += box(x, y, w, 32, c, 2.4 if i in hi else 1.5)
        b += text(x + w/2, y + 21.5, s, c if i in hi else 'fg', 15, 'middle')
        x += w + 5
    return b, y + 32
body, yb = strip(CALL_PIECES, 10, hi=set(DECIDE))
figs['fig2'] = fig(480, yb + 10, '模型写出的便条被切成 21 个 token', body,
                   f'图 2　模型写出的便条，一个框是一个 token，共 {T["call"]} 个（↵ 是换行，␣ 是空格）。橙色的四个是真正要做决定的地方，其余都是格式。')

# 图 3：一次来回的五步（三条竖线：程序、模型、工具）
XP, XM, XT = 60, 250, 430
b = ''
for x, name, col in ((XP, '程序', 'fg'), (XM, '模型', 'accent'), (XT, '工具', 'ok')):
    b += box(x - 38, 8, 76, 30, col, 1.8) + text(x, 29, name, col, 16, 'middle', weight=600)
    b += f'<line x1="{x}" y1="38" x2="{x}" y2="394" {S_("line", 1.5, "4 4")}/>'
def step(y, x1, x2, col, label, sub=None):
    s = arrow(x1 + (6 if x2 > x1 else -6), y, x2 - (6 if x2 > x1 else -6), y, col)
    s += text((x1 + x2) / 2, y - 9, label, col, 15, 'middle')
    if sub: s += text((x1 + x2) / 2, y + 19, sub, 'muted', 14, 'middle')
    return s
b += step(84, XP, XM, 'fg', '① 工具清单 + 问题', f'{T["req1"]} token')
b += step(146, XM, XP, 'accent', '② 便条', f'{T["call"]} token')
b += step(208, XP, XT, 'fg', '③ 解析、校验，执行 get_weather("上海")')
b += step(262, XT, XP, 'ok', '结果：24 ℃，多云', f'{T["resp"]} token')
b += step(316, XP, XM, 'fg', '④ 接在后面，再发', f'{T["req2"]} token')
b += step(386, XM, XP, 'accent', '⑤ 最终回答', f'{T["final"]} token')
figs['fig3'] = fig(480, 414, '程序、模型、工具三方之间一次工具调用的五步', b,
                   '图 3　一次来回的五步。蓝色箭头是模型写出来的东西，只有 ② 和 ⑤；其余每一步都是程序在做。模型和工具之间没有任何一根线。')

# 图 4 / 图 6：整段上下文，谁写了什么
ROWS = [('程序', '系统提示与工具清单', T['sys'], 'muted', False), ('程序', '对话模板的标记', T['wraps'], 'muted', False),
        ('用户', '问题', T['user'], 'fg', False), ('模型', '便条', T['call'], 'accent', True),
        ('工具', '查到的结果', T['resp'], 'ok', False), ('模型', '最终回答', T['final'], 'accent', True)]
def ctx(mask):
    b = ''; mx = max(r[2] for r in ROWS)
    for i, (who, what, n, col, counted) in enumerate(ROWS):
        y = 8 + i * 38
        c = col if (not mask or counted) else 'line'
        b += text(8, y + 19, who, c if c != 'line' else 'muted', 15, weight=600) + text(48, y + 19, what, 'fg' if (not mask or counted) else 'muted', 15)
        wv = 190 * n / mx
        b += rect(200, y + 3, wv, 22, c if c != 'muted' else 'line')
        b += text(200 + wv + 8, y + 19, f'{n}' + ((' 　算损失' if counted else ' 　不算') if mask else ''), c if c not in ('line',) else 'muted', 15)
    return b, 8 + len(ROWS) * 38
body, hh = ctx(False)
figs['fig4'] = fig(480, hh + 2, '整段上下文里每一部分是谁写的、有多少 token', body,
                   f'图 4　整段对话 {T["total"]} 个 token 按「谁写的」分开。蓝色两行是模型写的，一共 {T["model"]} 个。')
body, hh = ctx(True)
figs['fig6'] = fig(480, hh + 2, '训练时只有模型写的两段计入损失', body,
                   f'图 6　同一段对话当训练样本用：只有蓝色的两段（{T["model"]} 个 token）算损失，其余 {T["total"]-T["model"]} 个只当上文读。')

# 图 5：Toolformer 三种前缀下的加权损失
b = ''; mx = max(TF_L.values()); x0 = 150; sc = 250 / mx
for i, (k, name) in enumerate((('none', '不插调用'), ('call', '只插调用，没有结果'), ('full', '调用 + 结果'))):
    y = 14 + i * 46
    col = 'accent' if k == 'full' else 'line'
    b += text(x0 - 10, y + 19, name, 'accent' if k == 'full' else 'fg', 15, 'end')
    b += rect(x0, y, TF_L[k] * sc, 26, col) + text(x0 + TF_L[k] * sc + 8, y + 19, f3(TF_L[k]), 'accent' if k == 'full' else 'muted', 15)
yb = 14 + 3 * 46 + 8
xa, xb_ = x0 + TF_PLUS * sc, x0 + TF_MINUS * sc
b += f'<line x1="{xa:.1f}" y1="{yb}" x2="{xa:.1f}" y2="{yb+14}" {S_("warn", 2)}/><line x1="{xb_:.1f}" y1="{yb}" x2="{xb_:.1f}" y2="{yb+14}" {S_("warn", 2)}/>'
b += f'<line x1="{xa:.1f}" y1="{yb+7}" x2="{xb_:.1f}" y2="{yb+7}" {S_("warn", 2)}/>'
b += text((xa + xb_) / 2, yb + 32, f'少了 {f3(TF_GAIN)}，超过门槛 1.0：留下', 'warn', 15, 'middle')
figs['fig5'] = fig(480, yb + 44, '同一段后文在三种前缀下的加权损失', b,
                   '图 5　同样五个后续 token，在三种前缀下的加权损失。看橙色那一段：有了结果，损失少了多少。')

# 图 7：便条逐 token 的损失
b = ''; mxl = max(CALL_L); bw = 16.5; gap = 5; x0 = 14; base = 176
for i, l in enumerate(CALL_L):
    x = x0 + i * (bw + gap); hgt = 130 * l / mxl
    col = 'warn' if i in DECIDE else 'accent'
    b += rect(x, base - max(hgt, 1.5), bw, max(hgt, 1.5), col, 2)
    b += text(x + bw/2, base + 17, str(i + 1), 'warn' if i in DECIDE else 'muted', 12, 'middle')
lab = {0: ('<tool_call>', 'start', 0), 6: ('get', 'middle', 0), 16: ('上海', 'middle', 0), 20: ('<|im_end|>', 'end', 0)}
for i, (s, anc, _) in lab.items():
    x = x0 + i * (bw + gap); hgt = 130 * CALL_L[i] / mxl
    xx = x if anc == 'start' else (x + bw if anc == 'end' else x + bw/2)
    b += text(xx, base - hgt - 8, f'{s} {CALL_L[i]:.2f}', 'warn', 14, anc)
figs['fig7'] = fig(480, base + 26, '便条里 21 个 token 各自的损失', b,
                   '图 7　便条里每个 token 的损失 −ln <i>p</i>（横轴是表里的序号）。橙色四根是决定点，蓝色的格式 token 几乎没有损失。')

# 图 8：SFT 一步前后
figs['fig8'] = fig(480, 44 + 4*40 + 6, 'SFT 一步之前与之后四个候选的概率',
                   bars2(CAND, '训练前', P0, '走一步之后', P1, TARGET),
                   f'图 8　朝「&lt;tool_call&gt;」走一步（学习率 1）：它从 {pt(P0[1])} 升到 {pt(P1[1])}，原来最高的「上海」降得最多。')

# 图 9：教时机，两种数据下 p 随步数变化
def chart(x0, title, tr):
    Wd, Hd, y0 = 190, 150, 44
    s = text(x0, 22, title, 'fg', 15, weight=600)
    s += f'<line x1="{x0}" y1="{y0+Hd}" x2="{x0+Wd}" y2="{y0+Hd}" {S_("line", 1.5)}/><line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0+Hd}" {S_("line", 1.5)}/>'
    X = lambda k: x0 + Wd * k / 10; Y = lambda p: y0 + Hd * (1 - p)
    for p_, lab_ in ((1, '100%'), (0.5, '50%'), (0, '0')):
        s += text(x0 - 6, Y(p_) + 5, lab_, 'muted', 13, 'end')
    s += f'<line x1="{x0}" y1="{Y(0.5):.1f}" x2="{x0+Wd}" y2="{Y(0.5):.1f}" {S_("line", 1, "3 4")}/>'
    for idx, col in ((2, 'accent'), (3, 'warn')):
        pts = ' '.join(f'{X(k):.1f},{Y(tr[k][idx]):.1f}' for k in range(11))
        s += f'<polyline points="{pts}" {S_(col, 2.5)}/>'
        s += f'<circle cx="{X(10):.1f}" cy="{Y(tr[10][idx]):.1f}" r="4" {C(col)}/>'
    ya, yb2 = Y(tr[10][2]), Y(tr[10][3])
    if abs(ya - yb2) < 18: ya, yb2 = (ya - 9, yb2 + 9) if ya < yb2 else (ya + 9, yb2 - 9)
    s += text(X(10) - 8, ya - 8, f'天气 {pt(tr[10][2])}', 'accent', 14, 'end')
    s += text(X(10) - 8, yb2 + (40 if tr[10][3] > tr[5][3] else 20), f'沸点 {pt(tr[10][3])}', 'warn', 14, 'end')
    s += text(x0, y0 + Hd + 18, '0', 'muted', 13, 'middle') + text(x0 + Wd, y0 + Hd + 18, '第 10 步', 'muted', 13, 'end')
    return s
b = chart(44, '只有该调的例子', TR_POS) + chart(284, '该调的 + 不该调的', TR_BOTH)
figs['fig9'] = fig(480, 222, '两种训练数据下，两个问题写便条的概率随训练步数的变化', b,
                   '图 9　纵轴是「写便条」的概率。蓝线是天气问题（该调），橙线是沸点问题（不该调）。左边两条线一起涨；右边才分得开。')

# 图 10：强化学习的一组
b = text(10, 22, '怎么做的', 'muted', 14) + text(206, 22, '最终回答', 'muted', 14) + text(300, 22, '奖励', 'muted', 14) + text(372, 22, '优势', 'muted', 14)
for i, ((how, ans, r), A) in enumerate(zip(RL, RL_ADV)):
    y = 36 + i * 42; col = 'ok' if r > 0 else 'warn'
    b += box(8, y, 186, 32, 'line', 1.5) + text(16, y + 21.5, how, 'fg', 14)
    b += text(206, y + 21.5, ans, col, 14) + text(314, y + 21.5, f'{r:.0f}', 'fg', 15, 'middle')
    cx = 410; wv = 40 * abs(A)
    b += rect(cx if A >= 0 else cx - wv, y + 6, wv, 20, col, 3)
    b += text(cx + (wv + 6 if A >= 0 else -wv - 6), y + 21.5, f'{A:+.0f}'.replace('-', '−'), col, 15, 'start' if A >= 0 else 'end')
b += f'<line x1="410" y1="32" x2="410" y2="{36+4*42}" {S_("muted", 1.2)}/>'
figs['fig10'] = fig(480, 36 + 4*42 + 6, '同一个问题的四条轨迹、奖励和组内优势', b,
                    '图 10　同一个问题跑 4 条轨迹。程序只看最终回答对不对；两个城市都查的两条优势是 +1，被加强。')

# 图 11：串行与并行
b = ''; span = SERIAL; x0 = 52; sc = (470 - x0) / span; y = 30
def tbar(a, c, yy, col, lab_=None):
    s = rect(x0 + a * sc, yy, max((c - a) * sc, 2), 18, col, 3)
    if lab_: s += text(x0 + (a + c) / 2 * sc, yy + 36, lab_, 'muted', 12, 'middle')
    return s
b += text(8, 20, f'串行：一轮调一个，共 {SERIAL:,} ms', 'warn', 15, weight=600)
cur = 0
for name, ms in PAR_T:
    b += tbar(cur, cur + PAR_M, y, 'line'); cur += PAR_M
    b += tbar(cur, cur + ms, y, 'warn'); cur += ms
b += tbar(cur, cur + PAR_M, y, 'line')
b += text(8, y + 14, '时间', 'muted', 13)
y2 = 104
b += text(8, y2 - 10, f'并行：一轮调三个，共 {PARALLEL:,} ms', 'accent', 15, weight=600)
b += tbar(0, PAR_M, y2, 'line')
for i, (name, ms) in enumerate(PAR_T):
    yy = y2 + 24 + i * 24
    b += tbar(PAR_M, PAR_M + ms, yy, 'accent')
    b += text(x0 + (PAR_M + ms) * sc + 6, yy + 14, f'{name} {ms} ms', 'muted', 13)
mx_ = max(ms for _, ms in PAR_T)
b += tbar(PAR_M + mx_, PAR_M * 2 + mx_, y2, 'line')
b += text(8, y2 + 14, '时间', 'muted', 13)
b += rect(x0, y2 + 106, 14, 14, 'line', 3) + text(x0 + 20, y2 + 118, f'模型生成一轮 {PAR_M} ms', 'muted', 13)
figs['fig11'] = fig(480, y2 + 128, '三个工具串行调用与并行调用的时间线', b,
                    '图 11　灰色是模型生成，彩色是工具在跑。串行要模型生成 4 轮，并行只要 2 轮。')

# ———— 输出 ————
toy = {'callPieces': CALL_PIECES, 'callP': [round(p, 4) for p in CALL_P], 'decide': DECIDE,
       'tokens': T, 'tf': {'next': TF_NEXT, 'p': TF_P, 'next2': TF2_NEXT, 'p2': TF2_P, 'tau': TAU_F},
       'b0': B0, 'w0': W0, 'ctx': CTX, 'w': W}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
LAB = ROOT / 'public/labs/tool-calling/index.html'
lab = LAB.read_text(encoding='utf-8')
lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S)
assert '/*TOY*/' in lab2
LAB.write_text(lab2, encoding='utf-8')
src = (HERE / 'article.src.md').read_text(encoding='utf-8')
for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src)
assert not left, left
(ROOT / 'src/content/blog/tool-calling.md').write_text(src, encoding='utf-8')
show = {k: v for k, v in N.items() if not k.endswith('table') and k not in ('rendered_sys', 'tool_json_pretty', 'trpos', 'trboth')}
print(json.dumps(show, ensure_ascii=False))
print('TF2 next', TF2_NEXT, '| steps p:', [round(v, 3) for v in STEPS_P])
print(N['trpos']); print(N['trboth'])
