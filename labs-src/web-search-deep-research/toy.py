"""联网搜索与深度研究一讲的贯穿算例：12 个网页的小互联网。文章分镜图、文中数字与实验页共用这组数据。
运行：python3 labs-src/web-search-deep-research/toy.py
  → 生成 src/content/blog/web-search-deep-research.md（把 article.src.md 里的 {{figN}} 与 {{n:名字}} 填好）
  → 写出 labs-src/web-search-deep-research/toy.json，并抄进实验页 /*TOY*/ … /*END*/ 之间
排名用 RAG 那一讲的 BM25（相邻两字当一个词，k1 = 1.5，b = 0.75）；token 数用实验页同源的 o200k 分词器（count_tokens.mjs）。
12 个网页、地名、网址全部是虚构的（.example 是专门留给示例用的域名后缀）。
"""
import math, json, pathlib, re, subprocess
from collections import Counter
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLUG = 'web-search-deep-research'

# ———— 小互联网：12 个网页（网站、网址、标题、发布日期、正文） ————
PAGES = [
 ('青竹镇政府网', 'qingzhu.example/culture', '青竹镇公共文化设施一览', '2026-03-10',
  '本镇现有公共图书馆两座：城东馆，竹溪路 18 号；河西馆，河西路 5 号。两馆都由青竹镇图书馆统一管理，一张读者证通借通还。文化站一处：镇中心广场 1 号，有排练厅和展厅。体育场地三处：镇体育馆、河滨步道、城东篮球场。各场馆的开放时间以各自官网公布的为准，本页不单独更新。'),
 ('青竹镇图书馆官网', 'lib.qingzhu.example/hexi', '河西馆开放时间', '2026-09-01',
  '河西馆开放时间：周二至周五 9:00–18:00，周六和周日 9:00–20:00，周一闭馆。闭馆前一刻钟停止入馆。法定节假日的安排另行公告。地址：河西路 5 号。馆内有少儿阅览区、自习区和报刊区，自习区的座位先到先得。'),
 ('青竹镇图书馆官网', 'lib.qingzhu.example/chengdong', '城东馆开放时间', '2026-01-05',
  '城东馆开放时间：周二至周六 9:00–21:00，周日 9:00–18:00，周一闭馆。闭馆前一刻钟停止入馆。地址：竹溪路 18 号。一楼是借还大厅和少儿阅览区，二楼是自习区，三楼是地方文献室，查阅地方文献请提前一天预约。'),
 ('青竹镇图书馆官网', 'lib.qingzhu.example/notice/0825', '关于延长河西馆周日开放时间的公告', '2026-08-25',
  '各位读者：为方便上班和上学的读者，自 2026 年 9 月 1 日起，河西馆周日闭馆时间由 17:00 延长至 20:00，其他日期不变。城东馆的开放时间不作调整。延长的时段里，借书、还书、自习照常。青竹镇图书馆。'),
 ('溪山县报', 'news.example/2024/0512', '河西馆今天开馆，青竹镇有了第二座图书馆', '2024-05-12',
  '本报讯 5 月 12 日上午，青竹镇图书馆河西馆正式开馆，这是镇上继城东馆之后的第二座公共图书馆。新馆共两层，藏书 3 万册，设少儿阅览区、自习区和报刊区。开馆初期，河西馆周日 9:00 开门，17:00 关门，16:45 停止入馆。当天前 100 位办证的读者，每人获赠一枚书签。'),
 ('慢慢走旅行网', 'trip.example/qingzhu', '青竹镇两日游攻略：老街、竹海和一座图书馆', '2025-07-03',
  '第一天上午逛老街，中午吃竹筒饭，下午去竹海，门票 40 元。第二天如果下雨，可以去河西馆坐一坐：周日 9:00 开门，17:00 关门，16:45 停止入馆，不要门票。晚上在河滨步道散步。从县城坐 3 路公交，到河西路下车。图书馆的时间抄自溪山县报 2024 年的开馆报道，出发前最好再打电话问一下。'),
 ('周末去哪儿', 'weekend.example/1020', '青竹镇周末去处合集：河西馆、竹海、老街', '2026-10-20',
  '整理了几个周末的好去处，带孩子也合适。河西馆：周日 9:00 开门，17:00 关门，16:45 停止入馆，安静，有少儿阅览区。竹海：门票 40 元，上午人少。老街：竹筒饭必吃。以上内容转自《青竹镇两日游攻略》，觉得有用请收藏转发。'),
 ('有问必答', 'ask.example/88213', '河西馆周日几点关门？', '2026-11-02',
  '问：想周日下午去河西馆还书，请问河西馆周日几点关门？答：17:00 关门，16:45 停止入馆，别去太晚。补充一句，我没去过，是在溪山县报的开馆报道里看到的。这个回答有 12 人觉得有用。'),
 ('林间小记', 'blog.example/hexi-night', '在河西馆待到天黑', '2026-11-15',
  '今天周日，吃完午饭去了河西馆，自习区几乎坐满了，等了一会儿才有位置。天黑以后人还是不少。七点半的时候广播响了，说晚上八点闭馆，请大家抓紧还书。出来时河滨步道的灯都亮了。下次要早点来占座。'),
 ('溪山县报', 'news.example/2026/0903', '河西馆添了两台自助借书机', '2026-09-03',
  '本报讯 9 月起，青竹镇图书馆河西馆一楼新添了两台自助借书机，刷读者证就能借书，每次最多借 5 本。馆方介绍，机器启用后，排队借书的时间明显缩短。城东馆的自助借书机计划明年春天安装。'),
 ('云水县图书馆', 'lib.yunshui.example/hours', '云水县图书馆开放时间', '2026-06-01',
  '云水县图书馆开放时间：周二至周日 9:00–21:00，周一闭馆。馆外有自助还书口，全天可以还书。周日晚上的讲座凭读者证入场。咨询电话见页面底部。'),
 ('百事通资讯', 'tips.example/library-sunday', '两座图书馆周日哪座关得晚？教你三招查清楚', '2026-12-01',
  '很多人都想知道，两座图书馆周日哪座关得晚。其实不同的图书馆，周日关门的时间不一样，有的关得早，有的关得晚。第一招，打电话问。第二招，看门口的告示。第三招，上网搜一搜。学会这三招，再也不怕白跑一趟。周日去图书馆，是个好习惯。'),
]
QUESTION = '青竹镇的两座图书馆，周日哪座关得晚？'
# 每页说河西馆周日几点关（没说就不列）；每页抄自哪一页；哪几页是同一家发布的；哪几页是图书馆自己说的
SAYS = {5: '17:00', 6: '17:00', 7: '17:00', 8: '17:00', 2: '20:00', 4: '20:00', 9: '20:00'}
FROM = {6: 5, 7: 6, 8: 5}
SITE = {2: '图书馆官网', 4: '图书馆官网', 5: '溪山县报', 9: '林间小记'}
OFFICIAL = {2, 3, 4}
FACTS = [('a', '两座馆叫城东馆、河西馆', {1, 5}), ('b', '两馆同归青竹镇图书馆管', {1}), ('c', '城东馆周日 18:00 关', {3}),
         ('d', '河西馆周日 17:00 关', {5, 6, 7, 8}), ('e', '17:00 出自县报 2024 年报道', {5, 6, 8}),
         ('f', '河西馆周日 20:00 关', {2, 4, 9}), ('g', '9 月 1 日起 17:00 改 20:00', {4})]

# ———— 搜索：BM25 + 摘要 ————
K1, B_, KTOP, WIN = 1.5, 0.75, 5, 46
def tokenize(s):
    out = []
    for m in re.finditer(r'[a-z0-9][a-z0-9\-]*|[一-鿿]+', s.lower()):
        t = m.group(0)
        if t[0].isascii() or len(t) == 1: out.append(t)
        else: out += [t[i:i+2] for i in range(len(t) - 1)]
    return out
TF = [Counter(tokenize(p[2] + '。' + p[4])) for p in PAGES]
ND = len(PAGES); LEN = [sum(c.values()) for c in TF]; AVG = sum(LEN) / ND
DF = Counter(t for c in TF for t in c)
def idf(t): return math.log(1 + (ND - DF[t] + 0.5) / (DF[t] + 0.5))
def scores(q):
    qs = list(dict.fromkeys(tokenize(q))); r = []
    for i, c in enumerate(TF):
        K = K1 * (1 - B_ + B_ * LEN[i] / AVG)
        r.append(sum(idf(t) * c[t] * (K1 + 1) / (c[t] + K) for t in qs if c[t]))
    return r
def search(q, k=KTOP):
    s = scores(q); ids = sorted((i for i in range(ND) if s[i] > 1e-9), key=lambda i: (-s[i], i))
    return [(i + 1, s[i]) for i in ids[:k]]
def snippet(q, no):
    """正文里含搜索词最多（按 IDF 加权）的一段，46 个字宽；并列时取连续并列段的中间。"""
    body = PAGES[no - 1][4]; qs = list(dict.fromkeys(tokenize(q))); best, win = -1, []
    for a in range(max(1, len(body) - WIN + 1)):
        w = set(tokenize(body[a:a + WIN])); sc = sum(idf(t) for t in qs if t in w)
        if sc > best + 1e-9: best, win = sc, [a]
        elif abs(sc - best) <= 1e-9 and a == win[-1] + 1: win.append(a)
    a = win[len(win) // 2]
    return ('…' if a else '') + body[a:a + WIN] + ('…' if a + WIN < len(body) else '')
def dumps(o): return json.dumps(o, ensure_ascii=False, separators=(',', ':'))
def result_json(q, k=KTOP):
    return dumps([{'title': PAGES[n - 1][2], 'url': PAGES[n - 1][1], 'date': PAGES[n - 1][3], 'snippet': snippet(q, n)} for n, _ in search(q, k)])
def page_json(n):
    p = PAGES[n - 1]; return dumps({'title': p[2], 'url': p[1], 'date': p[3], 'text': p[4]})
_tc = {}
def count(xs):
    todo = [x for x in dict.fromkeys(xs) if x not in _tc]
    if todo:
        r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps(todo), capture_output=True, text=True, check=True)
        _tc.update(zip(todo, json.loads(r.stdout)))
    return [_tc[x] for x in xs]

# ———— 两条搜索路线、四种停法 ————
ROUTES = {
 '甲': ['青竹镇 公共图书馆', '城东馆 周日 关门', '河西馆 周日 关门', '河西馆 周日 闭馆', '河西馆 周日 17:00 20:00', '河西馆 周日 晚上', '青竹镇图书馆 公告', '河西馆 周日 时间'],
 '乙': ['青竹镇 公共图书馆', '城东馆 周日 关门', '河西馆 周日 关门', '河西馆 周日 几点关门', '河西馆 几点关门', '河西馆 周日 闭馆', '河西馆 周日 17:00 20:00', '河西馆 周日 晚上'],
}
RULES = ['一能回答就停', '连着 1 圈没有新事实', '连着 2 圈没有新事实', '没有新事实，且两馆时间都有官网页']
def run(queries, cap=8):
    """每圈：搜一次（5 条结果），打开排名最前、还没打开过的那一页。返回每圈的记录。"""
    opened, known, log = [], [], []
    for r, q in enumerate(queries[:cap], 1):
        res = search(q); nxt = next((n for n, _ in res if n not in opened), None)
        new = [k for k, _, ps in FACTS if nxt in ps and k not in known] if nxt else []
        if nxt: opened.append(nxt)
        known += new
        log.append(dict(r=r, q=q, open=nxt, new=new, total=len(known), tokens=None))
    toks = count([result_json(l['q']) for l in log] + [page_json(l['open']) for l in log if l['open']])
    it = iter(toks[len(log):]); cum = 0
    for l, t in zip(log, toks):
        l['tlist'] = t; l['tpage'] = next(it) if l['open'] else 0; cum += t + l['tpage']; l['tokens'] = cum
    return log
def stop_at(log, rule):
    known, opened, dry = set(), set(), 0
    for l in log:
        known |= set(l['new']); opened.add(l['open']); dry = 0 if l['new'] else dry + 1
        can = 'c' in known and ('d' in known or 'f' in known)
        off = 3 in opened and (2 in opened or 4 in opened)
        if (rule == 0 and can) or (rule == 1 and dry >= 1) or (rule == 2 and dry >= 2) or (rule == 3 and dry >= 1 and off): break
    hexi = '20:00' if 'f' in known else ('17:00' if 'd' in known else None)
    ans = None if hexi is None or 'c' not in known else ('河西馆' if hexi > '18:00' else '城东馆')
    return dict(r=l['r'], tokens=l['tokens'], hexi=hexi, ans=ans, ok=ans == '河西馆')
LOG = {k: run(v) for k, v in ROUTES.items()}
STOP = {k: [stop_at(LOG[k], i) for i in range(4)] for k in ROUTES}

# ———— 最后的回答：4 句话、5 条引用 ————
ANSWER = ['河西馆关得晚：它周日 20:00 关门，城东馆 18:00 关门。', '河西馆原来周日 17:00 关门，今年 9 月 1 日起延长到 20:00。',
          '镇上的公共图书馆只有这两座。', '周日晚上人不多，不用提前占座。']
TEXT = ''.join(ANSWER)
# (编号, 第几句, 引的网页, 回答里被它标住的片段, 支持前半句?, 支持后半句?, 原文里的那句话)
CITES = [(1, 0, 2, '它周日 20:00 关门', 1, 0, '周六和周日 9:00–20:00'), (2, 0, 3, '城东馆 18:00 关门', 0, 1, '周日 9:00–18:00'),
         (3, 1, 4, ANSWER[1][:-1], 1, 1, '自 2026 年 9 月 1 日起，河西馆周日闭馆时间由 17:00 延长至 20:00'),
         (4, 1, 10, ANSWER[1][:-1], 0, 0, '9 月起，青竹镇图书馆河西馆一楼新添了两台自助借书机'),
         (5, 2, 1, ANSWER[2][:-1], 1, 1, '本镇现有公共图书馆两座')]
def span(c):
    base = sum(len(s) for s in ANSWER[:c[1]]); a = base + ANSWER[c[1]].index(c[3]); return a, a + len(c[3])
def judge(cites, sents=range(4)):
    """覆盖：整句被它的引用（合起来）支持的句子占几成；准确：支持自己那句话的引用占几成。
    单条就支持整句的算对；只支持半句的，要这几条合起来够整句、且没有哪条单独就够，才算对（Liu 等 2023 的规则）。"""
    ok_s, ok_c = [], []
    for s in sents:
        cs = [c for c in cites if c[1] == s]; full = [c for c in cs if c[4] and c[5]]
        union = any(c[4] for c in cs) and any(c[5] for c in cs)
        if union: ok_s.append(s)
        ok_c += [c[0] for c in full]
        if union and not full: ok_c += [c[0] for c in cs if c[4] or c[5]]
    return ok_s, sorted(ok_c)
OKS, OKC = judge(CITES)
assert OKS == [0, 1, 2] and OKC == [1, 2, 3, 5]
for c in CITES: assert c[6] in PAGES[c[2] - 1][4], c
SP = {c[0]: span(c) for c in CITES}

def lcs(a, b):   # 最长的一字不差的片段
    best, prev = '', [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i-1] == b[j-1]:
                cur[j] = prev[j-1] + 1
                if cur[j] > len(best): best = a[i-cur[j]:i]
        prev = cur
    return best
LCS = {n: lcs(PAGES[n - 1][4], PAGES[4][4]) for n in (2, 4, 6, 7, 8, 9)}
def root(n):
    while n in FROM: n = FROM[n]
    return n
ROOTS = {n: SITE[root(n)] for n in SAYS}
VOTE0 = Counter(SAYS.values()); VOTE1 = Counter({(ROOTS[n], SAYS[n]) for n in SAYS} and [t for _, t in {(ROOTS[n], SAYS[n]) for n in SAYS}])

# ———— token ————
QS = {'raw': QUESTION, 'g': '河西馆 周日 关门', 'b': '河西馆 周日 闭馆'}
G5 = [n for n, _ in search(QS['g'])]
T = dict(zip(['list_g', 'list_raw'] + [f'p{n}' for n in range(1, 13)], count([result_json(QS['g']), result_json(QS['raw'])] + [page_json(n) for n in range(1, 13)])))
T['open1'] = T[f'p{G5[0]}']; T['open5'] = sum(T[f'p{n}'] for n in G5); T['all12'] = sum(T[f'p{n}'] for n in range(1, 13))

# ———— 文中用到的数字 ————
f2 = lambda v: f'{v:.2f}'
RAW = search(QUESTION)
N = {'question': QUESTION, 'raw1': f2(RAW[0][1]), 'raw2': f2(RAW[1][1]), 'rawx': f'{RAW[0][1] / RAW[1][1]:.1f}',
     'rawjson': json.dumps(json.loads(result_json(QUESTION))[:2], ensure_ascii=False, indent=2),
     'snip8': snippet(QS['g'], 8), 'snip6': snippet(QS['g'], 6),
     'tlist': T['list_g'], 'topen1': T['open1'], 'topen5': T['open5'], 'tratio': f"{T['open5'] / T['list_g']:.1f}", 'tall': f"{T['all12']:,}",
     'v17a': VOTE0['17:00'], 'v20a': VOTE0['20:00'], 'v17b': VOTE1['17:00'], 'v20b': VOTE1['20:00'],
     'lcs8': LCS[8], 'lcs8n': len(LCS[8]), 'lcs6': LCS[6], 'lcs6n': len(LCS[6]), 'lcs7': LCS[7], 'lcs7n': len(LCS[7]), 'lcs9': LCS[9], 'lcs9n': len(LCS[9]), 'lcs2n': len(LCS[2]), 'lcs2': LCS[2],
     's1': ANSWER[0], 's2': ANSWER[1], 's3': ANSWER[2], 's4': ANSWER[3],
     'a1': SP[1][0], 'b1': SP[1][1], 'a2': SP[2][0], 'b2': SP[2][1], 'len1': SP[1][1] - SP[1][0], 's1len': len(ANSWER[0]), 'textlen': len(TEXT)}
u8 = lambda s: len(s.encode('utf-8'))
N.update({'ba1': u8(TEXT[:SP[1][0]]), 'bb1': u8(TEXT[:SP[1][1]]), 'badslice': TEXT[u8(TEXT[:SP[1][0]]):u8(TEXT[:SP[1][1]])], 'blen1': u8(CITES[0][3])})
N['shift'] = TEXT[7:][SP[1][0]:SP[1][1]]
P_ = lambda n: PAGES[n - 1]
N['pagetable'] = '\n'.join(f'| {n} | {P_(n)[2]}（{P_(n)[0]}） | <span style="white-space:nowrap">{P_(n)[3]}</span> |' for n in range(1, 13))
def ranktab(q, k=5): return search(q, k)
def fnames(ks): return '、'.join(dict((k, t) for k, t, _ in FACTS)[k] for k in ks) or '没有'
for name, log in LOG.items():
    for l in log:
        N[f'{name}{l["r"]}open'.replace('甲', 'a').replace('乙', 'b')] = l['open']
        N[f'{name}{l["r"]}tok'.replace('甲', 'a').replace('乙', 'b')] = f"{l['tokens']:,}"
        N[f'{name}{l["r"]}new'.replace('甲', 'a').replace('乙', 'b')] = len(l['new'])
rows = []
for i, rname in enumerate(RULES):
    a, b = STOP['甲'][i], STOP['乙'][i]
    cell = lambda s: f'第 {s["r"]} 圈，{s["ans"]}' + ('' if s['ok'] else '（错）')
    rows.append(f'| {rname} | {cell(a)} | {cell(b)} |')
N['stoptable'] = '\n'.join(rows)
N['stoptok_a1'] = f"{STOP['甲'][1]['tokens']:,}"; N['stoptok_a2'] = f"{STOP['甲'][2]['tokens']:,}"; N['stoptok_a0'] = f"{STOP['甲'][0]['tokens']:,}"
N['resend'] = f"{sum(l['tokens'] for l in LOG['甲'][:STOP['甲'][1]['r']]):,}"          # 每圈都把前面搜回来的重发一遍，六圈一共发了多少（不算系统提示和工具说明）
N['stoptok_b3'] = f"{STOP['乙'][3]['tokens']:,}"; N['stoptok_b2'] = f"{STOP['乙'][2]['tokens']:,}"
ann = [{'type': 'url_citation', 'url': 'https://' + P_(c[2])[1], 'title': P_(c[2])[2], 'start_index': SP[c[0]][0], 'end_index': SP[c[0]][1]} for c in CITES[:2]]
N['annjson'] = json.dumps({'type': 'text', 'text': ANSWER[0], 'annotations': ann}, ensure_ascii=False, indent=2)
cl = [{'type': 'text', 'text': '河西馆关得晚：'},
      {'type': 'text', 'text': CITES[0][3], 'citations': [{'type': 'web_search_result_location', 'url': 'https://' + P_(2)[1], 'title': P_(2)[2], 'encrypted_index': 'Eo8BCioIAhgB…', 'cited_text': PAGES[1][4].split('闭馆前')[0]}]}]
N['clauejson'] = json.dumps(cl, ensure_ascii=False, indent=2)

# ———— SVG 小工具（和工具调用那一讲同一套）：颜色只用 CSS 变量 ————
def C(v): return f'style="fill:var(--{v})"'
def S_(v, w=2, dash=None): return f'style="stroke:var(--{v});stroke-width:{w}{";stroke-dasharray:"+dash if dash else ""};fill:none"'
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def text(x, y, s, col='fg', size=16, anchor='start', italic=False, weight=None):
    extra = (' font-style="italic"' if italic else '') + (f' font-weight="{weight}"' if weight else '')
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{extra} {C(col)}>{esc(s)}</text>'
def arrow(x1, y1, x2, y2, col, w=2.0):
    ang = math.atan2(y2 - y1, x2 - x1); L = 10; a = 0.42
    bx, by = x2 - L * math.cos(ang) * 0.8, y2 - L * math.sin(ang) * 0.8
    p1 = (x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)); p2 = (x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a))
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{bx:.1f}" y2="{by:.1f}" {S_(col, w)}/>'
            f'<path d="M{x2:.1f} {y2:.1f} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} z" {C(col)}/>')
def rect(x, y, w, h, col, rx=4, op=None): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,1):.1f}" height="{h:.1f}" rx="{rx}" style="fill:var(--{col}){";opacity:"+str(op) if op else ""}"/>'
def box(x, y, w, h, col, sw=1.6, rx=6, dash=None):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" style="fill:none;stroke:var(--{col});stroke-width:{sw}{";stroke-dasharray:"+dash if dash else ""}"/>'
def line(x1, y1, x2, y2, col, w=1.5, dash=None): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {S_(col, w, dash)}/>'
def fig(w, h, label, body, cap):
    return (f'<figure class="fig">\n<svg viewBox="0 0 {w} {h}" role="img" aria-label="{label}">\n{body}\n</svg>\n<figcaption>{cap}</figcaption>\n</figure>')
TCOL = {'17:00': 'warn', '20:00': 'ok'}
SHORT = {1: '政府网：设施一览', 2: '官网：河西馆时间', 3: '官网：城东馆时间', 4: '官网：延长公告', 5: '县报 2024：开馆', 6: '旅行网：两日游攻略',
         7: '周末去哪儿：合集', 8: '有问必答：几点关', 9: '林间小记：待到天黑', 10: '县报 2026：借书机', 11: '云水县图书馆', 12: '百事通：教你三招'}
figs = {}

# 图 1：原问题直接去搜
b = ''; mx = RAW[0][1]
for i, (n, s) in enumerate(RAW):
    y = 8 + i * 50; hit = n == 12
    t = P_(n)[2]
    b += text(8, y + 16, f'{i+1}', 'muted', 16) + text(30, y + 16, t, 'fg', 16, weight=600 if hit else None)
    b += rect(30, y + 24, 330 * s / mx, 13, 'line') + text(38 + 330 * s / mx, y + 36, f'{s:.2f}', 'muted', 15)
figs['fig1'] = fig(480, 8 + 5 * 50 + 4, '把原问题直接拿去搜，前五名和各自的得分', b,
                   f'图 1　把原问题一字不改拿去搜，得到的前五名。灰条是 BM25 得分。第 1 名和问题的字面最像，正文里却没有答案。')

# 图 2：一句问话拆成几步
b = box(120, 8, 240, 36, 'fg', 1.8) + text(240, 32, '周日哪座关得晚？', 'fg', 16, 'middle', weight=600)
b += arrow(240, 46, 240, 78, 'accent') + box(120, 80, 240, 36, 'accent', 1.8) + text(240, 104, '先查：是哪两座？', 'accent', 16, 'middle')
b += arrow(200, 118, 122, 172, 'accent') + arrow(280, 118, 358, 172, 'accent')
b += text(138, 144, '城东馆', 'muted', 15, 'end') + text(342, 144, '河西馆', 'muted', 15)
for x, t in ((10, '城东馆周日几点关？'), (250, '河西馆周日几点关？')): b += box(x, 174, 220, 36, 'accent', 1.8) + text(x + 110, 198, t, 'accent', 16, 'middle')
b += arrow(122, 212, 200, 254, 'fg') + arrow(358, 212, 280, 254, 'fg') + box(150, 256, 180, 36, 'fg', 1.8) + text(240, 280, '比一比，回答', 'fg', 16, 'middle')
figs['fig2'] = fig(480, 300, '一个问题拆成先后两步：先查是哪两座，再分别查周日几点关', b,
                   '图 2　一个问题要分两步查。蓝框是要去搜的；第二步的搜索词里要写馆名，所以得等第一步查完才写得出来。')

# 图 3：关门 / 闭馆
b = ''
for x0, key, word in ((8, 'g', '关门'), (248, 'b', '闭馆')):
    b += text(x0, 24, f'河西馆 周日 {word}', 'accent', 16, weight=600)
    for i, (n, s) in enumerate(search(QS[key], 5)):
        y = 38 + i * 40; t = SAYS.get(n); col = TCOL.get(t, 'line')
        b += box(x0, y, 224, 32, col, 1.8) + text(x0 + 8, y + 21.5, SHORT[n], 'fg', 14.5) + text(x0 + 216, y + 21.5, t or '没说', col if t else 'muted', 15, 'end', weight=600 if t else None)
figs['fig3'] = fig(480, 38 + 5 * 40, '两条只差一个词的搜索词，各自的前五名和它们说的关门时间', b,
                   '图 3　两条搜索词只差最后一个词。右边的数字是这一页说的河西馆周日关门时间：橙色 17:00，绿色 20:00。')

# 图 4：token
PAGE_AVG = 2500          # Anthropic web fetch 文档：10 kB 的网页平均约 2,500 token
b = ''; mx = 5 * PAGE_AVG
for i, (name, v, col) in enumerate((('五条摘要', T['list_g'], 'accent'), ('打开一页', PAGE_AVG, 'line'), ('打开五页', 5 * PAGE_AVG, 'line'))):
    y = 8 + i * 46; w = 300 * v / mx
    b += text(86, y + 21, name, 'fg', 16, 'end') + rect(96, y, w, 30, col) + text(104 + w, y + 21, f'{v:,}', 'accent' if col == 'accent' else 'muted', 16)
figs['fig4'] = fig(480, 8 + 3 * 46 - 8, '五条摘要、打开一页、打开五页各占多少 token', b,
                   '图 4　往上下文里放的 token 数。摘要一行是上面那次搜索实际数出来的，后两行按真实网页平均一页 2,500 个推算。')

# 图 5：前六圈各新知道了什么
la = LOG['甲'][:6]; b = ''; x0 = 236; cw = 40; y0 = 34; rh = 30
for j, l in enumerate(la): b += text(x0 + j * cw + cw / 2, 22, l['r'], 'accent', 16, 'middle', weight=600)
b += text(x0 - 10, 22, '第几圈', 'muted', 15, 'end')
for i, (k, name, _) in enumerate(FACTS):
    y = y0 + i * rh; r0 = next(l['r'] for l in la if k in l['new'])
    b += text(x0 - 10, y + 20, name, 'warn' if k in 'd' else ('ok' if k == 'f' else 'fg'), 15, 'end')
    for l in la:
        x = x0 + (l['r'] - 1) * cw
        if l['r'] == r0: b += rect(x + 3, y + 3, cw - 6, rh - 6, 'accent')
        elif l['r'] > r0: b += rect(x + 3, y + 3, cw - 6, rh - 6, 'line', 4, 0.6)
yb = y0 + 7 * rh
b += text(x0 - 10, yb + 24, '这一圈新增', 'muted', 15, 'end')
for l in la: b += text(x0 + (l['r'] - 1) * cw + cw / 2, yb + 24, len(l['new']), 'accent' if l['new'] else 'warn', 17, 'middle', weight=600)
figs['fig5'] = fig(480, yb + 34, '六圈搜索里每条事实是第几圈知道的', b,
                   '图 5　每一列是一圈，每一行是一条事实。蓝格是这一圈新知道的，灰格是早就知道的。看最下面一行：第 6 圈什么新东西都没带回来。')

# 图 6 / 图 7：几页算几个证据
ORD17, ORD20 = [7, 6, 8, 5], [2, 4, 9]
def pagecard(n, x, y, w=196, faded=False):
    col = TCOL[SAYS[n]]
    return box(x, y, w, 32, 'line' if faded else col, 1.8) + text(x + 8, y + 21.5, SHORT[n], 'muted' if faded else 'fg', 14.5)
b = text(8, 24, f'说 17:00 的：{VOTE0["17:00"]} 页', 'warn', 16, weight=600) + text(276, 24, f'说 20:00 的：{VOTE0["20:00"]} 页', 'ok', 16, weight=600)
for i, n in enumerate(ORD17): b += pagecard(n, 8, 38 + i * 42)
for i, n in enumerate(ORD20): b += pagecard(n, 276, 38 + i * 42)
figs['fig6'] = fig(480, 38 + 4 * 42 - 4, '七个网页按说法分成两边', b, '图 6　按页数数票：说 17:00 的 4 页，说 20:00 的 3 页。')
b = text(8, 24, f'17:00：{VOTE1["17:00"]} 个来源', 'warn', 16, weight=600) + text(276, 24, f'20:00：{VOTE1["20:00"]} 个来源', 'ok', 16, weight=600)
ys = {7: 38, 6: 92, 8: 146, 5: 200}
for n, y in ys.items(): b += pagecard(n, 8, y, 170, faded=n != 5)
b += arrow(93, 71, 93, 91, 'accent')                                   # 7 → 6
b += f'<path d="M178 108 H222 V216 H190" {S_("accent", 2)}/>' + arrow(192, 216, 180, 216, 'accent')
b += f'<path d="M178 162 H222" {S_("accent", 2)}/>'
b += text(103, 86, '转自', 'accent', 14)
b += text(230, 168, '抄自', 'accent', 14)
b += pagecard(2, 276, 38) + pagecard(4, 276, 76) + box(268, 31, 212 - 2, 84, 'ok', 1.4, 8, '4 4') + text(276, 134, '同一家：官网', 'ok', 14.5)
b += pagecard(9, 276, 200) + text(276, 192, '自己去过', 'ok', 14.5)
figs['fig7'] = fig(480, 240, '顺着出处往回找，七页只剩三个来源', b,
                   '图 7　蓝箭头指向它抄的那一页。三页灰的都追回到县报 2024 年那篇，合起来算 1 个来源；官网的两页是同一家，也算 1 个。')

# 图 8：时间线
import datetime
d0, d1 = datetime.date(2024, 3, 1), datetime.date(2026, 12, 31)
X = lambda s: 20 + 440 * (datetime.date.fromisoformat(s) - d0).days / (d1 - d0).days
ya = 118; xc = X('2026-09-01')
b = rect(X('2024-05-12'), ya - 11, xc - X('2024-05-12'), 22, 'warn', 3) + rect(xc, ya - 11, 460 - xc, 22, 'ok', 3)
b += line(20, ya + 30, 460, ya + 30, 'line', 1.5)
for yr in (2025, 2026): b += line(X(f'{yr}-01-01'), ya + 25, X(f'{yr}-01-01'), ya + 35, 'muted', 1.5) + text(X(f'{yr}-01-01'), ya + 52, f'{yr} 年 1 月', 'muted', 14, 'middle')
b += text(X('2024-05-12') + 90, ya - 20, '周日 17:00 关', 'warn', 16, 'middle', weight=600) + text(462, ya + 78, '周日 20:00 关', 'ok', 16, 'end', weight=600) + line((xc + 460) / 2, ya + 12, (xc + 460) / 2, ya + 62, 'ok', 1.2, '3 3')
def pin(date, lab, yy, anc, col):
    x = X(date); return line(x, yy + 5, x, ya - 12, col, 1.3, '3 3') + text(x + (0 if anc == 'middle' else (-4 if anc == 'end' else 0)), yy, lab, col, 14.5, anc)
b += pin('2024-05-12', '县报报道', 62, 'start', 'fg') + pin('2025-07-03', '攻略抄它', 62, 'middle', 'muted') + pin('2026-08-25', '官网公告', 46, 'end', 'fg') + pin('2026-10-20', '合集再转一遍', 20, 'end', 'muted')
figs['fig8'] = fig(480, 204, '河西馆周日关门时间随日期的变化，以及各网页的发布日期', b,
                   '图 8　横轴是日期。色带是图书馆当时真正执行的时间，虚线是各个网页发布的日子。「合集」发布在绿色那一段，写的却是橙色那一段的事。')

# 图 9：两条路线的累计事实数
b = ''; x0, y0, W, H = 44, 16, 410, 190
X9 = lambda r: x0 + W * r / 8; Y9 = lambda v: y0 + H * (1 - v / 7)
b += line(x0, y0 + H, x0 + W, y0 + H, 'line') + line(x0, y0, x0, y0 + H, 'line')
for v in range(8): b += text(x0 - 8, Y9(v) + 5, v, 'muted', 14, 'end')
for r in range(1, 9): b += text(X9(r), y0 + H + 20, r, 'muted', 14, 'middle')
b += text(x0 + 8, y0 + 4, '知道的事实', 'muted', 14) + text(x0 + W, y0 + H + 40, '第几圈', 'muted', 14, 'end')
for name, col, dash in (('乙', 'warn', None), ('甲', 'accent', None)):
    pts = ' '.join(f'{X9(r):.1f},{Y9(v) + (3 if name == "乙" else 0):.1f}' for r, v in [(0, 0)] + [(l['r'], l['total']) for l in LOG[name]])
    b += f'<polyline points="{pts}" {S_(col, 2.5)}/>'
    for l in LOG[name]:
        if name == '甲' or l['r'] > 3: b += f'<circle cx="{X9(l["r"]):.1f}" cy="{Y9(l["total"]) + (3 if name == "乙" else 0):.1f}" r="4" {C(col)}/>'
b += text(X9(4) - 6, Y9(6) - 10, '路线甲', 'accent', 15, 'end', weight=600) + text(X9(6) + 10, Y9(6) + 22, '路线乙', 'warn', 15, weight=600)
b += text((X9(4) + X9(5)) / 2, Y9(5) + 28, '这里也是平的', 'warn', 14.5, 'middle')
figs['fig9'] = fig(480, y0 + H + 48, '两条路线知道的事实数随圈数的变化', b,
                   '图 9　纵轴是一共知道了几条事实。甲到第 5 圈知道了全部 7 条，之后是平的。乙从第 3 圈到第 5 圈也是平的，可那时它还没打开过一页说 20:00 的。两条线都画满 8 圈，重合的地方错开一点画。')

# 图 10：逐字编号
s = ANSWER[0]; per = 11; cw = 42; b = ''; xs = 9
for i, ch in enumerate(s):
    r, c = divmod(i, per); x, y = xs + c * cw, 8 + r * 62
    k = next((n for n in (1, 2) if SP[n][0] <= i < SP[n][1]), None)
    if k: b += rect(x + 1, y, cw - 2, 32, 'accent' if k == 1 else 'ok', 3, 0.22)
    b += box(x + 1, y, cw - 2, 32, {1: 'accent', 2: 'ok'}.get(k, 'line'), 1.4, 3) + text(x + cw / 2, y + 22, '␣' if ch == ' ' else ch, 'fg' if ch != ' ' else 'muted', 17, 'middle')
    b += text(x + cw / 2, y + 47, i, {1: 'accent', 2: 'ok'}.get(k, 'muted'), 13, 'middle')
figs['fig10'] = fig(480, 8 + 62 * math.ceil(len(s) / per) - 8, '第一句话的每个字和它的编号', b,
                    f'图 10　第一句话逐字编号，从 0 数起，␣ 是空格。蓝色那段挂引用 [1]，绿色那段挂引用 [2]。')

# 图 11：4 句话 × 5 条引用
b = ''; x0 = 150; cw = 48; y0 = 44; rh = 46
for j, c in enumerate(CITES): b += text(x0 + j * cw + cw / 2, 26, f'[{c[0]}]', 'accent', 16, 'middle', weight=600)
b += text(x0 + 5 * cw + 40, 26, '整句有支持？', 'muted', 14, 'middle')
SL = ['① 河西馆关得晚', '② 9 月起延长', '③ 只有这两座', '④ 晚上人不多']
for i in range(4):
    y = y0 + i * rh; b += text(8, y + 25, SL[i], 'fg', 16)
    for j, c in enumerate(CITES):
        x = x0 + j * cw + 5
        if c[1] != i: b += box(x, y, cw - 10, 38, 'line', 1); continue
        good = c[0] in OKC; col = 'ok' if good else 'warn'
        b += box(x, y, cw - 10, 38, col, 1.8, 5)
        if c[4]: b += rect(x + 3, y + 3, (cw - 16) / 2, 32, col, 2, 0.75)
        if c[5]: b += rect(x + 3 + (cw - 16) / 2, y + 3, (cw - 16) / 2, 32, col, 2, 0.75)
        if not (c[4] or c[5]): b += text(x + (cw - 10) / 2, y + 26, '×', 'warn', 20, 'middle', weight=700)
    b += text(x0 + 5 * cw + 40, y + 26, '有' if i in OKS else '没有', 'ok' if i in OKS else 'warn', 16, 'middle', weight=600)
figs['fig11'] = fig(480, y0 + 4 * rh, '四句话和五条引用的支持关系', b,
                    '图 11　每行一句话，每列一条引用。绿色涂满是支持整句，涂一半是只支持半句；橙色 × 是一点都不支持。第 ④ 句没有引用。')

# 图 12：深度研究
b = box(150, 8, 180, 36, 'fg', 1.8) + text(240, 32, '① 定范围，派活', 'fg', 16, 'middle', weight=600)
for i, t in enumerate(('城东馆', '河西馆', '…')):
    x = 14 + i * 156; b += arrow(240 + (i - 1) * 40, 46, x + 70, 88, 'accent') + box(x, 90, 140, 56, 'accent', 1.8) + text(x + 70, 114, f'② {t}' if i < 2 else '② …', 'accent', 16, 'middle', weight=600) + text(x + 70, 136, '搜 → 读 → 搜', 'accent', 14.5, 'middle')
    b += arrow(x + 70, 148, 240 + (i - 1) * 40, 186, 'accent')
b += box(150, 188, 180, 36, 'fg', 1.8) + text(240, 212, '③ 汇总成稿', 'fg', 16, 'middle', weight=600) + arrow(240, 226, 240, 254, 'fg')
b += f'<path d="M150 206 H6 V26 H138" {S_("muted", 1.5, "5 4")}/>' + arrow(138, 26, 149, 26, 'muted', 1.5)
b += text(16, 180, '还缺就再派', 'muted', 14.5)
b += box(130, 256, 220, 36, 'ok', 1.8) + text(240, 280, '④ 逐句核对引用', 'ok', 16, 'middle', weight=600)
figs['fig12'] = fig(480, 300, '深度研究的四步：定范围、分头查、汇总、核对引用', b,
                    '图 12　深度研究把前面的动作放大成四步。每个蓝框里都是一个完整的搜索循环，和图 5 那种一样。')

# ———— 输出 ————
toy = {'question': QUESTION, 'pages': [dict(site=p[0], url=p[1], title=p[2], date=p[3], text=p[4], tok=T[f'p{i+1}']) for i, p in enumerate(PAGES)],
       'says': SAYS, 'from': FROM, 'site': SITE, 'official': sorted(OFFICIAL), 'short': SHORT, 'facts': [[k, n, sorted(ps)] for k, n, ps in FACTS],
       'routes': ROUTES, 'rules': RULES, 'answer': ANSWER, 'cites': [dict(no=c[0], s=c[1], page=c[2], seg=c[3], half=[c[4], c[5]], quote=c[6], span=SP[c[0]]) for c in CITES]}
check = {'raw': RAW, 'g': search(QS['g']), 'b': search(QS['b']), 'snip8': snippet(QS['g'], 8), 'tokens': T, 'log': LOG, 'stop': STOP, 'lcs': LCS}
(HERE / 'toy.json').write_text(json.dumps({**toy, 'check': check}, ensure_ascii=False, indent=1), encoding='utf-8')
LAB = ROOT / 'public/labs' / SLUG / 'index.html'
if LAB.exists():
    lab = LAB.read_text(encoding='utf-8'); assert '/*TOY*/' in lab
    LAB.write_text(re.sub(r'/\*TOY\*/.*?/\*END\*/', lambda m: '/*TOY*/' + dumps(toy) + '/*END*/', lab, flags=re.S), encoding='utf-8')
SRC = HERE / 'article.src.md'
if SRC.exists():
    src = SRC.read_text(encoding='utf-8')
    for k, v in figs.items(): src = src.replace('{{' + k + '}}', v)
    for k, v in N.items(): src = src.replace('{{n:' + k + '}}', str(v))
    left = re.findall(r'\{\{[a-z0-9:_]+\}\}', src); assert not left, left
    (ROOT / 'src/content/blog' / f'{SLUG}.md').write_text(src, encoding='utf-8')
print(json.dumps({k: v for k, v in N.items() if k not in ('pagetable',)}, ensure_ascii=False, indent=0))
for k in ROUTES:
    print(k); [print('  ', l['r'], l['q'], '→', l['open'], l['new'], l['total'], l['tlist'], l['tpage'], l['tokens']) for l in LOG[k]]; print('   停', STOP[k])
print('token', T); print('来源', ROOTS, VOTE0, VOTE1); print('LCS', LCS)
