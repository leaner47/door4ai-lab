---
title: "同一个问题，为什么每次答案不一样：温度调到 0 也不一样"
description: "同一句话问两遍，答案常常不同。先用三个候选算清抽签能带来多大差别，再把温度调到 0，看它为什么还是会变：同样四个数，换个顺序相加，一个得 8，一个得 9，第一名就换了人。最后看 1000 遍的实测数据，和怎样才能每次都一样。六个可交互实验。"
pubDate: 2026-12-28
tags: ["LLM 推理", "随机种子", "浮点数", "可复现"]
lab: /labs/llm-nondeterminism/
series: ai-mastery
order: 13.5
---

<!-- 本文由 labs-src/llm-nondeterminism/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

答案会变，有两个来源。第一个是**抽签**：模型每写一个 token，都按概率从候选里抽一个，抽到的不同，后面就越写越不同。把温度调到 0 就不抽签了，直接取分数最高的那个。可是真去试，还是会变。第二个来源是**分数本身在晃**：分数是一长串数加起来的，计算机每加一次都要舍入，先加谁后加谁，结果会差一点；而加的先后，取决于显卡这一刻同时在给几个人算。两个候选咬得很近时，差这一点，第一名就换了人。

## 第一步：找到第一个不同的位置

问模型「上海在哪儿？」，同一句话问两遍。把两次的回答逐个 token 对齐：

<figure class="fig">
<svg viewBox="0 0 480 144" role="img" aria-label="同一个问题的两遍回答逐个 token 对齐">
<text x="8.0" y="35.0" font-size="15" text-anchor="start" style="fill:var(--muted)">第一遍</text><rect x="66.0" y="12.0" width="50.0" height="34.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="91.0" y="35.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">上海</text><rect x="122.0" y="12.0" width="34.0" height="34.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="139.0" y="35.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">在</text><rect x="162.0" y="12.0" width="50.0" height="34.0" rx="6" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><text x="187.0" y="35.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">中国</text><rect x="218.0" y="12.0" width="50.0" height="34.0" rx="6" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="243.0" y="35.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">东部</text><rect x="274.0" y="12.0" width="34.0" height="34.0" rx="6" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="291.0" y="35.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">。</text><text x="8.0" y="85.0" font-size="15" text-anchor="start" style="fill:var(--muted)">第二遍</text><rect x="66.0" y="62.0" width="50.0" height="34.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="91.0" y="85.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">上海</text><rect x="122.0" y="62.0" width="34.0" height="34.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="139.0" y="85.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">在</text><rect x="162.0" y="62.0" width="50.0" height="34.0" rx="6" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><text x="187.0" y="85.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">长江</text><rect x="218.0" y="62.0" width="66.0" height="34.0" rx="6" style="stroke:var(--warn);stroke-width:1.5;fill:none"/><text x="251.0" y="85.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">入海口</text><rect x="290.0" y="62.0" width="34.0" height="34.0" rx="6" style="stroke:var(--warn);stroke-width:1.5;fill:none"/><text x="307.0" y="85.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">。</text><line x1="187.0" y1="132.0" x2="187.0" y2="110.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M187.0 102.0 L191.1 111.1 L182.9 111.1 z" style="fill:var(--fg)"/><text x="202.0" y="131.0" font-size="16" text-anchor="start" style="fill:var(--fg)">第一个不同的位置</text>
</svg>
<figcaption>图 1　两遍回答逐个 token 对齐（一个框当作一个 token，真实的切法会更碎）。前两个相同，从第三个开始不同。</figcaption>
</figure>

前两个 token 一样，第三个不同，第四个也跟着不同（最后的句号碰巧一样）。后面不用逐个解释：模型每写出一个 token，都把它接到开头里，再去猜下一个。第一遍读到的是「上海在中国」，第二遍读到的是「上海在长江」，开头已经不同，自然各写各的。

所以只剩一个问题：第三个位置上，两遍读到的开头都是「上海在」，为什么选了不同的字？

Token 那一讲说过，模型给每个候选打一个分数，再用 softmax 变成概率。这里假设有三个候选，分数是 9、8.5、8.0625（这三个数是编的，整讲都用它们）。softmax 只看分数之间的差，先都减去 9，变成 0、−0.5、−0.9375，再取指数：

$$
\begin{aligned}
e^{0} &= 1 \\
e^{-0.5} &= 0.6065 \\
e^{-0.9375} &= 0.3916
\end{aligned}
$$

三个加起来是 1.9981，各自除以它：

| 候选 | 分数 | 概率 | 取整 |
| --- | --- | --- | --- |
| 中国 | 9 | 0.5005 | 0.5 |
| 长江 | 8.5 | 0.3035 | 0.3 |
| 东海 | 8.0625 | 0.1960 | 0.2 |

前半讲只用取整后的 0.5、0.3、0.2。分数 9、8.5、8.0625 后半讲还会回来。

顺便看一眼：「在中国东部」「在长江入海口」「在东海边上」，三种说法都对。答案不同，不等于有一个错了。

## 第二步：抽签用的随机数，是一个种子算出来的

抽的办法，Token 那一讲也讲过：把候选按概率排成一条，从 0 到 1。「中国」占 0 到 0.5，「长江」占 0.5 到 0.8，「东海」占 0.8 到 1。拿一个 0 到 1 之间的随机数，落在谁的格子里就是谁。

那么随机数从哪来？计算机不会掷骰子，它用一个公式，从上一个数算出下一个数。看一个最小的例子。手里有一个 0 到 15 之间的整数 $x$，下一个数这样算：

$$
x_{\text{下一个}} = (5x + 3)\ \text{除以}\ 16\ \text{的余数}
$$

得到的整数再除以 16，就是一个 0 到 1 之间的数。

第一个 $x$ 没有「上一个」，要从外面给。给的这个数叫**种子**（seed）。种子给 3：

- $5 \times 3 + 3 = 18$，除以 16 余 2。$2 / 16 = 0.125$，落在「中国」。
- 接着用 2 算：$5 \times 2 + 3 = 13$，余 13。$13 / 16 = 0.8125$，这是下一个岔口用的随机数。
- 再用 13 算：$5 \times 13 + 3 = 68$，余 4。$4 / 16 = 0.25$。

换一个种子，第一个数就不同。种子 5：$5 \times 5 + 3 = 28$，余 12，$12 / 16 = 0.75$，落在「长江」。种子 2：$5 \times 2 + 3 = 13$，余 13，$13 / 16 = 0.8125$，落在「东海」。

<figure class="fig">
<svg viewBox="0 0 480 132" role="img" aria-label="三个候选按概率排成一条，三个种子的第一个随机数各落在一格里">
<rect x="21.0" y="64.0" width="218.0" height="38.0" rx="3" style="fill:var(--accent)"/><text x="130.0" y="89.0" font-size="16" text-anchor="middle" style="fill:var(--bg)">中国</text><rect x="241.0" y="64.0" width="130.0" height="38.0" rx="3" style="fill:var(--warn)"/><text x="306.0" y="89.0" font-size="16" text-anchor="middle" style="fill:var(--bg)">长江</text><rect x="373.0" y="64.0" width="86.0" height="38.0" rx="3" style="fill:var(--ok)"/><text x="416.0" y="89.0" font-size="16" text-anchor="middle" style="fill:var(--bg)">东海</text><text x="20.0" y="122.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="240.0" y="122.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.5</text><text x="372.0" y="122.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.8</text><text x="460.0" y="122.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="75.0" y1="32.0" x2="75.0" y2="53.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M75.0 61.0 L70.9 51.9 L79.1 51.9 z" style="fill:var(--accent)"/><text x="75.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">种子 3：0.125</text><line x1="350.0" y1="32.0" x2="350.0" y2="53.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M350.0 61.0 L345.9 51.9 L354.1 51.9 z" style="fill:var(--warn)"/><text x="358.0" y="24.0" font-size="15" text-anchor="end" style="fill:var(--warn)">种子 5：0.75</text><line x1="377.5" y1="32.0" x2="377.5" y2="53.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M377.5 61.0 L373.4 51.9 L381.6 51.9 z" style="fill:var(--ok)"/><text x="369.5" y="24.0" font-size="15" text-anchor="start" style="fill:var(--ok)">种子 2：0.8125</text>
</svg>
<figcaption>图 2　横条的宽度就是概率。三个种子算出三个不同的随机数，落进三个不同的格子，抽中的字也就不同。</figcaption>
</figure>

真实的随机数公式要复杂得多，很久很久才会重复，但规矩一样：**种子定了，后面的每一个随机数就都定了**。只要候选的概率不变，同一个种子能把整次抽签原样重演。平时你没有指定种子，每次请求用的随机数都不同，抽中的字也就不同。

## 第三步：一个岔口，两遍选中同一个的机会

不指定种子，两遍在这个岔口上选中同一个，机会有多大？

- 两遍都抽中「中国」：$0.5 \times 0.5 = 0.25$。
- 两遍都抽中「长江」：$0.3 \times 0.3 = 0.09$。
- 两遍都抽中「东海」：$0.2 \times 0.2 = 0.04$。

三种情况不会同时发生，加起来：

$$
0.25 + 0.09 + 0.04 = 0.38
$$

<figure class="fig">
<svg viewBox="0 0 480 304" role="img" aria-label="边长为 1 的正方形，对角线上三块的面积就是两遍抽中同一个的机会">
<text x="221.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第一遍抽中谁</text><text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">第二遍</text><text x="8.0" y="40.0" font-size="15" text-anchor="start" style="fill:var(--muted)">抽中谁</text><text x="158.5" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">中国</text><text x="88.0" y="113.5" font-size="15" text-anchor="end" style="fill:var(--accent)">中国</text><rect x="97.0" y="47.0" width="123.0" height="123.0" rx="1" style="fill:var(--accent)"/><text x="158.5" y="113.5" font-size="16" text-anchor="middle" style="fill:var(--bg)">0.25</text><rect x="97.0" y="172.0" width="123.0" height="73.0" rx="1" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="97.0" y="247.0" width="123.0" height="48.0" rx="1" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="258.5" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">长江</text><text x="88.0" y="213.5" font-size="15" text-anchor="end" style="fill:var(--warn)">长江</text><rect x="222.0" y="47.0" width="73.0" height="123.0" rx="1" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="222.0" y="172.0" width="73.0" height="73.0" rx="1" style="fill:var(--warn)"/><text x="258.5" y="213.5" font-size="16" text-anchor="middle" style="fill:var(--bg)">0.09</text><rect x="222.0" y="247.0" width="73.0" height="48.0" rx="1" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="321.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">东海</text><text x="88.0" y="276.0" font-size="15" text-anchor="end" style="fill:var(--ok)">东海</text><rect x="297.0" y="47.0" width="48.0" height="123.0" rx="1" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="297.0" y="172.0" width="48.0" height="73.0" rx="1" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="297.0" y="247.0" width="48.0" height="48.0" rx="1" style="fill:var(--ok)"/><text x="321.0" y="276.0" font-size="16" text-anchor="middle" style="fill:var(--bg)">0.04</text><text x="362.0" y="150.0" font-size="15" text-anchor="start" style="fill:var(--fg)">有颜色的</text><text x="362.0" y="172.0" font-size="15" text-anchor="start" style="fill:var(--fg)">三块加起来</text><text x="362.0" y="200.0" font-size="22" text-anchor="start" font-weight="600" style="fill:var(--fg)">0.38</text>
</svg>
<figcaption>图 3　正方形的边长是 1，每条边都按 0.5、0.3、0.2 切开。只有对角线上的三块，两遍抽中的是同一个。</figcaption>
</figure>

只有 38%。一般地，候选的概率是 $p_1, p_2, p_3, \dots$，两遍相同的机会记作 $s$，就是每个概率平方，再加起来：

$$
s = p_1^2 + p_2^2 + p_3^2 + \cdots
$$

<details class="pause"><summary>停一下：如果只有两个候选，各占 0.5，两遍相同的机会是多少？换成 100 个候选，各占 0.01 呢？</summary>

两个候选：$0.5^2 + 0.5^2 = 0.25 + 0.25 = 0.5$。

100 个候选：每个是 $0.01^2 = 0.0001$，100 个加起来是 $0.01$，只有 1%。候选越多、分得越平均，两遍越难碰到一起；一个候选独占的概率越高，两遍越容易相同。

</details>

## 第四步：岔口一多，几乎不可能一字不差

一段话里往往不止一个岔口。假设有 3 个，每个的概率都是 0.5、0.3、0.2。想要两遍一字不差，三个岔口都得相同，机会相乘：

$$
\begin{aligned}
0.38 \times 0.38 &= 0.1444 \\
0.1444 \times 0.38 &= 0.0549
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="过每个岔口之后两遍仍然完全相同的机会">
<text x="112.0" y="30.0" font-size="16" text-anchor="end" style="fill:var(--fg)">还没到岔口</text><rect x="122.0" y="10.0" width="270.0" height="28.0" rx="3" style="fill:var(--accent)"/><text x="400.0" y="30.0" font-size="16" text-anchor="start" style="fill:var(--accent)">100%</text><text x="112.0" y="70.0" font-size="16" text-anchor="end" style="fill:var(--fg)">过 1 个岔口</text><rect x="122.0" y="50.0" width="102.6" height="28.0" rx="3" style="fill:var(--accent)"/><text x="232.6" y="70.0" font-size="16" text-anchor="start" style="fill:var(--accent)">38.0%</text><text x="112.0" y="110.0" font-size="16" text-anchor="end" style="fill:var(--fg)">过 2 个岔口</text><rect x="122.0" y="90.0" width="39.0" height="28.0" rx="3" style="fill:var(--accent)"/><text x="169.0" y="110.0" font-size="16" text-anchor="start" style="fill:var(--accent)">14.4%</text><text x="112.0" y="150.0" font-size="16" text-anchor="end" style="fill:var(--fg)">过 3 个岔口</text><rect x="122.0" y="130.0" width="14.8" height="28.0" rx="3" style="fill:var(--accent)"/><text x="144.8" y="150.0" font-size="16" text-anchor="start" style="fill:var(--accent)">5.5%</text>
</svg>
<figcaption>图 4　两遍到这里仍然一字不差的机会。每过一个岔口，蓝条就只剩下原来的 38%。</figcaption>
</figure>

只剩 5.5%。

真实的回答里，多数位置模型很有把握，两遍几乎总是相同。就算每个位置相同的机会高达 99%（假设的数），写 500 个 token 之后：

$$
0.99^{500} = 0.0066
$$

不到 1%。所以只要在抽签，长一点的回答两遍不同，才是正常情况。

## 第五步：把温度往 0 拖

Token 那一讲讲过温度 $T$：取指数之前，先把分数除以 $T$。取 $T = 0.5$，除以 0.5 就是乘 2，而

$$
e^{2 \times \text{分数}} = \left(e^{\text{分数}}\right)^2
$$

所以每个候选取指数后的值都变成原来的平方。概率和这些值成正比，也就按「原来概率的平方」重新分。0.5、0.3、0.2 平方之后是 0.25、0.09、0.04，总和 0.38，各自除以 0.38：

$$
\begin{aligned}
0.25 / 0.38 &= 0.658 \\
0.09 / 0.38 &= 0.237 \\
0.04 / 0.38 &= 0.105
\end{aligned}
$$

「中国」从 50% 涨到 65.8%。再算两遍相同的机会：

$$
\begin{aligned}
s &= 0.658^2 + 0.237^2 + 0.105^2 \\
&= 0.433 + 0.056 + 0.011 \\
&= 0.500
\end{aligned}
$$

从 38% 升到 50%。温度继续往下降，算法一样：除以 0.2 就是乘 5，按「原来概率的 5 次方」重新分；除以 0.1 就是乘 10，按 10 次方。次方越高，第一名占得越多：

| 温度 | 「中国」的概率 | 一个岔口相同 | 三个岔口都相同 |
| --- | --- | --- | --- |
| 1 | 50.0% | 38.0% | 5.5% |
| 0.5 | 65.8% | 50.0% | 12.5% |
| 0.2 | 91.9% | 85.0% | 61.4% |
| 0.1 | 99.4% | 98.8% | 96.4% |

温度正好是 0 时没法除，程序另外处理：不算概率，也不用随机数，直接取分数最高的那个。这叫**贪心**（greedy）。

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="一个岔口两遍相同的机会随温度变化">
<line x1="56.0" y1="206.0" x2="456.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="48.0" y="211.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="56.0" y1="162.0" x2="456.0" y2="162.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="48.0" y="167.0" font-size="14" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="56.0" y1="118.0" x2="456.0" y2="118.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="48.0" y="123.0" font-size="14" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="56.0" y1="74.0" x2="456.0" y2="74.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="48.0" y="79.0" font-size="14" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="56.0" y1="30.0" x2="456.0" y2="30.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="48.0" y="35.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100%</text><text x="56.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="156.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><text x="256.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="356.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.5</text><text x="456.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><polyline points="56.0,30.0 64.0,30.0 68.0,30.1 72.0,30.6 76.0,32.1 80.0,35.0 84.0,39.2 88.0,44.3 92.0,50.2 96.0,56.4 100.0,62.7 104.0,68.8 108.0,74.7 112.0,80.3 116.0,85.4 120.0,90.2 124.0,94.5 128.0,98.5 132.0,102.2 136.0,105.5 140.0,108.5 144.0,111.2 148.0,113.7 152.0,115.9 156.0,118.0 160.0,119.9 164.0,121.6 168.0,123.2 172.0,124.6 176.0,125.9 180.0,127.2 184.0,128.3 188.0,129.3 192.0,130.3 196.0,131.2 200.0,132.0 204.0,132.8 208.0,133.5 212.0,134.1 216.0,134.7 220.0,135.3 224.0,135.9 228.0,136.4 232.0,136.8 236.0,137.3 240.0,137.7 244.0,138.1 248.0,138.4 252.0,138.8 256.0,139.1 260.0,139.4 264.0,139.7 268.0,140.0 272.0,140.3 276.0,140.5 280.0,140.7 284.0,141.0 288.0,141.2 292.0,141.4 296.0,141.6 300.0,141.8 304.0,141.9 308.0,142.1 312.0,142.3 316.0,142.4 320.0,142.6 324.0,142.7 328.0,142.8 332.0,143.0 336.0,143.1 340.0,143.2 344.0,143.3 348.0,143.4 352.0,143.5 356.0,143.6 360.0,143.7 364.0,143.8 368.0,143.9 372.0,144.0 376.0,144.1 380.0,144.2 384.0,144.2 388.0,144.3 392.0,144.4 396.0,144.4 400.0,144.5 404.0,144.6 408.0,144.6 412.0,144.7 416.0,144.8 420.0,144.8 424.0,144.9 428.0,144.9 432.0,145.0 436.0,145.0 440.0,145.1 444.0,145.1 448.0,145.2 452.0,145.2 456.0,145.2" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><circle cx="56.0" cy="30.0" r="5.5" style="fill:var(--accent)"/><text x="56.0" y="17.0" font-size="15" text-anchor="start" style="fill:var(--fg)">温度 0：100%</text><circle cx="156.0" cy="118.0" r="5.5" style="fill:var(--accent)"/><text x="168.0" y="109.0" font-size="15" text-anchor="start" style="fill:var(--fg)">温度 0.5：50%</text><circle cx="256.0" cy="139.1" r="5.5" style="fill:var(--accent)"/><text x="268.0" y="130.1" font-size="15" text-anchor="start" style="fill:var(--fg)">温度 1：38%</text><text x="456.0" y="246.0" font-size="14" text-anchor="end" style="fill:var(--muted)">温度</text>
</svg>
<figcaption>图 5　一个岔口上，两遍选中同一个的机会。温度往左降到 0，机会升到 100%。</figcaption>
</figure>

照这个道理，温度 0 时同一句话问多少遍，答案都该一字不差。向量那一讲说过，$T$ 趋近 0 时「每次都抽到同一个」，说的就是这一层：分数给定，第一名就定了。

## 第六步：真去试，还是不一样

2025 年 9 月，Thinking Machines 拿 Qwen3-235B 做了一次实测：温度 0，同一句提示「Tell me about Richard Feynman」，跑 1000 遍，每遍写 1000 个 token。

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="温度 0 时同一句提示跑 1000 遍的结果">
<rect x="14.0" y="40.0" width="33.7" height="100.0" rx="2" style="fill:var(--line)"/><rect x="50.7" y="40.0" width="293.3" height="99.2" rx="2" style="fill:var(--accent)"/><rect x="50.7" y="151.2" width="293.3" height="0.8" rx="0" style="fill:var(--warn)"/><text x="14.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--fg)">前 102 个 token：1000 遍全相同</text><text x="195.8" y="96.0" font-size="16" text-anchor="middle" style="fill:var(--bg)">992 遍：Queens, New York</text><text x="53.7" y="174.0" font-size="16" text-anchor="start" style="fill:var(--warn)">8 遍：New York City</text><text x="358.0" y="72.0" font-size="16" text-anchor="start" style="fill:var(--fg)">写完时</text><text x="358.0" y="104.0" font-size="24" text-anchor="start" font-weight="600" style="fill:var(--fg)">80 种</text><text x="358.0" y="130.0" font-size="16" text-anchor="start" style="fill:var(--fg)">不同的回答</text>
</svg>
<figcaption>图 6　温度 0，同一句提示跑 1000 遍（数据来自 Thinking Machines，2025 年 9 月）。横向是 token 的位置，纵向是遍数，都按比例画；橙色那条细线就是 8 遍。</figcaption>
</figure>

- 前 102 个 token，1000 遍全都相同，一直写到「费曼 1918 年 5 月 11 日出生于」。
- 第 103 个 token 开始分岔：992 遍接着写 Queens, New York，8 遍写 New York City。（皇后区就在纽约市里，两种说法都对。）
- 写完时，一共有 80 种不同的回答，最常见的一种只出现了 78 次。

温度是 0，没有抽签，种子也就管不着它。提示一个字没改，模型的参数也没动。选字的办法只剩「取分数最高的」，既然选出来的字不同，就只有一种可能：**分数变了。**

同样的输入，同样的参数，分数怎么会变？

## 第七步：BF16 的格子，数越大格子越宽

先看计算机怎么存一个数。模型量化那一讲讲过 BF16：每个数写成「一点几，乘上 2 的几次方」，小数部分只有 7 位，能把 0 到 1 分成 $2^7 = 128$ 份。那里只说「差一点点没关系」，这里要看清楚这一点点有多大。

- 8 到 16 之间的数，写成（一点几）$\times 8$。小数部分每走一份，数就变 $8 / 128 = 0.0625$。
- 128 到 256 之间的数，写成（一点几）$\times 128$。每走一份，数就变 $128 / 128 = 1$。

所以可以把 BF16 想成一排格线，只有格线上的数存得下。数越大，格子越宽：8 附近一格是 0.0625，128 往上一格是 1。

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="BF16 在 8 附近和 128 附近的格线，按同一比例画">
<text x="12.0" y="28.0" font-size="15" text-anchor="start" style="fill:var(--fg)">8 到 16 之间：一格 0.0625</text><line x1="12.0" y1="62.0" x2="464.0" y2="62.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="19.0" y1="53.0" x2="19.0" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="28.1" y1="53.0" x2="28.1" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="37.2" y1="53.0" x2="37.2" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="46.4" y1="53.0" x2="46.4" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="55.5" y1="53.0" x2="55.5" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="64.6" y1="53.0" x2="64.6" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="73.8" y1="53.0" x2="73.8" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="82.9" y1="53.0" x2="82.9" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="92.0" y1="53.0" x2="92.0" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="101.1" y1="53.0" x2="101.1" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="110.2" y1="53.0" x2="110.2" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="119.4" y1="53.0" x2="119.4" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="128.5" y1="53.0" x2="128.5" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="137.6" y1="53.0" x2="137.6" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="146.8" y1="53.0" x2="146.8" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="155.9" y1="53.0" x2="155.9" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="165.0" y1="53.0" x2="165.0" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="174.1" y1="53.0" x2="174.1" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="183.2" y1="53.0" x2="183.2" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="192.4" y1="53.0" x2="192.4" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="201.5" y1="53.0" x2="201.5" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="210.6" y1="53.0" x2="210.6" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="219.8" y1="53.0" x2="219.8" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="228.9" y1="53.0" x2="228.9" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="238.0" y1="53.0" x2="238.0" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="247.1" y1="53.0" x2="247.1" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="256.2" y1="53.0" x2="256.2" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="265.4" y1="53.0" x2="265.4" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="274.5" y1="53.0" x2="274.5" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="283.6" y1="53.0" x2="283.6" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="292.8" y1="53.0" x2="292.8" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="301.9" y1="53.0" x2="301.9" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="311.0" y1="53.0" x2="311.0" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="320.1" y1="53.0" x2="320.1" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="329.2" y1="53.0" x2="329.2" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="338.4" y1="53.0" x2="338.4" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="347.5" y1="53.0" x2="347.5" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="356.6" y1="53.0" x2="356.6" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="365.8" y1="53.0" x2="365.8" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="374.9" y1="53.0" x2="374.9" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="384.0" y1="53.0" x2="384.0" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="393.1" y1="53.0" x2="393.1" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="402.2" y1="53.0" x2="402.2" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="411.4" y1="53.0" x2="411.4" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="420.5" y1="53.0" x2="420.5" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="429.6" y1="53.0" x2="429.6" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="438.8" y1="53.0" x2="438.8" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="447.9" y1="53.0" x2="447.9" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="457.0" y1="53.0" x2="457.0" y2="71.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="19.0" y="90.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><text x="165.0" y="90.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">9</text><text x="311.0" y="90.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">10</text><text x="457.0" y="90.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">11</text><text x="12.0" y="138.0" font-size="15" text-anchor="start" style="fill:var(--fg)">128 到 256 之间：一格 1</text><line x1="12.0" y1="172.0" x2="464.0" y2="172.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="19.0" y1="163.0" x2="19.0" y2="181.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="92.0" y1="163.0" x2="92.0" y2="181.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="165.0" y1="163.0" x2="165.0" y2="181.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="238.0" y1="163.0" x2="238.0" y2="181.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><line x1="384.0" y1="163.0" x2="384.0" y2="181.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="92.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">127</text><text x="238.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">128</text><text x="384.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">129</text><circle cx="238.0" cy="172.0" r="6" style="fill:var(--accent)"/><circle cx="311.0" cy="172.0" r="6" style="fill:var(--bg);stroke:var(--warn);stroke-width:2"/><path d="M311.0 160 Q274.5 132 250.0 154" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M242.0 161 l3 -11.5 l7.5 8 z" style="fill:var(--warn)"/><text x="311.0" y="150.0" font-size="15" text-anchor="start" style="fill:var(--warn)">128.5</text>
</svg>
<figcaption>图 7　两条线用同一把尺子画，每根竖线是 BF16 存得下的一个数。128 左边一格还是 0.5，右边一格就是 1，所以 128.5 没有自己的格线。</figcaption>
</figure>

一个数落在两条格线之间，就挪到最近的一条。那 128.5 呢？它在 128 和 129 的正中间，两边一样近。规定是去「份数」为偶数的那条：128 的小数部分是第 0 份，129 是第 1 份，0 是偶数，所以 128.5 存成 **128**。

<details class="pause"><summary>停一下：1000 附近，BF16 一格有多宽？1001 能不能存准？</summary>

1000 在 512 到 1024 之间，写成（一点几）$\times 512$，一格是 $512 / 128 = 4$。格线是 …996、1000、1004…，1001 离 1000 最近，存成 1000。

</details>

## 第八步：四个数，两种加法顺序

候选的分数是怎么来的？Token 那一讲的第三站：拿一串数和另一串数对应相乘，再全部加起来。假设「中国」的分数由四个乘积相加（也是编的）：

$$
128 + 0.5 + 0.5 - 120 = 9
$$

用笔算，先加哪个都是 9。让计算机用 BF16 算，每加一次，和都要存回格线上。

**从左往右加：**

1. $128 + 0.5 = 128.5$，存成 128。这个 0.5 丢了。
2. $128 + 0.5 = 128.5$，又存成 128。第二个 0.5 也丢了。
3. $128 - 120 = 8$，格线上有 8，存成 8。

**先加两个 0.5：**

1. $0.5 + 0.5 = 1$，存成 1。
2. $128 + 1 = 129$，格线上有 129，存成 129。
3. $129 - 120 = 9$，存成 9。

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="同样四个数按两种顺序相加，每一步存成 BF16">
<text x="118.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">从左往右加</text><rect x="8.0" y="38.0" width="220.0" height="40.0" rx="6" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="20.0" y="64.0" font-size="16" text-anchor="start" style="fill:var(--fg)">128 + 0.5 = 128.5</text><text x="216.0" y="64.0" font-size="16" text-anchor="end" style="fill:var(--warn)">存成 128</text><line x1="118.0" y1="79.0" x2="118.0" y2="85.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M118.0 93.0 L113.9 83.9 L122.1 83.9 z" style="fill:var(--muted)"/><rect x="8.0" y="94.0" width="220.0" height="40.0" rx="6" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="20.0" y="120.0" font-size="16" text-anchor="start" style="fill:var(--fg)">128 + 0.5 = 128.5</text><text x="216.0" y="120.0" font-size="16" text-anchor="end" style="fill:var(--warn)">存成 128</text><line x1="118.0" y1="135.0" x2="118.0" y2="141.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M118.0 149.0 L113.9 139.9 L122.1 139.9 z" style="fill:var(--muted)"/><rect x="8.0" y="150.0" width="220.0" height="40.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="20.0" y="176.0" font-size="16" text-anchor="start" style="fill:var(--fg)">128 − 120 = 8</text><text x="216.0" y="176.0" font-size="16" text-anchor="end" style="fill:var(--muted)">存成 8</text><text x="362.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">先加两个 0.5</text><rect x="252.0" y="38.0" width="220.0" height="40.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="264.0" y="64.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.5 + 0.5 = 1</text><text x="460.0" y="64.0" font-size="16" text-anchor="end" style="fill:var(--muted)">存成 1</text><line x1="362.0" y1="79.0" x2="362.0" y2="85.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M362.0 93.0 L357.9 83.9 L366.1 83.9 z" style="fill:var(--muted)"/><rect x="252.0" y="94.0" width="220.0" height="40.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="264.0" y="120.0" font-size="16" text-anchor="start" style="fill:var(--fg)">128 + 1 = 129</text><text x="460.0" y="120.0" font-size="16" text-anchor="end" style="fill:var(--muted)">存成 129</text><line x1="362.0" y1="135.0" x2="362.0" y2="141.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M362.0 149.0 L357.9 139.9 L366.1 139.9 z" style="fill:var(--muted)"/><rect x="252.0" y="150.0" width="220.0" height="40.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="264.0" y="176.0" font-size="16" text-anchor="start" style="fill:var(--fg)">129 − 120 = 9</text><text x="460.0" y="176.0" font-size="16" text-anchor="end" style="fill:var(--muted)">存成 9</text><text x="118.0" y="224.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--accent)">得 8</text><text x="362.0" y="224.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--accent)">得 9</text>
</svg>
<figcaption>图 8　同样四个数，两种顺序。橙色的两步各丢掉了一个 0.5；右边先把两个 0.5 凑成 1，一点没丢。</figcaption>
</figure>

同样四个数，一个得 8，一个得 9。0.5 在 128 这里只有半格宽，一个一个往上加，每次都停在两条格线正中间，每次都被挪回 128；先把两个凑到一起，就够一整格了。写成式子，浮点数的加法不满足结合律：

$$
(a + b) + c \neq a + (b + c)
$$

<details class="pause"><summary>停一下：按 128、0.5、−120、0.5 的顺序，从左往右加，得多少？</summary>

$128 + 0.5 = 128.5$，存成 128；$128 - 120 = 8$；$8 + 0.5 = 8.5$，8 附近一格是 0.0625，8.5 正好在格线上，存成 8.5。

四个数一共有 24 种排法，从左往右加，16 种得 9，4 种得 8.5，4 种得 8。实验 03 会把它们全部试一遍。

</details>

## 第九步：第一名换了人

把两个结果放回三个候选中间。「长江」8.5、「东海」8.0625 都没有动：

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="两种加法顺序下三个候选的分数位置">
<text x="8.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--fg)">从左往右加：「中国」得 8</text><line x1="20.0" y1="72.0" x2="460.0" y2="72.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="100.0" y1="66.0" x2="100.0" y2="78.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="100.0" y="98.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><line x1="240.0" y1="66.0" x2="240.0" y2="78.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="240.0" y="98.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8.5</text><line x1="380.0" y1="66.0" x2="380.0" y2="78.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="380.0" y="98.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">9</text><circle cx="117.5" cy="72.0" r="6" style="fill:var(--ok)"/><text x="123.5" y="58.0" font-size="15" text-anchor="start" style="fill:var(--ok)">东海</text><circle cx="240.0" cy="72.0" r="6" style="fill:var(--warn)"/><text x="240.0" y="58.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">长江：第一名</text><circle cx="100.0" cy="72.0" r="6" style="fill:var(--accent)"/><text x="94.0" y="58.0" font-size="15" text-anchor="end" style="fill:var(--accent)">中国</text><text x="8.0" y="130.0" font-size="15" text-anchor="start" style="fill:var(--fg)">先加两个 0.5：「中国」得 9</text><line x1="20.0" y1="178.0" x2="460.0" y2="178.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="100.0" y1="172.0" x2="100.0" y2="184.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="100.0" y="204.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><line x1="240.0" y1="172.0" x2="240.0" y2="184.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="240.0" y="204.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8.5</text><line x1="380.0" y1="172.0" x2="380.0" y2="184.0" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="380.0" y="204.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">9</text><circle cx="117.5" cy="178.0" r="6" style="fill:var(--ok)"/><text x="123.5" y="164.0" font-size="15" text-anchor="start" style="fill:var(--ok)">东海</text><circle cx="240.0" cy="178.0" r="6" style="fill:var(--warn)"/><text x="240.0" y="164.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">长江</text><circle cx="380.0" cy="178.0" r="6" style="fill:var(--accent)"/><text x="380.0" y="164.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">中国：第一名</text>
</svg>
<figcaption>图 9　横轴是分数。「长江」和「东海」没有动，只有「中国」从 8 跳到 9，第一名就换了人。</figcaption>
</figure>

- 「中国」得 9：它最高，温度 0 写「中国」。
- 「中国」得 8：「长江」最高，温度 0 写「长江」。

温度 0 只认第一名，不管领先多少。领先 0.5 分和领先 50 分，写出来的是同一个字；可只要第一名换了，字就换了，后面整篇都跟着换。

温度不是 0 也一样受影响。温度 1 时，得 9 的「中国」概率是 50.0%，得 8 时只有 26.9%。就算随机数一样，格子的边界挪了，也可能落进别人的格子。

## 第十步：谁改了加法的顺序

计算机不会无缘无故换顺序。要看这些加法在显卡里是怎么分工的。

显卡里有很多个计算单元，同时干活。推理服务那一讲讲过，同一时刻的很多个用户会拼成一批，一起算。假设显卡有 4 个单元。为了简单，每个人只算一个分数，也就是把一行 8 个数加起来。你的 8 个数，就是刚才那四个，再补上四个 0：

$$
128,\ 0,\ 0.5,\ 0.5,\ -120,\ 0,\ 0,\ 0
$$

补 0 不改变和，也不改变先后，只是为了等会儿好切。

**这一批有 4 个人。** 4 行，4 个单元，一人一行正好。你的一行全归单元 1，从头加到尾：和「从左往右加」一样，得 8。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="一批四个人时，每个单元负责一个人的一整行">
<text x="61.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">单元 1</text><rect x="6.0" y="30.0" width="110.0" height="176.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="13.0" y="38.0" width="96.0" height="162.0" rx="4" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="61.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">128</text><text x="61.0" y="76.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><text x="61.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.5</text><text x="61.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.5</text><text x="61.0" y="133.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">−120</text><text x="61.0" y="152.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><text x="61.0" y="171.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><text x="61.0" y="190.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><text x="61.0" y="228.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">得 8</text><text x="180.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">单元 2</text><rect x="125.0" y="30.0" width="110.0" height="176.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="132.0" y="38.0" width="96.0" height="30.0" rx="4" style="fill:var(--line)"/><text x="180.0" y="58.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2 号的整行</text><text x="299.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">单元 3</text><rect x="244.0" y="30.0" width="110.0" height="176.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="251.0" y="38.0" width="96.0" height="30.0" rx="4" style="fill:var(--line)"/><text x="299.0" y="58.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3 号的整行</text><text x="418.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">单元 4</text><rect x="363.0" y="30.0" width="110.0" height="176.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="370.0" y="38.0" width="96.0" height="30.0" rx="4" style="fill:var(--line)"/><text x="418.0" y="58.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4 号的整行</text>
</svg>
<figcaption>图 10　这一批有 4 个人（你是 1 号）。4 个单元一人管一整行，你的 8 个数由单元 1 从头加到尾。</figcaption>
</figure>

**这一批只有你一个人。** 还是一人一行的话，3 个单元闲着。为了快，就把你的一行切成 4 段，每个单元加一段，再把四个结果合并。单元 1 加 $128 + 0 = 128$，单元 2 加 $0.5 + 0.5 = 1$，单元 3 加 $-120 + 0 = -120$，单元 4 加 $0 + 0 = 0$。合并时 $128 + 1 = 129$，$129 - 120 = 9$，$9 + 0 = 9$：

<figure class="fig">
<svg viewBox="0 0 480 278" role="img" aria-label="一批只有你一个人时，你的一行被切成四段分给四个单元">
<text x="61.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">单元 1</text><rect x="6.0" y="30.0" width="110.0" height="176.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="13.0" y="38.0" width="96.0" height="48.0" rx="4" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="61.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">128</text><text x="61.0" y="76.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><text x="61.0" y="228.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">得 128</text><text x="180.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">单元 2</text><rect x="125.0" y="30.0" width="110.0" height="176.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="132.0" y="38.0" width="96.0" height="48.0" rx="4" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="180.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.5</text><text x="180.0" y="76.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.5</text><text x="180.0" y="228.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">得 1</text><text x="299.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">单元 3</text><rect x="244.0" y="30.0" width="110.0" height="176.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="251.0" y="38.0" width="96.0" height="48.0" rx="4" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="299.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">−120</text><text x="299.0" y="76.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><text x="299.0" y="228.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">得 −120</text><text x="418.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">单元 4</text><rect x="363.0" y="30.0" width="110.0" height="176.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="370.0" y="38.0" width="96.0" height="48.0" rx="4" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="418.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><text x="418.0" y="76.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><text x="418.0" y="228.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">得 0</text><text x="240.0" y="264.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">合并：128 + 1 − 120 + 0 = 9</text>
</svg>
<figcaption>图 11　这一批只有你一个人。你的 8 个数切成 4 段，每个单元加一段，最后合并。两个 0.5 正好分在同一段里。</figcaption>
</figure>

你的 8 个数没变，得到的分数从 8 变成了 9。切不切、切成几段，取决于这一批有几个人。而推理服务那一讲说过，连续批处理每一步都在换人：有人说完走了，有人刚进来。**你的提示没变，变的是同一时刻还有多少人在用。**

真实的显卡库也是这个思路：人多时，每个单元独自加完一整行；人少时，为了不让单元闲着，就把一行拆开。一批的人数叫 batch 大小，所以这件事的准确说法是：**结果会随 batch 大小变**。除了人数，长提示是一口气读完还是分块读、前面有没有现成的 KV cache 可用，也会改变注意力里那一长串数怎么分段。

有两个常见的误会，在这里可以排除。

**不是显卡算得随机。** 一种流行的说法是，很多单元同时算，谁先算完谁先加，所以每次顺序不同。Thinking Machines 做了检查：同一张显卡上，同样的两个矩阵乘 1000 遍，结果每一位都相同。大模型写字时用到的这些计算，只要这一批的人数和切法一样，结果就一样。

**也不是别人的内容混进了你的回答。** 别人的数在别人的行里，从来没有和你的数加到一起。影响你的只是「有几个人、你的一行怎么切」，不是「他们说了什么」。

<details class="pause"><summary>停一下：这一批有 2 个人，每人分到 2 个单元，你的一行切成 2 段，得多少？</summary>

单元 1 加前 4 个：$128 + 0 = 128$，$128 + 0.5$ 存成 128，再加 0.5 还是 128。单元 2 加后 4 个：−120。合并：$128 - 120 = 8$。

和 4 个人时一样，得 8。切法变了，和不一定变，要看小数是不是正好被分到一起。

</details>

## 第十一步：真实的显卡没有这么粗

前面四个数是特意挑的，每加一次就丢一次。真实的显卡细得多：H100 这类卡做 BF16 的矩阵乘法时，中间的累加用 FP32，全部加完才存成 BF16。FP32 的小数部分有 23 位，比 BF16 多 16 位，格子细 $2^{16} = 65{,}536$ 倍。用 FP32 加那四个数，怎么排都得 9。

可是真实的一行也长得多。Llama-3-8B 的一行有 4096 个数，要加 4095 次，每次都有一点舍入。我们用随机数模拟了 100,000 行，每行 4096 项，每一项是两个随机的 BF16 数的乘积。用 FP32 加两遍，一遍不切，一遍切成 4 段：

- 有 93.7% 的行，两遍的和不完全相同，差别大多只有百万分之几。
- 存成 BF16 之后，绝大多数差别被抹平了，只有 37 行还不同。

这 37 行是怎么回事？看其中一行。不切得 12.7812433，切 4 段得 12.7812567，只差 0.0000134。但 BF16 在这里的两条格线是 12.75 和 12.8125，正中间是 12.78125，两个和恰好落在它的两边：

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="两个几乎相同的和落在 BF16 两条格线正中间的两侧">
<text x="12.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--fg)">BF16 的两条相邻格线</text><line x1="20.0" y1="62.0" x2="460.0" y2="62.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="60.0" y1="52.0" x2="60.0" y2="72.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><line x1="420.0" y1="52.0" x2="420.0" y2="72.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="60.0" y="92.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">12.75</text><text x="420.0" y="92.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">12.8125</text><line x1="240.0" y1="46.0" x2="240.0" y2="78.0" style="stroke:var(--fg);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/><text x="240.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">正中间 12.78125</text><line x1="236.0" y1="80.0" x2="30.0" y2="142.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><line x1="244.0" y1="80.0" x2="450.0" y2="142.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="240.0" y="136.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">放大约 2,900 倍</text><line x1="20.0" y1="176.0" x2="460.0" y2="176.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="240.0" y1="160.0" x2="240.0" y2="192.0" style="stroke:var(--fg);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/><circle cx="128.7" cy="176.0" r="6" style="fill:var(--accent)"/><text x="128.7" y="162.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">不切</text><text x="128.7" y="206.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">12.7812433</text><circle cx="351.3" cy="176.0" r="6" style="fill:var(--accent)"/><text x="351.3" y="162.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">切 4 段</text><text x="351.3" y="206.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">12.7812567</text><line x1="114.7" y1="222.0" x2="78.7" y2="222.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M70.7 222.0 L79.9 217.9 L79.9 226.1 z" style="fill:var(--warn)"/><text x="62.7" y="227.0" font-size="15" text-anchor="end" style="fill:var(--warn)">12.75</text><line x1="365.3" y1="222.0" x2="397.3" y2="222.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M405.3 222.0 L396.1 226.1 L396.1 217.9 z" style="fill:var(--warn)"/><text x="411.3" y="227.0" font-size="15" text-anchor="start" style="fill:var(--warn)">12.8125</text>
</svg>
<figcaption>图 12　模拟出来的一行，4096 项。两种切法的和只差 0.0000134，却落在正中间的两边，存成 BF16 就差了整整一格。</figcaption>
</figure>

于是一个存成 12.75，一个存成 12.8125，差了整整一格。

这种巧合很少，换几组随机数再试，每 10 万行有 37 到 49 行。但写一个 token 要算的行数太多了。Llama-3-8B 每层有七个矩阵（注意力四个，MLP 三个），一共输出 43,008 个数，每个数就是一行的和；32 层，再加上给 128,256 个候选打分：

$$
32 \times 43{,}008 + 128{,}256 = 1{,}504{,}512
$$

约 150 万行。按每 10 万行 37 行推算，每写一个 token，大约有 560 个中间结果会差一格。这些差别往后面的层传，最后的分数也就跟着晃一点点。（随机数不是真实的权重，MLP 里还有一行 14,336 项的，这个数只看量级。）

## 第十二步：为什么前 102 个 token 都一样

分数一直在晃，为什么实测里前 102 个 token 遍遍相同？因为要换字，晃动得超过第一名的领先幅度。

实验页里放了一个真的能写字的小模型，9,489 个参数，读过 96 段介绍上海的短文，一个字当一个 token。给它开头「上海在」，温度 0，写 84 个字。它写一个字只算 137 行，为了看得见舍入，让它每加一次都存成 BF16。每一步第一名领先第二名多少分：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="小模型写每个字时第一名领先第二名多少分">
<text x="8.0" y="18.0" font-size="15" text-anchor="start" style="fill:var(--muted)">第一名领先多少分</text><line x1="50.0" y1="165.2" x2="468.0" y2="165.2" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="170.2" font-size="13" text-anchor="end" style="fill:var(--muted)">0.0625</text><line x1="50.0" y1="134.5" x2="468.0" y2="134.5" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="139.5" font-size="13" text-anchor="end" style="fill:var(--muted)">0.25</text><line x1="50.0" y1="103.7" x2="468.0" y2="103.7" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="108.7" font-size="13" text-anchor="end" style="fill:var(--muted)">1</text><line x1="50.0" y1="72.9" x2="468.0" y2="72.9" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="77.9" font-size="13" text-anchor="end" style="fill:var(--muted)">4</text><line x1="50.0" y1="42.2" x2="468.0" y2="42.2" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="47.2" font-size="13" text-anchor="end" style="fill:var(--muted)">16</text><line x1="50.0" y1="196.0" x2="468.0" y2="196.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.5" y1="196.0" x2="52.5" y2="119.1" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="52.5" cy="119.1" r="2.4" style="fill:var(--accent)"/><line x1="57.4" y1="196.0" x2="57.4" y2="51.9" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="57.4" cy="51.9" r="2.4" style="fill:var(--accent)"/><line x1="62.3" y1="196.0" x2="62.3" y2="51.4" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="62.3" cy="51.4" r="2.4" style="fill:var(--accent)"/><line x1="67.2" y1="196.0" x2="67.2" y2="50.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="67.2" cy="50.5" r="2.4" style="fill:var(--accent)"/><line x1="72.1" y1="196.0" x2="72.1" y2="50.3" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="72.1" cy="50.3" r="2.4" style="fill:var(--accent)"/><line x1="77.0" y1="196.0" x2="77.0" y2="50.0" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="77.0" cy="50.0" r="2.4" style="fill:var(--accent)"/><line x1="82.0" y1="196.0" x2="82.0" y2="49.2" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="82.0" cy="49.2" r="2.4" style="fill:var(--accent)"/><line x1="86.9" y1="196.0" x2="86.9" y2="47.9" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="86.9" cy="47.9" r="2.4" style="fill:var(--accent)"/><line x1="91.8" y1="196.0" x2="91.8" y2="49.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="91.8" cy="49.8" r="2.4" style="fill:var(--accent)"/><line x1="96.7" y1="196.0" x2="96.7" y2="46.2" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="96.7" cy="46.2" r="2.4" style="fill:var(--accent)"/><line x1="101.6" y1="196.0" x2="101.6" y2="49.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="101.6" cy="49.8" r="2.4" style="fill:var(--accent)"/><line x1="106.6" y1="196.0" x2="106.6" y2="49.6" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="106.6" cy="49.6" r="2.4" style="fill:var(--accent)"/><line x1="111.5" y1="196.0" x2="111.5" y2="50.0" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="111.5" cy="50.0" r="2.4" style="fill:var(--accent)"/><line x1="116.4" y1="196.0" x2="116.4" y2="48.4" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="116.4" cy="48.4" r="2.4" style="fill:var(--accent)"/><line x1="121.3" y1="196.0" x2="121.3" y2="47.2" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="121.3" cy="47.2" r="2.4" style="fill:var(--accent)"/><line x1="126.2" y1="196.0" x2="126.2" y2="47.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="126.2" cy="47.8" r="2.4" style="fill:var(--accent)"/><line x1="131.1" y1="196.0" x2="131.1" y2="48.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="131.1" cy="48.5" r="2.4" style="fill:var(--accent)"/><line x1="136.1" y1="196.0" x2="136.1" y2="50.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="136.1" cy="50.8" r="2.4" style="fill:var(--accent)"/><line x1="141.0" y1="196.0" x2="141.0" y2="49.7" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="141.0" cy="49.7" r="2.4" style="fill:var(--accent)"/><line x1="145.9" y1="196.0" x2="145.9" y2="48.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="145.9" cy="48.8" r="2.4" style="fill:var(--accent)"/><line x1="150.8" y1="196.0" x2="150.8" y2="49.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="150.8" cy="49.8" r="2.4" style="fill:var(--accent)"/><line x1="155.7" y1="196.0" x2="155.7" y2="49.1" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="155.7" cy="49.1" r="2.4" style="fill:var(--accent)"/><line x1="160.6" y1="196.0" x2="160.6" y2="49.4" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="160.6" cy="49.4" r="2.4" style="fill:var(--accent)"/><line x1="165.6" y1="196.0" x2="165.6" y2="48.3" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="165.6" cy="48.3" r="2.4" style="fill:var(--accent)"/><line x1="170.5" y1="196.0" x2="170.5" y2="48.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="170.5" cy="48.5" r="2.4" style="fill:var(--accent)"/><line x1="175.4" y1="196.0" x2="175.4" y2="48.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="175.4" cy="48.5" r="2.4" style="fill:var(--accent)"/><line x1="180.3" y1="196.0" x2="180.3" y2="48.7" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="180.3" cy="48.7" r="2.4" style="fill:var(--accent)"/><line x1="185.2" y1="196.0" x2="185.2" y2="50.6" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="185.2" cy="50.6" r="2.4" style="fill:var(--accent)"/><line x1="190.2" y1="196.0" x2="190.2" y2="48.4" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="190.2" cy="48.4" r="2.4" style="fill:var(--accent)"/><line x1="195.1" y1="196.0" x2="195.1" y2="48.3" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="195.1" cy="48.3" r="2.4" style="fill:var(--accent)"/><line x1="200.0" y1="196.0" x2="200.0" y2="48.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="200.0" cy="48.5" r="2.4" style="fill:var(--accent)"/><line x1="204.9" y1="196.0" x2="204.9" y2="51.3" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="204.9" cy="51.3" r="2.4" style="fill:var(--accent)"/><line x1="209.8" y1="196.0" x2="209.8" y2="49.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="209.8" cy="49.8" r="2.4" style="fill:var(--accent)"/><line x1="214.7" y1="196.0" x2="214.7" y2="47.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="214.7" cy="47.5" r="2.4" style="fill:var(--accent)"/><line x1="219.7" y1="196.0" x2="219.7" y2="47.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="219.7" cy="47.8" r="2.4" style="fill:var(--accent)"/><line x1="224.6" y1="196.0" x2="224.6" y2="48.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="224.6" cy="48.5" r="2.4" style="fill:var(--accent)"/><line x1="229.5" y1="196.0" x2="229.5" y2="49.1" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="229.5" cy="49.1" r="2.4" style="fill:var(--accent)"/><line x1="234.4" y1="196.0" x2="234.4" y2="49.4" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="234.4" cy="49.4" r="2.4" style="fill:var(--accent)"/><line x1="239.3" y1="196.0" x2="239.3" y2="50.6" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="239.3" cy="50.6" r="2.4" style="fill:var(--accent)"/><line x1="244.2" y1="196.0" x2="244.2" y2="50.3" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="244.2" cy="50.3" r="2.4" style="fill:var(--accent)"/><line x1="249.2" y1="196.0" x2="249.2" y2="47.4" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="249.2" cy="47.4" r="2.4" style="fill:var(--accent)"/><line x1="254.1" y1="196.0" x2="254.1" y2="49.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="254.1" cy="49.5" r="2.4" style="fill:var(--accent)"/><line x1="259.0" y1="196.0" x2="259.0" y2="48.0" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="259.0" cy="48.0" r="2.4" style="fill:var(--accent)"/><line x1="263.9" y1="196.0" x2="263.9" y2="48.1" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="263.9" cy="48.1" r="2.4" style="fill:var(--accent)"/><line x1="268.8" y1="196.0" x2="268.8" y2="140.8" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><circle cx="268.8" cy="140.8" r="4.5" style="fill:var(--warn)"/><line x1="273.8" y1="196.0" x2="273.8" y2="50.2" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="273.8" cy="50.2" r="2.4" style="fill:var(--accent)"/><line x1="278.7" y1="196.0" x2="278.7" y2="52.3" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="278.7" cy="52.3" r="2.4" style="fill:var(--accent)"/><line x1="283.6" y1="196.0" x2="283.6" y2="51.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="283.6" cy="51.8" r="2.4" style="fill:var(--accent)"/><line x1="288.5" y1="196.0" x2="288.5" y2="51.2" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="288.5" cy="51.2" r="2.4" style="fill:var(--accent)"/><line x1="293.4" y1="196.0" x2="293.4" y2="49.2" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="293.4" cy="49.2" r="2.4" style="fill:var(--accent)"/><line x1="298.3" y1="196.0" x2="298.3" y2="48.6" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="298.3" cy="48.6" r="2.4" style="fill:var(--accent)"/><line x1="303.3" y1="196.0" x2="303.3" y2="140.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="303.3" cy="140.8" r="2.4" style="fill:var(--accent)"/><line x1="308.2" y1="196.0" x2="308.2" y2="50.0" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="308.2" cy="50.0" r="2.4" style="fill:var(--accent)"/><line x1="313.1" y1="196.0" x2="313.1" y2="49.0" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="313.1" cy="49.0" r="2.4" style="fill:var(--accent)"/><line x1="318.0" y1="196.0" x2="318.0" y2="165.2" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><circle cx="318.0" cy="165.2" r="4.5" style="fill:var(--warn)"/><line x1="322.9" y1="196.0" x2="322.9" y2="43.6" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="322.9" cy="43.6" r="2.4" style="fill:var(--accent)"/><line x1="327.8" y1="196.0" x2="327.8" y2="48.6" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="327.8" cy="48.6" r="2.4" style="fill:var(--accent)"/><line x1="332.8" y1="196.0" x2="332.8" y2="48.2" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="332.8" cy="48.2" r="2.4" style="fill:var(--accent)"/><line x1="337.7" y1="196.0" x2="337.7" y2="47.6" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="337.7" cy="47.6" r="2.4" style="fill:var(--accent)"/><line x1="342.6" y1="196.0" x2="342.6" y2="46.0" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="342.6" cy="46.0" r="2.4" style="fill:var(--accent)"/><line x1="347.5" y1="196.0" x2="347.5" y2="49.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="347.5" cy="49.5" r="2.4" style="fill:var(--accent)"/><line x1="352.4" y1="196.0" x2="352.4" y2="48.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="352.4" cy="48.8" r="2.4" style="fill:var(--accent)"/><line x1="357.4" y1="196.0" x2="357.4" y2="49.4" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="357.4" cy="49.4" r="2.4" style="fill:var(--accent)"/><line x1="362.3" y1="196.0" x2="362.3" y2="49.3" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="362.3" cy="49.3" r="2.4" style="fill:var(--accent)"/><line x1="367.2" y1="196.0" x2="367.2" y2="51.0" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="367.2" cy="51.0" r="2.4" style="fill:var(--accent)"/><line x1="372.1" y1="196.0" x2="372.1" y2="48.7" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="372.1" cy="48.7" r="2.4" style="fill:var(--accent)"/><line x1="377.0" y1="196.0" x2="377.0" y2="47.7" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="377.0" cy="47.7" r="2.4" style="fill:var(--accent)"/><line x1="381.9" y1="196.0" x2="381.9" y2="49.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="381.9" cy="49.5" r="2.4" style="fill:var(--accent)"/><line x1="386.9" y1="196.0" x2="386.9" y2="49.6" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="386.9" cy="49.6" r="2.4" style="fill:var(--accent)"/><line x1="391.8" y1="196.0" x2="391.8" y2="149.8" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><circle cx="391.8" cy="149.8" r="4.5" style="fill:var(--warn)"/><line x1="396.7" y1="196.0" x2="396.7" y2="51.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="396.7" cy="51.5" r="2.4" style="fill:var(--accent)"/><line x1="401.6" y1="196.0" x2="401.6" y2="48.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="401.6" cy="48.8" r="2.4" style="fill:var(--accent)"/><line x1="406.5" y1="196.0" x2="406.5" y2="47.3" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="406.5" cy="47.3" r="2.4" style="fill:var(--accent)"/><line x1="411.4" y1="196.0" x2="411.4" y2="50.2" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="411.4" cy="50.2" r="2.4" style="fill:var(--accent)"/><line x1="416.4" y1="196.0" x2="416.4" y2="45.9" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="416.4" cy="45.9" r="2.4" style="fill:var(--accent)"/><line x1="421.3" y1="196.0" x2="421.3" y2="49.0" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="421.3" cy="49.0" r="2.4" style="fill:var(--accent)"/><line x1="426.2" y1="196.0" x2="426.2" y2="48.9" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="426.2" cy="48.9" r="2.4" style="fill:var(--accent)"/><line x1="431.1" y1="196.0" x2="431.1" y2="49.7" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="431.1" cy="49.7" r="2.4" style="fill:var(--accent)"/><line x1="436.0" y1="196.0" x2="436.0" y2="48.7" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="436.0" cy="48.7" r="2.4" style="fill:var(--accent)"/><line x1="441.0" y1="196.0" x2="441.0" y2="48.5" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="441.0" cy="48.5" r="2.4" style="fill:var(--accent)"/><line x1="445.9" y1="196.0" x2="445.9" y2="48.8" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="445.9" cy="48.8" r="2.4" style="fill:var(--accent)"/><line x1="450.8" y1="196.0" x2="450.8" y2="196.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><circle cx="450.8" cy="196.0" r="4.5" style="fill:var(--warn)"/><line x1="455.7" y1="196.0" x2="455.7" y2="52.4" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="455.7" cy="52.4" r="2.4" style="fill:var(--accent)"/><line x1="460.6" y1="196.0" x2="460.6" y2="51.1" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="460.6" cy="51.1" r="2.4" style="fill:var(--accent)"/><line x1="465.5" y1="196.0" x2="465.5" y2="49.7" style="stroke:var(--accent);stroke-width:1.1;fill:none"/><circle cx="465.5" cy="49.7" r="2.4" style="fill:var(--accent)"/><text x="268.8" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">45</text><text x="318.0" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">55</text><text x="391.8" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">70</text><text x="450.8" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">82</text><text x="52.5" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><text x="468.0" y="238.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第几个字</text>
</svg>
<figcaption>图 13　小模型写 84 个字（加最后的结束），每一步第一名领先第二名多少分。纵轴每一格差 4 倍。橙色的几步，换一种切法第一名就换人；第 82 个字两名打平，点落在最底下。</figcaption>
</figure>

切法照第十步的规矩：一批 1 个人切 4 段，2 个人切 2 段，3 个人以上不切。图里画的是不切时的领先幅度，再看看换了切法会怎样：

- 绝大多数位置，第一名领先 10 分以上。换切法，领先幅度最多只变 0.5 分，动不了它。
- 第 1 个字，「中」对「长」，也就是「中国」对「长江」。不切、切 2 段、切 4 段，「中」分别领先 0.5、0.5625、0.4375 分。晃归晃，始终是「中」第一。
- 第 45 个字，「又」对「闷」。不切时「又」领先 0.1875 分；切成 2 段或 4 段，变成 −0.0625 分，「闷」反超，第一名换了人。
- 第 55、70、82 个字也是这样，领先都不到 0.2 分，换一种切法就换人。第 82 个字不切时两名干脆打平；打平时，程序取编号靠前的那个。（第 52 个字领先也不到 0.2 分，切开之后打平，编号靠前的碰巧还是原来那个字，所以没有翻。）

让它写 200 遍，每写一个字，同一批的人数在 1 到 8 之间随机变。结果有 12 种，最常见的一种出现 89 次。前 44 个字，200 遍全都相同；第 45 个字开始分岔，正好是第一处橙色。

和实测那张图是同一个样子：前面一长段，每一步的领先都比晃动大，怎么晃都一样；遇到第一个咬得很近的位置，才分开。分开之后读到的开头不同，又各自遇到新的岔口，最后就分成了很多种。

（小模型里咬得近的地方是训练时留下的：短文里那几处，两种写法出现的次数一样多。）

## 第十三步：怎样才能每次都一样

两个来源，各有各的治法。

**抽签**：固定种子，或者温度设成 0。

**分数在晃**：不管这一批有几个人，都用同一种切法。比如一律切成 4 段，每段两个数，按同样的次序合并：

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="不管一批有几个人，一律切成同样四段，按同样次序合并">
<text x="8.0" y="46.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1 个人</text><rect x="70.0" y="26.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="110.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">128, 0</text><text x="110.0" y="72.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 1</text><rect x="158.0" y="26.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="198.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.5, 0.5</text><text x="198.0" y="72.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 2</text><rect x="246.0" y="26.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="286.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">−120, 0</text><text x="286.0" y="72.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 3</text><rect x="334.0" y="26.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="374.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0, 0</text><text x="374.0" y="72.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 4</text><text x="430.0" y="47.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--fg)">= 9</text><text x="8.0" y="108.0" font-size="16" text-anchor="start" style="fill:var(--fg)">2 个人</text><rect x="70.0" y="88.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="110.0" y="108.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">128, 0</text><text x="110.0" y="134.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 1</text><rect x="158.0" y="88.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="198.0" y="108.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.5, 0.5</text><text x="198.0" y="134.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 1</text><rect x="246.0" y="88.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="286.0" y="108.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">−120, 0</text><text x="286.0" y="134.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 2</text><rect x="334.0" y="88.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="374.0" y="108.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0, 0</text><text x="374.0" y="134.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 2</text><text x="430.0" y="109.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--fg)">= 9</text><text x="8.0" y="170.0" font-size="16" text-anchor="start" style="fill:var(--fg)">4 个人</text><rect x="70.0" y="150.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="110.0" y="170.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">128, 0</text><text x="110.0" y="196.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 1</text><rect x="158.0" y="150.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="198.0" y="170.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.5, 0.5</text><text x="198.0" y="196.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 1</text><rect x="246.0" y="150.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="286.0" y="170.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">−120, 0</text><text x="286.0" y="196.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 1</text><rect x="334.0" y="150.0" width="80.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="374.0" y="170.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0, 0</text><text x="374.0" y="196.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">单元 1</text><text x="430.0" y="171.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--fg)">= 9</text>
</svg>
<figcaption>图 14　固定切法。三种人数下，段的边界和合并的次序都一样，变的只是哪个单元来算，所以都得 9。</figcaption>
</figure>

人多的时候，一个单元把 4 段依次加完；人少的时候，4 个单元各加一段。算的人不同，加法的先后完全相同，结果就每一位都相同。

用小模型把几种组合都试一遍，各写 200 遍：

| 温度 | 种子 | 切法 | 有几种结果 |
| --- | --- | --- | --- |
| 0.7 | 每次新的 | 看人数 | 76 |
| 0.7 | 固定 | 看人数 | 2 |
| 0 | 用不上 | 看人数 | 12 |
| 0.7 | 固定 | 固定 | 1 |
| 0 | 用不上 | 固定 | 1 |

第二行说明，只固定种子还不够：随机数一样，概率的边界却在晃，随机数恰好挨着边界时，就落进了隔壁的格子。换 200 个种子，每个写 60 遍，有 58 个会这样分岔。最后两行才是真的每次都一样。

真实的系统也是这么做的。Thinking Machines 把相关的计算都换成固定切法，那 1000 遍就全部相同。代价是慢一些：另一个测试里，一张显卡用 Qwen3-8B 写 1000 段话，每段约 100 个 token，从 26 s 变成 55 s，改进了注意力那部分的计算之后是 42 s；他们说，整体上还没有下大力气优化。DeepSeek-V4 的技术报告也写到，训练和推理都换成了这样的计算，并称额外的开销很小。开源的推理引擎 vLLM 默认不保证可复现。用它对外提供服务时，要打开一个叫 `VLLM_BATCH_INVARIANT` 的开关，换成固定切法（2026 年 12 月查看时还标着测试版）；自己离线跑一批时，还有另一条路，改一个设置，让它每次的排班都一样，切法也就跟着一样。两种办法都只保证同一种硬件、同一个版本之内相同。

所以，要两次一字不差，四样都得满足：

1. 温度 0，或者固定种子；
2. 加法的切法每次都一样：要么换成固定切法，要么每次的条件完全相同（同一批的人数、长提示怎么分块、有没有用上现成的 KV cache），比如在自己的机器上每次只跑这一句，也不接着用上次留下的缓存；
3. 模型和软件是同一个版本；
4. 显卡是同一种。

自己部署模型，四样都能管住。用别人的 API，后三样基本由不得你，连第一样也未必能设。下面是 2026 年 12 月查到的两家：

- **OpenAI**：较早的接口 Chat Completions 可以指定种子，文档说系统会尽力给出相同的结果，但不保证；这个参数已经标为弃用，新接口 Responses 里没有它。
- **Anthropic**：文档直接写明，温度设成 0，结果也不会完全固定。从 Claude 4.7 起的模型，温度只能用默认值；2026 年 10 月的新版 API 干脆去掉了这个参数。

<details class="pause"><summary>停一下：有人说，「我把温度设成 0，又固定了种子，两道保险，肯定每次都一样。」哪里不对？</summary>

这两样管的是同一件事。温度 0 时根本不抽签，用不到随机数，种子就没有作用。两道保险都装在「抽签」上，「分数在晃」这一边没有人管，切法还是会随人数变。

</details>

## 第十四步：知道了这些，该怎么用

- **别拿逐字相同当测试标准。** 给用了 AI 的程序写测试，要检查的是「城市名对不对」「该有的字段在不在」，而不是整段话和上次一模一样。
- **比较两种写法，各跑很多遍。** 改了一句提示词，跑一遍变好了，可能只是这一遍运气好。跑几遍才算数、误差怎么算，模型评测那一讲会讲。
- **要留住的结果，当场存下来。** 不要指望以后用同样的提示再生成一份一样的。
- **每次一样，不等于对。** 固定切法只保证重演，没有让分数更准。小模型一律切 4 段，200 遍全同；一律不切，200 遍也全同；可是这两段话从第 45 个字起就不一样。模型要是答错了，它会每次都答得一样错。

反过来，也不是非要一样不可。写故事、想点子，要的就是每次不同；推理模型那一讲还会专门让模型把同一道题答很多遍，再投票。只有查错、做对比、训练模型这些需要对账的时候，才值得为「一字不差」付出代价。

## 实验里讲了什么

1. **同一个问题问两遍。** 小模型用两个种子各写一遍，标出第一个不同的字，和两遍在那里抽到的随机数；把种子拖成一样，或者把温度拖到 0。
2. **两遍一模一样的机会。** 改三个候选的概率、温度和岔口个数，看公式，再真的抽 2,000 对来核对。
3. **四个数，换个顺序加。** 自己排顺序、改数，切换 BF16、FP16、FP32，看每一步存成了多少；24 种排法全部试一遍。
4. **这一批有几个人。** 在 1 到 8 个人之间拖，看你的一行被切成几段、第一名换不换；再打开固定切法。
5. **真实长度。** 每行 4,096 项，用 FP32 累加，数一数存成 BF16 之后还有几行不同。
6. **温度 0，写 200 遍。** 温度、种子、切法三个开关一个个打开，看剩下几种结果，从第几个字开始分岔。

## 和前后两讲的关系

上一讲推理服务让很多人共用一次权重读取，每一步都在换人；这一讲看到了它的一个副作用，同一批的人数会轻轻推动你的分数。舍入来自模型量化那一讲的 BF16，抽签和温度来自 Token 那一讲。

下一讲的 MoE 会把一层里的 MLP 换成很多个专家，每个 token 只送给分数最高的几个。那里又多了一处「取前几名」：专家的分数咬得很近时，同样一点点晃动，就可能换掉一个专家。

## 延伸阅读

- Horace He and Thinking Machines Lab, *Defeating Nondeterminism in LLM Inference* (2025)，1000 遍实测、批大小与加法顺序、固定切法
- DeepSeek-AI, *DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence* (2026)，第 3.3 节
- vLLM 文档：*Reproducibility* 与 *Batch Invariance*
- PyTorch 文档：*Numerical accuracy*，「Batched computations or slice computations」一节
- OpenAI 文档：*Advanced usage*，「Reproducible outputs」一节
- Anthropic 文档：*Glossary* 的「Temperature」一条，*Model deprecations* 的「API parameter deprecations」一节
