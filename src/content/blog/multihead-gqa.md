---
title: "多头注意力与 GQA：为什么要分成几十个头，又为什么让头共享 K、V"
description: "一个头只能给出一组份额，听不清两条线索。沿用注意力一讲的四个 token，把第二个头从头到尾手算一遍，再拼接、乘 W_O、加回去；数清楚为什么切成几个头参数一个不多；然后看写字时要存下来的 k、v 有多少，两个头怎么共用一组，最后用 Llama 的公开参数和 GQA 论文的实测，算省了多少、差了多少。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Transformer", "多头注意力", "GQA", "MQA", "KV cache"]
lab: /labs/multihead-gqa/
series: ai-mastery
order: 7
---

<!-- 本文由 labs-src/multihead-gqa/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

注意力一讲里的那一个头，只能给每个词算出一组份额，听清一条线索。多头注意力让几个头各算一组、各找各的线索，再把结果拼起来，乘一个矩阵 $W_O$，加回原来的向量；参数和只用一个头时一样多。模型写字时，每个头的 $k$、$v$ 都要存在显存里，每写一个 token 就要全部读一遍，又占地方又慢。所以现在的大模型常让几个查询头共用一组 $k$、$v$，这叫**分组查询注意力**（Grouped-Query Attention，GQA）：问题还是各问各的，要存的东西少了几倍。

## 第一步：先看一个头做了什么

沿用注意力一讲的小例子。句子只有 4 个 token：粮油、店、买了、小米。我们只看「小米」这一个词，它在那一讲里做了四件事：

1. 用 $W_Q$ 把自己的向量 $x$ 变成查询 $q = (1.0,\ -0.6)$，去问「我是哪种小米」。
2. 和每个词的键 $k$ 做点积，得到分数 $1.6$、$0.48$、$0.08$、$1.0$。
3. 分数除以 $\sqrt{2}$，过 softmax，变成加起来等于 100% 的份额。
4. 按份额把每个词的值 $v$ 加起来，得到 $(0.236,\ 1.157)$，再加回自己身上。

<figure class="fig">
<svg viewBox="0 0 480 190" role="img" aria-label="一个头里小米分给四个词的份额">
<path d="M398 146 C 319.5 -10.0, 150.5 -10.0, 66 146" style="stroke:var(--accent);stroke-width:9.2;stroke-opacity:0.55;fill:none"/><text x="54.0" y="137.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">40.8%</text><path d="M398 146 C 348.5 31.7, 237.5 31.7, 182 146" style="stroke:var(--accent);stroke-width:4.7;stroke-opacity:0.55;fill:none"/><text x="170.0" y="137.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">18.5%</text><path d="M398 146 C 376.0 71.2, 320.0 71.2, 292 146" style="stroke:var(--accent);stroke-width:3.8;stroke-opacity:0.55;fill:none"/><text x="280.0" y="137.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">13.9%</text><path d="M414 146 C 418 102, 462 104, 431 146" style="stroke:var(--accent);stroke-width:6.3;stroke-opacity:0.55;fill:none"/><text x="444.0" y="102.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">26.7%</text><rect x="32" y="146" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.2"/><text x="66.0" y="168.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">粮油</text><rect x="148" y="146" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.2"/><text x="182.0" y="168.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">店</text><rect x="258" y="146" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.2"/><text x="292.0" y="168.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">买了</text><rect x="370" y="146" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><text x="404.0" y="168.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">小米</text>
</svg>
<figcaption>图 1　注意力一讲那个头的结果。「小米」看每个词（也看自己），线越粗，分到的份额越大。</figcaption>
</figure>

$W_Q$、$W_K$、$W_V$ 三个矩阵，加上「打分、变份额、按份额相加」这一套流程，合起来叫一个**头**（head）。图 1 这个头把最大的一份给了「粮油」，因为「粮油」最能说明这是哪种小米。

（上一讲的 RoPE 会在打分之前把 $q$、$k$ 按位置转一下。这一讲只看多头这一件事，小例子和注意力一讲一样先不转。真实模型里每个头各自转自己的 $q$、$k$，其余步骤不变。）

## 第二步：一组份额不够用

「小米」想知道的不止一件事。除了「我是哪种小米」，它还想知道「有没有动作作用在我身上」。前面有「买了」，说明这里的小米是一件买来的商品，不是地里的庄稼，也不是一家公司。要听清这一点，就得把大份额给「买了」，可图 1 里「买了」只有 13.9%。

能不能把「买了」的份额调大？可以，但四个份额加起来必须是 100%。假设「买了」涨到 60%，另外三个词只剩 40% 可分。按它们原来的比例（40.8、18.5、26.7，合计 86.0）分，「粮油」分到：

$$
\frac{40.8}{86.0} \times 40\% = 19.0\%
$$

从 40.8% 掉到 19.0%。听清了「买了」，就听不清「粮油」了。

办法是**再来一个头**。它有自己的 $W_Q$、$W_K$、$W_V$，算出自己的一组份额，加起来也是 100%，和第一个头互不影响。

## 第三步：给向量多加两个数

先准备数据。原来每个向量只有 2 个数：像手机、像粮食。「是不是动作」「是不是商品」没有地方记。真实模型的向量有上千个数，记得下很多种意思；我们也加两个，变成 4 个数（和前两个一样，都是示意）：

| token | 像手机 | 像粮食 | 像动作 | 像商品 |
| --- | --- | --- | --- | --- |
| 粮油 | $0$ | $1$ | $0$ | $1$ |
| 店 | $0.4$ | $0.2$ | $0$ | $0$ |
| 买了 | $0.2$ | $0$ | $1$ | $0$ |
| 小米 | $0.5$ | $0.5$ | $0$ | $0.5$ |

前两列就是原来的数，一个没动。后两列里，「买了」是动作；「粮油」是商品；「小米」的「像商品」填 0.5，因为只看这个词本身，它可能是商品，也可能是庄稼或者公司名。

图 1 那个头，从这里起叫**头 1**，它的三个矩阵照旧。只是 $x$ 现在有 4 个数，矩阵的每一行也得有 4 个数才能和它相乘，所以右边补两列 0：

$$
W_Q^{(1)} = \begin{pmatrix} 1 & 1 & 0 & 0 \\ 0 & -1.2 & 0 & 0 \end{pmatrix}
$$

$$
W_K^{(1)} = \begin{pmatrix} 1 & 1 & 0 & 0 \\ 1 & -1 & 0 & 0 \end{pmatrix}
$$

$$
W_V^{(1)} = \begin{pmatrix} 1 & 0 & 0 & 0 \\ 0 & 2 & 0 & 0 \end{pmatrix}
$$

右上角的 $(1)$ 表示「第 1 个头的」，不是乘方。补的两列是 0，乘出来也是 0，所以算出的 $q$、$k$、$v$ 和原来一模一样。拿 $q$ 的第 1 个数验算：

$$
\begin{aligned}
& 1 \times 0.5 + 1 \times 0.5 + 0 \times 0 + 0 \times 0.5 \\
&= 0.5 + 0.5 + 0 + 0 = 1.0
\end{aligned}
$$

于是图 1 的份额不变，头 1 的输出也不变。把一个头的输出记作 $o$：

$$
o^{(1)} = (0.236,\ 1.157)
$$

## 第四步：第二个头，问另一个问题

头 2 有自己的三个矩阵。它们也是示意的，挑成能手算的样子；真实模型里，所有头的矩阵都是训练出来的：

$$
W_Q^{(2)} = \begin{pmatrix} 1 & 1 & 0 & 2 \\ 0 & 0 & 0 & -2 \end{pmatrix}
$$

$$
W_K^{(2)} = \begin{pmatrix} 0 & 0 & 1 & 0 \\ 0 & 0 & 0 & 0.5 \end{pmatrix}
$$

$$
W_V^{(2)} = \begin{pmatrix} 0 & 0 & 1 & 0 \\ 0 & 0 & 0 & 1 \end{pmatrix}
$$

**先算「小米」的查询。** $x = (0.5,\ 0.5,\ 0,\ 0.5)$。$W_Q^{(2)}$ 的第 1 行 $(1,\ 1,\ 0,\ 2)$ 和 $x$ 对应相乘再相加：

$$
\begin{aligned}
& 1 \times 0.5 + 1 \times 0.5 + 0 \times 0 + 2 \times 0.5 \\
&= 0.5 + 0.5 + 0 + 1 = 2
\end{aligned}
$$

第 2 行 $(0,\ 0,\ 0,\ -2)$ 只碰到最后一个数：$-2 \times 0.5 = -1$。所以：

$$
q^{(2)} = (2,\ -1)
$$

**再算每个词的键。** $W_K^{(2)}$ 的第 1 行 $(0,\ 0,\ 1,\ 0)$ 取出 $x$ 的第 3 个数「像动作」，第 2 行 $(0,\ 0,\ 0,\ 0.5)$ 取第 4 个数「像商品」的一半：

| token | $x$ | 第 1 个数：$x_3$ | 第 2 个数：$0.5\,x_4$ | $k^{(2)}$ |
| --- | --- | --- | --- | --- |
| 粮油 | $(0,\ 1,\ 0,\ 1)$ | $0$ | $0.5 \times 1 = 0.5$ | $(0,\ 0.5)$ |
| 店 | $(0.4,\ 0.2,\ 0,\ 0)$ | $0$ | $0.5 \times 0 = 0$ | $(0,\ 0)$ |
| 买了 | $(0.2,\ 0,\ 1,\ 0)$ | $1$ | $0.5 \times 0 = 0$ | $(1,\ 0)$ |
| 小米 | $(0.5,\ 0.5,\ 0,\ 0.5)$ | $0$ | $0.5 \times 0.5 = 0.25$ | $(0,\ 0.25)$ |

所以在头 2 的线索平面里，键的第 1 个数说的是「我是动作」，第 2 个数说的是「我是商品」。「小米」的 $q^{(2)} = (2,\ -1)$ 就是在说：我要找动作（第 1 个数是正的），不找别的商品（第 2 个数是负的）。

<figure class="fig">
<svg viewBox="0 0 480 312" role="img" aria-label="头 2 的线索平面：小米的查询和四个词的键">
<line x1="72.0" y1="132.0" x2="446.9" y2="132.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><path d="M455.0 132.0 L446.8 135.7 L446.8 128.3 z" style="fill:var(--muted)"/><line x1="92.0" y1="297.0" x2="92.0" y2="27.1" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><path d="M92.0 19.0 L95.7 27.2 L88.3 27.2 z" style="fill:var(--muted)"/><text x="455.0" y="120.0" font-size="16" text-anchor="end" style="fill:var(--muted)">第 1 个数：是动作</text><text x="104.0" y="31.0" font-size="16" text-anchor="start" style="fill:var(--muted)">第 2 个数：是商品</text><line x1="92.0" y1="132.0" x2="92.0" y2="66.9" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M92.0 57.0 L96.5 67.0 L87.5 67.0 z" style="fill:var(--warn)"/><text x="104.0" y="65.0" font-size="16" text-anchor="start" style="fill:var(--warn)">粮油 (0, 0.5)</text><line x1="92.0" y1="132.0" x2="92.0" y2="104.4" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M92.0 94.5 L96.5 104.5 L87.5 104.5 z" style="fill:var(--warn)"/><text x="104.0" y="102.5" font-size="16" text-anchor="start" style="fill:var(--warn)">小米 (0, 0.25)</text><circle cx="92" cy="132" r="5" style="fill:var(--warn)"/><text x="82.0" y="156.0" font-size="16" text-anchor="end" style="fill:var(--warn)">店 (0, 0)</text><line x1="92.0" y1="132.0" x2="232.1" y2="132.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M242.0 132.0 L232.0 136.5 L232.0 127.5 z" style="fill:var(--warn)"/><text x="252.0" y="158.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">买了 (1, 0)</text><line x1="92.0" y1="132.0" x2="383.1" y2="277.6" style="stroke:var(--warn);stroke-width:4.5;fill:none"/><path d="M392.0 282.0 L381.0 281.5 L385.0 273.5 z" style="fill:var(--warn)"/><text x="402.0" y="278.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">q</tspan><tspan dy="-6" font-size="13.0">(2)</tspan></text><text x="402.0" y="300.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">(2, −1)</text>
</svg>
<figcaption>图 2　头 2 的线索平面。粗箭头是「小米」的查询，细箭头是每个词的键；「买了」的键和查询最靠近。</figcaption>
</figure>

**用点积打分**，$s = q_1 k_1 + q_2 k_2$：

| token | $k^{(2)}$ | 第 1 项 | 第 2 项 | 分数 $s$ |
| --- | --- | --- | --- | --- |
| 粮油 | $(0,\ 0.5)$ | $2 \times 0 = 0$ | $(-1) \times 0.5 = -0.5$ | $-0.5$ |
| 店 | $(0,\ 0)$ | $2 \times 0 = 0$ | $(-1) \times 0 = 0$ | $0$ |
| 买了 | $(1,\ 0)$ | $2 \times 1 = 2$ | $(-1) \times 0 = 0$ | $2$ |
| 小米 | $(0,\ 0.25)$ | $2 \times 0 = 0$ | $(-1) \times 0.25 = -0.25$ | $-0.25$ |

「买了」得 2 分，其他三个词都不超过 0。头 2 找到了它要找的线索。

## 第五步：两个头，两组份额

头 2 的 $q$、$k$ 也是 2 个数，所以分数同样除以 $\sqrt{2} \approx 1.414$，再取指数。四个指数加起来是 $0.702 + 1.000 + 4.113 + 0.838 = 6.653$，每个除以它：

| token | 分数 $s$ | $s / \sqrt{2}$ | 取指数 | 份额 |
| --- | --- | --- | --- | --- |
| 粮油 | $-0.5$ | $-0.354$ | $0.702$ | $0.702 / 6.653 = 10.6\%$ |
| 店 | $0$ | $0$ | $1.000$ | $1.000 / 6.653 = 15.0\%$ |
| 买了 | $2$ | $1.414$ | $4.113$ | $4.113 / 6.653 = 61.8\%$ |
| 小米 | $-0.25$ | $-0.177$ | $0.838$ | $0.838 / 6.653 = 12.6\%$ |

把两个头画在一起：

<figure class="fig">
<svg viewBox="0 0 480 306" role="img" aria-label="两个头里小米分给四个词的份额">
<path d="M398 137 C 319.5 -19.0, 150.5 -19.0, 66 137" style="stroke:var(--accent);stroke-width:9.2;stroke-opacity:0.55;fill:none"/><text x="54.0" y="128.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">40.8%</text><path d="M398 137 C 348.5 22.7, 237.5 22.7, 182 137" style="stroke:var(--accent);stroke-width:4.7;stroke-opacity:0.55;fill:none"/><text x="170.0" y="128.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">18.5%</text><path d="M398 137 C 376.0 62.2, 320.0 62.2, 292 137" style="stroke:var(--accent);stroke-width:3.8;stroke-opacity:0.55;fill:none"/><text x="280.0" y="128.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">13.9%</text><path d="M414 137 C 418 93, 462 95, 431 137" style="stroke:var(--accent);stroke-width:6.3;stroke-opacity:0.55;fill:none"/><text x="444.0" y="93.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">26.7%</text><path d="M398 169 C 319.5 325.0, 150.5 325.0, 66 169" style="stroke:var(--warn);stroke-width:3.1;stroke-opacity:0.55;fill:none"/><text x="54.0" y="190.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">10.6%</text><path d="M398 169 C 348.5 283.3, 237.5 283.3, 182 169" style="stroke:var(--warn);stroke-width:4.0;stroke-opacity:0.55;fill:none"/><text x="170.0" y="190.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">15.0%</text><path d="M398 169 C 376.0 243.8, 320.0 243.8, 292 169" style="stroke:var(--warn);stroke-width:13.4;stroke-opacity:0.55;fill:none"/><text x="280.0" y="190.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">61.8%</text><path d="M414 169 C 418 213, 462 211, 431 169" style="stroke:var(--warn);stroke-width:3.5;stroke-opacity:0.55;fill:none"/><text x="444.0" y="225.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">12.6%</text><rect x="32" y="137" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.2"/><text x="66.0" y="159.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">粮油</text><rect x="148" y="137" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.2"/><text x="182.0" y="159.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">店</text><rect x="258" y="137" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.2"/><text x="292.0" y="159.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">买了</text><rect x="370" y="137" width="68" height="32" rx="8" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><text x="404.0" y="159.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">小米</text>
</svg>
<figcaption>图 3　上面蓝色是头 1，和图 1 一样；下面橙色是头 2。同一个「小米」，同一句话，两种分法。</figcaption>
</figure>

头 1 把 40.8% 给了「粮油」，头 2 把 61.8% 给了「买了」。两组份额各自加起来是 100%，谁也不用让着谁。第二步的麻烦解决了。

<details class="pause"><summary>停一下：如果头 2 的 <i>q</i> 放大一倍，变成 (4, −2)，两个头的份额各会怎么变？</summary>

头 1 完全不变。它的分数只用到自己的 $q^{(1)}$ 和自己的 $k$，头 2 怎么改都碰不到它。

头 2 的四个分数都翻倍，变成 $-1$、$0$、$4$、$-0.5$。分数之间的差距拉大，第一名拿得更多：除以 $\sqrt{2}$ 再取指数，依次是 $0.493$、$1.000$、$16.919$、$0.702$，合计 19.114，「买了」分到 $16.919 / 19.114 = 88.5\%$，比原来的 61.8% 多。实验 06 里可以拖着头 2 的 $q$ 试。

</details>

## 第六步：头 2 带回来的内容

份额有了，还要看从每个词那里拿走什么。$W_V^{(2)}$ 的两行是 $(0,\ 0,\ 1,\ 0)$ 和 $(0,\ 0,\ 0,\ 1)$，正好原样取出 $x$ 的第 3、第 4 个数，也就是「像动作」和「像商品」。每个 $v^{(2)}$ 乘上自己的份额：

| token | 份额 $w$ | $v^{(2)}$ | $w \times v^{(2)}$ |
| --- | --- | --- | --- |
| 粮油 | $0.106$ | $(0,\ 1)$ | $(0,\ 0.106)$ |
| 店 | $0.150$ | $(0,\ 0)$ | $(0,\ 0)$ |
| 买了 | $0.618$ | $(1,\ 0)$ | $(0.618,\ 0)$ |
| 小米 | $0.126$ | $(0,\ 0.5)$ | $(0,\ 0.063)$ |

四行加起来，第 1 个数 $0.618$，第 2 个数 $0.106 + 0.063 = 0.169$：

$$
o^{(2)} = (0.618,\ 0.169)
$$

意思是：头 2 听到了一个很清楚的「动作」（0.618），还听到一点「商品」（0.169）。

## 第七步：拼起来，乘 $W_O$，加回去

两个头各交回 2 个数。第一件事是首尾拼接，得到 4 个数：

$$
(\underbrace{0.236,\ 1.157}_{\text{头 1}},\ \underbrace{0.618,\ 0.169}_{\text{头 2}})
$$

$x$ 也是 4 个数，能直接加上去吗？不行。拼接结果的第 3 个数是「头 2 听到了一个动作」，$x$ 的第 3 个数却是「我自己像不像动作」。直接加，「小米」就变成了一个动作，意思全错。

每个头都在用自己的说法交结果，需要有一个矩阵把这些说法翻译成 $x$ 里的位置：听到什么，该写到哪一格。这个矩阵叫**输出矩阵** $W_O$（output）。例子里取：

$$
W_O = \begin{pmatrix} 1 & 0 & 0 & 0 \\ 0 & 1 & 0 & 0 \\ 0 & 0 & 0 & 0 \\ 0 & 0.5 & 1 & 1 \end{pmatrix}
$$

它和拼接出来的 4 个数相乘，得到要加到 $x$ 上的修改量 $\Delta x$，一行管一格：

- 第 1 行 $(1,\ 0,\ 0,\ 0)$：取拼接的第 1 个数，$0.236$，写到「像手机」。
- 第 2 行 $(0,\ 1,\ 0,\ 0)$：取第 2 个数，$1.157$，写到「像粮食」。
- 第 3 行全是 0：「小米」不是动作，两个头都不往「像动作」里写。
- 第 4 行 $(0,\ 0.5,\ 1,\ 1)$：把两个头的发现合在一起，写到「像商品」：

$$
\begin{aligned}
& 0.5 \times 1.157 + 1 \times 0.618 + 1 \times 0.169 \\
&= 0.579 + 0.618 + 0.169 = 1.366
\end{aligned}
$$

第 4 行的意思是：头 1 说它像粮食，粮食多半是拿来卖的，加 0.579；头 2 说它「被买了」（0.618），还听到了一点「商品」（0.169，来自「粮油」和「小米」自己），再加 $0.618 + 0.169 = 0.787$。

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="两个头的输出拼接后乘 W_O">
<rect x="13.0" y="45.0" width="40" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="33.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="55.0" y="45.0" width="40" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="75.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="97.0" y="45.0" width="40" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="117.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="139.0" y="45.0" width="40" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="159.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="13.0" y="83.0" width="40" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="33.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="55.0" y="83.0" width="40" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="75.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="97.0" y="83.0" width="40" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="117.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="139.0" y="83.0" width="40" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="159.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="13.0" y="121.0" width="40" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="33.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="55.0" y="121.0" width="40" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="75.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="97.0" y="121.0" width="40" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="117.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="139.0" y="121.0" width="40" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="159.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="13.0" y="159.0" width="40" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="33.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="55.0" y="159.0" width="40" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="75.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="97.0" y="159.0" width="40" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="117.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="139.0" y="159.0" width="40" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.2"/><text x="159.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="192.0" y="125.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">×</text><rect x="207.0" y="45.0" width="60" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.42"/><text x="237.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.236</text><rect x="207.0" y="83.0" width="60" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.42"/><text x="237.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.157</text><rect x="207.0" y="121.0" width="60" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.42"/><text x="237.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.618</text><rect x="207.0" y="159.0" width="60" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.42"/><text x="237.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.169</text><text x="281.0" y="125.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">=</text><rect x="295.0" y="45.0" width="60" height="36" rx="3" style="fill:var(--line);fill-opacity:0.6"/><text x="325.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.236</text><rect x="295.0" y="83.0" width="60" height="36" rx="3" style="fill:var(--line);fill-opacity:0.6"/><text x="325.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.157</text><rect x="295.0" y="121.0" width="60" height="36" rx="3" style="fill:var(--line);fill-opacity:0.6"/><text x="325.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="295.0" y="159.0" width="60" height="36" rx="3" style="fill:var(--line);fill-opacity:0.6"/><text x="325.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.366</text><text x="366.0" y="68.5" font-size="15" text-anchor="start" style="fill:var(--muted)">加到「像手机」</text><text x="366.0" y="106.5" font-size="15" text-anchor="start" style="fill:var(--muted)">加到「像粮食」</text><text x="366.0" y="144.5" font-size="15" text-anchor="start" style="fill:var(--muted)">加到「像动作」</text><text x="366.0" y="182.5" font-size="15" text-anchor="start" style="fill:var(--muted)">加到「像商品」</text><text x="96.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="12.2">O</tspan></text><text x="237.0" y="30.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">拼接</text><text x="325.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan>Δ</tspan><tspan font-style="italic">x</tspan></text><text x="54.0" y="216.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">头 1 用</text><text x="138.0" y="216.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">头 2 用</text>
</svg>
<figcaption>图 4　拼接起来的 4 个数，上面两个蓝色来自头 1，下面两个橙色来自头 2。<i>W</i><sub>O</sub> 的前两列只和蓝色相乘，后两列只和橙色相乘。</figcaption>
</figure>

最后加回「小米」原来的向量：

$$
\begin{aligned}
x' &= x + \Delta x \\
&= (0.5,\ 0.5,\ 0,\ 0.5) \\
&\quad + (0.236,\ 1.157,\ 0,\ 1.366) \\
&= (0.736,\ 1.657,\ 0,\ 1.866)
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="注意力之后小米的四个数由哪几部分组成">
<text x="72.0" y="53.0" font-size="16" text-anchor="end" style="fill:var(--fg)">像手机</text><rect x="82.0" y="34.0" width="81.0" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:0.55"/><rect x="164.5" y="34.0" width="37.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.85"/><line x1="82" y1="31" x2="82" y2="65" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="211.4" y="54.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">0.736</text><text x="72.0" y="97.0" font-size="16" text-anchor="end" style="fill:var(--fg)">像粮食</text><rect x="82.0" y="78.0" width="81.0" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:0.55"/><rect x="164.5" y="78.0" width="189.4" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.85"/><line x1="82" y1="75" x2="82" y2="109" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="363.4" y="98.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">1.657</text><text x="72.0" y="141.0" font-size="16" text-anchor="end" style="fill:var(--fg)">像动作</text><line x1="82" y1="119" x2="82" y2="153" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="90.0" y="142.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">0</text><text x="72.0" y="185.0" font-size="16" text-anchor="end" style="fill:var(--fg)">像商品</text><rect x="82.0" y="166.0" width="81.0" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:0.55"/><rect x="164.5" y="166.0" width="94.0" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.85"/><rect x="260.0" y="166.0" width="128.4" height="28.0" rx="3" style="fill:var(--warn);fill-opacity:0.85"/><line x1="82" y1="163" x2="82" y2="197" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="397.9" y="186.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">1.866</text><rect x="82.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--muted);fill-opacity:0.55"/><text x="102.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)"><tspan>原来的 </tspan><tspan font-style="italic">x</tspan></text><rect x="192.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent);fill-opacity:0.85"/><text x="212.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--accent)">头 1 加的</text><rect x="302.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn);fill-opacity:0.85"/><text x="322.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--warn)">头 2 加的</text>
</svg>
<figcaption>图 5　「小米」的新向量 <i>x</i>′，按来源上色。头 1 主要加在「像粮食」，头 2 只加在「像商品」。</figcaption>
</figure>

前两个数 $(0.736,\ 1.657)$ 和注意力一讲的结果一样。多出来的是第 4 个数：从 0.5 涨到 1.866。现在「小米」既知道自己是粮食，又知道自己是一件商品。

<details class="pause"><summary>停一下：不拼接，让每个头先乘 <i>W</i><sub>O</sub> 里自己那两列，再把两个结果加起来，和上面一样吗？</summary>

一样。头 1 只用前两列：四行依次是 $0.236$、$1.157$、$0$、$0.5 \times 1.157 = 0.579$，得到 $(0.236,\ 1.157,\ 0,\ 0.579)$。头 2 只用后两列：$(0,\ 0,\ 0,\ 0.787)$。加起来：

$$
(0.236,\ 1.157,\ 0,\ 1.366)
$$

原因是 $W_O$ 的每一行都是「逐项相乘再相加」，先把前两项加好、后两项加好，再合起来，总和不变。所以也可以这样理解多头：**每个头各自往 $x$ 里写一份修改**，$W_O$ 决定写到哪几格。图 5 里蓝色和橙色就是这两份。

</details>

## 第八步：两个头没有多花一个参数

多了一个头，参数是不是翻倍了？数一数。把 $W_Q^{(1)}$ 和 $W_Q^{(2)}$ 上下摞起来，是一个 $4 \times 4$ 的矩阵：

<figure class="fig">
<svg viewBox="0 0 480 206" role="img" aria-label="W_Q 按行切成两块，每个头一块">
<rect x="67.0" y="45.0" width="44" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="89.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="113.0" y="45.0" width="44" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="135.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="159.0" y="45.0" width="44" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="181.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="205.0" y="45.0" width="44" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="227.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="67.0" y="83.0" width="44" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="89.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="113.0" y="83.0" width="44" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="135.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1.2</text><rect x="159.0" y="83.0" width="44" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="181.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="205.0" y="83.0" width="44" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="227.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="67.0" y="121.0" width="44" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="89.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="113.0" y="121.0" width="44" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="135.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="159.0" y="121.0" width="44" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="181.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="205.0" y="121.0" width="44" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="227.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="67.0" y="159.0" width="44" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="89.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="113.0" y="159.0" width="44" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="135.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="159.0" y="159.0" width="44" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="181.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="205.0" y="159.0" width="44" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="227.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−2</text><text x="264.0" y="125.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">×</text><rect x="279.0" y="45.0" width="52" height="36" rx="3" style="fill:var(--line);fill-opacity:0.6"/><text x="305.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="279.0" y="83.0" width="52" height="36" rx="3" style="fill:var(--line);fill-opacity:0.6"/><text x="305.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="279.0" y="121.0" width="52" height="36" rx="3" style="fill:var(--line);fill-opacity:0.6"/><text x="305.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="279.0" y="159.0" width="52" height="36" rx="3" style="fill:var(--line);fill-opacity:0.6"/><text x="305.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><text x="347.0" y="125.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">=</text><rect x="363.0" y="45.0" width="58" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.42"/><text x="392.0" y="68.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="363.0" y="83.0" width="58" height="36" rx="3" style="fill:var(--accent);fill-opacity:0.42"/><text x="392.0" y="106.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−0.6</text><rect x="363.0" y="121.0" width="58" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.42"/><text x="392.0" y="144.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="363.0" y="159.0" width="58" height="36" rx="3" style="fill:var(--warn);fill-opacity:0.42"/><text x="392.0" y="182.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><text x="56.0" y="87.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">头 1</text><text x="430.0" y="87.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--accent)"><tspan font-style="italic">q</tspan><tspan dy="-6" font-size="12.2">(1)</tspan></text><text x="56.0" y="163.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">头 2</text><text x="430.0" y="163.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--warn)"><tspan font-style="italic">q</tspan><tspan dy="-6" font-size="12.2">(2)</tspan></text><line x1="60" y1="120" x2="256" y2="120" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><text x="158.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">W</tspan><tspan dy="4" font-size="12.2">Q</tspan></text><text x="305.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan></text><text x="392.0" y="30.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">q</tspan></text>
</svg>
<figcaption>图 6　沿虚线把 <i>W</i><sub>Q</sub> 横着切开，上半归头 1，下半归头 2。灰色的 <i>x</i> 没有切，两个头都读完整的 4 个数。</figcaption>
</figure>

$W_Q$ 一共 $4 \times 4 = 16$ 个数。切成两块，每块 $2 \times 4 = 8$ 个数，两块还是 $8 + 8 = 16$ 个。$W_K$、$W_V$ 一样切。加上 $W_O$ 的 16 个，合计 $4 \times 16 = 64$ 个。

如果只用一个头呢？让它的 $q$、$k$、$v$ 都是 4 个数，那么 $W_Q$、$W_K$、$W_V$、$W_O$ 还是四个 $4 \times 4$ 的矩阵，也是 64 个数。所以多头**不是在一个头旁边再添几个同样大的头，而是把一个大头切开**。代价是每个头变小了：原来一个头用 4 个数提问，现在每个头只有 2 个数。

切开到底有什么不同？拿同一套矩阵，先不切，当成一个大头来算。「小米」的 $q$ 是 4 个数 $(1,\ -0.6,\ 2,\ -1)$，每个词的 $k$ 也是 4 个数。点积是 4 项乘积相加：前两项加起来就是头 1 的分数，后两项加起来就是头 2 的分数。$q$、$k$ 的长度是 4，所以除以 $\sqrt{4} = 2$：

| token | 头 1 的分数 | 头 2 的分数 | 相加 | 除以 $\sqrt{4} = 2$ | 取指数 | 份额 |
| --- | --- | --- | --- | --- | --- | --- |
| 粮油 | $1.6$ | $-0.5$ | $1.1$ | $0.55$ | $1.733$ | $23.8\%$ |
| 店 | $0.48$ | $0$ | $0.48$ | $0.24$ | $1.271$ | $17.4\%$ |
| 买了 | $0.08$ | $2$ | $2.08$ | $1.04$ | $2.829$ | $38.8\%$ |
| 小米 | $1$ | $-0.25$ | $0.75$ | $0.375$ | $1.455$ | $20.0\%$ |

（指数的总和是 7.288。）

<figure class="fig">
<svg viewBox="0 0 480 182" role="img" aria-label="同样的矩阵，不切成头与切成两个头的份额">
<text x="50.0" y="61.0" font-size="16" text-anchor="end" style="fill:var(--fg)">粮油</text><text x="50.0" y="95.0" font-size="16" text-anchor="end" style="fill:var(--fg)">店</text><text x="50.0" y="129.0" font-size="16" text-anchor="end" style="fill:var(--fg)">买了</text><text x="50.0" y="163.0" font-size="16" text-anchor="end" style="fill:var(--fg)">小米</text><text x="60.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--muted)">不切：1 个头</text><rect x="60.0" y="44.0" width="30.7" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.4"/><text x="95.7" y="60.5" font-size="15" text-anchor="start" style="fill:var(--muted)">23.8%</text><rect x="60.0" y="78.0" width="22.5" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.4"/><text x="87.5" y="94.5" font-size="15" text-anchor="start" style="fill:var(--muted)">17.4%</text><rect x="60.0" y="112.0" width="50.1" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.9"/><text x="115.1" y="128.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">38.8%</text><rect x="60.0" y="146.0" width="25.8" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.4"/><text x="90.8" y="162.5" font-size="15" text-anchor="start" style="fill:var(--muted)">20.0%</text><text x="206.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">切开：头 1</text><rect x="206.0" y="44.0" width="52.7" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.9"/><text x="263.7" y="60.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">40.8%</text><rect x="206.0" y="78.0" width="23.9" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="234.9" y="94.5" font-size="15" text-anchor="start" style="fill:var(--accent)">18.5%</text><rect x="206.0" y="112.0" width="18.0" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="229.0" y="128.5" font-size="15" text-anchor="start" style="fill:var(--accent)">13.9%</text><rect x="206.0" y="146.0" width="34.5" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="245.5" y="162.5" font-size="15" text-anchor="start" style="fill:var(--accent)">26.7%</text><text x="346.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">切开：头 2</text><rect x="346.0" y="44.0" width="13.6" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="364.6" y="60.5" font-size="15" text-anchor="start" style="fill:var(--warn)">10.6%</text><rect x="346.0" y="78.0" width="19.4" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="370.4" y="94.5" font-size="15" text-anchor="start" style="fill:var(--warn)">15.0%</text><rect x="346.0" y="112.0" width="79.8" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.9"/><text x="430.8" y="128.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">61.8%</text><rect x="346.0" y="146.0" width="16.3" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="367.3" y="162.5" font-size="15" text-anchor="start" style="fill:var(--warn)">12.6%</text>
</svg>
<figcaption>图 7　三组份额用的是同一套矩阵。不切时，「粮油」和「买了」都没有自己那个头里分到的多。</figcaption>
</figure>

两条线索的分数加到了一起，只能出一组份额，结果两边都被冲淡：「粮油」从 40.8% 掉到 23.8%，「买了」从 61.8% 掉到 38.8%。要找的两样内容，带回来的也跟着变少。「像粮食」原来是 1.157，现在用新的份额加一遍：$0.238 \times 2 + 0.174 \times 0.4 + 0.388 \times 0 + 0.200 \times 1 \approx 0.75$；「听到动作」原来是 0.618，现在是 $0.388 \times 1 \approx 0.39$。两样都只剩六成多。

参数一样多，算分数的乘法次数也一样（不切，一对词乘 4 次；切开，每个头乘 2 次，两个头还是 4 次），切开之后却能同时听清两条线索。这就是多头的道理。

## 第九步：写成一般的公式

整个流程画成一张图：

<figure class="fig">
<svg viewBox="0 0 480 360" role="img" aria-label="多头注意力的完整流程">
<rect x="200.8" y="8.0" width="18.4" height="22" rx="2.5" style="fill:var(--muted);fill-opacity:0.55"/><rect x="220.8" y="8.0" width="18.4" height="22" rx="2.5" style="fill:var(--muted);fill-opacity:0.55"/><rect x="240.8" y="8.0" width="18.4" height="22" rx="2.5" style="fill:var(--muted);fill-opacity:0.55"/><rect x="260.8" y="8.0" width="18.4" height="22" rx="2.5" style="fill:var(--muted);fill-opacity:0.55"/><text x="292.0" y="25.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">x</tspan><tspan>：4 个数</tspan></text><line x1="226.0" y1="34.0" x2="128.7" y2="59.7" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M120.0 62.0 L127.8 55.7 L129.9 63.6 z" style="fill:var(--muted)"/><rect x="20.0" y="64.0" width="200.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="120.0" y="85.5" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan>自己的 </tspan><tspan font-style="italic">q</tspan><tspan>、</tspan><tspan font-style="italic">k</tspan><tspan>、</tspan><tspan font-style="italic">v</tspan><tspan>：各 2 个数</tspan></text><line x1="120.0" y1="98.0" x2="120.0" y2="111.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M120.0 120.0 L115.9 110.9 L124.1 110.9 z" style="fill:var(--muted)"/><rect x="20.0" y="122.0" width="200.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="120.0" y="143.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">自己的分数和份额</text><line x1="120.0" y1="156.0" x2="120.0" y2="169.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M120.0 178.0 L115.9 168.9 L124.1 168.9 z" style="fill:var(--muted)"/><rect x="100.8" y="182.0" width="18.4" height="22" rx="2.5" style="fill:var(--accent);fill-opacity:0.75"/><rect x="120.8" y="182.0" width="18.4" height="22" rx="2.5" style="fill:var(--accent);fill-opacity:0.75"/><text x="90.0" y="199.0" font-size="16" text-anchor="end" style="fill:var(--accent)">头 1 的输出</text><line x1="144.0" y1="204.0" x2="209.5" y2="227.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M218.0 230.0 L208.0 230.8 L210.7 223.1 z" style="fill:var(--muted)"/><line x1="254.0" y1="34.0" x2="351.3" y2="59.7" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M360.0 62.0 L350.1 63.6 L352.2 55.7 z" style="fill:var(--muted)"/><rect x="260.0" y="64.0" width="200.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="360.0" y="85.5" font-size="16" text-anchor="middle" style="fill:var(--warn)"><tspan>自己的 </tspan><tspan font-style="italic">q</tspan><tspan>、</tspan><tspan font-style="italic">k</tspan><tspan>、</tspan><tspan font-style="italic">v</tspan><tspan>：各 2 个数</tspan></text><line x1="360.0" y1="98.0" x2="360.0" y2="111.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M360.0 120.0 L355.9 110.9 L364.1 110.9 z" style="fill:var(--muted)"/><rect x="260.0" y="122.0" width="200.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="360.0" y="143.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">自己的分数和份额</text><line x1="360.0" y1="156.0" x2="360.0" y2="169.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M360.0 178.0 L355.9 168.9 L364.1 168.9 z" style="fill:var(--muted)"/><rect x="340.8" y="182.0" width="18.4" height="22" rx="2.5" style="fill:var(--warn);fill-opacity:0.75"/><rect x="360.8" y="182.0" width="18.4" height="22" rx="2.5" style="fill:var(--warn);fill-opacity:0.75"/><text x="390.0" y="199.0" font-size="16" text-anchor="start" style="fill:var(--warn)">头 2 的输出</text><line x1="336.0" y1="204.0" x2="270.5" y2="227.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M262.0 230.0 L269.3 223.1 L272.0 230.8 z" style="fill:var(--muted)"/><rect x="200.8" y="234.0" width="18.4" height="22" rx="2.5" style="fill:var(--accent);fill-opacity:0.75"/><rect x="220.8" y="234.0" width="18.4" height="22" rx="2.5" style="fill:var(--accent);fill-opacity:0.75"/><rect x="240.8" y="234.0" width="18.4" height="22" rx="2.5" style="fill:var(--warn);fill-opacity:0.75"/><rect x="260.8" y="234.0" width="18.4" height="22" rx="2.5" style="fill:var(--warn);fill-opacity:0.75"/><text x="292.0" y="251.0" font-size="16" text-anchor="start" style="fill:var(--fg)">拼接：又是 4 个数</text><line x1="240.0" y1="258.0" x2="240.0" y2="267.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M240.0 276.0 L235.9 266.9 L244.1 266.9 z" style="fill:var(--muted)"/><rect x="200.0" y="278.0" width="80.0" height="30.0" rx="6" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="240.0" y="299.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan>× </tspan><tspan font-style="italic">W</tspan><tspan dy="4" font-size="12.2">O</tspan></text><line x1="240.0" y1="310.0" x2="240.0" y2="319.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M240.0 328.0 L235.9 318.9 L244.1 318.9 z" style="fill:var(--muted)"/><rect x="200.8" y="331.0" width="18.4" height="22" rx="2.5" style="fill:var(--fg);fill-opacity:0.75"/><rect x="220.8" y="331.0" width="18.4" height="22" rx="2.5" style="fill:var(--fg);fill-opacity:0.75"/><rect x="240.8" y="331.0" width="18.4" height="22" rx="2.5" style="fill:var(--fg);fill-opacity:0.75"/><rect x="260.8" y="331.0" width="18.4" height="22" rx="2.5" style="fill:var(--fg);fill-opacity:0.75"/><text x="292.0" y="348.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>Δ</tspan><tspan font-style="italic">x</tspan><tspan>，加回 </tspan><tspan font-style="italic">x</tspan></text>
</svg>
<figcaption>图 8　从上往下：同一个 <i>x</i> 进两个头，各算各的，拼起来，乘 <i>W</i><sub>O</sub>，加回 <i>x</i>。中间两列互不来往。</figcaption>
</figure>

把数字换成字母。向量 $x$ 有 $d$ 个数，切成 $h$ 个头，每个头分到

$$
d_h = \frac{d}{h}
$$

个数。我们的例子是 $d = 4$、$h = 2$、$d_h = 4 / 2 = 2$。$d_h$ 就是一个头里 $q$、$k$ 的长度，注意力一讲把它写作 $d_k$；这里下标用 $h$，提醒它是切成 $h$ 个头之后的长度。

第 $i$ 个头用自己的 $q^{(i)}$ 和每个词 $j$ 的 $k_j^{(i)}$ 打分，对所有的词一起做 softmax，得到份额 $w_j^{(i)}$，再按份额把 $v$ 加起来：

$$
w_j^{(i)} = \operatorname{softmax}_j\!\left(\frac{q^{(i)} \cdot k_j^{(i)}}{\sqrt{d_h}}\right)
$$

$$
o^{(i)} = \sum_j w_j^{(i)}\, v_j^{(i)}
$$

最后把 $h$ 个头的输出拼起来，乘 $W_O$：

$$
\Delta x = W_O \begin{pmatrix} o^{(1)} \\ \vdots \\ o^{(h)} \end{pmatrix}
$$

参数量也用字母再数一遍。$W_Q$ 切成 $h$ 块，每块 $d_h$ 行、$d$ 列，合计

$$
h \times d_h \times d = h \times \frac{d}{h} \times d = d^2
$$

$h$ 约掉了，所以切成几个头都一样。四个矩阵合计 $4d^2$，例子里是 $4 \times 4^2 = 64$。

换成真实模型的大小：Llama-3-8B 的 $d = 4096$，$h = 32$，每个头 $4096 / 32 = 128$ 个数。$W_Q$ 每块 $128 \times 4096 = 524{,}288$ 个数，32 块合计 $16{,}777{,}216$，正好是 $4096^2$。

（也有模型不按 $d / h$ 取 $d_h$。注意力一讲用的 Qwen3-0.6B，$d = 1024$，16 个头，每个头却有 128 个数，合起来是 $16 \times 128 = 2048$，比 $d$ 大一倍，它的 $W_Q$ 就是 $2048 \times 1024$ 的。这时头数和参数量就有关系了。）

**头是不是越多越好？** 2017 年提出 Transformer 的论文做过这个实验：总维数固定为 512，计算量也基本不变，只改头数，看英语译德语的得分（BLEU，越高越好）：

| 头数 $h$ | 每个头的维数 $d_h$ | BLEU |
| --- | --- | --- |
| 1 | 512 | 24.9 |
| 4 | 128 | 25.5 |
| 8 | 64 | 25.8 |
| 16 | 32 | 25.8 |
| 32 | 16 | 25.4 |

一个头最差；8 个和 16 个最好；切到 32 个头，每个头只剩 16 个数，又变差了。可以这样理解：头太少，听不全；每个头太小，一个问题也问不清楚。

**训练出来的头真的有分工吗？** 我们例子里的分工是人为设计的，真实模型的分工没有人安排。BERT 是 Google 2018 年的一个语言模型，它的 base 版有 12 层，每层 12 个头。Clark 等人（2019）把这 $12 \times 12 = 144$ 个头逐个拿来看，发现：

- 有 4 个头，平均把一半以上的份额给了**前一个 token**；另有 5 个头，一半以上给了**后一个 token**（BERT 能看到后面的词）。
- 有的头对应**语法关系**：一个头把英语的限定词（the、a 这类）和它修饰的名词连起来，准确率 94.3%；一个头从宾语找到它的动词，86.8%。后一个头做的事，和我们的头 2 很像。
- 有一个头做**指代**：给一个指代前文的词，它有 65% 的时候最关注前文里正确的那个对象。
- 第 6 到 10 层，一半以上的份额落在 `[SEP]` 这个分隔符上。作者推测，这相当于「这里没有我要找的东西」时的停靠处。

实验 01 仿照这几类做了四个头（看前一个 token、看句首、看相同的 token、看最近的标点），可以换着句子看。

## 第十步：写字的时候，$k$、$v$ 要存下来

多头讲完了，下面看它在推理时的花费。

大模型一次写一个 token。「小米」后面又来了一个新 token，这个新 token 要拿自己的 $q$ 去和前面每个词的 $k$ 打分，再按份额读每个词的 $v$。所以「粮油」「店」「买了」「小米」的 $k$ 和 $v$ 全都要用。

要不要重新算一遍？不用。生成文字的模型里，每个词只能看到自己和前面的词，看不到后面的，所以后面新添一个词，前面每个词的向量都不会变，$k = W_K x$、$v = W_V x$ 也不会变。算一次，存在显存里，以后直接读就行。存下来的这些 $k$、$v$ 就叫 **KV cache**，后面有一讲专门讲它，这里只数它有多大。$q$ 不用存：「小米」的 $q$ 只在处理「小米」时用一次。

我们的例子里，每个词在每个头里有一个 $k$、一个 $v$，各 2 个数：

<figure class="fig">
<svg viewBox="0 0 480 192" role="img" aria-label="两个头各存一份 k、v">
<text x="109.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">粮油</text><text x="191.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">店</text><text x="273.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">买了</text><text x="355.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">小米</text><text x="437.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">下一个</text><text x="60.0" y="56.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)"><tspan>头 1 </tspan><tspan font-style="italic">k</tspan></text><rect x="70.0" y="34.0" width="78.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.24"/><text x="109.0" y="56.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(1, −1)</text><rect x="152.0" y="34.0" width="78.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.24"/><text x="191.0" y="56.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.6, 0.2)</text><rect x="234.0" y="34.0" width="78.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.24"/><text x="273.0" y="56.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.2, 0.2)</text><rect x="316.0" y="34.0" width="78.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.24"/><text x="355.0" y="56.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(1, 0)</text><rect x="398.0" y="34.8" width="76.0" height="32.4" rx="4" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><text x="60.0" y="95.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)"><tspan>头 1 </tspan><tspan font-style="italic">v</tspan></text><rect x="70.0" y="73.0" width="78.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.42"/><text x="109.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0, 2)</text><rect x="152.0" y="73.0" width="78.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.42"/><text x="191.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.4, 0.4)</text><rect x="234.0" y="73.0" width="78.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.42"/><text x="273.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.2, 0)</text><rect x="316.0" y="73.0" width="78.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.42"/><text x="355.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.5, 1)</text><rect x="398.0" y="73.8" width="76.0" height="32.4" rx="4" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><text x="60.0" y="134.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)"><tspan>头 2 </tspan><tspan font-style="italic">k</tspan></text><rect x="70.0" y="112.0" width="78.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.24"/><text x="109.0" y="134.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0, 0.5)</text><rect x="152.0" y="112.0" width="78.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.24"/><text x="191.0" y="134.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0, 0)</text><rect x="234.0" y="112.0" width="78.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.24"/><text x="273.0" y="134.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(1, 0)</text><rect x="316.0" y="112.0" width="78.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.24"/><text x="355.0" y="134.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0, 0.25)</text><rect x="398.0" y="112.8" width="76.0" height="32.4" rx="4" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><text x="60.0" y="173.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)"><tspan>头 2 </tspan><tspan font-style="italic">v</tspan></text><rect x="70.0" y="151.0" width="78.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.42"/><text x="109.0" y="173.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0, 1)</text><rect x="152.0" y="151.0" width="78.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.42"/><text x="191.0" y="173.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0, 0)</text><rect x="234.0" y="151.0" width="78.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.42"/><text x="273.0" y="173.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(1, 0)</text><rect x="316.0" y="151.0" width="78.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.42"/><text x="355.0" y="173.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0, 0.5)</text><rect x="398.0" y="151.8" width="76.0" height="32.4" rx="4" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/>
</svg>
<figcaption>图 9　两个头各存各的：4 个词 × 4 行 × 每格 2 个数 = 32 个数。虚线格是下一个词来了之后要添的。</figcaption>
</figure>

一个词要存 $2 \text{ 个头} \times (2 + 2) = 8$ 个数，4 个词是 $4 \times 8 = 32$ 个数。每来一个新词，再添 8 个。（不切成头的话，一个词的 $k$、$v$ 各 4 个数，也是 8 个。所以切头本身不会让要存的数变多。）

## 第十一步：两个头共用一组 $k$、$v$

想少存一点，从哪里省？看图 9：要存的是 $k$ 和 $v$，$q$ 不在里面。所以可以让两个头**各留各的 $q$，共用一组 $k$、$v$**。

这样每个词只存 $2 + 2 = 4$ 个数，4 个词 $4 \times 4 = 16$ 个，少了一半。顺带 $W_K$、$W_V$ 也只要一块 $2 \times 4$ 的，各从 16 个数减到 8 个。

共用之后，两个头还能各看各的吗？能。分数是 $q \cdot k$，$k$ 相同，$q$ 不同，算出来的分数就不同。

那这组共用的 $k$、$v$ 从哪来？假设两个头已经训练好了，最直接的办法是取平均：两个头的 $k$ 加起来除以 2。以「粮油」为例：

$$
\begin{aligned}
& \left(\frac{1 + 0}{2},\ \frac{-1 + 0.5}{2}\right) \\
&= (0.5,\ -0.25)
\end{aligned}
$$

头 1 拿自己的 $q^{(1)} = (1,\ -0.6)$ 给它打分：$1 \times 0.5 + (-0.6) \times (-0.25) = 0.5 + 0.15 = 0.65$。头 2 拿 $q^{(2)} = (2,\ -1)$：$2 \times 0.5 + (-1) \times (-0.25) = 1 + 0.25 = 1.25$。四个词都这样算：

| token | 头 1 的 $k$ | 头 2 的 $k$ | 平均之后的 $k$ | 头 1 的分数 | 头 2 的分数 |
| --- | --- | --- | --- | --- | --- |
| 粮油 | $(1,\ -1)$ | $(0,\ 0.5)$ | $(0.5,\ -0.25)$ | $0.65$ | $1.25$ |
| 店 | $(0.6,\ 0.2)$ | $(0,\ 0)$ | $(0.3,\ 0.1)$ | $0.24$ | $0.5$ |
| 买了 | $(0.2,\ 0.2)$ | $(1,\ 0)$ | $(0.6,\ 0.1)$ | $0.54$ | $1.1$ |
| 小米 | $(1,\ 0)$ | $(0,\ 0.25)$ | $(0.5,\ 0.125)$ | $0.425$ | $0.875$ |

（$k$ 取平均，和把两个头的 $W_K$ 取平均是一回事：$\frac{W_K^{(1)} x + W_K^{(2)} x}{2} = \frac{W_K^{(1)} + W_K^{(2)}}{2}\,x$。所以之后只需要留一个平均好的 $2 \times 4$ 矩阵。）

$v$ 也这样取平均。存下来的就是这些：

<figure class="fig">
<svg viewBox="0 0 480 114" role="img" aria-label="两个头共用一份 k、v">
<text x="109.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">粮油</text><text x="191.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">店</text><text x="273.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">买了</text><text x="355.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">小米</text><text x="437.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">下一个</text><text x="60.0" y="56.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--ok)"><tspan>共用 </tspan><tspan font-style="italic">k</tspan></text><rect x="70.0" y="34.0" width="78.0" height="34.0" rx="4" style="fill:var(--ok);fill-opacity:0.24"/><text x="109.0" y="56.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">(0.5, −0.25)</text><rect x="152.0" y="34.0" width="78.0" height="34.0" rx="4" style="fill:var(--ok);fill-opacity:0.24"/><text x="191.0" y="56.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.3, 0.1)</text><rect x="234.0" y="34.0" width="78.0" height="34.0" rx="4" style="fill:var(--ok);fill-opacity:0.24"/><text x="273.0" y="56.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.6, 0.1)</text><rect x="316.0" y="34.0" width="78.0" height="34.0" rx="4" style="fill:var(--ok);fill-opacity:0.24"/><text x="355.0" y="56.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">(0.5, 0.125)</text><rect x="398.0" y="34.8" width="76.0" height="32.4" rx="4" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><text x="60.0" y="95.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--ok)"><tspan>共用 </tspan><tspan font-style="italic">v</tspan></text><rect x="70.0" y="73.0" width="78.0" height="34.0" rx="4" style="fill:var(--ok);fill-opacity:0.42"/><text x="109.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0, 1.5)</text><rect x="152.0" y="73.0" width="78.0" height="34.0" rx="4" style="fill:var(--ok);fill-opacity:0.42"/><text x="191.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.2, 0.2)</text><rect x="234.0" y="73.0" width="78.0" height="34.0" rx="4" style="fill:var(--ok);fill-opacity:0.42"/><text x="273.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(0.6, 0)</text><rect x="316.0" y="73.0" width="78.0" height="34.0" rx="4" style="fill:var(--ok);fill-opacity:0.42"/><text x="355.0" y="95.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">(0.25, 0.75)</text><rect x="398.0" y="73.8" width="76.0" height="32.4" rx="4" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/>
</svg>
<figcaption>图 10　两个头共用一组：只剩 2 行，4 × 2 × 2 = 16 个数。格子里是把两个头原来的 <i>k</i>、<i>v</i> 直接取平均的结果。</figcaption>
</figure>

可是看头 2 的分数：「粮油」$1.25$，比「买了」的 $1.1$ 还高，它认错词了。分数除以 $\sqrt{2}$、过 softmax 之后，头 2 给「粮油」30.7%，给「买了」只有 27.6%。头 1 虽然没认错，也糊了：「粮油」从 40.8% 掉到 28.4%。原因是同一个位置上，两个头的说法本来不同：$k$ 的第 1 个数，在头 2 那里是「我是动作」，在头 1 那里是另一个意思，「粮油」恰好是 1。一平均，两种意思混在一起，谁都读不清。

所以取平均只是个起点，之后要**再训练一小段**，让 $W_Q$、$W_K$、$W_V$ 一起调整，约定一套两个头都能用的说法。假设调成这样（示意）：共用的 $k$ 第 1 个数说「像粮食」，第 2 个数说「是动作」，也就是取 $x$ 的第 2、第 3 个数，$k = (x_2,\ x_3)$；「小米」的两个查询变成 $q^{(1)} = (1.6,\ 0)$ 和 $q^{(2)} = (-0.5,\ 2)$。再算一遍（份额还是分数除以 $\sqrt{2}$ 再过 softmax）：

| token | 共用的 $k = (x_2,\ x_3)$ | 头 1：$1.6\,k_1$ | 头 1 份额 | 头 2：$-0.5\,k_1 + 2\,k_2$ | 头 2 份额 |
| --- | --- | --- | --- | --- | --- |
| 粮油 | $(1,\ 0)$ | $1.6$ | $43.6\%$ | $-0.5$ | $10.7\%$ |
| 店 | $(0.2,\ 0)$ | $0.32$ | $17.6\%$ | $-0.1$ | $14.1\%$ |
| 买了 | $(0,\ 1)$ | $0$ | $14.1\%$ | $2$ | $62.5\%$ |
| 小米 | $(0.5,\ 0)$ | $0.8$ | $24.7\%$ | $-0.25$ | $12.7\%$ |

把三种情况并排放：

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="共用 k、v 前后两个头的份额">
<text x="60.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">各用各的</text><text x="204.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">直接取平均</text><text x="346.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">再训练之后</text><text x="50.0" y="50.5" font-size="16" text-anchor="end" style="fill:var(--fg)">粮油</text><text x="50.0" y="79.5" font-size="16" text-anchor="end" style="fill:var(--fg)">店</text><text x="50.0" y="108.5" font-size="16" text-anchor="end" style="fill:var(--fg)">买了</text><text x="50.0" y="137.5" font-size="16" text-anchor="end" style="fill:var(--fg)">小米</text><rect x="60.0" y="34.0" width="52.7" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.9"/><text x="117.7" y="50.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">40.8%</text><rect x="60.0" y="63.0" width="23.9" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="88.9" y="79.5" font-size="15" text-anchor="start" style="fill:var(--accent)">18.5%</text><rect x="60.0" y="92.0" width="18.0" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="83.0" y="108.5" font-size="15" text-anchor="start" style="fill:var(--accent)">13.9%</text><rect x="60.0" y="121.0" width="34.5" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="99.5" y="137.5" font-size="15" text-anchor="start" style="fill:var(--accent)">26.7%</text><rect x="204.0" y="34.0" width="36.6" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.9"/><text x="245.6" y="50.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">28.4%</text><rect x="204.0" y="63.0" width="27.4" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="236.4" y="79.5" font-size="15" text-anchor="start" style="fill:var(--accent)">21.2%</text><rect x="204.0" y="92.0" width="33.9" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="242.9" y="108.5" font-size="15" text-anchor="start" style="fill:var(--accent)">26.2%</text><rect x="204.0" y="121.0" width="31.2" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="240.2" y="137.5" font-size="15" text-anchor="start" style="fill:var(--accent)">24.2%</text><rect x="346.0" y="34.0" width="56.2" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.9"/><text x="407.2" y="50.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">43.6%</text><rect x="346.0" y="63.0" width="22.7" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="373.7" y="79.5" font-size="15" text-anchor="start" style="fill:var(--accent)">17.6%</text><rect x="346.0" y="92.0" width="18.1" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="369.1" y="108.5" font-size="15" text-anchor="start" style="fill:var(--accent)">14.1%</text><rect x="346.0" y="121.0" width="31.9" height="21.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="382.9" y="137.5" font-size="15" text-anchor="start" style="fill:var(--accent)">24.7%</text><text x="50.0" y="184.5" font-size="16" text-anchor="end" style="fill:var(--fg)">粮油</text><text x="50.0" y="213.5" font-size="16" text-anchor="end" style="fill:var(--fg)">店</text><text x="50.0" y="242.5" font-size="16" text-anchor="end" style="fill:var(--fg)">买了</text><text x="50.0" y="271.5" font-size="16" text-anchor="end" style="fill:var(--fg)">小米</text><rect x="60.0" y="168.0" width="13.6" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="78.6" y="184.5" font-size="15" text-anchor="start" style="fill:var(--warn)">10.6%</text><rect x="60.0" y="197.0" width="19.4" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="84.4" y="213.5" font-size="15" text-anchor="start" style="fill:var(--warn)">15.0%</text><rect x="60.0" y="226.0" width="79.8" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.9"/><text x="144.8" y="242.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">61.8%</text><rect x="60.0" y="255.0" width="16.3" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="81.3" y="271.5" font-size="15" text-anchor="start" style="fill:var(--warn)">12.6%</text><rect x="204.0" y="168.0" width="39.6" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.9"/><text x="248.6" y="184.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">30.7%</text><rect x="204.0" y="197.0" width="23.3" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="232.3" y="213.5" font-size="15" text-anchor="start" style="fill:var(--warn)">18.1%</text><rect x="204.0" y="226.0" width="35.7" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="244.7" y="242.5" font-size="15" text-anchor="start" style="fill:var(--warn)">27.6%</text><rect x="204.0" y="255.0" width="30.4" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="239.4" y="271.5" font-size="15" text-anchor="start" style="fill:var(--warn)">23.6%</text><rect x="346.0" y="168.0" width="13.8" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="364.8" y="184.5" font-size="15" text-anchor="start" style="fill:var(--warn)">10.7%</text><rect x="346.0" y="197.0" width="18.3" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="369.3" y="213.5" font-size="15" text-anchor="start" style="fill:var(--warn)">14.1%</text><rect x="346.0" y="226.0" width="80.6" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.9"/><text x="431.6" y="242.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">62.5%</text><rect x="346.0" y="255.0" width="16.4" height="21.0" rx="3" style="fill:var(--warn);fill-opacity:0.4"/><text x="367.4" y="271.5" font-size="15" text-anchor="start" style="fill:var(--warn)">12.7%</text>
</svg>
<figcaption>图 11　上半蓝色是头 1，下半橙色是头 2，颜色最实的一条是第一名。直接取平均，两个头都糊了，头 2 还认错了词；继续训练之后又各看各的。</figcaption>
</figure>

头 1 又把最大的一份给了「粮油」（43.6%），头 2 又给了「买了」（62.5%），和各用各的时候差不多。

**代价在哪？** 原来两个头一共带回 4 样东西：像手机 0.236、像粮食 1.157、动作 0.618、商品 0.169。现在每个词共用的 $v$ 只有 2 个数，比如调成 $v = (2x_2,\ x_3)$，只装得下「像粮食」和「是动作」。四个词的 $2x_2$ 依次是 2、0.4、0、1，头 1 带回的「像粮食」是 $0.436 \times 2 + 0.176 \times 0.4 + 0.247 \times 1 = 1.189$；只有「买了」是动作，头 2 带回的「动作」是 $0.625 \times 1 = 0.625$。要紧的两样还在，「像手机」和「商品」没地方放，丢了。共用省了地方，也真的少装了东西，所以质量会掉一点。掉多少，第十四步看实测。

<details class="pause"><summary>停一下：如果连 <i>q</i> 也共用，会怎样？</summary>

两个头的 $q$ 一样、$k$ 一样，分数就一样，份额也一样；$v$ 又一样，带回来的内容也一样。两个头变成了同一个头算两遍，第二遍白算。而且 $q$ 本来就不用存，共用它一个数也省不下来。所以只合并 $k$、$v$，不动 $q$。

</details>

## 第十二步：MHA、GQA、MQA

推广到很多个头。把 $h$ 个查询头平均分成 $g$ 组，每组共用一组 $k$、$v$。$g$ 也叫 **KV 头数**。按 $g$ 的大小有三个名字：

- $g = h$：每个查询头都有自己的 $k$、$v$，就是标准的**多头注意力**（Multi-Head Attention，MHA）。
- $g = 1$：所有查询头共用一组，叫**多查询注意力**（Multi-Query Attention，MQA），Shazeer 在 2019 年提出。
- 中间的 $g$：**分组查询注意力**（GQA），Ainslie 等人在 2023 年提出。

（我们的例子只有 2 个头，共用一组时 $g = 1$，其实就是 MQA。）

<figure class="fig">
<svg viewBox="0 0 480 314" role="img" aria-label="8 个查询头分成 8 组、2 组、1 组共用 k、v">
<text x="8.0" y="52.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--fg)">MHA</text><text x="8.0" y="74.0" font-size="16" text-anchor="start" style="fill:var(--muted)">8 组</text><line x1="119.5" y1="32" x2="119.5" y2="64" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="106.5" y="6.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="119.5" y="25.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="166.5" y1="32" x2="166.5" y2="64" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="153.5" y="6.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="166.5" y="25.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="213.5" y1="32" x2="213.5" y2="64" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="200.5" y="6.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="213.5" y="25.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="260.5" y1="32" x2="260.5" y2="64" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="247.5" y="6.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="260.5" y="25.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="307.5" y1="32" x2="307.5" y2="64" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="294.5" y="6.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="307.5" y="25.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="354.5" y1="32" x2="354.5" y2="64" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="341.5" y="6.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="354.5" y="25.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="401.5" y1="32" x2="401.5" y2="64" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="388.5" y="6.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="401.5" y="25.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="448.5" y1="32" x2="448.5" y2="64" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="435.5" y="6.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="448.5" y="25.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><rect x="100.5" y="64.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="119.5" y="83.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><rect x="147.5" y="64.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="166.5" y="83.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><rect x="194.5" y="64.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="213.5" y="83.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><rect x="241.5" y="64.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="260.5" y="83.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><rect x="288.5" y="64.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="307.5" y="83.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><rect x="335.5" y="64.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="354.5" y="83.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><rect x="382.5" y="64.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="401.5" y="83.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><rect x="429.5" y="64.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="448.5" y="83.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><text x="8.0" y="160.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--ok)">GQA</text><text x="8.0" y="182.0" font-size="16" text-anchor="start" style="fill:var(--muted)">2 组</text><line x1="119.5" y1="140" x2="190.0" y2="172" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="106.5" y="114.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="119.5" y="133.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="166.5" y1="140" x2="190.0" y2="172" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="153.5" y="114.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="166.5" y="133.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="213.5" y1="140" x2="190.0" y2="172" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="200.5" y="114.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="213.5" y="133.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="260.5" y1="140" x2="190.0" y2="172" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="247.5" y="114.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="260.5" y="133.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="307.5" y1="140" x2="378.0" y2="172" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="294.5" y="114.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="307.5" y="133.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="354.5" y1="140" x2="378.0" y2="172" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="341.5" y="114.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="354.5" y="133.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="401.5" y1="140" x2="378.0" y2="172" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="388.5" y="114.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="401.5" y="133.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="448.5" y1="140" x2="378.0" y2="172" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="435.5" y="114.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="448.5" y="133.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><rect x="171.0" y="172.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="190.0" y="191.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><rect x="359.0" y="172.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="378.0" y="191.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text><text x="8.0" y="268.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--fg)">MQA</text><text x="8.0" y="290.0" font-size="16" text-anchor="start" style="fill:var(--muted)">1 组</text><line x1="119.5" y1="248" x2="284.0" y2="280" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="106.5" y="222.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="119.5" y="241.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="166.5" y1="248" x2="284.0" y2="280" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="153.5" y="222.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="166.5" y="241.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="213.5" y1="248" x2="284.0" y2="280" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="200.5" y="222.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="213.5" y="241.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="260.5" y1="248" x2="284.0" y2="280" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="247.5" y="222.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="260.5" y="241.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="307.5" y1="248" x2="284.0" y2="280" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="294.5" y="222.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="307.5" y="241.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="354.5" y1="248" x2="284.0" y2="280" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="341.5" y="222.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="354.5" y="241.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="401.5" y1="248" x2="284.0" y2="280" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="388.5" y="222.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="401.5" y="241.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><line x1="448.5" y1="248" x2="284.0" y2="280" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><rect x="435.5" y="222.0" width="26.0" height="26.0" rx="4" style="fill:var(--muted);fill-opacity:0.35"/><text x="448.5" y="241.0" font-size="16" text-anchor="middle" font-style="italic" style="fill:var(--fg)">q</text><rect x="265.0" y="280.0" width="38.0" height="28.0" rx="4" style="fill:var(--ok);fill-opacity:0.3"/><text x="284.0" y="299.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">k</tspan><tspan> </tspan><tspan font-style="italic">v</tspan></text>
</svg>
<figcaption>图 12　灰色方块是查询头，始终 8 个；绿色方块是要存下来的 <i>k</i>、<i>v</i>。从上到下，几个查询头连到同一组，绿色方块越来越少。</figcaption>
</figure>

GQA 论文把一个训练好的 MHA 模型改成 GQA，做法就是上一步的两件事：同组的 $k$、$v$ 矩阵取平均，再接着训练，训练量是原来预训练的 5%。论文比较过，取平均比「只留一个头的」和「重新随机初始化」都好。

<details class="pause"><summary>停一下：8 个查询头，分成 4 组。每组几个查询头？要存的 <i>k</i>、<i>v</i> 是 MHA 的几分之几？</summary>

每组 $8 / 4 = 2$ 个查询头。MHA 要存 8 组，现在存 4 组，是 $4 / 8 = 1/2$。一般地，要存的数是 MHA 的 $g / h$。实验 03 里拖 $g$ 可以看到。

</details>

## 第十三步：真实模型里省了多少

每个 token 要存多少个数，写成公式：

$$
2 \times L \times g \times d_h
$$

2 是 $k$ 和 $v$ 两样；$L$ 是层数，因为每一层都有自己的注意力，各存各的；$g$ 是 KV 头数；$d_h$ 是每个头的维数。先用小例子验算：1 层，各存各的时 $g = 2$，$2 \times 1 \times 2 \times 2 = 8$ 个；共用时 $g = 1$，$2 \times 1 \times 1 \times 2 = 4$ 个。和上面数的一样。

再代入 Llama-3-70B 公开的配置：80 层，$d = 8192$，64 个查询头，8 个 KV 头，每个头 $8192 / 64 = 128$ 个数：

$$
2 \times 80 \times 8 \times 128 = 163{,}840 \text{ 个数}
$$

每个数用 16 位（bf16 格式），也就是 2 字节：

$$
163{,}840 \times 2 = 327{,}680 \text{ 字节} \approx 328\ \text{KB}
$$

（1 KB = 1000 字节，1 MB = 1000 KB，1 GB = 1000 MB。）这是**一个** token。如果它用 MHA，$g = 64$，是 8 倍，约 2.62 MB。

一条请求，就是一个用户发来的一次对话。它有 8192 个 token 时，再乘上 8192（和 $d = 8192$ 只是碰巧相同）：GQA 是 2.68 GB，MHA 是 21.5 GB。

三个用了 GQA 的模型放在一起（「若是」两列是假设只改 KV 头数推算的）：

| 模型 | 层数 $L$ | 查询头 $h$ | KV 头 $g$ | $d_h$ | 每 token（实际，GQA） | 若是 MHA | 若是 MQA |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Llama-2-70B | 80 | 64 | 8 | 128 | 328 KB | 2.62 MB | 41 KB |
| Llama-3-8B | 32 | 32 | 8 | 128 | 131 KB | 524 KB | 16.4 KB |
| Llama-3-70B | 80 | 64 | 8 | 128 | 328 KB | 2.62 MB | 41 KB |

（Llama 2 系列里只有 34B 和 70B 用了 GQA，7B 和 13B 还是 MHA。）

少存几倍，有两个好处。用 Llama-3-8B 算，放在一块 H100 SXM 显卡上：显存 80 GB，带宽 3.35 TB/s，也就是每秒能读 3350 GB。

**第一，同时服务更多人。** 参数约 8.03 B 个（1 B 是 10 亿），每个 2 字节，占 16.06 GB，显存还剩 63.94 GB。每条请求 8192 个 token，GQA 要存 $131{,}072 \times 8192$ 字节，约 1.07 GB，最多放 59 条；换成 MHA，一条 4.29 GB，只放得下 14 条。（只算了参数和 $k$、$v$。运行时还有别的东西要占显存，实际会再少一些。）

**第二，每个 token 写得更快。** 硬件那一讲说过，写一个 token 的时间主要花在从显存读数据上：时间 = 要读的大小 ÷ 带宽。每写一步，参数要读一遍，每条请求存下来的 $k$、$v$ 也要读一遍。同时处理 8 条请求时，$k$、$v$ 一共是 8.59 GB（GQA）或 34.36 GB（MHA）：

$$
\begin{aligned}
t_{\text{GQA}} &= \frac{ 16.06 + 8.59 }{3350} \\[2pt]
&\approx 0.00736\ \text{s} = 7.36\ \text{ms} \\[8pt]
t_{\text{MHA}} &= \frac{ 16.06 + 34.36 }{3350} \\[2pt]
&\approx 0.01505\ \text{s} = 15.05\ \text{ms}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 168" role="img" aria-label="Llama-3-8B 每写一个 token 读显存的时间">
<rect x="62.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><text x="82.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">读参数</text><rect x="158.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><text x="178.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--ok)"><tspan>读存下来的 </tspan><tspan font-style="italic">k</tspan><tspan>、</tspan><tspan font-style="italic">v</tspan></text><text x="52.0" y="56.0" font-size="16" text-anchor="end" style="fill:var(--fg)">MHA</text><rect x="62.0" y="36.0" width="104.1" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><rect x="167.1" y="36.0" width="224.9" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><text x="400.0" y="56.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">15.05 ms</text><text x="52.0" y="100.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">GQA</text><rect x="62.0" y="80.0" width="104.1" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><rect x="167.1" y="80.0" width="56.2" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><text x="231.3" y="100.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">7.36 ms</text><text x="52.0" y="144.0" font-size="16" text-anchor="end" style="fill:var(--fg)">MQA</text><rect x="62.0" y="124.0" width="104.1" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><rect x="167.1" y="124.0" width="7.0" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><text x="182.1" y="144.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">5.11 ms</text>
</svg>
<figcaption>图 13　Llama-3-8B，H100 SXM，8 条请求、每条 8192 个 token，每写一个 token 要读多久显存。灰色部分三种方案一样。</figcaption>
</figure>

每一步给每条请求写一个 token，1 s 是 1000 ms，所以每条请求每秒最多写 $1000 / 7.36 \approx 136$ 个 token（GQA），或 $1000 / 15.05 \approx 66$ 个（MHA），差了一倍。这是只算读显存的理论上限，没算计算本身的时间，真实速度会更低。

<details class="pause"><summary>停一下：同样 8 条请求，但每条只有 100 个 token，GQA 还能快一倍吗？</summary>

不能。GQA 要读的 $k$、$v$ 是 $131{,}072 \times 100 \times 8 \approx 0.10$ GB，MHA 是 0.42 GB，和 16.06 GB 的参数比都很小。两种方案每步分别要 4.8 ms 和 4.9 ms，只差约 2%。上下文越长、同时处理的请求越多，GQA 省得越明显。实验 05 里拖动上下文长度能看到两条线怎么分开。

</details>

## 第十四步：质量掉了多少

GQA 论文用 T5 模型做了对比。T5 XXL 有 64 个头，作者把它分别改成 1 组（MQA）和 8 组（GQA-8），再训练 5%，在摘要、翻译、问答共 7 个任务上打分取平均。作为对照，还有一个更小的、没改过的 T5 Large。时间是在 Google 的 TPUv4 芯片上测的：

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="GQA 论文里四个模型的推理时间与平均分">
<line x1="62.0" y1="226.0" x2="463.9" y2="226.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><path d="M472.0 226.0 L463.8 229.7 L463.8 222.3 z" style="fill:var(--muted)"/><line x1="62.0" y1="226.0" x2="62.0" y2="24.1" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><path d="M62.0 16.0 L65.7 24.2 L58.3 24.2 z" style="fill:var(--muted)"/><line x1="62" y1="201.5" x2="462" y2="201.5" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 5;fill:none"/><text x="54.0" y="206.5" font-size="15" text-anchor="end" style="fill:var(--muted)">46.0</text><line x1="62" y1="140.2" x2="462" y2="140.2" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 5;fill:none"/><text x="54.0" y="145.2" font-size="15" text-anchor="end" style="fill:var(--muted)">46.5</text><line x1="62" y1="79.0" x2="462" y2="79.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 5;fill:none"/><text x="54.0" y="84.0" font-size="15" text-anchor="end" style="fill:var(--muted)">47.0</text><text x="176.3" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.5 s</text><text x="290.6" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1.0 s</text><text x="404.9" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1.5 s</text><text x="70.0" y="16.0" font-size="15" text-anchor="start" style="fill:var(--muted)">7 个任务的平均分</text><text x="470.0" y="266.0" font-size="15" text-anchor="end" style="fill:var(--muted)">每个样本的推理时间</text><circle cx="407.1" cy="54.5" r="7" style="fill:var(--fg)"/><text x="427.1" y="38.5" font-size="15" text-anchor="end" style="fill:var(--fg)">MHA-XXL　1.51 s，47.2</text><circle cx="126.0" cy="66.7" r="7" style="fill:var(--ok)"/><text x="139.0" y="70.7" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">GQA-8-XXL　0.28 s，47.1</text><circle cx="116.9" cy="128.0" r="7" style="fill:var(--muted)"/><text x="129.9" y="126.0" font-size="15" text-anchor="start" style="fill:var(--muted)">MQA-XXL　0.24 s，46.6</text><circle cx="146.6" cy="201.5" r="7" style="fill:var(--muted)"/><text x="159.6" y="193.5" font-size="15" text-anchor="start" style="fill:var(--muted)">MHA-Large　0.37 s，46.0</text>
</svg>
<figcaption>图 14　越靠左越快，越靠上越好。GQA 几乎和最左的 MQA 一样快，又几乎和最高的 MHA-XXL 一样高。纵轴只画了 45.8 到 47.4 这一段，差距看上去被放大了。数据：Ainslie 等，2023，表 1。</figcaption>
</figure>

- **MHA-XXL**：47.2 分，每个样本（比如一篇要总结的文章）1.51 s。
- **GQA-8-XXL**：47.1 分，0.28 s。速度是 MHA-XXL 的 $1.51 / 0.28 \approx 5.4$ 倍，只低 0.1 分。
- **MQA-XXL**：46.6 分，0.24 s。速度是 6.3 倍，低 0.6 分。
- **MHA-Large**：46.0 分，0.37 s。换小模型来提速，反而比 MQA 更慢，分也更低。

GQA 只比 MQA 慢 0.04 s，却把丢掉的 0.6 分找回了 0.5 分。论文还提到，从头训练的 MQA 模型不太稳定，训练中误差（loss）经常突然跳高；由 MHA 改成的 GQA 没有遇到这个问题。（平均分把几种不同的打分方法混在一起，只适合比高低，不适合看绝对值。）

T5 不是现在常见的「只会往后写」的模型。Llama 2 论文补上了这一块：在 300 亿参数的模型上，MHA、MQA、GQA 各训练一个，并调整后面的 MLP，让总参数量差不多。结果 GQA 在多数测试上和 MHA 相当，平均好于 MQA。

Llama 2 为什么用 8 组，不干脆用 1 组？除了质量，论文还给了一个很实际的理由：他们把大模型拆到 8 块显卡上跑，每块卡负责一部分头。MQA 只有一组 $k$、$v$，不够分，直接的办法是给每块卡各复制一份，这样 8 块卡合起来存的就和 8 组的 GQA 一样多，却多损失了质量。

除了少存几组，还有另一条路：每个头照样有自己的 $k$、$v$，但存的时候把所有头的 $k$、$v$ 一起压成一个短得多的向量，用的时候再展开。这就是 DeepSeek 的 MLA，KV Cache 那一讲会讲到。

## 实验里讲了什么

0. **切头。** 选向量长度，拖头数 $h$，看 $W_Q$ 怎么横着切成 $h$ 块；每个头的维数变小，四个矩阵的参数合计不变。选 $d = 4$、$h = 2$ 就是本文的例子。
1. **各看各的。** 同一句话上六个头的份额热力图：四个按规则做的头，两个随机初始化、还没训练的头；句子可以改，可以开关「只能看前面」。
2. **拼接与 $W_O$。** 每一步的形状；用本文的 4 个 token 真算，验证「拼接再乘 $W_O$」等于「各头写各的再相加」，以及参数相同、头数不同，结果就不同。
3. **分组。** 拖 KV 头数 $g$，看哪些查询头共用哪一组 $k$、$v$，从 MHA 经过 GQA 到 MQA。
4. **KV cache 计算器。** 选模型或自己填参数，改上下文长度、同时处理的请求数、精度，比较三种方案要多少显存。
5. **带宽视角。** 每写一个 token，读参数和读 $k$、$v$ 各要多久，随上下文变长怎么变。
6. **两个头的小例子。** 本文的数字：拖动头 2 的 $q$，看头 1 受不受影响；再切换到「不切」「直接取平均」「再训练之后」，看两组份额和 $x'$ 怎么变。

## 和前后两讲的关系

注意力一讲拆开了一个头，上一讲给它补上了词序（RoPE）。这一讲把一个头切成很多个，又从推理的花费出发，让几个头共用一组 $k$、$v$。到这里，一层 Transformer 里「词和词交换信息」的部分就讲完了。下一讲是这一层的另一半：MLP，每个词拿着刚听来的信息，自己再加工一遍。再往后的 KV Cache 一讲接着算这里存下来的 $k$、$v$：组数已经减少了，怎么再把每个数压小。

## 延伸阅读

- Vaswani et al., *Attention Is All You Need* (2017)，多头注意力的出处，头数实验在表 3
- Clark, Khandelwal, Levy, Manning, *What Does BERT Look At? An Analysis of BERT's Attention* (2019)
- Shazeer, *Fast Transformer Decoding: One Write-Head is All You Need* (2019)，MQA
- Ainslie et al., *GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints* (2023)
- Touvron et al., *Llama 2: Open Foundation and Fine-Tuned Chat Models* (2023)，附录 A.2.1 有 MHA、MQA、GQA 的对比
- Meta, *The Llama 3 Herd of Models* (2024)
