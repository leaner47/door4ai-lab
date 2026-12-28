---
title: "Agent 跑到一半断电了：怎么接着跑，又不把钱付两遍"
description: "出差助手要做三件事：查酒店、付 480 元定金、给客户发邮件。在每一步的前后各断一次电，看重启以后会付几笔钱。从头再来，6 个断点里有 3 个付两遍；每做完一步记一行日志，剩 1 个；付款时再带一个固定的编号，剩 0 个。接着看对方不认编号怎么办，怎么停下来等人批准，哪些工具可以放心重做。六个实验。"
pubDate: 2026-12-28
tags: ["Agent", "断点续跑", "幂等", "Harness"]
lab: /labs/durable-agent/
series: ai-mastery
order: 137
---

<!-- 本文由 labs-src/durable-agent/toy.py 从 article.src.md 生成，图、命令输出和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

Agent 做到哪了，只记在内存里。程序一断，内存就空了，重启以后只能从头再来。查过的酒店再查一遍没有关系，付过的钱再付一遍就出事了。

办法有三样，前一样盖不住的，由后一样来补：

1. **记日志。** 每做完一件事，往硬盘上写一行。重启以后照着日志走，写过的直接用，不再做。
2. **带编号。** 有一个空隙日志盖不住：请求发出去了，结果还没写下来。所以付款时带上一个固定的编号，对方看到同一个编号，只扣一次钱。
3. **先查再做。** 对方不认编号，就先查一查上次办成没有。连查都查不了，只能在「可能做两遍」和「可能一遍没做」之间选一个。

这一讲用一个三步的小任务走到底，在每一步的前后各断一次电。文中的输出和笔数，都是真的把 Agent 的进程强行杀掉、再重新启动跑出来的。模型是按规则写便条的假模型，酒店、付款、发信也是本机上的假服务。

## 例子：三步的出差任务

用户说：「在静安寺附近订一家评分高的酒店，把定金付了，再给客户发封邮件，告诉他我住哪。」

Agent 有三个工具：`search_hotels` 查酒店，`pay_deposit` 付定金，`send_email` 发邮件。外面套的还是 Agent Loop 那一讲的循环：模型写一张便条，程序照着去办，把结果接在消息数组后面，再问一次模型。

为了数得清，把时间定死（示意）：模型想一次 1.2 s，工具的请求一来一回 0.6 s，最后写回答 0.6 s。三步加一次回答，一共

$$
3 \times (1.2 + 0.6) + 0.6 = 6\ \text{s}
$$

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="三步任务的时间线，每步模型想 1.2 秒、请求来回 0.6 秒，消息数组从 1 条变到 8 条">
<text x="93.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">① 查酒店</text><text x="219.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">② 付定金</text><text x="345.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">③ 发邮件</text><rect x="30.0" y="32.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="54.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="114.0" y="32.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="54.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">查</text><rect x="156.0" y="32.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="54.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="240.0" y="32.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="261.0" y="54.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">付</text><rect x="282.0" y="32.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="324.0" y="54.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="366.0" y="32.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="387.0" y="54.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">发</text><rect x="408.0" y="32.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="429.0" y="54.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">答</text><line x1="30.0" y1="82.0" x2="450.0" y2="82.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="30.0" y1="78.0" x2="30.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="30.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="156.0" y1="78.0" x2="156.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="156.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.8</text><line x1="240.0" y1="78.0" x2="240.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="240.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="282.0" y1="78.0" x2="282.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="282.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.6</text><line x1="408.0" y1="78.0" x2="408.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="408.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5.4</text><line x1="450.0" y1="78.0" x2="450.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="450.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6 s</text><line x1="30.0" y1="112.0" x2="30.0" y2="122.0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="17.0" y="122.0" width="26.0" height="26.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="30.0" y="140.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><line x1="114.0" y1="112.0" x2="114.0" y2="122.0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="101.0" y="122.0" width="26.0" height="26.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="114.0" y="140.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><line x1="156.0" y1="112.0" x2="156.0" y2="122.0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="143.0" y="122.0" width="26.0" height="26.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="156.0" y="140.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><line x1="240.0" y1="112.0" x2="240.0" y2="122.0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="227.0" y="122.0" width="26.0" height="26.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="240.0" y="140.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><line x1="282.0" y1="112.0" x2="282.0" y2="122.0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="269.0" y="122.0" width="26.0" height="26.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="282.0" y="140.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><line x1="366.0" y1="112.0" x2="366.0" y2="122.0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="353.0" y="122.0" width="26.0" height="26.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="366.0" y="140.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><line x1="408.0" y1="112.0" x2="408.0" y2="122.0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="395.0" y="122.0" width="26.0" height="26.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="408.0" y="140.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">7</text><line x1="450.0" y1="112.0" x2="450.0" y2="122.0" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="437.0" y="122.0" width="26.0" height="26.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="450.0" y="140.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">8</text><text x="17.0" y="174.0" font-size="15" text-anchor="start" style="fill:var(--muted)">内存里的消息数组：从 1 条变到 8 条</text>
</svg>
<figcaption>图 1　正常跑一遍，一共 6 s。看下面那排方格：每有一条新消息就多一格，它们全在内存里。</figcaption>
</figure>

程序每做一件事打印一行。正常跑完是这样：

```
真做  1 模型  便条：查酒店
真做  1 工具  2 家酒店
真做  2 模型  便条：付定金，南风酒店，480 元
真做  2 工具  回执 R-1，480 元
真做  3 模型  便条：发邮件，「我住南风酒店」
真做  3 工具  已发出
真做  4 模型  酒店订好了，邮件也发了。
```

数字是第几步。「模型」是模型写的，「工具」是工具交回来的。第 4 次模型没有写便条，写的是回答，循环就结束了。这时付款服务的账本上有一笔，480 元，对的。

## 断电，从头再来

这里说的断电，不一定真的是停电。笔记本没电了，程序用光内存被系统杀掉，服务器要换新版本、把旧程序停掉，对 Agent 来说都一样：进程（跑起来的那个程序）在某一刻突然没了。程序与进程那一讲说过，进程一没，它的内存也跟着没了。

假设第 4.0 s 断电。这时酒店查过了，定金付过了，模型正在想第 ③ 步。重启以后，新进程的消息数组里只有用户那一句话，前面发生过什么，它一无所知，只能从第 ① 步做起：

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="第 4 秒断电后从头再来，付款做了两遍">
<text x="30.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">第一次</text><rect x="30.0" y="30.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="52.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="114.0" y="30.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="52.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">查</text><rect x="156.0" y="30.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="52.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="240.0" y="30.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="261.0" y="52.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">付</text><rect x="282.0" y="30.0" width="28.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><line x1="310.0" y1="22.0" x2="310.0" y2="72.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="320.0" y="52.0" font-size="15" text-anchor="start" style="fill:var(--warn)">4.0 s 断电</text><text x="30.0" y="104.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">重启以后</text><rect x="30.0" y="114.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="136.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="114.0" y="114.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="136.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">查</text><rect x="156.0" y="114.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="136.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="240.0" y="114.0" width="42.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="261.0" y="136.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">付</text><rect x="282.0" y="114.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="324.0" y="136.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="366.0" y="114.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="387.0" y="136.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">发</text><rect x="408.0" y="114.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="429.0" y="136.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">答</text><line x1="30.0" y1="164.0" x2="450.0" y2="164.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="30.0" y1="160.0" x2="30.0" y2="168.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="30.0" y="185.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="156.0" y1="160.0" x2="156.0" y2="168.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="156.0" y="185.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.8</text><line x1="240.0" y1="160.0" x2="240.0" y2="168.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="240.0" y="185.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="282.0" y1="160.0" x2="282.0" y2="168.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="282.0" y="185.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.6</text><line x1="408.0" y1="160.0" x2="408.0" y2="168.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="408.0" y="185.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5.4</text><line x1="450.0" y1="160.0" x2="450.0" y2="168.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="450.0" y="185.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6 s</text><text x="30.0" y="218.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">付款服务的账本</text><rect x="30.0" y="230.0" width="200.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="130.0" y="251.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">R-1　南风酒店　480 元</text><rect x="250.0" y="230.0" width="200.0" height="32.0" rx="4" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="350.0" y="251.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">R-2　南风酒店　480 元</text>
</svg>
<figcaption>图 2　第 4.0 s 断电，从头再来。看橙色那一块：重启后第 3.0 s，又发出一次付款请求，账本上多了一笔。</figcaption>
</figure>

酒店查了两遍，定金也付了两遍，一共 $480 \times 2 = 960$ 元。两步都重做了，只有一步出事。差别在于多做一遍以后，**外面的世界变没变**。查酒店不改变任何东西；付定金，每做一遍就少 480 元。

Agent Loop 那一讲教过，工具失败了就再试一次。那里的工具是查天气，正好是多做一遍也没关系的那种。换成付款，就不能照搬了。

<details class="pause"><summary>停一下：如果是第 2.0 s 断电，从头再来，定金会付几笔？</summary>

一笔。第 2.0 s 时模型还在想第 ② 步，付款的请求要到第 3.0 s 才发出。重启以后再走到付款，那才是第一次付。多做的只有查酒店。

</details>

## 数清 6 个断点

那么到底断在哪里才会出事？每一步都有两种断法：

- **前**：请求还没发出去就断了。模型还在想的时候，也算在这里。
- **后**：请求已经发出去了，结果还没用上，就断了。

为什么按「请求发没发出去」来分？因为请求一离开你的电脑，就收不回来了。对方收到就会办，不管你这边还在不在。《工具要跑二十分钟，谁来等》那一讲见过同样的事：连接断了，测试照样跑完。

三步，每步两种，一共 $3 \times 2 = 6$ 个断点。让它在每个断点真的断一次，再从头跑完，数一数付了几笔、发了几封：

| 断在哪里 | 付款 | 邮件 |
| --- | --- | --- |
| ① 查酒店，请求发出前 | 1 | 1 |
| ① 请求发出后 | 1 | 1 |
| ② 付定金，请求发出前 | 1 | 1 |
| ② 请求发出后 | <b>2</b> | 1 |
| ③ 发邮件，请求发出前 | <b>2</b> | 1 |
| ③ 请求发出后 | <b>2</b> | <b>2</b> |

6 个断点里，3 个付了两遍。把它们放回时间线上：

<figure class="fig">
<svg viewBox="0 0 480 124" role="img" aria-label="断电的时刻和付款笔数">
<text x="72.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">①前</text><text x="135.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">①后</text><text x="198.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">②前</text><text x="261.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">②后</text><text x="324.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">③前</text><text x="387.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">③后</text><text x="429.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">答</text><rect x="30.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="114.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="156.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="240.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="261.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="282.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="324.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2 笔</text><rect x="366.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="387.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="408.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="429.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><text x="30.0" y="80.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">从头再来</text><text x="450.0" y="80.0" font-size="15" text-anchor="end" style="fill:var(--warn)">6 个断点里 3 个付两遍</text><line x1="30.0" y1="96.0" x2="450.0" y2="96.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="30.0" y1="92.0" x2="30.0" y2="100.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="30.0" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="114.0" y1="92.0" x2="114.0" y2="100.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="114.0" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.2</text><line x1="156.0" y1="92.0" x2="156.0" y2="100.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="156.0" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.8</text><line x1="240.0" y1="92.0" x2="240.0" y2="100.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="240.0" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="282.0" y1="92.0" x2="282.0" y2="100.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="282.0" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.6</text><line x1="366.0" y1="92.0" x2="366.0" y2="100.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="366.0" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4.8</text><line x1="408.0" y1="92.0" x2="408.0" y2="100.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="408.0" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5.4</text><line x1="450.0" y1="92.0" x2="450.0" y2="100.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="450.0" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6 s</text>
</svg>
<figcaption>图 3　横轴是断电的时刻，格子里是一共付了几笔。从第 3.0 s 发出付款请求起，断在哪里都会付两遍。</figcaption>
</figure>

最右边的「答」是模型在写最后的回答，三步都已经做完，所以不算在 6 个断点里。断在那里，照样付两遍。

橙色从第 3.0 s 一直到第 6 s，正好占一半。随便哪一刻断电，有一半的可能付两遍。

## 每做完一件事，记一行

内存靠不住，就写到硬盘上。每做完一件事，往一个文件的末尾加一行，写明这是第几步、结果是什么。这个文件就是**日志**。（数据库那一讲也有一份日志，抄的是旧值，用来退回去；这一份记的是做完的事，用来接着走。Trace 那一讲也记录每一步，那是事后给人翻看的；这一份是给程序自己读的。）

还是第 4.0 s 断电，这时硬盘上已经有 4 行（第 2 行里的酒店名单太长，用 … 代替）：

```json
{"name": "1 模型", "value": {"call": "search_hotels", "args": {"near": "静安寺"}}}
{"name": "1 工具", "value": {"hotels": […]}}
{"name": "2 模型", "value": {"call": "pay_deposit", "args": {"hotel": "南风酒店", "amount": 480}}}
{"name": "2 工具", "value": {"receipt": "R-1", "amount": 480}}
```

怎么用它？Agent 的循环里，真正对外动手的只有两处：调模型，跑工具。把这两处都包进一个函数：

```python
def once(log, name, do):
    if name in log:                       # 日志里有：直接用，不再做
        return log[name]
    value = do()                          # 日志里没有：真的去做
    with open(LOG, "a") as f:             # 做完，往日志末尾加一行
        f.write(json.dumps({"name": name, "value": value}, ensure_ascii=False) + "\n")
        f.flush(); os.fsync(f.fileno())   # 让系统把它交给硬盘，再往下走
    log[name] = value
    return value
```

意思是：叫 `name` 的这件事，日志里有，就把记下的结果拿来；没有，才真的去做，做完马上记下。`fsync` 那一句不能省：程序与进程那一讲说过，写文件时，系统会先放在内存里攒一会儿，这时停电，攒着的就没了。它的作用是让系统别再攒着，把数据交给硬盘，再往下走。（苹果电脑上还差一步：硬盘自己也有缓存，要连它一起等，得换成 `fcntl.fcntl(f.fileno(), fcntl.F_FULLFSYNC)`。）

循环几乎没有变，只是那两处外面多了一层 `once`：

```python
def agent(goal):
    log = load(LOG)                       # 重启以后，先把日志读回来
    messages, step = [goal], 1
    while True:
        note = once(log, f"{step} 模型", lambda: ask_model(messages))
        messages.append(note)
        if "call" not in note:            # 没有便条，就是回答了
            return note["text"]
        key = f"{TASK}:{step}"            # 任务编号加步号，后面讲
        result = once(log, f"{step} 工具", lambda: run_tool(note, key))
        messages.append(result)
        step += 1
```

（真跑的程序里还有几行专门用来制造断电的代码，这里去掉了。）有三处要说明：

- `load` 把日志一行行读回来，放进一个字典。最后一行如果只写了半截，就截掉，当它没记过。
- `lambda: ask_model(messages)` 的意思是「要做的事是这个，先别做」。做不做，由 `once` 看过日志再决定。
- `key` 先不管，等一下就会用到。

重启以后，程序还是从第一行开始跑。但每走到一个 `once`，都先看日志：

<figure class="fig">
<svg viewBox="0 0 480 248" role="img" aria-label="第一次运行往日志里写了四行，重启后先读四行再从第三步接着做">
<text x="30.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">第一次</text><rect x="30.0" y="30.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="52.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="114.0" y="30.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="52.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">查</text><rect x="156.0" y="30.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="52.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="240.0" y="30.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="261.0" y="52.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">付</text><rect x="282.0" y="30.0" width="28.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><line x1="310.0" y1="22.0" x2="310.0" y2="72.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="320.0" y="52.0" font-size="15" text-anchor="start" style="fill:var(--warn)">断电</text><line x1="114.0" y1="66.0" x2="78.2" y2="95.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M72.0 100.0 L76.5 91.1 L81.7 97.4 z" style="fill:var(--accent)"/><rect x="30.0" y="102.0" width="84.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="72.0" y="122.2" font-size="15" text-anchor="middle" style="fill:var(--accent)">1 模型</text><line x1="156.0" y1="66.0" x2="162.2" y2="92.2" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M164.0 100.0 L157.9 92.0 L165.9 90.2 z" style="fill:var(--accent)"/><rect x="122.0" y="102.0" width="84.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="164.0" y="122.2" font-size="15" text-anchor="middle" style="fill:var(--accent)">1 工具</text><line x1="240.0" y1="66.0" x2="252.6" y2="92.8" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M256.0 100.0 L248.4 93.5 L255.8 90.0 z" style="fill:var(--accent)"/><rect x="214.0" y="102.0" width="84.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="256.0" y="122.2" font-size="15" text-anchor="middle" style="fill:var(--accent)">2 模型</text><line x1="282.0" y1="66.0" x2="340.9" y2="96.3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M348.0 100.0 L338.0 99.4 L341.8 92.2 z" style="fill:var(--accent)"/><rect x="306.0" y="102.0" width="84.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="348.0" y="122.2" font-size="15" text-anchor="middle" style="fill:var(--accent)">2 工具</text><text x="400.0" y="122.0" font-size="15" text-anchor="start" style="fill:var(--accent)">日志</text><text x="30.0" y="172.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">重启以后</text><rect x="30.0" y="182.0" width="9.0" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><rect x="41.0" y="182.0" width="9.0" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><rect x="52.0" y="182.0" width="9.0" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><rect x="63.0" y="182.0" width="9.0" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><rect x="76.0" y="182.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="118.0" y="204.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="160.0" y="182.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="181.0" y="204.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">发</text><rect x="202.0" y="182.0" width="42.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="223.0" y="204.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">答</text><text x="30.0" y="238.0" font-size="15" text-anchor="start" style="fill:var(--accent)">照抄 4 行</text><text x="254.0" y="204.0" font-size="15" text-anchor="start" style="fill:var(--fg)">只花 2.4 s，没有再付</text>
</svg>
<figcaption>图 4　蓝色是日志。第一次运行每做完一件事就落下一行；重启以后先把这 4 行照抄一遍，再从第 ③ 步真的往下做。</figcaption>
</figure>

真的重启，打印出来是这样：

```
日志  1 模型  便条：查酒店
日志  1 工具  2 家酒店
日志  2 模型  便条：付定金，南风酒店，480 元
日志  2 工具  回执 R-1，480 元
真做  3 模型  便条：发邮件，「我住南风酒店」
真做  3 工具  已发出
真做  4 模型  酒店订好了，邮件也发了。
```

前 4 行是「日志」，一眨眼就过去了。它们走完，消息数组又变回断电前的样子，程序也不知道自己断过。从第 5 行起，才真的往下做。这个过程叫**重放**（replay）。定金只付了一笔。

<details class="pause"><summary>停一下：不断电的话，模型要调 4 次。第 4.0 s 断电，从头再来和重放，各要调几次？</summary>

断电之前已经调了 3 次，第 3 次没等到回复就断了。

从头再来，重启以后再调 4 次，一共 $3 + 4 = 7$ 次。

重放，前两次的回复在日志里，只要再调第 ③ 步和最后的回答，一共 $3 + 2 = 5$ 次。所以日志除了防重复，还省下了已经花掉的时间和 token。任务做了一个小时才断，这笔就很可观。

</details>

## 模型的回复也要记

有人会想：工具的结果记下来就够了，模型又没有动手，重启以后再问一遍不就行了？试一次。把「模型」的那几行不写进日志，别的都不变，还是第 4.0 s 断电：

<figure class="fig">
<svg viewBox="0 0 480 206" role="img" aria-label="没记模型的回复，重启后模型换了一家酒店，钱和邮件对不上">
<text x="14.0" y="30.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">第一次</text><rect x="14.0" y="42.0" width="128.0" height="48.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="78.0" y="62.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">模型：付给</text><text x="78.0" y="81.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">南风酒店</text><line x1="144.0" y1="66.0" x2="164.0" y2="66.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M172.0 66.0 L162.9 70.1 L162.9 61.9 z" style="fill:var(--muted)"/><rect x="174.0" y="42.0" width="128.0" height="48.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="238.0" y="62.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">付了，记日志</text><text x="238.0" y="81.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">R-1　480 元</text><line x1="326.0" y1="38.0" x2="326.0" y2="96.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="338.0" y="72.0" font-size="15" text-anchor="start" style="fill:var(--warn)">断电</text><text x="14.0" y="134.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">重启以后</text><rect x="14.0" y="146.0" width="128.0" height="48.0" rx="4" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="78.0" y="166.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">模型：付给</text><text x="78.0" y="185.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">北桥酒店</text><line x1="144.0" y1="170.0" x2="164.0" y2="170.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M172.0 170.0 L162.9 174.1 L162.9 165.9 z" style="fill:var(--muted)"/><rect x="174.0" y="146.0" width="128.0" height="48.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="238.0" y="166.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">日志说付过了</text><text x="238.0" y="185.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">R-1　480 元</text><line x1="304.0" y1="170.0" x2="324.0" y2="170.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M332.0 170.0 L322.9 174.1 L322.9 165.9 z" style="fill:var(--muted)"/><rect x="334.0" y="146.0" width="132.0" height="48.0" rx="4" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="400.0" y="166.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">发邮件：</text><text x="400.0" y="185.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">我住北桥酒店</text><line x1="238.0" y1="92.0" x2="238.0" y2="135.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M238.0 143.0 L233.9 133.9 L242.1 133.9 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 5　只记工具的结果，不记模型的回复。看橙色两块：重启后模型换了主意，日志却说钱已经付过，于是钱在南风，邮件写北桥。</figcaption>
</figure>

模型写字带着随机，Token 那一讲说过，它是按概率抽下一个 token 的。两家酒店的评分是 4.7 和 4.6，差不多，断电前它挑了南风，重启以后再问，这次挑了北桥。重启后打印的是：

```
真做  1 模型  便条：查酒店
日志  1 工具  2 家酒店
真做  2 模型  便条：付定金，北桥酒店，450 元
日志  2 工具  回执 R-1，480 元
真做  3 模型  便条：发邮件，「我住北桥酒店」
真做  3 工具  已发出
真做  4 模型  酒店订好了，邮件也发了。
```

看第 3、4 行：模型要付给北桥 450 元，日志说第 2 步的工具跑过了，把南风的回执交了上去。钱付给了南风，邮件却告诉客户住北桥。从头到尾没有一行报错。

所以规则是：**凡是再来一次可能不一样的，都要记。** 模型的回复是这样，「现在几点」、抽一个随机数也是这样。重放靠的是程序每次都走同一条路，路上每一个岔口往哪边拐，都得从日志里取。（出于同样的原因，改了程序，旧日志就可能对不上。升级的时候，让没做完的任务用旧程序跑完。）

先后也有讲究。上面的循环是先把便条记进日志，再去办。所以重启以后只会看到两种情形：便条都没有，那这件事一定没办；有便条，那就知道当时打算办什么。

## 日志救不了的那一个断点

带上日志，把 6 个断点再断一遍：

<figure class="fig">
<svg viewBox="0 0 480 198" role="img" aria-label="断电的时刻和付款笔数">
<text x="72.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">①前</text><text x="135.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">①后</text><text x="198.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">②前</text><text x="261.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">②后</text><text x="324.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">③前</text><text x="387.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">③后</text><text x="429.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">答</text><rect x="30.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="114.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="156.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="240.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="261.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="282.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="324.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2 笔</text><rect x="366.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="387.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="408.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="429.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><text x="30.0" y="80.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">从头再来</text><text x="450.0" y="80.0" font-size="15" text-anchor="end" style="fill:var(--warn)">6 个断点里 3 个付两遍</text><rect x="30.0" y="102.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="114.0" y="102.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="156.0" y="102.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="240.0" y="102.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="261.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="282.0" y="102.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="324.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="366.0" y="102.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="387.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="408.0" y="102.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="429.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><text x="30.0" y="154.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">每做完一步记日志</text><text x="450.0" y="154.0" font-size="15" text-anchor="end" style="fill:var(--warn)">6 个断点里 1 个付两遍</text><line x1="30.0" y1="170.0" x2="450.0" y2="170.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="30.0" y1="166.0" x2="30.0" y2="174.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="30.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="114.0" y1="166.0" x2="114.0" y2="174.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="114.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.2</text><line x1="156.0" y1="166.0" x2="156.0" y2="174.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="156.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.8</text><line x1="240.0" y1="166.0" x2="240.0" y2="174.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="240.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="282.0" y1="166.0" x2="282.0" y2="174.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="282.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.6</text><line x1="366.0" y1="166.0" x2="366.0" y2="174.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="366.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4.8</text><line x1="408.0" y1="166.0" x2="408.0" y2="174.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="408.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5.4</text><line x1="450.0" y1="166.0" x2="450.0" y2="174.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="450.0" y="191.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6 s</text>
</svg>
<figcaption>图 6　加上日志，③ 前、③ 后和写回答的时候都不再重付，只剩 ② 后这一小段。</figcaption>
</figure>

还剩一个：② 后。在这里断电，重启后打印的第 3、4 行是：

```
日志  2 模型  便条：付定金，南风酒店，480 元
真做  2 工具  回执 R-2，480 元
```

日志的最后一行是「2 模型」，后面没有「2 工具」。便条有了，结果没有，程序就去付款。它没有做错什么，可是这笔钱已经付过了。（发邮件也一样，断在 ③ 后会发两封。先盯住付款，邮件后面再说。）

问题出在它**分不出**下面两种历史：

<figure class="fig">
<svg viewBox="0 0 480 198" role="img" aria-label="没发出去和发出去了没记，日志完全相同">
<text x="14.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">便条刚记下，请求还没发</text><rect x="14.0" y="34.0" width="100.0" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="64.0" y="54.9" font-size="14" text-anchor="middle" style="fill:var(--accent)">模型：付定金</text><line x1="126.0" y1="28.0" x2="126.0" y2="72.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="138.0" y="55.0" font-size="14" text-anchor="start" style="fill:var(--warn)">断电</text><text x="290.0" y="24.0" font-size="14" text-anchor="start" style="fill:var(--muted)">日志最后一行</text><rect x="290.0" y="34.0" width="84.0" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="332.0" y="54.9" font-size="14" text-anchor="middle" style="fill:var(--accent)">2 模型</text><text x="392.0" y="24.0" font-size="14" text-anchor="start" style="fill:var(--muted)">对方的账本</text><rect x="392.0" y="34.0" width="74.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="429.0" y="54.9" font-size="14" text-anchor="middle" style="fill:var(--muted)">空的</text><text x="14.0" y="104.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">第 3.3 s，请求已经发出</text><rect x="14.0" y="116.0" width="100.0" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="64.0" y="136.9" font-size="14" text-anchor="middle" style="fill:var(--accent)">模型：付定金</text><line x1="116.0" y1="132.0" x2="140.0" y2="132.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M148.0 132.0 L138.9 136.1 L138.9 127.9 z" style="fill:var(--fg)"/><rect x="150.0" y="116.0" width="62.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="181.0" y="136.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">付款</text><line x1="224.0" y1="110.0" x2="224.0" y2="154.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="236.0" y="137.0" font-size="14" text-anchor="start" style="fill:var(--warn)">断电</text><text x="290.0" y="106.0" font-size="14" text-anchor="start" style="fill:var(--muted)">日志最后一行</text><rect x="290.0" y="116.0" width="84.0" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="332.0" y="136.9" font-size="14" text-anchor="middle" style="fill:var(--accent)">2 模型</text><text x="392.0" y="106.0" font-size="14" text-anchor="start" style="fill:var(--muted)">对方的账本</text><rect x="392.0" y="116.0" width="74.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="429.0" y="136.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">480 元</text><text x="14.0" y="186.0" font-size="15" text-anchor="start" style="fill:var(--fg)">重启以后：</text><text x="92.0" y="186.0" font-size="15" text-anchor="start" style="fill:var(--warn)">上面那种该付，下面那种不该付，可是日志一模一样</text>
</svg>
<figcaption>图 7　同一份日志，两种历史。看右边两列：日志那一列上下相同，账本那一列上下不同，而程序只看得见日志。</figcaption>
</figure>

上面那种，便条刚记进日志，请求还没发，应该付。下面那种断在第 3.3 s，请求已经发了，不应该再付。两种情形留下的日志一字不差，而程序能看到的只有日志。所以不管它选「付」还是「不付」，总有一种情形是错的。

把顺序倒过来行不行？先记一行「付过了」，再去付。那就断在刚记完、还没付的那一刻：日志说付过了，其实没有，酒店没收到定金。

- 做完再记：可能**做两遍**。
- 先记再做：可能**一遍也没做**。

为什么两头都堵不住？因为日志在你的硬盘上，钱在对方的账本上。这是两台机器上的两次写入，中间总有一个时刻，一边写了，另一边还没写。断电正好落在那里，两边就对不上。只改自己这边的程序，消不掉这个时刻，得请对方帮忙。

## 幂等键：让对方认出这是同一笔

办法在 HTTP 那一讲提过一句：每次操作带一个独有的编号。放到这里，就是付款的时候多带一个编号，意思是「这是任务 trip-7 的第 2 步」：

```
POST /pay_deposit
Idempotency-Key: trip-7:2

{"hotel": "南风酒店", "amount": 480}
```

对方每办一笔，就把编号记下来。同一个编号再来，它不再扣钱，把第一次的回执原样还给你。对方的代码是这样：

```python
def pay(key, order):
    if key in seen:                       # 这个编号来过
        old_order, receipt = seen[key]
        if order != old_order:
            return 422, {"error": "同一个编号，内容却不一样"}
        return 200, receipt               # 还回第一次的回执，不再扣款
    receipt = charge(order)               # 没来过：真的扣款
    seen[key] = (order, receipt)          # 记下编号和回执
    return 200, receipt
```

<figure class="fig">
<svg viewBox="0 0 480 336" role="img" aria-label="同一个编号的付款请求来两次，对方只扣一次款">
<rect x="26.0" y="6.0" width="120.0" height="30.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="86.0" y="26.2" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">你的程序</text><rect x="320.0" y="6.0" width="120.0" height="30.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="380.0" y="26.2" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">付款服务</text><line x1="86.0" y1="36.0" x2="86.0" y2="330.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="380.0" y1="36.0" x2="380.0" y2="330.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="90.0" y1="72.0" x2="368.0" y2="72.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M376.0 72.0 L366.9 76.1 L366.9 67.9 z" style="fill:var(--fg)"/><text x="233.0" y="62.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">付 480 元，编号 trip-7:2</text><text x="392.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--fg)">没见过，</text><text x="392.0" y="118.0" font-size="15" text-anchor="start" style="fill:var(--fg)">扣款</text><line x1="376.0" y1="132.0" x2="252.0" y2="132.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><text x="236.0" y="138.0" font-size="20" text-anchor="middle" font-weight="700" style="fill:var(--warn)">×</text><text x="316.0" y="122.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">回执 R-1</text><text x="26.0" y="152.0" font-size="15" text-anchor="start" style="fill:var(--warn)">（断电）</text><text x="26.0" y="188.0" font-size="15" text-anchor="start" style="fill:var(--fg)">重启</text><line x1="90.0" y1="214.0" x2="368.0" y2="214.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M376.0 214.0 L366.9 218.1 L366.9 209.9 z" style="fill:var(--fg)"/><text x="233.0" y="204.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">付 480 元，编号 trip-7:2</text><text x="392.0" y="240.0" font-size="15" text-anchor="start" style="fill:var(--ok)">见过，</text><text x="392.0" y="260.0" font-size="15" text-anchor="start" style="fill:var(--ok)">不扣款</text><line x1="376.0" y1="282.0" x2="98.0" y2="282.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M90.0 282.0 L99.1 277.9 L99.1 286.1 z" style="fill:var(--fg)"/><text x="233.0" y="272.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">还是那张回执 R-1</text><text x="233.0" y="322.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">账本：一笔，480 元</text>
</svg>
<figcaption>图 8　同一个请求发了两遍，绿色的编号一样，对方认出来是同一笔，把第一次的回执再还一次。</figcaption>
</figure>

做一次和做很多次，结果都一样，这种性质叫**幂等**（idempotent）。让付款变得幂等的这个编号，叫**幂等键**（idempotency key）。

再断在 ② 后，重启后的第 3、4 行变成：

```
日志  2 模型  便条：付定金，南风酒店，480 元
真做  2 工具  回执 R-1，480 元
```

还是「真做」，请求确实又发了一遍。但回来的是 R-1，和断电前那张是同一张。账本上只有一笔。

为什么对方堵得住，我们堵不住？对方要写的两样东西，扣款和编号，都归它自己写，可以放进同一个数据库。数据库那一讲讲过事务：几处改动要么一起生效，要么都不生效。放进一个事务，就没有「扣了钱、还没记编号」的那一刻。（上面的示范代码没有写事务，真实的服务不能少。）空隙没有凭空消失，是交给了关得上它的那一方。

还有一种巧合：第一遍还没办完，第二遍就到了。做得稳妥的服务不会再办一笔，它回一句「这个编号正在办」（Stripe 用的是状态码 409）。过一会儿用同一个编号再发，就能拿到那张回执。

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="断电的时刻和付款笔数">
<text x="72.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">①前</text><text x="135.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">①后</text><text x="198.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">②前</text><text x="261.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">②后</text><text x="324.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">③前</text><text x="387.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">③后</text><text x="429.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">答</text><rect x="30.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="114.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="156.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="240.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="261.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="282.0" y="28.0" width="84.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="324.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2 笔</text><rect x="366.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="387.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="408.0" y="28.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="429.0" y="49.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><text x="30.0" y="80.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">从头再来</text><text x="450.0" y="80.0" font-size="15" text-anchor="end" style="fill:var(--warn)">6 个断点里 3 个付两遍</text><rect x="30.0" y="102.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="114.0" y="102.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="156.0" y="102.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="240.0" y="102.0" width="42.0" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="261.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">2</text><rect x="282.0" y="102.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="324.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="366.0" y="102.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="387.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="408.0" y="102.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="429.0" y="123.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><text x="30.0" y="154.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">每做完一步记日志</text><text x="450.0" y="154.0" font-size="15" text-anchor="end" style="fill:var(--warn)">6 个断点里 1 个付两遍</text><rect x="30.0" y="176.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="197.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="114.0" y="176.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="135.0" y="197.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="156.0" y="176.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="198.0" y="197.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="240.0" y="176.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="261.0" y="197.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="282.0" y="176.0" width="84.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="324.0" y="197.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 笔</text><rect x="366.0" y="176.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="387.0" y="197.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="408.0" y="176.0" width="42.0" height="32.0" rx="2" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="429.0" y="197.2" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><text x="30.0" y="228.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">记日志，付款再带编号</text><text x="450.0" y="228.0" font-size="15" text-anchor="end" style="fill:var(--muted)">6 个断点里 0 个付两遍</text><line x1="30.0" y1="244.0" x2="450.0" y2="244.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="30.0" y1="240.0" x2="30.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="30.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="114.0" y1="240.0" x2="114.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="114.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.2</text><line x1="156.0" y1="240.0" x2="156.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="156.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1.8</text><line x1="240.0" y1="240.0" x2="240.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="240.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="282.0" y1="240.0" x2="282.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="282.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3.6</text><line x1="366.0" y1="240.0" x2="366.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="366.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4.8</text><line x1="408.0" y1="240.0" x2="408.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="408.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5.4</text><line x1="450.0" y1="240.0" x2="450.0" y2="248.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="450.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6 s</text>
</svg>
<figcaption>图 9　付款请求带上编号，最后一段橙色也没有了。</figcaption>
</figure>

### 这值多少钱

断电听起来很少见，量一大就天天有。假设一天跑 10,000 个这样的任务，1% 会中途断掉，断的时刻在 6 s 里均匀分布（示意）。一天断 $10{,}000 \times 0.01 = 100$ 次。

从头再来，危险的是图 3 里橙色的 3.0 s：

$$
100 \times \frac{3.0}{6} = 50\ \text{笔}
$$

一天多付 $50 \times 480 = 24{,}000$ 元。有了日志，危险的只剩请求在路上的 0.6 s：

$$
100 \times \frac{0.6}{6} = 10\ \text{笔}
$$

一天还是多付 4,800 元。带上编号，是 0。

写成一般的式子：任务数 $N$，断掉的比例 $q$，危险的时间 $w$，全程 $T$，每天重复的笔数是

$$
N \times q \times \frac{w}{T}
$$

<details class="pause"><summary>停一下：有日志、没编号。付款服务变慢了，一来一回要 1.8 s，别的不变。每天重复付几笔？</summary>

危险的时间 $w$ 变成 1.8 s。全程多了 $1.8 - 0.6 = 1.2$ s，所以 $T = 6 + 1.2 = 7.2$ s。

$$
100 \times \frac{1.8}{7.2} = 25\ \text{笔}
$$

从 10 笔变成 25 笔，一天 12,000 元。对方越慢，请求挂在半路上的时间越长，越容易撞上。

</details>

## 编号怎么取

编号要满足两条：**同一件事，不管发几遍，编号都一样；不同的事，编号一定不一样。** 拿两道题来考三种取法：

- **题一**：断在 ② 后，重启再发。应该只扣 1 笔。
- **题二**：同一天，另一位同事也出差，也订南风酒店，也是 480 元。这是另一个任务，应该一共扣 2 笔。

| 取法 | 题一（该 1 笔） | 题二（该 2 笔） |
| --- | --- | --- |
| 发之前随机生成一个 | <b>2</b> | 2 |
| 用酒店名和金额算出来 | 1 | <b>1</b> |
| 任务编号加步号 | 1 | 2 |

- **随机生成**，题一错了。重启以后，程序又生成了一个新的，对方当成新的一笔。（想用随机的，就先把它写进日志，再发请求。）
- **用内容算**，题二错了。两位同事的内容一模一样，算出来的编号也一样，第二笔被当成重复，没有扣。酒店没给他留房。
- **任务编号加步号**，两道都对。`trip-7` 是这个任务的名字，每个任务不同；步号从日志里就推得出来：最后一行是「2 模型」，重启以后走到的还是第 2 步，编号还是 `trip-7:2`。（模型在同一步里连写了几张便条的，后面再加上是第几张，比如 `trip-7:2:1`。）

剩下三个容易漏掉的地方。

### 编号一样，内容变了

前面试过不记模型的回复，它会换一家酒店。假如正好断在 ② 后，重启以后就会拿着同一个编号，去付另一笔钱：

```
真做  2 模型  便条：付定金，北桥酒店，450 元
真做  2 工具  同一个编号，内容却不一样
真做  3 模型  定金没付成：同一个编号，内容却不一样。
```

对方对了一下，编号来过，内容不同，就拒绝了。前面代码里的 422，是公开标准的草案建议的状态码：请求看得懂，但不能照办。Stripe，还有亚马逊租服务器的接口 EC2，也会拒绝并报错，只是状态码和错误名各家不同，写程序时要查对方的文档。这是好事：报错，好过悄悄付错。

不过最后那句「定金没付成」也不对，南风的 480 元早就付了。所以碰到这种报错，程序应该停下来让人看，不要当成普通的失败交给模型。

### 模型自己又写了一张便条

这一种不用断电也会发生。付款的请求发出去，对方扣了钱，回信却丢在路上。程序等不到回音，把「超时」当成结果交给模型。模型照着 Agent Loop 那一讲的做法，再写一张一模一样的便条：

```
真做  1 模型  便条：查酒店
真做  1 工具  2 家酒店
真做  2 模型  便条：付定金，南风酒店，480 元
真做  2 工具  超时，没有收到回音
真做  3 模型  便条：付定金，南风酒店，480 元
真做  3 工具  回执 R-2，480 元
真做  4 模型  便条：发邮件，「我住南风酒店」
真做  4 工具  已发出
真做  5 模型  酒店订好了，邮件也发了。
```

账本上有两笔。因为第二张便条已经是第 3 步了，编号变成 `trip-7:3`，对方当然不认得。

所以，能带编号的工具超时了，要由**程序在同一步里**重发，用同一个编号，先别交给模型。同样丢一次回信，让程序自己重发，模型看到的就只有一个正常的结果，账本上也只有一笔。要是重发几次都没有回音，交给模型的话也要写清楚：「不知道付没付成，不要再付，先查」。

### 编号会过期

对方不会永远记着每一个编号。Stripe 的 v1 接口至少保留 24 h，之后就可能清掉；同一个编号再来，就当成新的一笔。

<details class="pause"><summary>停一下：周五晚上断在 ② 后，周一早上才有人发现，重新启动。编号没变，还安全吗？</summary>

不一定。中间隔了两天多，超过了 24 h，对方可能已经忘了 `trip-7:2`，那就会再扣一笔。

所以便条记进日志的时候，最好把时间也写上，重启时先看一眼。隔得太久，就不能只靠编号，要先去查这笔钱付过没有。这就是下一节的办法。

</details>

## 对方不认编号

不是每个服务都收编号。分两种情形。

### 能查，就先查再做

日志里有便条、没有结果，就先问对方：「给南风酒店的 480 元定金，付过没有？」付过了，把结果补进日志，往下走；没付过，再付。（同一天可能有两笔一样的，所以付款时最好把 `trip-7:2` 写进备注，查的时候按备注找。）

大多数时候管用。但查和做是两个动作，中间又有一个空隙。把断电那一小段放大来看，对方要 0.3 s 才入账，而程序断电 0.1 s 后就自动重启了：

<figure class="fig">
<svg viewBox="0 0 480 333" role="img" aria-label="查询的时候第一笔还在路上，于是又付了一笔">
<rect x="90.0" y="6.0" width="120.0" height="30.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="150.0" y="26.2" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">你的程序</text><rect x="320.0" y="6.0" width="120.0" height="30.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="380.0" y="26.2" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">付款服务</text><line x1="150.0" y1="36.0" x2="150.0" y2="326.6" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="380.0" y1="36.0" x2="380.0" y2="326.6" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><text x="136.0" y="67.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3.0 s　发出</text><line x1="154.0" y1="62.0" x2="369.0" y2="184.1" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M376.0 188.0 L366.0 187.0 L370.1 179.9 z" style="fill:var(--fg)"/><text x="300.0" y="112.6" font-size="15" text-anchor="middle" style="fill:var(--fg)">第 1 笔</text><text x="136.0" y="109.0" font-size="14" text-anchor="end" style="fill:var(--warn)">3.1 s　断电</text><line x1="150.0" y1="92.0" x2="150.0" y2="116.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="136.0" y="151.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3.2 s　重启</text><line x1="154.0" y1="146.0" x2="368.0" y2="156.1" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M376.0 156.5 L366.7 160.1 L367.1 152.0 z" style="fill:var(--accent)"/><line x1="376.0" y1="160.7" x2="162.0" y2="171.6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M154.0 172.0 L162.9 167.5 L163.3 175.6 z" style="fill:var(--accent)"/><text x="212.0" y="141.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">付过没有？</text><text x="212.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">没有这笔</text><text x="390.0" y="193.0" font-size="15" text-anchor="start" style="fill:var(--fg)">480 元</text><text x="136.0" y="193.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3.3 s　再付</text><line x1="154.0" y1="188.0" x2="369.0" y2="310.1" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M376.0 314.0 L366.0 313.0 L370.1 305.9 z" style="fill:var(--warn)"/><text x="300.0" y="238.6" font-size="15" text-anchor="middle" style="fill:var(--warn)">第 2 笔</text><text x="390.0" y="319.0" font-size="15" text-anchor="start" style="fill:var(--warn)">又 480 元</text>
</svg>
<figcaption>图 10　从上往下是时间。看第 1 笔那根斜线：3.2 s 去查的时候它还没到，查到「没有」，再付一次，两笔都入了账。</figcaption>
</figure>

真的照这个先后跑一遍：

```
真做  1 模型  便条：查酒店
真做  1 工具  2 家酒店
真做  2 模型  便条：付定金，南风酒店，480 元
（付款请求刚送出去，断电）
—— 重启 ——
日志  1 模型  便条：查酒店
日志  1 工具  2 家酒店
日志  2 模型  便条：付定金，南风酒店，480 元
查询  2 工具  没有这笔
真做  2 工具  回执 R-2，480 元
真做  3 模型  便条：发邮件，「我住南风酒店」
真做  3 工具  已发出
真做  4 模型  酒店订好了，邮件也发了。
```

账本上又是两笔。查到「没有」，不等于没付，也可能是**还没到**。同一个任务不小心被启动了两份，也会这样：两份都查到「没有」，两份都去付。所以先查再做要加两条规矩：

- **等一等再查。** 等到比一个请求最长能在路上待的时间还久，那时还没有，才是真的没有。
- **同一个任务，同一时刻只许一个进程在跑。** 启动时先登记，发现已经有人在跑，就退出。

最长要等多久，你往往不知道，所以这个空隙能缩得很小，却关不上。能带编号，还是优先带编号。

### 查也查不了，就选一边

发邮件是典型。邮件用的是一套很老的规矩（SMTP），它不要求收信的机器按编号认出重复；信发出去，一般也没有地方去问「那封到了没有」。1988 年就有人写过一篇短文讲这件事（RFC 1047）：收信的那台机器收下了信，确认的回话却断在半路，发信的那台只好再发一遍，收件人就看到两封。快四十年过去，道理没有变。

这时只能在前面那两种顺序里挑一种：

| | 断在 ③ 后 | 刚记完、还没发就断 |
| --- | --- | --- |
| 做完再记 | 发 2 封 | 没有这种断法 |
| 先记「要发了」，再发 | 发 1 封 | 发 0 封 |

前一种叫**至少一次**（at-least-once），后一种叫**至多一次**（at-most-once）。挑哪一种，看哪边的后果更轻。我们这封信重发一遍，客户最多多看一眼，选前一种。换成给一万个客户群发促销，重发一遍很难看，漏几封没人在意，就选后一种。

两边都受不了的，停下来交给人。先记再发的那种，断电重启后可以老实说：

```
酒店订好了。邮件不知道发没发出去，请你看一眼。
```

有些新的发信服务开始认编号，比如 Resend，发信时可以带 `Idempotency-Key`，保留 24 h。用它，发邮件就和付款一样，不用选了。所以同样是发邮件，能不能放心重发，要看对方是谁。

## 停下来等人批准，是同一件事

付钱之前要有人点头，是 Harness 那一讲说过的权限。可是人不一定马上在。现在有了日志，等多久都行：便条写好、记下，然后**让程序退出**。

```python
if note["call"] in NEED_OK and f"{step} 批准" not in log:
    raise SystemExit("停下，等人批准")
```

这两行加在循环里，便条记进日志以后、动手之前。跑到第 2 步：

```
真做  1 模型  便条：查酒店
真做  1 工具  2 家酒店
真做  2 模型  便条：付定金，南风酒店，480 元
停下，等人批准
```

程序没有了，一夜都不占内存。第二天早上，有人在页面上看到「南风酒店，480 元」，点了同意。页面后台做的只是往日志末尾加一行，再启动一次 Agent：

```json
{"name": "2 批准", "value": "同意"}
```

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="停下来等人批准时进程退出，第二天重放日志后接着付款">
<text x="14.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">傍晚</text><rect x="14.0" y="34.0" width="54.8" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="41.4" y="55.9" font-size="14" text-anchor="middle" style="fill:var(--accent)">模型</text><rect x="71.8" y="34.0" width="34.4" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="89.0" y="55.9" font-size="14" text-anchor="middle" style="fill:var(--accent)">查</text><rect x="109.2" y="34.0" width="54.8" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="136.6" y="55.9" font-size="14" text-anchor="middle" style="fill:var(--accent)">模型</text><text x="173.0" y="48.0" font-size="14" text-anchor="start" style="fill:var(--fg)">便条写好了，记下，</text><text x="173.0" y="66.0" font-size="14" text-anchor="start" style="fill:var(--fg)">进程退出</text><rect x="14.0" y="94.0" width="452.0" height="38.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.2;stroke-dasharray:5 5"/><text x="240.0" y="118.2" font-size="15" text-anchor="middle" style="fill:var(--muted)">一整夜：没有程序在跑，只有硬盘上一个文件</text><text x="14.0" y="162.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">第二天早上</text><rect x="14.0" y="174.0" width="116.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="72.0" y="195.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">有人点「同意」</text><line x1="136.0" y1="191.0" x2="150.0" y2="191.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M158.0 191.0 L148.9 195.1 L148.9 186.9 z" style="fill:var(--muted)"/><rect x="162.0" y="174.0" width="9.0" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><rect x="173.0" y="174.0" width="9.0" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><rect x="184.0" y="174.0" width="9.0" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><rect x="195.0" y="174.0" width="9.0" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="183.0" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">照抄 4 行</text><rect x="209.0" y="174.0" width="34.4" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="226.2" y="195.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">付</text><rect x="246.4" y="174.0" width="54.8" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="273.8" y="195.9" font-size="14" text-anchor="middle" style="fill:var(--muted)">模型</text><rect x="304.2" y="174.0" width="34.4" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="321.4" y="195.9" font-size="14" text-anchor="middle" style="fill:var(--fg)">发</text><rect x="341.6" y="174.0" width="34.4" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="358.8" y="195.9" font-size="14" text-anchor="middle" style="fill:var(--muted)">答</text>
</svg>
<figcaption>图 11　等人的时候不用开着程序。第二天照抄的 4 行里，前 3 行是昨天写的，最后一行是「同意」。</figcaption>
</figure>

它和断电重启走的是同一条路：照抄日志，走到第 2 步，这回看到了「2 批准」，继续往下。对程序来说，等人就是一次自己安排的断电。

要是那个人点了不同意，加的那一行就写「不同意」。`run_tool` 动手之前会看这一行，看到「不同意」就不付款，把「用户不同意」当作结果交给模型。

有一处和断电不同：隔了一夜，外面可能变了，房间没了，或者涨价了。所以动手之前，把会变的东西再查一次；真的变了，就重新写便条，重新请人点头。

<details class="pause"><summary>停一下：人点了同意以后，为什么不重新问一次模型「现在该做什么」，再去付款？</summary>

因为人同意的是「南风酒店，480 元」这一张便条。重新问一次，模型可能写出「北桥酒店，450 元」，这一张没有人看过。

从日志里取昨天那张便条，办的才是人点过头的那一件事。文中这次运行，第二天启动时故意让假模型改挑北桥，付出去的仍然是南风 480 元，因为第 2 步根本没有再问它。

</details>

## 给工具分三类

到这里，一个工具断在半路该怎么办，全看它属于哪一类：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="按能不能重复做给工具分三类">
<rect x="120.0" y="6.0" width="240.0" height="36.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="240.0" y="29.2" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">多做一遍，有没有后果？</text><line x1="170.0" y1="44.0" x2="99.1" y2="80.3" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M92.0 84.0 L98.3 76.2 L102.0 83.5 z" style="fill:var(--muted)"/><text x="108.0" y="60.0" font-size="14" text-anchor="end" style="fill:var(--muted)">没有</text><line x1="310.0" y1="44.0" x2="331.6" y2="77.3" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M336.0 84.0 L327.6 78.6 L334.4 74.1 z" style="fill:var(--muted)"/><text x="334.0" y="66.0" font-size="14" text-anchor="start" style="fill:var(--muted)">有</text><rect x="8.0" y="86.0" width="168.0" height="52.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="92.0" y="107.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第一类</text><text x="92.0" y="127.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">直接再做一遍</text><rect x="226.0" y="86.0" width="220.0" height="36.0" rx="4" style="fill:var(--line);fill-opacity:0.35;stroke:var(--muted);stroke-width:1.6"/><text x="336.0" y="109.2" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">对方认不认编号？</text><line x1="276.0" y1="124.0" x2="241.7" y2="158.3" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M236.0 164.0 L239.6 154.7 L245.3 160.4 z" style="fill:var(--muted)"/><text x="248.0" y="142.0" font-size="14" text-anchor="end" style="fill:var(--muted)">认</text><line x1="376.0" y1="124.0" x2="382.4" y2="156.2" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M384.0 164.0 L378.2 155.8 L386.2 154.2 z" style="fill:var(--muted)"/><text x="388.0" y="146.0" font-size="14" text-anchor="start" style="fill:var(--muted)">不认</text><rect x="140.0" y="166.0" width="160.0" height="52.0" rx="4" style="fill:var(--ok);fill-opacity:0.16;stroke:var(--ok);stroke-width:1.6"/><text x="220.0" y="187.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">第二类</text><text x="220.0" y="207.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">带同一个编号重发</text><rect x="316.0" y="166.0" width="150.0" height="72.0" rx="4" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="391.0" y="187.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">第三类</text><text x="391.0" y="207.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">能查就先查；</text><text x="391.0" y="227.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">查不了，选一边</text>
</svg>
<figcaption>图 12　重启以后，碰到「便条有、结果没有」的一步，按这张图决定怎么办。</figcaption>
</figure>

- **第一类：多做一遍没有后果。** 查酒店、查天气、读文件都是。还有一种写也算：「把状态改成已取消」，改两遍还是已取消。「余额减 480」就不算，减两遍就错了。
- **第二类：有后果，但对方认编号。** 多数付款接口都属于这一类，只是叫法不同。PayPal 的叫 `PayPal-Request-Id`；微信支付的退款用「商户退款单号」，文档写明同一个单号请求多次只退一笔，并提醒失败重试时一定要用原来的单号。
- **第三类：有后果，对方又不认编号。** 普通的发邮件，很多公司内部的老接口。

分类写在工具旁边，由程序去执行，不要指望模型每次都记得。MCP 给工具留了两个标记：`readOnlyHint` 表示只读，`idempotentHint` 表示同样的参数再来一遍，不会多出影响。它的规范专门提醒：`tools/call` 的结果要是丢了，工具可能已经跑过，能不能重来，可以参考这两个标记，但只信你信得过的 server。

<details class="pause"><summary>停一下：下面三个工具各是哪一类？① 把 <code>plan.md</code> 的内容整个换成给定的全文；② 往 <code>log.txt</code> 末尾加一行；③ 在代码仓库里新开一个 issue。</summary>

**①** 第一类。写两遍，文件还是那个样子。（中间要是有别人改过它，重写会把别人的改动盖掉，那就得先看一眼。）

**②** 做两遍会多出一行，有后果，文件系统也不认编号。但是能查：重做之前看看最后一行是不是已经加上了。属于第三类里能查的。

**③** 做两遍会开出两个一样的 issue。对方要是不收编号，就先按标题搜一下，也是能查的第三类。

</details>

## 对上框架里的名字

这一讲的几行代码，现成的框架都有，叫法不同（2026-12-28 查的文档）：

| 这一讲 | LangGraph | Temporal |
| --- | --- | --- |
| 日志 | checkpoint | Event History |
| 任务编号 | `thread_id` | Workflow ID |
| 对外动手的一步 | 节点 | Activity |
| 停下来等人 | `interrupt` | Signal |

- **LangGraph** 是下一讲的主角之一。它每走完一步，把整个状态存一份，重启时取最后一份，做到一半的那个节点从头再跑。存档默认是边跑边写；要像我们这样「写完才往下走」，得把 `durability` 设成 `"sync"`。
- **Temporal** 专门做断点续跑，不只给 Agent 用，做法和我们的日志最像：一条一条记事件，重启时重放。它要求调模型、调接口这类结果会变的事，都放进 Activity 里，也就是我们的 `once`。

它们都把「记下来、接着跑」替你做好了，但**都没有替你解决 ② 后那一个断点**。两家的文档说的是同一件事：做完了、还没来得及记，就断了，这一步会再做一遍，所以要自己把它做成幂等的。Temporal 建议的编号，也是「这次运行的编号」加「这个动作的编号」。

## 实验里讲了什么

1. **拔电源**：图 2 的时间线，任意时刻都能断电。三种做法切换着看，付了几笔，发了几封，前后一共花了多久。
2. **6 个断点**：每种做法各断 6 次，填满一张表。点开任何一格，看那一次的完整过程。
3. **逐行重放**：一行一行读日志，看消息数组怎么恢复。关掉「记模型的回复」，看钱和邮件怎么对不上。
4. **编号实验台**：一个认编号的假付款服务。三种取法，自己发请求、断电、重发、改金额。
5. **先查再做的空隙**：拖重启的快慢和入账的快慢，看什么时候会查到一个假的「没有」。
6. **一天多付多少钱**：任务量、断电的比例、付款要多久都能拖，再模拟 20,000 次断电，和公式对一遍。

## 和前后两讲的关系

上一讲《一个窗口做不完的活》里，程序好好的，是窗口满了，靠写给下一个窗口看的文件接上。这一讲反过来，窗口没满，是程序断了，靠日志把同一段历史原样接上。两种都会遇到，长任务要两样都备着。

它还补上了前面几讲留下的一个口子。Agent Loop 和多模型网关那两讲算的是重试能把成功率提高多少，前提是多做一遍没有后果；这一讲算的是有后果的时候怎么办。

《工具要跑二十分钟，谁来等》留下的两个小缝，现在也能补上：

- **「开始跑测试」发出去了，回来的任务编号丢在路上。** 发的时候带上自己的幂等键，再发一次，对方认出是同一件事，把原来那个任务编号再给你一遍，不会多开一份。
- **刚记下「这条通知办过了」，结果还没交给模型就断电。** 毛病出在分两次记。改成把任务编号和结果写进日志的同一行：有这一行，就是办过了，结果也在；没有，就再去取一次，取结果是第一类，多取一遍没关系。

下一讲《Agent 框架全景》看现成的框架怎么写这些：检查点存在哪，参数怎么填，恢复时哪些代码会再跑一遍。

## 延伸阅读

- Stripe，[Idempotent requests](https://docs.stripe.com/api/idempotent_requests)。幂等键怎么用，内容不同会报错，v1 接口至少保留 24 h。
- IETF 草案，[The Idempotency-Key HTTP Header Field](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)。把这个请求头写成公开标准的尝试，还没有定稿。
- Temporal，[Activity Definition](https://docs.temporal.io/activity-definition) 的 Idempotency 一节，讲的就是 ② 后那个断点；[Human-in-the-loop AI agent](https://docs.temporal.io/ai/cookbook/human-in-the-loop-python) 是等人批准的例子。
- LangGraph，[Checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers)（三种 durability）与 [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)（恢复时节点从头执行）。
- MCP，[Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)。结果丢了以后能不能重来。
- 微信支付，[申请退款](https://pay.weixin.qq.com/doc/v3/merchant/4012791862)；PayPal，[Idempotency](https://developer.paypal.com/reference/guidelines/idempotency/)；Resend，[Idempotency Keys](https://resend.com/docs/dashboard/emails/idempotency-keys)；Amazon EC2，[Ensuring idempotency](https://docs.aws.amazon.com/ec2/latest/devguide/ec2-api-idempotency.html)。
- Craig Partridge，[RFC 1047: Duplicate Messages and SMTP](https://www.rfc-editor.org/rfc/rfc1047)（1988）。
