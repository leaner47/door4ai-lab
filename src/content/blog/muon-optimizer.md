---
title: "Muon：为什么新的大模型不再只用 Adam"
description: "一步更新也是一张矩阵：它在有的方向上推 9 倍，在有的方向上只推 1 倍，Adam 逐个数调步长，看不见这种斜着的方向。用 (5, 4; 4, 5) 这一张 2 × 2 的表从头手算：两个方向的倍数怎么来，怎么只用几次矩阵乘法把它们都拉到 1，完整的一步怎么走，哪些参数不归它管，再看公开报告里省了多少、多花了多少。"
pubDate: 2026-12-28
tags: ["训练", "优化器", "Muon", "Adam"]
lab: /labs/muon-optimizer/
series: ai-mastery
order: 36
---

<!-- 本文由 labs-src/muon-optimizer/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

梯度告诉我们一张权重矩阵该怎么改，这个改动本身也是一张矩阵。拿它去乘一圈箭头会发现：它在少数几个方向上推得很重，在其余方向上几乎没推。普通梯度下降照着这个轻重走，推得轻的方向要学很久；Adam 逐个数调步长，看不见斜着的方向。Muon 的做法是先把这张表在每个方向上的力度拉成一样大，再迈步。拉平不需要把矩阵拆开，只要反复做一个式子：

$$
X \leftarrow 1.5\,X - 0.5\,X X^{\top} X
$$

它只管矩阵，嵌入表、偏置和 Norm 里的参数仍然交给 AdamW（Adam 加上权重衰减），所以新模型通常是两种优化器一起用。下面用一张 2 × 2 的权重，把每一步都算出来。

## 第一步：两条样本，一张 2 × 2 的权重

训练的对象是一个最小的线性层：$y = Wx$，没有偏置，输入和输出各 2 个数，所以 $W$ 有 2 行 2 列。训练数据只有两条，输出都该等于输入：

| 样本 | 输入 $x$ | 正确的输出 $t$ |
| --- | --- | --- |
| A | $(3,\ 3)$ | $(3,\ 3)$ |
| B | $(1,\ -1)$ | $(1,\ -1)$ |

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="两条样本的输入画成箭头，样本 A 长，样本 B 短，互相垂直">
<line x1="90.0" y1="172.0" x2="311.4" y2="172.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M320.2 172.0 L310.2 176.5 L310.2 167.5 z" style="fill:var(--line)"/><line x1="150.0" y1="234.0" x2="150.0" y2="24.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M150.0 15.6 L154.5 25.6 L145.5 25.6 z" style="fill:var(--line)"/><text x="196.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="140.0" y="131.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="242.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="140.0" y="85.0" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><text x="288.0" y="192.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="140.0" y="39.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3</text><line x1="150.0" y1="172.0" x2="281.8" y2="40.2" style="stroke:var(--warn);stroke-width:3.5;fill:none"/><path d="M288.0 34.0 L284.1 44.3 L277.7 37.9 z" style="fill:var(--warn)"/><line x1="150.0" y1="172.0" x2="189.8" y2="211.8" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><path d="M196.0 218.0 L185.7 214.1 L192.1 207.7 z" style="fill:var(--accent)"/><text x="302.0" y="44.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">样本 A：(3, 3)</text><text x="208.0" y="226.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">样本 B：(1, −1)</text>
</svg>
<figcaption>图 1　两条样本的输入。A 沿着「两个数一起变大」的方向，很长；B 沿着「一个大一个小」的方向，很短。</figcaption>
</figure>

真实网络的输入也常常这样：有些数多半一起变大变小（A），它们之间的差别是一个弱得多的信号（B）。这里的数字是示意，挑得好算。

输出等于输入，正确答案就是

$$
W = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}
$$

拿 A 验算：第 1 行 $1 \times 3 + 0 \times 3 = 3$，第 2 行 $0 \times 3 + 1 \times 3 = 3$，输出 $(3,\ 3)$，对了。这张表乘任何向量都不改变它，叫**单位矩阵**，记作 $I$。我们知道答案，模型不知道，它从全 0 的 $W$ 出发。

损失和 LayerNorm 那一讲一样，用误差平方的一半，两个输出各算一份再相加，最后对两条样本取平均。$W$ 全是 0 时，两条样本的输出都是 $(0,\ 0)$：

$$
\begin{aligned}
\text{A：}&\ \tfrac{1}{2}(3^2 + 3^2) = 9 \\
\text{B：}&\ \tfrac{1}{2}(1^2 + 1^2) = 1 \\
L &= \frac{9 + 1}{2} = 5
\end{aligned}
$$

## 第二步：这一步该往哪改

反向传播那一讲推出过：权重的梯度是一个外积 $\delta\,x^{\top}$。用「误差平方的一半」时，$\delta$ 就是 $y - t$。梯度指向上坡，更新时要减去它；减去 $(y - t)\,x^{\top}$，等于加上 $(t - y)\,x^{\top}$。本讲一直用后一种写法，省掉一个负号。

样本 A 的 $t - y = (3,\ 3) - (0,\ 0) = (3,\ 3)$，竖着的它乘横着的 $x$：

$$
\begin{pmatrix} 3 \\ 3 \end{pmatrix} \begin{pmatrix} 3 & 3 \end{pmatrix} = \begin{pmatrix} 9 & 9 \\ 9 & 9 \end{pmatrix}
$$

样本 B 的 $t - y = (1,\ -1)$：

$$
\begin{pmatrix} 1 \\ -1 \end{pmatrix} \begin{pmatrix} 1 & -1 \end{pmatrix} = \begin{pmatrix} 1 & -1 \\ -1 & 1 \end{pmatrix}
$$

两张表相加再除以 2。左上角是 $(9 + 1)/2 = 5$，右上角是 $(9 - 1)/2 = 4$，另外两格一样：

$$
M = \begin{pmatrix} 5 & 4 \\ 4 & 5 \end{pmatrix}
$$

<figure class="fig">
<svg viewBox="0 0 480 116" role="img" aria-label="两条样本的外积表相加除以二，得到更新量 5 4 4 5">
<text x="62.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">样本 A</text><rect x="18.0" y="36.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="40.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">9</text><rect x="62.0" y="36.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="84.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">9</text><rect x="18.0" y="70.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="40.0" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">9</text><rect x="62.0" y="70.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="84.0" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">9</text><text x="126.0" y="76.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">+</text><text x="190.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">样本 B</text><rect x="146.0" y="36.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="168.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="190.0" y="36.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="212.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">−1</text><rect x="146.0" y="70.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="168.0" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">−1</text><rect x="190.0" y="70.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="212.0" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">1</text><text x="290.0" y="76.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">÷ 2　=</text><text x="392.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">更新量 <tspan font-style="italic">M</tspan></text><rect x="348.0" y="36.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="370.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">5</text><rect x="392.0" y="36.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="414.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="348.0" y="70.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="370.0" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="392.0" y="70.0" width="44.0" height="34.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="414.0" y="93.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">5</text><text x="8.0" y="78.0" font-size="30" text-anchor="start" style="fill:var(--muted)">(</text><text x="238.0" y="78.0" font-size="30" text-anchor="start" style="fill:var(--muted)">)</text>
</svg>
<figcaption>图 2　每条样本给出一张表，平均起来就是这一步的更新量。A 要四格都加大；B 要对角线加大、另外两格减小，但它的声音小得多。</figcaption>
</figure>

$M$ 就是这一步的**更新量**，梯度下降要做的是 $W \leftarrow W + \eta M$。这张表会一直用到最后。

## 第三步：更新量也会把箭头拉长

$M$ 要加到 $W$ 上，所以它对输入做的事和 $W$ 一样：乘上去。更新之后，输入 $x$ 的输出多出来 $\eta M x$。想知道这一步对哪些输入改得多、对哪些改得少，就拿 $M$ 去乘不同方向的 $x$。

先乘 $(1,\ 1)$，再乘 $(1,\ -1)$：

$$
\begin{aligned}
M \begin{pmatrix} 1 \\ 1 \end{pmatrix} &= \begin{pmatrix} 5 + 4 \\ 4 + 5 \end{pmatrix} = \begin{pmatrix} 9 \\ 9 \end{pmatrix} \\[6pt]
M \begin{pmatrix} 1 \\ -1 \end{pmatrix} &= \begin{pmatrix} 5 - 4 \\ 4 - 5 \end{pmatrix} = \begin{pmatrix} 1 \\ -1 \end{pmatrix}
\end{aligned}
$$

$(1,\ 1)$ 出来还是原来的方向，长度变成 9 倍。$(1,\ -1)$ 也不改方向，长度是 1 倍。其他方向夹在中间：$(1,\ 0)$ 变成第 1 列 $(5,\ 4)$，长度 $\sqrt{25 + 16} = 6.40$，方向也偏了。把一圈长度为 1 的箭头全乘一遍，尖端连起来是一个椭圆：

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="虚线小圆经过 M 之后变成又扁又长的椭圆">
<line x1="20.0" y1="142.0" x2="460.0" y2="142.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="190.0" y1="8.0" x2="190.0" y2="276.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M262.5 84.0L267.3 77.9L271.5 72.3L275.0 67.2L278.0 62.7L280.2 58.8L281.8 55.5L282.7 52.9L282.8 51.0L282.3 49.7L281.0 49.2L279.1 49.3L276.5 50.2L273.2 51.8L269.3 54.0L264.8 57.0L259.7 60.5L254.1 64.7L248.0 69.5L241.5 74.8L234.5 80.7L227.3 87.0L219.7 93.7L211.9 100.8L204.0 108.2L195.9 115.9L187.8 123.7L179.7 131.7L171.7 139.8L163.9 147.9L156.2 156.0L148.8 163.9L141.7 171.7L135.0 179.3L128.7 186.5L122.8 193.5L117.5 200.0L112.7 206.1L108.5 211.7L105.0 216.8L102.0 221.3L99.8 225.2L98.2 228.5L97.3 231.1L97.2 233.0L97.7 234.3L99.0 234.8L100.9 234.7L103.5 233.8L106.8 232.2L110.7 230.0L115.2 227.0L120.3 223.5L125.9 219.3L132.0 214.5L138.5 209.2L145.5 203.3L152.7 197.0L160.3 190.3L168.1 183.2L176.0 175.8L184.1 168.1L192.2 160.3L200.3 152.3L208.3 144.2L216.1 136.1L223.8 128.0L231.2 120.1L238.3 112.3L245.0 104.7L251.3 97.5L257.2 90.5Z" style="stroke:var(--fg);stroke-width:2.2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><circle cx="190.0" cy="142.0" r="14.5" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="190.0" y1="142.0" x2="255.6" y2="89.5" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M262.5 84.0 L257.5 93.8 L251.9 86.8 z" style="fill:var(--muted)"/><text x="296.5" y="104.0" font-size="15" text-anchor="start" style="fill:var(--muted)">(1, 0) 变成 (5, 4)</text><line x1="266.5" y1="87.0" x2="292.5" y2="98.0" style="stroke:var(--muted);stroke-width:1;fill:none"/><line x1="190.0" y1="142.0" x2="276.1" y2="55.9" style="stroke:var(--warn);stroke-width:3.5;fill:none"/><path d="M282.3 49.7 L278.3 60.0 L272.0 53.7 z" style="fill:var(--warn)"/><text x="292.3" y="51.7" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">(1, 1) 方向：9 倍</text><line x1="190.0" y1="142.0" x2="194.5" y2="146.5" style="stroke:var(--accent);stroke-width:3.5;fill:none"/><path d="M200.3 152.3 L190.8 148.6 L196.6 142.8 z" style="fill:var(--accent)"/><line x1="204.3" y1="156.3" x2="236.0" y2="188.0" style="stroke:var(--accent);stroke-width:1;fill:none"/><text x="240.0" y="200.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">(1, −1) 方向：1 倍</text>
</svg>
<figcaption>图 3　虚线小圆是一圈长度为 1 的箭头，椭圆是它们乘上 <i>M</i> 之后的尖端。长的一头 9，短的一头 1。</figcaption>
</figure>

换成别的 2 × 2 表，圆也会变成椭圆（最扁时压成一条线段）。椭圆最长和最短的那两支箭头，总是从两个互相垂直的方向送进来的，出来以后也还互相垂直。本讲把它们叫这张表的**特别的方向**，$M$ 的就是 $(1,\ 1)$ 和 $(1,\ -1)$。表更大时道理一样，$n \times n$ 的表有 $n$ 个特别的方向，两两垂直。

9 和 1 叫 $M$ 在这两个方向上的**放大倍数**（数学里叫奇异值，LoRA 那一讲还会用到）。5、4、4、5 四个数看上去差不多大，放大倍数却差了 9 倍：差别藏在斜着的方向上，只看一个个格子看不出来。

为什么正好是 9 比 1？A 的长度平方是 $9 + 9 = 18$，B 的是 $1 + 1 = 2$，也是 9 比 1。跟着长度的平方走，是因为外积是误差乘输入，而这里的误差 $t - y$ 就等于输入，长度乘了两遍。LayerNorm 那一讲说过，输入越长，梯度越大。Norm 能让每个 token 的向量一样长，但管不了「大家都挤在差不多的方向上」这件事。Muon 的作者查看过 Transformer 训练时的更新量，动量梯度下降和 Adam 给出的都又扁又长，被少数几个方向主导。

<details class="pause"><summary>停一下：不看 <i>M</i> 的四个格子，只用「(1, 1) 方向 9 倍、(1, −1) 方向 1 倍」，能算出 <i>M</i> 乘 (1, 0) 等于多少吗？</summary>

能。先把 $(1,\ 0)$ 拆成这两个方向各一份：

$$
(1,\ 0) = \tfrac{1}{2}(1,\ 1) + \tfrac{1}{2}(1,\ -1)
$$

第一份放大 9 倍，变成 $(4.5,\ 4.5)$；第二份放大 1 倍，还是 $(0.5,\ -0.5)$。加起来是 $(5,\ 4)$，和直接乘出来的一样。所以知道两个方向和两个倍数，就等于知道了整张表。

</details>

## 第四步：给 $W$ 也量两个倍数

$W$ 学到了多少，也可以用同样的办法量。记 $W$ 在 $(1,\ 1)$ 方向上的倍数是 $a$，在 $(1,\ -1)$ 方向上的倍数是 $b$。出发时 $W$ 全是 0，$a = b = 0$；正确答案 $I$ 什么都不改变，$a = b = 1$。

$W$ 从全 0 出发，每步加上去的更新量又都是「对角线两格相同、另外两格相同」的样子，所以 $W$ 也一直是这个样子，两种格子记作 $p$、$q$。乘 $(1,\ 1)$ 得 $(p + q,\ q + p)$，乘 $(1,\ -1)$ 得 $(p - q,\ q - p)$，两个倍数就是一加一减：

$$
\begin{pmatrix} p & q \\ q & p \end{pmatrix} \qquad a = p + q \qquad b = p - q
$$

$M$ 的 $p = 5$、$q = 4$，所以是 $5 + 4 = 9$ 和 $5 - 4 = 1$。反过来，知道两个倍数也能写回表：两式相加除以 2 得 $p$，相减除以 2 得 $q$：

$$
p = \frac{a + b}{2} \qquad q = \frac{a - b}{2}
$$

损失也能用 $a$、$b$ 写。样本 A 的输出是 $a \times (3,\ 3)$，离正确答案差 $(a - 1) \times (3,\ 3)$，这条的损失是 $\frac{1}{2} \times 18 \times (a - 1)^2 = 9(a - 1)^2$。样本 B 同样算，是 $\frac{1}{2} \times 2 \times (b - 1)^2 = (b - 1)^2$。取平均：

$$
L = \frac{9(a - 1)^2 + (b - 1)^2}{2}
$$

代入出发点 $a = b = 0$，得 $(9 + 1)/2 = 5$，和第一步一致。

走了几步以后，更新量又是多少？先看出发时两条样本各出多少力。A 的表除以 2 是四个 4.5，乘 $(1,\ 1)$ 是 $4.5 + 4.5 = 9$ 倍，乘 $(1,\ -1)$ 是 $4.5 - 4.5 = 0$；B 的表除以 2 是 0.5 和 −0.5，乘 $(1,\ 1)$ 是 0，乘 $(1,\ -1)$ 是 $0.5 + 0.5 = 1$ 倍。一条管一个方向，互不干扰。后来 A 的 $t - y$ 从 $(3,\ 3)$ 缩小到 $(1 - a)$ 倍，它的表也跟着缩小到 $(1 - a)$ 倍；B 同样缩小到 $(1 - b)$ 倍。所以更新量在两个方向上的力度是：

$$
9(1 - a) \quad \text{和} \quad 1 - b
$$

## 第五步：普通梯度下降，照着 9 比 1 走

取学习率 $\eta = 0.1$，走第 1 步：

$$
W = 0.1 \times \begin{pmatrix} 5 & 4 \\ 4 & 5 \end{pmatrix} = \begin{pmatrix} 0.5 & 0.4 \\ 0.4 & 0.5 \end{pmatrix}
$$

量一下倍数：$a = 0.5 + 0.4 = 0.9$，$b = 0.5 - 0.4 = 0.1$。一个方向学到了九成，另一个只学到一成。

第 2 步，力度变成 $9 \times (1 - 0.9) = 0.9$ 和 $1 - 0.1 = 0.9$，各乘 0.1 加上去：$a = 0.99$，$b = 0.19$。规律是 $a$ 离 1 的差距每步乘 $1 - 0.1 \times 9 = 0.1$，$b$ 的差距每步只乘 $1 - 0.1 \times 1 = 0.9$。$b$ 要学到九成，差距得缩到 0.1：$0.9^{21} = 0.109$ 还不够，$0.9^{22} = 0.098$ 才行，要 22 步。

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="普通梯度下降时，两个方向学到的倍数随步数变化">
<line x1="40.0" y1="202.0" x2="450.0" y2="202.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="40.0" y1="42.0" x2="450.0" y2="42.0" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4;fill:none"/><text x="34.0" y="47.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="34.0" y="207.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="40.0" y="222.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="57.1" y="222.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="74.2" y="222.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="125.4" y="222.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="210.8" y="222.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="296.2" y="222.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">15</text><text x="415.8" y="222.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">22</text><path d="M40.0 202.0L57.1 58.0L74.2 43.6L91.2 42.2L108.3 42.0L125.4 42.0L142.5 42.0L159.6 42.0L176.7 42.0L193.8 42.0L210.8 42.0L227.9 42.0L245.0 42.0L262.1 42.0L279.2 42.0L296.2 42.0L313.3 42.0L330.4 42.0L347.5 42.0L364.6 42.0L381.7 42.0L398.8 42.0L415.8 42.0L432.9 42.0L450.0 42.0" style="stroke:var(--warn);stroke-width:3.6;stroke-linejoin:round;fill:none"/><circle cx="40.0" cy="202.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="57.1" cy="58.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="74.2" cy="43.6" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="91.2" cy="42.2" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="108.3" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="125.4" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="142.5" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="159.6" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="176.7" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="193.8" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="210.8" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="227.9" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="245.0" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="262.1" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="279.2" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="296.2" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="313.3" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="330.4" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="347.5" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="364.6" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="381.7" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="398.8" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="415.8" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="432.9" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><circle cx="450.0" cy="42.0" r="3.8000000000000003" style="fill:var(--warn)"/><path d="M40.0 202.0L57.1 186.0L74.2 171.6L91.2 158.6L108.3 147.0L125.4 136.5L142.5 127.0L159.6 118.5L176.7 110.9L193.8 104.0L210.8 97.8L227.9 92.2L245.0 87.2L262.1 82.7L279.2 78.6L296.2 74.9L313.3 71.6L330.4 68.7L347.5 66.0L364.6 63.6L381.7 61.5L398.8 59.5L415.8 57.8L432.9 56.2L450.0 54.8" style="stroke:var(--accent);stroke-width:2;stroke-linejoin:round;fill:none"/><circle cx="40.0" cy="202.0" r="3.2" style="fill:var(--accent)"/><circle cx="57.1" cy="186.0" r="3.2" style="fill:var(--accent)"/><circle cx="74.2" cy="171.6" r="3.2" style="fill:var(--accent)"/><circle cx="91.2" cy="158.6" r="3.2" style="fill:var(--accent)"/><circle cx="108.3" cy="147.0" r="3.2" style="fill:var(--accent)"/><circle cx="125.4" cy="136.5" r="3.2" style="fill:var(--accent)"/><circle cx="142.5" cy="127.0" r="3.2" style="fill:var(--accent)"/><circle cx="159.6" cy="118.5" r="3.2" style="fill:var(--accent)"/><circle cx="176.7" cy="110.9" r="3.2" style="fill:var(--accent)"/><circle cx="193.8" cy="104.0" r="3.2" style="fill:var(--accent)"/><circle cx="210.8" cy="97.8" r="3.2" style="fill:var(--accent)"/><circle cx="227.9" cy="92.2" r="3.2" style="fill:var(--accent)"/><circle cx="245.0" cy="87.2" r="3.2" style="fill:var(--accent)"/><circle cx="262.1" cy="82.7" r="3.2" style="fill:var(--accent)"/><circle cx="279.2" cy="78.6" r="3.2" style="fill:var(--accent)"/><circle cx="296.2" cy="74.9" r="3.2" style="fill:var(--accent)"/><circle cx="313.3" cy="71.6" r="3.2" style="fill:var(--accent)"/><circle cx="330.4" cy="68.7" r="3.2" style="fill:var(--accent)"/><circle cx="347.5" cy="66.0" r="3.2" style="fill:var(--accent)"/><circle cx="364.6" cy="63.6" r="3.2" style="fill:var(--accent)"/><circle cx="381.7" cy="61.5" r="3.2" style="fill:var(--accent)"/><circle cx="398.8" cy="59.5" r="3.2" style="fill:var(--accent)"/><circle cx="415.8" cy="57.8" r="3.2" style="fill:var(--accent)"/><circle cx="432.9" cy="56.2" r="3.2" style="fill:var(--accent)"/><circle cx="450.0" cy="54.8" r="3.2" style="fill:var(--accent)"/><text x="84.4" y="67.6" font-size="16" text-anchor="start" style="fill:var(--warn)">方向 (1, 1)：一步就到 0.9</text><text x="197.2" y="144.4" font-size="16" text-anchor="start" style="fill:var(--accent)">方向 (1, −1)：22 步才到 0.9</text><text x="450.0" y="238.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第几步</text><line x1="415.8" y1="65.8" x2="415.8" y2="202.0" style="stroke:var(--accent);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/>
</svg>
<figcaption>图 4　普通梯度下降，学习率 0.1。纵轴是学到几倍，虚线 1 是正确答案。橙线第 1 步就到 0.9，蓝线每步只补上差距的十分之一。</figcaption>
</figure>

把学习率调大呢？$a$ 的差距每步乘 $1 - 9\eta$，这个数必须大于 $-1$，不然越走越远，所以 $\eta$ 不能超过 $2/9 = 0.222$。取 0.2 时，$a$ 的差距每步乘 $1 - 1.8 = -0.8$，$b$ 的差距乘 $1 - 0.2 = 0.8$，两边一样快，要 11 步。再小，$b$ 更慢；再大，$a$ 更慢。11 步就是普通梯度下降在这里的最好成绩。

这就是梯度下降那一讲的**窄谷**：学习率被陡的方向卡住，平的方向只能慢慢挪。两个方向差得越多越糟。如果是 100 比 1，学习率上限是 $2/100 = 0.02$，最好也要 116 步。

<details class="pause"><summary>停一下：走完第 2 步，<i>a</i> = 0.99，<i>b</i> = 0.19。损失降了多少？样本 A 和 B 各错多少？</summary>

损失是 $(9 \times 0.01^2 + 0.81^2)/2 = (0.0009 + 0.6561)/2 = 0.3285$。从 5 降到 0.33，降了 93%，看上去快学完了。

分开看：样本 A 的输出是 $0.99 \times (3,\ 3) = (2.97,\ 2.97)$，只差 1%。样本 B 的输出是 $0.19 \times (1,\ -1) = (0.19,\ -0.19)$，差 81%，基本没学会。出发时的损失 5 里，B 只占 $1^2 / 2 = 0.5$，也就是十分之一，所以它几乎全错着，总损失看上去也已经很小。力度小的方向学没学会，只看损失很容易漏掉。

</details>

## 第六步：Adam 逐个数调步长，看不见斜着的方向

梯度下降那一讲算过，Adam 的第 1 步把每个数除以它自己的大小，只剩正负号，不是 1 就是 $-1$。$M$ 的四个数都是正的，除完全是 1：

$$
\begin{pmatrix} 5 & 4 \\ 4 & 5 \end{pmatrix} \longrightarrow \begin{pmatrix} 1 & 1 \\ 1 & 1 \end{pmatrix}
$$

量一下倍数：$(1,\ 1)$ 方向是 $1 + 1 = 2$，$(1,\ -1)$ 方向是 $1 - 1 = 0$。

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="Adam 第一步把四个数都变成 1，椭圆被压成一条线段">
<text x="112.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">更新量 <tspan font-style="italic">M</tspan></text><rect x="72.0" y="32.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="92.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">5</text><rect x="112.0" y="32.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="132.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="72.0" y="60.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="92.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="112.0" y="60.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="132.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">5</text><line x1="16.0" y1="196.0" x2="208.0" y2="196.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="112.0" y1="106.0" x2="112.0" y2="286.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M155.3 161.3L158.2 157.7L160.7 154.3L162.8 151.3L164.6 148.6L165.9 146.3L166.9 144.3L167.4 142.7L167.5 141.6L167.2 140.8L166.4 140.5L165.3 140.6L163.7 141.1L161.7 142.1L159.4 143.4L156.7 145.2L153.7 147.3L150.3 149.8L146.7 152.7L142.8 155.9L138.6 159.3L134.3 163.1L129.8 167.1L125.1 171.4L120.4 175.8L115.5 180.4L110.7 185.1L105.9 189.9L101.1 194.7L96.4 199.5L91.8 204.4L87.4 209.1L83.1 213.8L79.1 218.3L75.3 222.6L71.9 226.8L68.7 230.7L65.8 234.3L63.3 237.7L61.2 240.7L59.4 243.4L58.1 245.7L57.1 247.7L56.6 249.3L56.5 250.4L56.8 251.2L57.6 251.5L58.7 251.4L60.3 250.9L62.3 249.9L64.6 248.6L67.3 246.8L70.3 244.7L73.7 242.2L77.3 239.3L81.2 236.1L85.4 232.7L89.7 228.9L94.2 224.9L98.9 220.6L103.6 216.2L108.5 211.6L113.3 206.9L118.1 202.1L122.9 197.3L127.6 192.5L132.2 187.6L136.6 182.9L140.9 178.2L144.9 173.7L148.7 169.4L152.1 165.2Z" style="stroke:var(--fg);stroke-width:2.2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><circle cx="112.0" cy="196.0" r="78.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="112.0" y1="196.0" x2="160.9" y2="147.1" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M167.2 140.8 L163.2 151.1 L156.9 144.8 z" style="fill:var(--warn)"/><text x="175.2" y="136.8" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">9 倍</text><line x1="112.0" y1="196.0" x2="114.7" y2="198.7" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><path d="M118.1 202.1 L112.5 200.0 L116.0 196.5 z" style="fill:var(--accent)"/><text x="134.0" y="226.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">1 倍</text><text x="368.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">Adam 的第一步</text><rect x="328.0" y="32.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="348.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="368.0" y="32.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="388.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="328.0" y="60.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="348.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="368.0" y="60.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="388.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><line x1="272.0" y1="196.0" x2="464.0" y2="196.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="368.0" y1="106.0" x2="368.0" y2="286.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M407.0 157.0L410.3 153.7L413.2 150.8L415.8 148.2L418.0 146.0L419.8 144.2L421.3 142.7L422.3 141.7L422.9 141.1L423.2 140.8L422.9 141.1L422.3 141.7L421.3 142.7L419.8 144.2L418.0 146.0L415.8 148.2L413.2 150.8L410.3 153.7L407.0 157.0L403.5 160.5L399.6 164.4L395.6 168.4L391.3 172.7L386.9 177.1L382.3 181.7L377.6 186.4L372.8 191.2L368.0 196.0L363.2 200.8L358.4 205.6L353.7 210.3L349.1 214.9L344.7 219.3L340.4 223.6L336.4 227.6L332.5 231.5L329.0 235.0L325.7 238.3L322.8 241.2L320.2 243.8L318.0 246.0L316.2 247.8L314.7 249.3L313.7 250.3L313.1 250.9L312.8 251.2L313.1 250.9L313.7 250.3L314.7 249.3L316.2 247.8L318.0 246.0L320.2 243.8L322.8 241.2L325.7 238.3L329.0 235.0L332.5 231.5L336.4 227.6L340.4 223.6L344.7 219.3L349.1 214.9L353.7 210.3L358.4 205.6L363.2 200.8L368.0 196.0L372.8 191.2L377.6 186.4L382.3 181.7L386.9 177.1L391.3 172.7L395.6 168.4L399.6 164.4L403.5 160.5Z" style="stroke:var(--fg);stroke-width:2.2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><circle cx="368.0" cy="196.0" r="78.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="368.0" y1="196.0" x2="416.9" y2="147.1" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M423.2 140.8 L419.2 151.1 L412.9 144.8 z" style="fill:var(--warn)"/><text x="431.2" y="136.8" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">2 倍</text><circle cx="368.0" cy="196.0" r="5" style="fill:var(--accent)"/><text x="390.0" y="226.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">0 倍</text><line x1="204.0" y1="60.0" x2="271.2" y2="60.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M280.0 60.0 L270.0 64.5 L270.0 55.5 z" style="fill:var(--muted)"/><text x="242.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">每个数除以</text><text x="242.0" y="82.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">自己的大小</text>
</svg>
<figcaption>图 5　左边的四个数各除以自己的大小，变成右边的四个 1。椭圆被压成一条线段，蓝色方向没了。两边都按长的方向缩放，只看形状。</figcaption>
</figure>

弱的方向不但没被扶起来，反而没了。原因在第四步的 $b = p - q$ 里：$(1,\ -1)$ 方向的全部信息，就是 5 和 4 之间差的那个 1。Adam 把 5 和 4 各自约成 1，差就没了。

后面几步 Adam 会把它补回来：$a$ 学得差不多以后，更新量里剩下的主要是 B 的部分，四个数的正负号不再全一样，$b$ 才开始涨。同样 $\eta = 0.1$，两个方向都到九成要 31 步。所以不是 Adam 学不会，是它给每个格子单独调步长，而窄谷的方向是几个格子搭配出来的，隔着格子调，管不到它。

## 第七步：目标：方向都留着，倍数都改成 1

我们想要的更新量是：两个方向一个不丢，倍数 9 和 1 都改成同一个数。这个数取 1 就行，步子到底迈多大，交给学习率。用第四步的公式写回表，$p = (1 + 1)/2 = 1$，$q = (1 - 1)/2 = 0$，记作 $O$：

$$
O = \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}
$$

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="Muon 要的更新量是单位矩阵，椭圆变回圆">
<text x="112.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">更新量 <tspan font-style="italic">M</tspan></text><rect x="72.0" y="32.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="92.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">5</text><rect x="112.0" y="32.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="132.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="72.0" y="60.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="92.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="112.0" y="60.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="132.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">5</text><line x1="16.0" y1="196.0" x2="208.0" y2="196.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="112.0" y1="106.0" x2="112.0" y2="286.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M155.3 161.3L158.2 157.7L160.7 154.3L162.8 151.3L164.6 148.6L165.9 146.3L166.9 144.3L167.4 142.7L167.5 141.6L167.2 140.8L166.4 140.5L165.3 140.6L163.7 141.1L161.7 142.1L159.4 143.4L156.7 145.2L153.7 147.3L150.3 149.8L146.7 152.7L142.8 155.9L138.6 159.3L134.3 163.1L129.8 167.1L125.1 171.4L120.4 175.8L115.5 180.4L110.7 185.1L105.9 189.9L101.1 194.7L96.4 199.5L91.8 204.4L87.4 209.1L83.1 213.8L79.1 218.3L75.3 222.6L71.9 226.8L68.7 230.7L65.8 234.3L63.3 237.7L61.2 240.7L59.4 243.4L58.1 245.7L57.1 247.7L56.6 249.3L56.5 250.4L56.8 251.2L57.6 251.5L58.7 251.4L60.3 250.9L62.3 249.9L64.6 248.6L67.3 246.8L70.3 244.7L73.7 242.2L77.3 239.3L81.2 236.1L85.4 232.7L89.7 228.9L94.2 224.9L98.9 220.6L103.6 216.2L108.5 211.6L113.3 206.9L118.1 202.1L122.9 197.3L127.6 192.5L132.2 187.6L136.6 182.9L140.9 178.2L144.9 173.7L148.7 169.4L152.1 165.2Z" style="stroke:var(--fg);stroke-width:2.2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><circle cx="112.0" cy="196.0" r="78.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="112.0" y1="196.0" x2="160.9" y2="147.1" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M167.2 140.8 L163.2 151.1 L156.9 144.8 z" style="fill:var(--warn)"/><text x="175.2" y="136.8" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">9 倍</text><line x1="112.0" y1="196.0" x2="114.7" y2="198.7" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><path d="M118.1 202.1 L112.5 200.0 L116.0 196.5 z" style="fill:var(--accent)"/><text x="134.0" y="226.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">1 倍</text><text x="368.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">想要的更新量 <tspan font-style="italic">O</tspan></text><rect x="328.0" y="32.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="348.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="368.0" y="32.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="388.0" y="52.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="328.0" y="60.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="348.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="368.0" y="60.0" width="40.0" height="28.0" rx="0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="388.0" y="80.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><line x1="272.0" y1="196.0" x2="464.0" y2="196.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="368.0" y1="106.0" x2="368.0" y2="286.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M446.0 196.0L445.7 189.2L444.8 182.5L443.3 175.8L441.3 169.3L438.7 163.0L435.5 157.0L431.9 151.3L427.8 145.9L423.2 140.8L418.1 136.2L412.7 132.1L407.0 128.5L401.0 125.3L394.7 122.7L388.2 120.7L381.5 119.2L374.8 118.3L368.0 118.0L361.2 118.3L354.5 119.2L347.8 120.7L341.3 122.7L335.0 125.3L329.0 128.5L323.3 132.1L317.9 136.2L312.8 140.8L308.2 145.9L304.1 151.3L300.5 157.0L297.3 163.0L294.7 169.3L292.7 175.8L291.2 182.5L290.3 189.2L290.0 196.0L290.3 202.8L291.2 209.5L292.7 216.2L294.7 222.7L297.3 229.0L300.5 235.0L304.1 240.7L308.2 246.1L312.8 251.2L317.9 255.8L323.3 259.9L329.0 263.5L335.0 266.7L341.3 269.3L347.8 271.3L354.5 272.8L361.2 273.7L368.0 274.0L374.8 273.7L381.5 272.8L388.2 271.3L394.7 269.3L401.0 266.7L407.0 263.5L412.7 259.9L418.1 255.8L423.2 251.2L427.8 246.1L431.9 240.7L435.5 235.0L438.7 229.0L441.3 222.7L443.3 216.2L444.8 209.5L445.7 202.8Z" style="stroke:var(--fg);stroke-width:2.2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><circle cx="368.0" cy="196.0" r="78.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="368.0" y1="196.0" x2="416.9" y2="147.1" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M423.2 140.8 L419.2 151.1 L412.9 144.8 z" style="fill:var(--warn)"/><text x="431.2" y="136.8" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">1 倍</text><line x1="368.0" y1="196.0" x2="416.9" y2="244.9" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><path d="M423.2 251.2 L412.9 247.2 L419.2 240.9 z" style="fill:var(--accent)"/><text x="431.2" y="267.2" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">1 倍</text><line x1="204.0" y1="60.0" x2="271.2" y2="60.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M280.0 60.0 L270.0 64.5 L270.0 55.5 z" style="fill:var(--muted)"/><text x="242.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">方向不变</text><text x="242.0" y="82.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">倍数都改成 1</text>
</svg>
<figcaption>图 6　方向一个不丢，两个倍数都改成 1，椭圆变回一个圆。</figcaption>
</figure>

用 $W \leftarrow W + \eta\,O$ 走，每步 $a$ 和 $b$ 都加 $\eta$。$\eta = 0.1$ 时，9 步都到 0.9，10 步都到 1。换成 100 比 1 的数据，倍数照样都改成 1，还是 9 步。

要说明一下，这里的 $O$ 恰好等于正确答案 $I$，是因为例子挑得整齐，答案的两个倍数都是 1。换一个答案，两个方向就不会同时到终点（实验 04 可以把答案换成 1 和 0.5）。不变的是：**每个方向走得一样快，和它原来的力度无关。**

把弱的方向扶起来，一定是好事吗？一个方向弱，可能是重要的信号碰巧小，像这里的样本 B；也可能只是噪声。Muon 的作者没有给出证明，只说了一个猜测：那些力度很小的方向，对学习往往同样重要。到底有没有用，要看训练结果，第十三步和第十七步会看到。

倍数怎么改？照刚才的办法，先找出特别的方向，改掉倍数，再拼回去。2 × 2 很容易，可真实的矩阵有几千行几千列，要找出几千个特别的方向。Muon 的作者考虑过这条路，没有用，因为太慢。显卡最擅长的是矩阵乘法，能不能只用矩阵乘法，不找方向，就把倍数推到 1？

## 第八步：先看一个数：反复套 $1.5x - 0.5x^3$

先不管矩阵，只看一个数 $x$。我们要一个式子，反复套几次，就能把大于 0、不超过 1 的任何数推到 1：

$$
x \leftarrow 1.5\,x - 0.5\,x^3
$$

它有三个性质，都可以代数字看：

- **1 不动。** $1.5 \times 1 - 0.5 \times 1^3 = 1$。
- **小数字每次大约乘 1.5。** $x$ 很小时，$x^3$ 小得可以忽略，只剩 $1.5x$。只有 0 例外，套多少次还是 0：这一步完全没有力度的方向，Muon 也变不出来。
- **接近 1 时，差距很快消失。** $x = 0.99$ 套一次，$1.485 - 0.5 \times 0.970299 = 0.99985$，差距从 0.01 缩到 0.00015。

起点必须先缩到 1 以内。如果直接拿 9 去套，$1.5 \times 9 - 0.5 \times 729 = -351$，一次就飞出去了。

除以多少才保险？有一条好用的规律：**一张表里所有数的平方和，等于它所有放大倍数的平方和。** $M$ 的四个数，$25 + 16 + 16 + 25 = 82$；两个倍数，$81 + 1 = 82$。这对任何矩阵都成立，这里不证明，实验 01 里可以随便拖着验证。所以把整张表除以

$$
\lVert M \rVert = \sqrt{82} = 9.055
$$

之后，两个倍数的平方和正好是 1，每一个都不会超过 1。$\lVert M \rVert$ 可以叫整张表的大小，算法和向量的长度一样。我们的两个倍数变成：

$$
\frac{9}{ 9.055 } = 0.994 \qquad \frac{1}{ 9.055 } = 0.110
$$

拿 0.110（多留一位是 0.1104）手算第一次。$0.1104^3 = 0.0013$，所以

$$
\begin{aligned}
&1.5 \times 0.1104 - 0.5 \times 0.0013 \\
&= 0.1656 - 0.0007 \approx 0.165
\end{aligned}
$$

再拿 0.165 接着套，得 0.245。一直做下去，第 8 次到 0.999：

<figure class="fig">
<svg viewBox="0 0 480 348" role="img" aria-label="曲线 1.5x 减 0.5x 立方，从 0.110 出发沿阶梯走到 1">
<line x1="92.0" y1="318.0" x2="392.0" y2="318.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="92.0" y1="18.0" x2="92.0" y2="318.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M92.0 318.0L392.0 18.0" style="stroke:var(--muted);stroke-width:1.5;stroke-linejoin:round;stroke-dasharray:5 4;fill:none"/><path d="M92.0 318.0L94.7 314.0L97.4 310.0L100.0 306.0L102.7 301.9L105.4 297.9L108.1 293.9L110.8 289.9L113.4 285.9L116.1 281.9L118.8 278.0L121.5 274.0L124.1 270.0L126.8 266.1L129.5 262.1L132.2 258.2L134.9 254.3L137.5 250.4L140.2 246.5L142.9 242.6L145.6 238.7L148.2 234.9L150.9 231.0L153.6 227.2L156.3 223.4L159.0 219.6L161.6 215.9L164.3 212.2L167.0 208.4L169.7 204.7L172.4 201.1L175.0 197.4L177.7 193.8L180.4 190.2L183.1 186.7L185.8 183.1L188.4 179.6L191.1 176.1L193.8 172.7L196.5 169.2L199.1 165.9L201.8 162.5L204.5 159.2L207.2 155.9L209.9 152.6L212.5 149.4L215.2 146.2L217.9 143.1L220.6 140.0L223.2 136.9L225.9 133.8L228.6 130.9L231.3 127.9L234.0 125.0L236.6 122.1L239.3 119.3L242.0 116.5L244.7 113.8L247.4 111.1L250.0 108.5L252.7 105.9L255.4 103.3L258.1 100.8L260.8 98.4L263.4 96.0L266.1 93.6L268.8 91.3L271.5 89.1L274.1 86.9L276.8 84.8L279.5 82.7L282.2 80.7L284.9 78.7L287.5 76.8L290.2 74.9L292.9 73.2L295.6 71.4L298.2 69.8L300.9 68.2L303.6 66.6L306.3 65.1L309.0 63.7L311.6 62.4L314.3 61.1L317.0 59.9L319.7 58.7L322.4 57.7L325.0 56.6L327.7 55.7L330.4 54.8L333.1 54.0L335.8 53.3L338.4 52.6L341.1 52.1L343.8 51.6L346.5 51.1L349.1 50.8L351.8 50.5L354.5 50.3L357.2 50.2L359.9 50.1L362.5 50.2L365.2 50.3L367.9 50.5L370.6 50.8L373.2 51.2L375.9 51.6L378.6 52.2L381.3 52.8L384.0 53.5L386.6 54.3L389.3 55.2L392.0 56.2" style="stroke:var(--fg);stroke-width:2.6;stroke-linejoin:round;fill:none"/><path d="M121.6 318.0L121.6 273.8L136.2 273.8L136.2 252.3L157.7 252.3L157.7 221.5L188.5 221.5L188.5 179.4L230.6 179.4L230.6 128.7L281.3 128.7L281.3 81.3L328.7 81.3L328.7 55.4L354.6 55.4L354.6 50.3L359.7 50.3" style="stroke:var(--accent);stroke-width:2;stroke-linejoin:round;fill:none"/><circle cx="121.6" cy="318.0" r="5" style="fill:var(--accent)"/><circle cx="359.9" cy="50.1" r="6" style="fill:var(--ok)"/><text x="121.6" y="340.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">0.110</text><text x="359.9" y="340.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><line x1="359.9" y1="58.1" x2="359.9" y2="318.0" style="stroke:var(--ok);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="84.0" y="56.1" font-size="16" text-anchor="end" style="fill:var(--ok)">1</text><line x1="92.0" y1="50.1" x2="351.9" y2="50.1" style="stroke:var(--ok);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="260.8" y="194.8" font-size="15" text-anchor="start" style="fill:var(--muted)">输出 = 输入</text><text x="104.1" y="103.7" font-size="15" text-anchor="start" style="fill:var(--fg)">新的数</text><text x="104.1" y="122.5" font-size="15" text-anchor="start" style="fill:var(--fg)">= 1.5<tspan font-style="italic">x</tspan> − 0.5<tspan font-style="italic">x</tspan>³</text>
</svg>
<figcaption>图 7　横轴是套之前，纵轴是套之后。从 0.110 往上走到曲线，得到新的数，再横走到虚线，拿它当下一次的输入。蓝色阶梯一路爬到绿点 1。</figcaption>
</figure>

另一个数 0.994 离 1 本来就近，一次就到了 1.000。

## 第九步：换成矩阵，两个方向一起被推

关键的一步来了。$x^3$ 是同一个数乘三次，那矩阵乘三次呢？把 $M$ 除以 9.055 之后的表记作 $X$，设它在 $(1,\ 1)$ 方向上的倍数是 $s$。乘一次，$(1,\ 1)$ 变成 $s$ 倍；结果还在同一个方向上，再乘一次变成 $s^2$ 倍，第三次变成 $s^3$ 倍。所以 $XXX$ 在这个方向上的倍数是 $s^3$，而

$$
1.5\,X - 0.5\,XXX
$$

在这个方向上的倍数是 $1.5s - 0.5s^3$，正是第八步的式子。$(1,\ -1)$ 方向一样。**对矩阵做一次，等于对每个方向的倍数各做一次，而我们根本没有去找这些方向。**

算一遍第一次。起点是 $5 / 9.055 = 0.5522$，$4 / 9.055 = 0.4417$：

$$
X = \begin{pmatrix} 0.5522 & 0.4417 \\ 0.4417 & 0.5522 \end{pmatrix}
$$

$XX$ 的左上角是第 1 行乘第 1 列，右上角是第 1 行乘第 2 列，另外两格对称：

$$
\begin{aligned}
&0.5522^2 + 0.4417^2 \\
&= 0.3049 + 0.1951 = 0.5000 \\[4pt]
&2 \times 0.5522 \times 0.4417 = 0.4878
\end{aligned}
$$

再乘一次 $X$，得到 $XXX$ 的两种格子：

$$
\begin{aligned}
&0.5000 \times 0.5522 + 0.4878 \times 0.4417 \\
&= 0.2761 + 0.2155 = 0.4916 \\[4pt]
&0.5000 \times 0.4417 + 0.4878 \times 0.5522 \\
&= 0.2209 + 0.2694 = 0.4902
\end{aligned}
$$

最后逐格算 $1.5X - 0.5XXX$：

$$
\begin{aligned}
1.5 \times 0.5522 - 0.5 \times 0.4916 &= 0.5825 \\
1.5 \times 0.4417 - 0.5 \times 0.4902 &= 0.4175
\end{aligned}
$$

量一下新表的倍数：$0.5825 + 0.4175 = 1.000$，$0.5825 - 0.4175 = 0.165$，和第八步逐个数算的完全一样。接着做到第 8 次，表自己就变成了单位矩阵：

| 次数 | $(1,\ 1)$ 的倍数 | $(1,\ -1)$ 的倍数 | 对角线 $p$ | 另外两格 $q$ |
| --- | --- | --- | --- | --- |
| 0 | 0.994 | 0.110 | 0.5522 | 0.4417 |
| 1 | 1.000 | 0.165 | 0.5825 | 0.4175 |
| 2 | 1.000 | 0.245 | 0.6226 | 0.3774 |
| 3 | 1.000 | 0.360 | 0.6802 | 0.3198 |
| 4 | 1.000 | 0.517 | 0.7586 | 0.2414 |
| 5 | 1.000 | 0.707 | 0.8533 | 0.1467 |
| 6 | 1.000 | 0.884 | 0.9418 | 0.0582 |
| 7 | 1.000 | 0.980 | 0.9902 | 0.0098 |
| 8 | 1.000 | 0.999 | 0.9997 | 0.0003 |

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="做 0、2、4、6、8 次之后的椭圆，越来越圆">
<text x="50.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">开始</text><circle cx="50.0" cy="76.0" r="38.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><path d="M71.0 59.2L72.4 57.4L73.6 55.8L74.6 54.4L75.5 53.1L76.1 51.9L76.6 51.0L76.8 50.2L76.9 49.7L76.7 49.3L76.3 49.1L75.8 49.2L75.0 49.4L74.1 49.9L72.9 50.5L71.6 51.4L70.2 52.4L68.6 53.6L66.8 55.0L64.9 56.6L62.9 58.3L60.8 60.1L58.6 62.0L56.3 64.1L54.0 66.2L51.7 68.4L49.4 70.7L47.0 73.0L44.7 75.4L42.4 77.7L40.2 80.0L38.1 82.3L36.0 84.6L34.1 86.8L32.3 88.9L30.6 90.9L29.0 92.8L27.6 94.6L26.4 96.2L25.4 97.6L24.5 98.9L23.9 100.1L23.4 101.0L23.2 101.8L23.1 102.3L23.3 102.7L23.7 102.9L24.2 102.8L25.0 102.6L25.9 102.1L27.1 101.5L28.4 100.6L29.8 99.6L31.4 98.4L33.2 97.0L35.1 95.4L37.1 93.7L39.2 91.9L41.4 90.0L43.7 87.9L46.0 85.8L48.3 83.6L50.6 81.3L53.0 79.0L55.3 76.6L57.6 74.3L59.8 72.0L61.9 69.7L64.0 67.4L65.9 65.2L67.7 63.1L69.4 61.1Z" style="stroke:var(--fg);stroke-width:2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><line x1="50.0" y1="76.0" x2="70.5" y2="55.5" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><path d="M76.7 49.3 L72.8 59.6 L66.4 53.2 z" style="fill:var(--warn)"/><line x1="50.0" y1="76.0" x2="51.3" y2="77.3" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><path d="M53.0 79.0 L50.2 77.9 L51.9 76.2 z" style="fill:var(--accent)"/><text x="50.0" y="140.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0.994</text><text x="50.0" y="162.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.110</text><text x="145.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2 次</text><circle cx="145.0" cy="76.0" r="38.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><path d="M168.7 61.7L169.8 59.7L170.8 57.8L171.6 56.0L172.1 54.4L172.5 53.0L172.7 51.8L172.6 50.7L172.3 49.8L171.9 49.1L171.2 48.7L170.3 48.4L169.2 48.3L168.0 48.5L166.6 48.9L165.0 49.4L163.2 50.2L161.3 51.2L159.3 52.3L157.2 53.7L155.0 55.2L152.7 56.9L150.4 58.7L148.0 60.6L145.6 62.7L143.2 64.8L140.8 67.1L138.4 69.4L136.1 71.8L133.8 74.2L131.7 76.6L129.6 79.0L127.7 81.4L125.9 83.7L124.2 86.0L122.7 88.2L121.3 90.3L120.2 92.3L119.2 94.2L118.4 96.0L117.9 97.6L117.5 99.0L117.3 100.2L117.4 101.3L117.7 102.2L118.1 102.9L118.8 103.3L119.7 103.6L120.8 103.7L122.0 103.5L123.4 103.1L125.0 102.6L126.8 101.8L128.7 100.8L130.7 99.7L132.8 98.3L135.0 96.8L137.3 95.1L139.6 93.3L142.0 91.4L144.4 89.3L146.8 87.2L149.2 84.9L151.6 82.6L153.9 80.2L156.2 77.8L158.3 75.4L160.4 73.0L162.3 70.6L164.1 68.3L165.8 66.0L167.3 63.8Z" style="stroke:var(--fg);stroke-width:2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><line x1="145.0" y1="76.0" x2="165.6" y2="55.4" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><path d="M171.9 49.1 L167.9 59.4 L161.6 53.1 z" style="fill:var(--warn)"/><line x1="145.0" y1="76.0" x2="147.9" y2="78.9" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><path d="M151.6 82.6 L145.5 80.3 L149.3 76.5 z" style="fill:var(--accent)"/><text x="145.0" y="140.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1.000</text><text x="145.0" y="162.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.245</text><text x="240.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">4 次</text><circle cx="240.0" cy="76.0" r="38.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><path d="M268.8 66.8L269.5 64.4L270.0 62.0L270.2 59.7L270.2 57.5L270.0 55.5L269.6 53.6L268.9 52.0L268.0 50.4L266.9 49.1L265.6 48.0L264.0 47.1L262.4 46.4L260.5 46.0L258.5 45.8L256.3 45.8L254.0 46.0L251.6 46.5L249.2 47.2L246.6 48.1L244.0 49.2L241.4 50.5L238.8 52.0L236.1 53.7L233.5 55.6L231.0 57.6L228.5 59.8L226.1 62.1L223.8 64.5L221.6 67.0L219.6 69.5L217.7 72.1L216.0 74.8L214.5 77.4L213.2 80.0L212.1 82.6L211.2 85.2L210.5 87.6L210.0 90.0L209.8 92.3L209.8 94.5L210.0 96.5L210.4 98.4L211.1 100.0L212.0 101.6L213.1 102.9L214.4 104.0L216.0 104.9L217.6 105.6L219.5 106.0L221.5 106.2L223.7 106.2L226.0 106.0L228.4 105.5L230.8 104.8L233.4 103.9L236.0 102.8L238.6 101.5L241.2 100.0L243.9 98.3L246.5 96.4L249.0 94.4L251.5 92.2L253.9 89.9L256.2 87.5L258.4 85.0L260.4 82.5L262.3 79.9L264.0 77.2L265.5 74.6L266.8 72.0L267.9 69.4Z" style="stroke:var(--fg);stroke-width:2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><line x1="240.0" y1="76.0" x2="260.6" y2="55.4" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><path d="M266.9 49.1 L262.9 59.4 L256.6 53.1 z" style="fill:var(--warn)"/><line x1="240.0" y1="76.0" x2="247.7" y2="83.7" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><path d="M253.9 89.9 L243.6 86.0 L250.0 79.6 z" style="fill:var(--accent)"/><text x="240.0" y="140.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1.000</text><text x="240.0" y="162.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.517</text><text x="335.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">6 次</text><circle cx="335.0" cy="76.0" r="38.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><path d="M370.8 73.8L370.8 70.7L370.6 67.6L370.1 64.6L369.4 61.7L368.4 58.9L367.1 56.2L365.6 53.7L363.8 51.3L361.9 49.1L359.7 47.2L357.3 45.4L354.8 43.9L352.1 42.6L349.3 41.6L346.4 40.9L343.4 40.4L340.3 40.2L337.2 40.2L334.1 40.5L331.0 41.1L327.9 42.0L324.8 43.1L321.9 44.5L319.0 46.1L316.3 48.0L313.7 50.0L311.3 52.3L309.0 54.7L307.0 57.3L305.1 60.0L303.5 62.9L302.1 65.8L301.0 68.9L300.1 72.0L299.5 75.1L299.2 78.2L299.2 81.3L299.4 84.4L299.9 87.4L300.6 90.3L301.6 93.1L302.9 95.8L304.4 98.3L306.2 100.7L308.1 102.9L310.3 104.8L312.7 106.6L315.2 108.1L317.9 109.4L320.7 110.4L323.6 111.1L326.6 111.6L329.7 111.8L332.8 111.8L335.9 111.5L339.0 110.9L342.1 110.0L345.2 108.9L348.1 107.5L351.0 105.9L353.7 104.0L356.3 102.0L358.7 99.7L361.0 97.3L363.0 94.7L364.9 92.0L366.5 89.1L367.9 86.2L369.0 83.1L369.9 80.0L370.5 76.9Z" style="stroke:var(--fg);stroke-width:2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><line x1="335.0" y1="76.0" x2="355.6" y2="55.4" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><path d="M361.9 49.1 L357.9 59.4 L351.6 53.1 z" style="fill:var(--warn)"/><line x1="335.0" y1="76.0" x2="352.5" y2="93.5" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><path d="M358.7 99.7 L348.5 95.8 L354.8 89.5 z" style="fill:var(--accent)"/><text x="335.0" y="140.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1.000</text><text x="335.0" y="162.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.884</text><text x="430.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">8 次</text><circle cx="430.0" cy="76.0" r="38.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><path d="M468.0 76.0L467.8 72.7L467.4 69.4L466.7 66.2L465.7 63.0L464.4 59.9L462.9 57.0L461.1 54.2L459.1 51.6L456.9 49.1L454.4 46.9L451.8 44.9L449.0 43.1L446.1 41.6L443.0 40.3L439.8 39.3L436.6 38.6L433.3 38.2L430.0 38.0L426.7 38.2L423.4 38.6L420.2 39.3L417.0 40.3L414.0 41.6L411.0 43.1L408.2 44.9L405.6 46.9L403.1 49.1L400.9 51.6L398.9 54.2L397.1 57.0L395.6 60.0L394.3 63.0L393.3 66.2L392.6 69.4L392.2 72.7L392.0 76.0L392.2 79.3L392.6 82.6L393.3 85.8L394.3 89.0L395.6 92.1L397.1 95.0L398.9 97.8L400.9 100.4L403.1 102.9L405.6 105.1L408.2 107.1L411.0 108.9L413.9 110.4L417.0 111.7L420.2 112.7L423.4 113.4L426.7 113.8L430.0 114.0L433.3 113.8L436.6 113.4L439.8 112.7L443.0 111.7L446.0 110.4L449.0 108.9L451.8 107.1L454.4 105.1L456.9 102.9L459.1 100.4L461.1 97.8L462.9 95.0L464.4 92.0L465.7 89.0L466.7 85.8L467.4 82.6L467.8 79.3Z" style="stroke:var(--fg);stroke-width:2;stroke-linejoin:round;fill:var(--fg);fill-opacity:.12"/><line x1="430.0" y1="76.0" x2="450.6" y2="55.4" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><path d="M456.9 49.1 L452.9 59.4 L446.6 53.1 z" style="fill:var(--warn)"/><line x1="430.0" y1="76.0" x2="450.6" y2="96.6" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><path d="M456.9 102.9 L446.6 98.9 L452.9 92.6 z" style="fill:var(--accent)"/><text x="430.0" y="140.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1.000</text><text x="430.0" y="162.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0.999</text>
</svg>
<figcaption>图 8　同一张更新表做了几次之后的样子，虚线圆的半径是 1。下面两行是两个方向的倍数：橙色一次就到 1，蓝色从 0.110 爬到 0.999。</figcaption>
</figure>

## 第十步：进去和出来的方向不一样时，中间要转置

$M$ 有个特殊之处：$(1,\ 1)$ 进去，出来还是 $(1,\ 1)$ 方向，所以能一直乘下去。一般的矩阵不是这样。把 $M$ 的第 2 行变号：

$$
N = \begin{pmatrix} 5 & 4 \\ -4 & -5 \end{pmatrix}
$$

乘 $(1,\ 1)$ 得 $(9,\ -9)$，倍数还是 9，但出来的方向变成了 $(1,\ -1)$。乘 $(1,\ -1)$ 得 $(1,\ 1)$，倍数是 1，方向也换了。

这时连乘三次 $N$ 就乱了：$(1,\ 1)$ 先放大 9 倍，到了 $(1,\ -1)$ 方向；第二次按 $(1,\ -1)$ 的倍数，只乘 1；第三次又乘 9。总共 81 倍，不是 $9^3 = 729$，两个方向的倍数串在了一起。

补救的办法是中间那次换成转置 $N^{\top}$，也就是行变成列：

$$
N^{\top} = \begin{pmatrix} 5 & -4 \\ 4 & -5 \end{pmatrix}
$$

拿它乘 $(1,\ -1)$，得 $(5 + 4,\ 4 + 5) = (9,\ 9)$：正好把 $N$ 送出去的箭头送回 $(1,\ 1)$ 方向，倍数同样是 9。任何矩阵在它那几个特别的方向上都是这样：$N$ 把箭头送到哪个方向、放大几倍，$N^{\top}$ 就从那个方向原路送回来、再放大同样多倍。所以 $N N^{\top} N$ 乘在 $(1,\ 1)$ 上，过去、回来、再过去，放大 $9 \times 9 \times 9 = 729$ 倍，没有串。

<figure class="fig">
<svg viewBox="0 0 480 166" role="img" aria-label="箭头依次经过 N、N 的转置、N，方向来回换，倍数每次乘 9">
<circle cx="56.0" cy="70.0" r="36.0" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="43.5" y1="82.5" x2="72.3" y2="53.7" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M78.5 47.5 L74.6 57.8 L68.2 51.4 z" style="fill:var(--warn)"/><text x="56.0" y="132.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(1, 1)</text><text x="56.0" y="154.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">送进去</text><line x1="97.0" y1="70.0" x2="128.2" y2="70.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M137.0 70.0 L127.0 74.5 L127.0 65.5 z" style="fill:var(--muted)"/><text x="117.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">N</tspan></text><circle cx="178.0" cy="70.0" r="36.0" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="165.5" y1="57.5" x2="194.3" y2="86.3" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M200.5 92.5 L190.2 88.6 L196.6 82.2 z" style="fill:var(--warn)"/><text x="178.0" y="132.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(1, −1)</text><text x="178.0" y="154.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">9 倍</text><line x1="219.0" y1="70.0" x2="250.2" y2="70.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M259.0 70.0 L249.0 74.5 L249.0 65.5 z" style="fill:var(--muted)"/><text x="239.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">N</tspan><tspan font-size="11" dy="-6">⊤</tspan></text><circle cx="300.0" cy="70.0" r="36.0" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="287.5" y1="82.5" x2="316.3" y2="53.7" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M322.5 47.5 L318.6 57.8 L312.2 51.4 z" style="fill:var(--warn)"/><text x="300.0" y="132.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(1, 1)</text><text x="300.0" y="154.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">81 倍</text><line x1="341.0" y1="70.0" x2="372.2" y2="70.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M381.0 70.0 L371.0 74.5 L371.0 65.5 z" style="fill:var(--muted)"/><text x="361.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">N</tspan></text><circle cx="422.0" cy="70.0" r="36.0" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><line x1="409.5" y1="57.5" x2="438.3" y2="86.3" style="stroke:var(--warn);stroke-width:3.4;fill:none"/><path d="M444.5 92.5 L434.2 88.6 L440.6 82.2 z" style="fill:var(--warn)"/><text x="422.0" y="132.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">(1, −1)</text><text x="422.0" y="154.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">729 倍</text>
</svg>
<figcaption>图 9　<i>N</i> 把 (1, 1) 变到 (1, −1) 方向，转置把它送回 (1, 1)，再乘 <i>N</i> 又过去。每一步都乘 9，最后正好是 9 的立方。箭头只画方向，倍数写在下面。</figcaption>
</figure>

于是一般的写法是：

$$
X \leftarrow 1.5\,X - 0.5\,X X^{\top} X
$$

$M$ 转置以后还是自己，所以第九步没有这个问题。矩阵不是方的也能用：$X$ 有 $m$ 行 $n$ 列，$XX^{\top}$ 就是 $m \times m$，再乘 $X$ 又是 $m \times n$，形状对得上。这时特别的方向有几个？等于短的那条边。比如 2 行 5 列，送进去的向量有 5 个互相垂直的方向可选，送出来的只有 2 个数，最多容得下 2 个互相垂直的方向，其余 3 个只能乘成 0。

<details class="pause"><summary>停一下：把 <i>N</i> 拉平，会得到什么表？</summary>

它要把 $(1,\ 1)$ 送到 $(1,\ -1)$ 方向，把 $(1,\ -1)$ 送到 $(1,\ 1)$ 方向，倍数都是 1。能做到的是

$$
\begin{pmatrix} 1 & 0 \\ 0 & -1 \end{pmatrix}
$$

验算：乘 $(1,\ 1)$ 得 $(1,\ -1)$，乘 $(1,\ -1)$ 得 $(1,\ 1)$，对了。拉平只改倍数，进去和出来的方向都不动。实验 01 点「第 2 行变号」就能看到它。

</details>

## 第十一步：更急的系数，几次就到

0.110 用了 8 次。真实的更新量可能更扁，比如最弱的方向只有最强的千分之一。小数字每次乘 1.5，从 0.001 爬到 0.78 就要 17 次（$1.5^{17} = 985$），到 0.99 要 19 次。训练时每走一步都要对每个矩阵做一遍，次数能少就少。

想快，就让小数字每次乘得更多。Muon 的作者多加了一项 $x^5$，再在「最后离 1 大致不超过三成」的前提下，把三个系数调到爬得最快：

$$
x \leftarrow 3.4445\,x - 4.7750\,x^3 + 2.0315\,x^5
$$

小数字每次乘 3.44，从 0.001 出发 6 次就够（$3.44^6 = 1657$）。我们的 0.110，第 1 次就到 0.3740，第 2 次到 1.0533。代价是停不准：

<figure class="fig">
<svg viewBox="0 0 480 250" role="img" aria-label="快系数让两个倍数两次就到 1 附近，然后来回跳，最后两次收拢">
<rect x="44.0" y="31.4" width="412.0" height="88.9" rx="0" style="fill:var(--ok)" opacity=".10"/><line x1="44.0" y1="224.0" x2="456.0" y2="224.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="75.9" x2="456.0" y2="75.9" style="stroke:var(--ok);stroke-width:1.4;stroke-dasharray:5 4;fill:none"/><text x="38.0" y="80.9" font-size="15" text-anchor="end" style="fill:var(--ok)">1</text><text x="38.0" y="229.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><path d="M44.0 207.6L85.2 199.6L126.4 187.7L167.6 170.6L208.8 147.4L250.0 119.3L291.2 93.1L332.4 78.7L373.6 75.9L414.8 75.9L456.0 75.9" style="stroke:var(--muted);stroke-width:2;stroke-linejoin:round;stroke-dasharray:3 4;fill:none"/><path d="M44.0 76.8L85.2 119.5L126.4 59.8L167.6 118.2L208.8 61.3L250.0 119.8L291.2 59.4L332.4 117.8L373.6 61.9L414.8 74.7L456.0 75.8" style="stroke:var(--warn);stroke-width:2.4;stroke-linejoin:round;fill:none"/><path d="M44.0 207.6L85.2 168.6L126.4 68.0L167.6 123.0L208.8 56.0L250.0 112.5L291.2 68.9L332.4 123.0L373.6 56.0L414.8 73.1L456.0 75.8" style="stroke:var(--accent);stroke-width:2.4;stroke-linejoin:round;fill:none"/><circle cx="44.0" cy="76.8" r="4" style="fill:var(--warn)"/><circle cx="85.2" cy="119.5" r="4" style="fill:var(--warn)"/><circle cx="126.4" cy="59.8" r="4" style="fill:var(--warn)"/><circle cx="167.6" cy="118.2" r="4" style="fill:var(--warn)"/><circle cx="208.8" cy="61.3" r="4" style="fill:var(--warn)"/><circle cx="250.0" cy="119.8" r="4" style="fill:var(--warn)"/><circle cx="291.2" cy="59.4" r="4" style="fill:var(--warn)"/><circle cx="332.4" cy="117.8" r="4" style="fill:var(--warn)"/><circle cx="373.6" cy="61.9" r="4" style="fill:var(--warn)"/><circle cx="414.8" cy="74.7" r="4" style="fill:var(--warn)"/><circle cx="456.0" cy="75.8" r="4" style="fill:var(--warn)"/><circle cx="44.0" cy="207.6" r="4" style="fill:var(--accent)"/><circle cx="85.2" cy="168.6" r="4" style="fill:var(--accent)"/><circle cx="126.4" cy="68.0" r="4" style="fill:var(--accent)"/><circle cx="167.6" cy="123.0" r="4" style="fill:var(--accent)"/><circle cx="208.8" cy="56.0" r="4" style="fill:var(--accent)"/><circle cx="250.0" cy="112.5" r="4" style="fill:var(--accent)"/><circle cx="291.2" cy="68.9" r="4" style="fill:var(--accent)"/><circle cx="332.4" cy="123.0" r="4" style="fill:var(--accent)"/><circle cx="373.6" cy="56.0" r="4" style="fill:var(--accent)"/><circle cx="414.8" cy="73.1" r="4" style="fill:var(--accent)"/><circle cx="456.0" cy="75.8" r="4" style="fill:var(--accent)"/><text x="44.0" y="244.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="126.4" y="244.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2</text><text x="208.8" y="244.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4</text><text x="291.2" y="244.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">6</text><text x="373.6" y="244.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><text x="456.0" y="244.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">10</text><text x="233.5" y="161.8" font-size="15" text-anchor="start" style="fill:var(--muted)">慢系数从 0.110 出发</text><text x="60.5" y="220.3" font-size="15" text-anchor="start" style="fill:var(--accent)">从 0.110 出发</text><text x="48.1" y="47.7" font-size="15" text-anchor="start" style="fill:var(--warn)">从 0.994 出发</text><line x1="373.6" y1="224.0" x2="373.6" y2="132.1" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><text x="377.7" y="206.2" font-size="15" text-anchor="start" style="fill:var(--muted)">最后 2 次收尾</text>
</svg>
<figcaption>图 10　横轴是做了几次。快系数（实线）两次就到 1 附近，然后在绿色带子（0.7 到 1.3）附近来回跳；最后两次换系数，收到 1 上。灰色虚线是第八步的慢系数。</figcaption>
</figure>

两个数到了 1 附近以后，在 0.682 到 1.134 之间来回跳，不会停在 1 上。作者试下来，偏离 1 三成左右，训练损失也不受影响，所以原版 Muon 就用它做 5 次收工。刚才那个 0.001 的方向，5 次只抬到 0.47，不过他们试下来也够用。GLM-4.5 也是 5 次。DeepSeek-V4 做 10 次：前 8 次用上面的快系数，最后 2 次换成 $2x - 1.5x^3 + 0.5x^5$，把 1.134 收到 1.018，再收到 1.000。

该做几次，各家的结论不一样。Moonlight 比较过，10 次比 5 次拉得准，模型却没有更好，为了省运算就取 5 次。Qwen3.8-Next 做 8 次，报告说这样比次数少时拉得更准，压力测试里梯度突然变大的情况也更少、更轻；英伟达的实验（第十七步表里的 Khona 等）做 16 次。这两家用的也不是上面那组固定的系数，而是给每一次单独算系数，让规定的次数之内拉得最准。

换成矩阵，$x^5$ 对应 $XX^{\top}XX^{\top}X$，道理和第十步一样：多一个来回。

## 第十二步：拼成完整的一步

完整的 Muon 还要补三样东西。

**先攒动量，再拉平。** 每步只看一小批数据，单步的梯度很抖。和 Momentum 一样，先把历次的更新量攒起来，记作 $V$，旧的留下 0.95，再对 $V$ 拉平。Muon 这个名字就是这么来的：MomentUm Orthogonalized by Newton-Schulz。Orthogonalize（正交化）是「把倍数都变成 1」的数学说法，Newton–Schulz 是第八步那类迭代式的名字。

**再按矩阵的大小缩放。** 这一条来自月之暗面的 Moonlight 报告。倍数都是 1 的矩阵，每个格子有多大？用第八步的规律：$n \times n$ 的矩阵有 $n$ 个方向，倍数的平方和是 $n$，所以 $n^2$ 个格子的平方和也是 $n$，平均每格的平方是 $n / n^2 = 1/n$，每格大约 $1/\sqrt{n}$。拿 $O$ 验算：四格的平方和是 $1 + 0 + 0 + 1 = 2$，平均 0.5，开根号得 0.707，正是 $1/\sqrt{2}$。

矩阵越大，每格动得越少：4096 × 4096 时，每格只有 $1/64 = 0.0156$。而 Adam 每个数每步大约都挪一个 $\eta$（那份报告实测平均是 0.2 到 0.4 个，因为各步的正负会抵消一部分）。乘上 $0.2\sqrt{n}$，每格就挪 0.2 个 $\eta$ 左右，和 AdamW 差不多，两种优化器可以共用同一个学习率。矩阵不是方的时，$n$ 取长的那条边。

**最后加上权重衰减。** 就是过拟合那一讲里每步把权重缩小一点点的动作。Moonlight 的实验里，不加它，有些权重会越长越大，训练久了反而吃亏。

合起来，对每一个权重矩阵 $W$，每步做三件事：

$$
\begin{aligned}
V &\leftarrow 0.95\,V - \nabla_W L \\[2pt]
O &= \text{拉平}\!\left(\frac{V}{\lVert V \rVert}\right) \\[2pt]
W &\leftarrow W + \eta\left(0.2\sqrt{n}\;O - \lambda W\right)
\end{aligned}
$$

$\nabla_W L$ 是 $W$ 的梯度，$-\nabla_W L$ 就是前面一直在用的更新量；$\lambda$ 是权重衰减的强度，公开报告里常用 0.1。优化器要记住的只有 $V$ 一份，而 Adam 要记 $m$ 和 $v$ 两份。

<details class="pause"><summary>停一下：一个 4096 × 14336 的 MLP 矩阵，拉平之后每格大约多大？乘上缩放以后呢？</summary>

方向的个数等于短的那条边，4096 个，所以平方和是 4096。格子有 $4096 \times 14336$ 个，平均每格的平方是

$$
\frac{4096}{4096 \times 14336} = \frac{1}{14336}
$$

开根号，每格约 $1/119.7 = 0.0084$。缩放用长边，$0.2 \times \sqrt{14336} = 0.2 \times 119.7 = 23.9$，乘上去是 $0.0084 \times 23.9 = 0.2$。和 4096 × 4096 的矩阵一样大。

</details>

## 第十三步：三种走法放在一起

回到小例子。三种走法都从 0 出发，学习率都是 0.1，先不加动量：

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="三种走法中两个方向学到的倍数随步数变化">
<text x="92.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">普通梯度下降</text><line x1="26.0" y1="182.0" x2="158.0" y2="182.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="26.0" y1="78.6" x2="158.0" y2="78.6" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4;fill:none"/><text x="20.0" y="83.6" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="20.0" y="187.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="26.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="92.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">16</text><text x="158.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">32</text><path d="M26.0 182.0L30.1 88.9L34.2 79.6L38.4 78.7L42.5 78.6L46.6 78.6L50.8 78.6L54.9 78.6L59.0 78.6L63.1 78.6L67.2 78.6L71.4 78.6L75.5 78.6L79.6 78.6L83.8 78.6L87.9 78.6L92.0 78.6L96.1 78.6L100.2 78.6L104.4 78.6L108.5 78.6L112.6 78.6L116.8 78.6L120.9 78.6L125.0 78.6L129.1 78.6L133.2 78.6L137.4 78.6L141.5 78.6L145.6 78.6L149.8 78.6L153.9 78.6L158.0 78.6" style="stroke:var(--warn);stroke-width:3.6;stroke-linejoin:round;fill:none"/><path d="M26.0 182.0L30.1 171.7L34.2 162.3L38.4 154.0L42.5 146.4L46.6 139.6L50.8 133.5L54.9 128.0L59.0 123.1L63.1 118.6L67.2 114.6L71.4 111.0L75.5 107.8L79.6 104.8L83.8 102.2L87.9 99.9L92.0 97.7L96.1 95.8L100.2 94.1L104.4 92.5L108.5 91.1L112.6 89.9L116.8 88.7L120.9 87.7L125.0 86.8L129.1 86.0L133.2 85.2L137.4 84.6L141.5 84.0L145.6 83.4L149.8 82.9L153.9 82.5L158.0 82.1" style="stroke:var(--accent);stroke-width:2;stroke-linejoin:round;fill:none"/><line x1="116.8" y1="182.0" x2="116.8" y2="93.0" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="111.8" y="173.7" font-size="14" text-anchor="end" style="fill:var(--fg)">第 22 步</text><text x="248.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">Adam</text><line x1="182.0" y1="182.0" x2="314.0" y2="182.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="182.0" y1="78.6" x2="314.0" y2="78.6" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4;fill:none"/><text x="176.0" y="83.6" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="176.0" y="187.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="182.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="248.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">16</text><text x="314.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">32</text><path d="M182.0 182.0L186.1 161.3L190.2 140.9L194.4 121.0L198.5 102.0L202.6 84.6L206.8 69.3L210.9 56.7L215.0 47.4L219.1 41.3L223.2 38.3L227.4 38.0L231.5 40.0L235.6 43.9L239.8 49.2L243.9 55.5L248.0 62.4L252.1 69.5L256.2 76.4L260.4 82.8L264.5 88.4L268.6 92.9L272.8 96.3L276.9 98.3L281.0 99.0L285.1 98.4L289.2 96.8L293.4 94.3L297.5 91.1L301.6 87.4L305.8 83.5L309.9 79.7L314.0 76.2" style="stroke:var(--warn);stroke-width:3.6;stroke-linejoin:round;fill:none"/><path d="M182.0 182.0L186.1 182.0L190.2 182.0L194.4 181.8L198.5 181.4L202.6 180.6L206.8 179.2L210.9 177.0L215.0 174.1L219.1 170.5L223.2 166.4L227.4 162.1L231.5 157.7L235.6 153.2L239.8 148.8L243.9 144.4L248.0 140.1L252.1 135.8L256.2 131.6L260.4 127.4L264.5 123.4L268.6 119.4L272.8 115.5L276.9 111.8L281.0 108.3L285.1 104.9L289.2 101.7L293.4 98.7L297.5 95.8L301.6 93.1L305.8 90.6L309.9 88.3L314.0 86.0" style="stroke:var(--accent);stroke-width:2;stroke-linejoin:round;fill:none"/><line x1="309.9" y1="182.0" x2="309.9" y2="93.0" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="304.9" y="173.7" font-size="14" text-anchor="end" style="fill:var(--fg)">第 31 步</text><text x="404.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Muon</text><line x1="338.0" y1="182.0" x2="470.0" y2="182.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="338.0" y1="78.6" x2="470.0" y2="78.6" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4;fill:none"/><text x="332.0" y="83.6" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="332.0" y="187.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="338.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="404.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">16</text><text x="470.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">32</text><path d="M338.0 182.0L342.1 171.7L346.2 161.3L350.4 151.0L354.5 140.6L358.6 130.3L362.8 119.9L366.9 109.6L371.0 99.2L375.1 88.9L379.2 78.5L383.4 88.9L387.5 78.6L391.6 68.2L395.8 78.6L399.9 68.2L404.0 78.6L408.1 88.9L412.2 78.6L416.4 68.2L420.5 78.6L424.6 68.2L428.8 78.6L432.9 88.9L437.0 78.6L441.1 88.9L445.2 78.6L449.4 68.2L453.5 78.6L457.6 88.9L461.8 78.6L465.9 88.9L470.0 78.6" style="stroke:var(--warn);stroke-width:3.6;stroke-linejoin:round;fill:none"/><path d="M338.0 182.0L342.1 171.7L346.2 161.3L350.4 151.0L354.5 140.6L358.6 130.3L362.8 119.9L366.9 109.6L371.0 99.2L375.1 88.9L379.2 78.5L383.4 88.9L387.5 78.5L391.6 88.9L395.8 78.5L399.9 88.9L404.0 78.5L408.1 88.9L412.2 78.5L416.4 88.9L420.5 78.5L424.6 88.9L428.8 78.5L432.9 88.9L437.0 78.5L441.1 88.9L445.2 78.5L449.4 88.9L453.5 78.5L457.6 88.9L461.8 78.5L465.9 88.9L470.0 78.5" style="stroke:var(--accent);stroke-width:2;stroke-linejoin:round;fill:none"/><line x1="375.1" y1="182.0" x2="375.1" y2="93.0" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="380.1" y="173.7" font-size="14" text-anchor="start" style="fill:var(--fg)">第 9 步</text>
</svg>
<figcaption>图 11　三种走法，学习率都是 0.1，不另加动量。橙线是方向 (1, 1)，蓝线是方向 (1, −1)，竖虚线标出两条线第一次都到九成的那一步。Muon 的两条线重合着往上走，到 1 之后来回跳。</figcaption>
</figure>

普通梯度下降两条线分得很开；Adam 先冲橙线，蓝线过了几步才动身；Muon 两条线重合着走。要看的就是两条线分不分开。步数本身不用当真：同一个 0.1，在三种走法里含义不同（普通梯度下降换成 0.2 就只要 11 步），这个例子又挑得很整齐。

也看 Muon 的后半段：第 10 步到了 1，它没有停，而是在 1 上下来回跳 0.1。第 10 步时离正确答案不到千分之一，更新量已经很小，可是再小的更新量，拉平以后又是 1，还是走满一个 $\eta$。Adam 也有这个脾气：梯度的大小被约掉了，步子不会自己变小。所以用 Muon 训练，学习率最后同样必须降下来（怎么降，下一讲会算）。

再看一个稍大的例子。实验 05 在页面里真的训练一个 16 → 24 → 24 → 8 的小网络，输入 16 个方向的强弱差 16 倍，每种优化器试 6 档学习率，只比各自最好的一档。三组随机数的结果：

| 优化器 | 训练 200 步后的误差 | 更新量里，超过最大倍数一半的方向 |
| --- | --- | --- |
| 带动量的 SGD | 7.9% 到 10.0% | 1 到 4 个（共 24 个） |
| Adam | 7.5% 到 9.7% | 1 到 4 个 |
| Muon | 5.0% 到 5.8% | 22 到 24 个 |

误差是在全部 512 条训练数据上算的，以答案的方差为 100%；最后一列只看其中一组随机数，在训练途中每隔 10 步数一次中间那个 24 × 24 的矩阵。SGD 和 Adam 的更新量真的又扁又长，24 个方向里像样的只有几个。Adam 的误差是 Muon 的 1.5 到 1.7 倍。这是一个一千来个参数的小网络，这个倍数不能搬到大模型上，大模型的数字在最后一步。

## 第十四步：哪些参数不交给 Muon

Muon 只对「把一个向量变成另一个向量」的矩阵有意义，其余参数仍然用 AdamW：

- **一维的参数**：偏置，Norm 里的 $\gamma$。它们只是一串数，没有好几个方向可以拉平。
- **嵌入表和输出头。** 形状上是矩阵，但 Muon 的作者发现，它们用 AdamW 效果更好，这是试出来的。一种可能的解释是，表里的每一行对应一个 token，各管各的，没有共同的方向可拉。Qwen3.8-Next 的报告里，MoE 选专家的那个矩阵用 Muon 时，训练早期会不稳，也留给了 AdamW。报告给出的一种解释就是这个：每一行只给一个专家打分，彼此基本独立。

各家的界线不完全一样：DeepSeek-V4 和 Qwen3.8-Next 把输出头留给 AdamW，GLM-4.5 只排除了嵌入表、偏置和 Norm。

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="Llama-3-8B 的参数里，矩阵占 86.9%，嵌入表和输出头各占 6.5%">
<text x="158.0" y="30.0" font-size="16" text-anchor="end" style="fill:var(--fg)">注意力和 MLP 的矩阵</text><rect x="168.0" y="15.0" width="190.0" height="20.0" rx="3" style="fill:var(--ok)"/><text x="366.0" y="31.0" font-size="16" text-anchor="start" style="fill:var(--ok)">86.9%　Muon</text><text x="158.0" y="70.0" font-size="16" text-anchor="end" style="fill:var(--fg)">嵌入表</text><rect x="168.0" y="55.0" width="14.3" height="20.0" rx="3" style="fill:var(--fg)" opacity=".75"/><text x="190.3" y="71.0" font-size="16" text-anchor="start" style="fill:var(--fg)">6.5%　AdamW</text><text x="158.0" y="110.0" font-size="16" text-anchor="end" style="fill:var(--fg)">输出头</text><rect x="168.0" y="95.0" width="14.3" height="20.0" rx="3" style="fill:var(--fg)" opacity=".75"/><text x="190.3" y="111.0" font-size="16" text-anchor="start" style="fill:var(--fg)">6.5%　AdamW</text><text x="158.0" y="150.0" font-size="16" text-anchor="end" style="fill:var(--fg)">Norm 的 <tspan font-style="italic">γ</tspan></text><rect x="168.0" y="135.0" width="0.0" height="20.0" rx="3" style="fill:var(--fg)" opacity=".75"/><text x="176.0" y="151.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.003%　AdamW</text>
</svg>
<figcaption>图 12　按 Llama-3-8B 的公开形状算：如果用 Muon 训它，交给 Muon 的占 86.9%。（Llama 3 实际用的是 AdamW，这里只借它的形状。）</figcaption>
</figure>

算一笔账：注意力和 MLP 的矩阵一共 69.8 亿个参数，占 86.9%。所以说「换成了 Muon」，指的是绝大部分参数；说「不再只用 Adam」，是因为剩下的那些还在用。

## 第十五步：几个头要分开拉平

多头注意力那一讲说过，几个头的 $W_Q$ 是拼在一起存的。直接把拼好的大矩阵拿去拉平，会有一个问题。

用小例子看。头 1 的更新量就是 $M$，头 2 的方向和它一样，但力度只有十分之一。在 $(1,\ 1)$ 方向上，头 1 是 9，头 2 是 0.9。上下拼成 4 行 2 列，沿这个方向送进去一支长度为 1 的箭头，出来 4 个数：前 2 个来自头 1，长 9；后 2 个来自头 2，长 0.9。4 个数合起来的长度，要把两段的平方加起来再开根号，这就是整张表在这个方向上的倍数：

$$
\sqrt{9^2 + 0.9^2} = \sqrt{81.81} = 9.045
$$

拉平把合起来的 9.045 变成 1，也就是整体除以 9.045。头 1 分到 $9 / 9.045 = 0.995$，头 2 分到 $0.9 / 9.045 = 0.0995$，还是十分之一。拉平的是「两个头合起来」，两个头之间的悬殊原样留着。

<figure class="fig">
<svg viewBox="0 0 480 198" role="img" aria-label="两个头一起拉平时，小的头仍然小十倍；各自拉平时一样大">
<text x="80.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">拉平之前</text><line x1="10.0" y1="168.0" x2="150.0" y2="168.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="14.0" y="60.0" width="27.0" height="108.0" rx="3" style="fill:var(--warn)"/><text x="27.5" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">9</text><rect x="46.0" y="156.0" width="27.0" height="12.0" rx="3" style="fill:var(--accent)"/><text x="59.5" y="150.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><text x="44.0" y="189.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">头 1</text><rect x="86.0" y="157.2" width="27.0" height="10.8" rx="3" style="fill:var(--warn)"/><text x="99.5" y="151.2" font-size="14" text-anchor="middle" style="fill:var(--warn)">0.9</text><rect x="118.0" y="166.8" width="27.0" height="1.2" rx="3" style="fill:var(--accent)"/><text x="131.5" y="160.8" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.1</text><text x="116.0" y="189.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">头 2</text><text x="240.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">一起拉平</text><line x1="170.0" y1="168.0" x2="310.0" y2="168.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="174.0" y="60.5" width="27.0" height="107.5" rx="3" style="fill:var(--warn)"/><rect x="206.0" y="60.5" width="27.0" height="107.5" rx="3" style="fill:var(--accent)"/><text x="203.5" y="53.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">各 0.995</text><text x="204.0" y="189.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">头 1</text><rect x="246.0" y="157.3" width="27.0" height="10.7" rx="3" style="fill:var(--warn)"/><rect x="278.0" y="157.3" width="27.0" height="10.7" rx="3" style="fill:var(--accent)"/><text x="275.5" y="150.3" font-size="14" text-anchor="middle" style="fill:var(--fg)">各 0.0995</text><text x="276.0" y="189.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">头 2</text><text x="400.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">各自拉平</text><line x1="330.0" y1="168.0" x2="470.0" y2="168.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="334.0" y="60.0" width="27.0" height="108.0" rx="3" style="fill:var(--warn)"/><rect x="366.0" y="60.0" width="27.0" height="108.0" rx="3" style="fill:var(--accent)"/><text x="363.5" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">各 1</text><text x="364.0" y="189.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">头 1</text><rect x="406.0" y="60.0" width="27.0" height="108.0" rx="3" style="fill:var(--warn)"/><rect x="438.0" y="60.0" width="27.0" height="108.0" rx="3" style="fill:var(--accent)"/><text x="435.5" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">各 1</text><text x="436.0" y="189.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">头 2</text>
</svg>
<figcaption>图 13　橙柱是方向 (1, 1)，蓝柱是方向 (1, −1)。中间：4 行一起拉平，头 2 还是只有头 1 的十分之一。右边：每个头各自拉平，两个头一样大。</figcaption>
</figure>

解决办法是按头切开，每个头自己拉平。GLM-5 叫它 Muon Split，Kimi K3 叫 Per-Head Muon，Qwen3.8-Next 也是按头切的。GLM-5 的报告里，MLA（KV Cache 那一讲里 DeepSeek 压缩 K、V 的办法）配上 Muon，效果比不过 8 组 K、V 的 GQA，按头切开以后就追平了。

## 第十六步：注意力分数越长越大，要加一道上限

Kimi K2 的团队放大规模时碰到一件麻烦事：训练一个 530 亿参数的中等模型，注意力分数很快超过 1000。注意力那一讲讲过，分数差得太大，softmax 会把份额几乎全给一个 token；分数再往上冲，训练往往会不稳，损失突然跳高，偶尔还会发散。在他们的实验里，换成 AdamW 就没这么频繁。

为什么 Muon 更容易这样，报告给的是一个猜测：Muon 每步在所有方向上都用同样的力，$W_Q$、$W_K$ 的某个倍数更容易一步一步累加上去；而分数是 $q$ 和 $k$ 的点积，两张表一起变大，分数就按乘积往上涨。

K2 的办法叫 **QK-Clip**：每次更新之后，看每个头最大的分数 $S$，如果超过 100，就把这个头的 $W_Q$ 和 $W_K$ 各乘

$$
\sqrt{\frac{100}{S}}
$$

比如 $S = 400$（示意），这个数是 $\sqrt{0.25} = 0.5$。$q$ 减半，$k$ 减半，分数变成 $400 \times 0.5 \times 0.5 = 100$，正好压回上限。K2 用这个办法训完了 15.5 万亿个 token，没有一次损失突跳；前 7 万步里有 12.7% 的头触发过，之后就不再需要。

别的模型走了别的路。DeepSeek-V4 在算分数之前，先给 $q$ 和 $k$ 做一次 RMSNorm，长度被固定住，分数就涨不上去。GLM-5 按头拉平之后，分数一直稳定，没有再加上限。

## 第十七步：省了多少，多花了多少

**省了多少。** 公开的数字差得不小：

| 出处 | 比了什么 | 结果 |
| --- | --- | --- |
| Moonlight（2025） | 4 亿到 15 亿参数，5 个规模 | 达到同样的损失，Muon 约需 AdamW 52% 的运算量 |
| Wen 等（2025） | 1 亿到 12 亿参数，两边都仔细调过 | Muon 这一类优化器，速度最高是 AdamW 的 1.4 倍，到 12 亿参数只剩 1.1 倍 |
| Khona 等（2026） | 300 亿和 720 亿参数的 MoE，1 万亿到 3 万亿个 token | 批一样大时，Muon 的损失更低；批越放越大（最多 1 亿个 token），AdamW 变差，Muon 保持得住 |

Wen 等人的解释是：很多论文里的 AdamW 没有调好，和它比，新方法当然显得快。所以「快一倍」不能当成定论。Kimi K2、GLM-4.5、DeepSeek-V4 的报告都说 Muon 收敛更快或更省数据，但没有给出在自己那个规模上的完整对照。

**多花了多少运算。** 只数乘法，照反向传播那一讲的数法：每个权重、每个 token，前向 1 次、反向 2 次。一个 $n \times n$ 的矩阵，一批 $B$ 个 token，共 $3n^2 B$ 次。拉平一次要做 3 次 $n \times n$ 的矩阵乘法（$XX^{\top}$ 一次，它自己再乘自己一次，最后乘 $X$ 一次），每次 $n^3$ 次乘法，做 5 次就是 $15n^3$。两者相除：

$$
\frac{15\,n^3}{3\,n^2 B} = \frac{5n}{B}
$$

按 Llama 3 405B 的规模算（它实际用的是 AdamW，这里只借尺寸），$n = 16384$，$B$ 是 1600 万：

$$
\frac{5 \times 16384}{16{,}000{,}000} = 0.51\%
$$

一批里的 token 比 $n$ 多得多，这点运算摊下来几乎看不见。

这是稠密模型的账，每个矩阵都要过整批 token。MoE 的专家矩阵不一样：MoE 那一讲说过，每个 token 只送给少数几个专家，所以经过**一个专家**的 token 少得多，分母变小，比例就变大。拿 DeepSeek-V4-Pro 的公开尺寸估一次。它的一批最大是 9440 万个 token，384 个专家里每个 token 选 6 个，平均下来，一个专家分到

$$
94{,}400{,}000 \times \frac{6}{384} = 1{,}475{,}000 \text{ 个}
$$

专家的矩阵是 3072 × 7168，不是方的。$XX^{\top}$ 是 3072 × 3072，每格 7168 次乘法；它自己乘自己，每格 3072 次；最后乘 $X$，得到 3072 × 7168，每格 3072 次。三次加起来是 $2 \times 3072^2 \times 7168 + 3072^3 \approx 1.64 \times 10^{11}$ 次。DeepSeek-V4 做 10 次，就是 $1.64 \times 10^{12}$ 次。训练这个矩阵，每个权重、每个 token 还是 3 次乘法：

$$
\begin{aligned}
&3 \times 3072 \times 7168 \times 1{,}475{,}000 \\
&\approx 9.74 \times 10^{13} \text{ 次}
\end{aligned}
$$

相除约 1.7%，是上面 0.51% 的三倍多。专家分得越细、批越小、迭代次数越多，这个比例越高。

运算量之外看时间，Moonlight（它也是 MoE）的报告说，优化器多花的时间一般是前向加反向的 1% 到 3%。

真正的麻烦在搬数据。Adam 每个数各算各的，矩阵切成几份放在不同的卡上也没关系；Muon 要拿到整张矩阵才能拉平，得先从各张卡上收齐。DeepSeek-V4、GLM-5、Kimi K3 的报告都专门讲了矩阵怎么分给各张卡、怎么少搬一点。

**省下的显存。** 优化器状态从两份变成一份，每份每个参数 4 字节。照第十四步那 69.8 亿个参数算，省下 27.9 GB（训练时每个参数要占多少字节，分布式训练那一讲会从头算）。

所以标题的答案是：Adam 给每个数单独调步长，看不见整张矩阵在哪些方向上推得太轻；Muon 用几次矩阵乘法把各个方向拉齐。多花的运算，稠密的大模型不到 1%，MoE 的专家矩阵要高一些；省下的训练量，公开的数字从约一成到近一半，看和谁比、在多大规模上比。它管不了的那些参数，还是归 AdamW。

## 实验里讲了什么

1. **一张更新表，把一圈箭头拉成什么形状。** 拖 $M$ 的四个数，看同样两个方向在 $M$、Adam 第一步、Muon 里各放大几倍；顺便核对第八步的平方和规律。
2. **一个数，反复套同一个式子。** 拖起点，看几次到 1；起点超过 1.732 和 2.236 时各出什么事；换成快系数，看它怎么停不准。
3. **同一个式子换成矩阵。** 一张是本文的 2 × 2，一张是 16 × 16 的 16 个倍数，看它们在每次迭代后怎么一起挤到 1 附近。
4. **三种走法，学同一张权重。** 图 11 的可拖动版：改两个方向的力度比、各自的学习率、动量、学习率怎么降。
5. **真的训练一个小网络。** 比较三种优化器，每种扫 6 档学习率；再看训练途中的更新量是不是真的又扁又长。
6. **几个头要不要分开拉平。** 拖头 2 的大小、换它主要推的方向，比较一起拉平和各自拉平。

## 和前后两讲的关系

梯度下降那一讲留了一句话：新的大模型改用 Muon，「让它在各个方向上差不多大」，它指的是一张矩阵的更新量。这一讲把这句话算了出来，用到了反向传播的外积，也接着 LayerNorm 说了下去：Norm 管的是每个向量有多长，Muon 管的是一整张更新表在各个方向上均不均匀。放大倍数在 LoRA 那一讲还会出现，那里关心的是反过来的事：改动只集中在少数几个方向上时，怎么用更少的数把它记下来。

到这里，训练的零件齐了：梯度怎么算、向量怎么保持一样长、拿到梯度以后怎么走。下一讲预训练把它们装在一起，看模型怎么从一大堆文字里学会说话。

## 延伸阅读

- Keller Jordan et al., [*Muon: An optimizer for hidden layers in neural networks*](https://kellerjordan.github.io/posts/muon/) (2024)，原始说明，快系数、5 次迭代和运算量的算法都出自这里
- Jingyuan Liu et al., [*Muon is Scalable for LLM Training*](https://arxiv.org/abs/2502.16982) (2025)，Moonlight，权重衰减、$0.2\sqrt{n}$ 和 52%
- Kimi Team, [*Kimi K2: Open Agentic Intelligence*](https://arxiv.org/abs/2507.20534) (2025)，第 2.1 节 QK-Clip，附录 E 是分数为什么更容易变大
- GLM-4.5 Team, [*GLM-4.5: Agentic, Reasoning, and Coding (ARC) Foundation Models*](https://arxiv.org/abs/2508.06471) (2025)
- GLM-5 Team, [*GLM-5: from Vibe Coding to Agentic Engineering*](https://arxiv.org/abs/2602.15763) (2026)，Muon Split
- DeepSeek-AI, [*DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence*](https://arxiv.org/abs/2606.19348) (2026)，第 2.4 节是 8 + 2 次迭代，第 4.2.2 节是批的大小；专家矩阵的尺寸出自 Hugging Face 上 DeepSeek-V4-Pro 的 `config.json`
- Kimi Team, [*Kimi K3: Open Frontier Intelligence*](https://arxiv.org/abs/2607.24653) (2026)，第 2.5 节 Per-Head Muon
- Zihan Qiu et al., [*On the Design of Qwen3.8-Next Architecture: Evaluation, Efficiency, and Training Stability*](https://arxiv.org/abs/2608.30320) (2026)，第 3.1 节，哪些参数用 Muon，为什么做 8 次
- Kaiyue Wen et al., [*Fantastic Pretraining Optimizers and Where to Find Them*](https://arxiv.org/abs/2509.02046) (2025)，十种优化器调好之后的对比
- Mikail Khona et al., [*SOAP, Muon, and Beyond: Pushing LLM Pretraining Scales*](https://arxiv.org/abs/2607.20548) (2026)，表 4 是 16 次迭代，第 3.1 节讲 MoE 的专家为什么分到的 token 少
