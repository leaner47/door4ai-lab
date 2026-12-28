---
title: "随机数、平均与方差：很多个随机的数加起来，会有多大"
description: "抛 100 次硬币，正面记 +1，反面记 −1，加起来一般离 0 有多远？从抛一次算起：平均、方差、标准差各量什么，两次的方差为什么能直接加，于是 100 次一般只差 10；柱子怎么长成钟形，取平均为什么越来越集中；最后用到大模型里：两串随机数的点积有多大，参数一开始该取多大。"
pubDate: 2026-12-28
tags: ["入门", "数学", "方差", "正态分布"]
lab: /labs/random-variance/
series: ai-mastery
order: 4.8
---

<!-- 本文由 labs-src/random-variance/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

随机的数有正有负，加在一起会互相抵消。所以 $n$ 个加起来，一般不是一个的 $n$ 倍，只有 $\sqrt{n}$ 倍；要是取平均，就缩到 $1/\sqrt{n}$。「一般有多大」用**标准差**来量，它的平方叫**方差**。整件事只靠一条规则：互不影响的随机数相加，方差直接相加。

$$
\operatorname{Var}(a+b) = \operatorname{Var}(a) + \operatorname{Var}(b)
$$

这一讲只用一枚硬币，把这条规则从头算出来。

## 从一个问题开始

大模型里到处是随机的数。上一讲说过，矩阵里的参数，训练开始时都是随机数；而每做一次点积，就要把几百几千个乘积加起来。加出来的数一般有多大，是要紧的事：太大了，取指数会溢出（上一讲第十四步算过，float32 里分数超过 88.72 就存不下）；太小了，一层一层传下去就什么都不剩。

先把问题缩小到一枚硬币。抛 100 次，正面记 $+1$，反面记 $-1$，100 个数加起来，大约是多少？

正反机会一样，很容易想到 0。让电脑真的抛 10 轮，每轮 100 次，10 个和依次是：

$$
\begin{aligned}
&{}{-8},\ {6},\ {4},\ {6},\ {-6}, \\
&{}{-10},\ {12},\ {-12},\ {-22},\ {0}
\end{aligned}
$$

只有一轮正好是 0。最大可能是 100（次次正面），可是一轮都没有接近。它们离 0 的距离，一般在 10 上下，有的多，有的少。

这个「10 上下」能算出来吗？能。下面从抛 1 次开始，一步一步算。

## 第一步：抛一次，平均是 0

抛一次的结果记作 $x$。它有两种可能：$+1$ 和 $-1$，机会各占一半。

「平均」大家都会算：把一串数加起来，除以个数。可现在硬币还没抛，$x$ 还不是一个确定的数，怎么算它的平均？

想象抛 1000 次，再把结果取平均。大约 500 次是 $+1$，500 次是 $-1$，平均是 $\frac{500 \times (+1) + 500 \times (-1)}{1000}$。拆成两项，每个值前面乘的都是 $\frac{500}{1000} = \frac{1}{2}$，正是它的机会。所以不用真的抛：**每个可能的值乘上它的机会，再加起来**，就是平均。

$$
\begin{aligned}
\overline{x} &= \frac{1}{2} \times (+1) + \frac{1}{2} \times (-1) \\
&= 0.5 - 0.5 = 0
\end{aligned}
$$

字母上面画一条横线，$\overline{x}$，读作「$x$ 的平均」。

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="两种结果各占一半机会，平均在正中间">
<rect x="96.0" y="50.0" width="68.0" height="72.0" rx="3" style="fill:var(--accent)"/><text x="130.0" y="40.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">机会 1/2</text><text x="130.0" y="92.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--bg)">−1</text><rect x="316.0" y="50.0" width="68.0" height="72.0" rx="3" style="fill:var(--accent)"/><text x="350.0" y="40.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">机会 1/2</text><text x="350.0" y="92.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><line x1="60.0" y1="123.0" x2="420.0" y2="123.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M240.0 125.0 l10 16.0 h-20 z" style="fill:var(--ok)"/><text x="240.0" y="162.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">平均 0</text>
</svg>
<figcaption>图 1　两根一样重的柱子放在 −1 和 +1，绿色的支点放在 0，两边正好平衡。这个支点就是平均。</figcaption>
</figure>

机会不一样时也照这个算。假如硬币做得不匀，正面的机会是 0.75，平均就是 $0.75 \times 1 + 0.25 \times (-1) = 0.5$，支点往 $+1$ 那边挪。这一讲后面都用匀的硬币。

## 第二步：一般偏多远？方差和标准差

平均是 0，可是抛一次永远得不到 0，每次都偏出去 1。光有平均不够。

再看另一种记法：正面记 $+3$，反面记 $-3$。它的平均是 $\frac{1}{2} \times 3 + \frac{1}{2} \times (-3) = 0$，也是 0，可每次都偏出去 3。两种记法平均一样，散开的程度差 3 倍。我们需要第二个数，专门说「一般偏离平均多远」。

直接把偏离取平均行不行？记 $\pm 1$ 时，偏离是 $+1$ 和 $-1$，平均是 0；记 $\pm 3$ 时，偏离是 $+3$ 和 $-3$，平均还是 0。正负抵消，什么也看不出来。

所以先平方，把负号去掉，再取平均：

| 记法 | 偏离的平方 | 取平均 |
| --- | --- | --- |
| $\pm 1$ | $1^2 = 1$，$(-1)^2 = 1$ | $(1 + 1)/2 = 1$ |
| $\pm 3$ | $3^2 = 9$，$(-3)^2 = 9$ | $(9 + 9)/2 = 9$ |

**离平均的距离，平方，再平均**，这个数叫**方差**，写作 $\operatorname{Var}$（variance 的缩写）：

$$
\operatorname{Var}(x) = \overline{(x - \overline{x})^2}
$$

平均是 0 的时候，$x - \overline{x}$ 就是 $x$ 自己，式子更短：方差就是「平方的平均」，$\operatorname{Var}(x) = \overline{x^2}$。这一讲大多数时候用的是这一句。

记 $\pm 3$ 时一般偏 3，方差却是 9，因为中间平方过。想回到原来的尺度，再开根号，得到**标准差**，写作 $\operatorname{std}$（standard deviation 的缩写）：

$$
\operatorname{std}(x) = \sqrt{\operatorname{Var}(x)}
$$

代进去，$\sqrt{1} = 1$，$\sqrt{9} = 3$，正好是两种记法各自偏出去的距离。

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="两种记法平均都是 0，但一个一般偏离 1，一个一般偏离 3">
<line x1="60.0" y1="52.0" x2="420.0" y2="52.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="90.0" y1="48.0" x2="90.0" y2="56.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="140.0" y1="48.0" x2="140.0" y2="56.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="190.0" y1="48.0" x2="190.0" y2="56.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="240.0" y1="48.0" x2="240.0" y2="56.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="290.0" y1="48.0" x2="290.0" y2="56.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="340.0" y1="48.0" x2="340.0" y2="56.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="390.0" y1="48.0" x2="390.0" y2="56.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><circle cx="190.0" cy="52" r="9" style="fill:var(--accent)"/><text x="190.0" y="34.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="290.0" cy="52" r="9" style="fill:var(--accent)"/><text x="290.0" y="34.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">+1</text><path d="M240.0 55.0 l7 11.2 h-14 z" style="fill:var(--ok)"/><line x1="240.0" y1="82.0" x2="290.0" y2="82.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="240.0" y1="76.0" x2="240.0" y2="88.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="290.0" y1="76.0" x2="290.0" y2="88.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="302.0" y="87.0" font-size="16" text-anchor="start" style="fill:var(--warn)">标准差 1</text><text x="14.0" y="57.0" font-size="16" text-anchor="start" style="fill:var(--fg)">记 ±1</text><line x1="60.0" y1="156.0" x2="420.0" y2="156.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="90.0" y1="152.0" x2="90.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="140.0" y1="152.0" x2="140.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="190.0" y1="152.0" x2="190.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="240.0" y1="152.0" x2="240.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="290.0" y1="152.0" x2="290.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="340.0" y1="152.0" x2="340.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="390.0" y1="152.0" x2="390.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><circle cx="90.0" cy="156" r="9" style="fill:var(--accent)"/><text x="90.0" y="138.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−3</text><circle cx="390.0" cy="156" r="9" style="fill:var(--accent)"/><text x="390.0" y="138.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">+3</text><path d="M240.0 159.0 l7 11.2 h-14 z" style="fill:var(--ok)"/><line x1="240.0" y1="186.0" x2="390.0" y2="186.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="240.0" y1="180.0" x2="240.0" y2="192.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="390.0" y1="180.0" x2="390.0" y2="192.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="402.0" y="191.0" font-size="16" text-anchor="start" style="fill:var(--warn)">标准差 3</text><text x="14.0" y="161.0" font-size="16" text-anchor="start" style="fill:var(--fg)">记 ±3</text>
</svg>
<figcaption>图 2　两种记法的平均都是 0（绿色支点），散开的程度差 3 倍。橙色横杠是标准差：一般偏离平均多远。</figcaption>
</figure>

现在可以给开头那 10 个和算一个「一般离 0 多远」了。每个数平方，再相加：

$$
\begin{aligned}
&64 + 36 + 16 + 36 + 36 \\
&\quad + 100 + 144 + 144 + 484 + 0 \\
&= 1{,}060
\end{aligned}
$$

除以 10 是 106，开根号是 10.3。「10 上下」这个感觉没有错。后面要做的，是不抛硬币就把 10 算出来。

（后面有的讲把平均叫「均值」，记作 $\mu$；标准差记作 $\sigma$，方差就是 $\sigma^2$。说的是同样的东西。）

<details class="pause"><summary>停一下：正面记 1，反面记 0（像一道题答对得 1 分、答错得 0 分），平均、方差、标准差各是多少？</summary>

平均：$\frac{1}{2} \times 1 + \frac{1}{2} \times 0 = 0.5$。

这次平均不是 0，要先减掉它。$1$ 离 $0.5$ 是 $0.5$，$0$ 离 $0.5$ 是 $-0.5$，平方都是 $0.25$。方差是 $(0.25 + 0.25)/2 = 0.25$，标准差是 $\sqrt{0.25} = 0.5$。

</details>

## 第三步：抛两次，方差是 2

第一次的结果记作 $a$，第二次记作 $b$，看和 $a + b$。两次一共 4 种结果，每种机会都是 $\frac{1}{2} \times \frac{1}{2} = \frac{1}{4}$：

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="抛两次的四种结果、和、平方，以及平方的平均">
<circle cx="31.0" cy="24.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="31.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="65.0" cy="24.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="65.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><text x="48.0" y="64.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">和 +2</text><rect x="18.0" y="90.0" width="60.0" height="60.0" rx="2" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="48.0" y="125.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">4</text><circle cx="123.0" cy="24.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="123.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="157.0" cy="24.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="157.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><text x="140.0" y="64.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">和 0</text><circle cx="140" cy="147" r="3" style="fill:var(--warn)"/><text x="140.0" y="136.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><circle cx="215.0" cy="24.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="215.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="249.0" cy="24.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="249.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><text x="232.0" y="64.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">和 0</text><circle cx="232" cy="147" r="3" style="fill:var(--warn)"/><text x="232.0" y="136.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><circle cx="307.0" cy="24.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="307.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="341.0" cy="24.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="341.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><text x="324.0" y="64.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">和 −2</text><rect x="294.0" y="90.0" width="60.0" height="60.0" rx="2" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="324.0" y="125.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">4</text><text x="430.0" y="29.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">四个平方</text><text x="430.0" y="64.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">取平均</text><rect x="408.8" y="107.6" width="42.4" height="42.4" rx="2" style="fill:none;stroke:var(--ok);stroke-width:2.6"/><text x="430.0" y="133.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">2</text><line x1="408.8" y1="166.0" x2="451.2" y2="166.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="408.8" y1="160.0" x2="408.8" y2="172.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="451.2" y1="160.0" x2="451.2" y2="172.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="430.0" y="192.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">边长 1.41</text><text x="186.0" y="174.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">方块的边长 = 离 0 的距离，面积 = 平方</text>
</svg>
<figcaption>图 3　实心圆是正面，空心圆是反面。橙色方块的面积是「离 0 的距离」的平方：4、0、0、4。绿色方块是它们的平均，面积 2 是方差，边长 1.41 是标准差。</figcaption>
</figure>

机会相同，直接取平均就行。和的平均是 $(2 + 0 + 0 - 2)/4 = 0$。方差是平方的平均：

$$
\operatorname{Var}(a+b) = \frac{4 + 0 + 0 + 4}{4} = 2
$$

标准差是 $\sqrt{2} \approx 1.414$。

抛一次的方差是 1，抛两次的方差是 2，正好是 $1 + 1$。标准差就没有这么整齐：$1 + 1 = 2$，实际只有 1.414。所以能直接加的是方差，不是标准差。

这也是当初选平方、不选绝对值的原因。用绝对值也能去掉负号：抛一次，绝对值的平均是 1；抛两次，是 $(2 + 0 + 0 + 2)/4 = 1$，不等于 $1 + 1$，没有这样的规律。

## 第四步：为什么方差能直接相加

$2 = 1 + 1$ 是不是碰巧？把平方展开看：

$$
\begin{aligned}
(a+b)^2 &= (a+b) \times (a+b) \\
&= a^2 + ab + ba + b^2 \\
&= a^2 + 2ab + b^2
\end{aligned}
$$

一个平方变成了三项。4 种结果，每种都这样拆开：

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="四种结果逐行展开 (a+b) 的平方，再逐列取平均">
<text x="40.0" y="28.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">a</tspan></text><text x="82.0" y="28.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">b</tspan></text><text x="168.0" y="28.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">a</tspan>²</text><text x="250.0" y="28.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">2<tspan font-style="italic">a</tspan><tspan font-style="italic">b</tspan></text><text x="332.0" y="28.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">b</tspan>²</text><text x="428.0" y="28.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">(<tspan font-style="italic">a</tspan>+<tspan font-style="italic">b</tspan>)²</text><text x="209.0" y="28.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">+</text><text x="291.0" y="28.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">+</text><text x="376.0" y="28.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><rect x="217.0" y="40.0" width="66.0" height="156.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><circle cx="40.0" cy="58.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="40.0" y="63.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="82.0" cy="58.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="82.0" y="63.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><text x="168.0" y="64.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="250.0" y="64.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">+2</text><text x="332.0" y="64.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="428.0" y="64.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">4</text><circle cx="40.0" cy="96.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="40.0" y="101.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="82.0" cy="96.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="82.0" y="101.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><text x="168.0" y="102.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="250.0" y="102.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">−2</text><text x="332.0" y="102.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="428.0" y="102.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0</text><circle cx="40.0" cy="134.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="40.0" y="139.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="82.0" cy="134.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="82.0" y="139.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><text x="168.0" y="140.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="250.0" y="140.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">−2</text><text x="332.0" y="140.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="428.0" y="140.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0</text><circle cx="40.0" cy="172.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="40.0" y="177.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="82.0" cy="172.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="82.0" y="177.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><text x="168.0" y="178.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="250.0" y="178.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">+2</text><text x="332.0" y="178.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">1</text><text x="428.0" y="178.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">4</text><text x="61.0" y="228.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">平均</text><text x="168.0" y="228.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--ok)">1</text><text x="250.0" y="228.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0</text><text x="332.0" y="228.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--ok)">1</text><text x="428.0" y="228.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--ok)">2</text><text x="209.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">+</text><text x="291.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">+</text><text x="376.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text>
</svg>
<figcaption>图 4　四种结果逐行展开，再逐列取平均。看框起来的那一列：两个 +2、两个 −2，平均是 0，只剩左右两列的 1 + 1 = 2。</figcaption>
</figure>

逐列看。$a^2$ 永远是 1，$b^2$ 也永远是 1。中间的 $2ab$，两枚同面是 $+2$，两枚不同面是 $-2$，4 种结果里各占两种，平均正好是 0。

「先逐行相加再平均」和「先逐列平均再相加」是同一堆数，结果一样。所以：

$$
\begin{aligned}
\overline{(a+b)^2} &= \overline{a^2} + 2\,\overline{ab} + \overline{b^2} \\
&= 1 + 0 + 1 = 2
\end{aligned}
$$

左边是和的方差，右边第一项是 $a$ 的方差，第三项是 $b$ 的方差。只要中间那项的平均是 0，方差就能直接相加。

那么 $ab$ 的平均为什么是 0？先固定 $a = +1$：$b$ 还是一半 $+1$、一半 $-1$，$ab$ 也就一半 $+1$、一半 $-1$，平均 0。再固定 $a = -1$，同样是 0。这里用到了一个前提：**知道了第一枚的结果，第二枚仍然是一半一半**。这叫两个数**互不影响**，数学上叫「独立」；后面几讲写「互不相关的随机数」时，指的就是这件事。

于是得到开头那条规则：

$$
\operatorname{Var}(a+b) = \operatorname{Var}(a) + \operatorname{Var}(b)
$$

换成别的随机数，只要平均是 0，也一样：不管 $a$ 是哪个数，$b$ 的平均都是 0，$ab$ 的平均就还是 0。平均不是 0 的，先各自减掉平均。和的平均等于两个平均相加，所以和离平均的距离，正好是两个距离相加；把上面的 $a$、$b$ 换成这两个距离，每一步都照旧。

前提不成立会怎样？让第二枚不自己抛，而是照抄第一枚，或者永远和第一枚相反：

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="第二枚硬币和第一枚的三种关系下，和的分布与方差">
<text x="80.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">各抛各的</text><line x1="14.0" y1="150.0" x2="146.0" y2="150.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="13.0" y="125.0" width="30.0" height="25.0" rx="3" style="fill:var(--accent)"/><text x="28.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−2</text><rect x="65.0" y="100.0" width="30.0" height="50.0" rx="3" style="fill:var(--accent)"/><text x="80.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="117.0" y="125.0" width="30.0" height="25.0" rx="3" style="fill:var(--accent)"/><text x="132.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2</text><text x="80.0" y="198.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">方差 2</text><text x="80.0" y="222.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">标准差 1.41</text><text x="240.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">照抄第一枚</text><line x1="174.0" y1="150.0" x2="306.0" y2="150.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="173.0" y="100.0" width="30.0" height="50.0" rx="3" style="fill:var(--accent)"/><text x="188.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−2</text><text x="240.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="277.0" y="100.0" width="30.0" height="50.0" rx="3" style="fill:var(--accent)"/><text x="292.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2</text><text x="240.0" y="198.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">方差 4</text><text x="240.0" y="222.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">标准差 2</text><text x="400.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">和第一枚相反</text><line x1="334.0" y1="150.0" x2="466.0" y2="150.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="348.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−2</text><rect x="385.0" y="50.0" width="30.0" height="100.0" rx="3" style="fill:var(--accent)"/><text x="400.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="452.0" y="169.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2</text><text x="400.0" y="198.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">方差 0</text><text x="400.0" y="222.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">标准差 0</text>
</svg>
<figcaption>图 5　柱子的高度是机会，横轴是两枚的和。只有「各抛各的」时，方差才是 1 + 1。</figcaption>
</figure>

- **照抄**：两枚总是同面，$2ab$ 永远是 $+2$，方差是 $1 + 2 + 1 = 4$，标准差是 2。一点都没有抵消，等于一枚硬币算了两遍。
- **相反**：两枚总是不同面，$2ab$ 永远是 $-2$，方差是 $1 - 2 + 1 = 0$。和永远是 0，全抵消了。

所以用这条规则之前，先问一句：这些数真的互不影响吗？

<details class="pause"><summary>停一下：抛 3 次，和的方差是多少？先用规则算，再把 8 种结果列出来验证。</summary>

用规则：把前两次的和 $a + b$ 当成一个数，它的方差是 2。第三次 $c$ 和它互不影响，方差再加 1，得 $2 + 1 = 3$。

验证：8 种结果里，$+3$ 和 $-3$ 各 1 种，$+1$ 和 $-1$ 各 3 种。平方加起来是 $9 + 9 + 3 \times 1 + 3 \times 1 = 24$，除以 8 是 3，对上了。

</details>

## 第五步：抛 4 次，再到抛 $n$ 次

第四次照样再加 1，所以抛 4 次的方差应该是 4。$2 \times 2 \times 2 \times 2 = 16$ 种结果，还能全部列出来看：

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="抛四次的十六种结果按和排成五列">
<circle cx="394.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="411.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="428.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="445.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="420.0" y="192.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">+4</text><text x="420.0" y="137.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1 种</text><circle cx="304.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="321.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="338.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="355.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="304.5" cy="135.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="321.5" cy="135.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="338.5" cy="135.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="355.5" cy="135.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="304.5" cy="112.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="321.5" cy="112.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="338.5" cy="112.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="355.5" cy="112.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="304.5" cy="89.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="321.5" cy="89.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="338.5" cy="89.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="355.5" cy="89.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="330.0" y="192.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">+2</text><text x="330.0" y="68.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4 种</text><circle cx="214.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="231.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="248.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="265.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="214.5" cy="135.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="231.5" cy="135.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="248.5" cy="135.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="265.5" cy="135.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="214.5" cy="112.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="231.5" cy="112.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="248.5" cy="112.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="265.5" cy="112.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="214.5" cy="89.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="231.5" cy="89.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="248.5" cy="89.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="265.5" cy="89.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="214.5" cy="66.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="231.5" cy="66.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="248.5" cy="66.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="265.5" cy="66.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="214.5" cy="43.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="231.5" cy="43.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="248.5" cy="43.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="265.5" cy="43.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="240.0" y="192.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">0</text><text x="240.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">6 种</text><circle cx="124.5" cy="158.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="141.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="158.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="175.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="124.5" cy="135.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="141.5" cy="135.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="158.5" cy="135.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="175.5" cy="135.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="124.5" cy="112.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="141.5" cy="112.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="158.5" cy="112.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><circle cx="175.5" cy="112.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="124.5" cy="89.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="141.5" cy="89.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="158.5" cy="89.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="175.5" cy="89.0" r="6.5" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="150.0" y="192.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−2</text><text x="150.0" y="68.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4 种</text><circle cx="34.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="51.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="68.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><circle cx="85.5" cy="158.0" r="6.5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="60.0" y="192.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−4</text><text x="60.0" y="137.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1 种</text><line x1="14.0" y1="172.0" x2="466.0" y2="172.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M240.0 198.0 l7 11.2 h-14 z" style="fill:var(--ok)"/><line x1="150.0" y1="222.0" x2="330.0" y2="222.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="150.0" y1="216.0" x2="150.0" y2="228.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="330.0" y1="216.0" x2="330.0" y2="228.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="342.0" y="227.0" font-size="16" text-anchor="start" style="fill:var(--warn)">标准差 2</text>
</svg>
<figcaption>图 6　抛 4 次的 16 种结果，按「和」排成 5 列，每行 4 个圆是一种结果。橙色横杠是标准差：左右各 2。</figcaption>
</figure>

从左到右，和是 $-4$、$-2$、$0$、$2$、$4$，各有 1、4、6、4、1 种。平方分别是 16、4、0、4、16，乘上各自的种数，加起来除以 16：

$$
\begin{aligned}
&1 \times 16 + 4 \times 4 + 6 \times 0 \\
&\quad + 4 \times 4 + 1 \times 16 \\
&= 16 + 16 + 0 + 16 + 16 = 64 \\[4pt]
&\frac{64}{16} = 4
\end{aligned}
$$

方差是 4，标准差是 $\sqrt{4} = 2$。

每多抛一次，方差就加 1。抛 $n$ 次，和的方差与标准差是：

$$
\operatorname{Var} = \underbrace{1 + 1 + \cdots + 1}_{n \text{ 个}} = n
$$

$$
\operatorname{std} = \sqrt{n}
$$

开头的问题有答案了：抛 100 次，和一般离 0 是 $\sqrt{100} = 10$。前面真抛的 10 轮量出来是 10.3。

## 第六步：$\sqrt{n}$ 涨得有多慢

$\sqrt{n}$ 有个特点：$n$ 变成 4 倍，它只变成 2 倍。多列几个：

| 抛的次数 $n$ | 最大可能 $n$ | 一般 $\sqrt{n}$ |
| --- | --- | --- |
| 4 | 4 | 2 |
| 16 | 16 | 4 |
| 64 | 64 | 8 |
| 128 | 128 | 11.3 |
| 4096 | 4096 | 64 |

抛 4 次，一般是最大可能的一半；抛 4096 次，一般只有最大可能的六十四分之一。抛得越多，被抵消掉的比例越大。

把「边抛边加」画出来最清楚。横轴是抛了几次，纵轴是到这时候为止的和：

<figure class="fig">
<svg viewBox="0 0 480 282" role="img" aria-label="二十条真实的累加路径和正负根号 n 的曲线">
<line x1="40.0" y1="136.0" x2="406.0" y2="136.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="34.0" y="251.0" font-size="14" text-anchor="end" style="fill:var(--muted)">−40</text><text x="34.0" y="196.0" font-size="14" text-anchor="end" style="fill:var(--muted)">−20</text><text x="34.0" y="86.0" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><text x="34.0" y="31.0" font-size="14" text-anchor="end" style="fill:var(--muted)">40</text><text x="34.0" y="141.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><polyline points="40.0,136.0 42.9,133.2 45.7,136.0 48.6,133.2 51.4,136.0 54.3,138.8 57.2,136.0 60.0,133.2 62.9,130.5 65.7,127.8 68.6,130.5 71.5,133.2 74.3,130.5 77.2,127.8 80.0,130.5 82.9,133.2 85.8,130.5 88.6,127.8 91.5,130.5 94.3,127.8 97.2,125.0 100.0,127.8 102.9,130.5 105.8,127.8 108.6,125.0 111.5,127.8 114.3,130.5 117.2,133.2 120.1,130.5 122.9,133.2 125.8,136.0 128.6,133.2 131.5,130.5 134.4,127.8 137.2,130.5 140.1,133.2 142.9,130.5 145.8,133.2 148.7,130.5 151.5,133.2 154.4,136.0 157.2,133.2 160.1,136.0 163.0,138.8 165.8,141.5 168.7,144.2 171.5,147.0 174.4,144.2 177.2,141.5 180.1,144.2 183.0,147.0 185.8,144.2 188.7,141.5 191.5,138.8 194.4,141.5 197.3,144.2 200.1,147.0 203.0,149.8 205.8,147.0 208.7,144.2 211.6,141.5 214.4,144.2 217.3,141.5 220.1,144.2 223.0,147.0 225.9,144.2 228.7,147.0 231.6,149.8 234.4,152.5 237.3,149.8 240.2,152.5 243.0,149.8 245.9,147.0 248.7,144.2 251.6,147.0 254.5,144.2 257.3,141.5 260.2,144.2 263.0,141.5 265.9,144.2 268.8,147.0 271.6,144.2 274.5,141.5 277.3,144.2 280.2,141.5 283.0,144.2 285.9,147.0 288.8,144.2 291.6,147.0 294.5,149.8 297.3,152.5 300.2,149.8 303.1,152.5 305.9,149.8 308.8,152.5 311.6,149.8 314.5,152.5 317.4,155.2 320.2,152.5 323.1,155.2 325.9,158.0 328.8,155.2 331.7,158.0 334.5,155.2 337.4,158.0 340.2,155.2 343.1,158.0 346.0,155.2 348.8,158.0 351.7,160.8 354.5,163.5 357.4,160.8 360.2,163.5 363.1,160.8 366.0,163.5 368.8,160.8 371.7,158.0 374.5,155.2 377.4,152.5 380.3,149.8 383.1,147.0 386.0,144.2 388.8,141.5 391.7,144.2 394.6,141.5 397.4,144.2 400.3,141.5 403.1,138.8 406.0,141.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,136.0 48.6,138.8 51.4,136.0 54.3,133.2 57.2,136.0 60.0,138.8 62.9,141.5 65.7,138.8 68.6,136.0 71.5,138.8 74.3,141.5 77.2,138.8 80.0,141.5 82.9,138.8 85.8,141.5 88.6,138.8 91.5,136.0 94.3,133.2 97.2,136.0 100.0,138.8 102.9,136.0 105.8,133.2 108.6,130.5 111.5,133.2 114.3,136.0 117.2,133.2 120.1,136.0 122.9,133.2 125.8,136.0 128.6,133.2 131.5,136.0 134.4,133.2 137.2,136.0 140.1,138.8 142.9,136.0 145.8,138.8 148.7,136.0 151.5,133.2 154.4,136.0 157.2,138.8 160.1,141.5 163.0,144.2 165.8,147.0 168.7,144.2 171.5,147.0 174.4,149.8 177.2,152.5 180.1,155.2 183.0,152.5 185.8,155.2 188.7,152.5 191.5,149.8 194.4,152.5 197.3,149.8 200.1,152.5 203.0,149.8 205.8,147.0 208.7,149.8 211.6,152.5 214.4,155.2 217.3,158.0 220.1,155.2 223.0,152.5 225.9,149.8 228.7,147.0 231.6,144.2 234.4,147.0 237.3,144.2 240.2,147.0 243.0,149.8 245.9,147.0 248.7,144.2 251.6,141.5 254.5,138.8 257.3,141.5 260.2,144.2 263.0,147.0 265.9,144.2 268.8,141.5 271.6,138.8 274.5,136.0 277.3,138.8 280.2,141.5 283.0,138.8 285.9,136.0 288.8,138.8 291.6,136.0 294.5,133.2 297.3,136.0 300.2,138.8 303.1,136.0 305.9,133.2 308.8,136.0 311.6,138.8 314.5,136.0 317.4,138.8 320.2,141.5 323.1,138.8 325.9,141.5 328.8,144.2 331.7,141.5 334.5,138.8 337.4,136.0 340.2,138.8 343.1,141.5 346.0,144.2 348.8,147.0 351.7,144.2 354.5,141.5 357.4,144.2 360.2,147.0 363.1,149.8 366.0,147.0 368.8,144.2 371.7,147.0 374.5,144.2 377.4,141.5 380.3,138.8 383.1,141.5 386.0,144.2 388.8,147.0 391.7,149.8 394.6,147.0 397.4,144.2 400.3,141.5 403.1,144.2 406.0,141.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,136.0 48.6,138.8 51.4,136.0 54.3,133.2 57.2,136.0 60.0,138.8 62.9,141.5 65.7,138.8 68.6,136.0 71.5,133.2 74.3,130.5 77.2,133.2 80.0,136.0 82.9,138.8 85.8,141.5 88.6,144.2 91.5,147.0 94.3,144.2 97.2,147.0 100.0,149.8 102.9,152.5 105.8,149.8 108.6,152.5 111.5,149.8 114.3,147.0 117.2,144.2 120.1,147.0 122.9,149.8 125.8,147.0 128.6,149.8 131.5,147.0 134.4,144.2 137.2,147.0 140.1,144.2 142.9,147.0 145.8,149.8 148.7,152.5 151.5,149.8 154.4,152.5 157.2,149.8 160.1,147.0 163.0,144.2 165.8,147.0 168.7,144.2 171.5,141.5 174.4,138.8 177.2,141.5 180.1,138.8 183.0,136.0 185.8,133.2 188.7,136.0 191.5,133.2 194.4,136.0 197.3,138.8 200.1,136.0 203.0,138.8 205.8,136.0 208.7,138.8 211.6,141.5 214.4,138.8 217.3,141.5 220.1,144.2 223.0,147.0 225.9,149.8 228.7,152.5 231.6,155.2 234.4,158.0 237.3,160.8 240.2,158.0 243.0,160.8 245.9,158.0 248.7,160.8 251.6,163.5 254.5,166.2 257.3,169.0 260.2,166.2 263.0,163.5 265.9,160.8 268.8,163.5 271.6,166.2 274.5,169.0 277.3,166.2 280.2,169.0 283.0,171.8 285.9,169.0 288.8,171.8 291.6,169.0 294.5,166.2 297.3,163.5 300.2,160.8 303.1,163.5 305.9,160.8 308.8,158.0 311.6,155.2 314.5,158.0 317.4,160.8 320.2,158.0 323.1,155.2 325.9,152.5 328.8,149.8 331.7,147.0 334.5,144.2 337.4,147.0 340.2,144.2 343.1,141.5 346.0,144.2 348.8,141.5 351.7,144.2 354.5,141.5 357.4,138.8 360.2,141.5 363.1,138.8 366.0,136.0 368.8,138.8 371.7,136.0 374.5,133.2 377.4,136.0 380.3,133.2 383.1,130.5 386.0,133.2 388.8,136.0 391.7,133.2 394.6,136.0 397.4,133.2 400.3,130.5 403.1,133.2 406.0,136.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,141.5 48.6,144.2 51.4,141.5 54.3,144.2 57.2,141.5 60.0,144.2 62.9,141.5 65.7,144.2 68.6,141.5 71.5,144.2 74.3,141.5 77.2,138.8 80.0,136.0 82.9,133.2 85.8,130.5 88.6,127.8 91.5,125.0 94.3,122.2 97.2,125.0 100.0,122.2 102.9,125.0 105.8,127.8 108.6,130.5 111.5,127.8 114.3,125.0 117.2,122.2 120.1,125.0 122.9,127.8 125.8,130.5 128.6,133.2 131.5,130.5 134.4,127.8 137.2,130.5 140.1,133.2 142.9,136.0 145.8,138.8 148.7,136.0 151.5,133.2 154.4,136.0 157.2,133.2 160.1,130.5 163.0,133.2 165.8,136.0 168.7,138.8 171.5,136.0 174.4,133.2 177.2,130.5 180.1,133.2 183.0,130.5 185.8,127.8 188.7,125.0 191.5,122.2 194.4,125.0 197.3,122.2 200.1,125.0 203.0,122.2 205.8,119.5 208.7,116.8 211.6,114.0 214.4,116.8 217.3,114.0 220.1,111.2 223.0,108.5 225.9,111.2 228.7,108.5 231.6,105.8 234.4,108.5 237.3,105.8 240.2,108.5 243.0,111.2 245.9,114.0 248.7,116.8 251.6,114.0 254.5,111.2 257.3,114.0 260.2,116.8 263.0,114.0 265.9,116.8 268.8,119.5 271.6,116.8 274.5,119.5 277.3,122.2 280.2,119.5 283.0,116.8 285.9,114.0 288.8,116.8 291.6,119.5 294.5,122.2 297.3,125.0 300.2,127.8 303.1,130.5 305.9,133.2 308.8,130.5 311.6,133.2 314.5,136.0 317.4,133.2 320.2,130.5 323.1,133.2 325.9,136.0 328.8,138.8 331.7,136.0 334.5,138.8 337.4,136.0 340.2,133.2 343.1,130.5 346.0,127.8 348.8,130.5 351.7,127.8 354.5,130.5 357.4,127.8 360.2,130.5 363.1,127.8 366.0,130.5 368.8,127.8 371.7,125.0 374.5,122.2 377.4,119.5 380.3,116.8 383.1,114.0 386.0,116.8 388.8,119.5 391.7,116.8 394.6,114.0 397.4,111.2 400.3,108.5 403.1,105.8 406.0,103.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,136.0 48.6,138.8 51.4,141.5 54.3,144.2 57.2,141.5 60.0,138.8 62.9,136.0 65.7,133.2 68.6,130.5 71.5,127.8 74.3,125.0 77.2,127.8 80.0,130.5 82.9,127.8 85.8,125.0 88.6,122.2 91.5,125.0 94.3,127.8 97.2,130.5 100.0,133.2 102.9,136.0 105.8,138.8 108.6,141.5 111.5,138.8 114.3,136.0 117.2,133.2 120.1,130.5 122.9,133.2 125.8,130.5 128.6,133.2 131.5,130.5 134.4,133.2 137.2,130.5 140.1,133.2 142.9,136.0 145.8,138.8 148.7,136.0 151.5,133.2 154.4,130.5 157.2,133.2 160.1,130.5 163.0,127.8 165.8,125.0 168.7,122.2 171.5,119.5 174.4,116.8 177.2,119.5 180.1,122.2 183.0,125.0 185.8,122.2 188.7,125.0 191.5,127.8 194.4,125.0 197.3,122.2 200.1,125.0 203.0,127.8 205.8,130.5 208.7,133.2 211.6,130.5 214.4,133.2 217.3,130.5 220.1,133.2 223.0,130.5 225.9,133.2 228.7,130.5 231.6,127.8 234.4,130.5 237.3,133.2 240.2,130.5 243.0,127.8 245.9,130.5 248.7,127.8 251.6,125.0 254.5,122.2 257.3,119.5 260.2,122.2 263.0,119.5 265.9,116.8 268.8,119.5 271.6,122.2 274.5,119.5 277.3,116.8 280.2,114.0 283.0,111.2 285.9,108.5 288.8,111.2 291.6,108.5 294.5,111.2 297.3,114.0 300.2,116.8 303.1,114.0 305.9,116.8 308.8,119.5 311.6,122.2 314.5,125.0 317.4,122.2 320.2,119.5 323.1,122.2 325.9,119.5 328.8,122.2 331.7,125.0 334.5,122.2 337.4,119.5 340.2,116.8 343.1,114.0 346.0,111.2 348.8,108.5 351.7,105.8 354.5,108.5 357.4,105.8 360.2,103.0 363.1,100.2 366.0,97.5 368.8,100.2 371.7,97.5 374.5,100.2 377.4,103.0 380.3,105.8 383.1,103.0 386.0,105.8 388.8,108.5 391.7,105.8 394.6,103.0 397.4,105.8 400.3,108.5 403.1,105.8 406.0,103.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,141.5 48.6,138.8 51.4,136.0 54.3,138.8 57.2,136.0 60.0,138.8 62.9,136.0 65.7,138.8 68.6,136.0 71.5,133.2 74.3,130.5 77.2,127.8 80.0,125.0 82.9,122.2 85.8,119.5 88.6,116.8 91.5,119.5 94.3,122.2 97.2,119.5 100.0,116.8 102.9,119.5 105.8,116.8 108.6,114.0 111.5,111.2 114.3,108.5 117.2,105.8 120.1,103.0 122.9,105.8 125.8,103.0 128.6,100.2 131.5,103.0 134.4,105.8 137.2,108.5 140.1,105.8 142.9,103.0 145.8,100.2 148.7,97.5 151.5,94.8 154.4,92.0 157.2,94.8 160.1,97.5 163.0,100.2 165.8,103.0 168.7,100.2 171.5,103.0 174.4,105.8 177.2,103.0 180.1,105.8 183.0,103.0 185.8,105.8 188.7,103.0 191.5,100.2 194.4,103.0 197.3,105.8 200.1,108.5 203.0,105.8 205.8,108.5 208.7,105.8 211.6,108.5 214.4,111.2 217.3,114.0 220.1,111.2 223.0,114.0 225.9,116.8 228.7,119.5 231.6,122.2 234.4,119.5 237.3,122.2 240.2,119.5 243.0,116.8 245.9,119.5 248.7,116.8 251.6,114.0 254.5,116.8 257.3,114.0 260.2,116.8 263.0,114.0 265.9,111.2 268.8,108.5 271.6,105.8 274.5,103.0 277.3,100.2 280.2,97.5 283.0,100.2 285.9,103.0 288.8,105.8 291.6,103.0 294.5,105.8 297.3,108.5 300.2,111.2 303.1,108.5 305.9,111.2 308.8,108.5 311.6,105.8 314.5,103.0 317.4,100.2 320.2,103.0 323.1,100.2 325.9,103.0 328.8,100.2 331.7,103.0 334.5,100.2 337.4,97.5 340.2,100.2 343.1,103.0 346.0,105.8 348.8,103.0 351.7,100.2 354.5,103.0 357.4,105.8 360.2,103.0 363.1,105.8 366.0,103.0 368.8,105.8 371.7,108.5 374.5,111.2 377.4,108.5 380.3,111.2 383.1,108.5 386.0,105.8 388.8,108.5 391.7,111.2 394.6,108.5 397.4,105.8 400.3,103.0 403.1,105.8 406.0,103.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,130.5 48.6,133.2 51.4,136.0 54.3,138.8 57.2,141.5 60.0,144.2 62.9,147.0 65.7,149.8 68.6,152.5 71.5,149.8 74.3,152.5 77.2,155.2 80.0,152.5 82.9,155.2 85.8,158.0 88.6,160.8 91.5,158.0 94.3,155.2 97.2,158.0 100.0,160.8 102.9,158.0 105.8,160.8 108.6,158.0 111.5,155.2 114.3,152.5 117.2,155.2 120.1,152.5 122.9,155.2 125.8,158.0 128.6,160.8 131.5,163.5 134.4,160.8 137.2,163.5 140.1,160.8 142.9,163.5 145.8,166.2 148.7,169.0 151.5,171.8 154.4,169.0 157.2,166.2 160.1,169.0 163.0,171.8 165.8,169.0 168.7,171.8 171.5,174.5 174.4,171.8 177.2,174.5 180.1,177.2 183.0,180.0 185.8,182.8 188.7,180.0 191.5,182.8 194.4,185.5 197.3,182.8 200.1,180.0 203.0,177.2 205.8,180.0 208.7,182.8 211.6,180.0 214.4,177.2 217.3,174.5 220.1,171.8 223.0,174.5 225.9,171.8 228.7,174.5 231.6,177.2 234.4,180.0 237.3,177.2 240.2,180.0 243.0,177.2 245.9,174.5 248.7,171.8 251.6,174.5 254.5,171.8 257.3,169.0 260.2,166.2 263.0,169.0 265.9,166.2 268.8,163.5 271.6,160.8 274.5,158.0 277.3,155.2 280.2,152.5 283.0,149.8 285.9,147.0 288.8,144.2 291.6,147.0 294.5,149.8 297.3,152.5 300.2,155.2 303.1,158.0 305.9,155.2 308.8,158.0 311.6,155.2 314.5,158.0 317.4,160.8 320.2,158.0 323.1,155.2 325.9,158.0 328.8,155.2 331.7,158.0 334.5,155.2 337.4,152.5 340.2,149.8 343.1,147.0 346.0,149.8 348.8,152.5 351.7,155.2 354.5,152.5 357.4,149.8 360.2,147.0 363.1,149.8 366.0,152.5 368.8,155.2 371.7,152.5 374.5,149.8 377.4,147.0 380.3,144.2 383.1,141.5 386.0,144.2 388.8,147.0 391.7,149.8 394.6,152.5 397.4,155.2 400.3,152.5 403.1,155.2 406.0,158.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,136.0 48.6,138.8 51.4,141.5 54.3,144.2 57.2,141.5 60.0,138.8 62.9,136.0 65.7,133.2 68.6,136.0 71.5,133.2 74.3,130.5 77.2,127.8 80.0,125.0 82.9,122.2 85.8,125.0 88.6,122.2 91.5,119.5 94.3,122.2 97.2,119.5 100.0,116.8 102.9,119.5 105.8,122.2 108.6,119.5 111.5,116.8 114.3,114.0 117.2,116.8 120.1,119.5 122.9,122.2 125.8,125.0 128.6,122.2 131.5,119.5 134.4,122.2 137.2,125.0 140.1,122.2 142.9,125.0 145.8,127.8 148.7,125.0 151.5,127.8 154.4,125.0 157.2,122.2 160.1,119.5 163.0,122.2 165.8,119.5 168.7,116.8 171.5,114.0 174.4,116.8 177.2,119.5 180.1,116.8 183.0,114.0 185.8,116.8 188.7,119.5 191.5,122.2 194.4,125.0 197.3,127.8 200.1,125.0 203.0,127.8 205.8,130.5 208.7,133.2 211.6,136.0 214.4,133.2 217.3,130.5 220.1,133.2 223.0,136.0 225.9,138.8 228.7,141.5 231.6,138.8 234.4,141.5 237.3,144.2 240.2,141.5 243.0,144.2 245.9,141.5 248.7,138.8 251.6,141.5 254.5,138.8 257.3,141.5 260.2,144.2 263.0,141.5 265.9,138.8 268.8,141.5 271.6,138.8 274.5,136.0 277.3,138.8 280.2,136.0 283.0,133.2 285.9,136.0 288.8,138.8 291.6,141.5 294.5,144.2 297.3,147.0 300.2,149.8 303.1,152.5 305.9,149.8 308.8,147.0 311.6,144.2 314.5,141.5 317.4,138.8 320.2,141.5 323.1,144.2 325.9,147.0 328.8,144.2 331.7,141.5 334.5,144.2 337.4,141.5 340.2,144.2 343.1,147.0 346.0,149.8 348.8,147.0 351.7,149.8 354.5,152.5 357.4,155.2 360.2,158.0 363.1,155.2 366.0,158.0 368.8,155.2 371.7,152.5 374.5,155.2 377.4,158.0 380.3,160.8 383.1,158.0 386.0,160.8 388.8,163.5 391.7,166.2 394.6,163.5 397.4,160.8 400.3,158.0 403.1,160.8 406.0,158.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,136.0 48.6,133.2 51.4,136.0 54.3,133.2 57.2,130.5 60.0,133.2 62.9,136.0 65.7,138.8 68.6,141.5 71.5,138.8 74.3,136.0 77.2,133.2 80.0,130.5 82.9,133.2 85.8,136.0 88.6,138.8 91.5,136.0 94.3,138.8 97.2,141.5 100.0,144.2 102.9,141.5 105.8,138.8 108.6,141.5 111.5,144.2 114.3,147.0 117.2,149.8 120.1,152.5 122.9,155.2 125.8,152.5 128.6,149.8 131.5,152.5 134.4,155.2 137.2,152.5 140.1,149.8 142.9,147.0 145.8,144.2 148.7,147.0 151.5,149.8 154.4,152.5 157.2,149.8 160.1,152.5 163.0,155.2 165.8,158.0 168.7,160.8 171.5,158.0 174.4,160.8 177.2,158.0 180.1,160.8 183.0,163.5 185.8,166.2 188.7,163.5 191.5,166.2 194.4,163.5 197.3,166.2 200.1,169.0 203.0,171.8 205.8,174.5 208.7,177.2 211.6,174.5 214.4,177.2 217.3,180.0 220.1,182.8 223.0,185.5 225.9,182.8 228.7,180.0 231.6,177.2 234.4,180.0 237.3,177.2 240.2,180.0 243.0,182.8 245.9,185.5 248.7,188.2 251.6,191.0 254.5,188.2 257.3,191.0 260.2,188.2 263.0,191.0 265.9,193.8 268.8,196.5 271.6,193.8 274.5,196.5 277.3,199.2 280.2,196.5 283.0,193.8 285.9,196.5 288.8,193.8 291.6,196.5 294.5,193.8 297.3,191.0 300.2,193.8 303.1,191.0 305.9,188.2 308.8,191.0 311.6,193.8 314.5,196.5 317.4,199.2 320.2,196.5 323.1,193.8 325.9,191.0 328.8,193.8 331.7,196.5 334.5,193.8 337.4,196.5 340.2,199.2 343.1,196.5 346.0,199.2 348.8,196.5 351.7,199.2 354.5,202.0 357.4,204.8 360.2,202.0 363.1,199.2 366.0,202.0 368.8,204.8 371.7,202.0 374.5,204.8 377.4,207.5 380.3,204.8 383.1,202.0 386.0,199.2 388.8,202.0 391.7,199.2 394.6,202.0 397.4,199.2 400.3,196.5 403.1,199.2 406.0,196.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,136.0 48.6,133.2 51.4,130.5 54.3,133.2 57.2,136.0 60.0,133.2 62.9,130.5 65.7,133.2 68.6,136.0 71.5,133.2 74.3,136.0 77.2,133.2 80.0,136.0 82.9,133.2 85.8,130.5 88.6,127.8 91.5,130.5 94.3,127.8 97.2,125.0 100.0,122.2 102.9,119.5 105.8,116.8 108.6,114.0 111.5,116.8 114.3,114.0 117.2,111.2 120.1,114.0 122.9,116.8 125.8,119.5 128.6,122.2 131.5,125.0 134.4,122.2 137.2,119.5 140.1,122.2 142.9,125.0 145.8,127.8 148.7,130.5 151.5,127.8 154.4,125.0 157.2,127.8 160.1,130.5 163.0,127.8 165.8,130.5 168.7,127.8 171.5,130.5 174.4,127.8 177.2,130.5 180.1,127.8 183.0,130.5 185.8,133.2 188.7,136.0 191.5,138.8 194.4,141.5 197.3,144.2 200.1,141.5 203.0,138.8 205.8,136.0 208.7,138.8 211.6,141.5 214.4,144.2 217.3,147.0 220.1,144.2 223.0,147.0 225.9,144.2 228.7,147.0 231.6,144.2 234.4,147.0 237.3,149.8 240.2,147.0 243.0,144.2 245.9,147.0 248.7,149.8 251.6,147.0 254.5,149.8 257.3,147.0 260.2,144.2 263.0,141.5 265.9,138.8 268.8,141.5 271.6,138.8 274.5,141.5 277.3,138.8 280.2,136.0 283.0,133.2 285.9,130.5 288.8,127.8 291.6,125.0 294.5,122.2 297.3,125.0 300.2,122.2 303.1,125.0 305.9,122.2 308.8,125.0 311.6,122.2 314.5,119.5 317.4,122.2 320.2,125.0 323.1,127.8 325.9,130.5 328.8,133.2 331.7,130.5 334.5,127.8 337.4,130.5 340.2,133.2 343.1,136.0 346.0,138.8 348.8,141.5 351.7,144.2 354.5,147.0 357.4,144.2 360.2,147.0 363.1,144.2 366.0,147.0 368.8,144.2 371.7,141.5 374.5,144.2 377.4,147.0 380.3,149.8 383.1,147.0 386.0,149.8 388.8,152.5 391.7,149.8 394.6,152.5 397.4,149.8 400.3,152.5 403.1,149.8 406.0,147.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,130.5 48.6,133.2 51.4,136.0 54.3,138.8 57.2,136.0 60.0,138.8 62.9,136.0 65.7,133.2 68.6,130.5 71.5,127.8 74.3,130.5 77.2,127.8 80.0,125.0 82.9,122.2 85.8,119.5 88.6,122.2 91.5,125.0 94.3,122.2 97.2,119.5 100.0,116.8 102.9,114.0 105.8,116.8 108.6,119.5 111.5,122.2 114.3,119.5 117.2,122.2 120.1,125.0 122.9,122.2 125.8,125.0 128.6,127.8 131.5,125.0 134.4,127.8 137.2,125.0 140.1,127.8 142.9,125.0 145.8,122.2 148.7,119.5 151.5,116.8 154.4,119.5 157.2,122.2 160.1,125.0 163.0,127.8 165.8,125.0 168.7,122.2 171.5,125.0 174.4,122.2 177.2,125.0 180.1,122.2 183.0,125.0 185.8,127.8 188.7,130.5 191.5,133.2 194.4,130.5 197.3,133.2 200.1,136.0 203.0,138.8 205.8,141.5 208.7,144.2 211.6,141.5 214.4,144.2 217.3,147.0 220.1,144.2 223.0,141.5 225.9,138.8 228.7,141.5 231.6,144.2 234.4,147.0 237.3,144.2 240.2,147.0 243.0,144.2 245.9,147.0 248.7,149.8 251.6,152.5 254.5,149.8 257.3,147.0 260.2,149.8 263.0,147.0 265.9,144.2 268.8,147.0 271.6,144.2 274.5,141.5 277.3,144.2 280.2,141.5 283.0,138.8 285.9,141.5 288.8,144.2 291.6,147.0 294.5,144.2 297.3,141.5 300.2,138.8 303.1,136.0 305.9,133.2 308.8,130.5 311.6,133.2 314.5,130.5 317.4,127.8 320.2,125.0 323.1,127.8 325.9,130.5 328.8,127.8 331.7,125.0 334.5,127.8 337.4,125.0 340.2,127.8 343.1,125.0 346.0,127.8 348.8,130.5 351.7,133.2 354.5,130.5 357.4,133.2 360.2,130.5 363.1,133.2 366.0,136.0 368.8,133.2 371.7,130.5 374.5,133.2 377.4,136.0 380.3,138.8 383.1,136.0 386.0,133.2 388.8,130.5 391.7,127.8 394.6,130.5 397.4,127.8 400.3,125.0 403.1,127.8 406.0,125.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,141.5 48.6,144.2 51.4,147.0 54.3,144.2 57.2,147.0 60.0,144.2 62.9,147.0 65.7,149.8 68.6,147.0 71.5,144.2 74.3,141.5 77.2,138.8 80.0,141.5 82.9,138.8 85.8,141.5 88.6,144.2 91.5,147.0 94.3,144.2 97.2,141.5 100.0,144.2 102.9,147.0 105.8,144.2 108.6,141.5 111.5,144.2 114.3,147.0 117.2,149.8 120.1,152.5 122.9,149.8 125.8,147.0 128.6,149.8 131.5,147.0 134.4,149.8 137.2,152.5 140.1,155.2 142.9,158.0 145.8,160.8 148.7,163.5 151.5,166.2 154.4,163.5 157.2,160.8 160.1,158.0 163.0,155.2 165.8,158.0 168.7,155.2 171.5,158.0 174.4,160.8 177.2,158.0 180.1,160.8 183.0,158.0 185.8,160.8 188.7,163.5 191.5,160.8 194.4,163.5 197.3,166.2 200.1,163.5 203.0,160.8 205.8,163.5 208.7,160.8 211.6,158.0 214.4,155.2 217.3,158.0 220.1,160.8 223.0,158.0 225.9,160.8 228.7,158.0 231.6,160.8 234.4,163.5 237.3,166.2 240.2,169.0 243.0,171.8 245.9,169.0 248.7,166.2 251.6,163.5 254.5,160.8 257.3,158.0 260.2,160.8 263.0,158.0 265.9,155.2 268.8,158.0 271.6,155.2 274.5,158.0 277.3,160.8 280.2,163.5 283.0,160.8 285.9,158.0 288.8,155.2 291.6,152.5 294.5,149.8 297.3,147.0 300.2,144.2 303.1,147.0 305.9,144.2 308.8,141.5 311.6,138.8 314.5,141.5 317.4,138.8 320.2,136.0 323.1,138.8 325.9,141.5 328.8,144.2 331.7,141.5 334.5,144.2 337.4,147.0 340.2,149.8 343.1,147.0 346.0,149.8 348.8,152.5 351.7,155.2 354.5,152.5 357.4,149.8 360.2,147.0 363.1,144.2 366.0,147.0 368.8,144.2 371.7,141.5 374.5,138.8 377.4,136.0 380.3,133.2 383.1,130.5 386.0,133.2 388.8,136.0 391.7,138.8 394.6,136.0 397.4,133.2 400.3,136.0 403.1,133.2 406.0,136.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,136.0 48.6,138.8 51.4,141.5 54.3,138.8 57.2,136.0 60.0,138.8 62.9,136.0 65.7,133.2 68.6,130.5 71.5,133.2 74.3,130.5 77.2,127.8 80.0,125.0 82.9,122.2 85.8,119.5 88.6,122.2 91.5,119.5 94.3,122.2 97.2,125.0 100.0,127.8 102.9,130.5 105.8,133.2 108.6,130.5 111.5,133.2 114.3,136.0 117.2,133.2 120.1,136.0 122.9,133.2 125.8,130.5 128.6,127.8 131.5,130.5 134.4,133.2 137.2,130.5 140.1,133.2 142.9,136.0 145.8,138.8 148.7,136.0 151.5,138.8 154.4,136.0 157.2,133.2 160.1,136.0 163.0,133.2 165.8,136.0 168.7,133.2 171.5,136.0 174.4,133.2 177.2,130.5 180.1,127.8 183.0,130.5 185.8,133.2 188.7,136.0 191.5,133.2 194.4,136.0 197.3,138.8 200.1,141.5 203.0,144.2 205.8,147.0 208.7,144.2 211.6,141.5 214.4,138.8 217.3,136.0 220.1,138.8 223.0,136.0 225.9,133.2 228.7,136.0 231.6,133.2 234.4,136.0 237.3,133.2 240.2,130.5 243.0,133.2 245.9,130.5 248.7,127.8 251.6,125.0 254.5,122.2 257.3,125.0 260.2,122.2 263.0,119.5 265.9,116.8 268.8,114.0 271.6,111.2 274.5,114.0 277.3,116.8 280.2,114.0 283.0,116.8 285.9,119.5 288.8,116.8 291.6,119.5 294.5,116.8 297.3,114.0 300.2,116.8 303.1,114.0 305.9,116.8 308.8,114.0 311.6,116.8 314.5,114.0 317.4,116.8 320.2,119.5 323.1,122.2 325.9,119.5 328.8,116.8 331.7,114.0 334.5,116.8 337.4,119.5 340.2,122.2 343.1,125.0 346.0,122.2 348.8,119.5 351.7,122.2 354.5,125.0 357.4,127.8 360.2,125.0 363.1,122.2 366.0,125.0 368.8,127.8 371.7,130.5 374.5,133.2 377.4,130.5 380.3,127.8 383.1,125.0 386.0,127.8 388.8,125.0 391.7,127.8 394.6,125.0 397.4,122.2 400.3,119.5 403.1,116.8 406.0,119.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,141.5 48.6,138.8 51.4,141.5 54.3,144.2 57.2,141.5 60.0,144.2 62.9,141.5 65.7,144.2 68.6,141.5 71.5,138.8 74.3,141.5 77.2,144.2 80.0,141.5 82.9,138.8 85.8,136.0 88.6,138.8 91.5,136.0 94.3,133.2 97.2,136.0 100.0,138.8 102.9,136.0 105.8,133.2 108.6,136.0 111.5,138.8 114.3,141.5 117.2,144.2 120.1,141.5 122.9,138.8 125.8,136.0 128.6,133.2 131.5,130.5 134.4,133.2 137.2,136.0 140.1,133.2 142.9,136.0 145.8,138.8 148.7,136.0 151.5,138.8 154.4,136.0 157.2,138.8 160.1,136.0 163.0,133.2 165.8,130.5 168.7,127.8 171.5,125.0 174.4,122.2 177.2,125.0 180.1,122.2 183.0,125.0 185.8,122.2 188.7,119.5 191.5,116.8 194.4,119.5 197.3,116.8 200.1,114.0 203.0,111.2 205.8,108.5 208.7,105.8 211.6,103.0 214.4,105.8 217.3,108.5 220.1,105.8 223.0,108.5 225.9,111.2 228.7,114.0 231.6,111.2 234.4,108.5 237.3,111.2 240.2,114.0 243.0,111.2 245.9,114.0 248.7,116.8 251.6,119.5 254.5,116.8 257.3,119.5 260.2,122.2 263.0,125.0 265.9,122.2 268.8,119.5 271.6,122.2 274.5,119.5 277.3,116.8 280.2,119.5 283.0,122.2 285.9,119.5 288.8,122.2 291.6,125.0 294.5,122.2 297.3,125.0 300.2,127.8 303.1,130.5 305.9,133.2 308.8,130.5 311.6,127.8 314.5,125.0 317.4,127.8 320.2,130.5 323.1,127.8 325.9,125.0 328.8,127.8 331.7,130.5 334.5,133.2 337.4,136.0 340.2,138.8 343.1,141.5 346.0,144.2 348.8,147.0 351.7,149.8 354.5,152.5 357.4,149.8 360.2,152.5 363.1,149.8 366.0,152.5 368.8,149.8 371.7,147.0 374.5,149.8 377.4,152.5 380.3,149.8 383.1,152.5 386.0,155.2 388.8,158.0 391.7,160.8 394.6,158.0 397.4,155.2 400.3,152.5 403.1,155.2 406.0,158.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,136.0 48.6,133.2 51.4,130.5 54.3,127.8 57.2,125.0 60.0,127.8 62.9,125.0 65.7,122.2 68.6,125.0 71.5,127.8 74.3,125.0 77.2,122.2 80.0,119.5 82.9,122.2 85.8,119.5 88.6,116.8 91.5,114.0 94.3,116.8 97.2,114.0 100.0,111.2 102.9,114.0 105.8,116.8 108.6,119.5 111.5,116.8 114.3,114.0 117.2,111.2 120.1,114.0 122.9,116.8 125.8,119.5 128.6,122.2 131.5,125.0 134.4,122.2 137.2,125.0 140.1,122.2 142.9,125.0 145.8,122.2 148.7,125.0 151.5,127.8 154.4,125.0 157.2,122.2 160.1,125.0 163.0,127.8 165.8,130.5 168.7,133.2 171.5,136.0 174.4,138.8 177.2,136.0 180.1,133.2 183.0,136.0 185.8,133.2 188.7,136.0 191.5,138.8 194.4,136.0 197.3,133.2 200.1,136.0 203.0,138.8 205.8,141.5 208.7,138.8 211.6,136.0 214.4,133.2 217.3,130.5 220.1,133.2 223.0,136.0 225.9,133.2 228.7,130.5 231.6,133.2 234.4,130.5 237.3,127.8 240.2,125.0 243.0,122.2 245.9,125.0 248.7,122.2 251.6,125.0 254.5,127.8 257.3,130.5 260.2,127.8 263.0,125.0 265.9,122.2 268.8,119.5 271.6,116.8 274.5,119.5 277.3,122.2 280.2,119.5 283.0,122.2 285.9,119.5 288.8,116.8 291.6,119.5 294.5,122.2 297.3,119.5 300.2,116.8 303.1,114.0 305.9,111.2 308.8,108.5 311.6,105.8 314.5,108.5 317.4,111.2 320.2,114.0 323.1,111.2 325.9,108.5 328.8,105.8 331.7,108.5 334.5,111.2 337.4,114.0 340.2,111.2 343.1,114.0 346.0,111.2 348.8,114.0 351.7,111.2 354.5,108.5 357.4,105.8 360.2,103.0 363.1,100.2 366.0,97.5 368.8,94.8 371.7,92.0 374.5,89.2 377.4,92.0 380.3,89.2 383.1,92.0 386.0,89.2 388.8,86.5 391.7,89.2 394.6,86.5 397.4,89.2 400.3,92.0 403.1,89.2 406.0,86.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,136.0 48.6,138.8 51.4,141.5 54.3,138.8 57.2,136.0 60.0,138.8 62.9,136.0 65.7,133.2 68.6,130.5 71.5,133.2 74.3,130.5 77.2,127.8 80.0,130.5 82.9,127.8 85.8,130.5 88.6,127.8 91.5,125.0 94.3,127.8 97.2,125.0 100.0,127.8 102.9,125.0 105.8,127.8 108.6,130.5 111.5,133.2 114.3,136.0 117.2,133.2 120.1,136.0 122.9,138.8 125.8,141.5 128.6,138.8 131.5,136.0 134.4,138.8 137.2,136.0 140.1,133.2 142.9,130.5 145.8,127.8 148.7,125.0 151.5,122.2 154.4,119.5 157.2,116.8 160.1,114.0 163.0,111.2 165.8,114.0 168.7,111.2 171.5,114.0 174.4,116.8 177.2,114.0 180.1,111.2 183.0,114.0 185.8,116.8 188.7,119.5 191.5,122.2 194.4,125.0 197.3,127.8 200.1,130.5 203.0,127.8 205.8,125.0 208.7,122.2 211.6,125.0 214.4,127.8 217.3,125.0 220.1,122.2 223.0,125.0 225.9,127.8 228.7,130.5 231.6,133.2 234.4,136.0 237.3,138.8 240.2,141.5 243.0,138.8 245.9,136.0 248.7,138.8 251.6,141.5 254.5,138.8 257.3,141.5 260.2,138.8 263.0,136.0 265.9,133.2 268.8,130.5 271.6,127.8 274.5,125.0 277.3,127.8 280.2,130.5 283.0,133.2 285.9,130.5 288.8,127.8 291.6,125.0 294.5,127.8 297.3,125.0 300.2,122.2 303.1,119.5 305.9,122.2 308.8,125.0 311.6,122.2 314.5,119.5 317.4,122.2 320.2,119.5 323.1,122.2 325.9,119.5 328.8,116.8 331.7,119.5 334.5,122.2 337.4,119.5 340.2,116.8 343.1,119.5 346.0,122.2 348.8,119.5 351.7,116.8 354.5,114.0 357.4,111.2 360.2,114.0 363.1,111.2 366.0,108.5 368.8,111.2 371.7,108.5 374.5,105.8 377.4,108.5 380.3,105.8 383.1,103.0 386.0,105.8 388.8,103.0 391.7,100.2 394.6,97.5 397.4,100.2 400.3,103.0 403.1,100.2 406.0,97.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,136.0 48.6,133.2 51.4,136.0 54.3,133.2 57.2,136.0 60.0,133.2 62.9,136.0 65.7,133.2 68.6,136.0 71.5,133.2 74.3,136.0 77.2,138.8 80.0,136.0 82.9,138.8 85.8,136.0 88.6,133.2 91.5,130.5 94.3,127.8 97.2,125.0 100.0,127.8 102.9,130.5 105.8,133.2 108.6,136.0 111.5,138.8 114.3,141.5 117.2,144.2 120.1,141.5 122.9,144.2 125.8,147.0 128.6,144.2 131.5,147.0 134.4,149.8 137.2,152.5 140.1,155.2 142.9,158.0 145.8,160.8 148.7,158.0 151.5,155.2 154.4,152.5 157.2,155.2 160.1,158.0 163.0,155.2 165.8,152.5 168.7,155.2 171.5,158.0 174.4,155.2 177.2,152.5 180.1,149.8 183.0,147.0 185.8,149.8 188.7,147.0 191.5,149.8 194.4,147.0 197.3,149.8 200.1,147.0 203.0,149.8 205.8,147.0 208.7,144.2 211.6,147.0 214.4,144.2 217.3,141.5 220.1,144.2 223.0,147.0 225.9,144.2 228.7,141.5 231.6,144.2 234.4,141.5 237.3,138.8 240.2,136.0 243.0,133.2 245.9,130.5 248.7,127.8 251.6,130.5 254.5,127.8 257.3,130.5 260.2,133.2 263.0,130.5 265.9,133.2 268.8,136.0 271.6,138.8 274.5,136.0 277.3,138.8 280.2,141.5 283.0,138.8 285.9,136.0 288.8,138.8 291.6,141.5 294.5,144.2 297.3,141.5 300.2,144.2 303.1,147.0 305.9,144.2 308.8,147.0 311.6,144.2 314.5,141.5 317.4,144.2 320.2,147.0 323.1,149.8 325.9,147.0 328.8,149.8 331.7,152.5 334.5,149.8 337.4,147.0 340.2,144.2 343.1,147.0 346.0,144.2 348.8,147.0 351.7,149.8 354.5,147.0 357.4,149.8 360.2,147.0 363.1,144.2 366.0,147.0 368.8,149.8 371.7,147.0 374.5,149.8 377.4,147.0 380.3,144.2 383.1,141.5 386.0,138.8 388.8,136.0 391.7,133.2 394.6,130.5 397.4,127.8 400.3,130.5 403.1,127.8 406.0,130.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,141.5 48.6,144.2 51.4,147.0 54.3,149.8 57.2,147.0 60.0,149.8 62.9,152.5 65.7,155.2 68.6,152.5 71.5,155.2 74.3,158.0 77.2,160.8 80.0,158.0 82.9,160.8 85.8,163.5 88.6,166.2 91.5,169.0 94.3,171.8 97.2,169.0 100.0,166.2 102.9,163.5 105.8,160.8 108.6,158.0 111.5,160.8 114.3,163.5 117.2,166.2 120.1,163.5 122.9,160.8 125.8,163.5 128.6,160.8 131.5,163.5 134.4,166.2 137.2,163.5 140.1,160.8 142.9,163.5 145.8,160.8 148.7,163.5 151.5,160.8 154.4,158.0 157.2,155.2 160.1,158.0 163.0,155.2 165.8,158.0 168.7,160.8 171.5,163.5 174.4,160.8 177.2,158.0 180.1,160.8 183.0,163.5 185.8,160.8 188.7,163.5 191.5,160.8 194.4,158.0 197.3,155.2 200.1,158.0 203.0,155.2 205.8,158.0 208.7,160.8 211.6,163.5 214.4,166.2 217.3,163.5 220.1,166.2 223.0,169.0 225.9,171.8 228.7,169.0 231.6,171.8 234.4,174.5 237.3,177.2 240.2,174.5 243.0,177.2 245.9,174.5 248.7,177.2 251.6,174.5 254.5,171.8 257.3,174.5 260.2,177.2 263.0,180.0 265.9,182.8 268.8,185.5 271.6,188.2 274.5,191.0 277.3,193.8 280.2,191.0 283.0,193.8 285.9,196.5 288.8,193.8 291.6,196.5 294.5,199.2 297.3,202.0 300.2,199.2 303.1,196.5 305.9,193.8 308.8,196.5 311.6,193.8 314.5,196.5 317.4,193.8 320.2,196.5 323.1,193.8 325.9,191.0 328.8,188.2 331.7,185.5 334.5,188.2 337.4,185.5 340.2,182.8 343.1,180.0 346.0,177.2 348.8,180.0 351.7,182.8 354.5,180.0 357.4,177.2 360.2,180.0 363.1,177.2 366.0,180.0 368.8,182.8 371.7,185.5 374.5,188.2 377.4,185.5 380.3,188.2 383.1,185.5 386.0,188.2 388.8,191.0 391.7,193.8 394.6,196.5 397.4,199.2 400.3,202.0 403.1,199.2 406.0,196.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,141.5 48.6,138.8 51.4,141.5 54.3,138.8 57.2,141.5 60.0,138.8 62.9,136.0 65.7,133.2 68.6,130.5 71.5,133.2 74.3,136.0 77.2,133.2 80.0,136.0 82.9,138.8 85.8,136.0 88.6,138.8 91.5,141.5 94.3,138.8 97.2,141.5 100.0,138.8 102.9,136.0 105.8,133.2 108.6,130.5 111.5,133.2 114.3,130.5 117.2,127.8 120.1,125.0 122.9,127.8 125.8,130.5 128.6,133.2 131.5,130.5 134.4,133.2 137.2,136.0 140.1,138.8 142.9,136.0 145.8,138.8 148.7,141.5 151.5,138.8 154.4,136.0 157.2,138.8 160.1,141.5 163.0,144.2 165.8,147.0 168.7,144.2 171.5,141.5 174.4,144.2 177.2,141.5 180.1,144.2 183.0,141.5 185.8,138.8 188.7,141.5 191.5,144.2 194.4,147.0 197.3,149.8 200.1,152.5 203.0,155.2 205.8,152.5 208.7,149.8 211.6,152.5 214.4,155.2 217.3,158.0 220.1,155.2 223.0,152.5 225.9,155.2 228.7,158.0 231.6,160.8 234.4,158.0 237.3,160.8 240.2,163.5 243.0,166.2 245.9,163.5 248.7,160.8 251.6,158.0 254.5,160.8 257.3,163.5 260.2,166.2 263.0,163.5 265.9,160.8 268.8,163.5 271.6,166.2 274.5,163.5 277.3,160.8 280.2,158.0 283.0,155.2 285.9,152.5 288.8,155.2 291.6,152.5 294.5,155.2 297.3,152.5 300.2,149.8 303.1,152.5 305.9,149.8 308.8,147.0 311.6,144.2 314.5,141.5 317.4,144.2 320.2,147.0 323.1,149.8 325.9,152.5 328.8,155.2 331.7,158.0 334.5,155.2 337.4,158.0 340.2,160.8 343.1,158.0 346.0,160.8 348.8,163.5 351.7,160.8 354.5,163.5 357.4,166.2 360.2,163.5 363.1,166.2 366.0,163.5 368.8,160.8 371.7,163.5 374.5,166.2 377.4,169.0 380.3,171.8 383.1,174.5 386.0,171.8 388.8,174.5 391.7,177.2 394.6,174.5 397.4,171.8 400.3,169.0 403.1,171.8 406.0,174.5" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,130.5 48.6,127.8 51.4,130.5 54.3,127.8 57.2,125.0 60.0,122.2 62.9,125.0 65.7,127.8 68.6,130.5 71.5,127.8 74.3,125.0 77.2,122.2 80.0,119.5 82.9,122.2 85.8,125.0 88.6,122.2 91.5,125.0 94.3,122.2 97.2,119.5 100.0,122.2 102.9,125.0 105.8,122.2 108.6,119.5 111.5,122.2 114.3,125.0 117.2,127.8 120.1,130.5 122.9,133.2 125.8,136.0 128.6,133.2 131.5,130.5 134.4,133.2 137.2,130.5 140.1,127.8 142.9,125.0 145.8,122.2 148.7,119.5 151.5,122.2 154.4,125.0 157.2,122.2 160.1,119.5 163.0,116.8 165.8,119.5 168.7,116.8 171.5,119.5 174.4,122.2 177.2,119.5 180.1,116.8 183.0,114.0 185.8,111.2 188.7,114.0 191.5,111.2 194.4,114.0 197.3,116.8 200.1,114.0 203.0,111.2 205.8,114.0 208.7,116.8 211.6,119.5 214.4,122.2 217.3,125.0 220.1,122.2 223.0,119.5 225.9,116.8 228.7,119.5 231.6,116.8 234.4,119.5 237.3,116.8 240.2,114.0 243.0,116.8 245.9,119.5 248.7,116.8 251.6,119.5 254.5,122.2 257.3,125.0 260.2,127.8 263.0,130.5 265.9,133.2 268.8,130.5 271.6,127.8 274.5,125.0 277.3,127.8 280.2,125.0 283.0,127.8 285.9,130.5 288.8,127.8 291.6,125.0 294.5,122.2 297.3,125.0 300.2,122.2 303.1,119.5 305.9,122.2 308.8,119.5 311.6,116.8 314.5,119.5 317.4,116.8 320.2,114.0 323.1,111.2 325.9,108.5 328.8,111.2 331.7,108.5 334.5,111.2 337.4,108.5 340.2,105.8 343.1,108.5 346.0,111.2 348.8,108.5 351.7,105.8 354.5,108.5 357.4,105.8 360.2,103.0 363.1,100.2 366.0,103.0 368.8,100.2 371.7,103.0 374.5,100.2 377.4,97.5 380.3,100.2 383.1,103.0 386.0,105.8 388.8,103.0 391.7,105.8 394.6,108.5 397.4,111.2 400.3,114.0 403.1,111.2 406.0,114.0" style="stroke:var(--accent);stroke-width:1.1;opacity:0.5;fill:none"/><polyline points="40.0,136.0 42.9,133.2 45.7,132.1 48.6,131.2 51.4,130.5 54.3,129.9 57.2,129.3 60.0,128.7 62.9,128.2 65.7,127.8 68.6,127.3 71.5,126.9 74.3,126.5 77.2,126.1 80.0,125.7 82.9,125.3 85.8,125.0 88.6,124.7 91.5,124.3 94.3,124.0 97.2,123.7 100.0,123.4 102.9,123.1 105.8,122.8 108.6,122.5 111.5,122.2 114.3,122.0 117.2,121.7 120.1,121.4 122.9,121.2 125.8,120.9 128.6,120.7 131.5,120.4 134.4,120.2 137.2,120.0 140.1,119.7 142.9,119.5 145.8,119.3 148.7,119.0 151.5,118.8 154.4,118.6 157.2,118.4 160.1,118.2 163.0,118.0 165.8,117.8 168.7,117.6 171.5,117.3 174.4,117.1 177.2,116.9 180.1,116.8 183.0,116.6 185.8,116.4 188.7,116.2 191.5,116.0 194.4,115.8 197.3,115.6 200.1,115.4 203.0,115.2 205.8,115.1 208.7,114.9 211.6,114.7 214.4,114.5 217.3,114.3 220.1,114.2 223.0,114.0 225.9,113.8 228.7,113.7 231.6,113.5 234.4,113.3 237.3,113.2 240.2,113.0 243.0,112.8 245.9,112.7 248.7,112.5 251.6,112.3 254.5,112.2 257.3,112.0 260.2,111.9 263.0,111.7 265.9,111.6 268.8,111.4 271.6,111.2 274.5,111.1 277.3,110.9 280.2,110.8 283.0,110.6 285.9,110.5 288.8,110.3 291.6,110.2 294.5,110.1 297.3,109.9 300.2,109.8 303.1,109.6 305.9,109.5 308.8,109.3 311.6,109.2 314.5,109.1 317.4,108.9 320.2,108.8 323.1,108.6 325.9,108.5 328.8,108.4 331.7,108.2 334.5,108.1 337.4,108.0 340.2,107.8 343.1,107.7 346.0,107.6 348.8,107.4 351.7,107.3 354.5,107.2 357.4,107.0 360.2,106.9 363.1,106.8 366.0,106.6 368.8,106.5 371.7,106.4 374.5,106.3 377.4,106.1 380.3,106.0 383.1,105.9 386.0,105.8 388.8,105.6 391.7,105.5 394.6,105.4 397.4,105.3 400.3,105.1 403.1,105.0 406.0,104.9" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="40.0" y1="136.0" x2="163.0" y2="17.8" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:5 5;fill:none"/><polyline points="40.0,136.0 42.9,138.8 45.7,139.9 48.6,140.8 51.4,141.5 54.3,142.1 57.2,142.7 60.0,143.3 62.9,143.8 65.7,144.2 68.6,144.7 71.5,145.1 74.3,145.5 77.2,145.9 80.0,146.3 82.9,146.7 85.8,147.0 88.6,147.3 91.5,147.7 94.3,148.0 97.2,148.3 100.0,148.6 102.9,148.9 105.8,149.2 108.6,149.5 111.5,149.8 114.3,150.0 117.2,150.3 120.1,150.6 122.9,150.8 125.8,151.1 128.6,151.3 131.5,151.6 134.4,151.8 137.2,152.0 140.1,152.3 142.9,152.5 145.8,152.7 148.7,153.0 151.5,153.2 154.4,153.4 157.2,153.6 160.1,153.8 163.0,154.0 165.8,154.2 168.7,154.4 171.5,154.7 174.4,154.9 177.2,155.1 180.1,155.2 183.0,155.4 185.8,155.6 188.7,155.8 191.5,156.0 194.4,156.2 197.3,156.4 200.1,156.6 203.0,156.8 205.8,156.9 208.7,157.1 211.6,157.3 214.4,157.5 217.3,157.7 220.1,157.8 223.0,158.0 225.9,158.2 228.7,158.3 231.6,158.5 234.4,158.7 237.3,158.8 240.2,159.0 243.0,159.2 245.9,159.3 248.7,159.5 251.6,159.7 254.5,159.8 257.3,160.0 260.2,160.1 263.0,160.3 265.9,160.4 268.8,160.6 271.6,160.8 274.5,160.9 277.3,161.1 280.2,161.2 283.0,161.4 285.9,161.5 288.8,161.7 291.6,161.8 294.5,161.9 297.3,162.1 300.2,162.2 303.1,162.4 305.9,162.5 308.8,162.7 311.6,162.8 314.5,162.9 317.4,163.1 320.2,163.2 323.1,163.4 325.9,163.5 328.8,163.6 331.7,163.8 334.5,163.9 337.4,164.0 340.2,164.2 343.1,164.3 346.0,164.4 348.8,164.6 351.7,164.7 354.5,164.8 357.4,165.0 360.2,165.1 363.1,165.2 366.0,165.4 368.8,165.5 371.7,165.6 374.5,165.7 377.4,165.9 380.3,166.0 383.1,166.1 386.0,166.2 388.8,166.4 391.7,166.5 394.6,166.6 397.4,166.7 400.3,166.9 403.1,167.0 406.0,167.1" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="40.0" y1="136.0" x2="163.0" y2="254.2" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:5 5;fill:none"/><text x="174.4" y="23.2" font-size="15" text-anchor="start" style="fill:var(--muted)">次次正面</text><text x="174.4" y="256.8" font-size="15" text-anchor="start" style="fill:var(--muted)">次次反面</text><text x="414.0" y="109.9" font-size="16" text-anchor="start" style="fill:var(--warn)">+11.3</text><text x="414.0" y="172.1" font-size="16" text-anchor="start" style="fill:var(--warn)">−11.3</text><text x="131.5" y="274.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">32</text><text x="223.0" y="274.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">64</text><text x="314.5" y="274.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">96</text><text x="406.0" y="274.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">128</text><text x="40.0" y="274.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">抛了</text><text x="428.0" y="274.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">次</text>
</svg>
<figcaption>图 7　20 条蓝线，每条是真的抛 128 次、边抛边加。橙线是 ±√<i>n</i>：抛完 128 次，20 条里有 12 条停在 ±11.3 之间。灰色虚线是最坏的情况，除了开头几步，没有一条跟得上它。</figcaption>
</figure>

蓝线大多待在两条橙线附近，最远的也只停在 $-22$。灰色虚线要是一直画到第 128 次，会到 128；要次次都是正面才走得到，机会是 $\frac{1}{2}$ 连乘 128 次，大约 $3.4 \times 10^{38}$ 分之一，可以当它不会发生。

这里的 128 不是随便挑的，下一讲的真实模型里就有一个 128，那时的「一般有多大」就是这个 11.3。

## 第七步：柱子变成钟形：正态分布

图 6 中间高、两边低，因为越靠中间，凑出来的办法越多：和是 0 有 6 种凑法，和是 4 只有 1 种。抛得越多，这个形状越光滑：

<figure class="fig">
<svg viewBox="0 0 480 206" role="img" aria-label="抛 4 次、16 次、64 次的和的分布，越来越贴近钟形曲线">
<rect x="32.6" y="139.1" width="18.8" height="16.9" rx="1" style="fill:var(--accent)"/><rect x="52.6" y="88.3" width="18.8" height="67.7" rx="1" style="fill:var(--accent)"/><rect x="72.6" y="54.5" width="18.8" height="101.5" rx="1" style="fill:var(--accent)"/><rect x="92.6" y="88.3" width="18.8" height="67.7" rx="1" style="fill:var(--accent)"/><rect x="112.6" y="139.1" width="18.8" height="16.9" rx="1" style="fill:var(--accent)"/><polyline points="12.0,155.8 14.0,155.7 16.0,155.5 18.0,155.4 20.0,155.1 22.0,154.8 24.0,154.4 26.0,153.9 28.0,153.2 30.0,152.3 32.0,151.3 34.0,149.9 36.0,148.3 38.0,146.4 40.0,144.1 42.0,141.4 44.0,138.2 46.0,134.6 48.0,130.5 50.0,126.0 52.0,120.9 54.0,115.5 56.0,109.6 58.0,103.4 60.0,97.0 62.0,90.5 64.0,84.0 66.0,77.6 68.0,71.5 70.0,65.8 72.0,60.7 74.0,56.3 76.0,52.8 78.0,50.1 80.0,48.5 82.0,48.0 84.0,48.5 86.0,50.1 88.0,52.8 90.0,56.3 92.0,60.7 94.0,65.8 96.0,71.5 98.0,77.6 100.0,84.0 102.0,90.5 104.0,97.0 106.0,103.4 108.0,109.6 110.0,115.5 112.0,120.9 114.0,126.0 116.0,130.5 118.0,134.6 120.0,138.2 122.0,141.4 124.0,144.1 126.0,146.4 128.0,148.3 130.0,149.9 132.0,151.3 134.0,152.3 136.0,153.2 138.0,153.9 140.0,154.4 142.0,154.8 144.0,155.1 146.0,155.4 148.0,155.5 150.0,155.7 152.0,155.8" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><line x1="10.0" y1="156.0" x2="154.0" y2="156.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="82.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">抛 4 次</text><line x1="62.0" y1="170.0" x2="102.0" y2="170.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="62.0" y1="164.0" x2="62.0" y2="176.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="102.0" y1="164.0" x2="102.0" y2="176.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><text x="82.0" y="194.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">±2</text><rect x="165.6" y="155.9" width="8.8" height="0.8" rx="1" style="fill:var(--accent)"/><rect x="175.6" y="155.0" width="8.8" height="1.0" rx="1" style="fill:var(--accent)"/><rect x="185.6" y="151.4" width="8.8" height="4.6" rx="1" style="fill:var(--accent)"/><rect x="195.6" y="141.0" width="8.8" height="15.0" rx="1" style="fill:var(--accent)"/><rect x="205.6" y="119.9" width="8.8" height="36.1" rx="1" style="fill:var(--accent)"/><rect x="215.6" y="89.8" width="8.8" height="66.2" rx="1" style="fill:var(--accent)"/><rect x="225.6" y="61.5" width="8.8" height="94.5" rx="1" style="fill:var(--accent)"/><rect x="235.6" y="49.7" width="8.8" height="106.3" rx="1" style="fill:var(--accent)"/><rect x="245.6" y="61.5" width="8.8" height="94.5" rx="1" style="fill:var(--accent)"/><rect x="255.6" y="89.8" width="8.8" height="66.2" rx="1" style="fill:var(--accent)"/><rect x="265.6" y="119.9" width="8.8" height="36.1" rx="1" style="fill:var(--accent)"/><rect x="275.6" y="141.0" width="8.8" height="15.0" rx="1" style="fill:var(--accent)"/><rect x="285.6" y="151.4" width="8.8" height="4.6" rx="1" style="fill:var(--accent)"/><rect x="295.6" y="155.0" width="8.8" height="1.0" rx="1" style="fill:var(--accent)"/><rect x="305.6" y="155.9" width="8.8" height="0.8" rx="1" style="fill:var(--accent)"/><polyline points="170.0,155.8 172.0,155.7 174.0,155.5 176.0,155.4 178.0,155.1 180.0,154.8 182.0,154.4 184.0,153.9 186.0,153.2 188.0,152.3 190.0,151.3 192.0,149.9 194.0,148.3 196.0,146.4 198.0,144.1 200.0,141.4 202.0,138.2 204.0,134.6 206.0,130.5 208.0,126.0 210.0,120.9 212.0,115.5 214.0,109.6 216.0,103.4 218.0,97.0 220.0,90.5 222.0,84.0 224.0,77.6 226.0,71.5 228.0,65.8 230.0,60.7 232.0,56.3 234.0,52.8 236.0,50.1 238.0,48.5 240.0,48.0 242.0,48.5 244.0,50.1 246.0,52.8 248.0,56.3 250.0,60.7 252.0,65.8 254.0,71.5 256.0,77.6 258.0,84.0 260.0,90.5 262.0,97.0 264.0,103.4 266.0,109.6 268.0,115.5 270.0,120.9 272.0,126.0 274.0,130.5 276.0,134.6 278.0,138.2 280.0,141.4 282.0,144.1 284.0,146.4 286.0,148.3 288.0,149.9 290.0,151.3 292.0,152.3 294.0,153.2 296.0,153.9 298.0,154.4 300.0,154.8 302.0,155.1 304.0,155.4 306.0,155.5 308.0,155.7 310.0,155.8" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><line x1="168.0" y1="156.0" x2="312.0" y2="156.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="240.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">抛 16 次</text><line x1="220.0" y1="170.0" x2="260.0" y2="170.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="220.0" y1="164.0" x2="220.0" y2="176.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="260.0" y1="164.0" x2="260.0" y2="176.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><text x="240.0" y="194.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">±4</text><rect x="326.1" y="155.8" width="3.8" height="0.8" rx="1" style="fill:var(--accent)"/><rect x="331.1" y="155.5" width="3.8" height="0.8" rx="1" style="fill:var(--accent)"/><rect x="336.1" y="154.8" width="3.8" height="1.2" rx="1" style="fill:var(--accent)"/><rect x="341.1" y="153.6" width="3.8" height="2.4" rx="1" style="fill:var(--accent)"/><rect x="346.1" y="151.3" width="3.8" height="4.7" rx="1" style="fill:var(--accent)"/><rect x="351.1" y="147.4" width="3.8" height="8.6" rx="1" style="fill:var(--accent)"/><rect x="356.1" y="141.3" width="3.8" height="14.7" rx="1" style="fill:var(--accent)"/><rect x="361.1" y="132.5" width="3.8" height="23.5" rx="1" style="fill:var(--accent)"/><rect x="366.1" y="120.7" width="3.8" height="35.3" rx="1" style="fill:var(--accent)"/><rect x="371.1" y="106.3" width="3.8" height="49.7" rx="1" style="fill:var(--accent)"/><rect x="376.1" y="90.3" width="3.8" height="65.7" rx="1" style="fill:var(--accent)"/><rect x="381.1" y="74.5" width="3.8" height="81.5" rx="1" style="fill:var(--accent)"/><rect x="386.1" y="60.9" width="3.8" height="95.1" rx="1" style="fill:var(--accent)"/><rect x="391.1" y="51.7" width="3.8" height="104.3" rx="1" style="fill:var(--accent)"/><rect x="396.1" y="48.4" width="3.8" height="107.6" rx="1" style="fill:var(--accent)"/><rect x="401.1" y="51.7" width="3.8" height="104.3" rx="1" style="fill:var(--accent)"/><rect x="406.1" y="60.9" width="3.8" height="95.1" rx="1" style="fill:var(--accent)"/><rect x="411.1" y="74.5" width="3.8" height="81.5" rx="1" style="fill:var(--accent)"/><rect x="416.1" y="90.3" width="3.8" height="65.7" rx="1" style="fill:var(--accent)"/><rect x="421.1" y="106.3" width="3.8" height="49.7" rx="1" style="fill:var(--accent)"/><rect x="426.1" y="120.7" width="3.8" height="35.3" rx="1" style="fill:var(--accent)"/><rect x="431.1" y="132.5" width="3.8" height="23.5" rx="1" style="fill:var(--accent)"/><rect x="436.1" y="141.3" width="3.8" height="14.7" rx="1" style="fill:var(--accent)"/><rect x="441.1" y="147.4" width="3.8" height="8.6" rx="1" style="fill:var(--accent)"/><rect x="446.1" y="151.3" width="3.8" height="4.7" rx="1" style="fill:var(--accent)"/><rect x="451.1" y="153.6" width="3.8" height="2.4" rx="1" style="fill:var(--accent)"/><rect x="456.1" y="154.8" width="3.8" height="1.2" rx="1" style="fill:var(--accent)"/><rect x="461.1" y="155.5" width="3.8" height="0.8" rx="1" style="fill:var(--accent)"/><rect x="466.1" y="155.8" width="3.8" height="0.8" rx="1" style="fill:var(--accent)"/><polyline points="328.0,155.8 330.0,155.7 332.0,155.5 334.0,155.4 336.0,155.1 338.0,154.8 340.0,154.4 342.0,153.9 344.0,153.2 346.0,152.3 348.0,151.3 350.0,149.9 352.0,148.3 354.0,146.4 356.0,144.1 358.0,141.4 360.0,138.2 362.0,134.6 364.0,130.5 366.0,126.0 368.0,120.9 370.0,115.5 372.0,109.6 374.0,103.4 376.0,97.0 378.0,90.5 380.0,84.0 382.0,77.6 384.0,71.5 386.0,65.8 388.0,60.7 390.0,56.3 392.0,52.8 394.0,50.1 396.0,48.5 398.0,48.0 400.0,48.5 402.0,50.1 404.0,52.8 406.0,56.3 408.0,60.7 410.0,65.8 412.0,71.5 414.0,77.6 416.0,84.0 418.0,90.5 420.0,97.0 422.0,103.4 424.0,109.6 426.0,115.5 428.0,120.9 430.0,126.0 432.0,130.5 434.0,134.6 436.0,138.2 438.0,141.4 440.0,144.1 442.0,146.4 444.0,148.3 446.0,149.9 448.0,151.3 450.0,152.3 452.0,153.2 454.0,153.9 456.0,154.4 458.0,154.8 460.0,155.1 462.0,155.4 464.0,155.5 466.0,155.7 468.0,155.8" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><line x1="326.0" y1="156.0" x2="470.0" y2="156.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="398.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">抛 64 次</text><line x1="378.0" y1="170.0" x2="418.0" y2="170.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="378.0" y1="164.0" x2="378.0" y2="176.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="418.0" y1="164.0" x2="418.0" y2="176.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><text x="398.0" y="194.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">±8</text>
</svg>
<figcaption>图 8　横轴都按标准差缩放，让三张图的橙色横杠一样宽。抛得越多，柱子越细，顶端越贴近同一条钟形曲线。</figcaption>
</figure>

这条钟形曲线叫**正态分布**。它只由两个数决定：平均决定中心在哪，标准差决定有多宽。平均是 0、标准差是 1 的那一条，叫**标准正态分布**。

曲线的高低有现成的式子。离平均 $z$ 个标准差的地方，高度是正中间的 $e^{-z^2/2}$ 倍（$e$ 的多少次方，上一讲第十一步讲过）。拿抛 64 次来对，标准差是 $\sqrt{64} = 8$，所以和是 8、16、24，就是 $z = 1$、$2$、$3$：

| 和 | $z$ | 硬币：机会是正中间的几倍 | $e^{-z^2/2}$ |
| --- | --- | --- | --- |
| 0 | 0 | 1 | 1 |
| 8 | 1 | 0.610 | 0.607 |
| 16 | 2 | 0.137 | 0.135 |
| 24 | 3 | 0.011 | 0.011 |

只抛 64 次，两列已经很接近。到 3 个标准差的地方，高度只剩正中间的百分之一左右。

正态分布还附带一把很好用的尺子。所有柱子的机会加起来是 100%；换成光滑的曲线，就是曲线底下的面积一共 100%。量一量中间那一段占多少，得到三个现成的数：

- 约 68.3% 落在平均的 1 个标准差以内；
- 约 95.4% 落在 2 个标准差以内；
- 约 99.73% 落在 3 个标准差以内。

记住中间那条就够用：**大约 95% 落在 2 个标准差以内**。拿抛 100 次对一下，标准差是 10，和在 $-20$ 到 $20$ 之间的机会，准确算出来是 96.5%；抛 10,000 次，在 $-200$ 到 $200$ 之间的机会是 95.6%。次数越多，越接近那个 95.4%。

换掉硬币也行。每次加的不是 $\pm 1$，而是别的随机数，只要它们互不影响、个数够多、没有哪一个特别大，加起来的形状也会靠近钟形。这个结论叫**中心极限定理**。测量误差、噪声常常是很多小原因加在一起，所以常常可以当正态分布来算。

<details class="pause"><summary>停一下：一个随机数的标准差是 8，另一个是 6，互不影响。加起来，标准差是多少？</summary>

不是 14。能直接加的是方差：$8^2 + 6^2 = 64 + 36 = 100$，开根号是 $10$。

用硬币也能看明白：标准差是 8 的，就像抛 64 次的和；标准差是 6 的，就像抛 36 次的和。合在一起就是抛 100 次，标准差是 $\sqrt{100} = 10$。

顺便还能看出另一件事：抛 64 次的和是钟形，抛 36 次的和也是钟形，加在一起是抛 100 次的和，还是钟形。**两个互不影响的正态随机数相加，结果还是正态的**，讲扩散模型时会用到。

</details>

## 第八步：换成平均，缩到 $1/\sqrt{n}$

很多时候我们不要总和，要平均：把 $n$ 个数加起来，再除以 $n$。平均又一般会偏多远？

先要一条小规则：**每个结果都乘上同一个数，散开的程度会怎样变？** 第二步已经见过一次：$\pm 1$ 都乘 3 变成 $\pm 3$，方差从 1 变成 9，标准差从 1 变成 3。一般地，每个数乘 $k$，它离平均的距离也乘 $k$，平方以后就乘 $k^2$：

$$
\operatorname{Var}(kx) = k^2 \operatorname{Var}(x)
$$

标准差是方差开根号，所以只乘 $k$（$k$ 是负数时，乘它的绝对值）。

取平均就是把和除以 $n$，也就是乘 $\frac{1}{n}$。和的标准差是 $\sqrt{n}$，所以平均的标准差是：

$$
\frac{1}{n} \times \sqrt{n} = \frac{\sqrt{n}}{\sqrt{n} \times \sqrt{n}} = \frac{1}{\sqrt{n}}
$$

中间那一步把 $n$ 写成了 $\sqrt{n} \times \sqrt{n}$，上下约掉一个 $\sqrt{n}$。代入 $n = 4$，是 $1/2 = 0.5$；$n = 16$，是 $1/4 = 0.25$；$n = 64$，是 $1/8 = 0.125$。

<figure class="fig">
<svg viewBox="0 0 480 288" role="img" aria-label="抛 4 次、16 次、64 次取平均，越来越集中在 0 附近">
<rect x="23.0" y="65.3" width="6.0" height="8.7" rx="1" style="fill:var(--accent)"/><rect x="98.0" y="39.3" width="6.0" height="34.7" rx="1" style="fill:var(--accent)"/><rect x="173.0" y="22.0" width="6.0" height="52.0" rx="1" style="fill:var(--accent)"/><rect x="248.0" y="39.3" width="6.0" height="34.7" rx="1" style="fill:var(--accent)"/><rect x="323.0" y="65.3" width="6.0" height="8.7" rx="1" style="fill:var(--accent)"/><line x1="18.0" y1="74.0" x2="334.0" y2="74.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="101.0" y1="87.0" x2="251.0" y2="87.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="101.0" y1="81.0" x2="101.0" y2="93.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="251.0" y1="81.0" x2="251.0" y2="93.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="346.0" y="48.0" font-size="16" text-anchor="start" style="fill:var(--fg)">抛 4 次取平均</text><text x="346.0" y="72.0" font-size="16" text-anchor="start" style="fill:var(--warn)">标准差 0.5</text><rect x="60.5" y="157.5" width="6.0" height="0.8" rx="1" style="fill:var(--accent)"/><rect x="79.2" y="155.7" width="6.0" height="2.3" rx="1" style="fill:var(--accent)"/><rect x="98.0" y="150.6" width="6.0" height="7.4" rx="1" style="fill:var(--accent)"/><rect x="116.8" y="140.4" width="6.0" height="17.6" rx="1" style="fill:var(--accent)"/><rect x="135.5" y="125.6" width="6.0" height="32.4" rx="1" style="fill:var(--accent)"/><rect x="154.2" y="111.8" width="6.0" height="46.2" rx="1" style="fill:var(--accent)"/><rect x="173.0" y="106.0" width="6.0" height="52.0" rx="1" style="fill:var(--accent)"/><rect x="191.8" y="111.8" width="6.0" height="46.2" rx="1" style="fill:var(--accent)"/><rect x="210.5" y="125.6" width="6.0" height="32.4" rx="1" style="fill:var(--accent)"/><rect x="229.2" y="140.4" width="6.0" height="17.6" rx="1" style="fill:var(--accent)"/><rect x="248.0" y="150.6" width="6.0" height="7.4" rx="1" style="fill:var(--accent)"/><rect x="266.8" y="155.7" width="6.0" height="2.3" rx="1" style="fill:var(--accent)"/><rect x="285.5" y="157.5" width="6.0" height="0.8" rx="1" style="fill:var(--accent)"/><line x1="18.0" y1="158.0" x2="334.0" y2="158.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="138.5" y1="171.0" x2="213.5" y2="171.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="138.5" y1="165.0" x2="138.5" y2="177.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="213.5" y1="165.0" x2="213.5" y2="177.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="346.0" y="132.0" font-size="16" text-anchor="start" style="fill:var(--fg)">抛 16 次取平均</text><text x="346.0" y="156.0" font-size="16" text-anchor="start" style="fill:var(--warn)">标准差 0.25</text><rect x="117.9" y="241.4" width="3.8" height="0.8" rx="1" style="fill:var(--accent)"/><rect x="122.6" y="240.8" width="3.8" height="1.2" rx="1" style="fill:var(--accent)"/><rect x="127.2" y="239.7" width="3.8" height="2.3" rx="1" style="fill:var(--accent)"/><rect x="131.9" y="237.8" width="3.8" height="4.2" rx="1" style="fill:var(--accent)"/><rect x="136.6" y="234.9" width="3.8" height="7.1" rx="1" style="fill:var(--accent)"/><rect x="141.3" y="230.6" width="3.8" height="11.4" rx="1" style="fill:var(--accent)"/><rect x="146.0" y="224.9" width="3.8" height="17.1" rx="1" style="fill:var(--accent)"/><rect x="150.7" y="218.0" width="3.8" height="24.0" rx="1" style="fill:var(--accent)"/><rect x="155.4" y="210.3" width="3.8" height="31.7" rx="1" style="fill:var(--accent)"/><rect x="160.1" y="202.6" width="3.8" height="39.4" rx="1" style="fill:var(--accent)"/><rect x="164.8" y="196.0" width="3.8" height="46.0" rx="1" style="fill:var(--accent)"/><rect x="169.4" y="191.6" width="3.8" height="50.4" rx="1" style="fill:var(--accent)"/><rect x="174.1" y="190.0" width="3.8" height="52.0" rx="1" style="fill:var(--accent)"/><rect x="178.8" y="191.6" width="3.8" height="50.4" rx="1" style="fill:var(--accent)"/><rect x="183.5" y="196.0" width="3.8" height="46.0" rx="1" style="fill:var(--accent)"/><rect x="188.2" y="202.6" width="3.8" height="39.4" rx="1" style="fill:var(--accent)"/><rect x="192.9" y="210.3" width="3.8" height="31.7" rx="1" style="fill:var(--accent)"/><rect x="197.6" y="218.0" width="3.8" height="24.0" rx="1" style="fill:var(--accent)"/><rect x="202.2" y="224.9" width="3.8" height="17.1" rx="1" style="fill:var(--accent)"/><rect x="206.9" y="230.6" width="3.8" height="11.4" rx="1" style="fill:var(--accent)"/><rect x="211.6" y="234.9" width="3.8" height="7.1" rx="1" style="fill:var(--accent)"/><rect x="216.3" y="237.8" width="3.8" height="4.2" rx="1" style="fill:var(--accent)"/><rect x="221.0" y="239.7" width="3.8" height="2.3" rx="1" style="fill:var(--accent)"/><rect x="225.7" y="240.8" width="3.8" height="1.2" rx="1" style="fill:var(--accent)"/><rect x="230.4" y="241.4" width="3.8" height="0.8" rx="1" style="fill:var(--accent)"/><line x1="18.0" y1="242.0" x2="334.0" y2="242.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="157.2" y1="255.0" x2="194.8" y2="255.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="157.2" y1="249.0" x2="157.2" y2="261.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="194.8" y1="249.0" x2="194.8" y2="261.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="346.0" y="216.0" font-size="16" text-anchor="start" style="fill:var(--fg)">抛 64 次取平均</text><text x="346.0" y="240.0" font-size="16" text-anchor="start" style="fill:var(--warn)">标准差 0.125</text><text x="26.0" y="280.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="176.0" y="280.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="326.0" y="280.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">+1</text>
</svg>
<figcaption>图 9　三行用同一把尺子，都是从 −1 到 +1。次数乘 4，平均散开的程度就减半：0.5、0.25、0.125。</figcaption>
</figure>

把「和」与「平均」放在一起看，很容易混淆的一件事就清楚了：

| 抛的次数 | 和一般离 0 多远 | 平均一般离 0 多远 |
| --- | --- | --- |
| 100 | 10 | 0.1 |
| 10,000 | 100 | 0.01 |
| 1,000,000 | 1,000 | 0.001 |

「抛得越多，正反越接近各一半」，说的是最右一列，平均越来越靠近 0。正面比反面多出来的**次数**，就是中间那一列的「和」（一次正面 $+1$，一次反面 $-1$，抵掉以后剩下的）。它并没有越来越小，一般反而越差越多，只是和总次数一比，显得越来越小。

<details class="pause"><summary>停一下：抛 100 次，平均的标准差是 0.1。想把它减到 0.05，一共要抛多少次？</summary>

要 $\frac{1}{\sqrt{n}} = 0.05$，也就是 $\sqrt{n} = \frac{1}{0.05} = 20$，两边平方，$n = 400$。

想散开的程度减半，次数要变成 4 倍，不是 2 倍。模型评测那一讲会用这条规律算考卷分数的误差。

</details>

## 第九步：0 到 1 之间的随机数，方差是 1/12

硬币只有两个值。电脑里更常用的是 0 到 1 之间的随机数，落在哪里机会都一样（Token 那一讲抽 token 时，用的就是它）。这样的数叫**均匀**的随机数。它的平均在正中间，是 0.5。方差呢？

全部减去 0.5，变成 $-0.5$ 到 $0.5$。整体平移不改变离平均的距离，方差不变，而平均成了 0，好算。

它可能的取值多得数不清，没法像硬币那样一个个列。换个办法：用一串硬币把它**拼**出来。

- 第 1 枚决定落在左半边还是右半边：从 0 往左或往右挪 $\frac{1}{4}$，到那一半的正中间。
- 第 2 枚决定落在这一半里的左边还是右边：再挪 $\frac{1}{8}$。
- 第 3 枚再挪 $\frac{1}{16}$，以后每一枚的步子都是上一枚的一半。

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="用正负四分之一、八分之一、十六分之一的硬币一步步拼出均匀的随机数">
<line x1="184.0" y1="40.0" x2="104.0" y2="90.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="184.0" y1="40.0" x2="264.0" y2="90.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="104.0" y1="102.0" x2="64.0" y2="152.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="104.0" y1="102.0" x2="144.0" y2="152.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="264.0" y1="102.0" x2="224.0" y2="152.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="264.0" y1="102.0" x2="304.0" y2="152.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="64.0" y1="164.0" x2="44.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="64.0" y1="164.0" x2="84.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="144.0" y1="164.0" x2="124.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="144.0" y1="164.0" x2="164.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="224.0" y1="164.0" x2="204.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="224.0" y1="164.0" x2="244.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="304.0" y1="164.0" x2="284.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="304.0" y1="164.0" x2="324.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="24.0" y1="34.0" x2="344.0" y2="34.0" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="184.0" cy="34" r="5" style="fill:var(--accent)"/><line x1="24.0" y1="96.0" x2="344.0" y2="96.0" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="104.0" cy="96" r="5" style="fill:var(--accent)"/><circle cx="264.0" cy="96" r="5" style="fill:var(--accent)"/><line x1="24.0" y1="158.0" x2="344.0" y2="158.0" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="64.0" cy="158" r="5" style="fill:var(--accent)"/><circle cx="144.0" cy="158" r="5" style="fill:var(--accent)"/><circle cx="224.0" cy="158" r="5" style="fill:var(--accent)"/><circle cx="304.0" cy="158" r="5" style="fill:var(--accent)"/><line x1="24.0" y1="220.0" x2="344.0" y2="220.0" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="44.0" cy="220" r="5" style="fill:var(--accent)"/><circle cx="84.0" cy="220" r="5" style="fill:var(--accent)"/><circle cx="124.0" cy="220" r="5" style="fill:var(--accent)"/><circle cx="164.0" cy="220" r="5" style="fill:var(--accent)"/><circle cx="204.0" cy="220" r="5" style="fill:var(--accent)"/><circle cx="244.0" cy="220" r="5" style="fill:var(--accent)"/><circle cx="284.0" cy="220" r="5" style="fill:var(--accent)"/><circle cx="324.0" cy="220" r="5" style="fill:var(--accent)"/><text x="360.0" y="90.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 枚：±1/4</text><text x="360.0" y="111.0" font-size="15" text-anchor="start" style="fill:var(--warn)">方差加到 0.0625</text><text x="360.0" y="152.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 2 枚：±1/8</text><text x="360.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--warn)">方差加到 0.0781</text><text x="360.0" y="214.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 3 枚：±1/16</text><text x="360.0" y="235.0" font-size="15" text-anchor="start" style="fill:var(--warn)">方差加到 0.0820</text><text x="24.0" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−0.5</text><text x="184.0" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="344.0" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.5</text>
</svg>
<figcaption>图 10　从 0 出发，每抛一枚就往左或往右挪一步，步子一次比一次小一半。每一行的蓝点间隔都相等，越往下越密，最后铺满 −0.5 到 0.5。右边的方差是抛到这一枚为止加起来的。</figcaption>
</figure>

抛完 3 枚，有 8 个位置，间隔相等，机会相等。一直抛下去，$-0.5$ 到 $0.5$ 之间就被均匀地铺满了。

现在只剩老一套。第 1 枚是 $\pm\frac{1}{4}$ 的硬币，方差是 $\left(\frac{1}{4}\right)^2 = \frac{1}{16}$；第 2 枚是 $\frac{1}{64}$；第 3 枚是 $\frac{1}{256}$。硬币互不影响，方差直接相加，总和记作 $V$：

$$
V = \frac{1}{16} + \frac{1}{64} + \frac{1}{256} + \cdots
$$

后一项总是前一项的 $\frac{1}{4}$。所以从第二项往后的那一长串，正好是整个 $V$ 的 $\frac{1}{4}$：

$$
V = \frac{1}{16} + \frac{1}{4}V
$$

两边减去 $\frac{1}{4}V$，再乘 $\frac{4}{3}$：

$$
\begin{aligned}
\frac{3}{4}V &= \frac{1}{16} \\[8pt]
V &= \frac{1}{16} \times \frac{4}{3} = \frac{1}{12} \approx 0.0833
\end{aligned}
$$

图 10 右边一路加上来的 0.0625、0.0781、0.0820，正在往它靠近。标准差是 $\sqrt{1/12} \approx 0.289$。

模型量化那一讲里，四舍五入产生的误差，可以当成 $-0.5$ 格到 $0.5$ 格之间的均匀随机数（1 格是相邻两个能存的数之间的距离）。那里会说一个误差一般是 0.289 格，就是这么来的。

## 第十步：两串随机数的点积，一般是 $\sqrt{d}$

现在回到大模型。上一讲的点积，是两串数逐项相乘再相加。如果两串数都是随机的，点积一般有多大？

先让每个数都是 $\pm 1$ 的硬币。取两个 8 维的向量，和上一讲一样记作 $a$、$b$（从这里起，$a$、$b$ 是两串数，不再是两次抛硬币）：

<figure class="fig">
<svg viewBox="0 0 480 188" role="img" aria-label="两串各 8 个正负一逐项相乘，乘积还是正负一">
<text x="32.0" y="32.0" font-size="18" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">a</tspan></text><circle cx="76.0" cy="26.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="76.0" y="31.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="118.0" cy="26.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="118.0" y="31.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="160.0" cy="26.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="160.0" y="31.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="202.0" cy="26.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="202.0" y="31.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="244.0" cy="26.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="244.0" y="31.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="286.0" cy="26.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="286.0" y="31.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="328.0" cy="26.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="328.0" y="31.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="370.0" cy="26.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="370.0" y="31.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><text x="32.0" y="74.0" font-size="18" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">b</tspan></text><circle cx="76.0" cy="68.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="76.0" y="73.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="118.0" cy="68.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="118.0" y="73.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="160.0" cy="68.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="160.0" y="73.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="202.0" cy="68.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="202.0" y="73.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="244.0" cy="68.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="244.0" y="73.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="286.0" cy="68.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="286.0" y="73.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="328.0" cy="68.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="328.0" y="73.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="370.0" cy="68.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="370.0" y="73.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><text x="32.0" y="138.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">乘积</text><circle cx="76.0" cy="132.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="76.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="118.0" cy="132.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="118.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="160.0" cy="132.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="160.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="202.0" cy="132.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="202.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="244.0" cy="132.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="244.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="286.0" cy="132.0" r="14" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="286.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−1</text><circle cx="328.0" cy="132.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="328.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><circle cx="370.0" cy="132.0" r="14" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="370.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">+1</text><text x="76.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">↓</text><text x="118.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">↓</text><text x="160.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">↓</text><text x="202.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">↓</text><text x="244.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">↓</text><text x="286.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">↓</text><text x="328.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">↓</text><text x="370.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">↓</text><text x="404.0" y="138.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--accent)">和 +2</text><text x="223.0" y="176.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">每个乘积是 +1 还是 −1，仍然机会各半：等于抛了 8 次</text>
</svg>
<figcaption>图 11　上下两个数同号，乘积是 +1；异号，乘积是 −1。8 个乘积加起来就是点积，这次是 +2。</figcaption>
</figure>

$b$ 的那一枚是一半 $+1$、一半 $-1$。乘上 $a$ 的 $+1$，不变；乘上 $a$ 的 $-1$，正反对调，还是一半一半。所以每个乘积仍然是一枚硬币，8 维的点积就是抛 8 次硬币的和，标准差是 $\sqrt{8} \approx 2.83$。

真实向量里的数不只是 $\pm 1$，有大有小。只要每个数的平均是 0、方差是 1，并且互不影响，结论还是一样。分三小步。

**(1) 一个乘积的平均是 0**。$a_i$、$b_i$ 是两串里的第 $i$ 个数。不管 $a_i$ 是多少，$b_i$ 都有正有负，平均是 0，乘上 $a_i$ 之后平均还是 0。

**(2) 一个乘积的方差是 1**。平均是 0，方差就是平方的平均，要算的是 $(a_i b_i)^2 = a_i^2 \, b_i^2$ 的平均。$a_i$ 自己的平均是 0、方差是 1，所以 $a_i^2$ 的平均是 1；$b_i^2$ 的平均也是 1。剩下的问题是：两个平均都知道了，乘积的平均是多少？互不影响的两个数，乘积的平均等于平均的乘积。用小数字看为什么：假设 $a_i^2$ 一半机会是 0.5，一半机会是 1.5，平均是 1；$b_i^2$ 也一样。4 种搭配机会相同，乘积的平均是

$$
\begin{aligned}
&\tfrac{1}{4}\,(0.5 \times 0.5 + 0.5 \times 1.5 \\
&\qquad + 1.5 \times 0.5 + 1.5 \times 1.5) \\[10pt]
&= \frac{(0.5 + 1.5) \times (0.5 + 1.5)}{2 \times 2} \\[10pt]
&= \frac{0.5 + 1.5}{2} \times \frac{0.5 + 1.5}{2} \\[8pt]
&= 1 \times 1 = 1
\end{aligned}
$$

先把四项收回成两个括号相乘，再把分母的 4 拆成两个 2，一边分一个，正好是两个平均相乘。所以：

$$
\operatorname{Var}(a_i b_i) = \overline{a_i^2} \times \overline{b_i^2} = 1 \times 1 = 1
$$

**(3) $d$ 个乘积相加**。向量有 $d$ 维，就是 $d$ 个方差为 1 的数相加，方差是 $d$：

$$
\operatorname{std}(a \cdot b) = \sqrt{d}
$$

128 维，$\sqrt{128} \approx 11.3$；4096 维，$\sqrt{4096} = 64$。维数越高，点积散得越开。

想让它不随维数变大，就把点积除以 $\sqrt{d}$。按第八步的小规则，标准差也跟着除以 $\sqrt{d}$，变成 $\sqrt{d} / \sqrt{d} = 1$，几维都一样。下一讲注意力的公式里，分母上那个根号就是干这个的；它为什么要紧，到那时再说。

<details class="pause"><summary>停一下：两串数的标准差不是 1，都是 0.1。128 维的点积，标准差是多少？</summary>

每个数的方差是 $0.1^2 = 0.01$，也就是平方的平均是 0.01。一个乘积的方差是 $0.01 \times 0.01 = 0.0001$，128 个加起来是 $0.0128$，开根号约 $0.113$。

换个算法：$0.1 \times 0.1 \times \sqrt{128} = 0.01 \times 11.3 = 0.113$，一样。

</details>

## 第十一步：参数一开始该取多大

最后一个用处。上一讲说，矩阵里的参数训练开始时是随机数。那这些随机数该取多大？

看一层 $y = Wx$，$x$ 和 $y$ 是两个 $d$ 维的向量，写法和上一讲一样。$y$ 的每一个数，是 $W$ 的一行和 $x$ 的点积。把这一行记作 $w_1, w_2, \dots, w_d$，它们是平均为 0、标准差为 $\sigma$ 的随机数，要挑的就是这个 $\sigma$：

$$
y_1 = w_1 x_1 + w_2 x_2 + \cdots + w_d x_d
$$

$x$ 是已经送进来的，不随机。$w_1$ 乘上一个固定的数 $x_1$，平均还是 0；按第八步的小规则，方差从 $\sigma^2$ 变成 $\sigma^2 x_1^2$。$d$ 项互不影响，方差相加：

$$
\begin{aligned}
\operatorname{Var}(y_1) &= \sigma^2 x_1^2 + \sigma^2 x_2^2 + \cdots + \sigma^2 x_d^2 \\
&= \sigma^2 \,(x_1^2 + x_2^2 + \cdots + x_d^2)
\end{aligned}
$$

括号里是 $d$ 个平方相加，等于「平方的平均」乘 $d$。假设 $x$ 里的数一般大小是 1，也就是平方的平均是 1，括号里就是 $d$：

$$
\operatorname{Var}(y_1) = \sigma^2 d \qquad \operatorname{std}(y_1) = \sigma\sqrt{d}
$$

$y_1$ 的平均是 0，标准差就是它一般有多大：从 1 变成了 $\sigma\sqrt{d}$。

再过一层，送进去的数一般大小不再是 1，记作 $r$。这时平方的平均是 $r^2$，括号里是 $r^2 d$，方差是 $\sigma^2 r^2 d$，开根号是 $\sigma\sqrt{d} \times r$。所以不管进来的数多大，每过一层，大小就乘一次 $\sigma\sqrt{d}$。取 $d = 64$，$\sqrt{64} = 8$，挑三个 $\sigma$ 比一比：

| $\sigma$ | 每层乘 $8\sigma$ | 过 20 层 |
| --- | --- | --- |
| 0.25 | 2 | $2^{20} \approx 100$ 万倍 |
| 0.125 | 1 | 1 倍 |
| 0.0625 | 0.5 | 约百万分之一 |

真的造 20 个 $64 \times 64$ 的随机矩阵，一层层乘下去，每过一层就量一次「数一般有多大」（64 个数平方，取平均，再开根号）：

<figure class="fig">
<svg viewBox="0 0 480 278" role="img" aria-label="三种初始标准差下，向量里的数随层数的变化">
<line x1="74.0" y1="38.3" x2="344.0" y2="38.3" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="66.0" y="43.3" font-size="14" text-anchor="end" style="fill:var(--muted)">100 万</text><line x1="74.0" y1="70.2" x2="344.0" y2="70.2" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="66.0" y="75.2" font-size="14" text-anchor="end" style="fill:var(--muted)">1 万</text><line x1="74.0" y1="102.1" x2="344.0" y2="102.1" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="66.0" y="107.1" font-size="14" text-anchor="end" style="fill:var(--muted)">100</text><line x1="74.0" y1="134.0" x2="344.0" y2="134.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="66.0" y="139.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><line x1="74.0" y1="165.9" x2="344.0" y2="165.9" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="66.0" y="170.9" font-size="14" text-anchor="end" style="fill:var(--muted)">0.01</text><line x1="74.0" y1="197.8" x2="344.0" y2="197.8" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="66.0" y="202.8" font-size="14" text-anchor="end" style="fill:var(--muted)">10⁻⁴</text><line x1="74.0" y1="229.7" x2="344.0" y2="229.7" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="66.0" y="234.7" font-size="14" text-anchor="end" style="fill:var(--muted)">10⁻⁶</text><polyline points="74.0,134.0 87.5,129.6 101.0,124.7 114.5,119.2 128.0,115.0 141.5,109.7 155.0,104.6 168.5,100.0 182.0,95.1 195.5,90.8 209.0,85.7 222.5,80.6 236.0,76.0 249.5,71.0 263.0,65.7 276.5,60.9 290.0,55.7 303.5,49.8 317.0,45.0 330.5,40.6 344.0,36.1" style="stroke:var(--muted);stroke-width:2.6;fill:none"/><circle cx="74.0" cy="134.0" r="3.6" style="fill:var(--muted)"/><circle cx="141.5" cy="109.7" r="3.6" style="fill:var(--muted)"/><circle cx="209.0" cy="85.7" r="3.6" style="fill:var(--muted)"/><circle cx="276.5" cy="60.9" r="3.6" style="fill:var(--muted)"/><circle cx="344.0" cy="36.1" r="3.6" style="fill:var(--muted)"/><text x="354.0" y="33.1" font-size="15" text-anchor="start" style="fill:var(--warn)">标准差 0.25</text><text x="354.0" y="52.1" font-size="15" text-anchor="start" style="fill:var(--fg)">每层 × 2</text><polyline points="74.0,134.0 87.5,134.4 101.0,134.3 114.5,133.6 128.0,134.2 141.5,133.7 155.0,133.3 168.5,133.6 182.0,133.5 195.5,134.0 209.0,133.7 222.5,133.4 236.0,133.6 249.5,133.4 263.0,132.9 276.5,132.9 290.0,132.4 303.5,131.3 317.0,131.4 330.5,131.8 344.0,132.1" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><circle cx="74.0" cy="134.0" r="3.6" style="fill:var(--accent)"/><circle cx="141.5" cy="133.7" r="3.6" style="fill:var(--accent)"/><circle cx="209.0" cy="133.7" r="3.6" style="fill:var(--accent)"/><circle cx="276.5" cy="132.9" r="3.6" style="fill:var(--accent)"/><circle cx="344.0" cy="132.1" r="3.6" style="fill:var(--accent)"/><text x="354.0" y="129.1" font-size="15" text-anchor="start" style="fill:var(--warn)">标准差 0.125</text><text x="354.0" y="148.1" font-size="15" text-anchor="start" style="fill:var(--accent)">每层 × 1</text><polyline points="74.0,134.0 87.5,139.2 101.0,143.9 114.5,148.0 128.0,153.4 141.5,157.7 155.0,162.1 168.5,167.2 182.0,171.9 195.5,177.2 209.0,181.7 222.5,186.2 236.0,191.2 249.5,195.8 263.0,200.1 276.5,204.9 290.0,209.2 303.5,212.9 317.0,217.8 330.5,223.0 344.0,228.1" style="stroke:var(--muted);stroke-width:2.6;fill:none"/><circle cx="74.0" cy="134.0" r="3.6" style="fill:var(--muted)"/><circle cx="141.5" cy="157.7" r="3.6" style="fill:var(--muted)"/><circle cx="209.0" cy="181.7" r="3.6" style="fill:var(--muted)"/><circle cx="276.5" cy="204.9" r="3.6" style="fill:var(--muted)"/><circle cx="344.0" cy="228.1" r="3.6" style="fill:var(--muted)"/><text x="354.0" y="225.1" font-size="15" text-anchor="start" style="fill:var(--warn)">标准差 0.0625</text><text x="354.0" y="244.1" font-size="15" text-anchor="start" style="fill:var(--fg)">每层 ÷ 2</text><text x="74.0" y="266.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="141.5" y="266.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="209.0" y="266.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="276.5" y="266.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">15</text><text x="344.0" y="266.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20 层</text>
</svg>
<figcaption>图 12　64 维的向量连过 20 个随机矩阵，纵轴是向量里的数一般有多大，每一格差 100 倍。三条线用的是同一批随机数，只差初始的标准差。</figcaption>
</figure>

实际算出来，第 20 层的数一般是 138 万、1.31 和百万分之 1.25。矩阵是随机的，所以不会正好等于表里的估计，换一批还会再变一点，但都在同一个量级。要让数既不爆掉也不缩没，每层乘的倍数得是 1：

$$
\sigma\sqrt{d} = 1 \quad\Longrightarrow\quad \sigma = \frac{1}{\sqrt{d}}
$$

$d = 64$ 时正是 $1/8 = 0.125$。

真实网络的层与层之间还有别的零件，$\sigma$ 要在这个基础上调一调。2015 年何恺明等人的一篇论文研究的网络，每层之后都有一步把负数变成 0（叫 ReLU，MLP 那一讲会讲），正负本来各占一半，负的那一半变成 0 以后，平方的平均也只剩一半。每过一层，平方的平均乘的倍数就从 $\sigma^2 d$ 变成 $\frac{1}{2}\sigma^2 d$。要让它等于 1，得取 $\sigma = \sqrt{2/d}$（$d$ 仍然是每个输出要加的项数）。他们拿图像网络比较两种取法：22 层时，两种都训得动；到了 30 层，$\sqrt{2/d}$ 还训得动，$\sqrt{1/d}$ 完全训不动。每层只差 $\sqrt{2}$ 倍，30 层累积下来就是 $(\sqrt{2})^{30} = 2^{15} = 32{,}768$ 倍。

大模型的宽度大，$\sigma$ 就小。GPT-2 最小的版本 $d = 768$，$1/\sqrt{768} \approx 0.036$；Qwen3-0.6B 的 $d = 1024$，$1/\sqrt{1024} \approx 0.031$。两个模型的配置文件里写的初始标准差都是 0.02，在同一个量级。

## 合起来：一枚硬币，管后面好几讲

| 这一讲的东西 | 怎么算 | 硬币的例子 |
| --- | --- | --- |
| 平均 | 每个值乘它的机会，再相加 | 0 |
| 方差 | 离平均的距离，平方，再平均 | 1 |
| 标准差 | 方差开根号，读作「一般偏多远」 | 1 |
| 都乘 $k$ | 方差乘 $k^2$，标准差乘 $k$ | $\pm 3$：方差 9 |
| $n$ 个相加 | 方差相加，标准差 $\sqrt{n}$ | 100 次：10 |
| $n$ 个取平均 | 标准差 $1/\sqrt{n}$ | 100 次：0.1 |

这几样东西，后面会反复遇到：

- **注意力**（下一讲）：两个 128 维向量的点积，一般在 11.3 上下，要除以 $\sqrt{128}$ 再用。
- **模型量化**：4096 个舍入误差加起来，最坏 2048 格，一般只有 $0.289 \times 64 \approx 18.5$ 格。
- **残差连接**：100 层的修正量有正有负，加起来一般是单层的 $\sqrt{100} = 10$ 倍，所以每层要先缩小。
- **LayerNorm**：给一个向量里的数算平均和标准差，再减掉、除掉。
- **模型评测**：考卷分数是很多道题的平均，误差按 $1/\sqrt{n}$ 缩小。
- **扩散模型**：往图上一次次加正态噪声，靠「方差直接相加」一步算到底。

## 实验里讲了什么

1. **把所有结果列出来**：抛 1 到 5 次，每种结果都是一个能点的格子，看它给方差贡献多少；正反面记几分也可以改。
2. **两枚硬币互相影响**：拖动「照抄」的程度，看 $2ab$ 的平均不再是 0，方差从 0 变到 4。
3. **抛 $n$ 次**：真抛 4000 轮，拖 $n$，看和的散开程度跟着 $\sqrt{n}$ 走；换成看平均，又缩到 $1/\sqrt{n}$；硬币也可以换成均匀的随机数。
4. **用硬币拼出均匀的随机数**：一枚一枚加，看方差怎么走到 1/12。
5. **随机向量的点积**：维数从 2 拖到 4096，量出来的标准差落在 $\sqrt{d}$ 上；除以 $\sqrt{d}$ 之后，几维都是 1。
6. **随机矩阵一层层乘**：拖初始的标准差，自己找到不爆也不缩的那个值。

## 和前后两讲的关系

上一讲把大模型要用的运算算了一遍：点积、矩阵乘向量、softmax。那里的数都是给定的；这一讲补上「数是随机的」时会怎样：平均、方差、标准差，以及加起来只有 $\sqrt{n}$ 倍。下一讲拆开注意力，回到上一讲的那 4 个 token。讲到公式里为什么要除以一个根号时，用的就是这里第十步的结果。

## 延伸阅读

- 3Blue1Brown，*But what is the Central Limit Theorem?*（很多个随机数相加为什么会变成钟形，动画）
- He et al., *Delving Deep into Rectifiers* (2015)，第 2.2 节（初始的随机数该取多大）
- Glorot & Bengio, *Understanding the difficulty of training deep feedforward neural networks* (2010)
