---
title: "线性注意力与混合架构：不留每个词的底稿，只改一个固定大小的本子"
description: "三条消息：会议在 3 楼、坐 2 号桌、会议改到 5 楼。用一个 2 × 2 的小本子把它们记下来，从头手算：怎么写、怎么读，旧值为什么擦不掉，先减再写怎么补救，又会碰坏什么。最后看 Qwen3.5、Kimi K3 这些模型为什么每三层本子还要配一层全看。"
pubDate: 2026-12-28
tags: ["线性注意力", "混合架构", "Gated DeltaNet", "长上下文"]
lab: /labs/linear-attention-hybrid/
series: ai-mastery
order: 11.5
---

<!-- 本文由 labs-src/linear-attention-hybrid/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

标准的注意力给前面每个 token 都留一份底稿，也就是它的 $k$ 和 $v$。每写一个 token，都要把底稿全翻一遍，越写越多，越翻越久。

**线性注意力**只留一个本子：一张大小固定的数表。来一个 token，就在表上改几笔；要用的时候，读这张表。读到多长，本子都一样大。

代价是本子会串，后写的会碰坏先写的。现在的模型常用三个办法来补：写之前先减掉旧值，这叫 **delta 规则**；让过时的内容变淡，这叫**遗忘门**；再隔几层放一层留底稿的注意力。两种层混着排，就叫**混合架构**。

## 从一个问题开始

上一讲的几种省法，挑着看也好，合并着看也好，手里都还留着旧 token 的 $k$、$v$。只有滑动窗口不随长度变大，可窗口外面的东西也就没了。

能不能不留底稿，又不全丢？人开会就是这么做的：不录音，只记笔记。有新消息，就在本子上改。

假设模型依次读到三条消息：

> 会议在 3 楼。坐 2 号桌。通知：会议改到 5 楼。

读完以后要答两个问题：会议在几楼？坐几号桌？正确答案是 5 楼、2 号桌。

为了好算，每条消息当成一个 token，各有一对 $k$、$v$（这组数是编的）：

| | 消息 | $k$：在说哪件事 | $v$：内容（楼层，桌号） |
| --- | --- | --- | --- |
| 第 1 条 | 会议在 3 楼 | $(1,\ 0)$ | $(3,\ 0)$ |
| 第 2 条 | 坐 2 号桌 | $(0.6,\ 0.8)$ | $(0,\ 2)$ |
| 第 3 条 | 会议改到 5 楼 | $(1,\ 0)$ | $(5,\ 0)$ |

表里有两处要留意。

第一，第 3 条和第 1 条说的是同一件事，所以 $k$ 一样。

第二，楼层和桌号都是在说「去哪里」，所以它们的 $k$ 有几分像。点积是 $1 \times 0.6 + 0 \times 0.8 = 0.6$。每个 $k$ 的长度都是 1，比如第 2 条：$\sqrt{0.6^2 + 0.8^2} = \sqrt{0.36 + 0.64} = 1$。所以这个 0.6 也就是余弦相似度。

提问用查询 $q$。问「会议在几楼」，$q = (1,\ 0)$；问「坐几号桌」，$q = (0.6,\ 0.8)$，各自和要找的那条 $k$ 对得正好。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="留底稿的办法每写一条多一份，改本子的办法大小不变">
<text x="18.0" y="78.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">留底稿</text><text x="18.0" y="206.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">改本子</text><text x="158.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">写完第 1 条</text><rect x="110.0" y="34.0" width="96.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="116.0" y="40.0" width="38.0" height="18.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><rect x="162.0" y="40.0" width="38.0" height="18.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="135.0" y="54.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">k</tspan></text><text x="181.0" y="54.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">v</tspan></text><line x1="124.0" y1="200.0" x2="192.0" y2="200.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="158.0" y1="170.0" x2="158.0" y2="230.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="124.0" y="170.0" width="68.0" height="60.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="141.0" y="190.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="175.0" y="190.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="141.0" y="220.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="175.0" y="220.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><line x1="198.0" y1="200.0" x2="230.0" y2="200.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M238.0 200.0 L228.9 204.1 L228.9 195.9 z" style="fill:var(--muted)"/><text x="280.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">写完第 2 条</text><rect x="232.0" y="34.0" width="96.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="238.0" y="40.0" width="38.0" height="18.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><rect x="284.0" y="40.0" width="38.0" height="18.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="257.0" y="54.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">k</tspan></text><text x="303.0" y="54.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">v</tspan></text><rect x="232.0" y="70.0" width="96.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="238.0" y="76.0" width="38.0" height="18.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><rect x="284.0" y="76.0" width="38.0" height="18.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="257.0" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">k</tspan></text><text x="303.0" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">v</tspan></text><line x1="246.0" y1="200.0" x2="314.0" y2="200.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="280.0" y1="170.0" x2="280.0" y2="230.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="246.0" y="170.0" width="68.0" height="60.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="263.0" y="190.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="297.0" y="190.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="263.0" y="220.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="297.0" y="220.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><line x1="320.0" y1="200.0" x2="352.0" y2="200.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M360.0 200.0 L350.9 204.1 L350.9 195.9 z" style="fill:var(--muted)"/><text x="402.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">写完第 3 条</text><rect x="354.0" y="34.0" width="96.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="360.0" y="40.0" width="38.0" height="18.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><rect x="406.0" y="40.0" width="38.0" height="18.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="379.0" y="54.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">k</tspan></text><text x="425.0" y="54.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">v</tspan></text><rect x="354.0" y="70.0" width="96.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="360.0" y="76.0" width="38.0" height="18.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><rect x="406.0" y="76.0" width="38.0" height="18.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="379.0" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">k</tspan></text><text x="425.0" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">v</tspan></text><rect x="354.0" y="106.0" width="96.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="360.0" y="112.0" width="38.0" height="18.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><rect x="406.0" y="112.0" width="38.0" height="18.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="379.0" y="126.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">k</tspan></text><text x="425.0" y="126.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">v</tspan></text><line x1="368.0" y1="200.0" x2="436.0" y2="200.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="402.0" y1="170.0" x2="402.0" y2="230.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="368.0" y="170.0" width="68.0" height="60.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="385.0" y="190.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="419.0" y="190.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="385.0" y="220.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="419.0" y="220.6" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text>
</svg>
<figcaption>图 1　上面一排：每来一条就多留一份 k、v。下面一排：只有一个本子，来一条就改一次里面的数，大小不变。</figcaption>
</figure>

## 第一步：怎么写

本子 $S$ 是一张 2 行 2 列的表，一开始四格都是 0。

写一条，分两小步：

1. 用 $k$ 的每一个数，去乘 $v$ 的每一个数，得到一张 2 × 2 的小表。
2. 把小表加到本子上，格子对格子。

第 1 条，$k = (1,\ 0)$，$v = (3,\ 0)$。$k$ 竖着放，管两行；$v$ 横着放，管两列：

<figure class="fig">
<svg viewBox="0 0 480 164" role="img" aria-label="写第一条：k 的每个数乘 v 的每个数，得到一张小表，加到空本子上">
<text x="62.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">原来的本子</text><line x1="8.0" y1="112.0" x2="116.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="62.0" y1="74.0" x2="62.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="8.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="35.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="89.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="35.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="89.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="130.0" y="118.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">+</text><text x="232.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)"><tspan>第 1 条的 </tspan><tspan font-style="italic">v</tspan></text><text x="205.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">3</text><text x="259.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0</text><text x="170.0" y="99.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">1</text><text x="170.0" y="137.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">0</text><line x1="178.0" y1="112.0" x2="286.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="232.0" y1="74.0" x2="232.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="205.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="259.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="205.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="259.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="324.0" y="118.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">=</text><text x="418.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">新的本子</text><rect x="365.0" y="75.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><line x1="364.0" y1="112.0" x2="472.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="418.0" y1="74.0" x2="418.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="364.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="391.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="445.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="391.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="445.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text>
</svg>
<figcaption>图 2　写第 1 条「会议在 3 楼」。蓝色的 k 竖着放，绿色的 v 横着放，每一格是行首乘列首；右边染色的是这次改动的格子。</figcaption>
</figure>

写成式子是：

$$
k\,v^{\top} = \begin{pmatrix} 1 \\ 0 \end{pmatrix} \begin{pmatrix} 3 & 0 \end{pmatrix} = \begin{pmatrix} 3 & 0 \\ 0 & 0 \end{pmatrix}
$$

$v^{\top}$ 就是把 $v$ 横过来写。这种乘法叫**外积**。它和点积正好相反：点积把两串数变成一个数，外积把两串数变成一张表。

一般地，写一条就是

$$
S \leftarrow S + k\,v^{\top}
$$

箭头的意思是：算出右边，用它换掉原来的 $S$。

再写第 2 条，$k = (0.6,\ 0.8)$，$v = (0,\ 2)$：

<figure class="fig">
<svg viewBox="0 0 480 164" role="img" aria-label="写第二条：小表加到同一个本子上">
<text x="62.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">原来的本子</text><line x1="8.0" y1="112.0" x2="116.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="62.0" y1="74.0" x2="62.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="8.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="35.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="89.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="35.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="89.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="130.0" y="118.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">+</text><text x="232.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)"><tspan>第 2 条的 </tspan><tspan font-style="italic">v</tspan></text><text x="205.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0</text><text x="259.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">2</text><text x="170.0" y="99.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">0.6</text><text x="170.0" y="137.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">0.8</text><line x1="178.0" y1="112.0" x2="286.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="232.0" y1="74.0" x2="232.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="205.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="259.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="205.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="259.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text><text x="324.0" y="118.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">=</text><text x="418.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">新的本子</text><rect x="419.0" y="75.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><rect x="419.0" y="113.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><line x1="364.0" y1="112.0" x2="472.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="418.0" y1="74.0" x2="418.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="364.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="391.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="445.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="391.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="445.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text>
</svg>
<figcaption>图 3　写第 2 条「坐 2 号桌」。小表加到同一个本子上，第一条的 3 还在原处。</figcaption>
</figure>

本子还是四个数，已经记了两条。

## 第二步：怎么读

读的时候，把 $q$ 的两个数当成两行的权重：第 1 行乘 $q_1$，第 2 行乘 $q_2$，再加起来。

$$
o = q_1 \times \text{第 1 行} + q_2 \times \text{第 2 行}
$$

写成矩阵就是 $o = S^{\top} q$。

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="读本子：用 q 的两个数给两行加权，再相加">
<text x="8.0" y="26.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">问：会议在几楼</text><text x="46.0" y="63.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">1</text><text x="57.0" y="63.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><line x1="180.0" y1="57.0" x2="198.0" y2="57.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M206.0 57.0 L196.9 61.1 L196.9 52.9 z" style="fill:var(--muted)"/><text x="214.0" y="63.0" font-size="16" text-anchor="start" style="fill:var(--fg)">(3, 1.2)</text><text x="46.0" y="97.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">0</text><text x="57.0" y="97.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><line x1="180.0" y1="91.0" x2="198.0" y2="91.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M206.0 91.0 L196.9 95.1 L196.9 86.9 z" style="fill:var(--muted)"/><text x="214.0" y="97.0" font-size="16" text-anchor="start" style="fill:var(--fg)">(0, 0)</text><line x1="68.0" y1="74.0" x2="176.0" y2="74.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="122.0" y1="40.0" x2="122.0" y2="108.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="68.0" y="40.0" width="108.0" height="68.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="95.0" y="62.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="149.0" y="62.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="95.0" y="96.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="149.0" y="96.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text><text x="292.0" y="80.0" font-size="15" text-anchor="start" style="fill:var(--muted)">相加</text><line x1="326.0" y1="74.0" x2="344.0" y2="74.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M352.0 74.0 L342.9 78.1 L342.9 69.9 z" style="fill:var(--muted)"/><text x="360.0" y="80.0" font-size="18" text-anchor="start" font-weight="700" style="fill:var(--warn)">(3, 1.2)</text><text x="8.0" y="148.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">问：坐几号桌</text><text x="46.0" y="185.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">0.6</text><text x="57.0" y="185.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><line x1="180.0" y1="179.0" x2="198.0" y2="179.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M206.0 179.0 L196.9 183.1 L196.9 174.9 z" style="fill:var(--muted)"/><text x="214.0" y="185.0" font-size="16" text-anchor="start" style="fill:var(--fg)">(1.8, 0.72)</text><text x="46.0" y="219.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">0.8</text><text x="57.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><line x1="180.0" y1="213.0" x2="198.0" y2="213.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M206.0 213.0 L196.9 217.1 L196.9 208.9 z" style="fill:var(--muted)"/><text x="214.0" y="219.0" font-size="16" text-anchor="start" style="fill:var(--fg)">(0, 1.28)</text><line x1="68.0" y1="196.0" x2="176.0" y2="196.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="122.0" y1="162.0" x2="122.0" y2="230.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="68.0" y="162.0" width="108.0" height="68.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="95.0" y="184.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="149.0" y="184.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="95.0" y="218.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="149.0" y="218.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text><text x="292.0" y="202.0" font-size="15" text-anchor="start" style="fill:var(--muted)">相加</text><line x1="326.0" y1="196.0" x2="344.0" y2="196.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M352.0 196.0 L342.9 200.1 L342.9 191.9 z" style="fill:var(--muted)"/><text x="360.0" y="202.0" font-size="18" text-anchor="start" font-weight="700" style="fill:var(--warn)">(1.8, 2)</text>
</svg>
<figcaption>图 4　写完两条以后来读。橙色的 q 有两个数，当作两行的权重：每行乘一个数，再把两行加起来。</figcaption>
</figure>

问「会议在几楼」，$q = (1,\ 0)$，只取第 1 行，读出 $(3,\ 1.2)$。问「坐几号桌」：

$$
\begin{aligned}
o &= 0.6 \times (3,\ 1.2) + 0.8 \times (0,\ 1.6) \\
&= (1.8,\ 0.72) + (0,\ 1.28) \\
&= (1.8,\ 2)
\end{aligned}
$$

楼层 3 和桌号 2 都读出来了，但各自多了一点不该有的东西：问楼层，混进来 1.2 的桌号；问桌号，混进来 1.8 的楼层。

这 1.2 和 1.8 是哪来的？两个 $k$ 的点积是 0.6。$0.6 \times 2 = 1.2$，$0.6 \times 3 = 1.8$。两件事的 $k$ 有多像，就漏过来多少。下一步会看清楚为什么。

## 第三步：这就是注意力，只是换了次序

本子看着像个新东西，其实是从注意力变来的，只动了一处：**去掉 softmax**。（注意力那一讲在 softmax 前面还要除以 $\sqrt{d_k}$，那是怕分数差得太大、softmax 只认第一名。softmax 不在了，这一步也跟着去掉。）

去掉以后，注意力只剩两个动作：$q$ 和每个 $k$ 做点积得到分数，再用分数去乘对应的 $v$，全加起来。拿「坐几号桌」试一下，用的是前两条的底稿。$q = (0.6,\ 0.8)$，和第 1 条的 $k$ 点积是 0.6，和第 2 条的 $k$ 点积是 1：

$$
\begin{aligned}
\text{第 1 条：}\ & 0.6 \times (3,\ 0) = (1.8,\ 0) \\
\text{第 2 条：}\ & 1 \times (0,\ 2) = (0,\ 2) \\
\text{相加：}\ & (1.8,\ 2)
\end{aligned}
$$

和本子读出来的一个数不差。

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="先对每份底稿打分再加权，和先并成本子再读，结果相同">
<text x="118.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">先对底稿打分</text><text x="362.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">先把底稿并成本子</text><line x1="240.0" y1="12.0" x2="240.0" y2="232.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:4 5;fill:none"/><text x="10.0" y="52.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 1 条</text><rect x="10.0" y="58.0" width="104.0" height="44.0" rx="5" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="20.0" y="77.0" font-size="15" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">k</tspan><tspan> (1, 0)</tspan></text><text x="20.0" y="95.0" font-size="15" text-anchor="start" style="fill:var(--ok)"><tspan font-style="italic">v</tspan><tspan> (3, 0)</tspan></text><line x1="118.0" y1="80.0" x2="134.0" y2="80.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M142.0 80.0 L132.9 84.1 L132.9 75.9 z" style="fill:var(--muted)"/><text x="148.0" y="77.0" font-size="15" text-anchor="start" style="fill:var(--warn)">分数 0.6</text><text x="148.0" y="96.0" font-size="15" text-anchor="start" style="fill:var(--fg)">(1.8, 0)</text><text x="10.0" y="122.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 2 条</text><rect x="10.0" y="128.0" width="104.0" height="44.0" rx="5" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="20.0" y="147.0" font-size="15" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">k</tspan><tspan> (0.6, 0.8)</tspan></text><text x="20.0" y="165.0" font-size="15" text-anchor="start" style="fill:var(--ok)"><tspan font-style="italic">v</tspan><tspan> (0, 2)</tspan></text><line x1="118.0" y1="150.0" x2="134.0" y2="150.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M142.0 150.0 L132.9 154.1 L132.9 145.9 z" style="fill:var(--muted)"/><text x="148.0" y="147.0" font-size="15" text-anchor="start" style="fill:var(--warn)">分数 1</text><text x="148.0" y="166.0" font-size="15" text-anchor="start" style="fill:var(--fg)">(0, 2)</text><line x1="176.0" y1="176.0" x2="176.0" y2="188.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M176.0 196.0 L171.9 186.9 L180.1 186.9 z" style="fill:var(--muted)"/><text x="166.0" y="192.0" font-size="15" text-anchor="end" style="fill:var(--muted)">两份相加</text><text x="176.0" y="220.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--warn)">(1.8, 2)</text><line x1="312.0" y1="96.0" x2="420.0" y2="96.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="366.0" y1="58.0" x2="366.0" y2="134.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="312.0" y="58.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="339.0" y="82.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="393.0" y="82.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="339.0" y="120.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="393.0" y="120.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text><text x="302.0" y="83.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">0.6 ×</text><text x="302.0" y="121.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">0.8 ×</text><line x1="366.0" y1="140.0" x2="366.0" y2="188.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M366.0 196.0 L361.9 186.9 L370.1 186.9 z" style="fill:var(--muted)"/><text x="376.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--muted)">两行相加</text><text x="366.0" y="220.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--warn)">(1.8, 2)</text>
</svg>
<figcaption>图 5　问「坐几号桌」。左边每来一个问题，都要把每份底稿翻一遍；右边只翻本子。两边都得到 (1.8, 2)。</figcaption>
</figure>

这不是凑巧。只看其中一条，把点积拆开：

$$
(q \cdot k)\,v = (q_1 k_1 + q_2 k_2)\,v
$$

把 $v$ 乘进括号，再把 $q_1$、$q_2$ 提到前面：

$$
(q \cdot k)\,v = q_1 \times (k_1 v) + q_2 \times (k_2 v)
$$

$k_1 v$ 正是第一步那张小表的第 1 行，$k_2 v$ 是第 2 行。所以一条消息对答案的贡献，就是「$q_1$ 乘小表第 1 行，加 $q_2$ 乘小表第 2 行」。

把所有消息的贡献加起来。每一条前面乘的都是同样的 $q_1$ 和 $q_2$，可以提出来最后再乘，先把各张小表加到一起。加到一起的那张表，就是本子。

关键在于：小表里只有 $k$ 和 $v$，**没有 $q$**。所以不用等提问，来一条就能并一条，并完底稿就可以扔了。

### 为什么非得去掉 softmax

带着 softmax 时，第一件事是取指数。$e^{q \cdot k} = e^{q_1 k_1 + q_2 k_2}$，指数上的加号拿下来会变成乘号：$e^{q_1 k_1} \times e^{q_2 k_2}$。$q$ 和 $k$ 缠在一起，没法像刚才那样把 $q$ 提出来。所以要等 $q$ 来了才能算，底稿就得一直留着。

去掉它是有代价的。softmax 会放大差距：注意力那一讲算过，分数差 11，份额就差约 60,000 倍，不太像的几乎一点都分不到。没有了这道放大，有六成像，就实实在在漏过来六成。刚才的 1.2 和 1.8 就是这么来的，后面几步都在对付它。

（2020 年提出线性注意力的那篇论文没有直接去掉 softmax，而是给 $q$ 和 $k$ 各套一个结果总是正数的函数，再除以总和。后来 DeltaNet 这一支省掉了除法，把 $q$ 和 $k$ 的长度都缩到 1，就是这里的做法。）

### 两笔账

上一讲数两笔账：要算多少，要存多少。这里照样数一遍，只数乘法。

**算多少。** 留底稿时，一对 $q$、$k$ 打分要 2 次乘法，乘 $v$ 又要 2 次，一共 4 次。12 个 token 有 78 对，就是 $78 \times 4 = 312$ 次。用本子时，每个 token 写一次，小表有 4 格，4 次乘法；读一次，两行各 2 个数，也是 4 次。12 个 token 是 $12 \times 8 = 96$ 次。

长度翻到 24：留底稿是 $300 \times 4 = 1{,}200$ 次，接近原来的 4 倍；用本子是 $192$ 次，正好 2 倍。总量从随长度的平方涨，变成和长度成正比，「线性」说的就是这个。

放大到真实的尺寸，每个头的 $k$、$v$ 各 128 个数，读 131,072 个 token（就是 128K）：

$$
\begin{aligned}
\text{留底稿：}\ & \frac{131{,}072 \times 131{,}073}{2} \times 256 \\
&\approx 21{,}990\ \text{亿次} \\[6pt]
\text{用本子：}\ & 131{,}072 \times 2 \times 128^2 \\
&\approx 43\ \text{亿次}
\end{aligned}
$$

差 512 倍。（第五步要多读一次本子，乘法会多出一半，差的倍数变小一些，量级不变。）

**存多少。** 每个头的底稿，每个 token 是 $128 + 128 = 256$ 个数。本子是 $128 \times 128 = 16{,}384$ 个数，一直不变。$16{,}384 \div 256 = 64$，写到第 64 个 token，两边一样多；再往后，本子就一直占便宜。

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="每头 128 维时，底稿随长度增长，本子固定 16384 个数，第 64 个 token 时相等">
<line x1="70.0" y1="212.0" x2="442.0" y2="212.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="217.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><line x1="70.0" y1="119.7" x2="442.0" y2="119.7" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="124.7" font-size="14" text-anchor="end" style="fill:var(--muted)">16,384</text><line x1="70.0" y1="27.3" x2="442.0" y2="27.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="32.3" font-size="14" text-anchor="end" style="fill:var(--muted)">32,768</text><text x="70.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="162.8" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">32</text><text x="255.6" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">64</text><text x="348.4" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">96</text><text x="441.2" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">128</text><text x="442.0" y="258.0" font-size="15" text-anchor="end" style="fill:var(--muted)">写了几个 token</text><line x1="70.0" y1="212.0" x2="441.2" y2="27.3" style="stroke:var(--muted);stroke-width:2.8;fill:none"/><line x1="70.0" y1="119.7" x2="441.2" y2="119.7" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><line x1="255.6" y1="119.7" x2="255.6" y2="212.0" style="stroke:var(--fg);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><circle cx="255.6" cy="119.7" r="5" style="fill:var(--fg)"/><text x="325.2" y="59.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">留底稿</text><text x="87.4" y="109.7" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">本子</text>
</svg>
<figcaption>图 6　一个头要存几个数。底稿每个 token 加 256 个，本子一直是 16,384 个，到第 64 个 token 一样多。</figcaption>
</figure>

到 128K 时，一个头的底稿是 33,554,432 个数，是本子的 2,048 倍。

<details class="pause"><summary>停一下：如果每个头的 <i>k</i>、<i>v</i> 各是 64 个数，写到第几个 token，两边一样多？</summary>

本子是 $64 \times 64 = 4{,}096$ 个数，底稿每个 token 是 $64 + 64 = 128$ 个数。$4{,}096 \div 128 = 32$，第 32 个。

维数减半，这个点也减半。一般地，$d$ 维时本子是 $d^2$ 个数，底稿每个 token 是 $2d$ 个数，$d^2 \div 2d = d/2$。

</details>

## 第四步：写第 3 条，旧值擦不掉

现在写「会议改到 5 楼」：$k = (1,\ 0)$，$v = (5,\ 0)$。小表只有左上角是 5，加到本子上：

$$
\begin{pmatrix} 3 & 1.2 \\ 0 & 1.6 \end{pmatrix} + \begin{pmatrix} 5 & 0 \\ 0 & 0 \end{pmatrix} = \begin{pmatrix} 8 & 1.2 \\ 0 & 1.6 \end{pmatrix}
$$

再问「会议在几楼」，取第 1 行，读出 $(8,\ 1.2)$。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="只加不减时，问会议在几楼读出 (8, 1.2)，应该是 (5, 0)">
<line x1="44.0" y1="176.0" x2="447.6" y2="176.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M455.6 176.0 L446.5 180.1 L446.5 171.9 z" style="fill:var(--line)"/><line x1="44.0" y1="176.0" x2="44.0" y2="59.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M44.0 51.6 L48.1 60.7 L39.9 60.7 z" style="fill:var(--line)"/><text x="455.6" y="216.0" font-size="15" text-anchor="end" style="fill:var(--muted)">楼层</text><text x="53.0" y="59.6" font-size="15" text-anchor="start" style="fill:var(--muted)">桌号</text><line x1="90.0" y1="173.0" x2="90.0" y2="179.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="90.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="136.0" y1="173.0" x2="136.0" y2="179.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="136.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><line x1="182.0" y1="173.0" x2="182.0" y2="179.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="182.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="228.0" y1="173.0" x2="228.0" y2="179.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="228.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><line x1="274.0" y1="173.0" x2="274.0" y2="179.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="274.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><line x1="320.0" y1="173.0" x2="320.0" y2="179.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="320.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><line x1="366.0" y1="173.0" x2="366.0" y2="179.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="366.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><line x1="412.0" y1="173.0" x2="412.0" y2="179.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="412.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><line x1="44.0" y1="176.0" x2="174.0" y2="176.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M182.0 176.0 L172.9 180.1 L172.9 171.9 z" style="fill:var(--muted)"/><line x1="182.0" y1="176.0" x2="182.0" y2="128.8" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M182.0 120.8 L186.1 129.9 L177.9 129.9 z" style="fill:var(--muted)"/><line x1="182.0" y1="120.8" x2="404.0" y2="120.8" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M412.0 120.8 L402.9 124.9 L402.9 116.7 z" style="fill:var(--muted)"/><line x1="44.0" y1="176.0" x2="404.1" y2="122.0" style="stroke:var(--warn);stroke-width:3.2;fill:none"/><path d="M412.0 120.8 L403.6 126.2 L402.4 118.1 z" style="fill:var(--warn)"/><circle cx="274.0" cy="176.0" r="6" style="fill:var(--ok)"/><text x="284.0" y="166.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">应该是 (5, 0)</text><text x="420.0" y="108.8" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">读出 (8, 1.2)</text><text x="174.0" y="136.9" font-size="15" text-anchor="end" style="fill:var(--muted)">漏进来 1.2</text><text x="254.0" y="108.8" font-size="15" text-anchor="middle" style="fill:var(--muted)">新值 5</text>
</svg>
<figcaption>图 7　问「会议在几楼」。灰色箭头是三条各贡献的一段：旧值 3、从第 2 条漏进来的 1.2、新值 5，首尾相接就到了橙色的 (8, 1.2)。绿点是正确答案。</figcaption>
</figure>

答案应该是 5，读出来却是 8，两条消息里都没有这个数。

原因是本子只会加。3 和 5 加在同一格里，成了 8，从 8 看不出原来是 3 加 5，还是 1 加 7。留底稿的注意力不会这样：两份 $v$ 都在手里，还能靠位置分清谁先谁后。

人改笔记时，会先把「3 楼」划掉，再写「5 楼」。本子也需要这一下。

## 第五步：先减掉旧值，再写新值

划掉之前得知道旧值是多少。本子自己就能告诉你：拿这一条的 $k$ 去读一遍，读出来的就是本子现在对这件事的说法。

所以写一条变成三小步：

1. **读旧值**：$v_{\text{旧}} = S^{\top} k$。
2. **算差**：新值减旧值，$v - v_{\text{旧}}$。
3. **写差**：把差写进本子，不再写 $v$ 本身。

$$
S \leftarrow S + k\,(v - v_{\text{旧}})^{\top}
$$

这就是 **delta 规则**，delta（Δ）是「差」的意思。三条从头再写一遍。

**第 1 条。** 本子是空的，旧值是 $(0,\ 0)$，差就是 $(3,\ 0)$，和原来一样。

**第 2 条。** 先读旧值：

$$
0.6 \times (3,\ 0) + 0.8 \times (0,\ 0) = (1.8,\ 0)
$$

桌号还一次都没写过，怎么会读出 1.8？这就是第二步里从第 1 条漏过来的那 1.8。差是

$$
(0,\ 2) - (1.8,\ 0) = (-1.8,\ 2)
$$

<figure class="fig">
<svg viewBox="0 0 480 164" role="img" aria-label="先减旧值再写第二条">
<text x="62.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">原来的本子</text><line x1="8.0" y1="112.0" x2="116.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="62.0" y1="74.0" x2="62.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="8.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="35.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="89.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="35.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="89.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="130.0" y="118.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">+</text><text x="232.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)"><tspan>差 = 新值 − 旧值</tspan></text><text x="205.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">−1.8</text><text x="259.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">2</text><text x="170.0" y="99.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">0.6</text><text x="170.0" y="137.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">0.8</text><line x1="178.0" y1="112.0" x2="286.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="232.0" y1="74.0" x2="232.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="205.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1.08</text><text x="259.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="205.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1.44</text><text x="259.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text><text x="324.0" y="118.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">=</text><text x="418.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">新的本子</text><rect x="365.0" y="75.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><rect x="419.0" y="75.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><rect x="365.0" y="113.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><rect x="419.0" y="113.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><line x1="364.0" y1="112.0" x2="472.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="418.0" y1="74.0" x2="418.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="364.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="391.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.92</text><text x="445.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="391.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1.44</text><text x="445.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text>
</svg>
<figcaption>图 8　改用「先减再写」写第 2 条。和图 3 只差在绿色那一行：写进去的不是 (0, 2)，是差 (−1.8, 2)。</figcaption>
</figure>

左上角从 3 变成了 1.92，左下角多了一个 −1.44。这一笔是专门用来抵掉那 1.8 的，再读一次桌号就能看到：

$$
\begin{aligned}
&0.6 \times (1.92,\ 1.2) + 0.8 \times (-1.44,\ 1.6) \\
&\quad = (1.152 - 1.152,\ \ 0.72 + 1.28) \\
&\quad = (0,\ 2)
\end{aligned}
$$

漏进来的楼层没有了，正好是写进去的 $(0,\ 2)$。

**第 3 条。** $k = (1,\ 0)$，旧值就是第 1 行，$(1.92,\ 1.2)$。差是

$$
(5,\ 0) - (1.92,\ 1.2) = (3.08,\ -1.2)
$$

<figure class="fig">
<svg viewBox="0 0 480 164" role="img" aria-label="先减旧值再写第三条">
<text x="62.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">原来的本子</text><line x1="8.0" y1="112.0" x2="116.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="62.0" y1="74.0" x2="62.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="8.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="35.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.92</text><text x="89.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="35.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1.44</text><text x="89.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text><text x="130.0" y="118.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">+</text><text x="232.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)"><tspan>差 = 新值 − 旧值</tspan></text><text x="205.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">3.08</text><text x="259.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">−1.2</text><text x="170.0" y="99.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">1</text><text x="170.0" y="137.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">0</text><line x1="178.0" y1="112.0" x2="286.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="232.0" y1="74.0" x2="232.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="205.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">3.08</text><text x="259.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1.2</text><text x="205.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="259.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="324.0" y="118.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">=</text><text x="418.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">新的本子</text><rect x="365.0" y="75.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><rect x="419.0" y="75.0" width="52.0" height="36.0" rx="2" style="fill:var(--warn);fill-opacity:0.2"/><line x1="364.0" y1="112.0" x2="472.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="418.0" y1="74.0" x2="418.0" y2="150.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="364.0" y="74.0" width="108.0" height="76.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="391.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">5</text><text x="445.0" y="98.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="391.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1.44</text><text x="445.0" y="136.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.6</text>
</svg>
<figcaption>图 9　写第 3 条「会议改到 5 楼」。差是 (3.08, −1.2)，加上去以后第一行正好变成 (5, 0)。</figcaption>
</figure>

再问「会议在几楼」，读出 $(5,\ 0)$，完全正确。旧的 3 和漏进来的 1.2 都被减掉了。

为什么写完马上去读，总是正好等于新值？小表是 $k$ 乘差，再用同一个 $k$ 去读，读数增加的是 $(k \cdot k)$ 乘差。$k$ 的长度是 1，$k \cdot k$ 就是 1，所以：

$$
\begin{aligned}
\text{写完的读数} &= v_{\text{旧}} + 1 \times (v - v_{\text{旧}}) \\
&= v
\end{aligned}
$$

真实的模型也会先把 $k$ 和 $q$ 的长度缩到 1，道理就在这里。

### 不一定一次写满

真实的模型还会给差乘一个 0 到 1 之间的数 $\beta$，表示这一条写得多重：

$$
S \leftarrow S + \beta\,k\,(v - v_{\text{旧}})^{\top}
$$

$\beta = 1$ 是写满，$\beta = 0$ 是这一条不记。它由当前 token 的 $x$ 算出来，所以模型可以学会：要紧的话写重一点，「嗯」「那个」这种词少写。

<details class="pause"><summary>停一下：写第 3 条时 <i>β</i> = 0.5，再问「会议在几楼」，读出几？</summary>

旧值 $(1.92,\ 1.2)$，差 $(3.08,\ -1.2)$，只走一半：

$$
\begin{aligned}
&(1.92,\ 1.2) + 0.5 \times (3.08,\ -1.2) \\
&\quad = (1.92 + 1.54,\ \ 1.2 - 0.6) \\
&\quad = (3.46,\ 0.6)
\end{aligned}
$$

楼层在旧的 1.92 和新的 5 正中间。「看看差多少，朝正确答案挪一截」，后面讲梯度下降时，这个动作会是主角。delta 规则其实就是一步梯度下降，$\beta$ 就是步长。

</details>

### 反复改口时差得最多

三条太少，看不出差距。换一个大些的本子来试。$k$ 有 32 维，方向随机；$v$ 是 0 到 9 里的一个数字，写成 10 个数，对应的那个是 1，其余是 0。读出来的 10 个数里哪个最大，就算它答哪个数字，瞎猜能对 10%。只有 8 件事，但不停地改口，写到 200 条，再问每件事的最新值。

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="8 件事反复改口，写到 200 条时只加不减读对两成左右，先减再写几乎全对">
<line x1="70.0" y1="206.0" x2="420.0" y2="206.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="211.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="70.0" y1="162.0" x2="420.0" y2="162.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="167.0" font-size="15" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="70.0" y1="118.0" x2="420.0" y2="118.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="123.0" font-size="15" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="70.0" y1="74.0" x2="420.0" y2="74.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="70.0" y1="30.0" x2="420.0" y2="30.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="35.0" font-size="15" text-anchor="end" style="fill:var(--muted)">100%</text><text x="84.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><text x="157.5" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">50</text><text x="245.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">100</text><text x="332.5" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">150</text><text x="420.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">200</text><text x="420.0" y="252.0" font-size="15" text-anchor="end" style="fill:var(--muted)">一共写了几条</text><line x1="70.0" y1="188.4" x2="420.0" y2="188.4" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:4 5;fill:none"/><polyline points="84.0,30.6 98.0,88.8 126.0,127.1 182.0,152.9 294.0,167.2 420.0,170.2" style="stroke:var(--muted);stroke-width:2.8;fill:none"/><polyline points="84.0,31.4 98.0,32.5 126.0,32.8 182.0,32.2 294.0,34.1 420.0,33.6" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><circle cx="84.0" cy="30.6" r="3.6" style="fill:var(--muted)"/><circle cx="98.0" cy="88.8" r="3.6" style="fill:var(--muted)"/><circle cx="126.0" cy="127.1" r="3.6" style="fill:var(--muted)"/><circle cx="182.0" cy="152.9" r="3.6" style="fill:var(--muted)"/><circle cx="294.0" cy="167.2" r="3.6" style="fill:var(--muted)"/><circle cx="420.0" cy="170.2" r="3.6" style="fill:var(--muted)"/><circle cx="84.0" cy="31.4" r="3.6" style="fill:var(--accent)"/><circle cx="98.0" cy="32.5" r="3.6" style="fill:var(--accent)"/><circle cx="126.0" cy="32.8" r="3.6" style="fill:var(--accent)"/><circle cx="182.0" cy="32.2" r="3.6" style="fill:var(--accent)"/><circle cx="294.0" cy="34.1" r="3.6" style="fill:var(--accent)"/><circle cx="420.0" cy="33.6" r="3.6" style="fill:var(--accent)"/><text x="238.0" y="54.6" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">先减再写</text><text x="213.5" y="135.6" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">只加不减</text><text x="108.5" y="181.4" font-size="15" text-anchor="start" style="fill:var(--muted)">瞎猜 10%</text>
</svg>
<figcaption>图 10　只有 8 件事，但反复改口，最后问每件事的最新值（32 × 10 的本子，随机生成，平均 80 次）。</figcaption>
</figure>

开头 8 条每件事各写一次，两种办法都对。改口一多，只加不减的本子里，同一件事的新旧数字全叠在一起，200 条时只对 20%。先减再写的一直在 98% 左右。

## 第六步：代价，改一条会碰坏另一条

第 3 条写完，楼层对了。再问「坐几号桌」：

$$
\begin{aligned}
&0.6 \times (5,\ 0) + 0.8 \times (-1.44,\ 1.6) \\
&\quad = (3 - 1.152,\ \ 0 + 1.28) \\
&\quad = (1.848,\ 1.28)
\end{aligned}
$$

写完第 2 条时，这里读出来是正好的 $(0,\ 2)$。第 3 条只提楼层，没提桌号，桌号却从 2 掉到了 1.28，还混进来 1.848 的楼层。

原因还是那个 0.6。写第 3 条时，进本子的是「楼层的 $k$ 乘差」。用桌号的 $q$ 去读，读数跟着变：

$$
\begin{aligned}
\text{变化} &= 0.6 \times (3.08,\ -1.2) \\
&= (1.848,\ -0.72)
\end{aligned}
$$

$(0,\ 2)$ 加上它，正好是 $(1.848,\ 1.28)$。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="桌号的 k 在楼层的 k 方向上占 0.6，所以改楼层时，桌号读数跟着挪了差的 0.6 倍">
<line x1="18.0" y1="176.0" x2="159.6" y2="176.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M167.6 176.0 L158.5 180.1 L158.5 171.9 z" style="fill:var(--line)"/><line x1="26.0" y1="188.0" x2="26.0" y2="56.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M26.0 48.6 L30.1 57.7 L21.9 57.7 z" style="fill:var(--line)"/><line x1="26.0" y1="176.0" x2="136.0" y2="176.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M144.0 176.0 L134.9 180.1 L134.9 171.9 z" style="fill:var(--accent)"/><line x1="26.0" y1="176.0" x2="92.0" y2="88.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M96.8 81.6 L94.6 91.4 L88.1 86.5 z" style="fill:var(--accent)"/><line x1="96.8" y1="81.6" x2="96.8" y2="176.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="26.0" y1="185.0" x2="96.8" y2="185.0" style="stroke:var(--warn);stroke-width:4;fill:none"/><text x="61.4" y="206.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.6</text><text x="104.8" y="79.6" font-size="15" text-anchor="start" style="fill:var(--accent)">桌号的 <tspan font-style="italic">k</tspan></text><text x="140.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">楼层的 <tspan font-style="italic">k</tspan></text><line x1="214.0" y1="194.0" x2="439.0" y2="194.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M447.0 194.0 L437.9 198.1 L437.9 189.9 z" style="fill:var(--line)"/><line x1="214.0" y1="194.0" x2="214.0" y2="29.9" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M214.0 21.9 L218.1 31.0 L209.9 31.0 z" style="fill:var(--line)"/><text x="447.0" y="234.0" font-size="15" text-anchor="end" style="fill:var(--muted)">楼层</text><text x="223.0" y="29.9" font-size="15" text-anchor="start" style="fill:var(--muted)">桌号</text><line x1="276.0" y1="191.0" x2="276.0" y2="197.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="276.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="338.0" y1="191.0" x2="338.0" y2="197.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="338.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><line x1="400.0" y1="191.0" x2="400.0" y2="197.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="400.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="214.0" y1="70.0" x2="397.5" y2="141.5" style="stroke:var(--muted);stroke-width:2;stroke-opacity:0.75;fill:none"/><path d="M405.0 144.4 L395.0 144.9 L397.9 137.3 z" style="fill:var(--muted);fill-opacity:0.75"/><line x1="214.0" y1="70.0" x2="321.1" y2="111.7" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M328.6 114.6 L318.6 115.1 L321.5 107.5 z" style="fill:var(--warn)"/><circle cx="214.0" cy="70.0" r="6" style="fill:var(--ok)"/><text x="226.0" y="62.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">写的是 (0, 2)</text><text x="340.6" y="108.6" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">读出 (1.85, 1.28)</text><text x="409.0" y="164.4" font-size="15" text-anchor="middle" style="fill:var(--muted)">全部的差</text>
</svg>
<figcaption>图 11　左：桌号的 k 沿着楼层的 k 有 0.6 那么长。右：改楼层时写进去的差是灰色箭头，桌号的读数跟着走了它的 0.6 倍，从绿点挪到橙色箭头的尖上。</figcaption>
</figure>

那只加不减呢？同一个问题它读出 $(4.8,\ 2)$，楼层那一格混进来 4.8，比 1.848 糟得多；桌号这次恰好没动，是因为第 3 条的 $v$ 里桌号是 0。

<details class="pause"><summary>停一下：如果桌号的 <i>k</i> 是 (0, 1)，写完第 3 条再问桌号，读出几？</summary>

$(1,\ 0)$ 和 $(0,\ 1)$ 垂直，点积是 0。写第 3 条时，桌号的读数变化是 $0 \times$ 差 $= (0,\ 0)$，还是 $(0,\ 2)$，一点没坏。

所以两件事的 $k$ 互相垂直，就互不干扰。2 维里最多只有 2 个互相垂直的方向，128 维里最多 128 个。要记的事比维数还多，就一定有人碰到别人。

</details>

## 第七步：遗忘门

delta 规则只在同一件事又被提起时，才会改掉旧值。散会以后，楼层和桌号再也没人提，这几笔就一直留在本子里，别的内容写进来，它们照样往外漏。

所以还需要一个动作：**每写一条之前，先把整个本子乘上一个 0 到 1 之间的数 $\alpha$**。这就是**遗忘门**。

假设下一条是「散会了」，模型给出 $\alpha = 0.2$。先只看打折这一下，这条自己的内容还没写进去：

$$
\begin{aligned}
&0.2 \times \begin{pmatrix} 5 & 0 \\ -1.44 & 1.6 \end{pmatrix} \\
&\quad = \begin{pmatrix} 1 & 0 \\ -0.288 & 0.32 \end{pmatrix}
\end{aligned}
$$

再问「会议在几楼」，读出 $(1,\ 0)$，只剩原来的两成。

$\alpha$ 和 $\beta$ 一样，由当前 token 的 $x$ 算出来：$x$ 乘一个训练出来的小矩阵，再过一个函数，压到 0 和 1 之间。所以模型可以学会，遇到「散会了」这样的话就让 $\alpha$ 很小，平常的话让 $\alpha$ 接近 1。

接近 1，也不等于不忘。每写一条都乘一次，乘 $n$ 次就是 $\alpha^n$：

- $\alpha = 0.9$：10 条以后剩 $0.9^{10} \approx 0.35$，50 条以后剩 0.005。大约 7 条就减半。
- $\alpha = 0.99$：10 条以后剩 0.90，100 条以后剩 0.37。大约 69 条减半。

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="每写一条整本乘 α，旧内容按 α 的 n 次方变淡">
<line x1="66.0" y1="206.0" x2="436.0" y2="206.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="58.0" y="211.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="66.0" y1="162.0" x2="436.0" y2="162.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="58.0" y="167.0" font-size="15" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="66.0" y1="118.0" x2="436.0" y2="118.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="58.0" y="123.0" font-size="15" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="66.0" y1="74.0" x2="436.0" y2="74.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="58.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="66.0" y1="30.0" x2="436.0" y2="30.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="58.0" y="35.0" font-size="15" text-anchor="end" style="fill:var(--muted)">100%</text><text x="66.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="158.5" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">25</text><text x="251.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">50</text><text x="343.5" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">75</text><text x="436.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">100</text><text x="436.0" y="252.0" font-size="15" text-anchor="end" style="fill:var(--muted)">又写了几条</text><polyline points="66.0,30.0 69.7,31.8 73.4,33.5 77.1,35.2 80.8,36.9 84.5,38.6 88.2,40.3 91.9,42.0 95.6,43.6 99.3,45.2 103.0,46.8 106.7,48.4 110.4,50.0 114.1,51.6 117.8,53.1 121.5,54.6 125.2,56.1 128.9,57.6 132.6,59.1 136.3,60.6 140.0,62.0 143.7,63.5 147.4,64.9 151.1,66.3 154.8,67.7 158.5,69.1 162.2,70.5 165.9,71.8 169.6,73.2 173.3,74.5 177.0,75.8 180.7,77.1 184.4,78.4 188.1,79.7 191.8,80.9 195.5,82.2 199.2,83.4 202.9,84.7 206.6,85.9 210.3,87.1 214.0,88.3 217.7,89.4 221.4,90.6 225.1,91.8 228.8,92.9 232.5,94.0 236.2,95.2 239.9,96.3 243.6,97.4 247.3,98.4 251.0,99.5 254.7,100.6 258.4,101.6 262.1,102.7 265.8,103.7 269.5,104.7 273.2,105.8 276.9,106.8 280.6,107.7 284.3,108.7 288.0,109.7 291.7,110.7 295.4,111.6 299.1,112.6 302.8,113.5 306.5,114.4 310.2,115.3 313.9,116.2 317.6,117.1 321.3,118.0 325.0,118.9 328.7,119.8 332.4,120.6 336.1,121.5 339.8,122.3 343.5,123.2 347.2,124.0 350.9,124.8 354.6,125.6 358.3,126.4 362.0,127.2 365.7,128.0 369.4,128.8 373.1,129.6 376.8,130.3 380.5,131.1 384.2,131.8 387.9,132.6 391.6,133.3 395.3,134.0 399.0,134.8 402.7,135.5 406.4,136.2 410.1,136.9 413.8,137.6 417.5,138.3 421.2,138.9 424.9,139.6 428.6,140.3 432.3,140.9 436.0,141.6" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><polyline points="66.0,30.0 69.7,38.8 73.4,47.2 77.1,55.1 80.8,62.6 84.5,69.8 88.2,76.6 91.9,83.1 95.6,89.2 99.3,95.1 103.0,100.6 106.7,105.9 110.4,110.9 114.1,115.7 117.8,120.2 121.5,124.5 125.2,128.5 128.9,132.4 132.6,136.1 136.3,139.6 140.0,142.9 143.7,146.1 147.4,149.1 151.1,151.9 154.8,154.6 158.5,157.2 162.2,159.6 165.9,161.9 169.6,164.1 173.3,166.2 177.0,168.2 180.7,170.1 184.4,171.9 188.1,173.6 191.8,175.2 195.5,176.8 199.2,178.2 202.9,179.6 206.6,180.9 210.3,182.2 214.0,183.4 217.7,184.5 221.4,185.6 225.1,186.6 228.8,187.6 232.5,188.5 236.2,189.4 239.9,190.2 243.6,191.0 247.3,191.7 251.0,192.5 254.7,193.1 258.4,193.8 262.1,194.4 265.8,195.0 269.5,195.5 273.2,196.0 276.9,196.5 280.6,197.0 284.3,197.5 288.0,197.9 291.7,198.3 295.4,198.7 299.1,199.0 302.8,199.4 306.5,199.7 310.2,200.0 313.9,200.3 317.6,200.6 321.3,200.9 325.0,201.1 328.7,201.4 332.4,201.6 336.1,201.8 339.8,202.0 343.5,202.2 347.2,202.4 350.9,202.6 354.6,202.8 358.3,202.9 362.0,203.1 365.7,203.2 369.4,203.4 373.1,203.5 376.8,203.6 380.5,203.8 384.2,203.9 387.9,204.0 391.6,204.1 395.3,204.2 399.0,204.3 402.7,204.3 406.4,204.4 410.1,204.5 413.8,204.6 417.5,204.7 421.2,204.7 424.9,204.8 428.6,204.8 432.3,204.9 436.0,205.0" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><polyline points="66.0,30.0 69.7,47.6 73.4,63.4 77.1,77.7 80.8,90.5 84.5,102.1 88.2,112.5 91.9,121.8 95.6,130.2 99.3,137.8 103.0,144.6 106.7,150.8 110.4,156.3 114.1,161.3 117.8,165.7 121.5,169.8 125.2,173.4 128.9,176.6 132.6,179.6 136.3,182.2 140.0,184.6 143.7,186.7 147.4,188.7 151.1,190.4 154.8,192.0 158.5,193.4 162.2,194.6 165.9,195.8 169.6,196.8 173.3,197.7 177.0,198.5 180.7,199.3 184.4,200.0 188.1,200.6 191.8,201.1 195.5,201.6 199.2,202.0 202.9,202.4 206.6,202.8 210.3,203.1 214.0,203.4 217.7,203.7 221.4,203.9 225.1,204.1 228.8,204.3 232.5,204.5 236.2,204.6 239.9,204.8 243.6,204.9 247.3,205.0 251.0,205.1 254.7,205.2 258.4,205.3 262.1,205.3 265.8,205.4 269.5,205.5 273.2,205.5 276.9,205.6 280.6,205.6 284.3,205.6 288.0,205.7 291.7,205.7 295.4,205.7 299.1,205.8 302.8,205.8 306.5,205.8 310.2,205.8 313.9,205.8 317.6,205.9 321.3,205.9 325.0,205.9 328.7,205.9 332.4,205.9 336.1,205.9 339.8,205.9 343.5,205.9 347.2,205.9 350.9,205.9 354.6,206.0 358.3,206.0 362.0,206.0 365.7,206.0 369.4,206.0 373.1,206.0 376.8,206.0 380.5,206.0 384.2,206.0 387.9,206.0 391.6,206.0 395.3,206.0 399.0,206.0 402.7,206.0 406.4,206.0 410.1,206.0 413.8,206.0 417.5,206.0 421.2,206.0 424.9,206.0 428.6,206.0 432.3,206.0 436.0,206.0" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><text x="258.4" y="91.6" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)"><tspan font-style="italic">α</tspan><tspan> = 0.99</tspan></text><text x="147.4" y="141.1" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)"><tspan font-style="italic">α</tspan><tspan> = 0.95</tspan></text><text x="114.1" y="191.3" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">α</tspan><tspan> = 0.9</tspan></text>
</svg>
<figcaption>图 12　每写一条就把整个本子乘 α，原来的内容还剩几成。α 只差一点，记性差很多。</figcaption>
</figure>

真实模型里，$\alpha$ 每一步都不同。只要没换话题，它可以一直非常接近 1，记得比图上久得多。

Kimi 的做法更细，叫 **KDA**（Kimi Delta Attention）：不是整本乘一个 $\alpha$，而是每一行各有一个。比如两行分别是 $0.2$ 和 $1$，本子就变成 $\begin{pmatrix} 1 & 0 \\ -1.44 & 1.6 \end{pmatrix}$，第 1 行淡了，第 2 行原样留着。

### 打开论文会看到的那一行

把遗忘门和 delta 规则合起来，写一条就是：

$$
\begin{aligned}
S &\leftarrow \alpha\,S \\
S &\leftarrow S + \beta\,k\,(v - S^{\top}k)^{\top}
\end{aligned}
$$

论文里通常写成一行，$t$ 表示第几个 token：

$$
S_t = (I - \beta_t k_t k_t^{\top})\,\alpha_t S_{t-1} + \beta_t k_t v_t^{\top}
$$

两种写法是同一件事。$I$ 是单位矩阵，乘什么都不变。把括号拆开，$\alpha_t S_{t-1}$ 记作 $S$：

$$
S - \beta\,k\,(k^{\top} S) + \beta\,k\,v^{\top}
$$

$k^{\top} S$ 就是用 $k$ 去读本子，读出旧值，只是横着写。所以第二项是「减掉旧值」，第三项是「写新值」，合起来正是 $\beta\,k\,(v - v_{\text{旧}})^{\top}$。

## 第八步：四种写法，Mamba 也在里面

到这里有两个开关：写之前减不减旧值，每一步打不打折。两两组合，正好是四种写法。同样三条消息各写一遍，打折的那两种每条都先乘 0.9：

<figure class="fig">
<svg viewBox="0 0 480 342" role="img" aria-label="四种写法写同样三条之后的本子和读数">
<rect x="6.0" y="6.0" width="230.0" height="160.0" rx="8" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="18.0" y="30.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">只加不减</text><text x="18.0" y="51.0" font-size="14" text-anchor="start" style="fill:var(--muted)">最早的线性注意力</text><line x1="18.0" y1="90.0" x2="134.0" y2="90.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="76.0" y1="64.0" x2="76.0" y2="116.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="18.0" y="64.0" width="116.0" height="52.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="47.0" y="81.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">8</text><text x="105.0" y="81.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">1.2</text><text x="47.0" y="107.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><text x="105.0" y="107.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">1.6</text><text x="18.0" y="138.0" font-size="14" text-anchor="start" style="fill:var(--muted)">几楼</text><text x="54.0" y="138.0" font-size="15" text-anchor="start" style="fill:var(--warn)">(8, 1.2)</text><text x="18.0" y="157.0" font-size="14" text-anchor="start" style="fill:var(--muted)">几号桌</text><text x="68.0" y="157.0" font-size="15" text-anchor="start" style="fill:var(--warn)">(4.8, 2)</text><rect x="6.0" y="176.0" width="230.0" height="160.0" rx="8" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="18.0" y="200.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">打折 + 只加</text><text x="18.0" y="221.0" font-size="14" text-anchor="start" style="fill:var(--muted)">RetNet、Mamba-2</text><line x1="18.0" y1="260.0" x2="134.0" y2="260.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="76.0" y1="234.0" x2="76.0" y2="286.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="18.0" y="234.0" width="116.0" height="52.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="47.0" y="251.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">7.43</text><text x="105.0" y="251.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">1.08</text><text x="47.0" y="277.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><text x="105.0" y="277.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">1.44</text><text x="18.0" y="308.0" font-size="14" text-anchor="start" style="fill:var(--muted)">几楼</text><text x="54.0" y="308.0" font-size="15" text-anchor="start" style="fill:var(--warn)">(7.43, 1.08)</text><text x="18.0" y="327.0" font-size="14" text-anchor="start" style="fill:var(--muted)">几号桌</text><text x="68.0" y="327.0" font-size="15" text-anchor="start" style="fill:var(--warn)">(4.46, 1.8)</text><rect x="244.0" y="6.0" width="230.0" height="160.0" rx="8" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="256.0" y="30.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">先减再写</text><text x="256.0" y="51.0" font-size="14" text-anchor="start" style="fill:var(--muted)">DeltaNet</text><line x1="256.0" y1="90.0" x2="372.0" y2="90.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="314.0" y1="64.0" x2="314.0" y2="116.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="256.0" y="64.0" width="116.0" height="52.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="285.0" y="81.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">5</text><text x="343.0" y="81.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><text x="285.0" y="107.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">−1.44</text><text x="343.0" y="107.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">1.6</text><text x="256.0" y="138.0" font-size="14" text-anchor="start" style="fill:var(--muted)">几楼</text><text x="292.0" y="138.0" font-size="15" text-anchor="start" style="fill:var(--warn)">(5, 0)</text><text x="256.0" y="157.0" font-size="14" text-anchor="start" style="fill:var(--muted)">几号桌</text><text x="306.0" y="157.0" font-size="15" text-anchor="start" style="fill:var(--warn)">(1.85, 1.28)</text><rect x="244.0" y="176.0" width="230.0" height="160.0" rx="8" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="256.0" y="200.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">打折 + 先减再写</text><text x="256.0" y="221.0" font-size="14" text-anchor="start" style="fill:var(--muted)">Gated DeltaNet、KDA</text><line x1="256.0" y1="260.0" x2="372.0" y2="260.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="314.0" y1="234.0" x2="314.0" y2="286.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="256.0" y="234.0" width="116.0" height="52.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="285.0" y="251.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">5</text><text x="343.0" y="251.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><text x="285.0" y="277.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">−1.17</text><text x="343.0" y="277.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">1.44</text><text x="256.0" y="308.0" font-size="14" text-anchor="start" style="fill:var(--muted)">几楼</text><text x="292.0" y="308.0" font-size="15" text-anchor="start" style="fill:var(--warn)">(5, 0)</text><text x="256.0" y="327.0" font-size="14" text-anchor="start" style="fill:var(--muted)">几号桌</text><text x="306.0" y="327.0" font-size="15" text-anchor="start" style="fill:var(--warn)">(2.07, 1.15)</text>
</svg>
<figcaption>图 13　同样三条、四种写法，写完以后的本子和两个问题读出的数。正确答案是 (5, 0) 和 (0, 2)。下面一排每写一条先整本乘 0.9。</figcaption>
</figure>

看「几楼」那一行。只加不减是 8；打折以后，旧的 3 被乘了两次 0.9，只剩 $3 \times 0.81 = 2.43$，加上新的 5 是 7.43，好一点，还是没擦干净。右边两种先减了旧值，都是准确的 5。

模型卡上常见的几个名字，就在这四格里：

- **Lightning Attention**（MiniMax-Text-01）和 RetNet：打折、只加，每一步的折扣是固定的。
- **Mamba-2**（Nemotron 3）：打折、只加，折扣由当前 token 决定。它出自另一条线，叫状态空间模型，自己有一套推导；写成「本子怎么更新」，和这里是同一族，差别就在没有先减旧值这一步。
- **Gated DeltaNet**（Qwen3.5、Qwen4）：打折、先减再写，每个头的本子用一个折扣。
- **KDA**（Kimi K3、GLM-5.3-Flash）：同上，每一行各有各的折扣。

## 第九步：一个本子能记多少条

本子的大小是固定的，长度却没有上限，总有装不下的时候。

第六步的「停一下」说过，$k$ 有 $d$ 维，最多只有 $d$ 个互相垂直的方向。真实的 $k$ 也不会恰好互相垂直。所以这里直接试：每条都用一个随机的新 $k$，写 $N$ 条，再挨个问一遍。

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="写的条数接近维数以后，读对的比例很快往下掉">
<line x1="70.0" y1="206.0" x2="418.0" y2="206.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="211.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="70.0" y1="162.0" x2="418.0" y2="162.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="167.0" font-size="15" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="70.0" y1="118.0" x2="418.0" y2="118.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="123.0" font-size="15" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="70.0" y1="74.0" x2="418.0" y2="74.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="70.0" y1="30.0" x2="418.0" y2="30.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="35.0" font-size="15" text-anchor="end" style="fill:var(--muted)">100%</text><text x="70.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4</text><text x="128.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><text x="186.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">16</text><text x="244.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">32</text><text x="302.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">64</text><text x="360.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">128</text><text x="418.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">256</text><text x="418.0" y="252.0" font-size="15" text-anchor="end" style="fill:var(--muted)">写了几条，每条都是新的</text><line x1="70.0" y1="188.4" x2="418.0" y2="188.4" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:4 5;fill:none"/><text x="76.0" y="181.4" font-size="15" text-anchor="start" style="fill:var(--muted)">瞎猜 10%</text><polyline points="70.0,30.0 128.0,30.9 186.0,36.5 244.0,68.5 302.0,112.9 360.0,150.7 418.0,167.7" style="stroke:var(--muted);stroke-width:2.8;fill:none"/><circle cx="70.0" cy="30.0" r="3.4" style="fill:var(--muted)"/><circle cx="128.0" cy="30.9" r="3.4" style="fill:var(--muted)"/><circle cx="186.0" cy="36.5" r="3.4" style="fill:var(--muted)"/><circle cx="244.0" cy="68.5" r="3.4" style="fill:var(--muted)"/><circle cx="302.0" cy="112.9" r="3.4" style="fill:var(--muted)"/><circle cx="360.0" cy="150.7" r="3.4" style="fill:var(--muted)"/><circle cx="418.0" cy="167.7" r="3.4" style="fill:var(--muted)"/><text x="426.0" y="172.7" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">32 维</text><polyline points="70.0,30.0 128.0,30.0 186.0,30.4 244.0,33.1 302.0,64.8 360.0,115.2 418.0,146.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><circle cx="70.0" cy="30.0" r="3.4" style="fill:var(--ok)"/><circle cx="128.0" cy="30.0" r="3.4" style="fill:var(--ok)"/><circle cx="186.0" cy="30.4" r="3.4" style="fill:var(--ok)"/><circle cx="244.0" cy="33.1" r="3.4" style="fill:var(--ok)"/><circle cx="302.0" cy="64.8" r="3.4" style="fill:var(--ok)"/><circle cx="360.0" cy="115.2" r="3.4" style="fill:var(--ok)"/><circle cx="418.0" cy="146.2" r="3.4" style="fill:var(--ok)"/><text x="426.0" y="151.2" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">64 维</text><polyline points="70.0,30.0 128.0,30.0 186.0,30.0 244.0,30.0 302.0,34.8 360.0,62.7 418.0,113.4" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><circle cx="70.0" cy="30.0" r="3.4" style="fill:var(--accent)"/><circle cx="128.0" cy="30.0" r="3.4" style="fill:var(--accent)"/><circle cx="186.0" cy="30.0" r="3.4" style="fill:var(--accent)"/><circle cx="244.0" cy="30.0" r="3.4" style="fill:var(--accent)"/><circle cx="302.0" cy="34.8" r="3.4" style="fill:var(--accent)"/><circle cx="360.0" cy="62.7" r="3.4" style="fill:var(--accent)"/><circle cx="418.0" cy="113.4" r="3.4" style="fill:var(--accent)"/><text x="426.0" y="118.4" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">128 维</text>
</svg>
<figcaption>图 14　k 有几维，本子就有几行。每条都用一个随机的新 k，写完以后挨个问，平均读对几成（先减再写，v 是 0 到 9 里的一个数字）。</figcaption>
</figure>

三条线的形状差不多，只是错开了位置。写的条数是维数的一半时，还能读对 96% 到 98%；和维数一样多时，剩 78% 到 81%；是维数的两倍时，只有一半上下。

这里有一处和第五步相反。每条都是新的、没有人改口时，只加不减反而记得多一些：32 维写 128 条，它读对 53%，先减再写是 32%。因为没有旧值要改，「减旧值」减掉的只是别人漏过来的，而每减一次，都会碰一下更早写的内容。所以 delta 规则的长处是改得准，不是装得多。（这是随机数据里的结果。真实的 $k$ 是训练出来的，能不能排得更开，要看模型。）

真实的模型也绕不开。Gated DeltaNet 的论文训了几个 13 亿参数的模型，每一层都用本子，一层全看的都没有，然后把一个数字藏在长文章里让它们找，对的比例是（长文章用的是真实的随笔）：

| 文章长度 | DeltaNet | Mamba-2 | Gated DeltaNet |
| --- | --- | --- | --- |
| 1K | 98.4% | 99.4% | 100.0% |
| 2K | 45.6% | 98.8% | 99.8% |
| 4K | 18.6% | 56.2% | 92.2% |
| 8K | 14.4% | 17.0% | 29.6% |

DeltaNet 没有遗忘门，文章里的闲话全堆在本子里，2K 就掉下来了。Mamba-2 会忘，但写之前不减旧值，撑到 4K 也掉了。两样都有的 Gated DeltaNet 撑得最久，可到 8K 还是只对三成。换更新规则，只能把这个点往后推。

同一张表里还有一道更简单的题：周围的文字换成同样几句话来回重复，没什么新东西要记。这时没有遗忘门的 DeltaNet 到 8K 还能对 98.8%，带遗忘门的反而低一些，是 91.8%。可见压垮本子的不是长度本身，是往里塞的东西太多；没有东西要忘的时候，遗忘门反倒会误伤。

## 第十步：隔几层，留一层全看

于是有了混合架构：大多数层用本子，每隔几层放一层照样留底稿的注意力。最常见的是 3 比 1，四层一组。

<figure class="fig">
<svg viewBox="0 0 480 196" role="img" aria-label="四层一组，三层用本子，一层留全部底稿">
<text x="62.0" y="36.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">第 4 层</text><rect x="76.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="76.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="97.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="97.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="118.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="118.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="139.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="139.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="160.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="160.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="181.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="181.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="202.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="202.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="223.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="223.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="244.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="244.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="265.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="265.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="286.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="286.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><rect x="307.0" y="16.0" width="17.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="307.0" y="32.0" width="17.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><text x="340.0" y="36.0" font-size="15" text-anchor="start" style="fill:var(--fg)">底稿，越写越多</text><text x="62.0" y="82.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 3 层</text><line x1="76.0" y1="76.5" x2="108.0" y2="76.5" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="92.0" y1="61.0" x2="92.0" y2="92.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="76.0" y="61.0" width="32.0" height="31.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="84.0" y="74.3" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="100.0" y="74.3" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="84.0" y="89.8" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="100.0" y="89.8" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="124.0" y="82.0" font-size="15" text-anchor="start" style="fill:var(--muted)">本子，大小不变</text><text x="62.0" y="128.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 2 层</text><line x1="76.0" y1="122.5" x2="108.0" y2="122.5" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="92.0" y1="107.0" x2="92.0" y2="138.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="76.0" y="107.0" width="32.0" height="31.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="84.0" y="120.3" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="100.0" y="120.3" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="84.0" y="135.8" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="100.0" y="135.8" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="124.0" y="128.0" font-size="15" text-anchor="start" style="fill:var(--muted)">本子，大小不变</text><text x="62.0" y="174.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 1 层</text><line x1="76.0" y1="168.5" x2="108.0" y2="168.5" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="92.0" y1="153.0" x2="92.0" y2="184.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="76.0" y="153.0" width="32.0" height="31.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="84.0" y="166.3" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="100.0" y="166.3" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="84.0" y="181.8" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="100.0" y="181.8" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="124.0" y="174.0" font-size="15" text-anchor="start" style="fill:var(--muted)">本子，大小不变</text>
</svg>
<figcaption>图 15　写到第 12 个 token 时，四层手里各有什么。下面三层各一个本子，第 4 层把 12 份 k、v 都留着。</figcaption>
</figure>

用第九步那种随机的数字试一下。本子先减再写，每条打 0.95 折；全看的那一层留着底稿，用 softmax 去找。四层读出来的加在一起作答（真实的模型里，每一层的结果也是一层层加到同一个向量上的）。写 128 条，挑一条来问，看它后面又写了多少条：

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="四层都是本子时，早写的内容读不回来；换一层全看以后都找得回来">
<line x1="70.0" y1="206.0" x2="420.0" y2="206.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="211.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="70.0" y1="162.0" x2="420.0" y2="162.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="167.0" font-size="15" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="70.0" y1="118.0" x2="420.0" y2="118.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="123.0" font-size="15" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="70.0" y1="74.0" x2="420.0" y2="74.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="70.0" y1="30.0" x2="420.0" y2="30.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="62.0" y="35.0" font-size="15" text-anchor="end" style="fill:var(--muted)">100%</text><text x="70.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="120.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2</text><text x="170.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4</text><text x="220.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><text x="270.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">16</text><text x="320.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">32</text><text x="370.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">64</text><text x="420.0" y="228.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">127</text><text x="420.0" y="252.0" font-size="15" text-anchor="end" style="fill:var(--muted)">问的那条，后面又写了几条</text><line x1="70.0" y1="188.4" x2="420.0" y2="188.4" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:4 5;fill:none"/><text x="76.0" y="181.4" font-size="15" text-anchor="start" style="fill:var(--muted)">瞎猜 10%</text><polyline points="70.0,30.0 120.0,30.0 170.0,30.0 220.0,30.0 270.0,45.8 320.0,150.6 370.0,185.8 420.0,187.1" style="stroke:var(--muted);stroke-width:2.8;fill:none"/><circle cx="70.0" cy="30.0" r="3.6" style="fill:var(--muted)"/><circle cx="120.0" cy="30.0" r="3.6" style="fill:var(--muted)"/><circle cx="170.0" cy="30.0" r="3.6" style="fill:var(--muted)"/><circle cx="220.0" cy="30.0" r="3.6" style="fill:var(--muted)"/><circle cx="270.0" cy="45.8" r="3.6" style="fill:var(--muted)"/><circle cx="320.0" cy="150.6" r="3.6" style="fill:var(--muted)"/><circle cx="370.0" cy="185.8" r="3.6" style="fill:var(--muted)"/><circle cx="420.0" cy="187.1" r="3.6" style="fill:var(--muted)"/><polyline points="70.0,30.0 120.0,30.0 170.0,30.0 220.0,30.0 270.0,30.0 320.0,34.0 370.0,37.0 420.0,37.9" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><circle cx="70.0" cy="30.0" r="3.6" style="fill:var(--accent)"/><circle cx="120.0" cy="30.0" r="3.6" style="fill:var(--accent)"/><circle cx="170.0" cy="30.0" r="3.6" style="fill:var(--accent)"/><circle cx="220.0" cy="30.0" r="3.6" style="fill:var(--accent)"/><circle cx="270.0" cy="30.0" r="3.6" style="fill:var(--accent)"/><circle cx="320.0" cy="34.0" r="3.6" style="fill:var(--accent)"/><circle cx="370.0" cy="37.0" r="3.6" style="fill:var(--accent)"/><circle cx="420.0" cy="37.9" r="3.6" style="fill:var(--accent)"/><text x="206.0" y="132.1" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">4 层都是本子</text><text x="420.0" y="20.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">3 层本子 + 1 层全看</text>
</svg>
<figcaption>图 16　128 条里挑一条来问，四层读出来的加在一起作答（示意：32 维，α = 0.95，每层的 k 各自随机，平均 400 次）。</figcaption>
</figure>

后面只写了几条的，本子自己就够了，两条线都是 100%。隔了 32 条，四层都是本子时只对 32%，换一层全看是 98%。最早的那条，前者是 11%，和瞎猜一样，后者还有 96%。

两种层正好分工：本子管最近的内容和不断在变的状态，全看的那一层管从很远的地方把原话找回来。

### 能省多少

拿 Kimi Linear 48B 算一遍（2025 年，KDA 就是在它上面提出来的）。它有 27 层，20 层用本子，7 层全看。

- 全看的层用 MLA（KV Cache 那一讲），每个 token 存 $512 + 64 = 576$ 个数。
- 用本子的层有 32 个头，每头 $128 \times 128$，一层是 $32 \times 16{,}384 = 524{,}288$ 个数。

读满 128K：

$$
\begin{aligned}
\text{27 层全看：}\ & 27 \times 576 \times 131{,}072 \\
&= 2{,}038{,}431{,}744 \\[6pt]
\text{混着排：}\ & 7 \times 576 \times 131{,}072 \\
&\quad + 20 \times 524{,}288 \\
&= 528{,}482{,}304 \\
&\quad + 10{,}485{,}760 \\
&= 538{,}968{,}064
\end{aligned}
$$

只剩 $26.4\%$。每个数按 2 字节算，是从 4.08 GB 变成 1.08 GB（按公开配置推算）。

看混着排的那一行：20 层本子加起来只占一个零头，剩下的几乎全是那 7 层底稿。所以长度很长时，剩下的比例就是全看的层占几分之几。3 比 1 是四分之一，和论文摘要里说的「KV cache 最多少 75%」对得上。

短的时候没有这么划算。一层本子有 524,288 个数，抵得上全看的一层存 $524{,}288 \div 576 \approx 910$ 个 token。只读 1K 个 token，还剩 91.8%，几乎没省；读到 8K，剩 34.2%；到 128K 以后，才接近四分之一。

<details class="pause"><summary>停一下：把比例从 3 比 1 改成 7 比 1，读很长的时候，KV cache 剩几分之几？为什么不干脆这么做？</summary>

8 层里只有 1 层留底稿，剩八分之一，比四分之一又省一半。

不这么做，是因为全看的层越少，去远处找原话的路就越窄。到底少到几层才开始变差，只能靠训练对照实验来试，下面就是一组。

</details>

### 质量掉了没有

Kimi 的团队先在一个 16 层的小一些的模型上，用同样的算力训了几种比例，看困惑度（预测下一个 token 有多拿不准，越低越好）：

| 本子层 : 全看层 | 验证集困惑度 |
| --- | --- |
| 全部全看 | 5.77 |
| 1 : 1 | 5.66 |
| 3 : 1 | **5.65** |
| 7 : 1 | 5.70 |
| 15 : 1 | 5.82 |

3 比 1 最好，连每层都全看的也比不过它；再往上加本子，就开始变差。

困惑度是平均数，看不出远处的线索丢没丢，这一点上一讲说过。所以他们又用 48B 的模型考了长文本，对照的是同样规模、每层都全看的模型。RULER（上一讲见过，一套专门考长文本的题）在 128K 长度，全看是 81.3 分，Kimi Linear 是 84.3 分。八项长文本测试平均，是 52.2 对 54.5，其中五项是 Kimi Linear 更高，三项是全看的更高。

速度上，摘要给的是「1M 长度时，写字最多快约 6 倍」。正文里说明，这是理论值：省下来的显存可以拿去同时多服务一些人，把这一份也算进去才有这么多。一次只服务一个人时，实测是 2 倍多。

## 第十一步：训练时怎么并行

还有一个问题没有说。留底稿的注意力，所有 token 可以同时算，预训练一次读进成千上万个 token，靠的就是这一点。本子却是写完一条才能写下一条，这样排队，GPU 大半时间都闲着。

麻烦主要出在旧值上：要算第 3 条的差，得先读旧值；要读旧值，得等前两条写完。

办法是：**差可以不翻本子，只用 $k$ 之间的点积算出来。** 这一步里下标换个意思，表示第几条：第 $i$ 条的键是 $k_i$，真正写进去的差是 $u_i$。第三步说过，「读本子」等于「对写进去的每一条打分再相加」。所以第 $i$ 条的旧值，就是前面每个 $u_j$ 乘上 $k_i \cdot k_j$，再加起来。

三条之间的点积是：第 2 条对第 1 条 0.6，第 3 条对第 1 条 1，第 3 条对第 2 条 0.6。于是：

$$
\begin{aligned}
u_1 &= (3,\ 0) \\[4pt]
u_2 &= (0,\ 2) - 0.6 \times (3,\ 0) \\
&= (-1.8,\ 2) \\[4pt]
u_3 &= (5,\ 0) - 1 \times (3,\ 0) \\
&\quad - 0.6 \times (-1.8,\ 2) \\
&= (5 - 3 + 1.08,\ \ 0 - 1.2) \\
&= (3.08,\ -1.2)
\end{aligned}
$$

和第五步逐条翻本子算出来的一模一样，这次一次本子都没翻。所有点积可以同时算好。剩下的就是「每个 $u$ 等于自己的 $v$，减去前面几个 $u$ 的若干倍」，这是一个小方程组，可以整块一起解。主要的计算都变成了矩阵乘法，正是 GPU 最擅长的。（加上遗忘门，只是多乘几个折扣，做法不变。）

但点积是两两之间的，$n$ 个 token 又会回到 $n^2$。所以折中一下，把长文章切成小块：**块内两两算，块与块之间只递一个本子**。从第 2 块起，每条的旧值多一项：用它的 $k$ 去读一遍递进来的那个本子。这个本子在整块里不变，所以这一步也能整块同时读。

<figure class="fig">
<svg viewBox="0 0 480 220" role="img" aria-label="12 个 token 分成 3 块，块内一次算完，块之间只传一个本子">
<text x="108.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第 1 块</text><rect x="75.0" y="35.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="92.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="109.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="126.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="75.0" y="52.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="92.0" y="52.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="109.5" y="52.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="126.5" y="52.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="75.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="92.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="109.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="126.5" y="69.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="75.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="92.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="109.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="126.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><line x1="108.0" y1="108.0" x2="108.0" y2="128.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M108.0 136.0 L103.9 126.9 L112.1 126.9 z" style="fill:var(--muted)"/><text x="108.0" y="206.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1 – 4</text><text x="250.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第 2 块</text><rect x="217.0" y="35.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="234.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="251.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="268.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="217.0" y="52.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="234.0" y="52.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="251.5" y="52.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="268.5" y="52.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="217.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="234.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="251.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="268.5" y="69.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="217.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="234.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="251.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="268.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><line x1="250.0" y1="108.0" x2="250.0" y2="128.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M250.0 136.0 L245.9 126.9 L254.1 126.9 z" style="fill:var(--muted)"/><text x="250.0" y="206.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">5 – 8</text><text x="392.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第 3 块</text><rect x="359.0" y="35.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="376.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="393.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="410.5" y="35.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="359.0" y="52.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="376.0" y="52.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="393.5" y="52.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="410.5" y="52.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="359.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="376.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="393.0" y="69.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="410.5" y="69.5" width="14.0" height="14.0" rx="2" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="359.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="376.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="393.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><rect x="410.0" y="86.0" width="15.0" height="15.0" rx="2" style="fill:var(--ok);fill-opacity:0.6"/><line x1="392.0" y1="108.0" x2="392.0" y2="128.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M392.0 136.0 L387.9 126.9 L396.1 126.9 z" style="fill:var(--muted)"/><text x="392.0" y="206.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">9 – 12</text><line x1="14.0" y1="159.0" x2="48.0" y2="159.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="31.0" y1="142.0" x2="31.0" y2="176.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="14.0" y="142.0" width="34.0" height="34.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="22.5" y="156.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="39.5" y="156.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="22.5" y="173.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="39.5" y="173.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><line x1="52.0" y1="159.0" x2="79.0" y2="159.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M87.0 159.0 L77.9 163.1 L77.9 154.9 z" style="fill:var(--accent)"/><line x1="91.0" y1="159.0" x2="125.0" y2="159.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="108.0" y1="142.0" x2="108.0" y2="176.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="91.0" y="142.0" width="34.0" height="34.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="99.5" y="156.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="116.5" y="156.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="99.5" y="173.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="116.5" y="173.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><line x1="129.0" y1="159.0" x2="221.0" y2="159.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M229.0 159.0 L219.9 163.1 L219.9 154.9 z" style="fill:var(--accent)"/><line x1="233.0" y1="159.0" x2="267.0" y2="159.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="250.0" y1="142.0" x2="250.0" y2="176.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="233.0" y="142.0" width="34.0" height="34.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="241.5" y="156.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="258.5" y="156.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="241.5" y="173.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="258.5" y="173.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><line x1="271.0" y1="159.0" x2="363.0" y2="159.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M371.0 159.0 L361.9 163.1 L361.9 154.9 z" style="fill:var(--accent)"/><line x1="375.0" y1="159.0" x2="409.0" y2="159.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="392.0" y1="142.0" x2="392.0" y2="176.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="375.0" y="142.0" width="34.0" height="34.0" rx="4" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="383.5" y="156.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="400.5" y="156.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="383.5" y="173.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="400.5" y="173.1" font-size="16" text-anchor="middle" style="fill:var(--fg)"></text><text x="31.0" y="206.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">空的</text>
</svg>
<figcaption>图 17　12 个 token 分成 3 块。绿格子是块内要两两算的，可以同时算；块与块之间只递一个本子（蓝箭头）。</figcaption>
</figure>

12 个 token 全看是 78 对。切成 3 块、每块 4 个，每块 $4 \times 5 \div 2 = 10$ 对，一共 30 对，再加上递两次本子、每个 token 读一次递进来的本子。块的大小是固定的，所以长度翻倍，块数翻倍，总量也只翻倍。Kimi Linear 用的是每块 64 个 token。

写字的时候本来就是一个一个来，用不着切块，直接照第五步更新本子就行。

## 第十二步：谁在用，谁没用

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="七个公开模型里本子层与其余层的层数">
<text x="150.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">本子</text><text x="438.0" y="20.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">全看</text><text x="396.0" y="20.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">挑着看</text><text x="142.0" y="50.0" font-size="15" text-anchor="end" style="fill:var(--fg)">MiniMax-Text-01</text><rect x="150.0" y="34.0" width="251.0" height="22.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="403.0" y="34.0" width="35.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.75"/><text x="158" y="50" font-size="15" font-weight="600" style="fill:var(--paper)">70 层</text><text x="446.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--fg)">10</text><text x="142.0" y="84.0" font-size="15" text-anchor="end" style="fill:var(--fg)">Kimi Linear 48B</text><rect x="150.0" y="68.0" width="212.3" height="22.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="364.3" y="68.0" width="73.7" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.75"/><text x="158" y="84" font-size="15" font-weight="600" style="fill:var(--paper)">20 层</text><text x="446.0" y="84.0" font-size="15" text-anchor="start" style="fill:var(--fg)">7</text><text x="142.0" y="118.0" font-size="15" text-anchor="end" style="fill:var(--fg)">Nemotron 3 Nano</text><rect x="150.0" y="102.0" width="227.4" height="22.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="379.4" y="102.0" width="58.6" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.75"/><text x="158" y="118" font-size="15" font-weight="600" style="fill:var(--paper)">23 层</text><text x="446.0" y="118.0" font-size="15" text-anchor="start" style="fill:var(--fg)">6</text><text x="142.0" y="152.0" font-size="15" text-anchor="end" style="fill:var(--fg)">Qwen3.5-397B</text><rect x="150.0" y="136.0" width="215.0" height="22.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="367.0" y="136.0" width="71.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.75"/><text x="158" y="152" font-size="15" font-weight="600" style="fill:var(--paper)">45 层</text><text x="446.0" y="152.0" font-size="15" text-anchor="start" style="fill:var(--fg)">15</text><text x="142.0" y="186.0" font-size="15" text-anchor="end" style="fill:var(--fg)">Kimi K3</text><rect x="150.0" y="170.0" width="212.7" height="22.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="364.7" y="170.0" width="73.3" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.75"/><text x="158" y="186" font-size="15" font-weight="600" style="fill:var(--paper)">69 层</text><text x="446.0" y="186.0" font-size="15" text-anchor="start" style="fill:var(--fg)">24</text><text x="142.0" y="220.0" font-size="15" text-anchor="end" style="fill:var(--fg)">GLM-5.3-Flash</text><rect x="150.0" y="204.0" width="216.6" height="22.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="368.6" y="204.0" width="69.4" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="158" y="220" font-size="15" font-weight="600" style="fill:var(--paper)">34 层</text><text x="446.0" y="220.0" font-size="15" text-anchor="start" style="fill:var(--fg)">11</text><text x="142.0" y="254.0" font-size="15" text-anchor="end" style="fill:var(--fg)">Qwen4-35B-A3B</text><rect x="150.0" y="238.0" width="215.0" height="22.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="367.0" y="238.0" width="71.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="158" y="254" font-size="15" font-weight="600" style="fill:var(--paper)">30 层</text><text x="446.0" y="254.0" font-size="15" text-anchor="start" style="fill:var(--fg)">10</text>
</svg>
<figcaption>图 18　按时间从早到晚。蓝色是用本子的层，右边是另外那几层：灰色把每个 token 都看一遍，绿色只挑一部分看（上一讲的办法）。右边的数是它的层数。</figcaption>
</figure>

（层数取自各模型公开的 config.json。Nemotron 3 把专家层单独算一层，这里只数了 23 层 Mamba-2 和 6 层注意力。）

几家的比例都落在 3 比 1 附近，只有早期的 MiniMax-Text-01 用到 7 比 1。最近的两个，GLM-5.3-Flash 和 Qwen4，把剩下那几层也换成了上一讲的稀疏注意力：两种省法一起用。Kimi K3 则在最后又单独加了一层全看，保证最后一层一定看得到所有 token。

**也有人走了回头路。** 图里最早的是 MiniMax-Text-01。可同一家后来的 M2（2025 年 10 月）每一层都改回了全看，报告里写了两条理由：

- **差距很难测出来。** 做 Text-01 时，混合架构在 MMLU、MATH 这些常用的考试上和全看打平；规模再大，才发现要连着推几步的题明显变差。
- **配套的软件不成熟。** 本子对存储的精度更敏感，压到低位数容易坏；相同开头只算一次的 prefix caching 也缺少现成的支持。

第二条和本子的脾气有关。留底稿时，想退回到第 1,000 个 token，把后面的扔掉就行。本子只有最新的一版，前面的已经揉进去了，退不回去，只能事先存几份快照。多轮对话和 Agent 每一轮都带着同样的开头，最需要的恰好就是「从中间接着算」。Kimi K3 的报告专门写了怎么解决：快照只存在少数几个位置，一般是一轮对话结束的地方。

再后来的 MiniMax-M3（2026 年 6 月）也没有回到本子，从它的 config.json 看，60 层里有 57 层是按块挑着看。上一讲的 DeepSeek-V4 走的也是这条路。

所以到 2026 年底，两条路都有很强的模型在走，还说不上谁赢了。能说准的是，图里没有一个只用本子，都留着几层能直接看到底稿的注意力。

## 实验里讲了什么

1. **读写机。** 三条消息一条条写进 2 × 2 的本子，换规则、改 $\alpha$ 和 $\beta$、转动桌号的 $k$，看两个问题读出几。
2. **对账。** 同一组随机数，按两种次序各算一遍，看结果差多少、乘法差几倍；再把 softmax 加回去，看还对不对得上。
3. **塞爆本子。** 一直往里写，看还能读对几成；再换成反复改口，两种规则谁高谁低会反过来。
4. **遗忘门。** 拖 $\alpha$，看越早写的内容怎么消失，近处的又清楚了多少。
5. **大小。** 选一个公开模型，把长度从 1K 拖到 1M，看底稿和本子各占多少。
6. **混合。** 四层里放几层全看，看多早的内容还找得回来，要付多少显存。

## 和前后两讲的关系

KV Cache 那一讲把每份 $k$、$v$ 压小，上一讲少看几份、少留几份，这一讲干脆不留，换成一个固定大小的本子。三种办法可以叠在一起用：GLM-5.3-Flash 就是本子、稀疏注意力和 MLA 都有。

长上下文怎么省，先讲到这里。下一讲回到模型本身，看它的参数怎么从 16 位压到 4 位。

## 延伸阅读

- Katharopoulos et al., *Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention* (ICML 2020)
- Schlag et al., *Linear Transformers Are Secretly Fast Weight Programmers* (ICML 2021)，把 delta 规则用到线性注意力上
- Yang et al., *Parallelizing Linear Transformers with the Delta Rule over Sequence Length* (NeurIPS 2024)
- Yang et al., *Gated Delta Networks: Improving Mamba2 with Delta Rule* (ICLR 2025)，藏数字的对照在表 2
- Kimi Team, *Kimi Linear: An Expressive, Efficient Attention Architecture* (2025)，比例的对照在表 1，各种更新规则在表 7
- Kimi Team, *Kimi K3: Open Frontier Intelligence* (2026)，混合注意力在 2.1 节，快照在 5.4.1 节
- NVIDIA, *NVIDIA Nemotron 3: Efficient and Open Intelligence* (2025)
- MiniMax, *MiniMax-M2* (2026)，为什么回到全看在 2.2.2 节
