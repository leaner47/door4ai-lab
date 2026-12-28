---
title: "Token 是什么：一句话是怎么进出大模型的"
description: "用四个英文词亲手跑一遍 BPE：数相邻对、合并、再数，学到四条规则，再拿它们切一个没见过的词。然后跟着「小猫坐在」四个字走完全程：12 个字节，3 个 token，查表、32 层、打分、温度与 top-p、抽出一个、接回去。每个编号和参数量都是真算的，七个可交互实验。"
pubDate: 2026-10-15
updatedDate: 2026-12-28
tags: ["入门", "token", "分词", "BPE", "推理流程", "采样"]
lab: /labs/tokenizer-llm/
series: ai-mastery
order: 4
---

<!-- 本文由 labs-src/tokenizer-llm/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

大模型看不见文字，只看得见一串整数。**分词器**先把文字切成一块一块的 **token**，每块换成词表里的一个编号；模型读进这串编号，给「下一个 token 是谁」的每个候选打分；按分数抽出一个，接到后面，再来一遍。你看到的回答，就是这样一个 token 一个 token 写出来的。

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="文字切成编号，进模型，得到概率，抽出一个 token，接回文字后面，循环">
<text x="66.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">文字</text>
<rect x="8.0" y="30.0" width="116.0" height="42.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="66.0" y="57.3" font-size="18" text-anchor="middle" style="fill:var(--fg)">小猫坐在</text>
<line x1="130.0" y1="51.0" x2="198.8" y2="51.0" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M206.0 51.0 L197.8 54.7 L197.8 47.3 z" style="fill:var(--muted)"/>
<text x="168.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">切开</text>
<text x="342.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">token 编号</text>
<rect x="212.0" y="30.0" width="260.0" height="42.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="342.0" y="57.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">31809　108429　127386</text>
<line x1="342.0" y1="76.0" x2="342.0" y2="104.8" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M342.0 112.0 L338.3 103.8 L345.7 103.8 z" style="fill:var(--muted)"/>
<rect x="212.0" y="116.0" width="260.0" height="46.0" rx="5" style="stroke:var(--fg);stroke-width:2;fill:none"/>
<text x="342.0" y="145.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">模型（Llama-3-8B）</text>
<line x1="342.0" y1="166.0" x2="342.0" y2="194.8" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M342.0 202.0 L338.3 193.8 L345.7 193.8 z" style="fill:var(--muted)"/>
<text x="352.0" y="190.0" font-size="14" text-anchor="start" style="fill:var(--muted)">打分，变成概率</text>
<rect x="212.0" y="206.0" width="260.0" height="42.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="342.0" y="233.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">地 43%　床 26%　窗 16%　…</text>
<line x1="206.0" y1="227.0" x2="137.2" y2="227.0" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M130.0 227.0 L138.2 223.3 L138.2 230.7 z" style="fill:var(--muted)"/>
<text x="168.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">抽一个</text>
<rect x="8.0" y="206.0" width="116.0" height="42.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="8.0" y="206.0" width="116.0" height="42.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="66.0" y="233.3" font-size="18" text-anchor="middle" style="fill:var(--warn)">地</text>
<line x1="66.0" y1="202.0" x2="66.0" y2="85.2" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<path d="M66.0 78.0 L69.7 86.2 L62.3 86.2 z" style="fill:var(--warn)"/>
<text x="76.0" y="145.0" font-size="14" text-anchor="start" style="fill:var(--warn)">接到后面，再来</text>
</svg>
<figcaption>图 1　一圈只写出一个 token。token 编号是真实的，概率是示意数字，橙色是这一圈新写出来的。</figcaption>
</figure>

这一讲把这一圈从头走到尾，分两半：

- **前半讲编号从哪来。** 用四个英文词 low、lower、newest、widest，亲手训练一个很小的分词器。
- **后半讲编号进了模型以后。** 跟着「小猫坐在」四个字走进 Llama-3-8B。选它是因为它的词表和结构都是公开的，每个数都能自己核对。

## 文字要先变成编号

硬件那一讲说过，模型做的事只有乘法和加法。「猫」没法乘，也没法加，所以文字进模型之前要先换成数。

办法是编号：准备一张表，每一项对应一个整数，这张表叫**词表**。难的是决定表里的一项有多大。

**一项一个词？** 词是收不完的。人名、新词、拼错的词，表里没有，就没有编号可用。

**一项一个字母？** 26 个字母能拼出所有英文词，不会漏。但是 newest 一个词就占 6 个位置，文章会变得很长。硬件那一讲算过，模型每往外写一个 token，就要把参数从头读一遍，所以切得越碎，要读的遍数越多，越慢。

**折中：常见的片段合成一项，少见的词用几个片段拼。** 词表里的一项，就叫一个 **token**；把文字切成 token 的程序，叫**分词器**。

那么哪些片段算「常见」？数出来就知道了。这个数的办法叫 **BPE**（Byte Pair Encoding，字节对编码），今天的大模型大多用它或它的变体。它的训练只有一个动作，反复做：**数一数哪两块最常挨在一起，把它们合成一块。**

## 第一次合并：数相邻的两块

先准备一份小语料（语料就是训练用的文字）。假设我们数过一篇很短的文章，里面只有四种词：

| 词 | 出现次数 |
| --- | --- |
| low | 5 |
| lower | 2 |
| newest | 6 |
| widest | 3 |

这组词和次数是 BPE 用于分词的那篇论文（Sennrich 等，2016）里的教学例子。（论文还在每个词的末尾加了一个「词到此为止」的记号，这里省掉，数起来更清楚。）

一开始，每个字母自己是一块。low 有 3 块，出现 5 次，一共占 $3 \times 5 = 15$ 块。四个词加起来：

$$
\begin{aligned}
&3 \times 5 + 5 \times 2 + 6 \times 6 + 6 \times 3 \\
&= 15 + 10 + 36 + 18 = 79
\end{aligned}
$$

词表里现在是出现过的 10 个字母：d、e、i、l、n、o、r、s、t、w。

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="四个词拆成字母，e 和 s 相邻的两处用虚线框出">
<text x="8.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">词 × 次数</text>
<text x="112.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">切分</text>
<text x="472.0" y="18.0" font-size="14" text-anchor="end" style="fill:var(--muted)">块数 × 次数</text>
<text x="8.0" y="51.0" font-size="16" text-anchor="start" style="fill:var(--fg)">low ×5</text>
<rect x="112.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="144.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="176.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<text x="472.0" y="51.0" font-size="16" text-anchor="end" style="fill:var(--fg)">3 × 5 = 15</text>
<text x="8.0" y="93.0" font-size="16" text-anchor="start" style="fill:var(--fg)">lower ×2</text>
<rect x="112.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="144.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="176.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="208.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="221.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="240.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="253.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">r</text>
<text x="472.0" y="93.0" font-size="16" text-anchor="end" style="fill:var(--fg)">5 × 2 = 10</text>
<text x="8.0" y="135.0" font-size="16" text-anchor="start" style="fill:var(--fg)">newest ×6</text>
<rect x="112.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">n</text>
<rect x="144.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="176.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="208.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="221.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="240.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="253.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">s</text>
<rect x="272.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="285.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">t</text>
<rect x="205.0" y="110.0" width="65.0" height="38.0" rx="7" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:5 3;fill:none"/>
<text x="472.0" y="135.0" font-size="16" text-anchor="end" style="fill:var(--fg)">6 × 6 = 36</text>
<text x="8.0" y="177.0" font-size="16" text-anchor="start" style="fill:var(--fg)">widest ×3</text>
<rect x="112.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="144.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">i</text>
<rect x="176.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">d</text>
<rect x="208.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="221.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="240.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="253.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">s</text>
<rect x="272.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="285.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">t</text>
<rect x="205.0" y="152.0" width="65.0" height="38.0" rx="7" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:5 3;fill:none"/>
<text x="472.0" y="177.0" font-size="16" text-anchor="end" style="fill:var(--fg)">6 × 3 = 18</text>
<text x="472.0" y="216.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">合计 79</text>
</svg>
<figcaption>图 2　起点：每个字母一块。橙色虚线框是马上要合并的 e + s。</figcaption>
</figure>

现在数相邻的两块。从左到右看每个词，每两块挨着的算一对（只在一个词里面数，不跨到下一个词）；这个词出现几次，这一对就记几次。拿 e + s 来说：

- newest 里有一处 e 挨着 s，newest 出现 6 次，记 6 次。
- widest 里也有一处，widest 出现 3 次，记 3 次。
- low 和 lower 里没有。

合计 $6 + 3 = 9$ 次。所有的对都这样数：

| 相邻的一对 | 在哪些词里，各几次 | 合计 |
| --- | --- | --- |
| **e + s** | newest 6 + widest 3 | **9** |
| s + t | newest 6 + widest 3 | 9 |
| w + e | lower 2 + newest 6 | 8 |
| l + o | low 5 + lower 2 | 7 |
| o + w | low 5 + lower 2 | 7 |
| n + e | newest 6 | 6 |
| e + w | newest 6 | 6 |
| w + i | widest 3 | 3 |
| i + d | widest 3 | 3 |
| d + e | widest 3 | 3 |
| e + r | lower 2 | 2 |

最多的是 9 次，但有两对并列：e + s 和 s + t。这时要有一条规则：**并列时，取先数到的那一对**。读 newest 时先遇到 e + s，后遇到 s + t，所以选 e + s。（论文里附的那段 Python 程序，用今天的 Python 运行，也是这么选的。）

把所有挨着的 e 和 s 合成一块 es，词表里添上 es，并记下**规则 1：e + s → es**。

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="合并 e 和 s 之后的切分">
<text x="8.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">词 × 次数</text>
<text x="112.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">切分</text>
<text x="472.0" y="18.0" font-size="14" text-anchor="end" style="fill:var(--muted)">块数 × 次数</text>
<text x="8.0" y="51.0" font-size="16" text-anchor="start" style="fill:var(--fg)">low ×5</text>
<rect x="112.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="144.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="176.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<text x="472.0" y="51.0" font-size="16" text-anchor="end" style="fill:var(--fg)">3 × 5 = 15</text>
<text x="8.0" y="93.0" font-size="16" text-anchor="start" style="fill:var(--fg)">lower ×2</text>
<rect x="112.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="144.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="176.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="208.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="221.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="240.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="253.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">r</text>
<text x="472.0" y="93.0" font-size="16" text-anchor="end" style="fill:var(--fg)">5 × 2 = 10</text>
<text x="8.0" y="135.0" font-size="16" text-anchor="start" style="fill:var(--fg)">newest ×6</text>
<rect x="112.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">n</text>
<rect x="144.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="176.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="208.0" y="114.0" width="30.4" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="208.0" y="114.0" width="30.4" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="223.2" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--warn)">es</text>
<rect x="243.4" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="256.9" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">t</text>
<rect x="205.0" y="110.0" width="68.4" height="38.0" rx="7" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:5 3;fill:none"/>
<text x="472.0" y="135.0" font-size="16" text-anchor="end" style="fill:var(--fg)">5 × 6 = 30</text>
<text x="8.0" y="177.0" font-size="16" text-anchor="start" style="fill:var(--fg)">widest ×3</text>
<rect x="112.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="144.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">i</text>
<rect x="176.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">d</text>
<rect x="208.0" y="156.0" width="30.4" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="208.0" y="156.0" width="30.4" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="223.2" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--warn)">es</text>
<rect x="243.4" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="256.9" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">t</text>
<rect x="205.0" y="152.0" width="68.4" height="38.0" rx="7" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:5 3;fill:none"/>
<text x="472.0" y="177.0" font-size="16" text-anchor="end" style="fill:var(--fg)">5 × 3 = 15</text>
<text x="472.0" y="216.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">合计 70</text>
</svg>
<figcaption>图 3　第 1 次合并之后：两个词里的 e、s 变成了一块 es，合计从 79 降到 70。虚线框是下一次要合并的 es + t。</figcaption>
</figure>

合计从 79 变成 70，少了 9。因为 e + s 一共出现 9 次，每合并一处，两块变一块，就少 1 块。

## 再数，再合并

合并之后，邻居变了，要重新数。newest 现在是 n、e、w、es、t 五块，于是 w + e、e + s、s + t 这几对从 newest 里消失了，换成了 w + es 和 es + t：

| 相邻的一对 | 在哪些词里，各几次 | 合计 |
| --- | --- | --- |
| **es + t** | newest 6 + widest 3 | **9** |
| l + o | low 5 + lower 2 | 7 |
| o + w | low 5 + lower 2 | 7 |
| n + e | newest 6 | 6 |
| e + w | newest 6 | 6 |
| w + es | newest 6 | 6 |
| w + i | widest 3 | 3 |
| i + d | widest 3 | 3 |
| d + es | widest 3 | 3 |
| w + e | lower 2 | 2 |
| e + r | lower 2 | 2 |

这次 es + t 一对领先。**规则 2：es + t → est**，合计 $70 - 9 = 61$。

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="合并 es 和 t 之后的切分">
<text x="8.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">词 × 次数</text>
<text x="112.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">切分</text>
<text x="472.0" y="18.0" font-size="14" text-anchor="end" style="fill:var(--muted)">块数 × 次数</text>
<text x="8.0" y="51.0" font-size="16" text-anchor="start" style="fill:var(--fg)">low ×5</text>
<rect x="112.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="144.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="176.0" y="30.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<text x="472.0" y="51.0" font-size="16" text-anchor="end" style="fill:var(--fg)">3 × 5 = 15</text>
<text x="8.0" y="93.0" font-size="16" text-anchor="start" style="fill:var(--fg)">lower ×2</text>
<rect x="112.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="144.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="176.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="208.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="221.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="240.0" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="253.5" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">r</text>
<text x="472.0" y="93.0" font-size="16" text-anchor="end" style="fill:var(--fg)">5 × 2 = 10</text>
<text x="8.0" y="135.0" font-size="16" text-anchor="start" style="fill:var(--fg)">newest ×6</text>
<rect x="112.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">n</text>
<rect x="144.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="176.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="208.0" y="114.0" width="39.5" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="208.0" y="114.0" width="39.5" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="227.8" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--warn)">est</text>
<text x="472.0" y="135.0" font-size="16" text-anchor="end" style="fill:var(--fg)">4 × 6 = 24</text>
<text x="8.0" y="177.0" font-size="16" text-anchor="start" style="fill:var(--fg)">widest ×3</text>
<rect x="112.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="144.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">i</text>
<rect x="176.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">d</text>
<rect x="208.0" y="156.0" width="39.5" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="208.0" y="156.0" width="39.5" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="227.8" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--warn)">est</text>
<text x="472.0" y="177.0" font-size="16" text-anchor="end" style="fill:var(--fg)">4 × 3 = 12</text>
<text x="472.0" y="216.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">合计 61</text>
</svg>
<figcaption>图 4　第 2 次合并之后：est 成了一块，合计 61。</figcaption>
</figure>

第三次数：

| 相邻的一对 | 在哪些词里，各几次 | 合计 |
| --- | --- | --- |
| **l + o** | low 5 + lower 2 | **7** |
| o + w | low 5 + lower 2 | 7 |
| n + e | newest 6 | 6 |
| e + w | newest 6 | 6 |
| w + est | newest 6 | 6 |
| w + i | widest 3 | 3 |
| i + d | widest 3 | 3 |
| d + est | widest 3 | 3 |
| w + e | lower 2 | 2 |
| e + r | lower 2 | 2 |

l + o 和 o + w 并列 7 次，先数到的是 l + o。**规则 3：l + o → lo**，合计 $61 - 7 = 54$。

第四次数：

| 相邻的一对 | 在哪些词里，各几次 | 合计 |
| --- | --- | --- |
| **lo + w** | low 5 + lower 2 | **7** |
| n + e | newest 6 | 6 |
| e + w | newest 6 | 6 |
| w + est | newest 6 | 6 |
| w + i | widest 3 | 3 |
| i + d | widest 3 | 3 |
| d + est | widest 3 | 3 |
| w + e | lower 2 | 2 |
| e + r | lower 2 | 2 |

**规则 4：lo + w → low**，合计 $54 - 7 = 47$。

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="四次合并之后的切分">
<text x="8.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">词 × 次数</text>
<text x="112.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">切分</text>
<text x="472.0" y="18.0" font-size="14" text-anchor="end" style="fill:var(--muted)">块数 × 次数</text>
<text x="8.0" y="51.0" font-size="16" text-anchor="start" style="fill:var(--fg)">low ×5</text>
<rect x="112.0" y="30.0" width="39.5" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="112.0" y="30.0" width="39.5" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="131.8" y="51.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">low</text>
<text x="472.0" y="51.0" font-size="16" text-anchor="end" style="fill:var(--fg)">1 × 5 = 5</text>
<text x="8.0" y="93.0" font-size="16" text-anchor="start" style="fill:var(--fg)">lower ×2</text>
<rect x="112.0" y="72.0" width="39.5" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="112.0" y="72.0" width="39.5" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="131.8" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">low</text>
<rect x="156.5" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="170.0" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="188.5" y="72.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="202.0" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">r</text>
<text x="472.0" y="93.0" font-size="16" text-anchor="end" style="fill:var(--fg)">3 × 2 = 6</text>
<text x="8.0" y="135.0" font-size="16" text-anchor="start" style="fill:var(--fg)">newest ×6</text>
<rect x="112.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">n</text>
<rect x="144.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="176.0" y="114.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="208.0" y="114.0" width="39.5" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="227.8" y="134.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">est</text>
<text x="472.0" y="135.0" font-size="16" text-anchor="end" style="fill:var(--fg)">4 × 6 = 24</text>
<text x="8.0" y="177.0" font-size="16" text-anchor="start" style="fill:var(--fg)">widest ×3</text>
<rect x="112.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="125.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="144.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="157.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">i</text>
<rect x="176.0" y="156.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="189.5" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">d</text>
<rect x="208.0" y="156.0" width="39.5" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="227.8" y="176.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">est</text>
<text x="472.0" y="177.0" font-size="16" text-anchor="end" style="fill:var(--fg)">4 × 3 = 12</text>
<text x="472.0" y="216.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">合计 47</text>
</svg>
<figcaption>图 5　第 3、4 次合并之后：low 也成了一块，合计 47。蓝框的 est 是前面合并好的。</figcaption>
</figure>

我们就停在这里。四次合并的成果是两样东西：

- 一张**有先后顺序的规则表**：e + s，es + t，l + o，lo + w。
- 一张**词表**：原来的 10 个字母，加上 es、est、lo、low，一共 14 个 token。lo 现在已经不单独出现了，但它仍留在词表里，BPE 只添不删。

<details class="pause"><summary>停一下：如果再合并第 5 次，会选哪一对？合计变成多少？</summary>

看图 5 的切分重新数。newest 是 n、e、w、est 四块，出现 6 次，所以 n + e、e + w、w + est 各 6 次，三对并列；其他的对最多只有 3 次。先数到的是 n + e，所以规则 5 是 n + e → ne。

合计 $47 - 6 = 41$，词表变成 15 个。

</details>

## 合并到什么时候停

一直合并下去会怎样？把它做到底，把每一步的词表大小和合计块数画出来：

<figure class="fig">
<svg viewBox="0 0 480 288" role="img" aria-label="词表大小与总 token 数的关系">
<line x1="40.0" y1="236.0" x2="456.0" y2="236.0" style="stroke:var(--line);stroke-width:1;fill:none"/>
<text x="32.0" y="241.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text>
<line x1="40.0" y1="189.0" x2="456.0" y2="189.0" style="stroke:var(--line);stroke-width:1;fill:none"/>
<text x="32.0" y="194.0" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text>
<line x1="40.0" y1="142.0" x2="456.0" y2="142.0" style="stroke:var(--line);stroke-width:1;fill:none"/>
<text x="32.0" y="147.0" font-size="14" text-anchor="end" style="fill:var(--muted)">40</text>
<line x1="40.0" y1="95.0" x2="456.0" y2="95.0" style="stroke:var(--line);stroke-width:1;fill:none"/>
<text x="32.0" y="100.0" font-size="14" text-anchor="end" style="fill:var(--muted)">60</text>
<line x1="40.0" y1="48.0" x2="456.0" y2="48.0" style="stroke:var(--line);stroke-width:1;fill:none"/>
<text x="32.0" y="53.0" font-size="14" text-anchor="end" style="fill:var(--muted)">80</text>
<text x="40.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text>
<text x="178.7" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">14</text>
<text x="317.3" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">18</text>
<text x="456.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">22</text>
<text x="456.0" y="280.0" font-size="14" text-anchor="end" style="fill:var(--muted)">词表大小（10 个字母 + 合并次数）</text>
<text x="8.0" y="16.0" font-size="14" text-anchor="start" style="fill:var(--muted)">总 token 数</text>
<polyline points="40.0,50.3 74.7,71.5 109.3,92.7 144.0,109.1 178.7,125.5 213.3,139.7 248.0,153.8 282.7,167.8 317.3,174.9 352.0,181.9 386.7,189.0 421.3,193.7 456.0,198.4" style="stroke:var(--accent);stroke-width:2.5;fill:none"/>
<circle cx="40.0" cy="50.3" r="3.5" style="fill:var(--accent)"/>
<circle cx="74.7" cy="71.5" r="3.5" style="fill:var(--accent)"/>
<circle cx="109.3" cy="92.7" r="3.5" style="fill:var(--accent)"/>
<circle cx="144.0" cy="109.1" r="3.5" style="fill:var(--accent)"/>
<circle cx="178.7" cy="125.5" r="6" style="fill:var(--warn)"/>
<circle cx="213.3" cy="139.7" r="3.5" style="fill:var(--accent)"/>
<circle cx="248.0" cy="153.8" r="3.5" style="fill:var(--accent)"/>
<circle cx="282.7" cy="167.8" r="3.5" style="fill:var(--accent)"/>
<circle cx="317.3" cy="174.9" r="3.5" style="fill:var(--accent)"/>
<circle cx="352.0" cy="181.9" r="3.5" style="fill:var(--accent)"/>
<circle cx="386.7" cy="189.0" r="3.5" style="fill:var(--accent)"/>
<circle cx="421.3" cy="193.7" r="3.5" style="fill:var(--accent)"/>
<circle cx="456.0" cy="198.4" r="3.5" style="fill:var(--accent)"/>
<text x="188.7" y="115.5" font-size="15" text-anchor="start" style="fill:var(--warn)">4 次合并：词表 14，token 47</text>
<text x="46.0" y="42.0" font-size="15" text-anchor="start" style="fill:var(--accent)">79：一个字母一块</text>
<text x="456.0" y="222.4" font-size="15" text-anchor="end" style="fill:var(--accent)">16：每个词一整块</text>
</svg>
<figcaption>图 6　把合并一直做到底：词表从 10 涨到 22，总 token 数从 79 降到 16。橙点是我们停下的地方。</figcaption>
</figure>

每合并一次，词表多 1 个，合计就少一些。**词表越大，同一段文字用的 token 越少。** 合并 12 次之后，四个词各自成了一整块，合计 $16 = 5 + 2 + 6 + 3$，再也没有相邻的对了。

既然 token 越少越省，为什么不一直合并下去？因为越往后越不划算。看折线，左边陡，右边平：第 1 次合并少了 9 块，第 12 次（lowe + r）只少了 2 块，因为这一对总共才出现 2 次。而词表每多一个 token，模型就要多存几千个参数（后面查表那一站会算）；很少出现的 token，模型在训练时也见不到几回，学不好。所以真实的训练会先定好词表大小，到数就停：

- GPT-2：256 个起点，合并 50,000 次，加 1 个特殊 token，$256 + 50000 + 1 = 50257$ 个。
- Llama 3：128,000 个，加 256 个留给特殊用途的 token，一共 128,256 个。
- GPT-4o：约 200,000 个。

起点为什么是 256 而不是 26 个字母，稍后会讲。

## 用规则切一个没见过的词

训练完，规则表就固定了。以后来了任何文字，都用它来切：**从最小的块开始，按规则的先后顺序一条条试，能合并就合并。**

拿 lowest 试一下。语料里从来没有这个词。

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="按顺序套用四条规则，把 lowest 切成 low 和 est">
<text x="8.0" y="29.0" font-size="16" text-anchor="start" style="fill:var(--muted)">起点：一个字母一块</text>
<rect x="232.0" y="8.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="245.5" y="28.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="264.0" y="8.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="277.5" y="28.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="296.0" y="8.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="309.5" y="28.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="328.0" y="8.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="341.5" y="28.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">e</text>
<rect x="360.0" y="8.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="373.5" y="28.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">s</text>
<rect x="392.0" y="8.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="405.5" y="28.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">t</text>
<text x="8.0" y="71.0" font-size="16" text-anchor="start" style="fill:var(--fg)">规则 1：e + s → es</text>
<rect x="232.0" y="50.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="245.5" y="71.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="264.0" y="50.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="277.5" y="71.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="296.0" y="50.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="309.5" y="71.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="328.0" y="50.0" width="30.4" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="328.0" y="50.0" width="30.4" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="343.2" y="71.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">es</text>
<rect x="363.4" y="50.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="376.9" y="71.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">t</text>
<text x="8.0" y="113.0" font-size="16" text-anchor="start" style="fill:var(--fg)">规则 2：es + t → est</text>
<rect x="232.0" y="92.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="245.5" y="113.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">l</text>
<rect x="264.0" y="92.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="277.5" y="113.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">o</text>
<rect x="296.0" y="92.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="309.5" y="113.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="328.0" y="92.0" width="39.5" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="328.0" y="92.0" width="39.5" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="347.8" y="113.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">est</text>
<text x="8.0" y="155.0" font-size="16" text-anchor="start" style="fill:var(--fg)">规则 3：l + o → lo</text>
<rect x="232.0" y="134.0" width="30.4" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="232.0" y="134.0" width="30.4" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="247.2" y="154.9" font-size="17" text-anchor="middle" style="fill:var(--warn)">lo</text>
<rect x="267.4" y="134.0" width="27.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="280.9" y="154.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">w</text>
<rect x="299.4" y="134.0" width="39.5" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="319.1" y="154.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">est</text>
<text x="8.0" y="197.0" font-size="16" text-anchor="start" style="fill:var(--fg)">规则 4：lo + w → low</text>
<rect x="232.0" y="176.0" width="39.5" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="232.0" y="176.0" width="39.5" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="251.8" y="196.9" font-size="17" text-anchor="middle" style="fill:var(--warn)">low</text>
<rect x="276.5" y="176.0" width="39.5" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="296.3" y="196.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">est</text>
</svg>
<figcaption>图 7　lowest 从 6 块合并到 2 块。每一行只套用一条规则，橙色是这一行刚合并出来的。</figcaption>
</figure>

逐行看：

1. 起点是 6 个字母。
2. 规则 1 说 e + s 合并，lowest 里有，合成 es，剩 5 块。
3. 规则 2 说 es + t 合并，得到 est，剩 4 块。
4. 规则 3，l + o 合并成 lo，剩 3 块。
5. 规则 4，lo + w 合并成 low，剩 2 块。

结果是 low 和 est。没见过的词，用见过的两个零件拼出来了。

最后查词表换成编号。把 14 个 token 从 0 开始编号，前 10 个是字母（0 到 9），后面依次是 es（10）、est（11）、lo（12）、low（13）。所以 lowest 就是两个整数：$[13,\ 11]$。**这就是模型真正收到的东西。**

<details class="pause"><summary>停一下：slow 会被切成什么？box 呢？</summary>

slow 的起点是 s、l、o、w。规则 1、2 用不上；规则 3 把 l + o 合成 lo；规则 4 把 lo + w 合成 low。结果是 s 和 low，编号 $[7,\ 13]$。

box 有麻烦：b 和 x 根本不在这 10 个字母里，词表里没有它们的编号，切不出来。真实的分词器必须解决这个问题，这就是下一节。

</details>

## 从字节起步，就没有不认识的字

box 切不出来，是因为起点那 10 个字母不够。那把全世界的字都放进起点？Unicode（给全世界的字符统一编号的标准）里已经有 17 万多个字符，光是起点就比 Llama 3 的整个词表还大。

换个角度：文字存在电脑里，本来就是一串**字节**。硬件那一讲说过，1 个字节是 8 位，只有 $2^8 = 256$ 种取值。**把这 256 种字节当作起点**，任何文字都能表示，而起点只有 256 项。前面 GPT-2 的 256 就是这么来的。

那一个汉字是几个字节？拿「猫」拆开看。

**先查编号。** 「猫」在 Unicode 里的编号是 29483，写成 16 位二进制是 0111001100101011。验算一下：二进制从右往左，每一位依次代表 1、2、4、8……，把写着 1 的那些位加起来：

$$
\begin{aligned}
&16384 + 8192 + 4096 + 512 + 256 \\
&+ 32 + 8 + 2 + 1 = 29483
\end{aligned}
$$

**再装进字节。** 电脑里最常用的装法叫 UTF-8。它规定，像「猫」这样的常用汉字用 3 个字节装，每个字节开头有几位是固定的：

- 第 1 个字节以 1110 开头，意思是「这个字一共 3 个字节」，后面剩 $8 - 4 = 4$ 位可以装。
- 第 2、第 3 个字节以 10 开头，意思是「我是接着前面的」，后面各剩 $8 - 2 = 6$ 位可以装。

一共能装 $4 + 6 + 6 = 16$ 位，正好放下。把 16 位从左到右切成 4、6、6 三段，填进去：

<figure class="fig">
<svg viewBox="0 0 480 214" role="img" aria-label="猫字的 Unicode 编号按 4、6、6 位分到三个字节里">
<rect x="8.0" y="6.0" width="44.0" height="40.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="30.0" y="33.7" font-size="22" text-anchor="middle" style="fill:var(--fg)">猫</text>
<text x="64.0" y="33.0" font-size="16" text-anchor="start" style="fill:var(--fg)">Unicode 编号 29483，写成 16 位二进制：</text>
<text x="84.0" y="80.0" font-size="20" text-anchor="middle" style="fill:var(--accent)">0111</text>
<line x1="84.0" y1="88.0" x2="84.0" y2="110.8" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<path d="M84.0 118.0 L80.3 109.8 L87.7 109.8 z" style="fill:var(--accent)"/>
<rect x="10.0" y="122.0" width="148.0" height="38.0" rx="5" style="stroke:var(--line);stroke-width:1.6;fill:none"/>
<text x="84" y="148" font-size="20" text-anchor="middle"><tspan style="fill:var(--muted)">1110</tspan><tspan style="fill:var(--accent)">0111</tspan></text>
<text x="84.0" y="182.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">= 231</text>
<text x="84.0" y="206.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">写作 E7</text>
<text x="240.0" y="80.0" font-size="20" text-anchor="middle" style="fill:var(--accent)">001100</text>
<line x1="240.0" y1="88.0" x2="240.0" y2="110.8" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<path d="M240.0 118.0 L236.3 109.8 L243.7 109.8 z" style="fill:var(--accent)"/>
<rect x="166.0" y="122.0" width="148.0" height="38.0" rx="5" style="stroke:var(--line);stroke-width:1.6;fill:none"/>
<text x="240" y="148" font-size="20" text-anchor="middle"><tspan style="fill:var(--muted)">10</tspan><tspan style="fill:var(--accent)">001100</tspan></text>
<text x="240.0" y="182.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">= 140</text>
<text x="240.0" y="206.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">写作 8C</text>
<text x="396.0" y="80.0" font-size="20" text-anchor="middle" style="fill:var(--accent)">101011</text>
<line x1="396.0" y1="88.0" x2="396.0" y2="110.8" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<path d="M396.0 118.0 L392.3 109.8 L399.7 109.8 z" style="fill:var(--accent)"/>
<rect x="322.0" y="122.0" width="148.0" height="38.0" rx="5" style="stroke:var(--line);stroke-width:1.6;fill:none"/>
<text x="396" y="148" font-size="20" text-anchor="middle"><tspan style="fill:var(--muted)">10</tspan><tspan style="fill:var(--accent)">101011</tspan></text>
<text x="396.0" y="182.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">= 171</text>
<text x="396.0" y="206.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">写作 AB</text>
</svg>
<figcaption>图 8　「猫」变成 3 个字节。蓝色是字本身的 16 位，灰色是固定的开头。</figcaption>
</figure>

得到三个数：231、140、171。比如第 1 个字节 11100111，就是 $128 + 64 + 32 + 4 + 2 + 1 = 231$。

字节习惯用**十六进制**写：每 4 位写成一个字符，0 到 9 照写，10 到 15 用 A 到 F 代替。11100111 拆成 1110 和 0111，分别是 14 和 7，写作 E7。三个字节就是 E7 8C AB。这只是同一个数的另一种写法，后面的图里会看到它们。

所以**一个常用汉字是 3 个字节**，「小猫坐在」是 $4 \times 3 = 12$ 个字节。英文字母、数字各占 1 个字节，low 是 3 个字节。

## 把「小猫坐在」切成 token

起点从字母换成字节，其余和前面一模一样：数相邻的对，合并最多的，记下规则。训练这一步我们没法重做，因为那是在海量文字上跑的；但训练的结果，也就是词表，是公开的，可以直接拿来用。

Llama 3 的词表有 128,000 项：10 万项取自 OpenAI 公开的一份词表，另外 28,000 项是专门为英文以外的语言加的。前面我们自己的小词表里，es 是 10，est 是 11，lo 是 12，low 是 13：先学到的规则，合出来的 token 编号小。Llama 3 的词表也是这样排的，所以不用另外带一张规则表，「按规则的先后顺序」就等于**编号小的先合并**。

拿它来切「小猫坐在」，每一步都在当前能合并的对里，挑编号最小的那个：

<figure class="fig">
<svg viewBox="0 0 480 356" role="img" aria-label="12 个字节经过 9 次合并变成 3 个 token">
<text x="8.0" y="16.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第几次</text>
<text x="472.0" y="16.0" font-size="14" text-anchor="end" style="fill:var(--muted)">编号</text>
<text x="8.0" y="45.0" font-size="15" text-anchor="start" style="fill:var(--muted)">起点</text>
<rect x="49.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="63.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5</text>
<rect x="79.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="93.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">B0</text>
<rect x="109.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="123.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8F</text>
<rect x="139.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="153.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E7</text>
<rect x="169.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="183.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8C</text>
<rect x="199.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="213.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="229.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="243.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5</text>
<rect x="259.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="273.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">9D</text>
<rect x="289.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="303.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">90</text>
<rect x="319.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="333.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5</text>
<rect x="349.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="363.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">9C</text>
<rect x="379.5" y="26.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="393.0" y="44.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">A8</text>
<text x="8.0" y="78.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1</text>
<rect x="49.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="63.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5</text>
<rect x="79.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="93.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">B0</text>
<rect x="109.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="123.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8F</text>
<rect x="139.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="153.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E7</text>
<rect x="169.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="183.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8C</text>
<rect x="199.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="213.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="229.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="243.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5</text>
<rect x="259.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="273.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">9D</text>
<rect x="289.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="303.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">90</text>
<rect x="319.5" y="59.0" width="57.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="319.5" y="59.0" width="57.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="348.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--warn)">E5 9C</text>
<rect x="379.5" y="59.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="393.0" y="77.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">A8</text>
<text x="472.0" y="78.0" font-size="15" text-anchor="end" style="fill:var(--warn)">12554</text>
<text x="8.0" y="111.0" font-size="15" text-anchor="start" style="fill:var(--muted)">2</text>
<rect x="49.5" y="92.0" width="57.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="49.5" y="92.0" width="57.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="78.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--warn)">E5 B0</text>
<rect x="109.5" y="92.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="123.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8F</text>
<rect x="139.5" y="92.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="153.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E7</text>
<rect x="169.5" y="92.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="183.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8C</text>
<rect x="199.5" y="92.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="213.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="229.5" y="92.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="243.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5</text>
<rect x="259.5" y="92.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="273.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">9D</text>
<rect x="289.5" y="92.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="303.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">90</text>
<rect x="319.5" y="92.0" width="57.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="348.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5 9C</text>
<rect x="379.5" y="92.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="393.0" y="110.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">A8</text>
<text x="472.0" y="111.0" font-size="15" text-anchor="end" style="fill:var(--warn)">16175</text>
<text x="8.0" y="144.0" font-size="15" text-anchor="start" style="fill:var(--muted)">3</text>
<rect x="49.5" y="125.0" width="57.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="78.0" y="143.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5 B0</text>
<rect x="109.5" y="125.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="123.0" y="143.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8F</text>
<rect x="139.5" y="125.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="153.0" y="143.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E7</text>
<rect x="169.5" y="125.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="183.0" y="143.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8C</text>
<rect x="199.5" y="125.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="213.0" y="143.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="229.5" y="125.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="243.0" y="143.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5</text>
<rect x="259.5" y="125.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="273.0" y="143.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">9D</text>
<rect x="289.5" y="125.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="303.0" y="143.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">90</text>
<rect x="319.5" y="125.0" width="87.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="319.5" y="125.0" width="87.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="363.0" y="144.1" font-size="16" text-anchor="middle" style="fill:var(--warn)">在</text>
<text x="472.0" y="144.0" font-size="15" text-anchor="end" style="fill:var(--warn)">19000</text>
<text x="8.0" y="177.0" font-size="15" text-anchor="start" style="fill:var(--muted)">4</text>
<rect x="49.5" y="158.0" width="57.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="78.0" y="176.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5 B0</text>
<rect x="109.5" y="158.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="123.0" y="176.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8F</text>
<rect x="139.5" y="158.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="153.0" y="176.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E7</text>
<rect x="169.5" y="158.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="183.0" y="176.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8C</text>
<rect x="199.5" y="158.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="213.0" y="176.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="229.5" y="158.0" width="57.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="229.5" y="158.0" width="57.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="258.0" y="176.4" font-size="14" text-anchor="middle" style="fill:var(--warn)">E5 9D</text>
<rect x="289.5" y="158.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="303.0" y="176.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">90</text>
<rect x="319.5" y="158.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="363.0" y="177.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">在</text>
<text x="472.0" y="177.0" font-size="15" text-anchor="end" style="fill:var(--warn)">28638</text>
<text x="8.0" y="210.0" font-size="15" text-anchor="start" style="fill:var(--muted)">5</text>
<rect x="49.5" y="191.0" width="87.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="49.5" y="191.0" width="87.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="93.0" y="210.1" font-size="16" text-anchor="middle" style="fill:var(--warn)">小</text>
<rect x="139.5" y="191.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="153.0" y="209.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E7</text>
<rect x="169.5" y="191.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="183.0" y="209.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">8C</text>
<rect x="199.5" y="191.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="213.0" y="209.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="229.5" y="191.0" width="57.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="258.0" y="209.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5 9D</text>
<rect x="289.5" y="191.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="303.0" y="209.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">90</text>
<rect x="319.5" y="191.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="363.0" y="210.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">在</text>
<text x="472.0" y="210.0" font-size="15" text-anchor="end" style="fill:var(--warn)">31809</text>
<text x="8.0" y="243.0" font-size="15" text-anchor="start" style="fill:var(--muted)">6</text>
<rect x="49.5" y="224.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="93.0" y="243.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">小</text>
<rect x="139.5" y="224.0" width="57.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="139.5" y="224.0" width="57.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="168.0" y="242.4" font-size="14" text-anchor="middle" style="fill:var(--warn)">E7 8C</text>
<rect x="199.5" y="224.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="213.0" y="242.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="229.5" y="224.0" width="57.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="258.0" y="242.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5 9D</text>
<rect x="289.5" y="224.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="303.0" y="242.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">90</text>
<rect x="319.5" y="224.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="363.0" y="243.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">在</text>
<text x="472.0" y="243.0" font-size="15" text-anchor="end" style="fill:var(--warn)">102333</text>
<text x="8.0" y="276.0" font-size="15" text-anchor="start" style="fill:var(--muted)">7</text>
<rect x="49.5" y="257.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="93.0" y="276.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">小</text>
<rect x="139.5" y="257.0" width="57.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="168.0" y="275.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">E7 8C</text>
<rect x="199.5" y="257.0" width="27.0" height="27.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="213.0" y="275.4" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="229.5" y="257.0" width="87.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="229.5" y="257.0" width="87.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="273.0" y="276.1" font-size="16" text-anchor="middle" style="fill:var(--warn)">坐</text>
<rect x="319.5" y="257.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="363.0" y="276.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">在</text>
<text x="472.0" y="276.0" font-size="15" text-anchor="end" style="fill:var(--warn)">107810</text>
<text x="8.0" y="309.0" font-size="15" text-anchor="start" style="fill:var(--muted)">8</text>
<rect x="49.5" y="290.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="93.0" y="309.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">小</text>
<rect x="139.5" y="290.0" width="87.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="139.5" y="290.0" width="87.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="183.0" y="309.1" font-size="16" text-anchor="middle" style="fill:var(--warn)">猫</text>
<rect x="229.5" y="290.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="273.0" y="309.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">坐</text>
<rect x="319.5" y="290.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="363.0" y="309.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">在</text>
<text x="472.0" y="309.0" font-size="15" text-anchor="end" style="fill:var(--warn)">108429</text>
<text x="8.0" y="342.0" font-size="15" text-anchor="start" style="fill:var(--muted)">9</text>
<rect x="49.5" y="323.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="93.0" y="342.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">小</text>
<rect x="139.5" y="323.0" width="87.0" height="27.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="183.0" y="342.1" font-size="16" text-anchor="middle" style="fill:var(--fg)">猫</text>
<rect x="229.5" y="323.0" width="177.0" height="27.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/>
<rect x="229.5" y="323.0" width="177.0" height="27.0" rx="5" style="stroke:var(--warn);stroke-width:2;fill:none"/>
<text x="318.0" y="342.1" font-size="16" text-anchor="middle" style="fill:var(--warn)">坐在</text>
<text x="472.0" y="342.0" font-size="15" text-anchor="end" style="fill:var(--warn)">127386</text>
</svg>
<figcaption>图 9　「小猫坐在」的 12 个字节，按 Llama 3 的公开词表合并 9 次，剩下 3 块。橙色是这一次合并出来的，右边是它的编号；蓝框是已经凑成完整汉字的块。</figcaption>
</figure>

第 1 次合并的是 E5 9C，也就是「在」的前两个字节。它不在句子开头，先轮到它，是因为合并出来的编号 12554 在所有能合并的对里最小。到第 3 次，「在」的 3 个字节凑齐了。一共合并 9 次，每次少 1 块，$12 - 9 = 3$ 块：

| token | 编号 |
| --- | --- |
| 小 | 31809 |
| 猫 | 108429 |
| 坐在 | 127386 |

「坐在」两个字合成了一块，因为训练语料里它们常挨在一起；「小猫」没有合成一块。BPE 不懂词义，只看次数。

同一句话，换一个分词器，结果就不一样：

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="同一句话在三个分词器里的切法">
<text x="12.0" y="22.0" font-size="16" text-anchor="start"><tspan style="fill:var(--fg)">GPT-2</tspan><tspan style="fill:var(--accent)">　10 个 token</tspan></text>
<rect x="13.5" y="32.0" width="73.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="50.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5 B0</text>
<rect x="89.5" y="32.0" width="35.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="107.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">8F</text>
<rect x="127.5" y="32.0" width="35.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="145.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">E7</text>
<rect x="165.5" y="32.0" width="35.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="183.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">8C</text>
<rect x="203.5" y="32.0" width="35.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="221.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">AB</text>
<rect x="241.5" y="32.0" width="35.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="259.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5</text>
<rect x="279.5" y="32.0" width="35.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="297.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">9D</text>
<rect x="317.5" y="32.0" width="35.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="335.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">90</text>
<rect x="355.5" y="32.0" width="73.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="392.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">E5 9C</text>
<rect x="431.5" y="32.0" width="35.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
<text x="449.0" y="51.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">A8</text>
<text x="12.0" y="90.0" font-size="16" text-anchor="start"><tspan style="fill:var(--fg)">GPT-4o</tspan><tspan style="fill:var(--accent)">　4 个 token</tspan></text>
<rect x="13.5" y="100.0" width="111.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="69.0" y="120.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">小</text>
<rect x="127.5" y="100.0" width="111.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="183.0" y="120.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">猫</text>
<rect x="241.5" y="100.0" width="111.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="297.0" y="120.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">坐</text>
<rect x="355.5" y="100.0" width="111.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="411.0" y="120.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">在</text>
<text x="12.0" y="158.0" font-size="16" text-anchor="start"><tspan style="fill:var(--fg)">Llama 3</tspan><tspan style="fill:var(--accent)">　3 个 token</tspan></text>
<rect x="13.5" y="168.0" width="111.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="69.0" y="188.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">小</text>
<rect x="127.5" y="168.0" width="111.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="183.0" y="188.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">猫</text>
<rect x="241.5" y="168.0" width="225.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="354.0" y="188.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">坐在</text>
</svg>
<figcaption>图 10　同一句「小猫坐在」，三个分词器切出三种结果。灰框是凑不成整字的字节碎片。</figcaption>
</figure>

| 分词器 | token 数 | 编号 |
| --- | --- | --- |
| GPT-2（2019） | 10 | 22887、237、163、234、104、161、251、238、28839、101 |
| GPT-4o（2024） | 4 | 5820、48091、68929、2178 |
| Llama 3（2024） | 3 | 31809、108429、127386 |

GPT-2 用了 10 个，是 Llama 3 的 3.3 倍。原因在训练语料：GPT-2 的语料特意去掉了非英文网页，汉字很少出现，它们的字节就很少被合并。数一数词表就知道，整块都是汉字的 token（前面带一个空格的也算），GPT-2 的词表里只有 42 个，GPT-4o 的词表里有 7,080 个。

这就是「中文费 token」的来历。费不费不由中文决定，由训练分词器时**看过多少中文、词表留了多大**决定。新模型在这两样上都改进了，中文的 token 数已经少了很多。

还有一点要记住：**编号只在自己的词表里有意义。** 31809 在 Llama 3 里是「小」，在 GPT-4o 的词表里是 `_widget`，一段代码里常见的片段。所以模型和分词器必须配套，换错了，读到的全是乱码。

<details class="pause"><summary>停一下：有过一阵子，很多模型数不对「strawberry 里有几个 r」，为什么？</summary>

因为它看不见字母。GPT-4o 的分词器把 strawberry 切成 3 块：st | raw | berry，模型收到的是三个整数：302、1618、19772。编号 19772 里没有写着「我里面有两个 r」。

直接回答的话，它只能靠训练时在别处见过「berry 怎么拼」这类文字。如果你让它先把字母一个一个写出来再数，每个字母就成了单独的 token，它就看得见了，容易答对得多。

</details>

## 进模型，第一站：查表

现在 $[31809,\ 108429,\ 127386]$ 这三个整数进了 Llama-3-8B。写出一个 token 要走五站：前三站在模型里，后两站（抽签、接回去）由运行模型的程序来做。

先看一个问题：编号能直接拿去乘和加吗？不能。「猫」是 108429，「小」是 31809，不代表猫是小的三倍多，编号只是排队的位置。

所以第一站是**查表**。模型里有一张大表，每个 token 占一行，每行是 4096 个数。编号是几，就取出第几行（从第 0 行数起）：

<figure class="fig">
<svg viewBox="0 0 480 296" role="img" aria-label="三个编号各自到表里取出一行">
<text x="66.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">token</text>
<text x="226.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">表：128,256 行</text>
<text x="408.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">取出来的 3 行</text>
<rect x="166.0" y="28.0" width="120.0" height="236.0" rx="3" style="stroke:var(--line);stroke-width:1.6;fill:none"/>
<line x1="166.0" y1="37.8" x2="286.0" y2="37.8" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="47.7" x2="286.0" y2="47.7" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="57.5" x2="286.0" y2="57.5" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="67.3" x2="286.0" y2="67.3" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="77.2" x2="286.0" y2="77.2" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="87.0" x2="286.0" y2="87.0" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="96.8" x2="286.0" y2="96.8" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="106.7" x2="286.0" y2="106.7" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="116.5" x2="286.0" y2="116.5" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="126.3" x2="286.0" y2="126.3" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="136.2" x2="286.0" y2="136.2" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="146.0" x2="286.0" y2="146.0" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="155.8" x2="286.0" y2="155.8" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="165.7" x2="286.0" y2="165.7" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="175.5" x2="286.0" y2="175.5" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="185.3" x2="286.0" y2="185.3" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="195.2" x2="286.0" y2="195.2" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="205.0" x2="286.0" y2="205.0" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="214.8" x2="286.0" y2="214.8" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="224.7" x2="286.0" y2="224.7" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="234.5" x2="286.0" y2="234.5" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="244.3" x2="286.0" y2="244.3" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<line x1="166.0" y1="254.2" x2="286.0" y2="254.2" style="stroke:var(--line);stroke-width:0.6;fill:none"/>
<rect x="8.0" y="44.0" width="116.0" height="34.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="66.0" y="66.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">小 31809</text>
<line x1="126.0" y1="61.0" x2="158.0" y2="82.5" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<path d="M164.0 86.5 L155.1 85.0 L159.2 78.9 z" style="fill:var(--accent)"/>
<rect x="166.0" y="83.5" width="120.0" height="6.0" rx="1" style="fill:var(--accent)"/>
<line x1="288.0" y1="86.5" x2="337.6" y2="61.3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<path d="M344.0 58.0 L338.3 65.0 L335.0 58.5 z" style="fill:var(--accent)"/>
<rect x="346.0" y="45.0" width="126.0" height="26.0" rx="3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<line x1="360.0" y1="45.0" x2="360.0" y2="71.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="374.0" y1="45.0" x2="374.0" y2="71.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="388.0" y1="45.0" x2="388.0" y2="71.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="402.0" y1="45.0" x2="402.0" y2="71.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="416.0" y1="45.0" x2="416.0" y2="71.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="430.0" y1="45.0" x2="430.0" y2="71.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="444.0" y1="45.0" x2="444.0" y2="71.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="458.0" y1="45.0" x2="458.0" y2="71.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<rect x="8.0" y="136.0" width="116.0" height="34.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="66.0" y="158.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">猫 108429</text>
<line x1="126.0" y1="153.0" x2="160.7" y2="221.1" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<path d="M164.0 227.5 L157.0 221.9 L163.5 218.5 z" style="fill:var(--accent)"/>
<rect x="166.0" y="224.5" width="120.0" height="6.0" rx="1" style="fill:var(--accent)"/>
<line x1="288.0" y1="227.5" x2="340.1" y2="146.1" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<path d="M344.0 140.0 L342.7 148.9 L336.5 144.9 z" style="fill:var(--accent)"/>
<rect x="346.0" y="127.0" width="126.0" height="26.0" rx="3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<line x1="360.0" y1="127.0" x2="360.0" y2="153.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="374.0" y1="127.0" x2="374.0" y2="153.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="388.0" y1="127.0" x2="388.0" y2="153.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="402.0" y1="127.0" x2="402.0" y2="153.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="416.0" y1="127.0" x2="416.0" y2="153.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="430.0" y1="127.0" x2="430.0" y2="153.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="444.0" y1="127.0" x2="444.0" y2="153.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="458.0" y1="127.0" x2="458.0" y2="153.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<rect x="8.0" y="214.0" width="116.0" height="34.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="66.0" y="236.6" font-size="16" text-anchor="middle" style="fill:var(--fg)">坐在 127386</text>
<line x1="126.0" y1="231.0" x2="158.4" y2="257.8" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<path d="M164.0 262.4 L155.3 260.0 L160.0 254.3 z" style="fill:var(--accent)"/>
<rect x="166.0" y="259.4" width="120.0" height="6.0" rx="1" style="fill:var(--accent)"/>
<line x1="288.0" y1="262.4" x2="338.2" y2="226.2" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<path d="M344.0 222.0 L339.5 229.8 L335.2 223.8 z" style="fill:var(--accent)"/>
<rect x="346.0" y="209.0" width="126.0" height="26.0" rx="3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/>
<line x1="360.0" y1="209.0" x2="360.0" y2="235.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="374.0" y1="209.0" x2="374.0" y2="235.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="388.0" y1="209.0" x2="388.0" y2="235.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="402.0" y1="209.0" x2="402.0" y2="235.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="416.0" y1="209.0" x2="416.0" y2="235.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="430.0" y1="209.0" x2="430.0" y2="235.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="444.0" y1="209.0" x2="444.0" y2="235.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<line x1="458.0" y1="209.0" x2="458.0" y2="235.0" style="stroke:var(--accent);stroke-width:0.7;fill:none"/>
<text x="226.0" y="286.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">每行 4096 个数</text>
<text x="408.0" y="286.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">3 × 4096</text>
</svg>
<figcaption>图 11　查表：编号是几，就取第几行。三条蓝线的高低按真实编号画。</figcaption>
</figure>

一串数叫**向量**，这一站叫 **Embedding**（嵌入）。这 4096 个数是训练中一点点调出来的，用来描述这个 token。意思相近的 token，数也相近。向量怎么算，下一讲专门讲；这里只要知道：**编号进来，出去的是一串能乘能加的数。**

3 个 token，每个 4096 个数，排在一起就是一张 3 行 4096 列的表，写作 $3 \times 4096$。这叫它的**形状**。（真实运行时，Llama 3 还会在最前面自动加一个表示「开头」的特殊 token，这一讲不画它，数数时也不算它。）

这张大表本身有多少参数？128,256 行，每行 4096 个：

$$
128{,}256 \times 4096 = 525{,}336{,}576
$$

约 5.25 亿个。每个参数 2 字节，就是 1.05 GB。前面说「词表每多一个 token，模型就要多存几千个参数」，说的就是这张表：多一个 token，多一行，就是多 4096 个参数。

## 第二站：32 层，每层两件事

查表得到的「坐在」，不管出现在哪句话里都是同样的 4096 个数。可是要猜下一个字，得知道是**谁**坐在。这就要让 token 之间互通消息。

Llama-3-8B 有 32 层，结构完全一样，前一层的输出就是后一层的输入。每一层做两件事：

1. **注意力**：每个 token 往前看，从自己和前面的 token 那里取一点信息，加到自己身上。「坐在」就是在这里知道了前面有「小」和「猫」。
2. **FFN**（前馈网络，也叫 MLP，后面有一讲专门讲它）：每个 token 拿着自己现在的 4096 个数，单独做一番变换，不和别人交流。

<figure class="fig">
<svg viewBox="0 0 480 296" role="img" aria-label="一层里先做注意力再做 FFN">
<rect x="90.0" y="6.0" width="76.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="128.0" y="26.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">小</text>
<rect x="224.0" y="6.0" width="76.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="262.0" y="26.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">猫</text>
<rect x="358.0" y="6.0" width="76.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="396.0" y="26.9" font-size="17" text-anchor="middle" style="fill:var(--fg)">坐在</text>
<text x="8.0" y="98.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">注意力</text>
<text x="8.0" y="119.0" font-size="14" text-anchor="start" style="fill:var(--muted)">往前看</text>
<line x1="128.0" y1="40.0" x2="128.0" y2="138.8" style="stroke:var(--muted);stroke-width:1.6;fill:none"/>
<path d="M128.0 146.0 L124.3 137.8 L131.7 137.8 z" style="fill:var(--muted)"/>
<line x1="128.0" y1="40.0" x2="242.6" y2="141.2" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<path d="M248.0 146.0 L239.4 143.3 L244.3 137.8 z" style="fill:var(--accent)"/>
<line x1="128.0" y1="40.0" x2="363.4" y2="143.1" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<path d="M370.0 146.0 L361.0 146.1 L363.9 139.3 z" style="fill:var(--accent)"/>
<line x1="262.0" y1="40.0" x2="262.0" y2="138.8" style="stroke:var(--muted);stroke-width:1.6;fill:none"/>
<path d="M262.0 146.0 L258.3 137.8 L265.7 137.8 z" style="fill:var(--muted)"/>
<line x1="262.0" y1="40.0" x2="376.6" y2="141.2" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<path d="M382.0 146.0 L373.4 143.3 L378.3 137.8 z" style="fill:var(--accent)"/>
<line x1="396.0" y1="40.0" x2="396.0" y2="138.8" style="stroke:var(--muted);stroke-width:1.6;fill:none"/>
<path d="M396.0 146.0 L392.3 137.8 L399.7 137.8 z" style="fill:var(--muted)"/>
<rect x="90.0" y="150.0" width="76.0" height="10.0" rx="3" style="fill:var(--accent)"/>
<rect x="224.0" y="150.0" width="76.0" height="10.0" rx="3" style="fill:var(--accent)"/>
<rect x="358.0" y="150.0" width="76.0" height="10.0" rx="3" style="fill:var(--accent)"/>
<text x="8.0" y="196.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">FFN</text>
<text x="8.0" y="217.0" font-size="14" text-anchor="start" style="fill:var(--muted)">各算各的</text>
<line x1="128.0" y1="164.0" x2="128.0" y2="176.8" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M128.0 184.0 L124.3 175.8 L131.7 175.8 z" style="fill:var(--muted)"/>
<rect x="90.0" y="188.0" width="76.0" height="34.0" rx="5" style="stroke:var(--fg);stroke-width:1.8;fill:none"/>
<text x="128.0" y="211.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">FFN</text>
<line x1="128.0" y1="226.0" x2="128.0" y2="238.8" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M128.0 246.0 L124.3 237.8 L131.7 237.8 z" style="fill:var(--muted)"/>
<rect x="90.0" y="250.0" width="76.0" height="10.0" rx="3" style="fill:var(--accent)"/>
<line x1="262.0" y1="164.0" x2="262.0" y2="176.8" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M262.0 184.0 L258.3 175.8 L265.7 175.8 z" style="fill:var(--muted)"/>
<rect x="224.0" y="188.0" width="76.0" height="34.0" rx="5" style="stroke:var(--fg);stroke-width:1.8;fill:none"/>
<text x="262.0" y="211.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">FFN</text>
<line x1="262.0" y1="226.0" x2="262.0" y2="238.8" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M262.0 246.0 L258.3 237.8 L265.7 237.8 z" style="fill:var(--muted)"/>
<rect x="224.0" y="250.0" width="76.0" height="10.0" rx="3" style="fill:var(--accent)"/>
<line x1="396.0" y1="164.0" x2="396.0" y2="176.8" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M396.0 184.0 L392.3 175.8 L399.7 175.8 z" style="fill:var(--muted)"/>
<rect x="358.0" y="188.0" width="76.0" height="34.0" rx="5" style="stroke:var(--fg);stroke-width:1.8;fill:none"/>
<text x="396.0" y="211.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">FFN</text>
<line x1="396.0" y1="226.0" x2="396.0" y2="238.8" style="stroke:var(--muted);stroke-width:2;fill:none"/>
<path d="M396.0 246.0 L392.3 237.8 L399.7 237.8 z" style="fill:var(--muted)"/>
<rect x="358.0" y="250.0" width="76.0" height="10.0" rx="3" style="fill:var(--accent)"/>
<text x="262.0" y="286.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">还是 3 × 4096，交给下一层，一共 32 层</text>
</svg>
<figcaption>图 12　一层里的两件事。蓝色箭头是从前面的 token 取信息，只朝右，没有一根朝左；灰色竖箭头是从自己取。FFN 那一段，三列互不相干。</figcaption>
</figure>

看图里的蓝色箭头，它们只朝右：前面的能传给后面的，后面的不能传给前面的。因为写字的时候，后面的还没写出来。记住这一点，最后一站要用。

一层做完，形状还是 $3 \times 4096$，只是里面的数变了。32 层走完，「坐在」那一行的 4096 个数里，已经混进了「小」和「猫」的信息，不再只是「坐在」这个词本身。

这一层有多少参数？注意力里有 4 张表，名字叫 Q、K、V、O（它们各干什么，注意力那一讲讲）。Q 和 O 都是 $4096 \times 4096$；K 和 V 只有 $4096 \times 1024$，是为了省显存特意做小的，多头注意力那一讲讲怎么做到：

$$
\begin{aligned}
4096 \times 4096 &= 16{,}777{,}216 \\
4096 \times 1024 &= 4{,}194{,}304 \\[4pt]
\text{注意力} &= 2 \times 16{,}777{,}216 \\
&\quad + 2 \times 4{,}194{,}304 \\
&= 41{,}943{,}040
\end{aligned}
$$

FFN 里有 3 张表，每张都是 $4096 \times 14336$：

$$
\begin{aligned}
4096 \times 14336 &= 58{,}720{,}256 \\
\text{FFN} &= 3 \times 58{,}720{,}256 \\
&= 176{,}160{,}768
\end{aligned}
$$

FFN 是注意力的 4.2 倍。两样加起来是一层，再乘 32 层：

$$
\begin{aligned}
\text{一层} &= 41{,}943{,}040 + 176{,}160{,}768 \\
&= 218{,}103{,}808 \\
\text{32 层} &= 218{,}103{,}808 \times 32 \\
&= 6{,}979{,}321{,}856
\end{aligned}
$$

约 69.79 亿。模型的参数，绝大部分在这里。

## 第三站：输出投影，给每个候选打分

我们要的是「坐在」后面的下一个 token，所以只取**最后一行**的 4096 个数，前面两行用不着。

模型里还有一张大表，也是每个 token 一行，每行 4096 个数。拿最后一行，和表里的每一行**对应相乘再相加**，每个候选就得到一个分数。这个分数叫 **logit**，越大表示越适合接在后面。

4096 个数没法手算，缩成 3 个数示意。假设走完 32 层得到 $(1,\ 2,\ -1)$，候选「地」那一行是 $(0.4,\ 1.0,\ 0.4)$：

$$
\begin{aligned}
&1 \times 0.4 + 2 \times 1.0 + (-1) \times 0.4 \\
&= 0.4 + 2.0 - 0.4 = 2.0
\end{aligned}
$$

再挑 4 个候选，同样算：

| 候选 | 这一行（示意） | 对应相乘再相加 | 分数 |
| --- | --- | --- | --- |
| 地 | $(0.4,\ 1.0,\ 0.4)$ | $0.4 + 2.0 - 0.4$ | $2.0$ |
| 床 | $(0.5,\ 0.5,\ 0)$ | $0.5 + 1.0 - 0$ | $1.5$ |
| 窗 | $(0,\ 0.2,\ -0.6)$ | $0 + 0.4 + 0.6$ | $1.0$ |
| 门 | $(0.5,\ 0,\ 0)$ | $0.5 + 0 - 0$ | $0.5$ |
| 月 | $(0.2,\ 0.1,\ 0.4)$ | $0.2 + 0.2 - 0.4$ | $0$ |

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="只用最后一个位置的向量，算出每个候选的分数">
<text x="8.0" y="53.0" font-size="16" text-anchor="start" style="fill:var(--muted)">小</text>
<rect x="48.0" y="40.0" width="88.0" height="16.0" rx="3" style="fill:var(--line)"/>
<text x="8.0" y="109.0" font-size="16" text-anchor="start" style="fill:var(--muted)">猫</text>
<rect x="48.0" y="96.0" width="88.0" height="16.0" rx="3" style="fill:var(--line)"/>
<text x="8.0" y="165.0" font-size="16" text-anchor="start" style="fill:var(--fg)">坐在</text>
<rect x="48.0" y="152.0" width="88.0" height="16.0" rx="3" style="fill:var(--accent)"/>
<text x="8.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 32 层出来的 3 行</text>
<line x1="140.0" y1="160.0" x2="170.8" y2="160.0" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<path d="M178.0 160.0 L169.8 163.7 L169.8 156.3 z" style="fill:var(--accent)"/>
<rect x="182.0" y="100.0" width="118.0" height="78.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<text x="241.0" y="134.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">输出投影</text>
<text x="241.0" y="158.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">128,256 行</text>
<line x1="304.0" y1="139.0" x2="336.8" y2="139.0" style="stroke:var(--accent);stroke-width:2;fill:none"/>
<path d="M344.0 139.0 L335.8 142.7 L335.8 135.3 z" style="fill:var(--accent)"/>
<text x="352.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">候选</text>
<text x="472.0" y="18.0" font-size="14" text-anchor="end" style="fill:var(--muted)">分数</text>
<text x="356.0" y="48.0" font-size="17" text-anchor="start" style="fill:var(--fg)">地</text>
<text x="472.0" y="48.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--fg)">2.0</text>
<text x="356.0" y="80.0" font-size="17" text-anchor="start" style="fill:var(--fg)">床</text>
<text x="472.0" y="80.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--fg)">1.5</text>
<text x="356.0" y="112.0" font-size="17" text-anchor="start" style="fill:var(--fg)">窗</text>
<text x="472.0" y="112.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--fg)">1.0</text>
<text x="356.0" y="144.0" font-size="17" text-anchor="start" style="fill:var(--fg)">门</text>
<text x="472.0" y="144.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--fg)">0.5</text>
<text x="356.0" y="176.0" font-size="17" text-anchor="start" style="fill:var(--fg)">月</text>
<text x="472.0" y="176.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--fg)">0.0</text>
<text x="356.0" y="208.0" font-size="14" text-anchor="start" style="fill:var(--muted)">… 另外 128,251 个</text>
</svg>
<figcaption>图 13　输出投影只用最后一行（蓝色），前面两行不参与。5 个候选的分数是示意数字。</figcaption>
</figure>

真实的模型会给全部 128,256 个 token 都打一个分，这里只跟着这 5 个走到底，等于假设其余的分数都低到可以不计。

这张表的参数和第一站那张一样多：$525{,}336{,}576$ 个。（所以词表每多一个 token，这两张表各多一行，一共多 $2 \times 4096 = 8192$ 个参数。）现在可以把整个模型的参数加起来了。每一层里还有两处叫 Norm 的小零件（作用是把数的大小调匀，LayerNorm 那一讲讲），最后还有一处，每处 4096 个参数，一共 $(32 \times 2 + 1) \times 4096 = 266{,}240$ 个：

| 部分 | 参数量 | 占比 |
| --- | --- | --- |
| Embedding 查表 | 525,336,576 | 6.5% |
| 注意力，32 层 | 1,342,177,280 | 16.7% |
| FFN，32 层 | 5,637,144,576 | 70.2% |
| Norm | 266,240 | 不到 0.01% |
| 输出投影 | 525,336,576 | 6.5% |
| 合计 | 8,030,261,248 | 100% |

80.3 亿个，这就是名字里「8B」的意思（B 是 billion，十亿）。每个 2 字节，共 16.06 GB，正是硬件那一讲里那个「16 GB 的模型」的大小。

## 第四站：分数变成概率，再抽一个

有了分数，还要决定写哪个。最省事的是永远选分数最高的，但那样同一个问题每次都写出几乎一模一样的话，还容易翻来覆去说同一句。所以通常是**按概率抽**：分数高的更容易抽中，分数低的也有机会。

### 分数变概率：softmax

概率要满足两条：都是正数，加起来等于 1。分数可能是 0，也可能是负的，不能直接用。办法分两步：

**先取指数**，算 $e$ 的「分数」次方（$e \approx 2.718$，计算器上有 $e^x$ 键）。取完一定是正数，而且分数越高，取出来越大：

$$
\begin{aligned}
e^{2.0} &= 7.389 & e^{1.5} &= 4.482 \\
e^{1.0} &= 2.718 & e^{0.5} &= 1.649 \\
e^{0} &= 1.000
\end{aligned}
$$

**再各自除以总和。** 总和是

$$
\begin{aligned}
&7.389 + 4.482 + 2.718 \\
&+ 1.649 + 1.000 = 17.238
\end{aligned}
$$

所以「地」的概率是 $7.389 \div 17.238 = 0.429$（42.9%）。五个都算出来：

<figure class="fig">
<svg viewBox="0 0 480 214" role="img" aria-label="五个候选的分数和概率">
<text x="52.0" y="18.0" font-size="15" text-anchor="start" style="fill:var(--muted)">分数</text>
<text x="252.0" y="18.0" font-size="15" text-anchor="start" style="fill:var(--muted)">概率</text>
<text x="16.0" y="48.0" font-size="17" text-anchor="start" style="fill:var(--fg)">地</text>
<rect x="52.0" y="32.0" width="130.0" height="22.0" rx="3" style="fill:var(--line)"/>
<text x="190.0" y="49.0" font-size="16" text-anchor="start" style="fill:var(--muted)">2.0</text>
<rect x="252.0" y="32.0" width="150.0" height="22.0" rx="3" style="fill:var(--accent)"/>
<text x="410.0" y="49.0" font-size="16" text-anchor="start" style="fill:var(--accent)">42.9%</text>
<text x="16.0" y="84.0" font-size="17" text-anchor="start" style="fill:var(--fg)">床</text>
<rect x="52.0" y="68.0" width="97.5" height="22.0" rx="3" style="fill:var(--line)"/>
<text x="157.5" y="85.0" font-size="16" text-anchor="start" style="fill:var(--muted)">1.5</text>
<rect x="252.0" y="68.0" width="91.0" height="22.0" rx="3" style="fill:var(--accent)"/>
<text x="351.0" y="85.0" font-size="16" text-anchor="start" style="fill:var(--accent)">26.0%</text>
<text x="16.0" y="120.0" font-size="17" text-anchor="start" style="fill:var(--fg)">窗</text>
<rect x="52.0" y="104.0" width="65.0" height="22.0" rx="3" style="fill:var(--line)"/>
<text x="125.0" y="121.0" font-size="16" text-anchor="start" style="fill:var(--muted)">1.0</text>
<rect x="252.0" y="104.0" width="55.2" height="22.0" rx="3" style="fill:var(--accent)"/>
<text x="315.2" y="121.0" font-size="16" text-anchor="start" style="fill:var(--accent)">15.8%</text>
<text x="16.0" y="156.0" font-size="17" text-anchor="start" style="fill:var(--fg)">门</text>
<rect x="52.0" y="140.0" width="32.5" height="22.0" rx="3" style="fill:var(--line)"/>
<text x="92.5" y="157.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.5</text>
<rect x="252.0" y="140.0" width="33.5" height="22.0" rx="3" style="fill:var(--accent)"/>
<text x="293.5" y="157.0" font-size="16" text-anchor="start" style="fill:var(--accent)">9.6%</text>
<text x="16.0" y="192.0" font-size="17" text-anchor="start" style="fill:var(--fg)">月</text>
<rect x="52.0" y="176.0" width="0.8" height="22.0" rx="3" style="fill:var(--line)"/>
<text x="60.0" y="193.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.0</text>
<rect x="252.0" y="176.0" width="20.3" height="22.0" rx="3" style="fill:var(--accent)"/>
<text x="280.3" y="193.0" font-size="16" text-anchor="start" style="fill:var(--accent)">5.8%</text>
</svg>
<figcaption>图 14　左边分数每次少 0.5，是一级一级往下走；右边概率每次缩到上一个的 0.607 倍（4.482 ÷ 7.389 = 0.607），越往下降得越慢。</figcaption>
</figure>

这个「取指数，再除以总和」叫 **softmax**。为什么用指数、它还有什么性质，下一讲一步步讲。

「地」最高，但只有 42.9%。也就是说，按概率抽，有 57.1% 的机会抽到别的。

### 温度：让分布变尖或变平

第一个可以调的旋钮叫**温度** $T$。做法很简单：取指数之前，**先把每个分数除以 $T$**。

取 $T = 0.5$。除以 0.5 等于乘 2，分数变成 $4,\ 3,\ 2,\ 1,\ 0$，差距拉大了一倍。取指数，再除以总和 85.791：

| 候选 | 分数 ÷ 0.5 | 取指数 | 概率 |
| --- | --- | --- | --- |
| 地 | 4 | 54.598 | 63.6% |
| 床 | 3 | 20.086 | 23.4% |
| 窗 | 2 | 7.389 | 8.6% |
| 门 | 1 | 2.718 | 3.2% |
| 月 | 0 | 1.000 | 1.2% |

「地」从 42.9% 涨到 63.6%。

取 $T = 2$，分数减半，变成 $1,\ 0.75,\ 0.5,\ 0.25,\ 0$，差距缩小了一半。取指数得到 2.718、2.117、1.649、1.284、1.000，总和 8.768。各自除以总和，「地」只剩 31.0%，「月」反而从 5.8% 涨到 11.4%：

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="同一组分数在三种温度下的概率">
<text x="26.0" y="18.0" font-size="17" text-anchor="start"><tspan style="fill:var(--fg)" font-style="italic">T</tspan><tspan style="fill:var(--fg)"> = 0.5</tspan></text>
<text x="4.0" y="47.0" font-size="16" text-anchor="start" style="fill:var(--muted)">地</text>
<rect x="26.0" y="32.0" width="78.0" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="109.0" y="47.0" font-size="15" text-anchor="start" style="fill:var(--accent)">63.6</text>
<text x="4.0" y="81.0" font-size="16" text-anchor="start" style="fill:var(--muted)">床</text>
<rect x="26.0" y="66.0" width="28.7" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="59.7" y="81.0" font-size="15" text-anchor="start" style="fill:var(--accent)">23.4</text>
<text x="4.0" y="115.0" font-size="16" text-anchor="start" style="fill:var(--muted)">窗</text>
<rect x="26.0" y="100.0" width="10.6" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="41.6" y="115.0" font-size="15" text-anchor="start" style="fill:var(--accent)">8.6</text>
<text x="4.0" y="149.0" font-size="16" text-anchor="start" style="fill:var(--muted)">门</text>
<rect x="26.0" y="134.0" width="3.9" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="34.9" y="149.0" font-size="15" text-anchor="start" style="fill:var(--accent)">3.2</text>
<text x="4.0" y="183.0" font-size="16" text-anchor="start" style="fill:var(--muted)">月</text>
<rect x="26.0" y="168.0" width="1.4" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="32.4" y="183.0" font-size="15" text-anchor="start" style="fill:var(--accent)">1.2</text>
<text x="182.0" y="18.0" font-size="17" text-anchor="start"><tspan style="fill:var(--fg)" font-style="italic">T</tspan><tspan style="fill:var(--fg)"> = 1</tspan></text>
<text x="160.0" y="47.0" font-size="16" text-anchor="start" style="fill:var(--muted)">地</text>
<rect x="182.0" y="32.0" width="52.5" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="239.5" y="47.0" font-size="15" text-anchor="start" style="fill:var(--accent)">42.9</text>
<text x="160.0" y="81.0" font-size="16" text-anchor="start" style="fill:var(--muted)">床</text>
<rect x="182.0" y="66.0" width="31.9" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="218.9" y="81.0" font-size="15" text-anchor="start" style="fill:var(--accent)">26.0</text>
<text x="160.0" y="115.0" font-size="16" text-anchor="start" style="fill:var(--muted)">窗</text>
<rect x="182.0" y="100.0" width="19.3" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="206.3" y="115.0" font-size="15" text-anchor="start" style="fill:var(--accent)">15.8</text>
<text x="160.0" y="149.0" font-size="16" text-anchor="start" style="fill:var(--muted)">门</text>
<rect x="182.0" y="134.0" width="11.7" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="198.7" y="149.0" font-size="15" text-anchor="start" style="fill:var(--accent)">9.6</text>
<text x="160.0" y="183.0" font-size="16" text-anchor="start" style="fill:var(--muted)">月</text>
<rect x="182.0" y="168.0" width="7.1" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="194.1" y="183.0" font-size="15" text-anchor="start" style="fill:var(--accent)">5.8</text>
<text x="338.0" y="18.0" font-size="17" text-anchor="start"><tspan style="fill:var(--fg)" font-style="italic">T</tspan><tspan style="fill:var(--fg)"> = 2</tspan></text>
<text x="316.0" y="47.0" font-size="16" text-anchor="start" style="fill:var(--muted)">地</text>
<rect x="338.0" y="32.0" width="38.0" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="381.0" y="47.0" font-size="15" text-anchor="start" style="fill:var(--accent)">31.0</text>
<text x="316.0" y="81.0" font-size="16" text-anchor="start" style="fill:var(--muted)">床</text>
<rect x="338.0" y="66.0" width="29.6" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="372.6" y="81.0" font-size="15" text-anchor="start" style="fill:var(--accent)">24.1</text>
<text x="316.0" y="115.0" font-size="16" text-anchor="start" style="fill:var(--muted)">窗</text>
<rect x="338.0" y="100.0" width="23.0" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="366.0" y="115.0" font-size="15" text-anchor="start" style="fill:var(--accent)">18.8</text>
<text x="316.0" y="149.0" font-size="16" text-anchor="start" style="fill:var(--muted)">门</text>
<rect x="338.0" y="134.0" width="17.9" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="360.9" y="149.0" font-size="15" text-anchor="start" style="fill:var(--accent)">14.6</text>
<text x="316.0" y="183.0" font-size="16" text-anchor="start" style="fill:var(--muted)">月</text>
<rect x="338.0" y="168.0" width="14.0" height="20.0" rx="3" style="fill:var(--accent)"/>
<text x="357.0" y="183.0" font-size="15" text-anchor="start" style="fill:var(--accent)">11.4</text>
</svg>
<figcaption>图 15　同一组分数，三种温度（数字单位是 %）。从左到右，第一名越来越矮，最后一名越来越高，名次没有变。</figcaption>
</figure>

所以：**$T$ 小于 1，更稳，总写最有把握的；$T$ 大于 1，更随机，冷门的也常出来。** 名次始终不变，变的只是差距。

### top-p：砍掉尾巴

只靠温度还有个隐患。真实的候选有十几万个，每个冷门的概率都极小，可是加起来不小，偶尔就会抽到一个完全不通的。第二个旋钮 **top-p** 专门砍掉这条尾巴：从高到低排好，把概率一个个加起来，**加到 $p$ 为止，后面的都不要。**

取 $p = 0.9$，用 $T = 1$ 的那组概率：

| 候选 | 概率 | 加到这里 | 留不留 |
| --- | --- | --- | --- |
| 地 | 0.429 | 0.429 | 留，还不到 0.9 |
| 床 | 0.260 | 0.689 | 留，还不到 0.9 |
| 窗 | 0.158 | 0.846 | 留，还不到 0.9 |
| 门 | 0.096 | 0.942 | 留，加上它才过 0.9 |
| 月 | 0.058 | 1.000 | 不要 |

（表里的数都是先算准、再四舍五入到三位的，所以拿表里的数自己加，末位可能差 1。）

留下的 4 个加起来是 0.942，不是 1 了。各自再除以 0.942，就又变回合格的概率：「地」是 $0.429 \div 0.942 = 0.455$，「床」0.276，「窗」0.167，「门」0.102。

### 抽

最后真的抽一次。把 4 个候选按概率的宽窄排成一条，从 0 排到 1。让电脑给一个 0 到 1 之间的随机数，落在谁的格子里，就是谁：

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="top-p 截断与按概率抽签">
<text x="14.0" y="18.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 步：从高到低排开，过了 0.9 就停</text>
<rect x="15.0" y="52.0" width="191.8" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/>
<rect x="15.0" y="52.0" width="191.8" height="34.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/>
<text x="110.9" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">地</text>
<rect x="208.8" y="52.0" width="115.5" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/>
<rect x="208.8" y="52.0" width="115.5" height="34.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/>
<text x="266.5" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">床</text>
<rect x="326.3" y="52.0" width="69.3" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/>
<rect x="326.3" y="52.0" width="69.3" height="34.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/>
<text x="360.9" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">窗</text>
<rect x="397.5" y="52.0" width="41.2" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/>
<rect x="397.5" y="52.0" width="41.2" height="34.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/>
<text x="418.2" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">门</text>
<rect x="440.8" y="52.0" width="24.2" height="34.0" rx="3" style="stroke:var(--line);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/>
<text x="452.9" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">月</text>
<line x1="420.8" y1="42.0" x2="420.8" y2="52.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/>
<line x1="420.8" y1="86.0" x2="420.8" y2="92.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/>
<text x="420.8" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0.9</text>
<text x="207.8" y="108.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.429</text>
<text x="325.3" y="108.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.689</text>
<text x="396.5" y="108.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.846</text>
<text x="439.8" y="108.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.942</text>
<text x="14.0" y="146.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 2 步：剩下 4 个撑满 0 到 1，抽一个随机数</text>
<rect x="15.0" y="180.0" width="203.7" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/>
<rect x="15.0" y="180.0" width="203.7" height="34.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/>
<text x="116.8" y="203.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">地</text>
<rect x="220.7" y="180.0" width="122.8" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/>
<rect x="220.7" y="180.0" width="122.8" height="34.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/>
<text x="282.1" y="203.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">床</text>
<rect x="345.4" y="180.0" width="73.7" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/>
<rect x="345.4" y="180.0" width="73.7" height="34.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/>
<text x="382.3" y="203.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">窗</text>
<rect x="421.1" y="180.0" width="43.9" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/>
<rect x="421.1" y="180.0" width="43.9" height="34.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/>
<text x="443.1" y="203.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">门</text>
<line x1="149.6" y1="246.0" x2="149.6" y2="225.2" style="stroke:var(--warn);stroke-width:2.4;fill:none"/>
<path d="M149.6 218.0 L153.3 226.2 L145.9 226.2 z" style="fill:var(--warn)"/>
<text x="157.6" y="246.0" font-size="15" text-anchor="start" style="fill:var(--warn)">抽到 0.30，落在「地」</text>
<text x="14.0" y="172.0" font-size="13" text-anchor="start" style="fill:var(--muted)">0</text>
<text x="466.0" y="172.0" font-size="13" text-anchor="end" style="fill:var(--muted)">1</text>
<text x="219.7" y="172.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.455</text>
<text x="344.4" y="172.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.731</text>
<text x="420.1" y="172.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.898</text>
</svg>
<figcaption>图 16　格子的宽度就是概率。上面橙线标的是 0.9：「门」跨过了它，留下；「月」整个在它右边，去掉。</figcaption>
</figure>

这次随机数是 0.30。「地」占着 0 到 0.455 这一段，所以抽中「地」。要是随机数是 0.80，它比 0.731（「地」加「床」）大，比 0.898（再加「窗」）小，抽中的就是「窗」。

温度和 top-p 可以一起用，先温度，后 top-p。Meta 给 Llama 3 对话版配的默认值是 $T = 0.6$ 和 $p = 0.9$。

<details class="pause"><summary>停一下：同样 <i>T</i> = 1，把 top-p 从 0.9 改成 0.5，会留下几个候选？</summary>

「地」是 0.429，还不到 0.5，留下，继续。加上「床」是 0.689，过了 0.5，「床」也留下，到此为止。所以留下 2 个：地、床。

top-p 只看累计的概率，不管个数。分布越尖，留下的越少：$p = 0.9$ 时，$T = 0.5$ 留 3 个，$T = 1$ 留 4 个，$T = 2$ 五个全留。

</details>

## 第五站：接回去，再来一遍

抽中了「地」（编号 30590）。把它接在后面，输入变成「小猫坐在地」，再走一遍前四站，抽出下一个。假设后面依次抽到「上」「。」，最后抽到一个特殊的 token「结束」（编号 128001，意思是「写完了」）。程序看到它就停下，得到完整的一句：小猫坐在地上。

一共走了 4 遍，写出 4 个 token。这种「自己写出来，再接回去当输入」的方式叫**自回归**。

### 每遍要算多少

老老实实算的话，每一遍都把当前的整句话送进去：第 1 遍 3 个 token，第 2 遍 4 个，然后 5 个、6 个。

$$
3 + 4 + 5 + 6 = 18
$$

但是第 2 遍里，「小」「猫」「坐在」又算了一遍，结果和第 1 遍一模一样。为什么一样？因为第二站里每个 token **只往前看**，后面新接上「地」，前面三个根本看不见它，算出来的数自然不变。

既然不变，就存下来直接用。注意力里，后面的 token 要向前面的取信息，取的是每个 token 在每一层留下的两串数，也叫 K 和 V（就是用第二站那两张叫 K、V 的表算出来的，每串 1024 个数）。把它们存在显存里，叫 **KV Cache**。有了它，每遍只需要算新来的那一个：

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="四遍计算里每遍要算哪些 token">
<text x="138.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">每遍都从头算</text>
<text x="333.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">有 KV Cache</text>
<text x="68.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">小</text>
<text x="96.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">猫</text>
<text x="124.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">坐在</text>
<text x="152.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">地</text>
<text x="180.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">上</text>
<text x="208.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">。</text>
<text x="263.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">小</text>
<text x="291.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">猫</text>
<text x="319.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">坐在</text>
<text x="347.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">地</text>
<text x="375.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">上</text>
<text x="403.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">。</text>
<text x="472.0" y="42.0" font-size="14" text-anchor="end" style="fill:var(--muted)">写出</text>
<text x="8.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 1 遍</text>
<rect x="55.5" y="52.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="250.5" y="52.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="83.5" y="52.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="278.5" y="52.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="111.5" y="52.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="306.5" y="52.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<text x="144.0" y="72.0" font-size="15" text-anchor="start" style="fill:var(--fg)">3</text>
<text x="339.0" y="72.0" font-size="15" text-anchor="start" style="fill:var(--fg)">3</text>
<text x="472.0" y="72.0" font-size="15" text-anchor="end" style="fill:var(--warn)">地</text>
<text x="8.0" y="108.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 2 遍</text>
<rect x="55.5" y="88.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="251.5" y="89.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="83.5" y="88.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="279.5" y="89.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="111.5" y="88.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="307.5" y="89.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="139.5" y="88.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<rect x="334.5" y="88.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<text x="172.0" y="108.0" font-size="15" text-anchor="start" style="fill:var(--fg)">4</text>
<text x="367.0" y="108.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text>
<text x="472.0" y="108.0" font-size="15" text-anchor="end" style="fill:var(--warn)">上</text>
<text x="8.0" y="144.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 3 遍</text>
<rect x="55.5" y="124.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="251.5" y="125.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="83.5" y="124.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="279.5" y="125.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="111.5" y="124.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="307.5" y="125.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="139.5" y="124.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<rect x="335.5" y="125.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="167.5" y="124.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<rect x="362.5" y="124.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<text x="200.0" y="144.0" font-size="15" text-anchor="start" style="fill:var(--fg)">5</text>
<text x="395.0" y="144.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text>
<text x="472.0" y="144.0" font-size="15" text-anchor="end" style="fill:var(--warn)">。</text>
<text x="8.0" y="180.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 4 遍</text>
<rect x="55.5" y="160.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="251.5" y="161.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="83.5" y="160.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="279.5" y="161.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="111.5" y="160.0" width="25.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/>
<rect x="307.5" y="161.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="139.5" y="160.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<rect x="335.5" y="161.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="167.5" y="160.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<rect x="363.5" y="161.0" width="23.0" height="26.0" rx="4" style="stroke:var(--ok);stroke-width:1.6;fill:none"/>
<rect x="195.5" y="160.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<rect x="390.5" y="160.0" width="25.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.75"/>
<text x="228.0" y="180.0" font-size="15" text-anchor="start" style="fill:var(--fg)">6</text>
<text x="423.0" y="180.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text>
<text x="472.0" y="180.0" font-size="15" text-anchor="end" style="fill:var(--warn)">结束</text>
<text x="54.0" y="214.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">合计 18 个</text>
<text x="249.0" y="214.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">合计 6 个</text>
</svg>
<figcaption>图 17　实心格是这一遍要算的 token（蓝色是输入，橙色是模型自己写的），绿框是直接取用上一遍存下的结果。</figcaption>
</figure>

$$
3 + 1 + 1 + 1 = 6
$$

从 18 降到 6。这两种遍有自己的名字：

- **Prefill**：第 1 遍，把整段输入一次算完，顺便把 K、V 都存好。
- **Decode**：之后的每一遍，只算 1 个 token。

话越长，省得越多。输入 1,000 个 token、写出 500 个（两个数都是举例），不存要算 $1000 + 1001 + \cdots + 1499 = 624{,}750$ 个，存了只要 $1000 + 499 = 1{,}499$ 个，差 417 倍。

### 代价：显存

省下的计算是拿显存换的。每个 token 在每一层留下 K、V 两串，每串 1024 个数，共 32 层，每个数 2 字节：

$$
\begin{aligned}
2 \times 1024 \times 32 &= 65{,}536 \text{ 个数} \\
65{,}536 \times 2\ \text{B} &= 131{,}072\ \text{B}
\end{aligned}
$$

约 131 KB。我们这句话最后存了 6 个 token，还不到 1 MB。但对话会变长：Llama-3-8B 最多读 8,192 个 token，后来的 Llama-3.1-8B 参数量和这里算的一样，却能读 131,072 个。让它读一段 10 万 token 的长对话，就要存 $131\ \text{KB} \times 10 \text{ 万} \approx 13.1$ GB，快赶上模型本身的 16 GB 了。对话越长越占显存，原因就在这里。怎么把它压小，KV Cache 那一讲专门讲。

<details class="pause"><summary>停一下：给 AI 贴一篇很长的文章，它先愣一会儿，然后字才一个个往外蹦，而且越往后并不会明显变慢。这两段分别对应什么？</summary>

愣的那一会儿是 Prefill：整篇文章的 token 都要算完，才能抽出第一个字。文章越长，愣得越久。

往外蹦是 Decode：每遍只算 1 个 token。但每一遍仍要把全部参数从显存里读一遍，硬件那一讲算过，16 GB 的模型在 RTX 4090 上最快约 15.9 ms 一个，所以字是匀速往外蹦的。KV Cache 也在一点点变长，读它同样要时间；只要对话还没长到它能和 16 GB 的参数相比，就感觉不出变慢。

</details>

## 合起来看

「小猫坐在」走完一圈，每一步手里拿的是什么：

| 步骤 | 做了什么 | 得到什么 |
| --- | --- | --- |
| 分词 | 12 个字节合并 9 次 | 3 个编号 |
| 第一站 查表 | 每个编号取一行 | $3 \times 4096$ 个数 |
| 第二站 32 层 | 注意力往前看，FFN 各算各的 | 还是 $3 \times 4096$ |
| 第三站 输出投影 | 只取最后一行，和每个候选对应相乘再相加 | 128,256 个分数 |
| 第四站 采样 | 除以温度，softmax，top-p，抽签 | 1 个编号：30590，「地」 |
| 第五站 接回去 | 存好 K、V，只算新来的一个 | 下一圈的输入 |

训练的时候走的也是这条路，只是不抽签：文章里下一个 token 本来是什么，是现成的答案，拿模型给它的概率去比，概率低了就调参数。怎么调，梯度下降那一讲讲。而分词器的规则在那之前就已经定好，训练模型时不再改动。

## 实验里讲了什么

0. **真实分词器。** 用 GPT-4o 和 GPT-2 的分词规则切你输入的句子，看中文、英文、代码、emoji 各被切成什么样，编号和字节都看得到。
1. **亲手训练 BPE。** 用这一讲的四个词，一步步数相邻的对、合并、再数；语料可以改成自己的。
2. **用规则切新词。** 用实验 01 当前学到的规则切 lowest、slow，也可以输入自己的词。
3. **字节级 BPE 与中文。** 先把一个字拆成 UTF-8 字节，再在浏览器里用一段中文语料真的训练一个字节级 BPE，拖动合并次数，看碎片怎么长成字、再长成词。
4. **模型里的几站。** 选 Llama-3-8B、Llama-3-70B 或 GPT-2，按公开的结构参数看每一站的形状和参数量是怎么乘出来的。
5. **自回归。** 一遍一遍播放 Prefill 和 Decode，数每一遍要算几个 token，看 KV Cache 怎么变长。
6. **温度和 top-p。** 拖两个旋钮，看这一讲的 5 个候选怎么变；再换成一段中文语料上数出来的真实概率，让它一个字一个字写下去。

## 和前后两讲的关系

上一讲结尾留了一个问题：写代码的工具里那个「模型」，看到的文字是什么样子的？现在有了答案：一串整数，外加给下一个整数打分。硬件那一讲算过「写一个 token 要把参数全读一遍」，这一讲说清了那一遍里在算什么。

这一讲有几处只说了「先这么算」：向量是什么、「对应相乘再相加」为什么能打分、softmax 为什么用指数。下一讲就把这些数学一步一步算清楚。再往后，讲完随机数和方差，就拆开第二站的注意力，看 Q、K、V 到底在做什么。

## 延伸阅读

- Sennrich, Haddow, Birch, *[Neural Machine Translation of Rare Words with Subword Units](https://arxiv.org/abs/1508.07909)* (2016)：BPE 用于分词的出处，附了一段很短的 Python 程序
- Andrej Karpathy, *[Let's build the GPT Tokenizer](https://www.youtube.com/watch?v=zduSFxRajkE)*（视频）与配套代码 [minbpe](https://github.com/karpathy/minbpe)
- [Transformer Explainer](https://poloclub.github.io/transformer-explainer/)：在浏览器里跑 GPT-2，看每一站的数
- [AnimatedLLM](https://animatedllm.github.io/)：大模型生成过程的动画演示
