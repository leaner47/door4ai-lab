---
title: "流匹配：从噪声走到图，为什么能少走很多步"
description: "在噪声和图之间连一条直线，教网络猜「站在这里该往哪走、走多快」。用一张只有一个像素的图手算到底：直线为什么一步就到，很多条直线交叉以后路为什么会弯，步数和误差是什么关系，怎样把弯路掰直，怎样让学生网络用一到四步出图。"
pubDate: 2026-12-28
tags: ["流匹配", "Rectified Flow", "少步蒸馏", "文生图"]
lab: /labs/flow-matching/
series: ai-mastery
order: 51
---

<!-- 本文由 labs-src/flow-matching/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

扩散模型教网络**猜噪声**。流匹配换了一个问法：在一份噪声和一张图之间连一条直线，教网络猜**站在这里该往哪个方向走、走多快**。如果只有一条直线，一步就能从噪声走到图。难处在于，同一份噪声可以配任何一张图，很多条直线互相交叉，网络只能学到它们的平均方向，走出来的路就弯了，所以还是要分很多小步走。想少走，常用的办法有两个：把弯路**掰直**，或者让一个学生网络直接学「老师走完好几步之后停在哪」。

下面用一张只有一个像素的图，把每一件事都算一遍。

## 第一步：把图缩小到一个像素

上一讲里，画一张图是从一片噪声出发，一步步把噪声擦掉：DDPM 走 1000 步，DDIM 也常走几十步。每走一步都要调用一次网络，步数就是时间和钱。这一讲只问一件事：为什么要这么多步，怎样才能少走。

上一讲的图有两个像素。这里再缩小一半，**一张图只有一个像素**，也就是一个数：$-1$ 是黑，$1$ 是白，$0$ 是中灰。训练集里只有两张图，全黑 $x_0 = -1$ 和全白 $x_0 = 1$，各占一半。

噪声 $\varepsilon$ 和上一讲一样，从标准正态分布里抽：平均是 0，标准差是 1。因为图只有一个像素，噪声也只是一个数。这一讲一直用同一个出发点：

$$
\varepsilon = 0.5
$$

<figure class="fig">
<svg viewBox="0 0 480 290" role="img" aria-label="左边是噪声的钟形分布，右边是训练集里的两张一个像素的图">
<path d="M150 247.6 L142.5 247.6 L141.6 245.0 L140.7 242.4 L139.6 239.8 L138.4 237.2 L137.2 234.6 L135.8 232.0 L134.3 229.4 L132.7 226.8 L131.0 224.2 L129.2 221.6 L127.3 219.0 L125.2 216.4 L123.1 213.8 L120.8 211.2 L118.4 208.6 L115.9 206.0 L113.3 203.4 L110.6 200.8 L107.8 198.2 L104.9 195.6 L101.9 193.0 L98.9 190.4 L95.8 187.8 L92.7 185.2 L89.5 182.6 L86.3 180.0 L83.1 177.4 L80.0 174.8 L76.8 172.2 L73.8 169.6 L70.7 167.0 L67.8 164.4 L65.0 161.8 L62.3 159.2 L59.7 156.6 L57.3 154.0 L55.1 151.4 L53.1 148.8 L51.2 146.2 L49.6 143.6 L48.2 141.0 L47.1 138.4 L46.2 135.8 L45.5 133.2 L45.1 130.6 L45.0 128.0 L45.1 125.4 L45.5 122.8 L46.2 120.2 L47.1 117.6 L48.2 115.0 L49.6 112.4 L51.2 109.8 L53.1 107.2 L55.1 104.6 L57.3 102.0 L59.7 99.4 L62.3 96.8 L65.0 94.2 L67.8 91.6 L70.7 89.0 L73.8 86.4 L76.8 83.8 L80.0 81.2 L83.1 78.6 L86.3 76.0 L89.5 73.4 L92.7 70.8 L95.8 68.2 L98.9 65.6 L101.9 63.0 L104.9 60.4 L107.8 57.8 L110.6 55.2 L113.3 52.6 L115.9 50.0 L118.4 47.4 L120.8 44.8 L123.1 42.2 L125.2 39.6 L127.3 37.0 L129.2 34.4 L131.0 31.8 L132.7 29.2 L134.3 26.6 L135.8 24.0 L137.2 21.4 L138.4 18.8 L139.6 16.2 L140.7 13.6 L141.6 11.0 L142.5 8.4 L150 8.4 z" style="fill:var(--accent);fill-opacity:.16;stroke:var(--accent);stroke-width:1.5"/><line x1="150.0" y1="3.2" x2="150.0" y2="252.8" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="150.0" y1="24.0" x2="155.0" y2="24.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="160.0" y="29.0" font-size="14" text-anchor="start" style="fill:var(--muted)">2</text><line x1="150.0" y1="76.0" x2="155.0" y2="76.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="160.0" y="81.0" font-size="14" text-anchor="start" style="fill:var(--muted)">1</text><line x1="150.0" y1="128.0" x2="155.0" y2="128.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="160.0" y="133.0" font-size="14" text-anchor="start" style="fill:var(--muted)">0</text><line x1="150.0" y1="180.0" x2="155.0" y2="180.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="160.0" y="185.0" font-size="14" text-anchor="start" style="fill:var(--muted)">−1</text><line x1="150.0" y1="232.0" x2="155.0" y2="232.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="160.0" y="237.0" font-size="14" text-anchor="start" style="fill:var(--muted)">−2</text><circle cx="150.0" cy="102.0" r="5.5" style="fill:var(--accent)"/><text x="140.0" y="107.0" font-size="16" text-anchor="end" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round"><tspan font-style="italic">ε</tspan> = 0.5</text><path d="M162 102.0 C 220 102.0, 250 76.0, 316 76.0" style="stroke:var(--muted);stroke-width:1.8;stroke-dasharray:5 5;fill:none"/><path d="M162 102.0 C 220 102.0, 236 180.0, 316 180.0" style="stroke:var(--muted);stroke-width:1.8;stroke-dasharray:5 5;fill:none"/><text x="292.0" y="133.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">怎么走？</text><rect x="323.0" y="61.0" width="30" height="30" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="362.0" y="73.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan font-size="11.5" dy="4">0</tspan><tspan dy="-4">&#8203;</tspan> = 1</text><text x="362.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--muted)">全白，占一半</text><rect x="323.0" y="165.0" width="30" height="30" fill="rgb(0,0,0)" style="stroke:var(--muted);stroke-width:1.2"/><text x="362.0" y="177.0" font-size="16" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">x</tspan><tspan font-size="11.5" dy="4">0</tspan><tspan dy="-4">&#8203;</tspan> = −1</text><text x="362.0" y="197.0" font-size="15" text-anchor="start" style="fill:var(--muted)">全黑，占一半</text><text x="100.0" y="278.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">噪声</text><text x="338.0" y="278.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">图</text>
</svg>
<figcaption>图 1　左边是噪声，越靠近 0 越常抽到；右边是训练集里仅有的两张图。蓝点是这一讲一直用的出发点 0.5。</figcaption>
</figure>

**生成一张图**，就是从左边随便抽一个数，想办法把它走到 $-1$ 或 $1$。停在别处，比如停在 0，得到的是一个中灰的像素。训练集里没有这样的图，所以算画坏了。

## 第二步：在噪声和图之间连一条直线

先把问题缩到最小：只看一份噪声 $\varepsilon = 0.5$ 和一张图 $x_0 = 1$（白）。在它们之间连一条直线：

$$
x_t = (1 - t)\,x_0 + t\,\varepsilon
$$

$t$ 是一个 0 到 1 之间的小数，意思是「噪声占几成」，图就占剩下的 $1 - t$ 成。$t = 0$ 时只有图，$t = 1$ 时只有噪声。注意这里的 $t$ 不再是「第几步」。

代五个 $t$ 进去：

| $t$ | $(1 - t) \times 1 + t \times 0.5$ | $x_t$ |
| --- | --- | --- |
| 1 | $0 + 0.5$ | $0.5$ |
| 0.75 | $0.25 + 0.375$ | $0.625$ |
| 0.5 | $0.5 + 0.25$ | $0.75$ |
| 0.25 | $0.75 + 0.125$ | $0.875$ |
| 0 | $1 + 0$ | $1$ |

<figure class="fig">
<svg viewBox="0 0 480 194" role="img" aria-label="噪声 0.5 和图 1 之间的直线，标出五个时刻的值和灰度">
<line x1="56.0" y1="40.0" x2="400.0" y2="40.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="56.0" y1="145.3" x2="400.0" y2="145.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="56.0" y1="145.3" x2="56.0" y2="150.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="56.0" y="165.3" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="142.0" y1="145.3" x2="142.0" y2="150.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="142.0" y="165.3" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.75</text><line x1="228.0" y1="145.3" x2="228.0" y2="150.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="228.0" y="165.3" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><line x1="314.0" y1="145.3" x2="314.0" y2="150.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="314.0" y="165.3" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.25</text><line x1="400.0" y1="145.3" x2="400.0" y2="150.3" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="400.0" y="165.3" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="407.0" y="29.0" width="22" height="22" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="45.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text><polyline points="56.0,79.0 400.0,40.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><rect x="46.0" y="121.0" width="20" height="20" fill="rgb(191,191,191)" style="stroke:var(--muted);stroke-width:1.2"/><line x1="56.0" y1="87.0" x2="56.0" y2="119.0" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="56.0" cy="79.0" r="5" style="fill:var(--accent)"/><text x="36.0" y="66.0" font-size="16" text-anchor="start" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">0.5</text><rect x="132.0" y="111.2" width="20" height="20" fill="rgb(207,207,207)" style="stroke:var(--muted);stroke-width:1.2"/><line x1="142.0" y1="77.2" x2="142.0" y2="109.2" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="142.0" cy="69.2" r="5" style="fill:var(--accent)"/><text x="142.0" y="56.2" font-size="16" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">0.625</text><rect x="218.0" y="101.5" width="20" height="20" fill="rgb(223,223,223)" style="stroke:var(--muted);stroke-width:1.2"/><line x1="228.0" y1="67.5" x2="228.0" y2="99.5" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="228.0" cy="59.5" r="5" style="fill:var(--accent)"/><text x="228.0" y="46.5" font-size="16" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">0.75</text><rect x="304.0" y="91.8" width="20" height="20" fill="rgb(239,239,239)" style="stroke:var(--muted);stroke-width:1.2"/><line x1="314.0" y1="57.8" x2="314.0" y2="89.8" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="314.0" cy="49.8" r="5" style="fill:var(--accent)"/><text x="314.0" y="36.8" font-size="16" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">0.875</text><circle cx="400.0" cy="40.0" r="5" style="fill:var(--accent)"/><text x="400.0" y="27.0" font-size="16" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">1</text><text x="56.0" y="184.0" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 1：噪声</text><text x="400.0" y="184.0" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 0：图</text>
</svg>
<figcaption>图 2　从噪声 0.5 到白图 1 的直线。横轴是 <i>t</i>，从左往右减小。蓝点下面的小方块是那个时刻的像素：越往右越白，最后就是白图。</figcaption>
</figure>

上一讲也是把图和噪声按比例混在一起，只是比例不同：那里的两个系数是 $\sqrt{\bar\alpha_t}$ 和 $\sqrt{1 - \bar\alpha_t}$，平方加起来等于 1；这里的两个系数是 $1 - t$ 和 $t$，本身加起来等于 1。换成这种混法，从噪声到图就是一条匀速的直线。

## 第三步：沿着直线走，速度处处一样

把上面的式子乘开，再把带 $t$ 的两项放在一起：

$$
\begin{aligned}
x_t &= x_0 - t\,x_0 + t\,\varepsilon \\
&= x_0 + t\,(\varepsilon - x_0)
\end{aligned}
$$

$x_0$ 和 $\varepsilon$ 都是定好的数，只有 $t$ 在变。$t$ 每增加 1，$x_t$ 就增加 $\varepsilon - x_0$。这个「$t$ 每增加 1，位置变多少」叫**速度**，记作 $v$：

$$
v = \varepsilon - x_0
$$

我们的例子里 $v = 0.5 - 1 = -0.5$。式子里没有 $t$，所以在这条线上的任何地方，速度都是 $-0.5$。拿表里相邻的两行核对：$t$ 从 0.5 增加到 0.75，位置从 0.75 变到 0.625，变了 $-0.125$，除以 0.25，正是 $-0.5$。

生成图的时候要倒着走，$t$ 从 1 减到 0。从时刻 $t$ 走到更小的时刻 $t'$，时间减少了 $t - t'$，位置就要减去这段时间乘速度：

$$
x_{t'} = x_t - (t - t')\,v
$$

这种「假定这一小段里速度不变，直接往前跨一步」的走法叫**欧拉法**（Euler method）。从 $x_1 = 0.5$ 出发：

- 一步走完，$t$ 从 1 直接到 0：$0.5 - 1 \times (-0.5) = 1$。
- 分两步：先到 $0.5 - 0.5 \times (-0.5) = 0.75$，再到 $0.75 - 0.5 \times (-0.5) = 1$。

<figure class="fig">
<svg viewBox="0 0 480 136" role="img" aria-label="同一条直线分一步、两步、四步走，都准确落在 1">
<line x1="22.0" y1="40.0" x2="134.0" y2="40.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="22.0" y1="105.6" x2="134.0" y2="105.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="22.0" y1="105.6" x2="22.0" y2="110.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="22.0" y="125.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="134.0" y1="105.6" x2="134.0" y2="110.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="134.0" y="125.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="22.0" y1="81.0" x2="127.2" y2="42.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M134.0 40.0 L127.5 46.3 L125.0 39.4 z" style="fill:var(--warn)"/><circle cx="22.0" cy="81.0" r="4.5" style="fill:var(--accent)"/><rect x="137.0" y="31.0" width="18" height="18" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="78.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1 步</text><text x="26.0" y="103.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.5</text><line x1="176.0" y1="40.0" x2="288.0" y2="40.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="176.0" y1="105.6" x2="288.0" y2="105.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="176.0" y1="105.6" x2="176.0" y2="110.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="176.0" y="125.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="288.0" y1="105.6" x2="288.0" y2="110.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="288.0" y="125.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="176.0" y1="81.0" x2="225.2" y2="63.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M232.0 60.5 L225.5 66.8 L223.0 59.9 z" style="fill:var(--warn)"/><line x1="232.0" y1="60.5" x2="281.2" y2="42.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M288.0 40.0 L281.5 46.3 L279.0 39.4 z" style="fill:var(--warn)"/><circle cx="176.0" cy="81.0" r="4.5" style="fill:var(--accent)"/><circle cx="232.0" cy="60.5" r="4.5" style="fill:var(--accent)"/><rect x="291.0" y="31.0" width="18" height="18" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="232.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2 步</text><text x="180.0" y="103.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.5</text><line x1="330.0" y1="40.0" x2="442.0" y2="40.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="330.0" y1="105.6" x2="442.0" y2="105.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="330.0" y1="105.6" x2="330.0" y2="110.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="330.0" y="125.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="442.0" y1="105.6" x2="442.0" y2="110.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="442.0" y="125.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="330.0" y1="81.0" x2="351.2" y2="73.2" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M358.0 70.8 L351.5 77.0 L349.0 70.1 z" style="fill:var(--warn)"/><line x1="358.0" y1="70.8" x2="379.2" y2="63.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M386.0 60.5 L379.5 66.8 L377.0 59.9 z" style="fill:var(--warn)"/><line x1="386.0" y1="60.5" x2="407.2" y2="52.7" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M414.0 50.2 L407.5 56.5 L405.0 49.6 z" style="fill:var(--warn)"/><line x1="414.0" y1="50.2" x2="435.2" y2="42.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M442.0 40.0 L435.5 46.3 L433.0 39.4 z" style="fill:var(--warn)"/><circle cx="330.0" cy="81.0" r="4.5" style="fill:var(--accent)"/><circle cx="358.0" cy="70.8" r="4.5" style="fill:var(--accent)"/><circle cx="386.0" cy="60.5" r="4.5" style="fill:var(--accent)"/><circle cx="414.0" cy="50.2" r="4.5" style="fill:var(--accent)"/><rect x="445.0" y="31.0" width="18" height="18" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="386.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">4 步</text><text x="334.0" y="103.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.5</text>
</svg>
<figcaption>图 3　橙色箭头是走的每一步。只有一条直线时，分几步走都准确落在白图上。</figcaption>
</figure>

欧拉法假定速度不变，而直线上的速度真的不变，所以一步和一百步一样准。**直线只需要一步**，这就是流匹配选直线的原因。

那么网络要学什么？给它位置 $x_t$ 和时刻 $t$，让它说出速度。出一道训练题的步骤是：抽一张图 $x_0$，抽一份噪声 $\varepsilon$，抽一个 $t$，算出 $x_t$，然后让网络的输出接近 $\varepsilon - x_0$，损失是两者之差的平方。和上一讲的训练循环比，步骤一样，换的是三个零件：$t$ 从「第几步」换成 0 到 1 之间的小数，混合的比例换成 $1 - t$ 和 $t$，答案从 $\varepsilon$ 换成 $\varepsilon - x_0$。

<details class="pause"><summary>停一下：如果 0.5 这份噪声配的是黑图 −1，速度是多少？一步走到哪里？</summary>

$v = 0.5 - (-1) = 1.5$。从 0.5 出发走一步：$0.5 - 1 \times 1.5 = -1$，正好落在黑图上。速度是正的，说明 $t$ 增加时位置变大；我们是倒着走，所以往小的方向去。

</details>

## 第四步：图不止一张，直线就会交叉

训练集里有两张图。抽噪声的时候并不看抽到的是哪张图，所以同一份噪声 0.5，这一次可能配白图，下一次可能配黑图，机会各一半：

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="从同一个噪声 0.5 出发的两条直线，一条到白图，一条到黑图">
<line x1="70.0" y1="82.0" x2="400.0" y2="82.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="70.0" y1="194.0" x2="400.0" y2="194.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="70.0" y1="227.6" x2="400.0" y2="227.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="70.0" y1="227.6" x2="70.0" y2="232.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="70.0" y="247.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="152.5" y1="227.6" x2="152.5" y2="232.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="152.5" y="247.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.75</text><line x1="235.0" y1="227.6" x2="235.0" y2="232.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="235.0" y="247.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><line x1="317.5" y1="227.6" x2="317.5" y2="232.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="317.5" y="247.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.25</text><line x1="400.0" y1="227.6" x2="400.0" y2="232.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="400.0" y="247.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="70.0" y="266.6" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 1：噪声</text><text x="400.0" y="266.6" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 0：图</text><rect x="407.0" y="71.0" width="22" height="22" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="87.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text><rect x="407.0" y="183.0" width="22" height="22" fill="rgb(0,0,0)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="199.5" font-size="15" text-anchor="start" style="fill:var(--fg)">−1</text><polyline points="70.0,110.0 400.0,82.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><polyline points="70.0,110.0 400.0,194.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="70.0" y1="110.0" x2="154.4" y2="102.8" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M162.4 102.2 L153.6 107.0 L153.0 98.9 z" style="fill:var(--warn)"/><line x1="70.0" y1="110.0" x2="154.6" y2="131.5" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M162.4 133.5 L152.5 135.2 L154.6 127.3 z" style="fill:var(--warn)"/><text x="202.0" y="84.8" font-size="16" text-anchor="start" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">配白图：<tspan font-style="italic">v</tspan> = −0.5</text><text x="202.0" y="135.6" font-size="16" text-anchor="start" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">配黑图：<tspan font-style="italic">v</tspan> = 1.5</text><circle cx="70.0" cy="110.0" r="5.5" style="fill:var(--accent)"/><text x="60.0" y="115.0" font-size="16" text-anchor="end" style="fill:var(--accent)">0.5</text>
</svg>
<figcaption>图 4　同一个噪声 0.5，配白图和配黑图各有一条直线。两条线在起点重合，速度却不同。</figcaption>
</figure>

麻烦来了。两道训练题的输入一模一样，都是 $x_1 = 0.5$、$t = 1$，答案却一个是 $-0.5$，一个是 $1.5$。网络只看得到位置和时刻，看不到这道题配的是哪张图。

不只起点是这样。多画一些随机配对的直线，中间也到处交叉：

<figure class="fig">
<svg viewBox="0 0 480 304" role="img" aria-label="60 条噪声与图之间的直线互相交叉">
<line x1="56.0" y1="88.0" x2="400.0" y2="88.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="56.0" y1="188.0" x2="400.0" y2="188.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="56.0" y1="255.5" x2="400.0" y2="255.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="56.0" y1="255.5" x2="56.0" y2="260.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="56.0" y="275.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="142.0" y1="255.5" x2="142.0" y2="260.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="142.0" y="275.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.75</text><line x1="228.0" y1="255.5" x2="228.0" y2="260.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="228.0" y="275.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><line x1="314.0" y1="255.5" x2="314.0" y2="260.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="314.0" y="275.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.25</text><line x1="400.0" y1="255.5" x2="400.0" y2="260.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="400.0" y="275.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="56.0" y="294.5" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 1：噪声</text><text x="400.0" y="294.5" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 0：图</text><rect x="407.0" y="77.0" width="22" height="22" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="93.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text><rect x="407.0" y="177.0" width="22" height="22" fill="rgb(0,0,0)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="193.5" font-size="15" text-anchor="start" style="fill:var(--fg)">−1</text><line x1="56.0" y1="199.2" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="119.1" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="204.4" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="141.3" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="198.8" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="202.6" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="145.2" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="117.4" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="66.9" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="154.0" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="129.1" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="153.7" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="88.8" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="184.4" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="227.5" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="102.9" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="211.7" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="137.9" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="190.7" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="103.0" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="152.4" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="104.9" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="60.9" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="101.6" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="109.8" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="178.6" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="112.0" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="26.6" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="193.7" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="82.6" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="168.4" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="151.4" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="99.6" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="114.6" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="86.0" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="79.4" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="194.4" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="125.4" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="253.0" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="146.1" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="153.4" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="157.5" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="38.1" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="137.7" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="125.8" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="89.5" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="103.4" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="140.3" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="131.7" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="182.2" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="118.5" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="128.3" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="176.8" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="166.6" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="82.4" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="152.6" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="126.1" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="111.6" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="142.5" x2="400.0" y2="88.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><line x1="56.0" y1="167.0" x2="400.0" y2="188.0" style="stroke:var(--muted);stroke-width:1;stroke-opacity:0.5;fill:none"/><circle cx="142.0" cy="119.2" r="7" style="fill:var(--accent);stroke:var(--bg);stroke-width:2"/><text x="144.0" y="102.2" font-size="16" text-anchor="start" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round"><tspan font-style="italic">t</tspan> = 0.75，<tspan font-style="italic">x</tspan> = 0.375</text>
</svg>
<figcaption>图 5　60 对随机配对的噪声和图，60 条直线。它们到处交叉：站在蓝点上，有的线往白图去，有的线往黑图去。</figcaption>
</figure>

每个交叉点上都有同样的问题：站在这里，该往白图走，还是往黑图走？

## 第五步：网络学到的是平均速度

同一个输入有两个答案时，网络会输出什么？这由损失决定。还是在 $x_1 = 0.5$、$t = 1$ 这个点，答案一半机会是 $-0.5$，一半机会是 $1.5$。试三种猜法，把两种情况的平方误差各算一半：

| 猜的速度 | 答案是 $-0.5$ | 答案是 $1.5$ | 平均损失 |
| --- | --- | --- | --- |
| $-0.5$（只信白图） | $0^2 = 0$ | $2^2 = 4$ | $2$ |
| $1.5$（只信黑图） | $2^2 = 4$ | $0^2 = 0$ | $2$ |
| $0.5$（取平均） | $1^2 = 1$ | $1^2 = 1$ | $1$ |

取平均最好。会不会还有更好的？设猜的速度是 $0.5 + d$，$d$ 是偏离平均的量。它离 $-0.5$ 差 $1 + d$，离 $1.5$ 差 $1 - d$，平均损失是：

$$
\begin{aligned}
&\tfrac{1}{2}(1 + d)^2 + \tfrac{1}{2}(1 - d)^2 \\
&= \tfrac{1}{2}(1 + 2d + d^2) \\
&\quad + \tfrac{1}{2}(1 - 2d + d^2) \\
&= 1 + d^2
\end{aligned}
$$

$d^2$ 不会是负数，所以 $d = 0$ 时损失最小，也就是正好猜平均。

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="平均损失随猜测的速度变化的抛物线，最低点在 0.5">
<line x1="54.0" y1="214.0" x2="452.0" y2="214.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="62.0" y1="220.0" x2="62.0" y2="22.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="124.0" y1="214.0" x2="124.0" y2="219.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="124.0" y="235.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−0.5</text><line x1="186.0" y1="214.0" x2="186.0" y2="219.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="186.0" y="235.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="248.0" y1="214.0" x2="248.0" y2="219.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="248.0" y="235.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><line x1="310.0" y1="214.0" x2="310.0" y2="219.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="310.0" y="235.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="372.0" y1="214.0" x2="372.0" y2="219.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="372.0" y="235.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.5</text><line x1="434.0" y1="214.0" x2="434.0" y2="219.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="434.0" y="235.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="52.0" y="157.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><line x1="62.0" y1="152.0" x2="66.0" y2="152.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="52.0" y="95.0" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><line x1="62.0" y1="90.0" x2="66.0" y2="90.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="52.0" y="33.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3</text><line x1="62.0" y1="28.0" x2="66.0" y2="28.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="248.0" y="26.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">两种答案的平均损失</text><text x="452.0" y="256.0" font-size="15" text-anchor="end" style="fill:var(--muted)">网络猜的速度</text><polyline points="71.9,27.0 74.4,30.5 76.9,33.9 79.4,37.3 81.8,40.7 84.3,44.0 86.8,47.2 89.3,50.4 91.8,53.6 94.2,56.7 96.7,59.7 99.2,62.7 101.7,65.7 104.2,68.6 106.6,71.4 109.1,74.2 111.6,77.0 114.1,79.7 116.6,82.3 119.0,84.9 121.5,87.5 124.0,90.0 126.5,92.5 129.0,94.9 131.4,97.2 133.9,99.5 136.4,101.8 138.9,104.0 141.4,106.1 143.8,108.3 146.3,110.3 148.8,112.3 151.3,114.3 153.8,116.2 156.2,118.0 158.7,119.9 161.2,121.6 163.7,123.3 166.2,125.0 168.6,126.6 171.1,128.2 173.6,129.7 176.1,131.1 178.6,132.6 181.0,133.9 183.5,135.2 186.0,136.5 188.5,137.7 191.0,138.9 193.4,140.0 195.9,141.1 198.4,142.1 200.9,143.0 203.4,144.0 205.8,144.8 208.3,145.7 210.8,146.4 213.3,147.1 215.8,147.8 218.2,148.4 220.7,149.0 223.2,149.5 225.7,150.0 228.2,150.4 230.6,150.8 233.1,151.1 235.6,151.4 238.1,151.6 240.6,151.8 243.0,151.9 245.5,152.0 248.0,152.0 250.5,152.0 253.0,151.9 255.4,151.8 257.9,151.6 260.4,151.4 262.9,151.1 265.4,150.8 267.8,150.4 270.3,150.0 272.8,149.5 275.3,149.0 277.8,148.4 280.2,147.8 282.7,147.1 285.2,146.4 287.7,145.7 290.2,144.8 292.6,144.0 295.1,143.0 297.6,142.1 300.1,141.1 302.6,140.0 305.0,138.9 307.5,137.7 310.0,136.5 312.5,135.2 315.0,133.9 317.4,132.6 319.9,131.1 322.4,129.7 324.9,128.2 327.4,126.6 329.8,125.0 332.3,123.3 334.8,121.6 337.3,119.9 339.8,118.0 342.2,116.2 344.7,114.3 347.2,112.3 349.7,110.3 352.2,108.3 354.6,106.1 357.1,104.0 359.6,101.8 362.1,99.5 364.6,97.2 367.0,94.9 369.5,92.5 372.0,90.0 374.5,87.5 377.0,84.9 379.4,82.3 381.9,79.7 384.4,77.0 386.9,74.2 389.4,71.4 391.8,68.6 394.3,65.7 396.8,62.7 399.3,59.7 401.8,56.7 404.2,53.6 406.7,50.4 409.2,47.2 411.7,44.0 414.2,40.7 416.6,37.3 419.1,33.9 421.6,30.5 424.1,27.0" style="stroke:var(--fg);stroke-width:2.5;fill:none"/><circle cx="124.0" cy="90.0" r="5" style="fill:var(--warn)"/><text x="136.0" y="88.0" font-size="15" text-anchor="start" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">只信白图：2</text><circle cx="372.0" cy="90.0" r="5" style="fill:var(--warn)"/><text x="360.0" y="88.0" font-size="15" text-anchor="end" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">只信黑图：2</text><line x1="248.0" y1="152.0" x2="248.0" y2="214.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><circle cx="248.0" cy="152.0" r="6" style="fill:var(--warn)"/><text x="248.0" y="138.0" font-size="16" text-anchor="middle" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">取平均 0.5：1</text>
</svg>
<figcaption>图 6　真实速度有一半机会是 −0.5，一半机会是 1.5。曲线最低的地方正好是两者的平均 0.5。</figcaption>
</figure>

上一讲说过「平方误差最小的猜法总是平均值」，这里看到了它的后果：用平方误差训练的网络，学到的不是某一条直线的速度，而是**经过这一点的所有直线的平均速度**。下面用 $\hat v$ 表示它。

在起点，$\hat v = 0.5$。拿它一步走完：$0.5 - 1 \times 0.5 = 0$。落在中灰，正好是黑图和白图的平均，两张都不像。上一讲说，从纯噪声一步跳到底，得到的是一张平均图，说的就是这件事。

## 第六步：走到半路，哪条线更可能

一步不行，就分几步走。走出第一小步之后，白和黑不再是一半对一半了。算给你看：先从 $t = 1$ 走到 $t = 0.75$，

$$
0.5 - 0.25 \times 0.5 = 0.375
$$

现在站在 $x = 0.375$、$t = 0.75$，就是图 5 里的蓝点。经过这个点的直线，可能去白图，也可能去黑图。先问：如果图是 $x_0$，要配哪一份噪声，直线才会经过这里？把 $x = (1 - t)\,x_0 + t\,\varepsilon$ 移项，解出 $\varepsilon$：

$$
\varepsilon = \frac{x - (1 - t)\,x_0}{t}
$$

代进去（从这里开始，数写到四位小数，计算时没有中途舍入，你用计算器复核时最后一位可能差 1）：

- 配白图：$\varepsilon = \frac{0.375 - 0.25 \times 1}{0.75} = 0.1667$，速度 $\varepsilon - x_0 = 0.1667 - 1 = -0.8333$。
- 配黑图：$\varepsilon = \frac{0.375 - 0.25 \times (-1)}{0.75} = 0.8333$，速度 $\varepsilon - x_0 = 0.8333 + 1 = 1.8333$。

再问：这两份噪声哪一份更常见？噪声来自标准正态分布，越靠近 0 越常抽到，抽到 $\varepsilon$ 附近的机会和 $e^{-\varepsilon^2/2}$ 成正比（上一讲第六步用过同一个式子）。$0.1667$ 比 $0.8333$ 更靠近 0，所以更常见。两张图的数量一样多，两条线又是在同一个时刻 $t$ 经过这里，其余的系数都相同，份额只由这个数决定。把两个数各除以它们的和：

| 配的图 | 要的噪声 $\varepsilon$ | $e^{-\varepsilon^2/2}$ | 份额 |
| --- | --- | --- | --- |
| 白 | 0.1667 | 0.9862 | 58.3% |
| 黑 | 0.8333 | 0.7066 | 41.7% |

（总和是 $0.9862 + 0.7066 = 1.6929$，白的份额是 $0.9862 / 1.6929 = 0.5826$。取 $e$ 的幂、再除以总和，就是 softmax。）

按份额平均两个速度：

$$
\begin{aligned}
\hat v &= 0.5826 \times (-0.8333) \\
&\quad + 0.4174 \times 1.8333 \\
&= -0.4855 + 0.7653 \\
&= 0.2798
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="经过 t 等于 0.75、x 等于 0.375 的两条直线，粗细表示份额，橙色箭头是平均速度">
<line x1="96.0" y1="84.0" x2="410.0" y2="84.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="96.0" y1="200.0" x2="410.0" y2="200.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="96.0" y1="243.5" x2="410.0" y2="243.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="96.0" y1="243.5" x2="96.0" y2="248.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="96.0" y="263.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="174.5" y1="243.5" x2="174.5" y2="248.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="174.5" y="263.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.75</text><line x1="253.0" y1="243.5" x2="253.0" y2="248.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="253.0" y="263.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><line x1="331.5" y1="243.5" x2="331.5" y2="248.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="331.5" y="263.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.25</text><line x1="410.0" y1="243.5" x2="410.0" y2="248.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="410.0" y="263.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="96.0" y="282.5" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 1：噪声</text><text x="410.0" y="282.5" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 0：图</text><rect x="417.0" y="73.0" width="22" height="22" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="445.0" y="89.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text><rect x="417.0" y="189.0" width="22" height="22" fill="rgb(0,0,0)" style="stroke:var(--muted);stroke-width:1.2"/><text x="445.0" y="205.5" font-size="15" text-anchor="start" style="fill:var(--fg)">−1</text><polyline points="81.4,240.6 80.1,237.7 78.8,234.8 77.3,231.9 75.9,229.0 74.3,226.1 72.7,223.2 71.1,220.3 69.4,217.4 67.6,214.5 65.8,211.6 64.0,208.7 62.1,205.8 60.3,202.9 58.4,200.0 56.5,197.1 54.6,194.2 52.8,191.3 51.0,188.4 49.2,185.5 47.5,182.6 45.8,179.7 44.2,176.8 42.7,173.9 41.3,171.0 40.0,168.1 38.8,165.2 37.7,162.3 36.7,159.4 35.9,156.5 35.2,153.6 34.7,150.7 34.3,147.8 34.1,144.9 34.0,142.0 34.1,139.1 34.3,136.2 34.7,133.3 35.2,130.4 35.9,127.5 36.7,124.6 37.7,121.7 38.8,118.8 40.0,115.9 41.3,113.0 42.7,110.1 44.2,107.2 45.8,104.3 47.5,101.4 49.2,98.5 51.0,95.6 52.8,92.7 54.6,89.8 56.5,86.9 58.4,84.0 60.3,81.1 62.1,78.2 64.0,75.3 65.8,72.4 67.6,69.5 69.4,66.6 71.1,63.7 72.7,60.8 74.3,57.9 75.9,55.0 77.3,52.1 78.8,49.2 80.1,46.3 81.4,43.4 82.6,40.5 83.7,37.6 84.8,34.7 85.8,31.8 86.7,28.9 87.6,26.0 88.4,23.1 89.2,20.2 89.9,17.3 90.5,14.4" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><line x1="96.0" y1="14.4" x2="96.0" y2="240.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><polyline points="96.0,132.3 410.0,84.0" style="stroke:var(--fg);stroke-width:3.9128510323115737;fill:none"/><line x1="96.0" y1="132.3" x2="34.9" y2="132.3" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="96.0" cy="132.3" r="4" style="fill:var(--accent)"/><polyline points="96.0,93.7 410.0,200.0" style="stroke:var(--fg);stroke-width:3.0871489676884267;fill:none"/><line x1="96.0" y1="93.7" x2="52.2" y2="93.7" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="96.0" cy="93.7" r="4" style="fill:var(--accent)"/><text x="84.2" y="84.7" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">0.833</text><text x="82.9" y="152.3" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">0.167</text><circle cx="174.5" cy="120.2" r="6" style="fill:var(--accent)"/><text x="278.1" y="78.1" font-size="15" text-anchor="middle" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">配白图 58.3%</text><text x="304.8" y="154.0" font-size="15" text-anchor="start" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">配黑图 41.7%</text><line x1="174.5" y1="120.2" x2="270.1" y2="125.2" style="stroke:var(--warn);stroke-width:3;fill:none"/><path d="M278.1 125.6 L268.8 129.2 L269.2 121.1 z" style="fill:var(--warn)"/><text x="286.1" y="130.6" font-size="16" text-anchor="start" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">平均 0.280</text>
</svg>
<figcaption>图 7　经过蓝点的两条线。左边蓝色横条是各自需要的噪声有多常见；越常见，线画得越粗。橙色箭头是按份额平均出来的方向。</figcaption>
</figure>

## 第七步：速度就是「剩下的路 ÷ 剩下的时间」

每次都算两个速度再平均，有点绕。换一个看法会简单很多。先按同样的份额，平均两张**图**：

$$
\begin{aligned}
\hat x_0 &= 0.5826 \times 1 + 0.4174 \times (-1) \\
&= 0.1651
\end{aligned}
$$

$\hat x_0$ 是「站在这里，猜最后会走到哪张图」，上一讲用的也是这个记号。它和速度是什么关系？把 $\varepsilon$ 的式子代进 $v = \varepsilon - x_0$，通分：

$$
\begin{aligned}
v &= \frac{x - (1 - t)\,x_0}{t} - x_0 \\
&= \frac{x - (1 - t)\,x_0 - t\,x_0}{t} \\
&= \frac{x - x_0}{t}
\end{aligned}
$$

第二行把后面的 $x_0$ 写成 $t\,x_0 / t$，第三行里 $(1 - t)\,x_0 + t\,x_0$ 合成了一个 $x_0$。对不同的直线，$x$ 和 $t$ 都一样，只有 $x_0$ 不同，所以速度取平均，只要把 $x_0$ 换成它的平均 $\hat x_0$：

$$
\hat v = \frac{x - \hat x_0}{t}
$$

分子是从现在的位置到「猜的图」还剩多少路，分母是还剩多少时间。代数字核对：$(0.375 - 0.1651) / 0.75 = 0.2099 / 0.75 = 0.2798$，和第六步一样。

欧拉法的一步也跟着变简单。把 $\hat v$ 代进去：

$$
x_{t'} = x_t - \frac{t - t'}{t}\,(x_t - \hat x_0)
$$

意思是：**朝着猜的图，走完剩下路程的 $\frac{t - t'}{t}$**。这里藏着一个要紧的结论：最后一步 $t' = 0$，这个比例等于 1，也就是把剩下的路一次走完，**正好落在猜的图上**。所以一次生成画得好不好，全看最后一步出发时猜得准不准。

猜的图会怎么变？固定位置 $x = 0.5$，只改时刻，每次都照第六步的办法算份额，再平均两张图：$t = 1$ 时猜 $0$；$t = 0.75$ 时猜 $0.219$；$t = 0.5$ 时猜 $0.762$；$t = 0.25$ 时猜 $1.000$。

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="四个时刻下，猜的图随位置 x 变化的曲线">
<line x1="64.0" y1="34.0" x2="416.0" y2="34.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><rect x="12.0" y="24.0" width="20" height="20" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="37.0" y="39.0" font-size="14" text-anchor="start" style="fill:var(--fg)">1</text><line x1="64.0" y1="202.0" x2="416.0" y2="202.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><rect x="12.0" y="192.0" width="20" height="20" fill="rgb(0,0,0)" style="stroke:var(--muted);stroke-width:1.2"/><text x="37.0" y="207.0" font-size="14" text-anchor="start" style="fill:var(--fg)">−1</text><line x1="64.0" y1="118.0" x2="416.0" y2="118.0" style="stroke:var(--line);stroke-width:1;fill:none"/><line x1="240.0" y1="17.2" x2="240.0" y2="218.8" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="64.0" y="238.8" font-size="14" text-anchor="middle" style="fill:var(--muted)">−2</text><text x="152.0" y="238.8" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="240.0" y="238.8" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="328.0" y="238.8" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="416.0" y="238.8" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="428.0" y="238.8" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">x</tspan></text><polyline points="64.0,118.0 65.8,118.0 67.5,118.0 69.3,118.0 71.0,118.0 72.8,118.0 74.6,118.0 76.3,118.0 78.1,118.0 79.8,118.0 81.6,118.0 83.4,118.0 85.1,118.0 86.9,118.0 88.6,118.0 90.4,118.0 92.2,118.0 93.9,118.0 95.7,118.0 97.4,118.0 99.2,118.0 101.0,118.0 102.7,118.0 104.5,118.0 106.2,118.0 108.0,118.0 109.8,118.0 111.5,118.0 113.3,118.0 115.0,118.0 116.8,118.0 118.6,118.0 120.3,118.0 122.1,118.0 123.8,118.0 125.6,118.0 127.4,118.0 129.1,118.0 130.9,118.0 132.6,118.0 134.4,118.0 136.2,118.0 137.9,118.0 139.7,118.0 141.4,118.0 143.2,118.0 145.0,118.0 146.7,118.0 148.5,118.0 150.2,118.0 152.0,118.0 153.8,118.0 155.5,118.0 157.3,118.0 159.0,118.0 160.8,118.0 162.6,118.0 164.3,118.0 166.1,118.0 167.8,118.0 169.6,118.0 171.4,118.0 173.1,118.0 174.9,118.0 176.6,118.0 178.4,118.0 180.2,118.0 181.9,118.0 183.7,118.0 185.4,118.0 187.2,118.0 189.0,118.0 190.7,118.0 192.5,118.0 194.2,118.0 196.0,118.0 197.8,118.0 199.5,118.0 201.3,118.0 203.0,118.0 204.8,118.0 206.6,118.0 208.3,118.0 210.1,118.0 211.8,118.0 213.6,118.0 215.4,118.0 217.1,118.0 218.9,118.0 220.6,118.0 222.4,118.0 224.2,118.0 225.9,118.0 227.7,118.0 229.4,118.0 231.2,118.0 233.0,118.0 234.7,118.0 236.5,118.0 238.2,118.0 240.0,118.0 241.8,118.0 243.5,118.0 245.3,118.0 247.0,118.0 248.8,118.0 250.6,118.0 252.3,118.0 254.1,118.0 255.8,118.0 257.6,118.0 259.4,118.0 261.1,118.0 262.9,118.0 264.6,118.0 266.4,118.0 268.2,118.0 269.9,118.0 271.7,118.0 273.4,118.0 275.2,118.0 277.0,118.0 278.7,118.0 280.5,118.0 282.2,118.0 284.0,118.0 285.8,118.0 287.5,118.0 289.3,118.0 291.0,118.0 292.8,118.0 294.6,118.0 296.3,118.0 298.1,118.0 299.8,118.0 301.6,118.0 303.4,118.0 305.1,118.0 306.9,118.0 308.6,118.0 310.4,118.0 312.2,118.0 313.9,118.0 315.7,118.0 317.4,118.0 319.2,118.0 321.0,118.0 322.7,118.0 324.5,118.0 326.2,118.0 328.0,118.0 329.8,118.0 331.5,118.0 333.3,118.0 335.0,118.0 336.8,118.0 338.6,118.0 340.3,118.0 342.1,118.0 343.8,118.0 345.6,118.0 347.4,118.0 349.1,118.0 350.9,118.0 352.6,118.0 354.4,118.0 356.2,118.0 357.9,118.0 359.7,118.0 361.4,118.0 363.2,118.0 365.0,118.0 366.7,118.0 368.5,118.0 370.2,118.0 372.0,118.0 373.8,118.0 375.5,118.0 377.3,118.0 379.0,118.0 380.8,118.0 382.6,118.0 384.3,118.0 386.1,118.0 387.8,118.0 389.6,118.0 391.4,118.0 393.1,118.0 394.9,118.0 396.6,118.0 398.4,118.0 400.2,118.0 401.9,118.0 403.7,118.0 405.4,118.0 407.2,118.0 409.0,118.0 410.7,118.0 412.5,118.0 414.2,118.0 416.0,118.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><polyline points="64.0,177.7 65.8,177.3 67.5,177.0 69.3,176.6 71.0,176.2 72.8,175.8 74.6,175.4 76.3,175.0 78.1,174.6 79.8,174.2 81.6,173.8 83.4,173.4 85.1,172.9 86.9,172.5 88.6,172.1 90.4,171.6 92.2,171.2 93.9,170.7 95.7,170.3 97.4,169.8 99.2,169.4 101.0,168.9 102.7,168.4 104.5,167.9 106.2,167.4 108.0,167.0 109.8,166.5 111.5,166.0 113.3,165.5 115.0,164.9 116.8,164.4 118.6,163.9 120.3,163.4 122.1,162.8 123.8,162.3 125.6,161.8 127.4,161.2 129.1,160.7 130.9,160.1 132.6,159.6 134.4,159.0 136.2,158.4 137.9,157.8 139.7,157.3 141.4,156.7 143.2,156.1 145.0,155.5 146.7,154.9 148.5,154.3 150.2,153.7 152.0,153.1 153.8,152.4 155.5,151.8 157.3,151.2 159.0,150.6 160.8,149.9 162.6,149.3 164.3,148.6 166.1,148.0 167.8,147.3 169.6,146.7 171.4,146.0 173.1,145.3 174.9,144.7 176.6,144.0 178.4,143.3 180.2,142.6 181.9,142.0 183.7,141.3 185.4,140.6 187.2,139.9 189.0,139.2 190.7,138.5 192.5,137.8 194.2,137.1 196.0,136.4 197.8,135.7 199.5,134.9 201.3,134.2 203.0,133.5 204.8,132.8 206.6,132.1 208.3,131.3 210.1,130.6 211.8,129.9 213.6,129.1 215.4,128.4 217.1,127.7 218.9,126.9 220.6,126.2 222.4,125.4 224.2,124.7 225.9,124.0 227.7,123.2 229.4,122.5 231.2,121.7 233.0,121.0 234.7,120.2 236.5,119.5 238.2,118.7 240.0,118.0 241.8,117.3 243.5,116.5 245.3,115.8 247.0,115.0 248.8,114.3 250.6,113.5 252.3,112.8 254.1,112.0 255.8,111.3 257.6,110.6 259.4,109.8 261.1,109.1 262.9,108.3 264.6,107.6 266.4,106.9 268.2,106.1 269.9,105.4 271.7,104.7 273.4,103.9 275.2,103.2 277.0,102.5 278.7,101.8 280.5,101.1 282.2,100.3 284.0,99.6 285.8,98.9 287.5,98.2 289.3,97.5 291.0,96.8 292.8,96.1 294.6,95.4 296.3,94.7 298.1,94.0 299.8,93.4 301.6,92.7 303.4,92.0 305.1,91.3 306.9,90.7 308.6,90.0 310.4,89.3 312.2,88.7 313.9,88.0 315.7,87.4 317.4,86.7 319.2,86.1 321.0,85.4 322.7,84.8 324.5,84.2 326.2,83.6 328.0,82.9 329.8,82.3 331.5,81.7 333.3,81.1 335.0,80.5 336.8,79.9 338.6,79.3 340.3,78.7 342.1,78.2 343.8,77.6 345.6,77.0 347.4,76.4 349.1,75.9 350.9,75.3 352.6,74.8 354.4,74.2 356.2,73.7 357.9,73.2 359.7,72.6 361.4,72.1 363.2,71.6 365.0,71.1 366.7,70.5 368.5,70.0 370.2,69.5 372.0,69.0 373.8,68.6 375.5,68.1 377.3,67.6 379.0,67.1 380.8,66.6 382.6,66.2 384.3,65.7 386.1,65.3 387.8,64.8 389.6,64.4 391.4,63.9 393.1,63.5 394.9,63.1 396.6,62.6 398.4,62.2 400.2,61.8 401.9,61.4 403.7,61.0 405.4,60.6 407.2,60.2 409.0,59.8 410.7,59.4 412.5,59.0 414.2,58.7 416.0,58.3" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><polyline points="64.0,201.9 65.8,201.9 67.5,201.9 69.3,201.9 71.0,201.9 72.8,201.9 74.6,201.9 76.3,201.9 78.1,201.9 79.8,201.9 81.6,201.9 83.4,201.9 85.1,201.9 86.9,201.8 88.6,201.8 90.4,201.8 92.2,201.8 93.9,201.8 95.7,201.8 97.4,201.7 99.2,201.7 101.0,201.7 102.7,201.7 104.5,201.6 106.2,201.6 108.0,201.6 109.8,201.6 111.5,201.5 113.3,201.5 115.0,201.4 116.8,201.4 118.6,201.3 120.3,201.3 122.1,201.2 123.8,201.1 125.6,201.1 127.4,201.0 129.1,200.9 130.9,200.8 132.6,200.7 134.4,200.6 136.2,200.5 137.9,200.4 139.7,200.3 141.4,200.1 143.2,200.0 145.0,199.8 146.7,199.6 148.5,199.4 150.2,199.2 152.0,199.0 153.8,198.7 155.5,198.5 157.3,198.2 159.0,197.9 160.8,197.5 162.6,197.2 164.3,196.8 166.1,196.4 167.8,195.9 169.6,195.4 171.4,194.9 173.1,194.3 174.9,193.7 176.6,193.1 178.4,192.4 180.2,191.6 181.9,190.8 183.7,189.9 185.4,189.0 187.2,188.0 189.0,187.0 190.7,185.8 192.5,184.6 194.2,183.3 196.0,182.0 197.8,180.5 199.5,179.0 201.3,177.3 203.0,175.6 204.8,173.8 206.6,171.9 208.3,169.8 210.1,167.7 211.8,165.5 213.6,163.1 215.4,160.7 217.1,158.1 218.9,155.5 220.6,152.7 222.4,149.9 224.2,147.0 225.9,144.0 227.7,140.9 229.4,137.8 231.2,134.6 233.0,131.3 234.7,128.0 236.5,124.7 238.2,121.4 240.0,118.0 241.8,114.6 243.5,111.3 245.3,108.0 247.0,104.7 248.8,101.4 250.6,98.2 252.3,95.1 254.1,92.0 255.8,89.0 257.6,86.1 259.4,83.3 261.1,80.5 262.9,77.9 264.6,75.3 266.4,72.9 268.2,70.5 269.9,68.3 271.7,66.2 273.4,64.1 275.2,62.2 277.0,60.4 278.7,58.7 280.5,57.0 282.2,55.5 284.0,54.0 285.8,52.7 287.5,51.4 289.3,50.2 291.0,49.0 292.8,48.0 294.6,47.0 296.3,46.1 298.1,45.2 299.8,44.4 301.6,43.6 303.4,42.9 305.1,42.3 306.9,41.7 308.6,41.1 310.4,40.6 312.2,40.1 313.9,39.6 315.7,39.2 317.4,38.8 319.2,38.5 321.0,38.1 322.7,37.8 324.5,37.5 326.2,37.3 328.0,37.0 329.8,36.8 331.5,36.6 333.3,36.4 335.0,36.2 336.8,36.0 338.6,35.9 340.3,35.7 342.1,35.6 343.8,35.5 345.6,35.4 347.4,35.3 349.1,35.2 350.9,35.1 352.6,35.0 354.4,34.9 356.2,34.9 357.9,34.8 359.7,34.7 361.4,34.7 363.2,34.6 365.0,34.6 366.7,34.5 368.5,34.5 370.2,34.4 372.0,34.4 373.8,34.4 375.5,34.4 377.3,34.3 379.0,34.3 380.8,34.3 382.6,34.3 384.3,34.2 386.1,34.2 387.8,34.2 389.6,34.2 391.4,34.2 393.1,34.2 394.9,34.1 396.6,34.1 398.4,34.1 400.2,34.1 401.9,34.1 403.7,34.1 405.4,34.1 407.2,34.1 409.0,34.1 410.7,34.1 412.5,34.1 414.2,34.1 416.0,34.1" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><polyline points="64.0,202.0 65.8,202.0 67.5,202.0 69.3,202.0 71.0,202.0 72.8,202.0 74.6,202.0 76.3,202.0 78.1,202.0 79.8,202.0 81.6,202.0 83.4,202.0 85.1,202.0 86.9,202.0 88.6,202.0 90.4,202.0 92.2,202.0 93.9,202.0 95.7,202.0 97.4,202.0 99.2,202.0 101.0,202.0 102.7,202.0 104.5,202.0 106.2,202.0 108.0,202.0 109.8,202.0 111.5,202.0 113.3,202.0 115.0,202.0 116.8,202.0 118.6,202.0 120.3,202.0 122.1,202.0 123.8,202.0 125.6,202.0 127.4,202.0 129.1,202.0 130.9,202.0 132.6,202.0 134.4,202.0 136.2,202.0 137.9,202.0 139.7,202.0 141.4,202.0 143.2,202.0 145.0,202.0 146.7,202.0 148.5,202.0 150.2,202.0 152.0,202.0 153.8,202.0 155.5,202.0 157.3,202.0 159.0,202.0 160.8,202.0 162.6,202.0 164.3,202.0 166.1,202.0 167.8,202.0 169.6,202.0 171.4,202.0 173.1,202.0 174.9,202.0 176.6,202.0 178.4,202.0 180.2,202.0 181.9,202.0 183.7,202.0 185.4,202.0 187.2,202.0 189.0,202.0 190.7,202.0 192.5,202.0 194.2,202.0 196.0,202.0 197.8,202.0 199.5,202.0 201.3,202.0 203.0,202.0 204.8,202.0 206.6,202.0 208.3,202.0 210.1,202.0 211.8,201.9 213.6,201.9 215.4,201.8 217.1,201.7 218.9,201.5 220.6,201.1 222.4,200.6 224.2,199.8 225.9,198.5 227.7,196.4 229.4,193.1 231.2,188.0 233.0,180.5 234.7,169.8 236.5,155.5 238.2,137.8 240.0,118.0 241.8,98.2 243.5,80.5 245.3,66.2 247.0,55.5 248.8,48.0 250.6,42.9 252.3,39.6 254.1,37.5 255.8,36.2 257.6,35.4 259.4,34.9 261.1,34.5 262.9,34.3 264.6,34.2 266.4,34.1 268.2,34.1 269.9,34.0 271.7,34.0 273.4,34.0 275.2,34.0 277.0,34.0 278.7,34.0 280.5,34.0 282.2,34.0 284.0,34.0 285.8,34.0 287.5,34.0 289.3,34.0 291.0,34.0 292.8,34.0 294.6,34.0 296.3,34.0 298.1,34.0 299.8,34.0 301.6,34.0 303.4,34.0 305.1,34.0 306.9,34.0 308.6,34.0 310.4,34.0 312.2,34.0 313.9,34.0 315.7,34.0 317.4,34.0 319.2,34.0 321.0,34.0 322.7,34.0 324.5,34.0 326.2,34.0 328.0,34.0 329.8,34.0 331.5,34.0 333.3,34.0 335.0,34.0 336.8,34.0 338.6,34.0 340.3,34.0 342.1,34.0 343.8,34.0 345.6,34.0 347.4,34.0 349.1,34.0 350.9,34.0 352.6,34.0 354.4,34.0 356.2,34.0 357.9,34.0 359.7,34.0 361.4,34.0 363.2,34.0 365.0,34.0 366.7,34.0 368.5,34.0 370.2,34.0 372.0,34.0 373.8,34.0 375.5,34.0 377.3,34.0 379.0,34.0 380.8,34.0 382.6,34.0 384.3,34.0 386.1,34.0 387.8,34.0 389.6,34.0 391.4,34.0 393.1,34.0 394.9,34.0 396.6,34.0 398.4,34.0 400.2,34.0 401.9,34.0 403.7,34.0 405.4,34.0 407.2,34.0 409.0,34.0 410.7,34.0 412.5,34.0 414.2,34.0 416.0,34.0" style="stroke:var(--ok);stroke-width:3.4;fill:none"/><line x1="284.0" y1="27.3" x2="284.0" y2="128.1" style="stroke:var(--accent);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><circle cx="284.0" cy="118.0" r="4.5" style="fill:var(--accent)"/><circle cx="284.0" cy="99.6" r="4.5" style="fill:var(--accent)"/><circle cx="284.0" cy="54.0" r="4.5" style="fill:var(--accent)"/><circle cx="284.0" cy="34.0" r="4.5" style="fill:var(--accent)"/><text x="68.4" y="111.0" font-size="15" text-anchor="start" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round"><tspan font-style="italic">t</tspan> = 1</text><text x="372.0" y="91.0" font-size="15" text-anchor="start" style="fill:var(--ok);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round"><tspan font-style="italic">t</tspan> = 0.75</text><text x="303.4" y="61.0" font-size="15" text-anchor="start" style="fill:var(--ok);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round"><tspan font-style="italic">t</tspan> = 0.5</text><text x="248.8" y="26.0" font-size="15" text-anchor="end" style="fill:var(--ok);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round"><tspan font-style="italic">t</tspan> = 0.25</text>
</svg>
<figcaption>图 8　横轴是现在的位置，纵轴是猜的图。蓝点是 <i>x</i> = 0.5 这一处：<i>t</i> 越小，猜得越肯定。</figcaption>
</figure>

$t = 1$ 时噪声完全盖住了图，站在哪里都只能猜 0。噪声越少，曲线越陡，最后几乎变成一个台阶：在 0 的右边就是白图，左边就是黑图。

## 第八步：从 0.5 走到底

现在可以把整趟路走完了。

**一步**：$t = 1$ 时猜的图是 0，走完全程，落在 $0$。

**两步**：先到 $0.5 - 0.5 \times 0.5 = 0.25$。在 $x = 0.25$、$t = 0.5$，配白图要的噪声是 $(0.25 - 0.5) / 0.5 = -0.5$，配黑图是 $(0.25 + 0.5) / 0.5 = 1.5$，$e^{-\varepsilon^2/2}$ 分别是 0.8825 和 0.3247，份额 0.7311 和 0.2689，猜的图是 $0.7311 - 0.2689 = 0.4621$。最后一步落在猜的图上：$0.4621$。偏白，但还是灰的。

**四步**：每一行都是同样的算法，先算份额，得到猜的图，再算速度和下一站。前两行就是第五步到第七步算过的。

| $t$ | 位置 $x$ | 猜的图 $\hat x_0$ | 速度 $\hat v$ | 下一站 |
| --- | --- | --- | --- | --- |
| 1 | $0.5000$ | $0.0000$ | $0.5000$ | $0.3750$ |
| 0.75 | $0.3750$ | $0.1651$ | $0.2798$ | $0.3050$ |
| 0.5 | $0.3050$ | $0.5442$ | $-0.4783$ | $0.4246$ |
| 0.25 | $0.4246$ | $0.9999$ | $-2.3012$ | $0.9999$ |

落在 $0.9999$，这就是白图。

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="从 0.5 出发走一步、两步、四步的折线，和步子非常小时的弯路">
<line x1="56.0" y1="26.0" x2="400.0" y2="26.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="56.0" y1="155.6" x2="400.0" y2="155.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="56.0" y1="155.6" x2="56.0" y2="160.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="56.0" y="175.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="142.0" y1="155.6" x2="142.0" y2="160.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="142.0" y="175.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.75</text><line x1="228.0" y1="155.6" x2="228.0" y2="160.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="228.0" y="175.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><line x1="314.0" y1="155.6" x2="314.0" y2="160.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="314.0" y="175.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.25</text><line x1="400.0" y1="155.6" x2="400.0" y2="160.6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="400.0" y="175.6" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="56.0" y="194.6" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 1：噪声</text><text x="400.0" y="194.6" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 0：图</text><rect x="407.0" y="15.0" width="22" height="22" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="31.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text><line x1="56.0" y1="134.0" x2="400.0" y2="134.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><polyline points="56.0,80.0 59.4,80.5 62.7,81.0 66.1,81.6 69.5,82.1 72.9,82.6 76.2,83.1 79.6,83.6 83.0,84.1 86.3,84.5 89.7,85.0 93.1,85.5 96.5,85.9 99.8,86.4 103.2,86.8 106.6,87.2 109.9,87.7 113.3,88.1 116.7,88.5 120.1,88.9 123.4,89.3 126.8,89.7 130.2,90.0 133.5,90.4 136.9,90.7 140.3,91.0 143.7,91.3 147.0,91.6 150.4,91.9 153.8,92.2 157.1,92.5 160.5,92.7 163.9,92.9 167.2,93.1 170.6,93.3 174.0,93.4 177.4,93.5 180.7,93.6 184.1,93.7 187.5,93.8 190.8,93.8 194.2,93.7 197.6,93.7 201.0,93.6 204.3,93.4 207.7,93.3 211.1,93.0 214.4,92.7 217.8,92.4 221.2,92.0 224.6,91.6 227.9,91.0 231.3,90.4 234.7,89.8 238.0,89.0 241.4,88.2 244.8,87.4 248.2,86.4 251.5,85.4 254.9,84.3 258.3,83.2 261.6,82.0 265.0,80.7 268.4,79.4 271.8,78.1 275.1,76.8 278.5,75.5 281.9,74.1 285.2,72.7 288.6,71.4 292.0,70.0 295.4,68.6 298.7,67.3 302.1,65.9 305.5,64.5 308.8,63.1 312.2,61.8 315.6,60.4 319.0,59.0 322.3,57.6 325.7,56.3 329.1,54.9 332.4,53.5 335.8,52.2 339.2,50.8 342.6,49.4 345.9,48.0 349.3,46.7 352.7,45.3 356.0,43.9 359.4,42.5 362.8,41.2 366.2,39.8 369.5,38.4 372.9,37.0 376.3,35.7 379.6,34.3 383.0,32.9 386.4,31.6 389.7,30.2 393.1,28.8 400.0,26.0" style="stroke:var(--muted);stroke-width:2.2;stroke-dasharray:6 4;fill:none"/><polyline points="56.0,80.0 400.0,134.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><circle cx="400.0" cy="134.0" r="4" style="fill:var(--warn)"/><polyline points="56.0,80.0 228.0,107.0 400.0,84.1" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><circle cx="228.0" cy="107.0" r="4" style="fill:var(--fg)"/><circle cx="400.0" cy="84.1" r="4" style="fill:var(--fg)"/><polyline points="56.0,80.0 142.0,93.5 228.0,101.1 314.0,88.1 400.0,26.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="142.0" cy="93.5" r="4" style="fill:var(--accent)"/><circle cx="228.0" cy="101.1" r="4" style="fill:var(--accent)"/><circle cx="314.0" cy="88.1" r="4" style="fill:var(--accent)"/><circle cx="400.0" cy="26.0" r="4" style="fill:var(--accent)"/><circle cx="56.0" cy="80.0" r="5.5" style="fill:var(--accent)"/><text x="48.0" y="85.0" font-size="15" text-anchor="end" style="fill:var(--accent)">0.5</text><rect x="407.0" y="123.0" width="22" height="22" fill="rgb(128,128,128)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="139.5" font-size="15" text-anchor="start" style="fill:var(--fg)">0</text><rect x="407.0" y="73.1" width="22" height="22" fill="rgb(186,186,186)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="89.6" font-size="15" text-anchor="start" style="fill:var(--fg)">0.46</text><text x="262.4" y="129.1" font-size="16" text-anchor="middle" style="fill:var(--warn)">1 步</text><text x="324.3" y="113.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">2 步</text><text x="381.1" y="73.5" font-size="16" text-anchor="middle" style="fill:var(--accent)">4 步</text>
</svg>
<figcaption>图 9　同一个出发点 0.5。灰色虚线是步子非常小时的路，它先往下、再往上拐。步数越多，折线贴得越紧；最右边的小方块是落点。</figcaption>
</figure>

看灰色虚线，那是把步子取得非常小时的路。训练用的每一条线都是直的，走出来的路却是**弯的**：刚出发时猜的图是 0，路往下，朝中间去；走到 $t = 0.61$ 附近，猜的图涨到和位置一样，都是 $0.373$，速度变成 0；再往后，猜的图比现在的位置更白，路就掉头往上，奔着 1 去。路会弯，是因为**目标一直在变**：每走一步，对「最后是哪张图」的猜测都在更新。

你可能会担心：跟着平均速度走，黑和白的比例会不会走乱？不会。每一个时刻，平均速度让各处的点流进流出的数量和那些直线一样，所以点的疏密也一样，流匹配和 Rectified Flow 的论文都证明了这一点。换一个训练集算算看：黑图占 80%、白图占 20%，用 200 步走，起点小于 0.844 的都走到黑图，而标准正态小于 0.844 的机会是 80.1%，和 80% 对得上。

<details class="pause"><summary>停一下：出发点换成 −0.5，四步会落在哪里？不用重新算。</summary>

落在 $-0.9999$，也就是黑图。训练集里黑白各半，左右完全对称：把出发点变号，每一步猜的图、速度和位置都跟着变号。表里的每个数加一个负号就是答案。

</details>

## 第九步：步数和误差

欧拉法在每一小段里假定速度不变。路是直的，这个假定没有误差；路是弯的，每一步都会沿着旧方向多冲出去一点。步子越大，冲得越远。

量一下。只看前半程，从 $t = 1$ 走到 $t = 0.5$，步子非常小时停在 0.398。分成不同的步数走：

| 前半程走几步 | 停在 | 差多少 |
| --- | --- | --- |
| 1 | $0.250$ | $0.148$ |
| 2 | $0.305$ | $0.093$ |
| 4 | $0.344$ | $0.054$ |
| 8 | $0.369$ | $0.029$ |
| 16 | $0.383$ | $0.015$ |
| 32 | $0.390$ | $0.008$ |

步数每翻一倍，误差大约减半，越往后越接近一半。所以要很准，就得走很多步，而每一步都要调用一次网络。

再看最后的成绩。把标准正态分布分成机会相等的 1,000 份，每份取中间的一个噪声，各走一趟。离黑图或白图不到 0.1 的算合格：

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="一千个噪声分别走 1、2、4、8 步后的落点分布">
<line x1="74.0" y1="62.0" x2="374.0" y2="62.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="62.0" y="56.0" font-size="16" text-anchor="end" style="fill:var(--fg)">1 步</text><rect x="221.0" y="16.0" width="5.9" height="46.0" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><text x="386.0" y="56.0" font-size="16" text-anchor="start" style="fill:var(--accent)">0</text><line x1="74.0" y1="124.0" x2="374.0" y2="124.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="62.0" y="118.0" font-size="16" text-anchor="end" style="fill:var(--fg)">2 步</text><rect x="74.7" y="116.3" width="5.9" height="7.7" rx="1" style="fill:var(--accent)"/><rect x="82.0" y="111.3" width="5.9" height="12.7" rx="1" style="fill:var(--accent)"/><rect x="89.3" y="111.7" width="5.9" height="12.3" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="96.7" y="112.2" width="5.9" height="11.8" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="104.0" y="112.7" width="5.9" height="11.3" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="111.3" y="113.1" width="5.9" height="10.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="118.6" y="113.3" width="5.9" height="10.7" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="125.9" y="113.5" width="5.9" height="10.5" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="133.2" y="113.9" width="5.9" height="10.1" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="140.6" y="113.9" width="5.9" height="10.1" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="147.9" y="114.1" width="5.9" height="9.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="155.2" y="114.4" width="5.9" height="9.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="162.5" y="114.4" width="5.9" height="9.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="169.8" y="114.6" width="5.9" height="9.4" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="177.1" y="114.6" width="5.9" height="9.4" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="184.5" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="191.8" y="114.6" width="5.9" height="9.4" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="199.1" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="206.4" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="213.7" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="221.0" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="228.4" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="235.7" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="243.0" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="250.3" y="114.6" width="5.9" height="9.4" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="257.6" y="114.8" width="5.9" height="9.2" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="264.9" y="114.6" width="5.9" height="9.4" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="272.3" y="114.6" width="5.9" height="9.4" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="279.6" y="114.4" width="5.9" height="9.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="286.9" y="114.4" width="5.9" height="9.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="294.2" y="114.1" width="5.9" height="9.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="301.5" y="113.9" width="5.9" height="10.1" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="308.8" y="113.9" width="5.9" height="10.1" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="316.2" y="113.5" width="5.9" height="10.5" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="323.5" y="113.3" width="5.9" height="10.7" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="330.8" y="113.1" width="5.9" height="10.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="338.1" y="112.7" width="5.9" height="11.3" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="345.4" y="112.2" width="5.9" height="11.8" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="352.7" y="111.7" width="5.9" height="12.3" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="360.1" y="111.3" width="5.9" height="12.7" rx="1" style="fill:var(--accent)"/><rect x="367.4" y="116.3" width="5.9" height="7.7" rx="1" style="fill:var(--accent)"/><text x="386.0" y="118.0" font-size="16" text-anchor="start" style="fill:var(--accent)">14.1%</text><line x1="74.0" y1="186.0" x2="374.0" y2="186.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="62.0" y="180.0" font-size="16" text-anchor="end" style="fill:var(--fg)">4 步</text><rect x="74.7" y="143.8" width="5.9" height="42.2" rx="1" style="fill:var(--accent)"/><rect x="82.0" y="176.6" width="5.9" height="9.4" rx="1" style="fill:var(--accent)"/><rect x="89.3" y="179.5" width="5.9" height="6.5" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="96.7" y="181.0" width="5.9" height="5.0" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="104.0" y="181.4" width="5.9" height="4.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="111.3" y="181.4" width="5.9" height="4.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="118.6" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="125.9" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="133.2" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="140.6" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="147.9" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="155.2" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="162.5" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="169.8" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="177.1" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="184.5" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="191.8" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="199.1" y="183.9" width="5.9" height="2.1" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="206.4" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="213.7" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="221.0" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="228.4" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="235.7" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="243.0" y="183.9" width="5.9" height="2.1" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="250.3" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="257.6" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="264.9" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="272.3" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="279.6" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="286.9" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="294.2" y="183.1" width="5.9" height="2.9" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="301.5" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="308.8" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="316.2" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="323.5" y="182.4" width="5.9" height="3.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="330.8" y="181.4" width="5.9" height="4.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="338.1" y="181.4" width="5.9" height="4.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="345.4" y="181.0" width="5.9" height="5.0" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="352.7" y="179.5" width="5.9" height="6.5" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="360.1" y="176.6" width="5.9" height="9.4" rx="1" style="fill:var(--accent)"/><rect x="367.4" y="143.8" width="5.9" height="42.2" rx="1" style="fill:var(--accent)"/><text x="386.0" y="180.0" font-size="16" text-anchor="start" style="fill:var(--accent)">89.3%</text><line x1="74.0" y1="248.0" x2="374.0" y2="248.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="62.0" y="242.0" font-size="16" text-anchor="end" style="fill:var(--fg)">8 步</text><rect x="74.7" y="202.0" width="5.9" height="46.0" rx="1" style="fill:var(--accent)"/><rect x="118.6" y="245.9" width="5.9" height="2.1" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="323.5" y="245.9" width="5.9" height="2.1" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="367.4" y="202.0" width="5.9" height="46.0" rx="1" style="fill:var(--accent)"/><text x="386.0" y="242.0" font-size="16" text-anchor="start" style="fill:var(--accent)">99.8%</text><rect x="68.7" y="257.0" width="18" height="18" fill="rgb(0,0,0)" style="stroke:var(--muted);stroke-width:1.2"/><text x="77.7" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">−1</text><rect x="215.0" y="257.0" width="18" height="18" fill="rgb(128,128,128)" style="stroke:var(--muted);stroke-width:1.2"/><text x="224.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="361.3" y="257.0" width="18" height="18" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="370.3" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text>
</svg>
<figcaption>图 10　1,000 个噪声的落点（柱高按个数开平方画，矮柱才看得见）。蓝色是合格的，右边是合格的比例，按整个正态分布算。</figcaption>
</figure>

一步，全部停在中灰。两步，只有 14.1% 合格。四步 89.3%，八步 99.8%。四步时不合格的，起点全在 $-0.135$ 到 $0.135$ 之间：它们离黑白的分界线最近，要走到很晚才看得出该去哪边。

我们的图只有一个像素、训练集只有两张图，八步就够了。真实的图有成千上万个数，训练集的图也多得多，路弯得更复杂，步数也就要多得多：第十一步会列出两个没有蒸馏过的图像模型，官方给的设置是 28 到 50 步。

## 第十步：把路掰直

路弯是因为直线交叉，直线交叉是因为噪声和图是**随便配对**的。那就换一种配法。

训练好的网络已经给每份噪声安排了去处：从某个噪声出发，走足够多的小步，它总会走到某一张图。把这个去处记下来，当作新的配对（下表用 50 步走）：

| 噪声 | 走到的图 | 新直线的速度 $\varepsilon - x_0$ |
| --- | --- | --- |
| $1.2$ | 白，$1$ | $0.2$ |
| $0.5$ | 白，$1$ | $-0.5$ |
| $-0.3$ | 黑，$-1$ | $0.7$ |
| $-0.8$ | 黑，$-1$ | $0.2$ |

然后用这些新的配对，从头再连一次直线：

<figure class="fig">
<svg viewBox="0 0 480 274" role="img" aria-label="左边是随便配对的 40 条直线，右边是重新配对后的 40 条直线">
<line x1="30.0" y1="86.0" x2="202.0" y2="86.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="30.0" y1="170.0" x2="202.0" y2="170.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="30.0" y1="220.4" x2="202.0" y2="220.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="30.0" y1="220.4" x2="30.0" y2="225.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="30.0" y="240.4" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="202.0" y1="220.4" x2="202.0" y2="225.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="202.0" y="240.4" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="30.0" y1="126.3" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="108.5" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="119.2" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="115.1" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="105.7" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="195.9" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="132.3" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="102.5" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="106.7" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="37.7" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="115.4" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="94.1" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="106.6" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="159.5" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="107.1" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="85.2" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="93.1" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="126.4" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="176.7" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="98.8" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="109.0" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="97.6" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="71.5" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="111.1" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="135.1" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="150.4" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="152.1" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="113.3" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="109.8" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="86.9" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="112.0" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="139.0" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="137.5" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="73.3" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="140.8" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="105.1" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="65.4" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="110.7" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="93.5" x2="202.0" y2="170.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><line x1="30.0" y1="124.0" x2="202.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.1;stroke-opacity:0.6;fill:none"/><rect x="206.0" y="77.0" width="18" height="18" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><rect x="206.0" y="161.0" width="18" height="18" fill="rgb(0,0,0)" style="stroke:var(--muted);stroke-width:1.2"/><text x="116.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">随便配对</text><text x="116.0" y="262.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">交叉 187 处</text><line x1="266.0" y1="86.0" x2="438.0" y2="86.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="266.0" y1="170.0" x2="438.0" y2="170.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="266.0" y1="220.4" x2="438.0" y2="220.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="266.0" y1="220.4" x2="266.0" y2="225.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="266.0" y="240.4" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="438.0" y1="220.4" x2="438.0" y2="225.4" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="438.0" y="240.4" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="266.0" y1="126.3" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="108.5" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="119.2" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="115.1" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="105.7" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="195.9" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="132.3" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="102.5" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="106.7" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="37.7" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="115.4" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="94.1" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="106.6" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="159.5" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="107.1" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="85.2" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="93.1" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="126.4" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="176.7" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="98.8" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="109.0" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="97.6" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="71.5" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="111.1" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="135.1" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="150.4" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="152.1" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="113.3" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="109.8" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="86.9" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="112.0" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="139.0" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="137.5" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="73.3" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="140.8" x2="438.0" y2="170.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="105.1" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="65.4" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="110.7" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="93.5" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><line x1="266.0" y1="124.0" x2="438.0" y2="86.0" style="stroke:var(--accent);stroke-width:1.1;stroke-opacity:0.75;fill:none"/><rect x="442.0" y="77.0" width="18" height="18" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><rect x="442.0" y="161.0" width="18" height="18" fill="rgb(0,0,0)" style="stroke:var(--muted);stroke-width:1.2"/><text x="352.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">重新配对</text><text x="352.0" y="262.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">交叉 0 处</text>
</svg>
<figcaption>图 11　同样 40 个噪声。左边每个噪声随便配一张图；右边每个噪声配它自己走到的那张图，直线就不再交叉。</figcaption>
</figure>

左边 40 条线随便配对，交叉 187 处；右边重新配对，一处都没有。为什么？

1. 走的时候，每个位置、每个时刻只有一个速度。两条路要是碰到同一点，之后就只能走同一条，**不可能互相穿过去**。
2. 所以出发时谁在上面，到终点时谁还在上面（或者走到同一张图）。
3. 新的直线，两头的上下顺序都没变，中间也就不会交叉。

不交叉，在走到终点之前，每个点上就最多只有一条线经过，「平均速度」就是这条线自己的速度。在起点 0.5，现在只有一个答案：配白图，$v = 0.5 - 1 = -0.5$。一步走完：

$$
0.5 - 1 \times (-0.5) = 1
$$

原来一步只能落在 0，现在一步就落在白图上。实验 05 真的训练了两个小网络来比：随便配对的那个，1,000 个噪声走一步，没有一个合格；重新配对的那个，走一步就有八成合格。剩下的大多从 0 附近出发：在 0 的两边，答案要从黑图一下子跳到白图，小网络画不出这么陡的台阶。拿这批新配对再训练一次网络，这个做法叫 **reflow**，整套方法叫 **Rectified Flow**（Liu 等，2022，rectify 就是「弄直」）。Stable Diffusion 3 也说自己用的是 rectified flow，指的只是直线这一半，它的论文里没有掰直自己的模型。

两点要说清楚。第一，上面第 3 条「顺序不变就不交叉」只对一条数轴成立。真实的图有很多维，掰一次不保证完全直；论文证明的是，反复掰，路会越来越直。第二，掰直要花钱：每一对新的噪声和图，都得让老网络完整地走一趟。InstaFlow（2023）用 Stable Diffusion 做这件事：先让它走 25 步，生成 160 万对噪声和图，拿来掰直；再用掰直后的网络生成 160 万对，做第十一步要讲的蒸馏。最后做到一步出图，在一块 A100 上 0.09 s 画一张 512 × 512 的图。

<details class="pause"><summary>停一下：掰直之后，一步走完的结果会比老网络走 50 步更好吗？</summary>

不会比它更好。新的配对里，每张图都是老网络走 50 步画出来的，新网络学的答案就是这些图。老网络画错的地方，会原样教给新网络。掰直省的是步数，不是提高画质。

</details>

## 第十一步：让学生少走几步

掰直改的是整条路。还有一个更直接的办法：不管中间怎么走，只要求**落脚点对**。这就是蒸馏，和蒸馏那一讲一样有老师和学生，只是学的东西换了：老师是走很多步的网络，学生要用一步走到老师走好几步才到的地方。

用第八步的表。老师从 $0.5$ 出发，四个落脚点依次是 $0.3750$、$0.3050$、$0.4246$、$0.9999$。学生的第一步要从 0.5 直接到 $0.3050$，时间过去了 0.5，需要的速度是：

$$
\frac{0.5 - 0.3050}{0.5} = 0.3899
$$

第二步从 $0.3050$ 直接到 $0.9999$：

$$
\frac{ 0.3050 - 0.9999 }{0.5} = -1.3898
$$

训练学生还是用平方误差，只是答案换成了这样算出来的速度。学会以后，四步就变成了两步。这个学生再当老师，教一个只走一步的学生，它要的速度是 $(0.5 - 0.9999) / 1 = -0.4999$。

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="老师走四步的折线，学生两步和一步的直线">
<line x1="56.0" y1="30.0" x2="400.0" y2="30.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="56.0" y1="142.0" x2="400.0" y2="142.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="56.0" y1="142.0" x2="56.0" y2="147.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="56.0" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="142.0" y1="142.0" x2="142.0" y2="147.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="142.0" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.75</text><line x1="228.0" y1="142.0" x2="228.0" y2="147.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="228.0" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><line x1="314.0" y1="142.0" x2="314.0" y2="147.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="314.0" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.25</text><line x1="400.0" y1="142.0" x2="400.0" y2="147.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="400.0" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="56.0" y="181.0" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 1：噪声</text><text x="400.0" y="181.0" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 0：图</text><rect x="407.0" y="19.0" width="22" height="22" fill="rgb(255,255,255)" style="stroke:var(--muted);stroke-width:1.2"/><text x="435.0" y="35.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text><polyline points="56.0,86.0 142.0,100.0 228.0,107.8 314.0,94.4 400.0,30.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><polyline points="56.0,86.0 228.0,107.8 400.0,30.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><polyline points="56.0,86.0 400.0,30.0" style="stroke:var(--warn);stroke-width:2.4;stroke-dasharray:7 4;fill:none"/><circle cx="56.0" cy="86.0" r="4.5" style="fill:var(--accent)"/><circle cx="142.0" cy="100.0" r="4.5" style="fill:var(--accent)"/><circle cx="228.0" cy="107.8" r="4.5" style="fill:var(--accent)"/><circle cx="314.0" cy="94.4" r="4.5" style="fill:var(--accent)"/><circle cx="400.0" cy="30.0" r="4.5" style="fill:var(--accent)"/><text x="173.0" y="53.5" font-size="16" text-anchor="middle" style="fill:var(--warn)">学生 1 步</text><text x="193.6" y="89.4" font-size="16" text-anchor="middle" style="fill:var(--ok)">学生 2 步</text><text x="314.0" y="119.6" font-size="16" text-anchor="middle" style="fill:var(--accent)">老师 4 步</text><text x="48.0" y="91.0" font-size="15" text-anchor="end" style="fill:var(--accent)">0.5</text>
</svg>
<figcaption>图 12　老师的 4 步（蓝）、学生的 2 步（绿）、再合并成的 1 步（橙）。学生只要求在自己的落脚点上和老师重合。</figcaption>
</figure>

每一轮步数减半，这叫**逐级蒸馏**（progressive distillation，Salimans 和 Ho，2022）：论文从最多 8192 步的老师开始，一轮轮减半到 4 步。

学生学的这个速度也是一种「平均速度」，但和第五步的不是一回事。第五步是**同一点上、很多条直线**的平均；这里是**同一条弯路上、一段时间里**的平均，就像一段山路的总路程除以总时间。2025 年的 MeanFlow 干脆让网络一开始就学后一种，不需要老师，在 ImageNet 256 × 256 上一步出图的 FID 是 3.43（FID 衡量和真实图的整体差距，越低越好）。

只要求落脚点对，还有一个毛病：学生的本事不够时，拿不准的地方又会去猜平均，画出来发糊。所以 SDXL-Turbo、Z-Image-Turbo 这类少步模型会再加一种损失：不要求和老师逐点相同，只要求「看起来像真的图、像老师画的图」。代价往往是**花样变少**：换一个随机种子，画出来的图更相像。下面两家在自己的模型卡和仓库说明里都写明了这个取舍（2026-12-28 核实）：

| 模型 | 步数 | 官方怎么说花样 |
| --- | --- | --- |
| FLUX.2 [klein] Base | 50 | 比蒸馏版更多样 |
| FLUX.2 [klein] | 4 | 不如 Base |
| Z-Image | 28 到 50 | 高 |
| Z-Image-Turbo | 8 | 低 |

基础版每一步还要为 guidance 跑两次网络，FLUX.2 [klein] Base 走 50 步就是 100 次；蒸馏版把 guidance 也一起学了进去，4 步就是 4 次，按这个推算是 25 倍。

<details class="pause"><summary>停一下：学生一步的速度 −0.4999，和掰直后起点的速度 −0.5 几乎一样，这两个办法是一回事吗？</summary>

在起点上，它们学的是同一件事：从 0.5 直接去白图。差别在半路。掰直以后，网络在直线上的每一点都要给出正确的速度，走一步、两步、四步都可以；蒸馏只管学生自己要停的那几个落脚点，按几步训练的，就按几步用。

</details>

## 第十二步：时间 $t$ 怎么取

训练时每道题都要抽一个 $t$。均匀地抽最简单，但不是每个 $t$ 都一样值得练。用第七步的「猜的图」来看：给定时刻 $t$，猜的图离真图平均差多少？这里算的是平方误差，对这个时刻所有可能的位置，按常见程度取平均。$t = 1$ 时只能猜 0，真图是 1 或 −1，平方误差是 1，完全不知道；$t = 0.75$ 时是 0.899；$t = 0.5$ 时是 0.450；$t = 0.25$ 时只剩 0.004。

也就是说，黑还是白，有 90% 是在 0.75 到 0.25 这中间一半的时间里定下来的。两头反而好学：$t$ 接近 1，猜平均就行；$t$ 接近 0，图几乎就摆在眼前。所以 Stable Diffusion 3 训练时**多抽中间**：先抽一个标准正态的数 $z$，再令

$$
t = \frac{1}{1 + e^{-z}}
$$

$z = 0$ 对应 $t = 0.5$。$z$ 大多在 0 附近，$t$ 也就大多在中间：这样抽，有 73% 的题落在 0.25 到 0.75 之间，均匀抽只有 50%。论文比较了很多种抽法，这一种在不同步数下都排在前列，超过了均匀抽。

**图越大，越要往噪声那头偏。** 假设一张图有 4 个像素，而且 4 个像素都一样，全黑或全白。4 个像素各加一份独立的噪声。要看出是黑是白，看它们的平均最准：图的部分不变，还是 $\pm 1$；噪声互相抵消，标准差从 1 缩成 $1 / \sqrt{4} = 0.5$（$n$ 个独立的随机数取平均，标准差是原来的 $1/\sqrt{n}$，这是《随机数、平均与方差》那一讲的结论）。同一个 $t$，大图看起来更清楚。

要让它和一个像素时一样难认，就要多加噪声。一个像素、$t = 0.5$ 时，噪声和图的比是 $\frac{t}{1 - t} = \frac{0.5}{0.5} = 1$。4 个像素时噪声小了一半，这个比要变成 2 才能补回来：

$$
\frac{t}{1 - t} = 2 \quad\Rightarrow\quad t = \frac{2}{3}
$$

一般地，把比值放大 $s$ 倍，原来的时刻 $t$ 就要换成 $t'$：

$$
\frac{t'}{1 - t'} = \frac{s\,t}{1 - t}
$$

两边乘 $(1 - t')(1 - t)$，去掉分母，再把带 $t'$ 的项都移到左边：

$$
\begin{aligned}
t'\,(1 - t) &= s\,t\,(1 - t') \\
t'\,(1 - t) + s\,t\,t' &= s\,t \\
t'\,\bigl(1 + (s - 1)\,t\bigr) &= s\,t
\end{aligned}
$$

除以括号里的数：

$$
t' = \frac{s\,t}{1 + (s - 1)\,t}
$$

代 $s = 2$、$t = 0.5$ 核对：$\frac{1}{1 + 0.5} = 0.667$，对得上。像素变成 $n$ 倍，$s$ 就取 $\sqrt{n}$。

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="像素数不同时，还猜不准的程度随 t 变化的曲线">
<line x1="50.0" y1="196.0" x2="440.0" y2="196.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="50.0" y1="196.0" x2="50.0" y2="34.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="42.0" y="51.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="42.0" y="201.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="56.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">还猜不准的程度</text><line x1="50.0" y1="196.0" x2="50.0" y2="201.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="217.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="147.5" y1="196.0" x2="147.5" y2="201.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="147.5" y="217.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.75</text><line x1="245.0" y1="196.0" x2="245.0" y2="201.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="245.0" y="217.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><line x1="342.5" y1="196.0" x2="342.5" y2="201.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="342.5" y="217.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.25</text><line x1="440.0" y1="196.0" x2="440.0" y2="201.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="440.0" y="217.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><polyline points="50.0,46.0 52.4,46.0 54.9,46.0 57.3,46.1 59.8,46.1 62.2,46.2 64.6,46.2 67.1,46.3 69.5,46.4 71.9,46.5 74.4,46.7 76.8,46.8 79.2,47.0 81.7,47.2 84.1,47.4 86.6,47.6 89.0,47.8 91.4,48.1 93.9,48.4 96.3,48.7 98.8,49.0 101.2,49.3 103.6,49.7 106.1,50.1 108.5,50.5 110.9,51.0 113.4,51.4 115.8,51.9 118.3,52.5 120.7,53.0 123.1,53.6 125.6,54.2 128.0,54.8 130.4,55.5 132.9,56.2 135.3,56.9 137.8,57.7 140.2,58.5 142.6,59.3 145.1,60.2 147.5,61.1 149.9,62.0 152.4,63.0 154.8,64.0 157.2,65.0 159.7,66.1 162.1,67.2 164.6,68.4 167.0,69.6 169.4,70.8 171.9,72.1 174.3,73.4 176.8,74.7 179.2,76.1 181.6,77.6 184.1,79.0 186.5,80.6 188.9,82.1 191.4,83.7 193.8,85.4 196.2,87.0 198.7,88.8 201.1,90.5 203.6,92.3 206.0,94.2 208.4,96.1 210.9,98.0 213.3,99.9 215.8,101.9 218.2,104.0 220.6,106.1 223.1,108.2 225.5,110.3 227.9,112.5 230.4,114.7 232.8,117.0 235.2,119.2 237.7,121.5 240.1,123.9 242.6,126.2 245.0,128.6 247.4,130.9 249.9,133.3 252.3,135.7 254.8,138.2 257.2,140.6 259.6,143.0 262.1,145.4 264.5,147.9 266.9,150.3 269.4,152.6 271.8,155.0 274.2,157.4 276.7,159.7 279.1,162.0 281.6,164.2 284.0,166.4 286.4,168.6 288.9,170.7 291.3,172.7 293.8,174.7 296.2,176.6 298.6,178.4 301.1,180.1 303.5,181.8 305.9,183.3 308.4,184.8 310.8,186.2 313.2,187.4 315.7,188.6 318.1,189.7 320.6,190.6 323.0,191.5 325.4,192.3 327.9,193.0 330.3,193.6 332.8,194.1 335.2,194.5 337.6,194.9 340.1,195.1 342.5,195.4 344.9,195.6 347.4,195.7 349.8,195.8 352.2,195.9 354.7,195.9 357.1,196.0 359.6,196.0 362.0,196.0 364.4,196.0 366.9,196.0 369.3,196.0 371.8,196.0 374.2,196.0 376.6,196.0 379.1,196.0 381.5,196.0 383.9,196.0 386.4,196.0 388.8,196.0 391.2,196.0 393.7,196.0 396.1,196.0 398.6,196.0 401.0,196.0 403.4,196.0 405.9,196.0 408.3,196.0 410.8,196.0 413.2,196.0 415.6,196.0 418.1,196.0 420.5,196.0 422.9,196.0 425.4,196.0 427.8,196.0 430.2,196.0 432.7,196.0" style="stroke:var(--ok);stroke-width:3.2;fill:none"/><polyline points="50.0,46.0 52.4,46.0 54.9,46.1 57.3,46.2 59.8,46.4 62.2,46.6 64.6,46.9 67.1,47.2 69.5,47.6 71.9,48.1 74.4,48.6 76.8,49.2 79.2,49.8 81.7,50.6 84.1,51.3 86.6,52.2 89.0,53.1 91.4,54.0 93.9,55.1 96.3,56.2 98.8,57.4 101.2,58.6 103.6,59.9 106.1,61.3 108.5,62.7 110.9,64.2 113.4,65.8 115.8,67.5 118.3,69.2 120.7,70.9 123.1,72.8 125.6,74.7 128.0,76.6 130.4,78.6 132.9,80.7 135.3,82.8 137.8,85.0 140.2,87.2 142.6,89.5 145.1,91.8 147.5,94.2 149.9,96.6 152.4,99.0 154.8,101.5 157.2,104.0 159.7,106.6 162.1,109.2 164.6,111.8 167.0,114.4 169.4,117.0 171.9,119.7 174.3,122.3 176.8,125.0 179.2,127.7 181.6,130.3 184.1,133.0 186.5,135.7 188.9,138.3 191.4,140.9 193.8,143.5 196.2,146.1 198.7,148.6 201.1,151.1 203.6,153.6 206.0,156.0 208.4,158.4 210.9,160.7 213.3,163.0 215.8,165.2 218.2,167.3 220.6,169.4 223.1,171.4 225.5,173.3 227.9,175.2 230.4,176.9 232.8,178.6 235.2,180.2 237.7,181.7 240.1,183.1 242.6,184.5 245.0,185.7 247.4,186.9 249.9,187.9 252.3,188.9 254.8,189.8 257.2,190.7 259.6,191.4 262.1,192.1 264.5,192.7 266.9,193.2 269.4,193.7 271.8,194.1 274.2,194.4 276.7,194.7 279.1,195.0 281.6,195.2 284.0,195.4 286.4,195.5 288.9,195.6 291.3,195.7 293.8,195.8 296.2,195.9 298.6,195.9 301.1,195.9 303.5,196.0 305.9,196.0 308.4,196.0 310.8,196.0 313.2,196.0 315.7,196.0 318.1,196.0 320.6,196.0 323.0,196.0 325.4,196.0 327.9,196.0 330.3,196.0 332.8,196.0 335.2,196.0 337.6,196.0 340.1,196.0 342.5,196.0 344.9,196.0 347.4,196.0 349.8,196.0 352.2,196.0 354.7,196.0 357.1,196.0 359.6,196.0 362.0,196.0 364.4,196.0 366.9,196.0 369.3,196.0 371.8,196.0 374.2,196.0 376.6,196.0 379.1,196.0 381.5,196.0 383.9,196.0 386.4,196.0 388.8,196.0 391.2,196.0 393.7,196.0 396.1,196.0 398.6,196.0 401.0,196.0 403.4,196.0 405.9,196.0 408.3,196.0 410.8,196.0 413.2,196.0 415.6,196.0 418.1,196.0 420.5,196.0 422.9,196.0 425.4,196.0 427.8,196.0 430.2,196.0 432.7,196.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><polyline points="50.0,46.0 52.4,46.1 54.9,46.4 57.3,46.9 59.8,47.6 62.2,48.5 64.6,49.6 67.1,50.9 69.5,52.4 71.9,54.1 74.4,56.0 76.8,58.1 79.2,60.4 81.7,62.8 84.1,65.4 86.6,68.2 89.0,71.1 91.4,74.1 93.9,77.3 96.3,80.6 98.8,84.0 101.2,87.5 103.6,91.1 106.1,94.7 108.5,98.4 110.9,102.1 113.4,105.9 115.8,109.7 118.3,113.5 120.7,117.3 123.1,121.1 125.6,124.8 128.0,128.6 130.4,132.2 132.9,135.9 135.3,139.4 137.8,142.9 140.2,146.4 142.6,149.7 145.1,152.9 147.5,156.0 149.9,159.0 152.4,161.9 154.8,164.7 157.2,167.4 159.7,169.9 162.1,172.3 164.6,174.5 167.0,176.6 169.4,178.6 171.9,180.5 174.3,182.2 176.8,183.8 179.2,185.3 181.6,186.6 184.1,187.8 186.5,188.9 188.9,189.9 191.4,190.8 193.8,191.6 196.2,192.3 198.7,192.9 201.1,193.4 203.6,193.8 206.0,194.2 208.4,194.6 210.9,194.9 213.3,195.1 215.8,195.3 218.2,195.4 220.6,195.6 223.1,195.7 225.5,195.8 227.9,195.8 230.4,195.9 232.8,195.9 235.2,195.9 237.7,196.0 240.1,196.0 242.6,196.0 245.0,196.0 247.4,196.0 249.9,196.0 252.3,196.0 254.8,196.0 257.2,196.0 259.6,196.0 262.1,196.0 264.5,196.0 266.9,196.0 269.4,196.0 271.8,196.0 274.2,196.0 276.7,196.0 279.1,196.0 281.6,196.0 284.0,196.0 286.4,196.0 288.9,196.0 291.3,196.0 293.8,196.0 296.2,196.0 298.6,196.0 301.1,196.0 303.5,196.0 305.9,196.0 308.4,196.0 310.8,196.0 313.2,196.0 315.7,196.0 318.1,196.0 320.6,196.0 323.0,196.0 325.4,196.0 327.9,196.0 330.3,196.0 332.8,196.0 335.2,196.0 337.6,196.0 340.1,196.0 342.5,196.0 344.9,196.0 347.4,196.0 349.8,196.0 352.2,196.0 354.7,196.0 357.1,196.0 359.6,196.0 362.0,196.0 364.4,196.0 366.9,196.0 369.3,196.0 371.8,196.0 374.2,196.0 376.6,196.0 379.1,196.0 381.5,196.0 383.9,196.0 386.4,196.0 388.8,196.0 391.2,196.0 393.7,196.0 396.1,196.0 398.6,196.0 401.0,196.0 403.4,196.0 405.9,196.0 408.3,196.0 410.8,196.0 413.2,196.0 415.6,196.0 418.1,196.0 420.5,196.0 422.9,196.0 425.4,196.0 427.8,196.0 430.2,196.0 432.7,196.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><polyline points="50.0,46.0 52.4,46.4 54.9,47.5 57.3,49.4 59.8,52.1 62.2,55.4 64.6,59.3 67.1,63.9 69.5,68.9 71.9,74.3 74.4,80.0 76.8,86.0 79.2,92.2 81.7,98.6 84.1,104.9 86.6,111.3 89.0,117.6 91.4,123.8 93.9,129.9 96.3,135.8 98.8,141.4 101.2,146.8 103.6,151.9 106.1,156.7 108.5,161.2 110.9,165.4 113.4,169.2 115.8,172.7 118.3,175.9 120.7,178.8 123.1,181.4 125.6,183.7 128.0,185.7 130.4,187.5 132.9,189.0 135.3,190.3 137.8,191.4 140.2,192.3 142.6,193.1 145.1,193.7 147.5,194.2 149.9,194.7 152.4,195.0 154.8,195.2 157.2,195.4 159.7,195.6 162.1,195.7 164.6,195.8 167.0,195.9 169.4,195.9 171.9,195.9 174.3,196.0 176.8,196.0 179.2,196.0 181.6,196.0 184.1,196.0 186.5,196.0 188.9,196.0 191.4,196.0 193.8,196.0 196.2,196.0 198.7,196.0 201.1,196.0 203.6,196.0 206.0,196.0 208.4,196.0 210.9,196.0 213.3,196.0 215.8,196.0 218.2,196.0 220.6,196.0 223.1,196.0 225.5,196.0 227.9,196.0 230.4,196.0 232.8,196.0 235.2,196.0 237.7,196.0 240.1,196.0 242.6,196.0 245.0,196.0 247.4,196.0 249.9,196.0 252.3,196.0 254.8,196.0 257.2,196.0 259.6,196.0 262.1,196.0 264.5,196.0 266.9,196.0 269.4,196.0 271.8,196.0 274.2,196.0 276.7,196.0 279.1,196.0 281.6,196.0 284.0,196.0 286.4,196.0 288.9,196.0 291.3,196.0 293.8,196.0 296.2,196.0 298.6,196.0 301.1,196.0 303.5,196.0 305.9,196.0 308.4,196.0 310.8,196.0 313.2,196.0 315.7,196.0 318.1,196.0 320.6,196.0 323.0,196.0 325.4,196.0 327.9,196.0 330.3,196.0 332.8,196.0 335.2,196.0 337.6,196.0 340.1,196.0 342.5,196.0 344.9,196.0 347.4,196.0 349.8,196.0 352.2,196.0 354.7,196.0 357.1,196.0 359.6,196.0 362.0,196.0 364.4,196.0 366.9,196.0 369.3,196.0 371.8,196.0 374.2,196.0 376.6,196.0 379.1,196.0 381.5,196.0 383.9,196.0 386.4,196.0 388.8,196.0 391.2,196.0 393.7,196.0 396.1,196.0 398.6,196.0 401.0,196.0 403.4,196.0 405.9,196.0 408.3,196.0 410.8,196.0 413.2,196.0 415.6,196.0 418.1,196.0 420.5,196.0 422.9,196.0 425.4,196.0 427.8,196.0 430.2,196.0 432.7,196.0" style="stroke:var(--ok);stroke-width:1.2;fill:none"/><text x="246.1" y="125.0" font-size="15" text-anchor="start" style="fill:var(--ok);paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round">1 个像素</text><text x="166.1" y="133.0" font-size="15" text-anchor="end" style="fill:var(--ok)">4</text><text x="116.1" y="133.0" font-size="15" text-anchor="end" style="fill:var(--ok)">16</text><text x="83.3" y="133.0" font-size="15" text-anchor="end" style="fill:var(--ok)">64</text><text x="50.0" y="238.0" font-size="15" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 1：噪声</text><text x="440.0" y="238.0" font-size="15" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan> = 0：图</text>
</svg>
<figcaption>图 13　纵轴是猜的图和真图的平均平方误差，1 是完全不知道，0 是已经确定。图越大（数字是像素数），曲线越往左靠：在噪声还很多的时候就定下来了。</figcaption>
</figure>

图 13 里，误差降到一半（0.5）的时刻，一个像素是 $t = 0.52$，4 个像素是 0.68，16 个是 0.81，64 个是 0.90。大图在噪声还很多的时候就定下了是黑是白，训练和采样的时刻都要跟着挪过去，这叫**时间偏移**（shift）。

真实的图当然不是每个像素都一样，所以 $\sqrt{n}$ 只是参考。Stable Diffusion 3 从 256 × 256 换到 1024 × 1024，像素是 16 倍，按式子 $s = 4$。论文没有照搬，而是请人比较不同偏移量画出来的图：大于 1.5 的明显更受欢迎，再往上差别就不大了，最后定在 3.0。把 $s = 3$ 用到四步采样，原来的时刻 1、0.75、0.5、0.25 就变成 1、0.9、0.75、0.5：前面的步子变小，最后一步变大。

## 第十三步：它和扩散是什么关系

站在一点上，知道速度 $v$，就能换算出另外两个数。从 $\hat v = (x - \hat x_0) / t$ 移项，得到猜的图：

$$
\hat x_0 = x - t\,\hat v
$$

再由 $v = \varepsilon - x_0$，得到猜的噪声：

$$
\hat\varepsilon = \hat x_0 + \hat v = x + (1 - t)\,\hat v
$$

代 $x = 0.375$、$t = 0.75$、$\hat v = 0.2798$：

$$
\begin{aligned}
\hat x_0 &= 0.375 - 0.75 \times 0.2798 = 0.1651 \\
\hat\varepsilon &= 0.375 + 0.25 \times 0.2798 = 0.4450
\end{aligned}
$$

猜速度、猜噪声、猜原图，三者知道一个就有了另外两个。

采样也对得上。上一讲的 DDIM 是：先猜出原图，再按目标时刻的比例，把它和同一个猜的噪声重新混合。用直线的比例走到 $t' = 0.5$：

$$
0.5 \times 0.1651 + 0.5 \times 0.4450 = 0.3050
$$

正是四步那张表里第三行的位置。也就是说，**流匹配的一步欧拉法，就是把 DDIM 用在直线的混合比例上**。两者不是两种东西，是同一件事的两种写法，区别在混合的比例和训练时各个 $t$ 的分量。

所以「流匹配少走很多步」要拆成两句话来说。只换成直线，好处有限：路照样会弯，只是 Stable Diffusion 3 的比较里，减少步数时它的画质掉得比别的配方慢。真正降到一到四步，要靠第十步的掰直、第十一步的蒸馏，或者像 MeanFlow 那样，让网络一开始就学一段时间里的平均速度。

读论文时留意方向。这一讲和 Stable Diffusion 3 一样，$t = 1$ 是噪声；流匹配的原论文、Wan 的技术报告和 π0 的论文反过来，$t = 0$ 是噪声、$t = 1$ 是图，速度是「图减噪声」，正负号也跟着反过来。不过 Wan 和 π0 公开的代码又换回了 $t = 1$ 是噪声，读代码时要再核对一次。两种写法道理完全一样。

现在用它的不只是图像模型（2026-12-28 核实）：视频模型 Wan 2.1 文生视频默认走 50 步，时间偏移 5.0；语音合成 F5-TTS 走 16 或 32 步；机器人动作模型 π0 用 10 步欧拉法算出一串动作。它们学的都是同一个问题：站在这里，该往哪走。

## 实验里讲了什么

1. **01 走一趟**：拖噪声的起点和步数，看折线怎样贴近弯路，每一步的位置、猜的图和速度都列成表；换成只有一张图，路就变直。
2. **02 经过一点的线**：在一片训练直线里点任意位置，看经过这里的线各占多少份额、平均速度是多少，再和真的数出来的平均比一比；同时换算出猜的图和猜的噪声。
3. **03 步数和成绩**：1,000 个噪声各走一趟，拖步数，看合格的比例。
4. **04 训练一个小网络**：在页面里真的训练，看它的速度曲线怎样贴上平均速度，损失停在哪条线上面。
5. **05 掰直**：重新配对，看交叉数变成 0，再训练一次，看一步的落点怎么变。
6. **06 图越大，时间越往噪声偏**：拖像素数和偏移量，看做决定的那段时间挪到了哪里，有几步落在里面。

## 和前后两讲的关系

上一讲讲了怎样从噪声里画出图，步数是它最大的代价。这一讲说清了步数为什么省不掉、怎样才能省：路弯是因为直线交叉，要掰直、蒸馏，或者直接学一段时间里的平均速度，才走得快。用到的零件都在前面：平方误差和训练循环来自梯度下降与扩散两讲，份额就是 softmax，老师和学生来自蒸馏那一讲。

下一讲讲视频生成。一段几秒钟的视频要同时画几十帧，每走一步都比画一张图贵得多，步数是 50 还是 4，差别就更大了。

## 延伸阅读

- Lipman 等，*Flow Matching for Generative Modeling*，2022（arXiv 2210.02747）。
- Liu, Gong, Liu，*Flow Straight and Fast: Learning to Generate and Transfer Data with Rectified Flow*，2022（arXiv 2209.03003）：直线、不相交、reflow。
- Liu 等，*InstaFlow: One Step is Enough for High-Quality Diffusion-Based Text-to-Image Generation*，2023（arXiv 2309.06380）。
- Salimans, Ho，*Progressive Distillation for Fast Sampling of Diffusion Models*，2022（arXiv 2202.00512）。
- Esser 等，*Scaling Rectified Flow Transformers for High-Resolution Image Synthesis*，2024（arXiv 2403.03206）：Stable Diffusion 3，多抽中间、时间偏移。
- Geng 等，*Mean Flows for One-step Generative Modeling*，2025（arXiv 2505.13447）。
- Gao 等，*Diffusion Meets Flow Matching: Two Sides of the Same Coin*（diffusionflow.github.io）：两者的等价关系，以及「直线」这个说法在哪里会误导人。
- Wan 技术报告（arXiv 2503.20314）与 Wan 2.1 官方仓库；F5-TTS（arXiv 2410.06885）；π0（arXiv 2410.24164）；FLUX.2 [klein] 与 Z-Image 的官方模型卡。
