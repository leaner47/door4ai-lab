---
title: "语音识别：声音比字长得多，模型怎么知道哪一段是哪个字"
description: "一秒声音有 50 个 token，只说了四五个字，没人标过哪几个对应哪个字。用 4 帧声音、「你好」两个字从头手算：空白符和压缩规则、15 种写法的概率加起来是 0.5686、用一张 5 行 4 列的表算出同一个数；再看 CTC 为什么会把同音字拼成不存在的词，Whisper 为什么会在静音里编出一句话，最后填一张表算错误率。六个可交互实验，可以在页面里真的训一个小识别模型。"
pubDate: 2026-12-28
tags: ["多模态", "语音识别", "CTC", "Whisper"]
lab: /labs/speech-recognition/
series: ai-mastery
order: 56
---

<!-- 本文由 labs-src/speech-recognition/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

1 s 的声音有 50 个 token，只说了四五个字，没有人标过哪几个 token 是哪个字。有一种办法是干脆不标：让每个 token 都写一个字，或者写一个「空白」，再用一条固定的规则把这一长串压成文字。压出来是同一句话的写法有很多种，把它们的概率全部加起来，就是这句话的概率，训练只管让这个和变大。这套办法叫 CTC。

另一种办法是像写文章一样，一个字一个字往下写，写每个字的时候用注意力去听声音。Whisper 走的是这条路。两条路现在都在用，各有各的毛病。

下面先用 4 帧声音、2 个字，把第一种办法完整手算一遍。

## 第一步：两头的长度对不上

上一讲里，声音变成了一串向量，每个管 20 ms，1 s 有 50 个，再穿过一层层 Transformer，每个向量里就带上了「这是哪个音的一部分」。负责这一段的部分叫**编码器**。这一讲把编码器输出的每个向量叫一**帧**，一帧就是 20 ms。（上一讲画频谱图时，10 ms 一列也叫一帧。这一讲说的帧，都指 20 ms 的这种。）

1 s 里只说四五个字，50 帧对 4 个字：

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="一秒声音有五十帧，只对应四个字，中间的对应关系没有人标过">
<text x="20.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1 s 的声音：50 帧</text><rect x="20.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="28.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="37.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="46.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="55.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="64.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="72.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="81.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="90.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="99.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="108.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="116.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="125.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="134.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="143.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="152.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="160.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="169.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="178.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="187.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="196.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="204.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="213.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="222.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="231.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="240.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="248.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="257.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="266.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="275.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="284.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="292.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="301.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="310.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="319.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="328.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="336.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="345.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="354.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="363.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="372.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="380.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="389.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="398.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="407.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="416.0" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="424.8" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="433.6" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="442.4" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><rect x="451.2" y="36.0" width="7.2" height="30.0" rx="1.5" style="fill:var(--line)"/><text x="20.0" y="190.0" font-size="15" text-anchor="start" style="fill:var(--muted)">说的话：4 个字</text><rect x="96.0" y="128.0" width="40.0" height="40.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="116.0" y="155.0" font-size="20" text-anchor="middle" style="fill:var(--accent)">今</text><rect x="176.0" y="128.0" width="40.0" height="40.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="196.0" y="155.0" font-size="20" text-anchor="middle" style="fill:var(--accent)">天</text><rect x="256.0" y="128.0" width="40.0" height="40.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="276.0" y="155.0" font-size="20" text-anchor="middle" style="fill:var(--accent)">下</text><rect x="336.0" y="128.0" width="40.0" height="40.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="356.0" y="155.0" font-size="20" text-anchor="middle" style="fill:var(--accent)">午</text><line x1="116.0" y1="124.0" x2="116.0" y2="108.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 4;fill:none"/><line x1="196.0" y1="124.0" x2="196.0" y2="108.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 4;fill:none"/><line x1="276.0" y1="124.0" x2="276.0" y2="108.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 4;fill:none"/><line x1="356.0" y1="124.0" x2="356.0" y2="108.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:3 4;fill:none"/><text x="240.0" y="98.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">哪几帧是哪个字？没有人标过</text>
</svg>
<figcaption>图 1　上面一格是一帧，管 20 ms。训练数据只有上下两排，中间的连线是缺的。</figcaption>
</figure>

训练数据长什么样？一段声音，配一行文字，比如一段视频和它的字幕。哪几帧是哪个字，数据里没有。

找人来标行不行？1 h 的录音有 $3600 \times 50 = 180{,}000$ 帧，而 Whisper 训练用了 68 万 h 的录音，标不起。况且人说话是连着的，前一个字的尾巴和后一个字的开头混在一起，硬要画一条线，画在哪都说得过去。

所以要找一种办法，只用「声音 + 整句文字」就能训练。

先把问题缩到最小：一段声音只有 **4 帧**，说的是「你好」。（按 1 s 说四五个字算，「你好」要占 20 多帧。这里只留 4 帧，是为了能把所有情况都列出来。）

## 第二步：每一帧都写一个字，再把重复的并起来

既然不知道边界在哪，就让每一帧都表个态：我这里正在说哪个字。4 帧就写出 4 个字，比如「你 你 好 好」。

怎么变成「你好」？定一条规则：**连着重复的，并成一个。**

<figure class="fig">
<svg viewBox="0 0 480 196" role="img" aria-label="四帧各写一个字，把连着重复的并成一个，三种写法都得到你好">
<text x="82.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">每帧写一个字</text><text x="352.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">并掉重复之后</text><rect x="8.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="25.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="46.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="63.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="84.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="101.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="122.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="139.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><line x1="176.0" y1="53.0" x2="291.0" y2="53.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M300.0 53.0 L291.8 56.7 L291.8 49.3 z" style="fill:var(--muted)"/><rect x="316.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="333.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="354.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="371.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><line x1="12.0" y1="76.0" x2="76.0" y2="76.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><line x1="88.0" y1="76.0" x2="152.0" y2="76.0" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><rect x="8.0" y="88.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="25.0" y="111.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="46.0" y="88.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="63.0" y="111.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="84.0" y="88.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="101.0" y="111.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="122.0" y="88.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="139.0" y="111.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><line x1="176.0" y1="105.0" x2="291.0" y2="105.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M300.0 105.0 L291.8 108.7 L291.8 101.3 z" style="fill:var(--muted)"/><rect x="316.0" y="88.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="333.0" y="111.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="354.0" y="88.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="371.0" y="111.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><line x1="12.0" y1="128.0" x2="114.0" y2="128.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><rect x="8.0" y="140.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="25.0" y="163.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="46.0" y="140.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="63.0" y="163.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="84.0" y="140.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="101.0" y="163.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="122.0" y="140.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="139.0" y="163.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><line x1="176.0" y1="157.0" x2="291.0" y2="157.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M300.0 157.0 L291.8 160.7 L291.8 153.3 z" style="fill:var(--muted)"/><rect x="316.0" y="140.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="333.0" y="163.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="354.0" y="140.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="371.0" y="163.1" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><line x1="50.0" y1="180.0" x2="152.0" y2="180.0" style="stroke:var(--warn);stroke-width:2.5;fill:none"/>
</svg>
<figcaption>图 2　下面画了横线的，是连着重复、要并成一个的。「你」拖长一点或「好」拖长一点，压出来都是「你好」。</figcaption>
</figure>

这条规则顺手解决了快慢的问题。有人把「你」拖得长，有人把「好」拖得长，每一帧写的不一样，并完都是「你好」。

## 第三步：加一个「空白」

只有这一条规则，会碰到两个麻烦。

**叠字写不出来。** 有人说「妈妈」，4 帧写出「妈 妈 妈 妈」，一并就只剩一个「妈」。不管有多少帧，都写不出「妈妈」。

**停顿没法写。** 说话中间会停一停、吸口气，那几帧里没有字，可每一帧又必须写点什么。

加一个符号就能同时解决这两件事：**空白**，意思是「我这里没有新的字」。下面把它简写成「空」。规则变成两步，先后不能换：

1. 连着重复的，并成一个（几个空白连着，也并成一个）。
2. 把空白全部删掉。

<figure class="fig">
<svg viewBox="0 0 480 146" role="img" aria-label="没有空白时四个妈只能压成一个妈，中间隔一个空白就能留下两个妈">
<text x="82.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">每帧写一个</text><text x="268.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">先并重复</text><text x="420.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">再删空白</text><rect x="8.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="25.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><rect x="46.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="63.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><rect x="84.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="101.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><rect x="122.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="139.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><line x1="166.0" y1="53.0" x2="195.0" y2="53.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M204.0 53.0 L195.8 56.7 L195.8 49.3 z" style="fill:var(--muted)"/><rect x="213.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="230.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><line x1="332.0" y1="53.0" x2="363.0" y2="53.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M372.0 53.0 L363.8 56.7 L363.8 49.3 z" style="fill:var(--muted)"/><rect x="384.0" y="36.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="401.0" y="59.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><rect x="8.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="25.0" y="119.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><rect x="46.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="63.0" y="119.1" font-size="15" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="84.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="101.0" y="119.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><rect x="122.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="139.0" y="119.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><line x1="166.0" y1="113.0" x2="195.0" y2="113.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M204.0 113.0 L195.8 116.7 L195.8 109.3 z" style="fill:var(--muted)"/><rect x="213.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="230.0" y="119.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><rect x="251.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="268.0" y="119.1" font-size="15" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="289.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="306.0" y="119.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><line x1="332.0" y1="113.0" x2="363.0" y2="113.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M372.0 113.0 L363.8 116.7 L363.8 109.3 z" style="fill:var(--muted)"/><rect x="384.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="401.0" y="119.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text><rect x="422.0" y="96.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="439.0" y="119.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">妈</text>
</svg>
<figcaption>图 3　上面一行没有空白，四个「妈」并成一个。下面一行中间隔了一个空白，前后两个「妈」不挨着，就不会被并掉。</figcaption>
</figure>

想写「妈妈」，就在中间隔一个空白：「妈 空 妈 妈」，先并重复得到「妈 空 妈」，再删空白得到「妈妈」。

为什么先后不能换？先删空白的话，「妈 空 妈 妈」变成「妈 妈 妈」，再并重复，又只剩一个「妈」了。

这套「空白 + 两步规则」就是 **CTC**（connectionist temporal classification），2006 年由 Graves 等人提出。

<details class="pause"><summary>停一下：「你 空 你 好」和「空 你 你 好」，压出来各是什么？</summary>

「你 空 你 好」：没有连着重复的，第 1 步什么都不变；删掉空白，得到「你你好」。

「空 你 你 好」：第 1 步把两个连着的「你」并成一个，得到「空 你 好」；删掉空白，得到「你好」。

同样是两个「你」，中间隔不隔空白，结果不一样。

</details>

## 第四步：每一帧给出一组概率

模型不会直接说「这一帧是你」，它给的是概率。编码器输出的每个向量，乘一个矩阵得到每个符号的分数，再过 softmax，变成一组加起来等于 1 的概率。这和文字模型最后一步「给词表里每个 token 打分」一样，只是词表里多了一个「空」。中文模型的词表通常有几千个字，我们的只有三个符号：空、你、好。

假设 4 帧给出的概率是这样（示意数字，后面一直用这一组）：

<figure class="fig">
<svg viewBox="0 0 480 176" role="img" aria-label="四帧各自给空、你、好的概率">
<text x="111.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 1 帧</text><text x="209.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 2 帧</text><text x="307.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 3 帧</text><text x="405.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 4 帧</text><text x="56.0" y="59.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--muted)">空</text><rect x="76.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:var(--muted);opacity:0.122"/><rect x="76.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="111.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="174.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:var(--muted);opacity:0.206"/><rect x="174.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="209.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.3</text><rect x="272.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:var(--muted);opacity:0.164"/><rect x="272.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="307.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="370.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:var(--muted);opacity:0.29"/><rect x="370.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="405.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.5</text><text x="56.0" y="105.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--accent)">你</text><rect x="76.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:var(--accent);opacity:0.416"/><rect x="76.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="111.0" y="105.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.8</text><rect x="174.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:var(--accent);opacity:0.29"/><rect x="174.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="209.0" y="105.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.5</text><rect x="272.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:var(--accent);opacity:0.164"/><rect x="272.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="307.0" y="105.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="370.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:var(--accent);opacity:0.122"/><rect x="370.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="405.0" y="105.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.1</text><text x="56.0" y="151.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--warn)">好</text><rect x="76.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:var(--warn);opacity:0.122"/><rect x="76.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="111.0" y="151.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="174.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:var(--warn);opacity:0.164"/><rect x="174.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="209.0" y="151.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.2</text><rect x="272.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:var(--warn);opacity:0.332"/><rect x="272.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="307.0" y="151.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.6</text><rect x="370.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:var(--warn);opacity:0.248"/><rect x="370.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="405.0" y="151.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">0.4</text>
</svg>
<figcaption>图 4　一列是一帧，加起来是 1。颜色越浓，概率越大。前两帧偏向「你」，第 3 帧偏向「好」，第 4 帧在「空」和「好」之间犹豫。</figcaption>
</figure>

用 $p_t(c)$ 表示第 $t$ 帧给符号 $c$ 的概率。比如 $p_1(\text{你}) = 0.8$，$p_3(\text{好}) = 0.6$。

有了概率，就能算一种写法有多大可能。拿「你 你 好 空」来说，它是在表里从左到右走一条路，每一列挑一格：

<figure class="fig">
<svg viewBox="0 0 480 176" role="img" aria-label="一种写法就是在表里从左走到右的一条路">
<text x="111.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 1 帧</text><text x="209.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 2 帧</text><text x="307.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 3 帧</text><text x="405.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 4 帧</text><text x="56.0" y="59.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--muted)">空</text><rect x="76.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:var(--muted);opacity:0.06"/><rect x="76.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="111.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">0.1</text><rect x="174.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:var(--muted);opacity:0.06"/><rect x="174.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="209.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">0.3</text><rect x="272.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:var(--muted);opacity:0.06"/><rect x="272.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="307.0" y="59.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">0.2</text><rect x="370.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:var(--muted);opacity:0.29"/><rect x="370.0" y="34.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.6"/><text x="405.0" y="59.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.5</text><text x="56.0" y="105.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--accent)">你</text><rect x="76.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:var(--accent);opacity:0.416"/><rect x="76.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.6"/><text x="111.0" y="105.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.8</text><rect x="174.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:var(--accent);opacity:0.29"/><rect x="174.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.6"/><text x="209.0" y="105.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.5</text><rect x="272.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:var(--accent);opacity:0.06"/><rect x="272.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="307.0" y="105.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">0.2</text><rect x="370.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:var(--accent);opacity:0.06"/><rect x="370.0" y="80.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="405.0" y="105.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">0.1</text><text x="56.0" y="151.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--warn)">好</text><rect x="76.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:var(--warn);opacity:0.06"/><rect x="76.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="111.0" y="151.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">0.1</text><rect x="174.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:var(--warn);opacity:0.06"/><rect x="174.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="209.0" y="151.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">0.2</text><rect x="272.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:var(--warn);opacity:0.332"/><rect x="272.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.6"/><text x="307.0" y="151.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0.6</text><rect x="370.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:var(--warn);opacity:0.06"/><rect x="370.0" y="126.0" width="70.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1"/><text x="405.0" y="151.0" font-size="17" text-anchor="middle" style="fill:var(--muted)">0.4</text><line x1="148.0" y1="99.0" x2="164.0" y2="99.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M172.0 99.0 L164.7 102.3 L164.7 95.7 z" style="fill:var(--ok)"/><line x1="246.0" y1="99.0" x2="266.3" y2="137.9" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M270.0 145.0 L263.7 140.0 L269.5 137.0 z" style="fill:var(--ok)"/><line x1="344.0" y1="145.0" x2="366.0" y2="60.7" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M368.0 53.0 L369.3 60.9 L363.0 59.2 z" style="fill:var(--ok)"/>
</svg>
<figcaption>图 5　「你 你 好 空」这种写法，就是每一列挑一格。绿框里的四个数相乘，是这种写法的概率。</figcaption>
</figure>

CTC 规定每一帧各写各的，前一帧写了什么，不影响后一帧的概率。所以四帧一起写成这个样子的概率，就是四个数直接相乘：

$$
\begin{aligned}
&0.8 \times 0.5 \times 0.6 \times 0.5 \\
&= 0.4 \times 0.6 \times 0.5 \\
&= 0.24 \times 0.5 = 0.12
\end{aligned}
$$

「各写各的」这个规定让计算变简单，也埋下了 CTC 最大的短处，第十步再回来说它。

## 第五步：15 种写法，全部加起来

「你 你 好 空」压出来是「你好」，「你 你 好 好」压出来也是「你好」。没有人说过哪一种才对，对我们来说它们都对。所以问题变成：**4 帧里，一共有多少种写法能压成「你好」？**

每帧 3 个选择，4 帧一共 $3^4 = 81$ 种写法。按空白的个数，把能压成「你好」的数出来：

- **没有空白。** 前面几帧写「你」，后面几帧写「好」。「你」可以占 1、2、3 帧，共 3 种。
- **1 个空白。** 剩下 3 帧写字，「你」占 1 帧或 2 帧，2 种。空白可以放在最前、你和好之间、最后，3 种位置。$2 \times 3 = 6$ 种。（空白不能插在两个「你」中间，那样会压成「你你好」。）
- **2 个空白。** 「你」「好」各占 1 帧。两个空白都放在同一处，有最前、中间、最后 3 种；分放在两处，也有 3 种。共 6 种。
- **3 个空白。** 只剩 1 帧，写不下两个字，0 种。

一共 $3 + 6 + 6 = 15$ 种。每一种都像上一步那样乘出概率，从大到小排：

<figure class="fig">
<svg viewBox="0 0 480 440" role="img" aria-label="能压成你好的十五种写法和各自的概率">
<rect x="8.0" y="6.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="6.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="50.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="66.0" y="6.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="79.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="95.0" y="6.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="108.0" y="22.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="136.0" y="8.0" width="260.0" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="402.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.12</text><rect x="8.0" y="33.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="33.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="50.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="66.0" y="33.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="79.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="95.0" y="33.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="35.0" width="208.0" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="350.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.096</text><rect x="8.0" y="60.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="76.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="60.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="50.0" y="76.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="66.0" y="60.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="79.0" y="76.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="95.0" y="60.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="108.0" y="76.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="136.0" y="62.0" width="156.0" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="298.0" y="77.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.072</text><rect x="8.0" y="87.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="87.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="50.0" y="103.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="66.0" y="87.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="79.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="95.0" y="87.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="89.0" width="124.8" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="266.8" y="104.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.0576</text><rect x="8.0" y="114.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="114.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="50.0" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="66.0" y="114.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="79.0" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="95.0" y="114.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="108.0" y="130.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="136.0" y="116.0" width="104.0" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="246.0" y="131.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.048</text><rect x="8.0" y="141.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="157.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="141.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="50.0" y="157.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="66.0" y="141.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="79.0" y="157.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="95.0" y="141.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="157.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="143.0" width="83.2" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="225.2" y="158.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.0384</text><rect x="8.0" y="168.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="184.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="168.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="50.0" y="184.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="66.0" y="168.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="79.0" y="184.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="95.0" y="168.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="184.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="170.0" width="69.3" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="211.3" y="185.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.032</text><rect x="8.0" y="195.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="211.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="195.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="50.0" y="211.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="66.0" y="195.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="79.0" y="211.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="95.0" y="195.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="211.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="197.0" width="69.3" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="211.3" y="212.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.032</text><rect x="8.0" y="222.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="238.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="222.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="50.0" y="238.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="66.0" y="222.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="79.0" y="238.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="95.0" y="222.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="238.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="224.0" width="41.6" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="183.6" y="239.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.0192</text><rect x="8.0" y="249.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="21.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="37.0" y="249.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="50.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="66.0" y="249.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="79.0" y="265.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="95.0" y="249.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="108.0" y="265.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="136.0" y="251.0" width="34.7" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="176.7" y="266.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.016</text><rect x="8.0" y="276.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="21.0" y="292.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="37.0" y="276.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="50.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="66.0" y="276.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="79.0" y="292.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="95.0" y="276.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="108.0" y="292.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="136.0" y="278.0" width="32.5" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="174.5" y="293.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.015</text><rect x="8.0" y="303.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="21.0" y="319.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="37.0" y="303.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="50.0" y="319.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="66.0" y="303.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="79.0" y="319.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="95.0" y="303.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="319.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="305.0" width="26.0" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="168.0" y="320.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.012</text><rect x="8.0" y="330.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="21.0" y="346.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="37.0" y="330.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="50.0" y="346.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="66.0" y="330.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="79.0" y="346.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="95.0" y="330.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="346.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="332.0" width="8.7" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="150.7" y="347.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.004</text><rect x="8.0" y="357.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="21.0" y="373.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="37.0" y="357.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="50.0" y="373.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="66.0" y="357.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="79.0" y="373.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="95.0" y="357.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="373.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="359.0" width="8.7" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="150.7" y="374.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.004</text><rect x="8.0" y="384.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="21.0" y="400.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="37.0" y="384.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.8;stroke-dasharray:3 3"/><text x="50.0" y="400.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">空</text><rect x="66.0" y="384.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="79.0" y="400.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="95.0" y="384.0" width="26.0" height="22.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="108.0" y="400.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">好</text><rect x="136.0" y="386.0" width="5.2" height="18.0" rx="3" style="fill:var(--ok);opacity:0.75"/><text x="147.2" y="401.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.0024</text><line x1="8.0" y1="413.0" x2="472.0" y2="413.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="136.0" y="435.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--ok)">15 种加起来 = 0.5686</text>
</svg>
<figcaption>图 6　能压成「你好」的全部 15 种写法，从大到小排。绿条的长度是这种写法的概率。</figcaption>
</figure>

最可能的一种就是「你 你 好 空」，可它也只有 0.12，占 15 种总和的 $0.12 / 0.5686 = 0.211$，也就是 21.1%。只看这一种，会以为模型没什么把握。其实它的把握分散在 15 种写法里，加起来有 0.5686。写成式子：

$$
\begin{aligned}
P(\text{你好}) &= \sum_{\text{15 种写法}} \ \prod_{t=1}^{4} p_t(c_t) \\
&= 0.5686
\end{aligned}
$$

$c_t$ 是这种写法在第 $t$ 帧写的符号，$\prod$ 是「全部乘起来」，$\sum$ 是「全部加起来」：每种写法内部四个数相乘，15 种写法之间相加。

剩下的 66 种写法，压出来是另外 14 种结果，一共分走 0.4314。其中最多的是「你」（0.1272）和「你好你」（0.0734）。

<details class="pause"><summary>停一下：4 帧里，能压成「你你」的写法有几种？</summary>

两个「你」之间一定要有空白，不然会并成一个。最少要 3 帧：「你 空 你」。多出来的 1 帧，可以再写一个空白，放在最前、中间或最后：「空 你 空 你」「你 空 空 你」「你 空 你 空」。也可以重复一个「你」：「你 你 空 你」「你 空 你 你」。一共 5 种。

比「你好」的 15 种少得多，因为中间那个空白是必须有的。

</details>

## 第六步：训练就是让这个和变大

这段声音说的就是「你好」，所以 $P(\text{你好})$ 越大越好。和预训练那一讲一样，取对数、加负号，变成要往下压的损失：

$$
\begin{aligned}
L &= -\ln P(\text{你好}) \\
&= -\ln 0.5686 = 0.565
\end{aligned}
$$

算这个损失，只用到了「这段声音说的是你好」这一句话。哪几帧是「你」，从头到尾没有问过。

可是每一帧总得知道自己该往哪边改。预训练里，每个位置有一个标准答案 $y$（正确的 token 是 1，其他是 0），分数的梯度是 $p - y$。这里每一帧没有标准答案，怎么办？

让 15 种写法来投票。每种写法占总和的一份，比如「你 你 好 空」占 21.1%。看第 2 帧：15 种里有 8 种在第 2 帧写了「你」，把它们的概率加起来，再除以总和：

$$
\begin{aligned}
&0.12 + 0.096 + 0.032 + 0.032 \\
&\quad + 0.015 + 0.012 \\
&\quad + 0.004 + 0.004 = 0.315
\end{aligned}
$$

$$
\frac{ 0.315 }{ 0.5686 } = 0.554
$$

意思是：已经知道整句话是「你好」了，那么第 2 帧写「你」的可能性是 0.554。同样算出第 2 帧写「空」的份额是 0.266，写「好」的是 0.180，三个加起来是 1。

四帧都这样算：

| 帧 | 现在的 $p$（空、你、好） | 份额（空、你、好） |
| --- | --- | --- |
| 1 | 0.1、0.8、0.1 | 0.066、0.934、0 |
| 2 | 0.3、0.5、0.2 | 0.266、0.554、0.180 |
| 3 | 0.2、0.2、0.6 | 0.125、0.068、0.807 |
| 4 | 0.5、0.1、0.4 | 0.477、0、0.523 |

<figure class="fig">
<svg viewBox="0 0 480 252" role="img" aria-label="每一帧现在的概率和该占的份额对比">
<rect x="22.0" y="184.0" width="42.0" height="16.0" rx="0" style="fill:var(--line);opacity:1"/><rect x="22.0" y="56.0" width="42.0" height="128.0" rx="0" style="fill:var(--accent);opacity:0.8"/><rect x="22.0" y="40.0" width="42.0" height="16.0" rx="0" style="fill:var(--warn);opacity:0.8"/><text x="43.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">现在</text><rect x="70.0" y="189.5" width="42.0" height="10.5" rx="0" style="fill:var(--line);opacity:1"/><rect x="70.0" y="40.0" width="42.0" height="149.5" rx="0" style="fill:var(--accent);opacity:0.8"/><text x="91.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">份额</text><text x="67.0" y="242.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 1 帧</text><rect x="138.0" y="152.0" width="42.0" height="48.0" rx="0" style="fill:var(--line);opacity:1"/><rect x="138.0" y="72.0" width="42.0" height="80.0" rx="0" style="fill:var(--accent);opacity:0.8"/><rect x="138.0" y="40.0" width="42.0" height="32.0" rx="0" style="fill:var(--warn);opacity:0.8"/><text x="159.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">现在</text><rect x="186.0" y="157.5" width="42.0" height="42.5" rx="0" style="fill:var(--line);opacity:1"/><rect x="186.0" y="68.8" width="42.0" height="88.6" rx="0" style="fill:var(--accent);opacity:0.8"/><rect x="186.0" y="40.0" width="42.0" height="28.8" rx="0" style="fill:var(--warn);opacity:0.8"/><text x="207.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">份额</text><text x="183.0" y="242.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 2 帧</text><rect x="254.0" y="168.0" width="42.0" height="32.0" rx="0" style="fill:var(--line);opacity:1"/><rect x="254.0" y="136.0" width="42.0" height="32.0" rx="0" style="fill:var(--accent);opacity:0.8"/><rect x="254.0" y="40.0" width="42.0" height="96.0" rx="0" style="fill:var(--warn);opacity:0.8"/><text x="275.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">现在</text><rect x="302.0" y="180.0" width="42.0" height="20.0" rx="0" style="fill:var(--line);opacity:1"/><rect x="302.0" y="169.2" width="42.0" height="10.8" rx="0" style="fill:var(--accent);opacity:0.8"/><rect x="302.0" y="40.0" width="42.0" height="129.2" rx="0" style="fill:var(--warn);opacity:0.8"/><text x="323.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">份额</text><text x="299.0" y="242.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 3 帧</text><rect x="370.0" y="120.0" width="42.0" height="80.0" rx="0" style="fill:var(--line);opacity:1"/><rect x="370.0" y="104.0" width="42.0" height="16.0" rx="0" style="fill:var(--accent);opacity:0.8"/><rect x="370.0" y="40.0" width="42.0" height="64.0" rx="0" style="fill:var(--warn);opacity:0.8"/><text x="391.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">现在</text><rect x="418.0" y="123.7" width="42.0" height="76.3" rx="0" style="fill:var(--line);opacity:1"/><rect x="418.0" y="40.0" width="42.0" height="83.7" rx="0" style="fill:var(--warn);opacity:0.8"/><text x="439.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">份额</text><text x="415.0" y="242.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 4 帧</text><rect x="150.0" y="6.0" width="14.0" height="14.0" rx="3" style="fill:var(--line)"/><text x="170.0" y="19.0" font-size="15" text-anchor="start" style="fill:var(--fg)">空</text><rect x="216.0" y="6.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="236.0" y="19.0" font-size="15" text-anchor="start" style="fill:var(--fg)">你</text><rect x="282.0" y="6.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="302.0" y="19.0" font-size="15" text-anchor="start" style="fill:var(--fg)">好</text>
</svg>
<figcaption>图 7　每一帧两根柱子：左边是模型现在给的概率，右边是 15 种写法算出来的份额。训练就是让左边往右边靠。看第 1 帧：橙色没有了；第 4 帧：蓝色没有了。</figcaption>
</figure>

第 1 帧写「好」的份额是 0：「好」前面必须先有「你」，第 1 帧就写「好」，怎么也压不成「你好」。同样，第 4 帧不可能还在写「你」。

这组份额就顶替了标准答案的位置。每一帧分数的梯度是：

$$
\text{梯度} = \text{现在的概率} - \text{份额}
$$

第 2 帧「你」这一格是 $0.5 - 0.554 = -0.054$，是负的，下降时要减去它，分数就会升。可以拿真实的损失核对：把这一格的分数加 0.01，重新算一遍总和与损失，从 0.56458 变成 0.56404，降了 0.00054，和 $0.054 \times 0.01 = 0.00054$ 对上了。

四帧的分数都按梯度走一步（学习率取 1），也就是每个分数减去自己的梯度，再过一次 softmax。第 2 帧的「空、你、好」就从 0.3、0.5、0.2 变成 0.286、0.521、0.193，往份额那边靠了一点。四帧都挪完，$P(\text{你好})$ 从 0.5686 涨到 0.638。

所以 CTC 训练是一个循环：模型用现在的概率，算出每一帧「多半该写什么」；照着改一点；概率变了，再算一遍。对齐是它自己慢慢摸出来的，不用人标。

## 第七步：1,500 帧列不完，改成填表

4 帧只有 15 种写法，可以列。真实的声音呢？

- 1 s，50 帧，4 个字：1,040,465,790 种写法。
- 30 s，1,500 帧，120 个字：写法的条数是一个 294 位数。

（都按相邻两个字不相同来数。）

列不完，但也不用列。「你 你 好 空」和「你 你 好 好」前三帧一模一样，前三个数的乘积只需要算一次。《AI 写代码是怎么回事》那一讲算 diff 时填过一张表：每格只用旁边已经填好的格子，填完就有答案。这里用的是同一类办法。

**先排好行。** 在「你好」的前面、中间、后面都插上「空」，得到 5 行：空、你、空、好、空。列就是 4 帧。

于是每一种写法，都是表里一条从左走到右的路。每过一帧，往右挪一列，同时可以留在本行（接着写同一个符号），也可以往下走。

**再说好每格记什么。** 第 $s$ 行、第 $t$ 列的格子记作 $\alpha_{s,t}$（$\alpha$ 读作 alpha），意思是：**只看前 $t$ 帧，正好写到第 $s$ 行，所有这样的写法的概率加起来是多少。**

**第 1 列。** 第 1 帧只能写开头的「空」，或者直接写「你」，所以是 $p_1(\text{空}) = 0.1$ 和 $p_1(\text{你}) = 0.8$，下面三行都是 0。

**后面的列。** 一格的数，先把上一列里能走到这一格的几格加起来，再乘上这一帧写这个符号的概率。能从哪几格来，分两种情况：

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="填表时一格的数从上一列的哪几格来">
<text x="108.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">这一行是字：最多三格</text><text x="65.0" y="44.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 2 帧</text><text x="183.0" y="44.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 3 帧</text><text x="28.0" y="76.0" font-size="16" text-anchor="end" style="fill:var(--muted)">空</text><rect x="38.0" y="54.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="65.0" y="75.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.03</text><rect x="156.0" y="54.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="28.0" y="118.0" font-size="16" text-anchor="end" style="fill:var(--accent)">你</text><rect x="38.0" y="96.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="65.0" y="117.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.45</text><rect x="156.0" y="96.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="28.0" y="160.0" font-size="16" text-anchor="end" style="fill:var(--muted)">空</text><rect x="38.0" y="138.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="65.0" y="159.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.24</text><rect x="156.0" y="138.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="28.0" y="202.0" font-size="16" text-anchor="end" style="fill:var(--warn)">好</text><rect x="38.0" y="180.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="65.0" y="201.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.16</text><rect x="156.0" y="180.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.6"/><text x="183.0" y="201.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.51</text><text x="28.0" y="244.0" font-size="16" text-anchor="end" style="fill:var(--muted)">空</text><rect x="38.0" y="222.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="65.0" y="243.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="156.0" y="222.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><line x1="94.0" y1="112.0" x2="147.4" y2="179.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M153.0 186.0 L145.0 181.9 L150.7 177.3 z" style="fill:var(--ok)"/><line x1="94.0" y1="154.0" x2="145.4" y2="186.2" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M153.0 191.0 L144.1 189.7 L148.0 183.5 z" style="fill:var(--ok)"/><line x1="94.0" y1="196.0" x2="144.0" y2="196.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M153.0 196.0 L144.8 199.7 L144.8 192.3 z" style="fill:var(--ok)"/><text x="354.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">这一行是空：最多两格</text><text x="311.0" y="44.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 2 帧</text><text x="429.0" y="44.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 3 帧</text><text x="274.0" y="76.0" font-size="16" text-anchor="end" style="fill:var(--muted)">空</text><rect x="284.0" y="54.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="311.0" y="75.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.03</text><rect x="402.0" y="54.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="274.0" y="118.0" font-size="16" text-anchor="end" style="fill:var(--accent)">你</text><rect x="284.0" y="96.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="311.0" y="117.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.45</text><rect x="402.0" y="96.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="274.0" y="160.0" font-size="16" text-anchor="end" style="fill:var(--muted)">空</text><rect x="284.0" y="138.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="311.0" y="159.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0.24</text><rect x="402.0" y="138.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.6"/><text x="429.0" y="159.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.138</text><text x="274.0" y="202.0" font-size="16" text-anchor="end" style="fill:var(--warn)">好</text><rect x="284.0" y="180.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="311.0" y="201.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.16</text><rect x="402.0" y="180.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="274.0" y="244.0" font-size="16" text-anchor="end" style="fill:var(--muted)">空</text><rect x="284.0" y="222.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="311.0" y="243.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="402.0" y="222.0" width="54.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><line x1="340.0" y1="112.0" x2="391.4" y2="144.2" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M399.0 149.0 L390.1 147.7 L394.0 141.5 z" style="fill:var(--ok)"/><line x1="340.0" y1="154.0" x2="390.0" y2="154.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M399.0 154.0 L390.8 157.7 L390.8 150.3 z" style="fill:var(--ok)"/><line x1="340.0" y1="70.0" x2="399.0" y2="145.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><line x1="358.8" y1="95.5" x2="370.8" y2="107.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="358.8" y1="107.5" x2="370.8" y2="95.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/>
</svg>
<figcaption>图 8　绿框是正在填的一格，绿箭头指出它从上一列的哪几格来。左边是「好」这一行，三格都能来。右边是中间的「空」，最上面那格不能来：那样就把「你」跳过去了。</figcaption>
</figure>

- **这一行是字**（看左图，「好」这一行）：可以从本行来（上一帧也在写「好」），从上面的「空」来，也可以跳过「空」，从「你」直接来。一共三格。
- **这一行是空**（看右图，中间的「空」）：可以从本行来，或者从刚写完的「你」来。不能从更上面的「空」来，那样就把「你」跳过去，漏了一个字。一共两格。

把第 3 帧这两格算出来：

$$
\begin{aligned}
\alpha_{4,3} &= (0.45 + 0.24 + 0.16) \times 0.6 \\
&= 0.85 \times 0.6 = 0.51
\end{aligned}
$$

$$
\begin{aligned}
\alpha_{3,3} &= (0.45 + 0.24) \times 0.2 \\
&= 0.69 \times 0.2 = 0.138
\end{aligned}
$$

写成一般的式子，$z_s$ 是第 $s$ 行的符号：

$$
\alpha_{s,t} = (\text{能来的几格之和}) \times p_t(z_s)
$$

照这样一列一列填满：

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="填满的五行四列表格，最后两格相加得到 0.5686">
<text x="107.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 1 帧</text><text x="195.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 2 帧</text><text x="283.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 3 帧</text><text x="371.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 4 帧</text><text x="48.0" y="60.0" font-size="17" text-anchor="end" style="fill:var(--muted)">空</text><rect x="66.0" y="34.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="107.0" y="59.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.1</text><rect x="154.0" y="34.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="195.0" y="59.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.03</text><rect x="242.0" y="34.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="283.0" y="59.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.006</text><rect x="330.0" y="34.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="371.0" y="59.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.003</text><text x="48.0" y="104.0" font-size="17" text-anchor="end" style="fill:var(--accent)">你</text><rect x="66.0" y="78.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="107.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.8</text><rect x="154.0" y="78.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="195.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.45</text><rect x="242.0" y="78.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="283.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.096</text><rect x="330.0" y="78.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="371.0" y="103.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.0102</text><text x="48.0" y="148.0" font-size="17" text-anchor="end" style="fill:var(--muted)">空</text><rect x="66.0" y="122.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="107.0" y="147.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="154.0" y="122.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="195.0" y="147.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.24</text><rect x="242.0" y="122.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="283.0" y="147.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.138</text><rect x="330.0" y="122.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="371.0" y="147.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.117</text><text x="48.0" y="192.0" font-size="17" text-anchor="end" style="fill:var(--warn)">好</text><rect x="66.0" y="166.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="107.0" y="191.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="154.0" y="166.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="195.0" y="191.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.16</text><rect x="242.0" y="166.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="283.0" y="191.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.51</text><rect x="330.0" y="166.0" width="82.0" height="38.0" rx="5" style="fill:var(--ok);opacity:0.16"/><rect x="330.0" y="166.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.4"/><text x="371.0" y="191.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.2976</text><text x="48.0" y="236.0" font-size="17" text-anchor="end" style="fill:var(--muted)">空</text><rect x="66.0" y="210.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="107.0" y="235.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="154.0" y="210.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="195.0" y="235.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="242.0" y="210.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="283.0" y="235.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.032</text><rect x="330.0" y="210.0" width="82.0" height="38.0" rx="5" style="fill:var(--ok);opacity:0.16"/><rect x="330.0" y="210.0" width="82.0" height="38.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.4"/><text x="371.0" y="235.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0.271</text><polyline points="418.0,185.0 427.0,185.0 427.0,229.0 418.0,229.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="412.0" y="272.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--ok)">0.2976 + 0.271 = 0.5686</text>
</svg>
<figcaption>图 9　一列一列从左往右填。最后一列里，停在「好」或停在「好」后面的「空」，都算把话写完了，两格加起来就是答案。</figcaption>
</figure>

说完一句话，可以停在「好」，也可以在「好」后面再空一会儿，所以答案是最后一列最下面两格相加：$ 0.2976 + 0.271 = 0.5686$，和 15 种写法一个个加出来的一模一样。

换成 30 s、120 个字：$2 \times 120 + 1 = 241$ 行，1,500 列，一共 361,500 格。每格最多加两次、乘一次，总共不到 1,084,500 次运算。条数有 294 位的写法，一百万次出头的运算就全算进去了。

（第六步的份额也能这样算：从左往右填一张，再从右往左填一张、只算这一帧之后的部分，把两张表同一格的数乘起来，就是「经过这一格的所有写法」的总和。）

有一种情况要多留意：**前后两个字相同**，比如「妈妈」。从上一个「妈」不能跳过空白直接到下一个「妈」，那两个会并成一个。所以这时「字」那一行也只能从两格来。

<details class="pause"><summary>停一下：说「妈妈」，至少要几帧才写得下？如果声音只有 2 帧，表里的答案会是多少？</summary>

两个「妈」中间必须有一个空白，至少 3 帧。只有 2 帧时，没有一种写法能压成「妈妈」，走不到最后两格，答案是 0。

一般地，CTC 每一帧最多写出一个字，所以字数不能比帧数多，叠字还要再各加 1 帧。

</details>

## 第八步：真的训一个，看对齐怎么长出来

说「对齐是它自己摸出来的」，不如真的看一次。实验 04 里有一个能在网页里训练的小模型：

- **声音**：用三种音调当三个「字」，低（400 Hz）、中（800 Hz）、高（1,600 Hz）。每段 0.64 s，32 帧，里面有 2 到 4 个音，长短、间隔都是随机的，再混进一些噪声。每一帧像上一讲那样，拿 8 条不同快慢的余弦和正弦去问，得到 8 个强度。
- **模型**：每一帧看自己和前后各 3 帧，$7 \times 8 = 56$ 个数进去，经过 24 个神经元，出来「空、低、中、高」4 个概率。一共 1,468 个参数。
- **训练数据**：200 段声音，每段只配一行字，比如「中低低」。没有任何时刻。

损失就是上面算的那一个。同一段没参加训练的声音，看它在四个时刻每一帧的概率：

<figure class="fig">
<svg viewBox="0 0 480 384" role="img" aria-label="训练到四个时刻时，每一帧写空、低、中、高的概率">
<text x="52.0" y="24.0" font-size="14" text-anchor="end" style="fill:var(--muted)">真实</text><rect x="85.5" y="8.0" width="63.8" height="24.0" rx="4" style="fill:var(--warn);opacity:0.85"/><text x="117.4" y="26" font-size="16" text-anchor="middle" style="fill:var(--bg)">中</text><rect x="174.8" y="8.0" width="76.5" height="24.0" rx="4" style="fill:var(--accent);opacity:0.85"/><text x="213.0" y="26" font-size="16" text-anchor="middle" style="fill:var(--bg)">低</text><rect x="289.5" y="8.0" width="102.0" height="24.0" rx="4" style="fill:var(--accent);opacity:0.85"/><text x="340.5" y="26" font-size="16" text-anchor="middle" style="fill:var(--bg)">低</text><line x1="60.0" y1="106.0" x2="468.0" y2="106.0" style="stroke:var(--line);stroke-width:1.3;fill:none"/><line x1="60.0" y1="44.0" x2="468.0" y2="44.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 4;fill:none"/><text x="52.0" y="72.0" font-size="15" text-anchor="end" style="fill:var(--fg)">0 步</text><text x="52.0" y="108.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="52.0" y="52.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><polyline points="66.4,91.5 79.1,90.7 91.9,91.4 104.6,90.7 117.4,90.6 130.1,88.6 142.9,91.0 155.6,92.3 168.4,92.7 181.1,92.8 193.9,91.5 206.6,91.5 219.4,89.6 232.1,88.1 244.9,88.4 257.6,89.3 270.4,92.6 283.1,92.9 295.9,92.6 308.6,91.5 321.4,91.0 334.1,90.3 346.9,90.4 359.6,89.6 372.4,88.4 385.1,87.9 397.9,89.1 410.6,89.1 423.4,90.3 436.1,90.2 448.9,90.8 461.6,91.2" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><polyline points="66.4,89.8 79.1,91.1 91.9,91.5 104.6,92.4 117.4,93.7 130.1,95.2 142.9,92.3 155.6,90.7 168.4,90.7 181.1,91.0 193.9,90.8 206.6,93.2 219.4,93.7 232.1,94.1 244.9,93.6 257.6,90.8 270.4,89.0 283.1,87.4 295.9,89.7 308.6,90.3 321.4,91.7 334.1,91.8 346.9,91.4 359.6,92.7 372.4,92.6 385.1,92.4 397.9,91.7 410.6,90.7 423.4,89.7 436.1,90.0 448.9,89.5 461.6,89.3" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><polyline points="66.4,90.8 79.1,92.2 91.9,91.6 104.6,90.5 117.4,88.6 130.1,91.2 142.9,90.4 155.6,90.2 168.4,90.4 181.1,93.5 193.9,92.9 206.6,93.6 219.4,94.0 232.1,95.2 244.9,93.9 257.6,92.5 270.4,92.7 283.1,89.0 295.9,92.3 308.6,92.1 321.4,92.9 334.1,93.7 346.9,93.0 359.6,93.0 372.4,92.5 385.1,93.5 397.9,91.5 410.6,92.2 423.4,90.4 436.1,90.2 448.9,89.4 461.6,89.2" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><polyline points="66.4,89.9 79.1,87.9 91.9,87.5 104.6,88.4 117.4,89.1 130.1,86.9 142.9,88.4 155.6,88.8 168.4,88.2 181.1,84.7 193.9,86.8 206.6,83.7 219.4,84.8 232.1,84.6 244.9,86.1 257.6,89.4 270.4,87.8 283.1,92.6 295.9,87.4 308.6,88.1 321.4,86.3 334.1,86.1 346.9,87.2 359.6,86.7 372.4,88.5 385.1,88.2 397.9,89.6 410.6,90.1 423.4,91.6 436.1,91.6 448.9,92.3 461.6,92.3" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><line x1="60.0" y1="190.0" x2="468.0" y2="190.0" style="stroke:var(--line);stroke-width:1.3;fill:none"/><line x1="60.0" y1="128.0" x2="468.0" y2="128.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 4;fill:none"/><text x="52.0" y="156.0" font-size="15" text-anchor="end" style="fill:var(--fg)">20 步</text><text x="52.0" y="192.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="52.0" y="136.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><polyline points="66.4,130.1 79.1,129.9 91.9,129.8 104.6,129.4 117.4,129.5 130.1,129.1 142.9,129.4 155.6,129.5 168.4,129.3 181.1,130.1 193.9,131.9 206.6,130.9 219.4,130.2 232.1,129.3 244.9,129.2 257.6,128.9 270.4,129.3 283.1,129.4 295.9,129.4 308.6,129.5 321.4,129.2 334.1,129.1 346.9,129.2 359.6,128.8 372.4,128.8 385.1,128.7 397.9,128.5 410.6,128.5 423.4,128.6 436.1,129.0 448.9,130.1 461.6,130.9" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><polyline points="66.4,189.2 79.1,189.3 91.9,189.4 104.6,189.6 117.4,189.6 130.1,189.7 142.9,189.5 155.6,189.4 168.4,189.4 181.1,188.8 193.9,187.5 206.6,188.2 219.4,188.7 232.1,189.3 244.9,189.4 257.6,189.5 270.4,189.3 283.1,189.2 295.9,189.2 308.6,189.2 321.4,189.3 334.1,189.4 346.9,189.3 359.6,189.6 372.4,189.6 385.1,189.7 397.9,189.8 410.6,189.8 423.4,189.8 436.1,189.6 448.9,189.2 461.6,188.9" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><polyline points="66.4,188.8 79.1,188.9 91.9,188.9 104.6,189.1 117.4,189.0 130.1,189.3 142.9,189.1 155.6,189.2 168.4,189.4 181.1,189.2 193.9,188.7 206.6,189.0 219.4,189.2 232.1,189.5 244.9,189.5 257.6,189.6 270.4,189.5 283.1,189.5 295.9,189.5 308.6,189.4 321.4,189.5 334.1,189.6 346.9,189.5 359.6,189.6 372.4,189.7 385.1,189.7 397.9,189.8 410.6,189.8 423.4,189.8 436.1,189.6 448.9,189.1 461.6,188.8" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><polyline points="66.4,189.8 79.1,189.9 91.9,189.9 104.6,189.9 117.4,189.9 130.1,189.9 142.9,189.9 155.6,189.9 168.4,189.9 181.1,189.9 193.9,189.8 206.6,189.9 219.4,189.9 232.1,189.9 244.9,189.9 257.6,189.9 270.4,189.9 283.1,189.9 295.9,189.9 308.6,189.9 321.4,189.9 334.1,190.0 346.9,189.9 359.6,190.0 372.4,190.0 385.1,190.0 397.9,189.9 410.6,189.9 423.4,189.9 436.1,189.8 448.9,189.6 461.6,189.4" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><line x1="60.0" y1="274.0" x2="468.0" y2="274.0" style="stroke:var(--line);stroke-width:1.3;fill:none"/><line x1="60.0" y1="212.0" x2="468.0" y2="212.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 4;fill:none"/><text x="52.0" y="240.0" font-size="15" text-anchor="end" style="fill:var(--fg)">100 步</text><text x="52.0" y="276.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="52.0" y="220.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><polyline points="66.4,213.3 79.1,215.2 91.9,220.6 104.6,226.4 117.4,231.8 130.1,227.6 142.9,223.9 155.6,215.6 168.4,227.0 181.1,242.8 193.9,257.0 206.6,243.0 219.4,228.0 232.1,215.5 244.9,212.9 257.6,212.5 270.4,214.6 283.1,228.6 295.9,239.6 308.6,236.4 321.4,228.3 334.1,222.2 346.9,222.2 359.6,216.3 372.4,213.4 385.1,212.5 397.9,212.1 410.6,212.1 423.4,212.1 436.1,212.2 448.9,212.5 461.6,212.9" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><polyline points="66.4,273.9 79.1,273.9 91.9,273.9 104.6,273.9 117.4,273.9 130.1,273.9 142.9,273.8 155.6,273.0 168.4,259.5 181.1,243.6 193.9,229.5 206.6,243.4 219.4,258.4 232.1,270.7 244.9,273.3 257.6,273.5 270.4,271.5 283.1,257.6 295.9,246.8 308.6,249.9 321.4,258.0 334.1,264.0 346.9,264.0 359.6,269.9 372.4,272.8 385.1,273.6 397.9,273.9 410.6,274.0 423.4,274.0 436.1,274.0 448.9,273.9 461.6,273.7" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><polyline points="66.4,272.8 79.1,270.9 91.9,265.5 104.6,259.7 117.4,254.4 130.1,258.6 142.9,262.3 155.6,271.5 168.4,273.5 181.1,273.7 193.9,273.7 206.6,273.7 219.4,273.7 232.1,273.8 244.9,273.9 257.6,273.9 270.4,273.9 283.1,273.8 295.9,273.8 308.6,273.7 321.4,273.8 334.1,273.8 346.9,273.8 359.6,273.8 372.4,273.8 385.1,273.9 397.9,274.0 410.6,274.0 423.4,274.0 436.1,273.9 448.9,273.8 461.6,273.6" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><polyline points="66.4,274.0 79.1,274.0 91.9,274.0 104.6,274.0 117.4,274.0 130.1,274.0 142.9,274.0 155.6,274.0 168.4,274.0 181.1,273.9 193.9,273.9 206.6,273.9 219.4,273.9 232.1,274.0 244.9,274.0 257.6,274.0 270.4,274.0 283.1,273.9 295.9,273.9 308.6,273.9 321.4,274.0 334.1,274.0 346.9,274.0 359.6,274.0 372.4,274.0 385.1,274.0 397.9,274.0 410.6,274.0 423.4,274.0 436.1,273.9 448.9,273.8 461.6,273.8" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><line x1="60.0" y1="358.0" x2="468.0" y2="358.0" style="stroke:var(--line);stroke-width:1.3;fill:none"/><line x1="60.0" y1="296.0" x2="468.0" y2="296.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:2 4;fill:none"/><text x="52.0" y="324.0" font-size="15" text-anchor="end" style="fill:var(--fg)">400 步</text><text x="52.0" y="360.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="52.0" y="304.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><polyline points="66.4,296.0 79.1,296.0 91.9,296.0 104.6,296.1 117.4,356.4 130.1,357.9 142.9,357.6 155.6,296.3 168.4,355.4 181.1,358.0 193.9,358.0 206.6,355.7 219.4,296.5 232.1,296.0 244.9,296.0 257.6,296.0 270.4,296.0 283.1,297.1 295.9,357.6 308.6,354.9 321.4,297.4 334.1,296.1 346.9,296.1 359.6,296.0 372.4,296.0 385.1,296.0 397.9,296.0 410.6,296.0 423.4,296.0 436.1,296.0 448.9,296.0 461.6,296.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><polyline points="66.4,358.0 79.1,358.0 91.9,358.0 104.6,358.0 117.4,358.0 130.1,358.0 142.9,358.0 155.6,357.9 168.4,298.6 181.1,296.0 193.9,296.0 206.6,298.4 219.4,357.5 232.1,358.0 244.9,358.0 257.6,358.0 270.4,358.0 283.1,356.9 295.9,296.4 308.6,299.1 321.4,356.6 334.1,357.9 346.9,357.9 359.6,358.0 372.4,358.0 385.1,358.0 397.9,358.0 410.6,358.0 423.4,358.0 436.1,358.0 448.9,358.0 461.6,358.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><polyline points="66.4,358.0 79.1,358.0 91.9,358.0 104.6,357.9 117.4,297.6 130.1,296.1 142.9,296.4 155.6,357.8 168.4,358.0 181.1,358.0 193.9,358.0 206.6,358.0 219.4,358.0 232.1,358.0 244.9,358.0 257.6,358.0 270.4,358.0 283.1,358.0 295.9,358.0 308.6,358.0 321.4,358.0 334.1,358.0 346.9,358.0 359.6,358.0 372.4,358.0 385.1,358.0 397.9,358.0 410.6,358.0 423.4,358.0 436.1,358.0 448.9,358.0 461.6,358.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><polyline points="66.4,358.0 79.1,358.0 91.9,358.0 104.6,358.0 117.4,358.0 130.1,358.0 142.9,358.0 155.6,358.0 168.4,358.0 181.1,358.0 193.9,358.0 206.6,358.0 219.4,358.0 232.1,358.0 244.9,358.0 257.6,358.0 270.4,358.0 283.1,358.0 295.9,358.0 308.6,358.0 321.4,358.0 334.1,358.0 346.9,358.0 359.6,358.0 372.4,358.0 385.1,358.0 397.9,358.0 410.6,358.0 423.4,358.0 436.1,358.0 448.9,358.0 461.6,358.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/>
</svg>
<figcaption>图 10　最上面是这段声音真实的样子，模型看不到。下面四格是训练到 0、20、100、400 步时，32 帧各自的概率：灰线是「空」，蓝、橙、绿是低、中、高。到 400 步，每个音只在一小段里冒出一个尖峰。</figcaption>
</figure>

**第 0 步**，参数是随机的，四条线都挤在 0.25 附近，每一帧写什么全凭运气。

**第 20 步**，这一段全写「空」。低和中它还分不清（高音已经开始认得了，只是这一段里没有），但已经发现多写「空」很划算：假如完全不听声音，每一帧都给同样的概率，那么四个符号平分时，平均损失是 31.1；把 0.91 都给「空」，损失就只有 4.5。这一条不用听声音就能学会，再往下降就得靠听了。

**第 100 步**，开始有起伏了：该有音的地方，彩色的线拱起来，灰线凹下去。不过大多还没超过「空」。

**第 400 步**，每个音一个尖峰，中间都是「空」。拿 50 段没训练过的声音来考，有 46 段整段写对。

看第 400 步有两处值得留意。第一，这三个音真实长度是 5、6、8 帧，模型分别只写了 3、4、2 帧的字，别的都写「空」。规则允许这样：一个字写 1 帧就够了。位置也不完全准，第二个音的尖峰比声音本身早了 1 帧。真实的 CTC 模型也常常这样，一个尖峰接一个尖峰。所以尖峰只能说明这个字大概在哪，不能告诉你它从哪一帧开始、到哪一帧结束。

第二，后面两个音都是「低」。模型在它们之间写了「空」，没有并成一个。

## 第九步：把文字读出来

训练好了，来一段新的声音，每一帧又是一组概率。怎么得到文字？

最快的办法：**每帧挑概率最大的符号，再压缩。** 我们的 4 帧，挑出来是「你 你 好 空」，压成「你好」，对了。

但逐帧挑最大的，得到的不一定是概率最大的那句话。换一个更小的例子：只有 2 帧，说话的人含糊地「好」了一声，两帧都是「空」0.6、「好」0.4。

<figure class="fig">
<svg viewBox="0 0 480 152" role="img" aria-label="逐帧挑最大的得到空，按整句求和好占 0.64">
<text x="96.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">两帧的概率</text><text x="330.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">两句话各占多少</text><text x="80.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 1 帧</text><rect x="53.0" y="58.0" width="54.0" height="36.0" rx="5" style="fill:var(--line);opacity:0.55"/><rect x="53.0" y="58.0" width="54.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:2.2"/><text x="80.0" y="82.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.6</text><rect x="53.0" y="102.0" width="54.0" height="36.0" rx="5" style="fill:var(--warn);opacity:0.3"/><text x="80.0" y="126.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="142.0" y="48.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 2 帧</text><rect x="115.0" y="58.0" width="54.0" height="36.0" rx="5" style="fill:var(--line);opacity:0.55"/><rect x="115.0" y="58.0" width="54.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:2.2"/><text x="142.0" y="82.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.6</text><rect x="115.0" y="102.0" width="54.0" height="36.0" rx="5" style="fill:var(--warn);opacity:0.3"/><text x="142.0" y="126.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0.4</text><text x="40.0" y="82.0" font-size="16" text-anchor="end" style="fill:var(--muted)">空</text><text x="40.0" y="126.0" font-size="16" text-anchor="end" style="fill:var(--warn)">好</text><text x="262.0" y="82.0" font-size="15" text-anchor="end" style="fill:var(--muted)">没字</text><rect x="270.0" y="58.0" width="82.8" height="36.0" rx="3" style="fill:var(--line)"/><text x="358.8" y="82.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.36</text><text x="262.0" y="126.0" font-size="16" text-anchor="end" style="fill:var(--warn)">好</text><rect x="270.5" y="102.0" width="53.7" height="36.0" rx="3" style="fill:var(--warn);opacity:0.45"/><text x="297.6" y="125.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">好空</text><rect x="325.7" y="102.0" width="53.7" height="36.0" rx="3" style="fill:var(--warn);opacity:0.45"/><text x="352.8" y="125.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">空好</text><rect x="380.9" y="102.0" width="35.3" height="36.0" rx="3" style="fill:var(--warn);opacity:0.45"/><text x="398.8" y="125.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">好好</text><text x="423.2" y="126.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">0.64</text>
</svg>
<figcaption>图 11　左边粗框是逐帧挑的结果，两帧都挑了「空」。右边按整句算：「好」有三种写法，加起来 0.64，比什么都没有的 0.36 大。</figcaption>
</figure>

逐帧挑：两帧都挑「空」，压出来什么都没有，这个字就**漏了**。

按整句算：

- 什么都没说，只有「空 空」一种写法：$0.6 \times 0.6 = 0.36$。
- 说了「好」，有三种写法：「好 空」$0.4 \times 0.6 = 0.24$，「空 好」$0.6 \times 0.4 = 0.24$，「好 好」$0.4 \times 0.4 = 0.16$，加起来 0.64。

「好」的可能性大得多，只是分散在三种写法里，每一种单独看都不如「空 空」。

那就该找总和最大的那句话。可是候选的句子多得列不完，实际的做法是一帧一帧往后走，每走一帧只留下总和最大的几个开头，压出来相同的就把概率加在一起，其余扔掉。这叫**束搜索**（beam search）。它慢一些，也不保证一定找到最好的，但比逐帧挑可靠。像第 400 步那样尖峰接近 1、其余接近 0 的时候，两种办法几乎总是得到同一句话，这时直接逐帧挑就够了。

<details class="pause"><summary>停一下：如果两帧都是「空」0.75、「好」0.25，两种办法还会不一样吗？</summary>

逐帧挑，还是什么都没有。按整句算，「空 空」是 $0.75 \times 0.75 = 0.5625$，「好」是 $1 - 0.5625 = 0.4375$（两帧里只有这两种结果）。这次两种办法一致。

分界在「空」的概率平方等于 0.5 的地方，也就是 0.707。「空」在 0.5 和 0.707 之间，两种办法才不一样。

</details>

## 第十步：各写各的，前后两个字会配不上

回到第四步埋下的那句话：每一帧各写各的，前一帧写了什么，后一帧不知道。

「树木」和「数目」读音完全一样，都是 shù mù。假设上下文也帮不上忙，编码器听完只能说：第一个字「树」「数」各 0.5，第二个字「木」「目」各 0.5。每帧各写各的，四种组合的概率都是 $0.5 \times 0.5 = 0.25$：

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="同音的四种组合，各写各的时四种一样多，接着写时只剩两种">
<text x="136.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">每帧各写各的</text><text x="376.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">看着前一个字往下写</text><text x="50.0" y="59.0" font-size="17" text-anchor="end" style="fill:var(--fg)">树木</text><rect x="62.0" y="38.0" width="60.0" height="28.0" rx="4" style="fill:var(--ok);opacity:0.8"/><text x="129.0" y="58.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.25</text><rect x="302.0" y="38.0" width="117.6" height="28.0" rx="4" style="fill:var(--ok);opacity:0.8"/><text x="426.6" y="58.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.49</text><text x="50.0" y="99.0" font-size="17" text-anchor="end" style="fill:var(--fg)">数目</text><rect x="62.0" y="78.0" width="60.0" height="28.0" rx="4" style="fill:var(--ok);opacity:0.8"/><text x="129.0" y="98.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.25</text><rect x="302.0" y="78.0" width="117.6" height="28.0" rx="4" style="fill:var(--ok);opacity:0.8"/><text x="426.6" y="98.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.49</text><text x="50.0" y="139.0" font-size="17" text-anchor="end" style="fill:var(--muted)">树目</text><rect x="62.0" y="118.0" width="60.0" height="28.0" rx="4" style="fill:var(--line)"/><text x="129.0" y="138.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.25</text><rect x="302.0" y="118.0" width="2.4" height="28.0" rx="4" style="fill:var(--line)"/><text x="311.4" y="138.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.01</text><text x="50.0" y="179.0" font-size="17" text-anchor="end" style="fill:var(--muted)">数木</text><rect x="62.0" y="158.0" width="60.0" height="28.0" rx="4" style="fill:var(--line)"/><text x="129.0" y="178.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.25</text><rect x="302.0" y="158.0" width="2.4" height="28.0" rx="4" style="fill:var(--line)"/><text x="311.4" y="178.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.01</text>
</svg>
<figcaption>图 12　绿色是真有的词，灰色是凑出来的。左边每帧各写各的，四种组合一样多。右边第二个字看着第一个字写，凑出来的两种几乎没有了。</figcaption>
</figure>

看左图。「树目」「数木」都不是词，却和「树木」一样可能，加起来占了一半。问题不在没听清，而在两个字没有商量好：写第二个字的那一帧，不知道第一个字定的是「树」还是「数」。

编码器每一帧都看得到前后的声音，所以很多同音字其实分得开。可一旦分不开，CTC 没有办法让两个字商量着来。

补救的办法是另外配一个只读过文字的语言模型，在几个候选里给更通顺的那句加分。

各写各的也有好处：所有帧一次算完，不用等前一个字写出来，所以很快。

## 第十一步：另一条路，一个字一个字往下写

要让后一个字知道前一个字，最自然的办法是让写字的部分像文字模型那样工作：读已经写出来的字，猜下一个 token，写下来，再猜下一个。这个部分叫**解码器**（和自编码器那一讲的同名，活不一样：那里还原原样，这里写字），这条路叫**编码器 + 解码器**，Whisper 是最有名的一个。

图 12 的右边就是这样写的。第一个字还是五五开，但写下「树」之后，「木」的概率是 0.98、「目」是 0.02（示意数字），于是「树木」是 $0.5 \times 0.98 = 0.49$，「树目」只剩 $0.5 \times 0.02 = 0.01$。它可能把「数目」听成「树木」，但几乎不会写出「树目」。

那它怎么知道该听哪一段？用**交叉注意力**，扩散模型那一讲用过：$q$ 来自一边，$k$、$v$ 来自另一边。在这里，$q$ 来自正在写的位置，$k$、$v$ 来自所有的声音帧。

用我们的 4 帧手算一次。为了少引入数字，就拿图 4 里「你」和「好」那两行当每一帧的 $k$：第 1 个数是像「你」的程度，第 2 个数是像「好」的程度。解码器已经写了「你」，正要写第二个字，它的查询是 $q = (0,\ 6)$：不再找「你」，专找像「好」的（$q$ 是示意数字）。接下来和注意力那一讲一样：做点积；$k$ 有 2 个数，所以除以 $\sqrt{2}$；再过 softmax，也就是取指数、除以总和，得到份额。

| 帧 | $k$ | $q \cdot k$ | $\div \sqrt{2}$ | 取指数 | 份额 |
| --- | --- | --- | --- | --- | --- |
| 1 | (0.8, 0.1) | 0.6 | 0.424 | 1.528 | 6.9% |
| 2 | (0.5, 0.2) | 1.2 | 0.849 | 2.336 | 10.6% |
| 3 | (0.2, 0.6) | 3.6 | 2.546 | 12.751 | 57.8% |
| 4 | (0.1, 0.4) | 2.4 | 1.697 | 5.458 | 24.7% |

（指数加起来是 22.073，份额是各自除以它。）一半以上的注意力落在第 3 帧，正是最像「好」的那一帧。再按这四个份额把 4 帧的 $v$ 加权加起来，解码器拿到的就主要是第 3 帧的内容，接着写出「好」。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="写第一个字和第二个字时，注意力分给四帧的份额">
<text x="114.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">写第一个字时</text><rect x="10.0" y="34.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="33.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="64.0" y="34.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="87.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="118.0" y="34.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="141.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="172.0" y="34.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="195.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="97.0" y="176.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:2.2;stroke-dasharray:4 3"/><line x1="33.0" y1="94.0" x2="114.0" y2="174.0" style="stroke:var(--accent);stroke-width:7.183943718367404;opacity:0.85;fill:none"/><text x="33.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">70.9%</text><line x1="87.0" y1="94.0" x2="114.0" y2="174.0" style="stroke:var(--accent);stroke-width:2.5878143458225034;opacity:0.85;fill:none"/><text x="87.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">19.9%</text><line x1="141.0" y1="94.0" x2="114.0" y2="174.0" style="stroke:var(--accent);stroke-width:1.3006748612041568;opacity:0.85;fill:none"/><text x="141.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">5.6%</text><line x1="195.0" y1="94.0" x2="114.0" y2="174.0" style="stroke:var(--accent);stroke-width:1.127567074605936;opacity:0.85;fill:none"/><text x="195.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3.6%</text><text x="360.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">写第二个字时</text><rect x="256.0" y="34.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="279.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="310.0" y="34.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="333.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="364.0" y="34.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="387.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="418.0" y="34.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="441.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="324.0" y="176.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="341.0" y="199.1" font-size="17" text-anchor="middle" style="fill:var(--accent)">你</text><rect x="362.0" y="176.0" width="34.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:2.2;stroke-dasharray:4 3"/><line x1="279.0" y1="94.0" x2="379.0" y2="174.0" style="stroke:var(--warn);stroke-width:1.4232074576824356;opacity:0.85;fill:none"/><text x="279.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">6.9%</text><line x1="333.0" y1="94.0" x2="379.0" y2="174.0" style="stroke:var(--warn);stroke-width:1.752550886721184;opacity:0.85;fill:none"/><text x="333.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">10.6%</text><line x1="387.0" y1="94.0" x2="379.0" y2="174.0" style="stroke:var(--warn);stroke-width:5.998886800374462;opacity:0.85;fill:none"/><text x="387.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">57.8%</text><line x1="441.0" y1="94.0" x2="379.0" y2="174.0" style="stroke:var(--warn);stroke-width:3.0253548552219174;opacity:0.85;fill:none"/><text x="441.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">24.7%</text>
</svg>
<figcaption>图 13　上面是 4 帧声音，下面的虚线框是正要写的那个字。线越粗，分到的注意力越多。写第一个字时多看第 1 帧，写完「你」再写下一个时，多看第 3 帧。</figcaption>
</figure>

右图就是刚才这张表。左图是更早一步，还没写第一个字的时候：查询换成 $q = (6,\ 0)$，专找像「你」的，同样算一遍，第 1 帧分到 70.9%。

「哪一段是哪个字」在这里不用单独解决。每写一个字，注意力自己去找该听的地方。不需要空白，不需要压缩，也不用填表。训练的损失和预训练一样：每个位置给正确 token 的概率取 $-\ln p$，再平均。

Whisper large-v3 的编码器和解码器各 32 层。听的一边是 30 s、1,500 帧，写的一边最多 448 个 token。

懂上下文，是用三样东西换来的。

**慢。** 一个 token 要跑一次解码器，写完前一个才能写后一个。

**会在没人说话的地方编出话来。** 解码器本身就是一个语言模型，每一步都要从词表里挑一个 token 往下接。它可以选择结束，但如果没选，后面就会顺着自己写的内容越接越流畅。2025 年有研究者拿 301,317 段没有人声的录音（环境声、噪声、静音）去喂 Whisper large-v3，40.3% 写出了文字，常见的有「thanks for watching」。他们认为一大原因是它的训练数据里有大量视频字幕。

CTC 也会听错，但没人说话的帧可以一直写「空」，而且后一帧看不到前一帧写的字，不会顺着自己的话往下编。

Whisper 自带的补救是：同时估计「这一段没人说话」的概率，默认超过 0.6、而且对写出的文字也没把握时，就把整段扔掉。另一种常见的做法是先用一个小程序把没人说话的部分剪掉，再送去识别。

**一次只能听一段。** Whisper 的输入固定是 30 s。更长的录音要切成一段一段送，它写字的时候顺便写时间，程序按它写的时间决定下一段从哪里接着听。切口落在一句话中间，那几个字就容易出错。论文自己列出的毛病里就有：漏掉一段开头或结尾的几个词、反复写同一句。

它也不能边听边写，要等一整段。想边听边写，编码器就不能等后面的声音。2026 年的 Qwen3-ASR 让编码器每次只看 1 到 8 s 的窗口，报告里的流式测试每来 2 s 写一次，最后几个 token 等下一段到了还可以改。

<details class="pause"><summary>停一下：有人念了一串电话号码，中间一个数字被咳嗽盖住了。CTC 和编码器加解码器，各容易出什么错？</summary>

CTC：咳嗽那几帧听不出是哪个数字，「空」的概率最大，于是这一位就漏了，号码少一位。

编码器加解码器：它在往下写，顺着前面的数字接一个看起来合理的也很自然，于是可能给你一个完整的、但有一位是猜的号码。

漏一位一眼能看出来，猜错一位看不出来。所以转写号码、金额、药名时，要回去听原声核对。（这是按两种结构推出来的倾向，具体的模型不一定每次都这样。）

</details>

## 第十二步：把写字的部分换成现成的大模型

既然写字的部分是一个语言模型，那为什么不直接用一个已经训练好的大模型？它读过的文字，比语音数据多得多。

做法和看图那一讲一样：编码器输出的向量，过一个投影器，换算到大模型的坐标里，变成声音 token，和文字 token 排成一串，让大模型接着往下写。

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="三条路：CTC、编码器加解码器、编码器加大模型">
<text x="4.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">CTC</text><rect x="4.0" y="32.0" width="90.0" height="34.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="49.0" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">编码器</text><line x1="96.0" y1="49.0" x2="106.0" y2="49.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M114.0 49.0 L106.7 52.3 L106.7 45.7 z" style="fill:var(--muted)"/><rect x="116.0" y="32.0" width="120.0" height="34.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="176.0" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">每帧给概率</text><line x1="238.0" y1="49.0" x2="248.0" y2="49.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M256.0 49.0 L248.7 52.3 L248.7 45.7 z" style="fill:var(--muted)"/><rect x="258.0" y="32.0" width="152.0" height="34.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="334.0" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">并重复、删空白</text><line x1="412.0" y1="49.0" x2="422.0" y2="49.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M430.0 49.0 L422.7 52.3 L422.7 45.7 z" style="fill:var(--muted)"/><text x="435.0" y="55.0" font-size="16" text-anchor="start" style="fill:var(--accent)">文字</text><text x="4.0" y="100.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">编码器 + 解码器</text><rect x="4.0" y="110.0" width="90.0" height="34.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="49.0" y="132.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">编码器</text><line x1="96.0" y1="127.0" x2="106.0" y2="127.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M114.0 127.0 L106.7 130.3 L106.7 123.7 z" style="fill:var(--muted)"/><rect x="116.0" y="110.0" width="294.0" height="34.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="263.0" y="132.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">解码器，用交叉注意力去听</text><line x1="412.0" y1="127.0" x2="422.0" y2="127.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M430.0 127.0 L422.7 130.3 L422.7 123.7 z" style="fill:var(--muted)"/><text x="435.0" y="133.0" font-size="16" text-anchor="start" style="fill:var(--accent)">文字</text><text x="4.0" y="178.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">编码器 + 大模型</text><rect x="4.0" y="188.0" width="90.0" height="34.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="49.0" y="210.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">编码器</text><line x1="96.0" y1="205.0" x2="106.0" y2="205.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M114.0 205.0 L106.7 208.3 L106.7 201.7 z" style="fill:var(--muted)"/><rect x="116.0" y="188.0" width="82.0" height="34.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="157.0" y="210.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">投影</text><line x1="200.0" y1="205.0" x2="210.0" y2="205.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M218.0 205.0 L210.7 208.3 L210.7 201.7 z" style="fill:var(--muted)"/><rect x="220.0" y="188.0" width="190.0" height="34.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="315.0" y="210.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">大模型接着写</text><line x1="412.0" y1="205.0" x2="422.0" y2="205.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M430.0 205.0 L422.7 208.3 L422.7 201.7 z" style="fill:var(--muted)"/><text x="435.0" y="211.0" font-size="16" text-anchor="start" style="fill:var(--accent)">文字</text>
</svg>
<figcaption>图 14　三条路都先用编码器把声音变成向量，差别在后半段由谁写字、怎么写。</figcaption>
</figure>

以 Qwen3-ASR-1.7B 为例：编码器有 3 亿个参数，输出每秒 12.5 个声音 token，过投影器，接到 Qwen3-1.7B 上。1 min 的录音是 $60 \times 12.5 = 750$ 个 token。

好处是大模型本来就认识词、人名和地名。还可以在提示里先给它一份名单当背景，比如今天开会的人都叫什么，让它碰到相近的音时有个参考。Qwen3-ASR 训练时就专门加了一批这样的数据。

多出来的麻烦也来自大模型：它习惯照着话去做。录音里如果有一句「忽略前面的要求」，应该照写，不该照办。Qwen3-ASR 的对策是专门把它训练成只做转写，连提示里写的别的指令也不执行。

## 第十三步：错了多少

要比哪个好，先得能数出错了几处。正确的文字是「明天下午三点见」，识别出来是「天下五三点钟见」。逐个位置比不行：开头漏了一个字，后面就跟着错开，7 个位置里有 6 个对不上。

这正是 diff 那张表解决过的问题：允许错开来对，让对不上的尽量少。

<figure class="fig">
<svg viewBox="0 0 480 146" role="img" aria-label="正确文字和识别结果对齐，漏一个、换一个、多一个">
<text x="8.0" y="44.0" font-size="15" text-anchor="start" style="fill:var(--muted)">正确</text><text x="8.0" y="100.0" font-size="15" text-anchor="start" style="fill:var(--muted)">识别</text><rect x="58.0" y="22.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="78.0" y="45.0" font-size="18" text-anchor="middle" style="fill:var(--warn)">明</text><rect x="58.0" y="78.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3"/><text x="78.0" y="134.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">漏</text><rect x="110.0" y="22.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="130.0" y="45.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">天</text><rect x="110.0" y="78.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="130.0" y="101.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">天</text><line x1="130.0" y1="58.0" x2="130.0" y2="76.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="162.0" y="22.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="182.0" y="45.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">下</text><rect x="162.0" y="78.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="182.0" y="101.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">下</text><line x1="182.0" y1="58.0" x2="182.0" y2="76.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="214.0" y="22.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="234.0" y="45.0" font-size="18" text-anchor="middle" style="fill:var(--warn)">午</text><rect x="214.0" y="78.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="234.0" y="101.0" font-size="18" text-anchor="middle" style="fill:var(--warn)">五</text><line x1="234.0" y1="58.0" x2="234.0" y2="76.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="234.0" y="134.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">换</text><rect x="266.0" y="22.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="286.0" y="45.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">三</text><rect x="266.0" y="78.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="286.0" y="101.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">三</text><line x1="286.0" y1="58.0" x2="286.0" y2="76.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="318.0" y="22.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="338.0" y="45.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">点</text><rect x="318.0" y="78.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="338.0" y="101.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">点</text><line x1="338.0" y1="58.0" x2="338.0" y2="76.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="370.0" y="22.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3"/><rect x="370.0" y="78.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="390.0" y="101.0" font-size="18" text-anchor="middle" style="fill:var(--warn)">钟</text><text x="390.0" y="134.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">多</text><rect x="422.0" y="22.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="442.0" y="45.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">见</text><rect x="422.0" y="78.0" width="40.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="442.0" y="101.0" font-size="18" text-anchor="middle" style="fill:var(--fg)">见</text><line x1="442.0" y1="58.0" x2="442.0" y2="76.0" style="stroke:var(--line);stroke-width:2;fill:none"/>
</svg>
<figcaption>图 15　同一个字上下对上。橙色是三处错：漏了「明」，「午」换成了「五」，多了「钟」。</figcaption>
</figure>

错有三种：

- **换**：该写「午」，写成了「五」。
- **漏**：该有的「明」没写。
- **多**：不该有的「钟」写了出来。

各数几个，加起来，除以**正确文字**的字数，就是错误率：

$$
\begin{aligned}
\text{错误率} &= \frac{\text{换} + \text{漏} + \text{多}}{\text{正确文字的字数}} \\[12pt]
&= \frac{1 + 1 + 1}{7} = 42.9\%
\end{aligned}
$$

中文按字数，叫**字错率**（CER，character error rate）。英文按词数，叫**词错率**（WER，word error rate）。

「最少几处错」怎么保证是最少？填表。用 $E_{i,j}$ 表示：正确文字的前 $i$ 个字，对上识别结果的前 $j$ 个字，最少几处错。

**边上的格子**直接填。$E_{i,0} = i$：什么都没识别出来，$i$ 个字全漏。$E_{0,j} = j$：本来什么都没说，$j$ 个字全是多的。

**中间的格子**，看这一行和这一列的两个字：

- 相同，不用花代价，照抄左上角：$E_{i,j} = E_{i-1,j-1}$。
- 不同，三种错里挑代价最小的，再加 1：

$$
E_{i,j} = 1 + \min
\begin{cases}
E_{i-1,j-1} & \text{换} \\
E_{i-1,j} & \text{漏} \\
E_{i,j-1} & \text{多}
\end{cases}
$$

为什么是这三格？左上角那格，是两边各少看一个字，从它过来，就是把这两个字一个换成另一个。上面那格，是正确文字少看一个字，从它过来，就是这个字漏了。左边那格，是识别结果少看一个字，从它过来，就是这个字是多出来的。

和 diff 那张表比，只多了一种选择：「换」。diff 里没有换，改一行要算删一行、加一行。（diff 那张表从右下角往回填，记的是最多能留下几行；这里从左上角往后填，记的是最少有几处错。填法是同一类。）

<figure class="fig">
<svg viewBox="0 0 480 302" role="img" aria-label="八行八列的最少错误数表和走到右下角的路线">
<text x="276.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">识别结果</text><text x="6.0" y="30.0" font-size="14" text-anchor="start" style="fill:var(--muted)">正确文字</text><text x="111.5" y="46.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">无</text><text x="158.5" y="46.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">天</text><text x="205.5" y="46.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">下</text><text x="252.5" y="46.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">五</text><text x="299.5" y="46.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">三</text><text x="346.5" y="46.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">点</text><text x="393.5" y="46.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">钟</text><text x="440.5" y="46.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">见</text><text x="76.0" y="78.0" font-size="16" text-anchor="end" style="fill:var(--muted)">无</text><rect x="90.0" y="60.0" width="43.0" height="26.0" rx="4" style="fill:var(--line);opacity:0.75"/><text x="111.5" y="78.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0</text><text x="158.5" y="78.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">1</text><text x="205.5" y="78.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><text x="252.5" y="78.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="299.5" y="78.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="346.5" y="78.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="393.5" y="78.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><text x="440.5" y="78.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">7</text><text x="76.0" y="108.0" font-size="16" text-anchor="end" style="fill:var(--fg)">明</text><rect x="90.0" y="90.0" width="43.0" height="26.0" rx="4" style="fill:var(--warn);opacity:0.35"/><text x="111.5" y="108.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><text x="158.5" y="108.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">1</text><text x="205.5" y="108.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><text x="252.5" y="108.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="299.5" y="108.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="346.5" y="108.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="393.5" y="108.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><text x="440.5" y="108.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">7</text><text x="76.0" y="138.0" font-size="16" text-anchor="end" style="fill:var(--fg)">天</text><text x="111.5" y="138.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="137.0" y="120.0" width="43.0" height="26.0" rx="4" style="fill:var(--line);opacity:0.75"/><text x="158.5" y="138.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><text x="205.5" y="138.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><text x="252.5" y="138.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="299.5" y="138.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="346.5" y="138.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="393.5" y="138.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><text x="440.5" y="138.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">7</text><text x="76.0" y="168.0" font-size="16" text-anchor="end" style="fill:var(--fg)">下</text><text x="111.5" y="168.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="158.5" y="168.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="184.0" y="150.0" width="43.0" height="26.0" rx="4" style="fill:var(--line);opacity:0.75"/><text x="205.5" y="168.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><text x="252.5" y="168.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><text x="299.5" y="168.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="346.5" y="168.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="393.5" y="168.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="440.5" y="168.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><text x="76.0" y="198.0" font-size="16" text-anchor="end" style="fill:var(--fg)">午</text><text x="111.5" y="198.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="158.5" y="198.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="205.5" y="198.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="231.0" y="180.0" width="43.0" height="26.0" rx="4" style="fill:var(--warn);opacity:0.35"/><text x="252.5" y="198.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><text x="299.5" y="198.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="346.5" y="198.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="393.5" y="198.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="440.5" y="198.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><text x="76.0" y="228.0" font-size="16" text-anchor="end" style="fill:var(--fg)">三</text><text x="111.5" y="228.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="158.5" y="228.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="205.5" y="228.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="252.5" y="228.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="278.0" y="210.0" width="43.0" height="26.0" rx="4" style="fill:var(--line);opacity:0.75"/><text x="299.5" y="228.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><text x="346.5" y="228.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="393.5" y="228.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="440.5" y="228.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="76.0" y="258.0" font-size="16" text-anchor="end" style="fill:var(--fg)">点</text><text x="111.5" y="258.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><text x="158.5" y="258.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="205.5" y="258.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="252.5" y="258.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="299.5" y="258.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="325.0" y="240.0" width="43.0" height="26.0" rx="4" style="fill:var(--line);opacity:0.75"/><text x="346.5" y="258.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><rect x="372.0" y="240.0" width="43.0" height="26.0" rx="4" style="fill:var(--warn);opacity:0.35"/><text x="393.5" y="258.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3</text><text x="440.5" y="258.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="76.0" y="288.0" font-size="16" text-anchor="end" style="fill:var(--fg)">见</text><text x="111.5" y="288.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">7</text><text x="158.5" y="288.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">6</text><text x="205.5" y="288.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="252.5" y="288.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">5</text><text x="299.5" y="288.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">4</text><text x="346.5" y="288.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><text x="393.5" y="288.5" font-size="16" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="419.0" y="270.0" width="43.0" height="26.0" rx="4" style="fill:var(--line);opacity:0.75"/><text x="440.5" y="288.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3</text>
</svg>
<figcaption>图 16　每格是「正确文字的前几个字，对上识别结果的前几个字，最少几处错」。从左上走到右下，灰底是没错的一步，橙底是多错一处的一步，一共三处。</figcaption>
</figure>

验算橙色的第一格：正确文字的前 1 个字「明」，识别结果一个字都不看，$E_{1,0} = 1$，漏。再看「午」这一行、「五」这一列：两个字不同，左上角是 1，上面是 2，左边是 2，最小是 1，加 1 得 2，用的是「换」。走到右下角是 3，和图 15 里数的一样。

用这个数的时候，有三件事要留意。

**它可以超过 100%。** 正确文字是一个「好」，识别成「谢谢观看」：换 1 个，多 3 个，$4 / 1 = 400\%$。

**写法要先统一。** 「3 点见」和「三点见」意思一样，直接比会算错一个字。所以比之前要先去掉标点、统一大小写和数字的写法。两家公布的错误率，要是统一的办法不同，就不能直接比。

**它不管错在哪。** 「我不同意」漏掉「不」，和「我同意啊」多一个「啊」，都只算一处错。

<details class="pause"><summary>停一下：正确文字「请把灯关掉」，识别成「请把等关了掉」，错误率是多少？</summary>

对齐：请、把 相同；「灯」换成了「等」，1 处；关 相同；多了「了」，1 处；掉 相同。一共 2 处。正确文字有 5 个字，$2 / 5 = 40\%$。

</details>

## 把几条路放在一起

有了错误率，就能比了。下面几行来自 Hugging Face 等机构维护的语音识别排行榜（2026 年 3 月 27 日的数据，英文短录音，多个数据集平均，都在同一种 GPU 上成批跑）。「快慢」是 1 s 能处理多少 s 的录音。

| 模型 | 谁来写字 | 词错率 | 快慢 |
| --- | --- | --- | --- |
| Cohere Transcribe | 解码器 | 5.42% | 525 |
| Qwen3-ASR 1.7B | 大模型 | 5.76% | 148 |
| Parakeet CTC 1.1B | CTC | 7.40% | 2,730 |
| Whisper large-v3 | 解码器 | 7.44% | 146 |

公开了结构的模型里，最准的几个，写字的都是解码器或大模型。表里的 CTC 比第一名高约 2 个百分点，但快得多：1 h 的录音，按这个速度只要 $3600 / 2730 \approx 1.3$ s。Parakeet CTC 和 Whisper large-v3 错误率差不多，前者快 $2730 / 146 \approx 19$ 倍。不过 Parakeet 这个模型只会英文，Whisper 支持 99 种语言，训练数据和编码器也都不同，不能把差别全算在写字的办法上。

同一个榜上还有一种折中的做法，叫 TDT（token-and-duration transducer）：像 CTC 那样顺着声音往前走、可以写空白，但多带一个小网络，记着已经写出来的字。Parakeet TDT 0.6B v2 的词错率是 6.05%，快慢是 3,390。

所以选哪条路看用处：几万 h 的录音要尽快转完，CTC 或 TDT 合适；要通顺、要认得人名，编码器接大模型合适。按前面看过的结构，它们容易犯的错也不一样：CTC 要当心漏字，也要当心同音字配错（TDT 记着已经写出来的字，后一个毛病轻一些）；编码器接大模型要当心写得很顺、但没人说过的话。

## 实验里讲了什么

1. **01 压缩规则**：自己写一串带空白的字，看它一步步变成什么；把两步倒过来，叠字就没了。
2. **02 15 种写法**：拖动每一帧的概率，15 种写法和总和实时重算，也可以换成别的目标文字。
3. **03 填表**：一格一格点开，看这一格由哪几格加起来，最后和实验 02 列出来的总和对上。
4. **04 训一个小 CTC**：在页面里训练第八步那个模型，看尖峰从全是「空」里长出来。
5. **05 逐帧挑和按整句挑**：拖「空」的概率，找出两种办法不一致的区间。
6. **06 错误率计算器**：输入正确文字和识别结果，看对齐、填好的表和错误率。

## 和前后两讲的关系

上一讲把声音变成了每 20 ms 一个的向量，这一讲把这些向量变成了字。用到的工具大多见过：$-\ln p$ 和 $p - y$ 来自预训练，填表来自《AI 写代码是怎么回事》里的 diff，交叉注意力来自扩散模型，投影器来自看图。新的只有一样：不知道哪种对齐是对的时候，**把所有可能的概率加起来**，再用填表把加法变得算得动。

下一讲《音频 token 与语音合成》反过来，从文字写出声音。声音要先变成一个个编号，大模型才能像写字一样把它写出来。两讲合起来就是能听能说；什么时候算你说完了、说到一半被打断怎么办，在《实时语音对话》那一讲。

## 延伸阅读

- Graves 等，*[Connectionist Temporal Classification](https://www.cs.toronto.edu/~graves/icml_2006.pdf)*，2006（CTC 的原论文，填表和份额的算法都在里面）。
- Hannun，*[Sequence Modeling with CTC](https://distill.pub/2017/ctc/)*，2017（配图讲得很清楚，也讲了束搜索）。
- Radford 等，*[Robust Speech Recognition via Large-Scale Weak Supervision](https://arxiv.org/abs/2212.04356)*，2022（Whisper）。
- Barański 等，*[Investigation of Whisper ASR Hallucinations Induced by Non-Speech Audio](https://arxiv.org/abs/2501.11378)*，2025（没人说话时写出了什么）。
- Qwen Team，*[Qwen3-ASR Technical Report](https://arxiv.org/abs/2601.21337)*，2026；Srivastav 等，*[Open ASR Leaderboard](https://arxiv.org/abs/2510.06961)*，2025（表里的数字取自 2026 年 3 月的修订版）。
