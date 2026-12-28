"""把这一讲用到的公开事实从 Hugging Face 取回来，写成 facts.json（toy.py 只读这个 json，不联网）。
运行：python3 labs-src/model-files/facts.py [缓存目录]
只取：config.json 等小文本、文件清单与大小、safetensors / GGUF 的文件头（HTTP Range）、分词器的词表与合并规则。不取权重。
只用标准库；分词部分照 tokenizer.json 里写的正则和合并规则手写了一遍。
"""
import collections, json, pathlib, struct, sys, unicodedata, urllib.request
HERE = pathlib.Path(__file__).resolve().parent
CACHE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
HF = 'https://huggingface.co/'
def get(url, a=None, b=None):
    key = ''.join(c if c.isalnum() else '_' for c in url[len(HF):]) + (f'_{a}_{b}' if a is not None else '')
    if CACHE and (CACHE / key).exists(): return (CACHE / key).read_bytes()
    r = urllib.request.Request(url, headers={'Range': f'bytes={a}-{b}'} if a is not None else {})
    with urllib.request.urlopen(r, timeout=120) as f: d = f.read()
    if a is not None: assert len(d) == b - a + 1, (url, len(d))
    if CACHE: CACHE.mkdir(parents=True, exist_ok=True); (CACHE / key).write_bytes(d)
    return d
raw = lambda repo, f: get(f'{HF}{repo}/raw/main/{f}')
part = lambda repo, f, a, b: get(f'{HF}{repo}/resolve/main/{f}', a, b)
api = lambda repo: json.loads(get(f'{HF}api/models/{repo}?blobs=true'))
js = lambda b: json.loads(b.decode('utf-8'))
out = {'retrieved': '2026-12-28'}

# ———— Qwen3-0.6B：整个文件夹 ————
R = 'Qwen/Qwen3-0.6B'; A = api(R); head8 = part(R, 'model.safetensors', 0, 7); n = struct.unpack('<Q', head8)[0]
header = part(R, 'model.safetensors', 8, 8 + n - 1).decode('utf-8')
tc = js(raw(R, 'tokenizer_config.json'))
out['q06'] = dict(repo=R, sha=A['sha'], files=[[s['rfilename'], s['size']] for s in A['siblings'] if s['rfilename'] != '.gitattributes'],
                  config=js(raw(R, 'config.json')), gen=js(raw(R, 'generation_config.json')), head8=head8.hex(), hlen=n, header=header, hub_total=A['safetensors']['total'])

# ———— 分片的例子 Qwen3-8B，以及计算器里的另外几个模型 ————
R8 = 'Qwen/Qwen3-8B'; A8 = api(R8); idx = js(raw(R8, 'model.safetensors.index.json'))
sh = [s for s in A8['siblings'] if s['rfilename'].endswith('.safetensors')]
out['q8'] = dict(sha=A8['sha'], shards=[[s['rfilename'], s['size'], struct.unpack('<Q', part(R8, s['rfilename'], 0, 7))[0]] for s in sh],
                 total_size=idx['metadata']['total_size'], weight_map=idx['weight_map'])
out['models'] = {}
for r in ('Qwen/Qwen3-0.6B', 'Qwen/Qwen3-8B', 'Qwen/Qwen3-32B', 'NousResearch/Meta-Llama-3-8B'):
    a = api(r); out['models'][r] = dict(config=js(raw(r, 'config.json')), hub_total=a['safetensors']['total'], bytes=sum(s['size'] for s in a['siblings'] if s['rfilename'].endswith('.safetensors')))

# ———— 分词器：词表、合并规则、特殊 token，真的切几段文字 ————
vocab = js(raw(R, 'vocab.json')); merges = [l for l in raw(R, 'merges.txt').decode('utf-8').split('\n')[1:] if l]
added = {v['content']: int(k) for k, v in tc['added_tokens_decoder'].items()}
rank = {tuple(m.split(' ')): i for i, m in enumerate(merges)}
bs = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256)); cs = bs[:]; k = 0
for b in range(256):
    if b not in bs: bs.append(b); cs.append(256 + k); k += 1
B2U = {b: chr(c) for b, c in zip(bs, cs)}; U2B = {v: k for k, v in B2U.items()}
isL = lambda c: unicodedata.category(c)[0] == 'L'
isN = lambda c: unicodedata.category(c)[0] == 'N'
def pretok(s):
    """tokenizer.json 的 pre_tokenizer 正则，按从左到右的六个分支手写。"""
    i, res = 0, []
    while i < len(s):
        j = i
        low = s[i:i + 3].lower()
        ap = next((x for x in ("'re", "'ve", "'ll", "'s", "'t", "'m", "'d") if low.startswith(x)), None)
        if ap: j = i + len(ap)
        else:
            p = i + 1 if (s[i] not in '\r\n' and not isL(s[i]) and not isN(s[i])) else i     # [^\r\n\p{L}\p{N}]?\p{L}+
            if p < len(s) and isL(s[p]):
                while p < len(s) and isL(s[p]): p += 1
                j = p
            elif isN(s[i]): j = i + 1                                                          # \p{N}
            else:
                p = i + 1 if s[i] == ' ' else i; q = p                                         # ' ?[^\s\p{L}\p{N}]+[\r\n]*'
                while q < len(s) and not s[q].isspace() and not isL(s[q]) and not isN(s[q]): q += 1
                if q > p:
                    while q < len(s) and s[q] in '\r\n': q += 1
                    j = q
                else:
                    q = i
                    while q < len(s) and s[q].isspace(): q += 1
                    nl = max([t for t in range(i, q) if s[t] in '\r\n'], default=-1)
                    if nl >= 0: j = nl + 1                                                     # \s*[\r\n]+
                    else: j = q if q == len(s) or q == i + 1 else q - 1                        # \s+(?!\S) | \s+
        assert j > i, (s, i); res.append(s[i:j]); i = j
    return res
def bpe(w):
    p = [B2U[b] for b in w.encode('utf-8')]
    while len(p) > 1:
        c = min(((rank.get((a, b), 1 << 30), i) for i, (a, b) in enumerate(zip(p, p[1:]))))
        if c[0] == 1 << 30: break
        i = c[1]; p[i:i + 2] = [p[i] + p[i + 1]]
    return [(bytes(U2B[c] for c in t).decode('utf-8', 'replace'), vocab[t]) for t in p]
import re
SP = re.compile('(' + '|'.join(re.escape(t) for t in sorted(added, key=len, reverse=True)) + ')')
def enc(s):
    r = []
    for seg in SP.split(s):
        if not seg: continue
        if seg in added: r.append([seg, added[seg], 1])
        else: r += [[t, i, 0] for w in pretok(seg) for t, i in bpe(w)]
    return r
def ids_to_text(ids):
    inv = {i: t for t, i in vocab.items()}
    return b''.join(bytes(U2B[c] for c in inv[i]) for i in ids).decode('utf-8', 'replace')
QS = ['17 × 3 等于多少？', '上海现在天气怎么样？', '用一句话介绍合肥。']
chatml = lambda q: f'<|im_start|>user\n{q}<|im_end|>\n'                                       # Qwen3 自带模板，只有一条用户消息、不带工具时的结果
chatml_gen = '<|im_start|>assistant\n'
l3 = lambda q: f'<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n{q}<|eot_id|>'  # Llama 3 自带模板
l3_gen = '<|start_header_id|>assistant<|end_header_id|>\n\n'
strips = {}
for q in QS:
    strips[q] = {'qwen': [enc(chatml(q)), enc(chatml(q) + chatml_gen)], 'llama': [enc(l3(q)), enc(l3(q) + l3_gen)], 'none': [enc(q), enc(q)]}
out['tok'] = dict(vocab=len(vocab), max_id=max(vocab.values()), merges=len(merges), first_merges=merges[:3], added=added,
                  cat=enc('小猫坐在'), strips=strips, template=tc['chat_template'], l3_template=js(raw('NousResearch/Meta-Llama-3-8B-Instruct', 'tokenizer_config.json'))['chat_template'])
assert ids_to_text([i for _, i, _ in out['tok']['cat']]) == '小猫坐在'

# ———— GGUF：同一个模型的几种量化，逐个矩阵的格式 ————
RG = 'unsloth/Qwen3-0.6B-GGUF'; AG = api(RG); size = {s['rfilename']: s['size'] for s in AG['siblings']}
T = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'f', 7: '?', 10: 'Q', 11: 'q', 12: 'd'}
class Rd:
    def __init__(s, b, p=0): s.b, s.p = b, p
    def n(s, f): v = struct.unpack_from('<' + f, s.b, s.p)[0]; s.p += struct.calcsize('<' + f); return v
    def st(s): n = s.n('Q'); v = s.b[s.p:s.p + n]; s.p += n; return v.decode('utf-8', 'replace')
def kvs(r, nk):
    res = []
    for _ in range(nk):
        a = r.p; k = r.st(); t = r.n('I')
        if t == 8: v = r.st()
        elif t == 9:
            et, m = r.n('I'), r.n('Q')
            if et == 8: v = [r.st() for _ in range(m)][:3]
            else: v = list(struct.unpack_from(f'<{m}{T[et]}', r.b, r.p))[:3]; r.p += m * struct.calcsize('<' + T[et])
            v = {'array': m, 'head': v}
        else: v = r.n(T[t])
        res.append([k, v if not isinstance(v, str) or len(v) < 80 else v[:77] + '…', r.p - a])
    return res
def infos(r, nt):
    res = []
    for _ in range(nt):
        nm = r.st(); nd = r.n('I'); d = [r.n('Q') for _ in range(nd)]; res.append((nm, d, r.n('I'), r.n('Q')))
    return res
b = part(RG, 'Qwen3-0.6B-Q4_K_M.gguf', 0, 6799999); r = Rd(b, 4); ver, nt, nk = r.n('I'), r.n('Q'), r.n('Q'); meta = kvs(r, nk); kv_end = r.p; ti = infos(r, nt)
g = dict(repo=RG, sha=AG['sha'], magic=b[:4].decode(), version=ver, n_tensors=nt, n_kv=nk, meta=meta, kv_end=kv_end, head_end=r.p,
         tensors=[[n_, d] for n_, d, _, _ in ti], offsets=[o for _, _, _, o in ti], files={})
g['files']['Q4_K_M'] = dict(size=size['Qwen3-0.6B-Q4_K_M.gguf'], head_end=r.p, types=[t for _, _, t, _ in ti])
for q in ('Q2_K', 'Q3_K_M', 'Q4_K_S', 'Q5_K_M', 'Q6_K', 'Q8_0'):
    b = part(RG, f'Qwen3-0.6B-{q}.gguf', 5900000, 5961999); i = b.find(b'output_norm.weight') - 8; r = Rd(b, i); t2 = infos(r, nt)
    assert [[x[0], x[1]] for x in t2] == g['tensors']
    g['files'][q] = dict(size=size[f'Qwen3-0.6B-{q}.gguf'], head_end=5900000 + r.p, types=[t for _, _, t, _ in t2])
AO = api('Qwen/Qwen3-0.6B-GGUF'); g['official'] = dict(total=AO['gguf']['total'], files=[[s['rfilename'], s['size']] for s in AO['siblings'] if s['rfilename'].endswith('.gguf')])
g['q8_q4km'] = next(s['size'] for s in api('Qwen/Qwen3-8B-GGUF')['siblings'] if s['rfilename'] == 'Qwen3-8B-Q4_K_M.gguf')
out['gguf'] = g
(HERE / 'facts.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('facts.json', (HERE / 'facts.json').stat().st_size, 'B')
print('小猫坐在', out['tok']['cat'], '词表', len(vocab), '规则', len(merges), '特殊', len(added))
for q in QS:
    for k, v in strips[q].items(): print(k, len(v[1]), [x[0] + ('*' if x[2] else '') for x in v[1]])
