"""核对 DeepSeek-V4-Flash 的参数个数：只读官方权重文件的文件头（张量名和形状，约 8 MB），不下载权重。
运行（要联网）：python3 labs-src/mixture-of-experts/v4flash_headers.py
2026-12-28 的结果：主模型 284,332,240,471 个，其中路由专家 277,025,390,592 个；toy.py 里的 V4['other'] 就是这里的 other。
专家权重以 4 位存、两个数拼成 1 个 I8，所以 I8 的个数要乘 2；scale 是量化的缩放因子，不算参数；MTP 模块另计。
"""
import json, struct, urllib.request, collections, concurrent.futures as cf
BASE = 'https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash/resolve/main/'
def get(f, a=None, b=None):
    r = urllib.request.Request(BASE + f, headers={'User-Agent': 'curl/8', **({'Range': f'bytes={a}-{b}'} if b else {})})
    with urllib.request.urlopen(r, timeout=60) as h:
        assert not b or h.status == 206; return h.read()
def header(f):
    n = struct.unpack('<Q', get(f, 0, 7))[0]; assert n < 5_000_000; h = json.loads(get(f, 8, 7 + n)); h.pop('__metadata__', None); return h
files = sorted(set(json.loads(get('model.safetensors.index.json'))['weight_map'].values())); cnt = collections.Counter()
with cf.ThreadPoolExecutor(8) as ex:
    for h in ex.map(header, files):
        for k, v in h.items():
            if k.startswith('mtp') or k.endswith('.scale') or v['dtype'] == 'I64': continue
            p = 1
            for s in v['shape']: p *= s
            kind = 'routed' if '.experts.' in k else 'shared' if 'shared_experts' in k else 'embed' if k.startswith(('embed', 'head.')) else 'router' if '.gate.' in k else 'other'
            cnt[kind] += p * (2 if v['dtype'] == 'I8' else 1)
print({k: f'{v:,}' for k, v in cnt.items()}, '合计', f'{sum(cnt.values()):,}')
