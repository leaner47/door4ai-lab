---
title: "模型量化：把 16 位的参数压成 4 位，为什么还能用"
description: "每个参数从 16 位压到 4 位，只剩 16 种取值，模型为什么还能用？用一个 2 × 4 的小矩阵从头算到尾：浮点数的每一位怎么还原，压成 INT8、INT4 之后输出偏了多少，误差为什么会抵消，一个特别大的数怎么连累别人，分组、AWQ、GPTQ 各自怎么补救，最后算出真实模型能省多少显存、快多少、损失多少。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["LLM 推理", "量化", "BF16", "INT4", "GPTQ", "AWQ", "显存"]
lab: /labs/weight-quantization/
series: ai-mastery
order: 12
---

<!-- 本文由 labs-src/weight-quantization/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

模型的每个参数原本用 16 位存。**量化**就是改用 8 位或 4 位的整数来近似它：一组参数共用一个格距（scale），每个参数只记自己落在第几条格线上。模型的体积变成一半或四分之一，同一张显卡放得下更大的模型。每写一个 token 都要把参数全读一遍，要读的少了，写得也就快了。

它还能用，是因为单个参数偏一点没关系：输出的每个数都是几千项加起来的，误差有正有负，大半互相抵消。真正麻烦的是少数特别大的数，几种常用的量化方法，主要都在对付它们。

## 从一个问题开始

硬件那一讲算过：每写一个 token，全部参数都要从显存里读一遍，所以每秒最多写几个 token，等于带宽除以模型大小。带宽由显卡定死了，能动的只有模型大小。

KV Cache 那一讲把 $k$、$v$ 压小，办法是铺格线：一组数共用一个格距 scale 和一个起点 zero，每个数只存自己落在第几条线上。这一讲把同一个办法用到模型的参数上。

先看划不划算。Llama-3-8B 有 8,030,261,248 个参数，在一张 RTX 4090 上：

| 每个参数 | 模型大小 | 每秒最多 |
| --- | --- | --- |
| 16 位 | 16.06 GB | 63 个 token |
| 4 位 | 4.14 GB | 243 个 token |

速度变成将近 4 倍。（4 位的 4.14 GB 比 16.06 GB 的四分之一稍大，是因为把 scale 占的地方也算进去了；怎么算的，第十步再说。）可是 16 位能分清 $2^{16} = 65{,}536$ 个不同的数，4 位只能分清 $2^4 = 16$ 个。每个参数只剩 16 种取值，模型为什么还能用？

先缩小到能手算。模型里的大部分计算都是「矩阵乘向量」：注意力里的 $W_Q\,x$ 是，MLP 里的升维和降维也是。拿一个 2 行 4 列的小矩阵 $W$，它有 8 个参数。矩阵里的参数习惯叫**权重**（weight），所以这件事也叫权重量化。输入 $x$ 是 4 个数，输出是 $y = Wx$，2 个数：

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="2 行 4 列的权重矩阵乘上 4 个数的输入，得到 2 个数的输出">
<rect x="15.5" y="63.5" width="55.0" height="37.0" rx="4" style="fill:var(--accent);fill-opacity:0.13"/><text x="43.0" y="87.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.49</text><rect x="73.5" y="63.5" width="55.0" height="37.0" rx="4" style="fill:var(--accent);fill-opacity:0.13"/><text x="101.0" y="87.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−0.32</text><rect x="131.5" y="63.5" width="55.0" height="37.0" rx="4" style="fill:var(--accent);fill-opacity:0.13"/><text x="159.0" y="87.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.40</text><rect x="189.5" y="63.5" width="55.0" height="37.0" rx="4" style="fill:var(--accent);fill-opacity:0.13"/><text x="217.0" y="87.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−0.62</text><rect x="15.5" y="103.5" width="55.0" height="37.0" rx="4" style="fill:var(--accent);fill-opacity:0.13"/><text x="43.0" y="127.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.14</text><rect x="73.5" y="103.5" width="55.0" height="37.0" rx="4" style="fill:var(--accent);fill-opacity:0.13"/><text x="101.0" y="127.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.08</text><rect x="131.5" y="103.5" width="55.0" height="37.0" rx="4" style="fill:var(--accent);fill-opacity:0.13"/><text x="159.0" y="127.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−0.21</text><rect x="189.5" y="103.5" width="55.0" height="37.0" rx="4" style="fill:var(--accent);fill-opacity:0.13"/><text x="217.0" y="127.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.17</text><text x="130.0" y="48.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">W</tspan>（8 个权重）</text><text x="262.0" y="108.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="281.5" y="23.5" width="49.0" height="37.0" rx="4" style="fill:var(--muted);fill-opacity:0.13"/><text x="306.0" y="47.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="281.5" y="63.5" width="49.0" height="37.0" rx="4" style="fill:var(--muted);fill-opacity:0.13"/><text x="306.0" y="87.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="281.5" y="103.5" width="49.0" height="37.0" rx="4" style="fill:var(--muted);fill-opacity:0.13"/><text x="306.0" y="127.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="281.5" y="143.5" width="49.0" height="37.0" rx="4" style="fill:var(--muted);fill-opacity:0.13"/><text x="306.0" y="167.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><text x="306.0" y="200.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><text x="352.0" y="108.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">=</text><rect x="373.5" y="63.5" width="67.0" height="37.0" rx="4" style="fill:var(--ok);fill-opacity:0.2"/><text x="407.0" y="87.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−2.60</text><rect x="373.5" y="103.5" width="67.0" height="37.0" rx="4" style="fill:var(--ok);fill-opacity:0.2"/><text x="407.0" y="127.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.08</text><text x="407.0" y="48.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">y</tspan></text>
</svg>
<figcaption>图 1　整讲的例子。<i>W</i> 的每一行和 <i>x</i> 对应相乘再相加，得到 <i>y</i> 的一个数。</figcaption>
</figure>

第一行和 $x$ 对应相乘，再相加：

$$
\begin{aligned}
y_1 &= 0.49 \times 2 + (-0.32) \times 1 \\
&\quad + 1.40 \times (-1) + (-0.62) \times 3 \\
&= 0.98 - 0.32 - 1.40 - 1.86 \\
&= -2.60
\end{aligned}
$$

第二行：

$$
\begin{aligned}
y_2 &= 0.14 \times 2 + 0.08 \times 1 \\
&\quad + (-0.21) \times (-1) + 0.17 \times 3 \\
&= 0.28 + 0.08 + 0.21 + 0.51 \\
&= 1.08
\end{aligned}
$$

$(-2.60,\ 1.08)$ 就是标准答案。整讲只看一件事：把这 8 个权重压小以后，再算一遍 $Wx$，离标准答案差多少。

（这 8 个数是编的。1.40 比别的都大一截，是故意的，后面会用到。）

## 第一步：16 位怎么存一个小数

先弄清楚要压的东西长什么样。拿 −0.32 来看，它在内存里是 16 个 0 和 1。

办法和科学记数法一样。平时把 0.00032 写成 $3.2 \times 10^{-4}$，计算机把每个数写成「一点几，乘上 2 的几次方」，然后只存三样东西：

**符号**占 1 位。正数存 0，负数存 1。−0.32 是负数，存 1。

**指数**占 8 位。0.32 比 1 小，就一直乘 2，直到落在 1 和 2 之间：$0.32 \times 2 = 0.64$，$0.64 \times 2 = 1.28$。乘了两次，所以

$$
0.32 = 1.28 \times 2^{-2}
$$

指数是 −2。8 位能表示 0 到 255，没有负数，所以约定先加上 127 再存：$-2 + 127 = 125$。写成二进制是 01111101（$64 + 32 + 16 + 8 + 4 + 1 = 125$）。

**尾数**占 7 位，存 1.28 里小数点后面的 0.28。前面的 1 不用存，因为每个数都写成了「一点几」。7 位能把 0 到 1 分成 $2^7 = 128$ 份，$0.28 \times 128 = 35.84$，四舍五入是 36，二进制是 0100100（$32 + 4 = 36$）。

<figure class="fig">
<svg viewBox="0 0 480 148" role="img" aria-label="负 0.32 的 BF16 位模式：1 位符号、8 位指数、7 位尾数">
<rect x="14.0" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="26.2" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">1</text><rect x="49.4" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="61.6" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="75.8" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="88.0" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="102.2" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="114.4" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="128.6" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="140.8" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="155.0" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="167.2" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="181.4" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="193.6" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="207.8" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="220.0" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="234.2" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="246.4" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="269.6" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="281.8" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="296.0" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="308.2" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="322.4" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="334.6" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="348.8" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="361.0" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="375.2" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="387.4" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="401.6" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="413.8" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="428.0" y="14.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="440.2" y="33.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><line x1="15.0" y1="50.0" x2="37.4" y2="50.0" style="stroke:var(--warn);stroke-width:2"/><text x="15.2" y="72.0" font-size="16" text-anchor="start" style="fill:var(--warn)">1</text><text x="15.2" y="95.0" font-size="16" text-anchor="start" style="fill:var(--warn)">负数</text><line x1="50.4" y1="50.0" x2="257.6" y2="50.0" style="stroke:var(--ok);stroke-width:2"/><text x="154.0" y="72.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">125</text><text x="154.0" y="95.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">125 − 127 = −2</text><line x1="270.6" y1="50.0" x2="451.4" y2="50.0" style="stroke:var(--accent);stroke-width:2"/><text x="361.0" y="72.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">36</text><text x="361.0" y="95.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">1 + 36/128 = 1.28125</text><text x="240.0" y="134.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">−&#8202;1.28125 × 2<tspan font-size="11.5" dy="-6">−2</tspan><tspan dy="6">&#8203;</tspan> = −0.3203125</text>
</svg>
<figcaption>图 2　−0.32 存成 16 位。橙色是符号，绿色是指数，蓝色是尾数。最下面一行是反着读回来的结果。</figcaption>
</figure>

读的时候反着来：符号是 1，所以是负数；指数是 $125 - 127 = -2$；尾数是 $1 + 36/128 = 1.28125$。合起来：

$$
\begin{aligned}
-1.28125 \times 2^{-2} &= -1.28125 \div 4 \\
&= -0.3203125
\end{aligned}
$$

原来是 −0.32，差了 0.0003。16 位存小数本来就有舍入，只是小到不用管。写成一般的式子：

$$
\text{值} = \pm \left(1 + \frac{\text{尾数}}{128}\right) \times 2^{\,\text{指数} - 127}
$$

这种 1 + 8 + 7 的 16 位格式叫 **BF16**。小数点的位置跟着指数移动，所以这类数叫**浮点数**。

## 第二步：同样是浮点数，三段怎么分

三种常见的格式，做法完全一样，只是三段的位数不同：

| 格式 | 符号 + 指数 + 尾数 | −0.32 读回来 |
| --- | --- | --- |
| FP32 | 1 + 8 + 23 = 32 位 | $-0.319999993$ |
| BF16 | 1 + 8 + 7 = 16 位 | $-0.3203125$ |
| FP16 | 1 + 5 + 10 = 16 位 | $-0.3200684$ |

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="同一个负 0.32 分别用 FP32、BF16、FP16 存">
<text x="14.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--fg)">FP32</text><text x="466.0" y="20.0" font-size="16" text-anchor="end" style="fill:var(--muted)">读回 −0.319999993</text><rect x="14.0" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="26.2" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">1</text><rect x="49.4" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="61.6" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="75.8" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="88.0" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="102.2" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="114.4" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="128.6" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="140.8" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="155.0" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="167.2" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="181.4" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="193.6" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="207.8" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="220.0" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="234.2" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="246.4" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="269.6" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="281.8" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="296.0" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="308.2" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="322.4" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="334.6" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="348.8" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="361.0" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="375.2" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="387.4" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="401.6" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="413.8" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="428.0" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="440.2" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="14.0" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="26.8" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="41.5" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="54.3" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="69.0" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="81.8" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="96.6" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="109.3" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="124.1" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="136.9" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="151.6" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="164.4" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="179.1" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="191.9" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="206.7" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="219.4" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="234.2" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="247.0" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="261.7" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="274.5" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="289.2" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="302.0" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="316.8" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="329.5" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="344.3" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="357.1" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="371.8" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="384.6" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="399.3" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="412.1" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="426.9" y="61.0" width="25.5" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="439.6" y="80.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><text x="14.0" y="122.0" font-size="16" text-anchor="start" style="fill:var(--fg)">BF16</text><text x="466.0" y="122.0" font-size="16" text-anchor="end" style="fill:var(--muted)">读回 −0.3203125</text><rect x="14.0" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="26.2" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">1</text><rect x="49.4" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="61.6" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="75.8" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="88.0" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="102.2" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="114.4" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="128.6" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="140.8" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="155.0" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="167.2" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="181.4" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="193.6" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="207.8" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="220.0" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="234.2" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="246.4" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="269.6" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="281.8" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="296.0" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="308.2" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="322.4" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="334.6" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="348.8" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="361.0" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="375.2" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="387.4" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="401.6" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="413.8" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="428.0" y="132.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="440.2" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><text x="14.0" y="193.0" font-size="16" text-anchor="start" style="fill:var(--fg)">FP16</text><text x="466.0" y="193.0" font-size="16" text-anchor="end" style="fill:var(--muted)">读回 −0.3200684</text><rect x="14.0" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="26.2" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">1</text><rect x="49.4" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="61.6" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="75.8" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="88.0" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="102.2" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="114.4" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="128.6" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="140.8" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="155.0" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="167.2" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="190.4" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="202.6" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="216.8" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="229.0" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="243.2" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="255.4" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="269.6" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="281.8" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="296.0" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="308.2" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="322.4" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="334.6" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="348.8" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="361.0" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="375.2" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="387.4" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="401.6" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="413.8" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="428.0" y="203.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="440.2" y="222.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text>
</svg>
<figcaption>图 3　同一个 −0.32。FP32 有 32 位，折成两行。BF16 和 FP32 的指数一样长，只是蓝色的尾数短得多；FP16 的指数短 3 位，尾数长 3 位。</figcaption>
</figure>

看蓝色的部分：尾数越长，存得越准。BF16 就是 FP32 砍掉后 16 位（按四舍五入，这里要进 1，所以最后几位不同）。同样是 16 位，FP16 的尾数多 3 位，比 BF16 准。

看绿色的部分：指数越长，能表示的范围越大。换一个大数 70000 试试。它要除以 2 除 16 次才落到 1 和 2 之间，$70000 = 1.0681 \times 2^{16}$，指数是 16。

- BF16 存 $16 + 127 = 143$，8 位放得下。尾数是 $0.0681 \times 128 = 8.72$，取 9。读回来是 $(1 + 9/128) \times 2^{16} = 70144$。
- FP16 的指数只有 5 位，约定加 15。5 位最大能写到 31，但 31（五个 1）专门留给 ∞，普通的数最多用到 30，也就是 $2^{30-15} = 2^{15}$。70000 要的是 $2^{16}$，装不下，只能记成 ∞。FP16 能存的最大的数，是尾数也全用满时的 $(1 + 1023/1024) \times 2^{15} = 65504$。

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="70000 用 BF16 存读回 70144，用 FP16 存变成无穷大">
<text x="14.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--fg)">BF16</text><text x="466.0" y="20.0" font-size="16" text-anchor="end" style="fill:var(--ok)">读回 70144</text><rect x="14.0" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="26.2" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><rect x="49.4" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="61.6" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="75.8" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="88.0" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="102.2" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="114.4" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="128.6" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="140.8" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="155.0" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="167.2" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="181.4" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="193.6" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="207.8" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="220.0" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="234.2" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="246.4" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="269.6" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="281.8" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="296.0" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="308.2" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="322.4" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="334.6" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="348.8" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="361.0" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="375.2" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="387.4" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="401.6" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="413.8" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="428.0" y="30.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="440.2" y="49.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><text x="154.0" y="78.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">143 − 127 = 16</text><text x="361.0" y="78.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">9</text><text x="14.0" y="116.0" font-size="16" text-anchor="start" style="fill:var(--fg)">FP16</text><text x="466.0" y="116.0" font-size="16" text-anchor="end" style="fill:var(--warn)">读回 ∞</text><rect x="14.0" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="26.2" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><rect x="49.4" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="61.6" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="75.8" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="88.0" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="102.2" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="114.4" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="128.6" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="140.8" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="155.0" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="167.2" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="190.4" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="202.6" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="216.8" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="229.0" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="243.2" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="255.4" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="269.6" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="281.8" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="296.0" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="308.2" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="322.4" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="334.6" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="348.8" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="361.0" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="375.2" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="387.4" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="401.6" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="413.8" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="428.0" y="126.0" width="24.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="440.2" y="145.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><text x="114.4" y="174.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">全 1：装不下</text>
</svg>
<figcaption>图 4　70000。BF16 差了 144，但装得下；FP16 的指数不够用，只能记成 ∞。</figcaption>
</figure>

训练模型时，中间会冒出特别大和特别小的数。差一点点没关系，变成 ∞ 就全毁了，所以大模型多用 BF16 训练和发布，Llama-3-8B 的参数文件就是 BF16。

<details class="pause"><summary>停一下：−0.64 用 BF16 存，三段分别是什么？</summary>

$0.64 \times 2 = 1.28$，只乘了一次，所以 $-0.64 = -1.28 \times 2^{-1}$。符号还是 1；指数是 $-1 + 127 = 126$，二进制 01111110；尾数还是 1.28 里的 0.28，存 36，和 −0.32 一模一样。

读回来是 $-1.28125 \div 2 = -0.640625$，误差 0.0006，也正好大了一倍。浮点数的特点就在这里：数越大，格子越宽，**相对**误差差不多不变。

</details>

## 第三步：只有 4 位时，靠格线

4 位一共 $2^4 = 16$ 种组合，再分成三段，每段只剩一两位，存不出几个数。所以常见的做法是干脆不存小数，只存整数：−8 到 7。这种格式叫 **INT4**。

要用整数代表 −0.32，就得用 KV Cache 那一讲的办法，在外面铺一组格线，整数是格线的编号。那一讲的格线从最小值铺到最大值。权重有个特点：有正有负，大致以 0 为中心。所以可以铺得更省事，从 0 往两边对称地铺，编号从 −7 到 7，一共 15 条（−8 不用，两边才一样多）。0 号线正好是 0，不必再存起点，只要存一个 scale。这叫**对称量化**。

让最外面的 7 号线正好落在绝对值最大的权重上，也就是 1.40：

$$
\text{scale} = \frac{1.40}{7} = 0.20
$$

现在压 −0.32：

1. 看它是几格：$-0.32 \div 0.20 = -1.6$。
2. 四舍五入：−2。存下来的就是这个 −2，占 4 位。
3. 用的时候还原：$-2 \times 0.20 = -0.40$。

原来是 −0.32，还原出来是 −0.40，差了 −0.08。写成一般的式子，权重记作 $w$，编号记作 $n$，还原出来的数记作 $\hat w$，位数记作 $b$：

$$
\begin{aligned}
\text{scale} &= \frac{\max \lvert w \rvert}{2^{\,b-1} - 1} \\[8pt]
n &= \operatorname{round}\!\left(\frac{w}{\text{scale}}\right) \\[8pt]
\hat w &= n \times \text{scale}
\end{aligned}
$$

$b = 4$ 时，分母是 $2^3 - 1 = 7$，就是最外面那条线的编号。8 个权重逐个来：

| 权重 $w$ | $w \div 0.20$ | 编号 $n$ | 还原 $\hat w$ | 误差 $\hat w - w$ |
| --- | --- | --- | --- | --- |
| $0.49$ | $2.45$ | $2$ | $0.40$ | $-0.09$ |
| $-0.32$ | $-1.60$ | $-2$ | $-0.40$ | $-0.08$ |
| $1.40$ | $7.00$ | $7$ | $1.40$ | $0.00$ |
| $-0.62$ | $-3.10$ | $-3$ | $-0.60$ | $0.02$ |
| $0.14$ | $0.70$ | $1$ | $0.20$ | $0.06$ |
| $0.08$ | $0.40$ | $0$ | $0.00$ | $-0.08$ |
| $-0.21$ | $-1.05$ | $-1$ | $-0.20$ | $0.01$ |
| $0.17$ | $0.85$ | $1$ | $0.20$ | $0.03$ |

<figure class="fig">
<svg viewBox="0 0 480 302" role="img" aria-label="8 个权重各自挪到最近的一条格线上">
<line x1="30.0" y1="54.0" x2="30.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="60.0" y1="54.0" x2="60.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="90.0" y1="54.0" x2="90.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="120.0" y1="54.0" x2="120.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="150.0" y1="54.0" x2="150.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="180.0" y1="54.0" x2="180.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="210.0" y1="54.0" x2="210.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="240.0" y1="54.0" x2="240.0" y2="128.0" style="stroke:var(--muted);stroke-width:1.5"/><line x1="270.0" y1="54.0" x2="270.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="300.0" y1="54.0" x2="300.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="330.0" y1="54.0" x2="330.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="360.0" y1="54.0" x2="360.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="390.0" y1="54.0" x2="390.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="420.0" y1="54.0" x2="420.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="450.0" y1="54.0" x2="450.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="313.5" y1="66.0" x2="300.0" y2="116.0" style="stroke:var(--warn);stroke-width:1.8"/><line x1="192.0" y1="66.0" x2="180.0" y2="116.0" style="stroke:var(--warn);stroke-width:1.8"/><line x1="450.0" y1="66.0" x2="450.0" y2="116.0" style="stroke:var(--warn);stroke-width:1.8"/><line x1="147.0" y1="66.0" x2="150.0" y2="116.0" style="stroke:var(--warn);stroke-width:1.8"/><circle cx="300.0" cy="116.0" r="4.5" style="fill:var(--warn)"/><circle cx="180.0" cy="116.0" r="4.5" style="fill:var(--warn)"/><circle cx="450.0" cy="116.0" r="4.5" style="fill:var(--warn)"/><circle cx="150.0" cy="116.0" r="4.5" style="fill:var(--warn)"/><circle cx="313.5" cy="66.0" r="5.5" style="fill:var(--accent)"/><text x="313.5" y="48.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.49</text><circle cx="192.0" cy="66.0" r="5.5" style="fill:var(--accent)"/><text x="192.0" y="48.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">−0.32</text><circle cx="450.0" cy="66.0" r="5.5" style="fill:var(--accent)"/><text x="456.0" y="48.0" font-size="16" text-anchor="end" style="fill:var(--accent)">1.40</text><circle cx="147.0" cy="66.0" r="5.5" style="fill:var(--accent)"/><text x="147.0" y="48.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">−0.62</text><line x1="30.0" y1="200.0" x2="30.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="60.0" y1="200.0" x2="60.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="90.0" y1="200.0" x2="90.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="120.0" y1="200.0" x2="120.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="150.0" y1="200.0" x2="150.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="180.0" y1="200.0" x2="180.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="210.0" y1="200.0" x2="210.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="240.0" y1="200.0" x2="240.0" y2="274.0" style="stroke:var(--muted);stroke-width:1.5"/><line x1="270.0" y1="200.0" x2="270.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="300.0" y1="200.0" x2="300.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="330.0" y1="200.0" x2="330.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="360.0" y1="200.0" x2="360.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="390.0" y1="200.0" x2="390.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="420.0" y1="200.0" x2="420.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="450.0" y1="200.0" x2="450.0" y2="274.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="261.0" y1="212.0" x2="270.0" y2="262.0" style="stroke:var(--warn);stroke-width:1.8"/><line x1="252.0" y1="212.0" x2="240.0" y2="262.0" style="stroke:var(--warn);stroke-width:1.8"/><line x1="208.5" y1="212.0" x2="210.0" y2="262.0" style="stroke:var(--warn);stroke-width:1.8"/><line x1="265.5" y1="212.0" x2="270.0" y2="262.0" style="stroke:var(--warn);stroke-width:1.8"/><circle cx="270.0" cy="262.0" r="4.5" style="fill:var(--warn)"/><circle cx="240.0" cy="262.0" r="4.5" style="fill:var(--warn)"/><circle cx="210.0" cy="262.0" r="4.5" style="fill:var(--warn)"/><circle cx="270.0" cy="262.0" r="4.5" style="fill:var(--warn)"/><line x1="261.0" y1="206.0" x2="261.0" y2="176.0" style="stroke:var(--accent);stroke-width:1"/><circle cx="261.0" cy="212.0" r="5.5" style="fill:var(--accent)"/><text x="260.0" y="172.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0.14</text><line x1="252.0" y1="206.0" x2="252.0" y2="176.0" style="stroke:var(--accent);stroke-width:1"/><circle cx="252.0" cy="212.0" r="5.5" style="fill:var(--accent)"/><text x="253.0" y="172.0" font-size="16" text-anchor="end" style="fill:var(--accent)">0.08</text><circle cx="208.5" cy="212.0" r="5.5" style="fill:var(--accent)"/><text x="208.5" y="194.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">−0.21</text><circle cx="265.5" cy="212.0" r="5.5" style="fill:var(--accent)"/><text x="269.5" y="194.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0.17</text><text x="30.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−7</text><text x="60.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−6</text><text x="90.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−5</text><text x="120.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−4</text><text x="150.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−3</text><text x="180.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−2</text><text x="210.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="240.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="270.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">1</text><text x="300.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><text x="330.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="360.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="390.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="420.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><text x="450.0" y="294.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">7</text><text x="14.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--muted)">第一行</text><text x="14.0" y="158.0" font-size="16" text-anchor="start" style="fill:var(--muted)">第二行</text>
</svg>
<figcaption>图 5　竖线是 15 条格线，下面是编号，相邻两条差 0.20。蓝点是原来的权重，橙点是还原出来的数，橙线越斜，误差越大。</figcaption>
</figure>

和 KV Cache 那一讲一样，每个数都去最近的那条线，所以误差最多是半格，这里是 0.10。但对小的权重来说，0.10 已经很大了：0.08 直接变成了 0，0.14 变成了 0.20。

<details class="pause"><summary>停一下：如果 8 个权重全是正数，对称地铺格线会浪费什么？</summary>

−7 到 −1 这 7 条线永远没人用，15 条里只有 8 条有用，等于白扔了 1 位。

这时应该像 KV Cache 那一讲那样，从最小值铺到最大值，16 条线都用上，代价是要多存一个起点。这叫**非对称量化**。权重一般正负都有，对称的就够用；整体偏向一边的数（比如经过 ReLU 之后全是 0 和正数），用非对称更划算。

</details>

## 第四步：用压过的权重重算一遍

把还原出来的 $\hat w$ 代回去。第一行：

$$
\begin{aligned}
\hat y_1 &= 0.40 \times 2 + (-0.40) \times 1 \\
&\quad + 1.40 \times (-1) + (-0.60) \times 3 \\
&= 0.80 - 0.40 - 1.40 - 1.80 \\
&= -2.80
\end{aligned}
$$

第二行：

$$
\begin{aligned}
\hat y_2 &= 0.20 \times 2 + 0 \times 1 \\
&\quad + (-0.20) \times (-1) + 0.20 \times 3 \\
&= 0.40 + 0 + 0.20 + 0.60 \\
&= 1.20
\end{aligned}
$$

标准答案是 $(-2.60,\ 1.08)$，现在是 $(-2.80,\ 1.20)$，分别偏了 −0.20 和 +0.12。

这个偏差是怎么来的？每个权重的误差，乘上它对应的 $x$，就是它给输出带来的偏差。比如 0.49 变成 0.40，误差是 −0.09，乘上 $x_1 = 2$，输出就偏 −0.18。

<figure class="fig">
<svg viewBox="0 0 480 350" role="img" aria-label="每个权重的误差给输出带来多少偏差">
<text x="14.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--fg)">第一行</text><line x1="262.0" y1="26.0" x2="262.0" y2="169.0" style="stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="46.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.49 → 0.40</text><rect x="182.8" y="32.0" width="79.2" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:0.8"/><text x="175.8" y="46.0" font-size="16" text-anchor="end" style="fill:var(--warn)">−0.18</text><text x="14.0" y="73.0" font-size="16" text-anchor="start" style="fill:var(--muted)">−0.32 → −0.40</text><rect x="226.8" y="59.0" width="35.2" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:0.8"/><text x="219.8" y="73.0" font-size="16" text-anchor="end" style="fill:var(--warn)">−0.08</text><text x="14.0" y="100.0" font-size="16" text-anchor="start" style="fill:var(--muted)">1.40 → 1.40</text><text x="269.0" y="100.0" font-size="16" text-anchor="start" style="fill:var(--warn)">0.00</text><text x="14.0" y="127.0" font-size="16" text-anchor="start" style="fill:var(--muted)">−0.62 → −0.60</text><rect x="262.0" y="113.0" width="26.4" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:0.8"/><text x="295.4" y="127.0" font-size="16" text-anchor="start" style="fill:var(--warn)">+0.06</text><text x="14.0" y="158.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">合计</text><rect x="174.0" y="144.0" width="88.0" height="18.0" rx="3" style="fill:var(--fg);fill-opacity:0.75"/><text x="167.0" y="158.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">−0.20</text><text x="14.0" y="196.0" font-size="16" text-anchor="start" style="fill:var(--fg)">第二行</text><line x1="262.0" y1="202.0" x2="262.0" y2="345.0" style="stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="222.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.14 → 0.20</text><rect x="262.0" y="208.0" width="52.8" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:0.8"/><text x="321.8" y="222.0" font-size="16" text-anchor="start" style="fill:var(--warn)">+0.12</text><text x="14.0" y="249.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.08 → 0.00</text><rect x="226.8" y="235.0" width="35.2" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:0.8"/><text x="219.8" y="249.0" font-size="16" text-anchor="end" style="fill:var(--warn)">−0.08</text><text x="14.0" y="276.0" font-size="16" text-anchor="start" style="fill:var(--muted)">−0.21 → −0.20</text><rect x="257.6" y="262.0" width="4.4" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:0.8"/><text x="250.6" y="276.0" font-size="16" text-anchor="end" style="fill:var(--warn)">−0.01</text><text x="14.0" y="303.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.17 → 0.20</text><rect x="262.0" y="289.0" width="39.6" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:0.8"/><text x="308.6" y="303.0" font-size="16" text-anchor="start" style="fill:var(--warn)">+0.09</text><text x="14.0" y="334.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">合计</text><rect x="262.0" y="320.0" width="52.8" height="18.0" rx="3" style="fill:var(--fg);fill-opacity:0.75"/><text x="321.8" y="334.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">+0.12</text>
</svg>
<figcaption>图 6　橙条是每个权重的误差乘上 <i>x</i> 之后，给输出带来的偏差。往左是负，往右是正，加起来就是「合计」那一条。</figcaption>
</figure>

看第一行：前两个往左偏，最后一个往右拉回来一点。4 条橙条的长度加起来是 $0.18 + 0.08 + 0 + 0.06 = 0.32$，但方向有正有负，合计只偏了 0.20。第二行更明显，长度合计 0.30，抵消之后只剩 0.12。

换成 **INT8** 再算一次。8 位的编号从 −127 到 127：

$$
\text{scale} = \frac{1.40}{127} \approx 0.011024
$$

−0.32 是 $-0.32 \div 0.011024 \approx -29.03$ 格，编号 $-29$，还原出来是 $-0.3197$。8 个权重都这样压一遍，和标准答案比：

| | 占多少 | $\hat y_1$ | 偏差 | $\hat y_2$ | 偏差 |
| --- | --- | --- | --- | --- | --- |
| 原来（16 位） | 128 位 | $-2.60$ | | $1.08$ | |
| INT8 | 80 位 | $-2.602$ | $-0.002$ | $1.069$ | $-0.011$ |
| INT4 | 48 位 | $-2.80$ | $-0.20$ | $1.20$ | $0.12$ |

占的地方是这样算的：原来 $8 \times 16 = 128$ 位；INT8 是 $8 \times 8 + 16 = 80$ 位，多出来的 16 位是 scale，它本身用一个 16 位的浮点数存；INT4 是 $8 \times 4 + 16 = 48$ 位。

INT8 的格子比 INT4 密 $127 \div 7 \approx 18$ 倍，两个输出最多只偏了 1%。INT4 的两个输出，一个偏了 8%，一个偏了 11%。

## 第五步：误差为什么没有越加越大

小例子里一行只有 4 个权重。Llama-3-8B 的 $x$ 有 4096 个数，矩阵的一行也就有 4096 个权重。4096 个误差加起来，会不会大得没法收拾？

一步一步算。用「格」当单位，1 格就是 1 个 scale。为了只看误差本身，先假设 $x$ 的每个数都是 1 或 −1。

**(1) 最坏的情况。** 每个误差都是半格，而且都往同一边偏：$4096 \times 0.5 = 2048$ 格。

**(2) 一个误差一般有多大。** 一个权重落在两条线之间的哪里都有可能，所以误差在 −0.5 格到 0.5 格之间，机会均等。随机数与方差那一讲第九步推过，这样的随机数，方差是 $1/12 \approx 0.0833$。取 10 个有代表性的数核对一下：±0.05、±0.15、±0.25、±0.35、±0.45。它们的平均是 0，所以方差就是平方的平均。正的 5 个平方加起来是 $0.0025 + 0.0225 + 0.0625 + 0.1225 + 0.2025 = 0.4125$，负的 5 个一样，10 个一共 0.825，除以 10 是 0.0825，很接近了。

方差开根号是标准差，$\sqrt{0.0833} \approx 0.289$，所以一个误差一般是 0.289 格。

**(3) 加起来一般有多大。** 随机数与方差那一讲推过：互不相关的随机数相加，方差直接相加。4096 个的方差是 $4096 \times 0.0833 \approx 341$，开根号是 18.5 格。

最坏是 2048 格，一般只有 18.5 格，差了 111 倍。

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="4096 个随机误差相加的总和，绝大多数落在正负几十格以内">
<text x="14.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--muted)">横轴画到最坏情况：±2048 格</text><line x1="20.0" y1="110.0" x2="460.0" y2="110.0" style="stroke:var(--muted);stroke-width:1.5"/><rect x="233.1" y="103.9" width="2.4" height="6.1" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="236.6" y="38.1" width="2.4" height="71.9" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="240.0" y="38.0" width="2.4" height="72.0" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="243.4" y="104.6" width="2.4" height="5.4" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="246.9" y="109.9" width="2.4" height="0.1" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><text x="20.0" y="130.0" font-size="16" text-anchor="start" style="fill:var(--muted)">−2048</text><text x="240.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="460.0" y="130.0" font-size="16" text-anchor="end" style="fill:var(--muted)">2048</text><text x="14.0" y="172.0" font-size="16" text-anchor="start" style="fill:var(--muted)">只放大中间：±75 格</text><line x1="20.0" y1="272.0" x2="460.0" y2="272.0" style="stroke:var(--muted);stroke-width:1.5"/><rect x="49.3" y="271.7" width="13.7" height="0.3" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="64.0" y="270.9" width="13.7" height="1.1" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="78.7" y="270.8" width="13.7" height="1.2" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="93.3" y="269.7" width="13.7" height="2.3" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="108.0" y="265.1" width="13.7" height="6.9" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="122.7" y="262.5" width="13.7" height="9.5" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="137.3" y="253.6" width="13.7" height="18.4" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="152.0" y="246.1" width="13.7" height="25.9" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="166.7" y="231.6" width="13.7" height="40.4" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="181.3" y="216.0" width="13.7" height="56.0" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="196.0" y="203.7" width="13.7" height="68.3" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="210.7" y="191.7" width="13.7" height="80.3" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="225.3" y="191.4" width="13.7" height="80.6" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="240.0" y="190.0" width="13.7" height="82.0" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="254.7" y="195.8" width="13.7" height="76.2" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="269.3" y="201.1" width="13.7" height="70.9" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="284.0" y="218.2" width="13.7" height="53.8" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="298.7" y="233.0" width="13.7" height="39.0" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="313.3" y="238.0" width="13.7" height="34.0" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="328.0" y="260.6" width="13.7" height="11.4" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="342.7" y="263.4" width="13.7" height="8.6" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="357.3" y="264.4" width="13.7" height="7.6" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="372.0" y="269.7" width="13.7" height="2.3" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="386.7" y="270.9" width="13.7" height="1.1" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="401.3" y="271.4" width="13.7" height="0.6" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="416.0" y="271.5" width="13.7" height="0.5" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><rect x="430.7" y="271.7" width="13.7" height="0.3" rx="0" style="fill:var(--warn);fill-opacity:0.85"/><text x="20.0" y="292.0" font-size="16" text-anchor="start" style="fill:var(--muted)">−75</text><text x="240.0" y="292.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="460.0" y="292.0" font-size="16" text-anchor="end" style="fill:var(--muted)">75</text>
</svg>
<figcaption>图 7　随机生成 4096 个误差加起来，重复 5000 次，橙条是总和落在各处的次数。总和一般在 18 格左右，最大的一次也只有 68 格。</figcaption>
</figure>

**(4) 和输出本身比。** 18.5 格算大还是算小？要看 $y$ 有多大。$y$ 也是 4096 项加起来的，同样有正有负，按 (3) 的算法，它一般是单独一项的 $\sqrt{4096} = 64$ 倍。误差是 $0.289 \times 64 \approx 18.5$ 格，$y$ 是「一个权重一般的大小」$\times\, 64$，一除，64 约掉了：

$$
\frac{\text{输出的误差}}{\text{输出}} \approx \frac{\text{一个权重的误差}}{\text{一个权重}}
$$

所以不管一行有多少个权重，输出偏多少，只看单个权重平均偏多少。实验 03 用随机的大矩阵验证（关掉「激活里有 6 个大 20 倍的维度」那个开关；每 128 个权重共用一个 scale，为什么要分组，第七步讲）：压到 4 位，权重平均偏 11.8%，输出偏 11.7%；压到 8 位，两边都是 0.65%。

输出偏了一成多，模型受得了吗？把 $y$ 看成一个向量，误差也是一个向量，长度是 $y$ 的 0.117 倍。就算它从正侧面推，$y$ 的方向也只转 $\arctan 0.117 \approx 6.7^\circ$，大方向没变。是不是真的够用，还是要拿真模型来测，第十一步会看到结果。

## 第六步：一个大数，毁掉整张格子

第五步的结论是：输出偏多少，看单个权重平均偏多少。而单个权重最多偏半格，所以要看格子有多宽。格子的宽度，又是由最大的那个数决定的。

那如果有一个数特别大呢？把 1.40 换成 7.00，别的都不动。标准答案也跟着变，$y_1 = 0.98 - 0.32 - 7.00 - 1.86 = -8.20$，$y_2$ 还是 1.08。

重新铺格线，最外面的线要够到 7.00：

$$
\text{scale} = \frac{7.00}{7} = 1.00
$$

一格从 0.20 变成 1.00。剩下 7 个权重，绝对值小于半格的全都变成 0：

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="最大的数变成 7 以后，格线间距变成 1，其余的数几乎都落到 0">
<text x="14.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1.40 时：scale = 0.20</text><line x1="196.6" y1="34.0" x2="196.6" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="202.8" y1="34.0" x2="202.8" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="209.0" y1="34.0" x2="209.0" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="215.2" y1="34.0" x2="215.2" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="221.4" y1="34.0" x2="221.4" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="227.6" y1="34.0" x2="227.6" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="233.8" y1="34.0" x2="233.8" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="240.0" y1="34.0" x2="240.0" y2="74.0" style="stroke:var(--muted);stroke-width:1.2"/><line x1="246.2" y1="34.0" x2="246.2" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="252.4" y1="34.0" x2="252.4" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="258.6" y1="34.0" x2="258.6" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="264.8" y1="34.0" x2="264.8" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="271.0" y1="34.0" x2="271.0" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="277.2" y1="34.0" x2="277.2" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="283.4" y1="34.0" x2="283.4" y2="74.0" style="stroke:var(--line);stroke-width:1.2"/><line x1="255.2" y1="40.0" x2="252.4" y2="68.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="230.1" y1="40.0" x2="227.6" y2="68.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="283.4" y1="40.0" x2="283.4" y2="68.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="220.8" y1="40.0" x2="221.4" y2="68.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="244.3" y1="40.0" x2="246.2" y2="68.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="242.5" y1="40.0" x2="240.0" y2="68.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="233.5" y1="40.0" x2="233.8" y2="68.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="245.3" y1="40.0" x2="246.2" y2="68.0" style="stroke:var(--warn);stroke-width:1.6"/><circle cx="252.4" cy="68.0" r="3.6" style="fill:var(--warn)"/><circle cx="227.6" cy="68.0" r="3.6" style="fill:var(--warn)"/><circle cx="283.4" cy="68.0" r="3.6" style="fill:var(--warn)"/><circle cx="221.4" cy="68.0" r="3.6" style="fill:var(--warn)"/><circle cx="246.2" cy="68.0" r="3.6" style="fill:var(--warn)"/><circle cx="240.0" cy="68.0" r="3.6" style="fill:var(--warn)"/><circle cx="233.8" cy="68.0" r="3.6" style="fill:var(--warn)"/><circle cx="246.2" cy="68.0" r="3.6" style="fill:var(--warn)"/><circle cx="255.2" cy="40.0" r="3.6" style="fill:var(--accent)"/><circle cx="230.1" cy="40.0" r="3.6" style="fill:var(--accent)"/><circle cx="283.4" cy="40.0" r="3.6" style="fill:var(--accent)"/><circle cx="220.8" cy="40.0" r="3.6" style="fill:var(--accent)"/><circle cx="244.3" cy="40.0" r="3.6" style="fill:var(--accent)"/><circle cx="242.5" cy="40.0" r="3.6" style="fill:var(--accent)"/><circle cx="233.5" cy="40.0" r="3.6" style="fill:var(--accent)"/><circle cx="245.3" cy="40.0" r="3.6" style="fill:var(--accent)"/><text x="293.4" y="45.0" font-size="16" text-anchor="start" style="fill:var(--accent)">1.40</text><text x="14.0" y="118.0" font-size="16" text-anchor="start" style="fill:var(--fg)">换成 7.00：scale = 1.00</text><line x1="23.0" y1="132.0" x2="23.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="23.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−7</text><line x1="54.0" y1="132.0" x2="54.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="54.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−6</text><line x1="85.0" y1="132.0" x2="85.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="85.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−5</text><line x1="116.0" y1="132.0" x2="116.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="116.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−4</text><line x1="147.0" y1="132.0" x2="147.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="147.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−3</text><line x1="178.0" y1="132.0" x2="178.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="178.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−2</text><line x1="209.0" y1="132.0" x2="209.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="209.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−1</text><line x1="240.0" y1="132.0" x2="240.0" y2="202.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="240.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="271.0" y1="132.0" x2="271.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="271.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="302.0" y1="132.0" x2="302.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="302.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><line x1="333.0" y1="132.0" x2="333.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="333.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="364.0" y1="132.0" x2="364.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="364.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><line x1="395.0" y1="132.0" x2="395.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="395.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><line x1="426.0" y1="132.0" x2="426.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="426.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><line x1="457.0" y1="132.0" x2="457.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5"/><text x="457.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">7</text><line x1="255.2" y1="146.0" x2="240.0" y2="194.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="230.1" y1="146.0" x2="240.0" y2="194.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="457.0" y1="146.0" x2="457.0" y2="194.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="220.8" y1="146.0" x2="209.0" y2="194.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="244.3" y1="146.0" x2="240.0" y2="194.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="242.5" y1="146.0" x2="240.0" y2="194.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="233.5" y1="146.0" x2="240.0" y2="194.0" style="stroke:var(--warn);stroke-width:1.6"/><line x1="245.3" y1="146.0" x2="240.0" y2="194.0" style="stroke:var(--warn);stroke-width:1.6"/><circle cx="240.0" cy="194.0" r="3.6" style="fill:var(--warn)"/><circle cx="240.0" cy="194.0" r="3.6" style="fill:var(--warn)"/><circle cx="457.0" cy="194.0" r="3.6" style="fill:var(--warn)"/><circle cx="209.0" cy="194.0" r="3.6" style="fill:var(--warn)"/><circle cx="240.0" cy="194.0" r="3.6" style="fill:var(--warn)"/><circle cx="240.0" cy="194.0" r="3.6" style="fill:var(--warn)"/><circle cx="240.0" cy="194.0" r="3.6" style="fill:var(--warn)"/><circle cx="240.0" cy="194.0" r="3.6" style="fill:var(--warn)"/><circle cx="255.2" cy="146.0" r="3.6" style="fill:var(--accent)"/><circle cx="230.1" cy="146.0" r="3.6" style="fill:var(--accent)"/><circle cx="457.0" cy="146.0" r="3.6" style="fill:var(--accent)"/><circle cx="220.8" cy="146.0" r="3.6" style="fill:var(--accent)"/><circle cx="244.3" cy="146.0" r="3.6" style="fill:var(--accent)"/><circle cx="242.5" cy="146.0" r="3.6" style="fill:var(--accent)"/><circle cx="233.5" cy="146.0" r="3.6" style="fill:var(--accent)"/><circle cx="245.3" cy="146.0" r="3.6" style="fill:var(--accent)"/><text x="457.0" y="126.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">7.00</text>
</svg>
<figcaption>图 8　上下两半用同一把横轴。上面 15 条线挤在 −1.40 到 1.40 之间；下面 15 条线铺到 ±7，原来的小数全挤在 0 旁边，6 个被吸到 0。</figcaption>
</figure>

只有 −0.62 过了半格，变成 −1.00；其余 6 个都成了 0。还原出来的矩阵是：

$$
\hat W = \begin{pmatrix} 0 & 0 & 7 & -1 \\ 0 & 0 & 0 & 0 \end{pmatrix}
$$

$$
\begin{aligned}
\hat y_1 &= 7 \times (-1) + (-1) \times 3 = -10.00 \\
\hat y_2 &= 0
\end{aligned}
$$

第一行从 −8.20 偏到 −10.00，第二行整个没了。第二行里根本没有大数，它是被第一行的 7.00 连累的。这种比同伴大很多的数，就是 KV Cache 那一讲说的**离群值**。

## 第七步：少几个数共用一个 scale

办法也和 KV Cache 那一讲一样：分组。一个 scale 管多少个数，叫量化的**粒度**。权重矩阵有三种常见的分法：

- **按张量**：整个矩阵共用一个 scale。刚才就是。（张量就是「一块数」，这里指整个矩阵。）
- **按通道**：每一行一个 scale。（那一讲里 $K$ 的一列叫一个通道。权重矩阵的一行算出输出的一个数，也就是输出的一个通道，所以这里一行是一个通道。）
- **按组**：每一行再切成小段，每段一个 scale。小例子里 2 个数一段。

还是用带 7.00 的矩阵。**按通道**时，第一行没变，scale 还是 1.00。第二行自己一组，最大的是 0.21：

$$
\text{scale} = \frac{0.21}{7} = 0.03
$$

0.14 是 4.67 格，取 5，还原成 0.15；0.08 是 2.67 格，取 3，还原成 0.09；−0.21 正好是 −7 格；0.17 是 5.67 格，取 6，还原成 0.18。第二行得救了：

$$
\begin{aligned}
\hat y_2 &= 0.15 \times 2 + 0.09 \times 1 \\
&\quad + (-0.21) \times (-1) + 0.18 \times 3 \\
&= 0.30 + 0.09 + 0.21 + 0.54 \\
&= 1.14
\end{aligned}
$$

**按组**时，第一行的 0.49 和 −0.32 也和 7.00 分开了，它们的 scale 是 $0.49 \div 7 = 0.07$。0.49 正好 7 格；−0.32 是 −4.57 格，取 −5，还原成 −0.35。第二行也切成两段，scale 分别是 0.02 和 0.03。

<figure class="fig">
<svg viewBox="0 0 480 306" role="img" aria-label="按张量、按通道、按组三种分法下还原出来的权重">
<text x="240.0" y="20.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">还原出来的权重</text><text x="462.0" y="20.0" font-size="16" text-anchor="end" style="fill:var(--muted)">scale</text><text x="14.0" y="74.0" font-size="16" text-anchor="start" style="fill:var(--fg)">按张量</text><rect x="101.0" y="39.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="128.0" y="57.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.00</text><rect x="165.0" y="39.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="192.0" y="57.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.00</text><rect x="229.0" y="39.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="256.0" y="57.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">7.00</text><rect x="293.0" y="39.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="320.0" y="57.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">−1.00</text><rect x="101.0" y="75.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="128.0" y="93.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.00</text><rect x="165.0" y="75.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="192.0" y="93.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.00</text><rect x="229.0" y="75.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="256.0" y="93.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.00</text><rect x="293.0" y="75.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="320.0" y="93.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.00</text><rect x="97.5" y="35.5" width="253.0" height="69.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="462.0" y="75.0" font-size="16" text-anchor="end" style="fill:var(--muted)">1.00</text><text x="14.0" y="166.0" font-size="16" text-anchor="start" style="fill:var(--fg)">按通道</text><rect x="101.0" y="131.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="128.0" y="149.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.00</text><rect x="165.0" y="131.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="192.0" y="149.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.00</text><rect x="229.0" y="131.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="256.0" y="149.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">7.00</text><rect x="293.0" y="131.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="320.0" y="149.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">−1.00</text><rect x="101.0" y="167.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="128.0" y="185.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.15</text><rect x="165.0" y="167.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="192.0" y="185.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.09</text><rect x="229.0" y="167.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="256.0" y="185.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−0.21</text><rect x="293.0" y="167.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="320.0" y="185.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.18</text><rect x="97.5" y="127.5" width="253.0" height="33.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><rect x="97.5" y="163.5" width="253.0" height="33.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="462.0" y="149.5" font-size="16" text-anchor="end" style="fill:var(--muted)">1.00</text><text x="462.0" y="185.5" font-size="16" text-anchor="end" style="fill:var(--muted)">0.03</text><text x="14.0" y="258.0" font-size="16" text-anchor="start" style="fill:var(--fg)">按组</text><rect x="101.0" y="223.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="128.0" y="241.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.49</text><rect x="165.0" y="223.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="192.0" y="241.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−0.35</text><rect x="229.0" y="223.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="256.0" y="241.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">7.00</text><rect x="293.0" y="223.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn);fill-opacity:0.3"/><text x="320.0" y="241.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">−1.00</text><rect x="101.0" y="259.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="128.0" y="277.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.14</text><rect x="165.0" y="259.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="192.0" y="277.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.08</text><rect x="229.0" y="259.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="256.0" y="277.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−0.21</text><rect x="293.0" y="259.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="320.0" y="277.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.18</text><rect x="97.5" y="219.5" width="125.0" height="33.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><rect x="225.5" y="219.5" width="125.0" height="33.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><rect x="97.5" y="255.5" width="125.0" height="33.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><rect x="225.5" y="255.5" width="125.0" height="33.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="462.0" y="241.5" font-size="16" text-anchor="end" style="fill:var(--muted)">0.07，1.00</text><text x="462.0" y="277.5" font-size="16" text-anchor="end" style="fill:var(--muted)">0.02，0.03</text>
</svg>
<figcaption>图 9　一个方框里的数共用一个 scale。橙色的格子偏离原值三成以上：按张量 7 个，按通道 3 个，按组只剩 1 个。</figcaption>
</figure>

看橙色的格子越来越少。剩下的那一个是 −0.62：它和 7.00 同组，还是被拖成了 −1.00。大数只能连累自己那一组，组越小，被连累的越少。

按组还原出来的第一行，乘上 $x$ 是 $0.98 - 0.35 - 7.00 - 3.00 = -9.37$。三种分法都算一遍，这是带 7.00 的矩阵，标准答案是 −8.20 和 1.08：

| 粒度 | $\hat y_1$ | 偏差 | $\hat y_2$ | 偏差 |
| --- | --- | --- | --- | --- |
| 按张量 | $-10.00$ | $-1.80$ | $0.00$ | $-1.08$ |
| 按通道 | $-10.00$ | $-1.80$ | $1.14$ | $0.06$ |
| 按组 | $-9.37$ | $-1.17$ | $1.11$ | $0.03$ |

没有离群值时，细分也有好处。换回原来 1.40 的矩阵，标准答案是 −2.60 和 1.08：

| 粒度 | $\hat y_1$ | 偏差 | $\hat y_2$ | 偏差 |
| --- | --- | --- | --- | --- |
| 按张量 | $-2.80$ | $-0.20$ | $1.20$ | $0.12$ |
| 按通道 | $-2.80$ | $-0.20$ | $1.14$ | $0.06$ |
| 按组 | $-2.57$ | $0.03$ | $1.11$ | $0.03$ |

**代价**是 scale 也要占地方。每组存一个 16 位的 scale，摊到组里的 $g$ 个权重上，每个权重多占 $16/g$ 位：

$$
\text{每个权重的位数} = b + \frac{16}{g}
$$

小例子里 $g = 2$，是 $4 + 8 = 12$ 位，亏了。真实的模型常用 $g = 128$（GPTQ 和 AWQ 两篇论文都用过，后面会讲它们）：$4 + 16/128 = 4.125$ 位，多出来的几乎可以不计。

本地跑模型常用的 llama.cpp 把组切得更小，32 个权重一组。直接存的话，每组一个 scale 加一个起点，$4 + 32/32 = 5$ 位。它再压一次：把 8 组合成一大组，共 256 个权重，每组的 scale 和起点也量化成 6 位整数，整个大组再用两个 16 位的数来还原它们：

| 存什么 | 位数 |
| --- | --- |
| 256 个编号 | $256 \times 4 = 1024$ |
| 8 组的 scale 和起点 | $8 \times (6 + 6) = 96$ |
| 大组共用的两个数 | $2 \times 16 = 32$ |
| 合计 | $1152$ |

$1152 \div 256 = 4.5$ 位。这个格式叫 Q4_K。下载模型时常见的 **Q4_K_M** 大部分用它，只有一半的层里的 $W_V$、一半的层里的 MLP 降维矩阵，以及最后的输出投影矩阵，用 6 位的 Q6_K（连 scale 是 6.5625 位）。Llama-3.1-8B 这样压完，平均每个权重 4.89 位。

<details class="pause"><summary>停一下：每 32 个权重一组、每组只存一个 16 位的 scale，平均每个权重几位？8B 模型比 <i>g</i> = 128 时大多少？</summary>

$4 + 16/32 = 4.5$ 位，比 $g = 128$ 的 4.125 位多 0.375 位。

8,030,261,248 个权重，每个多 0.375 位，一共多 $8.03 \times 10^9 \times 0.375 \div 8 \approx 0.38 \times 10^9$ B，也就是 0.38 GB，大约多 9%。组切细，误差小，体积大，要在两头之间选。

</details>

## 第八步：$x$ 里也有大数（AWQ）

到这里只看了权重。可是第四步说过，一个权重给输出带来的偏差是**误差乘上 $x$**。如果 $x$ 里有一个数特别大，和它相乘的那一列权重哪怕只错一点，输出也会偏很多。

真实的模型正是这样。MLP 那一讲把神经元的输出叫激活；说得宽一点，流过网络的这些 $x$ 都叫**激活**。LLM.int8() 论文（Dettmers 等，2022）发现：67 亿参数以上的模型，每一层的激活里都有几个固定的维度特别大，最大能到别的维度的 20 倍。这样的维度很少，130 亿参数以内的模型里最多 7 个，却非常要紧：把它们清零，模型的困惑度会升高 600%–1000%（困惑度是模型预测下一个 token 有多拿不准，越低越好）；随便清掉别的 7 个维度，只升高 0.1%。

放到小例子里：把 $x_2$ 从 1 换成 20，权重用回原来的矩阵（最大是 1.40），只看第一行，scale 是 0.20。

$$
\begin{aligned}
y_1 &= 0.98 - 0.32 \times 20 - 1.40 - 1.86 \\
&= -8.68 \\[6pt]
\hat y_1 &= 0.80 - 0.40 \times 20 - 1.40 - 1.80 \\
&= -10.40
\end{aligned}
$$

偏了 $-1.72$，其中 $-0.08 \times 20 = -1.60$ 全是第 2 列带来的。

能不能不多花一位，就让第 2 列更准？AWQ 论文（Lin 等，2023）的办法是：压之前，**把第 2 列的权重乘 2，同时把 $x_2$ 除以 2**。乘积没变：

$$
-0.64 \times 10 = -0.32 \times 20 = -6.40
$$

但是压的时候不一样了。−0.64 是 −3.2 格，取 −3，还原成 −0.60，误差 +0.04：

<figure class="fig">
<svg viewBox="0 0 480 290" role="img" aria-label="第 2 列的权重放大 2 倍再压，误差乘上的 x 小了一半">
<text x="14.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--fg)">直接压：−0.32 → −0.40</text><line x1="60.0" y1="34.0" x2="60.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><text x="60.0" y="102.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−1.0</text><line x1="132.0" y1="34.0" x2="132.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><text x="132.0" y="102.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.8</text><line x1="204.0" y1="34.0" x2="204.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><text x="204.0" y="102.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.6</text><line x1="276.0" y1="34.0" x2="276.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><text x="276.0" y="102.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.4</text><line x1="348.0" y1="34.0" x2="348.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><text x="348.0" y="102.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.2</text><line x1="420.0" y1="34.0" x2="420.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><text x="420.0" y="102.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0.0</text><line x1="304.8" y1="44.0" x2="276.0" y2="72.0" style="stroke:var(--warn);stroke-width:2"/><circle cx="276.0" cy="72.0" r="5.5" style="fill:var(--warn)"/><circle cx="304.8" cy="44.0" r="5.5" style="fill:var(--accent)"/><text x="14.0" y="130.0" font-size="16" text-anchor="start" style="fill:var(--warn)">误差 −0.08 × 20 = −1.60</text><text x="14.0" y="168.0" font-size="16" text-anchor="start" style="fill:var(--fg)">先放大 2 倍：−0.64 → −0.60</text><line x1="60.0" y1="182.0" x2="60.0" y2="230.0" style="stroke:var(--line);stroke-width:1.5"/><text x="60.0" y="250.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−1.0</text><line x1="132.0" y1="182.0" x2="132.0" y2="230.0" style="stroke:var(--line);stroke-width:1.5"/><text x="132.0" y="250.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.8</text><line x1="204.0" y1="182.0" x2="204.0" y2="230.0" style="stroke:var(--line);stroke-width:1.5"/><text x="204.0" y="250.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.6</text><line x1="276.0" y1="182.0" x2="276.0" y2="230.0" style="stroke:var(--line);stroke-width:1.5"/><text x="276.0" y="250.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.4</text><line x1="348.0" y1="182.0" x2="348.0" y2="230.0" style="stroke:var(--line);stroke-width:1.5"/><text x="348.0" y="250.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.2</text><line x1="420.0" y1="182.0" x2="420.0" y2="230.0" style="stroke:var(--line);stroke-width:1.5"/><text x="420.0" y="250.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0.0</text><line x1="189.6" y1="192.0" x2="204.0" y2="220.0" style="stroke:var(--warn);stroke-width:2"/><circle cx="204.0" cy="220.0" r="5.5" style="fill:var(--warn)"/><circle cx="189.6" cy="192.0" r="5.5" style="fill:var(--accent)"/><text x="14.0" y="278.0" font-size="16" text-anchor="start" style="fill:var(--warn)">误差 +0.04 × 10 = +0.40</text>
</svg>
<figcaption>图 10　格线没变，还是 0.20 一格。下面的权重放大了 2 倍，它要乘的 <i>x</i>₂ 从 20 变成了 10。</figcaption>
</figure>

为什么会更准？格线还是 1.40 决定的，一格 0.20，误差还是最多半格。可是这个误差现在只乘 10，不乘 20，第 2 列带来的偏差，上限从 $0.10 \times 20 = 2$ 降到了 $0.10 \times 10 = 1$。整行重算：

$$
\begin{aligned}
\hat y_1 &= 0.80 - 0.60 \times 10 - 1.40 - 1.80 \\
&= -8.40
\end{aligned}
$$

偏差从 $-1.72$ 变成 $+0.28$，一位也没多存。$x_2$ 除以 2 这一步，运行时也不用真的去除：$x_2$ 是前一步乘上一组参数算出来的，把那组参数先除以 2 存好，出来的 $x_2$ 就已经是一半了。

真实的 AWQ 要给每一列选一个倍数。它拿一小批文字喂给模型，记下每一列激活的平均大小，激活越大的列，倍数也越大。这批文字叫**校准数据**。论文里有个直接的实验：一个 67 亿参数的模型，压到 3 位后困惑度从 10.86 涨到 23.54；只把最要紧的 1% 的列乘 2 再压，就降回 11.92。乘 4 反而变成 12.36，因为有些组的最大值被推高了，同组的其他权重跟着受累。

LLM.int8() 自己的办法更直接：把那几个大的维度挑出来，仍然用 16 位算，其余 99.9% 的部分用 8 位算。

<details class="pause"><summary>停一下：既然乘 2 能更准，为什么不把整行权重都乘 2？</summary>

整行都乘 2，最大的 1.40 就变成 2.80，scale 也变成 $2.80 \div 7 = 0.40$。权重大了一倍，格子也宽了一倍，每个权重落在第几格完全没变，误差除以 2 之后和原来一样，等于什么都没做。

能赚到便宜，是因为只放大了一部分权重，而它们放大后仍然没有超过组里的最大值。

</details>

## 第九步：让后面的权重补前面的误差（GPTQ）

第三步里，每个权重各自去找最近的格线，谁也不管谁。GPTQ（Frantar 等，2022）换了个想法：要紧的是**加起来的输出**准不准，不是每个权重准不准。所以压完一个，就让还没压的权重挪一挪，把刚才的偏差补回来。

还是第一行，$x$ 用回最初的 $(2,\ 1,\ -1,\ 3)$，一格 0.20。从左到右：

**(1) 压 0.49。** 变成 0.40，误差 −0.09，乘 $x_1 = 2$，输出偏了 −0.18。

**(2) 压 −0.32 之前，先让它补 0.18。** 它要乘 $x_2 = 1$，所以自己加 $0.18 \div 1 = 0.18$，变成 −0.14。再压：$-0.14 \div 0.20 = -0.7$，取 −1，还原成 −0.20。比起真正的 −0.32，它多了 0.12，输出累计偏 $-0.18 + 0.12 \times 1 = -0.06$。

**(3) 压 1.40 之前，让它补 0.06。** 它要乘 $x_3 = -1$，所以加 $0.06 \div (-1) = -0.06$，变成 1.34。$1.34 \div 0.20 = 6.7$，取 7，还原成 1.40。它没有变，累计还是 −0.06。

**(4) 压 −0.62 之前，让它补 0.06。** 它要乘 $x_4 = 3$，所以加 $0.06 \div 3 = 0.02$，变成 −0.60，正好是 −3 格。比起 −0.62 多了 0.02，累计偏差是 $-0.06 + 0.02 \times 3 = 0$。

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="逐个压 4 个权重时，输出累计偏了多少">
<line x1="60.0" y1="40.0" x2="440.0" y2="40.0" style="stroke:var(--ok);stroke-width:1.8"/><text x="452.0" y="30.0" font-size="16" text-anchor="end" style="fill:var(--ok)">不偏</text><polyline points="60.0,40.0 96.0,151.6 192.0,201.2 288.0,201.2 384.0,164.0" style="fill:none;stroke:var(--warn);stroke-width:2.5"/><circle cx="96.0" cy="151.6" r="5.5" style="fill:var(--warn)"/><circle cx="192.0" cy="201.2" r="5.5" style="fill:var(--warn)"/><circle cx="288.0" cy="201.2" r="5.5" style="fill:var(--warn)"/><circle cx="384.0" cy="164.0" r="5.5" style="fill:var(--warn)"/><polyline points="60.0,40.0 96.0,151.6 192.0,77.2 288.0,77.2 384.0,40.0" style="fill:none;stroke:var(--accent);stroke-width:2.5"/><circle cx="96.0" cy="151.6" r="5.5" style="fill:var(--accent)"/><circle cx="192.0" cy="77.2" r="5.5" style="fill:var(--accent)"/><circle cx="288.0" cy="77.2" r="5.5" style="fill:var(--accent)"/><circle cx="384.0" cy="40.0" r="5.5" style="fill:var(--accent)"/><text x="86.0" y="157.6" font-size="16" text-anchor="end" style="fill:var(--warn)">−0.18</text><text x="192.0" y="225.2" font-size="16" text-anchor="middle" style="fill:var(--warn)">−0.26</text><text x="288.0" y="225.2" font-size="16" text-anchor="middle" style="fill:var(--warn)">−0.26</text><text x="384.0" y="188.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">−0.20</text><text x="208.0" y="101.2" font-size="16" text-anchor="middle" style="fill:var(--accent)">−0.06</text><text x="288.0" y="101.2" font-size="16" text-anchor="middle" style="fill:var(--accent)">−0.06</text><text x="384.0" y="64.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><text x="96.0" y="262.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 1 个</text><text x="192.0" y="262.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 2 个</text><text x="288.0" y="262.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 3 个</text><text x="384.0" y="262.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 4 个</text><text x="240.0" y="192.2" font-size="16" text-anchor="middle" style="fill:var(--warn)">各压各的</text><text x="240.0" y="68.2" font-size="16" text-anchor="middle" style="fill:var(--accent)">后面补前面</text>
</svg>
<figcaption>图 11　横轴是压完第几个权重，纵轴是输出累计偏了多少。橙线各压各的，最后偏 −0.20；蓝线每次都让下一个权重补上，最后回到 0。</figcaption>
</figure>

压完的第一行是 $(0.40,\ -0.20,\ 1.40,\ -0.60)$，算出来：

$$
0.80 - 0.20 - 1.40 - 1.80 = -2.60
$$

和标准答案一模一样。看第 2 个权重：−0.32 本来该变成 −0.40，现在变成了 −0.20，单看它自己反而更不准，但输出准了。

这里能补到 0，是因为只对着一个 $x$ 补，换一个 $x$ 就不一定了。真实的 GPTQ 用 128 段文字（每段 2048 个 token）做校准，统计 $x$ 的各个维度平时怎么一起变大变小，再按这个统计把误差分摊给所有还没压的权重。这样补不到 0，但对各种输入平均下来都更准。论文里一块 A100 用大约 4 小时压完了 1750 亿参数的模型。

AWQ 和 GPTQ 都要先拿数据算一遍。拿 GPTQ 来说，十亿到三十亿参数的模型要几分钟，上千亿参数的要几小时。压权重有这个工夫，压 KV cache 没有：KV cache 边写边产生，只能当场压；权重训练完就不变了，可以离线慢慢压，压一次，一直用。

## 第十步：真实模型省多少、快多少

**先算大小。** 参数个数 × 每个参数的位数 ÷ 8，就是字节数。Llama-3-8B 用 INT4、每 128 个一组：

$$
\begin{aligned}
&8{,}030{,}261{,}248 \times 4.125 \div 8 \\
&\quad \approx 4.14 \times 10^9\ \text{B} = 4.14\ \text{GB}
\end{aligned}
$$

**再算速度。** 硬件那一讲的式子，时间 = 大小 ÷ 带宽。RTX 4090 的带宽是 1008 GB/s：

$$
\begin{aligned}
\text{BF16：}\ & \frac{ 16.06 }{1008}\ \text{s} = 15.9\ \text{ms} \\[10pt]
\text{INT4：}\ & \frac{ 4.14 }{1008}\ \text{s} = 4.1\ \text{ms}
\end{aligned}
$$

每 15.9 ms 写一个 token，一秒是 $1000 \div 15.9 \approx 63$ 个；每 4.1 ms 写一个，是 243 个左右。

<figure class="fig">
<svg viewBox="0 0 480 194" role="img" aria-label="8B 模型在 RTX 4090 上读一遍参数的时间和每秒 token 上限">
<text x="76.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--muted)">读一遍参数</text><text x="466.0" y="20.0" font-size="16" text-anchor="end" style="fill:var(--muted)">每秒最多</text><text x="14.0" y="55.0" font-size="16" text-anchor="start" style="fill:var(--fg)">BF16</text><rect x="76.0" y="37.0" width="270.9" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.55"/><text x="338.9" y="55.0" font-size="16" text-anchor="end" style="fill:var(--fg)">15.9 ms</text><text x="466.0" y="55.0" font-size="16" text-anchor="end" style="fill:var(--ok)">63 个</text><text x="14.0" y="95.0" font-size="16" text-anchor="start" style="fill:var(--fg)">INT8</text><rect x="76.0" y="77.0" width="135.4" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.8"/><text x="219.4" y="95.0" font-size="16" text-anchor="start" style="fill:var(--fg)">8.0 ms</text><text x="466.0" y="95.0" font-size="16" text-anchor="end" style="fill:var(--ok)">126 个</text><text x="14.0" y="135.0" font-size="16" text-anchor="start" style="fill:var(--fg)">INT4</text><rect x="76.0" y="117.0" width="69.8" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.8"/><text x="153.8" y="135.0" font-size="16" text-anchor="start" style="fill:var(--fg)">4.1 ms</text><text x="466.0" y="135.0" font-size="16" text-anchor="end" style="fill:var(--ok)">243 个</text><text x="14.0" y="175.0" font-size="16" text-anchor="start" style="fill:var(--fg)">计算</text><rect x="76.0" y="157.0" width="3.3" height="26.0" rx="1" style="fill:var(--muted);fill-opacity:1"/><text x="88.0" y="175.0" font-size="16" text-anchor="start" style="fill:var(--muted)">约 0.2 ms，三种情况都差不多</text>
</svg>
<figcaption>图 12　Llama-3-8B 在 RTX 4090 上写一个 token。蓝条是搬参数的时间，灰条是计算的时间（都是推算）。</figcaption>
</figure>

看最下面灰色的那一条，它是真正做计算的时间。GPU 从显存里读进来的是 4 位的编号，在芯片里乘上 scale，还原成 16 位的浮点数，再和 $x$ 相乘。所以要做的乘加一次也没少，还多了一步还原。变快完全是因为**要搬的少了**，而搬本来就占了几乎全部时间。

换成 700 亿参数的 Llama-3-70B（70,553,706,496 个参数），量化就不只是快慢的问题了：

| 每个参数 | 模型大小 | H100（80 GB，3350 GB/s） |
| --- | --- | --- |
| BF16 | 141 GB | 放不下 |
| INT8 | 70.55 GB | 每秒最多 47 个 token |
| INT4（每 128 个一组） | 36.38 GB | 每秒最多 92 个 token |

这些都是推算的上限：只算读参数，没算 KV cache，也假设带宽能跑满。实际会打折扣。llama.cpp 的文档里有一组实测（没写用的是什么机器）：Llama-3.1-8B 从 16 位换成 Q4_K_M，文件从 14.96 GiB 变成 4.58 GiB，是原来的 $1/3.27$；写字从每秒 29.2 个 token 变成 71.9 个，是原来的 2.47 倍，没有到 3.27 倍。

还有一种情况量化帮不上这么多。读入一长段问题，或者同时给很多人写字时，一份权重读进来要和很多个 $x$ 相乘，时间不再全花在搬运上，只压权重就快不了 4 倍，推理服务那一讲会细算这笔账。这时要想更快，就得连激活一起压到 8 位，让乘法本身也变快。

<details class="pause"><summary>停一下：一台 128 GB 统一内存的 M4 Max（带宽 546 GB/s），能跑 Llama-3-70B 吗？每秒最多几个 token？</summary>

看表里的大小。BF16 要 141 GB，放不下。INT8 是 70.55 GB，放得下，每秒最多 $546 \div 70.55 \approx 7.7$ 个。INT4 是 36.38 GB，每秒最多 $546 \div 36.38 \approx 15.0$ 个。

容量决定能不能跑，带宽决定跑多快，INT4 在两头都占便宜。

</details>

## 第十一步：到底损失多少

最后回到开头的问题。Huang 等人（2024）把 Llama-3-8B 压到不同位数，在同一批维基百科文字（WikiText2）上测困惑度，不压时是 6.1：

| 位数 | 直接舍入 | GPTQ | AWQ |
| --- | --- | --- | --- |
| 8 位 | 6.2 | 6.1 | 6.1 |
| 4 位 | 8.5 | 6.5 | 6.6 |
| 3 位 | 27.9 | 8.2 | 8.2 |
| 2 位 | 1900 | 210 | 1,700,000 |

（4 位及以下每 128 个权重一组，8 位不分组。「直接舍入」就是第三步的做法，各找各的格线。）

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="Llama-3-8B 压到 8 位、4 位、3 位之后的困惑度">
<rect x="44.0" y="105.5" width="35.0" height="108.5" rx="3" style="fill:var(--warn);fill-opacity:0.85"/><text x="61.5" y="99.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">6.2</text><rect x="85.0" y="107.2" width="35.0" height="106.8" rx="3" style="fill:var(--accent);fill-opacity:0.85"/><text x="102.5" y="101.2" font-size="16" text-anchor="middle" style="fill:var(--fg)">6.1</text><rect x="126.0" y="107.2" width="35.0" height="106.8" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><text x="143.5" y="101.2" font-size="16" text-anchor="middle" style="fill:var(--fg)">6.1</text><text x="102.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">8 位</text><rect x="190.0" y="65.2" width="35.0" height="148.8" rx="3" style="fill:var(--warn);fill-opacity:0.85"/><text x="207.5" y="59.2" font-size="16" text-anchor="middle" style="fill:var(--fg)">8.5</text><rect x="231.0" y="100.2" width="35.0" height="113.8" rx="3" style="fill:var(--accent);fill-opacity:0.85"/><text x="248.5" y="94.2" font-size="16" text-anchor="middle" style="fill:var(--fg)">6.5</text><rect x="272.0" y="98.5" width="35.0" height="115.5" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><text x="289.5" y="92.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">6.6</text><text x="248.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">4 位</text><rect x="336.0" y="28.5" width="35.0" height="185.5" rx="3" style="fill:var(--warn);fill-opacity:0.85"/><path d="M333.0 56.0 l10.5 -8 l10 8 l10 -8 l10.5 8 l0 7 l-10.5 -8 l-10 8 l-10 -8 l-10.5 8 z" style="fill:var(--bg)"/><text x="353.5" y="22.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">27.9</text><rect x="377.0" y="70.5" width="35.0" height="143.5" rx="3" style="fill:var(--accent);fill-opacity:0.85"/><text x="394.5" y="64.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">8.2</text><rect x="418.0" y="70.5" width="35.0" height="143.5" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><text x="435.5" y="64.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">8.2</text><text x="394.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">3 位</text><line x1="30.0" y1="107.2" x2="462.0" y2="107.2" style="stroke:var(--fg);stroke-width:1.5;stroke-dasharray:5 4"/><line x1="30.0" y1="214.0" x2="462.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.5"/><rect x="44.0" y="254.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn);fill-opacity:0.85"/><text x="64.0" y="266.0" font-size="16" text-anchor="start" style="fill:var(--muted)">直接舍入</text><rect x="150.0" y="254.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent);fill-opacity:0.85"/><text x="170.0" y="266.0" font-size="16" text-anchor="start" style="fill:var(--muted)">GPTQ</text><rect x="232.0" y="254.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><text x="252.0" y="266.0" font-size="16" text-anchor="start" style="fill:var(--muted)">AWQ</text><line x1="306.0" y1="261.0" x2="330.0" y2="261.0" style="stroke:var(--fg);stroke-width:1.5;stroke-dasharray:5 4"/><text x="336.0" y="266.0" font-size="16" text-anchor="start" style="fill:var(--muted)">16 位：6.1</text>
</svg>
<figcaption>图 13　Llama-3-8B 压到不同位数后的困惑度，越低越好。虚线是不压时的 6.1。3 位的橙柱太高，截断了。</figcaption>
</figure>

- **8 位**：只压权重的话，哪种压法都几乎没有损失。
- **4 位**：直接舍入涨了 $2.4 \div 6.1 \approx 39\%$，用上 GPTQ 或 AWQ，只涨 7%–8%。前面两步的功夫没有白费。
- **3 位**：开始明显变差。
- **2 位**：只剩三四条线，这三种方法压出来的模型都废了。

模型越大，往往越经得起压。GPTQ 论文把 OPT 系列压到 4 位：67 亿参数的，困惑度从 10.86 涨到 11.39，涨了 5%；1750 亿参数的，从 8.34 涨到 8.37，几乎没变。

做题也类似。AWQ 论文把 Llama-2 压到 4 位，测小学数学题 GSM8K 的正确率：7B 的模型从 13.87% 变成 13.57%，70B 的从 56.41% 变成 56.40%。

所以「4 位左右」成了在自己电脑上跑模型的常用选择。困惑度只是一个平均数，具体到你要做的事掉多少，还是要自己测一遍。

更进一步的做法，是在训练的最后阶段（后训练）就让模型按 4 位的权重来算，边压边调整，模型会自己适应这些格子。OpenAI 的 gpt-oss-120b 和月之暗面的 Kimi K2 Thinking（都在 2025 年发布）就是这样，发布出来的文件里，占大头的那部分权重直接就是 4 位的。（Kimi 用的是 INT4；gpt-oss 用的 MXFP4 是 4 位的浮点数：1 位符号、2 位指数、1 位尾数，每 32 个共用一个 8 位的 scale。）

## 实验里讲了什么

0. **一个数的每一位。** 输入任意一个数，看它在 FP32、BF16、FP16 里的三段，以及读回来的算式；默认是本文的 −0.32，也可以试 70000。
1. **铺格线。** 本文的 8 个权重，拖位数看它们吸附到哪条线，把 1.40 换成 7.00 看格线怎么被撑开；再换成 4096 个随机权重，比较对称和非对称。
2. **粒度。** 先在本文的小矩阵上切换按张量、按通道、按组，看哪些格子变橙；再看 64 × 1024 的大矩阵，误差怎么一级一级降下来。
3. **矩阵乘法。** 先在第一行上比较直接舍入、AWQ、GPTQ，拖 $x_2$ 看偏差怎么变；再用 128 × 512 的矩阵乘一批输入，看输出误差随位数的变化。
4. **显存与速度。** 选模型、精度、显卡和卡数，看放不放得下、每秒最多几个 token。
5. **小网络。** 页面里现场训练一个小网络，压到不同位数，看它的曲线什么时候开始走样。

## 和前后两讲的关系

前面三讲省的都是一边写一边变长的 KV cache：把每个数压小，少留几份，换成固定大小的本子。这一讲压的是训练完就不变的权重。铺格线、分组、防离群值，用的还是 KV Cache 那一讲的那一套；多出来的 AWQ 和 GPTQ，是因为权重可以离线慢慢压。权重和 KV cache 可以一起压。

下一讲打开一个真的模型文件夹，看权重在文件里怎么放，除了权重还装了什么，也把 Q4_K_M 这个名字拆开来读。再下一讲推理服务接着算带宽这笔账：很多人一起用同一个模型时，一次读进来的权重可以大家分，瓶颈会从读权重转到读 KV cache。再后面的 MoE 会让参数的总数再大好几倍，量化也就更离不开。

## 延伸阅读

- Dettmers et al., *LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale* (NeurIPS 2022)
- Frantar et al., *GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers* (ICLR 2023)
- Lin et al., *AWQ: Activation-aware Weight Quantization for On-Device LLM Compression and Acceleration* (MLSys 2024)
- Huang et al., *An empirical study of LLaMA3 quantization: from LLMs to MLLMs* (Visual Intelligence, 2024)，第十一步的困惑度出自表 1
- llama.cpp 的 `tools/quantize/README.md`：各种格式的实际位数、文件大小和速度
