---
title: "KV Cache 为什么能压、怎么压：每个数少占几位，或者少存几个数"
description: "上下文一长，KV cache 会比模型本身还大。沿用注意力那一讲的 4 个 token，把 16 个 k、v 压到 2 位，再拿压过的数重算一遍注意力，看结果变了多少；接着讲离群值、K 和 V 为什么要用不同的分组，最后用同一组数看懂 DeepSeek 的 MLA。"
pubDate: 2026-10-13
updatedDate: 2026-12-28
tags: ["LLM 推理", "量化", "KV cache", "MLA"]
lab: /labs/kv-cache/
series: ai-mastery
order: 10
---

<!-- 本文由 labs-src/kv-cache-quantization/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

模型每写一个 token，都要用到前面所有 token 的 $k$ 和 $v$。它们算过一次就不再变，所以存下来反复用，这就是 **KV cache**。上下文一长，它会比模型本身还大，而且每写一个 token 都要从头读一遍。

把它变小有两条路。一条是**量化**：每个数从 16 位减到 4 位甚至 2 位。另一条是 **MLA**：存一个更短的向量，用的时候再算出 $k$ 和 $v$。量化能走通，是因为注意力的输出是按份额加起来的平均，每个数偏一点，加起来只偏一点点。

## 从一个问题开始

硬件那一讲里有一台装了 RTX 4090 的电脑，显存 24 GB。80 亿参数的模型是 16 GB，放得下，还剩 8 GB。

现在让它读一本长书。Llama-3.1-8B 就是一个 80 亿参数的模型，最多能读 128K 个 token。书还没读完，显存就满了。

多出来的不是参数，参数还是 16 GB。多出来的是 KV cache：读满 128K 时，它有 17.2 GB，比模型还大。这一讲就回答三个问题：这 17.2 GB 存的是什么，为什么可以压，怎么压。

例子沿用注意力那一讲的 4 个 token。它们的 $k$、$v$ 那时已经一步步算出来了，这里直接用：

| token | 键 $k$ | 值 $v$ |
| --- | --- | --- |
| 粮油 | $(1,\ -1)$ | $(0,\ 2)$ |
| 店 | $(0.6,\ 0.2)$ | $(0.4,\ 0.4)$ |
| 买了 | $(0.2,\ 0.2)$ | $(0.2,\ 0)$ |
| 小米 | $(1,\ 0)$ | $(0.5,\ 1)$ |

「小米」的查询是 $q = (1.0,\ -0.6)$。那一讲算出的结果是：「小米」分给四个 token 的份额依次是 40.8%、18.5%、13.9%、26.7%，它自己从 $x = (0.5,\ 0.5)$ 变成 $x' \approx (0.736,\ 1.657)$。

## 第一步：哪些数值得存下来

假设这 4 个 token 是模型一个接一个写出来的，现在要写第 5 个。

写第 5 个 token，要让最后一个 token「小米」去看前面：拿它的 $q$ 和 4 个 $k$ 做点积，变成份额，再按份额把 4 个 $v$ 加起来。所以这一步要用到 1 个 $q$、4 个 $k$、4 个 $v$。

其中 $q$ 是「小米」刚算出来的。4 组 $k$、$v$ 里，也只有「小米」自己那一组是新的。前三组呢？写第 4 个 token 时，「买了」要看前面，用过「粮油」「店」「买了」这三组，那时就算过了。

那么它们会不会变？变了的话，旧的就不能用。

- $k = W_K\,x$，$v = W_V\,x$。矩阵训练完就固定了，所以只要 $x$ 不变，$k$、$v$ 就不变。
- 第一层的 $x$ 是查表得来的，只看 token 本身，不变。
- 从第二层起，$x$ 是上一层的输出，里面混进了别的 token 的信息。但写文字的模型有一条规矩：每个 token 只看自己和**前面**的 token，不看后面。所以后面再接多少个 token，前面的 $x$ 也不变。

于是每一层的 $k$、$v$ 都是算一次就一直有效，可以存下来。数一数能省多少，把一个 token 的一对 $k$、$v$ 叫一组：

| 要写第几个 | 手里有几个 token | 不存：算几组 | 存：算几组 |
| --- | --- | --- | --- |
| 第 2 个 | 1 | 1 | 1 |
| 第 3 个 | 2 | 2 | 1 |
| 第 4 个 | 3 | 3 | 1 |
| 第 5 个 | 4 | 4 | 1 |
| 合计 | | 10 | 4 |

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="不存与存下来，写每个 token 时要算哪几组 k、v">
<text x="92.0" y="83.0" font-size="14" text-anchor="end" style="fill:var(--muted)">写第 2 个</text><text x="92.0" y="117.0" font-size="14" text-anchor="end" style="fill:var(--muted)">写第 3 个</text><text x="92.0" y="151.0" font-size="14" text-anchor="end" style="fill:var(--muted)">写第 4 个</text><text x="92.0" y="185.0" font-size="14" text-anchor="end" style="fill:var(--muted)">写第 5 个</text><text x="104.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">不存</text><text x="123.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">粮油</text><text x="161.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">店</text><text x="199.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">买了</text><text x="237.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">小米</text><rect x="107.0" y="64.0" width="32.0" height="28.0" rx="4" style="fill:var(--accent)"/><rect x="107.0" y="98.0" width="32.0" height="28.0" rx="4" style="fill:var(--warn)"/><rect x="145.0" y="98.0" width="32.0" height="28.0" rx="4" style="fill:var(--accent)"/><rect x="107.0" y="132.0" width="32.0" height="28.0" rx="4" style="fill:var(--warn)"/><rect x="145.0" y="132.0" width="32.0" height="28.0" rx="4" style="fill:var(--warn)"/><rect x="183.0" y="132.0" width="32.0" height="28.0" rx="4" style="fill:var(--accent)"/><rect x="107.0" y="166.0" width="32.0" height="28.0" rx="4" style="fill:var(--warn)"/><rect x="145.0" y="166.0" width="32.0" height="28.0" rx="4" style="fill:var(--warn)"/><rect x="183.0" y="166.0" width="32.0" height="28.0" rx="4" style="fill:var(--warn)"/><rect x="221.0" y="166.0" width="32.0" height="28.0" rx="4" style="fill:var(--accent)"/><text x="306.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">存下来</text><text x="325.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">粮油</text><text x="363.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">店</text><text x="401.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">买了</text><text x="439.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">小米</text><rect x="309.0" y="64.0" width="32.0" height="28.0" rx="4" style="fill:var(--accent)"/><rect x="309.8" y="98.8" width="30.4" height="26.4" rx="4" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><rect x="347.0" y="98.0" width="32.0" height="28.0" rx="4" style="fill:var(--accent)"/><rect x="309.8" y="132.8" width="30.4" height="26.4" rx="4" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><rect x="347.8" y="132.8" width="30.4" height="26.4" rx="4" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><rect x="385.0" y="132.0" width="32.0" height="28.0" rx="4" style="fill:var(--accent)"/><rect x="309.8" y="166.8" width="30.4" height="26.4" rx="4" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><rect x="347.8" y="166.8" width="30.4" height="26.4" rx="4" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><rect x="385.8" y="166.8" width="30.4" height="26.4" rx="4" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><rect x="423.0" y="166.0" width="32.0" height="28.0" rx="4" style="fill:var(--accent)"/><text x="104.0" y="220.0" font-size="16" text-anchor="start" style="fill:var(--warn)">一共算 10 组</text><text x="306.0" y="220.0" font-size="16" text-anchor="start" style="fill:var(--accent)">一共算 4 组</text><rect x="104.0" y="232.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="123.0" y="244.0" font-size="14" text-anchor="start" style="fill:var(--muted)">新算</text><rect x="180.0" y="232.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="199.0" y="244.0" font-size="14" text-anchor="start" style="fill:var(--muted)">重算</text><rect x="256.0" y="233.0" width="12.0" height="12.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="274.0" y="244.0" font-size="14" text-anchor="start" style="fill:var(--muted)">已经存着，直接读</text>
</svg>
<figcaption>图 1　一行是写一个新 token，一格是一个 token 的一组 <i>k</i>、<i>v</i>。左边橙色的 6 格都是算过又重算；右边它们变成空心，只读不算。</figcaption>
</figure>

文字越长，差得越多。一直写到手里有 1000 个 token，不存一共要算 $1 + 2 + \cdots + 1000 = 500{,}500$ 组，存下来只要 1000 组，差 500 倍。

存下来的这些 $k$ 和 $v$，就是多头那一讲提到过的 **KV cache**（cache 是「缓存」）。$q$ 不用存：「小米」的 $q$ 只在写第 5 个 token 时用一次，写第 6 个时，用的是第 5 个 token 的 $q$。

<figure class="fig">
<svg viewBox="0 0 480 190" role="img" aria-label="KV cache 里存的 16 个数">
<text x="112.0" y="22.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--accent)"><tspan font-style="italic">k</tspan></text><text x="228.0" y="22.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--ok)"><tspan font-style="italic">v</tspan></text><text x="50.0" y="55.0" font-size="16" text-anchor="end" style="fill:var(--fg)">粮油</text><rect x="61.0" y="35.0" width="50.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="86.0" y="55.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="113.0" y="35.0" width="50.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="138.0" y="55.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><rect x="177.0" y="35.0" width="50.0" height="30.0" rx="4" style="stroke:var(--ok);stroke-width:1.5;fill:none"/><text x="202.0" y="55.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="229.0" y="35.0" width="50.0" height="30.0" rx="4" style="stroke:var(--ok);stroke-width:1.5;fill:none"/><text x="254.0" y="55.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><text x="50.0" y="93.0" font-size="16" text-anchor="end" style="fill:var(--fg)">店</text><rect x="61.0" y="73.0" width="50.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="86.0" y="93.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.6</text><rect x="113.0" y="73.0" width="50.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="138.0" y="93.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="177.0" y="73.0" width="50.0" height="30.0" rx="4" style="stroke:var(--ok);stroke-width:1.5;fill:none"/><text x="202.0" y="93.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.4</text><rect x="229.0" y="73.0" width="50.0" height="30.0" rx="4" style="stroke:var(--ok);stroke-width:1.5;fill:none"/><text x="254.0" y="93.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="50.0" y="131.0" font-size="16" text-anchor="end" style="fill:var(--fg)">买了</text><rect x="61.0" y="111.0" width="50.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="86.0" y="131.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="113.0" y="111.0" width="50.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="138.0" y="131.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="177.0" y="111.0" width="50.0" height="30.0" rx="4" style="stroke:var(--ok);stroke-width:1.5;fill:none"/><text x="202.0" y="131.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="229.0" y="111.0" width="50.0" height="30.0" rx="4" style="stroke:var(--ok);stroke-width:1.5;fill:none"/><text x="254.0" y="131.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="50.0" y="169.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">小米</text><rect x="61.0" y="149.0" width="50.0" height="30.0" rx="4" style="fill:var(--accent);opacity:0.16"/><rect x="61.0" y="149.0" width="50.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="86.0" y="169.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="113.0" y="149.0" width="50.0" height="30.0" rx="4" style="fill:var(--accent);opacity:0.16"/><rect x="113.0" y="149.0" width="50.0" height="30.0" rx="4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><text x="138.0" y="169.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="177.0" y="149.0" width="50.0" height="30.0" rx="4" style="fill:var(--ok);opacity:0.16"/><rect x="177.0" y="149.0" width="50.0" height="30.0" rx="4" style="stroke:var(--ok);stroke-width:1.5;fill:none"/><text x="202.0" y="169.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="229.0" y="149.0" width="50.0" height="30.0" rx="4" style="fill:var(--ok);opacity:0.16"/><rect x="229.0" y="149.0" width="50.0" height="30.0" rx="4" style="stroke:var(--ok);stroke-width:1.5;fill:none"/><text x="254.0" y="169.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><line x1="294.0" y1="36.0" x2="294.0" y2="140.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="304.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--muted)">前几步已经存好，</text><text x="304.0" y="113.0" font-size="15" text-anchor="start" style="fill:var(--muted)">直接读</text><line x1="294.0" y1="150.0" x2="294.0" y2="178.0" style="stroke:var(--fg);stroke-width:1.5;fill:none"/><text x="304.0" y="169.0" font-size="15" text-anchor="start" style="fill:var(--fg)">这一步新算，存进去</text>
</svg>
<figcaption>图 2　写第 5 个 token 时，cache 里的 16 个数。蓝色是 <i>k</i>，绿色是 <i>v</i>，后面的图都用这两种颜色。</figcaption>
</figure>

（同一段开头被反复用到时，比如一段固定的系统提示，它的 cache 还可以留给下一次对话直接用，这叫 prefix caching，推理服务那一讲会讲。）

（真实模型还会按位置把 $k$ 转一个角度，就是 RoPE 那一讲的做法。一个 token 的位置定了就不变，所以转过的 $k$ 也只算一次。这个小例子不加旋转。）

<details class="pause"><summary>停一下：第 5 个 token 写出来了，接着写第 6 个。cache 里要添几个数？这一步要读几个数？</summary>

第 5 个 token 带来自己的 1 个 $k$ 和 1 个 $v$，各 2 个数，所以添 4 个数，cache 变成 $16 + 4 = 20$ 个数。

读的时候，第 5 个 token 的 $q$ 要和 5 个 $k$ 都做点积，再把 5 个 $v$ 都按份额加起来，所以 20 个数一个不落，全要读一遍。

</details>

## 第二步：它有多大，读一遍要多久

先数小例子。4 个 token，每个 token 存 2 个数的 $k$ 和 2 个数的 $v$，一共 $4 \times 4 = 16$ 个数。每个数用 16 位存，也就是 2 字节，一共 $16 \times 2 = 32$ B。再来一个 token，就多 $4 \times 2 = 8$ B。

真实模型也是这样数，只是每个 token 存的数多得多。Llama-3.1-8B 有 32 层，每层有 8 个 KV 头（多头那一讲的 GQA：几个查询头共用一组 $k$、$v$），每个头的 $k$ 和 $v$ 各是 128 个数。所以一个 token 要存：

$$
\begin{aligned}
&\underbrace{2}_{k\ \text{和}\ v} \times \underbrace{32}_{\text{层}} \times \underbrace{8}_{\text{KV 头}} \times \underbrace{128}_{\text{每头}} \\
&\quad = 65,536\ \text{个数}
\end{aligned}
$$

每个数 2 字节，就是 $65,536 \times 2 = 131,072$ B，约 131 KB。

一个 token 131 KB，读满 128K 个 token 呢？这里的 K 是 1024，$128 \times 1024 = 131,072$ 个（正好和上面的字节数是同一个数，巧合）：

$$
\begin{aligned}
131,072 \times 131,072\ \text{B} &\approx 17.2 \times 10^{9}\ \text{B} \\
&= 17.2\ \text{GB}
\end{aligned}
$$

开头那个数就是这么来的。显存只剩 8 GB，$8 \times 10^{9} \div 131,072 \approx 61,035$ 个 token，书读到一半就满了。

写成一般的式子，记号和多头那一讲一样：$L$ 是层数，$g$ 是 KV 头数，$d_h$ 是每个头的 $k$ 有几个数，$T$ 是上下文里的 token 数：

$$
\begin{aligned}
\text{KV cache} =\ &\underbrace{2\,L\,g\,d_h\,T}_{\text{数的个数}} \\
&\times \text{每个数的字节数}
\end{aligned}
$$

放不下只是第一个麻烦，第二个是慢。每写一个 token，新的 $q$ 要和每一个 $k$ 做点积，每一个 $v$ 也都要按份额加一次，所以整个 cache 都要从显存里读一遍，和参数一样。用硬件那一讲的算法，时间 = 大小 ÷ 带宽，RTX 4090 的带宽是 1008 GB/s：

$$
\begin{aligned}
\text{读参数：}\ & \frac{16}{1008}\ \text{s} = 15.9\ \text{ms} \\[10pt]
\text{读 KV cache：}\ & \frac{ 17.2 }{1008}\ \text{s} \approx 17.0\ \text{ms}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="上下文越长，读一遍 KV cache 越久">
<line x1="52.0" y1="214.0" x2="432.0" y2="214.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.0" y1="214.0" x2="52.0" y2="32.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.0" y1="170.0" x2="432.0" y2="170.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="175.0" font-size="14" text-anchor="end" style="fill:var(--muted)">5</text><line x1="52.0" y1="126.0" x2="432.0" y2="126.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="131.0" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><line x1="52.0" y1="82.0" x2="432.0" y2="82.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="87.0" font-size="14" text-anchor="end" style="fill:var(--muted)">15</text><line x1="52.0" y1="38.0" x2="432.0" y2="38.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="44.0" y="43.0" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><text x="52.0" y="233.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="147.0" y="233.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">32K</text><text x="242.0" y="233.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">64K</text><text x="337.0" y="233.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">96K</text><text x="432.0" y="233.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">128K</text><text x="12.0" y="16.0" font-size="14" text-anchor="start" style="fill:var(--muted)">读一遍要多久（ms）</text><text x="432.0" y="254.0" font-size="14" text-anchor="end" style="fill:var(--muted)">上下文里有多少个 token</text><line x1="52.0" y1="74.3" x2="432.0" y2="74.3" style="stroke:var(--fg);stroke-width:2.4;fill:none"/><line x1="52.0" y1="214.0" x2="432.0" y2="64.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><text x="111.4" y="66.3" font-size="15" text-anchor="start" style="fill:var(--fg)">模型参数 15.9 ms</text><text x="218.2" y="197.3" font-size="15" text-anchor="start" style="fill:var(--accent)">KV cache，到 128K 是 17.0 ms</text><circle cx="432.0" cy="64.0" r="4.5" style="fill:var(--accent)"/>
</svg>
<figcaption>图 3　Llama-3.1-8B 在 RTX 4090 上，每写一个 token 读一遍参数和读一遍 KV cache 各要多久（推算，假设显存放得下）。平的那条是参数，不变；蓝线一直涨，到 119K 附近超过了它。</figcaption>
</figure>

就算显存放得下，每写一个 token 也要 $15.9 + 17.0 = 32.9$ ms，一多半时间花在读 cache 上。

<details class="pause"><summary>停一下：显存放不下，那把 KV cache 挪到内存或者硬盘上，行不行？</summary>

放是放得下，但每写一个 token 还是要整个读一遍，而那两个地方搬得更慢。硬件那一讲的带宽，内存是 89.6 GB/s，SSD 是 7.45 GB/s：

- 内存：$17.2 \div 89.6\ \text{s} \approx 192$ ms。
- SSD：$17.2 \div 7.45\ \text{s} \approx 2.3$ s。

显存里是 17.0 ms。挪出去以后，写一个 token 就要等 0.2 s，甚至 2 s 多。所以换个地方放治标不治本，真正有用的是让它本身变小。

</details>

再看那条式子，能变小的有两样：**每个数的字节数**，和**数的个数**。第三步到第八步讲前一样，第九、第十步讲后一样。

## 第三步：把一个数压到 2 位

16 位有 $2^{16} = 65{,}536$ 种组合。2 位只有 $2^2 = 4$ 种：00、01、10、11，也就是 0、1、2、3 四个编号。

四个编号怎么代表 0.6、−1、2 这些数？办法是铺几条线，每个数记自己落在第几条线上。

先看这 16 个数的范围。最小的是 −1（「粮油」$k$ 的第 2 个数），最大的是 2（「粮油」$v$ 的第 2 个数）。从 −1 到 2 等距铺 4 条线，4 条线之间有 3 个空，每个空的宽度叫 **scale**：

$$
\text{scale} = \frac{2 - (-1)}{3} = 1
$$

所以 4 条线在 −1、0、1、2，编号是 0、1、2、3。起点 −1 叫 **zero**。

现在压一个数：「店」的 $k$ 的第 1 个数，0.6。

<figure class="fig">
<svg viewBox="0 0 480 182" role="img" aria-label="0.6 被吸附到最近的一条格线上">
<line x1="46.0" y1="104.0" x2="434.0" y2="104.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="46.0" y1="78.0" x2="46.0" y2="130.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="46.0" y="150.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><text x="46.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">编号 0</text><line x1="175.3" y1="78.0" x2="175.3" y2="130.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="175.3" y="150.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="175.3" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">编号 1</text><line x1="304.7" y1="78.0" x2="304.7" y2="130.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="304.7" y="150.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="304.7" y="172.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">编号 2</text><line x1="434.0" y1="78.0" x2="434.0" y2="130.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="434.0" y="150.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><text x="434.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">编号 3</text><line x1="252.9" y1="104.0" x2="293.7" y2="104.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M301.7 104.0 L292.5 108.1 L292.5 99.9 z" style="fill:var(--warn)"/><circle cx="252.9" cy="104.0" r="6" style="fill:var(--accent)"/><text x="246.9" y="92.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">0.6</text><text x="312.7" y="92.0" font-size="15" text-anchor="start" style="fill:var(--warn)">误差 0.4</text><line x1="46.0" y1="40.0" x2="252.9" y2="40.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="46.0" y1="35.0" x2="46.0" y2="45.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="252.9" y1="35.0" x2="252.9" y2="45.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="149.5" y="30.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">离起点 1.6 格</text>
</svg>
<figcaption>图 4　−1 到 2 之间铺 4 条线。0.6 离起点 1.6 格，最近的线是编号 2 的那条，也就是 1。</figcaption>
</figure>

1. 看它离起点几格：$(0.6 - (-1)) \div 1 = 1.6$ 格。
2. 四舍五入到整数：2。存下来的就是这个 2，写成二进制是 10，正好 2 位。
3. 用的时候还原：从起点走 2 格，$2 \times 1 + (-1) = 1$。

原来是 0.6，还原出来是 1，误差是 $1 - 0.6 = 0.4$。

把刚才的动作写成式子。原来的数记作 $a$，编号记作 $n$，还原出来的数记作 $\hat a$，位数记作 $b$：

$$
\begin{aligned}
\text{scale} &= \frac{\text{max} - \text{min}}{2^{b} - 1} \\[8pt]
\text{zero} &= \text{min} \\[4pt]
n &= \operatorname{round}\!\left(\frac{a - \text{zero}}{\text{scale}}\right) \\[8pt]
\hat a &= n \times \text{scale} + \text{zero}
\end{aligned}
$$

$2^b$ 是线的条数；分母要减 1，是因为 4 条线之间只有 3 个空。$\operatorname{round}$ 就是四舍五入，正好在两条线中间时往上取。这个做法就叫**量化**。

## 第四步：把 16 个数都压一遍

16 个数里只有 8 种不同的取值，逐个来：

| 原值 $a$ | 出现在哪 | 离起点几格 | 编号 $n$ | 还原 $\hat a$ | 误差 |
| --- | --- | --- | --- | --- | --- |
| $-1$ | 粮油的 $k$ | $0$ | $0$ | $-1$ | $0$ |
| $0$ | 小米的 $k$、粮油的 $v$、买了的 $v$ | $1$ | $1$ | $0$ | $0$ |
| $0.2$ | 店的 $k$、买了的 $k$（两个）、买了的 $v$ | $1.2$ | $1$ | $0$ | $-0.2$ |
| $0.4$ | 店的 $v$（两个） | $1.4$ | $1$ | $0$ | $-0.4$ |
| $0.5$ | 小米的 $v$ | $1.5$ | $2$ | $1$ | $+0.5$ |
| $0.6$ | 店的 $k$ | $1.6$ | $2$ | $1$ | $+0.4$ |
| $1$ | 粮油的 $k$、小米的 $k$、小米的 $v$ | $2$ | $2$ | $1$ | $0$ |
| $2$ | 粮油的 $v$ | $3$ | $3$ | $2$ | $0$ |

$0.5$ 正好在两条线中间，按规则往上取。

<figure class="fig">
<svg viewBox="0 0 480 306" role="img" aria-label="16 个数吸附到 4 条格线上">
<text x="8.0" y="18.0" font-size="15" text-anchor="start" style="fill:var(--muted)">原值</text><line x1="40.0" y1="96.0" x2="440.0" y2="96.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="40.0" y1="178.0" x2="440.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="40.0" y1="156.0" x2="40.0" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="173.3" y1="156.0" x2="173.3" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="306.7" y1="156.0" x2="306.7" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="440.0" y1="156.0" x2="440.0" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="40.0" y1="96.0" x2="40.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="173.3" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="173.3" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="173.3" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="200.0" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="200.0" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="200.0" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="200.0" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="226.7" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="226.7" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="240.0" y1="96.0" x2="306.7" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="253.3" y1="96.0" x2="306.7" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="306.7" y1="96.0" x2="306.7" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="306.7" y1="96.0" x2="306.7" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="306.7" y1="96.0" x2="306.7" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="440.0" y1="96.0" x2="440.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><circle cx="40.0" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="40.0" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="173.3" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="173.3" cy="217.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="173.3" cy="79.0" r="5" style="fill:var(--ok)"/><circle cx="173.3" cy="228.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="173.3" cy="68.0" r="5" style="fill:var(--ok)"/><circle cx="173.3" cy="272.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="200.0" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="173.3" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="200.0" cy="79.0" r="5" style="fill:var(--accent)"/><circle cx="173.3" cy="195.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="200.0" cy="68.0" r="5" style="fill:var(--accent)"/><circle cx="173.3" cy="206.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="200.0" cy="57.0" r="5" style="fill:var(--ok)"/><circle cx="173.3" cy="261.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="226.7" cy="90.0" r="5" style="fill:var(--ok)"/><circle cx="173.3" cy="239.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="226.7" cy="79.0" r="5" style="fill:var(--ok)"/><circle cx="173.3" cy="250.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="240.0" cy="90.0" r="5" style="fill:var(--ok)"/><circle cx="306.7" cy="217.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="253.3" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="306.7" cy="195.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="306.7" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="306.7" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="306.7" cy="79.0" r="5" style="fill:var(--accent)"/><circle cx="306.7" cy="206.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="306.7" cy="68.0" r="5" style="fill:var(--ok)"/><circle cx="306.7" cy="228.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="440.0" cy="90.0" r="5" style="fill:var(--ok)"/><circle cx="440.0" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="40.0" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">−1</text><text x="173.3" y="57.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><text x="200.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="226.7" y="68.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="240.0" y="55.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.5</text><text x="253.3" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.6</text><text x="306.7" y="57.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><text x="440.0" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2</text><text x="40.0" y="208.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="173.3" y="296.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="306.7" y="252.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="440.0" y="208.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="8.0" y="296.0" font-size="15" text-anchor="start" style="fill:var(--muted)">还原值</text>
</svg>
<figcaption>图 5　2 位：4 条线。上排实心点是原值，下排空心圆是还原值，橙色连线是挪动了位置的。16 个数最后只剩 4 种取值。</figcaption>
</figure>

看橙色的线：挪得最远的是 0.5，正好半格。每个数总是去最近的那条线，所以**误差最多是半个 scale**，这里是 0.5。

压过的 $k$、$v$，记作 $\hat k$、$\hat v$，是这样：

| token | $k$ | $\hat k$ | $v$ | $\hat v$ |
| --- | --- | --- | --- | --- |
| 粮油 | $(1,\ -1)$ | $(1,\ -1)$ | $(0,\ 2)$ | $(0,\ 2)$ |
| 店 | $(0.6,\ 0.2)$ | $(1,\ 0)$ | $(0.4,\ 0.4)$ | $(0,\ 0)$ |
| 买了 | $(0.2,\ 0.2)$ | $(0,\ 0)$ | $(0.2,\ 0)$ | $(0,\ 0)$ |
| 小米 | $(1,\ 0)$ | $(1,\ 0)$ | $(0.5,\ 1)$ | $(1,\ 1)$ |

**省了多少？** 原来 16 个数 $\times$ 16 位 = 256 位。现在 16 个编号 $\times$ 2 位 = 32 位。可是只有编号还原不回去，还要存这一组共用的 scale 和 zero。假设它们也各用 16 位，又是 32 位。合计 64 位，是原来的四分之一，不是八分之一。

组越大，这点额外的开销摊得越薄。后面会讲到的 KIVI 论文是 32 个数一组：$32 \times 2 = 64$ 位编号，加上 scale 和 zero 的 32 位，一共 96 位，平均每个数 3 位。

**换成 4 位**再看一次。4 位有 $2^4 = 16$ 条线、15 个空：

$$
\text{scale} = \frac{2 - (-1)}{15} = 0.2
$$

线密了 5 倍。0.6 离起点 $(0.6 + 1) \div 0.2 = 8$ 格，还原是 $8 \times 0.2 - 1 = 0.6$，没有误差。

<figure class="fig">
<svg viewBox="0 0 480 251" role="img" aria-label="16 个数吸附到 16 条格线上">
<text x="8.0" y="18.0" font-size="15" text-anchor="start" style="fill:var(--muted)">原值</text><line x1="40.0" y1="96.0" x2="440.0" y2="96.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="40.0" y1="178.0" x2="440.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="40.0" y1="156.0" x2="40.0" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="66.7" y1="156.0" x2="66.7" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="93.3" y1="156.0" x2="93.3" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="120.0" y1="156.0" x2="120.0" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="146.7" y1="156.0" x2="146.7" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="173.3" y1="156.0" x2="173.3" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="200.0" y1="156.0" x2="200.0" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="226.7" y1="156.0" x2="226.7" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="253.3" y1="156.0" x2="253.3" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="280.0" y1="156.0" x2="280.0" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="306.7" y1="156.0" x2="306.7" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="333.3" y1="156.0" x2="333.3" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="360.0" y1="156.0" x2="360.0" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="386.7" y1="156.0" x2="386.7" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="413.3" y1="156.0" x2="413.3" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="440.0" y1="156.0" x2="440.0" y2="182.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="40.0" y1="96.0" x2="40.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="173.3" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="173.3" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="173.3" y1="96.0" x2="173.3" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="200.0" y1="96.0" x2="200.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="200.0" y1="96.0" x2="200.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="200.0" y1="96.0" x2="200.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="200.0" y1="96.0" x2="200.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="226.7" y1="96.0" x2="226.7" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="226.7" y1="96.0" x2="226.7" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="240.0" y1="96.0" x2="253.3" y2="178.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="253.3" y1="96.0" x2="253.3" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="306.7" y1="96.0" x2="306.7" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="306.7" y1="96.0" x2="306.7" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="306.7" y1="96.0" x2="306.7" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="440.0" y1="96.0" x2="440.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><circle cx="40.0" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="40.0" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="173.3" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="173.3" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="173.3" cy="79.0" r="5" style="fill:var(--ok)"/><circle cx="173.3" cy="195.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="173.3" cy="68.0" r="5" style="fill:var(--ok)"/><circle cx="173.3" cy="206.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="200.0" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="200.0" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="200.0" cy="79.0" r="5" style="fill:var(--accent)"/><circle cx="200.0" cy="195.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="200.0" cy="68.0" r="5" style="fill:var(--accent)"/><circle cx="200.0" cy="206.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="200.0" cy="57.0" r="5" style="fill:var(--ok)"/><circle cx="200.0" cy="217.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="226.7" cy="90.0" r="5" style="fill:var(--ok)"/><circle cx="226.7" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="226.7" cy="79.0" r="5" style="fill:var(--ok)"/><circle cx="226.7" cy="195.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="240.0" cy="90.0" r="5" style="fill:var(--ok)"/><circle cx="253.3" cy="195.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="253.3" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="253.3" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="306.7" cy="90.0" r="5" style="fill:var(--accent)"/><circle cx="306.7" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="306.7" cy="79.0" r="5" style="fill:var(--accent)"/><circle cx="306.7" cy="195.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="306.7" cy="68.0" r="5" style="fill:var(--ok)"/><circle cx="306.7" cy="206.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="440.0" cy="90.0" r="5" style="fill:var(--ok)"/><circle cx="440.0" cy="184.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="40.0" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">−1</text><text x="173.3" y="57.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><text x="200.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="226.7" y="68.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="240.0" y="55.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.5</text><text x="253.3" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.6</text><text x="306.7" y="57.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><text x="440.0" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2</text><text x="40.0" y="208.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="173.3" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="306.7" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="440.0" y="208.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="8.0" y="241.0" font-size="15" text-anchor="start" style="fill:var(--muted)">还原值</text>
</svg>
<figcaption>图 6　4 位：16 条线，相邻两条只差 0.2。只有 0.5 要挪动，挪到 0.6。</figcaption>
</figure>

16 个数里只有 0.5 有误差：$(0.5 + 1) \div 0.2 = 7.5$ 格，取 8，还原成 0.6，差 0.1。

15 个数一点不差，是因为例子里的数大多只有一位小数，而格子恰好是 0.2 一格，这是巧合。真实的 $k$、$v$ 没这么整齐，几乎每个数都会有误差，但还是不超过半格。

<details class="pause"><summary>停一下：换成 8 位，scale 是多少？误差最多多大？</summary>

8 位有 $2^8 = 256$ 条线、255 个空。scale 是 $3 \div 255 \approx 0.0118$，误差最多是它的一半，约 0.006。每多 1 位，线就密一倍，误差上限大约减半。

</details>

## 第五步：用压过的数，重算一遍注意力

2 位的误差看上去很大：这些数本身多在 0 到 1 之间，误差却能到 0.5。用 $\hat k$、$\hat v$ 把「小米」的注意力从头算一遍，看结果坏成什么样。

$q$ 不进 cache，现算现用，所以没有压，还是 $(1.0,\ -0.6)$。

**先算分数**，$q$ 和每个 $\hat k$ 做点积：

| token | $\hat k$ | $q_1 \hat k_1 + q_2 \hat k_2$ | 原来的分数 |
| --- | --- | --- | --- |
| 粮油 | $(1,\ -1)$ | $1.0 \times 1 + (-0.6) \times (-1) = 1.6$ | $1.6$ |
| 店 | $(1,\ 0)$ | $1.0 \times 1 + (-0.6) \times 0 = 1$ | $0.48$ |
| 买了 | $(0,\ 0)$ | $1.0 \times 0 + (-0.6) \times 0 = 0$ | $0.08$ |
| 小米 | $(1,\ 0)$ | $1.0 \times 1 + (-0.6) \times 0 = 1$ | $1$ |

「店」从 0.48 跳到 1，「买了」从 0.08 变成 0，另外两个没变。

**再算份额**，和注意力那一讲一样：除以 $\sqrt{d_k}$（每个 $k$ 有 2 个数，所以是 $\sqrt 2$），取指数，再除以总和。总和是 $3.100 + 2.028 + 1.000 + 2.028 = 8.156$：

| token | 分数 $s$ | $s / \sqrt 2$ | $e^{s/\sqrt 2}$ | 份额 | 原来的份额 |
| --- | --- | --- | --- | --- | --- |
| 粮油 | $1.6$ | $1.131$ | $3.100$ | 38.0% | 40.8% |
| 店 | $1$ | $0.707$ | $2.028$ | 24.9% | 18.5% |
| 买了 | $0$ | $0.000$ | $1.000$ | 12.3% | 13.9% |
| 小米 | $1$ | $0.707$ | $2.028$ | 24.9% | 26.7% |

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="压缩前后的注意力份额">
<line x1="46.0" y1="190.0" x2="474.0" y2="190.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="195.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="46.0" y1="156.7" x2="474.0" y2="156.7" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="161.7" font-size="13" text-anchor="end" style="fill:var(--muted)">10%</text><line x1="46.0" y1="123.3" x2="474.0" y2="123.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="128.3" font-size="13" text-anchor="end" style="fill:var(--muted)">20%</text><line x1="46.0" y1="90.0" x2="474.0" y2="90.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="95.0" font-size="13" text-anchor="end" style="fill:var(--muted)">30%</text><line x1="46.0" y1="56.7" x2="474.0" y2="56.7" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="61.7" font-size="13" text-anchor="end" style="fill:var(--muted)">40%</text><rect x="55.0" y="53.9" width="42.0" height="136.1" rx="3" style="fill:var(--accent)"/><text x="76.0" y="47.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">40.8</text><rect x="101.0" y="63.3" width="42.0" height="126.7" rx="3" style="fill:var(--accent);opacity:0.4"/><text x="122.0" y="57.3" font-size="14" text-anchor="middle" style="fill:var(--muted)">38.0</text><text x="99.0" y="210.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">粮油</text><rect x="161.0" y="128.3" width="42.0" height="61.7" rx="3" style="fill:var(--accent)"/><text x="182.0" y="122.3" font-size="14" text-anchor="middle" style="fill:var(--fg)">18.5</text><rect x="207.0" y="107.1" width="42.0" height="82.9" rx="3" style="fill:var(--accent);opacity:0.4"/><text x="228.0" y="101.1" font-size="14" text-anchor="middle" style="fill:var(--muted)">24.9</text><text x="205.0" y="210.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">店</text><rect x="267.0" y="143.5" width="42.0" height="46.5" rx="3" style="fill:var(--accent)"/><text x="288.0" y="137.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">13.9</text><rect x="313.0" y="149.1" width="42.0" height="40.9" rx="3" style="fill:var(--accent);opacity:0.4"/><text x="334.0" y="143.1" font-size="14" text-anchor="middle" style="fill:var(--muted)">12.3</text><text x="311.0" y="210.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">买了</text><rect x="373.0" y="100.9" width="42.0" height="89.1" rx="3" style="fill:var(--accent)"/><text x="394.0" y="94.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">26.7</text><rect x="419.0" y="107.1" width="42.0" height="82.9" rx="3" style="fill:var(--accent);opacity:0.4"/><text x="440.0" y="101.1" font-size="14" text-anchor="middle" style="fill:var(--muted)">24.9</text><text x="417.0" y="210.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">小米</text><rect x="150.0" y="224.0" width="13.0" height="13.0" rx="3" style="fill:var(--accent)"/><text x="169.0" y="236.0" font-size="14" text-anchor="start" style="fill:var(--muted)">原来</text><rect x="240.0" y="224.0" width="13.0" height="13.0" rx="3" style="fill:var(--accent);opacity:0.4"/><text x="259.0" y="236.0" font-size="14" text-anchor="start" style="fill:var(--muted)">压到 2 位之后</text>
</svg>
<figcaption>图 7　「小米」分给每个 token 的份额。每一对里，左边是原来的，右边是用 2 位的 <i>k</i> 重算的。「粮油」仍然第一，「店」多分到 6.4 个百分点。</figcaption>
</figure>

**最后按份额把 $\hat v$ 加起来。**「店」和「买了」的 $\hat v$ 都被压成了 $(0,\ 0)$，只剩两项：

$$
\begin{aligned}
\Delta x &= 0.380 \times (0,\ 2) + 0.249 \times (1,\ 1) \\
&= (0.249,\ 0.760 + 0.249) \\
&= (0.249,\ 1.009)
\end{aligned}
$$

加回原来的 $x = (0.5,\ 0.5)$：

$$
\begin{aligned}
x' &= (0.5 + 0.249,\ 0.5 + 1.009) \\
&= (0.749,\ 1.509)
\end{aligned}
$$

原来是 $(0.736,\ 1.657)$。

<figure class="fig">
<svg viewBox="0 0 480 342" role="img" aria-label="用压过的 k、v 算出来的小米向量">
<line x1="60.0" y1="312.0" x2="268.0" y2="312.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M276.0 312.0 L266.9 316.1 L266.9 307.9 z" style="fill:var(--line)"/><line x1="60.0" y1="312.0" x2="60.0" y2="22.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M60.0 14.4 L64.1 23.5 L55.9 23.5 z" style="fill:var(--line)"/><text x="276.0" y="332.0" font-size="15" text-anchor="end" style="fill:var(--muted)">像手机</text><text x="70.0" y="22.4" font-size="15" text-anchor="start" style="fill:var(--muted)">像粮食</text><line x1="60.0" y1="312.0" x2="134.3" y2="237.7" style="stroke:var(--muted);stroke-width:3;fill:none"/><path d="M140.0 232.0 L136.4 241.3 L130.7 235.6 z" style="fill:var(--muted)"/><line x1="60.0" y1="312.0" x2="174.4" y2="54.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><path d="M177.7 46.7 L177.7 56.7 L170.2 53.4 z" style="fill:var(--accent)"/><line x1="60.0" y1="312.0" x2="176.2" y2="77.8" style="stroke:var(--accent);stroke-width:3.4;opacity:0.45;fill:none"/><path d="M179.8 70.6 L179.4 80.6 L172.1 77.0 z" style="fill:var(--accent);opacity:0.45"/><text x="150.0" y="238.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">x</tspan><tspan> (0.5, 0.5)，45°</tspan></text><text x="191.7" y="48.7" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan font-style="italic">x</tspan><tspan>′ (0.74, 1.66)，66°，原来</tspan></text><text x="193.8" y="84.6" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan>′ (0.75, 1.51)，64°，2 位</tspan></text>
</svg>
<figcaption>图 8　灰色是注意力之前的「小米」，长的蓝箭头是原来算出的 <i>x</i>′，短一点的是用 2 位的 <i>k</i>、<i>v</i> 算出来的。两个方向几乎一样。</figcaption>
</figure>

每个数只剩 4 种取值，「小米」照样往「像粮食」那边偏：原来偏到 66°，现在 64°。

## 第六步：为什么扛得住

误差到哪里去了？分开看 $v$ 和 $k$。

**$v$ 的误差被平均掉了。** 只压 $v$，份额用原来的。看输出的第 1 个数，四个 token 的 $v$ 在这个位置上的误差依次是 0、−0.4、−0.2、+0.5，各自乘上份额再相加：

$$
\begin{aligned}
&0.408 \times 0 + 0.185 \times (-0.4) \\
&\quad + 0.139 \times (-0.2) + 0.267 \times 0.5 \\
&= 0 - 0.074 - 0.028 + 0.134 \\
&= +0.032
\end{aligned}
$$

单个数最多错 0.5，加起来只错 0.032。（第 2 个数只有「店」有误差，是 $0.185 \times (-0.4) = -0.074$，也不大。）原因有两个：每一份误差都乘了一个小于 1 的份额，而份额合计才 100%，所以最坏也不会超过 0.5；而且误差有正有负，大半互相抵消。

**$k$ 的误差只会挪动份额。** $k$ 错了，分数跟着错，份额就变。但四个份额加起来永远是 100%，不会凭空放大。这里「店」多分了 6.4 个百分点，另外三个各少 2 个上下，「粮油」还是第一，所以输出的大方向没变。

真实模型里还多一条：上下文有成千上万个 token，份额往往集中在少数几个上，其余的本来就接近 0。那些 token 的 $k$、$v$ 偏一点，对结果几乎没有影响。

**但它有限度。** 同样 16 个数，换几种位数各算一遍。中间四列是份额（%），最后一列是 $x'$ 的角度：

| 位数 | scale | 粮油 | 店 | 买了 | 小米 | 角度 |
| --- | --- | --- | --- | --- | --- | --- |
| 16（原来） | — | 40.8 | 18.5 | 13.9 | 26.7 | $66^\circ$ |
| 4 | $0.2$ | 40.8 | 18.5 | 13.9 | 26.7 | $65^\circ$ |
| 3 | $0.429$ | 41.0 | 17.5 | 13.0 | 28.5 | $66^\circ$ |
| 2 | $1$ | 38.0 | 24.9 | 12.3 | 24.9 | $64^\circ$ |
| 1 | $3$ | 32.1 | 32.1 | 3.8 | 32.1 | $72^\circ$ |

4 位那一行，份额一点没变，角度差的 1° 来自「小米」$v$ 里的 0.5 变成 0.6。3 位的角度看着比 4 位还准，是几处误差碰巧抵消了，份额其实已经变了。

到 1 位就垮了：只剩 −1 和 2 两条线，「粮油」「店」「小米」的 $k$ 全被压成同一个 $(2,\ -1)$，三个 token 分不出彼此。

真实模型的限度在哪？KIVI 论文（2024）在 Llama-2-13B 上测过，用的是阅读问答题 CoQA 的正确率，量化时每一组数都来自同一个 token：

| KV cache 的位数 | 正确率 |
| --- | --- |
| 16 位 | 66.37% |
| 4 位 | 66.73% |
| 2 位 | 52.93% |

4 位看不出损失（高出来的那一点可以当作测量的波动），2 位掉了 13 个百分点。我们的小例子 2 位还行，真实模型却不行，差别在哪？在真实的数里，有几个大得离谱。

## 第七步：一个特别大的数，把格线全撑开

比周围的数大很多的数，叫**离群值**。往那 16 个数里加一个 8，还是用 4 位，看会怎样。

最小的还是 −1，最大的从 2 变成 8：

$$
\text{scale} = \frac{8 - (-1)}{15} = 0.6
$$

原来一格是 0.2，现在是 0.6，误差上限也跟着变成 3 倍。

<figure class="fig">
<svg viewBox="0 0 480 334" role="img" aria-label="加入一个离群值之后的格线">
<line x1="40.0" y1="124.0" x2="440.0" y2="124.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="40.0" y1="206.0" x2="440.0" y2="206.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="40.0" y1="184.0" x2="40.0" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="66.7" y1="184.0" x2="66.7" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="93.3" y1="184.0" x2="93.3" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="120.0" y1="184.0" x2="120.0" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="146.7" y1="184.0" x2="146.7" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="173.3" y1="184.0" x2="173.3" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="200.0" y1="184.0" x2="200.0" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="226.7" y1="184.0" x2="226.7" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="253.3" y1="184.0" x2="253.3" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="280.0" y1="184.0" x2="280.0" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="306.7" y1="184.0" x2="306.7" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="333.3" y1="184.0" x2="333.3" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="360.0" y1="184.0" x2="360.0" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="386.7" y1="184.0" x2="386.7" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="413.3" y1="184.0" x2="413.3" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="440.0" y1="184.0" x2="440.0" y2="210.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="40.0" y1="124.0" x2="40.0" y2="206.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="84.4" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="84.4" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="84.4" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="93.3" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="93.3" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="93.3" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="93.3" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="102.2" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="102.2" y1="124.0" x2="93.3" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="106.7" y1="124.0" x2="120.0" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="111.1" y1="124.0" x2="120.0" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="128.9" y1="124.0" x2="120.0" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="128.9" y1="124.0" x2="120.0" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="128.9" y1="124.0" x2="120.0" y2="206.0" style="stroke:var(--warn);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="173.3" y1="124.0" x2="173.3" y2="206.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><line x1="440.0" y1="124.0" x2="440.0" y2="206.0" style="stroke:var(--muted);stroke-width:1.4;opacity:0.75;fill:none"/><circle cx="40.0" cy="118.0" r="5" style="fill:var(--accent)"/><circle cx="40.0" cy="212.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="84.4" cy="118.0" r="5" style="fill:var(--accent)"/><circle cx="93.3" cy="245.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="84.4" cy="107.0" r="5" style="fill:var(--ok)"/><circle cx="93.3" cy="256.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="84.4" cy="96.0" r="5" style="fill:var(--ok)"/><circle cx="93.3" cy="300.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="93.3" cy="85.0" r="5" style="fill:var(--accent)"/><circle cx="93.3" cy="212.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="93.3" cy="74.0" r="5" style="fill:var(--accent)"/><circle cx="93.3" cy="223.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="93.3" cy="63.0" r="5" style="fill:var(--accent)"/><circle cx="93.3" cy="234.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="93.3" cy="52.0" r="5" style="fill:var(--ok)"/><circle cx="93.3" cy="289.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="102.2" cy="118.0" r="5" style="fill:var(--ok)"/><circle cx="93.3" cy="267.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="102.2" cy="107.0" r="5" style="fill:var(--ok)"/><circle cx="93.3" cy="278.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="106.7" cy="96.0" r="5" style="fill:var(--ok)"/><circle cx="120.0" cy="245.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="111.1" cy="85.0" r="5" style="fill:var(--accent)"/><circle cx="120.0" cy="223.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="128.9" cy="118.0" r="5" style="fill:var(--accent)"/><circle cx="120.0" cy="212.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="128.9" cy="107.0" r="5" style="fill:var(--accent)"/><circle cx="120.0" cy="234.0" r="4.4" style="fill:var(--paper);stroke:var(--accent);stroke-width:2"/><circle cx="128.9" cy="96.0" r="5" style="fill:var(--ok)"/><circle cx="120.0" cy="256.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="173.3" cy="118.0" r="5" style="fill:var(--ok)"/><circle cx="173.3" cy="212.0" r="4.4" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="440.0" cy="118.0" r="5" style="fill:var(--warn)"/><circle cx="440.0" cy="212.0" r="4.4" style="fill:var(--paper);stroke:var(--warn);stroke-width:2"/><text x="440.0" y="107.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">8</text><text x="40.0" y="236.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="93.3" y="324.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.2</text><text x="120.0" y="280.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.8</text><text x="173.3" y="236.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="440.0" y="236.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><line x1="40.0" y1="24.0" x2="173.3" y2="24.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="40.0" y1="19.0" x2="40.0" y2="29.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="173.3" y1="19.0" x2="173.3" y2="29.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="183.3" y="29.0" font-size="15" text-anchor="start" style="fill:var(--muted)">原来的 16 个数都挤在这一段</text>
</svg>
<figcaption>图 9　还是 4 位、16 条线，多了一个 8（橙点），格线就被撑到 0.6 一格。左边 16 个数只用到其中 4 条。</figcaption>
</figure>

看左边那一小段。原来的 16 个数都在 −1 到 2 之间，这一段现在只有 6 条线，真正用到的只有 4 条。结果 0、0.2、0.4 都变成了 0.2，而 0.5、0.6、1 都变成了 0.8。花了 4 位，只得到 2 位的效果。右边那些线，全是为 8 这一个数铺的，中间空着没人用。

办法也就清楚了：**别让大数和小数共用一组格线。** 一组数共用一个 scale 和 zero，只要分组时让大数自己待在一组，它就撑不到别人。

那该怎么分？要看大数长在哪里。

## 第八步：K 按通道分组，V 按 token 分组

### K：大数总在固定的几列

把所有 token 的 $k$ 一行一个排成表，就是矩阵 $K$。表里的一列，是每个 $k$ 的同一个位置上的数，叫一个**通道**。

KIVI 和 KVQuant 两篇论文把真实模型的 $K$ 画了出来，看到同一件事：有几个固定的通道，几乎对每个 token 都特别大。

（KVQuant 还发现，这个规律在 RoPE 旋转之前最整齐。旋转会把成对的两个通道混在一起，大数就没那么固定了，所以他们存的是没转过的 $k$，用的时候再转。）

照这个样子，给每个 $k$ 添第 3 个通道，数值都在 8 左右（示意）。为了只看前两个通道受了多少连累，让 $q$ 的第 3 个数是 0，也就是 $q = (1.0,\ -0.6,\ 0)$。这样第 3 个通道不影响分数。（$k$ 有了 3 个数，本来该除以 $\sqrt 3$。这里仍然除以 $\sqrt 2$，好让正确的份额和前面一模一样，方便对比。）

还是压到 2 位，每组 4 条线。

**按 token 分组**，一行一组：

| token | $k$ | scale | 还原 |
| --- | --- | --- | --- |
| 粮油 | $(1,-1,8)$ | $(8 - (-1)) \div 3 = 3$ | $(2,-1,8)$ |
| 店 | $(0.6,0.2,7.7)$ | $(7.7 - 0.2) \div 3 = 2.5$ | $(0.2,0.2,7.7)$ |
| 买了 | $(0.2,0.2,8.6)$ | $(8.6 - 0.2) \div 3 = 2.8$ | $(0.2,0.2,8.6)$ |
| 小米 | $(1,0,8.1)$ | $(8.1 - 0) \div 3 = 2.7$ | $(0,0,8.1)$ |

拿「小米」这一行细看：4 条线在 0、2.7、5.4、8.1，1 离 0 最近，于是变成了 0。每一行都有那个 8 左右的大数，哪一行都躲不开。

**按通道分组**，一列一组：

| <span style="white-space:nowrap">通道</span> | 四个 token 的数 | scale | 还原 |
| --- | --- | --- | --- |
| 1 | $1,0.6,0.2,1$ | $(1 - 0.2) \div 3 = 0.267$ | $1,0.73,0.2,1$ |
| 2 | $-1,0.2,0.2,0$ | $(0.2 - (-1)) \div 3 = 0.4$ | $-1,0.2,0.2,0.2$ |
| 3 | $8,7.7,8.6,8.1$ | $(8.6 - 7.7) \div 3 = 0.3$ | $8,7.7,8.6,8$ |

拿通道 1 细看：4 条线在 0.2、0.47、0.73、1，0.6 正好在中间两条的正中，往上取，变成 0.73，只差 0.13。第 3 个通道的大数自己一组，它们彼此差不多，格子反而很细，前两个通道不再受连累。

<figure class="fig">
<svg viewBox="0 0 480 234" role="img" aria-label="K 的两种分组方式和各自的误差">
<text x="50.0" y="16.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">按 token 分组（一行一组）</text><text x="82.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 1</text><text x="146.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 2</text><text x="210.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 3</text><text x="42.0" y="77.0" font-size="15" text-anchor="end" style="fill:var(--fg)">粮油</text><rect x="55.0" y="55.0" width="54.0" height="34.0" rx="3" style="fill:var(--warn);opacity:0.62"/><text x="82.0" y="69.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">1</text><text x="82.0" y="86.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 2</text><text x="146.0" y="77.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><text x="210.0" y="77.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">8</text><text x="42.0" y="121.0" font-size="15" text-anchor="end" style="fill:var(--fg)">店</text><rect x="55.0" y="99.0" width="54.0" height="34.0" rx="3" style="fill:var(--warn);opacity:0.32"/><text x="82.0" y="113.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">0.6</text><text x="82.0" y="130.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0.2</text><text x="146.0" y="121.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="210.0" y="121.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">7.7</text><text x="42.0" y="165.0" font-size="15" text-anchor="end" style="fill:var(--fg)">买了</text><text x="82.0" y="165.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="146.0" y="165.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="210.0" y="165.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">8.6</text><text x="42.0" y="209.0" font-size="15" text-anchor="end" style="fill:var(--fg)">小米</text><rect x="55.0" y="187.0" width="54.0" height="34.0" rx="3" style="fill:var(--warn);opacity:0.62"/><text x="82.0" y="201.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">1</text><text x="82.0" y="218.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0</text><text x="146.0" y="209.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="210.0" y="209.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">8.1</text><rect x="51.5" y="52.0" width="189.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:2;fill:none"/><rect x="51.5" y="96.0" width="189.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:2;fill:none"/><rect x="51.5" y="140.0" width="189.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:2;fill:none"/><rect x="51.5" y="184.0" width="189.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="276.0" y="16.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">按通道分组（一列一组）</text><text x="308.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 1</text><text x="372.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 2</text><text x="436.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 3</text><text x="308.0" y="77.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="372.0" y="77.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><text x="436.0" y="77.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">8</text><rect x="281.0" y="99.0" width="54.0" height="34.0" rx="3" style="fill:var(--warn);opacity:0.19"/><text x="308.0" y="113.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">0.6</text><text x="308.0" y="130.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0.73</text><text x="372.0" y="121.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="436.0" y="121.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">7.7</text><text x="308.0" y="165.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="372.0" y="165.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="436.0" y="165.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">8.6</text><text x="308.0" y="209.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="345.0" y="187.0" width="54.0" height="34.0" rx="3" style="fill:var(--warn);opacity:0.22"/><text x="372.0" y="201.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">0</text><text x="372.0" y="218.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0.2</text><rect x="409.0" y="187.0" width="54.0" height="34.0" rx="3" style="fill:var(--warn);opacity:0.17"/><text x="436.0" y="201.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">8.1</text><text x="436.0" y="218.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 8</text><rect x="278.0" y="51.5" width="60.0" height="173.0" rx="7" style="stroke:var(--accent);stroke-width:2;fill:none"/><rect x="342.0" y="51.5" width="60.0" height="173.0" rx="7" style="stroke:var(--accent);stroke-width:2;fill:none"/><rect x="406.0" y="51.5" width="60.0" height="173.0" rx="7" style="stroke:var(--accent);stroke-width:2;fill:none"/>
</svg>
<figcaption>图 10　同一张 <i>K</i> 表、同样 2 位，一个蓝框是一组。小字是原值，箭头后面是还原值，橙色越浓误差越大。左边每个框里都有一个 8 左右的大数；右边大数自己待在一个框里。</figcaption>
</figure>

用两种还原值各算一遍分数和份额（算法和第五步一样）：

| token | 正确的份额 | 按 token 分组 | 按通道分组 |
| --- | --- | --- | --- |
| 粮油 | 40.8% | 66.9% | 41.0% |
| 店 | 18.5% | 11.3% | 20.4% |
| 买了 | 13.9% | 11.3% | 14.0% |
| 小米 | 26.7% | 10.6% | 24.6% |

按 token 分组，「小米」自己的份额从 26.7% 掉到 10.6%，「粮油」涨到 66.9%。按通道分组，每一项最多差 2.1 个百分点。两边都是 2 位，只是分组的方向不同。

### V：大数不能连累重要的 token

$V$ 没有这种规律。KIVI 说看不出明显的规律；KVQuant 说大数有的在某些通道，有的在某些 token，也没有 $K$ 那么极端。那 $V$ 该怎么分？

从用法上想。第六步说过，$v$ 是按份额加起来的，份额大的几个 token，$v$ 必须准；份额接近 0 的，错了也没关系。所以要防的是：一个不重要的 token 里有个大数，把重要的 token 连累了。

例子：那句话其实是「**我**在粮油店……」。在表的最前面补上「我」这一行，假设它的 $v = (6,\ 9)$，特别大，但「小米」分给它的份额几乎是 0（示意）。正确的输出就还是原来的 $\Delta x \approx (0.236,\ 1.157)$。

**按通道分组**，2 位。通道 1 从 0 到 6，scale 是 $6 \div 3 = 2$，线在 0、2、4、6。另外四个 token 的 0、0.4、0.2、0.5 全被吸到 0。通道 2 从 0 到 9，scale 是 3，「粮油」的 2 变成 3，「店」的 0.4 和「小米」的 1 变成 0。这样「店」「买了」「小米」都成了 $(0,\ 0)$，按份额加起来只剩「粮油」一项：

$$
0.4084 \times (0,\ 3) = (0,\ 1.225)
$$

第 1 个数从 0.236 变成 0，「像手机」那部分一点不剩。害它的是「我」，一个几乎没人看的 token。

**按 token 分组**，「我」自己一组，再大也只影响自己。

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="V 的两种分组方式和各自的误差">
<text x="56.0" y="16.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">按通道分组</text><text x="94.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 1</text><text x="170.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 2</text><text x="48.0" y="76.0" font-size="15" text-anchor="end" style="fill:var(--fg)">我</text><text x="94.0" y="76.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">6</text><text x="170.0" y="76.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">9</text><text x="48.0" y="118.0" font-size="15" text-anchor="end" style="fill:var(--fg)">粮油</text><text x="94.0" y="118.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="137.0" y="97.0" width="66.0" height="32.0" rx="3" style="fill:var(--warn);opacity:0.62"/><text x="170.0" y="110.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">2</text><text x="170.0" y="127.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 3</text><text x="48.0" y="160.0" font-size="15" text-anchor="end" style="fill:var(--fg)">店</text><rect x="61.0" y="139.0" width="66.0" height="32.0" rx="3" style="fill:var(--warn);opacity:0.32"/><text x="94.0" y="152.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="94.0" y="169.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0</text><rect x="137.0" y="139.0" width="66.0" height="32.0" rx="3" style="fill:var(--warn);opacity:0.32"/><text x="170.0" y="152.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="170.0" y="169.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0</text><text x="48.0" y="202.0" font-size="15" text-anchor="end" style="fill:var(--fg)">买了</text><rect x="61.0" y="181.0" width="66.0" height="32.0" rx="3" style="fill:var(--warn);opacity:0.22"/><text x="94.0" y="194.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="94.0" y="211.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0</text><text x="170.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="48.0" y="244.0" font-size="15" text-anchor="end" style="fill:var(--fg)">小米</text><rect x="61.0" y="223.0" width="66.0" height="32.0" rx="3" style="fill:var(--warn);opacity:0.37"/><text x="94.0" y="236.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">0.5</text><text x="94.0" y="253.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0</text><rect x="137.0" y="223.0" width="66.0" height="32.0" rx="3" style="fill:var(--warn);opacity:0.62"/><text x="170.0" y="236.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">1</text><text x="170.0" y="253.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">→ 0</text><rect x="58.0" y="51.5" width="72.0" height="207.0" rx="7" style="stroke:var(--ok);stroke-width:2;fill:none"/><rect x="134.0" y="51.5" width="72.0" height="207.0" rx="7" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="296.0" y="16.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">按 token 分组</text><text x="334.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 1</text><text x="410.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">通道 2</text><text x="334.0" y="76.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">6</text><text x="410.0" y="76.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">9</text><text x="334.0" y="118.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="410.0" y="118.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><text x="334.0" y="160.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="410.0" y="160.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="334.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.2</text><text x="410.0" y="202.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="334.0" y="244.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><text x="410.0" y="244.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="297.5" y="52.0" width="149.0" height="38.0" rx="7" style="stroke:var(--ok);stroke-width:2;fill:none"/><rect x="297.5" y="94.0" width="149.0" height="38.0" rx="7" style="stroke:var(--ok);stroke-width:2;fill:none"/><rect x="297.5" y="136.0" width="149.0" height="38.0" rx="7" style="stroke:var(--ok);stroke-width:2;fill:none"/><rect x="297.5" y="178.0" width="149.0" height="38.0" rx="7" style="stroke:var(--ok);stroke-width:2;fill:none"/><rect x="297.5" y="220.0" width="149.0" height="38.0" rx="7" style="stroke:var(--ok);stroke-width:2;fill:none"/>
</svg>
<figcaption>图 11　多了一行「我」的 <i>V</i> 表。左边「我」的大数撑开了整列的格线，下面 4 个 token 全跟着错；右边它自己一组，影响不到别人。</figcaption>
</figure>

（右边没有误差，是因为例子里每行只有 2 个数，正好落在最低和最高两条线上。真实模型一组有几十个数，每组都会有误差，但「我」的大数出不了自己那一组，这一点不变。）

### 论文里的对照

KIVI 把四种组合都试了一遍，还是 Llama-2-13B 在 CoQA 上的正确率：

| 位数 | $K$ 怎么分组 | $V$ 怎么分组 | 正确率 |
| --- | --- | --- | --- |
| 16 | — | — | 66.37% |
| 2 | 按 token | 按 token | 52.93% |
| 2 | **按通道** | **按 token** | **63.53%** |
| 2 | 按通道 | 按通道 | 2.88% |
| 2 | 按 token | 按通道 | 2.80% |

$V$ 按通道分，模型直接崩掉。$K$ 从按 token 改成按通道，从 52.93% 回到 63.53%。

还有一个实际的麻烦。按 token 分组很方便，来一个压一个；按通道分组，一组要凑齐许多 token 的同一个通道，可 token 是一个一个来的。KIVI 的办法是让新来的 $k$ 先按 16 位存着，攒满 128 个 token，再按每 32 个一组压掉；$v$ 也留着最近的 128 个 token 不压。这样离得最近、常常最要紧的一段大多还是原样，正确率也回到 66.23%，和不压几乎一样。

KVQuant 也是 $K$ 按通道、$V$ 按 token，另外多做一步：把最极端的约 1% 的数挑出来，单独按原精度存，剩下的再压。几样办法合起来，压到 3 位，模型的困惑度（预测下一个 token 有多拿不准，越低越好，模型评测那一讲会讲）只升了不到 0.1。

<details class="pause"><summary>停一下：在图 10 里，如果大数不在第 3 列，而是「店」这一行的三个数都特别大，该怎么分组？</summary>

按 token 分组。「店」自己一行一组，另外三行的格线不受影响。如果按通道分组，每一列都有「店」的一个大数，三列的格线全被撑开。规则只有一条：让大数自己待在一组。

</details>

## 第九步：MLA：不压每个数，而是少存几个数

量化动的是每个数的位数，数的个数没变。DeepSeek-V2（2024）提出的 **MLA**（Multi-head Latent Attention）动的是个数。

先看 $k$ 和 $v$ 是怎么来的。一个 token 要存 $k$ 的 2 个数、$v$ 的 2 个数，共 4 个。可它们都是从同一个 $x$ 算出来的：

$$
\begin{aligned}
k &= (x_1 + x_2,\ x_1 - x_2) \\
v &= (x_1,\ 2x_2)
\end{aligned}
$$

$x$ 只有 2 个数。知道这 2 个数，4 个数全都能算出来。存 4 个，有一半是多余的。

真实模型里多余得更厉害。DeepSeek-V2 的 $x$ 有 5120 个数，有 128 个头，每个头的 $k$、$v$ 各 128 个数。如果各头都存自己的，每一层每个 token 要存 $2 \times 128 \times 128 = 32,768$ 个数，而它们全都来自那 5120 个。

MLA 的做法是只存一个短向量 $c$，叫**潜向量**（latent），用的时候再展开：

$$
\begin{aligned}
c &= W_D\,x &&\text{（压短，存下来）} \\
k &= W_{UK}\,c &&\text{（展开成 } k\text{）} \\
v &= W_{UV}\,c &&\text{（展开成 } v\text{）}
\end{aligned}
$$

下标 D 是 down，U 是 up。

在我们的例子里，让 $c$ 存这两个数：$c = (x_1 + x_2,\ x_2)$。$k$、$v$ 都能从它算回来：

$$
\begin{aligned}
k_1 &= x_1 + x_2 = c_1 \\
k_2 &= x_1 - x_2 \\
&= (x_1 + x_2) - 2x_2 = c_1 - 2c_2 \\[6pt]
v_1 &= x_1 \\
&= (x_1 + x_2) - x_2 = c_1 - c_2 \\
v_2 &= 2x_2 = 2c_2
\end{aligned}
$$

把每一行的系数抄进矩阵，就是：

$$
W_D = \begin{pmatrix} 1 & 1 \\ 0 & 1 \end{pmatrix}
$$

$$
W_{UK} = \begin{pmatrix} 1 & 0 \\ 1 & -2 \end{pmatrix}
$$

$$
W_{UV} = \begin{pmatrix} 1 & -1 \\ 0 & 2 \end{pmatrix}
$$

拿「小米」走一遍，$x = (0.5,\ 0.5)$。先压：

$$
c = (0.5 + 0.5,\ 0.5) = (1,\ 0.5)
$$

再展开，每一行和 $c$ 对应相乘再相加：

$$
\begin{aligned}
k_1 &= 1 \times 1 + 0 \times 0.5 = 1 \\
k_2 &= 1 \times 1 + (-2) \times 0.5 = 0 \\[6pt]
v_1 &= 1 \times 1 + (-1) \times 0.5 = 0.5 \\
v_2 &= 0 \times 1 + 2 \times 0.5 = 1
\end{aligned}
$$

也就是 $k = (1,\ 0)$，$v = (0.5,\ 1)$，和原来的一模一样。

<figure class="fig">
<svg viewBox="0 0 480 194" role="img" aria-label="小米的 x 先压成 c，再展开成 k 和 v">
<rect x="20.0" y="78.0" width="58.0" height="32.0" rx="4" style="fill:var(--muted);opacity:0.16"/><rect x="20.0" y="78.0" width="58.0" height="32.0" rx="4" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="49.0" y="99.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="20.0" y="114.0" width="58.0" height="32.0" rx="4" style="fill:var(--muted);opacity:0.16"/><rect x="20.0" y="114.0" width="58.0" height="32.0" rx="4" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="49.0" y="135.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><text x="49.0" y="68.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><line x1="86.0" y1="112.0" x2="164.0" y2="112.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M172.0 112.0 L162.9 116.1 L162.9 107.9 z" style="fill:var(--muted)"/><text x="128.0" y="102.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">W</tspan><tspan font-size="11.5" dy="4">D</tspan></text><rect x="182.0" y="78.0" width="58.0" height="32.0" rx="4" style="fill:var(--fg);opacity:0.16"/><rect x="182.0" y="78.0" width="58.0" height="32.0" rx="4" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="211.0" y="99.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="182.0" y="114.0" width="58.0" height="32.0" rx="4" style="fill:var(--fg);opacity:0.16"/><rect x="182.0" y="114.0" width="58.0" height="32.0" rx="4" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="211.0" y="135.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><text x="211.0" y="68.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--fg)"><tspan font-style="italic">c</tspan></text><text x="211.0" y="170.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">只存这 2 个数</text><line x1="248.0" y1="102.0" x2="344.7" y2="57.4" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M352.0 54.0 L345.4 61.5 L342.0 54.1 z" style="fill:var(--accent)"/><text x="290.0" y="48.0" font-size="16" text-anchor="middle" style="fill:var(--accent)"><tspan font-style="italic">W</tspan><tspan font-size="11.5" dy="4">UK</tspan></text><line x1="248.0" y1="122.0" x2="344.3" y2="147.9" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M352.0 150.0 L342.1 151.6 L344.2 143.7 z" style="fill:var(--ok)"/><text x="306.0" y="164.0" font-size="16" text-anchor="middle" style="fill:var(--ok)"><tspan font-style="italic">W</tspan><tspan font-size="11.5" dy="4">UV</tspan></text><rect x="362.0" y="18.0" width="58.0" height="32.0" rx="4" style="fill:var(--accent);opacity:0.16"/><rect x="362.0" y="18.0" width="58.0" height="32.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="391.0" y="39.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="362.0" y="54.0" width="58.0" height="32.0" rx="4" style="fill:var(--accent);opacity:0.16"/><rect x="362.0" y="54.0" width="58.0" height="32.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="391.0" y="75.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><text x="434.0" y="58.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--accent)"><tspan font-style="italic">k</tspan></text><rect x="362.0" y="114.0" width="58.0" height="32.0" rx="4" style="fill:var(--ok);opacity:0.16"/><rect x="362.0" y="114.0" width="58.0" height="32.0" rx="4" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="391.0" y="135.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="362.0" y="150.0" width="58.0" height="32.0" rx="4" style="fill:var(--ok);opacity:0.16"/><rect x="362.0" y="150.0" width="58.0" height="32.0" rx="4" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="391.0" y="171.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><text x="434.0" y="154.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--ok)"><tspan font-style="italic">v</tspan></text>
</svg>
<figcaption>图 12　「小米」这一行：<i>x</i> 先乘 <i>W</i><sub>D</sub> 变成 <i>c</i>，存下来；要用时乘 <i>W</i><sub>UK</sub> 得到 <i>k</i>，乘 <i>W</i><sub>UV</sub> 得到 <i>v</i>。</figcaption>
</figure>

四个 token 都这样做：

| token | $x$ | 存下来的 $c$ | 展开的 $k$，$v$ |
| --- | --- | --- | --- |
| 粮油 | $(0,\ 1)$ | $(1,\ 1)$ | $(1,\ -1)$，$(0,\ 2)$ |
| 店 | $(0.4,\ 0.2)$ | $(0.6,\ 0.2)$ | $(0.6,\ 0.2)$，$(0.4,\ 0.4)$ |
| 买了 | $(0.2,\ 0)$ | $(0.2,\ 0)$ | $(0.2,\ 0.2)$，$(0.2,\ 0)$ |
| 小米 | $(0.5,\ 0.5)$ | $(1,\ 0.5)$ | $(1,\ 0)$，$(0.5,\ 1)$ |

原来存 16 个数，现在存 $4 \times 2 = 8$ 个，一个误差都没有。（例子里的 $x$ 本来就只有 2 个数，所以 $c$ 和 $x$ 一样长。真实模型里，$c$ 比 $x$ 还要短得多。）

<details class="pause"><summary>停一下：如果 <i>c</i> 只留 1 个数，比如只存 <i>x</i><sub>1</sub> + <i>x</i><sub>2</sub>，还能还原出所有的 <i>k</i> 吗？</summary>

不能。「粮油」的 $x_1 + x_2 = 0 + 1 = 1$，「小米」的是 $0.5 + 0.5 = 1$，两个 token 存下来的 $c$ 相同。展开用的又是同一个矩阵，算出来的 $k$ 一定相同。可它们的 $k$ 本来一个是 $(1,\ -1)$，一个是 $(1,\ 0)$。$c$ 太短，就分不清谁是谁了。

</details>

所以 $c$ 的长度要权衡：太短会丢东西，太长省得少。DeepSeek-V2 取 512，是 $x$ 的十分之一，不可能什么都留住。它能用，是因为这三个矩阵是和整个模型**一起从头训练**的：训练会把后面用得上的东西留在这 512 个数里。这种「先压到很短、再展开」的矩阵乘法叫**低秩**分解，LoRA 那一讲还会再见到。

## 第十步：展开也可以省掉

存 $c$ 省了显存，但还有个问题。每写一个 token，都要把 cache 里所有的 $c$ 展开成 $k$ 才能算分数，这又多出一大堆计算。

换一下顺序，就不用展开。看分数是怎么算的。由 $W_{UK}$ 的两行，$k_1 = c_1$，$k_2 = c_1 - 2c_2$，代进点积：

$$
\begin{aligned}
q \cdot k &= q_1 k_1 + q_2 k_2 \\
&= q_1 c_1 + q_2 (c_1 - 2c_2) \\
&= (q_1 + q_2)\,c_1 + (-2q_2)\,c_2
\end{aligned}
$$

最后一行里，两个括号只和 $q$ 有关，和是哪个 token 无关。所以先把它们算好，记作 $\tilde q$：

$$
\begin{aligned}
\tilde q &= (q_1 + q_2,\ -2q_2) \\
&= (1.0 - 0.6,\ -2 \times (-0.6)) \\
&= (0.4,\ 1.2)
\end{aligned}
$$

写成矩阵就是 $\tilde q = W_{UK}^{\top}\,q$（$\top$ 是转置，行和列对调）。然后拿 $\tilde q$ 直接和每个 $c$ 做点积：

| token | $c$ | $\tilde q \cdot c$ | 原来的 $q \cdot k$ |
| --- | --- | --- | --- |
| 粮油 | $(1,\ 1)$ | $0.4 \times 1 + 1.2 \times 1 = 1.6$ | $1.6$ |
| 店 | $(0.6,\ 0.2)$ | $0.4 \times 0.6 + 1.2 \times 0.2 = 0.48$ | $0.48$ |
| 买了 | $(0.2,\ 0)$ | $0.4 \times 0.2 + 1.2 \times 0 = 0.08$ | $0.08$ |
| 小米 | $(1,\ 0.5)$ | $0.4 \times 1 + 1.2 \times 0.5 = 1$ | $1$ |

分数一个不差。4 个 token 的 $k$ 一个都没有展开，只是把 $q$ 变了一次。

$v$ 那边也一样。每个 $v$ 都是同一个 $W_{UV}$ 乘上自己的 $c$，先各自展开再按份额相加，和先按份额相加再展开，结果相同。所以先把 $c$ 按份额加起来，最后只展开一次：

$$
\begin{aligned}
&0.408 \times (1,\ 1) \\
&+ 0.185 \times (0.6,\ 0.2) \\
&+ 0.139 \times (0.2,\ 0) \\
&+ 0.267 \times (1,\ 0.5) \\
&= (0.814,\ 0.579)
\end{aligned}
$$

乘 $W_{UV}$：$(0.814 - 0.579,\ 2 \times 0.579) = (0.235,\ 1.158)$，就是原来的 $\Delta x = (0.236,\ 1.157)$，末位的差是四舍五入。

**位置怎么办？** RoPE 要让每个 $k$ 按自己的位置转一个角度，每个 token 转得不一样，$\tilde q$ 就没法只算一次了。DeepSeek-V2 把位置单独拿出来：$c$ 不转，另外给每个 token 多存 64 个数，专门带着位置去转。所以每层每个 token 一共存 $512 + 64 = 576$ 个数。

<figure class="fig">
<svg viewBox="0 0 480 176" role="img" aria-label="每层每个 token 要存多少个数">
<text x="106.0" y="29.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">MHA</text><text x="106.0" y="47.0" font-size="13" text-anchor="end" style="fill:var(--muted)">每个头各存一份</text><rect x="116.0" y="14.0" width="140.0" height="34.0" rx="2" style="fill:var(--accent)"/><rect x="256.0" y="14.0" width="140.0" height="34.0" rx="2" style="fill:var(--ok)"/><text x="406.0" y="37.0" font-size="16" text-anchor="start" style="fill:var(--fg)">32,768</text><text x="106.0" y="85.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">GQA</text><text x="106.0" y="103.0" font-size="13" text-anchor="end" style="fill:var(--muted)">8 个 KV 头</text><rect x="116.0" y="70.0" width="8.8" height="34.0" rx="2" style="fill:var(--accent)"/><rect x="124.8" y="70.0" width="8.8" height="34.0" rx="2" style="fill:var(--ok)"/><text x="143.5" y="93.0" font-size="16" text-anchor="start" style="fill:var(--fg)">2,048</text><text x="106.0" y="141.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">MLA</text><text x="106.0" y="159.0" font-size="13" text-anchor="end" style="fill:var(--muted)">512 + 64</text><rect x="116.0" y="126.0" width="4.9" height="34.0" rx="2" style="fill:var(--fg)"/><text x="130.9" y="149.0" font-size="16" text-anchor="start" style="fill:var(--fg)">576</text>
</svg>
<figcaption>图 13　128 个头、每头 128 个数时，每层每个 token 要存的数。蓝色是 <i>k</i>，绿色是 <i>v</i>，MLA 只存一份合在一起的。</figcaption>
</figure>

MLA 存的数是标准多头（MHA，每个头各存一份）的 $1/57$，是 8 个 KV 头的 GQA 的 $1/3.6$。

质量呢？报告里做过对照：两个约 2500 亿参数的模型，只有注意力的做法不同，MLA 存的数是 MHA 的 4%，MMLU（一套考各科知识的选择题）得分 59.0，MHA 是 57.5。

代价是结构要在训练时就定下来。量化可以直接用在训好的模型上；要把训好的模型改成 MLA，得换掉一部分矩阵、再补训一段（TransMLA、MHA2MLA 这两项 2025 年的研究就在做这件事）。

## 合起来：两条路可以相乘

KV cache 的大小 = 数的个数 × 每个数的位数。MLA 减少前一个，量化减少后一个，两边互不妨碍，省下的倍数可以相乘。DeepSeek-V2 就是两样一起用的，和它的上一代 DeepSeek 67B 比一比，都看一个 token：

- **个数。** DeepSeek 67B 有 95 层、8 个 KV 头、每头 128 个数：$2 \times 95 \times 8 \times 128 = 194,560$ 个。DeepSeek-V2 有 60 层：$60 \times 576 = 34,560$ 个，是前者的 $17.76\%$。
- **位数。** DeepSeek-V2 上线时又把 cache 量化到平均 6 位，是 16 位的 $6/16 = 37.5\%$。
- **相乘。** $17.76\% \times 37.5\% = 6.7\%$。

也就是少了 93.3%。报告里写的正是 93.3%。（报告没有列出算法，上面是按公开参数推算的。）

几个模型读满 128K 时的 KV cache（按式子推算，没有算 scale 和 zero 的开销）：

| 模型 | 每个 token 存几个数 | 位数 | 128K 时的大小 |
| --- | --- | --- | --- |
| Llama-3.1-8B，GQA | 65,536 | 16 | 17.2 GB |
| Llama-3.1-70B，假设 64 个头各存一份 | 1,310,720 | 16 | 343.6 GB |
| Llama-3.1-70B，GQA（实际） | 163,840 | 16 | 42.9 GB |
| Llama-3.1-70B，GQA + 4 位 | 163,840 | 4 | 10.7 GB |
| DeepSeek-V2，MLA | 34,560 | 16 | 9.1 GB |
| DeepSeek-V2，MLA + 平均 6 位 | 34,560 | 6 | 3.4 GB |

最后回到开头那台 24 GB 的电脑。把 Llama-3.1-8B 的 cache 压到 4 位，每 32 个数一组，加上 scale 和 zero 是 $32 \times 4 + 32 = 160$ 位，平均每个数 5 位：

$$
17.2 \times \frac{5}{16} \approx 5.4\ \text{GB}
$$

加上 16 GB 的参数是 21.4 GB，放得下了（原来要 33.2 GB）。读一遍从 17.0 ms 降到 5.3 ms，写一个 token 从 32.9 ms 降到 21.2 ms（都是只算搬运的推算）。

在自己电脑上也能用。llama.cpp 默认用 16 位存 KV cache，启动时加上 `--cache-type-k q8_0 --cache-type-v q8_0` 就换成 8 位，也可以选 4 位的 `q4_0`。不过压和还原本身也要花时间，上下文短、显存又够的时候，不压可能反而更快。

## 实验里讲了什么

0. **哪些要重算。** 逐个写 token，对比不存和存下来各要算几组 $k$、$v$，cache 里有几个数。
1. **铺格线。** 本文的 16 个数，拖位数看它们吸附到哪条线上；加一个离群值，看格线怎么被撑开。
2. **重算注意力。** 用压过的 $k$、$v$ 算份额和输出，可以只压其中一样；还可以换成 12 个 token 的例子。
3. **分组。** 本文的小表和一张 32 × 48 的大表，切换按 token、按通道，看误差落在哪里。
4. **算显存。** 选模型、上下文、位数、显卡和并发数，看 KV cache 多大、读一遍要多久。
5. **MLA。** 拖动 $q$，看不展开算出的分数是不是一直和原来一样；再拖潜向量的长度，和多头、GQA 比个数。

## 和前后两讲的关系

注意力那一讲算出了 $k$ 和 $v$，多头那一讲用 GQA 减少了每一层要存的份数，上一讲讲了为什么要叠几十层，而每一层都要存自己的一份 $k$、$v$。这一讲讲的是写文字时它们怎么存、怎么压。

接下来两讲换别的方向省 KV cache：下一讲稀疏注意力，少看几个 token，也少存几份；再下一讲线性注意力，干脆不留每个 token 的 $k$、$v$，换成一个固定大小的本子。然后模型量化那一讲把这里的办法用在模型的参数上：也是铺格线、分组、对付离群值，只是参数训练完就固定了，可以离线慢慢压。推理服务那一讲会接着用 KV cache 的大小，算一张卡能同时给多少人用。

## 延伸阅读

- Liu et al., *KIVI: A Tuning-Free Asymmetric 2bit Quantization for KV Cache* (ICML 2024)
- Hooper et al., *KVQuant: Towards 10 Million Context Length LLM Inference with KV Cache Quantization* (NeurIPS 2024)
- DeepSeek-AI, *DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model* (2024)，MLA 在 2.1 节
