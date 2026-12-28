---
title: "Embedding 与 RAG：为什么检索有时答非所问"
description: "模型没读过你的资料，就得先替它找出来。用一本 40 条的小手册和一个问题「牛奶开封后能放多久」从头走到尾：切块、把文字变成向量、用 2 维小数字手算余弦、换成真实的 24 维、排序取前几条、拼进上下文。结果第一名是植物奶。再看答非所问的六个原因，逐个词手算 BM25，用名次手算 RRF，最后用 rerank 把答案排回第一。八个实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Agent", "RAG", "Embedding", "BM25", "rerank"]
lab: /labs/rag-embedding/
series: ai-mastery
order: 115
---

<!-- 本文由 labs-src/rag-embedding/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

RAG（Retrieval-Augmented Generation，检索增强生成）就是三个动作：从你的资料里**找出**最相关的几段，把它们**放进**上下文，让模型**照着答**。

「找」通常靠 embedding：把一段文字变成一串数，也就是一个向量，说的事情越近，两个向量的夹角越小。但夹角小只说明「讲的是同一类事」，不说明「这就是答案」。很多答非所问，就是从这道缝里漏出来的。

这一讲用一本很小的手册和一个问题走到底：**「牛奶开封后能放多久？」** 前半讲把整条路走一遍，会看到向量检索把**植物奶**排在了牛奶前面；后半讲看还有哪些地方会出错，再一步步把正确的那一条排回第一。

## 模型没读过这本手册

假设你开了一家咖啡馆，有一本《青竹咖啡馆员工手册》，一共 40 条、1,416 个字（这本手册是为这一讲虚构的）。其中第 5 条写着：

> 牛奶：鲜奶开封后必须冷藏，48 小时内用完；未开封的按包装日期先进先出。

店员问模型：「牛奶开封后能放多久？」模型的参数里没有这本手册，它只能凭读过的网页说一个常见的说法。听起来合理，但不是这家店的规定。这家店的规定是 48 小时。

办法只有一个：把手册里的话放进上下文，让模型读到。上一讲说过，窗口里只放现在要用的东西。那么是整本放进去，还是只放相关的几条？

- **整本放。** 这本手册一共 1,164 个 token，放得下，而且不会漏。Anthropic 在 2024 年的一篇工程文章里建议：资料不到 20 万 token（大约 500 页）时，可以直接全放进提示里，不必做检索。
- **只放相关的。** 真实的知识库可能有几万份文档、几亿个 token，放不下；就算放得下，每问一次都要为全部内容付一次钱。这时才需要先检索。

所以按大小来说，这本手册并不需要 RAG。拿它当例子，是因为它够小，每一步的输入和输出都能摆在你眼前。

整条路一共七步：

<figure class="fig">
<svg viewBox="0 0 480 286" role="img" aria-label="RAG 流水线：离线切块、向量化、入库，在线向量化问题、排序、拼上下文、回答">
<text x="6.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">离线：资料入库，只做一次</text><rect x="6.0" y="32.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="56.0" y="55.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">手册</text><text x="56.0" y="75.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,416 字</text><rect x="128.0" y="32.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="178.0" y="55.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">① 切块</text><text x="178.0" y="75.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">40 条</text><rect x="250.0" y="32.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="300.0" y="55.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">② 向量化</text><text x="300.0" y="75.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">40 个向量</text><rect x="372.0" y="32.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="422.0" y="55.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">③ 入库</text><text x="422.0" y="75.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">向量 + 原文</text><line x1="108.0" y1="59.0" x2="117.0" y2="59.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M125.0 59.0 L115.9 63.1 L115.9 54.9 z" style="fill:var(--muted)"/><line x1="230.0" y1="59.0" x2="239.0" y2="59.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M247.0 59.0 L237.9 63.1 L237.9 54.9 z" style="fill:var(--muted)"/><line x1="352.0" y1="59.0" x2="361.0" y2="59.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M369.0 59.0 L359.9 63.1 L359.9 54.9 z" style="fill:var(--muted)"/><text x="6.0" y="126.0" font-size="14" text-anchor="start" style="fill:var(--muted)">在线：每问一次，做一遍</text><rect x="6.0" y="138.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="56.0" y="161.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">问题</text><text x="56.0" y="181.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">牛奶能放多久</text><rect x="128.0" y="138.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="178.0" y="161.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">④ 向量化</text><text x="178.0" y="181.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1 个向量</text><rect x="372.0" y="138.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="422.0" y="161.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">⑤ 比对排序</text><text x="422.0" y="181.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">取前 <tspan font-style="italic">k</tspan> 条</text><line x1="108.0" y1="165.0" x2="117.0" y2="165.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M125.0 165.0 L115.9 169.1 L115.9 160.9 z" style="fill:var(--accent)"/><line x1="230.0" y1="165.0" x2="361.0" y2="165.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M369.0 165.0 L359.9 169.1 L359.9 160.9 z" style="fill:var(--accent)"/><line x1="422.0" y1="88.0" x2="422.0" y2="127.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M422.0 135.0 L417.9 125.9 L426.1 125.9 z" style="fill:var(--muted)"/><rect x="372.0" y="226.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="422.0" y="249.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">⑥ 拼上下文</text><text x="422.0" y="269.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">资料 + 问题</text><rect x="128.0" y="226.0" width="100.0" height="54.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="178.0" y="249.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">⑦ 模型回答</text><text x="178.0" y="269.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">48 小时内用完</text><line x1="422.0" y1="194.0" x2="422.0" y2="215.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M422.0 223.0 L417.9 213.9 L426.1 213.9 z" style="fill:var(--accent)"/><line x1="370.0" y1="253.0" x2="239.0" y2="253.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M231.0 253.0 L240.1 248.9 L240.1 257.1 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 1　RAG 的七步。上面一行是离线做的，资料不变就不用重做；下面蓝色的路每问一次走一遍。②和④用的是同一个模型。</figcaption>
</figure>

上面一行是**离线**做的：资料先处理好，存起来。下面是**在线**的：每来一个问题走一遍。接下来按图里的编号，拿这个问题一步一步走。

## 切块（①）

资料要先切成小块，每块叫一个 chunk。为什么不整本当一块？有两个原因：

1. 一块最后只会变成**一个**向量。整本手册讲了四十件事，压成一个向量，哪件事都不突出。
2. 放进上下文的单位是块。块越大，带进去的无关内容越多。

这本手册本来就是一条一条写的，所以最自然的切法是一条当一块，得到 40 块。后面会反复见到其中这几条：

| 编号 | 原文 |
| --- | --- |
| <span style="white-space:nowrap">第 5 条</span> | 牛奶：鲜奶开封后必须冷藏，48 小时内用完；未开封的按包装日期先进先出。 |
| <span style="white-space:nowrap">第 6 条</span> | 植物奶：燕麦奶和豆奶开封后冷藏不超过 5 天，每次使用前摇匀。 |
| <span style="white-space:nowrap">第 9 条</span> | 咖啡豆：开封后的咖啡豆放进密封罐，避光保存，建议 14 天内用完。 |
| <span style="white-space:nowrap">第 13 条</span> | 奶泡：打奶温度 60 到 65 ℃，手感是烫但还能握住奶缸底部。 |
| <span style="white-space:nowrap">第 28 条</span> | 消防：灭火器在吧台后方和储物间门口各一个，每月检查压力表指针是否在绿色区域。 |

答案在第 5 条。真实的文档往往没有这么整齐，得按字数切，那会惹出麻烦，后面专门讲。

## 把一段文字变成一串数（②④）

**embedding 模型**是这样一个函数：读进一段文字，输出固定个数的一串数。不管读进去的是 5 个字还是 500 个字，输出的个数都一样。

注意力那一讲里也有 embedding，那里是**一个 token** 对应一个向量。这里是**一整段话**对应一个向量，用来代表这段话在讲什么。

先看一个只输出 2 个数的缩小版。为了好懂，假设这两个数有明确的意思：

- 第 1 个数：这段话有多像在讲「奶」。
- 第 2 个数：这段话有多像在讲「能放多久」。

给问题和四条资料各写两个数（示意数字）：

| 谁 | 向量 | 为什么 |
| --- | --- | --- |
| 问题 | $(3,\ 4)$ | 又讲奶，又问能放多久 |
| 第 5 条 牛奶 | $(8,\ 6)$ | 两样都讲 |
| 第 9 条 咖啡豆 | $(0,\ 5)$ | 讲能放多久，和奶无关 |
| 第 13 条 奶泡 | $(5,\ 0)$ | 讲奶，没讲能放多久 |
| 第 28 条 灭火器 | $(-4,\ 3)$ | 「每月检查」和时间沾一点边，离奶很远，所以是负数 |

2 个数可以画成平面上的一支箭头：

<figure class="fig">
<svg viewBox="0 0 480 250" role="img" aria-label="问题和四条资料的 2 维向量画成箭头">
<line x1="16.0" y1="240.0" x2="16.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="46.0" y1="240.0" x2="46.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="76.0" y1="240.0" x2="76.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="106.0" y1="240.0" x2="106.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="136.0" y1="240.0" x2="136.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="166.0" y1="240.0" x2="166.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="196.0" y1="240.0" x2="196.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="226.0" y1="240.0" x2="226.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="256.0" y1="240.0" x2="256.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="286.0" y1="240.0" x2="286.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="316.0" y1="240.0" x2="316.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="346.0" y1="240.0" x2="346.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="376.0" y1="240.0" x2="376.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="406.0" y1="240.0" x2="406.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="436.0" y1="240.0" x2="436.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="466.0" y1="240.0" x2="466.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="222.0" x2="472.0" y2="222.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="192.0" x2="472.0" y2="192.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="162.0" x2="472.0" y2="162.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="132.0" x2="472.0" y2="132.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="102.0" x2="472.0" y2="102.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="72.0" x2="472.0" y2="72.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="42.0" x2="472.0" y2="42.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="12.0" x2="472.0" y2="12.0" style="stroke:var(--line);stroke-width:0.8;fill:none"/><line x1="7.0" y1="222.0" x2="472.0" y2="222.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><line x1="166.0" y1="240.0" x2="166.0" y2="12.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="472.0" y="242.0" font-size="14" text-anchor="end" style="fill:var(--muted)">讲「奶」</text><text x="158.0" y="24.0" font-size="14" text-anchor="end" style="fill:var(--muted)">讲「能放多久」</text><line x1="166.0" y1="222.0" x2="399.6" y2="46.8" style="stroke:var(--ok);stroke-width:3;fill:none"/><path d="M406.0 42.0 L401.1 50.7 L396.2 44.2 z" style="fill:var(--ok)"/><line x1="166.0" y1="222.0" x2="166.0" y2="80.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M166.0 72.0 L170.1 81.1 L161.9 81.1 z" style="fill:var(--muted)"/><line x1="166.0" y1="222.0" x2="308.0" y2="222.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M316.0 222.0 L306.9 226.1 L306.9 217.9 z" style="fill:var(--muted)"/><line x1="166.0" y1="222.0" x2="52.4" y2="136.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M46.0 132.0 L55.8 134.2 L50.9 140.7 z" style="fill:var(--muted)"/><line x1="166.0" y1="222.0" x2="251.2" y2="108.4" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M256.0 102.0 L253.8 111.8 L247.3 106.9 z" style="fill:var(--accent)"/><path d="M223.6 178.8 A72.0 72.0 0 0 0 209.2 164.4" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><text x="220.8" y="165.2" font-size="17" text-anchor="middle" font-style="italic" style="fill:var(--warn)">θ</text><text x="256.0" y="90.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">问题 (3, 4)</text><text x="412.0" y="32.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">第 5 条 牛奶 (8, 6)</text><text x="158.0" y="74.0" font-size="14" text-anchor="end" style="fill:var(--fg)">第 9 条 咖啡豆 (0, 5)</text><text x="320.0" y="210.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 13 条 奶泡 (5, 0)</text><text x="9.0" y="120.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 28 条 灭火器 (−4, 3)</text>
</svg>
<figcaption>图 2　问题（蓝）和四条资料的 2 维向量（示意数字）。看蓝色和绿色两支箭头之间的夹角 <i>θ</i>：它最小，所以第 5 条和问题最近。</figcaption>
</figure>

两支箭头的方向越一致，说明两段话越像在讲同一件事。数学那一讲讲过怎么量「方向有多一致」：用**余弦相似度**，就是夹角的余弦。问题的向量记作 $q$，资料的向量记作 $d$：

$$
\cos\theta = \frac{q \cdot d}{\lVert q \rVert\, \lVert d \rVert}
$$

上面是点积（对应位置相乘再相加），下面是两支箭头的长度相乘。1 是方向完全相同，0 是互相垂直，负数是朝着相反的方向。

算问题 $q = (3,\ 4)$ 和第 5 条 $d = (8,\ 6)$。先算点积：

$$
q \cdot d = 3 \times 8 + 4 \times 6 = 24 + 24 = 48
$$

再算两个长度：

$$
\begin{aligned}
\lVert q \rVert &= \sqrt{3^2 + 4^2} = \sqrt{25} = 5 \\
\lVert d \rVert &= \sqrt{8^2 + 6^2} = \sqrt{100} = 10
\end{aligned}
$$

相除：

$$
\cos\theta = \frac{48}{5 \times 10} = 0.96
$$

另外三条照样算，三个长度都是 5：

| 和谁比 | 点积 | 长度相乘 | 余弦 |
| --- | --- | --- | --- |
| 第 5 条 牛奶 | $24 + 24 = 48$ | $5 \times 10$ | $0.96$ |
| 第 9 条 咖啡豆 | $0 + 20 = 20$ | $5 \times 5$ | $0.8$ |
| 第 13 条 奶泡 | $15 + 0 = 15$ | $5 \times 5$ | $0.6$ |
| 第 28 条 灭火器 | $-12 + 12 = 0$ | $5 \times 5$ | $0$ |

从大到小排，牛奶第一，灭火器最后。检索要做的就是这件事：**给每一块算一个余弦，排序。**

实际的系统会先把每个向量除以自己的长度，让长度都等于 1 再存。这样分母永远是 $1 \times 1$，查询时只剩一次点积。比如 $q$ 变成 $(0.6,\ 0.8)$，$d$ 变成 $(0.8,\ 0.6)$，点积 $0.48 + 0.48 = 0.96$，和刚才一样。

<details class="pause"><summary>停一下：第 13 条只讲打奶的温度，一个字没提能放多久，为什么余弦还有 0.6，而不是 0？</summary>

问题的向量里有两样东西：讲奶（3）和问能放多久（4）。第 13 条占了「讲奶」这一样，所以点积里有 $3 \times 5 = 15$ 这一项，不是 0。

余弦相似度量的是「两段话有多少地方一致」：问题里的两样，沾上一样，就能拿到一部分分数。它不会因为「没回答到问题」就给 0 分。这一点后面会反复出现。

</details>

## 换成真的 24 个数

真实的模型不会有「讲奶」「能放多久」这样写好标签的数。它输出几百到几千个数，每个数的含义是训练时自己长出来的，人很难说清。

实验页里有一个真的小 embedding 模型，打开页面时现场训练：读 84 句咖啡馆里的日常话（都不是手册原文），学会把一段文字变成 24 个数。我们跟着问题走一遍，看这 24 个数是怎么来的。

**先切成词。** 这个小模型把相邻两个字当作一个词（英文单词和数字整个算一个词），「牛奶开封后能放多久」切成 8 个：牛奶、奶开、开封、封后、后能、能放、放多、多久。

**每个词有一串学好的数。** 每个词对应 24 个数，外加一个权重：在训练语料里越少见的词，权重越大，因为它更能说明这句话在讲什么。

**按权重加起来，就是整句话的向量。** 拿第 4 个数当例子，8 个词各出一份：

| 词 | 几句语料里有 | 权重 | 第 4 个数 | 相乘 |
| --- | --- | --- | --- | --- |
| <span style="white-space:nowrap">牛奶</span> | 6 | 0.278 | 0.237 | 0.0658 |
| <span style="white-space:nowrap">奶开</span> | 2 | 0.345 | 0.087 | 0.0299 |
| <span style="white-space:nowrap">开封</span> | 4 | 0.304 | 0.126 | 0.0383 |
| <span style="white-space:nowrap">封后</span> | 1 | 0.377 | 0.041 | 0.0153 |
| <span style="white-space:nowrap">后能</span> | 1 | 0.377 | 0.040 | 0.0151 |
| <span style="white-space:nowrap">能放</span> | 1 | 0.377 | 0.040 | 0.0151 |
| <span style="white-space:nowrap">放多</span> | 1 | 0.377 | 0.040 | 0.0151 |
| <span style="white-space:nowrap">多久</span> | 1 | 0.377 | 0.040 | 0.0151 |

权重 0.278 是这样来的：用 $n$ 表示几句语料里有这个词，先算 $\ln\frac{85}{n+1} + 1$（85 是 84 句加 1）。「牛奶」$n = 6$，得 3.497；只出现过一次的「多久」得 4.750。再把 8 个词的结果一起除以 12.59，让 8 个权重的平方加起来正好是 1，免得句子越长、向量也越长：$3.497 / 12.59 \approx 0.278$。

最后一列加起来：

$$
\begin{aligned}
&0.0658 + 0.0299 + 0.0383 + 0.0153 \\
&+ 0.0151 + 0.0151 + 0.0151 + 0.0151 \\
&\approx 0.2097
\end{aligned}
$$

（表里的数都四舍五入过，相乘用的是舍入之前的数。你拿计算器按表里的数算，末位可能差 1 到 2。下同。）

所以问题向量的第 4 个数是 0.2097。另外 23 个数同样各算一次，就得到完整的 $q$。40 条手册也各算一遍，得到 40 个向量，和原文一起存好（图 1 的 ③）。专门存向量、按向量查找的数据库就叫**向量库**。

**词的那一串数从哪来？** 从 84 句语料里来。做法叫 LSA：把「哪个词出现在哪句话里」排成一张 84 行、1,095 列的大表（一共 1,095 个不同的词），再用线性代数里的 SVD（奇异值分解）把它压缩成 24 个主要的方向。SVD 的细节不影响往下读，只要知道结果：**总在相似的句子里出现的词，会得到方向相近的向量。** 算几对词的余弦就能看到：

| 两个词 | 余弦 |
| --- | --- |
| 牛奶 和 鲜奶 | 0.790 |
| 牛奶 和 豆奶 | 0.770 |
| 牛奶 和 冷藏 | 0.871 |
| 工资 和 薪水 | 0.981 |
| 牛奶 和 报修 | −0.047 |
| 牛奶 和 灭火 | −0.032 |

「工资」和「薪水」没有一个字相同，模型也没查过词典，但它们总在差不多的句子里出现，所以几乎同向。

现在拿 24 维的 $q$ 和第 5 条的 $d$ 算余弦。公式和 2 维时一模一样，只是点积从 2 项变成 24 项：

<figure class="fig">
<svg viewBox="0 0 480 336" role="img" aria-label="问题与第 5 条的 24 维向量和逐项乘积">
<text x="12.0" y="18.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan style="fill:var(--accent)" font-weight="600">问题 </tspan><tspan font-style="italic" style="fill:var(--accent)">q</tspan><tspan style="fill:var(--accent)">，长度 0.356</tspan></text><line x1="12.0" y1="76.0" x2="468.0" y2="76.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="14.0" y="68.9" width="14.0" height="7.1" rx="1.5" style="fill:var(--accent)"/><rect x="32.9" y="76.0" width="14.0" height="3.8" rx="1.5" style="fill:var(--warn)"/><rect x="51.8" y="76.0" width="14.0" height="5.8" rx="1.5" style="fill:var(--warn)"/><rect x="70.7" y="41.5" width="14.0" height="34.5" rx="1.5" style="fill:var(--accent)"/><rect x="89.6" y="65.3" width="14.0" height="10.7" rx="1.5" style="fill:var(--accent)"/><rect x="108.5" y="75.5" width="14.0" height="1.0" rx="1.5" style="fill:var(--accent)"/><rect x="127.4" y="73.3" width="14.0" height="2.7" rx="1.5" style="fill:var(--accent)"/><rect x="146.3" y="76.0" width="14.0" height="4.0" rx="1.5" style="fill:var(--warn)"/><rect x="165.2" y="76.0" width="14.0" height="3.5" rx="1.5" style="fill:var(--warn)"/><rect x="184.1" y="76.0" width="14.0" height="9.2" rx="1.5" style="fill:var(--warn)"/><rect x="203.0" y="76.0" width="14.0" height="9.0" rx="1.5" style="fill:var(--warn)"/><rect x="221.9" y="76.0" width="14.0" height="25.4" rx="1.5" style="fill:var(--warn)"/><rect x="240.8" y="76.0" width="14.0" height="14.6" rx="1.5" style="fill:var(--warn)"/><rect x="259.7" y="66.2" width="14.0" height="9.8" rx="1.5" style="fill:var(--accent)"/><rect x="278.6" y="72.8" width="14.0" height="3.2" rx="1.5" style="fill:var(--accent)"/><rect x="297.5" y="70.4" width="14.0" height="5.6" rx="1.5" style="fill:var(--accent)"/><rect x="316.4" y="76.0" width="14.0" height="11.3" rx="1.5" style="fill:var(--warn)"/><rect x="335.3" y="72.1" width="14.0" height="3.9" rx="1.5" style="fill:var(--accent)"/><rect x="354.2" y="64.0" width="14.0" height="12.0" rx="1.5" style="fill:var(--accent)"/><rect x="373.1" y="65.9" width="14.0" height="10.1" rx="1.5" style="fill:var(--accent)"/><rect x="392.0" y="72.6" width="14.0" height="3.4" rx="1.5" style="fill:var(--accent)"/><rect x="410.9" y="67.6" width="14.0" height="8.4" rx="1.5" style="fill:var(--accent)"/><rect x="429.8" y="74.2" width="14.0" height="1.8" rx="1.5" style="fill:var(--accent)"/><rect x="448.7" y="57.2" width="14.0" height="18.8" rx="1.5" style="fill:var(--accent)"/><text x="12.0" y="146.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan style="fill:var(--ok)" font-weight="600">第 5 条 </tspan><tspan font-style="italic" style="fill:var(--ok)">d</tspan><tspan style="fill:var(--ok)">，长度 0.414</tspan></text><line x1="12.0" y1="204.0" x2="468.0" y2="204.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="14.0" y="193.5" width="14.0" height="10.5" rx="1.5" style="fill:var(--ok)"/><rect x="32.9" y="204.0" width="14.0" height="5.9" rx="1.5" style="fill:var(--warn)"/><rect x="51.8" y="204.0" width="14.0" height="9.8" rx="1.5" style="fill:var(--warn)"/><rect x="70.7" y="156.0" width="14.0" height="48.0" rx="1.5" style="fill:var(--ok)"/><rect x="89.6" y="189.0" width="14.0" height="15.0" rx="1.5" style="fill:var(--ok)"/><rect x="108.5" y="204.0" width="14.0" height="1.5" rx="1.5" style="fill:var(--warn)"/><rect x="127.4" y="203.9" width="14.0" height="1.0" rx="1.5" style="fill:var(--ok)"/><rect x="146.3" y="204.0" width="14.0" height="7.5" rx="1.5" style="fill:var(--warn)"/><rect x="165.2" y="204.0" width="14.0" height="11.9" rx="1.5" style="fill:var(--warn)"/><rect x="184.1" y="204.0" width="14.0" height="10.9" rx="1.5" style="fill:var(--warn)"/><rect x="203.0" y="204.0" width="14.0" height="6.7" rx="1.5" style="fill:var(--warn)"/><rect x="221.9" y="204.0" width="14.0" height="26.7" rx="1.5" style="fill:var(--warn)"/><rect x="240.8" y="204.0" width="14.0" height="5.4" rx="1.5" style="fill:var(--warn)"/><rect x="259.7" y="191.5" width="14.0" height="12.5" rx="1.5" style="fill:var(--ok)"/><rect x="278.6" y="204.0" width="14.0" height="4.9" rx="1.5" style="fill:var(--warn)"/><rect x="297.5" y="194.8" width="14.0" height="9.2" rx="1.5" style="fill:var(--ok)"/><rect x="316.4" y="204.0" width="14.0" height="9.8" rx="1.5" style="fill:var(--warn)"/><rect x="335.3" y="200.8" width="14.0" height="3.2" rx="1.5" style="fill:var(--ok)"/><rect x="354.2" y="202.3" width="14.0" height="1.7" rx="1.5" style="fill:var(--ok)"/><rect x="373.1" y="202.3" width="14.0" height="1.7" rx="1.5" style="fill:var(--ok)"/><rect x="392.0" y="204.0" width="14.0" height="1.0" rx="1.5" style="fill:var(--warn)"/><rect x="410.9" y="201.1" width="14.0" height="2.9" rx="1.5" style="fill:var(--ok)"/><rect x="429.8" y="204.0" width="14.0" height="10.2" rx="1.5" style="fill:var(--warn)"/><rect x="448.7" y="187.4" width="14.0" height="16.6" rx="1.5" style="fill:var(--ok)"/><text x="12.0" y="268.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">逐项相乘，24 个乘积加起来 = 0.1326</text><line x1="12.0" y1="322.0" x2="468.0" y2="322.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="14.0" y="320.0" width="14.0" height="2.0" rx="1.5" style="fill:var(--fg)"/><rect x="32.9" y="321.4" width="14.0" height="1.0" rx="1.5" style="fill:var(--fg)"/><rect x="51.8" y="320.5" width="14.0" height="1.5" rx="1.5" style="fill:var(--fg)"/><rect x="70.7" y="278.0" width="14.0" height="44.0" rx="1.5" style="fill:var(--fg)"/><rect x="89.6" y="317.7" width="14.0" height="4.3" rx="1.5" style="fill:var(--fg)"/><rect x="108.5" y="322.0" width="14.0" height="1.0" rx="1.5" style="fill:var(--warn)"/><rect x="127.4" y="322.0" width="14.0" height="1.0" rx="1.5" style="fill:var(--fg)"/><rect x="146.3" y="321.2" width="14.0" height="1.0" rx="1.5" style="fill:var(--fg)"/><rect x="165.2" y="320.9" width="14.0" height="1.1" rx="1.5" style="fill:var(--fg)"/><rect x="184.1" y="319.3" width="14.0" height="2.7" rx="1.5" style="fill:var(--fg)"/><rect x="203.0" y="320.4" width="14.0" height="1.6" rx="1.5" style="fill:var(--fg)"/><rect x="221.9" y="304.1" width="14.0" height="17.9" rx="1.5" style="fill:var(--fg)"/><rect x="240.8" y="319.9" width="14.0" height="2.1" rx="1.5" style="fill:var(--fg)"/><rect x="259.7" y="318.7" width="14.0" height="3.3" rx="1.5" style="fill:var(--fg)"/><rect x="278.6" y="322.0" width="14.0" height="1.0" rx="1.5" style="fill:var(--warn)"/><rect x="297.5" y="320.6" width="14.0" height="1.4" rx="1.5" style="fill:var(--fg)"/><rect x="316.4" y="319.1" width="14.0" height="2.9" rx="1.5" style="fill:var(--fg)"/><rect x="335.3" y="321.7" width="14.0" height="1.0" rx="1.5" style="fill:var(--fg)"/><rect x="354.2" y="321.5" width="14.0" height="1.0" rx="1.5" style="fill:var(--fg)"/><rect x="373.1" y="321.6" width="14.0" height="1.0" rx="1.5" style="fill:var(--fg)"/><rect x="392.0" y="322.0" width="14.0" height="1.0" rx="1.5" style="fill:var(--warn)"/><rect x="410.9" y="321.4" width="14.0" height="1.0" rx="1.5" style="fill:var(--fg)"/><rect x="429.8" y="322.0" width="14.0" height="1.0" rx="1.5" style="fill:var(--warn)"/><rect x="448.7" y="313.7" width="14.0" height="8.3" rx="1.5" style="fill:var(--fg)"/><text x="92.7" y="296.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 4 个：0.0611</text>
</svg>
<figcaption>图 3　真实的 24 维向量，一根柱子是一个数，橙色是负数。看上下对应的位置：两边同高同低，乘积就是正的，加起来就大。</figcaption>
</figure>

看第 4 根柱子：上面两行都很高，乘积 $0.2097 \times 0.2915 \approx 0.0611$，一根就占了总和的 46%。24 个乘积加起来是 0.1326，再除以两个长度：

$$
\begin{aligned}
\cos\theta &= \frac{0.1326}{0.3556 \times 0.4137} \\[6pt]
&= \frac{0.1326}{0.1471} \approx 0.901
\end{aligned}
$$

意思相近、字面不同的句子，也会这样聚到一起。拿 9 句短话各算出 24 个数，投影到一个平面上看：

<figure class="fig">
<svg viewBox="0 0 480 378" role="img" aria-label="九句话的 24 维向量投影到一个平面上，分成三簇">
<circle cx="236" cy="176" r="130" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><line x1="94.0" y1="176.0" x2="378.0" y2="176.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="236.0" y1="38.0" x2="236.0" y2="314.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="236.0" y1="176.0" x2="326.3" y2="129.6" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><circle cx="326.3" cy="129.6" r="4.5" style="fill:var(--ok)"/><line x1="236.0" y1="176.0" x2="320.6" y2="119.2" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><circle cx="320.6" cy="119.2" r="4.5" style="fill:var(--ok)"/><line x1="236.0" y1="176.0" x2="318.7" y2="122.5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><circle cx="318.7" cy="122.5" r="4.5" style="fill:var(--ok)"/><line x1="236.0" y1="176.0" x2="152.8" y2="141.4" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><circle cx="152.8" cy="141.4" r="4.5" style="fill:var(--warn)"/><line x1="236.0" y1="176.0" x2="142.6" y2="122.1" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><circle cx="142.6" cy="122.1" r="4.5" style="fill:var(--warn)"/><line x1="236.0" y1="176.0" x2="164.8" y2="113.7" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><circle cx="164.8" cy="113.7" r="4.5" style="fill:var(--warn)"/><line x1="236.0" y1="176.0" x2="243.1" y2="254.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><circle cx="243.1" cy="254.0" r="4.5" style="fill:var(--muted)"/><line x1="236.0" y1="176.0" x2="238.5" y2="261.8" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><circle cx="238.5" cy="261.8" r="4.5" style="fill:var(--muted)"/><line x1="236.0" y1="176.0" x2="233.6" y2="281.6" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><circle cx="233.6" cy="281.6" r="4.5" style="fill:var(--muted)"/><line x1="236.0" y1="176.0" x2="318.8" y2="125.1" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M325.6 121.0 L320.0 129.2 L315.7 122.3 z" style="fill:var(--accent)"/><text x="290.0" y="26.0" font-size="13" text-anchor="start" style="fill:var(--ok)">牛奶开封后要冷藏，两天内用完</text><text x="290.0" y="45.0" font-size="13" text-anchor="start" style="fill:var(--ok)">鲜奶开了以后能放多久</text><text x="290.0" y="64.0" font-size="13" text-anchor="start" style="fill:var(--ok)">开封的奶放久了会坏</text><text x="8.0" y="26.0" font-size="13" text-anchor="start" style="fill:var(--warn)">咖啡机坏了要怎么报修</text><text x="8.0" y="45.0" font-size="13" text-anchor="start" style="fill:var(--warn)">机器出故障先联系维修</text><text x="8.0" y="64.0" font-size="13" text-anchor="start" style="fill:var(--warn)">设备出问题不要自己拆</text><text x="236.0" y="330.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">灭火器放在什么地方</text><text x="236.0" y="349.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">着火了先断电再疏散</text><text x="236.0" y="368.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">消防安全检查压力表</text><text x="335.6" y="126.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">问题</text>
</svg>
<figcaption>图 4　9 句话的 24 维向量，投影到其中一个平面上。绿色在讲牛奶，橙色在讲报修，灰色在讲消防。同一件事的不同说法挤在一起，蓝色的问题落在绿色那一簇里。</figcaption>
</figure>

绿色那一簇里，「牛奶开封后要冷藏，两天内用完」和「鲜奶开了以后能放多久」按两字一词来切，只有「奶开」一个词相同，余弦却有 0.871。这就是 embedding 比「数相同的字」强的地方。

## 排序，取前 k 条（⑤）

拿问题的向量和 40 条手册各算一次余弦，从高到低排：

<figure class="fig">
<svg viewBox="0 0 480 280" role="img" aria-label="40 条按余弦相似度排序的前 8 名">
<text x="8.0" y="27.0" font-size="14" text-anchor="start" style="fill:var(--muted)">1</text><text x="30.0" y="27.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 6 条 植物奶</text><rect x="172.0" y="10.0" width="217.7" height="23.0" rx="3" style="fill:var(--line)"/><text x="397.7" y="27.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.922</text><text x="8.0" y="59.0" font-size="14" text-anchor="start" style="fill:var(--muted)">2</text><text x="30.0" y="59.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">第 5 条 牛奶</text><rect x="172.0" y="42.0" width="212.7" height="23.0" rx="3" style="fill:var(--ok)"/><text x="392.7" y="59.0" font-size="15" text-anchor="start" style="fill:var(--ok)">0.901</text><text x="8.0" y="91.0" font-size="14" text-anchor="start" style="fill:var(--muted)">3</text><text x="30.0" y="91.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 9 条 咖啡豆</text><rect x="172.0" y="74.0" width="142.6" height="23.0" rx="3" style="fill:var(--line)"/><text x="322.6" y="91.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.604</text><text x="8.0" y="137.0" font-size="14" text-anchor="start" style="fill:var(--muted)">4</text><text x="30.0" y="137.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 7 条 冷藏</text><rect x="172.0" y="120.0" width="60.1" height="23.0" rx="3" style="fill:var(--line)"/><text x="240.1" y="137.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.255</text><text x="8.0" y="169.0" font-size="14" text-anchor="start" style="fill:var(--muted)">5</text><text x="30.0" y="169.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 10 条 咖啡豆</text><rect x="172.0" y="152.0" width="55.4" height="23.0" rx="3" style="fill:var(--line)"/><text x="235.4" y="169.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.235</text><text x="8.0" y="201.0" font-size="14" text-anchor="start" style="fill:var(--muted)">6</text><text x="30.0" y="201.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 24 条 外卖</text><rect x="172.0" y="184.0" width="55.4" height="23.0" rx="3" style="fill:var(--line)"/><text x="235.4" y="201.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.235</text><text x="8.0" y="233.0" font-size="14" text-anchor="start" style="fill:var(--muted)">7</text><text x="30.0" y="233.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 31 条 Wi-Fi</text><rect x="172.0" y="216.0" width="38.3" height="23.0" rx="3" style="fill:var(--line)"/><text x="218.3" y="233.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.162</text><text x="8.0" y="265.0" font-size="14" text-anchor="start" style="fill:var(--muted)">8</text><text x="30.0" y="265.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 27 条 卫生</text><rect x="172.0" y="248.0" width="25.2" height="23.0" rx="3" style="fill:var(--line)"/><text x="205.2" y="265.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.107</text><line x1="8.0" y1="108.0" x2="472.0" y2="108.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:6 5;fill:none"/><text x="472.0" y="102.0" font-size="14" text-anchor="end" style="fill:var(--warn)"><tspan font-style="italic">k</tspan> = 3</text>
</svg>
<figcaption>图 5　40 条手册按和问题的余弦相似度排序，这里是前 8 名。绿色是真正的答案，它排在第 2。橙色虚线以上是取走的 3 条。</figcaption>
</figure>

第一名是**植物奶**，0.922；真正的答案**牛奶**是 0.901，排第二。第三名咖啡豆 0.604，再往后就陡降到 0.255。

这不是程序算错了。两条的写法几乎一样：某种奶，开封后，冷藏，若干时间以内。模型的训练语料里还有一句「燕麦奶、豆奶这些植物奶和牛奶一样，开封后也要冷藏」，它学到的就是：这两样是一回事。

检索不会只取第一名，而是取前 $k$ 名，叫 **top-k**。这里 $k$ 取多少，直接决定结果：

- $k = 1$：只拿到植物奶。答案没拿到。
- $k = 3$：拿到植物奶、牛奶、咖啡豆。答案在里面，旁边陪着两条无关的。

## 拼进上下文，让模型回答（⑥⑦）

检索的产物是几段原文，不是向量。程序把它们拼成一段文字，放进请求里。取 $k = 3$ 时，发给模型 API 的请求是这样（以 Anthropic 的 Messages API 为例）：

```json
{
  "model": "claude-sonnet-5-6",
  "max_tokens": 1024,
  "system": "你是青竹咖啡馆的店员助手。只根据 <资料> 里的条目回答；资料里没有答案，就直说没有。",
  "messages": [
    {
      "role": "user",
      "content": "<资料>\n[第 6 条] 植物奶：…\n[第 5 条] 牛奶：…\n[第 9 条] 咖啡豆：…\n</资料>\n\n牛奶开封后能放多久？"
    }
  ]
}
```

三条原文在这里用省略号缩短了。把 `content` 里的 `\n` 换成真的换行、原文补全，模型读到的就是：

```
<资料>
[第 6 条] 植物奶：燕麦奶和豆奶开封后冷藏不超过 5 天，每次使用前摇匀。
[第 5 条] 牛奶：鲜奶开封后必须冷藏，48 小时内用完；未开封的按包装日期先进先出。
[第 9 条] 咖啡豆：开封后的咖啡豆放进密封罐，避光保存，建议 14 天内用完。
</资料>

牛奶开封后能放多久？
```

逐行看是谁写的：

- `system` 那句是**开发者**写的。它做了两件事：要求只根据资料答；允许说「没有」。
- `<资料>` 标签和 `[第 6 条]` 这样的编号是**程序**加的。标签告诉模型哪一段是资料，编号让它能注明出处。
- 三条原文是**手册**里的，一字未改。
- 最后一行是**用户**的问题。Anthropic 的文档建议长资料放在前面、问题放在最后。

这些文字一共 158 个 token（系统提示 33，资料连同标签和编号 116，问题 9；用实验页的 o200k 分词器数，不含对话模板的标记）。同样的写法把 40 条全放进去，是 1,492 个：手册原文 1,164，其余是编号、标签、系统提示和问题。这里只用了它的 11%。

模型读完，按第 5 条回答：「鲜奶开封后要冷藏，48 小时内用完（第 5 条）。」（回答是示意的，下同。）

如果 $k = 1$，资料里就只剩植物奶那一条。模型有两种可能的反应：细心一点的，发现资料只讲燕麦奶和豆奶，说「资料里没有」；粗心一点的，直接答「开封后冷藏不超过 5 天」。两种都不对，后一种更糟：它有条有理，还能给出处，可是照它做，牛奶要多放三天。

到这里七步走完了。注意最后这个错误出在哪：模型读得没错，是**检索没把该给的给它**。RAG 出错时，毛病常常在模型动笔之前就已经有了。

## 真实的模型是怎么学会的

页内的小模型只会数「哪些词常在一起」。真实的 embedding 模型是一个 Transformer，和前面讲过的语言模型是同一类结构：读进整段文字，每个 token 都经过一层层注意力，最后取出一个向量代表整段。常见的取法是取某个特殊 token 的输出：BGE-M3 取开头的 `[CLS]`，Qwen3-Embedding 取结尾的 `[EOS]`。

它的训练目标很直接：**让问题离它自己的答案近，离别人的答案远。** 训练数据是一对一对的（问题，答案段落）。一次拿一批，同一批里别的问题的答案，正好当作「错误答案」。这叫**对比学习**。

用前面手算过的 2 维数字算一次。假设一批里有 4 段资料，第 5 条是这个问题的正确答案，另外三条是别的问题的答案。4 个余弦是 $0.96$、$0.8$、$0.6$、$0$。

先除以一个温度 $\tau$，把差距放大。这里取 $\tau = 0.1$（示意，SimCSE 论文用的是 0.05）：

$$
\begin{aligned}
0.96 / 0.1 &= 9.6, & 0.8 / 0.1 &= 8.0, \\
0.6 / 0.1 &= 6.0, & 0 / 0.1 &= 0
\end{aligned}
$$

再用 softmax 变成概率。softmax 只看差距，所以每个数都减去最大的 9.6 再取指数：$e^{0} = 1$，$e^{-1.6} \approx 0.2019$，$e^{-3.6} \approx 0.0273$，$e^{-9.6} \approx 0.0001$。加起来是 1.2293。「选中第 5 条」的概率：

$$
p = \frac{1}{1.2293} \approx 0.813
$$

损失和预训练那一讲一样，取正确选项概率的负对数。$-\ln\frac{1}{x}$ 就是 $\ln x$，所以这里的损失是 $\ln 1.2293 \approx 0.206$。要让损失变小，就要让 0.96 比另外三个高出更多：把问题和第 5 条拉近，把其余的推开。先把这 5 个向量都缩放到长度 1（余弦不变），再按这个损失直接调它们，走 20 步（梯度下降，学习率 0.02）：

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="对比学习前后，问题与四条资料的方向">
<circle cx="116" cy="142" r="84" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="116.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">训练前</text><line x1="116.0" y1="142.0" x2="176.8" y2="96.4" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M183.2 91.6 L178.3 100.3 L173.4 93.8 z" style="fill:var(--ok)"/><line x1="116.0" y1="142.0" x2="116.0" y2="66.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M116.0 58.0 L120.1 67.1 L111.9 67.1 z" style="fill:var(--muted)"/><line x1="116.0" y1="142.0" x2="192.0" y2="142.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M200.0 142.0 L190.9 146.1 L190.9 137.9 z" style="fill:var(--muted)"/><line x1="116.0" y1="142.0" x2="55.2" y2="96.4" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M48.8 91.6 L58.6 93.8 L53.7 100.3 z" style="fill:var(--muted)"/><line x1="116.0" y1="142.0" x2="161.6" y2="81.2" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><path d="M166.4 74.8 L164.2 84.6 L157.7 79.7 z" style="fill:var(--accent)"/><circle cx="356" cy="142" r="84" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="356.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">走 20 步之后</text><line x1="356.0" y1="142.0" x2="414.1" y2="93.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M420.2 87.9 L415.9 96.9 L410.6 90.6 z" style="fill:var(--ok)"/><line x1="356.0" y1="142.0" x2="345.1" y2="66.8" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M343.9 58.9 L349.3 67.3 L341.2 68.5 z" style="fill:var(--muted)"/><line x1="356.0" y1="142.0" x2="431.7" y2="148.5" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M439.7 149.1 L430.3 152.4 L430.9 144.3 z" style="fill:var(--muted)"/><line x1="356.0" y1="142.0" x2="295.2" y2="96.4" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M288.8 91.6 L298.5 93.8 L293.7 100.3 z" style="fill:var(--muted)"/><line x1="356.0" y1="142.0" x2="408.3" y2="86.9" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><path d="M413.8 81.1 L410.5 90.5 L404.6 84.9 z" style="fill:var(--accent)"/><line x1="216.0" y1="206.0" x2="246.0" y2="206.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M254.0 206.0 L244.9 210.1 L244.9 201.9 z" style="fill:var(--fg)"/><text x="171.2" y="64.4" font-size="14" text-anchor="start" style="fill:var(--accent)">问题</text><text x="191.6" y="92.8" font-size="14" text-anchor="start" style="fill:var(--ok)">牛奶</text><text x="110.0" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">咖啡豆</text><text x="206.0" y="160.0" font-size="14" text-anchor="start" style="fill:var(--muted)">奶泡</text><text x="48.4" y="82.8" font-size="14" text-anchor="end" style="fill:var(--muted)">灭火器</text><text x="419.3" y="71.3" font-size="14" text-anchor="start" style="fill:var(--accent)">问题</text><text x="428.3" y="96.7" font-size="14" text-anchor="start" style="fill:var(--ok)">牛奶</text><text x="336.8" y="51.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">咖啡豆</text><text x="445.7" y="167.8" font-size="14" text-anchor="start" style="fill:var(--muted)">奶泡</text><text x="288.4" y="82.8" font-size="14" text-anchor="end" style="fill:var(--muted)">灭火器</text><text x="116.0" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">和牛奶 0.96，和咖啡豆 0.80</text><text x="356.0" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">和牛奶 0.99，和咖啡豆 0.62</text><text x="116.0" y="274.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">选对的概率 0.813</text><text x="356.0" y="274.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">选对的概率 0.954</text>
</svg>
<figcaption>图 6　同一组箭头（都缩放到长度 1）按对比损失走 20 步的前后。蓝和绿靠拢，灰色的几支被推开。</figcaption>
</figure>

问题和咖啡豆的余弦从 0.80 掉到 0.62，和牛奶的升到 0.99。真实训练调的是模型的参数，不是一个个向量，但用力的方向一样。

这个训练方式也说明了模型的边界在哪：**它会把什么拉近、把什么推开，全看训练时见过什么样的配对。** 你公司内部的缩写、只有这家店才在意的「牛奶和植物奶期限不同」，它没见过，就分不开。

还有一个由此而来的细节：问题和资料的写法不一样，一边是问句，一边是陈述句。所以不少模型要你说明送进去的是哪一种。Voyage 用 `input_type` 参数选 `query` 或 `document`；Qwen3-Embedding 在问题前面加一句任务说明，资料不加，模型卡里说漏掉这句大约会损失 1% 到 5% 的检索效果。

几个常用的模型（2026 年 12 月 28 日查各家官方文档和模型卡）：

| 模型 | 维度 | 最长输入（token） | 每百万 token |
| --- | --- | --- | --- |
| OpenAI text-embedding-3-small | 1536 | 8,192 | \$0.02 |
| OpenAI text-embedding-3-large | 3072 | 8,192 | \$0.13 |
| Google gemini-embedding-2 | 3072 | 8,192 | \$0.20 |
| Voyage voyage-4 | 1024 | 32,000 | \$0.06 |
| BGE-M3 | 1024 | 8,192 | 开放权重 |
| Qwen3-Embedding-8B | 4096 | 32K | 开放权重 |

维度是默认值。OpenAI、Google、Voyage 和 Qwen 的这几个都可以改成输出更短的向量，省存储，损失一点精度。有一条规矩要记住：**问题和资料必须用同一个模型（或者官方说明互相兼容的模型）。** 换了模型，坐标系就换了，旧向量要全部重算。

## 答非所问的六个原因

前面已经见到一次失败。把这本手册和它的 40 条翻来覆去地问，能找到好几种不同的失败。下面六种里，前五种都是在这本手册上真实算出来的，第六种用上一讲的曲线来说明。

### 一、像，不等于是答案

这就是植物奶排在牛奶前面那一次。余弦量的是「讲的是不是同一类事」，而用户要的是「是不是在回答这个问题」。类别相同、对象不同的两条，正是最容易排错的。后面三节专门修它。

### 二、答案被切成两半

这次不按条切。把整本手册连成一篇 1,416 字的长文，每 60 字一刀，得到 24 块。同样的问题，同样的模型：

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="按 60 字硬切，答案被切成两半；重叠 20 字后答案完整">
<text x="6.0" y="18.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">每 60 字一刀，不重叠</text><rect x="6.0" y="28.0" width="468.0" height="58.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="16.0" y="48.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--warn)">第 3 块的结尾</text><text x="464.0" y="48.0" font-size="14" text-anchor="end" style="fill:var(--warn)">余弦 0.308，排第 3</text><text x="14" y="73.0" font-size="14"><tspan style="fill:var(--muted)">……</tspan><tspan style="fill:var(--muted)">过 20 元要在交接本上写明原因。</tspan><tspan style="fill:var(--ok)" font-weight="600">牛奶：鲜奶开封后</tspan></text><rect x="6.0" y="94.0" width="468.0" height="58.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="16.0" y="114.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--warn)">第 4 块的开头</text><text x="464.0" y="114.0" font-size="14" text-anchor="end" style="fill:var(--warn)">余弦 0.890，排第 1</text><text x="14" y="139.0" font-size="14"><tspan style="fill:var(--ok)" font-weight="600">必须冷藏，48 小时内用完</tspan><tspan style="fill:var(--muted)">；未开封的按包装日期先进</tspan><tspan style="fill:var(--muted)">……</tspan></text><text x="6.0" y="182.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">每 60 字一刀，下一块往回退 20 字</text><rect x="6.0" y="192.0" width="468.0" height="58.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="16.0" y="212.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok)">第 5 块的中间</text><text x="464.0" y="212.0" font-size="14" text-anchor="end" style="fill:var(--ok)">余弦 0.840，排第 1</text><text x="14" y="237.0" font-size="14"><tspan style="fill:var(--muted)">……</tspan><tspan style="fill:var(--muted)">写明原因。</tspan><tspan style="fill:var(--ok)" font-weight="600">牛奶：鲜奶开封后必须冷藏，48 小时内用完</tspan><tspan style="fill:var(--muted)">；未开</tspan><tspan style="fill:var(--muted)">……</tspan></text>
</svg>
<figcaption>图 7　整本手册连成一篇，按 60 字硬切。绿字是答案那句。上面两块各拿到半句；重叠 20 字之后，有一块拿到了完整的一句。</figcaption>
</figure>

第三刀落在第 $60 \times 3 = 180$ 个字后面，正好切在答案中间。第 3 块末尾是「牛奶：鲜奶开封后」，没有期限；第 4 块开头是「必须冷藏，48 小时内用完」，没说是什么东西。偏偏第 4 块排第一（0.890），而且它后半段紧接着就是植物奶那一条。模型只读到这一块，会把 48 小时安到谁头上，就说不准了。

办法一是**重叠**：下一块从上一块末尾往回退几个字再开始。退多少才保险？答案长 21 个字，想一想最坏的情况：下一块正好从答案的**第 2 个字**开始。它缺了第 1 个字，不完整，只能靠前一块装下整句，所以前一块必须一直延伸到答案的最后一个字。这样两块共有的部分，就是答案的第 2 到第 21 个字，一共 $21 - 1 = 20$ 个。

写成一般的式子，答案长 $L$ 个字，重叠 $o$ 要满足：

$$
o \ \ge\ L - 1
$$

重叠 20 字之后，第 5 块拿到了完整的一句，排第一（0.840）。代价是块数从 24 变成 35，总字数从 1,416 变成 2,096，多了 48%，要多存、多算、多付钱。

办法二是**按结构切**：在句号、段落、标题处下刀，像我们一开始那样一条一块。能这么切就这么切，字数硬切是没有结构时的退路。

办法三是**给每一块补上来历**。第 4 块的毛病是丢了「牛奶」两个字。可以在存进去之前，给每块前面加一句「这段出自饮品原料一节，讲鲜奶的保存」。Anthropic 2024 年的测试里，让模型给每块写一句这样的背景，前 20 名里漏掉答案的比例从 5.7% 降到 3.7%。

<details class="pause"><summary>停一下：如果最长的答案有 81 个字，块大小是 100 字，重叠至少取多少？这时每一块真正往前推进几个字？</summary>

重叠至少 $81 - 1 = 80$ 个字。

每块 100 字，下一块往回退 80 字，所以每次只往前推进 $100 - 80 = 20$ 个字。块数大约是不重叠时的 $100 / 20 = 5$ 倍。

答案越长，靠重叠来保证完整就越贵。这时应该把块调大，或者按句子、段落来切。

</details>

### 三、k 没有正好的取法

换一个问题：「闭店要做哪些事？」手册里有 5 条和它相关：闭店 SOP、清点现金、清空豆仓、写交接本、给剩下的甜点标日期。向量检索把它们排在第 1、2、4、12、17 名：

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="「闭店要做哪些事」的检索结果排序，5 条相关分散在前 17 名">
<line x1="40.0" y1="186.0" x2="474.0" y2="186.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="34.0" y="191.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><line x1="40.0" y1="116.0" x2="474.0" y2="116.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="34.0" y="121.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0.4</text><line x1="40.0" y1="46.0" x2="474.0" y2="46.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="34.0" y="51.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0.8</text><rect x="43.0" y="48.3" width="19.4" height="137.7" rx="2" style="fill:var(--ok)"/><text x="52.7" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="68.4" y="51.5" width="19.4" height="134.5" rx="2" style="fill:var(--ok)"/><text x="78.1" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">2</text><rect x="93.8" y="110.5" width="19.4" height="75.5" rx="2" style="fill:var(--line)"/><text x="103.5" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="119.2" y="117.2" width="19.4" height="68.8" rx="2" style="fill:var(--ok)"/><text x="128.9" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">4</text><rect x="144.6" y="120.6" width="19.4" height="65.4" rx="2" style="fill:var(--line)"/><text x="154.3" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><rect x="170.0" y="127.8" width="19.4" height="58.2" rx="2" style="fill:var(--line)"/><text x="179.7" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">6</text><rect x="195.4" y="135.6" width="19.4" height="50.4" rx="2" style="fill:var(--line)"/><text x="205.1" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">7</text><rect x="220.8" y="137.4" width="19.4" height="48.6" rx="2" style="fill:var(--line)"/><text x="230.5" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">8</text><rect x="246.2" y="138.0" width="19.4" height="48.0" rx="2" style="fill:var(--line)"/><text x="255.9" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">9</text><rect x="271.6" y="138.7" width="19.4" height="47.3" rx="2" style="fill:var(--line)"/><text x="281.3" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10</text><rect x="297.0" y="146.1" width="19.4" height="39.9" rx="2" style="fill:var(--line)"/><text x="306.7" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">11</text><rect x="322.4" y="148.7" width="19.4" height="37.3" rx="2" style="fill:var(--ok)"/><text x="332.1" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">12</text><rect x="347.8" y="152.5" width="19.4" height="33.5" rx="2" style="fill:var(--line)"/><text x="357.5" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">13</text><rect x="373.2" y="159.3" width="19.4" height="26.7" rx="2" style="fill:var(--line)"/><text x="382.9" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">14</text><rect x="398.6" y="159.8" width="19.4" height="26.2" rx="2" style="fill:var(--line)"/><text x="408.3" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">15</text><rect x="424.0" y="162.3" width="19.4" height="23.7" rx="2" style="fill:var(--line)"/><text x="433.7" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">16</text><rect x="449.4" y="164.2" width="19.4" height="21.8" rx="2" style="fill:var(--ok)"/><text x="459.1" y="204.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">17</text><line x1="116.2" y1="26.0" x2="116.2" y2="186.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:6 5;fill:none"/><text x="116.2" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">k</tspan> = 3</text><line x1="344.8" y1="26.0" x2="344.8" y2="186.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:6 5;fill:none"/><text x="344.8" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">k</tspan> = 12</text>
</svg>
<figcaption>图 8　「闭店要做哪些事」的前 17 名，横轴是名次，纵轴是余弦相似度。绿色是 5 条真正相关的。看两条橙色虚线：往右挪能多盖住绿色，也多盖住灰色。</figcaption>
</figure>

衡量取得好不好，看两个数。**召回率**：相关的条目里取到了几成。**噪声**：取到的无关条目有几条。

| $k$ | 召回率 | 噪声（条） |
| --- | --- | --- |
| 3 | 2 / 5 = 40% | 1 |
| 5 | 3 / 5 = 60% | 2 |
| 12 | 4 / 5 = 80% | 8 |
| 17 | 5 / 5 = 100% | 12 |

$k$ 小了漏，$k$ 大了塞进一堆无关的。没有一个 $k$ 对所有问题都合适。

能不能改成按分数划线，比如「余弦低于 0.5 的不要」？也不行。问一个手册里**根本没有答案**的问题：「停车场在哪里？」第一名是第 28 条「灭火器在吧台后方……」，余弦 0.842。原因是「停车场」三个字模型没见过，它只认得「在哪里」，而训练语料里「在哪里」只出现在一句关于灭火器的话里。而「差评怎么处理」的正确答案，余弦只有 0.575。错的比对的分还高，划在哪都不对。

所以检索**总会**交出 $k$ 条，不管有没有答案。它没有「找不到」这个输出。这就是系统提示里那句「资料里没有答案，就直说没有」的用处。

### 四、没见过的词

问「SOP」。第 3 条的标题就是「闭店 SOP」，可是向量检索一条都没搜到。原因是训练用的 84 句话里从没出现过 `sop`，它没有对应的数，加起来是 24 个 0。向量全为 0，就没有方向，也就没有夹角可算。

真实的模型不会给出全 0：它把生词拆成更小的 token，总能算出点什么。但这个词在你公司里是什么意思，它没学过，算出来的方向不一定对。这种错更隐蔽：看着有分数，名次却靠不住。产品型号、错误码、人名、内部代号，都是这一类。

### 五、被问法带偏

问「刷卡刷不了怎么办？」正确的是第 18 条：「POS 机刷卡失败时先检查网络……」。向量检索把它排在第 2（0.522），第 1 名是第 29 条「发现火情先切断电源，拨打 119……」（0.732）。

怎么会扯到火灾？看训练语料：「怎么办」只出现在两句话里，一句是「机器坏了怎么办」，一句是「着火了怎么办」。于是「怎么办」这个问法本身，就带上了报修和火灾的方向。这个问题切出来的词里，模型认得的有 6 个，其中「了怎」「怎么」「么办」三个都来自问法，真正要紧的「刷卡」只占一个，被盖过去了。

资料里不会写「怎么办」，资料是陈述句。既然如此，可以先让模型**编一段像答案的话**，拿这段话去搜，不管它编得对不对。比如编成「刷卡失败时先检查网络，再重启收银机」：

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="用问题检索与用假想答案检索的前三名对比">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">拿问题去搜：「刷卡刷不了怎么办」</text><text x="8.0" y="48.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 29 条 消防</text><rect x="150.0" y="32.0" width="175.6" height="21.0" rx="3" style="fill:var(--line)"/><text x="333.6" y="48.0" font-size="14" text-anchor="start" style="fill:var(--muted)">0.732</text><text x="8.0" y="78.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">第 18 条 收银</text><rect x="150.0" y="62.0" width="125.4" height="21.0" rx="3" style="fill:var(--ok)"/><text x="283.4" y="78.0" font-size="14" text-anchor="start" style="fill:var(--ok)">0.522</text><text x="8.0" y="108.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 31 条 Wi-Fi</text><rect x="150.0" y="92.0" width="110.8" height="21.0" rx="3" style="fill:var(--line)"/><text x="268.8" y="108.0" font-size="14" text-anchor="start" style="fill:var(--muted)">0.462</text><text x="8.0" y="148.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">拿假想的答案去搜：「刷卡失败时先检查网络……」</text><text x="8.0" y="176.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">第 18 条 收银</text><rect x="150.0" y="160.0" width="206.9" height="21.0" rx="3" style="fill:var(--ok)"/><text x="364.9" y="176.0" font-size="14" text-anchor="start" style="fill:var(--ok)">0.862</text><text x="8.0" y="206.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 31 条 Wi-Fi</text><rect x="150.0" y="190.0" width="177.8" height="21.0" rx="3" style="fill:var(--line)"/><text x="335.8" y="206.0" font-size="14" text-anchor="start" style="fill:var(--muted)">0.741</text><text x="8.0" y="236.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 条 开店</text><rect x="150.0" y="220.0" width="145.0" height="21.0" rx="3" style="fill:var(--line)"/><text x="303.0" y="236.0" font-size="14" text-anchor="start" style="fill:var(--muted)">0.604</text>
</svg>
<figcaption>图 9　同一件事，两种写法去搜的前 3 名。绿色是正确的条目：拿问题搜排第 2，换成像答案的一句话去搜排第 1。</figcaption>
</figure>

正确的条目升到第 1（0.862），火灾那条掉到第 16。这个办法叫 **HyDE**（假想文档）。编出来的内容可以有错，因为它只用来找资料，不给用户看；写法像陈述句、用词像资料，就够了。

### 六、找到了，模型没看进去

取了 10 条，答案也在里面，还是可能答错。上一讲讲过 Lost in the Middle：论文里的 GPT-3.5-Turbo，答案放在两头时用得最好，埋在中间时最差。

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="答案在 10 条资料里的位置与示意命中率">
<line x1="52.0" y1="171.1" x2="466.0" y2="171.1" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="176.1" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="52.0" y1="121.4" x2="466.0" y2="121.4" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="126.4" font-size="13" text-anchor="end" style="fill:var(--muted)">60%</text><line x1="52.0" y1="71.7" x2="466.0" y2="71.7" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="76.7" font-size="13" text-anchor="end" style="fill:var(--muted)">70%</text><line x1="52.0" y1="22.0" x2="466.0" y2="22.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="27.0" font-size="13" text-anchor="end" style="fill:var(--muted)">80%</text><line x1="52.0" y1="140.8" x2="466.0" y2="140.8" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:5 4;fill:none"/><polyline points="52.0,42.9 56.1,51.5 60.3,59.4 64.4,66.7 68.6,73.5 72.7,79.8 76.8,85.6 81.0,91.0 85.1,96.0 89.3,100.6 93.4,104.9 97.5,108.8 101.7,112.5 105.8,115.9 110.0,119.0 114.1,121.9 118.2,124.5 122.4,127.0 126.5,129.3 130.7,131.4 134.8,133.3 138.9,135.1 143.1,136.8 147.2,138.3 151.4,139.7 155.5,141.0 159.6,142.2 163.8,143.3 167.9,144.3 172.1,145.2 176.2,146.0 180.3,146.8 184.5,147.5 188.6,148.2 192.8,148.7 196.9,149.3 201.0,149.7 205.2,150.2 209.3,150.5 213.5,150.9 217.6,151.2 221.7,151.4 225.9,151.7 230.0,151.8 234.2,152.0 238.3,152.1 242.4,152.2 246.6,152.3 250.7,152.3 254.9,152.3 259.0,152.3 263.1,152.3 267.3,152.2 271.4,152.1 275.6,152.0 279.7,151.9 283.8,151.7 288.0,151.5 292.1,151.3 296.3,151.0 300.4,150.8 304.5,150.5 308.7,150.2 312.8,149.8 317.0,149.5 321.1,149.1 325.2,148.7 329.4,148.2 333.5,147.7 337.7,147.2 341.8,146.7 345.9,146.1 350.1,145.5 354.2,144.9 358.4,144.2 362.5,143.5 366.6,142.7 370.8,141.9 374.9,141.0 379.1,140.2 383.2,139.2 387.3,138.2 391.5,137.2 395.6,136.1 399.8,134.9 403.9,133.7 408.0,132.4 412.2,131.0 416.3,129.6 420.5,128.1 424.6,126.5 428.7,124.9 432.9,123.1 437.0,121.3 441.2,119.4 445.3,117.3 449.4,115.2 453.6,113.0 457.7,110.6 461.9,108.1 466.0,105.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><circle cx="52.0" cy="42.9" r="6" style="fill:var(--ok)"/><circle cx="98.0" cy="109.2" r="3.5" style="fill:var(--warn)"/><circle cx="144.0" cy="137.1" r="3.5" style="fill:var(--warn)"/><circle cx="190.0" cy="148.4" r="3.5" style="fill:var(--warn)"/><circle cx="236.0" cy="152.1" r="6" style="fill:var(--ok)"/><circle cx="282.0" cy="151.8" r="3.5" style="fill:var(--warn)"/><circle cx="328.0" cy="148.4" r="3.5" style="fill:var(--warn)"/><circle cx="374.0" cy="141.2" r="3.5" style="fill:var(--warn)"/><circle cx="420.0" cy="128.3" r="3.5" style="fill:var(--warn)"/><circle cx="466.0" cy="105.5" r="6" style="fill:var(--ok)"/><text x="64.0" y="48.9" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">排第 1：75.8%</text><text x="236.0" y="189.1" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">排第 5：53.8%</text><text x="460.0" y="91.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">排第 10：63.2%</text><text x="259.0" y="135.8" font-size="14" text-anchor="middle" style="fill:var(--muted)">不给任何资料：56.1%</text><text x="52.0" y="218.0" font-size="13" text-anchor="start" style="fill:var(--muted)">上下文开头</text><text x="466.0" y="218.0" font-size="13" text-anchor="end" style="fill:var(--muted)">上下文末尾</text>
</svg>
<figcaption>图 10　上一讲那条示意曲线（拟合 GPT-3.5-Turbo 在 20 篇文档上的五个实测点），换成 10 条资料来看。绿点是答案排第 1、第 5、第 10 时的命中率。</figcaption>
</figure>

答案排第 1 时示意命中率 75.8%，排第 10（最末尾）时 63.2%，排第 5 时只有 53.8%，比什么资料都不给还低。上一讲也说过，这是 2023 年的模型，位置的影响有多大，要看模型和任务，得自己测。不过有两件事几乎不花钱，可以当作保险：无关的少放几条，最相关的放在开头或末尾。

（还有一类问题不在这六种里：答案要把很多行加起来才有，比如「一共卖了多少」。检索只交回前 $k$ 条，天生算不了，见《用大白话查数据库》那一讲。）

六种原因里，二、五、六已经各有对策。三没有一劳永逸的解法，靠系统提示那句话兜底；另外排得越准，$k$ 就可以取得越小。剩下的一和四，病根是同一个：向量只看「像不像」，不认「是不是这个词」。下面补上认词的那一半。

## 修法一：关键词检索，一个词一个词地算分

**BM25** 是搜索引擎用了几十年的打分办法。它不懂意思，只做一件事：看问题里的词在资料里有没有**原样出现**。切词的办法和前面一样。每个词算一份分，加起来就是这条资料的总分。

一个词的得分由三个想法组成。用「牛奶开封后能放多久」给第 5 条打分，拿「开封」这个词算到底。

### 想法一：越稀罕的词，分越高

40 条手册里，如果一个词条条都有，那它说明不了什么；只有一两条有，就很能说明问题。用 $N$ 表示一共几条，$n$ 表示其中几条有这个词。稀罕程度叫 IDF（inverse document frequency，逆文档频率）：

$$
\mathrm{IDF} = \ln\!\left(1 + \frac{N - n + 0.5}{n + 0.5}\right)
$$

分数线上面大约是「没有这个词的条数」，下面大约是「有这个词的条数」。两个 0.5 让分数线上下都不会是 0，哪怕一条都没有，或者条条都有。最前面的 1 保证取对数之后不会是负数。$n$ 越小，这个比越大，IDF 越高。

「开封」出现在第 5、6、9 三条里，$N = 40$，$n = 3$：

$$
\begin{aligned}
\mathrm{IDF} &= \ln\!\left(1 + \frac{40 - 3 + 0.5}{3 + 0.5}\right) \\
&= \ln(1 + 10.714) \\
&= \ln 11.714 \approx 2.461
\end{aligned}
$$

「牛奶」只出现在第 5 条，$n = 1$：

$$
\begin{aligned}
\mathrm{IDF} &= \ln\!\left(1 + \frac{40 - 1 + 0.5}{1 + 0.5}\right) \\
&= \ln 27.333 \approx 3.308
\end{aligned}
$$

更稀罕，所以更高。

### 想法二：出现多次要加分，但越加越少

一个词出现 2 次，比出现 1 次更切题；但出现 20 次，不会比出现 10 次切题一倍。用 $f$ 表示这个词在这条里出现几次，IDF 要乘上这个倍数：

$$
\frac{f\,(k_1 + 1)}{f + K}
$$

$k_1$ 是一个调节用的常数，我们取 1.5（常用范围是 1.2 到 2）。$K$ 马上就讲，先把它当成 1.5 左右的一个数。$f$ 很大时，分母里的 $K$ 可以忽略，倍数接近 $k_1 + 1 = 2.5$，封顶了。

### 想法三：长的资料要打折

一条资料写得越长，碰巧出现某个词的机会就越大，所以要扣一点。$L$ 是这一条有几个词，$\bar{L}$ 是平均每条有几个词：

$$
K = k_1 \left(1 - b + b\,\frac{L}{\bar{L}}\right)
$$

$b$ 管打折的力度，取 0.75。$b = 0$ 时括号里等于 1，不管长短；$b = 1$ 时完全按长度的比例来。第 5 条有 26 个词，平均是 24.425 个：

$$
\begin{aligned}
K &= 1.5 \times \left(0.25 + 0.75 \times \frac{26}{24.425}\right) \\
&= 1.5 \times (0.25 + 0.75 \times 1.0645) \\
&= 1.5 \times 1.0484 \approx 1.573
\end{aligned}
$$

比平均略长一点，$K$ 就比 1.5 略大一点，分母变大，得分略低。

### 合起来

「开封」在第 5 条里出现了 2 次（「鲜奶**开封**后」「未**开封**的」），$f = 2$：

$$
\begin{aligned}
\text{倍数} &= \frac{2 \times (1.5 + 1)}{2 + 1.573} \\[6pt]
&= \frac{5}{3.573} \approx 1.400 \\[6pt]
\text{得分} &= 2.461 \times 1.400 \approx 3.444
\end{aligned}
$$

（同样，得分是用舍入之前的数相乘的。）

「牛奶」出现 1 次，$f = 1$：

$$
\begin{aligned}
\text{倍数} &= \frac{1 \times 2.5}{1 + 1.573} = \frac{2.5}{2.573} \approx 0.972 \\[6pt]
\text{得分} &= 3.308 \times 0.972 \approx 3.215
\end{aligned}
$$

「奶开」（鲜**奶开**封）和「封后」（开**封后**）也各出现 1 次，同样算出 2.718 和 2.391。问题里另外 4 个词，「后能」「能放」「放多」「多久」，手册里一条都没有，得 0 分。第 5 条的总分：

$$
\begin{aligned}
&3.444 + 3.215 + 2.718 + 2.391 \\
&\approx 11.769
\end{aligned}
$$

给每一条都这样算。40 条里只有 3 条有分：

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="三条资料的 BM25 得分按词拆开">
<text x="8.0" y="58.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">牛奶</text><rect x="84.0" y="34.0" width="87.1" height="34.0" rx="3" style="fill:var(--ok)"/><text x="127.5" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">牛奶</text><text x="127.5" y="56" font-size="14" text-anchor="middle" style="fill:var(--paper)">3.215</text><rect x="173.1" y="34.0" width="73.3" height="34.0" rx="3" style="fill:var(--line)"/><text x="209.7" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">奶开</text><text x="209.7" y="56" font-size="14" text-anchor="middle" style="fill:var(--fg)">2.718</text><rect x="248.4" y="34.0" width="93.4" height="34.0" rx="3" style="fill:var(--line)"/><text x="295.1" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">开封</text><text x="295.1" y="56" font-size="14" text-anchor="middle" style="fill:var(--fg)">3.444</text><rect x="343.8" y="34.0" width="64.2" height="34.0" rx="3" style="fill:var(--line)"/><text x="375.9" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">封后</text><text x="375.9" y="56" font-size="14" text-anchor="middle" style="fill:var(--fg)">2.391</text><text x="416.0" y="57.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">11.769</text><text x="8.0" y="120.0" font-size="15" text-anchor="start" style="fill:var(--fg)">植物奶</text><rect x="84.0" y="96.0" width="77.6" height="34.0" rx="3" style="fill:var(--line)"/><text x="122.8" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">奶开</text><text x="122.8" y="118" font-size="14" text-anchor="middle" style="fill:var(--fg)">2.873</text><rect x="163.6" y="96.0" width="68.0" height="34.0" rx="3" style="fill:var(--line)"/><text x="197.6" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">开封</text><text x="197.6" y="118" font-size="14" text-anchor="middle" style="fill:var(--fg)">2.527</text><rect x="233.6" y="96.0" width="68.0" height="34.0" rx="3" style="fill:var(--line)"/><text x="267.6" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">封后</text><text x="267.6" y="118" font-size="14" text-anchor="middle" style="fill:var(--fg)">2.527</text><text x="309.6" y="119.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">7.927</text><text x="8.0" y="182.0" font-size="15" text-anchor="start" style="fill:var(--fg)">咖啡豆</text><rect x="84.0" y="158.0" width="70.8" height="34.0" rx="3" style="fill:var(--line)"/><text x="119.4" y="152.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">开封</text><text x="119.4" y="180" font-size="14" text-anchor="middle" style="fill:var(--fg)">2.627</text><rect x="156.8" y="158.0" width="70.8" height="34.0" rx="3" style="fill:var(--line)"/><text x="192.1" y="152.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">封后</text><text x="192.1" y="180" font-size="14" text-anchor="middle" style="fill:var(--fg)">2.627</text><text x="235.5" y="181.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">5.253</text>
</svg>
<figcaption>图 11　三条资料的 BM25 总分，按词拆开。看绿色那一块：「牛奶」这个词只有第 5 条里有，差距就是它拉开的。</figcaption>
</figure>

牛奶 11.769，植物奶 7.927，咖啡豆 5.253。这次牛奶排第一，而且差距拉开了：植物奶那条写的是「燕麦奶和豆奶」，没有「牛奶」这个词，这一份就是 0。

「SOP」也解决了：第 3 条里原样写着，一搜就到。

但关键词检索的毛病正好反过来。问「着火了怎么办」，手册里写的是「发现火情」，没有一个共同的词，40 条全是 0 分，一条也搜不到。而向量检索把正确的那条排在第 1。

| 问题 | 关键词 | 向量 |
| --- | --- | --- |
| 牛奶开封后能放多久 | 第 1 | 第 2 |
| SOP | 第 1 | 没搜到 |
| 着火了怎么办 | 没搜到 | 第 1 |

两边各补对方的短处，那就两边都用。

## 修法二：两份名次合成一份

怎么合？直接把两个分数相加不行：BM25 的分是 11.769 这样的数，没有固定的上限；余弦最大才 1。加起来几乎等于只听 BM25 的。

**RRF**（Reciprocal Rank Fusion，倒数排名融合）干脆不看分数，只看名次。一条资料在某份排名里排第 $r$ 名，就得

$$
\frac{1}{60 + r}
$$

两份的得分加起来，再排一次。60 是 2009 年那篇论文在预实验里定下来的常数，后来大家就沿用了。它的作用是让第 1 名和第 2 名的差别不要太大：$1/61$ 和 $1/62$ 只差一点点。所以**两份排名里都靠前**，比只在一份里拿第 1 更划算。

<figure class="fig">
<svg viewBox="0 0 480 182" role="img" aria-label="两份名次用 RRF 合并">
<text x="54.0" y="24.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">关键词名次</text><text x="190.0" y="24.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">向量名次</text><text x="362.0" y="24.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">两份得分相加</text><line x1="102.0" y1="62.0" x2="142.0" y2="108.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><rect x="8.0" y="45.0" width="92.0" height="34.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="54.0" y="67.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">1　牛奶</text><rect x="144.0" y="91.0" width="92.0" height="34.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="190.0" y="113.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">2　牛奶</text><line x1="102.0" y1="108.0" x2="142.0" y2="62.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><rect x="8.0" y="91.0" width="92.0" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="54.0" y="113.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2　植物奶</text><rect x="144.0" y="45.0" width="92.0" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="190.0" y="67.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">1　植物奶</text><line x1="102.0" y1="154.0" x2="142.0" y2="154.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><rect x="8.0" y="137.0" width="92.0" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="54.0" y="159.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3　咖啡豆</text><rect x="144.0" y="137.0" width="92.0" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="190.0" y="159.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3　咖啡豆</text><text x="258.0" y="67.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">牛奶</text><text x="318.0" y="67.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">1/61 + 1/62 = 0.0325</text><text x="258.0" y="113.0" font-size="15" text-anchor="start" style="fill:var(--fg)">植物奶</text><text x="318.0" y="113.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1/62 + 1/61 = 0.0325</text><text x="258.0" y="159.0" font-size="15" text-anchor="start" style="fill:var(--fg)">咖啡豆</text><text x="318.0" y="159.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1/63 + 1/63 = 0.0317</text>
</svg>
<figcaption>图 12　左边两列是两份名次，连线两头是同一条资料；右边是合并后的得分。牛奶和植物奶的两个名次正好互换，得分一样。</figcaption>
</figure>

牛奶在关键词里排第 1，在向量里排第 2：

$$
\frac{1}{61} + \frac{1}{62} \approx 0.0164 + 0.0161 = 0.0325
$$

植物奶正好反过来，第 2 和第 1，得分也是 0.0325，**并列**。咖啡豆两边都是第 3：$2/63 \approx 0.0317$。

并列不是巧合：RRF 丢掉了分数，只剩名次，而它俩的名次正好互换。BM25 明明知道牛奶领先了将近 4 分，这个信息在合并时没了。所以这一步的用处是把两条都稳稳送进前几名，至于谁先谁后，留给下一步。

换一个问题看它起作用的样子。「差评怎么处理」：

- 正确的第 25 条「平台差评要在 24 小时内回复」：关键词第 1，向量第 2，得 0.0325。
- 第 22 条「顾客投诉先道歉」：向量第 1，关键词没搜到，只得 $1/61 \approx 0.0164$。

向量那边排错的，被关键词拉了回来。

「闭店要做哪些事」也好了。那 5 条相关的，向量排在第 1、2、4、12、17；可是它们都写着「闭店」两个字，关键词把它们排在了前 5 名。合并之后，它们正好是第 1 到第 5，$k = 5$ 就全拿到，一条噪声都没有。

RRF 也会帮倒忙。「机器坏了找谁修」：正确的第 38 条「设备出故障……」只有向量搜到，排第 1，得 0.0164；第 18 条「POS 机刷卡失败时……再重启**机器**」关键词排第 1、向量排第 3，得 $1/61 + 1/63 \approx 0.0323$，反而排到了前面。

<details class="pause"><summary>停一下：「着火了怎么办」在关键词那边一条都没搜到。合并之后，排名会变成什么样？</summary>

关键词那份是空的，每条资料都只有向量这一份得分：第 1 名 $1/61$，第 2 名 $1/62$，依次往下。

名次越靠后得分越低，所以合并后的顺序和向量检索原来的顺序完全一样，正确的那条仍是第 1。一边交白卷，不会拖累另一边。

</details>

## 修法三：rerank，把候选再读一遍

到这里，牛奶和植物奶还并列着。要分出高下，得有人把问题和这两条**放在一起读**。

embedding 做不到这一点。看它是怎么算的：资料的向量在离线时就算好了，那时还不知道会被问什么。一条资料的所有内容都压在一个向量里，「讲的是燕麦奶、不是牛奶」这种细节，压缩时很容易丢掉。

**reranker**（重排模型）换了一种读法：

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="embedding 模型分开读问题和资料，reranker 把两者拼在一起读">
<text x="118.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">embedding：分开读</text><text x="362.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">reranker：一起读</text><rect x="10.0" y="36.0" width="100.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="60.0" y="57.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">问题</text><rect x="126.0" y="36.0" width="100.0" height="32.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="176.0" y="57.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">一条资料</text><rect x="10.0" y="94.0" width="100.0" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="60.0" y="115.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="126.0" y="94.0" width="100.0" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="176.0" y="115.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="10.0" y="152.0" width="100.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="60.0" y="173.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">一个向量</text><rect x="126.0" y="152.0" width="100.0" height="32.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="176.0" y="173.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">一个向量</text><line x1="60.0" y1="69.0" x2="60.0" y2="84.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M60.0 92.0 L55.9 82.9 L64.1 82.9 z" style="fill:var(--muted)"/><line x1="60.0" y1="127.0" x2="60.0" y2="142.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M60.0 150.0 L55.9 140.9 L64.1 140.9 z" style="fill:var(--muted)"/><line x1="176.0" y1="69.0" x2="176.0" y2="84.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M176.0 92.0 L171.9 82.9 L180.1 82.9 z" style="fill:var(--muted)"/><line x1="176.0" y1="127.0" x2="176.0" y2="142.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M176.0 150.0 L171.9 140.9 L180.1 140.9 z" style="fill:var(--muted)"/><line x1="60.0" y1="185.0" x2="97.3" y2="209.6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M104.0 214.0 L94.1 212.4 L98.6 205.6 z" style="fill:var(--muted)"/><line x1="176.0" y1="185.0" x2="138.7" y2="209.6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M132.0 214.0 L137.4 205.6 L141.9 212.4 z" style="fill:var(--muted)"/><text x="118.0" y="232.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">夹角的余弦</text><rect x="262.0" y="36.0" width="90.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="307.0" y="57.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">问题</text><rect x="358.0" y="36.0" width="108.0" height="32.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="412.0" y="57.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">一条资料</text><rect x="262.0" y="94.0" width="204.0" height="90.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="364.0" y="144.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"></text><text x="364.0" y="134.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">模型</text><text x="364.0" y="156.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">两边的 token 互相看</text><line x1="307.0" y1="69.0" x2="307.0" y2="84.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M307.0 92.0 L302.9 82.9 L311.1 82.9 z" style="fill:var(--muted)"/><line x1="412.0" y1="69.0" x2="412.0" y2="84.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M412.0 92.0 L407.9 82.9 L416.1 82.9 z" style="fill:var(--muted)"/><line x1="364.0" y1="185.0" x2="364.0" y2="206.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M364.0 214.0 L359.9 204.9 L368.1 204.9 z" style="fill:var(--muted)"/><text x="364.0" y="232.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">一个分数</text>
</svg>
<figcaption>图 13　左：资料的向量可以提前算好，但算的时候不知道会被问什么。右：问题和资料一起进模型，看得更细，但每一条都要现读一遍。</figcaption>
</figure>

它把问题和一条资料拼成一段文字，一起送进 Transformer，注意力让问题里的「牛奶」直接去看资料里的「燕麦奶」，最后输出一个分数。这种结构叫 cross-encoder（交叉编码器）。

读得细，代价是没法提前算。每来一个问题，每条资料都要和它拼起来现读一遍：40 条就是 40 遍，100 万条就是 100 万遍。所以它只用来排**少数候选**，做法分两个阶段：

1. **粗召回**：用便宜的方法（向量，或者混合检索）从全部资料里取 20 到 100 条。目标是别漏。
2. **精排**：用 reranker 给这几十条逐一打分，留下前几条。目标是排对。

实验页里没有放一个真的 reranker，用一条简单的规则代替，看的是它在流程里的作用。这条规则直接对照问题和资料，把四项加起来：

- 原来的余弦；
- 2 × 词重合：压缩成 24 个数之前，两边的词按权重相乘再相加；
- 0.5 × 覆盖率：问题里的词有几成出现在这条里（少见的词占的份量大，出现在标题里的按 1.5 倍算）；
- 问题在问数量（多久、多少），资料里正好有数字，加 0.15。

| | 余弦 | 词重合 | 覆盖率 | 数字 | 总分 |
| --- | --- | --- | --- | --- | --- |
| 牛奶 | 0.901 | 0.366 | 0.488 | 0.15 | 2.027 |
| 植物奶 | 0.922 | 0.299 | 0.334 | 0.15 | 1.837 |
| 咖啡豆 | 0.604 | 0.176 | 0.218 | 0.15 | 1.216 |

牛奶那一行：$0.901 + 2 \times 0.366 + 0.5 \times 0.488 + 0.15 = 2.027$。植物奶同样算是 1.837。余弦上落后的 0.02，被另外两项追了回来，牛奶排到第一。

现在就算 $k = 1$，模型拿到的也是第 5 条。对这个问题，检索这一环不再出错了。

<details class="pause"><summary>停一下：先用向量取 20 条，再 rerank。这样能救回「SOP」那个问题吗？</summary>

救不回来。「SOP」的向量全是 0，第一阶段一条也没取到，候选是空的，reranker 没有东西可排。

精排只能在候选里换顺序，不能把漏掉的变出来。所以第一阶段要用混合检索：关键词把第 3 条捞进候选，精排才有机会把它排到前面。

</details>

## 五种做法放在一起

实验页准备了 16 个问题，每个都人工标好了哪几条相关。看相关条目能不能排到第 1，能不能进前 5：

| 做法 | 排第 1 | 进前 5 |
| --- | --- | --- |
| 关键词（BM25） | 12 / 16 | 13 / 16 |
| 向量 | 9 / 16 | 14 / 16 |
| 混合（RRF） | 13 / 16 | 16 / 16 |
| 向量 + rerank | 12 / 16 | 14 / 16 |
| 混合 + rerank | 14 / 16 | 16 / 16 |

混合那一行的 13 里有 1 个是并列第一，就是牛奶这个问题：两条同分，程序把编号小的排在前面，碰巧对了。另外，只有 16 个问题、一个很小的模型，这张表只说明各种做法怎么互相补位，不能当作它们的真实水平。

真实规模的数字可以看 Anthropic 2024 年的那次测试（几个不同领域的知识库，看前 20 名里漏掉答案的比例，越低越好）：

| 做法 | 漏掉的比例 |
| --- | --- |
| 只用向量 | 5.7% |
| 每块补上背景 | 3.7% |
| 再加上关键词检索 | 2.9% |
| 再加上 rerank | 1.9% |

方向和我们那张小表的「排第 1」一列一样：向量 9，加上关键词 13，再加 rerank 14，每加一道都好一点。

## 资料有一百万块时

手册只有 40 条，每次把 40 个余弦全算一遍就行。换成 100 万块、每块 1024 个数，推算一下：

- **存多少。** 每个数用 4 B 的浮点数存：$10^6 \times 1024 \times 4\ \text{B} \approx 4.1\ \text{GB}$。
- **算多少。** 每问一次，要做 $10^6 \times 1024 \approx 10^9$ 次乘加。十亿次，单台机器做得到，但问的人一多就吃力了。
- **花多少。** 假设每块 300 个 token，全部向量化要处理 $3 \times 10^8$ 个 token。按表里最便宜的单价（每百万 token 收 0.02 美元），一共 6 美元，而且只付一次。贵的不是这一步。

所以大的向量库不会逐个比，而是建一个**近似最近邻索引**。很常用的一种叫 HNSW：把向量连成一张多层的图，每个向量连着它附近的几个邻居，查询时从最稀疏的一层出发，一步步跳向更近的邻居。它不保证找到的一定是最近的那几个，偶尔会漏，换来的是每次只比很少一部分。数据库替你做好了这些，用的时候要知道的是：结果是近似的，这是又一个可能漏掉答案的地方。

## 答错了，从哪查起

RAG 答错时，先别改提示词。顺着流水线从前往后问四个问题，停在第一个「否」：

| 问什么 | 如果是「否」 | 改哪里 |
| --- | --- | --- |
| 资料里真的有答案吗？ | 模型不该答出来 | 补资料；允许它说「没有」 |
| 有没有一块完整地装着答案？ | 切坏了 | 按结构切、加重叠、补背景 |
| 这一块在取回的前 $k$ 条里吗？ | 没召回，或者排低了 | 混合检索、HyDE；rerank |
| 模型照着它答了吗？ | 没看进去 | 少放几条，把它挪到开头或末尾 |

拿 $k = 1$ 那次失败来查：手册里有答案（是）；第 5 条完整（是）；第 5 条在前 1 条里吗？否。毛病在排序，改模型、改提示词都没有用。

要做到这样查，得把每一次检索取回了哪几条记下来。怎么记、怎么批量地判对错，是 Trace 与 Eval 那一讲的事。

## 把检索做成一个工具

到现在为止，都是程序**每次先检索**，再把结果塞给模型。用户说一句「谢谢」，它也去搜一遍手册。

另一种接法是把检索包成一个工具，让模型自己决定要不要查、拿什么话去查。写法和工具调用那一讲的 `get_weather` 一样，三样东西，名字、说明、参数：

```json
{
  "name": "search_manual",
  "description": "在《青竹咖啡馆员工手册》里检索，返回最相关的几条原文和编号。店内规定类的问题先查它。query 写成一句像手册原文的陈述句。",
  "input_schema": {
    "type": "object",
    "properties": { "query": { "type": "string", "description": "检索用的一句话，例如 鲜奶开封后冷藏保存，几天内用完" } },
    "required": ["query"]
  }
}
```

模型写出 `{"query": "鲜奶开封后冷藏保存，几天内用完"}`，程序执行前面讲的整套检索，把几条原文放进 `tool_result` 送回去。好处有两个：不需要查的时候不查；查回来不对，模型可以换个说法再查一次，这就是 Agent Loop 那一讲的循环。代价是多几次模型调用，而且模型可能该查的时候没查。

`description` 里那句「写成像手册原文的陈述句」，用的就是 HyDE 的道理。拿上面这句话去搜手册，第 5 条在关键词和向量两份排名里都是第 1（余弦 0.965，植物奶 0.964，领先得很少），合并之后也不再并列。

## 实验里讲了什么

0. **向量的相近**：24 维真实模型里，9 句话聚成三簇，拖动问题的箭头或换一句话，看排序怎么变；切到 2 维手算版，就是文章里手算的那组数。
1. **切块**：拖块大小和重叠，看答案有没有被切断；第四个问题就是图 7 那次失败。
2. **top-k 与召回**：拖 $k$ 看召回率和噪声；选「停车场在哪里」，看没有答案时检索照样交出 $k$ 条。
3. **关键词、向量、混合**：同一个问题三种排名并排，混合那一列写着每条的 RRF 算式。
4. **检索到了，模型用上了吗**：把答案拖到第几位，看示意命中率。
5. **rerank**：向量取 20 条，精排留 5 条，每条的四项分数都写在下面。
6. **BM25 逐词算分**：选问题和条目，看每个词的 IDF、倍数和得分，拖 $k_1$ 和 $b$。
7. **拼出来的请求**：选检索方法和 $k$，看模型真正读到的那段文字，以及它有多少 token。

## 和前后两讲的关系

上一讲讲上下文窗口，把记忆分成三层，最外面一层是「量太大、放不进窗口、按需要取回来」的外部知识。这一讲就是「取」的做法，上一讲的 Lost in the Middle 解释了取回来的东西为什么还要排好位置。

余弦相似度来自数学那一讲；对比学习用的 softmax 和负对数损失，和预训练那一讲是同一套。

最后一节把检索包成了一个工具。如果每个应用都要给自己的知识库、日历、代码仓库各写一遍这样的对接，就会重复做很多事。后面的 MCP 那一讲，讲的就是给这类工具定一个统一的插口。

这一讲的资料是别人写好的手册，每一条都成立。下一讲《Agent 的长期记忆》换成关于用户的笔记：它会过时、会互相矛盾，也会记错，光靠「像不像」就不够了。再往后还要到代码仓库、互联网和数据库里去找，每换一个地方，找的办法都要跟着变。

## 延伸阅读

- Patrick Lewis et al., *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* (2020)，RAG 这个名字的出处
- Vladimir Karpukhin et al., *Dense Passage Retrieval for Open-Domain Question Answering* (2020)，用同一批里别人的答案当反例来训练检索模型
- Tianyu Gao et al., *SimCSE: Simple Contrastive Learning of Sentence Embeddings* (2021)，对比学习的损失与温度
- Stephen Robertson, Hugo Zaragoza, *The Probabilistic Relevance Framework: BM25 and Beyond* (2009)，BM25 的来历与 $k_1$、$b$ 的常用范围
- Gordon V. Cormack et al., *Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods* (2009)，RRF 与常数 60
- Luyu Gao et al., *Precise Zero-Shot Dense Retrieval without Relevance Labels* (2022)，HyDE
- Nelson F. Liu et al., *Lost in the Middle: How Language Models Use Long Contexts* (2023)，图 10 的实测点来自其表 6
- Yu. A. Malkov, D. A. Yashunin, *Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs* (2016)，HNSW
- Anthropic, *Introducing Contextual Retrieval* (2024)，给每块补背景的做法与文中引用的失败率
- OpenAI、Google、Voyage AI 的官方文档与价格页，BGE-M3 与 Qwen3-Embedding 的模型卡（表中数据的来源）
