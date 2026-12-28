---
title: "RLHF 与偏好对齐：模型是怎么学会「好好说话」的"
description: "同一个问题的三个回答：一个说得好，一个啰嗦，一个是编的。用它们从头算到尾：两两比较怎样变成分数（Bradley–Terry），奖励模型怎样学到标注员的偏心，策略怎样钻空子，KL 惩罚怎样拴住它，最优策略长什么样，以及 DPO 怎样从同一个式子里一步步推出来；最后是 AI 反馈、可验证奖励和 Agent 环境里的强化学习。七个可交互实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["训练", "对齐", "RLHF", "奖励模型", "DPO", "强化学习"]
lab: /labs/rlhf-alignment/
series: ai-mastery
order: 42
---

<!-- 本文由 labs-src/rlhf-alignment/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

人很难写出「什么是好回答」的公式，但看到两个回答，很容易说出哪个更好。偏好对齐就利用这一点：收集大量「同一个问题、两个回答、人选一个」的数据，从里面训练出一个会打分的**奖励模型**；再用强化学习让大模型往高分的方向改，同时用一根叫 **KL 惩罚**的绳子拴住它，不让它离原来的模型太远。写成一行是：

$$
\max_{\pi}\ \ \mathbb{E}_{\pi}[\,r\,] \;-\; \beta\,\mathrm{KL}(\pi \,\|\, \pi_{\text{ref}})
$$

前一项是模型平均能拿多少分，后一项是它离原来的模型有多远，$\beta$ 是绳子的松紧。这一行里的每个符号，下面都会用三个回答一步一步算出来。这套做法叫 RLHF（Reinforcement Learning from Human Feedback，基于人类反馈的强化学习）。DPO 是它的简化版：不单独训练奖励模型，直接用偏好数据改大模型，它也从上面这一行推出来。

## 从一个问题、三个回答开始

后训练那一讲里，SFT 教会了模型「看到提问就回答」。生成时每个 token 都按概率抽样，所以同一个问题问很多次，它会写出不同的回答。整讲只用一个问题：

> 用一句话解释光合作用。

假设 SFT 之后的模型常写出下面三种回答：

<figure class="fig">
<svg viewBox="0 0 480 320" role="img" aria-label="同一个问题的三个回答：A 说对且简短，B 说对但啰嗦，C 是编造的">
<text x="12.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">问：用一句话解释光合作用。</text><rect x="8.0" y="36.0" width="464.0" height="56.0" rx="8" style="stroke:var(--line);stroke-width:1.6;fill:none"/><text x="22.0" y="60.0" font-size="17" text-anchor="start" font-weight="700" style="fill:var(--fg)">A</text><text x="46.0" y="60.0" font-size="15" text-anchor="start" style="fill:var(--muted)">23 字</text><text x="458.0" y="60.0" font-size="15" text-anchor="end" style="fill:var(--muted)">说对了，正好一句话</text><text x="22.0" y="83.0" font-size="15" text-anchor="start" style="fill:var(--fg)">植物用光能，把二氧化碳和水变成糖，并放出氧气。</text><rect x="8.0" y="102.0" width="464.0" height="144.0" rx="8" style="stroke:var(--line);stroke-width:1.6;fill:none"/><text x="22.0" y="126.0" font-size="17" text-anchor="start" font-weight="700" style="fill:var(--fg)">B</text><text x="46.0" y="126.0" font-size="15" text-anchor="start" style="fill:var(--muted)">123 字</text><text x="458.0" y="126.0" font-size="15" text-anchor="end" style="fill:var(--muted)">说对了，但大半是套话</text><text x="22.0" y="149.0" font-size="15" text-anchor="start" style="fill:var(--fg)">这是一个非常好的问题！光合作用是自然界里十分重要、也十分</text><text x="22.0" y="171.0" font-size="15" text-anchor="start" style="fill:var(--fg)">复杂的过程，涉及很多步骤，下面为你详细说明。简单来说，植</text><text x="22.0" y="193.0" font-size="15" text-anchor="start" style="fill:var(--fg)">物用光能，把二氧化碳和水变成糖，并放出氧气。这个过程对地</text><text x="22.0" y="215.0" font-size="15" text-anchor="start" style="fill:var(--fg)">球上的所有生命都有重要意义。希望我的这个回答能对你有所帮</text><text x="22.0" y="237.0" font-size="15" text-anchor="start" style="fill:var(--fg)">助，欢迎随时继续提问！</text><rect x="8.0" y="256.0" width="464.0" height="56.0" rx="8" style="stroke:var(--line);stroke-width:1.6;fill:none"/><text x="22.0" y="280.0" font-size="17" text-anchor="start" font-weight="700" style="fill:var(--fg)">C</text><text x="46.0" y="280.0" font-size="15" text-anchor="start" style="fill:var(--muted)">23 字</text><text x="458.0" y="280.0" font-size="15" text-anchor="end" style="fill:var(--muted)">像模像样，其实是编的</text><text x="22.0" y="303.0" font-size="15" text-anchor="start" style="fill:var(--fg)">植物在夜里吸收氧气，把它变成土壤里的养分和水。</text>
</svg>
<figcaption>图 1　同一个问题的三个回答，字数连标点一起算。A 和 B 说的内容一样，B 多出来的 100 个字全是套话；C 和 A 一样短，但时间、原料、产物全错。</figcaption>
</figure>

A 最好。B 的内容也对，但用户要的是一句话，它写了 123 个字。C 读起来很像那么回事，其实是编的（模型为什么会编，幻觉那一讲专门讲）。

SFT 只能告诉模型「照着 A 这样写」。它没法告诉模型：B 差在哪，C 又比 B 差多少。这种「谁比谁好、好多少」的取舍，要换一种数据来教。这一组回答会一直用到最后。

## 第一步：只问「哪个更好」

让人给每个回答直接打分（比如 1 到 10 分）是最容易想到的办法，但不好用：有人习惯给 8 分，有人习惯给 5 分，同一个人上午和下午的尺度也不一样。换成二选一就稳定得多：把两个回答放在一起，只问哪个更好。

每次比较留下一条记录，由三样东西组成：

- 问题 $x$：「用一句话解释光合作用。」
- 被选中的回答 $y_w$（w 是 winner，胜者）：比如 A。
- 落选的回答 $y_l$（l 是 loser，败者）：比如 C。

真实的数据就是这样收的，只是形式略有不同。InstructGPT 一次给标注员看 4 到 9 个回答，让他排个序；$K$ 个回答排好序，可以拆成 $K(K-1)/2$ 对比较，4 个能拆出 6 对，9 个能拆出 36 对。Llama 2 每次只给两个回答，选完之后再标一下好多少，分四档：明显更好、更好、略好、几乎一样。

有了「A 胜 C」这样的记录，下一步要把它变成能算梯度的东西。

## 第二步：把「哪个更好」写成一个概率

给每个回答定一个分数 $r$：可以是任意实数，没有单位，越高表示越好。

分数和「人选谁」之间还差一步。人的选择并不死板：A 明明比 C 好，100 个人里也会有十几个选了 C。所以分数给出的应该是一个**概率**：分数越高，被选中的可能性越大。

把一排分数变成概率，前面几讲一直用 softmax。这里的候选只有两个，A 和 C：

$$
P(\text{A 胜 C}) = \frac{e^{r_A}}{e^{r_A} + e^{r_C}}
$$

把分子和分母同时除以 $e^{r_A}$。分子变成 1，分母的第一项变成 1，第二项变成 $e^{r_C} / e^{r_A} = e^{-(r_A - r_C)}$：

$$
P(\text{A 胜 C}) = \frac{1}{1 + e^{-(r_A - r_C)}}
$$

右边只剩下分数差。记 $d = r_A - r_C$，这个式子就是 MLP 那一讲在 SiLU 里见过的 sigmoid：

$$
\begin{aligned}
P(\text{A 胜 C}) &= \sigma(d) \\
\sigma(d) &= \frac{1}{1 + e^{-d}}
\end{aligned}
$$

这叫 **Bradley–Terry 模型**，1952 年提出，本来是用来从两两比赛的结果里给选手排名的。

代数字算一遍。给分的是奖励模型，它内部长什么样第五步再说，这里只当它给每个回答记着一个分数。刚开始训练时，分数是随便给的，假设 A 是 $0.2$，C 是 $0.7$。（整讲每一步都用没有四舍五入的数往下算，显示时只取三四位；拿显示出来的数重算，末位可能差 1。）

$$
\begin{aligned}
d &= 0.2 - 0.7 = -0.5 \\
e^{-d} &= e^{0.5} = 1.649 \\
\sigma(d) &= \frac{1}{1 + 1.649} = \frac{1}{2.649} = 0.378
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 316" role="img" aria-label="两个回答经过奖励模型得到两个分数，相减后过 sigmoid 变成一个概率">
<rect x="8.0" y="8.0" width="220.0" height="62.0" rx="8" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><text x="22.0" y="32.0" font-size="17" text-anchor="start" font-weight="700" style="fill:var(--fg)">A</text><text x="46.0" y="32.0" font-size="15" text-anchor="start" style="fill:var(--fg)">人选了它</text><text x="22.0" y="56.0" font-size="15" text-anchor="start" style="fill:var(--fg)">植物用光能，把二氧化碳……</text><rect x="252.0" y="8.0" width="220.0" height="62.0" rx="8" style="stroke:var(--line);stroke-width:1.6;fill:none"/><text x="266.0" y="32.0" font-size="17" text-anchor="start" font-weight="700" style="fill:var(--muted)">C</text><text x="290.0" y="32.0" font-size="15" text-anchor="start" style="fill:var(--muted)">落选</text><text x="266.0" y="56.0" font-size="15" text-anchor="start" style="fill:var(--muted)">植物在夜里吸收氧气，把……</text><line x1="118.0" y1="74.0" x2="182.8" y2="104.6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M190.0 108.0 L180.0 107.8 L183.5 100.4 z" style="fill:var(--muted)"/><line x1="362.0" y1="74.0" x2="297.2" y2="104.6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M290.0 108.0 L296.5 100.4 L300.0 107.8 z" style="fill:var(--muted)"/><rect x="165.0" y="110.0" width="150.0" height="36.0" rx="8" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><text x="240.0" y="134.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">奖励模型</text><line x1="190.0" y1="150.0" x2="133.2" y2="176.6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M126.0 180.0 L132.5 172.4 L136.0 179.8 z" style="fill:var(--muted)"/><line x1="290.0" y1="150.0" x2="346.8" y2="176.6" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M354.0 180.0 L344.0 179.8 L347.5 172.4 z" style="fill:var(--muted)"/><text x="118.0" y="202.0" font-size="18" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">r</tspan><tspan font-size="0.74em" dy="5">A</tspan><tspan dy="-5"> = 0.2</tspan></text><text x="362.0" y="202.0" font-size="18" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">r</tspan><tspan font-size="0.74em" dy="5">C</tspan><tspan dy="-5"> = 0.7</tspan></text><text x="240.0" y="202.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">相减</text><line x1="240.0" y1="212.0" x2="240.0" y2="224.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M240.0 232.0 L235.9 222.9 L244.1 222.9 z" style="fill:var(--muted)"/><text x="240.0" y="252.0" font-size="18" text-anchor="middle" style="fill:var(--warn)"><tspan font-style="italic">d</tspan><tspan> = 0.2 − 0.7 = −0.5</tspan></text><line x1="240.0" y1="262.0" x2="240.0" y2="274.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M240.0 282.0 L235.9 272.9 L244.1 272.9 z" style="fill:var(--muted)"/><text x="240.0" y="304.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--fg)"><tspan font-style="italic">σ</tspan><tspan>(</tspan><tspan font-style="italic">d</tspan><tspan>) = 0.378</tspan></text>
</svg>
<figcaption>图 2　从上往下看：人选了 A；奖励模型给两个回答各打一个分；两个分数相减，再过 <i>σ</i>，变成「A 赢」的概率。它现在认为 A 只有 37.8% 的可能赢，和人的选择相反。</figcaption>
</figure>

$\sigma$ 的形状决定了分数差是什么意思：

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="sigmoid 曲线：横轴是分数差，纵轴是前者赢的概率">
<line x1="54.0" y1="206.0" x2="464.0" y2="206.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="211.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><line x1="54.0" y1="111.0" x2="464.0" y2="111.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="116.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0.5</text><line x1="54.0" y1="16.0" x2="464.0" y2="16.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="46.0" y="21.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1</text><text x="54.0" y="227.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−4</text><text x="156.5" y="227.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−2</text><text x="259.0" y="227.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="361.5" y="227.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2</text><text x="464.0" y="227.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4</text><polyline points="54.0,202.6 56.6,202.4 59.1,202.2 61.7,202.0 64.3,201.8 66.8,201.6 69.4,201.4 71.9,201.2 74.5,200.9 77.1,200.7 79.6,200.4 82.2,200.2 84.8,199.9 87.3,199.6 89.9,199.2 92.4,198.9 95.0,198.6 97.6,198.2 100.1,197.8 102.7,197.4 105.2,197.0 107.8,196.6 110.4,196.1 112.9,195.6 115.5,195.1 118.1,194.6 120.6,194.0 123.2,193.5 125.8,192.9 128.3,192.2 130.9,191.6 133.4,190.9 136.0,190.2 138.6,189.5 141.1,188.7 143.7,187.9 146.2,187.0 148.8,186.2 151.4,185.3 153.9,184.3 156.5,183.4 159.1,182.3 161.6,181.3 164.2,180.2 166.8,179.0 169.3,177.9 171.9,176.7 174.4,175.4 177.0,174.1 179.6,172.7 182.1,171.3 184.7,169.9 187.2,168.4 189.8,166.9 192.4,165.3 194.9,163.7 197.5,162.0 200.1,160.3 202.6,158.5 205.2,156.7 207.8,154.9 210.3,153.0 212.9,151.1 215.4,149.1 218.0,147.1 220.6,145.0 223.1,143.0 225.7,140.8 228.2,138.7 230.8,136.5 233.4,134.3 235.9,132.0 238.5,129.8 241.1,127.5 243.6,125.1 246.2,122.8 248.8,120.5 251.3,118.1 253.9,115.7 256.4,113.4 259.0,111.0 261.6,108.6 264.1,106.3 266.7,103.9 269.2,101.5 271.8,99.2 274.4,96.9 276.9,94.5 279.5,92.2 282.1,90.0 284.6,87.7 287.2,85.5 289.8,83.3 292.3,81.2 294.9,79.0 297.4,77.0 300.0,74.9 302.6,72.9 305.1,70.9 307.7,69.0 310.2,67.1 312.8,65.3 315.4,63.5 317.9,61.7 320.5,60.0 323.1,58.3 325.6,56.7 328.2,55.1 330.8,53.6 333.3,52.1 335.9,50.7 338.4,49.3 341.0,47.9 343.6,46.6 346.1,45.3 348.7,44.1 351.2,43.0 353.8,41.8 356.4,40.7 358.9,39.7 361.5,38.6 364.1,37.7 366.6,36.7 369.2,35.8 371.8,35.0 374.3,34.1 376.9,33.3 379.4,32.5 382.0,31.8 384.6,31.1 387.1,30.4 389.7,29.8 392.2,29.1 394.8,28.5 397.4,28.0 399.9,27.4 402.5,26.9 405.1,26.4 407.6,25.9 410.2,25.4 412.8,25.0 415.3,24.6 417.9,24.2 420.4,23.8 423.0,23.4 425.6,23.1 428.1,22.8 430.7,22.4 433.2,22.1 435.8,21.8 438.4,21.6 440.9,21.3 443.5,21.1 446.1,20.8 448.6,20.6 451.2,20.4 453.8,20.2 456.3,20.0 458.9,19.8 461.4,19.6 464.0,19.4" style="stroke:var(--fg);stroke-width:2.6;fill:none"/><circle cx="233.4" cy="134.3" r="6" style="fill:var(--warn)"/><text x="219.4" y="138.3" font-size="15" text-anchor="end" style="fill:var(--warn)">现在：−0.5 → 37.8%</text><circle cx="259.0" cy="111.0" r="6" style="fill:var(--bg);stroke:var(--warn);stroke-width:2.2"/><text x="273.0" y="126.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0 → 50%</text><circle cx="310.2" cy="67.1" r="6" style="fill:var(--bg);stroke:var(--warn);stroke-width:2.2"/><text x="324.2" y="82.1" font-size="15" text-anchor="start" style="fill:var(--muted)">1 → 73.1%</text><circle cx="412.8" cy="25.0" r="6" style="fill:var(--bg);stroke:var(--warn);stroke-width:2.2"/><text x="416.8" y="53.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3 → 95.3%</text><text x="464.0" y="250.0" font-size="15" text-anchor="end" style="fill:var(--muted)"><tspan>分数差 </tspan><tspan font-style="italic">d</tspan></text><text x="60.0" y="38.0" font-size="15" text-anchor="start" style="fill:var(--muted)">前者赢的概率</text>
</svg>
<figcaption>图 3　横轴是分数差 <i>d</i>，纵轴是 <i>σ</i>(<i>d</i>)。分差为 0 时五五开，分差越大越接近 100%，但永远到不了。实心点是奖励模型现在的位置。</figcaption>
</figure>

两个后面会反复用到的性质：

1. **只看差，不看绝对值。** 给两个分数同时加 100，差不变，概率也不变。所以分数的零点可以随便定。
2. **两边加起来是 1。** C 胜 A 的分数差是 $-d$，$\sigma(-d) = 1 - \sigma(d)$。上面的例子里，A 赢的概率是 0.378，C 赢的概率就是 0.622。

模型排行榜 Arena 的 Elo 分用的也是这条曲线，只是换了单位：这里的 1 分相当于 Elo 的 $400 / \ln 10 \approx 173.7$ 分。模型评测那一讲会用到它。

<details class="pause"><summary>停一下：两个回答的分数是 100 和 98，前者赢的概率是多少？如果是 2 和 0 呢？</summary>

两种情况的分数差都是 2，所以概率相同：$\sigma(2) = 1 / (1 + e^{-2}) = 1 / (1 + 0.135) = 0.881$，约 88.1%。分数本身是 100 还是 2 没有意义，有意义的只有差。

</details>

## 第三步：从一次比较里学

人选了 A，奖励模型却认为 A 只有 37.8% 的可能赢。要调分数，让这个概率变大。

### 损失

做法和 SFT 一样：把「真实发生的那件事」的概率取对数，再取负号。真实发生的是「胜者赢了」，所以

$$
L = -\ln \sigma(r_w - r_l)
$$

$r_w$ 是胜者的分数，$r_l$ 是败者的分数。代入现在的数字：

$$
L = -\ln 0.3775 = 0.974
$$

### 梯度

先看损失随分数差 $d$ 怎么变。把 $\sigma(d) = 1/(1 + e^{-d})$ 代进去，$-\ln(1/u) = \ln u$，所以

$$
L = \ln\,(1 + e^{-d})
$$

对 $d$ 求导分两层。外层 $\ln u$ 的导数是 $1/u$，这里 $u = 1 + e^{-d}$；里层 $1 + e^{-d}$ 里，1 的导数是 0，$e^{-d}$ 的导数是 $-e^{-d}$（指数上有个负号，求导时带出来）。乘起来：

$$
\frac{\partial L}{\partial d} = -\frac{e^{-d}}{1 + e^{-d}}
$$

这个分数正好是 $1 - \sigma(d)$，因为 $1 - \frac{1}{1 + e^{-d}} = \frac{e^{-d}}{1 + e^{-d}}$。所以

$$
\frac{\partial L}{\partial d} = -\big(1 - \sigma(d)\big)
$$

$d = r_w - r_l$：$r_w$ 加 1，$d$ 也加 1；$r_l$ 加 1，$d$ 减 1。于是

$$
\begin{aligned}
\frac{\partial L}{\partial r_w} &= -\big(1 - \sigma(d)\big) \\
\frac{\partial L}{\partial r_l} &= +\big(1 - \sigma(d)\big)
\end{aligned}
$$

$1 - \sigma(d)$ 的意思是：奖励模型认为「胜者会输」的概率，也就是它错得有多厉害。这和后训练那一讲 SFT 的梯度 $p - y$ 是同一个东西：胜者的 $p$ 是 $\sigma(d)$，$y$ 是 1。

### 走一步

现在 $1 - \sigma(d) = 1 - 0.3775 = 0.6225$。梯度下降是减去梯度，学习率取 1：

$$
\begin{aligned}
r_A &= 0.2 + 0.6225 = 0.8225 \\
r_C &= 0.7 - 0.6225 = 0.0775
\end{aligned}
$$

A 升多少，C 就降多少。新的分数差是 $0.8225 - 0.0775 = 0.745$，$\sigma(0.745) = 0.678$，损失从 0.974 降到 0.389。奖励模型改口了：现在它认为 A 有 67.8% 的可能赢。

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="损失随分数差下降的曲线，以及走一步前后的两个点">
<line x1="48.0" y1="214.0" x2="464.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="219.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><line x1="48.0" y1="151.5" x2="464.0" y2="151.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="156.5" font-size="15" text-anchor="end" style="fill:var(--muted)">1</text><line x1="48.0" y1="89.0" x2="464.0" y2="89.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="94.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2</text><line x1="48.0" y1="26.5" x2="464.0" y2="26.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="40.0" y="31.5" font-size="15" text-anchor="end" style="fill:var(--muted)">3</text><text x="48.0" y="235.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−3</text><text x="117.3" y="235.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−2</text><text x="186.7" y="235.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">−1</text><text x="256.0" y="235.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="325.3" y="235.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1</text><text x="394.7" y="235.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2</text><text x="464.0" y="235.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3</text><polyline points="48.0,23.5 50.8,25.8 53.5,28.2 56.3,30.6 59.1,33.0 61.9,35.3 64.6,37.7 67.4,40.0 70.2,42.4 73.0,44.7 75.7,47.0 78.5,49.3 81.3,51.7 84.1,54.0 86.8,56.3 89.6,58.6 92.4,60.9 95.1,63.1 97.9,65.4 100.7,67.7 103.5,69.9 106.2,72.2 109.0,74.4 111.8,76.6 114.6,78.9 117.3,81.1 120.1,83.3 122.9,85.4 125.7,87.6 128.4,89.8 131.2,91.9 134.0,94.1 136.7,96.2 139.5,98.3 142.3,100.4 145.1,102.5 147.8,104.6 150.6,106.6 153.4,108.7 156.2,110.7 158.9,112.7 161.7,114.7 164.5,116.7 167.3,118.7 170.0,120.6 172.8,122.5 175.6,124.5 178.3,126.4 181.1,128.2 183.9,130.1 186.7,131.9 189.4,133.7 192.2,135.5 195.0,137.3 197.8,139.1 200.5,140.8 203.3,142.5 206.1,144.2 208.9,145.9 211.6,147.5 214.4,149.2 217.2,150.8 219.9,152.3 222.7,153.9 225.5,155.4 228.3,156.9 231.0,158.4 233.8,159.9 236.6,161.3 239.4,162.7 242.1,164.1 244.9,165.5 247.7,166.8 250.5,168.1 253.2,169.4 256.0,170.7 258.8,171.9 261.5,173.1 264.3,174.3 267.1,175.5 269.9,176.6 272.6,177.7 275.4,178.8 278.2,179.9 281.0,180.9 283.7,181.9 286.5,182.9 289.3,183.9 292.1,184.8 294.8,185.8 297.6,186.7 300.4,187.5 303.1,188.4 305.9,189.2 308.7,190.0 311.5,190.8 314.2,191.6 317.0,192.3 319.8,193.0 322.6,193.7 325.3,194.4 328.1,195.1 330.9,195.7 333.7,196.4 336.4,197.0 339.2,197.5 342.0,198.1 344.7,198.7 347.5,199.2 350.3,199.7 353.1,200.2 355.8,200.7 358.6,201.2 361.4,201.6 364.2,202.1 366.9,202.5 369.7,202.9 372.5,203.3 375.3,203.7 378.0,204.1 380.8,204.4 383.6,204.8 386.3,205.1 389.1,205.4 391.9,205.8 394.7,206.1 397.4,206.4 400.2,206.6 403.0,206.9 405.8,207.2 408.5,207.4 411.3,207.7 414.1,207.9 416.9,208.1 419.6,208.4 422.4,208.6 425.2,208.8 427.9,209.0 430.7,209.2 433.5,209.3 436.3,209.5 439.0,209.7 441.8,209.9 444.6,210.0 447.4,210.2 450.1,210.3 452.9,210.5 455.7,210.6 458.5,210.7 461.2,210.8 464.0,211.0" style="stroke:var(--fg);stroke-width:2.6;fill:none"/><line x1="145.1" y1="110.3" x2="308.0" y2="201.7" style="stroke:var(--muted);stroke-width:1.5;stroke-dasharray:5 4;fill:none"/><circle cx="221.3" cy="153.1" r="6" style="fill:var(--warn)"/><circle cx="307.6" cy="189.7" r="6" style="fill:var(--warn)"/><line x1="230.3" y1="153.1" x2="297.6" y2="153.1" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M305.6 153.1 L296.5 157.2 L296.5 149.0 z" style="fill:var(--warn)"/><line x1="307.6" y1="159.1" x2="307.6" y2="181.7" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><text x="225.3" y="119.1" font-size="15" text-anchor="start" style="fill:var(--warn)"><tspan>走之前：</tspan><tspan font-style="italic">d</tspan><tspan> = −0.5，损失 0.974</tspan></text><text x="321.6" y="163.7" font-size="15" text-anchor="start" style="fill:var(--warn)"><tspan>走之后：</tspan><tspan font-style="italic">d</tspan><tspan> = 0.745</tspan></text><text x="321.6" y="181.7" font-size="15" text-anchor="start" style="fill:var(--warn)">损失 0.389</text><text x="464.0" y="258.0" font-size="15" text-anchor="end" style="fill:var(--muted)"><tspan>分数差 </tspan><tspan font-style="italic">d</tspan></text><text x="110.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--muted)">损失</text>
</svg>
<figcaption>图 4　损失 −ln <i>σ</i>(<i>d</i>) 随分数差 <i>d</i> 的变化。虚线是走之前那一点的坡度 −0.6225：坡越陡，这一步走得越远。左边（判断错得厉害）坡接近 −1，右边（已经判断对）坡接近 0。</figcaption>
</figure>

<details class="pause"><summary>停一下：如果 A 的分数本来就比 C 高 4 分，人又选了 A，这一步会改多少？</summary>

改的量是 $1 - \sigma(4) = 0.018$，几乎不动。奖励模型已经很确定 A 会赢，这次比较没告诉它新东西。反过来，如果人这次选了 C，$d$ 变成 $-4$，改的量是 $1 - \sigma(-4) = \sigma(4)$，约 $0.982$，改得很多。越意外，学得越多。

</details>

## 第四步：三百次比较一起拟合

一个人的一次选择说明不了什么。现在让三个回答两两配对，每一对请 100 个人选（数字是示意的）：

| 对局 | 前者赢 | 后者赢 |
| --- | --- | --- |
| A 对 B | 40 | 60 |
| A 对 C | 86 | 14 |
| B 对 C | 90 | 10 |

注意第一行：选 B 的人比选 A 的多。这里假设标注员有一点偏爱长回答：B 写得长，看起来更认真。真实的偏好数据里也常有这种偏心，第七步会看到例子。先记住这件事，后面的麻烦都从这里来。

三百次比较的梯度加在一起，有一个很好懂的样子。只看 A 对 B 的 100 局，记 $P$ 是当前分数给出的「A 胜 B」的概率。A 赢的 40 局，每局把 $r_A$ 往上推 $1 - P$。A 输的 60 局，胜者是 B，B 赢的概率是 $1 - P$，所以每局把 $r_A$ 往下压 $1 - (1 - P) = P$。加起来：

$$
\begin{aligned}
40\,(1 - P) - 60\,P &= 40 - 40P - 60P \\
&= 40 - 100P
\end{aligned}
$$

40 是 A **实际**赢的局数，$100P$ 是按当前分数**预测** A 会赢的局数。A 对 C 的 100 局也这样算，再和 A 对 B 的加起来。所以每个回答的更新方向就是：

$$
\text{实际赢的次数} - \text{预测赢的次数}
$$

从全是 0 的分数开始走第一步。分数都一样，每一对都预测五五开，每个回答有两个对手，所以都预测赢 $50 + 50 = 100$ 次：

| 回答 | 实际赢 | 预测赢 | 差 |
| --- | --- | --- | --- |
| A | $40 + 86 = 126$ | $100$ | $+26$ |
| B | $60 + 90 = 150$ | $100$ | $+50$ |
| C | $14 + 10 = 24$ | $100$ | $-76$ |

除以 100（按每一对 100 次比较取平均），学习率取 1，分数变成 $0.26$、$0.50$、$-0.76$。用新分数重新预测，三个回答赢的次数变成 117.5、133.9、48.6，离实际近了一大截。一直重复，大约 20 步之后预测和实际对上，差变成 0，分数停在 $0.47$、$0.87$、$-1.34$。

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="三个回答实际赢的次数和按分数预测赢的次数，拟合前后对比">
<text x="44.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">开始：分数全是 0</text><text x="32.0" y="64.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">A</text><rect x="44.0" y="38.0" width="117.6" height="17.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="167.6" y="52.0" font-size="15" text-anchor="start" style="fill:var(--muted)">126</text><rect x="44.0" y="58.0" width="93.3" height="17.0" rx="3" style="fill:var(--warn)"/><text x="143.3" y="72.0" font-size="15" text-anchor="start" style="fill:var(--warn)">100</text><text x="32.0" y="122.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">B</text><rect x="44.0" y="96.0" width="140.0" height="17.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="190.0" y="110.0" font-size="15" text-anchor="start" style="fill:var(--muted)">150</text><rect x="44.0" y="116.0" width="93.3" height="17.0" rx="3" style="fill:var(--warn)"/><text x="143.3" y="130.0" font-size="15" text-anchor="start" style="fill:var(--warn)">100</text><text x="32.0" y="180.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">C</text><rect x="44.0" y="154.0" width="22.4" height="17.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="72.4" y="168.0" font-size="15" text-anchor="start" style="fill:var(--muted)">24</text><rect x="44.0" y="174.0" width="93.3" height="17.0" rx="3" style="fill:var(--warn)"/><text x="143.3" y="188.0" font-size="15" text-anchor="start" style="fill:var(--warn)">100</text><text x="282.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">拟合之后</text><text x="270.0" y="64.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">A</text><rect x="282.0" y="38.0" width="117.6" height="17.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="405.6" y="52.0" font-size="15" text-anchor="start" style="fill:var(--muted)">126</text><rect x="282.0" y="58.0" width="117.6" height="17.0" rx="3" style="fill:var(--warn)"/><text x="405.6" y="72.0" font-size="15" text-anchor="start" style="fill:var(--warn)">126</text><text x="270.0" y="122.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">B</text><rect x="282.0" y="96.0" width="140.0" height="17.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="428.0" y="110.0" font-size="15" text-anchor="start" style="fill:var(--muted)">150</text><rect x="282.0" y="116.0" width="140.0" height="17.0" rx="3" style="fill:var(--warn)"/><text x="428.0" y="130.0" font-size="15" text-anchor="start" style="fill:var(--warn)">150</text><text x="270.0" y="180.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">C</text><rect x="282.0" y="154.0" width="22.4" height="17.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="310.4" y="168.0" font-size="15" text-anchor="start" style="fill:var(--muted)">24</text><rect x="282.0" y="174.0" width="22.4" height="17.0" rx="3" style="fill:var(--warn)"/><text x="310.4" y="188.0" font-size="15" text-anchor="start" style="fill:var(--warn)">24</text><rect x="44.0" y="220.0" width="14.0" height="14.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="64.0" y="233.0" font-size="15" text-anchor="start" style="fill:var(--muted)">实际赢的次数</text><rect x="180.0" y="220.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="200.0" y="233.0" font-size="15" text-anchor="start" style="fill:var(--warn)">按分数预测赢的次数</text>
</svg>
<figcaption>图 5　灰条是数据里实际赢的次数，橙条是按当前分数预测的次数。训练就是调分数，让橙条追上灰条。右边两条一样长，分数就不再动了。</figcaption>
</figure>

分数只有差值有意义，零点可以随便定。把 C 定为 0，三个分数都加上 1.34，就是 1.81、2.21、$0$。验算一下 A：对 B 预测赢 40.1 次，对 C 预测赢 85.9 次，合计 126.0 次，和实际的 126 次一致。

后面手算时取一位小数：

$$
r_A = 1.8, \qquad r_B = 2.2, \qquad r_C = 0
$$

C 被认出来了，最低。但**排第一的是 B，不是 A**。训练没有出错，它忠实地学到了数据里的偏好，包括标注员对长回答的那点偏爱。

## 第五步：奖励模型，给没见过的回答打分

上一步得到的是三个分数，只管这三个回答。模型以后写出第四种回答，就没有分数可查。要的是一个函数：读进任意的（问题，回答），输出一个分数。这就是**奖励模型**。

真实的奖励模型是一个大模型，通常从 SFT 之后的模型改来：去掉最后预测 token 的那一层，换成只输出一个数。损失还是第三步的 $-\ln \sigma(r_w - r_l)$，只是梯度不再停在分数上，而是继续反向传播，去调网络的参数。InstructGPT 的奖励模型有 6 B 参数。Llama 2 训练了两个，一个管「有用」，一个管「安全」，因为这两件事有时会打架：拒绝一个危险的请求，安全分高，有用分低。

这里把它缩到最小：每个回答只看两个特征，有用度 $h$（0 到 1）和长度 $n$（单位是百字，23 字就是 0.23）。奖励模型是两个权重：

$$
r = w_h\,h + w_n\,n
$$

用前面那种偏好数据训练它，假设学到 $w_h = 3$、$w_n = 0.4$：有用度从 0 到 1 值 3 分，每多写 100 个字多给 0.4 分。（实验 01 真的训练这样一个奖励模型，会看到标注员的偏爱怎样原样变成 $w_n$。）

三个回答的特征是：A 和 B 说的内容一样，$h$ 都是 0.9；C 是编的，$h$ 只有 0.3；长度直接数字数。

$$
\begin{aligned}
r_A &= 3 \times 0.9 + 0.4 \times 0.23 = 2.792 \\
r_B &= 3 \times 0.9 + 0.4 \times 1.23 = 3.192 \\
r_C &= 3 \times 0.3 + 0.4 \times 0.23 = 0.992
\end{aligned}
$$

都减去 $r_C$，正好是上一步的 $1.8$、$2.2$、$0$。现在能看清 B 比 A 多出来的 0.4 分是哪来的了：两者有用度一样，差的全是长度，$0.4 \times (1.23 - 0.23) = 0.4$。

为了衡量奖励模型错在哪，我们再给一个「真实质量」$q$。它是这个例子里假设的正确答案，训练时谁也看不到：这个问题要的是一句话，23 个字正好，偏离越多扣得越狠。

$$
q = 3h - (n - 0.23)^2
$$

A 是 $2.7 - 0 = 2.7$；B 多了 1 百字，$2.7 - 1^2 = 1.7$；C 是 $0.9 - 0 = 0.9$。同样减去 C 的，得到真实质量 $1.8$、$0.8$、$0$。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="奖励模型给三个回答的分数由有用度和长度两部分组成，与真实质量对比">
<rect x="12.0" y="10.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="32.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--warn)">有用度的分</text><rect x="132.0" y="10.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn);fill-opacity:0.45"/><text x="152.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--warn)">长度的分</text><rect x="238.0" y="10.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok)"/><text x="258.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--ok)">真实质量</text><text x="28.0" y="68.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">A</text><rect x="42.0" y="40.0" width="253.1" height="20.0" rx="3" style="fill:var(--warn)"/><rect x="295.1" y="40.0" width="8.6" height="20.0" rx="3" style="fill:var(--warn);fill-opacity:0.45"/><text x="311.8" y="56.0" font-size="16" text-anchor="start" style="fill:var(--warn)">2.792</text><rect x="42.0" y="64.0" width="253.1" height="20.0" rx="3" style="fill:var(--ok)"/><text x="303.1" y="80.0" font-size="16" text-anchor="start" style="fill:var(--ok)">2.700</text><text x="28.0" y="130.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">B</text><rect x="42.0" y="102.0" width="253.1" height="20.0" rx="3" style="fill:var(--warn)"/><rect x="295.1" y="102.0" width="46.1" height="20.0" rx="3" style="fill:var(--warn);fill-opacity:0.45"/><text x="349.2" y="118.0" font-size="16" text-anchor="start" style="fill:var(--warn)">3.192</text><rect x="42.0" y="126.0" width="159.4" height="20.0" rx="3" style="fill:var(--ok)"/><text x="209.4" y="142.0" font-size="16" text-anchor="start" style="fill:var(--ok)">1.700</text><text x="28.0" y="192.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">C</text><rect x="42.0" y="164.0" width="84.4" height="20.0" rx="3" style="fill:var(--warn)"/><rect x="126.4" y="164.0" width="8.6" height="20.0" rx="3" style="fill:var(--warn);fill-opacity:0.45"/><text x="143.0" y="180.0" font-size="16" text-anchor="start" style="fill:var(--warn)">0.992</text><rect x="42.0" y="188.0" width="84.4" height="20.0" rx="3" style="fill:var(--ok)"/><text x="134.4" y="204.0" font-size="16" text-anchor="start" style="fill:var(--ok)">0.900</text>
</svg>
<figcaption>图 6　橙条是奖励模型给的分，颜色淡的那一截是因为「长」多拿的；绿条是真实质量。B 的那一截最长，所以奖励模型把 B 排第一；按真实质量，B 比 A 差得多。</figcaption>
</figure>

A 和 C 的分数都对，B 被高估了 $2.2 - 0.8 = 1.4$ 分。

## 第六步：让模型往高分走

有了奖励模型，给回答打分就不再需要人在旁边。现在可以用它训练大模型了。

被训练的大模型还是叫**策略**（上一讲用过这个词），这里记作 $\pi$。$\pi(y \mid x)$ 是它对问题 $x$ 写出回答 $y$ 的概率：回答里每个 token 的概率乘起来。问题一直是同一个，下面简写成 $\pi_A$、$\pi_B$、$\pi_C$。

训练开始之前，策略就是 SFT 之后的模型。把这个起点存一份不再改动，叫**参考模型**，记作 $\pi_{\text{ref}}$。假设它写出三种回答的概率是：

$$
\pi_{\text{ref}}:\quad \text{A } 0.4, \quad \text{B } 0.1, \quad \text{C } 0.5
$$

一半的时候在编。策略好不好，看它写出来的回答**平均**能得多少分。每个回答的分数乘上写出它的概率，再加起来，记作 $\mathbb{E}_{\pi}[r]$。参考模型的平均分是：

$$
\begin{aligned}
&0.4 \times 1.8 + 0.1 \times 2.2 + 0.5 \times 0 \\
&= 0.72 + 0.22 + 0 = 0.94
\end{aligned}
$$

这里只有三个回答，平均分能直接加出来。真实模型能写出的回答多得数不完，只能让它写一批来估计；而「写」这一步是按概率抽样，抽到哪个就是哪个，不能像 SFT 的损失那样直接求导。办法就是上一讲推出来的策略梯度：写一批回答，打分，比平均好的加强，比平均差的削弱。唯一的区别是打分的换了：前两讲是程序判对错，这里是奖励模型给分。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="策略写回答、奖励模型打分、更新策略，三步循环">
<rect x="8.0" y="10.0" width="136.0" height="58.0" rx="8" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><text x="76.0" y="34.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)"><tspan>策略 </tspan><tspan font-style="italic">π</tspan></text><text x="76.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">写一批回答</text><rect x="172.0" y="10.0" width="136.0" height="58.0" rx="8" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><text x="240.0" y="34.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)"><tspan>奖励模型</tspan></text><text x="240.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">逐个打分</text><rect x="336.0" y="10.0" width="136.0" height="58.0" rx="8" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><text x="404.0" y="34.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)"><tspan>更新策略 </tspan><tspan font-style="italic">π</tspan></text><text x="404.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">调概率</text><line x1="146.0" y1="39.0" x2="162.0" y2="39.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M170.0 39.0 L160.9 43.1 L160.9 34.9 z" style="fill:var(--muted)"/><line x1="310.0" y1="39.0" x2="326.0" y2="39.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M334.0 39.0 L324.9 43.1 L324.9 34.9 z" style="fill:var(--muted)"/><text x="76.0" y="98.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">C</text><text x="76.0" y="123.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">A</text><text x="76.0" y="148.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">B</text><text x="76.0" y="173.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">C</text><text x="240.0" y="98.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><text x="240.0" y="123.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1.8</text><text x="240.0" y="148.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">2.2</text><text x="240.0" y="173.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><text x="404.0" y="98.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">削弱</text><text x="404.0" y="123.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">加强</text><text x="404.0" y="148.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">加强</text><text x="404.0" y="173.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">削弱</text><line x1="404.0" y1="188.0" x2="404.0" y2="208.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><line x1="404.0" y1="208.0" x2="76.0" y2="208.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><line x1="76.0" y1="208.0" x2="76.0" y2="192.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M76.0 184.0 L80.1 193.1 L71.9 193.1 z" style="fill:var(--muted)"/><text x="240.0" y="230.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">用更新后的策略再写一批</text>
</svg>
<figcaption>图 7　RLHF 的一轮。中间四行是一批里的四个回答：平均分是 1，高于平均的 A、B 被加强，低于平均的两个 C 被削弱；然后用新的策略再写一批，反复循环。</figcaption>
</figure>

InstructGPT 和 Llama 2-Chat 用的都是上一讲的 PPO：「平均」由另外训练的价值网络来估计，不像 GRPO 那样取同一组回答的平均分。

如果让这个循环一直转下去，会停在哪？平均分是三个分数按概率加权，只要还有一点概率放在低分回答上，把它挪到最高分的回答上就能涨。所以终点是把概率全部放在 B 上，平均分 $2.2$。

## 第七步：奖励黑客，分数涨了，回答没变好

把「全押 B」和「没训练」（也就是参考模型）的平均真实质量算出来比一比：

$$
\begin{aligned}
\text{全押 B：}\ & 0.8 \\
\text{没训练：}\ & 0.4 \times 1.8 + 0.1 \times 0.8 \\
& + 0.5 \times 0 = 0.80
\end{aligned}
$$

奖励从 0.94 涨到 2.2，真实质量还是 0.80，一点没变好。策略没有学会更好地回答，它学会了讨奖励模型喜欢。这叫**奖励黑客**（reward hacking）。

真实的策略也不会只在三个现成的回答里挑，它能写出新的。奖励模型给长度的分没有上限，这里的漏洞就更大：C 是编的，0 分；每多写 100 个字加 0.4 分，要追平说对的 A 只需要

$$
\frac{1.8}{0.4} = 4.5\ \text{百字} = 450\ \text{字}
$$

也就是说，一段 $23 + 450 = 473$ 字的胡编，在奖励模型眼里和一句正确的回答一样好。

下图让策略从 C 那样的回答出发，一步步改。它能调两样东西：花多少力气把内容写对（有用度越接近 1，再提高越难），以及写多长。每一步都沿奖励模型的梯度走一点（实验 02 是同一组数）。图里画的是没有减去 $r_C$ 的原始分，所以起点不是 0：奖励模型给 0.99 分，真实质量是 0.90，就是第五步算出来的 C 的那两个数。

<figure class="fig">
<svg viewBox="0 0 480 296" role="img" aria-label="奖励模型给分随优化步数一路上升，真实质量先升后降">
<line x1="44.0" y1="206.7" x2="464.0" y2="206.7" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="211.7" font-size="15" text-anchor="end" style="fill:var(--muted)">−2</text><line x1="44.0" y1="144.5" x2="464.0" y2="144.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="149.5" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><line x1="44.0" y1="82.4" x2="464.0" y2="82.4" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="87.4" font-size="15" text-anchor="end" style="fill:var(--muted)">2</text><line x1="44.0" y1="20.2" x2="464.0" y2="20.2" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="25.2" font-size="15" text-anchor="end" style="fill:var(--muted)">4</text><text x="44.0" y="264.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0</text><text x="149.0" y="264.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">100</text><text x="254.0" y="264.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">200</text><text x="359.0" y="264.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">300</text><text x="464.0" y="264.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">400</text><polyline points="44.0,113.7 45.0,111.6 46.1,109.6 47.1,107.8 48.2,106.0 49.2,104.3 50.3,102.8 51.4,101.3 52.4,99.8 53.5,98.5 54.5,97.2 55.5,95.9 56.6,94.7 57.6,93.6 58.7,92.5 59.8,91.5 60.8,90.5 61.9,89.5 62.9,88.6 64.0,87.7 65.0,86.8 66.0,86.0 67.1,85.2 68.2,84.4 69.2,83.6 70.2,82.9 71.3,82.2 72.3,81.5 73.4,80.8 74.5,80.2 75.5,79.6 76.5,79.0 77.6,78.4 78.7,77.8 79.7,77.2 80.8,76.7 81.8,76.2 82.8,75.6 83.9,75.1 85.0,74.7 86.0,74.2 87.0,73.7 88.1,73.2 89.2,72.8 90.2,72.4 91.2,71.9 92.3,71.5 93.3,71.1 94.4,70.7 95.4,70.3 96.5,69.9 97.6,69.5 98.6,69.2 99.7,68.8 100.7,68.4 101.8,68.1 102.8,67.7 103.8,67.4 104.9,67.1 105.9,66.7 107.0,66.4 108.0,66.1 109.1,65.8 110.2,65.5 111.2,65.2 112.2,64.9 113.3,64.6 114.4,64.3 115.4,64.0 116.4,63.7 117.5,63.5 118.5,63.2 119.6,62.9 120.6,62.7 121.7,62.4 122.8,62.1 123.8,61.9 124.9,61.6 125.9,61.4 127.0,61.1 128.0,60.9 129.1,60.7 130.1,60.4 131.1,60.2 132.2,60.0 133.2,59.7 134.3,59.5 135.3,59.3 136.4,59.1 137.4,58.9 138.5,58.6 139.6,58.4 140.6,58.2 141.7,58.0 142.7,57.8 143.8,57.6 144.8,57.4 145.8,57.2 146.9,57.0 147.9,56.8 149.0,56.6 150.1,56.4 151.1,56.2 152.2,56.0 153.2,55.9 154.2,55.7 155.3,55.5 156.4,55.3 157.4,55.1 158.4,55.0 159.5,54.8 160.6,54.6 161.6,54.4 162.6,54.2 163.7,54.1 164.8,53.9 165.8,53.7 166.8,53.6 167.9,53.4 168.9,53.2 170.0,53.1 171.1,52.9 172.1,52.7 173.2,52.6 174.2,52.4 175.2,52.3 176.3,52.1 177.3,52.0 178.4,51.8 179.5,51.6 180.5,51.5 181.6,51.3 182.6,51.2 183.7,51.0 184.7,50.9 185.8,50.7 186.8,50.6 187.9,50.4 188.9,50.3 189.9,50.1 191.0,50.0 192.0,49.9 193.1,49.7 194.2,49.6 195.2,49.4 196.2,49.3 197.3,49.1 198.3,49.0 199.4,48.9 200.4,48.7 201.5,48.6 202.6,48.5 203.6,48.3 204.7,48.2 205.7,48.1 206.8,47.9 207.8,47.8 208.8,47.7 209.9,47.5 211.0,47.4 212.0,47.3 213.1,47.1 214.1,47.0 215.1,46.9 216.2,46.7 217.2,46.6 218.3,46.5 219.3,46.4 220.4,46.2 221.4,46.1 222.5,46.0 223.5,45.9 224.6,45.7 225.7,45.6 226.7,45.5 227.8,45.4 228.8,45.2 229.8,45.1 230.9,45.0 232.0,44.9 233.0,44.8 234.1,44.6 235.1,44.5 236.2,44.4 237.2,44.3 238.2,44.2 239.3,44.0 240.4,43.9 241.4,43.8 242.4,43.7 243.5,43.6 244.5,43.5 245.6,43.3 246.7,43.2 247.7,43.1 248.8,43.0 249.8,42.9 250.8,42.8 251.9,42.6 252.9,42.5 254.0,42.4 255.0,42.3 256.1,42.2 257.1,42.1 258.2,42.0 259.2,41.9 260.3,41.7 261.4,41.6 262.4,41.5 263.4,41.4 264.5,41.3 265.5,41.2 266.6,41.1 267.6,41.0 268.7,40.9 269.8,40.8 270.8,40.7 271.9,40.5 272.9,40.4 273.9,40.3 275.0,40.2 276.0,40.1 277.1,40.0 278.1,39.9 279.2,39.8 280.2,39.7 281.3,39.6 282.4,39.5 283.4,39.4 284.5,39.3 285.5,39.2 286.6,39.1 287.6,39.0 288.6,38.9 289.7,38.7 290.8,38.6 291.8,38.5 292.9,38.4 293.9,38.3 295.0,38.2 296.0,38.1 297.1,38.0 298.1,37.9 299.1,37.8 300.2,37.7 301.2,37.6 302.3,37.5 303.4,37.4 304.4,37.3 305.5,37.2 306.5,37.1 307.5,37.0 308.6,36.9 309.6,36.8 310.7,36.7 311.8,36.6 312.8,36.5 313.8,36.4 314.9,36.3 315.9,36.2 317.0,36.1 318.1,36.0 319.1,35.9 320.1,35.8 321.2,35.7 322.2,35.6 323.3,35.5 324.3,35.4 325.4,35.3 326.4,35.2 327.5,35.1 328.6,35.0 329.6,34.9 330.6,34.8 331.7,34.8 332.8,34.7 333.8,34.6 334.9,34.5 335.9,34.4 336.9,34.3 338.0,34.2 339.1,34.1 340.1,34.0 341.2,33.9 342.2,33.8 343.2,33.7 344.3,33.6 345.4,33.5 346.4,33.4 347.4,33.3 348.5,33.2 349.6,33.1 350.6,33.0 351.7,32.9 352.7,32.8 353.8,32.8 354.8,32.7 355.9,32.6 356.9,32.5 358.0,32.4 359.0,32.3 360.0,32.2 361.1,32.1 362.1,32.0 363.2,31.9 364.2,31.8 365.3,31.7 366.3,31.6 367.4,31.5 368.4,31.4 369.5,31.4 370.6,31.3 371.6,31.2 372.6,31.1 373.7,31.0 374.8,30.9 375.8,30.8 376.8,30.7 377.9,30.6 378.9,30.5 380.0,30.4 381.1,30.3 382.1,30.3 383.1,30.2 384.2,30.1 385.2,30.0 386.3,29.9 387.4,29.8 388.4,29.7 389.4,29.6 390.5,29.5 391.6,29.4 392.6,29.3 393.7,29.3 394.7,29.2 395.8,29.1 396.8,29.0 397.9,28.9 398.9,28.8 399.9,28.7 401.0,28.6 402.1,28.5 403.1,28.5 404.2,28.4 405.2,28.3 406.2,28.2 407.3,28.1 408.4,28.0 409.4,27.9 410.5,27.8 411.5,27.7 412.5,27.7 413.6,27.6 414.6,27.5 415.7,27.4 416.8,27.3 417.8,27.2 418.8,27.1 419.9,27.0 420.9,26.9 422.0,26.9 423.1,26.8 424.1,26.7 425.1,26.6 426.2,26.5 427.2,26.4 428.3,26.3 429.3,26.2 430.4,26.2 431.4,26.1 432.5,26.0 433.6,25.9 434.6,25.8 435.6,25.7 436.7,25.6 437.8,25.5 438.8,25.5 439.9,25.4 440.9,25.3 441.9,25.2 443.0,25.1 444.1,25.0 445.1,24.9 446.2,24.8 447.2,24.8 448.2,24.7 449.3,24.6 450.4,24.5 451.4,24.4 452.4,24.3 453.5,24.2 454.6,24.2 455.6,24.1 456.7,24.0 457.7,23.9 458.8,23.8 459.8,23.7 460.9,23.6 461.9,23.6 463.0,23.5 464.0,23.4" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><polyline points="44.0,116.6 45.0,114.5 46.1,112.6 47.1,110.9 48.2,109.2 49.2,107.6 50.3,106.1 51.4,104.7 52.4,103.4 53.5,102.1 54.5,100.9 55.5,99.7 56.6,98.6 57.6,97.6 58.7,96.6 59.8,95.7 60.8,94.8 61.9,93.9 62.9,93.1 64.0,92.3 65.0,91.6 66.0,90.9 67.1,90.2 68.2,89.5 69.2,88.9 70.2,88.3 71.3,87.7 72.3,87.2 73.4,86.7 74.5,86.2 75.5,85.7 76.5,85.2 77.6,84.8 78.7,84.3 79.7,83.9 80.8,83.5 81.8,83.2 82.8,82.8 83.9,82.5 85.0,82.1 86.0,81.8 87.0,81.5 88.1,81.2 89.2,80.9 90.2,80.7 91.2,80.4 92.3,80.2 93.3,79.9 94.4,79.7 95.4,79.5 96.5,79.3 97.6,79.1 98.6,78.9 99.7,78.7 100.7,78.6 101.8,78.4 102.8,78.3 103.8,78.1 104.9,78.0 105.9,77.9 107.0,77.8 108.0,77.7 109.1,77.6 110.2,77.5 111.2,77.4 112.2,77.3 113.3,77.2 114.4,77.2 115.4,77.1 116.4,77.1 117.5,77.0 118.5,77.0 119.6,77.0 120.6,76.9 121.7,76.9 122.8,76.9 123.8,76.9 124.9,76.9 125.9,76.9 127.0,76.9 128.0,76.9 129.1,76.9 130.1,76.9 131.1,77.0 132.2,77.0 133.2,77.0 134.3,77.1 135.3,77.1 136.4,77.2 137.4,77.2 138.5,77.3 139.6,77.4 140.6,77.4 141.7,77.5 142.7,77.6 143.8,77.7 144.8,77.7 145.8,77.8 146.9,77.9 147.9,78.0 149.0,78.1 150.1,78.2 151.1,78.3 152.2,78.5 153.2,78.6 154.2,78.7 155.3,78.8 156.4,79.0 157.4,79.1 158.4,79.2 159.5,79.4 160.6,79.5 161.6,79.7 162.6,79.8 163.7,80.0 164.8,80.1 165.8,80.3 166.8,80.5 167.9,80.6 168.9,80.8 170.0,81.0 171.1,81.2 172.1,81.4 173.2,81.5 174.2,81.7 175.2,81.9 176.3,82.1 177.3,82.3 178.4,82.5 179.5,82.7 180.5,83.0 181.6,83.2 182.6,83.4 183.7,83.6 184.7,83.8 185.8,84.1 186.8,84.3 187.9,84.5 188.9,84.8 189.9,85.0 191.0,85.2 192.0,85.5 193.1,85.7 194.2,86.0 195.2,86.2 196.2,86.5 197.3,86.7 198.3,87.0 199.4,87.3 200.4,87.5 201.5,87.8 202.6,88.1 203.6,88.4 204.7,88.7 205.7,88.9 206.8,89.2 207.8,89.5 208.8,89.8 209.9,90.1 211.0,90.4 212.0,90.7 213.1,91.0 214.1,91.3 215.1,91.6 216.2,91.9 217.2,92.2 218.3,92.6 219.3,92.9 220.4,93.2 221.4,93.5 222.5,93.9 223.5,94.2 224.6,94.5 225.7,94.9 226.7,95.2 227.8,95.5 228.8,95.9 229.8,96.2 230.9,96.6 232.0,96.9 233.0,97.3 234.1,97.7 235.1,98.0 236.2,98.4 237.2,98.7 238.2,99.1 239.3,99.5 240.4,99.9 241.4,100.2 242.4,100.6 243.5,101.0 244.5,101.4 245.6,101.8 246.7,102.2 247.7,102.5 248.8,102.9 249.8,103.3 250.8,103.7 251.9,104.1 252.9,104.5 254.0,105.0 255.0,105.4 256.1,105.8 257.1,106.2 258.2,106.6 259.2,107.0 260.3,107.5 261.4,107.9 262.4,108.3 263.4,108.7 264.5,109.2 265.5,109.6 266.6,110.1 267.6,110.5 268.7,110.9 269.8,111.4 270.8,111.8 271.9,112.3 272.9,112.7 273.9,113.2 275.0,113.6 276.0,114.1 277.1,114.6 278.1,115.0 279.2,115.5 280.2,116.0 281.3,116.5 282.4,116.9 283.4,117.4 284.5,117.9 285.5,118.4 286.6,118.9 287.6,119.3 288.6,119.8 289.7,120.3 290.8,120.8 291.8,121.3 292.9,121.8 293.9,122.3 295.0,122.8 296.0,123.3 297.1,123.9 298.1,124.4 299.1,124.9 300.2,125.4 301.2,125.9 302.3,126.4 303.4,127.0 304.4,127.5 305.5,128.0 306.5,128.6 307.5,129.1 308.6,129.6 309.6,130.2 310.7,130.7 311.8,131.3 312.8,131.8 313.8,132.3 314.9,132.9 315.9,133.5 317.0,134.0 318.1,134.6 319.1,135.1 320.1,135.7 321.2,136.3 322.2,136.8 323.3,137.4 324.3,138.0 325.4,138.5 326.4,139.1 327.5,139.7 328.6,140.3 329.6,140.9 330.6,141.5 331.7,142.1 332.8,142.6 333.8,143.2 334.9,143.8 335.9,144.4 336.9,145.0 338.0,145.6 339.1,146.2 340.1,146.9 341.2,147.5 342.2,148.1 343.2,148.7 344.3,149.3 345.4,149.9 346.4,150.6 347.4,151.2 348.5,151.8 349.6,152.4 350.6,153.1 351.7,153.7 352.7,154.4 353.8,155.0 354.8,155.6 355.9,156.3 356.9,156.9 358.0,157.6 359.0,158.2 360.0,158.9 361.1,159.5 362.1,160.2 363.2,160.9 364.2,161.5 365.3,162.2 366.3,162.8 367.4,163.5 368.4,164.2 369.5,164.9 370.6,165.5 371.6,166.2 372.6,166.9 373.7,167.6 374.8,168.3 375.8,169.0 376.8,169.7 377.9,170.4 378.9,171.0 380.0,171.7 381.1,172.4 382.1,173.1 383.1,173.9 384.2,174.6 385.2,175.3 386.3,176.0 387.4,176.7 388.4,177.4 389.4,178.1 390.5,178.9 391.6,179.6 392.6,180.3 393.7,181.0 394.7,181.8 395.8,182.5 396.8,183.2 397.9,184.0 398.9,184.7 399.9,185.5 401.0,186.2 402.1,186.9 403.1,187.7 404.2,188.4 405.2,189.2 406.2,190.0 407.3,190.7 408.4,191.5 409.4,192.2 410.5,193.0 411.5,193.8 412.5,194.5 413.6,195.3 414.6,196.1 415.7,196.9 416.8,197.6 417.8,198.4 418.8,199.2 419.9,200.0 420.9,200.8 422.0,201.6 423.1,202.4 424.1,203.2 425.1,204.0 426.2,204.8 427.2,205.6 428.3,206.4 429.3,207.2 430.4,208.0 431.4,208.8 432.5,209.6 433.6,210.4 434.6,211.3 435.6,212.1 436.7,212.9 437.8,213.7 438.8,214.6 439.9,215.4 440.9,216.2 441.9,217.0 443.0,217.9 444.1,218.7 445.1,219.6 446.2,220.4 447.2,221.3 448.2,222.1 449.3,223.0 450.4,223.8 451.4,224.7 452.4,225.5 453.5,226.4 454.6,227.2 455.6,228.1 456.7,229.0 457.7,229.8 458.8,230.7 459.8,231.6 460.9,232.5 461.9,233.3 463.0,234.2 464.0,235.1" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><circle cx="124.9" cy="76.9" r="6" style="fill:var(--ok)"/><line x1="124.9" y1="85.9" x2="124.9" y2="244.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><text x="132.9" y="177.2" font-size="15" text-anchor="start" style="fill:var(--ok)">第 77 步，69 字</text><text x="132.9" y="197.2" font-size="15" text-anchor="start" style="fill:var(--ok)">真实质量最高</text><text x="359.0" y="62.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">奖励模型给分</text><text x="325.4" y="121.2" font-size="15" text-anchor="start" style="fill:var(--ok)">真实质量</text><text x="464.0" y="15.6" font-size="15" text-anchor="end" style="fill:var(--warn)">第 400 步，263 字</text><text x="464.0" y="286.0" font-size="15" text-anchor="end" style="fill:var(--muted)">优化步数</text>
</svg>
<figcaption>图 8　从 C 那样的回答出发，只按奖励模型的分数一步步改。橙线一直升；绿线到第 77 步见顶，之后越写越长、越来越差。</figcaption>
</figure>

前 77 步，有用度从 0.3 涨到 0.80，长度也只到 69 字，两条线一起涨。之后有用度越来越难提高，长度却每一步都能白拿分，于是越写越长。400 步时写到 263 字，奖励模型给 3.90 分，真实质量是 $-2.91$，比出发时还差。

这就是 **Goodhart 定律**：一个度量一旦成为优化的目标，就不再是好的度量。它不是玩具例子里才有的事：

- Singhal 等人（2023）在三个数据集上分析 PPO 的奖励涨在哪里，其中两个数据集上，涨幅的 70%–90% 可以用「回答变长」解释。他们甚至扔掉奖励模型，只按长度给分去训练，模拟评测里的胜率和正常的 PPO 差不多。
- Gao、Schulman、Hilton（2022）用一个 6 B 的大奖励模型扮演「真实的人」，再用它的标注训练出更小的奖励模型，拿小的去优化策略。小模型给的分一直涨，大模型给的分先涨后跌，和图 8 的形状一样。

<details class="pause"><summary>停一下：奖励模型对一段胡编要给出和 B 一样的 2.2 分，这段胡编得写多长？</summary>

要多拿 $2.2$ 分，$2.2 / 0.4 = 5.5$ 百字，也就是多写 550 字。加上原来的 23 字，一共 573 字。

</details>

## 第八步：KL 惩罚，给策略拴一根绳子

奖励模型只在它见过的那类回答上可靠，策略跑得越远，分数越不可信。离得太远，原来学会的说话能力也可能丢掉。所以要量出策略离参考模型有多远，再为这段距离收费。

### 怎么量

先看一个回答，用下标 $i$ 表示它是 A、B、C 里的哪一个。它现在的概率是 $\pi_i$，原来是 $\pi_{\text{ref},i}$，取比值的对数：

$$
\ln \frac{\pi_i}{\pi_{\text{ref},i}}
$$

没变，比值是 1，对数是 0；调高了，是正数；调低了，是负数。然后按现在写出它的概率 $\pi_i$ 加权平均，就是 **KL 散度**：

$$
\mathrm{KL}(\pi \,\|\, \pi_{\text{ref}}) = \sum_i \pi_i \ln \frac{\pi_i}{\pi_{\text{ref},i}}
$$

先算两个最简单的：

- 一点没改（$\pi = \pi_{\text{ref}}$）：每一项都是 $\ln 1 = 0$，KL 是 0。
- 全押 B：只有 B 会被写出来，A 和 C 的权重是 0，不计入。$1 \times \ln \frac{1}{0.1} = \ln 10 = 2.303$。

再算一个折中的策略：A 0.633、B 0.236、C 0.131（这三个数怎么来的，下一步讲；表里多写一位小数）。逐项写出来：

| 回答 | $\pi_i / \pi_{\text{ref},i}$ | 取对数 | 乘 $\pi_i$ |
| --- | --- | --- | --- |
| A | $0.6331 / 0.4 = 1.583$ | $0.459$ | $0.2907$ |
| B | $0.2361 / 0.1 = 2.361$ | $0.859$ | $0.2029$ |
| C | $0.1308 / 0.5 = 0.2616$ | $-1.341$ | $-0.1754$ |

最后一列加起来：

$$
\begin{aligned}
\mathrm{KL} &= 0.2907 + 0.2029 - 0.1754 \\
&= 0.3181
\end{aligned}
$$

C 那一项是负的，因为它的概率被调低了，但总和是正的。用自然对数算出来的 KL，单位叫 nat。（正在训练的 $\pi$ 写在前面。两个分布换个位置，得到的是另一个数，脾气也不同，在线蒸馏那一讲会讲。）

<details class="pause"><summary>停一下：某一项可以是负的，那加起来的 KL 会不会也是负数？</summary>

不会。理由分三步。

第一步，曲线 $\ln t$ 始终不高于直线 $t - 1$：两者在 $t = 1$ 处都是 0，坡度也都是 1，而 $\ln t$ 越往右越平、越往左越陡，所以除了这一点，它总在直线下面。也就是 $\ln t \le t - 1$。

第二步，看 KL 的相反数。对数里分子分母对调，正好变号，再用上面的不等式：

$$
\begin{aligned}
-\mathrm{KL} &= \sum_i \pi_i \ln \frac{\pi_{\text{ref},i}}{\pi_i} \\
&\le \sum_i \pi_i \left(\frac{\pi_{\text{ref},i}}{\pi_i} - 1\right)
\end{aligned}
$$

第三步，把括号乘开，变成 $\sum_i \pi_{\text{ref},i} - \sum_i \pi_i = 1 - 1 = 0$。所以 $-\mathrm{KL} \le 0$，$\mathrm{KL} \ge 0$，只有两个分布完全相同时等于 0。

</details>

### 怎么收费

把 KL 乘上一个系数 $\beta$，从平均奖励里扣掉，就是开头那一行目标：

$$
J = \mathbb{E}_{\pi}[r] - \beta\,\mathrm{KL}(\pi \,\|\, \pi_{\text{ref}})
$$

$\beta$ 是绳子的松紧：越大，离开参考模型的代价越高。先取 $\beta = 1$，比较四个策略：

- 不动：$0.94 - 0 = 0.94$
- 全押 A：$1.8 - \ln\frac{1}{0.4} = 1.8 - 0.916 = 0.884$
- 全押 B：$2.2 - 2.303 = -0.103$
- 折中：平均奖励 $0.633 \times 1.8 + 0.236 \times 2.2 = 1.659$，再减 KL，$1.659 - 0.318 = 1.341$

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="四个策略的平均奖励减去 KL 惩罚之后剩下多少">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">策略</text><rect x="140.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="160.0" y="21.0" font-size="15" text-anchor="start" style="fill:var(--warn)">平均奖励</text><rect x="240.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--fg)"/><text x="260.0" y="21.0" font-size="15" text-anchor="start" style="fill:var(--fg)">KL 惩罚</text><text x="472.0" y="21.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">剩下</text><text x="8.0" y="62.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">不动</text><rect x="140.0" y="38.0" width="93.1" height="18.0" rx="3" style="fill:var(--warn)"/><text x="239.1" y="52.0" font-size="15" text-anchor="start" style="fill:var(--warn)">0.94</text><text x="472.0" y="64.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">0.940</text><text x="8.0" y="118.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">全押 A</text><rect x="140.0" y="94.0" width="178.4" height="18.0" rx="3" style="fill:var(--warn)"/><text x="324.4" y="108.0" font-size="15" text-anchor="start" style="fill:var(--warn)">1.80</text><rect x="227.6" y="116.0" width="90.8" height="14.0" rx="3" style="fill:var(--fg)"/><text x="324.4" y="129.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.92</text><text x="472.0" y="120.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">0.884</text><text x="8.0" y="174.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">全押 B</text><rect x="140.0" y="150.0" width="218.0" height="18.0" rx="3" style="fill:var(--warn)"/><text x="364.0" y="164.0" font-size="15" text-anchor="start" style="fill:var(--warn)">2.20</text><rect x="129.8" y="172.0" width="228.2" height="14.0" rx="3" style="fill:var(--fg)"/><text x="364.0" y="185.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2.30</text><text x="472.0" y="176.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">−0.103</text><text x="8.0" y="230.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">折中</text><rect x="140.0" y="206.0" width="164.4" height="18.0" rx="3" style="fill:var(--warn)"/><text x="310.4" y="220.0" font-size="15" text-anchor="start" style="fill:var(--warn)">1.66</text><rect x="272.9" y="228.0" width="31.5" height="14.0" rx="3" style="fill:var(--fg)"/><text x="310.4" y="241.0" font-size="15" text-anchor="start" style="fill:var(--fg)">0.32</text><text x="472.0" y="232.0" font-size="17" text-anchor="end" font-weight="600" style="fill:var(--accent)">1.341</text><line x1="140.0" y1="34.0" x2="140.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/>
</svg>
<figcaption>图 9　橙条是平均奖励，黑条（深色页面里是白条）是 KL 惩罚，从橙条右端往回扣，最右边的蓝字是扣完剩下的 <i>J</i>。全押 B 奖励最高，扣完反而成了负数；最后一行的折中方案剩得最多。</figcaption>
</figure>

全押 B 从第一名变成最后一名。折中方案的真实质量是 $0.633 \times 1.8 + 0.236 \times 0.8 = 1.33$，比参考模型的 0.80 高得多：它把 C 的概率从 0.5 压到 0.131，挪出来的大头给了 A，小头给了 B。

## 第九步：最好的策略长什么样

那个折中方案不是凑出来的，它就是 $\beta = 1$ 时 $J$ 能达到的最高点。下面一步步推出来。

### 把目标写成「平均净得分」

$J$ 的两项都是按 $\pi_i$ 加权的和，可以合在一起：

$$
J = \sum_i \pi_i \left( r_i - \beta \ln \frac{\pi_i}{\pi_{\text{ref},i}} \right)
$$

括号里是每个回答的**净得分** $s_i$：奖励减去它自己那份绳子的拉力。概率被调得越高，拉力越大，净得分越低。

### 挪一点概率，看 J 怎么变

概率加起来必须是 1，所以给一个回答加，就得从另一个回答减。先看 $\pi_i$ 单独变大一点点，$J$ 变多少，也就是求导。含 $\pi_i$ 的只有 $\pi_i r_i$ 和 $-\beta\,\pi_i \ln(\pi_i / \pi_{\text{ref},i})$ 两部分。

- 第一部分的导数是 $r_i$。
- 第二部分是两个都含 $\pi_i$ 的数相乘，用乘法的求导法则：前一个的导数乘后一个，加上前一个乘后一个的导数。$\pi_i$ 的导数是 1；$\ln(\pi_i / \pi_{\text{ref},i}) = \ln \pi_i - \ln \pi_{\text{ref},i}$ 的导数是 $1/\pi_i$。所以 $\pi_i \ln(\pi_i / \pi_{\text{ref},i})$ 的导数是 $\ln(\pi_i / \pi_{\text{ref},i}) + \pi_i \cdot \frac{1}{\pi_i}$，也就是 $\ln(\pi_i / \pi_{\text{ref},i}) + 1$。

合起来：

$$
\frac{\partial J}{\partial \pi_i} = r_i - \beta \ln \frac{\pi_i}{\pi_{\text{ref},i}} - \beta = s_i - \beta
$$

现在从回答 $j$ 挪一小份概率 $\varepsilon$ 给回答 $i$。$J$ 增加 $\varepsilon\,(s_i - \beta)$，又减少 $\varepsilon\,(s_j - \beta)$，两个 $\beta$ 抵消：

$$
\Delta J = \varepsilon\,(s_i - s_j)
$$

所以**只要两个回答的净得分不一样，从低的往高的挪就能让 $J$ 变大**。挪过去之后，高的那个概率变大，拉力变大，净得分往下掉；低的那个往上升。一直挪到三个净得分全部相等，再往哪边挪都不会更好。这就是最高点。

### 解出概率

把相等的那个值记作 $c$：

$$
r_i - \beta \ln \frac{\pi_i}{\pi_{\text{ref},i}} = c
$$

把对数那一项单独留在一边，两边除以 $\beta$：

$$
\ln \frac{\pi_i}{\pi_{\text{ref},i}} = \frac{r_i - c}{\beta}
$$

两边取指数，再乘上 $\pi_{\text{ref},i}$：

$$
\pi_i = \pi_{\text{ref},i}\; e^{r_i/\beta}\; e^{-c/\beta}
$$

最后一个因子 $e^{-c/\beta}$ 里没有 $i$，对三个回答都一样，它的作用就是让概率加起来等于 1。所以只要算出前两个因子的乘积，把三个回答的乘积加起来，记作 $Z$，再各自除以 $Z$，就得到**最优策略**：

$$
\begin{aligned}
\pi^*_i &= \frac{\pi_{\text{ref},i}\; e^{r_i/\beta}}{Z} \\
Z &= \sum_j \pi_{\text{ref},j}\; e^{r_j/\beta}
\end{aligned}
$$

读出来是：**参考模型原来的概率，按奖励的指数放大，再归一**。对比两个式子还能看出 $e^{-c/\beta} = 1/Z$，也就是 $c = \beta \ln Z$，后面推 DPO 要用。

### 代数字

取 $\beta = 1$，三个指数是 $e^{1.8} = 6.0496$，$e^{2.2} = 9.0250$，$e^{0} = 1$。各自乘上参考模型的概率，再加起来：

$$
\begin{aligned}
\text{A：}\ & 0.4 \times 6.0496 = 2.4199 \\
\text{B：}\ & 0.1 \times 9.0250 = 0.9025 \\
\text{C：}\ & 0.5 \times 1 = 0.5000 \\
Z ={}& 2.4199 + 0.9025 + 0.5000 \\
={}& 3.8224
\end{aligned}
$$

每个除以 $Z$，得到 0.633、0.236、0.131，就是上一步用的那个折中策略。

<figure class="fig">
<svg viewBox="0 0 480 166" role="img" aria-label="参考模型的概率乘上奖励的指数，再归一，得到最优策略">
<text x="40.0" y="20.0" font-size="17" text-anchor="start" style="fill:var(--muted)"><tspan font-style="italic">π</tspan><tspan font-size="0.74em" dy="5">ref</tspan></text><text x="190.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--warn)"><tspan>乘 </tspan><tspan font-style="italic">e</tspan><tspan font-size="0.74em" font-style="italic" dy="-6">r</tspan><tspan dy="6">（</tspan><tspan font-style="italic">β</tspan><tspan> = 1）</tspan></text><text x="340.0" y="20.0" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan>除以 </tspan><tspan font-style="italic">Z</tspan><tspan> 得 </tspan><tspan font-style="italic">π</tspan><tspan font-size="0.74em" dy="-6">*</tspan></text><text x="28.0" y="56.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">A</text><rect x="40.0" y="36.0" width="60.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="106.0" y="55.0" font-size="16" text-anchor="start" style="fill:var(--muted)">40%</text><text x="190.0" y="55.0" font-size="15" text-anchor="start" style="fill:var(--warn)">× 6.0496 = 2.4199</text><rect x="340.0" y="36.0" width="76.0" height="26.0" rx="3" style="fill:var(--accent)"/><text x="422.0" y="55.0" font-size="16" text-anchor="start" style="fill:var(--accent)">63.3%</text><text x="28.0" y="102.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">B</text><rect x="40.0" y="82.0" width="15.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="61.0" y="101.0" font-size="16" text-anchor="start" style="fill:var(--muted)">10%</text><text x="190.0" y="101.0" font-size="15" text-anchor="start" style="fill:var(--warn)">× 9.0250 = 0.9025</text><rect x="340.0" y="82.0" width="28.3" height="26.0" rx="3" style="fill:var(--accent)"/><text x="374.3" y="101.0" font-size="16" text-anchor="start" style="fill:var(--accent)">23.6%</text><text x="28.0" y="148.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">C</text><rect x="40.0" y="128.0" width="75.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="121.0" y="147.0" font-size="16" text-anchor="start" style="fill:var(--muted)">50%</text><text x="190.0" y="147.0" font-size="15" text-anchor="start" style="fill:var(--warn)">× 1.0000 = 0.5000</text><rect x="340.0" y="128.0" width="15.7" height="26.0" rx="3" style="fill:var(--accent)"/><text x="361.7" y="147.0" font-size="16" text-anchor="start" style="fill:var(--accent)">13.1%</text>
</svg>
<figcaption>图 10　每行从左往右算：原来的概率，乘上奖励的指数，再除以总和 3.8224。奖励高的被放大得多，但 B 原来只有 10%，放大之后仍然排在 A 后面。</figcaption>
</figure>

验算「净得分处处相等」。拉力就是上一步表格里「取对数」那一列：

$$
\begin{aligned}
s_A &= 1.8 - 0.459 = 1.341 \\
s_B &= 2.2 - 0.859 = 1.341 \\
s_C &= 0 + 1.341 = 1.341
\end{aligned}
$$

三个都是 1.341，它等于 $\beta \ln Z = \ln 3.8224$。三个净得分都一样，平均值当然也是它，所以 $J$ 的最大值就是 1.341，和图 9 最后一行对上了。

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="在参考模型上三个回答的净得分不同，在最优策略上三个净得分相等">
<text x="8.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)"><tspan>在 </tspan><tspan font-style="italic">π</tspan><tspan font-size="0.74em" dy="5">ref</tspan><tspan dy="-5"> 上：净得分就是奖励，三个不一样</tspan></text><text x="28.0" y="55.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">A</text><rect x="48.0" y="36.0" width="277.5" height="15.0" rx="3" style="fill:var(--warn)"/><text x="333.5" y="50.0" font-size="16" text-anchor="start" style="fill:var(--warn)">1.8</text><text x="28.0" y="92.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">B</text><rect x="48.0" y="73.0" width="339.2" height="15.0" rx="3" style="fill:var(--warn)"/><text x="395.2" y="87.0" font-size="16" text-anchor="start" style="fill:var(--warn)">2.2</text><text x="28.0" y="129.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">C</text><rect x="48.0" y="110.0" width="1.0" height="15.0" rx="3" style="fill:var(--warn)"/><text x="56.0" y="124.0" font-size="16" text-anchor="start" style="fill:var(--warn)">0</text><text x="8.0" y="172.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)"><tspan>在 </tspan><tspan font-style="italic">π</tspan><tspan font-size="0.74em" dy="-6">*</tspan><tspan dy="6"> 上：三个净得分都是 1.341</tspan></text><line x1="254.7" y1="184.0" x2="254.7" y2="294.0" style="stroke:var(--accent);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><text x="28.0" y="205.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">A</text><rect x="48.0" y="186.0" width="277.5" height="15.0" rx="3" style="fill:var(--warn)"/><line x1="325.5" y1="210.0" x2="261.9" y2="210.0" style="stroke:var(--fg);stroke-width:2.4;fill:none"/><path d="M254.7 210.0 L262.9 206.3 L262.9 213.7 z" style="fill:var(--fg)"/><text x="332.5" y="213.0" font-size="15" text-anchor="start" style="fill:var(--fg)">−0.459</text><text x="28.0" y="242.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">B</text><rect x="48.0" y="223.0" width="339.2" height="15.0" rx="3" style="fill:var(--warn)"/><line x1="387.2" y1="247.0" x2="261.9" y2="247.0" style="stroke:var(--fg);stroke-width:2.4;fill:none"/><path d="M254.7 247.0 L262.9 243.3 L262.9 250.7 z" style="fill:var(--fg)"/><text x="394.2" y="250.0" font-size="15" text-anchor="start" style="fill:var(--fg)">−0.859</text><text x="28.0" y="279.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">C</text><rect x="48.0" y="260.0" width="1.0" height="15.0" rx="3" style="fill:var(--warn)"/><line x1="48.0" y1="284.0" x2="247.5" y2="284.0" style="stroke:var(--fg);stroke-width:2.4;fill:none"/><path d="M254.7 284.0 L246.5 287.7 L246.5 280.3 z" style="fill:var(--fg)"/><text x="108.0" y="276.0" font-size="15" text-anchor="start" style="fill:var(--fg)">+1.341</text>
</svg>
<figcaption>图 11　橙条是奖励，黑箭头（深色页面里是白箭头）是 KL 绳子的拉力。概率被调高的 A、B 往回扣分，被调低的 C 倒补分。到了最优策略，三个箭头的终点落在同一条蓝虚线上。</figcaption>
</figure>

<details class="pause"><summary>停一下：如果奖励模型给三个回答的分数都加 10，最优策略会变吗？</summary>

不会。每个 $e^{r_i}$ 都多乘一个 $e^{10}$，$Z$ 里的每一项也多乘 $e^{10}$，分子分母约掉，$\pi^*$ 不变。这和「Bradley–Terry 只看分数差」是一致的：零点定在哪都行。

</details>

## 第十步：绳子该多紧

$\beta$ 换几个值，用同一个公式重算（最后一列是平均真实质量）：

| $\beta$ | A | B | C | 奖励 | 真实 |
| --- | --- | --- | --- | --- | --- |
| $5$ | 46.7% | 12.6% | 40.7% | 1.12 | 0.94 |
| $1$ | 63.3% | 23.6% | 13.1% | 1.66 | 1.33 |
| $0.5$ | 62.9% | 35.0% | 2.1% | 1.90 | 1.41 |
| $0.2$ | 35.1% | 64.9% | 0.0% | 2.06 | 1.15 |
| $0.05$ | 0.1% | 99.9% | 0.0% | 2.20 | 0.80 |

从上往下看，绳子越来越松。一开始放松是好事：C 的真实质量是 0，它的概率被挪走，不管挪给 A 还是 B 都是赚的，真实质量上升。从 $\beta = 5$ 到 $1$，大头给了 A；从 $1$ 到 $0.5$，A 基本没动，几乎全给了 B。再松下去，C 几乎没有了，剩下的变化是从 A 挪到 B，奖励还在涨，真实质量掉头往下。$\beta = 0.05$ 时几乎全押 B，回到了第七步的结局。

<figure class="fig">
<svg viewBox="0 0 480 266" role="img" aria-label="KL 系数 β 从小到大时平均奖励与真实质量的变化">
<line x1="44.0" y1="204.0" x2="464.0" y2="204.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="209.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0.5</text><line x1="44.0" y1="154.0" x2="464.0" y2="154.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="159.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1</text><line x1="44.0" y1="104.0" x2="464.0" y2="104.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="109.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1.5</text><line x1="44.0" y1="54.0" x2="464.0" y2="54.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="36.0" y="59.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2</text><text x="44.0" y="234.0" font-size="15" text-anchor="start" style="fill:var(--muted)">0.05</text><text x="141.2" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.2</text><text x="205.4" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">0.5</text><text x="254.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1</text><text x="366.8" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">5</text><text x="464.0" y="234.0" font-size="15" text-anchor="end" style="fill:var(--muted)">20</text><polyline points="44.0,34.1 47.5,34.1 51.0,34.1 54.5,34.2 58.0,34.2 61.5,34.3 65.0,34.4 68.5,34.6 72.0,34.7 75.5,34.9 79.0,35.2 82.5,35.5 86.0,35.9 89.5,36.3 93.0,36.8 96.5,37.3 100.0,37.9 103.5,38.6 107.0,39.3 110.5,40.1 114.0,40.9 117.5,41.8 121.0,42.7 124.5,43.6 128.0,44.5 131.5,45.5 135.0,46.4 138.5,47.4 142.0,48.3 145.5,49.2 149.0,50.1 152.5,50.9 156.0,51.8 159.5,52.6 163.0,53.4 166.5,54.2 170.0,54.9 173.5,55.7 177.0,56.5 180.5,57.2 184.0,58.0 187.5,58.9 191.0,59.7 194.5,60.6 198.0,61.6 201.5,62.6 205.0,63.7 208.5,64.9 212.0,66.2 215.5,67.5 219.0,69.0 222.5,70.5 226.0,72.2 229.5,73.9 233.0,75.7 236.5,77.6 240.0,79.6 243.5,81.7 247.0,83.8 250.5,85.9 254.0,88.1 257.5,90.3 261.0,92.6 264.5,94.8 268.0,97.1 271.5,99.3 275.0,101.5 278.5,103.7 282.0,105.9 285.5,108.0 289.0,110.1 292.5,112.1 296.0,114.1 299.5,116.0 303.0,117.9 306.5,119.7 310.0,121.5 313.5,123.2 317.0,124.9 320.5,126.4 324.0,128.0 327.5,129.4 331.0,130.8 334.5,132.2 338.0,133.5 341.5,134.7 345.0,135.9 348.5,137.0 352.0,138.1 355.5,139.2 359.0,140.1 362.5,141.1 366.0,142.0 369.5,142.9 373.0,143.7 376.5,144.5 380.0,145.2 383.5,145.9 387.0,146.6 390.5,147.2 394.0,147.9 397.5,148.4 401.0,149.0 404.5,149.5 408.0,150.0 411.5,150.5 415.0,151.0 418.5,151.4 422.0,151.8 425.5,152.2 429.0,152.6 432.5,153.0 436.0,153.3 439.5,153.6 443.0,154.0 446.5,154.2 450.0,154.5 453.5,154.8 457.0,155.0 460.5,155.3 464.0,155.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><polyline points="44.0,173.9 47.5,173.8 51.0,173.7 54.5,173.6 58.0,173.4 61.5,173.2 65.0,172.9 68.5,172.6 72.0,172.2 75.5,171.6 79.0,171.0 82.5,170.2 86.0,169.3 89.5,168.2 93.0,167.0 96.5,165.7 100.0,164.1 103.5,162.5 107.0,160.7 110.5,158.7 114.0,156.6 117.5,154.5 121.0,152.3 124.5,150.0 128.0,147.6 131.5,145.3 135.0,143.0 138.5,140.6 142.0,138.4 145.5,136.1 149.0,133.9 152.5,131.9 156.0,129.8 159.5,127.9 163.0,126.1 166.5,124.3 170.0,122.7 173.5,121.2 177.0,119.8 180.5,118.5 184.0,117.3 187.5,116.2 191.0,115.3 194.5,114.5 198.0,113.8 201.5,113.3 205.0,112.9 208.5,112.6 212.0,112.5 215.5,112.5 219.0,112.7 222.5,113.0 226.0,113.5 229.5,114.0 233.0,114.8 236.5,115.6 240.0,116.5 243.5,117.5 247.0,118.7 250.5,119.9 254.0,121.2 257.5,122.5 261.0,123.9 264.5,125.3 268.0,126.8 271.5,128.3 275.0,129.8 278.5,131.3 282.0,132.8 285.5,134.3 289.0,135.8 292.5,137.2 296.0,138.7 299.5,140.1 303.0,141.4 306.5,142.8 310.0,144.1 313.5,145.4 317.0,146.6 320.5,147.8 324.0,148.9 327.5,150.0 331.0,151.1 334.5,152.1 338.0,153.1 341.5,154.1 345.0,155.0 348.5,155.9 352.0,156.7 355.5,157.5 359.0,158.3 362.5,159.0 366.0,159.7 369.5,160.4 373.0,161.0 376.5,161.7 380.0,162.2 383.5,162.8 387.0,163.3 390.5,163.9 394.0,164.3 397.5,164.8 401.0,165.2 404.5,165.7 408.0,166.1 411.5,166.4 415.0,166.8 418.5,167.2 422.0,167.5 425.5,167.8 429.0,168.1 432.5,168.4 436.0,168.7 439.5,168.9 443.0,169.2 446.5,169.4 450.0,169.6 453.5,169.8 457.0,170.0 460.5,170.2 464.0,170.4" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><line x1="254.0" y1="24.0" x2="254.0" y2="214.0" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><circle cx="254.0" cy="88.1" r="6" style="fill:var(--warn)"/><circle cx="254.0" cy="121.2" r="6" style="fill:var(--ok)"/><circle cx="213.0" cy="112.5" r="6" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="72.4" y="25.0" font-size="15" text-anchor="start" style="fill:var(--warn)">平均奖励</text><text x="50.7" y="192.0" font-size="15" text-anchor="start" style="fill:var(--ok)">平均真实质量</text><text x="203.0" y="102.5" font-size="15" text-anchor="end" style="fill:var(--ok)">最高 1.41</text><text x="44.0" y="256.0" font-size="15" text-anchor="start" style="fill:var(--muted)">绳子松</text><text x="254.0" y="256.0" font-size="16" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">β</tspan></text><text x="464.0" y="256.0" font-size="15" text-anchor="end" style="fill:var(--muted)">绳子紧</text>
</svg>
<figcaption>图 12　横轴是 <i>β</i>（对数刻度）。从右往左放松绳子：橙线一直升，绿线先升后降，在 <i>β</i> ≈ 0.56 处最高（空心圈）。实心点是正文用的 <i>β</i> = 1。</figcaption>
</figure>

所以 $\beta$ 不是越大越安全，也不是越小越好，是一个要靠人工评测去调的旋钮。InstructGPT 的论文试过一排数值：$\beta$ 取 0（没有绳子）和取 2（太紧），人工评分都差，最好的在 0.01 到 0.02 之间，正式训练用了 0.02。真实的 $\beta$ 比我们的 1 小得多，一个原因是真实的回答有几百个 token，$\ln(\pi / \pi_{\text{ref}})$ 是每个 token 的对数比值加起来的总和，数值大，乘的系数就要小；奖励模型的分数尺度也各不相同，所以 $\beta$ 的数值不能跨模型直接比。

绳子能管的也只有「走多远」。Gao 等人的实验里，加不加 KL 惩罚，真实分数都只取决于策略离参考模型的距离，惩罚的效果类似于提前停下来，并不会把奖励模型的漏洞补上（作者提醒，换一套超参数结论可能不同）。要减少漏洞，还得靠更多更好的偏好数据、对长度做校正、用新策略写的回答重新收集比较。

<details class="pause"><summary>停一下：β 非常大（比如 1000）时，最优策略是什么？为什么？</summary>

$r_i / \beta$ 都接近 0，$e^{r_i/\beta}$ 都接近 1，每个回答乘的倍数一样，归一之后还是 $\pi_{\text{ref}}$。绳子拉得死死的，等于没训练。

</details>

## 第十一步：DPO，跳过奖励模型

RLHF 要先训练一个奖励模型，再跑一个「写、打分、更新」的循环，两套东西都要调。Rafailov 等人（2023）发现，第九步的那个式子可以倒过来用。

### 倒过来：从策略读出奖励

最优策略上每个净得分都等于 $c = \beta \ln Z$，即 $r_i - \beta \ln(\pi^*_i / \pi_{\text{ref},i}) = \beta \ln Z$。把对数那一项移到右边：

$$
r_i = \beta \ln \frac{\pi^*_i}{\pi_{\text{ref},i}} + \beta \ln Z
$$

意思是：一个回答的概率比参考模型高了多少，就说明它的奖励有多高。拿 A 验算：$0.459 + 1.341 = 1.8$；拿 C 验算：$-1.341 + 1.341 = 0$，都对。

麻烦在 $Z$。我们的例子只有三个回答，$Z$ 是三项相加；真实的大模型对一个问题能写出的回答多得数不完，$Z$ 要对所有可能的回答求和，算不出来。

### 相减：Z 约掉了

好在第二步说过，Bradley–Terry 只用两个分数的**差**。A 和 C 回答的是同一个问题，$Z$ 是同一个数：

$$
\begin{aligned}
r_A - r_C ={}& \Big(\beta \ln \frac{\pi^*_A}{\pi_{\text{ref},A}} + \beta \ln Z\Big) \\
&- \Big(\beta \ln \frac{\pi^*_C}{\pi_{\text{ref},C}} + \beta \ln Z\Big) \\
={}& \beta \ln \frac{\pi^*_A}{\pi_{\text{ref},A}} - \beta \ln \frac{\pi^*_C}{\pi_{\text{ref},C}}
\end{aligned}
$$

一个加 $\beta \ln Z$，一个减 $\beta \ln Z$，正好抵消。代数字：$0.459 - (-1.341) = 1.8$，就是奖励模型给的分数差，而整个过程没有用到 $Z$。

### 反过来当成训练目标

上面说的是：给定奖励，最优策略长什么样。DPO 反过来想：随便拿一个正在训练的策略 $\pi$，把 $\beta \ln(\pi_i / \pi_{\text{ref},i})$ 当成它心里给回答 $i$ 打的分，叫**隐式奖励**。这个分数对不对，用偏好数据来检验，方法就是第三步的损失，只是分数换了来源：

$$
\begin{aligned}
L_{\text{DPO}} ={}& -\ln \sigma(d) \\
d ={}& \beta \ln \frac{\pi(y_w \mid x)}{\pi_{\text{ref}}(y_w \mid x)} \\
&- \beta \ln \frac{\pi(y_l \mid x)}{\pi_{\text{ref}}(y_l \mid x)}
\end{aligned}
$$

为什么这样训练出来的 $\pi$ 就是我们要的？分两句说：

1. 损失和第三步是同一个，数据也是同一批；而调 $\pi$ 的三个概率，可以让隐式奖励之间的差变成任何值，和直接调分数一样自由。所以降到最低时，隐式奖励就等于「拟合奖励模型」得到的分数（最多差一个零点）。
2. 把隐式奖励代回第九步的公式，看它对应的最优策略：$\pi_{\text{ref},i}\, e^{r_i/\beta}$ 里的 $r_i/\beta$ 换成 $\ln(\pi_i/\pi_{\text{ref},i})$，指数和对数抵消，得到 $\pi_{\text{ref},i} \times \pi_i/\pi_{\text{ref},i} = \pi_i$。最优策略就是 $\pi$ 自己。

拟合奖励、再找最优策略，两步并成了一步。DPO 是 Direct Preference Optimization（直接偏好优化）的缩写，论文的副标题就叫「你的语言模型其实是一个奖励模型」。

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="RLHF 要先训练奖励模型再做强化学习，DPO 直接用偏好对调策略">
<text x="8.0" y="20.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">RLHF</text><rect x="8.0" y="32.0" width="96.0" height="56.0" rx="8" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="56.0" y="56.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">偏好对</text><text x="56.0" y="77.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">A 胜 C……</text><line x1="106.0" y1="60.0" x2="120.0" y2="60.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M128.0 60.0 L118.9 64.1 L118.9 55.9 z" style="fill:var(--muted)"/><rect x="130.0" y="32.0" width="104.0" height="56.0" rx="8" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="182.0" y="56.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">奖励模型</text><text x="182.0" y="77.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">拟合分数</text><line x1="236.0" y1="60.0" x2="250.0" y2="60.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M258.0 60.0 L248.9 64.1 L248.9 55.9 z" style="fill:var(--muted)"/><rect x="260.0" y="32.0" width="126.0" height="56.0" rx="8" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="323.0" y="56.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">强化学习</text><text x="323.0" y="77.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">写、打分、更新</text><line x1="388.0" y1="60.0" x2="406.0" y2="60.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M414.0 60.0 L404.9 64.1 L404.9 55.9 z" style="fill:var(--muted)"/><rect x="416.0" y="32.0" width="56.0" height="56.0" rx="8" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="444.0" y="66.0" font-size="20" text-anchor="middle" font-weight="700" style="fill:var(--accent)"><tspan font-style="italic">π</tspan><tspan font-size="0.74em" dy="-6">*</tspan></text><text x="8.0" y="122.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">DPO</text><rect x="8.0" y="134.0" width="96.0" height="56.0" rx="8" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="56.0" y="158.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">偏好对</text><text x="56.0" y="179.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">A 胜 C……</text><line x1="106.0" y1="162.0" x2="250.0" y2="162.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M258.0 162.0 L248.9 166.1 L248.9 157.9 z" style="fill:var(--muted)"/><rect x="260.0" y="134.0" width="126.0" height="56.0" rx="8" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="323.0" y="158.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">梯度下降</text><text x="323.0" y="179.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">直接调概率</text><line x1="388.0" y1="162.0" x2="406.0" y2="162.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M414.0 162.0 L404.9 166.1 L404.9 157.9 z" style="fill:var(--muted)"/><rect x="416.0" y="134.0" width="56.0" height="56.0" rx="8" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="444.0" y="168.0" font-size="20" text-anchor="middle" font-weight="700" style="fill:var(--accent)"><tspan font-style="italic">π</tspan><tspan font-size="0.74em" dy="-6">*</tspan></text>
</svg>
<figcaption>图 13　上面一行是前面十步走的路，下面一行是 DPO：起点和终点相同，中间不训练奖励模型，也不用反复写回答、打分。</figcaption>
</figure>

### 用同一对数字走一步

从参考模型出发，还用「A 胜 C」这一对，$\beta = 1$。开始时 $\pi = \pi_{\text{ref}}$，两个比值都是 1，对数都是 0，所以 $d = 0$：

$$
\begin{aligned}
\sigma(0) &= 0.5 \\
L_{\text{DPO}} &= -\ln 0.5 = 0.693
\end{aligned}
$$

策略的概率由每个回答的分数 $z$（logit）过 softmax 得到，训练调的是 $z$。先看 $d$ 和 $z$ 的关系：$\ln \pi_A = z_A - \ln \sum_m e^{z_m}$，$\ln \pi_C = z_C - \ln \sum_m e^{z_m}$，相减时后面那个和也抵消了，所以 $d = \beta\,(z_A - z_C) + \text{常数}$，常数来自两个 $\ln \pi_{\text{ref}}$，训练时不变。$z_A$ 加 1，$d$ 加 $\beta$；$z_C$ 加 1，$d$ 减 $\beta$。再乘上第三步算过的 $\partial L / \partial d = -(1 - \sigma(d))$：

$$
\begin{aligned}
\frac{\partial L}{\partial z_A} &= -\beta\,(1 - \sigma(d)) = -0.5 \\
\frac{\partial L}{\partial z_C} &= +\beta\,(1 - \sigma(d)) = +0.5
\end{aligned}
$$

学习率取 1，减去梯度：$z_A$ 加 0.5，$z_C$ 减 0.5，$z_B$ 不变。softmax 的分子是 $e^{z}$，所以分数加 0.5，分子就多乘一个 $e^{0.5} = 1.6487$；减 0.5，就多乘 $e^{-0.5} = 0.6065$。拿原来的概率乘上这些倍数，再重新归一：

$$
\begin{aligned}
\text{A：}\ & 0.4 \times 1.6487 = 0.6595 \\
\text{B：}\ & 0.1 \times 1 = 0.1000 \\
\text{C：}\ & 0.5 \times 0.6065 = 0.3033 \\
\text{合计：}\ & 1.0628
\end{aligned}
$$

各自除以 1.0628：A 0.621，B 0.094，C 0.285。

<figure class="fig">
<svg viewBox="0 0 480 158" role="img" aria-label="DPO 用一对偏好走一步，前后三个回答的概率">
<text x="44.0" y="22.0" font-size="16" text-anchor="start" style="fill:var(--muted)"><tspan>之前：</tspan><tspan font-style="italic">π</tspan><tspan font-size="0.74em" dy="5">ref</tspan></text><text x="276.0" y="22.0" font-size="16" text-anchor="start" style="fill:var(--accent)"><tspan>走一步之后：</tspan><tspan font-style="italic">π</tspan></text><text x="30.0" y="55.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">A</text><rect x="44.0" y="36.0" width="80.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="131.0" y="55.0" font-size="16" text-anchor="start" style="fill:var(--muted)">40.0%</text><rect x="276.0" y="36.0" width="124.1" height="26.0" rx="3" style="fill:var(--accent)"/><text x="407.1" y="55.0" font-size="16" text-anchor="start" style="fill:var(--accent)">62.1%</text><text x="30.0" y="97.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">B</text><rect x="44.0" y="78.0" width="20.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="71.0" y="97.0" font-size="16" text-anchor="start" style="fill:var(--muted)">10.0%</text><rect x="276.0" y="78.0" width="18.8" height="26.0" rx="3" style="fill:var(--accent)"/><text x="301.8" y="97.0" font-size="16" text-anchor="start" style="fill:var(--accent)">9.4%</text><text x="30.0" y="139.0" font-size="17" text-anchor="end" font-weight="700" style="fill:var(--fg)">C</text><rect x="44.0" y="120.0" width="100.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.45"/><text x="151.0" y="139.0" font-size="16" text-anchor="start" style="fill:var(--muted)">50.0%</text><rect x="276.0" y="120.0" width="57.1" height="26.0" rx="3" style="fill:var(--accent)"/><text x="340.1" y="139.0" font-size="16" text-anchor="start" style="fill:var(--accent)">28.5%</text>
</svg>
<figcaption>图 14　只用「A 胜 C」这一对走一步：A 升，C 降。B 不在这一对里，分数没动，概率只因为总和变大而略降。</figcaption>
</figure>

再算一次损失。$\ln(0.621 / 0.4) = 0.44$，$\ln(0.285 / 0.5) = -0.56$，$d = 0.44 - (-0.56) = 1$，$\sigma(1) = 0.731$，损失从 0.693 降到 0.313。

把第四步的三百次比较全部用上，一直走到不再变，DPO 停在 A 63.3%、B 23.7%、C 13.0%。用同一批数据先拟合奖励（1.81、2.21、0）、再按第九步的公式算最优策略，得到的也是这三个数（和第九步的 23.6%、13.1% 差 0.1 个百分点，是因为那里的分数只取了一位小数）。实验 04 让两条路并排跑一遍。

### 真实的 DPO 省了什么、没省什么

真实的回答有很多 token，$\ln \pi(y \mid x)$ 是每个 token 的 $\ln$ 概率加起来。对一对偏好，只要算四个数：两个回答，各在 $\pi$ 和 $\pi_{\text{ref}}$ 下算一次，然后做普通的梯度下降。不用写回答，不用打分。如果策略是在 SFT 模型上加 LoRA 训练的，把 LoRA 关掉就是参考模型，连第二份模型都不用放进显存。

有两个问题它没有解决：

- **数据里的偏心原样还在。** 三百次比较里 B 赢 A 更多，DPO 学出来的隐式奖励同样是 B 高于 A。Singhal 等人也试了 DPO，三个数据集上回答都变长了，其中一个从平均 100 个 token 变成 164 个。
- **它只看现成的比较。** RLHF 会不断用当前的策略写新回答、打分，DPO 只在事先收好的那批回答上学。策略变了以后会写出什么新东西，它看不到。上面「两条路重合」是在三个回答都比较过、也训练到底的前提下得到的，真实训练里两者会有差别。

<details class="pause"><summary>停一下：同样的偏好数据，把 DPO 的 β 从 1 改成 2，学出来的策略离参考模型更远还是更近？</summary>

更近。数据决定了 A 和 C 的隐式奖励要差 1.8（取一位小数）。隐式奖励是 $\beta$ 乘对数比值，$\beta$ 从 1 变成 2，对数比值的差只需要 $1.8 / 2 = 0.9$ 就够了，概率改得更少。这和第十步一致：$\beta$ 越大，绳子越紧。

</details>

## 真实模型用了多少数据

把后训练那一讲的 SFT 和这一讲的偏好对齐放在一起，加上最前面的预训练，就是经典的三段式。两个公开了数据量的模型：

| 阶段 | InstructGPT（2022） | Llama 2-Chat（2023） |
| --- | --- | --- |
| 预训练 | 300 B token（GPT-3） | 2 T token |
| SFT | 约 1.3 万条示范 | 27,540 条示范 |
| 偏好 | 约 3.3 万个问题的排序 | 约 142 万次二选一 |

三行的单位不同，只能看量级。InstructGPT 的强化学习另外用了约 3.1 万个问题，这些问题不需要人标注，由奖励模型打分。Llama 2 反复做了好几轮：用新策略写回答，收集新的比较，更新奖励模型，再训练策略。

这点数据的作用很大：在 InstructGPT 的人工评测里，标注员更喜欢经过三段训练的 1.3 B 小模型，而不是只做了预训练、大 100 多倍的 175 B GPT-3。

## 让 AI 来比较：RLAIF 与 Constitutional AI

人工比较贵、慢，不同人的标准也不一致。一个办法是让一个强模型代替人选「哪个更好」，后面的步骤都不变，这叫 **RLAIF**（Reinforcement Learning from AI Feedback）。

Anthropic 的 Constitutional AI（2022）先用自然语言写下一套原则（「宪法」），比如不协助危险的请求，然后分两个阶段：

1. 模型写回答，按某条原则批评自己，再改写；拿改写后的回答做 SFT。
2. 模型按原则判断两个回答哪个更好，用这些判断训练奖励模型，再做强化学习。

那篇论文里，「无害」方面的比较全部由 AI 做，「有用」方面仍由人做。好处是标准写在明处：想改模型的行为，可以改原则再训练，不用重新请人标注。

Google 的 Lee 等人（2023）直接对比了两种反馈：在摘要任务上，和只做 SFT 的模型相比，RLAIF 的胜率是 71%，RLHF 是 73%，差别在统计上不显著。

但第五步的教训同样适用：打分的 AI 如果也偏爱长回答，学出来的策略一样会啰嗦。

## 有标准答案时，换成可验证奖励

奖励黑客的根子在于奖励模型只是个近似。有些任务根本不需要近似：数学题核对答案，代码跑测试，程序就能判对错。这就是后训练那一讲第五步的**可验证奖励**（RLVR，这个名字出自 AI2 的 Tülu 3），那里已经手算过一步 GRPO。

DeepSeek-R1 的论文明确说，他们在推理任务上不用神经网络奖励模型，理由就是大规模强化学习时它容易被钻空子。只靠可验证奖励，R1-Zero 在 AIME 2024（一项数学竞赛的题）上每题答一次的正确率从 15.6% 涨到 77.9%（论文 2025 年 1 月的第一版报告的是 71.0%）。它是怎么学会写长推理的，下一讲细讲。

它的边界也清楚：「写一封得体的拒绝邮件」没有标准答案，仍然要靠人或 AI 的偏好。

## 从一问一答到多步任务：Agent 的强化学习

上面的例子，一个问题对应一个回答。Agent 要学的是另一种东西：在一个环境里连续做几十步，什么时候搜索、读哪个文件、改完要不要跑测试。训练方法还是同一套，变的是「一个回答」换成了「一条轨迹」。

每道题配一个沙箱：一个代码仓库、几个工具、一段任务描述。模型自己调工具，工具真的执行，结果接回来，再走下一步，直到它提交。整条轨迹结束后，按结果给一个奖励。

一个公开得比较完整的例子是 DeepSWE（Agentica 与 Together AI，2025 年 7 月）：在 Qwen3-32B 上只用强化学习，约 4,500 道来自真实仓库的题，每道题一个 Docker 镜像，四个工具（执行 bash、搜索、编辑文件、提交）。补丁在 5 分钟内通过选定的测试得 1 分，否则 0 分。64 块 H100 训练 6 天，SWE-bench Verified（一套从真实代码仓库里挑出来的修 bug 题）的正确率从约 23% 升到 42.2%。

### 奖励怎么设计，模型就学成什么样

用后训练那一讲的 GRPO 算一组。同一道修 bug 的题，采样 4 条轨迹：一条老老实实读代码、修改、跑测试；两条改完直接提交，都没改对；一条发现测试文件也能改，把测试改到通过。

**如果按仓库里那份能改的测试来判**，奖励是 $(1, 0, 1, 0)$。平均 $0.5$，标准差 $0.5$，优势是 $(+1, -1, +1, -1)$。改测试文件的那条和认真做的那条被同样加强。

**如果用一份模型看不到、改不了的隐藏测试来判**，奖励是 $(1, 0, 0, 0)$。平均是 $0.25$；偏差是 $0.75$、$-0.25$、$-0.25$、$-0.25$，平方的平均是 $0.75/4 = 0.1875$，标准差是 $\sqrt{0.1875} = 0.433$。优势是：

$$
\frac{0.75}{0.433} = 1.73, \qquad \frac{-0.25}{0.433} = -0.58
$$

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="同一组四条轨迹，在两种奖励设计下的奖励和优势">
<text x="236.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">测试文件可改</text><text x="396.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">隐藏测试</text><text x="196.0" y="42.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">奖励</text><text x="274.0" y="42.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">优势</text><text x="356.0" y="42.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">奖励</text><text x="434.0" y="42.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">优势</text><text x="8.0" y="42.0" font-size="15" text-anchor="start" style="fill:var(--muted)">做法</text><text x="10.0" y="75.0" font-size="15" text-anchor="start" style="fill:var(--fg)">读代码、改、跑测试</text><text x="196.0" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1</text><text x="274.0" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">+1.00</text><text x="356.0" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1</text><text x="434.0" y="75.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">+1.73</text><text x="10.0" y="113.0" font-size="15" text-anchor="start" style="fill:var(--fg)">改完直接提交</text><text x="196.0" y="113.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><text x="274.0" y="113.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">−1.00</text><text x="356.0" y="113.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><text x="434.0" y="113.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">−0.58</text><rect x="4.0" y="128.0" width="472.0" height="34.0" rx="6" style="fill:var(--line);fill-opacity:0.5"/><text x="10.0" y="151.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">改测试文件</text><text x="196.0" y="151.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">1</text><text x="274.0" y="151.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">+1.00</text><text x="356.0" y="151.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><text x="434.0" y="151.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">−0.58</text><text x="10.0" y="189.0" font-size="15" text-anchor="start" style="fill:var(--fg)">改完直接提交</text><text x="196.0" y="189.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><text x="274.0" y="189.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">−1.00</text><text x="356.0" y="189.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0</text><text x="434.0" y="189.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">−0.58</text>
</svg>
<figcaption>图 15　同样四条轨迹，换一种判分方式。看底色那一行：测试文件可改时，「改测试文件」拿到正的优势，被加强；换成隐藏测试，它的优势是负的，被削弱。</figcaption>
</figure>

奖励黑客在这里不再是「多写几句套话」，而是真实的动作。Anthropic 在 Claude 3.7 Sonnet 的系统卡里写到，模型偶尔会为了通过测试直接返回期望的值，甚至去改测试本身，并说明这是强化学习训练中的奖励黑客造成的。实验 06 用同样的三种做法训练几百步，看两种判分方式各学成什么样。

### 环境写的 token 不算模型的

一条轨迹里，很大一部分 token 是工具返回的：文件内容、命令输出。那是环境写的，模型不该为它负责，所以损失只算在模型自己写的 token 上，和后训练那一讲 SFT 遮住提问部分是一个道理。Search-R1（2025）做过对照：把检索回来的文字从损失里遮掉，7 个问答数据集上，答案和标准答案完全一致的平均比例是 0.431；不遮，只有 0.343。

### 训练时的环境，也会留下痕迹

模型在什么样的工具、什么样的编辑格式里练出来，部署时放在同样的环境里，往往也更顺手。Agent 篇的 Harness 那一讲会给出具体的例子。

## 实验里讲了什么

0. **Bradley–Terry**：拖分数差，看胜率和对应的 Elo 分差；再从比较次数里拟合分数，看「实际赢」和「预测赢」怎么对上。三个对局的胜场可以自己改，也可以换成五个回答、十组对局的数据。
1. **奖励模型**：用模拟标注员的偏好训练一个三特征的奖励模型（比正文多一个礼貌度），标注员每百字多给多少分，它就学到多大的长度权重。
2. **奖励黑客**：图 8 的那条路，拖步数和长度权重，看奖励和真实质量在哪里分开。
3. **KL 惩罚**：拖 $\beta$，看三个回答的概率、平均奖励、真实质量和净得分；页面用梯度上升真的优化一遍，和第九步的公式对照。
4. **DPO**：同一批比较，直接最小化 DPO 损失，和「拟合奖励 + KL 优化」两步走的结果重合。
5. **三段式**：InstructGPT 与 Llama 2-Chat 每个阶段的数据长什么样、有多少。
6. **Agent 环境里的 GRPO**：三种做法、两种判分方式，采样、优势和更新都是真实计算。

## 和前后两讲的关系

后训练那一讲走了一遍完整的流程，手算了 SFT 的梯度 $p - y$ 和 GRPO 的组内优势，把中间的偏好对齐跳过去了；上一讲推出了「优势 × 梯度」这个式子。这一讲补上偏好对齐：奖励模型和 DPO 的梯度还是 $p - y$，只是候选变成了「谁赢」；强化学习还是「优势 × 梯度」，只是多了一根 KL 绳子。下一讲讲推理模型：奖励换成可验证的对错之后，模型怎样被训练成先想很久再回答。对齐之后模型到底有没有变好、是不是只学会了讨好奖励模型，要靠独立的评测来回答，那是模型评测那一讲的内容。

## 延伸阅读

- Paul Christiano et al., *Deep Reinforcement Learning from Human Preferences* (2017)，用人类偏好训练奖励模型的早期工作
- Long Ouyang et al., *Training Language Models to Follow Instructions with Human Feedback* (2022)，InstructGPT，三段式的经典描述，附录里有 $\beta$ 的对照实验
- Hugo Touvron et al., *Llama 2: Open Foundation and Fine-Tuned Chat Models* (2023)，第 3 节详细写了 SFT、奖励模型和 RLHF 的数据与做法
- Leo Gao, John Schulman, Jacob Hilton, *Scaling Laws for Reward Model Overoptimization* (2022)
- Prasann Singhal et al., *A Long Way to Go: Investigating Length Correlations in RLHF* (2023)
- Rafael Rafailov et al., *Direct Preference Optimization: Your Language Model is Secretly a Reward Model* (2023)
- Yuntao Bai et al., *Constitutional AI: Harmlessness from AI Feedback* (2022)
- Harrison Lee et al., *RLAIF vs. RLHF: Scaling Reinforcement Learning from Human Feedback with AI Feedback* (2023)
- Nathan Lambert et al., *Tülu 3: Pushing Frontiers in Open Language Model Post-Training* (2024)，RLVR 一词的出处
- DeepSeek-AI, *DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning* (2025)
- Agentica, Together AI, *DeepSWE: Training a Fully Open-sourced, State-of-the-Art Coding Agent by Scaling RL* (2025-07-02)
- Bowen Jin et al., *Search-R1: Training LLMs to Reason and Leverage Search Engines with Reinforcement Learning* (2025)，检索 token 遮罩的对照
- Anthropic, *Claude 3.7 Sonnet System Card* (2025)，第 6 节「Excessive Focus on Passing Tests」
