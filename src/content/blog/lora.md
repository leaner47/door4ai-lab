---
title: "LoRA 为什么省参数：微调只学一个低秩修正"
description: "全量微调 Llama-3-8B，光权重、梯度和优化器状态就要 128.5 GB。用一个 4 × 4 的小矩阵从头算：微调的梯度为什么每一行都是同一行的倍数，秩是什么，LoRA 的 B、A 怎么乘出修正量，第一步为什么只有 B 在动，秩给小了会卡在哪里，合并之后输出为什么不变；再换成真实尺寸，算参数、显存和 QLoRA。七个可交互实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["训练", "微调", "LoRA", "低秩", "QLoRA"]
lab: /labs/lora/
series: ai-mastery
order: 40
---

<!-- 本文由 labs-src/lora/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

微调是在预训练好的权重上改一点点。**LoRA**（Low-Rank Adaptation，低秩适配）把原来的权重矩阵 $W$ 冻住不动，只学一个修正量 $\Delta W$；而且不去学 $\Delta W$ 里的每一个数，只学两个瘦长的小矩阵 $B$ 和 $A$，修正量由它们乘出来：

$$
W' = W + \Delta W = W + BA
$$

$W$ 有 $d$ 行 $k$ 列，共 $d \times k$ 个数。$r$ 是自己选的一个小数目，比如 8。$B$ 是 $d$ 行 $r$ 列，$A$ 是 $r$ 行 $k$ 列，合起来只有 $r \times (d + k)$ 个数。$d = k = 4096$、$r = 8$ 时，是 16,777,216 对 65,536，后者只有前者的 0.39%。训完还能把 $BA$ 加回 $W$，推理时和原来一样快。

代价是 $\Delta W$ 不能想改成什么样就改成什么样，它的「秩」不能超过 $r$。下面用一个 4 × 4 的矩阵，把秩是什么、$B$ 和 $A$ 怎么训、什么时候够用，一步步算出来。

## 第一步：一层现在的输出，和想要的输出

预训练好的模型只会接着往下写。要让它按指令回答、说某个行业的话、按固定格式输出，就得再拿一小批数据接着训，这叫**微调**（fine-tuning）。

模型的参数绝大部分都在矩阵里。注意力的 $W_Q$、$W_K$、$W_V$、$W_O$，MLP 的三个矩阵，做的都是同一件事：输入一个向量 $x$，乘上矩阵，得到输出 $h = Wx$。所以看懂一个矩阵怎么微调，就够了。取一个能手算的例子（示意数字），$W$ 有 4 行 4 列，$x$ 有 4 个数：

$$
W = \begin{pmatrix} 1 & 0 & 2 & 0 \\ 0 & 1 & 0 & 1 \\ 1 & 1 & 0 & 0 \\ 0 & 0 & 1 & 2 \end{pmatrix} \qquad x = \begin{pmatrix} 1 \\ 2 \\ -1 \\ 2 \end{pmatrix}
$$

$W$ 的每一行和 $x$ 做一次点积：

$$
\begin{aligned}
h_1 &= 1 \times 1 + 2 \times (-1) = -1 \\
h_2 &= 1 \times 2 + 1 \times 2 = 4 \\
h_3 &= 1 \times 1 + 1 \times 2 = 3 \\
h_4 &= 1 \times (-1) + 2 \times 2 = 3
\end{aligned}
$$

（乘 0 的项没有写出来。）现在的输出是 $h = (-1,\ 4,\ 3,\ 3)$。假设新数据说，这一层最好输出 $t = (0,\ 2,\ 2,\ 4)$。两者相减，就是差多少，记作 $\delta$：

$$
\delta = h - t = (-1,\ 2,\ 1,\ -1)
$$

第 1 个数低了 1，第 2 个数高了 2，第 3 个高了 1，第 4 个低了 1。损失和反向传播那一讲用同一种，差的平方加起来，乘 $\frac12$：

$$
L = \tfrac12 \times (1 + 4 + 1 + 1) = 3.5
$$

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="4 行 4 列的 W 乘 x 得到输出 h，和目标 t 相减得到差">
<text x="88.0" y="26.0" font-size="16" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">W</tspan></text><rect x="9.0" y="41.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="28.0" y="65.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="49.0" y="41.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="68.0" y="65.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="89.0" y="41.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.40"/><text x="108.0" y="65.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="129.0" y="41.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="148.0" y="65.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="9.0" y="81.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="28.0" y="105.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="49.0" y="81.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="68.0" y="105.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="89.0" y="81.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="108.0" y="105.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="129.0" y="81.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="148.0" y="105.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="9.0" y="121.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="28.0" y="145.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="49.0" y="121.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="68.0" y="145.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="89.0" y="121.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="108.0" y="145.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="129.0" y="121.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="148.0" y="145.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="9.0" y="161.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="28.0" y="185.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="49.0" y="161.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="68.0" y="185.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="89.0" y="161.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="108.0" y="185.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="129.0" y="161.0" width="38.0" height="38.0" rx="3" style="fill:var(--warn);fill-opacity:0.40"/><text x="148.0" y="185.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="184.0" y="126.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">×</text><text x="220.0" y="26.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><rect x="201.0" y="41.0" width="38.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.23"/><text x="220.0" y="65.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="201.0" y="81.0" width="38.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="220.0" y="105.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="201.0" y="121.0" width="38.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.23"/><text x="220.0" y="145.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="201.0" y="161.0" width="38.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="220.0" y="185.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="256.0" y="126.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">=</text><text x="294.0" y="26.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan>输出 </tspan><tspan font-style="italic">h</tspan></text><rect x="273.0" y="41.0" width="42.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.15"/><text x="294.0" y="65.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="273.0" y="81.0" width="42.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="294.0" y="105.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="273.0" y="121.0" width="42.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.32"/><text x="294.0" y="145.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="273.0" y="161.0" width="42.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.32"/><text x="294.0" y="185.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><text x="368.0" y="26.0" font-size="16" text-anchor="middle" style="fill:var(--fg)"><tspan>目标 </tspan><tspan font-style="italic">t</tspan></text><rect x="347.0" y="41.0" width="42.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.06"/><text x="368.0" y="65.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="347.0" y="81.0" width="42.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.23"/><text x="368.0" y="105.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="347.0" y="121.0" width="42.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.23"/><text x="368.0" y="145.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="347.0" y="161.0" width="42.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="368.0" y="185.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><text x="444.0" y="26.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan>差 </tspan><tspan font-style="italic">δ</tspan></text><rect x="421.0" y="41.0" width="46.0" height="38.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="444.0" y="65.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="421.0" y="81.0" width="46.0" height="38.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="444.0" y="105.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="421.0" y="121.0" width="46.0" height="38.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="444.0" y="145.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="421.0" y="161.0" width="46.0" height="38.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="444.0" y="185.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text>
</svg>
<figcaption>图 1　一层做的事。橙色是预训练好的 <i>W</i>，最右边绿色的一列是输出和目标的差，微调要把它变成 0。</figcaption>
</figure>

反向传播那一讲算过，这种损失对输出的梯度，正好就是「输出减答案」，也就是 $\delta$。所以 $\delta$ 有两个身份：它是差，也是这一层从后面收到的梯度。

真实模型里没有人直接告诉某一层该输出什么，$\delta$ 是从最后的损失一层层反向传回来的。但这一层拿到它之后要做的事完全一样。这里直接给出 $t$，是为了每一步都能算到底。

## 第二步：全量微调要改 16 个数，它们有个规律

最直接的做法是**全量微调**：所有参数都做梯度下降，$W$ 的 16 个数全都要动。

每个数该动多少？反向传播那一讲推出过：权重的梯度是一个外积，竖着的 $\delta$ 乘横着的 $x$。

$$
\frac{\partial L}{\partial W} = \delta\, x^{\top}
$$

第 $i$ 行第 $j$ 列就是 $\delta_i \times x_j$。比如第 2 行第 4 列是 $2 \times 2 = 4$。16 个都填上：

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="全量微调的梯度：左边一列是差，上边一行是 x，格子里是乘积，每一行都是 x 的倍数">
<text x="212.0" y="20.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><text x="36.0" y="156.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">δ</tspan></text><rect x="97.0" y="33.0" width="56.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.23"/><text x="125.0" y="51.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="155.0" y="33.0" width="56.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="183.0" y="51.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="213.0" y="33.0" width="56.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.23"/><text x="241.0" y="51.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="271.0" y="33.0" width="56.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="299.0" y="51.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="51.0" y="67.0" width="38.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="70.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="51.0" y="109.0" width="38.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="70.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="51.0" y="151.0" width="38.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="70.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="51.0" y="193.0" width="38.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="70.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="97.0" y="67.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="125.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="155.0" y="67.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="183.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="213.0" y="67.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="241.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="271.0" y="67.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="299.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="97.0" y="109.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="125.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="155.0" y="109.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="183.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="213.0" y="109.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="241.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="271.0" y="109.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="299.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="97.0" y="151.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="125.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="155.0" y="151.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="183.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="213.0" y="151.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="241.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="271.0" y="151.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="299.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="97.0" y="193.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="125.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="155.0" y="193.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="183.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="213.0" y="193.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="241.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="271.0" y="193.0" width="56.0" height="40.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="299.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><text x="342.0" y="92.5" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>= </tspan><tspan font-style="italic">x</tspan><tspan> 的 −1 倍</tspan></text><text x="342.0" y="134.5" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>= </tspan><tspan font-style="italic">x</tspan><tspan> 的 2 倍</tspan></text><text x="342.0" y="176.5" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>= </tspan><tspan font-style="italic">x</tspan><tspan> 的 1 倍</tspan></text><text x="342.0" y="218.5" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>= </tspan><tspan font-style="italic">x</tspan><tspan> 的 −1 倍</tspan></text>
</svg>
<figcaption>图 2　全量微调的梯度。每个格子 = 左边那个绿色的数 × 上边那个灰色的数。横着看，四行都是同一行 <i>x</i> 的倍数。</figcaption>
</figure>

横着看这张表。第 1 行 $(-1,\ -2,\ 1,\ -2)$ 是 $x$ 的 $-1$ 倍，第 2 行 $(2,\ 4,\ -2,\ 4)$ 是 $x$ 的 2 倍，第 3 行就是 $x$，第 4 行又是 $-1$ 倍。**每一行都是同一行 $x$ 的倍数**，倍数就是 $\delta$ 里对应的那个数。

更新的时候，$W$ 减去「学习率 × 这张表」。学习率只是把整张表再乘一个数，所以真正改到 $W$ 上的量，也是每一行都是 $x$ 的倍数。

## 第三步：秩 1，16 个格子只要 8 个数

每一行都是同一行的倍数，这样的矩阵叫**秩 1** 的矩阵。记下它不用 16 个数：记住那一行 $x$（4 个数），再记住 4 个倍数 $\delta$（4 个数），一共 8 个，随时能乘回来。

一般的矩阵没有这个规律。看 $W$ 的前两行，$(1,\ 0,\ 2,\ 0)$ 和 $(0,\ 1,\ 0,\ 1)$：第 1 行第 1 个数是 1，第 2 行第 1 个数是 0，要成倍数，倍数只能是 0；可第 2 行并不全是 0。所以 $W$ 没法用「一行数加 4 个倍数」记下来，16 个数都得留着。

$d$ 行 $k$ 列的矩阵有 $d \times k$ 个格子，秩 1 的只要 $d + k$ 个数。4 × 4 时是 16 对 8，省一半；4096 × 4096 时是 16,777,216 对 8,192，差 2048 倍。

<details class="pause"><summary>停一下：同一条样本再训一步，<i>x</i> 没变，差变成了 (−0.5, 1, 0.5, −0.5)。两步的梯度表加起来，秩是多少？</summary>

还是 1。第一张表的第 1 行是 $-1$ 倍的 $x$，第二张表的第 1 行是 $-0.5$ 倍的 $x$，加起来是 $-1.5$ 倍的 $x$。其他三行也一样，分别是 3 倍、1.5 倍、$-1.5$ 倍。

所以只要输入一直是这个 $x$，全量微调不管走多少步，攒下来的改动始终是秩 1。

</details>

## 第四步：秩 2，两张秩 1 的表加起来

再来一条样本。把刚才那条的 $x$、$\delta$ 记作 $x_1$、$\delta_1$，新的一条记作：

$$
x_2 = (0,\ 1,\ 1,\ 0) \qquad t_2 = (1,\ 1,\ 0,\ 0)
$$

和第一步一样，$W$ 的每一行和 $x_2$ 做点积，得到输出 $(2,\ 1,\ 1,\ 1)$，减去 $t_2$，差是 $\delta_2 = (1,\ 0,\ 1,\ 1)$。两条样本一起训时，梯度直接相加（反向传播那一讲：一个权重分头进了每条样本的损失，几条路相加）：

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="两条样本各自的梯度表相加">
<text x="76.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">第 1 条样本</text><rect x="9.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="25.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="43.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="59.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="77.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="93.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="111.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="127.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="9.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="25.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="43.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="59.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="77.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="93.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="111.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="127.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="9.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="25.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="43.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="59.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="77.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="93.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="111.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="127.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="9.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="25.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="43.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="59.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="77.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="93.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="111.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="127.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="8.0" y="108.0" width="136.0" height="34.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:2"/><text x="240.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">第 2 条样本</text><rect x="173.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="189.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="207.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="223.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="241.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="257.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="275.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="291.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="173.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="189.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="207.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="223.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="241.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="257.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="275.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="291.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="173.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="189.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="207.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="223.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="241.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="257.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="275.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="291.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="173.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="189.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="207.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="223.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="241.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="257.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="275.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="291.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="172.0" y="108.0" width="136.0" height="34.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:2"/><text x="404.0" y="24.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">加起来</text><rect x="337.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="353.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="371.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="387.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="405.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="421.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="439.0" y="41.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="455.0" y="62.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="337.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="353.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="371.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="387.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="405.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="421.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="439.0" y="75.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="455.0" y="96.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="337.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="353.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="371.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.32"/><text x="387.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="405.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="421.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="439.0" y="109.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="455.0" y="130.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="337.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="353.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="371.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.15"/><text x="387.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="405.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="421.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="439.0" y="143.0" width="32.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="455.0" y="164.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="336.0" y="108.0" width="136.0" height="34.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:2"/><text x="158.0" y="114.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">+</text><text x="322.0" y="114.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">=</text>
</svg>
<figcaption>图 3　两张秩 1 的表对应格子相加。看框住的第 3 行：(1, 2, −1, 2) + (0, 1, 1, 0) = (1, 3, 0, 2)。右边这张表的四行不再是同一行的倍数。</figcaption>
</figure>

右边这张表的第 1 行是 $(-1,\ -1,\ 2,\ -2)$，第 3 行是 $(1,\ 3,\ 0,\ 2)$，谁也不是谁的倍数，秩不再是 1。但它仍然很有规律：每一行都能用 $x_1$、$x_2$ 这两行拼出来。第 3 行是 $1$ 倍的 $x_1$ 加 $1$ 倍的 $x_2$，第 2 行是 $2$ 倍的 $x_1$ 加 $0$ 倍的 $x_2$。只用一行拼不出来，最少要两行，所以它的秩是 2。

这就是**秩**的意思：要拼出一个矩阵的每一行，最少需要几行。拼的办法是给每行乘上倍数，再加起来。

拼的过程正好是一次矩阵乘法。把两列 $\delta$ 并排放，得到 4 行 2 列的矩阵；把两行 $x$ 上下叠，得到 2 行 4 列的矩阵：

$$
\begin{aligned}
&\begin{pmatrix} -1 & 1 \\ 2 & 0 \\ 1 & 1 \\ -1 & 1 \end{pmatrix} \begin{pmatrix} 1 & 2 & -1 & 2 \\ 0 & 1 & 1 & 0 \end{pmatrix} \\[6pt]
&\quad = \begin{pmatrix} -1 & -1 & 2 & -2 \\ 2 & 4 & -2 & 4 \\ 1 & 3 & 0 & 2 \\ -1 & -1 & 2 & -2 \end{pmatrix}
\end{aligned}
$$

拿第 3 行第 2 列核对：左边矩阵的第 3 行是 $(1,\ 1)$，右边矩阵的第 2 列是 $(2,\ 1)$，点积是 $1 \times 2 + 1 \times 1 = 3$，和图 3 里一样。

推广到一般情况：**$d$ 行 $r$ 列的矩阵乘 $r$ 行 $k$ 列的矩阵，就是 $r$ 张秩 1 的表加起来**，第几张表就用左边的第几列、右边的第几行。加出来的矩阵，每一行都是右边那 $r$ 行拼成的，所以秩最多是 $r$。左边有 $d \times r$ 个数，右边有 $r \times k$ 个数，一共：

$$
d \times r + r \times k = r \times (d + k)
$$

<details class="pause"><summary>停一下：4 × 4 的矩阵用秩 2 来记，要几个数？4096 × 4096 的矩阵，<i>r</i> 到多大就不省了？</summary>

$2 \times (4 + 4) = 16$，和直接记 16 个格子一样多，一个也没省。

4096 × 4096 时，要省就得 $r \times 8192 < 4096 \times 4096$，两边除以 8192，得 $r < 2048$。LoRA 常用的 $r$ 是 8 到 64，离这条线很远。矩阵越大，低秩越划算。

</details>

## 第五步：LoRA 冻住 W，直接学 B 和 A

全量微调是先放开 16 个数随便改，改完一看，改动量很有规律。LoRA 反过来：一开始就规定改动量必须写成 $BA$，然后只训练 $B$ 和 $A$。$W$ 一个数都不动，叫**冻住**。

先看 $r = 1$。$A$ 是 1 行 4 列，$B$ 是 4 行 1 列。这一层的输出变成两路相加：

$$
h = Wx + B(Ax)
$$

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="输入 x 走两条路：上面乘冻住的 W，下面先乘 A 再乘 B，两路相加得到 h">
<rect x="8.0" y="104.0" width="52.0" height="40.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="34.0" y="130.0" font-size="18" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">x</tspan></text><text x="34.0" y="164.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4 个数</text><rect x="150.0" y="22.0" width="80.0" height="80.0" rx="6" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:2"/><text x="190.0" y="68.0" font-size="20" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">W</tspan></text><text x="244.0" y="40.0" font-size="15" text-anchor="start" style="fill:var(--warn)">冻住，一个数都不改</text><rect x="118.0" y="176.0" width="80.0" height="20.0" rx="4" style="fill:var(--accent);fill-opacity:0.28;stroke:var(--accent);stroke-width:2"/><text x="158.0" y="216.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">A</tspan><tspan>　1 × 4</tspan></text><rect x="300.0" y="146.0" width="20.0" height="80.0" rx="4" style="fill:var(--accent);fill-opacity:0.28;stroke:var(--accent);stroke-width:2"/><text x="334.0" y="220.0" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">B</tspan><tspan>　4 × 1</tspan></text><rect x="230.0" y="170.0" width="36.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="248.0" y="192.0" font-size="17" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">s</tspan></text><text x="248.0" y="220.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1 个数</text><line x1="60.0" y1="116.0" x2="139.0" y2="71.9" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M146.0 68.0 L140.0 76.0 L136.0 68.9 z" style="fill:var(--muted)"/><line x1="60.0" y1="134.0" x2="108.0" y2="176.7" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M114.0 182.0 L104.5 179.0 L109.9 172.9 z" style="fill:var(--accent)"/><line x1="198.0" y1="186.0" x2="219.0" y2="186.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M227.0 186.0 L217.9 190.1 L217.9 181.9 z" style="fill:var(--accent)"/><line x1="266.0" y1="186.0" x2="289.0" y2="186.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M297.0 186.0 L287.9 190.1 L287.9 181.9 z" style="fill:var(--accent)"/><circle cx="404" cy="124" r="15" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="404.0" y="130.0" font-size="20" text-anchor="middle" style="fill:var(--fg)">+</text><line x1="230.0" y1="62.0" x2="384.4" y2="110.6" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M392.0 113.0 L382.1 114.1 L384.5 106.4 z" style="fill:var(--warn)"/><line x1="320.0" y1="174.0" x2="385.0" y2="138.8" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M392.0 135.0 L385.9 142.9 L382.0 135.8 z" style="fill:var(--accent)"/><line x1="419.0" y1="124.0" x2="438.0" y2="124.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M446.0 124.0 L436.9 128.1 L436.9 119.9 z" style="fill:var(--fg)"/><text x="460.0" y="130.0" font-size="18" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan></text><text x="322.0" y="82.0" font-size="16" text-anchor="start" style="fill:var(--warn)"><tspan font-style="italic">Wx</tspan></text><text x="362.0" y="178.0" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">B</tspan><tspan>(</tspan><tspan font-style="italic">Ax</tspan><tspan>)</tspan></text>
</svg>
<figcaption>图 4　LoRA 的一层。上面一路是原来的 <i>W</i>；下面蓝色一路先把 4 个数压成 1 个数 <i>s</i>，再展开回 4 个数，加到输出上。</figcaption>
</figure>

括号的位置有讲究：先算 $Ax$。$A$ 只有一行，和 $x$ 做一次点积，得到 1 个数，记作 $s$；再拿 $B$ 的 4 个数各乘一遍 $s$，变回 4 个数。一共 $4 + 4 = 8$ 次乘法。要是先把 $BA$ 乘成 4 × 4 的大表，再去乘 $x$，就要 $16 + 16 = 32$ 次。所以训练时从来不用把 $\Delta W$ 真的写出来。

这两个矩阵的分工也能从图里看出来：$A$ 决定**看输入的什么**，把 $x$ 压成一个数；$B$ 决定**往输出的哪个方向改**，$s$ 越大，改得越多。

## 第六步：从哪里出发？A 随机，B 全零

训练总要有个起点。LoRA 论文的做法是：$A$ 取随机数，$B$ 全部取 0。我们随手取一组：

$$
A = (0.2,\ 0.5,\ -0.4,\ 0.2)
$$

$B$ 的 4 个数都是 0，所以 $BA$ 是一张全 0 的表，$h = Wx + 0$，输出还是 $(-1,\ 4,\ 3,\ 3)$，损失还是 3.5。微调从**原来那个模型**出发，一点点偏离它，而不是一上来就把它弄乱。

## 第七步：训练走 1 步，只有 B 在动

下面走一步梯度下降。先前向，算 $s$：

$$
\begin{aligned}
s &= 0.2 \times 1 + 0.5 \times 2 \\
&\quad + (-0.4) \times (-1) + 0.2 \times 2 \\
&= 0.2 + 1 + 0.4 + 0.4 = 2
\end{aligned}
$$

再反向。蓝色这条路是两次矩阵乘法接在一起：先 $s = Ax$，再乘 $B$。反向传播那一讲给过两个式子，每个矩阵照着用一遍就行：自己的梯度 = 上游梯度 × 输入的转置；交给前面的梯度 = 自己的转置 × 上游梯度。

**先退到 $B$。** 蓝路的结果直接加在输出上，它动多少，$h$ 就动多少，所以 $B$ 的上游梯度就是 $\delta$。$B$ 的输入是 $s = 2$：

$$
\begin{aligned}
\frac{\partial L}{\partial B} &= \delta \times s \\
&= (-1,\ 2,\ 1,\ -1) \times 2 \\
&= (-2,\ 4,\ 2,\ -2)
\end{aligned}
$$

**再把梯度往前交给 $s$。** 用 $B$ 的 4 个数和 $\delta$ 对应相乘再相加。$B$ 现在全是 0：

$$
\begin{aligned}
B^{\top}\delta &= 0 \times (-1) + 0 \times 2 \\
&\quad + 0 \times 1 + 0 \times (-1) = 0
\end{aligned}
$$

**最后退到 $A$。** 上游梯度是 0，输入是 $x$：

$$
\begin{aligned}
\frac{\partial L}{\partial A} &= (B^{\top}\delta)\, x^{\top} \\
&= 0 \times (1,\ 2,\ -1,\ 2) \\
&= (0,\ 0,\ 0,\ 0)
\end{aligned}
$$

$B$ 是 0，梯度走到它这里就断了，$A$ 什么也收不到。

<figure class="fig">
<svg viewBox="0 0 480 216" role="img" aria-label="第一步：B 的梯度不是零，A 的梯度是零">
<text x="35.0" y="52.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">起点</text><rect x="9.0" y="65.0" width="52.0" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.06"/><text x="35.0" y="87.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="9.0" y="101.0" width="52.0" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.06"/><text x="35.0" y="123.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="9.0" y="137.0" width="52.0" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.06"/><text x="35.0" y="159.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="9.0" y="173.0" width="52.0" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.06"/><text x="35.0" y="195.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><text x="101.0" y="52.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">梯度</text><rect x="75.0" y="65.0" width="52.0" height="34.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="101.0" y="87.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><rect x="75.0" y="101.0" width="52.0" height="34.0" rx="3" style="fill:var(--ok);fill-opacity:0.40"/><text x="101.0" y="123.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="75.0" y="137.0" width="52.0" height="34.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="101.0" y="159.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="75.0" y="173.0" width="52.0" height="34.0" rx="3" style="fill:var(--ok);fill-opacity:0.23"/><text x="101.0" y="195.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−2</text><text x="167.0" y="52.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">走一步</text><rect x="141.0" y="65.0" width="52.0" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="167.0" y="87.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="141.0" y="101.0" width="52.0" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.40"/><text x="167.0" y="123.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.4</text><rect x="141.0" y="137.0" width="52.0" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="167.0" y="159.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.2</text><rect x="141.0" y="173.0" width="52.0" height="34.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="167.0" y="195.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="101.0" y="24.0" font-size="18" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">B</tspan></text><text x="354.0" y="24.0" font-size="18" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">A</tspan></text><text x="246.0" y="56.0" font-size="15" text-anchor="start" style="fill:var(--muted)">起点</text><rect x="247.0" y="63.0" width="52.0" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="273.0" y="83.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="301.0" y="63.0" width="52.0" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.40"/><text x="327.0" y="83.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="355.0" y="63.0" width="52.0" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.33"/><text x="381.0" y="83.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.4</text><rect x="409.0" y="63.0" width="52.0" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="435.0" y="83.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="246.0" y="110.0" font-size="15" text-anchor="start" style="fill:var(--ok)">梯度：全是 0</text><rect x="247.0" y="117.0" width="52.0" height="30.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="273.0" y="137.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="301.0" y="117.0" width="52.0" height="30.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="327.0" y="137.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="355.0" y="117.0" width="52.0" height="30.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="381.0" y="137.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="409.0" y="117.0" width="52.0" height="30.0" rx="3" style="fill:var(--ok);fill-opacity:0.06"/><text x="435.0" y="137.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><text x="246.0" y="164.0" font-size="15" text-anchor="start" style="fill:var(--muted)">走一步：没动</text><rect x="247.0" y="171.0" width="52.0" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="273.0" y="191.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="301.0" y="171.0" width="52.0" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.40"/><text x="327.0" y="191.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="355.0" y="171.0" width="52.0" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.33"/><text x="381.0" y="191.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.4</text><rect x="409.0" y="171.0" width="52.0" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="435.0" y="191.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text>
</svg>
<figcaption>图 5　训练的第 1 步。<i>B</i> 收到了梯度，从 0 开始动；<i>A</i> 收到的梯度是 0，原地不动。</figcaption>
</figure>

学习率取 0.1，$B$ 减去 0.1 倍的梯度，$A$ 不变：

$$
B = (0.2,\ -0.4,\ -0.2,\ 0.2)
$$

这时的修正量不再是 0 了：

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="走一步之后 B 乘 A 得到的修正量">
<text x="212.0" y="20.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">A</tspan></text><text x="36.0" y="156.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">B</tspan></text><rect x="97.0" y="33.0" width="56.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="125.0" y="51.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="155.0" y="33.0" width="56.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.40"/><text x="183.0" y="51.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="213.0" y="33.0" width="56.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.33"/><text x="241.0" y="51.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.4</text><rect x="271.0" y="33.0" width="56.0" height="26.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="299.0" y="51.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="51.0" y="67.0" width="38.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="70.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="51.0" y="109.0" width="38.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.40"/><text x="70.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.4</text><rect x="51.0" y="151.0" width="38.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="70.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.2</text><rect x="51.0" y="193.0" width="38.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="70.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="97.0" y="67.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="125.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><rect x="155.0" y="67.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="183.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="213.0" y="67.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="241.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="271.0" y="67.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="299.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><rect x="97.0" y="109.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="125.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="155.0" y="109.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.40"/><text x="183.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.2</text><rect x="213.0" y="109.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.33"/><text x="241.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.16</text><rect x="271.0" y="109.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="299.0" y="134.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="97.0" y="151.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="125.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.04</text><rect x="155.0" y="151.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="183.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.1</text><rect x="213.0" y="151.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="241.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.08</text><rect x="271.0" y="151.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="299.0" y="176.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.04</text><rect x="97.0" y="193.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="125.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><rect x="155.0" y="193.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="183.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="213.0" y="193.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="241.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="271.0" y="193.0" width="56.0" height="40.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="299.0" y="218.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><text x="342.0" y="92.5" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>= </tspan><tspan font-style="italic">A</tspan><tspan> 的 0.2 倍</tspan></text><text x="342.0" y="134.5" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>= </tspan><tspan font-style="italic">A</tspan><tspan> 的 −0.4 倍</tspan></text><text x="342.0" y="176.5" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>= </tspan><tspan font-style="italic">A</tspan><tspan> 的 −0.2 倍</tspan></text><text x="342.0" y="218.5" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan>= </tspan><tspan font-style="italic">A</tspan><tspan> 的 0.2 倍</tspan></text>
</svg>
<figcaption>图 6　训练走 1 步之后的 Δ<i>W</i> = <i>BA</i>。画法和图 2 一样：左边一列 × 上边一行。这次每一行都是 <i>A</i> 的倍数。</figcaption>
</figure>

和图 2 比一比。全量微调的那张表，每一行是 $x$ 的倍数；这张表，每一行是 $A$ 的倍数，而 $A$ 是随便取的。两张表长得不一样，但都能把输出往目标推。蓝路现在给输出加了多少？$s$ 还是 2：

$$
B \times s = (0.4,\ -0.8,\ -0.4,\ 0.4)
$$

加到原来的 $(-1,\ 4,\ 3,\ 3)$ 上，输出变成 $(-0.6,\ 3.2,\ 2.6,\ 3.4)$。再减去目标 $(0,\ 2,\ 2,\ 4)$，差是 $(-0.6,\ 1.2,\ 0.6,\ -0.6)$，每个数都缩到了原来的 0.6 倍。损失：

$$
\begin{aligned}
L &= \tfrac12 \times (0.36 + 1.44 + 0.36 + 0.36) \\
&= 1.26
\end{aligned}
$$

## 第八步：训练走 2 步，A 也动了

再走一步。$B$ 的梯度还是「差 × $s$」：

$$
\begin{aligned}
\frac{\partial L}{\partial B} &= (-0.6,\ 1.2,\ 0.6,\ -0.6) \times 2 \\
&= (-1.2,\ 2.4,\ 1.2,\ -1.2)
\end{aligned}
$$

这次 $B$ 不是 0，$A$ 能收到梯度了。先算交给 $s$ 的那个数。$B$ 用第 1 步走完之后的 $(0.2,\ -0.4,\ -0.2,\ 0.2)$，$\delta$ 用现在的差：

$$
\begin{aligned}
B^{\top}\delta &= 0.2 \times (-0.6) \\
&\quad + (-0.4) \times 1.2 \\
&\quad + (-0.2) \times 0.6 \\
&\quad + 0.2 \times (-0.6) \\
&= -0.12 - 0.48 - 0.12 - 0.12 \\
&= -0.84
\end{aligned}
$$

$$
\begin{aligned}
\frac{\partial L}{\partial A} &= -0.84 \times (1,\ 2,\ -1,\ 2) \\
&= (-0.84,\ -1.68,\ 0.84,\ -1.68)
\end{aligned}
$$

两个矩阵各减去 0.1 倍的梯度：

$$
\begin{aligned}
B &= (0.32,\ -0.64,\ -0.32,\ 0.32) \\
A &= (0.284,\ 0.668,\ -0.484,\ 0.368)
\end{aligned}
$$

$A$ 加上了 0.084 倍的 $x$：它在往输入的方向转。于是同一个 $x$ 进来，$s$ 变大了：

$$
\begin{aligned}
s &= 0.284 + 1.336 + 0.484 + 0.736 \\
&= 2.84
\end{aligned}
$$

蓝路给输出加的是 $B \times 2.84 = (0.909,\ -1.818,\ -0.909,\ 0.909)$。原来的差是 $(-1,\ 2,\ 1,\ -1)$，要正好把它抵消，需要加 $(1,\ -2,\ -1,\ 1)$，现在只欠 9%。损失降到 0.029。

**为什么不把两个都取 0，或者都取随机数？** 同一条样本、同样的学习率，只换起点，各走 6 步：

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="三种起点的损失随步数变化">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失</text><line x1="40" y1="228.0" x2="460" y2="228.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="32.0" y="233.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><line x1="40" y1="141.6" x2="460" y2="141.6" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="32.0" y="146.6" font-size="15" text-anchor="end" style="fill:var(--muted)">5</text><line x1="40" y1="55.3" x2="460" y2="55.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="32.0" y="60.3" font-size="15" text-anchor="end" style="fill:var(--muted)">10</text><text x="40.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="110.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1</text><text x="180.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2</text><text x="250.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3</text><text x="320.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4</text><text x="390.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">5</text><text x="460.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">6</text><text x="460.0" y="270.0" font-size="15" text-anchor="end" style="fill:var(--muted)">走了几步</text><polyline points="40.0,54.9 110.0,168.5 180.0,210.1 250.0,227.9 320.0,228.0 390.0,228.0 460.0,228.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><circle cx="40.0" cy="54.9" r="3.6" style="fill:var(--warn)"/><circle cx="110.0" cy="168.5" r="3.6" style="fill:var(--warn)"/><circle cx="180.0" cy="210.1" r="3.6" style="fill:var(--warn)"/><circle cx="250.0" cy="227.9" r="3.6" style="fill:var(--warn)"/><circle cx="320.0" cy="228.0" r="3.6" style="fill:var(--warn)"/><circle cx="390.0" cy="228.0" r="3.6" style="fill:var(--warn)"/><circle cx="460.0" cy="228.0" r="3.6" style="fill:var(--warn)"/><polyline points="40.0,167.5 110.0,167.5 180.0,167.5 250.0,167.5 320.0,167.5 390.0,167.5 460.0,167.5" style="stroke:var(--muted);stroke-width:2.6;fill:none"/><circle cx="40.0" cy="167.5" r="3.6" style="fill:var(--muted)"/><circle cx="110.0" cy="167.5" r="3.6" style="fill:var(--muted)"/><circle cx="180.0" cy="167.5" r="3.6" style="fill:var(--muted)"/><circle cx="250.0" cy="167.5" r="3.6" style="fill:var(--muted)"/><circle cx="320.0" cy="167.5" r="3.6" style="fill:var(--muted)"/><circle cx="390.0" cy="167.5" r="3.6" style="fill:var(--muted)"/><circle cx="460.0" cy="167.5" r="3.6" style="fill:var(--muted)"/><polyline points="40.0,167.5 110.0,206.2 180.0,227.5 250.0,227.8 320.0,227.9 390.0,228.0 460.0,228.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><circle cx="40.0" cy="167.5" r="3.6" style="fill:var(--accent)"/><circle cx="110.0" cy="206.2" r="3.6" style="fill:var(--accent)"/><circle cx="180.0" cy="227.5" r="3.6" style="fill:var(--accent)"/><circle cx="250.0" cy="227.8" r="3.6" style="fill:var(--accent)"/><circle cx="320.0" cy="227.9" r="3.6" style="fill:var(--accent)"/><circle cx="390.0" cy="228.0" r="3.6" style="fill:var(--accent)"/><circle cx="460.0" cy="228.0" r="3.6" style="fill:var(--accent)"/><text x="79.0" y="103.4" font-size="15" text-anchor="start" style="fill:var(--warn)">两个都随机：从 10.02 开始</text><text x="460.0" y="157.5" font-size="15" text-anchor="end" style="fill:var(--muted)">两个都是 0：一直停在 3.5</text><text x="278.0" y="214.0" font-size="15" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">A</tspan><tspan> 随机、</tspan><tspan font-style="italic">B</tspan><tspan> 为 0</tspan></text>
</svg>
<figcaption>图 7　同一条样本、同样的学习率 0.1，只换起点。蓝线从预训练模型的 3.5 往下走；灰线永远不动；橙线还没开始训，损失就先涨到了 10.02。</figcaption>
</figure>

- **两个都是 0**：$B$ 的梯度要乘 $s = Ax = 0$，$A$ 的梯度要乘 $B^{\top}\delta = 0$。两边都是 0，谁也动不了，走多少步都停在 3.5。
- **两个都随机**：图里取 $B = (-0.5,\ 0.6,\ 0.3,\ -0.4)$。还没开始训，蓝路就往输出上加了 $2B = (-1,\ 1.2,\ 0.6,\ -0.8)$，差变成 $(-2,\ 3.2,\ 1.6,\ -1.8)$，损失是 $\frac12 \times (4 + 10.24 + 2.56 + 3.24) = 10.02$，比原来的 3.5 高得多。这个小例子几步就能训回来。放到真实模型里推想一下：Llama-3-8B 有 32 层，每层注意力 4 个矩阵、MLP 3 个矩阵，一共 $32 \times 7 = 224$ 个，每个都先被加上一份随机的修正，等于先把预训练好的能力搅乱，再花力气修。

一个取 0，保证起点不变；另一个随机，保证有梯度可走。

<details class="pause"><summary>停一下：反过来，让 <i>A</i> 全是 0、<i>B</i> 取随机数，第一步谁会动？</summary>

$A$ 会动，$B$ 不动。$BA$ 一样是全 0，起点也没有被弄乱。$s = Ax = 0$，所以 $B$ 的梯度是 0。而 $B$ 不是 0，$B = (-0.5,\ 0.6,\ 0.3,\ -0.4)$ 时，$B^{\top}\delta = 0.5 + 1.2 + 0.3 + 0.4 = 2.4$，$A$ 的梯度是 2.4 倍的 $x$。

这样也能训。论文选的是 $B$ 取 0，常用的 LoRA 程序也默认这样做。实验 06 里四种起点都能试。

</details>

## 第九步：秩给小了，会卡住

第八步能训到底，是因为只有一条样本。把第四步的两条样本放在一起训，损失加起来，起点是 $3.5 + 1.5 = 5$（第二条的差是 $(1,\ 0,\ 1,\ 1)$，损失是 $\frac12 \times 3 = 1.5$）。

$r = 1$ 时，蓝路给输出加的永远是「一个数 × 同一列 $B$」。输入换成别的，$s$ 会变大变小、变正变负，可改的方向始终是那一列。而要把两条样本的差都抵消，需要加的分别是 $-\delta_1$ 和 $-\delta_2$，方向不一样：

- 第 1 条要加 $(1,\ -2,\ -1,\ 1)$；
- 第 2 条要加 $(-1,\ 0,\ -1,\ -1)$。

一列 $B$ 顾不过来，只能折中。$r = 2$ 时 $B$ 有两列，$A$ 有两行（第二行也随手取，$(0.3,\ 0.6,\ 0.3,\ 0.4)$），两列合起来就能照顾到两个方向。两条样本的梯度加在一起，步子会变大，学习率减半，取 0.05，各训 30 步：

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="两条样本时秩 1 和秩 2 的损失曲线">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失</text><line x1="40" y1="228.0" x2="460" y2="228.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="32.0" y="233.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><line x1="40" y1="141.6" x2="460" y2="141.6" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="32.0" y="146.6" font-size="15" text-anchor="end" style="fill:var(--muted)">2.5</text><line x1="40" y1="55.3" x2="460" y2="55.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="32.0" y="60.3" font-size="15" text-anchor="end" style="fill:var(--muted)">5</text><text x="40.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="180.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">10</text><text x="320.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">20</text><text x="460.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">30</text><text x="460.0" y="270.0" font-size="15" text-anchor="end" style="fill:var(--muted)">走了几步</text><polyline points="40.0,55.3 54.0,98.2 68.0,132.9 82.0,159.9 96.0,172.0 110.0,174.5 124.0,175.0 138.0,175.4 152.0,175.8 166.0,176.2 180.0,176.5 194.0,176.8 208.0,177.1 222.0,177.3 236.0,177.6 250.0,177.8 264.0,178.0 278.0,178.2 292.0,178.4 306.0,178.6 320.0,178.7 334.0,178.9 348.0,179.0 362.0,179.1 376.0,179.2 390.0,179.3 404.0,179.4 418.0,179.5 432.0,179.6 446.0,179.6 460.0,179.7" style="stroke:var(--accent);stroke-width:2.6;stroke-opacity:0.5;fill:none"/><polyline points="40.0,55.3 54.0,129.7 68.0,160.4 82.0,170.7 96.0,174.3 110.0,177.5 124.0,180.9 138.0,184.5 152.0,188.5 166.0,192.7 180.0,197.2 194.0,201.7 208.0,206.2 222.0,210.4 236.0,214.3 250.0,217.7 264.0,220.5 278.0,222.8 292.0,224.4 306.0,225.6 320.0,226.5 334.0,227.0 348.0,227.4 362.0,227.6 376.0,227.8 390.0,227.9 404.0,227.9 418.0,228.0 432.0,228.0 446.0,228.0 460.0,228.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="250.0" y="165.8" font-size="15" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">r</tspan><tspan> = 1：停在 1.38 附近</tspan></text><text x="326.0" y="214.0" font-size="15" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">r</tspan><tspan> = 2：降到 0</tspan></text>
</svg>
<figcaption>图 8　两条样本一起训。<i>r</i> = 1 卡在半路，<i>r</i> = 2 一直降到 0。</figcaption>
</figure>

走到第 20 步，$r = 1$ 的损失还有 1.43，$r = 2$ 只剩 0.044。再往下走，$r = 1$ 停在 1.38 附近不动了，步数再多也没用。

所以 $r$ 可以理解成**名额**：修正量能同时往几个互不相同的方向改。名额不够，学不到底；名额多了，参数白白变多。那么真实的微调，到底需要几个名额？

## 第十步：为什么真实的微调，低秩就够

先按第四步的办法数一数。一条样本贡献一张秩 1 的表。真实的微调数据有几千条，每条几百个 token，每个 token 在每一层都是一个 $x$，就是几十万张表。4096 × 4096 的矩阵一共才 4096 行，秩最多是 4096。只按张数算，几十万张表早就把它填满了。

低秩靠的是另一件事，一个直观的解释是：**这些表大多很像**。同一个任务的数据，输入差不多，要改的方向也差不多，几十万张表加起来，起主要作用的只有少数几个方向，其余的都很小。是不是真的这样，要拿数据来看。

「主要」和「很小」可以量出来。任何一个矩阵都能拆成若干张秩 1 的表，从大到小排好：第一张尽量抓住整个矩阵，第二张抓住剩下的，依次往后。这种拆法叫**奇异值分解**（SVD），每张表的大小叫**奇异值**（就是 Muon 那一讲说的「放大倍数」），记作 $\sigma_1 \ge \sigma_2 \ge \cdots$。怎么拆交给程序，我们只需要知道怎么读：把矩阵里每个数平方、全部加起来，叫它的**能量**，它正好等于所有奇异值的平方和（Muon 那一讲也用过这条规律）。

拿第四步那张秩 2 的表试一次。四行的平方和分别是 10、40、14、10，能量是 74。程序拆出来的奇异值是 $\sigma_1 = 8.27$、$\sigma_2 = 2.36$：

$$
8.27^2 + 2.36^2 \approx 68.4 + 5.6 = 74
$$

第一张表占 $68.4 \div 74 \approx 92\%$。严格地说这个矩阵的秩是 2，可是只留一张秩 1 的表，就已经抓住了九成多。这叫**近似低秩**。LoRA 需要的只是这个：修正量不必一格不差，抓住主要的那几张表就行。

**在小网络上看一次。** 实验 02 在页面里真的训练一个 2,209 个参数的小网络：先让它学会一条曲线，再全量微调到另一条曲线，把中间一个 32 × 32 矩阵的改动 $\Delta W$ 拿出来拆：

<figure class="fig">
<svg viewBox="0 0 480 294" role="img" aria-label="小网络里微调的改动、原来的权重、随机矩阵三者的奇异值">
<rect x="44.0" y="56.0" width="52.5" height="190.0" rx="0" style="fill:var(--accent);opacity:0.1"/><line x1="44" y1="246.0" x2="464" y2="246.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="251.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><line x1="44" y1="151.0" x2="464" y2="151.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="156.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0.5</text><line x1="44" y1="56.0" x2="464" y2="56.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="61.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1</text><text x="50.6" y="267.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1</text><text x="89.9" y="267.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4</text><text x="142.4" y="267.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><text x="247.4" y="267.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">16</text><text x="352.4" y="267.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">24</text><text x="457.4" y="267.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">32</text><polyline points="50.6,56.0 63.7,73.6 76.8,76.8 89.9,90.1 103.1,90.6 116.2,96.9 129.3,101.8 142.4,111.7 155.6,114.9 168.7,131.5 181.8,139.1 194.9,144.7 208.1,151.2 221.2,157.3 234.3,160.2 247.4,163.0 260.6,170.2 273.7,173.4 286.8,177.5 299.9,181.8 313.1,191.3 326.2,195.1 339.3,201.7 352.4,204.4 365.6,207.4 378.7,214.7 391.8,218.3 404.9,225.1 418.1,231.2 431.2,238.5 444.3,240.8 457.4,243.5" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><circle cx="50.6" cy="56.0" r="2.8" style="fill:var(--muted)"/><circle cx="63.7" cy="73.6" r="2.8" style="fill:var(--muted)"/><circle cx="76.8" cy="76.8" r="2.8" style="fill:var(--muted)"/><circle cx="89.9" cy="90.1" r="2.8" style="fill:var(--muted)"/><circle cx="103.1" cy="90.6" r="2.8" style="fill:var(--muted)"/><circle cx="116.2" cy="96.9" r="2.8" style="fill:var(--muted)"/><circle cx="129.3" cy="101.8" r="2.8" style="fill:var(--muted)"/><circle cx="142.4" cy="111.7" r="2.8" style="fill:var(--muted)"/><circle cx="155.6" cy="114.9" r="2.8" style="fill:var(--muted)"/><circle cx="168.7" cy="131.5" r="2.8" style="fill:var(--muted)"/><circle cx="181.8" cy="139.1" r="2.8" style="fill:var(--muted)"/><circle cx="194.9" cy="144.7" r="2.8" style="fill:var(--muted)"/><circle cx="208.1" cy="151.2" r="2.8" style="fill:var(--muted)"/><circle cx="221.2" cy="157.3" r="2.8" style="fill:var(--muted)"/><circle cx="234.3" cy="160.2" r="2.8" style="fill:var(--muted)"/><circle cx="247.4" cy="163.0" r="2.8" style="fill:var(--muted)"/><circle cx="260.6" cy="170.2" r="2.8" style="fill:var(--muted)"/><circle cx="273.7" cy="173.4" r="2.8" style="fill:var(--muted)"/><circle cx="286.8" cy="177.5" r="2.8" style="fill:var(--muted)"/><circle cx="299.9" cy="181.8" r="2.8" style="fill:var(--muted)"/><circle cx="313.1" cy="191.3" r="2.8" style="fill:var(--muted)"/><circle cx="326.2" cy="195.1" r="2.8" style="fill:var(--muted)"/><circle cx="339.3" cy="201.7" r="2.8" style="fill:var(--muted)"/><circle cx="352.4" cy="204.4" r="2.8" style="fill:var(--muted)"/><circle cx="365.6" cy="207.4" r="2.8" style="fill:var(--muted)"/><circle cx="378.7" cy="214.7" r="2.8" style="fill:var(--muted)"/><circle cx="391.8" cy="218.3" r="2.8" style="fill:var(--muted)"/><circle cx="404.9" cy="225.1" r="2.8" style="fill:var(--muted)"/><circle cx="418.1" cy="231.2" r="2.8" style="fill:var(--muted)"/><circle cx="431.2" cy="238.5" r="2.8" style="fill:var(--muted)"/><circle cx="444.3" cy="240.8" r="2.8" style="fill:var(--muted)"/><circle cx="457.4" cy="243.5" r="2.8" style="fill:var(--muted)"/><polyline points="50.6,56.0 63.7,67.8 76.8,118.5 89.9,132.9 103.1,137.3 116.2,140.4 129.3,145.1 142.4,146.4 155.6,156.6 168.7,163.4 181.8,166.0 194.9,168.6 208.1,178.0 221.2,181.3 234.3,183.6 247.4,187.9 260.6,189.9 273.7,198.4 286.8,200.3 299.9,203.8 313.1,207.7 326.2,210.7 339.3,215.0 352.4,216.5 365.6,219.0 378.7,226.1 391.8,231.3 404.9,236.6 418.1,238.1 431.2,238.7 444.3,242.2 457.4,245.8" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><circle cx="50.6" cy="56.0" r="2.8" style="fill:var(--warn)"/><circle cx="63.7" cy="67.8" r="2.8" style="fill:var(--warn)"/><circle cx="76.8" cy="118.5" r="2.8" style="fill:var(--warn)"/><circle cx="89.9" cy="132.9" r="2.8" style="fill:var(--warn)"/><circle cx="103.1" cy="137.3" r="2.8" style="fill:var(--warn)"/><circle cx="116.2" cy="140.4" r="2.8" style="fill:var(--warn)"/><circle cx="129.3" cy="145.1" r="2.8" style="fill:var(--warn)"/><circle cx="142.4" cy="146.4" r="2.8" style="fill:var(--warn)"/><circle cx="155.6" cy="156.6" r="2.8" style="fill:var(--warn)"/><circle cx="168.7" cy="163.4" r="2.8" style="fill:var(--warn)"/><circle cx="181.8" cy="166.0" r="2.8" style="fill:var(--warn)"/><circle cx="194.9" cy="168.6" r="2.8" style="fill:var(--warn)"/><circle cx="208.1" cy="178.0" r="2.8" style="fill:var(--warn)"/><circle cx="221.2" cy="181.3" r="2.8" style="fill:var(--warn)"/><circle cx="234.3" cy="183.6" r="2.8" style="fill:var(--warn)"/><circle cx="247.4" cy="187.9" r="2.8" style="fill:var(--warn)"/><circle cx="260.6" cy="189.9" r="2.8" style="fill:var(--warn)"/><circle cx="273.7" cy="198.4" r="2.8" style="fill:var(--warn)"/><circle cx="286.8" cy="200.3" r="2.8" style="fill:var(--warn)"/><circle cx="299.9" cy="203.8" r="2.8" style="fill:var(--warn)"/><circle cx="313.1" cy="207.7" r="2.8" style="fill:var(--warn)"/><circle cx="326.2" cy="210.7" r="2.8" style="fill:var(--warn)"/><circle cx="339.3" cy="215.0" r="2.8" style="fill:var(--warn)"/><circle cx="352.4" cy="216.5" r="2.8" style="fill:var(--warn)"/><circle cx="365.6" cy="219.0" r="2.8" style="fill:var(--warn)"/><circle cx="378.7" cy="226.1" r="2.8" style="fill:var(--warn)"/><circle cx="391.8" cy="231.3" r="2.8" style="fill:var(--warn)"/><circle cx="404.9" cy="236.6" r="2.8" style="fill:var(--warn)"/><circle cx="418.1" cy="238.1" r="2.8" style="fill:var(--warn)"/><circle cx="431.2" cy="238.7" r="2.8" style="fill:var(--warn)"/><circle cx="444.3" cy="242.2" r="2.8" style="fill:var(--warn)"/><circle cx="457.4" cy="245.8" r="2.8" style="fill:var(--warn)"/><polyline points="50.6,56.0 63.7,122.6 76.8,174.7 89.9,198.0 103.1,206.4 116.2,217.9 129.3,224.6 142.4,225.2 155.6,227.6 168.7,233.8 181.8,234.7 194.9,236.1 208.1,237.8 221.2,240.9 234.3,241.2 247.4,242.2 260.6,243.1 273.7,243.8 286.8,244.5 299.9,244.9 313.1,245.3 326.2,245.5 339.3,245.6 352.4,245.8 365.6,245.9 378.7,245.9 391.8,245.9 404.9,246.0 418.1,246.0 431.2,246.0 444.3,246.0 457.4,246.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><circle cx="50.6" cy="56.0" r="2.8" style="fill:var(--accent)"/><circle cx="63.7" cy="122.6" r="2.8" style="fill:var(--accent)"/><circle cx="76.8" cy="174.7" r="2.8" style="fill:var(--accent)"/><circle cx="89.9" cy="198.0" r="2.8" style="fill:var(--accent)"/><circle cx="103.1" cy="206.4" r="2.8" style="fill:var(--accent)"/><circle cx="116.2" cy="217.9" r="2.8" style="fill:var(--accent)"/><circle cx="129.3" cy="224.6" r="2.8" style="fill:var(--accent)"/><circle cx="142.4" cy="225.2" r="2.8" style="fill:var(--accent)"/><circle cx="155.6" cy="227.6" r="2.8" style="fill:var(--accent)"/><circle cx="168.7" cy="233.8" r="2.8" style="fill:var(--accent)"/><circle cx="181.8" cy="234.7" r="2.8" style="fill:var(--accent)"/><circle cx="194.9" cy="236.1" r="2.8" style="fill:var(--accent)"/><circle cx="208.1" cy="237.8" r="2.8" style="fill:var(--accent)"/><circle cx="221.2" cy="240.9" r="2.8" style="fill:var(--accent)"/><circle cx="234.3" cy="241.2" r="2.8" style="fill:var(--accent)"/><circle cx="247.4" cy="242.2" r="2.8" style="fill:var(--accent)"/><circle cx="260.6" cy="243.1" r="2.8" style="fill:var(--accent)"/><circle cx="273.7" cy="243.8" r="2.8" style="fill:var(--accent)"/><circle cx="286.8" cy="244.5" r="2.8" style="fill:var(--accent)"/><circle cx="299.9" cy="244.9" r="2.8" style="fill:var(--accent)"/><circle cx="313.1" cy="245.3" r="2.8" style="fill:var(--accent)"/><circle cx="326.2" cy="245.5" r="2.8" style="fill:var(--accent)"/><circle cx="339.3" cy="245.6" r="2.8" style="fill:var(--accent)"/><circle cx="352.4" cy="245.8" r="2.8" style="fill:var(--accent)"/><circle cx="365.6" cy="245.9" r="2.8" style="fill:var(--accent)"/><circle cx="378.7" cy="245.9" r="2.8" style="fill:var(--accent)"/><circle cx="391.8" cy="245.9" r="2.8" style="fill:var(--accent)"/><circle cx="404.9" cy="246.0" r="2.8" style="fill:var(--accent)"/><circle cx="418.1" cy="246.0" r="2.8" style="fill:var(--accent)"/><circle cx="431.2" cy="246.0" r="2.8" style="fill:var(--accent)"/><circle cx="444.3" cy="246.0" r="2.8" style="fill:var(--accent)"/><circle cx="457.4" cy="246.0" r="2.8" style="fill:var(--accent)"/><text x="8.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">σ</tspan><tspan dy="4" font-size="11.5" font-style="italic">i</tspan><tspan dy="-4"> / </tspan><tspan font-style="italic">σ</tspan><tspan dy="4" font-size="11.5">1</tspan></text><text x="464.0" y="288.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第几个奇异值</text><rect x="238.0" y="14.0" width="14.0" height="4.0" rx="2" style="fill:var(--accent)"/><text x="258.0" y="21.0" font-size="15" text-anchor="start" style="fill:var(--accent)"><tspan>Δ</tspan><tspan font-style="italic">W</tspan></text><rect x="306.0" y="14.0" width="14.0" height="4.0" rx="2" style="fill:var(--warn)"/><text x="326.0" y="21.0" font-size="15" text-anchor="start" style="fill:var(--warn)"><tspan font-style="italic">W</tspan></text><rect x="362.0" y="14.0" width="14.0" height="4.0" rx="2" style="fill:var(--muted)"/><text x="382.0" y="21.0" font-size="15" text-anchor="start" style="fill:var(--muted)">随机矩阵</text>
</svg>
<figcaption>图 9　实验 02 里那个小网络的真实结果，每条线除以自己最大的奇异值。蓝线（微调的改动）掉得最快，左边有底色的前 4 个就占了 93.5% 的能量。</figcaption>
</figure>

$\Delta W$ 的前 4 个奇异值占了 93.5% 的能量。同样大小的随机矩阵，前 4 个只占 37.1%，要留 17 个才到九成。橙线也值得看：$W$ 自己并不低秩，前 4 个只占 48.8%。**低秩的是改动，不是模型本身**。LoRA 没有压缩原来的权重，压缩的是「改了什么」。真实模型的 $W$ 也不低秩：Biderman 等人（2024）量过 Llama-2-7B 里的一个 $W_Q$，4096 个奇异值要留大约 2000 个才到九成。

**在大模型上看一次。** LoRA 论文在 GPT-3 175B 上只给每层的 $W_Q$、$W_V$ 加 LoRA，换不同的 $r$，测两个任务的正确率：WikiSQL 是把问题写成 SQL 查询；MultiNLI 是给两句话，判断第二句能从第一句推出来、和它矛盾，还是两样都不是。

| $r$ | WikiSQL | MultiNLI |
| --- | --- | --- |
| 1 | 73.4% | 91.3% |
| 2 | 73.3% | 91.4% |
| 4 | 73.7% | 91.3% |
| 8 | 73.8% | 91.6% |
| 64 | 73.5% | 91.4% |
| 全量微调 | 73.8% | 89.5% |

（前五行出自论文表 6，最后一行出自表 4；论文给的随机波动是 WikiSQL ±0.5、MultiNLI ±0.1。）$r$ 从 1 加到 64，要训练的参数变成 64 倍，正确率只差零点几个百分点。和全量微调比，WikiSQL 上最多低 0.5 个百分点，没有超出随机波动；MultiNLI 上每一档都高出 2 个百分点左右。

**什么时候不够。** 论文自己也提醒，不能指望很小的 $r$ 对什么任务都管用。要学的新东西越多，需要的名额就越多：

- 还是 Biderman 等人的论文。他们让 Llama-2-7B 接着学代码，最多学到 200 亿个 token，做法和预训练一样，只是换了数据。写代码的测验 HumanEval，全量微调最好是 26.3%，$r = 256$ 的 LoRA 最好是 22.4%。他们把全量微调的改动也做了 SVD：要抓住九成，需要的秩是常见 LoRA 设置的 10 到 100 倍，而且数据越多，秩越高。
- 同一篇论文换成大约 11 万条编程问答的微调，$r = 256$ 就追平了全量微调（49.8% 对 49.7%），$r = 16$ 还差一截（35.8%）。
- Thinking Machines（2025）在 Llama 3 和 Qwen3 上系统地比较过：指令微调常见的数据量，LoRA 可以学得和全量微调一样好；数据多到 $B$、$A$ 那点参数装不下时，才开始落后。前提有两个，学习率要比全量微调大 10 倍左右；LoRA 要加到所有层，尤其是 MLP，只加在注意力上会明显变差。

## 第十一步：前面还有一个系数 α/r

真正的 LoRA 在 $BA$ 前面还乘了一个系数：

$$
W' = W + \frac{\alpha}{r}\, BA
$$

$r$ 是秩，$\alpha$（alpha）是自己定的一个常数。前面的例子可以当作 $r = 1$、$\alpha = 1$，系数是 1，所以没有写。为什么要除以 $r$？

训练 $B$ 和 $A$ 一般用 Adam。梯度下降那一讲算过：Adam 的第一步，不管梯度是大是小，每个参数都走一个学习率那么远，只看梯度的正负。还是第一条样本，$B$ 的梯度是 $(-2,\ 4,\ 2,\ -2)$，学习率 0.1，每个数朝梯度的反方向走 0.1：

$$
B = (0.1,\ -0.1,\ -0.1,\ 0.1)
$$

$s = 2$，输出改了 $2B = (0.2,\ -0.2,\ -0.2,\ 0.2)$。

换成 $r = 2$。$A$ 的第二行 $(0.3,\ 0.6,\ 0.3,\ 0.4)$ 和 $x$ 做点积，$0.3 + 1.2 - 0.3 + 0.8 = 2$，也是 2。$B$ 的第二列收到同样的梯度，走同样的一步，又给输出加上同样的一份。两份合起来是 $(0.4,\ -0.4,\ -0.4,\ 0.4)$，**步子变成了两倍**。（某一行算出来的 $s$ 是负数也一样：$B$ 那一列的梯度会跟着变号，两个负号乘掉，加到输出上的方向不变。）

<figure class="fig">
<svg viewBox="0 0 480 158" role="img" aria-label="第一步之后第一个输出改了多少：r 等于 1、r 等于 2 不除、r 等于 2 除以 2">
<text x="138.0" y="35.0" font-size="16" text-anchor="end" style="fill:var(--fg)"><tspan font-style="italic">r</tspan><tspan> = 1</tspan></text><rect x="151.0" y="14" width="118.0" height="30" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><text x="278.0" y="35.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0.2</text><text x="138.0" y="85.0" font-size="16" text-anchor="end" style="fill:var(--fg)"><tspan font-style="italic">r</tspan><tspan> = 2，不除</tspan></text><rect x="151.0" y="64" width="118.0" height="30" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="271.0" y="64" width="118.0" height="30" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="398.0" y="85.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0.4</text><text x="138.0" y="135.0" font-size="16" text-anchor="end" style="fill:var(--fg)"><tspan font-style="italic">r</tspan><tspan> = 2，除以 2</tspan></text><rect x="151.0" y="114" width="58.0" height="30" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><rect x="211.0" y="114" width="58.0" height="30" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="278.0" y="135.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0.2</text><line x1="270.0" y1="6" x2="270.0" y2="150" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/>
</svg>
<figcaption>图 10　用 Adam 走完第一步，第 1 个输出改了多少。每一段是一列 <i>B</i> 的贡献：两列就是两段，除以 <i>r</i> = 2 之后又回到虚线的位置。</figcaption>
</figure>

$r = 64$ 时，$A$ 有 64 行随机数，每行算出来的 $s$ 平均差不多大，第一步大约就是 64 倍，原来合适的学习率马上变得太大。前面乘上 $\frac{1}{r}$，64 份各缩到 $\frac{1}{64}$，加起来又是原来的大小，换一个 $r$ 基本不用从头再找学习率。（乘了 $\frac{1}{r}$，$B$ 收到的梯度也会变小；可 Adam 第一步只看正负，$B$ 还是每个数走 0.1。）

除掉 $r$ 之后，$\alpha$ 就是剩下的总倍数。论文说，用 Adam 时调 $\alpha$ 和调学习率的作用差不多，所以他们把 $\alpha$ 定成试的第一个 $r$，之后不再动。Hugging Face 的 PEFT 库默认 $r = 8$、$\alpha = 8$，系数正好是 1。

## 第十二步：训完之后，合并进去

训练时走两条路，是因为 $W$ 不能动。训完就没有这个限制了：把 $BA$ 逐格加进 $W$，存成一个普通的矩阵。为了数字简单，用训练走 1 步之后的那组 $B$、$A$（第七步）来算：

<figure class="fig">
<svg viewBox="0 0 480 356" role="img" aria-label="W 加上修正量得到合并后的权重，再乘 x">
<text x="100.0" y="24.0" font-size="17" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">W</tspan></text><rect x="9.0" y="37.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="31.0" y="58.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="55.0" y="37.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="77.0" y="58.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="101.0" y="37.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.40"/><text x="123.0" y="58.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="147.0" y="37.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="169.0" y="58.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="9.0" y="71.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="31.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="55.0" y="71.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="77.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="101.0" y="71.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="123.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="147.0" y="71.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="169.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="9.0" y="105.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="31.0" y="126.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="55.0" y="105.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="77.0" y="126.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="101.0" y="105.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="123.0" y="126.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="147.0" y="105.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="169.0" y="126.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="9.0" y="139.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="31.0" y="160.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="55.0" y="139.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.06"/><text x="77.0" y="160.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="101.0" y="139.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="123.0" y="160.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="147.0" y="139.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.40"/><text x="169.0" y="160.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="222.0" y="110.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">+</text><text x="342.0" y="24.0" font-size="17" text-anchor="middle" style="fill:var(--accent)"><tspan>Δ</tspan><tspan font-style="italic">W</tspan><tspan> = </tspan><tspan font-style="italic">BA</tspan></text><rect x="251.0" y="37.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="273.0" y="58.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><rect x="297.0" y="37.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="319.0" y="58.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="343.0" y="37.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="365.0" y="58.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="389.0" y="37.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="411.0" y="58.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><rect x="251.0" y="71.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="273.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="297.0" y="71.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.40"/><text x="319.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.2</text><rect x="343.0" y="71.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.33"/><text x="365.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.16</text><rect x="389.0" y="71.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="411.0" y="92.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="251.0" y="105.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="273.0" y="126.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.04</text><rect x="297.0" y="105.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="319.0" y="126.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.1</text><rect x="343.0" y="105.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="365.0" y="126.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.08</text><rect x="389.0" y="105.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="411.0" y="126.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.04</text><rect x="251.0" y="139.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="273.0" y="160.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><rect x="297.0" y="139.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.23"/><text x="319.0" y="160.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="343.0" y="139.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.20"/><text x="365.0" y="160.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="389.0" y="139.0" width="44.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.13"/><text x="411.0" y="160.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><text x="20.0" y="286.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">=</text><text x="132.0" y="202.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">W</tspan><tspan>′</tspan></text><rect x="41.0" y="213.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.23"/><text x="63.0" y="234.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1.04</text><rect x="87.0" y="213.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.08"/><text x="109.0" y="234.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="133.0" y="213.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.38"/><text x="155.0" y="234.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1.92</text><rect x="179.0" y="213.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.07"/><text x="201.0" y="234.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><rect x="41.0" y="247.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.07"/><text x="63.0" y="268.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.08</text><rect x="87.0" y="247.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.19"/><text x="109.0" y="268.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.8</text><rect x="133.0" y="247.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.09"/><text x="155.0" y="268.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.16</text><rect x="179.0" y="247.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.21"/><text x="201.0" y="268.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.92</text><rect x="41.0" y="281.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="63.0" y="302.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.96</text><rect x="87.0" y="281.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.21"/><text x="109.0" y="302.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.9</text><rect x="133.0" y="281.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.07"/><text x="155.0" y="302.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.08</text><rect x="179.0" y="281.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.07"/><text x="201.0" y="302.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.04</text><rect x="41.0" y="315.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.07"/><text x="63.0" y="336.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.04</text><rect x="87.0" y="315.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.08"/><text x="109.0" y="336.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="133.0" y="315.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.21"/><text x="155.0" y="336.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.92</text><rect x="179.0" y="315.0" width="44.0" height="32.0" rx="3" style="fill:var(--warn);fill-opacity:0.40"/><text x="201.0" y="336.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2.04</text><text x="242.0" y="286.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">×</text><text x="278.0" y="202.0" font-size="17" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><rect x="259.0" y="213.0" width="38.0" height="32.0" rx="3" style="fill:var(--muted);fill-opacity:0.23"/><text x="278.0" y="234.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="259.0" y="247.0" width="38.0" height="32.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="278.0" y="268.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="259.0" y="281.0" width="38.0" height="32.0" rx="3" style="fill:var(--muted);fill-opacity:0.23"/><text x="278.0" y="302.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="259.0" y="315.0" width="38.0" height="32.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="278.0" y="336.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="316.0" y="286.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">=</text><text x="360.0" y="202.0" font-size="17" text-anchor="middle" style="fill:var(--fg)"><tspan font-style="italic">h</tspan></text><rect x="335.0" y="213.0" width="50.0" height="32.0" rx="3" style="fill:var(--muted);fill-opacity:0.12"/><text x="360.0" y="234.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.6</text><rect x="335.0" y="247.0" width="50.0" height="32.0" rx="3" style="fill:var(--muted);fill-opacity:0.38"/><text x="360.0" y="268.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">3.2</text><rect x="335.0" y="281.0" width="50.0" height="32.0" rx="3" style="fill:var(--muted);fill-opacity:0.32"/><text x="360.0" y="302.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">2.6</text><rect x="335.0" y="315.0" width="50.0" height="32.0" rx="3" style="fill:var(--muted);fill-opacity:0.40"/><text x="360.0" y="336.3" font-size="15" text-anchor="middle" style="fill:var(--fg)">3.4</text>
</svg>
<figcaption>图 11　把修正量逐格加进 <i>W</i>，得到一个同样大小的 <i>W</i>′。它乘 <i>x</i> 的结果，和两条路分开算完全一样。</figcaption>
</figure>

比如 $W'$ 的第 2 行第 3 列是 $0 + (-0.4) \times (-0.4) = 0.16$。拿 $W'$ 乘 $x$，四行逐个算：

$$
\begin{aligned}
&1.04 + 0.2 - 1.92 + 0.08 = -0.6 \\
&{-}0.08 + 1.6 - 0.16 + 1.84 = 3.2 \\
&0.96 + 1.8 - 0.08 - 0.08 = 2.6 \\
&0.04 + 0.2 - 0.92 + 4.08 = 3.4
\end{aligned}
$$

和第七步分两条路算出来的 $(-0.6,\ 3.2,\ 2.6,\ 3.4)$ 一模一样。道理是矩阵乘法可以拆开：$(W + BA)\,x = Wx + BAx$。

合并后的 $W'$ 和 $W$ 一样大，推理时还是一次矩阵乘法，没有多出任何计算。真实情况里合并的是训完的 $B$、$A$，并且要先乘上 $\frac{\alpha}{r}$。

<details class="pause"><summary>停一下：合并之后又想换回原来的模型，怎么办？</summary>

再把 $BA$ 减掉：$W' - BA = W$。前提是 $B$ 和 $A$ 还留着。计算机里的小数有舍入，加一次再减一次，个别数的最后一位可能和原来不同，所以更稳妥的做法是把原来的 $W$ 也留一份。

</details>

## 第十三步：换成真实的尺寸

4 × 4 的矩阵用秩 1，只省一半。真实的矩阵大得多，省得也多得多，因为格子数 $d \times k$ 按面积涨，而 $r \times (d + k)$ 只按边长涨：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="4096 乘 4096 的 W 和 r 等于 8 的 B、A 的形状对比">
<text x="89.0" y="24.0" font-size="17" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">W</tspan></text><rect x="14.0" y="34.0" width="150.0" height="150.0" rx="2" style="fill:var(--warn);fill-opacity:0.18;stroke:var(--warn);stroke-width:2"/><text x="89.0" y="115.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4096 × 4096</text><text x="89.0" y="208.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">16,777,216 个数</text><text x="190.0" y="115.0" font-size="22" text-anchor="middle" style="fill:var(--muted)">+</text><rect x="220.0" y="34.0" width="3.0" height="150.0" rx="1" style="fill:var(--accent)"/><text x="221.0" y="24.0" font-size="17" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">B</tspan></text><text x="221.0" y="208.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">4096 × 8</text><text x="256.0" y="115.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">×</text><rect x="290.0" y="107.5" width="150.0" height="3.0" rx="1" style="fill:var(--accent)"/><text x="365.0" y="95.0" font-size="17" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">A</tspan></text><text x="365.0" y="135.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">8 × 4096</text><text x="270.0" y="234.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">B</tspan><tspan>、</tspan><tspan font-style="italic">A</tspan><tspan> 一共 65,536 个数，是 </tspan><tspan font-style="italic">W</tspan><tspan> 的 0.39%</tspan></text>
</svg>
<figcaption>图 12　一个 4096 × 4096 的矩阵，配 <i>r</i> = 8 的 LoRA。<i>B</i>、<i>A</i> 的粗细已经画粗了约 10 倍，按真实比例，它们细得看不见。</figcaption>
</figure>

现在算 Llama-3-8B。它有 32 层；每层的注意力有四个矩阵，隐藏维度是 4096，8 个 KV 头、每头 128 维，合起来是 1024。取 $r = 16$，每个矩阵的 $B$、$A$ 一共 $16 \times (d + k)$ 个数。形状写成「输出 × 输入」，前一个是 $d$，后一个是 $k$：

| 矩阵 | 形状 | 原来 | LoRA |
| --- | --- | --- | --- |
| $W_Q$ | 4096 × 4096 | 16,777,216 | 131,072 |
| $W_K$ | 1024 × 4096 | 4,194,304 | 81,920 |
| $W_V$ | 1024 × 4096 | 4,194,304 | 81,920 |
| $W_O$ | 4096 × 4096 | 16,777,216 | 131,072 |
| 一层 | | 41,943,040 | 425,984 |

32 层一共：

$$
425{,}984 \times 32 = 13{,}631{,}488
$$

约 13.6 M 个参数，是全模型 8,030,261,248 个参数的 0.17%。

第十步说过，MLP 最好也加上。每层三个矩阵，形状都是 4096 和 14336 的组合，每个要 $16 \times (4096 + 14336) = 294{,}912$ 个数，三个是 884,736。加上注意力的，一层 1,310,720 个，32 层是 41,943,040 个，约 41.9 M，也只有全模型的 0.52%。

## 第十四步：一个底座，很多个 LoRA

合并是一种用法，不合并是另一种。13.6 M 个参数用 BF16 存，每个 2 B，只要 27 MB；全量微调出来的模型，每个都是完整的 16.06 GB。

所以可以让底座只在显存里放一份，每个任务各带一对自己的 $B$、$A$，请求来了接上对应的那一对：

<figure class="fig">
<svg viewBox="0 0 480 190" role="img" aria-label="一个底座配三个任务各自的 LoRA，请求来了选用对应的一对 B、A">
<rect x="150.0" y="30.0" width="170.0" height="150.0" rx="8" style="fill:var(--warn);fill-opacity:0.18;stroke:var(--warn);stroke-width:2"/><text x="235.0" y="90.0" font-size="18" text-anchor="middle" style="fill:var(--fg)"><tspan>底座 </tspan><tspan font-style="italic">W</tspan></text><text x="235.0" y="116.0" font-size="17" text-anchor="middle" style="fill:var(--warn)">16.06 GB</text><text x="235.0" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">只放一份</text><rect x="8.0" y="34.0" width="84.0" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.4"/><text x="50.0" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">客服</text><rect x="368.0" y="36.0" width="5.0" height="28.0" rx="1" style="fill:var(--accent);opacity:0.4"/><rect x="382.0" y="47.5" width="28.0" height="5.0" rx="1" style="fill:var(--accent);opacity:0.4"/><text x="420.0" y="55.5" font-size="15" text-anchor="start" style="fill:var(--muted)">27 MB</text><rect x="8.0" y="90.0" width="84.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="50.0" y="111.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">写 SQL</text><rect x="368.0" y="92.0" width="5.0" height="28.0" rx="1" style="fill:var(--accent)"/><rect x="382.0" y="103.5" width="28.0" height="5.0" rx="1" style="fill:var(--accent)"/><text x="420.0" y="111.5" font-size="15" text-anchor="start" style="fill:var(--accent)">27 MB</text><rect x="8.0" y="146.0" width="84.0" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.4"/><text x="50.0" y="167.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">翻译</text><rect x="368.0" y="148.0" width="5.0" height="28.0" rx="1" style="fill:var(--accent);opacity:0.4"/><rect x="382.0" y="159.5" width="28.0" height="5.0" rx="1" style="fill:var(--accent);opacity:0.4"/><text x="420.0" y="167.5" font-size="15" text-anchor="start" style="fill:var(--muted)">27 MB</text><line x1="92.0" y1="106.0" x2="138.0" y2="106.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M146.0 106.0 L136.9 110.1 L136.9 101.9 z" style="fill:var(--accent)"/><line x1="364.0" y1="106.0" x2="332.0" y2="106.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M324.0 106.0 L333.1 101.9 L333.1 110.1 z" style="fill:var(--accent)"/><text x="50.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">请求</text><text x="416.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">B</tspan><tspan>、</tspan><tspan font-style="italic">A</tspan></text>
</svg>
<figcaption>图 13　底座只有一份，每个任务带一对自己的 <i>B</i>、<i>A</i>。来了一个「写 SQL」的请求，就接上中间那一对。</figcaption>
</figure>

100 个任务，底座加 100 对小矩阵是 $16.06 + 100 \times 0.027 \approx 18.8$ GB；各存一个完整的模型，是 $1{,}606$ GB。同一批请求里还可以混着用不同的 LoRA：$Wx$ 大家一起算，$B(Ax)$ 各算各的。vLLM 这样的推理引擎支持按请求选择 LoRA，S-LoRA（Sheng 等，2023）用这种办法让一个底座同时服务上千个 LoRA。

## 第十五步：显存省在哪里

上一讲分布式训练数过，一个**可训练**的参数在训练时要占 16 B：BF16 权重 2 B、BF16 梯度 2 B、FP32 主权重 4 B、Adam 的 $m$ 和 $v$ 各 4 B。一个**冻住**的参数不用更新，梯度、主权重、$m$、$v$ 都不用存，只剩下权重自己的 2 B。

全量微调，80.3 亿个参数全都可训练：

$$
8.03 \times 10^9 \times 16 \text{ B} \approx 128.5 \text{ GB}
$$

LoRA（$r = 16$，注意力的四个矩阵），底座冻住，只有 13.6 M 个可训练：

$$
\begin{aligned}
&8.03 \times 10^9 \times 2 \text{ B} + 13.6 \times 10^6 \times 16 \text{ B} \\
&\quad \approx 16.06 + 0.22 \approx 16.3 \text{ GB}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="全量微调、LoRA、QLoRA 三种做法的显存">
<text x="74.0" y="63.0" font-size="16" text-anchor="end" style="fill:var(--fg)">全量微调</text><text x="74.0" y="125.0" font-size="16" text-anchor="end" style="fill:var(--fg)">LoRA</text><text x="74.0" y="187.0" font-size="16" text-anchor="end" style="fill:var(--fg)">QLoRA</text><rect x="84.0" y="40" width="43.5" height="34" rx="2" style="fill:var(--warn);fill-opacity:0.9"/><rect x="128.5" y="40" width="43.5" height="34" rx="2" style="fill:var(--warn);fill-opacity:0.65"/><rect x="173.0" y="40" width="265.9" height="34" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><text x="89.0" y="62.0" font-size="15" text-anchor="start" style="fill:var(--bg)">权重</text><text x="133.5" y="62.0" font-size="15" text-anchor="start" style="fill:var(--fg)">梯度</text><text x="239.2" y="62.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">优化器状态</text><text x="444.0" y="30.0" font-size="16" text-anchor="end" style="fill:var(--warn)">128.5 GB</text><rect x="84.0" y="102" width="43.5" height="34" rx="2" style="fill:var(--warn);fill-opacity:0.9"/><rect x="128.5" y="102" width="1.2" height="34" rx="2" style="fill:var(--accent);fill-opacity:1"/><text x="159.5" y="125.0" font-size="16" text-anchor="start" style="fill:var(--fg)">16.3 GB</text><rect x="84.0" y="164" width="14.8" height="34" rx="2" style="fill:var(--warn);fill-opacity:0.9"/><rect x="99.8" y="164" width="1.2" height="34" rx="2" style="fill:var(--accent);fill-opacity:1"/><text x="159.5" y="187.0" font-size="16" text-anchor="start" style="fill:var(--fg)">5.9 GB</text><line x1="150.5" y1="84" x2="150.5" y2="212" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><text x="150.5" y="230.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">24 GB</text><line x1="305.5" y1="36" x2="305.5" y2="212" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><text x="305.5" y="230.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">80 GB</text>
</svg>
<figcaption>图 14　Llama-3-8B 训练时的显存，不含激活值。LoRA 的可训练部分只有 0.22 GB，是橙条右端那一丝蓝色。两条虚线是一张 RTX 4090（24 GB）和一张 H100（80 GB）的容量。</figcaption>
</figure>

从 128.5 GB 到 16.3 GB，约为原来的八分之一，一张 24 GB 的消费级显卡就装得下。这笔账不含激活值，它跟着这一批的 token 数走，上一讲算过。

<details class="pause"><summary>停一下：把 <i>r</i> 从 16 加到 64，LoRA 的显存变成多少？</summary>

可训练部分变成 4 倍，$4 \times 0.218 \approx 0.87$ GB；底座还是 16.06 GB，合计 16.9 GB，只多了 0.7 GB 左右。显存的大头是冻住的底座，$r$ 取大一点并不贵，没必要为了省显存把 $r$ 压得很小。

</details>

计算量省得没有这么多。反向传播那一讲数过，每个权重要算三次：前向一次；反向两次，一次算自己的梯度，一次把梯度往前传。冻住的 $W$ 不用算自己的梯度，但往前传省不掉，因为更前面那些层的 $B$、$A$ 也在等梯度。三次变成两次，再加上 $B$、$A$ 那一点点，一步的计算量大约是全量微调的三分之二。Thinking Machines 的文章按矩阵逐项数过，结论也是略多于三分之二。

## 第十六步：QLoRA，把底座也压小

现在大头是只读的底座。只读的东西不需要很高的精度，**QLoRA**（Dettmers 等，2023）就把它量化成 4 位来存，算的时候临时还原成 BF16；$B$、$A$ 照旧用高精度训练。

它用的 4 位格式叫 NF4，16 个取值不是等距的，而是按权重通常的分布来排，靠近 0 的地方密一些。和模型量化那一讲一样，scale 也要占地方：每 64 个权重共用一个 scale，压成 8 位；每 256 个 scale 再共用一个 32 位的数。平均到每个权重：

$$
4 + \frac{8}{64} + \frac{32}{64 \times 256} \approx 4.127 \text{ 位}
$$

不过不是所有参数都压。常用的程序（bitsandbytes）只压每一层注意力和 MLP 的矩阵。开头的嵌入表、最后的输出矩阵，各是 128,256 × 4096，再加上各处 RMSNorm 的参数，一共约 10.5 亿个，照旧用 BF16 存。所以 80.3 亿个参数要分两份算，压的 69.8 亿，不压的 10.5 亿：

$$
\begin{aligned}
&6.98 \times 10^9 \times 4.127 \div 8 \approx 3.60 \text{ GB} \\
&1.05 \times 10^9 \times 2 \text{ B} \approx 2.10 \text{ GB}
\end{aligned}
$$

底座合计 5.70 GB。Hugging Face 上有一份按这个办法压好的 Llama-3-8B，文件正好也是 5.70 GB。（模型量化那一讲按全部参数都压来算，是 4.14 GB。）加上 LoRA 的 0.22 GB，一共约 5.9 GB。同样是 24 GB 的显卡，现在有 18 GB 左右可以留给激活值。（PEFT 的训练准备函数还会把不压的那部分转成 FP32，再多占约 2.1 GB。）

论文报告，650 亿参数的 LLaMA 按 16 位全量微调要 780 GB 以上的显存，用 QLoRA 一张 48 GB 的卡就能训。效果没有因为 4 位变差：LLaMA 从 7B 到 65B 各训一遍，MMLU（一套考各科知识的选择题）平均 53.1%，底座用 BF16 的 LoRA 是 53.0%。

有一点和第十二步不同：把 $BA$ 合并进 4 位的底座，加完要重新量化一次，会多出一次舍入误差，不再和分开算严格相等。

回头看，量化压的是每个数的**位数**，低秩压的是数的**个数**，两样可以叠在一起用。KV Cache 那一讲也是这样：量化是一条路，MLA 是另一条路，MLA 把长向量先压成短的 $c$ 再展开，和这里的「先乘 $A$ 再乘 $B$」是同一种结构。

## 实验里讲了什么

0. **矩阵的秩**：先看文中两张秩 1 的表怎么加成秩 2；再换成 16 × 16 的随机矩阵，拖 $r$ 看它由几个外积叠成，秩由页面里的 SVD 算出。
1. **参数计数器**：拖 $d$、$k$、$r$，从 4 × 4 一直拖到 16384 × 16384，看全量和 LoRA 各要多少参数、多少显存。
2. **真实的 ΔW**：小网络先预训练、再全量微调，对改动做 SVD，和 $W$ 自己、随机矩阵对比。
3. **全量微调和 LoRA 比赛**：同一个底座适应任务 B，$r = 1$ 只训 5.8% 的参数，误差也从 0.45 降到 $6.4 \times 10^{-5}$。
4. **合并与切换**：同一个底座配两个 LoRA，点按钮切换任务；合并前后的输出只差浮点误差。
5. **Llama-3-8B 的账**：换 $r$，勾上 MLP，看各层投影的参数量，以及全量微调、LoRA、QLoRA 的显存。
6. **把文中的 LoRA 训一遍**：一步一步走，看 $B$、$A$ 的数和各自的梯度；换四种起点，换一条或两条样本，换 $r = 1$ 或 2。

## 和前后两讲的关系

预训练、Scaling Laws、分布式训练几讲说的是怎么把一个模型从零训出来。上一讲算出，每个可训练的参数要占 16 B，办法是把它们切开，分给很多张卡；这一讲换了个方向，让可训练的参数变少，一张卡就够。用到的工具来自更前面：权重的梯度是外积（反向传播），Adam 的第一步每个参数都走一个学习率（梯度下降），4 位怎么存（模型量化）。

这一讲只讲了怎么便宜地改，没有讲要改成什么样。下一讲后训练接着讲：只会续写的基座模型，怎样经过监督微调、偏好对齐和有标准答案的强化学习，变成会回答问题的助手。

## 延伸阅读

- Edward J. Hu et al., *LoRA: Low-Rank Adaptation of Large Language Models* (2021)，第 4 节是做法，表 6 是不同 $r$ 的结果
- Armen Aghajanyan et al., *Intrinsic Dimensionality Explains the Effectiveness of Language Model Fine-Tuning* (2020)，更早的证据：判断两句话是不是一个意思（MRPC），只调大约 200 个参数，RoBERTa 就能达到全量微调 90% 的水平
- Tim Dettmers et al., *QLoRA: Efficient Finetuning of Quantized LLMs* (2023)
- Dan Biderman et al., *LoRA Learns Less and Forgets Less* (2024)，LoRA 什么时候比不上全量微调
- John Schulman et al., [*LoRA Without Regret*](https://thinkingmachines.ai/blog/lora/) (Thinking Machines, 2025)，什么条件下 LoRA 和全量微调一样好
- Ying Sheng et al., *S-LoRA: Serving Thousands of Concurrent LoRA Adapters* (2023)
