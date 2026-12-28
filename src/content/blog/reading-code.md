---
title: "读懂代码：变量、列表、字典、循环和函数，够看懂一个 Agent"
description: "只教读，不教写。用一张奶茶店的单子、15 行 Python 从头走到尾：每个名字此刻装着什么，循环怎么把 0 变成 69，函数在哪里进、从哪里出，报错为什么要从最后一行往上读。最后换成 JavaScript 对照一遍，再去读 Agent Loop 那一讲的真代码。六个可交互实验。"
pubDate: 2026-12-28
tags: ["入门", "编程", "Python", "JavaScript"]
lab: /labs/reading-code/
series: ai-mastery
order: 3.1
---

<!-- 本文由 labs-src/reading-code/toy.py 从 article.src.md 生成，程序输出、报错和图都由脚本得到。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

读代码，就是替电脑把程序走一遍：一次走一行，手边放一张表，记着**每个名字此刻装着什么**。走完最后一行，表上的数就是程序的结果。

要认得的东西只有几样：变量、列表、字典、循环、条件、函数。再学会看报错，后面各讲里的代码大多就能跟着走了，包括 Agent 篇里那个不到二十行的 Agent。

写代码的活现在可以交给 AI，看懂它写了什么，还得靠自己。2026 年有一份问卷，问了 162 个用 AI 写代码的人，请他们给「有时我会放弃排错，因为看不懂 AI 写的代码」这句话打分，满分 5 分，越高越同意。不是开发者的人，打分的中位数（从低到高排好，正中间那个）是 4 分；新手开发者 3 分，专业开发者 2 分。

## 贯穿的例子：一张奶茶店的单子

一张单子上有三样东西：奶茶 12 元，2 杯；咖啡 15 元，1 杯；果汁 10 元，3 杯。店里的规则是满 60 减 8。一共要付多少？

先用手算。三样各是多少钱：

$$
\begin{aligned}
12 \times 2 &= 24 \\
15 \times 1 &= 15 \\
10 \times 3 &= 30
\end{aligned}
$$

加起来 $24 + 15 + 30 = 69$。69 够 60，减 8，付 $69 - 8 = 61$ 元。

下面这个文件 `order.py` 做的是同一件事，用的语言叫 Python。左边的数字是行号，文件里没有，这里标出来是为了好说「第几行」：

```
 1  orders = [
 2      {"name": "奶茶", "price": 12, "qty": 2},
 3      {"name": "咖啡", "price": 15, "qty": 1},
 4      {"name": "果汁", "price": 10, "qty": 3},
 5  ]
 6
 7  def total(items):
 8      s = 0
 9      for it in items:
10          s = s + it["price"] * it["qty"]
11      if s >= 60:
12          s = s - 8
13      return s
14
15  print(total(orders))
```

在命令行里让 Python 运行它（有的电脑上，这个命令叫 `python`）：

```
$ python3 order.py
61
```

和手算的一样。现在看不懂没关系。这一讲结束时，你能指着任何一行说出它做了什么，并且不用电脑，自己走出这个 61。

不用装 Python：上面的实验页里有一个小解释器，能一行一行地跑这段代码。

## 第一步：变量，给值贴一个名字

先只看第 8 行：

```python
s = 0
```

《程序与进程》那一讲见过 `n = 0`，这里是同一种写法：给 0 这个值贴上一个名字，叫 `s`。以后代码里写 `s`，就是指它贴着的那个值。这样的名字叫**变量**。名字是写代码的人随便起的，这里的 `s` 是 sum（总和）的头一个字母。

`=` 在代码里**不是「等于」，是一个动作**：把左边的名字，贴到右边的值上。所以下面这一行才说得通：

```python
s = s + 24
```

当成数学等式，它不成立，没有哪个数等于自己加 24。当成动作，分两步做：

1. 先算右边。`s` 现在贴着 0，所以 $0 + 24 = 24$。
2. 再把名字 `s` 挪到 24 上。

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="名字 s 先贴在 0 上，算出 24 之后挪到 24 上">
<text x="80.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = 0</text><text x="80.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">名字贴到 0 上</text><rect x="65.2" y="66.0" width="29.6" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="80.0" y="85.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">s</text><line x1="80.0" y1="96.0" x2="80.0" y2="120.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M80.0 128.0 L75.9 118.9 L84.1 118.9 z" style="fill:var(--accent)"/><rect x="52.0" y="130.0" width="56.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="80.0" y="153.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">0</text><text x="240.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s + 24</text><text x="240.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">先算右边，得 24</text><rect x="189.2" y="66.0" width="29.6" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="204.0" y="85.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">s</text><line x1="204.0" y1="96.0" x2="204.0" y2="120.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M204.0 128.0 L199.9 118.9 L208.1 118.9 z" style="fill:var(--accent)"/><rect x="176.0" y="130.0" width="56.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="204.0" y="153.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">0</text><rect x="250.0" y="130.0" width="56.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="278.0" y="153.1" font-size="17" text-anchor="middle" style="fill:var(--warn);font-family:var(--mono);white-space:pre">24</text><text x="240.0" y="188.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">0 + 24 = 24</text><text x="400.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s + 24</text><text x="400.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">再把名字挪过去</text><rect x="423.2" y="66.0" width="29.6" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="438.0" y="85.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">s</text><line x1="438.0" y1="96.0" x2="438.0" y2="120.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M438.0 128.0 L433.9 118.9 L442.1 118.9 z" style="fill:var(--accent)"/><rect x="336.0" y="130.0" width="56.0" height="34.0" rx="5" style="fill:none;stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 3"/><text x="364.0" y="153.1" font-size="17" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono);white-space:pre">0</text><rect x="410.0" y="130.0" width="56.0" height="34.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="438.0" y="153.1" font-size="17" text-anchor="middle" style="fill:var(--warn);font-family:var(--mono);white-space:pre">24</text>
</svg>
<figcaption>图 1　蓝色圆角的是名字，方框是值，橙色是这一步刚出现的。名字从 0 挪到 24，0 没有名字指着它，就没人再用了。</figcaption>
</figure>

**永远先算右边，再贴名字。** 读任何一行带 `=` 的代码，都从右边读起。

值有不同的种类，先认两种：

- **数字**：`12`、`0`、`69`。
- **文字**：两头带引号，`"奶茶"`。程序里叫**字符串**。

引号很要紧。`12` 是数，`"12"` 是两个字符，加起来的结果不一样：`12 + 3` 得到 `15`，`"12" + "3"` 得到 `"123"`，是把两段文字接起来。没带引号的词，比如 `s`、`orders`，是名字。`def`、`for`、`if` 这几个例外，是 Python 留给自己用的词，后面一个一个讲。

<details class="pause"><summary>停一下：三行代码 <code>a = 3</code>、<code>b = a</code>、<code>a = a + 1</code> 走完，<code>b</code> 是几？</summary>

是 3。一行一行走：

1. `a = 3`：名字 `a` 贴到 3 上。
2. `b = a`：先算右边，`a` 贴着 3，所以右边是 3。名字 `b` 也贴到 3 上。现在 3 上有两个名字。
3. `a = a + 1`：右边是 $3 + 1 = 4$，把 `a` 挪到 4 上。`b` 没人动过，还贴着 3。

真的运行一遍，打印 `a` 和 `b`，得到 `4 3`。`b = a` 的意思不是「b 以后一直跟着 a」，它只在走到那一行时做一次。

</details>

## 第二步：列表，排成一队的值

一个名字只贴一个值，三样东西的价格就要三个名字。更省事的办法是把它们排成一队，给整队起一个名字（这一步和下一步先离开 `order.py`，单独看几句小例子）：

```python
prices = [12, 15, 10]
```

方括号括起来、逗号隔开，这叫**列表**。取其中一个，在名字后面写方括号，里面写**位置**，位置和 JSON 里一样**从 0 数起**：

- `prices[0]` 是 12，队头那个。
- `prices[2]` 是 10，第三个。

从 0 数起别扭，换个说法就顺了：方括号里的数，是「从队头往后走几步」。走 0 步，还在队头。

还有一个常见写法，`prices[-1]`，负数是从队尾数，−1 就是最后一个，这里也是 10。`len(prices)` 是问队伍有多长，得到 3。

往队尾加一个值，写成这样：

```python
prices.append(8)
```

`append` 是「追加」。中间那个**点**读作「的」：`prices` 的 `append`，也就是这个列表自带的本事。点后面跟一个带圆括号的名字，就是让它做这件事，圆括号里是要用到的东西。

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="列表 prices 的三个格子和它们的位置，追加之后变成四个格子">
<text x="8.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">prices = [12, 15, 10]</text><rect x="8.0" y="50.0" width="77.8" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="46.9" y="69.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">prices</text><line x1="88.8" y1="64.0" x2="124.0" y2="64.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M132.0 64.0 L122.9 68.1 L122.9 59.9 z" style="fill:var(--accent)"/><rect x="136.0" y="45.0" width="66.0" height="38.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="169.0" y="70.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">12</text><text x="169.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="202.0" y="45.0" width="66.0" height="38.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="235.0" y="70.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">15</text><text x="235.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="268.0" y="45.0" width="66.0" height="38.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="301.0" y="70.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">10</text><text x="301.0" y="105.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">2</text><text x="8.0" y="105.0" font-size="15" text-anchor="start" style="fill:var(--accent)">位置</text><text x="8.0" y="152.0" font-size="16" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">prices.append(8)</text><rect x="8.0" y="178.0" width="77.8" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="46.9" y="197.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">prices</text><line x1="88.8" y1="192.0" x2="124.0" y2="192.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M132.0 192.0 L122.9 196.1 L122.9 187.9 z" style="fill:var(--accent)"/><rect x="136.0" y="173.0" width="66.0" height="38.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="169.0" y="198.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">12</text><text x="169.0" y="233.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="202.0" y="173.0" width="66.0" height="38.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="235.0" y="198.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">15</text><text x="235.0" y="233.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="268.0" y="173.0" width="66.0" height="38.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="301.0" y="198.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">10</text><text x="301.0" y="233.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">2</text><rect x="334.0" y="173.0" width="66.0" height="38.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="367.0" y="198.1" font-size="17" text-anchor="middle" style="fill:var(--warn);font-family:var(--mono);white-space:pre">8</text><text x="367.0" y="233.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">3</text><text x="8.0" y="233.0" font-size="15" text-anchor="start" style="fill:var(--accent)">位置</text>
</svg>
<figcaption>图 2　方框下面的蓝色数字是位置，从 0 数起。append 把新的值接在队尾，前面三个的位置都没变。</figcaption>
</figure>

## 第三步：字典，一组「名字 → 值」

一样东西有名称、价格、数量三个信息。放进列表 `["奶茶", 12, 2]` 也行，可是你得记住位置 1 是价格、位置 2 是数量。给每个值配一个名字更清楚：

```python
it = {"name": "奶茶", "price": 12, "qty": 2}
```

花括号括起来，冒号左边是名字，右边是值，这叫**字典**。左边的名字，HTTP 那一讲叫它**键**（key）。`qty` 是 quantity（数量）的缩写。取值也用方括号，里面写的是名字：

<figure class="fig">
<svg viewBox="0 0 480 136" role="img" aria-label="一个字典有三栏，按名字 price 取到 12">
<rect x="8.0" y="58.0" width="39.3" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="27.6" y="77.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">it</text><line x1="50.3" y1="72.0" x2="80.0" y2="72.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M88.0 72.0 L78.9 76.1 L78.9 67.9 z" style="fill:var(--accent)"/><rect x="92.0" y="12.0" width="100.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="142.0" y="35.5" font-size="16" text-anchor="middle" style="fill:var(--accent);font-family:var(--mono);white-space:pre">"name"</text><rect x="196.0" y="12.0" width="90.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="241.0" y="35.5" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">"奶茶"</text><rect x="92.0" y="52.0" width="100.0" height="36.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="142.0" y="75.5" font-size="16" text-anchor="middle" style="fill:var(--warn);font-family:var(--mono);white-space:pre">"price"</text><rect x="196.0" y="52.0" width="90.0" height="36.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="241.0" y="75.5" font-size="16" text-anchor="middle" style="fill:var(--warn);font-family:var(--mono);white-space:pre">12</text><rect x="92.0" y="92.0" width="100.0" height="36.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="142.0" y="115.5" font-size="16" text-anchor="middle" style="fill:var(--accent);font-family:var(--mono);white-space:pre">"qty"</text><rect x="196.0" y="92.0" width="90.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="241.0" y="115.5" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">2</text><line x1="290.0" y1="70.0" x2="318.0" y2="70.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M326.0 70.0 L316.9 74.1 L316.9 65.9 z" style="fill:var(--warn)"/><text x="332.0" y="75.5" font-size="16" text-anchor="start" style="fill:var(--warn);font-family:var(--mono);white-space:pre">it["price"]</text><text x="332.0" y="98.0" font-size="16" text-anchor="start" style="fill:var(--warn)">取到 12</text>
</svg>
<figcaption>图 3　左边一列是栏目的名字，右边一列是值。橙色是 <code>it["price"]</code> 走的那一栏。</figcaption>
</figure>

列表和字典都用方括号取值，怎么分？看方括号里面：是数字，按位置取，多半是列表；是带引号的名字，按名字取，多半是字典。

引号不能省。写成 `it[price]`，Python 会以为 `price` 是一个变量，先去找它贴着什么。这份代码里没有叫 `price` 的变量，就会出错。

## 第四步：列表里装字典

现在看第 1–5 行。最外面是方括号，所以 `orders` 是一个列表；里面有三个花括号，所以队伍里站着三个字典。**这五行其实是一句话**，分成五行写，只是为了好看。

把它画成一张表就清楚了：

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="三行三栏的单子，先选行再选栏取到 12">
<text x="148.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--accent);font-family:var(--mono);white-space:pre">"name"</text><text x="278.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--warn);font-family:var(--mono);white-space:pre">"price"</text><text x="408.0" y="22.0" font-size="16" text-anchor="middle" style="fill:var(--accent);font-family:var(--mono);white-space:pre">"qty"</text><text x="20.0" y="60.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">[0]</text><rect x="92.0" y="36.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="148.0" y="59.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">"奶茶"</text><rect x="222.0" y="36.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:2.6"/><text x="278.0" y="59.8" font-size="16" text-anchor="middle" style="fill:var(--warn);font-family:var(--mono);white-space:pre">12</text><rect x="352.0" y="36.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="408.0" y="59.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">2</text><text x="20.0" y="106.0" font-size="16" text-anchor="start" style="fill:var(--accent);font-family:var(--mono);white-space:pre">[1]</text><rect x="92.0" y="82.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="148.0" y="105.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">"咖啡"</text><rect x="222.0" y="82.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="278.0" y="105.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">15</text><rect x="352.0" y="82.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="408.0" y="105.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">1</text><text x="20.0" y="152.0" font-size="16" text-anchor="start" style="fill:var(--accent);font-family:var(--mono);white-space:pre">[2]</text><rect x="92.0" y="128.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="148.0" y="151.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">"果汁"</text><rect x="222.0" y="128.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="278.0" y="151.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">10</text><rect x="352.0" y="128.0" width="112.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="408.0" y="151.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">3</text><rect x="84.0" y="30.0" width="388.0" height="48.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:2.4"/><text x="8.0" y="196.0" font-size="16" text-anchor="start" style="fill:var(--accent);font-family:var(--mono);white-space:pre">orders[0]</text><text x="106.7" y="196.0" font-size="16" text-anchor="start" style="fill:var(--accent)">先选中位置 0（蓝框）</text><text x="8.0" y="224.0" font-size="16" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">orders[0]<tspan style="fill:var(--warn)">["price"]</tspan></text><text x="193.4" y="224.0" font-size="16" text-anchor="start" style="fill:var(--warn)">再取 price 那一栏：12</text>
</svg>
<figcaption>图 4　把 orders 画成一张表：每一行是一个字典，每一栏是一个名字。先看蓝框，再看橙框。</figcaption>
</figure>

`orders[0]["price"]` 要分两步读，从左往右：

1. `orders[0]`：取第 0 个，得到整个字典 `{"name": "奶茶", "price": 12, "qty": 2}`。
2. 再对这个字典用 `["price"]`，得到 12。

方括号写几对，就是往里走几层。每走一层，问自己一句：我手里现在是什么？

这个样子在 HTTP 那一讲见过：JSON 也是花括号、方括号、冒号、逗号，也是从外往里一层层走。那边叫**数组**和**对象**，Python 里叫**列表**和**字典**，形状是一样的。让 Python 把 `orders` 写成 JSON，得到的是：

```json
[{"name": "奶茶", "price": 12, "qty": 2}, {"name": "咖啡", "price": 15, "qty": 1}, {"name": "果汁", "price": 10, "qty": 3}]
```

几乎一字不差。区别在于：`orders` 是程序里的数据，可以直接取值；JSON 是一段**文字**，要先读进来，变成列表和字典，才能取值。（这一段是用 `json.dumps(orders, ensure_ascii=False)` 写出来的。不加后面那个参数，汉字会写成 `\u5976` 这样的编号，意思一样。）

<details class="pause"><summary>停一下：<code>orders[2]["qty"]</code> 是几？<code>orders[3]["name"]</code> 呢？</summary>

第一个是 3。`orders[2]` 从队头往后走 2 步，是果汁那个字典；它的 `"qty"` 是 3。

第二个取不到。位置从 0 数起，三样东西的位置是 0、1、2，没有 3。程序走到这里会停下来报错。报错怎么读，第十一步讲。

</details>

## 第五步：for 循环，一样一样走过去

第 9、10 行是整段代码的核心：

```python
for it in items:
    s = s + it["price"] * it["qty"]
```

`items` 就是那张单子（为什么换了名字，第八步讲）。第 9 行读作：把 `items` 里的东西**一样一样拿出来**，每拿出一样，就叫它 `it`，然后把下面缩进的那一行做一遍。这叫**循环**，做一遍叫一圈。

第 1 圈，`it` 贴到奶茶那个字典上。走第 10 行，先算右边。`*` 是乘号，乘法先做：

1. `it["price"]` 是 12，`it["qty"]` 是 2，乘起来 $12 \times 2 = 24$。
2. `s` 现在是 0（第 8 行贴的），$0 + 24 = 24$。
3. 把名字 `s` 挪到 24 上。

第 10 行后面没有属于循环的代码了，回到第 9 行，拿下一样。第 2 圈、第 3 圈一样算：

<figure class="fig">
<svg viewBox="0 0 480 178" role="img" aria-label="循环三圈，it 依次指向三行，s 依次变成 24、39、69">
<text x="100.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">name</text><text x="162.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">price</text><text x="216.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">qty</text><text x="268.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">这一圈算出的 s</text><rect x="8.0" y="36.0" width="39.3" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="27.6" y="55.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">it</text><line x1="49.3" y1="50.0" x2="58.0" y2="50.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M66.0 50.0 L56.9 54.1 L56.9 45.9 z" style="fill:var(--accent)"/><rect x="70.0" y="32.0" width="60.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="100.0" y="55.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">奶茶</text><rect x="134.0" y="32.0" width="56.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="162.0" y="55.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">12</text><rect x="194.0" y="32.0" width="44.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="216.0" y="55.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">2</text><text x="268" y="56" font-size="18" style="fill:var(--fg)"><tspan style="fill:var(--fg)">0</tspan> + 12 × 2 =</text><text x="398.0" y="56.0" font-size="18" text-anchor="start" font-weight="700" style="fill:var(--warn)">24</text><line x1="396.0" y1="63.0" x2="286.8" y2="90.1" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><path d="M279.0 92.0 L286.9 85.8 L288.8 93.8 z" style="fill:var(--warn)"/><rect x="8.0" y="88.0" width="39.3" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="27.6" y="107.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">it</text><line x1="49.3" y1="102.0" x2="58.0" y2="102.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M66.0 102.0 L56.9 106.1 L56.9 97.9 z" style="fill:var(--accent)"/><rect x="70.0" y="84.0" width="60.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="100.0" y="107.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">咖啡</text><rect x="134.0" y="84.0" width="56.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="162.0" y="107.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">15</text><rect x="194.0" y="84.0" width="44.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="216.0" y="107.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">1</text><text x="268" y="108" font-size="18" style="fill:var(--fg)"><tspan style="fill:var(--warn)">24</tspan> + 15 × 1 =</text><text x="398.0" y="108.0" font-size="18" text-anchor="start" font-weight="700" style="fill:var(--warn)">39</text><line x1="396.0" y1="115.0" x2="286.8" y2="142.1" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><path d="M279.0 144.0 L286.9 137.8 L288.8 145.8 z" style="fill:var(--warn)"/><rect x="8.0" y="140.0" width="39.3" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="27.6" y="159.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">it</text><line x1="49.3" y1="154.0" x2="58.0" y2="154.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M66.0 154.0 L56.9 158.1 L56.9 149.9 z" style="fill:var(--accent)"/><rect x="70.0" y="136.0" width="60.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="100.0" y="159.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">果汁</text><rect x="134.0" y="136.0" width="56.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="162.0" y="159.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">10</text><rect x="194.0" y="136.0" width="44.0" height="36.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="216.0" y="159.8" font-size="16" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">3</text><text x="268" y="160" font-size="18" style="fill:var(--fg)"><tspan style="fill:var(--warn)">39</tspan> + 10 × 3 =</text><text x="398.0" y="160.0" font-size="18" text-anchor="start" font-weight="700" style="fill:var(--warn)">69</text>
</svg>
<figcaption>图 5　<code>it</code> 一圈往下挪一行。橙色箭头：这一圈算出的 s，是下一圈的起点。</figcaption>
</figure>

第 3 圈之后再回到第 9 行，`items` 里没有下一样了，循环结束，接着走第 11 行。这时 `s` 是 69，和手算的总和一样。

`it` 也是随便起的名字，写成 `for x in items` 照样能跑，只要第 10 行也改成 `x`。看到 `for … in …`，中间那个词就是「这一圈手里拿着的东西」。

## 第六步：缩进说明归谁管

怎么知道第 10 行属于循环、第 11 行不属于？看**行首空了多少**。

Python 的规则是：一行以冒号结尾，下面往里缩一层（通常是 4 个空格）的那几行，都归它管；缩进退回来，就管到头了。

第 2–4 行也往里缩了，可是第 1 行结尾是方括号，不是冒号。方括号没关上，一句话就还没完，那里的空格只为好看，不表示归谁管。

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="第 8 到 13 行归函数管，第 10 行归 for 管，第 12 行归 if 管">
<text x="26.0" y="26.0" font-size="14" text-anchor="end" style="fill:var(--muted)">7</text><text x="40.0" y="26.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">def total(items):</text><text x="26.0" y="56.0" font-size="14" text-anchor="end" style="fill:var(--muted)">8</text><text x="73.7" y="56.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = 0</text><text x="26.0" y="86.0" font-size="14" text-anchor="end" style="fill:var(--muted)">9</text><text x="73.7" y="86.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">for it in items:</text><text x="26.0" y="116.0" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><text x="107.4" y="116.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s + it["price"] * it["qty"]</text><text x="26.0" y="146.0" font-size="14" text-anchor="end" style="fill:var(--muted)">11</text><text x="73.7" y="146.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">if s &gt;= 60:</text><text x="26.0" y="176.0" font-size="14" text-anchor="end" style="fill:var(--muted)">12</text><text x="107.4" y="176.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s - 8</text><text x="26.0" y="206.0" font-size="14" text-anchor="end" style="fill:var(--muted)">13</text><text x="73.7" y="206.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">return s</text><rect x="66.7" y="36.0" width="333.3" height="182.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><rect x="101.4" y="96.0" width="290.6" height="28.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><rect x="101.4" y="156.0" width="290.6" height="28.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="408.0" y="56.0" font-size="15" text-anchor="start" style="fill:var(--accent)">total 管</text><text x="408.0" y="115.0" font-size="15" text-anchor="start" style="fill:var(--warn)">for 管</text><text x="408.0" y="175.0" font-size="15" text-anchor="start" style="fill:var(--warn)">if 管</text>
</svg>
<figcaption>图 6　往里缩一层，就归上面带冒号的那一行管。蓝框是函数的一段，两个橙框分别是 for 和 if 的一段。</figcaption>
</figure>

第 10 行缩了两层：先归 `total` 管，再归 `for` 管。第 11 行退回一层，它还在 `total` 里，但已经不在循环里，所以要等三圈全转完才轮到它，而且只走一次。

读一段陌生的代码，先看左边的轮廓，就知道它有几块、谁套着谁。

<details class="pause"><summary>停一下：把第 8 行 <code>s = 0</code> 挪到 <code>for</code> 下面、缩进到循环里，结果会变成多少？</summary>

变成 30。现在每一圈都从 `s = 0` 开始：

- 第 1 圈：$0 + 24 = 24$。
- 第 2 圈：先变回 0，再 $0 + 15 = 15$。
- 第 3 圈：先变回 0，再 $0 + 30 = 30$。

循环结束时 `s` 是 30，只剩最后一样的钱。30 不够 60，不减，打印 30。

同样几行代码，只是挪了位置，结果就错了，而且程序**没有任何报错**。

</details>

## 第七步：if，走哪条路

第 11、12 行：

```python
if s >= 60:
    s = s - 8
```

`>=` 是「大于或等于」，键盘上没有 ≥，就用两个字符拼。`s >= 60` 是一个问题，答案只有两种：成立（`True`）或不成立（`False`）。成立，就做下面缩进的那几行；不成立，就跳过它们。

完整的单子 `s` 是 69，成立，减 8，变成 61。假如只买前两样，$24 + 15 = 39$，不成立，第 12 行一次都不走：

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="同样三行代码，s 是 69 时减 8，s 是 39 时跳过">
<text x="112.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">s 是 69</text><rect x="42.0" y="37.0" width="172.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="52.0" y="58.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">if s &gt;= 60:</text><rect x="42.0" y="89.0" width="172.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="88.1" y="110.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s - 8</text><rect x="42.0" y="141.0" width="172.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="52.0" y="162.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">return s</text><line x1="128.0" y1="70.0" x2="128.0" y2="80.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M128.0 88.0 L123.9 78.9 L132.1 78.9 z" style="fill:var(--warn)"/><line x1="128.0" y1="122.0" x2="128.0" y2="132.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M128.0 140.0 L123.9 130.9 L132.1 130.9 z" style="fill:var(--warn)"/><text x="138.0" y="84.0" font-size="15" text-anchor="start" style="fill:var(--warn)">成立</text><text x="138.0" y="136.0" font-size="15" text-anchor="start" style="fill:var(--warn)">s 变成 61</text><line x1="128.0" y1="174.0" x2="128.0" y2="188.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M128.0 196.0 L123.9 186.9 L132.1 186.9 z" style="fill:var(--ok)"/><text x="128.0" y="215.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">交回 61</text><text x="360.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">s 是 39</text><rect x="290.0" y="37.0" width="172.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="300.0" y="58.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">if s &gt;= 60:</text><rect x="290.0" y="89.0" width="172.0" height="32.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 3"/><text x="336.1" y="110.0" font-size="15" text-anchor="start" style="fill:var(--muted);font-family:var(--mono);white-space:pre">s = s - 8</text><rect x="290.0" y="141.0" width="172.0" height="32.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="300.0" y="162.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">return s</text><line x1="290.0" y1="53.0" x2="270.0" y2="53.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><line x1="270.0" y1="53.0" x2="270.0" y2="157.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><line x1="270.0" y1="157.0" x2="281.0" y2="157.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M289.0 157.0 L279.9 161.1 L279.9 152.9 z" style="fill:var(--warn)"/><text x="386.0" y="84.0" font-size="15" text-anchor="start" style="fill:var(--warn)">不成立</text><text x="386.0" y="136.0" font-size="15" text-anchor="start" style="fill:var(--muted)">跳过</text><line x1="376.0" y1="174.0" x2="376.0" y2="188.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M376.0 196.0 L371.9 186.9 L380.1 186.9 z" style="fill:var(--ok)"/><text x="376.0" y="215.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">交回 39</text>
</svg>
<figcaption>图 7　同样三行代码的两种走法，橙色是程序走的路。左边是完整的单子，右边是只买前两样。</figcaption>
</figure>

常见的比较还有几个：`>`、`<`、`<=`，以及

- `==`：两边相等吗？**两个等号是提问，一个等号是贴名字**，这是最容易看混的一对。
- `!=`：两边不相等吗？

有时 `if` 后面还跟着 `else:`，它下面缩进的几行，是不成立时走的路。夹在中间的 `elif 条件:` 是「否则，如果……」：前面的都不成立，才轮到问它。

## 第八步：函数，起了名字的一段代码

第 7 行：

```python
def total(items):
```

`def` 是 define（定义）的缩写。这一行说：下面缩进的几行合起来是一个**函数**，名字叫 `total`；用的时候要交给它一样东西，在里面管这样东西叫 `items`。圆括号里的 `items` 叫**参数**。

**定义的时候，里面一行都不跑。** 走到第 7 行，Python 只是记住「有个函数叫 `total`」，然后直接跳到第 15 行。

第 15 行才让它跑起来：

```python
print(total(orders))
```

圆括号套着圆括号，从最里面读起：

1. `total(orders)`：函数名后面跟一对圆括号，就是**调用**它。把 `orders` 交给 `total`，于是跳到第 8 行，进入函数。
2. 函数一路走到第 13 行 `return s`。`return` 是**交回**：离开函数，把 61 带回刚才调用它的地方。`total(orders)` 这几个字，现在就相当于 61。
3. `print(61)`：`print` 也是一个函数，Python 自带的，作用是把东西显示在屏幕上。

函数像一间单独的屋子，里面和外面各有各的名字：

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="函数外面有 orders 和 total，函数里面有 items、s、it，两边指着同一张单子">
<rect x="8.0" y="8.0" width="150.0" height="226.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.6"/><rect x="322.0" y="8.0" width="150.0" height="226.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="83.0" y="32.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">外面</text><text x="397.0" y="32.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">total 里面</text><rect x="30.0" y="52.0" width="77.8" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="68.9" y="71.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">orders</text><line x1="109.8" y1="66.0" x2="172.2" y2="80.2" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M180.0 82.0 L170.2 83.9 L172.0 76.0 z" style="fill:var(--accent)"/><rect x="364.0" y="52.0" width="68.2" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="398.1" y="71.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">items</text><line x1="362.0" y1="66.0" x2="307.7" y2="80.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M300.0 82.0 L307.8 75.8 L309.9 83.7 z" style="fill:var(--accent)"/><rect x="184.0" y="56.0" width="112.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="240.0" y="75.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">奶茶 12 2</text><rect x="184.0" y="86.0" width="112.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="240.0" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">咖啡 15 1</text><rect x="184.0" y="116.0" width="112.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="240.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">果汁 10 3</text><text x="240.0" y="168.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">同一张单子</text><rect x="30.0" y="104.0" width="68.2" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="64.1" y="123.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">total</text><rect x="346.0" y="112.0" width="29.6" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="360.8" y="131.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">s</text><line x1="377.6" y1="126.0" x2="394.0" y2="126.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M402.0 126.0 L392.9 130.1 L392.9 121.9 z" style="fill:var(--accent)"/><rect x="406.0" y="109.0" width="46.0" height="34.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="429.0" y="132.1" font-size="17" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">61</text><rect x="346.0" y="156.0" width="39.3" height="28.0" rx="14" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="365.6" y="175.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono);white-space:pre">it</text><line x1="344.0" y1="168.0" x2="306.3" y2="138.9" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M300.0 134.0 L309.7 136.4 L304.7 142.8 z" style="fill:var(--accent)"/><line x1="396.0" y1="206.0" x2="112.0" y2="206.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M104.0 206.0 L113.1 201.9 L113.1 210.1 z" style="fill:var(--ok)"/><text x="240.0" y="226.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">return s：交回 61</text><text x="20.0" y="211.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">print(…)</text>
</svg>
<figcaption>图 8　快要 <code>return</code> 的那一刻。左边是函数外面的名字，右边是函数里面的名字。<code>orders</code> 和 <code>items</code> 是两个名字，指着同一张单子；<code>it</code> 还指着最后一样。绿色是唯一送出来的东西。</figcaption>
</figure>

- 调用的时候，`items` 贴到了 `orders` 贴着的那张单子上。没有复制，是同一张单子有了两个名字。
- `s` 和 `it` 是函数里面的名字，离开函数就没有了。在第 15 行后面加一句 `print(s)`，Python 会说不认识 `s`。

所以读函数只要抓住两头：**交进去什么，交回来什么。** 里面怎么算，用到的时候再看。

<details class="pause"><summary>停一下：把第 13 行 <code>return s</code> 删掉，屏幕上会出现什么？</summary>

`None`。

函数里面照样算，`s` 也照样变成 61，但是没有 `return`，什么都没交回来。Python 用一个特殊的值 `None` 表示「什么都没有」，`print` 就把它显示出来。

在函数里算出来，和把它交回来，是两件事。`print` 和 `return` 也是两件事：一个是给人看，一个是交给调用它的那段代码。

</details>

## 第九步：从头到尾走一遍

所有的零件都齐了。现在当一次电脑：一步走一句话，每走一步，更新一次 `s`。

| 步 | 行 | 做了什么 | 走完后 `s` |
| --- | --- | --- | --- |
| 1 | <span style="white-space:nowrap">1–5</span> | `orders` 贴到整张单子上 |  |
| 2 | 7 | 记下 `total` 这个函数，里面一行都不跑 |  |
| 3 | 15 | 要打印 `total(orders)`，先得算出它，于是进入函数 |  |
| 4 | 8 | `s` 贴到 0 上 | 0 |
| 5 | 9 | `it` 贴到「奶茶」那个字典上 | 0 |
| 6 | 10 | $0 + 12 \times 2 = 24$ | 24 |
| 7 | 9 | `it` 贴到「咖啡」那个字典上 | 24 |
| 8 | 10 | $24 + 15 \times 1 = 39$ | 39 |
| 9 | 9 | `it` 贴到「果汁」那个字典上 | 39 |
| 10 | 10 | $39 + 10 \times 3 = 69$ | 69 |
| 11 | 9 | 没有下一样了，循环结束 | 69 |
| 12 | 11 | 69 够 60，成立 | 69 |
| 13 | 12 | 减 8 | 61 |
| 14 | 13 | 交回 61，离开函数 | 61 |
| 15 | 15 | 拿着 61 回到这里，打印出来 |  |

一共 15 步，程序也正好 15 行，这是碰巧。第 2–5 行和两个空行不单独算步；第 9 行走了 4 次，第 10 行走了 3 次，第 15 行走了 2 次（出发一次，拿着结果回来一次）。只买前两样的话，就是 12 步。

画成一条路，能看出代码**不是从上往下走一遍就完了**：

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="横轴是第几步，纵轴是第几行，折线是程序走过的路">
<text x="26.0" y="29.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1–5</text><text x="36.0" y="29.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">orders = […]</text><line x1="180.0" y1="24.0" x2="474.0" y2="24.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="26.0" y="58.0" font-size="14" text-anchor="end" style="fill:var(--muted)">7</text><text x="36.0" y="58.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">def total</text><line x1="180.0" y1="53.0" x2="474.0" y2="53.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="26.0" y="87.0" font-size="14" text-anchor="end" style="fill:var(--muted)">8</text><text x="36.0" y="87.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = 0</text><line x1="180.0" y1="82.0" x2="474.0" y2="82.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="26.0" y="116.0" font-size="14" text-anchor="end" style="fill:var(--muted)">9</text><text x="36.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">for it in items</text><line x1="180.0" y1="111.0" x2="474.0" y2="111.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="26.0" y="145.0" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><text x="36.0" y="145.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s + …</text><line x1="180.0" y1="140.0" x2="474.0" y2="140.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="26.0" y="174.0" font-size="14" text-anchor="end" style="fill:var(--muted)">11</text><text x="36.0" y="174.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">if s &gt;= 60</text><line x1="180.0" y1="169.0" x2="474.0" y2="169.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="26.0" y="203.0" font-size="14" text-anchor="end" style="fill:var(--muted)">12</text><text x="36.0" y="203.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s - 8</text><line x1="180.0" y1="198.0" x2="474.0" y2="198.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="26.0" y="232.0" font-size="14" text-anchor="end" style="fill:var(--muted)">13</text><text x="36.0" y="232.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">return s</text><line x1="180.0" y1="227.0" x2="474.0" y2="227.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="26.0" y="261.0" font-size="14" text-anchor="end" style="fill:var(--muted)">15</text><text x="36.0" y="261.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">print(…)</text><line x1="180.0" y1="256.0" x2="474.0" y2="256.0" style="stroke:var(--line);stroke-width:1;fill:none"/><polyline points="188.0,24 207.9,53 227.8,256 247.7,82 267.6,111 287.5,140 307.4,111 327.3,140 347.2,111 367.1,140 387.0,111 406.9,169 426.8,198 446.7,227 466.6,256" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><circle cx="188.0" cy="24" r="5" style="fill:var(--warn)"/><text x="188.0" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1</text><circle cx="207.9" cy="53" r="5" style="fill:var(--warn)"/><text x="207.9" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2</text><circle cx="227.8" cy="256" r="5" style="fill:var(--warn)"/><text x="227.8" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3</text><circle cx="247.7" cy="82" r="5" style="fill:var(--warn)"/><text x="247.7" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">4</text><circle cx="267.6" cy="111" r="5" style="fill:var(--warn)"/><text x="267.6" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><circle cx="287.5" cy="140" r="5" style="fill:var(--warn)"/><text x="287.5" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">6</text><text x="287.5" y="160.0" font-size="14" text-anchor="middle" font-weight="700" style="fill:var(--fg)">24</text><circle cx="307.4" cy="111" r="5" style="fill:var(--warn)"/><text x="307.4" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">7</text><circle cx="327.3" cy="140" r="5" style="fill:var(--warn)"/><text x="327.3" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">8</text><text x="327.3" y="160.0" font-size="14" text-anchor="middle" font-weight="700" style="fill:var(--fg)">39</text><circle cx="347.2" cy="111" r="5" style="fill:var(--warn)"/><text x="347.2" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">9</text><circle cx="367.1" cy="140" r="5" style="fill:var(--warn)"/><text x="367.1" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10</text><text x="367.1" y="160.0" font-size="14" text-anchor="middle" font-weight="700" style="fill:var(--fg)">69</text><circle cx="387.0" cy="111" r="5" style="fill:var(--warn)"/><text x="387.0" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">11</text><circle cx="406.9" cy="169" r="5" style="fill:var(--warn)"/><text x="406.9" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">12</text><circle cx="426.8" cy="198" r="5" style="fill:var(--warn)"/><text x="426.8" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">13</text><text x="419.8" y="217.0" font-size="14" text-anchor="end" font-weight="700" style="fill:var(--fg)">61</text><circle cx="446.7" cy="227" r="5" style="fill:var(--warn)"/><text x="446.7" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">14</text><circle cx="466.6" cy="256" r="5" style="fill:var(--warn)"/><text x="466.6" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">15</text><text x="36.0" y="282.0" font-size="13" text-anchor="start" style="fill:var(--muted)">第几步</text>
</svg>
<figcaption>图 9　横着看是第几步，竖着看是第几行，橙线是程序走过的路。线旁边的 24、39、69、61 是走完那一步之后的 <code>s</code>。</figcaption>
</figure>

三个地方值得看：第 3 步到第 4 步，从最后一行跳回上面，这是调用函数；第 5–11 步在两行之间来回，这是循环；第 14 步到第 15 步，带着结果回到出发的地方，这是 `return`。

读代码靠的就是这张「步、行、变量」的表。以后遇到看不懂的一段，拿一个小例子，照样填一张。

## 第十步：while True 和 break，不知道要转几圈

`for` 循环转几圈，看单子上有几样就知道。有些事事先说不准要做几遍，比如：现在有 39 元了，再加几份 10 元的果汁，才够 60？

```
 1  s = 39
 2  n = 0
 3  while True:
 4      if s >= 60:
 5          break
 6      s = s + 10
 7      n = n + 1
 8  print(n, s)
```

`while` 是「只要……就一直」，后面跟一个条件。《程序与进程》那一讲的 `while n < 3:`，条件写在这里，n 到了 3 就停。这一次条件直接写成了 `True`，永远成立，所以这个循环自己不会停。能让它停的只有第 5 行的 `break`：**立刻跳出循环**。

逐圈走：

<figure class="fig">
<svg viewBox="0 0 480 228" role="img" aria-label="每圈开头检查 s，39、49、59 都不够 60，69 够了就跳出">
<line x1="56.0" y1="176.0" x2="470.0" y2="176.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="74.0" y="101.9" width="52.0" height="74.1" rx="3" style="fill:var(--accent)"/><text x="100.0" y="144.9" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--paper)">39</text><text x="100.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 1 圈</text><text x="100.0" y="219.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">不够，加 10</text><rect x="174.0" y="82.9" width="52.0" height="93.1" rx="3" style="fill:var(--accent)"/><text x="200.0" y="135.4" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--paper)">49</text><text x="200.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 2 圈</text><text x="200.0" y="219.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">不够，加 10</text><rect x="274.0" y="63.9" width="52.0" height="112.1" rx="3" style="fill:var(--accent)"/><text x="300.0" y="126.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--paper)">59</text><text x="300.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 3 圈</text><text x="300.0" y="219.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">不够，加 10</text><rect x="374.0" y="44.9" width="52.0" height="131.1" rx="3" style="fill:var(--warn)"/><text x="400.0" y="116.5" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--paper)">69</text><text x="400.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 4 圈</text><text x="400.0" y="219.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">break</text><line x1="56.0" y1="62.0" x2="470.0" y2="62.0" style="stroke:var(--fg);stroke-width:1.5;stroke-dasharray:5 4;fill:none"/><text x="50.0" y="67.0" font-size="16" text-anchor="end" style="fill:var(--fg)">60</text><text x="50.0" y="181.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text>
</svg>
<figcaption>图 10　每一圈走到 <code>if</code> 时 s 是多少，虚线是 60。前三圈不够，第 4 圈够了，跳出循环。</figcaption>
</figure>

第 4 圈走到第 4 行，`s` 是 69，够了，`break`，直接跳到第 8 行。`n` 数着加了几份，加了 3 次。`print(n, s)` 打印两个值：

```
$ python3 add.py
3 69
```

看到 `while True`，马上做一件事：**找 `break`，再看它外面那个 `if`。** 那就是循环停下来的条件。如果循环写在函数里，也找一找 `return`：离开了函数，循环自然也停了。

<details class="pause"><summary>停一下：如果第 6 行写成了 <code>s + 10</code>，忘了前面的 <code>s =</code>，会怎样？</summary>

永远停不下来。第 6 行照样算出 49，但没有名字贴上去，算完就丢了。`s` 一直是 39，第 4 行永远不成立，`break` 一次都走不到。

程序不会报错，只是一直没有反应。这就是《程序与进程》那一讲说的**死循环**。在命令行里按 `Ctrl+C` 可以把它停掉。

</details>

## 第十一步：报错从最后一行往上读

把第 10 行的 `"price"` 错写成 `"prise"`，再运行：

```
$ python3 order.py
Traceback (most recent call last):
  File "/home/your-name/order.py", line 15, in <module>
    print(total(orders))
          ~~~~~^^^^^^^^
  File "/home/your-name/order.py", line 10, in total
    s = s + it["prise"] * it["qty"]
            ~~^^^^^^^^^
KeyError: 'prise'
```

（这是 Python 3.15 的真实输出，只把文件夹的名字换过。3.11 之前的版本没有 `~~^^` 那几行，读法一样。）

一大片英文，不要从头看。**最后一行最重要，从它往上读。**

<figure class="fig">
<svg viewBox="0 0 480 205" role="img" aria-label="报错分三段，从最后一行往上读">
<rect x="32.0" y="8.0" width="330.0" height="64.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="42.0" y="32.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">File "order.py", <tspan style="fill:var(--accent)">line 15</tspan>, in &lt;module&gt;</text><text x="58.9" y="57.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">print(total(orders))</text><text x="372.0" y="46.0" font-size="15" text-anchor="start" style="fill:var(--fg)">③ 谁叫它来的</text><rect x="32.0" y="82.0" width="330.0" height="64.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="42.0" y="106.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">File "order.py", <tspan style="fill:var(--warn)">line 10</tspan>, in total</text><text x="58.9" y="131.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s + it[<tspan style="fill:var(--warn)">"prise"</tspan>] * it["qty"]</text><text x="372.0" y="120.0" font-size="15" text-anchor="start" style="fill:var(--fg)">② 停在哪一行</text><rect x="32.0" y="156.0" width="330.0" height="39.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.4"/><text x="42.0" y="180.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre"><tspan style="fill:var(--warn)">KeyError</tspan>: 'prise'</text><text x="372.0" y="181.5" font-size="15" text-anchor="start" style="fill:var(--warn)">① 出了什么错</text><line x1="17.0" y1="191.0" x2="17.0" y2="22.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M17.0 14.0 L21.1 23.1 L12.9 23.1 z" style="fill:var(--warn)"/>
</svg>
<figcaption>图 11　报错从下往上读（左边的箭头）。① 先看出了什么错，② 再看停在哪一行，③ 需要时再看是谁调用了它。</figcaption>
</figure>

① **出了什么错。** `KeyError: 'prise'`。冒号左边是错的种类：key 就是第三步说的键，按键取值时，字典里没有它。冒号右边是细节：它找的是 `prise`。

② **停在哪一行。** 往上看，`line 10, in total`：第 10 行，在函数 `total` 里。下面把那一行抄了一遍，`~~^^` 还标出了是哪一截。

③ **谁叫它来的。** 再往上，`line 15, in <module>`：是第 15 行调用了 `total`。`<module>` 指函数外面。函数一层套一层时，这里会有好几组，一层一组。

只看①和②，往往就够了：去第 10 行，看 `prise`，拼错了。

再看几种常见的。都是同一份代码，每次只改坏一处：

| 最后一行 | 在说什么 |
| --- | --- |
| `IndexError: list index out of range` | 第 15 行写成了 `orders[3]["name"]`。位置（index）超出了队伍：只有 3 样，最后一个位置是 2 |
| `NameError: name 'item' is not defined. Did you mean: 'items'?` | 第 9 行写成了 `in item`。不认识 `item` 这个名字（name），还猜你想写的是 `items` |
| `TypeError: unsupported operand type(s) for +: 'int' and 'str'` | 第 3 行的 `15` 写成了 `"15"`。种类（type）不对：整数（`int`）和文字（`str`）不能相加 |
| `IndentationError: expected an indented block after 'for' statement on line 9` | 第 10 行少缩了一层。第 9 行的 `for` 下面，应该有缩进（indent）的一行 |

最后一种和别的不同。缩进错了，Python 连这份文件都读不通，所以**一行都没跑**就报错了；其余几种都是跑到一半才停下的。

第三种藏着一个坑：写错的是第 3 行，报错却指着第 10 行。跟着走一遍就明白了。第 2 圈走到第 10 行，先算乘法 `"15" * 1`。文字乘一个数，意思是重复几遍，重复 1 遍还是 `"15"`，不算错。接着算 `24 + "15"`，数和文字相加，这才停下。**报错的那一行，是发现问题的地方，不一定是该改的地方。**

<details class="pause"><summary>停一下：第 10 行没写错，而是单子第 3 行的 <code>"price"</code> 写成了 <code>"prise"</code>。报错的最后一行会是什么？停在第几行？</summary>

最后一行是 `KeyError: 'price'`，仍然停在第 10 行。

第 1 圈奶茶没问题。第 2 圈轮到咖啡，第 10 行去找 `"price"`，咖啡那个字典里没有，于是报错。注意引号里的字：它报的是代码**要找的**名字 `price`，拼得好好的，那就说明第 10 行没错，是数据里缺了这一栏，该去查单子。

</details>

### 把错接住

程序一报错就整个停下来。有时不希望这样，可以事先说好「万一出这种错，就改做这个」。把第 15 行换成这四行：

```
15  try:
16      print(total(orders))
17  except KeyError as e:
18      print("单子里少了一栏：", e)
```

读法和 `if` 类似，也是看缩进：先试（`try`）第 16 行；如果中途出了 `KeyError`，就不往下走了，跳到第 17 行（`except` 是「例外」），给这个错误起名叫 `e`，然后做第 18 行。还是那个写错的 `prise`，现在运行得到：

```
单子里少了一栏： 'prise'
```

没有一大片英文，程序也没有崩。不过它只接 `KeyError` 这一种，换成别的错，比如上面的 `TypeError`，程序照样停下报错。

程序员管这类错误叫**异常**，管这种写法叫**把异常接住**。Agent Loop 那一讲会用到这句话：工具出了错，要接住，把错误当成结果告诉模型。

## 第十二步：同一段程序换成 JavaScript

网页里跑的代码是另一种语言，叫 JavaScript。HTTP 那一讲里那段 `fetch` 代码就是用它写的，后面讲 Cloudflare、AI 写代码、流式输出时还会见到。把 `order.py` 照原样翻译过去，就是 `order.js`：

```
 1  const orders = [
 2    { name: "奶茶", price: 12, qty: 2 },
 3    { name: "咖啡", price: 15, qty: 1 },
 4    { name: "果汁", price: 10, qty: 3 },
 5  ];
 6
 7  function total(items) {
 8    let s = 0;
 9    for (const it of items) {
10      s = s + it.price * it.qty;
11    }
12    if (s >= 60) {
13      s = s - 8;
14    }
15    return s;
16  }
17
18  console.log(total(orders));
```

在命令行里运行 JavaScript 用 Node.js：

```
$ node order.js
61
```

也是 61。先看最大的一处不同，归谁管的写法：

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="同一个循环，Python 用缩进，JavaScript 用花括号">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">Python：缩进说明归谁管</text><rect x="16.0" y="62.0" width="36.1" height="24.0" rx="2" style="fill:var(--accent-soft)"/><text x="16.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">for it in items<tspan style="fill:var(--warn)">:</tspan></text><text x="52.1" y="80.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s + it["price"] * it["qty"]</text><text x="8.0" y="124.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">JavaScript：花括号说明归谁管</text><text x="16.0" y="152.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">for (const it of items) <tspan style="fill:var(--warn)">{</tspan></text><text x="34.1" y="182.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">s = s + it.price * it.qty;</text><text x="16.0" y="212.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre"><tspan style="fill:var(--warn)">}</tspan></text>
</svg>
<figcaption>图 12　同一个循环的两种写法。Python 看蓝色的缩进，JavaScript 看橙色的一对花括号。</figcaption>
</figure>

JavaScript 里也有缩进，但那只是给人看的，电脑只认花括号。其余的一条条对照：

| Python | JavaScript |
| --- | --- |
| `s = 0` | `let s = 0;` |
| `for it in items:` | `for (const it of items) {` |
| `if s >= 60:` | `if (s >= 60) {` |
| `def total(items):` | `function total(items) {` |
| `it["price"]` | `it.price` |
| `prices.append(8)` | `prices.push(8)` |
| `len(prices)` | `prices.length` |
| `print(s)` | `console.log(s)` |
| `==`、`!=` | `===`、`!==` |
| `True`、`False`、`None` | `true`、`false`、`null` |
| `# 注释` | `// 注释` |

第一次给值起名，前面要写 `let` 或 `const`。写 `let`，这个名字以后还会挪，比如 `s`；写 `const`，不许再挪，比如 `orders`。第 9 行的 `const it` 并不矛盾：JavaScript 每转一圈都新起一个 `it`，不是把上一圈的挪过来。每句话结尾的分号，跳过不看就行。

表里最后一行是**注释**：`#` 或 `//` 后面的字写给人看，电脑会跳过。

还有一处看不见的不同。同样把 `price` 写成 `prise`，JavaScript 会怎样？

```
$ node order.js
NaN
```

没有报错。取一个字典里没有的键，JavaScript 不停下，而是给你一个 `undefined`（没有定义）。`undefined` 乘 2 算不出数，得到 `NaN`（Not a Number，「不是一个数」）；0 加 `NaN` 还是 `NaN`；`NaN >= 60` 不成立，不减，最后把 `NaN` 交了回来。

Python 在出错的那一行就停下，JavaScript 这一次一声不吭，走完了全程。在网页上看到 `NaN` 或 `undefined`，先想是不是取了一个不存在的键。（变量名写错是另一回事，JavaScript 也会当场停下，报 `ReferenceError`。）

## 毕业题：读一段真的 Agent

下面这段一字不差，来自后面的《Agent Loop》那一讲。先别管它为什么叫 Agent，只当成一段普通的代码来读：

```
 1  messages = [{"role": "user", "content": "北京和上海现在哪个更热？"}]    # ①
 2
 3  while True:
 4      out = client.messages.create(    # ②
 5          model="claude-sonnet-5-6", max_tokens=1024,
 6          tools=TOOLS, messages=messages)
 7      messages.append({"role": "assistant", "content": out.content})    # ③
 8      if out.stop_reason != "tool_use":    # ④
 9          break
10      results = []
11      for block in out.content:    # ⑤
12          if block.type == "tool_use":
13              text = run_tool(block.name, block.input)
14              results.append({"type": "tool_result",
15                              "tool_use_id": block.id, "content": text})
16      messages.append({"role": "user", "content": results})    # ⑥
17
18  print(out.content[-1].text)
```

每个 `#` 后面是注释，①到⑥是那一讲逐行讲解时用的序号，这里不用管。

有几个写法稍微新一点，都是前面学过的东西拼起来的：

- **点后面没有圆括号**，比如第 8 行 `out.stop_reason`：`out` 的 `stop_reason`，取它身上带着的一个值，和字典按名字取值是一个意思。
- **圆括号里写「名字=值」**，比如第 5 行 `max_tokens=1024`：交给函数的东西多了，就标明每一样是给哪个参数的。第 6 行的 `messages=messages` 也一样：左边是参数的名字，右边是第 1 行那个列表，只是碰巧同名。
- **一句话占好几行**，比如第 4–6 行：圆括号没关上之前，换行不算结束。第 14–15 行也是一句话。
- **方括号里什么都没有**，第 10 行 `results = []`：一个空列表，等着往里 `append`。
- **字典里再装列表**，比如第 16 行：追加一个字典，它的 `"content"` 那一栏是整个 `results` 列表。

`messages` 和 `orders` 是同一种形状，列表里装字典，只是栏目换了：`"role"` 记着这一条从谁那边来，`"assistant"` 是模型，`"user"` 是模型以外的一边，用户的问题和程序查到的结果都算；`"content"` 是内容。

还缺两样东西的说明：`client.messages.create(…)` 是问一次模型，交回来的叫 `out`，它的 `content` 是一个列表，装着回复里的每一段（`client.messages` 是 `client` 自己带的东西，和第 1 行的 `messages` 不是一回事）；`run_tool(…)` 是另外写好的函数，会真的去查天气。按第八步的办法，知道交进去什么、交回来什么就够了。

现在回答三个问题。先自己在代码里找，再往下看。

**问题一：哪一行让它停下来？** 第 3 行是 `while True`，自己不会停，去找 `break`，在第 9 行。它归第 8 行的 `if` 管：`out.stop_reason` 不等于 `"tool_use"` 的时候停。意思是模型这一次没有要求用工具。

**问题二：哪一行在用工具？** 第 13 行，`run_tool(block.name, block.input)`。它外面套了三层：`while` 里的 `for`，`for` 里的 `if`。`for block in out.content` 把模型回复里的每一段拿出来看，`if` 只挑出种类是 `"tool_use"` 的那些。查到的结果叫 `text`，第 14–15 行把它装进一个字典，接到 `results` 的队尾；`block.id` 是这一次请求的编号，照抄进去。

**问题三：`messages` 每转一圈多几条？** 找所有的 `messages.append`，在第 7 行和第 16 行。第 7 行每圈都会走到。第 16 行在 `break` 下面，只有没停下来的那几圈才走得到。所以没停的一圈多 2 条，最后一圈只多 1 条。

拿「北京和上海现在哪个更热？」走一遍（这里的模型是一个假的替身，每次查一个城市，两个都查到了就回答）：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="messages 从 1 条变成 3 条、5 条、6 条">
<rect x="12.0" y="56.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:2.2"/><text x="63.0" y="74.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">问题</text><text x="63.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">开始</text><text x="63.0" y="42.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1 条</text><rect x="130.0" y="56.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="181.0" y="74.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">问题</text><rect x="130.0" y="87.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="181.0" y="105.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">模型回复</text><rect x="130.0" y="118.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="181.0" y="136.5" font-size="14" text-anchor="middle" style="fill:var(--ok)">工具结果</text><text x="181.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 1 圈后</text><text x="181.0" y="42.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3 条</text><rect x="248.0" y="56.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="299.0" y="74.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">问题</text><rect x="248.0" y="87.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="299.0" y="105.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">模型回复</text><rect x="248.0" y="118.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="299.0" y="136.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">工具结果</text><rect x="248.0" y="149.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="299.0" y="167.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">模型回复</text><rect x="248.0" y="180.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="299.0" y="198.5" font-size="14" text-anchor="middle" style="fill:var(--ok)">工具结果</text><text x="299.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 2 圈后</text><text x="299.0" y="42.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">5 条</text><rect x="366.0" y="56.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="417.0" y="74.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">问题</text><rect x="366.0" y="87.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="417.0" y="105.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">模型回复</text><rect x="366.0" y="118.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="417.0" y="136.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">工具结果</text><rect x="366.0" y="149.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="417.0" y="167.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">模型回复</text><rect x="366.0" y="180.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="417.0" y="198.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">工具结果</text><rect x="366.0" y="211.0" width="102.0" height="26.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="417.0" y="229.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">模型回复</text><text x="417.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 3 圈后</text><text x="417.0" y="42.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">6 条</text>
</svg>
<figcaption>图 13　messages 里有几条，从上往下排，新的接在最下面。彩色的是这一圈新加的：蓝色是模型的回复，绿色是工具的结果。最后一圈只加了一条。</figcaption>
</figure>

最后第 18 行打印 `out.content` 的最后一段文字：

```
上海更热：上海 24 ℃，北京 19 ℃，高 5 ℃。
```

<details class="pause"><summary>停一下：如果用户问的是「水的沸点是多少？」，模型不需要工具，<code>messages</code> 最后有几条？第 13 行走了几次？</summary>

2 条，0 次。

第 1 圈走到第 7 行，追加模型的回复，从 1 条变成 2 条。走到第 8 行，`stop_reason` 不是 `"tool_use"`，成立，`break`。第 10–16 行一次都没走到。

</details>

为什么这样一个循环就算得上 Agent，是《Agent Loop》那一讲的内容。到那时，读代码这一关你已经过了。

## 拿到一段没见过的代码，从哪里读起

1. **先找真正在跑的那几行。** `def` 开头的整块先跳过，只记名字。去看没有缩进的那几行，常常在文件最后面，像我们的第 15 行。
2. **看数据长什么样。** 最外层是列表还是字典，里面又是什么，画成一张表。
3. **钻进你关心的那个函数。** 先看交进去什么、`return` 什么，再看中间。
4. **拿一个小例子填变量表。** 两三样数据就够，不用拿真实的几万行。
5. **拿不准，就让程序自己说。** 在第 10 行下面加一行 `print(s)`，对齐第 10 行的缩进，再运行，每一圈的 `s` 都会打印出来：

```
24
39
69
61
```

前三个是三圈里的 `s`，最后一个是结果，和变量表对得上。

后面的讲里还会零星碰到几种记号，不用背，见到了回来查：

| 见到 | 意思 |
| --- | --- |
| `s += 10` | `s = s + 10` 的简写 |
| `import json` | 把别人写好的一套功能拿来用，之后就能写 `json.dumps(…)` |
| `f"没有叫 {name} 的工具"` | 引号前有 `f`：花括号里的名字换成它的值，得到「没有叫 get_time 的工具」 |
| `{"city": "北京", **w}` | 两个星号：把字典 `w` 里的每一栏都倒进来 |
| `[it["name"] for it in orders if it["qty"] > 1]` | 循环写在一行里，结果直接装成列表，得到 `['奶茶', '果汁']` |
| `def f(city: str)` | 冒号后面是说明「这里该交文字」，读的时候可以跳过 |
| `@tool`（写在 `def` 上一行） | 给下面这个函数登记一个用途，函数本身照常读 |
| `(list) => …`（JavaScript） | 没有起名字的函数：箭头左边是交进去的，右边是要做的事 |
| `await`（在函数调用前面） | 等这件事做完再往下走，常用在要等网络的地方 |

## 实验里讲了什么

1. **一行一行走**：小解释器真的在跑这 15 行，变量表跟着变；价格、数量、满减规则都能改，看步数和结果怎么变。
2. **取值练习**：点一个格子看它怎么写，或者自己写一个取值的式子，看它落在哪一格；写错了会报错，种类和真的 Python 一样。
3. **只改一处**：五种改动，先猜会打印什么再运行。其中三种在原来的单子上看不出任何区别，换一张单子才露馅。
4. **读报错**：五份真实的报错，逐行点开看它指着代码的哪里，再判断真正该改的是哪一行。
5. **Python 和 JavaScript 对照**：点任意一行，看另一种语言里对应的是哪一行；再把两边改坏同一处，比较它们的反应。
6. **读真的 Agent Loop**：换不同的问题单步走，看 `messages` 每一圈多了哪几条，并在代码里点出上面三个问题的答案。

## 和前后两讲的关系

上一讲的 `git diff` 会告诉你哪几行多了一个加号、哪几行多了一个减号，这一讲教的是那几行本身在说什么。两样合起来，才能判断一处改动该不该收下。让 AI 动手改代码，是《AI 写代码是怎么回事》那一讲的事。

这一讲的单子是直接写在代码里的。程序运行时往 `orders` 里再 `append` 一样，程序一结束，那一样就没了。而且真实的店里有成千上万张单子，还有很多人同时在改。这些数据该放在哪里、怎么很快找到其中一条，是下一讲《数据库》的内容。你会发现，它的核心也是一张「每一行一样东西、每一栏一个名字」的表。

## 延伸阅读

- [Python 官方教程](https://docs.python.org/zh-cn/3/tutorial/index.html)：想从「会读」走到「会写」，从这里开始。第 8 章专门讲错误和异常。
- [MDN 的 JavaScript 指南](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Guide)：JavaScript 每种写法的查阅手册。
- [What is a stack trace, and how can I use it to debug my application errors?](https://stackoverflow.com/questions/3988788/what-is-a-stack-trace-and-how-can-i-use-it-to-debug-my-application-errors)：Stack Overflow 上关于「怎么读报错」的经典问答，例子是 Java，读法相通。
- [From Prompting to Verification: How Experience Shapes Vibe Coding Practices](https://arxiv.org/abs/2605.24521)：开头那份 162 人问卷的出处。
