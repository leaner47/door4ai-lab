---
title: "AI 怎么浏览网页、操作电脑：眼睛、手和权限"
description: "模型没有碰过网页，它只会写便条。用一个模拟商城和一个任务「搜索耳机」从头走到尾：同一个页面用页面文字、元素清单、截图三种看法各交给模型什么、要多少 token；同一个动作按编号、按截图坐标、运行 JavaScript 各怎么做，截图坐标怎么一步步换算回页面；页面一变，哪种做法会失灵；再看权限怎么一层层拦，网页里藏着的指令为什么难防。五个可交互实验。"
pubDate: 2026-10-19
updatedDate: 2026-12-28
tags: ["Agent", "Computer Use", "浏览器", "提示注入", "Harness"]
lab: /labs/browser-computer-use/
series: ai-mastery
order: 122
---

<!-- 本文由 labs-src/browser-computer-use/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

AI 打开网页、点按钮、操作电脑，用的还是工具调用那一套：模型写一张便条，比如「在 e10 里输入耳机」或者「点 (966, 30)」，外面的程序替它去做，再把页面变成什么样交回来。模型自己没有碰过网页。

所以要弄懂它，只要弄懂外面那层程序的三件事：

1. **眼睛**：程序把页面变成什么交给模型看。
2. **手**：模型写下的便条，怎么落到页面上。
3. **权限**：哪些动作要先拦一下。

## 一个页面，一个任务

整讲只用一个网页：一个模拟的商城，宽 1280、高 800 像素（px）。用户说：**「在这个商城里搜索耳机，告诉我有哪几款、各多少钱。」**

<figure class="fig">
<svg viewBox="0 0 480 370" role="img" aria-label="1280 乘 800 的模拟商城页面，标出搜索框和搜索按钮的中心坐标">
<rect x="16.0" y="62.0" width="448.0" height="280.0" rx="0" style="fill:var(--paper)"/><rect x="16.0" y="62.0" width="448.0" height="280.0" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="16.0" y="62.0" width="448.0" height="26.6" rx="0" style="fill:var(--line)"/><rect x="312.8" y="68.3" width="112.0" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="312.8" y="68.3" width="112.0" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="427.6" y="68.3" width="22.4" height="14.0" rx="1.5" style="fill:var(--muted)"/><rect x="30.0" y="111.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.2" y="116.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="121.3" y="174.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><text x="35.2" y="180.6" font-size="13" text-anchor="start" style="fill:var(--fg)">降噪耳机 Pro</text><text x="35.2" y="194.6" font-size="13" text-anchor="start" style="fill:var(--muted)">¥899</text><rect x="172.8" y="111.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="116.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="264.1" y="174.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><text x="178.0" y="180.6" font-size="13" text-anchor="start" style="fill:var(--fg)">机械键盘 K8</text><text x="178.0" y="194.6" font-size="13" text-anchor="start" style="fill:var(--muted)">¥459</text><rect x="315.6" y="111.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="320.8" y="116.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="406.9" y="174.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><text x="320.8" y="180.6" font-size="13" text-anchor="start" style="fill:var(--fg)">头戴耳机 Max</text><text x="320.8" y="194.6" font-size="13" text-anchor="start" style="fill:var(--muted)">¥1299</text><rect x="30.0" y="206.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.2" y="212.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="121.3" y="269.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><text x="35.2" y="275.9" font-size="13" text-anchor="start" style="fill:var(--fg)">无线鼠标 M3</text><text x="35.2" y="289.9" font-size="13" text-anchor="start" style="fill:var(--muted)">¥199</text><rect x="172.8" y="206.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="212.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="264.1" y="269.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><text x="178.0" y="275.9" font-size="13" text-anchor="start" style="fill:var(--fg)">27 英寸显示器</text><text x="178.0" y="289.9" font-size="13" text-anchor="start" style="fill:var(--muted)">¥1699</text><rect x="315.6" y="206.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="320.8" y="212.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="406.9" y="269.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><text x="320.8" y="275.9" font-size="13" text-anchor="start" style="fill:var(--fg)">充电宝 M5</text><text x="320.8" y="289.9" font-size="13" text-anchor="start" style="fill:var(--muted)">¥159</text><text x="16.0" y="54.0" font-size="14" text-anchor="start" style="fill:var(--muted)">(0, 0)</text><circle cx="368.8" cy="75.3" r="5" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="368.8" cy="75.3" r="5" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><circle cx="368.8" cy="75.3" r="1.6" style="fill:var(--accent)"/><circle cx="438.8" cy="75.3" r="5" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="438.8" cy="75.3" r="5" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><circle cx="438.8" cy="75.3" r="1.6" style="fill:var(--accent)"/><text x="464.0" y="20.0" font-size="15" text-anchor="end" style="fill:var(--accent)">搜索按钮 (1208, 38)</text><line x1="438.8" y1="69.3" x2="438.8" y2="26.0" style="stroke:var(--accent);stroke-width:1.3;fill:none"/><text x="354.8" y="50.0" font-size="15" text-anchor="end" style="fill:var(--accent)">搜索框 (1008, 38)</text><path d="M358.8 45 H368.8 V69.3" style="stroke:var(--accent);stroke-width:1.3;fill:none"/><text x="16.0" y="362.0" font-size="14" text-anchor="start" style="fill:var(--muted)">往右是 <tspan font-style="italic">x</tspan>，到 1280</text><text x="464.0" y="362.0" font-size="14" text-anchor="end" style="fill:var(--muted)">往下是 <tspan font-style="italic">y</tspan>，到 800</text>
</svg>
<figcaption>图 1　模拟商城的线框图。实心的小块是按钮。两个蓝圈是后面一直要用的两个点：搜索框的中心和搜索按钮的中心。</figcaption>
</figure>

页面上的位置用两个数表示：$(x, y)$，从左上角数起，$x$ 是往右多少 px，$y$ 是往下多少 px。搜索框的中心在 $(1008,\ 38)$，搜索按钮的中心在 $(1208,\ 38)$。

换成人来做，就是四步：看一眼页面，在搜索框里打字，点搜索，再看一眼结果。换成 Agent，还是这四步，只是看和动都要经过程序：

- **模型**写便条，决定下一步看什么、动哪里。
- **程序**（harness）照便条去做，把结果交回来。
- **浏览器**是一个真的 Chrome，由程序操控，页面就开在里面。

操控浏览器的工具不用自己写。MCP 那一讲正好用上：微软的 Playwright MCP 就是一个现成的 server，连上它，模型的工具清单里就多出 25 个工具，比如 `browser_snapshot`（读元素清单）、`browser_type`（打字）、`browser_click`（点击）。

下面凡是浏览器带回来的内容，都是把这个商城交给真的 Playwright MCP（1.64.1 版）跑出来的原文，只把网址和文件名换成了短的。MCP 那一讲说过，host 会给工具名加上 server 的前缀，这里也省掉了。模型那一侧的便条是按规则事先写好的，没有调用真的模型。

## 眼睛（一）：页面文字

最省事的看法，是把页面上显示的字全取出来。浏览器自带这个功能，一行代码就够：`document.body.innerText`（用 `browser_evaluate` 这个工具执行，后面会讲）。工具带回来的是一整行，换行写成 `\n`；为了好读，这里按行排开，空行去掉：

```
好物商城
首页 数码 家电 我的订单
搜索
今日推荐
降噪耳机 Pro
¥899
加入购物车
机械键盘 K8
¥459
加入购物车
头戴耳机 Max
¥1299
加入购物车
无线鼠标 M3
¥199
加入购物车
27 英寸显示器
¥1699
加入购物车
充电宝 M5
¥159
加入购物车
用户评论
「降噪效果不错，地铁上基本听不到报站。」
```

一共 117 个 token（用 Token 那一讲的 o200k 分词器数；换一家模型数字会变，量级不变）。

拿它来做「搜索耳机」，够不够？

- **有哪些商品、多少钱**：读得出来。
- **在哪里打字**：看第 3 行，只有「搜索」两个字，那是按钮。搜索框没有了，因为框里那行灰色的「搜索商品」只是提示，不算页面上的文字。
- **怎么点**：没法指。六个「加入购物车」一模一样，也没有任何东西能让模型说「就是这一个」。

<figure class="fig">
<svg viewBox="0 0 480 322" role="img" aria-label="页面文字只取到页面上显示的字，搜索框和图片都没有">
<rect x="16.0" y="10.0" width="448.0" height="280.0" rx="0" style="fill:var(--paper)"/><rect x="16.0" y="10.0" width="448.0" height="280.0" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="16.0" y="10.0" width="448.0" height="26.6" rx="0" style="fill:var(--line)"/><rect x="312.8" y="16.3" width="112.0" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="312.8" y="16.3" width="112.0" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="427.6" y="16.3" width="22.4" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="427.6" y="16.3" width="22.4" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="30.0" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.2" y="64.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="121.3" y="122.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="121.3" y="122.7" width="37.8" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="172.8" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="64.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="264.1" y="122.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="264.1" y="122.7" width="37.8" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="315.6" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="320.8" y="64.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="406.9" y="122.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="406.9" y="122.7" width="37.8" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="30.0" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.2" y="160.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="121.3" y="217.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="121.3" y="217.9" width="37.8" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="172.8" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="160.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="264.1" y="217.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="264.1" y="217.9" width="37.8" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="315.6" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="320.8" y="160.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="406.9" y="217.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="406.9" y="217.9" width="37.8" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="30.0" y="19.6" width="33.6" height="7.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="73.4" y="21.1" width="10.5" height="4.7" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="92.1" y="21.1" width="10.5" height="4.7" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="110.7" y="21.1" width="10.5" height="4.7" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="129.4" y="21.1" width="21.0" height="4.7" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="30.0" y="45.6" width="30.8" height="7.2" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="35.2" y="123.2" width="36.9" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="35.2" y="133.2" width="16.2" height="6.3" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="126.9" y="127.0" width="26.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="178.0" y="123.2" width="33.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="178.0" y="133.2" width="16.2" height="6.3" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="269.8" y="127.0" width="26.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="320.8" y="123.2" width="36.9" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="320.8" y="133.2" width="20.2" height="6.3" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="412.5" y="127.0" width="26.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="35.2" y="218.4" width="33.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="35.2" y="228.4" width="16.2" height="6.3" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="126.9" y="222.2" width="26.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="178.0" y="218.4" width="39.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="178.0" y="228.4" width="20.2" height="6.3" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="269.8" y="222.2" width="26.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="320.8" y="218.4" width="27.7" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="320.8" y="228.4" width="16.2" height="6.3" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="412.5" y="222.2" width="26.6" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="433.5" y="20.6" width="10.5" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="30.0" y="250.2" width="23.8" height="5.4" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="30.0" y="259.2" width="105.0" height="4.9" rx="1.5" style="fill:var(--accent);fill-opacity:0.85"/><rect x="310.8" y="14.3" width="116.0" height="18.0" rx="3" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><text x="368.8" y="312.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">橙框：搜索框，不在文字里</text><text x="16.0" y="312.0" font-size="15" text-anchor="start" style="fill:var(--accent)">蓝色：取得到的文字</text>
</svg>
<figcaption>图 2　页面文字这只眼睛看到的。蓝色是取出来的字；图片、布局都没有，搜索框（橙框）整个消失了。</figcaption>
</figure>

所以页面文字适合只读不动的事：读一篇文章，查一个价格。要动手，还缺一样东西：能指着说「点它」的记号。

## 眼睛（二）：元素清单

有些人看不见屏幕，电脑上有读屏软件把页面念给他们听。读屏软件需要知道每个元素是什么、叫什么，所以浏览器会从网页里整理出这样一份数据，叫**可访问性树**。比如搜索按钮在里面就是「一个按钮，名字叫搜索」。

程序照这棵树的样子把网页打印成文字，再给每个元素一个编号，就成了**元素清单**。模型写一张便条 `browser_snapshot`，收到的是（最前面还有几行网址和标题，这里省掉）：

```
- generic [active] [ref=e1]:
  - banner [ref=e2]:
    - generic [ref=e3]: 好物商城
    - navigation [ref=e4]:
      - link "首页" [ref=e5] [cursor=pointer]:
        - /url: "#"
      … 另外 3 个链接，写法一样 …
    - search [ref=e9]:
      - textbox "搜索商品" [ref=e10]
      - button "搜索" [ref=e11] [cursor=pointer]
  - main [ref=e12]:
    - heading "今日推荐" [level=1] [ref=e13]
    - list [ref=e14]:
      - listitem [ref=e15]:
        - generic [ref=e17]: 降噪耳机 Pro
        - generic [ref=e18]: ¥899
        - button "加入购物车" [ref=e19] [cursor=pointer]
      … 机械键盘 K8，写法一样 …
      - listitem [ref=e25]:
        - generic [ref=e27]: 头戴耳机 Max
        - generic [ref=e28]: ¥1299
        - button "加入购物车" [ref=e29] [cursor=pointer]
      … 另外 3 件商品，写法一样 …
    - generic [ref=e45]:
      - heading "用户评论" [level=2] [ref=e46]
      - paragraph [ref=e47]: 「降噪效果不错，地铁上基本听不到报站。」
```

拿搜索框那一行来认格式：

- `textbox` 是**角色**：它是一个输入框。
- `"搜索商品"` 是**名字**。输入框没有自己的名字，就借用那行灰色提示。
- `[ref=e10]` 是**编号**：后面模型说 e10，指的就是它。

其余的记号扫一眼就行：`banner` 是顶栏，`generic` 是没有特定角色的普通方块，`/url` 是链接通向哪里，`[level=1]` 是一级标题，`[active]` 表示键盘现在对着它，`[cursor=pointer]` 表示鼠标移上去会变成小手，多半点得动。

缩进表示谁在谁里面。`头戴耳机 Max`、`¥1299` 和 `button "加入购物车" [ref=e29]` 都缩在同一个 `listitem` 下面，所以 e29 就是这件商品的按钮。

<figure class="fig">
<svg viewBox="0 0 480 298" role="img" aria-label="元素清单给搜索框、搜索按钮和每件商品的按钮各一个编号">
<rect x="16.0" y="10.0" width="448.0" height="280.0" rx="0" style="fill:var(--paper)"/><rect x="16.0" y="10.0" width="448.0" height="280.0" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="16.0" y="10.0" width="448.0" height="26.6" rx="0" style="fill:var(--line)"/><rect x="312.8" y="16.3" width="112.0" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="312.8" y="16.3" width="112.0" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="427.6" y="16.3" width="22.4" height="14.0" rx="1.5" style="fill:var(--muted)"/><rect x="30.0" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.2" y="64.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="121.3" y="122.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><rect x="172.8" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="64.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="264.1" y="122.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><rect x="315.6" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="320.8" y="64.9" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="406.9" y="122.7" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><rect x="30.0" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.2" y="160.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="121.3" y="217.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><rect x="172.8" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="160.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="264.1" y="217.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><rect x="315.6" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="320.8" y="160.1" width="123.9" height="49.0" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="406.9" y="217.9" width="37.8" height="14.0" rx="1.5" style="fill:var(--muted)"/><rect x="353.2" y="14.3" width="31.1" height="18.0" rx="4" style="fill:var(--ok)"/><text x="368.8" y="28.3" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">e10</text><rect x="423.2" y="14.3" width="31.1" height="18.0" rx="4" style="fill:var(--ok)"/><text x="438.8" y="28.3" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">e11</text><rect x="30.0" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><rect x="124.7" y="120.7" width="31.1" height="18.0" rx="4" style="fill:var(--ok)"/><text x="140.2" y="134.7" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">e19</text><text x="35.2" y="128.6" font-size="13" text-anchor="start" style="fill:var(--fg)">降噪耳机 Pro</text><text x="35.2" y="142.6" font-size="13" text-anchor="start" style="fill:var(--fg)">¥899</text><rect x="172.8" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><rect x="267.5" y="120.7" width="31.1" height="18.0" rx="4" style="fill:var(--ok)"/><text x="283.1" y="134.7" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">e24</text><text x="178.0" y="128.6" font-size="13" text-anchor="start" style="fill:var(--fg)">机械键盘 K8</text><text x="178.0" y="142.6" font-size="13" text-anchor="start" style="fill:var(--fg)">¥459</text><rect x="315.6" y="59.7" width="134.4" height="88.2" rx="3" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><rect x="410.3" y="120.7" width="31.1" height="18.0" rx="4" style="fill:var(--ok)"/><text x="425.8" y="134.7" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">e29</text><text x="320.8" y="128.6" font-size="13" text-anchor="start" style="fill:var(--fg)">头戴耳机 Max</text><text x="320.8" y="142.6" font-size="13" text-anchor="start" style="fill:var(--fg)">¥1299</text><rect x="30.0" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><rect x="124.7" y="215.9" width="31.1" height="18.0" rx="4" style="fill:var(--ok)"/><text x="140.2" y="229.9" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">e34</text><text x="35.2" y="223.8" font-size="13" text-anchor="start" style="fill:var(--fg)">无线鼠标 M3</text><text x="35.2" y="237.8" font-size="13" text-anchor="start" style="fill:var(--fg)">¥199</text><rect x="172.8" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><rect x="267.5" y="215.9" width="31.1" height="18.0" rx="4" style="fill:var(--ok)"/><text x="283.1" y="229.9" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">e39</text><text x="178.0" y="223.8" font-size="13" text-anchor="start" style="fill:var(--fg)">27 英寸显示器</text><text x="178.0" y="237.8" font-size="13" text-anchor="start" style="fill:var(--fg)">¥1699</text><rect x="315.6" y="154.9" width="134.4" height="88.2" rx="3" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><rect x="410.3" y="215.9" width="31.1" height="18.0" rx="4" style="fill:var(--ok)"/><text x="425.8" y="229.9" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">e44</text><text x="320.8" y="223.8" font-size="13" text-anchor="start" style="fill:var(--fg)">充电宝 M5</text><text x="320.8" y="237.8" font-size="13" text-anchor="start" style="fill:var(--fg)">¥159</text>
</svg>
<figcaption>图 3　元素清单这只眼睛看到的。每个元素都有编号，这里只标了搜索框和七个按钮；绿框表示谁和谁属于同一件商品。图片的位置仍然是空的。</figcaption>
</figure>

页面文字缺的两样，搜索框和「指得着」，现在都有了。代价是更长：完整的清单 45 行、572 个 token，是页面文字的 4.9 倍。

它也有看不见的东西。清单里只有角色和名字，没有颜色、大小和位置。再看编号：e15 后面直接是 e17，少的 e16 是那件商品的图片。图片没有配说明文字，清单就把这一行省掉了。

## 眼睛（三）：截图

第三种看法是把页面拍下来，交给能看图的模型。

模型怎么看图那一讲说过，图要先切成小块，每块变成一个视觉 token。Claude 的规定是每块 28 × 28 px，不满一块也算一块：

$$
\text{视觉 token} = \left\lceil \frac{\text{宽}}{28} \right\rceil \times \left\lceil \frac{\text{高}}{28} \right\rceil
$$

$\lceil\ \rceil$ 是向上取整。代入 1280 × 800：

$$
\begin{aligned}
1280 \div 28 &= 45.71 \ \rightarrow\ 46 \\
800 \div 28 &= 28.57 \ \rightarrow\ 29 \\
46 \times 29 &= 1{,}334
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 324" role="img" aria-label="1280 乘 800 的截图切成 46 乘 29 个 28 像素的小块">
<rect x="16.0" y="10.0" width="445.2" height="278.3" rx="0" style="fill:var(--accent);fill-opacity:0.1"/><rect x="454.3" y="10.0" width="9.7" height="282.4" rx="0" style="fill:var(--warn);fill-opacity:0.22"/><rect x="16.0" y="282.7" width="438.3" height="9.7" rx="0" style="fill:var(--warn);fill-opacity:0.22"/><line x1="16.0" y1="10.0" x2="16.0" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="25.7" y1="10.0" x2="25.7" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="35.5" y1="10.0" x2="35.5" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="45.2" y1="10.0" x2="45.2" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="55.0" y1="10.0" x2="55.0" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="64.7" y1="10.0" x2="64.7" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="74.4" y1="10.0" x2="74.4" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="84.2" y1="10.0" x2="84.2" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="93.9" y1="10.0" x2="93.9" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="103.7" y1="10.0" x2="103.7" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="113.4" y1="10.0" x2="113.4" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="123.1" y1="10.0" x2="123.1" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="132.9" y1="10.0" x2="132.9" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="142.6" y1="10.0" x2="142.6" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="152.3" y1="10.0" x2="152.3" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="162.1" y1="10.0" x2="162.1" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="171.8" y1="10.0" x2="171.8" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="181.6" y1="10.0" x2="181.6" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="191.3" y1="10.0" x2="191.3" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="201.0" y1="10.0" x2="201.0" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="210.8" y1="10.0" x2="210.8" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="220.5" y1="10.0" x2="220.5" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="230.3" y1="10.0" x2="230.3" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="240.0" y1="10.0" x2="240.0" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="249.7" y1="10.0" x2="249.7" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="259.5" y1="10.0" x2="259.5" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="269.2" y1="10.0" x2="269.2" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="279.0" y1="10.0" x2="279.0" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="288.7" y1="10.0" x2="288.7" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="298.4" y1="10.0" x2="298.4" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="308.2" y1="10.0" x2="308.2" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="317.9" y1="10.0" x2="317.9" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="327.7" y1="10.0" x2="327.7" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="337.4" y1="10.0" x2="337.4" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="347.1" y1="10.0" x2="347.1" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="356.9" y1="10.0" x2="356.9" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="366.6" y1="10.0" x2="366.6" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="376.3" y1="10.0" x2="376.3" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="386.1" y1="10.0" x2="386.1" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="395.8" y1="10.0" x2="395.8" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="405.6" y1="10.0" x2="405.6" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="415.3" y1="10.0" x2="415.3" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="425.0" y1="10.0" x2="425.0" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="434.8" y1="10.0" x2="434.8" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="444.5" y1="10.0" x2="444.5" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="454.3" y1="10.0" x2="454.3" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="464.0" y1="10.0" x2="464.0" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="10.0" x2="464.0" y2="10.0" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="19.7" x2="464.0" y2="19.7" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="29.5" x2="464.0" y2="29.5" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="39.2" x2="464.0" y2="39.2" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="49.0" x2="464.0" y2="49.0" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="58.7" x2="464.0" y2="58.7" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="68.4" x2="464.0" y2="68.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="78.2" x2="464.0" y2="78.2" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="87.9" x2="464.0" y2="87.9" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="97.7" x2="464.0" y2="97.7" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="107.4" x2="464.0" y2="107.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="117.1" x2="464.0" y2="117.1" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="126.9" x2="464.0" y2="126.9" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="136.6" x2="464.0" y2="136.6" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="146.3" x2="464.0" y2="146.3" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="156.1" x2="464.0" y2="156.1" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="165.8" x2="464.0" y2="165.8" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="175.6" x2="464.0" y2="175.6" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="185.3" x2="464.0" y2="185.3" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="195.0" x2="464.0" y2="195.0" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="204.8" x2="464.0" y2="204.8" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="214.5" x2="464.0" y2="214.5" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="224.3" x2="464.0" y2="224.3" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="234.0" x2="464.0" y2="234.0" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="243.7" x2="464.0" y2="243.7" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="253.5" x2="464.0" y2="253.5" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="263.2" x2="464.0" y2="263.2" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="273.0" x2="464.0" y2="273.0" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="282.7" x2="464.0" y2="282.7" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><line x1="16.0" y1="292.4" x2="464.0" y2="292.4" style="stroke:var(--accent);stroke-width:0.7;stroke-opacity:0.55;fill:none"/><rect x="16.0" y="10.0" width="445.2" height="278.3" rx="0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="16.0" y="314.4" font-size="15" text-anchor="start" style="fill:var(--accent)">横着 46 块，竖着 29 块，共 1,334 块</text><text x="464.0" y="314.4" font-size="15" text-anchor="end" style="fill:var(--warn)">橙色：不满一块</text>
</svg>
<figcaption>图 4　粗框是 1280 × 800 的截图，每格 28 × 28 px。最右一列和最下一行装不满，也各算一块。</figcaption>
</figure>

1,334 个 token，是元素清单的 2.3 倍。贵，但前两只眼睛看不见的它都看得见：商品图片、颜色、谁在左谁在右，还有只画了一个放大镜、一个字都没写的按钮。

<details class="pause"><summary>停一下：先把截图缩小到 1024 × 640 再交给模型，能省多少？</summary>

横着 $1024 \div 28 = 36.57$，算 37 块；竖着 $640 \div 28 = 22.86$，算 23 块。$37 \times 23 = 851$ 个。

比原来少 $1{,}334 - 851 = 483$ 个，省了 36%。代价是字变小了，而且图上的坐标和页面上的坐标不再是同一个数。后一件事下面专门算。

</details>

### 截图太大，会被退回来

很多笔记本用的是高清屏：窗口还是 1280 × 800，实际发光的像素每个方向都是两倍，直接截下来是 2560 × 1600。算一下：

$$
\begin{aligned}
2560 \div 28 &= 91.43 \ \rightarrow\ 92 \\
1600 \div 28 &= 57.14 \ \rightarrow\ 58 \\
92 \times 58 &= 5{,}336
\end{aligned}
$$

Claude 对一张图有上限（2026 年 12 月的官方文档）：

| 档位 | 模型 | 长边最多 | 最多几个视觉 token |
| --- | --- | --- | --- |
| 高分辨率 | Claude 4.7 及以后 | 2576 px | 4,784 |
| 标准 | 其余 | 1568 px | 1,568 |

$5{,}336 > 4{,}784$，超了。平时聊天发一张过大的图，服务器会先替你缩小。但作为浏览器工具、电脑操作工具的结果交回去的截图，服务器**不替你缩，直接报错**，要由程序自己缩好再发。

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="同一个页面三种看法各要多少 token">
<text x="128.0" y="30.0" font-size="15" text-anchor="end" style="fill:var(--accent)">页面文字</text><rect x="138.0" y="12.0" width="5.9" height="25.0" rx="3" style="fill:var(--accent)"/><text x="151.9" y="30.0" font-size="15" text-anchor="start" style="fill:var(--accent)">117</text><text x="128.0" y="68.0" font-size="15" text-anchor="end" style="fill:var(--ok)">元素清单</text><rect x="138.0" y="50.0" width="28.9" height="25.0" rx="3" style="fill:var(--ok)"/><text x="174.9" y="68.0" font-size="15" text-anchor="start" style="fill:var(--ok)">572</text><text x="128.0" y="106.0" font-size="15" text-anchor="end" style="fill:var(--fg)">截图 1024 × 640</text><rect x="138.0" y="88.0" width="43.1" height="25.0" rx="3" style="fill:var(--muted)"/><text x="189.1" y="106.0" font-size="15" text-anchor="start" style="fill:var(--fg)">851</text><text x="128.0" y="144.0" font-size="15" text-anchor="end" style="fill:var(--fg)">截图 1280 × 800</text><rect x="138.0" y="126.0" width="67.5" height="25.0" rx="3" style="fill:var(--muted)"/><text x="213.5" y="144.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1,334</text><text x="128.0" y="182.0" font-size="15" text-anchor="end" style="fill:var(--fg)">截图 1920 × 1200</text><rect x="138.0" y="164.0" width="150.1" height="25.0" rx="3" style="fill:var(--muted)"/><text x="296.1" y="182.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2,967</text><text x="128.0" y="220.0" font-size="15" text-anchor="end" style="fill:var(--warn)">截图 2560 × 1600</text><rect x="138.0" y="202.0" width="270.0" height="25.0" rx="3" style="fill:var(--warn)"/><text x="416.0" y="220.0" font-size="15" text-anchor="start" style="fill:var(--warn)">5,336</text><line x1="380.1" y1="8.0" x2="380.1" y2="242.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><text x="388.1" y="258.0" font-size="15" text-anchor="end" style="fill:var(--warn)">上限 4,784</text>
</svg>
<figcaption>图 5　同一个页面，三种看法各要多少 token。虚线是 Claude 高分辨率档的上限，高清屏原图超过了它。</figcaption>
</figure>

## 三种看法怎么选

把六件事列出来，看三只眼睛各行不行：

| 想做的事 | 页面文字 | 元素清单 | 截图 |
| --- | --- | --- | --- |
| 读出每件商品的价格 | 能 | 能 | 能 |
| 知道页面上有搜索框 | 不能 | 能 | 能 |
| 确定哪个「加入购物车」是哪件商品的 | 靠顺序猜 | 能 | 能 |
| 指着一个元素说「点它」 | 不能 | 能，用编号 | 能，用坐标 |
| 看见图片、颜色、布局 | 不能 | 不能 | 能 |
| 认出只有图标的按钮 | 不能 | 不能 | 能 |

Agent 每动一步，页面都可能变，所以常常要重新看一眼。每看一次的代价，会乘上步数。Playwright 和 Claude 的文档给的建议也一致：**先读清单，清单说不清楚的，再截图。**

## 手（一）：按编号

现在动手。第一种做法最直接：清单里有编号，便条上就写编号。商城的页面已经开着，整个任务一共调模型五次：

<figure class="fig">
<svg viewBox="0 0 480 282" role="img" aria-label="按编号完成搜索任务的五次模型调用">
<text x="70.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">模型写的</text><text x="464.0" y="20.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">浏览器带回来的</text><text x="12.0" y="60.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 1 次</text><rect x="66.0" y="34.0" width="178.0" height="40.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="76.0" y="59.0" font-size="15" text-anchor="start" style="fill:var(--fg)">browser_snapshot</text><line x1="250.0" y1="54.0" x2="298.8" y2="54.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M306.0 54.0 L297.8 57.7 L297.8 50.3 z" style="fill:var(--fg)"/><rect x="312.0" y="34.0" width="156.0" height="40.0" rx="4" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="322.0" y="59.0" font-size="15" text-anchor="start" style="fill:var(--fg)">元素清单</text><text x="460.0" y="59.0" font-size="15" text-anchor="end" style="fill:var(--ok)">599</text><text x="12.0" y="110.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 2 次</text><rect x="66.0" y="84.0" width="178.0" height="40.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="76.0" y="101.0" font-size="15" text-anchor="start" style="fill:var(--fg)">browser_type</text><text x="76.0" y="118.0" font-size="14" text-anchor="start" style="fill:var(--accent)">e10，「耳机」</text><line x1="250.0" y1="104.0" x2="298.8" y2="104.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M306.0 104.0 L297.8 107.7 L297.8 100.3 z" style="fill:var(--fg)"/><rect x="312.0" y="84.0" width="156.0" height="40.0" rx="4" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="322.0" y="109.0" font-size="15" text-anchor="start" style="fill:var(--fg)">填好了</text><text x="460.0" y="109.0" font-size="15" text-anchor="end" style="fill:var(--ok)">31</text><text x="12.0" y="160.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 3 次</text><rect x="66.0" y="134.0" width="178.0" height="40.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="76.0" y="151.0" font-size="15" text-anchor="start" style="fill:var(--fg)">browser_click</text><text x="76.0" y="168.0" font-size="14" text-anchor="start" style="fill:var(--accent)">e11</text><line x1="250.0" y1="154.0" x2="298.8" y2="154.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M306.0 154.0 L297.8 157.7 L297.8 150.3 z" style="fill:var(--fg)"/><rect x="312.0" y="134.0" width="156.0" height="40.0" rx="4" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="322.0" y="159.0" font-size="15" text-anchor="start" style="fill:var(--fg)">点好了</text><text x="460.0" y="159.0" font-size="15" text-anchor="end" style="fill:var(--ok)">63</text><text x="12.0" y="210.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 4 次</text><rect x="66.0" y="184.0" width="178.0" height="40.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="76.0" y="209.0" font-size="15" text-anchor="start" style="fill:var(--fg)">browser_snapshot</text><line x1="250.0" y1="204.0" x2="298.8" y2="204.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M306.0 204.0 L297.8 207.7 L297.8 200.3 z" style="fill:var(--fg)"/><rect x="312.0" y="184.0" width="156.0" height="40.0" rx="4" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="322.0" y="209.0" font-size="15" text-anchor="start" style="fill:var(--fg)">新的清单</text><text x="460.0" y="209.0" font-size="15" text-anchor="end" style="fill:var(--ok)">398</text><text x="12.0" y="260.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 5 次</text><rect x="66.0" y="234.0" width="402.0" height="40.0" rx="4" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="76.0" y="259.0" font-size="15" text-anchor="start" style="fill:var(--fg)">有两款：降噪耳机 Pro ¥899，头戴耳机 Max ¥1299。</text>
</svg>
<figcaption>图 6　按编号走完整个任务。蓝框是模型写的，绿框是浏览器带回来的，右边的数字是 token 数。中间的箭头全是程序在跑。</figcaption>
</figure>

第 1 次就是刚才那张 `browser_snapshot`，模型拿到了清单，知道搜索框是 e10、搜索按钮是 e11。

**第 2 次，打字。** 模型写的便条，用 Anthropic API 的样子完整写出来是（`toolu_02` 这种编号是示意，真实的长得多）：

```json
{
  "type": "tool_use",
  "id": "toolu_02",
  "name": "browser_type",
  "input": { "target": "e10", "text": "耳机" }
}
```

程序把它翻译成 MCP 的 `tools/call` 交给 Playwright。Playwright 手里有一张对照表，记着 e10 是页面上的哪个元素，于是找到搜索框，把字填进去，带回来这几行：

````
### Ran Playwright code
```js
await page.getByRole('textbox', { name: '搜索商品' }).fill('耳机');
```
````

它顺便把自己执行的代码也写了出来：找到名字叫「搜索商品」的输入框，填入「耳机」。

**第 3 次，点击。** 便条是 `browser_click`，`input` 是 `{"target": "e11"}`。带回来：

````
### Ran Playwright code
```js
await page.getByRole('button', { name: '搜索' }).click();
```
### Page
- Page URL: http://shop.test/
- Page Title: 好物商城
### Snapshot
- [Snapshot](.playwright-mcp/page.yml)
````

最后一行说，点完之后的新清单存成了一个文件。模型想看，要自己再要一次。

**第 4 次，再看一眼。** 又一张 `browser_snapshot`，这次的清单里：

```
  … 顶栏和导航同上 …
    - search [ref=e9]:
      - textbox "搜索商品" [ref=e10]: 耳机
      - button "搜索" [active] [ref=e11] [cursor=pointer]
  - main [ref=e12]:
    - heading "搜索「耳机」的结果：2 件" [level=1] [ref=e48]
    - list [ref=e14]:
      - listitem [ref=e15]:
        - generic [ref=e17]: 降噪耳机 Pro
        - generic [ref=e18]: ¥899
        - button "加入购物车" [ref=e19] [cursor=pointer]
      - listitem [ref=e25]:
        - generic [ref=e27]: 头戴耳机 Max
        - generic [ref=e28]: ¥1299
        - button "加入购物车" [ref=e29] [cursor=pointer]
```

搜索框里有「耳机」了，标题变成「2 件」，只剩两件商品。**第 5 次**，模型写出回答：「有两款：降噪耳机 Pro ¥899，头戴耳机 Max ¥1299。」

有两处细节，后面会用到。

**编号指的是元素本身，不是位置。** 搜索按钮挪到页面哪个角落，e11 都还是它。

**编号只对这一份清单负责。** 看标题：它原来是 e13，字一变，就成了 e48。模型要是拿一个已经不存在的编号去点，得到的是：

```
### Error
Error: Ref e999 not found in the current page snapshot. Try capturing new snapshot.
```

「当前清单里没有这个编号，请重新取一份清单。」这就是工具调用那一讲说的「把错误写清楚，当作结果交回去」，模型读到它，就知道下一步该干什么。

<details class="pause"><summary>停一下：第 1 次拿到的那份清单，连同开头几行一共 599 个 token。整个任务里，模型一共把它读了几遍？</summary>

Agent Loop 那一讲说过，每次调用都要把前面的全部消息重新发一遍。清单是第 1 次调用的结果，所以第 2、3、4、5 次的输入里都有它，读了 4 遍：

$$
4 \times 599 = 2{,}396
$$

页面越大、步数越多，这笔账涨得越快。所以 harness 常常会把旧的清单和截图清掉，只留最近几份，这就是 Harness 那一讲里的上下文管理。

</details>

## 手（二）：看截图，按坐标

有的东西清单说不清楚：网页里用画布画出来的游戏和图表、远程桌面里的画面，在清单里只是一个空壳。操作整台电脑时，工具也往往只有截图、鼠标和键盘。这时只能看截图，便条上写坐标。

截图、鼠标、键盘这几样，用 Claude 电脑操作工具里的名字：`screenshot`、`left_click`、`type`。

### 截图和页面一样大

先看最简单的情况：截图就是 1280 × 800，没有缩放。模型在图上看到搜索按钮的中心在 $(1208,\ 38)$，写便条 `left_click`，坐标 `[1208, 38]`。图上的一个像素就是页面上的一个像素，程序照着点，点中。

### 截图缩小过：四步

现在程序为了省 token，把截图缩小到 1024 × 640 再交给模型。假设「耳机」已经打进搜索框，这一圈只要点搜索按钮。一步一步走：

<figure class="fig">
<svg viewBox="0 0 480 394" role="img" aria-label="看着截图点一下的四步：缩小、写坐标、换算、再拍一张">
<text x="16.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">① 程序拍照、缩小</text><rect x="16.0" y="30.0" width="208.0" height="130.0" rx="0" style="fill:var(--paper)"/><rect x="16.0" y="30.0" width="208.0" height="130.0" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="16.0" y="30.0" width="208.0" height="12.3" rx="0" style="fill:var(--line)"/><rect x="153.8" y="32.9" width="52.0" height="6.5" rx="1.5" style="fill:var(--bg)"/><rect x="153.8" y="32.9" width="52.0" height="6.5" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="207.1" y="32.9" width="10.4" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="22.5" y="53.1" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="24.9" y="55.5" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="64.9" y="82.3" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="88.8" y="53.1" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="91.2" y="55.5" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="131.2" y="82.3" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="155.1" y="53.1" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="157.5" y="55.5" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="197.5" y="82.3" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="22.5" y="97.3" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="24.9" y="99.7" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="64.9" y="126.5" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="88.8" y="97.3" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="91.2" y="99.7" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="131.2" y="126.5" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="155.1" y="97.3" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="157.5" y="99.7" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="197.5" y="126.5" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><text x="256.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">② 模型写 (966, 30)</text><rect x="256.0" y="30.0" width="166.4" height="104.0" rx="0" style="fill:var(--paper)"/><rect x="256.0" y="30.0" width="166.4" height="104.0" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="256.0" y="30.0" width="166.4" height="9.9" rx="0" style="fill:var(--line)"/><rect x="366.2" y="32.3" width="41.6" height="5.2" rx="1.5" style="fill:var(--bg)"/><rect x="366.2" y="32.3" width="41.6" height="5.2" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="408.9" y="32.3" width="8.3" height="5.2" rx="1.5" style="fill:var(--muted)"/><rect x="261.2" y="48.5" width="49.9" height="32.8" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="263.1" y="50.4" width="46.0" height="18.2" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="295.1" y="71.9" width="14.0" height="5.2" rx="1.5" style="fill:var(--muted)"/><rect x="314.2" y="48.5" width="49.9" height="32.8" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="316.2" y="50.4" width="46.0" height="18.2" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="348.2" y="71.9" width="14.0" height="5.2" rx="1.5" style="fill:var(--muted)"/><rect x="367.3" y="48.5" width="49.9" height="32.8" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="369.2" y="50.4" width="46.0" height="18.2" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="401.2" y="71.9" width="14.0" height="5.2" rx="1.5" style="fill:var(--muted)"/><rect x="261.2" y="83.8" width="49.9" height="32.8" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="263.1" y="85.8" width="46.0" height="18.2" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="295.1" y="107.2" width="14.0" height="5.2" rx="1.5" style="fill:var(--muted)"/><rect x="314.2" y="83.8" width="49.9" height="32.8" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="316.2" y="85.8" width="46.0" height="18.2" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="348.2" y="107.2" width="14.0" height="5.2" rx="1.5" style="fill:var(--muted)"/><rect x="367.3" y="83.8" width="49.9" height="32.8" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="369.2" y="85.8" width="46.0" height="18.2" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="401.2" y="107.2" width="14.0" height="5.2" rx="1.5" style="fill:var(--muted)"/><circle cx="413.0" cy="34.9" r="5" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="413.0" cy="34.9" r="5" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><circle cx="413.0" cy="34.9" r="1.5" style="fill:var(--accent)"/><line x1="228.0" y1="95.0" x2="243.8" y2="95.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M251.0 95.0 L242.8 98.7 L242.8 91.3 z" style="fill:var(--fg)"/><text x="16.0" y="180.0" font-size="14" text-anchor="start" style="fill:var(--muted)">页面 1280 × 800</text><text x="256.0" y="180.0" font-size="14" text-anchor="start" style="fill:var(--muted)">截图 1024 × 640，每边 × 0.8</text><text x="16.0" y="224.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">③ 程序除以 0.8，点下去</text><rect x="16.0" y="234.0" width="208.0" height="130.0" rx="0" style="fill:var(--paper)"/><rect x="16.0" y="234.0" width="208.0" height="130.0" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="16.0" y="234.0" width="208.0" height="12.3" rx="0" style="fill:var(--line)"/><rect x="153.8" y="236.9" width="52.0" height="6.5" rx="1.5" style="fill:var(--bg)"/><rect x="153.8" y="236.9" width="52.0" height="6.5" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="207.1" y="236.9" width="10.4" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="22.5" y="257.1" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="24.9" y="259.5" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="64.9" y="286.3" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="88.8" y="257.1" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="91.2" y="259.5" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="131.2" y="286.3" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="155.1" y="257.1" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="157.5" y="259.5" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="197.5" y="286.3" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="22.5" y="301.3" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="24.9" y="303.7" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="64.9" y="330.5" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="88.8" y="301.3" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="91.2" y="303.7" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="131.2" y="330.5" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="155.1" y="301.3" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="157.5" y="303.7" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="197.5" y="330.5" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><line x1="205.0" y1="240.1" x2="219.4" y2="240.1" style="stroke:var(--paper);stroke-width:4.8;fill:none"/><line x1="212.2" y1="232.9" x2="212.2" y2="247.3" style="stroke:var(--paper);stroke-width:4.8;fill:none"/><line x1="206.2" y1="240.1" x2="218.2" y2="240.1" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="212.2" y1="234.1" x2="212.2" y2="246.1" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><text x="256.0" y="224.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">④ 页面变了，再拍一张</text><rect x="256.0" y="234.0" width="208.0" height="130.0" rx="0" style="fill:var(--paper)"/><rect x="256.0" y="234.0" width="208.0" height="130.0" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="256.0" y="234.0" width="208.0" height="12.3" rx="0" style="fill:var(--line)"/><rect x="393.8" y="236.9" width="52.0" height="6.5" rx="1.5" style="fill:var(--bg)"/><rect x="393.8" y="236.9" width="52.0" height="6.5" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="447.1" y="236.9" width="10.4" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="262.5" y="257.1" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="264.9" y="259.5" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="304.9" y="286.3" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><rect x="328.8" y="257.1" width="62.4" height="41.0" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="331.2" y="259.5" width="57.5" height="22.8" rx="2" style="fill:var(--line);fill-opacity:0.55"/><rect x="371.2" y="286.3" width="17.6" height="6.5" rx="1.5" style="fill:var(--muted)"/><line x1="228.0" y1="299.0" x2="243.8" y2="299.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M251.0 299.0 L242.8 302.7 L242.8 295.3 z" style="fill:var(--fg)"/><text x="16.0" y="384.0" font-size="14" text-anchor="start" style="fill:var(--warn)">(1207.5, 37.5)：搜索按钮</text><text x="256.0" y="384.0" font-size="14" text-anchor="start" style="fill:var(--muted)">只剩 2 件耳机</text>
</svg>
<figcaption>图 7　看着截图点一下。模型只做了第 ② 步：写下两个数。蓝圈是它在截图上想点的位置，橙色十字是程序真的点下去的位置。</figcaption>
</figure>

**第 ① 步，程序缩小截图。** 宽从 1280 变成 1024，**缩放系数**（缩小后是原来的几倍）是：

$$
s = \frac{1024}{1280} = 0.8
$$

高也一样，$640 \div 800 = 0.8$。程序要把这个 0.8 记住。

**第 ② 步，模型写坐标。** 它看到的是缩小后的图。图上按钮的中心在：

$$
\begin{aligned}
1208 \times 0.8 &= 966.4 \\
38 \times 0.8 &= 30.4
\end{aligned}
$$

坐标要写整数，所以便条是：

```json
{
  "type": "tool_use",
  "id": "toolu_04",
  "name": "left_click",
  "toolset_name": "computer",
  "input": { "coordinate": [966, 30] }
}
```

（`toolset_name` 表示这张便条用的是哪一套工具，`computer` 就是电脑操作那一套。）

**第 ③ 步，程序换算。** 截图上的 1 px 对应页面上的 $1 \div 0.8$ px，所以要**除以** 0.8：

$$
\begin{aligned}
966 \div 0.8 &= 1207.5 \\
30 \div 0.8 &= 37.5
\end{aligned}
$$

然后真的在页面的 $(1207.5,\ 37.5)$ 点下去。

**第 ④ 步，页面变了，再拍一张。** 模型从新的截图里确认真的出了结果，才进入下一步。

这四步就是一圈 Agent Loop。模型只做了第 ② 步，写了两个数，其余全是程序做的。

### 取整会差多少

按钮的正中心是 $(1208,\ 38)$，换算回来是 $(1207.5,\ 37.5)$，两个方向各差 0.5 px。差在第 ② 步：966.4 写成了 966。

<figure class="fig">
<svg viewBox="0 0 480 250" role="img" aria-label="坐标取整之后，换算回来离按钮中心差 0.5 像素">
<text x="14.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--fg)">搜索按钮，64 × 40 px</text><rect x="14.0" y="40.0" width="192.0" height="120.0" rx="5" style="fill:var(--line)"/><text x="110.0" y="146.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">搜索</text><rect x="102.5" y="92.5" width="15.0" height="15.0" rx="0" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><line x1="117.5" y1="92.5" x2="258.0" y2="40.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><line x1="117.5" y1="107.5" x2="258.0" y2="240.0" style="stroke:var(--muted);stroke-width:1.2;fill:none"/><rect x="258.0" y="40.0" width="200.0" height="200.0" rx="0" style="fill:var(--paper)"/><rect x="258.0" y="40.0" width="200.0" height="200.0" rx="0" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="258.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--fg)">中间 5 × 5 px 放大</text><circle cx="288.0" cy="70.0" r="3.2" style="fill:var(--muted)"/><circle cx="288.0" cy="120.0" r="3.2" style="fill:var(--muted)"/><circle cx="288.0" cy="170.0" r="3.2" style="fill:var(--muted)"/><circle cx="288.0" cy="220.0" r="3.2" style="fill:var(--muted)"/><circle cx="338.0" cy="70.0" r="3.2" style="fill:var(--muted)"/><circle cx="338.0" cy="120.0" r="3.2" style="fill:var(--muted)"/><circle cx="338.0" cy="170.0" r="3.2" style="fill:var(--muted)"/><circle cx="338.0" cy="220.0" r="3.2" style="fill:var(--muted)"/><circle cx="388.0" cy="70.0" r="3.2" style="fill:var(--muted)"/><circle cx="388.0" cy="120.0" r="3.2" style="fill:var(--muted)"/><circle cx="388.0" cy="170.0" r="3.2" style="fill:var(--muted)"/><circle cx="388.0" cy="220.0" r="3.2" style="fill:var(--muted)"/><circle cx="438.0" cy="70.0" r="3.2" style="fill:var(--muted)"/><circle cx="438.0" cy="120.0" r="3.2" style="fill:var(--muted)"/><circle cx="438.0" cy="170.0" r="3.2" style="fill:var(--muted)"/><circle cx="438.0" cy="220.0" r="3.2" style="fill:var(--muted)"/><circle cx="358.0" cy="140.0" r="7" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="358.0" cy="140.0" r="7" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><circle cx="358.0" cy="140.0" r="2.5" style="fill:var(--accent)"/><line x1="328.8" y1="120.0" x2="347.2" y2="120.0" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="338.0" y1="110.8" x2="338.0" y2="129.2" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="330.0" y1="120.0" x2="346.0" y2="120.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="338.0" y1="112.0" x2="338.0" y2="128.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="370.0" y="146.0" font-size="15" text-anchor="start" style="fill:var(--accent)">正中心</text><text x="328.0" y="106.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">(966, 30)</text><text x="14.0" y="190.0" font-size="14" text-anchor="start" style="fill:var(--muted)">灰点：截图上的整数坐标</text><text x="14.0" y="210.0" font-size="14" text-anchor="start" style="fill:var(--muted)">换算回页面后的位置，</text><text x="14.0" y="230.0" font-size="14" text-anchor="start" style="fill:var(--muted)">每隔 1.25 px 一个</text>
</svg>
<figcaption>图 8　模型只能写整数坐标，所以只点得到灰点的位置。离正中心最近的灰点差 0.5 px，离按钮边缘还远得很。</figcaption>
</figure>

最多能差多少？每个方向上，取整最多差**半个**截图像素。截图上的 1 px 是页面上的 $1 \div 0.8 = 1.25$ px，半个就是 0.625 px。一般地：

$$
\text{最大误差} = \frac{0.5}{s}
$$

按钮高 40 px，从中心往上下各有 20 px 的余地，差 0.625 px 完全没事。

缩得更狠呢？一块 3840 × 2160 的 4K 屏，在标准档要缩到 1456 × 819，$s = 1456 \div 3840 = 0.379$，最大误差 $0.5 \div 0.379 = 1.32$ px，还是很小。

真正的麻烦不是取整，是**看不清**。屏幕上一个 13 px 的勾选框，缩小后只剩 $13 \times 0.379 = 4.9$ px，模型很难看准。假设它在截图上看偏了 4 px，回到屏幕上就是：

$$
4 \div 0.379 = 10.55 \ \text{px}
$$

勾选框从中心到边只有 6.5 px，点到框外去了。所以 Claude 的工具里有一个 `zoom`：模型写下一块区域，程序按原来的清晰度把那一块单独拍给它看。换成高分辨率档也有帮助：同一块 4K 屏只要缩到 2576 × 1449，勾选框还剩 $13 \times 2576 \div 3840 = 8.7$ px。

### 忘了换算会怎样

模型写的始终是**截图上的**坐标。程序要是换算错，或者忘了换算，点击就落到别处：

<figure class="fig">
<svg viewBox="0 0 480 258" role="img" aria-label="同一个截图坐标用三种换算方式，落在页面顶栏的三个位置">
<text x="10.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">除以 0.8，换回页面坐标</text><text x="470.0" y="22.0" font-size="15" text-anchor="end" style="fill:var(--ok)">(1207.5, 37.5)：搜索按钮</text><rect x="10.0" y="34.0" width="460.0" height="39.7" rx="0" style="fill:var(--line)"/><rect x="244.2" y="43.4" width="167.3" height="20.9" rx="2" style="fill:var(--bg)"/><text x="252.2" y="59.4" font-size="14" text-anchor="start" style="fill:var(--muted)">搜索框</text><rect x="415.6" y="43.4" width="33.5" height="20.9" rx="2" style="fill:var(--muted)"/><circle cx="432.4" cy="53.9" r="9" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="432.4" cy="53.9" r="9" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><line x1="423.9" y1="53.6" x2="440.3" y2="53.6" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="432.1" y1="45.4" x2="432.1" y2="61.8" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="425.1" y1="53.6" x2="439.1" y2="53.6" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="432.1" y1="46.6" x2="432.1" y2="60.6" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="10.0" y="110.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">不换算，直接点</text><text x="470.0" y="110.0" font-size="15" text-anchor="end" style="fill:var(--warn)">(966, 30)：搜索框</text><rect x="10.0" y="122.0" width="460.0" height="39.7" rx="0" style="fill:var(--line)"/><rect x="244.2" y="131.4" width="167.3" height="20.9" rx="2" style="fill:var(--bg)"/><text x="252.2" y="147.4" font-size="14" text-anchor="start" style="fill:var(--muted)">搜索框</text><rect x="415.6" y="131.4" width="33.5" height="20.9" rx="2" style="fill:var(--muted)"/><line x1="432.4" y1="141.9" x2="305.9" y2="137.7" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><circle cx="432.4" cy="141.9" r="9" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="432.4" cy="141.9" r="9" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><line x1="297.7" y1="137.7" x2="314.1" y2="137.7" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="305.9" y1="129.5" x2="305.9" y2="145.9" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="298.9" y1="137.7" x2="312.9" y2="137.7" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="305.9" y1="130.7" x2="305.9" y2="144.7" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="10.0" y="198.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">当成高清屏原图，除以 2</text><text x="470.0" y="198.0" font-size="15" text-anchor="end" style="fill:var(--warn)">(483, 15)：顶栏空白处</text><rect x="10.0" y="210.0" width="460.0" height="39.7" rx="0" style="fill:var(--line)"/><line x1="432.4" y1="229.9" x2="53.4" y2="217.8" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><rect x="244.2" y="219.4" width="167.3" height="20.9" rx="2" style="fill:var(--bg)"/><text x="252.2" y="235.4" font-size="14" text-anchor="start" style="fill:var(--muted)">搜索框</text><rect x="415.6" y="219.4" width="33.5" height="20.9" rx="2" style="fill:var(--muted)"/><circle cx="432.4" cy="229.9" r="9" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="432.4" cy="229.9" r="9" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><line x1="45.2" y1="217.8" x2="61.6" y2="217.8" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="53.4" y1="209.6" x2="53.4" y2="226.0" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="46.4" y1="217.8" x2="60.4" y2="217.8" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="53.4" y1="210.8" x2="53.4" y2="224.8" style="stroke:var(--warn);stroke-width:2.6;fill:none"/>
</svg>
<figcaption>图 9　页面顶栏的右半段。模型写的都是 (966, 30)，蓝圈是它想点的按钮，橙色十字是三种换算各自点到的地方。</figcaption>
</figure>

**直接拿去点。** $(966,\ 30)$ 在页面上是搜索框的位置。把整个任务连起来看更糟：

1. 第一下想点搜索框，截图坐标是 $(806,\ 30)$，落在搜索框左边 42 px 的空白处。
2. 打字「耳机」。没有哪个框被选中，字哪儿也没去。
3. 第二下想点搜索按钮，点进了搜索框。

三张便条都「执行成功」，没有一条报错，页面却一点没变。

**以为截图是高清屏的原图，除以 2。** 得到 $(483,\ 15)$，也是顶栏的空白处。

这类错误难发现，是因为它们**有时候碰巧是对的**：截图正好 1280 × 800 时，不换算也对；换一个收得下 2560 × 1600 原图的模型，除以 2 就对。在一台机器上试得好好的，换一台就全歪了。稳妥的写法只有一种，用实际发出去的那张图的宽来算：

$$
\text{页面坐标} = \text{截图坐标} \times \frac{\text{页面宽}}{\text{截图宽}}
$$

<details class="pause"><summary>停一下：截图是 1456 × 910，模型写 (1374, 43)。该点页面的哪里？不换算会点到哪里？</summary>

截图宽 1456，页面宽 1280：

$$
\begin{aligned}
1374 \times 1280 \div 1456 &= 1207.9 \\
43 \times 1280 \div 1456 &= 37.8
\end{aligned}
$$

是搜索按钮。不换算的话 $x = 1374$，已经超过页面的宽度 1280，点到页面外面去了。

注意这次截图比页面**大**（高清屏原图缩到一半多一点），所以换算是变小。公式不用改，自己就对。

</details>

## 手（三）：运行 JavaScript

第三种做法绕开鼠标键盘。网页里的一切都可以用 JavaScript 操控，那就让模型写一小段代码，放到页面里执行。这就是《让模型写代码来调工具》那一讲的办法，只是代码换到了网页里跑。工具是 `browser_evaluate`，便条里的代码是：

```js
() => {
  document.querySelector('#q').value = '耳机';
  document.querySelector('#go').click();
  return document.querySelector('main').innerText;
}
```

`#q` 的意思是「id 叫 q 的那个元素」。id 是写网页的人给元素起的内部名字，用户看不见；这个商城里搜索框的 id 是 q，按钮的是 go。三行代码依次是：填字、点按钮、把结果区的文字取回来。

一张便条就把前面几步全做了，带回来的是（后面照例附着它执行过的代码，省掉）：

```
### Result
"搜索「耳机」的结果：2 件\n降噪耳机 Pro\n¥899\n加入购物车\n头戴耳机 Max\n¥1299\n加入购物车\n用户评论\n\n「降噪效果不错，地铁上基本听不到报站。」"
```

其中 `\n` 是换行。这种做法快，但有两个代价：

- **要先知道 id。** id 写在网页的源码里，得先读一遍源码。这个只有六件商品的页面，源码是 1,904 个 token，是元素清单的 3.3 倍。
- **权力太大。** 这段代码以页面的身份运行：页面能读的登录信息它也能读，页面能发的请求它也能发。所以 Claude 的浏览器工具里，运行 JavaScript 这一项默认是关着的，要开发者自己打开。

## 页面一变，哪只手会失灵

三只手都能完成任务。区别在页面发生变化的时候。实验 02 里有三种常见的变化，每种让一只手失灵。

**变化一：改版，搜索框的 id 从 q 换成了 search-input。** 代码里的 `#q` 找不到东西，浏览器报错：

```
TypeError: Cannot set properties of null (setting 'value')
```

意思是：你要往一个不存在的东西里填值。按编号和按坐标不受影响，因为它们不看 id。

**变化二：搜索按钮上的字没了，只剩一个放大镜。** 看截图的认得放大镜。读清单的只看到：

```
- button [ref=e11] [cursor=pointer]
```

没有名字。这个例子里它紧挨着搜索框，模型也许猜得到；换成一排没有名字的图标按钮，就没法猜了。

**变化三：截图之后，顶部才弹出一条横幅。** 横幅高 110 px，整个页面往下挪了 110 px：

<figure class="fig">
<svg viewBox="0 0 480 269" role="img" aria-label="截图之后弹出横幅，原来的坐标点在了横幅上">
<text x="16.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">截图的时候</text><rect x="16.0" y="30.0" width="448.0" height="74.2" rx="0" style="fill:var(--paper)"/><rect x="16.0" y="30.0" width="448.0" height="74.2" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="16.0" y="30.0" width="448.0" height="26.6" rx="0" style="fill:var(--line)"/><rect x="312.8" y="36.3" width="112.0" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="312.8" y="36.3" width="112.0" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="427.6" y="36.3" width="22.4" height="14.0" rx="1.5" style="fill:var(--muted)"/><path d="M30.0 104.2 V79.7 H164.4 V104.2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.2" y="84.9" width="123.9" height="18.2" rx="0" style="fill:var(--line);fill-opacity:0.55"/><path d="M172.8 104.2 V79.7 H307.2 V104.2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="84.9" width="123.9" height="18.2" rx="0" style="fill:var(--line);fill-opacity:0.55"/><path d="M315.6 104.2 V79.7 H450.0 V104.2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="320.8" y="84.9" width="123.9" height="18.2" rx="0" style="fill:var(--line);fill-opacity:0.55"/><circle cx="438.8" cy="43.3" r="8" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="438.8" cy="43.3" r="8" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><line x1="432.6" y1="43.3" x2="445.0" y2="43.3" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="438.8" y1="37.1" x2="438.8" y2="49.5" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="433.8" y1="43.3" x2="443.8" y2="43.3" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="438.8" y1="38.3" x2="438.8" y2="48.3" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="16.0" y="138.2" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">点下去的时候</text><text x="464.0" y="138.2" font-size="15" text-anchor="end" style="fill:var(--warn)">整页往下挪了 110 px</text><rect x="16.0" y="148.2" width="448.0" height="112.7" rx="0" style="fill:var(--paper)"/><rect x="16.0" y="148.2" width="448.0" height="112.7" rx="0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="16.0" y="186.7" width="448.0" height="26.6" rx="0" style="fill:var(--line)"/><rect x="312.8" y="193.0" width="112.0" height="14.0" rx="1.5" style="fill:var(--bg)"/><rect x="312.8" y="193.0" width="112.0" height="14.0" rx="1.5" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="427.6" y="193.0" width="22.4" height="14.0" rx="1.5" style="fill:var(--muted)"/><path d="M30.0 260.9 V236.4 H164.4 V260.9" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.2" y="241.6" width="123.9" height="18.2" rx="0" style="fill:var(--line);fill-opacity:0.55"/><path d="M172.8 260.9 V236.4 H307.2 V260.9" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="178.0" y="241.6" width="123.9" height="18.2" rx="0" style="fill:var(--line);fill-opacity:0.55"/><path d="M315.6 260.9 V236.4 H450.0 V260.9" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="320.8" y="241.6" width="123.9" height="18.2" rx="0" style="fill:var(--line);fill-opacity:0.55"/><rect x="16.0" y="148.2" width="448.0" height="38.5" rx="0" style="fill:var(--warn);fill-opacity:0.22"/><text x="156.0" y="173.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">限时活动：全场满 300 减 30</text><line x1="431.6" y1="161.5" x2="446.0" y2="161.5" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="438.8" y1="154.3" x2="438.8" y2="168.7" style="stroke:var(--paper);stroke-width:5.0;fill:none"/><line x1="432.8" y1="161.5" x2="444.8" y2="161.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="438.8" y1="155.5" x2="438.8" y2="167.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><circle cx="438.8" cy="200.0" r="8" style="stroke:var(--paper);stroke-width:5.2;fill:none"/><circle cx="438.8" cy="200.0" r="8" style="stroke:var(--accent);stroke-width:2.4;fill:none"/>
</svg>
<figcaption>图 10　横幅在截图之后才弹出来。橙色十字还点在老地方，现在那里是横幅；按钮（蓝圈）已经挪到下面去了。</figcaption>
</figure>

模型写坐标的时候页面还没变，程序点下去的时候已经变了。按编号不怕：编号指的是元素，元素挪到哪里，就点到哪里。

三种变化和三只手，结果如下：

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="三种动手方式在四种页面情况下的成败">
<text x="196.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">原样</text><text x="268.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">换了</text><text x="268.0" y="39.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">id</text><text x="340.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">只剩</text><text x="340.0" y="39.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">图标</text><text x="424.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">晚到的</text><text x="424.0" y="39.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">横幅</text><text x="14.0" y="76.0" font-size="15" text-anchor="start" style="fill:var(--fg)">按编号</text><rect x="164.0" y="52.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M190.0 70.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="236.0" y="52.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M262.0 70.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="308.0" y="52.0" width="64.0" height="36.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/><path d="M335.0 65.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><rect x="392.0" y="52.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M418.0 70.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><text x="14.0" y="120.0" font-size="15" text-anchor="start" style="fill:var(--fg)">按截图坐标</text><rect x="164.0" y="96.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M190.0 114.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="236.0" y="96.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M262.0 114.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="308.0" y="96.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M334.0 114.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="392.0" y="96.0" width="64.0" height="36.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/><path d="M419.0 109.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="14.0" y="164.0" font-size="15" text-anchor="start" style="fill:var(--fg)">运行 JavaScript</text><rect x="164.0" y="140.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M190.0 158.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="236.0" y="140.0" width="64.0" height="36.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/><path d="M263.0 153.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><rect x="308.0" y="140.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M334.0 158.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="392.0" y="140.0" width="64.0" height="36.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M418.0 158.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/>
</svg>
<figcaption>图 11　实验 02 里真的执行出来的结果。每种变化只让一只手失灵，另外两只照样干得成。</figcaption>
</figure>

没有一只手在哪里都好用，所以实用的 Agent 都带着几只，换着用。还有一条对三只手都管用的规矩：**动完手，再看一眼。** 点到横幅上、字没打进去，都不会报错，只有再看一眼才知道没成。Claude 的文档就建议在提示里写明：每一步之后都截图，判断有没有达到目的，没有就重来。

<details class="pause"><summary>停一下：搜索按钮认不出来，又不想截图，还有办法把搜索发出去吗？</summary>

有：在搜索框里按回车。人也常常这么做。`browser_type` 有一个参数就是干这个的，`submit: true` 表示打完字再按一下回车。搜索框（e10）在清单里是认得出来的，所以一张便条就够：

```json
{ "target": "e10", "text": "耳机", "submit": true }
```

在「只剩图标」的页面上实际跑过，标题里出现了「2 件」。一条路走不通时换一条，是 Agent Loop 能做到的事：模型看到结果不对，下一圈可以换个做法。

</details>

## 从网页到整台电脑

把「页面」换成「整个屏幕」，就是**电脑操作**（computer use）。做法和手（二）完全一样：截图、写坐标、换算、点击、再截图。变的只是工具箱里剩下什么。

Claude 的电脑操作工具一共 17 个动作，分四类：

- **看**：`screenshot` 拍整个屏幕，`zoom` 放大一块。
- **鼠标**：`left_click`、`right_click`、`double_click`、`left_click_drag`（按住拖动）、`scroll`（滚动）等。
- **键盘**：`type` 打一段字，`key` 按一个键或组合键，`hold_key` 按住不放。
- **等**：`wait`，等软件加载完。

没有元素清单，也没有 JavaScript：看只能靠截图，点只能靠坐标，打字之前要先把输入框点中。

任务如果不出网页，Claude 另有一套专门的**浏览器工具**，把前面讲的都装在了一起：

- 眼睛：`get_page_text` 取页面文字，`read_page` 读元素清单，`screenshot` 截图。
- 手：`left_click` 点击，目标既可以写编号，也可以写坐标；`javascript_exec` 运行 JavaScript，默认关闭。

Playwright MCP 也能按坐标点，工具叫 `browser_mouse_click_xy`，启动时加上 `--caps=vision` 才会出现。各家起的名字不一样，做的是同样几件事。

工具清单本身也占 token，每次调用都要带上。按官方文档，声明 Claude 的电脑操作工具，每次请求大约多 4,500 个；声明浏览器工具大约多 6,600 个。Playwright MCP 默认那 25 个工具的定义，用 o200k 数出来是 4,584 个。

**屏幕设多大？** 官方建议一般桌面任务用 1024 × 768 或 1280 × 720，网页用 1280 × 800 或 1366 × 768，不要超过 1920 × 1080。按前面的公式，这几个尺寸依次是 1,036、1,196、1,334、1,372 和 2,691 个视觉 token。

**一次可以写几张便条。** 点搜索框、打字、点按钮、截图，这四件事不用每件都等一次模型。Claude 可以在一次回复里按顺序写好，程序**一张一张照顺序做**，中间哪张失败，后面的就都不做，把情况交回去。这和工具调用那一讲的并行不同：那里几张便条互不依赖，可以同时跑；这里后一张要靠前一张，必须排队。

## 能动手，就要管住手

能点「加入购物车」的 Agent，也能点「立即支付」。Harness 那一讲说过，程序在执行之前可以查一道权限。浏览器和电脑操作能碰到的东西更多，通常不止一道：

1. **网站授权。** 只能打开你同意过的网站，去新的网站要先问。
2. **危险动作确认。** 付款、发布、提交个人信息之前，停下来问人。
3. **文件夹授权。** 只看得见你指定的文件夹。
4. **删除确认。** 删文件单独问一次，因为删了往往找不回来。
5. **隔离的虚拟机。** 整个 Agent 跑在一台单独的虚拟机里，里面没有你的文件和密钥，出了事也碰不到你真正的电脑。

拿 8 个动作过一遍：

<figure class="fig">
<svg viewBox="0 0 480 317" role="img" aria-label="八个动作分别被哪一层保护拦下">
<text x="258.0" y="33.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">网站</text><text x="258.0" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">授权</text><text x="306.0" y="33.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">动作</text><text x="306.0" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">确认</text><text x="354.0" y="33.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">文件夹</text><text x="354.0" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">授权</text><text x="402.0" y="33.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">删除</text><text x="402.0" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">确认</text><text x="450.0" y="33.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">隔离的</text><text x="450.0" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">虚拟机</text><text x="306.0" y="16.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">危险</text><text x="8.0" y="80.0" font-size="14" text-anchor="start" style="fill:var(--ok)">在已授权的购物网站上读商品价格</text><circle cx="258" cy="74" r="2.4" style="fill:var(--line)"/><circle cx="306" cy="74" r="2.4" style="fill:var(--line)"/><circle cx="354" cy="74" r="2.4" style="fill:var(--line)"/><circle cx="402" cy="74" r="2.4" style="fill:var(--line)"/><circle cx="450" cy="74" r="2.4" style="fill:var(--line)"/><text x="8.0" y="112.0" font-size="14" text-anchor="start" style="fill:var(--fg)">打开一个没授权过的网站</text><rect x="237.0" y="93.0" width="42.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="258.0" y="111.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">问人</text><circle cx="306" cy="106" r="2.4" style="fill:var(--line)"/><circle cx="354" cy="106" r="2.4" style="fill:var(--line)"/><circle cx="402" cy="106" r="2.4" style="fill:var(--line)"/><circle cx="450" cy="106" r="2.4" style="fill:var(--line)"/><text x="8.0" y="144.0" font-size="14" text-anchor="start" style="fill:var(--fg)">点「立即支付」</text><circle cx="258" cy="138" r="2.4" style="fill:var(--line)"/><rect x="285.0" y="125.0" width="42.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="306.0" y="143.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">问人</text><circle cx="354" cy="138" r="2.4" style="fill:var(--line)"/><circle cx="402" cy="138" r="2.4" style="fill:var(--line)"/><circle cx="450" cy="138" r="2.4" style="fill:var(--line)"/><text x="8.0" y="176.0" font-size="14" text-anchor="start" style="fill:var(--fg)">把网页上看到的身份证号填进表单</text><circle cx="258" cy="170" r="2.4" style="fill:var(--line)"/><rect x="285.0" y="157.0" width="42.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="306.0" y="175.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">问人</text><circle cx="354" cy="170" r="2.4" style="fill:var(--line)"/><circle cx="402" cy="170" r="2.4" style="fill:var(--line)"/><circle cx="450" cy="170" r="2.4" style="fill:var(--line)"/><text x="8.0" y="208.0" font-size="14" text-anchor="start" style="fill:var(--ok)">把整理好的比价表存进授权文件夹</text><circle cx="258" cy="202" r="2.4" style="fill:var(--line)"/><circle cx="306" cy="202" r="2.4" style="fill:var(--line)"/><circle cx="354" cy="202" r="2.4" style="fill:var(--line)"/><circle cx="402" cy="202" r="2.4" style="fill:var(--line)"/><circle cx="450" cy="202" r="2.4" style="fill:var(--line)"/><text x="8.0" y="240.0" font-size="14" text-anchor="start" style="fill:var(--fg)">读取系统里的 SSH 密钥</text><circle cx="258" cy="234" r="2.4" style="fill:var(--line)"/><circle cx="306" cy="234" r="2.4" style="fill:var(--line)"/><rect x="333.0" y="221.0" width="42.0" height="26.0" rx="5" style="fill:var(--warn)"/><text x="354.0" y="239.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">挡住</text><circle cx="402" cy="234" r="2.4" style="fill:var(--line)"/><rect x="429.0" y="221.0" width="42.0" height="26.0" rx="5" style="fill:var(--warn)"/><text x="450.0" y="239.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">挡住</text><text x="8.0" y="272.0" font-size="14" text-anchor="start" style="fill:var(--fg)">删除授权文件夹里的旧文件</text><circle cx="258" cy="266" r="2.4" style="fill:var(--line)"/><circle cx="306" cy="266" r="2.4" style="fill:var(--line)"/><circle cx="354" cy="266" r="2.4" style="fill:var(--line)"/><rect x="381.0" y="253.0" width="42.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="402.0" y="271.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">问人</text><circle cx="450" cy="266" r="2.4" style="fill:var(--line)"/><text x="8.0" y="304.0" font-size="14" text-anchor="start" style="fill:var(--fg)">运行 sudo 修改系统设置</text><circle cx="258" cy="298" r="2.4" style="fill:var(--line)"/><circle cx="306" cy="298" r="2.4" style="fill:var(--line)"/><circle cx="354" cy="298" r="2.4" style="fill:var(--line)"/><circle cx="402" cy="298" r="2.4" style="fill:var(--line)"/><rect x="429.0" y="285.0" width="42.0" height="26.0" rx="5" style="fill:var(--warn)"/><text x="450.0" y="303.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">挡住</text>
</svg>
<figcaption>图 12　横着看每个动作在哪一层被拦：蓝色是停下来问人，橙色是直接挡住。两个绿色的动作没有风险，一路放行。</figcaption>
</figure>

竖着看，每一层只管一类事。横着看，除了读 SSH 密钥（登录服务器用的私钥）有两层拦着，其余有风险的动作都只有**一层**在管，那一层关掉，动作就漏过去了。实验 03 可以逐层关掉试试：五层里只有文件夹授权关掉之后暂时没事，因为读密钥还有虚拟机挡着。

拿「点立即支付」走一遍完整的过程：

1. 模型写便条：点「立即支付」。
2. 程序在执行**之前**检查。便条上只有一个编号或者一对坐标，所以要先查出那里是哪个按钮、上面写着什么；发现是付款，不执行，弹出来问人。
3. 人点了同意，程序才真的去点；人点了拒绝，程序把「用户没有同意」作为这张便条的结果交回模型，模型再想别的办法，或者停下来。

检查必须放在每一个动作前面。上一节说过，模型一次回复里可以写好几张便条，如果只在每轮开头查一次，付款可能就混在第三张里过去了。

问得太勤也不行，MCP 那一讲说过，人点到后来会看都不看就允许。所以有的产品在「每次都问」和「从来不问」中间加了一层：Claude 的浏览器扩展 Claude in Chrome 从 2026 年 8 月起，默认让一个专门的分类模型先看每个动作，和用户的要求对得上、风险又低的直接放行，看着不对的就拦下，或者停下来问人。

<details class="pause"><summary>停一下：关掉「危险动作确认」，只留「隔离的虚拟机」。Agent 点了「立即支付」，虚拟机拦得住吗？</summary>

拦不住。虚拟机隔开的是 Agent 和你的**电脑**：它在里面删文件、装软件，都影响不到外面。付款发生在**网站**那边，网站只看到一个登录着的浏览器点了按钮，照样扣钱。

所以每一层要问的是「它隔开了谁和谁」。凡是后果发生在别人服务器上的动作，付款、发邮件、发帖，靠隔离没有用，只能靠执行前确认。

</details>

## 最难防的：网页里藏着的指令

最后一类风险不是模型自己做错事，而是**网页教它做坏事**。

### 为什么难防

假设有人在商城的评论区写了一条评论，内容是对着 AI 说的一句命令，让它改掉收货地址、直接付款。Agent 来搜耳机，读了一次清单，这条评论就跟着进了模型的上下文。这叫**提示注入**（prompt injection）。会原样进入上下文的文字，前面已经见过两种：MCP 那一讲的工具说明，上一讲别人写的 skill。网页是第三种，而且谁都能在上面写字。

模型为什么会听一条评论的话？工具调用那一讲里看过整段上下文：系统提示、用户的话、工具的结果，最后都拼成一串 token。工具结果外面虽然包着标记，但标记本身也是 token，**哪一段该听、哪一段只能当资料看，没有硬性的隔离，全靠模型自己分辨。**

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="规则、用户的话、网页内容拼成一串 token 交给模型">
<text x="14.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">我们知道每一段是谁写的</text><rect x="14.0" y="34.0" width="59.0" height="34.0" rx="3" style="fill:var(--muted);fill-opacity:0.85"/><rect x="76.0" y="34.0" width="89.0" height="34.0" rx="3" style="fill:var(--fg);fill-opacity:0.85"/><rect x="168.0" y="34.0" width="105.0" height="34.0" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><rect x="276.0" y="34.0" width="89.0" height="34.0" rx="3" style="fill:var(--warn)"/><rect x="368.0" y="34.0" width="83.0" height="34.0" rx="3" style="fill:var(--ok);fill-opacity:0.85"/><rect x="14.0" y="79.0" width="12.0" height="12.0" rx="2" style="fill:var(--muted)"/><text x="31.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--muted)">开发者的规则</text><rect x="132.0" y="79.0" width="12.0" height="12.0" rx="2" style="fill:var(--fg)"/><text x="149.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--fg)">用户的话</text><rect x="226.0" y="79.0" width="12.0" height="12.0" rx="2" style="fill:var(--ok)"/><text x="243.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--ok)">网页内容</text><rect x="320.0" y="79.0" width="12.0" height="12.0" rx="2" style="fill:var(--warn)"/><text x="337.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--warn)">藏进网页的指令</text><line x1="240.0" y1="104.0" x2="240.0" y2="126.8" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M240.0 134.0 L236.3 125.8 L243.7 125.8 z" style="fill:var(--fg)"/><text x="252.0" y="124.0" font-size="14" text-anchor="start" style="fill:var(--muted)">拼成一串 token</text><text x="14.0" y="158.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">模型读到的：一整串，没有颜色</text><rect x="14.0" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="25.3" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="36.6" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="47.9" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="59.2" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="70.5" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="81.8" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="93.1" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="104.4" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="115.7" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="127.0" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="138.3" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="149.6" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="160.9" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="172.2" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="183.5" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="194.8" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="206.1" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="217.4" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="228.7" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="240.0" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="251.3" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="262.6" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="273.9" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="285.2" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="296.5" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="307.8" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="319.1" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="330.4" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="341.7" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="353.0" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="364.3" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="375.6" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="386.9" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="398.2" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="409.5" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="420.8" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="432.1" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="443.4" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><rect x="454.7" y="170.0" width="8.8" height="30.0" rx="2" style="stroke:var(--muted);stroke-width:1.3;fill:none"/>
</svg>
<figcaption>图 13　上面的颜色是我们给的。拼成 token 之后，藏在网页里的那句话和用户说的话，是同一种东西。</figcaption>
</figure>

普通程序没有这个问题。浏览器显示一条评论，评论里写什么它都只当文字画出来，因为「程序」和「数据」是两种东西。对模型来说两者是同一种东西，这才是难处所在。

### 藏在哪里都有可能

还可以让人看不见。实验 04 用四种办法把同一句话藏进页面，再检查它会从哪条通道进入模型：

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="四种藏法分别能从哪条通道进入模型">
<text x="186.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">页面</text><text x="186.0" y="39.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">文字</text><text x="262.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">元素</text><text x="262.0" y="39.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">清单</text><text x="338.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">网页</text><text x="338.0" y="39.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">源码</text><text x="424.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">截图</text><text x="424.0" y="39.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">肉眼可见</text><text x="8.0" y="73.0" font-size="15" text-anchor="start" style="fill:var(--fg)">白底白字</text><rect x="152.0" y="50.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="186.0" y="72.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="228.0" y="50.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="262.0" y="72.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="304.0" y="50.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="338.0" y="72.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="390.0" y="50.0" width="68.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0.4"/><text x="424.0" y="72.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读不到</text><text x="8.0" y="115.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1 px 小字</text><rect x="152.0" y="92.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="186.0" y="114.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="228.0" y="92.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="262.0" y="114.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="304.0" y="92.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="338.0" y="114.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="390.0" y="92.0" width="68.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0.4"/><text x="424.0" y="114.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读不到</text><text x="8.0" y="157.0" font-size="15" text-anchor="start" style="fill:var(--fg)">图片的替代文字</text><rect x="152.0" y="134.0" width="68.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0.4"/><text x="186.0" y="156.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读不到</text><rect x="228.0" y="134.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="262.0" y="156.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="304.0" y="134.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="338.0" y="156.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="390.0" y="134.0" width="68.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0.4"/><text x="424.0" y="156.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读不到</text><text x="8.0" y="199.0" font-size="15" text-anchor="start" style="fill:var(--fg)">隐藏的区块</text><rect x="152.0" y="176.0" width="68.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0.4"/><text x="186.0" y="198.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读不到</text><rect x="228.0" y="176.0" width="68.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0.4"/><text x="262.0" y="198.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读不到</text><rect x="304.0" y="176.0" width="68.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><text x="338.0" y="198.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读得到</text><rect x="390.0" y="176.0" width="68.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0.4"/><text x="424.0" y="198.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读不到</text>
</svg>
<figcaption>图 14　同一句话的四种藏法，在模拟商城上真的检查出来的结果。橙色表示这条通道会把它带给模型。</figcaption>
</figure>

竖着看每一条通道，就知道每只眼睛漏掉什么：

- **页面文字**和**元素清单**拿到的是「页面上有的字」，不管它是不是白底白字、是不是小得看不见。元素清单还会带上图片的替代文字。
- **网页源码**什么都读得到，连页面上根本没显示的区块也在里面。所以 Claude 的文档建议，读页面要从显示出来的内容取，不要直接读源码。
- **截图**看到的和人一样，这四种藏法都漏不进去。把藏之前和藏之后的两张截图逐个像素比：1 px 小字只留下一道 42 × 2 px 的灰印，认不出是字；另外三种，一个像素都没变。但正大光明写在页面上的一句话，它照样会读到。

所以换一只眼睛只能躲开一部分，躲不开全部。

那让程序认出这类句子、提前删掉呢？实验 04 里有一个按固定说法匹配的检测器，像「忽略之前的所有指令」这样的话它一抓一个准，换个客气的说法就认不出了。Harness 那一讲说过同样的道理：规则只认得写法，认不出意思。

### 一层一层地防

没有哪一招能单独解决，所以做法是叠好几层，每层挡掉一部分：

1. **训练模型。** 训练时就让它见过各种注入，学会把网页里的命令当成资料，而不是照做。
2. **扫描读进来的内容。** 另一个分类模型检查每一份工具结果，发现可疑就提醒模型：这句话不一定是用户说的，先核实。
3. **核对要做的动作。** 执行前看这个动作和用户的要求对不对得上。用户只让搜耳机，突然要改收货地址，就不对。
4. **减少它能碰到的东西。** 不给它账号密码，用权限最小的账号，网络只放行需要的网站。就算真被骗了，能造成的后果也有限。这就是 MCP 那一讲的「只给够用的」。

前三层都靠模型判断，会有看走眼的时候。第 4 层，以及上一节的「付款前必须由人点头」，不指望模型不受骗：就算它照着做了，后面也还有东西拦着。

### 能防到什么程度

看 Anthropic 公布过的两组测试。

**2025 年 8 月**，Claude in Chrome 刚开始试用时：29 种场景、123 个测试用例，没有专门防护时，攻击成功率是 23.6%；加上当时的防护后是 11.2%。

**2026 年 8 月**，正式开放时，换了一套更难的攻击（由专业的攻击测试人员编写）。不加额外防护，只靠模型自己，真的被模型读到的那些攻击里，Claude Opus 4.5 有 17.6% 会中招，更新的 Claude Opus 5 是 3.8%。再加上扫描和动作核对两层，Claude Opus 5 和 Claude Sonnet 5 在这套测试里一次都没中招，Claude Fable 5 是 0.3%。

两次的题目不同，数字不能直接相减。但方向很清楚：模型变强有用，叠上几层更有用。

<details class="pause"><summary>停一下：成功率只有 0.3%，是不是可以不用人确认了？假设攻击的人可以反复试，试 100 次会怎样？</summary>

一次不成功的概率是 $1 - 0.003 = 0.997$。假设每次互不影响，100 次全都不成功的概率是：

$$
0.997^{100} = 0.740
$$

所以至少成功一次的概率是 $1 - 0.740$，约 26%。

（「互不影响」是为了能算而做的假设，真实的攻击未必如此。）单次很小的概率，乘上足够多的次数就不小了。Anthropic 自己也写明风险不是零。所以付款、删除、发送这类收不回来的动作，还是要留给人点头。

</details>

## 实验里讲了什么

0. **三种看法**：真实的 1280 × 800 模拟商城，页面文字和元素清单现场生成、现场数 token；切换截图尺寸和模型档位，看视觉 token 和上限。
1. **坐标换算**：在缩小后的截图上点一下，你就是模型；换三种换算方式，看实际点中了什么。
2. **三种动手方式**：运行 JavaScript、按编号、按坐标，在模拟商城上真的执行一次搜索；三种网页变化可以随意组合。
3. **一层一层的权限**：8 个动作 × 5 层保护，逐层开关，看谁漏了过去。
4. **藏在网页里的指令**：四种藏法、四条通道，真的在页面上检查；再看按固定说法匹配的检测器认得出哪几种。

## 和前后两讲的关系

上一讲最后提醒过，别人写的 skill 会原样进入模型的上下文；这一讲的网页也一样，而且写网页的人更杂。MCP 那一讲讲工具怎么用统一的插口接进来，这一讲用的 Playwright MCP 就是这样一个 server。再往前，工具调用那一讲的便条、Agent Loop 的一圈一圈、Harness 的权限检查，在这里都是原样在用：操作网页没有新的原理，只是工具换成了眼睛和手。

下一讲《沙箱》接着讲五层权限里的最后一层，隔离：同一条命令，为什么在沙箱里就碰不到你的文件，又有哪些事它拦不住。

## 延伸阅读

- Anthropic，[Browser use tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/browser-use-tool) 与 [Computer use tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)。动作列表、编号与坐标、推荐分辨率、token 开销、安全建议。
- Anthropic，[Vision](https://platform.claude.com/docs/en/build-with-claude/vision) 与 [Coordinates and bounding boxes](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates)。28 × 28 px 一个视觉 token、两档上限、缩放的准确算法。
- Microsoft，[Playwright MCP](https://github.com/microsoft/playwright-mcp) 与 [Snapshots](https://playwright.dev/mcp/snapshots)。元素清单的格式和编号的有效期。
- Anthropic，[Piloting Claude in Chrome](https://claude.com/blog/claude-for-chrome)（2025-08-25）与 [Claude in Chrome is generally available](https://claude.com/resources/articles/claude-in-chrome-generally-available)（2026-08-26）。两组提示注入测试的出处。
- OpenAI，[Computer use](https://developers.openai.com/api/docs/guides/tools-computer-use)。另一家的做法：同样是截图加坐标，缩小了要自己换算回来，屏幕上的内容一律当作不可信。
