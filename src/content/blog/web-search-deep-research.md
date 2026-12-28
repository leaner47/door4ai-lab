---
title: "AI 联网搜索与深度研究：它搜了什么、信了谁、引用对不对得上"
description: "资料是现找的，就会过期、会互相抄、会打架。用一个只有 12 个网页的小互联网和一个问题「两座图书馆，周日哪座关得晚」从头走到尾：搜索词只差一个词，答案就反过来；四页说 17:00，其实只有一个来源；什么时候该停；最后用 4 句话、5 条引用手算引用的覆盖和准确。五个实验。"
pubDate: 2026-12-28
tags: ["Agent", "联网搜索", "深度研究", "引用"]
lab: /labs/web-search-deep-research/
series: ai-mastery
order: 117.5
---

<!-- 本文由 labs-src/web-search-deep-research/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

联网搜索和 RAG 是同一套动作：找出几段文字，放进上下文，让模型照着答。区别在资料。RAG 的资料是你自己准备好的；联网时资料是现找的，谁都能写，会过期，会互相抄，会打架。

所以联网的 Agent 要多做四件事：想好用什么词去搜，分清几页说法一样算几个证据，决定什么时候停，再把每句话和它的出处连起来。**深度研究**就是把这几件事做很多圈，写成一份报告。

这一讲用一个问题走到底：**「青竹镇的两座图书馆，周日哪座关得晚？」**

## 一个只有 12 个网页的小互联网

真正的互联网太大，每一步都看不全。我们造一个小的，一共 12 个网页，地名、网站、网址都是虚构的。提问的日子是 2026 年 12 月 20 日。

| 编号 | 网页（网站） | 发布日期 |
| --- | --- | --- |
| 1 | 青竹镇公共文化设施一览（青竹镇政府网） | <span style="white-space:nowrap">2026-03-10</span> |
| 2 | 河西馆开放时间（青竹镇图书馆官网） | <span style="white-space:nowrap">2026-09-01</span> |
| 3 | 城东馆开放时间（青竹镇图书馆官网） | <span style="white-space:nowrap">2026-01-05</span> |
| 4 | 关于延长河西馆周日开放时间的公告（青竹镇图书馆官网） | <span style="white-space:nowrap">2026-08-25</span> |
| 5 | 河西馆今天开馆，青竹镇有了第二座图书馆（溪山县报） | <span style="white-space:nowrap">2024-05-12</span> |
| 6 | 青竹镇两日游攻略：老街、竹海和一座图书馆（慢慢走旅行网） | <span style="white-space:nowrap">2025-07-03</span> |
| 7 | 青竹镇周末去处合集：河西馆、竹海、老街（周末去哪儿） | <span style="white-space:nowrap">2026-10-20</span> |
| 8 | 河西馆周日几点关门？（有问必答） | <span style="white-space:nowrap">2026-11-02</span> |
| 9 | 在河西馆待到天黑（林间小记） | <span style="white-space:nowrap">2026-11-15</span> |
| 10 | 河西馆添了两台自助借书机（溪山县报） | <span style="white-space:nowrap">2026-09-03</span> |
| 11 | 云水县图书馆开放时间（云水县图书馆） | <span style="white-space:nowrap">2026-06-01</span> |
| 12 | 两座图书馆周日哪座关得晚？教你三招查清楚（百事通资讯） | <span style="white-space:nowrap">2026-12-01</span> |

先不用记住它们。后面提到时会再说编号和名字，12 页的全文都在实验 01 里。

### 不联网，它会怎么答

如果不给搜索工具，模型只能凭参数里学过的东西往下写，可能写出这样一句（示意）：

> 城东馆是老馆，周日一般开到 21:00，河西馆会早一些。

读起来很顺，前后两半却都没有根据：青竹镇是编出来的，没有哪个模型读过它。换成真实世界里很少有人写到的小店，或者上个月刚改的规定，情况也差不多。这类问题的共同点是**答案会变，或者很少有人写**。

各家现在都把联网搜索做成一个内置工具，由模型自己决定要不要用。Claude 的文档说，问到最近的事、现在的价格和数字、某个具体机构可能变过的信息时它会去搜；数学、常识、写作这类就直接答。

## 搜索工具交回来的是什么

写法和工具调用那一讲一样：模型写一张便条，参数只有一个，搜索词；程序拿着词去问搜索引擎，把结果放回上下文。最省事的做法，是把用户的问题一字不改当搜索词：

```json
{"name": "web_search", "arguments": {"query": "青竹镇的两座图书馆，周日哪座关得晚？"}}
```

小互联网用 RAG 那一讲的 BM25 来排名：相邻两个字当一个词，看问题里的词在网页里原样出现了多少。（真实的搜索引擎还要看链接、点击、更新时间等很多信号，不只看字面。）前两条结果是这样：

```json
[
  {
    "title": "两座图书馆周日哪座关得晚？教你三招查清楚",
    "url": "tips.example/library-sunday",
    "date": "2026-12-01",
    "snippet": "…想知道，两座图书馆周日哪座关得晚。其实不同的图书馆，周日关门的时间不一样，有的关得早，有的关…"
  },
  {
    "title": "河西馆今天开馆，青竹镇有了第二座图书馆",
    "url": "news.example/2024/0512",
    "date": "2024-05-12",
    "snippet": "…12 日上午，青竹镇图书馆河西馆正式开馆，这是镇上继城东馆之后的第二座公共图书馆。新馆共两层…"
  }
]
```

一条结果有四样东西：标题、网址、日期、一小段**摘要**。摘要是搜索引擎从正文里截出来的、搜索词最集中的一段，这里截 46 个字。**交回来的不是全文。**

看第 1 名的摘要：它把问题重复了一遍，没有回答。前五名的得分：

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="把原问题直接拿去搜，前五名和各自的得分">
<text x="8.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--muted)">1</text><text x="30.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">两座图书馆周日哪座关得晚？教你三招查清楚</text><rect x="30.0" y="32.0" width="330.0" height="13.0" rx="4" style="fill:var(--line)"/><text x="368.0" y="44.0" font-size="15" text-anchor="start" style="fill:var(--muted)">22.62</text><text x="8.0" y="74.0" font-size="16" text-anchor="start" style="fill:var(--muted)">2</text><text x="30.0" y="74.0" font-size="16" text-anchor="start" style="fill:var(--fg)">河西馆今天开馆，青竹镇有了第二座图书馆</text><rect x="30.0" y="82.0" width="72.7" height="13.0" rx="4" style="fill:var(--line)"/><text x="110.7" y="94.0" font-size="15" text-anchor="start" style="fill:var(--muted)">4.98</text><text x="8.0" y="124.0" font-size="16" text-anchor="start" style="fill:var(--muted)">3</text><text x="30.0" y="124.0" font-size="16" text-anchor="start" style="fill:var(--fg)">青竹镇公共文化设施一览</text><rect x="30.0" y="132.0" width="69.5" height="13.0" rx="4" style="fill:var(--line)"/><text x="107.5" y="144.0" font-size="15" text-anchor="start" style="fill:var(--muted)">4.77</text><text x="8.0" y="174.0" font-size="16" text-anchor="start" style="fill:var(--muted)">4</text><text x="30.0" y="174.0" font-size="16" text-anchor="start" style="fill:var(--fg)">青竹镇两日游攻略：老街、竹海和一座图书馆</text><rect x="30.0" y="182.0" width="58.6" height="13.0" rx="4" style="fill:var(--line)"/><text x="96.6" y="194.0" font-size="15" text-anchor="start" style="fill:var(--muted)">4.02</text><text x="8.0" y="224.0" font-size="16" text-anchor="start" style="fill:var(--muted)">5</text><text x="30.0" y="224.0" font-size="16" text-anchor="start" style="fill:var(--fg)">关于延长河西馆周日开放时间的公告</text><rect x="30.0" y="232.0" width="41.7" height="13.0" rx="4" style="fill:var(--line)"/><text x="79.7" y="244.0" font-size="15" text-anchor="start" style="fill:var(--muted)">2.86</text>
</svg>
<figcaption>图 1　把原问题一字不改拿去搜，得到的前五名。灰条是 BM25 得分。第 1 名和问题的字面最像，正文里却没有答案。</figcaption>
</figure>

第 1 名 22.62 分，第 2 名 4.98 分，是它的 4.5 倍。原因很简单：这一页的标题就是照着大家爱问的话写的，「两座」「哪座」「关得」「得晚」全都对得上。它的正文教你「打电话问」「看门口的告示」，没有提到任何一座具体的图书馆。

这种专门为了排在前面而写、内容空空的网页，常叫**内容农场**，真实的互联网上到处都是。Anthropic 2025 年写过他们做研究 Agent 的经验：早期版本总是挑中内容农场，放过了更权威但排名靠后的来源，后来在提示里加上「怎么判断来源好坏」，情况才好转。

## 把问题改写成搜索词

人问话和写网页，用的不是同一套字。所以第一件要做的事，是把问题改写成搜索词。

**先拆开。** 「两座图书馆，哪座关得晚」里其实有三个小问题：是哪两座？第一座几点关？第二座几点关？后两个要等第一个有了答案才写得出来，因为搜索词里要用到馆名：

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="一个问题拆成先后两步：先查是哪两座，再分别查周日几点关">
<rect x="120.0" y="8.0" width="240.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="240.0" y="32.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">周日哪座关得晚？</text><line x1="240.0" y1="46.0" x2="240.0" y2="70.0" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M240.0 78.0 L235.9 68.9 L244.1 68.9 z" style="fill:var(--accent)"/><rect x="120.0" y="80.0" width="240.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="240.0" y="104.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">先查：是哪两座？</text><line x1="200.0" y1="118.0" x2="128.6" y2="167.4" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M122.0 172.0 L127.2 163.5 L131.8 170.2 z" style="fill:var(--accent)"/><line x1="280.0" y1="118.0" x2="351.4" y2="167.4" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M358.0 172.0 L348.2 170.2 L352.8 163.5 z" style="fill:var(--accent)"/><text x="138.0" y="144.0" font-size="15" text-anchor="end" style="fill:var(--muted)">城东馆</text><text x="342.0" y="144.0" font-size="15" text-anchor="start" style="fill:var(--muted)">河西馆</text><rect x="10.0" y="174.0" width="220.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="120.0" y="198.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">城东馆周日几点关？</text><rect x="250.0" y="174.0" width="220.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="360.0" y="198.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">河西馆周日几点关？</text><line x1="122.0" y1="212.0" x2="193.0" y2="250.2" style="stroke:var(--fg);stroke-width:2.0;fill:none"/><path d="M200.0 254.0 L190.0 253.3 L193.9 246.1 z" style="fill:var(--fg)"/><line x1="358.0" y1="212.0" x2="287.0" y2="250.2" style="stroke:var(--fg);stroke-width:2.0;fill:none"/><path d="M280.0 254.0 L286.1 246.1 L290.0 253.3 z" style="fill:var(--fg)"/><rect x="150.0" y="256.0" width="180.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="240.0" y="280.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">比一比，回答</text>
</svg>
<figcaption>图 2　一个问题要分两步查。蓝框是要去搜的；第二步的搜索词里要写馆名，所以得等第一步查完才写得出来。</figcaption>
</figure>

一个问题要先查到 A，才知道怎么查 B，常叫**多跳**（multi-hop）问题。这个问题是两跳。

**先宽后窄。** 第一次搜「青竹镇 公共图书馆」，词少，范围大，先看看有什么。Anthropic 那篇文章也提到，Agent 容易一上来就写又长又细的搜索词，结果搜不到几条；他们在提示里要求先用短而宽的词，再一步步收窄。

**换个说法再搜一次。** 知道了馆名，就可以搜「河西馆 周日 关门」。再把「关门」换成「闭馆」，意思完全一样，结果却是这样：

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="两条只差一个词的搜索词，各自的前五名和它们说的关门时间">
<text x="8.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">河西馆 周日 关门</text><rect x="8.0" y="38.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="59.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">有问必答：几点关</text><text x="224.0" y="59.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">17:00</text><rect x="8.0" y="78.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="99.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">周末去哪儿：合集</text><text x="224.0" y="99.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">17:00</text><rect x="8.0" y="118.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="139.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">县报 2024：开馆</text><text x="224.0" y="139.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">17:00</text><rect x="8.0" y="158.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="179.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">旅行网：两日游攻略</text><text x="224.0" y="179.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">17:00</text><rect x="8.0" y="198.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="16.0" y="219.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">官网：延长公告</text><text x="224.0" y="219.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">20:00</text><text x="248.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">河西馆 周日 闭馆</text><rect x="248.0" y="38.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="256.0" y="59.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">官网：河西馆时间</text><text x="464.0" y="59.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">20:00</text><rect x="248.0" y="78.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="256.0" y="99.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">官网：延长公告</text><text x="464.0" y="99.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">20:00</text><rect x="248.0" y="118.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="256.0" y="139.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">林间小记：待到天黑</text><text x="464.0" y="139.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">20:00</text><rect x="248.0" y="158.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="256.0" y="179.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">官网：城东馆时间</text><text x="464.0" y="179.5" font-size="15" text-anchor="end" style="fill:var(--muted)">没说</text><rect x="248.0" y="198.0" width="224.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="256.0" y="219.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">有问必答：几点关</text><text x="464.0" y="219.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">17:00</text>
</svg>
<figcaption>图 3　两条搜索词只差最后一个词。右边的数字是这一页说的河西馆周日关门时间：橙色 17:00，绿色 20:00。</figcaption>
</figure>

左边前四名都说 17:00，右边前三名都说 20:00。**只差一个词，看到的答案就反过来了。**

为什么？过日子的人写「关门」，图书馆自己的网页写「闭馆」。搜索词用了谁的说法，就更容易搜到谁写的网页。所以只搜一次是不够的，尤其要试一试**第一手来源会用的那个词**。第一手来源，就是能直接说了算、或者亲眼见到的那一方，这里是图书馆自己。

## 看摘要，还是打开全文

「河西馆 周日 关门」的第 1 名是第 8 页「有问必答」，摘要是：

> …河西馆还书，请问河西馆周日几点关门？答：17:00 关门，16:45 停止入馆，别去太晚。补…

17:00，清清楚楚。但这段话在「补」字后面断了。打开全文，后面接着写的是：「补充一句，我没去过，是在溪山县报的开馆报道里看到的。」

摘要里有答案，却没有**答案从哪来**。截摘要的程序只管把搜索词最集中的地方截给你，而「我没去过」里一个搜索词也没有。所以摘要适合用来挑哪一页值得打开，不适合直接拿来下结论。

那为什么不把每一页都打开？因为长。五条摘要连同标题、网址、日期一共 404 个 token。小互联网的网页很短，一页才一百来个 token；真实的网页长得多，Anthropic 的文档给的平均数是一页约 2,500 个（10 kB 的网页）。按这个数算，打开五页是 $5 \times 2{,}500 = 12{,}500$ 个：

<figure class="fig">
<svg viewBox="0 0 480 138" role="img" aria-label="五条摘要、打开一页、打开五页各占多少 token">
<text x="86.0" y="29.0" font-size="16" text-anchor="end" style="fill:var(--fg)">五条摘要</text><rect x="96.0" y="8.0" width="9.7" height="30.0" rx="4" style="fill:var(--accent)"/><text x="113.7" y="29.0" font-size="16" text-anchor="start" style="fill:var(--accent)">404</text><text x="86.0" y="75.0" font-size="16" text-anchor="end" style="fill:var(--fg)">打开一页</text><rect x="96.0" y="54.0" width="60.0" height="30.0" rx="4" style="fill:var(--line)"/><text x="164.0" y="75.0" font-size="16" text-anchor="start" style="fill:var(--muted)">2,500</text><text x="86.0" y="121.0" font-size="16" text-anchor="end" style="fill:var(--fg)">打开五页</text><rect x="96.0" y="100.0" width="300.0" height="30.0" rx="4" style="fill:var(--line)"/><text x="404.0" y="121.0" font-size="16" text-anchor="start" style="fill:var(--muted)">12,500</text>
</svg>
<figcaption>图 4　往上下文里放的 token 数。摘要一行是上面那次搜索实际数出来的，后两行按真实网页平均一页 2,500 个推算。</figcaption>
</figure>

这些字都要留在上下文里，后面每转一圈还要重发一遍（Agent Loop 那一讲算过这笔账）。所以常见的做法是两步：**先看一批摘要，再挑一两页打开。**

现成的工具也把这两步分开，细节不同。Claude 的搜索和打开网页是两个工具，`web_search` 和 `web_fetch`；OpenAI 把搜索、打开网页、在页内查找做成同一个工具里的三种动作，`search`、`open_page`、`find_in_page`。有些工具给的「摘要」会长一些，甚至带上一大段正文，那一批结果本身就很占地方。所以新版的 Claude 搜索会让模型先写一小段代码，把搜回来的东西筛一遍，只让相关的部分进上下文（这个办法在《让模型写代码来调工具》那一讲细说）。

## 一圈一圈地搜

现在让它跑起来。每一圈做三件事：写一条搜索词；看五条结果，打开排名最前、还没打开过的那一页；停下来想一想，**知道了什么，还缺什么**。这就是 Agent Loop 那一讲的循环，只是工具换成了搜索。为了每一圈都看得清，再定一条规矩：**打开读过的才算「知道」，摘要里看到的只当线索**。（搜索词是我们替模型写的示意；排名、摘要和 token 数都是真算出来的。）

**第 1 圈**，搜「青竹镇 公共图书馆」，打开第 1 页，镇政府网站。知道了两条：两座馆叫城东馆和河西馆；两馆都归青竹镇图书馆管。这一页没写几点关，只说以各自官网公布的为准。还缺：两座馆各几点关。

**第 2 圈**，搜「城东馆 周日 关门」，打开第 3 页，图书馆官网。知道了：城东馆周日 18:00 关。还缺：河西馆。

**第 3 圈**，搜「河西馆 周日 关门」，打开第 8 页，有问必答。知道了两条：河西馆周日 17:00 关；这个说法出自溪山县报的开馆报道（搜索结果里也有这一篇，日期是 2024-05-12）。

<details class="pause"><summary>停一下：两座馆的时间都有了。这时就回答，会答成什么？</summary>

城东馆 18:00，河西馆 17:00，18:00 比 17:00 晚，所以会答「城东馆关得晚」。

这句话有理有据，还挂得上引用，但是错的。漏洞在第 1 圈就已经露出来了：镇政府那一页说「以各自官网公布的为准」，而河西馆的 17:00 来自一个没去过的网友，官网还没看过。

</details>

**第 4 圈**。上一圈的五条结果里还有一条线索：第 5 条是图书馆官网的公告，排在最后，没有打开，摘要里却露出了半句「河西馆周日闭馆时间由 17:00 延长至 20:00」。看来时间可能改过，而且官网用的词是「闭馆」。于是换成图书馆自己的说法，搜「河西馆 周日 闭馆」，打开第 2 页，官网。知道了：河西馆周日 **20:00** 关。和上一圈对不上了。

**第 5 圈**，把两个打架的数字一起放进搜索词，「河西馆 周日 17:00 20:00」，打开第 4 页，官网公告。知道了：2026 年 9 月 1 日起，由 17:00 延长到 20:00。对上了。

**第 6 圈**，搜「河西馆 周日 晚上」，看看有没有人亲眼见过。打开第 9 页，一篇博客，说晚上八点闭馆。和官网一致，没有新事实。

把每条事实是第几圈知道的画出来：

<figure class="fig">
<svg viewBox="0 0 480 278" role="img" aria-label="六圈搜索里每条事实是第几圈知道的">
<text x="256.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="296.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><text x="336.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">3</text><text x="376.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">4</text><text x="416.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">5</text><text x="456.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">6</text><text x="226.0" y="22.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第几圈</text><text x="226.0" y="54.0" font-size="15" text-anchor="end" style="fill:var(--fg)">两座馆叫城东馆、河西馆</text><rect x="239.0" y="37.0" width="34.0" height="24.0" rx="4" style="fill:var(--accent)"/><rect x="279.0" y="37.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="319.0" y="37.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="359.0" y="37.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="399.0" y="37.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="439.0" y="37.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><text x="226.0" y="84.0" font-size="15" text-anchor="end" style="fill:var(--fg)">两馆同归青竹镇图书馆管</text><rect x="239.0" y="67.0" width="34.0" height="24.0" rx="4" style="fill:var(--accent)"/><rect x="279.0" y="67.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="319.0" y="67.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="359.0" y="67.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="399.0" y="67.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="439.0" y="67.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><text x="226.0" y="114.0" font-size="15" text-anchor="end" style="fill:var(--fg)">城东馆周日 18:00 关</text><rect x="279.0" y="97.0" width="34.0" height="24.0" rx="4" style="fill:var(--accent)"/><rect x="319.0" y="97.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="359.0" y="97.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="399.0" y="97.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="439.0" y="97.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><text x="226.0" y="144.0" font-size="15" text-anchor="end" style="fill:var(--warn)">河西馆周日 17:00 关</text><rect x="319.0" y="127.0" width="34.0" height="24.0" rx="4" style="fill:var(--accent)"/><rect x="359.0" y="127.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="399.0" y="127.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="439.0" y="127.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><text x="226.0" y="174.0" font-size="15" text-anchor="end" style="fill:var(--fg)">17:00 出自县报 2024 年报道</text><rect x="319.0" y="157.0" width="34.0" height="24.0" rx="4" style="fill:var(--accent)"/><rect x="359.0" y="157.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="399.0" y="157.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="439.0" y="157.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><text x="226.0" y="204.0" font-size="15" text-anchor="end" style="fill:var(--ok)">河西馆周日 20:00 关</text><rect x="359.0" y="187.0" width="34.0" height="24.0" rx="4" style="fill:var(--accent)"/><rect x="399.0" y="187.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><rect x="439.0" y="187.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><text x="226.0" y="234.0" font-size="15" text-anchor="end" style="fill:var(--fg)">9 月 1 日起 17:00 改 20:00</text><rect x="399.0" y="217.0" width="34.0" height="24.0" rx="4" style="fill:var(--accent)"/><rect x="439.0" y="217.0" width="34.0" height="24.0" rx="4" style="fill:var(--line);opacity:0.6"/><text x="226.0" y="268.0" font-size="15" text-anchor="end" style="fill:var(--muted)">这一圈新增</text><text x="256.0" y="268.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><text x="296.0" y="268.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="336.0" y="268.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><text x="376.0" y="268.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="416.0" y="268.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="456.0" y="268.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0</text>
</svg>
<figcaption>图 5　每一列是一圈，每一行是一条事实。蓝格是这一圈新知道的，灰格是早就知道的。看最下面一行：第 6 圈什么新东西都没带回来。</figcaption>
</figure>

LangChain 开源的深度研究实现 open_deep_research，在提示里要求模型每搜一次就停下来问自己几句：找到了什么要紧的，还缺什么，够不够回答，要不要再搜。图 5 记的就是前两问的答案。

## 几页说法一样，算几个证据

把 12 页里提到河西馆周日几点关的全找出来，一共 7 页：

<figure class="fig">
<svg viewBox="0 0 480 202" role="img" aria-label="七个网页按说法分成两边">
<text x="8.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">说 17:00 的：4 页</text><text x="276.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">说 20:00 的：3 页</text><rect x="8.0" y="38.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="59.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">周末去哪儿：合集</text><rect x="8.0" y="80.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="101.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">旅行网：两日游攻略</text><rect x="8.0" y="122.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="143.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">有问必答：几点关</text><rect x="8.0" y="164.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="185.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">县报 2024：开馆</text><rect x="276.0" y="38.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="284.0" y="59.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">官网：河西馆时间</text><rect x="276.0" y="80.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="284.0" y="101.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">官网：延长公告</text><rect x="276.0" y="122.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="284.0" y="143.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">林间小记：待到天黑</text>
</svg>
<figcaption>图 6　按页数数票：说 17:00 的 4 页，说 20:00 的 3 页。</figcaption>
</figure>

4 比 3。如果按页数投票，17:00 赢，答案就错了。

毛病在于，**页数不等于证据数**。同一句话被抄了三遍，还是只有一个人说过它。要数的是互相独立的来源。怎么看出谁抄谁？有两条线索。

**它自己写了出处。** 第 7 页「周末去哪儿」末尾写着「转自《青竹镇两日游攻略》」，也就是第 6 页；第 6 页末尾写着「抄自溪山县报 2024 年的开馆报道」，也就是第 5 页；第 8 页写着「是在溪山县报的开馆报道里看到的」，也是第 5 页。顺着出处一步步往回走，三页都停在同一个地方。

**字句一模一样。** 就算不写出处也常能看出来。拿第 6、7 页和第 5 页比，最长的一段一字不差的文字有 30 个字符（标点和空格也算）：「周日 9:00 开门，17:00 关门，16:45 停止入馆」。第 8 页有 19 个：「17:00 关门，16:45 停止入馆」。各写各的，很难这么巧。对照一下官网，说的是同一条规矩，写法就不同：「闭馆前一刻钟停止入馆」。

另一边也要用同样的规矩：第 2 页和第 4 页都是图书馆官网发的，是同一家说的话，只算一个。第 9 页的博主自己去过，听见了广播，单独算一个。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="顺着出处往回找，七页只剩三个来源">
<text x="8.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">17:00：1 个来源</text><text x="276.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">20:00：2 个来源</text><rect x="8.0" y="38.0" width="170.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="16.0" y="59.5" font-size="14.5" text-anchor="start" style="fill:var(--muted)">周末去哪儿：合集</text><rect x="8.0" y="92.0" width="170.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="16.0" y="113.5" font-size="14.5" text-anchor="start" style="fill:var(--muted)">旅行网：两日游攻略</text><rect x="8.0" y="146.0" width="170.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="16.0" y="167.5" font-size="14.5" text-anchor="start" style="fill:var(--muted)">有问必答：几点关</text><rect x="8.0" y="200.0" width="170.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="16.0" y="221.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">县报 2024：开馆</text><line x1="93.0" y1="71.0" x2="93.0" y2="83.0" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M93.0 91.0 L88.9 81.9 L97.1 81.9 z" style="fill:var(--accent)"/><path d="M178 108 H222 V216 H190" style="stroke:var(--accent);stroke-width:2;fill:none"/><line x1="192.0" y1="216.0" x2="188.0" y2="216.0" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M180.0 216.0 L189.1 211.9 L189.1 220.1 z" style="fill:var(--accent)"/><path d="M178 162 H222" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="103.0" y="86.0" font-size="14" text-anchor="start" style="fill:var(--accent)">转自</text><text x="230.0" y="168.0" font-size="14" text-anchor="start" style="fill:var(--accent)">抄自</text><rect x="276.0" y="38.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="284.0" y="59.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">官网：河西馆时间</text><rect x="276.0" y="76.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="284.0" y="97.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">官网：延长公告</text><rect x="268.0" y="31.0" width="210.0" height="84.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.4;stroke-dasharray:4 4"/><text x="276.0" y="134.0" font-size="14.5" text-anchor="start" style="fill:var(--ok)">同一家：官网</text><rect x="276.0" y="200.0" width="196.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="284.0" y="221.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">林间小记：待到天黑</text><text x="276.0" y="192.0" font-size="14.5" text-anchor="start" style="fill:var(--ok)">自己去过</text>
</svg>
<figcaption>图 7　蓝箭头指向它抄的那一页。三页灰的都追回到县报 2024 年那篇，合起来算 1 个来源；官网的两页是同一家，也算 1 个。</figcaption>
</figure>

合并之后是 1 比 2，结论翻过来了。

Agent 很容易栽在这里。EMNLP 2026 的一篇论文专门做过这个试验：把同一条假消息换着说法写成好几页，页面上留着同一处来的痕迹，比如版式一样、发布的是同一家。深度研究 Agent 给它的信任，常常和看见另一组网页时差不多；那一组说的也是这条假消息，只是文风、网站各不相同，看不出有关联。也就是说，痕迹摆在那里，它往往也没有因此少信多少。作者的建议是，先弄清来源之间是不是独立，再动笔写答案。

<details class="pause"><summary>停一下：假如第 8 页的答主写的是「我上周日刚去过，17:00 就关了」，来源变成几比几？接下来该怎么办？</summary>

第 8 页不再是抄的，它成了自己去过的人，单独算一个来源。17:00 这边是县报和它，2 个；20:00 这边还是官网和博主，2 个。2 比 2。

这时数来源已经分不出高下，而且矛盾是真的：「上周日」在 9 月 1 日之后，官网却说那时已经延长了。可能是那天临时提前闭馆，也可能是他记错。该做的是再找一找有没有临时通知；找不到，就把两种说法都告诉用户，建议他打个电话。

</details>

## 说法打架，信谁

1 比 2 的票数并不多，不能光靠它定案。遇到两种说法，按顺序问三个问题。

**第一，说的是哪一天的事？** 注意不是「网页哪天发布的」。第 7 页发布于 2026 年 10 月 20 日，比官网的公告还晚将近两个月，看着更新；可它写的内容，是从 2025 年的攻略里转来的，攻略又是从 2024 年的报道里抄来的。

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="河西馆周日关门时间随日期的变化，以及各网页的发布日期">
<rect x="50.6" y="107.0" width="358.0" height="22.0" rx="3" style="fill:var(--warn)"/><rect x="408.6" y="107.0" width="51.4" height="22.0" rx="3" style="fill:var(--ok)"/><line x1="20.0" y1="148.0" x2="460.0" y2="148.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="150.1" y1="143.0" x2="150.1" y2="153.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="150.1" y="170.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2025 年 1 月</text><line x1="305.3" y1="143.0" x2="305.3" y2="153.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="305.3" y="170.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2026 年 1 月</text><text x="140.6" y="98.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">周日 17:00 关</text><text x="462.0" y="196.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--ok)">周日 20:00 关</text><line x1="434.3" y1="130.0" x2="434.3" y2="180.0" style="stroke:var(--ok);stroke-width:1.2;stroke-dasharray:3 3;fill:none"/><line x1="50.6" y1="67.0" x2="50.6" y2="106.0" style="stroke:var(--fg);stroke-width:1.3;stroke-dasharray:3 3;fill:none"/><text x="50.6" y="62.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">县报报道</text><line x1="227.9" y1="67.0" x2="227.9" y2="106.0" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:3 3;fill:none"/><text x="227.9" y="62.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">攻略抄它</text><line x1="405.6" y1="51.0" x2="405.6" y2="106.0" style="stroke:var(--fg);stroke-width:1.3;stroke-dasharray:3 3;fill:none"/><text x="401.6" y="46.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">官网公告</text><line x1="429.4" y1="25.0" x2="429.4" y2="106.0" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:3 3;fill:none"/><text x="425.4" y="20.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">合集再转一遍</text>
</svg>
<figcaption>图 8　横轴是日期。色带是图书馆当时真正执行的时间，虚线是各个网页发布的日子。「合集」发布在绿色那一段，写的却是橙色那一段的事。</figcaption>
</figure>

看图里的两段色带。县报没有写错：2024 年 5 月，河西馆周日确实 17:00 关。官网也没有写错：现在是 20:00。两句话说的是不同的日子，放在一起才像在打架。很多「冲突」都是这样来的。

**第二，谁是第一手？** 开放时间由图书馆自己定，所以官网是第一手；报纸、攻略、问答都是转述。每多转述一次，就多一次过期或抄错的机会。换个问题，第一手也会换：药品看说明书，法规看原文，产品价格看厂家的价目页。

**第三，有没有哪一页能解释为什么不一样？** 第 4 页的公告写着「由 17:00 延长至 20:00」，一句话同时提到两个数，把两边都说通了。它还顺带写着「城东馆的开放时间不作调整」：第 3 页是 1 月发布的，有了这一句，18:00 也可以放心用。能找到这样一页，冲突才算真的解决。找不到，就把两种说法和各自的日期都写给用户，不要悄悄挑一个。

模型做得怎么样？2026 年 2 月的一篇预印本也造了「小互联网」来测（比我们的大得多，几千篇文章），只在搜索结果第 1 名的位置塞进一篇看起来可信的假文章，正确的文章都还搜得到。GPT-5 的正确率从 65.1% 掉到 18.2%，而且很少因为说法对不上就多搜几次。作者也抽了一部分题请人来做，为的是确认题目做得出来：同样的条件下，人的正确率从 98% 降到 93%。

## 什么时候停

互联网是搜不完的，每多搜一圈都要花时间、花 token。一个自然的想法是看**新一圈还能带回多少新事实**。前面六圈依次是 2、1、2、1、1、0，累加起来是 2、3、5、6、7、7，线走平了，就可以停。

写成规则：**连着几圈没有新事实就停**。这条规则有一个坑。把刚才那几圈叫**路线甲**，再看另一条**路线乙**：前三圈完全一样，第 4 圈没有理会那条官网公告的线索，只是换了个问法，「河西馆 周日 几点关门」；第 5 圈再换一次，「河西馆 几点关门」。

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="两条路线知道的事实数随圈数的变化">
<line x1="44.0" y1="206.0" x2="454.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="16.0" x2="44.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="36.0" y="211.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="36.0" y="183.9" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="36.0" y="156.7" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><text x="36.0" y="129.6" font-size="14" text-anchor="end" style="fill:var(--muted)">3</text><text x="36.0" y="102.4" font-size="14" text-anchor="end" style="fill:var(--muted)">4</text><text x="36.0" y="75.3" font-size="14" text-anchor="end" style="fill:var(--muted)">5</text><text x="36.0" y="48.1" font-size="14" text-anchor="end" style="fill:var(--muted)">6</text><text x="36.0" y="21.0" font-size="14" text-anchor="end" style="fill:var(--muted)">7</text><text x="95.2" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="146.5" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="197.8" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="249.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="300.2" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="351.5" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="402.8" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><text x="454.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="52.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">知道的事实</text><text x="454.0" y="246.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第几圈</text><polyline points="44.0,209.0 95.2,154.7 146.5,127.6 197.8,73.3 249.0,73.3 300.2,73.3 351.5,46.1 402.8,19.0 454.0,19.0" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><circle cx="249.0" cy="73.3" r="4" style="fill:var(--warn)"/><circle cx="300.2" cy="73.3" r="4" style="fill:var(--warn)"/><circle cx="351.5" cy="46.1" r="4" style="fill:var(--warn)"/><circle cx="402.8" cy="19.0" r="4" style="fill:var(--warn)"/><circle cx="454.0" cy="19.0" r="4" style="fill:var(--warn)"/><polyline points="44.0,206.0 95.2,151.7 146.5,124.6 197.8,70.3 249.0,43.1 300.2,16.0 351.5,16.0 402.8,16.0 454.0,16.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="95.2" cy="151.7" r="4" style="fill:var(--accent)"/><circle cx="146.5" cy="124.6" r="4" style="fill:var(--accent)"/><circle cx="197.8" cy="70.3" r="4" style="fill:var(--accent)"/><circle cx="249.0" cy="43.1" r="4" style="fill:var(--accent)"/><circle cx="300.2" cy="16.0" r="4" style="fill:var(--accent)"/><circle cx="351.5" cy="16.0" r="4" style="fill:var(--accent)"/><circle cx="402.8" cy="16.0" r="4" style="fill:var(--accent)"/><circle cx="454.0" cy="16.0" r="4" style="fill:var(--accent)"/><text x="243.0" y="33.1" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">路线甲</text><text x="361.5" y="65.1" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">路线乙</text><text x="274.6" y="98.3" font-size="14.5" text-anchor="middle" style="fill:var(--warn)">这里也是平的</text>
</svg>
<figcaption>图 9　纵轴是一共知道了几条事实。甲到第 5 圈知道了全部 7 条，之后是平的。乙从第 3 圈到第 5 圈也是平的，可那时它还没打开过一页说 20:00 的。两条线都画满 8 圈，重合的地方错开一点画。</figcaption>
</figure>

路线乙在第 4、5 圈打开的是「周末去哪儿」和县报。它们说的还是 17:00，没有新事实，线也是平的。可这不是因为没东西可搜了，是因为它**一直在同一堆抄来抄去的网页里打转**。

拿四种停法各跑一遍。第一种最心急，手里一有两座馆的时间就回答：

| 停的规则 | 路线甲 | 路线乙 |
| --- | --- | --- |
| 一能回答就停 | 第 3 圈，城东馆（错） | 第 3 圈，城东馆（错） |
| 连着 1 圈没有新事实 | 第 6 圈，河西馆 | 第 4 圈，城东馆（错） |
| 连着 2 圈没有新事实 | 第 7 圈，河西馆 | 第 5 圈，城东馆（错） |
| 没有新事实，且两馆时间都有官网页 | 第 6 圈，河西馆 | 第 8 圈，河西馆 |

第三种停法要连着两圈都没有新事实，所以路线甲得再搜一圈：第 7 圈搜「青竹镇图书馆 公告」，打开的是县报开馆那一篇，还是没有新的，停下。

看最后一行。它比第二种多要求一件事：**每个关键数字都有一页第一手来源**。路线乙走到第 5 圈，河西馆的时间还没有官网作证，所以不许停；第 6 圈换成「闭馆」，搜到官网，第 7 圈找到公告，第 8 圈没有新事实，才停下来。和第三种停法比，多花了三圈，搜回来的文字从 2,692 个 token 涨到 4,194 个，换来的是答对。

这是一个很小的例子，但道理用得上：「没有新东西了」只说明这个方向挖完了，「证据够不够硬」要另外问。

真实系统里还有一道硬上限，和 Agent Loop 那一讲的最大圈数一样，防止它没完没了：

- Claude 的搜索工具有一个 `max_uses` 参数，限制一轮最多搜几次。文档说，查单个事实通常搜 1 到 3 次，比较多个对象的研究可以到 10 次以上。
- open_deep_research 的提示里写着：简单问题最多搜 2 到 3 次，复杂问题最多 5 次；另外，最近两次搜回来的东西差不多，就停。

搜索本身也收钱：Claude 是每 1,000 次 \$10，一次 1 美分，搜回来的文字另按输入 token 算。路线甲搜 6 次，搜索费 6 美分，搜回来和打开的文字一共 3,090 个 token（每圈重发的不算在内）。

## 把话和出处连起来

搜够了，开始写。模型写了四句话，方括号里是引用编号：

> ① 河西馆关得晚：它周日 20:00 关门，城东馆 18:00 关门。[1][2]
>
> ② 河西馆原来周日 17:00 关门，今年 9 月 1 日起延长到 20:00。[3][4]
>
> ③ 镇上的公共图书馆只有这两座。[5]
>
> ④ 周日晚上人不多，不用提前占座。

[1] 是第 2 页（官网，河西馆），[2] 是第 3 页（官网，城东馆），[3] 是第 4 页（公告），[4] 是第 10 页（县报，借书机），[5] 是第 1 页（镇政府）。这份回答是我们编的，里面故意留了两处毛病，下一节来抓。

先看引用在报文里长什么样。页面上那个能点的小角标，在 API 返回的数据里是一条**标注**。下面照 Gemini 的格式写（只取第一句，两个编号先按「第几个字」来数）：

```json
{
  "type": "text",
  "text": "河西馆关得晚：它周日 20:00 关门，城东馆 18:00 关门。",
  "annotations": [
    {
      "type": "url_citation",
      "url": "https://lib.qingzhu.example/hexi",
      "title": "河西馆开放时间",
      "start_index": 7,
      "end_index": 19
    },
    {
      "type": "url_citation",
      "url": "https://lib.qingzhu.example/chengdong",
      "title": "城东馆开放时间",
      "start_index": 20,
      "end_index": 32
    }
  ]
}
```

`text` 是回答的文字，里面没有角标。`annotations` 是一张单子，每条说一件事：回答里从 `start_index` 到 `end_index` 这几个字，出处是这个网址。你的程序照着单子，把角标插到对应的位置。

数一遍。编号从 0 开始，每个字、标点、空格都占一个号：

<figure class="fig">
<svg viewBox="0 0 480 186" role="img" aria-label="第一句话的每个字和它的编号">
<rect x="10.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="30.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">河</text><text x="30.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="52.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="72.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">西</text><text x="72.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="94.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="114.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">馆</text><text x="114.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="136.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="156.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">关</text><text x="156.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="178.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="198.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">得</text><text x="198.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">4</text><rect x="220.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="240.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">晚</text><text x="240.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><rect x="262.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="282.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">：</text><text x="282.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">6</text><rect x="304.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="304.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="324.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">它</text><text x="324.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">7</text><rect x="346.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="346.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="366.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">周</text><text x="366.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">8</text><rect x="388.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="388.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="408.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">日</text><text x="408.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">9</text><rect x="430.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="430.0" y="8.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="450.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">␣</text><text x="450.0" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">10</text><rect x="10.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="10.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="30.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">2</text><text x="30.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">11</text><rect x="52.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="52.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="72.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0</text><text x="72.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">12</text><rect x="94.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="94.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="114.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">:</text><text x="114.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">13</text><rect x="136.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="136.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="156.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0</text><text x="156.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">14</text><rect x="178.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="178.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="198.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0</text><text x="198.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">15</text><rect x="220.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="220.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="240.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">␣</text><text x="240.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">16</text><rect x="262.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="262.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="282.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">关</text><text x="282.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">17</text><rect x="304.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--accent);opacity:0.22"/><rect x="304.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="324.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">门</text><text x="324.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">18</text><rect x="346.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="366.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">，</text><text x="366.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">19</text><rect x="388.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="388.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="408.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">城</text><text x="408.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">20</text><rect x="430.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="430.0" y="70.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="450.0" y="92.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">东</text><text x="450.0" y="117.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">21</text><rect x="10.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="10.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="30.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">馆</text><text x="30.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">22</text><rect x="52.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="52.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="72.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">␣</text><text x="72.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">23</text><rect x="94.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="94.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="114.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="114.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">24</text><rect x="136.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="136.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="156.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">8</text><text x="156.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">25</text><rect x="178.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="178.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="198.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">:</text><text x="198.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">26</text><rect x="220.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="220.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="240.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0</text><text x="240.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">27</text><rect x="262.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="262.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="282.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0</text><text x="282.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">28</text><rect x="304.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="304.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="324.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">␣</text><text x="324.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">29</text><rect x="346.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="346.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="366.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">关</text><text x="366.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">30</text><rect x="388.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:var(--ok);opacity:0.22"/><rect x="388.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="408.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">门</text><text x="408.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">31</text><rect x="430.0" y="132.0" width="40.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="450.0" y="154.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">。</text><text x="450.0" y="179.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">32</text>
</svg>
<figcaption>图 10　第一句话逐字编号，从 0 数起，␣ 是空格。蓝色那段挂引用 [1]，绿色那段挂引用 [2]。</figcaption>
</figure>

[1] 从 7 到 19。起点算在内，终点**不算**在内，所以实际是第 7 号到第 18 号，一共 $19 - 7 = 12$ 个字符：「它周日 20:00 关门」。[2] 从 20 到 32：「城东馆 18:00 关门」。一句话里的两个数，各有各的出处。

这里有个中文用户容易踩的坑：**这两个数是按「字」数，还是按「字节」数？** Gemini 的 API 参考里写的是按字节，可它指南里的示例代码又直接拿这两个数去切字符串，那是按字。英文看不出差别，接中文之前，先拿一句话实测。一个汉字或中文标点在 UTF-8 编码里占 3 个字节，数字、英文冒号、空格占 1 个。按字节重新数一遍：

- 前面的「河西馆关得晚：」是 7 个字，$7 \times 3 = 21$，所以起点是 21。
- 「它周日 20:00 关门」里有 5 个汉字、5 个数字和冒号、2 个空格，$5 \times 3 + 5 + 2 = 22$，所以终点是 $21 + 22 = 43$。

如果接口给的是 21 和 43，程序却当成字来切，会切到哪里？完整的回答是四句话连在一起的，第 ① 句只有 33 个字符，切到第 43 个，早就进了第 ② 句，切出来的是「东馆 18:00 关门。河西馆原来周日 17」，角标挂到了别的话上。英文一个字母正好 1 个字节，两种数法一样，所以照着英文例子写的程序，换成中文才会露馅。

另外两家的写法不同，用之前要看清楚：

- **OpenAI** 也有 `start_index` 和 `end_index`，标的却是回答里**那个引用链接自己**的位置，好让你把它换成角标，不是被它支持的那句话。
- **Claude** 不给编号。它把回答切成一块一块，有出处的那一块带一个 `citations` 数组，里面除了网址和标题，还有 `cited_text`：从原网页抄来的一小段，最多 150 个字符。

```json
[
  {
    "type": "text",
    "text": "河西馆关得晚："
  },
  {
    "type": "text",
    "text": "它周日 20:00 关门",
    "citations": [
      {
        "type": "web_search_result_location",
        "url": "https://lib.qingzhu.example/hexi",
        "title": "河西馆开放时间",
        "encrypted_index": "Eo8BCioIAhgB…",
        "cited_text": "河西馆开放时间：周二至周五 9:00–18:00，周六和周日 9:00–20:00，周一闭馆。"
      }
    ]
  }
]
```

三种里，`cited_text` 对读者最有用：不用打开网页，就能先看一眼原文到底说了什么。（`encrypted_index` 是一串加密的凭据，多轮对话时要原样传回去。）

<details class="pause"><summary>停一下：你的程序觉得开头那句「河西馆关得晚：」多余，把它删了。这时 [1] 的两个数还是 7 和 19 吗？</summary>

不是了。删掉了前面 7 个字，后面每个字的编号都少 7：$7 - 7 = 0$，$19 - 7 = 12$，应该是 0 和 12。

如果只改文字、不改编号，7 到 19 圈住的就是「00 关门，城东馆 18」，两句话各占半截。所以先插好角标，再改文字；或者改了文字，就把后面的编号一起减掉。

</details>

## 引用也会错：覆盖和准确

有角标，不等于有根据。逐条打开来看：

- **[1]** 官网写着「周六和周日 9:00–20:00」。它支持第 ① 句的前半句，没有提城东馆。
- **[2]** 官网写着「周日 9:00–18:00」。它支持第 ① 句的后半句。两条合起来，整句就有了支持。
- **[3]** 公告写着 9 月 1 日起由 17:00 延长至 20:00，支持第 ② 句的整句。
- **[4]** 县报写的是「9 月起，青竹镇图书馆河西馆一楼新添了两台自助借书机」。也是 9 月，也是河西馆，但没有一个字讲几点关门。**不支持。**
- **[5]** 镇政府写着「本镇现有公共图书馆两座」，支持第 ③ 句。

第 ④ 句没有引用。

<figure class="fig">
<svg viewBox="0 0 480 228" role="img" aria-label="四句话和五条引用的支持关系">
<text x="174.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">[1]</text><text x="222.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">[2]</text><text x="270.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">[3]</text><text x="318.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">[4]</text><text x="366.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">[5]</text><text x="430.0" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">整句有支持？</text><text x="8.0" y="69.0" font-size="16" text-anchor="start" style="fill:var(--fg)">① 河西馆关得晚</text><rect x="155.0" y="44.0" width="38.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><rect x="158.0" y="47.0" width="16.0" height="32.0" rx="2" style="fill:var(--ok);opacity:0.75"/><rect x="203.0" y="44.0" width="38.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><rect x="222.0" y="47.0" width="16.0" height="32.0" rx="2" style="fill:var(--ok);opacity:0.75"/><rect x="251.0" y="44.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="299.0" y="44.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="347.0" y="44.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="430.0" y="70.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">有</text><text x="8.0" y="115.0" font-size="16" text-anchor="start" style="fill:var(--fg)">② 9 月起延长</text><rect x="155.0" y="90.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="203.0" y="90.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="251.0" y="90.0" width="38.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><rect x="254.0" y="93.0" width="16.0" height="32.0" rx="2" style="fill:var(--ok);opacity:0.75"/><rect x="270.0" y="93.0" width="16.0" height="32.0" rx="2" style="fill:var(--ok);opacity:0.75"/><rect x="299.0" y="90.0" width="38.0" height="38.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="318.0" y="116.0" font-size="20" text-anchor="middle" font-weight="700" style="fill:var(--warn)">×</text><rect x="347.0" y="90.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="430.0" y="116.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">有</text><text x="8.0" y="161.0" font-size="16" text-anchor="start" style="fill:var(--fg)">③ 只有这两座</text><rect x="155.0" y="136.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="203.0" y="136.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="251.0" y="136.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="299.0" y="136.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="347.0" y="136.0" width="38.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><rect x="350.0" y="139.0" width="16.0" height="32.0" rx="2" style="fill:var(--ok);opacity:0.75"/><rect x="366.0" y="139.0" width="16.0" height="32.0" rx="2" style="fill:var(--ok);opacity:0.75"/><text x="430.0" y="162.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">有</text><text x="8.0" y="207.0" font-size="16" text-anchor="start" style="fill:var(--fg)">④ 晚上人不多</text><rect x="155.0" y="182.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="203.0" y="182.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="251.0" y="182.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="299.0" y="182.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><rect x="347.0" y="182.0" width="38.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="430.0" y="208.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">没有</text>
</svg>
<figcaption>图 11　每行一句话，每列一条引用。绿色涂满是支持整句，涂一半是只支持半句；橙色 × 是一点都不支持。第 ④ 句没有引用。</figcaption>
</figure>

两处毛病性质不同，要用两个数来量。

**引用覆盖**（citation recall）：回答里的句子，有几成是整句都有引用支持的。① ② ③ 有，④ 没有：

$$
\begin{aligned}
\text{覆盖} &= \frac{\text{整句有支持的句子}}{\text{全部句子}} \\[8pt]
&= \frac{3}{4} = 75\%
\end{aligned}
$$

**引用准确**（citation precision）：挂出来的引用，有几成真的支持它那句话。[4] 不支持，其余四条支持：

$$
\begin{aligned}
\text{准确} &= \frac{\text{支持本句的引用}}{\text{全部引用}} \\[8pt]
&= \frac{4}{5} = 80\%
\end{aligned}
$$

[1] 和 [2] 各自只支持半句，为什么都算对？规则是这样的：同一句的几条引用合起来能撑住整句，而且没有哪一条单独就够，那么每一条都有功劳，都算对。

两个数各管各的。删掉引用 [4]，准确变成 $4/4 = 100\%$，覆盖还是 75%。删掉第 ④ 句，覆盖变成 $3/3 = 100\%$，准确还是 80%。只看其中一个，就会漏掉另一种毛病。

这两个数来自 2023 年的一篇论文（Liu 等）。他们请人逐句核对了当时四个生成式搜索产品的回答，平均覆盖只有 51.5%，准确 74.5%：将近一半的句子没有得到引用的完整支持，四条引用里有一条对不上。他们数的是「关于外部世界的陈述」，「希望对你有帮助」这类客套话不算在内。

这几年产品换了好几代，问题还在。2025 年的 DeepTRACE 换了一套更细的办法，由另一个模型来判对错，测了几家产品的联网搜索和深度研究模式，引用准确大多在 40% 到 80% 之间，表里最低的一项只有 31.4%。（两项研究的数法不同，不能直接比谁进步了多少。）

<details class="pause"><summary>停一下：如果回答写的是「河西馆周日 17:00 关门」，挂的是第 8 页「有问必答」。这条引用算对还是算错？</summary>

算对。第 8 页确实写着「17:00 关门」，和这句话完全对得上。覆盖和准确都可以是 100%，答案却是错的。

这两个数量的是「回答和它引的网页一不一致」，不管「网页自己对不对」。网页可不可信，是前面两节的事：几个独立来源，说的是哪一天，是不是第一手。两件事都要查，缺一不可。

</details>

## 从一圈搜索到深度研究

产品里的「深度研究」（Deep Research）骨架没有变，还是前面这些动作，只是放大了很多倍。大到什么程度？Gemini 的文档给了一个中等任务的估计：大约搜 80 次，输入一共约 25 万个 token（其中五到七成命中缓存），输出约 6 万个，花 1 到 3 美元，多数在 20 min 内做完。我们刚才搜了 6 次，新读进来的只有三千来个 token，连每圈重发的一起算，也就 11,000 个。放大之后，多出了几道工序：

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="深度研究的四步：定范围、分头查、汇总、核对引用">
<rect x="150.0" y="8.0" width="180.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="240.0" y="32.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">① 定范围，派活</text><line x1="200.0" y1="46.0" x2="91.5" y2="85.3" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M84.0 88.0 L91.2 81.1 L94.0 88.7 z" style="fill:var(--accent)"/><rect x="14.0" y="90.0" width="140.0" height="56.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="84.0" y="114.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">② 城东馆</text><text x="84.0" y="136.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">搜 → 读 → 搜</text><line x1="84.0" y1="148.0" x2="192.4" y2="183.5" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M200.0 186.0 L190.1 187.0 L192.6 179.3 z" style="fill:var(--accent)"/><line x1="240.0" y1="46.0" x2="240.0" y2="80.0" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M240.0 88.0 L235.9 78.9 L244.1 78.9 z" style="fill:var(--accent)"/><rect x="170.0" y="90.0" width="140.0" height="56.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="240.0" y="114.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">② 河西馆</text><text x="240.0" y="136.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">搜 → 读 → 搜</text><line x1="240.0" y1="148.0" x2="240.0" y2="178.0" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M240.0 186.0 L235.9 176.9 L244.1 176.9 z" style="fill:var(--accent)"/><line x1="280.0" y1="46.0" x2="388.5" y2="85.3" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M396.0 88.0 L386.0 88.7 L388.8 81.1 z" style="fill:var(--accent)"/><rect x="326.0" y="90.0" width="140.0" height="56.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="396.0" y="114.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">② …</text><text x="396.0" y="136.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">搜 → 读 → 搜</text><line x1="396.0" y1="148.0" x2="287.6" y2="183.5" style="stroke:var(--accent);stroke-width:2.0;fill:none"/><path d="M280.0 186.0 L287.4 179.3 L289.9 187.0 z" style="fill:var(--accent)"/><rect x="150.0" y="188.0" width="180.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="240.0" y="212.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">③ 汇总成稿</text><line x1="240.0" y1="226.0" x2="240.0" y2="246.0" style="stroke:var(--fg);stroke-width:2.0;fill:none"/><path d="M240.0 254.0 L235.9 244.9 L244.1 244.9 z" style="fill:var(--fg)"/><path d="M150 206 H6 V26 H138" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:5 4;fill:none"/><line x1="138.0" y1="26.0" x2="141.0" y2="26.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><path d="M149.0 26.0 L139.9 30.1 L139.9 21.9 z" style="fill:var(--muted)"/><text x="16.0" y="180.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">还缺就再派</text><rect x="130.0" y="256.0" width="220.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="240.0" y="280.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">④ 逐句核对引用</text>
</svg>
<figcaption>图 12　深度研究把前面的动作放大成四步。每个蓝框里都是一个完整的搜索循环，和图 5 那种一样。</figcaption>
</figure>

1. **定范围，派活。** 问题太大，先说清楚要查哪几方面、不查什么。范围错了，后面几十次搜索都白费，所以有的产品会先反问你一句，或者先把研究计划给你看。Gemini 的深度研究接口就可以设成先交计划，你改过、点头了再开始。
2. **分头查。** 把互不相干的几块派给几个子 Agent，各转各的搜索循环，只把结论交回来。我们的问题可以一个查城东馆，一个查河西馆；不过这么小的问题，一个 Agent 就够了。Anthropic 给自己系统定的分寸是：查一个简单事实，1 个 Agent 调 3 到 10 次工具；直接对比几样东西，2 到 4 个子 Agent，每个调 10 到 15 次；复杂的研究才用 10 个以上。分头查省多少时间、多花多少 token，放在「多模型网关与多 Agent 编排」那一讲里算。
3. **汇总。** 主 Agent 读完各份结论，发现缺一块，就回到 ① 再派一次，都齐了才成稿。前面说的去重和处理冲突都在这一步：两个子 Agent 各自找到「17:00」，可能抄的是同一篇旧文。
4. **核对引用。** Anthropic 的系统最后有一个专门的 CitationAgent，拿着报告和搜来的原文，一句一句找出处。

报告越长，值得警惕的地方越多。假设每句话有八成把握是对的，4 句话大约错 1 句；一份 100 句的报告大约错 20 句，而你不会真的把上百个角标全点一遍。（这是推算，八成是随手取的数。）所以最后还得靠你自己抽查，抽在要紧的地方。

## 你自己怎么验

不用每句都查。拿刚才那份回答走一遍：

1. **挑最要紧的一句。** 问自己哪句错了损失最大。这里是第 ① 句：你会照着它周日晚上七点出门，它要是错了，就白跑一趟。
2. **点开它的引用，在原文里找到那句话。** 打开 [1]，搜「周日」，看到「周六和周日 9:00–20:00」，对得上。只有标题看着相关、找不到那句话的，当作没有引用。
3. **看是谁写的、说的是哪一天。** 图书馆官网，2026 年 9 月 1 日发布，第一手，而且是新的。如果点开的是攻略或问答，就顺着它的出处再往回走一步。
4. **没挂引用的话，当它没说。** 第 ④ 句「周日晚上人不多，不用提前占座」听着很贴心。翻开第 9 页那篇博客：「自习区几乎坐满了」「天黑以后人还是不少」，正好相反。

整个过程只点开了一两个链接。

最后提醒一句：Agent 打开的网页里，还可能藏着写给它看的指令。那是另一类风险，在《AI 怎么浏览网页、操作电脑》那一讲里细说。

## 实验里讲了什么

1. **小互联网**：在 12 个网页上真的用 BM25 搜，自己写搜索词，看排名、摘要和 token；把「关门」换成「闭馆」，看前几名说的时间怎样反过来。
2. **几页算几个来源**：打开「顺着出处合并」，看 4 比 3 变成 1 比 2；改一改谁抄谁，看结果会不会再翻。
3. **什么时候停**：两条路线、四种停法，搜索词可以自己改，看它在第几圈停下、花多少 token、答对没有。
4. **核对引用**：4 句话 5 条引用，自己判断支持不支持，覆盖和准确跟着变；删掉一条引用或一句话，看哪个数会动。
5. **从报文到角标**：拖动 `start_index` 和 `end_index`，看圈住了哪几个字；再把字节当成字来数一次。

## 和前后两讲的关系

RAG 那一讲在自己的手册里找一段话，上一讲在自己的代码仓库里找一行代码，资料都是自家的，找到了大体就能信。这一讲把范围放到整个互联网，「找到」只是开头，后面还有去重、判断新旧、核对出处。循环本身来自 Agent Loop 那一讲，搜来的文字怎么占满窗口、怎么压缩，在上下文窗口那一讲。

这三讲有一个共同的前提：答案就写在某个地方的某句话里。下一讲《用大白话查数据库》要对付的是另一类问题，比如「一共卖了多少」：没有哪句话写着答案，得从一张表里算出来。

## 延伸阅读

- Nelson F. Liu, Tianyi Zhang, Percy Liang, *Evaluating Verifiability in Generative Search Engines* (2023)，引用覆盖与准确的定义，51.5% 与 74.5% 的出处
- Ruihua Zhou et al., *Evidence Laundering: Deep Research Agents Mistake Correlated Sources for Independent Evidence* (EMNLP 2026)，把互相抄的网页当成独立证据
- Shrey Shah, Levent Ozgur, *The Synthetic Web: Adversarially-Curated Mini-Internets for Diagnosing Epistemic Weaknesses of Language Agents* (2026)，第 1 名是假文章时，正确率掉多少
- *DeepTRACE: Auditing Deep Research AI Systems for Tracking Reliability Across Citations and Evidence* (2025)，引用准确大多在 40% 到 80% 之间的出处
- Jeremy Hadfield et al., *How we built our multi-agent research system*, Anthropic (2025-06-13)，先宽后窄、内容农场、CitationAgent
- LangChain, *open_deep_research*（GitHub 仓库），提示词里写着每搜一次的反思和停止条件
- Claude 的 web search 与 web fetch 文档、OpenAI 的 web search 文档、Gemini 的 Google Search 与 Deep Research 文档（工具动作、引用格式与价格，2026-12-28 查）
