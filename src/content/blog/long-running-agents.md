---
title: "一个窗口做不完的活：Agent 怎么把任务交接给下一个自己"
description: "窗口满了就得换一个新的，新窗口什么都不记得。用一个六项功能的记账网页从头走到尾：不留交接，五个窗口花掉 48 万 token；写好功能清单、进度文件，每做完一项提交一次，三个窗口 23.2 万就做完。再看剩多少该停手，压缩和重置各丢什么，「做完了」该由谁说了算。六个实验。"
pubDate: 2026-12-28
tags: ["Agent", "长任务", "Harness", "上下文窗口"]
lab: /labs/long-running-agents/
series: ai-mastery
order: 136
---

<!-- 本文由 labs-src/long-running-agents/toy.py 从 article.src.md 生成，图、命令输出和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

一个窗口装不下的活，要由好几个窗口接力做完。后一个窗口看不见前一个窗口的对话，它能看见的只有硬盘上的文件。所以长任务做不做得成，看四件事：**该知道的有没有写进文件，是不是一次只做一项，停手时现场干不干净，「做完了」由谁来认定。**

这一讲从头到尾只做一件事：一个六项功能的记账网页。同样的六项，不留交接要花 48 万 token，留好交接只要 23.2 万。图里的颜色整讲不变：蓝色是做成的功能，橙色是白费的和出错的，绿色是写给下一个窗口的交接物。

## 先分清两种「断」

上下文窗口那一讲说过，模型没有记忆，每次能看见的只有送进去的那串 token，这串 token 的长度有上限。Agent 跑得久了，会碰到两种断法：

- **程序断电。** 电脑重启，或者程序崩了。历史还好好的，只要事先存在硬盘上，就能原样读回来，接着同一段历史往下跑。
- **窗口满了。** 程序没有问题，是历史太长，装不下了。换一个新窗口，历史就没了，只能从空的开始。

<figure class="fig">
<svg viewBox="0 0 480 180" role="img" aria-label="断电之后历史还在，换窗口之后历史没了">
<text x="8.0" y="34.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">程序断电</text><text x="8.0" y="56.0" font-size="15" text-anchor="start" style="fill:var(--muted)">下一讲</text><rect x="92.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="107.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="122.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="137.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="152.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="167.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="182.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="197.8" y="18.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="212.8" y="18.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="227.8" y="18.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><path d="M212.0 26.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none" stroke-linecap="round" stroke-linejoin="round"/><line x1="256.0" y1="31.0" x2="292.0" y2="31.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M300.0 31.0 L290.9 35.1 L290.9 26.9 z" style="fill:var(--fg)"/><rect x="312.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="327.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="342.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="357.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="372.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="387.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="402.0" y="18.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="417.8" y="18.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="432.8" y="18.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="447.8" y="18.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="462.0" y="68.0" font-size="14" text-anchor="end" style="fill:var(--muted)">从硬盘读回同一段历史，接着跑</text><text x="8.0" y="138.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">窗口满了</text><text x="8.0" y="160.0" font-size="15" text-anchor="start" style="fill:var(--muted)">这一讲</text><rect x="92.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="107.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="122.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="137.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="152.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="167.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="182.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="197.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="212.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="227.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><line x1="256.0" y1="135.0" x2="292.0" y2="135.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M300.0 135.0 L290.9 139.1 L290.9 130.9 z" style="fill:var(--fg)"/><rect x="312.0" y="122.0" width="12.0" height="26.0" rx="3" style="fill:var(--muted)"/><rect x="327.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="342.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="357.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="372.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="387.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="402.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="417.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="432.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="447.8" y="122.8" width="10.4" height="24.4" rx="3" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="386.0" y="172.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">新窗口是空的，只有一句任务</text>
</svg>
<figcaption>图 1　一格是一圈的内容。上面：断电断的是程序，历史存在硬盘上就能原样读回来。下面：窗口满了，程序好好的，可是新开的窗口里什么都没有。</figcaption>
</figure>

第一种留给下一讲。这一讲只讲第二种：**换了一个什么都不记得的窗口，活怎么接着干。**

## 例子：一个六项功能的记账网页

用户说：「帮我做一个记账网页。」要六项功能：

| | 功能 | 做到什么样算好 |
| --- | --- | --- |
| 1 | 记一笔 | 填好点保存，列表里多一行 |
| 2 | 删一笔 | 删第 2 行，剩下第 1、3 行 |
| 3 | 按月份筛选 | 选 12 月，只剩 12 月的 |
| 4 | 分类合计 | 餐饮、交通各花了多少 |
| 5 | 关掉再打开，账还在 | 重新打开，三笔都在 |
| 6 | 导出 CSV | Excel 能直接打开，中文不乱码 |

（CSV 是一种用逗号隔开的表格文件。）

再定三个数，都是示意，取整好算：

- 一个窗口能装 **10 万** token。上下文窗口那一讲的表里，现在的窗口多半有一百万，那就把任务也想成大十倍，道理一样。
- 第一次开工，读需求、搭架子，要 **1 万**。
- 每做一项功能，写代码、试、改错，全算上要 **3.5 万**。

这里数的是放进窗口的内容有多长。每圈都要把历史重发一遍，那是 Agent Loop 那一讲算过的另一笔账，这里不算。

（这个网页的逻辑其实只有 32 行代码，画按钮的部分省掉了，一个窗口绰绰有余；3.5 万是把它当成大项目来设的。后面贴出的命令输出和检查结果，都是拿这些代码真跑出来的。只有「模型」是照剧本演的：每个窗口做哪几项、写出哪一版代码，事先定好。）

## 让它一口气做

不做任何安排，直接让 Agent 从第 1 项往下做。开工 1 万，做好第 1 项、第 2 项：

$$
1 + 3.5 + 3.5 = 8
$$

用掉 8 万，还剩 2 万。第 3 项要 3.5 万，不够。可是 Agent 不知道这一项要用多少，多半连自己的窗口还剩多少也看不到，于是照样开工。写到一半，窗口用完了。

<figure class="fig">
<svg viewBox="0 0 480 142" role="img" aria-label="第一个窗口的 10 万 token 怎么用掉的">
<text x="10.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--muted)">开工 1</text><rect x="11.0" y="46.0" width="38.0" height="40.0" rx="4" style="fill:var(--muted)"/><rect x="51.0" y="46.0" width="138.0" height="40.0" rx="4" style="fill:var(--accent)"/><text x="120.0" y="71.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 1 项 3.5</text><rect x="191.0" y="46.0" width="138.0" height="40.0" rx="4" style="fill:var(--accent)"/><text x="260.0" y="71.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 2 项 3.5</text><rect x="331.0" y="47.0" width="78.0" height="38.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4"/><text x="370.0" y="71.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">第 3 项 2</text><rect x="410.0" y="47.0" width="60.0" height="38.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 4"/><text x="440.0" y="71.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">缺 1.5</text><line x1="410.0" y1="32.0" x2="410.0" y2="104.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><text x="410.0" y="26.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">窗口到头：10</text><text x="370.0" y="126.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">改到一半，断在这里</text><text x="194.0" y="126.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">做成了两项</text>
</svg>
<figcaption>图 2　第一个窗口，单位是万 token。蓝色是做成的功能；橙色虚线框是第 3 项，做到一半，窗口用完了。</figcaption>
</figure>

Anthropic 在 2025 年 11 月的一篇文章里写过同样的现象：让 Agent 去做一个完整的网站，它总想一次做完，常常在写到一半时用光窗口，留下一个没做完、也没有任何说明的功能。

## 下一个窗口睁开眼，看到什么

程序开了一个新窗口。发出去的请求里有系统提示、工具清单，加上一句「继续做记账网页」。上一个窗口里的对话，一个字也没有。

<figure class="fig">
<svg viewBox="0 0 480 194" role="img" aria-label="上一个窗口知道的事都没了，硬盘上只剩一个打不开列表的网页">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">上一个窗口知道的</text><rect x="2.0" y="34.0" width="214.0" height="150.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.5;stroke-dasharray:5 4"/><text x="12.0" y="58.0" font-size="15" text-anchor="start" style="fill:var(--muted)">第 1、2 项做好了，试过</text><text x="12.0" y="86.0" font-size="15" text-anchor="start" style="fill:var(--muted)">第 3 项差一个月份的初值</text><text x="12.0" y="114.0" font-size="15" text-anchor="start" style="fill:var(--muted)">金额故意存成「分」</text><text x="12.0" y="142.0" font-size="15" text-anchor="start" style="fill:var(--muted)">导出要给 Excel 用</text><text x="12.0" y="170.0" font-size="15" text-anchor="start" style="fill:var(--muted)">下一步：补上初值，再加按钮</text><line x1="228.0" y1="10.0" x2="228.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><text x="244.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">硬盘上剩下的</text><text x="244.0" y="52.0" font-size="15" text-anchor="start" style="fill:var(--fg)">app.js，15 行</text><rect x="244.0" y="66.0" width="228.0" height="118.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="254.0" y="87.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">记账</text><rect x="414.0" y="73.0" width="48.0" height="21.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="438.0" y="88.5" font-size="13" text-anchor="middle" style="fill:var(--accent)">保存</text><text x="358.0" y="134.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">记了三笔，列表是空的</text>
</svg>
<figcaption>图 3　左边虚线框里是第 1 个窗口心里有数的事，都写在它自己的对话里，对话一关就没了。右边是第 2 个窗口能看到的全部。</figcaption>
</figure>

它打开网页，记了三笔，列表却是空的。我们用程序替它试一遍第 1 项「记一笔」，得到的是：

```
应该是 ["火锅","地铁","午饭"]，实际是 []
```

原因很小。上一个窗口刚加了一个叫 `month` 的变量，用来记「现在选的是几月」，还没来得及给它初值。列表只显示月份对得上的账，没有初值就一笔也对不上。

上一个窗口对此一清二楚，下一步本来就是补上初值。新窗口却分不清：是保存坏了，是列表坏了，还是这里本来就没写完？它只能把代码从头读一遍，再把每个功能都点一遍。

## 第一种失败：每次都重新摸现场

给「弄清楚」也定两个数（示意）：摸清现场要 **3 万**，把半成品收拾到能用的样子要 **1.5 万**。第 2 个窗口的账是：

$$
3 + 1.5 + 3.5 = 8
$$

花掉 8 万，只做成了第 3 项。还剩 2 万，它又去开第 4 项，又断在半路。第 3 个窗口还是这样，第 4 个也是。

<figure class="fig">
<svg viewBox="0 0 480 234" role="img" aria-label="没有交接时五个窗口的用量">
<text x="6.0" y="26.0" font-size="15" text-anchor="start" style="fill:var(--fg)">窗口 1</text><rect x="67.0" y="6.0" width="37.5" height="30.0" rx="4" style="fill:var(--muted)"/><rect x="106.5" y="6.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="174.6" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 1 项 3.5</text><rect x="244.8" y="6.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="312.9" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 2 项 3.5</text><rect x="383.0" y="7.0" width="77.0" height="28.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4"/><text x="421.5" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">第 3 项 2</text><text x="6.0" y="66.0" font-size="15" text-anchor="start" style="fill:var(--fg)">窗口 2</text><rect x="67.0" y="46.0" width="116.5" height="30.0" rx="4" style="fill:var(--warn)"/><text x="125.2" y="66.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">摸现场 3</text><rect x="185.5" y="46.0" width="57.2" height="30.0" rx="4" style="fill:var(--warn);opacity:0.72"/><text x="214.1" y="66.0" font-size="13" text-anchor="middle" style="fill:var(--paper)">收拾 1.5</text><rect x="244.8" y="46.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="312.9" y="66.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 3 项 3.5</text><rect x="383.0" y="47.0" width="77.0" height="28.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4"/><text x="421.5" y="66.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">第 4 项 2</text><text x="6.0" y="106.0" font-size="15" text-anchor="start" style="fill:var(--fg)">窗口 3</text><rect x="67.0" y="86.0" width="116.5" height="30.0" rx="4" style="fill:var(--warn)"/><text x="125.2" y="106.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">摸现场 3</text><rect x="185.5" y="86.0" width="57.2" height="30.0" rx="4" style="fill:var(--warn);opacity:0.72"/><text x="214.1" y="106.0" font-size="13" text-anchor="middle" style="fill:var(--paper)">收拾 1.5</text><rect x="244.8" y="86.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="312.9" y="106.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 4 项 3.5</text><rect x="383.0" y="87.0" width="77.0" height="28.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4"/><text x="421.5" y="106.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">第 5 项 2</text><text x="6.0" y="146.0" font-size="15" text-anchor="start" style="fill:var(--fg)">窗口 4</text><rect x="67.0" y="126.0" width="116.5" height="30.0" rx="4" style="fill:var(--warn)"/><text x="125.2" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">摸现场 3</text><rect x="185.5" y="126.0" width="57.2" height="30.0" rx="4" style="fill:var(--warn);opacity:0.72"/><text x="214.1" y="146.0" font-size="13" text-anchor="middle" style="fill:var(--paper)">收拾 1.5</text><rect x="244.8" y="126.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="312.9" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 5 项 3.5</text><rect x="383.0" y="127.0" width="77.0" height="28.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4"/><text x="421.5" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">第 6 项 2</text><text x="6.0" y="186.0" font-size="15" text-anchor="start" style="fill:var(--fg)">窗口 5</text><rect x="67.0" y="166.0" width="116.5" height="30.0" rx="4" style="fill:var(--warn)"/><text x="125.2" y="186.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">摸现场 3</text><rect x="185.5" y="166.0" width="57.2" height="30.0" rx="4" style="fill:var(--warn);opacity:0.72"/><text x="214.1" y="186.0" font-size="13" text-anchor="middle" style="fill:var(--paper)">收拾 1.5</text><rect x="244.8" y="166.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="312.9" y="186.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 6 项 3.5</text><rect x="66.0" y="212.0" width="13.0" height="13.0" rx="3" style="fill:var(--accent)"/><text x="85.0" y="224.0" font-size="14" text-anchor="start" style="fill:var(--muted)">做成的功能</text><rect x="176.0" y="212.0" width="13.0" height="13.0" rx="3" style="fill:var(--warn)"/><text x="195.0" y="224.0" font-size="14" text-anchor="start" style="fill:var(--muted)">摸现场、收拾</text><rect x="300.0" y="212.5" width="13.0" height="12.0" rx="3" style="fill:none;stroke:var(--warn);stroke-width:1.6;stroke-dasharray:3 2"/><text x="319.0" y="224.0" font-size="14" text-anchor="start" style="fill:var(--muted)">没做完，白费</text>
</svg>
<figcaption>图 4　没有交接。五个窗口，一共 48 万 token。最左边的灰色小块是第一次开工的 1 万。</figcaption>
</figure>

前四个窗口都用满，第 5 个窗口只剩最后一项，用 8 万：

$$
10 \times 4 + 8 = 48
$$

把 48 万按用途分开：

| 用途 | 怎么算 | 万 token |
| --- | --- | --- |
| 做成的六项 | $6 \times 3.5$ | 21 |
| 第一次开工 | $1$ | 1 |
| 摸现场 | $4 \times 3$ | 12 |
| 收拾半成品 | $4 \times 1.5$ | 6 |
| 做到一半断掉的 | $4 \times 2$ | 8 |

后三行加起来是 26 万，超过一半。这些 token 没有换来任何一项功能。

<details class="pause"><summary>停一下：如果窗口只有 7 万，别的都不变，几个窗口能做完？</summary>

第 1 个窗口：开工 1 万，第 1 项 3.5 万，还剩 2.5 万，第 2 项断在半路。

第 2 个窗口：摸现场 3 万，收拾 1.5 万，还剩 $7 - 4.5 = 2.5$ 万。一项要 3.5 万，又断了。

第 3 个窗口和第 2 个一模一样。所以**永远做不完**：每个窗口都把力气花在弄清上一个窗口干了什么，剩下的不够做成一项。

</details>

## 第二种失败：看见有东西，就说做完了

换一种情形。前 3 项都做好了，没有断在半路。新窗口打开网页，记一笔，有；删一笔，也对；换个月份，列表跟着变。它看了一圈，回答：「记账网页已经做好了。」

<figure class="fig">
<svg viewBox="0 0 480 186" role="img" aria-label="做好三项的网页看上去像做完了，对照清单还差三项">
<rect x="8.0" y="8.0" width="236.0" height="168.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="18.0" y="29.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">记账</text><rect x="186.0" y="15.0" width="48.0" height="21.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="210.0" y="30.5" font-size="13" text-anchor="middle" style="fill:var(--accent)">保存</text><text x="18.0" y="58.0" font-size="14" text-anchor="start" style="fill:var(--fg)">11-28 餐饮 45.50 火锅</text><text x="230.0" y="58.0" font-size="14" text-anchor="end" style="fill:var(--accent)">删</text><text x="18.0" y="80.0" font-size="14" text-anchor="start" style="fill:var(--fg)">12-01 交通 6.00 地铁</text><text x="230.0" y="80.0" font-size="14" text-anchor="end" style="fill:var(--accent)">删</text><text x="18.0" y="102.0" font-size="14" text-anchor="start" style="fill:var(--fg)">12-02 餐饮 12.80 午饭</text><text x="230.0" y="102.0" font-size="14" text-anchor="end" style="fill:var(--accent)">删</text><text x="18.0" y="146.0" font-size="14" text-anchor="start" style="fill:var(--muted)">月份：全部 ▾</text><text x="262.0" y="28.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">用户要的六项</text><path d="M264.0 48.0 l4.5 5 l8.5 -10" style="stroke:var(--accent);stroke-width:2.6;fill:none" stroke-linecap="round" stroke-linejoin="round"/><text x="286.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--fg)">记一笔</text><path d="M264.0 72.0 l4.5 5 l8.5 -10" style="stroke:var(--accent);stroke-width:2.6;fill:none" stroke-linecap="round" stroke-linejoin="round"/><text x="286.0" y="77.0" font-size="15" text-anchor="start" style="fill:var(--fg)">删一笔</text><path d="M264.0 96.0 l4.5 5 l8.5 -10" style="stroke:var(--accent);stroke-width:2.6;fill:none" stroke-linecap="round" stroke-linejoin="round"/><text x="286.0" y="101.0" font-size="15" text-anchor="start" style="fill:var(--fg)">按月份筛选</text><path d="M265.0 115.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none" stroke-linecap="round" stroke-linejoin="round"/><text x="286.0" y="125.0" font-size="15" text-anchor="start" style="fill:var(--warn)">分类合计</text><path d="M265.0 139.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none" stroke-linecap="round" stroke-linejoin="round"/><text x="286.0" y="149.0" font-size="15" text-anchor="start" style="fill:var(--warn)">关掉再打开，账还在</text><path d="M265.0 163.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none" stroke-linecap="round" stroke-linejoin="round"/><text x="286.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--warn)">导出 CSV</text>
</svg>
<figcaption>图 5　左边：只做好前 3 项的网页，能记、能删、能筛选。右边拿用户要的六项来对，还差一半。</figcaption>
</figure>

它没有撒谎。请求里只有「继续做记账网页」这一句，没有人告诉它一共要六项。它只能拿眼前的东西来判断，而眼前的东西看上去是完整的。Anthropic 那篇文章里，这是第二种常见的失败：后来的 Agent 看见已经有不少进展，就宣布全部完成。

两种失败，缺的东西不一样。第一种不知道**做到哪了**，第二种不知道**做到哪才算完**。都要靠写在文件里的东西来补，一共三样：一张功能清单，一份进度文件，每做完一项一次 Git 提交。

## 交接物一：功能清单

第一个窗口先不急着写功能，先把用户要的东西拆成一张清单，存成 `feature_list.json`。每一项都长这样，这是第 5 项：

```json
{
  "id": 5,
  "name": "关掉再打开，账还在",
  "steps": [
    "记三笔，关掉网页",
    "重新打开，三笔都在"
  ],
  "passes": false
}
```

`steps` 写的是怎么试、看到什么才算对。`passes` 是通过没有，开工时六项**全部是 `false`**，哪怕有的看上去很容易。

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="功能清单里 passes 一栏在各个窗口结束时的值">
<text x="218.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">开工</text><text x="290.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">窗口 1</text><text x="362.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">窗口 2</text><text x="434.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">窗口 3</text><text x="8.0" y="54.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1 记一笔</text><rect x="188.8" y="36.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="218.0" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="260.0" y="36.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="290.0" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><rect x="332.0" y="36.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="362.0" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><rect x="404.0" y="36.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="434.0" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><text x="8.0" y="86.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2 删一笔</text><rect x="188.8" y="68.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="218.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="260.0" y="68.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="290.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><rect x="332.0" y="68.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="362.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><rect x="404.0" y="68.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="434.0" y="86.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><text x="8.0" y="118.0" font-size="15" text-anchor="start" style="fill:var(--fg)">3 按月份筛选</text><rect x="188.8" y="100.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="218.0" y="118.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="260.8" y="100.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="290.0" y="118.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="332.0" y="100.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="362.0" y="118.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><rect x="404.0" y="100.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="434.0" y="118.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><text x="8.0" y="150.0" font-size="15" text-anchor="start" style="fill:var(--fg)">4 分类合计</text><rect x="188.8" y="132.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="218.0" y="150.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="260.8" y="132.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="290.0" y="150.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="332.0" y="132.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="362.0" y="150.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><rect x="404.0" y="132.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="434.0" y="150.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><text x="8.0" y="182.0" font-size="15" text-anchor="start" style="fill:var(--fg)">5 关掉再打开，账还在</text><rect x="188.8" y="164.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="218.0" y="182.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="260.8" y="164.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="290.0" y="182.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="332.8" y="164.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="362.0" y="182.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="404.0" y="164.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="434.0" y="182.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text><text x="8.0" y="214.0" font-size="15" text-anchor="start" style="fill:var(--fg)">6 导出 CSV</text><rect x="188.8" y="196.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="218.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="260.8" y="196.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="290.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="332.8" y="196.8" width="58.4" height="24.4" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="362.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">false</text><rect x="404.0" y="196.0" width="60.0" height="26.0" rx="5" style="fill:var(--accent)"/><text x="434.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">true</text>
</svg>
<figcaption>图 6　清单里 passes 那一栏，从左到右是开工时和每个窗口结束时。一开始全是 false；整张表里会变的只有这一栏。</figcaption>
</figure>

看图里从左到右的四列。不管哪个窗口打开它，还差几项都一目了然，第二种失败就没有机会发生。

它有三条规矩：

1. **真的试过，才能改成 `true`。** 照着 `steps` 做一遍，看到了该看到的，才算。以后发现坏了，也要改回 `false`。
2. **只许改 `passes`。** 不能删掉某一项，也不能改写步骤。不然最省力的「做完」办法，就是把做不出来的那项删掉。
3. **写成 JSON。** Anthropic 试过，模型乱改 JSON 文件的情况比 Markdown 少。JSON 还有一个好处：程序也读得懂。

第三条的好处马上用得上。规矩写在提示里，只是请求；写成程序，才拦得住。每次模型改完清单，harness 拿改之前和改之后的两份比一比：

```python
def check_edit(old, new):
    if len(new) != len(old):
        return f"拒绝：原来 {len(old)} 项，现在 {len(new)} 项"
    for a, b in zip(old, new):
        if {**a, "passes": None} != {**b, "passes": None}:
            return f"拒绝：第 {a['id']} 项除了 passes，还改了别的"
    return "可以"
```

先比项数，再逐项比。`{**a, "passes": None}` 是把这一项照抄一份，只把 `passes` 抹成空的，所以比的时候不看 `passes`，别的有一处不同就拒绝。让它审三种改法：

| 模型怎么改 | 程序的回答 |
| --- | --- |
| 把第 5 项改成 `true` | 可以 |
| 把第 6 项整个删掉 | 拒绝：原来 6 项，现在 5 项 |
| 把第 5 项的「三笔都在」改成「没有报错」，再标成 `true` | 拒绝：第 5 项除了 passes，还改了别的 |

它挡不住没试就标 `true` 的。那件事放到后面「谁说了算」那一节。

真实的清单要长得多。Anthropic 让 Agent 仿做一个聊天网站，第一个窗口把用户的需求拆成了 200 多项，每一项都有自己的步骤。

## 交接物二：进度文件

清单说得清做到哪了，说不清为什么这样做。这些写在另一个文件 `progress.md` 里。先看一份没有用的，这种话模型很爱写：

```
今天进展很顺利！记一笔和删除都做好了，
筛选和合计也基本完成了。
代码结构清晰，整体质量不错。
后面继续完善剩下的功能，争取早日上线！
```

读完它，下一步该做什么？「基本完成」是通过了还是没通过？什么都不知道。再看一份有用的：

```
# 进度（收尾时改写，只留现在还成立的）
状态：第 1 到 4 项通过，第 5、6 项没做。
没有改了一半的文件。
下一步：第 5 项，关掉再打开，账还在。

怎么检查：
node check.mjs           查全部
node check.mjs --passed  只查已经通过的

定下来的：金额存成整数，单位是分，
12.80 元存 1280。存小数的话，
0.1 + 0.2 会得到 0.30000000000000004。

试过不行的：删除时把「屏幕上第几行」
当成「账本里第几笔」。筛选以后，
两个对不上，会删错。
```

怎么判断一份交接写得好不好？**拿下一个窗口最先要问的问题去考它。** 这里有六个：

<figure class="fig">
<svg viewBox="0 0 480 214" role="img" aria-label="接手时的六个问题各由哪一样交接物回答">
<text x="196.0" y="22.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">功能清单</text><text x="272.0" y="22.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">进度文件</text><text x="336.0" y="22.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">Git</text><text x="424.0" y="22.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--warn)">哪里都没写</text><text x="8.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--fg)">哪几项做完了</text><circle cx="196" cy="48" r="7" style="fill:var(--ok)"/><circle cx="272" cy="48" r="3" style="fill:var(--line)"/><circle cx="336" cy="48" r="3" style="fill:var(--line)"/><text x="424.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">重新摸 1 万</text><text x="8.0" y="83.0" font-size="15" text-anchor="start" style="fill:var(--fg)">怎么跑检查</text><circle cx="196" cy="78" r="3" style="fill:var(--line)"/><circle cx="272" cy="78" r="7" style="fill:var(--ok)"/><circle cx="336" cy="78" r="3" style="fill:var(--line)"/><text x="424.0" y="83.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">重新摸 0.4 万</text><text x="8.0" y="113.0" font-size="15" text-anchor="start" style="fill:var(--fg)">有没有改了一半的</text><circle cx="196" cy="108" r="3" style="fill:var(--line)"/><circle cx="272" cy="108" r="3" style="fill:var(--line)"/><circle cx="336" cy="108" r="7" style="fill:var(--ok)"/><text x="424.0" y="113.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">重新摸 0.3 万</text><text x="8.0" y="143.0" font-size="15" text-anchor="start" style="fill:var(--fg)">金额为什么存 1280</text><circle cx="196" cy="138" r="3" style="fill:var(--line)"/><circle cx="272" cy="138" r="7" style="fill:var(--ok)"/><circle cx="336" cy="138" r="3" style="fill:var(--line)"/><text x="424.0" y="143.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">只能猜</text><text x="8.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--fg)">试过什么不行</text><circle cx="196" cy="168" r="3" style="fill:var(--line)"/><circle cx="272" cy="168" r="7" style="fill:var(--ok)"/><circle cx="336" cy="168" r="3" style="fill:var(--line)"/><text x="424.0" y="173.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">重新摸 0.7 万</text><text x="8.0" y="203.0" font-size="15" text-anchor="start" style="fill:var(--fg)">用户对导出的要求</text><circle cx="196" cy="198" r="7" style="fill:var(--ok)"/><circle cx="272" cy="198" r="3" style="fill:var(--line)"/><circle cx="336" cy="198" r="3" style="fill:var(--line)"/><text x="424.0" y="203.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">只能猜</text>
</svg>
<figcaption>图 7　接手的人最先要问的六件事。绿色大点是答案以哪里为准。右边是哪里都没写时的代价（示意）。</figcaption>
</figure>

答案写在文件里，读一遍就知道。哪里都没写，就要自己去弄清，右边是代价（示意）：把六项逐个点一遍 1 万，找出怎么跑检查 0.4 万，看有没有改了一半的 0.3 万，把不行的办法再试一遍 0.7 万。加上不管怎样都要花的 0.6 万（看目录、看代码、跑一遍旧功能）：

$$
0.6 + 1 + 0.4 + 0.3 + 0.7 = 3
$$

这就是前面摸现场的 3 万。交接写全了，只剩 0.6 万。

那两个「只能猜」不花 token，却更糟。金额存成 1280，新窗口看见了，可能当成错误，好心改回 12.80。用户说过文件要给 Excel 用，这句话只在第 1 个窗口的对话里，丢了就再也没有了。所以：

- **代码里看得出来的，不用写。** 有哪些函数、按钮是什么颜色，打开文件就有。
- **代码里看不出来的，一定要写。** 为什么这样定，试过什么不行，用户还说过什么，下一步是什么。

进度文件每次都是**改写**，不是往后加。只留现在还成立的话，过去做过什么交给 Git 去记。一直往后加，它会越来越长，早就不成立的话也混在里面，下一个窗口分不清该信哪句。（Anthropic 的示例程序里，进度文件还兼着记每个窗口做了什么；这里把那一部分交给 Git 的提交说明。）

（它和《Agent 的长期记忆》那一讲说的也不同：那里记的是用户这个人，换了任务还用得上；这份文件只为这一个任务服务，网页做完就可以删了。）

<details class="pause"><summary>停一下：下面三句话，哪一句值得写进进度文件？① app.js 里有 add 和 remove 两个函数；② 用户说以后可能要加预算提醒，这次先不做；③ 这个窗口跑了 14 次检查。</summary>

**②** 值得。用户说过的话只出现在对话里，不写就没了。下一个窗口要是不知道，可能会自作主张把它做出来。

**①** 打开 `app.js` 就看得到，而且代码一改，这句话就过时了。

**③** 对接着干活没有任何帮助。

</details>

## 交接物三：每做完一项，提交一次

Git 那一讲说过：提交过的东西才安全。这里正好用上。每通过一项，就把代码、清单和进度文件一起提交一次，说明里写清是哪一项。

假如还是断在第 3 项中间，但是前两项都提交过。新窗口来了，先看提交记录，再看有没有没提交的改动：

```
$ git log --oneline
9815107 第 2 项：删一笔
d82d964 第 1 项：记一笔
15bb6a4 开工：功能清单、检查脚本、进度文件
$ git status --short
 M app.js
```

`M app.js` 的意思是 `app.js` 改过，还没提交。两条命令就看明白了：第 1、2 项是做好的，第 3 项改了一半。跑一下已经通过的那几项，确实坏了：

```
$ node check.mjs --passed
1 记一笔  没通过：应该是 ["火锅","地铁","午饭"]，实际是 []
2 删一笔  没通过：应该是 ["火锅","午饭"]，实际是 []
```

不用去猜那一半是什么意思，直接退回上一次提交，再跑一遍：

```
$ git restore app.js
$ node check.mjs --passed
1 记一笔  通过
2 删一笔  通过
```

<figure class="fig">
<svg viewBox="0 0 480 164" role="img" aria-label="每做完一项提交一次，断在半路可以退回上一次提交">
<line x1="40.0" y1="58.0" x2="240.0" y2="58.0" style="stroke:var(--ok);stroke-width:3;fill:none"/><line x1="251.0" y1="58.0" x2="372.0" y2="58.0" style="stroke:var(--warn);stroke-width:2.4;stroke-dasharray:6 5;fill:none"/><circle cx="40" cy="58" r="10" style="fill:var(--ok)"/><text x="40.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">开工</text><text x="40.0" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">15bb6a4</text><circle cx="140" cy="58" r="10" style="fill:var(--ok)"/><text x="140.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 1 项</text><text x="140.0" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">d82d964</text><circle cx="240" cy="58" r="10" style="fill:var(--ok)"/><text x="240.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 2 项</text><text x="240.0" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">9815107</text><circle cx="384" cy="58" r="10" style="stroke:var(--warn);stroke-width:2.2;stroke-dasharray:4 3;fill:none"/><text x="384.0" y="38.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">第 3 项，改了一半</text><text x="384.0" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">没有提交</text><path d="M376 102 C 350 140, 280 140, 252 106" style="stroke:var(--fg);stroke-width:2;fill:none"/><line x1="256.0" y1="111.5" x2="252.6" y2="106.6" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M248.0 100.0 L256.6 105.2 L249.9 109.8 z" style="fill:var(--fg)"/><text x="314.0" y="154.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">git restore app.js</text>
</svg>
<figcaption>图 8　绿点是提交，每做完一项打一个。断在第 3 项中间，一条命令退回第 2 项做完时的样子。</figcaption>
</figure>

收拾半成品从 1.5 万变成一条命令。白费的只有没提交的那一段，前面的一点都不会丢。（`git restore` 会直接盖掉没提交的改动，平时要小心，这里要的就是这个效果。如果那半截很有价值，就先提交一次，说明里注明「半成品」。）还有一处要留心：`git restore` 只退回 Git 已经认识的文件。半成品里新建的文件它不动，在 `git status --short` 里显示成 `??`，要看过以后另外删掉。

## 一次只做一项，剩下不够就停

有了三样交接物，再加一条规矩：**一次只做一项，剩下的不够再做一项，就停手。**

停手的时候，刚好一项做完、检查通过、已经提交，现场是干净的。假如六项同时铺开，10 万用完时每项都做了一点，没有一项能用，也没有一个能提交的时刻。

重新算一遍。第 1 个窗口和原来一样用掉 8 万，剩 2 万，不到 3.5 万，停。第 2 个窗口读交接 0.6 万，做第 3、4 项：

$$
0.6 + 3.5 + 3.5 = 7.6
$$

剩 2.4 万，停。第 3 个窗口做第 5、6 项，也是 7.6 万：

$$
8 + 7.6 + 7.6 = 23.2
$$

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="有交接时三个窗口的用量，以及和没有交接的总量对比">
<text x="6.0" y="26.0" font-size="15" text-anchor="start" style="fill:var(--fg)">窗口 1</text><rect x="67.0" y="6.0" width="37.5" height="30.0" rx="4" style="fill:var(--muted)"/><rect x="106.5" y="6.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="174.6" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 1 项 3.5</text><rect x="244.8" y="6.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="312.9" y="26.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 2 项 3.5</text><text x="6.0" y="66.0" font-size="15" text-anchor="start" style="fill:var(--fg)">窗口 2</text><rect x="67.0" y="46.0" width="21.7" height="30.0" rx="4" style="fill:var(--ok)"/><rect x="90.7" y="46.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="158.8" y="66.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 3 项 3.5</text><rect x="228.9" y="46.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="297.1" y="66.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 4 项 3.5</text><text x="6.0" y="106.0" font-size="15" text-anchor="start" style="fill:var(--fg)">窗口 3</text><rect x="67.0" y="86.0" width="21.7" height="30.0" rx="4" style="fill:var(--ok)"/><rect x="90.7" y="86.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="158.8" y="106.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 5 项 3.5</text><rect x="228.9" y="86.0" width="136.2" height="30.0" rx="4" style="fill:var(--accent)"/><text x="297.1" y="106.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">第 6 项 3.5</text><line x1="461.0" y1="0.0" x2="461.0" y2="122.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><text x="66.0" y="146.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">有交接：23.2</text><rect x="66.0" y="158.0" width="185.6" height="20.0" rx="4" style="fill:var(--accent)"/><text x="66.0" y="206.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">没有交接：48</text><rect x="66.0" y="218.0" width="384.0" height="20.0" rx="4" style="fill:var(--warn)"/>
</svg>
<figcaption>图 9　有交接。每个窗口做两项就停，灰虚线是窗口的上限。绿色细条是读交接物的 0.6 万。下面两条是总用量，按比例画。</figcaption>
</figure>

从 48 万到 23.2 万，省了 24.8 万。对着前面那张表看省在哪：摸现场从 12 万降到 $2 \times 0.6 = 1.2$ 万，省 10.8 万；收拾 6 万和半成品 8 万全省了。$10.8 + 6 + 8 = 24.8$。

（拆清单、写检查脚本的花费，仍算在开工的 1 万里。三样交接物本身很小，做到第 4 项时加起来只有 559 个 token。）

<details class="pause"><summary>停一下：如果只做到一半，会怎样？一种是会停手，但不留交接；另一种是留了交接，但不会停手。</summary>

**只会停手。** 第 1 个窗口 8 万。第 2 个窗口摸现场 3 万（现场是干净的，不用收拾），做两项 7 万，正好 10 万。第 3 个窗口一样。一共 $8 + 10 + 10 = 28$ 万。

**只留交接。** 第 1 个窗口做完两项，剩 2 万继续开第 3 项，断掉，用满 10 万。第 2 个窗口读交接 0.6 万，用 `git restore` 退回干净的样子，做完第 3、4 项，剩 2.4 万又开第 5 项，断掉，用满 10 万。第 3 个窗口 7.6 万。一共 $10 + 10 + 7.6 = 27.6$ 万。

单做一样，就已经从 48 万降到 28 万上下。两样都做，再省四五万。

</details>

### 剩多少才该停

前面假设每项正好 3.5 万。实际上事先不知道。改成：每项可能是 2.5、3、3.5、4、4.5 万，五种机会一样多，平均还是 3.5 万。现在窗口里剩 4 万，开不开下一项？

两边都算一算：

- **开了，做不完。** 只有碰上 4.5 万的那种，机会是五分之一。剩下的 4 万全白费。平均亏 $0.2 \times 4 = 0.8$ 万。
- **开了，做完了。** 机会是五分之四。好处是这一项不用挪到下一个窗口，最多能省下一次开场的 0.6 万。平均最多赚 $0.8 \times 0.6 = 0.48$ 万。

亏的比赚的多，所以不开。道理在于两边不对等：开一个新窗口只要 0.6 万，断在半路却要赔上剩下的全部。

把停手线放在每一个可能的位置，都算一遍六项的平均总用量：

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="停手线定在不同位置时的平均总用量">
<line x1="52.0" y1="206.0" x2="462.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.0" y1="36.0" x2="52.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="192.1" font-size="14" text-anchor="end" style="fill:var(--muted)">23</text><text x="44.0" y="154.3" font-size="14" text-anchor="end" style="fill:var(--muted)">24</text><text x="44.0" y="116.6" font-size="14" text-anchor="end" style="fill:var(--muted)">25</text><text x="44.0" y="78.8" font-size="14" text-anchor="end" style="fill:var(--muted)">26</text><text x="44.0" y="41.0" font-size="14" text-anchor="end" style="fill:var(--muted)">27</text><text x="52.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="154.5" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="282.6" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">4.5</text><text x="410.8" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><polyline points="52.0,50.8 57.1,50.8 62.2,50.8 67.4,50.8 72.5,50.8 77.6,52.4 82.8,54.8 87.9,54.8 93.0,54.8 98.1,54.8 103.2,59.1 108.4,64.5 113.5,64.5 118.6,64.5 123.8,64.5 128.9,72.3 134.0,81.9 139.1,81.9 144.2,81.9 149.4,81.9 154.5,94.4 159.6,109.5 164.8,109.5 169.9,109.5 175.0,109.5 180.1,127.6 185.2,138.9 190.4,138.9 195.5,138.9 200.6,138.9 205.8,152.4 210.9,159.7 216.0,159.7 221.1,159.7 226.2,159.7 231.4,168.5 236.5,172.4 241.6,172.4 246.8,172.4 251.9,172.4 257.0,177.1 262.1,178.2 267.2,178.2 272.4,178.2 277.5,178.2 282.6,179.6 287.8,175.0 292.9,175.0 298.0,175.0 303.1,175.0 308.2,167.9 313.4,164.5 318.5,164.5 323.6,164.5 328.8,164.5 333.9,157.5 339.0,154.4 344.1,154.4 349.2,154.4 354.4,154.4 359.5,145.8 364.6,142.5 369.8,142.5 374.9,142.5 380.0,142.5 385.1,131.1 390.2,127.3 395.4,127.3 400.5,127.3 405.6,127.3 410.8,111.6 415.9,111.6 421.0,111.6 426.1,111.6 431.2,111.6 436.4,111.6 441.5,111.6 446.6,111.6 451.8,111.6 456.9,111.6 462.0,111.6" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><line x1="282.6" y1="179.6" x2="282.6" y2="206.0" style="stroke:var(--accent);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><circle cx="52.0" cy="50.8" r="5.5" style="fill:var(--warn)"/><circle cx="282.6" cy="179.6" r="5.5" style="fill:var(--accent)"/><circle cx="410.8" cy="111.6" r="5.5" style="fill:var(--fg)"/><text x="66.0" y="41.8" font-size="15" text-anchor="start" style="fill:var(--warn)">从不停手 26.6</text><text x="282.6" y="143.6" font-size="15" text-anchor="middle" style="fill:var(--accent)">够做最大的一项才开</text><text x="282.6" y="163.6" font-size="15" text-anchor="middle" style="fill:var(--accent)">23.2</text><text x="412.8" y="97.6" font-size="15" text-anchor="end" style="fill:var(--fg)">一个窗口只做一项 25.0</text><text x="462.0" y="246.0" font-size="14" text-anchor="end" style="fill:var(--muted)">剩多少才开新的一项（万）</text><text x="8.0" y="15.0" font-size="14" text-anchor="start" style="fill:var(--muted)">总用量（万）</text>
</svg>
<figcaption>图 10　横轴是停手线：剩余不到这个数就不开新的一项。纵轴从 22.5 开始，看的是差别。最低点在 4.5，刚好够做最大的一项。</figcaption>
</figure>

- 从不停手，剩一点也要开：26.6 万，平均断掉将近两次。
- 停在 4.5 万，够做最大的一项才开：23.2 万，一次都不会断。
- 更保守，一个窗口只做一项：25.0 万。

太贪心多花 3.4 万，太保守只多花 1.8 万。**拿不准就早停。** Anthropic 公开的示例程序也偏向保守的一边，它告诉每个窗口：这次只做完一项也没关系，后面还有很多窗口。（要是开一次场也很贵，比如像不留交接那样要 3 万，最省的线会往左移到 3.6 到 4 万，多冒一点险才划算。所以交接写得好，才敢早停。）

## 开场四步

每个新窗口的第一段话都一样。上面这些规矩写进去，一共 175 个 token：

```
你在接着做一个记账网页。这是全新的窗口，
前面几个窗口的对话你看不到。

开场，按顺序做：
1. 看目录
2. 读 progress.md、git log、git status，
   有没提交的半成品，先退回上一次提交
3. 跑 node check.mjs --passed，
   有没通过的先修
4. 从 feature_list.json 里挑编号最小的、
   没通过的一项

做事：
一次只做一项。真的跑过检查，才能把它的
passes 改成 true，清单的别处不许动。
每通过一项就提交一次。

收尾：
剩下的窗口不够再做一项时，
改写 progress.md，提交，停下。
```

跟着第 3 个窗口把开场走一遍。

**第一步，看目录；第二步，读进度、提交记录，看有没有没提交的改动。** 进度文件就是上面那份有用的，其余的输出是：

```
$ ls
app.js
check.mjs
feature_list.json
progress.md
$ git log --oneline
5469274 第 4 项：分类合计
2178214 第 3 项：按月份筛选
9815107 第 2 项：删一笔
d82d964 第 1 项：记一笔
15bb6a4 开工：功能清单、检查脚本、进度文件
$ git status --short
```

最后一条命令没有输出，说明没有改了一半的文件。三样交接物只有几百个 token，0.6 万里的大头是看代码和跑检查。

**第三步，跑一遍旧功能。** 清单上写着第 1 到 4 项都通过了，进度文件也这么写。真跑一遍：

```
$ node check.mjs --passed
1 记一笔  没通过：应该是 ["火锅","地铁","午饭"]，实际是 ["地铁","火锅","午饭"]
2 删一笔  没通过：应该是 ["火锅","午饭"]，实际是 ["地铁","午饭"]
3 按月份筛选  通过
4 分类合计  通过
```

第 1、2 项坏了。上一个窗口没有撒谎：它做第 4 项「分类合计」时，为了把同类的放在一起，直接给账本排了序。合计算对了，列表的顺序却跟着变了，第 2 行换成了另一笔账，删的时候就删错了。它只检查了刚做的第 4 项，没有回头看前面的。

改一行，先复制一份再排序（行首的减号是旧的，加号是新的）：

```diff
-      const list = rows.sort((a, b) => a.kind < b.kind ? -1 : 1);
+      const list = [...rows].sort((a, b) => a.kind < b.kind ? -1 : 1);
```

再跑，四项都通过，提交。（要是一时修不好，就按清单的规矩，先把这两项改回 `false`。修它花的 token 不多，没有算进 23.2 万。）

**交接物也会写错，所以第三步省不得。** 顺序也不能反：先修旧的，再做新的。要是跳过检查直接去做第 5 项，排乱了的账本会被存进硬盘，那时再找原因就难多了。

**第四步，挑一项。** 编号最小的、没通过的，是第 5 项。开工。

## 谁来开下一个窗口

窗口自己不会开下一个窗口，这是 harness 的事。Agent Loop 那一讲的循环管一个窗口里的一圈一圈，现在在它外面再套一层：

```python
def relay(max_windows=20):
    before = -1
    for n in range(1, max_windows + 1):
        # ①
        prompt = FIRST if n == 1 else NEXT
        messages = [{"role": "user", "content": prompt}]
        # ②
        agent_loop(messages)
        # ③
        features = json.load(open("feature_list.json"))
        now = sum(f["passes"] for f in features)
        print(f"窗口 {n} 结束，通过 {now}/{len(features)}")
        if now == len(features):
            return "全部通过"
        # ④
        if now <= before:
            return "这个窗口没有推进，停下来叫人看"
        before = now
    return "窗口用完了，停下来叫人看"
```

- **①** `messages` 每次都是全新的，里面只有开场的那段话。`FIRST` 是给第一个窗口的，让它拆清单、写检查脚本、做第一次提交；`NEXT` 就是上一节那段。
- **②** 原来的 Agent Loop，跑到模型停手为止。窗口还剩多少，模型多半看不到（Claude 的文档说，只有 Haiku 4.5 和已经退役的 Sonnet 4.5 会自己跟踪），所以要由 harness 数好 token，每圈告诉它一声。
- **③** 有没有做完，由程序去数清单，不听模型说。
- **④** 一个窗口下来通过的项数没有变多，多半是卡住了。再开新窗口只会在同一个地方再花一遍钱，停下来叫人看。`before` 从 −1 起，是因为第一个窗口可能只来得及拆清单，一项都没做完，那不算卡住。

让它跑两遍，`agent_loop` 换成照剧本改清单的假货。一遍顺利，一遍卡在第 5 项：

```
窗口 1 结束，通过 2/6
窗口 2 结束，通过 4/6
窗口 3 结束，通过 6/6
全部通过
```

```
窗口 1 结束，通过 2/6
窗口 2 结束，通过 4/6
窗口 3 结束，通过 4/6
这个窗口没有推进，停下来叫人看
```

## 压缩还是重置

上下文窗口那一讲用的是另一条路：窗口快满时，把早期的对话压成一段摘要，同一段对话接着聊。这叫**压缩**。这一讲用的是**重置**：清空，开一个全新的窗口，靠文件接上。

<figure class="fig">
<svg viewBox="0 0 480 180" role="img" aria-label="窗口满了以后，压缩和重置各留下什么">
<text x="8.0" y="23.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">满了</text><text x="8.0" y="41.0" font-size="13" text-anchor="start" style="fill:var(--muted)">10 万</text><rect x="119.0" y="8.0" width="32.0" height="30.0" rx="4" style="fill:var(--muted)"/><text x="135.0" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">固定</text><rect x="153.5" y="8.8" width="201.0" height="28.4" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="254.0" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">早一些的对话</text><rect x="357.5" y="8.8" width="99.0" height="28.4" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="407.0" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">最近几圈</text><text x="8.0" y="89.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">压缩</text><text x="8.0" y="107.0" font-size="13" text-anchor="start" style="fill:var(--muted)">同一段对话</text><rect x="119.0" y="74.0" width="32.0" height="30.0" rx="4" style="fill:var(--muted)"/><text x="135.0" y="94.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">固定</text><rect x="153.0" y="74.0" width="38.8" height="30.0" rx="4" style="fill:var(--warn)"/><text x="172.4" y="94.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">摘要</text><rect x="194.3" y="74.8" width="99.0" height="28.4" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="243.8" y="94.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">最近几圈</text><text x="8.0" y="155.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">重置</text><text x="8.0" y="173.0" font-size="13" text-anchor="start" style="fill:var(--muted)">全新的窗口</text><rect x="119.0" y="140.0" width="32.0" height="30.0" rx="4" style="fill:var(--muted)"/><text x="135.0" y="160.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">固定</text><rect x="153.0" y="140.0" width="62.6" height="30.0" rx="4" style="fill:var(--ok)"/><text x="184.3" y="160.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">文件</text><text x="306.8" y="94.0" font-size="14" text-anchor="start" style="fill:var(--warn)">模型临时写的，只在窗口里</text><text x="228.6" y="160.0" font-size="14" text-anchor="start" style="fill:var(--ok)">一路写下来的，在硬盘上</text>
</svg>
<figcaption>图 11　同一个装满的窗口，两种处理。「固定」是系统提示和工具清单，两种都不动。压缩画的是保留最近几圈原文的那一种。色块的长短是示意。</figcaption>
</figure>

| | 压缩 | 重置 |
| --- | --- | --- |
| 谁来写 | 快满时让模型临时总结 | 干活时一路写进文件 |
| 存在哪 | 窗口里 | 硬盘上，能翻旧的，人也能改 |
| 最近几圈 | 看做法：有的留着原文，有的也压进摘要 | 没了 |
| 没写下来的 | 多半还留个大意 | 彻底没了 |

各丢各的。用一组示意的数看它们怎么变。设压缩一次能留住九成的事；第二次压缩，压的是上一次的摘要加上后来的内容，早先那些事又只剩九成：

$$
\begin{aligned}
0.9 &\to 0.9^2 = 0.81 \\
&\to 0.9^3 = 0.729 \to 0.9^4 \approx 0.656
\end{aligned}
$$

重置只靠文件。设该写的事有八成写进去了，那第一次重置就丢掉两成。但写在文件里的，只要没有人删，就不会再少，换几次窗口都是八成。

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="换窗口次数和还留着的信息比例">
<line x1="52.0" y1="210.0" x2="452.0" y2="210.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.0" y1="34.0" x2="52.0" y2="210.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="44.0" y="39.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100%</text><text x="44.0" y="97.7" font-size="14" text-anchor="end" style="fill:var(--muted)">80%</text><text x="44.0" y="156.3" font-size="14" text-anchor="end" style="fill:var(--muted)">60%</text><text x="44.0" y="215.0" font-size="14" text-anchor="end" style="fill:var(--muted)">40%</text><text x="52.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="102.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="152.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="202.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="252.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="302.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="352.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="402.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><text x="452.0" y="230.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><polyline points="52.0,34.0 102.0,63.3 152.0,89.7 202.0,113.5 252.0,134.9 302.0,154.1 352.0,171.4 402.0,187.0 452.0,201.1" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><circle cx="102.0" cy="63.3" r="3.6" style="fill:var(--warn)"/><circle cx="152.0" cy="89.7" r="3.6" style="fill:var(--warn)"/><circle cx="202.0" cy="113.5" r="3.6" style="fill:var(--warn)"/><circle cx="252.0" cy="134.9" r="3.6" style="fill:var(--warn)"/><circle cx="302.0" cy="154.1" r="3.6" style="fill:var(--warn)"/><circle cx="352.0" cy="171.4" r="3.6" style="fill:var(--warn)"/><circle cx="402.0" cy="187.0" r="3.6" style="fill:var(--warn)"/><circle cx="452.0" cy="201.1" r="3.6" style="fill:var(--warn)"/><polyline points="52.0,34.0 102.0,92.7 152.0,92.7 202.0,92.7 252.0,92.7 302.0,92.7 352.0,92.7 402.0,92.7 452.0,92.7" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><circle cx="102.0" cy="92.7" r="3.6" style="fill:var(--ok)"/><circle cx="152.0" cy="92.7" r="3.6" style="fill:var(--ok)"/><circle cx="202.0" cy="92.7" r="3.6" style="fill:var(--ok)"/><circle cx="252.0" cy="92.7" r="3.6" style="fill:var(--ok)"/><circle cx="302.0" cy="92.7" r="3.6" style="fill:var(--ok)"/><circle cx="352.0" cy="92.7" r="3.6" style="fill:var(--ok)"/><circle cx="402.0" cy="92.7" r="3.6" style="fill:var(--ok)"/><circle cx="452.0" cy="92.7" r="3.6" style="fill:var(--ok)"/><polyline points="52.0,34.0 102.0,39.9 152.0,45.1 202.0,49.9 252.0,54.2 302.0,58.0 352.0,61.5 402.0,64.6 452.0,67.4" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><circle cx="102.0" cy="39.9" r="3.6" style="fill:var(--accent)"/><circle cx="152.0" cy="45.1" r="3.6" style="fill:var(--accent)"/><circle cx="202.0" cy="49.9" r="3.6" style="fill:var(--accent)"/><circle cx="252.0" cy="54.2" r="3.6" style="fill:var(--accent)"/><circle cx="302.0" cy="58.0" r="3.6" style="fill:var(--accent)"/><circle cx="352.0" cy="61.5" r="3.6" style="fill:var(--accent)"/><circle cx="402.0" cy="64.6" r="3.6" style="fill:var(--accent)"/><circle cx="452.0" cy="67.4" r="3.6" style="fill:var(--accent)"/><text x="307.0" y="44.0" font-size="15" text-anchor="start" style="fill:var(--accent)">压缩，同时写文件</text><text x="332.0" y="114.7" font-size="15" text-anchor="start" style="fill:var(--ok)">重置，只靠文件</text><text x="282.0" y="195.4" font-size="15" text-anchor="end" style="fill:var(--warn)">只压缩</text><text x="452.0" y="250.0" font-size="14" text-anchor="end" style="fill:var(--muted)">换过几次窗口</text><text x="8.0" y="15.0" font-size="14" text-anchor="start" style="fill:var(--muted)">还留着的事</text>
</svg>
<figcaption>图 12　示意：每压一次留住 90%；写进文件的有 80%，写进去就一直在。前两次压缩留得更多，从第三次起文件反超。</figcaption>
</figure>

只换一两次窗口，压缩留得多；从第 3 次起，73% 对 80%，文件反超。两样一起用最好：一件事要两边都丢，才算真丢。换过 4 次以后，没写进文件的是 0.2，压缩弄丢的是 $1 - 0.656 = 0.344$。假设两边各丢各的，互不相干，两边都丢的机会就是把两个数相乘，剩下的是：

$$
1 - 0.2 \times 0.344 \approx 0.931
$$

<details class="pause"><summary>停一下：如果交接写得很差，该写的只写进去一半，要换几次窗口，文件才比压缩留得多？</summary>

看 $0.9^k$ 什么时候小于 0.5。接着往下乘：$0.9^5 \approx 0.590$，$0.9^6 \approx 0.531$，$0.9^7 \approx 0.478$。要到第 7 次。

所以重置不是天生就好，它的好处全在文件写得全不全。像这样只写进去一半，前六次都是压缩留得多。

</details>

那该选哪个？两家做法不同，同一家也在变：

- Anthropic 早先用 Sonnet 4.5 时发现，它快到窗口上限时会急着收尾，活没干完就想结束。压缩以后还是同一段对话，这个毛病还在，光靠压缩治不好，得重置。
- 换成 Opus 4.5，这个毛病基本没有了。2026 年 3 月那篇文章里，他们就去掉了重置，一段对话做到底，由程序自动压缩。
- Claude 的文档（2026 年 12 月查）又建议考虑直接开新窗口，理由是新模型很擅长从文件里找回进度。OpenAI 的建议则是把压缩当成长任务的默认做法。

所以没有定论，要拿自己的任务和自己用的模型去试。产品里两样都有：在 Claude Code 里，`/compact` 是压缩，整段对话换成一份摘要，最近几圈的原文也不留；`/clear` 是清空重来。不去管它，快满时会自动压缩，做法和 `/compact` 一样。不管选哪样，**清单、进度文件和提交都要有**。压缩时它们是保底的，重置时它们是全部。

## 谁说了算「做完」

还剩一个漏洞：清单里的 `true` 是模型自己填的。假设它交上来这样一版网页，六项都标着 `true`。先跑单元测试，它只试单个函数对不对：

```
1 记一笔  通过
2 删一笔  通过
3 按月份筛选  通过
4 分类合计  通过
5 save() 存进去，load() 读出来  通过
6 csv() 有表头，行数对  通过
```

全过。再像用户那样，从头点一遍，这叫**端到端**检查：

```
1 记一笔  通过
2 删一笔  通过
3 按月份筛选  通过
4 分类合计  通过
5 关掉再打开，账还在  没通过：应该是 ["火锅","地铁","午饭"]，实际是 []
6 导出 CSV，Excel 打开不乱码  没通过：开头少了 BOM 标记，Excel 打开会乱码
```

坏了两项。第 5 项的 `save()` 函数写得没错，能存能读，可是「记一笔」的时候没有人叫它：

```js
add(date, yuan, kind, note) {
  rows.push({ date, fen: Math.round(yuan * 100), kind, note });
  save();     // 这版网页少了这一行
},
```

单元测试自己叫了 `save()`，所以通过；用户不会去叫 `save()`，所以账没了。第 6 项也是，文件里的字一个不差，只是开头少了一个叫 BOM 的标记：三个字节，告诉程序这份文件用的是 UTF-8。没有它，Excel 可能按别的编码去读，中文就成了乱码。（微软的说明也这样写：带 BOM 的能直接打开，不带的要从「数据」菜单导入。）Anthropic 那篇文章也说，模型常常改完代码、跑过单元测试就标成通过，直到给它浏览器、要求它像人一样去点，才查出这些毛病。

### 验收严一点，差多少

设每次交活，有 70% 的机会真做对了（示意）。做对的都放行；没做对的，看验收能抓住多少：自己看一眼抓两成，单元测试抓一半，从头点一遍抓九成。被抓住的打回去重做。

先算「自己看一眼」。交 100 次活，70 次是对的，30 次不对。30 次里抓住 6 次，**漏过 24 次**，也标成了 `true`。所以清单里标 `true` 的一共 $70 + 24 = 94$ 次，真对的占：

$$
\frac{70}{94} \approx 74.5\%
$$

打回去的 6 次重做一遍，还是同样的比例，不影响这个数。另外两种同样算：

$$
\begin{aligned}
\text{单元测试：}& \frac{70}{70 + 15} \approx 82.4\% \\[12pt]
\text{点一遍：}& \frac{70}{70 + 3} \approx 95.9\%
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="100 次交活在三种验收下，各有多少做对、漏过、打回">
<text x="8.0" y="28.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">自己看一眼</text><rect x="8.0" y="36.0" width="274.5" height="28.0" rx="4" style="fill:var(--accent)"/><text x="146.2" y="55.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">做对了 70</text><rect x="284.5" y="36.0" width="92.8" height="28.0" rx="4" style="fill:var(--warn)"/><text x="331.9" y="55.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">漏过 24</text><rect x="380.1" y="36.8" width="22.1" height="26.4" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><text x="472.0" y="55.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">74.5%</text><text x="8.0" y="102.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">单元测试</text><rect x="8.0" y="110.0" width="274.5" height="28.0" rx="4" style="fill:var(--accent)"/><text x="146.2" y="129.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">做对了 70</text><rect x="284.5" y="110.0" width="57.3" height="28.0" rx="4" style="fill:var(--warn)"/><text x="314.1" y="129.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">漏过 15</text><rect x="344.6" y="110.8" width="57.7" height="26.4" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><text x="373.4" y="129.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">打回 15</text><text x="472.0" y="129.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">82.4%</text><text x="8.0" y="176.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">像用户一样点一遍</text><rect x="8.0" y="184.0" width="274.5" height="28.0" rx="4" style="fill:var(--accent)"/><text x="146.2" y="203.0" font-size="14" text-anchor="middle" style="fill:var(--paper)">做对了 70</text><rect x="284.5" y="184.0" width="9.9" height="28.0" rx="4" style="fill:var(--warn)"/><rect x="297.2" y="184.8" width="105.1" height="26.4" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><text x="349.7" y="203.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">打回 27</text><text x="472.0" y="203.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">95.9%</text><text x="472.0" y="20.0" font-size="14" text-anchor="end" style="fill:var(--muted)">清单里真对的</text>
</svg>
<figcaption>图 13　示意：100 次交活，70 次真的做对了。橙色是没做对却被标成通过的，最上面打回 6 次，最下面漏过 3 次。</figcaption>
</figure>

写成一般的式子，做对的机会是 $p$，抓住毛病的机会是 $c$：

$$
\text{真对的比例} = \frac{p}{p + (1 - p)(1 - c)}
$$

拿最后一种代回去，$p = 0.7$，$c = 0.9$，分母是 $0.7 + 0.3 \times 0.1 = 0.73$，$0.7 / 0.73$ 还是 95.9%。

三张清单看上去一模一样，全是 `true`。差别只在 $c$。

严的代价是返工。每交 100 次活，「自己看一眼」放行 94 次，「点一遍」只放行 73 次。要放行 100 项，后者得交 $100 / 0.73 \approx 137$ 次活，前者只要 106 次。

### 让另一个 Agent 来验

还可以把验收交给另一个 Agent：它有自己的窗口，没看过代码是怎么写出来的，只拿着清单去点网页。Anthropic 2026 年 3 月的文章讲了两条经验：

- **自己评自己，总是偏宽。** 把做的和验的分开，再把验的那个调得挑剔一些，比让做的那个学会自我批评容易得多。
- **刚分开时也不行。** 他们的验收 Agent 一开始会找到毛病，再说服自己「问题不大」，放过去。改了好几轮提示才像样。

它贵不贵？文章列出了一次完整运行的花费，做一个网页版的音乐制作软件。验收三轮，$3.24 + 3.09 + 4.06 = 10.39$ 美元，全程 124.70 美元，只占 8.3%。花得多的是它挑出毛病以后的两轮返工，42.77 美元，占 34%。（剩下的大头是第一轮开发，71.08 美元。）文章也说，任务要是没有超出模型自己能做好的范围，这一步就是多余的开销。

### 把「做完」写成一句能检查的话

现在的编程工具把这件事做成了命令。Claude Code 和 Codex 都有 `/goal`，后面写一个条件，没达到就自动接着干。好的条件有三样：一个量得出来的结果，怎么证明，什么不许碰坏。写给这个网页就是：

```
/goal node check.mjs 六项全部通过，
feature_list.json 除 passes 外没有改动；
最多 20 轮
```

有一处要留心。Claude Code 每轮结束后，会让另一个小模型来判断条件满足没有，但它只读对话，不会自己去跑命令（2026 年 12 月的文档）。所以条件要写成**结果会出现在输出里**的样子。「代码质量好」它没法判断，「`node check.mjs` 六项全部通过」可以。

条件里漏了什么，模型就可能牺牲什么。OpenAI 的教程举过一个例子：让 Codex 把结账变快（数据是练习用的），四种配置里最快的那个只要 101 ms，却有一条正确性测试没过。所以「不许碰坏什么」要一起写进去。

<details class="pause"><summary>停一下：「把记账网页做得好用一点」能当结束条件吗？怎么改？</summary>

不能。什么叫好用，没有人量得出来，模型随时可以说「已经好用了」。

改成看得见的事：「从打开网页到记完一笔，点击不超过 3 次；`node check.mjs` 仍然全部通过。」前半句是结果，也说了怎么数；后半句是不许碰坏的。

</details>

## 什么时候不值得

这一套不是白来的：要拆清单，要写进度，每个新窗口都要开场。只有一两项功能时：

<figure class="fig">
<svg viewBox="0 0 480 250" role="img" aria-label="功能项数和两种做法的总用量">
<line x1="48.0" y1="206.0" x2="448.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="48.0" y1="26.0" x2="48.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="40.0" y="211.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="40.0" y="159.6" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><text x="40.0" y="108.1" font-size="14" text-anchor="end" style="fill:var(--muted)">40</text><text x="40.0" y="56.7" font-size="14" text-anchor="end" style="fill:var(--muted)">60</text><polyline points="73.0,194.4 123.0,185.4 173.0,159.7 223.0,134.0 273.0,108.3 323.0,82.6 373.0,56.9 423.0,31.1" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><circle cx="73.0" cy="194.4" r="4" style="fill:var(--warn)"/><circle cx="123.0" cy="185.4" r="4" style="fill:var(--warn)"/><circle cx="173.0" cy="159.7" r="4" style="fill:var(--warn)"/><circle cx="223.0" cy="134.0" r="4" style="fill:var(--warn)"/><circle cx="273.0" cy="108.3" r="4" style="fill:var(--warn)"/><circle cx="323.0" cy="82.6" r="4" style="fill:var(--warn)"/><circle cx="373.0" cy="56.9" r="4" style="fill:var(--warn)"/><circle cx="423.0" cy="31.1" r="4" style="fill:var(--warn)"/><polyline points="73.0,194.4 123.0,185.4 173.0,174.9 223.0,165.9 273.0,155.3 323.0,146.3 373.0,135.8 423.0,126.8" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><circle cx="73.0" cy="194.4" r="4" style="fill:var(--accent)"/><circle cx="123.0" cy="185.4" r="4" style="fill:var(--accent)"/><circle cx="173.0" cy="174.9" r="4" style="fill:var(--accent)"/><circle cx="223.0" cy="165.9" r="4" style="fill:var(--accent)"/><circle cx="273.0" cy="155.3" r="4" style="fill:var(--accent)"/><circle cx="323.0" cy="146.3" r="4" style="fill:var(--accent)"/><circle cx="373.0" cy="135.8" r="4" style="fill:var(--accent)"/><circle cx="423.0" cy="126.8" r="4" style="fill:var(--accent)"/><text x="73.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="123.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="173.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="223.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="273.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="323.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="373.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><text x="423.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="311.0" y="78.6" font-size="15" text-anchor="end" style="fill:var(--warn)">没有交接 48</text><text x="329.0" y="170.3" font-size="15" text-anchor="start" style="fill:var(--accent)">有交接 23.2</text><text x="448.0" y="246.0" font-size="14" text-anchor="end" style="fill:var(--muted)">一共几项</text><text x="8.0" y="15.0" font-size="14" text-anchor="start" style="fill:var(--muted)">总用量（万）</text>
</svg>
<figcaption>图 14　一项、两项时两个点叠在一起：一个窗口就够，交接没有用武之地。从第三项起才分开。</figcaption>
</figure>

两项是 $1 + 3.5 \times 2 = 8$ 万，一个窗口就做完，两条线叠在一起，清单和进度文件白写。从第 3 项起，不留交接的那条每多一项就多 10 万，另一条平均只多不到 4 万。所以动手前先估一下：**项数乘每项的用量，装得进一个窗口，就直接做。**

再往上加东西，更要算账。Anthropic 那篇文章拿同一句需求比过，做一个复古游戏的制作工具：单个 Agent 用了 20 min、9 美元；一个规划、一个做、一个验收的整套，用了 6 h、200 美元，贵了二十多倍。便宜的那个做出来，游戏玩不了；贵的那个能玩，功能也多得多。（两边做的东西不一样多，所以不能只比钱。）

文章的另一半是往回拆：换上更强的模型以后，「一次只做一项」这样的切分去掉了，它也能连着做两个多小时不乱。**每一个部件，都是在补模型当时的某个短处。** 换了模型，就一个一个拆掉试试，看还需不需要。

真到了大项目，这些土办法一样管用。2026 年 2 月，Anthropic 的一位研究员让 16 个 Agent 一起写 C 语言编译器，两周里前后开了将近 2,000 次会话，写出 10 万行代码，花了将近 2 万美元。每次会话都从空的窗口开始，靠的就是进度文件、Git 和一套写得很严的测试。

## 实验里讲了什么

1. **窗口接力**：图 4 和图 9 并排放。窗口大小、每项用量、摸现场的代价都能拖，「读交接物」和「不够就停」可以单独关掉。默认是正文的 48 万和 23.2 万。
2. **写交接单**：给一份会话记录，自己勾要留下的，看下一个窗口能答出图 7 里的几个问题，还要再花多少去摸。
3. **停手线**：图 10 的曲线。拖停手线、拖每项用量的起伏，再随手抽几次看看实际会怎样。
4. **压缩和重置**：图 12 的三条线，加上 100 件事一件一件看留没留下。
5. **亲手验收**：一个真能用的记账网页，Agent 说六项全好了。自己点一遍，给每一项判通过不通过，再和两套检查对答案。
6. **验收严不严**：图 13 的三条，做对的机会和抓住毛病的机会都能拖，再用 20,000 次模拟对一遍公式。

## 和前后两讲的关系

上一讲《多模型网关与多 Agent 编排》是横着分工：几个窗口同时干，各管一块，最后汇总。这一讲是竖着接力：一个窗口接一个窗口，干同一件活。两讲都要把话写给一个没看过前文的人，上一讲写在派活的便条里，这一讲写在文件里。压缩和窗口的长度是上下文窗口那一讲的内容，`git restore` 是 Git 那一讲的内容。

下一讲《Agent 跑到一半断电了》是图 1 上面那一行：窗口没满，程序先断了。历史能读回来，可是付过的款不能再付一遍。

## 延伸阅读

- Justin Young，[*Effective harnesses for long-running agents*](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)，Anthropic（2025-11-26）。两种失败、功能清单、进度文件和开场几步的出处，[示例程序和提示原文](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding)都公开。
- Prithvi Rajasekaran，[*Harness design for long-running application development*](https://www.anthropic.com/engineering/harness-design-long-running-apps)，Anthropic（2026-03-24）。压缩和重置的区别，验收 Agent，9 美元对 200 美元，以及怎么往回拆。
- Nicholas Carlini，[*Building a C compiler with a team of parallel Claudes*](https://www.anthropic.com/engineering/building-c-compiler)，Anthropic（2026-02-05）。将近 2,000 次会话的真实例子。
- OpenAI，[*Using Goals in Codex*](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex)；Claude Code 文档，[*Keep Claude working toward a goal*](https://code.claude.com/docs/en/goal)。怎么写能检查的结束条件。
- OpenAI，[*Shell + Skills + Compaction*](https://developers.openai.com/blog/skills-shell-tips)；Claude 文档，[多窗口任务的建议](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)。压缩和重置，两种不同的偏向。
