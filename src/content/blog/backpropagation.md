---
title: "反向传播是怎么算梯度的：链式法则在计算图上走一遍"
description: "梯度下降要的梯度从哪来。先用一个只有三个数的算式，从「挪一点点，看结果变多少」推出链式法则；再换成 13 个参数的小网络，前向每个值、反向每个梯度都手算一遍，用数值微分核对，然后真的走一步。最后讲清楚权重的梯度为什么是外积、分叉处为什么要相加、为什么几十亿个参数也只要反向走一趟。六个可交互实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["训练", "反向传播", "链式法则", "计算图", "autograd"]
lab: /labs/backpropagation/
series: ai-mastery
order: 30
---

<!-- 本文由 labs-src/backpropagation/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

梯度下降每走一步，都要先知道一件事：**每个参数挪一点点，损失会变多少**。这个「变多少」就是梯度。反向传播是算梯度的办法：把损失的计算拆成一串小步骤，每个小步骤都有一个很好算的放大倍数；然后从损失 $L$ 出发倒着走，每退一步，就乘上这一步的放大倍数：

$$
\frac{\partial L}{\partial\,\text{输入}} = \frac{\partial L}{\partial\,\text{输出}} \times \frac{\partial\,\text{输出}}{\partial\,\text{输入}}
$$

$\frac{\partial L}{\partial\,\text{输入}}$ 读作「$L$ 对输入的梯度」：输入挪一点点，$L$ 变的是它的几倍。退到头，所有参数的梯度就都有了，而且只走一趟。下面先用一个只有三个数的算式走一遍，再换成一个有 13 个参数的小网络，每个数都手算出来。

## 第一步：先用笨办法算一个梯度

先看这个算式：

$$
y = (ab + c)^2
$$

取 $a = 2$、$b = 3$、$c = 1$。它就像一个最小的神经元：$a$ 是权重，$b$ 是输入，$c$ 是偏置，最后的平方像平方误差。代进去：

$$
y = (2 \times 3 + 1)^2 = 7^2 = 49
$$

问题是：**$a$ 挪一点点，$y$ 会变多少？** 直接试一次。$b$ 和 $c$ 不动，把 $a$ 从 2 挪到 2.01：

$$
y = (2.01 \times 3 + 1)^2 = 7.03^2 = 49.4209
$$

$a$ 多了 0.01，$y$ 多了 0.4209，后者是前者的 42.09 倍。再挪得小一点：

| $a$ 挪了 | 新的 $y$ | $y$ 变了 | 相除 |
| --- | --- | --- | --- |
| 0.01 | 49.4209 | 0.4209 | 42.09 |
| 0.001 | 49.042009 | 0.042009 | 42.009 |
| 0.0001 | 49.00420009 | 0.00420009 | 42.0009 |

挪得越小，倍数越接近 42。这个 42 就是 $y$ 对 $a$ 的梯度，记作 $\frac{\partial y}{\partial a}$。$\partial$ 的意思是「别的数都按住，只挪这一个」。这个 42 也就是梯度下降那一讲说的斜率、上一讲说的导数，三个名字说的是同一件事：输出变了多少 ÷ 输入变了多少。（严格说，所有参数的斜率排成的一整串数才叫梯度；平时说「某个参数的梯度」，指的是其中属于它的那一个。）

这个办法叫**数值微分**。它很直接，但有两个缺点：结果是近似的；每个数都要单独挪一次，把整个式子重算一遍。三个数要重算三遍，几十亿个参数就要重算几十亿遍。所以要弄清楚，42 到底是怎么来的。

## 第二步：42 是两段放大倍数乘出来的

把括号里的东西叫作 $v$，算式就成了两个函数套在一起（$b = 3$、$c = 1$ 已经代进去）：

$$
v = 3a + 1 \qquad y = v^2
$$

$a$ 先影响 $v$，$v$ 再影响 $y$。一段一段看。

**第一段，从 $a$ 到 $v$。** $a$ 挪 0.01，$v$ 从 7 变成 7.03，动了 0.03，是 3 倍。这个 3 就是 $a$ 前面乘的那个数；后面的 $+1$ 挪之前和挪之后都有，相减时约掉了。

**第二段，从 $v$ 到 $y$。** 把 $v$ 挪的那一点点记作 $\Delta$（读作 delta，意思是「变了多少」）。$v$ 变成 $v + \Delta$，平方展开：

$$
(v + \Delta)^2 = v^2 + 2v\Delta + \Delta^2
$$

减去原来的 $v^2$，$y$ 变了 $2v\Delta + \Delta^2$。除以 $\Delta$，得到倍数：

$$
\frac{2v\Delta + \Delta^2}{\Delta} = 2v + \Delta
$$

$\Delta$ 越小，这个倍数越接近 $2v$。现在 $v = 7$，所以是 14 倍。

**两段接起来。** $a$ 动 0.01，$v$ 动 $0.01 \times 3 = 0.03$，$y$ 动 $0.03 \times 14 = 0.42$：

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="a 动 0.01，v 动 0.03，y 动 0.42，两段放大倍数是 3 和 14">
<text x="14.0" y="37.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">a</tspan><tspan> 动了</tspan></text><rect x="92.0" y="16.0" width="8.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="108.0" y="37.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.01</text><line x1="98.0" y1="51.0" x2="98.0" y2="77.0" style="stroke:var(--ok);stroke-width:2.5;fill:none"/><path d="M98.0 85.0 L93.9 75.9 L102.1 75.9 z" style="fill:var(--ok)"/><text x="112.0" y="74.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">× 3</text><text x="14.0" y="111.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">v</tspan><tspan> 动了</tspan></text><rect x="92.0" y="90.0" width="24.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="124.0" y="111.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.03</text><line x1="98.0" y1="125.0" x2="98.0" y2="151.0" style="stroke:var(--ok);stroke-width:2.5;fill:none"/><path d="M98.0 159.0 L93.9 149.9 L102.1 149.9 z" style="fill:var(--ok)"/><text x="112.0" y="148.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">× 14</text><text x="14.0" y="185.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">y</tspan><tspan> 动了</tspan></text><rect x="92.0" y="164.0" width="336.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="420.0" y="185.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--bg)">0.42</text>
</svg>
<figcaption>图 1　蓝条是每个量动了多少，按真实比例画。<i>a</i> 动一点点，经过第一段放大 3 倍，再经过第二段放大 14 倍，<i>y</i> 动的一共是 <i>a</i> 的 42 倍。</figcaption>
</figure>

总的倍数就是两段相乘：

$$
14 \times 3 = 42
$$

正好是第一步试出来的数。（第一步的 $y$ 变了 0.4209，比 0.42 多 0.0009，多出来的就是 $\Delta^2 = 0.03^2$。挪得越小，它消失得越快。）

写成一般的式子：

$$
\frac{\partial y}{\partial a} = \frac{\partial y}{\partial v} \times \frac{\partial v}{\partial a}
$$

这就是**链式法则**：函数一层套一层时，总的倍数等于每一层的倍数相乘。每一层自己的倍数叫**局部导数**，它只看这一层的输入和输出，不管外面还套着什么。

<details class="pause"><summary>停一下：只把 <i>c</i> 挪 0.01，<i>y</i> 大约变多少？</summary>

$v = ab + c$，$c$ 动多少，$v$ 就动多少，所以第一段的倍数是 1。第二段还是从 $v$ 到 $y$，14 倍。总的倍数是 $14 \times 1 = 14$，$y$ 大约变 $14 \times 0.01 = 0.14$。

验算：$(6 + 1.01)^2 = 7.01^2 = 49.1401$，变了 0.1401。

</details>

## 第三步：拆成计算图，每个节点只做一件小事

$v = ab + c$ 里还有两种运算，一次乘、一次加。继续拆，拆到每个式子只剩一种运算：

$$
u = ab \qquad v = u + c \qquad y = v^2
$$

把每个数画成一个方框，谁参与算出谁，就从谁连一条线过去。这样的图叫**计算图**，方框叫**节点**。

从左往右算出每个节点的值，叫**前向**：$u = 2 \times 3 = 6$，$v = 6 + 1 = 7$，$y = 7^2 = 49$。

每条线上都有一个局部导数。三种运算，逐个算：

- **乘法** $u = ab$。把 $a$ 挪 $\Delta$，$(a + \Delta)\,b = ab + \Delta b$，$u$ 变了 $\Delta b$，除以 $\Delta$ 是 $b$。所以 $\frac{\partial u}{\partial a} = b = 3$。挪 $b$ 的时候，留下来的就是 $a$：$\frac{\partial u}{\partial b} = a = 2$。一句话：**乘法的局部导数是「另一个数」**。
- **加法** $v = u + c$。哪个数动多少，和就动多少，所以两个局部导数都是 1。
- **平方** $y = v^2$。第二步算过，是 $2v = 14$。

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="y = (ab+c) 的平方的计算图：前向的值和每条边的局部导数">
<line x1="67.0" y1="62.0" x2="130.7" y2="112.1" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M137.0 117.0 L127.3 114.6 L132.3 108.2 z" style="fill:var(--line)"/><line x1="67.0" y1="172.0" x2="130.7" y2="121.9" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M137.0 117.0 L132.3 125.8 L127.3 119.4 z" style="fill:var(--line)"/><line x1="215.0" y1="117.0" x2="259.3" y2="160.4" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M265.0 166.0 L255.6 162.5 L261.3 156.7 z" style="fill:var(--line)"/><line x1="197.0" y1="216.0" x2="258.6" y2="170.7" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M265.0 166.0 L260.1 174.7 L255.2 168.1 z" style="fill:var(--line)"/><line x1="347.0" y1="166.0" x2="387.0" y2="166.0" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M395.0 166.0 L385.9 170.1 L385.9 161.9 z" style="fill:var(--line)"/><text x="116.0" y="72.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×3</text><text x="116.0" y="168.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×2</text><text x="243.0" y="128.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×1</text><text x="236.0" y="208.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×1</text><text x="371.0" y="156.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×14</text><rect x="26.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="46.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">a</tspan></text><text x="46.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="26.0" y="156.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="46.0" y="177.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">b</tspan></text><text x="46.0" y="149.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">3</text><rect x="138.0" y="101.0" width="76.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="176.0" y="122.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">u</tspan><tspan> = </tspan><tspan font-style="italic">ab</tspan></text><text x="176.0" y="94.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">6</text><rect x="156.0" y="200.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="176.0" y="221.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">c</tspan></text><text x="176.0" y="193.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><rect x="266.0" y="150.0" width="80.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="306.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">v</tspan><tspan> = </tspan><tspan font-style="italic">u</tspan><tspan> + </tspan><tspan font-style="italic">c</tspan></text><text x="306.0" y="143.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">7</text><rect x="396.0" y="150.0" width="72.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="432.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">y</tspan><tspan> = </tspan><tspan font-style="italic">v</tspan><tspan dy="-6" font-size="11.5">2</tspan></text><text x="432.0" y="143.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">49</text>
</svg>
<figcaption>图 2　前向：从左往右算出每个节点的值（蓝色，在框的上方）。每条线上的绿色数字是局部导数，也就是这一步的放大倍数。</figcaption>
</figure>

注意绿色的数字是用蓝色的数字算出来的：从 $a$ 出发的线上写的是 $b$ 的值 3，最后一条线上的 14 是 $v$ 的值 7 乘 2。所以要先做完前向，才知道这些局部导数是多少。

## 第四步：从 y 出发，倒着走一遍

现在要 $y$ 对每个节点的梯度。按链式法则，从 $y$ 退到谁，就把沿途的绿色数字乘起来。我们一站一站地退，手里始终拿着「$y$ 对当前这个节点的梯度」。

**出发。** $y$ 动多少，$y$ 自己就动多少，所以手里一开始是 1：

$$
\frac{\partial y}{\partial y} = 1
$$

**第一站，退到 $v$。** 手里的 1，乘上这条线的局部导数 14：

$$
\frac{\partial y}{\partial v} = 1 \times 14 = 14
$$

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="反向第一站：从 y 走到 v，梯度 14">
<line x1="67.0" y1="62.0" x2="130.7" y2="112.1" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M137.0 117.0 L127.3 114.6 L132.3 108.2 z" style="fill:var(--line)"/><line x1="67.0" y1="172.0" x2="130.7" y2="121.9" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M137.0 117.0 L132.3 125.8 L127.3 119.4 z" style="fill:var(--line)"/><line x1="215.0" y1="117.0" x2="259.3" y2="160.4" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M265.0 166.0 L255.6 162.5 L261.3 156.7 z" style="fill:var(--line)"/><line x1="197.0" y1="216.0" x2="258.6" y2="170.7" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M265.0 166.0 L260.1 174.7 L255.2 168.1 z" style="fill:var(--line)"/><line x1="395.0" y1="166.0" x2="355.0" y2="166.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M347.0 166.0 L356.1 161.9 L356.1 170.1 z" style="fill:var(--warn)"/><text x="116.0" y="72.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×3</text><text x="116.0" y="168.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×2</text><text x="243.0" y="128.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×1</text><text x="236.0" y="208.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×1</text><text x="371.0" y="156.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×14</text><rect x="26.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="46.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">a</tspan></text><text x="46.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="26.0" y="156.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="46.0" y="177.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">b</tspan></text><text x="46.0" y="149.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">3</text><rect x="138.0" y="101.0" width="76.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="176.0" y="122.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">u</tspan><tspan> = </tspan><tspan font-style="italic">ab</tspan></text><text x="176.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">6</text><rect x="156.0" y="200.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="176.0" y="221.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">c</tspan></text><text x="176.0" y="193.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><rect x="266.0" y="150.0" width="80.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="306.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">v</tspan><tspan> = </tspan><tspan font-style="italic">u</tspan><tspan> + </tspan><tspan font-style="italic">c</tspan></text><text x="306.0" y="143.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">7</text><text x="306.0" y="201.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">v</tspan><tspan> = 14</tspan></text><rect x="396.0" y="150.0" width="72.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="432.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">y</tspan><tspan> = </tspan><tspan font-style="italic">v</tspan><tspan dy="-6" font-size="11.5">2</tspan></text><text x="432.0" y="143.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">49</text><text x="432.0" y="201.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">y</tspan><tspan> = 1</tspan></text>
</svg>
<figcaption>图 3　反向第一站。从 <i>y</i> 出发，手里是 1；沿着橙色箭头退到 <i>v</i>，乘上绿色的 14。橙色数字写在框的下方。</figcaption>
</figure>

**第二站，退到 $u$ 和 $c$。** $v$ 是用这两个数算出来的，两条线各乘各的：

$$
\begin{aligned}
\frac{\partial y}{\partial u} &= 14 \times 1 = 14 \\[4pt]
\frac{\partial y}{\partial c} &= 14 \times 1 = 14
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="反向第二站：从 v 走到 u 和 c，梯度都是 14">
<line x1="67.0" y1="62.0" x2="130.7" y2="112.1" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M137.0 117.0 L127.3 114.6 L132.3 108.2 z" style="fill:var(--line)"/><line x1="67.0" y1="172.0" x2="130.7" y2="121.9" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M137.0 117.0 L132.3 125.8 L127.3 119.4 z" style="fill:var(--line)"/><line x1="265.0" y1="166.0" x2="220.7" y2="122.6" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M215.0 117.0 L224.4 120.5 L218.7 126.3 z" style="fill:var(--warn)"/><line x1="265.0" y1="166.0" x2="203.4" y2="211.3" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M197.0 216.0 L201.9 207.3 L206.8 213.9 z" style="fill:var(--warn)"/><line x1="395.0" y1="166.0" x2="355.0" y2="166.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M347.0 166.0 L356.1 161.9 L356.1 170.1 z" style="fill:var(--warn)"/><text x="116.0" y="72.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×3</text><text x="116.0" y="168.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×2</text><text x="243.0" y="128.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×1</text><text x="236.0" y="208.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×1</text><text x="371.0" y="156.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×14</text><rect x="26.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="46.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">a</tspan></text><text x="46.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="26.0" y="156.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="46.0" y="177.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">b</tspan></text><text x="46.0" y="149.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">3</text><rect x="138.0" y="101.0" width="76.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="176.0" y="122.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">u</tspan><tspan> = </tspan><tspan font-style="italic">ab</tspan></text><text x="176.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">6</text><text x="176.0" y="152.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">u</tspan><tspan> = 14</tspan></text><rect x="156.0" y="200.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="176.0" y="221.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">c</tspan></text><text x="176.0" y="193.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><text x="176.0" y="251.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">c</tspan><tspan> = 14</tspan></text><rect x="266.0" y="150.0" width="80.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="306.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">v</tspan><tspan> = </tspan><tspan font-style="italic">u</tspan><tspan> + </tspan><tspan font-style="italic">c</tspan></text><text x="306.0" y="143.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">7</text><text x="306.0" y="201.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">v</tspan><tspan> = 14</tspan></text><rect x="396.0" y="150.0" width="72.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="432.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">y</tspan><tspan> = </tspan><tspan font-style="italic">v</tspan><tspan dy="-6" font-size="11.5">2</tspan></text><text x="432.0" y="143.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">49</text><text x="432.0" y="201.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">y</tspan><tspan> = 1</tspan></text>
</svg>
<figcaption>图 4　反向第二站。从 <i>v</i> 退到 <i>u</i> 和 <i>c</i>，两条线上都是 ×1，14 原样交过去。</figcaption>
</figure>

$c$ 的梯度 14，和上一个「停一下」的答案一样。

**第三站，退到 $a$ 和 $b$。** 手里是 $u$ 的梯度 14：

$$
\begin{aligned}
\frac{\partial y}{\partial a} &= 14 \times 3 = 42 \\[4pt]
\frac{\partial y}{\partial b} &= 14 \times 2 = 28
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="反向第三站：从 u 走到 a 和 b，梯度 42 和 28">
<line x1="137.0" y1="117.0" x2="73.3" y2="66.9" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M67.0 62.0 L76.7 64.4 L71.7 70.8 z" style="fill:var(--warn)"/><line x1="137.0" y1="117.0" x2="73.3" y2="167.1" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M67.0 172.0 L71.7 163.2 L76.7 169.6 z" style="fill:var(--warn)"/><line x1="265.0" y1="166.0" x2="220.7" y2="122.6" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M215.0 117.0 L224.4 120.5 L218.7 126.3 z" style="fill:var(--warn)"/><line x1="265.0" y1="166.0" x2="203.4" y2="211.3" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M197.0 216.0 L201.9 207.3 L206.8 213.9 z" style="fill:var(--warn)"/><line x1="395.0" y1="166.0" x2="355.0" y2="166.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M347.0 166.0 L356.1 161.9 L356.1 170.1 z" style="fill:var(--warn)"/><text x="116.0" y="72.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×3</text><text x="116.0" y="168.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×2</text><text x="243.0" y="128.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×1</text><text x="236.0" y="208.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×1</text><text x="371.0" y="156.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">×14</text><rect x="26.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="46.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">a</tspan></text><text x="46.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><text x="46.0" y="97.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">a</tspan><tspan> = 42</tspan></text><rect x="26.0" y="156.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="46.0" y="177.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">b</tspan></text><text x="46.0" y="149.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">3</text><text x="46.0" y="207.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">b</tspan><tspan> = 28</tspan></text><rect x="138.0" y="101.0" width="76.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="176.0" y="122.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">u</tspan><tspan> = </tspan><tspan font-style="italic">ab</tspan></text><text x="176.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">6</text><text x="176.0" y="152.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">u</tspan><tspan> = 14</tspan></text><rect x="156.0" y="200.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="176.0" y="221.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">c</tspan></text><text x="176.0" y="193.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><text x="176.0" y="251.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">c</tspan><tspan> = 14</tspan></text><rect x="266.0" y="150.0" width="80.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="306.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">v</tspan><tspan> = </tspan><tspan font-style="italic">u</tspan><tspan> + </tspan><tspan font-style="italic">c</tspan></text><text x="306.0" y="143.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">7</text><text x="306.0" y="201.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">v</tspan><tspan> = 14</tspan></text><rect x="396.0" y="150.0" width="72.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="432.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">y</tspan><tspan> = </tspan><tspan font-style="italic">v</tspan><tspan dy="-6" font-size="11.5">2</tspan></text><text x="432.0" y="143.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">49</text><text x="432.0" y="201.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke"><tspan>∂</tspan><tspan font-style="italic">y</tspan><tspan>/∂</tspan><tspan font-style="italic">y</tspan><tspan> = 1</tspan></text>
</svg>
<figcaption>图 5　反向第三站。从 <i>u</i> 退到 <i>a</i> 乘 3，退到 <i>b</i> 乘 2。左边三个数的梯度到齐了。</figcaption>
</figure>

42 对上了。$b$ 也用笨办法核对一下：把 $b$ 挪到 3.01，$y = (2 \times 3.01 + 1)^2 = 7.02^2 = 49.2804$，变了 0.2804，除以 0.01 是 28.04，接近 28。

每一站做的都是同一件事：

$$
\begin{aligned}
&\text{交给输入的梯度} \\
&\quad = \text{收到的梯度} \times \text{局部导数}
\end{aligned}
$$

从后面收到的那个梯度，叫**上游梯度**。一个节点只需要这两样东西：上游梯度，和自己的局部导数。它不用知道整张图长什么样，所以图再大，办法也不变。

<details class="pause"><summary>停一下：把 <i>c</i> 从 1 改成 −6，<i>a</i> 的梯度是多少？</summary>

先前向：$u = 6$，$v = 6 - 6 = 0$，$y = 0$。最后一条线的局部导数 $2v = 0$。往回退时，每个梯度都乘着这个 0，所以 $a$、$b$、$c$ 的梯度全是 0。

这也说得通：平方最小就是 0，现在正好在谷底，挪一点点几乎不变。实验 00 里可以把 $c$ 拖到 −6 看。

</details>

## 第五步：换成一个小网络，先做前向

现在换成真正的网络：输入 2 个数，中间一层 3 个神经元，输出 1 个数。中间每个神经元做的事和 MLP 那一讲一样，加权求和、加偏置、过 ReLU：

$$
\begin{aligned}
z &= W^{(1)} x + b^{(1)} \\
h &= \operatorname{ReLU}(z) \\
\hat y &= W^{(2)} h + b^{(2)} \\
L &= \tfrac{1}{2}(\hat y - y)^2
\end{aligned}
$$

逐个认一下符号：

- 右上角带括号的 $(1)$、$(2)$ 表示第几层，不是几次方。
- $z$ 是加完偏置、还没过 ReLU 的值，$h$ 是过了 ReLU 之后的值，各有 3 个数。
- $\hat y$（读作 y hat）是网络的输出。从这里起，$y$ 改指**正确答案**，不再是前面那个算式的结果。
- $L$ 是损失：输出和答案的差，平方，再乘 $\frac12$。乘 $\frac12$ 只是为了求导时能和 2 约掉，不影响参数该往哪边调。

参数随手取一组（示意），数据也只有一个样本：

$$
W^{(1)} = \begin{pmatrix} 0.5 & -0.3 \\ -0.2 & 0.4 \\ 0.1 & 0.1 \end{pmatrix}
$$

$$
b^{(1)} = \begin{pmatrix} 0.2 \\ 0 \\ -0.5 \end{pmatrix}
$$

$$
W^{(2)} = \begin{pmatrix} 0.8 & -0.5 & 0.3 \end{pmatrix}
$$

$$
b^{(2)} = 0.1 \qquad x = \begin{pmatrix} 1 \\ 2 \end{pmatrix} \qquad y = 1
$$

数一下参数：$W^{(1)}$ 有 6 个，$b^{(1)}$ 有 3 个，$W^{(2)}$ 有 3 个，$b^{(2)}$ 有 1 个，一共 13 个。这 13 个数的梯度，就是后面要算的东西。

**(1) 算 $z$。** 每个 $z$ 用 $W^{(1)}$ 的一行：两个权重分别乘 $x_1 = 1$、$x_2 = 2$，加起来，再加偏置。

$$
\begin{aligned}
z_1 &= 0.5 \times 1 + (-0.3) \times 2 + 0.2 \\
&= 0.5 - 0.6 + 0.2 = 0.1 \\
z_2 &= (-0.2) \times 1 + 0.4 \times 2 + 0 \\
&= -0.2 + 0.8 + 0 = 0.6 \\
z_3 &= 0.1 \times 1 + 0.1 \times 2 - 0.5 \\
&= 0.1 + 0.2 - 0.5 = -0.2
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="前向第一步：由 x、权重和偏置算出三个 z">
<line x1="49.0" y1="107.0" x2="131.8" y2="65.6" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M139.0 62.0 L132.7 69.7 L129.0 62.4 z" style="fill:var(--accent)"/><line x1="49.0" y1="197.0" x2="134.6" y2="68.7" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M139.0 62.0 L137.3 71.9 L130.5 67.3 z" style="fill:var(--accent)"/><line x1="49.0" y1="107.0" x2="131.8" y2="148.4" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M139.0 152.0 L129.0 151.6 L132.7 144.3 z" style="fill:var(--accent)"/><line x1="49.0" y1="197.0" x2="131.8" y2="155.6" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M139.0 152.0 L132.7 159.7 L129.0 152.4 z" style="fill:var(--accent)"/><line x1="49.0" y1="107.0" x2="134.6" y2="235.3" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M139.0 242.0 L130.5 236.7 L137.3 232.1 z" style="fill:var(--accent)"/><line x1="49.0" y1="197.0" x2="131.8" y2="238.4" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M139.0 242.0 L129.0 241.6 L132.7 234.3 z" style="fill:var(--accent)"/><line x1="181.0" y1="62.0" x2="206.6" y2="62.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 62.0 L205.7 65.3 L205.7 58.7 z" style="fill:var(--line)"/><line x1="181.0" y1="152.0" x2="206.6" y2="152.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 152.0 L205.7 155.3 L205.7 148.7 z" style="fill:var(--line)"/><line x1="181.0" y1="242.0" x2="206.6" y2="242.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 242.0 L205.7 245.3 L205.7 238.7 z" style="fill:var(--line)"/><line x1="255.0" y1="62.0" x2="323.0" y2="147.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M327.0 152.0 L319.9 148.3 L325.0 144.3 z" style="fill:var(--line)"/><line x1="255.0" y1="152.0" x2="320.6" y2="152.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M327.0 152.0 L319.7 155.3 L319.7 148.7 z" style="fill:var(--line)"/><line x1="255.0" y1="242.0" x2="323.0" y2="157.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M327.0 152.0 L325.0 159.7 L319.9 155.7 z" style="fill:var(--line)"/><line x1="369.0" y1="152.0" x2="422.6" y2="152.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M429.0 152.0 L421.7 155.3 L421.7 148.7 z" style="fill:var(--line)"/><rect x="99.7" y="69.1" width="25.4" height="13.5" style="fill:var(--bg)"/><text x="112.4" y="80.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.5</text><rect x="95.5" y="96.1" width="33.8" height="13.5" style="fill:var(--bg)"/><text x="112.4" y="107.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">−0.3</text><rect x="95.5" y="132.1" width="33.8" height="13.5" style="fill:var(--bg)"/><text x="112.4" y="143.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">−0.2</text><rect x="99.7" y="159.1" width="25.4" height="13.5" style="fill:var(--bg)"/><text x="112.4" y="170.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.4</text><rect x="99.7" y="195.1" width="25.4" height="13.5" style="fill:var(--bg)"/><text x="112.4" y="206.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.1</text><rect x="99.7" y="222.1" width="25.4" height="13.5" style="fill:var(--bg)"/><text x="112.4" y="233.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.1</text><rect x="8.0" y="91.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="112.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="28.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><rect x="8.0" y="181.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="28.0" y="174.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="140.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="160.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="160.0" y="39.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><rect x="140.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="160.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="160.0" y="129.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><rect x="140.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="160.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="160.0" y="219.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.2</text><rect x="214.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">1</tspan></text><rect x="214.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">2</tspan></text><rect x="214.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">3</tspan></text><rect x="328.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="348.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">ŷ</tspan></text><rect x="430.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="450.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">L</tspan></text><text x="160.0" y="97.0" font-size="16" text-anchor="middle" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">+0.2</text><text x="160.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">+0</text><text x="160.0" y="277.0" font-size="16" text-anchor="middle" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.5</text>
</svg>
<figcaption>图 6　前向第一步，算 <i>z</i>。每个 <i>z</i> 左边的两个数是权重，上面的乘 <i>x</i><sub>1</sub>，下面的乘 <i>x</i><sub>2</sub>；<i>z</i> 下面的数是偏置。</figcaption>
</figure>

**(2) 过 ReLU。** 正数留下，负数变成 0：$h_1 = 0.1$，$h_2 = 0.6$，$h_3 = 0$。

**(3) 算输出。**

$$
\begin{aligned}
\hat y &= 0.8 \times 0.1 + (-0.5) \times 0.6 \\
&\quad + 0.3 \times 0 + 0.1 \\
&= 0.08 - 0.3 + 0 + 0.1 = -0.12
\end{aligned}
$$

**(4) 算损失。**

$$
\begin{aligned}
L &= \tfrac12 \times (-0.12 - 1)^2 \\
&= \tfrac12 \times 1.2544 = 0.6272
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="前向第二步：过 ReLU 得到 h，再算出 ŷ 和损失 L">
<line x1="49.0" y1="107.0" x2="133.3" y2="64.9" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 62.0 L133.9 68.2 L131.0 62.3 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="135.4" y2="67.3" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 62.0 L137.7 69.9 L132.2 66.3 z" style="fill:var(--line)"/><line x1="49.0" y1="107.0" x2="133.3" y2="149.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 152.0 L131.0 151.7 L133.9 145.8 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="133.3" y2="154.9" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 152.0 L133.9 158.2 L131.0 152.3 z" style="fill:var(--line)"/><line x1="49.0" y1="107.0" x2="135.4" y2="236.7" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 242.0 L132.2 237.7 L137.7 234.1 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="133.3" y2="239.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 242.0 L131.0 241.7 L133.9 235.8 z" style="fill:var(--line)"/><line x1="181.0" y1="62.0" x2="205.0" y2="62.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M213.0 62.0 L203.9 66.1 L203.9 57.9 z" style="fill:var(--accent)"/><line x1="181.0" y1="152.0" x2="205.0" y2="152.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M213.0 152.0 L203.9 156.1 L203.9 147.9 z" style="fill:var(--accent)"/><line x1="181.0" y1="242.0" x2="205.0" y2="242.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M213.0 242.0 L203.9 246.1 L203.9 237.9 z" style="fill:var(--accent)"/><line x1="255.0" y1="62.0" x2="322.0" y2="145.8" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M327.0 152.0 L318.1 147.4 L324.5 142.3 z" style="fill:var(--accent)"/><line x1="255.0" y1="152.0" x2="319.0" y2="152.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M327.0 152.0 L317.9 156.1 L317.9 147.9 z" style="fill:var(--accent)"/><line x1="255.0" y1="242.0" x2="322.0" y2="158.2" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M327.0 152.0 L324.5 161.7 L318.1 156.6 z" style="fill:var(--accent)"/><line x1="369.0" y1="152.0" x2="421.0" y2="152.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M429.0 152.0 L419.9 156.1 L419.9 147.9 z" style="fill:var(--accent)"/><text x="299.0" y="99.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">0.8</text><text x="283.0" y="145.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">−0.5</text><text x="300.0" y="214.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">0.3</text><rect x="8.0" y="91.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="112.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="28.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><rect x="8.0" y="181.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="28.0" y="174.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="140.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="160.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><rect x="140.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="160.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><rect x="140.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="160.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.2</text><rect x="214.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="234.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="234.0" y="39.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><rect x="214.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="234.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="234.0" y="129.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><rect x="214.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="234.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="234.0" y="219.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text><rect x="328.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="348.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">ŷ</tspan></text><text x="348.0" y="129.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.12</text><rect x="430.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:2.6;fill:var(--bg)"/><text x="450.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">L</tspan></text><text x="450.0" y="129.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6272</text><text x="348.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--fg);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">+0.1</text>
</svg>
<figcaption>图 7　前向第二步。<i>z</i><sub>3</sub> 是负数，过 ReLU 变成 0；三个 <i>h</i> 按权重合成 <i>ŷ</i>，再算出损失 <i>L</i>。</figcaption>
</figure>

答案是 1，网络给出 −0.12，太低了。接下来从 $L$ 往回退。

## 第六步：从损失退到输出

$L = \frac12(\hat y - y)^2$ 分两段。$\hat y - y$ 是减法，$\hat y$ 动多少，差就动多少，局部导数是 1；平方的局部导数是「2 乘括号里的数」，前面还有一个 $\frac12$：

$$
\begin{aligned}
\frac{\partial L}{\partial \hat y} &= \tfrac12 \times 2(\hat y - y) \times 1 \\
&= \hat y - y \\
&= -0.12 - 1 = -1.12
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="反向第一站：从 L 到 ŷ，梯度 -1.12">
<line x1="49.0" y1="107.0" x2="133.3" y2="64.9" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 62.0 L133.9 68.2 L131.0 62.3 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="135.4" y2="67.3" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 62.0 L137.7 69.9 L132.2 66.3 z" style="fill:var(--line)"/><line x1="49.0" y1="107.0" x2="133.3" y2="149.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 152.0 L131.0 151.7 L133.9 145.8 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="133.3" y2="154.9" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 152.0 L133.9 158.2 L131.0 152.3 z" style="fill:var(--line)"/><line x1="49.0" y1="107.0" x2="135.4" y2="236.7" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 242.0 L132.2 237.7 L137.7 234.1 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="133.3" y2="239.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 242.0 L131.0 241.7 L133.9 235.8 z" style="fill:var(--line)"/><line x1="181.0" y1="62.0" x2="206.6" y2="62.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 62.0 L205.7 65.3 L205.7 58.7 z" style="fill:var(--line)"/><line x1="181.0" y1="152.0" x2="206.6" y2="152.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 152.0 L205.7 155.3 L205.7 148.7 z" style="fill:var(--line)"/><line x1="181.0" y1="242.0" x2="206.6" y2="242.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 242.0 L205.7 245.3 L205.7 238.7 z" style="fill:var(--line)"/><line x1="255.0" y1="62.0" x2="323.0" y2="147.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M327.0 152.0 L319.9 148.3 L325.0 144.3 z" style="fill:var(--line)"/><line x1="255.0" y1="152.0" x2="320.6" y2="152.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M327.0 152.0 L319.7 155.3 L319.7 148.7 z" style="fill:var(--line)"/><line x1="255.0" y1="242.0" x2="323.0" y2="157.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M327.0 152.0 L325.0 159.7 L319.9 155.7 z" style="fill:var(--line)"/><line x1="429.0" y1="152.0" x2="377.0" y2="152.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M369.0 152.0 L378.1 147.9 L378.1 156.1 z" style="fill:var(--warn)"/><text x="398.0" y="144.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">×(−1.12)</text><rect x="8.0" y="91.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="112.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="28.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><rect x="8.0" y="181.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="28.0" y="174.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="140.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="160.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><rect x="140.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="160.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><rect x="140.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="160.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.2</text><rect x="214.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="234.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><rect x="214.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="234.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><rect x="214.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="234.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text><rect x="328.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="348.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">ŷ</tspan></text><text x="348.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.12</text><text x="348.0" y="187.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−1.12</text><rect x="430.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="450.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">L</tspan></text><text x="450.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6272</text><text x="450.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text>
</svg>
<figcaption>图 8　反向第一站。从 <i>L</i> 出发，手里是 1，退到 <i>ŷ</i> 乘 −1.12。</figcaption>
</figure>

负号的意思是：$\hat y$ 变大一点，损失会变小。网络的输出太低，正该调高，方向是对的。

用笨办法核对：$\hat y$ 从 −0.12 挪到 −0.11，$L = \frac12 \times 1.11^2 = 0.61605$，变了 $-0.01115$，除以 0.01 是 $-1.115$，接近 $-1.12$。

## 第七步：输出层的 4 个参数

输出是四项加起来的：

$$
\hat y = w^{(2)}_1 h_1 + w^{(2)}_2 h_2 + w^{(2)}_3 h_3 + b^{(2)}
$$

先看第二个权重 $w^{(2)}_2 = -0.5$。它只出现在 $w^{(2)}_2 h_2$ 这一项里，是一次乘法，局部导数是「另一个数」，也就是 $h_2 = 0.6$。乘上手里的上游梯度 $-1.12$：

$$
\frac{\partial L}{\partial w^{(2)}_2} = -1.12 \times 0.6 = -0.672
$$

另外两个权重一样算，「另一个数」分别是 $h_1 = 0.1$ 和 $h_3 = 0$：

$$
\begin{aligned}
\frac{\partial L}{\partial w^{(2)}_1} &= -1.12 \times 0.1 = -0.112 \\[4pt]
\frac{\partial L}{\partial w^{(2)}_3} &= -1.12 \times 0 = 0
\end{aligned}
$$

偏置是直接加上去的，局部导数是 1：

$$
\frac{\partial L}{\partial b^{(2)}} = -1.12 \times 1 = -1.12
$$

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="输出层三个权重的梯度：左端的 h 乘右端的 -1.12">
<line x1="385.0" y1="136.0" x2="90.7" y2="48.3" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 46.0 L92.9 44.7 L90.6 52.5 z" style="fill:var(--warn)"/><line x1="385.0" y1="136.0" x2="91.0" y2="136.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 136.0 L92.1 131.9 L92.1 140.1 z" style="fill:var(--warn)"/><line x1="385.0" y1="136.0" x2="90.7" y2="223.7" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 226.0 L90.6 219.5 L92.9 227.3 z" style="fill:var(--warn)"/><text x="236.0" y="62.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.1 × (−1.12) = −0.112</text><text x="206.0" y="125.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.6 × (−1.12) = −0.672</text><text x="236.0" y="217.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0 × (−1.12) = 0</text><rect x="38.0" y="30.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="60.0" y="51.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="60.0" y="23.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><rect x="38.0" y="120.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="60.0" y="141.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="60.0" y="113.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><rect x="38.0" y="210.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="60.0" y="231.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="60.0" y="203.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text><rect x="386.0" y="120.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="408.0" y="141.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">ŷ</tspan></text><text x="408.0" y="171.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−1.12</text>
</svg>
<figcaption>图 9　只看输出层。每条线是一个权重，线上的橙色数字是这个权重的梯度 = 左端的蓝色值 × 右端的橙色梯度。</figcaption>
</figure>

记住这个读法，后面还要用：**一个权重的梯度 = 它左端的值 × 它右端的梯度**。第三个权重左端的值是 0，这一次它乘出来的总是 0，挪它，输出不变，所以梯度是 0。

核对一个：$w^{(2)}_2$ 从 −0.5 挪到 −0.49，$\hat y = 0.08 - 0.49 \times 0.6 + 0.1 = -0.114$，$L = \frac12 \times 1.114^2 = 0.620498$，变了 $-0.006702$，除以 0.01 是 $-0.6702$，接近 $-0.672$。

## 第八步：接着往回，退到 h

$h$ 不是参数，为什么也要算它的梯度？因为第一层的参数要先影响 $h$，才能影响 $L$。退到 $h$，才能接着退到第一层。

还是 $w^{(2)}_2 h_2$ 这一项，这回挪的是 $h_2$，「另一个数」变成了权重 −0.5。三个 $h$ 各乘各的权重：

$$
\begin{aligned}
\frac{\partial L}{\partial h_1} &= -1.12 \times 0.8 = -0.896 \\[4pt]
\frac{\partial L}{\partial h_2} &= -1.12 \times (-0.5) = 0.56 \\[4pt]
\frac{\partial L}{\partial h_3} &= -1.12 \times 0.3 = -0.336
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="反向传到 h：每个 h 的梯度是 -1.12 乘上它的权重">
<line x1="49.0" y1="107.0" x2="133.3" y2="64.9" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 62.0 L133.9 68.2 L131.0 62.3 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="135.4" y2="67.3" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 62.0 L137.7 69.9 L132.2 66.3 z" style="fill:var(--line)"/><line x1="49.0" y1="107.0" x2="133.3" y2="149.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 152.0 L131.0 151.7 L133.9 145.8 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="133.3" y2="154.9" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 152.0 L133.9 158.2 L131.0 152.3 z" style="fill:var(--line)"/><line x1="49.0" y1="107.0" x2="135.4" y2="236.7" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 242.0 L132.2 237.7 L137.7 234.1 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="133.3" y2="239.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 242.0 L131.0 241.7 L133.9 235.8 z" style="fill:var(--line)"/><line x1="181.0" y1="62.0" x2="206.6" y2="62.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 62.0 L205.7 65.3 L205.7 58.7 z" style="fill:var(--line)"/><line x1="181.0" y1="152.0" x2="206.6" y2="152.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 152.0 L205.7 155.3 L205.7 148.7 z" style="fill:var(--line)"/><line x1="181.0" y1="242.0" x2="206.6" y2="242.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M213.0 242.0 L205.7 245.3 L205.7 238.7 z" style="fill:var(--line)"/><line x1="327.0" y1="152.0" x2="260.0" y2="68.2" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M255.0 62.0 L263.9 66.6 L257.5 71.7 z" style="fill:var(--warn)"/><line x1="327.0" y1="152.0" x2="263.0" y2="152.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M255.0 152.0 L264.1 147.9 L264.1 156.1 z" style="fill:var(--warn)"/><line x1="327.0" y1="152.0" x2="260.0" y2="235.8" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M255.0 242.0 L257.5 232.3 L263.9 237.4 z" style="fill:var(--warn)"/><line x1="429.0" y1="152.0" x2="375.4" y2="152.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M369.0 152.0 L376.3 148.7 L376.3 155.3 z" style="fill:var(--warn)"/><text x="299.0" y="99.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">×0.8</text><text x="283.0" y="145.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">×(−0.5)</text><text x="300.0" y="214.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">×0.3</text><rect x="8.0" y="91.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="112.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="28.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><rect x="8.0" y="181.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="28.0" y="174.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="140.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="160.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><rect x="140.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="160.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><rect x="140.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="160.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.2</text><rect x="214.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="234.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="234.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><text x="234.0" y="97.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.896</text><rect x="214.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="234.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="234.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><text x="234.0" y="187.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.56</text><rect x="214.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="234.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="234.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text><text x="234.0" y="277.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.336</text><rect x="328.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="348.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">ŷ</tspan></text><text x="348.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.12</text><text x="348.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−1.12</text><rect x="430.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="450.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">L</tspan></text><text x="450.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6272</text><text x="450.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text>
</svg>
<figcaption>图 10　梯度从 <i>ŷ</i> 退到三个 <i>h</i>，各自乘上那条线的权重。</figcaption>
</figure>

$h_3$ 的值是 0，它的梯度却不是 0。−0.336 说的是：假如 $h_3$ 能变大一点，损失会变小。它到底能不能变，要看下一步。

## 第九步：退过 ReLU

ReLU 的局部导数，看 $z$ 在 0 的哪一边：

- $z > 0$ 时，$h = z$。$z$ 动多少，$h$ 就动多少，局部导数是 1。
- $z < 0$ 时，$h = 0$。$z$ 挪一点点还是负数，$h$ 一动不动，局部导数是 0。

（$z$ 正好等于 0 时，往左挪和往右挪的倍数不一样，一般约定取 0，PyTorch 也是这样。）

$z_1 = 0.1$、$z_2 = 0.6$ 是正数，$z_3 = -0.2$ 是负数：

$$
\begin{aligned}
\frac{\partial L}{\partial z_1} &= -0.896 \times 1 = -0.896 \\[4pt]
\frac{\partial L}{\partial z_2} &= 0.56 \times 1 = 0.56 \\[4pt]
\frac{\partial L}{\partial z_3} &= -0.336 \times 0 = 0
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="反向过 ReLU：前两个原样通过，第三个变成 0">
<line x1="49.0" y1="107.0" x2="133.3" y2="64.9" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 62.0 L133.9 68.2 L131.0 62.3 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="135.4" y2="67.3" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 62.0 L137.7 69.9 L132.2 66.3 z" style="fill:var(--line)"/><line x1="49.0" y1="107.0" x2="133.3" y2="149.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 152.0 L131.0 151.7 L133.9 145.8 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="133.3" y2="154.9" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 152.0 L133.9 158.2 L131.0 152.3 z" style="fill:var(--line)"/><line x1="49.0" y1="107.0" x2="135.4" y2="236.7" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 242.0 L132.2 237.7 L137.7 234.1 z" style="fill:var(--line)"/><line x1="49.0" y1="197.0" x2="133.3" y2="239.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M139.0 242.0 L131.0 241.7 L133.9 235.8 z" style="fill:var(--line)"/><line x1="213.0" y1="62.0" x2="189.0" y2="62.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M181.0 62.0 L190.1 57.9 L190.1 66.1 z" style="fill:var(--warn)"/><line x1="213.0" y1="152.0" x2="189.0" y2="152.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M181.0 152.0 L190.1 147.9 L190.1 156.1 z" style="fill:var(--warn)"/><line x1="213.0" y1="242.0" x2="189.0" y2="242.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M181.0 242.0 L190.1 237.9 L190.1 246.1 z" style="fill:var(--warn)"/><line x1="327.0" y1="152.0" x2="259.0" y2="67.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M255.0 62.0 L262.1 65.7 L257.0 69.7 z" style="fill:var(--warn)"/><line x1="327.0" y1="152.0" x2="261.4" y2="152.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M255.0 152.0 L262.3 148.7 L262.3 155.3 z" style="fill:var(--warn)"/><line x1="327.0" y1="152.0" x2="259.0" y2="237.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M255.0 242.0 L257.0 234.3 L262.1 238.3 z" style="fill:var(--warn)"/><line x1="429.0" y1="152.0" x2="375.4" y2="152.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M369.0 152.0 L376.3 148.7 L376.3 155.3 z" style="fill:var(--warn)"/><text x="198.0" y="55.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">×1</text><text x="198.0" y="145.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">×1</text><text x="198.0" y="235.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">×0</text><rect x="8.0" y="91.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="112.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="28.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><rect x="8.0" y="181.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="28.0" y="174.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="140.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="160.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="160.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><text x="160.0" y="97.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.896</text><rect x="140.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="160.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="160.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><text x="160.0" y="187.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.56</text><rect x="140.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="160.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="160.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.2</text><text x="160.0" y="277.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text><rect x="214.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="234.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><text x="234.0" y="97.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.896</text><rect x="214.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="234.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><text x="234.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.56</text><rect x="214.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="234.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text><text x="234.0" y="277.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.336</text><rect x="328.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="348.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">ŷ</tspan></text><text x="348.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.12</text><text x="348.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−1.12</text><rect x="430.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="450.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">L</tspan></text><text x="450.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6272</text><text x="450.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text>
</svg>
<figcaption>图 11　退过 ReLU。前两个 <i>z</i> 是正数，乘 1，原样通过；第三个 <i>z</i> 是负数，乘 0，梯度到这里就断了。</figcaption>
</figure>

第三路断在这里：$z_3$ 从 −0.2 挪到 −0.19，$h_3$ 还是 0，损失纹丝不动。所以在这个样本上，第三个神经元的权重和偏置学不到任何东西。换一个样本，$z_3$ 可能变成正数，它就又能学了；要是对所有训练数据 $z_3$ 都是负的，它就再也不会被更新，这种情况叫「死掉的 ReLU」。

别的激活函数没有这么硬的截断，但也会把梯度变小。比如 tanh，它把任何数压到 −1 和 1 之间，中间陡、两头很平，平的地方局部导数接近 0，实验 01 就是看它。

## 第十步：第一层的 9 个参数

$z_1 = w^{(1)}_{11} x_1 + w^{(1)}_{12} x_2 + b^{(1)}_1$，和第七步的输出层是同一个结构。权重的下标先写右端、再写左端：$w^{(1)}_{12}$ 接到 $z_1$，来自 $x_2$。

用第七步的读法，左端的值 × 右端的梯度。左端现在是 $x$，右端是 $z$：

$$
\begin{aligned}
\frac{\partial L}{\partial w^{(1)}_{11}} &= 1 \times (-0.896) = -0.896 \\[4pt]
\frac{\partial L}{\partial w^{(1)}_{12}} &= 2 \times (-0.896) = -1.792 \\[4pt]
\frac{\partial L}{\partial w^{(1)}_{21}} &= 1 \times 0.56 = 0.56 \\[4pt]
\frac{\partial L}{\partial w^{(1)}_{22}} &= 2 \times 0.56 = 1.12 \\[4pt]
\frac{\partial L}{\partial w^{(1)}_{31}} &= 1 \times 0 = 0 \\[4pt]
\frac{\partial L}{\partial w^{(1)}_{32}} &= 2 \times 0 = 0
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 286" role="img" aria-label="第一层六个权重的梯度：左端的 x 乘右端的 z 的梯度">
<line x1="385.0" y1="46.0" x2="90.9" y2="81.1" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 82.0 L91.6 76.9 L92.5 85.0 z" style="fill:var(--warn)"/><line x1="385.0" y1="46.0" x2="90.0" y2="208.1" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 212.0 L89.0 204.0 L93.0 211.2 z" style="fill:var(--warn)"/><line x1="385.0" y1="146.0" x2="90.8" y2="83.7" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 82.0 L92.8 79.9 L91.1 87.9 z" style="fill:var(--warn)"/><line x1="385.0" y1="146.0" x2="90.8" y2="210.3" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 212.0 L91.0 206.1 L92.8 214.0 z" style="fill:var(--warn)"/><line x1="385.0" y1="246.0" x2="88.6" y2="85.1" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M83.0 82.0 L91.0 82.6 L87.9 88.4 z" style="fill:var(--line)"/><line x1="385.0" y1="246.0" x2="89.4" y2="212.7" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M83.0 212.0 L90.6 209.6 L89.9 216.1 z" style="fill:var(--line)"/><rect x="285.9" y="48.0" width="52.2" height="14.4" style="fill:var(--bg)"/><text x="312.0" y="60.2" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">−0.896</text><rect x="285.9" y="79.5" width="52.2" height="14.4" style="fill:var(--bg)"/><text x="312.0" y="91.6" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">−1.792</text><rect x="294.5" y="123.9" width="35.0" height="14.4" style="fill:var(--bg)"/><text x="312.0" y="136.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.56</text><rect x="294.5" y="155.3" width="35.0" height="14.4" style="fill:var(--bg)"/><text x="312.0" y="167.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">1.12</text><rect x="304.8" y="199.7" width="14.3" height="14.4" style="fill:var(--bg)"/><text x="312.0" y="211.9" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0</text><rect x="304.8" y="231.1" width="14.3" height="14.4" style="fill:var(--bg)"/><text x="312.0" y="243.3" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0</text><rect x="38.0" y="66.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="60.0" y="87.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="60.0" y="59.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><rect x="38.0" y="196.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="60.0" y="217.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="60.0" y="189.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><rect x="386.0" y="30.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="408.0" y="51.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="408.0" y="81.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.896</text><rect x="386.0" y="130.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="408.0" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="408.0" y="181.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.56</text><rect x="386.0" y="230.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="408.0" y="251.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="408.0" y="281.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text>
</svg>
<figcaption>图 12　只看第一层，读法和图 9 一样：线上的梯度 = 左端的蓝 × 右端的橙。连到 <i>z</i><sub>3</sub> 的两条全是 0。</figcaption>
</figure>

三个偏置的局部导数都是 1，梯度就等于各自 $z$ 的梯度：$-0.896$、$0.56$、$0$。

比较一下前两个权重：它们右端一样，但 $x_2 = 2$ 是 $x_1 = 1$ 的两倍，梯度也就是两倍。右端不变时，**输入大几倍，权重的梯度就大几倍**。下一讲 LayerNorm 要处理的麻烦，就是从这里来的。

<details class="pause"><summary>停一下：把第三个偏置从 −0.5 改成 0，第三个神经元的两个权重，梯度变成多少？</summary>

要从前向重新算。$z_3 = 0.1 + 0.2 + 0 = 0.3$，是正数，$h_3 = 0.3$。

输出多了 $0.3 \times 0.3 = 0.09$：$\hat y = -0.12 + 0.09 = -0.03$，所以 $\frac{\partial L}{\partial \hat y} = -0.03 - 1 = -1.03$。

退到 $h_3$：$-1.03 \times 0.3 = -0.309$。过 ReLU，乘 1，还是 $-0.309$。

两个权重：$1 \times (-0.309) = -0.309$，$2 \times (-0.309) = -0.618$。这个神经元又能学了。在实验 02 里把 $b^{(1)}_3$ 改成 0，可以看到同样的数。

</details>

## 第十一步：分叉的地方，梯度要相加

13 个参数的梯度已经齐了。再往前退一步，算 $x$ 的梯度。$x$ 是数据，不用更新，但在更深的网络里，$x$ 这个位置上放的是前一层的输出，梯度要从这里接着往前传，所以得会算。

这一步有个新情况。前面退过的每个节点都只有一个去处：$h_1$ 只进 $\hat y$，$z_1$ 只进 $h_1$。$x_1$ 不一样，它分头进了 $z_1$、$z_2$、$z_3$ 三个地方。

把 $x_1$ 挪 0.01，看三条路上各发生什么。$z$ 动的是 $0.01$ 乘那条线的权重；$z$ 的梯度第九步算过，乘上它，就是让 $L$ 动多少：

| 走哪条路 | $z$ 动多少 | 让 $L$ 动多少 |
| --- | --- | --- |
| 经过 $z_1$ | $0.5 \times 0.01 = 0.005$ | $-0.896 \times 0.005 = -0.00448$ |
| 经过 $z_2$ | $-0.2 \times 0.01 = -0.002$ | $0.56 \times (-0.002) = -0.00112$ |
| 经过 $z_3$ | $0.1 \times 0.01 = 0.001$ | $0 \times 0.001 = 0$ |

$x_1$ 只挪了一次，三条路却**同时**在动，为什么总的变化是三份相加？看它们汇合的地方，也就是 $\hat y$。$\hat y$ 本来就是几项加起来的，前两条路各乘自己的输出层权重 0.8 和 −0.5，第三条路被 ReLU 截住，是 0。所以 $\hat y$ 动了：

$$
\begin{aligned}
&0.8 \times 0.005 + (-0.5) \times (-0.002) + 0 \\
&\quad = 0.004 + 0.001 + 0 = 0.005
\end{aligned}
$$

挪得很小时，$L$ 动的是 $\hat y$ 的 $-1.12$ 倍，也就是 $-1.12 \times 0.005 = -0.0056$。它正好是表里最后一列的和：

$$
-0.00448 - 0.00112 + 0 = -0.0056
$$

除以 0.01，$x_1$ 的梯度是 $-0.56$。反过来看，就是三条路各带回一份梯度，在 $x_1$ 这里相加：

$$
\begin{aligned}
\frac{\partial L}{\partial x_1} &= -0.896 \times 0.5 \\
&\quad + 0.56 \times (-0.2) + 0 \times 0.1 \\
&= -0.448 - 0.112 + 0 = -0.56
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 286" role="img" aria-label="x1 分到三条路，反向时三条路传回来的梯度相加">
<line x1="385.0" y1="46.0" x2="90.6" y2="143.5" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 146.0 L90.4 139.3 L92.9 147.0 z" style="fill:var(--warn)"/><line x1="385.0" y1="146.0" x2="91.0" y2="146.0" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 146.0 L92.1 141.9 L92.1 150.1 z" style="fill:var(--warn)"/><line x1="385.0" y1="246.0" x2="90.6" y2="148.5" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M83.0 146.0 L92.9 145.0 L90.4 152.7 z" style="fill:var(--warn)"/><text x="236.0" y="58.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">−0.896 × 0.5 = −0.448</text><text x="250.0" y="134.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.56 × (−0.2) = −0.112</text><text x="236.0" y="236.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0 × 0.1 = 0</text><rect x="38.0" y="130.0" width="44.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:2.6;fill:var(--bg)"/><text x="60.0" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="60.0" y="123.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><text x="60.0" y="181.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.56</text><rect x="386.0" y="30.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="408.0" y="51.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="408.0" y="81.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.896</text><rect x="386.0" y="130.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="408.0" y="151.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="408.0" y="181.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.56</text><rect x="386.0" y="230.0" width="44.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="408.0" y="251.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="408.0" y="281.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text>
</svg>
<figcaption>图 13　<i>x</i><sub>1</sub> 分头进了三个 <i>z</i>。反向时三条路各带回一份梯度，在 <i>x</i><sub>1</sub> 这里加起来：−0.448 − 0.112 + 0 = −0.56。</figcaption>
</figure>

用笨办法核对：把整个网络用 $x_1 = 1.01$ 重算，$z_1 = 0.105$，$z_2 = 0.598$，$z_3$ 仍是负数，$\hat y = 0.8 \times 0.105 - 0.5 \times 0.598 + 0.1 = -0.115$，$L = 0.6216125$，变了 $-0.0055875$，除以 0.01 是 $-0.55875$，接近 $-0.56$。

$x_2$ 也有三条路：

$$
\begin{aligned}
\frac{\partial L}{\partial x_2} &= -0.896 \times (-0.3) \\
&\quad + 0.56 \times 0.4 + 0 \times 0.1 \\
&= 0.2688 + 0.224 + 0 = 0.4928
\end{aligned}
$$

到这里，反向传播的全部规则就是两条：**一段接一段的，倍数相乘；分头走的，几条路相加。**

<details class="pause"><summary>停一下：残差连接是「输出 = <i>x</i> + <i>F</i>(<i>x</i>)」。设 <i>F</i> 的局部导数是 0.3，上游梯度是 1，<i>x</i> 收到的梯度是多少？没有残差呢？</summary>

$x$ 分头走了两条路。一条直接加到输出上，局部导数是 1；另一条经过 $F$，局部导数是 0.3。两条路相加：$1 + 0.3 = 1.3$。

没有残差，就只剩经过 $F$ 的那条路，收到 0.3。

残差连接那一讲里的 $1 + F'$ 就是这么来的，那个 1 是直达的那条路。没有它，每退一层乘一次 0.3，退 60 层是 $0.3^{60} \approx 4.24 \times 10^{-32}$，前面的层几乎收不到梯度。实验 04 把这两种链拉长了比。

</details>

## 第十二步：核对一遍，再真的走一步

退到头了。把所有的值和梯度放在一张图上：

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="前向和反向都走完：每个节点上方是值，下方是梯度">
<line x1="139.0" y1="62.0" x2="54.7" y2="104.1" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M49.0 107.0 L54.1 100.8 L57.0 106.7 z" style="fill:var(--warn)"/><line x1="139.0" y1="62.0" x2="52.6" y2="191.7" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M49.0 197.0 L50.3 189.1 L55.8 192.7 z" style="fill:var(--warn)"/><line x1="139.0" y1="152.0" x2="54.7" y2="109.9" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M49.0 107.0 L57.0 107.3 L54.1 113.2 z" style="fill:var(--warn)"/><line x1="139.0" y1="152.0" x2="54.7" y2="194.1" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M49.0 197.0 L54.1 190.8 L57.0 196.7 z" style="fill:var(--warn)"/><line x1="139.0" y1="242.0" x2="52.6" y2="112.3" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M49.0 107.0 L55.8 111.3 L50.3 114.9 z" style="fill:var(--warn)"/><line x1="139.0" y1="242.0" x2="54.7" y2="199.9" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M49.0 197.0 L57.0 197.3 L54.1 203.2 z" style="fill:var(--warn)"/><line x1="213.0" y1="62.0" x2="187.4" y2="62.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M181.0 62.0 L188.3 58.7 L188.3 65.3 z" style="fill:var(--warn)"/><line x1="213.0" y1="152.0" x2="187.4" y2="152.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M181.0 152.0 L188.3 148.7 L188.3 155.3 z" style="fill:var(--warn)"/><line x1="213.0" y1="242.0" x2="187.4" y2="242.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M181.0 242.0 L188.3 238.7 L188.3 245.3 z" style="fill:var(--warn)"/><line x1="327.0" y1="152.0" x2="259.0" y2="67.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M255.0 62.0 L262.1 65.7 L257.0 69.7 z" style="fill:var(--warn)"/><line x1="327.0" y1="152.0" x2="261.4" y2="152.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M255.0 152.0 L262.3 148.7 L262.3 155.3 z" style="fill:var(--warn)"/><line x1="327.0" y1="152.0" x2="259.0" y2="237.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M255.0 242.0 L257.0 234.3 L262.1 238.3 z" style="fill:var(--warn)"/><line x1="429.0" y1="152.0" x2="375.4" y2="152.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M369.0 152.0 L376.3 148.7 L376.3 155.3 z" style="fill:var(--warn)"/><rect x="8.0" y="91.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="112.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="28.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text><text x="28.0" y="142.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.56</text><rect x="8.0" y="181.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="28.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="28.0" y="174.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">2</text><text x="28.0" y="232.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.4928</text><rect x="140.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="160.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><text x="160.0" y="97.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.896</text><rect x="140.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="160.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><text x="160.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.56</text><rect x="140.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="160.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">z</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="160.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.2</text><text x="160.0" y="277.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text><rect x="214.0" y="46.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="67.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="234.0" y="39.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.1</text><text x="234.0" y="97.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.896</text><rect x="214.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">2</tspan></text><text x="234.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6</text><text x="234.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.56</text><rect x="214.0" y="226.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="234.0" y="247.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan><tspan dy="4" font-size="11.5">3</tspan></text><text x="234.0" y="219.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0</text><text x="234.0" y="277.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.336</text><rect x="328.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="348.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">ŷ</tspan></text><text x="348.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−0.12</text><text x="348.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">−1.12</text><rect x="430.0" y="136.0" width="40.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:var(--bg)"/><text x="450.0" y="157.5" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">L</tspan></text><text x="450.0" y="129.0" font-size="16" text-anchor="middle" style="fill:var(--accent);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">0.6272</text><text x="450.0" y="187.0" font-size="16" text-anchor="middle" style="fill:var(--warn);stroke:var(--bg);stroke-width:5;stroke-linejoin:round;paint-order:stroke">1</text>
</svg>
<figcaption>图 14　走完一趟。每个节点上方的蓝色是前向的值，下方的橙色是 <i>L</i> 对它的梯度。实验 02 打开时就停在这一步。</figcaption>
</figure>

13 个参数的梯度，全部再用数值微分核对一遍：每次只把一个参数加 0.001，重新做一次前向，用损失的变化除以 0.001。

| 参数 | 现在的值 | 反向传播 | 数值微分 |
| --- | --- | --- | --- |
| $w^{(1)}_{11}$ | $0.5$ | $-0.896$ | $-0.89568$ |
| $w^{(1)}_{12}$ | $-0.3$ | $-1.792$ | $-1.79072$ |
| $w^{(1)}_{21}$ | $-0.2$ | $0.56$ | $0.56012$ |
| $w^{(1)}_{22}$ | $0.4$ | $1.12$ | $1.1205$ |
| $w^{(1)}_{31}$ | $0.1$ | $0$ | $0$ |
| $w^{(1)}_{32}$ | $0.1$ | $0$ | $0$ |
| $b^{(1)}_{1}$ | $0.2$ | $-0.896$ | $-0.89568$ |
| $b^{(1)}_{2}$ | $0$ | $0.56$ | $0.56012$ |
| $b^{(1)}_{3}$ | $-0.5$ | $0$ | $0$ |
| $w^{(2)}_{1}$ | $0.8$ | $-0.112$ | $-0.11199$ |
| $w^{(2)}_{2}$ | $-0.5$ | $-0.672$ | $-0.67182$ |
| $w^{(2)}_{3}$ | $0.3$ | $0$ | $0$ |
| $b^{(2)}$ | $0.1$ | $-1.12$ | $-1.1195$ |

两列对得上，最多差在小数点后第三位，因为 0.001 毕竟不是无穷小，和第二步里多出来的那个 $\Delta$ 是一回事。真正写代码时，也用这个办法检查反向传播有没有写错，叫**梯度检验**。

有了梯度，就能按梯度下降走一步：每个参数减去「学习率 × 自己的梯度」。学习率取 0.1，比如：

$$
\begin{aligned}
w^{(2)}_2 &\leftarrow -0.5 - 0.1 \times (-0.672) \\
&= -0.5 + 0.0672 = -0.4328 \\
b^{(2)} &\leftarrow 0.1 - 0.1 \times (-1.12) \\
&= 0.1 + 0.112 = 0.212
\end{aligned}
$$

第一层前两个神经元的 6 个参数，加上 $w^{(2)}_1$，照样各减一次：

$$
\begin{aligned}
w^{(1)}_{11} &\leftarrow 0.5 + 0.0896 = 0.5896 \\
w^{(1)}_{12} &\leftarrow -0.3 + 0.1792 = -0.1208 \\
b^{(1)}_1 &\leftarrow 0.2 + 0.0896 = 0.2896 \\
w^{(1)}_{21} &\leftarrow -0.2 - 0.056 = -0.256 \\
w^{(1)}_{22} &\leftarrow 0.4 - 0.112 = 0.288 \\
b^{(1)}_2 &\leftarrow 0 - 0.056 = -0.056 \\
w^{(2)}_1 &\leftarrow 0.8 + 0.0112 = 0.8112
\end{aligned}
$$

剩下 4 个的梯度是 0，不动。用新的参数重新前向：

$$
\begin{aligned}
z_1 &= 0.5896 - 0.1208 \times 2 + 0.2896 \\
&= 0.6376 \\
z_2 &= -0.256 + 0.288 \times 2 - 0.056 \\
&= 0.264
\end{aligned}
$$

$z_1$、$z_2$ 是正数，过 ReLU 不变。$z_3$ 的三个参数没有动，它还是 −0.2，过 ReLU 还是 0。于是：

$$
\begin{aligned}
\hat y &= 0.8112 \times 0.6376 \\
&\quad - 0.4328 \times 0.264 + 0.212 \\
&= 0.5172 - 0.1143 + 0.212 \approx 0.615 \\
L &= \tfrac12 \times (0.615 - 1)^2 \approx 0.0741
\end{aligned}
$$

损失从 0.6272 降到 0.0741，输出从 −0.12 升到 0.615，朝着 1 走了一大步。一次前向、一次反向、一次更新，合起来就是训练的一步。

## 第十三步：写成矩阵，权重的梯度是外积

真实网络里，一个权重矩阵就有几百万到几千万个数（Llama-3-8B 的 MLP 里，一个是 4096 × 14336，约 5872 万），不会一个一个写，要写成矩阵。先只看第一层的前两个神经元，一共 4 个权重。

把 $z$ 收到的梯度记作 $\delta$（小写的 delta，和表示「变了多少」的 $\Delta$ 不是一回事）：

$$
\delta = \begin{pmatrix} \delta_1 \\ \delta_2 \end{pmatrix} = \begin{pmatrix} -0.896 \\ 0.56 \end{pmatrix} \qquad x = \begin{pmatrix} 1 \\ 2 \end{pmatrix}
$$

第十步算的是「左端的值 × 右端的梯度」，所以 $w_{ij}$ 的梯度就是 $\delta_i\, x_j$。4 个都写出来，按 $W$ 的样子排好：

$$
\begin{aligned}
\frac{\partial L}{\partial W} &= \begin{pmatrix} \delta_1 x_1 & \delta_1 x_2 \\ \delta_2 x_1 & \delta_2 x_2 \end{pmatrix} \\
&= \begin{pmatrix} -0.896 & -1.792 \\ 0.56 & 1.12 \end{pmatrix}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 192" role="img" aria-label="外积：左边一列是 δ，上边一行是 x，格子里是两者的乘积">
<text x="306.0" y="20.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">x</tspan><tspan>（这一层的输入）</tspan></text><text x="20.0" y="128.0" font-size="16" text-anchor="start" style="fill:var(--warn)"><tspan font-style="italic">δ</tspan><tspan>（右端</tspan></text><text x="20.0" y="150.0" font-size="16" text-anchor="start" style="fill:var(--warn)">的梯度）</text><text x="242.0" y="50.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="370.0" y="50.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><text x="164.0" y="100.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--warn)">−0.896</text><rect x="180.0" y="68.0" width="124.0" height="52.0" rx="6" style="stroke:var(--warn);stroke-width:1.6;fill:var(--bg)"/><text x="242.0" y="100.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--warn)">−0.896</text><rect x="308.0" y="68.0" width="124.0" height="52.0" rx="6" style="stroke:var(--warn);stroke-width:1.6;fill:var(--bg)"/><text x="370.0" y="100.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--warn)">−1.792</text><text x="164.0" y="156.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--warn)">0.56</text><rect x="180.0" y="124.0" width="124.0" height="52.0" rx="6" style="stroke:var(--warn);stroke-width:1.6;fill:var(--bg)"/><text x="242.0" y="156.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.56</text><rect x="308.0" y="124.0" width="124.0" height="52.0" rx="6" style="stroke:var(--warn);stroke-width:1.6;fill:var(--bg)"/><text x="370.0" y="156.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--warn)">1.12</text>
</svg>
<figcaption>图 15　左边竖着放 <i>δ</i>，上边横着放 <i>x</i>，每个格子 = 这一行的 <i>δ</i> × 这一列的 <i>x</i>。填满的 2 × 2 格子就是这四个权重的梯度。</figcaption>
</figure>

竖着的一列 $\delta$，乘横着的一行 $x$，得到一整张表，这种乘法叫**外积**，记作 $\delta x^{\top}$。$\top$ 是转置，这里的作用是把竖着的 $x$ 放平成一行。

$$
\frac{\partial L}{\partial W} = \delta\, x^{\top}
$$

第三个神经元的 $\delta_3 = 0$，加进来就是表的下面多一行 0。$\delta$ 有 3 个数，$x$ 有 2 个数，外积就是 3 行 2 列，和 $W^{(1)}$ 一样大，每个权重正好对应一个梯度。

往前传的那一步也能写成矩阵。第十一步算 $x_1$ 的梯度，用的三个权重是 0.5、−0.2、0.1，正好是 $W^{(1)}$ 的第 1 **列**；算 $x_2$ 用的是第 2 列。前向时，$z$ 是拿 $W$ 的每一行去乘 $x$；反向时，是拿 $W$ 的每一列去乘 $\delta$。把 $W$ 转置，列就变成了行：

$$
\frac{\partial L}{\partial x} = W^{\top} \delta
$$

$$
\begin{aligned}
&\begin{pmatrix} 0.5 & -0.2 & 0.1 \\ -0.3 & 0.4 & 0.1 \end{pmatrix} \begin{pmatrix} -0.896 \\ 0.56 \\ 0 \end{pmatrix} \\
&\quad = \begin{pmatrix} -0.56 \\ 0.4928 \end{pmatrix}
\end{aligned}
$$

所以对任何一层 $z = Wx + b$，拿到上游梯度 $\delta$ 之后，只要做三个式子：

$$
\begin{aligned}
\frac{\partial L}{\partial W} &= \delta\, x^{\top} \\[4pt]
\frac{\partial L}{\partial b} &= \delta \\[4pt]
\frac{\partial L}{\partial x} &= W^{\top}\delta
\end{aligned}
$$

前两个算出自己的参数该怎么调，第三个把梯度交给前一层。前一层拿到它，再做同样的三个式子，一直退到第 1 层。

训练时一次会放进一批样本，同一个 $W$ 被每个样本各用一次。这也是分叉：一个权重分头进了每个样本的损失，所以各个样本算出的 $\delta_i x_j$ 要加起来（损失取平均时，再除以样本数）。把每个样本的 $\delta$ 和 $x$ 各排成一列，拼成两个矩阵，$\delta\, x^{\top}$ 照样能用：矩阵乘法里「对应相乘再相加」，加的正好就是这些样本。$W^{\top}\delta$ 也不用改，算出来的每一列是一个样本的。偏置同样被每个样本各用一次，把各列的 $\delta$ 加起来就行。

## 第十四步：为什么反向只要走一趟

数值微分每求一个梯度，就要把整个网络重算一遍。反向传播一趟就把 13 个全算出来了。省在哪里？看小算式的三个梯度：

$$
\begin{aligned}
\frac{\partial y}{\partial a} &= 14 \times 1 \times 3 \\[4pt]
\frac{\partial y}{\partial b} &= 14 \times 1 \times 2 \\[4pt]
\frac{\partial y}{\partial c} &= 14 \times 1
\end{aligned}
$$

开头的 14 是三个梯度共有的。从 $y$ 出发，14 只算一次，后面都接着用。如果反过来从左边出发，算完 $a$ 的 $3 \times 1 \times 14$，再算 $b$ 时，$1 \times 14$ 这一段又要重走一遍。小网络里也一样，13 个梯度全都带着同一个 −1.12。

原因在于：**参数很多，但最后都汇到同一个数，也就是损失。** 从汇合的地方往回走，公共的路只走一次。

走这一趟要多少运算？只数乘法，数我们的小网络：

- **前向**：每个权重乘一次。第一层 6 次，输出层 3 次，共 9 次。
- **反向**：每个权重乘两次，一次算自己的梯度（$\delta x^{\top}$），一次把梯度往前传（$W^{\top}\delta$）。输出层 $3 + 3$ 次，第一层 $6 + 6$ 次，共 18 次。

反向是前向的 2 倍，两样合起来，相当于 3 次前向。（第一层的 $x$ 是数据，最后那 6 次其实可以省掉；层数一多，这点零头就不算什么了。）网络变大，每个权重仍然是前向一次、反向两次，所以这个比例基本不变。让程序按链式法则自动求导的办法，统称**自动微分**，反向传播是其中一种。它的一篇综述（Baydin 等，2018）给的数和这里一致：输出只有一个数时，用反向传播求全部梯度，运算量通常是算一次原函数的 2 到 3 倍，最多不超过 6 倍。Scaling Laws 那一讲估算训练要多少算力，用的就是「前向 1 份、反向 2 份」。

数值微分呢？实际用的时候，常常往两边各挪一次。第二步里多出来的那个 $\Delta$，两边一正一负正好抵消，结果更准：

$$
\frac{L(w + \Delta) - L(w - \Delta)}{2\Delta}
$$

每个参数要 2 次前向，13 个参数是 26 次。Llama-3-8B 有 8,030,261,248 个参数，就是 $2 \times 8.03 \times 10^{9} \approx 1.61 \times 10^{10}$ 次。

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="数值微分和反向传播需要的前向次数，对数坐标">
<line x1="118.0" y1="14.0" x2="118.0" y2="220.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="118.0" y="242.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan>10</tspan><tspan dy="-6" font-size="11.5">0</tspan></text><line x1="198.5" y1="14.0" x2="198.5" y2="220.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="198.5" y="242.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan>10</tspan><tspan dy="-6" font-size="11.5">3</tspan></text><line x1="279.0" y1="14.0" x2="279.0" y2="220.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="279.0" y="242.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan>10</tspan><tspan dy="-6" font-size="11.5">6</tspan></text><line x1="359.5" y1="14.0" x2="359.5" y2="220.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="359.5" y="242.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan>10</tspan><tspan dy="-6" font-size="11.5">9</tspan></text><line x1="440.0" y1="14.0" x2="440.0" y2="220.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="440.0" y="242.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan>10</tspan><tspan dy="-6" font-size="11.5">12</tspan></text><text x="108.0" y="49.0" font-size="16" text-anchor="end" style="fill:var(--fg)">小网络</text><rect x="118.0" y="22.0" width="38.0" height="20.0" rx="3" style="fill:var(--accent)"/><rect x="160.0" y="25.3" width="42.6" height="14.4" style="fill:var(--bg)"/><text x="163.0" y="37.5" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">26 次</text><rect x="118.0" y="46.0" width="12.8" height="20.0" rx="3" style="fill:var(--warn)"/><rect x="134.8" y="49.3" width="86.3" height="14.4" style="fill:var(--bg)"/><text x="137.8" y="61.5" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">相当于 3 次</text><text x="108.0" y="117.0" font-size="16" text-anchor="end" style="fill:var(--fg)">GPT-2 small</text><rect x="118.0" y="90.0" width="225.3" height="20.0" rx="3" style="fill:var(--accent)"/><text x="335.3" y="105.5" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--bg)"><tspan>2.5 × 10</tspan><tspan dy="-6" font-size="11.5">8</tspan><tspan dy="6"> 次</tspan></text><rect x="118.0" y="114.0" width="12.8" height="20.0" rx="3" style="fill:var(--warn)"/><rect x="134.8" y="117.3" width="86.3" height="14.4" style="fill:var(--bg)"/><text x="137.8" y="129.5" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">相当于 3 次</text><text x="108.0" y="185.0" font-size="16" text-anchor="end" style="fill:var(--fg)">Llama-3-8B</text><rect x="118.0" y="158.0" width="273.9" height="20.0" rx="3" style="fill:var(--accent)"/><text x="383.9" y="173.5" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--bg)"><tspan>1.6 × 10</tspan><tspan dy="-6" font-size="11.5">10</tspan><tspan dy="6"> 次</tspan></text><rect x="118.0" y="182.0" width="12.8" height="20.0" rx="3" style="fill:var(--warn)"/><rect x="134.8" y="185.3" width="86.3" height="14.4" style="fill:var(--bg)"/><text x="137.8" y="197.5" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">相当于 3 次</text>
</svg>
<figcaption>图 16　求一遍全部梯度要多少次前向。横轴每一大格是 1000 倍。蓝色是数值微分（每个参数两次），橙色是反向传播。</figcaption>
</figure>

假设一次前向只要 1 ms（示意，真实的大模型处理一批数据远不止这点时间），这么多次要 $1.61 \times 10^{7}$ s，约 186 天，才够梯度下降走**一步**。反向传播约 3 ms。

自动微分还有另一种走法，叫**前向模式**。它也是精确的，但方向相反：从一个输入出发，一趟得到所有输出对**这一个**输入的导数。参数有多少个，就要走多少趟。反向传播属于**反向模式**：从一个输出出发，一趟得到它对**所有**输入的导数。训练时输出只有损失一个，参数有几十亿个，所以选反向。

<details class="pause"><summary>停一下：如果有 1000 个输出，要每一个输出对所有参数的梯度，反向要走几趟？</summary>

每一趟只能从一个输出出发，所以要 1000 趟。反向传播便宜，前提是终点只有一个数。训练时一批数据里每个 token 都有自己的损失，先取平均，合成一个数再反向，就只要一趟。

</details>

## 第十五步：代价是前向的中间值要留着

回头看，反向的每一站都用到了前向算出来的数：

- 第六步用了 $\hat y$；
- 第七步用了 $h$；
- 第九步要知道 $z$ 是正是负；
- 第十步用了 $x$。

所以前向算完一层，这些中间值不能扔，要一直留到反向退回这一层。推理时没有反向，就不用为它留着。真实模型里，这是每个 token 在每一层的好几个向量，叫**激活值**，是训练比推理更占显存的原因之一。要占多少 GB、怎么省，放在分布式训练那一讲。

## 第十六步：交给程序：autograd

上面的每一步都是机械的，可以交给程序。让每个节点记住三样东西：自己的值、它是由哪些节点算出来的、对每个输入的局部导数。下面是一个只会加法和乘法的完整版本，可以直接运行：

```python
class V:
    def __init__(self, data, inputs=(), local=()):
        self.data = data      # 前向的值
        self.inputs = inputs  # 由谁算出来的
        self.local = local    # 对每个输入的局部导数
        self.grad = 0         # 梯度，先放 0
    def __add__(self, o):     # 加法：局部导数都是 1
        return V(self.data + o.data, (self, o), (1, 1))
    def __mul__(self, o):     # 乘法：局部导数是另一个数
        return V(self.data * o.data, (self, o),
                 (o.data, self.data))

def backward(y):
    order, seen = [], set()
    def visit(n):             # 先排输入，再排自己
        if n in seen: return
        seen.add(n)
        for p in n.inputs: visit(p)
        order.append(n)
    visit(y)
    y.grad = 1                # 从 1 出发
    for n in reversed(order): # 倒着走
        for p, d in zip(n.inputs, n.local):
            p.grad += n.grad * d

a, b, c = V(2), V(3), V(1)
v = a * b + c
y = v * v
backward(y)
print(y.data, a.grad, b.grad, c.grad)  # 49 42 28 14
```

最关键的是 `p.grad += n.grad * d` 这一行：上游梯度乘局部导数，**加**到输入上。这里用 `+=` 而不是 `=`，就是为了分叉。`y = v * v` 正好是个例子：$v$ 用了两次，两条路的局部导数各是 7，加起来 14，就是第二步的 $2v$。

倒着走的顺序也有讲究。`order` 里每个节点都排在它的输入后面，倒过来，就保证一个节点把所有分叉传回来的梯度都收齐了，才轮到它往前交。

PyTorch 的 autograd 做的是同一件事：前向时把每步运算记成一张图，需要的中间值存下来；调用 `loss.backward()`，从损失往回走一遍，把梯度累加进每个参数的 `.grad`。因为是累加，每一步训练之前要先把旧的梯度清零。它和上面这段程序的差别在规模：节点从一个数换成一整个张量，局部导数那一步换成外积和 $W^{\top}\delta$，放到 GPU 上算。Karpathy 的 micrograd 用约 100 行 Python 写了一个完整的版本，和上面一样每个节点只装一个数；实验页里的那个也只有几十行 JavaScript，实验里的梯度都是它算的。

## 实验里讲了什么

0. **一个表达式的计算图**：$y = (ab + c)^2$，一步一步看前向的值和反向的梯度怎么流，点任一节点看它收到什么、乘了什么。
1. **一条链**：$y = \tanh(2x + 1)^2$，拖 $x$ 看三段局部导数和它们的乘积，再和曲线切线的斜率、数值微分对照；tanh 走平的地方，整条链的梯度接近 0。
2. **两层小网络**：打开就是文中手算的那组数，可以一站一站地退，也可以改任何一个参数、换激活函数；13 个梯度逐项和数值微分对照。
3. **为什么反向只需要一次**：拖参数个数，看数值微分、前向模式、反向传播各要多少次前向，可以直接点 GPT-2、Llama-3 的真实参数量。
4. **深链里的连乘**：把链拉到 100 层，普通链每层乘 $g$，残差链每层乘 $1 + g$，看梯度传回第 1 层还剩多少。
5. **分叉处梯度相加**：把 $x_1$ 或 $x_2$ 挪一点点，只让一条路看到，或者三条路都看到，看损失的变化是不是正好相加。

## 和前后两讲的关系

梯度下降那一讲讲了拿到梯度以后怎么更新参数，这一讲讲梯度是怎么算出来的。上一讲残差连接里「每层的导数连乘」，就是链式法则沿着一条链走过去；「$1 + F'$」就是分叉处两条路相加。下一讲讲 LayerNorm：第十步说过，权重的梯度正比于它左端的值，所以各层输入的大小不一样，梯度就跟着不一样，同一个学习率照顾不了所有层，这正是 LayerNorm 要解决的问题。

## 延伸阅读

- David E. Rumelhart, Geoffrey E. Hinton, Ronald J. Williams, *Learning representations by back-propagating errors*, Nature 323 (1986)
- Andrej Karpathy, [micrograd](https://github.com/karpathy/micrograd)，约 100 行的标量 autograd，仓库里带一个训练小网络的例子
- Christopher Olah, [*Calculus on Computational Graphs: Backpropagation*](https://colah.github.io/posts/2015-08-Backprop/) (2015)，用计算图讲为什么从输出往回走更省
- Atilim Günes Baydin et al., *Automatic Differentiation in Machine Learning: a Survey*, JMLR 18 (2018)，前向模式与反向模式的系统比较
- 3Blue1Brown，《深度学习》系列的《Backpropagation, intuitively》和《Backpropagation calculus》
