"""「下载一个模型，下载到的是什么」一讲的贯穿算例：文章分镜图、文中数字与实验页共用这组数。
运行：python3 labs-src/model-files/toy.py
  → 把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好，写到 src/content/blog/model-files.md
  → 写 labs-src/model-files/toy.json，填进 public/labs/model-files/index.html 的 /*TOY*/…/*END*/
  → 写 public/labs/model-files/data.js（真实的文件头与分词结果，实验 03–06 用）
只用标准库；公开事实来自 facts.json（由 facts.py 从 Hugging Face 取回），GPT-4o 词表用 node 跑同源分词器（tok.mjs）。
"""
import io, json, math, pathlib, pickle, pickletools, re, struct, subprocess, contextlib
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FX = json.loads((HERE / 'facts.json').read_text(encoding='utf-8'))
def tok(ids, texts):
    r = subprocess.run(['node', str(HERE / 'tok.mjs')], input=json.dumps({'ids': ids, 'texts': texts}), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

# ———— 第一部分：量化那一讲的 2 × 4 小矩阵，写成一个 safetensors 文件 ————
W = json.loads((ROOT / 'labs-src/weight-quantization/toy.json').read_text())['W']
assert W == [[0.49, -0.32, 1.4, -0.62], [0.14, 0.08, -0.21, 0.17]]
FLAT = [v for r in W for v in r]
def bf16(v):                                         # FP32 就近舍入到前 16 位，平局取偶
    x = struct.unpack('>I', struct.pack('>f', v))[0]; return ((x + 0x7fff + ((x >> 16) & 1)) >> 16) & 0xffff
def bf16v(b): return struct.unpack('>f', struct.pack('>I', b << 16))[0]
H16 = [bf16(v) for v in FLAT]; DATA = b''.join(struct.pack('<H', h) for h in H16); BACK = [bf16v(h) for h in H16]
HEAD = '{"W":{"dtype":"BF16","shape":[2,4],"data_offsets":[0,16]}}'
FILE = struct.pack('<Q', len(HEAD)) + HEAD.encode() + DATA
assert len(HEAD) == 58 and len(FILE) == 82 and f'{H16[1]:04X}' == 'BEA4' and DATA[2:4].hex() == 'a4be'
json.loads(HEAD)
BASE = 8 + len(HEAD)
def addr(r, c, cols=4, size=2, base=BASE, begin=0): return base + begin + (r * cols + c) * size
assert FILE[addr(0, 1):addr(0, 1) + 2] == b'\xa4\xbe' and addr(1, 2) == 78
ASF16 = list(struct.unpack('<8e', DATA)); ASF32 = list(struct.unpack('<4f', DATA))
PAD = (8 - len(HEAD) % 8) % 8; PADDED = 8 + len(HEAD) + PAD + 16

# ———— 第二部分：真的 Qwen3-0.6B ————
Q = FX['q06']; C = Q['config']; FILES = Q['files']; FTOT = sum(s for _, s in FILES); FSIZE = dict(FILES)['model.safetensors']
HJ = json.loads(Q['header']); META = HJ.pop('__metadata__'); HL = Q['hlen']; assert len(Q['header'].encode()) == HL == struct.unpack('<Q', bytes.fromhex(Q['head8']))[0]
def config_tensors(c):
    """只看 config，推出每个矩阵的名字和形状（Qwen3 的结构）。"""
    L, d, h, g, dh, ff, V = (c[k] for k in ('num_hidden_layers', 'hidden_size', 'num_attention_heads', 'num_key_value_heads', 'head_dim', 'intermediate_size', 'vocab_size'))
    t = {'model.embed_tokens.weight': [V, d], 'model.norm.weight': [d]}
    for i in range(L):
        p = f'model.layers.{i}.'
        t |= {p + 'self_attn.q_proj.weight': [h * dh, d], p + 'self_attn.k_proj.weight': [g * dh, d], p + 'self_attn.v_proj.weight': [g * dh, d], p + 'self_attn.o_proj.weight': [d, h * dh],
              p + 'self_attn.q_norm.weight': [dh], p + 'self_attn.k_norm.weight': [dh], p + 'mlp.gate_proj.weight': [ff, d], p + 'mlp.up_proj.weight': [ff, d], p + 'mlp.down_proj.weight': [d, ff],
              p + 'input_layernorm.weight': [d], p + 'post_attention_layernorm.weight': [d]}
    if not c['tie_word_embeddings']: t['lm_head.weight'] = [V, d]
    return t
prod = lambda s: math.prod(s)
CT = config_tensors(C); extra = {k: v['shape'] for k, v in HJ.items() if k not in CT}
assert extra == {'lm_head.weight': [151936, 1024]} and all(HJ[k]['shape'] == s for k, s in CT.items())     # 除了 lm_head，名字和形状一一对上
P = sum(prod(s) for s in CT.values()); PF = sum(prod(v['shape']) for v in HJ.values()); EMB = prod(CT['model.embed_tokens.weight'])
LAY = {k.split('.', 3)[3]: s for k, s in CT.items() if k.startswith('model.layers.0.')}; LAYN = sum(prod(s) for s in LAY.values())
ATT = sum(prod(s) for k, s in LAY.items() if k.startswith('self_attn') and 'norm' not in k); MLP = sum(prod(s) for k, s in LAY.items() if k.startswith('mlp')); NRM = LAYN - ATT - MLP
assert P == 596049920 and PF == P + EMB == Q['hub_total'] and FSIZE == 8 + HL + 2 * PF
off = 0
for k, v in HJ.items(): assert v['data_offsets'] == [off, off + 2 * prod(v['shape'])]; off += 2 * prod(v['shape'])
KVN = 2 * C['num_hidden_layers'] * C['num_key_value_heads'] * C['head_dim']; CTX = C['max_position_embeddings']
# Qwen3-8B：停一下的答案、分片
C8 = FX['models']['Qwen/Qwen3-8B']['config']; T8 = config_tensors(C8); P8 = sum(prod(s) for s in T8.values()); assert P8 == FX['models']['Qwen/Qwen3-8B']['hub_total']
S8 = FX['q8']; WM = S8['weight_map']; assert S8['total_size'] == 2 * P8 and set(WM) == set(T8)
SHB = {f: 2 * sum(prod(T8[k]) for k, w in WM.items() if w == f) for f, _, _ in S8['shards']}
for f, size, hl in S8['shards']: assert size == 8 + hl + SHB[f]
# 每片最多 4 GB：按「词表、逐层、末尾的归一化、出口」的顺序放，再放下一个矩阵就会超过 4 × 10⁹ B
SUB = ['self_attn.q_proj', 'self_attn.k_proj', 'self_attn.v_proj', 'self_attn.o_proj', 'self_attn.q_norm', 'self_attn.k_norm', 'mlp.gate_proj', 'mlp.up_proj', 'mlp.down_proj', 'input_layernorm', 'post_attention_layernorm']
ORDER8 = ['model.embed_tokens.weight'] + [f'model.layers.{i}.{s}.weight' for i in range(36) for s in SUB] + ['model.norm.weight', 'lm_head.weight']; assert set(ORDER8) == set(T8)
for a, z in zip(ORDER8, ORDER8[1:]):
    if WM[a] != WM[z]: assert SHB[WM[a]] <= 4e9 < SHB[WM[a]] + 2 * prod(T8[z])
assert [WM[k] for k in ORDER8] == sorted(WM[k] for k in ORDER8)

# ———— 第三部分：分词器与模板 ————
TK = FX['tok']; CAT = TK['cat']; IDS = [i for _, i, _ in CAT]; QUES = '上海现在天气怎么样？'
G4 = tok(IDS, ['小猫坐在']); G4D = G4['o200k']['dec']
ROWB = 2 * C['hidden_size']; EB = HJ['model.embed_tokens.weight']['data_offsets'][0]; ROWA = 8 + HL + EB + IDS[1] * ROWB
STQ, STL = TK['strips'][QUES]['qwen'][1], TK['strips'][QUES]['llama'][1]
assert ''.join(t for t, _, _ in STQ) == '<|im_start|>user\n' + QUES + '<|im_end|>\n<|im_start|>assistant\n'
NTOK = TK['vocab'] + len(TK['added']); SPARE = C['vocab_size'] - NTOK

# ———— 第四部分：GGUF ————
G = FX['gguf']; BLK = {0: (1, 4, 'FP32'), 8: (32, 34, 'Q8_0'), 10: (256, 84, 'Q2_K'), 11: (256, 110, 'Q3_K'), 12: (256, 144, 'Q4_K'), 13: (256, 176, 'Q5_K'), 14: (256, 210, 'Q6_K')}
def account(q):
    f = G['files'][q]; by = {}; data = 0
    for (n, d), ty in zip(G['tensors'], f['types']):
        k = prod(d); b, s, nm = BLK[ty]; assert k % b == 0; size = k // b * s
        e = by.setdefault(nm, [0, 0, 0]); e[0] += 1; e[1] += k; e[2] += size; data += -(-size // 32) * 32
    head = -(-f['head_end'] // 32) * 32; assert head + data == f['size'], q
    return dict(by=by, data=data, head=head, bpw=data * 8 / P, size=f['size'])
AC = {q: account(q) for q in G['files']}; A4 = AC['Q4_K_M']; assert sum(prod(d) for _, d in G['tensors']) == P == G['official']['total']
Q6L = {k: [i for i in range(28) if G['files']['Q4_K_M']['types'][[n for n, _ in G['tensors']].index(f'blk.{i}.{k}.weight')] == 14] for k in ('attn_v', 'ffn_down')}
assert Q6L['attn_v'] == Q6L['ffn_down'] and len(Q6L['attn_v']) == 14
GK = {k: n for k, _, n in G['meta']}; VOCB = sum(GK['tokenizer.ggml.' + k] for k in ('tokens', 'token_type', 'merges')); TIB = G['head_end'] - G['kv_end']; KVREST = G['kv_end'] - 24 - VOCB - GK['tokenizer.chat_template']
GNT = G['n_tensors']; assert GNT == len(G['tensors']) == len(HJ) - 1
A8 = dict((n, s) for n, s in FX['gguf']['official']['files'])

# ———— 第五部分：旧格式（pickle）。只调用 print ————
class Demo:
    def __reduce__(self): return (print, ('读文件的时候，我被执行了',))
PK = pickle.dumps(Demo(), protocol=2); buf = io.StringIO()
with contextlib.redirect_stdout(buf): pickle.loads(PK)
assert buf.getvalue() == '读文件的时候，我被执行了\n' and len(PK) == 73 and [o.name for o, _, _ in pickletools.genops(PK) if o.name in ('GLOBAL', 'REDUCE')] == ['GLOBAL', 'REDUCE']

# ———— 文中用到的数字 ————
c0 = lambda v: f'{v:,}'
cx = lambda v: f'{v:,}'.replace(',', '{,}')                   # 公式里的千分位
gb = lambda v, k=2: f'{v / 1e9:.{k}f}'
mb = lambda v, k=0: f'{v / 1e6:.{k}f}'
f4 = lambda v: f'{v:.4f}'.replace('-', '−')
N = {
    'ftot': gb(FTOT), 'fshare': f'{FSIZE / FTOT * 100:.1f}%', 'nfiles': str(len(FILES)), 'data_hex1': DATA[:8].hex(' '), 'data_hex2': DATA[8:].hex(' '), 'len_hex': struct.pack('<Q', 58).hex(' '),
    'v01': f'{BACK[1]:.7f}', 'v12': f'{BACK[6]:.10f}'.rstrip('0').replace('-', '−'), 'h12': f'{H16[6]:04X}',
    'f32a': f4(ASF32[0]), 'f32b': f4(ASF32[1]), 'f32c': f4(ASF32[2]), 'f32d': f4(ASF32[3]), 'pad': str(PAD), 'padded': str(PADDED),
    'fs': c0(FSIZE), 'fsx': cx(FSIZE), 'hl': c0(HL), 'hlx': cx(HL), 'h8': ' '.join(Q['head8'][i:i + 4] for i in range(0, 16, 4)), 'hread': c0(8 + HL), 'hreadx': cx(8 + HL), 'hpct': f'{(8 + HL) / FSIZE * 100:.4f}%', 'ntens': str(len(HJ)), 'nct': str(len(CT)),
    'att': cx(ATT), 'mlp': cx(MLP), 'nrm': cx(NRM), 'layn': cx(LAYN), 'all': cx(28 * LAYN), 'emb': cx(EMB), 'embp': c0(EMB), 'p': cx(P), 'pp': c0(P), 'p2': cx(2 * P), 'p2gb': gb(2 * P), 'fgb': gb(FSIZE),
    'gap': cx(FSIZE - 2 * P), 'gap2': cx(FSIZE - 2 * P - 8 - HL), 'pf': cx(PF), 'pfp': c0(PF), 'layn0': c0(ATT + MLP),
    'kvn': cx(KVN), 'kvb': cx(2 * KVN), 'kvkb': f'{2 * KVN / 1000:.0f}', 'ctx': c0(CTX), 'ctxx': cx(CTX), 'kvall': gb(2 * KVN * CTX), 'kvr': f'{2 * KVN * CTX / (2 * P):.1f}',
    'p8': cx(P8), 'p8p': c0(P8), 'id0': str(IDS[0]), 'id1': str(IDS[1]), 'id2': str(IDS[2]), 'g0': G4D[0].strip(), 'g1': G4D[1], 'g2': G4D[2], 'g4v': c0(G4['o200k']['vocab']), 'g4ids': '、'.join(map(str, G4['o200k']['enc'][0])),
    'eb': cx(EB), 'rowa': cx(ROWA), 'rowoff': cx(IDS[1] * ROWB), 'rowap': c0(ROWA), 'rowend': c0(ROWA + ROWB - 1), 'nvoc': c0(TK['vocab']), 'nmer': c0(TK['merges']), 'nadd': str(len(TK['added'])), 'ntok': c0(NTOK), 'spare': str(SPARE),
    'ntq': str(len(STQ)), 'ntl': str(len(STL)), 'ntd': str(len(STL) - len(STQ)),
    'nw8': str(len(WM)), 'sum8': c0(sum(s for _, s, _ in S8['shards'])), 'hs8': c0(sum(h for _, _, h in S8['shards'])), 'ts8': c0(S8['total_size']), 'gb8': gb(S8['total_size']),
    'ghead': c0(A4['head']), 'gheadmb': mb(A4['head'], 2), 'vocmb': mb(VOCB, 2), 'vocshare': f'{VOCB / A4["head"] * 100:.1f}%', 'gdata': c0(A4['data']), 'gdatax': cx(A4['data']), 'gsize': c0(A4['size']), 'gsizemb': mb(A4['size']), 'bpw4': f'{A4["bpw"]:.2f}',
    'q4n': c0(A4['by']['Q4_K'][1]), 'q4b': c0(A4['by']['Q4_K'][2]), 'q6n': c0(A4['by']['Q6_K'][1]), 'q6b': c0(A4['by']['Q6_K'][2]), 'fpn': c0(A4['by']['FP32'][1]), 'fpb': c0(A4['by']['FP32'][2]),
    'q4c': str(A4['by']['Q4_K'][0]), 'q6c': str(A4['by']['Q6_K'][0]), 'fpc': str(A4['by']['FP32'][0]), 'embshare': f'{EMB / P * 100:.0f}%', 'emb8share': f'{2 * EMB * 4 / P8 * 100:.0f}%',
    'est8': gb(P8 * 4.89 / 8), 'd8mb': mb(G['q8_q4km'] - P8 * 4.89 / 8), 'gnt': str(GNT), 'bpwlay': f'{(A4["data"] - EMB * 210 / 256) * 8 / (P - EMB):.2f}', 'real8': gb(G['q8_q4km']), 'real8b': c0(G['q8_q4km']), 'pkn': str(len(PK)), 'pkhex': PK.hex(' '), 'cat_ids': '、'.join(map(str, IDS)),
}
for q in AC: N['s_' + q] = mb(AC[q]['size']); N['b_' + q] = f'{AC[q]["bpw"]:.2f}'
def shape(k): s = LAY[k]; return f'{s[0]} × {s[1]}' if len(s) == 2 else f'{s[0]}'
ROWS = [('q_proj', '$W_Q$', 'self_attn.q_proj.weight'), ('k_proj', '$W_K$', 'self_attn.k_proj.weight'), ('v_proj', '$W_V$', 'self_attn.v_proj.weight'), ('o_proj', '$W_O$', 'self_attn.o_proj.weight'),
        ('gate_proj', r'$W_{\text{gate}}$', 'mlp.gate_proj.weight'), ('up_proj', r'$W_{\text{up}}$', 'mlp.up_proj.weight'), ('down_proj', r'$W_{\text{down}}$', 'mlp.down_proj.weight')]
N['shaperows'] = '\n'.join(f'| `{a}` {b} | {shape(k)} | {c0(prod(LAY[k]))} |' for a, b, k in ROWS)

# ———— SVG 小工具：颜色只用 CSS 变量。整讲：权重数据 accent 蓝，目录与配置 ok 绿，长度那 8 B warn 橙；出错的地方也用 warn ————
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def t(x, y, s, col='fg', size=16, a='start', b=False, mono=False):
    ex = (' font-weight="600"' if b else '')
    st = f'fill:var(--{col})' + (';font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace' if mono else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{a}"{ex} style="{st}">{esc(s)}</text>'
def ln(x1, y1, x2, y2, col='line', w=1.5, dash=''):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" style="stroke:var(--{col});stroke-width:{w}{";stroke-dasharray:" + dash if dash else ""}"/>'
def rect(x, y, w, h, col='line', op=1, rx=4, stroke='', sw=1.5):
    st = f'fill:var(--{col});fill-opacity:{op}' if col else 'fill:none'
    if stroke: st += f';stroke:var(--{stroke});stroke-width:{sw}'
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" rx="{rx}" style="{st}"/>'
def arrow(x1, y1, x2, y2, col, w=2, L=8):
    an = math.atan2(y2 - y1, x2 - x1); bx, by = x2 - L * math.cos(an), y2 - L * math.sin(an)
    p = [(x2 - L * math.cos(an + k * .45), y2 - L * math.sin(an + k * .45)) for k in (1, -1)]
    return ln(x1, y1, bx, by, col, w) + f'<path d="M{x2:.1f} {y2:.1f} L{p[0][0]:.1f} {p[0][1]:.1f} L{p[1][0]:.1f} {p[1][1]:.1f} z" style="fill:var(--{col})"/>'
def fig(w, h, label, body, cap):
    return f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>'
def d2(v, k=2): return f'{v:.{k}f}'.replace('-', '−')
figs = {}

# 图 1：文件夹清单
ROLE = {'model.safetensors': ('accent', ''), 'tokenizer.json': ('fg', '文字怎么切、编成几号'), 'vocab.json': ('fg', '词表（旧写法）'), 'merges.txt': ('fg', '合并规则（旧写法）'), 'README.md': ('muted', '说明书'), 'LICENSE': ('muted', '许可证'),
        'tokenizer_config.json': ('fg', '特殊 token、对话模板'), 'config.json': ('ok', '矩阵多大、搭几层'), 'generation_config.json': ('ok', '抽 token 的默认设置')}
def size(v): return f'{v / 1e9:.3f} GB' if v >= 1e9 else f'{v / 1e6:.2f} MB' if v >= 1e6 else f'{v / 1e3:.1f} KB' if v >= 1e3 else f'{v} B'
b = ''
for i, (n, s) in enumerate(sorted(FILES, key=lambda f: -f[1])):
    y = 8 + i * 29; col, role = ROLE[n]
    b += t(6, y + 16, n, col, 15, b=n in ('model.safetensors', 'config.json')) + t(246, y + 16, size(s), 'muted', 15, 'end') + rect(258, y + 2, 216 * s / FSIZE, 18, col if col != 'fg' else 'muted', rx=min(4, 108 * s / FSIZE))
    b += t(270, y + 16, role, 'muted', 14)
figs['fig1'] = fig(480, 8 + 9 * 29, 'Qwen3-0.6B 文件夹里的 9 个文件和大小', b, f'图 1　Qwen3-0.6B 的文件夹。条的长度按真实大小画：权重文件一个占了 {N["fshare"]}，其余 8 个短得看不出来。')

# 图 2：−0.32 的 16 位 → 十六进制 → 文件里的两个字节
bits = f'{H16[1]:016b}'; cw = 26; x0 = 18; gx = lambda i: x0 + i * cw + (i // 4) * 9
b = t(x0, 20, '−0.32 的 16 位（BF16）', 'muted', 15)
for i, c in enumerate(bits): b += rect(gx(i) + 1, 30, cw - 2, 30, 'accent', .22) + t(gx(i) + cw / 2, 51, c, 'fg', 16, 'middle')
hx = f'{H16[1]:04X}'
for k in range(4):
    xc = (gx(4 * k) + gx(4 * k + 3) + cw) / 2
    b += arrow(xc, 64, xc, 88, 'muted', 1.6, 7) + t(xc, 109, hx[k], 'accent', 20, 'middle', True)
X1, X2 = (gx(0) + gx(7) + cw) / 2, (gx(8) + gx(15) + cw) / 2
for xc, s in ((X1, '高位字节'), (X2, '低位字节')): b += t(xc, 109, s, 'muted', 14, 'middle')
b += arrow(X1, 122, X2, 168, 'accent') + arrow(X2, 122, X1, 168, 'accent')
for xc, s in ((X1, DATA[2:3].hex()), (X2, DATA[3:4].hex())): b += rect(xc - 34, 174, 68, 34, 'accent', .22, stroke='accent') + t(xc, 197, s, 'fg', 18, 'middle', True)
b += t((X1 + X2) / 2, 197, '文件里', 'muted', 15, 'middle')
figs['fig2'] = fig(480, 218, '负 0.32 的 16 位每 4 位写成一个十六进制字符，得到 BEA4，存进文件时低位字节在前', b, '图 2　每 4 位写成一个字符，得到 BEA4。看两条交叉的箭头：存进文件时，低位的字节 A4 放在前面。')

# 图 3：同样 16 个字节，三种读法
b = ''
for i, x in enumerate(DATA): b += rect(8 + i * 29, 8, 27, 28, 'accent', .22) + t(8 + i * 29 + 13.5, 27, f'{x:02x}', 'fg', 15, 'middle')
def block(x, title, vals, cols, col, good):
    s = t(x, 72, title, col, 15, b=True); w = 144 / cols if cols == 4 else 52
    for i, v in enumerate(vals):
        r, c = divmod(i, cols); s += rect(x + c * w, 82 + r * 27, w - 2, 25, col, .22, 3) + t(x + c * w + w / 2 - 1, 100 + r * 27, d2(v), 'fg', 13.5, 'middle')
    return s
b += block(8, 'BF16，2 行 4 列', BACK, 4, 'accent', 1) + block(170, 'BF16，4 行 2 列', BACK, 2, 'warn', 0) + block(328, 'FP16，2 行 4 列', ASF16, 4, 'warn', 0)
b += t(8, 212, '对', 'accent', 15, b=True) + t(170, 212, '数对，位置乱了', 'warn', 15, b=True) + t(328, 212, '没一个对', 'warn', 15, b=True)
figs['fig3'] = fig(480, 222, '同样的 16 个字节按三种方式读出三个不同的矩阵', b, '图 3　上面是同一串 16 个字节，下面是三种读法。右边那种每个数都像模像样，光看数字发现不了读错了。')

# 图 4：82 个字节全部摆出来
cw, x0 = 27.8, 33; b = ''
def seg_of(i): return 'warn' if i < 8 else 'ok' if i < BASE else 'accent'
for r in range(6): b += t(26, 27 + r * 41, str(r * 16), 'muted', 13, 'end')
for i, x in enumerate(FILE):
    r, c = divmod(i, 16); X, Y = x0 + c * cw, 6 + r * 41; col = seg_of(i)
    b += rect(X + .8, Y, cw - 1.6, 37, col, .22, 3) + t(X + cw / 2, Y + 17, f'{x:02x}', 'fg', 14, 'middle')
    if col == 'ok': b += t(X + cw / 2, Y + 32, chr(x), 'ok', 13, 'middle', True)
b += t(x0 + 2 * cw + 14, 6 + 5 * 41 + 24, '橙：目录多长（8 B）　绿：目录（58 B）　蓝：数据（16 B）', 'muted', 14)
figs['fig4'] = fig(480, 252, '82 个字节的权重文件，每行 16 个字节', b, '图 4　整个文件，一格一个字节，左边是行首的位置（从 0 数）。绿色格子下面写着这个字节代表的字符，连起来就是那段 JSON。')

# 图 5：读出第 1 行第 2 个数
sc = 462 / 82; xs = [9, 9 + 8 * sc, 9 + BASE * sc, 9 + 82 * sc]; b = ''
def bar(y, hot):
    s = ''
    for k, col in enumerate(('warn', 'ok', 'accent')): s += rect(xs[k] + .7, y, xs[k + 1] - xs[k] - 1.4, 20, col, .9 if k == hot else .22, 3)
    return s
b += t(9, 20, '① 读最前面 8 B，得到 58', 'warn', 15, b=True) + bar(28, 0)
b += t(9, 80, '② 再读 58 B：W 是 BF16，2 行 4 列，从数据区第 0 B 开始', 'ok', 15, b=True) + bar(88, 1)
b += t(xs[0], 126, '0', 'muted', 13) + t(xs[1], 126, '8', 'muted', 13, 'middle') + t(xs[2], 126, '66', 'muted', 13, 'middle') + t(xs[3], 126, '82', 'muted', 13, 'end')
b += t(9, 158, '③ 前面有 1 个数，每个 2 B：66 + 1 × 2 = 68', 'accent', 15, b=True)
for i, x in enumerate(DATA):
    X = 9 + i * 28.9; hot = i in (2, 3); b += rect(X + .8, 168, 27.3, 30, 'accent', .75 if hot else .22, 3) + t(X + 14.4, 188, f'{x:02x}', 'bg' if hot else 'fg', 15, 'middle', hot)
    if i % 2 == 0: b += t(X + 14.4, 214, str(66 + i), 'accent' if hot else 'muted', 13, 'middle', hot)
b += t(9 + 3 * 28.9, 240, 'a4 be → BEA4 → −0.3203125', 'accent', 15, 'middle', True).replace('text-anchor="middle"', 'text-anchor="start"').replace(f'x="{9 + 3 * 28.9:.1f}"', f'x="{9 + 2 * 28.9:.1f}"')
figs['fig5'] = fig(480, 250, '分三步从文件里读出第 1 行第 2 个数', b, '图 5　三步读出一个数。上面两条是整个文件，按真实比例画；最下面是放大后的数据区，数字是字节的位置。')

# 图 6：真文件的布局
sc = 462 / FSIZE; X = lambda o: 9 + (8 + HL + o) * sc; b = ''
b += t(9, 20, f'目录 {N["hl"]} B，列着 {len(HJ)} 个矩阵，开头几个是：', 'ok', 15, b=True) + rect(9, 30, 462, 98, 'ok', .1, 6)
for i, k in enumerate(list(HJ)[:4]):
    v = HJ[k]; b += t(18, 50 + i * 21, k.replace('model.layers.0.', 'layers.0.').replace('model.', '').replace('.weight', ''), 'fg', 14) + t(232, 50 + i * 21, '[' + ', '.join(map(str, v['shape'])) + ']', 'muted', 14) + t(462, 50 + i * 21, f'{v["data_offsets"][0]:,} 起', 'muted', 14, 'end')
b += ln(9, 170, 9, 131, 'ok', 2)
b += t(17, 158, '目录在这条细线里', 'ok', 14)
segs = [('lm_head', 'lm_head.weight', .85), ('embed_tokens', 'model.embed_tokens.weight', .6)]
for lab, k, op in segs:
    o = HJ[k]['data_offsets']; b += rect(X(o[0]) + .5, 170, (o[1] - o[0]) * sc - 1, 34, 'accent', op, 2) + t(X((o[0] + o[1]) / 2), 224, lab, 'accent', 14, 'middle')
for i in range(28):
    o0 = HJ[f'model.layers.{i}.input_layernorm.weight']['data_offsets'][0]; b += rect(X(o0) + .5, 170, 2 * LAYN * sc - 1, 34, 'accent', .3, 1)
lx = [HJ[f'model.layers.{i}.input_layernorm.weight']['data_offsets'][0] for i in range(28)]
b += t((X(min(lx)) + 471) / 2, 224, '28 层，每层 31.5 MB', 'accent', 14, 'middle')
figs['fig6'] = fig(480, 234, 'Qwen3-0.6B 权重文件的布局，目录和各个矩阵的位置', b, f'图 6　{N["fs"]} B 的文件，下面的长条按真实比例画。目录短到只剩左端一条细线，却说清了后面每一段是什么。')

# 图 7：一层里的 7 个矩阵，按比例
S = 33 / 1024; xs7 = 8; b = ''; base = 136; mid = []
for a, _, k in ROWS:
    r, c = LAY[k]; w, h = c * S, r * S; W7 = max(w, 45); xc = xs7 + W7 / 2; mid.append(xc)
    b += rect(xc - w / 2, base - h, w, h, 'accent', .3, 2, 'accent', 1.4)
    b += t(xc, base + 20, a.replace('_proj', ''), 'accent', 15, 'middle', True) + t(xc, base + 39, f'{r} 行', 'muted', 13, 'middle') + t(xc, base + 55, f'{c} 列', 'muted', 13, 'middle'); xs7 += W7 + 12.5
b += t((mid[0] + mid[3]) / 2, 20, '注意力', 'fg', 15, 'middle') + t((mid[4] + mid[6]) / 2 + 30, 20, 'MLP', 'fg', 15, 'middle')
figs['fig7'] = fig(480, 200, '一层里 7 个矩阵的形状', b, '图 7　一层里的 7 个矩阵，按同一比例画。高是行数，宽是列数，全部由 config 里的 1024、3072、16、8、128 定下来。')

# 图 8：对账
sc = 458 / FSIZE; b = ''
def acc(y, title, segs, col='fg'):
    s = t(10, y, title, col, 15, b=True); x = 10
    for lab, n, op in segs: w = n * sc; s += rect(x + .7, y + 9, w - 1.4, 36, 'accent', op, 3) + t(x + w / 2, y + 32, lab, 'fg', 14, 'middle'); x += w
    return s, x
l2, e2 = 2 * (P - EMB), 2 * EMB
s, xe = acc(22, f'config 算出来的：{gb(2 * P, 3)} GB', [(f'28 层 {mb(l2)} MB', l2, .22), ('词表 311 MB', e2, .5)]); b += s
s, xf = acc(98, f'真的文件：{gb(FSIZE, 3)} GB', [(f'28 层 {mb(l2)} MB', l2, .22), ('embed_tokens', e2, .5), ('lm_head', e2, .5)]); b += s
b += ln(xe, 67, xe, 107, 'warn', 1.5, '4 3') + arrow(xe + 3, 49, xf - 1, 49, 'warn') + arrow(xf - 3, 49, xe + 1, 49, 'warn') + t((xe + xf) / 2, 40, '差 311 MB', 'warn', 15, 'middle', True)
b += t((xe + xf) / 2, 164, '又存了一份词表', 'warn', 15, 'middle', True)
figs['fig8'] = fig(480, 174, 'config 推出来的大小和真实文件大小的对账', b, '图 8　上面是由 config 推出的大小，下面是文件里真有的。多出来的那一段，正好和词表一样长。')

# 图 9：编号就是行号
b = t(74, 20, '编号', 'muted', 14, 'end') + t(166, 20, 'embed_tokens 的这一行', 'muted', 14, 'middle') + t(306, 20, '自己的词表', 'accent', 14, 'middle', True) + t(414, 20, 'GPT-4o 的词表', 'warn', 14, 'middle', True)
for i, ((w, n, _), g) in enumerate(zip(CAT, G4D)):
    y = 34 + i * 52
    b += t(74, y + 22, str(n), 'fg', 16, 'end', True)
    for j in range(12): b += rect(86 + j * 13.4, y + 4, 11.6, 25, 'accent', [.2, .5, .3, .7, .25, .4, .6, .2, .45, .3, .55, .35][(j * 5 + i * 7) % 12], 2)
    b += rect(262, y, 88, 33, 'accent', .22, 6, 'accent') + t(306, y + 22, w, 'fg', 17, 'middle') + rect(368, y, 92, 33, 'warn', .1, 6, 'warn') + t(414, y + 22, g.strip(), 'fg', 16, 'middle')
    b += t(166, y + 45, '⋮', 'muted', 14, 'middle') if i < 2 else ''
figs['fig9'] = fig(480, 178, '小猫坐在的三个编号对应词表的三行，换成 GPT-4o 的词表读出别的意思', b, '图 9　编号只说「第几行」。同样三行数，按 Qwen3 自己的词表读是「小」「猫」「坐在」，按 GPT-4o 的词表读，是右边三个不相干的片段。（中间蓝格的深浅是示意。）')

# 图 10：两套模板切出来的 token
MARKQ = {'<|im_start|>', '<|im_end|>'}
def tw(s, size=13): return sum(size if ord(c) > 0x2e7f or c == '↵' else size * .5 for c in s)
def strip(ps, y0, marks):
    s = ''; x = 8; y = y0
    for (p, _, sp), m in zip(ps, marks):
        lab = p.replace('\n', '↵').replace(' ', '␣'); w = 12 + tw(lab, 14)
        if x + w > 474: x = 8; y += 32
        col = 'accent' if sp else 'warn' if m else ''
        s += rect(x, y, w, 26, col or 'line', .22 if col else .35, 5, col or '', 1.3) + t(x + w / 2, y + 18, lab, 'fg', 14, 'middle'); x += w + 4
    return s, y + 26
def markl(ps):                                                    # 哪些碎块来自模板标记
    full = ''.join(p for p, _, _ in ps); spans = [m.span() for m in re.finditer(r'<\|[a-z_]+\|>', full)]; o = 0; r = []
    for p, _, _ in ps: r.append(any(a < o + len(p) and o < e for a, e in spans)); o += len(p)
    return r
b = t(8, 18, f'Qwen3 自己的模板：{len(STQ)} 个 token', 'accent', 15, b=True); s, y = strip(STQ, 28, markl(STQ)); b += s
b += t(8, y + 34, f'换成 Llama 3 的模板：{len(STL)} 个 token', 'warn', 15, b=True); ML = markl(STL); s, y = strip(STL, y + 44, ML); b += s
N['nbroken'] = str(sum(ML))
figs['fig10'] = fig(480, y + 8, '同一个问题套两种模板，被 Qwen3 的分词器切成的 token', b, '图 10　同一句话，都用 Qwen3 的分词器切。蓝框是特殊 token，一个标记只占一格；橙框是 Llama 3 的标记，Qwen3 不认识，切成了碎块。（↵ 是换行。）')

# 图 11：Qwen3-8B 的 5 片
def layers_of(f):
    full = [l for l in range(36) if all(w == f for k, w in WM.items() if k.startswith(f'model.layers.{l}.'))]
    some = [l for l in range(36) if l not in full and any(w == f for k, w in WM.items() if k.startswith(f'model.layers.{l}.'))]
    return full, some
b = ''; mx = max(s for _, s, _ in S8['shards'])
LABEL, CUT = [], []
for i, (f, s, h) in enumerate(S8['shards']):
    full, some = layers_of(f); lab = ('embed、' if WM['model.embed_tokens.weight'] == f else '') + (f'第 {full[0]}–{full[-1]} 层' if full else '') + ('、norm' if WM['model.norm.weight'] == f else '') + ('lm_head' if WM['lm_head.weight'] == f else ''); LABEL.append((full, some))
    y = 8 + i * 44; wv = 342 * s / mx
    b += t(6, y + 22, f'第 {i + 1} 片', 'fg', 15) + rect(56, y, wv, 32, 'accent', .28, 3) + t(56 + (wv / 2 if i < 4 else 10), y + 21, lab, 'fg', 14, 'middle' if i < 4 else 'start') + t(474, y + 21, f'{gb(s)} GB', 'muted', 14, 'end')
    if i < 3:                                                      # 被切开的层：这一片末尾和下一片开头
        l = [x for x in some if x in layers_of(S8['shards'][i + 1][0])[1]][0]; a = 2 * sum(prod(T8[k]) for k, w in WM.items() if w == f and k.startswith(f'model.layers.{l}.')); z = 2 * sum(prod(T8[k]) for k, w in WM.items() if w == S8['shards'][i + 1][0] and k.startswith(f'model.layers.{l}.'))
        wa, wz = 342 * a / mx, 342 * z / mx
        CUT.append(rect(56 + wv - wa, y, wa, 32, 'warn', .75, 2) + rect(56, y + 44, wz, 32, 'warn', .75, 2))
parts = re.findall(r'<rect[^>]*/>|<text.*?</text>', b); b = ''.join(p for p in parts if p.startswith('<rect')) + ''.join(CUT) + ''.join(p for p in parts if p.startswith('<text'))
figs['fig11'] = fig(480, 8 + 5 * 44 - 6, 'Qwen3-8B 的 5 个分片各装了哪些层', b, '图 11　Qwen3-8B 的 5 个文件（层从 0 数）。橙色是被切开的层：第 7、17、27 层，一部分矩阵在上一片，剩下的在下一片。')

# 图 12：文件夹 → GGUF
b = t(84, 20, '原来的文件夹', 'muted', 15, 'middle') + t(350, 20, '一个 .gguf 文件', 'muted', 15, 'middle')
L12 = [('config.json', 'ok', 50), ('tokenizer.json', 'fg', 92), ('对话模板', 'fg', 134), ('权重的目录', 'ok', 176), ('权重的数据', 'accent', 228)]
R12 = [('GGUF、版本、有几项', 'muted', '24 B', 34, 26), ('参数表：28 层、1024 …', 'ok', f'{KVREST / 1000:.1f} KB', 62, 30), ('词表和合并规则', 'fg', f'{mb(VOCB, 2)} MB', 94, 38), ('对话模板', 'fg', f'{GK["tokenizer.chat_template"] / 1000:.1f} KB', 134, 30), (f'{G["n_tensors"]} 个矩阵的目录', 'ok', f'{TIB / 1000:.1f} KB', 166, 30), ('权重（已压成 4 位、6 位）', 'accent', f'{mb(A4["data"], 1)} MB', 198, 74)]
for n, col, y in L12: b += rect(8, y - 6, 152, 32, col if col != 'fg' else 'muted', .22, 5) + t(84, y + 15, n, 'fg', 15, 'middle')
for n, col, sz, y, h in R12: b += rect(226, y, 248, h, col if col != 'fg' else 'muted', .22, 3) + t(234, y + h / 2 + 5, n, 'fg', 14) + t(467, y + h / 2 + 5, sz, 'muted', 14, 'end')
for (_, col, y), (_, _, _, y2, h) in zip(L12, R12[1:]): b += arrow(163, y + 10, 222, y2 + h / 2, col if col != 'fg' else 'muted', 1.8)
figs['fig12'] = fig(480, 280, '文件夹里的几个文件装进一个 GGUF 文件', b, '图 12　Qwen3-0.6B 的 Q4_K_M。左边这几样东西，都搬进了右边一个文件。右边的高度没按大小画，数字是真实大小。')

# 图 13：Q4_K_M 里哪些矩阵用了 6 位
NM = [('attn_q', 'q'), ('attn_k', 'k'), ('attn_v', 'v'), ('attn_output', 'o'), ('ffn_gate', 'gate'), ('ffn_up', 'up'), ('ffn_down', 'down')]
IX = {n: i for i, (n, _) in enumerate(G['tensors'])}; TY = G['files']['Q4_K_M']['types']; cw = 14.6; x0 = 62; b = ''
op = lambda ty: .92 if ty == 14 else .24
b += t(54, 21, '词表', 'fg', 15, 'end') + rect(x0, 6, 28 * cw - 1.5, 20, 'accent', op(TY[IX['token_embd.weight']]), 3)
for r, (k, lab) in enumerate(NM):
    y = 38 + r * 23; b += t(54, y + 14.5, lab, 'fg', 15, 'end')
    for i in range(28): b += rect(x0 + i * cw, y, cw - 1.5, 19, 'accent', op(TY[IX[f'blk.{i}.{k}.weight']]), 2)
yb = 38 + 7 * 23; b += t(x0, yb + 14, '第 0 层', 'muted', 14) + t(x0 + 28 * cw - 1.5, yb + 14, '第 27 层', 'muted', 14, 'end')
b += rect(140, yb + 26, 18, 16, 'accent', .92, 2) + t(164, yb + 39, 'Q6_K', 'fg', 15) + rect(250, yb + 26, 18, 16, 'accent', .24, 2) + t(274, yb + 39, 'Q4_K', 'fg', 15)
figs['fig13'] = fig(480, yb + 50, 'Q4_K_M 文件里每一层每个矩阵用的格式', b, '图 13　一格是一个矩阵。大多数是 4 位的 Q4_K；实心蓝格是 6 位的 Q6_K：整张词表，再加 14 层里的 v 和 down。')

# 图 14：两种读法
b = t(118, 22, '旧格式（pickle）', 'warn', 15, 'middle', True) + t(362, 22, 'safetensors', 'accent', 15, 'middle', True)
for i, s in enumerate(('找到函数 print', '准备参数', '调用它', '接着做下一条')): b += rect(12, 34 + i * 46, 212, 34, 'warn', .8 if i == 2 else .22, 6) + t(118, 56 + i * 46, s, 'bg' if i == 2 else 'fg', 15, 'middle', i == 2) + (arrow(118, 69 + i * 46, 118, 79 + i * 46, 'muted', 1.4, 6) if i < 3 else '')
for i, (s, c) in enumerate((('读 8 B：目录多长', 'warn'), ('读目录：名字、形状、位置', 'ok'), ('把字节搬进内存', 'accent'))): b += rect(246, 34 + i * 46, 230, 34, c, .22, 6) + t(361, 56 + i * 46, s, 'fg', 15, 'middle') + (arrow(361, 69 + i * 46, 361, 79 + i * 46, 'muted', 1.4, 6) if i < 2 else '')
b += t(361, 194, '没有「调用」这一步', 'muted', 15, 'middle')
figs['fig14'] = fig(480, 212, 'pickle 和 safetensors 的读法对比', b, '图 14　左边是照着文件里的指令一条条做，实心橙色那条就是在运行代码。右边三步都只是搬数。')

# ———— 输出 ————
toy = {'W': W, 'head': HEAD, 'hex': FILE.hex(), 'cat': CAT, 'ques': QUES}
(HERE / 'toy.json').write_text(json.dumps(toy, ensure_ascii=False))
def cfg_of(m):
    c = FX['models'][m]['config']; h = c['num_attention_heads']
    return dict(L=c['num_hidden_layers'], d=c['hidden_size'], h=h, g=c['num_key_value_heads'], dh=c.get('head_dim') or c['hidden_size'] // h, ff=c['intermediate_size'], V=c['vocab_size'], tie=c['tie_word_embeddings'], qk=c['model_type'] == 'qwen3', n=FX['models'][m]['hub_total'], bytes=FX['models'][m]['bytes'])
data = {'header': Q['header'], 'fsize': FSIZE, 'files': FILES, 'strips': TK['strips'],
        'models': {'Qwen3-0.6B': cfg_of('Qwen/Qwen3-0.6B'), 'Qwen3-8B': cfg_of('Qwen/Qwen3-8B'), 'Qwen3-32B': cfg_of('Qwen/Qwen3-32B'), 'Llama-3-8B': cfg_of('NousResearch/Meta-Llama-3-8B')},
        'gguf': {'tensors': G['tensors'], 'offsets': G['offsets'], 'meta': [[k, v] for k, v, _ in G['meta']], 'version': G['version'], 'files': {q: dict(size=f['size'], head=f['head_end'], types=f['types']) for q, f in G['files'].items()}}}
D = ROOT / 'public/labs/model-files'; js = '/* 由 labs-src/model-files/toy.py 生成：真实的文件头、配置和分词结果（Hugging Face，2026-12-28） */\nwindow.MF=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
(D / 'data.js').write_text(js, encoding='utf-8'); assert len(js.encode()) < 300_000
LAB = D / 'index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); lab2 = re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + json.dumps(toy, ensure_ascii=False) + '/*END*/', lab, flags=re.S); assert '/*TOY*/' in lab2; LAB.write_text(lab2, encoding='utf-8')
SRC = HERE / 'article.src.md'
if SRC.exists():
    src = SRC.read_text(encoding='utf-8'); unused = [k for k in figs if '{{' + k + '}}' not in src]
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', v)
    left = re.findall(r'\{\{[A-Za-z0-9:_]+\}\}', src); assert not left, left; assert not unused, unused
    assert '\n\n' not in ''.join(figs.values())
    (ROOT / 'src/content/blog/model-files.md').write_text(src, encoding='utf-8')
print(json.dumps(N, ensure_ascii=False, indent=0))
print('data.js', len(js.encode()), 'B；分片', LABEL)
