---
title: "LayerNorm 为什么必需：把每一层的数字拉回同一把尺子"
description: "向量在残差流里越走越长，同一个学习率放到浅层刚好、放到深层就发散。用 (5, −1, 7, 5) 这一个向量从头手算：均值、标准差、归一化、γ 和 β，再看 BatchNorm 为什么不合适、RMSNorm 省了什么、Norm 放在主干上还是分支里差在哪。附八个可交互实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["训练", "LayerNorm", "RMSNorm", "Pre-Norm", "Transformer"]
lab: /labs/layernorm/
series: ai-mastery
order: 35
---

<!-- 本文由 labs-src/layernorm/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

深网络里，向量一层层加下来越来越长，不同 token 的向量长短也不一样。可是训练时所有地方共用一个学习率，向量一长，同一个学习率就从「刚好」变成「发散」。归一化（Norm）在每一层动手之前，先把每个 token 的向量减去自己的均值、除以自己的标准差，拉回同一把尺子：

$$
y = \gamma \cdot \frac{x - \mu}{\sigma} + \beta
$$

$\mu$ 是均值，$\sigma$ 是标准差，$\gamma$ 和 $\beta$ 是两组可以训练的参数。下面用一个只有 4 个数的向量，把每个符号从头算到尾。

## 第一步：一个向量有多长

一个 token 在某一层是一个向量，真实模型里有几千个数。这里只取 4 个：

$$
x = (5,\ -1,\ 7,\ 5)
$$

向量那一讲算过长度：每个数平方，加起来，再开根号。

$$
\begin{aligned}
\lVert x \rVert &= \sqrt{25 + 1 + 49 + 25} \\
&= \sqrt{100} = 10
\end{aligned}
$$

这个 $x$ 和它的长度 10 会一直用到最后。

## 第二步：残差流里，向量越走越长

残差那一讲说过，每一层都往主干上加一个修正量。把主干上的向量记作 $h$，分支算出来的修正量记作 $F(h)$，一层做的事就是：

$$
h \leftarrow h + F(h)
$$

真实的 $F$ 是注意力或者 MLP，真实模型的一层要这样加两次，各一次。为了能手算，这里一层只加一次，$F$ 也换成最简单的分支：把 $h$ 的数两两对调，每一对里换到前面的那个加一个负号。

$$
F(h) = (-h_2,\ h_1,\ -h_4,\ h_3)
$$

从 $h_0 = x$ 出发（下标是第几层），分支的输出是：

$$
F(h_0) = (1,\ 5,\ -5,\ 7)
$$

加回主干，得到第 1 层之后的向量：

$$
\begin{aligned}
h_1 &= (5 + 1,\ -1 + 5,\ 7 - 5,\ 5 + 7) \\
&= (6,\ 4,\ 2,\ 12)
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 258" role="img" aria-label="主干向量、分支输出和两者之和的四个数">
<text x="80.0" y="20.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan></text><line x1="8.0" y1="157.3" x2="152.0" y2="157.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="15.9" y="113.7" width="20.2" height="43.6" rx="3" style="fill:var(--warn)"/><text x="26.0" y="107.7" font-size="16" text-anchor="middle" style="fill:var(--warn)">5</text><rect x="51.9" y="157.3" width="20.2" height="8.7" rx="3" style="fill:var(--warn)"/><text x="62.0" y="182.1" font-size="16" text-anchor="middle" style="fill:var(--warn)">−1</text><rect x="87.9" y="96.3" width="20.2" height="61.0" rx="3" style="fill:var(--warn)"/><text x="98.0" y="90.3" font-size="16" text-anchor="middle" style="fill:var(--warn)">7</text><rect x="123.9" y="113.7" width="20.2" height="43.6" rx="3" style="fill:var(--warn)"/><text x="134.0" y="107.7" font-size="16" text-anchor="middle" style="fill:var(--warn)">5</text><text x="80.0" y="246.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">长度 10</text><text x="240.0" y="20.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">F</tspan>(<tspan font-style="italic">h</tspan>)</text><line x1="168.0" y1="157.3" x2="312.0" y2="157.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="175.9" y="148.6" width="20.2" height="8.7" rx="3" style="fill:var(--muted)"/><text x="186.0" y="142.6" font-size="16" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="211.9" y="113.7" width="20.2" height="43.6" rx="3" style="fill:var(--muted)"/><text x="222.0" y="107.7" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><rect x="247.9" y="157.3" width="20.2" height="43.6" rx="3" style="fill:var(--muted)"/><text x="258.0" y="216.9" font-size="16" text-anchor="middle" style="fill:var(--muted)">−5</text><rect x="283.9" y="96.3" width="20.2" height="61.0" rx="3" style="fill:var(--muted)"/><text x="294.0" y="90.3" font-size="16" text-anchor="middle" style="fill:var(--muted)">7</text><text x="240.0" y="246.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted)">长度 10</text><text x="400.0" y="20.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan> + <tspan font-style="italic">F</tspan>(<tspan font-style="italic">h</tspan>)</text><line x1="328.0" y1="157.3" x2="472.0" y2="157.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="335.9" y="105.0" width="20.2" height="52.3" rx="3" style="fill:var(--warn)"/><text x="346.0" y="99.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">6</text><rect x="371.9" y="122.5" width="20.2" height="34.9" rx="3" style="fill:var(--warn)"/><text x="382.0" y="116.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">4</text><rect x="407.9" y="139.9" width="20.2" height="17.4" rx="3" style="fill:var(--warn)"/><text x="418.0" y="133.9" font-size="16" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="443.9" y="52.7" width="20.2" height="104.6" rx="3" style="fill:var(--warn)"/><text x="454.0" y="46.7" font-size="16" text-anchor="middle" style="fill:var(--warn)">12</text><text x="400.0" y="246.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">长度 14.14</text><text x="160.0" y="130.0" font-size="22" text-anchor="middle" style="fill:var(--fg)">+</text><text x="320.0" y="130.0" font-size="22" text-anchor="middle" style="fill:var(--fg)">=</text>
</svg>
<figcaption>图 1　第 1 层做的事：主干上的向量（橙）加上分支的输出（灰）。两边长度都是 10，加起来是 14.14。</figcaption>
</figure>

分支只是调换位置、改了正负号，所以 $F(h_0)$ 的长度和 $h_0$ 一样，也是 10。两个长度为 10 的向量加起来，长度却不是 20：

$$
\begin{aligned}
\lVert h_1 \rVert &= \sqrt{36 + 16 + 4 + 144} \\
&= \sqrt{200} \approx 14.14
\end{aligned}
$$

原因是它们不在同一个方向上。算一下点积：

$$
\begin{aligned}
h_0 \cdot F(h_0) &= 5 \times 1 + (-1) \times 5 \\
&\quad + 7 \times (-5) + 5 \times 7 \\
&= 5 - 5 - 35 + 35 = 0
\end{aligned}
$$

点积是 0，两个向量互相垂直。相加就是走直角三角形的两条直角边，$h_1$ 是斜边，用勾股定理也得到 $\sqrt{10^2 + 10^2} = 10\sqrt{2} \approx 14.14$。

换成任何一个 $h$ 都是这样：$h \cdot F(h) = -h_1h_2 + h_2h_1 - h_3h_4 + h_4h_3 = 0$（这里的下标是第几个数），而且 $F(h)$ 总是和 $h$ 一样长。所以**每过一层，长度都乘 $\sqrt{2} \approx 1.414$**。接着算三层：

| 层 | $h$ | $\lVert h \rVert$ |
| --- | --- | --- |
| 0 | $(5,\ -1,\ 7,\ 5)$ | 10 |
| 1 | $(6,\ 4,\ 2,\ 12)$ | 14.14 |
| 2 | $(2,\ 10,\ -10,\ 14)$ | 20 |
| 3 | $(-8,\ 12,\ -24,\ 4)$ | 28.28 |
| 4 | $(-20,\ 4,\ -28,\ -20)$ | 40 |

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="不做 Norm 时主干向量一层比一层长，画出来是一条越转越大的螺线">
<line x1="7.8" y1="188.0" x2="429.6" y2="188.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="326.0" y1="196.0" x2="326.0" y2="17.8" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="400.0" y1="188.0" x2="400.0" y2="114.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:5 4;fill:none"/><line x1="400.0" y1="114.0" x2="326.0" y2="40.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:5 4;fill:none"/><line x1="326.0" y1="40.0" x2="178.0" y2="40.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:5 4;fill:none"/><line x1="178.0" y1="40.0" x2="30.0" y2="188.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:5 4;fill:none"/><line x1="326.0" y1="188.0" x2="391.2" y2="188.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M400.0 188.0 L390.0 192.5 L390.0 183.5 z" style="fill:var(--warn)"/><text x="400.0" y="212.0" font-size="16" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">0</tspan><tspan dy="-4">　10</tspan></text><line x1="326.0" y1="188.0" x2="393.8" y2="120.2" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M400.0 114.0 L396.1 124.3 L389.7 117.9 z" style="fill:var(--warn)"/><text x="408.0" y="112.0" font-size="16" text-anchor="start" style="fill:var(--warn)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">1</tspan><tspan dy="-4">　14.1</tspan></text><line x1="326.0" y1="188.0" x2="326.0" y2="48.8" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M326.0 40.0 L330.5 50.0 L321.5 50.0 z" style="fill:var(--warn)"/><text x="336.0" y="36.0" font-size="16" text-anchor="start" style="fill:var(--warn)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">2</tspan><tspan dy="-4">　20</tspan></text><line x1="326.0" y1="188.0" x2="184.2" y2="46.2" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M178.0 40.0 L188.3 43.9 L181.9 50.3 z" style="fill:var(--warn)"/><text x="172.0" y="30.0" font-size="16" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">3</tspan><tspan dy="-4">　28.3</tspan></text><line x1="326.0" y1="188.0" x2="38.8" y2="188.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M30.0 188.0 L40.0 183.5 L40.0 192.5 z" style="fill:var(--warn)"/><text x="24.0" y="212.0" font-size="16" text-anchor="start" style="fill:var(--warn)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">4</tspan><tspan dy="-4">　40</tspan></text>
</svg>
<figcaption>图 2　箭头是每一层之后主干上的向量，旁边的数是长度；灰色虚线是这一层加上去的 <i>F</i>(<i>h</i>)，每次都和 <i>h</i> 垂直、和 <i>h</i> 一样长。</figcaption>
</figure>

看箭头怎么一边转、一边变长。4 个数的向量本来没法画在纸上，但这个分支对调两次正好得到 $F(F(h)) = -h$，走来走去只用到 $x$ 和 $F(x)$ 这两个互相垂直的方向。图 2 就是这两个方向张成的平面，长度和角度都是精确的。

乘上 $L$ 次就是 $(\sqrt{2})^L$ 倍。32 层之后是 $(\sqrt{2})^{32} = 2^{16} = 65{,}536$ 倍。

真实网络没有这么整齐。但训练刚开始、权重还是随机数的时候，这个小例子靠的两条大致都在。

第一，分支的输出和主干差不多垂直。随机数、平均与方差那一讲算过，两个互不相关的随机向量（各有 $d$ 个数，平均值是 0，方差是 1），点积一般在 $\sqrt{d}$ 上下。它们的长度也算得出来：方差是 1，就是平方的平均是 1，$d$ 个数的平方加起来约是 $d$，长度约是 $\sqrt{d}$。点积除以两个长度，就是夹角的余弦，约 $\sqrt{d} / (\sqrt{d} \times \sqrt{d}) = 1/\sqrt{d}$。$d = 64$ 时是 $1/8 = 0.125$，夹角和 90° 一般只差 7° 左右；维数越高，差得越少。

第二，分支的输出跟着输入一起变长。矩阵乘法和 ReLU 都是这样：输入长几倍，输出就长几倍。

实验 01 用 64 维的随机矩阵真算了一遍：32 层之后，主干向量变长了 3.7 万倍；换 10 次随机矩阵，最少约 7 千倍，最多约 18 万倍。

残差那一讲用过一招：初始化时把分支的输出缩小到 $1/\sqrt{L}$。那样分支的长度只有主干的 $1/\sqrt{L}$，平方是 $1/L$；两者还是差不多垂直，所以每过一层，长度的平方乘 $1 + 1/L$。32 层之后，长度是原来的 $\sqrt{(1 + 1/32)^{32}} \approx 1.64$ 倍，不会失控。但它只管开局：权重一训练就会变，缩小过的系数不再保证什么。要让长度在训练的每一步都受控，得每一层都重新量一次、重新拉回来。

## 第三步：向量一长，学习率就不合适了

长一点有什么要紧？看训练时一个神经元怎么学。它有一串权重 $w$，拿它和送进来的 $h$ 做点积，得到一个数 $z = w \cdot h$。目标是 $t$，误差记作 $\delta = z - t$，损失取 $\frac{1}{2}\delta^2$。$\delta^2$ 对 $z$ 的导数是 $2\delta$，乘上前面的 $\frac{1}{2}$，$z$ 收到的梯度正好是 $\delta$。反向传播那一讲算过，权重的梯度是 $z$ 收到的梯度乘上输入，也就是 $\delta\,h$。

代入数字。取 $w = (0,\ 0,\ 0,\ 0.2)$，$h = h_0 = (5,\ -1,\ 7,\ 5)$，目标 $t = 3$：

$$
\begin{aligned}
z &= 0.2 \times 5 = 1 \\
\delta &= 1 - 3 = -2 \\
\delta\,h &= (-10,\ 2,\ -14,\ -10)
\end{aligned}
$$

学习率 $\eta$ 取 0.005，走一步：

$$
\begin{aligned}
w &\leftarrow w - 0.005 \times (-10,\ 2,\ -14,\ -10) \\
&= (0.05,\ -0.01,\ 0.07,\ 0.25)
\end{aligned}
$$

拿新的 $w$ 再算一次：

$$
\begin{aligned}
z &= 0.05 \times 5 + (-0.01) \times (-1) \\
&\quad + 0.07 \times 7 + 0.25 \times 5 \\
&= 0.25 + 0.01 + 0.49 + 1.25 = 2
\end{aligned}
$$

误差从 −2 变成 $2 - 3 = -1$，正好减半。为什么是一半？不代数字，再走一遍。新的权重是 $w - \eta\,\delta\,h$，和 $h$ 做点积：

$$
\begin{aligned}
z_{\text{新}} &= (w - \eta\,\delta\,h) \cdot h \\
&= w \cdot h - \eta\,\delta\,(h \cdot h) \\
&= z - \eta\,\delta\,\lVert h \rVert^2
\end{aligned}
$$

最后一行用到了 $h \cdot h$ 就是长度的平方。两边都减去 $t$，左边是新误差，右边的 $z - t$ 是旧误差 $\delta$：

$$
\begin{aligned}
\delta_{\text{新}} &= \delta - \eta\,\delta\,\lVert h \rVert^2 \\
&= \left(1 - \eta\,\lVert h \rVert^2\right)\delta
\end{aligned}
$$

所以每走一步，误差乘上 $1 - \eta\lVert h \rVert^2$。代入 $1 - 0.005 \times 100 = 0.5$，和刚才对上了。这个倍数和 $w$、$t$ 都没有关系，只看学习率和**向量长度的平方**。

现在假设每一层都有这样一个神经元在学，共用学习率 0.005：

| 层 | $\lVert h \rVert^2$ | 误差每步乘 | 结果 |
| --- | --- | --- | --- |
| 0 | 100 | $0.5$ | 每步减半 |
| 1 | 200 | $0$ | 一步到位 |
| 2 | 400 | $-1$ | 只变号，不变小 |
| 3 | 800 | $-3$ | 每步涨到 3 倍 |
| 4 | 1600 | $-7$ | 每步涨到 7 倍 |

倍数要在 −1 和 1 之间，误差才会越来越小。（梯度下降那一讲里，离谷底的距离每步乘 $1 - a\,\eta$，$a$ 是曲率，所以学习率要小于 $2/a$。和这里的 $1 - \eta\lVert h \rVert^2$ 一对照，曲率就是 $\lVert h \rVert^2$：向量越长，碗越陡。）

<figure class="fig">
<svg viewBox="0 0 480 266" role="img" aria-label="同一个学习率下，不同层走一步之后误差乘的倍数">
<rect x="368.0" y="28.0" width="60.0" height="212.0" rx="4" style="fill:var(--line)" opacity="0.75"/><line x1="398.0" y1="28.0" x2="398.0" y2="240.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="398.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">误差变小</text><text x="263.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">误差变大</text><text x="150.0" y="56.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 0 层</text><rect x="398.0" y="40.0" width="15.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="418.0" y="56.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">0.5</text><text x="150.0" y="90.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 1 层</text><rect x="398.0" y="74.0" width="3.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="392.0" y="90.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">0</text><text x="150.0" y="124.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 2 层</text><rect x="368.0" y="108.0" width="30.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="362.0" y="124.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">−1</text><text x="150.0" y="158.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 3 层</text><rect x="308.0" y="142.0" width="90.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="302.0" y="158.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">−3</text><text x="150.0" y="192.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 4 层</text><rect x="188.0" y="176.0" width="210.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="182.0" y="192.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">−7</text><text x="150.0" y="226.0" font-size="15" text-anchor="end" style="fill:var(--fg)">短 10 倍的 token</text><rect x="398.0" y="210.0" width="29.8" height="22.0" rx="3" style="fill:var(--warn)"/><text x="432.8" y="226.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">0.995</text><text x="188.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−7</text><text x="248.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−5</text><text x="308.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−3</text><text x="368.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="428.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text>
</svg>
<figcaption>图 3　学习率都是 0.005，走一步之后误差乘的倍数。灰色区域是 −1 到 1，只有落在里面误差才会变小。</figcaption>
</figure>

图 3 的最后一行是另一种麻烦。同一层里还有别的 token，它们的向量可能短得多。比如一个 token 正好是 $x$ 的 1/10，$(0.5,\ -0.1,\ 0.7,\ 0.5)$，长度是 1，平方也是 1，倍数是 $1 - 0.005 = 0.995$。误差减半，第 0 层的 $x$ 只要 1 步，它要 139 步。

实验 02 里能看到这种长短不一是怎么来的：256 个 token 一开始长度差不多（最长是最短的 1.8 倍），走过 32 层不做 Norm 的网络，最长的是最短的 44 倍，平方之后差将近两千倍。（换 10 次随机矩阵，在 14 到 48 倍之间。）

用 Adam 也躲不开。Adam 让每个权重每步挪动的距离都差不多是 $\eta$，可是 $z = w \cdot h$，权重挪同样一点，$h$ 长 10 倍，$z$ 的变化就大 10 倍。

<details class="pause"><summary>停一下：想让第 4 层的误差也每步减半，学习率该取多少？那时第 0 层会怎样？</summary>

要 $1 - \eta \times 1600 = 0.5$，所以 $\eta \times 1600 = 0.5$，$\eta = 0.5 / 1600 = 0.0003125$，是原来的 1/16。

第 0 层用这个学习率，倍数是 $1 - 0.0003125 \times 100 = 0.96875$，几乎不动了。再往深走 4 层，长度的平方又要乘 16，学习率又得再小 16 倍。没有哪个学习率能同时照顾所有层。

</details>

出路有两条：给每一层、每个 token 单独配一个学习率，或者先把送进每一层的向量变得一样长。归一化走的是第二条。接下来三步，把它算在 $x = (5,\ -1,\ 7,\ 5)$ 上。

## 第四步：均值

均值 $\mu$ 就是平均数（随机数、平均与方差那一讲写成 $\overline{x}$）：四个数加起来，除以 4。

$$
\mu = \frac{5 + (-1) + 7 + 5}{4} = \frac{16}{4} = 4
$$

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="四个数和它们的均值">
<line x1="60.0" y1="181.4" x2="66.0" y2="181.4" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="186.4" font-size="14" text-anchor="end" style="fill:var(--muted)">−5</text><line x1="60.0" y1="121.9" x2="66.0" y2="121.9" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="126.9" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><line x1="60.0" y1="62.4" x2="66.0" y2="62.4" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="67.4" font-size="14" text-anchor="end" style="fill:var(--muted)">5</text><line x1="66.0" y1="121.9" x2="366.0" y2="121.9" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="84.8" y="62.4" width="37.5" height="59.5" rx="3" style="fill:var(--warn)"/><text x="103.5" y="56.4" font-size="17" text-anchor="middle" style="fill:var(--warn)">5</text><rect x="159.8" y="121.9" width="37.5" height="11.9" rx="3" style="fill:var(--warn)"/><text x="178.5" y="150.8" font-size="17" text-anchor="middle" style="fill:var(--warn)">−1</text><rect x="234.8" y="38.6" width="37.5" height="83.2" rx="3" style="fill:var(--warn)"/><text x="253.5" y="32.6" font-size="17" text-anchor="middle" style="fill:var(--warn)">7</text><rect x="309.8" y="62.4" width="37.5" height="59.5" rx="3" style="fill:var(--warn)"/><text x="328.5" y="56.4" font-size="17" text-anchor="middle" style="fill:var(--warn)">5</text><line x1="66.0" y1="74.3" x2="372.0" y2="74.3" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="378.0" y="79.3" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">μ</tspan> = 4</text>
</svg>
<figcaption>图 4　四根柱子是 <i>x</i> 的四个数，虚线是均值 <i>μ</i>。</figcaption>
</figure>

## 第五步：减去均值

每个数都减 4：

$$
\begin{aligned}
x - \mu &= (5 - 4,\ -1 - 4,\ 7 - 4,\ 5 - 4) \\
&= (1,\ -5,\ 3,\ 1)
\end{aligned}
$$

这是整体平移。第 3 个数原来比第 1 个大 2，现在还是大 2，数和数之间的差距没变，只是中心挪到了 0。验算：$1 - 5 + 3 + 1 = 0$。

## 第六步：除以标准差

中心对齐了，还要统一「散得多开」。量散开的程度，用随机数、平均与方差那一讲的**方差**，这里记作 $\sigma^2$。均值已经是 0，方差就是平方的平均。四个数的平方是 $1,\ 25,\ 9,\ 1$：

$$
\sigma^2 = \frac{1 + 25 + 9 + 1}{4} = \frac{36}{4} = 9
$$

再开根号，回到原来的单位，就是**标准差** $\sigma$：

$$
\sigma = \sqrt{9} = 3
$$

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="减去均值之后的四个数和正负一个标准差">
<line x1="60.0" y1="181.4" x2="66.0" y2="181.4" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="186.4" font-size="14" text-anchor="end" style="fill:var(--muted)">−5</text><line x1="60.0" y1="121.9" x2="66.0" y2="121.9" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="126.9" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><line x1="60.0" y1="62.4" x2="66.0" y2="62.4" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="67.4" font-size="14" text-anchor="end" style="fill:var(--muted)">5</text><line x1="66.0" y1="121.9" x2="366.0" y2="121.9" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="84.8" y="110.0" width="37.5" height="11.9" rx="3" style="fill:var(--warn)"/><text x="103.5" y="104.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">1</text><rect x="159.8" y="121.9" width="37.5" height="59.5" rx="3" style="fill:var(--warn)"/><text x="178.5" y="198.4" font-size="17" text-anchor="middle" style="fill:var(--warn)">−5</text><rect x="234.8" y="86.2" width="37.5" height="35.7" rx="3" style="fill:var(--warn)"/><text x="253.5" y="80.2" font-size="17" text-anchor="middle" style="fill:var(--warn)">3</text><rect x="309.8" y="110.0" width="37.5" height="11.9" rx="3" style="fill:var(--warn)"/><text x="328.5" y="104.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">1</text><line x1="66.0" y1="86.2" x2="372.0" y2="86.2" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="378.0" y="91.2" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">σ</tspan> = 3</text><line x1="66.0" y1="157.6" x2="372.0" y2="157.6" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="378.0" y="162.6" font-size="16" text-anchor="start" style="fill:var(--fg)">−<tspan font-style="italic">σ</tspan> = −3</text>
</svg>
<figcaption>图 5　每根柱子都往下挪了 4，中心到了 0。两条虚线是 ±<i>σ</i>：这四个数一般离 0 有 3 那么远。</figcaption>
</figure>

最后每个数除以 3，结果记作 $\hat{x}$：

$$
\begin{aligned}
\hat{x} &= \left(\tfrac{1}{3},\ -\tfrac{5}{3},\ \tfrac{3}{3},\ \tfrac{1}{3}\right) \\
&\approx (0.333,\ -1.667,\ 1,\ 0.333)
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="除以标准差之后的四个数">
<line x1="60.0" y1="181.4" x2="66.0" y2="181.4" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="186.4" font-size="14" text-anchor="end" style="fill:var(--muted)">−5</text><line x1="60.0" y1="121.9" x2="66.0" y2="121.9" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="126.9" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><line x1="60.0" y1="62.4" x2="66.0" y2="62.4" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="54.0" y="67.4" font-size="14" text-anchor="end" style="fill:var(--muted)">5</text><line x1="66.0" y1="121.9" x2="366.0" y2="121.9" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="84.8" y="117.9" width="37.5" height="4.0" rx="3" style="fill:var(--accent)"/><text x="103.5" y="104.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">0.333</text><rect x="159.8" y="121.9" width="37.5" height="19.8" rx="3" style="fill:var(--accent)"/><text x="178.5" y="158.7" font-size="17" text-anchor="middle" style="fill:var(--accent)">−1.667</text><rect x="234.8" y="110.0" width="37.5" height="11.9" rx="3" style="fill:var(--accent)"/><text x="253.5" y="104.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="309.8" y="117.9" width="37.5" height="4.0" rx="3" style="fill:var(--accent)"/><text x="328.5" y="104.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">0.333</text><line x1="66.0" y1="110.0" x2="372.0" y2="110.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="378.0" y="115.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1</text><line x1="66.0" y1="133.8" x2="372.0" y2="133.8" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="378.0" y="138.8" font-size="16" text-anchor="start" style="fill:var(--fg)">−1</text>
</svg>
<figcaption>图 6　每根柱子都缩短到三分之一，两条虚线跟着落到 ±1。变成蓝色，表示已经归一化。</figcaption>
</figure>

现在这四个数的均值是 0，标准差是 1。看它的长度：平方加起来是 $\frac{1 + 25 + 9 + 1}{9} = \frac{36}{9} = 4$，所以 $\lVert \hat{x} \rVert = \sqrt{4} = 2$。

这个 2 不是碰巧。标准差是 1，就是说平方的平均等于 1；有 4 个数，平方的和就一定是 4。推广到 $d$ 个数，平方的和一定是 $d$：

$$
\lVert \hat{x} \rVert = \sqrt{d}
$$

不管原来的向量是什么，归一化之后长度都是 $\sqrt{d}$。Llama-3-8B 的向量有 4096 个数，归一化之后长度都是 $\sqrt{4096} = 64$。

还有一个小细节。如果四个数全都一样，比如 $(3,\ 3,\ 3,\ 3)$，标准差是 0，没法除。所以实际的代码会在开根号之前加一个很小的数 $\varepsilon$（Llama 3 取 $10^{-5}$）：分母是 $\sqrt{\sigma^2 + \varepsilon}$。对我们的例子，$\sqrt{9.00001}$ 和 3 几乎没有区别。

## 第七步：放大、平移，结果都不变

把 $x$ 整个放大 10 倍，变成 $(50,\ -10,\ 70,\ 50)$，重算一遍：

- 均值：$160 / 4 = 40$，也放大了 10 倍。
- 减均值：$(10,\ -50,\ 30,\ 10)$。
- 标准差：$\sqrt{3600 / 4} = \sqrt{900} = 30$，也放大了 10 倍。
- 相除：$(10,\ -50,\ 30,\ 10) / 30 = (0.333,\ -1.667,\ 1,\ 0.333)$，和原来一样。

再把 $x$ 整体加 5，变成 $(10,\ 4,\ 12,\ 10)$：

- 均值：$36 / 4 = 9$，也多了 5。
- 减均值：$(1,\ -5,\ 3,\ 1)$，多出来的 5 在这里抵消了。后面的标准差和相除都和原来一样。

<figure class="fig">
<svg viewBox="0 0 480 314" role="img" aria-label="原来的向量、放大 10 倍、整体加 5，归一化之后完全相同">
<text x="82.0" y="20.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan></text><line x1="10.0" y1="114.6" x2="154.0" y2="114.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="17.9" y="64.2" width="20.2" height="50.4" rx="3" style="fill:var(--warn)"/><text x="28.0" y="58.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">5</text><rect x="53.9" y="114.6" width="20.2" height="10.1" rx="3" style="fill:var(--warn)"/><text x="64.0" y="139.7" font-size="15" text-anchor="middle" style="fill:var(--warn)">−1</text><rect x="89.9" y="44.0" width="20.2" height="70.6" rx="3" style="fill:var(--warn)"/><text x="100.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">7</text><rect x="125.9" y="64.2" width="20.2" height="50.4" rx="3" style="fill:var(--warn)"/><text x="136.0" y="58.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">5</text><text x="82.0" y="166.0" font-size="15" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">μ</tspan> = 4，<tspan font-style="italic">σ</tspan> = 3</text><line x1="82.0" y1="174.0" x2="82.0" y2="187.2" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M82.0 196.0 L77.5 186.0 L86.5 186.0 z" style="fill:var(--muted)"/><line x1="10.0" y1="243.4" x2="154.0" y2="243.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="17.9" y="234.1" width="20.2" height="9.3" rx="3" style="fill:var(--accent)"/><text x="28.0" y="228.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.33</text><rect x="53.9" y="243.4" width="20.2" height="46.7" rx="3" style="fill:var(--accent)"/><text x="64.0" y="304.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">−1.67</text><rect x="89.9" y="215.4" width="20.2" height="28.0" rx="3" style="fill:var(--accent)"/><text x="100.0" y="209.4" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="125.9" y="234.1" width="20.2" height="9.3" rx="3" style="fill:var(--accent)"/><text x="136.0" y="228.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.33</text><text x="240.0" y="20.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">10 <tspan font-style="italic">x</tspan></text><line x1="168.0" y1="114.6" x2="312.0" y2="114.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="175.9" y="64.2" width="20.2" height="50.4" rx="3" style="fill:var(--warn)"/><text x="186.0" y="58.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">50</text><rect x="211.9" y="114.6" width="20.2" height="10.1" rx="3" style="fill:var(--warn)"/><text x="222.0" y="139.7" font-size="15" text-anchor="middle" style="fill:var(--warn)">−10</text><rect x="247.9" y="44.0" width="20.2" height="70.6" rx="3" style="fill:var(--warn)"/><text x="258.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">70</text><rect x="283.9" y="64.2" width="20.2" height="50.4" rx="3" style="fill:var(--warn)"/><text x="294.0" y="58.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">50</text><text x="240.0" y="166.0" font-size="15" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">μ</tspan> = 40，<tspan font-style="italic">σ</tspan> = 30</text><line x1="240.0" y1="174.0" x2="240.0" y2="187.2" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M240.0 196.0 L235.5 186.0 L244.5 186.0 z" style="fill:var(--muted)"/><line x1="168.0" y1="243.4" x2="312.0" y2="243.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="175.9" y="234.1" width="20.2" height="9.3" rx="3" style="fill:var(--accent)"/><text x="186.0" y="228.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.33</text><rect x="211.9" y="243.4" width="20.2" height="46.7" rx="3" style="fill:var(--accent)"/><text x="222.0" y="304.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">−1.67</text><rect x="247.9" y="215.4" width="20.2" height="28.0" rx="3" style="fill:var(--accent)"/><text x="258.0" y="209.4" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="283.9" y="234.1" width="20.2" height="9.3" rx="3" style="fill:var(--accent)"/><text x="294.0" y="228.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.33</text><text x="398.0" y="20.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan> + 5</text><line x1="326.0" y1="123.3" x2="470.0" y2="123.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="333.9" y="57.2" width="20.2" height="66.1" rx="3" style="fill:var(--warn)"/><text x="344.0" y="51.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">10</text><rect x="369.9" y="96.9" width="20.2" height="26.4" rx="3" style="fill:var(--warn)"/><text x="380.0" y="90.9" font-size="15" text-anchor="middle" style="fill:var(--warn)">4</text><rect x="405.9" y="44.0" width="20.2" height="79.3" rx="3" style="fill:var(--warn)"/><text x="416.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">12</text><rect x="441.9" y="57.2" width="20.2" height="66.1" rx="3" style="fill:var(--warn)"/><text x="452.0" y="51.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">10</text><text x="398.0" y="166.0" font-size="15" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">μ</tspan> = 9，<tspan font-style="italic">σ</tspan> = 3</text><line x1="398.0" y1="174.0" x2="398.0" y2="187.2" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M398.0 196.0 L393.5 186.0 L402.5 186.0 z" style="fill:var(--muted)"/><line x1="326.0" y1="243.4" x2="470.0" y2="243.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="333.9" y="234.1" width="20.2" height="9.3" rx="3" style="fill:var(--accent)"/><text x="344.0" y="228.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.33</text><rect x="369.9" y="243.4" width="20.2" height="46.7" rx="3" style="fill:var(--accent)"/><text x="380.0" y="304.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">−1.67</text><rect x="405.9" y="215.4" width="20.2" height="28.0" rx="3" style="fill:var(--accent)"/><text x="416.0" y="209.4" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="441.9" y="234.1" width="20.2" height="9.3" rx="3" style="fill:var(--accent)"/><text x="452.0" y="228.1" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.33</text>
</svg>
<figcaption>图 7　上排是三个不同的输入（纵轴各自缩放），下排是归一化的结果，三个一模一样。</figcaption>
</figure>

合起来写：把 $x$ 换成 $c\,x + b$（$c$ 是正数，$b$ 是每个数都加的同一个数），均值变成 $c\,\mu + b$，标准差变成 $c\,\sigma$，于是

$$
\begin{aligned}
\frac{(c\,x + b) - (c\,\mu + b)}{c\,\sigma} &= \frac{c\,(x - \mu)}{c\,\sigma} \\[6pt]
&= \frac{x - \mu}{\sigma}
\end{aligned}
$$

$b$ 相减抵消，$c$ 上下约掉。归一化扔掉的是「整体多大」和「整体偏多少」这两个信息，留下的是各个数之间的相对关系。

<details class="pause"><summary>停一下：把 <i>x</i> 整个乘 −1，归一化的结果会变吗？</summary>

$-x = (-5,\ 1,\ -7,\ -5)$，均值是 $-4$，减均值得到 $(-1,\ 5,\ -3,\ -1)$。平方之后负号消失，标准差还是 3。相除得到 $(-0.333,\ 1.667,\ -1,\ -0.333)$。

大小没变，正负号全部反过来了。归一化去掉的是长短，不是方向，方向反了，结果也跟着反。

</details>

回到第三步的麻烦。先归一化，再送进神经元，送进去的向量长度的平方永远是 4，误差每步乘的倍数就是 $1 - 4\eta$，和第几层、哪个 token 都没有关系。取 $\eta = 0.125$，倍数是 $1 - 4 \times 0.125 = 0.5$，所有行一起每步减半：

<figure class="fig">
<svg viewBox="0 0 480 266" role="img" aria-label="先过归一化之后，每一层走一步误差乘的倍数都相同">
<rect x="368.0" y="28.0" width="60.0" height="212.0" rx="4" style="fill:var(--line)" opacity="0.75"/><line x1="398.0" y1="28.0" x2="398.0" y2="240.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="398.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">误差变小</text><text x="263.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">误差变大</text><text x="150.0" y="56.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 0 层</text><rect x="398.0" y="40.0" width="15.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="418.0" y="56.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.5</text><text x="150.0" y="90.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 1 层</text><rect x="398.0" y="74.0" width="15.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="418.0" y="90.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.5</text><text x="150.0" y="124.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 2 层</text><rect x="398.0" y="108.0" width="15.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="418.0" y="124.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.5</text><text x="150.0" y="158.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 3 层</text><rect x="398.0" y="142.0" width="15.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="418.0" y="158.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.5</text><text x="150.0" y="192.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 4 层</text><rect x="398.0" y="176.0" width="15.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="418.0" y="192.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.5</text><text x="150.0" y="226.0" font-size="15" text-anchor="end" style="fill:var(--fg)">短 10 倍的 token</text><rect x="398.0" y="210.0" width="15.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="418.0" y="226.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">0.5</text><text x="188.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−7</text><text x="248.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−5</text><text x="308.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−3</text><text x="368.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="428.0" y="258.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text>
</svg>
<figcaption>图 8　还是图 3 那几行，先过归一化，学习率取 0.125：每一行都是 0.5。</figcaption>
</figure>

这就是「同一把尺子」的意思：送进来的向量都一样长，一个学习率就能管所有层、所有 token。

## 第八步：$\gamma$ 和 $\beta$，把大小的决定权交给训练

归一化之后，每个 token 的数都被压成均值 0、标准差 1。但不一定每一维都该是这个大小：有的维度更重要，网络想让它大一点；有的维度后面接着激活函数，网络想把它整体抬高，让神经元更容易亮。

所以每一维再配两个参数：乘 $\gamma_i$，加 $\beta_i$。

$$
y_i = \gamma_i\,\hat{x}_i + \beta_i
$$

举个例子，$\gamma = (3,\ 1,\ 0.5,\ 1)$，$\beta = (0,\ 0,\ 0,\ 1)$：

$$
\begin{aligned}
y_1 &= 3 \times 0.333 \approx 1 \\
y_2 &= 1 \times (-1.667) = -1.667 \\
y_3 &= 0.5 \times 1 = 0.5 \\
y_4 &= 1 \times 0.333 + 1 = 1.333
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="归一化之后每一维各自乘 γ 加 β">
<text x="112.0" y="20.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x̂</tspan></text><text x="370.0" y="20.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">y</tspan></text><line x1="14.0" y1="111.6" x2="210.0" y2="111.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="26.2" y="100.2" width="24.5" height="11.4" rx="3" style="fill:var(--accent)"/><text x="38.5" y="94.2" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.33</text><rect x="75.2" y="111.6" width="24.5" height="56.8" rx="3" style="fill:var(--accent)"/><text x="87.5" y="184.4" font-size="16" text-anchor="middle" style="fill:var(--accent)">−1.67</text><rect x="124.2" y="77.5" width="24.5" height="34.1" rx="3" style="fill:var(--accent)"/><text x="136.5" y="71.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="173.2" y="100.2" width="24.5" height="11.4" rx="3" style="fill:var(--accent)"/><text x="185.5" y="94.2" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.33</text><line x1="272.0" y1="111.6" x2="468.0" y2="111.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="284.2" y="77.5" width="24.5" height="34.1" rx="3" style="fill:var(--accent)"/><text x="296.5" y="71.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="333.2" y="111.6" width="24.5" height="56.8" rx="3" style="fill:var(--accent)"/><text x="345.5" y="184.4" font-size="16" text-anchor="middle" style="fill:var(--accent)">−1.67</text><rect x="382.2" y="94.5" width="24.5" height="17.0" rx="3" style="fill:var(--accent)"/><text x="394.5" y="88.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.5</text><rect x="431.2" y="66.1" width="24.5" height="45.5" rx="3" style="fill:var(--accent)"/><text x="443.5" y="60.1" font-size="16" text-anchor="middle" style="fill:var(--accent)">1.33</text><line x1="222.0" y1="112.0" x2="251.2" y2="112.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M260.0 112.0 L250.0 116.5 L250.0 107.5 z" style="fill:var(--muted)"/><text x="296.5" y="214.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">×3</text><text x="345.5" y="214.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">×1</text><text x="394.5" y="214.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">×0.5</text><text x="443.5" y="214.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">×1</text><text x="443.5" y="234.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">+1</text>
</svg>
<figcaption>图 9　右边每根柱子下面写着这一维的 <i>γ</i> 和 <i>β</i>（<i>β</i> 是 0 的没写）。第 1 个数放大 3 倍，第 3 个缩小一半，第 4 个抬高 1，第 2 个不动。</figcaption>
</figure>

$\gamma$ 和 $\beta$ 是参数，和 $W$ 一样靠梯度下降学。初始值是 $\gamma = 1$、$\beta = 0$，相当于一开始什么都不改。

它们会不会把刚去掉的长短又放回来？不会。所有 token 用的是同一组 $\gamma$、$\beta$，$x$ 和 $10x$ 过完归一化是同一个 $\hat{x}$，再乘再加，结果还是同一个 $y$。它们只能决定「哪一维该大一点」，看不到这个 token 原来有多长。

到这里，LayerNorm 就完整了：

$$
\operatorname{LayerNorm}(x) = \gamma \odot \frac{x - \mu}{\sqrt{\sigma^2 + \varepsilon}} + \beta
$$

$\odot$ 的意思是对应位置相乘，不加起来。

## 第九步：为什么不拿一批 token 一起算

比 LayerNorm 早一年，2015 年出现的是 BatchNorm，在处理图像的卷积网络里很成功。它的公式一模一样，也是减均值、除标准差、乘 $\gamma$ 加 $\beta$，差别只在**拿哪几个数一起算 $\mu$ 和 $\sigma$**。

假设一批里有三个 token，A 就是我们的 $x$：

| token | 第 1 个 | 第 2 个 | 第 3 个 | 第 4 个 |
| --- | --- | --- | --- | --- |
| A | 5 | −1 | 7 | 5 |
| B | 1 | 3 | 3 | 1 |
| C | 0 | 4 | 2 | 6 |

LayerNorm 一行一行算：A 用自己的四个数，$\mu = 4$，$\sigma = 3$，和前面一样。BatchNorm 一列一列算：第 1 列是三个 token 的第 1 个数，$5,\ 1,\ 0$。

$$
\begin{aligned}
\mu &= \frac{5 + 1 + 0}{3} = 2 \\[6pt]
\sigma^2 &= \frac{3^2 + (-1)^2 + (-2)^2}{3} \\[6pt]
&= \frac{9 + 1 + 4}{3} \approx 4.667 \\[6pt]
\sigma &\approx \sqrt{4.667} \approx 2.160
\end{aligned}
$$

A 的第 1 个数变成 $(5 - 2) / 2.160 = 1.389$。

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="LayerNorm 按行、BatchNorm 按列计算均值和标准差">
<text x="122.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">LayerNorm：按行</text><text x="22.0" y="65.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">A</text><rect x="36.0" y="42.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="56.0" y="65.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">5</text><rect x="80.0" y="42.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="100.0" y="65.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="124.0" y="42.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="144.0" y="65.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">7</text><rect x="168.0" y="42.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="188.0" y="65.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">5</text><text x="22.0" y="103.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted)">B</text><rect x="36.0" y="80.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="56.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="80.0" y="80.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="100.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="124.0" y="80.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="144.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="168.0" y="80.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="188.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="22.0" y="141.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted)">C</text><rect x="36.0" y="118.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="56.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="80.0" y="118.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="100.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="124.0" y="118.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="144.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="168.0" y="118.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="188.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">6</text><rect x="33.0" y="39.0" width="178.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="122.0" y="180.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">μ</tspan> = 4，<tspan font-style="italic">σ</tspan> = 3</text><text x="122.0" y="204.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">5 → 0.333</text><text x="370.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">BatchNorm：按列</text><text x="270.0" y="65.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">A</text><rect x="284.0" y="42.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="304.0" y="65.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">5</text><rect x="328.0" y="42.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="348.0" y="65.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="372.0" y="42.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="392.0" y="65.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">7</text><rect x="416.0" y="42.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="436.0" y="65.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">5</text><text x="270.0" y="103.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted)">B</text><rect x="284.0" y="80.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="304.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="328.0" y="80.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="348.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="372.0" y="80.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="392.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="416.0" y="80.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="436.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="270.0" y="141.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted)">C</text><rect x="284.0" y="118.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="304.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="328.0" y="118.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="348.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="372.0" y="118.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="392.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="416.0" y="118.0" width="40.0" height="34.0" rx="4" style="stroke:var(--line);stroke-width:1.3;fill:none"/><text x="436.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">6</text><rect x="281.0" y="39.0" width="46.0" height="116.0" rx="7" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="370.0" y="180.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">μ</tspan> = 2，<tspan font-style="italic">σ</tspan> = 2.16</text><text x="370.0" y="204.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">5 → 1.389</text>
</svg>
<figcaption>图 10　同一张表，两种算法。蓝框是算 A 的第 1 个数时放在一起求 <i>μ</i>、<i>σ</i> 的那几个数：左边全是 A 自己的，右边有 B 和 C 的。</figcaption>
</figure>

现在把 C 换成另一句话里的 token，它的第 1 个数是 9。第 1 列变成 $5,\ 1,\ 9$，均值是 $15 / 3 = 5$，A 的第 1 个数变成 $(5 - 5) / \sigma = 0$。A 自己一个数都没动，输出却从 1.389 变成了 0。LayerNorm 只看 A 自己，还是 0.333。

放到语言模型里，这带来三个麻烦：

- <b>结果取决于和谁拼在一批。</b>同一句话换一批同伴，算出来就不一样。
- <b>句子长短不一。</b>如果每个位置各算一份均值和标准差，第 500 个位置只有少数几句长的句子才有，凑不出可靠的数。
- <b>推理时「一批」靠不住。</b>有时只有一个用户在用，有时和几十个陌生人的请求拼在一起（推理服务那一讲），你的回答不该跟着他们变。所以 BatchNorm 在推理时改用训练时存下来的均值和标准差，于是训练和推理算的不是同一件事。

LayerNorm 只用一个 token 自己的 $d$ 个数，这三个麻烦都没有：batch 多大、句子多长、训练还是推理，算法完全一样。

<details class="pause"><summary>停一下：一批里只有 A 一个 token，BatchNorm 会把 (5, −1, 7, 5) 变成什么？</summary>

每一列只有一个数，均值就是它自己：第 1 列 $5 - 5 = 0$，第 2 列 $-1 - (-1) = 0$，第 3、4 列也一样。结果是 $(0,\ 0,\ 0,\ 0)$，A 的信息全没了。实验 06 可以把 token 一个个去掉看这件事。

</details>

## 第十步：RMSNorm，连均值也不减

2019 年的 RMSNorm 把 LayerNorm 再砍掉一步：不减均值，也不要 $\beta$，直接除以**均方根**（root mean square，RMS）。均方根是平方的平均再开根号：

$$
\begin{aligned}
\operatorname{RMS}(x) &= \sqrt{\frac{25 + 1 + 49 + 25}{4}} \\
&= \sqrt{25} = 5
\end{aligned}
$$

$$
\begin{aligned}
\frac{x}{\operatorname{RMS}(x)} &= \frac{(5,\ -1,\ 7,\ 5)}{5} \\
&= (1,\ -0.2,\ 1.4,\ 1)
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 214" role="img" aria-label="同一个向量经过 LayerNorm 和 RMSNorm">
<text x="80.0" y="20.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan></text><line x1="8.0" y1="115.7" x2="152.0" y2="115.7" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="15.9" y="70.9" width="20.2" height="44.8" rx="3" style="fill:var(--warn)"/><text x="26.0" y="64.9" font-size="15" text-anchor="middle" style="fill:var(--warn)">5</text><rect x="51.9" y="115.7" width="20.2" height="9.0" rx="3" style="fill:var(--warn)"/><text x="62.0" y="139.7" font-size="15" text-anchor="middle" style="fill:var(--warn)">−1</text><rect x="87.9" y="53.0" width="20.2" height="62.8" rx="3" style="fill:var(--warn)"/><text x="98.0" y="47.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">7</text><rect x="123.9" y="70.9" width="20.2" height="44.8" rx="3" style="fill:var(--warn)"/><text x="134.0" y="64.9" font-size="15" text-anchor="middle" style="fill:var(--warn)">5</text><text x="80.0" y="204.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">长度 10</text><text x="240.0" y="20.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">LayerNorm</text><line x1="168.0" y1="101.0" x2="312.0" y2="101.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="175.9" y="89.1" width="20.2" height="11.9" rx="3" style="fill:var(--accent)"/><text x="186.0" y="83.1" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.33</text><rect x="211.9" y="101.0" width="20.2" height="59.4" rx="3" style="fill:var(--accent)"/><text x="222.0" y="175.3" font-size="15" text-anchor="middle" style="fill:var(--accent)">−1.67</text><rect x="247.9" y="65.4" width="20.2" height="35.6" rx="3" style="fill:var(--accent)"/><text x="258.0" y="59.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="283.9" y="89.1" width="20.2" height="11.9" rx="3" style="fill:var(--accent)"/><text x="294.0" y="83.1" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.33</text><text x="240.0" y="204.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">长度 2</text><text x="400.0" y="20.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">RMSNorm</text><line x1="328.0" y1="101.0" x2="472.0" y2="101.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="335.9" y="65.4" width="20.2" height="35.6" rx="3" style="fill:var(--accent)"/><text x="346.0" y="59.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="371.9" y="101.0" width="20.2" height="7.1" rx="3" style="fill:var(--accent)"/><text x="382.0" y="123.1" font-size="15" text-anchor="middle" style="fill:var(--accent)">−0.2</text><rect x="407.9" y="51.1" width="20.2" height="49.9" rx="3" style="fill:var(--accent)"/><text x="418.0" y="45.1" font-size="15" text-anchor="middle" style="fill:var(--accent)">1.4</text><rect x="443.9" y="65.4" width="20.2" height="35.6" rx="3" style="fill:var(--accent)"/><text x="454.0" y="59.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">1</text><text x="400.0" y="204.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">长度 2</text>
</svg>
<figcaption>图 11　同一个 <i>x</i>，两种归一化。RMSNorm 没有减均值，所以柱子还是大多朝上；两种结果的长度都是 2。</figcaption>
</figure>

两种结果不一样，但长度一样：$1 + 0.04 + 1.96 + 1 = 4$，开根号也是 2。第三步要解决的是长度，RMSNorm 做到了。

RMS 和前面的均值、标准差有一个关系。把每个数写成「均值 + 偏离」：$x_i = \mu + (x_i - \mu)$，平方展开：

$$
x_i^2 = \mu^2 + 2\mu\,(x_i - \mu) + (x_i - \mu)^2
$$

四个数取平均。第一项是常数，还是 $\mu^2$；中间一项里 $(x_i - \mu)$ 的平均是 0（第五步验算过），整项没了；最后一项的平均就是方差 $\sigma^2$。于是：

$$
\operatorname{RMS}^2 = \mu^2 + \sigma^2
$$

代入：$4^2 + 3^2 = 16 + 9 = 25 = 5^2$。均值是 0 时，RMS 就等于标准差，两种 Norm 的结果完全相同；均值离 0 越远，差得越多。

少减一个均值，丢了什么？放大 10 倍，RMS 也放大 10 倍，约掉，结果不变，这一条还在。整体加 5 就不行了：$(10,\ 4,\ 12,\ 10)$ 的 RMS 是 $\sqrt{360 / 4} \approx 9.487$，结果变成 $(1.054,\ 0.422,\ 1.265,\ 1.054)$。提出者的看法是：Norm 管用主要靠「放大不变」，「平移不变」可以不要。他们在 Transformer 翻译模型上比较，两者的翻译质量相当，换成 RMSNorm 后每 1000 步训练从 248 s 降到 231 s，省了约 7%；而同一个模型把 Norm 全部拿掉，根本训不起来。

今天常见的开源大模型，Llama、Qwen、Gemma、Mistral、DeepSeek，用的都是 RMSNorm。以 Llama-3-8B 为例，每层有两个，最后还有一个，每个只有 4096 个 $\gamma$：

$$
(2 \times 32 + 1) \times 4096 = 266{,}240
$$

占全部 8,030,261,248 个参数的 $0.0033\%$，几乎免费。

<details class="pause"><summary>停一下：先把 <i>x</i> 减掉均值，变成 (1, −5, 3, 1)，再过 RMSNorm，会得到什么？</summary>

RMS 是 $\sqrt{(1 + 25 + 9 + 1) / 4} = \sqrt{9} = 3$，相除得到 $(0.333,\ -1.667,\ 1,\ 0.333)$，正好是 LayerNorm 的结果。所以 LayerNorm 等于「减均值，再做 RMSNorm」（不算 $\gamma$ 和 $\beta$）。

</details>

## 第十一步：Norm 放在哪里

每一层有主干和分支，Norm 可以放在两个地方。

<b>Post-Norm</b>：先加，再归一化，Norm 在主干上。2017 年的原版 Transformer 和 BERT 这样做。

$$
h \leftarrow \operatorname{Norm}\left(h + F(h)\right)
$$

<b>Pre-Norm</b>：先归一化，再进分支，Norm 在分支里，主干上只有加法。GPT-2 改成了这样，之后的大模型大多沿用。

$$
h \leftarrow h + F\left(\operatorname{Norm}(h)\right)
$$

<figure class="fig">
<svg viewBox="0 0 480 368" role="img" aria-label="Post-Norm 的归一化在主干上，Pre-Norm 的归一化在分支里">
<text x="134.0" y="20.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Post-Norm</text><line x1="100.0" y1="356.0" x2="100.0" y2="44.8" style="stroke:var(--ok);stroke-width:4;fill:none"/><path d="M100.0 36.0 L104.5 46.0 L95.5 46.0 z" style="fill:var(--ok)"/><line x1="100.0" y1="334.0" x2="184.0" y2="334.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><rect x="162.0" y="282.0" width="44" height="28" rx="6" style="fill:var(--paper);stroke:var(--muted);stroke-width:2"/><text x="184.0" y="301.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">F</tspan></text><line x1="184.0" y1="334.0" x2="184.0" y2="310.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="184.0" y1="282.0" x2="184.0" y2="258.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="184.0" y1="258.0" x2="120.8" y2="258.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M112.0 258.0 L122.0 253.5 L122.0 262.5 z" style="fill:var(--muted)"/><circle cx="100" cy="258" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><line x1="95.0" y1="258.0" x2="105.0" y2="258.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="100.0" y1="253.0" x2="100.0" y2="263.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><rect x="71.0" y="210.0" width="58" height="28" rx="6" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="100.0" y="229.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Norm</text><line x1="100.0" y1="192.0" x2="184.0" y2="192.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><rect x="162.0" y="140.0" width="44" height="28" rx="6" style="fill:var(--paper);stroke:var(--muted);stroke-width:2"/><text x="184.0" y="159.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">F</tspan></text><line x1="184.0" y1="192.0" x2="184.0" y2="168.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="184.0" y1="140.0" x2="184.0" y2="116.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="184.0" y1="116.0" x2="120.8" y2="116.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M112.0 116.0 L122.0 111.5 L122.0 120.5 z" style="fill:var(--muted)"/><circle cx="100" cy="116" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><line x1="95.0" y1="116.0" x2="105.0" y2="116.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="100.0" y1="111.0" x2="100.0" y2="121.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><rect x="71.0" y="68.0" width="58" height="28" rx="6" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="100.0" y="87.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Norm</text><text x="354.0" y="20.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Pre-Norm</text><line x1="320.0" y1="356.0" x2="320.0" y2="44.8" style="stroke:var(--accent);stroke-width:4;fill:none"/><path d="M320.0 36.0 L324.5 46.0 L315.5 46.0 z" style="fill:var(--accent)"/><line x1="320.0" y1="334.0" x2="404.0" y2="334.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><rect x="375.0" y="294.0" width="58" height="28" rx="6" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><text x="404.0" y="313.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Norm</text><rect x="382.0" y="250.0" width="44" height="28" rx="6" style="fill:var(--paper);stroke:var(--muted);stroke-width:2"/><text x="404.0" y="269.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">F</tspan></text><line x1="404.0" y1="334.0" x2="404.0" y2="322.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="404.0" y1="294.0" x2="404.0" y2="278.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="404.0" y1="250.0" x2="404.0" y2="234.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="404.0" y1="234.0" x2="340.8" y2="234.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M332.0 234.0 L342.0 229.5 L342.0 238.5 z" style="fill:var(--muted)"/><circle cx="320" cy="234" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><line x1="315.0" y1="234.0" x2="325.0" y2="234.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="320.0" y1="229.0" x2="320.0" y2="239.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="320.0" y1="192.0" x2="404.0" y2="192.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><rect x="375.0" y="152.0" width="58" height="28" rx="6" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><text x="404.0" y="171.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Norm</text><rect x="382.0" y="108.0" width="44" height="28" rx="6" style="fill:var(--paper);stroke:var(--muted);stroke-width:2"/><text x="404.0" y="127.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">F</tspan></text><line x1="404.0" y1="192.0" x2="404.0" y2="180.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="404.0" y1="152.0" x2="404.0" y2="136.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="404.0" y1="108.0" x2="404.0" y2="92.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="404.0" y1="92.0" x2="340.8" y2="92.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M332.0 92.0 L342.0 87.5 L342.0 96.5 z" style="fill:var(--muted)"/><circle cx="320" cy="92" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><line x1="315.0" y1="92.0" x2="325.0" y2="92.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="320.0" y1="87.0" x2="320.0" y2="97.0" style="stroke:var(--fg);stroke-width:2;fill:none"/>
</svg>
<figcaption>图 12　两种接法各画两层，数据从下往上走。粗线是主干，细线是分支。看 Norm 压在粗线上，还是在细线上。</figcaption>
</figure>

两种接法里，送进分支的都是归一化过的向量（Post-Norm 靠的是上一层末尾那个 Norm，只有最开头那一层例外），所以第三步里「有的太长、有的太短」的麻烦，两种都能解决。差别在主干上。还是用第二步那个手算的分支 $F$，Norm 用 RMSNorm（$\gamma = 1$），从第十步的结果 $h_0 = (1,\ -0.2,\ 1.4,\ 1)$ 出发，长度是 2。

**第 1 层**，$h_0$ 的 RMS 已经是 1，再归一化一次也不变，所以两种接法的分支输出相同：$F(h_0) = (0.2,\ 1,\ -1,\ 1.4)$，加起来都是 $(1.2,\ 0.8,\ 0.4,\ 2.4)$，长度 2.83。

- Pre-Norm 到此为止，$h_1 = (1.2,\ 0.8,\ 0.4,\ 2.4)$。
- Post-Norm 还要归一化。平方和是 8，平均是 2，RMS 是 $\sqrt{2} \approx 1.414$。除完得到 $h_1 = (0.849,\ 0.566,\ 0.283,\ 1.697)$，长度回到 2。

**第 2 层**，Pre-Norm 先把 $h_1$ 归一化：除以 1.414，得到 $(0.849,\ 0.566,\ 0.283,\ 1.697)$，正好就是 Post-Norm 的 $h_1$。过分支，两两对调、前面的加负号，得到 $(-0.566,\ 0.849,\ -1.697,\ 0.283)$，长度是 2。再逐个加回没有归一化过的 $h_1$：$1.2 - 0.566 = 0.634$，$0.8 + 0.849 = 1.649$，$0.4 - 1.697 = -1.297$，$2.4 + 0.283 = 2.683$。

$$
h_2 = (0.634,\ 1.649,\ -1.297,\ 2.683)
$$

平方加起来是 12，长度是 $\sqrt{12} \approx 3.46$。

Post-Norm 送进分支的是同一个向量，分支输出也就相同。加上它自己的 $h_1$ 得到 $(0.283,\ 1.414,\ -1.414,\ 1.98)$，平方和又是 8，RMS 又是 1.414，除完是 $(0.2,\ 1,\ -1,\ 1.4)$，长度还是 2。

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="Post-Norm 的向量在圆上转，Pre-Norm 的向量慢慢变长">
<path d="M176 200 A76 76 0 0 0 24 200" style="stroke:var(--line);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><line x1="8.0" y1="200.0" x2="192.0" y2="200.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="100.0" y1="206.0" x2="100.0" y2="104.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="100.0" y1="200.0" x2="167.2" y2="200.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M176.0 200.0 L166.0 204.5 L166.0 195.5 z" style="fill:var(--ok)"/><text x="178.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">0</tspan></text><line x1="100.0" y1="200.0" x2="147.5" y2="152.5" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M153.7 146.3 L149.8 156.5 L143.5 150.2 z" style="fill:var(--ok)"/><text x="159.7" y="142.3" font-size="16" text-anchor="start" style="fill:var(--ok)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">1</tspan></text><line x1="100.0" y1="200.0" x2="100.0" y2="132.8" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M100.0 124.0 L104.5 134.0 L95.5 134.0 z" style="fill:var(--ok)"/><text x="108.0" y="118.0" font-size="16" text-anchor="start" style="fill:var(--ok)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">2</tspan></text><line x1="100.0" y1="200.0" x2="52.5" y2="152.5" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M46.3 146.3 L56.5 150.2 L50.2 156.5 z" style="fill:var(--ok)"/><text x="40.3" y="140.3" font-size="16" text-anchor="end" style="fill:var(--ok)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">3</tspan></text><line x1="100.0" y1="200.0" x2="32.8" y2="200.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M24.0 200.0 L34.0 195.5 L34.0 204.5 z" style="fill:var(--ok)"/><text x="24.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">4</tspan></text><line x1="218.0" y1="200.0" x2="468.0" y2="200.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="368.0" y1="206.0" x2="368.0" y2="72.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="368.0" y1="200.0" x2="435.2" y2="200.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M444.0 200.0 L434.0 204.5 L434.0 195.5 z" style="fill:var(--accent)"/><text x="446.0" y="222.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">0</tspan></text><line x1="368.0" y1="200.0" x2="437.8" y2="130.2" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M444.0 124.0 L440.1 134.3 L433.7 127.9 z" style="fill:var(--accent)"/><text x="451.0" y="124.0" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">1</tspan></text><line x1="368.0" y1="200.0" x2="388.8" y2="78.9" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M390.3 70.3 L393.0 80.9 L384.1 79.4 z" style="fill:var(--accent)"/><text x="396.3" y="63.3" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">2</tspan></text><line x1="368.0" y1="200.0" x2="318.4" y2="65.7" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M315.4 57.4 L323.0 65.3 L314.6 68.4 z" style="fill:var(--accent)"/><text x="311.4" y="48.4" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">3</tspan></text><line x1="368.0" y1="200.0" x2="250.5" y2="89.8" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M244.1 83.7 L254.5 87.3 L248.3 93.9 z" style="fill:var(--accent)"/><text x="240.1" y="75.7" font-size="16" text-anchor="end" style="fill:var(--accent)"><tspan font-style="italic">h</tspan><tspan font-size="11" dy="4">4</tspan></text><line x1="444.0" y1="200.0" x2="444.0" y2="124.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><line x1="444.0" y1="124.0" x2="390.3" y2="70.3" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><line x1="390.3" y1="70.3" x2="315.4" y2="57.4" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><line x1="315.4" y1="57.4" x2="244.1" y2="83.7" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><text x="100.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Post-Norm：长度一直是 2</text><text x="356.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Pre-Norm：2 → 4.47</text>
</svg>
<figcaption>图 13　前 4 层里主干上的向量，画法和图 2 一样，两边用同一把尺子。左边每一层都被拉回圆上；右边每一层加上一段长度为 2 的灰色虚线，慢慢变长。</figcaption>
</figure>

规律出来了。Pre-Norm 每一层加上去的那一段长度总是 2，而且和主干垂直，所以长度的平方每层加 4：4、8、12、16……第 $L$ 层是 $4 + 4L$，长度是 $2\sqrt{1 + L}$。Post-Norm 每层都被除回 2。不做 Norm 则每层乘 $\sqrt{2}$。

## 第十二步：直达通路还剩多少

残差那一讲把每层的导数连乘展开成很多条路，其中一条从头到尾只走主干，叫直达通路。梯度沿着它从最后一层走回第 1 层，一路上只经过加号，每个加号的导数是 1，乘多少次都是 1。

Pre-Norm 的主干上只有加号，这条路原样保留。Post-Norm 的主干上，每个加号后面多了一个 Norm，要除以 1.414，也就是乘 $1 / 1.414 = 0.707$。（RMS 自己也随 $h$ 变，精确的导数还要多减一项；这里只看除法这一步。）

<figure class="fig">
<svg viewBox="0 0 480 390" role="img" aria-label="梯度沿主干往回走，Post-Norm 每层乘 0.707，Pre-Norm 每层乘 1">
<text x="154.0" y="20.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Post-Norm</text><line x1="120.0" y1="356.0" x2="120.0" y2="44.8" style="stroke:var(--ok);stroke-width:4;fill:none"/><path d="M120.0 36.0 L124.5 46.0 L115.5 46.0 z" style="fill:var(--ok)"/><line x1="76.0" y1="36.0" x2="76.0" y2="347.2" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M76.0 356.0 L71.5 346.0 L80.5 346.0 z" style="fill:var(--fg)"/><line x1="120.0" y1="334.0" x2="204.0" y2="334.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><rect x="182.0" y="282.0" width="44" height="28" rx="6" style="fill:var(--paper);stroke:var(--muted);stroke-width:2"/><text x="204.0" y="301.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">F</tspan></text><line x1="204.0" y1="334.0" x2="204.0" y2="310.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="204.0" y1="282.0" x2="204.0" y2="258.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="204.0" y1="258.0" x2="140.8" y2="258.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M132.0 258.0 L142.0 253.5 L142.0 262.5 z" style="fill:var(--muted)"/><circle cx="120" cy="258" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><line x1="115.0" y1="258.0" x2="125.0" y2="258.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="120.0" y1="253.0" x2="120.0" y2="263.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><rect x="91.0" y="210.0" width="58" height="28" rx="6" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="120.0" y="229.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Norm</text><text x="68.0" y="263.0" font-size="15" text-anchor="end" style="fill:var(--fg)">×1</text><text x="68.0" y="230.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">×0.707</text><line x1="120.0" y1="192.0" x2="204.0" y2="192.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><rect x="182.0" y="140.0" width="44" height="28" rx="6" style="fill:var(--paper);stroke:var(--muted);stroke-width:2"/><text x="204.0" y="159.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">F</tspan></text><line x1="204.0" y1="192.0" x2="204.0" y2="168.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="204.0" y1="140.0" x2="204.0" y2="116.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="204.0" y1="116.0" x2="140.8" y2="116.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M132.0 116.0 L142.0 111.5 L142.0 120.5 z" style="fill:var(--muted)"/><circle cx="120" cy="116" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><line x1="115.0" y1="116.0" x2="125.0" y2="116.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="120.0" y1="111.0" x2="120.0" y2="121.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><rect x="91.0" y="68.0" width="58" height="28" rx="6" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="120.0" y="87.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Norm</text><text x="68.0" y="121.0" font-size="15" text-anchor="end" style="fill:var(--fg)">×1</text><text x="68.0" y="88.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">×0.707</text><text x="144.0" y="382.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.707 × 0.707 = 0.5</text><text x="380.0" y="20.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Pre-Norm</text><line x1="346.0" y1="356.0" x2="346.0" y2="44.8" style="stroke:var(--accent);stroke-width:4;fill:none"/><path d="M346.0 36.0 L350.5 46.0 L341.5 46.0 z" style="fill:var(--accent)"/><line x1="302.0" y1="36.0" x2="302.0" y2="347.2" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M302.0 356.0 L297.5 346.0 L306.5 346.0 z" style="fill:var(--fg)"/><line x1="346.0" y1="334.0" x2="430.0" y2="334.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><rect x="401.0" y="294.0" width="58" height="28" rx="6" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><text x="430.0" y="313.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Norm</text><rect x="408.0" y="250.0" width="44" height="28" rx="6" style="fill:var(--paper);stroke:var(--muted);stroke-width:2"/><text x="430.0" y="269.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">F</tspan></text><line x1="430.0" y1="334.0" x2="430.0" y2="322.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="430.0" y1="294.0" x2="430.0" y2="278.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="430.0" y1="250.0" x2="430.0" y2="234.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="430.0" y1="234.0" x2="366.8" y2="234.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M358.0 234.0 L368.0 229.5 L368.0 238.5 z" style="fill:var(--muted)"/><circle cx="346" cy="234" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><line x1="341.0" y1="234.0" x2="351.0" y2="234.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="346.0" y1="229.0" x2="346.0" y2="239.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="294.0" y="239.0" font-size="15" text-anchor="end" style="fill:var(--fg)">×1</text><line x1="346.0" y1="192.0" x2="430.0" y2="192.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><rect x="401.0" y="152.0" width="58" height="28" rx="6" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><text x="430.0" y="171.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Norm</text><rect x="408.0" y="108.0" width="44" height="28" rx="6" style="fill:var(--paper);stroke:var(--muted);stroke-width:2"/><text x="430.0" y="127.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">F</tspan></text><line x1="430.0" y1="192.0" x2="430.0" y2="180.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="430.0" y1="152.0" x2="430.0" y2="136.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="430.0" y1="108.0" x2="430.0" y2="92.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="430.0" y1="92.0" x2="366.8" y2="92.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M358.0 92.0 L368.0 87.5 L368.0 96.5 z" style="fill:var(--muted)"/><circle cx="346" cy="92" r="11" style="fill:var(--paper);stroke:var(--fg);stroke-width:2"/><line x1="341.0" y1="92.0" x2="351.0" y2="92.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="346.0" y1="87.0" x2="346.0" y2="97.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="294.0" y="97.0" font-size="15" text-anchor="end" style="fill:var(--fg)">×1</text><text x="370.0" y="382.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1 × 1 = 1</text>
</svg>
<figcaption>图 14　在图 12 上加上梯度。向下的箭头是沿主干往回走的梯度，旁边是它经过每一处要乘的倍数，最下面是两层乘起来的结果。</figcaption>
</figure>

两层之后直达通路剩 $0.707 \times 0.707 = 0.5$，$L$ 层之后剩 $0.707^L$：

| 层 | 不做 Norm：长度 | Pre-Norm：长度 | Post-Norm：长度 | Post-Norm：直达通路 |
| --- | --- | --- | --- | --- |
| 0 | 2 | 2 | 2 | 1 |
| 1 | 2.83 | 2.83 | 2 | 0.7071 |
| 2 | 4 | 3.46 | 2 | 0.5 |
| 4 | 8 | 4.47 | 2 | 0.25 |
| 8 | 32 | 6 | 2 | 0.0625 |
| 32 | 131,072 | 11.49 | 2 | $1.5 \times 10^{-5}$ |

32 层之后只剩 $1.5 \times 10^{-5}$，等于没有。最后两列说的是同一件事：为了把长度压在 2，每一层都要除掉多出来的 1.414 倍，主干上原有的东西也跟着被除。

直达通路没了，梯度是不是就没了？**不一定**。直达通路只是展开出来的很多条路里的一条，梯度还可以从各层的分支里绕回去。实验 04 用一个 16 维、32 层的网络真算了一遍。Post-Norm 的直达通路只剩 $8.7 \times 10^{-5}$，如果梯度只能走这一条路，第 1 层的梯度大约只有最后一层的万分之一。实际算出来，第 1 层是 1.2，最后一层是 2.1，还剩一半多。换 20 次随机初始值，第 1 层是最后一层的 0.04 到 8.4 倍，都比只走直达通路大得多。（同样的网络不做 Norm，梯度是另一种麻烦：第 1 层高达 $1.1 \times 10^{8}$。）

从分支绕回来并不总是可靠。还是这个小网络，层数加到 64、分支的输出放大到 2 倍，再换 20 次随机初始值：Post-Norm 第 1 层的梯度，中位数只有最后一层的 0.06 倍，最少的一次只有 0.0005 倍；Pre-Norm 第 1 层的梯度每一次都比最后一层大，是它的 2.1 到 23 倍。

实验 05 接着真的训练，任务和残差那一讲一样，是拟合一条弯弯曲曲的曲线。层数取 8 或 16，分支大小取 4 档，一共 8 种组合，学习率都用 0.003。训练 200 步后误差低于 0.1 算能用，误差越训越大算发散，没发散但误差还在 0.1 以上算没训好：

- 不做 Norm：4 种能用、4 种发散。
- Pre-Norm：7 种能用、1 种发散。
- Post-Norm：7 种能用、1 种没训好。

从这组数看，有没有 Norm 差别很大；至于 Norm 放在哪里，在 8 层和 16 层的小网络里看不出 Post-Norm 吃亏。

小网络里只看得到一点苗头，Post-Norm 的麻烦要到真实的 Transformer 上才明显。两篇论文做过对比：

- Wang 等 2019 年训练翻译模型，改变编码器（负责读原文的那一半网络）的层数。6 层时 Post-Norm 还略好（BLEU 27.5 比 27.1，BLEU 是翻译质量的分数，越高越好）；加到 20 层，Post-Norm 训不起来，靠近输入的几层梯度接近 0，Pre-Norm 则升到 28.9。
- Xiong 等 2020 年发现，刚初始化时，Post-Norm 各层的梯度不一样大，越靠近输出越大。他们认为，这就是 Post-Norm 要先把学习率从很小慢慢升上去（warm-up）的一个原因：一开始就用大学习率，梯度大的那几层会不稳。他们在一个德语翻英语的任务上去掉 warm-up，Post-Norm 的 BLEU 只有 8.45，有 warm-up 时约 34；Pre-Norm 各层梯度差不多大，去掉 warm-up 也能到约 34。

<details class="pause"><summary>停一下：Pre-Norm 的第 32 层，长度是第 0 层的几倍？不做 Norm 呢？</summary>

Pre-Norm：$2\sqrt{1 + 32} = 2\sqrt{33} \approx 11.49$，是第 0 层的 $\sqrt{33} \approx 5.7$ 倍。

不做 Norm：$(\sqrt{2})^{32} = 65{,}536$ 倍，长度从 2 变成 131,072。

实验 01 用随机矩阵算出来的分别是 5.7 倍和 3.7 万倍，量级对得上。

</details>

## 第十三步：今天的标准写法

Pre-Norm 保住了直达通路，代价是主干自己会慢慢变长。所以最后一层之后还要再加一个 Norm，把向量拉回同一个长度，才送去算每个候选 token 的分数。

合起来，一层是这样，注意力和 MLP 各配一个 Norm：

$$
\begin{aligned}
h &\leftarrow h + \operatorname{Attention}(\operatorname{Norm}(h)) \\
h &\leftarrow h + \operatorname{MLP}(\operatorname{Norm}(h))
\end{aligned}
$$

各家模型用的是哪一种：

| 模型 | Norm | 放在哪里 |
| --- | --- | --- |
| 原版 Transformer、BERT | LayerNorm | 主干上（Post-Norm） |
| GPT-2 | LayerNorm | 分支开头（Pre-Norm），最后再加一个 |
| Llama 3、Qwen3 | RMSNorm | 分支开头（Pre-Norm），最后再加一个 |
| Gemma 2 | RMSNorm | 分支开头和结尾各一个 |
| OLMo 2 | RMSNorm | 分支结尾 |

后两种又改了位置，但都还在分支里面，加回主干之前就做完了。从 GPT-2 往下，表里没有一个再把 Norm 放回主干上。

## 实验里讲了什么

0. **一个向量的归一化。** 本文的 $x$，减均值、除标准差、乘 $\gamma$ 加 $\beta$ 三步并排看；拖动放大和平移，输出一动不动。
1. **残差流的长度。** 64 维随机矩阵真实前向：不做 Norm 按指数增长，Pre-Norm 按 $\sqrt{L}$ 慢慢变长，Post-Norm 不变。
2. **不同 token 的长度。** 256 个 token 走过同一个不做 Norm 的网络，32 层后最长是最短的 44 倍；过一次 LayerNorm 全部等于 $\sqrt{64} = 8$。
3. **LayerNorm 和 RMSNorm。** 本文的 $x$，拖动均值：均值为 0 时两种结果相同，越偏差得越多。
4. **Norm 放在哪。** 16 维小网络真实反向传播，看三种做法每一层的梯度，以及 Post-Norm 直达通路剩多少。
5. **学习率的可用范围。** 三种做法各试 7 档学习率，真实训练 200 步。
6. **BatchNorm 和 LayerNorm。** 本文的 A、B、C 三个 token：改 C 的一个数，看 A 的输出谁会变；把一批减到只剩 A。
7. **同一个学习率放到不同的层。** 图 3 和图 8 的可拖动版：拖学习率，看不做 Norm 时能不能同时照顾 8 行。

## 和前后两讲的关系

残差那一讲给了主干和直达通路，这一讲说明主干上的向量为什么会越走越长、Norm 怎么把它拉回来，以及为什么 Norm 放进分支才保得住直达通路。上一讲反向传播说过，输入大几倍，权重的梯度就大几倍，这一讲第三步就是它的直接后果：输入的长短不稳，学习率就没法统一。下一讲 Muon 看另一种不均匀：向量的长度管住了，一张权重矩阵的更新量在各个方向上还是有轻有重，得把它拉齐。再下一讲是预训练：把梯度下降、反向传播、残差和 LayerNorm 装成一个完整的训练步，看模型怎么从一大堆文字里学会说话。

## 延伸阅读

- Sergey Ioffe, Christian Szegedy, *Batch Normalization: Accelerating Deep Network Training by Reducing Internal Covariate Shift* (2015)
- Jimmy Lei Ba, Jamie Ryan Kiros, Geoffrey E. Hinton, *Layer Normalization* (2016)
- Biao Zhang, Rico Sennrich, *Root Mean Square Layer Normalization* (2019)，RMSNorm 原论文，248 s 与 231 s 出自表 4
- Qiang Wang et al., *Learning Deep Transformer Models for Machine Translation* (2019)，6 层与 20 层的对比出自表 1
- Ruibin Xiong et al., *On Layer Normalization in the Transformer Architecture* (ICML 2020)，Post-Norm 为什么需要 warm-up
- Hugo Touvron et al., *LLaMA: Open and Efficient Foundation Language Models* (2023)，Pre-Norm + RMSNorm 的选择
