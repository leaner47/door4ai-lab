---
title: "梯度下降是什么：模型是怎么把参数一点点调对的"
description: "用四次排队买奶茶的记录，从只有一个参数的模型算起：把参数挪一点点、看损失变多少，得到斜率；朝下坡迈一步，再迈四步；学习率的上限是怎么推出来的；加上第二个参数以后，梯度为什么是下山最快的方向；再用同一组数手算小批量、Momentum 和 Adam。七个可交互实验。"
pubDate: 2026-10-16
updatedDate: 2026-12-28
tags: ["训练", "梯度下降", "学习率", "SGD", "Adam"]
lab: /labs/gradient-descent/
series: ai-mastery
order: 20
---

<!-- 本文由 labs-src/gradient-descent/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

训练一个模型，就是找一组让损失最小的参数，**损失**是一个数，表示模型错了多少。梯度下降的做法像蒙着眼下山：看不见整座山，只摸得到脚下哪边最陡，就朝下坡最陡的方向迈一小步，再摸、再迈，直到脚下变平。写成公式只有一行：

$$
\theta \leftarrow \theta - \eta\,\nabla L(\theta)
$$

$\theta$（theta）是全部参数，$L$ 是损失，$\nabla L$ 是梯度，它说明哪边是上坡、有多陡，$\eta$（eta）是学习率，决定一步迈多大。箭头 $\leftarrow$ 的意思是「用右边算出来的值替换左边」。下面用四次排队买奶茶的记录，把这几个符号一个一个算出来。

## 第一步：最小的模型，只有一个参数

上一讲末尾留了一个问题：$W_Q$、$W_{\text{up}}$ 这些矩阵里的数是哪来的？真实模型里这样的数有几十亿个，我们先看一个只有一个数的模型。

一家奶茶店，你记下了四次排队的情况：

| 第几次 | 前面的人数 $x$ | 等了多久 $y$（min） |
| --- | --- | --- |
| 1 | 1 | 3 |
| 2 | 1 | 5 |
| 3 | 2 | 5 |
| 4 | 2 | 7 |

现在想知道：前面有 $x$ 个人时，大概要等多久？最简单的猜法是「每个人花的时间都一样」：

$$
\hat y = w\,x
$$

$\hat y$（读作「y hat」）是模型猜的等待时间，$w$ 是每个人要花几 min。$x$ 和 $y$ 是已经记下来的，不能改；能改的只有 $w$，它就是这个模型唯一的**参数**。训练这个模型，就是给 $w$ 找一个合适的值。

先随便取 $w = 1$，也就是猜每个人 1 min。前面 1 个人猜 $1 \times 1 = 1$ min，前面 2 个人猜 $1 \times 2 = 2$ min：

<figure class="fig">
<svg viewBox="0 0 480 294" role="img" aria-label="四条排队记录和 w 等于 1 的直线，虚线是每条记录差多少">
<line x1="44.0" y1="252.0" x2="464.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="38.0" x2="44.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="205.5" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="367.1" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="37.0" y="257.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="37.0" y="203.5" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><text x="37.0" y="150.0" font-size="14" text-anchor="end" style="fill:var(--muted)">4</text><text x="37.0" y="96.5" font-size="14" text-anchor="end" style="fill:var(--muted)">6</text><text x="37.0" y="43.0" font-size="14" text-anchor="end" style="fill:var(--muted)">8</text><text x="464.0" y="290.0" font-size="15" text-anchor="end" style="fill:var(--muted)">前面的人数 <tspan font-style="italic">x</tspan></text><text x="8.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--muted)">等待时间 <tspan font-style="italic">y</tspan>（min）</text><line x1="44.0" y1="252.0" x2="464.0" y2="182.5" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><line x1="198.5" y1="171.8" x2="198.5" y2="225.2" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="198.5" cy="171.8" r="6" style="fill:var(--fg)"/><text x="189.5" y="203.5" font-size="15" text-anchor="end" style="fill:var(--muted)">差 2</text><line x1="212.5" y1="118.2" x2="212.5" y2="225.2" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="212.5" cy="118.2" r="6" style="fill:var(--fg)"/><text x="221.5" y="176.8" font-size="15" text-anchor="start" style="fill:var(--muted)">差 4</text><line x1="360.1" y1="118.2" x2="360.1" y2="198.5" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="360.1" cy="118.2" r="6" style="fill:var(--fg)"/><text x="351.1" y="163.4" font-size="15" text-anchor="end" style="fill:var(--muted)">差 3</text><line x1="374.1" y1="64.8" x2="374.1" y2="198.5" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:4 3;fill:none"/><circle cx="374.1" cy="64.8" r="6" style="fill:var(--fg)"/><text x="383.1" y="136.6" font-size="15" text-anchor="start" style="fill:var(--muted)">差 5</text><text x="464.0" y="214.5" font-size="16" text-anchor="end" style="fill:var(--accent)"><tspan font-style="italic">w</tspan> = 1：<tspan font-style="italic">ŷ</tspan> = <tspan font-style="italic">x</tspan></text>
</svg>
<figcaption>图 1　圆点是四条记录，蓝线是 <i>w</i> = 1 时模型的猜测。虚线是每一次差了几 min，全都猜少了。（同一个人数的两条记录左右错开了一点，免得虚线重叠。）</figcaption>
</figure>

四次都猜少了，说明 $w = 1$ 不好。要改进它，先得把「不好」变成一个数。

## 第二步：给「错多少」打一个分

猜的减去真实的，叫**误差**，记作 $e = \hat y - y$。误差是负的表示猜少了，是正的表示猜多了。$w = 1$ 时：

| 第几次 | $x$ | $y$ | $\hat y = wx$ | $e = \hat y - y$ | $e^2$ |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 3 | $1 \times 1 = 1$ | $1 - 3 = -2$ | $4$ |
| 2 | 1 | 5 | $1 \times 1 = 1$ | $1 - 5 = -4$ | $16$ |
| 3 | 2 | 5 | $1 \times 2 = 2$ | $2 - 5 = -3$ | $9$ |
| 4 | 2 | 7 | $1 \times 2 = 2$ | $2 - 7 = -5$ | $25$ |

四个误差要合成一个分数。直接相加不行，一次多猜 2、一次少猜 2，加起来是 0，看上去像没猜错。所以先平方：平方之后没有负数，而且错得越多罚得越重（错 2 罚 4，错 4 罚 16）。再取平均：

$$
L = \frac{4 + 16 + 9 + 25}{4} = \frac{54}{4} = 13.5
$$

这个分数就是**损失**（loss），用 $L$ 表示。平方再平均的这种算法叫均方误差（MSE）。损失越小，猜得越准；0 表示全部猜对。大模型预测下一个 token 时换成另一种算法（交叉熵，「为什么要叠很多层」那一讲用过的 $-\ln p$ 就是它，预训练那一讲会细算），作用相同：把「错多少」变成一个数。

## 第三步：每个 $w$ 对应一个损失，连起来是一条曲线

四条记录不会变，$w$ 一变，四个猜测就跟着变，损失也跟着变。所以损失是 $w$ 的函数，写成 $L(w)$。把上面的算法对几个整数各做一遍：

| $w$ | $0$ | $1$ | $2$ | $3$ | $4$ | $5$ |
| --- | --- | --- | --- | --- | --- | --- |
| 损失 $L$ | $27$ | $13.5$ | $5$ | $1.5$ | $3$ | $9.5$ |

$w$ 从 0 加到 3，损失一路下降，再加又升上去了。中间的 $w$ 也能算。把四条记录的 $(wx - y)^2$ 逐个展开：

$$
\begin{aligned}
(w - 3)^2 &= w^2 - 6w + 9 \\
(w - 5)^2 &= w^2 - 10w + 25 \\
(2w - 5)^2 &= 4w^2 - 20w + 25 \\
(2w - 7)^2 &= 4w^2 - 28w + 49
\end{aligned}
$$

四行加起来是 $10w^2 - 64w + 108$，除以 4：

$$
L(w) = 2.5\,w^2 - 16\,w + 27
$$

代入 $w = 1$ 验算：$2.5 - 16 + 27 = 13.5$，和第二步一致。画出来是一个碗：

<figure class="fig">
<svg viewBox="0 0 480 302" role="img" aria-label="损失随 w 变化的曲线，是一个开口向上的碗">
<line x1="44.0" y1="258.0" x2="464.0" y2="258.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="38.0" x2="44.0" y2="258.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="114.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="184.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="254.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="324.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="394.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="37.0" y="263.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="37.0" y="184.4" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><text x="37.0" y="105.9" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><text x="464.0" y="296.0" font-size="15" text-anchor="end" style="fill:var(--muted)">参数 <tspan font-style="italic">w</tspan></text><text x="8.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失 <tspan font-style="italic">L</tspan></text><polyline points="44.0,45.9 47.5,52.1 51.0,58.2 54.5,64.3 58.0,70.2 61.5,76.1 65.0,81.8 68.5,87.5 72.0,93.0 75.5,98.5 79.0,103.8 82.5,109.1 86.0,114.2 89.5,119.3 93.0,124.2 96.5,129.1 100.0,133.9 103.5,138.5 107.0,143.1 110.5,147.6 114.0,151.9 117.5,156.2 121.0,160.4 124.5,164.5 128.0,168.4 131.5,172.3 135.0,176.1 138.5,179.8 142.0,183.4 145.5,186.8 149.0,190.2 152.5,193.5 156.0,196.7 159.5,199.8 163.0,202.8 166.5,205.7 170.0,208.5 173.5,211.2 177.0,213.8 180.5,216.3 184.0,218.7 187.5,221.0 191.0,223.2 194.5,225.3 198.0,227.4 201.5,229.3 205.0,231.1 208.5,232.8 212.0,234.4 215.5,236.0 219.0,237.4 222.5,238.7 226.0,239.9 229.5,241.1 233.0,242.1 236.5,243.0 240.0,243.9 243.5,244.6 247.0,245.2 250.5,245.8 254.0,246.2 257.5,246.6 261.0,246.8 264.5,247.0 268.0,247.0 271.5,247.0 275.0,246.8 278.5,246.6 282.0,246.2 285.5,245.8 289.0,245.2 292.5,244.6 296.0,243.9 299.5,243.0 303.0,242.1 306.5,241.1 310.0,239.9 313.5,238.7 317.0,237.4 320.5,236.0 324.0,234.4 327.5,232.8 331.0,231.1 334.5,229.3 338.0,227.4 341.5,225.3 345.0,223.2 348.5,221.0 352.0,218.7 355.5,216.3 359.0,213.8 362.5,211.2 366.0,208.5 369.5,205.7 373.0,202.8 376.5,199.8 380.0,196.7 383.5,193.5 387.0,190.2 390.5,186.8 394.0,183.4 397.5,179.8 401.0,176.1 404.5,172.3 408.0,168.4 411.5,164.5 415.0,160.4 418.5,156.2 422.0,151.9 425.5,147.6 429.0,143.1 432.5,138.5 436.0,133.9 439.5,129.1 443.0,124.2 446.5,119.3 450.0,114.2 453.5,109.1 457.0,103.8 460.5,98.5 464.0,93.0" style="stroke:var(--fg);stroke-width:2.5;fill:none" stroke-linejoin="round"/><circle cx="44.0" cy="45.9" r="6" style="fill:var(--accent)"/><text x="56.0" y="49.9" font-size="16" text-anchor="start" style="fill:var(--accent)">27</text><circle cx="114.0" cy="151.9" r="6" style="fill:var(--accent)"/><text x="126.0" y="155.9" font-size="16" text-anchor="start" style="fill:var(--accent)">13.5</text><circle cx="184.0" cy="218.7" r="6" style="fill:var(--accent)"/><text x="196.0" y="222.7" font-size="16" text-anchor="start" style="fill:var(--accent)">5</text><circle cx="254.0" cy="246.2" r="6" style="fill:var(--accent)"/><text x="254.0" y="232.2" font-size="16" text-anchor="middle" style="fill:var(--accent)">1.5</text><circle cx="324.0" cy="234.4" r="6" style="fill:var(--accent)"/><text x="324.0" y="220.4" font-size="16" text-anchor="middle" style="fill:var(--accent)">3</text><circle cx="394.0" cy="183.4" r="6" style="fill:var(--accent)"/><text x="382.0" y="179.4" font-size="16" text-anchor="end" style="fill:var(--accent)">9.5</text><line x1="268.0" y1="251.0" x2="268.0" y2="258.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="272.0" y="296.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">谷底 3.2</text>
</svg>
<figcaption>图 2　横轴是参数 <i>w</i>，纵轴是损失 <i>L</i>。六个蓝点是表里算过的，把所有 <i>w</i> 的损失连起来，是一个碗。</figcaption>
</figure>

谷底在 $w = 3.2$，损失是 1.4（现在先从图上看，第五步会算出它为什么正好是 3.2）。能把整条曲线画出来，答案一眼就看到了。真实模型做不到：每个参数只试 10 个值，两个参数就有 $10 \times 10 = 100$ 种搭配，10 个参数有 $10^{10}$ 种，几十亿个参数永远试不完。我们需要一种办法，**只看当前这一点附近，就知道该往哪边走**。

## 第四步：把 $w$ 挪一点点，看损失变多少

站在 $w = 1$，损失是 13.5。把 $w$ 往右挪一段，记作 $\Delta$（delta，「变化了多少」），再算一次损失，看变了多少。先挪 $\Delta = 1$：损失变成 $L(2) = 5$，变化 $5 - 13.5 = -8.5$。

可是挪了 1 这么远，看到的已经是 1 到 2 这一大段的平均情况。想知道脚下有多陡，就要挪得更少。挪得少，损失的变化也小，所以要除以 $\Delta$，换算成「每挪 1 会变多少」，才好比较：

| 挪多少 $\Delta$ | $L(1 + \Delta)$ | 损失的变化 | 变化 $\div\,\Delta$ |
| --- | --- | --- | --- |
| $1$ | $5$ | $-8.5$ | $-8.5$ |
| $0.1$ | $12.425$ | $-1.075$ | $-10.75$ |
| $0.01$ | $13.39025$ | $-0.10975$ | $-10.975$ |
| $0.001$ | $13.4890025$ | $-0.0109975$ | $-10.9975$ |

最后一列越来越接近 $-11$。这个数叫曲线在 $w = 1$ 处的**斜率**，写作 $L'(1) = -11$。

<figure class="fig">
<svg viewBox="0 0 480 310" role="img" aria-label="从 w 等于 1 往右挪 1 的割线，和紧贴曲线的切线">
<line x1="44.0" y1="268.0" x2="464.0" y2="268.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="38.0" x2="44.0" y2="268.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="158.5" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="254.0" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.5</text><text x="349.5" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="444.9" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2.5</text><text x="37.0" y="273.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="37.0" y="168.5" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><text x="37.0" y="63.9" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><text x="464.0" y="306.0" font-size="15" text-anchor="end" style="fill:var(--muted)">参数 <tspan font-style="italic">w</tspan></text><text x="8.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失 <tspan font-style="italic">L</tspan></text><polyline points="44.0,48.5 47.5,51.1 51.0,53.8 54.5,56.4 58.0,59.0 61.5,61.7 65.0,64.2 68.5,66.8 72.0,69.4 75.5,71.9 79.0,74.4 82.5,76.9 86.0,79.4 89.5,81.9 93.0,84.3 96.5,86.7 100.0,89.1 103.5,91.5 107.0,93.9 110.5,96.3 114.0,98.6 117.5,100.9 121.0,103.2 124.5,105.5 128.0,107.8 131.5,110.0 135.0,112.3 138.5,114.5 142.0,116.7 145.5,118.9 149.0,121.0 152.5,123.2 156.0,125.3 159.5,127.4 163.0,129.5 166.5,131.6 170.0,133.7 173.5,135.7 177.0,137.7 180.5,139.7 184.0,141.7 187.5,143.7 191.0,145.7 194.5,147.6 198.0,149.5 201.5,151.4 205.0,153.3 208.5,155.2 212.0,157.0 215.5,158.8 219.0,160.7 222.5,162.5 226.0,164.2 229.5,166.0 233.0,167.7 236.5,169.5 240.0,171.2 243.5,172.9 247.0,174.5 250.5,176.2 254.0,177.8 257.5,179.4 261.0,181.1 264.5,182.6 268.0,184.2 271.5,185.8 275.0,187.3 278.5,188.8 282.0,190.3 285.5,191.8 289.0,193.2 292.5,194.7 296.0,196.1 299.5,197.5 303.0,198.9 306.5,200.3 310.0,201.6 313.5,203.0 317.0,204.3 320.5,205.6 324.0,206.9 327.5,208.2 331.0,209.4 334.5,210.7 338.0,211.9 341.5,213.1 345.0,214.2 348.5,215.4 352.0,216.6 355.5,217.7 359.0,218.8 362.5,219.9 366.0,221.0 369.5,222.0 373.0,223.1 376.5,224.1 380.0,225.1 383.5,226.1 387.0,227.1 390.5,228.0 394.0,228.9 397.5,229.9 401.0,230.8 404.5,231.6 408.0,232.5 411.5,233.4 415.0,234.2 418.5,235.0 422.0,235.8 425.5,236.6 429.0,237.3 432.5,238.1 436.0,238.8 439.5,239.5 443.0,240.2 446.5,240.9 450.0,241.5 453.5,242.2 457.0,242.8 460.5,243.4 464.0,244.0" style="stroke:var(--fg);stroke-width:2.5;fill:none" stroke-linejoin="round"/><line x1="72.6" y1="75.1" x2="368.5" y2="253.4" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><line x1="158.5" y1="126.9" x2="349.5" y2="215.7" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:6 4;fill:none"/><line x1="158.5" y1="126.9" x2="349.5" y2="126.9" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="349.5" y1="126.9" x2="349.5" y2="215.7" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="254.0" y="117.9" font-size="15" text-anchor="middle" style="fill:var(--muted)">往右 1</text><text x="357.5" y="172.6" font-size="15" text-anchor="start" style="fill:var(--muted)">往下 8.5</text><circle cx="158.5" cy="126.9" r="6" style="fill:var(--accent)"/><circle cx="349.5" cy="215.7" r="5" style="fill:var(--muted)"/><text x="148.5" y="145.9" font-size="16" text-anchor="end" style="fill:var(--accent)"><tspan font-style="italic">w</tspan> = 1</text><text x="251.5" y="215.3" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">斜率 −11</text>
</svg>
<figcaption>图 3　灰色虚线是挪了 1 的结果：往右 1，往下 8.5。挪得越少，灰线就越贴近橙线。橙线刚好擦过 <i>w</i> = 1 这一点，它的斜率是 −11。</figcaption>
</figure>

斜率说了两件事：

- **正负是方向。** 负号表示往右走损失会降，正号表示往右走损失会升。
- **大小是陡不陡。** $-11$ 表示在这附近，$w$ 每增加 0.01，损失大约降 $0.01 \times 11 = 0.11$。表里真实的变化是 $-0.10975$，很接近。

## 第五步：不用试，直接算出斜率

每次都试着挪一下太麻烦。把 $\Delta$ 留在式子里，可以一次算出任何 $w$ 处的斜率。

**(1) 写出变化。** 把 $w + \Delta$ 和 $w$ 分别代进 $L$，再相减。两个 27 抵消了，$-16(w + \Delta)$ 减去 $-16w$ 只剩 $-16\Delta$：

$$
\begin{aligned}
&L(w + \Delta) - L(w) \\
&= 2.5\left[(w + \Delta)^2 - w^2\right] - 16\,\Delta
\end{aligned}
$$

**(2) 展开平方。** $(w + \Delta)^2 = w^2 + 2w\Delta + \Delta^2$，减去 $w^2$ 剩下 $2w\Delta + \Delta^2$：

$$
\begin{aligned}
&= 2.5\,(2w\Delta + \Delta^2) - 16\,\Delta \\
&= 5w\,\Delta + 2.5\,\Delta^2 - 16\,\Delta
\end{aligned}
$$

**(3) 除以 $\Delta$。** 每一项都约掉一个 $\Delta$：

$$
\frac{L(w + \Delta) - L(w)}{\Delta} = 5w - 16 + 2.5\,\Delta
$$

**(4) 让 $\Delta$ 缩到 0。** 最后一项跟着变成 0，剩下的就是斜率：

$$
L'(w) = 5w - 16
$$

验算：$w = 1$ 时 $5 - 16 = -11$，正是上一步逼近的数。$\Delta = 1$ 时第 (3) 步的式子等于 $-11 + 2.5 = -8.5$，也和表里第一行一样。这个「让 $\Delta$ 缩到 0」得到的斜率，数学里叫**导数**。

谷底也能算了。碗底是平的，往左往右都不是下坡，所以那里斜率是 0：$5w - 16 = 0$，$w = 16 / 5 = 3.2$，正是图 2 里看到的位置。损失是 $2.5 \times 3.2^2 - 16 \times 3.2 + 27 = 1.4$。

还可以换个角度看 $-11$ 从哪来。损失是四条记录的平均，斜率也是四条记录各出一份，再平均。单看一条：$w$ 增加 $\Delta$，猜测 $wx$ 增加 $x\Delta$，误差从 $e$ 变成 $e + x\Delta$，误差的平方变化

$$
(e + x\Delta)^2 - e^2 = 2e\,x\,\Delta + x^2\Delta^2
$$

除以 $\Delta$，再让 $\Delta$ 缩到 0，剩下 $2\,e\,x$。所以

$$
L'(w) = \text{每条记录的 } 2\,e\,x \text{ 取平均}
$$

用 $w = 1$ 的四个误差算一遍：

| 第几次 | $x$ | $e$ | $2\,e\,x$ |
| --- | --- | --- | --- |
| 1 | 1 | $-2$ | $2 \times (-2) \times 1 = -4$ |
| 2 | 1 | $-4$ | $2 \times (-4) \times 1 = -8$ |
| 3 | 2 | $-3$ | $2 \times (-3) \times 2 = -12$ |
| 4 | 2 | $-5$ | $2 \times (-5) \times 2 = -20$ |

平均是 $(-4 - 8 - 12 - 20) / 4 = -44 / 4 = -11$，又对上了。每条记录都在投票：「照我看，$w$ 该往哪边改、改多急」，斜率是票的平均。后面讲小批量时会用到这个看法。

<details class="pause"><summary>停一下：<i>w</i> = 4 时斜率是多少？应该往哪边走？</summary>

$L'(4) = 5 \times 4 - 16 = 4$，是正的，往右走损失会升，所以该往左走。图 2 里 $w = 4$ 在谷底 3.2 的右边，往左正是下坡。

</details>

## 第六步：朝下坡迈一步

现在可以动 $w$ 了。规则是：

- 斜率为负，右边是下坡，$w$ 要**增加**；
- 斜率为正，左边是下坡，$w$ 要**减少**。

两种情况都是朝斜率的**反方向**走，所以写成一个减号就够了。走多远？让步子和斜率成正比：坡陡就多走一点，坡缓就少走一点。比例是一个自己定的小数 $\eta$，就是**学习率**：

$$
w \leftarrow w - \eta\,L'(w)
$$

取 $\eta = 0.1$，从 $w = 0$ 出发（相当于一开始猜「不用等」）。斜率是 $5 \times 0 - 16 = -16$，所以

$$
w = 0 - 0.1 \times (-16) = 0 + 1.6 = 1.6
$$

损失从 $L(0) = 27$ 降到 $L(1.6) = 2.5 \times 2.56 - 16 \times 1.6 + 27 = 7.8$。

<figure class="fig">
<svg viewBox="0 0 480 320" role="img" aria-label="从 w 等于 0 出发，沿下坡方向迈出第一步">
<line x1="44.0" y1="252.0" x2="464.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="38.0" x2="44.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="75.1" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="152.9" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="230.7" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="308.4" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="386.2" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="464.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="37.0" y="257.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="37.0" y="185.7" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><text x="37.0" y="114.3" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><text x="37.0" y="43.0" font-size="14" text-anchor="end" style="fill:var(--muted)">30</text><text x="464.0" y="290.0" font-size="15" text-anchor="end" style="fill:var(--muted)">参数 <tspan font-style="italic">w</tspan></text><text x="8.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失 <tspan font-style="italic">L</tspan></text><polyline points="61.5,38.9 65.0,44.3 68.5,49.6 72.0,54.8 75.5,60.0 79.0,65.1 82.5,70.1 86.0,75.0 89.5,79.9 93.0,84.7 96.5,89.4 100.0,94.1 103.5,98.7 107.0,103.2 110.5,107.6 114.0,112.0 117.5,116.3 121.0,120.5 124.5,124.7 128.0,128.8 131.5,132.8 135.0,136.7 138.5,140.6 142.0,144.4 145.5,148.1 149.0,151.7 152.5,155.3 156.0,158.8 159.5,162.2 163.0,165.6 166.5,168.9 170.0,172.1 173.5,175.2 177.0,178.3 180.5,181.3 184.0,184.2 187.5,187.1 191.0,189.9 194.5,192.6 198.0,195.2 201.5,197.8 205.0,200.3 208.5,202.7 212.0,205.0 215.5,207.3 219.0,209.5 222.5,211.6 226.0,213.7 229.5,215.7 233.0,217.6 236.5,219.4 240.0,221.2 243.5,222.9 247.0,224.5 250.5,226.1 254.0,227.6 257.5,229.0 261.0,230.3 264.5,231.6 268.0,232.8 271.5,233.9 275.0,234.9 278.5,235.9 282.0,236.8 285.5,237.6 289.0,238.4 292.5,239.1 296.0,239.7 299.5,240.2 303.0,240.7 306.5,241.1 310.0,241.4 313.5,241.7 317.0,241.9 320.5,242.0 324.0,242.0 327.5,242.0 331.0,241.9 334.5,241.7 338.0,241.4 341.5,241.1 345.0,240.7 348.5,240.2 352.0,239.7 355.5,239.1 359.0,238.4 362.5,237.6 366.0,236.8 369.5,235.9 373.0,234.9 376.5,233.9 380.0,232.8 383.5,231.6 387.0,230.3 390.5,229.0 394.0,227.6 397.5,226.1 401.0,224.5 404.5,222.9 408.0,221.2 411.5,219.4 415.0,217.6 418.5,215.7 422.0,213.7 425.5,211.6 429.0,209.5 432.5,207.3 436.0,205.0 439.5,202.7 443.0,200.3 446.5,197.8 450.0,195.2 453.5,192.6 457.0,189.9 460.5,187.1 464.0,184.2" style="stroke:var(--fg);stroke-width:2.5;fill:none" stroke-linejoin="round"/><line x1="61.1" y1="38.9" x2="117.9" y2="122.2" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><text x="113.1" y="91.6" font-size="16" text-anchor="start" style="fill:var(--warn)">斜率 −16：往右是下坡</text><line x1="75.1" y1="59.4" x2="75.1" y2="252.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><line x1="199.6" y1="196.4" x2="199.6" y2="296.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><circle cx="75.1" cy="59.4" r="6" style="fill:var(--accent)"/><circle cx="199.6" cy="196.4" r="6" style="fill:var(--accent)"/><line x1="75.1" y1="288.0" x2="190.8" y2="288.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M199.6 288.0 L189.5 292.5 L189.5 283.5 z" style="fill:var(--warn)"/><text x="137.3" y="311.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">往右走 1.6</text><text x="210.6" y="191.4" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">w</tspan> = 1.6，损失 7.8</text>
</svg>
<figcaption>图 4　看橙线：<i>w</i> = 0 处斜率是 −16，右边是下坡。橙色箭头是这一步，0.1 × 16 = 1.6，走到第二个蓝点。</figcaption>
</figure>

## 第七步：再走四步

到了新位置，斜率变了，就重新算一次斜率，再走一步。规则和 $\eta$ 都不变：

| 步数 | $w$ | 损失 $L$ | 这里的斜率 | 下一步走 |
| --- | --- | --- | --- | --- |
| 0 | $0$ | $27$ | $5 \times 0 - 16 = -16$ | $-0.1 \times (-16) = +1.6$ |
| 1 | $1.6$ | $7.8$ | $5 \times 1.6 - 16 = -8$ | $-0.1 \times (-8) = +0.8$ |
| 2 | $2.4$ | $3$ | $5 \times 2.4 - 16 = -4$ | $-0.1 \times (-4) = +0.4$ |
| 3 | $2.8$ | $1.8$ | $5 \times 2.8 - 16 = -2$ | $-0.1 \times (-2) = +0.2$ |
| 4 | $3$ | $1.5$ | $5 \times 3 - 16 = -1$ | $-0.1 \times (-1) = +0.1$ |
| 5 | $3.1$ | $1.425$ |  |  |

<figure class="fig">
<svg viewBox="0 0 480 320" role="img" aria-label="连走五步，步子越来越短，停在谷底附近">
<line x1="44.0" y1="252.0" x2="464.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="38.0" x2="44.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="75.1" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="152.9" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="230.7" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="308.4" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="386.2" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="464.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="37.0" y="257.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="37.0" y="185.7" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><text x="37.0" y="114.3" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><text x="37.0" y="43.0" font-size="14" text-anchor="end" style="fill:var(--muted)">30</text><text x="464.0" y="290.0" font-size="15" text-anchor="end" style="fill:var(--muted)">参数 <tspan font-style="italic">w</tspan></text><text x="8.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失 <tspan font-style="italic">L</tspan></text><polyline points="61.5,38.9 65.0,44.3 68.5,49.6 72.0,54.8 75.5,60.0 79.0,65.1 82.5,70.1 86.0,75.0 89.5,79.9 93.0,84.7 96.5,89.4 100.0,94.1 103.5,98.7 107.0,103.2 110.5,107.6 114.0,112.0 117.5,116.3 121.0,120.5 124.5,124.7 128.0,128.8 131.5,132.8 135.0,136.7 138.5,140.6 142.0,144.4 145.5,148.1 149.0,151.7 152.5,155.3 156.0,158.8 159.5,162.2 163.0,165.6 166.5,168.9 170.0,172.1 173.5,175.2 177.0,178.3 180.5,181.3 184.0,184.2 187.5,187.1 191.0,189.9 194.5,192.6 198.0,195.2 201.5,197.8 205.0,200.3 208.5,202.7 212.0,205.0 215.5,207.3 219.0,209.5 222.5,211.6 226.0,213.7 229.5,215.7 233.0,217.6 236.5,219.4 240.0,221.2 243.5,222.9 247.0,224.5 250.5,226.1 254.0,227.6 257.5,229.0 261.0,230.3 264.5,231.6 268.0,232.8 271.5,233.9 275.0,234.9 278.5,235.9 282.0,236.8 285.5,237.6 289.0,238.4 292.5,239.1 296.0,239.7 299.5,240.2 303.0,240.7 306.5,241.1 310.0,241.4 313.5,241.7 317.0,241.9 320.5,242.0 324.0,242.0 327.5,242.0 331.0,241.9 334.5,241.7 338.0,241.4 341.5,241.1 345.0,240.7 348.5,240.2 352.0,239.7 355.5,239.1 359.0,238.4 362.5,237.6 366.0,236.8 369.5,235.9 373.0,234.9 376.5,233.9 380.0,232.8 383.5,231.6 387.0,230.3 390.5,229.0 394.0,227.6 397.5,226.1 401.0,224.5 404.5,222.9 408.0,221.2 411.5,219.4 415.0,217.6 418.5,215.7 422.0,213.7 425.5,211.6 429.0,209.5 432.5,207.3 436.0,205.0 439.5,202.7 443.0,200.3 446.5,197.8 450.0,195.2 453.5,192.6 457.0,189.9 460.5,187.1 464.0,184.2" style="stroke:var(--fg);stroke-width:2.5;fill:none" stroke-linejoin="round"/><circle cx="75.1" cy="59.4" r="6" style="fill:var(--accent)"/><circle cx="199.6" cy="196.4" r="5" style="fill:var(--accent)"/><line x1="75.1" y1="59.4" x2="199.6" y2="196.4" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="76.1" y1="288.0" x2="191.4" y2="288.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M198.6 288.0 L190.3 291.7 L190.3 284.3 z" style="fill:var(--warn)"/><circle cx="261.8" cy="230.6" r="5" style="fill:var(--accent)"/><line x1="199.6" y1="196.4" x2="261.8" y2="230.6" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="200.6" y1="288.0" x2="253.6" y2="288.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M260.8 288.0 L252.6 291.7 L252.6 284.3 z" style="fill:var(--warn)"/><circle cx="292.9" cy="239.2" r="5" style="fill:var(--accent)"/><line x1="261.8" y1="230.6" x2="292.9" y2="239.2" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="262.8" y1="288.0" x2="284.7" y2="288.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M291.9 288.0 L283.7 291.7 L283.7 284.3 z" style="fill:var(--warn)"/><circle cx="308.4" cy="241.3" r="5" style="fill:var(--accent)"/><line x1="292.9" y1="239.2" x2="308.4" y2="241.3" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="293.9" y1="288.0" x2="300.2" y2="288.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M307.4 288.0 L299.2 291.7 L299.2 284.3 z" style="fill:var(--warn)"/><circle cx="316.2" cy="241.8" r="6" style="fill:var(--accent)"/><line x1="308.4" y1="241.3" x2="316.2" y2="241.8" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="309.4" y1="288.0" x2="311.5" y2="288.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M315.2 288.0 L311.0 289.9 L311.0 286.1 z" style="fill:var(--warn)"/><text x="87.1" y="61.4" font-size="16" text-anchor="start" style="fill:var(--accent)">0</text><text x="210.6" y="192.4" font-size="16" text-anchor="start" style="fill:var(--accent)">1.6</text><text x="267.8" y="218.6" font-size="16" text-anchor="start" style="fill:var(--accent)">2.4</text><text x="137.3" y="311.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">1.6</text><text x="230.7" y="311.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0.8</text><text x="277.3" y="311.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0.4</text><text x="327.9" y="187.8" font-size="16" text-anchor="start" style="fill:var(--accent)">2.8、3.0、3.1</text><line x1="333.9" y1="193.5" x2="297.6" y2="230.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/>
</svg>
<figcaption>图 5　还是同一条规则，连走五步。看下面一排橙色箭头：1.6、0.8、0.4、0.2、0.1，学习率没变，步子自己变短了。</figcaption>
</figure>

五步之后 $w = 3.1$，损失 1.425，离谷底的 3.2 和 1.4 已经很近。看表的最后一列：每一步都比上一步短一半。越靠近谷底，碗越平，斜率越小，步子就自动变短，不需要人去刹车。真的到了谷底，斜率是 $5 \times 3.2 - 16 = 0$，下一步走 0，就停住了。

这就是梯度下降的全部动作：**算斜率，朝反方向走一小步，重复。**

<details class="pause"><summary>停一下：从 <i>w</i> = 4 出发，学习率还是 0.1，第一步走到哪里？离谷底近了多少？</summary>

斜率是 $4$（上一个「停一下」算过），这一步走 $-0.1 \times 4 = -0.4$，到 $w = 3.6$。离谷底的距离从 $4 - 3.2 = 0.8$ 变成 $3.6 - 3.2 = 0.4$，也是缩短一半。从左边来、从右边来都一样，原因在第九步。

</details>

## 第八步：它只看得见脚下

斜率只描述当前这一点附近，看不到远处。奶茶店的损失曲线只有一个坑，走哪边都会到底。真实神经网络的损失曲面要复杂得多，可以有很多个坑。我们另造一条有两个坑的曲线来看：

<figure class="fig">
<svg viewBox="0 0 480 294" role="img" aria-label="有两个坑的损失曲线，从左右两边出发停在不同的坑里">
<line x1="44.0" y1="252.0" x2="464.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="38.0" x2="44.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.8" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−3</text><text x="118.5" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−2</text><text x="186.3" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="254.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="321.7" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="389.5" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="457.2" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="37.0" y="257.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="37.0" y="164.0" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><text x="37.0" y="70.9" font-size="14" text-anchor="end" style="fill:var(--muted)">4</text><text x="464.0" y="290.0" font-size="15" text-anchor="end" style="fill:var(--muted)">参数 <tspan font-style="italic">w</tspan></text><text x="8.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失 <tspan font-style="italic">L</tspan></text><polyline points="44.0,107.0 47.5,122.4 51.0,136.6 54.5,149.6 58.0,161.6 61.5,172.5 65.0,182.5 68.5,191.4 72.0,199.4 75.5,206.6 79.0,212.9 82.5,218.5 86.0,223.2 89.5,227.3 93.0,230.7 96.5,233.4 100.0,235.5 103.5,237.1 107.0,238.1 110.5,238.6 114.0,238.6 117.5,238.2 121.0,237.4 124.5,236.3 128.0,234.7 131.5,232.9 135.0,230.8 138.5,228.4 142.0,225.7 145.5,222.9 149.0,219.9 152.5,216.7 156.0,213.4 159.5,210.0 163.0,206.5 166.5,202.9 170.0,199.2 173.5,195.6 177.0,191.9 180.5,188.2 184.0,184.6 187.5,180.9 191.0,177.4 194.5,173.9 198.0,170.5 201.5,167.2 205.0,164.0 208.5,160.9 212.0,158.0 215.5,155.2 219.0,152.5 222.5,150.0 226.0,147.7 229.5,145.5 233.0,143.6 236.5,141.8 240.0,140.2 243.5,138.8 247.0,137.5 250.5,136.5 254.0,135.7 257.5,135.1 261.0,134.7 264.5,134.4 268.0,134.4 271.5,134.6 275.0,134.9 278.5,135.4 282.0,136.1 285.5,137.0 289.0,138.1 292.5,139.3 296.0,140.7 299.5,142.2 303.0,143.8 306.5,145.6 310.0,147.4 313.5,149.4 317.0,151.4 320.5,153.5 324.0,155.7 327.5,157.9 331.0,160.2 334.5,162.4 338.0,164.6 341.5,166.8 345.0,169.0 348.5,171.0 352.0,173.0 355.5,174.9 359.0,176.6 362.5,178.2 366.0,179.6 369.5,180.8 373.0,181.7 376.5,182.4 380.0,182.8 383.5,182.9 387.0,182.6 390.5,182.0 394.0,180.9 397.5,179.5 401.0,177.5 404.5,175.0 408.0,172.1 411.5,168.5 415.0,164.3 418.5,159.5 422.0,154.0 425.5,147.8 429.0,140.8 432.5,133.1 436.0,124.5 439.5,115.0 443.0,104.6 446.5,93.2 450.0,80.9 453.5,67.4 457.0,52.9" style="stroke:var(--fg);stroke-width:2.5;fill:none" stroke-linejoin="round"/><line x1="64.3" y1="180.6" x2="91.4" y2="229.2" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="91.4" y1="229.2" x2="100.8" y2="235.9" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="100.8" y1="235.9" x2="105.6" y2="237.7" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="105.6" y1="237.7" x2="108.3" y2="238.3" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="108.3" y1="238.3" x2="109.9" y2="238.5" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="109.9" y1="238.5" x2="110.9" y2="238.6" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="110.9" y1="238.6" x2="111.5" y2="238.6" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="111.5" y1="238.6" x2="111.9" y2="238.7" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="111.9" y1="238.7" x2="112.1" y2="238.7" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="112.1" y1="238.7" x2="112.3" y2="238.7" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="112.3" y1="238.7" x2="112.4" y2="238.7" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><circle cx="91.4" cy="229.2" r="4" style="fill:var(--accent)"/><circle cx="100.8" cy="235.9" r="4" style="fill:var(--accent)"/><circle cx="105.6" cy="237.7" r="4" style="fill:var(--accent)"/><circle cx="108.3" cy="238.3" r="4" style="fill:var(--accent)"/><circle cx="109.9" cy="238.5" r="4" style="fill:var(--accent)"/><circle cx="110.9" cy="238.6" r="4" style="fill:var(--accent)"/><circle cx="111.5" cy="238.6" r="4" style="fill:var(--accent)"/><circle cx="64.3" cy="180.6" r="6" style="fill:var(--accent)"/><circle cx="112.6" cy="238.7" r="6" style="fill:var(--accent)"/><text x="76.3" y="172.6" font-size="16" text-anchor="start" style="fill:var(--accent)">出发</text><line x1="443.7" y1="102.5" x2="412.5" y2="167.3" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="412.5" y1="167.3" x2="401.1" y2="177.4" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="401.1" y1="177.4" x2="394.9" y2="180.6" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="394.9" y1="180.6" x2="391.0" y2="181.9" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="391.0" y1="181.9" x2="388.5" y2="182.4" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="388.5" y1="182.4" x2="386.8" y2="182.7" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="386.8" y1="182.7" x2="385.6" y2="182.8" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="385.6" y1="182.8" x2="384.7" y2="182.8" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="384.7" y1="182.8" x2="384.1" y2="182.9" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="384.1" y1="182.9" x2="383.7" y2="182.9" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><line x1="383.7" y1="182.9" x2="383.4" y2="182.9" style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><circle cx="412.5" cy="167.3" r="4" style="fill:var(--accent)"/><circle cx="401.1" cy="177.4" r="4" style="fill:var(--accent)"/><circle cx="394.9" cy="180.6" r="4" style="fill:var(--accent)"/><circle cx="391.0" cy="181.9" r="4" style="fill:var(--accent)"/><circle cx="388.5" cy="182.4" r="4" style="fill:var(--accent)"/><circle cx="386.8" cy="182.7" r="4" style="fill:var(--accent)"/><circle cx="385.6" cy="182.8" r="4" style="fill:var(--accent)"/><circle cx="443.7" cy="102.5" r="6" style="fill:var(--accent)"/><circle cx="382.6" cy="182.9" r="6" style="fill:var(--accent)"/><text x="431.7" y="94.5" font-size="16" text-anchor="end" style="fill:var(--accent)">出发</text><text x="149.0" y="247.4" font-size="16" text-anchor="start" style="fill:var(--accent)">停在 0.29</text><text x="382.6" y="206.9" font-size="16" text-anchor="middle" style="fill:var(--accent)">停在 1.49</text>
</svg>
<figcaption>图 6　另造的一条有两个坑的曲线。规则和学习率都一样，只是出发点不同：从左边出发停在深坑，从右边出发停在浅坑。</figcaption>
</figure>

两次的规则完全一样，学习率都是 0.1。从 $w = -2.8$ 出发，停在 $w = -2.09$，损失 0.29；从 $w = 2.8$ 出发，停在 $w = 1.9$，损失 1.49。右边那个坑比左边的浅，可是坑底的斜率也是 0，每一步都走 0，它不知道翻过中间的小山还有更低的地方。

所以，只要步子不太大（多大算太大，下一步就算），梯度下降会一直往下走，走到脚下变平为止，但不保证那里是全局最低点。

## 第九步：学习率不能太大，上限可以算出来

$\eta = 0.1$ 是随手取的。取别的值会怎样？

先把斜率换一个写法：$5w - 16 = 5\,(w - 3.2)$。$w - 3.2$ 就是离谷底有多远，记作 $d$，在谷底左边是负的，在右边是正的。于是斜率等于 $5d$，走一步之后，新的距离是

$$
d_{\text{新}} = d - \eta \times 5d = (1 - 5\eta)\,d
$$

**每走一步，离谷底的距离就乘上同一个数 $1 - 5\eta$。** $\eta = 0.1$ 时这个数是 $1 - 0.5 = 0.5$，这就是第七步里每次缩短一半的原因。换几个 $\eta$，都从 $w = 0$ 出发走 4 步：

| 学习率 $\eta$ | 乘数 $1 - 5\eta$ | 四步分别走到 | 结果 |
| --- | --- | --- | --- |
| $0.02$ | $0.9$ | $0.32$、$0.61$、$0.87$、$1.1$ | 太慢 |
| $0.1$ | $0.5$ | $1.6$、$2.4$、$2.8$、$3$ | 合适 |
| $0.2$ | $0$ | $3.2$、$3.2$、$3.2$、$3.2$ | 一步到位 |
| $0.3$ | $-0.5$ | $4.8$、$2.4$、$3.6$、$3$ | 来回跳，越跳越近 |
| $0.4$ | $-1$ | $6.4$、$0$、$6.4$、$0$ | 在 0 和 6.4 之间来回，永远停不下 |
| $0.44$ | $-1.2$ | $7.04$、$-1.41$、$8.73$、$-3.44$ | 越跳越远（发散） |

<figure class="fig">
<svg viewBox="0 0 480 392" role="img" aria-label="同一个碗上四种学习率的前几步">
<line x1="14.0" y1="174.0" x2="230.0" y2="174.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><polyline points="33.8,39.4 35.6,44.7 37.4,49.9 39.2,55.1 41.0,60.1 42.8,65.0 44.6,69.8 46.4,74.5 48.2,79.0 50.0,83.5 51.8,87.9 53.6,92.1 55.4,96.2 57.2,100.3 59.0,104.2 60.8,108.0 62.6,111.7 64.4,115.2 66.2,118.7 68.0,122.1 69.8,125.3 71.6,128.5 73.4,131.5 75.2,134.4 77.0,137.2 78.8,139.9 80.6,142.5 82.4,145.0 84.2,147.4 86.0,149.6 87.8,151.8 89.6,153.8 91.4,155.7 93.2,157.6 95.0,159.3 96.8,160.9 98.6,162.4 100.4,163.7 102.2,165.0 104.0,166.2 105.8,167.2 107.6,168.1 109.4,169.0 111.2,169.7 113.0,170.3 114.8,170.8 116.6,171.2 118.4,171.4 120.2,171.6 122.0,171.7 123.8,171.6 125.6,171.4 127.4,171.2 129.2,170.8 131.0,170.3 132.8,169.7 134.6,169.0 136.4,168.1 138.2,167.2 140.0,166.2 141.8,165.0 143.6,163.7 145.4,162.4 147.2,160.9 149.0,159.3 150.8,157.6 152.6,155.7 154.4,153.8 156.2,151.8 158.0,149.6 159.8,147.4 161.6,145.0 163.4,142.5 165.2,139.9 167.0,137.2 168.8,134.4 170.6,131.5 172.4,128.5 174.2,125.3 176.0,122.1 177.8,118.7 179.6,115.2 181.4,111.7 183.2,108.0 185.0,104.2 186.8,100.3 188.6,96.2 190.4,92.1 192.2,87.9 194.0,83.5 195.8,79.0 197.6,74.5 199.4,69.8 201.2,65.0 203.0,60.1 204.8,55.1 206.6,49.9 208.4,44.7 210.2,39.4" style="stroke:var(--fg);stroke-width:2;fill:none" stroke-linejoin="round"/><text x="14.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)"><tspan font-style="italic">η</tspan> = 0.02　太小</text><line x1="122.0" y1="174.0" x2="122.0" y2="165.7" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="71.9" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="122.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.2</text><line x1="71.9" y1="129.0" x2="76.9" y2="137.1" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><line x1="76.9" y1="137.1" x2="81.4" y2="143.7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><line x1="81.4" y1="143.7" x2="85.5" y2="149.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><line x1="85.5" y1="149.0" x2="89.1" y2="153.3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><line x1="89.1" y1="153.3" x2="92.4" y2="156.8" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><line x1="92.4" y1="156.8" x2="95.4" y2="159.6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><circle cx="71.9" cy="129.0" r="4.5" style="fill:var(--accent)"/><circle cx="76.9" cy="137.1" r="4.5" style="fill:var(--accent)"/><circle cx="81.4" cy="143.7" r="4.5" style="fill:var(--accent)"/><circle cx="85.5" cy="149.0" r="4.5" style="fill:var(--accent)"/><circle cx="89.1" cy="153.3" r="4.5" style="fill:var(--accent)"/><circle cx="92.4" cy="156.8" r="4.5" style="fill:var(--accent)"/><circle cx="95.4" cy="159.6" r="4.5" style="fill:var(--accent)"/><line x1="252.0" y1="174.0" x2="468.0" y2="174.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><polyline points="271.8,39.4 273.6,44.7 275.4,49.9 277.2,55.1 279.0,60.1 280.8,65.0 282.6,69.8 284.4,74.5 286.2,79.0 288.0,83.5 289.8,87.9 291.6,92.1 293.4,96.2 295.2,100.3 297.0,104.2 298.8,108.0 300.6,111.7 302.4,115.2 304.2,118.7 306.0,122.1 307.8,125.3 309.6,128.5 311.4,131.5 313.2,134.4 315.0,137.2 316.8,139.9 318.6,142.5 320.4,145.0 322.2,147.4 324.0,149.6 325.8,151.8 327.6,153.8 329.4,155.7 331.2,157.6 333.0,159.3 334.8,160.9 336.6,162.4 338.4,163.7 340.2,165.0 342.0,166.2 343.8,167.2 345.6,168.1 347.4,169.0 349.2,169.7 351.0,170.3 352.8,170.8 354.6,171.2 356.4,171.4 358.2,171.6 360.0,171.7 361.8,171.6 363.6,171.4 365.4,171.2 367.2,170.8 369.0,170.3 370.8,169.7 372.6,169.0 374.4,168.1 376.2,167.2 378.0,166.2 379.8,165.0 381.6,163.7 383.4,162.4 385.2,160.9 387.0,159.3 388.8,157.6 390.6,155.7 392.4,153.8 394.2,151.8 396.0,149.6 397.8,147.4 399.6,145.0 401.4,142.5 403.2,139.9 405.0,137.2 406.8,134.4 408.6,131.5 410.4,128.5 412.2,125.3 414.0,122.1 415.8,118.7 417.6,115.2 419.4,111.7 421.2,108.0 423.0,104.2 424.8,100.3 426.6,96.2 428.4,92.1 430.2,87.9 432.0,83.5 433.8,79.0 435.6,74.5 437.4,69.8 439.2,65.0 441.0,60.1 442.8,55.1 444.6,49.9 446.4,44.7 448.2,39.4" style="stroke:var(--fg);stroke-width:2;fill:none" stroke-linejoin="round"/><text x="252.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)"><tspan font-style="italic">η</tspan> = 0.1　合适</text><line x1="360.0" y1="174.0" x2="360.0" y2="165.7" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="309.9" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="360.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.2</text><line x1="309.9" y1="129.0" x2="331.0" y2="156.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M335.0 161.0 L327.9 157.3 L333.0 153.2 z" style="fill:var(--accent)"/><line x1="335.0" y1="161.0" x2="342.1" y2="165.6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M347.5 169.0 L339.6 167.8 L343.1 162.3 z" style="fill:var(--accent)"/><line x1="347.5" y1="169.0" x2="353.7" y2="171.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><line x1="353.7" y1="171.0" x2="356.9" y2="171.5" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><line x1="356.9" y1="171.5" x2="358.4" y2="171.6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><circle cx="309.9" cy="129.0" r="4.5" style="fill:var(--accent)"/><circle cx="335.0" cy="161.0" r="4.5" style="fill:var(--accent)"/><circle cx="347.5" cy="169.0" r="4.5" style="fill:var(--accent)"/><circle cx="353.7" cy="171.0" r="4.5" style="fill:var(--accent)"/><circle cx="356.9" cy="171.5" r="4.5" style="fill:var(--accent)"/><circle cx="358.4" cy="171.6" r="4.5" style="fill:var(--accent)"/><line x1="14.0" y1="370.0" x2="230.0" y2="370.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><polyline points="33.8,235.4 35.6,240.7 37.4,245.9 39.2,251.1 41.0,256.1 42.8,261.0 44.6,265.8 46.4,270.5 48.2,275.0 50.0,279.5 51.8,283.9 53.6,288.1 55.4,292.2 57.2,296.3 59.0,300.2 60.8,304.0 62.6,307.7 64.4,311.2 66.2,314.7 68.0,318.1 69.8,321.3 71.6,324.5 73.4,327.5 75.2,330.4 77.0,333.2 78.8,335.9 80.6,338.5 82.4,341.0 84.2,343.4 86.0,345.6 87.8,347.8 89.6,349.8 91.4,351.7 93.2,353.6 95.0,355.3 96.8,356.9 98.6,358.4 100.4,359.7 102.2,361.0 104.0,362.2 105.8,363.2 107.6,364.1 109.4,365.0 111.2,365.7 113.0,366.3 114.8,366.8 116.6,367.2 118.4,367.4 120.2,367.6 122.0,367.7 123.8,367.6 125.6,367.4 127.4,367.2 129.2,366.8 131.0,366.3 132.8,365.7 134.6,365.0 136.4,364.1 138.2,363.2 140.0,362.2 141.8,361.0 143.6,359.7 145.4,358.4 147.2,356.9 149.0,355.3 150.8,353.6 152.6,351.7 154.4,349.8 156.2,347.8 158.0,345.6 159.8,343.4 161.6,341.0 163.4,338.5 165.2,335.9 167.0,333.2 168.8,330.4 170.6,327.5 172.4,324.5 174.2,321.3 176.0,318.1 177.8,314.7 179.6,311.2 181.4,307.7 183.2,304.0 185.0,300.2 186.8,296.3 188.6,292.2 190.4,288.1 192.2,283.9 194.0,279.5 195.8,275.0 197.6,270.5 199.4,265.8 201.2,261.0 203.0,256.1 204.8,251.1 206.6,245.9 208.4,240.7 210.2,235.4" style="stroke:var(--fg);stroke-width:2;fill:none" stroke-linejoin="round"/><text x="14.0" y="218.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)"><tspan font-style="italic">η</tspan> = 0.3　来回跳，越跳越近</text><line x1="122.0" y1="370.0" x2="122.0" y2="361.7" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="71.9" y="387.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="122.0" y="387.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.2</text><line x1="71.9" y1="325.0" x2="141.2" y2="354.5" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M147.0 357.0 L139.0 357.1 L141.6 351.1 z" style="fill:var(--accent)"/><line x1="147.0" y1="357.0" x2="115.7" y2="363.7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M109.5 365.0 L115.9 360.3 L117.3 366.7 z" style="fill:var(--accent)"/><line x1="109.5" y1="365.0" x2="121.9" y2="366.3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M128.3 367.0 L120.7 369.5 L121.3 363.0 z" style="fill:var(--accent)"/><line x1="128.3" y1="367.0" x2="118.9" y2="367.5" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><line x1="118.9" y1="367.5" x2="123.6" y2="367.6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><circle cx="71.9" cy="325.0" r="4.5" style="fill:var(--accent)"/><circle cx="147.0" cy="357.0" r="4.5" style="fill:var(--accent)"/><circle cx="109.5" cy="365.0" r="4.5" style="fill:var(--accent)"/><circle cx="128.3" cy="367.0" r="4.5" style="fill:var(--accent)"/><circle cx="118.9" cy="367.5" r="4.5" style="fill:var(--accent)"/><circle cx="123.6" cy="367.6" r="4.5" style="fill:var(--accent)"/><line x1="252.0" y1="370.0" x2="468.0" y2="370.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><polyline points="271.8,235.4 273.6,240.7 275.4,245.9 277.2,251.1 279.0,256.1 280.8,261.0 282.6,265.8 284.4,270.5 286.2,275.0 288.0,279.5 289.8,283.9 291.6,288.1 293.4,292.2 295.2,296.3 297.0,300.2 298.8,304.0 300.6,307.7 302.4,311.2 304.2,314.7 306.0,318.1 307.8,321.3 309.6,324.5 311.4,327.5 313.2,330.4 315.0,333.2 316.8,335.9 318.6,338.5 320.4,341.0 322.2,343.4 324.0,345.6 325.8,347.8 327.6,349.8 329.4,351.7 331.2,353.6 333.0,355.3 334.8,356.9 336.6,358.4 338.4,359.7 340.2,361.0 342.0,362.2 343.8,363.2 345.6,364.1 347.4,365.0 349.2,365.7 351.0,366.3 352.8,366.8 354.6,367.2 356.4,367.4 358.2,367.6 360.0,367.7 361.8,367.6 363.6,367.4 365.4,367.2 367.2,366.8 369.0,366.3 370.8,365.7 372.6,365.0 374.4,364.1 376.2,363.2 378.0,362.2 379.8,361.0 381.6,359.7 383.4,358.4 385.2,356.9 387.0,355.3 388.8,353.6 390.6,351.7 392.4,349.8 394.2,347.8 396.0,345.6 397.8,343.4 399.6,341.0 401.4,338.5 403.2,335.9 405.0,333.2 406.8,330.4 408.6,327.5 410.4,324.5 412.2,321.3 414.0,318.1 415.8,314.7 417.6,311.2 419.4,307.7 421.2,304.0 423.0,300.2 424.8,296.3 426.6,292.2 428.4,288.1 430.2,283.9 432.0,279.5 433.8,275.0 435.6,270.5 437.4,265.8 439.2,261.0 441.0,256.1 442.8,251.1 444.6,245.9 446.4,240.7 448.2,235.4" style="stroke:var(--fg);stroke-width:2;fill:none" stroke-linejoin="round"/><text x="252.0" y="218.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)"><tspan font-style="italic">η</tspan> = 0.44　越跳越远</text><line x1="360.0" y1="370.0" x2="360.0" y2="361.7" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="309.9" y="387.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="360.0" y="387.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.2</text><line x1="309.9" y1="325.0" x2="413.8" y2="307.3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M420.1 306.2 L413.5 310.7 L412.4 304.2 z" style="fill:var(--accent)"/><line x1="420.1" y1="306.2" x2="294.1" y2="280.5" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M287.9 279.2 L295.7 277.5 L294.4 283.9 z" style="fill:var(--accent)"/><line x1="287.9" y1="279.2" x2="440.3" y2="241.8" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M446.6 240.3 L440.2 245.2 L438.7 238.8 z" style="fill:var(--accent)"/><circle cx="309.9" cy="325.0" r="4.5" style="fill:var(--accent)"/><circle cx="420.1" cy="306.2" r="4.5" style="fill:var(--accent)"/><circle cx="287.9" cy="279.2" r="4.5" style="fill:var(--accent)"/><circle cx="446.6" cy="240.3" r="4.5" style="fill:var(--accent)"/>
</svg>
<figcaption>图 7　同一个碗、同一个出发点 <i>w</i> = 0，只换学习率。右下角每一步都跨到对面更高的地方。</figcaption>
</figure>

乘数在 0 到 1 之间，每步都靠近一点，不越过谷底。乘数是负数，每步都会越过谷底跑到对面；只要它的大小不到 1，跑到对面以后离谷底还是更近了。大小超过 1，每一步都比原来更远，损失越来越大，这叫**发散**。

太小的坏处是慢。要把距离缩到原来的 1%，$\eta = 0.02$ 每步只乘 0.9，要 44 步；$\eta = 0.1$ 每步乘 0.5，只要 7 步。

那么，能走到谷底的条件是：$1 - 5\eta$ 在 $-1$ 和 $1$ 之间。右半边 $1 - 5\eta < 1$ 只要求 $\eta > 0$。左半边，先在两边都加上 $1 + 5\eta$，再除以 5：

$$
\begin{aligned}
1 - 5\eta &> -1 \\
2 &> 5\eta \\
\eta &< \frac{2}{5} = 0.4
\end{aligned}
$$

表里 0.4 正好是分界：在两个点之间来回，永远停不下。

这个 5 是从哪来的？它是「$w$ 每挪 1，斜率变多少」，叫**曲率**，记作 $a$。曲率大，碗就陡、就窄；曲率小，碗就平、就宽。像这样由平方项决定形状的碗，都可以写成

$$
L = \frac{1}{2}\,a\,d^2 + \text{谷底的损失}
$$

拿奶茶店的碗核对：$a = 5$，$\frac{1}{2} \times 5 \times (w - 3.2)^2 = 2.5w^2 - 16w + 25.6$，加上谷底的 1.4，正好是 $2.5w^2 - 16w + 27$。

斜率照第五步的办法算：$d^2$ 的斜率是 $2d$，乘上 $\frac{1}{2}a$，就是 $a\,d$（这里是 $5d$，和前面一样）。所以把上面的 5 全部换成 $a$，得到一般的结论：

$$
\eta < \frac{2}{a}
$$

$\eta = 1/a$ 时乘数是 0，一步到位（这里是 $1/5 = 0.2$）。**碗越陡，能用的学习率越小。** 训练大模型时损失突然飙升、甚至变成 NaN（数字大到计算机存不下），常见的原因之一就是学习率相对当时的曲率太大了。

<details class="pause"><summary>停一下：如果把四条记录里的人数 <i>x</i> 都乘 2，学习率的上限会变成多少？</summary>

第五步说过，斜率是 $2\,e\,x$ 的平均，其中 $e = wx - y$，所以含 $w$ 的部分是 $2x^2 w$ 的平均。曲率 $a$ 就是 $2x^2$ 的平均。原来是 $2 \times (1 + 1 + 4 + 4)/4 = 5$，对得上。

$x$ 都乘 2，$x^2$ 就乘 4，$a = 20$，上限从 $2/5 = 0.4$ 变成 $2/20 = 0.1$，只剩四分之一。输入的数字变大一点，原来合适的学习率就可能发散。所以深网络要想办法把每一层的输入控制在差不多的大小，LayerNorm 那一讲会讲。

</details>

## 第十步：一次只看一部分数据

到目前为止，每走一步都要把四条记录全算一遍。四条没关系，可 Llama 3 405B 的训练数据有 15.6 万亿个 token，全算一遍才走一步，训练就没法进行了。

办法是每步只抽一小部分数据，用它们的斜率代替全部数据的斜率。抽出来的这部分叫一个**批**（batch），里面有几条数据叫批量大小（batch size）。推理服务那一讲的 batch 是一起算的一组请求，这里是一起算的一组训练数据。

**为什么可以代替？** 站在 $w = 0$，四条记录各自的 $2\,e\,x$ 是 $-6$、$-10$、$-20$、$-28$，平均是 $-16$。每次随机抽两条，一共有 6 种抽法，算出的斜率是 $-8$、$-13$、$-17$、$-15$、$-19$、$-24$。每一种都不等于 $-16$，有的偏大，有的偏小，但方向都对，而且这 6 个数的平均正好是 $-16$，因为 6 种抽法里每条记录都出现 3 次，谁也没多算。所以单看一批会有偏差，许多批合起来，走的大方向和全量一样。

**每批两条，走两步。** 学习率还是 0.1，从 $w = 0$ 出发。第一批抽到第 2、3 条，斜率是 $(-10 - 20)/2 = -15$：

$$
w = 0 - 0.1 \times (-15) = 1.5
$$

第二批是剩下的第 1、4 条。在 $w = 1.5$ 处，它们的 $2\,e\,x$ 是 $2 \times (1.5 - 3) \times 1 = -3$ 和 $2 \times (3 - 7) \times 2 = -16$，平均 $-9.5$：

$$
w = 1.5 - 0.1 \times (-9.5) = 2.45
$$

四条记录都看过一遍，叫一**轮**（epoch）。同样是看一轮，全量只走了一步，到 1.6；每批两条走了两步，到 2.45，离 3.2 更近。

**每批一条，走四步。** 按第 1、2、3、4 条的顺序：

| 用第几条 | 现在的 $w$ | $2\,e\,x$ | 走完之后的 $w$ |
| --- | --- | --- | --- |
| 1 | $0$ | $2 \times (0 - 3) \times 1 = -6$ | $0.6$ |
| 2 | $0.6$ | $2 \times (0.6 - 5) \times 1 = -8.8$ | $1.48$ |
| 3 | $1.48$ | $2 \times (2.96 - 5) \times 2 = -8.16$ | $2.296$ |
| 4 | $2.296$ | $2 \times (4.592 - 7) \times 2 = -9.632$ | $3.2592$ |

看一轮就到了 3.26。每批只有一条的做法叫**随机梯度下降**（SGD，stochastic gradient descent）。平时说到 SGD，很多时候也包括每批几十几百条的情形。

<figure class="fig">
<svg viewBox="0 0 480 406" role="img" aria-label="全量、每批 2 条、每批 1 条三种做法里 w 随看过的记录条数的变化">
<text x="40.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">全量：每步 4 条</text><line x1="40.0" y1="112.0" x2="464.0" y2="112.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="40.0" y1="52.6" x2="464.0" y2="52.6" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="33.0" y="117.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="33.0" y="57.6" font-size="14" text-anchor="end" style="fill:var(--muted)">3.2</text><polyline points="40.0,112.0 146.0,82.3 252.0,67.4 358.0,60.0 464.0,56.3" style="stroke:var(--accent);stroke-width:2;fill:none" stroke-linejoin="round"/><circle cx="40.0" cy="112.0" r="4" style="fill:var(--accent)"/><circle cx="146.0" cy="82.3" r="4" style="fill:var(--accent)"/><circle cx="252.0" cy="67.4" r="4" style="fill:var(--accent)"/><circle cx="358.0" cy="60.0" r="4" style="fill:var(--accent)"/><circle cx="464.0" cy="56.3" r="4" style="fill:var(--accent)"/><text x="40.0" y="150.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">小批量：每步 2 条</text><line x1="40.0" y1="238.0" x2="464.0" y2="238.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="40.0" y1="178.6" x2="464.0" y2="178.6" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="33.0" y="243.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="33.0" y="183.6" font-size="14" text-anchor="end" style="fill:var(--muted)">3.2</text><polyline points="40.0,238.0 93.0,210.1 146.0,192.5 199.0,187.4 252.0,181.1 305.0,181.7 358.0,178.3 411.0,180.3 464.0,177.6" style="stroke:var(--accent);stroke-width:2;fill:none" stroke-linejoin="round"/><circle cx="40.0" cy="238.0" r="4" style="fill:var(--accent)"/><circle cx="93.0" cy="210.1" r="4" style="fill:var(--accent)"/><circle cx="146.0" cy="192.5" r="4" style="fill:var(--accent)"/><circle cx="199.0" cy="187.4" r="4" style="fill:var(--accent)"/><circle cx="252.0" cy="181.1" r="4" style="fill:var(--accent)"/><circle cx="305.0" cy="181.7" r="4" style="fill:var(--accent)"/><circle cx="358.0" cy="178.3" r="4" style="fill:var(--accent)"/><circle cx="411.0" cy="180.3" r="4" style="fill:var(--accent)"/><circle cx="464.0" cy="177.6" r="4" style="fill:var(--accent)"/><text x="40.0" y="276.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">SGD：每步 1 条</text><line x1="40.0" y1="364.0" x2="464.0" y2="364.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="40.0" y1="304.6" x2="464.0" y2="304.6" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="33.0" y="369.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="33.0" y="309.6" font-size="14" text-anchor="end" style="fill:var(--muted)">3.2</text><polyline points="40.0,364.0 66.5,352.9 93.0,336.5 119.5,321.4 146.0,303.5 172.5,304.4 199.0,297.8 225.5,313.6 252.0,301.9 278.5,303.2 305.0,296.8 331.5,313.4 358.0,301.9 384.5,303.2 411.0,296.8 437.5,313.4 464.0,301.9" style="stroke:var(--accent);stroke-width:2;fill:none" stroke-linejoin="round"/><circle cx="40.0" cy="364.0" r="4" style="fill:var(--accent)"/><circle cx="66.5" cy="352.9" r="4" style="fill:var(--accent)"/><circle cx="93.0" cy="336.5" r="4" style="fill:var(--accent)"/><circle cx="119.5" cy="321.4" r="4" style="fill:var(--accent)"/><circle cx="146.0" cy="303.5" r="4" style="fill:var(--accent)"/><circle cx="172.5" cy="304.4" r="4" style="fill:var(--accent)"/><circle cx="199.0" cy="297.8" r="4" style="fill:var(--accent)"/><circle cx="225.5" cy="313.6" r="4" style="fill:var(--accent)"/><circle cx="252.0" cy="301.9" r="4" style="fill:var(--accent)"/><circle cx="278.5" cy="303.2" r="4" style="fill:var(--accent)"/><circle cx="305.0" cy="296.8" r="4" style="fill:var(--accent)"/><circle cx="331.5" cy="313.4" r="4" style="fill:var(--accent)"/><circle cx="358.0" cy="301.9" r="4" style="fill:var(--accent)"/><circle cx="384.5" cy="303.2" r="4" style="fill:var(--accent)"/><circle cx="411.0" cy="296.8" r="4" style="fill:var(--accent)"/><circle cx="437.5" cy="313.4" r="4" style="fill:var(--accent)"/><circle cx="464.0" cy="301.9" r="4" style="fill:var(--accent)"/><text x="40.0" y="382.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="146.0" y="382.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="252.0" y="382.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="358.0" y="382.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">12</text><text x="464.0" y="382.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">16</text><text x="464.0" y="401.0" font-size="15" text-anchor="end" style="fill:var(--muted)">看过的记录条数</text>
</svg>
<figcaption>图 8　纵轴是 <i>w</i>，灰色虚线是谷底 3.2，横轴是一共看过多少条记录。每个蓝点是一步。看同样多的记录，批量越小，走的步数越多，也抖得越厉害。</figcaption>
</figure>

代价也在图里：下面两条线到了谷底附近还在上下晃。因为谷底 $w = 3.2$ 只是**平均**斜率为 0 的地方，四条记录各自的 $2\,e\,x$ 是 $0.4$、$-3.6$、$5.6$、$-2.4$，加起来是 0，单独看哪个都不是 0，只看一条就一定会被推开。这叫「到了谷底也停不稳」。

晃多大，由学习率决定。每批一条、按同样的顺序一轮一轮走下去，$\eta = 0.1$ 时 $w$ 每一轮都在 2.72 到 3.62 之间晃；换成 $\eta = 0.02$，只在 3.14 到 3.26 之间晃。所以常见的做法是前期用大学习率快点走到谷底附近，后期把学习率慢慢调小，让它停稳。

实际训练取中间：每批从几十条，到大模型的上千万个 token。批太小，方向太抖，GPU 也用不满（推理服务那一讲算过，很多条一起算，可以共用同一次权重读取，比一条一条算划算得多）；批太大，每一步太贵，走不了几步。

## 第十一步：一个参数不够用，加上第二个

$w = 3.2$ 是只有一个参数时最好的结果，损失还剩 1.4。看它错在哪：前面 1 个人，它猜 3.2 min，而记录是 3 和 5，平均 4，猜少了 0.8；前面 2 个人，它猜 6.4 min，记录平均是 6，猜多了 0.4。

原因是 $\hat y = wx$ 这条直线必须经过原点：前面没人，就猜等 0 min。可是就算没人排队，做你自己这一杯也要时间。所以再加一个参数 $b$（偏置），表示没人排队时也要等的时间：

$$
\hat y = w\,x + b
$$

<figure class="fig">
<svg viewBox="0 0 480 294" role="img" aria-label="只有 w 的直线必须过原点，加上 b 之后可以整条抬高">
<line x1="44.0" y1="252.0" x2="464.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="38.0" x2="44.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="205.5" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="367.1" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="37.0" y="257.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="37.0" y="203.5" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><text x="37.0" y="150.0" font-size="14" text-anchor="end" style="fill:var(--muted)">4</text><text x="37.0" y="96.5" font-size="14" text-anchor="end" style="fill:var(--muted)">6</text><text x="37.0" y="43.0" font-size="14" text-anchor="end" style="fill:var(--muted)">8</text><text x="464.0" y="290.0" font-size="15" text-anchor="end" style="fill:var(--muted)">前面的人数 <tspan font-style="italic">x</tspan></text><text x="8.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--muted)">等待时间 <tspan font-style="italic">y</tspan>（min）</text><line x1="44.0" y1="252.0" x2="447.8" y2="38.0" style="stroke:var(--accent);stroke-width:2;stroke-dasharray:6 4;fill:none"/><line x1="44.0" y1="198.5" x2="464.0" y2="59.4" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><circle cx="205.5" cy="171.8" r="6" style="fill:var(--fg)"/><circle cx="205.5" cy="118.2" r="6" style="fill:var(--fg)"/><circle cx="367.1" cy="118.2" r="6" style="fill:var(--fg)"/><circle cx="367.1" cy="64.8" r="6" style="fill:var(--fg)"/><text x="60.2" y="157.0" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">ŷ</tspan> = 2<tspan font-style="italic">x</tspan> + 2</text><text x="140.8" y="223.2" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">ŷ</tspan> = 3.2<tspan font-style="italic">x</tspan></text>
</svg>
<figcaption>图 9　虚线是只有 <i>w</i> 时最好的直线，它被迫从 0 出发。实线多了一个 <i>b</i>，可以整条抬高，从四个点的正中间穿过去。</figcaption>
</figure>

取 $w = 2$、$b = 2$（每个人 2 min，自己这杯 2 min），四次猜 4、4、6、6，误差是 1、$-1$、1、$-1$，损失 $L = (1 + 1 + 1 + 1)/4 = 1$，比 1.4 低。剩下的 1 降不掉了：同样是前面 1 个人，一次等了 3 min，一次等了 5 min，只看人数的模型两次只能给出同一个数，最好也就是猜中间的 4，两次各差 1。前面 2 个人时也一样。

现在有两个参数要调，怎么用梯度下降找到 $(2,\ 2)$？

## 第十二步：两个参数，两个斜率，合成一支箭

一个参数时，我们把 $w$ 挪一点点看损失变多少。两个参数，就**各挪各的**：先假装 $b$ 不动，只挪 $w$，得到一个斜率；再假装 $w$ 不动，只挪 $b$，得到另一个斜率。这种「其他参数都不动，只看这一个」的斜率叫**偏导数**，写作 $\dfrac{\partial L}{\partial w}$ 和 $\dfrac{\partial L}{\partial b}$。符号 $\partial$ 就是提醒：还有别的参数，只是暂时不动。

只挪 $w$ 时，$b$ 不动，误差 $e = wx + b - y$ 还是增加 $x\Delta$，和第五步一模一样，每条记录出一份 $2\,e\,x$。只挪 $b$ 时，$b$ 增加 $\Delta$，猜测也增加 $\Delta$，误差从 $e$ 变成 $e + \Delta$，误差的平方变化 $2e\,\Delta + \Delta^2$，除以 $\Delta$ 再让 $\Delta$ 缩到 0，剩下 $2\,e$。所以

$$
\begin{aligned}
\frac{\partial L}{\partial w} &= 2\,e\,x \text{ 的平均} \\[4pt]
\frac{\partial L}{\partial b} &= 2\,e \text{ 的平均}
\end{aligned}
$$

从 $w = 0$、$b = 0$ 出发，四次都猜 0，误差就是 $-y$：

| 第几次 | $x$ | $e$ | $2\,e\,x$ | $2\,e$ |
| --- | --- | --- | --- | --- |
| 1 | 1 | $-3$ | $-6$ | $-6$ |
| 2 | 1 | $-5$ | $-10$ | $-10$ |
| 3 | 2 | $-5$ | $-20$ | $-10$ |
| 4 | 2 | $-7$ | $-28$ | $-14$ |
| 平均 |  |  | $-16$ | $-10$ |

把两个斜率排在一起，就是一个向量，叫**梯度**，用 $\nabla L$ 表示（$\nabla$ 读作 nabla）：

$$
\nabla L = \left(\frac{\partial L}{\partial w},\ \frac{\partial L}{\partial b}\right) = (-16,\ -10)
$$

更新规则还是原来那条，每个参数减去学习率乘自己的斜率。$\eta = 0.1$ 时：

$$
\begin{aligned}
w &= 0 - 0.1 \times (-16) = 1.6 \\
b &= 0 - 0.1 \times (-10) = 1.0
\end{aligned}
$$

两个参数的损失画不成一条曲线了，它是一片地形：每一对 $(w,\ b)$ 是地面上一个点，损失是那里的高度。我们从正上方往下看，像看地图一样画出**等高线**：同一条线上，损失一样大。

<figure class="fig">
<svg viewBox="0 0 480 376" role="img" aria-label="从正上方看两个参数的损失地形，梯度是一支箭">
<defs><clipPath id="gd10"><rect x="34" y="12" width="434" height="322.2"/></clipPath></defs><g clip-path="url(#gd10)"><ellipse cx="316.8" cy="104.1" rx="1870.1" ry="272.8" transform="rotate(58.28 316.8 104.1)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="316.8" cy="104.1" rx="1520.4" ry="221.8" transform="rotate(58.28 316.8 104.1)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="316.8" cy="104.1" rx="1241.4" ry="181.1" transform="rotate(58.28 316.8 104.1)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="316.8" cy="104.1" rx="1003.8" ry="146.5" transform="rotate(58.28 316.8 104.1)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="316.8" cy="104.1" rx="730.4" ry="106.6" transform="rotate(58.28 316.8 104.1)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="316.8" cy="104.1" rx="486.9" ry="71.0" transform="rotate(58.28 316.8 104.1)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="316.8" cy="104.1" rx="243.5" ry="35.5" transform="rotate(58.28 316.8 104.1)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="316.8" cy="104.1" rx="121.7" ry="17.8" transform="rotate(58.28 316.8 104.1)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/></g><rect x="34.0" y="12.0" width="434.0" height="322.2" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="53.7" y="352.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">−2</text><text x="119.5" y="352.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="185.2" y="352.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="251.0" y="352.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="316.8" y="352.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="382.5" y="352.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="448.3" y="352.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="27.0" y="306.3" font-size="14" text-anchor="end" style="fill:var(--muted)">−1</text><text x="27.0" y="240.6" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="27.0" y="174.8" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="27.0" y="109.1" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><text x="27.0" y="43.3" font-size="14" text-anchor="end" style="fill:var(--muted)">3</text><text x="468.0" y="370.2" font-size="16" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">w</tspan></text><text x="42.0" y="30.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">b</tspan></text><line x1="185.2" y1="235.6" x2="87.5" y2="296.7" style="stroke:var(--muted);stroke-width:2.5;fill:none"/><path d="M80.0 301.3 L86.2 292.2 L90.9 299.8 z" style="fill:var(--muted)"/><line x1="185.2" y1="235.6" x2="281.7" y2="235.6" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:5 4;fill:none"/><path d="M290.5 235.6 L280.4 240.1 L280.4 231.1 z" style="fill:var(--warn)"/><line x1="185.2" y1="235.6" x2="185.2" y2="178.6" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:5 4;fill:none"/><path d="M185.2 169.8 L189.7 179.9 L180.8 179.9 z" style="fill:var(--warn)"/><line x1="185.2" y1="235.6" x2="283.0" y2="174.5" style="stroke:var(--warn);stroke-width:3.5;fill:none"/><path d="M290.5 169.8 L284.3 178.9 L279.6 171.3 z" style="fill:var(--warn)"/><line x1="290.5" y1="235.6" x2="290.5" y2="169.8" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><line x1="185.2" y1="169.8" x2="290.5" y2="169.8" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><text x="237.8" y="255.6" font-size="16" text-anchor="middle" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round"><tspan font-style="italic">w</tspan> 加 1.6</text><text x="177.2" y="194.8" font-size="16" text-anchor="end" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round"><tspan font-style="italic">b</tspan> 加 1</text><text x="251.0" y="164.5" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">−∇<tspan font-style="italic">L</tspan></text><text x="82.6" y="325.3" font-size="16" text-anchor="middle" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">∇<tspan font-style="italic">L</tspan>（上坡）</text><circle cx="185.2" cy="235.6" r="6" style="fill:var(--accent)"/><line x1="309.8" y1="104.1" x2="323.8" y2="104.1" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="316.8" y1="97.1" x2="316.8" y2="111.1" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="328.8" y="96.1" font-size="16" text-anchor="start" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">谷底 (2, 2)</text>
</svg>
<figcaption>图 10　从正上方看这片地形，横轴是 <i>w</i>，纵轴是 <i>b</i>，同一条灰线上损失一样大，越往里越低。蓝点是现在的位置 (0, 0)。两支虚线箭头是 <i>w</i>、<i>b</i> 各自该走的，合成一支就是橙色实线；灰色箭头是它的反方向，也就是梯度的方向。箭头的长度都已经乘过学习率 0.1。</figcaption>
</figure>

向量可以画成一支箭（向量那一讲讲过）。$\nabla L = (-16,\ -10)$ 指向左下，那边是上坡；更新时减去它，走的是 $-\nabla L$，指向右上，那边是下坡。

## 第十三步：为什么这个方向下降得最快

上一步只是让 $w$ 和 $b$ 各走各的。合成的这支箭有一个特别的性质：在所有方向里，它下降得**最快**。一步一步来看为什么。

**(1) 随便朝一个方向走一小步，损失变多少？** 设 $w$ 动了 $p$，$b$ 动了 $q$。$w$ 这边的斜率是 $-16$，动 $p$ 带来大约 $-16p$ 的变化；$b$ 这边的斜率是 $-10$，动 $q$ 带来大约 $-10q$。先动 $w$、再动 $b$，两次变化加起来：

$$
\text{损失的变化} \approx -16\,p - 10\,q
$$

（「大约」是因为走的过程中斜率也在变。步子越小，差得越少。）

**(2) 比较时步子要一样长。** 步子越长变化自然越大，那样比不公平。规定每一步的长度 $\sqrt{p^2 + q^2}$ 都是 0.1，只换方向：

| 方向 | $(p,\ q)$ | $-16p - 10q$ | 真实的变化 |
| --- | --- | --- | --- |
| 只动 $w$ | $(0.1,\ 0)$ | $-1.6$ | $-1.575$ |
| 只动 $b$ | $(0,\ 0.1)$ | $-1$ | $-0.99$ |
| $w$、$b$ 各一半 | $(0.0707,\ 0.0707)$ | $-1.838$ | $-1.806$ |
| 沿 $-\nabla L$ | $(0.0848,\ 0.053)$ | $-1.887$ | $-1.853$ |
| 和 $\nabla L$ 垂直 | $(0.053,\ -0.0848)$ | $0$ | $0.001$ |
| 沿 $+\nabla L$ | $(-0.0848,\ -0.053)$ | $1.887$ | $1.921$ |

第三列是估的，第四列是把新的 $w$、$b$ 代回去重新算的，两列差不多。沿 $-\nabla L$ 走降得最多。

<figure class="fig">
<svg viewBox="0 0 480 364" role="img" aria-label="从同一点朝八个方向各走同样长的一步，损失变化不同">
<defs><clipPath id="gd11"><rect x="34" y="12" width="434" height="322.4"/></clipPath></defs><g clip-path="url(#gd11)"><ellipse cx="499.0" cy="-74.8" rx="3435.6" ry="501.3" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="499.0" cy="-74.8" rx="3147.5" ry="459.2" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="499.0" cy="-74.8" rx="2867.1" ry="418.3" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="499.0" cy="-74.8" rx="2597.1" ry="378.9" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="499.0" cy="-74.8" rx="2341.0" ry="341.5" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="499.0" cy="-74.8" rx="2103.9" ry="307.0" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="499.0" cy="-74.8" rx="1892.9" ry="276.2" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="499.0" cy="-74.8" rx="1655.3" ry="241.5" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="499.0" cy="-74.8" rx="1377.3" ry="200.9" transform="rotate(58.28 499.0 -74.8)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/></g><rect x="34.0" y="12.0" width="434.0" height="322.4" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="468.0" y="354.4" font-size="15" text-anchor="end" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">往右：<tspan font-style="italic">w</tspan> 变大</text><text x="34.0" y="354.4" font-size="15" text-anchor="start" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">往上：<tspan font-style="italic">b</tspan> 变大</text><line x1="251.0" y1="173.2" x2="325.6" y2="126.6" style="stroke:var(--warn);stroke-width:4;fill:none"/><path d="M333.0 121.9 L326.9 131.1 L322.1 123.5 z" style="fill:var(--warn)"/><text x="359.3" y="112.5" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">−1.89</text><line x1="251.0" y1="173.2" x2="270.8" y2="87.5" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M272.7 79.0 L274.9 89.8 L266.1 87.7 z" style="fill:var(--muted)"/><text x="279.7" y="57.4" font-size="17" text-anchor="middle" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">−1.33</text><line x1="251.0" y1="173.2" x2="204.4" y2="98.6" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M199.7 91.2 L208.9 97.3 L201.3 102.1 z" style="fill:var(--muted)"/><text x="183.3" y="73.0" font-size="17" text-anchor="middle" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">0</text><line x1="251.0" y1="173.2" x2="165.3" y2="153.4" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M156.8 151.5 L167.6 149.3 L165.5 158.1 z" style="fill:var(--muted)"/><text x="126.6" y="150.3" font-size="17" text-anchor="middle" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">+1.33</text><line x1="251.0" y1="173.2" x2="176.4" y2="219.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M169.0 224.5 L175.1 215.3 L179.9 222.9 z" style="fill:var(--muted)"/><text x="142.7" y="243.9" font-size="17" text-anchor="middle" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">+1.89</text><line x1="251.0" y1="173.2" x2="231.2" y2="258.9" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M229.3 267.4 L227.1 256.6 L235.9 258.7 z" style="fill:var(--muted)"/><text x="222.3" y="299.0" font-size="17" text-anchor="middle" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">+1.33</text><line x1="251.0" y1="173.2" x2="297.6" y2="247.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M302.3 255.2 L293.1 249.1 L300.7 244.3 z" style="fill:var(--muted)"/><text x="318.7" y="283.4" font-size="17" text-anchor="middle" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">0</text><line x1="251.0" y1="173.2" x2="336.7" y2="193.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M345.2 194.9 L334.4 197.1 L336.5 188.3 z" style="fill:var(--muted)"/><text x="375.4" y="206.1" font-size="17" text-anchor="middle" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">−1.33</text><circle cx="251.0" cy="173.2" r="6" style="fill:var(--accent)"/>
</svg>
<figcaption>图 11　站在 (0, 0)，朝八个方向各走 0.1 那么长（箭头放大画了），数字是损失大约变多少。橙色是 −∇<i>L</i> 的方向，降得最多。标 0 的两支正好顺着灰色等高线。</figcaption>
</figure>

**(3) 为什么一定是它最多？** 看 $-16p - 10q$ 的样子：两个向量 $(-16,\ -10)$ 和 $(p,\ q)$ 逐项相乘再相加，正是**点积**。前一个就是梯度，后一个是这一步。点积还可以用长度和夹角来算（向量那一讲的第四步）：

$$
\nabla L \cdot (p,\ q) = \lVert \nabla L \rVert \times 0.1 \times \cos\theta
$$

$\theta$ 是这一步和梯度的夹角（向量那一讲就用这个字母；它和开头公式里表示全部参数的 $\theta$ 是两回事）。梯度的长度是 $\sqrt{16^2 + 10^2} = \sqrt{356} = 18.87$，步子的长度固定是 0.1，这两个都不随方向变。会变的只有 $\cos\theta$，它最大是 1，最小是 $-1$：

- $\theta = 0°$，顺着梯度走，$\cos\theta = 1$，损失**涨**得最多，$18.87 \times 0.1 = 1.89$。所以梯度指向上坡最陡的方向。
- $\theta = 180°$，正好反着走，$\cos\theta = -1$，损失**降**得最多，是 $-1.89$。这就是 $-\nabla L$。
- $\theta = 90°$，和梯度垂直，$\cos\theta = 0$，损失不变。损失不变的方向就是顺着等高线，所以**梯度总是垂直于等高线**。

<figure class="fig">
<svg viewBox="0 0 480 298" role="img" aria-label="同样长的一步，损失变化随方向与梯度夹角变化，是一条余弦曲线">
<line x1="52.0" y1="130.6" x2="464.0" y2="130.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.0" y1="40.0" x2="52.0" y2="250.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="45.0" y="217.9" font-size="14" text-anchor="end" style="fill:var(--muted)">−2</text><text x="45.0" y="176.8" font-size="14" text-anchor="end" style="fill:var(--muted)">−1</text><text x="45.0" y="135.6" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="45.0" y="94.4" font-size="14" text-anchor="end" style="fill:var(--muted)">+1</text><text x="45.0" y="53.2" font-size="14" text-anchor="end" style="fill:var(--muted)">+2</text><polyline points="52.0,52.9 55.4,53.0 58.9,53.3 62.3,53.9 65.7,54.6 69.2,55.5 72.6,56.7 76.0,58.1 79.5,59.6 82.9,61.4 86.3,63.3 89.8,65.4 93.2,67.7 96.6,70.2 100.1,72.9 103.5,75.7 106.9,78.6 110.4,81.7 113.8,84.9 117.2,88.3 120.7,91.7 124.1,95.3 127.5,99.0 131.0,102.7 134.4,106.6 137.8,110.5 141.3,114.4 144.7,118.4 148.1,122.5 151.6,126.5 155.0,130.6 158.4,134.7 161.9,138.7 165.3,142.7 168.7,146.7 172.2,150.7 175.6,154.6 179.0,158.4 182.5,162.2 185.9,165.9 189.3,169.4 192.8,172.9 196.2,176.3 199.6,179.5 203.1,182.6 206.5,185.5 209.9,188.3 213.4,191.0 216.8,193.4 220.2,195.7 223.7,197.9 227.1,199.8 230.5,201.6 234.0,203.1 237.4,204.5 240.8,205.6 244.3,206.6 247.7,207.3 251.1,207.9 254.6,208.2 258.0,208.3 261.4,208.2 264.9,207.9 268.3,207.3 271.7,206.6 275.2,205.6 278.6,204.5 282.0,203.1 285.5,201.6 288.9,199.8 292.3,197.9 295.8,195.7 299.2,193.4 302.6,191.0 306.1,188.3 309.5,185.5 312.9,182.6 316.4,179.5 319.8,176.3 323.2,172.9 326.7,169.4 330.1,165.9 333.5,162.2 337.0,158.4 340.4,154.6 343.8,150.7 347.3,146.7 350.7,142.7 354.1,138.7 357.6,134.7 361.0,130.6 364.4,126.5 367.9,122.5 371.3,118.4 374.7,114.4 378.2,110.5 381.6,106.6 385.0,102.7 388.5,99.0 391.9,95.3 395.3,91.7 398.8,88.3 402.2,84.9 405.6,81.7 409.1,78.6 412.5,75.7 415.9,72.9 419.4,70.2 422.8,67.7 426.2,65.4 429.7,63.3 433.1,61.4 436.5,59.6 440.0,58.1 443.4,56.7 446.8,55.5 450.3,54.6 453.7,53.9 457.1,53.3 460.6,53.0 464.0,52.9" style="stroke:var(--fg);stroke-width:2.5;fill:none" stroke-linejoin="round"/><text x="52.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0°</text><text x="155.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">90°</text><text x="258.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">180°</text><text x="361.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">270°</text><text x="464.0" y="270.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">360°</text><text x="464.0" y="291.0" font-size="15" text-anchor="end" style="fill:var(--muted)">这一步和 ∇<tspan font-style="italic">L</tspan> 的夹角 <tspan font-style="italic">θ</tspan></text><text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失的变化</text><circle cx="258.0" cy="208.3" r="7" style="fill:var(--warn)"/><text x="258.0" y="233.3" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">正对着下坡：−1.89</text><circle cx="52.0" cy="52.9" r="5" style="fill:var(--muted)"/><circle cx="155.0" cy="130.6" r="5" style="fill:var(--muted)"/><circle cx="361.0" cy="130.6" r="5" style="fill:var(--muted)"/><circle cx="464.0" cy="52.9" r="5" style="fill:var(--muted)"/><text x="165.0" y="120.6" font-size="15" text-anchor="start" style="fill:var(--fg)">顺着等高线：0</text>
</svg>
<figcaption>图 12　把方向转一整圈。损失的变化是一条余弦曲线：0° 正对上坡，涨得最多；180° 正对下坡，降得最多。</figcaption>
</figure>

参数从两个变成几十亿个，图画不出来了，但道理不变：损失的变化仍然是梯度和这一步的点积，步子长度固定时，反着梯度走降得最多。这就是开头那个公式里为什么是减去 $\nabla L$。

## 第十四步：一头撞进窄谷

按规则接着走，$\eta = 0.1$：

| 步数 | $(w,\ b)$ | 损失 $L$ | $\nabla L$ |
| --- | --- | --- | --- |
| 0 | $(0,\ 0)$ | $27$ | $(-16,\ -10)$ |
| 1 | $(1.6,\ 1)$ | $3.6$ | $(-5,\ -3.2)$ |
| 2 | $(2.1,\ 1.32)$ | $1.283$ | $(-1.54,\ -1.06)$ |
| 3 | $(2.254,\ 1.426)$ | $1.053$ | $(-0.452,\ -0.386)$ |
| 4 | $(2.299,\ 1.465)$ | $1.03$ | $(-0.11,\ -0.173)$ |

三步，损失就从 27 降到 1.05，最低是 1，看上去快到了。可是 $(2.254,\ 1.426)$ 离谷底 $(2,\ 2)$ 还差一截，而梯度已经小得可怜。接着走，要到第 117 步，损失和最低点 1 的差才小于 0.001。前 3 步走完了几乎全部高度，剩下的 114 步都在谷底慢慢挪。

<figure class="fig">
<svg viewBox="0 0 480 352" role="img" aria-label="从零点出发，三步冲到谷底线，然后沿谷底慢慢挪">
<defs><clipPath id="gd13"><rect x="34" y="12" width="434" height="297.6"/></clipPath></defs><g clip-path="url(#gd13)"><ellipse cx="257.2" cy="154.6" rx="1763.2" ry="257.3" transform="rotate(58.28 257.2 154.6)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="257.2" cy="154.6" rx="1433.6" ry="209.2" transform="rotate(58.28 257.2 154.6)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="257.2" cy="154.6" rx="1170.5" ry="170.8" transform="rotate(58.28 257.2 154.6)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="257.2" cy="154.6" rx="946.5" ry="138.1" transform="rotate(58.28 257.2 154.6)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="257.2" cy="154.6" rx="688.7" ry="100.5" transform="rotate(58.28 257.2 154.6)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="257.2" cy="154.6" rx="459.1" ry="67.0" transform="rotate(58.28 257.2 154.6)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="257.2" cy="154.6" rx="229.6" ry="33.5" transform="rotate(58.28 257.2 154.6)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="257.2" cy="154.6" rx="114.8" ry="16.7" transform="rotate(58.28 257.2 154.6)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/></g><rect x="34.0" y="12.0" width="434.0" height="297.6" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="71.2" y="327.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="133.2" y="327.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="195.2" y="327.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="257.2" y="327.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="319.2" y="327.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="381.2" y="327.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="443.2" y="327.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="27.0" y="283.6" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="27.0" y="221.6" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="27.0" y="159.6" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><text x="27.0" y="97.6" font-size="14" text-anchor="end" style="fill:var(--muted)">3</text><text x="27.0" y="35.6" font-size="14" text-anchor="end" style="fill:var(--muted)">4</text><text x="468.0" y="345.6" font-size="16" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">w</tspan></text><text x="42.0" y="30.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">b</tspan></text><g clip-path="url(#gd13)"><polyline points="133.2,278.6 232.4,216.6 263.4,196.8 272.9,190.2 275.8,187.8 276.4,186.7 276.5,186.1 276.3,185.5 276.0,185.1 275.8,184.6 275.5,184.2 275.2,183.8 275.0,183.3 274.7,182.9 274.4,182.5 274.2,182.1 273.9,181.7 273.7,181.3 273.5,180.9 273.2,180.5 273.0,180.1 272.8,179.8 272.5,179.4 272.3,179.0 272.1,178.7 271.9,178.3 271.7,178.0 271.4,177.6 271.2,177.3 271.0,177.0 270.8,176.7 270.6,176.3 270.4,176.0 270.2,175.7 270.1,175.4 269.9,175.1 269.7,174.8 269.5,174.5 269.3,174.2 269.1,173.9 269.0,173.6 268.8,173.4 268.6,173.1 268.5,172.8 268.3,172.6 268.1,172.3 268.0,172.0 267.8,171.8 267.7,171.5 267.5,171.3 267.4,171.0 267.2,170.8 267.1,170.6 266.9,170.3 266.8,170.1 266.6,169.9 266.5,169.6 266.4,169.4 266.2,169.2 266.1,169.0 266.0,168.8" style="stroke:var(--accent);stroke-width:2;fill:none" stroke-linejoin="round"/><circle cx="133.2" cy="278.6" r="2.6" style="fill:var(--accent)"/><circle cx="232.4" cy="216.6" r="2.6" style="fill:var(--accent)"/><circle cx="263.4" cy="196.8" r="2.6" style="fill:var(--accent)"/><circle cx="272.9" cy="190.2" r="2.6" style="fill:var(--accent)"/><circle cx="275.8" cy="187.8" r="2.6" style="fill:var(--accent)"/><circle cx="276.4" cy="186.7" r="2.6" style="fill:var(--accent)"/><circle cx="276.5" cy="186.1" r="2.6" style="fill:var(--accent)"/><circle cx="276.3" cy="185.5" r="2.6" style="fill:var(--accent)"/><circle cx="276.0" cy="185.1" r="2.6" style="fill:var(--accent)"/><circle cx="275.8" cy="184.6" r="2.6" style="fill:var(--accent)"/><circle cx="275.5" cy="184.2" r="2.6" style="fill:var(--accent)"/><circle cx="275.2" cy="183.8" r="2.6" style="fill:var(--accent)"/><circle cx="275.0" cy="183.3" r="2.6" style="fill:var(--accent)"/><circle cx="274.7" cy="182.9" r="2.6" style="fill:var(--accent)"/><circle cx="274.4" cy="182.5" r="2.6" style="fill:var(--accent)"/><circle cx="274.2" cy="182.1" r="2.6" style="fill:var(--accent)"/><circle cx="273.9" cy="181.7" r="2.6" style="fill:var(--accent)"/><circle cx="273.7" cy="181.3" r="2.6" style="fill:var(--accent)"/><circle cx="273.5" cy="180.9" r="2.6" style="fill:var(--accent)"/><circle cx="273.2" cy="180.5" r="2.6" style="fill:var(--accent)"/><circle cx="273.0" cy="180.1" r="2.6" style="fill:var(--accent)"/><circle cx="272.8" cy="179.8" r="2.6" style="fill:var(--accent)"/><circle cx="272.5" cy="179.4" r="2.6" style="fill:var(--accent)"/><circle cx="272.3" cy="179.0" r="2.6" style="fill:var(--accent)"/><circle cx="272.1" cy="178.7" r="2.6" style="fill:var(--accent)"/><circle cx="271.9" cy="178.3" r="2.6" style="fill:var(--accent)"/><circle cx="271.7" cy="178.0" r="2.6" style="fill:var(--accent)"/><circle cx="271.4" cy="177.6" r="2.6" style="fill:var(--accent)"/><circle cx="271.2" cy="177.3" r="2.6" style="fill:var(--accent)"/><circle cx="271.0" cy="177.0" r="2.6" style="fill:var(--accent)"/><circle cx="270.8" cy="176.7" r="2.6" style="fill:var(--accent)"/><circle cx="270.6" cy="176.3" r="2.6" style="fill:var(--accent)"/><circle cx="270.4" cy="176.0" r="2.6" style="fill:var(--accent)"/><circle cx="270.2" cy="175.7" r="2.6" style="fill:var(--accent)"/><circle cx="270.1" cy="175.4" r="2.6" style="fill:var(--accent)"/><circle cx="269.9" cy="175.1" r="2.6" style="fill:var(--accent)"/><circle cx="269.7" cy="174.8" r="2.6" style="fill:var(--accent)"/><circle cx="269.5" cy="174.5" r="2.6" style="fill:var(--accent)"/><circle cx="269.3" cy="174.2" r="2.6" style="fill:var(--accent)"/><circle cx="269.1" cy="173.9" r="2.6" style="fill:var(--accent)"/><circle cx="269.0" cy="173.6" r="2.6" style="fill:var(--accent)"/><circle cx="268.8" cy="173.4" r="2.6" style="fill:var(--accent)"/><circle cx="268.6" cy="173.1" r="2.6" style="fill:var(--accent)"/><circle cx="268.5" cy="172.8" r="2.6" style="fill:var(--accent)"/><circle cx="268.3" cy="172.6" r="2.6" style="fill:var(--accent)"/><circle cx="268.1" cy="172.3" r="2.6" style="fill:var(--accent)"/><circle cx="268.0" cy="172.0" r="2.6" style="fill:var(--accent)"/><circle cx="267.8" cy="171.8" r="2.6" style="fill:var(--accent)"/><circle cx="267.7" cy="171.5" r="2.6" style="fill:var(--accent)"/><circle cx="267.5" cy="171.3" r="2.6" style="fill:var(--accent)"/><circle cx="267.4" cy="171.0" r="2.6" style="fill:var(--accent)"/><circle cx="267.2" cy="170.8" r="2.6" style="fill:var(--accent)"/><circle cx="267.1" cy="170.6" r="2.6" style="fill:var(--accent)"/><circle cx="266.9" cy="170.3" r="2.6" style="fill:var(--accent)"/><circle cx="266.8" cy="170.1" r="2.6" style="fill:var(--accent)"/><circle cx="266.6" cy="169.9" r="2.6" style="fill:var(--accent)"/><circle cx="266.5" cy="169.6" r="2.6" style="fill:var(--accent)"/><circle cx="266.4" cy="169.4" r="2.6" style="fill:var(--accent)"/><circle cx="266.2" cy="169.2" r="2.6" style="fill:var(--accent)"/><circle cx="266.1" cy="169.0" r="2.6" style="fill:var(--accent)"/><circle cx="266.0" cy="168.8" r="2.6" style="fill:var(--accent)"/></g><circle cx="133.2" cy="278.6" r="5" style="fill:var(--accent)"/><circle cx="232.4" cy="216.6" r="5" style="fill:var(--accent)"/><circle cx="263.4" cy="196.8" r="5" style="fill:var(--accent)"/><circle cx="272.9" cy="190.2" r="5" style="fill:var(--accent)"/><line x1="250.2" y1="154.6" x2="264.2" y2="154.6" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="257.2" y1="147.6" x2="257.2" y2="161.6" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="137.2" y="300.6" font-size="16" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">出发 (0, 0)</text><text x="244.4" y="228.6" font-size="16" text-anchor="start" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">第 1 步</text><text x="288.9" y="199.0" font-size="16" text-anchor="start" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">第 3 步</text><text x="271.2" y="155.6" font-size="16" text-anchor="start" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">谷底</text>
</svg>
<figcaption>图 13　从 (0, 0) 出发走 60 步，每个蓝点是一步。头三步就冲进了谷里，剩下 57 步挤在一起，沿着又长又平的谷底往十字那里挪，还没到。</figcaption>
</figure>

图里的等高线又长又窄，这种地形叫**窄谷**。为什么会这样？站在谷底 $(2,\ 2)$，朝两个方向各走一段一样长的路：

- **$w$ 加 1.5，$b$ 加 1。** 前面 1 个人的猜测加 $1.5 + 1 = 2.5$，前面 2 个人的加 $3 + 1 = 4$，全都猜多了。误差从 $1,\ -1,\ 1,\ -1$ 变成 $3.5,\ 1.5,\ 5,\ 3$，损失从 1 升到 $(12.25 + 2.25 + 25 + 9)/4 = 12.125$，**升了 11.125**。
- **$w$ 加 1，$b$ 减 1.5。** 前面 1 个人的猜测变化 $1 - 1.5 = -0.5$，前面 2 个人的变化 $2 - 1.5 = +0.5$，一加一减几乎抵消。误差变成 $0.5,\ -1.5,\ 1.5,\ -0.5$，损失是 $(0.25 + 2.25 + 2.25 + 0.25)/4 = 1.25$，**只升了 0.25**。

两段路的长度都是 $\sqrt{1.5^2 + 1^2} = \sqrt{3.25} = 1.803$，一个升 11.125，一个升 0.25，差 44.5 倍。第一个方向是陡峭的谷壁，第二个方向是平缓的谷底。

沿着这两个方向看，地形各自是第九步那样的一个碗。因为从谷底往一个方向走，走的距离减半，每个误差变化的量也减半，平方以后升高的部分就是四分之一。拿谷壁方向验算：只走一半，$w$ 加 0.75、$b$ 加 0.5，损失升 2.78125，正是 11.125 的四分之一。升高和距离的平方成正比，所以可以用同一个式子换算出曲率，$d$ 是离谷底走了多远。升高的部分等于 $\frac{1}{2} a d^2$，$d^2 = 3.25$，所以 $a = 2 \times \text{升高} / 3.25$：

- 谷壁方向：$a = 2 \times 11.125 / 3.25 = 6.85$，学习率上限 $2 / 6.85 = 0.29$。
- 谷底方向：$a = 2 \times 0.25 / 3.25 = 0.15$，$\eta = 0.1$ 时每走一步，距离只乘 $1 - 0.1 \times 0.15 = 0.985$，要大约 150 步才能缩到原来的十分之一。

把所有方向都试一遍，最陡和最缓的曲率也是 6.85 和 0.15，所以这两个方向就代表了谷壁和谷底。

那把学习率加到接近上限，比如 0.28 呢？第 1 步从 $(0,\ 0)$ 走到 $(4.48,\ 2.8)$，跨过山谷，落到对面的谷壁上，损失还有 23；第 2 步又弹回 $(0.34,\ 0.27)$，损失 19.6。这时谷壁方向的乘数是 $1 - 0.28 \times 6.85 = -0.92$，每步都跳到对面，只近一点点：

<figure class="fig">
<svg viewBox="0 0 480 339" role="img" aria-label="学习率 0.28 时在两边谷壁之间来回弹">
<defs><clipPath id="gd14"><rect x="34" y="12" width="434" height="285.2"/></clipPath></defs><g clip-path="url(#gd14)"><ellipse cx="238.6" cy="142.2" rx="1763.2" ry="257.3" transform="rotate(58.28 238.6 142.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="238.6" cy="142.2" rx="1433.6" ry="209.2" transform="rotate(58.28 238.6 142.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="238.6" cy="142.2" rx="1170.5" ry="170.8" transform="rotate(58.28 238.6 142.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="238.6" cy="142.2" rx="946.5" ry="138.1" transform="rotate(58.28 238.6 142.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="238.6" cy="142.2" rx="688.7" ry="100.5" transform="rotate(58.28 238.6 142.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="238.6" cy="142.2" rx="459.1" ry="67.0" transform="rotate(58.28 238.6 142.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="238.6" cy="142.2" rx="229.6" ry="33.5" transform="rotate(58.28 238.6 142.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="238.6" cy="142.2" rx="114.8" ry="16.7" transform="rotate(58.28 238.6 142.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/></g><rect x="34.0" y="12.0" width="434.0" height="285.2" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="52.6" y="315.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="114.6" y="315.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="176.6" y="315.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="238.6" y="315.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="300.6" y="315.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="362.6" y="315.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="424.6" y="315.2" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="27.0" y="271.2" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="27.0" y="209.2" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="27.0" y="147.2" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><text x="27.0" y="85.2" font-size="14" text-anchor="end" style="fill:var(--muted)">3</text><text x="27.0" y="23.2" font-size="14" text-anchor="end" style="fill:var(--muted)">4</text><text x="468.0" y="333.2" font-size="16" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">w</tspan></text><text x="42.0" y="30.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">b</tspan></text><line x1="114.6" y1="266.2" x2="386.3" y2="96.4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M392.4 92.6 L387.3 100.1 L383.4 93.8 z" style="fill:var(--accent)"/><line x1="392.4" y1="92.6" x2="141.6" y2="245.8" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M135.4 249.5 L140.5 242.1 L144.4 248.4 z" style="fill:var(--accent)"/><line x1="135.4" y1="249.5" x2="363.9" y2="106.6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M370.0 102.8 L365.0 110.2 L361.1 104.0 z" style="fill:var(--accent)"/><line x1="370.0" y1="102.8" x2="159.1" y2="231.5" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M152.9 235.2 L158.0 227.8 L161.8 234.1 z" style="fill:var(--accent)"/><line x1="152.9" y1="235.2" x2="344.9" y2="115.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M351.0 111.2 L346.0 118.6 L342.1 112.4 z" style="fill:var(--accent)"/><line x1="351.0" y1="111.2" x2="173.7" y2="219.2" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M167.5 223.0 L172.7 215.6 L176.5 221.8 z" style="fill:var(--accent)"/><line x1="167.5" y1="223.0" x2="328.8" y2="121.9" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M334.9 118.1 L329.9 125.5 L326.0 119.3 z" style="fill:var(--accent)"/><line x1="334.9" y1="118.1" x2="186.0" y2="208.7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M179.8 212.5 L184.9 205.1 L188.7 211.3 z" style="fill:var(--accent)"/><circle cx="114.6" cy="266.2" r="4.5" style="fill:var(--accent)"/><circle cx="392.4" cy="92.6" r="4.5" style="fill:var(--accent)"/><circle cx="135.4" cy="249.5" r="4.5" style="fill:var(--accent)"/><circle cx="370.0" cy="102.8" r="4.5" style="fill:var(--accent)"/><circle cx="152.9" cy="235.2" r="4.5" style="fill:var(--accent)"/><circle cx="351.0" cy="111.2" r="4.5" style="fill:var(--accent)"/><circle cx="167.5" cy="223.0" r="4.5" style="fill:var(--accent)"/><circle cx="334.9" cy="118.1" r="4.5" style="fill:var(--accent)"/><circle cx="179.8" cy="212.5" r="4.5" style="fill:var(--accent)"/><line x1="231.6" y1="142.2" x2="245.6" y2="142.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="238.6" y1="135.2" x2="238.6" y2="149.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="118.6" y="288.2" font-size="16" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">出发 (0, 0)</text><text x="388.4" y="78.6" font-size="16" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">第 1 步</text><text x="125.4" y="239.5" font-size="16" text-anchor="end" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">第 2 步</text><text x="226.6" y="134.2" font-size="16" text-anchor="end" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:4;stroke-linejoin:round">谷底</text>
</svg>
<figcaption>图 14　还是从 (0, 0) 出发，学习率换成 0.28，走 8 步。每一步都横跨山谷落到对面的谷壁上，沿着谷底的方向却只挪了一点点。</figcaption>
</figure>

麻烦就在这里：**学习率被谷壁卡住，不能超过 0.29，可这个学习率对谷底来说太小了。** 真实网络的损失地形也测出过类似的情形：绝大多数方向的曲率接近 0，少数几个方向特别陡（Sagun 等人 2017 年、Ghorbani 等人 2019 年的论文）。

<details class="pause"><summary>停一下：为什么不能在谷壁方向用小一点的学习率，在谷底方向用大一点的？</summary>

因为 $w$ 和 $b$ 用的是同一个 $\eta$，而且谷壁和谷底都不是单独的 $w$ 或 $b$ 方向，它们是两个参数搭配出来的斜方向。规则里只有一个数可以调，调大了谷壁发散，调小了谷底更慢。下面两步讲的就是两种绕开它的办法。

</details>

## 第十五步：Momentum：把速度攒起来

换一个出发点，单独看谷底这一段。假设一开始不管前面几个人，都猜平均数 5 min，也就是 $w = 0$、$b = 5$。误差是 2、0、0、$-2$，损失是 $(4 + 0 + 0 + 4)/4 = 2$，不算差。四条记录的 $2\,e\,x$ 是 4、0、0、$-8$，$2\,e$ 是 4、0、0、$-4$，各自平均：

$$
\begin{aligned}
\frac{\partial L}{\partial w} &= \frac{4 + 0 + 0 - 8}{4} = -1 \\[4pt]
\frac{\partial L}{\partial b} &= \frac{4 + 0 + 0 - 4}{4} = 0
\end{aligned}
$$

梯度只有 $(-1,\ 0)$，每步只能挪一点点。普通梯度下降从这里出发，要 234 步才能让损失和最低点 1 的差小于 0.001。

**Momentum**（动量）的想法是：像一个从坡上滚下来的球，不只看脚下这一刻的坡度，还带着之前攒下的速度。给每个参数加一个「速度」$u$，一开始是 0，每一步先更新速度，再按速度走：

$$
\begin{aligned}
u &\leftarrow 0.9\,u + \nabla L \\
(w,\ b) &\leftarrow (w,\ b) - \eta\,u
\end{aligned}
$$

0.9 是「上一步的速度留下多少」，常用的就是 0.9。$\eta$ 还是 0.1，手算三步：

| 第几步 | $\nabla L$ | 速度 $u$ | 走到 |
| --- | --- | --- | --- |
| 1 | $(-1,\ 0)$ | $(-1,\ 0)$ | $(0.1,\ 5)$ |
| 2 | $(-0.5,\ 0.3)$ | $(-1.4,\ 0.3)$ | $(0.24,\ 4.97)$ |
| 3 | $(0.11,\ 0.66)$ | $(-1.15,\ 0.93)$ | $(0.355,\ 4.877)$ |

同样三步，普通梯度下降依次走到 $(0.1,\ 5)$、$(0.15,\ 4.97)$、$(0.184,\ 4.931)$。第 1 步，速度等于梯度，两种走法一样。第 2 步，梯度是 $(-0.5,\ 0.3)$，速度是 $0.9 \times (-1,\ 0) + (-0.5,\ 0.3) = (-1.4,\ 0.3)$，$w$ 走 $0.1 \times 1.4 = 0.14$，普通走法只走 $0.1 \times 0.5 = 0.05$。第 3 步，两边的位置已经不同，表里的梯度是在 Momentum 自己的位置 $(0.24,\ 4.97)$ 上算的。它的 $w$ 走到了 0.355，普通走法才到 0.184。

速度能攒到多大？假设梯度一直是 1，$u$ 依次是 1、$0.9 + 1 = 1.9$、$0.9 \times 1.9 + 1 = 2.71$……它会停在某个数 $u$ 上不再变，那时 $u = 0.9\,u + 1$，移项得 $0.1\,u = 1$，$u = 10$。也就是说，**方向一直不变，步子最多能变成 10 倍**。如果梯度一会儿是 1、一会儿是 $-1$，$u$ 依次是 1、$-0.1$、$0.91$、$-0.18$……互相抵消，攒不起来。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="梯度方向不变时速度越攒越大，方向来回变时互相抵消">
<text x="12.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">梯度一直是 1</text><line x1="12.0" y1="170.0" x2="228.0" y2="170.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="18.0" y="148.0" width="18.0" height="22.0" rx="2" style="fill:var(--ok)"/><text x="27.0" y="141.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="44.0" y="128.2" width="18.0" height="41.8" rx="2" style="fill:var(--ok)"/><text x="53.0" y="121.2" font-size="14" text-anchor="middle" style="fill:var(--fg)">1.9</text><rect x="70.0" y="110.4" width="18.0" height="59.6" rx="2" style="fill:var(--ok)"/><rect x="96.0" y="94.3" width="18.0" height="75.7" rx="2" style="fill:var(--ok)"/><rect x="122.0" y="79.9" width="18.0" height="90.1" rx="2" style="fill:var(--ok)"/><rect x="148.0" y="66.9" width="18.0" height="103.1" rx="2" style="fill:var(--ok)"/><rect x="174.0" y="55.2" width="18.0" height="114.8" rx="2" style="fill:var(--ok)"/><rect x="200.0" y="44.7" width="18.0" height="125.3" rx="2" style="fill:var(--ok)"/><text x="209.0" y="37.7" font-size="14" text-anchor="middle" style="fill:var(--fg)">5.7</text><text x="228.0" y="214.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第 1 到 8 步</text><text x="252.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">梯度在 1 和 −1 之间来回</text><line x1="252.0" y1="170.0" x2="468.0" y2="170.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="258.0" y="148.0" width="18.0" height="22.0" rx="2" style="fill:var(--ok)"/><text x="267.0" y="141.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="284.0" y="170.0" width="18.0" height="2.2" rx="2" style="fill:var(--ok)"/><rect x="310.0" y="150.0" width="18.0" height="20.0" rx="2" style="fill:var(--ok)"/><rect x="336.0" y="170.0" width="18.0" height="4.0" rx="2" style="fill:var(--ok)"/><rect x="362.0" y="151.6" width="18.0" height="18.4" rx="2" style="fill:var(--ok)"/><rect x="388.0" y="170.0" width="18.0" height="5.4" rx="2" style="fill:var(--ok)"/><rect x="414.0" y="152.9" width="18.0" height="17.1" rx="2" style="fill:var(--ok)"/><text x="423.0" y="145.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.78</text><rect x="440.0" y="170.0" width="18.0" height="6.6" rx="2" style="fill:var(--ok)"/><text x="449.0" y="194.6" font-size="14" text-anchor="middle" style="fill:var(--fg)">−0.3</text><text x="468.0" y="214.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第 1 到 8 步</text>
</svg>
<figcaption>图 15　绿柱是每一步的速度 <i>u</i>。左边方向不变，越攒越快；右边一正一负，攒不起来。</figcaption>
</figure>

这正好对付窄谷：沿着谷底，梯度一直指向同一边，越攒越快；横着谷壁，一旦像图 14 那样来回弹，梯度就来回变号，自己抵消。同样从 $(0,\ 5)$ 出发、同样 $\eta = 0.1$，Momentum 只要 44 步。坏处是带着速度停不下来，会冲过头再折返：$w$ 最远冲到过 2.44，才慢慢回到 2。

## 第十六步：Adam：每个参数有自己的步长

Momentum 解决的是「方向一致就走快点」。还有一个问题：不同参数的梯度，大小可以差很多倍，可它们共用一个 $\eta$。梯度大的参数步子太大，梯度小的参数几乎不动。

**Adam** 给每个参数多记一样东西：它的梯度平时有多大，然后用这个大小去除，让大家的步子差不多长。每个参数各自维护两个数，$g$ 是这一步的梯度：

$$
\begin{aligned}
m &\leftarrow 0.9\,m + 0.1\,g \\
v &\leftarrow 0.999\,v + 0.001\,g^2
\end{aligned}
$$

- $m$ 是**梯度的滑动平均**：旧的留 90%，新的占 10%。它说的是「最近大致往哪边走」，和 Momentum 的速度是一个意思。
- $v$ 是**梯度平方的滑动平均**：旧的留 99.9%，新的占 0.1%。平方去掉了正负号，再开根号，$\sqrt{v}$ 说的是「梯度平时有多大」。

还差一处修正。$m$ 和 $v$ 都从 0 开始，头几步被这个 0 拖着，偏小得厉害。第 1 步 $m = 0.9 \times 0 + 0.1\,g = 0.1\,g$，只有真实梯度的十分之一。第 2 步，$g$ 的份额一共是 $0.9 \times 0.1 + 0.1 = 0.19$，也不到 1。规律是第 $t$ 步的份额加起来等于 $1 - 0.9^t$（$t = 2$ 时 $1 - 0.81 = 0.19$，对得上），除以它就补回来了。$v$ 同样处理，只是把 0.9 换成 0.999：

$$
\hat m = \frac{m}{1 - 0.9^t} \qquad \hat v = \frac{v}{1 - 0.999^t}
$$

最后更新参数：

$$
w \leftarrow w - \eta\,\frac{\hat m}{\sqrt{\hat v} + \varepsilon}
$$

$\varepsilon = 10^{-8}$，小到不影响结果，只为了防止除以 0，下面第一步就会用到。$b$ 也用同样的式子，只是记自己的 $m$ 和 $v$。0.9、0.999 和 $10^{-8}$ 是 Adam 论文给的默认值，训练大模型时不一定照搬，比如 DeepSeek-V3 把 0.999 换成了 0.95。

从同一个 $(0,\ 5)$ 出发，$\eta = 0.1$，手算两步。

**第 1 步，$w$ 的梯度是 $-1$：**

$$
\begin{aligned}
m &= 0.1 \times (-1) = -0.1 \\
v &= 0.001 \times (-1)^2 = 0.001 \\
\hat m &= -0.1 \div 0.1 = -1 \\
\hat v &= 0.001 \div 0.001 = 1
\end{aligned}
$$

$$
w = 0 - 0.1 \times \frac{-1}{\sqrt{1}} = 0.1
$$

$b$ 的梯度是 0，$\hat m$ 和 $\hat v$ 都是 0，这一步是 $0 / (0 + \varepsilon) = 0$，$b$ 不动。没有 $\varepsilon$，这里就成了 $0/0$。

**第 2 步。** 在 $(0.1,\ 5)$ 处，梯度是 $(-0.5,\ 0.3)$（和 Momentum 表里第 2 行相同）。这时除数是 $1 - 0.9^2 = 0.19$ 和 $1 - 0.999^2 = 0.001999$。先算 $w$。$m$ 里旧的留下 $0.9 \times (-0.1) = -0.09$，新的占 $0.1 \times (-0.5) = -0.05$；$v$ 里旧的留下 $0.999 \times 0.001 = 0.000999$，新的占 $0.001 \times 0.25 = 0.00025$：

$$
\begin{aligned}
m &= -0.09 - 0.05 = -0.14 \\
v &= 0.000999 + 0.00025 = 0.001249 \\
\hat m &= -0.14 \div 0.19 = -0.7368 \\
\hat v &= 0.001249 \div 0.001999 = 0.6248
\end{aligned}
$$

$$
\begin{aligned}
w &= 0.1 - 0.1 \times \frac{-0.7368}{\sqrt{0.6248}} \\[6pt]
&= 0.1 - 0.1 \times \frac{-0.7368}{0.7904} \\[6pt]
&= 0.1 + 0.0932 = 0.1932
\end{aligned}
$$

再算 $b$，它的 $m$、$v$ 上一步都是 0：

$$
\begin{aligned}
m &= 0.1 \times 0.3 = 0.03 \\
v &= 0.001 \times 0.3^2 = 0.00009 \\
\hat m &= 0.03 \div 0.19 = 0.1579 \\
\hat v &= 0.00009 \div 0.001999 = 0.04502
\end{aligned}
$$

$$
\begin{aligned}
b &= 5 - 0.1 \times \frac{0.1579}{\sqrt{0.04502}} \\[6pt]
&= 5 - 0.1 \times \frac{0.1579}{0.2122} \\[6pt]
&= 5 - 0.0744 = 4.9256
\end{aligned}
$$

看 $b$：它的梯度只有 0.3，普通梯度下降只会挪 $0.1 \times 0.3 = 0.03$，Adam 挪了 0.0744。$w$ 挪了 0.0932，两个参数的步子差不多长，都接近 $\eta = 0.1$。

这不是巧合。假设某个参数的梯度一直是 $g$，那么 $\hat m = g$，$\hat v = g^2$，$\hat m / \sqrt{\hat v} = g / \lvert g \rvert$，不是 1 就是 $-1$。**梯度的大小被约掉了，只剩方向，每步都走一个 $\eta$。** 如果梯度的方向来回变，$\hat m$ 会互相抵消、接近 0，$\sqrt{\hat v}$ 却不会，步子就自动变小。

<details class="pause"><summary>停一下：换成从 (0, 0) 出发，两个梯度是 −16 和 −10。Adam 的第一步，<i>w</i> 和 <i>b</i> 各走多远？</summary>

$w$：$\hat m = 0.1 \times (-16) / 0.1 = -16$，$\hat v = 0.001 \times 256 / 0.001 = 256$，$\sqrt{256} = 16$，所以走 $0.1 \times 16/16 = 0.1$。

$b$：$\hat m = -10$，$\sqrt{\hat v} = \sqrt{100} = 10$，也走 0.1。

梯度差了 1.6 倍，步子一样长。普通梯度下降的第一步是 $w$ 走 1.6、$b$ 走 1.0，比它长得多。所以 Adam 的 $\eta$ 和普通梯度下降的 $\eta$ 含义不同，不能直接照搬：在 Adam 里，$\eta$ 差不多就是每个参数每步走多远。

</details>

## 第十七步：三种走法放在一起

前面 Momentum 和 Adam 都只手算了两三步。现在让三种走法从同一个 $(0,\ 5)$ 出发，都用 $\eta = 0.1$，各走 40 步：

<figure class="fig">
<svg viewBox="0 0 480 261" role="img" aria-label="三种走法从同一点出发走 40 步的路线">
<text x="14.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">普通梯度下降</text><defs><clipPath id="gd160"><rect x="14" y="32" width="140" height="194.6"/></clipPath></defs><g clip-path="url(#gd160)"><ellipse cx="107.9" cy="153.2" rx="971.1" ry="141.7" transform="rotate(58.28 107.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="107.9" cy="153.2" rx="789.5" ry="115.2" transform="rotate(58.28 107.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="107.9" cy="153.2" rx="644.6" ry="94.1" transform="rotate(58.28 107.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="107.9" cy="153.2" rx="521.3" ry="76.1" transform="rotate(58.28 107.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="107.9" cy="153.2" rx="379.3" ry="55.3" transform="rotate(58.28 107.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="107.9" cy="153.2" rx="252.9" ry="36.9" transform="rotate(58.28 107.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="107.9" cy="153.2" rx="126.4" ry="18.4" transform="rotate(58.28 107.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="107.9" cy="153.2" rx="63.2" ry="9.2" transform="rotate(58.28 107.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/></g><rect x="14.0" y="32.0" width="140.0" height="194.6" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><g clip-path="url(#gd160)"><polyline points="39.6,50.8 43.0,50.8 44.7,51.8 45.9,53.1 46.9,54.6 47.8,56.0 48.7,57.4 49.5,58.8 50.4,60.2 51.2,61.5 52.1,62.9 52.9,64.2 53.7,65.5 54.5,66.8 55.2,68.0 56.0,69.3 56.8,70.5 57.5,71.7 58.3,72.9 59.0,74.1 59.7,75.2 60.4,76.3 61.1,77.5 61.8,78.6 62.4,79.7 63.1,80.7 63.8,81.8 64.4,82.8 65.0,83.9 65.7,84.9 66.3,85.9 66.9,86.9 67.5,87.8 68.1,88.8 68.7,89.7 69.2,90.6 69.8,91.6 70.3,92.5 70.9,93.3 71.4,94.2 72.0,95.1" style="stroke:var(--accent);stroke-width:1.8;fill:none" stroke-linejoin="round"/><circle cx="39.6" cy="50.8" r="2.4" style="fill:var(--accent)"/><circle cx="43.0" cy="50.8" r="2.4" style="fill:var(--accent)"/><circle cx="44.7" cy="51.8" r="2.4" style="fill:var(--accent)"/><circle cx="45.9" cy="53.1" r="2.4" style="fill:var(--accent)"/><circle cx="46.9" cy="54.6" r="2.4" style="fill:var(--accent)"/><circle cx="47.8" cy="56.0" r="2.4" style="fill:var(--accent)"/><circle cx="48.7" cy="57.4" r="2.4" style="fill:var(--accent)"/><circle cx="49.5" cy="58.8" r="2.4" style="fill:var(--accent)"/><circle cx="50.4" cy="60.2" r="2.4" style="fill:var(--accent)"/><circle cx="51.2" cy="61.5" r="2.4" style="fill:var(--accent)"/><circle cx="52.1" cy="62.9" r="2.4" style="fill:var(--accent)"/><circle cx="52.9" cy="64.2" r="2.4" style="fill:var(--accent)"/><circle cx="53.7" cy="65.5" r="2.4" style="fill:var(--accent)"/><circle cx="54.5" cy="66.8" r="2.4" style="fill:var(--accent)"/><circle cx="55.2" cy="68.0" r="2.4" style="fill:var(--accent)"/><circle cx="56.0" cy="69.3" r="2.4" style="fill:var(--accent)"/><circle cx="56.8" cy="70.5" r="2.4" style="fill:var(--accent)"/><circle cx="57.5" cy="71.7" r="2.4" style="fill:var(--accent)"/><circle cx="58.3" cy="72.9" r="2.4" style="fill:var(--accent)"/><circle cx="59.0" cy="74.1" r="2.4" style="fill:var(--accent)"/><circle cx="59.7" cy="75.2" r="2.4" style="fill:var(--accent)"/><circle cx="60.4" cy="76.3" r="2.4" style="fill:var(--accent)"/><circle cx="61.1" cy="77.5" r="2.4" style="fill:var(--accent)"/><circle cx="61.8" cy="78.6" r="2.4" style="fill:var(--accent)"/><circle cx="62.4" cy="79.7" r="2.4" style="fill:var(--accent)"/><circle cx="63.1" cy="80.7" r="2.4" style="fill:var(--accent)"/><circle cx="63.8" cy="81.8" r="2.4" style="fill:var(--accent)"/><circle cx="64.4" cy="82.8" r="2.4" style="fill:var(--accent)"/><circle cx="65.0" cy="83.9" r="2.4" style="fill:var(--accent)"/><circle cx="65.7" cy="84.9" r="2.4" style="fill:var(--accent)"/><circle cx="66.3" cy="85.9" r="2.4" style="fill:var(--accent)"/><circle cx="66.9" cy="86.9" r="2.4" style="fill:var(--accent)"/><circle cx="67.5" cy="87.8" r="2.4" style="fill:var(--accent)"/><circle cx="68.1" cy="88.8" r="2.4" style="fill:var(--accent)"/><circle cx="68.7" cy="89.7" r="2.4" style="fill:var(--accent)"/><circle cx="69.2" cy="90.6" r="2.4" style="fill:var(--accent)"/><circle cx="69.8" cy="91.6" r="2.4" style="fill:var(--accent)"/><circle cx="70.3" cy="92.5" r="2.4" style="fill:var(--accent)"/><circle cx="70.9" cy="93.3" r="2.4" style="fill:var(--accent)"/><circle cx="71.4" cy="94.2" r="2.4" style="fill:var(--accent)"/><circle cx="72.0" cy="95.1" r="2.4" style="fill:var(--accent)"/></g><line x1="100.9" y1="153.2" x2="114.9" y2="153.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="107.9" y1="146.2" x2="107.9" y2="160.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><circle cx="39.6" cy="50.8" r="5" style="fill:var(--accent)"/><text x="14.0" y="248.6" font-size="15" text-anchor="start" style="fill:var(--fg)">到 (0.95, 3.7)</text><text x="170.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">Momentum</text><defs><clipPath id="gd161"><rect x="170" y="32" width="140" height="194.6"/></clipPath></defs><g clip-path="url(#gd161)"><ellipse cx="263.9" cy="153.2" rx="971.1" ry="141.7" transform="rotate(58.28 263.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="263.9" cy="153.2" rx="789.5" ry="115.2" transform="rotate(58.28 263.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="263.9" cy="153.2" rx="644.6" ry="94.1" transform="rotate(58.28 263.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="263.9" cy="153.2" rx="521.3" ry="76.1" transform="rotate(58.28 263.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="263.9" cy="153.2" rx="379.3" ry="55.3" transform="rotate(58.28 263.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="263.9" cy="153.2" rx="252.9" ry="36.9" transform="rotate(58.28 263.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="263.9" cy="153.2" rx="126.4" ry="18.4" transform="rotate(58.28 263.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="263.9" cy="153.2" rx="63.2" ry="9.2" transform="rotate(58.28 263.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/></g><rect x="170.0" y="32.0" width="140.0" height="194.6" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><g clip-path="url(#gd161)"><polyline points="195.6,50.8 199.0,50.8 203.8,51.8 207.7,55.0 209.9,60.6 211.0,68.0 213.0,75.9 217.0,83.1 223.0,89.6 229.8,95.9 235.7,102.7 240.0,110.6 243.0,119.0 245.9,127.2 249.7,134.3 254.5,140.3 259.7,145.4 264.1,150.3 267.1,155.4 268.9,160.5 270.1,165.1 271.7,168.8 273.9,171.3 276.3,172.9 278.1,174.2 279.0,175.4 278.9,176.6 278.3,177.5 277.9,177.7 277.8,177.2 278.1,176.2 278.1,174.9 277.5,173.6 276.3,172.5 274.8,171.3 273.5,170.0 272.5,168.2 271.8,166.2 271.2,164.2 270.2,162.4 269.0,160.8" style="stroke:var(--ok);stroke-width:1.8;fill:none" stroke-linejoin="round"/><circle cx="195.6" cy="50.8" r="2.4" style="fill:var(--ok)"/><circle cx="199.0" cy="50.8" r="2.4" style="fill:var(--ok)"/><circle cx="203.8" cy="51.8" r="2.4" style="fill:var(--ok)"/><circle cx="207.7" cy="55.0" r="2.4" style="fill:var(--ok)"/><circle cx="209.9" cy="60.6" r="2.4" style="fill:var(--ok)"/><circle cx="211.0" cy="68.0" r="2.4" style="fill:var(--ok)"/><circle cx="213.0" cy="75.9" r="2.4" style="fill:var(--ok)"/><circle cx="217.0" cy="83.1" r="2.4" style="fill:var(--ok)"/><circle cx="223.0" cy="89.6" r="2.4" style="fill:var(--ok)"/><circle cx="229.8" cy="95.9" r="2.4" style="fill:var(--ok)"/><circle cx="235.7" cy="102.7" r="2.4" style="fill:var(--ok)"/><circle cx="240.0" cy="110.6" r="2.4" style="fill:var(--ok)"/><circle cx="243.0" cy="119.0" r="2.4" style="fill:var(--ok)"/><circle cx="245.9" cy="127.2" r="2.4" style="fill:var(--ok)"/><circle cx="249.7" cy="134.3" r="2.4" style="fill:var(--ok)"/><circle cx="254.5" cy="140.3" r="2.4" style="fill:var(--ok)"/><circle cx="259.7" cy="145.4" r="2.4" style="fill:var(--ok)"/><circle cx="264.1" cy="150.3" r="2.4" style="fill:var(--ok)"/><circle cx="267.1" cy="155.4" r="2.4" style="fill:var(--ok)"/><circle cx="268.9" cy="160.5" r="2.4" style="fill:var(--ok)"/><circle cx="270.1" cy="165.1" r="2.4" style="fill:var(--ok)"/><circle cx="271.7" cy="168.8" r="2.4" style="fill:var(--ok)"/><circle cx="273.9" cy="171.3" r="2.4" style="fill:var(--ok)"/><circle cx="276.3" cy="172.9" r="2.4" style="fill:var(--ok)"/><circle cx="278.1" cy="174.2" r="2.4" style="fill:var(--ok)"/><circle cx="279.0" cy="175.4" r="2.4" style="fill:var(--ok)"/><circle cx="278.9" cy="176.6" r="2.4" style="fill:var(--ok)"/><circle cx="278.3" cy="177.5" r="2.4" style="fill:var(--ok)"/><circle cx="277.9" cy="177.7" r="2.4" style="fill:var(--ok)"/><circle cx="277.8" cy="177.2" r="2.4" style="fill:var(--ok)"/><circle cx="278.1" cy="176.2" r="2.4" style="fill:var(--ok)"/><circle cx="278.1" cy="174.9" r="2.4" style="fill:var(--ok)"/><circle cx="277.5" cy="173.6" r="2.4" style="fill:var(--ok)"/><circle cx="276.3" cy="172.5" r="2.4" style="fill:var(--ok)"/><circle cx="274.8" cy="171.3" r="2.4" style="fill:var(--ok)"/><circle cx="273.5" cy="170.0" r="2.4" style="fill:var(--ok)"/><circle cx="272.5" cy="168.2" r="2.4" style="fill:var(--ok)"/><circle cx="271.8" cy="166.2" r="2.4" style="fill:var(--ok)"/><circle cx="271.2" cy="164.2" r="2.4" style="fill:var(--ok)"/><circle cx="270.2" cy="162.4" r="2.4" style="fill:var(--ok)"/><circle cx="269.0" cy="160.8" r="2.4" style="fill:var(--ok)"/></g><line x1="256.9" y1="153.2" x2="270.9" y2="153.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="263.9" y1="146.2" x2="263.9" y2="160.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><circle cx="195.6" cy="50.8" r="5" style="fill:var(--ok)"/><text x="170.0" y="248.6" font-size="15" text-anchor="start" style="fill:var(--fg)">到 (2.15, 1.78)</text><text x="326.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">Adam</text><defs><clipPath id="gd162"><rect x="326" y="32" width="140" height="194.6"/></clipPath></defs><g clip-path="url(#gd162)"><ellipse cx="419.9" cy="153.2" rx="971.1" ry="141.7" transform="rotate(58.28 419.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="419.9" cy="153.2" rx="789.5" ry="115.2" transform="rotate(58.28 419.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="419.9" cy="153.2" rx="644.6" ry="94.1" transform="rotate(58.28 419.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="419.9" cy="153.2" rx="521.3" ry="76.1" transform="rotate(58.28 419.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="419.9" cy="153.2" rx="379.3" ry="55.3" transform="rotate(58.28 419.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="419.9" cy="153.2" rx="252.9" ry="36.9" transform="rotate(58.28 419.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="419.9" cy="153.2" rx="126.4" ry="18.4" transform="rotate(58.28 419.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/><ellipse cx="419.9" cy="153.2" rx="63.2" ry="9.2" transform="rotate(58.28 419.9 153.2)" style="fill:var(--fg);fill-opacity:.032;stroke:var(--muted);stroke-width:1;stroke-opacity:.55"/></g><rect x="326.0" y="32.0" width="140.0" height="194.6" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><g clip-path="url(#gd162)"><polyline points="351.6,50.8 355.0,50.8 358.2,53.3 361.1,56.2 363.6,59.3 365.7,62.5 367.5,65.8 369.0,69.2 370.5,72.5 372.0,75.8 373.6,79.1 375.4,82.3 377.3,85.4 379.4,88.5 381.5,91.5 383.7,94.4 385.8,97.3 387.8,100.2 389.7,103.1 391.5,106.0 393.1,108.9 394.6,111.8 396.0,114.6 397.5,117.3 399.0,119.9 400.6,122.5 402.1,124.9 403.7,127.1 405.3,129.4 406.8,131.5 408.1,133.6 409.4,135.6 410.5,137.6 411.5,139.5 412.5,141.3 413.4,143.0 414.4,144.6 415.3,146.1 416.2,147.5 417.1,148.7 418.0,149.9" style="stroke:var(--fg);stroke-width:1.8;fill:none" stroke-linejoin="round"/><circle cx="351.6" cy="50.8" r="2.4" style="fill:var(--fg)"/><circle cx="355.0" cy="50.8" r="2.4" style="fill:var(--fg)"/><circle cx="358.2" cy="53.3" r="2.4" style="fill:var(--fg)"/><circle cx="361.1" cy="56.2" r="2.4" style="fill:var(--fg)"/><circle cx="363.6" cy="59.3" r="2.4" style="fill:var(--fg)"/><circle cx="365.7" cy="62.5" r="2.4" style="fill:var(--fg)"/><circle cx="367.5" cy="65.8" r="2.4" style="fill:var(--fg)"/><circle cx="369.0" cy="69.2" r="2.4" style="fill:var(--fg)"/><circle cx="370.5" cy="72.5" r="2.4" style="fill:var(--fg)"/><circle cx="372.0" cy="75.8" r="2.4" style="fill:var(--fg)"/><circle cx="373.6" cy="79.1" r="2.4" style="fill:var(--fg)"/><circle cx="375.4" cy="82.3" r="2.4" style="fill:var(--fg)"/><circle cx="377.3" cy="85.4" r="2.4" style="fill:var(--fg)"/><circle cx="379.4" cy="88.5" r="2.4" style="fill:var(--fg)"/><circle cx="381.5" cy="91.5" r="2.4" style="fill:var(--fg)"/><circle cx="383.7" cy="94.4" r="2.4" style="fill:var(--fg)"/><circle cx="385.8" cy="97.3" r="2.4" style="fill:var(--fg)"/><circle cx="387.8" cy="100.2" r="2.4" style="fill:var(--fg)"/><circle cx="389.7" cy="103.1" r="2.4" style="fill:var(--fg)"/><circle cx="391.5" cy="106.0" r="2.4" style="fill:var(--fg)"/><circle cx="393.1" cy="108.9" r="2.4" style="fill:var(--fg)"/><circle cx="394.6" cy="111.8" r="2.4" style="fill:var(--fg)"/><circle cx="396.0" cy="114.6" r="2.4" style="fill:var(--fg)"/><circle cx="397.5" cy="117.3" r="2.4" style="fill:var(--fg)"/><circle cx="399.0" cy="119.9" r="2.4" style="fill:var(--fg)"/><circle cx="400.6" cy="122.5" r="2.4" style="fill:var(--fg)"/><circle cx="402.1" cy="124.9" r="2.4" style="fill:var(--fg)"/><circle cx="403.7" cy="127.1" r="2.4" style="fill:var(--fg)"/><circle cx="405.3" cy="129.4" r="2.4" style="fill:var(--fg)"/><circle cx="406.8" cy="131.5" r="2.4" style="fill:var(--fg)"/><circle cx="408.1" cy="133.6" r="2.4" style="fill:var(--fg)"/><circle cx="409.4" cy="135.6" r="2.4" style="fill:var(--fg)"/><circle cx="410.5" cy="137.6" r="2.4" style="fill:var(--fg)"/><circle cx="411.5" cy="139.5" r="2.4" style="fill:var(--fg)"/><circle cx="412.5" cy="141.3" r="2.4" style="fill:var(--fg)"/><circle cx="413.4" cy="143.0" r="2.4" style="fill:var(--fg)"/><circle cx="414.4" cy="144.6" r="2.4" style="fill:var(--fg)"/><circle cx="415.3" cy="146.1" r="2.4" style="fill:var(--fg)"/><circle cx="416.2" cy="147.5" r="2.4" style="fill:var(--fg)"/><circle cx="417.1" cy="148.7" r="2.4" style="fill:var(--fg)"/><circle cx="418.0" cy="149.9" r="2.4" style="fill:var(--fg)"/></g><line x1="412.9" y1="153.2" x2="426.9" y2="153.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="419.9" y1="146.2" x2="419.9" y2="160.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><circle cx="351.6" cy="50.8" r="5" style="fill:var(--fg)"/><text x="326.0" y="248.6" font-size="15" text-anchor="start" style="fill:var(--fg)">到 (1.94, 2.1)</text>
</svg>
<figcaption>图 16　都从左上角的 (0, 5) 出发，学习率都是 0.1，各走 40 步，十字是谷底 (2, 2)。普通梯度下降走了不到一半；Momentum 冲过了谷底，正在折返；Adam 已经到谷底边上。</figcaption>
</figure>

再接着走，把每一步的损失比最低点高出多少画成曲线：

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="三种走法离最低损失还差多少，随步数变化">
<line x1="56.0" y1="246.0" x2="464.0" y2="246.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="56.0" y1="36.0" x2="56.0" y2="246.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失比最低点高出多少</text><text x="50.0" y="55.7" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><line x1="56.0" y1="50.7" x2="464.0" y2="50.7" style="stroke:var(--line);stroke-width:1;stroke-dasharray:4 4;fill:none"/><text x="50.0" y="104.5" font-size="14" text-anchor="end" style="fill:var(--muted)">0.1</text><line x1="56.0" y1="99.5" x2="464.0" y2="99.5" style="stroke:var(--line);stroke-width:1;stroke-dasharray:4 4;fill:none"/><text x="50.0" y="153.3" font-size="14" text-anchor="end" style="fill:var(--muted)">0.01</text><line x1="56.0" y1="148.3" x2="464.0" y2="148.3" style="stroke:var(--line);stroke-width:1;stroke-dasharray:4 4;fill:none"/><text x="50.0" y="202.2" font-size="14" text-anchor="end" style="fill:var(--muted)">0.001</text><line x1="56.0" y1="197.2" x2="464.0" y2="197.2" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><text x="50.0" y="251.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0.0001</text><text x="56.0" y="264.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="158.0" y="264.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">60</text><text x="260.0" y="264.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">120</text><text x="362.0" y="264.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">180</text><text x="464.0" y="264.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">240</text><text x="464.0" y="284.0" font-size="15" text-anchor="end" style="fill:var(--muted)">步数</text><defs><clipPath id="gd17"><rect x="56" y="36" width="408" height="210"/></clipPath></defs><polyline points="56.0,50.7 57.7,52.3 59.4,53.0 61.1,53.7 62.8,54.3 64.5,54.9 66.2,55.5 67.9,56.2 69.6,56.8 71.3,57.4 73.0,58.0 74.7,58.7 76.4,59.3 78.1,59.9 79.8,60.5 81.5,61.2 83.2,61.8 84.9,62.4 86.6,63.0 88.3,63.6 90.0,64.3 91.7,64.9 93.4,65.5 95.1,66.1 96.8,66.8 98.5,67.4 100.2,68.0 101.9,68.6 103.6,69.3 105.3,69.9 107.0,70.5 108.7,71.1 110.4,71.8 112.1,72.4 113.8,73.0 115.5,73.6 117.2,74.2 118.9,74.9 120.6,75.5 122.3,76.1 124.0,76.7 125.7,77.4 127.4,78.0 129.1,78.6 130.8,79.2 132.5,79.9 134.2,80.5 135.9,81.1 137.6,81.7 139.3,82.4 141.0,83.0 142.7,83.6 144.4,84.2 146.1,84.8 147.8,85.5 149.5,86.1 151.2,86.7 152.9,87.3 154.6,88.0 156.3,88.6 158.0,89.2 159.7,89.8 161.4,90.5 163.1,91.1 164.8,91.7 166.5,92.3 168.2,92.9 169.9,93.6 171.6,94.2 173.3,94.8 175.0,95.4 176.7,96.1 178.4,96.7 180.1,97.3 181.8,97.9 183.5,98.6 185.2,99.2 186.9,99.8 188.6,100.4 190.3,101.1 192.0,101.7 193.7,102.3 195.4,102.9 197.1,103.5 198.8,104.2 200.5,104.8 202.2,105.4 203.9,106.0 205.6,106.7 207.3,107.3 209.0,107.9 210.7,108.5 212.4,109.2 214.1,109.8 215.8,110.4 217.5,111.0 219.2,111.7 220.9,112.3 222.6,112.9 224.3,113.5 226.0,114.1 227.7,114.8 229.4,115.4 231.1,116.0 232.8,116.6 234.5,117.3 236.2,117.9 237.9,118.5 239.6,119.1 241.3,119.8 243.0,120.4 244.7,121.0 246.4,121.6 248.1,122.3 249.8,122.9 251.5,123.5 253.2,124.1 254.9,124.7 256.6,125.4 258.3,126.0 260.0,126.6 261.7,127.2 263.4,127.9 265.1,128.5 266.8,129.1 268.5,129.7 270.2,130.4 271.9,131.0 273.6,131.6 275.3,132.2 277.0,132.8 278.7,133.5 280.4,134.1 282.1,134.7 283.8,135.3 285.5,136.0 287.2,136.6 288.9,137.2 290.6,137.8 292.3,138.5 294.0,139.1 295.7,139.7 297.4,140.3 299.1,141.0 300.8,141.6 302.5,142.2 304.2,142.8 305.9,143.4 307.6,144.1 309.3,144.7 311.0,145.3 312.7,145.9 314.4,146.6 316.1,147.2 317.8,147.8 319.5,148.4 321.2,149.1 322.9,149.7 324.6,150.3 326.3,150.9 328.0,151.6 329.7,152.2 331.4,152.8 333.1,153.4 334.8,154.0 336.5,154.7 338.2,155.3 339.9,155.9 341.6,156.5 343.3,157.2 345.0,157.8 346.7,158.4 348.4,159.0 350.1,159.7 351.8,160.3 353.5,160.9 355.2,161.5 356.9,162.2 358.6,162.8 360.3,163.4 362.0,164.0 363.7,164.6 365.4,165.3 367.1,165.9 368.8,166.5 370.5,167.1 372.2,167.8 373.9,168.4 375.6,169.0 377.3,169.6 379.0,170.3 380.7,170.9 382.4,171.5 384.1,172.1 385.8,172.8 387.5,173.4 389.2,174.0 390.9,174.6 392.6,175.2 394.3,175.9 396.0,176.5 397.7,177.1 399.4,177.7 401.1,178.4 402.8,179.0 404.5,179.6 406.2,180.2 407.9,180.9 409.6,181.5 411.3,182.1 413.0,182.7 414.7,183.3 416.4,184.0 418.1,184.6 419.8,185.2 421.5,185.8 423.2,186.5 424.9,187.1 426.6,187.7 428.3,188.3 430.0,189.0 431.7,189.6 433.4,190.2 435.1,190.8 436.8,191.5 438.5,192.1 440.2,192.7 441.9,193.3 443.6,193.9 445.3,194.6 447.0,195.2 448.7,195.8 450.4,196.4 452.1,197.1 453.8,197.7 455.5,198.3 457.2,198.9 458.9,199.6 460.6,200.2 462.3,200.8 464.0,201.4" clip-path="url(#gd17)" style="stroke:var(--accent);stroke-width:2;fill:none" stroke-linejoin="round"/><polyline points="56.0,50.7 57.7,52.3 59.4,53.3 61.1,54.2 62.8,57.0 64.5,60.5 66.2,63.1 67.9,66.6 69.6,72.1 71.3,77.5 73.0,82.0 74.7,89.2 76.4,99.4 78.1,107.0 79.8,114.8 81.5,133.6 83.2,160.4 84.9,151.1 86.6,152.3 88.3,161.6 90.0,141.5 91.7,128.5 93.4,125.4 95.1,122.4 96.8,117.1 98.5,114.6 100.2,114.7 101.9,114.0 103.6,113.0 105.3,114.2 107.0,116.2 108.7,117.3 110.4,119.1 112.1,122.8 113.8,126.4 115.5,129.3 117.2,133.9 118.9,140.4 120.6,145.7 122.3,151.2 124.0,160.7 125.7,172.1 127.4,179.2 129.1,190.2 130.8,222.0 132.5,236.7 134.2,211.2 135.9,211.5 137.6,208.0 139.3,193.0 141.0,185.8 142.7,184.1 144.4,180.9 146.1,177.1 147.8,176.2 149.5,176.8 151.2,176.2 152.9,176.3 154.6,178.3 156.3,180.4 158.0,181.9 159.7,184.7 161.4,189.0 163.1,192.7 164.8,196.2 166.5,202.2 168.2,209.3 169.9,214.7 171.6,221.7 173.3,234.2 175.0,246.2 176.7,252.4 178.4,269.8 180.1,349.0 181.8,285.1 183.5,267.3 185.2,266.4 186.9,258.8 188.6,248.5 190.3,244.7 192.0,243.5 193.7,240.6 195.4,238.2 197.1,238.6 198.8,239.3 200.5,239.1 202.2,240.2 203.9,242.9 205.6,245.1 207.3,247.1 209.0,251.0 210.7,255.7 212.4,259.5 214.1,264.1 215.8,271.5 217.5,278.9 219.2,284.6 220.9,294.3 222.6,310.6 224.3,321.1 226.0,326.6 227.7,354.9 229.4,377.2 231.1,332.4 232.8,323.2 234.5,321.0 236.2,313.2 237.9,306.5 239.6,304.8 241.3,303.8 243.0,301.3 244.7,300.4 246.4,301.6 248.1,302.3 249.8,302.7 251.5,304.8 253.2,308.0 254.9,310.3 256.6,313.1 258.3,317.9 260.0,322.9 261.7,327.0 263.4,333.0 265.1,341.8 266.8,349.2 268.5,355.9 270.2,369.8 271.9,390.7 273.6,394.6 275.3,399.8 277.0,428.2 278.7,405.0 280.4,384.6 282.1,379.9 283.8,376.8 285.5,370.2 287.2,366.2 288.9,365.7 290.6,364.7 292.3,363.0 294.0,363.4 295.7,365.0 297.4,365.9 299.1,367.1 300.8,370.1 302.5,373.4 304.2,376.0 305.9,379.8 307.6,385.6 309.3,390.7 311.0,395.3 312.7,403.2 314.4,413.3 316.1,420.4 317.8,429.2 319.5,450.4 321.2,473.6 322.9,462.4 324.6,466.7 326.3,472.4 328.0,451.1 329.7,440.1 331.4,437.7 333.1,434.1 334.8,429.0 336.5,427.1 338.2,427.2 339.9,426.3 341.6,425.6 343.3,427.0 345.0,428.9 346.7,430.0 348.4,432.1 350.1,435.9 351.8,439.3 353.5,442.3 355.2,447.4 356.9,453.8 358.6,459.0 360.3,464.8 362.0,475.0 363.7,486.0 365.4,490.2 367.1,490.2 368.8,490.2 370.5,490.2 372.2,490.2 373.9,490.2 375.6,490.2 377.3,490.2 379.0,490.2 380.7,490.2 382.4,490.2 384.1,489.2 385.8,488.8 387.5,489.3 389.2,488.6 390.9,489.0 392.6,490.2 394.3,490.2 396.0,490.2 397.7,490.2 399.4,490.2 401.1,490.2 402.8,490.2 404.5,490.2 406.2,490.2 407.9,490.2 409.6,490.2 411.3,490.2 413.0,490.2 414.7,490.2 416.4,490.2 418.1,490.2 419.8,490.2 421.5,490.2 423.2,490.2 424.9,490.2 426.6,490.2 428.3,490.2 430.0,490.2 431.7,490.2 433.4,490.2 435.1,490.2 436.8,490.2 438.5,490.2 440.2,490.2 441.9,490.2 443.6,490.2 445.3,490.2 447.0,490.2 448.7,490.2 450.4,490.2 452.1,490.2 453.8,490.2 455.5,490.2 457.2,490.2 458.9,490.2 460.6,490.2 462.3,490.2 464.0,490.2" clip-path="url(#gd17)" style="stroke:var(--ok);stroke-width:2;fill:none" stroke-linejoin="round"/><polyline points="56.0,50.7 57.7,52.3 59.4,53.8 61.1,55.2 62.8,56.6 64.5,58.1 66.2,59.6 67.9,61.3 69.6,62.9 71.3,64.6 73.0,66.3 74.7,68.1 76.4,70.0 78.1,72.0 79.8,74.1 81.5,76.3 83.2,78.5 84.9,80.8 86.6,83.2 88.3,85.8 90.0,88.4 91.7,91.2 93.4,94.1 95.1,97.1 96.8,100.2 98.5,103.5 100.2,107.0 101.9,110.7 103.6,114.6 105.3,118.7 107.0,123.0 108.7,127.6 110.4,132.6 112.1,138.1 113.8,143.9 115.5,150.2 117.2,157.0 118.9,165.0 120.6,174.3 122.3,185.4 124.0,198.2 125.7,213.3 127.4,233.7 129.1,266.2 130.8,263.1 132.5,232.1 134.2,214.7 135.9,204.2 137.6,197.3 139.3,192.2 141.0,187.9 142.7,184.5 144.4,181.8 146.1,180.0 147.8,178.8 149.5,177.9 151.2,177.3 152.9,177.0 154.6,177.2 156.3,177.7 158.0,178.4 159.7,179.3 161.4,180.5 163.1,182.0 164.8,183.7 166.5,185.6 168.2,187.7 169.9,190.1 171.6,192.8 173.3,195.7 175.0,198.8 176.7,202.2 178.4,205.9 180.1,210.0 181.8,214.5 183.5,219.3 185.2,224.5 186.9,230.3 188.6,237.0 190.3,244.3 192.0,252.5 193.7,261.9 195.4,273.7 197.1,289.4 198.8,309.8 200.5,334.4 202.2,346.8 203.9,327.2 205.6,307.1 207.3,293.4 209.0,284.6 210.7,278.7 212.4,274.4 214.1,270.8 215.8,268.1 217.5,266.4 219.2,265.3 220.9,264.6 222.6,264.3 224.3,264.5 226.0,265.2 227.7,266.1 229.4,267.4 231.1,268.9 232.8,270.9 234.5,273.2 236.2,275.7 237.9,278.6 239.6,281.9 241.3,285.6 243.0,289.6 244.7,294.0 246.4,298.9 248.1,304.5 249.8,310.7 251.5,317.6 253.2,325.5 254.9,335.1 256.6,346.5 258.3,359.9 260.0,378.0 261.7,411.0 263.4,482.9 265.1,404.1 266.8,382.4 268.5,370.3 270.2,361.4 271.9,354.6 273.6,349.9 275.3,346.7 277.0,344.3 278.7,342.5 280.4,341.4 282.1,341.1 283.8,341.2 285.5,341.7 287.2,342.6 288.9,344.0 290.6,345.8 292.3,347.9 294.0,350.4 295.7,353.4 297.4,356.8 299.1,360.5 300.8,364.8 302.5,369.7 304.2,375.1 305.9,381.1 307.6,388.1 309.3,396.3 311.0,405.8 312.7,416.8 314.4,431.5 316.1,453.4 317.8,485.8 319.5,490.2 321.2,470.7 322.9,451.3 324.6,437.8 326.3,429.1 328.0,423.4 329.7,419.2 331.4,415.9 333.1,413.7 334.8,412.5 336.5,411.8 338.2,411.6 339.9,412.1 341.6,413.1 343.3,414.5 345.0,416.3 346.7,418.6 348.4,421.4 350.1,424.5 351.8,428.2 353.5,432.5 355.2,437.3 356.9,442.7 358.6,448.9 360.3,456.3 362.0,464.6 363.7,474.3 365.4,486.9 367.1,490.2 368.8,490.2 370.5,490.2 372.2,490.2 373.9,490.2 375.6,490.2 377.3,490.2 379.0,490.2 380.7,487.3 382.4,483.4 384.1,480.9 385.8,479.3 387.5,478.2 389.2,478.0 390.9,478.4 392.6,479.3 394.3,480.6 396.0,482.6 397.7,485.0 399.4,487.9 401.1,490.2 402.8,490.2 404.5,490.2 406.2,490.2 407.9,490.2 409.6,490.2 411.3,490.2 413.0,490.2 414.7,490.2 416.4,490.2 418.1,490.2 419.8,490.2 421.5,490.2 423.2,490.2 424.9,490.2 426.6,490.2 428.3,490.2 430.0,490.2 431.7,490.2 433.4,490.2 435.1,490.2 436.8,490.2 438.5,490.2 440.2,490.2 441.9,490.2 443.6,490.2 445.3,490.2 447.0,490.2 448.7,490.2 450.4,490.2 452.1,490.2 453.8,490.2 455.5,490.2 457.2,490.2 458.9,490.2 460.6,490.2 462.3,490.2 464.0,490.2" clip-path="url(#gd17)" style="stroke:var(--fg);stroke-width:2;fill:none" stroke-linejoin="round"/><text x="273.6" y="120.0" font-size="16" text-anchor="start" style="fill:var(--accent)">普通梯度下降</text><line x1="188.6" y1="163.0" x2="209.0" y2="163.0" style="stroke:var(--ok);stroke-width:3;fill:none"/><text x="215.8" y="168.0" font-size="16" text-anchor="start" style="fill:var(--ok)">Momentum</text><line x1="188.6" y1="183.5" x2="209.0" y2="183.5" style="stroke:var(--fg);stroke-width:3;fill:none"/><text x="215.8" y="188.5" font-size="16" text-anchor="start" style="fill:var(--fg)">Adam</text>
</svg>
<figcaption>图 17　纵轴每格差 10 倍。第一次碰到虚线 0.001，普通梯度下降要 234 步，Momentum 44 步，Adam 40 步；后两条线碰到以后又翘起来一下，是冲过头再折返。</figcaption>
</figure>

三种走法每一步的花费几乎一样，都是算一次梯度，差别只在拿到梯度以后怎么用。普通梯度下降把学习率加到 0.28（离上限 0.29 只差一点），也还要 83 步。

这是一个只有两个参数的小例子，步数的比例不能照搬到别的问题上。能带走的是原因：在平缓的谷底，梯度很小，普通梯度下降的步子跟着变小；Momentum 把同方向的小步攒成大步，Adam 把梯度的大小约掉，所以都不容易被小梯度拖慢。

## 回到真实模型

真实训练就是上面这些步骤，换了规模：

- **参数。** Llama-3-8B 有 80.3 亿个参数，梯度就是 80.3 亿个数，每个参数一个斜率。总不能挪 80.3 亿次，每次重算一遍损失。真正的算法叫**反向传播**，一次就能把所有斜率算出来，隔两讲专门讲。
- **批。** Llama 3 405B 训练到后期，一批是 1600 万个 token；按计划走 120 万步。
- **优化器。** 决定「拿到梯度以后怎么走」的规则叫优化器。多年来训练大模型默认几乎都是 AdamW，再配上先升后降的学习率曲线。AdamW 是 Adam 加上一个动作：每步让权重再缩小一点点（权重衰减，下一讲会讲为什么要缩小），并且把这个缩小和 Adam 的步子分开做。Llama 3 和 DeepSeek-V3 用的都是它。
- **新的选择。** 2025 年以来，Kimi K2、GLM-4.5、DeepSeek-V4 等大模型改用另一个优化器 Muon。它也先攒动量，再把整个矩阵的更新量处理一遍，让它在各个方向上差不多大，免得只在少数几个方向上学，要解决的和窄谷是同一类问题。它只管矩阵，DeepSeek-V4 的嵌入表这类参数仍然用 AdamW。怎么「处理一遍」，Muon 那一讲会用一张 $2 \times 2$ 的表从头算。
- **学习率。** 先从 0 升到峰值，再慢慢降下来。后半段为什么要降，第十步已经看到了：到了谷底停不稳，学习率越小晃得越小。前半段为什么要升，预训练那一讲会算。

## 实验里讲了什么

0. **把 $w$ 挪一点点。** 拖 $w$ 看四条记录的误差和损失怎么变；再把 $\Delta$ 从 1 缩到 0.001，看「变化 ÷ $\Delta$」怎么逼近斜率。
1. **看斜率，往下走一步。** 从 $w = 0$ 一步步走出第七步的表；换成有两个坑的曲线，点不同的地方出发。
2. **学习率。** 拖学习率和曲率，看每步的乘数、四种收敛情形，以及 $2/a$ 这条上限。
3. **两个参数。** 先转动一步的方向，自己找出降得最多的那个；再让普通梯度下降、Momentum、Adam 从同一点出发，在四种地形上比较步数。
4. **拟合一条直线。** 左边看直线被拉向数据，右边看同一过程在 $(w,\ b)$ 地形上的路线；数据可以选本文的 4 条，或者随机生成的 40 条。
5. **批量大小。** 先用本文的 4 条记录看每批 4 条、2 条、1 条；再用 200 条记录，花同样的计算量，比较批量 1、8、32、200 各走多远、抖多厉害。
6. **一步一步算 Momentum 和 Adam。** 每按一次走一步，把 $m$、$v$、$\hat m$、$\hat v$ 逐个列出来，和本文第十五、十六步对照。

## 和前后两讲的关系

前面几讲讲的都是模型训练好以后怎么运行：token 怎么进出、注意力和 MLP 怎么算、KV cache 怎么存、权重怎么量化、怎么同时服务很多人、上一讲的 MoE 怎么每次只用一部分参数。那些矩阵里的数从哪来，这一讲给了答案：从随机数出发，每次看一批数据，算出梯度，走一小步，重复上百万次。

下一讲问一个新问题：训练损失压得越低，模型就越好吗？答案是不一定，这就是过拟合与泛化。再下一讲讲残差连接：网络一深，梯度为什么会传不回去，一个加号又是怎么解决的。

## 延伸阅读

- Diederik P. Kingma, Jimmy Ba, *Adam: A Method for Stochastic Optimization* (2014)，$0.9$、$0.999$、$10^{-8}$ 这组默认值的出处
- Ilya Loshchilov, Frank Hutter, *Decoupled Weight Decay Regularization* (2017)，AdamW 的出处
- Gabriel Goh, *Why Momentum Really Works*, Distill (2017)，可交互
- Levent Sagun et al., *Empirical Analysis of the Hessian of Over-Parametrized Neural Networks* (2017)，真实网络的曲率长什么样
- Behrooz Ghorbani et al., *An Investigation into Neural Net Optimization via Hessian Eigenvalue Density* (2019)
- Jingyuan Liu et al., *Muon is Scalable for LLM Training* (2025)
- 3Blue1Brown，《深度学习》系列里讲梯度下降与反向传播的几集
