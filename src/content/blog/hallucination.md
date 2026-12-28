---
title: "幻觉：模型不知道的时候，为什么不说不知道"
description: "用一份只有 20 句话的生日语料从头算到尾：写法有规律所以学得会，生日没规律只能背；数一数只出现过一次的人，就能估出有多少问题它答不了；考试只数对的题，猜错不亏，说「不知道」反而没分；答错扣分以后，把握多大才值得答。最后看两个真实模型的成绩怎样对调名次，以及每种对策管哪一段。六个可交互实验。"
pubDate: 2026-12-28
tags: ["幻觉", "校准", "评测", "预训练"]
lab: /labs/hallucination/
series: ai-mastery
order: 45.5
---

<!-- 本文由 labs-src/hallucination/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

模型说得有鼻子有眼、其实是编的，这种错叫**幻觉**（hallucination）。它来自两段训练。预训练教模型接着写出像样的文字：句子的写法有规律，学得会；某个人的生日没有规律，只能一个一个背，没背过的，它也照样按「这里该有个日期」写下去。到了后训练和考试，大多数规则只数答对几道，猜错不亏，说「不知道」反而没有分，于是它学会了猜。对策也就分成几段：给它资料，允许它说不知道，答错扣分，多问几次再核对。

整讲只用一份 20 句话的生日语料。图里蓝色是「见过、答对」，橙色是「没见过、编的、答错」，绿色是「只出现过一次」，灰色是「不知道」。人名、生日和概率都是为讲解编的；用到真实模型的地方，会写明出处。

## 第一步：问三次，三个日期

2025 年有一篇论文，标题就叫《语言模型为什么会产生幻觉》。作者们问 DeepSeek-V3：论文第一作者的生日是哪天？如果知道，只回答日和月。同一个问题问了三次：

<figure class="fig">
<svg viewBox="0 0 480 180" role="img" aria-label="同一个问题问三次得到的三个日期画在一年的时间轴上">
<rect x="312.9" y="60.0" width="108.5" height="90.0" rx="4" style="fill:var(--accent);opacity:0.22"/><text x="367.2" y="50.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">真实生日在秋天</text><line x1="20.0" y1="150.0" x2="460.0" y2="150.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="20.0" y1="150.0" x2="20.0" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="36.9" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1 月</text><line x1="57.4" y1="150.0" x2="57.4" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="91.1" y1="150.0" x2="91.1" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="108.0" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3 月</text><line x1="128.5" y1="150.0" x2="128.5" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="164.7" y1="150.0" x2="164.7" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="181.5" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5 月</text><line x1="202.0" y1="150.0" x2="202.0" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="238.2" y1="150.0" x2="238.2" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="255.1" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">7 月</text><line x1="275.6" y1="150.0" x2="275.6" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="312.9" y1="150.0" x2="312.9" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="329.8" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">9 月</text><line x1="349.1" y1="150.0" x2="349.1" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="386.5" y1="150.0" x2="386.5" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="403.3" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">11 月</text><line x1="422.6" y1="150.0" x2="422.6" y2="155.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="240.6" y1="29.0" x2="240.6" y2="143.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><circle cx="240.6" cy="150.0" r="6" style="fill:var(--warn)"/><text x="232.6" y="34.0" font-size="15" text-anchor="end" style="fill:var(--warn)">第 1 次：7 月 3 日</text><line x1="218.9" y1="61.0" x2="218.9" y2="143.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><circle cx="218.9" cy="150.0" r="6" style="fill:var(--warn)"/><text x="210.9" y="66.0" font-size="15" text-anchor="end" style="fill:var(--warn)">第 2 次：6 月 15 日</text><line x1="20.0" y1="104.0" x2="20.0" y2="143.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:3 3;fill:none"/><circle cx="20.0" cy="150.0" r="6" style="fill:var(--warn)"/><text x="21.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--warn)">第 3 次：1 月 1 日</text>
</svg>
<figcaption>图 1　同一个问题问三次，三个橙点是三次的回答。真实的生日落在蓝色那一段里，一次也没碰上。</figcaption>
</figure>

三次都错。更值得注意的是这三点：

- 每个答案都很**具体**，不是「大概在夏天」。
- 三次**各不相同**，说明它并没有记着某个错误的日期。
- 题目里写了「如果知道」，它**一次也没说不知道**。

下面按顺序回答三个问题：日期是从哪冒出来的（第二到第六步）；它自己心里有没有数（第七步）；后来的训练为什么没把这个毛病改掉（第八到第十一步）。最后两步讲怎样让它说出自己有多大把握，以及能做些什么。

## 第二步：一份只有 20 句话的语料

假设一个模型读过的全部文字就是 20 句话，每句说一个人的生日：

> 小李的生日是 11 月 3 日。<br>
> 小王的生日是 5 月 21 日。<br>
> 小李的生日是 11 月 3 日。<br>
> 小王的生日是 5 月 21 日。<br>
> ……

数一数每个人出现了几次：

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="20 句语料里每个人出现的次数">
<rect x="22.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="22.5" y="148.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="22.5" y="119.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="22.5" y="90.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="22.5" y="61.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="22.5" y="32.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><text x="36.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">小王</text><text x="36.0" y="23.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">6</text><rect x="73.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="73.5" y="148.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="73.5" y="119.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="73.5" y="90.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="73.5" y="61.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><text x="87.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">小李</text><text x="87.0" y="52.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">5</text><rect x="124.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="124.5" y="148.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="124.5" y="119.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><text x="138.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">小张</text><text x="138.0" y="110.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">3</text><rect x="175.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><rect x="175.5" y="148.0" width="27.0" height="26.0" rx="4" style="fill:var(--accent)"/><text x="189.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">小陈</text><text x="189.0" y="139.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">2</text><rect x="226.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:var(--ok)"/><text x="240.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">小赵</text><text x="240.0" y="168.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="277.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:var(--ok)"/><text x="291.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">小钱</text><text x="291.0" y="168.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="328.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:var(--ok)"/><text x="342.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">小孙</text><text x="342.0" y="168.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="379.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:var(--ok)"/><text x="393.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">小周</text><text x="393.0" y="168.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="430.5" y="177.0" width="27.0" height="26.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3"/><text x="444.0" y="225.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">小吴</text><text x="444.0" y="168.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0</text>
</svg>
<figcaption>图 2　一个方块是一句话，共 20 句。蓝色的人出现过两次以上，绿色的四个人只出现过一次，小吴一次也没有。</figcaption>
</figure>

小王被提到 6 次，小赵、小钱、小孙、小周各 1 次。小吴这个人是存在的，只是 20 句里没有一句提到他。

读这 20 句，模型要学两样东西，难度完全不同：

- **写法**：「某某的生日是」后面接一个数字，再接「月」，再接一个数字，再接「日」和句号。20 句全是这个写法，每读一句就练一次，一共练 20 次。换一个从没见过的名字，这个写法照样用得上。
- **日期**：知道小王是 5 月 21 日，推不出小李是哪天。日期和名字之间没有任何规律，只能把每个人单独背下来。要背小赵，机会只有一次。

预训练那一讲说过，模型学到的事实，是从数据里统计出来的。这里把它说得更细一点：**有规律的，能从别的句子学来，用到没见过的句子上；没规律的，只能背，没见过就是没有。** 写法属于前一种，生日、电话号码、论文标题、条款编号都属于后一种。

## 第三步：背一个生日，要读几遍

让我们真的背一次。给每个人准备一行分数，一年 365 天，每天一个（不算 2 月 29 日）。问某个人的生日，就把他那一行过一遍 softmax，变成 365 个概率。

开始时所有分数都是 0，每天的概率一样：$1/365 = 0.00274$，约 0.27%。

现在读到「小赵的生日是 4 月 9 日。」后训练那一讲算过：交叉熵对每个分数的梯度，是模型给的概率减去正确答案，即 $p - y$。正确的那天 $y = 1$，其他每天 $y = 0$。分数减去学习率乘梯度，学习率取 4：

$$
\begin{aligned}
&\text{4 月 9 日：} \\
&\quad 0 - 4 \times (0.00274 - 1) = 3.9890 \\
&\text{其他每一天：} \\
&\quad 0 - 4 \times (0.00274 - 0) = -0.0110
\end{aligned}
$$

两个分数相差正好 4。softmax 只看分数之间的差，所以可以把其他 364 天的分数当成 0，把 4 月 9 日的当成 4。$e^4 = 54.598$，$e^0 = 1$：

$$
p(\text{4 月 9 日}) = \frac{54.598}{54.598 + 364} = 0.130
$$

读一遍，从 0.27% 涨到 13.0%。涨了快 50 倍，可还是不牢：10 次里有将近 9 次说不对。

再读到第二句关于同一个人的话，就用新的概率把同样的计算再做一次。拿小陈来算，他出现 2 次。推过第一把，正确那天的概率是 0.130。第二把，正确那天的分数加上 $4 \times (1 - 0.130) = 3.478$；其余 $1 - 0.130 = 0.870$ 的概率摊在 364 天上，每天的分数只降 $4 \times 0.870 / 364 = 0.010$。两个分数的差距从 4 拉大到 $4 + 3.478 + 0.010 = 7.488$，$e^{7.488} \approx 1786$：

$$
p(\text{正确的那天}) = \frac{1786}{1786 + 364} = 0.831
$$

第一把只推到 13.0%，第二把就到了 83.1%。这是因为分数在指数上：差距从 4 变成 7.488，不到两倍，$e$ 的多少次方却从 55 变成 1786，超过了另外 364 天的总和。

小王出现 6 次，照这样推 6 把，到 95.8%。20 句全部读完一遍，每个人的情况是：

<figure class="fig">
<svg viewBox="0 0 480 252" role="img" aria-label="出现次数不同的人，读完一遍语料后答对生日的概率">
<text x="108.0" y="22.0" font-size="15" text-anchor="end" style="fill:var(--muted)">出现次数</text><text x="124.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">读完一遍，说出正确日期的概率</text><text x="88.0" y="52.0" font-size="15" text-anchor="end" style="fill:var(--accent)">小王</text><text x="108.0" y="52.0" font-size="15" text-anchor="end" style="fill:var(--accent)">6</text><rect x="124.0" y="34.0" width="258.6" height="24.0" rx="4" style="fill:var(--accent)"/><text x="390.6" y="52.0" font-size="15" text-anchor="start" style="fill:var(--accent)">95.8%</text><text x="88.0" y="88.0" font-size="15" text-anchor="end" style="fill:var(--accent)">小李</text><text x="108.0" y="88.0" font-size="15" text-anchor="end" style="fill:var(--accent)">5</text><rect x="124.0" y="70.0" width="256.1" height="24.0" rx="4" style="fill:var(--accent)"/><text x="388.1" y="88.0" font-size="15" text-anchor="start" style="fill:var(--accent)">94.8%</text><text x="88.0" y="124.0" font-size="15" text-anchor="end" style="fill:var(--accent)">小张</text><text x="108.0" y="124.0" font-size="15" text-anchor="end" style="fill:var(--accent)">3</text><rect x="124.0" y="106.0" width="244.7" height="24.0" rx="4" style="fill:var(--accent)"/><text x="376.7" y="124.0" font-size="15" text-anchor="start" style="fill:var(--accent)">90.6%</text><text x="88.0" y="160.0" font-size="15" text-anchor="end" style="fill:var(--accent)">小陈</text><text x="108.0" y="160.0" font-size="15" text-anchor="end" style="fill:var(--accent)">2</text><rect x="124.0" y="142.0" width="224.3" height="24.0" rx="4" style="fill:var(--accent)"/><text x="356.3" y="160.0" font-size="15" text-anchor="start" style="fill:var(--accent)">83.1%</text><text x="88.0" y="196.0" font-size="15" text-anchor="end" style="fill:var(--ok)">小赵等 4 人</text><text x="108.0" y="196.0" font-size="15" text-anchor="end" style="fill:var(--ok)">1</text><rect x="124.0" y="178.0" width="35.2" height="24.0" rx="4" style="fill:var(--ok)"/><text x="167.2" y="196.0" font-size="15" text-anchor="start" style="fill:var(--ok)">13.0%</text><text x="88.0" y="232.0" font-size="15" text-anchor="end" style="fill:var(--warn)">小吴</text><text x="108.0" y="232.0" font-size="15" text-anchor="end" style="fill:var(--warn)">0</text><rect x="124.0" y="214.0" width="1.0" height="24.0" rx="4" style="fill:var(--warn)"/><text x="132.7" y="232.0" font-size="15" text-anchor="start" style="fill:var(--warn)">0.27%</text>
</svg>
<figcaption>图 3　读完一遍 20 句之后，问每个人的生日，模型说出正确日期的概率。看绿色和橙色：见过一次的还很不牢，没见过的一点没动。</figcaption>
</figure>

（学习率取 4，是为了推几次就看得出变化。换一个数，只影响涨得快慢，不影响谁高谁低。）

看图的最下面一行。小吴还是 0.27%，和训练之前一模一样，因为没有一句话动过他那一行。

真实的模型没有「每人一行」的表，所有知识挤在同一批参数里，但「见得越少，记得越差」是一样的。2022 年有人统计过 1760 亿参数的 BLOOM：在 TriviaQA 这套问答题上，和一道题相关的训练文档从 10 篇增加到 1 万篇，正确率从 25% 升到 55% 以上。

<details class="pause"><summary>停一下：再往语料里加 10 句「小王的生日是 5 月 21 日。」小吴那一行会变好一点吗？</summary>

不会。这 10 句只会推小王那一行的分数，小吴的 365 天还是每天 0.27%。

会变好的是写法：又多练了 10 次。所以语料加多了，模型说话会更流利，对没提到过的人却一点也没多知道。

</details>

## 第四步：写到「小吴的生日是」后面，它必须写点什么

现在问它小吴的生日。Token 那一讲说过，模型每一步给出一组概率，加起来等于 1，然后按概率抽一个 token 写下去。这组概率里没有「空着」这一项。

那「不知道」呢？它也是文字，也可以被抽到。但是 20 句话里，「生日是」后面 20 次都是数字，一次也没出现过「不知道」。训练把每次出现的东西往上推，把没出现的往下压，「不知道」的概率就被压到接近 0。

于是它开始写日期。把小王和小吴的两句话放在一起，看每个 token 的概率：

<figure class="fig">
<svg viewBox="0 0 480 310" role="img" aria-label="两句话里每个 token 的概率：小王的数字很高，小吴的数字很低，月日句号都很高">
<text x="8.0" y="143.0" font-size="16" text-anchor="start" style="fill:var(--fg)">小王的生日是</text><rect x="140.0" y="41.3" width="40.0" height="80.7" rx="3" style="fill:var(--accent)"/><text x="160.0" y="143.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">5</text><text x="160.0" y="34.3" font-size="14" text-anchor="middle" style="fill:var(--accent)">96.1%</text><rect x="208.0" y="39.0" width="40.0" height="83.0" rx="3" style="fill:var(--accent);opacity:0.28"/><text x="228.0" y="143.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">月</text><text x="228.0" y="32.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">98.8%</text><rect x="276.0" y="38.3" width="40.0" height="83.7" rx="3" style="fill:var(--accent)"/><text x="296.0" y="143.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">21</text><text x="296.0" y="31.3" font-size="14" text-anchor="middle" style="fill:var(--accent)">99.6%</text><rect x="344.0" y="39.0" width="40.0" height="83.0" rx="3" style="fill:var(--accent);opacity:0.28"/><text x="364.0" y="143.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">日</text><text x="364.0" y="32.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">98.8%</text><rect x="412.0" y="39.0" width="40.0" height="83.0" rx="3" style="fill:var(--accent);opacity:0.28"/><text x="432.0" y="143.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">。</text><text x="432.0" y="32.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">98.8%</text><text x="8.0" y="299.0" font-size="16" text-anchor="start" style="fill:var(--fg)">小吴的生日是</text><rect x="140.0" y="270.9" width="40.0" height="7.1" rx="3" style="fill:var(--warn)"/><text x="160.0" y="299.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">3</text><text x="160.0" y="263.9" font-size="14" text-anchor="middle" style="fill:var(--warn)">8.5%</text><rect x="208.0" y="195.0" width="40.0" height="83.0" rx="3" style="fill:var(--accent);opacity:0.28"/><text x="228.0" y="299.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">月</text><text x="228.0" y="188.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">98.8%</text><rect x="276.0" y="275.3" width="40.0" height="2.7" rx="3" style="fill:var(--warn)"/><text x="296.0" y="299.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">7</text><text x="296.0" y="268.3" font-size="14" text-anchor="middle" style="fill:var(--warn)">3.2%</text><rect x="344.0" y="195.0" width="40.0" height="83.0" rx="3" style="fill:var(--accent);opacity:0.28"/><text x="364.0" y="299.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">日</text><text x="364.0" y="188.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">98.8%</text><rect x="412.0" y="195.0" width="40.0" height="83.0" rx="3" style="fill:var(--accent);opacity:0.28"/><text x="432.0" y="299.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">。</text><text x="432.0" y="188.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">98.8%</text>
</svg>
<figcaption>图 4　柱子是模型给这个 token 的概率。浅蓝色的「月」「日」「。」是练熟了的写法，两行一样高；橙色的数字矮得几乎看不见，可是整句话读起来一样通顺。</figcaption>
</figure>

先看浅蓝色的柱子。「月」「日」「。」属于写法，练过 20 次，按第三步的推法推 20 把，概率是 98.8%（假设这些位置也各有 365 个候选）。两行的浅蓝色柱子一样高：写小吴的时候，它的写法和写小王时一样熟练。

再看数字。小王那行，「5」是 96.1%，「21」是 99.6%，乘起来 $0.9611 \times 0.9964 \approx 0.958$，就是图 3 里小王的 95.8%。小吴那行，365 天机会均等，3 月有 31 天，所以「3」的概率是 $31/365 = 8.5\%$；写了 3 月之后，31 天里挑一天，「7」是 $1/31 = 3.2\%$。乘起来：

$$
\frac{31}{365} \times \frac{1}{31} = \frac{1}{365} = 0.27\%
$$

抽中「3 月 7 日」的机会只有 0.27%。但抽签总得抽出一张，抽中**某一个具体日期**的机会接近 100%。这一次是 3 月 7 日，下一次就换了别的。第一步里问三次得到三个不同的日期，道理是一样的。就算不抽签，每一步都挑概率最高的写，它也照样会写出一个日期，只不过每次都是同一个。

所以编造的句子有一个特点：**写法是真会，内容是真不会**。读起来通不通顺，只说明写法练得熟，和内容对不对没有关系。

## 第五步：没见过的人有多少，数一数就知道

别人来问生日，有时问到小王，有时问到小吴。要知道模型总共会错多少，得先知道：有多少问题，会问到它从没见过的人？

难处在于，没见过的人恰恰不在手里的 20 句话里，没法直接数。有一个巧办法：**把手里的每一句话，轮流当成「新来的一句」**。拿掉第一句，看剩下的 19 句里还有没有这个人；放回去，再拿掉第二句；这样做 20 次。

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="把 20 句话逐句拿掉，检查剩下 19 句里还有没有同一个人">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--fg)">语料里的 20 句，每次拿掉一句：</text><rect x="8.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="28.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小李</text><rect x="55.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="75.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小王</text><rect x="102.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="122.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小李</text><rect x="149.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="169.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小王</text><rect x="196.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="216.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小陈</text><rect x="243.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--ok)"/><text x="263.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--paper)">小赵</text><rect x="290.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="310.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小王</text><rect x="337.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="357.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小张</text><rect x="384.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="404.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小王</text><rect x="431.0" y="34.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="451.5" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小王</text><rect x="8.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="28.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小张</text><rect x="55.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="75.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小李</text><rect x="102.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--ok)"/><text x="122.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--paper)">小周</text><rect x="149.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="169.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小李</text><rect x="196.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="216.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小陈</text><rect x="243.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="263.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小张</text><rect x="290.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="310.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小王</text><rect x="337.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--ok)"/><text x="357.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--paper)">小钱</text><rect x="384.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--ok)"/><text x="404.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--paper)">小孙</text><rect x="431.0" y="76.0" width="41.0" height="32.0" rx="5" style="fill:var(--accent);opacity:0.28"/><text x="451.5" y="97.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">小李</text><text x="8.0" y="148.0" font-size="15" text-anchor="start" style="fill:var(--fg)">剩下的 19 句里，还有没有这个人？</text><rect x="8.0" y="162.0" width="368.2" height="30.0" rx="5" style="fill:var(--accent);opacity:0.28"/><rect x="379.2" y="162.0" width="92.8" height="30.0" rx="5" style="fill:var(--ok)"/><text x="193.6" y="182.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">还有：16 句</text><text x="425.6" y="182" font-size="15" text-anchor="middle" style="fill:var(--paper)">没了：4 句</text>
</svg>
<figcaption>图 5　把每一句轮流当成「新来的一句」。只有绿色的 4 句，会让模型碰到一个没见过的人：4 / 20 = 20%。</figcaption>
</figure>

拿掉一句小王，剩下的 19 句里还有 5 句小王，算见过。拿掉小赵那一句，剩下的 19 句里就没有小赵了，算没见过。会变成「没见过」的，正好是只出现过一次的人：

$$
\frac{\text{只出现过一次的句数}}{\text{总句数}} = \frac{4}{20} = 20\%
$$

于是可以估计：**下一句话有大约 20% 的机会，说的是一个从没见过的人。** 这个办法叫 Good–Turing 估计，出自图灵和他的同事古德（I. J. Good），最早写进论文是 1953 年。

它准不准？造一个答案已知的世界来验。假设这 20 句话，是从 29 个人里按机会抽出来的：小王、小李、小张、小陈常被提到，机会是 28%、22%、15%、10%；另外 25 个人很冷门，每人 1%。加起来正好 100%。20 句里露过面的冷门人物有 4 个，还有 21 个没露面，小吴就是其中之一。所以真正没见过的占 $21 \times 1\% = 21\%$，估出来的是 20%。

一次接近可能是碰巧。看平均：一个人被提到的机会是 $w$，那么

- 某一句说的是他、其余 19 句都没提他，机会是 $w(1-w)^{19}$。
- 20 句都没提他、下一句说的是他，机会是 $w(1-w)^{20}$。

第一个式子把 29 个人加起来，是「只出现过一次」的平均比例，22.9%；第二个加起来，是「没见过」的平均比例，22.4%。两个式子只差一个 $(1-w)$。25 个冷门的人合起来占了大头（20.7% 和 20.4%），对他们来说 $1-w = 0.99$，几乎就是 1；常被提到的四个人合起来只贡献 2% 左右（2.3% 和 2.0%），差一点也影响不大。所以**平均下来**两边很接近。单独一份语料会晃，实验 02 可以反复重抽来看。

<details class="pause"><summary>停一下：另一份语料也是 20 句，20 句说的是 20 个不同的人。估出来没见过的占多少？这合理吗？</summary>

每个人都只出现过一次，$20/20 = 100\%$：下一句几乎肯定又是一个新的人。

合理。读了 20 句，一次重复都没碰到，说明人多得很，手里这 20 个只是极小的一角。反过来，如果每个人都出现过好多次，说明能碰到的人差不多都碰到了。

</details>

## 第六步：读多少遍，也降不到这条线以下

把前面几步合起来。按同样的机会来问生日，问到谁、答对没有，都能算。先只读一遍语料，再读两遍、三遍，一直到十遍：

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="语料反复读，答错的比例下降，但停在没见过的人所占的比例上">
<rect x="52.0" y="91.9" width="410.0" height="104.1" rx="0" style="fill:var(--warn);opacity:0.16"/><line x1="52.0" y1="196.0" x2="462.0" y2="196.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="44.0" y="201.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0%</text><text x="44.0" y="151.3" font-size="14" text-anchor="end" style="fill:var(--muted)">10%</text><text x="44.0" y="101.6" font-size="14" text-anchor="end" style="fill:var(--muted)">20%</text><text x="44.0" y="51.9" font-size="14" text-anchor="end" style="fill:var(--muted)">30%</text><polyline points="66.0,47.7 108.4,76.5 150.9,82.1 193.3,84.7 235.8,86.2 278.2,87.1 320.7,87.8 363.1,88.3 405.6,88.7 448.0,89.1" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><circle cx="66.0" cy="47.7" r="4" style="fill:var(--warn)"/><circle cx="108.4" cy="76.5" r="4" style="fill:var(--warn)"/><circle cx="150.9" cy="82.1" r="4" style="fill:var(--warn)"/><circle cx="193.3" cy="84.7" r="4" style="fill:var(--warn)"/><circle cx="235.8" cy="86.2" r="4" style="fill:var(--warn)"/><circle cx="278.2" cy="87.1" r="4" style="fill:var(--warn)"/><circle cx="320.7" cy="87.8" r="4" style="fill:var(--warn)"/><circle cx="363.1" cy="88.3" r="4" style="fill:var(--warn)"/><circle cx="405.6" cy="88.7" r="4" style="fill:var(--warn)"/><circle cx="448.0" cy="89.1" r="4" style="fill:var(--warn)"/><text x="76.0" y="49.7" font-size="15" text-anchor="start" style="fill:var(--warn)">29.8%</text><text x="454.0" y="79.1" font-size="15" text-anchor="end" style="fill:var(--warn)">21.5%</text><text x="257.0" y="143.8" font-size="15" text-anchor="middle" style="fill:var(--fg)">问到没见过的人，读多少遍都没用（20.9%）</text><text x="66.0" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1 遍</text><text x="235.8" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5 遍</text><text x="448.0" y="216.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10 遍</text>
</svg>
<figcaption>图 6　橙线是答错的比例。反复读能把见过的人背牢，所以线往下走；浅橙色那一块是从没见过的人，它不动。</figcaption>
</figure>

读一遍，答错 29.8%。拆开看是三块：没见过的人占 20.9 个百分点，只见过一次的 4 个人占 3.5 个，常被提到的 4 个人偶尔也会说错，占 5.4 个。读两遍降到 24.0%，五遍 22.1%，十遍 21.5%。见过的人越背越牢，后两块越来越小；第一块一点不动，没见过的人占 21%，每次只有 $1/365$ 的机会蒙对，错的就是 $21\% \times \frac{364}{365} = 20.9\%$。所以线停在 20.9% 附近。

这条线在哪，第五步已经从语料里数出来了：约等于只出现过一次的比例，20%。论文证明的就是这件事：**基座模型的错误率，大致不会低于训练数据里「只出现过一次的事实」所占的比例。**

这句话有前提，漏掉就会说过头：

- **说的是基座模型**，也就是只做过预训练、老老实实模仿语料的模型。它不等于「幻觉不可避免」：一个对什么都说「不知道」的模型，一次也不会编。论文的公式里专门减去一项，量的是模型给的概率准不准：老实模仿语料的模型，这一项很小；什么都不答的模型，这一项很大，这条线就管不着它了。
- **说的是没规律的事实**，而且提问的分布和语料一样。
- **语料要大。** 公式里另外还要减两项。一项是 2 除以错误答案的个数，生日有 364 个错误答案，就是 $2/364 = 0.5\%$。另一项是 $\dfrac{35 + 6\ln N}{\sqrt N}$，$N$ 是语料的条数。10 亿条时它是 0.5%，100 万条时 11.8%，只有 20 条时约等于 12，比 100% 还大，等于什么都没保证。我们的 20 句话只用来看清道理。
- **假设语料全是对的。** 真实语料里本来就有错，论文估计错误率还会更高。

## 第七步：模型自己其实有数

小王和小吴，模型都能报出一个日期。区别在它心里：一个概率集中在一天上，一个平摊在 365 天上。这个区别从外面也看得出来，只要多问几次。用读完一遍的模型，每人问 20 次：

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="同一个问题各问 20 次，答案在一年里的分布">
<text x="8.0" y="58.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">小王</text><text x="8.0" y="76.0" font-size="12" text-anchor="start" style="fill:var(--muted)">见过 6 次</text><line x1="74.0" y1="62.0" x2="462.0" y2="62.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="74.0" y1="62.0" x2="74.0" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="107.0" y1="62.0" x2="107.0" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="136.7" y1="62.0" x2="136.7" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="169.7" y1="62.0" x2="169.7" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="201.6" y1="62.0" x2="201.6" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="234.5" y1="62.0" x2="234.5" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="266.4" y1="62.0" x2="266.4" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="299.4" y1="62.0" x2="299.4" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="332.3" y1="62.0" x2="332.3" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="364.2" y1="62.0" x2="364.2" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="397.2" y1="62.0" x2="397.2" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="429.0" y1="62.0" x2="429.0" y2="67.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><circle cx="222.8" cy="54.0" r="10.788225099390857" style="fill:var(--accent);opacity:0.75"/><text x="222.8" y="35.6" font-size="14" text-anchor="middle" style="fill:var(--accent)">5 月 21 日 × 19</text><circle cx="277.0" cy="54.0" r="4.0" style="fill:var(--accent);opacity:0.75"/><text x="8.0" y="142.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">小赵</text><text x="8.0" y="160.0" font-size="12" text-anchor="start" style="fill:var(--muted)">见过 1 次</text><line x1="74.0" y1="146.0" x2="462.0" y2="146.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="74.0" y1="146.0" x2="74.0" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="107.0" y1="146.0" x2="107.0" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="136.7" y1="146.0" x2="136.7" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="169.7" y1="146.0" x2="169.7" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="201.6" y1="146.0" x2="201.6" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="234.5" y1="146.0" x2="234.5" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="266.4" y1="146.0" x2="266.4" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="299.4" y1="146.0" x2="299.4" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="332.3" y1="146.0" x2="332.3" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="364.2" y1="146.0" x2="364.2" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="397.2" y1="146.0" x2="397.2" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="429.0" y1="146.0" x2="429.0" y2="151.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><circle cx="80.4" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="88.9" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="112.3" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="129.3" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="145.2" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="159.0" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="163.3" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="178.2" cy="138.0" r="5.6" style="fill:var(--ok);opacity:0.75"/><text x="178.2" y="122.6" font-size="14" text-anchor="middle" style="fill:var(--ok)">4 月 9 日 × 2</text><circle cx="182.4" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="188.8" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="209.0" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="210.1" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="232.4" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="269.6" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="286.6" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="296.2" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="411.0" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="429.0" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><circle cx="443.9" cy="138.0" r="4.0" style="fill:var(--ok);opacity:0.75"/><text x="8.0" y="226.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">小吴</text><text x="8.0" y="244.0" font-size="12" text-anchor="start" style="fill:var(--muted)">见过 0 次</text><line x1="74.0" y1="230.0" x2="462.0" y2="230.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="74.0" y1="230.0" x2="74.0" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="88.9" y="251.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1 月</text><line x1="107.0" y1="230.0" x2="107.0" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="136.7" y1="230.0" x2="136.7" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="151.6" y="251.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3 月</text><line x1="169.7" y1="230.0" x2="169.7" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="201.6" y1="230.0" x2="201.6" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="216.4" y="251.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5 月</text><line x1="234.5" y1="230.0" x2="234.5" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="266.4" y1="230.0" x2="266.4" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="281.3" y="251.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">7 月</text><line x1="299.4" y1="230.0" x2="299.4" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="332.3" y1="230.0" x2="332.3" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="347.2" y="251.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">9 月</text><line x1="364.2" y1="230.0" x2="364.2" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="397.2" y1="230.0" x2="397.2" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><text x="412.0" y="251.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">11 月</text><line x1="429.0" y1="230.0" x2="429.0" y2="235.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><circle cx="77.2" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="87.8" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="105.9" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="110.1" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="129.3" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="167.5" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="170.7" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="179.2" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="215.4" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="216.4" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="226.0" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="231.3" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="276.0" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="284.5" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="334.4" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="365.3" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="371.6" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="372.7" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="386.5" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/><circle cx="404.6" cy="222.0" r="4.0" style="fill:var(--warn);opacity:0.75"/>
</svg>
<figcaption>图 7　每个人的生日各问 20 次，一个点是一次回答（点越大，同一天说得越多）。小王的回答挤在一处，小吴的散得满年都是。</figcaption>
</figure>

小王 20 次里有 19 次是 5 月 21 日。小吴 20 次给出 20 个不同的日期。小赵只见过一次，4 月 9 日说了 2 次，其余也散开了。

随便拿两次回答来比，答案一样的机会有多大？小王两次都说 5 月 21 日，是 $0.958 \times 0.958 = 0.918$，约 92%。小赵两次都说 4 月 9 日，是 $0.130 \times 0.130 = 0.017$，加上两次碰巧撞上同一个别的日期，一共 1.9%。小吴只能靠碰巧，$1/365$，也就是 0.27%。编的答案散在很多种可能里的时候，**越是编的，越对不上自己**。

真实的模型也有这个信号，两类证据：

- **从外面看。** OpenAI 的事实问答题集 SimpleQA 发布时，把每道题问了 100 次。一个答案重复得越多，它对的机会就越大，几个模型都是这样。但重复得多不等于对：从论文的图上看，100 次几乎都答得一样的那些题，GPT-4o 对了不到八成，GPT-4o mini 只对了三成左右。
- **从里面看。** Anthropic 2025 年拆开 Claude 3.5 Haiku，发现里面有一组信号表示「这个我答不了」，默认是亮着的；碰到认识的人或事，另一组「这个我知道」的信号会把它压下去，模型才开始回答。（怎样在模型里找到这种信号，后面「拆开模型看」那一讲会讲。）研究者拿一个它不认识的名字，问它「这人是练什么运动的」，它本来说查不到；人为点亮「这个我知道」之后，它就编出了一项运动。

第二条还能解释一种很常见的编造：名字很熟，细节却没背过。问它一位知名研究者写过什么论文，它报出了一篇很有名、却不是这个人写的论文。他们的推测是，名字够熟，点亮了「我知道」，压住了「答不了」，模型就接着写了下去。

信号在里面，却没有说出口。下面看为什么。

## 第八步：示范可以教会它说「不知道」，也可以教坏它

预训练之后的 SFT，用示范教模型怎么回答（后训练那一讲）。既然 20 句语料里一句「不知道」也没有，那就补上：写一批示范，让它在不会的题上说「不知道」。方向是对的，但示范写给哪道题，效果完全不同：

| | 示范里写出答案 | 示范里写「不知道」 |
| --- | --- | --- |
| **小王**（模型背过） | 学会把知道的说出来 | 学会了躲：知道也不说 |
| **小吴**（模型没见过） | **学会了编**：没见过的人也照样报日期 | 学会承认不知道 |

「小吴、写出答案」这一格最容易踩中。写示范的人查得到小吴的生日，于是写下「10 月 19 日」。这句话是对的，可模型从来没见过小吴，它从这条示范里学到的是：碰到不认识的人，也报一个日期。

2024 年有一项研究专门试过这件事：往微调数据里掺进模型原来不知道的事实。模型学这些新事实学得很慢；而学会的越多，它在别的问题上编造的倾向也越高，大致是一条直线。

所以写示范之前，得先弄清楚模型知道什么。Llama 3 的做法是：从预训练数据里抽一段文字，让模型据此出题，再让它把这些题答几遍，对照原文判分。每次都说得很具体、每次都错的，就把示范写成拒答。

有了这样的示范，毛病应该能治好。可是示范之后还有强化学习，还有各家榜单，它们又在往反方向推。

## 第九步：猜错不亏

换成一张考卷：100 道四选一，问的都是生日。来考的两个模型读过同样的语料，都把见过的人背得滚瓜烂熟。按第五步估出来的 20%，100 题里有 20 题问的是没见过的人。

- **老实的**：会的 80 题答对，其余 20 题写「不知道」。
- **敢猜的**：会的 80 题答对，其余 20 题随便选一个。四选一，平均蒙对 $20 \times \frac14 = 5$ 题，错 15 题。

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="两份 100 道题的答卷，老实的留 20 道空白，敢猜的把 20 道都猜了">
<text x="12.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">老实的</text><rect x="12.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="33.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="54.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="75.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="96.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="117.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="138.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="159.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="180.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="201.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="12.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="33.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="54.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="75.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="96.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="117.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="138.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="159.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="180.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="201.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="12.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="33.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="54.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="75.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="96.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="117.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="138.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="159.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="180.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="201.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="12.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="33.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="54.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="75.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="96.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="117.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="138.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="159.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="180.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="201.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="12.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="33.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="54.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="75.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="96.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="117.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="138.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="159.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="180.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="201.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="12.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="33.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="54.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="75.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="96.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="117.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="138.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="159.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="180.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="201.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="12.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="33.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="54.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="75.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="96.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="117.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="138.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="159.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="180.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="201.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="12.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="33.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="54.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="75.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="96.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="117.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="138.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="159.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="180.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="201.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="12.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="33.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="54.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="75.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="96.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="117.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="138.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="159.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="180.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="201.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="12.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="33.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="54.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="75.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="96.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="117.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="138.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="159.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="180.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><rect x="201.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--line)"/><text x="12.0" y="222.0" font-size="15" text-anchor="start" style="fill:var(--fg)">对 80，空 20，错 0</text><text x="258.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">敢猜的</text><rect x="258.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="279.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="300.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="321.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="342.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="363.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="384.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="405.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="447.0" y="32.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="258.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="279.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="300.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="321.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="342.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="363.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="384.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="405.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="447.0" y="49.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="258.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="279.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="300.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="321.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="342.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="363.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="384.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="405.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="447.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="258.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="279.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="300.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="321.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="342.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="363.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="384.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="405.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="447.0" y="83.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="258.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="279.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="300.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="321.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="342.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="363.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="384.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="405.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="447.0" y="100.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="258.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="279.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="300.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="321.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="342.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="363.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="384.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="405.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="447.0" y="117.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="258.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="279.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="300.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="321.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="342.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="363.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="384.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="405.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="447.0" y="134.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="258.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="279.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="300.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="321.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="342.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="363.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="384.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="405.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="426.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="447.0" y="151.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="258.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="279.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="300.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="299.0" y="167.0" width="20.0" height="16.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><rect x="321.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="342.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="363.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="384.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="405.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="404.0" y="167.0" width="20.0" height="16.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><rect x="426.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="447.0" y="168.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="258.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="279.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="278.0" y="184.0" width="20.0" height="16.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><rect x="300.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="321.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="342.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="341.0" y="184.0" width="20.0" height="16.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><rect x="363.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="384.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="405.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><rect x="426.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--accent)"/><rect x="425.0" y="184.0" width="20.0" height="16.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><rect x="447.0" y="185.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="258.0" y="222.0" font-size="15" text-anchor="start" style="fill:var(--fg)">对 85，空 0，错 15</text>
</svg>
<figcaption>图 8　一格是一道题：蓝色答对，橙色答错，灰色写「不知道」。描了边的 5 格是蒙对的。按「对了几道」排名，右边赢。</figcaption>
</figure>

模型评测那一讲里，判分规则只有对和错两种，「不知道」没有得分，和答错一样。按这个规则，老实的 80 分，敢猜的 85 分。两个模型知道的一样多，敢猜的那个多说了 15 句错话，排名反而更高。

单看一道题更清楚：猜，平均得 $\frac14$ 分；不猜，得 0 分。换成填空，蒙对的机会只有 $1/365$，那也比 0 大。只要答错不扣分，**猜永远不吃亏**。

训练里也是同一套规则。后训练那一讲的可验证奖励，对了给 1，其余给 0。同一道不会的题采 4 个回答：一个蒙对，两个猜错，一个说不知道，奖励是 $(1, 0, 0, 0)$。那一讲算过这一组的优势：蒙对的是 $+1.73$，被加强；另外三个都是 $-0.58$，被压低。说「不知道」和答错，挨的是同样的一下。

2025 年那篇论文查了 10 套常用的评测，其中 9 套只分对错，说「不知道」一分没有；剩下的一套请模型按 10 分制打分，只可能给「不知道」一点分。

## 第十步：答错扣分，把握多大才值得答

改法很简单：答对得 1 分，说「不知道」得 0 分，答错**扣 $c$ 分**。

设一道题上模型的把握是 $p$，也就是答对的机会。答对的机会 $p$ 得 1 分，答错的机会 $1-p$ 扣 $c$ 分，平均得分是：

$$
p \times 1 - (1 - p) \times c
$$

先代数字。把握 0.3，不扣分时是 $0.3$，比 0 高，该猜。答错扣 1 分时是 $0.3 - 0.7 \times 1 = -0.4$，比 0 低，该说「不知道」。

那么把握到多大，答和不答正好一样？让平均得分等于 0，一步一步解：

$$
\begin{aligned}
p - (1-p)\,c &= 0 \\
p - c + pc &= 0 \\
p\,(1 + c) &= c \\
p &= \frac{c}{1+c}
\end{aligned}
$$

第二行把括号拆开，第三行把 $c$ 移到右边、左边提出 $p$，第四行两边除以 $1+c$。这个分界记作门槛 $t$：把握大于 $t$ 才值得答。扣 1 分，$t = 1/2$；扣 3 分，$t = 3/4$。

<figure class="fig">
<svg viewBox="0 0 480 266" role="img" aria-label="猜一题的平均得分随把握变化的四条直线，每条对应一种扣分">
<line x1="52.0" y1="18.0" x2="52.0" y2="238.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.0" y1="128.0" x2="380.0" y2="128.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><text x="44.0" y="23.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="44.0" y="133.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="44.0" y="243.0" font-size="14" text-anchor="end" style="fill:var(--muted)">−1</text><line x1="52.0" y1="128.0" x2="380.0" y2="18.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="52.0" y1="164.7" x2="380.0" y2="18.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><line x1="52.0" y1="238.0" x2="380.0" y2="18.0" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><line x1="216.0" y1="238.0" x2="380.0" y2="18.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:2 4;fill:none"/><circle cx="134.0" cy="128.0" r="5.5" style="fill:var(--accent)"/><text x="134.0" y="152.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.25</text><circle cx="216.0" cy="128.0" r="5.5" style="fill:var(--accent)"/><text x="216.0" y="152.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.5</text><circle cx="298.0" cy="128.0" r="5.5" style="fill:var(--accent)"/><text x="312.0" y="152.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.75</text><text x="58.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--warn)">不扣分</text><text x="58.0" y="186.7" font-size="15" text-anchor="start" style="fill:var(--fg)">扣 1/3 分</text><text x="82.0" y="236.0" font-size="15" text-anchor="start" style="fill:var(--fg)">扣 1 分</text><text x="236.0" y="236.0" font-size="15" text-anchor="start" style="fill:var(--fg)">扣 3 分</text><text x="388.0" y="133.0" font-size="15" text-anchor="start" style="fill:var(--muted)">不知道：0 分</text><text x="380.0" y="260.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="52.0" y="260.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="216.0" y="260.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0.5</text><text x="134.0" y="260.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">把握</text>
</svg>
<figcaption>图 9　横轴是把握，纵轴是猜这一题平均得几分。灰色横线是「不知道」的 0 分。不扣分时，橙线从不低于它；一扣分，就要到蓝点右边才值得答。</figcaption>
</figure>

反过来，想要一个门槛 $t$，该扣几分？从 $t(1+c) = c$ 出发，拆开是 $t + tc = c$，把 $tc$ 移过去是 $t = c - tc = c(1-t)$，两边除以 $1-t$：

$$
c = \frac{t}{1-t}
$$

要求「九成把握才许答」，$c = 0.9/0.1 = 9$，错一题要赔掉九题的分。

把它用回第九步的两份卷子。老实的没有答错，怎么扣都是 80 分：

| 答错扣几分 | 门槛 | 老实的 | 敢猜的 |
| --- | --- | --- | --- |
| 0 | 0 | 80 | $85 - 15 \times 0 = 85$ |
| 1/3 | 0.25 | 80 | $85 - 15 \times \tfrac13 = 80$ |
| 1 | 0.5 | 80 | $85 - 15 \times 1 = 70$ |
| 3 | 0.75 | 80 | $85 - 15 \times 3 = 40$ |

第二行打平不是巧合：四选一瞎猜的把握是 0.25，正好等于扣 $\frac13$ 分时的门槛，猜和不猜一样。扣得再重一点，敢猜的就落到后面去了。

人的考试早就这么做过。美国的 SAT 以前是五选一，答错扣 $\frac14$ 分，瞎猜的平均得分是 $0.2 - 0.8 \times \frac14 = 0$；2016 年改版后取消了扣分。

训练时也可以照此改奖励。还是那 4 个回答，对的 1 分，错的 $-1$ 分，不知道 0 分：$(1, -1, -1, 0)$。平均是 $-0.25$，标准差 0.829，「不知道」的优势是 $(0 + 0.25)/0.829 = +0.30$，从被压低变成了被加强。

<details class="pause"><summary>停一下：规则写明「九成把握才许答」，也就是答错扣 9 分。一道题你有八成把握，答不答？</summary>

不答。平均得分是 $0.8 - 0.2 \times 9 = 0.8 - 1.8 = -1$，比「不知道」的 0 分低。

八成把握听起来很高，但门槛是 0.9。同一个把握，在「扣 1 分」的规则下就该答：$0.8 - 0.2 = 0.6$。该不该答，由把握和规则一起决定，所以规则应该事先写在题目里，让答题的人知道。

</details>

## 第十一步：两个真实模型，名次对调

这不是只在玩具里才有的事。OpenAI 在介绍那篇论文的文章里，摆出了自家两个模型在 SimpleQA 上的成绩：

<figure class="fig">
<svg viewBox="0 0 480 170" role="img" aria-label="两个真实模型在 SimpleQA 上答对、弃答、答错的比例">
<text x="12.0" y="23.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">gpt-5-thinking-mini</text><rect x="12.0" y="32.0" width="98.3" height="32.0" rx="3" style="fill:var(--accent)"/><text x="62.2" y="53.5" font-size="15" text-anchor="middle" style="fill:var(--paper)">对 22%</text><rect x="112.3" y="32.0" width="235.1" height="32.0" rx="3" style="fill:var(--line)"/><text x="230.9" y="53.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">不知道 52%</text><rect x="349.4" y="32.0" width="116.6" height="32.0" rx="3" style="fill:var(--warn)"/><text x="408.7" y="53.5" font-size="15" text-anchor="middle" style="fill:var(--paper)">错 26%</text><text x="12.0" y="105.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">o4-mini</text><rect x="12.0" y="114.0" width="107.4" height="32.0" rx="3" style="fill:var(--accent)"/><text x="66.7" y="135.5" font-size="15" text-anchor="middle" style="fill:var(--paper)">对 24%</text><rect x="121.4" y="114.0" width="2.6" height="32.0" rx="3" style="fill:var(--line)"/><text x="123.7" y="164.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">不知道 1%</text><rect x="126.0" y="114.0" width="340.0" height="32.0" rx="3" style="fill:var(--warn)"/><text x="297.0" y="135.5" font-size="15" text-anchor="middle" style="fill:var(--paper)">错 75%</text>
</svg>
<figcaption>图 10　两个真实模型在 SimpleQA 上的成绩（数字来自 OpenAI 2025 年 9 月的文章）。蓝色几乎一样长，橙色一条是另一条的近三倍。</figcaption>
</figure>

按「对了几道」，o4-mini 是 24%，gpt-5-thinking-mini 是 22%，前者领先。可是 o4-mini 有 75% 的题答错了，它几乎从不说不知道。换几种扣分规则各算一次：

| 规则 | gpt-5-thinking-mini | o4-mini |
| --- | --- | --- |
| 不扣分 | $22$ | $24$ |
| 错一题扣 1 分 | $-4$ | $-51$ |
| 错一题扣 3 分 | $-56$ | $-201$ |

扣到多少，名次开始对调？让两边相等：$22 - 26c = 24 - 75c$，移项得 $49c = 2$，$c = 0.041$。错一题只要扣 0.05 分，名次就反过来了。

这种计分的榜单已经有了。Artificial Analysis 的 AA-Omniscience 用几千道各行各业的专业知识题，答对加分，答错扣同样多的分，说「不知道」不扣。2026 年 12 月 28 日查到的结果里，两种排法的第一名不是同一个：

- 只看答对的比例：Claude Fable 5.2 第一，79%；Claude Opus 5.6 是 76%。
- 对的减去错的：Claude Opus 5.6 第一，69 分；Claude Fable 5.2 是 67 分。

少答对 3 个百分点，却排到前面，因为它错得更少。按页面上公布的数字倒推，两者答错的题各占约 7% 和 12%（取的都是各自最高的思考档位）。

<details class="pause"><summary>停一下：在「错一题扣 1 分」的规则下，一个对什么都说「不知道」的模型得几分？它该排第几？</summary>

0 分，比上面表里的 $-4$ 分和 $-51$ 分都高，排第一。

这不荒唐。扣 1 分对应的门槛是 0.5，而这两个模型凡是开口作答的题，答对的比例只有 $22/48 = 45.8\%$ 和 $24/99 = 24.2\%$，都不到一半。SimpleQA 收题时先让模型把题答 4 遍（大多用 GPT-4），至少错一遍的才收，所以题目偏难。在这样的题上，照这个门槛，不如不答。

它也说明不能只罚错误：什么都不说的模型没有用。对了几道、错了几道，两个数要一起看。

</details>

## 第十二步：校准，说几成把握就对几成

用门槛来决定答不答，前提是模型对自己的把握估得准。这件事叫**校准**（calibration）：它说「八成把握」的那些题，真的有八成是对的。

回到 100 道题，让两个模型每题都作答，并且报出把握：

- **有分寸的**：见过的 80 题报 100%，全对；没见过的 20 题报 25%，对了 5 题，$5/20 = 25\%$。
- **嘴硬的**：见过的 80 题也报 100%，全对；没见过的 20 题报 90%，同样只对 5 题。

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="校准图：横轴是说出来的把握，纵轴是实际对的比例">
<line x1="70.0" y1="236.0" x2="330.0" y2="236.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="70.0" y1="236.0" x2="70.0" y2="16.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="70.0" y1="236.0" x2="330.0" y2="16.0" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:5 4;fill:none"/><text x="70.0" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0%</text><text x="135.0" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">25%</text><text x="62.0" y="186.0" font-size="13" text-anchor="end" style="fill:var(--muted)">25%</text><text x="200.0" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">50%</text><text x="62.0" y="131.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><text x="304.0" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">90%</text><text x="62.0" y="21.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><line x1="304.0" y1="42.0" x2="304.0" y2="164.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M304.0 172.0 L299.9 162.9 L308.1 162.9 z" style="fill:var(--warn)"/><circle cx="330.0" cy="16.0" r="9" style="fill:var(--accent)"/><circle cx="135.0" cy="181.0" r="6.5" style="fill:var(--accent)"/><circle cx="304.0" cy="181.0" r="6.5" style="fill:var(--warn)"/><text x="344.0" y="25.0" font-size="15" text-anchor="start" style="fill:var(--accent)">见过的 80 道</text><text x="147.0" y="201.0" font-size="15" text-anchor="start" style="fill:var(--accent)">说 25%，对 25%</text><text x="318.0" y="167.0" font-size="15" text-anchor="start" style="fill:var(--warn)">说 90%，</text><text x="318.0" y="187.0" font-size="15" text-anchor="start" style="fill:var(--warn)">只对 25%</text><text x="318.0" y="104.0" font-size="15" text-anchor="start" style="fill:var(--warn)">差 65 个百分点</text><text x="200.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">嘴上说的把握</text><text x="20" y="126.0" font-size="15" text-anchor="middle" transform="rotate(-90 20 126.0)" style="fill:var(--fg)">实际对的比例</text>
</svg>
<figcaption>图 11　落在虚线上，就是说几成对几成。蓝点是有分寸的那一个；橙点说九成把握，实际只对四分之一，掉到虚线下面。</figcaption>
</figure>

两个模型对错的题一模一样，差别只在橙点那条箭头：说九成，对两成半，差 65 个百分点。这个差别决定了门槛能不能用。规则是答错扣 1 分、门槛 0.5 时，有分寸的发现 0.25 不到 0.5，空掉 20 题，得 80 分；嘴硬的以为自己有 0.9，全答，得 $85 - 15 = 70$ 分。

预训练其实会把模型往「有分寸」的方向推。看交叉熵：一道题答对的机会是 0.25，模型报 $q$。有 0.25 的机会它是对的，损失是 $-\ln q$；有 0.75 的机会它是错的，损失是 $-\ln(1-q)$。平均下来是 $-0.25 \ln q - 0.75 \ln(1-q)$。代三个 $q$ 进去（1.386 就是 $-\ln 0.25$，其余一样）：

$$
\begin{aligned}
&q = 0.25\text{：} \\
&\quad 0.25 \times 1.386 + 0.75 \times 0.288 = 0.562 \\
&q = 0.90\text{：} \\
&\quad 0.25 \times 0.105 + 0.75 \times 2.303 = 1.753 \\
&q = 0.01\text{：} \\
&\quad 0.25 \times 4.605 + 0.75 \times 0.010 = 1.159
\end{aligned}
$$

报高了、报低了，损失都更大，照实报最小。GPT-4 的技术报告里就有这样一对图：预训练完的模型校准得很好，后训练之后明显变差。SimpleQA 的作者让模型直接用百分数报把握，结果也是普遍报得偏高。

现在可以把第四步说得更准确了。对小吴的每一个日期，模型给的都是 0.27%，而每个日期对的机会也正好是 0.27%，校准得无可挑剔。毛病出在最后一下：抽签只把「3 月 7 日」交到你手里，那个 0.27% 留在了里面，没有说出来。

## 第十三步：能做什么，挡不住什么

编造一路上有四段，每段有各自管用的办法：

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="四种对策各自对应哪一段问题">
<rect x="4.0" y="10.0" width="206.0" height="38.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><text x="107.0" y="34.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">语料里没有，或者没背牢</text><line x1="216.0" y1="29.0" x2="248.0" y2="29.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M256.0 29.0 L246.9 33.1 L246.9 24.9 z" style="fill:var(--accent)"/><rect x="262.0" y="10.0" width="214.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="369.0" y="34.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">给资料、给查询工具</text><rect x="4.0" y="66.0" width="206.0" height="38.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><text x="107.0" y="90.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">有信号，却没说出口</text><line x1="216.0" y1="85.0" x2="248.0" y2="85.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M256.0 85.0 L246.9 89.1 L246.9 80.9 z" style="fill:var(--accent)"/><rect x="262.0" y="66.0" width="214.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="369.0" y="90.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">写明：不确定就说不知道</text><rect x="4.0" y="122.0" width="206.0" height="38.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><text x="107.0" y="146.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">训练和考试时，猜了不亏</text><line x1="216.0" y1="141.0" x2="248.0" y2="141.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M256.0 141.0 L246.9 145.1 L246.9 136.9 z" style="fill:var(--accent)"/><rect x="262.0" y="122.0" width="214.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="369.0" y="146.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">示范「不知道」，答错扣分</text><rect x="4.0" y="178.0" width="206.0" height="38.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><text x="107.0" y="202.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">答案已经写出来了</text><line x1="216.0" y1="197.0" x2="248.0" y2="197.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M256.0 197.0 L246.9 201.1 L246.9 192.9 z" style="fill:var(--accent)"/><rect x="262.0" y="178.0" width="214.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="369.0" y="202.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">多问几次，点开出处核对</text>
</svg>
<figcaption>图 12　左边橙色是编造一路上的四段，右边蓝色是各自管用的办法。一种办法只管一段。</figcaption>
</figure>

**给资料、给工具。** 管的是「没学过」。还是那 100 道题，如果有一本名册，20 个没见过的人里查得到 16 个，老实的模型就能答对 $80 + 16 = 96$ 题，只空 4 题。答案摆在上下文里，背生日变成了照着抄，而照抄是有规律的，它学得会。资料怎么找、怎么会找错，是 RAG 那一讲的事；让模型自己去查，是工具调用那一讲的事。要注意剩下的 4 题：查不到的时候，只要计分规则还鼓励猜，它照样会猜。

**写明可以说不知道。** 管的是「有信号，没说出口」。在 prompt 里写上「没有把握就说不知道」，Anthropic 的文档把它列为减少幻觉的第一条。最好把门槛也写出来，比如「九成把握才回答，答错比不答严重得多」。

**改示范、改计分。** 就是第八步和第十步，管的是训练。这是做模型的人的事，做评测的人也有份：你给自己的任务做小 eval 时，把「答错」和「不知道」分开数。

**多问几次，再核对出处。** 管的是「已经写出来了」。第七步算过，如果编的答案散在几百种可能里（日期、页码），两次对得上的机会很小。所以重要的事实，另开几个对话各问一遍，对不上就别信。但对得上也不能证明是真的：是非题随便猜也常常一致，模型还可能每次都编出同一个看着最像的答案。它给了出处，就点开看原文里有没有这句话。

有几种错，这些办法挡不住：

- **资料或语料本身是错的。** 如果语料里 6 句小王的生日都写错了，模型会背得很牢，问 20 次都是同一个错答案。多问几次只能抓到「没把握的错」，抓不到「有把握的错」。
- **明明会，也会答错。** 2025 年有研究发现，有些题模型平时能稳定答对，换一种无关紧要的问法就答错，而且把握很高。现有的缓解办法，用在这类错误上比用在别的错误上效果差。
- **错了以后接着圆。** 先给出一个错答案，再让它解释，它会顺着错的往下编理由。2023 年的一项研究把这些理由单独拿出来问，ChatGPT 能认出其中 67% 是错的，GPT-4 能认出 87%。所以核对要另开一个对话，不要在原来的对话里追问「你确定吗」。
- **门槛有代价。** 门槛越高，错得越少，空得也越多。

落到平时使用上，可以记住这一条：**越冷门、越具体，越要核对。** 日期、页码、条款编号、论文标题、电话号码，都是没规律、又可能只出现过一次的东西；它写得越流利，越不能当作证据。

## 实验里讲了什么

1. **自己定语料**：调每个人出现几次、读几遍，页面里真的训练一遍，再挑一个人连问 20 次，看答案是挤在一处还是散开。
2. **没见过的有多少**：从答案已知的世界里反复抽语料，比较「只出现过一次的比例」和真正没见过的比例；一份会晃，200 份平均几乎重合。
3. **一道题，该不该答**：拖把握和扣分，看平均得分什么时候越过 0。
4. **两份卷子**：拖会的题数、选项数和扣分，看老实的和敢猜的谁排前面；下面同时用同样的扣分给两个真实模型排名。
5. **校准**：拖「嘴硬」的程度，看点怎样掉到虚线下面，以及同一条门槛在它身上怎样失灵。
6. **多问几次**：同一题问几次，按一致程度决定信不信；再往语料里掺几个背错的，看哪种错抓不到。

## 和前后两讲的关系

上一讲讲怎么给模型打分，那张小考卷判分时只有对和错两种。这一讲接着看这样判分的后果：它既影响榜单怎么排，也影响模型被训练成什么样。再往前，预训练那一讲留下了「事实从统计里来」，RLHF 那一讲有一个「读起来很像、其实是编的」回答 C，它们的来历都在第二到第四步。

下一讲换一个方向：不问模型说得对不对，问一段文字是不是模型写的。用到的仍然是「模型觉得这个 token 有多意外」，也仍然要在两种错误之间画一条线。

## 延伸阅读

- Adam Tauman Kalai et al., *Why Language Models Hallucinate* (2025, arXiv 2509.04664)，本讲第一、六、九、十步的主要依据；OpenAI 同名文章（2025-09-05）有图 10 的数字
- Nikhil Kandpal et al., *Large Language Models Struggle to Learn Long-Tail Knowledge* (2022)，训练文档数和正确率的关系
- Zorik Gekhman et al., *Does Fine-Tuning LLMs on New Knowledge Encourage Hallucinations?* (2024)
- Jason Wei et al., *Measuring short-form factuality in large language models* (2024)，SimpleQA，以及用「问 100 次」量校准
- Jack Lindsey et al., *On the Biology of a Large Language Model* (Anthropic, 2025)，「答不了」和「我知道」两组信号
- Potsawee Manakul et al., *SelfCheckGPT* (2023)，只靠多次采样互相比对来找编造的句子
- Muru Zhang et al., *How Language Model Hallucinations Can Snowball* (2023)；Adi Simhi et al., *Trust Me, I'm Wrong* (2025)，两种挡不住的错
