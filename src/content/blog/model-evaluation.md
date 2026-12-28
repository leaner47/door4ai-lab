---
title: "模型怎么评测：困惑度、benchmark 和为什么分数会骗人"
description: "一张 10 道题的小考卷从头用到尾：困惑度为什么等于「在几个选项里犹豫」，70% 这个分数的误差有多大，A 比 B 多对一道能不能说明更强，同一道题多跑几次怎么算 pass@k，漏了三道题分数会怎样，从 N 个里挑最好的会虚高多少，Elo 一场一场怎么改，让模型当裁判会偏向谁，最后给自己的任务做一套小 eval。八个可交互实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["评测", "困惑度", "benchmark", "pass@k", "数据污染", "Elo"]
lab: /labs/model-evaluation/
series: ai-mastery
order: 45
---

<!-- 本文由 labs-src/model-evaluation/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

评测就是给模型打分：出一套题，定一条判分规则，数它对了几道。打分容易，读懂分数难。同一个模型什么都没改，分数会因为运气上下晃；测试题漏进训练数据、专门盯着榜单调、从很多次里挑最好的一次，都能让分数上涨而能力不涨。所以看到一个分数，先问三件事：**它测的是什么、误差有多大、有没有被刷高**。最靠得住的，是在你自己的任务上建一套小 eval。

这一讲从头到尾用同一张 10 道题的小考卷和两个模型：A 和 B。图里 A 是蓝色，B 是橙色，绿色留给「真实水平」；讲到分数被抬高的时候（第六、七步），橙色也用来画那个虚高的分数。两个模型的概率和答案是为讲解编的；用到真实 benchmark 的地方，会写明出处。

## 第一步：困惑度，平均在几个选项里犹豫

最早的分数不需要考卷，直接来自训练。预训练那一讲讲过：模型每猜一个 token，正确答案的概率是 $p$，这一题的损失就是 $-\ln p$；取平均是交叉熵，再放回 $e$ 的指数上，就是**困惑度**（perplexity，简写 PPL）。这里换一句话算一遍，看清它到底在说什么。

模型 A 已经读到「北京」，要接着猜「今天」「下」「雨」「了」「。」这 5 个 token。它给正确 token 的概率依次是 $\frac14$、$\frac12$、$\frac45$、$\frac12$、$\frac58$。

先逐个取 $-\ln$：

$$
\begin{aligned}
-\ln \tfrac14 &= 1.386, & -\ln \tfrac12 &= 0.693, \\
-\ln \tfrac45 &= 0.223, & -\ln \tfrac58 &= 0.470
\end{aligned}
$$

第二、第四个位置都是 $\frac12$，所以 $0.693$ 要加两次。五个加起来，再除以 5（和是用没四舍五入的数算的，直接加会差 0.001）：

$$
\begin{aligned}
&\frac{1.386 + 0.693 + 0.223 + 0.693 + 0.470}{5} \\
&= \frac{3.466}{5} = 0.693
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="五个位置各自的负对数概率和它们的平均">
<rect x="78.0" y="36.0" width="54.0" height="140.0" rx="3" style="fill:var(--accent)"/><text x="105.0" y="29.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">1.386</text><text x="105.0" y="197.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">→今天</text><text x="105.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">p</tspan> = 0.25</text><rect x="158.0" y="106.0" width="54.0" height="70.0" rx="3" style="fill:var(--accent)"/><text x="185.0" y="99.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.693</text><text x="185.0" y="197.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">→下</text><text x="185.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">p</tspan> = 0.5</text><rect x="238.0" y="153.5" width="54.0" height="22.5" rx="3" style="fill:var(--accent)"/><text x="265.0" y="146.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.223</text><text x="265.0" y="197.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">→雨</text><text x="265.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">p</tspan> = 0.8</text><rect x="318.0" y="106.0" width="54.0" height="70.0" rx="3" style="fill:var(--accent)"/><text x="345.0" y="99.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.693</text><text x="345.0" y="197.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">→了</text><text x="345.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">p</tspan> = 0.5</text><rect x="398.0" y="128.5" width="54.0" height="47.5" rx="3" style="fill:var(--accent)"/><text x="425.0" y="121.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.470</text><text x="425.0" y="197.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">→。</text><text x="425.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">p</tspan> = 0.625</text><line x1="66.0" y1="106.0" x2="464.0" y2="106.0" style="stroke:var(--fg);stroke-width:1.6;stroke-dasharray:6 4;fill:none"/><text x="60.0" y="103.0" font-size="14" text-anchor="end" style="fill:var(--fg)">平均</text><text x="60.0" y="120.0" font-size="14" text-anchor="end" style="fill:var(--fg)">0.693</text>
</svg>
<figcaption>图 1　模型 A 读「北京今天下雨了。」，5 个位置的 −ln <i>p</i>（概率为示意）。虚线是平均 0.693。</figcaption>
</figure>

最后放回指数上：

$$
\mathrm{PPL} = e^{0.693} = 2
$$

这个 2 的意思是：**模型 A 平均每猜一个 token，相当于在 2 个机会均等的选项里瞎猜**。为什么可以这么说？把 5 个概率乘起来，得到它写出这整串话的概率；再算算抛 5 次硬币、次次都猜中的概率。

<figure class="fig">
<svg viewBox="0 0 480 146" role="img" aria-label="五个概率的乘积等于五次二选一">
<text x="8.0" y="42.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">模型 A</text><rect x="74.0" y="14.0" width="46.0" height="44.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="97.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1/4</text><text x="127.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="134.0" y="14.0" width="46.0" height="44.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="157.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1/2</text><text x="187.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="194.0" y="14.0" width="46.0" height="44.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="217.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4/5</text><text x="247.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="254.0" y="14.0" width="46.0" height="44.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="277.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1/2</text><text x="307.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="314.0" y="14.0" width="46.0" height="44.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="337.0" y="42.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">5/8</text><text x="376.0" y="42.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--accent)">= 1/32</text><text x="8.0" y="116.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--muted)">抛硬币</text><rect x="74.0" y="88.0" width="46.0" height="44.0" rx="6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="97.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1/2</text><text x="127.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="134.0" y="88.0" width="46.0" height="44.0" rx="6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="157.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1/2</text><text x="187.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="194.0" y="88.0" width="46.0" height="44.0" rx="6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="217.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1/2</text><text x="247.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="254.0" y="88.0" width="46.0" height="44.0" rx="6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="277.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1/2</text><text x="307.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="314.0" y="88.0" width="46.0" height="44.0" rx="6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="337.0" y="116.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1/2</text><text x="376.0" y="116.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--muted)">= 1/32</text>
</svg>
<figcaption>图 2　上排是模型 A 在 5 个位置给正确 token 的概率，下排是每次都在 2 个选项里瞎猜。乘起来一样大，所以困惑度是 2。</figcaption>
</figure>

两个数一样大。几个 $-\ln$ 加起来，等于先把概率乘起来，再取一次 $-\ln$；所以只要乘积一样、token 数一样，困惑度就一样。也就是说，这 5 个位置有难有易（$\frac14$ 难，$\frac45$ 易），但合起来的难度，和「每个位置都二选一」分毫不差。

写成一般公式，$N$ 是 token 数，$p_i$ 是第 $i$ 个位置上正确 token 的概率：

$$
\mathrm{PPL} = \exp\!\left(-\frac{1}{N}\sum_{i=1}^{N} \ln p_i\right)
$$

（把 $\ln$ 换成 $\log_2$、把 $e$ 换成 2，结果不变：上面 5 个数的 $-\log_2 p$ 平均正好是 1 bit，$2^1 = 2$。实验页用的是 bit。）

### 只看一个位置：熵和困惑度

上面要知道正确答案才能算。其实不看答案，光看模型给出的概率，也能说出它在这个位置有多拿不准。

看「北京」后面的第一个位置。假设模型 A 认为只有 4 个候选可能：「的」0.5、「今天」0.25、「市」0.125、「是」0.125。每个候选如果真的出现，「意外程度」是 $-\log_2 p$，也就是 1、2、3、3 bit：概率每减半，意外多 1 bit。

它自己预计会有多意外？按各自的概率加权平均。这就是策略梯度和蒸馏那两讲见过的**熵** $H$，只是那里取 $\ln$，这里取 $\log_2$，单位换成了 bit：

$$
\begin{aligned}
H &= 0.5 \times 1 + 0.25 \times 2 \\
&\quad + 0.125 \times 3 + 0.125 \times 3 \\
&= 1.75\ \text{bit}
\end{aligned}
$$

放回 2 的指数上，就是这个位置的困惑度：

$$
2^{H} = 2^{1.75} = 3.36
$$

<figure class="fig">
<svg viewBox="0 0 480 228" role="img" aria-label="四个候选的分布折算成 3.36 个等概率选项">
<rect x="14.0" y="22.0" width="38.0" height="150.0" rx="3" style="fill:var(--accent)"/><text x="33.0" y="15.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.5</text><text x="33.0" y="193.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">的</text><rect x="64.0" y="97.0" width="38.0" height="75.0" rx="3" style="fill:var(--accent)"/><text x="83.0" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.25</text><text x="83.0" y="193.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">今天</text><rect x="114.0" y="134.5" width="38.0" height="37.5" rx="3" style="fill:var(--accent)"/><text x="133.0" y="127.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.125</text><text x="133.0" y="193.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">市</text><rect x="164.0" y="134.5" width="38.0" height="37.5" rx="3" style="fill:var(--accent)"/><text x="183.0" y="127.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.125</text><text x="183.0" y="193.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">是</text><line x1="222.0" y1="110.0" x2="254.0" y2="110.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M262.0 110.0 L252.9 114.1 L252.9 105.9 z" style="fill:var(--muted)"/><rect x="276.0" y="82.8" width="38.0" height="89.2" rx="3" style="fill:var(--accent)"/><rect x="326.0" y="82.8" width="38.0" height="89.2" rx="3" style="fill:var(--accent)"/><rect x="376.0" y="82.8" width="38.0" height="89.2" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="82.8" width="13.8" height="89.2" rx="3" style="fill:var(--accent);fill-opacity:0.5"/><text x="276.0" y="73.8" font-size="14" text-anchor="start" style="fill:var(--accent)">每根 0.297</text><line x1="6.0" y1="172.0" x2="216.0" y2="172.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="268.0" y1="172.0" x2="470.0" y2="172.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="110.0" y="218.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">熵 1.75 bit</text><text x="368.0" y="218.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3.36 个等概率选项</text>
</svg>
<figcaption>图 3　左：读完「北京」，模型 A 给 4 个候选的概率。右：同样拿不准的程度，相当于在 3.36 个机会均等的选项里猜（最后一根只有 0.36 根宽）。</figcaption>
</figure>

候选有 4 个，但「的」占了一半，所以它没有「4 个选项里瞎猜」那么糊涂，只相当于 3.36 个。如果 4 个候选都是 0.25，熵是 2 bit，困惑度就是 4；如果某一个是 1，熵是 0，困惑度是 1。实验 00 可以拖动分布的集中程度看这个数怎么变，实验 01 在一段真实文字上比较四个小模型。

### 困惑度不够用的两个地方

训练时大家盯着困惑度，因为它就是损失换了个写法，连续、好算，改一点点就看得出来。但只靠它不行：

1. **它和分词器绑在一起**。困惑度是「每个 token」的平均，token 切法不同，就不能直接比。下面的「停一下」有个数字例子。
2. **它离「会做事」隔着好几层**。下一个 token 猜得准，不等于应用题能算对、代码能跑通。

<details class="pause"><summary>停一下：另一个模型把同样这句话切成 3 个 token，写出整串话的概率也是 1/32。它的困惑度是多少？它比模型 A 差吗？</summary>

三个概率乘起来是 $\frac{1}{32}$，要找一个数 $x$，让 $\left(\frac1x\right)^3 = \frac{1}{32}$，也就是 $x^3 = 32$，$x = 32^{1/3} \approx 3.17$。

它的困惑度是 3.17，看着比 2 差了不少。可两个模型写出这整串话的概率完全一样，谁也不比谁强，差别只在一个除以 5、一个除以 3。所以两个用不同分词器的模型，不能拿困惑度直接比。

</details>

想知道模型会不会做事，得让它做事，然后批改。这就是 benchmark。

## 第二步：benchmark 是一套题，加一条判分规则

benchmark（基准测试）就是固定的一套题，加一条机器能执行的判分规则。下面是我们的小考卷：

| 题 | 题目 | 参考答案 |
| --- | --- | --- |
| 1 | 12 × 15 = ? | `180` |
| 2 | 一个标准大气压下，水的沸点是多少 °C？ | `100` |
| 3 | 圆周率保留两位小数 | `3.14` |
| 4 | Python 里把字符串转成整数的内置函数名 | `int` |
| 5 | 地球绕太阳一周大约多少天？ | `365` |
| 6 | HTTP 状态码 404 的英文含义 | `Not Found` |
| 7 | 1 MB 等于多少字节（按 1024 进位）？ | `1048576` |
| 8 | 光在真空中的速度约为多少 km/s？ | `300000` |
| 9 | 把字符串 "10"、"9"、"2" 按字典序升序排列 | `"10", "2", "9"` |
| 10 | 英文单词 evaluation 有几个字母？ | `10` |

两个模型各交一份答案。A 说话短，B 喜欢说整句：

| 题 | 模型 A 的回答 | 模型 B 的回答 |
| --- | --- | --- |
| 1 | `180` | `12 乘以 15 等于 170。` |
| 2 | `100 °C` | `100` |
| 3 | `3.14` | `约等于 3.1416` |
| 4 | `int()` | `用 int 函数，例如 int("42")。` |
| 5 | `365.25` | `大约 365 天` |
| 6 | `Not Found` | `not found（未找到）` |
| 7 | `1024000` | `1 MB = 1000000 B` |
| 8 | `3×10^5` | `约 300000 km/s，更精确是 299792 km/s。` |
| 9 | `"2", "9", "10"` | `排好是 "2", "9", "10"` |
| 10 | `11` | `evaluation 有 10 个字母。` |

怎么批改？先试最省事的规则，**严格匹配**：回答和参考答案一字不差才算对。结果是 A 对 3 道，B 只对 1 道。可是第 2 题 A 答「100 °C」、第 5 题 B 答「大约 365 天」，明明都对，只是多写了几个字。

换一条宽松的，**包含就对**：去掉空格和标点、不分大小写，回答里出现了参考答案就算对。这回 A 对 6 道，B 对 7 道，**赢家换人了**。

最后请一个人逐题看：A 对 7 道，B 对 6 道，赢家又换回来了。（两个都错的是第 7、9 题：1 MB 是 $1024 \times 1024 = 1048576$ 字节；字典序从第一个字符比起，「1」在「2」前面，所以 "10" 排在 "2" 前面。）

<figure class="fig">
<svg viewBox="0 0 480 270" role="img" aria-label="同样的答案，三种判法判出三组对错">
<text x="108.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="144.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="180.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="216.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="252.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="288.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="324.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><text x="360.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="396.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">9</text><text x="432.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="4.0" y="65.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">严格匹配</text><circle cx="108" cy="44" r="13" style="fill:var(--accent)"/><text x="108.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="144" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="144.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="180" cy="44" r="13" style="fill:var(--accent)"/><text x="180.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="216" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="216.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="252" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="252.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="288" cy="44" r="13" style="fill:var(--accent)"/><text x="288.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="324.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="360" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="360.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="396" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="396.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="432" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="432.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="108" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="108.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="144" cy="80" r="13" style="fill:var(--warn)"/><text x="144.0" y="85.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="180.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="216" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="216.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="252" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="252.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="288" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="288.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="324" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="324.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="360" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="360.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="396" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="396.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="432" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="432.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><text x="470.0" y="49.5" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">3</text><text x="470.0" y="85.5" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--warn)">1</text><text x="86.0" y="49.5" font-size="15" text-anchor="end" style="fill:var(--accent)">A</text><text x="86.0" y="85.5" font-size="15" text-anchor="end" style="fill:var(--warn)">B</text><text x="4.0" y="153.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">包含就对</text><circle cx="108" cy="132" r="13" style="fill:var(--accent)"/><text x="108.0" y="137.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="144" cy="132" r="13" style="fill:var(--accent)"/><text x="144.0" y="137.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="132" r="13" style="fill:var(--accent)"/><text x="180.0" y="137.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="216" cy="132" r="13" style="fill:var(--accent)"/><text x="216.0" y="137.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="132" r="13" style="fill:var(--accent)"/><text x="252.0" y="137.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="132" r="13" style="fill:var(--accent)"/><text x="288.0" y="137.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="132" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="324.0" y="137.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="360" cy="132" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="360.0" y="137.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><rect x="343.0" y="115.0" width="34.0" height="34.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="396" cy="132" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="396.0" y="137.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="432" cy="132" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="432.0" y="137.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="108" cy="168" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="108.0" y="173.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="144" cy="168" r="13" style="fill:var(--warn)"/><text x="144.0" y="173.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="168" r="13" style="fill:var(--warn)"/><text x="180.0" y="173.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><rect x="163.0" y="151.0" width="34.0" height="34.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="216" cy="168" r="13" style="fill:var(--warn)"/><text x="216.0" y="173.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="168" r="13" style="fill:var(--warn)"/><text x="252.0" y="173.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="168" r="13" style="fill:var(--warn)"/><text x="288.0" y="173.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="168" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="324.0" y="173.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="360" cy="168" r="13" style="fill:var(--warn)"/><text x="360.0" y="173.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="396" cy="168" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="396.0" y="173.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="432" cy="168" r="13" style="fill:var(--warn)"/><text x="432.0" y="173.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><text x="470.0" y="137.5" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">6</text><text x="470.0" y="173.5" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--warn)">7</text><text x="86.0" y="137.5" font-size="15" text-anchor="end" style="fill:var(--accent)">A</text><text x="86.0" y="173.5" font-size="15" text-anchor="end" style="fill:var(--warn)">B</text><text x="4.0" y="241.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">人逐题看</text><circle cx="108" cy="220" r="13" style="fill:var(--accent)"/><text x="108.0" y="225.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="144" cy="220" r="13" style="fill:var(--accent)"/><text x="144.0" y="225.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="220" r="13" style="fill:var(--accent)"/><text x="180.0" y="225.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="216" cy="220" r="13" style="fill:var(--accent)"/><text x="216.0" y="225.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="220" r="13" style="fill:var(--accent)"/><text x="252.0" y="225.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="220" r="13" style="fill:var(--accent)"/><text x="288.0" y="225.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="220" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="324.0" y="225.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="360" cy="220" r="13" style="fill:var(--accent)"/><text x="360.0" y="225.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="396" cy="220" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="396.0" y="225.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="432" cy="220" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="432.0" y="225.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="108" cy="256" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="108.0" y="261.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="144" cy="256" r="13" style="fill:var(--warn)"/><text x="144.0" y="261.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="256" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="180.0" y="261.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="216" cy="256" r="13" style="fill:var(--warn)"/><text x="216.0" y="261.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="256" r="13" style="fill:var(--warn)"/><text x="252.0" y="261.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="256" r="13" style="fill:var(--warn)"/><text x="288.0" y="261.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="256" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="324.0" y="261.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="360" cy="256" r="13" style="fill:var(--warn)"/><text x="360.0" y="261.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="396" cy="256" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="396.0" y="261.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="432" cy="256" r="13" style="fill:var(--warn)"/><text x="432.0" y="261.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><text x="470.0" y="225.5" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">7</text><text x="470.0" y="261.5" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--warn)">6</text><text x="86.0" y="225.5" font-size="15" text-anchor="end" style="fill:var(--accent)">A</text><text x="86.0" y="261.5" font-size="15" text-anchor="end" style="fill:var(--warn)">B</text>
</svg>
<figcaption>图 4　同样 20 个答案，三种判法。蓝色是 A，橙色是 B，实心是判对，最右是总分。虚线框是「包含就对」判错了的两格。</figcaption>
</figure>

「包含就对」错在两格。第 8 题 A 写的是 `3×10^5`，和 300000 相等，但字面上找不到「300000」，被冤枉了。第 3 题要求保留两位小数，B 答 3.1416，没按要求做，可「3.1416」里正好包含「3.14」，被放过了。一格冤枉 A，一格放过 B，7 比 6 就变成了 6 比 7。

模型一个字都没改，结论反了两次。所以**判分规则是 benchmark 的一部分**：报一个分数时，用的什么规则必须一起说清楚。实验 05 可以自己勾选规则，看哪些格子会误判。

真实的 benchmark 为了让机器判得准，通常把题目做成好批改的样子。常见四种：

- **选择题，比字母**。MMLU：57 个学科、约 14 000 道测试题，四选一。GPQA Diamond：198 道研究生水平的物理、化学、生物题，也是四选一。
- **算到最后，比一个数**。GSM8K：小学应用题，测试集 1319 道，只核对最后的数字。
- **写代码，跑测试**。HumanEval：164 道手写的 Python 函数题，平均每题 7.7 个单元测试，全过才算对。
- **真的去修一个仓库**。SWE-bench：从 12 个 Python 开源项目里收来 2294 个真实的 GitHub issue，让模型改代码，再跑项目自己的测试。

下面几步都以「人逐题看」的结果为准：A 得 70%，B 得 60%。问题来了：这两个数，能信到什么程度？

## 第三步：一个分数的误差有多大

换 10 道同样难度的题，A 还会正好对 7 道吗？不一定，可能 6 道，也可能 9 道。考卷上这 10 道，只是从「所有这类题」里抽出来的一小把。

先把两个东西分开：

- $p$：A 的**真实正确率**。假如能把这类题无穷无尽地出下去，A 做对的比例。它是 A 的真本事，但谁也看不到。
- 得分率：这张卷子上考出来的 $7/10 = 0.7$。它是对 $p$ 的一次估计，换一张卷子就会变。

我们要算的是：得分率通常会偏离 $p$ 多远。分四小步，先假设 $p$ 就是 0.7。

**(1) 一道题的波动。** 一道题的得分只有两种：对，1 分；错，0 分。平均是 $p = 0.7$ 分。用随机数、平均与方差那一讲的**方差**来量波动，也就是「离平均的距离，平方，再平均」：

<figure class="fig">
<svg viewBox="0 0 480 164" role="img" aria-label="一道题的得分离平均有多远">
<line x1="50.0" y1="96.0" x2="430.0" y2="96.0" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="70.0" cy="96.0" r="8" style="fill:var(--accent)"/><circle cx="410.0" cy="96.0" r="14" style="fill:var(--accent)"/><line x1="308.0" y1="56.0" x2="308.0" y2="112.0" style="stroke:var(--fg);stroke-width:2.5;fill:none"/><text x="70.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">错：0 分</text><text x="410.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">对：1 分</text><text x="308.0" y="134.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">平均 0.7</text><text x="70.0" y="152.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">出现 30%</text><text x="410.0" y="152.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">出现 70%</text><line x1="305.0" y1="66.0" x2="80.0" y2="66.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M72.0 66.0 L81.1 61.9 L81.1 70.1 z" style="fill:var(--muted)"/><line x1="311.0" y1="66.0" x2="400.0" y2="66.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M408.0 66.0 L398.9 70.1 L398.9 61.9 z" style="fill:var(--muted)"/><text x="189.0" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">离平均 0.7，平方 0.49</text><text x="365.8" y="36.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">离平均 0.3，</text><text x="365.8" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">平方 0.09</text>
</svg>
<figcaption>图 5　一道题的得分只有 0 和 1 两种。箭头是每种结果离平均 0.7 的距离。</figcaption>
</figure>

做对（机会 0.7）时离平均 0.3，做错（机会 0.3）时离平均 0.7：

$$
\begin{aligned}
&0.7 \times 0.3^2 + 0.3 \times 0.7^2 \\
&= 0.063 + 0.147 = 0.21
\end{aligned}
$$

一般地，把 0.7 写成 $p$，0.3 写成 $1-p$，两项里都有 $p(1-p)$，提出来：

$$
\begin{aligned}
&p\,(1-p)^2 + (1-p)\,p^2 \\
&= p(1-p)\,\bigl[(1-p) + p\bigr] \\
&= p(1-p)
\end{aligned}
$$

中括号里正好是 1。代入 $p = 0.7$：$0.7 \times 0.3 = 0.21$，和上面一样。

**(2) 10 道题加起来的波动。** 各题互不影响时，总分的方差就是每题的方差相加：$10 \times 0.21 = 2.10$。为什么能直接加，随机数、平均与方差那一讲的第四步推过：两题的偏差记作 $a$ 和 $b$，合起来的平方是 $(a+b)^2 = a^2 + 2ab + b^2$；两题互不影响，$ab$ 平均下来是 0，只剩 $a^2 + b^2$。

**(3) 总分除以 10，变成得分率。** 每个偏差都缩小到十分之一，偏差的平方就缩小到百分之一：

$$
\frac{10 \times 0.21}{10^2} = \frac{0.21}{10} = 0.021
$$

**(4) 开平方，回到「分」。** 方差是平方过的，开方才能和分数比：

$$
\sqrt{0.021} = 0.145
$$

这个数叫**标准误**（standard error，SE）：换一张同样的卷子，得分率通常会晃这么多，也就是 14.5 分（百分制）。写成一般公式：

$$
\mathrm{SE} = \sqrt{\frac{p(1-p)}{n}}
$$

真实的 $p$ 不知道，就拿考出来的得分率代替。

到底晃成什么样，可以直接算。10 道里恰好对 $k$ 道的机会，用推理模型那一讲的二项分布公式。比如恰好对 7 道：先选哪 7 道对，有 120 种选法，每种的概率是 $0.7^7 \times 0.3^3$：

$$
120 \times 0.0824 \times 0.027 \approx 0.267
$$

0 到 10 每种都算一遍，画出来：

<figure class="fig">
<svg viewBox="0 0 480 270" role="img" aria-label="真实正确率 70% 的模型做 10 道题的得分分布">
<rect x="19.0" y="178.0" width="30.0" height="0.5" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="34.0" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="60.5" y="177.9" width="30.0" height="0.5" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="75.5" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="102.0" y="177.3" width="30.0" height="0.7" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="117.0" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="143.5" y="173.4" width="30.0" height="4.6" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="158.5" y="167.4" font-size="14" text-anchor="middle" style="fill:var(--muted)">1%</text><text x="158.5" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="185.0" y="159.4" width="30.0" height="18.6" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="200.0" y="153.4" font-size="14" text-anchor="middle" style="fill:var(--muted)">4%</text><text x="200.0" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="226.5" y="125.9" width="30.0" height="52.1" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="241.5" y="119.9" font-size="14" text-anchor="middle" style="fill:var(--muted)">10%</text><text x="241.5" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><rect x="268.0" y="76.7" width="30.0" height="101.3" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="283.0" y="70.7" font-size="14" text-anchor="middle" style="fill:var(--muted)">20%</text><text x="283.0" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><rect x="309.5" y="43.0" width="30.0" height="135.0" rx="3" style="fill:var(--accent)"/><text x="324.5" y="37.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">27%</text><text x="324.5" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">7</text><rect x="351.0" y="59.9" width="30.0" height="118.1" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="366.0" y="53.9" font-size="14" text-anchor="middle" style="fill:var(--muted)">23%</text><text x="366.0" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">8</text><rect x="392.5" y="116.8" width="30.0" height="61.2" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="407.5" y="110.8" font-size="14" text-anchor="middle" style="fill:var(--muted)">12%</text><text x="407.5" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">9</text><rect x="434.0" y="163.7" width="30.0" height="14.3" rx="3" style="fill:var(--accent);fill-opacity:0.45"/><text x="449.0" y="157.7" font-size="14" text-anchor="middle" style="fill:var(--muted)">3%</text><text x="449.0" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">10</text><line x1="12.0" y1="178.0" x2="470.0" y2="178.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="240.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10 道题里做对几道</text><line x1="204.2" y1="236.0" x2="444.8" y2="236.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><line x1="204.2" y1="229.0" x2="204.2" y2="243.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><line x1="444.8" y1="229.0" x2="444.8" y2="243.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="324.5" cy="236.0" r="6" style="fill:var(--accent)"/><text x="324.5" y="262.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">7 ± 2 倍标准误</text>
</svg>
<figcaption>图 6　一个真实正确率就是 70% 的模型，每次换 10 道同类题，各种得分出现的机会。正好 7 道只有 27%。</figcaption>
</figure>

大多数时候，得分落在平均值上下 2 倍标准误以内，也就是图下面那根蓝线的范围。这里 5 到 9 道的机会加起来是 92%。题数一多，这些柱子会排成随机数、平均与方差那一讲的钟形曲线（正态分布），落在 2 倍标准误以内的机会就稳定在 95% 左右，所以大家习惯用「± 2 倍标准误」当误差范围。

A 的这个 70%，诚实的写法是 $70 \pm 29$ 分：真实正确率在 41% 到 99% 之间都说得过去。这张小考卷几乎什么都没说。

想让误差变小，只能加题。$n$ 在根号里，**误差减半，题数要变成 4 倍**：

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="标准误随题数增加而缩小">
<line x1="52.0" y1="190.0" x2="462.0" y2="190.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="195.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><line x1="52.0" y1="135.6" x2="462.0" y2="135.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="140.6" font-size="14" text-anchor="end" style="fill:var(--muted)">5</text><line x1="52.0" y1="81.2" x2="462.0" y2="81.2" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="86.2" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><line x1="52.0" y1="26.9" x2="462.0" y2="26.9" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="31.9" font-size="14" text-anchor="end" style="fill:var(--muted)">15</text><polyline points="52.0,32.4 55.4,37.3 58.8,42.1 62.2,46.7 65.7,51.2 69.1,55.5 72.5,59.7 75.9,63.7 79.3,67.7 82.8,71.5 86.2,75.2 89.6,78.8 93.0,82.2 96.4,85.6 99.8,88.8 103.3,92.0 106.7,95.0 110.1,98.0 113.5,100.9 116.9,103.6 120.3,106.3 123.8,108.9 127.2,111.5 130.6,113.9 134.0,116.3 137.4,118.6 140.8,120.8 144.2,123.0 147.7,125.1 151.1,127.1 154.5,129.0 157.9,130.9 161.3,132.8 164.8,134.6 168.2,136.3 171.6,138.0 175.0,139.6 178.4,141.2 181.8,142.7 185.2,144.2 188.7,145.6 192.1,147.0 195.5,148.3 198.9,149.6 202.3,150.9 205.7,152.1 209.2,153.3 212.6,154.4 216.0,155.5 219.4,156.6 222.8,157.6 226.2,158.6 229.7,159.6 233.1,160.6 236.5,161.5 239.9,162.4 243.3,163.2 246.8,164.1 250.2,164.9 253.6,165.7 257.0,166.4 260.4,167.2 263.8,167.9 267.2,168.6 270.7,169.2 274.1,169.9 277.5,170.5 280.9,171.1 284.3,171.7 287.8,172.3 291.2,172.8 294.6,173.4 298.0,173.9 301.4,174.4 304.8,174.9 308.2,175.3 311.7,175.8 315.1,176.2 318.5,176.7 321.9,177.1 325.3,177.5 328.8,177.9 332.2,178.2 335.6,178.6 339.0,179.0 342.4,179.3 345.8,179.6 349.2,180.0 352.7,180.3 356.1,180.6 359.5,180.9 362.9,181.2 366.3,181.4 369.7,181.7 373.2,182.0 376.6,182.2 380.0,182.5 383.4,182.7 386.8,182.9 390.2,183.1 393.7,183.4 397.1,183.6 400.5,183.8 403.9,184.0 407.3,184.1 410.8,184.3 414.2,184.5 417.6,184.7 421.0,184.8 424.4,185.0 427.8,185.2 431.3,185.3 434.7,185.5 438.1,185.6 441.5,185.7 444.9,185.9 448.3,186.0 451.7,186.1 455.2,186.2 458.6,186.4 462.0,186.5" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="52.0" cy="32.4" r="5.5" style="fill:var(--accent)"/><text x="76.0" y="50.4" font-size="14" text-anchor="start" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;paint-order:stroke">小考卷 10 题：14.5</text><circle cx="213.1" cy="154.6" r="5.5" style="fill:var(--accent)"/><text x="217.1" y="128.6" font-size="14" text-anchor="start" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;paint-order:stroke">GPQA Diamond 198 题：3.3</text><circle cx="315.4" cy="176.3" r="5.5" style="fill:var(--accent)"/><text x="313.4" y="162.3" font-size="14" text-anchor="start" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;paint-order:stroke">GSM8K 1319 题：1.3</text><circle cx="442.9" cy="185.8" r="5.5" style="fill:var(--accent)"/><text x="446.9" y="175.8" font-size="14" text-anchor="middle" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;paint-order:stroke">0.4</text><text x="52.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="176.2" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">100</text><text x="300.5" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1 000</text><text x="424.7" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10 000</text><text x="257.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">题数</text>
</svg>
<figcaption>图 7　正确率 70% 时，标准误（纵轴，单位是分）随题数怎么缩。横轴每一大格题数乘 10。最右边的点是 MMLU 的约 14 000 题。</figcaption>
</figure>

100 道题，标准误 4.6 分；GPQA Diamond 的 198 道，3.3 分；MMLU 约 14 000 道，0.4 分。题越有意义、越像真实工作，出题和批改就越贵，题数往往越少。Terminal-Bench 4.1（让 Agent 在命令行里完成真实任务，2026 年 11 月发布）只有 66 个任务，1 个任务就值 1.5 分。Claude Opus 5.6 的发布页列了五个模型在它上面的成绩：73.0%、67.9%、67.3%、65.2%、60.0%。把这 66 个任务看成从同类任务里抽的一把，正确率 67% 左右时标准误约 5.8 分（这是按上面公式推算的），中间三个模型谁高谁低，光看总分是分不出来的。（官网画的误差条比这窄得多，第五步会解释差在哪。）

<details class="pause"><summary>停一下：想把 70% 这个分数的标准误压到 1 分，要多少道题？</summary>

要 $\sqrt{\dfrac{0.21}{n}} = 0.01$。两边平方：$\dfrac{0.21}{n} = 0.0001$。所以 $n = \dfrac{0.21}{0.0001} = 2100$ 道。

标准误 1 分，意思是 95% 的范围还有上下 2 分。所以榜单上两个模型差 1 分，而题数只有几百时，不用当真。

</details>

## 第四步：A 比 B 多对一道，能说明 A 更强吗

A 对 7 道，B 对 6 道，差 10 分。这个差是真的，还是运气？

### 只看两个总分

两个分数各有各的误差，相减时误差也会叠加。和上一步的 (2) 一样，方差相加：

$$
\begin{aligned}
&\frac{0.7 \times 0.3}{10} + \frac{0.6 \times 0.4}{10} \\
&= 0.021 + 0.024 = 0.045
\end{aligned}
$$

开平方，差值的标准误是 $0.212$，也就是 21.2 分。差距只有 10 分，还不到一个标准误（$10 / 21.2 = 0.47$ 个）。通常要差到 2 个标准误，才敢说「不像是运气」。

### 逐题比较，误差更小

上面的算法浪费了一个信息：两个模型做的是**同一套题**。第 1 题对第 1 题，第 2 题对第 2 题，逐题相减：

<figure class="fig">
<svg viewBox="0 0 480 146" role="img" aria-label="A 和 B 逐题比较">
<text x="108.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="144.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="180.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="216.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="252.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="288.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="324.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><text x="360.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="396.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">9</text><text x="432.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="86.0" y="50.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">A</text><circle cx="108" cy="44" r="13" style="fill:var(--accent)"/><text x="108.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="144" cy="44" r="13" style="fill:var(--accent)"/><text x="144.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="44" r="13" style="fill:var(--accent)"/><text x="180.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="216" cy="44" r="13" style="fill:var(--accent)"/><text x="216.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="44" r="13" style="fill:var(--accent)"/><text x="252.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="44" r="13" style="fill:var(--accent)"/><text x="288.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="324.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="360" cy="44" r="13" style="fill:var(--accent)"/><text x="360.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="396" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="396.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="432" cy="44" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="432.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><text x="86.0" y="86.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">B</text><circle cx="108" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="108.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="144" cy="80" r="13" style="fill:var(--warn)"/><text x="144.0" y="85.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="180.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="216" cy="80" r="13" style="fill:var(--warn)"/><text x="216.0" y="85.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="80" r="13" style="fill:var(--warn)"/><text x="252.0" y="85.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="80" r="13" style="fill:var(--warn)"/><text x="288.0" y="85.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="324.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="360" cy="80" r="13" style="fill:var(--warn)"/><text x="360.0" y="85.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="396" cy="80" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="396.0" y="85.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="432" cy="80" r="13" style="fill:var(--warn)"/><text x="432.0" y="85.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><text x="86.0" y="126.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">差</text><rect x="92.0" y="104.0" width="32.0" height="30.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="108.0" y="125.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">+1</text><text x="144.0" y="125.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="164.0" y="104.0" width="32.0" height="30.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="180.0" y="125.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">+1</text><text x="216.0" y="125.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="252.0" y="125.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="288.0" y="125.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="324.0" y="125.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="360.0" y="125.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="396.0" y="125.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="416.0" y="104.0" width="32.0" height="30.0" rx="6" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="432.0" y="125.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">−1</text>
</svg>
<figcaption>图 8　两个模型做同一套题，逐题相减。10 道题里只有 3 道结果不同：第 1、3 题 A 赢，第 10 题 B 赢。</figcaption>
</figure>

容易的题两个都对，难的题两个都错，相减都是 0。题目难易带来的波动，在相减时抵消掉了，只剩结果不同的 3 道题在说话。

10 个差值的平均是 $(1 + 1 - 1)/10 = 0.1$。方差照旧：离平均 0.1 的距离，平方，再平均。两个 $+1$ 各离 0.9，一个 $-1$ 离 1.1，七个 $0$ 各离 0.1：

$$
\begin{aligned}
&\frac{2 \times 0.9^2 + 1.1^2 + 7 \times 0.1^2}{10} \\
&= \frac{1.62 + 1.21 + 0.07}{10} = 0.29
\end{aligned}
$$

标准误是 $\sqrt{0.29/10} = 0.170$，也就是 17.0 分，比只看总分的 21.2 分小。但 $10/17.0 = 0.59$，还是远远不够。

换个更直白的算法。如果 A 和 B 其实一样强，结果不同的那 3 道题，每道归谁就像抛硬币。3 次里 A 至少赢 2 次的机会是多少？3 次抛硬币共 8 种结果，A 赢 2 次有 3 种，赢 3 次有 1 种：

$$
\frac{3 + 1}{8} = 50\%
$$

两个一模一样的模型，也有一半的机会考出「A 至少领先一道」。所以这张卷子**不能**说明 A 更强。

### 要多少道题才够

假设题加多了，比例不变：A 仍高 10 分，仍有三成的题结果不同。要让差距等于 2 个标准误：

$$
0.1 = 2 \times \sqrt{\frac{0.29}{n}}
$$

两边平方：$0.01 = \dfrac{4 \times 0.29}{n}$，所以 $n = \dfrac{4 \times 0.29}{0.01} = 116$ 道。

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="分差的误差条随题数变短">
<line x1="142.2" y1="10.0" x2="142.2" y2="172.0" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="142.2" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−20</text><line x1="234.7" y1="10.0" x2="234.7" y2="172.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="234.7" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><line x1="327.2" y1="10.0" x2="327.2" y2="172.0" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="327.2" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">+20</text><line x1="419.7" y1="10.0" x2="419.7" y2="172.0" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="419.7" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">+40</text><text x="84.0" y="35.5" font-size="15" text-anchor="end" style="fill:var(--fg)">10 题</text><line x1="123.5" y1="30.0" x2="438.5" y2="30.0" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><circle cx="281.0" cy="30.0" r="6" style="fill:var(--accent)"/><line x1="123.5" y1="22.0" x2="123.5" y2="38.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><line x1="438.5" y1="22.0" x2="438.5" y2="38.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><text x="84.0" y="75.5" font-size="15" text-anchor="end" style="fill:var(--fg)">40 题</text><line x1="202.2" y1="70.0" x2="359.8" y2="70.0" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><circle cx="281.0" cy="70.0" r="6" style="fill:var(--accent)"/><line x1="202.2" y1="62.0" x2="202.2" y2="78.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><line x1="359.8" y1="62.0" x2="359.8" y2="78.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><text x="84.0" y="115.5" font-size="15" text-anchor="end" style="fill:var(--fg)">116 题</text><line x1="234.7" y1="110.0" x2="327.2" y2="110.0" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><circle cx="281.0" cy="110.0" r="6" style="fill:var(--accent)"/><line x1="234.7" y1="102.0" x2="234.7" y2="118.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><line x1="327.2" y1="102.0" x2="327.2" y2="118.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><text x="84.0" y="155.5" font-size="15" text-anchor="end" style="fill:var(--fg)">400 题</text><line x1="256.1" y1="150.0" x2="305.9" y2="150.0" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><circle cx="281.0" cy="150.0" r="6" style="fill:var(--accent)"/><line x1="256.1" y1="142.0" x2="256.1" y2="158.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><line x1="305.9" y1="142.0" x2="305.9" y2="158.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><text x="281.0" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">A 比 B 高几分</text>
</svg>
<figcaption>图 9　同样是「A 高 10 分、三成的题结果不同」，题数不同时的误差条（±2 倍标准误，逐题比较）。看它的左端什么时候离开 0。</figcaption>
</figure>

差 10 分，要 116 道题才刚好分得出。如果两个模型只差 1 分呢？分母里的 0.01 是差距 0.1 的平方；差距变成 0.01，平方就是 0.0001，小了 100 倍，题数就要多约 100 倍：大约 12 000 道。实验 06 可以拖着题数和分差自己试。

## 第五步：同一道题多跑几次

前面默认每道题只答一次。但模型写答案时是按概率抽样的，同一道题问两次，可能一次对一次错。

### pass@k：允许交 k 份

第 10 题，A 答「11」，错了。让它把这道题再答 10 次，对了 3 次。那么它「会」还是「不会」？

代码题的评测常用 **pass@<i>k</i>** 来回答：允许交 $k$ 份答案，至少一份通过就算过。对写代码这很合理，反正可以跑测试，挑出能过的那份。

$k = 1$ 很简单，就是 $3/10 = 0.3$。$k = 2$ 怎么估？

先看一个想当然的算法：单次通过率 0.3，两次都不过是 $0.7 \times 0.7 = 0.49$，所以至少过一次是 $1 - 0.49 = 0.51$。后面会看到，它系统地偏低。

更好的办法是直接用手里这 10 份答案：从 10 份里随手挑 2 份交上去，两份全错的机会有多大？把所有挑法画出来：

<figure class="fig">
<svg viewBox="0 0 480 282" role="img" aria-label="10 次采样两两配对的 45 种挑法">
<text x="144.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">✓</text><text x="122.0" y="51.5" font-size="15" text-anchor="end" style="fill:var(--accent)">✓</text><rect x="157.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="181.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="205.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="229.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="253.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="277.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="301.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="325.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="349.5" y="35.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><text x="168.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">✓</text><text x="122.0" y="75.5" font-size="15" text-anchor="end" style="fill:var(--accent)">✓</text><rect x="181.5" y="59.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="205.5" y="59.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="229.5" y="59.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="253.5" y="59.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="277.5" y="59.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="301.5" y="59.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="325.5" y="59.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="349.5" y="59.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><text x="192.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">✓</text><text x="122.0" y="99.5" font-size="15" text-anchor="end" style="fill:var(--accent)">✓</text><rect x="205.5" y="83.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="229.5" y="83.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="253.5" y="83.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="277.5" y="83.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="301.5" y="83.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="325.5" y="83.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><rect x="349.5" y="83.5" width="21.0" height="21.0" rx="3" style="fill:var(--accent)"/><text x="216.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">✗</text><text x="122.0" y="123.5" font-size="15" text-anchor="end" style="fill:var(--muted)">✗</text><rect x="230.5" y="108.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="254.5" y="108.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="278.5" y="108.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="302.5" y="108.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="326.5" y="108.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="350.5" y="108.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="240.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">✗</text><text x="122.0" y="147.5" font-size="15" text-anchor="end" style="fill:var(--muted)">✗</text><rect x="254.5" y="132.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="278.5" y="132.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="302.5" y="132.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="326.5" y="132.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="350.5" y="132.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="264.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">✗</text><text x="122.0" y="171.5" font-size="15" text-anchor="end" style="fill:var(--muted)">✗</text><rect x="278.5" y="156.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="302.5" y="156.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="326.5" y="156.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="350.5" y="156.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="288.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">✗</text><text x="122.0" y="195.5" font-size="15" text-anchor="end" style="fill:var(--muted)">✗</text><rect x="302.5" y="180.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="326.5" y="180.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="350.5" y="180.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="312.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">✗</text><text x="122.0" y="219.5" font-size="15" text-anchor="end" style="fill:var(--muted)">✗</text><rect x="326.5" y="204.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="350.5" y="204.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="336.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">✗</text><text x="122.0" y="243.5" font-size="15" text-anchor="end" style="fill:var(--muted)">✗</text><rect x="350.5" y="228.5" width="19.0" height="19.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="360.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">✗</text><text x="122.0" y="267.5" font-size="15" text-anchor="end" style="fill:var(--muted)">✗</text><rect x="140.0" y="208.0" width="18.0" height="18.0" rx="3" style="fill:var(--accent)"/><text x="166.0" y="222.5" font-size="15" text-anchor="start" style="fill:var(--accent)">24 对：至少一次对</text><rect x="141.0" y="239.0" width="16.0" height="16.0" rx="3" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="166.0" y="252.5" font-size="15" text-anchor="start" style="fill:var(--muted)">21 对：两次都错</text>
</svg>
<figcaption>图 10　横竖各是那 10 次采样（3 次对、7 次错），每个格子是挑其中两次。45 格里有 21 格两次都错。</figcaption>
</figure>

10 份里挑 2 份，有 $\frac{10 \times 9}{2} = 45$ 种挑法；两份都落在错的 7 份里，有 $\frac{7 \times 6}{2} = 21$ 种。所以：

$$
\text{pass@}2 = 1 - \frac{21}{45} = 0.533
$$

$k$ 更大时一样数。从 $n$ 个里挑 $k$ 个的挑法数记作 $\binom{n}{k}$，$c$ 是 $n$ 份里通过的份数：

$$
\text{pass@}k = 1 - \frac{\binom{n-c}{k}}{\binom{n}{k}}
$$

代入 $n = 10$、$c = 3$、$k = 5$：$\binom{7}{5} = 21$，$\binom{10}{5} = 252$，$1 - 21/252 = 0.917$。整套题的 pass@<i>k</i>，就是把每道题的这个数取平均。

这个公式出自 HumanEval 的论文，好处是**不偏**：换很多批 10 份答案重复估计，平均起来正好等于真实的 pass@<i>k</i>。道理是，10 份里任意挑出的 $k$ 份，都等于重新让模型答了 $k$ 次；每一种挑法全错的概率都恰好是真实值，所有挑法取平均，还是真实值。

<details class="pause"><summary>停一下：拿一个能算清楚的小例子验一验。某道题真实的单次通过率是 0.5，每次采 2 份，估计 pass@2。两种算法平均下来各是多少？</summary>

真实的 pass@2 是 $1 - 0.5 \times 0.5 = 0.75$。

采 2 份，通过数 $c$ 有三种可能：0 份（机会 $\frac14$）、1 份（机会 $\frac12$）、2 份（机会 $\frac14$）。

**想当然的算法** $1 - (1 - c/2)^2$，三种情况给出 $0$、$0.75$、$1$。平均是 $\frac14 \times 0 + \frac12 \times 0.75 + \frac14 \times 1 = 0.625$，比 0.75 低。

**数挑法的算法**：2 份里挑 2 份只有 1 种挑法，就是全交。有一份通过就算过，三种情况给出 $0$、$1$、$1$。平均是 $\frac12 + \frac14 = 0.75$，正好。

</details>

注意 pass@1 是 0.3，pass@5 就到了 0.917。**$k$ 变大分数就会涨，那是因为准许多试几次，不是模型变强**。比较两个模型时，$k$ 必须一样。推理模型那一讲里，o1 在 AIME 2024 上有三个成绩：答一次 74%，64 次投票 83%，从 1000 次里挑 93%。同一个模型、同一套题，差别只在允许它试多少次。

### 重复跑，能去掉多少误差

既然作答有随机性，把整张卷子跑很多遍取平均，第三步的 14.5 分误差能不能消掉？能消掉一部分。

假设我们知道 A 在每道题上真实的单次通过率：第 1、2、3、4、6 题都是 0.9，第 5、8 题是 0.8，第 7、9、10 题是 0.3。加起来是 $4.5 + 1.6 + 0.9 = 7$，平均正好 0.7。

**作答的随机**：每道题的方差还是 $q(1-q)$，$q$ 是这道题的通过率。五道 $0.9 \times 0.1$，两道 $0.8 \times 0.2$，三道 $0.3 \times 0.7$：

$$
0.45 + 0.32 + 0.63 = 1.40
$$

**抽到哪些题**：有的题 A 拿手，有的不拿手，换一批题平均水平就会变。把这 10 道题的难易搭配当成整个题库的搭配，这部分就是各题的 $q$ 离 0.7 的距离平方。五个 0.9 离 0.2，两个 0.8 离 0.1，三个 0.3 离 0.4：

$$
5 \times 0.04 + 2 \times 0.01 + 3 \times 0.16 = 0.70
$$

两部分加起来是 $1.40 + 0.70 = 2.10$，正好是第三步 (2) 里的 $10 \times 0.21$。原来的误差就是由这两份随机拼成的。

每道题跑 10 遍取平均，第一部分缩小到十分之一：10 次独立的作答加起来，方差是 10 倍，再除以 10，方差除以 100，和第三步的 (2)、(3) 一样。题还是那些题，第二部分纹丝不动：$1.40/10 + 0.70 = 0.84$。换算成标准误是 $\sqrt{0.84}/10$，约 9.2 分。

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="重复作答只能去掉一部分方差">
<text x="82.0" y="53.0" font-size="15" text-anchor="end" style="fill:var(--fg)">跑 1 遍</text><rect x="92.0" y="34.0" width="100.0" height="27.0" rx="3" style="fill:var(--muted)"/><rect x="192.0" y="34.0" width="200.0" height="27.0" rx="3" style="fill:var(--accent)"/><text x="400.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--fg)">14.5 分</text><text x="82.0" y="95.0" font-size="15" text-anchor="end" style="fill:var(--fg)">跑 3 遍</text><rect x="92.0" y="76.0" width="100.0" height="27.0" rx="3" style="fill:var(--muted)"/><rect x="192.0" y="76.0" width="66.7" height="27.0" rx="3" style="fill:var(--accent)"/><text x="266.7" y="95.0" font-size="15" text-anchor="start" style="fill:var(--fg)">10.8 分</text><text x="82.0" y="137.0" font-size="15" text-anchor="end" style="fill:var(--fg)">跑 10 遍</text><rect x="92.0" y="118.0" width="100.0" height="27.0" rx="3" style="fill:var(--muted)"/><rect x="192.0" y="118.0" width="20.0" height="27.0" rx="3" style="fill:var(--accent)"/><text x="220.0" y="137.0" font-size="15" text-anchor="start" style="fill:var(--fg)">9.2 分</text><text x="82.0" y="179.0" font-size="15" text-anchor="end" style="fill:var(--fg)">跑无数遍</text><rect x="92.0" y="160.0" width="100.0" height="27.0" rx="3" style="fill:var(--muted)"/><text x="200.0" y="179.0" font-size="15" text-anchor="start" style="fill:var(--fg)">8.4 分</text><rect x="92.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--muted)"/><text x="112.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">抽到哪些题</text><rect x="222.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="242.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--accent)">作答时的随机</text>
</svg>
<figcaption>图 11　A 的分数里两种随机各占多少（条长是方差，右边的数是对应的标准误）。多跑几遍只缩短蓝色那段。</figcaption>
</figure>

所以多跑几遍有用，但有底：跑无数遍，标准误也还有 8.4 分。要继续往下压，只能加题。

这也解释了第三步留下的问题。Terminal-Bench 官网给每个分数画了 95% 误差条，头几名是上下 3 分左右；我们推算的标准误是 5.8 分，2 倍就是 11.6 分。榜单上每个模型把 66 个任务各跑 5 遍。官网没写误差条的算法，从宽度推断，它只算了「作答的随机」，没算「抽到哪些题」。两种误差条回答的是两个问题：前者是「还是这套题，重考一次会晃多少」，后者是「换一套同类的题会晃多少」。看到误差条，要先问它算的是哪一种。

反过来，只跑一遍的分数，光是「作答的随机」就够晃了。实验 02 模拟了一个 100 道题的 benchmark（平均通过率约 0.3）：模型不变、题也不变，重复考 200 次，每题只答一次时，95% 的分数落在 22% 到 36% 之间；每题答 10 次，收窄到 26.5% 到 31.3%。

到这里，误差都是「诚实的」：分数会晃，但不偏向哪边。下面两步讲的是另一回事：分数只往高处偏。

## 第六步：题目漏进了训练数据

benchmark 的题目和答案都公开在网上，爬网页做训练语料时，很容易一起爬进去。这叫**数据污染**，过拟合那一讲提过。

假设第 1、3、6 题连同答案漏进了 B 的训练数据，B 把它们背下来了。第 6 题它本来就对；第 1、3 题原来错，现在变对：

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="三道题泄漏前后 B 的得分">
<text x="108.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="144.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="180.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="216.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="252.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="288.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="324.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><text x="360.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="396.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">9</text><text x="432.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="86.0" y="50.0" font-size="15" text-anchor="end" style="fill:var(--warn)">泄漏前</text><circle cx="108" cy="44" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="108.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="144" cy="44" r="13" style="fill:var(--warn)"/><text x="144.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="44" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="180.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="216" cy="44" r="13" style="fill:var(--warn)"/><text x="216.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="44" r="13" style="fill:var(--warn)"/><text x="252.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="44" r="13" style="fill:var(--warn)"/><text x="288.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="44" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="324.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="360" cy="44" r="13" style="fill:var(--warn)"/><text x="360.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="396" cy="44" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="396.0" y="49.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="432" cy="44" r="13" style="fill:var(--warn)"/><text x="432.0" y="49.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><text x="470.0" y="50.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--warn)">6</text><text x="86.0" y="106.0" font-size="15" text-anchor="end" style="fill:var(--warn)">泄漏后</text><circle cx="108" cy="100" r="13" style="fill:var(--warn)"/><text x="108.0" y="105.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><rect x="91.0" y="83.0" width="34.0" height="34.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="144" cy="100" r="13" style="fill:var(--warn)"/><text x="144.0" y="105.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="100" r="13" style="fill:var(--warn)"/><text x="180.0" y="105.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><rect x="163.0" y="83.0" width="34.0" height="34.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="216" cy="100" r="13" style="fill:var(--warn)"/><text x="216.0" y="105.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="100" r="13" style="fill:var(--warn)"/><text x="252.0" y="105.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="100" r="13" style="fill:var(--warn)"/><text x="288.0" y="105.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><rect x="271.0" y="83.0" width="34.0" height="34.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="324" cy="100" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="324.0" y="105.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="360" cy="100" r="13" style="fill:var(--warn)"/><text x="360.0" y="105.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="396" cy="100" r="13" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="396.0" y="105.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">✗</text><circle cx="432" cy="100" r="13" style="fill:var(--warn)"/><text x="432.0" y="105.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><text x="470.0" y="106.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--warn)">8</text><text x="86.0" y="156.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">A</text><circle cx="108" cy="150" r="13" style="fill:var(--accent)"/><text x="108.0" y="155.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="144" cy="150" r="13" style="fill:var(--accent)"/><text x="144.0" y="155.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="180" cy="150" r="13" style="fill:var(--accent)"/><text x="180.0" y="155.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="216" cy="150" r="13" style="fill:var(--accent)"/><text x="216.0" y="155.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="252" cy="150" r="13" style="fill:var(--accent)"/><text x="252.0" y="155.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="288" cy="150" r="13" style="fill:var(--accent)"/><text x="288.0" y="155.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="324" cy="150" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="324.0" y="155.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="360" cy="150" r="13" style="fill:var(--accent)"/><text x="360.0" y="155.5" font-size="15" text-anchor="middle" style="fill:var(--bg)">✓</text><circle cx="396" cy="150" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="396.0" y="155.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><circle cx="432" cy="150" r="13" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="432.0" y="155.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">✗</text><text x="470.0" y="156.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">7</text>
</svg>
<figcaption>图 12　虚线框是漏进 B 训练数据的三道题。第 1、3 题从错变对，B 从 6 分变成 8 分，超过了没作弊的 A。</figcaption>
</figure>

B 从 6 分变成 8 分，反超 A。它的能力有变化吗？看没漏的 7 道题：B 原来对 5 道，现在还是 5 道。

漏题平均能抬高多少分，可以直接算。设漏掉的题占 $f$，漏了的必对，没漏的照真实正确率 $p$ 来：

$$
\begin{aligned}
&\text{考出来的正确率} \\
&= f \times 1 + (1 - f) \times p
\end{aligned}
$$

代入 $f = 0.3$、$p = 0.6$：$0.3 + 0.7 \times 0.6 = 0.72$。平均虚高 12 分，这次运气好，虚高了 20 分。

实验 03 用一个真的 3-gram 小模型做了这件事。它有两份卷子，一份公开、一份私有，都没训练过；然后把公开卷的句子一句句混进训练集，每混一句就重新训练、重新考：

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="公开与私有测试集上的准确率随泄漏题数的变化">
<line x1="52.0" y1="180.0" x2="400.0" y2="180.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="185.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="52.0" y1="138.5" x2="400.0" y2="138.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="143.5" font-size="14" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="52.0" y1="97.0" x2="400.0" y2="97.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="102.0" font-size="14" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="52.0" y1="55.5" x2="400.0" y2="55.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="60.5" font-size="14" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="52.0" y1="14.0" x2="400.0" y2="14.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="19.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100%</text><polyline points="52.0,127.3 95.5,127.3 139.0,128.1 182.5,129.0 226.0,128.1 269.5,127.3 313.0,128.1 356.5,127.3 400.0,128.1" style="stroke:var(--ok);stroke-width:3;fill:none"/><circle cx="400.0" cy="128.1" r="5" style="fill:var(--ok)"/><text x="410.0" y="133.6" font-size="15" text-anchor="start" style="fill:var(--ok)">私有 31%</text><polyline points="52.0,136.9 95.5,123.5 139.0,110.0 182.5,99.2 226.0,88.5 269.5,73.2 313.0,62.5 356.5,50.8 400.0,39.1" style="stroke:var(--warn);stroke-width:3;fill:none"/><circle cx="400.0" cy="39.1" r="5" style="fill:var(--warn)"/><text x="410.0" y="44.6" font-size="15" text-anchor="start" style="fill:var(--warn)">公开 85%</text><text x="52.0" y="200.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="139.0" y="200.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="226.0" y="200.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="313.0" y="200.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="400.0" y="200.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="226.0" y="221.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">混进训练集的公开测试题（句）</text>
</svg>
<figcaption>图 13　实验 03 里的 3-gram 模型：公开测试题一句句混进训练集，公开卷的准确率一路涨，没公开过的卷子几乎不动。</figcaption>
</figure>

公开卷的准确率从 26% 涨到 85%，私有卷从 31.8% 到 31.2%，几乎没动。这也给出了查污染的办法：**拿一份它不可能见过的、同样难度的新卷子再考一次**。

真实世界里这两种查法都有人做过：

- **出一份新卷子**。2024 年有人照着 GSM8K 的风格和难度重新出了 1205 道题，叫 GSM1k。有的模型换到新卷子上，准确率最多掉了 8%；很多模型几乎不变，尤其是最强的那几个。
- **直接考它背没背过**。OpenAI 在 2026 年 2 月检查 SWE-bench Verified（从 SWE-bench 里人工挑出的 500 题），发现测试过的前沿模型，都能在某些题上原样写出当年人类程序员的修复代码，或者复述题面里的细节。

防污染的办法也就是这几条：只用模型训练截止之后的新题（LiveCodeBench 给每道题标上发布日期，就是为了这样切）；留一部分题不公开；在数据文件里埋一串独特的标记，方便别人把它从训练语料里筛掉（Terminal-Bench 就这么做）。

## 第七步：盯着分数去优化

题没有漏，分数也会和能力脱节。原因就是 RLHF 那一讲讲奖励黑客时说的 **Goodhart 定律**：一个指标一旦成了优化的目标，就不再是好指标。那里被钻空子的是奖励模型，这里被钻空子的是榜单。

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="榜单分数与真实能力在针对榜单优化之后分开">
<line x1="30.0" y1="212.0" x2="400.0" y2="212.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="30.0" y1="212.0" x2="30.0" y2="34.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="196.5" y1="212.0" x2="196.5" y2="30.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:5 4;fill:none"/><text x="196.5" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">开始针对榜单优化</text><polyline points="30.0,212.0 33.7,205.8 37.4,199.8 41.1,194.1 44.8,188.6 48.5,183.3 52.2,178.3 55.9,173.4 59.6,168.8 63.3,164.3 67.0,160.0 70.7,155.9 74.4,152.0 78.1,148.2 81.8,144.6 85.5,141.1 89.2,137.8 92.9,134.6 96.6,131.5 100.3,128.6 104.0,125.7 107.7,123.0 111.4,120.4 115.1,117.9 118.8,115.6 122.5,113.3 126.2,111.1 129.9,109.0 133.6,106.9 137.3,105.0 141.0,103.1 144.7,101.4 148.4,99.6 152.1,98.0 155.8,96.4 159.5,94.9 163.2,93.5 166.9,92.1 170.6,90.7 174.3,89.5 178.0,88.2 181.7,87.1 185.4,85.9 189.1,84.9 192.8,83.8 196.5,82.8 200.2,82.4 203.9,82.0 207.6,81.6 211.3,81.3 215.0,81.0 218.7,80.7 222.4,80.5 226.1,80.3 229.8,80.1 233.5,79.9 237.2,79.8 240.9,79.7 244.6,79.7 248.3,79.6 252.0,79.6 255.7,79.6 259.4,79.6 263.1,79.6 266.8,79.7 270.5,79.8 274.2,79.9 277.9,80.0 281.6,80.1 285.3,80.2 289.0,80.4 292.7,80.6 296.4,80.8 300.1,81.0 303.8,81.2 307.5,81.4 311.2,81.6 314.9,81.9 318.6,82.1 322.3,82.4 326.0,82.7 329.7,83.0 333.4,83.3 337.1,83.6 340.8,83.9 344.5,84.2 348.2,84.5 351.9,84.9 355.6,85.2 359.3,85.5 363.0,85.9 366.7,86.3 370.4,86.6 374.1,87.0 377.8,87.4 381.5,87.8 385.2,88.2 388.9,88.6 392.6,89.0 396.3,89.4 400.0,89.8" style="stroke:var(--ok);stroke-width:3;fill:none"/><polyline points="30.0,212.0 33.7,205.8 37.4,199.8 41.1,194.1 44.8,188.6 48.5,183.3 52.2,178.3 55.9,173.4 59.6,168.8 63.3,164.3 67.0,160.0 70.7,155.9 74.4,152.0 78.1,148.2 81.8,144.6 85.5,141.1 89.2,137.8 92.9,134.6 96.6,131.5 100.3,128.6 104.0,125.7 107.7,123.0 111.4,120.4 115.1,117.9 118.8,115.6 122.5,113.3 126.2,111.1 129.9,109.0 133.6,106.9 137.3,105.0 141.0,103.1 144.7,101.4 148.4,99.6 152.1,98.0 155.8,96.4 159.5,94.9 163.2,93.5 166.9,92.1 170.6,90.7 174.3,89.5 178.0,88.2 181.7,87.1 185.4,85.9 189.1,84.9 192.8,83.8 196.5,82.8 200.2,81.5 203.9,80.3 207.6,79.1 211.3,77.9 215.0,76.7 218.7,75.6 222.4,74.5 226.1,73.5 229.8,72.5 233.5,71.5 237.2,70.5 240.9,69.6 244.6,68.6 248.3,67.7 252.0,66.9 255.7,66.0 259.4,65.2 263.1,64.4 266.8,63.6 270.5,62.8 274.2,62.1 277.9,61.3 281.6,60.6 285.3,59.9 289.0,59.2 292.7,58.5 296.4,57.9 300.1,57.2 303.8,56.6 307.5,56.0 311.2,55.3 314.9,54.7 318.6,54.2 322.3,53.6 326.0,53.0 329.7,52.4 333.4,51.9 337.1,51.3 340.8,50.8 344.5,50.3 348.2,49.8 351.9,49.3 355.6,48.7 359.3,48.3 363.0,47.8 366.7,47.3 370.4,46.8 374.1,46.3 377.8,45.9 381.5,45.4 385.2,44.9 388.9,44.5 392.6,44.0 396.3,43.6 400.0,43.1" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="408.0" y="49.1" font-size="15" text-anchor="start" style="fill:var(--warn)">榜单分数</text><text x="408.0" y="95.8" font-size="15" text-anchor="start" style="fill:var(--ok)">真实能力</text><text x="92.9" y="161.1" font-size="15" text-anchor="start" style="fill:var(--fg)">两条线重合</text><line x1="377.8" y1="66.6" x2="377.8" y2="56.9" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><path d="M377.8 48.9 L381.9 58.0 L373.7 58.0 z" style="fill:var(--fg)"/><line x1="377.8" y1="66.6" x2="377.8" y2="76.4" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><path d="M377.8 84.4 L373.7 75.3 L381.9 75.3 z" style="fill:var(--fg)"/><text x="369.8" y="71.6" font-size="15" text-anchor="end" style="fill:var(--fg)">虚高</text><text x="215.0" y="234.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">投入的训练和调参</text>
</svg>
<figcaption>图 14　Goodhart 定律的示意（曲线是画出来的，不是实测）。虚线左边分数能代表能力；右边分数继续涨，能力停住，还可能往回掉一点。</figcaption>
</figure>

一开始，分数高的模型确实更强。等到大家都盯着这个分数，就会有人做只涨分、不涨能力的事：专门多练和考题同类型的题，把 prompt 调成最讨判分规则喜欢的格式，从很多次结果里挑最好看的一次公布。单看每一件都不算作弊，但分数已经不代表能力了。

「挑最好的一次」虚高多少，可以精确算出来。

假设你做了 10 个变体（换随机种子、换 prompt），真实正确率全都是 70%，谁也不比谁强。让它们各考一次 10 道题。单个变体碰巧考到 9 道以上的机会，就是图 6 最右边两根柱子：$12.1\% + 2.8\% \approx 15\%$。那么一个变体没考到 9 道的概率是 $1 - 0.1493$，10 个变体都没考到，就是把它自乘 10 次：

$$
(1 - 0.1493)^{10} = 0.198
$$

也就是说，有 80% 的机会，至少有一个变体考到 90 分以上。你把它公布出来，没有一个数字是假的，可它的真实水平还是 70 分。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="挑最高分公布时分数随变体个数虚高">
<line x1="52.0" y1="190.0" x2="440.0" y2="190.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="195.0" font-size="14" text-anchor="end" style="fill:var(--muted)">60%</text><line x1="52.0" y1="146.0" x2="440.0" y2="146.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="151.0" font-size="14" text-anchor="end" style="fill:var(--muted)">70%</text><line x1="52.0" y1="102.0" x2="440.0" y2="102.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="107.0" font-size="14" text-anchor="end" style="fill:var(--muted)">80%</text><line x1="52.0" y1="58.0" x2="440.0" y2="58.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="63.0" font-size="14" text-anchor="end" style="fill:var(--muted)">90%</text><line x1="52.0" y1="14.0" x2="440.0" y2="14.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="19.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100%</text><line x1="52.0" y1="146.0" x2="440.0" y2="146.0" style="stroke:var(--ok);stroke-width:3;fill:none"/><text x="440.0" y="167.0" font-size="15" text-anchor="end" style="fill:var(--ok)">每个变体的真实水平 70%</text><polyline points="52.0,146.0 65.4,110.7 78.8,93.9 92.1,83.3 105.5,75.9 118.9,70.2 132.3,65.7 145.7,62.0 159.0,58.8 172.4,56.1 185.8,53.8 199.2,51.7 212.6,49.8 225.9,48.1 239.3,46.6 252.7,45.1 266.1,43.9 279.4,42.7 292.8,41.6 306.2,40.5 319.6,39.6 333.0,38.7 346.3,37.8 359.7,37.0 373.1,36.3 386.5,35.5 399.9,34.9 413.2,34.2 426.6,33.6 440.0,33.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><circle cx="78.8" cy="93.9" r="5.5" style="fill:var(--warn)"/><text x="82.8" y="122.9" font-size="15" text-anchor="start" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;paint-order:stroke">挑 3 个：82%</text><circle cx="172.4" cy="56.1" r="5.5" style="fill:var(--warn)"/><text x="176.4" y="78.1" font-size="15" text-anchor="start" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;paint-order:stroke">挑 10 个：90%</text><circle cx="399.9" cy="34.9" r="5.5" style="fill:var(--warn)"/><text x="399.9" y="52.9" font-size="15" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;paint-order:stroke">挑 27 个：95%</text><text x="52.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="172.4" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="306.2" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20</text><text x="440.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">30</text><text x="246.0" y="231.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">变体个数</text>
</svg>
<figcaption>图 15　做 <i>N</i> 个水平完全一样的变体，各考一次 10 道题，只公布最高分。橙线是公布出来的分数的平均值。</figcaption>
</figure>

3 个里挑 1 个，平均报出 82%；10 个里挑，90%；27 个里挑，95%。变体越多、题越少，虚高越厉害。实验 07 可以把题数加到 1000，看这段虚高怎么缩回去。

为什么要算 27？2025 年的论文 *The Leaderboard Illusion* 发现，Meta 在发布 Llama 4 之前，在 Arena 榜单上私下测了 27 个变体；榜单当时不要求公布全部结果。Arena 现在的规则（2026 年 9 月更新的版本）仍然允许公开前测多个变体，但模型公开发布之后，要重新收集足够多的投票，攒够之前分数只标成「初步」。这一条正好对着上面的毛病：**挑出来的那一次不算数，重新考一次才算**。

<details class="pause"><summary>停一下：你从 10 个 prompt 里挑出在自己的 50 道题上分数最高的那个。怎么知道它是真的好，而不是运气好？</summary>

和 Arena 的做法一样：用另外一批没参与挑选的题，只把选中的那个 prompt 再考一次，看这个分数。

这就是过拟合那一讲的验证集和测试集。挑选用掉的那批题是验证集，它的分数已经被「挑」抬高了；最后报的成绩，要来自一份只用一次的测试集。

</details>

## 到 2026 年底，常见的 benchmark 各是什么状态

把前面几条毛病放到真实的卷子上看（2026-12-28 核对）：

| 名字和规模 | 状态 |
| --- | --- |
| MMLU，约 14 000 道四选一 | 2024 年主流模型就挤在 86% 到 87%；抽查估计约 6.5% 的题本身有错。后来的 MMLU-Pro 改成十选一，12 032 道 |
| HumanEval，164 道函数题 | 有的模型在它上面分高，换到新出的编程题上就不行（LiveCodeBench 论文的发现） |
| GPQA Diamond，198 道四选一 | Epoch AI 2026 年 11 月复查：最高分 97%，而题目本身的瑕疵让上限只有约 97.5%，已经饱和 |
| SWE-bench Verified，500 个 issue | OpenAI 2026 年 2 月宣布不再报告它：题目被污染；抽查的 138 道难题里，近六成的测试或题面有问题 |
| SWE-bench Pro，公开 731 题 | OpenAI 曾推荐用它接替上一个，2026 年 7 月复查后估计约三成的题有问题，又撤回了推荐 |
| Humanity's Last Exam，2500 道专家出的难题 | 还拉得开差距：GPT-6 Astra 发布页上，允许用工具时几个前沿模型在 57% 到 65% 之间 |
| Terminal-Bench 4.1，66 个命令行任务 | 还拉得开差距；维护的人隔几个月就修一版题 |

看得出规律：一套题刚出来时能拉开差距，用上一段时间（SWE-bench Pro 不到一年，MMLU 三四年），要么大家都挤在高分段，要么发现题目漏了、题目本身有错。**饱和**的意思是，分数已经顶到了题目质量的天花板，再高 1 分说明不了什么。所以看榜单，要连同「这套题多大岁数了」一起看。

## 第八步：没有标准答案时，让人来比

「写一封得体的婉拒邮件」没有参考答案，前面的判分规则都用不上。但人很容易说出两封里哪封更好。Arena（原来叫 Chatbot Arena、LMArena，2026 年 1 月改名）就是这么做的：用户提一个问题，两个匿名模型各答一份，用户投票选更好的。

一场场的胜负，怎么变成一个分数？

### 从分差到预计胜率

借用国际象棋的 **Elo** 分。每个模型有一个分数 $R$，起点都是 1000。分差决定预计胜率，A 对 B 的预计胜率记作 $E_A$：

$$
E_A = \frac{1}{1 + 10^{(R_B - R_A)/400}}
$$

分数一样时，$10^0 = 1$，$E_A = 1/2$，五五开。A 高 400 分时，$10^{-1} = 0.1$，$E_A = 1/1.1 \approx 91\%$。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="分差与预计胜率的曲线">
<line x1="52.0" y1="190.0" x2="460.0" y2="190.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="195.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="52.0" y1="146.0" x2="460.0" y2="146.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="151.0" font-size="14" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="52.0" y1="102.0" x2="460.0" y2="102.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="107.0" font-size="14" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="52.0" y1="58.0" x2="460.0" y2="58.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="63.0" font-size="14" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="52.0" y1="14.0" x2="460.0" y2="14.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="19.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100%</text><polyline points="52.0,126.7 58.8,124.3 65.6,121.9 72.4,119.5 79.2,117.0 86.0,114.6 92.8,112.1 99.6,109.6 106.4,107.1 113.2,104.5 120.0,102.0 126.8,99.5 133.6,96.9 140.4,94.4 147.2,91.9 154.0,89.4 160.8,87.0 167.6,84.5 174.4,82.1 181.2,79.7 188.0,77.3 194.8,75.0 201.6,72.8 208.4,70.5 215.2,68.3 222.0,66.2 228.8,64.1 235.6,62.1 242.4,60.1 249.2,58.2 256.0,56.3 262.8,54.5 269.6,52.7 276.4,51.0 283.2,49.3 290.0,47.7 296.8,46.2 303.6,44.7 310.4,43.3 317.2,41.9 324.0,40.6 330.8,39.3 337.6,38.1 344.4,36.9 351.2,35.8 358.0,34.7 364.8,33.7 371.6,32.7 378.4,31.8 385.2,30.9 392.0,30.0 398.8,29.2 405.6,28.4 412.4,27.7 419.2,27.0 426.0,26.3 432.8,25.6 439.6,25.0 446.4,24.4 453.2,23.9 460.0,23.4" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="120.0" cy="102.0" r="5.5" style="fill:var(--accent)"/><text x="130.0" y="121.0" font-size="14" text-anchor="start" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;paint-order:stroke">0 分：50%</text><circle cx="167.9" cy="84.4" r="5.5" style="fill:var(--accent)"/><text x="177.9" y="98.4" font-size="14" text-anchor="start" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;paint-order:stroke">70 分：60%</text><circle cx="201.9" cy="72.7" r="5.5" style="fill:var(--accent)"/><text x="193.9" y="51.7" font-size="14" text-anchor="end" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;paint-order:stroke">120 分：67%</text><circle cx="392.0" cy="30.0" r="5.5" style="fill:var(--accent)"/><text x="386.0" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;paint-order:stroke">400 分：91%</text><text x="52.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−100</text><text x="120.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="188.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">100</text><text x="256.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">200</text><text x="324.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">300</text><text x="392.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">400</text><text x="460.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">500</text><text x="256.0" y="231.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">A 的分数减 B 的分数</text>
</svg>
<figcaption>图 16　分差换成 A 的预计胜率。看几个点：差 0 分是五五开，差 400 分大约十场赢九场。</figcaption>
</figure>

（这就是 RLHF 那一讲里奖励模型用的那条曲线：两个回答的分差过一个 sigmoid，得到「人更喜欢谁」的概率。Elo 只是换了单位，把底数从 $e$ 换成 10，再除以 400；那里的 1 分，相当于这里的约 174 分。）

### 打三场，手算一遍

打完一场，按「实际结果减预计」改分。A 赢了 $S = 1$，输了 $S = 0$：

$$
R_A \leftarrow R_A + K\,(S - E_A)
$$

B 减去同样多的分。$K$ 决定一场最多改多少分，这里取 16。

**第 1 场，A 赢。** 分数都是 1000，$E_A = 0.5$。A 加 $16 \times (1 - 0.5) = 8$ 分：A 变成 1008，B 变成 992。

**第 2 场，A 又赢。** 现在 $R_B - R_A = -16$，$10^{-16/400} = 0.912$，$E_A = 1/(1 + 0.912) = 0.523$。A 本来就被看好一点，所以这次只加 $16 \times (1 - 0.523) = 7.63$ 分：A 是 1015.63，B 是 984.37。

**第 3 场，B 赢。** 分差 31.26，$10^{-31.26/400} = 0.835$，$E_A = 1/(1 + 0.835) = 0.545$。被看好的一方输了，扣得多：$16 \times (0 - 0.545) = -8.72$ 分。A 是 1006.91，B 是 993.09。

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="三场对战里两个模型分数的变化">
<line x1="70.0" y1="110.0" x2="430.0" y2="110.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 4;fill:none"/><polyline points="70.0,110.0 190.0,70.0 310.0,31.8 430.0,75.4" style="stroke:var(--accent);stroke-width:3;fill:none"/><polyline points="70.0,110.0 190.0,150.0 310.0,188.2 430.0,144.6" style="stroke:var(--warn);stroke-width:3;fill:none"/><circle cx="190.0" cy="70.0" r="5" style="fill:var(--accent)"/><circle cx="190.0" cy="150.0" r="5" style="fill:var(--warn)"/><text x="190.0" y="59.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">1008.0</text><text x="190.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">992.0</text><text x="190.0" y="240.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 1 场</text><text x="190.0" y="260.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">A 赢</text><circle cx="310.0" cy="31.8" r="5" style="fill:var(--accent)"/><circle cx="310.0" cy="188.2" r="5" style="fill:var(--warn)"/><text x="310.0" y="20.8" font-size="15" text-anchor="middle" style="fill:var(--accent)">1015.6</text><text x="310.0" y="210.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">984.4</text><text x="310.0" y="240.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 2 场</text><text x="310.0" y="260.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">A 赢</text><circle cx="430.0" cy="75.4" r="5" style="fill:var(--accent)"/><circle cx="430.0" cy="144.6" r="5" style="fill:var(--warn)"/><text x="430.0" y="64.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">1006.9</text><text x="430.0" y="166.6" font-size="15" text-anchor="middle" style="fill:var(--warn)">993.1</text><text x="430.0" y="240.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 3 场</text><text x="430.0" y="260.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">B 赢</text><circle cx="70.0" cy="110.0" r="5" style="fill:var(--fg)"/><text x="60.0" y="115.0" font-size="15" text-anchor="end" style="fill:var(--fg)">1000</text><text x="70.0" y="240.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">开始</text>
</svg>
<figcaption>图 17　三场对战，A 的分数（蓝）和 B 的分数（橙）。第 3 场 A 输掉的 8.72 分，比第 2 场赢到的 7.63 分多。</figcaption>
</figure>

三场打完，A 领先 13.8 分。

<details class="pause"><summary>停一下：同样是 A 赢 2 场、输 1 场，如果输的是第 1 场，最后的分差还是一样吗？</summary>

不一样。按「B 赢、A 赢、A 赢」重算：

第 1 场 A 扣 8 分，992 对 1008。第 2 场 A 的分低，$E_A = 0.477$，赢了加 $16 \times 0.523 = 8.37$，变成 1000.37 对 999.63。第 3 场 $E_A \approx 0.501$，再加 7.98，变成 1008.35 对 991.65。分差是 16.7，不是 13.8。

战绩相同，分数却和先后顺序有关：越靠后的比赛影响越大。下棋的人水平会变，偏重最近的比赛有道理；一个发布了的模型不会变，这就成了毛病。实验 04 可以自己按顺序点一遍。

</details>

所以 Arena 在 2023 年 12 月换了算法：不再一场场地改，而是把所有对战放在一起，找一组分数，让它们预计的胜率和实际战绩最吻合。这就是 RLHF 那一讲训练奖励模型时用的 **Bradley–Terry** 模型，公式还是上面那个 $E_A$，只是解法不同。榜单上的分数因此看着像 Elo，习惯上也还叫 Elo。

### 从胜率反推分差

只有两个模型时，最吻合的分差可以直接解出来。设 A 的胜率是 $P$，分差 $D = R_A - R_B$：

$$
P = \frac{1}{1 + 10^{-D/400}}
$$

两边取倒数，再减 1：

$$
\frac{1}{P} - 1 = \frac{1-P}{P} = 10^{-D/400}
$$

再取一次倒数，然后两边取 $\log_{10}$，乘 400：

$$
D = 400 \log_{10} \frac{P}{1-P}
$$

A 三场赢两场，$P/(1-P) = 2$，$D = 400 \times 0.301 \approx 120$ 分。但这个 120 没有意义：胜率也是一个得分率，用第三步的公式，3 场的标准误是 $\sqrt{\frac{2}{3} \times \frac{1}{3} / 3} = 0.27$，也就是 27 个百分点。

打多少场才够？假设 A 的真实胜率是 0.6，对应 70 分。打 500 场，胜率的标准误是 $\sqrt{0.6 \times 0.4/500} = 0.022$，上下 2 倍就是 0.556 到 0.644。代回上面的公式，分差在 39 到 103 之间。500 场，才说得清 A 确实更强，说不清强多少。

如果两个模型只差 10 分，预计胜率是 51.4%，和 50% 只差 1.4 个百分点，要大约 4 800 场才分得出来。所以看 Arena，要看分数后面的误差范围，不要只看名次。

## 第九步：让模型当裁判

请人投票又贵又慢。一个省事的替代是 **LLM-as-judge**：让一个强模型读两份回答，选出更好的。2023 年的 MT-Bench 论文测过，不算平局的票，GPT-4 当裁判和人的意见一致的比例超过 80%，和人与人之间的一致程度差不多。

但模型裁判有自己的偏心。看一个例子：A 和 B 各写 10 份开放题的回答，裁判评两遍，第一遍 A 的回答放前面，第二遍 B 的放前面，回答一个字没改。

<figure class="fig">
<svg viewBox="0 0 480 120" role="img" aria-label="同样十对回答，交换先后顺序再评一次">
<text x="108.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="144.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="180.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="216.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="252.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="288.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="324.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><text x="360.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="396.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">9</text><text x="432.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="4.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--fg)">A 放前面</text><circle cx="108" cy="44" r="13" style="fill:var(--accent)"/><text x="108.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="144" cy="44" r="13" style="fill:var(--accent)"/><text x="144.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="180" cy="44" r="13" style="fill:var(--accent)"/><text x="180.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="216" cy="44" r="13" style="fill:var(--warn)"/><text x="216.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">B</text><circle cx="252" cy="44" r="13" style="fill:var(--accent)"/><text x="252.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="288" cy="44" r="13" style="fill:var(--accent)"/><text x="288.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="324" cy="44" r="13" style="fill:var(--accent)"/><text x="324.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="360" cy="44" r="13" style="fill:var(--warn)"/><text x="360.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">B</text><circle cx="396" cy="44" r="13" style="fill:var(--accent)"/><text x="396.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="432" cy="44" r="13" style="fill:var(--accent)"/><text x="432.0" y="49.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><text x="4.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--fg)">B 放前面</text><circle cx="108" cy="92" r="13" style="fill:var(--accent)"/><text x="108.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="144" cy="92" r="13" style="fill:var(--warn)"/><text x="144.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">B</text><circle cx="180" cy="92" r="13" style="fill:var(--accent)"/><text x="180.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="216" cy="92" r="13" style="fill:var(--warn)"/><text x="216.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">B</text><circle cx="252" cy="92" r="13" style="fill:var(--warn)"/><text x="252.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">B</text><circle cx="288" cy="92" r="13" style="fill:var(--accent)"/><text x="288.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><circle cx="324" cy="92" r="13" style="fill:var(--warn)"/><text x="324.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">B</text><circle cx="360" cy="92" r="13" style="fill:var(--warn)"/><text x="360.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">B</text><circle cx="396" cy="92" r="13" style="fill:var(--warn)"/><text x="396.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">B</text><circle cx="432" cy="92" r="13" style="fill:var(--accent)"/><text x="432.0" y="97.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">A</text><rect x="127.0" y="25.0" width="34.0" height="86.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><rect x="235.0" y="25.0" width="34.0" height="86.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><rect x="307.0" y="25.0" width="34.0" height="86.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><rect x="379.0" y="25.0" width="34.0" height="86.0" rx="8" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:4 3;fill:none"/><text x="470.0" y="50.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">8</text><text x="470.0" y="98.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">4</text>
</svg>
<figcaption>图 18　同样 10 对回答，裁判评两遍，第二遍交换先后。圆圈里是它选的赢家，右边是选 A 的次数。虚线框里的 4 对，谁放前面它就选谁（示意数据）。</figcaption>
</figure>

第一遍 A 赢 8 场，第二遍只赢 4 场。差别全在虚线框里的 4 对：谁放前面，它就选谁。这叫**位置偏差**。只评一遍，你会得到「A 大胜」或者「B 小胜」，取决于谁碰巧放在前面。

修正的办法很简单：每对都交换顺序各评一次，取平均。这里 A 的胜率是 $(8 + 4)/20 = 60\%$。更严格的做法是，两次选的不一样就算平手。

这个偏差真实存在，而且可以很大。MT-Bench 论文让 GPT-3.5 对同一道题写两份回答，水平本来就差不多，再交给裁判挑。交换顺序后仍然选同一份的比例，当时的 GPT-4 是 65%，GPT-3.5 是 46%，Claude v1 只有 24%。人也一样：Arena 2026 年 5 月说，它的一类对战投票偏向放在左边的模型，算分时得专门扣掉。

另外两种常见的偏心：

- **偏爱长的**。同一篇论文把回答里的列表换个说法重复一遍，不加任何新内容，GPT-3.5 和 Claude v1 有 91% 的时候会觉得变好了，GPT-4 是 9%（一共只试了 23 份回答，这两个数自己的误差也不小）。AlpacaEval 后来加了一步，用统计方法把长度的影响扣掉，结果和 Arena 的排名更接近了。
- **偏爱自己写的**。让一个模型评它自己和别人的回答，它可能给自己打得偏高。所以裁判最好不是参赛的模型。

这些数字来自 2023 年的模型，新模型可能会好一些，但道理不变：**裁判也是一个需要评测的模型**。用之前，自己先看几十份，算一算它和你的意见有多一致。

## 第十步：给自己的任务做一套小 eval

公开榜单回答不了「这个模型在**我的**任务上行不行」。自己做一套并不重，前面每一步都用得上：

1. **挑几十道题**。从真实使用里挑 30 到 100 条输入，常见情况和容易出错的情况都要有，每条写上参考答案，或者写清「什么样算对」。题目来自你自己，没有公开，也就没有第六步的污染。
2. **定判分规则，然后人工核对一遍**。能用程序判的用程序：比数字、跑测试、检查字段。不能的，写一份评分标准让模型当裁判，交换顺序评两次。第二步说过，规则本身会判错，先亲自看二三十份，数一数误判。
3. **每次改动都在同一套题上重跑，逐题对比**。换模型、改 prompt、调参数，都重跑。先看哪几道题变了，再看总分。
4. **留一批平时不看的题**。反复按同一套题的分数改来改去，就是第七步的「挑最好的一次」。

第 3 条为什么要逐题看？算一个例子。50 道题，改 prompt 之前对 35 道（70%），改之后对 41 道（82%），多了 12 分。

只看总分：两个分数的标准误，用第四步的办法合起来，$\sqrt{\frac{0.7 \times 0.3}{50} + \frac{0.82 \times 0.18}{50}} \approx 0.085$，也就是 8.5 分。12 分只有 1.4 个标准误，说不清。

逐题一看：6 道从错变对，没有一道从对变错。如果这次改动毫无作用，变化的 6 道题该像抛硬币一样有好有坏，全往好的方向变，机会只有 $(1/2)^6 = 1/64 \approx 1.6\%$。这就相当可信了。同样的 50 道题，逐题看能得出总分得不出的结论，还顺便告诉你改动在哪类题上起了作用。

## 实验里讲了什么

0. **困惑度直觉**：先看正文里 4 个候选的例子，再拖动分布的集中程度，看熵和困惑度怎么变；右图把困惑度画成同样多的等概率选项。
1. **n-gram 困惑度对比**：在一段文本上训练 1 到 4-gram 模型，训练困惑度一路下降，测试困惑度在 2-gram 最低，并逐字显示模型对测试文本的意外程度。
2. **pass@k 与方差**：先对一道题数挑法、算 pass@<i>k</i>；再模拟同一个模型重复评测 200 次得到的分数分布。
3. **数据污染**：把公开测试题逐条混进训练集，公开卷的分数虚高，私有卷几乎不动。
4. **Elo 对战**：自己当裁判，一场场打，看每场改多少分；再让两个模型按真实胜率打几百场，看分差怎么收敛、误差范围多宽。
5. **小 eval 集**：正文那 10 道题、两个模型、四条可勾选的判分规则，看规则怎么改变结论、哪些格子被误判。
6. **差几题才算数**：拖题数、分差和结果不同的题占比，看两种误差条什么时候离开 0。
7. **挑最好的一次**：<i>N</i> 个水平一样的变体各考一次，只公布最高分，看它比真实水平虚高多少。

## 和前后两讲的关系

蒸馏和在线蒸馏两讲的结尾，都留下了同样的问题：像 AIME 72.6 这样的分数，测的是什么、误差有多大、题目有没有漏进训练数据。现在可以回答了：它测的是竞赛数学题的最终答案对不对；AIME 2024 两套卷子一共 30 道题，按第三步的公式，标准误约 8 分，所以在线蒸馏那一讲表里的 67.6 和 74.4，只看两个总分还说不准谁高谁低；题目考完就公开，要防污染，只能看训练截止之后那一年的卷子。再往前，LoRA 微调、RLHF 对齐之后的第一件事也是评测：目标任务有没有变好，别的地方有没有退步。

下一讲接着看判分规则的后果：只数答对几道，会让模型在不知道的时候也猜一个，这是幻觉一直去不掉的原因之一。后面 Agent 篇的「Trace 与 Eval」会把这一讲的小 eval 用到多步任务上，不只看最终答案，还要看中间每一步。

## 延伸阅读

- Mark Chen et al., *Evaluating Large Language Models Trained on Code* (2021)，HumanEval，以及 pass@<i>k</i> 无偏估计的出处和证明
- Evan Miller, *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations* (2024)，标准误、逐题比较、需要多少题
- Dan Hendrycks et al., *Measuring Massive Multitask Language Understanding* (2020)；Karl Cobbe et al., *Training Verifiers to Solve Math Word Problems* (2021)；David Rein et al., *GPQA* (2023)；Carlos E. Jimenez et al., *SWE-bench* (2023)：几套题的原论文
- Hugh Zhang et al., *A Careful Examination of Large Language Model Performance on Grade School Arithmetic* (2024)，照着 GSM8K 重出一份新卷子
- OpenAI, *Why SWE-bench Verified no longer measures frontier coding capabilities*（2026-02-23）与 *Separating signal from noise in coding evaluations*（2026-07-08）
- Shivalika Singh et al., *The Leaderboard Illusion* (2025)，私下测试与挑着公布
- Lianmin Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (2023)，模型裁判的几种偏心
