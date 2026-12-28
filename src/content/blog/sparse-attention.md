---
title: "稀疏注意力：上下文到了一百万，模型为什么不用每个词都看一遍"
description: "一句 12 个 token 的话，线索在第 2 个，最后一个 token 要把它找回来。用这一个例子手算四种省法：只看最近几个、窗口和全看混着排、按内容挑两个、先合并再挑，每次都数两笔账：算了几对，存了几份。最后对照 Gemma 3、gpt-oss、DeepSeek-V4 等公开模型，看各省了哪一笔，又怕漏掉什么。"
pubDate: 2026-12-28
tags: ["稀疏注意力", "滑动窗口", "长上下文", "DeepSeek"]
lab: /labs/sparse-attention/
series: ai-mastery
order: 11
---

<!-- 本文由 labs-src/sparse-attention/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

标准的注意力要把前面每个 token 都看一遍。上下文到了一百万，算不过来，也存不下。

**稀疏注意力**的意思是：每个 token 只看前面的一部分。看哪一部分，有两种挑法。一种按远近，只看最近的一百多到几千个，这叫**滑动窗口**。另一种按内容，先用很便宜的办法粗略扫一遍，挑出最相关的几百到几千个，再认真看。两种都可能漏掉要紧的东西，所以真实的模型一般会留一手：隔几层放一层全看的，或者挑的时候多挑一些，或者把旧内容合并成更少的份数，不整个扔掉。

## 从一个问题开始

上一讲算过，Llama-3.1-8B 读满 128K 个 token，KV cache 是 17.18 GB（取整写成 17.2 GB）。上一讲的办法是把每个 token 的 $k$、$v$ 压小，要看几个 token 没有变。

今天有的模型能读 1,048,576 个 token，正好是 128K 的 8 倍。假如 Llama-3.1-8B 也能读这么长，KV cache 就是 $17.18 \times 8 \approx 137$ GB，每写一个 token 都要从头读一遍。光靠把每份压小，追不上长度。

所以换一个方向：<b>能不能少看几个？</b>少看了，会不会漏掉要紧的？

用一句 12 个 token 的话来试。这是别人发来的一条消息，最后几个字是模型正在接着写的：

> 你好，密码 7，今天下雨，路上有点堵，我在房间 3 等你，对了，密码是

正确的下一个字是 7。切成 12 个 token 是这样（标点省去；「密码 7」「房间 3」各当成一个 token，是为了好算）：

| 第几个 | token |
| --- | --- |
| 1 – 4 | 你好、**密码 7**、今天、下雨 |
| 5 – 8 | 路上、有点、堵、我在 |
| 9 – 12 | **房间 3**、等你、对了、密码是 |

第 2 个「密码 7」是**线索**，第 9 个「房间 3」是**干扰**：它也是一个数字，离得更近，但不是密码。第 12 个「密码是」要从前面把线索找回来。后面每种省法，都用这句话试一遍：找得到，写 7；找不到，多半会写 3。

## 第一步：全看，要记两笔账

写文字的模型里，每个 token 看自己和前面所有的 token。第 1 个看 1 个，第 2 个看 2 个，第 12 个看 12 个。看一个，就是拿自己的 $q$ 和对方的 $k$ 算一次分数，再按份额取一次 $v$，叫**一对**。画成格子，一格就是一对：

<figure class="fig">
<svg viewBox="0 0 480 336" role="img" aria-label="12 个 token 的注意力格子图，每行看自己和前面所有 token，一共 78 格">
<text x="137.0" y="24.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">密码 7</text><text x="291.0" y="24.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">房间 3</text><text x="382.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--muted)">看几个</text><text x="94.0" y="50.5" font-size="15" text-anchor="end" style="fill:var(--fg)">你好</text><rect x="105.5" y="35.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="50.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><text x="94.0" y="72.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">密码 7</text><rect x="105.5" y="57.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="57.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="72.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="94.0" y="94.5" font-size="15" text-anchor="end" style="fill:var(--fg)">今天</text><rect x="105.5" y="79.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="79.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="79.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="94.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><text x="94.0" y="116.5" font-size="15" text-anchor="end" style="fill:var(--fg)">下雨</text><rect x="105.5" y="101.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="101.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="101.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="101.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="116.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><text x="94.0" y="138.5" font-size="15" text-anchor="end" style="fill:var(--fg)">路上</text><rect x="105.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="193.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="138.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><text x="94.0" y="160.5" font-size="15" text-anchor="end" style="fill:var(--fg)">有点</text><rect x="105.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="193.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="215.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="160.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><text x="94.0" y="182.5" font-size="15" text-anchor="end" style="fill:var(--fg)">堵</text><rect x="105.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="193.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="215.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="237.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="182.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">7</text><text x="94.0" y="204.5" font-size="15" text-anchor="end" style="fill:var(--fg)">我在</text><rect x="105.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="193.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="215.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="237.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="259.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="204.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">8</text><text x="94.0" y="226.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">房间 3</text><rect x="105.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="193.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="215.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="237.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="259.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="281.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="226.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">9</text><text x="94.0" y="248.5" font-size="15" text-anchor="end" style="fill:var(--fg)">等你</text><rect x="105.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="193.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="215.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="237.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="259.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="281.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="303.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="248.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">10</text><text x="94.0" y="270.5" font-size="15" text-anchor="end" style="fill:var(--fg)">对了</text><rect x="105.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="193.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="215.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="237.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="259.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="281.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="303.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="325.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="270.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">11</text><text x="94.0" y="292.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">密码是</text><rect x="105.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="127.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="149.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="171.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="193.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="215.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="237.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="259.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="281.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="303.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="325.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="347.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="406.0" y="292.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">12</text><rect x="103.5" y="275.5" width="265.0" height="23.0" rx="4" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="236.0" y="323.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1 + 2 + … + 12 = 78 格</text>
</svg>
<figcaption>图 1　一行是一个 token 在提问，一列是一个被看的 token，一格就是一对。框起来的是最后一个 token「密码是」，它要看 12 个。</figcaption>
</figure>

**第一笔账：一共算几对。** 从 1 加到 12。把头尾配起来：$1 + 12 = 13$，$2 + 11 = 13$，一共配成 6 组，所以是 $6 \times 13 = 78$ 对。$n$ 个 token 就是

$$
1 + 2 + \cdots + n = \frac{n(n+1)}{2}
$$

代入 $n = 12$：$12 \times 13 \div 2 = 78$。

**第二笔账：要存几份。** 每个 token 有一对 $k$、$v$，后面的 token 还要看它，所以得留着。把一个 token 的 $k$、$v$ 叫**一份**（上一讲叫「一组」，是同一个东西）。全看时谁都可能被看，12 个 token 存 12 份。

两笔账涨得不一样快：对数按长度的平方涨，份数和长度成正比。模型一开始把一大段输入读进来，所有的行都要算，花的是第一笔账；接着一个字一个字往下写，每写一个只算最后一行，但要把存着的每一份都读一遍，花的主要是第二笔账。所以后面每种省法，都数这两个数。

<details class="pause"><summary>停一下：长度从 12 变成 24，两笔账各变成几倍？</summary>

对数：$24 \times 25 \div 2 = 300$，是 78 的 $300 \div 78 \approx 3.8$ 倍，接近 4 倍。

份数：24 份，是原来的 2 倍。

</details>

## 第二步：全看时，线索找得回来吗

先给几个 token 配上具体的 $k$。每个 $k$ 用 4 个数，依次表示：和密码有关、里面有数字、和地点有关、和天气路况有关（示意；真实模型的 $k$ 没有这样的标签）。

「密码是」在找一个和密码有关的数字，所以它的查询是 $q = (2,\ 2,\ 0,\ 0)$。分数的算法和注意力那一讲一样：$q$ 和 $k$ 做点积，再除以 $\sqrt{d_k}$，这里 $d_k = 4$，$\sqrt 4 = 2$。

| token | $k$ | $q \cdot k$ | 分数 $s$ |
| --- | --- | --- | --- |
| 密码 7 | $(2,\ 2,\ 0,\ 0)$ | $4 + 4 = 8$ | $8 \div 2 = 4$ |
| 房间 3 | $(0,\ 2,\ 2,\ 0)$ | $0 + 4 = 4$ | $4 \div 2 = 2$ |
| 下雨 | $(0,\ 0,\ 0,\ 2)$ | $0$ | $0$ |
| 其余 9 个 | 前两个数都是 0 | $0$ | $0$ |

接着取指数，再除以总和。$e^4 = 54.598$，$e^2 = 7.389$，另外 10 个都是 $e^0 = 1$：

$$
54.598 + 7.389 + 10 \times 1 = 71.987
$$

$$
\begin{aligned}
\text{密码 7：}\ & 54.598 \div 71.987 = 75.8\% \\
\text{房间 3：}\ & 7.389 \div 71.987 = 10.3\% \\
\text{其余每个：}\ & 1 \div 71.987 = 1.4\%
\end{aligned}
$$

最后按份额取 $v$。$v$ 只用 2 个数：第 1 个数是「像 7」，第 2 个数是「像 3」。「密码 7」的 $v = (1,\ 0)$，「房间 3」的 $v = (0,\ 1)$，其余都是 $(0,\ 0)$。加起来只剩两项：

$$
\begin{aligned}
&0.758 \times (1,\ 0) + 0.103 \times (0,\ 1) \\
&\quad = (0.758,\ 0.103)
\end{aligned}
$$

第 1 个数大得多，所以写出 7。（真实模型还要经过后面的层和打分，这里简化成：哪个数大就写哪个。）

<figure class="fig">
<svg viewBox="0 0 480 340" role="img" aria-label="全看时第 12 个 token 的份额，密码 7 拿 75.8%">
<text x="122.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">分数</text><text x="190.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">份额</text><text x="84.0" y="50.0" font-size="15" text-anchor="end" style="fill:var(--fg)">你好</text><text x="122.0" y="50.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="37.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="50.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="73.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">密码 7</text><text x="122.0" y="73.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">4</text><rect x="190.0" y="60.0" width="155.5" height="16.0" rx="3" style="fill:var(--accent)"/><text x="352.5" y="73.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">75.8%</text><text x="84.0" y="96.0" font-size="15" text-anchor="end" style="fill:var(--fg)">今天</text><text x="122.0" y="96.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="83.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="96.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="119.0" font-size="15" text-anchor="end" style="fill:var(--fg)">下雨</text><text x="122.0" y="119.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="106.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="119.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="142.0" font-size="15" text-anchor="end" style="fill:var(--fg)">路上</text><text x="122.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="129.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="142.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="165.0" font-size="15" text-anchor="end" style="fill:var(--fg)">有点</text><text x="122.0" y="165.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="152.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="165.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="188.0" font-size="15" text-anchor="end" style="fill:var(--fg)">堵</text><text x="122.0" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="175.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="188.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="211.0" font-size="15" text-anchor="end" style="fill:var(--fg)">我在</text><text x="122.0" y="211.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="198.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="211.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="234.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">房间 3</text><text x="122.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="190.0" y="221.0" width="21.0" height="16.0" rx="3" style="fill:var(--warn)"/><text x="218.0" y="234.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">10.3%</text><text x="84.0" y="257.0" font-size="15" text-anchor="end" style="fill:var(--fg)">等你</text><text x="122.0" y="257.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="244.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="257.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="280.0" font-size="15" text-anchor="end" style="fill:var(--fg)">对了</text><text x="122.0" y="280.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="267.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="280.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="303.0" font-size="15" text-anchor="end" style="fill:var(--fg)">密码是</text><text x="122.0" y="303.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="290.0" width="2.8" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="199.8" y="303.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.4%</text><text x="84.0" y="331.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">写出</text><text x="122.0" y="331.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--accent)">7</text><text x="190.0" y="331.0" font-size="15" text-anchor="start" style="fill:var(--fg)">像 7：0.758　像 3：0.103</text>
</svg>
<figcaption>图 2　全看时，最后一个 token 把份额分给了谁。看蓝色：线索拿走四分之三。</figcaption>
</figure>

看一眼灰色的部分：10 个无关的 token 合起来只分到 13.9%，而且它们的 $v$ 对答案毫无帮助。算了 12 对，有用的是 1 对。这就是能省的地方。

### FlashAttention 省的不是这两笔账

你可能听说过 FlashAttention。它也能让长文本算得快很多，但**它一对都没有少算**。

它省的是另一样东西：中间那张分数表。12 个 token 的格子图，直接写程序会先把整张表算好、存下来，再去做 softmax；长度 10 万时，这张表有 $10^5 \times 10^5 = 10^{10}$ 个数，每个数 2 字节就是 20 GB，而这还只是一个头。

FlashAttention 的办法是一块一块算，算完一块就把那些分数丢掉，只留两个累加的数：分母，和还没除的结果。拿最后一行试，把 12 个 token 分成前 6 个和后 6 个：

| 块 | 分母：$e^s$ 之和 | 还没除的结果：$e^s \times v$ 之和 |
| --- | --- | --- |
| 前 6 个 | $54.598 + 5 = 59.598$ | $(54.598,\ 0)$ |
| 后 6 个 | $7.389 + 5 = 12.389$ | $(0,\ 7.389)$ |
| 合计 | $71.987$ | $(54.598,\ 7.389)$ |

最后除一次：$54.598 \div 71.987 = 0.758$，$7.389 \div 71.987 = 0.103$，和刚才一个数不差。它快，是因为每一小块都放得进 GPU 芯片里那一点很快的缓存，少跑了显存。所以它可以和任何注意力搭着用，但「算几对」「存几份」都没变，长度翻倍，照样是 4 倍。

要让那两个数变小，只能真的少看。

## 第三步：滑动窗口，只看最近 4 个

最省事的规定：每个 token 只看最近的 $w$ 个，包括自己。$w$ 叫**窗口**，它跟着 token 一起往前滑，所以叫滑动窗口。取 $w = 4$：

<figure class="fig">
<svg viewBox="0 0 480 336" role="img" aria-label="窗口为 4 的格子图，每行只看最近 4 个，一共 42 格，最后一行看不到第 2 个 token">
<text x="137.0" y="24.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">密码 7</text><text x="291.0" y="24.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">房间 3</text><text x="382.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--muted)">看几个</text><text x="94.0" y="50.5" font-size="15" text-anchor="end" style="fill:var(--fg)">你好</text><rect x="105.5" y="35.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="50.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">1</text><text x="94.0" y="72.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">密码 7</text><rect x="105.5" y="57.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="127.5" y="57.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="72.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">2</text><text x="94.0" y="94.5" font-size="15" text-anchor="end" style="fill:var(--fg)">今天</text><rect x="105.5" y="79.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="127.5" y="79.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="149.5" y="79.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="94.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">3</text><text x="94.0" y="116.5" font-size="15" text-anchor="end" style="fill:var(--fg)">下雨</text><rect x="105.5" y="101.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="127.5" y="101.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="149.5" y="101.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="171.5" y="101.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="116.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><text x="94.0" y="138.5" font-size="15" text-anchor="end" style="fill:var(--fg)">路上</text><rect x="106.0" y="124.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="127.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="149.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="171.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="193.5" y="123.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="138.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><text x="94.0" y="160.5" font-size="15" text-anchor="end" style="fill:var(--fg)">有点</text><rect x="106.0" y="146.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="146.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="149.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="171.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="193.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="215.5" y="145.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="160.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><text x="94.0" y="182.5" font-size="15" text-anchor="end" style="fill:var(--fg)">堵</text><rect x="106.0" y="168.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="168.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="150.0" y="168.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="171.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="193.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="215.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="237.5" y="167.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="182.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><text x="94.0" y="204.5" font-size="15" text-anchor="end" style="fill:var(--fg)">我在</text><rect x="106.0" y="190.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="190.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="150.0" y="190.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="172.0" y="190.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="193.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="215.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="237.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="259.5" y="189.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="204.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><text x="94.0" y="226.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">房间 3</text><rect x="106.0" y="212.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="212.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="150.0" y="212.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="172.0" y="212.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="194.0" y="212.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="215.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="237.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="259.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="281.5" y="211.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="226.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><text x="94.0" y="248.5" font-size="15" text-anchor="end" style="fill:var(--fg)">等你</text><rect x="106.0" y="234.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="234.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="150.0" y="234.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="172.0" y="234.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="194.0" y="234.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="216.0" y="234.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="237.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="259.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="281.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="303.5" y="233.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="248.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><text x="94.0" y="270.5" font-size="15" text-anchor="end" style="fill:var(--fg)">对了</text><rect x="106.0" y="256.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="256.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="150.0" y="256.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="172.0" y="256.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="194.0" y="256.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="216.0" y="256.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="238.0" y="256.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="259.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="281.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="303.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="325.5" y="255.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="270.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><text x="94.0" y="292.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">密码是</text><rect x="106.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="150.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="172.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="194.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="216.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="238.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="260.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="281.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="303.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="325.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="347.5" y="277.5" width="19.0" height="19.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="406.0" y="292.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4</text><rect x="103.5" y="275.5" width="265.0" height="23.0" rx="4" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><rect x="128.0" y="278.0" width="18.0" height="18.0" rx="3" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><line x1="132.0" y1="282.0" x2="142.0" y2="292.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><line x1="142.0" y1="282.0" x2="132.0" y2="292.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="236.0" y="323.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1 + 2 + 3 + 4 × 9 = 42 格</text>
</svg>
<figcaption>图 3　绿色是要算的格子，空心格子不算了。看最后一行打叉的地方：「密码 7」在窗口外面。</figcaption>
</figure>

**算几对。** 如果每一行都看满 4 个，是 $12 \times 4 = 48$ 对。但前 3 行前面没有那么多 token，第 1 行少 3 个，第 2 行少 2 个，第 3 行少 1 个，一共少 $3 + 2 + 1 = 6$ 对。所以是 $48 - 6 = 42$ 对。一般地：

$$
\text{对数} = n\,w - \frac{w(w-1)}{2}
$$

$n$ 只出现了一次，没有平方。长度翻倍，对数也只翻倍。

**存几份。** 第 12 个写完，第 13 个只看第 10 到第 13 个，第 9 个再也没人看，它那一份可以扔掉。所以不管写到多长，手里只要留 4 份。

放大看看。10 万个 token、窗口 1024，一个头里要算：

$$
\begin{aligned}
\text{全看：}\ & 5{,}000{,}050{,}000\ \text{对} \\
\text{窗口：}\ & 101{,}876{,}224\ \text{对}
\end{aligned}
$$

50 亿对变成约 1.02 亿对，约是原来的 $\tfrac{1}{ 49 }$。要存的从 10 万份变成 1024 份。

<details class="pause"><summary>停一下：模型写出了第 13 个 token。窗口是 4，它看得见哪几个？「房间 3」还在吗？</summary>

看得见第 10、11、12、13 个，一共 4 个。「房间 3」是第 9 个，刚好滑出去，它那一份 $k$、$v$ 已经扔了。

</details>

## 第四步：线索在窗口外面，会怎样

两笔账都省下来了。现在看答案。第 12 个 token 只看得见第 9 到第 12 个，分数是 2、0、0、0，「密码 7」不在里面：

$$
7.389 + 1 + 1 + 1 = 10.389
$$

$$
\begin{aligned}
\text{房间 3：}\ & 7.389 \div 10.389 = 71.1\% \\
\text{另外 3 个：}\ & \text{各}\ 1 \div 10.389 = 9.6\%
\end{aligned}
$$

结果是 $0.711 \times (0,\ 1) = (0,\ 0.711)$，写出 3。

<figure class="fig">
<svg viewBox="0 0 480 340" role="img" aria-label="窗口为 4 时第 12 个 token 的份额，房间 3 拿 71.1%">
<text x="122.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">分数</text><text x="190.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">份额</text><text x="84.0" y="50.0" font-size="15" text-anchor="end" style="fill:var(--muted)">你好</text><text x="122.0" y="50.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="73.0" font-size="15" text-anchor="end" style="fill:var(--muted)">密码 7</text><text x="122.0" y="73.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="73.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="96.0" font-size="15" text-anchor="end" style="fill:var(--muted)">今天</text><text x="122.0" y="96.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="96.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="119.0" font-size="15" text-anchor="end" style="fill:var(--muted)">下雨</text><text x="122.0" y="119.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="119.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="142.0" font-size="15" text-anchor="end" style="fill:var(--muted)">路上</text><text x="122.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="142.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="165.0" font-size="15" text-anchor="end" style="fill:var(--muted)">有点</text><text x="122.0" y="165.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="165.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="188.0" font-size="15" text-anchor="end" style="fill:var(--muted)">堵</text><text x="122.0" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="188.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="211.0" font-size="15" text-anchor="end" style="fill:var(--muted)">我在</text><text x="122.0" y="211.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="211.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="234.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">房间 3</text><text x="122.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="190.0" y="221.0" width="145.8" height="16.0" rx="3" style="fill:var(--warn)"/><text x="342.8" y="234.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">71.1%</text><text x="84.0" y="257.0" font-size="15" text-anchor="end" style="fill:var(--fg)">等你</text><text x="122.0" y="257.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="244.0" width="19.7" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="216.7" y="257.0" font-size="15" text-anchor="start" style="fill:var(--muted)">9.6%</text><text x="84.0" y="280.0" font-size="15" text-anchor="end" style="fill:var(--fg)">对了</text><text x="122.0" y="280.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="267.0" width="19.7" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="216.7" y="280.0" font-size="15" text-anchor="start" style="fill:var(--muted)">9.6%</text><text x="84.0" y="303.0" font-size="15" text-anchor="end" style="fill:var(--fg)">密码是</text><text x="122.0" y="303.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="190.0" y="290.0" width="19.7" height="16.0" rx="3" style="fill:var(--muted);fill-opacity:0.6"/><text x="216.7" y="303.0" font-size="15" text-anchor="start" style="fill:var(--muted)">9.6%</text><text x="84.0" y="331.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">写出</text><text x="122.0" y="331.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--warn)">3</text><text x="190.0" y="331.0" font-size="15" text-anchor="start" style="fill:var(--fg)">像 7：0　像 3：0.711</text>
</svg>
<figcaption>图 4　只看最近 4 个。线索没了，橙色的「房间 3」拿走七成，写出来的是 3。</figcaption>
</figure>

注意它错的样子。「房间 3」的分数一直是 2，没有变高。全看的时候它只分到 10.3%，现在分到 71.1%，只因为真正的线索不在场，而份额加起来必须是 100%，总得有人把它分掉。模型不会说「我没找到」，它会照样写一个数字出来。

### 给「没找到」留个位置

真实的模型会补一个小机关：在分母里多加一项 $e^{z}$，$z$ 是训练出来的一个数，不属于任何 token。分给它的那部分份额，什么内容也不带来。取 $z = 3$ 试一下（示意），$e^3 = 20.086$：

- 窗口里：分母是 $10.389 + 20.086 = 30.475$，「房间 3」从 71.1% 降到 $7.389 \div 30.475 = 24.2\%$。
- 全看时：分母是 $71.987 + 20.086 = 92.073$，「密码 7」还有 $54.598 \div 92.073 = 59.3\%$，仍然是第一。

也就是说，分数够高的照样听得见，分数都不高时，这一层就少说两句。gpt-oss、MiMo-V2-Flash、DeepSeek-V4 都加了这一项。MiMo 的报告做过对照：窗口 128 的模型，不加这一项，MMLU（考各科知识的选择题）是 54.9 分，加上是 58.3 分，每层都全看的是 57.3 分。

不过它只能让模型少说错话，线索还是没找回来。

## 第五步：多叠几层，能不能传过来

模型有很多层。第 1 层里，第 5 个 token 看得见第 2 个，可以把「密码 7」的信息抄进自己的向量。到第 2 层，第 8 个 token 看第 5 个，就间接听到了。这样一层一层接力，能不能传到第 12 个？

窗口是 4，每层最多往回看 $4 - 1 = 3$ 个。从第 12 个到第 2 个，要往回走 10 个。3 层最多走 $3 \times 3 = 9$ 个，差一个；4 层能走 12 个，够了。

<figure class="fig">
<svg viewBox="0 0 480 310" role="img" aria-label="窗口为 4 时叠 4 层，信息从第 2 个 token 经过第 5、8、11 个传到第 12 个">
<line x1="455.0" y1="26.0" x2="356.0" y2="82.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="26.0" x2="389.0" y2="82.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="26.0" x2="422.0" y2="82.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="26.0" x2="455.0" y2="82.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="82.0" x2="257.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="82.0" x2="290.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="82.0" x2="323.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="82.0" x2="356.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="82.0" x2="290.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="82.0" x2="323.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="82.0" x2="356.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="82.0" x2="389.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="82.0" x2="323.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="82.0" x2="356.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="82.0" x2="389.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="82.0" x2="422.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="82.0" x2="356.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="82.0" x2="389.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="82.0" x2="422.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="82.0" x2="455.0" y2="138.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="257.0" y1="138.0" x2="158.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="257.0" y1="138.0" x2="191.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="257.0" y1="138.0" x2="224.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="257.0" y1="138.0" x2="257.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="290.0" y1="138.0" x2="191.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="290.0" y1="138.0" x2="224.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="290.0" y1="138.0" x2="257.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="290.0" y1="138.0" x2="290.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="323.0" y1="138.0" x2="224.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="323.0" y1="138.0" x2="257.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="323.0" y1="138.0" x2="290.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="323.0" y1="138.0" x2="323.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="138.0" x2="257.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="138.0" x2="290.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="138.0" x2="323.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="138.0" x2="356.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="138.0" x2="290.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="138.0" x2="323.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="138.0" x2="356.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="138.0" x2="389.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="138.0" x2="323.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="138.0" x2="356.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="138.0" x2="389.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="138.0" x2="422.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="138.0" x2="356.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="138.0" x2="389.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="138.0" x2="422.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="138.0" x2="455.0" y2="194.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="158.0" y1="194.0" x2="92.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="158.0" y1="194.0" x2="125.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="158.0" y1="194.0" x2="158.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="191.0" y1="194.0" x2="92.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="191.0" y1="194.0" x2="125.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="191.0" y1="194.0" x2="158.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="191.0" y1="194.0" x2="191.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="224.0" y1="194.0" x2="125.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="224.0" y1="194.0" x2="158.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="224.0" y1="194.0" x2="191.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="224.0" y1="194.0" x2="224.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="257.0" y1="194.0" x2="158.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="257.0" y1="194.0" x2="191.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="257.0" y1="194.0" x2="224.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="257.0" y1="194.0" x2="257.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="290.0" y1="194.0" x2="191.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="290.0" y1="194.0" x2="224.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="290.0" y1="194.0" x2="257.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="290.0" y1="194.0" x2="290.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="323.0" y1="194.0" x2="224.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="323.0" y1="194.0" x2="257.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="323.0" y1="194.0" x2="290.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="323.0" y1="194.0" x2="323.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="194.0" x2="257.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="194.0" x2="290.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="194.0" x2="323.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="356.0" y1="194.0" x2="356.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="194.0" x2="290.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="194.0" x2="323.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="194.0" x2="356.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="389.0" y1="194.0" x2="389.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="194.0" x2="323.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="194.0" x2="356.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="194.0" x2="389.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="422.0" y1="194.0" x2="422.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="194.0" x2="356.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="194.0" x2="389.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="194.0" x2="422.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="194.0" x2="455.0" y2="250.0" style="stroke:var(--ok);stroke-width:1.1;stroke-opacity:0.38;fill:none"/><line x1="455.0" y1="26.0" x2="422.0" y2="82.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><line x1="422.0" y1="82.0" x2="323.0" y2="138.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><line x1="323.0" y1="138.0" x2="224.0" y2="194.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><line x1="224.0" y1="194.0" x2="125.0" y2="250.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="70.0" y="255.0" font-size="15" text-anchor="end" style="fill:var(--muted)">输入</text><circle cx="92" cy="250" r="5" style="fill:var(--ok)"/><circle cx="125" cy="250" r="6.5" style="fill:var(--accent)"/><circle cx="158" cy="250" r="5" style="fill:var(--ok)"/><circle cx="191" cy="250" r="5" style="fill:var(--ok)"/><circle cx="224" cy="250" r="5" style="fill:var(--ok)"/><circle cx="257" cy="250" r="5" style="fill:var(--ok)"/><circle cx="290" cy="250" r="5" style="fill:var(--ok)"/><circle cx="323" cy="250" r="5" style="fill:var(--ok)"/><circle cx="356" cy="250" r="5" style="fill:var(--ok)"/><circle cx="389" cy="250" r="5" style="fill:var(--ok)"/><circle cx="422" cy="250" r="5" style="fill:var(--ok)"/><circle cx="455" cy="250" r="5" style="fill:var(--ok)"/><text x="70.0" y="199.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 1 层</text><circle cx="92" cy="194" r="5" style="fill:var(--line)"/><circle cx="125" cy="194" r="5" style="fill:var(--line)"/><circle cx="158" cy="194" r="5" style="fill:var(--ok)"/><circle cx="191" cy="194" r="5" style="fill:var(--ok)"/><circle cx="224" cy="194" r="6.5" style="fill:var(--accent)"/><circle cx="257" cy="194" r="5" style="fill:var(--ok)"/><circle cx="290" cy="194" r="5" style="fill:var(--ok)"/><circle cx="323" cy="194" r="5" style="fill:var(--ok)"/><circle cx="356" cy="194" r="5" style="fill:var(--ok)"/><circle cx="389" cy="194" r="5" style="fill:var(--ok)"/><circle cx="422" cy="194" r="5" style="fill:var(--ok)"/><circle cx="455" cy="194" r="5" style="fill:var(--ok)"/><text x="70.0" y="143.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 2 层</text><circle cx="92" cy="138" r="5" style="fill:var(--line)"/><circle cx="125" cy="138" r="5" style="fill:var(--line)"/><circle cx="158" cy="138" r="5" style="fill:var(--line)"/><circle cx="191" cy="138" r="5" style="fill:var(--line)"/><circle cx="224" cy="138" r="5" style="fill:var(--line)"/><circle cx="257" cy="138" r="5" style="fill:var(--ok)"/><circle cx="290" cy="138" r="5" style="fill:var(--ok)"/><circle cx="323" cy="138" r="6.5" style="fill:var(--accent)"/><circle cx="356" cy="138" r="5" style="fill:var(--ok)"/><circle cx="389" cy="138" r="5" style="fill:var(--ok)"/><circle cx="422" cy="138" r="5" style="fill:var(--ok)"/><circle cx="455" cy="138" r="5" style="fill:var(--ok)"/><text x="70.0" y="87.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 3 层</text><circle cx="92" cy="82" r="5" style="fill:var(--line)"/><circle cx="125" cy="82" r="5" style="fill:var(--line)"/><circle cx="158" cy="82" r="5" style="fill:var(--line)"/><circle cx="191" cy="82" r="5" style="fill:var(--line)"/><circle cx="224" cy="82" r="5" style="fill:var(--line)"/><circle cx="257" cy="82" r="5" style="fill:var(--line)"/><circle cx="290" cy="82" r="5" style="fill:var(--line)"/><circle cx="323" cy="82" r="5" style="fill:var(--line)"/><circle cx="356" cy="82" r="5" style="fill:var(--ok)"/><circle cx="389" cy="82" r="5" style="fill:var(--ok)"/><circle cx="422" cy="82" r="6.5" style="fill:var(--accent)"/><circle cx="455" cy="82" r="5" style="fill:var(--ok)"/><text x="70.0" y="31.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 4 层</text><circle cx="92" cy="26" r="5" style="fill:var(--line)"/><circle cx="125" cy="26" r="5" style="fill:var(--line)"/><circle cx="158" cy="26" r="5" style="fill:var(--line)"/><circle cx="191" cy="26" r="5" style="fill:var(--line)"/><circle cx="224" cy="26" r="5" style="fill:var(--line)"/><circle cx="257" cy="26" r="5" style="fill:var(--line)"/><circle cx="290" cy="26" r="5" style="fill:var(--line)"/><circle cx="323" cy="26" r="5" style="fill:var(--line)"/><circle cx="356" cy="26" r="5" style="fill:var(--line)"/><circle cx="389" cy="26" r="5" style="fill:var(--line)"/><circle cx="422" cy="26" r="5" style="fill:var(--line)"/><circle cx="455" cy="26" r="6.5" style="fill:var(--accent)"/><text x="92.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1</text><text x="125.0" y="276.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><text x="158.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3</text><text x="191.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4</text><text x="224.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">5</text><text x="257.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">6</text><text x="290.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">7</text><text x="323.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><text x="356.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">9</text><text x="389.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">10</text><text x="422.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">11</text><text x="455.0" y="276.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">12</text><text x="125.0" y="298.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">密码 7</text><text x="469.0" y="298.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">密码是</text>
</svg>
<figcaption>图 5　每层只能往回看 3 个。绿线是第 4 层的「密码是」能听到的所有来路；蓝线是其中一条：第 2 个传给第 5 个，再传给第 8、第 11、第 12 个。</figcaption>
</figure>

一般地，窗口 $w$、叠 $L$ 层，最远够到

$$
L \times (w - 1)
$$

个 token 以前。Mistral 7B（2023）就是这样设计的：窗口 4096、32 层，它的报告按 $32 \times 4096$ 估算，理论上能看到约 131K 个 token。

可是够得到，不等于听得清。全看时，「密码是」自己去挑，知道要找什么，所以能给线索打高分。接力就不一样了：第 5 个 token「路上」读到「密码 7」的时候，还没有人问密码，它不知道这条信息以后有没有用，没有理由多分份额给它。

那就按最简单的情形算：假设每一层都把份额平分给窗口里的 4 个（示意）。这样，一个 token 只能拿到上一个 token 所知道的 $\tfrac14$。图里蓝色那条路要经过 4 次转手：

$$
\frac14 \times \frac14 \times \frac14 \times \frac14 = 0.39\%
$$

走得通的路不止一条。4 步一共要走 10 个，每步最多 3 个，只能是「3、3、3、1」或「3、3、2、2」，前一种有 4 种排法，后一种有 6 种，合计 10 条路。其中 9 条各是 0.39%；剩下 1 条最后一站是第 3 个 token，它前面只有 3 个可看，平分时每个是 $\tfrac13$，这条路是 0.52%。加起来：

$$
9 \times 0.39\% + 0.52\% \approx 4.0\%
$$

全看时，「密码是」自己挑，一层就能拿到 75.8%；靠中间的人平分着往下传，接力 4 层只剩 4.0%。

为什么会这么少？4 层最远能走 12 个，但那是每一步都走满。平分的时候，一步往回走 0、1、2、3 个的机会各占四分之一，平均只走

$$
(0 + 1 + 2 + 3) \div 4 = 1.5
$$

个。要让 10 个 token 以前的内容大量传过来，得走 $10 \div 1.5 \approx 7$ 层，不是 4 层。真的叠到 7 层，线索的份额会升到最高，也只有 20.3%（用同一套平分的算法算出来的）。再加上残差，每一层都先留着自己原来的内容，走得还要更慢。

训练好的模型不会真的平分，它能学会多留一些「看上去以后会用到」的东西。但那个难处绕不过去：中间的 token 得在没人提问的时候就决定留什么，而它自己的向量还要装很多别的东西。

真实的模型也是这样。DeepSeek-V4.1-Flash 的报告引用已有的研究说：窗口注意力真正能用上的范围，比「窗口 × 层数」这个理论值小得多。

<details class="pause"><summary>停一下：窗口从 4 改成 6，要叠几层才够得到第 2 个 token？</summary>

每层最多往回看 $6 - 1 = 5$ 个。要走 10 个，$10 \div 5 = 2$ 层就够。

</details>

## 第六步：折中，隔几层放一层全看的

窗口层省，但够不着远处；全看的层够得着，但贵。把两种混着排，比如每 6 层里 5 层用窗口，1 层全看。窗口层负责附近的词怎么搭配，远处的事都交给全看的那一层。

还是 12 个 token、窗口 4：

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="五层窗口配一层全看时每层存几份 k、v">
<text x="68.0" y="30.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">第 6 层</text><rect x="79.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="103.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="127.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="151.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="175.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="199.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="223.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="247.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="271.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="295.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="319.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><rect x="343.5" y="14.0" width="21.0" height="22.0" rx="3" style="fill:var(--muted);fill-opacity:0.62"/><text x="378.0" y="30.0" font-size="15" text-anchor="start" style="fill:var(--fg)">12 份</text><text x="420.0" y="30.0" font-size="15" text-anchor="start" style="fill:var(--muted)">全看</text><text x="68.0" y="62.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 5 层</text><rect x="80.0" y="46.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="104.0" y="46.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="46.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="152.0" y="46.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="176.0" y="46.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="200.0" y="46.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="224.0" y="46.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="248.0" y="46.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="271.5" y="46.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="295.5" y="46.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="319.5" y="46.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="343.5" y="46.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="378.0" y="62.0" font-size="15" text-anchor="start" style="fill:var(--ok)">4 份</text><text x="68.0" y="94.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 4 层</text><rect x="80.0" y="78.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="104.0" y="78.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="78.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="152.0" y="78.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="176.0" y="78.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="200.0" y="78.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="224.0" y="78.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="248.0" y="78.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="271.5" y="78.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="295.5" y="78.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="319.5" y="78.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="343.5" y="78.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="378.0" y="94.0" font-size="15" text-anchor="start" style="fill:var(--ok)">4 份</text><text x="68.0" y="126.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 3 层</text><rect x="80.0" y="110.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="104.0" y="110.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="110.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="152.0" y="110.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="176.0" y="110.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="200.0" y="110.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="224.0" y="110.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="248.0" y="110.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="271.5" y="110.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="295.5" y="110.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="319.5" y="110.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="343.5" y="110.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="378.0" y="126.0" font-size="15" text-anchor="start" style="fill:var(--ok)">4 份</text><text x="68.0" y="158.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 2 层</text><rect x="80.0" y="142.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="104.0" y="142.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="142.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="152.0" y="142.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="176.0" y="142.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="200.0" y="142.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="224.0" y="142.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="248.0" y="142.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="271.5" y="142.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="295.5" y="142.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="319.5" y="142.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="343.5" y="142.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="378.0" y="158.0" font-size="15" text-anchor="start" style="fill:var(--ok)">4 份</text><text x="68.0" y="190.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 1 层</text><rect x="80.0" y="174.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="104.0" y="174.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="128.0" y="174.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="152.0" y="174.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="176.0" y="174.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="200.0" y="174.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="224.0" y="174.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="248.0" y="174.5" width="20.0" height="21.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="271.5" y="174.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="295.5" y="174.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="319.5" y="174.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><rect x="343.5" y="174.0" width="21.0" height="22.0" rx="3" style="fill:var(--ok);fill-opacity:0.62"/><text x="378.0" y="190.0" font-size="15" text-anchor="start" style="fill:var(--ok)">4 份</text><text x="114.0" y="220.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><text x="282.0" y="220.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">9</text><text x="354.0" y="220.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">12</text><text x="378.0" y="220.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">共 32 份</text>
</svg>
<figcaption>图 6　写到第 12 个 token 时，每一层手里还留着哪些 k、v。五层窗口各留 4 份，只有第 6 层把 12 份都留着，蓝色的线索就在那里。</figcaption>
</figure>

每一层都有自己的 $k$、$v$，所以两笔账都要一层一层数，再加起来：

- **算几对**：$5 \times 42 + 78 = 288$ 对。6 层都全看是 $6 \times 78 = 468$ 对，现在是它的 61.5%。
- **存几份**：$5 \times 4 + 12 = 32$ 份。原来是 $6 \times 12 = 72$ 份，现在是它的 44.4%。

到了第 6 层，「密码是」又能直接看到第 2 个 token，写出 7。

例子太短，省得不明显。换成真实的规模：Gemma 3 27B（2025）有 62 层，每 5 层窗口接 1 层全看，所以是 52 层窗口、10 层全看，窗口 1024。读满 128K（131,072 个 token）时要存：

$$
\begin{aligned}
\text{每层全看：}\ & 62 \times 131{,}072 \\
&= 8{,}126{,}464\ \text{份} \\[6pt]
\text{混着排：}\ & 10 \times 131{,}072 + 52 \times 1024 \\
&= 1{,}363{,}968\ \text{份}
\end{aligned}
$$

只剩 16.8%。它每层有 16 个 KV 头，每头 128 个数，每个数 2 字节，一份是 $2 \times 16 \times 128 \times 2 = 8192$ B。换算过来，从 66.6 GB 变成 11.2 GB（按公开参数推算）。

看第二行算式：52 层窗口加起来只有 5 万多份，几乎可以忽略，剩下的全是那 10 层全看的。所以这种排法省多少，基本就看全看的层占几分之几；而长度再翻倍，那 10 层照样跟着翻倍。它把账单除以了 6 左右，没有改变账单涨的方式。

## 第七步：换个思路，按内容挑

窗口的毛病在于只看远近，不看内容。回头看第二步的分数：4、2，其余全是 0。如果只留分数最高的 2 个，不管它们在哪里，会怎样？

留下的是第 2 个和第 9 个：

$$
54.598 + 7.389 = 61.987
$$

$$
\begin{aligned}
\text{密码 7：}\ & 54.598 \div 61.987 = 88.1\% \\
\text{房间 3：}\ & 7.389 \div 61.987 = 11.9\%
\end{aligned}
$$

结果是 $(0.881,\ 0.119)$，写出 7。

<figure class="fig">
<svg viewBox="0 0 480 340" role="img" aria-label="只看分数最高的 2 个时的份额，密码 7 拿 88.1%">
<text x="122.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">分数</text><text x="190.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">份额</text><text x="84.0" y="50.0" font-size="15" text-anchor="end" style="fill:var(--muted)">你好</text><text x="122.0" y="50.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="73.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">密码 7</text><text x="122.0" y="73.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">4</text><rect x="190.0" y="60.0" width="180.6" height="16.0" rx="3" style="fill:var(--accent)"/><text x="377.6" y="73.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">88.1%</text><text x="84.0" y="96.0" font-size="15" text-anchor="end" style="fill:var(--muted)">今天</text><text x="122.0" y="96.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="96.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="119.0" font-size="15" text-anchor="end" style="fill:var(--muted)">下雨</text><text x="122.0" y="119.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="119.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="142.0" font-size="15" text-anchor="end" style="fill:var(--muted)">路上</text><text x="122.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="142.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="165.0" font-size="15" text-anchor="end" style="fill:var(--muted)">有点</text><text x="122.0" y="165.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="165.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="188.0" font-size="15" text-anchor="end" style="fill:var(--muted)">堵</text><text x="122.0" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="188.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="211.0" font-size="15" text-anchor="end" style="fill:var(--muted)">我在</text><text x="122.0" y="211.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="211.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="234.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">房间 3</text><text x="122.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="190.0" y="221.0" width="24.4" height="16.0" rx="3" style="fill:var(--warn)"/><text x="221.4" y="234.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">11.9%</text><text x="84.0" y="257.0" font-size="15" text-anchor="end" style="fill:var(--muted)">等你</text><text x="122.0" y="257.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="257.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="280.0" font-size="15" text-anchor="end" style="fill:var(--muted)">对了</text><text x="122.0" y="280.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="280.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="303.0" font-size="15" text-anchor="end" style="fill:var(--muted)">密码是</text><text x="122.0" y="303.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">—</text><text x="190.0" y="303.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没看</text><text x="84.0" y="331.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">写出</text><text x="122.0" y="331.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--accent)">7</text><text x="190.0" y="331.0" font-size="15" text-anchor="start" style="fill:var(--fg)">像 7：0.881　像 3：0.119</text>
</svg>
<figcaption>图 7　只留分数最高的 2 个。远处的线索还在，写出来的还是 7。</figcaption>
</figure>

12 个只看了 2 个，答案一样。这个做法叫 **top-k**：取分数最高的 $k$ 个，这里 $k = 2$。扔掉的那 10 个，全看时合起来也只占 13.9%，对答案没有贡献，所以扔了也不疼。

<details class="pause"><summary>停一下：如果最后问的是「这段话里一共出现了几个数字」，只留 <i>k</i> = 1 个行不行？</summary>

不行。要答对，得同时看见「密码 7」和「房间 3」两个 token，$k = 1$ 只留得下一个，就会少数一个。

所以 $k$ 要够装下所有有用的 token。找一句话，有用的只有一处；数个数、把散在各处的线索合起来，有用的可能有很多处。这类任务最怕漏看，第十二步会看到真实的数字。

</details>

可是这里有个绕圈子的地方：<b>要知道谁的分数最高，得先把 12 个分数都算出来。</b>那不还是全看吗？

## 第八步：先用便宜的分数扫一遍

关键在于，挑人和取内容，可以用两套不同的分数。挑人只要大致知道谁更相关，不用算得很准。

所以给每个 token 另外配一套短得多的 $q$ 和 $k$，专门用来粗筛。打这种便宜分数的小模块叫**索引器**。例子里真正的 $q$、$k$ 有 4 个数，索引用的只有 2 个：「密码是」的索引查询是 $(1.5,\ 0.5)$，「密码 7」的索引键是 $(2,\ 1)$，「房间 3」的是 $(0,\ 2)$（示意）。

$$
\begin{aligned}
\text{密码 7：}\ & 1.5 \times 2 + 0.5 \times 1 = 3.5 \\
\text{房间 3：}\ & 1.5 \times 0 + 0.5 \times 2 = 1
\end{aligned}
$$

其余 10 个最高也只有 0.35。这些分数和真正的 4、2、0 对不上，但前两名是对的，这就够了。

<figure class="fig">
<svg viewBox="0 0 480 288" role="img" aria-label="索引器给 12 个 token 打便宜的分，挑出 2 个再做真正的注意力">
<text x="66.0" y="82.0" font-size="15" text-anchor="end" style="fill:var(--fg)">便宜的</text><text x="66.0" y="102.0" font-size="15" text-anchor="end" style="fill:var(--fg)">分数</text><rect x="82.0" y="118.7" width="20.0" height="3.3" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="92.0" y="111.7" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.15</text><text x="92.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="114.0" y="44.0" width="20.0" height="78.0" rx="2" style="fill:var(--accent)"/><text x="124.0" y="37.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">3.5</text><text x="124.0" y="142.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><rect x="146.0" y="118.7" width="20.0" height="3.3" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="156.0" y="111.7" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.15</text><text x="156.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="178.0" y="115.3" width="20.0" height="6.7" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="188.0" y="108.3" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.3</text><text x="188.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4</text><rect x="210.0" y="119.8" width="20.0" height="2.2" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="220.0" y="112.8" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.1</text><text x="220.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">5</text><rect x="242.0" y="120.5" width="20.0" height="1.5" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="252.0" y="113.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.05</text><text x="252.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">6</text><rect x="274.0" y="115.3" width="20.0" height="6.7" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="284.0" y="108.3" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.3</text><text x="284.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">7</text><rect x="306.0" y="117.5" width="20.0" height="4.5" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="316.0" y="110.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.2</text><text x="316.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><rect x="338.0" y="99.7" width="20.0" height="22.3" rx="2" style="fill:var(--warn)"/><text x="348.0" y="92.7" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--warn)">1</text><text x="348.0" y="142.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">9</text><rect x="370.0" y="118.7" width="20.0" height="3.3" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="380.0" y="111.7" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.15</text><text x="380.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">10</text><rect x="402.0" y="114.2" width="20.0" height="7.8" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="412.0" y="107.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.35</text><text x="412.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">11</text><rect x="434.0" y="120.5" width="20.0" height="1.5" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="444.0" y="113.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="444.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">12</text><line x1="76.0" y1="122.0" x2="460.0" y2="122.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="124.0" y1="150.0" x2="184.0" y2="202.7" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M190.0 208.0 L180.4 205.0 L185.8 198.9 z" style="fill:var(--accent)"/><line x1="348.0" y1="150.0" x2="305.1" y2="201.8" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M300.0 208.0 L302.7 198.4 L309.0 203.6 z" style="fill:var(--warn)"/><text x="245.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">只留 2 个</text><rect x="120.0" y="214.0" width="250.0" height="62.0" rx="8" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="190.0" y="238.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">密码 7</text><text x="300.0" y="238.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">房间 3</text><text x="190.0" y="262.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">88.1%</text><text x="300.0" y="262.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">11.9%</text><text x="108.0" y="240.0" font-size="15" text-anchor="end" style="fill:var(--fg)">真正的</text><text x="108.0" y="260.0" font-size="15" text-anchor="end" style="fill:var(--fg)">注意力</text><line x1="372.0" y1="245.0" x2="404.0" y2="245.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M412.0 245.0 L402.9 249.1 L402.9 240.9 z" style="fill:var(--fg)"/><text x="430.0" y="252.0" font-size="20" text-anchor="middle" font-weight="700" style="fill:var(--accent)">7</text>
</svg>
<figcaption>图 8　上面一排是索引器打的分，每个 token 都打，但很便宜。只有最高的两个进下面的框，用完整的 k、v 再算一遍。</figcaption>
</figure>

挑出来的 2 个，再用完整的 $q$、$k$、$v$ 认真算，得到的就是第七步的 88.1% 和 11.9%。索引器的分数只决定谁进来，不参与最后的份额。

DeepSeek-V3.2（2025）用的就是这个办法，叫 **DSA**（DeepSeek Sparse Attention），每个 token 挑 $k = 2048$ 个。它便宜在哪里？看一对要做几次乘法（按公开参数推算）：

- 索引器：64 个头，每个头 128 个数，$64 \times 128 = 8{,}192$ 次。
- 真正的注意力：128 个头，每个头和存着的潜向量（上一讲的 MLA）打一次分，是 $512 + 64 = 576$ 个数，再取一次内容，是 512 个数：$128 \times (576 + 512) = 139{,}264$ 次。

$139{,}264 \div 8{,}192 = 17$，索引器的一对只要真注意力的 $\tfrac{1}{ 17 }$，而且可以用精度更低的 8 位数来算。

读满 128K 时，一层里全看是 85.9 亿对，全都要认真算。换成 DSA，85.9 亿对只是粗扫，认真算的降到 2.66 亿对，约是原来的 $\tfrac{1}{ 32 }$。两部分合起来，乘法次数约是原来的 $\tfrac{1}{ 11 }$。

这只数了乘法次数，实际省不到这么多。同样用 DSA 的 GLM-5，报告里写的是：长序列上，注意力的计算量降到原来的二分之一到三分之二，128K 时 GPU 的成本大约减半。报告没有解释差在哪里，我们猜，除了乘法，给十几万个分数排名次、把散在各处的 2048 份取出来，也要花时间。DeepSeek 发布 V3.2 的实验版时，把 API 的价格降了一半以上，理由写的就是新模型的服务成本大幅降低。

**再看第二笔账：一份都没省。** 这一次没挑中的 token，下一个 token 可能就要看，所以每一份 $k$、$v$ 都得留着，索引器用的那个短 $k$ 还要另外存。第一笔账省了，第二笔反而多了一点。

## 第九步：索引器怎么学会挑人

索引器要像真注意力那样排名次。最直接的教法是**让它照着抄**：

1. 先不挑，还是全看，算出真注意力的份额。例子里是 75.8%、10.3%，其余各 1.4%。这是标准答案。
2. 把索引器的 12 个分数也过一遍 softmax，得到它自己的份额。
3. 两组份额差多少，就按差的方向改一点索引器，然后重来。

量「两组份额差多少」的那个数叫 **KL 散度**：完全一样时是 0，差得越远越大。它的式子在蒸馏那一讲会一步步推，这里只看效果。

让索引器的 12 个分数都从 0 开始，这时它给每个 token 的份额都是 $1 \div 12 = 8.3\%$。然后一步一步改（为了看清楚，这里直接改那 12 个分数；真实的训练改的是算出它们的矩阵）：

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="索引器的份额随训练步数向真注意力的份额靠拢">
<line x1="62.0" y1="232.0" x2="434.0" y2="232.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="54.0" y="237.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="62.0" y1="184.0" x2="434.0" y2="184.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="54.0" y="189.0" font-size="15" text-anchor="end" style="fill:var(--muted)">20%</text><line x1="62.0" y1="136.0" x2="434.0" y2="136.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="54.0" y="141.0" font-size="15" text-anchor="end" style="fill:var(--muted)">40%</text><line x1="62.0" y1="88.0" x2="434.0" y2="88.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="54.0" y="93.0" font-size="15" text-anchor="end" style="fill:var(--muted)">60%</text><line x1="62.0" y1="40.0" x2="434.0" y2="40.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="54.0" y="45.0" font-size="15" text-anchor="end" style="fill:var(--muted)">80%</text><text x="62.0" y="254.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="186.0" y="254.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">20</text><text x="310.0" y="254.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">40</text><text x="434.0" y="254.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">60</text><text x="434.0" y="276.0" font-size="15" text-anchor="end" style="fill:var(--muted)">训练步数</text><line x1="62.0" y1="50.0" x2="434.0" y2="50.0" style="stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><polyline points="62.0,212.0 68.2,193.7 74.4,167.9 80.6,140.0 86.8,116.1 93.0,98.2 99.2,85.6 105.4,76.7 111.6,70.4 117.8,65.8 124.0,62.4 130.2,59.9 136.4,58.0 142.6,56.6 148.8,55.5 155.0,54.6 161.2,54.0 167.4,53.4 173.6,53.1 179.8,52.7 186.0,52.5 192.2,52.3 198.4,52.2 204.6,52.0 210.8,51.9 217.0,51.8 223.2,51.8 229.4,51.7 235.6,51.6 241.8,51.6 248.0,51.5 254.2,51.4 260.4,51.4 266.6,51.3 272.8,51.3 279.0,51.2 285.2,51.2 291.4,51.1 297.6,51.1 303.8,51.0 310.0,51.0 316.2,51.0 322.4,50.9 328.6,50.9 334.8,50.8 341.0,50.8 347.2,50.7 353.4,50.7 359.6,50.7 365.8,50.6 372.0,50.6 378.2,50.6 384.4,50.5 390.6,50.5 396.8,50.5 403.0,50.5 409.2,50.4 415.4,50.4 421.6,50.4 427.8,50.4 434.0,50.3" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><line x1="62.0" y1="207.4" x2="434.0" y2="207.4" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><polyline points="62.0,212.0 68.2,212.1 74.4,213.4 80.6,215.2 86.8,217.0 93.0,218.3 99.2,219.2 105.4,219.7 111.6,219.9 117.8,220.0 124.0,219.9 130.2,219.7 136.4,219.5 142.6,219.1 148.8,218.8 155.0,218.4 161.2,218.0 167.4,217.5 173.6,217.1 179.8,216.6 186.0,216.2 192.2,215.8 198.4,215.3 204.6,214.9 210.8,214.5 217.0,214.1 223.2,213.7 229.4,213.4 235.6,213.0 241.8,212.7 248.0,212.4 254.2,212.1 260.4,211.8 266.6,211.6 272.8,211.3 279.0,211.1 285.2,210.9 291.4,210.7 297.6,210.5 303.8,210.3 310.0,210.1 316.2,209.9 322.4,209.8 328.6,209.6 334.8,209.5 341.0,209.4 347.2,209.3 353.4,209.2 359.6,209.0 365.8,208.9 372.0,208.9 378.2,208.8 384.4,208.7 390.6,208.6 396.8,208.5 403.0,208.5 409.2,208.4 415.4,208.3 421.6,208.3 427.8,208.2 434.0,208.2" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><text x="300.0" y="33.0" font-size="15" text-anchor="start" style="fill:var(--accent)">标准答案 75.8%</text><text x="300.0" y="198.4" font-size="15" text-anchor="start" style="fill:var(--warn)">标准答案 10.3%</text><text x="190.0" y="76.0" font-size="15" text-anchor="start" style="fill:var(--accent)">给「密码 7」的份额</text><text x="117.8" y="177.0" font-size="15" text-anchor="start" style="fill:var(--warn)">给「房间 3」的份额</text>
</svg>
<figcaption>图 9　虚线是真注意力算出的份额，实线是索引器自己的份额。一开始 12 个 token 各 8.3%，60 步之后，两条实线都贴住了虚线。</figcaption>
</figure>

60 步之后，它给「密码 7」的份额是 75.7%，和标准答案 75.8% 几乎重合。橙线先往下掉再升回来，是因为份额的总和固定是 100%：一开始「密码 7」涨得最快，把别人都压低了，后面才慢慢补上。更要紧的是名次：「密码 7」从第 1 步起就排在最前面。挑人只看名次，所以不用等到份额完全对上。

DeepSeek-V3.2 是这样训的，分两段：

- **先只训索引器。** 模型的其他参数全部冻住，注意力照常全看，索引器在旁边学着抄。只用了 1000 步，2.1 B 个 token（1 B 是 10 亿）。
- **再打开挑选，一起训。** 从这时起每个 token 只看挑出来的 2048 个，模型去适应「看不全」，索引器继续抄。15,000 步，943.7 B 个 token。

第二段是不是必要？GLM 团队在一个小一些的模型上比过，用的是 RULER，一套专门考长文本的题，这里看 128K 长度的得分：原来的模型 79.21；只做第一段，71.35；两段都做完，只比原来低 0.35。

如果索引器看走了眼，把线索排在了第 2048 名之后，后面的注意力再准也没用，因为它根本没见到这个 token。$k$ 取得大一些，就是给索引器留出看错的余地。实验 04 会让你给索引器加上误差，看看 $k$ 要多大才保险。

## 第十步：先合并，再挑

按内容挑，还剩两个问题：索引器自己仍要把全部 token 扫一遍；每一份 $k$、$v$ 仍要存着。长度到了一百万，这两样又成了大头。

DeepSeek-V4（2026）的办法是在挑之前先**合并**：每 $m$ 个相邻的 token 合成一份 $k$、$v$。取 $m = 4$，最近的 4 个不合并：

<figure class="fig">
<svg viewBox="0 0 480 234" role="img" aria-label="前 8 个 token 每 4 个合成一份，最近 4 个原样留着，存 6 份">
<rect x="67.0" y="69.2" width="20.0" height="0.8" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="77.0" y="63.2" font-size="13.5" text-anchor="middle" style="fill:var(--muted)">1.7%</text><rect x="62.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--muted);fill-opacity:0.55"/><text x="77.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><rect x="101.0" y="26.4" width="20.0" height="43.6" rx="2" style="fill:var(--accent)"/><text x="111.0" y="20.4" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">94.8%</text><rect x="96.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--accent)"/><text x="111.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">2</text><rect x="135.0" y="69.2" width="20.0" height="0.8" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="145.0" y="63.2" font-size="13.5" text-anchor="middle" style="fill:var(--muted)">1.7%</text><rect x="130.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--muted);fill-opacity:0.55"/><text x="145.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3</text><rect x="169.0" y="69.2" width="20.0" height="0.8" rx="2" style="fill:var(--muted);fill-opacity:0.6"/><text x="179.0" y="63.2" font-size="13.5" text-anchor="middle" style="fill:var(--muted)">1.7%</text><rect x="164.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--muted);fill-opacity:0.55"/><text x="179.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">4</text><rect x="198.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--muted);fill-opacity:0.55"/><text x="213.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">5</text><rect x="232.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--muted);fill-opacity:0.55"/><text x="247.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">6</text><rect x="266.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--muted);fill-opacity:0.55"/><text x="281.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">7</text><rect x="300.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--muted);fill-opacity:0.55"/><text x="315.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">8</text><rect x="334.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--warn)"/><text x="349.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">9</text><rect x="368.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.55"/><text x="383.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">10</text><rect x="402.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.55"/><text x="417.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">11</text><rect x="436.0" y="78.0" width="30.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.55"/><text x="451.0" y="98" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">12</text><text x="52.0" y="97.0" font-size="15" text-anchor="end" style="fill:var(--muted)">token</text><text x="52.0" y="56.0" font-size="15" text-anchor="end" style="fill:var(--muted)">权重</text><line x1="77.0" y1="108.0" x2="113.0" y2="161.0" style="stroke:var(--accent);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><line x1="111.0" y1="108.0" x2="123.0" y2="161.0" style="stroke:var(--accent);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><line x1="145.0" y1="108.0" x2="133.0" y2="161.0" style="stroke:var(--accent);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><line x1="179.0" y1="108.0" x2="143.0" y2="161.0" style="stroke:var(--accent);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><rect x="94.0" y="164.0" width="68.0" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.85"/><text x="128.0" y="184" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">第 1 块</text><line x1="213.0" y1="108.0" x2="249.0" y2="161.0" style="stroke:var(--muted);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><line x1="247.0" y1="108.0" x2="259.0" y2="161.0" style="stroke:var(--muted);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><line x1="281.0" y1="108.0" x2="269.0" y2="161.0" style="stroke:var(--muted);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><line x1="315.0" y1="108.0" x2="279.0" y2="161.0" style="stroke:var(--muted);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><rect x="230.0" y="164.0" width="68.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.45"/><text x="264.0" y="184" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第 2 块</text><line x1="349.0" y1="108.0" x2="349.0" y2="161.0" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><rect x="334.0" y="164.0" width="30.0" height="28.0" rx="4" style="fill:var(--warn)"/><text x="349.0" y="184" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">9</text><line x1="383.0" y1="108.0" x2="383.0" y2="161.0" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><rect x="368.0" y="164.0" width="30.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.55"/><text x="383.0" y="184" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">10</text><line x1="417.0" y1="108.0" x2="417.0" y2="161.0" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><rect x="402.0" y="164.0" width="30.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.55"/><text x="417.0" y="184" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">11</text><line x1="451.0" y1="108.0" x2="451.0" y2="161.0" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.8;fill:none"/><rect x="436.0" y="164.0" width="30.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.55"/><text x="451.0" y="184" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">12</text><text x="52.0" y="183.0" font-size="15" text-anchor="end" style="fill:var(--muted)">存</text><text x="128.0" y="220.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">分数 3.79，挑中</text><text x="264.0" y="220.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">分数 0，不看</text><text x="400.0" y="220.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">窗口，原样留着</text>
</svg>
<figcaption>图 10　前 8 个 token 每 4 个合成 1 份，最近 4 个不合并，12 份变成 6 份。柱子是合并时的权重：「密码 7」占了 94.8%。</figcaption>
</figure>

第 12 个 token 面前有 2 块加 4 个，一共 6 份，原来是 12 份。索引器也只要给 2 块打分，不用给 8 个 token 打分。假设每次只挑 $k = 1$ 块，它认真看的就是 $1 + 4 = 5$ 份。

### 怎么合：不能平均

第 1 块里有「你好」「密码 7」「今天」「下雨」。先试最简单的，四个取平均。「密码 7」的 $k$ 前两个数是 2 和 2，另外三个都是 0，所以平均之后是 $2 \div 4 = 0.5$ 和 $0.5$：

$$
\begin{aligned}
s &= (2 \times 0.5 + 2 \times 0.5) \div 2 = 1 \\
v &= (1,\ 0) \div 4 = (0.25,\ 0)
\end{aligned}
$$

线索的分数从 4 掉到 1，内容也只剩四分之一。和窗口里的 4 个放在一起，$e^1 = 2.718$，总和是 $2.718 + 7.389 + 3 = 13.107$，这一块分到 20.7%：

$$
\begin{aligned}
\text{像 7：}\ & 0.207 \times 0.25 = 0.052 \\
\text{像 3：}\ & 7.389 \div 13.107 = 0.564
\end{aligned}
$$

写出 3，又错了。线索没有扔掉，但是被三个无关的词冲淡了。

所以合并的时候要分轻重。给每个 token 再打一个「合并分」，过一遍 softmax 当权重。这个打分也是训练出来的，学好以后「密码 7」的合并分高，比如四个分别是 0、4、0、0（示意）。$e^4 = 54.598$，总和 $54.598 + 3 = 57.598$，权重是 94.8% 和三个 1.7%。重新合并，$k$ 的前两个数都是 $2 \times 0.948 = 1.896$：

$$
\begin{aligned}
s &= (2 \times 1.896 + 2 \times 1.896) \div 2 \\
&= 3.792 \\[4pt]
v &= (0.948,\ 0)
\end{aligned}
$$

第 2 块全是无关的词，分数是 0，索引器挑中的是第 1 块。$e^{ 3.792 } = 44.330$，加上窗口里的 4 个，总和是 $44.330 + 7.389 + 3 = 54.719$，第 1 块分到 81.0%：

$$
\begin{aligned}
\text{像 7：}\ & 0.810 \times 0.948 = 0.768 \\
\text{像 3：}\ & 7.389 \div 54.719 = 0.135
\end{aligned}
$$

写出 7。

（DeepSeek-V4 的合并比这里细：$k$、$v$ 里的每一个数各有一套权重，相邻两块取材的范围还会重叠一块。道理一样。）

### 为什么还要留一个小窗口

那 4 个没合并的不能省，有两个原因。第一，一个块要凑齐才能合，而且块里会有比自己靠后的 token，所以每个 token 都不许看自己所在的那一块。第 9 到第 12 个正好是「密码是」自己的块，没有窗口，它连前一个词都看不见。第二，越近的词越常用得上，合并会抹掉细节，近处的最好原样留着。

<details class="pause"><summary>停一下：把小窗口去掉，第 12 个 token 会写出什么？</summary>

「房间 3」在它自己的块里，看不见了。只剩挑中的第 1 块，份额是 100%，结果是 $(0.948,\ 0)$，写出 7。

这一问恰好还答得对，但如果问的是「房间是几」，线索就在自己的块里，没有窗口就一定找不到。

</details>

把五种看法摆在一起：

<figure class="fig">
<svg viewBox="0 0 480 220" role="img" aria-label="五种办法下最后一个 token 的输出对比">
<text x="112.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">像 7</text><text x="270.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">像 3</text><text x="432.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">写出</text><text x="100.0" y="52.0" font-size="15" text-anchor="end" style="fill:var(--fg)">全看</text><rect x="112.0" y="37.0" width="75.8" height="21.0" rx="3" style="fill:var(--accent)"/><text x="193.8" y="53.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.758</text><rect x="270.0" y="37.0" width="10.3" height="21.0" rx="3" style="fill:var(--warn)"/><text x="286.3" y="53.0" font-size="15" text-anchor="start" style="fill:var(--warn)">0.103</text><text x="432.0" y="54.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--accent)">7</text><text x="100.0" y="88.0" font-size="15" text-anchor="end" style="fill:var(--fg)">窗口 4</text><rect x="112.0" y="73.0" width="0.8" height="21.0" rx="3" style="fill:var(--accent)"/><text x="119.0" y="89.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0</text><rect x="270.0" y="73.0" width="71.1" height="21.0" rx="3" style="fill:var(--warn)"/><text x="347.1" y="89.0" font-size="15" text-anchor="start" style="fill:var(--warn)">0.711</text><text x="432.0" y="90.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--warn)">3</text><text x="100.0" y="124.0" font-size="15" text-anchor="end" style="fill:var(--fg)">挑 2 个</text><rect x="112.0" y="109.0" width="88.1" height="21.0" rx="3" style="fill:var(--accent)"/><text x="206.1" y="125.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.881</text><rect x="270.0" y="109.0" width="11.9" height="21.0" rx="3" style="fill:var(--warn)"/><text x="287.9" y="125.0" font-size="15" text-anchor="start" style="fill:var(--warn)">0.119</text><text x="432.0" y="126.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--accent)">7</text><text x="100.0" y="160.0" font-size="15" text-anchor="end" style="fill:var(--fg)">平均合并</text><rect x="112.0" y="145.0" width="5.2" height="21.0" rx="3" style="fill:var(--accent)"/><text x="123.2" y="161.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.052</text><rect x="270.0" y="145.0" width="56.4" height="21.0" rx="3" style="fill:var(--warn)"/><text x="332.4" y="161.0" font-size="15" text-anchor="start" style="fill:var(--warn)">0.564</text><text x="432.0" y="162.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--warn)">3</text><text x="100.0" y="196.0" font-size="15" text-anchor="end" style="fill:var(--fg)">学好的合并</text><rect x="112.0" y="181.0" width="76.8" height="21.0" rx="3" style="fill:var(--accent)"/><text x="194.8" y="197.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.768</text><rect x="270.0" y="181.0" width="13.5" height="21.0" rx="3" style="fill:var(--warn)"/><text x="289.5" y="197.0" font-size="15" text-anchor="start" style="fill:var(--warn)">0.135</text><text x="432.0" y="198.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--accent)">7</text>
</svg>
<figcaption>图 11　同一个问题，五种看法各写出什么。蓝条比橙条长就写 7，反过来写 3。</figcaption>
</figure>

| 办法 | 最后一个认真看几份 | 12 个 token 一共算几对 | 存几份 |
| --- | --- | --- | --- |
| 全看 | 12 | 78 | 12 |
| 窗口 4 | 4 | 42 | 4 |
| 挑 2 个 | 2 | 23 | 12 |
| 合并再挑 | 5 | 50 | 6 |

（后两种的索引器另外要粗扫，没有算在里面。例子只有 12 个 token，「合并再挑」的窗口占了大头，所以显不出它的好处，长了才看得见。）

## 第十一步：放到一百万

DeepSeek-V4-Flash 有 43 层，每一层都带一个 128 的小窗口。除了窗口，各层对远处的看法有三种：

- 最前面 2 层：只有窗口。
- 另外 21 层叫 **CSA**：每 4 个合成 1 份，再从里面挑 512 份。
- 另外 20 层叫 **HCA**：每 128 个合成 1 份，不挑，全看。它和 CSA 一层隔一层地排。

HCA 压得很狠，细节都没了，但份数少到可以一份不落地全看，不怕索引器挑错。CSA 看得细，但只看挑中的。两种正好互补（这是从设计上推出来的，报告只说混着用）。

代入 $n = 1{,}048{,}576$。CSA 每层是 $n \div 4 = 262{,}144$ 份，HCA 每层是 $n \div 128 = 8{,}192$ 份，都再加窗口的 128 份：

$$
\begin{aligned}
\text{CSA：}\ & 21 \times (262{,}144 + 128) \\
&= 5{,}507{,}712 \\[4pt]
\text{HCA：}\ & 20 \times (8{,}192 + 128) \\
&= 166{,}400 \\[4pt]
\text{窗口：}\ & 2 \times 128 = 256 \\[4pt]
\text{合计：}\ & 5{,}674{,}368\ \text{份}
\end{aligned}
$$

43 层都全看是 $43 \times 1{,}048{,}576 = 45{,}088{,}768$ 份，现在是它的 12.6%。最后一个 token 认真看的更少：CSA 层只看 $512 + 128 = 640$ 份，HCA 层看 $8{,}192 + 128 = 8{,}320$ 份，全看的话每层都是 104 万多份。

份数之外，它的每一份也比常见的小（那是上一讲的事）。两样乘起来，报告给的数字是：一百万上下文时，KV cache 约是一种常见配置（每层 8 个 KV 头、每头 128 个数、每个数 16 位）的 2%。和自家上一代 V3.2 比，V4-Pro 每写一个 token 的运算量是 27%，KV cache 是 10%。

把几个公开模型放在一张图里，都按 128K 算，和「同一个模型、每层都全看」比：

<figure class="fig">
<svg viewBox="0 0 480 278" role="img" aria-label="七个公开模型在 128K 长度时认真看的份数和存下来的份数占全看的比例">
<text x="178.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">认真看的</text><text x="334.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">存下来的</text><text x="166.0" y="52.0" font-size="15" text-anchor="end" style="fill:var(--fg)">Gemma 3 27B</text><rect x="178.0" y="37.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="37.0" width="15.1" height="20.0" rx="3" style="fill:var(--accent)"/><text x="275.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--accent)">16.8%</text><rect x="334.0" y="37.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="334.0" y="37.0" width="15.1" height="20.0" rx="3" style="fill:var(--ok)"/><text x="431.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--ok)">16.8%</text><text x="166.0" y="86.0" font-size="15" text-anchor="end" style="fill:var(--fg)">gpt-oss-120b</text><rect x="178.0" y="71.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="71.0" width="45.0" height="20.0" rx="3" style="fill:var(--accent)"/><text x="275.0" y="87.0" font-size="15" text-anchor="start" style="fill:var(--accent)">50.0%</text><rect x="334.0" y="71.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="334.0" y="71.0" width="45.0" height="20.0" rx="3" style="fill:var(--ok)"/><text x="431.0" y="87.0" font-size="15" text-anchor="start" style="fill:var(--ok)">50.0%</text><text x="166.0" y="120.0" font-size="15" text-anchor="end" style="fill:var(--fg)">MiMo-V2-Flash</text><rect x="178.0" y="105.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="105.0" width="16.9" height="20.0" rx="3" style="fill:var(--accent)"/><text x="275.0" y="121.0" font-size="15" text-anchor="start" style="fill:var(--accent)">18.8%</text><rect x="334.0" y="105.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="334.0" y="105.0" width="16.9" height="20.0" rx="3" style="fill:var(--ok)"/><text x="431.0" y="121.0" font-size="15" text-anchor="start" style="fill:var(--ok)">18.8%</text><text x="166.0" y="154.0" font-size="15" text-anchor="end" style="fill:var(--fg)">DeepSeek-V3.2</text><rect x="178.0" y="139.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="139.0" width="1.4" height="20.0" rx="3" style="fill:var(--accent)"/><text x="275.0" y="155.0" font-size="15" text-anchor="start" style="fill:var(--accent)">1.6%</text><rect x="334.0" y="139.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="334.0" y="139.0" width="90.0" height="20.0" rx="3" style="fill:var(--ok)"/><text x="431.0" y="155.0" font-size="15" text-anchor="start" style="fill:var(--ok)">100%</text><text x="166.0" y="188.0" font-size="15" text-anchor="end" style="fill:var(--fg)">GLM-5</text><rect x="178.0" y="173.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="173.0" width="1.4" height="20.0" rx="3" style="fill:var(--accent)"/><text x="275.0" y="189.0" font-size="15" text-anchor="start" style="fill:var(--accent)">1.6%</text><rect x="334.0" y="173.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="334.0" y="173.0" width="90.0" height="20.0" rx="3" style="fill:var(--ok)"/><text x="431.0" y="189.0" font-size="15" text-anchor="start" style="fill:var(--ok)">100%</text><text x="166.0" y="222.0" font-size="15" text-anchor="end" style="fill:var(--fg)">DeepSeek-V4-Flash</text><rect x="178.0" y="207.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="207.0" width="0.8" height="20.0" rx="3" style="fill:var(--accent)"/><text x="275.0" y="223.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.7%</text><rect x="334.0" y="207.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="334.0" y="207.0" width="11.4" height="20.0" rx="3" style="fill:var(--ok)"/><text x="431.0" y="223.0" font-size="15" text-anchor="start" style="fill:var(--ok)">12.7%</text><text x="166.0" y="256.0" font-size="15" text-anchor="end" style="fill:var(--fg)">DeepSeek-V4-Pro</text><rect x="178.0" y="241.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="241.0" width="0.8" height="20.0" rx="3" style="fill:var(--accent)"/><text x="275.0" y="257.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.9%</text><rect x="334.0" y="241.0" width="90.0" height="20.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="334.0" y="241.0" width="11.5" height="20.0" rx="3" style="fill:var(--ok)"/><text x="431.0" y="257.0" font-size="15" text-anchor="start" style="fill:var(--ok)">12.8%</text>
</svg>
<figcaption>图 12　长度 128K 时，和「每层都全看」相比还剩多少。空框是 100%。看蓝条和绿条：有的两样一起省，有的只省了一样。</figcaption>
</figure>

- **Gemma 3 27B、gpt-oss-120b、MiMo-V2-Flash**：窗口和全看混着排，窗口分别是 1024、128、128，全看的层分别占 10/62、18/36、9/48。看多少就存多少，两笔账一起省，省的倍数由全看的层数决定。
- **DeepSeek-V3.2、GLM-5**：每层都挑 2048 个。认真看的只剩 1.6%，存的一份没少。蓝条没有算索引器的粗扫。
- **DeepSeek-V4 两个型号**：先合并再挑。看的不到 1%，存的也只剩一成多。

（图里数的是份数，从各模型公开的配置推算，没有算每一份的大小。）

2026 年 9 月的 DeepSeek-V4.1-Flash 又往前走了一步：相邻的几层共用同一套 $k$、$v$，有的层连挑选的结果也共用，HCA 则拿掉了。token 之间的合并反而轻了：前半的层每 2 个合成 1 份，后半的层不合并。大概是因为层与层之间已经省下了很多（这是我们的推断，报告没有解释）。

## 第十二步：代价在哪里，什么任务最怕漏看

少看了这么多，模型变笨了吗？要看考什么。

MiniMax 在做 M2（2025）时认真试过窗口和全看混排。同样的规模，一个每层都全看，一个混用窗口，预训练阶段的得分是：

| 考什么 | 全看 | 混用窗口 |
| --- | --- | --- |
| 各科知识（MMLU） | 85.5 | 85.6 |
| 数学题（MATH） | 60.3 | 60.3 |
| 找藏在文中的几句话，32K | 99.0 | 99.0 |
| 找藏在文中的几句话，128K | 99.0 | 93.0 |
| 找出现最多的词，32K | 99.0 | 99.0 |
| 找出现最多的词，128K | 90.0 | 72.0 |

前两行和两个 32K 的行都看不出差别，掉分的是两个 128K 的行。掉得最多的是最后一行：数词频要把整篇从头看到尾，一处都不能漏。混排的模型里也留着全看的部分，去远处的路没有断，只是窄了：原来处处都能到远处拿东西，现在只有一部分能。找几句话还勉强够用，要把每一处都数到就不够了。（报告的解释是，混用窗口以后看得到的范围不够，所以长的受影响大，短的几乎不受影响；至于数词频为什么比找几句话掉得多，上面的说法是我们自己的理解。）

没列进表的还有一类也掉得多：把一本语法书放进上下文，让模型现学着翻译，从 60.0 掉到 45.0。MiniMax 试过调整窗口层的比例等好几种办法，最后的决定是，M2 每一层都全看。

Gemma 3 的报告里也有类似的迹象：窗口层和全看层的比例一直加到 7 比 1，困惑度（上一讲提过，预测下一个 token 有多拿不准）几乎没变。困惑度是对每个 token 取平均，而大多数 token 靠附近几个词就能猜到，少数要到远处找线索的 token，在平均数里看不出来（后半句是我们的解释，报告没有这样分析）。

GLM 团队在一个 9B 的模型上，把已经训好的全看层隔一层换成窗口层（窗口 4096），再接着训 190 B 个 token（训练时上下文是 64K）。RULER 在 128K 长度的得分从 75.28 掉到 44.93，低了 30.35 分。还是换掉一半的层，但先试出换哪几层影响小，就只低 5.69 分。换成按内容挑的 DSA，在另一个模型上只差 0.35 分。GLM-5 用的就是 DSA。

也有相反的结果。MiMo-V2-Flash 每 5 层窗口配 1 层全看，窗口只有 128，还加了第四步说的那一项。他们用一个 32B 的模型做过对照，这种排法在四项长文本测试上都不比全看差：RULER 32K 都是 89.4，考「线索和问题用词不一样」的 NoLiMa 是 51.2 对 49.7。把窗口放大到 512，四项里反而有三项比全看差，其中 RULER 掉到 84.7，NoLiMa 掉到 38.5。他们的猜测是：窗口很小，窗口层就老老实实只管近处，远处全交给全看的层，分工更清楚。

所以没有一个「窗口会让模型变笨」的简单结论。能说准的是两条：

- 平常的考试常常看不出问题，或者只差两三分。要用长文本里找线索、数个数、把几处信息合起来的题去试，而且要考到模型真正会用的长度。MiniMax 的表里，32K 看不出差别，128K 才看得出来；MiMo 的对照模型只训到 32K，更长会怎样，那张表没有回答。
- 总得给远处的内容留一条路：隔几层全看一次，或者能按内容挑回来。

怎么训可能也有关系，但还说不准。GLM 和 MiniMax 都是拿全看的模型半路改成窗口，再接着训，长文本的分掉了；MiMo 从头就按窗口训，窗口 128 的没有掉。可是同样从头训、窗口 512 的，照样掉了三项。几家的模型、窗口、训练和考试的长度也都不一样，分不清是哪一样在起作用。

## 实验里讲了什么

1. **数格子。** 拖长度、窗口、$k$，切换五种办法，看 78 怎么变成 42，再看要存几份。
2. **传话。** 把线索放到任意位置，拖窗口和层数，看够不够得到，传到时还剩多少，几层时最多。
3. **改分数。** 直接拖 12 个分数，比较全看、窗口、挑 $k$ 个各写出什么。
4. **索引器看走眼。** 给便宜的分数加误差，看 $k$ 要多大，才不会漏掉要紧的 token。
5. **真实的账本。** 选公开模型，把长度拖到一百万，看两笔账和 KV cache 的大小。
6. **先合并再挑。** 改合并的大小和权重，看线索什么时候会被冲淡。

## 和前后两讲的关系

上一讲把每一份 $k$、$v$ 压小，这一讲减少份数和对数。两边互不妨碍，倍数可以相乘，DeepSeek-V4 就是两样都做。上下文窗口那一讲会从另一头看同一件事：长度有限、越长越贵时，Agent 该把什么留在里面。

这一讲的办法都还留着旧 token 的底稿，全留、留一部分，或者合并着留。下一讲讲更彻底的一种：不留底稿，只维护一个固定大小的本子，读多长都不变大。

## 延伸阅读

- Jiang et al., *Mistral 7B* (2023)，滑动窗口与循环缓存在第 2 节
- Gemma Team, *Gemma 3 Technical Report* (2025)，窗口与全看的比例在 5.2 节
- DeepSeek-AI, *DeepSeek-V3.2* (2025)，DSA 在 2.1 节
- DeepSeek-AI, *DeepSeek-V4* (2026)，CSA 与 HCA 在 2.3 节
- GLM Team, *GLM-5* (2026)，DSA 与几种省法的对照在 2.1 节
- MiniMax, *MiniMax-M2* (2026)，为什么仍用全看在 2.2.2 节
- Dao et al., *FlashAttention* (2022)
