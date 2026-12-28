---
title: "MLP：注意力之后，每个词自己查一查"
description: "一层 Transformer 的另一半。接着注意力那一讲算出的「小米」往下手算一个 2 → 4 → 2 的小 MLP：四个神经元各问一个问题，答案是「是」才亮，亮了就往向量里写一笔；再看没有激活函数为什么不行，一步步换成 Llama、Qwen 用的 SwiGLU，数清一层的参数，最后到 Qwen3-0.6B 里找真正在分辨两个「小米」的神经元。"
pubDate: 2026-10-19
updatedDate: 2026-12-28
tags: ["Transformer", "MLP", "SwiGLU", "Qwen3"]
lab: /labs/mlp/
series: ai-mastery
order: 8
---

<!-- 本文由 labs-src/mlp/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

一层 Transformer = 注意力 + MLP。注意力让词和词交换信息；MLP 让每个词拿着自己的向量，单独回答一排固定的问题。每个问题归一个**神经元**管：答案是「是」，这个神经元就亮，往向量里写一笔；答案是「不是」，就什么也不写。写成一行公式是：

$$
x'' = x' + W_{\text{down}}\,\operatorname{ReLU}\!\left(W_{\text{up}}\,x' + b\right)
$$

$x'$ 是注意力算完的向量，$x''$ 是 MLP 算完的向量。中间的每个符号，下面用一个能手算的小例子一步一步算出来，再换成 Llama、Qwen 真正在用的写法 SwiGLU。

## 第一步：MLP 从注意力手里接过什么

注意力那一讲的句子是「粮油 店 买了 小米」，每个向量只有 2 个数，第 1 个数是「像手机」的程度，第 2 个数是「像粮食」的程度。「小米」的向量在那一讲里变了一次：

- 查表得到 $x = (0.5,\ 0.5)$，像手机和像粮食各占一半。
- 算完注意力，变成 $x' = (0.736,\ 1.657)$，因为它从「粮油」那里读到了「像粮食」。

这一讲就从 $x'$ 开始，沿用那一讲手算出来的这两个数（只有一个头，也没有加位置编码；MLP 不关心这个向量是怎么来的，拿到什么就算什么）。

注意力做的事，是把别的词的内容按份额搬过来、加上去。它没有接着往下想：既然已经知道是粮食了，向量里「像手机」的那 0.736 是不是该去掉？这一步判断由紧跟在后面的 MLP 来做。MLP 是 multilayer perceptron（多层感知机）的缩写；不少资料叫它前馈网络（feed-forward network，简称 FFN），向量那一讲里 GPT-2 的「FFN」就是它。

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="一层 Transformer：注意力的箭头横着从别的词指向小米，MLP 的箭头只竖着走">
<text x="96.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">粮油</text><line x1="96.0" y1="32.0" x2="96.0" y2="53.2" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M96.0 62.0 L91.5 52.0 L100.5 52.0 z" style="fill:var(--line)"/><text x="200.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">店</text><line x1="200.0" y1="32.0" x2="200.0" y2="53.2" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M200.0 62.0 L195.5 52.0 L204.5 52.0 z" style="fill:var(--line)"/><text x="304.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">买了</text><line x1="304.0" y1="32.0" x2="304.0" y2="53.2" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M304.0 62.0 L299.5 52.0 L308.5 52.0 z" style="fill:var(--line)"/><text x="418.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">小米</text><line x1="418.0" y1="32.0" x2="418.0" y2="53.2" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M418.0 62.0 L413.5 52.0 L422.5 52.0 z" style="fill:var(--line)"/><text x="8.0" y="100.0" font-size="16" text-anchor="start" style="fill:var(--fg)">注意力</text><circle cx="96.0" cy="74.0" r="5" style="fill:var(--muted)"/><line x1="103.0" y1="76.0" x2="397.3" y2="126.5" style="stroke:var(--fg);stroke-width:2.6336047927078656;fill:none"/><path d="M406.0 128.0 L395.3 130.7 L396.9 121.9 z" style="fill:var(--fg)"/><circle cx="200.0" cy="74.0" r="5" style="fill:var(--muted)"/><line x1="207.0" y1="76.0" x2="397.5" y2="125.8" style="stroke:var(--fg);stroke-width:1.7399516056645707;fill:none"/><path d="M406.0 128.0 L395.1 129.8 L397.4 121.1 z" style="fill:var(--fg)"/><circle cx="304.0" cy="74.0" r="5" style="fill:var(--muted)"/><line x1="311.0" y1="76.0" x2="398.3" y2="123.8" style="stroke:var(--fg);stroke-width:1.5576558823429076;fill:none"/><path d="M406.0 128.0 L395.0 127.1 L399.3 119.2 z" style="fill:var(--fg)"/><circle cx="418.0" cy="74.0" r="5" style="fill:var(--muted)"/><line x1="418.0" y1="80.0" x2="418.0" y2="109.2" style="stroke:var(--fg);stroke-width:2.0687877192846558;fill:none"/><path d="M418.0 118.0 L413.5 108.0 L422.5 108.0 z" style="fill:var(--fg)"/><circle cx="418.0" cy="130.0" r="7" style="fill:var(--warn)"/><line x1="96.0" y1="80.0" x2="96.0" y2="190.0" style="stroke:var(--line);stroke-width:2;stroke-dasharray:4 4;fill:none"/><line x1="200.0" y1="80.0" x2="200.0" y2="190.0" style="stroke:var(--line);stroke-width:2;stroke-dasharray:4 4;fill:none"/><line x1="304.0" y1="80.0" x2="304.0" y2="190.0" style="stroke:var(--line);stroke-width:2;stroke-dasharray:4 4;fill:none"/><line x1="418.0" y1="138.0" x2="418.0" y2="181.2" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><path d="M418.0 190.0 L413.5 180.0 L422.5 180.0 z" style="fill:var(--warn)"/><text x="432.0" y="168.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">x′</tspan></text><text x="8.0" y="218.0" font-size="16" text-anchor="start" style="fill:var(--fg)">MLP</text><rect x="62.0" y="194.0" width="68.0" height="38.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="96.0" y="218.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">MLP</text><line x1="96.0" y1="232.0" x2="96.0" y2="253.2" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M96.0 262.0 L91.5 252.0 L100.5 252.0 z" style="fill:var(--line)"/><rect x="166.0" y="194.0" width="68.0" height="38.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="200.0" y="218.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">MLP</text><line x1="200.0" y1="232.0" x2="200.0" y2="253.2" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M200.0 262.0 L195.5 252.0 L204.5 252.0 z" style="fill:var(--line)"/><rect x="270.0" y="194.0" width="68.0" height="38.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="304.0" y="218.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">MLP</text><line x1="304.0" y1="232.0" x2="304.0" y2="253.2" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M304.0 262.0 L299.5 252.0 L308.5 252.0 z" style="fill:var(--line)"/><rect x="384.0" y="194.0" width="68.0" height="38.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="418.0" y="218.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">MLP</text><line x1="418.0" y1="232.0" x2="418.0" y2="253.2" style="stroke:var(--ok);stroke-width:2.5;fill:none"/><path d="M418.0 262.0 L413.5 252.0 L422.5 252.0 z" style="fill:var(--ok)"/><text x="432.0" y="256.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--ok)"><tspan font-style="italic">x″</tspan></text>
</svg>
<figcaption>图 1　一层 Transformer 的两半。注意力那一排，箭头从别的词指向「小米」（粗细是份额；别的词同样会做，这里只画「小米」）；MLP 那一排，每个词各进各的，词和词之间没有线。「小米」先变成橙色的 <i>x′</i>，再变成绿色的 <i>x″</i>。</figcaption>
</figure>

四个词用的是**同一个** MLP，里面的数完全相同，只是各算各的，互相看不见。所以下面只盯着「小米」一个词，就能把 MLP 讲完。

我们要让这个小 MLP 做到一件事：看出「小米」已经是粮食了，就把「像手机」压下去，把「像粮食」再抬高；还看不出来的时候，什么也不动。

## 第二步：一个神经元就是一个问题

一个神经元手里有一串固定的数，和输入向量一样长，叫**权重**，记作 $w$。它做的第一件事，是拿 $w$ 和输入向量做点积。

第 1 个神经元的权重取 $w = (-1,\ 1)$。和 $x' = (0.736,\ 1.657)$ 做点积：

$$
\begin{aligned}
w \cdot x' &= (-1) \times 0.736 + 1 \times 1.657 \\
&= -0.736 + 1.657 = 0.921
\end{aligned}
$$

「像手机」乘了 −1，「像粮食」乘了 1，加起来就是「像粮食」减「像手机」。所以这串权重等于在问：**像粮食比像手机多出多少？**「小米」的回答是多出 0.921。

再拿没经过注意力的 $x = (0.5,\ 0.5)$ 问同一个问题：

$$
w \cdot x = (-1) \times 0.5 + 1 \times 0.5 = 0
$$

两样一样多，多出 0。

<figure class="fig">
<svg viewBox="0 0 480 290" role="img" aria-label="神经元 1 的权重箭头 w，和两个小米向量">
<line x1="57.3" y1="262.0" x2="393.9" y2="262.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M402.7 262.0 L392.7 266.5 L392.7 257.5 z" style="fill:var(--line)"/><line x1="222.0" y1="262.0" x2="222.0" y2="41.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M222.0 32.5 L226.5 42.5 L217.5 42.5 z" style="fill:var(--line)"/><text x="402.7" y="284.0" font-size="16" text-anchor="end" style="fill:var(--muted)">像手机</text><text x="230.0" y="34.5" font-size="16" text-anchor="start" style="fill:var(--muted)">像粮食</text><line x1="222.0" y1="262.0" x2="380.6" y2="103.4" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 5;fill:none"/><text x="384.6" y="107.4" font-size="16" text-anchor="start" style="fill:var(--muted)">点积 = 0</text><line x1="222.0" y1="262.0" x2="106.2" y2="146.2" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M100.0 140.0 L110.3 143.9 L103.9 150.3 z" style="fill:var(--accent)"/><text x="94.0" y="130.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)"><tspan font-style="italic">w</tspan><tspan> (−1, 1)</tspan></text><line x1="222.0" y1="262.0" x2="276.8" y2="207.2" style="stroke:var(--muted);stroke-width:2.5;fill:none"/><path d="M283.0 201.0 L279.1 211.3 L272.7 204.9 z" style="fill:var(--muted)"/><text x="295.0" y="219.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">x</tspan><tspan> (0.5, 0.5)</tspan></text><line x1="222.0" y1="262.0" x2="308.2" y2="67.9" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M311.8 59.8 L311.8 70.8 L303.6 67.2 z" style="fill:var(--warn)"/><text x="321.8" y="61.8" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">x′</tspan><tspan> (0.736, 1.657)</tspan></text><line x1="311.8" y1="59.8" x2="165.8" y2="205.8" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><circle cx="165.8" cy="205.8" r="5" style="fill:var(--warn)"/>
</svg>
<figcaption>图 2　蓝色是神经元 1 的权重 <i>w</i>。灰色的 <i>x</i> 和它垂直，点积是 0；橙色的 <i>x′</i> 往它那一侧偏，投影落在 <i>w</i> 上（橙点），点积是正的。</figcaption>
</figure>

注意力里的点积是两个词之间的事：一个词出 $q$，另一个词出 $k$。这里不一样，$w$ 不来自任何一个词，它是写在模型里的固定数字，所有词来了都问同一个问题。这些数和 $W_Q$、$W_K$ 一样，是训练时一点点调出来的；我们的小例子里是手工选的，只作示意。

## 第三步：偏置：多到什么程度才算数

只要「像粮食」多出一点点，点积就是正的。比如 $(0.5,\ 0.6)$，点积是 0.1，这时说「它是粮食」还太早。我们希望多出 0.5 以上才算数。

做法是给点积加上一个固定的数，这里加 −0.5，也就是先扣掉 0.5 再说。这个固定的数叫**偏置**，记作 $b$，和向量那一讲线性层里的 $b$ 是同一个东西。加完的结果记作 $z$：

$$
z = w \cdot x + b
$$

两个「小米」分别算：

$$
z(x') = 0.921 - 0.5 = 0.421
$$

$$
z(x) = 0 - 0.5 = -0.5
$$

现在看 $z$ 的正负就知道答案：正数是「是」，负数是「不是」。

<figure class="fig">
<svg viewBox="0 0 480 304" role="img" aria-label="偏置把亮与不亮的分界线从对角线往上推了 0.5">
<polygon points="120.0,215.0 120.0,38.1 296.9,38.1" style="fill:var(--accent);opacity:0.16"/><line x1="120.0" y1="276.0" x2="377.3" y2="276.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M386.1 276.0 L376.1 280.5 L376.1 271.5 z" style="fill:var(--line)"/><line x1="120.0" y1="276.0" x2="120.0" y2="30.9" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M120.0 22.1 L124.5 32.1 L115.5 32.1 z" style="fill:var(--line)"/><text x="386.1" y="298.0" font-size="16" text-anchor="end" style="fill:var(--muted)">像手机</text><text x="128.0" y="24.1" font-size="16" text-anchor="start" style="fill:var(--muted)">像粮食</text><line x1="120.0" y1="276.0" x2="315.2" y2="80.8" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 5;fill:none"/><text x="321.2" y="86.8" font-size="16" text-anchor="start" style="fill:var(--muted)">没有偏置</text><line x1="120.0" y1="215.0" x2="296.9" y2="38.1" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><text x="304.9" y="44.1" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)"><tspan font-style="italic">b</tspan><tspan> = −0.5</tspan></text><text x="132.2" y="99.1" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">亮</text><circle cx="120.0" cy="154.0" r="5" style="fill:var(--muted)"/><text x="110.0" y="159.0" font-size="16" text-anchor="end" style="fill:var(--muted)">粮油</text><circle cx="242.0" cy="276.0" r="5" style="fill:var(--muted)"/><text x="242.0" y="264.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">数码</text><circle cx="181.0" cy="215.0" r="6" style="fill:var(--muted)"/><text x="193.0" y="229.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><circle cx="209.8" cy="73.8" r="6" style="fill:var(--warn)"/><text x="199.8" y="63.8" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">x′</tspan></text>
</svg>
<figcaption>图 3　虚线是没有偏置时的分界线，蓝线是加上 <i>b</i> = −0.5 之后的。只有落在蓝色区域里的向量，这个神经元才说「是」：<i>x′</i> 和「粮油」在里面，<i>x</i> 和「数码」在外面。</figcaption>
</figure>

「粮油」是 $(0,\ 1)$。「数码」是注意力那一讲「停一下」里出现过的词，$(1,\ 0)$，只像手机。

## 第四步：ReLU：答案是「不是」就归零

答案是「不是」的时候，我们希望神经元不出声，而不是输出一个 −0.5。所以再过一道函数 **ReLU**：正数原样留下，负数一律变成 0。

$$
\operatorname{ReLU}(z) = \max(0,\ z)
$$

$\max(0,\ z)$ 的意思是「0 和 $z$ 里取大的那个」。输出的这个数叫神经元的**激活**，记作 $a$。$a$ 大于 0，就说这个神经元**亮**了。

$$
\begin{aligned}
x' &: \quad a = \max(0,\ 0.421) = 0.421 \\
x &: \quad a = \max(0,\ -0.5) = 0
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="ReLU：负数变成 0，正数原样输出">
<line x1="28.8" y1="206.0" x2="451.2" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M460.0 206.0 L450.0 210.5 L450.0 201.5 z" style="fill:var(--line)"/><line x1="240.0" y1="226.0" x2="240.0" y2="25.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M240.0 16.8 L244.5 26.8 L235.5 26.8 z" style="fill:var(--line)"/><text x="460.0" y="228.0" font-size="16" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">z</tspan></text><text x="248.0" y="25.6" font-size="16" text-anchor="start" style="fill:var(--muted)">激活</text><polyline points="37.6,206.0 240.0,206.0 420.4,25.6" style="stroke:var(--accent);stroke-width:3;fill:none"/><line x1="277.0" y1="206.0" x2="277.0" y2="169.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><circle cx="277.0" cy="169.0" r="6" style="fill:var(--warn)"/><text x="291.0" y="177.0" font-size="16" text-anchor="start" style="fill:var(--warn)"><tspan font-style="italic">x′</tspan><tspan>：0.421 原样留下</tspan></text><circle cx="196.0" cy="206.0" r="6" style="fill:var(--muted)"/><text x="202.0" y="230.0" font-size="16" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">x</tspan><tspan>：−0.5 变成 0</tspan></text><text x="125.6" y="192.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">不亮</text><text x="350.0" y="63.4" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">亮</text>
</svg>
<figcaption>图 4　ReLU 在 0 处折了一下：左边全部压平成 0，右边原样输出。</figcaption>
</figure>

ReLU 这类夹在中间、逐个数处理的函数，叫**激活函数**。

点积、偏置、ReLU 三步合起来，这个神经元到底在判断什么？拿四种最极端的输入试一遍：

| 输入 | $w \cdot x$ | $z = w \cdot x - 0.5$ | $a$ |
| --- | --- | --- | --- |
| $(0,\ 0)$，两样都不像 | $0$ | $-0.5$ | $0$ |
| $(1,\ 0)$，数码 | $-1$ | $-1.5$ | $0$ |
| $(1,\ 1)$，两样都像 | $0$ | $-0.5$ | $0$ |
| $(0,\ 1)$，粮油 | $1$ | $0.5$ | $0.5$ |

只有「像粮食」**并且**「不像手机」时它才亮，缺一个条件都不亮。这种「几个条件同时满足才通过」的开关叫**与门**。所以第 1 个神经元问的完整问题是：「是粮食、不是手机？」

<details class="pause"><summary>停一下：换两个特征，第 1 个数是「名叫迈克尔」，第 2 个数是「姓乔丹」，有就是 1，没有就是 0。想让神经元只在两个都有时才亮，<i>w</i> 和 <i>b</i> 可以取多少？</summary>

两个条件都要，所以两个权重都取 1：$w = (1,\ 1)$。只有一个条件时点积是 1，两个都有时点积是 2，要让 1 不亮、2 亮，减掉 1 就行：$b = -1$。

验算：两个都有，$1 + 1 - 1 = 1$，亮；只有「迈克尔」，$1 + 0 - 1 = 0$，不亮；都没有，$0 - 1 = -1$，变成 0，不亮。

实验 02 就是这个神经元。把偏置去掉，只有「迈克尔」时点积是 1，它也会亮，于是看到任何一个迈克尔都想到篮球。

</details>

## 第五步：四个神经元一起问（升维）

一个神经元只会问一个问题。再加三个，一共四个：

| 神经元 | 问题 | 权重 $w$ | 偏置 $b$ |
| --- | --- | --- | --- |
| 1 | 是粮食、不是手机？ | $(-1,\ 1)$ | $-0.5$ |
| 2 | 是手机、不是粮食？ | $(1,\ -1)$ | $-0.5$ |
| 3 | 粮食的意思够足？ | $(0,\ 1)$ | $-1$ |
| 4 | 手机的意思够足？ | $(1,\ 0)$ | $-1$ |

3 号的权重只取出「像粮食」，再减 1，问的是「像粮食」有没有超过 1；4 号同样问「像手机」。

把四个 $w$ 一行一行叠起来，就是矩阵 $W_{\text{up}}$；四个 $b$ 叠成一个向量：

$$
W_{\text{up}} = \begin{pmatrix} -1 & 1 \\ 1 & -1 \\ 0 & 1 \\ 1 & 0 \end{pmatrix} \qquad b = \begin{pmatrix} -0.5 \\ -0.5 \\ -1 \\ -1 \end{pmatrix}
$$

矩阵乘向量就是每一行和向量做一次点积，所以 $W_{\text{up}}\,x'$ 就是把四个问题一次问完。四行逐个算：

| 神经元 | 点积 | $z$：加上 $b$ | $a$：过 ReLU |
| --- | --- | --- | --- |
| 1 | $-0.736 + 1.657 = 0.921$ | $0.921 - 0.5 = 0.421$ | $0.421$ |
| 2 | $0.736 - 1.657 = -0.921$ | $-0.921 - 0.5 = -1.421$ | $0$ |
| 3 | $0 + 1.657 = 1.657$ | $1.657 - 1 = 0.657$ | $0.657$ |
| 4 | $0.736 + 0 = 0.736$ | $0.736 - 1 = -0.264$ | $0$ |

$$
a = (0.421,\ 0,\ 0.657,\ 0)
$$

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="两个输入数字连到四个神经元，关于粮食的两个亮了">
<line x1="112.0" y1="94.0" x2="196.0" y2="36.0" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:6 5;fill:none"/><line x1="112.0" y1="196.0" x2="196.0" y2="36.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="112.0" y1="94.0" x2="196.0" y2="102.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="112.0" y1="196.0" x2="196.0" y2="102.0" style="stroke:var(--line);stroke-width:2;stroke-dasharray:6 5;fill:none"/><line x1="112.0" y1="196.0" x2="196.0" y2="168.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="112.0" y1="94.0" x2="196.0" y2="234.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="8.0" y="68.0" width="104.0" height="52.0" rx="6" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="60.0" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">像手机</text><text x="60.0" y="111.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.736</text><rect x="8.0" y="170.0" width="104.0" height="52.0" rx="6" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="60.0" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">像粮食</text><text x="60.0" y="213.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">1.657</text><rect x="196.0" y="8.0" width="276.0" height="56.0" rx="6" style="fill:var(--accent);opacity:0.16"/><rect x="196.0" y="8.0" width="276.0" height="56.0" rx="6" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><text x="208.0" y="31.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">1　是粮食、不是手机？</text><text x="208.0" y="53.0" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">z</tspan><tspan> = 0.421 → 亮，0.421</tspan></text><rect x="196.0" y="74.0" width="276.0" height="56.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="208.0" y="97.0" font-size="16" text-anchor="start" style="fill:var(--muted)">2　是手机、不是粮食？</text><text x="208.0" y="119.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">z</tspan><tspan> = −1.421 → 不亮，0</tspan></text><rect x="196.0" y="140.0" width="276.0" height="56.0" rx="6" style="fill:var(--accent);opacity:0.16"/><rect x="196.0" y="140.0" width="276.0" height="56.0" rx="6" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><text x="208.0" y="163.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">3　粮食的意思够足？</text><text x="208.0" y="185.0" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">z</tspan><tspan> = 0.657 → 亮，0.657</tspan></text><rect x="196.0" y="206.0" width="276.0" height="56.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="208.0" y="229.0" font-size="16" text-anchor="start" style="fill:var(--muted)">4　手机的意思够足？</text><text x="208.0" y="251.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">z</tspan><tspan> = −0.264 → 不亮，0</tspan></text>
</svg>
<figcaption>图 5　2 个数进去，4 个神经元各问各的。实线的权重是 1，虚线是 −1，没有线是 0。蓝底的 1 和 3 亮了。</figcaption>
</figure>

进去 2 个数，出来 4 个数，所以这一步叫**升维**，矩阵的名字里有个 up。升维是为了多问几个问题：矩阵有几行，就能问几个。只留 2 行，就只能问 2 个。

## 第六步：亮了就往向量里写一笔（降维）

现在有 4 个激活，要把它们变成对「小米」向量的修改。「小米」的向量只有 2 个数，所以要用另一个矩阵 $W_{\text{down}}$ 把 4 个数变回 2 个，这一步叫**降维**。

$W_{\text{down}}$ 有 2 行 4 列。看它最方便的办法是**一列一列看**：第几列，就是第几个神经元亮起来时要写的那一笔。

| 神经元 | 亮了写什么 | 对应的列 |
| --- | --- | --- |
| 1（是粮食、不是手机） | 把「像手机」往下压 | $(-1,\ 0)$ |
| 2（是手机、不是粮食） | 把「像粮食」往下压 | $(0,\ -1)$ |
| 3（粮食的意思够足） | 把「像粮食」再抬高 | $(0,\ 1)$ |
| 4（手机的意思够足） | 把「像手机」再抬高 | $(1,\ 0)$ |

四列并排放好：

$$
W_{\text{down}} = \begin{pmatrix} -1 & 0 & 0 & 1 \\ 0 & -1 & 1 & 0 \end{pmatrix}
$$

每个神经元把自己的那一列乘上自己的激活。没亮的激活是 0，乘出来什么都没有；亮得越强，写得越多。

| 神经元 | 激活 × 对应的列 | 写入 |
| --- | --- | --- |
| 1 | $0.421 \times (-1,\ 0)$ | $(-0.421,\ 0)$ |
| 2 | $0 \times (0,\ -1)$ | $(0,\ 0)$ |
| 3 | $0.657 \times (0,\ 1)$ | $(0,\ 0.657)$ |
| 4 | $0 \times (1,\ 0)$ | $(0,\ 0)$ |

四笔加起来，就是 MLP 的输出：

$$
\operatorname{MLP}(x') = (-0.421,\ 0.657)
$$

向量那一讲说矩阵乘向量是「每一行做点积」。按行核对一遍，第 1 行 $(-1,\ 0,\ 0,\ 1)$ 和 $a$ 做点积：$(-1) \times 0.421 + 0 + 0 + 1 \times 0 = -0.421$；第 2 行 $(0,\ -1,\ 1,\ 0)$：$0 + (-1) \times 0 + 1 \times 0.657 + 0 = 0.657$。结果一样。按行还是按列，只是把同一批乘积换个顺序加起来。

最后和注意力一样做残差连接，**加**到原来的向量上，而不是替换它：

$$
\begin{aligned}
x'' &= x' + \operatorname{MLP}(x') \\
&= (0.736 - 0.421,\ \ 1.657 + 0.657) \\
&= (0.315,\ 2.314)
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 326" role="img" aria-label="神经元 1 把向量往左推，神经元 3 把向量往上推">
<line x1="150.0" y1="300.0" x2="319.2" y2="300.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M328.0 300.0 L318.0 304.5 L318.0 295.5 z" style="fill:var(--line)"/><line x1="150.0" y1="300.0" x2="150.0" y2="28.2" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M150.0 19.4 L154.5 29.4 L145.5 29.4 z" style="fill:var(--line)"/><text x="328.0" y="322.0" font-size="16" text-anchor="end" style="fill:var(--muted)">像手机</text><text x="158.0" y="21.4" font-size="16" text-anchor="start" style="fill:var(--muted)">像粮食</text><line x1="150.0" y1="300.0" x2="197.8" y2="252.2" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M204.0 246.0 L200.1 256.3 L193.7 249.9 z" style="fill:var(--muted)"/><text x="214.0" y="258.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">x</tspan><tspan>　45°</tspan></text><line x1="150.0" y1="300.0" x2="225.9" y2="129.1" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M229.5 121.0 L229.5 132.0 L221.3 128.4 z" style="fill:var(--warn)"/><text x="241.5" y="135.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">x′</tspan><tspan> (0.736, 1.657)　66°</tspan></text><line x1="229.5" y1="121.0" x2="192.8" y2="121.0" style="stroke:var(--ok);stroke-width:2.5;fill:none"/><path d="M184.0 121.0 L194.1 116.6 L194.1 125.5 z" style="fill:var(--ok)"/><line x1="184.0" y1="121.0" x2="184.0" y2="58.9" style="stroke:var(--ok);stroke-width:2.5;fill:none"/><path d="M184.0 50.1 L188.5 60.1 L179.5 60.1 z" style="fill:var(--ok)"/><text x="194.0" y="112.0" font-size="16" text-anchor="start" style="fill:var(--ok)">← 神经元 1</text><text x="194.0" y="87.0" font-size="16" text-anchor="start" style="fill:var(--ok)">↑ 神经元 3</text><line x1="150.0" y1="300.0" x2="182.8" y2="58.8" style="stroke:var(--ok);stroke-width:3.5;fill:none"/><path d="M184.0 50.1 L187.1 60.6 L178.2 59.4 z" style="fill:var(--ok)"/><text x="196.0" y="54.1" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)"><tspan font-style="italic">x″</tspan><tspan> (0.315, 2.314)　82°</tspan></text>
</svg>
<figcaption>图 6　从橙色的 <i>x′</i> 尖端出发：神经元 1 往左推（压低「像手机」），神经元 3 往上推（抬高「像粮食」），走到绿色的 <i>x″</i>。</figcaption>
</figure>

看和横轴的夹角：查表之后是 45°，注意力把它转到 66°，MLP 再转到 82°。注意力搬来线索，MLP 根据线索下结论：这就是粮食。

## 第七步：没经过注意力的「小米」，走同一个 MLP

把 $x = (0.5,\ 0.5)$ 直接送进同一个 MLP，一个数都不改：

| 神经元 | 点积 | $z$：加上 $b$ | $a$：过 ReLU |
| --- | --- | --- | --- |
| 1 | $-0.5 + 0.5 = 0$ | $0 - 0.5 = -0.5$ | $0$ |
| 2 | $0.5 - 0.5 = 0$ | $0 - 0.5 = -0.5$ | $0$ |
| 3 | $0 + 0.5 = 0.5$ | $0.5 - 1 = -0.5$ | $0$ |
| 4 | $0.5 + 0 = 0.5$ | $0.5 - 1 = -0.5$ | $0$ |

四个都不亮，MLP 的输出是 $(0,\ 0)$，加回去还是 $(0.5,\ 0.5)$，一点没变。

<figure class="fig">
<svg viewBox="0 0 480 312" role="img" aria-label="四条分界线把平面切成很多块，每块里亮着的神经元不同">
<polygon points="40.0,223.0 40.0,40.0 223.0,40.0" style="fill:var(--accent);opacity:0.16"/><polygon points="101.0,284.0 235.2,284.0 235.2,149.8" style="fill:var(--accent);opacity:0.16"/><polygon points="40.0,162.0 40.0,40.0 235.2,40.0 235.2,162.0" style="fill:var(--accent);opacity:0.16"/><polygon points="162.0,284.0 235.2,284.0 235.2,40.0 162.0,40.0" style="fill:var(--accent);opacity:0.16"/><line x1="40.0" y1="284.0" x2="242.4" y2="284.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M251.2 284.0 L241.2 288.5 L241.2 279.5 z" style="fill:var(--line)"/><line x1="40.0" y1="284.0" x2="40.0" y2="32.8" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M40.0 24.0 L44.5 34.0 L35.5 34.0 z" style="fill:var(--line)"/><text x="251.2" y="306.0" font-size="16" text-anchor="end" style="fill:var(--muted)">像手机</text><text x="48.0" y="26.0" font-size="16" text-anchor="start" style="fill:var(--muted)">像粮食</text><line x1="40.0" y1="223.0" x2="223.0" y2="40.0" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><line x1="101.0" y1="284.0" x2="235.2" y2="149.8" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><line x1="40.0" y1="162.0" x2="235.2" y2="162.0" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><line x1="162.0" y1="284.0" x2="162.0" y2="40.0" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="54.6" y="94.9" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">1、3</text><text x="47.3" y="193.7" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">1</text><text x="123.0" y="154.7" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">3</text><text x="182.7" y="247.4" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">2、4</text><text x="127.8" y="276.7" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">2</text><text x="168.1" y="190.1" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">4</text><text x="177.9" y="129.1" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">3、4</text><circle cx="101.0" cy="223.0" r="6" style="fill:var(--muted)"/><text x="91.0" y="243.0" font-size="16" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><circle cx="129.8" cy="81.8" r="6" style="fill:var(--warn)"/><text x="119.8" y="84.8" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">x′</tspan></text><text x="282.0" y="48.0" font-size="16" text-anchor="start" style="fill:var(--fg)">数字 = 亮着的神经元</text><text x="282.0" y="80.0" font-size="16" text-anchor="start" style="fill:var(--accent)">1　是粮食、不是手机？</text><text x="282.0" y="107.0" font-size="16" text-anchor="start" style="fill:var(--accent)">2　是手机、不是粮食？</text><text x="282.0" y="134.0" font-size="16" text-anchor="start" style="fill:var(--accent)">3　粮食的意思够足？</text><text x="282.0" y="161.0" font-size="16" text-anchor="start" style="fill:var(--accent)">4　手机的意思够足？</text><circle cx="288.0" cy="204.0" r="6" style="fill:var(--warn)"/><text x="302.0" y="210.0" font-size="16" text-anchor="start" style="fill:var(--warn)"><tspan font-style="italic">x′</tspan><tspan>：1 和 3 亮</tspan></text><circle cx="288.0" cy="232.0" r="6" style="fill:var(--muted)"/><text x="302.0" y="238.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">x</tspan><tspan>：一个都不亮</tspan></text>
</svg>
<figcaption>图 7　每个神经元用一条线把平面切成两半，颜色越深，亮着的神经元越多（右上角最深的一块是 1、3、4 三个都亮）。<i>x</i> 落在中间那块空白里，没有一个神经元亮。</figcaption>
</figure>

同一个词、同一个 MLP，区别只在于有没有先读过上下文。这就是「满足条件才输出」。注意力排在 MLP 前面，好处也在这里：线索先到，MLP 才有条件可查。

<details class="pause"><summary>停一下：把「数码」的 (1, 0) 送进这个 MLP，哪个神经元亮？输出是多少？</summary>

四个点积依次是 $-1$、$1$、$0$、$1$。加上偏置，$z$ 依次是 $-1.5$、$0.5$、$-1$、$0$。过 ReLU，只有神经元 2 亮，激活是 $0.5$（神经元 4 正好是 0，也算不亮）。

神经元 2 的那一列是 $(0,\ -1)$，写进去 $0.5 \times (0,\ -1) = (0,\ -0.5)$。加回去：

$$
(1,\ 0) + (0,\ -0.5) = (1,\ -0.5)
$$

「像粮食」从 0 变成负数，离粮食更远了。在图 7 里，$(1,\ 0)$ 落在标着 2 的那一块的右下角。

</details>

## 第八步：把 ReLU 去掉会怎样

ReLU 看起来只是把负数抹掉，好像可有可无。去掉它试试。先不管偏置，MLP 就只剩两次矩阵乘法 $W_{\text{down}}(W_{\text{up}}\,x')$。

$W_{\text{up}}\,x'$ 就是第五步的四个点积 $(0.921,\ -0.921,\ 1.657,\ 0.736)$。再乘 $W_{\text{down}}$ 的两行。第 1 行 $(-1,\ 0,\ 0,\ 1)$ 是第 4 个减第 1 个，第 2 行 $(0,\ -1,\ 1,\ 0)$ 是第 3 个减第 2 个：

$$
\begin{aligned}
0.736 - 0.921 &= -0.185 \\
1.657 - (-0.921) &= 2.578
\end{aligned}
$$

现在换一个顺序：先把两个矩阵乘在一起，再乘向量。矩阵乘矩阵，是左边的每一行和右边的每一列做点积。左边 $W_{\text{down}}$ 有 2 行，右边 $W_{\text{up}}$ 有 2 列，$(2 \times 4)(4 \times 2)$ 得到一个 $2 \times 2$ 的矩阵，一共四个数：

| 位置 | $W_{\text{down}}$ 的行 | $W_{\text{up}}$ 的列 | 点积 |
| --- | --- | --- | --- |
| 第 1 行第 1 列 | $(-1,\ 0,\ 0,\ 1)$ | $(-1,\ 1,\ 0,\ 1)$ | $1 + 0 + 0 + 1 = 2$ |
| 第 1 行第 2 列 | $(-1,\ 0,\ 0,\ 1)$ | $(1,\ -1,\ 1,\ 0)$ | $-1 + 0 + 0 + 0 = -1$ |
| 第 2 行第 1 列 | $(0,\ -1,\ 1,\ 0)$ | $(-1,\ 1,\ 0,\ 1)$ | $0 - 1 + 0 + 0 = -1$ |
| 第 2 行第 2 列 | $(0,\ -1,\ 1,\ 0)$ | $(1,\ -1,\ 1,\ 0)$ | $0 + 1 + 1 + 0 = 2$ |

四个数按位置排好，就是合成之后的矩阵：

$$
W_{\text{down}}\,W_{\text{up}} = \begin{pmatrix} 2 & -1 \\ -1 & 2 \end{pmatrix}
$$

拿它直接乘 $x'$，两行分别是：

$$
\begin{aligned}
2 \times 0.736 - 1.657 &= -0.185 \\
-0.736 + 2 \times 1.657 &= 2.578
\end{aligned}
$$

和刚才一模一样。也就是说，没有激活函数，两个矩阵的 16 个数，和一个只有 4 个数的矩阵没有区别，升到 4 维再降回来是白忙一场。

加上偏置也救不了它。括号里多出来的 $b = (-0.5,\ -0.5,\ -1,\ -1)$ 同样要乘 $W_{\text{down}}$：第 1 行得 $0.5 - 1 = -0.5$，第 2 行也得 $0.5 - 1 = -0.5$，是一个固定的 $(-0.5,\ -0.5)$。整个 MLP 仍然是「一个矩阵乘向量，再加一个固定向量」，也就是一个线性层。

一个线性层做不出与门。线性层输出的每一个数都是 $g(x) = w_1 x_1 + w_2 x_2 + b$ 的样子，也就是一个不带 ReLU 的神经元。看第四步那张表，假设想让 $g$ 给出最后一列的四个答案。先把四种输入代进去：

| 输入 $(x_1,\ x_2)$ | $g = w_1 x_1 + w_2 x_2 + b$ | 表里要的答案 |
| --- | --- | --- |
| $(0,\ 0)$ | $b$ | $0$ |
| $(1,\ 1)$ | $w_1 + w_2 + b$ | $0$ |
| $(0,\ 1)$ | $w_2 + b$ | $0.5$ |
| $(1,\ 0)$ | $w_1 + b$ | $0$ |

前两行的 $g$ 加起来，后两行的 $g$ 也加起来：

$$
\begin{aligned}
g(0,0) + g(1,1) &= b + (w_1 + w_2 + b) \\
&= w_1 + w_2 + 2b
\end{aligned}
$$

$$
\begin{aligned}
g(0,1) + g(1,0) &= (w_2 + b) + (w_1 + b) \\
&= w_1 + w_2 + 2b
\end{aligned}
$$

右边完全相同，所以不管 $w$、$b$ 取什么数，这两个和一定相等。可表里要的答案，前两行加起来是 $0 + 0 = 0$，后两行加起来是 $0.5 + 0 = 0.5$，不相等。所以做不到。

加上 ReLU 就做到了，靠的是它在 0 处的那一折：

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="输入从 x 慢慢走到 x′，有 ReLU 时输出先平后升，没有时是一条直线">
<line x1="70.0" y1="142.0" x2="427.2" y2="142.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M436.0 142.0 L426.0 146.5 L426.0 137.5 z" style="fill:var(--line)"/><line x1="70.0" y1="254.0" x2="70.0" y2="28.8" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M70.0 20.0 L74.5 30.0 L65.5 30.0 z" style="fill:var(--line)"/><polyline points="70.0,242.0 410.0,57.8" style="stroke:var(--muted);stroke-width:2.2;stroke-dasharray:6 5;fill:none"/><polyline points="70.0,142.0 254.6,142.0 410.0,57.8" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="70.0" cy="142.0" r="6" style="fill:var(--muted)"/><circle cx="410.0" cy="57.8" r="6" style="fill:var(--warn)"/><text x="398.0" y="49.8" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">x′</tspan><tspan>：0.421</tspan></text><text x="58.0" y="148.0" font-size="16" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><text x="84.0" y="130.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">有 ReLU：先平后升</text><text x="146.0" y="220.0" font-size="16" text-anchor="start" style="fill:var(--muted)">没有 ReLU：一条直线</text><text x="62.0" y="248.0" font-size="16" text-anchor="end" style="fill:var(--muted)">−0.5</text><text x="78.0" y="30.0" font-size="16" text-anchor="start" style="fill:var(--muted)">神经元 1 的输出</text>
</svg>
<figcaption>图 8　让输入从 <i>x</i> 沿直线慢慢走到 <i>x′</i>（横轴），看神经元 1 输出多少。蓝线在走到 54% 时才开始升，这个折角就是「满足条件才输出」；灰色虚线没有折角，后半段和蓝线重合。</figcaption>
</figure>

<details class="pause"><summary>停一下：把 ReLU 换成「每个数都乘 2」，两个矩阵还会合成一个吗？</summary>

会。先乘 $W_{\text{up}}$，再每个数乘 2，再乘 $W_{\text{down}}$，等于直接乘 $\begin{pmatrix} 2 & -1 \\ -1 & 2 \end{pmatrix}$ 的 2 倍，也就是 $\begin{pmatrix} 4 & -2 \\ -2 & 4 \end{pmatrix}$，还是一个矩阵。

「乘 2」的图像是一条直线，没有折。激活函数必须是弯的或者折的，这种函数叫**非线性**函数。

</details>

## 第九步：SiLU：把折角磨圆

ReLU 有一个毛病：只要 $z$ 是负的，不管是 −0.1 还是 −5，输出都是 0。训练靠的是「把数微调一点，看结果变不变」（注意力那一讲讲 softmax 时说过）。只要 $z$ 还是负的，怎么微调结果都是 0，训练就不知道该往哪边调。

现在的模型多用 **SiLU**，它让开关变得平滑。先认识一个小工具 $\sigma(z)$（读作 sigmoid）：

$$
\sigma(z) = \frac{1}{1 + e^{-z}}
$$

它把任何数变成 0 到 1 之间的一个比例，可以当作「放行多少」。$z = 0$ 时，$e^{0} = 1$，$\sigma = 1/2$，放行一半；$z$ 越大越接近 1，越小越接近 0。SiLU 就是拿 $z$ 自己乘上这个放行比例：

$$
\operatorname{SiLU}(z) = z \times \sigma(z) = \frac{z}{1 + e^{-z}}
$$

代几个数进去（3.684 和 −3.684 下一步会用到）。每一行先算 $e^{-z}$，加上 1，再取倒数（1 除以它），得到放行比例；最后乘 $z$。比如第一行：$1 / (1 + 0.0251) = 0.9755$，$3.684 \times 0.9755 \approx 3.594$。

| $z$ | $e^{-z}$ | 放行比例 $\sigma(z)$ | $\operatorname{SiLU}(z)$ | 对比 $\operatorname{ReLU}(z)$ |
| --- | --- | --- | --- | --- |
| $3.684$ | $0.0251$ | $0.9755$ | $3.594$ | $3.684$ |
| $0.421$ | $0.6564$ | $0.6037$ | $0.2542$ | $0.421$ |
| $0$ | $1$ | $0.5$ | $0$ | $0$ |
| $-0.5$ | $1.6487$ | $0.3775$ | $-0.1888$ | $0$ |
| $-3.684$ | $39.8$ | $0.0245$ | $-0.0903$ | $0$ |

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="SiLU 和 ReLU 两条曲线">
<line x1="11.2" y1="196.0" x2="460.0" y2="196.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M468.8 196.0 L458.8 200.5 L458.8 191.5 z" style="fill:var(--line)"/><line x1="240.0" y1="226.0" x2="240.0" y2="20.8" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M240.0 12.0 L244.5 22.0 L235.5 22.0 z" style="fill:var(--line)"/><text x="468.8" y="218.0" font-size="16" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">z</tspan></text><polyline points="20.0,196.0 240.0,196.0 438.0,16.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 5;fill:none"/><polyline points="20.0,197.3 23.5,197.4 27.0,197.5 30.4,197.6 33.9,197.7 37.4,197.8 40.9,197.9 44.4,198.1 47.9,198.2 51.4,198.3 54.8,198.5 58.3,198.6 61.8,198.8 65.3,198.9 68.8,199.1 72.2,199.3 75.7,199.5 79.2,199.7 82.7,199.9 86.2,200.1 89.7,200.3 93.2,200.6 96.6,200.8 100.1,201.1 103.6,201.3 107.1,201.6 110.6,201.9 114.1,202.2 117.5,202.5 121.0,202.8 124.5,203.1 128.0,203.4 131.5,203.7 134.9,204.0 138.4,204.4 141.9,204.7 145.4,205.0 148.9,205.3 152.4,205.6 155.8,205.8 159.3,206.1 162.8,206.4 166.3,206.6 169.8,206.8 173.3,206.9 176.8,207.0 180.2,207.1 183.7,207.1 187.2,207.1 190.7,207.0 194.2,206.9 197.6,206.6 201.1,206.3 204.6,205.9 208.1,205.5 211.6,204.9 215.1,204.2 218.6,203.4 222.0,202.5 225.5,201.5 229.0,200.4 232.5,199.1 236.0,197.7 239.4,196.2 242.9,194.6 246.4,192.9 249.9,191.0 253.4,189.0 256.9,186.9 260.4,184.6 263.8,182.3 267.3,179.8 270.8,177.3 274.3,174.6 277.8,171.9 281.2,169.1 284.7,166.1 288.2,163.1 291.7,160.1 295.2,157.0 298.7,153.8 302.1,150.6 305.6,147.3 309.1,144.0 312.6,140.6 316.1,137.3 319.6,133.9 323.1,130.4 326.5,127.0 330.0,123.5 333.5,120.1 337.0,116.6 340.5,113.1 343.9,109.6 347.4,106.2 350.9,102.7 354.4,99.2 357.9,95.7 361.4,92.2 364.9,88.8 368.3,85.3 371.8,81.9 375.3,78.4 378.8,75.0 382.3,71.6 385.8,68.2 389.2,64.8 392.7,61.4 396.2,58.0 399.7,54.6 403.2,51.2 406.6,47.9 410.1,44.5 413.6,41.2 417.1,37.8 420.6,34.5 424.1,31.2 427.5,27.9 431.0,24.6 434.5,21.3 438.0,18.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="402.1" cy="52.3" r="5.5" style="fill:var(--warn)"/><text x="414.1" y="66.3" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">3.594</text><circle cx="240.0" cy="196.0" r="5.5" style="fill:var(--warn)"/><text x="250.0" y="218.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">0</text><circle cx="77.9" cy="199.6" r="5.5" style="fill:var(--warn)"/><text x="77.9" y="227.6" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">−0.0903</text><text x="341.2" y="52.0" font-size="16" text-anchor="end" style="fill:var(--fg)">ReLU</text><text x="182.8" y="226.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">SiLU</text>
</svg>
<figcaption>图 9　蓝色是 SiLU，虚线是 ReLU。离 0 远的地方两条线几乎重合，0 附近 SiLU 的折角被磨圆，负数一侧留了一点点。橙点是表里 <i>z</i> = 3.684、0、−3.684 三行。</figcaption>
</figure>

看第一行和最后一行：$z$ 正得多，SiLU 几乎把它原样放行；$z$ 负得多，几乎全关上。中间那几行是半开半关。所以 SiLU 仍然是一个开关，只是不再一刀切，$z$ 在 0 附近变一点，输出也会跟着变一点。

还有一个常见的激活函数 GELU，BERT 和 GPT-2 用的就是它，形状和 SiLU 很接近，实验 01 里可以对照着看。

## 第十步：SwiGLU：开关归开关，内容归内容

到现在为止，一个神经元的 $z$ 身兼两职：既决定亮不亮，又决定亮了之后送出多少。**SwiGLU** 把这两件事拆开，各用一个矩阵：

- **门** $g = W_{\text{gate}}\,x$：决定放不放行，过一遍 SiLU。
- **内容** $u = W_{\text{up}}\,x$：放行的话，送出去多少，不过激活函数。

两边逐个相乘，得到激活，再降维：

$$
\begin{aligned}
a &= \operatorname{SiLU}(W_{\text{gate}}\,x) \odot (W_{\text{up}}\,x) \\
\operatorname{MLP}(x) &= W_{\text{down}}\,a
\end{aligned}
$$

$\odot$ 表示对应位置的数相乘：第 1 个乘第 1 个，第 2 个乘第 2 个，乘完不加起来。$W_{\text{gate}}$ 的一行、$W_{\text{up}}$ 的一行、$W_{\text{down}}$ 的一列合起来还是一个神经元，下面叫它「一路」。Llama 和 Qwen 用的就是这个式子，而且不带偏置 $b$。

拿 $x'$ 走一遍。换了结构，矩阵里的数会重新训练，所以这里重新选一组（仍是示意），只有 $W_{\text{down}}$ 保持不变：

$$
W_{\text{gate}} = \begin{pmatrix} -4 & 4 \\ 4 & -4 \\ -4 & 4 \\ 4 & -4 \end{pmatrix}
$$

$$
W_{\text{up}} = \begin{pmatrix} -0.1 & 0.1 \\ 0.1 & -0.1 \\ 0 & 0.1 \\ 0.1 & 0 \end{pmatrix}
$$

**先算门。** 第 1、3 路问的都是「像粮食比像手机多吗」，第 2、4 路反过来问：

$$
\begin{aligned}
g_1 = g_3 &= -4 \times 0.736 + 4 \times 1.657 \\
&= -2.944 + 6.628 = 3.684 \\
g_2 = g_4 &= 4 \times 0.736 - 4 \times 1.657 \\
&= 2.944 - 6.628 = -3.684
\end{aligned}
$$

它们的 SiLU 第九步的表里已经算过：$3.594$ 和 $-0.0903$。

权重取 4 而不是 1，是为了让开关干脆。取 1 的话门是 ±0.921，放行比例是 71.5% 和 28.5%，开的没全开，关的也没关严；取 4，放行比例是 97.5% 和 2.5%。

**再算内容。** 四行分别和 $x'$ 做点积，就是第五步那四个点积的 0.1 倍：

$$
u = (0.0921, -0.0921, 0.1657, 0.0736)
$$

**逐个相乘：**

| 路 | 门 $\operatorname{SiLU}(g)$ | 内容 $u$ | 激活 $a$ = 门 × 内容 |
| --- | --- | --- | --- |
| 1 | $3.594$ | $0.0921$ | $0.3310$ |
| 2 | $-0.0903$ | $-0.0921$ | $0.0083$ |
| 3 | $3.594$ | $0.1657$ | $0.5955$ |
| 4 | $-0.0903$ | $0.0736$ | $-0.0066$ |

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="SwiGLU 的四路：门乘内容得到激活">
<text x="40.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>SiLU(</tspan><tspan font-style="italic">g</tspan><tspan>)　门</tspan></text><text x="196.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">u</tspan><tspan>　内容</tspan></text><text x="352.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)"><tspan font-style="italic">a</tspan><tspan> = 门 × 内容</tspan></text><text x="14.0" y="64.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">1</text><rect x="40.0" y="44.0" width="60.0" height="28.0" rx="4" style="fill:var(--fg);opacity:0.75"/><text x="106.0" y="64.0" font-size="16" text-anchor="start" style="fill:var(--fg)">3.594</text><text x="168.0" y="64.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="196.0" y="44.0" width="33.3" height="28.0" rx="4" style="fill:var(--warn);opacity:1"/><text x="235.3" y="64.0" font-size="16" text-anchor="start" style="fill:var(--warn)">0.0921</text><text x="334.0" y="64.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><rect x="352.0" y="44.0" width="33.3" height="28.0" rx="4" style="fill:var(--accent);opacity:1"/><text x="391.3" y="64.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0.3310</text><text x="14.0" y="110.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--muted)">2</text><rect x="40.0" y="90.0" width="1.0" height="28.0" rx="4" style="fill:var(--fg);opacity:0.75"/><text x="46.0" y="110.0" font-size="16" text-anchor="start" style="fill:var(--fg)">−0.09</text><text x="168.0" y="110.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="196.0" y="90.0" width="33.3" height="28.0" rx="4" style="fill:var(--warn);opacity:0.45"/><text x="235.3" y="110.0" font-size="16" text-anchor="start" style="fill:var(--warn)">−0.0921</text><text x="334.0" y="110.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><rect x="352.0" y="90.0" width="1.0" height="28.0" rx="4" style="fill:var(--accent);opacity:1"/><text x="358.8" y="110.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0.0083</text><text x="14.0" y="156.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">3</text><rect x="40.0" y="136.0" width="60.0" height="28.0" rx="4" style="fill:var(--fg);opacity:0.75"/><text x="106.0" y="156.0" font-size="16" text-anchor="start" style="fill:var(--fg)">3.594</text><text x="168.0" y="156.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="196.0" y="136.0" width="60.0" height="28.0" rx="4" style="fill:var(--warn);opacity:1"/><text x="262.0" y="156.0" font-size="16" text-anchor="start" style="fill:var(--warn)">0.1657</text><text x="334.0" y="156.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><rect x="352.0" y="136.0" width="60.0" height="28.0" rx="4" style="fill:var(--accent);opacity:1"/><text x="418.0" y="156.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0.5955</text><text x="14.0" y="202.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--muted)">4</text><rect x="40.0" y="182.0" width="1.0" height="28.0" rx="4" style="fill:var(--fg);opacity:0.75"/><text x="46.0" y="202.0" font-size="16" text-anchor="start" style="fill:var(--fg)">−0.09</text><text x="168.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="196.0" y="182.0" width="26.7" height="28.0" rx="4" style="fill:var(--warn);opacity:1"/><text x="228.7" y="202.0" font-size="16" text-anchor="start" style="fill:var(--warn)">0.0736</text><text x="334.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><rect x="352.0" y="182.0" width="1.0" height="28.0" rx="4" style="fill:var(--accent);opacity:0.45"/><text x="358.7" y="202.0" font-size="16" text-anchor="start" style="fill:var(--accent)">−0.0066</text>
</svg>
<figcaption>图 10　<i>x′</i> 走 SwiGLU 的四路，每一列各自按最大值画长短，浅色是负数。1、3 两路的门开着，内容送了出去；2、4 两路的门几乎关死，内容再多也只剩一点点。</figcaption>
</figure>

门的值是 3.594，比 1 大，所以它不只管放不放，还管放大多少倍。例子里把内容取得小（乘 0.1），就是考虑到门会把它放大，这样写进向量的量才和 ReLU 版差不多。另外第 4 路的激活是负的：内容和门都可以是负数，乘出来就有正有负，负的激活会把那一列**反过来**写进向量。

**最后降维，加回去。** $W_{\text{down}}$ 的第 1 行是 $(-1,\ 0,\ 0,\ 1)$，第 2 行是 $(0,\ -1,\ 1,\ 0)$：

$$
\begin{aligned}
-a_1 + a_4 &= -0.3310 - 0.0066 \\
&= -0.3376 \\
-a_2 + a_3 &= -0.0083 + 0.5955 \\
&= 0.5872
\end{aligned}
$$

$$
\begin{aligned}
x'' &= (0.736 - 0.3376,\, 1.657 + 0.5872) \\
&\approx (0.398,\ 2.244)
\end{aligned}
$$

ReLU 版的结果是 $(0.315,\ 2.314)$，两个版本做了同一件事：压低「像手机」，抬高「像粮食」。

再把没经过注意力的 $x = (0.5,\ 0.5)$ 送进来。每一路的门都是 $-4 \times 0.5 + 4 \times 0.5 = 0$ 或 $4 \times 0.5 - 4 \times 0.5 = 0$，$\operatorname{SiLU}(0) = 0$（放行比例是一半，但 0 的一半还是 0）。四路激活全是 0，$x$ 原样出来。没有偏置，靠门也能做到「满足条件才输出」。

**SwiGLU 比 ReLU 好多少？** Shazeer 2020 年做过对照。SwiGLU 有三个矩阵，旧写法只有两个，为了公平，他把中间的神经元从 3072 路减到 2048 路，让参数一样多。他的模型里每个向量是 768 个数，两边都算一下：$2 \times 768 \times 3072 = 4{,}718{,}592$，$3 \times 768 \times 2048 = 4{,}718{,}592$。训练 524,288 步之后，在没见过的文本上量误差（对数困惑度，越低越好）：ReLU 是 1.677，只把 ReLU 换成 SiLU（论文里叫 Swish）、不带门是 1.683，SwiGLU 是 1.636，比 ReLU 低 0.041。从这组数看，带来提升的是「门」，不是把折角磨圆。至于门为什么有用，论文坦白说没有解释。

## 第十一步：参数花在哪

把小例子里的数数一遍。ReLU 版：$W_{\text{up}}$ 有 $4 \times 2 = 8$ 个，$b$ 有 4 个，$W_{\text{down}}$ 有 $2 \times 4 = 8$ 个，一共 20 个。SwiGLU 版：三个矩阵，每个 8 个，一共 24 个。

推广到一般情况。设向量有 $d$ 个数，中间有 $d_{ff}$ 路神经元（ff 就是 feed-forward），每个矩阵就有 $d \times d_{ff}$ 个数。矩阵有 $m$ 个（ReLU 版 2 个，SwiGLU 3 个），忽略偏置：

$$
N_{\text{MLP}} = m \times d \times d_{ff}
$$

代入 Qwen3-0.6B 的公开配置：$d = 1024$，$d_{ff} = 3072$，$m = 3$。

$$
\begin{aligned}
1024 \times 3072 &= 3{,}145{,}728 \\
3 \times 3{,}145{,}728 &= 9{,}437{,}184
\end{aligned}
$$

每层 MLP 约 944 万个参数。

同一层的注意力有四个矩阵：$W_Q$、$W_K$、$W_V$，和把各个头的结果混合起来的 $W_O$（见上一讲）。16 个查询头，每个头 128 个数，合起来是 $16 \times 128 = 2048$；键和值只有 8 个头，合起来是 $8 \times 128 = 1024$：

$$
\begin{aligned}
W_Q,\ W_O &: \quad 1024 \times 2048 = 2{,}097{,}152 \\
W_K,\ W_V &: \quad 1024 \times 1024 = 1{,}048{,}576
\end{aligned}
$$

$$
\begin{aligned}
N_{\text{注意力}} &= 2 \times 2{,}097{,}152 \\
&\quad + 2 \times 1{,}048{,}576 \\
&= 6{,}291{,}456
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="Qwen3-0.6B 一层里注意力四个矩阵和 MLP 三个矩阵的参数量">
<text x="20.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">注意力 6,291,456</text><rect x="20.0" y="34.0" width="95.8" height="44.0" rx="3" style="fill:var(--warn)"/><text x="67.9" y="62.0" font-size="16" text-anchor="middle" style="fill:var(--bg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="11.5">Q</tspan></text><rect x="117.8" y="34.0" width="46.9" height="44.0" rx="3" style="fill:var(--warn)"/><text x="141.2" y="62.0" font-size="16" text-anchor="middle" style="fill:var(--bg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="11.5">K</tspan></text><rect x="166.7" y="34.0" width="46.9" height="44.0" rx="3" style="fill:var(--warn)"/><text x="190.1" y="62.0" font-size="16" text-anchor="middle" style="fill:var(--bg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="11.5">V</tspan></text><rect x="215.6" y="34.0" width="95.8" height="44.0" rx="3" style="fill:var(--warn)"/><text x="263.4" y="62.0" font-size="16" text-anchor="middle" style="fill:var(--bg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="11.5">O</tspan></text><text x="20.0" y="108.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">MLP 9,437,184</text><rect x="20.0" y="118.0" width="144.7" height="44.0" rx="3" style="fill:var(--accent)"/><text x="92.3" y="146.0" font-size="16" text-anchor="middle" style="fill:var(--bg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="11.5">gate</tspan></text><rect x="166.7" y="118.0" width="144.7" height="44.0" rx="3" style="fill:var(--accent)"/><text x="239.0" y="146.0" font-size="16" text-anchor="middle" style="fill:var(--bg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="11.5">up</tspan></text><rect x="313.3" y="118.0" width="144.7" height="44.0" rx="3" style="fill:var(--accent)"/><text x="385.7" y="146.0" font-size="16" text-anchor="middle" style="fill:var(--bg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="11.5">down</tspan></text>
</svg>
<figcaption>图 11　Qwen3-0.6B 一层的参数，长度按个数画。MLP 三个矩阵占这一层的 60%。</figcaption>
</figure>

一层合计 $6{,}291{,}456 + 9{,}437{,}184 = 15{,}728{,}640$，MLP 占 60%。再加上 28 层和词表：

$$
\begin{aligned}
28 \times 15{,}728{,}640 &= 440{,}401{,}920 \\
\text{词表：}\ 151{,}936 \times 1024 &= 155{,}582{,}464 \\
\text{合计} &= 595{,}984{,}384
\end{aligned}
$$

约 6 亿，和官方写的 0.6B 对上了。没算进去的只有各处归一化用的 $65{,}536$ 个数。放到整个模型里看，MLP 占 44%，注意力占 30%，词表占 26%。

换几个模型，MLP 都是一层里的大头：

| 模型 | $d$ | $d_{ff}$ | $m$ | 每层注意力 | 每层 MLP | MLP 占一层 |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3-0.6B | 1024 | 3072 | 3 | 629 万 | 944 万 | 60% |
| Llama-3-8B | 4096 | 14336 | 3 | 4,194 万 | 1.76 亿 | 81% |
| Llama-3-70B | 8192 | 28672 | 3 | 1.51 亿 | 7.05 亿 | 82% |
| GPT-3 175B | 12288 | 49152 | 2 | 6.04 亿 | 12.08 亿 | 67% |

占比为什么从 60% 到 82% 差这么多？每个矩阵都有一边是 $d$，所以把个数都除以 $d \times d$，就能放在一起比。注意力一栏依次是 $W_Q$、$W_O$、$W_K$、$W_V$：

| 模型 | 注意力四个矩阵 | MLP：$m \times d_{ff} / d$ | MLP 占一层 |
| --- | --- | --- | --- |
| Qwen3-0.6B | $2 + 2 + 1 + 1 = 6$ | $3 \times 3 = 9$ | $9 / (6 + 9) = 60\%$ |
| Llama-3-8B | $1 + 1 + 0.25 + 0.25 = 2.5$ | $3 \times 3.5 = 10.5$ | $10.5 / (2.5 + 10.5) = 81\%$ |
| Llama-3-70B | $1 + 1 + 0.125 + 0.125 = 2.25$ | $3 \times 3.5 = 10.5$ | $10.5 / (2.25 + 10.5) = 82\%$ |
| GPT-3 175B | $1 + 1 + 1 + 1 = 4$ | $2 \times 4 = 8$ | $8 / (4 + 8) = 67\%$ |

- GPT-3 的每个查询头都有自己的键和值，四个矩阵一样大。
- Llama-3 用上一讲的 GQA，让 4 个（8B）或 8 个（70B）查询头共用一组键和值，$W_K$、$W_V$ 缩到四分之一或八分之一。注意力省下来，MLP 的占比就高了。
- Qwen3-0.6B 也用 GQA，占比却最低。它的 16 个头合起来是 2048 个数，是 $d$ 的 2 倍，注意力的四个矩阵都跟着大一倍；$d_{ff}$ 又只有 $d$ 的 3 倍，MLP 比 Llama-3 小一些。

<details class="pause"><summary>停一下：Llama-3-8B 的 <i>d</i> = 4096，<i>d</i><sub>ff</sub> = 14336，用 SwiGLU。它一层的 MLP 有多少参数？</summary>

一个矩阵是 $4096 \times 14336 = 58{,}720{,}256$ 个数，SwiGLU 有三个：

$$
3 \times 58{,}720{,}256 = 176{,}160{,}768
$$

约 1.76 亿。同一层的注意力是 $41{,}943{,}040$，合计 $218{,}103{,}808$，MLP 占 $176{,}160{,}768 / 218{,}103{,}808 = 80.8\%$。

</details>

## 第十二步：真实模型里，谁在分辨两个「小米」

我们的小例子有 4 个神经元，问题是手工写的。Qwen3-0.6B 每层有 3072 个，28 层一共 $3072 \times 28 = 86{,}016$ 个，问题全是训练出来的，没有人给它们起名字。（真实模型还会在送进 MLP 之前先把向量的长短调整一下，这一步叫归一化，LayerNorm 那一讲会讲。）

怎么知道一个神经元在问什么？把两句话分别送进模型：

- A：我在粮油店买了两斤小米
- B：我在数码店买了一部小米

在「小米」这个位置，记下每个神经元的激活 $a$，找出两句话里差得最多的几个。再看它亮起来往向量里写什么：取它在 $W_{\text{down}}$ 里的那一列，和词表里每个词的向量做点积（先按模型最后那次归一化的系数缩放，并且只在一到四个汉字的词里找），分数最高的几个词，就是这一笔最像的意思。激活是负数时写进去的是反方向，就拿反方向去比。

<figure class="fig">
<svg viewBox="0 0 480 314" role="img" aria-label="Qwen3-0.6B 第 9 层里两句话激活差别最大的五个神经元">
<text x="8.0" y="22.0" font-size="16" text-anchor="start" style="fill:var(--warn)">A　我在粮油店买了两斤小米</text><text x="8.0" y="46.0" font-size="16" text-anchor="start" style="fill:var(--accent)">B　我在数码店买了一部小米</text><text x="8.0" y="89.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">#2190</text><rect x="66.0" y="64.0" width="140.0" height="17.0" rx="3" style="fill:var(--warn)"/><text x="212.0" y="78.0" font-size="15" text-anchor="start" style="fill:var(--muted)">6.88</text><rect x="66.0" y="84.0" width="1.0" height="17.0" rx="3" style="fill:var(--accent)"/><text x="73.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.02</text><text x="268.0" y="89.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">面粉、米饭、淀粉</text><text x="8.0" y="139.0" font-size="16" text-anchor="start" style="fill:var(--fg)">#637</text><rect x="66.0" y="114.0" width="8.0" height="17.0" rx="3" style="fill:var(--warn)"/><text x="80.0" y="128.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.39</text><rect x="66.0" y="134.0" width="109.6" height="17.0" rx="3" style="fill:var(--accent);opacity:0.5"/><text x="181.6" y="148.0" font-size="15" text-anchor="start" style="fill:var(--muted)">−5.39</text><text x="268.0" y="139.0" font-size="16" text-anchor="start" style="fill:var(--muted)">叔叔、鹫、佩服</text><text x="8.0" y="189.0" font-size="16" text-anchor="start" style="fill:var(--fg)">#2979</text><rect x="66.0" y="164.0" width="83.2" height="17.0" rx="3" style="fill:var(--warn);opacity:0.5"/><text x="155.2" y="178.0" font-size="15" text-anchor="start" style="fill:var(--muted)">−4.09</text><rect x="66.0" y="184.0" width="2.8" height="17.0" rx="3" style="fill:var(--accent);opacity:0.5"/><text x="74.8" y="198.0" font-size="15" text-anchor="start" style="fill:var(--muted)">−0.14</text><text x="268.0" y="189.0" font-size="16" text-anchor="start" style="fill:var(--muted)">原材料、试剂、货源</text><text x="8.0" y="239.0" font-size="16" text-anchor="start" style="fill:var(--fg)">#360</text><rect x="66.0" y="214.0" width="39.1" height="17.0" rx="3" style="fill:var(--warn)"/><text x="111.1" y="228.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.92</text><rect x="66.0" y="234.0" width="6.4" height="17.0" rx="3" style="fill:var(--accent);opacity:0.5"/><text x="78.4" y="248.0" font-size="15" text-anchor="start" style="fill:var(--muted)">−0.31</text><text x="268.0" y="239.0" font-size="16" text-anchor="start" style="fill:var(--muted)">中国古代、中国传统、祭祀</text><text x="8.0" y="289.0" font-size="16" text-anchor="start" style="fill:var(--fg)">#798</text><rect x="66.0" y="264.0" width="24.9" height="17.0" rx="3" style="fill:var(--warn)"/><text x="96.9" y="278.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.23</text><rect x="66.0" y="284.0" width="15.7" height="17.0" rx="3" style="fill:var(--accent);opacity:0.5"/><text x="87.7" y="298.0" font-size="15" text-anchor="start" style="fill:var(--muted)">−0.77</text><text x="268.0" y="289.0" font-size="16" text-anchor="start" style="fill:var(--muted)">见效、荞、不到位</text>
</svg>
<figcaption>图 12　Qwen3-0.6B 第 9 层，在「小米」这个位置上两句话差得最多的 5 个神经元。条形是激活（浅色为负），右边是它写进去的方向最接近的词。</figcaption>
</figure>

看第一行，2190 号神经元：A 句里激活 6.88，B 句里只有 0.02；它写进去的方向最接近「面粉、米饭、淀粉」。这几乎就是我们的神经元 3：看到「小米」是粮食，就往向量里再加一笔粮食。

反过来的也有。第 22 层的 2094 号神经元，方向最接近「设备、传感器、机型」，在 B 句的「小米」（手机）上激活 27.6，在「他贷款买了一辆新款长城」的「长城」（汽车）上也有 20.7；换成粮油店的小米和北京的长城，只有 −1.4 和 −0.2。它问的大概是「这是不是一种设备」，不管是手机还是汽车。这是根据两组句子的猜测，要确认还得换更多句子试。

更多的神经元读不出意思。同在第 9 层的 637 号，B 句里激活 −5.39，写进去的方向最接近的却是「叔叔、鹫、佩服」，凑不成一件事。一个神经元常常同时参与好几件不相干的事，叫**多义神经元**。常见的解释是：模型想记的特征比神经元多得多，只好让很多特征共用同一批神经元，每个特征是一小群神经元的组合，这叫**叠加**（superposition）。所以「一个神经元对应一个概念」只在少数情况下成立，我们的小例子是理想化的版本。特征比神经元还多，怎么塞得下，塞进去以后又怎么一个个分出来，拆开模型看那一讲会接着算。

## 知识是不是存在 MLP 里

标题说「查一查」，是因为 MLP 的样子很像查表：$W_{\text{up}}$（或 $W_{\text{gate}}$）的每一行是一个条件，$W_{\text{down}}$ 的对应一列是条件满足时取出来的内容。

有两类证据支持这个说法。Geva 等人 2021 年抽出一批神经元来看，发现很多行对应着人能看懂的文本模式；在靠后的层里，对应的列则偏向这些文本后面常接的词。Meng 等人 2022 年发现，模型回忆一条事实时，中间几层的 MLP 起了关键作用，而且改动 MLP 的权重，就能改掉模型记住的某条事实。

也有不同的结果。Hase 等人 2023 年发现，去改别的层的 MLP，同样能改掉这条事实。所以比较稳妥的说法是：MLP 参与了知识的存取；至于某条知识具体放在哪几个数里，目前还说不准。

## 实验里讲了什么

0. **参数花在哪。** 在 Qwen3-0.6B、Llama-3-8B、Llama-3-70B、GPT-3 之间切换，看注意力、MLP、词表各占多少，第十一步的乘法逐行列出来。
1. **激活函数。** ReLU、SiLU、GELU 三条曲线，拖动 $z$ 看输出和放行比例，第九步表里的数都能选。
2. **与门。** 「迈克尔 + 乔丹 → 篮球」：勾选输入里有哪些特征，看哪个神经元亮、往向量里写什么；去掉偏置，看它怎么乱联想。
3. **真实神经元。** Qwen3-0.6B 每一层里两句话差得最多的 6 个神经元，以及它们写进去的方向最接近的词，有「小米」和「长城」两组。
4. **本文的小 MLP。** 拖动输入向量，看四个神经元谁亮、写了什么、输出走到哪里；可以换成 SwiGLU，也可以把激活函数去掉。

## 和前后两讲的关系

注意力那一讲和上一讲（多头与 GQA）讲的是词和词之间怎么交换信息，这一讲补上一层里的另一半：每个词自己怎么加工。到这里，一层 Transformer 的两大块就都讲到了，模型就是把这样的层叠几十遍。每一层的结构都一样，为什么要叠这么多？下一讲用一个两层的小例子来回答。

再下一讲 KV Cache 回到注意力，看生成文字时的一件麻烦事：前面每个词的 $k$、$v$ 都要存下来，它为什么占显存，又怎么压小。再往后，MoE 那一讲会回到 MLP，把一层里的一个 MLP 换成很多个，每个 token 只用其中几个。

## 延伸阅读

- Noam Shazeer, *GLU Variants Improve Transformer* (2020)，SwiGLU 的出处
- Mor Geva et al., *Transformer Feed-Forward Layers Are Key-Value Memories* (2021)
- Kevin Meng et al., *Locating and Editing Factual Associations in GPT* (2022)
- Peter Hase et al., *Does Localization Inform Editing?* (2023)
- Nelson Elhage et al., *Toy Models of Superposition* (2022)
- 3Blue1Brown，《深度学习》第 7 章：*How might LLMs store facts*
