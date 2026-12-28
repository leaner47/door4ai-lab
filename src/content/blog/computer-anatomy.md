---
title: "电脑里到底有什么：CPU、GPU、内存、显存与 Docker"
description: "全课程第一讲，零基础可读。用一个 80 亿参数、16 GB 的模型从头算到尾：1 字节和 1 GB 有多大，CPU 和 GPU 怎么分工，为什么速度看带宽，显存装不下时为什么突然变慢，统一内存好在哪，Docker 和服务器各解决什么问题。"
pubDate: 2026-10-14
updatedDate: 2026-12-28
tags: ["入门", "硬件", "GPU", "显存", "Docker", "服务器"]
lab: /labs/computer-anatomy/
series: ai-mastery
order: 2
---

<!-- 本文由 labs-src/computer-anatomy/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

电脑干活只有两件事：**算**和**搬**。CPU 和 GPU 负责算；内存和显存把要算的数放在它们手边；中间的通道负责搬。跑大模型时，算得很快，搬得慢，所以一个模型能跑多快，主要看两件事：**它的数放在哪里，那里每秒能搬多少出来**。

Docker 和服务器回答的是另外两个问题：软件换一台电脑，怎么还能照样跑；一台电脑，怎么才能一直开着，给很多人用。

## 从一个问题开始

有一台台式机，里面是一块 RTX 4090 显卡（显存 24 GB）、一颗 8 核的 CPU（处理器）、64 GB 内存。在它上面跑 AI 模型，让模型写字。模型写字的单位叫 **token**，一个 token 大约是一个词，或者一两个汉字，后面有一讲专门讲它。

三种跑法，每秒最多能写多少个 token：

| 怎么跑 | 每秒最多 |
| --- | --- |
| 16 GB 的模型，放在显存里 | 63 个 token |
| 同一个 16 GB 的模型，放在内存里 | 5.6 个 token |
| 30 GB 的模型，先放满显存，剩下的放内存 | 11 个 token |

第一行和第二行，电脑没换，模型没换，只是换了个地方放，就慢了 11 倍。第三行，模型比显存只大了 6 GB，速度就不到第一行的五分之一。

为什么？这一讲把这几个数一步一步算出来。后面讲到 KV Cache、量化、推理服务时，用的都是同一套算法。

先认识一下这台电脑里的五个零件：

<figure class="fig">
<svg viewBox="0 0 480 338" role="img" aria-label="一台带独立显卡的台式机里的五个零件和它们之间的通道">
<rect x="8.0" y="10.0" width="208.0" height="318.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 4"/><rect x="264.0" y="10.0" width="208.0" height="204.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 4"/><text x="112.0" y="34.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">主板</text><text x="368.0" y="34.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">显卡</text><line x1="112.0" y1="104.0" x2="112.0" y2="150.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><line x1="368.0" y1="104.0" x2="368.0" y2="150.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="200.0" y1="76.0" x2="280.0" y2="76.0" style="stroke:var(--muted);stroke-width:3;fill:none"/><line x1="112.0" y1="206.0" x2="112.0" y2="264.0" style="stroke:var(--muted);stroke-width:3;fill:none"/><rect x="24.0" y="48.0" width="176.0" height="56.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:2"/><text x="112.0" y="72.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">CPU</text><text x="112.0" y="92.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">8 个大核心</text><rect x="280.0" y="48.0" width="176.0" height="56.0" rx="6" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:2"/><text x="368.0" y="72.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">GPU</text><text x="368.0" y="92.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">16,384 个小核心</text><rect x="24.0" y="150.0" width="176.0" height="56.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:2"/><text x="112.0" y="174.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">内存</text><text x="112.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">64 GB</text><rect x="280.0" y="150.0" width="176.0" height="56.0" rx="6" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:2"/><text x="368.0" y="174.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">显存</text><text x="368.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">24 GB</text><rect x="24.0" y="264.0" width="176.0" height="52.0" rx="6" style="fill:var(--muted);fill-opacity:0.12;stroke:var(--muted);stroke-width:2"/><text x="112.0" y="288.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">硬盘 SSD</text><text x="112.0" y="308.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2 TB</text><text x="240.0" y="66.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">PCIe</text>
</svg>
<figcaption>图 1　蓝色是 CPU 和它的内存，橙色是 GPU 和它的显存，灰色是硬盘。线是搬数据的通道，这张图先不管粗细。</figcaption>
</figure>

| 零件 | 做什么 | 好比厨房里的 |
| --- | --- | --- |
| CPU（中央处理器） | 算。核心少，每个都很能干 | 几位大厨 |
| GPU（图形处理器，显卡上的那颗芯片） | 算。核心多，每个只会简单动作 | 上万个帮厨 |
| 内存（RAM） | 放 CPU 正在用的数，断电就清空 | 大厨的操作台 |
| 显存（VRAM） | 放 GPU 正在用的数，断电就清空 | 帮厨们的操作台 |
| 硬盘（SSD） | 长期存东西，断电不丢，但搬得慢 | 仓库 |

CPU 和内存在主板上，GPU 和显存在显卡上，两边靠一条叫 **PCIe** 的通道连起来。

## 第一步：模型是一堆数

一个 AI 模型存在硬盘上，就是一个很大的文件，里面是一长串数，比如 0.5、−1、2、0.25……这些数叫**参数**。

模型用这些参数做的事，几乎全是同一个动作，叫**乘加**：拿一个输入的数，乘一个参数，加到累计的和上。

先看最小的例子。只有 4 个参数：0.5、−1、2、0.25；输入是 4 个数：2、1、3、4。累计从 0 开始：

| 第几次 | 输入 × 参数 | 加到累计上 |
| --- | --- | --- |
| 1 | $2 \times 0.5 = 1$ | $0 + 1 = 1$ |
| 2 | $1 \times (-1) = -1$ | $1 + (-1) = 0$ |
| 3 | $3 \times 2 = 6$ | $0 + 6 = 6$ |
| 4 | $4 \times 0.25 = 1$ | $6 + 1 = 7$ |

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="四个参数做四次乘加，累计从 1、0、6 到 7">
<text x="66.0" y="41.0" font-size="15" text-anchor="end" style="fill:var(--muted)">输入</text><text x="66.0" y="91.0" font-size="15" text-anchor="end" style="fill:var(--muted)">× 参数</text><text x="66.0" y="141.0" font-size="15" text-anchor="end" style="fill:var(--muted)">= 乘积</text><text x="66.0" y="207.0" font-size="15" text-anchor="end" style="fill:var(--muted)">累计</text><rect x="94.0" y="20.0" width="60.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.12;stroke:var(--line);stroke-width:1.5"/><text x="124.0" y="41.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="94.0" y="70.0" width="60.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:0.12;stroke:var(--fg);stroke-width:1.8"/><text x="124.0" y="91.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.5</text><text x="124.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><line x1="124.0" y1="150.0" x2="124.0" y2="175.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M124.0 182.0 L120.1 173.9 L127.9 173.9 z" style="fill:var(--muted)"/><text x="124.0" y="207.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><line x1="146.0" y1="201.0" x2="189.0" y2="201.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M196.0 201.0 L187.9 204.9 L187.9 197.1 z" style="fill:var(--muted)"/><rect x="190.0" y="20.0" width="60.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.12;stroke:var(--line);stroke-width:1.5"/><text x="220.0" y="41.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="190.0" y="70.0" width="60.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:0.12;stroke:var(--fg);stroke-width:1.8"/><text x="220.0" y="91.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">−1</text><text x="220.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">−1</text><line x1="220.0" y1="150.0" x2="220.0" y2="175.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M220.0 182.0 L216.1 173.9 L223.9 173.9 z" style="fill:var(--muted)"/><text x="220.0" y="207.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0</text><line x1="242.0" y1="201.0" x2="285.0" y2="201.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M292.0 201.0 L283.9 204.9 L283.9 197.1 z" style="fill:var(--muted)"/><rect x="286.0" y="20.0" width="60.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.12;stroke:var(--line);stroke-width:1.5"/><text x="316.0" y="41.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="286.0" y="70.0" width="60.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:0.12;stroke:var(--fg);stroke-width:1.8"/><text x="316.0" y="91.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><text x="316.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">6</text><line x1="316.0" y1="150.0" x2="316.0" y2="175.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M316.0 182.0 L312.1 173.9 L319.9 173.9 z" style="fill:var(--muted)"/><text x="316.0" y="207.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">6</text><line x1="338.0" y1="201.0" x2="381.0" y2="201.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M388.0 201.0 L379.9 204.9 L379.9 197.1 z" style="fill:var(--muted)"/><rect x="382.0" y="20.0" width="60.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.12;stroke:var(--line);stroke-width:1.5"/><text x="412.0" y="41.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="382.0" y="70.0" width="60.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:0.12;stroke:var(--fg);stroke-width:1.8"/><text x="412.0" y="91.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.25</text><text x="412.0" y="141.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><line x1="412.0" y1="150.0" x2="412.0" y2="175.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M412.0 182.0 L408.1 173.9 L415.9 173.9 z" style="fill:var(--muted)"/><text x="412.0" y="207.0" font-size="19" text-anchor="middle" font-weight="600" style="fill:var(--fg)">7</text>
</svg>
<figcaption>图 2　粗框里是模型的参数。从左往右，每次用掉一个参数：先乘，再加到累计上。4 个参数，4 次乘加。</figcaption>
</figure>

4 个参数，做了 4 次乘加，每个参数都被拿出来用了一次。

真实的模型做的也是这件事，只是参数多得多。这一讲用一个 **80 亿参数**的模型当例子（真实的 Qwen3-8B 有 8,190,735,360 个参数，这里取整）。它每写一个 token，就要把 80 亿个参数从头到尾用一遍，做大约 80 亿次乘加。写完一个 token，把它接到前面的文字后面，再从头来一遍，写下一个。

记住这句话，后面所有计算都从它出发：

> 每写一个 token，全部参数都要读一遍，每个参数做一次乘加。

（有一类叫「混合专家」的模型，每次只用其中一部分参数，后面有一讲专门讲它，这一讲先不管。）

## 第二步：16 GB 是多大

要算「搬」花多少时间，先得知道这些参数有多大一堆。从最小的单位往上数。

**位（bit）**：一个开关，只有 0 和 1 两种状态。

**字节（byte，写作 B）**：8 位连在一起。每一位有 2 种状态，8 位就有

$$
2^8 = 256
$$

种不同的组合，所以 1 字节能分清 256 个不同的数。

**一个参数用 2 字节存**，也就是 16 位，能分清 $2^{16} = 65{,}536$ 个不同的数，对模型来说够用了。

**更大的单位**每一级是上一级的 1000 倍：1 KB 是一千字节，1 MB 是一百万字节，1 GB 是十亿（$10^9$）字节，1 TB 是一万亿字节。

现在算这个模型。80 亿写成 $8 \times 10^9$：

$$
8 \times 10^9 \times 2\ \text{B} = 16 \times 10^9\ \text{B} = 16\ \text{GB}
$$

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="从 1 位到 1 字节，到一个参数，到整个模型">
<rect x="110" y="14" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="119.5" y="32.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><text x="98.0" y="32.0" font-size="15" text-anchor="end" style="fill:var(--fg)">1 位</text><text x="142.0" y="32.0" font-size="15" text-anchor="start" style="fill:var(--muted)">一个开关，0 或 1</text><rect x="110" y="62" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="119.5" y="80.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="132" y="62" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="141.5" y="80.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="154" y="62" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="163.5" y="80.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="176" y="62" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="185.5" y="80.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="198" y="62" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="207.5" y="80.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="220" y="62" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="229.5" y="80.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="242" y="62" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="251.5" y="80.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="264" y="62" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="273.5" y="80.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><text x="98.0" y="80.0" font-size="15" text-anchor="end" style="fill:var(--fg)">1 字节</text><text x="296.0" y="80.0" font-size="15" text-anchor="start" style="fill:var(--muted)">8 位</text><rect x="110" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="119.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="132" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="141.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="154" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="163.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="176" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="185.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="198" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="207.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="220" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="229.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="242" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="251.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="264" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="273.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="286" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="295.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="308" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="317.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="330" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="339.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="352" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="361.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="374" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="383.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="396" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="405.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="418" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.75;stroke:var(--fg);stroke-width:1"/><text x="427.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">1</text><rect x="440" y="110" width="19" height="26" rx="3" style="fill:var(--fg);fill-opacity:0.06;stroke:var(--fg);stroke-width:1"/><text x="449.5" y="128.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">0</text><text x="98.0" y="128.0" font-size="15" text-anchor="end" style="fill:var(--fg)">1 个参数</text><text x="110.0" y="156.0" font-size="15" text-anchor="start" style="fill:var(--muted)">16 位 = 2 字节</text><text x="98.0" y="197.0" font-size="15" text-anchor="end" style="fill:var(--fg)">1 个模型</text><rect x="110.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="121.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="132.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="143.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="154.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="165.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="176.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="187.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="198.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="209.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="220.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="231.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="242.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="253.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="264.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="275.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="286.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="297.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="308.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="319.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="330.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="341.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="352.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="363.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="374.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="385.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="396.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="407.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="418.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="429.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="440.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><rect x="451.0" y="178.0" width="9.0" height="28.0" rx="2" style="fill:var(--fg);fill-opacity:0.75"/><text x="110.0" y="228.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">80 亿个参数 × 2 字节 = 16 GB</text>
</svg>
<figcaption>图 3　从上往下，每一行是下一行的零件。最后一行放不下 80 亿个，只画了 32 小格示意。</figcaption>
</figure>

和真实的文件对一下：Qwen3-8B 的参数文件加起来是 16.38 GB，对得上。

（内存和显存的标称容量其实是按 1024 进位的，所以「24 GB」的显存实际能放大约 $25.8 \times 10^9$ 字节，多出 7%。这一讲统一按十亿字节算，不影响结论。）

<details class="pause"><summary>停一下：如果每个参数只用 4 位来存，这个模型多大？</summary>

8 位是 1 字节，4 位就是 0.5 字节。

$$
\begin{aligned}
8 \times 10^9 \times 0.5\ \text{B} &= 4 \times 10^9\ \text{B} \\
&= 4\ \text{GB}
\end{aligned}
$$

从 16 GB 缩到 4 GB，参数的个数没变，每个参数存得更粗了。这种做法叫**量化**，后面有一讲专门讲它怎么做、会损失什么。

</details>

## 第三步：谁来算，CPU 还是 GPU

### 芯片按「拍」干活

芯片里有一个节拍器，每响一下，每个核心往前做一步，这一下叫**一拍**（时钟周期）。每秒响多少下，单位是 Hz；1 GHz 就是每秒十亿拍。

CPU 和 GPU 走了两条相反的路：

- **CPU**：核心少，节拍快，每个核心都很能干。例子里用的 Ryzen 7 9700X 有 8 个核心，最高 5.5 GHz。
- **GPU**：核心多，节拍慢，每个核心只会简单动作。RTX 4090 有 16,384 个小核心，2.52 GHz。

哪条路更好，要看活是什么样的。先用小数字比一次。

### 互不相干的活：人多的赢

假设有 16 件活，互不相干，谁先做谁后做都行。CPU 那边是 **1 个快手**，1 拍做一件；GPU 那边是 **8 个慢手**，2 拍才做一件（这组数字是示意的）。

- 快手一件一件做：$16 \times 1 = 16$ 拍。
- 8 个慢手平分，每人 $16 \div 8 = 2$ 件，一起开工：$2 \times 2 = 4$ 拍。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="16 件互不相干的活，1 个快手要 16 拍，8 个慢手只要 4 拍">
<text x="92.0" y="32.0" font-size="15" text-anchor="end" style="fill:var(--accent)">1 个快手</text><rect x="104" y="20" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="115.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="126.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="137.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="148.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="159.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="170.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="181.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="192.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="203.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="214.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="225.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="236.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="247.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="258.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="269.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><line x1="280.0" y1="36.0" x2="280.0" y2="58.0" style="stroke:var(--accent);stroke-width:1.8;stroke-dasharray:4 3;fill:none"/><text x="288.0" y="51.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">16 拍做完</text><rect x="104" y="70" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="104" y="87" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="87" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="87" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="104" y="104" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="104" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="104" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="104" y="121" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="121" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="121" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="104" y="138" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="138" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="138" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="104" y="155" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="155" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="155" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="104" y="172" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="172" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="172" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="104" y="189" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="189" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="189" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><text x="92.0" y="140.0" font-size="15" text-anchor="end" style="fill:var(--warn)">8 个慢手</text><line x1="148.0" y1="66.0" x2="148.0" y2="204.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:4 3;fill:none"/><text x="156.0" y="81.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)"></text><rect x="152.0" y="128.0" width="76.0" height="26.0" rx="6" style="fill:var(--bg)"/><text x="158.0" y="146.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">4 拍做完</text><line x1="104.0" y1="212.0" x2="456.0" y2="212.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="104.0" y1="212.0" x2="104.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="104.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="148.0" y1="212.0" x2="148.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="148.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">4</text><line x1="192.0" y1="212.0" x2="192.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="192.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">8</text><line x1="280.0" y1="212.0" x2="280.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="280.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">16</text><line x1="368.0" y1="212.0" x2="368.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="368.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">24</text><line x1="456.0" y1="212.0" x2="456.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="456.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">32</text><text x="92.0" y="232.0" font-size="14" text-anchor="end" style="fill:var(--muted)">拍</text>
</svg>
<figcaption>图 4　16 件互不相干的活。每一格是一件活，格子越长做得越慢。橙色的 8 个人同时开工，4 拍就做完了。</figcaption>
</figure>

每个慢手都比快手慢，但 8 个人一起上，还是快了 4 倍。这种能拆开同时做的活，叫**并行**。

### 接力的活：人多没用

换一种活。你存 100 元，每年利息 5%，到年底钱变成原来的 1.05 倍，然后你再存进 10 元。一年一年往下推：

$$
\begin{aligned}
\text{第 1 年：}\ & 100 \times 1.05 + 10 = 115 \\
\text{第 2 年：}\ & 115 \times 1.05 + 10 = 130.75
\end{aligned}
$$

每一年都是一次乘加，和刚才的活一样简单。但算第 2 年要先知道第 1 年的结果 115，算第 3 年要先知道 130.75。后一步等前一步，没法让 8 个人同时各算一年。

推 16 年，还是 16 件活：

- 快手：$16 \times 1 = 16$ 拍，和刚才一样。
- 8 个慢手：只有 1 个人能动手，$16 \times 2 = 32$ 拍，另外 7 个人干等。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="16 件接力的活，1 个快手要 16 拍，8 个慢手要 32 拍">
<text x="92.0" y="32.0" font-size="15" text-anchor="end" style="fill:var(--accent)">1 个快手</text><rect x="104" y="20" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="115.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="126.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="137.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="148.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="159.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="170.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="181.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="192.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="203.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="214.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="225.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="236.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="247.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="258.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="269.8" y="20" width="9.4" height="13" rx="2.5" style="fill:var(--accent);fill-opacity:0.85"/><line x1="280.0" y1="36.0" x2="280.0" y2="58.0" style="stroke:var(--accent);stroke-width:1.8;stroke-dasharray:4 3;fill:none"/><text x="288.0" y="51.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">16 拍做完</text><rect x="104" y="70" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="126.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="148.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="170.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="192.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="214.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="236.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="258.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="280.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="302.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="324.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="346.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="368.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="390.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="412.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="434.8" y="70" width="20.4" height="13" rx="2.5" style="fill:var(--warn);fill-opacity:0.85"/><rect x="104" y="87" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104" y="104" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104" y="121" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104" y="138" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104" y="155" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104" y="172" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><rect x="104" y="189" width="352" height="13" rx="3" style="fill:var(--line);fill-opacity:.35"/><text x="92.0" y="140.0" font-size="15" text-anchor="end" style="fill:var(--warn)">8 个慢手</text><rect x="204.0" y="128.0" width="172.0" height="28.0" rx="6" style="fill:var(--bg)"/><text x="290.0" y="147.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">另外 7 个人没有活可干</text><rect x="374.0" y="87.0" width="84.0" height="24.0" rx="6" style="fill:var(--bg)"/><text x="456.0" y="105.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">32 拍做完</text><line x1="104.0" y1="212.0" x2="456.0" y2="212.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="104.0" y1="212.0" x2="104.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="104.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="148.0" y1="212.0" x2="148.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="148.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">4</text><line x1="192.0" y1="212.0" x2="192.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="192.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">8</text><line x1="280.0" y1="212.0" x2="280.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="280.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">16</text><line x1="368.0" y1="212.0" x2="368.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="368.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">24</text><line x1="456.0" y1="212.0" x2="456.0" y2="217.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="456.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">32</text><text x="92.0" y="232.0" font-size="14" text-anchor="end" style="fill:var(--muted)">拍</text>
</svg>
<figcaption>图 5　同样 16 件活，改成接力：每件都要等上一件的结果。橙色只有第一行在动，反而最慢。</figcaption>
</figure>

同一批人，活换了个样子，从快 4 倍变成慢 2 倍。

### 换成真实的芯片

现在把 80 亿次乘加交给真实的芯片，先算**互不相干**的情况。

CPU 的每个核心里有两套乘加电路，每套能把 16 个数排成一排一起算，所以一个核心一拍能做 $2 \times 16 = 32$ 次乘加。8 个核心一拍就是 $8 \times 32 = 256$ 次。每秒 55 亿拍，所以每秒能做：

$$
256 \times 5.5 \times 10^9 = 1.408 \times 10^{12}\ \text{次/s}
$$

总共要做 $8 \times 10^9$ 次，除以每秒能做的次数，就是要花的时间（1 s = 1000 ms）：

$$
\frac{8 \times 10^9}{ 1.408 \times 10^{12}}\ \text{s} = 5.68\ \text{ms}
$$

GPU 的每个小核心一拍做 1 次乘加，16,384 个一起就是一拍 16,384 次。同样两步：

$$
16384 \times 2.52 \times 10^9 = 41.3 \times 10^{12}\ \text{次/s}
$$

$$
\frac{8 \times 10^9}{ 41.3 \times 10^{12}}\ \text{s} = 0.194\ \text{ms}
$$

GPU 快了 $5.68 \div 0.194 \approx 29$ 倍。这个倍数也能直接看出来：每一拍，GPU 做的活是 CPU 的 $16384 \div 256 = 64$ 倍；但它的节拍只有 CPU 的 $2.52 \div 5.5 \approx 0.46$ 倍；两个一乘，约 29 倍。

（NVIDIA 官方写的算力是 82.6 TFLOPS，意思是每秒 82.6 万亿次运算。一次乘加里有一次乘、一次加，算 2 次运算，$41.3 \times 2 = 82.6$，正好对上。两边都按最高频率算，是上限。）

再算**接力**的情况：还是 80 亿次乘加，但每次都要等上一次的结果。两边都只剩 1 个核心在动，一次也只能算 1 个数。

这时还要多算一样东西。乘加电路像一条洗车通道：一辆车从开进去到开出来要 4 拍，但每一拍都能放一辆新车进去。互不相干的活一件挨一件往里送，平均每拍出来 1 件，刚才就是这样算的。接力的活不行，上一件没出来，下一件的输入还不知道，只能每 4 拍做 1 件（4 拍这个数，CPU 是第三方的实测值；这代 GPU 官方没公布，按前几代公布的算）：

$$
\begin{aligned}
\text{CPU：}\ & \frac{8 \times 10^9 \times 4}{5.5 \times 10^9}\ \text{s} = 5.82\ \text{s} \\[10pt]
\text{GPU：}\ & \frac{8 \times 10^9 \times 4}{2.52 \times 10^9}\ \text{s} = 12.7\ \text{s}
\end{aligned}
$$

现在是 CPU 快 2.2 倍，正好是两边节拍之比。

| 80 亿次乘加 | CPU（8 核） | GPU（16,384 核） | 谁快 |
| --- | --- | --- | --- |
| 互不相干 | 5.68 ms | 0.194 ms | GPU 快 29 倍 |
| 接力 | 5.82 s | 12.7 s | CPU 快 2.2 倍 |

看 GPU 那一列：从 0.194 ms 变成 12.7 s，慢了 65,536 倍。其中 16,384 倍是因为只有一个核心在干活，剩下 4 倍是因为每次要等 4 拍，$16384 \times 4 = 65536$。

CPU 也变慢了，但只慢 1,024 倍：一拍 256 次变成 1 次，再等 4 拍，$256 \times 4 = 1024$。它靠人多的地方少，活拆不开时丢掉的也少。

这就是两种芯片的分工。打开软件、点菜单、「如果密码对了就登录，否则报错」，这类活一步等一步，还到处要做判断，交给 CPU。画一帧游戏画面、跑一遍大模型，几十亿个小计算互不相干，交给 GPU。

<details class="pause"><summary>停一下：让模型写一篇 100 个 token 的文章，这件活是并行的，还是接力的？</summary>

两种都有。写**一个** token 的 80 亿次乘加，大多互不相干，是并行的，所以适合 GPU。但**一个 token 和下一个 token** 之间是接力：要先写出第 1 个，把它接到文字后面，才能开始算第 2 个。所以模型的字总是一个一个往外蹦，GPU 再大，也不能让 100 个 token 同时写出来。

（把一个模型内部看细一点，80 亿次乘加还分成几十层，层和层之间也是接力；每一层里面的几亿次是并行的。）

</details>

## 第四步：算得快没用，数要先搬过来

上一步假设参数已经在核心手边了。其实它们不在。

GPU 芯片里面有一小块存东西的地方，叫**缓存**，RTX 4090 是 72 MB。模型是 16 GB，也就是 16,000 MB，是缓存的 $16000 \div 72 \approx 222$ 倍，装不进去。所以 GPU 每写一个 token，都要从芯片外面的显存里，把 16 GB 参数重新读一遍：读进来一小批，算完，扔掉，再读下一批。

那读一遍要多久？这由**带宽**决定：每秒能搬多少数据，单位是 GB/s。RTX 4090 的显存带宽是 1008 GB/s，意思是每秒最多搬 1008 GB。

先算搬 1 GB：

$$
\frac{1\ \text{GB}}{1008\ \text{GB/s}} = 0.00099\ \text{s} = 0.99\ \text{ms}
$$

再算搬 16 GB：

$$
\frac{16\ \text{GB}}{1008\ \text{GB/s}} = 0.0159\ \text{s} = 15.9\ \text{ms}
$$

把「搬」和上一步的「算」放在一起：

<figure class="fig">
<svg viewBox="0 0 480 142" role="img" aria-label="搬参数要 15.9 ms，做乘加只要 0.194 ms">
<text x="8.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--fg)">从显存搬 16 GB 参数</text><rect x="8.0" y="34.0" width="330.0" height="26.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="348.0" y="53.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">15.9 ms</text><text x="8.0" y="94.0" font-size="15" text-anchor="start" style="fill:var(--fg)">做 80 亿次乘加</text><rect x="8.0" y="104.0" width="4.0" height="26.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><text x="22.0" y="123.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">0.194 ms</text>
</svg>
<figcaption>图 6　RTX 4090 写一个 token 的两笔时间，按同一把尺画。下面那根细条就是「算」，大约是「搬」的 82 分之一。</figcaption>
</figure>

搬要 15.9 ms，算只要 0.194 ms，差了 82 倍。两件事是同时进行的，边搬边算，所以总时间由慢的那个决定，也就是 15.9 ms。算的那一头，98.8% 的时间都在等数据。

1 s 有 1000 ms，每 15.9 ms 写一个 token：

$$
\frac{1000}{ 15.9 } \approx 63\ \text{个 token}
$$

这就是开头表里第一行的 63。写成一般的式子，模型大小记作 $S$，带宽记作 $B$，写一个 token 的时间是 $t$，每秒的 token 数是 $v$：

$$
\begin{aligned}
t &= \frac{S}{B} \\[10pt]
v &= \frac{1}{t} = \frac{B}{S}
\end{aligned}
$$

代进去检查：$1008 \div 16 = 63$，一样。

这是**上限**。真实速度会低一些，因为带宽跑不满，除了参数还有别的数据要读写。但它很有用：两个数一除，就知道一台电脑跑一个模型最快能有多快。

<details class="pause"><summary>停一下：换一块核心多一倍、显存带宽不变的 GPU，写 token 能快多少？</summary>

几乎不变。核心多一倍，算的时间从 0.194 ms 降到 0.097 ms；搬的时间还是 15.9 ms。总时间由慢的那个决定，还是 15.9 ms，每秒还是 63 个 token。

想让它变快，要么把带宽 $B$ 做大，要么把模型 $S$ 做小。

</details>

## 第五步：1008 GB/s 是怎么来的

带宽取决于两件事：有多少根数据线，每根线每秒传多少位。

$$
\text{带宽} = \frac{\text{根数} \times \text{每根每秒传的位数}}{8}
$$

除以 8，是因为 8 位等于 1 字节。

**RTX 4090 的显存。** GPU 四周焊着 12 颗显存颗粒，每颗用 32 根数据线连到 GPU，一共 $12 \times 32 = 384$ 根。每根每秒传 210 亿位，写作 21 Gbit/s：

$$
\frac{384 \times 21}{8} = 1008\ \text{GB/s}
$$

**台式机的内存。** 内存条插在主板的插槽上。常见的 DDR5-5600，每根线每秒传 56 亿位，也就是 5.6 Gbit/s。一条「通道」有 64 根数据线，台式机一般是两条通道，共 128 根：

$$
\frac{128 \times 5.6}{8} = 89.6\ \text{GB/s}
$$

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="显存有 384 根数据线、每根 21 Gbit/s，内存有 128 根、每根 5.6 Gbit/s">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">显存：384 根，每根 21 Gbit/s</text><rect x="8.0" y="32.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="43.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="54.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="65.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="76.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="87.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="98.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="109.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="120.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="131.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="142.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><rect x="8.0" y="153.0" width="330.0" height="8.0" rx="2" style="fill:var(--warn);fill-opacity:0.85"/><text x="350.0" y="92.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--warn)">1008</text><text x="350.0" y="112.0" font-size="15" text-anchor="start" style="fill:var(--warn)">GB/s</text><text x="8.0" y="194.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">内存：128 根，每根 5.6 Gbit/s</text><rect x="8.0" y="204.0" width="88.0" height="8.0" rx="2" style="fill:var(--accent);fill-opacity:0.85"/><rect x="8.0" y="215.0" width="88.0" height="8.0" rx="2" style="fill:var(--accent);fill-opacity:0.85"/><rect x="8.0" y="226.0" width="88.0" height="8.0" rx="2" style="fill:var(--accent);fill-opacity:0.85"/><rect x="8.0" y="237.0" width="88.0" height="8.0" rx="2" style="fill:var(--accent);fill-opacity:0.85"/><text x="108.0" y="230.0" font-size="18" text-anchor="start" font-weight="600" style="fill:var(--accent)">89.6 GB/s</text>
</svg>
<figcaption>图 7　每一条代表 32 根数据线，条越长，每根线每秒传得越多。整片颜色的面积就是带宽：橙色是蓝色的 11.25 倍。</figcaption>
</figure>

线的根数是 $384 \div 128 = 3$ 倍，每根的速度是 $21 \div 5.6 = 3.75$ 倍，两个一乘，显存的带宽是内存的 $3 \times 3.75 = 11.25$ 倍。

为什么内存不也这么做？显存颗粒紧贴着 GPU 焊死在板子上，线很短，才能又多又快。内存条要能插拔，离 CPU 更远，线就难做到那么多、那么快。换来的好处是便宜、容量大、以后还能加。

## 第六步：同一个模型，换到内存里

还是 16 GB 的模型，这次不用显卡，参数全放在内存里，由 CPU 来算。带宽换成 89.6：

$$
\begin{aligned}
t &= \frac{16}{89.6}\ \text{s} = 178.6\ \text{ms} \\[10pt]
v &= \frac{89.6}{16} = 5.6
\end{aligned}
$$

每秒最多 5.6 个 token，这是开头表里的第二行。比显存慢 11.25 倍，正好就是两个带宽之比。

这里有个容易误会的地方。很多人觉得「不用显卡就慢，是因为 CPU 算得慢」。第三步算过，CPU 做完 80 亿次乘加只要 5.68 ms，而从内存搬参数要 178.6 ms，CPU 也有大把时间在等。**慢的不是算，是搬。**

## 第七步：统一内存，把两个池子合成一个

现在有两个选择：显存快，但只有 24 GB；内存大，但慢。苹果的 M 系列芯片走了第三条路：CPU 和 GPU 做在同一颗芯片上，内存颗粒贴在芯片旁边，两边共用同一池内存。这叫**统一内存**。颗粒离芯片近、线短，道理和显存一样，所以它的带宽也比插拔的内存条高得多。

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="左边 CPU 和 GPU 各有自己的内存，右边 CPU 和 GPU 共用一池内存">
<text x="116.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">独立显卡：两个池子</text><text x="368.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">统一内存：一个池子</text><rect x="8.0" y="34.0" width="100.0" height="44.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:2"/><text x="58.0" y="61.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">CPU</text><rect x="124.0" y="34.0" width="100.0" height="44.0" rx="6" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:2"/><text x="174.0" y="61.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">GPU</text><line x1="108.0" y1="56.0" x2="124.0" y2="56.0" style="stroke:var(--muted);stroke-width:1.2503052503052503;fill:none"/><line x1="58.0" y1="78.0" x2="58.0" y2="112.0" style="stroke:var(--accent);stroke-width:3.555555555555555;fill:none"/><line x1="174.0" y1="78.0" x2="174.0" y2="112.0" style="stroke:var(--warn);stroke-width:40;fill:none"/><rect x="8.0" y="112.0" width="100.0" height="82.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:2"/><text x="58.0" y="148.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">内存</text><text x="58.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">64 GB</text><rect x="124.0" y="112.0" width="100.0" height="82.0" rx="6" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:2"/><text x="174.0" y="148.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">显存</text><text x="174.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">24 GB</text><rect x="264.0" y="34.0" width="208.0" height="44.0" rx="6" style="fill:var(--line);fill-opacity:0.25;stroke:var(--line);stroke-width:1.5"/><text x="316.0" y="61.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">CPU</text><text x="420.0" y="61.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">GPU</text><line x1="368.0" y1="78.0" x2="368.0" y2="112.0" style="stroke:var(--ok);stroke-width:21.666666666666664;fill:none"/><rect x="264.0" y="112.0" width="208.0" height="82.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:2"/><text x="368.0" y="148.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">统一内存</text><text x="368.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">128 GB</text>
</svg>
<figcaption>图 8　左边是独立显卡的电脑：GPU 要用的数得先放进它自己的 24 GB。右边是统一内存：CPU 和 GPU 在同一颗芯片上，共用 128 GB。竖线的粗细是带宽的真实比例。</figcaption>
</figure>

拿 M4 Max 来算，它最多配 128 GB 统一内存，带宽 546 GB/s。参数由芯片里的 GPU 来算；连第三步那颗 8 核 CPU 做完 80 亿次乘加都只要 5.68 ms，GPU 只会更快，所以还是只看搬：

$$
\begin{aligned}
t &= \frac{16}{546}\ \text{s} = 29.3\ \text{ms} \\[10pt]
v &= \frac{546}{16} \approx 34
\end{aligned}
$$

三个地方放在一起比：

<figure class="fig">
<svg viewBox="0 0 480 190" role="img" aria-label="把 16 GB 参数读一遍：显存 15.9 ms，统一内存 29.3 ms，内存 178.6 ms">
<text x="8.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--fg)">RTX 4090 显存</text><text x="472.0" y="24.0" font-size="15" text-anchor="end" style="fill:var(--warn)">每秒最多 63 个 token</text><rect x="8.0" y="32.0" width="29.3" height="24.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="47.3" y="50.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">15.9 ms</text><text x="8.0" y="86.0" font-size="15" text-anchor="start" style="fill:var(--fg)">M4 Max 统一内存</text><text x="472.0" y="86.0" font-size="15" text-anchor="end" style="fill:var(--ok)">每秒最多 34 个 token</text><rect x="8.0" y="94.0" width="54.2" height="24.0" rx="4" style="fill:var(--ok);fill-opacity:0.85"/><text x="72.2" y="112.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">29.3 ms</text><text x="8.0" y="148.0" font-size="15" text-anchor="start" style="fill:var(--fg)">双通道 DDR5 内存</text><text x="472.0" y="148.0" font-size="15" text-anchor="end" style="fill:var(--accent)">每秒最多 5.6 个 token</text><rect x="8.0" y="156.0" width="330.0" height="24.0" rx="4" style="fill:var(--accent);fill-opacity:0.85"/><text x="348.0" y="174.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">178.6 ms</text>
</svg>
<figcaption>图 9　把同一个 16 GB 的模型读一遍要多久。条越短越快。</figcaption>
</figure>

对 16 GB 的模型，统一内存比显存慢，比普通内存快得多。它真正的长处在容量：这 128 GB，GPU 可以直接用，没有 24 GB 那道坎（系统默认会留出一部分不给 GPU，可以手动调）。代价是内存焊死在芯片旁边，买的时候选多大就是多大。

不止苹果这样做。AMD 的 Ryzen AI Max+ 395 和 NVIDIA 的 DGX Spark 也是最多 128 GB 的统一内存，DGX Spark 的带宽是 273 GB/s。苹果后一代的 M5 Max 是 614 GB/s。

## 第八步：模型大到显存装不下

### 刚好装满：24 GB

保持每个参数 2 字节，把参数从 80 亿加到 120 亿，模型就是 $120 \text{ 亿} \times 2\ \text{B} = 24\ \text{GB}$，正好填满显存：

$$
\begin{aligned}
t &= \frac{24}{1008}\ \text{s} = 23.8\ \text{ms} \\[10pt]
v &= \frac{1008}{24} = 42
\end{aligned}
$$

模型大了 1.5 倍，时间也是 1.5 倍，很公平。（实际上系统画面和计算中间的数据也要占一点显存，真正能放的参数比 24 GB 少一些。）

### 多出 6 GB：30 GB

再加到 150 亿个参数，模型是 30 GB。显存只放得下 24 GB，多出来的 $30 - 24 = 6$ GB 只能留在内存里。

常见的做法是两边分工：显存里的那部分参数由 GPU 算，内存里的那部分由 CPU 算。模型是一层接一层往下算的，后算的那部分要等先算的那部分出结果。这是第三步说的接力，所以两段时间要**加起来**（两段之间只交接一小份中间结果，Qwen3-8B 是 4096 个数，约 8 KB，传它的时间可以不算）：

$$
\begin{aligned}
\text{显存部分：}\ & \frac{24}{1008}\ \text{s} = 23.8\ \text{ms} \\[10pt]
\text{内存部分：}\ & \frac{6}{89.6}\ \text{s} = 67.0\ \text{ms} \\[10pt]
\text{合计：}\ & 23.8 + 67.0 = 90.8\ \text{ms}
\end{aligned}
$$

$$
v = \frac{1000}{ 90.8 } \approx 11
$$

这就是开头表里的第三行。模型从 24 GB 到 30 GB，只大了四分之一，时间却从 23.8 ms 变成 90.8 ms，是原来的 3.8 倍。看看时间花在了哪里：

<figure class="fig">
<svg viewBox="0 0 480 156" role="img" aria-label="30 GB 的模型：内存里只有 6 GB 参数，却花掉大部分时间">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--fg)">参数放在哪（共 30 GB）</text><rect x="8.0" y="30.0" width="369.7" height="38.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><rect x="380.7" y="30.0" width="91.3" height="38.0" rx="4" style="fill:var(--accent);fill-opacity:0.85"/><text x="193.6" y="54.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">显存 24 GB</text><text x="425.6" y="54.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">内存 6 GB</text><text x="8.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--fg)">时间花在哪（共 90.8 ms）</text><rect x="8.0" y="108.0" width="120.2" height="38.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><rect x="131.2" y="108.0" width="340.8" height="38.0" rx="4" style="fill:var(--accent);fill-opacity:0.85"/><text x="68.9" y="132.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">23.8 ms</text><text x="300.9" y="132.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">67.0 ms</text>
</svg>
<figcaption>图 10　上面一条是参数，下面一条是时间，各占满一整条。蓝色只有 20% 的参数，却花了 74% 的时间。</figcaption>
</figure>

内存里只有 20% 的参数，却花掉 74% 的时间。打个比方：接力赛里只有一棒换成了走路的人，整队的成绩就由他决定。

### 为什么是「突然」变慢

写成一般的式子，放在显存里的部分记作 $S_1$，留在内存里的部分记作 $S_2$，两边的带宽记作 $B_1 = 1008$、$B_2 = 89.6$：

$$
t = \frac{S_1}{B_1} + \frac{S_2}{B_2}
$$

看模型每多 1 GB，时间多多少：

- 显存还没满时，多的 1 GB 进显存：$1 \div 1008\ \text{s} = 0.99$ ms。
- 显存满了以后，多的 1 GB 只能进内存：$1 \div 89.6\ \text{s} = 11.2$ ms。

过了 24 GB 这条线，每 1 GB 的代价一下子变成原来的 11.25 倍。画出来，就是一条在 24 GB 处猛地拐弯的折线：

<figure class="fig">
<svg viewBox="0 0 480 316" role="img" aria-label="每个 token 的时间随模型大小变化，独立显卡的折线在 24 GB 处突然变陡">
<line x1="58.0" y1="268.0" x2="462.0" y2="268.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="58.0" y1="268.0" x2="58.0" y2="24.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="58.0" y1="220.8" x2="454.0" y2="220.8" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 5;fill:none"/><text x="50.0" y="225.8" font-size="13" text-anchor="end" style="fill:var(--muted)">50</text><line x1="58.0" y1="173.6" x2="454.0" y2="173.6" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 5;fill:none"/><text x="50.0" y="178.6" font-size="13" text-anchor="end" style="fill:var(--muted)">100</text><line x1="58.0" y1="126.4" x2="454.0" y2="126.4" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 5;fill:none"/><text x="50.0" y="131.4" font-size="13" text-anchor="end" style="fill:var(--muted)">150</text><line x1="58.0" y1="79.2" x2="454.0" y2="79.2" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 5;fill:none"/><text x="50.0" y="84.2" font-size="13" text-anchor="end" style="fill:var(--muted)">200</text><line x1="58.0" y1="32.0" x2="454.0" y2="32.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 5;fill:none"/><text x="50.0" y="37.0" font-size="13" text-anchor="end" style="fill:var(--muted)">250</text><text x="58.0" y="288.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="130.0" y="288.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">8</text><text x="202.0" y="288.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">16</text><text x="274.0" y="288.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">24</text><text x="346.0" y="288.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">32</text><text x="418.0" y="288.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">40</text><text x="66.0" y="26.0" font-size="14" text-anchor="start" style="fill:var(--muted)">每个 token 的时间（ms）</text><text x="454.0" y="308.0" font-size="14" text-anchor="end" style="fill:var(--muted)">模型大小（GB）</text><line x1="274.0" y1="268.0" x2="274.0" y2="74.5" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><text x="266.0" y="109.4" font-size="14" text-anchor="end" style="fill:var(--muted)">显存满了</text><line x1="58.0" y1="268.0" x2="454.0" y2="191.9" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="58.0" y1="268.0" x2="274.0" y2="245.5" style="stroke:var(--warn);stroke-width:3.2;fill:none"/><line x1="274.0" y1="245.5" x2="454.0" y2="34.8" style="stroke:var(--accent);stroke-width:3.2;fill:none"/><circle cx="202.0" cy="253.0" r="4.5" style="fill:var(--warn)"/><circle cx="274.0" cy="245.5" r="4.5" style="fill:var(--warn)"/><circle cx="328.0" cy="182.3" r="4.5" style="fill:var(--accent)"/><text x="318.0" y="178.3" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">91</text><circle cx="418.0" cy="77.0" r="4.5" style="fill:var(--accent)"/><text x="408.0" y="73.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">202</text><text x="139.0" y="239.7" font-size="14" text-anchor="middle" style="fill:var(--warn)">独立显卡</text><text x="450.4" y="238.8" font-size="14" text-anchor="end" style="fill:var(--ok)">统一内存</text>
</svg>
<figcaption>图 11　横轴是模型大小，纵轴是写一个 token 的时间，越低越快。看 24 GB 那条虚线：过了它，独立显卡的线从橙色变成蓝色，突然变陡。绿线是统一内存，一直不拐弯。</figcaption>
</figure>

顺着图往右看到 40 GB（200 亿个参数）：显存部分还是 23.8 ms，内存部分是 $16 \div 89.6\ \text{s} = 178.6$ ms，合计 202.4 ms，每秒只剩 4.9 个 token。

绿线是统一内存。它没有拐弯，每多 1 GB 总是多 $1.83$ ms。同样 40 GB，它要 $40 \div 546\ \text{s} = 73.3$ ms，每秒 14 个 token，反而比独立显卡的电脑快。很多人买大内存的 Mac 在本地跑大模型，原因就在这里。

<details class="pause"><summary>停一下：图 11 里，绿线和蓝线在 26 GB 附近相交。怎么用算式验证？</summary>

算 26 GB 和 27 GB 两个点。

26 GB：独立显卡是 $23.8 + 2 \div 89.6\ \text{s} = 23.8 + 22.3 = 46.1$ ms；统一内存是 $26 \div 546\ \text{s} = 47.6$ ms。独立显卡略快。

27 GB：独立显卡是 $23.8 + 3 \div 89.6\ \text{s} = 23.8 + 33.5 = 57.3$ ms；统一内存是 $27 \div 546\ \text{s} = 49.5$ ms。统一内存更快了。

所以交点在 26 GB 和 27 GB 之间：模型比显存只大两三 GB，独立显卡的优势就没了。

</details>

<details class="pause"><summary>停一下：为什么不把内存里那 6 GB 临时搬进显存，让 GPU 来算？</summary>

因为要走 PCIe 那条通道，它更窄。PCIe 4.0 有 16 条线路，每条 16 Gbit/s，每传 130 位里有 128 位是真正的数据：

$$
\frac{16 \times 16 \times \frac{128}{130}}{8} = 31.5\ \text{GB/s}
$$

搬 6 GB 要 $6 \div 31.5\ \text{s} = 190.5$ ms，而 CPU 直接在内存里读只要 67.0 ms。搬过去再算，还不如就地算。

</details>

### 再大：连内存也装不下

硬盘也能读参数，只是更慢。一块很快的 SSD（三星 990 PRO），每秒最多读 7.45 GB。把四条通道画在图 1 那台电脑上：

<figure class="fig">
<svg viewBox="0 0 480 338" role="img" aria-label="四条通道的带宽，线的粗细按比例画">
<rect x="8.0" y="10.0" width="208.0" height="318.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 4"/><rect x="264.0" y="10.0" width="208.0" height="204.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 4"/><text x="112.0" y="34.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">主板</text><text x="368.0" y="34.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">显卡</text><line x1="112.0" y1="104.0" x2="112.0" y2="150.0" style="stroke:var(--accent);stroke-width:7.466666666666666;fill:none"/><line x1="368.0" y1="104.0" x2="368.0" y2="150.0" style="stroke:var(--warn);stroke-width:84.0;fill:none"/><line x1="200.0" y1="76.0" x2="280.0" y2="76.0" style="stroke:var(--muted);stroke-width:2.6256410256410256;fill:none"/><line x1="112.0" y1="206.0" x2="112.0" y2="264.0" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="24.0" y="48.0" width="176.0" height="56.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:2"/><text x="112.0" y="72.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">CPU</text><text x="112.0" y="92.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">8 个大核心</text><rect x="280.0" y="48.0" width="176.0" height="56.0" rx="6" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:2"/><text x="368.0" y="72.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">GPU</text><text x="368.0" y="92.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">16,384 个小核心</text><rect x="24.0" y="150.0" width="176.0" height="56.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:2"/><text x="112.0" y="174.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">内存</text><text x="112.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">64 GB</text><rect x="280.0" y="150.0" width="176.0" height="56.0" rx="6" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:2"/><text x="368.0" y="174.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">显存</text><text x="368.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">24 GB</text><rect x="24.0" y="264.0" width="176.0" height="52.0" rx="6" style="fill:var(--muted);fill-opacity:0.12;stroke:var(--muted);stroke-width:2"/><text x="112.0" y="288.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">硬盘 SSD</text><text x="112.0" y="308.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2 TB</text><text x="122.0" y="132.0" font-size="14" text-anchor="start" style="fill:var(--accent)">89.6 GB/s</text><text x="368.0" y="132.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1008 GB/s</text><text x="240.0" y="66.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">31.5</text><text x="240.0" y="96.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">GB/s</text><text x="122.0" y="240.0" font-size="14" text-anchor="start" style="fill:var(--muted)">7.45 GB/s</text>
</svg>
<figcaption>图 12　还是图 1 那台电脑，线的粗细按带宽的真实比例画。硬盘那条只有显存的 135 分之一，已经细得快看不见了。</figcaption>
</figure>

来一个 700 亿参数的模型，$700 \text{ 亿} \times 2\ \text{B} = 140$ GB。显存放 24 GB，内存放 64 GB，还剩 $140 - 24 - 64 = 52$ GB 只能每写一个 token 就从硬盘重新读一遍：

$$
\begin{aligned}
\text{显存：}& 24 \div 1008 = 0.024\ \text{s} \\
\text{内存：}& 64 \div 89.6 = 0.714\ \text{s} \\
\text{硬盘：}& 52 \div 7.45 = 6.980\ \text{s} \\
\text{合计：}& 7.718\ \text{s}
\end{aligned}
$$

写一个 token 要 7.7 s。一句 30 个 token 的话要 $30 \times 7.7 = 231$ s，将近 4 min，没法用了。

平时硬盘不参与计算，只在启动时出场：模型文件存在硬盘上，运行前先读进显存。16 GB 要 $16 \div 7.45 \approx 2.1$ s，所以第一次打开模型总要等一下。关机后显存和内存都清空，下次要重新读。

### 四条出路

从 $t = S_1/B_1 + S_2/B_2$ 能看出，要想快，就得让 $S$ 变小，或者让 $B$ 变大。具体有四个办法：

1. **把模型变小。** 700 亿参数每个改用 4 位存，$700 \text{ 亿} \times 0.5\ \text{B} = 35$ GB，显存放 24 GB、内存放 11 GB：$23.8 + 122.8 = 146.6$ ms，每秒 6.8 个 token，从没法用变成勉强能用。
2. **换更大更快的显存。** 后一代的 RTX 5090 有 32 GB、1792 GB/s。
3. **用统一内存。** 带宽没有显存高，但没有 24 GB 那道坎，128 GB 才满。刚才那个 30 GB 的模型，在 M4 Max 上是 $30 \div 546\ \text{s} = 54.9$ ms，每秒 18 个 token，比 4090 那台的 11 个快。
4. **用很多块 GPU 一起放。** 这是服务器的做法，第十步讲。

<details class="pause"><summary>停一下：30 GB 的模型放到 RTX 5090 上，每秒最多多少个 token？比 4090 那台电脑快多少？</summary>

30 GB 小于 32 GB，全放得进显存，内存部分是 0：

$$
\begin{aligned}
t &= \frac{30}{1792}\ \text{s} = 16.7\ \text{ms} \\[10pt]
v &= \frac{1792}{30} \approx 60
\end{aligned}
$$

4090 那台是每秒 11 个，快了 5 倍多。带宽只从 1008 变成 1792，不到 2 倍；多出来的提升，全靠「终于装得下了」。

</details>

## 第九步：换一台电脑还能跑吗：Docker

硬件讲完了，现在看软件。假设你写了一个小程序 `chat.py`，负责启动模型。它先读一份配置：

```python
import tomllib
cfg = tomllib.loads("port = 8000")
print("读到配置：", cfg)
```

在你的电脑上运行 `python chat.py`，一切正常：

```
读到配置： {'port': 8000}
```

把同一个文件拷到服务器（机房里一直开着的电脑，下一步细讲）上，运行同一条命令，却报错了：

```
Traceback (most recent call last):
  File "/srv/chat.py", line 1, in <module>
    import tomllib
ModuleNotFoundError: No module named 'tomllib'
```

<figure class="fig">
<svg viewBox="0 0 480 196" role="img" aria-label="同一份 chat.py，在 Python 3.13 上正常，在 Python 3.9 上报错">
<rect x="8.0" y="10.0" width="220.0" height="176.0" rx="10" style="fill:var(--line);fill-opacity:0.15;stroke:var(--line);stroke-width:1.5"/><text x="118.0" y="34.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">你的电脑</text><rect x="24.0" y="46.0" width="188.0" height="34.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><text x="118.0" y="68.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">chat.py</text><line x1="118.0" y1="80.0" x2="118.0" y2="94.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><rect x="24.0" y="94.0" width="188.0" height="34.0" rx="6" style="fill:var(--fg);fill-opacity:0.12;stroke:var(--fg);stroke-width:1.8"/><text x="118.0" y="116.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">Python 3.13</text><text x="118.0" y="164.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">读到配置，正常启动</text><rect x="252.0" y="10.0" width="220.0" height="176.0" rx="10" style="fill:var(--line);fill-opacity:0.15;stroke:var(--line);stroke-width:1.5"/><text x="362.0" y="34.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">服务器</text><rect x="268.0" y="46.0" width="188.0" height="34.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><text x="362.0" y="68.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">chat.py</text><line x1="362.0" y1="80.0" x2="362.0" y2="94.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><rect x="268.0" y="94.0" width="188.0" height="34.0" rx="6" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:1.8"/><text x="362.0" y="116.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">Python 3.9</text><text x="362.0" y="164.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">报错：没有 tomllib</text>
</svg>
<figcaption>图 13　上面的 chat.py 完全一样，下面垫着的东西不一样，结果就不一样。</figcaption>
</figure>

程序一个字没改，问题出在它下面垫着的东西：`tomllib` 是 Python 3.11 才加进来的，你的电脑装的是 3.13，服务器装的是 3.9，里面没有它。一个程序要跑起来，除了它自己，还要有合适版本的 Python、用到的各种库（别人写好、拿来就用的代码）、配置文件……少一样、错一个版本，就是那句「在我电脑上明明能跑」。

**Docker** 的办法是：别只搬程序，把程序和它需要的全部文件装进一个箱子，搬整个箱子。做法是写清单、打包、运行。

**写清单。** 新建一个叫 `Dockerfile` 的文件，写明箱子里要放什么：

```dockerfile
FROM python:3.13-slim
COPY chat.py /chat.py
CMD ["python", "/chat.py"]
```

三行的意思是：从一个装好 Python 3.13 的现成箱子开始；把 `chat.py` 放进去；启动时运行这条命令。

**打包。** 按清单做出箱子，起个名字，再传到网上（`your-name` 换成你在镜像网站上的用户名，第一次传之前要先登录）：

```
docker build -t your-name/chat .
docker push your-name/chat
```

第一行最后那个点，意思是「要用的文件就在当前文件夹里」。做出来的东西叫**镜像**（image）：一个只读的文件包，里面有精简的系统文件、Python 3.13 和你的程序。存放镜像的网站叫**镜像仓库**，最常用的是 Docker Hub。`python:3.13-slim` 这个现成的镜像，下载大约 43 MB。

**运行。** 到服务器上，只要一条命令：

```
docker run your-name/chat
```

服务器上没有这个镜像，Docker 会先去仓库拉下来，再启动。这次输出是：

```
读到配置： {'port': 8000}
```

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="从 Dockerfile 到镜像，推到仓库，服务器拉下来，运行成容器">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">你的电脑</text><rect x="8.0" y="34.0" width="120.0" height="58.0" rx="6" style="fill:var(--muted);fill-opacity:0.12;stroke:var(--muted);stroke-width:2"/><text x="68.0" y="59.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">清单</text><text x="68.0" y="80.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">Dockerfile</text><line x1="130.0" y1="63.0" x2="171.0" y2="63.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M178.0 63.0 L169.9 66.9 L169.9 59.1 z" style="fill:var(--fg)"/><text x="154.0" y="52.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">build</text><rect x="180.0" y="34.0" width="120.0" height="58.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:2"/><text x="240.0" y="59.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">镜像</text><text x="240.0" y="80.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">只读的箱子</text><line x1="302.0" y1="63.0" x2="343.0" y2="63.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M350.0 63.0 L341.9 66.9 L341.9 59.1 z" style="fill:var(--fg)"/><text x="325.0" y="52.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">push</text><rect x="352.0" y="34.0" width="120.0" height="58.0" rx="6" style="fill:var(--muted);fill-opacity:0.12;stroke:var(--muted);stroke-width:2"/><text x="412.0" y="59.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">仓库</text><text x="412.0" y="80.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">存镜像的网站</text><line x1="412.0" y1="94.0" x2="412.0" y2="143.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M412.0 150.0 L408.1 141.9 L415.9 141.9 z" style="fill:var(--fg)"/><text x="402.0" y="128.0" font-size="14" text-anchor="end" style="fill:var(--fg)">pull</text><text x="8.0" y="144.0" font-size="15" text-anchor="start" style="fill:var(--muted)">服务器</text><rect x="352.0" y="152.0" width="120.0" height="58.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:2"/><text x="412.0" y="177.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">镜像</text><text x="412.0" y="198.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">一模一样</text><line x1="350.0" y1="181.0" x2="309.0" y2="181.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M302.0 181.0 L310.1 177.1 L310.1 184.9 z" style="fill:var(--fg)"/><text x="326.0" y="170.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">run</text><rect x="180.0" y="152.0" width="120.0" height="58.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:2"/><text x="240.0" y="177.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">容器</text><text x="240.0" y="198.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">正在运行</text><rect x="8.0" y="152.0" width="120.0" height="58.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:2"/><text x="68.0" y="177.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">容器</text><text x="68.0" y="198.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">再开一个</text><line x1="130.0" y1="181.0" x2="178.0" y2="181.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/>
</svg>
<figcaption>图 14　先看上排从左到右，再沿右边往下，最后看下排从右到左。绿色的箱子从头到尾没有变过。</figcaption>
</figure>

正在运行的镜像叫**容器**（container）。服务器自己的 Python 还是 3.9，没有动过；容器里的程序看到的是箱子里的 3.13。同一个镜像可以启动很多个容器，彼此看不见对方的文件。

### 容器里没有什么：内核

箱子里装了系统文件，但有一样东西没装：**内核**。内核是操作系统（Windows、macOS、Linux 这些）里直接管硬件的那一部分，负责分内存、安排哪个程序用 CPU、读写硬盘。同一台机器上的所有容器，共用这台机器的一个内核。

另一种隔离软件的办法是**虚拟机**：在一台电脑里模拟出另一台完整的电脑，每台虚拟机都要装一整套操作系统，包括自己的内核。

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="虚拟机每台带一整套系统和内核，容器共用一个内核">
<text x="116.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3 台虚拟机</text><text x="364.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3 个容器</text><rect x="8.0" y="32.0" width="68.0" height="40.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><text x="42.0" y="57.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">应用 A</text><rect x="8.0" y="76.0" width="68.0" height="76.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.8"/><text x="42.0" y="108.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">整套系统</text><text x="42.0" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">+ 内核</text><rect x="256.0" y="116.0" width="68.0" height="40.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><text x="290.0" y="141.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">应用 A</text><rect x="82.0" y="32.0" width="68.0" height="40.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><text x="116.0" y="57.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">应用 B</text><rect x="82.0" y="76.0" width="68.0" height="76.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.8"/><text x="116.0" y="108.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">整套系统</text><text x="116.0" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">+ 内核</text><rect x="330.0" y="116.0" width="68.0" height="40.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><text x="364.0" y="141.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">应用 B</text><rect x="156.0" y="32.0" width="68.0" height="40.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><text x="190.0" y="57.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">应用 C</text><rect x="156.0" y="76.0" width="68.0" height="76.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.8"/><text x="190.0" y="108.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">整套系统</text><text x="190.0" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">+ 内核</text><rect x="404.0" y="116.0" width="68.0" height="40.0" rx="6" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><text x="438.0" y="141.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">应用 C</text><rect x="8.0" y="156.0" width="216.0" height="34.0" rx="6" style="fill:var(--line);fill-opacity:0.3;stroke:var(--line);stroke-width:1.5"/><text x="116.0" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">虚拟机管理程序</text><rect x="256.0" y="160.0" width="216.0" height="30.0" rx="6" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.8"/><text x="364.0" y="180.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">一个共用的内核</text><rect x="8.0" y="194.0" width="216.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.3;stroke:var(--line);stroke-width:1.5"/><text x="116.0" y="215.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">硬件</text><rect x="256.0" y="194.0" width="216.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.3;stroke:var(--line);stroke-width:1.5"/><text x="364.0" y="215.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">硬件</text>
</svg>
<figcaption>图 15　绿色是应用和它自己的文件。左边每台虚拟机都背着一整套蓝色的系统和内核；右边三个容器踩在同一个蓝色内核上。</figcaption>
</figure>

差别可以算出来。假设要在那台 64 GB 内存的电脑上跑 10 个小服务，每个服务自己用 0.2 GB 内存，每台虚拟机里的操作系统要占 2 GB（两个数都是示意；Ubuntu Server 官方建议至少给 3 GB，最低 1.5 GB）：

$$
\begin{aligned}
\text{容器：}\ & 10 \times 0.2 = 2\ \text{GB} \\
\text{虚拟机：}\ & 10 \times (0.2 + 2) = 22\ \text{GB}
\end{aligned}
$$

多出来的 20 GB，是 10 份操作系统。启动时间也差在这里：容器不用启动系统，大约 1 s 就起来；虚拟机要先把整套系统开起来。

容器也有代价：大家共用一个内核，隔离没有虚拟机彻底。所以实际中常常两个一起用：云服务商先用虚拟机把不同客户隔开，客户再在自己的虚拟机里跑很多容器。

<details class="pause"><summary>停一下：64 GB 内存，按上面的数，最多能开多少台虚拟机？多少个容器？</summary>

虚拟机每台 $0.2 + 2 = 2.2$ GB，$64 \div 2.2 = 29.09$，最多 29 台。容器每个 0.2 GB，$64 \div 0.2 = 320$，最多 320 个（这台机器自己的系统也要占一点，实际都会少一些）。

</details>

还有两点常被问到。第一，服务器上最常用的操作系统是 Linux，大多数镜像也要用 Linux 内核，而 Windows 和 Mac 的内核不是 Linux，所以 Docker Desktop 会在后台悄悄开一台小的 Linux 虚拟机，容器都跑在它里面。第二，Docker 不会让模型变快：容器里的程序用的还是同一块显存、同样的 1008 GB/s，前面的算式一个数都不用改。

## 第十步：服务器和你的电脑差在哪

服务器也是电脑，里面还是那五个零件。它不同，是因为要做的事不同：**一直开着，替很多人干活。** 差别有三处。

### 一直开着

一年有 $365 \times 24 = 8760$ h。如果承诺「99.9% 的时间可用」，一年最多能停：

$$
8760 \times 0.1\% = 8.76\ \text{h}
$$

承诺 99.99%（AWS 对分散在多个机房的云服务器，承诺的就是这个数，按月统计），只剩：

$$
8760 \times 0.01\% = 0.876\ \text{h} = 52.6\ \text{min}
$$

一年不到一个小时，坏了再送修肯定来不及。所以服务器的办法是**坏一个零件，机器照样转**：装两个电源，坏一个，另一个顶上；硬盘存双份；坏掉的零件不关机就能拔下来换。假设一个电源一年里坏掉的可能是 1%（示意），两个互不影响，那么两个都坏的可能只有 $1\% \times 1\% = 0.01\%$。服务器还带一颗独立的管理芯片，系统死机了也能从远处重启它。

### 装得下更大的模型

拿 NVIDIA 的 DGX H100 来看：2 颗 56 核的 CPU、2 TB 内存、8 块 H100 GPU。每块 H100 有 80 GB 显存，带宽 3.35 TB/s，也就是 3350 GB/s。

还记得那个 140 GB、在你的电脑上要 7.7 s 写一个 token 的模型吗？平分到 8 块 GPU，每块放 $140 \div 8 = 17.5$ GB，全在显存里。

这次时间不用加起来，因为切法变了。第八步是按层分的：GPU 算完前面几层，CPU 才能接着算后面几层，是接力。这里把**每一层**都切成 8 份，8 块 GPU 各算同一层的八分之一。一层里面的乘加互不相干，8 块可以同时开工，所以只看一块 GPU 读完自己那 17.5 GB 要多久：

$$
\begin{aligned}
t &= \frac{17.5}{3350}\ \text{s} = 5.2\ \text{ms} \\[10pt]
v &= \frac{3350}{17.5} \approx 191
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 182" role="img" aria-label="140 GB 的模型：个人电脑要放到显存、内存、硬盘三处，服务器平分到 8 块 GPU 的显存">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">你的电脑：一个 token 要 7.7 s</text><rect x="8.0" y="32.0" width="76.5" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="46.8" y="51.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">显存</text><text x="46.8" y="69.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">24 GB</text><rect x="87.5" y="32.0" width="209.1" height="44.0" rx="4" style="fill:var(--accent);fill-opacity:0.85"/><text x="192.6" y="51.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">内存</text><text x="192.6" y="69.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">64 GB</text><rect x="299.7" y="32.0" width="169.3" height="44.0" rx="4" style="fill:var(--muted);fill-opacity:0.85"/><text x="384.8" y="51.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">硬盘</text><text x="384.8" y="69.0" font-size="14" text-anchor="middle" style="fill:var(--bg)">52 GB</text><text x="8.0" y="114.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">8 块 H100 的服务器：一个 token 最快 5.2 ms</text><rect x="8.0" y="126.0" width="55.0" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="35.5" y="145.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--bg)">GPU 1</text><text x="35.5" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--bg)">17.5 GB</text><rect x="66.0" y="126.0" width="55.0" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="93.5" y="145.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--bg)">GPU 2</text><text x="93.5" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--bg)">17.5 GB</text><rect x="124.0" y="126.0" width="55.0" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="151.5" y="145.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--bg)">GPU 3</text><text x="151.5" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--bg)">17.5 GB</text><rect x="182.0" y="126.0" width="55.0" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="209.5" y="145.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--bg)">GPU 4</text><text x="209.5" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--bg)">17.5 GB</text><rect x="240.0" y="126.0" width="55.0" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="267.5" y="145.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--bg)">GPU 5</text><text x="267.5" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--bg)">17.5 GB</text><rect x="298.0" y="126.0" width="55.0" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="325.5" y="145.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--bg)">GPU 6</text><text x="325.5" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--bg)">17.5 GB</text><rect x="356.0" y="126.0" width="55.0" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="383.5" y="145.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--bg)">GPU 7</text><text x="383.5" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--bg)">17.5 GB</text><rect x="414.0" y="126.0" width="55.0" height="44.0" rx="4" style="fill:var(--warn);fill-opacity:0.85"/><text x="441.5" y="145.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--bg)">GPU 8</text><text x="441.5" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--bg)">17.5 GB</text>
</svg>
<figcaption>图 16　同一个 140 GB 的模型。上面大部分落在内存和硬盘里；下面把每一层都切成 8 份，每份都在显存里，8 块一起读。</figcaption>
</figure>

从 7.7 s 到 5.2 ms，差了大约 1,500 倍。（这是推算的上限：每算完一层，8 块 GPU 都要互相传一次结果，实际会慢不少。）

代价也看得见：这台机器高 356 mm，满载时最多耗电 10.2 kW。它插在机柜（机房里放服务器的铁架子）里，机柜的高度用 U 来量，1 U 是 44.45 mm，$356 \div 44.45 \approx 8$，所以叫「8U 服务器」。

### 同时给很多人用

第四步里有个数字现在用得上：RTX 4090 写一个 token，搬参数要 15.9 ms，算只要 0.194 ms，98.8% 的时间在等。

既然参数已经搬进来了，就让它多算几份。第 1 个人的 token 算 0.194 ms，第 2 个人用**同一批刚搬进来的参数**再算 0.194 ms……不用重新搬。算到 $15.9 \div 0.194 \approx 82$ 个人，算的时间才追上搬的时间。也就是说，理论上可以同时给几十个人写字，每个人的速度几乎不受影响（推算的上限，没算每个人自己的对话要占的显存）。

一个人在家用，这 98.8% 的算力就空着；放在机房里给很多人一起用，成本就摊薄了。推理服务那一讲会专门讲怎么把很多人的请求凑成一批。

### 放在一起

| | 个人电脑 | 服务器 |
| --- | --- | --- |
| 给谁用 | 一个人坐在前面用 | 很多人通过网络同时用 |
| 开机时间 | 用完就关 | 一直开着 |
| 坏了一个零件 | 停机，送修 | 备份顶上，开着机换 |
| 规模（例子里的两台） | 1 颗 8 核 CPU、64 GB 内存、1 块 GPU | 2 颗 56 核 CPU、2 TB 内存、8 块 GPU |
| 怎么操作 | 看屏幕、点鼠标 | 没有屏幕，从远处登录 |
| 系统 | Windows、macOS | 大多是 Linux，软件常装在容器里 |

**云服务器**也是机房里这样的物理机器，只是用虚拟机把一台切成很多份，租给不同的人，按用了多久付钱。

## 合起来看

整讲其实只用了一个算式，$t = S \div B$，和一条规则：放在几个地方，就把几段时间加起来。

| 模型 | 大小 | RTX 4090 + 64 GB 内存 | M4 Max 128 GB |
| --- | --- | --- | --- |
| 80 亿参数 | 16 GB | 15.9 ms，每秒 63 个 | 29.3 ms，每秒 34 个 |
| 120 亿参数 | 24 GB | 23.8 ms，每秒 42 个 | 44.0 ms，每秒 23 个 |
| 150 亿参数 | 30 GB | 90.8 ms，每秒 11 个 | 54.9 ms，每秒 18 个 |
| 200 亿参数 | 40 GB | 202.4 ms，每秒 4.9 个 | 73.3 ms，每秒 14 个 |

以后看到一台电脑和一个模型，先问三个问题：模型多少 GB？放得进显存吗？放它的地方带宽是多少？用大小除以带宽，就知道写一个 token 最少要多久。

## 实验里讲了什么

0. **零件和单位。** 把五个零件对应到厨房里的角色，并说清楚字节、GB、GB/s。
1. **CPU 与 GPU。** 同样 80 亿次乘加，切换「互不相干」和「接力」，看哪些核心亮着、两边各要多久。
2. **内存与显存。** 拖动模型大小，看颗粒一颗颗被占满，折线在 24 GB 处拐弯，算式跟着变。
3. **统一内存。** 和上一个实验共用滑块，看两台电脑什么时候换名次。
4. **Docker。** 用吊车把一个个集装箱装上船，对比容器和虚拟机各占多少内存。
5. **服务器与个人电脑。** 切换两边，看同一个 140 GB 的模型在两台机器上各要多久。
6. **换成你自己的电脑。** 填参数个数、每个参数几位、显存大小和带宽，算出最快速度。

## 和前后两讲的关系

这是全课程的第一讲。下一讲接着看零件上面跑的东西：一个程序怎么被抄进内存，怎么被 CPU 一条条照做，关掉以后什么会丢。再下一讲才问：服务器在很远的机房里，你的电脑是怎么找到它、连上它的？那就是互联网。

再往后，这一讲的算式会反复出现：量化是把 $S$ 做小；KV Cache 是显存里除了参数之外的另一大块；推理服务是让很多人分摊同一次「搬」。

## 延伸阅读

- NVIDIA, *Ada GPU Architecture* 白皮书（RTX 4090 的核心数、频率、显存带宽）
- NVIDIA, *DGX H100/H200 User Guide*
- Apple, *Apple introduces M4 Pro and M4 Max* (2024)
- Docker Docs, *What is a container?*
