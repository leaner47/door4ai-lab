---
title: "让模型写代码来调工具：二十次来回怎样变成一段程序"
description: "便条里除了写「调哪个工具」，还可以写一段程序，让程序去循环、相加、比较，只把结论交回来。用「第三季度谁的差旅超了预算？」从头走到尾：同一个任务逐张写便条要调 7 次模型，写成程序只要 2 次，12 行明细一行都没进上下文。再放大到 20 人、每人 100 行算两本账，看加法交给谁更可靠、程序写错了怎么改、它看不见什么、权限该查在哪，以及什么时候不该用。六个实验。"
pubDate: 2026-12-28
tags: ["Agent", "tool call", "代码执行", "上下文"]
lab: /labs/code-as-action/
series: ai-mastery
order: 121
---

<!-- 本文由 labs-src/code-as-action/toy.py 从 article.src.md 生成，图和数字都由脚本真的跑出来。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

工具调用那一讲里，一张便条只写一件事：调哪个工具，参数是什么。结果回来，整份放进上下文，模型读完再写下一张。

这一讲换一种便条：**里面写的是一段程序**。程序自己去调工具，自己循环、相加、比较，最后只把几行结论打印出来。模型读到的就是这几行，中间查到的东西它一行都没看见。

好处有三个：调模型的次数少了，进上下文的 token 少了，加法不再靠模型猜。代价也有三个：要有一个安全的地方跑这段代码，模型看不见原始数据，权限更难管。下面用一个小任务把它们一个个算清楚。

先约定叫法。模型外面那层，前面几讲叫「程序」或 harness，上一讲叫 host，这一讲一律叫 **harness**。「程序」专指模型写在便条里的那段代码。

## 一个查差旅的小任务

用户问：**「第三季度谁的差旅超了预算？」**

部门里 4 个人，每人这个季度报销了 3 笔差旅，单位都是元（数据是编的）：

| 姓名 | 级别 | 三笔差旅 | 合计 | 上限 |
| --- | --- | --- | --- | --- |
| 小林 | 普通员工 | 1,800 + 1,500 + 1,200 | 4,500 | 5,000 |
| 小陈 | 普通员工 | 2,600 + 1,900 + 1,100 | 5,600 | 5,000 |
| 老周 | 主管 | 3,000 + 2,800 + 1,900 | 7,700 | 8,000 |
| 阿敏 | 主管 | 4,200 + 2,500 + 1,800 | 8,500 | 8,000 |

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="四个人第三季度的三笔差旅和各自的上限">
<text x="8.0" y="42.0" font-size="16" text-anchor="start" font-weight="600"  style="fill:var(--fg)">小林</text><text x="8.0" y="61.0" font-size="13" text-anchor="start" style="fill:var(--muted)">普通员工</text><rect x="88.0" y="26.0" width="66.0" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="121.0" y="69.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,800</text><rect x="156.0" y="26.0" width="54.7" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="183.3" y="69.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,500</text><rect x="212.7" y="26.0" width="43.3" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="234.3" y="69.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,200</text><line x1="276.9" y1="19.0" x2="276.9" y2="57.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><text x="276.9" y="15.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">上限 5,000</text><text x="8.0" y="116.0" font-size="16" text-anchor="start" font-weight="600"  style="fill:var(--fg)">小陈</text><text x="8.0" y="135.0" font-size="13" text-anchor="start" style="fill:var(--muted)">普通员工</text><rect x="88.0" y="100.0" width="96.2" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="136.1" y="143.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2,600</text><rect x="186.2" y="100.0" width="69.8" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="221.1" y="143.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,900</text><rect x="258.0" y="100.0" width="39.6" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="277.8" y="143.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,100</text><rect x="276.9" y="100.0" width="20.7" height="26.0" rx="3" style="fill:var(--warn)"/><text x="304.6" y="118.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">超 600</text><line x1="276.9" y1="93.0" x2="276.9" y2="131.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><text x="276.9" y="89.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">上限 5,000</text><text x="8.0" y="190.0" font-size="16" text-anchor="start" font-weight="600"  style="fill:var(--fg)">老周</text><text x="8.0" y="209.0" font-size="13" text-anchor="start" style="fill:var(--muted)">主管</text><rect x="88.0" y="174.0" width="111.3" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="143.7" y="217.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3,000</text><rect x="201.3" y="174.0" width="103.8" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="253.2" y="217.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2,800</text><rect x="307.1" y="174.0" width="69.8" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="342.0" y="217.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,900</text><line x1="390.2" y1="167.0" x2="390.2" y2="205.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><text x="390.2" y="163.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">上限 8,000</text><text x="8.0" y="264.0" font-size="16" text-anchor="start" font-weight="600"  style="fill:var(--fg)">阿敏</text><text x="8.0" y="283.0" font-size="13" text-anchor="start" style="fill:var(--muted)">主管</text><rect x="88.0" y="248.0" width="156.7" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="166.3" y="291.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">4,200</text><rect x="246.7" y="248.0" width="92.4" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="292.9" y="291.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2,500</text><rect x="341.1" y="248.0" width="66.0" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:0.75"/><text x="374.1" y="291.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,800</text><rect x="390.2" y="248.0" width="16.9" height="26.0" rx="3" style="fill:var(--warn)"/><text x="414.1" y="266.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">超 500</text><line x1="390.2" y1="241.0" x2="390.2" y2="279.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><text x="390.2" y="237.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">上限 8,000</text>
</svg>
<figcaption>图 1　绿条是三笔差旅，下面是每笔多少元。竖线是这个人的上限，伸到竖线右边的橙色部分就是超出的钱。</figcaption>
</figure>

答案是两个人：小陈超了 $5{,}600 - 5{,}000 = 600$ 元，阿敏超了 $8{,}500 - 8{,}000 = 500$ 元。老周花得比小陈多，但他是主管，上限高，没超。

这张表是我们画的，模型一开始什么都没有。它手里有三个工具：

| 工具 | 说明（写给模型看的原文） |
| --- | --- |
| `get_team()` | 列出部门里的所有人。返回一个列表，每人有 name（姓名）和 level（级别）。 |
| `get_limits()` | 查每个级别一个季度的差旅上限，单位元。返回一个字典，键是级别，值是上限。 |
| `get_expenses(name)` | 查某个人第三季度的差旅报销明细，单位元。返回一个列表，每笔有 date（日期）、item（项目）、amount（金额）。 |

## 先用老办法：一张便条查一样

照 Agent Loop 那一讲的写法，模型一圈写一张便条：

```
第 1 次  模型：get_team()              harness 交回 4 个人的姓名和级别
第 2 次  模型：get_limits()            harness 交回两个级别的上限
第 3 次  模型：get_expenses("小林")    harness 交回 3 行明细
第 4 次  模型：get_expenses("小陈")    harness 交回 3 行明细
第 5 次  模型：get_expenses("老周")    harness 交回 3 行明细
第 6 次  模型：get_expenses("阿敏")    harness 交回 3 行明细
第 7 次  模型：第三季度有两个人超了预算：小陈超了 600 元，阿敏超了 500 元。
```

查了 6 次，加上最后的回答，一共调了 7 次模型。

一份明细长这样，3 行，75 个 token：

```json
[{"date": "2026-07-08", "item": "机票", "amount": 1800},
 {"date": "2026-07-10", "item": "酒店", "amount": 1500},
 {"date": "2026-09-16", "item": "高铁", "amount": 1200}]
```

模型没有记忆，每调一次，都要把到目前为止的全部内容再发给它一遍。把 7 次各读了多少画出来：

<figure class="fig">
<svg viewBox="0 0 480 289" role="img" aria-label="逐张写便条时，7 次模型调用各读了多少 token">
<text x="4.0" y="25.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 1 次</text><rect x="62.0" y="8.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><text x="200.5" y="25.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">338</text><text x="4.0" y="58.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 2 次</text><rect x="62.0" y="41.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><rect x="193.5" y="41.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="199.7" y="41.0" width="25.0" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><text x="233.1" y="58.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">422</text><text x="4.0" y="91.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 3 次</text><rect x="62.0" y="74.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><rect x="193.5" y="74.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="199.7" y="74.0" width="25.0" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="226.1" y="74.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="232.4" y="74.0" width="9.1" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><text x="249.9" y="91.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">465</text><text x="4.0" y="124.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 4 次</text><rect x="62.0" y="107.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><rect x="193.5" y="107.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="199.7" y="107.0" width="25.0" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="226.1" y="107.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="232.4" y="107.0" width="9.1" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="242.9" y="107.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="251.8" y="107.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><text x="292.6" y="124.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">575</text><text x="4.0" y="157.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 5 次</text><rect x="62.0" y="140.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><rect x="193.5" y="140.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="199.7" y="140.0" width="25.0" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="226.1" y="140.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="232.4" y="140.0" width="9.1" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="242.9" y="140.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="251.8" y="140.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="285.6" y="140.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="294.6" y="140.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><text x="335.4" y="157.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">685</text><text x="4.0" y="190.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 6 次</text><rect x="62.0" y="173.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><rect x="193.5" y="173.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="199.7" y="173.0" width="25.0" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="226.1" y="173.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="232.4" y="173.0" width="9.1" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="242.9" y="173.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="251.8" y="173.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="285.6" y="173.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="294.6" y="173.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="328.4" y="173.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="337.4" y="173.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><text x="378.2" y="190.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">795</text><text x="4.0" y="223.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 7 次</text><rect x="62.0" y="206.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><rect x="193.5" y="206.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="199.7" y="206.0" width="25.0" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="226.1" y="206.0" width="4.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="232.4" y="206.0" width="9.1" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="242.9" y="206.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="251.8" y="206.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="285.6" y="206.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="294.6" y="206.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="328.4" y="206.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="337.4" y="206.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="371.2" y="206.0" width="7.5" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="380.2" y="206.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok)"/><text x="421.0" y="223.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">905</text><text x="4.0" y="255.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">一共读了 4,185 个 token</text><rect x="4.0" y="270.0" width="13.0" height="13.0" rx="2" style="fill:var(--line)"/><text x="22.0" y="281.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">工具说明和问题</text><rect x="134.0" y="270.0" width="13.0" height="13.0" rx="2" style="fill:var(--accent)"/><text x="152.0" y="281.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">便条</text><rect x="198.0" y="270.0" width="13.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><text x="216.0" y="281.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">名单和上限</text><rect x="300.0" y="270.0" width="13.0" height="13.0" rx="2" style="fill:var(--ok)"/><text x="318.0" y="281.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">明细，一段是一个人</text>
</svg>
<figcaption>图 2　逐张写便条。每一行是一次模型调用读到的全部内容，右边是 token 数。</figcaption>
</figure>

（token 的数法和工具调用、Agent Loop 两讲一样：对话按 Qwen 的模板写成一串，用实验页的 o200k 分词器数。「模型」是按规则写便条的替身，工具和后面的程序是真的执行的。）

看标着「明细」的那几段绿色。从第 4 次开始，每次都多出一段，因为又多了一个人的明细。最后一次请求里，12 行明细全在。

可是为了回答这个问题，模型需要的只有两个名字和两个差额。12 行明细进了上下文，模型在心里把它们加了一遍，然后就再也用不到了。

## 一次多写几张，省下了什么

工具调用那一讲说过，互不依赖的调用可以在一次回复里一起写。这个任务可以并成 3 次：

1. 第 1 次，同时写 `get_team()` 和 `get_limits()`。
2. 第 2 次，知道有哪 4 个人了，同时写 4 张 `get_expenses`。
3. 第 3 次，回答。

<figure class="fig">
<svg viewBox="0 0 480 157" role="img" aria-label="一次写几张便条时，3 次模型调用各读了多少 token">
<text x="4.0" y="25.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 1 次</text><rect x="62.0" y="8.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><text x="200.5" y="25.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">338</text><text x="4.0" y="58.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 2 次</text><rect x="62.0" y="41.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><rect x="193.5" y="41.0" width="11.0" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="205.9" y="41.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><text x="246.8" y="58.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">457</text><text x="4.0" y="91.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 3 次</text><rect x="62.0" y="74.0" width="130.1" height="24.0" rx="2" style="fill:var(--line)"/><rect x="193.5" y="74.0" width="11.0" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="205.9" y="74.0" width="32.4" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><rect x="239.8" y="74.0" width="34.4" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="275.5" y="74.0" width="30.1" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="307.0" y="74.0" width="30.1" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="338.5" y="74.0" width="30.1" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="370.0" y="74.0" width="30.1" height="24.0" rx="2" style="fill:var(--ok)"/><text x="408.6" y="91.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">873</text><text x="4.0" y="123.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">一共读了 1,668 个 token</text><rect x="4.0" y="138.0" width="13.0" height="13.0" rx="2" style="fill:var(--line)"/><text x="22.0" y="149.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">工具说明和问题</text><rect x="134.0" y="138.0" width="13.0" height="13.0" rx="2" style="fill:var(--accent)"/><text x="152.0" y="149.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">便条</text><rect x="198.0" y="138.0" width="13.0" height="13.0" rx="2" style="fill:var(--ok);fill-opacity:0.4"/><text x="216.0" y="149.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">名单和上限</text><rect x="300.0" y="138.0" width="13.0" height="13.0" rx="2" style="fill:var(--ok)"/><text x="318.0" y="149.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">明细，一段是一个人</text>
</svg>
<figcaption>图 3　一次写几张，尺子和图 2 一样长。只剩 3 行，但最后一行还是那么长，四段绿色一段没少。</figcaption>
</figure>

次数从 7 降到 3，一共读的 token 从 4,185 降到 1,668，因为重读的次数少了。

但是对比图 2 和图 3 的最后一根：905 和 873，几乎一样长。**并行省的是来回，明细一行都没少。** 12 行还是要全部进上下文，加法还是模型来做。

要想让明细不进来，得让别人替模型看这 12 行，看完只说结论。

<details class="pause"><summary>停一下：能不能把 4 张 get_expenses 提前到第 1 次，和 get_team 一起写，变成 2 次？</summary>

不能。第 1 次写便条的时候，模型还不知道部门里有谁，<code>get_expenses</code> 的参数填不出来。它必须先看到 <code>get_team</code> 的结果。

并行只能合并「现在就写得出参数」的调用。后一步要用前一步的结果，就得多等一个来回。记住这一点，后面会看到程序不受这个限制。

</details>

## 换一种便条：里面写一段程序

给模型多加一个工具：

| 工具 | 说明（写给模型看的原文） |
| --- | --- |
| `run_code(code)` | 运行一段 Python 代码，返回它 print 出来的内容，出错时返回报错。代码里可以像调用普通函数一样调用其他工具，例如 `get_expenses("小林")`，拿到的就是列表或字典。 |

现在模型写的是这样一张便条。工具名是 `run_code`，参数只有一个，是一段文字：

```json
{"name": "run_code", "arguments": {"code":
  "team = get_team()\n
   limits = get_limits()\n
   for person in team:\n
       rows = get_expenses(person[\"name\"])\n
       total = 0\n
       for row in rows:\n
           total = total + row[\"amount\"]\n
       limit = limits[person[\"level\"]]\n
       if total > limit:\n
           print(person[\"name\"], total - limit)\n"}}
```

（为了好读，这里在每个 `\n` 后面真的换了一行。）`\n` 是换行，`\"` 是引号，把它们还原，就是下面这段 Python，一共 10 行：

```python
team = get_team()
limits = get_limits()
for person in team:
    rows = get_expenses(person["name"])
    total = 0
    for row in rows:
        total = total + row["amount"]
    limit = limits[person["level"]]
    if total > limit:
        print(person["name"], total - limit)
```

逐行读：

- 第 1、2 行，调两个工具，把结果记在 `team` 和 `limits` 里。`team` 是 4 个人的列表，`limits` 是「级别 → 上限」的字典。
- 第 3 行，对 `team` 里的每个人，把下面缩进的几行做一遍。
- 第 4 行，查这个人的明细。参数是 `person["name"]`，也就是**上一个工具返回的东西**。刚才说并行做不到的事，在程序里就是普通的一行。
- 第 5 到 7 行，从 0 开始，一笔一笔加起来。
- 第 8 行，按这个人的级别取出上限。
- 第 9、10 行，超了才打印：名字和超出多少。没超的人，什么都不打印。

程序里的 `get_team`、`get_limits`、`get_expenses` 就是原来那三个工具，只是写成了函数的样子。模型见过海量的代码，写这样一段循环对它来说很平常。

这种做法有好几个名字。2024 年的论文 CodeAct 叫它 code action（用代码当动作），Anthropic 和 OpenAI 的 API 都叫 programmatic tool calling（程序化工具调用），Cloudflare 叫 Code Mode。说的是同一件事。

## 程序跑到工具那一行，会停一下

harness 收到便条，把代码拿去跑。跑到第 1 行 `get_team()` 时，程序自己并没有员工名单，它得问外面。于是：

1. 程序在这一行**暂停**，告诉 harness：我要调 `get_team`，没有参数。
2. harness 去执行真正的工具，拿到 4 个人。
3. harness 把结果交还给**程序**，程序从第 1 行接着往下走。

后面每遇到一个工具，都这样停一下、接着走。整个过程画出来是这样：

<figure class="fig">
<svg viewBox="0 0 480 390" role="img" aria-label="模型写好程序之后，程序六次停下来等工具，最后把两行结果交回模型">
<rect x="16.0" y="10.0" width="92.0" height="34.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="62.0" y="32.0" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">模型</text><rect x="174.0" y="10.0" width="124.0" height="34.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2;stroke-dasharray:5 4"/><text x="236.0" y="32.0" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--fg)">正在跑的程序</text><rect x="368.0" y="10.0" width="104.0" height="34.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="420.0" y="32.0" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--ok)">真正的工具</text><line x1="62.0" y1="44.0" x2="62.0" y2="78.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><line x1="62.0" y1="78.0" x2="62.0" y2="346.0" style="stroke:var(--line);stroke-width:2;stroke-dasharray:4 5;fill:none"/><line x1="62.0" y1="346.0" x2="62.0" y2="382.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><line x1="236.0" y1="44.0" x2="236.0" y2="358.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><line x1="420.0" y1="44.0" x2="420.0" y2="358.0" style="stroke:var(--line);stroke-width:2;stroke-dasharray:4 5;fill:none"/><line x1="66.0" y1="72.0" x2="224.0" y2="72.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M231.0 72.0 L222.8 75.7 L222.8 68.3 z" style="fill:var(--accent)"/><text x="149.0" y="65.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">便条：10 行程序</text><line x1="241.0" y1="100.0" x2="408.0" y2="100.0" style="stroke:var(--accent);stroke-width:1.7;fill:none"/><path d="M415.0 100.0 L406.8 103.7 L406.8 96.3 z" style="fill:var(--accent)"/><text x="328.0" y="95.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">get_team()</text><line x1="415.0" y1="120.0" x2="248.0" y2="120.0" style="stroke:var(--ok);stroke-width:1.7;fill:none"/><path d="M241.0 120.0 L249.2 116.3 L249.2 123.7 z" style="fill:var(--ok)"/><text x="328.0" y="115.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">4 个人</text><line x1="241.0" y1="141.0" x2="408.0" y2="141.0" style="stroke:var(--accent);stroke-width:1.7;fill:none"/><path d="M415.0 141.0 L406.8 144.7 L406.8 137.3 z" style="fill:var(--accent)"/><text x="328.0" y="136.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">get_limits()</text><line x1="415.0" y1="161.0" x2="248.0" y2="161.0" style="stroke:var(--ok);stroke-width:1.7;fill:none"/><path d="M241.0 161.0 L249.2 157.3 L249.2 164.7 z" style="fill:var(--ok)"/><text x="328.0" y="156.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">2 个上限</text><line x1="241.0" y1="182.0" x2="408.0" y2="182.0" style="stroke:var(--accent);stroke-width:1.7;fill:none"/><path d="M415.0 182.0 L406.8 185.7 L406.8 178.3 z" style="fill:var(--accent)"/><text x="328.0" y="177.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">get_expenses("小林")</text><line x1="415.0" y1="202.0" x2="248.0" y2="202.0" style="stroke:var(--ok);stroke-width:1.7;fill:none"/><path d="M241.0 202.0 L249.2 198.3 L249.2 205.7 z" style="fill:var(--ok)"/><text x="328.0" y="197.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">3 行明细</text><line x1="241.0" y1="223.0" x2="408.0" y2="223.0" style="stroke:var(--accent);stroke-width:1.7;fill:none"/><path d="M415.0 223.0 L406.8 226.7 L406.8 219.3 z" style="fill:var(--accent)"/><text x="328.0" y="218.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">get_expenses("小陈")</text><line x1="415.0" y1="243.0" x2="248.0" y2="243.0" style="stroke:var(--ok);stroke-width:1.7;fill:none"/><path d="M241.0 243.0 L249.2 239.3 L249.2 246.7 z" style="fill:var(--ok)"/><text x="328.0" y="238.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">3 行明细</text><line x1="241.0" y1="264.0" x2="408.0" y2="264.0" style="stroke:var(--accent);stroke-width:1.7;fill:none"/><path d="M415.0 264.0 L406.8 267.7 L406.8 260.3 z" style="fill:var(--accent)"/><text x="328.0" y="259.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">get_expenses("老周")</text><line x1="415.0" y1="284.0" x2="248.0" y2="284.0" style="stroke:var(--ok);stroke-width:1.7;fill:none"/><path d="M241.0 284.0 L249.2 280.3 L249.2 287.7 z" style="fill:var(--ok)"/><text x="328.0" y="279.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">3 行明细</text><line x1="241.0" y1="305.0" x2="408.0" y2="305.0" style="stroke:var(--accent);stroke-width:1.7;fill:none"/><path d="M415.0 305.0 L406.8 308.7 L406.8 301.3 z" style="fill:var(--accent)"/><text x="328.0" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">get_expenses("阿敏")</text><line x1="415.0" y1="325.0" x2="248.0" y2="325.0" style="stroke:var(--ok);stroke-width:1.7;fill:none"/><path d="M241.0 325.0 L249.2 321.3 L249.2 328.7 z" style="fill:var(--ok)"/><text x="328.0" y="320.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">3 行明细</text><line x1="231.0" y1="352.0" x2="73.0" y2="352.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M66.0 352.0 L74.2 348.3 L74.2 355.7 z" style="fill:var(--warn)"/><text x="149.0" y="345.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">小陈 600，阿敏 500</text><text x="72.0" y="196.0" font-size="14" text-anchor="start" style="fill:var(--muted)">这一段时间</text><text x="72.0" y="216.0" font-size="14" text-anchor="start" style="fill:var(--muted)">模型没有</text><text x="72.0" y="236.0" font-size="14" text-anchor="start" style="fill:var(--muted)">被调用</text><text x="72.0" y="379.0" font-size="14" text-anchor="start" style="fill:var(--accent)">第 2 次调用：写回答</text>
</svg>
<figcaption>图 4　从上往下是时间。蓝箭头是请求，绿箭头是结果。六份结果都只回到中间那一列，最后只有橙色的两行回到模型。</figcaption>
</figure>

看绿色的箭头，一共 6 次，每一次都停在中间那一列。它们没有一次走到模型那边。从模型写完便条，到收到最后两行，它一次都没有被调用。

程序走完小林和小陈这两个人时，各个变量依次是多少：

| 执行到 | 小林 | 小陈 |
| --- | --- | --- |
| 第 5 行 `total` | $0$ | $0$ |
| 第 7 行，加第 1 笔 | $1{,}800$ | $2{,}600$ |
| 第 7 行，加第 2 笔 | $3{,}300$ | $4{,}500$ |
| 第 7 行，加第 3 笔 | $4{,}500$ | $5{,}600$ |
| 第 8 行 `limit` | $5{,}000$ | $5{,}000$ |
| 第 9 行 `total > limit` | 不成立 | 成立 |
| 第 10 行打印 | 不执行 | `小陈 600` |

老周和阿敏同样各走一遍：$7{,}700 > 8{,}000$ 不成立，$8{,}500 > 8{,}000$ 成立，打印 `阿敏 500`。

## 交回模型的只有两行

程序结束，harness 把它**打印过的内容**作为这张便条的结果，放进上下文：

```
小陈 600
阿敏 500
```

模型第 2 次被调用，读到这两行，写出回答：「第三季度有两个人超了预算：小陈超了 600 元，阿敏超了 500 元。」

<figure class="fig">
<svg viewBox="0 0 480 124" role="img" aria-label="写一段程序时，2 次模型调用各读了多少 token">
<text x="4.0" y="25.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 1 次</text><rect x="62.0" y="8.0" width="173.6" height="24.0" rx="2" style="fill:var(--line)"/><text x="244.0" y="25.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">450</text><text x="4.0" y="58.5" font-size="14" text-anchor="start" style="fill:var(--fg)">第 2 次</text><rect x="62.0" y="41.0" width="173.6" height="24.0" rx="2" style="fill:var(--line)"/><rect x="237.0" y="41.0" width="40.6" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="279.0" y="41.0" width="7.2" height="24.0" rx="2" style="fill:var(--warn)"/><text x="294.6" y="58.5" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">580</text><text x="4.0" y="90.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">一共读了 1,030 个 token</text><rect x="4.0" y="105.0" width="13.0" height="13.0" rx="2" style="fill:var(--line)"/><text x="22.0" y="116.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">工具说明和问题</text><rect x="134.0" y="105.0" width="13.0" height="13.0" rx="2" style="fill:var(--accent)"/><text x="152.0" y="116.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">便条，里面是程序</text><rect x="270.0" y="105.0" width="13.0" height="13.0" rx="2" style="fill:var(--warn)"/><text x="288.0" y="116.5" font-size="13.5" text-anchor="start" style="fill:var(--muted)">程序打印的两行</text>
</svg>
<figcaption>图 5　写一段程序，还是同一把尺子。看第 2 次：蓝色是程序，后面那一小条橙色就是结果的全部。</figcaption>
</figure>

开头的灰色比图 2 长 $450 - 338 = 112$ 个 token，因为多了 `run_code` 的说明。便条也长得多，这段程序有 108 个 token。绿色没有了，换成橙色的一小条：程序打印的两行，连同包着它的标记，22 个 token。

三种做法放在一起：

| | 调模型 | 进上下文的明细 | 一共读 | 一共写 |
| --- | --- | --- | --- | --- |
| 逐张写 | 7 次 | 12 行 | 4,185 | 150 |
| 一次写几张 | 3 次 | 12 行 | 1,668 | 150 |
| 写一段程序 | 2 次 | 0 行 | 1,030 | 134 |

工具被执行的次数，三种做法都是 6 次，谁也没少查。区别在于查到的东西交给了谁。写的 token 也没有变多：六张便条 124 个，一段程序 108 个，加上同一句回答的 26 个，就是表里的 150 和 134。

不过在这么小的任务上，1,668 和 1,030 差得不算多。12 行明细一共才 $12 \times 25 = 300$ 个 token，光是开头那段工具说明和问题就有 338 个，比它还长。差距要等数据多起来才拉得开。

## 两本账：人和行数多了以后

把任务放大：20 个人，每人 100 行。每行还是 25 个 token，这是上面数出来的（3 行 75 个，$75 \div 3 = 25$）。

一个人的明细叫一份，一份是 $100 \times 25 = 2{,}500$ 个 token。20 份就是 $20 \times 2{,}500 = 50{,}000$ 个。

**第一本账：调几次模型。**

- 逐张写：名单 1 次，上限 1 次，每人 1 次，回答 1 次，一共 $1 + 1 + 20 + 1 = 23$ 次。
- 一次写几张：还是 3 次。
- 写程序：还是 2 次。便条里的程序一个字都不用改，第 3 行的 `for` 自己会多转几圈。

**第二本账：明细被读了多少 token。** 先回到 4 个人，数「份」。逐张写的时候，小林的明细第 3 次查到，从第 4 次到第 7 次，每次都要再读一遍，一共被读 4 次；小陈的 3 次，老周的 2 次，阿敏的 1 次：

<figure class="fig">
<svg viewBox="0 0 480 192" role="img" aria-label="三种做法里，四个人的明细各被读了几遍">
<text x="4.0" y="20.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">逐张写：10 份</text><text x="82.0" y="53.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">小林</text><text x="122.0" y="53.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">小陈</text><text x="162.0" y="53.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">老周</text><text x="202.0" y="53.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">阿敏</text><text x="4.0" y="82.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 4 次</text><rect x="64.0" y="64.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="105.0" y="65.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="145.0" y="65.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="185.0" y="65.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="4.0" y="112.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 5 次</text><rect x="64.0" y="94.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="104.0" y="94.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="145.0" y="95.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="185.0" y="95.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="4.0" y="142.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 6 次</text><rect x="64.0" y="124.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="104.0" y="124.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="144.0" y="124.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="185.0" y="125.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="4.0" y="172.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 7 次</text><rect x="64.0" y="154.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="104.0" y="154.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="144.0" y="154.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><rect x="184.0" y="154.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><text x="248.0" y="20.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">一次写几张：4 份</text><text x="248.0" y="82.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 3 次</text><text x="326.0" y="53.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">小林</text><rect x="308.0" y="64.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><text x="366.0" y="53.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">小陈</text><rect x="348.0" y="64.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><text x="406.0" y="53.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">老周</text><rect x="388.0" y="64.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><text x="446.0" y="53.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">阿敏</text><rect x="428.0" y="64.0" width="36.0" height="26.0" rx="3" style="fill:var(--ok)"/><text x="248.0" y="138.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">写一段程序：0 份</text><text x="248.0" y="172.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 2 次</text><rect x="309.0" y="155.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="349.0" y="155.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="389.0" y="155.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="429.0" y="155.0" width="34.0" height="24.0" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.2"/>
</svg>
<figcaption>图 6　一个绿格子，是一个人的明细被读了一遍。横着看是一次模型调用里有谁的明细，竖着看是这个人的明细被读了几遍。</figcaption>
</figure>

绿格子是个楼梯，和 Agent Loop 那一讲算重发量时一样：$4 + 3 + 2 + 1 = 10$ 份，也就是 $4 \times 5 \div 2$。换成 20 个人：

$$
\begin{aligned}
20 + 19 + \cdots + 1 &= \frac{20 \times 21}{2} = 210\ \text{份} \\
210 \times 2{,}500 &= 525{,}000
\end{aligned}
$$

一次写几张，20 份一起进来，只在最后一次被读一遍，$20 \times 2{,}500 = 50{,}000$。写程序，0 份。

再看人数、行数各翻一倍时，这三个数怎么变：

| 明细被读的 token | 20 人，每人 100 行 | 人数翻倍 | 行数翻倍 |
| --- | --- | --- | --- |
| 逐张写 | 525,000 | 2,050,000 | 1,050,000 |
| 一次写几张 | 50,000 | 100,000 | 100,000 |
| 写一段程序 | 0 | 0 | 0 |

行数翻倍，每份从 2,500 变成 5,000，前两行都跟着翻倍。人数翻倍不一样：楼梯变高也变宽，份数从 210 变成 $40 \times 41 \div 2 = 820$，逐张写涨到 3.9 倍，一次写几张只涨到 2 倍。程序那一行始终是 0：明细再多，也只在程序和工具之间走。

<figure class="fig">
<svg viewBox="0 0 480 282" role="img" aria-label="人数从 1 到 20，三种做法一共读的 token">
<line x1="58.0" y1="236.0" x2="412.0" y2="236.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="241.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><line x1="58.0" y1="165.3" x2="412.0" y2="165.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="170.3" font-size="13" text-anchor="end" style="fill:var(--muted)">20 万</text><line x1="58.0" y1="94.7" x2="412.0" y2="94.7" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="99.7" font-size="13" text-anchor="end" style="fill:var(--muted)">40 万</text><line x1="58.0" y1="24.0" x2="412.0" y2="24.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="29.0" font-size="13" text-anchor="end" style="fill:var(--muted)">60 万</text><text x="58.0" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="146.5" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><text x="235.0" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10</text><text x="323.5" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">15</text><text x="412.0" y="255.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">20</text><polyline points="75.7,234.6 93.4,232.6 111.1,229.7 128.8,226.0 146.5,221.3 164.2,215.7 181.9,209.2 199.6,201.8 217.3,193.5 235.0,184.3 252.7,174.2 270.4,163.2 288.1,151.3 305.8,138.4 323.5,124.7 341.2,110.1 358.9,94.5 376.6,78.1 394.3,60.7 412.0,42.4" style="stroke:var(--ok);stroke-width:2.5;fill:none"/><polyline points="75.7,234.7 93.4,233.8 111.1,232.9 128.8,232.0 146.5,231.1 164.2,230.2 181.9,229.3 199.6,228.4 217.3,227.5 235.0,226.6 252.7,225.7 270.4,224.8 288.1,223.9 305.8,223.0 323.5,222.1 341.2,221.2 358.9,220.2 376.6,219.3 394.3,218.4 412.0,217.5" style="stroke:var(--ok);stroke-width:2.5;stroke-dasharray:7 5;fill:none"/><polyline points="75.7,235.6 93.4,235.6 111.1,235.6 128.8,235.6 146.5,235.6 164.2,235.6 181.9,235.6 199.6,235.6 217.3,235.6 235.0,235.6 252.7,235.6 270.4,235.6 288.1,235.6 305.8,235.6 323.5,235.6 341.2,235.6 358.9,235.6 376.6,235.6 394.3,235.6 412.0,235.6" style="stroke:var(--accent);stroke-width:3;fill:none"/><circle cx="412.0" cy="42.4" r="4.5" style="fill:var(--ok)"/><circle cx="412.0" cy="217.5" r="4.5" style="fill:var(--ok)"/><circle cx="412.0" cy="235.6" r="4.5" style="fill:var(--accent)"/><text x="403.0" y="38.4" font-size="14" text-anchor="end" font-weight="600"  style="fill:var(--ok)">547,803</text><text x="277.5" y="143.3" font-size="15" text-anchor="end" style="fill:var(--ok)">逐张写</text><text x="412.0" y="207.5" font-size="14" text-anchor="end" font-weight="600"  style="fill:var(--ok)">52,248</text><text x="252.7" y="216.7" font-size="15" text-anchor="middle" style="fill:var(--ok)">一次写几张</text><text x="421.0" y="232.6" font-size="15" text-anchor="start" style="fill:var(--accent)">写程序</text><text x="421.0" y="249.6" font-size="14" text-anchor="start" font-weight="600"  style="fill:var(--accent)">1,030</text><text x="412.0" y="274.0" font-size="14" text-anchor="end" style="fill:var(--muted)">人数，每人 100 行</text><text x="8.0" y="13.0" font-size="13" text-anchor="start" style="fill:var(--muted)">一共读的 token</text>
</svg>
<figcaption>图 7　每人 100 行，每行 25 个 token。绿色实线越来越陡，绿色虚线匀速往上，蓝线一直贴着横轴。</figcaption>
</figure>

图里的三条线把工具说明、便条、标记也都算上了。程序那条贴着横轴，20 人时一共读 1,030 个 token，一次写几张要 52,248，逐张写要 547,803。（这里假设不管多少人，超支的都只有 2 个。超支的人多了，打印的行数会跟着多，一行只有 5 个 token 左右。）

<details class="pause"><summary>停一下：Agent Loop 那一讲说，有了 prompt cache，重发的部分只收 0.05 倍的钱。逐张写还贵吗？</summary>

便宜很多，但有一块省不掉。按那一讲的倍率，第一次放进来的内容收 1.25 倍，之后重读收 0.05 倍。只算明细：

- 20 份第一次放进来：$50{,}000 \times 1.25 = 62{,}500$。
- 总共读 210 份，去掉第一次的 20 份，重读 190 份：$190 \times 2{,}500 \times 0.05 = 23{,}750$。

合计折合 86,250 个原价 token，比 525,000 少得多，大头变成了「第一次放进来」。cache 只能让重读打折，这 50,000 个 token 总要付一次，而且会一直占着上下文，后面聊别的事也得带着它们。写成程序，它们根本不进来。

</details>

## 加法交给谁做

前两种做法，最后都要模型对着明细做加法。模型做加法，是一个 token 一个 token 把数字写出来，每个 token 都是按概率挑的。大多数时候对，偶尔会错。

算一下偶尔有多要紧。假设每加一次，有千分之一的可能算错（这个数是示意的，真实的模型各不相同，也和数字长短有关）。加对一次的概率是 $0.999$，连着加对 $n$ 次，就是 $n$ 个 $0.999$ 相乘。

我们的小任务，一个人 3 笔，要加 2 次，4 个人一共 8 次：

$$
0.999^{8} \approx 0.992
$$

几乎不会错。可是一个人有 100 行，就要加 99 次；20 个人，$20 \times 99 = 1{,}980$ 次：

$$
\begin{aligned}
0.999^{99} &\approx 0.906 \\
0.999^{1{,}980} &\approx 0.138
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 258" role="img" aria-label="每次加法出错的可能是千分之一时，连加 n 次全对的概率">
<line x1="52.0" y1="212.0" x2="444.0" y2="212.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="217.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="52.0" y1="164.5" x2="444.0" y2="164.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="169.5" font-size="13" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="52.0" y1="117.0" x2="444.0" y2="117.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="122.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="52.0" y1="69.5" x2="444.0" y2="69.5" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="74.5" font-size="13" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="52.0" y1="22.0" x2="444.0" y2="22.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="45.0" y="27.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><text x="52.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="150.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">500</text><text x="248.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,000</text><text x="346.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1,500</text><text x="444.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2,000</text><polyline points="52.0,22.0 55.9,25.8 59.8,29.5 63.8,33.1 67.7,36.6 71.6,40.1 75.5,43.5 79.4,46.8 83.4,50.1 87.3,53.3 91.2,56.5 95.1,59.5 99.0,62.6 103.0,65.5 106.9,68.4 110.8,71.3 114.7,74.1 118.6,76.8 122.6,79.5 126.5,82.1 130.4,84.7 134.3,87.2 138.2,89.7 142.2,92.1 146.1,94.5 150.0,96.8 153.9,99.1 157.8,101.3 161.8,103.5 165.7,105.7 169.6,107.8 173.5,109.8 177.4,111.8 181.4,113.8 185.3,115.8 189.2,117.7 193.1,119.6 197.0,121.4 201.0,123.2 204.9,124.9 208.8,126.7 212.7,128.4 216.6,130.0 220.6,131.6 224.5,133.2 228.4,134.8 232.3,136.3 236.2,137.8 240.2,139.3 244.1,140.7 248.0,142.1 251.9,143.5 255.8,144.9 259.8,146.2 263.7,147.5 267.6,148.8 271.5,150.0 275.4,151.3 279.4,152.5 283.3,153.7 287.2,154.8 291.1,155.9 295.0,157.1 299.0,158.1 302.9,159.2 306.8,160.3 310.7,161.3 314.6,162.3 318.6,163.3 322.5,164.2 326.4,165.2 330.3,166.1 334.2,167.0 338.2,167.9 342.1,168.8 346.0,169.6 349.9,170.5 353.8,171.3 357.8,172.1 361.7,172.9 365.6,173.7 369.5,174.4 373.4,175.2 377.4,175.9 381.3,176.6 385.2,177.3 389.1,178.0 393.0,178.7 397.0,179.3 400.9,180.0 404.8,180.6 408.7,181.2 412.6,181.9 416.6,182.4 420.5,183.0 424.4,183.6 428.3,184.2 432.2,184.7 436.2,185.3 440.1,185.8 444.0,186.3" style="stroke:var(--fg);stroke-width:2.5;fill:none"/><line x1="52.0" y1="22.0" x2="444.0" y2="22.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><text x="267.6" y="41.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">程序：CPU 来加</text><circle cx="71.4" cy="39.9" r="5" style="fill:var(--fg)"/><text x="95.4" y="46.9" font-size="14" text-anchor="start" font-weight="600"  style="fill:var(--fg)">99 次，90.6%</text><circle cx="440.1" cy="185.8" r="5" style="fill:var(--fg)"/><text x="440.1" y="149.8" font-size="14" text-anchor="end" font-weight="600"  style="fill:var(--fg)">1,980 次，13.8%</text><text x="206.8" y="111.3" font-size="15" text-anchor="start" style="fill:var(--fg)">模型心算</text><text x="444.0" y="250.0" font-size="14" text-anchor="end" style="fill:var(--muted)">一共要加几次</text>
</svg>
<figcaption>图 8　往下弯的线是模型心算：每加一次有千分之一的可能出错，加得越多，全对的可能越小。顶上的蓝线是程序里的加法，金额是整数时，加多少次都一样。</figcaption>
</figure>

一个人的总数，十次里大约有一次是错的。20 个人的总数全对，只有 13.8% 的可能。

模型可以把每一步的中间结果都写出来，这样每一步更稳，但 1,980 步，每步哪怕只写 10 个 token，也要写将近两万个，又慢又贵。

程序里的 `total = total + row["amount"]` 是 CPU 在算。这里的金额都是整数，加 1,980 次和加 8 次一样不会错。风险换了地方：不再是「某一次加错」，而是「这段程序写错」。后一种好对付得多，因为要检查的是 10 行代码，不是 2,000 行明细，而且很多错误会自己跳出来，下一节就是一个。

（金额带角分时，先换成「分」再加。Python 的小数存的是近似值，`0.1 + 0.2` 会得到 `0.30000000000000004`，加得多了，正好等于上限的也可能被判成超了。）

## 程序写错了怎么办

假设模型一时写岔了，把第 7 行的 `row["amount"]` 写成了 `row["money"]`。明细里没有这个名字。

程序照样从第 1 行开始跑：查名单，查上限，查小林的明细，都正常。走到第 7 行，它在第一笔里找 `money`，找不到，停在这里。harness 把报错**原样**当作这张便条的结果交回去：

```
Traceback (most recent call last):
  File "<string>", line 7, in <module>
KeyError: 'money'
```

第 1 行是固定的开头。第 2 行说错在代码的第 7 行。第 3 行说是什么错：`KeyError` 的意思是「字典里没有这个名字」，后面跟着的就是那个名字。

模型读到它，回头看工具说明，里面写着「每笔有 date、item、amount」，于是把第 7 行改对，重写一张便条。

<figure class="fig">
<svg viewBox="0 0 480 310" role="img" aria-label="第一段程序在第 7 行报错，模型改一处再跑，第三次写回答">
<rect x="8.0" y="10.0" width="92.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="54.0" y="29.0" font-size="14" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">第 1 次</text><text x="54.0" y="46.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">写程序</text><line x1="102.0" y1="32.0" x2="129.0" y2="32.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M136.0 32.0 L127.8 35.7 L127.8 28.3 z" style="fill:var(--accent)"/><rect x="138.0" y="10.0" width="334.0" height="92.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4"/><text x="150.0" y="33.0" font-size="14.5" text-anchor="start" style="fill:var(--accent)">第 7 行：total + row["money"]</text><circle cx="162.0" cy="57.0" r="6" style="fill:var(--ok)"/><text x="162.0" y="82.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">名单</text><circle cx="198.0" cy="57.0" r="6" style="fill:var(--ok)"/><text x="198.0" y="82.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">上限</text><circle cx="234.0" cy="57.0" r="6" style="fill:var(--ok)"/><text x="234.0" y="82.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">小林</text><line x1="269.0" y1="50.0" x2="283.0" y2="64.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="269.0" y1="64.0" x2="283.0" y2="50.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="294.0" y="62.0" font-size="14" text-anchor="start" style="fill:var(--warn)">第 7 行 KeyError</text><line x1="138.0" y1="84.0" x2="54.0" y2="84.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="54.0" y1="84.0" x2="54.0" y2="127.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M54.0 134.0 L50.3 125.8 L57.7 125.8 z" style="fill:var(--warn)"/><text x="62.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--warn)">3 行报错</text><rect x="8.0" y="136.0" width="92.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="54.0" y="155.0" font-size="14" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">第 2 次</text><text x="54.0" y="172.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">改第 7 行</text><line x1="102.0" y1="158.0" x2="129.0" y2="158.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M136.0 158.0 L127.8 161.7 L127.8 154.3 z" style="fill:var(--accent)"/><rect x="138.0" y="136.0" width="334.0" height="92.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4"/><text x="150.0" y="159.0" font-size="14.5" text-anchor="start" style="fill:var(--accent)">第 7 行：total + row["amount"]</text><circle cx="162.0" cy="183.0" r="6" style="fill:var(--ok)"/><text x="162.0" y="208.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">名单</text><circle cx="198.0" cy="183.0" r="6" style="fill:var(--ok)"/><text x="198.0" y="208.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">上限</text><circle cx="234.0" cy="183.0" r="6" style="fill:var(--ok)"/><text x="234.0" y="208.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">小林</text><circle cx="270.0" cy="183.0" r="6" style="fill:var(--ok)"/><text x="270.0" y="208.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">小陈</text><circle cx="306.0" cy="183.0" r="6" style="fill:var(--ok)"/><text x="306.0" y="208.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">老周</text><circle cx="342.0" cy="183.0" r="6" style="fill:var(--ok)"/><text x="342.0" y="208.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">阿敏</text><line x1="138.0" y1="210.0" x2="54.0" y2="210.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="54.0" y1="210.0" x2="54.0" y2="249.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M54.0 256.0 L50.3 247.8 L57.7 247.8 z" style="fill:var(--warn)"/><text x="62.0" y="242.0" font-size="14" text-anchor="start" style="fill:var(--warn)">小陈 600，阿敏 500</text><rect x="8.0" y="258.0" width="92.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="54.0" y="277.0" font-size="14" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">第 3 次</text><text x="54.0" y="294.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">写回答</text>
</svg>
<figcaption>图 9　虚线框是程序在跑，绿点是它真的调过的工具，橙叉是停下的地方。橙色箭头是交回模型的内容。</figcaption>
</figure>

一共调了 3 次模型，比顺利时多 1 次。这和工具调用那一讲「把错误当成结果发回去」是同一个办法，只是现在错误是程序报的。

代价有多大？多读了 $1{,}774 - 1{,}030 = 744$ 个 token。加起来 1,774 个，比一次写几张的 1,668 还多：任务这么小，错一次就把省下的全赔进去了。不过多出来的是工具说明、两段程序和那三行报错，都不随数据变长。在 20 人、每人 100 行的任务上，多的还是这 744 个，和 50,000 比可以忽略。

还要留意图里第一段程序那三个绿点：名单、上限、小林的明细都已经查过了，重跑的时候又查了一遍。只是查一查，多查几次没关系。如果程序里有**发邮件**这样的动作，重跑就是重发，后面会专门说这个麻烦。

<details class="pause"><summary>停一下：如果 get_expenses 的说明里没写每笔有哪些字段，模型读到 KeyError: 'money' 之后该怎么办？</summary>

它只知道 <code>money</code> 不对，不知道对的叫什么。稳妥的办法是先写一段只有一行的程序，看一眼样子：

```python
print(get_expenses("小林")[0])
```

交回来的是第一笔，25 个 token：

```
{'date': '2026-07-08', 'item': '机票', 'amount': 1800}
```

看到字段叫 <code>amount</code>，再写正式的程序。这样又多调一次模型。

所以给程序用的工具，说明里一定要写清楚**返回什么**：是列表还是字典，每个字段叫什么、是什么类型。平时模型自己读结果，说明含糊一点，它看一眼就懂了；现在写代码的时候它还没看到结果，全靠说明。

</details>

## 代价一：代码得有个安全的地方跑

`run_code` 这个工具，harness 这边要怎么实现？能跑通的最短版本是这样：

```python
import contextlib, io, traceback

def run_code(code):
    room = {"get_team": get_team, "get_limits": get_limits,
            "get_expenses": get_expenses}    # ①
    out = io.StringIO()
    with contextlib.redirect_stdout(out):    # ②
        try:
            exec(code, room)    # ③
        except Exception:
            traceback.print_exc(limit=-1, file=out)    # ④
    return out.getvalue()    # ⑤
```

- **①** `room` 是一个字典，写着除了 Python 自带的，程序还认得哪些名字。这里放了三个工具。
- **②** 程序 `print` 的内容，本来会显示在屏幕上，这一行让它们改写进 `out`。
- **③** `exec` 把一段文字当作 Python 来执行，`room` 是另外交给它的那几个名字。代码里写到 `get_team()`，就是一次普通的函数调用，等它返回了才往下走，这就是前面说的「停一下」。
- **④** 程序出错，就把报错写进 `out`。`limit=-1` 表示只留最里面那一层，也就是上一节看到的三行。
- **⑤** 把 `out` 里的全部文字交回去。

把它接到 Agent Loop 那一讲的 `run_tool` 里，循环一行都不用改。这一讲的数字就是用这段代码跑出来的。

但它**不能直接上线**。`exec` 是在 harness 自己的进程里执行的，`room` 只能往里添名字，拦不住别的：Python 自带的 `open` 照样能用，能打开这台电脑上的任何文件。模型把一个路径写错，就可能覆盖掉不该动的东西；写出一个停不下来的 `while True`，harness 也跟着卡死。

所以真正的做法是给它一间**小房间**：

<figure class="fig">
<svg viewBox="0 0 480 286" role="img" aria-label="小房间里只有代码和变量，三扇门是三个工具，门外是 harness；文件、网络、别的程序都碰不到">
<rect x="10.0" y="34.0" width="250.0" height="172.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:3.5"/><text x="20.0" y="25.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">小房间</text><text x="24" y="64" font-size="13.5" font-family="ui-monospace,Menlo,Consolas,monospace" style="fill:var(--fg)">team = get_team()</text><text x="24" y="88" font-size="13.5" font-family="ui-monospace,Menlo,Consolas,monospace" style="fill:var(--fg)">limits = get_limits()</text><text x="24" y="112" font-size="13.5" font-family="ui-monospace,Menlo,Consolas,monospace" style="fill:var(--fg)">for person in team:</text><text x="48" y="136" font-size="13.5" font-family="ui-monospace,Menlo,Consolas,monospace" style="fill:var(--fg)">rows = get_expenses(…)</text><text x="48" y="160" font-size="13.5" font-family="ui-monospace,Menlo,Consolas,monospace" style="fill:var(--fg)">…</text><text x="24.0" y="192.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">变量：team、limits、total …</text><rect x="368.0" y="34.0" width="104.0" height="172.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:2"/><text x="420.0" y="64.0" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--fg)">harness</text><text x="420.0" y="92.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">查权限</text><text x="420.0" y="114.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">调真正的工具</text><text x="420.0" y="136.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">把结果送回</text><rect x="254" y="53" width="12" height="26" rx="2" style="fill:var(--ok)"/><line x1="270.0" y1="70.0" x2="357.0" y2="70.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><path d="M364.0 70.0 L355.8 73.7 L355.8 66.3 z" style="fill:var(--ok)"/><line x1="364.0" y1="79.0" x2="277.0" y2="79.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><path d="M270.0 79.0 L278.2 75.3 L278.2 82.7 z" style="fill:var(--ok)"/><text x="317.0" y="62.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">get_team</text><rect x="254" y="105" width="12" height="26" rx="2" style="fill:var(--ok)"/><line x1="270.0" y1="122.0" x2="357.0" y2="122.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><path d="M364.0 122.0 L355.8 125.7 L355.8 118.3 z" style="fill:var(--ok)"/><line x1="364.0" y1="131.0" x2="277.0" y2="131.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><path d="M270.0 131.0 L278.2 127.3 L278.2 134.7 z" style="fill:var(--ok)"/><text x="317.0" y="114.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">get_limits</text><rect x="254" y="157" width="12" height="26" rx="2" style="fill:var(--ok)"/><line x1="270.0" y1="174.0" x2="357.0" y2="174.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><path d="M364.0 174.0 L355.8 177.7 L355.8 170.3 z" style="fill:var(--ok)"/><line x1="364.0" y1="183.0" x2="277.0" y2="183.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><path d="M270.0 183.0 L278.2 179.3 L278.2 186.7 z" style="fill:var(--ok)"/><text x="317.0" y="166.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">get_expenses</text><line x1="52.0" y1="208.0" x2="52.0" y2="246.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><line x1="45.0" y1="220.0" x2="59.0" y2="234.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="45.0" y1="234.0" x2="59.0" y2="220.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><rect x="14.0" y="248.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="52.0" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">你的文件</text><line x1="136.0" y1="208.0" x2="136.0" y2="246.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><line x1="129.0" y1="220.0" x2="143.0" y2="234.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="129.0" y1="234.0" x2="143.0" y2="220.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><rect x="98.0" y="248.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="136.0" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">网络</text><line x1="220.0" y1="208.0" x2="220.0" y2="246.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><line x1="213.0" y1="220.0" x2="227.0" y2="234.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><line x1="213.0" y1="234.0" x2="227.0" y2="220.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><rect x="182.0" y="248.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="220.0" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">别的程序</text>
</svg>
<figcaption>图 10　绿色是墙上的三扇门，每一扇是一个工具，外面由 harness 接着。下面打叉的几样，房间里根本没有路通过去。</figcaption>
</figure>

房间里只有这段代码和它的变量。没有你的文件，没有网络，跑太久会被强行停下。墙上唯一的门是那几个工具，而且门外站着 harness：程序说要什么，由 harness 去办，办不办、给不给，harness 说了算。

各家的房间不一样，规矩差不多（2026-12-28 查的官方文档）：

- **OpenAI**：模型写的是 JavaScript，每段程序放进一个全新的、隔离的 V8（Chrome 里跑 JavaScript 的那个引擎）。没有网络，没有通用的文件系统，不能装包，也不能启动别的程序，只能通过开放给它的工具碰到外面。
- **Claude**：模型写的是 Python，在 Anthropic 管理的容器里跑，不能上网，只能碰到自己的工作目录。
- **smolagents**（Hugging Face 的开源框架）：默认就让模型写 Python。它自带一个重写过的 Python 解释器，没列入名单的 `import` 一律不许。官方文档同时提醒，在本机跑模型写的代码总有风险，要真正隔离，得换到 E2B、Docker 这类沙箱里去跑。

墙是怎么砌起来的，凭什么拦得住，留给《沙箱》那一讲。

## 代价二：模型没看见原始数据

12 行明细没进上下文，省了 token，也意味着**模型不知道里面有什么**。

把数据改一处：小林的第三笔不是高铁，而是一次在国外住的酒店，用美元结算，填表的人把「美元」写在了项目名里：

```json
{"date": "2026-09-16", "item": "酒店（美元）", "amount": 1200}
```

程序照跑不误。它只取 `amount`，加起来还是 $1{,}800 + 1{,}500 + 1{,}200 = 4{,}500$，没超过 5,000，什么都不打印。交回模型的仍然是那两行，回答仍然是「有两个人超了预算」。

可是 1,200 美元不是 1,200 元。按 1 美元换 7 元估一下（示意）：

$$
\begin{aligned}
1{,}800 + 1{,}500 + 1{,}200 \times 7 &= 11{,}700 \\
11{,}700 - 5{,}000 &= 6{,}700
\end{aligned}
$$

小林超了 6,700 元，是三个人里超得最多的，回答里却没有他。

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="小林第三笔是美元，程序照样当成 1,200 元相加，模型看不到这一行">
<text x="4.0" y="18.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">程序经手的 12 行</text><text x="4.0" y="48.0" font-size="14" text-anchor="start" style="fill:var(--fg)">小林</text><rect x="48.0" y="30.0" width="82.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="89.0" y="48.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">机票 1,800</text><rect x="136.0" y="30.0" width="82.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="177.0" y="48.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">酒店 1,500</text><rect x="224.0" y="30.0" width="150.0" height="26.0" rx="4" style="fill:var(--warn);fill-opacity:0.22"/><rect x="224.0" y="30.0" width="150.0" height="26.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="299.0" y="48.0" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--warn)">酒店（美元） 1,200</text><text x="384.0" y="48.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">合计 4,500</text><text x="4.0" y="80.0" font-size="14" text-anchor="start" style="fill:var(--fg)">小陈</text><rect x="48.0" y="62.0" width="82.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="89.0" y="80.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">机票 2,600</text><rect x="136.0" y="62.0" width="82.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="177.0" y="80.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">酒店 1,900</text><rect x="224.0" y="62.0" width="150.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="299.0" y="80.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">高铁 1,100</text><text x="384.0" y="80.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">合计 5,600</text><text x="4.0" y="112.0" font-size="14" text-anchor="start" style="fill:var(--fg)">老周</text><rect x="48.0" y="94.0" width="82.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="89.0" y="112.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">机票 3,000</text><rect x="136.0" y="94.0" width="82.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="177.0" y="112.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">酒店 2,800</text><rect x="224.0" y="94.0" width="150.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="299.0" y="112.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">高铁 1,900</text><text x="384.0" y="112.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">合计 7,700</text><text x="4.0" y="144.0" font-size="14" text-anchor="start" style="fill:var(--fg)">阿敏</text><rect x="48.0" y="126.0" width="82.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="89.0" y="144.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">机票 4,200</text><rect x="136.0" y="126.0" width="82.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="177.0" y="144.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">酒店 2,500</text><rect x="224.0" y="126.0" width="150.0" height="26.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.3"/><text x="299.0" y="144.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">高铁 1,800</text><text x="384.0" y="144.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">合计 8,500</text><line x1="205.0" y1="164.0" x2="205.0" y2="187.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M205.0 194.0 L201.3 185.8 L208.7 185.8 z" style="fill:var(--warn)"/><text x="216.0" y="184.0" font-size="14" text-anchor="start" style="fill:var(--warn)">print</text><text x="4.0" y="216.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">模型看到的 2 行</text><rect x="48.0" y="226.0" width="320.0" height="34.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="208.0" y="248.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">小陈 600　　阿敏 500</text>
</svg>
<figcaption>图 11　橙色那一格写着「美元」。程序只取了后面的 1,200，加完就过去了；模型那边连这一格存在过都不知道。</figcaption>
</figure>

如果 12 行都在上下文里，模型有机会看到「美元」两个字。现在它连小林报销过几笔都不知道，也就无从怀疑。**没有报错的错误，是这种做法最该防的。**

补救的办法是让程序多说几句：把不合预期的行也打印出来。在第 7 行后面加两行：

```python
        if row["item"] not in ["机票", "酒店", "高铁"] or row["amount"] > 10000:
            print("请核对", person["name"], row)
```

意思是：项目不是这三种常见的，或者单笔超过 10,000 元，就打印出来请模型看。这次交回来的变成：

```
请核对 小林 {'date': '2026-09-16', 'item': '酒店（美元）', 'amount': 1200}
小陈 600
阿敏 500
```

模型看见「美元」，就知道要去问汇率，或者提醒用户核对。正常的数据一行都不会多打，多花的只是便条里这两行代码，49 个 token。

这两行能拦住事先想得到的毛病，拦不住想不到的。所以数据陌生的时候，先让程序打印头几行，亲眼看看样子，再写正式的。

## 代价三：一次点头，放行了几次调用

Harness 那一讲说过，动手之前要过权限检查。一张便条一次调用，检查放在便条那里就行。现在一张便条里是一段程序，里面藏着好几次调用。

给任务加一句：「超了的人，发邮件提醒他。」多一个工具 `send_reminder(name, amount)`，程序的结尾改成：

```python
    if total > limit:
        send_reminder(person["name"], total - limit)
        print("已提醒", person["name"])
```

如果只在便条那里检查，用户看到的是一个问题：「允许运行这段代码吗？」点一下允许，里面 6 次查询、2 封邮件全放行了。

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="权限检查放在便条那里只问一次，八次调用全部放行；放在门口则六次查询自动放行，两封邮件逐封询问">
<text x="4.0" y="20.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">只在便条那里检查</text><rect x="4.0" y="50.0" width="70.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="39.0" y="77.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">一张便条</text><rect x="168.0" y="38.0" width="126.0" height="70.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8;stroke-dasharray:5 4"/><rect x="178.0" y="46.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="189.0" y="62.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="205.0" y="46.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="216.0" y="62.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="232.0" y="46.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="243.0" y="62.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="259.0" y="46.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="270.0" y="62.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="178.0" y="73.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="189.0" y="89.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="205.0" y="73.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="216.0" y="89.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="232.0" y="73.0" width="22.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="243.0" y="89.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">信</text><rect x="259.0" y="73.0" width="22.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="270.0" y="89.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">信</text><line x1="76.0" y1="72.0" x2="159.0" y2="72.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M166.0 72.0 L157.8 75.7 L157.8 68.3 z" style="fill:var(--accent)"/><rect x="108.0" y="52.0" width="26.0" height="36.0" rx="0" style="fill:var(--bg)"/><path d="M115 66 v-5 a6 6 0 0 1 12 0 v5" style="stroke:var(--fg);stroke-width:2;fill:none"/><rect x="112.0" y="66.0" width="18.0" height="14.0" rx="3" style="fill:var(--fg)"/><text x="121.0" y="98.0" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--fg)">问 1 次</text><line x1="296.0" y1="72.0" x2="359.0" y2="72.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M366.0 72.0 L357.8 75.7 L357.8 68.3 z" style="fill:var(--muted)"/><text x="372.0" y="66.0" font-size="14" text-anchor="start" style="fill:var(--ok)">6 次查询</text><text x="372.0" y="86.0" font-size="14" text-anchor="start" style="fill:var(--warn)">2 封邮件</text><text x="372.0" y="106.0" font-size="14" text-anchor="start" style="fill:var(--muted)">全都执行了</text><text x="4.0" y="170.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">在门口逐次检查</text><rect x="4.0" y="200.0" width="70.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="39.0" y="227.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">一张便条</text><rect x="168.0" y="188.0" width="126.0" height="70.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8;stroke-dasharray:5 4"/><rect x="178.0" y="196.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="189.0" y="212.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="205.0" y="196.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="216.0" y="212.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="232.0" y="196.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="243.0" y="212.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="259.0" y="196.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="270.0" y="212.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="178.0" y="223.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="189.0" y="239.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="205.0" y="223.0" width="22.0" height="22.0" rx="4" style="fill:var(--ok)"/><text x="216.0" y="239.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">查</text><rect x="232.0" y="223.0" width="22.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="243.0" y="239.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">信</text><rect x="259.0" y="223.0" width="22.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="270.0" y="239.5" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--bg)">信</text><line x1="76.0" y1="222.0" x2="159.0" y2="222.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M166.0 222.0 L157.8 225.7 L157.8 218.3 z" style="fill:var(--accent)"/><line x1="296.0" y1="206.0" x2="359.0" y2="206.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M366.0 206.0 L357.8 209.7 L357.8 202.3 z" style="fill:var(--ok)"/><text x="372.0" y="211.0" font-size="14" text-anchor="start" style="fill:var(--ok)">自动放行</text><line x1="296.0" y1="242.0" x2="359.0" y2="242.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M366.0 242.0 L357.8 245.7 L357.8 238.3 z" style="fill:var(--warn)"/><rect x="318.0" y="224.0" width="26.0" height="36.0" rx="0" style="fill:var(--bg)"/><path d="M325 238 v-5 a6 6 0 0 1 12 0 v5" style="stroke:var(--warn);stroke-width:2;fill:none"/><rect x="322.0" y="238.0" width="18.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="331.0" y="270.0" font-size="13.5" text-anchor="middle" font-weight="600"  style="fill:var(--warn)">问 2 次</text><text x="372.0" y="247.0" font-size="14" text-anchor="start" style="fill:var(--warn)">逐封点头</text>
</svg>
<figcaption>图 12　绿块是查询，橙块是发邮件，锁是停下来问你的地方。上面只在进房间之前问了一次，下面在每次出门时都看一眼。</figcaption>
</figure>

正确的位置是房间的门口。程序每次调工具都要停下来找 harness，harness 就在这里逐次检查：6 次查询只读，自动放行；2 次发邮件，每一封都停下来问。OpenAI 的文档也是这么要求的：哪怕调用来自一段程序，参数和权限也要逐次查，影响大的动作要先有人批准。

还有一个更麻烦的情况。假设老周的第三笔，表里写的是文字 `"1,900"`，不是数字。程序依次走：小林没超；小陈超了，邮件**发出去了**；老周加到第三笔，数字加文字，报错停下。模型把程序改好，从头重跑，小陈又超了，于是又收到一封一模一样的邮件。

```
第 1 段程序  小陈 5,600 > 5,000   发邮件：小陈 600
             老周 第 3 笔          TypeError: unsupported operand type(s) for +: 'int' and 'str'
第 2 段程序  小陈 5,600 > 5,000   发邮件：小陈 600    （又一封）
             阿敏 8,500 > 8,000   发邮件：阿敏 500
```

查询重做一遍没关系，发邮件、付钱、删东西重做一遍就是事故。简单的规矩是**先算，后动手**：

1. 程序里只放查询和计算，打印出「小陈 600」「阿敏 500」。算错了就重跑，随便重跑几次。
2. 模型读到结论，再写两张普通的便条 `send_reminder`，一张对应一封，逐封过权限。

这样做还有一个好处：等人点头的时候，没有一段程序卡在半路干等。Claude 的文档写明，暂停的代码大约 4 min 收不到结果，就会在代码里报超时。

如果动作必须放进程序里，就要让工具自己认得「这一封已经发过了」，做法在《Agent 跑到一半断电了》那一讲。

## 什么时候不该用

换一个问题：「小陈第三季度的差旅一共花了多少？」只要查一次。两种写法都是调 2 次模型：

| | 一共读 | 一共写 |
| --- | --- | --- |
| 一张普通便条 | 792 | 41 |
| 写一段程序 | 974 | 71 |

这次程序反而更费。多读的有两处：`run_code` 的说明占 112 个 token，两次请求各带一遍，是 224 个；程序那张便条比普通便条长 30 个，第 2 次要读进去。少读的只有一处：交回来的是一个总数，不是 3 行明细，短了 72 个。$224 + 30 - 72 = 182$，正好是 974 和 792 的差。

明细要多到第几行才划算？普通便条每多一行，多读 25 个 token；程序那边不变。现在差 182 个，$182 \div 25 = 7.28$，再多 8 行就反超了，也就是从第 11 行开始，光看读的 token，写程序更省。（写的 token 单价是读的 5 倍，Claude Sonnet 5.6 是每百万个 10 美元和 2 美元，2026-12-28 查。程序多写 30 个，按 5 倍折算是 150 个，加上 182 再除以 25，得 13.28，要再多 14 行，也就是从第 17 行开始才划算。）

除了数据量，更要看**下一步由谁来定**。对照 OpenAI 和 Anthropic 文档里给的建议，分成两栏：

| 适合写成程序 | 适合一张张写便条 |
| --- | --- |
| 同一种查询要对很多对象各做一遍 | 只查一次，结果又短 |
| 结果很多，可以按规则筛选、相加、排序、去重 | 每一步查什么，要读懂上一步的内容才能定 |
| 后一步的参数能从前一步的结果直接取出来 | 发邮件、付款、删除，要有人先点头 |
| 只需要结论 | 回答里要引用原文，或者要原样保留附件 |

一句话：**能写成规则的交给程序，要读懂内容才能判断的留给模型。**「金额超过上限吗」是规则，「这封投诉信语气重不重」不是。

<details class="pause"><summary>停一下：「把这 200 条用户评价读一遍，找出抱怨物流的，说说主要在抱怨什么」，适合写成程序吗？</summary>

不太适合。能写成规则的只有「评价里有没有『物流』两个字」，可是抱怨物流的人可能写「等了八天才到」，一个「物流」都没有；写了「物流很快」的反而是在夸。要分清楚，得读懂每一条。

可以拆开：程序负责取回 200 条、去掉重复和空白的，剩下的交给模型读。如果太长，装不进一个窗口，就分给几个子 Agent（各自另开一个上下文的助手）分头读，网关与编排那一讲会细说。

</details>

## API 里长什么样

以 Claude 的 API 为例。`tools` 里要加两样东西：一个执行代码的工具，以及在允许程序调用的工具上写明 `allowed_callers`：

```json
{
  "tools": [
    {"type": "code_execution_20260120", "name": "code_execution"},
    {"name": "get_team", "description": "…", "input_schema": { … },
     "allowed_callers": ["code_execution_20260120"]},
    {"name": "get_limits", "description": "…", "input_schema": { … },
     "allowed_callers": ["code_execution_20260120"]},
    {"name": "get_expenses", "description": "…", "input_schema": { … },
     "allowed_callers": ["code_execution_20260120"]}
  ]
}
```

`allowed_callers` 说的是「谁可以调它」。写成这样，就是告诉模型：这个工具请在代码里调。文档特别说明，它是给模型的指引，不是安全边界，harness 还是要准备好收到直接写的便条。

模型写出代码，代码跑到工具那一行就停下，API 把两样东西一起交给你：

```json
{
  "content": [
    {"type": "server_tool_use", "id": "srvtoolu_01", "name": "code_execution",
     "input": {"code": "import asyncio, json\n\nteam = json.loads(await get_team({}))\n…"}},
    {"type": "tool_use", "id": "toolu_01", "name": "get_team", "input": {},
     "caller": {"type": "code_execution_20260120", "tool_id": "srvtoolu_01"}}
  ],
  "container": {"id": "container_01", … },
  "stop_reason": "tool_use"
}
```

第一块是那段代码，`server_tool_use` 表示它在 Anthropic 那边的容器里跑，不用你管。第二块才是要你办的事。看它的 `caller`：模型直接写的便条，`type` 是 `direct`（前几讲的例子省掉了这一项）；这里是 `code_execution_20260120`，后面的 `tool_id` 写着是哪段代码在调。你执行 `get_team`，把结果用 `tool_result` 发回去（请求里要带上 `container` 的编号），它就交给那段暂停的代码，**不进上下文，也不算输入 token**。

全部走完，你会收到程序打印的内容和模型的回答：

```json
{
  "content": [
    {"type": "code_execution_tool_result", "tool_use_id": "srvtoolu_01",
     "content": {"type": "code_execution_result",
                 "stdout": "小陈 600\n阿敏 500\n", "stderr": "", "return_code": 0, … }},
    {"type": "text", "text": "第三季度有两个人超了预算：小陈超了 600 元，阿敏超了 500 元。"}
  ],
  "stop_reason": "end_turn"
}
```

代码在这里要写成异步的样子，工具返回的是文字，要自己解析一次。前面那段程序的正式版是：

```python
import asyncio, json

team = json.loads(await get_team({}))
limits = json.loads(await get_limits({}))
bills = await asyncio.gather(*[get_expenses({"name": p["name"]}) for p in team])
for person, bill in zip(team, bills):
    total = sum(row["amount"] for row in json.loads(bill))
    limit = limits[person["level"]]
    if total > limit:
        print(person["name"], total - limit)
```

新出现的几样：`json.loads` 把文字解析成列表或字典；`await` 的意思是「等结果回来再往下走」；`asyncio.gather` 把列表里的 4 次查询一起发出去，一起等；`zip` 把每个人和他的那份明细配成一对；`sum(…)` 就是前面那三行循环相加，写成了一行。按文档写的流程，这段代码一共停 3 次：名单、上限、4 份明细一起。所以你的 harness 和 API 之间要来回 4 趟请求，但**模型只被调用了 2 次**：写代码 1 次，写回答 1 次。中间那几趟只是在给暂停的代码送数据。

OpenAI 的 Responses API 几乎一样：加一个 `programmatic_tool_calling` 工具，`allowed_callers` 写 `["programmatic"]`，代码是 JavaScript，工具最好再用 `output_schema` 写明返回什么。

## 有人量过吗

2024 年的论文 CodeAct 专门比较过三种写法：写代码、写 JSON 便条、写固定格式的文字。82 道要多次调工具的题，GPT-4（1106 版）的成绩是：

| | 写代码 | 写 JSON | 写文字 |
| --- | --- | --- | --- |
| 做对的比例 | 74.4% | 52.4% | 53.7% |
| 平均用几轮 | 5.5 | 7.6 | 7.7 |

17 个模型里，有 12 个写代码时成绩最好（含并列）。也有反过来的：claude-instant-1 写代码是 20.7%，写 JSON 是 31.7%。模型得先会写代码，这条路才走得通。

Anthropic 公布过几组自己的数字：

- 一批复杂的调研任务，平均用量从 43,588 个 token 降到 27,297 个，少了 37%。
- 一套带 75 个工具的项目管理任务，计费的输入 token 少了约 38%，正确率不变。
- τ²-bench 是模拟客服的测试，每一轮只调一两次工具，前后相接。打开这个功能，分数没变，费用反而**多了约 8%**。

最后一条正好对上前一节：每次只查一样、查完就要想一想的任务，用不上它。

## 它和另外两种省法

给上下文减负的办法不止这一种，各省各的：

| 办法 | 不让什么进上下文 | 在哪一讲 |
| --- | --- | --- |
| 工具搜索（tool search）：先给目录，用到再展开 | 用不到的工具**说明** | Harness |
| 写程序：在小房间里算完再出来 | 中间的**结果**，按规则就能处理的 | 这一讲 |
| 子 Agent：另开一个上下文去读，只交回结论 | 中间的**结果**，要读懂才能处理的 | 网关与编排 |

它们可以一起用。Anthropic 那篇常被引用的文章里有个数字，从 150,000 个 token 降到 2,000 个，说的主要是第一种：把工具写成一个个文件，用到哪个才读哪个的说明。第一种和第二种常常一起出现，但省的是两样东西，别混在一起算。

## 实验里讲了什么

1. **同一个任务，三种做法**：点「下一步」，看每次调模型读了多长。选「写一段程序」时，代码在页面里真的一行一行跑，停在哪一行、变量是多少都看得见。
2. **人和行数多了以后**：图 7 的三条线，人数、行数、每行长度都可以拖；换成只查一个人的问题，找出从第几行开始才值得写程序。
3. **改这段程序**：代码可以随便改，也有现成的几种错法；数据也可以换成「小林有一笔是美元」那一份，看交回模型的到底是什么。
4. **心算和真算**：拖每次加法出错的可能，看 20 个人的总数里有几个是错的。
5. **程序里的动作**：检查放在便条那里还是门口，先算后发还是边算边发，程序半路报错会怎样，数一数邮件发了几封。
6. **该用哪一种**：10 个任务自己分，再对答案和理由。

## 和前后两讲的关系

上一讲 MCP 让工具有了统一的插口，这一讲讲的是接上之后怎么用得省：把 MCP 工具变成函数交给程序调，正是 Cloudflare 提出 Code Mode 时的做法。再往前，工具调用讲了一张便条的来回，Agent Loop 讲了为什么重发会按平方涨，这一讲把循环从模型那一侧搬进了程序。《用大白话查数据库》那一讲让模型写查询、数据库来算，也是同样的分工，只是那里写的是 SQL。

`run_code` 写出来的程序用完就扔。如果一段程序每个月都要跑一遍，就值得存成文件，连同「什么时候用、怎么用」一起写下来。这就是下一讲《Skill 是什么》。小房间的墙怎么砌，在再后面的《沙箱》。

## 延伸阅读

- Xingyao Wang 等，[Executable Code Actions Elicit Better LLM Agents](https://arxiv.org/abs/2402.01030)（ICML 2024）。CodeAct 论文，上面的表来自它的表 3。
- Anthropic，[Programmatic tool calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling)。字段、流程、适合与不适合的任务，75 个工具和 τ²-bench 两组数字。
- Anthropic，[Introducing advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use)（2025-11-24）。这一讲的差旅例子由它改编而来；43,588 到 27,297 出自这里。
- Anthropic，[Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp)（2025-11-04）。把 MCP 工具写成文件，用到才读。
- OpenAI，[Programmatic Tool Calling](https://developers.openai.com/api/docs/guides/tools-programmatic-tool-calling)。运行环境的限制，以及什么任务该用、什么不该用的对照表。
- Cloudflare，[Code Mode: the better way to use MCP](https://blog.cloudflare.com/code-mode/)（2025-09-26）。
- Hugging Face，[Building Agents That Use Code](https://huggingface.co/learn/agents-course/unit2/smolagents/code_agents) 与 [Secure code execution](https://huggingface.co/docs/smolagents/en/tutorials/secure_code_execution)。
