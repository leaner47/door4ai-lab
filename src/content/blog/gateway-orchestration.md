---
title: "多模型网关与多 Agent 编排：一个模型不够用的时候"
description: "每天 10,000 个请求，全用大模型要 140 美元，全用小模型每五个就错一个。前半讲在应用和模型之间加一层网关，用同一组数算清楚：让小模型先试能省多少，把握报不准会怎样，重试和备用能救回几个，缓存省的是哪一笔。后半讲把「比较三座城市的周末天气」交给一个 Agent 和几个 Agent 各做一遍，比时间、比 token、比谁的窗口先满，再看什么时候不该拆。六个实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Agent", "LLM Gateway", "路由", "降级", "多 Agent", "Orchestrator-Workers"]
lab: /labs/gateway-orchestration/
series: ai-mastery
order: 135
---

<!-- 本文由 labs-src/gateway-orchestration/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

前面几讲里，多半是一个应用只连一个模型，一个任务只交给一个 Agent。用的人多了、任务大了，会碰到两件事：

- **一个模型不够用。** 全用大模型太贵，全用小模型常答错，而且哪一家都有不回话的时候。办法是在应用和模型之间加一层**网关**，由它决定每个请求发给谁、失败了怎么办。
- **一个 Agent 不够用。** 要读的东西一个窗口装不下，或者一件一件做太慢。办法是让一个**主 Agent** 把任务拆开，派给几个**子 Agent**，每个只把结论交回来。

两样都是拿复杂去换钱、换可靠、换速度，所以每一步都要先算账。前半讲算网关，后半讲算编排。图里的颜色整讲不变：蓝色是大模型和主 Agent，绿色是小模型和子 Agent，橙色是答错、失败和白等。

## 应用只认一个入口

不加网关时，代码里每个调模型的地方都写着某一家的地址、某一家的报文格式、某一把密钥。想换一个模型，就得改遍所有地方；某一家限流了，请求只能失败；月底也说不清钱花在了哪个功能上。

加了网关，应用只往一个地址发请求，正文长这样：

```json
{
  "model": "assistant",
  "messages": [
    {
      "role": "user",
      "content": "上海现在天气怎么样？"
    }
  ]
}
```

看 `model` 那一栏。`assistant` 不是任何一个真的模型，是应用自己起的代号。它背后到底是谁，写在网关的配置里，要换就改那一处。

<figure class="fig">
<svg viewBox="0 0 480 228" role="img" aria-label="应用只连网关，网关再连小档、中档、大档和备用模型">
<rect x="8.0" y="96.0" width="74.0" height="44.0" rx="6" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="45.0" y="124.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">应用</text><rect x="152.0" y="22.0" width="124.0" height="192.0" rx="8" style="stroke:var(--fg);stroke-width:2.4;fill:none"/><text x="214.0" y="46.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">网关</text><text x="166.0" y="80.0" font-size="15" text-anchor="start" style="fill:var(--fg)">① 存过没有</text><text x="166.0" y="118.0" font-size="15" text-anchor="start" style="fill:var(--fg)">② 发给谁</text><text x="166.0" y="156.0" font-size="15" text-anchor="start" style="fill:var(--fg)">③ 失败怎么办</text><text x="166.0" y="194.0" font-size="15" text-anchor="start" style="fill:var(--fg)">④ 记一笔账</text><line x1="82.0" y1="110.0" x2="142.0" y2="110.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M150.0 110.0 L140.9 114.1 L140.9 105.9 z" style="fill:var(--fg)"/><line x1="152.0" y1="128.0" x2="92.0" y2="128.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M84.0 128.0 L93.1 123.9 L93.1 132.1 z" style="fill:var(--muted)"/><text x="117.0" y="100.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">请求</text><text x="117.0" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">回答</text><rect x="366.0" y="18.0" width="106.0" height="40.0" rx="6" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="419.0" y="44.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">小档模型</text><line x1="278.0" y1="118.0" x2="357.2" y2="43.5" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><path d="M363.0 38.0 L359.1 47.2 L353.6 41.3 z" style="fill:var(--ok)"/><rect x="366.0" y="70.0" width="106.0" height="40.0" rx="6" style="stroke:var(--muted);stroke-width:2;fill:none"/><text x="419.0" y="96.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">中档模型</text><line x1="278.0" y1="118.0" x2="355.4" y2="92.5" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M363.0 90.0 L355.6 96.7 L353.1 89.0 z" style="fill:var(--muted)"/><rect x="366.0" y="122.0" width="106.0" height="40.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="419.0" y="148.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">大档模型</text><line x1="278.0" y1="118.0" x2="355.3" y2="139.8" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M363.0 142.0 L353.1 143.4 L355.3 135.6 z" style="fill:var(--accent)"/><rect x="366.0" y="174.0" width="106.0" height="40.0" rx="6" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:5 4;fill:none"/><text x="419.0" y="200.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">备用模型</text><line x1="278.0" y1="118.0" x2="357.0" y2="188.7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><path d="M363.0 194.0 L353.5 191.0 L358.9 184.9 z" style="fill:var(--fg)"/>
</svg>
<figcaption>图 1　应用只认网关一个入口。网关收到请求，从上到下做四件事。</figcaption>
</figure>

工具调用那一讲看过，Anthropic 和 OpenAI 的报文字段名不一样。这种差别也由网关来抹平：应用永远写同一种格式，网关翻译成各家的。

先讲最值钱的 ②「发给谁」，再讲 ③ 和 ①，最后把四件事合成一段代码。例子是一个出差助手，每天收到 **10,000 个请求**：七成是简单的，比如「上海现在天气怎么样？」；三成是难的，比如「比较三座城市这个周末的天气，写一份报告」。每个请求平均读 1,000 个 token、写 500 个。

## 发给谁：先看三档模型各花多少

拿三档模型来比。价格是真的，取自 Claude 的官方价目表（2026-12-28，单位是美元每百万 token；小档这一行是一次读不超过 100,000 个 token 的价）：

| | 用的是 | 读 | 写 |
| --- | --- | --- | --- |
| 小档 | Haiku 5.5 | \$0.10 | \$0.50 |
| 中档 | Sonnet 5.6 | \$2 | \$10 |
| 大档 | Opus 5.6 | \$4 | \$20 |

小档答一个请求要多少钱？读 1,000 个，是 0.001 百万个；写 500 个，是 0.0005 百万个：

$$
\begin{aligned}
&0.001 \times 0.10 + 0.0005 \times 0.50 \\
&= 0.0001 + 0.00025 = \$0.00035
\end{aligned}
$$

同样算出中档一个 <span>\$0.007</span>，大档一个 <span>\$0.014</span>。大档是小档的 40 倍。乘上 10,000 个，一天分别是 <span>\$3.50</span>、<span>\$70</span>、<span>\$140</span>。

再看答对多少。正确率要拿自己的题去考（上一讲的 eval），这里先设一组**示意**的数，不是这三个模型的真实成绩：

| | 简单的答对 | 难的答对 |
| --- | --- | --- |
| 小档 | 95% | 40% |
| 中档 | 98% | 75% |
| 大档 | 99% | 90% |

全用小档，7,000 个简单的和 3,000 个难的，平均答对：

$$
\begin{aligned}
&7{,}000 \times 0.95 + 3{,}000 \times 0.40 \\
&= 6{,}650 + 1{,}200 = 7{,}850
\end{aligned}
$$

全用大档：

$$
\begin{aligned}
&7{,}000 \times 0.99 + 3{,}000 \times 0.90 \\
&= 6{,}930 + 2{,}700 = 9{,}630
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="三档模型一天的费用和答对的个数">
<text x="62.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">一天的费用</text><text x="268.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">10,000 个里答对</text><text x="8.0" y="55.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">小档</text><rect x="62.0" y="34.0" width="3.2" height="30.0" rx="4" style="fill:var(--ok)"/><text x="72.2" y="55.0" font-size="15" text-anchor="start" style="fill:var(--ok)">$3.50</text><rect x="268.0" y="34.0" width="109.9" height="30.0" rx="4" style="fill:var(--ok)"/><rect x="268.0" y="34.0" width="140.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="416.0" y="55.0" font-size="15" text-anchor="start" style="fill:var(--ok)">7,850</text><text x="8.0" y="101.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--muted)">中档</text><rect x="62.0" y="80.0" width="65.0" height="30.0" rx="4" style="fill:var(--muted)"/><text x="134.0" y="101.0" font-size="15" text-anchor="start" style="fill:var(--muted)">$70</text><rect x="268.0" y="80.0" width="127.5" height="30.0" rx="4" style="fill:var(--muted)"/><rect x="268.0" y="80.0" width="140.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="416.0" y="101.0" font-size="15" text-anchor="start" style="fill:var(--muted)">9,110</text><text x="8.0" y="147.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">大档</text><rect x="62.0" y="126.0" width="130.0" height="30.0" rx="4" style="fill:var(--accent)"/><text x="199.0" y="147.0" font-size="15" text-anchor="start" style="fill:var(--accent)">$140</text><rect x="268.0" y="126.0" width="134.8" height="30.0" rx="4" style="fill:var(--accent)"/><rect x="268.0" y="126.0" width="140.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="416.0" y="147.0" font-size="15" text-anchor="start" style="fill:var(--accent)">9,630</text>
</svg>
<figcaption>图 2　左边差 40 倍，右边只差两成。空着的一截是答错的。</figcaption>
</figure>

从小档换到大档，一天多花 \$136.50，多答对 1,780 个。可是看看这笔钱花在了哪里：简单的 7,000 个，小档本来就答对了 6,650 个，换成大档只多对 280 个。**大部分钱，花在了小档也会的题上。**

## 先分一分，再发

那就只把难的交给大档。假设有一个完美的分拣员，一眼看得出哪个难。简单的 7,000 个给小档，难的 3,000 个给大档：

$$
\begin{aligned}
\text{花费：}& 7{,}000 \times 0.00035 \\
&\quad + 3{,}000 \times 0.014 \\
&= 2.45 + 42 = \$44.45 \\[4pt]
\text{答对：}& 6{,}650 + 2{,}700 = 9{,}350
\end{aligned}
$$

比全用中档（\$70，答对 9,110）又便宜又准。

真实的分拣员会看走眼。它通常是一个小模型，读一遍问题，猜「简单」还是「难」。设它两边各猜错一成：700 个简单的被当成难的，300 个难的被当成简单的。

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="事前分流，一成分错时四股请求的去向">
<rect x="110.0" y="14.0" width="10.0" height="133.0" rx="2" style="fill:var(--fg)"/><rect x="110.0" y="173.0" width="10.0" height="57.0" rx="2" style="fill:var(--fg)"/><path d="M120 14.0 C235.0 14.0 235.0 14.0 350 14.0 L350 133.7 C235.0 133.7 235.0 133.7 120 133.7 z" style="fill:var(--muted);fill-opacity:0.22"/><path d="M120 178.7 C235.0 178.7 235.0 178.7 350 178.7 L350 230.0 C235.0 230.0 235.0 230.0 120 230.0 z" style="fill:var(--muted);fill-opacity:0.22"/><path d="M120 133.7 C235.0 133.7 235.0 165.4 350 165.4 L350 178.7 C235.0 178.7 235.0 147.0 120 147.0 z" style="fill:var(--warn);fill-opacity:0.85"/><path d="M120 173.0 C235.0 173.0 235.0 133.7 350 133.7 L350 139.4 C235.0 139.4 235.0 178.7 120 178.7 z" style="fill:var(--warn);fill-opacity:0.85"/><rect x="350.0" y="14.0" width="10.0" height="125.4" rx="2" style="fill:var(--ok)"/><rect x="350.0" y="165.4" width="10.0" height="64.6" rx="2" style="fill:var(--accent)"/><text x="102.0" y="76.0" font-size="16" text-anchor="end" style="fill:var(--fg)">简单的</text><text x="102.0" y="98.0" font-size="16" text-anchor="end" style="fill:var(--fg)">7,000</text><text x="102.0" y="197.0" font-size="16" text-anchor="end" style="fill:var(--fg)">难的</text><text x="102.0" y="219.0" font-size="16" text-anchor="end" style="fill:var(--fg)">3,000</text><text x="368.0" y="72.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">小档</text><text x="368.0" y="94.0" font-size="16" text-anchor="start" style="fill:var(--ok)">6,600</text><text x="368.0" y="193.4" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">大档</text><text x="368.0" y="215.4" font-size="16" text-anchor="start" style="fill:var(--accent)">3,400</text><text x="150.0" y="76.0" font-size="15" text-anchor="start" style="fill:var(--fg)">6,300</text><text x="150.0" y="219.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2,700</text><text x="330.0" y="119.7" font-size="15" text-anchor="end" style="fill:var(--warn)">300 个难的</text><text x="330.0" y="197.4" font-size="15" text-anchor="end" style="fill:var(--warn)">700 个简单的</text>
</svg>
<figcaption>图 3　橙色是分错的两股。往下走的多花钱，往上走的多答错。</figcaption>
</figure>

两种错，代价完全不同：

- **简单的当成难的**，700 个，费钱。每个多花 $0.014 - 0.00035 = 0.01365$ 美元，一共多花 \$9.56。小档本来也会，所以只多答对 28 个。
- **难的当成简单的**，300 个，丢分。大档能对九成，小档只能对四成，少答对 $300 \times (0.90 - 0.40) = 150$ 个。钱倒是省了 \$4.10。

合起来：花费 $44.45 + 9.56 - 4.10 = 49.91$ 美元，答对 $9{,}350 + 28 - 150 = 9{,}228$ 个。（分拣这一步自己也要把问题读一遍。用小档来读，一天多读 1,000 万个 token，约 \$1，没有算进去。）

所以调分拣员的时候，要先想好哪种错更不能忍，再决定拿不准的往哪边放。

## 让小档先试：级联

有时光看问题，看不出难不难。换个办法：**让小档先答，答完再看它有没有把握。** 有把握就直接用，没把握就让大档重答一遍。这叫**级联**（cascade）。

「有没有把握」从哪来？可以让小档答完以后，再报一个 0 到 1 的数；也可以看它写出每个 token 时给的概率；能写规则检查的，比如 JSON 合不合格式、测试过没过，那最可靠。这里用第一种。

小档的 10,000 个回答里，对的 7,850 个，错的 2,150 个。把它们自报的把握分开画：

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="小档答对和答错的请求，自报把握的分布，阈值 0.6">
<text x="8.0" y="92.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">答对的</text><text x="8.0" y="114.0" font-size="15" text-anchor="start" style="fill:var(--fg)">7,850 个</text><rect x="121.0" y="132.6" width="62.0" height="1.4" rx="3" style="fill:var(--ok)"/><text x="152.0" y="126.6" font-size="15" text-anchor="middle" style="fill:var(--ok)">1%</text><rect x="189.0" y="129.8" width="62.0" height="4.2" rx="3" style="fill:var(--ok)"/><text x="220.0" y="123.8" font-size="15" text-anchor="middle" style="fill:var(--ok)">3%</text><rect x="257.0" y="125.5" width="62.0" height="8.5" rx="3" style="fill:var(--ok)"/><text x="288.0" y="119.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">6%</text><rect x="325.0" y="98.6" width="62.0" height="35.4" rx="3" style="fill:var(--ok);fill-opacity:0.35"/><text x="356.0" y="92.6" font-size="15" text-anchor="middle" style="fill:var(--muted)">25%</text><rect x="393.0" y="42.0" width="62.0" height="92.0" rx="3" style="fill:var(--ok);fill-opacity:0.35"/><text x="424.0" y="36.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">65%</text><line x1="118.0" y1="134.0" x2="458.0" y2="134.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="8.0" y="230.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">答错的</text><text x="8.0" y="252.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2,150 个</text><rect x="121.0" y="236.6" width="62.0" height="35.4" rx="3" style="fill:var(--warn)"/><text x="152.0" y="230.6" font-size="15" text-anchor="middle" style="fill:var(--warn)">25%</text><rect x="189.0" y="229.5" width="62.0" height="42.5" rx="3" style="fill:var(--warn)"/><text x="220.0" y="223.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">30%</text><rect x="257.0" y="236.6" width="62.0" height="35.4" rx="3" style="fill:var(--warn)"/><text x="288.0" y="230.6" font-size="15" text-anchor="middle" style="fill:var(--warn)">25%</text><rect x="325.0" y="255.0" width="62.0" height="17.0" rx="3" style="fill:var(--warn);fill-opacity:0.35"/><text x="356.0" y="249.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">12%</text><rect x="393.0" y="260.7" width="62.0" height="11.3" rx="3" style="fill:var(--warn);fill-opacity:0.35"/><text x="424.0" y="254.7" font-size="15" text-anchor="middle" style="fill:var(--muted)">8%</text><line x1="118.0" y1="272.0" x2="458.0" y2="272.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="322.0" y1="26.0" x2="322.0" y2="278.0" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:6 4;fill:none"/><text x="314.0" y="18.0" font-size="15" text-anchor="end" style="fill:var(--fg)">← 升级给大档</text><text x="330.0" y="18.0" font-size="15" text-anchor="start" style="fill:var(--fg)">直接返回 →</text><text x="118.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="186.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.2</text><text x="254.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.4</text><text x="322.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.6</text><text x="390.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.8</text><text x="458.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.0</text><text x="8.0" y="292.0" font-size="14" text-anchor="start" style="fill:var(--muted)">自报的把握</text>
</svg>
<figcaption>图 4　虚线是阈值，它左边的几根会被升级：下排抓住了 80% 的错，上排陪着重答的有 10%。（比例是示意。）</figcaption>
</figure>

好的情形就是这样：答对的多半把握高，答错的多半把握低。画一条线，叫**阈值**，这里是 0.6，把握低于它的就升级给大档。

线画在哪里都有得有失。看左边：

- 下排，答错的有 $25\% + 30\% + 25\% = 80\%$ 在线的左边。$2{,}150 \times 0.80 = 1{,}720$ 个错的被抓住了，有机会改对。
- 上排，答对的也有 $1\% + 3\% + 6\% = 10\%$ 在左边。$7{,}850 \times 0.10 = 785$ 个对的也要陪着重答一遍，白花钱。

一共升级 $1{,}720 + 785 = 2{,}505$ 个，四个里有一个。

### 花多少

小档要答全部 10,000 个，大档只答升级的，两份钱都要付：

$$
\begin{aligned}
&3.50 + 2{,}505 \times 0.014 \\
&= 3.50 + 35.07 = \$38.57
\end{aligned}
$$

### 答对多少

直接返回的那部分，答对的是 $7{,}850 - 785 = 7{,}065$ 个。

升级的那部分要分简单和难来算，因为大档在两边的正确率不一样。答对的和答错的，各按 10% 和 80% 升级：

| | 小档 | 升级 | 大档重答，对了 |
| --- | --- | --- | --- |
| 简单，答对 | 6,650 | 665 | 658 |
| 简单，答错 | 350 | 280 | 277 |
| 难，答对 | 1,200 | 120 | 108 |
| 难，答错 | 1,800 | 1,440 | 1,296 |

拿最后一行验算：难的 3,000 个，小档答错 $3{,}000 - 1{,}200 = 1{,}800$ 个，抓住八成是 1,440 个，大档能答对其中九成，就是 1,296 个。最后一列加起来约 2,340 个（每格都四舍五入过，直接相加会差 1）。

这张表里藏着一个假设：大档这次答不答得对，和小档刚才有没有答对，没有关系。所以那 1,800 个难倒了小档的题，大档照样能对九成。真实的难题常常两档一起错，改对的会比这里少一些。

$$
7{,}065 + 2{,}340 = 9{,}405
$$

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="级联：小档先答一万个，没把握的交给大档">
<rect x="8.0" y="84.0" width="116.0" height="62.0" rx="6" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="66.0" y="110.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">小档先答</text><text x="66.0" y="133.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">10,000 个</text><line x1="124.0" y1="100.0" x2="179.7" y2="56.9" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M186.0 52.0 L181.3 60.8 L176.3 54.4 z" style="fill:var(--ok)"/><line x1="124.0" y1="130.0" x2="179.7" y2="173.1" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M186.0 178.0 L176.3 175.6 L181.3 169.2 z" style="fill:var(--accent)"/><rect x="188.0" y="14.0" width="128.0" height="70.0" rx="6" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="252.0" y="40.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">有把握</text><text x="252.0" y="64.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">7,495 个</text><rect x="188.0" y="144.0" width="128.0" height="70.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="252.0" y="170.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">大档重答</text><text x="252.0" y="194.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2,505 个</text><line x1="316.0" y1="49.0" x2="342.0" y2="49.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M350.0 49.0 L340.9 53.1 L340.9 44.9 z" style="fill:var(--ok)"/><line x1="316.0" y1="179.0" x2="342.0" y2="179.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M350.0 179.0 L340.9 183.1 L340.9 174.9 z" style="fill:var(--accent)"/><text x="356.0" y="44.0" font-size="16" text-anchor="start" style="fill:var(--fg)">答对 7,065</text><text x="356.0" y="66.0" font-size="15" text-anchor="start" style="fill:var(--warn)">答错 430</text><text x="356.0" y="174.0" font-size="16" text-anchor="start" style="fill:var(--fg)">答对 2,340</text><text x="356.0" y="196.0" font-size="15" text-anchor="start" style="fill:var(--warn)">答错 165</text><text x="66.0" y="168.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">$3.50</text><text x="252.0" y="236.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">$35.07</text>
</svg>
<figcaption>图 5　先小后大。两边答对的加起来 9,405 个，一共花 $38.57。</figcaption>
</figure>

和全用大档比：钱从 <span>\$140</span> 降到 <span>\$38.57</span>，省了 72%；答对的从 9,630 降到 9,405，少 225 个。

值不值？反过来问：在级联的基础上改成全用大档，每多答对一个要花多少钱？

$$
\frac{ 140 - 38.57 }{ 9{,}630 - 9{,}405 } = \frac{ 101.43 }{ 225 } \approx \$0.45
$$

答错一个造成的损失如果超过 \$0.45，比如会订错车票，就该全用大档；如果只是用户再问一遍，级联就够了。

## 把握报不准，级联就白搭

上面的好处，全靠图 4 里那两排柱子错开。假如小档是瞎报的，把握高低和对错毫无关系，会怎样？

还是升级 2,505 个，花的钱一分不变。但这 2,505 个是随便挑出来的，占 25.05%。没被挑中的还是小档的水平，被挑中的是大档的水平：

$$
\begin{aligned}
&7{,}850 \times 0.7495 + 9{,}630 \times 0.2505 \\
&\approx 5{,}884 + 2{,}412 = 8{,}296
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 280" role="img" aria-label="各种策略一天的费用和正确率">
<line x1="52.0" y1="250.0" x2="464.0" y2="250.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="255.0" font-size="14" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="52.0" y1="204.0" x2="464.0" y2="204.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="209.0" font-size="14" text-anchor="end" style="fill:var(--muted)">80%</text><line x1="52.0" y1="158.0" x2="464.0" y2="158.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="163.0" font-size="14" text-anchor="end" style="fill:var(--muted)">85%</text><line x1="52.0" y1="112.0" x2="464.0" y2="112.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="117.0" font-size="14" text-anchor="end" style="fill:var(--muted)">90%</text><line x1="52.0" y1="66.0" x2="464.0" y2="66.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="71.0" font-size="14" text-anchor="end" style="fill:var(--muted)">95%</text><line x1="52.0" y1="20.0" x2="464.0" y2="20.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="25.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100%</text><text x="52.0" y="272.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">$0</text><text x="189.3" y="272.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">$50</text><text x="326.7" y="272.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">$100</text><text x="464.0" y="272.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">$150</text><polyline points="61.6,217.8 67.5,206.5 73.5,195.3 79.4,184.0 85.3,172.7 93.8,159.3 102.2,145.9 110.7,132.4 119.2,119.0 128.9,107.9 138.5,96.9 148.2,85.8 157.9,74.8 179.3,70.4 200.6,66.1 222.0,61.7 243.3,57.4 294.0,56.5 344.7,55.7 395.4,54.9 446.1,54.0" style="stroke:var(--muted);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><circle cx="61.6" cy="217.8" r="6" style="fill:var(--ok)"/><text x="72.6" y="223.8" font-size="15" text-anchor="start" style="fill:var(--ok)">全用小档</text><circle cx="244.3" cy="101.9" r="6" style="fill:var(--muted)"/><text x="255.3" y="107.9" font-size="15" text-anchor="start" style="fill:var(--muted)">全用中档</text><circle cx="436.5" cy="54.0" r="6" style="fill:var(--accent)"/><text x="440.5" y="42.0" font-size="15" text-anchor="end" style="fill:var(--accent)">全用大档</text><circle cx="157.9" cy="74.8" r="7" style="fill:var(--fg)"/><text x="151.9" y="61.8" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">先小后大</text><circle cx="157.9" cy="176.8" r="6" style="fill:var(--warn)"/><text x="168.9" y="182.8" font-size="15" text-anchor="start" style="fill:var(--warn)">先小后大，把握是瞎报的</text><line x1="157.9" y1="84.8" x2="157.9" y2="159.8" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M157.9 167.8 L153.9 158.6 L162.0 158.6 z" style="fill:var(--warn)"/>
</svg>
<figcaption>图 6　横轴是一天的费用，纵轴是答对的比例，越靠左上越好。虚线是阈值从 0 拖到 1 走过的路，实验 00 可以自己拖。</figcaption>
</figure>

同样花 \$38.57，答对的从 9,405 掉到 8,296，少了一千多个。**级联能不能用，关键不在大档有多强，在小档知不知道自己不知道。** 所以上线之前，要拿一批有答案的题，先画出自己的图 4。两排柱子分不开，就别用。

研究和产品都有现成的例子。2023 年的 FrugalGPT 就是级联，论文摘要里说，在他们的测试上最多省 98% 的钱，成绩还能和当时最好的单个模型持平。2024 年的 RouteLLM 走的是另一条路，用人的偏好数据训练一个分拣员，某些测试上省一半以上，质量没有明显下降。不过这些都是论文作者自己选的测试。网关厂商 LiteLLM 2026 年 7 月公布的自测把掉分也写了出来：一套 8,399 道题，自动分流比全用 Opus 5 便宜 74.5%，正确率从 78.5% 降到 68.6%；另一套 220 道题，便宜 40.4%，正确率从 94.5% 降到 91.8%。省钱是真的，掉分也是真的。换一批题，数字就不一样，掉多少要自己量。

<details class="pause"><summary>停一下：把级联换成「中档先答，没把握再给大档」。升级的比例超过多少，就比全用大档还贵？</summary>

设升级的比例是 $u$。每个请求先付一次中档的 0.007，再有 $u$ 的机会付一次大档的 0.014。要比全用大档便宜，就得：

$$
0.007 + u \times 0.014 < 0.014
$$

两边都除以 0.014，得到 $0.5 + u < 1$，也就是 $u < 50\%$。升级超过一半，就是先付中档的钱，再付大档的钱，不如一开始就用大档。

换成小档先答，$0.00035 / 0.014 = 0.025$，所以 $u < 97.5\%$ 都比大档便宜。两档价钱差得越远，级联越不容易亏。写成一般的式子，便宜的一次要 $c_1$，贵的一次要 $c_2$：

$$
u < 1 - \frac{c_1}{c_2}
$$

</details>

还有一样钱以外的代价：升级的请求要等两遍，先等小档写完，再等大档写完。用户盯着屏幕等的场景，要把这一点算进去。

## 失败了怎么办：先重试

请求发出去，不一定有回答。失败有两种，要分开看：

- **被限流。** 服务商很快回一个 HTTP 429，意思是你发得太快了，等一会儿再来。
- **整段挂掉。** 一直不回话，程序只能等到**超时**，也就是事先定好的「最多等几秒」。

设两个数（示意，取整好算）：主模型有 $a = 0.99$ 的时间是好的；好的时候，每次尝试有 $q = 0.1$ 的概率被限流，各次互不影响。

**不重试**，要模型是好的，又没被限流，才算成功：

$$
0.99 \times (1 - 0.1) = 0.891
$$

剩下的 0.109 是失败的，10,000 个里有 1,090 个。

**被限流就再试一次**，要两次都被限流才算失败，概率是 $0.1 \times 0.1 = 0.01$：

$$
0.99 \times (1 - 0.1^2) = 0.9801
$$

失败降到 199 个。**试两次**，$0.99 \times (1 - 0.1^3) = 0.98901$，失败 110 个。

再多试几次呢？括号里最多到 1，成功率最多到 0.99，永远有 100 个失败。因为这 100 个碰上的是整段挂掉，**试几次都一样**。写成公式，重试 $R$ 次：

$$
\text{成功率} = a\,(1 - q^{R+1})
$$

重试只能把后面的括号推向 1，动不了前面的 $a$。

真实的服务一般比 0.99 好一些。2026-12-28 看两家的状态页，按故障记录算，过去 90 天 Claude API 的可用率是 99.84%，OpenAI 的 API 是 99.92%。就按 99.84% 算，10,000 个里仍然有 16 个，重试救不回来。

重试有三条规矩：

- **只重试「等一等可能就好」的错。** HTTP 那一讲分过：429、503 等一等就好；请求写错的 400，试一百遍也是 400。500 和超时，说不准对方办没办成，不过调模型多做一遍，最多多付一次钱，不会办坏事，所以也可以再试。429 里也有例外：Claude 的 API 在当月花费到了账号等级的上限时，也回 429，要到下个月或者提了上限才恢复，重试没有用。
- **每次多等一会儿。** 先等 0.5 s，再等 1 s、2 s，叫**退避**。服务商的回复里常带着 `retry-after`，写明要等几秒，有就听它的。
- **数清楚一共有几层在重试。** 看下面这题。

<details class="pause"><summary>停一下：网关重试 2 次，应用里用的官方 SDK 也默认重试 2 次。主模型整段挂掉时，用户点一次发送，主模型会收到几个请求？</summary>

SDK 发给网关，失败后再试 2 次，一共 3 次。网关每收到一次，自己又往主模型发 $1 + 2 = 3$ 次。所以是 $3 \times 3 = 9$ 个。

用户等得更久；主模型本来就撑不住，收到的请求反而成了平时的 9 倍。做法是只留一层：网关管重试，就把 SDK 的 `max_retries` 设成 0。Anthropic 的 SDK 默认就是重试 2 次，不看文档很容易漏掉。

</details>

## 失败了怎么办：再换一家

救那 100 个，要靠**备用模型**：主模型不行，就把同一个请求发给另一家的模型。这叫**降级**（fallback）。

设备用模型和主模型一样可靠，也是重试两次，自己单独的失败率是 $1 - 0.98901 = 0.01099$。两家的故障互不相干，要**两边都失败**，请求才算失败：

$$
0.01099 \times 0.01099 \approx 0.000121
$$

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="一万个请求里失败的个数，随重试次数和备用模型变化">
<text x="108.0" y="54.0" font-size="16" text-anchor="end" style="fill:var(--fg)">不重试</text><rect x="118.0" y="34.0" width="290.0" height="28.0" rx="3" style="fill:var(--warn)"/><text x="418.0" y="54.0" font-size="16" text-anchor="start" style="fill:var(--warn)">1,090</text><text x="108.0" y="96.0" font-size="16" text-anchor="end" style="fill:var(--fg)">重试 1 次</text><rect x="118.0" y="76.0" width="52.9" height="28.0" rx="3" style="fill:var(--warn)"/><text x="180.9" y="96.0" font-size="16" text-anchor="start" style="fill:var(--warn)">199</text><text x="108.0" y="138.0" font-size="16" text-anchor="end" style="fill:var(--fg)">重试 2 次</text><rect x="118.0" y="118.0" width="29.2" height="28.0" rx="3" style="fill:var(--warn)"/><text x="157.2" y="138.0" font-size="16" text-anchor="start" style="fill:var(--warn)">110</text><text x="108.0" y="180.0" font-size="16" text-anchor="end" style="fill:var(--fg)">再加备用</text><rect x="118.0" y="160.0" width="1.0" height="28.0" rx="3" style="fill:var(--warn)"/><text x="154.6" y="180.0" font-size="16" text-anchor="start" style="fill:var(--warn)">1.2</text><line x1="144.6" y1="28.0" x2="144.6" y2="196.0" style="stroke:var(--accent);stroke-width:2;stroke-dasharray:5 4;fill:none"/><text x="150.6" y="20.0" font-size="15" text-anchor="start" style="fill:var(--accent)">主模型挂掉的 100 个</text>
</svg>
<figcaption>图 7　橙条是 10,000 个里失败的个数。重试能把它压到蓝线，压不过去。蓝线左边的那 100 个，要靠备用模型。</figcaption>
</figure>

10,000 个里只失败 1.2 个。两个都只有 99% 可靠的东西并在一起，做到了 99.988%。

<details class="pause"><summary>停一下：如果备用模型是同一家公司的另一个型号，失败还会是 1.2 个吗？</summary>

不会。上面直接相乘，前提是「两家的故障互不相干」。同一家公司的两个型号，常常共用机房、网络和登录系统，要挂一起挂。最坏的情形是主模型挂的时候备用一定也挂，那 100 个就一个都救不回来，失败又回到 100 个上下。

所以备用要选**坏的原因不一样**的那个，通常是另一家公司，或者同一个模型在另一朵云上的部署。

</details>

换模型不是没有代价。换过去以后，回答的风格、对工具的用法都可能变，同一句 prompt 在它那里未必好用。所以上一讲的那套题，备用模型也要考一遍，不能等主模型挂了才第一次用它。

## 等多久才换

成功率说的是最后有没有回答，没说用户等了多久。拿那 100 个里的一个来看。设正常回答要 1.5 s，超时定在 10 s：

- **只重试**：等 10 s，歇 0.5 s，再等 10 s，歇 1 s，再等 10 s，一共 31.5 s，然后失败。
- **超时一次就换**：10 s 加备用的 1.5 s，一共 11.5 s，成功。整段挂掉的时候，在原地重试没有意义。
- **把超时改成 3 s**：3 s 加 1.5 s，4.5 s 就好。

<figure class="fig">
<svg viewBox="0 0 480 250" role="img" aria-label="主模型挂掉时，同一个请求在四种做法下要等多久">
<text x="94.0" y="22.0" font-size="15" text-anchor="end" style="fill:var(--fg)">只重试</text><text x="94.0" y="42.0" font-size="14" text-anchor="end" style="fill:var(--muted)">超时 10 s</text><rect x="105.0" y="15.0" width="102.8" height="24.0" rx="3" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/><rect x="215.0" y="15.0" width="102.8" height="24.0" rx="3" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/><rect x="330.2" y="15.0" width="102.8" height="24.0" rx="3" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/><text x="434.0" y="58.0" font-size="15" text-anchor="end" style="fill:var(--warn)">31.5 s，失败</text><text x="94.0" y="84.0" font-size="15" text-anchor="end" style="fill:var(--fg)">超时就换</text><text x="94.0" y="104.0" font-size="14" text-anchor="end" style="fill:var(--muted)">超时 10 s</text><rect x="105.0" y="77.0" width="102.8" height="24.0" rx="3" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/><rect x="208.8" y="76.0" width="14.7" height="26.0" rx="3" style="fill:var(--fg)"/><text x="230.5" y="95.0" font-size="15" text-anchor="start" style="fill:var(--fg)">11.5 s，成功</text><text x="94.0" y="146.0" font-size="15" text-anchor="end" style="fill:var(--fg)">超时就换</text><text x="94.0" y="166.0" font-size="14" text-anchor="end" style="fill:var(--muted)">超时 3 s</text><rect x="105.0" y="139.0" width="29.4" height="24.0" rx="3" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/><rect x="135.4" y="138.0" width="14.7" height="26.0" rx="3" style="fill:var(--fg)"/><text x="157.1" y="157.0" font-size="15" text-anchor="start" style="fill:var(--fg)">4.5 s，成功</text><text x="94.0" y="208.0" font-size="15" text-anchor="end" style="fill:var(--fg)">熔断</text><text x="94.0" y="228.0" font-size="14" text-anchor="end" style="fill:var(--muted)">直接找备用</text><rect x="104.0" y="200.0" width="14.7" height="26.0" rx="3" style="fill:var(--fg)"/><text x="125.7" y="219.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1.5 s，成功</text>
</svg>
<figcaption>图 8　橙色虚框是白等，实心的一小段是备用模型在回答。</figcaption>
</figure>

超时是不是越短越好？也不是。正常的回答有快有慢，实验 01 里有大约 4% 的正常回答本来就要 3 s 以上。超时设成 3 s，它们也会被当成挂了，切给备用。由备用完成的请求从 1% 出头升到 5% 出头。

图里最后一行叫**熔断**：网关发现主模型连着失败了好几次，就在接下来的一小段时间里不再问它，请求直接去找备用；过了这段时间，再放一个请求过去试试，好了就换回来。以 LiteLLM 的配置为例，文档里的示例是 30 s 里失败超过 3 次，就歇 30 s。这样只有头几个请求白等，后面的都不用等。

流式输出要多留一个心眼。流式那一讲说过，回答是一段一段到的。所以超时一般只管**第一段什么时候到**，Cloudflare 的网关就是这样算的。第一段已经到了、写到一半才断的，用户都看见前半句了，网关没法悄悄换一家接着写，只能报错，由应用决定要不要重来。

## 存过没有：重复的不再花钱

每天 10,000 个请求，有不少是重复的。网关可以把回答存起来，下次遇到一模一样的请求，直接返回，不调模型。这叫**响应缓存**。

怎么判断「一模一样」？把请求的整个正文算成一个短编号，像指纹一样，内容差一个字，编号就完全不同。常用的算法叫 SHA-256（Git 那一讲的提交编号，用的也是这类算法）。拿三个真的请求算一遍，只取开头 8 位：

<figure class="fig">
<svg viewBox="0 0 480 192" role="img" aria-label="三个请求的指纹：前两个相同，第三个少一个问号就完全不同">
<text x="8.0" y="28.0" font-size="16" text-anchor="start" style="fill:var(--fg)">「上海现在天气怎么样？」</text><line x1="210.0" y1="22.0" x2="242.0" y2="22.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M250.0 22.0 L240.9 26.1 L240.9 17.9 z" style="fill:var(--muted)"/><rect x="256.0" y="8.0" width="118.0" height="28.0" rx="6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="315.0" y="28.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--muted)">624c2863</text><text x="256.0" y="55.0" font-size="14" text-anchor="start" style="fill:var(--muted)">没存过：调模型，存下来</text><text x="8.0" y="94.0" font-size="16" text-anchor="start" style="fill:var(--fg)">「上海现在天气怎么样？」</text><line x1="210.0" y1="88.0" x2="242.0" y2="88.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M250.0 88.0 L240.9 92.1 L240.9 83.9 z" style="fill:var(--muted)"/><rect x="256.0" y="74.0" width="118.0" height="28.0" rx="6" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="315.0" y="94.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--ok)">624c2863</text><text x="256.0" y="121.0" font-size="14" text-anchor="start" style="fill:var(--ok)">存过：直接返回</text><text x="8.0" y="160.0" font-size="16" text-anchor="start" style="fill:var(--fg)">「上海现在天气怎么样」</text><line x1="210.0" y1="154.0" x2="242.0" y2="154.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M250.0 154.0 L240.9 158.1 L240.9 149.9 z" style="fill:var(--muted)"/><rect x="256.0" y="140.0" width="118.0" height="28.0" rx="6" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="315.0" y="160.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">bbb9bb7b</text><text x="256.0" y="187.0" font-size="14" text-anchor="start" style="fill:var(--warn)">没存过：再调一次模型</text>
</svg>
<figcaption>图 9　三个请求先后到达。第三个只少了一个问号，指纹从第一位起就不一样。</figcaption>
</figure>

所以命中的条件很苛刻，不只是问题，模型名、系统提示、参数，有一处不同就算新的。以 Cloudflare 的网关为例，它默认把服务商、地址、模型、密钥和整个正文合在一起算指纹。

存多久也要定，叫**有效期**。「上海现在天气怎么样？」存 1 h，这 1 h 里天气变了，用户拿到的就是过时的回答。和时间、和用户本人有关的问题，要么把有效期设得很短，要么不存。

### 省多少

先只看全用中档的情形，一天 \$70。设 30% 的请求是重复的，其中三分之二赶在 1 h 的有效期内：

$$
10{,}000 \times 0.30 \times \frac{2}{3} = 2{,}000
$$

2,000 个直接返回，只有 8,000 个要调模型：$8{,}000 \times 0.007 = 56$ 美元。

剩下的 8,000 个还能再省。上下文窗口那一讲讲过 **prompt cache**：每个请求开头那段一样的内容，服务商算过一遍就存着，再读只收 0.05 倍的钱。设 1,000 个输入里有 800 个是固定的系统提示和工具清单，8,000 个请求摊到一天里，平均每分钟五六个，默认存 5 min 的缓存一直不会过期（800 个也过了 Sonnet 5.6 至少 512 个的门槛；头一次写进缓存按 1.25 倍收，只有一次，这里忽略）。一个请求变成：

$$
\begin{aligned}
\text{读缓存：}& 0.0008 \times 0.10 = 0.00008 \\
\text{新的输入：}& 0.0002 \times 2 = 0.0004 \\
\text{写回答：}& 0.0005 \times 10 = 0.005 \\
\text{合计：}& \$0.00548
\end{aligned}
$$

8,000 个就是 \$43.84。

<figure class="fig">
<svg viewBox="0 0 480 146" role="img" aria-label="全用中档时，两种缓存各省多少">
<text x="140.0" y="29.0" font-size="15" text-anchor="end" style="fill:var(--fg)">不缓存</text><rect x="150.0" y="8.0" width="240.0" height="30.0" rx="4" style="fill:var(--muted)"/><text x="400.0" y="29.0" font-size="16" text-anchor="start" style="fill:var(--fg)">$70</text><text x="140.0" y="75.0" font-size="15" text-anchor="end" style="fill:var(--fg)">响应缓存</text><rect x="150.0" y="54.0" width="192.0" height="30.0" rx="4" style="fill:var(--muted)"/><rect x="342.0" y="54.0" width="48.0" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 3;fill:none"/><text x="400.0" y="75.0" font-size="16" text-anchor="start" style="fill:var(--fg)">$56</text><text x="140.0" y="121.0" font-size="15" text-anchor="end" style="fill:var(--fg)">再加 prompt cache</text><rect x="150.0" y="100.0" width="150.3" height="30.0" rx="4" style="fill:var(--muted)"/><rect x="300.3" y="100.0" width="89.7" height="30.0" rx="4" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 3;fill:none"/><text x="400.0" y="121.0" font-size="16" text-anchor="start" style="fill:var(--fg)">$43.84</text>
</svg>
<figcaption>图 10　全用中档的一天。两种缓存省的是不同的部分，可以叠加。</figcaption>
</figure>

两种缓存管的不是一回事：

- **响应缓存**由网关做。命中时整个调用都省了，读的写的都不要钱，也不用等；但必须一字不差。
- **prompt cache** 由模型服务商做。每次调用都能用，只要开头一样；但只省开头那一段的输入，回答还是要重新写。

再放回级联的账上。假如重复的请求里简单和难的比例和平时一样，响应缓存省两成，<span>\$38.57</span> 变成 <span>\$30.86</span>。从全用大档的 <span>\$140</span> 走到这里，一天的花费降了将近八成。

<details class="pause"><summary>停一下：实际上，重复的多半是「上海现在天气怎么样」这种简单问题。如果命中的 2,000 个全是简单的，级联的账上省多少？</summary>

先算级联里一个简单请求平均花多少。简单的 7,000 个里，升级的有 $665 + 280 = 945$ 个，占 0.135。所以每个平均是小档的一次，加 0.135 次大档：

$$
\begin{aligned}
&0.00035 + 0.135 \times 0.014 \\
&\approx \$0.00224
\end{aligned}
$$

2,000 个省下 <span>\$4.48</span>，而不是平均算出来的 <span>\$7.71</span>。贵的是难题，难题又很少有人问得一字不差，所以命中率 20%，省的钱只有 $4.48 / 38.57 \approx 12\%$。看缓存有没有用，要看省了多少钱，不能只看命中率。

</details>

做 Agent 时还有一笔账容易漏。**prompt cache 是按模型分开存的**，换一个模型，前面存的全都用不上。设一段对话已经有 100,000 个 token，也就是 0.1 百万个，一直用中档。每圈从缓存里重读一遍，每百万收 \$0.10，只要 $0.1 \times 0.10 = 0.01$ 美元。这一圈觉得难，换大档来答，它没见过这段对话，100,000 个全要重新读一遍、写进它自己的缓存，按 1.25 倍收：$0.1 \times 4 \times 1.25 = 0.50$ 美元，是原来的 50 倍。所以给 Agent 选模型，一般是**一次对话选定一个**，不要一圈一换。

## 合在一起：三十来行的网关

把上面几件事写成代码，就是一个能跑的网关：

```python
ROUTES = {"assistant": ["main", "backup"]}    # 应用写的名字 → 依次试谁
RETRIES, TIMEOUT, TTL = 2, 10, 3600
cache, ledger = {}, []

def gateway(req, key):
    start, tried = now(), []
    h = sha256(json.dumps(req, ensure_ascii=False).encode()).hexdigest()
    if h in cache and now() - cache[h]["at"] < TTL:    # ① 有没有存过
        return record(key, h, start, ["cache"], cache[h]["out"])
    for model in ROUTES[req["model"]]:    # ② 选模型
        for i in range(1 + RETRIES):
            if i: sleep(0.5 * 2 ** (i - 1))    # 等 0.5 s，再等 1 s
            try:
                out = PROVIDERS[model](req, timeout=TIMEOUT)
            except RateLimited:    # ③ 429：等一等，再试
                tried.append(model + " 429")
                continue
            except Timeout:    # ④ 超时：不等了，换下一个
                tried.append(model + " timeout")
                break
            cache[h] = {"at": now(), "out": out}
            return record(key, h, start, tried + [model + " ok"], out)
    record(key, h, start, tried, None)
    raise AllFailed

def record(key, h, start, tried, out):    # ⑤ 记账
    hit = tried == ["cache"]
    ledger.append({"key": key, "hash": h[:8], "tried": tried,
                   "seconds": round(now() - start, 2),
                   "usd": 0 if hit or out is None else out["usd"]})
    return out
```

按序号看：

- **①** 先算指纹，存过而且没过期，直接返回。
- **②** 按配置里的顺序，一个模型一个模型地试。`ROUTES` 就是「代号背后是谁」那张表，换模型只改这一行。
- **③** 被限流，等一等，再试同一个模型。
- **④** 超时，`break` 跳出里面那层循环，去试下一个模型。
- **⑤** 不管成没成，记一笔账。

（`now`、`sleep` 是取时间和等待，`PROVIDERS` 里是真正去调各家模型的函数，都在别处写好。级联要再加一步：拿到回答后看把握，低于阈值就接着试下一个。限流、熔断、并发也都没写。）

让它跑四个请求。模型是假的，按事先写好的剧本回应：第 1 次正常，第 2 次限流，第 3 次正常，第 4 次一直不回话。`ledger` 里真的记下了这四行：

```
{"key": "team-travel", "hash": "624c2863", "tried": ["main ok"], "seconds": 1.5, "usd": 0.007}
{"key": "team-travel", "hash": "624c2863", "tried": ["cache"], "seconds": 0.0, "usd": 0}
{"key": "team-travel", "hash": "de8bf342", "tried": ["main 429", "main ok"], "seconds": 2.2, "usd": 0.007}
{"key": "team-travel", "hash": "66237230", "tried": ["main timeout", "backup ok"], "seconds": 11.5, "usd": 0.007}
```

逐行读：

1. 第一次问上海，正常，1.5 s。
2. 同一句话又来了，指纹一样，从缓存返回，0 s，0 元。
3. 问合肥，先被限流（0.2 s），歇 0.5 s，再试成功（1.5 s），一共 2.2 s。
4. 问北京，主模型等满 10 s 没有回话，换备用，1.5 s，一共 11.5 s。应用这边完全不知道发生过什么，只觉得慢了一点。

`key` 是网关发给每个团队的一把**虚拟密钥**。真的密钥只有网关拿着，应用手里的虚拟密钥可以随时作废，也可以单独设限：每分钟最多几个请求，每天最多花几美元。哪个 Agent Loop 半夜停不下来，到了上限就会被网关挡住，不会烧掉所有人的预算。

这本账还有一个用处。上一讲的 trace 里，每次调模型是一个 `chat` span。所有调用都经过网关，在这里记最省事，一处都不会漏。

## 网关自己也会坏

所有请求都先过网关，那网关坏了呢？设网关自己的可用率是 99.9%，坏的时间只有模型的十分之一。请求要成功，得网关是好的，**而且**后面两个模型至少有一个成：

$$
0.999 \times 0.999879 = 0.998879
$$

10,000 个里失败 11.2 个。没算网关时是 1.2 个，多出来的 10 个全是网关自己造成的。加了备用模型以后，**最容易坏的一环变成了网关**。所以网关至少要跑两份，一份坏了另一份顶上。

更麻烦的是安全：各家的真密钥都集中在它手里。开源网关 LiteLLM 在 2026 年 3 月和 10 月两次被人混进恶意代码，坏版本在 Python 的官方软件仓库上分别挂了约 40 min 和不到 2 h，装上它的机器，上面的密钥会被偷走。用现成的网关，至少做到三件事：版本写死，不要自动装最新的；网关的管理页面不要放在公网上；每家的密钥都设消费上限。

现成的选择大致两类（2026-12-28 查各家文档）：

- **自己部署**：LiteLLM 是开源的，装在自己的服务器上，对外是一个兼容 OpenAI 格式的地址，后面能接一百多家。数据不经过第三方，但要自己维护。
- **用别人的服务**：OpenRouter 一个账号接很多家的模型，请求里写一个 `models` 列表，前一个失败就试下一个。Cloudflare AI Gateway 架在它的全球网络上，缓存、限流、重试、备用都有，缓存默认是关的。省事，但请求要从他们那里过。

两类现在都带自动分流：把模型名写成一个「自动」的代号，网关自己判断难度、挑模型。它做的就是前面算的那笔账，效果同样要拿自己的题去量。

如果你的应用只用一家的一个模型，请求也不多，先不用网关。SDK 自带的重试已经够用了。

## 一个 Agent 怎么做

现在换到后半讲。出差助手收到了一个难的请求：

> 比较北京、上海、合肥这个周末的天气，写一份报告，推荐去哪个城市。

前面用过的 `get_weather` 只能查现在，周末的预报要用另外两个工具：

- `find_station(city)`：查这座城市的气象站编号。
- `get_hourly(station)`：按编号查这个周末每个小时的预报，一次返回 48 行。

第二个工具要用第一个的结果，所以每座城市至少要两圈，顺序不能反。先看一个 Agent 一座城市一座城市地做（站号和预报都是示例数据）：

```
圈  谁    内容
1   用户  比较北京、上海、合肥这个周末的天气，写一份报告，推荐去哪个城市。
    模型  便条：{"name": "find_station", "arguments": {"city": "北京"}}
    工具  {"city": "北京", "station": "54511"}
2   模型  便条：{"name": "get_hourly", "arguments": {"station": "54511"}}
    工具  {"station": "54511", "unit": "C", "hours": [
      {"time": "周六 08:00", "temp": 13, "rain_mm": 0.7, "wind": 3},
      {"time": "周六 09:00", "temp": 14, "rain_mm": 1.3, "wind": 2},
      … 一共 48 行 …]}
3   模型  便条：find_station(上海)
    工具  站号 58362
4   模型  便条：get_hourly(58362)
    工具  … 48 行 …
5   模型  便条：find_station(合肥)
    工具  站号 58321
6   模型  便条：get_hourly(58321)
    工具  … 48 行 …
7   模型  写报告
```

第 7 圈写出来的报告：

```
周末天气比较

- 北京：周六 11–19 ℃，白天有雨；周日 9–16 ℃，无雨。三地里最冷。
- 上海：周六 18–25 ℃，无雨；周日 17–22 ℃，下午有雨。
- 合肥：周六 15–24 ℃，周日 16–25 ℃，两天都无雨。

推荐合肥：只有它两天都不下雨，白天 24 ℃ 上下，适合在外面走。
```

**时间。** 模型写便条和工具执行加在一起，每座城市各要几秒，给一组示例：

| | 查站号 | 查预报 | 合计 |
| --- | --- | --- | --- |
| 北京 | 2 s | 6 s | 8 s |
| 上海 | 2 s | 8 s | 10 s |
| 合肥 | 2 s | 10 s | 12 s |

写报告 5 s。一共 $8 + 10 + 12 + 5 = 35$ s。

**token。** 一份预报就是 1,483 个 token，数法和工具调用那一讲一样。每圈都要把前面的全部重发，七次请求一共读了：

$$
\begin{aligned}
&288 + 334 + 1{,}852 + 1{,}898 \\
&\quad + 3{,}398 + 3{,}446 + 4{,}938 = 16{,}154
\end{aligned}
$$

第 1 圈的 288 个是系统提示、两个工具的说明和用户的问题。从第 2 圈的 334 跳到第 3 圈的 1,852，多出来的主要就是北京那份预报。它在第 2 圈查到，之后的五圈，每圈都要再读一遍。

## 拆开：让子 Agent 各查一座

三座城市互不相干，可以同时查。做法是给主 Agent 一个特别的工具，叫 `delegate(task)`，意思是「把这件事交给别人去做」。模型读完用户的问题，一口气写了三张便条：

```
{"name": "delegate", "arguments": {"task": "查北京这个周末的天气。交回两天各自的最低和最高气温、有没有雨，不超过 50 字，不要贴原始数据。"}}
{"name": "delegate", "arguments": {"task": "查上海这个周末的天气。交回两天各自的最低和最高气温、有没有雨，不超过 50 字，不要贴原始数据。"}}
{"name": "delegate", "arguments": {"task": "查合肥这个周末的天气。交回两天各自的最低和最高气温、有没有雨，不超过 50 字，不要贴原始数据。"}}
```

程序收到便条，照样去执行。只是这一次，执行的内容是**再转一个 Agent Loop**：

```python
def delegate(task):
    messages = [{"role": "user", "content": task}]    # ① 全新的数组
    while True:
        out = client.messages.create(
            model="claude-haiku-5-5", max_tokens=1024,    # ② 可以用小一点的模型
            tools=[FIND_STATION, GET_HOURLY], messages=messages)
        messages.append({"role": "assistant", "content": out.content})
        if out.stop_reason != "tool_use":
            return out.content[-1].text    # ③ 只交回最后一段话
        messages.append({"role": "user", "content": run_tools(out.content)})
```

和 Agent Loop 那一讲的循环对照，要紧的有三处：

- **①** `messages` 从零开始，里面只有便条上的任务。用户的原话、别的子 Agent 在做什么，它都不知道。所以便条要写得能单独看懂：查什么、交回什么、写多长。
- **②** 子 Agent 可以换一个便宜的模型，和主 Agent 不必相同。
- **③** 循环结束，只把最后一段话当作工具结果交回去。中间查到的 48 行预报，随着这个函数结束就扔掉了。

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="主 Agent 写三张便条，派给三个子 Agent">
<rect x="160.0" y="8.0" width="160.0" height="54.0" rx="6" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><text x="240.0" y="32.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">主 Agent</text><text x="240.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">用户的问题</text><line x1="185.4" y1="64.0" x2="90.8" y2="123.7" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M84.0 128.0 L89.5 119.7 L93.9 126.6 z" style="fill:var(--accent)"/><rect x="22.0" y="130.0" width="124.0" height="54.0" rx="6" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><text x="84.0" y="154.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">子 Agent</text><text x="84.0" y="175.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">只知道查北京</text><text x="84.0" y="208.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">find_station</text><text x="84.0" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">get_hourly</text><line x1="240.0" y1="64.0" x2="240.0" y2="120.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M240.0 128.0 L235.9 118.9 L244.1 118.9 z" style="fill:var(--accent)"/><rect x="178.0" y="130.0" width="124.0" height="54.0" rx="6" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><text x="240.0" y="154.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">子 Agent</text><text x="240.0" y="175.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">只知道查上海</text><text x="240.0" y="208.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">find_station</text><text x="240.0" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">get_hourly</text><line x1="294.6" y1="64.0" x2="389.2" y2="123.7" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M396.0 128.0 L386.1 126.6 L390.5 119.7 z" style="fill:var(--accent)"/><rect x="334.0" y="130.0" width="124.0" height="54.0" rx="6" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><text x="396.0" y="154.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">子 Agent</text><text x="396.0" y="175.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">只知道查合肥</text><text x="396.0" y="208.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">find_station</text><text x="396.0" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">get_hourly</text><text x="100.0" y="92.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">便条 ①</text><text x="256.0" y="100.0" font-size="15" text-anchor="start" style="fill:var(--accent)">②</text><text x="352.0" y="92.0" font-size="15" text-anchor="start" style="fill:var(--accent)">③</text>
</svg>
<figcaption>图 11　三张便条，三个新的循环。子 Agent 只看得到自己那张便条，看不到用户的原话，也看不到彼此。</figcaption>
</figure>

三张便条由程序同时执行。三个子 Agent 各转三圈，交回三句话：

```
北京：周六 11–19 ℃，白天有雨；周日 9–16 ℃，无雨。
上海：周六 18–25 ℃，无雨；周日 17–22 ℃，下午有雨。
合肥：周六 15–24 ℃，周日 16–25 ℃，两天都无雨。
```

<figure class="fig">
<svg viewBox="0 0 480 280" role="img" aria-label="每个子 Agent 读了一千八百多个 token，只交回二十几个">
<rect x="160.0" y="8.0" width="160.0" height="34.0" rx="6" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><text x="240.0" y="31.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">主 Agent</text><text x="330.0" y="31.0" font-size="14" text-anchor="start" style="fill:var(--fg)">写报告时读 488 个 token</text><rect x="54.0" y="141.7" width="60.0" height="90.3" rx="3" style="fill:var(--ok);fill-opacity:0.4"/><text x="84.0" y="252.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">北京：1,864</text><rect x="44.0" y="96.0" width="80.0" height="26.0" rx="6" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="84.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">结论 26</text><line x1="84.0" y1="94.0" x2="178.2" y2="49.4" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M185.4 46.0 L178.9 53.6 L175.4 46.2 z" style="fill:var(--ok)"/><rect x="210.0" y="142.6" width="60.0" height="89.4" rx="3" style="fill:var(--ok);fill-opacity:0.4"/><text x="240.0" y="252.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">上海：1,846</text><rect x="200.0" y="96.0" width="80.0" height="26.0" rx="6" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="240.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">结论 25</text><line x1="240.0" y1="94.0" x2="240.0" y2="54.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M240.0 46.0 L244.1 55.1 L235.9 55.1 z" style="fill:var(--ok)"/><rect x="366.0" y="142.9" width="60.0" height="89.1" rx="3" style="fill:var(--ok);fill-opacity:0.4"/><text x="396.0" y="252.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">合肥：1,841</text><rect x="356.0" y="96.0" width="80.0" height="26.0" rx="6" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="396.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">结论 25</text><line x1="396.0" y1="94.0" x2="301.8" y2="49.4" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M294.6 46.0 L304.6 46.2 L301.1 53.6 z" style="fill:var(--ok)"/><line x1="8.0" y1="232.0" x2="472.0" y2="232.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="8.0" y="272.0" font-size="14" text-anchor="start" style="fill:var(--muted)">子 Agent 写结论之前，窗口里有多少 token</text>
</svg>
<figcaption>图 12　每个子 Agent 的窗口里都有整整 48 行预报（绿色柱子），交回去的只有上面那一小段结论。</figcaption>
</figure>

主 Agent 读到这三句，写出和前面一样的报告。这种一个拆、几个做、再汇总的搭法，Anthropic 的《Building effective agents》叫它 **orchestrator-workers**，也常叫主从或主管模式。它和写死的并行有一点不同：要拆成几份、每份做什么，是主 Agent 看了问题之后**临时决定**的。Claude Agent SDK 里的子 Agent 也是这么做的，派活的工具名字就叫 `Agent`，同样只把最后一段话交回去。

## 快了多少

主 Agent 写三张便条要 3 s，每个子 Agent 写结论要 2 s，写报告还是 5 s。三个子 Agent 同时跑，主 Agent 要等最慢的那个，也就是合肥：

$$
3 + (12 + 2) + 5 = 22\ \text{s}
$$

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="单 Agent 逐个查与主从并行的时间线">
<text x="70.0" y="27.0" font-size="15" text-anchor="end" style="fill:var(--fg)">单 Agent</text><rect x="78.0" y="9.0" width="87.6" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="122.6" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">北京 8</text><rect x="167.1" y="9.0" width="109.9" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="222.9" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">上海 10</text><rect x="278.6" y="9.0" width="132.2" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="345.4" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">合肥 12</text><rect x="412.3" y="9.0" width="54.2" height="24.0" rx="3" style="fill:var(--fg)"/><text x="70.0" y="75.0" font-size="15" text-anchor="end" style="fill:var(--accent)">主 Agent</text><rect x="78.0" y="57.0" width="31.9" height="24.0" rx="3" style="fill:var(--accent)"/><rect x="112.4" y="59.0" width="154.0" height="20.0" rx="3" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><text x="189.4" y="74.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">等子 Agent</text><rect x="267.4" y="57.0" width="54.2" height="24.0" rx="3" style="fill:var(--fg)"/><text x="70.0" y="109.0" font-size="15" text-anchor="end" style="fill:var(--ok)">子 1</text><rect x="111.4" y="91.0" width="87.6" height="24.0" rx="3" style="fill:var(--ok);fill-opacity:0.45"/><text x="156.0" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">北京 8</text><rect x="200.6" y="91.0" width="20.8" height="24.0" rx="3" style="fill:var(--fg)"/><rect x="223.9" y="93.0" width="42.6" height="20.0" rx="3" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><text x="70.0" y="143.0" font-size="15" text-anchor="end" style="fill:var(--ok)">子 2</text><rect x="111.4" y="125.0" width="109.9" height="24.0" rx="3" style="fill:var(--ok);fill-opacity:0.45"/><text x="167.1" y="143.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">上海 10</text><rect x="222.9" y="125.0" width="20.8" height="24.0" rx="3" style="fill:var(--fg)"/><rect x="246.1" y="127.0" width="20.3" height="20.0" rx="3" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><text x="70.0" y="177.0" font-size="15" text-anchor="end" style="fill:var(--ok)">子 3</text><rect x="111.4" y="159.0" width="132.2" height="24.0" rx="3" style="fill:var(--ok);fill-opacity:0.45"/><text x="178.3" y="177.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">合肥 12</text><rect x="245.1" y="159.0" width="20.8" height="24.0" rx="3" style="fill:var(--fg)"/><line x1="78.0" y1="194.0" x2="468.0" y2="194.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="78.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0 s</text><text x="189.4" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="300.9" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20</text><text x="412.3" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">30</text><line x1="323.1" y1="48.0" x2="323.1" y2="194.0" style="stroke:var(--accent);stroke-width:1.6;stroke-dasharray:3 4;fill:none"/><text x="331.1" y="75.0" font-size="15" text-anchor="start" style="fill:var(--accent)">22 s 交报告</text>
</svg>
<figcaption>图 13　蓝色是派活 3 s，绿色后面那一小段是写结论 2 s，单 Agent 和主 Agent 末尾那段是写报告 5 s，橙色虚框是在等。最慢的合肥决定了主 Agent 什么时候能动笔。</figcaption>
</figure>

从 35 s 到 22 s，速度是原来的 1.6 倍。三个人干活，没有到 3 倍，差在两处：派活、写结论、写报告这些事不能并行；北京和上海做完了，也只能等合肥。

<details class="pause"><summary>停一下：再加一座城市，广州，要 9 s。两种做法各要多久？</summary>

一个 Agent 逐个查：多 9 s，$35 + 9 = 44$ s。

主从并行：还是 22 s。最慢的仍然是合肥，广州和别人同时在跑，9 s 藏在 12 s 里面。（主 Agent 多写一张便条的那点时间忽略不计。）

互不相干的子任务越多，并行越划算。实验 03 可以一直加到 8 座。

</details>

再数 token。三个子 Agent 各自读了 2,510、2,492、2,491 个，主 Agent 两次一共读了 717 个，合计 8,210 个，大约是逐个查的一半。省在哪里？北京的预报只在子 Agent 1 自己的窗口里重读，别人不用陪着读。

## 等一下，不拆也能并行

先别急着下结论。工具调用那一讲讲过，模型可以在一圈里写好几张便条。那一个 Agent 也可以这样做：

1. 第 1 圈，同时查三个站号，2 s。
2. 第 2 圈，同时查三份预报，等最慢的，10 s。
3. 第 3 圈，写报告，5 s。

<figure class="fig">
<svg viewBox="0 0 480 136" role="img" aria-label="三种做法的总时间">
<text x="70.0" y="27.0" font-size="15" text-anchor="end" style="fill:var(--fg)">逐个查</text><rect x="78.0" y="9.0" width="87.6" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="122.6" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">北京 8</text><rect x="167.1" y="9.0" width="109.9" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="222.9" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">上海 10</text><rect x="278.6" y="9.0" width="132.2" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="345.4" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">合肥 12</text><rect x="412.3" y="9.0" width="54.2" height="24.0" rx="3" style="fill:var(--fg)"/><text x="70.0" y="61.0" font-size="15" text-anchor="end" style="fill:var(--accent)">主从</text><rect x="78.0" y="43.0" width="31.9" height="24.0" rx="3" style="fill:var(--accent)"/><rect x="111.4" y="43.0" width="132.2" height="24.0" rx="3" style="fill:var(--ok);fill-opacity:0.45"/><text x="178.3" y="61.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">最慢的合肥 12</text><rect x="245.1" y="43.0" width="20.8" height="24.0" rx="3" style="fill:var(--fg)"/><rect x="267.4" y="43.0" width="54.2" height="24.0" rx="3" style="fill:var(--fg)"/><text x="70.0" y="95.0" font-size="15" text-anchor="end" style="fill:var(--fg)">一圈三城</text><rect x="78.0" y="77.0" width="20.8" height="24.0" rx="3" style="fill:var(--muted)"/><rect x="100.3" y="77.0" width="109.9" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="156.0" y="95.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">一起等 10</text><rect x="211.7" y="77.0" width="54.2" height="24.0" rx="3" style="fill:var(--fg)"/><line x1="78.0" y1="112.0" x2="468.0" y2="112.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="78.0" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0 s</text><text x="189.4" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="300.9" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20</text><text x="412.3" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">30</text><text x="331.1" y="61.0" font-size="15" text-anchor="start" style="fill:var(--fg)">22 s</text><text x="275.4" y="95.0" font-size="15" text-anchor="start" style="fill:var(--fg)">17 s</text>
</svg>
<figcaption>图 14　第三行：一个 Agent，第 1 圈查三个站号（2 s），第 2 圈查三份预报（10 s），第 3 圈写报告（5 s）。</figcaption>
</figure>

$2 + 10 + 5 = 17$ s，比主从还快 5 s，因为不用派活，也不用写结论。

| | 时间 | 读 token | 写 token |
| --- | --- | --- | --- |
| 一个 Agent，逐个查 | 35 s | 16,154 | 252 |
| 主从，三个子 Agent | 22 s | 8,210 | 494 |
| 一个 Agent，一圈查三城 | 17 s | 5,606 | 252 |

第三行样样都好。所以**查三座城市的天气，根本用不着子 Agent**。用它做例子，是因为小，算得清。

那子 Agent 用在哪里？第三行能成立，靠的是两个条件，缺一个就不行：

- **每份活的步子一样齐。** 三座城市都是两圈，第几圈做什么完全对得上。真实的调研不是这样：有的查两次就有答案，有的要顺着线索查二十次，下一步查什么，得看上一步查到了什么。步子对不齐，放在一个循环里就要互相等。
- **所有结果装得进一个窗口。** 三份预报加起来不到 5,000 个 token。每份要是大几十倍呢？

第二个条件更常先被打破，单独算一算。

## 谁的窗口先满

把任务放大：不只看天气，每座城市还要读攻略、交通公告、酒店评价。设每座城市要转 10 圈，每圈带回 10,000 个 token；系统提示和工具清单 1,000 个（都是示意，模型自己写的那点字忽略）。

**一个 Agent 做。** 三座城市 30 圈，再加写报告的一次，一共 31 次调用。第 $i$ 次要读的，是开头的 1,000 加上前面 $i - 1$ 圈带回来的：

$$
c_i = 1{,}000 + (i - 1) \times 10{,}000
$$

最后一次 $c_{31} = 1{,}000 + 30 \times 10{,}000 = 301{,}000$。

**子 Agent 做。** 每个只管一座城市，10 圈加写结论的一次，最长是 $c_{11} = 1{,}000 + 10 \times 10{,}000 = 101{,}000$。主 Agent 只收到三段结论，每段按 500 个算，写报告时读 $1{,}000 + 3 \times 500 = 2{,}500$ 个。

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="每次调用要读多少 token，单 Agent 与主从">
<line x1="62.0" y1="234.0" x2="460.0" y2="234.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="56.0" y="239.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><line x1="62.0" y1="166.5" x2="460.0" y2="166.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="56.0" y="171.5" font-size="14" text-anchor="end" style="fill:var(--muted)">100K</text><line x1="62.0" y1="99.0" x2="460.0" y2="99.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="56.0" y="104.0" font-size="14" text-anchor="end" style="fill:var(--muted)">200K</text><line x1="62.0" y1="31.5" x2="460.0" y2="31.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="56.0" y="36.5" font-size="14" text-anchor="end" style="fill:var(--muted)">300K</text><line x1="62.0" y1="132.8" x2="460.0" y2="132.8" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:6 4;fill:none"/><text x="66.0" y="125.8" font-size="15" text-anchor="start" style="fill:var(--warn)">150K</text><line x1="62.0" y1="233.3" x2="460.0" y2="30.8" style="stroke:var(--fg);stroke-width:3;fill:none"/><line x1="62.0" y1="233.3" x2="194.7" y2="165.8" style="stroke:var(--ok);stroke-width:6;fill:none"/><circle cx="261.0" cy="132.1" r="6" style="fill:var(--warn)"/><text x="273.0" y="150.1" font-size="15" text-anchor="start" style="fill:var(--warn)">第 16 次就超了</text><circle cx="460.0" cy="30.8" r="5" style="fill:var(--fg)"/><text x="448.0" y="32.8" font-size="15" text-anchor="end" style="fill:var(--fg)">单 Agent 301,000</text><circle cx="194.7" cy="165.8" r="7" style="fill:var(--ok)"/><text x="208.7" y="181.8" font-size="15" text-anchor="start" style="fill:var(--ok)">每个子 Agent 101,000</text><circle cx="75.3" cy="232.3" r="5" style="fill:var(--accent)"/><text x="117.1" y="231.3" font-size="15" text-anchor="start" style="fill:var(--accent)">主 Agent 2,500</text><text x="62.0" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="194.7" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">11</text><text x="327.3" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">21</text><text x="460.0" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">31</text>
</svg>
<figcaption>图 15　横轴是第几次调用，纵轴是这一次要读多少 token。三个子 Agent 走的是同一条绿线。</figcaption>
</figure>

现在的模型窗口有一百万，30 万装得下。可是装得下不等于看得见：上下文窗口那一讲讲过，输入越长，模型越容易漏掉中间的东西，所以实际系统早早就开始压缩。打开 Claude API 的服务端压缩，默认到 150,000 个就触发。一个 Agent 在第 16 次调用就过了这条线，$c_{16} = 151{,}000$，这时第二座城市才查到一半，第一座城市的细节就要被压成摘要。子 Agent 从头到尾都碰不到它。

这就是**上下文隔离**：每个子 Agent 的窗口里只有自己那份材料，用完就扔，只留结论。拆分最实在的好处就在这里。（按规则就能处理的材料，比如求平均、挑最大，用不着子 Agent，《让模型写代码来调工具》那一讲的一段程序就够了；要读懂才能下结论的，才派子 Agent。）

<details class="pause"><summary>停一下：还是 30 圈，但每圈只带回 1,500 个 token，一个 Agent 会碰到 150,000 那条线吗？</summary>

最长的一次是 $1{,}000 + 30 \times 1{,}500 = 46{,}000$，连三分之一都不到。

这种任务，从窗口的角度看没有必要拆。先估一估材料有多大，再决定。

</details>

### 顺便算一下钱

Agent Loop 那一讲推过，$n$ 次调用一共读 $S_n = n\,c_0 + d \cdot \frac{n(n-1)}{2}$ 个 token，$c_0$ 是开头，$d$ 是每圈新增。一个 Agent 调了 31 次，每个子 Agent 调了 11 次：

$$
\begin{aligned}
S_{31} &= 31 \times 1{,}000 + 10{,}000 \times 465 \\
&= 4{,}681{,}000 \\[4pt]
S_{11} &= 11 \times 1{,}000 + 10{,}000 \times 55 \\
&= 561{,}000
\end{aligned}
$$

三个子 Agent 是 1,683,000，主 Agent 两次读 3,500，合计 1,686,500。按中档每百万 <span>\$2</span> 算，<span>\$9.36</span> 对 <span>\$3.37</span>，前者是后者的将近三倍。

看着像是拆开能省钱。先等等，一个 Agent 重发的那些内容，开头一字不差，正好可以走 prompt cache。Agent Loop 那一讲也推过有缓存时的折合量，新出现的按 1.25 倍写，重读的按 0.05 倍。上面是一个 Agent，下面是每个子 Agent：

$$
\begin{aligned}
&1.25 \times 301{,}000 + 0.05 \times 4{,}380{,}000 \\
&= 595{,}250 \\[4pt]
&1.25 \times 101{,}000 + 0.05 \times 460{,}000 \\
&= 149{,}250
\end{aligned}
$$

后面乘的两个数是 $S_{30}$ 和 $S_{10}$，也就是去掉最后一次的读入总量。三个子 Agent 加主 Agent，折合 450,925 个。换成钱，<span>\$1.19</span> 对 <span>\$0.90</span>，拆开只便宜四分之一了。这里只算了读的；拆开还要多写便条和结论，写的又比读的贵，差距会再小一点。

所以工作量一样的时候，拆开省不了多少钱。**拆开换来的是速度和干净的窗口，不是省钱。**

## 真实的多 Agent 为什么更贵

可是真实的多 Agent 系统，都比单个 Agent 贵得多。Anthropic 在 2025 年 6 月写过他们的调研系统是怎么做的，公布了一组数：

- 单个 Agent 用的 token 大约是普通聊天的 4 倍，多 Agent 大约是 15 倍。
- Opus 4 当主 Agent、Sonnet 4 当子 Agent，在他们内部的调研题上，比单独一个 Opus 4 高 90.2%。
- 在一个「上网找很难找的信息」的评测（BrowseComp）上，成绩的起伏有 80% 可以只用「花了多少 token」来解释。

$15 / 4 = 3.75$，多 Agent 花的 token 是单个 Agent 的将近四倍；可我们刚才算的是，拆开以后 token 反而更少。差在工作量：它不是把同样的活分开做，而是**做了更多的活**。更多的子 Agent，各自多搜几轮，多看几个来源。最后一条说的也是这个意思：成绩好，主要因为花得起更多的 token。文章自己的结论是，任务的价值要足够高，才付得起这笔钱。

文章里还有两条很实用的经验：

- **按难度定人数。** 早期版本里，一个简单的问题也会派出 50 个子 Agent。后来他们把规矩写进了主 Agent 的提示，就是联网搜索那一讲列过的那几档：查一个事实只用 1 个 Agent，做比较用 2 到 4 个，复杂的调研才用 10 个以上。
- **便条要写清楚。** 一开始主 Agent 只写「研究一下半导体短缺」，结果有的子 Agent 去查 2021 年的汽车芯片，另外两个查了同样的东西。每张便条要写明目标、交回的格式、用哪些工具和来源、边界在哪里。

## 什么时候不该拆

前面能并行，是因为三座城市互不相干。换一个任务：

> 从三座城市里挑一座，给我排两天的行程，再按行程算一笔预算。

也能拆成三份：挑城市、排行程、算预算。时间还用那三个数，8 s、10 s、12 s。可是不知道去哪，就没法排行程；没有行程，就没法算预算。**一个必须等一个**：

- 主 Agent 派第一个，3 s；子 Agent 做 8 s，写结论 2 s。
- 主 Agent 读了结论，才能写第二张便条，又是 3 s；做 10 s，写结论 2 s。
- 第三个，3 s，12 s，2 s。
- 最后写报告 5 s。

$$
\begin{aligned}
&(3 + 8 + 2) + (3 + 10 + 2) \\
&\quad + (3 + 12 + 2) + 5 = 50\ \text{s}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="三个子任务一个等一个时的时间线">
<text x="70.0" y="27.0" font-size="15" text-anchor="end" style="fill:var(--fg)">单 Agent</text><rect x="78.0" y="9.0" width="60.9" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="109.2" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">城市 8</text><rect x="140.4" y="9.0" width="76.5" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="179.4" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">行程 10</text><rect x="218.4" y="9.0" width="92.1" height="24.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="265.2" y="27.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">预算 12</text><rect x="312.0" y="9.0" width="37.5" height="24.0" rx="3" style="fill:var(--fg)"/><text x="70.0" y="75.0" font-size="15" text-anchor="end" style="fill:var(--accent)">主 Agent</text><rect x="78.0" y="57.0" width="21.9" height="24.0" rx="3" style="fill:var(--accent)"/><rect x="102.4" y="59.0" width="76.0" height="20.0" rx="3" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><rect x="179.4" y="57.0" width="21.9" height="24.0" rx="3" style="fill:var(--accent)"/><rect x="203.8" y="59.0" width="91.6" height="20.0" rx="3" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><rect x="296.4" y="57.0" width="21.9" height="24.0" rx="3" style="fill:var(--accent)"/><rect x="320.8" y="59.0" width="107.2" height="20.0" rx="3" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 3;fill:none"/><rect x="429.0" y="57.0" width="37.5" height="24.0" rx="3" style="fill:var(--fg)"/><text x="70.0" y="109.0" font-size="15" text-anchor="end" style="fill:var(--ok)">子 1</text><rect x="101.4" y="91.0" width="60.9" height="24.0" rx="3" style="fill:var(--ok);fill-opacity:0.45"/><text x="132.6" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">挑城市 8</text><rect x="163.8" y="91.0" width="14.1" height="24.0" rx="3" style="fill:var(--fg)"/><text x="70.0" y="143.0" font-size="15" text-anchor="end" style="fill:var(--ok)">子 2</text><rect x="202.8" y="125.0" width="76.5" height="24.0" rx="3" style="fill:var(--ok);fill-opacity:0.45"/><text x="241.8" y="143.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">排行程 10</text><rect x="280.8" y="125.0" width="14.1" height="24.0" rx="3" style="fill:var(--fg)"/><text x="70.0" y="177.0" font-size="15" text-anchor="end" style="fill:var(--ok)">子 3</text><rect x="319.8" y="159.0" width="92.1" height="24.0" rx="3" style="fill:var(--ok);fill-opacity:0.45"/><text x="366.6" y="177.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">算预算 12</text><rect x="413.4" y="159.0" width="14.1" height="24.0" rx="3" style="fill:var(--fg)"/><line x1="78.0" y1="194.0" x2="468.0" y2="194.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="78.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0 s</text><text x="156.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="234.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20</text><text x="312.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">30</text><text x="390.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">40</text><text x="468.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">50</text><text x="359.0" y="27.0" font-size="15" text-anchor="start" style="fill:var(--fg)">35 s</text>
</svg>
<figcaption>图 16　子任务排成一串，没有任何两个同时在跑。拆开反而用了 50 s。</figcaption>
</figure>

一个 Agent 自己做，是 $8 + 10 + 12 + 5 = 35$ s。拆开以后，没有任何两个子 Agent 同时在跑，白白多了三次派活、三次写结论，慢了 15 s。

### 交接还会丢东西

慢还不是最糟的。假如第一个子 Agent 挑中了上海，交回来的是前面那句结论：「上海：周六 18–25 ℃，无雨；周日 17–22 ℃，下午有雨。」

第二个子 Agent 要排周日的行程，它想知道：几点开始下雨？

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="逐小时预报里下雨是 14 点到 18 点，结论里只剩下午有雨">
<text x="20.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--ok)">子 Agent 1 看到的：上海周日逐小时预报</text><rect x="21.0" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="39.3" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="57.7" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="76.0" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="94.3" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="112.7" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="131.0" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="149.3" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="167.7" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="186.0" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="204.3" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="222.7" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="241.0" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="259.3" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="277.7" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--warn)"/><rect x="296.0" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--warn)"/><rect x="314.3" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--warn)"/><rect x="332.7" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--warn)"/><rect x="351.0" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="369.3" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="387.7" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="406.0" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="424.3" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="442.7" y="32.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><text x="20.0" y="80.0" font-size="14" text-anchor="start" style="fill:var(--muted)">0:00</text><text x="130.0" y="80.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6:00</text><text x="240.0" y="80.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">12:00</text><text x="350.0" y="80.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">18:00</text><text x="460.0" y="80.0" font-size="14" text-anchor="end" style="fill:var(--muted)">24:00</text><line x1="240.0" y1="88.0" x2="240.0" y2="108.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M240.0 116.0 L235.9 106.9 L244.1 106.9 z" style="fill:var(--fg)"/><text x="252.0" y="108.0" font-size="15" text-anchor="start" style="fill:var(--fg)">交回一句「周日下午有雨」</text><text x="20.0" y="140.0" font-size="15" text-anchor="start" style="fill:var(--ok)">子 Agent 2 知道的</text><rect x="21.0" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="39.3" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="57.7" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="76.0" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="94.3" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="112.7" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="131.0" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="149.3" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="167.7" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="186.0" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="204.3" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="222.7" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="241.5" y="152.0" width="15.3" height="28.0" rx="2" style="stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="259.8" y="152.0" width="15.3" height="28.0" rx="2" style="stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="278.2" y="152.0" width="15.3" height="28.0" rx="2" style="stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="296.5" y="152.0" width="15.3" height="28.0" rx="2" style="stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="314.8" y="152.0" width="15.3" height="28.0" rx="2" style="stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="333.2" y="152.0" width="15.3" height="28.0" rx="2" style="stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="351.0" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="369.3" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="387.7" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="406.0" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="424.3" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><rect x="442.7" y="151.0" width="16.3" height="30.0" rx="2" style="fill:var(--line)"/><text x="295.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">哪几个小时？</text>
</svg>
<figcaption>图 17　橙色是下雨的钟点。原始数据 1,465 个 token，写明了 14:00 到 18:00 下雨；结论 25 个 token，只剩「下午」。</figcaption>
</figure>

答案本来就在预报里，14:00 到 18:00。可是预报随着第一个子 Agent 结束，已经扔掉了，结论里只有「下午有雨」。第二个子 Agent 要么把整个下午空出来，要么重新查一遍，要么猜一个。

写结论的时候，谁也不知道后面会用到哪个细节，和上下文窗口那一讲里摘要的毛病一样。一个 Agent 自己做就没有这个问题，那 48 行一直在它的窗口里。

补救的办法是别只交一句话。Anthropic 的文章建议，把原始材料存成文件，结论里附上文件的位置，后面的人需要时自己去翻。这能救回丢掉的细节，但救不回等待的时间。

所以拆之前先问一句：**这几份活，能不能写成几张互不相干的便条，交给几个互不认识的人，同时开工？** 能，就拆。拆完还要不停地互相问，就别拆，让一个 Agent 带着完整的上下文做。

写代码就常常属于后一种。Anthropic 那篇文章说，编程任务里真正能并行的部分比调研少。做编程 Agent 的 Cognition 在 2025 年 6 月写过一篇《Don't Build Multi-Agents》，理由也是各做各的，风格和假设对不上。十个月后他们又写了一篇，说有一类做法管用：几个 Agent 可以一起出主意、一起检查，但**动手改的只留一个**。

<details class="pause"><summary>停一下：下面三个任务，哪些适合拆给几个子 Agent？① 给 20 家公司各查一下成立年份；② 改一个函数的参数，再把所有调用它的地方都改对；③ 读 5 份各 60,000 token 的合同，每份列出付款条件。</summary>

**①** 不必。20 份活互不相干，但每份只要搜一两次，结果也很短。一个 Agent 一圈写 20 张便条就行，和查三城天气是一回事。

**②** 不适合。每一处怎么改，都取决于新参数是什么样子，中途发现参数设计得不对，所有地方都要跟着变。让一个 Agent 从头改到尾。

**③** 适合。五份互不相干，全放进一个窗口是 300,000 个 token，早就过了 150,000 那条线；每份要交回的却只有几行。派五个子 Agent，每个只读一份。

</details>

## 其他几种搭法

主从之外，常见的还有这几种：

- **流水线。** 前一个的输出直接给后一个，顺序事先写死。Prompt 工程那一讲的多步提示链，每一环换成 Agent 就是它。它不为了快，为了每一环只专心做一件事。
- **一个写，一个审。** 写的交稿，审的挑毛病，改到通过为止。审的那个不用看写的过程，从干净的窗口开始反而好：Cognition 说，他们让审查的 Agent 只看改动，平均每个 PR 能找出 2 个 bug，哪怕代码是同一个模型写的。
- **投票。** 同一个任务跑几遍，取多数。适合答案能直接比对的判断题。
- **转接。** 像客服转人工，一个 Agent 判断该谁管，把整段对话交过去，自己退出。OpenAI Agents SDK 里叫 handoff。和主从的区别是，控制权不会自动回来。

选哪一种，先看有没有更简单的。能调一次模型解决，就不用 Agent；一个 Agent 加并行的工具调用够用，就不用子 Agent。

## 实验里讲了什么

0. **路由与成本**：图 6 的那张图。难题比例、升级阈值、自评噪声都可以拖，还可以换成三级的级联。默认就是正文的 \$38.57 和 9,405。
1. **降级与重试**：调可用率、限流概率、重试次数和超时，看有没有备用时各失败几个、各等多久，再用 20,000 次模拟对照公式。
2. **缓存**：调重复率和有效期，看响应缓存命中多少，再叠上 prompt cache。
3. **主从的时间线**：图 13 和图 14 放在一起，城市数、快慢差异、冷启动都可以改，总 token 是真的数出来的。
4. **上下文隔离**：图 15，子任务数、圈数、每圈带回多少都可以改，看谁先碰到 150K，再看有无缓存时的费用。
5. **何时不该拆**：示意模型。默认是图 16 的一个等一个，往左拖依赖程度，看从哪里开始拆分才划算；再加上交接丢信息。

## 和前后两讲的关系

上一讲《Trace 与 Eval》在这里处处用得上：图 4 要拿有答案的题来画，备用模型要先考过一遍，要不要拆成几个 Agent，也要用同一套题比过才知道。一个请求经过重试、换了模型，一个任务分给三个子 Agent，不看 trace 根本说不清哪一步出了问题。后半讲的两个公式来自 Agent Loop 那一讲，隔离要解决的问题来自上下文窗口那一讲。

这一讲的后半，是几个窗口同时干，各管一块。下一讲《一个窗口做不完的活》换成一个接一个：活太长，一个窗口装不下，后一个窗口又什么都不记得，怎么交接。

## 延伸阅读

- Erik S.、Barry Zhang，[*Building effective agents*](https://www.anthropic.com/engineering/building-effective-agents)，Anthropic（2024-12-19）。路由、并行、主从、一写一审这几种搭法的出处。
- Anthropic，[*How we built our multi-agent research system*](https://www.anthropic.com/engineering/multi-agent-research-system)（2025-06-13）。4 倍、15 倍、90.2% 和派活的经验。
- Walden Yan，[*Don't Build Multi-Agents*](https://cognition.com/blog/dont-build-multi-agents)（2025-06-12）与 [*Multi-Agents: What's Actually Working*](https://cognition.com/blog/multi-agents-working)（2026-04-22），Cognition。为什么不该拆，以及哪一类拆法管用。
- Lingjiao Chen 等，[*FrugalGPT*](https://arxiv.org/abs/2305.05176)（2023）；Isaac Ong 等，[*RouteLLM*](https://arxiv.org/abs/2406.18665)（2024）。级联和分拣员。
- Claude 文档：[Pricing](https://platform.claude.com/docs/en/about-claude/pricing)、[Errors](https://platform.claude.com/docs/en/api/errors)（哪些错该重试）、[Subagents in the SDK](https://code.claude.com/docs/en/agent-sdk/subagents)。
- [LiteLLM 的 Fallbacks](https://docs.litellm.ai/docs/proxy/reliability)、[Cloudflare AI Gateway](https://developers.cloudflare.com/ai-gateway/)、[OpenRouter 的 Model Fallbacks](https://openrouter.ai/docs/guides/routing/model-fallbacks)。三种网关怎么配备用、超时和缓存。
- LiteLLM，[2026 年 10 月 21 日的安全事故说明](https://docs.litellm.ai/blog/security-incident-oct-21-2026)。
