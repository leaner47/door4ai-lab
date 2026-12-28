---
title: "流式输出：为什么回答是一个字一个字蹦出来的"
description: "模型本来就是一个 token 一个 token 写回答的，流式输出只是写出一个就送来一个。用工具调用那一讲的回答「上海现在多云，气温 24 ℃，相对湿度 71%。」从头走到尾：每个 token 在第几 ms 到达、原始的 SSE 报文逐行怎么读、报文被网络切在半个汉字中间时怎么拼回来、工具参数怎么一截一截到、点了停止之后服务器还写了多少。八个实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Agent", "流式输出", "SSE", "TTFT", "推理延迟"]
lab: /labs/streaming/
series: ai-mastery
order: 125
---

<!-- 本文由 labs-src/streaming/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

模型写回答，本来就是写完一个 token 再写下一个。区别只在什么时候交给你：

- **不开流式**：服务器把 token 攒着，等最后一个写完，整段一次交给你。
- **开流式**：写出一个就送一个。

两种方式里模型干的活一样多，写完的时刻也一样，只是流式让你早早看到第一个字。送的办法叫 **SSE**：服务器回一个迟迟不结束的 HTTP 响应，往里一小段一小段地写文本。

这一讲用的例子还是工具调用那一讲的天气问题，取它的最后一步：程序已经查到天气，把结果发给模型，模型写出

> 上海现在多云，气温 24 ℃，相对湿度 71%。

我们只盯着这句话，看它怎么从服务器一点一点走到屏幕上。

## 服务器写这句话，花了多久

工具调用那一讲数过：这次请求的输入是 254 个 token，模型写出 19 个。19 个里有 18 个是看得见的文字，最后一个是 `<|im_end|>`，意思是「我写完了」，不显示。

服务器从收到请求到写完，要过三关。下面的时间是示意数，取整是为了好算：

1. **排队**：请求在路上，以及等 GPU 空出来，246 ms。
2. **读入**：把 254 个 token 一次读完，每个平均 1 ms，共 254 ms。Token 那一讲把这一步叫 prefill。读完的同时，第 1 个 token 就写出来了。
3. **逐个写**：之后每 50 ms 写出一个，这一步叫 decode。

所以第 1 个 token 写完的时刻是：

$$
246 + 254 \times 1 = 500\ \text{ms}
$$

第 2 个再等 50 ms，是 550 ms。第 $k$ 个要在第 1 个之后再等 $k-1$ 次：

$$
t_k = 500 + (k-1) \times 50\ \text{ms}
$$

代两个数进去。最后一个看得见的 token 是第 18 个：$500 + 17 \times 50 = 1{,}350$ ms。结束标记是第 19 个：$500 + 18 \times 50 = 1{,}400$ ms。

<figure class="fig">
<svg viewBox="0 0 480 128" role="img" aria-label="服务器处理一次请求的时间线：排队、读入、逐个写出">
<rect x="20.0" y="46.0" width="72.2" height="28.0" rx="3" style="fill:var(--line)"/><rect x="92.2" y="46.0" width="74.5" height="28.0" rx="3" style="fill:var(--muted)"/><text x="56.1" y="34.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">排队</text><text x="129.4" y="34.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">读入</text><text x="298.7" y="34.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">一个一个写，每 50 ms 一个</text><line x1="166.7" y1="60.0" x2="430.7" y2="60.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="166.7" y1="46.0" x2="166.7" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="181.3" y1="46.0" x2="181.3" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="196.0" y1="46.0" x2="196.0" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="210.7" y1="46.0" x2="210.7" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="225.3" y1="46.0" x2="225.3" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="240.0" y1="46.0" x2="240.0" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="254.7" y1="46.0" x2="254.7" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="269.3" y1="46.0" x2="269.3" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="284.0" y1="46.0" x2="284.0" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="298.7" y1="46.0" x2="298.7" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="313.3" y1="46.0" x2="313.3" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="328.0" y1="46.0" x2="328.0" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="342.7" y1="46.0" x2="342.7" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="357.3" y1="46.0" x2="357.3" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="372.0" y1="46.0" x2="372.0" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="386.7" y1="46.0" x2="386.7" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="401.3" y1="46.0" x2="401.3" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="416.0" y1="46.0" x2="416.0" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><line x1="430.7" y1="46.0" x2="430.7" y2="74.0" style="stroke:var(--accent);stroke-width:4"/><text x="56.1" y="94.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">246 ms</text><text x="123.4" y="94.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">254 ms</text><path d="M166.7 78.0 l-6 10 h12 z" style="fill:var(--accent)"/><path d="M430.7 78.0 l-6 10 h12 z" style="fill:var(--accent)"/><text x="158.7" y="116.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent)">500 ms：第 1 个</text><text x="438.7" y="116.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--accent)">1,400 ms：第 19 个</text>
</svg>
<figcaption>图 1　服务器做的事。灰色两段在等和读；从 500 ms 开始，每条蓝线是写完一个 token 的时刻，一共 19 条。</figcaption>
</figure>

到这里还没有提「流式」两个字，因为服务器做的事和开不开流式无关。

## 攒着，还是写一个送一个

现在换到用户这一边，看两种交法各在什么时候看到什么。

<figure class="fig">
<svg viewBox="0 0 480 363" role="img" aria-label="每个 token 到达屏幕的时刻">
<line x1="20.0" y1="331.0" x2="466.0" y2="331.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="34.0" y1="331.0" x2="34.0" y2="336.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="34.0" y="352.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">500 ms</text><line x1="147.4" y1="331.0" x2="147.4" y2="336.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="147.4" y="352.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">800 ms</text><line x1="260.8" y1="331.0" x2="260.8" y2="336.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="260.8" y="352.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">1,100 ms</text><line x1="374.2" y1="331.0" x2="374.2" y2="336.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="374.2" y="352.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">1,400 ms</text><line x1="374.2" y1="8.0" x2="374.2" y2="331.0" style="stroke:var(--warn);stroke-width:3"/><text x="364.2" y="24.0" font-size="15" text-anchor="end" font-weight="600" xml:space="preserve" style="fill:var(--warn)">不开流式：</text><text x="364.2" y="45.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--warn)">1,400 ms 整句一次到</text><text x="22.0" y="293.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent)">开流式：</text><text x="22.0" y="314.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent)">500 ms 起，每 50 ms 到一个</text><circle cx="34.0" cy="17.0" r="4" style="fill:var(--accent)"/><text x="43.0" y="22.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">上海</text><circle cx="52.9" cy="34.0" r="4" style="fill:var(--accent)"/><text x="61.9" y="39.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">现在</text><circle cx="71.8" cy="51.0" r="4" style="fill:var(--accent)"/><text x="80.8" y="56.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">多</text><circle cx="90.7" cy="68.0" r="4" style="fill:var(--accent)"/><text x="99.7" y="73.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">云</text><circle cx="109.6" cy="85.0" r="4" style="fill:var(--accent)"/><text x="118.6" y="90.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">，</text><circle cx="128.5" cy="102.0" r="4" style="fill:var(--accent)"/><text x="137.5" y="107.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">气</text><circle cx="147.4" cy="119.0" r="4" style="fill:var(--accent)"/><text x="156.4" y="124.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">温</text><circle cx="166.3" cy="136.0" r="4" style="fill:var(--accent)"/><text x="175.3" y="141.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">␣</text><circle cx="185.2" cy="153.0" r="4" style="fill:var(--accent)"/><text x="194.2" y="158.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">24</text><circle cx="204.1" cy="170.0" r="4" style="fill:var(--accent)"/><text x="213.1" y="175.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">␣℃</text><circle cx="223.0" cy="187.0" r="4" style="fill:var(--accent)"/><text x="232.0" y="192.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">，</text><circle cx="241.9" cy="204.0" r="4" style="fill:var(--accent)"/><text x="250.9" y="209.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">相</text><circle cx="260.8" cy="221.0" r="4" style="fill:var(--accent)"/><text x="269.8" y="226.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">对</text><circle cx="279.7" cy="238.0" r="4" style="fill:var(--accent)"/><text x="288.7" y="243.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">湿</text><circle cx="298.6" cy="255.0" r="4" style="fill:var(--accent)"/><text x="307.6" y="260.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">度</text><circle cx="317.5" cy="272.0" r="4" style="fill:var(--accent)"/><text x="326.5" y="277.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">␣</text><circle cx="336.4" cy="289.0" r="4" style="fill:var(--accent)"/><text x="345.4" y="294.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">71</text><circle cx="355.3" cy="306.0" r="4" style="fill:var(--accent)"/><text x="346.3" y="311.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--fg)">%。</text>
</svg>
<figcaption>图 2　横轴是时间，每个蓝点是一个 token 送到的时刻（␣ 是空格）。橙线是不开流式时整句话到达的时刻。</figcaption>
</figure>

先看橙线。不开流式时，前面写好的 token 都攒在服务器上，你在 1,400 ms 之前什么也看不到，然后整句话一下子出现。

再看蓝点。开了流式，「上海」在 500 ms 就到了，「现在」在 550 ms，之后每 50 ms 到一个，到 1,350 ms 全部显示完。（从服务器到你的屏幕还有一小段路，这里算进了开头的 246 ms。）

挑四个时刻，把两块屏幕并排放：

<figure class="fig">
<svg viewBox="0 0 480 280" role="img" aria-label="四个时刻两种方式下屏幕上的内容">
<text x="168.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--warn)">不开流式</text><text x="374.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent)">开流式</text><text x="60.0" y="64.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">600</text><rect x="72.0" y="32.0" width="192.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><rect x="274.0" y="32.0" width="200.0" height="52.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="168.0" y="63.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">（还在等）</text><text x="282.0" y="64.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">上海现在多</text><text x="60.0" y="126.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">900</text><rect x="72.0" y="94.0" width="192.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><rect x="274.0" y="94.0" width="200.0" height="52.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="168.0" y="125.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">（还在等）</text><text x="282.0" y="116.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">上海现在多云，</text><text x="282.0" y="136.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">气温 24</text><text x="60.0" y="188.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">1,200</text><rect x="72.0" y="156.0" width="192.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><rect x="274.0" y="156.0" width="200.0" height="52.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="168.0" y="187.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">（还在等）</text><text x="282.0" y="178.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">上海现在多云，</text><text x="282.0" y="198.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">气温 24 ℃，相对湿度</text><text x="60.0" y="250.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">1,400</text><rect x="72.0" y="218.0" width="192.0" height="52.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><rect x="274.0" y="218.0" width="200.0" height="52.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="80.0" y="240.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">上海现在多云，</text><text x="80.0" y="260.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">气温 24 ℃，相对湿度 71%。</text><text x="282.0" y="240.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">上海现在多云，</text><text x="282.0" y="260.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">气温 24 ℃，相对湿度 71%。</text>
</svg>
<figcaption>图 3　左边的数字是时刻（ms）。同一时刻，两块屏幕上各有什么。</figcaption>
</figure>

右边每一行都比上一行多几个字，这就是「一个字一个字蹦出来」。它不是前端做的打字机特效，是模型真实的书写节奏。蹦出来的单位也不是字，是 token：「上海」两个字一起到，因为它们是同一个 token。

第一个字提前了多少？用两个时刻相减：

$$
1{,}400 - 500 = 900\ \text{ms}
$$

这正好是写后面 18 个 token 的时间，$18 \times 50 = 900$ ms。流式省掉的，就是「等后面那些 token 写完」这一段。

## 两个数：TTFT 和 TPOT

上面用到的两个时间都有名字，推理服务那一讲提过：

- **TTFT**（time to first token）：从发出请求到第 1 个 token。例子里是 500 ms。
- **TPOT**（time per output token）：之后每个 token 间隔多久。例子里是 50 ms。反过来说就是每秒 $1000 \div 50 = 20$ 个 token。

把例子里的数字换成字母。$P$ 是输入有多少个 token，$t_{\text{读}}$ 是每个输入 token 平均要读多久，$n$ 是输出多少个 token：

$$
\begin{aligned}
\text{TTFT} &= \text{排队} + P \times t_{\text{读}} \\
\text{写完} &= \text{TTFT} + (n-1) \times \text{TPOT}
\end{aligned}
$$

开流式，看到第一个字只要等第一行；不开，要等到第二行。第二行比第一行多出来的是 $(n-1) \times \text{TPOT}$，所以**回答越长，流式省得越多**。拿两种变化试一下。

**回答变长。** 输入不变，输出从 19 个变成 500 个。TTFT 还是 500 ms，写完要

$$
500 + 499 \times 50 = 25{,}450\ \text{ms}
$$

也就是 25.45 s。不开流式，你要对着空白等这么久；开了流式，半秒就开始读。

**问题变长。** 输出还是 19 个，输入变成 20,000 个（比如贴进来一份长文档）。这次 TTFT 自己就涨上去了：

$$
246 + 20{,}000 \times 1 = 20{,}246\ \text{ms}
$$

第一个字要等 20.25 s。写完还要再加 18 个间隔：$20{,}246 + 18 \times 50 = 21{,}146$ ms，约 21.15 s。流式提前的还是那 900 ms，可是跟 20 s 的等待比，几乎感觉不到。

<figure class="fig">
<svg viewBox="0 0 480 258" role="img" aria-label="三种情况下看到第一个字的时刻">
<text x="14.0" y="22.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">问得短，答得短：读 254 个，写 19 个</text><rect x="14.0" y="32.0" width="8.7" height="22.0" rx="2" style="fill:var(--muted)"/><rect x="22.7" y="32.0" width="15.6" height="22.0" rx="2" style="fill:var(--accent)"/><path d="M22.7 56.0 l-6 10 h12 z" style="fill:var(--accent)"/><path d="M38.3 56.0 l-6 10 h12 z" style="fill:var(--warn)"/><text x="52.3" y="49.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent)">流式 0.50 s　</text><text x="148.3" y="49.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">不开流式 1.40 s</text><text x="14.0" y="110.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">答得长：读 254 个，写 500 个</text><rect x="14.0" y="120.0" width="8.7" height="22.0" rx="2" style="fill:var(--muted)"/><rect x="22.7" y="120.0" width="433.7" height="22.0" rx="2" style="fill:var(--accent)"/><path d="M22.7 144.0 l-6 10 h12 z" style="fill:var(--accent)"/><path d="M456.4 144.0 l-6 10 h12 z" style="fill:var(--warn)"/><text x="34.7" y="158.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent)">流式 0.50 s</text><text x="444.4" y="158.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--warn)">不开流式 25.45 s</text><text x="14.0" y="198.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">问得长：读 20,000 个，写 19 个</text><rect x="14.0" y="208.0" width="352.0" height="22.0" rx="2" style="fill:var(--muted)"/><rect x="366.0" y="208.0" width="15.6" height="22.0" rx="2" style="fill:var(--accent)"/><path d="M366.0 232.0 l-6 10 h12 z" style="fill:var(--accent)"/><path d="M381.6 232.0 l-6 10 h12 z" style="fill:var(--warn)"/><text x="354.0" y="246.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--fg)"><tspan style="fill:var(--accent)">流式 20.25 s</tspan><tspan style="fill:var(--fg)">　</tspan><tspan style="fill:var(--warn)">不开流式 21.15 s</tspan></text>
</svg>
<figcaption>图 4　三种情况用同一把时间尺。灰色是排队加读入，蓝色是写。蓝三角：开流式时看到第一个字；橙三角：不开流式时看到第一个字。</figcaption>
</figure>

看第三行：两个三角几乎挨在一起。**流式省不掉「读」的时间，只能省掉「等写完」的时间。** 要缩短读的时间，常用的办法是推理服务那一讲的 prefix caching：开头没变的部分不用重算。

<details class="pause"><summary>停一下：换一台写得快的服务器，TPOT 从 50 ms 降到 10 ms，还是写 500 个 token。两种方式各在什么时候看到第一个字？流式的好处变大了还是变小了？</summary>

开流式：还是 500 ms，TTFT 里没有 TPOT。

不开流式：$500 + 499 \times 10 = 5{,}490$ ms，约 5.49 s。

流式提前的时间，原来是 $25.45 - 0.50 = 24.95$ s，现在是 $5.49 - 0.50 = 4.99$ s，变小了。模型写得越快，攒着等的时间越短，流式省下的就越少；但 5 s 的空白仍然很明显。

</details>

### 为什么读一个 1 ms，写一个要 50 ms

这两个示意数差了 50 倍，真实的差距也是这个量级。硬件那一讲算过 Llama-3-8B 在一块 RTX 4090 上的两个时间：把全部参数从显存搬一遍，15.9 ms；参数搬进来之后，算一个 token，0.194 ms。

- **写**的时候一次只能算一个，因为下一个 token 要等这一个写出来才知道。每个 token 都要把参数搬一遍，所以每个至少 15.9 ms。
- **读**的时候全部输入都已经在手上，可以一起算。参数只搬一遍，摊到每个 token 上，几乎只剩算的 0.194 ms。

$15.9 \div 0.194 \approx 82$ 倍。所以几百个 token 的问题一眨眼就读完，几百个 token 的回答却要写好几秒。这正是流式派上用场的地方。

### 写得比你读得快，就够了

我们这句话 24 个字切成 18 个 token，平均每个 token $24 \div 18 = 1.33$ 个字。每秒 20 个 token，就是每秒约 26.7 个字。

人读得有多快？一项测试让 103 名中国青年朗读短文，平均每分钟 295 个字，每秒 $295 \div 60 = 4.9$ 个。默读通常更快，但要追上每秒 26.7 个字也不容易。只要写得比读得快，你从第一个字开始往下读，就一直有字可读，根本察觉不到后面还没写完。这时候你感觉到的「慢」，只剩 TTFT。实验 04 可以把两个速度调到一样，看读者什么时候开始停下来等。

## Agent 的第一个字，来得更晚

刚才只算了最后一步。可用户是从问出「上海现在天气怎么样？」那一刻开始等的。把前面的步骤加回来：

1. 第一次请求输入 189 个 token，TTFT 是 $246 + 189 \times 1 = 435$ ms。
2. 模型写的不是回答，是一张 21 个 token 的便条，写完是 $435 + 20 \times 50 = 1{,}435$ ms。
3. 程序拿着便条去查天气，320 ms（示意），到 1,755 ms 拿到结果。
4. 第二次请求，再等一个 500 ms 的 TTFT，回答的第一个字才出来：$1{,}755 + 500 = 2{,}255$ ms。

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="带一次工具调用时，屏幕上依次出现什么">
<text x="48.0" y="39.0" font-size="15" text-anchor="end" font-weight="600" xml:space="preserve" style="fill:var(--accent)">模型</text><text x="48.0" y="87.0" font-size="15" text-anchor="end" font-weight="600" xml:space="preserve" style="fill:var(--ok)">工具</text><text x="48.0" y="137.0" font-size="15" text-anchor="end" font-weight="600" xml:space="preserve" style="fill:var(--fg)">屏幕</text><rect x="58.0" y="22.0" width="55.5" height="24.0" rx="3" style="fill:var(--muted)"/><line x1="113.5" y1="22.0" x2="113.5" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="119.8" y1="22.0" x2="119.8" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="126.2" y1="22.0" x2="126.2" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="132.6" y1="22.0" x2="132.6" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="139.0" y1="22.0" x2="139.0" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="145.3" y1="22.0" x2="145.3" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="151.7" y1="22.0" x2="151.7" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="158.1" y1="22.0" x2="158.1" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="164.5" y1="22.0" x2="164.5" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="170.8" y1="22.0" x2="170.8" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="177.2" y1="22.0" x2="177.2" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="183.6" y1="22.0" x2="183.6" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="190.0" y1="22.0" x2="190.0" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="196.3" y1="22.0" x2="196.3" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="202.7" y1="22.0" x2="202.7" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="209.1" y1="22.0" x2="209.1" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="215.5" y1="22.0" x2="215.5" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="221.8" y1="22.0" x2="221.8" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="228.2" y1="22.0" x2="228.2" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="234.6" y1="22.0" x2="234.6" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="241.0" y1="22.0" x2="241.0" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><rect x="281.8" y="22.0" width="63.8" height="24.0" rx="3" style="fill:var(--muted)"/><line x1="345.5" y1="22.0" x2="345.5" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="351.9" y1="22.0" x2="351.9" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="358.3" y1="22.0" x2="358.3" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="364.6" y1="22.0" x2="364.6" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="371.0" y1="22.0" x2="371.0" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="377.4" y1="22.0" x2="377.4" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="383.8" y1="22.0" x2="383.8" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="390.1" y1="22.0" x2="390.1" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="396.5" y1="22.0" x2="396.5" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="402.9" y1="22.0" x2="402.9" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="409.3" y1="22.0" x2="409.3" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="415.6" y1="22.0" x2="415.6" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="422.0" y1="22.0" x2="422.0" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="428.4" y1="22.0" x2="428.4" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="434.8" y1="22.0" x2="434.8" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="441.1" y1="22.0" x2="441.1" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="447.5" y1="22.0" x2="447.5" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="453.9" y1="22.0" x2="453.9" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><line x1="460.3" y1="22.0" x2="460.3" y2="46.0" style="stroke:var(--accent);stroke-width:2.4"/><text x="177.2" y="14.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">便条 21 个</text><text x="402.9" y="14.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">回答 19 个</text><rect x="241.0" y="70.0" width="40.8" height="24.0" rx="3" style="fill:var(--ok)"/><text x="289.8" y="87.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok)">查天气 320 ms</text><rect x="58.0" y="118.0" width="97.1" height="30.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="108.0" y="138.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">空白</text><rect x="158.1" y="118.0" width="184.4" height="30.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="251.8" y="138.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">正在查天气…</text><rect x="345.5" y="118.0" width="114.8" height="30.0" rx="4" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="402.9" y="138.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">上海现在…</text><line x1="158.1" y1="150.0" x2="158.1" y2="158.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="158.1" y="174.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">785 ms</text><line x1="345.5" y1="150.0" x2="345.5" y2="158.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="345.5" y="174.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">2,255 ms</text><line x1="460.3" y1="150.0" x2="460.3" y2="158.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="468.3" y="174.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">3,155 ms</text>
</svg>
<figcaption>图 5　从用户按下回车算起。「模型」那一行里，灰色是排队加读入，每条蓝线是写完一个 token。回答的第一个字要到 2,255 ms 才有；工具名一到就显示「正在查天气…」，785 ms 就有动静。</figcaption>
</figure>

回答本身全程开着流式，用户还是要等 2,255 ms 才看到第一个字。调的工具越多，这段空白越长。

不过第一次请求也是流式的，便条同样是一个 token 一个 token 到的。它的第 7、第 8 个 token 是 `get` 和 `_weather`，程序在 $435 + 7 \times 50 = 785$ ms 就知道模型要用哪个工具，可以马上在屏幕上写「正在查天气…」。看图 5 最下面一行：空白从 2,255 ms 缩短到 785 ms。Agent 操作网页时，界面上滚动的「正在点击…」「正在输入…」，也是同一个办法。会先思考再回答的模型（推理模型那一讲）也用得上：思考的 token 全排在回答前面，产品会先显示一行「正在思考…」。

<details class="pause"><summary>停一下：天气接口今天很慢，要 3 s 才返回。回答的第一个字什么时候出现？「正在查天气…」这行字会晚出现吗？</summary>

工具从 320 ms 变成 3,000 ms，多出 2,680 ms，后面全部顺延：$2{,}255 + 2{,}680 = 4{,}935$ ms，将近 5 s。

「正在查天气…」不会晚，还是 785 ms，因为它在工具开始跑之前就知道了。没有这行字，用户会对着空白等将近 5 s，很可能以为程序卡死了。

</details>

## 送来的报文长什么样

知道了什么时候到，再看到的是什么。

请求几乎不用改。在工具调用那一讲的第二次请求里加一行 `"stream": true`：

```
{
  "model": "claude-sonnet-5-5",
  "max_tokens": 1024,
  "stream": true,
  "tools": [ … 和那一讲相同 … ],
  "messages": [ … 用户的问题、便条、查到的天气 … ]
}
```

服务器的响应头里有这么一行：

```
content-type: text/event-stream
```

意思是：正文是一条事件流，我会一直往里写，先别急着关。接着就是正文。下面是我们这句话的开头（格式照 Anthropic 的 Messages API，编号 `msg_01` 是示意）：

```text
event: message_start
data: {"type":"message_start","message":{"id":"msg_01","type":"message","role":"assistant","content":[],"model":"claude-sonnet-5-5","stop_reason":null,"stop_sequence":null,"usage":{"input_tokens":254,"output_tokens":1}}}

event: content_block_start
data: {"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}

event: ping
data: {"type":"ping"}

event: content_block_delta
data: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"上海"}}

event: content_block_delta
data: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"现在"}}

event: content_block_delta
data: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"多"}}
```

中间省略 14 段，都和上面最后一段一个样子，只是 `text` 依次换成后面的 token。最后一个看得见的 token 和结尾是这样：

```text
event: content_block_delta
data: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"%。"}}

event: content_block_stop
data: {"type":"content_block_stop","index":0}

event: message_delta
data: {"type":"message_delta","delta":{"stop_reason":"end_turn","stop_sequence":null},"usage":{"output_tokens":19}}

event: message_stop
data: {"type":"message_stop"}
```

从头到尾 24 段。每一段叫一个**事件**，读法只有三条：

- **`event:` 开头的一行是事件的名字。** 光看名字就知道这一段是干什么的。
- **`data:` 开头的一行是内容。** 这里放的是一个 JSON。
- **空行表示这个事件说完了。** 没见到空行，就说明它还没到齐。

这套写法就是 **SSE**（Server-Sent Events，服务器推送的事件），是网页标准的一部分，不是大模型专用的。标准里还有几种别的行：断线重连用的 `id:` 和 `retry:`，还有冒号开头的注释。这里用不到，读的时候跳过就行。

<figure class="fig">
<svg viewBox="0 0 480 304" role="img" aria-label="原始文本按空行切成事件，再把事件里的文字拼起来">
<rect x="8.0" y="12.0" width="268.0" height="48.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="18.0" y="32.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">event: content_block_delta</text><text x="18.0" y="51.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--muted)">data: {…"text":"</tspan><tspan style="fill:var(--accent)" font-weight="700">上海</tspan><tspan style="fill:var(--muted)">"}}</tspan></text><rect x="18.0" y="70.0" width="60.0" height="8.0" rx="2" style="fill:var(--ok)"/><text x="86.0" y="79.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok)">空行：这个事件结束</text><line x1="282.0" y1="36.0" x2="322.0" y2="36.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M330.0 36.0 L320.9 40.1 L320.9 31.9 z" style="fill:var(--accent)"/><rect x="336.0" y="18.0" width="62.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="367.0" y="42.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">上海</text><rect x="8.0" y="98.0" width="268.0" height="48.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="18.0" y="118.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">event: content_block_delta</text><text x="18.0" y="137.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--muted)">data: {…"text":"</tspan><tspan style="fill:var(--accent)" font-weight="700">现在</tspan><tspan style="fill:var(--muted)">"}}</tspan></text><rect x="18.0" y="156.0" width="60.0" height="8.0" rx="2" style="fill:var(--ok)"/><text x="86.0" y="165.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok)">空行：这个事件结束</text><line x1="282.0" y1="122.0" x2="322.0" y2="122.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M330.0 122.0 L320.9 126.1 L320.9 117.9 z" style="fill:var(--accent)"/><rect x="336.0" y="104.0" width="62.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="367.0" y="128.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">现在</text><rect x="8.0" y="184.0" width="268.0" height="48.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="18.0" y="204.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">event: content_block_delta</text><text x="18.0" y="223.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--muted)">data: {…"text":"</tspan><tspan style="fill:var(--accent)" font-weight="700">多</tspan><tspan style="fill:var(--muted)">"}}</tspan></text><rect x="18.0" y="242.0" width="60.0" height="8.0" rx="2" style="fill:var(--ok)"/><text x="86.0" y="251.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok)">空行：这个事件结束</text><line x1="282.0" y1="208.0" x2="322.0" y2="208.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M330.0 208.0 L320.9 212.1 L320.9 203.9 z" style="fill:var(--accent)"/><rect x="336.0" y="190.0" width="62.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="367.0" y="214.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">多</text><line x1="367.0" y1="232.0" x2="367.0" y2="264.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M367.0 272.0 L362.9 262.9 L371.1 262.9 z" style="fill:var(--muted)"/><text x="326.0" y="292.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">拼起来：</text><text x="330.0" y="292.0" font-size="18" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent)">上海现在多</text>
</svg>
<figcaption>图 6　左边是连接上流过来的原始文本，每遇到一个绿色的空行，就切出一个事件；右边是从每个事件里取出的文字。</figcaption>
</figure>

再按名字看一遍这 24 个事件各管什么，除了 `content_block_delta`，其余各有一个：

| 事件 | 说的是 |
| --- | --- |
| <code style="white-space:nowrap">message_start</code> | 开始了；输入 254 个 token |
| <code style="white-space:nowrap">content_block_start</code> | 第 0 块内容开始，是文字 |
| <code style="white-space:nowrap">ping</code> | 没有内容，只表示连接还活着 |
| <code style="white-space:nowrap">content_block_delta</code> | 又写了一点，`text` 里就是新的文字；一共 18 个 |
| <code style="white-space:nowrap">content_block_stop</code> | 第 0 块内容结束 |
| <code style="white-space:nowrap">message_delta</code> | 为什么停；一共写了 19 个 token |
| <code style="white-space:nowrap">message_stop</code> | 全部结束 |

真正带文字的只有中间那 18 个 `content_block_delta`。前端要做的事，就是每收到一个，把 `text` 接到屏幕上的文字后面。

有几处和真实的 API 略有出入，或者容易看错：

- 这里一个 token 一个事件，是为了好数。真实的服务不保证这一点，一个事件里可能有好几个 token，所以别拿事件的个数当 token 数。
- `message_delta` 里的 `output_tokens` 是**累计值**。长回答里可能出现好几个 `message_delta`，取最后一个，不要加起来。
- `ping` 的数目不固定，随时可能夹在中间。出错时也会夹进来一个 `event: error`。官方文档还说以后会加新的事件，所以代码遇到不认识的名字要跳过，不能报错。
- `usage` 里的数沿用工具调用那一讲的数法，Claude 自己数出来会不一样。

送这句 56 字节的话，整段报文用了 2,783 字节，约 50 倍，大部分是重复的事件名和花括号。对一句话来说这点流量不算什么，换来的是格式简单：全是文本，用眼睛就能读。

<details class="pause"><summary>停一下：服务器写完最后一行 <code>data: {"type":"message_stop"}</code> 就断线了，漏了后面的空行。按 SSE 的规则，会发生什么？</summary>

这个事件没有等到空行，算没说完。标准规定：流结束时还没凑齐的事件直接丢掉。

屏幕上的文字不受影响，那 18 个 `content_block_delta` 都带着自己的空行，早就处理完了。但程序没有收到 `message_stop`，应该把这次回答当作**中途断开**，而不是正常结束。判断一段回答是否完整，看的是有没有收到结束事件，不是连接有没有关。

</details>

### 流式还有一个用处：不让连接闲着

有些网络设备看到一条连接很久没有数据经过，会把它当成死连接断掉。不开流式时，模型写几分钟，连接上就静默几分钟，写完时可能已经没人接了。开了流式，数据一直在走，偶尔没有新 token，也有 `ping` 顶着。所以 Anthropic 的文档建议，可能超过 10 min 的请求要用流式，或者改用批处理接口。更长的任务怎么等，下一讲专门讲。

### 用什么来收

浏览器自带一个 `EventSource`，专门收 SSE，断了还会自己重连。但它只能发 GET 请求，也加不了请求头，而调模型要用 POST 发一大段 JSON。所以实际用的是 `fetch`，自己读、自己切事件，或者交给官方 SDK。后面会写这段代码。

还有一种常见的做法叫 WebSocket，连上之后两边随时都能说话。模型回答是「我问一次，它说很久」，单向的 SSE 就够了，而且它就是普通的 HTTP，登录、代理这些现成的东西都能照用。OpenAI 的 Responses API 另外提供了 WebSocket 模式，给一个任务里要来回调几十次工具的 Agent 用。

自己搭服务时要留意中间那一层。浏览器通常不直接连模型 API（密钥不能放在网页里），而是连你自己的服务器，由它转发。转发的程序要是默认先攒够一大块再往下送，前面开的流式就白费了。比如 nginx 的 `proxy_buffering` 默认是开的，要对这个接口关掉。

## 换一家：OpenAI 的写法

同一句话，OpenAI 的 Chat Completions 是这样送的（中间省略）：

```text
data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1798423200,"model":"gpt-6.2-sol","choices":[{"index":0,"delta":{"role":"assistant","content":""},"logprobs":null,"finish_reason":null}]}

data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1798423200,"model":"gpt-6.2-sol","choices":[{"index":0,"delta":{"content":"上海"},"logprobs":null,"finish_reason":null}]}

data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1798423200,"model":"gpt-6.2-sol","choices":[{"index":0,"delta":{"content":"现在"},"logprobs":null,"finish_reason":null}]}

data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1798423200,"model":"gpt-6.2-sol","choices":[{"index":0,"delta":{},"logprobs":null,"finish_reason":"stop"}]}

data: [DONE]
```

拆成事件的办法没变：`data:` 后面是内容，空行表示结束。不同的是里面装的东西：

| | Anthropic Messages | OpenAI Chat Completions |
| --- | --- | --- |
| <code style="white-space:nowrap">event:</code> 行 | 有 | 没有 |
| 新的文字在 | `delta.text` | <code>choices[0].<wbr>delta.<wbr>content</code> |
| 为什么停 | `stop_reason` | `finish_reason` |
| 结束的记号 | <code style="white-space:nowrap">message_stop</code> 事件 | `data: [DONE]` |
| 用了多少 token | 自动带 | 要在请求里开 `include_usage` |

（真实的报文里默认还有一个 `obfuscation` 字段，装的是随机字符，用来把各段的长度抹平，防止有人隔着加密、光看每段多长就猜出内容。上面略去了。）

注意 `[DONE]` 不是 JSON，直接拿去解析会报错，要先判断。`include_usage` 写在请求的 `stream_options` 里，打开后，`[DONE]` 之前会多一段只带用量的数据。

OpenAI 现在更推荐 Responses API，它的流又回到了每个事件带类型的写法：文字在 `response.output_text.delta` 里，最后是 `response.completed`。名字各家不同，骨架是一样的：开头报个到，中间一串增量，结尾说清为什么停、用了多少。实验 01 可以切换格式看同一句话的完整报文。

## 网络不管事件的边界

到这里，收流似乎很简单：来一块，解析一块。但这样写出来的程序会时不时丢字、出乱码。

网络那一讲说过，数据在路上被切成一个个包，TCP 只保证字节不丢、不乱序。它不知道哪里是一个事件的结尾，更不知道哪里是一个汉字的结尾。你每次读到的，是「到目前为止到了多少字节」，断在哪里都有可能。

拿前两个带文字的事件来看，一共 242 字节。假设它们分三块到达，而且两刀都切在很不巧的地方：

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="两个事件的字节被切成三块到达">
<text x="8.0" y="31.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">第 1 块</text><rect x="66.0" y="8.0" width="350.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="426.0" y="31.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">115 B</text><text x="76.0" y="31.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">event: … ↵ data: {…"text":"上</text><rect x="308.3" y="14.0" width="30.0" height="24.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="323.3" y="31.0" font-size="13" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">E6</text><rect x="342.3" y="14.0" width="30.0" height="24.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="357.3" y="31.0" font-size="13" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">B5</text><text x="8.0" y="79.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">第 2 块</text><rect x="66.0" y="56.0" width="350.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="426.0" y="79.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">104 B</text><rect x="76.0" y="62.0" width="30.0" height="24.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="91.0" y="79.0" font-size="13" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">B7</text><text x="114.0" y="79.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">"}} ↵ ↵ event: … ↵ data: {…"text_del</text><text x="8.0" y="127.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">第 3 块</text><rect x="66.0" y="104.0" width="350.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="426.0" y="127.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">23 B</text><text x="76.0" y="127.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">ta","text":"现在"}} ↵ ↵</text><rect x="110.0" y="180.0" width="36.0" height="28.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="128.0" y="199.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">E4</text><rect x="150.0" y="180.0" width="36.0" height="28.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="168.0" y="199.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">B8</text><rect x="190.0" y="180.0" width="36.0" height="28.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="208.0" y="199.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">8A</text><rect x="230.0" y="180.0" width="36.0" height="28.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="248.0" y="199.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">E6</text><rect x="270.0" y="180.0" width="36.0" height="28.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="288.0" y="199.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">B5</text><rect x="328.0" y="180.0" width="36.0" height="28.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="346.0" y="199.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">B7</text><text x="168.0" y="170.0" font-size="17" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">上</text><text x="297.0" y="170.0" font-size="17" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">海</text><line x1="317.0" y1="172.0" x2="317.0" y2="218.0" style="stroke:var(--warn);stroke-width:2.5;stroke-dasharray:5 3"/><text x="317.0" y="234.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">第一刀</text>
</svg>
<figcaption>图 7　两个事件一共 242 B，分三块到达（↵ 是换行，… 是省略）。第一刀切在「海」的第 2 个和第 3 个字节之间，第二刀切在 text_delta 这个词中间。</figcaption>
</figure>

看最下面那一排，它把「上海」拆成了字节。Token 那一讲说过，一个汉字在 UTF-8 里是 3 个字节，「海」是 E6 B5 B7。第一刀切在 B5 和 B7 之间，第 1 块末尾只有半个「海」。第二刀切在 `text_delta` 这个词中间，第 2 块末尾是半截 JSON。

### 两种会出错的写法

**写法一：来一块，解析一块。** 第 1 块里的 `data:` 那行只有前半截，`JSON.parse` 报错。第 2 块的开头是上一个事件的尾巴，不以 `data:` 开头，被跳过；后面那行 `data:` 又只有半截，再报一次错。第 3 块整个是尾巴，也被跳过。结果报错 2 次，屏幕上一个字都没有。

**写法二：先把文字攒起来，见到空行再解析，但每一块各自解码。** JSON 的问题解决了，可半个「海」没解决。第 1 块末尾的 E6 B5 凑不成字，解码器只好写一个 �（表示「这里有看不懂的字节」）；第 2 块开头的 B7 单独也不是字，又写一个 �。屏幕上是：

> 上��现在

所以要留住的东西有两样：**没凑齐的字节**，和**没凑齐的事件**。

### 正确的写法

下面这段代码真的能跑：把上面三块字节喂给它，出来的就是「上海」「现在」，没有乱码。它是 JavaScript，`res` 是 `fetch` 拿到的响应，`show` 负责把文字接到屏幕上：

```js
async function readStream(res, show) {
  const reader = res.body.getReader();
  // ①
  const decoder = new TextDecoder();
  // ②
  let buffer = "";
  while (true) {
    // ③
    const { value, done } = await reader.read();
    if (done) break;
    // ④
    buffer += decoder.decode(value, { stream: true });
    let end;
    // ⑤
    while ((end = buffer.indexOf("\n\n")) >= 0) {
      // ⑥
      const block = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      const line = block.split("\n").find((l) => l.startsWith("data:"));
      if (!line) continue;
      // ⑦
      const event = JSON.parse(line.slice(5));
      // ⑧
      if (event.delta?.type === "text_delta") {
        show(event.delta.text);
      }
    }
  }
}
```

圆圈数字标的是它下面的那一步：

- **① 一个解码器用到底。** 它负责把字节变成文字，并且记得住上次剩下的半个字。
- **② 缓冲区。** 放已经变成文字、但还没凑成完整事件的部分。
- **③ 等下一块字节。** 有多少算多少。
- **④ 解码，接到缓冲区后面。** `stream: true` 的意思是「后面还有」，于是末尾的半个字会留在解码器里，不会变成 �。
- **⑤ 缓冲区里有没有空行？** 换行写作 `\n`，连着两个就是空行。有，就说明至少有一个事件到齐了。
- **⑥ 切走这个事件，剩下的留在缓冲区。**
- **⑦ 解析。** 走到这一步，JSON 一定是完整的。
- **⑧ 是文字就显示。** 别的事件里没有 `text_delta`，不用管，跳过。

把三块字节依次喂进去，每次停下来看三个地方：解码器里留着什么，缓冲区里有什么，屏幕上有什么。

<figure class="fig">
<svg viewBox="0 0 480 180" role="img" aria-label="第 1 块处理完之后，解码器、缓冲区和屏幕各有什么">
<text x="8.0" y="27.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">第 1 块之后</text><text x="8.0" y="65.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">解码器里留着</text><rect x="112.0" y="48.0" width="30.0" height="24.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="127.0" y="65.0" font-size="13" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">E6</text><rect x="148.0" y="48.0" width="30.0" height="24.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="163.0" y="65.0" font-size="13" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">B5</text><text x="192.0" y="65.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">半个字，先不交出来</text><text x="8.0" y="108.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">缓冲区</text><rect x="106.0" y="86.0" width="366.0" height="34.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="116.0" y="108.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">event: … ↵ data: {…"text":"上</tspan></text><text x="8.0" y="156.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">屏幕</text><rect x="106.0" y="134.0" width="366.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="116.0" y="158.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">（什么都没有）</text>
</svg>
<figcaption>图 8　第 1 块处理完。没有空行，一个事件都切不出来，屏幕不动。</figcaption>
</figure>

第 1 块：E6 B5 留在解码器里，其余变成文字进了缓冲区。⑤ 找不到空行，回到 ③ 接着等。

<figure class="fig">
<svg viewBox="0 0 480 180" role="img" aria-label="第 2 块处理完之后，解码器、缓冲区和屏幕各有什么">
<text x="8.0" y="27.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">第 2 块之后</text><text x="8.0" y="65.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">解码器里留着</text><text x="112.0" y="65.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">（空）</text><text x="8.0" y="108.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">缓冲区</text><rect x="106.0" y="86.0" width="366.0" height="34.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="116.0" y="108.0" font-size="13" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">event: … ↵ data: {…"text_del</tspan></text><text x="8.0" y="156.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">屏幕</text><rect x="106.0" y="134.0" width="366.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="116.0" y="158.0" font-size="18" text-anchor="start" xml:space="preserve" style="fill:var(--fg)"><tspan style="fill:var(--fg)"></tspan><tspan style="fill:var(--accent)" font-weight="700">上海</tspan></text>
</svg>
<figcaption>图 9　第 2 块处理完。「海」凑齐了，空行也到了，第一个事件切走，屏幕上出现「上海」；后半截留在缓冲区。</figcaption>
</figure>

第 2 块：开头的 B7 和留着的 E6 B5 拼成「海」。空行也到了，第一个事件切走、解析、显示。第二个事件只有前半截，留在缓冲区。

<figure class="fig">
<svg viewBox="0 0 480 180" role="img" aria-label="第 3 块处理完之后，解码器、缓冲区和屏幕各有什么">
<text x="8.0" y="27.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">第 3 块之后</text><text x="8.0" y="65.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">解码器里留着</text><text x="112.0" y="65.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">（空）</text><text x="8.0" y="108.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">缓冲区</text><rect x="106.0" y="86.0" width="366.0" height="34.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="116.0" y="108.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">（空）</text><text x="8.0" y="156.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">屏幕</text><rect x="106.0" y="134.0" width="366.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="116.0" y="158.0" font-size="18" text-anchor="start" xml:space="preserve" style="fill:var(--fg)"><tspan style="fill:var(--fg)">上海</tspan><tspan style="fill:var(--accent)" font-weight="700">现在</tspan></text>
</svg>
<figcaption>图 10　第 3 块处理完。第二个事件也凑齐了，缓冲区清空。</figcaption>
</figure>

第 3 块：后半截接上来，`"text_del` 加 `ta"` 又是完整的 `"text_delta"`，空行也到了，「现在」显示出来。

不管字节怎么切，结果都一样。我们还试了最极端的情况：把整段 2,783 字节的报文一个字节一个字节地喂进去，拼出来的仍然是原来那句话。

为了短，这段代码省了两件事，正式用的时候要补上：

- **报错。** 流的中间来了 `event: error`，它会当成不认识的事件跳过。应该停下来，告诉用户出错了。
- **检查有没有写完。** 循环结束只说明连接关了。没见过 `message_stop`，就是中途断开，屏幕上的话只有半截。

换成 OpenAI 的报文，只要改 ⑦ 和 ⑧ 两处，并在解析之前先判断 `[DONE]`。另外，SSE 标准还允许用 `\r\n` 换行、一个事件写多行 `data:`。这些官方 SDK 和现成的解析库都替你处理了。

<details class="pause"><summary>停一下：⑤ 那里为什么用 <code>while</code>，不用 <code>if</code>？</summary>

因为一块里可能有不止一个完整的事件。假如三块合成一块一起到，缓冲区里就有两个空行。用 `if` 只会切走第一个，第二个要等下一块来了才有机会处理。要是后面再也没有数据，「现在」就永远显示不出来。`while` 会一直切，直到缓冲区里没有空行为止。

</details>

### 这个错误为什么难发现

算一下运气有多「好」。整段报文有 2,783 字节，能下刀的缝有 2,782 处。其中 3 字节的字（汉字、全角标点、℃）有 16 个，每个内部有 2 处缝，共 32 处。假设下刀的位置完全随机，切一刀，切坏一个字的概率是：

$$
\frac{32}{2{,}782} \approx 0.0115 = 1.2\%
$$

如果一次回答随机切 10 刀，至少切坏一个字的概率是 $1 - (1 - 0.0115)^{10} \approx 11\%$。也就是说，写法二大约十次里有九次看不出问题，在自己电脑上试几遍都正常，上线后才有用户说偶尔有乱码。只有英文字母的回答没有多字节的字，更是怎么测都测不出来。实验 02 可以调块的大小，看三种写法各错多少。

半个字还有另一个来源：模型自己。Token 那一讲里，汉字是先拆成 3 个字节、再一步步合并的。不常见的字没能合成一整块，就会占好几个 token，每个只有一两个字节。JSON 的字符串里放不下半个字，所以服务器会等这个字凑齐再发。实验 01 的长句子里有一个「蹦」字，三个 token 合在一个事件里送来，就是这个原因。

## 工具调用：便条也是一截一截到的

图 5 里那张便条，在流里长什么样？它是另一种内容块，类型是 `tool_use`。开头先给工具名，参数是空的。图 5 里 785 ms 就知道要查天气，靠的就是第一段：

```text
event: content_block_start
data: {"type":"content_block_start","index":0,"content_block":{"type":"tool_use","id":"toolu_01","name":"get_weather","input":{}}}

event: content_block_delta
data: {"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":"{\""}}

event: content_block_delta
data: {"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":"city"}}
```

后面几段一样，每段带一截 `partial_json`。把它们按顺序接起来：

<figure class="fig">
<svg viewBox="0 0 480 252" role="img" aria-label="参数一截一截到达，拼到最后才是合法的 JSON">
<text x="8.0" y="18.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">这一截</text><text x="108.0" y="18.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">拼到现在</text><text x="330.0" y="18.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">能解析成 JSON 吗</text><rect x="8.0" y="28.0" width="30.9" height="25.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="15.0" y="45.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">{"</text><text x="108.0" y="45.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)"></tspan><tspan style="fill:var(--accent)" font-weight="700">{"</tspan></text><text x="330.0" y="45.5" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">不能</text><rect x="8.0" y="60.0" width="47.7" height="25.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="15.0" y="77.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">city</text><text x="108.0" y="77.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">{"</tspan><tspan style="fill:var(--accent)" font-weight="700">city</tspan></text><text x="330.0" y="77.5" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">不能</text><rect x="8.0" y="92.0" width="30.9" height="25.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="15.0" y="109.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">":</text><text x="108.0" y="109.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">{"city</tspan><tspan style="fill:var(--accent)" font-weight="700">":</tspan></text><text x="330.0" y="109.5" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">不能</text><rect x="8.0" y="124.0" width="30.9" height="25.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="15.0" y="141.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">␣"</text><text x="108.0" y="141.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">{"city":</tspan><tspan style="fill:var(--accent)" font-weight="700">␣"</tspan></text><text x="330.0" y="141.5" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">不能</text><rect x="8.0" y="156.0" width="42.0" height="25.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="15.0" y="173.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">上海</text><text x="108.0" y="173.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">{"city":␣"</tspan><tspan style="fill:var(--accent)" font-weight="700">上海</tspan></text><text x="330.0" y="173.5" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">不能</text><rect x="8.0" y="188.0" width="30.9" height="25.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="15.0" y="205.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">"}</text><text x="108.0" y="205.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">{"city":␣"上海</tspan><tspan style="fill:var(--accent)" font-weight="700">"}</tspan></text><text x="330.0" y="205.5" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--ok)">能</text><rect x="8.0" y="232.0" width="60.0" height="8.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="241.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">content_block_stop</text><text x="330.0" y="241.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--ok)">现在解析</text>
</svg>
<figcaption>图 11　参数分 6 截到达（␣ 是空格）。前 5 截拼出来的都不是合法的 JSON，等到 content_block_stop 再解析。</figcaption>
</figure>

前 5 截拼出来的都少了点什么：少引号，或者少右花括号，解析会报错。所以规则是：**先只管拼字符串，等 `content_block_stop` 到了，再解析一次。**

```text
event: content_block_stop
data: {"type":"content_block_stop","index":0}

event: message_delta
data: {"type":"message_delta","delta":{"stop_reason":"tool_use","stop_sequence":null},"usage":{"output_tokens":21}}
```

解析成功，也还要看 `stop_reason`。它是 `tool_use`，说明便条写完整了，可以执行。如果是 `max_tokens`，说明写到一半被长度上限截断，参数可能不全，不能拿去执行。

每一段里还有一个 `index`，写着它属于第几块内容。我们这次回复只有一张便条，所以都是 0。如果模型先说一句「我查一下」再写便条，那句话是第 0 块，便条就是第 1 块。按 `index` 分开拼，就不会混。

真实的 Claude 默认会等一个参数的值写完，再把它分成几截一起发出来，所以参数很长时会先停顿一下。工具定义里写上 `eager_input_streaming: true`，就边写边发，代价是不再替你检查 JSON。想在参数只到一半时就显示一部分，要用专门解析「半截 JSON」的库，它会替你补上缺的引号和括号。OpenAI 的写法对应过来，是 `delta.tool_calls` 里一截一截的 `function.arguments`，拼法相同。

## 写到一半的 Markdown

模型常用 Markdown 排版，比如把气温加粗，写成 `**24 ℃**`。前后两对星号是一对括号，都到齐了才算加粗。流到一半的时候，后面那对还没来：

<figure class="fig">
<svg viewBox="0 0 480 154" role="img" aria-label="加粗标记没有闭合之前和之后，页面渲染的结果">
<text x="8.0" y="18.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">收到的文字</text><text x="262.0" y="18.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">页面上看到的</text><rect x="8.0" y="28.0" width="206.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="18.0" y="49.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">气温 </tspan><tspan style="fill:var(--warn)" font-weight="700">**</tspan></text><line x1="220.0" y1="44.0" x2="246.0" y2="44.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M254.0 44.0 L244.9 48.1 L244.9 39.9 z" style="fill:var(--muted)"/><rect x="262.0" y="28.0" width="210.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="272.0" y="50.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--fg)"><tspan style="fill:var(--fg)">气温 </tspan><tspan style="fill:var(--warn)" font-weight="700">**</tspan><tspan style="fill:var(--fg)"></tspan></text><rect x="8.0" y="70.0" width="206.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="18.0" y="91.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">气温 </tspan><tspan style="fill:var(--warn)" font-weight="700">**</tspan><tspan style="fill:var(--fg)">24 ℃</tspan></text><line x1="220.0" y1="86.0" x2="246.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M254.0 86.0 L244.9 90.1 L244.9 81.9 z" style="fill:var(--muted)"/><rect x="262.0" y="70.0" width="210.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="272.0" y="92.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--fg)"><tspan style="fill:var(--fg)">气温 </tspan><tspan style="fill:var(--warn)" font-weight="700">**</tspan><tspan style="fill:var(--fg)">24 ℃</tspan></text><rect x="8.0" y="112.0" width="206.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="18.0" y="133.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)"><tspan style="fill:var(--fg)">气温 </tspan><tspan style="fill:var(--fg)" font-weight="700">**</tspan><tspan style="fill:var(--fg)">24 ℃</tspan><tspan style="fill:var(--fg)" font-weight="700">**</tspan></text><line x1="220.0" y1="128.0" x2="246.0" y2="128.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M254.0 128.0 L244.9 132.1 L244.9 123.9 z" style="fill:var(--muted)"/><rect x="262.0" y="112.0" width="210.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="272.0" y="134.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--fg)"><tspan style="fill:var(--fg)">气温 </tspan><tspan style="fill:var(--fg)" font-weight="700">24 ℃</tspan></text>
</svg>
<figcaption>图 12　同一段加粗文字的三个时刻。前两行里两个星号被当成普通字符显示出来；最后两个星号一到，它们突然消失，字变粗。</figcaption>
</figure>

看前两行：页面先老老实实显示两个星号，等后面那对一到，星号突然消失，字变粗，后面的文字跟着往左挪。代码块更明显：开头的三个反引号到了、结尾的没到，后面所有内容都会被当成代码。

常用的办法有两个，可以一起用：

- **先替它补上。** 渲染之前检查有没有没闭合的记号，临时补一个结尾，真的到了再换掉。
- **少画几次。** 屏幕一般每秒刷新 60 次，两次刷新之间到了好几个事件，就合起来只渲染一次；前面已经写完的段落不再重画。

## 点了「停止」之后

用户看到一半，觉得够了，点了停止。前端用 `AbortController`（浏览器自带的中断开关）掐断请求，连接关闭。但服务器不会立刻知道，这段时间它还在写。

拿我们的句子算。用户在 920 ms 点停止，假设服务器 200 ms 之后才发现连接断了。

- 已经显示的：$(920 - 500) \div 50 = 8.4$，也就是第 1 个之后又到了 8 个，一共 9 个。屏幕停在「上海现在多云，气温 24」。
- 服务器写了的：它停在 $920 + 200 = 1{,}120$ ms，$(1{,}120 - 500) \div 50 = 12.4$，一共 13 个。

<figure class="fig">
<svg viewBox="0 0 480 116" role="img" aria-label="点停止之后，已显示、白写和没写的 token">
<rect x="10.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="20.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">1</text><rect x="34.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="44.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">2</text><rect x="58.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="68.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">3</text><rect x="82.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="92.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">4</text><rect x="106.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="116.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">5</text><rect x="130.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="140.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">6</text><rect x="154.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="164.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">7</text><rect x="178.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="188.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">8</text><rect x="202.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--accent)"/><text x="212.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">9</text><rect x="226.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--warn)"/><text x="236.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">10</text><rect x="250.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--warn)"/><text x="260.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">11</text><rect x="274.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--warn)"/><text x="284.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">12</text><rect x="298.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:var(--warn)"/><text x="308.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--paper)">13</text><rect x="322.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:3 3"/><text x="332.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--muted)">14</text><rect x="346.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:3 3"/><text x="356.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--muted)">15</text><rect x="370.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:3 3"/><text x="380.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--muted)">16</text><rect x="394.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:3 3"/><text x="404.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--muted)">17</text><rect x="418.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:3 3"/><text x="428.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--muted)">18</text><rect x="442.0" y="44.0" width="21.0" height="30.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:3 3"/><text x="452.5" y="64" font-size="13" text-anchor="middle" style="fill:var(--muted)">19</text><text x="116.5" y="32.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">已经显示 9 个</text><text x="272.5" y="32.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">白写 4 个</text><text x="392.5" y="32.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">没写 6 个</text><line x1="224.5" y1="40.0" x2="224.5" y2="88.0" style="stroke:var(--fg);stroke-width:2"/><line x1="320.5" y1="40.0" x2="320.5" y2="88.0" style="stroke:var(--fg);stroke-width:2"/><text x="228.5" y="106.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--fg)">920 ms 点停止</text><text x="294.5" y="106.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">1,120 ms 服务器停下</text>
</svg>
<figcaption>图 13　19 个 token 按次序排开。点停止到服务器停下隔了 200 ms，橙色这几个写了，但你没看到。</figcaption>
</figure>

19 个里，你看到 9 个，白写 4 个，真正省下的是没写的 6 个。输入的 254 个 token 在写第 1 个字之前就读完了，取消也省不回来。

**白写的那几个要不要付钱，各家不一样，而且不一定写在文档里。** OpenAI 的文档说，普通的请求要取消，断开连接就行，那一页没有写费用怎么算。OpenRouter（一个转接多家模型的服务）的文档把上游分成两类：一类断开后立即停止生成和计费；另一类不理会断开，会把整段写完，按全部输出收费。它 2026 年 12 月的名单里，OpenAI 和 Anthropic 在前一类，Google 和 AWS Bedrock 在后一类。这只说明经它转接时的情况。用哪家，先查哪家的说明，或者自己取消一次，去账单里对。

还有一个容易漏的地方：用量写在结尾的 `message_delta` 里，中途断开就收不到了。要记账，得自己数已经收到了多少。

<details class="pause"><summary>停一下：用户在 600 ms 就点了停止，服务器还是 200 ms 后发现。看到几个，白写几个，省下几个？</summary>

看到的：$(600 - 500) \div 50 = 2$，第 1 个之后又到 2 个，一共 3 个，「上海现在多」。

服务器停在 800 ms：$(800 - 500) \div 50 = 6$，一共写了 7 个。白写 $7 - 3 = 4$ 个，省下 $19 - 7 = 12$ 个。

白写的还是 4 个，因为只要后面还没写完，它就只由「发现得多晚」决定：$200 \div 50 = 4$。停得早，省下的才多。

</details>

## 实验里讲了什么

0. **流式与非流式**：拖排队时间、输入和输出长度、读和写的速度，看两条时间线的第一个字各在什么时候到；默认就是正文的例子，也可以一键换成长回答、长问题，或者 RTX 4090 跑 Llama-3-8B 的估算值。
1. **SSE 报文**：一个事件一个事件地真实推送，左边是原始文本，右边是切出的事件和拼出的回答；可切换 Anthropic / OpenAI 两种格式，换成更长的句子。
2. **网络不按事件切块**：同一段流按随机字节边界切开，三种写法都真实执行，看报错和乱码各从哪来。
3. **流里的工具调用**：`input_json_delta` 一截一截到达，每一步都真的解析一次。
4. **体感**：调 TTFT、写的速度和阅读速度，一段 315 字的话真的按这个速度打出来，看读者什么时候要停下来等。
5. **中途取消**：写到一半点停止，看显示了多少、白写了多少、省下多少；可以照正文的时刻自动停。
6. **慢动作拼接**：图 7 到图 10 的交互版。自己拖两刀的位置，一块一块喂进去，看解码器、缓冲区和屏幕。
7. **Agent 的第一个字**：图 5 的交互版。改工具耗时和调用次数，看有没有「正在查天气…」差多少。

## 和前后两讲的关系

上一讲《沙箱》管的是 Agent 碰得到什么，这一讲管的是你看得见什么。Agent 做事一步接一步，每一步都要等。不让人对着空白干等，办法是模型写出一点就送来一点，知道要调哪个工具就先说一声。MCP 那一讲的 Streamable HTTP 传输里，服务器也可以用 `text/event-stream` 回话，这里讲的读法和拼法在那边同样适用。

下一讲《工具要跑二十分钟，谁来等》讲连接根本留不住的情形：先拿一个任务编号，过后再凭编号取结果。再往后的《Trace 与 Eval》讲怎么看清一个 Agent 到底干了什么、干得好不好，这一讲的流已经带着它要的大部分原料：第一个 token 什么时候到、调了哪个工具、参数是什么、为什么停、用了多少 token。

## 延伸阅读

- Anthropic，[Streaming messages](https://platform.claude.com/docs/en/build-with-claude/streaming)（事件的顺序和字段、累计用量、错误事件）与 [Fine-grained tool streaming](https://platform.claude.com/docs/en/agents-and-tools/tool-use/fine-grained-tool-streaming)（参数怎么分截到达、怎么拼）。
- OpenAI，[Streaming API responses](https://developers.openai.com/api/docs/guides/streaming-responses)（Responses API 与 Chat Completions 两种流）与 [Background mode](https://developers.openai.com/api/docs/guides/background)（怎么取消）。
- WHATWG，[HTML Standard: Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html)。SSE 的标准原文，规定了怎么按行读、什么时候算一个事件。
- MDN，[TextDecoder.decode()](https://developer.mozilla.org/en-US/docs/Web/API/TextDecoder/decode)（`stream` 选项）。
- OpenRouter，[Streaming](https://openrouter.ai/docs/api/reference/streaming)（取消之后哪些上游会停止计费）。
- Q. H. Wang 等，[*Preliminary study on reading speed test with IReST for normally-sighted young Chinese readers*](https://pubmed.ncbi.nlm.nih.gov/29429297/)（2018）。每分钟 295 个字的出处，测的是朗读。
