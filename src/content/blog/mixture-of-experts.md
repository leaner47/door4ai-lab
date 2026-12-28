---
title: "MoE 混合专家：参数很多，每次只用一小部分"
description: "把一个 MLP 换成很多个专家，再加一个路由器，每个 token 只送给其中几个。用 4 个 token、4 个专家的小例子从头手算：打分、取前 2 名、分份额、加权求和，再看为什么会都挤到一个专家、怎么调平、容量满了怎么办；最后用 Mixtral 8x7B、DeepSeek-V3、DeepSeek-V4-Flash 的公开参数算总参数、激活参数，以及推理时每一步要读多少权重。七个可交互实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Transformer", "MoE", "混合专家", "路由", "推理"]
lab: /labs/mixture-of-experts/
series: ai-mastery
order: 15
---

<!-- 本文由 labs-src/mixture-of-experts/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

把 Transformer 一层里的那个 MLP 换成很多个，每一个叫一个**专家**（expert），前面再放一个很小的**路由器**。一个 token 进来，路由器给所有专家打分，只把它交给分数最高的几个，再把这几个专家的输出按份额加起来。这样模型可以有很多参数，每个 token 却只用到其中一小部分。DeepSeek-V3 一共有 671B 个参数（B 是十亿），每个 token 只用 37B。

这种做法叫**混合专家**（mixture of experts，简称 MoE）。

## 第一步：参数多几倍，每个 token 就贵几倍

先看不用 MoE 会怎样。沿用推理服务那一讲的 Llama-3-8B，它有 32 层，每层的参数分成两块：

- 注意力：$41{,}943{,}040$ 个，是 $W_Q$、$W_K$、$W_V$、$W_O$ 四个矩阵加起来；
- MLP：三个 $4096 \times 14336$ 的矩阵，$3 \times 4096 \times 14336 = 176{,}160{,}768$ 个。

MLP 占了一层的 $1.762 / (0.419 + 1.762) = 80.8\%$（单位都是亿）。想让模型装下更多东西，最直接的办法是把 MLP 做大。假设每层放 8 份同样大的 MLP，每个 token 把 8 份都算一遍。每层多出 7 份，一共 32 层：

$$
8.03\text{B} + 7 \times 32 \times 0.176\text{B} = 47.5\text{B}
$$

推理服务那一讲算过，每生成一个 token，都要把用到的权重从显存读一遍。权重用 BF16 存，每个参数 2 字节，还是按 H100 的带宽 3.35 TB/s 算（先不管一张 80 GB 的卡放不放得下）：

| | 参数 | 权重 | 读一遍 |
| --- | --- | --- | --- |
| 原来 | 8.03B | 16.06 GB | 4.79 ms |
| MLP 放 8 份，全算 | 47.5B | 95.0 GB | 28.4 ms |

参数变成 5.9 倍，读的时间也变成 5.9 倍，要做的乘法和加法同样是 5.9 倍。这种每个参数对每个 token 都要用一次的模型，叫**稠密模型**（dense）。

MoE 要拆开的就是这个绑定：8 份 MLP 照样放着，但每个 token 只挑其中 2 份来算。图 1 为了看得清，只画了 4 份。

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="稠密模型的一个 MLP，换成一个路由器加四个专家，每个 token 只走其中两个">
<text x="10.0" y="45.0" font-size="16" text-anchor="start" style="fill:var(--muted)">稠密</text><text x="82.0" y="45.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan></text><line x1="96.0" y1="40.0" x2="175.0" y2="40.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><path d="M186.0 40.0 L176.0 44.5 L176.0 35.5 z" style="fill:var(--accent)"/><rect x="190.0" y="18.0" width="120.0" height="44.0" rx="5" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.5"/><text x="250.0" y="46.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">MLP</text><line x1="314.0" y1="40.0" x2="425.0" y2="40.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><path d="M436.0 40.0 L426.0 44.5 L426.0 35.5 z" style="fill:var(--accent)"/><text x="450.0" y="45.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">y</tspan></text><text x="10.0" y="187.0" font-size="16" text-anchor="start" style="fill:var(--muted)">MoE</text><text x="82.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan></text><line x1="94.0" y1="182.0" x2="105.0" y2="182.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M116.0 182.0 L106.0 186.5 L106.0 177.5 z" style="fill:var(--fg)"/><rect x="120.0" y="160.0" width="72.0" height="44.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="156.0" y="188.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">路由器</text><line x1="194.0" y1="182.0" x2="239.3" y2="122.7" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><path d="M246.0 114.0 L243.5 124.7 L236.3 119.3 z" style="fill:var(--accent)"/><rect x="250.0" y="96.0" width="96.0" height="36.0" rx="5" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.5"/><text x="298.0" y="120.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">专家 1</text><line x1="350.0" y1="114.0" x2="390.1" y2="163.5" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><path d="M397.0 172.0 L387.2 167.0 L394.2 161.4 z" style="fill:var(--accent)"/><line x1="194.0" y1="182.0" x2="235.9" y2="164.3" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><path d="M246.0 160.0 L238.5 168.0 L235.0 159.8 z" style="fill:var(--accent)"/><rect x="250.0" y="142.0" width="96.0" height="36.0" rx="5" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.5"/><text x="298.0" y="166.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">专家 2</text><line x1="350.0" y1="160.0" x2="386.7" y2="173.3" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><path d="M397.0 177.0 L386.0 177.8 L389.1 169.4 z" style="fill:var(--accent)"/><line x1="194.0" y1="182.0" x2="246.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="250.0" y="188.0" width="96.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="298.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 3</text><line x1="194.0" y1="182.0" x2="246.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="250.0" y="234.0" width="96.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="298.0" y="258.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 4</text><circle cx="410" cy="182" r="13" style="stroke:var(--fg);stroke-width:1.5;fill:none"/><text x="410.0" y="188.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">+</text><line x1="425.0" y1="182.0" x2="435.0" y2="182.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M446.0 182.0 L436.0 186.5 L436.0 177.5 z" style="fill:var(--fg)"/><text x="460.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">y</tspan></text>
</svg>
<figcaption>图 1　上：稠密模型，每个 token 都走同一个 MLP。下：MoE，路由器给这个 token 挑了 2 个专家（蓝色），虚线的专家这次不用算。</figcaption>
</figure>

于是有两个问题要回答：谁来挑？挑出来的几份怎么合成一个结果？

## 第二步：把问题缩小到能用手算

真实的一个专家有几千万到上亿个参数，先做一个缩小版：

- **4 个 token**，用注意力那一讲的四个向量，每个只有 2 个数，第 1 个数是「像手机」的程度，第 2 个数是「像粮食」的程度：粮油 $(0,\ 1)$、店 $(0.4,\ 0.2)$、买了 $(0.2,\ 0)$、小米 $(0.5,\ 0.5)$。
- **4 个专家**，每个专家就是一个最小的 MLP。专家的个数记作 $N$，这里 $N = 4$。
- **每个 token 选 2 个专家**。选几个记作 $k$，这里 $k = 2$。

专家的写法和 MLP 那一讲一样：先乘 $W_{\text{up}}$，过一道 ReLU（负数变成 0），再乘 $W_{\text{down}}$，只是省掉了偏置。第 $i$ 个专家的输出记作 $E_i(x)$：

$$
E_i(x) = W_{\text{down}}\,\operatorname{ReLU}\!\left(W_{\text{up}}\,x\right)
$$

每个专家有自己的一套 $W_{\text{up}}$ 和 $W_{\text{down}}$，都是 $2 \times 2$ 的矩阵，所以一个专家有 $4 + 4 = 8$ 个参数。

真实模型里，送进这一层的是过了注意力之后的向量；这里直接用查表得到的 $x$，为的是少写几位小数，算法完全一样。矩阵里的数是手工选的，只作示意；真实的数和模型里其他参数一样，是训练时一点点调出来的。

先盯着「小米」一个 token，把它从头算到尾。

## 第三步：路由器给每个专家打一个分

路由器只是一个矩阵 $W_g$（g 取自 gate，「门」）。它每一行对应一个专家，一行有 2 个数，和 $x$ 一样长：

$$
s = W_g\,x \qquad
W_g = \begin{pmatrix} 3 & 1 \\ 0 & 2 \\ 2 & -1 \\ 1 & -2 \end{pmatrix}
$$

$s$ 是四个分数，每个专家一个。算法还是逐行做点积：$W_g$ 的第 $i$ 行和 $x$ 对应位置相乘再相加，就是第 $i$ 个专家的分数。「小米」的 $x = (0.5,\ 0.5)$：

| 专家 | $W_g$ 的这一行 | 分数 $s$ |
| --- | --- | --- |
| 1 | $(3,\ 1)$ | $3 \times 0.5 + 1 \times 0.5 = 2.0$ |
| 2 | $(0,\ 2)$ | $0 \times 0.5 + 2 \times 0.5 = 1.0$ |
| 3 | $(2,\ -1)$ | $2 \times 0.5 - 1 \times 0.5 = 0.5$ |
| 4 | $(1,\ -2)$ | $1 \times 0.5 - 2 \times 0.5 = -0.5$ |

可以把 $W_g$ 的每一行看成一个专家贴出来的「我想接什么样的 token」，方向和 $x$ 越一致，点积越大，分数也就越高。

<figure class="fig">
<svg viewBox="0 0 480 216" role="img" aria-label="小米对四个专家的分数">
<text x="150.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--muted)">「小米」的分数 <tspan font-style="italic">s</tspan></text><text x="72.0" y="61.0" font-size="16" text-anchor="end" style="fill:var(--fg)">专家 1</text><text x="72.0" y="105.0" font-size="16" text-anchor="end" style="fill:var(--fg)">专家 2</text><text x="72.0" y="149.0" font-size="16" text-anchor="end" style="fill:var(--fg)">专家 3</text><text x="72.0" y="193.0" font-size="16" text-anchor="end" style="fill:var(--fg)">专家 4</text><line x1="150.0" y1="36.0" x2="150.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="150.0" y="44" width="250.0" height="22" rx="3" style="fill:var(--muted)"/><text x="408.0" y="61.0" font-size="16" text-anchor="start" style="fill:var(--fg)">2.0</text><rect x="150.0" y="88" width="125.0" height="22" rx="3" style="fill:var(--muted)"/><text x="283.0" y="105.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1.0</text><rect x="150.0" y="132" width="62.5" height="22" rx="3" style="fill:var(--muted)"/><text x="220.5" y="149.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.5</text><rect x="87.5" y="176" width="62.5" height="22" rx="3" style="fill:var(--muted)"/><text x="158.0" y="193.0" font-size="16" text-anchor="start" style="fill:var(--fg)">−0.5</text>
</svg>
<figcaption>图 2　路由器给出的四个分数：专家 1 最高，专家 4 是负的。</figcaption>
</figure>

## 第四步：只留前 2 名，再分份额

$k = 2$，所以只留分数最大的两个：专家 1（2.0）和专家 2（1.0）。这一步叫**取 top-k**。专家 3 和专家 4 对「小米」来说到此为止。

留下的两个专家各出多少力？在这两个分数之间做一次 softmax，得到两个加起来等于 1 的**份额** $g$。

第 1 步，取指数：$e^{2.0} = 7.389$，$e^{1.0} = 2.718$。

第 2 步，除以总和 $7.389 + 2.718 = 10.107$：

$$
g_1 = \frac{ 7.389 }{ 10.107 } = 0.731
$$

$$
g_2 = \frac{ 2.718 }{ 10.107 } = 0.269
$$

<figure class="fig">
<svg viewBox="0 0 480 216" role="img" aria-label="取分数最高的两个专家，在它们之间做 softmax 得到份额">
<text x="100.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--muted)">分数 <tspan font-style="italic">s</tspan></text><text x="66.0" y="61.0" font-size="16" text-anchor="end" style="fill:var(--accent)">专家 1</text><text x="66.0" y="105.0" font-size="16" text-anchor="end" style="fill:var(--accent)">专家 2</text><text x="66.0" y="149.0" font-size="16" text-anchor="end" style="fill:var(--muted)">专家 3</text><text x="66.0" y="193.0" font-size="16" text-anchor="end" style="fill:var(--muted)">专家 4</text><line x1="110.0" y1="36.0" x2="110.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="110.0" y="44" width="116.0" height="22" rx="3" style="fill:var(--accent)"/><text x="234.0" y="61.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">2.0</text><rect x="110.0" y="88" width="58.0" height="22" rx="3" style="fill:var(--accent)"/><text x="176.0" y="105.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">1.0</text><rect x="110.0" y="132" width="29.0" height="22" rx="3" style="fill:var(--line)"/><text x="147.0" y="149.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.5</text><rect x="81.0" y="176" width="29.0" height="22" rx="3" style="fill:var(--line)"/><text x="118.0" y="193.0" font-size="16" text-anchor="start" style="fill:var(--muted)">−0.5</text><text x="300.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--muted)">份额 <tspan font-style="italic">g</tspan></text><line x1="300.0" y1="36.0" x2="300.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="262.0" y1="55.0" x2="279.0" y2="55.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M290.0 55.0 L280.0 59.5 L280.0 50.5 z" style="fill:var(--accent)"/><rect x="300" y="44" width="109.7" height="22" rx="3" style="fill:var(--accent)"/><text x="417.7" y="61.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.731</text><line x1="262.0" y1="99.0" x2="279.0" y2="99.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M290.0 99.0 L280.0 103.5 L280.0 94.5 z" style="fill:var(--accent)"/><rect x="300" y="88" width="40.3" height="22" rx="3" style="fill:var(--accent)"/><text x="348.3" y="105.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.269</text><text x="308.0" y="149.0" font-size="16" text-anchor="start" style="fill:var(--muted)">不参与</text><text x="308.0" y="193.0" font-size="16" text-anchor="start" style="fill:var(--muted)">不参与</text>
</svg>
<figcaption>图 3　左边四个分数里只留最大的两个（蓝色），右边是在这两个之间做 softmax 得到的份额，加起来是 1。</figcaption>
</figure>

<details class="pause"><summary>停一下：如果先对四个分数一起做 softmax，再挑出前 2 名，让它们重新加起来等于 1，结果会不一样吗？</summary>

一样。四个指数是 7.389、2.718、1.649、0.607，总和 12.363。专家 1 的份额是 $7.389 / 12.363 = 0.598$，专家 2 是 $2.718 / 12.363 = 0.220$，两个加起来是 0.818。

让它们重新加起来等于 1，就是各自除以 0.818：$0.598 / 0.818 = 0.731$，$0.220 / 0.818 = 0.269$，和上面相同。原因是两个份额原来都除以了同一个 12.363，再相除时约掉了。

实验 00 的表格里同时列了这两种数。

</details>

## 第五步：只有被选中的专家动手算

现在「小米」的 $x = (0.5,\ 0.5)$ 被送到专家 1 和专家 2。专家 1 的两个矩阵是：

$$
W_{\text{up}} = \begin{pmatrix} 1 & 1 \\ 1 & -2 \end{pmatrix}
$$

$$
W_{\text{down}} = \begin{pmatrix} 1 & 0 \\ 0.2 & 1 \end{pmatrix}
$$

一步一步算，每一步得到两个数：

| 专家 1 | 第 1 个数 | 第 2 个数 |
| --- | --- | --- |
| 乘 $W_{\text{up}}$ | $1 \times 0.5 + 1 \times 0.5 = 1.0$ | $1 \times 0.5 - 2 \times 0.5 = -0.5$ |
| 过 ReLU | $1.0$ | $0$ |
| 乘 $W_{\text{down}}$ | $1 \times 1.0 + 0 \times 0 = 1.0$ | $0.2 \times 1.0 + 1 \times 0 = 0.2$ |

所以 $E_1(x) = (1.0,\ 0.2)$。专家 2 用自己的两个矩阵做同样的事：

$$
W_{\text{up}} = \begin{pmatrix} 2 & 0 \\ 0 & 1 \end{pmatrix}
$$

$$
W_{\text{down}} = \begin{pmatrix} 0.2 & 0 \\ 0.6 & 0.8 \end{pmatrix}
$$

| 专家 2 | 第 1 个数 | 第 2 个数 |
| --- | --- | --- |
| 乘 $W_{\text{up}}$ | $2 \times 0.5 + 0 \times 0.5 = 1.0$ | $0 \times 0.5 + 1 \times 0.5 = 0.5$ |
| 过 ReLU | $1.0$ | $0.5$ |
| 乘 $W_{\text{down}}$ | $0.2 \times 1.0 + 0 \times 0.5 = 0.2$ | $0.6 \times 1.0 + 0.8 \times 0.5 = 1.0$ |

所以 $E_2(x) = (0.2,\ 1.0)$。

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="专家 1 和专家 2 各自把小米的向量算一遍，专家 3 和 4 不动">
<text x="8.0" y="28.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">专家 1</text><rect x="8.0" y="40.0" width="84.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="50.0" y="64.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">(0.5, 0.5)</text><rect x="132.0" y="40.0" width="90.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="177.0" y="64.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">(1.0, −0.5)</text><rect x="262.0" y="40.0" width="84.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="304.0" y="64.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">(1.0, 0.0)</text><rect x="386.0" y="40.0" width="86.0" height="36.0" rx="5" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.5"/><text x="429.0" y="64.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">(1.0, 0.2)</text><line x1="94.0" y1="58.0" x2="119.0" y2="58.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M130.0 58.0 L120.0 62.5 L120.0 53.5 z" style="fill:var(--accent)"/><text x="112.0" y="30.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">W</tspan><tspan font-size="12" dy="4">up</tspan><tspan dy="-4">&#8203;</tspan></text><line x1="224.0" y1="58.0" x2="249.0" y2="58.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M260.0 58.0 L250.0 62.5 L250.0 53.5 z" style="fill:var(--accent)"/><text x="242.0" y="30.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">ReLU</text><line x1="348.0" y1="58.0" x2="373.0" y2="58.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M384.0 58.0 L374.0 62.5 L374.0 53.5 z" style="fill:var(--accent)"/><text x="366.0" y="30.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">W</tspan><tspan font-size="12" dy="4">down</tspan><tspan dy="-4">&#8203;</tspan></text><text x="8.0" y="124.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">专家 2</text><rect x="8.0" y="136.0" width="84.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="50.0" y="160.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">(0.5, 0.5)</text><rect x="132.0" y="136.0" width="90.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="177.0" y="160.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">(1.0, 0.5)</text><rect x="262.0" y="136.0" width="84.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="304.0" y="160.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">(1.0, 0.5)</text><rect x="386.0" y="136.0" width="86.0" height="36.0" rx="5" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.5"/><text x="429.0" y="160.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">(0.2, 1.0)</text><line x1="94.0" y1="154.0" x2="119.0" y2="154.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M130.0 154.0 L120.0 158.5 L120.0 149.5 z" style="fill:var(--accent)"/><text x="112.0" y="126.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">W</tspan><tspan font-size="12" dy="4">up</tspan><tspan dy="-4">&#8203;</tspan></text><line x1="224.0" y1="154.0" x2="249.0" y2="154.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M260.0 154.0 L250.0 158.5 L250.0 149.5 z" style="fill:var(--accent)"/><text x="242.0" y="126.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">ReLU</text><line x1="348.0" y1="154.0" x2="373.0" y2="154.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M384.0 154.0 L374.0 158.5 L374.0 149.5 z" style="fill:var(--accent)"/><text x="366.0" y="126.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">W</tspan><tspan font-size="12" dy="4">down</tspan><tspan dy="-4">&#8203;</tspan></text><rect x="8.0" y="212.0" width="226.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="121.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 3：不用算</text><rect x="246.0" y="212.0" width="226.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="359.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 4：不用算</text>
</svg>
<figcaption>图 4　每一行从左到右是一个专家的完整计算，最右边是它的输出。看专家 1 的第三格：−0.5 被 ReLU 变成了 0。</figcaption>
</figure>

专家 3 和专家 4 的矩阵没有写出来，因为「小米」根本用不到：对这个 token，它们一次乘法都不做。省下来的就是这部分。

## 第六步：按份额加起来

两个专家给出了两个答案：专家 1 说 $(1.0,\ 0.2)$，往「像手机」那边推；专家 2 说 $(0.2,\ 1.0)$，往「像粮食」那边推。先各自乘上第四步的份额：

$$
\begin{aligned}
0.731 \times (1.0,\ 0.2) &= (0.731,\ 0.146) \\
0.269 \times (0.2,\ 1.0) &= (0.054,\ 0.269)
\end{aligned}
$$

再把两行对应位置相加：

$$
\begin{aligned}
y &= (0.731 + 0.054,\ \ 0.146 + 0.269) \\
&= (0.785,\ 0.415)
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="两个专家的输出按份额缩短后首尾相接，得到 y">
<line x1="60.0" y1="240.0" x2="451.0" y2="240.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M462.0 240.0 L452.0 244.5 L452.0 235.5 z" style="fill:var(--line)"/><line x1="60.0" y1="240.0" x2="60.0" y2="25.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M60.0 14.0 L64.5 24.0 L55.5 24.0 z" style="fill:var(--line)"/><text x="462.0" y="262.0" font-size="16" text-anchor="end" style="fill:var(--muted)">像手机</text><text x="68.0" y="22.0" font-size="16" text-anchor="start" style="fill:var(--muted)">像粮食</text><line x1="60.0" y1="240.0" x2="260.0" y2="200.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><circle cx="260.0" cy="200.0" r="4" style="fill:var(--muted)"/><line x1="60.0" y1="240.0" x2="100.0" y2="40.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><circle cx="100.0" cy="40.0" r="4" style="fill:var(--muted)"/><text x="268.0" y="220.0" font-size="16" text-anchor="start" style="fill:var(--muted)">专家 1 (1.0, 0.2)</text><text x="110.0" y="48.0" font-size="16" text-anchor="start" style="fill:var(--muted)">专家 2 (0.2, 1.0)</text><line x1="60.0" y1="240.0" x2="195.4" y2="212.9" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M206.2 210.8 L197.2 217.1 L195.5 208.3 z" style="fill:var(--accent)"/><line x1="206.2" y1="210.8" x2="214.8" y2="167.8" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M217.0 157.0 L219.4 167.7 L210.6 165.9 z" style="fill:var(--accent)"/><line x1="60.0" y1="240.0" x2="207.2" y2="162.1" style="stroke:var(--fg);stroke-width:3.5;fill:none"/><path d="M217.0 157.0 L210.2 165.6 L206.0 157.7 z" style="fill:var(--fg)"/><text x="153.1" y="261.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">×0.731</text><text x="225.6" y="189.9" font-size="16" text-anchor="start" style="fill:var(--accent)">×0.269</text><text x="227.0" y="153.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)"><tspan font-style="italic">y</tspan> (0.785, 0.415)</text>
</svg>
<figcaption>图 5　灰色虚线是两个专家各自的输出，蓝色是按份额缩短之后的，首尾相接；黑色（深色模式下是白色）的 <i>y</i> 就是这一层 MoE 的输出。</figcaption>
</figure>

$y$ 就是这一层 MoE 的输出，之后和普通 MLP 一样，通过残差加回原来的向量：$x + y = (0.5 + 0.785,\ 0.5 + 0.415) = (1.285,\ 0.915)$。

把上面几步写成一个式子：

$$
y = \sum_{i\,\in\,\text{top-}k} g_i\,E_i(x)
$$

$\sum$ 下面的 $i \in \text{top-}k$ 意思是：只对被选中的那几个专家求和。

## 第七步：数一数，用了多少参数

一共有多少参数？4 个专家，每个 8 个；路由器 4 行 2 列，也是 8 个：

$$
4 \times 8 + 8 = 40
$$

「小米」用到了多少？路由器要给四个专家都打分，8 个全用；专家只用了 2 个：

$$
2 \times 8 + 8 = 24
$$

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="路由器 8 个参数、每个专家 8 个参数，小米只用到其中 24 个">
<text x="38.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">路由器</text><rect x="14.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="39.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="14.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="39.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="14.0" y="88.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="39.0" y="88.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="14.0" y="113.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="39.0" y="113.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="38.0" y="172.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">8 个</text><text x="136.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">专家 1</text><rect x="112.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="137.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="112.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="137.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="112.0" y="98.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="137.0" y="98.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="112.0" y="123.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="137.0" y="123.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="136.0" y="172.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">8 个</text><text x="230.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">专家 2</text><rect x="206.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="231.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="206.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="231.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="206.0" y="98.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="231.0" y="98.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="206.0" y="123.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><rect x="231.0" y="123.0" width="22.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="230.0" y="172.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">8 个</text><text x="324.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 3</text><rect x="300.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="325.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="300.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="325.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="300.0" y="98.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="325.0" y="98.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="300.0" y="123.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="325.0" y="123.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><text x="324.0" y="172.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">8 个</text><text x="418.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 4</text><rect x="394.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="419.0" y="38.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="394.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="419.0" y="63.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="394.0" y="98.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="419.0" y="98.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="394.0" y="123.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><rect x="419.0" y="123.0" width="22.0" height="22.0" rx="3" style="fill:var(--line)"/><text x="418.0" y="172.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">8 个</text>
</svg>
<figcaption>图 6　每个小方块是一个参数，一共 40 个。蓝色是「小米」用到的 24 个：路由器全部，加上专家 1 和专家 2。每个专家的上面四块是 <i>W</i><sub>up</sub>，下面四块是 <i>W</i><sub>down</sub>。</figcaption>
</figure>

40 叫**总参数**，24 叫**激活参数**（一个 token 实际用到的参数）。以后看到一个 MoE 模型，都要分开看这两个数。

小例子里路由器占了 8 个，显得不小。真实模型里它可以忽略：Mixtral 8x7B 每层的路由器是 $8 \times 4096 = 32{,}768$ 个参数，而一个专家就有 1.76 亿个。

<details class="pause"><summary>停一下：专家从 4 个加到 8 个，每个 token 还是选 2 个。总参数和激活参数各是多少？</summary>

专家：$8 \times 8 = 64$ 个。路由器变成 8 行 2 列，$8 \times 2 = 16$ 个。总参数 $64 + 16 = 80$，翻了一倍。

激活参数：2 个专家 $2 \times 8 = 16$ 个，加路由器 16 个，一共 32 个，只比原来的 24 多了路由器的那 8 个。专家部分的计算量一点没变。这就是 MoE 要的效果：参数往上加，每个 token 的计算几乎不动。

</details>

## 第八步：四个 token 各挑各的

「小米」挑了专家 1 和 2，别的 token 不一定。用同一个 $W_g$，把四个 token 的分数都算出来（$x_1$、$x_2$ 是 $x$ 的第 1 个数和第 2 个数）：

| token | $x$ | 专家 1：$3x_1 + x_2$ | 专家 2：$2x_2$ | 专家 3：$2x_1 - x_2$ | 专家 4：$x_1 - 2x_2$ |
| --- | --- | --- | --- | --- | --- |
| 粮油 | $(0,\ 1)$ | $\mathbf{1.0}$ | $\mathbf{2.0}$ | $-1.0$ | $-2.0$ |
| 店 | $(0.4,\ 0.2)$ | $\mathbf{1.4}$ | $0.4$ | $\mathbf{0.6}$ | $0$ |
| 买了 | $(0.2,\ 0)$ | $\mathbf{0.6}$ | $0$ | $\mathbf{0.4}$ | $0.2$ |
| 小米 | $(0.5,\ 0.5)$ | $\mathbf{2.0}$ | $\mathbf{1.0}$ | $0.5$ | $-0.5$ |

粗体是每行最大的两个，也就是被选中的专家。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="四个 token 对四个专家的分数，每行最高的两个被选中，最下面一行是每个专家的负载">
<text x="134.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 1</text><text x="226.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 2</text><text x="318.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 3</text><text x="410.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">专家 4</text><text x="70.0" y="62.0" font-size="16" text-anchor="end" style="fill:var(--fg)">粮油</text><rect x="90.0" y="40.0" width="88.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="134.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1.0</text><rect x="182.0" y="40.0" width="88.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="226.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2.0</text><rect x="274.0" y="40.0" width="88.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.45"/><text x="318.0" y="62.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−1.0</text><rect x="366.0" y="40.0" width="88.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.45"/><text x="410.0" y="62.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−2.0</text><text x="70.0" y="98.0" font-size="16" text-anchor="end" style="fill:var(--fg)">店</text><rect x="90.0" y="76.0" width="88.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="134.0" y="98.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1.4</text><rect x="182.0" y="76.0" width="88.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.45"/><text x="226.0" y="98.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0.4</text><rect x="274.0" y="76.0" width="88.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="318.0" y="98.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--bg)">0.6</text><rect x="366.0" y="76.0" width="88.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.45"/><text x="410.0" y="98.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0.0</text><text x="70.0" y="134.0" font-size="16" text-anchor="end" style="fill:var(--fg)">买了</text><rect x="90.0" y="112.0" width="88.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="134.0" y="134.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--bg)">0.6</text><rect x="182.0" y="112.0" width="88.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.45"/><text x="226.0" y="134.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0.0</text><rect x="274.0" y="112.0" width="88.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="318.0" y="134.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--bg)">0.4</text><rect x="366.0" y="112.0" width="88.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.45"/><text x="410.0" y="134.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0.2</text><text x="70.0" y="170.0" font-size="16" text-anchor="end" style="fill:var(--fg)">小米</text><rect x="90.0" y="148.0" width="88.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="134.0" y="170.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2.0</text><rect x="182.0" y="148.0" width="88.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="226.0" y="170.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1.0</text><rect x="274.0" y="148.0" width="88.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.45"/><text x="318.0" y="170.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0.5</text><rect x="366.0" y="148.0" width="88.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.45"/><text x="410.0" y="170.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−0.5</text><text x="70.0" y="208.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">负载</text><text x="134.0" y="208.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">4 个</text><text x="226.0" y="208.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2 个</text><text x="318.0" y="208.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2 个</text><text x="410.0" y="208.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted)">0 个</text>
</svg>
<figcaption>图 7　每行一个 token，格子里是分数，蓝色是这一行最大的两个。竖着数蓝格子，就是每个专家的负载：专家 1 有 4 个，专家 4 一个也没有。</figcaption>
</figure>

一个专家分到多少个 token，叫它的**负载**。4 个 token 各选 2 个，一共 $4 \times 2 = 8$ 份活，平均每个专家 $8 / 4 = 2$ 份。实际的负载是 4、2、2、0：专家 1 是平均的两倍，专家 4 一份也没有。

没有人规定过哪个专家管什么，这种分工是和路由器一起训练出来的，而且往往看不出按什么分。Mixtral 的论文统计过：arXiv 论文、生物医学摘要、哲学论文分到各个专家的比例都很接近，看不出哪个专家专管哪个主题，反倒是和语法的关系更明显一些。

## 第九步：为什么会越来越挤

负载不均往往不会自己变平，还可能越来越严重。要说清楚原因，先要知道训练在做什么：有一个数衡量模型答错了多少，叫**损失**；训练就是反复地把参数往「损失变小」的方向一点点调（下一讲专门讲怎么调）。

一个 token 的结果只经过它选中的专家，所以它带来的调整，也只会落在这几个专家身上。于是：

1. 专家 1 分到的 token 最多，被调整的次数也最多，学得最快；
2. 它的输出越来越有用，路由器也跟着被调得更爱选它；
3. 它分到更多 token，又回到第 1 条。

另一头正相反：专家 4 一个 token 都没分到，它自己的参数和路由器里属于它的那一行都得不到调整，没有东西能让它变好，于是往往一直没人选它。走到最后，少数几个专家包揽一切，其余的占着显存却没有用上，这叫**路由塌缩**（routing collapse）。

所以训练 MoE 都要想办法把负载调平。下面讲两种常用的办法。

## 第十步：办法一，把「不均匀」算进损失

既然训练会让损失变小，那就在损失里加一项，负载越不均匀这一项越大。这一项叫**辅助损失**，Switch Transformer 的写法是：

$$
L_{\text{aux}} = \alpha \cdot N \cdot \sum_{i=1}^{N} f_i\,P_i
$$

逐个看里面的符号：

- $N$ 是专家的个数，这里是 4。
- $f_i$ 是专家 $i$ 分到的活占总数的比例。负载 4、2、2、0 除以 8，得到 0.5、0.25、0.25、0。（Switch Transformer 里每个 token 只选 1 个专家，这里每个选 2 个，所以按 8 份活来算。）
- $P_i$ 是路由器给专家 $i$ 的**平均份额**：每个 token 对四个分数一起做一次 softmax（不只在选中的两个之间做），得到四个加起来等于 1 的数，再对四个 token 取平均。
- $\alpha$ 是一个很小的数，控制这一项占多大分量。Switch Transformer 用 0.01。

先算 $P_i$。以「小米」为例，四个分数的指数是 7.389、2.718、1.649、0.607，总和 12.363，专家 1 分到 $7.389 / 12.363 = 0.598$，其余照做。四个 token 都算出来，再竖着取平均：

| token | 专家 1 | 专家 2 | 专家 3 | 专家 4 |
| --- | --- | --- | --- | --- |
| 粮油 | 0.256 | 0.696 | 0.035 | 0.013 |
| 店 | 0.485 | 0.178 | 0.218 | 0.119 |
| 买了 | 0.329 | 0.181 | 0.270 | 0.221 |
| 小米 | 0.598 | 0.220 | 0.133 | 0.049 |
| 平均，即 $P_i$ | 0.417 | 0.319 | 0.164 | 0.100 |

再把 $f_i$ 和 $P_i$ 对应相乘：

| | 专家 1 | 专家 2 | 专家 3 | 专家 4 |
| --- | --- | --- | --- | --- |
| $f_i$ | 0.5 | 0.25 | 0.25 | 0 |
| $f_i P_i$ | 0.2085 | 0.0798 | 0.0410 | 0 |

加起来是 $0.2085 + 0.0798 + 0.0410 + 0 = 0.3293$，乘上 $N = 4$ 得到 1.32，再乘 $\alpha = 0.01$，辅助损失是 0.0132。

如果完全均匀，每个 $f_i$ 和 $P_i$ 都是 1/4，四项各是 $\frac14 \times \frac14 = \frac1{16}$，加起来是 $\frac14$，乘上 $N = 4$ 正好是 1，再乘 $\alpha$ 是 0.0100。我们的 1.32 比 1 大，说明不均匀。

为什么它能把负载往平里拉？试着把 $P$ 从专家 1 挪 0.1 到专家 4，$f$ 暂时不变（$f$ 是数个数数出来的，分数微微动一下，它不会变）。求和里专家 1 那一项少了 $0.5 \times 0.1 = 0.05$，专家 4 那一项多了 $0 \times 0.1 = 0$，乘 $N = 4$，总共小了 0.2。往热门专家少给、往冷门专家多给，损失就变小，所以训练自己会朝这个方向调。

份额 $P$ 是从分数来的：专家 1 的份额变小，说明它的分数和别的专家比在变低，专家 4 的分数在变高。这样一步步调下去，总有 token 的前 2 名换了人，负载 $f$ 也就跟着变平。

它的难处在 $\alpha$：太小管不住，太大又会干扰本来的任务，因为训练要同时照顾「答得对」和「分得匀」两件事。

## 第十一步：办法二，给热门专家减分

DeepSeek-V3 主要用另一种办法，不往损失里加东西。给每个专家配一个数 $b_i$，叫**偏置**（和 MLP 那一讲的偏置一样，是加在点积后面的一个数），一开始都是 0。挑专家的时候不看 $s_i$，改看 $s_i + b_i$。每训练一步，数一遍负载：

- 超过平均的专家，$b_i$ 减去一个固定的小数 $\gamma$（读作 gamma）；
- 低于平均的专家，$b_i$ 加上 $\gamma$；
- 正好等于平均的，不动。

用我们的例子走一遍，$\gamma$ 取 0.25，平均负载是 2。开始时负载是 4、2、2、0，所以专家 1 减 0.25，专家 4 加 0.25：

$$
b = (-0.25,\ 0,\ 0,\ 0.25)
$$

四个 token 重新挑。变化出现在「买了」身上，它原来的分数是 0.6、0、0.4、0.2，加上偏置之后：

$$
\begin{aligned}
&(0.6 - 0.25,\ \ 0,\ \ 0.4,\ \ 0.2 + 0.25) \\
&= (0.35,\ 0,\ 0.4,\ 0.45)
\end{aligned}
$$

最大的两个变成了专家 4 和专家 3，专家 1 落选。其他三个 token 的前两名没变，比如「店」的四个数变成 1.15、0.4、0.6、0.25，最大的还是专家 1 和 3。负载变成 3、2、2、1，比刚才匀了一些。照同样的规矩一直做下去：

| 步 | 偏置 $b$ | 「店」选 | 「买了」选 | 负载 |
| --- | --- | --- | --- | --- |
| 0 | $(0,0,0,0)$ | $1,3$ | $1,3$ | $4,2,2,0$ |
| 1 | $(-0.25,0,0,0.25)$ | $1,3$ | $3,4$ | $3,2,2,1$ |
| 2 | $(-0.5,0,0,0.5)$ | $1,3$ | $3,4$ | $3,2,2,1$ |
| 3 | $(-0.75,0,0,0.75)$ | $1,4$ | $3,4$ | $3,2,1,2$ |
| 4 | $(-1,0,0.25,0.75)$ | $3,4$ | $3,4$ | $2,2,2,2$ |

粮油和小米始终选专家 1、2，没有列出来。后两步的变化都在「店」身上：

- 第 3 步，它的四个数是 0.65、0.4、0.6、0.75，专家 4 挤掉了专家 3。专家 3 的负载掉到 1，低于平均；专家 4 正好等于平均。
- 所以第 4 步专家 3 加 0.25，专家 4 不动，专家 1 继续减。「店」的四个数变成 0.4、0.4、0.85、0.75，最大的是专家 3 和 4。

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="每一步按负载调一次偏置，四步之后四个专家的负载都是 2">
<text x="49.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">开始</text><line x1="8.0" y1="98.0" x2="90.0" y2="98.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><rect x="11.0" y="46.0" width="16.0" height="104.0" rx="3" style="fill:var(--warn)"/><text x="19.0" y="41.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">4</text><text x="19.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="31.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="39.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="39.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="51.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="59.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="59.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="71.0" y="148.0" width="16.0" height="2.0" rx="3" style="fill:var(--line)"/><text x="79.0" y="145.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="79.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="144.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">第 1 步</text><line x1="103.0" y1="98.0" x2="185.0" y2="98.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><rect x="106.0" y="72.0" width="16.0" height="78.0" rx="3" style="fill:var(--warn)"/><text x="114.0" y="67.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">3</text><text x="114.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="126.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="134.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="134.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="146.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="154.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="154.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="166.0" y="124.0" width="16.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="174.0" y="119.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="174.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="239.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">第 2 步</text><line x1="198.0" y1="98.0" x2="280.0" y2="98.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><rect x="201.0" y="72.0" width="16.0" height="78.0" rx="3" style="fill:var(--warn)"/><text x="209.0" y="67.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">3</text><text x="209.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="221.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="229.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="229.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="241.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="249.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="249.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="261.0" y="124.0" width="16.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="269.0" y="119.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="269.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="334.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">第 3 步</text><line x1="293.0" y1="98.0" x2="375.0" y2="98.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><rect x="296.0" y="72.0" width="16.0" height="78.0" rx="3" style="fill:var(--warn)"/><text x="304.0" y="67.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">3</text><text x="304.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="316.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="324.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="324.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="336.0" y="124.0" width="16.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="344.0" y="119.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="344.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="356.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="364.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="364.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="429.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">第 4 步</text><line x1="388.0" y1="98.0" x2="470.0" y2="98.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><rect x="391.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="399.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="399.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="411.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="419.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="419.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="431.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="439.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="439.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="451.0" y="98.0" width="16.0" height="52.0" rx="3" style="fill:var(--accent)"/><text x="459.0" y="93.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="459.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="240.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">横轴：专家编号　虚线：平均负载 2</text>
</svg>
<figcaption>图 8　柱子是每个专家的负载，橙色表示超过平均。每一步把超过平均的减 0.25、低于平均的加 0.25，四步之后全部落在虚线上。</figcaption>
</figure>

偏置只管**挑谁**，不管**份额**：算 $g$ 的时候仍然用原来的分数 $s_i$。

DeepSeek-V3 另外还留了一个很小的惩罚项，防止同一段文字里的 token 全挤到同一个专家，调平主要靠的是偏置。

这样调有代价：「店」原本最想去专家 1，现在去不成了。不过在真实训练里，专家是跟着分到的 token 一起变的，新来的 token 会把专家 3、4 慢慢教会。真实训练每一步的 token 也都不一样，所以 $\gamma$ 要小得多，DeepSeek-V3 用的是 0.001。

<details class="pause"><summary>停一下：第 4 步之后「店」选了专家 3 和 4，它的原始分数是 1.4、0.4、0.6、0。两个专家的份额各是多少？</summary>

份额用原始分数算，不加偏置。专家 3 是 0.6，专家 4 是 0。

取指数：$e^{0.6} = 1.822$，$e^{0} = 1$，总和 2.822。份额是 $1.822 / 2.822 = 0.646$ 和 $1 / 2.822 = 0.354$。

如果误用了加偏置之后的分数（0.85 和 0.75），得到的就是 0.525 和 0.475，偏置就影响到输出了。

</details>

## 第十二步：一个专家装不下怎么办

训练时一批 token 有成千上万个，专家分散在很多张卡上。每张卡要事先留好显存、排好计算，就得先知道一个专家最多会收到几个 token。所以早期的做法是给每个专家规定一个**容量** $C$，一批里最多收 $C$ 个 token：

$$
C = c \times \frac{T \times k}{N}
$$

$T$ 是这一批的 token 数，$T \times k / N$ 就是平均负载，我们的例子里是 $4 \times 2 / 4 = 2$。$c$ 叫**容量因子**，意思是在平均之上留多少富余。

先取 $c = 1$，不留富余，$C = 2$。按句子里的先后，先到先得：

- 专家 1 有 4 个 token 想来：粮油、店收下，满了；「买了」和「小米」来晚了，被**丢弃**。
- 专家 2、专家 3 各来 2 个，正好放满。
- 专家 4 没人来，2 个位置空着。

丢弃的意思是：这个 token 在这一层少算一个专家。「小米」丢掉的正是份额 0.731 的专家 1，只剩专家 2 的那一份，输出从 $(0.785,\ 0.415)$ 变成 $0.269 \times (0.2,\ 1.0) = (0.054,\ 0.269)$。如果两个专家都满了，输出就是 0，这个 token 靠残差连接原样往下走。

把容量因子调大，丢得少了，空着的位置却多了：

| 容量因子 $c$ | 容量 $C$ | 位置一共 | 收下 | 丢弃 | 空着 |
| --- | --- | --- | --- | --- | --- |
| 1 | 2 | 8 | 6 | 2（25%） | 2（25%） |
| 1.5 | 3 | 12 | 7 | 1（12.5%） | 5（41.7%） |
| 2 | 4 | 16 | 8 | 0 | 8（50%） |

（丢弃的百分比以 8 份活为底，空着的百分比以位置总数为底。）空位也要占显存、也要跟着一起算，算出来的结果没有用。

真正的解法是上一步的调平。负载变成 2、2、2、2 之后，$c = 1$ 就够了，一个不丢，一个不空：

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="容量为 2 时丢两次，容量为 4 时空一半，负载调平之后容量 2 正好放满">
<text x="78.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">容量 2</text><rect x="7.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="24.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">粮油</text><rect x="7.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="24.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">店</text><rect x="7.0" y="89.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--warn);stroke-width:1.5"/><text x="24.0" y="107.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">买了</text><rect x="7.0" y="61.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--warn);stroke-width:1.5"/><text x="24.0" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">小米</text><text x="24.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="43.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="60.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">粮油</text><rect x="43.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="60.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">小米</text><text x="60.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="79.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="96.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">店</text><rect x="79.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="96.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">买了</text><text x="96.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="115.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><rect x="115.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><text x="132.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><line x1="3.0" y1="115.5" x2="153.0" y2="115.5" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="78.0" y="218.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">丢 2，空 2</text><text x="240.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">容量 4</text><rect x="169.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="186.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">粮油</text><rect x="169.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="186.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">店</text><rect x="169.0" y="89.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="186.0" y="107.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">买了</text><rect x="169.0" y="61.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="186.0" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">小米</text><text x="186.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="205.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="222.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">粮油</text><rect x="205.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="222.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">小米</text><rect x="205.0" y="89.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><rect x="205.0" y="61.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><text x="222.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="241.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="258.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">店</text><rect x="241.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="258.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">买了</text><rect x="241.0" y="89.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><rect x="241.0" y="61.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><text x="258.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="277.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><rect x="277.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><rect x="277.0" y="89.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><rect x="277.0" y="61.0" width="34.0" height="26.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 3"/><text x="294.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><line x1="165.0" y1="59.5" x2="315.0" y2="59.5" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="240.0" y="218.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">丢 0，空 8</text><text x="402.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">调平后，容量 2</text><rect x="331.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="348.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">粮油</text><rect x="331.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="348.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">小米</text><text x="348.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="367.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="384.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">粮油</text><rect x="367.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="384.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">小米</text><text x="384.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="403.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="420.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">店</text><rect x="403.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="420.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">买了</text><text x="420.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="439.0" y="145.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="456.0" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">店</text><rect x="439.0" y="117.0" width="34.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="456.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">买了</text><text x="456.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><line x1="327.0" y1="115.5" x2="477.0" y2="115.5" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="402.0" y="218.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">丢 0，空 0</text>
</svg>
<figcaption>图 9　每一列是一个专家，虚线是容量。蓝格子是收下的 token，橙框是放不下、被丢掉的，灰虚框是空着的位置。</figcaption>
</figure>

DeepSeek-V3 靠调平负载，训练和推理时都不丢 token。

## 第十三步：真实模型：总参数和激活参数

规则和第七步一样，只是数字变大。拿 Mixtral 8x7B 逐项算，数字都来自它公开的 config：32 层，向量长 4096，每层 8 个专家，每个 token 选 2 个。

**一个专家**是三个 $4096 \times 14336$ 的矩阵：

$$
3 \times 4096 \times 14336 = 176{,}160{,}768
$$

和第一步里 Llama-3-8B 的一个 MLP 一样大。

**所有专家**：$32 \times 8 \times 0.17616\text{B} = 45.097\text{B}$。

**其余部分**分三块，加起来是 1.6056B，约 1.606B：

- 注意力：每层和第一步里的 Llama-3-8B 一样大，$32 \times 41{,}943{,}040 = 1.3422\text{B}$；
- 词表嵌入和输出层：词表有 32000 个 token，两张表是 $2 \times 32000 \times 4096 = 0.2621\text{B}$；
- 路由器和归一化层（把向量的数调到合适大小的小部件，后面有一讲专门讲）：只有 0.0013B。

两部分加起来就是总参数：

$$
45.097\text{B} + 1.606\text{B} = 46.703\text{B}
$$

激活参数把「8 个专家」换成「2 个专家」，其余不变：

$$
32 \times 2 \times 0.17616\text{B} = 11.274\text{B}
$$

$$
11.274\text{B} + 1.606\text{B} = 12.880\text{B}
$$

取一位小数是 46.7B 和 12.9B，和 Mistral 公布的一样。

<details class="pause"><summary>停一下：名字里的 8x7B 为什么不等于 56B？如果 Mixtral 每个 token 只选 1 个专家，激活参数是多少？</summary>

因为只有 MLP 是 8 份，注意力、词表嵌入都只有一份，大家共用。

只选 1 个专家时：$32 \times 1 \times 0.17616\text{B} + 1.606\text{B} = 5.637\text{B} + 1.606\text{B} = 7.243\text{B}$，几乎就是 Mistral 7B 的大小（7.24B）。所以 8x7B 说的是「每一层有 8 个 7B 模型那样大的 MLP」，不是 8 个完整的 7B 模型。

</details>

DeepSeek-V3 的 61 层里，前 3 层还是普通 MLP，后 58 层是 MoE，每层 256 个专家，每个 token 选 8 个。它的一个专家是三个 $7168 \times 2048$ 的矩阵，$44{,}040{,}192$ 个参数，只有 Mixtral 的四分之一。

它的每一层还多放了 1 个**共享专家**：不经过路由器，每个 token 都要算。DeepSeekMoE 的论文提出这个设计，理由是有些知识所有 token 都用得上，与其让很多专家各学一份，不如单独放一个。我们的小例子里四个 token 都想去专家 1，就可以理解成这种情况。

专家的参数是（257 是 256 个路由专家加 1 个共享专家）：

$$
58 \times 257 \times 0.0440402\text{B} = 656.463\text{B}
$$

其余的注意力、前 3 层的 MLP、词表嵌入和输出层、路由器、归一化层，按 config 加起来是 14.563B，所以总参数是 $656.463\text{B} + 14.563\text{B} = 671.026\text{B}$。激活参数换个方向算更省事：用总参数减去没用到的专家。每层没用到 $256 - 8 = 248$ 个，58 层一共是：

$$
58 \times 248 \times 0.0440402\text{B} = 633.474\text{B}
$$

$$
671.026\text{B} - 633.474\text{B} = 37.552\text{B}
$$

DeepSeek 的论文写的是 37B，随权重发布的说明文件写得更细，是 36.6B，比这里少将近 1B。差的是输入的词表嵌入，$129280 \times 7168 = 0.927\text{B}$：查表只取其中一行，官方没有把整张表算进激活参数。扣掉它，$37.552\text{B} - 0.927\text{B} = 36.625\text{B}$，取一位小数正是 36.6B。DeepSeek-V4-Flash 用同样的办法算，结果是 13.8B，扣掉输入的词表嵌入 0.5B 是 13.3B，官方写 13B。

三个模型放在一起（总参数和激活参数按上面的办法从公开的 config 和权重文件算出）：

| 模型 | 发布 | 每层专家 | 每个 token 用 | 总参数 | 激活参数 | 官方写法 |
| --- | --- | --- | --- | --- | --- | --- |
| <span style="white-space:nowrap">Mixtral 8x7B</span> | <span style="white-space:nowrap">2023-12</span> | $8$ | $2$ | 46.7B | 12.9B | <span style="white-space:nowrap">46.7B / 12.9B</span> |
| <span style="white-space:nowrap">DeepSeek-V3</span> | <span style="white-space:nowrap">2024-12</span> | $256 + 1$ | $8 + 1$ | 671.0B | 37.6B | <span style="white-space:nowrap">671B / 37B</span> |
| <span style="white-space:nowrap">DeepSeek-V4-Flash</span> | <span style="white-space:nowrap">2026-04</span> | $256 + 1$ | $6 + 1$ | 284.3B | 13.8B | <span style="white-space:nowrap">284B / 13B</span> |

（「+ 1」是共享专家。）

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="三个 MoE 模型的总参数与激活参数，按同一比例尺">
<text x="10.0" y="26.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">Mixtral 8x7B</text><rect x="10.0" y="34.0" width="20.9" height="28.0" rx="3" style="fill:var(--line)"/><rect x="10.0" y="34.0" width="5.8" height="28.0" rx="3" style="fill:var(--accent)"/><text x="40.9" y="54.0" font-size="16" text-anchor="start" style="fill:var(--fg)">总 46.7B，激活 <tspan style="fill:var(--accent)" font-weight="600">12.9B</tspan></text><text x="10.0" y="98.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">DeepSeek-V3</text><rect x="10.0" y="106.0" width="300.0" height="28.0" rx="3" style="fill:var(--line)"/><rect x="10.0" y="106.0" width="16.8" height="28.0" rx="3" style="fill:var(--accent)"/><text x="320.0" y="126.0" font-size="16" text-anchor="start" style="fill:var(--fg)">总 671B，激活 <tspan style="fill:var(--accent)" font-weight="600">37.6B</tspan></text><text x="10.0" y="170.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">DeepSeek-V4-Flash</text><rect x="10.0" y="178.0" width="127.1" height="28.0" rx="3" style="fill:var(--line)"/><rect x="10.0" y="178.0" width="6.2" height="28.0" rx="3" style="fill:var(--accent)"/><text x="147.1" y="198.0" font-size="16" text-anchor="start" style="fill:var(--fg)">总 284B，激活 <tspan style="fill:var(--accent)" font-weight="600">13.8B</tspan></text>
</svg>
<figcaption>图 10　三个模型按同一把尺子画：整条是总参数，左端蓝色是激活参数。总参数最多差 14 倍，激活参数只差不到 3 倍。</figcaption>
</figure>

DeepSeek 用的是很多个小专家，这叫**细粒度专家**。好处是搭配方式多得多。拿 Mixtral 的配置做比方：8 个专家里选 2 个，只有 28 种选法；把每个专家切成 4 个小的，变成 32 个里选 8 个，专家的总参数和每个 token 用到的参数都不变，选法却有约 1052 万种。DeepSeek-V3 的 256 个里选 8 个，约有 $4.1 \times 10^{14}$ 种。搭配越多，不同的 token 越容易拿到适合自己的一组。

各家的路由器在细节上也不同。Mixtral 和我们的例子一样，取前 2 名再做 softmax。DeepSeek-V3 把每个分数单独过一次 sigmoid（把任何数压到 0 和 1 之间），选出 8 个之后，再除以它们的总和。DeepSeek-V4 的前 3 层干脆不打分，按 token 的编号用一个固定的规则指定专家。

## 第十四步：推理时，显存看总参数，读多少看 batch

推理服务那一讲算过三样东西：显存放不放得下、要做多少运算、每一步要读多少权重。MoE 对这三样的影响各不相同。

**显存看总参数。** 不知道下一个 token 会选谁，所以全部专家都得放在显存里。DeepSeek-V3 发布的权重是 FP8 格式，每个参数 1 字节，671B 个参数约 671 GB，按每张 80 GB 算，光放权重就要 9 张 H100。MoE 不省显存。

**运算看激活参数。** 每个参数乘一次、加一次，DeepSeek-V3 每个 token 约 $2 \times 37 \times 10^{9} = 74 \times 10^{9}$ 次运算，和一个 37B 的稠密模型差不多，是 671B 稠密模型的 1/18。

**每一步读多少权重，要看 batch。** 推理服务那一讲的结论是：稠密模型的权重大家共用，64 个人一起生成，权重也只读一遍。到了 MoE，这句话要改。

先用小例子数。只有「小米」一个 token 时，要读的是专家 1、2，一共 2 个。四个 token 一起算，粮油和小米要专家 1、2，店和买了要专家 1、3，合起来要读专家 1、2、3，一共 3 个。要读的是大家选中的专家的**并集**，人越多，并集越大。

一般地能算出来吗？假设每个 token 都是均匀随机地选 2 个，互不相关（真实的路由有偏好，并集会比这个小一些）。一起算的 token 有 $B$ 个（这里的 $B$ 是 batch 大小，不是「十亿」）。盯住一个专家：

- 一个 token 没选它的概率是 $(4 - 2)/4 = 1/2$；
- $B$ 个 token 都没选它的概率是 $(1/2)^B$；
- 至少有一个 token 选了它，也就是它要被读进来的概率，是 $1 - (1/2)^B$；
- 4 个专家加起来，平均要读 $4 \times \left[1 - (1/2)^B\right]$ 个。

代入检查：$B = 1$ 时是 $4 \times (1 - 0.5) = 2$ 个，对得上；$B = 4$ 时是 $4 \times (1 - 0.0625) = 3.75$ 个。把 4 换成 $N$，2 换成 $k$，平均要读的专家数就是：

$$
N\left[1 - \left(\frac{N - k}{N}\right)^{B}\right]
$$

代入 DeepSeek-V3 的 $N = 256$、$k = 8$，64 个 token 一起生成：

$$
256 \times \left[1 - \left(\frac{248}{256}\right)^{64}\right] \approx 222
$$

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="DeepSeek-V3 一层的 256 个路由专家，一个 token 用 8 个，64 个 token 合起来用 222 个">
<text x="14.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">1 个 token</text><text x="216.0" y="22.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">用到 8 个</text><rect x="14.0" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="52.1" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="204.5" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="77.5" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="14.0" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="128.3" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="166.4" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="153.7" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="90.2" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="26.7" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="39.4" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="52.1" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="64.8" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="77.5" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="90.2" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="102.9" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="115.6" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="128.3" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="141.0" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="153.7" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="166.4" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="179.1" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="191.8" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="204.5" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="14.0" y="250.0" width="16.0" height="16.0" rx="3" style="fill:var(--ok)"/><text x="38.0" y="264.0" font-size="16" text-anchor="start" style="fill:var(--ok)">共享专家，都要用</text><text x="264.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">64 个 token</text><text x="466.0" y="22.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">用到 222 个</text><rect x="264.0" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="378.3" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="429.1" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="34.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="391.0" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="441.8" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="46.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="340.2" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="59.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="365.6" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="72.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="264.0" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="276.7" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="416.4" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="84.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="97.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="264.0" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="110.2" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="302.1" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="327.5" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="122.9" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="365.6" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="378.3" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="135.6" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="148.3" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="314.8" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="403.7" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="416.4" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="161.0" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="302.1" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="340.2" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="441.8" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="173.7" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="264.0" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="289.4" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="327.5" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="340.2" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="352.9" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="391.0" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="186.4" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="352.9" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="403.7" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="199.1" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="276.7" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="327.5" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="340.2" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="352.9" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="378.3" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="454.5" y="211.8" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="276.7" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="289.4" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="302.1" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="314.8" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="327.5" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="340.2" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="352.9" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="365.6" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--line)"/><rect x="378.3" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="391.0" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="403.7" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="416.4" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="429.1" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="441.8" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="454.5" y="224.5" width="11.0" height="11.0" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="250.0" width="16.0" height="16.0" rx="3" style="fill:var(--ok)"/><text x="288.0" y="264.0" font-size="16" text-anchor="start" style="fill:var(--ok)">共享专家，都要用</text>
</svg>
<figcaption>图 11　DeepSeek-V3 的一层：每个小方块是一个路由专家，蓝色是被用到的。左边只有 1 个 token，右边是 64 个 token 各选 8 个，合起来几乎全亮（按均匀随机选抽样一次）。</figcaption>
</figure>

256 个专家要读 222 个，几乎是全部；而每个专家平均只分到 $64 \times 8 / 222 = 2.3$ 个 token，读进来一次，只用上两三回。

再算时间。假设 Mixtral 也用 FP8 存，每个参数 1 字节，一共 46.7 GB，一张 80 GB 的 H100 放得下。和它比的是一个 12.9B 的稠密模型，每个 token 的运算量一样。带宽 3.35 TB/s，先不算 KV cache：

| batch $B$ | 每层平均读几个专家 | Mixtral 读的权重 | Mixtral 读一遍 | 12.9B 稠密模型读一遍 |
| --- | --- | --- | --- | --- |
| 1 | 2.0 | 12.88 GB | 3.84 ms | 3.84 ms |
| 2 | 3.5 | 21.34 GB | 6.37 ms | 3.84 ms |
| 8 | 7.2 | 42.19 GB | 12.59 ms | 3.84 ms |
| 64 | 8.0 | 46.70 GB | 13.94 ms | 3.84 ms |

（以 $B = 8$ 为例：$8 \times (1 - 0.75^8) = 7.2$ 个专家，$32 \times 7.2 \times 0.17616 + 1.606 = 42.19$ GB，再除以 3.35 TB/s 是 12.59 ms。）

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="每一步要读的权重随 batch 变化：稠密模型不变，Mixtral 从 12.9 GB 涨到 46.7 GB">
<line x1="58.0" y1="206.0" x2="440.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="211.0" font-size="16" text-anchor="end" style="fill:var(--muted)">0</text><line x1="58.0" y1="136.0" x2="440.0" y2="136.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="141.0" font-size="16" text-anchor="end" style="fill:var(--muted)">20</text><line x1="58.0" y1="66.0" x2="440.0" y2="66.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="71.0" font-size="16" text-anchor="end" style="fill:var(--muted)">40</text><text x="10.0" y="22.0" font-size="16" text-anchor="start" style="fill:var(--muted)">GB</text><text x="58.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">1</text><text x="120.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><text x="182.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="244.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">8</text><text x="306.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">16</text><text x="368.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">32</text><text x="430.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">64</text><text x="244.0" y="254.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">batch（同时生成的 token 数）</text><polyline points="58.0,160.9 64.2,158.5 70.4,156.0 76.6,153.3 82.8,150.5 89.0,147.6 95.2,144.6 101.4,141.5 107.6,138.2 113.8,134.8 120.0,131.3 126.2,127.7 132.4,124.0 138.6,120.3 144.8,116.4 151.0,112.5 157.2,108.5 163.4,104.5 169.6,100.5 175.8,96.5 182.0,92.5 188.2,88.5 194.4,84.6 200.6,80.8 206.8,77.1 213.0,73.5 219.2,70.1 225.4,66.9 231.6,63.8 237.8,61.0 244.0,58.3 250.2,55.9 256.4,53.8 262.6,51.8 268.8,50.1 275.0,48.6 281.2,47.4 287.4,46.3 293.6,45.4 299.8,44.7 306.0,44.1 312.2,43.7 318.4,43.3 324.6,43.1 330.8,42.9 337.0,42.8 343.2,42.7 349.4,42.6 355.6,42.6 361.8,42.6 368.0,42.6 374.2,42.5 380.4,42.5 386.6,42.5 392.8,42.5 399.0,42.5 405.2,42.5 411.4,42.5 417.6,42.5 423.8,42.5 430.0,42.5" style="stroke:var(--accent);stroke-width:3;fill:none"/><line x1="58.0" y1="160.9" x2="430.0" y2="160.9" style="stroke:var(--muted);stroke-width:2.5;fill:none"/><circle cx="58.0" cy="160.9" r="5" style="fill:var(--accent)"/><circle cx="120.0" cy="131.3" r="5" style="fill:var(--accent)"/><circle cx="244.0" cy="58.3" r="5" style="fill:var(--accent)"/><circle cx="430.0" cy="42.5" r="5" style="fill:var(--accent)"/><text x="430.0" y="30.5" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">Mixtral 8x7B：46.7 GB</text><text x="430.0" y="182.9" font-size="16" text-anchor="end" style="fill:var(--muted)">12.9B 的稠密模型：一直是 12.9 GB</text>
</svg>
<figcaption>图 12　每一步要从显存读多少权重（FP8）。灰线是激活参数相同的稠密模型，batch 多大都读那么多；蓝线是 Mixtral，batch 到 8 左右就几乎要读全部专家。</figcaption>
</figure>

只有 1 个 token 时，MoE 和稠密模型读得一样多。从读取量看，这是它最划算的时候：只读 12.9B，背后却是一个总共有 46.7B 个参数的模型。batch 到 64，它读得像一个 46.7B 的模型，算得却像一个 12.9B 的模型。

这意味着什么？推理服务那一讲说，把 batch 加大，直到计算的时间追上读数据的时间，算力才用满。现在要读的数据变成 $46.7 / 12.9 = 3.6$ 倍，每个 token 的运算没变，所以 MoE 要攒到 3.6 倍大的 batch 才能追上。那一讲只看权重时，追上的位置在 batch 295 左右；换成 Mixtral，就推到了 $295 \times 46.7 / 12.9 \approx 1{,}070$。MoE 的服务因此更需要大 batch。

## 第十五步：专家分到不同的卡上

一张卡放不下全部专家，就把专家分开放：每张卡只放几个，token 送到它选中的专家所在的那张卡上，算完再送回来。这叫**专家并行**。每张卡只读自己那几个专家，还能把所有用户的 token 汇到一起，让每个专家一次多处理几个。

负载均衡在这里再次变得要紧。两张卡，卡 A 放专家 1、2，卡 B 放专家 3、4，用我们的四个 token：

- 调平之前，负载是 4、2、2、0。卡 A 有 $4 + 2 = 6$ 份活，卡 B 有 $2 + 0 = 2$ 份。下一层要等这一层全部算完，所以要等 6 份活的时间，卡 B 有一大半时间闲着。
- 调平之后，负载是 2、2、2、2，两张卡各 4 份，只要等 4 份的时间。

训练完之后，参数和偏置都固定了，用户的问题却可能让某个专家突然变热。这时不改路由也有办法：把热门专家多复制一份。把专家 1 在两张卡上各放一份，4 份活一边一半，卡 A 变成 $2 + 2 = 4$ 份，卡 B 变成 $2 + 2 + 0 = 4$ 份，又平了。代价是多占一个专家的显存。

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="两张卡分着放四个专家时，每张卡要算几份，一层要等最慢的那张卡">
<text x="8.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">调平前</text><text x="472.0" y="20.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">要等 6 份</text><text x="50.0" y="49.0" font-size="16" text-anchor="end" style="fill:var(--muted)">卡 A</text><rect x="62.0" y="30.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="89.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="120.0" y="30.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="147.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="178.0" y="30.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="205.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="236.0" y="30.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="263.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="294.0" y="30.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn)"/><text x="321.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 2</text><rect x="352.0" y="30.0" width="54.0" height="26.0" rx="3" style="fill:var(--warn)"/><text x="379.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 2</text><text x="50.0" y="81.0" font-size="16" text-anchor="end" style="fill:var(--muted)">卡 B</text><rect x="62.0" y="62.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="89.0" y="81.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 3</text><rect x="120.0" y="62.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="147.0" y="81.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 3</text><line x1="410.0" y1="26.0" x2="410.0" y2="94.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:4 3;fill:none"/><text x="8.0" y="120.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">用偏置调平后</text><text x="472.0" y="120.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">要等 4 份</text><text x="50.0" y="149.0" font-size="16" text-anchor="end" style="fill:var(--muted)">卡 A</text><rect x="62.0" y="130.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="89.0" y="149.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="120.0" y="130.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="147.0" y="149.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="178.0" y="130.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="205.0" y="149.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 2</text><rect x="236.0" y="130.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="263.0" y="149.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 2</text><text x="50.0" y="181.0" font-size="16" text-anchor="end" style="fill:var(--muted)">卡 B</text><rect x="62.0" y="162.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="89.0" y="181.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 3</text><rect x="120.0" y="162.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="147.0" y="181.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 3</text><rect x="178.0" y="162.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="205.0" y="181.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 4</text><rect x="236.0" y="162.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="263.0" y="181.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 4</text><line x1="294.0" y1="126.0" x2="294.0" y2="194.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:4 3;fill:none"/><text x="8.0" y="220.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">不调偏置，专家 1 两张卡各放一份</text><text x="472.0" y="220.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">要等 4 份</text><text x="50.0" y="249.0" font-size="16" text-anchor="end" style="fill:var(--muted)">卡 A</text><rect x="62.0" y="230.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="89.0" y="249.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="120.0" y="230.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="147.0" y="249.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="178.0" y="230.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="205.0" y="249.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 2</text><rect x="236.0" y="230.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="263.0" y="249.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 2</text><text x="50.0" y="281.0" font-size="16" text-anchor="end" style="fill:var(--muted)">卡 B</text><rect x="62.0" y="262.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="89.0" y="281.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="120.0" y="262.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="147.0" y="281.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 1</text><rect x="178.0" y="262.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="205.0" y="281.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 3</text><rect x="236.0" y="262.0" width="54.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="263.0" y="281.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">专家 3</text><line x1="294.0" y1="226.0" x2="294.0" y2="294.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:4 3;fill:none"/>
</svg>
<figcaption>图 13　卡 A 放专家 1、2，卡 B 放专家 3、4，第三组里专家 1 两张卡都有。每个方块是一份「一个 token 过一个专家」的计算，橙色是超出平均 4 份的部分。竖虚线是这一层算完的时刻，由排得最长的那张卡决定。</figcaption>
</figure>

<details class="pause"><summary>停一下：不调偏置、也不复制专家，只把四个专家重新摆放，能不能让两张卡各算 4 份？</summary>

能。负载是 4、2、2、0，专家 1 一个就有 4 份，让它单独占卡 A；专家 2、3、4 放卡 B，$2 + 2 + 0 = 4$ 份。

问题是热门的专家会随着用户的问题变。明天如果换成专家 2 最忙，又得重新搬一遍，而搬一个专家，就是搬几千万到上亿个参数。

</details>

DeepSeek-V3 的线上部署用的就是复制的办法。生成阶段最少用 320 张卡一起服务，每一层里每张卡只放一个专家：256 张放 256 个路由专家，剩下 $320 - 256 = 64$ 张放共享专家和热门专家的副本。哪些专家算热门，按线上统计到的负载每隔一段时间更新一次，论文举的例子是 10 min。

token 在卡之间送来送去也要花时间，图里没有算。所以专家并行要靠高速互连，还要把传输和计算交错起来做。

## 实验里讲了什么

0. **路由器。** 用本文的 4 个 token 和 4 个专家，拖「像手机」「像粮食」两个滑块改 $x$，看它会改选谁、$y$ 变成多少；也可以换成 10 个 token、8 个专家和随机的路由器。
1. **负载均衡。** 先把第十一步的偏置一步一步走一遍；再在浏览器里真实训练 300 步，比较只有任务损失、加辅助损失、偏置调节三种做法。
2. **容量因子。** 先用本文的格子看丢几个、空几个；再用上千个 token 做随机模拟，看丢弃率随容量因子怎么降。
3. **总参数和激活参数。** Mixtral 8x7B、DeepSeek-V3、DeepSeek-V4-Flash 按公开参数逐项算，每一项都能改。
4. **稠密模型和 MoE。** 同样的激活参数，比显存、运算和每一步读的权重，batch 从 1 到 1024。
5. **训练一个小 MoE。** 4 个线性专家拟合一条四段折线，看它们怎么自己分工，关掉辅助损失后又怎么塌缩。
6. **专家放哪张卡。** 把四个专家在两张卡之间挪来挪去，看一层要等多久。

## 和前后两讲的关系

MLP 那一讲说 MLP 占了一层的大部分参数，这一讲把它换成了很多个专家。推理服务能把算力用起来，靠的是很多人共用一次权重读取；到了 MoE，batch 越大，要读的专家也越多，共用没有那么彻底，所以要更大的 batch，还要把专家分到很多张卡上。上一讲看到分数会有一点点晃动，这里又多了一处「取前几名」：专家的分数咬得很近时，也可能换掉一个。

到这里，一个训练好的模型怎么运行就讲完了：怎么切 token、怎么算注意力和 MLP、怎么存 KV cache、怎么压权重、怎么同时服务很多人、怎么只用一部分参数。可是 $W_Q$、$W_{\text{up}}$、$W_g$ 这些矩阵里的数是哪来的，一直只说了一句「一点点调出来的」。下一讲梯度下降就讲怎么调。

## 延伸阅读

- Noam Shazeer et al., *Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer* (2017)
- Dmitry Lepikhin et al., *GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding* (2020)
- William Fedus, Barret Zoph, Noam Shazeer, *Switch Transformers* (2021)，辅助损失与容量因子
- Albert Q. Jiang et al., *Mixtral of Experts* (2024)
- Damai Dai et al., *DeepSeekMoE* (2024)，细粒度专家与共享专家
- DeepSeek-AI, *DeepSeek-V3 Technical Report* (2024)，偏置调节与专家并行
- DeepSeek-AI, *DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence* (2026)
