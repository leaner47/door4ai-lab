---
title: "实时语音对话：它怎么知道你说完了，又怎么在你插话时停下来"
description: "说话没有「发送」键。用一句带两次停顿的话「我想订……一张去……上海的票」从头走到尾：怎么看出有没有人在说，静多久算说完，为什么没有一个数能两头都好，怎样改看内容；从说完到出声的 1,200 ms 是怎么加出来的，能省到多少；插话时历史该留到哪个字，它怎么不被自己的声音打断，「嗯」为什么不算插话，以及边听边说的双工模型。六个实验，可以用麦克风。"
pubDate: 2026-12-28
tags: ["Agent", "语音", "VAD", "实时对话"]
lab: /labs/realtime-voice/
series: ai-mastery
order: 127
---

<!-- 本文由 labs-src/realtime-voice/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

打字聊天有一个「发送」键，按下去，模型才开始答。说话没有这个键：声音一直流进来，程序要自己判断该不该接话。接早了是抢话，接晚了是冷场。

助手开口以后，麻烦还没完。你随时可能插一句，它得立刻停下，还要记住你听到了哪里；它自己的声音也会从麦克风传回来，不能把它当成是你在说话。

这些事大多不靠大模型，靠的是它外面的几个小机关。这一讲把它们一个一个拆开，最后看另一条路：让一个模型同时听、同时说，不再分「该你了」「该我了」。

整讲用同一句话。你对着一个订票助手说：

> 我想订……一张去……上海的票

中间停了两次，因为要想一下。图里的颜色从头到尾不变：蓝色是你的声音，绿色是助手，灰色是静音和等待，橙色是出错。文中的耗时、停顿和回声都是为了好算而取的示意数，引用来的数字会写明出处。

## 第一步：声音一格一格流进来

《模型是怎么听的》那一讲说过，声音在电脑里是一长串数，记的是气压的起伏。语音程序常用的采样率是 16,000 Hz，每秒 16,000 个数，每个数占 2 字节。

程序不会等你说完再拿到一整段录音，它手里的声音一直在变长。常见的做法是每 20 ms 切下来一小段，看一眼，再等下一段。我们把这一小段叫**一格**。一格里有多少个数？20 ms 是 0.02 s：

$$
\begin{aligned}
16{,}000 \times 0.02 &= 320\ \text{个数} \\
320 \times 2 &= 640\ \text{字节}
\end{aligned}
$$

把那句话按格画出来：

<figure class="fig">
<svg viewBox="0 0 480 152" role="img" aria-label="一句带两次停顿的话，每 20 ms 的响度">
<line x1="15.5" y1="52.6" x2="15.5" y2="95.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="18.6" y1="45.5" x2="18.6" y2="102.5" style="stroke:var(--accent);stroke-width:2.3"/><line x1="21.7" y1="39.9" x2="21.7" y2="108.1" style="stroke:var(--accent);stroke-width:2.3"/><line x1="24.8" y1="35.6" x2="24.8" y2="112.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="27.8" y1="32.7" x2="27.8" y2="115.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="30.9" y1="33.0" x2="30.9" y2="115.0" style="stroke:var(--accent);stroke-width:2.3"/><line x1="34.0" y1="36.6" x2="34.0" y2="111.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="37.1" y1="41.2" x2="37.1" y2="106.8" style="stroke:var(--accent);stroke-width:2.3"/><line x1="40.1" y1="48.6" x2="40.1" y2="99.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="43.2" y1="56.6" x2="43.2" y2="91.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="46.3" y1="49.7" x2="46.3" y2="98.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="49.4" y1="41.3" x2="49.4" y2="106.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="52.4" y1="35.2" x2="52.4" y2="112.8" style="stroke:var(--accent);stroke-width:2.3"/><line x1="55.5" y1="31.7" x2="55.5" y2="116.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="58.6" y1="28.7" x2="58.6" y2="119.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="61.7" y1="28.0" x2="61.7" y2="120.0" style="stroke:var(--accent);stroke-width:2.3"/><line x1="64.7" y1="30.7" x2="64.7" y2="117.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="67.8" y1="36.7" x2="67.8" y2="111.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="70.9" y1="47.6" x2="70.9" y2="100.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="74.0" y1="53.8" x2="74.0" y2="94.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="77.0" y1="54.3" x2="77.0" y2="93.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="80.1" y1="46.8" x2="80.1" y2="101.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="83.2" y1="40.2" x2="83.2" y2="107.8" style="stroke:var(--accent);stroke-width:2.3"/><line x1="86.3" y1="35.9" x2="86.3" y2="112.1" style="stroke:var(--accent);stroke-width:2.3"/><line x1="89.3" y1="33.7" x2="89.3" y2="114.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="92.4" y1="34.8" x2="92.4" y2="113.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="95.5" y1="41.6" x2="95.5" y2="106.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="98.6" y1="41.3" x2="98.6" y2="106.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="101.6" y1="48.0" x2="101.6" y2="100.0" style="stroke:var(--accent);stroke-width:2.3"/><line x1="104.7" y1="59.5" x2="104.7" y2="88.5" style="stroke:var(--accent);stroke-width:2.3"/><line x1="107.8" y1="73.3" x2="107.8" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="110.9" y1="73.3" x2="110.9" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="113.9" y1="73.3" x2="113.9" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="117.0" y1="73.3" x2="117.0" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="120.1" y1="73.3" x2="120.1" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="123.2" y1="73.3" x2="123.2" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="126.2" y1="73.3" x2="126.2" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="129.3" y1="73.3" x2="129.3" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="132.4" y1="73.4" x2="132.4" y2="74.6" style="stroke:var(--muted);stroke-width:2.3"/><line x1="135.5" y1="52.4" x2="135.5" y2="95.6" style="stroke:var(--accent);stroke-width:2.3"/><line x1="138.5" y1="41.1" x2="138.5" y2="106.9" style="stroke:var(--accent);stroke-width:2.3"/><line x1="141.6" y1="33.3" x2="141.6" y2="114.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="144.7" y1="29.2" x2="144.7" y2="118.8" style="stroke:var(--accent);stroke-width:2.3"/><line x1="147.8" y1="29.3" x2="147.8" y2="118.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="150.8" y1="34.3" x2="150.8" y2="113.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="153.9" y1="43.5" x2="153.9" y2="104.5" style="stroke:var(--accent);stroke-width:2.3"/><line x1="157.0" y1="50.0" x2="157.0" y2="98.0" style="stroke:var(--accent);stroke-width:2.3"/><line x1="160.1" y1="54.2" x2="160.1" y2="93.8" style="stroke:var(--accent);stroke-width:2.3"/><line x1="163.1" y1="46.1" x2="163.1" y2="101.9" style="stroke:var(--accent);stroke-width:2.3"/><line x1="166.2" y1="40.1" x2="166.2" y2="107.9" style="stroke:var(--accent);stroke-width:2.3"/><line x1="169.3" y1="35.8" x2="169.3" y2="112.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="172.4" y1="35.5" x2="172.4" y2="112.5" style="stroke:var(--accent);stroke-width:2.3"/><line x1="175.4" y1="37.3" x2="175.4" y2="110.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="178.5" y1="42.1" x2="178.5" y2="105.9" style="stroke:var(--accent);stroke-width:2.3"/><line x1="181.6" y1="49.8" x2="181.6" y2="98.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="184.7" y1="58.3" x2="184.7" y2="89.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="187.7" y1="52.5" x2="187.7" y2="95.5" style="stroke:var(--accent);stroke-width:2.3"/><line x1="190.8" y1="44.9" x2="190.8" y2="103.1" style="stroke:var(--accent);stroke-width:2.3"/><line x1="193.9" y1="39.4" x2="193.9" y2="108.6" style="stroke:var(--accent);stroke-width:2.3"/><line x1="197.0" y1="37.0" x2="197.0" y2="111.0" style="stroke:var(--accent);stroke-width:2.3"/><line x1="200.0" y1="38.6" x2="200.0" y2="109.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="203.1" y1="46.1" x2="203.1" y2="101.9" style="stroke:var(--accent);stroke-width:2.3"/><line x1="206.2" y1="47.8" x2="206.2" y2="100.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="209.3" y1="59.0" x2="209.3" y2="89.0" style="stroke:var(--accent);stroke-width:2.3"/><line x1="212.3" y1="73.3" x2="212.3" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="215.4" y1="73.3" x2="215.4" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="218.5" y1="73.3" x2="218.5" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="221.6" y1="73.3" x2="221.6" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="224.6" y1="73.3" x2="224.6" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="227.7" y1="73.3" x2="227.7" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="230.8" y1="73.3" x2="230.8" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="233.9" y1="73.3" x2="233.9" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="236.9" y1="73.3" x2="236.9" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="240.0" y1="73.3" x2="240.0" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="243.1" y1="73.3" x2="243.1" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="246.1" y1="73.4" x2="246.1" y2="74.6" style="stroke:var(--muted);stroke-width:2.3"/><line x1="249.2" y1="73.3" x2="249.2" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="252.3" y1="73.3" x2="252.3" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="255.4" y1="73.3" x2="255.4" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="258.4" y1="73.3" x2="258.4" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="261.5" y1="73.3" x2="261.5" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="264.6" y1="73.3" x2="264.6" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="267.7" y1="73.3" x2="267.7" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="270.7" y1="73.4" x2="270.7" y2="74.6" style="stroke:var(--muted);stroke-width:2.3"/><line x1="273.8" y1="73.3" x2="273.8" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="276.9" y1="50.5" x2="276.9" y2="97.5" style="stroke:var(--accent);stroke-width:2.3"/><line x1="280.0" y1="39.8" x2="280.0" y2="108.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="283.0" y1="33.4" x2="283.0" y2="114.6" style="stroke:var(--accent);stroke-width:2.3"/><line x1="286.1" y1="30.5" x2="286.1" y2="117.5" style="stroke:var(--accent);stroke-width:2.3"/><line x1="289.2" y1="30.3" x2="289.2" y2="117.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="292.3" y1="33.7" x2="292.3" y2="114.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="295.3" y1="39.2" x2="295.3" y2="108.8" style="stroke:var(--accent);stroke-width:2.3"/><line x1="298.4" y1="47.5" x2="298.4" y2="100.5" style="stroke:var(--accent);stroke-width:2.3"/><line x1="301.5" y1="56.4" x2="301.5" y2="91.6" style="stroke:var(--accent);stroke-width:2.3"/><line x1="304.6" y1="51.3" x2="304.6" y2="96.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="307.6" y1="42.9" x2="307.6" y2="105.1" style="stroke:var(--accent);stroke-width:2.3"/><line x1="310.7" y1="37.9" x2="310.7" y2="110.1" style="stroke:var(--accent);stroke-width:2.3"/><line x1="313.8" y1="35.4" x2="313.8" y2="112.6" style="stroke:var(--accent);stroke-width:2.3"/><line x1="316.9" y1="35.8" x2="316.9" y2="112.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="319.9" y1="37.7" x2="319.9" y2="110.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="323.0" y1="43.1" x2="323.0" y2="104.9" style="stroke:var(--accent);stroke-width:2.3"/><line x1="326.1" y1="51.3" x2="326.1" y2="96.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="329.2" y1="60.4" x2="329.2" y2="87.6" style="stroke:var(--accent);stroke-width:2.3"/><line x1="332.2" y1="56.3" x2="332.2" y2="91.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="335.3" y1="51.3" x2="335.3" y2="96.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="338.4" y1="48.0" x2="338.4" y2="100.0" style="stroke:var(--accent);stroke-width:2.3"/><line x1="341.5" y1="46.4" x2="341.5" y2="101.6" style="stroke:var(--accent);stroke-width:2.3"/><line x1="344.5" y1="47.0" x2="344.5" y2="101.0" style="stroke:var(--accent);stroke-width:2.3"/><line x1="347.6" y1="49.2" x2="347.6" y2="98.8" style="stroke:var(--accent);stroke-width:2.3"/><line x1="350.7" y1="53.6" x2="350.7" y2="94.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="353.8" y1="59.7" x2="353.8" y2="88.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="356.8" y1="63.1" x2="356.8" y2="84.9" style="stroke:var(--accent);stroke-width:2.3"/><line x1="359.9" y1="59.8" x2="359.9" y2="88.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="363.0" y1="58.8" x2="363.0" y2="89.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="366.1" y1="54.8" x2="366.1" y2="93.2" style="stroke:var(--accent);stroke-width:2.3"/><line x1="369.1" y1="53.9" x2="369.1" y2="94.1" style="stroke:var(--accent);stroke-width:2.3"/><line x1="372.2" y1="54.6" x2="372.2" y2="93.4" style="stroke:var(--accent);stroke-width:2.3"/><line x1="375.3" y1="57.1" x2="375.3" y2="90.9" style="stroke:var(--accent);stroke-width:2.3"/><line x1="378.4" y1="62.3" x2="378.4" y2="85.7" style="stroke:var(--accent);stroke-width:2.3"/><line x1="381.4" y1="64.7" x2="381.4" y2="83.3" style="stroke:var(--accent);stroke-width:2.3"/><line x1="384.5" y1="73.3" x2="384.5" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="387.6" y1="73.3" x2="387.6" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="390.7" y1="73.3" x2="390.7" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="393.7" y1="73.3" x2="393.7" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="396.8" y1="73.3" x2="396.8" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="399.9" y1="73.3" x2="399.9" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="403.0" y1="73.3" x2="403.0" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="406.0" y1="73.3" x2="406.0" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="409.1" y1="73.3" x2="409.1" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="412.2" y1="73.3" x2="412.2" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="415.3" y1="73.3" x2="415.3" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="418.3" y1="73.3" x2="418.3" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="421.4" y1="73.3" x2="421.4" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="424.5" y1="73.3" x2="424.5" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="427.6" y1="73.3" x2="427.6" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="430.6" y1="73.3" x2="430.6" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="433.7" y1="73.3" x2="433.7" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="436.8" y1="73.3" x2="436.8" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="439.9" y1="73.3" x2="439.9" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="442.9" y1="73.3" x2="442.9" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="446.0" y1="73.3" x2="446.0" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="449.1" y1="73.4" x2="449.1" y2="74.6" style="stroke:var(--muted);stroke-width:2.3"/><line x1="452.2" y1="73.3" x2="452.2" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="455.2" y1="73.3" x2="455.2" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><line x1="458.3" y1="73.3" x2="458.3" y2="74.7" style="stroke:var(--muted);stroke-width:2.3"/><text x="60.1" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">我想订</text><text x="60.1" y="142.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">说 600</text><text x="172.4" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">一张去</text><text x="172.4" y="142.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">说 500</text><text x="329.2" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">上海的票</text><text x="329.2" y="142.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">说 700</text><text x="120.1" y="142.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">停 180</text><text x="243.1" y="142.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">停 420</text><line x1="383.0" y1="30.0" x2="383.0" y2="122.0" style="stroke:var(--fg);stroke-width:1.6;stroke-dasharray:4 3"/><text x="389.0" y="40.0" font-size="14" text-anchor="start" style="fill:var(--fg)">说完了</text>
</svg>
<figcaption>图 1　贯穿整讲的一句话，时间单位是 ms。每条竖线是一格（20 ms），越长越响。中间停了两次，说完是在 2,400 ms。</figcaption>
</figure>

你先说 600 ms，停 180 ms，再说 500 ms，停 420 ms，最后说 700 ms。加起来：

$$
\begin{aligned}
&600 + 180 + 500 + 420 + 700 \\
&= 2{,}400\ \text{ms}
\end{aligned}
$$

人看图 1，一眼就知道 2,400 ms 说完了。程序看不到右边：它走到哪一格，就只知道那一格和它左边的。走到 700 ms 时它看到的是一片安静，和真的说完时一模一样。这一讲前半部分的困难都从这里来。

## 第二步：这一格里有没有人在说

最简单的办法是看这一格响不响。

声音的数有正有负，直接平均会抵消成接近 0。所以先把每个数平方，负数也变成正的；再求平均；最后开方，回到原来的单位。这个数叫**均方根**，下面就叫它**响度**。

一格有 320 个数，手算太多，每种声音各取 4 个。没人说话时，数很小，只是一点底噪：

$$
\begin{aligned}
&\sqrt{\frac{0.01^2 + 0.02^2 + 0.01^2 + 0^2}{4}} \\
&= \sqrt{\frac{0.0006}{4}} = 0.012
\end{aligned}
$$

有人说话时：

$$
\begin{aligned}
&\sqrt{\frac{0.3^2 + 0.5^2 + 0.4^2 + 0.2^2}{4}} \\
&= \sqrt{\frac{0.54}{4}} = 0.367
\end{aligned}
$$

定一个门槛，比如 0.05。超过它，这一格就算「有声」，否则算「安静」。判断「这一格有没有人在说」，行话叫 **VAD**（voice activity detection）。拿响度和门槛比，是最简单的一种。

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="三格声音各取四个数，算出的响度和门槛比较">
<text x="80.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">没人说话</text><line x1="14.0" y1="82.0" x2="146.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="32.0" y1="82.0" x2="32.0" y2="81.4" style="stroke:var(--muted);stroke-width:5"/><circle cx="32.0" cy="81.4" r="3.5" style="fill:var(--muted)"/><text x="32.0" y="72.4" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.01</text><line x1="64.0" y1="82.0" x2="64.0" y2="83.1" style="stroke:var(--muted);stroke-width:5"/><circle cx="64.0" cy="83.1" r="3.5" style="fill:var(--muted)"/><text x="64.0" y="101.1" font-size="13" text-anchor="middle" style="fill:var(--muted)">−0.02</text><line x1="96.0" y1="82.0" x2="96.0" y2="81.4" style="stroke:var(--muted);stroke-width:5"/><circle cx="96.0" cy="81.4" r="3.5" style="fill:var(--muted)"/><text x="96.0" y="72.4" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.01</text><line x1="128.0" y1="82.0" x2="128.0" y2="82.0" style="stroke:var(--muted);stroke-width:5"/><circle cx="128.0" cy="82.0" r="3.5" style="fill:var(--muted)"/><text x="128.0" y="100.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="14.0" y1="244.0" x2="146.0" y2="244.0" style="stroke:var(--line);stroke-width:1.5"/><rect x="60.0" y="241.6" width="40.0" height="2.4" rx="2" style="fill:var(--muted)"/><text x="80.0" y="226.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">0.012</text><text x="236.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">在说话</text><line x1="170.0" y1="82.0" x2="302.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="188.0" y1="82.0" x2="188.0" y2="65.2" style="stroke:var(--accent);stroke-width:5"/><circle cx="188.0" cy="65.2" r="3.5" style="fill:var(--accent)"/><text x="188.0" y="56.2" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.3</text><line x1="220.0" y1="82.0" x2="220.0" y2="110.0" style="stroke:var(--accent);stroke-width:5"/><circle cx="220.0" cy="110.0" r="3.5" style="fill:var(--accent)"/><text x="220.0" y="128.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">−0.5</text><line x1="252.0" y1="82.0" x2="252.0" y2="59.6" style="stroke:var(--accent);stroke-width:5"/><circle cx="252.0" cy="59.6" r="3.5" style="fill:var(--accent)"/><text x="252.0" y="50.6" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.4</text><line x1="284.0" y1="82.0" x2="284.0" y2="93.2" style="stroke:var(--accent);stroke-width:5"/><circle cx="284.0" cy="93.2" r="3.5" style="fill:var(--accent)"/><text x="284.0" y="111.2" font-size="13" text-anchor="middle" style="fill:var(--muted)">−0.2</text><line x1="170.0" y1="244.0" x2="302.0" y2="244.0" style="stroke:var(--line);stroke-width:1.5"/><rect x="216.0" y="170.5" width="40.0" height="73.5" rx="2" style="fill:var(--accent)"/><text x="236.0" y="162.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">0.367</text><text x="392.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">敲键盘</text><line x1="326.0" y1="82.0" x2="458.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="344.0" y1="82.0" x2="344.0" y2="82.0" style="stroke:var(--warn);stroke-width:5"/><circle cx="344.0" cy="82.0" r="3.5" style="fill:var(--warn)"/><text x="344.0" y="100.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="376.0" y1="82.0" x2="376.0" y2="48.4" style="stroke:var(--warn);stroke-width:5"/><circle cx="376.0" cy="48.4" r="3.5" style="fill:var(--warn)"/><text x="376.0" y="39.4" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.6</text><line x1="408.0" y1="82.0" x2="408.0" y2="98.8" style="stroke:var(--warn);stroke-width:5"/><circle cx="408.0" cy="98.8" r="3.5" style="fill:var(--warn)"/><text x="408.0" y="116.8" font-size="13" text-anchor="middle" style="fill:var(--muted)">−0.3</text><line x1="440.0" y1="82.0" x2="440.0" y2="76.4" style="stroke:var(--warn);stroke-width:5"/><circle cx="440.0" cy="76.4" r="3.5" style="fill:var(--warn)"/><text x="440.0" y="67.4" font-size="13" text-anchor="middle" style="fill:var(--muted)">0.1</text><line x1="326.0" y1="244.0" x2="458.0" y2="244.0" style="stroke:var(--line);stroke-width:1.5"/><rect x="372.0" y="176.2" width="40.0" height="67.8" rx="2" style="fill:var(--warn)"/><text x="392.0" y="168.2" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">0.339</text><line x1="8.0" y1="234.0" x2="470.0" y2="234.0" style="stroke:var(--fg);stroke-width:1.5;stroke-dasharray:5 4"/><text x="472.0" y="264.0" font-size="14" text-anchor="end" style="fill:var(--fg)">虚线：门槛 0.05</text>
</svg>
<figcaption>图 2　上排是一格里的数（只画 4 个），下排是算出来的响度。中间和右边都过了门槛：光看响度，分不出人声和键盘声。</figcaption>
</figure>

看右边那一组。旁边有人敲了一下键盘，响度是 0.339，也过了门槛。键盘声不是人声，光看响度分不出来。补救的办法有两个，通常一起用：

1. **要连着响几格才算开口。** 敲一下键盘只有一两格，人说一个字有十格左右。我们定成连响 3 格，也就是 60 ms。
2. **换一个会认人声的小模型。** 它读进一小段声音，给出「这是人声」的概率，从 0 到 1，门槛就设在这个概率上。开源的 Silero VAD 是这一类，它的说明里写，处理一段 30 ms 的声音，一个 CPU 线程用不到 1 ms。

第一个办法有个小代价：等连响 3 格、确认你开口的时候，开头那 60 ms 已经过去了。很多字的开头又是轻轻的一下，可能连门槛都没过。所以程序会一直留着最近的一小段声音，确认开口后往回多取一截，比如 300 ms，免得「我想订」只剩下「想订」。

## 第三步：静多久算说完

有了每一格的「有声」或「安静」，就可以数数了。拿一个计数器，记「已经静了多久」：遇到安静的一格加 20 ms，又听到你说话就归零。计数器满了某个数，就认定你说完了。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="静音计数随时间的变化，和三条门槛的交点">
<rect x="14.0" y="8.0" width="92.2" height="24.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="60.1" y="25.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">我想订</text><rect x="133.9" y="8.0" width="76.9" height="24.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="172.4" y="25.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">一张去</text><rect x="275.4" y="8.0" width="107.6" height="24.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="329.2" y="25.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">上海的票</text><line x1="14.0" y1="206.0" x2="468.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="14.0" y1="177.0" x2="468.0" y2="177.0" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4"/><text x="16.0" y="172.0" font-size="14" text-anchor="start" style="fill:var(--muted)">100 ms</text><line x1="14.0" y1="119.0" x2="468.0" y2="119.0" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4"/><text x="16.0" y="114.0" font-size="14" text-anchor="start" style="fill:var(--muted)">300 ms</text><line x1="14.0" y1="61.0" x2="468.0" y2="61.0" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4"/><text x="16.0" y="56.0" font-size="14" text-anchor="start" style="fill:var(--muted)">500 ms</text><polyline points="14.0,206.0 17.1,206.0 20.1,206.0 23.2,206.0 26.3,206.0 29.4,206.0 32.4,206.0 35.5,206.0 38.6,206.0 41.7,206.0 44.7,206.0 47.8,206.0 50.9,206.0 54.0,206.0 57.0,206.0 60.1,206.0 63.2,206.0 66.3,206.0 69.3,206.0 72.4,206.0 75.5,206.0 78.6,206.0 81.6,206.0 84.7,206.0 87.8,206.0 90.9,206.0 93.9,206.0 97.0,206.0 100.1,206.0 103.2,206.0 106.2,206.0 109.3,200.2 112.4,194.4 115.5,188.6 118.5,182.8 121.6,177.0 124.7,171.2 127.8,165.4 130.8,159.6 133.9,153.8 137.0,206.0 140.1,206.0 143.1,206.0 146.2,206.0 149.3,206.0 152.4,206.0 155.4,206.0 158.5,206.0 161.6,206.0 164.7,206.0 167.7,206.0 170.8,206.0 173.9,206.0 177.0,206.0 180.0,206.0 183.1,206.0 186.2,206.0 189.3,206.0 192.3,206.0 195.4,206.0 198.5,206.0 201.6,206.0 204.6,206.0 207.7,206.0 210.8,206.0 213.9,200.2 216.9,194.4 220.0,188.6 223.1,182.8 226.2,177.0 229.2,171.2 232.3,165.4 235.4,159.6 238.5,153.8 241.5,148.0 244.6,142.2 247.7,136.4 250.8,130.6 253.8,124.8 256.9,119.0 260.0,113.2 263.1,107.4 266.1,101.6 269.2,95.8 272.3,90.0 275.4,84.2 278.4,206.0 281.5,206.0 284.6,206.0 287.7,206.0 290.7,206.0 293.8,206.0 296.9,206.0 300.0,206.0 303.0,206.0 306.1,206.0 309.2,206.0 312.3,206.0 315.3,206.0 318.4,206.0 321.5,206.0 324.6,206.0 327.6,206.0 330.7,206.0 333.8,206.0 336.9,206.0 339.9,206.0 343.0,206.0 346.1,206.0 349.2,206.0 352.2,206.0 355.3,206.0 358.4,206.0 361.5,206.0 364.5,206.0 367.6,206.0 370.7,206.0 373.8,206.0 376.8,206.0 379.9,206.0 383.0,206.0 386.1,200.2 389.1,194.4 392.2,188.6 395.3,182.8 398.4,177.0 401.4,171.2 404.5,165.4 407.6,159.6 410.7,153.8 413.7,148.0 416.8,142.2 419.9,136.4 423.0,130.6 426.0,124.8 429.1,119.0 432.2,113.2 435.3,107.4 438.3,101.6 441.4,95.8 444.5,90.0 447.6,84.2 450.6,78.4 453.7,72.6 456.8,66.8 459.9,61.0" style="fill:none;stroke:var(--fg);stroke-width:2.4;stroke-linejoin:round"/><circle cx="121.6" cy="177.0" r="5" style="fill:var(--warn)"/><circle cx="226.2" cy="177.0" r="5" style="fill:var(--warn)"/><circle cx="398.4" cy="177.0" r="5" style="fill:var(--ok)"/><circle cx="256.9" cy="119.0" r="5" style="fill:var(--warn)"/><circle cx="429.1" cy="119.0" r="5" style="fill:var(--ok)"/><circle cx="459.9" cy="61.0" r="5" style="fill:var(--ok)"/>
</svg>
<figcaption>图 3　粗线是「已经静了多久」：你一出声就归零，一停就往上爬。橙点是话没说完就撞上门槛的地方，绿点是真的说完之后。</figcaption>
</figure>

看那条粗线。第一次停顿，它爬到 180 ms，你接着说，它归零；第二次爬到 420 ms，又归零；真的说完以后，它一直往上爬。三条虚线是三个备选的门槛：100、300、500 ms。

拿两次停顿的长度，和每个门槛比：

| 门槛 | 停 180 ms | 停 420 ms | 误切 |
| --- | --- | --- | --- |
| 100 ms | 到了，切 | 到了，切 | 2 次 |
| 300 ms | 没到 | 到了，切 | 1 次 |
| 500 ms | 没到 | 没到 | 0 次 |

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="三个门槛各把那句话切在哪里">
<text x="14.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">等 100 ms：</text><text x="106.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--warn)">切成 3 段，误切 2 次</text><rect x="14.0" y="34.0" width="92.2" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="60.1" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">我想订</text><rect x="133.9" y="34.0" width="76.9" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="172.4" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">一张去</text><rect x="275.4" y="34.0" width="107.6" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="329.2" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">上海的票</text><line x1="121.6" y1="28.0" x2="121.6" y2="68.0" style="stroke:var(--warn);stroke-width:3"/><line x1="226.2" y1="28.0" x2="226.2" y2="68.0" style="stroke:var(--warn);stroke-width:3"/><line x1="398.4" y1="28.0" x2="398.4" y2="68.0" style="stroke:var(--ok);stroke-width:3"/><rect x="383.0" y="46.0" width="15.4" height="4.0" rx="2" style="fill:var(--muted)"/><text x="14.0" y="100.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">等 300 ms：</text><text x="106.0" y="100.0" font-size="15" text-anchor="start" style="fill:var(--warn)">切成 2 段，误切 1 次</text><rect x="14.0" y="112.0" width="92.2" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="60.1" y="132.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">我想订</text><rect x="133.9" y="112.0" width="76.9" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="172.4" y="132.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">一张去</text><rect x="275.4" y="112.0" width="107.6" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="329.2" y="132.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">上海的票</text><line x1="256.9" y1="106.0" x2="256.9" y2="146.0" style="stroke:var(--warn);stroke-width:3"/><line x1="429.1" y1="106.0" x2="429.1" y2="146.0" style="stroke:var(--ok);stroke-width:3"/><rect x="383.0" y="124.0" width="46.1" height="4.0" rx="2" style="fill:var(--muted)"/><text x="14.0" y="178.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">等 500 ms：</text><text x="106.0" y="178.0" font-size="15" text-anchor="start" style="fill:var(--ok)">一次也没误切</text><rect x="14.0" y="190.0" width="92.2" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="60.1" y="210.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">我想订</text><rect x="133.9" y="190.0" width="76.9" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="172.4" y="210.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">一张去</text><rect x="275.4" y="190.0" width="107.6" height="28.0" rx="3" style="fill:var(--accent);fill-opacity:0.2"/><text x="329.2" y="210.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">上海的票</text><line x1="459.9" y1="184.0" x2="459.9" y2="224.0" style="stroke:var(--ok);stroke-width:3"/><rect x="383.0" y="202.0" width="76.9" height="4.0" rx="2" style="fill:var(--muted)"/>
</svg>
<figcaption>图 4　竖线是程序认定「说完了」的时刻，橙色是切早了，绿色是切对了。右边的灰条是真说完之后还要白等的时间。</figcaption>
</figure>

切早了会怎样？看 300 ms 那一行。你在 1,280 ms 停下来想地名，程序等了 300 ms，在 $1{,}580$ ms 认定你说完了，把「我想订一张去」交给模型。模型只好问：「您要去哪里？」后面第六步会算出，从认定说完到真的出声，还要 700 ms，也就是 $2{,}280$ ms。可你从 $1{,}700$ ms 起已经在说「上海的票」了，它正好压在你的话上。这就是**抢话**。

程序要是听见你又开口，把没说完的那句收回去呢？也只补救了一半：你的一句话已经被切成两段，「上海的票」会被当成新的一句。怎么收，是第八步的事。

500 ms 那一行不抢话，代价在右边那根灰条：每次你真的说完，都要多等 500 ms，它才开始动。

<details class="pause"><summary>停一下：对这句话来说，门槛最小取多少，才一次都不误切？</summary>

要比最长的那次停顿还长，也就是超过 420 ms。计数器一格走 20 ms，正好 420 ms 也会切，所以最小是 $440$ ms。

可是这个数只对这句话成立。下一句你要是停 600 ms 想词，它照样切错。

</details>

## 第四步：没有一个数能两头都好

一句话说明不了问题。我们写了 40 句话，在会犹豫的地方标出停顿，一共 61 处，每处停多久随机生成：大约一半短于 300 ms，个别超过 1 s。贯穿例子是其中第一句。然后让门槛从 100 ms 一路加到 1,200 ms，每个都把 40 句真的切一遍，数有几句被抢了话。

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="等待门槛和被抢话的句子数的关系">
<line x1="46.0" y1="226.0" x2="466.0" y2="226.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="46.0" y1="226.0" x2="46.0" y2="24.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="46.0" y1="226.0" x2="46.0" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="46.0" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">100</text><line x1="120.9" y1="226.0" x2="120.9" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="120.9" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">300</text><line x1="195.8" y1="226.0" x2="195.8" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="195.8" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">500</text><line x1="270.7" y1="226.0" x2="270.7" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="270.7" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">700</text><line x1="345.6" y1="226.0" x2="345.6" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="345.6" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">900</text><line x1="420.5" y1="226.0" x2="420.5" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="420.5" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1,100</text><text x="38.0" y="231.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="38.0" y="182.0" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><line x1="46.0" y1="177.0" x2="466.0" y2="177.0" style="stroke:var(--line);stroke-width:0.8"/><text x="38.0" y="133.0" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><line x1="46.0" y1="128.0" x2="466.0" y2="128.0" style="stroke:var(--line);stroke-width:0.8"/><text x="38.0" y="84.0" font-size="14" text-anchor="end" style="fill:var(--muted)">30</text><line x1="46.0" y1="79.0" x2="466.0" y2="79.0" style="stroke:var(--line);stroke-width:0.8"/><text x="38.0" y="35.0" font-size="14" text-anchor="end" style="fill:var(--muted)">40</text><line x1="46.0" y1="30.0" x2="466.0" y2="30.0" style="stroke:var(--line);stroke-width:0.8"/><text x="466.0" y="268.0" font-size="14" text-anchor="end" style="fill:var(--muted)">静多久算说完（ms），也是每次白等的时间</text><text x="54.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">40 句里有几句被抢话</text><polyline points="46.0,30.0 53.5,30.0 61.0,34.9 68.5,39.8 76.0,49.6 83.5,54.5 90.9,79.0 98.4,88.8 105.9,93.7 113.4,103.5 120.9,108.4 128.4,113.3 135.9,128.0 143.4,137.8 150.9,137.8 158.4,147.6 165.9,162.3 173.3,167.2 180.8,167.2 188.3,167.2 195.8,172.1 203.3,177.0 210.8,177.0 218.3,181.9 225.8,181.9 233.3,186.8 240.8,186.8 248.3,186.8 255.7,191.7 263.2,191.7 270.7,191.7 278.2,196.6 285.7,196.6 293.2,201.5 300.7,206.4 308.2,206.4 315.7,206.4 323.2,211.3 330.7,211.3 338.1,211.3 345.6,211.3 353.1,216.2 360.6,216.2 368.1,216.2 375.6,216.2 383.1,216.2 390.6,216.2 398.1,216.2 405.6,216.2 413.1,216.2 420.5,221.1 428.0,221.1 435.5,221.1 443.0,221.1 450.5,221.1 458.0,221.1" style="fill:none;stroke:var(--fg);stroke-width:2.4;stroke-linejoin:round"/><circle cx="46.0" cy="30.0" r="5" style="fill:var(--warn)"/><text x="98.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--warn)">100 ms：40 句</text><circle cx="120.9" cy="108.4" r="5" style="fill:var(--warn)"/><text x="132.9" y="102.4" font-size="15" text-anchor="start" style="fill:var(--warn)">300 ms：24 句</text><circle cx="195.8" cy="172.1" r="5" style="fill:var(--warn)"/><text x="205.8" y="164.1" font-size="15" text-anchor="start" style="fill:var(--warn)">500 ms：11 句</text><circle cx="383.1" cy="216.2" r="5" style="fill:var(--warn)"/><text x="383.1" y="204.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">1,000 ms：2 句</text>
</svg>
<figcaption>图 5　40 句带停顿的话，每个门槛都真的切一遍。越往右抢话越少，等得越久。停顿的长短是随机生成的示意。</figcaption>
</figure>

曲线往右一直在降，但降得越来越慢。从 100 到 500 ms，被抢话的从 40 句降到 11 句；从 500 加到 1,000 ms，再多等一倍，还剩 2 句。总有人停得比你设的更久。

而横轴同时也是代价：不管这句话有没有停顿，说完以后都要白等这么久。往左走抢话，往右走冷场，**一个固定的数，只能在两种毛病之间挑一个位置**。

停顿是我们编的，真人会不会好一点？有一项研究在两批对话录音上量过，录的是一个人看着地图给另一个人指路。它把静音分成两种：同一个人自己停顿，和换另一个人开口。在英语的那一批里，自己停顿有 56% 超过 500 ms，换人时的空档有 47.5% 超过 500 ms。也就是说，门槛设成 500 ms，自己停顿里会有一半多被当成说完了。自己停顿甚至比换人的空档还要长一点，单看静了多久，猜不准是哪一种。

各家接口把这几个数交给你自己调。以 OpenAI 的 Realtime API 为例，按静音切的模式叫 `server_vad`，文档的示例里写着三个数，都已经见过了：

| 参数 | 示例值 | 就是 |
| --- | --- | --- |
| `threshold` | 0.5 | 第二步的人声门槛 |
| `prefix_padding_ms` | 300 | 往回多取的那一截 |
| `silence_duration_ms` | 500 | 静多久算说完 |

## 第五步：换个判断，看内容

人是怎么做的？听到「我想订一张去」，谁都知道后面还有话，停再久也会等。听到「我想订一张去上海的票」，就可以接了。人看的是**说了什么**。

所以在每次停顿的时候，多问一个问题：到这里为止，像不像一句说完的话？给出一个概率 $p$，概率高就少等，概率低就多等。

### 先造一个能手算的

这里用一个很小的分类器，只看五个特征，每个特征有就加一个分，没有就不加：

| 特征 | 例子 | 分 |
| --- | --- | --- |
| 末尾是语气词 | 吗、吧、了 | $+1.9$ |
| 末尾还差东西 | 的、去、把、一张、因为 | $-1.5$ |
| 问出了问题 | 几、多少、怎么、吗 | $+1.4$ |
| 不超过 4 个字 | 我想订 | $-1.3$ |
| 有 8 个字以上 | 我想订一张去上海的票 | $+1.9$ |

起步分是 $-0.4$。总分 $z$ 用 MLP 那一讲和 RLHF 那一讲都用过的 sigmoid 换成概率：

$$
p = \frac{1}{1 + e^{-z}}
$$

每一条认哪些词，是我们先列好的词表；每一条加几分，是学出来的。我们另外写了 122 句话，每个停顿处之前的半句标成「没说完」，整句标成「说完了」，用梯度下降学出这几个分，再舍到一位小数。前面那 40 句没有拿来学。

三个停顿处各算一遍。第一处「我想订」，3 个字，只占「不超过 4 个字」这一条：

$$
\begin{aligned}
z &= -0.4 -1.3 = -1.7 \\
p &= \frac{1}{1 + e^{1.7}} = \frac{1}{1 + 5.47} = 0.15
\end{aligned}
$$

第二处「我想订一张去」，6 个字，末尾是「去」，还差东西：

$$
\begin{aligned}
z &= -0.4 -1.5 = -1.9 \\
p &= \frac{1}{1 + e^{1.9}} = \frac{1}{1 + 6.69} = 0.13
\end{aligned}
$$

最后「我想订一张去上海的票」，10 个字：

$$
\begin{aligned}
z &= -0.4 +1.9 = 1.5 \\
p &= \frac{1}{1 + e^{-1.5}} = \frac{1}{1 + 0.22} = 0.82
\end{aligned}
$$

### 把概率换成等待时间

规则定得简单一点：最短等 100 ms，最长等 1,000 ms，中间按「没说完」的概率 $1 - p$ 来加：

$$
\text{等多久} = 100 + 900 \times (1 - p)
$$

代进去，再四舍五入成整格（20 ms 的倍数）：

- 「我想订」：$100 + 900 \times 0.85 = 865$，取 860 ms。真的只停了 180 ms，不切。
- 「我想订一张去」：$100 + 900 \times 0.87 = 883$，取 880 ms。真的只停了 420 ms，不切。
- 「我想订一张去上海的票」：$100 + 900 \times 0.18 = 262$，取 260 ms。等满，判定说完。

<figure class="fig">
<svg viewBox="0 0 480 206" role="img" aria-label="三个停顿处，说完的概率和据此决定的等待时间">
<text x="10.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">说到这里</text><text x="186.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">像说完了吗</text><text x="300.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">等多久 / 真的停了多久</text><text x="10.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--accent)">我想订</text><rect x="186.0" y="38.0" width="96.0" height="20.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="186.0" y="38.0" width="14.8" height="20.0" rx="3" style="fill:var(--muted)"/><text x="234.0" y="77.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">0.15</text><rect x="300.0" y="38.0" width="28.4" height="20.0" rx="2" style="fill:var(--muted)"/><line x1="435.9" y1="32.0" x2="435.9" y2="64.0" style="stroke:var(--fg);stroke-width:3"/><text x="435.9" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">等 860</text><text x="334.4" y="53.0" font-size="14" text-anchor="start" style="fill:var(--muted)">停 180</text><text x="10.0" y="111.0" font-size="15" text-anchor="start" style="fill:var(--accent)">我想订一张去</text><rect x="186.0" y="96.0" width="96.0" height="20.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="186.0" y="96.0" width="12.5" height="20.0" rx="3" style="fill:var(--muted)"/><text x="234.0" y="135.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">0.13</text><rect x="300.0" y="96.0" width="66.4" height="20.0" rx="2" style="fill:var(--muted)"/><line x1="439.0" y1="90.0" x2="439.0" y2="122.0" style="stroke:var(--fg);stroke-width:3"/><text x="439.0" y="137.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">等 880</text><text x="372.4" y="111.0" font-size="14" text-anchor="start" style="fill:var(--muted)">停 420</text><text x="10.0" y="169.0" font-size="15" text-anchor="start" style="fill:var(--accent)">我想订一张去上海的票</text><rect x="186.0" y="154.0" width="96.0" height="20.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="186.0" y="154.0" width="78.5" height="20.0" rx="3" style="fill:var(--ok)"/><text x="234.0" y="193.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.82</text><rect x="300.0" y="154.0" width="41.1" height="20.0" rx="2" style="fill:var(--muted)"/><line x1="341.1" y1="148.0" x2="341.1" y2="180.0" style="stroke:var(--ok);stroke-width:3"/><text x="341.1" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">等 260</text><text x="353.1" y="169.0" font-size="14" text-anchor="start" style="fill:var(--ok)">等满，判定说完</text>
</svg>
<figcaption>图 6　每停一次，就问一遍「说到这里，像说完了吗」。竖线是据此决定的等待时间，灰条是真的停了多久（ms）。前两次灰条没碰到竖线，就不会切。</figcaption>
</figure>

一次都没误切，说完以后也只等 260 ms，不是 500 ms。

### 放到 40 句上再看

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="看内容的做法在同一张图上的位置">
<line x1="46.0" y1="226.0" x2="466.0" y2="226.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="46.0" y1="226.0" x2="46.0" y2="24.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="46.0" y1="226.0" x2="46.0" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="46.0" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">100</text><line x1="120.9" y1="226.0" x2="120.9" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="120.9" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">300</text><line x1="195.8" y1="226.0" x2="195.8" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="195.8" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">500</text><line x1="270.7" y1="226.0" x2="270.7" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="270.7" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">700</text><line x1="345.6" y1="226.0" x2="345.6" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="345.6" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">900</text><line x1="420.5" y1="226.0" x2="420.5" y2="231.0" style="stroke:var(--muted);stroke-width:1.5"/><text x="420.5" y="247.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1,100</text><text x="38.0" y="231.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="38.0" y="182.0" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><line x1="46.0" y1="177.0" x2="466.0" y2="177.0" style="stroke:var(--line);stroke-width:0.8"/><text x="38.0" y="133.0" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><line x1="46.0" y1="128.0" x2="466.0" y2="128.0" style="stroke:var(--line);stroke-width:0.8"/><text x="38.0" y="84.0" font-size="14" text-anchor="end" style="fill:var(--muted)">30</text><line x1="46.0" y1="79.0" x2="466.0" y2="79.0" style="stroke:var(--line);stroke-width:0.8"/><text x="38.0" y="35.0" font-size="14" text-anchor="end" style="fill:var(--muted)">40</text><line x1="46.0" y1="30.0" x2="466.0" y2="30.0" style="stroke:var(--line);stroke-width:0.8"/><text x="466.0" y="268.0" font-size="14" text-anchor="end" style="fill:var(--muted)">静多久算说完（ms），也是每次白等的时间</text><text x="54.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">40 句里有几句被抢话</text><polyline points="46.0,30.0 53.5,30.0 61.0,34.9 68.5,39.8 76.0,49.6 83.5,54.5 90.9,79.0 98.4,88.8 105.9,93.7 113.4,103.5 120.9,108.4 128.4,113.3 135.9,128.0 143.4,137.8 150.9,137.8 158.4,147.6 165.9,162.3 173.3,167.2 180.8,167.2 188.3,167.2 195.8,172.1 203.3,177.0 210.8,177.0 218.3,181.9 225.8,181.9 233.3,186.8 240.8,186.8 248.3,186.8 255.7,191.7 263.2,191.7 270.7,191.7 278.2,196.6 285.7,196.6 293.2,201.5 300.7,206.4 308.2,206.4 315.7,206.4 323.2,211.3 330.7,211.3 338.1,211.3 345.6,211.3 353.1,216.2 360.6,216.2 368.1,216.2 375.6,216.2 383.1,216.2 390.6,216.2 398.1,216.2 405.6,216.2 413.1,216.2 420.5,221.1 428.0,221.1 435.5,221.1 443.0,221.1 450.5,221.1 458.0,221.1" style="fill:none;stroke:var(--muted);stroke-width:2.4;stroke-linejoin:round"/><circle cx="195.8" cy="172.1" r="5" style="fill:var(--warn)"/><text x="205.8" y="164.1" font-size="15" text-anchor="start" style="fill:var(--warn)">只看静音，500 ms：11 句</text><line x1="130.0" y1="201.5" x2="286.2" y2="201.5" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4"/><circle cx="293.2" cy="201.5" r="5" style="fill:var(--warn)"/><text x="301.2" y="194.5" font-size="15" text-anchor="start" style="fill:var(--warn)">760 ms 才做得到</text><circle cx="122.0" cy="201.5" r="7" style="fill:var(--ok)"/><text x="110.0" y="207.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">看内容</text>
</svg>
<figcaption>图 7　绿点是看内容的做法：平均只等 303 ms，40 句里 5 句被抢话。灰线还是图 5 那条曲线。</figcaption>
</figure>

看绿点。40 句里被抢话的有 5 句，说完以后平均只等 303 ms。只看静音的做法想把抢话也压到 5 句，门槛要放到 760 ms，等的时间是它的两倍多。

会不会是这批停顿碰巧合适？我们又随机生成了 1,000 批停顿，句子不变。看内容的做法平均抢 7.1 句；只看静音，500 ms 的门槛平均抢 13.4 句，要到 700 ms 才能和它打平。结论没有变。

会不会是词表列得碰巧合适？有些词在那 122 句话的停顿处从没出现过，我们把它们从词表里全部删掉，分数重新学，再考一遍原来的 40 句：看内容抢 8 句，平均等约 288 ms；只看静音，要等 600 ms 才做得到 8 句。差距小了，方向没有变。

它也会错。「可以便宜一点吗」占了语气词和问题两条，$z = -0.4 + 1.9 + 1.4 = 2.9$，概率 0.95，听上去已经说完，它只肯等 140 ms，可那个人停了 340 ms，接着说「我买两件」。话本来就停在一个完整的地方，光看字谁也没办法。

<details class="pause"><summary>停一下：有人说「我想订一张票」，停了 500 ms，又说「明天早上的」。这个分类器会抢话吗？</summary>

「我想订一张票」6 个字，末尾不是语气词，也不在「还差东西」里，五条都没占上，总分就是起步分 $-0.4$，概率是 $1 / (1 + e^{0.4}) = 0.40$，拿不准。

等多久：$100 + 900 \times 0.60 = 640$ ms。真的停了 500 ms，比 640 短，所以不会抢话。拿不准的时候，它就等得不长不短。

</details>

### 真的产品怎么做

- **让语言模型来猜。** LiveKit 公开过一个 5 亿参数的小语言模型。后训练那一讲说过，对话模板里每段发言写完，都跟着一个特殊 token `<|im_end|>`。把识别出来的文字放进模板，看模型给「下一个 token 是 `<|im_end|>`」多大概率，这个概率就是「说完了」的概率。它为这件事专门微调过，但做的仍然是老本行：预测下一个 token。
- **直接听声音。** 拖长的尾音、没落下来的语调，往往说明话还没完，这些变成文字就丢了。Pipecat 开源的 Smart Turn 读的是声音，不是文字。LiveKit 现在默认用的也换成了听声音的模型，完整版还会看一眼助手上一句问了什么：问的是「几位？」，答一个「七」就说完了；问的是电话号码，「七」才刚开头。上面那个只看文字的，它已经不建议新项目再用。
- **接口里现成的。** OpenAI 的 `semantic_vad` 就是按说的内容判断：说完的概率低，就等到超时；概率高，就不多等。它只留一个旋钮 `eagerness`，调它急不急。

## 第六步：从你说完，到它出声

判定说完只是开始。从你闭嘴到听见第一个声音，要依次过五关。下面是一组示意的耗时：

1. **等静音**，500 ms。先用固定门槛来算。
2. **网络**，80 ms。声音送过去，回答送回来，来回都算在里面。
3. **识别**，150 ms。把声音变成文字。
4. **模型写出第一个 token**，350 ms。流式输出那一讲叫它 TTFT。
5. **合成**，120 ms。攒几个字，把它们变成第一小段声音。

$$
\begin{aligned}
&500 + 80 + 150 + 350 + 120 \\
&= 1{,}200\ \text{ms}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 160" role="img" aria-label="从说完到出声的五段等待">
<rect x="14.0" y="58.0" width="177.9" height="34.0" rx="2" style="fill:var(--muted);fill-opacity:0.45"/><text x="103.7" y="48.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">等静音</text><text x="103.7" y="112.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">500</text><rect x="193.4" y="58.0" width="27.2" height="34.0" rx="2" style="fill:var(--fg);fill-opacity:0.55"/><text x="207.7" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">网络</text><line x1="207.7" y1="30.0" x2="207.7" y2="56.0" style="stroke:var(--line);stroke-width:1.2"/><text x="207.7" y="112.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">80</text><rect x="222.1" y="58.0" width="52.3" height="34.0" rx="2" style="fill:var(--accent)"/><text x="249.0" y="48.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">识别</text><text x="249.0" y="112.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">150</text><rect x="275.9" y="58.0" width="124.1" height="34.0" rx="2" style="fill:var(--ok)"/><text x="338.7" y="48.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">模型第一个 token</text><text x="338.7" y="112.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">350</text><rect x="401.4" y="58.0" width="41.5" height="34.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><text x="423.0" y="48.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">合成</text><text x="423.0" y="112.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">120</text><line x1="85.7" y1="52.0" x2="85.7" y2="134.0" style="stroke:var(--fg);stroke-width:2;stroke-dasharray:5 3"/><text x="85.7" y="150.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">人与人对话：约 200 ms</text><line x1="444.5" y1="52.0" x2="444.5" y2="134.0" style="stroke:var(--ok);stroke-width:2.4"/><text x="450.5" y="150.0" font-size="15" text-anchor="end" style="fill:var(--ok)">1,200 ms，出第一个声音</text>
</svg>
<figcaption>图 8　从你说完那一刻算起。五段接在一起（示意数，单位 ms），最长的一段是在等静音。</figcaption>
</figure>

看那条虚线。人和人说话，一个人停下到另一个人开口，平均大约只隔 200 ms。有一项研究量了十种语言，各语言的平均值从 7 ms 到 468 ms 不等。（这里的平均把抢在对方说完之前就开口的也算进去，记成负数；第四步那 47.5% 只数了中间真有一段安静的。）我们的 1,200 ms 是 200 ms 的 6 倍，听起来就是对方愣了一下。

最长的一段不是模型在想，是在等静音。换成第五步那样看内容，这句话只等 260 ms，总共 $1{,}200 - 500 + 260 = 960$ ms。

助手的回答是：

> 好的，去上海的票还有三班：上午九点、中午十二点、下午三点，您要哪一班？

（今天去上海的三班车已经写在系统提示里，不用再调工具去查。要是得现查，工具的时间还要另外加上。这时先说一声「我查一下」，和流式输出那一讲先显示「正在查天气…」是同一个办法。）

## 第七步：哪几段可以叠起来

上面的加法假设每一段都等前一段做完。其实不必。

**写出几个字就开始念。** 图 8 已经用上了这个办法。如果老老实实等整段写完再去合成，回答有 28 个 token，照流式输出那一讲每 50 ms 写一个，第一个之后还要写 27 个：

$$
\begin{aligned}
27 \times 50 &= 1{,}350\ \text{ms} \\
1{,}200 + 1{,}350 &= 2{,}550\ \text{ms}
\end{aligned}
$$

写比念快得多，念前几个字的工夫，后面的早就写好了，所以声音不会断。

**边听边认。** 换一个能边听边写的识别模型（《语音识别》那一讲说过，不是每一种都能），就不用等你说完，你说的时候它已经在一个字一个字地认。等到判定说完，文字已经在手上，150 ms 省掉了（真实的系统还会剩下一点收尾的时间，这里当作 0）：

$$
1{,}200 - 150 = 1{,}050\ \text{ms}
$$

**没确定说完，就先猜着写。** 静了 200 ms，还不能肯定，但可以先把手上的字悄悄交给模型，让它开始写，写出来的先扣着不放。你接着说了，就把写的扔掉；静到 500 ms，确认说完了，就继续。于是后面几段从 200 ms 就起跑：

$$
200 + 80 + 350 + 120 = 750\ \text{ms}
$$

<figure class="fig">
<svg viewBox="0 0 480 250" role="img" aria-label="四种做法各在什么时候出第一个声音">
<text x="10.0" y="21.0" font-size="15" text-anchor="start" style="fill:var(--fg)">整段写完再念</text><rect x="10.0" y="29.0" width="85.9" height="24.0" rx="2" style="fill:var(--muted);fill-opacity:0.45"/><rect x="97.1" y="29.0" width="12.7" height="24.0" rx="2" style="fill:var(--fg);fill-opacity:0.55"/><rect x="111.1" y="29.0" width="24.9" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="137.2" y="29.0" width="59.8" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="198.2" y="29.0" width="234.0" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.75"/><rect x="433.4" y="29.0" width="19.7" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><text x="454.3" y="21.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">2,550 ms</text><text x="10.0" y="83.0" font-size="15" text-anchor="start" style="fill:var(--fg)">写出几个字就念</text><rect x="10.0" y="91.0" width="85.9" height="24.0" rx="2" style="fill:var(--muted);fill-opacity:0.45"/><rect x="97.1" y="91.0" width="12.7" height="24.0" rx="2" style="fill:var(--fg);fill-opacity:0.55"/><rect x="111.1" y="91.0" width="24.9" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="137.2" y="91.0" width="59.8" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="198.2" y="91.0" width="19.7" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><text x="227.1" y="109.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">1,200 ms</text><text x="10.0" y="145.0" font-size="15" text-anchor="start" style="fill:var(--fg)">再加上：边听边认</text><rect x="10.0" y="153.0" width="85.9" height="24.0" rx="2" style="fill:var(--muted);fill-opacity:0.45"/><rect x="97.1" y="153.0" width="12.7" height="24.0" rx="2" style="fill:var(--fg);fill-opacity:0.55"/><rect x="111.1" y="153.0" width="59.8" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="172.0" y="153.0" width="19.7" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><text x="201.0" y="171.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">1,050 ms</text><text x="10.0" y="207.0" font-size="15" text-anchor="start" style="fill:var(--fg)">再加上：静了 200 ms 就先猜着写</text><rect x="10.0" y="215.0" width="33.6" height="24.0" rx="2" style="fill:var(--muted);fill-opacity:0.45"/><rect x="44.8" y="215.0" width="12.7" height="24.0" rx="2" style="fill:var(--fg);fill-opacity:0.55"/><rect x="58.8" y="215.0" width="59.8" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="119.8" y="215.0" width="19.7" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.5"/><text x="148.7" y="233.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">750 ms</text>
</svg>
<figcaption>图 9　颜色和图 8 一样。每一行比上一行多用一个办法。</figcaption>
</figure>

从 2,550 ms 到 750 ms，模型一点没有变快，只是把能同时做的事叠在了一起。

猜着写还顺带解决了一件事。反正 750 ms 之前也没有声音可放，「确认说完」的门槛就不必是 500 ms，放宽到 750 ms 也不会更慢。查一下前面那 40 句：门槛从 500 放到 750 ms，被抢话的从 11 句降到 5 句。

代价是白干的活。40 句话里，达到 200 ms 的停顿有 45 处，每一处都会起跑一次，加上最后真的说完的 40 次，一共让模型起跑 85 次，40 句话只需要 40 次。这是拿钱换时间。

人其实也在猜着写。研究说话的人量过，光是准备好说一个词，就要 600 ms 左右，而接话的间隔只有 200 ms 上下。所以听的人一定在对方说完之前，就已经开始准备了。

<details class="pause"><summary>停一下：三个办法都用上，再换一个更快的模型，第一个 token 从 350 ms 降到 150 ms。第一个声音什么时候响？</summary>

从 200 ms 起跑，加上网络、模型、合成：$200 + 80 + 150 + 120 = 550$ ms。

比 500 ms 的确认门槛还晚一点，所以仍然是链路说了算。要是再快 100 ms，链路在 450 ms 就好了，可是 500 ms 才确认说完，声音要扣到 500 ms 才能放。这时再想快，就只能靠看内容，早一点确认。

</details>

## 第八步：你一开口，它要做四件事

助手正在念，刚念到「上午九点」，你插了一句：「这班多少钱？」

每个字连标点都放 200 ms，整段 35 个字要放 $35 \times 200 = 7{,}000$ ms。从它出声算起，你在 $3{,}500$ ms 开口，程序要连听 3 格才敢确认，所以在 $3{,}500 + 60 = 3{,}560$ ms 停下来。

这时屏幕背后是什么样子？先看写：最后一个 token 早在 $1{,}230$ ms 就写完了（合成要 120 ms，所以第一个 token 是在出声之前 120 ms 写完的，记作 −120 ms；后面 27 个用了 $1{,}350$ ms）。再看放：$3{,}560 \div 200 = 17.8$，放完了 17 个字。

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="助手的回答，你听到了哪些字，哪些没放出来">
<text x="8.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">每格一个字，放 200 ms</text><rect x="6.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="17.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">好</text><rect x="32.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="43.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">的</text><rect x="58.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="69.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">，</text><rect x="84.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="95.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">去</text><rect x="110.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="121.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">上</text><rect x="136.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="147.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">海</text><rect x="162.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="173.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">的</text><rect x="188.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="199.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">票</text><rect x="214.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="225.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">还</text><rect x="240.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="251.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">有</text><rect x="266.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="277.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">三</text><rect x="292.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="303.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">班</text><rect x="318.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="329.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">：</text><rect x="344.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="355.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">上</text><rect x="370.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="381.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">午</text><rect x="396.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="407.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">九</text><rect x="422.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="433.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">点</text><rect x="448.0" y="28.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="459.5" y="50.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">、</text><rect x="6.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="17.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">中</text><rect x="32.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="43.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">午</text><rect x="58.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="69.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">十</text><rect x="84.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="95.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">二</text><rect x="110.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="121.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">点</text><rect x="136.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="147.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">、</text><rect x="162.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="173.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">下</text><rect x="188.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="199.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">午</text><rect x="214.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="225.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">三</text><rect x="240.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="251.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">点</text><rect x="266.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="277.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">，</text><rect x="292.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="303.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">您</text><rect x="318.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="329.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">要</text><rect x="344.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="355.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">哪</text><rect x="370.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="381.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">一</text><rect x="396.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="407.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">班</text><rect x="422.0" y="68.0" width="23.0" height="32.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.3;stroke-dasharray:3 3"/><text x="433.5" y="90.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">？</text><line x1="468.8" y1="22.0" x2="468.8" y2="66.0" style="stroke:var(--accent);stroke-width:3"/><text x="468.8" y="16.0" font-size="15" text-anchor="end" style="fill:var(--accent)">你插话，它停下</text><text x="8.0" y="136.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">历史里留整段</text><text x="116.0" y="136.0" font-size="15" text-anchor="start" style="fill:var(--fg)">最后提到的是「下午三点」</text><text x="8.0" y="162.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">历史里留到这里</text><text x="124.0" y="162.0" font-size="15" text-anchor="start" style="fill:var(--fg)">最后提到的是「上午九点」</text>
</svg>
<figcaption>图 10　绿格是你听到的 17 个字，虚线格早就写好了，但还没放出来。你说「这班多少钱？」，指的是绿格里最后那一班。</figcaption>
</figure>

所以要做四件事，少一件都不行：

1. **停止写。** 还没写完的，叫模型停下。这一次碰巧已经写完了，回答长的时候就省得多。
2. **停止放。** 你说话的时候它不能还在响。
3. **清空排队的声音。** 后面 18 个字的声音可能已经送到你的设备上，正排着队。只按暂停、不清空，等会儿它会接着把旧的念完。
4. **改历史。** 对话历史里，助手这条消息只留到你听见的地方。

第 4 件最容易漏，因为漏了也不会马上出错。模型不知道你听到了哪里，它只看历史。你问的是「**这班**多少钱」：

- 历史里留着整段，最后提到的是「下午三点」。模型很可能报下午三点的价，而那几个字你根本没听见。
- 历史只留到「好的，去上海的票还有三班：上午九点」，「这班」就只能是上午九点那班。

落到接口上，就是告诉服务器已经放了多少 ms。OpenAI 的 Realtime API 里，这条消息长这样，后面没放出来的部分会从历史里删掉：

```json
{
  "type": "conversation.item.truncate",
  "item_id": "item_1234",
  "content_index": 0,
  "audio_end_ms": 3560
}
```

这个数只有真正在放声音的那一头才知道。用 WebSocket 连接时，声音由你的程序自己放，也就要你自己报；用 WebRTC（浏览器自带的实时音视频连接）时，服务器管着放音的进度，它自己会截。

<details class="pause"><summary>停一下：如果你在它出声后 1,000 ms 就插话，历史该留到哪里？模型那时写了几个 token？</summary>

停下来是 1,060 ms，$1{,}060 \div 200 = 5.3$，放完 5 个字：「好的，去上」。历史就留这 5 个字。

写：第一个 token 在 −120 ms 写完，到 1,060 ms 过了 1,180 ms，$1{,}180 \div 50 = 23.6$，又写了 23 个，一共 24 个，还差 4 个没写。这时「停止写」就真的省下了 4 个 token。

</details>

## 第九步：它怎么不被自己打断

上面说，听到声音就停下。可是助手一出声，麦克风也会收到它自己的声音。它会以为你在插话，刚说一个字就把自己打断。戴耳机没有这个问题，用手机外放、智能音箱就躲不开。

好在程序知道一件事：喇叭**正在放什么**，因为就是它交给喇叭的。麦克风收到的减去喇叭传过来的，剩下的就是你。难处在于，声音从喇叭走到麦克风会变样：变小了，还会撞到墙上晚一点再回来一次。

### 回声是怎么拼出来的

用六个数来算。喇叭放的是

$$
x = 1,\ 0,\ -1,\ 0,\ 1,\ 1
$$

假设在这间屋子里，麦克风这一刻收到的，是喇叭当前这个数的一半，加上喇叭上一个数的四分之一：

$$
\text{麦克风} = 0.5 \times \text{当前} + 0.25 \times \text{上一个}
$$

第 1 个数：前面还没放过，$0.5 \times 1 + 0.25 \times 0 = 0.5$。第 2 个数：$0.5 \times 0 + 0.25 \times 1 = 0.25$，喇叭这一刻是静的，麦克风里还有上一个数撞墙回来的那一份。

<figure class="fig">
<svg viewBox="0 0 480 274" role="img" aria-label="喇叭放出的六个数和麦克风收到的六个数">
<text x="8.0" y="67.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">喇叭放的</text><line x1="94.0" y1="62.0" x2="442.0" y2="62.0" style="stroke:var(--line);stroke-width:1.5"/><text x="8.0" y="195.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">麦克风收到</text><line x1="94.0" y1="190.0" x2="442.0" y2="190.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="118.0" y1="62.0" x2="118.0" y2="28.0" style="stroke:var(--ok);stroke-width:14"/><text x="118.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">1</text><line x1="118.0" y1="190.0" x2="118.0" y2="160.0" style="stroke:var(--ok);stroke-width:14"/><text x="118.0" y="152.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.5</text><line x1="132.0" y1="70.0" x2="164.6" y2="140.7" style="stroke:var(--muted);stroke-width:1.2"/><path d="M168.0 148.0 L160.5 141.4 L167.9 138.0 z" style="fill:var(--muted)"/><circle cx="178.0" cy="62.0" r="3" style="fill:var(--ok)"/><text x="178.0" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="171.0" y="175.0" width="14" height="15.0" style="fill:var(--ok);fill-opacity:.4"/><text x="178.0" y="167.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.25</text><line x1="238.0" y1="62.0" x2="238.0" y2="96.0" style="stroke:var(--ok);stroke-width:14"/><text x="238.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">−1</text><line x1="238.0" y1="190.0" x2="238.0" y2="220.0" style="stroke:var(--ok);stroke-width:14"/><text x="238.0" y="238.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.5</text><line x1="252.0" y1="102.0" x2="284.7" y2="174.7" style="stroke:var(--muted);stroke-width:1.2"/><path d="M288.0 182.0 L280.5 175.3 L288.0 172.0 z" style="fill:var(--muted)"/><circle cx="298.0" cy="62.0" r="3" style="fill:var(--ok)"/><text x="298.0" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">0</text><rect x="291.0" y="190.0" width="14" height="15.0" style="fill:var(--ok);fill-opacity:.4"/><text x="298.0" y="223.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">−0.25</text><line x1="358.0" y1="62.0" x2="358.0" y2="28.0" style="stroke:var(--ok);stroke-width:14"/><text x="358.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">1</text><line x1="358.0" y1="190.0" x2="358.0" y2="160.0" style="stroke:var(--ok);stroke-width:14"/><text x="358.0" y="152.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.5</text><line x1="372.0" y1="70.0" x2="404.6" y2="140.7" style="stroke:var(--muted);stroke-width:1.2"/><path d="M408.0 148.0 L400.5 141.4 L407.9 138.0 z" style="fill:var(--muted)"/><line x1="418.0" y1="62.0" x2="418.0" y2="28.0" style="stroke:var(--ok);stroke-width:14"/><text x="418.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">1</text><line x1="418.0" y1="190.0" x2="418.0" y2="160.0" style="stroke:var(--ok);stroke-width:14"/><rect x="411.0" y="145.0" width="14" height="15.0" style="fill:var(--ok);fill-opacity:.4"/><text x="426.0" y="137.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.75</text><text x="8.0" y="264.0" font-size="14" text-anchor="start" style="fill:var(--muted)">实心：当前这个数的一半　半透明：上一个数的四分之一</text>
</svg>
<figcaption>图 11　麦克风收到的每个数，由两份拼成：喇叭当前这个数的一半，加上喇叭上一个数的四分之一（斜箭头：晚一步才到的那一份）。</figcaption>
</figure>

六个数是 $0.5, 0.25, -0.5, -0.25, 0.5, 0.75$，响度 0.49，是门槛 0.05 的将近 10 倍，肯定会被当成有人说话。

### 两个系数可以学出来

程序不知道 0.5 和 0.25，换一间屋子，数就变了。但它知道喇叭放了什么，也知道麦克风收到了什么，这正是梯度下降那一讲的情形：有输入，有答案，求两个参数。

把两个参数记作 $a$ 和 $b$，从 0 开始猜。$x$ 是喇叭当前这个数，$x'$ 是上一个数，$y$ 是麦克风收到的。预测的回声和剩下的声音是

$$
\begin{aligned}
\text{预测} &= a\,x + b\,x' \\
r &= y - \text{预测}
\end{aligned}
$$

你没说话的时候，预测要是全对，$r$ 就是 0。所以拿 $r^2$ 当损失。

$a$ 挪一点点，$r^2$ 变多少？$a$ 增加 1，预测增加 $x$，$r$ 就减少 $x$；$r$ 再影响 $r^2$，这一层的斜率是 $2r$。按反向传播那一讲的链式法则，两个乘起来，$r^2$ 对 $a$ 的斜率是 $-2\,r\,x$，对 $b$ 是 $-2\,r\,x'$。朝斜率的反方向走一步，学习率 $\eta$ 取 0.25，$0.25 \times 2 = 0.5$：

$$
\begin{aligned}
a &\leftarrow a + 0.5\,r\,x \\
b &\leftarrow b + 0.5\,r\,x'
\end{aligned}
$$

每来一个数，就走一步。第 1 个数：预测是 0，$r = 0.5 - 0 = 0.5$，$a$ 变成 $0 + 0.5 \times 0.5 \times 1 = 0.25$；$x'$ 是 0，$b$ 不动。六个数全部走完，每个数一行，最后两列是走完那一步之后的 $a$ 和 $b$：

| $x$ | $x'$ | $y$ | 预测 | $r$ | $a$ | $b$ |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 0.5 | 0 | 0.5 | 0.25 | 0 |
| 0 | 1 | 0.25 | 0 | 0.25 | 0.25 | 0.125 |
| −1 | 0 | −0.5 | −0.25 | −0.25 | 0.375 | 0.125 |
| 0 | −1 | −0.25 | −0.125 | −0.125 | 0.375 | 0.1875 |
| 1 | 0 | 0.5 | 0.375 | 0.125 | 0.4375 | 0.1875 |
| 1 | 1 | 0.75 | 0.625 | 0.125 | 0.5 | 0.25 |

<figure class="fig">
<svg viewBox="0 0 480 248" role="img" aria-label="两个系数从零开始，听过六个数之后各自到达真实值">
<line x1="50.0" y1="200.0" x2="456.0" y2="200.0" style="stroke:var(--line);stroke-width:1.5"/><text x="50.0" y="220.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="116.0" y="220.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="182.0" y="220.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="248.0" y="220.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="314.0" y="220.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="380.0" y="220.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="446.0" y="220.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="456.0" y="240.0" font-size="14" text-anchor="end" style="fill:var(--muted)">听过几个数</text><line x1="50.0" y1="40.0" x2="456.0" y2="40.0" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4"/><text x="42.0" y="45.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0.5</text><line x1="50.0" y1="120.0" x2="456.0" y2="120.0" style="stroke:var(--muted);stroke-width:1.3;stroke-dasharray:5 4"/><text x="42.0" y="125.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0.25</text><polyline points="50.0,200.0 116.0,120.0 182.0,120.0 248.0,80.0 314.0,80.0 380.0,60.0 446.0,40.0" style="fill:none;stroke:var(--ok);stroke-width:2.4;stroke-linejoin:round"/><circle cx="50.0" cy="200.0" r="4" style="fill:var(--ok)"/><circle cx="116.0" cy="120.0" r="4" style="fill:var(--ok)"/><circle cx="182.0" cy="120.0" r="4" style="fill:var(--ok)"/><circle cx="248.0" cy="80.0" r="4" style="fill:var(--ok)"/><circle cx="314.0" cy="80.0" r="4" style="fill:var(--ok)"/><circle cx="380.0" cy="60.0" r="4" style="fill:var(--ok)"/><circle cx="446.0" cy="40.0" r="4" style="fill:var(--ok)"/><polyline points="50.0,200.0 116.0,200.0 182.0,160.0 248.0,160.0 314.0,140.0 380.0,140.0 446.0,120.0" style="fill:none;stroke:var(--fg);stroke-width:2.4;stroke-linejoin:round"/><circle cx="50.0" cy="200.0" r="4" style="fill:var(--fg)"/><circle cx="116.0" cy="200.0" r="4" style="fill:var(--fg)"/><circle cx="182.0" cy="160.0" r="4" style="fill:var(--fg)"/><circle cx="248.0" cy="160.0" r="4" style="fill:var(--fg)"/><circle cx="314.0" cy="140.0" r="4" style="fill:var(--fg)"/><circle cx="380.0" cy="140.0" r="4" style="fill:var(--fg)"/><circle cx="446.0" cy="120.0" r="4" style="fill:var(--fg)"/><text x="186.0" y="68.0" font-size="15" text-anchor="end" style="fill:var(--ok)"><tspan font-style="italic">a</tspan><tspan>（当前这个数）</tspan></text><text x="322.0" y="162.0" font-size="15" text-anchor="start" style="fill:var(--fg)"><tspan font-style="italic">b</tspan><tspan>（上一个数）</tspan></text>
</svg>
<figcaption>图 12　每听到一个数就调一次。虚线是这间屋子真正的系数，6 个数之后两条线都到了。</figcaption>
</figure>

看最后一行，$a = 0.5$，$b = 0.25$，正好是这间屋子的两个系数。六个数就到位是因为数字凑得巧，真实的声音要更久。再看 $r$ 那一列：还没学好的时候，剩下的也在变小，从 0.5 到 0.25，再到 0.125。

### 减掉回声，剩下的就是你

系数学好了。喇叭接着放 1, 1, 0, −1, −1, 0，从第 3 个数起，你开口了，声音是 0.3, −0.2, 0.3, −0.1：

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="麦克风信号减去预测的回声，剩下你的声音">
<text x="8.0" y="59.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">麦克风收到</text><line x1="126.0" y1="54.0" x2="470.0" y2="54.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="150.0" y1="54.0" x2="150.0" y2="24.0" style="stroke:var(--fg);stroke-width:14"/><text x="150.0" y="17.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.75</text><line x1="209.0" y1="54.0" x2="209.0" y2="24.0" style="stroke:var(--fg);stroke-width:14"/><text x="209.0" y="17.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.75</text><line x1="268.0" y1="54.0" x2="268.0" y2="32.0" style="stroke:var(--fg);stroke-width:14"/><text x="268.0" y="25.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0.55</text><line x1="327.0" y1="54.0" x2="327.0" y2="82.0" style="stroke:var(--fg);stroke-width:14"/><text x="327.0" y="99.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">−0.7</text><line x1="386.0" y1="54.0" x2="386.0" y2="72.0" style="stroke:var(--fg);stroke-width:14"/><text x="386.0" y="89.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">−0.45</text><line x1="445.0" y1="54.0" x2="445.0" y2="68.0" style="stroke:var(--fg);stroke-width:14"/><text x="445.0" y="85.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">−0.35</text><text x="8.0" y="151.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">减去预测的回声</text><line x1="126.0" y1="146.0" x2="470.0" y2="146.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="150.0" y1="146.0" x2="150.0" y2="116.0" style="stroke:var(--ok);stroke-width:14"/><text x="150.0" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">0.75</text><line x1="209.0" y1="146.0" x2="209.0" y2="116.0" style="stroke:var(--ok);stroke-width:14"/><text x="209.0" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">0.75</text><line x1="268.0" y1="146.0" x2="268.0" y2="136.0" style="stroke:var(--ok);stroke-width:14"/><text x="268.0" y="129.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">0.25</text><line x1="327.0" y1="146.0" x2="327.0" y2="166.0" style="stroke:var(--ok);stroke-width:14"/><text x="327.0" y="183.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">−0.5</text><line x1="386.0" y1="146.0" x2="386.0" y2="176.0" style="stroke:var(--ok);stroke-width:14"/><text x="386.0" y="193.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">−0.75</text><line x1="445.0" y1="146.0" x2="445.0" y2="156.0" style="stroke:var(--ok);stroke-width:14"/><text x="445.0" y="173.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">−0.25</text><text x="8.0" y="243.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">剩下的</text><line x1="126.0" y1="238.0" x2="470.0" y2="238.0" style="stroke:var(--line);stroke-width:1.5"/><circle cx="150.0" cy="238.0" r="3" style="fill:var(--accent)"/><text x="150.0" y="231.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">0</text><circle cx="209.0" cy="238.0" r="3" style="fill:var(--accent)"/><text x="209.0" y="231.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">0</text><line x1="268.0" y1="238.0" x2="268.0" y2="226.0" style="stroke:var(--accent);stroke-width:14"/><text x="268.0" y="219.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.3</text><line x1="327.0" y1="238.0" x2="327.0" y2="246.0" style="stroke:var(--accent);stroke-width:14"/><text x="327.0" y="263.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">−0.2</text><line x1="386.0" y1="238.0" x2="386.0" y2="226.0" style="stroke:var(--accent);stroke-width:14"/><text x="386.0" y="219.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">0.3</text><line x1="445.0" y1="238.0" x2="445.0" y2="242.0" style="stroke:var(--accent);stroke-width:14"/><text x="445.0" y="259.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">−0.1</text>
</svg>
<figcaption>图 13　系数学好之后，助手一边放，你一边开口（后 4 个数）。上排减中排，剩下的正好是你的声音。</figcaption>
</figure>

拿第 3 个数验算：喇叭当前是 0，上一个是 1，回声是 $0.5 \times 0 + 0.25 \times 1 = 0.25$；加上你的 0.3，麦克风收到 0.55。减掉预测的 0.25，还剩 0.3，正是你。

麦克风收到的是两个声音叠在一起，乱成一团。减去预测的回声，剩下的正好是你的声音。把**这个**交给第二步的 VAD，它就只会因为你而停下。

有一个陷阱：你说话的时候，$r$ 里装的是你，不是预测的误差。要是照样拿它去改 $a$ 和 $b$，好好的系数就被改坏了。所以两边同时在响的时候，要先停止学习，只减不改。怎么知道你开口了？系数已经学得差不多，剩下的 $r$ 本来接近 0，喇叭还在放，$r$ 却突然变大，多半就是你。

<details class="pause"><summary>停一下：系数已经是 0.5 和 0.25。喇叭当前放 1，上一个数是 0，你的声音是 0.4。如果忘了停止学习，<i>a</i> 会变成多少？</summary>

麦克风收到 $0.5 \times 1 + 0.4 = 0.9$，预测是 0.5，$r = 0.9 - 0.5 = 0.4$。这 0.4 全是你的声音，没有一点误差。

照样更新：$a = 0.5 + 0.5 \times 0.4 \times 1 = 0.7$。本来是对的，一步就偏了 0.2。下一刻你不说话了，预测会多出一截，反而给麦克风添了一份假的回声。

</details>

真实的规模大一些。声音在屋子里来回反射，要过一阵才散。只算 100 ms 之内回来的，在 16,000 Hz 下就是 $16{,}000 \times 0.1 = 1{,}600$ 个系数，不是 2 个。每来一个数，预测要乘 1,600 次，更新再乘 1,600 次，每秒大约 5,000 万次乘法（推算），手机也算得动。通常不用自己写，浏览器里打开麦克风时有一个 `echoCancellation` 选项，管的就是这件事。

## 第十步：「嗯」不是插话

听人说话时，我们会时不时「嗯」一声、「对」一声，意思是我在听，你继续。要是一有声音就停下，助手会被自己最认真的听众不断打断。这是开发者常抱怨的问题：OpenAI 的开发者论坛上有人写过，用户只是「嗯、好」地应一声，助手就停了，调门槛、调静音时长都不管用；官方 2026 年 9 月的答复也说，`semantic_vad` 能帮着判断说没说完，但不保证滤得掉「嗯」。

为什么调门槛没用？「嗯」和「等等」差不多响，也差不多长，区别在说的是什么、用什么口气说。一个折中的做法是分两步：

1. 一听到人声，先把音量压低，不停。
2. 等 300 ms 左右，看看你说的是什么。是「嗯」，音量恢复，接着念；是别的，再停下，做第八步那四件事。

代价是真要打断的时候，也晚了 300 ms。又是熟悉的两难：想判断得准，就要多听一会儿。也有人专门训练一个小模型来分这两种声音，LiveKit 就有一个，它不等文字，直接从声音判断这一声是附和还是真要插话。

而且同一个字，意思还看场合。助手正念着三班车，你说「好」，是在应声；助手刚问完「订上午九点这班，可以吗？」，你说「好」，就是回答。分得清这个的，不能是一个只认词的规则，得知道对话进行到了哪里。

## 第十一步：另一条路，一直在听，一直在说

回头数一数，前面几步都在修补同一件事：我们先规定了「一次只有一个人说」，于是要判断什么时候换人，换错了要撤回，中途出声要分是不是插话。

那就不要规定。Moshi 的做法是把时间切成 80 ms 一格（比前面 20 ms 的格子大），每一格里，两条声音流都往前走一步：

- 你这 80 ms 的声音，变成一组编号，读进去。
- 它这 80 ms 的声音，也是一组编号，写出来。不想说话，就写一格安静。

声音怎么变成编号，是《音频 token 与语音合成》那一讲的事，这里只要知道它和文字 token 一样，能让模型一个一个地读和写。

<figure class="fig">
<svg viewBox="0 0 480 156" role="img" aria-label="两条声音流按 80 ms 一格并排前进">
<text x="8.0" y="52.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">你</text><text x="8.0" y="118.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">它</text><rect x="48.0" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="48.6" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="63.6" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="64.2" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="79.2" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="79.8" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="94.8" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="95.4" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="110.4" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="111.0" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="126.6" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="126.6" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="142.2" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="142.2" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="157.8" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="157.2" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="173.4" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="172.8" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="189.0" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="188.4" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="204.6" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="204.0" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="219.6" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="219.6" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="235.2" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="235.2" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="250.8" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="250.8" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="267.0" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="266.4" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="282.6" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="282.0" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="298.2" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="297.6" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="313.8" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="313.2" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="328.8" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="328.8" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="344.4" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="344.4" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="360.0" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="360.0" y="102.0" width="13.2" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="375.6" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="376.2" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="391.2" y="36.0" width="13.2" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="391.8" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="407.4" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="407.4" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="423.0" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="423.0" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="438.6" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="438.6" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="454.2" y="36.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="454.2" y="102.6" width="12.0" height="22.8" rx="2" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="85.8" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">…上海的票</text><text x="241.8" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">嗯</text><text x="366.6" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">等等，</text><text x="265.2" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">好的，去上海的票……</text><line x1="125.0" y1="66.0" x2="125.0" y2="96.0" style="stroke:var(--muted);stroke-width:1.2"/><line x1="156.2" y1="66.0" x2="156.2" y2="96.0" style="stroke:var(--muted);stroke-width:1.2"/><text x="163.2" y="87.0" font-size="14" text-anchor="start" style="fill:var(--muted)">两格 = 160 ms</text>
</svg>
<figcaption>图 14　每格 80 ms，两条流从头到尾都在走。空格也是它写的：这一格不出声。「嗯」没有让它停，「等等」让它停了。</figcaption>
</figure>

看图 14 的两排格子。「说完了没有」不再是一道单独的题：每一格，模型都根据到目前为止听到的一切和自己说过的一切，决定这一格出不出声。你说完，它隔两格开口；你「嗯」了一声，它听见了，接着说；你说「等等」，它停了。你说的话和它说的话重叠，也没有关系。

两格是怎么来的？第一格要等 80 ms 的声音收齐，写出来的编号又要再晚一格才凑得齐，合起来 160 ms。这是 Moshi 论文给的理论值，实际测到约 200 ms，已经和人差不多。

它是怎么学会什么时候开口的？看真人怎么做。论文用了 2,000 h 的电话录音，两边的声音分开录，正好是两条流。不被自己打断，也是练出来的：训练时故意把它自己的声音缩小、延后，混进「你」那一条流，让它学会不理自己。

### 代价

**不说话也在算。** 每秒有 $1{,}000 \div 80 = 12.5$ 格，打 5 min 的电话是 $300 \times 12.5 = 3{,}750$ 格，不管有没有人在说，每一格模型都要跑一步，而且必须在 80 ms 之内跑完，晚了声音就断。

**所以它不能太大。** 每秒 12.5 步，一步都不能省，也不能迟到，模型越大越吃力。Moshi 的主干是一个 70 亿参数的模型，在动辄上千亿参数的今天算小的；而且学了听和说之后，它在 MMLU（模型评测那一讲提过的选择题）上从 54.3 分降到 49.7 分。

**停下来想很贵。** 推理模型那一讲说过，想得深，靠的是先多写一些思考的 token。Moshi 每一格除了声音，还写一个文字 token。先想 200 个 token，就要 200 格，$200 \times 80 = 16{,}000$ ms。这段时间它要是不出声，就是 16 s 的冷场。

能省的办法是趁你还在说的时候就想。你说话的那些格里，它写文字的那个位置本来就空着，正好拿来写思考，已经有研究在 Moshi 上这样做。不过格子有限：那句订票的话从头到尾 2,400 ms，一共才 $2{,}400 \div 80 = 30$ 格，离 200 还差得远。主干又小，真正难的题还是想不动。

所以产品里常见的是分工：前面放一个反应快的模型，专管听和说；遇到要查资料、要仔细想的，交给后台更强的模型，想好了再由前面的说出来。OpenAI 2026 年 7 月推出的 GPT-Live 就是这样搭的，字节 4 月推出的 Seeduplex 也改成了边听边说，厂商自己测的结果是，复杂场景下抢话比原来分轮次的版本少了 40%。后台那个慢慢想的活，怎么派出去、怎么等结果，就是上一讲的内容。

## 三种搭法放在一起

| | 怎么算说完 | 好处 | 麻烦 |
| --- | --- | --- | --- |
| **三段接力**：识别、模型、合成 | 静音或看内容 | 中间有文字，能查、能改、每段能单独换 | 每段都要等；语气丢在文字里 |
| **一个模型听和说，分轮次** | 静音或看内容 | 少转两道手，听得见语气 | 还是要判断换人 |
| **双工**：边听边说 | 每一格自己决定 | 能应声、能重叠、停得自然 | 一直在算；难题多半要交给后台 |

三种都有人在用。要把每句话留档、说出口之前先审一遍，三段接力最省心；要像打电话一样自然，就往下面两行走。

## 实验里讲了什么

1. **它在哪里判你说完了**：用正文那句话的合成音，或者用你的麦克风（声音只在这一页里处理），看响度、计数器和切开的位置。可以加键盘声，看连响 3 格有什么用。
2. **两难曲线**：图 5 的交互版。拖门槛，看 40 句里哪几句被抢话；把说话人变得更犹豫，看曲线怎么往右移。
3. **看内容**：自己打一句说到一半的话，看五个特征各加了多少分、要等多久；再和固定门槛比一批。
4. **延迟搭积木**：五段都能拖，三个办法可以分别开关，看第一个声音什么时候响。
5. **插话**：在任意时刻打断，看写了多少、放了多少、历史该留到哪个字，以及历史没改时「这班」指到了哪里。
6. **回声消除**：先一步一步走完正文的六个数，再对一段 4 s 的合成声音真的消一遍，听前后的差别；换一间屋子，看它重新学。

## 和前后两讲的关系

上一讲《工具要跑二十分钟，谁来等》处理的是几分钟、几小时的等待，办法是先拿一个编号，回头再取。这一讲的尺度是几百 ms，办法正好相反：能叠的都叠起来，没确定也先做着。流式输出那一讲的 TTFT 和取消，在这里都成了一环。

下一讲《Trace 与 Eval》讲怎么记录和打分。语音助手要量的东西，这一讲已经列出来了：从说完到出声隔了多久，抢了几次话，该停的时候停了没有。只看平均不够，前面那 40 句就说明，毛病都出在停得最久的那几次。

## 延伸阅读

- OpenAI，[Voice activity detection](https://developers.openai.com/api/docs/guides/realtime-vad)（`server_vad` 与 `semantic_vad` 的参数）与 [Realtime conversations](https://developers.openai.com/api/docs/guides/realtime-conversations)（打断与截断历史）。
- OpenAI，[Voice agents](https://developers.openai.com/api/docs/guides/voice-agents)（三种搭法怎么选）与 [Introducing GPT-Live](https://openai.com/index/introducing-gpt-live)（2026-07-08）。
- LiveKit，[turn-detector 模型说明](https://huggingface.co/livekit/turn-detector)（用 `<|im_end|>` 的概率判断说完，现在标为弃用）与[现在的做法](https://docs.livekit.io/agents/logic/turns/turn-detector/)（听声音），[分辨附和与插话](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/)；Pipecat，[Smart Turn](https://github.com/pipecat-ai/smart-turn)（直接听声音判断）；[Silero VAD](https://github.com/snakers4/silero-vad)。
- Alexandre Défossez 等，[*Moshi: a speech-text foundation model for real-time dialogue*](https://arxiv.org/abs/2410.00037)（2024）。80 ms 一格、两条流、160 ms 的理论延迟。Yi-Jen Shih 等，[*Can Speech LLMs Think while Listening?*](https://arxiv.org/abs/2510.07497)（2025），在 Moshi 上边听边想的研究。
- 字节跳动 Seed，[Introducing Seed Full-Duplex Speech LLM](https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction)（2026-04，厂商自测）。
- Mattias Heldner、Jens Edlund，[*Pauses, gaps and overlaps in conversations*](https://doi.org/10.1016/j.wocn.2010.08.002)（2010）。停顿与换人空档各有多少超过 500 ms。
- Tanya Stivers 等，[*Universals and cultural variation in turn-taking in conversation*](https://doi.org/10.1073/pnas.0903616106)（2009）。十种语言的接话间隔；Seán Roberts 等，[*The effects of processing and sequence organization on the timing of turn taking*](https://doi.org/10.3389/fpsyg.2015.00509)（2015），平均约 200 ms，并汇总了前一项研究的范围。
- MDN，[echoCancellation](https://developer.mozilla.org/en-US/docs/Web/API/MediaTrackConstraints/echoCancellation)。
