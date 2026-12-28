---
title: "残差连接为什么必不可少：深网络是怎么训得动的"
description: "用一个每层只有一个数的小网络，手算信号一层层乘下去还剩多少：3 层剩八分之一，100 层什么都不剩。再加上一个加号，把连乘展开，看见那条永远是 1 的直达通路。然后讲修正量为什么要小、「什么都不做」为什么从最难变成最容易、信息为什么不会丢，最后到真实的 100 层网络、ResNet 论文和 Transformer 的残差流。六个实验。"
pubDate: 2026-10-16
updatedDate: 2026-12-28
tags: ["训练", "残差连接", "梯度消失", "ResNet", "Transformer"]
lab: /labs/residual-connection/
series: ai-mastery
order: 25
---

<!-- 本文由 labs-src/residual-connection/toy.py 从 article.src.md 生成，图和数字都由脚本算出（真实网络的数字来自 real.json）。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

网络的一层，本来是读进一个向量，算出一个新向量，把旧的换掉。残差连接只加一个加号：算出来的东西不替换旧向量，而是**加**到旧向量上。

$$
y = x + F(x)
$$

$x$ 是这一层的输入，$F(x)$ 是这一层算出来的东西，叫**修正量**，$y$ 是这一层的输出。有了这个加号，上百层的网络才训得动，今天的大模型每一层都靠它。注意力和 MLP 那两讲里「加回原来的向量」那一步，就是残差连接。这一讲用一个每层只有一个数的小网络，把「少了它为什么训不动」一步步算出来。

## 先看一件怪事：加了层，反而学得更差

网络越深，能表达的东西越复杂。就算新加的层没什么用，深网络也不该比浅网络差。道理很简单：把一个训好的 20 层网络拿来，后面再接 36 层，只要这 36 层什么都不做，把收到的向量原样往下传，这个 56 层的网络就和 20 层的一样好。

2015 年，何恺明等人在 ResNet 论文里真的做了这个对比。两个没有残差连接的网络，一个 20 层，一个 56 层，都在图片分类数据集 CIFAR-10 上训练。结果 56 层的**训练误差**比 20 层的还高。

注意是训练误差。上一讲说过，过拟合的样子是训练误差低、验证误差高。这里连训练数据都没学好，所以不是过拟合。那个「后 36 层什么都不做」的好答案明明存在，梯度下降却走不到。论文把这个现象叫**退化**（degradation）。

没有残差连接、每层都把向量整个换掉的网络，下面叫**普通网络**；有残差连接的叫**残差网络**。

## 第一步：每层只有一个数的网络

真实的网络每层处理一个几千个数的向量。先缩到最小：每层只有一个数，记作 $h$。网络的输入 $x$ 就是最开始的 $h$。

普通网络的一层，拿到上一层的 $h$，乘一个权重 $w$，加一个偏置 $b$，得到新的 $h$（和 MLP 那一讲的神经元一样）：

$$
h_{\text{新}} = w\,h + b
$$

残差网络的一层，算的东西完全一样，只是算完不替换，加回原来的 $h$ 上：

$$
h_{\text{新}} = h + (w\,h + b)
$$

这一讲里，每一层都取 $w = 0.5$，$b = 0.5$，输入取 $x = 1$。两种层各过一次：

$$
\begin{aligned}
\text{普通：}\quad & 0.5 \times 1 + 0.5 = 1 \\
\text{残差：}\quad & 1 + (0.5 \times 1 + 0.5) = 2
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 274" role="img" aria-label="普通层把旧的数换掉，残差层把算出来的数加回旧的数上">
<text x="95.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">普通层</text><rect x="50.0" y="36.0" width="90.0" height="30.0" rx="7" style="fill:var(--paper);stroke:var(--line);stroke-width:1.5"/><text x="95.0" y="57.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan> = 1</text><line x1="95.0" y1="66.0" x2="95.0" y2="93.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M95.0 102.0 L90.9 92.9 L99.1 92.9 z" style="fill:var(--muted)"/><rect x="35.0" y="104.0" width="120.0" height="36.0" rx="7" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.5"/><text x="95.0" y="127.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5 <tspan font-style="italic">h</tspan> + 0.5</text><line x1="95.0" y1="140.0" x2="95.0" y2="196.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M95.0 206.0 L90.5 196.0 L99.5 196.0 z" style="fill:var(--warn)"/><rect x="35.0" y="208.0" width="120.0" height="30.0" rx="7" style="fill:var(--paper);stroke:var(--warn);stroke-width:1.5"/><text x="95.0" y="229.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">新的 <tspan font-style="italic">h</tspan> = 1</text><text x="95.0" y="262.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">旧的被换掉</text><text x="325.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">残差层</text><line x1="250.0" y1="82.0" x2="392.0" y2="82.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><line x1="391.0" y1="82.0" x2="391.0" y2="93.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M391.0 102.0 L386.9 92.9 L395.1 92.9 z" style="fill:var(--muted)"/><line x1="250.0" y1="66.0" x2="250.0" y2="150.0" style="stroke:var(--accent);stroke-width:5;fill:none"/><line x1="250.0" y1="140.0" x2="250.0" y2="148.0" style="stroke:var(--accent);stroke-width:5;fill:none"/><path d="M250.0 160.0 L244.7 148.1 L255.3 148.1 z" style="fill:var(--accent)"/><rect x="205.0" y="36.0" width="90.0" height="30.0" rx="7" style="fill:var(--paper);stroke:var(--line);stroke-width:1.5"/><text x="250.0" y="57.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan> = 1</text><rect x="331.0" y="104.0" width="120.0" height="36.0" rx="7" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.5"/><text x="391.0" y="127.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5 <tspan font-style="italic">h</tspan> + 0.5</text><line x1="391.0" y1="140.0" x2="391.0" y2="174.0" style="stroke:var(--ok);stroke-width:3;fill:none"/><line x1="392.0" y1="174.0" x2="276.0" y2="174.0" style="stroke:var(--ok);stroke-width:3;fill:none"/><path d="M266.0 174.0 L276.0 169.5 L276.0 178.5 z" style="fill:var(--ok)"/><text x="328.0" y="165.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">修正量 1</text><circle cx="250" cy="174" r="13" style="fill:var(--paper);stroke:var(--accent);stroke-width:2.5"/><line x1="243.0" y1="174.0" x2="257.0" y2="174.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><line x1="250.0" y1="167.0" x2="250.0" y2="181.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><line x1="250.0" y1="187.0" x2="250.0" y2="197.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M250.0 207.0 L245.5 197.0 L254.5 197.0 z" style="fill:var(--accent)"/><rect x="175.0" y="208.0" width="150.0" height="30.0" rx="7" style="fill:var(--paper);stroke:var(--accent);stroke-width:1.5"/><text x="250.0" y="229.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">新的 <tspan font-style="italic">h</tspan> = 1 + 1 = 2</text><text x="236.0" y="118.0" font-size="16" text-anchor="end" style="fill:var(--accent)">主干</text><text x="325.0" y="262.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">旧的还在，再加上修正量</text>
</svg>
<figcaption>图 1　同一个 <i>h</i> = 1 各过一层。普通层只有一条路，旧的 <i>h</i> 被换掉；残差层多了一条蓝色的主干，旧的 <i>h</i> 沿主干直接下来，绿色的修正量加上去。</figcaption>
</figure>

两种层的参数一样多，都是 $w$ 和 $b$ 两个，只差一个加号。从旧的 $h$ 直通到新的 $h$ 的那条路，叫**主干**；算修正量的那条路，叫**分支**。

（真实的层里还有一道 ReLU，把负数变成 0、正数不动。前六步里的 $h$ 都是正的，过不过 ReLU 都一样；第七步只看放大缩小的倍数。所以先不写它，第八步再放回来。）

## 第二步：把输入挪一点点，看传到最后还剩多少

梯度下降调参数，靠的是一个问题：<b>把这个数挪一点点，损失会变多少？</b>如果网络前面的数挪了一点，传到最后几乎看不出变化，梯度下降就不知道该拿它怎么办。所以先看一件事：前面挪一点，传到最后还剩多少。

三层普通网络，输入 $x = 1$。每一层都是 $0.5 \times 1 + 0.5 = 1$，所以三层的 $h$ 都是 1。

现在把输入挪到 1.1，一层一层算：

$$
\begin{aligned}
\text{第 1 层：}\quad & 0.5 \times 1.1 + 0.5 = 1.05 \\
\text{第 2 层：}\quad & 0.5 \times 1.05 + 0.5 = 1.025 \\
\text{第 3 层：}\quad & 0.5 \times 1.025 + 0.5 = 1.0125
\end{aligned}
$$

和原来的 1 比，输入多了 0.1，第 1 层多了 0.05，第 2 层多了 0.025，第 3 层只多了 0.0125。

<figure class="fig">
<svg viewBox="0 0 480 260" role="img" aria-label="普通网络：输入多 0.1，三层之后只多 0.0125">
<text x="140.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">输入</text><text x="240.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 1 层</text><text x="340.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 2 层</text><text x="440.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 3 层</text><text x="6.0" y="52.0" font-size="16" text-anchor="start" style="fill:var(--fg)">原来</text><text x="6.0" y="80.0" font-size="16" text-anchor="start" style="fill:var(--fg)">挪动后</text><text x="6.0" y="246.0" font-size="16" text-anchor="start" style="fill:var(--fg)">变化</text><text x="140.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="140.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.1</text><rect x="118.0" y="127.0" width="44.0" height="125.0" rx="0.0" style="fill:var(--warn)"/><text x="140.0" y="119.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.1</text><text x="240.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="240.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.05</text><rect x="218.0" y="189.5" width="44.0" height="62.5" rx="0.0" style="fill:var(--warn)"/><text x="240.0" y="181.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.05</text><text x="190.0" y="246.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×0.5</text><text x="340.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="340.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.025</text><rect x="318.0" y="220.8" width="44.0" height="31.2" rx="0.0" style="fill:var(--warn)"/><text x="340.0" y="212.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.025</text><text x="290.0" y="246.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×0.5</text><text x="440.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="440.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.0125</text><rect x="418.0" y="236.4" width="44.0" height="15.6" rx="0.0" style="fill:var(--warn)"/><text x="440.0" y="228.4" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.0125</text><text x="390.0" y="246.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×0.5</text><line x1="100.0" y1="252.0" x2="474.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
</svg>
<figcaption>图 2　三层普通网络。柱子是「挪动后 − 原来」，每过一层矮一半，三层之后只剩 0.0125。</figcaption>
</figure>

为什么每过一层正好减半？挪动前后都加了同一个 $b$，相减就抵消了，剩下的是 $w$ 乘上「输入变了多少」：

$$
\begin{aligned}
&(0.5 \times 1.1 + 0.5) - (0.5 \times 1 + 0.5) \\
&\quad = 0.5 \times (1.1 - 1) = 0.5 \times 0.1
\end{aligned}
$$

「输出变了多少 ÷ 输入变了多少」，就是这一层的**导数**。普通层的导数是 $w = 0.5$。三层连起来，是三个导数相乘：

$$
\frac{ 0.0125 }{0.1} = 0.125 = 0.5 \times 0.5 \times 0.5
$$

这个规律不只对小例子成立：<b>一层套一层的网络，从头到尾的导数，等于每一层导数的连乘。</b>它叫链式法则，下一讲反向传播会完整地讲，这一讲只用到「连乘」两个字。

<details class="pause"><summary>停一下：如果第 2 层的权重是 0，另外两层还是 0.5，输入挪 0.1，最后变多少？</summary>

三个导数是 $0.5$、$0$、$0.5$，乘起来是 $0.5 \times 0 \times 0.5 = 0$，最后一点不变。连乘里只要有一个 0，前面的所有变化就都被挡住了，后面的层再好也没用。

</details>

## 第三步：层数一多，连乘就失控

层数往上加，每层还是乘 0.5：

| 层数 | 传到最后剩多少倍 |
| --- | --- |
| 3 | $0.5^{3} = 0.125$ |
| 10 | $0.5^{10} \approx 0.000977$，约千分之一 |
| 30 | $0.5^{30} \approx 9.3 \times 10^{-10}$，约十亿分之一 |
| 100 | $0.5^{100} \approx 7.9 \times 10^{-31}$ |

是不是因为 0.5 太小了？换成每层乘 0.9，10 层还剩 $0.9^{10} \approx 0.349$，看着不错，可是 100 层只剩 $0.9^{100} \approx 2.7 \times 10^{-5}$。

那就让它大于 1？每层乘 1.1，100 层是 $1.1^{100} \approx 13781$ 倍；每层乘 1.5，是 $1.5^{100} \approx 4.1 \times 10^{17}$ 倍，输入动一点点，输出就变得大到没法用。

<figure class="fig">
<svg viewBox="0 0 480 310" role="img" aria-label="每层乘 0.5、0.9、1、1.1、1.5，连乘 100 层">
<line x1="52.0" y1="269.5" x2="424.0" y2="269.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="274.5" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−30</tspan></text><line x1="52.0" y1="216.9" x2="424.0" y2="216.9" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="221.9" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−20</tspan></text><line x1="52.0" y1="164.4" x2="424.0" y2="164.4" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="169.4" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−10</tspan></text><line x1="52.0" y1="111.8" x2="424.0" y2="111.8" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="116.8" font-size="16" text-anchor="end" style="fill:var(--muted)">1</text><line x1="52.0" y1="59.3" x2="424.0" y2="59.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="64.3" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">10</tspan></text><text x="52.0" y="301.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="238.0" y="301.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">50</text><text x="424.0" y="301.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">100</text><text x="331.0" y="301.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">层数</text><path d="M52.0 111.8 L424.0 19.3" style="stroke:var(--muted);stroke-width:2;fill:none"/><text x="431.0" y="24.3" font-size="16" text-anchor="start" style="fill:var(--muted)">×1.5</text><path d="M52.0 111.8 L424.0 90.1" style="stroke:var(--muted);stroke-width:2;fill:none"/><text x="431.0" y="95.1" font-size="16" text-anchor="start" style="fill:var(--muted)">×1.1</text><path d="M52.0 111.8 L424.0 111.8" style="stroke:var(--accent);stroke-width:3;fill:none"/><text x="431.0" y="116.8" font-size="16" text-anchor="start" style="fill:var(--accent)">×1</text><path d="M52.0 111.8 L424.0 135.9" style="stroke:var(--muted);stroke-width:2;fill:none"/><text x="431.0" y="140.9" font-size="16" text-anchor="start" style="fill:var(--muted)">×0.9</text><path d="M52.0 111.8 L424.0 270.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="431.0" y="275.0" font-size="16" text-anchor="start" style="fill:var(--warn)">×0.5</text>
</svg>
<figcaption>图 3　每层乘同一个数，100 层以后变成多少（纵轴每一格差 100 亿倍）。只有每层正好乘 1 的那条蓝线是平的。</figcaption>
</figure>

小于 1 的连乘，结果趋向 0，叫**梯度消失**；大于 1 的连乘，结果趋向无穷，叫**梯度爆炸**。名字里有「梯度」，是因为损失对前面那些参数的导数里就含着这串连乘，第四步会算给你看。只有每层的导数都贴着 1，信号才能走完 100 层。普通网络的导数是 $w$，而 $w$ 会随着训练变来变去，没有任何东西保证它们乘起来还在 1 附近。

## 第四步：于是前面的层学不动

前两步挪的是输入，训练调的却是权重。看看三层普通网络的三个权重各自收到多大的梯度。它们现在都是 0.5，分开记作 $w_1$、$w_2$、$w_3$。

给网络一个任务：输入 $x = 1$ 时，希望输出 $y = 2$。现在的输出是 $\hat y = 1$，损失是误差的平方：

$$
L = (\hat y - y)^2 = (1 - 2)^2 = 1
$$

梯度下降那一讲求过这种平方的导数，损失对输出的导数是

$$
\frac{\partial L}{\partial \hat y} = 2(\hat y - y) = 2 \times (1 - 2) = -2
$$

用「挪一点点」核对：$\hat y$ 从 1 挪到 1.01，损失变成 $(1.01 - 2)^2 = 0.9801$，少了 0.0199，除以 0.01 是 $-1.99$，和 $-2$ 差不多。

三层的 $h$ 依次记作 $h_1$、$h_2$、$h_3$，现在都是 1，$h_3$ 就是输出 $\hat y$。

接着看每个权重挪一点，输出变多少。

**第 3 层的 $w_3$。** 输出是 $\hat y = w_3 h_2 + b$，$h_2 = 1$ 是第 2 层交过来的数。$w_3$ 多 0.1，输出就多 $0.1 \times h_2 = 0.1$，导数是 $0.1 \div 0.1 = 1$。乘上损失对输出的导数 $-2$，梯度是 $-2 \times 1 = -2$。

**第 2 层的 $w_2$。** $h_2 = w_2 h_1 + b$，$w_2$ 多 0.1，$h_2$ 就多 $0.1 \times h_1 = 0.1$。这 0.1 还要再过第 3 层，乘 0.5，输出只多 0.05，导数是 $0.05 \div 0.1 = 0.5$。梯度是 $-2 \times 0.5 = -1$。

**第 1 层的 $w_1$。** $h_1 = w_1 x + b$，$w_1$ 多 0.1，$h_1$ 就多 $0.1 \times x = 0.1$。它要过第 2、3 两层，乘两次 0.5，输出只多 0.025，导数是 0.25。梯度是 $-2 \times 0.25 = -0.5$。

把三行连起来，从损失往回看：开头是 $-2$，每退回一层，就乘一次那一层的导数。所以第二步里从前往后的连乘，倒过来就是梯度从后往前传时打的折，两者是同一个乘积。

梯度下降的更新是「减去学习率乘梯度」，学习率取 0.1：

| 权重 | 梯度 | 走一步 | 动了多少 |
| --- | --- | --- | --- |
| $w_3$ | $-2$ | $0.5 - 0.1 \times (-2) = 0.7$ | $0.2$ |
| $w_2$ | $-1$ | $0.5 - 0.1 \times (-1) = 0.6$ | $0.1$ |
| $w_1$ | $-0.5$ | $0.5 - 0.1 \times (-0.5) = 0.55$ | $0.05$ |

越靠前的层，动得越少。三层还只差 4 倍。换成 10 层，第 1 层的梯度要乘九次 0.5，大小是 $2 \times 0.5^{9} \approx 0.0039$，一步只动 0.00039。

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="10 层普通网络里每一层权重的梯度大小">
<rect x="34.0" y="205.7" width="28.0" height="1.0" rx="0.5" style="fill:var(--warn)"/><text x="48.0" y="198.7" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.004</text><text x="48.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">1</tspan></text><rect x="78.0" y="205.3" width="28.0" height="1.0" rx="0.5" style="fill:var(--warn)"/><text x="92.0" y="198.3" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.008</text><text x="92.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">2</tspan></text><rect x="122.0" y="204.7" width="28.0" height="1.3" rx="0.7" style="fill:var(--warn)"/><text x="136.0" y="197.7" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.016</text><text x="136.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">3</tspan></text><rect x="166.0" y="203.4" width="28.0" height="2.6" rx="1.3" style="fill:var(--warn)"/><text x="180.0" y="196.4" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.03</text><text x="180.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">4</tspan></text><rect x="210.0" y="200.8" width="28.0" height="5.2" rx="2.6" style="fill:var(--warn)"/><text x="224.0" y="193.8" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.06</text><text x="224.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">5</tspan></text><rect x="254.0" y="195.5" width="28.0" height="10.5" rx="3.0" style="fill:var(--warn)"/><text x="268.0" y="188.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.125</text><text x="268.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">6</tspan></text><rect x="298.0" y="185.0" width="28.0" height="21.0" rx="3.0" style="fill:var(--warn)"/><text x="312.0" y="178.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.25</text><text x="312.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">7</tspan></text><rect x="342.0" y="164.0" width="28.0" height="42.0" rx="3.0" style="fill:var(--warn)"/><text x="356.0" y="157.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.5</text><text x="356.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">8</tspan></text><rect x="386.0" y="122.0" width="28.0" height="84.0" rx="3.0" style="fill:var(--warn)"/><text x="400.0" y="115.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1</text><text x="400.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">9</tspan></text><rect x="430.0" y="38.0" width="28.0" height="168.0" rx="3.0" style="fill:var(--warn)"/><text x="444.0" y="31.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">2</text><text x="444.0" y="228.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">10</tspan></text><line x1="20.0" y1="206.0" x2="472.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
</svg>
<figcaption>图 4　10 层普通网络，每个权重收到的梯度大小（负号没画）。看左边：前五个权重的柱子几乎贴着横轴。</figcaption>
</figure>

换成 100 层，第 1 层的梯度大小是 $2 \times 0.5^{99} \approx 3.2 \times 10^{-30}$，一步该动 $3.2 \times 10^{-31}$。32 位浮点数里，0.5 往上能表示的下一个数是 $0.5 + 0.00000006$，这么小的改动加上去，等于没加。前面的层就停在随机的初始值上，永远学不动。

## 第五步：加上那个加号

现在换成三层残差网络，$w$、$b$ 一个不改，还是 0.5。输入 $x = 1$，三层依次是：

$$
\begin{aligned}
h_1 &= 1 + (0.5 \times 1 + 0.5) = 2 \\
h_2 &= 2 + (0.5 \times 2 + 0.5) = 3.5 \\
h_3 &= 3.5 + (0.5 \times 3.5 + 0.5) = 5.75
\end{aligned}
$$

把输入挪到 1.1，再算一遍。每层先算修正量 $0.5 h + 0.5$，三层依次是 1.05、1.575、2.3625，再加回 $h$ 上：

$$
\begin{aligned}
1.1 + 1.05 &= 2.15 \\
2.15 + 1.575 &= 3.725 \\
3.725 + 2.3625 &= 6.0875
\end{aligned}
$$

和原来的 2、3.5、5.75 比，依次多了 0.15、0.225、0.3375。

<figure class="fig">
<svg viewBox="0 0 480 290" role="img" aria-label="残差网络：输入多 0.1，三层之后多 0.3375">
<text x="140.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">输入</text><text x="240.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 1 层</text><text x="340.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 2 层</text><text x="440.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第 3 层</text><text x="6.0" y="52.0" font-size="16" text-anchor="start" style="fill:var(--fg)">原来</text><text x="6.0" y="80.0" font-size="16" text-anchor="start" style="fill:var(--fg)">挪动后</text><text x="6.0" y="276.0" font-size="16" text-anchor="start" style="fill:var(--fg)">变化</text><text x="140.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="140.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1.1</text><rect x="118.0" y="235.0" width="44.0" height="47.0" rx="0.0" style="fill:var(--accent)"/><text x="140.0" y="227.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">0.1</text><text x="240.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><text x="240.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2.15</text><rect x="218.0" y="235.0" width="44.0" height="47.0" rx="0.0" style="fill:var(--accent)"/><rect x="218.0" y="211.5" width="44.0" height="23.5" rx="0.0" style="fill:var(--ok)"/><text x="240.0" y="203.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">0.15</text><text x="190.0" y="276.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×1.5</text><text x="340.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3.5</text><text x="340.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3.725</text><rect x="318.0" y="211.5" width="44.0" height="70.5" rx="0.0" style="fill:var(--accent)"/><rect x="318.0" y="176.2" width="44.0" height="35.3" rx="0.0" style="fill:var(--ok)"/><text x="340.0" y="168.2" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">0.225</text><text x="290.0" y="276.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×1.5</text><text x="440.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">5.75</text><text x="440.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">6.0875</text><rect x="418.0" y="176.2" width="44.0" height="105.8" rx="0.0" style="fill:var(--accent)"/><rect x="418.0" y="123.4" width="44.0" height="52.9" rx="0.0" style="fill:var(--ok)"/><text x="440.0" y="115.4" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">0.3375</text><text x="390.0" y="276.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">×1.5</text><line x1="100.0" y1="282.0" x2="474.0" y2="282.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
</svg>
<figcaption>图 5　三层残差网络，<i>w</i>、<i>b</i> 和图 2 一样。蓝色是主干原样带下来的变化，绿色是这一层的修正量新加的变化。</figcaption>
</figure>

这次变化没有缩小，每过一层变成 1.5 倍。1.5 是从哪来的？看第 1 层，输入多了 0.1：

- 主干把旧的 $h$ 原样送下来，所以这 0.1 也原样到了，贡献 $1 \times 0.1 = 0.1$。
- 分支算的是 $0.5 h + 0.5$，贡献 $0.5 \times 0.1 = 0.05$。

加起来是 0.15，正好是 0.1 的 $1 + 0.5$ 倍。写成一般的式子：残差层是 $y = x + F(x)$，$x$ 对自己的导数是 1，$F(x)$ 的导数记作 $F'(x)$，所以

$$
\frac{\partial y}{\partial x} = 1 + F'(x)
$$

**普通层的导数只有 $F'(x)$，残差层多了前面那个 1，它来自主干。**

再看训练最关心的第 1 层权重 $w_1$。它多 0.1，$h_1$ 多 0.1，后面还要过两层。普通网络里乘两次 0.5，传到输出只剩 $0.1 \times 0.5 \times 0.5 = 0.025$；残差网络里乘两次 1.5，是 $0.1 \times 1.5 \times 1.5 = 0.225$。前面的层又能影响输出了，也就收得到梯度。

## 第六步：把连乘展开，看见那条直达通路

每层多一个 1，连乘起来会怎样？先看两层，两层的权重分开记作 $w_1$、$w_2$：

$$
(1 + w_1)(1 + w_2)
$$

把第一个括号拆开，1 和 $w_1$ 分别去乘第二个括号：

$$
\begin{aligned}
&= 1 \times (1 + w_2) + w_1 \times (1 + w_2) \\
&= 1 + w_2 + w_1 + w_1 w_2
\end{aligned}
$$

代入 $w_1 = w_2 = 0.5$：$1 + 0.5 + 0.5 + 0.25 = 2.25$，和 $1.5 \times 1.5$ 一样。

这四项各有来历。每一层都有两条路可选：走主干乘 1，走分支乘 $w$。两层就有 $2 \times 2 = 4$ 种走法，每种走法的贡献正好是其中一项：

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="两层残差网络的四条通路">
<line x1="20.0" y1="62.0" x2="290.0" y2="62.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="64.0" y="20.0" width="56.0" height="26.0" rx="7" style="fill:var(--paper);stroke:var(--line);stroke-width:1.5"/><text x="92.0" y="38.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 1 层</text><rect x="180.0" y="20.0" width="56.0" height="26.0" rx="7" style="fill:var(--paper);stroke:var(--line);stroke-width:1.5"/><text x="208.0" y="38.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 2 层</text><path d="M20.0 62.0 L280.0 62.0" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><line x1="272.0" y1="62.0" x2="281.5" y2="62.0" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><path d="M292.0 62.0 L281.5 66.7 L281.5 57.3 z" style="fill:var(--accent)"/><text x="306.0" y="67.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1 × 1</text><text x="384.0" y="67.0" font-size="16" text-anchor="start" style="fill:var(--fg)">=</text><text x="402.0" y="67.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">1</text><line x1="20.0" y1="128.0" x2="290.0" y2="128.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="64.0" y="86.0" width="56.0" height="26.0" rx="7" style="fill:var(--paper);stroke:var(--ok);stroke-width:2.5"/><text x="92.0" y="104.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 1 层</text><rect x="180.0" y="86.0" width="56.0" height="26.0" rx="7" style="fill:var(--paper);stroke:var(--line);stroke-width:1.5"/><text x="208.0" y="104.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 2 层</text><path d="M20.0 128.0 L50.0 128.0 L50.0 99.0 L64.0 99.0" style="stroke:var(--ok);stroke-width:3.5;fill:none"/><path d="M120.0 99.0 L134.0 99.0 L134.0 128.0 L280.0 128.0" style="stroke:var(--ok);stroke-width:3.5;fill:none"/><line x1="272.0" y1="128.0" x2="281.5" y2="128.0" style="stroke:var(--ok);stroke-width:3.5;fill:none"/><path d="M292.0 128.0 L281.5 132.7 L281.5 123.3 z" style="fill:var(--ok)"/><text x="306.0" y="133.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.5 × 1</text><text x="384.0" y="133.0" font-size="16" text-anchor="start" style="fill:var(--fg)">=</text><text x="402.0" y="133.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">0.5</text><line x1="20.0" y1="194.0" x2="290.0" y2="194.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="64.0" y="152.0" width="56.0" height="26.0" rx="7" style="fill:var(--paper);stroke:var(--line);stroke-width:1.5"/><text x="92.0" y="170.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 1 层</text><rect x="180.0" y="152.0" width="56.0" height="26.0" rx="7" style="fill:var(--paper);stroke:var(--ok);stroke-width:2.5"/><text x="208.0" y="170.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 2 层</text><path d="M20.0 194.0 L166.0 194.0 L166.0 165.0 L180.0 165.0" style="stroke:var(--ok);stroke-width:3.5;fill:none"/><path d="M236.0 165.0 L250.0 165.0 L250.0 194.0 L280.0 194.0" style="stroke:var(--ok);stroke-width:3.5;fill:none"/><line x1="272.0" y1="194.0" x2="281.5" y2="194.0" style="stroke:var(--ok);stroke-width:3.5;fill:none"/><path d="M292.0 194.0 L281.5 198.7 L281.5 189.3 z" style="fill:var(--ok)"/><text x="306.0" y="199.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1 × 0.5</text><text x="384.0" y="199.0" font-size="16" text-anchor="start" style="fill:var(--fg)">=</text><text x="402.0" y="199.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">0.5</text><line x1="20.0" y1="260.0" x2="290.0" y2="260.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="64.0" y="218.0" width="56.0" height="26.0" rx="7" style="fill:var(--paper);stroke:var(--ok);stroke-width:2.5"/><text x="92.0" y="236.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 1 层</text><rect x="180.0" y="218.0" width="56.0" height="26.0" rx="7" style="fill:var(--paper);stroke:var(--ok);stroke-width:2.5"/><text x="208.0" y="236.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 2 层</text><path d="M20.0 260.0 L50.0 260.0 L50.0 231.0 L64.0 231.0" style="stroke:var(--warn);stroke-width:3.5;fill:none"/><path d="M120.0 231.0 L134.0 231.0 L134.0 260.0 L166.0 260.0 L166.0 231.0 L180.0 231.0" style="stroke:var(--warn);stroke-width:3.5;fill:none"/><path d="M236.0 231.0 L250.0 231.0 L250.0 260.0 L280.0 260.0" style="stroke:var(--warn);stroke-width:3.5;fill:none"/><line x1="272.0" y1="260.0" x2="281.5" y2="260.0" style="stroke:var(--warn);stroke-width:3.5;fill:none"/><path d="M292.0 260.0 L281.5 264.7 L281.5 255.3 z" style="fill:var(--warn)"/><text x="306.0" y="265.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.5 × 0.5</text><text x="384.0" y="265.0" font-size="16" text-anchor="start" style="fill:var(--fg)">=</text><text x="402.0" y="265.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">0.25</text>
</svg>
<figcaption>图 6　两层残差网络里，变化从左走到右的 4 条路。横线是主干（乘 1），方框是分支（乘 0.5）。最上面那条一个方框都不进；最下面那条两个都进，普通网络只有这一条。</figcaption>
</figure>

再乘上第三层的 $(1 + w_3)$，四项各自再拆成两项，一共 8 项：

$$
\begin{aligned}
&(1 + w_1)(1 + w_2)(1 + w_3) \\
&\quad = 1 \\
&\qquad + w_1 + w_2 + w_3 \\
&\qquad + w_1 w_2 + w_1 w_3 + w_2 w_3 \\
&\qquad + w_1 w_2 w_3
\end{aligned}
$$

代入 0.5，逐行是 $1$、$1.5$、$0.75$、$0.125$，加起来 $3.375$，和第五步的 $0.3375 \div 0.1$ 对上了。

<figure class="fig">
<svg viewBox="0 0 480 250" role="img" aria-label="三层残差网络的八条通路各自的贡献">
<rect x="15.0" y="50.0" width="38.0" height="140.0" rx="3.0" style="fill:var(--accent)"/><text x="34.0" y="42.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="34.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="74.0" y="120.0" width="38.0" height="70.0" rx="3.0" style="fill:var(--ok)"/><text x="93.0" y="112.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.5</text><text x="93.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">1</tspan></text><rect x="133.0" y="120.0" width="38.0" height="70.0" rx="3.0" style="fill:var(--ok)"/><text x="152.0" y="112.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.5</text><text x="152.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">2</tspan></text><rect x="192.0" y="120.0" width="38.0" height="70.0" rx="3.0" style="fill:var(--ok)"/><text x="211.0" y="112.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.5</text><text x="211.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">3</tspan></text><rect x="251.0" y="155.0" width="38.0" height="35.0" rx="3.0" style="fill:var(--ok)"/><text x="270.0" y="147.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.25</text><text x="270.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">1</tspan><tspan dy="-4"><tspan font-style="italic">w</tspan></tspan><tspan font-size="0.72em" dy="4">2</tspan></text><rect x="310.0" y="155.0" width="38.0" height="35.0" rx="3.0" style="fill:var(--ok)"/><text x="329.0" y="147.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.25</text><text x="329.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">1</tspan><tspan dy="-4"><tspan font-style="italic">w</tspan></tspan><tspan font-size="0.72em" dy="4">3</tspan></text><rect x="369.0" y="155.0" width="38.0" height="35.0" rx="3.0" style="fill:var(--ok)"/><text x="388.0" y="147.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.25</text><text x="388.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">2</tspan><tspan dy="-4"><tspan font-style="italic">w</tspan></tspan><tspan font-size="0.72em" dy="4">3</tspan></text><rect x="428.0" y="172.5" width="38.0" height="17.5" rx="3.0" style="fill:var(--warn)"/><text x="447.0" y="164.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.125</text><text x="447.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">w</tspan><tspan font-size="0.72em" dy="4">1</tspan><tspan dy="-4"><tspan font-style="italic">w</tspan></tspan><tspan font-size="0.72em" dy="4">2</tspan><tspan dy="-4"><tspan font-style="italic">w</tspan></tspan><tspan font-size="0.72em" dy="4">3</tspan></text><line x1="6.0" y1="190.0" x2="474.0" y2="190.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="34.0" y="240.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0 个</text><text x="152.0" y="240.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">过 1 个分支</text><text x="329.0" y="240.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">过 2 个分支</text><text x="447.0" y="240.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">3 个</text>
</svg>
<figcaption>图 7　三层残差网络的 8 条路各贡献多少，加起来是 3.375。最右边橙色的 0.125 就是普通网络唯一的那条路，最左边蓝色的 1 是一个分支都不过的直达通路。</figcaption>
</figure>

看最右边那根。普通网络三层连乘是 $w_1 w_2 w_3 = 0.125$，正是这 8 项里的最后一项。也就是说，残差网络没有丢掉普通网络原来的那条路，而是另外多开了 7 条。最左边那条一个分支都不过，贡献永远是 $1 \times 1 \times 1 = 1$，不管每层的 $w$ 是多少、网络有多深。这就是**直达通路**：后面的梯度可以沿着它原样回到第 1 层。

$n$ 层残差网络有 $2^n$ 条路，10 层就是 1024 条，其中总有一条是直达的。

<details class="pause"><summary>停一下：10 层残差网络，每层 <i>w</i> = 0.5，只过一个分支的路有几条？它们一共贡献多少？</summary>

在 10 层里挑一层走分支，其余九层走主干，有 10 种挑法，所以是 10 条。每条贡献 $0.5 \times 1 \times \cdots \times 1 = 0.5$，一共 $10 \times 0.5 = 5$。

已经是直达通路的 5 倍了。层数再多，这类路的贡献会继续涨，下一步就要处理这个问题。

</details>

## 第七步：修正量要小

直达通路的 1 一直在，可总和里不只有它。每层还是 $w = 0.5$，把层数加到 100，看两种情形。

**全是 $+0.5$。** 每层乘 1.5，$1.5^{100} \approx 4.1 \times 10^{17}$，爆炸了。

**一半 $+0.5$，一半 $-0.5$。** 真实网络的权重一开始是随机数，有正有负，这种情形更接近实际。把一正一负两层配成一对：

$$
(1 + 0.5)(1 - 0.5) = 1.5 \times 0.5 = 0.75
$$

100 层是 50 对，$0.75^{50} \approx 5.7 \times 10^{-7}$，又消失了。那个 1 还在，只是别的路里有大量负数，加起来把它抵掉了。

所以光有加号还不够，问题出在修正量太大。该缩到多小？看「只过一个分支」的那 100 条路，它们的贡献是 100 个 $\pm 0.5$ 相加。随机数、平均与方差那一讲推过，互不相关的随机数相加，方差直接相加，所以 100 个加起来，一般偏离 0 的大小是单个的 $\sqrt{100} = 10$ 倍，也就是 $0.5 \times 10 = 5$。（正负正好各一半时，这 100 个数刚好抵消；随机抽的正负一般没这么巧。）直达通路只有 1，被这个 5 淹没了。

想让这 100 条路加起来还是 0.5 左右，不随层数变大，就把每层的修正量除以 $\sqrt{100}$：

$$
\frac{0.5}{\sqrt{100}} = \frac{0.5}{10} = 0.05
$$

验算一下，还是一半正一半负：

$$
\begin{aligned}
1.05 \times 0.95 &= 0.9975 \\
0.9975^{50} &\approx 0.882
\end{aligned}
$$

走完 100 层还剩 88%。正负不是正好各一半也没关系：每层的正负随机决定时，100 层里正的层数有 96% 的可能落在 40 到 60 之间，算出来的倍数在 0.32 和 2.4 之间，离 1 都不远。

<figure class="fig">
<svg viewBox="0 0 480 310" role="img" aria-label="100 层里变化被放大或缩小的倍数">
<line x1="52.0" y1="269.5" x2="468.0" y2="269.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="274.5" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−30</tspan></text><line x1="52.0" y1="216.9" x2="468.0" y2="216.9" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="221.9" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−20</tspan></text><line x1="52.0" y1="164.4" x2="468.0" y2="164.4" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="169.4" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−10</tspan></text><line x1="52.0" y1="111.8" x2="468.0" y2="111.8" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="116.8" font-size="16" text-anchor="end" style="fill:var(--muted)">1</text><line x1="52.0" y1="59.3" x2="468.0" y2="59.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="64.3" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">10</tspan></text><text x="52.0" y="301.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="260.0" y="301.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">50</text><text x="468.0" y="301.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">100</text><text x="364.0" y="301.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">层数</text><path d="M52.0 111.8 L468.0 19.3" style="stroke:var(--accent);stroke-width:2;stroke-dasharray:6 4;fill:none"/><text x="301.6" y="44.3" font-size="16" text-anchor="end" style="fill:var(--accent)">残差，全是 +0.5</text><path d="M52.0 111.8 L56.2 110.9 L60.3 112.5 L64.5 111.6 L68.6 113.2 L72.8 112.2 L77.0 113.8 L81.1 112.9 L85.3 114.5 L89.4 113.5 L93.6 115.1 L97.8 114.2 L101.9 115.8 L106.1 114.9 L110.2 116.4 L114.4 115.5 L118.6 117.1 L122.7 116.2 L126.9 117.8 L131.0 116.8 L135.2 118.4 L139.4 117.5 L143.5 119.1 L147.7 118.1 L151.8 119.7 L156.0 118.8 L160.2 120.4 L164.3 119.5 L168.5 121.0 L172.6 120.1 L176.8 121.7 L181.0 120.8 L185.1 122.3 L189.3 121.4 L193.4 123.0 L197.6 122.1 L201.8 123.7 L205.9 122.7 L210.1 124.3 L214.2 123.4 L218.4 125.0 L222.6 124.0 L226.7 125.6 L230.9 124.7 L235.0 126.3 L239.2 125.4 L243.4 126.9 L247.5 126.0 L251.7 127.6 L255.8 126.7 L260.0 128.3 L264.2 127.3 L268.3 128.9 L272.5 128.0 L276.6 129.6 L280.8 128.6 L285.0 130.2 L289.1 129.3 L293.3 130.9 L297.4 130.0 L301.6 131.5 L305.8 130.6 L309.9 132.2 L314.1 131.3 L318.2 132.9 L322.4 131.9 L326.6 133.5 L330.7 132.6 L334.9 134.2 L339.0 133.2 L343.2 134.8 L347.4 133.9 L351.5 135.5 L355.7 134.6 L359.8 136.1 L364.0 135.2 L368.2 136.8 L372.3 135.9 L376.5 137.4 L380.6 136.5 L384.8 138.1 L389.0 137.2 L393.1 138.8 L397.3 137.8 L401.4 139.4 L405.6 138.5 L409.8 140.1 L413.9 139.1 L418.1 140.7 L422.2 139.8 L426.4 141.4 L430.6 140.5 L434.7 142.0 L438.9 141.1 L443.0 142.7 L447.2 141.8 L451.4 143.4 L455.5 142.4 L459.7 144.0 L463.8 143.1 L468.0 144.7" style="stroke:var(--accent);stroke-width:2;stroke-dasharray:2 4;fill:none"/><text x="468.0" y="183.4" font-size="16" text-anchor="end" style="fill:var(--accent)">残差，±0.5 各一半</text><path d="M52.0 111.8 L56.2 111.7 L60.3 111.8 L64.5 111.7 L68.6 111.9 L72.8 111.7 L77.0 111.9 L81.1 111.7 L85.3 111.9 L89.4 111.8 L93.6 111.9 L97.8 111.8 L101.9 111.9 L106.1 111.8 L110.2 111.9 L114.4 111.8 L118.6 111.9 L122.7 111.8 L126.9 111.9 L131.0 111.8 L135.2 111.9 L139.4 111.8 L143.5 111.9 L147.7 111.8 L151.8 111.9 L156.0 111.8 L160.2 111.9 L164.3 111.8 L168.5 111.9 L172.6 111.8 L176.8 111.9 L181.0 111.8 L185.1 111.9 L189.3 111.8 L193.4 111.9 L197.6 111.8 L201.8 111.9 L205.9 111.8 L210.1 112.0 L214.2 111.8 L218.4 112.0 L222.6 111.8 L226.7 112.0 L230.9 111.9 L235.0 112.0 L239.2 111.9 L243.4 112.0 L247.5 111.9 L251.7 112.0 L255.8 111.9 L260.0 112.0 L264.2 111.9 L268.3 112.0 L272.5 111.9 L276.6 112.0 L280.8 111.9 L285.0 112.0 L289.1 111.9 L293.3 112.0 L297.4 111.9 L301.6 112.0 L305.8 111.9 L309.9 112.0 L314.1 111.9 L318.2 112.0 L322.4 111.9 L326.6 112.0 L330.7 111.9 L334.9 112.0 L339.0 111.9 L343.2 112.0 L347.4 111.9 L351.5 112.0 L355.7 111.9 L359.8 112.1 L364.0 111.9 L368.2 112.1 L372.3 111.9 L376.5 112.1 L380.6 112.0 L384.8 112.1 L389.0 112.0 L393.1 112.1 L397.3 112.0 L401.4 112.1 L405.6 112.0 L409.8 112.1 L413.9 112.0 L418.1 112.1 L422.2 112.0 L426.4 112.1 L430.6 112.0 L434.7 112.1 L438.9 112.0 L443.0 112.1 L447.2 112.0 L451.4 112.1 L455.5 112.0 L459.7 112.1 L463.8 112.0 L468.0 112.1" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><text x="468.0" y="101.8" font-size="16" text-anchor="end" style="fill:var(--accent)">残差，±0.05 各一半</text><path d="M52.0 111.8 L468.0 270.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="243.4" y="201.2" font-size="16" text-anchor="end" style="fill:var(--warn)">普通，0.5</text>
</svg>
<figcaption>图 8　变化传过 100 层之后是开头的几倍。加了主干，分支太大照样失控（两条虚线）；分支缩小到 0.05，实线一直贴着 1。</figcaption>
</figure>

GPT-2 就是这么做的。它的论文写明，残差层的权重在初始化时要乘 $\frac{1}{\sqrt{N}}$，$N$ 是残差层的个数，理由正是修正量会沿着主干越积越多。论文没有细说怎么数，常见的复现（如 nanoGPT）按每层两次残差相加来数，注意力一次，MLP 一次。这样算，GPT-2 最小的 12 层版本 $N = 24$，要乘 $\frac{1}{\sqrt{24}} \approx 0.204$。

## 第八步：「什么都不做」从最难变成最容易

回到开头的怪事：多出来的 36 层只要什么都不做就行，普通网络为什么做不到？

「什么都不做」的意思是输出等于输入，而且对任何输入都成立。现在把 ReLU 放回来。普通层是 $\operatorname{ReLU}(w h + b)$；残差层的 ReLU 放在分支里面，$h + w \operatorname{ReLU}(h) + b$，主干不过任何东西。拿 3、1、$-1$ 三个输入去试：

| 输入（也是目标） | 普通层，$w = 0.5,\ b = 0.5$ | 普通层，$w = 1,\ b = 0$ | 残差层，$w = 0,\ b = 0$ |
| --- | --- | --- | --- |
| $3$ | $2$ | $3$ | $3$ |
| $1$ | $1$ | $1$ | $1$ |
| $-1$ | $0$ | $0$ | $-1$ |

普通层要把 $w$ 从 0.5 一直调到正好 1，$b$ 从 0.5 调到正好 0，正数才对得上；负数还是不对，因为 ReLU 只会输出 0。真实的层有很多个数，可以绕过去：用两个神经元存一个数，一个只存正的部分，一个只存负的部分的大小，两个都不是负数，后面的 ReLU 就不会再改动它们。可是接下来的每一层，权重矩阵都得正好是对角线全是 1、其余全是 0，偏置全是 0。ResNet 的作者推测，退化就说明梯度下降很难走到这样的地方。

残差层只要修正量是 0，也就是 $w = 0$、$b = 0$，输出就等于输入，正数负数都对。

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="让一层什么都不做：普通层做不到，残差层把修正量设成 0 就行">
<text x="114.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">普通层最好也只能这样</text><line x1="14.0" y1="150.0" x2="214.0" y2="150.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="86.7" y1="214.0" x2="86.7" y2="38.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M17.6 210.8 L210.4 41.2" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:5 4;fill:none"/><path d="M17.6 150.0 L19.5 150.0 L21.3 150.0 L23.1 150.0 L24.9 150.0 L26.7 150.0 L28.5 150.0 L30.4 150.0 L32.2 150.0 L34.0 150.0 L35.8 150.0 L37.6 150.0 L39.5 150.0 L41.3 150.0 L43.1 150.0 L44.9 150.0 L46.7 150.0 L48.5 150.0 L50.4 150.0 L52.2 150.0 L54.0 150.0 L55.8 150.0 L57.6 150.0 L59.5 150.0 L61.3 150.0 L63.1 150.0 L64.9 150.0 L66.7 150.0 L68.5 150.0 L70.4 150.0 L72.2 150.0 L74.0 150.0 L75.8 150.0 L77.6 150.0 L79.5 150.0 L81.3 150.0 L83.1 150.0 L84.9 150.0 L86.7 150.0 L88.5 148.4 L90.4 146.8 L92.2 145.2 L94.0 143.6 L95.8 142.0 L97.6 140.4 L99.5 138.8 L101.3 137.2 L103.1 135.6 L104.9 134.0 L106.7 132.4 L108.5 130.8 L110.4 129.2 L112.2 127.6 L114.0 126.0 L115.8 124.4 L117.6 122.8 L119.5 121.2 L121.3 119.6 L123.1 118.0 L124.9 116.4 L126.7 114.8 L128.5 113.2 L130.4 111.6 L132.2 110.0 L134.0 108.4 L135.8 106.8 L137.6 105.2 L139.5 103.6 L141.3 102.0 L143.1 100.4 L144.9 98.8 L146.7 97.2 L148.5 95.6 L150.4 94.0 L152.2 92.4 L154.0 90.8 L155.8 89.2 L157.6 87.6 L159.5 86.0 L161.3 84.4 L163.1 82.8 L164.9 81.2 L166.7 79.6 L168.5 78.0 L170.4 76.4 L172.2 74.8 L174.0 73.2 L175.8 71.6 L177.6 70.0 L179.5 68.4 L181.3 66.8 L183.1 65.2 L184.9 63.6 L186.7 62.0 L188.5 60.4 L190.4 58.8 L192.2 57.2 L194.0 55.6 L195.8 54.0 L197.6 52.4 L199.5 50.8 L201.3 49.2 L203.1 47.6 L204.9 46.0 L206.7 44.4 L208.5 42.8 L210.4 41.2" style="stroke:var(--warn);stroke-width:3;fill:none"/><circle cx="195.8" cy="54.0" r="5" style="fill:var(--warn)"/><text x="187.8" y="48.0" font-size="16" text-anchor="end" style="fill:var(--warn)">3 → 3</text><circle cx="123.1" cy="118.0" r="5" style="fill:var(--warn)"/><text x="133.1" y="133.0" font-size="16" text-anchor="start" style="fill:var(--warn)">1 → 1</text><circle cx="50.4" cy="150.0" r="5" style="fill:var(--warn)"/><text x="50.4" y="140.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">−1 → 0</text><text x="43.1" y="212.4" font-size="16" text-anchor="start" style="fill:var(--muted)">目标</text><text x="362.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">残差层，修正量 = 0</text><line x1="262.0" y1="150.0" x2="462.0" y2="150.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="334.7" y1="214.0" x2="334.7" y2="38.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M265.6 210.8 L458.4 41.2" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:5 4;fill:none"/><path d="M265.6 210.8 L267.5 209.2 L269.3 207.6 L271.1 206.0 L272.9 204.4 L274.7 202.8 L276.5 201.2 L278.4 199.6 L280.2 198.0 L282.0 196.4 L283.8 194.8 L285.6 193.2 L287.5 191.6 L289.3 190.0 L291.1 188.4 L292.9 186.8 L294.7 185.2 L296.5 183.6 L298.4 182.0 L300.2 180.4 L302.0 178.8 L303.8 177.2 L305.6 175.6 L307.5 174.0 L309.3 172.4 L311.1 170.8 L312.9 169.2 L314.7 167.6 L316.5 166.0 L318.4 164.4 L320.2 162.8 L322.0 161.2 L323.8 159.6 L325.6 158.0 L327.5 156.4 L329.3 154.8 L331.1 153.2 L332.9 151.6 L334.7 150.0 L336.5 148.4 L338.4 146.8 L340.2 145.2 L342.0 143.6 L343.8 142.0 L345.6 140.4 L347.5 138.8 L349.3 137.2 L351.1 135.6 L352.9 134.0 L354.7 132.4 L356.5 130.8 L358.4 129.2 L360.2 127.6 L362.0 126.0 L363.8 124.4 L365.6 122.8 L367.5 121.2 L369.3 119.6 L371.1 118.0 L372.9 116.4 L374.7 114.8 L376.5 113.2 L378.4 111.6 L380.2 110.0 L382.0 108.4 L383.8 106.8 L385.6 105.2 L387.5 103.6 L389.3 102.0 L391.1 100.4 L392.9 98.8 L394.7 97.2 L396.5 95.6 L398.4 94.0 L400.2 92.4 L402.0 90.8 L403.8 89.2 L405.6 87.6 L407.5 86.0 L409.3 84.4 L411.1 82.8 L412.9 81.2 L414.7 79.6 L416.5 78.0 L418.4 76.4 L420.2 74.8 L422.0 73.2 L423.8 71.6 L425.6 70.0 L427.5 68.4 L429.3 66.8 L431.1 65.2 L432.9 63.6 L434.7 62.0 L436.5 60.4 L438.4 58.8 L440.2 57.2 L442.0 55.6 L443.8 54.0 L445.6 52.4 L447.5 50.8 L449.3 49.2 L451.1 47.6 L452.9 46.0 L454.7 44.4 L456.5 42.8 L458.4 41.2" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="443.8" cy="54.0" r="5" style="fill:var(--accent)"/><text x="435.8" y="48.0" font-size="16" text-anchor="end" style="fill:var(--accent)">3 → 3</text><circle cx="371.1" cy="118.0" r="5" style="fill:var(--accent)"/><text x="381.1" y="133.0" font-size="16" text-anchor="start" style="fill:var(--accent)">1 → 1</text><circle cx="298.4" cy="182.0" r="5" style="fill:var(--accent)"/><text x="289.4" y="178.0" font-size="16" text-anchor="end" style="fill:var(--accent)">−1 → −1</text>
</svg>
<figcaption>图 9　横轴是输入，纵轴是输出，灰虚线是「输出 = 输入」。左：普通层取 <i>w</i> = 1、<i>b</i> = 0，正数对了，负数全被 ReLU 压成 0。右：残差层的修正量为 0，处处都对。</figcaption>
</figure>

权重衰减还会帮残差层一把。上一讲说过，权重衰减每一步先把权重乘一个略小于 1 的数，例子里是 0.998。没有梯度撑着的权重，1000 步之后只剩 $0.998^{1000} \approx 0.135$ 倍，0.5 变成 0.068。对普通层，$w$ 趋向 0 意味着不管输入什么，输出都一样，信息全擦掉了；对残差层，修正量里和输入有关的部分趋向 0，正好接近「什么都不做」。

所以加号改变的是每一层的**默认行为**：从「整个换掉」变成「保持原样」。没用的层容易退到一边，有用的层才学出一点修正。ResNet 论文提出残差连接，最初的想法就是这一条：如果最好的答案接近「原样输出」，那么学一个接近 0 的修正量，比从头学出「原样输出」容易。

## 第九步：信息不会在半路丢掉

还是三个输入 3、1、$-1$，让它们走 10 层普通网络（$w = b = 0.5$，带 ReLU）。先手算前两层：

| 输入 | 第 1 层 | 第 2 层 |
| --- | --- | --- |
| $3$ | $0.5 \times 3 + 0.5 = 2$ | $0.5 \times 2 + 0.5 = 1.5$ |
| $1$ | $0.5 \times 1 + 0.5 = 1$ | $0.5 \times 1 + 0.5 = 1$ |
| $-1$ | $0.5 \times (-1) + 0.5 = 0$ | $0.5 \times 0 + 0.5 = 0.5$ |

三个数都在往 1 靠，每层把离 1 的距离减半。10 层之后，它们是 1.002、1、0.998，本来差 4 的两个输入，只差 0.0039 了。

这个数正好是 $4 \times 0.5^{10}$，和第二步是**同一个连乘**：从前往后看，两个输入的差别每层减半，后面的层分不清它们；从后往前看，梯度每层减半，前面的层学不动。

ReLU 还会让事情更糟。输入换成 $-3$，$0.5 \times (-3) + 0.5 = -1$，过 ReLU 变成 0，和输入 $-1$ 的结果一模一样。从第 1 层起，这两个输入就再也分不开了，后面的层再怎么学也拼不回来。

对所有输入都给出同一个答案的网络，最好也只能猜平均值，就是上一讲「只猜一个数」的那条水平线。

残差网络呢？也走 10 层，修正量按第七步除以 $\sqrt{10}$，$w$ 和 $b$ 都是 $0.5 / \sqrt{10} \approx 0.158$，奇数层取正，偶数层取负。拿输入 3 算前两层，它是正数，过 ReLU 不变：

$$
\begin{aligned}
3 + (0.158 \times 3 + 0.158) &\approx 3.63 \\
3.63 - (0.158 \times 3.63 + 0.158) &\approx 2.9
\end{aligned}
$$

第 1 层加上去一点，第 2 层减回来一点。三个输入都这样走完 10 层：

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="三个不同的输入走过 10 层">
<text x="118.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">普通网络</text><line x1="32.0" y1="188.6" x2="204.0" y2="188.6" style="stroke:var(--line);stroke-width:1;fill:none"/><line x1="32.0" y1="130.7" x2="204.0" y2="130.7" style="stroke:var(--line);stroke-width:1;fill:none"/><line x1="32.0" y1="72.8" x2="204.0" y2="72.8" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="32.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="118.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="204.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">10</text><path d="M32.0 72.8 L49.2 101.7 L66.4 116.2 L83.6 123.4 L100.8 127.1 L118.0 128.9 L135.2 129.8 L152.4 130.2 L169.6 130.5 L186.8 130.6 L204.0 130.6" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><circle cx="32.0" cy="72.8" r="4" style="fill:var(--warn)"/><circle cx="204.0" cy="130.6" r="4" style="fill:var(--warn)"/><path d="M32.0 130.7 L49.2 130.7 L66.4 130.7 L83.6 130.7 L100.8 130.7 L118.0 130.7 L135.2 130.7 L152.4 130.7 L169.6 130.7 L186.8 130.7 L204.0 130.7" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><circle cx="32.0" cy="130.7" r="4" style="fill:var(--warn)"/><circle cx="204.0" cy="130.7" r="4" style="fill:var(--warn)"/><path d="M32.0 188.6 L49.2 159.7 L66.4 145.2 L83.6 137.9 L100.8 134.3 L118.0 132.5 L135.2 131.6 L152.4 131.1 L169.6 130.9 L186.8 130.8 L204.0 130.7" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><circle cx="32.0" cy="188.6" r="4" style="fill:var(--warn)"/><circle cx="204.0" cy="130.7" r="4" style="fill:var(--warn)"/><text x="24.0" y="193.6" font-size="16" text-anchor="end" style="fill:var(--muted)">−1</text><text x="24.0" y="135.7" font-size="16" text-anchor="end" style="fill:var(--muted)">1</text><text x="24.0" y="77.8" font-size="16" text-anchor="end" style="fill:var(--muted)">3</text><text x="204.0" y="116.7" font-size="16" text-anchor="end" style="fill:var(--warn)">都成了 1</text><text x="342.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">残差网络</text><line x1="256.0" y1="188.6" x2="428.0" y2="188.6" style="stroke:var(--line);stroke-width:1;fill:none"/><line x1="256.0" y1="130.7" x2="428.0" y2="130.7" style="stroke:var(--line);stroke-width:1;fill:none"/><line x1="256.0" y1="72.8" x2="428.0" y2="72.8" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="256.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="342.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="428.0" y="230.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">10</text><path d="M256.0 72.8 L273.2 54.4 L290.4 75.7 L307.6 57.8 L324.8 78.5 L342.0 61.1 L359.2 81.2 L376.4 64.3 L393.6 83.9 L410.8 67.4 L428.0 86.5" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="256.0" cy="72.8" r="4" style="fill:var(--accent)"/><circle cx="428.0" cy="86.5" r="4" style="fill:var(--accent)"/><path d="M256.0 130.7 L273.2 121.5 L290.4 132.1 L307.6 123.2 L324.8 133.6 L342.0 124.8 L359.2 134.9 L376.4 126.4 L393.6 136.3 L410.8 128.0 L428.0 137.6" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="256.0" cy="130.7" r="4" style="fill:var(--accent)"/><circle cx="428.0" cy="137.6" r="4" style="fill:var(--accent)"/><path d="M256.0 188.6 L273.2 184.0 L290.4 188.6 L307.6 184.0 L324.8 188.6 L342.0 184.0 L359.2 188.6 L376.4 184.0 L393.6 188.6 L410.8 184.0 L428.0 188.6" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="256.0" cy="188.6" r="4" style="fill:var(--accent)"/><circle cx="428.0" cy="188.6" r="4" style="fill:var(--accent)"/><text x="436.0" y="91.5" font-size="16" text-anchor="start" style="fill:var(--accent)">2.52</text><text x="436.0" y="142.6" font-size="16" text-anchor="start" style="fill:var(--accent)">0.76</text><text x="436.0" y="193.6" font-size="16" text-anchor="start" style="fill:var(--accent)">−1</text>
</svg>
<figcaption>图 10　三个输入 3、1、−1 走过 10 层，横轴是第几层。普通网络里三条线并成一条，残差网络里一直分得开。</figcaption>
</figure>

10 层之后是 $2.52$、$0.76$、$-1$，3 和 $-1$ 之间还差 3.52。每一层只在原来的 $h$ 上加减一点，$h$ 从没被换掉过。

<details class="pause"><summary>停一下：某一层的输入是负数，ReLU 关掉了，输出 0。这时普通层和残差层的导数各是多少？</summary>

ReLU 关掉时，输入再挪一点点，ReLU 的输出还是 0，所以经过 ReLU 的那条路导数是 0。

普通层只有这一条路，导数是 0，第二步的「停一下」说过，连乘里有一个 0，前面的层就全断了。残差层的 ReLU 在分支上，分支的导数是 0，主干的 1 还在，导数是 $1 + 0 = 1$。

</details>

## 第十步：换成真的网络

小例子讲的道理，在真网络里看不看得到？实验页里有两个真的能训练的网络。输入一个数 $x$，先变成 16 个数的向量 $h$，经过很多层，最后输出一个数。每层的参数是一个 $16 \times 16$ 的矩阵 $W$ 和 16 个偏置 $b$：

$$
\begin{aligned}
\text{普通：}\quad & h \leftarrow \operatorname{ReLU}(W h + b) \\
\text{残差：}\quad & h \leftarrow h + W \operatorname{ReLU}(h) + b
\end{aligned}
$$

任务是拟合一条弯弯曲曲的曲线 $y = \sin 5x + 0.5 \sin 13x$，训练数据是曲线上的 64 个点。初始权重都是随机数。普通网络用常见的 He 初始化：随机数的标准差取 $\sqrt{2/d}$（随机数、平均与方差那一讲末尾推过，这里 $d = 16$），目的是让向量过一层以后长度大致不变，所以没有故意让它吃亏；残差网络在这个基础上，按第七步除以 $\sqrt{L}$，$L$ 是层数。

**刚初始化，梯度传得回去吗？** 先不训练，算一次损失对每一层 $h$ 的导数。$h$ 有 16 个数，导数也有 16 个，合起来是一个向量；64 个输入各有一个，把它们的长度加起来，就当作这一层收到的梯度大小。100 层的结果：

<figure class="fig">
<svg viewBox="0 0 480 270" role="img" aria-label="真实的 100 层网络里每一层的梯度大小">
<line x1="52.0" y1="223.5" x2="466.0" y2="223.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="228.5" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−5</tspan></text><line x1="52.0" y1="190.4" x2="466.0" y2="190.4" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="195.4" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−4</tspan></text><line x1="52.0" y1="157.4" x2="466.0" y2="157.4" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="162.4" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−3</tspan></text><line x1="52.0" y1="124.3" x2="466.0" y2="124.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="129.3" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−2</tspan></text><line x1="52.0" y1="91.3" x2="466.0" y2="91.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="96.3" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−1</tspan></text><line x1="52.0" y1="58.3" x2="466.0" y2="58.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="63.3" font-size="16" text-anchor="end" style="fill:var(--muted)">1</text><line x1="52.0" y1="25.2" x2="466.0" y2="25.2" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="30.2" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">1</tspan></text><text x="52.0" y="261.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="259.0" y="261.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">50</text><text x="466.0" y="261.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">100</text><text x="362.5" y="261.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">第几层</text><path d="M52.0 220.7 L56.1 221.1 L60.3 219.9 L64.4 217.1 L68.6 219.4 L72.7 221.7 L76.8 221.0 L81.0 224.9 L85.1 223.2 L89.3 222.5 L93.4 221.0 L97.5 219.5 L101.7 217.8 L105.8 217.1 L110.0 219.7 L114.1 216.1 L118.2 216.9 L122.4 215.7 L126.5 213.7 L130.7 211.5 L134.8 211.4 L138.9 210.2 L143.1 212.5 L147.2 208.6 L151.4 203.2 L155.5 204.5 L159.6 203.3 L163.8 202.6 L167.9 197.6 L172.1 199.8 L176.2 184.8 L180.3 175.4 L184.5 176.1 L188.6 182.6 L192.8 185.7 L196.9 189.3 L201.0 189.7 L205.2 187.7 L209.3 188.9 L213.5 189.8 L217.6 186.3 L221.7 182.0 L225.9 183.3 L230.0 179.9 L234.2 176.3 L238.3 164.5 L242.4 164.9 L246.6 164.6 L250.7 159.9 L254.9 154.6 L259.0 154.1 L263.1 154.3 L267.3 157.9 L271.4 156.6 L275.6 158.2 L279.7 158.5 L283.8 153.7 L288.0 151.9 L292.1 154.5 L296.3 154.9 L300.4 159.3 L304.5 163.1 L308.7 162.1 L312.8 153.3 L317.0 139.2 L321.1 144.8 L325.2 142.0 L329.4 144.6 L333.5 139.8 L337.7 137.7 L341.8 133.7 L345.9 124.1 L350.1 117.2 L354.2 109.2 L358.4 101.6 L362.5 104.7 L366.6 102.4 L370.8 106.3 L374.9 106.1 L379.1 99.6 L383.2 92.2 L387.3 88.0 L391.5 84.4 L395.6 76.9 L399.8 67.0 L403.9 64.1 L408.0 65.8 L412.2 63.7 L416.3 68.1 L420.5 70.2 L424.6 67.3 L428.7 62.0 L432.9 65.3 L437.0 68.6 L441.2 65.0 L445.3 69.3 L449.4 71.4 L453.6 65.9 L457.7 59.6 L461.9 62.6 L466.0 55.6" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><path d="M52.0 39.0 L56.1 39.3 L60.3 39.2 L64.4 39.0 L68.6 39.5 L72.7 39.0 L76.8 39.5 L81.0 39.8 L85.1 39.7 L89.3 39.5 L93.4 39.6 L97.5 39.9 L101.7 40.4 L105.8 40.8 L110.0 41.3 L114.1 41.6 L118.2 41.4 L122.4 41.9 L126.5 42.1 L130.7 42.2 L134.8 42.6 L138.9 42.6 L143.1 42.8 L147.2 42.4 L151.4 42.3 L155.5 42.7 L159.6 43.3 L163.8 43.6 L167.9 43.5 L172.1 43.7 L176.2 44.1 L180.3 44.2 L184.5 44.5 L188.6 44.5 L192.8 44.8 L196.9 44.6 L201.0 44.2 L205.2 44.2 L209.3 44.3 L213.5 44.1 L217.6 44.3 L221.7 44.4 L225.9 44.4 L230.0 44.6 L234.2 44.3 L238.3 44.2 L242.4 44.6 L246.6 45.1 L250.7 45.5 L254.9 45.5 L259.0 45.6 L263.1 46.3 L267.3 46.1 L271.4 46.1 L275.6 46.6 L279.7 47.2 L283.8 47.3 L288.0 47.5 L292.1 47.2 L296.3 47.1 L300.4 46.8 L304.5 46.7 L308.7 46.2 L312.8 46.1 L317.0 46.3 L321.1 46.5 L325.2 46.8 L329.4 46.8 L333.5 46.6 L337.7 46.6 L341.8 46.8 L345.9 47.3 L350.1 47.5 L354.2 47.8 L358.4 48.2 L362.5 48.3 L366.6 47.6 L370.8 47.9 L374.9 47.7 L379.1 47.9 L383.2 47.6 L387.3 47.8 L391.5 48.0 L395.6 47.8 L399.8 47.7 L403.9 47.9 L408.0 48.2 L412.2 48.4 L416.3 47.7 L420.5 48.4 L424.6 48.7 L428.7 48.3 L432.9 49.0 L437.0 49.6 L441.2 49.7 L445.3 49.5 L449.4 49.9 L453.6 49.8 L457.7 49.8 L461.9 49.3 L466.0 49.6" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><text x="374.9" y="38.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">残差</text><text x="325.2" y="193.3" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">普通</text>
</svg>
<figcaption>图 11　真的 100 层网络，刚初始化时每一层收到的梯度大小（实验 01 的默认设置）。从右往左看，橙线一路掉到十万分之一，蓝线基本是平的。</figcaption>
</figure>

普通网络最前面的梯度只有最后一层的 $1.0 \times 10^{-5}$ 倍，残差网络是 2.1 倍。随机数换一批，结果会变：试 20 组不同的随机数，普通网络在 $5.6 \times 10^{-7}$ 到 0.015 之间，残差网络在 1.1 到 2.2 之间。

如果残差网络的初始权重不除以 $\sqrt{L}$ 呢？最后一层向量的平均长度就不是 5.5，而是 $1.3 \times 10^{11}$。第七步说的爆炸，在真网络里一样会发生。

**不同的输入还分得开吗？** 把 64 个输入两两算余弦相似度（向量那一讲讲过，1 表示方向完全相同），取平均。刚变成向量时是 0.47。普通网络到第 10 层是 0.85，到第 30 层是 0.9999：64 个向量全指着同一个方向，彼此只剩长短的差别。残差网络也升高了一些，到第 100 层是 0.7，离 1 还远。

普通网络的向量还越走越短，从 2.9 缩到第 100 层的 $1.1 \times 10^{-4}$，长短的差别也跟着缩没了。看最后的输出最清楚：64 个输入给出 64 个输出，它们之间一般差多少（标准差）？残差网络是 1.2，普通网络只有 $1.6 \times 10^{-6}$。这就是第九步的「都成了 1」。

**训练 800 步，训练误差降到多少？**

| 层数 | 普通网络 | 残差网络 |
| --- | --- | --- |
| 6 | $1.6 \times 10^{-4}$ | $2.2 \times 10^{-4}$ |
| 30 | $4.4 \times 10^{-5}$ | $2.1 \times 10^{-5}$ |
| 100 | $0.728$ | $0.015$ |

6 层和 30 层，两种网络都训好了。30 层的普通网络方向也挤到了一起，为什么还能训好？因为差别只是变小，没有消失：刚初始化时，64 个输出之间一般还差 0.03，梯度传到最前面还剩 0.18 倍，训练能把差别重新放大。100 层时这两个数是 $1.6 \times 10^{-6}$ 和 $1.0 \times 10^{-5}$，就救不回来了。

到 100 层，普通网络停在 0.728，这个数正好是「不管输入什么，都猜平均值」的误差。用 6 组不同的随机数各训一次，普通网络 6 次都停在这里，残差网络的误差在 $3.2 \times 10^{-5}$ 到 0.015 之间。表里这个 0.015 是最大的一次，它在最后几十步刚好往上跳了一下，之前最低到过 $7.2 \times 10^{-4}$。

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="两个 100 层网络训练 800 步之后拟合出的曲线">
<line x1="40.0" y1="118.0" x2="468.0" y2="118.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="33.0" y="185.0" font-size="16" text-anchor="end" style="fill:var(--muted)">−1</text><text x="33.0" y="123.0" font-size="16" text-anchor="end" style="fill:var(--muted)">0</text><text x="33.0" y="61.0" font-size="16" text-anchor="end" style="fill:var(--muted)">1</text><text x="40.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="254.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><text x="468.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">1</text><path d="M40.0 71.6 L42.1 67.0 L44.3 62.4 L46.4 57.9 L48.6 53.6 L50.7 49.4 L52.8 45.5 L55.0 41.9 L57.1 38.7 L59.3 36.0 L61.4 33.8 L63.5 32.1 L65.7 31.0 L67.8 30.5 L70.0 30.7 L72.1 31.6 L74.2 33.1 L76.4 35.2 L78.5 38.0 L80.7 41.4 L82.8 45.4 L84.9 50.0 L87.1 55.0 L89.2 60.5 L91.4 66.4 L93.5 72.7 L95.6 79.1 L97.8 85.8 L99.9 92.6 L102.1 99.4 L104.2 106.1 L106.3 112.8 L108.5 119.3 L110.6 125.5 L112.8 131.4 L114.9 136.9 L117.0 142.1 L119.2 146.7 L121.3 150.9 L123.5 154.6 L125.6 157.7 L127.7 160.3 L129.9 162.3 L132.0 163.8 L134.2 164.8 L136.3 165.3 L138.4 165.3 L140.6 164.9 L142.7 164.2 L144.9 163.1 L147.0 161.8 L149.1 160.2 L151.3 158.5 L153.4 156.8 L155.6 155.0 L157.7 153.2 L159.8 151.6 L162.0 150.1 L164.1 148.8 L166.3 147.7 L168.4 147.0 L170.5 146.6 L172.7 146.5 L174.8 146.7 L177.0 147.4 L179.1 148.4 L181.2 149.8 L183.4 151.5 L185.5 153.6 L187.7 155.9 L189.8 158.5 L191.9 161.3 L194.1 164.3 L196.2 167.3 L198.4 170.4 L200.5 173.5 L202.6 176.5 L204.8 179.3 L206.9 181.9 L209.1 184.2 L211.2 186.2 L213.3 187.7 L215.5 188.8 L217.6 189.5 L219.8 189.5 L221.9 189.1 L224.0 188.0 L226.2 186.3 L228.3 184.0 L230.5 181.1 L232.6 177.6 L234.7 173.5 L236.9 168.9 L239.0 163.7 L241.2 158.1 L243.3 152.1 L245.4 145.7 L247.6 139.1 L249.7 132.2 L251.9 125.1 L254.0 118.0 L256.1 110.9 L258.3 103.8 L260.4 96.9 L262.6 90.3 L264.7 83.9 L266.8 77.9 L269.0 72.3 L271.1 67.1 L273.3 62.5 L275.4 58.4 L277.5 54.9 L279.7 52.0 L281.8 49.7 L284.0 48.0 L286.1 46.9 L288.2 46.5 L290.4 46.5 L292.5 47.2 L294.7 48.3 L296.8 49.8 L298.9 51.8 L301.1 54.1 L303.2 56.7 L305.4 59.5 L307.5 62.5 L309.6 65.6 L311.8 68.7 L313.9 71.7 L316.1 74.7 L318.2 77.5 L320.3 80.1 L322.5 82.4 L324.6 84.5 L326.8 86.2 L328.9 87.6 L331.0 88.6 L333.2 89.3 L335.3 89.5 L337.5 89.4 L339.6 89.0 L341.7 88.3 L343.9 87.2 L346.0 85.9 L348.2 84.4 L350.3 82.8 L352.4 81.0 L354.6 79.2 L356.7 77.5 L358.9 75.8 L361.0 74.2 L363.1 72.9 L365.3 71.8 L367.4 71.1 L369.6 70.7 L371.7 70.7 L373.8 71.2 L376.0 72.2 L378.1 73.7 L380.3 75.7 L382.4 78.3 L384.5 81.4 L386.7 85.1 L388.8 89.3 L391.0 93.9 L393.1 99.1 L395.2 104.6 L397.4 110.5 L399.5 116.7 L401.7 123.2 L403.8 129.9 L405.9 136.6 L408.1 143.4 L410.2 150.2 L412.4 156.9 L414.5 163.3 L416.6 169.6 L418.8 175.5 L420.9 181.0 L423.1 186.0 L425.2 190.6 L427.3 194.6 L429.5 198.0 L431.6 200.8 L433.8 202.9 L435.9 204.4 L438.0 205.3 L440.2 205.5 L442.3 205.0 L444.5 203.9 L446.6 202.2 L448.7 200.0 L450.9 197.3 L453.0 194.1 L455.2 190.5 L457.3 186.6 L459.4 182.4 L461.6 178.1 L463.7 173.6 L465.9 169.0 L468.0 164.4" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:5 4;fill:none"/><path d="M40.0 47.5 L46.8 38.4 L53.6 29.3 L60.4 21.9 L67.2 18.0 L74.0 19.8 L80.8 29.3 L87.6 41.7 L94.3 58.9 L101.1 80.5 L107.9 101.5 L114.7 122.5 L121.5 139.1 L128.3 152.8 L135.1 160.9 L141.9 164.1 L148.7 163.4 L155.5 159.5 L162.3 154.9 L169.1 151.6 L175.9 151.4 L182.7 154.8 L189.5 160.8 L196.3 168.8 L203.0 176.2 L209.8 184.6 L216.6 187.6 L223.4 186.7 L230.2 180.6 L237.0 167.7 L243.8 150.5 L250.6 128.7 L257.4 110.0 L264.2 82.4 L271.0 67.0 L277.8 55.8 L284.6 49.5 L291.4 49.6 L298.2 54.8 L305.0 60.8 L311.7 67.3 L318.5 74.6 L325.3 80.6 L332.1 83.2 L338.9 82.6 L345.7 80.9 L352.5 79.1 L359.3 77.2 L366.1 75.5 L372.9 74.2 L379.7 73.8 L386.5 82.0 L393.3 98.7 L400.1 118.4 L406.9 139.6 L413.7 161.1 L420.4 181.2 L427.2 197.2 L434.0 206.6 L440.8 207.8 L447.6 200.9 L454.4 189.0 L461.2 176.4 L468.0 167.7" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><path d="M40.0 118.0 L46.8 118.0 L53.6 118.0 L60.4 118.0 L67.2 118.0 L74.0 118.0 L80.8 118.0 L87.6 118.0 L94.3 118.0 L101.1 118.0 L107.9 118.0 L114.7 118.0 L121.5 118.0 L128.3 118.0 L135.1 118.0 L141.9 118.0 L148.7 118.0 L155.5 118.0 L162.3 118.0 L169.1 118.0 L175.9 118.0 L182.7 118.0 L189.5 118.0 L196.3 118.0 L203.0 118.0 L209.8 118.0 L216.6 118.0 L223.4 118.0 L230.2 118.0 L237.0 118.0 L243.8 118.0 L250.6 118.0 L257.4 118.0 L264.2 118.0 L271.0 118.0 L277.8 118.0 L284.6 118.0 L291.4 118.0 L298.2 118.0 L305.0 118.0 L311.7 118.0 L318.5 118.0 L325.3 118.0 L332.1 118.0 L338.9 118.0 L345.7 118.0 L352.5 118.0 L359.3 118.0 L366.1 118.0 L372.9 118.0 L379.7 118.0 L386.5 118.0 L393.3 118.0 L400.1 118.0 L406.9 118.0 L413.7 118.0 L420.4 118.0 L427.2 118.0 L434.0 118.0 L440.8 118.0 L447.6 118.0 L454.4 118.0 L461.2 118.0 L468.0 118.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="179.1" y="108.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">普通</text><text x="361.0" y="33.7" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">残差</text>
</svg>
<figcaption>图 12　两个 100 层网络训练 800 步之后的输出。灰虚线是目标，蓝线（残差）基本贴着它；橙线（普通）是一条平线，对所有输入都给同一个答案。</figcaption>
</figure>

<details class="pause"><summary>停一下：这里用的是 Adam。梯度下降那一讲说，Adam 会让梯度小的参数也迈出差不多大的步子，为什么救不了普通网络？</summary>

因为问题不只是梯度小。64 个输出几乎相等，网络等于只能给出同一个答案，把它调到平均值就到头了。这时有的点希望输出变大，有的点希望变小，64 个误差加起来正好是 0。它们又走过几乎一样的路，传回去的梯度也就互相抵消，趋向 0。

Adam 的头几步确实迈得动，可是没有把输出拉开。实测训练到第 100 步，64 个输出之间只差 $7 \times 10^{-11}$，比开始时更小；第 1 层权重的梯度也从 $6.7 \times 10^{-7}$ 掉到了 $8 \times 10^{-11}$。Adam 的步长要除以「梯度的一般大小加上一个很小的常数」，这个常数是 $10^{-8}$，用来防止除以 0。梯度还不到它的百分之一，除出来的步长也就接近 0 了。

</details>

**真实的图片分类网络。** ResNet 论文在 ImageNet（一千类图片）上做了同样的对比，下面是验证集上分错的比例：

| | 18 层 | 34 层 |
| --- | --- | --- |
| 普通网络 | 27.94% | 28.54% |
| 残差网络 | 27.88% | 25.03% |

普通网络加深以后更差，残差网络加深以后更好。18 层时两者差不多，差距是加深才拉开的。在 CIFAR-10 上，作者把残差网络加到 110 层，训了 5 次，测试误差最低 6.43%，平均 6.61%；110 层的普通网络误差超过 60%，画图时干脆没有放进去。

有一点容易误会。我们的小网络没有归一化，普通网络确实败在梯度消失和信息丢失上。论文里的普通网络每层都带归一化（用的是 BatchNorm，LayerNorm 那一讲会讲到），作者检查过，梯度的大小是正常的，**并没有消失**，可退化照样发生。所以梯度消失不是全部原因。作者的看法是，普通网络很难学出「什么都不做」，也就是第八步；他们还猜测深的普通网络收敛得特别慢。后来 Balduzzi 等人（2017）给出另一个角度：普通网络加深以后，不同输入的梯度之间越来越没有关联，最后像噪声一样，残差网络在这一点上好得多。

## 第十一步：训好以后，删掉一层会怎样

第六步说残差网络有很多条路，这件事可以直接检验：训练好以后删掉一层，看还能不能用。

先在三层的小例子里数。删掉第 2 层，就是让它的修正量变成 0，凡是要过第 2 层分支的路都断了。8 条路剩下 4 条：

$$
\begin{aligned}
&1 + w_1 + w_3 + w_1 w_3 \\
&\quad = 1 + 0.5 + 0.5 + 0.25 = 2.25
\end{aligned}
$$

残差网络少了一半的路，剩下的照样通。普通网络唯一的那条路 $w_1 w_2 w_3$ 正好要过第 2 层，这一层没了，就没有别的路可走。要让它还能算下去，只能把第 1 层的输出直接接到第 3 层，让第 3 层处理一个它训练时没收到过的数。

再看真的网络。把第十步的两个 30 层网络训好（训练误差 $4.4 \times 10^{-5}$ 和 $2.1 \times 10^{-5}$），每次跳过一层，把输入原样交给下一层，别的参数一个不动（对残差网络，这等于把那一层的修正量设成 0）：

<figure class="fig">
<svg viewBox="0 0 480 252" role="img" aria-label="训练好的 30 层网络删掉每一层之后的误差">
<line x1="52.0" y1="222.0" x2="472.0" y2="222.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="227.0" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−3</tspan></text><line x1="52.0" y1="169.5" x2="472.0" y2="169.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="174.5" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−2</tspan></text><line x1="52.0" y1="117.0" x2="472.0" y2="117.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="122.0" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">−1</tspan></text><line x1="52.0" y1="64.5" x2="472.0" y2="64.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="69.5" font-size="16" text-anchor="end" style="fill:var(--muted)">1</text><line x1="52.0" y1="12.0" x2="472.0" y2="12.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="17.0" font-size="16" text-anchor="end" style="fill:var(--muted)">10<tspan font-size="0.72em" dy="-6">1</tspan></text><rect x="53.0" y="70.5" width="5.6" height="151.5" rx="0.0" style="fill:var(--warn)"/><rect x="59.4" y="81.7" width="5.6" height="140.3" rx="0.0" style="fill:var(--accent)"/><rect x="67.0" y="68.6" width="5.6" height="153.4" rx="0.0" style="fill:var(--warn)"/><rect x="73.4" y="110.7" width="5.6" height="111.3" rx="0.0" style="fill:var(--accent)"/><rect x="81.0" y="68.9" width="5.6" height="153.1" rx="0.0" style="fill:var(--warn)"/><rect x="87.4" y="77.1" width="5.6" height="144.9" rx="0.0" style="fill:var(--accent)"/><rect x="95.0" y="44.6" width="5.6" height="177.4" rx="0.0" style="fill:var(--warn)"/><rect x="101.4" y="107.5" width="5.6" height="114.5" rx="0.0" style="fill:var(--accent)"/><rect x="109.0" y="72.9" width="5.6" height="149.1" rx="0.0" style="fill:var(--warn)"/><rect x="115.4" y="88.8" width="5.6" height="133.2" rx="0.0" style="fill:var(--accent)"/><rect x="123.0" y="68.8" width="5.6" height="153.2" rx="0.0" style="fill:var(--warn)"/><rect x="129.4" y="84.4" width="5.6" height="137.6" rx="0.0" style="fill:var(--accent)"/><rect x="137.0" y="65.7" width="5.6" height="156.3" rx="0.0" style="fill:var(--warn)"/><rect x="143.4" y="121.8" width="5.6" height="100.2" rx="0.0" style="fill:var(--accent)"/><rect x="151.0" y="67.5" width="5.6" height="154.5" rx="0.0" style="fill:var(--warn)"/><rect x="157.4" y="121.0" width="5.6" height="101.0" rx="0.0" style="fill:var(--accent)"/><rect x="165.0" y="64.8" width="5.6" height="157.2" rx="0.0" style="fill:var(--warn)"/><rect x="171.4" y="109.8" width="5.6" height="112.2" rx="0.0" style="fill:var(--accent)"/><rect x="179.0" y="68.5" width="5.6" height="153.5" rx="0.0" style="fill:var(--warn)"/><rect x="185.4" y="96.6" width="5.6" height="125.4" rx="0.0" style="fill:var(--accent)"/><rect x="193.0" y="69.6" width="5.6" height="152.4" rx="0.0" style="fill:var(--warn)"/><rect x="199.4" y="105.0" width="5.6" height="117.0" rx="0.0" style="fill:var(--accent)"/><rect x="207.0" y="68.6" width="5.6" height="153.4" rx="0.0" style="fill:var(--warn)"/><rect x="213.4" y="93.6" width="5.6" height="128.4" rx="0.0" style="fill:var(--accent)"/><rect x="221.0" y="41.0" width="5.6" height="181.0" rx="0.0" style="fill:var(--warn)"/><rect x="227.4" y="130.9" width="5.6" height="91.1" rx="0.0" style="fill:var(--accent)"/><rect x="235.0" y="52.1" width="5.6" height="169.9" rx="0.0" style="fill:var(--warn)"/><rect x="241.4" y="161.4" width="5.6" height="60.6" rx="0.0" style="fill:var(--accent)"/><rect x="249.0" y="115.4" width="5.6" height="106.6" rx="0.0" style="fill:var(--warn)"/><rect x="255.4" y="133.3" width="5.6" height="88.7" rx="0.0" style="fill:var(--accent)"/><rect x="263.0" y="22.5" width="5.6" height="199.5" rx="0.0" style="fill:var(--warn)"/><rect x="269.4" y="139.5" width="5.6" height="82.5" rx="0.0" style="fill:var(--accent)"/><rect x="277.0" y="106.8" width="5.6" height="115.2" rx="0.0" style="fill:var(--warn)"/><rect x="283.4" y="164.9" width="5.6" height="57.1" rx="0.0" style="fill:var(--accent)"/><rect x="291.0" y="80.7" width="5.6" height="141.3" rx="0.0" style="fill:var(--warn)"/><rect x="297.4" y="112.4" width="5.6" height="109.6" rx="0.0" style="fill:var(--accent)"/><rect x="305.0" y="108.5" width="5.6" height="113.5" rx="0.0" style="fill:var(--warn)"/><rect x="311.4" y="129.5" width="5.6" height="92.5" rx="0.0" style="fill:var(--accent)"/><rect x="319.0" y="152.6" width="5.6" height="69.4" rx="0.0" style="fill:var(--warn)"/><rect x="325.4" y="145.9" width="5.6" height="76.1" rx="0.0" style="fill:var(--accent)"/><rect x="333.0" y="58.6" width="5.6" height="163.4" rx="0.0" style="fill:var(--warn)"/><rect x="339.4" y="152.2" width="5.6" height="69.8" rx="0.0" style="fill:var(--accent)"/><rect x="347.0" y="51.5" width="5.6" height="170.5" rx="0.0" style="fill:var(--warn)"/><rect x="353.4" y="175.7" width="5.6" height="46.3" rx="0.0" style="fill:var(--accent)"/><rect x="361.0" y="52.2" width="5.6" height="169.8" rx="0.0" style="fill:var(--warn)"/><rect x="367.4" y="157.6" width="5.6" height="64.4" rx="0.0" style="fill:var(--accent)"/><rect x="375.0" y="93.6" width="5.6" height="128.4" rx="0.0" style="fill:var(--warn)"/><rect x="381.4" y="198.1" width="5.6" height="23.9" rx="0.0" style="fill:var(--accent)"/><rect x="389.0" y="96.9" width="5.6" height="125.1" rx="0.0" style="fill:var(--warn)"/><rect x="395.4" y="139.9" width="5.6" height="82.1" rx="0.0" style="fill:var(--accent)"/><rect x="403.0" y="42.9" width="5.6" height="179.1" rx="0.0" style="fill:var(--warn)"/><rect x="409.4" y="162.7" width="5.6" height="59.3" rx="0.0" style="fill:var(--accent)"/><rect x="417.0" y="70.4" width="5.6" height="151.6" rx="0.0" style="fill:var(--warn)"/><rect x="423.4" y="168.0" width="5.6" height="54.0" rx="0.0" style="fill:var(--accent)"/><rect x="431.0" y="75.1" width="5.6" height="146.9" rx="0.0" style="fill:var(--warn)"/><rect x="437.4" y="173.3" width="5.6" height="48.7" rx="0.0" style="fill:var(--accent)"/><rect x="445.0" y="21.6" width="5.6" height="200.4" rx="0.0" style="fill:var(--warn)"/><rect x="451.4" y="129.1" width="5.6" height="92.9" rx="0.0" style="fill:var(--accent)"/><rect x="459.0" y="36.1" width="5.6" height="185.9" rx="0.0" style="fill:var(--warn)"/><rect x="465.4" y="139.5" width="5.6" height="82.5" rx="0.0" style="fill:var(--accent)"/><line x1="52.0" y1="71.7" x2="472.0" y2="71.7" style="stroke:var(--fg);stroke-width:1.5;stroke-dasharray:5 4;fill:none"/><text x="59.0" y="244.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">1</text><text x="185.0" y="244.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">10</text><text x="325.0" y="244.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">20</text><text x="465.0" y="244.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">30</text>
</svg>
<figcaption>图 13　训练好的两个 30 层网络，每次只删第几层（横轴），剩下的误差多大（纵轴）。橙色是普通网络，蓝色是残差网络，虚线是只猜平均值的误差 0.728。</figcaption>
</figure>

普通网络删一层以后，误差的中位数是 0.84，比只猜平均值的 0.728 还差，30 层里有 21 层是这样。原因是后面的层只见过「上一层换好之后」的向量，突然收到没换过的，就完全看不懂了。残差网络的中位数是 0.056，没有一层删掉后比瞎猜还差，最糟的是第 3 层，误差 0.58。大多数层只在主干上改了一点，少了它，后面收到的向量和原来差不多。

换 6 组随机数各做一遍，具体数字会变，差别一直在：普通网络每次有 21 到 25 层删掉后比只猜平均值还差，残差网络是 0 到 6 层，而且误差的中位数每次都在 0.04 到 0.1 之间。残差网络里最怕删的，每次都是前 4 层里的一层，它们的修正量平均也比后面的层大一些。

Veit 等人（2016）在图片分类网络上做过同样的实验：删掉 VGG（一种没有残差连接的网络）的任何一层，准确率都掉到随机乱猜的水平；110 层的残差网络也一次删一处，绝大多数地方删掉以后几乎看不出变化。他们还测出，训练时大部分梯度来自比较短的路，只有 10 到 34 层深。原因在第六步里能看到一半：单独一条路，过的分支越多，乘的小数越多，贡献越小。过很多分支的路虽然条数多，但他们测到单条路的梯度缩小得更快，合起来仍然很少。

## 第十二步：Transformer 里的残差流

大模型的每一层有两个部件，注意力和 MLP，外面各包一个残差连接：

$$
\begin{aligned}
x &\leftarrow x + \operatorname{Attention}(\operatorname{Norm}(x)) \\
x &\leftarrow x + \operatorname{MLP}(\operatorname{Norm}(x))
\end{aligned}
$$

Norm 是归一化，把向量的长短调匀，LayerNorm 那一讲专门讲，这里先当它不存在。Meta 公开的 Llama 3 代码里，一层的计算就是这么两行：

```python
h = x + self.attention(self.attention_norm(x), start_pos, freqs_cis, mask)
out = h + self.feed_forward(self.ffn_norm(h))
```

两行开头的 `x +` 和 `h +`，就是这一讲讲的加号。（第一行括号里后三个参数管的是从第几个位置算起、位置编码和遮罩，这里不用管。）

注意力和 MLP 那两讲其实已经手算过一次了。「粮油 店 买了 小米」里的「小米」，查表得到 $(0.5,\ 0.5)$；注意力算出修正量 $(0.236,\ 1.157)$，加上去是 $(0.736,\ 1.657)$；MLP 再算出修正量 $(-0.421,\ 0.657)$，加上去是 $(0.315,\ 2.314)$：

<figure class="fig">
<svg viewBox="0 0 480 216" role="img" aria-label="小米的向量沿着残差流走过注意力和 MLP">
<line x1="14.0" y1="150.0" x2="200.0" y2="150.0" style="stroke:var(--accent);stroke-width:7;fill:none"/><line x1="190.0" y1="150.0" x2="456.0" y2="150.0" style="stroke:var(--accent);stroke-width:7;fill:none"/><path d="M470.0 150.0 L456.3 156.1 L456.3 143.9 z" style="fill:var(--accent)"/><circle cx="52.0" cy="150.0" r="7" style="fill:var(--accent)"/><text x="52.0" y="182.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">(0.5, 0.5)</text><text x="52.0" y="206.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">查表之后</text><circle cx="236.0" cy="150.0" r="7" style="fill:var(--accent)"/><text x="236.0" y="182.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">(0.736, 1.657)</text><text x="236.0" y="206.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">过了注意力</text><circle cx="414.0" cy="150.0" r="7" style="fill:var(--accent)"/><text x="414.0" y="182.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">(0.315, 2.314)</text><text x="414.0" y="206.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">过了 MLP</text><rect x="100.0" y="32.0" width="88.0" height="34.0" rx="7" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.5"/><text x="144.0" y="55.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">注意力</text><line x1="118.0" y1="145.0" x2="118.0" y2="77.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M118.0 68.0 L122.1 77.1 L113.9 77.1 z" style="fill:var(--muted)"/><line x1="170.0" y1="66.0" x2="170.0" y2="133.0" style="stroke:var(--ok);stroke-width:3;fill:none"/><path d="M170.0 143.0 L165.5 133.0 L174.5 133.0 z" style="fill:var(--ok)"/><text x="110.0" y="112.0" font-size="16" text-anchor="end" style="fill:var(--muted)">读</text><text x="178.0" y="100.0" font-size="16" text-anchor="start" style="fill:var(--ok)">写</text><text x="144.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">+ (0.236, 1.157)</text><rect x="281.0" y="32.0" width="88.0" height="34.0" rx="7" style="fill:var(--paper);stroke:var(--muted);stroke-width:1.5"/><text x="325.0" y="55.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">MLP</text><line x1="299.0" y1="145.0" x2="299.0" y2="77.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M299.0 68.0 L303.1 77.1 L294.9 77.1 z" style="fill:var(--muted)"/><line x1="351.0" y1="66.0" x2="351.0" y2="133.0" style="stroke:var(--ok);stroke-width:3;fill:none"/><path d="M351.0 143.0 L346.5 133.0 L355.5 133.0 z" style="fill:var(--ok)"/><text x="291.0" y="112.0" font-size="16" text-anchor="end" style="fill:var(--muted)">读</text><text x="359.0" y="100.0" font-size="16" text-anchor="start" style="fill:var(--ok)">写</text><text x="325.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">+ (−0.421, 0.657)</text>
</svg>
<figcaption>图 14　「小米」的向量走过一层 Transformer。蓝色横线是残差流，注意力和 MLP 各从里面读一次，再把绿色的修正量写回去。</figcaption>
</figure>

Llama-3-8B 有 32 层，每层加两次，一共加 64 次。把它们写在一行里，最后的向量就是

$$
x_{\text{最后}} = x_{\text{查表}} + F_1 + F_2 + \cdots + F_{64}
$$

每个 $F$ 是一次修正量。第五步的小例子也是这样：$1 + 1 + 1.5 + 2.25 = 5.75$，开头的 1 加上三层的修正量。

这条从头通到尾的主干，就是「为什么要叠很多层」那一讲说的**残差流**：每个 token 一条，每个部件从里面读一点，再写回一点，像很多人轮流在同一块白板上添字，而不是每个人都擦掉重写。所以第 30 层的注意力头，照样读得到第 1 层写下的东西，除非中间有哪一层特意写了一笔把它抵消掉。归纳头就是一个例子：它读的「我前面是谁」，正是前面的层写下的。

由此能看懂三件事：

- **为什么每一层的向量都一样长。** 两个向量要一样长才能相加。2017 年的 Transformer 论文明说，为了方便残差连接，所有部件的输出都统一成 512 维；Llama-3-8B 从第 1 层到第 32 层都是 4096 维，也是这个道理。
- **为什么 Norm 写在括号里面。** 放在里面，它只处理分支，主干上只有加法，直达通路保持是 1。如果放在主干上，每过一次都会把主干除以一个数，就又回到了连乘。2017 年的 Transformer 是放在主干上的，GPT-2 把它移到了每个部件的输入端，后来的 Llama 也是这样。
- **为什么 Transformer 少不了它。** Dong 等人（2021）证明，只有注意力、没有残差连接和 MLP 时，每过一层，各个 token 的向量就更像一些，很快变得几乎完全一样，速度比指数还快（论文叫「双指数」）。这就是第九步的「三条线并成一条」，只不过主角从不同的输入换成了同一句话里的不同 token。

## 实验里讲了什么

0. **两种网络。** 每层一个数，拖层数和 $w$，看 0.1 的变化传到最后剩多少；再勾上「一正一负」和「除以 $\sqrt{L}$」，对应第七步。
1. **梯度。** 16 维的真网络，刚初始化时每层收到多大的梯度；取消「除以 $\sqrt{L}$」，看残差网络爆炸。
2. **不同输入变得一样。** 每层的平均余弦相似度，最后一层向量的热力图，以及 64 个输出之间还差多少。
3. **真的训练。** 6 层、30 层、100 层，两种网络同时训练，看训练误差和拟合曲线。
4. **删掉一层。** 训好两个 30 层网络，逐层跳过，看误差。
5. **展开连乘。** 按穿过几个分支把路归类，看各自的贡献；点层号删掉一层，看少了哪些路。

## 和前后两讲的关系

上一讲过拟合讲的是训练误差低、新数据上误差高；这一讲讲另一种失败，连训练误差都降不下来，以及一个加号怎样解决它。注意力和 MLP 那两讲里的残差，到这里有了完整的解释。

这一讲反复用到「每层的导数连乘」，都是在每层一个数的网络上手算的。真实的网络每层有成千上万个数，还有分叉和汇合，怎样一次算出所有参数的梯度，就是下一讲反向传播。再下一讲 LayerNorm 接着讲主干上的另一个问题：每层都往上加，向量会越来越长。

## 延伸阅读

- Kaiming He et al., *Deep Residual Learning for Image Recognition* (2015)，arXiv 1512.03385，ResNet 原论文，退化现象见图 1，ImageNet 对比见表 2
- Kaiming He et al., *Identity Mappings in Deep Residual Networks* (2016)，arXiv 1603.05027，推导直达通路，并训练了 1001 层的网络
- Rupesh K. Srivastava et al., *Highway Networks* (2015)，arXiv 1505.00387，带门控的跳跃连接，比 ResNet 早几个月
- Andreas Veit et al., *Residual Networks Behave Like Ensembles of Relatively Shallow Networks* (2016)，arXiv 1605.06431，展开成 $2^n$ 条路和删层实验
- David Balduzzi et al., *The Shattered Gradients Problem* (2017)，arXiv 1702.08591
- Hao Li et al., *Visualizing the Loss Landscape of Neural Nets* (2018)，arXiv 1712.09913，有无残差连接的损失地形对比
- Yihe Dong et al., *Attention is Not All You Need: Pure Attention Loses Rank Doubly Exponentially with Depth* (2021)，arXiv 2103.03404
- Nelson Elhage et al., *A Mathematical Framework for Transformer Circuits* (2021)，残差流这个说法的系统讲解
