---
title: "工具要跑二十分钟，谁来等：任务编号、轮询与回调"
description: "前面的工具几百 ms 就有结果，这一讲的要跑 125 s，而中间的网关 60 s 没动静就断开。用「把测试跑一遍」从头走到尾：直接等断在哪里，重发为什么会跑成三份，怎样先拿一个编号、再凭编号取结果；隔多久问一次最划算，让模型去问要多读多少 token，通知丢了或者来了两遍怎么办，等的时候怎么干别的，取消为什么不一定停得下来。六个实验。"
pubDate: 2026-12-28
tags: ["Agent", "异步任务", "轮询", "webhook"]
lab: /labs/async-tasks/
series: ai-mastery
order: 126
---

<!-- 本文由 labs-src/async-tasks/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

前面几讲的工具都很快，查一次天气几百 ms，程序站在那里等就行。可真实的 Agent 还要跑测试、等编译、生成视频、等人点头，一等就是几分钟甚至几小时，连接撑不了那么久。

办法是把一次请求拆成两次：

1. **「帮我做这件事。」** 对方马上回一个**任务编号**，然后在后台慢慢做。
2. **「编号 t_1 做完了吗？」** 过一会儿拿编号去问；或者留一个地址，让对方做完了来通知。

剩下的问题是：隔多久问一次，谁去问，通知丢了怎么办，等的时候能不能干别的。

这一讲用一个任务走到底：**让 Agent 把项目的测试跑一遍，要 125 s。** 文中的代码都真的执行过，只是时钟换成了虚拟的，不用真等；次数和时刻都来自执行结果。

## 直接等，会在第 60 s 断掉

场上有三个角色：

- **你的程序**：Harness 那一讲说的、包在模型外面的那层程序。模型写了一张 `run_tests` 的便条，由它去办。
- **测试服务**：另一台机器，负责跑测试。一共 25 个测试文件，每个 5 s，合起来 $25 \times 5 = 125$ s。
- **网关**：夹在两者中间、负责转发请求的服务器。

照老办法，你的程序发一个 HTTP 请求，然后开着连接等响应。查天气 320 ms 就回来了，没有问题。换成跑测试：

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="直接等：连接在第 60 s 被网关断开，测试跑到第 125 s">
<text x="78.0" y="41.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">连接</text><rect x="88.0" y="26.0" width="165.0" height="22.0" rx="3" style="fill:var(--accent)"/><line x1="248.0" y1="31.0" x2="260.0" y2="43.0" style="stroke:var(--warn);stroke-width:2.6"/><line x1="248.0" y1="43.0" x2="260.0" y2="31.0" style="stroke:var(--warn);stroke-width:2.6"/><text x="267.0" y="42.0" font-size="15" text-anchor="start" style="fill:var(--warn)">第 60 s，网关断开</text><text x="78.0" y="95.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">测试</text><rect x="88.0" y="80.0" width="343.8" height="22.0" rx="3" style="fill:var(--line)"/><text x="259.9" y="96.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">在另一台机器上照样跑着</text><line x1="253.0" y1="48.0" x2="253.0" y2="80.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:3 4"/><text x="431.8" y="128.0" font-size="15" text-anchor="end" style="fill:var(--warn)">第 125 s 跑完，结果没人接</text><line x1="88.0" y1="146.0" x2="431.8" y2="146.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="88.0" y1="146.0" x2="88.0" y2="151.0" style="stroke:var(--line);stroke-width:1.5"/><text x="88.0" y="166.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="253.0" y1="146.0" x2="253.0" y2="151.0" style="stroke:var(--line);stroke-width:1.5"/><text x="253.0" y="166.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">60</text><line x1="431.8" y1="146.0" x2="431.8" y2="151.0" style="stroke:var(--line);stroke-width:1.5"/><text x="431.8" y="166.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">125 s</text>
</svg>
<figcaption>图 1　蓝条是你和测试服务之间的连接，灰条是测试本身。看橙色的叉：断掉的只是连接，下面的灰条没有停。</figcaption>
</figure>

第 60 s，网关把连接断了，还给你的程序一个 `504 Gateway Timeout`，意思是「后面的服务太久没有回音」。

网关为什么要断？它手里同时有成千上万条连接，每一条都占着内存。一条连接 60 s 里一个字节都没有，它分不出对面是在埋头干活，还是早就死机了，只能定一个时限。nginx 默认是 60 s，AWS 的负载均衡器（ALB）默认也是 60 s，Cloudflare 默认是 125 s，碰巧和我们的测试一样长。（2026-12-28 查的文档。）

把时限调长行不行？自己的网关可以调，但路上往往不止一层，有的不归你管。流式输出那一讲说过另一个办法：让数据一直走着，连接就不会被当成死的。它躲得过网关，躲不过另一件事：笔记本合上了盖子，或者换了一个 Wi-Fi，连接照样断，前面全部白等。等 125 s 也许能碰运气，等 20 min、等几小时，总会碰上一次。

<details class="pause"><summary>停一下：网关的时限是 60 s。一个工具平时 40 s 跑完，偶尔要 70 s，能不能照旧直接等？</summary>

平时没事，偶尔那次会断。这比每次都断还麻烦：你自己试十遍都正常，上线以后才时不时失败，而且看不出规律。

所以能不能直接等，要拿**最慢的一次**去和时限比，不能拿平均值去比。

</details>

## 断开了，不等于没做

再看图 1 下面那根灰条。断掉的是连接，测试服务并不知道，它一直跑到第 125 s，然后发现结果没人接，只好扔掉。

你的程序这时只知道一件事：60 s 里没有回音。至少有三种可能：

- 请求没送到，对方根本没开始。
- 对方正在做，还没做完。
- 对方做完了，回信丢在了路上。

它分不出来是哪一种。HTTP 那一讲提醒过：没收到回答，不等于没办成。Agent Loop 那一讲里，天气接口超时了，就把超时当作结果交回去，模型再写一张一样的便条。这里也照做，会怎样？

<figure class="fig">
<svg viewBox="0 0 480 186" role="img" aria-label="断了就重发：同一套测试跑了三份，没有一份结果送回来">
<text x="60.0" y="31.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">连接</text><rect x="71.0" y="17.0" width="86.0" height="20.0" rx="3" style="fill:var(--accent)"/><line x1="156.0" y1="22.0" x2="166.0" y2="32.0" style="stroke:var(--warn);stroke-width:2.6"/><line x1="156.0" y1="32.0" x2="166.0" y2="22.0" style="stroke:var(--warn);stroke-width:2.6"/><rect x="167.0" y="17.0" width="86.0" height="20.0" rx="3" style="fill:var(--accent)"/><line x1="252.0" y1="22.0" x2="262.0" y2="32.0" style="stroke:var(--warn);stroke-width:2.6"/><line x1="252.0" y1="32.0" x2="262.0" y2="22.0" style="stroke:var(--warn);stroke-width:2.6"/><rect x="263.0" y="17.0" width="86.0" height="20.0" rx="3" style="fill:var(--accent)"/><line x1="348.0" y1="22.0" x2="358.0" y2="32.0" style="stroke:var(--warn);stroke-width:2.6"/><line x1="348.0" y1="32.0" x2="358.0" y2="22.0" style="stroke:var(--warn);stroke-width:2.6"/><text x="60.0" y="70.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 1 份</text><rect x="70.0" y="54.0" width="200.0" height="22.0" rx="3" style="fill:var(--line)"/><text x="78.0" y="70.0" font-size="14" text-anchor="start" style="fill:var(--fg)">0 → 125 s</text><text x="60.0" y="102.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 2 份</text><rect x="166.0" y="86.0" width="200.0" height="22.0" rx="3" style="fill:var(--line)"/><text x="174.0" y="102.0" font-size="14" text-anchor="start" style="fill:var(--fg)">60 → 185 s</text><text x="60.0" y="134.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 3 份</text><rect x="262.0" y="118.0" width="200.0" height="22.0" rx="3" style="fill:var(--line)"/><text x="278.0" y="134.0" font-size="14" text-anchor="start" style="fill:var(--fg)">120 → 245 s</text><rect x="262.0" y="50.0" width="8.0" height="98.0" rx="0" style="fill:var(--warn);opacity:0.35"/><line x1="70.0" y1="160.0" x2="454.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="70.0" y1="160.0" x2="70.0" y2="165.0" style="stroke:var(--line);stroke-width:1.5"/><text x="70.0" y="180.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="166.0" y1="160.0" x2="166.0" y2="165.0" style="stroke:var(--line);stroke-width:1.5"/><text x="166.0" y="180.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">60</text><line x1="262.0" y1="160.0" x2="262.0" y2="165.0" style="stroke:var(--line);stroke-width:1.5"/><text x="262.0" y="180.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">120</text><line x1="358.0" y1="160.0" x2="358.0" y2="165.0" style="stroke:var(--line);stroke-width:1.5"/><text x="358.0" y="180.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">180</text><line x1="454.0" y1="160.0" x2="454.0" y2="165.0" style="stroke:var(--line);stroke-width:1.5"/><text x="454.0" y="180.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">240 s</text>
</svg>
<figcaption>图 2　断一次就重发一次，一共发了 3 次。每次都在满 60 s 时断开，测试却跑了 3 份；橙色竖条是第 120 到 125 s，三份同时在跑。</figcaption>
</figure>

第 1 份从 0 跑到 125 s。第 60 s 断开，重发，第 2 份跑到 185 s。第 120 s 又断，再重发，第 3 份跑到 245 s。机器一共干了 $3 \times 125 = 375$ s 的活，你拿到的结果是 0 份。

重试救得了「这次没赶上，下次多半行」。可是 $125 > 60$，这里每一次都注定要断，试多少次都一样。

测试多跑两遍，只是浪费机器。要是换成付款，就是付了三次。重复了会出事的动作怎么防，留给后面的《Agent 跑到一半断电了》。这一讲先解决更前面的一步：让它根本不用断。

## 拆成两次：先拿编号，再取结果

送衣服去洗，店员不会让你在柜台前站两天。他给你一张取衣单，你走；过两天凭单子来取。

把跑测试也改成这样：

<figure class="fig">
<svg viewBox="0 0 480 304" role="img" aria-label="把一次请求拆成两次：先拿编号，再凭编号取结果">
<rect x="64.0" y="6.0" width="96.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="112.0" y="27.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">你的程序</text><line x1="112.0" y1="36.0" x2="112.0" y2="300.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><rect x="324.0" y="6.0" width="96.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="372.0" y="27.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">测试服务</text><line x1="372.0" y1="36.0" x2="372.0" y2="300.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="8.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--muted)">0 s</text><line x1="117.0" y1="68.0" x2="359.0" y2="68.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M367.0 68.0 L357.9 72.1 L357.9 63.9 z" style="fill:var(--accent)"/><text x="242.0" y="60.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">POST /tasks</text><line x1="367.0" y1="104.0" x2="125.0" y2="104.0" style="stroke:var(--fg);stroke-width:2.2"/><path d="M117.0 104.0 L126.1 99.9 L126.1 108.1 z" style="fill:var(--fg)"/><text x="242.0" y="96.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">202　编号 t_1，working</text><rect x="365.0" y="104.0" width="14.0" height="118.0" rx="3" style="fill:var(--line)"/><text x="386.0" y="158.0" font-size="14" text-anchor="start" style="fill:var(--muted)">后台</text><text x="386.0" y="176.0" font-size="14" text-anchor="start" style="fill:var(--muted)">跑测试</text><text x="242.0" y="158.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">这段时间</text><text x="242.0" y="177.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">没有任何连接开着</text><text x="386.0" y="226.0" font-size="14" text-anchor="start" style="fill:var(--muted)">125 s</text><text x="8.0" y="256.0" font-size="14" text-anchor="start" style="fill:var(--muted)">130 s</text><line x1="117.0" y1="252.0" x2="359.0" y2="252.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M367.0 252.0 L357.9 256.1 L357.9 247.9 z" style="fill:var(--accent)"/><text x="242.0" y="244.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">GET /tasks/t_1</text><line x1="367.0" y1="288.0" x2="125.0" y2="288.0" style="stroke:var(--ok);stroke-width:2.2"/><path d="M117.0 288.0 L126.1 283.9 L126.1 292.1 z" style="fill:var(--ok)"/><text x="242.0" y="280.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">200　completed，结果</text>
</svg>
<figcaption>图 3　两对箭头就是两次请求，各自一来一回就结束。中间的 100 多 s 里，灰条在跑，但没有连接可断。</figcaption>
</figure>

第一次请求说「开始跑」：

```text
POST /tasks
{"command": "pytest"}

202 Accepted
{"id": "t_1", "status": "working"}
```

`202` 是 HTTP 专门为这种情况准备的状态码，意思是「收到了，还没做完」。平时常见的 `200` 才是「办好了，结果在这里」。响应里没有测试结果，只有一个编号 `t_1` 和现在的状态 `working`。

第二次请求凭编号来取。跑完之后去问，得到的是：

```text
GET /tasks/t_1

200 OK
{
  "id": "t_1",
  "status": "completed",
  "result": {
    "passed": 226,
    "failed": 2,
    "failures": ["test_login", "test_refund"]
  }
}
```

两次请求都是一眨眼就结束。中间那段时间没有开着的连接，网关就没有东西可断；你的电脑断网了、换了网络也不要紧，编号还在手里，回来接着问就行。

只剩一个小缝：第一次请求的 `202` 恰好丢在路上，你没拿到编号，再发一次就会多开一份。不过现在怕断的只有这几百 ms，不再是 125 s，撞上的机会小得多。怎么把它彻底堵住，也留给《Agent 跑到一半断电了》。

服务那一边要做的事很少：

```python
import threading

tasks = {}                                    # 编号 → 这个任务现在的样子

def start(command):                           # 有人来开任务
    tid = f"t_{len(tasks) + 1}"
    tasks[tid] = {"id": tid, "status": "working"}
    threading.Thread(target=work, args=(tid, command)).start()    # ①
    return tasks[tid]                         # ②

def work(tid, command):                       # 在后台慢慢跑
    result = run_tests(command)               # ③
    tasks[tid] = {"id": tid, "status": "completed", "result": result}

def get(tid):                                 # 有人拿着编号来问
    return tasks[tid]                         # ④
```

按序号看：

- **① 另开一条线去跑。** `Thread(...).start()` 的意思是：把 `work` 交给后台去执行，不等它，马上往下走。
- **② 立刻返回。** 这时测试才刚开始，状态是 `working`。
- **③ 真正费时间的一行**，在后台，要 125 s。跑完以后，把这一格改成 `completed`，连同结果一起记下。
- **④ 来问的人**，看到的就是这一格当时的样子。

有两个细节不能省：

- **先记下来，再把编号给人。** `start` 里，`tasks[tid] = …` 那一行在 `return` 之前。反过来的话，对方拿到编号马上来问，会查无此号。MCP 的规范把这一条写成了硬性要求。
- **编号就是取衣单，谁拿着都能取。** `t_1` 是为了好读，真实的服务会用一长串随机字符，让别人猜不到。

（这里的 `tasks` 只放在内存里，服务一重启就全没了。真的服务会把它存进数据库。）

## 一个任务有哪几种状态

除了 `working` 和 `completed`，任务还可能走到别处。这里用 MCP 定的五个名字，后面会看到别家的叫法也差不多：

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="任务的五种状态以及它们之间怎么变">
<rect x="14.0" y="74.0" width="132.0" height="46.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:2"/><text x="80.0" y="94.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">working</text><text x="80.0" y="112.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">正在做</text><rect x="14.0" y="190.0" width="132.0" height="46.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="80.0" y="210.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">input_required</text><text x="80.0" y="228.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">等你回话</text><line x1="62.0" y1="122.0" x2="62.0" y2="180.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M62.0 188.0 L57.9 178.9 L66.1 178.9 z" style="fill:var(--accent)"/><line x1="98.0" y1="188.0" x2="98.0" y2="130.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M98.0 122.0 L102.1 131.1 L93.9 131.1 z" style="fill:var(--accent)"/><text x="54.0" y="160.0" font-size="13.5" text-anchor="end" style="fill:var(--accent)">有问题</text><text x="106.0" y="160.0" font-size="13.5" text-anchor="start" style="fill:var(--accent)">你答了</text><rect x="300.0" y="8.0" width="172.0" height="218.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:5 5"/><rect x="316.0" y="20.0" width="140.0" height="46.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="386.0" y="40.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">completed</text><text x="386.0" y="58.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">做完了，有结果</text><rect x="316.0" y="76.0" width="140.0" height="46.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="386.0" y="96.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">failed</text><text x="386.0" y="114.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">没做成</text><rect x="316.0" y="132.0" width="140.0" height="46.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:2"/><text x="386.0" y="152.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">cancelled</text><text x="386.0" y="170.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">取消了</text><text x="386.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">到了这里就不再变</text><line x1="148.0" y1="88.0" x2="304.3" y2="48.0" style="stroke:var(--fg);stroke-width:2.2"/><path d="M312.0 46.0 L304.2 52.2 L302.1 44.3 z" style="fill:var(--fg)"/><line x1="148.0" y1="97.0" x2="304.0" y2="98.0" style="stroke:var(--fg);stroke-width:2.2"/><path d="M312.0 98.0 L302.8 102.0 L302.9 93.9 z" style="fill:var(--fg)"/><line x1="148.0" y1="106.0" x2="304.3" y2="149.8" style="stroke:var(--fg);stroke-width:2.2"/><path d="M312.0 152.0 L302.1 153.5 L304.3 145.6 z" style="fill:var(--fg)"/>
</svg>
<figcaption>图 4　任务从 working 开始。左边两个还会变，虚线框里三个是终点。（等你回话的时候也可能被取消或者失败，图里省了这几根箭头。）</figcaption>
</figure>

- **`working`**：正在做。可以顺带报一下进度，比如 `"message": "跑完了 2/25 个文件"`。
- **`input_required`**：做到一半，缺一样只有你知道的东西。比如测试服务停下来问「要清空测试数据库，可以吗？」。你答了，它回到 `working` 接着做。
- **`completed`**：做完了，带着结果。
- **`failed`**：没做成，带着原因。
- **`cancelled`**：被取消了。

后三个是终点，到了就不再变。所以去问的人，看到这三个之一就可以停下来不问了。

`completed` 和 `failed` 容易弄混。我们这次的结果是 226 条通过、2 条没通过，任务的状态却是 `completed`。因为交给它的任务是「把测试跑一遍，告诉我结果」，它做到了，只是带回来的是坏消息。`failed` 留给「没跑成、拿不出结果」的情形。

这条线具体画在哪里，看各家的约定。MCP 那一讲分过两种出错。**工具执行错误**带着结果回来（`isError: true`），放到这里照样算 `completed`，所以看到 `completed`，还要再看一眼结果里写了什么。只有**协议错误**，也就是连一个结果都没有带回来，才算 `failed`：可能是请求写错了，那一讲见到的就是这种；也可能是 server 自己中途出了故障。

<details class="pause"><summary>停一下：问回来的状态是 <code>input_required</code>，程序接着每隔 10 s 问一次，会怎样？</summary>

会一直问下去，没有尽头。对方在等你回话，你在等对方做完，谁都不动，每次问回来都还是 `input_required`。

正确的做法是停下来看它要什么，把问题拿给用户（或者模型），把答案送过去，任务回到 `working`，再继续问。

</details>

## 多久问一次

拿着编号，隔一会儿问一次，直到有结果，这叫**轮询**。写成代码：

```python
import time

DONE = ("completed", "failed", "cancelled")

def wait_for(tid, gap):
    while True:
        time.sleep(gap)                       # 先歇 gap 这么久
        task = http_get(f"/tasks/{tid}")      # 问一次
        if task["status"] in DONE:
            return task
```

`gap` 是两次之间歇多久。（为了短，这段代码省了两件事，正式用的时候要补上：问到 `input_required` 时，要像上一节说的那样停下来处理；等得太久时，要能放弃。）

拿我们的测试，分别用 10 s 和 60 s 真的跑一遍：

<figure class="fig">
<svg viewBox="0 0 480 176" role="img" aria-label="每 10 s 问一次与每 60 s 问一次">
<text x="82.0" y="30.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">测试</text><rect x="92.0" y="16.0" width="250.0" height="20.0" rx="3" style="fill:var(--line)"/><text x="216.0" y="31.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">125 s</text><line x1="342.0" y1="12.0" x2="342.0" y2="134.0" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:3 4"/><text x="82.0" y="71.0" font-size="15" text-anchor="end" style="fill:var(--fg)">每 10 s</text><line x1="92.0" y1="66.0" x2="352.0" y2="66.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="342.0" y1="66.0" x2="352.0" y2="66.0" style="stroke:var(--warn);stroke-width:5"/><circle cx="112.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="132.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="152.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="172.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="192.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="212.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="232.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="252.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="272.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="292.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="312.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="332.0" cy="66.0" r="4.5" style="fill:var(--accent)"/><circle cx="352.0" cy="66.0" r="5.5" style="fill:var(--ok)"/><text x="364.0" y="71.0" font-size="15" text-anchor="start" style="fill:var(--warn)">13 次，晚 5 s</text><text x="82.0" y="115.0" font-size="15" text-anchor="end" style="fill:var(--fg)">每 60 s</text><line x1="92.0" y1="110.0" x2="452.0" y2="110.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="342.0" y1="110.0" x2="452.0" y2="110.0" style="stroke:var(--warn);stroke-width:5"/><circle cx="212.0" cy="110.0" r="4.5" style="fill:var(--accent)"/><circle cx="332.0" cy="110.0" r="4.5" style="fill:var(--accent)"/><circle cx="452.0" cy="110.0" r="5.5" style="fill:var(--ok)"/><text x="396.0" y="134.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">3 次，晚 55 s</text><line x1="92.0" y1="150.0" x2="452.0" y2="150.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="92.0" y1="150.0" x2="92.0" y2="155.0" style="stroke:var(--line);stroke-width:1.5"/><text x="92.0" y="170.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="212.0" y1="150.0" x2="212.0" y2="155.0" style="stroke:var(--line);stroke-width:1.5"/><text x="212.0" y="170.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">60</text><line x1="332.0" y1="150.0" x2="332.0" y2="155.0" style="stroke:var(--line);stroke-width:1.5"/><text x="332.0" y="170.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">120</text><line x1="452.0" y1="150.0" x2="452.0" y2="155.0" style="stroke:var(--line);stroke-width:1.5"/><text x="452.0" y="170.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">180 s</text>
</svg>
<figcaption>图 5　蓝点是一次白问，绿点是问到结果的那一次。看橙色横线：从测试跑完到你知道，中间隔了多久。</figcaption>
</figure>

- **每 10 s 问一次**：在第 10、20、30 … 130 s 问，一共 13 次。前 12 次都是「还没好」，第 13 次在第 130 s，拿到了。测试第 125 s 就跑完了，你晚了 $130 - 125 = 5$ s 才知道。
- **每 60 s 问一次**：在第 60、120、180 s 问，只要 3 次，可是晚了 $180 - 125 = 55$ s。

写成一般的样子。任务长 $T$，间隔 $g$，两个都用 s 作单位。问的次数 $n$，是让 $n \times g$ 第一次够到 $T$ 的那个整数，也就是 $T \div g$ 向上取整。向上取整写作 $\lceil\ \rceil$：

$$
n = \left\lceil \frac{T}{g} \right\rceil, \qquad \text{晚} = n\,g - T
$$

代进去核对：$125 \div 10 = 12.5$，向上取整是 13，晚 $13 \times 10 - 125 = 5$ s。$125 \div 60 \approx 2.08$，向上取整是 3，晚 $3 \times 60 - 125 = 55$ s。都对得上。

### 平均会晚多久

晚 55 s 有点冤：测试要是在第 120 s 跑完，那次正好赶上，一点都不晚。到底晚多少，要看任务碰巧在哪一刻结束。让任务的时长从 120 s 一点点变到 240 s，画出每一种会晚多久：

<figure class="fig">
<svg viewBox="0 0 480 214" role="img" aria-label="每 60 s 问一次时，晚多久随任务时长变化的锯齿线">
<line x1="56.0" y1="172.0" x2="472.0" y2="172.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="56.0" y1="172.0" x2="56.0" y2="21.6" style="stroke:var(--line);stroke-width:1.5"/><text x="58.0" y="14.0" font-size="14" text-anchor="start" style="fill:var(--muted)">晚多久（s）</text><text x="48.0" y="177.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><text x="48.0" y="106.5" font-size="13" text-anchor="end" style="fill:var(--muted)">30</text><text x="48.0" y="36.0" font-size="13" text-anchor="end" style="fill:var(--muted)">60</text><line x1="56.0" y1="172.0" x2="56.0" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="56.0" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">120</text><line x1="152.0" y1="172.0" x2="152.0" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="152.0" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">150</text><line x1="248.0" y1="172.0" x2="248.0" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="248.0" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">180</text><line x1="344.0" y1="172.0" x2="344.0" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="344.0" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">210</text><line x1="440.0" y1="172.0" x2="440.0" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="440.0" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">240</text><text x="468.0" y="210.0" font-size="14" text-anchor="end" style="fill:var(--muted)">任务实际跑了多久（s）</text><line x1="56.0" y1="31.0" x2="248.0" y2="172.0" style="stroke:var(--accent);stroke-width:2.6"/><line x1="56.0" y1="172.0" x2="56.0" y2="31.0" style="stroke:var(--accent);stroke-width:1.2;stroke-dasharray:3 4"/><line x1="248.0" y1="31.0" x2="440.0" y2="172.0" style="stroke:var(--accent);stroke-width:2.6"/><line x1="248.0" y1="172.0" x2="248.0" y2="31.0" style="stroke:var(--accent);stroke-width:1.2;stroke-dasharray:3 4"/><line x1="56.0" y1="101.5" x2="440.0" y2="101.5" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:6 4"/><text x="444.0" y="106.5" font-size="14" text-anchor="start" style="fill:var(--warn)">平均</text><circle cx="72.0" cy="42.8" r="5" style="fill:var(--fg)"/><text x="84.0" y="45.8" font-size="14.5" text-anchor="start" style="fill:var(--fg)">125 s 跑完，晚 55 s</text><circle cx="152.0" cy="101.5" r="4" style="fill:var(--fg)"/><circle cx="248.0" cy="172.0" r="4" style="fill:var(--fg)"/>
</svg>
<figcaption>图 6　每 60 s 问一次。横轴是任务实际跑了多久，蓝线是你会晚多久知道：刚错过一次就晚将近 60 s，刚好赶上就不晚。橙线是平均，30 s。</figcaption>
</figure>

刚过 120 s 就完，要一直等到第 180 s，晚将近 60 s；第 150 s 完，晚 30 s；第 180 s 完，不晚。从 60 到 0 均匀地降下来，平均是 30 s，正好是间隔的一半。间隔换成 10 s，同样的道理，平均晚 5 s：

$$
\text{平均晚} = \frac{g}{2}
$$

次数也可以这样平均。向上取整有时多进了将近 1，有时几乎没进，平均多进半次，所以平均问 $\dfrac{T}{g} + \dfrac{1}{2}$ 次。

两边是拧着的：间隔短，问得多、晚得少；间隔长，问得少、晚得多。

### 最划算的间隔

要在两者之间选，得先给它们定价，换成同一个单位。就用「晚 1 s」当单位，设**问一次的代价，相当于晚 $a = 0.4$ s**（示意：对方要替你查一次库，也占你一次请求的额度）。

还要知道任务**大概**多长，这里取 $T = 125$ s。说「大概」，是因为你只知道测试一般要跑 2 min 上下，说不准在哪一秒结束，所以晚多久只能按平均的 $\dfrac{g}{2}$ 算。（要是一秒不差地知道，直接歇 125 s、问一次就行了，用不着轮询。）

那么：

- 问的花费：次数乘单价，$a \times \dfrac{T}{g}$。多出来的那半次和间隔长短无关，不影响比较，先放一边。
- 晚的花费：$\dfrac{g}{2}$。

合起来记作 $C$，把 $a \times T = 0.4 \times 125 = 50$ 代进去：

$$
C(g) = \frac{aT}{g} + \frac{g}{2} = \frac{50}{g} + \frac{g}{2}
$$

试三个间隔：

$$
\begin{aligned}
C(5) &= 10 + 2.5 = 12.5 \\
C(10) &= 5 + 5 = 10 \\
C(20) &= 2.5 + 10 = 12.5
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 252" role="img" aria-label="间隔与花费：问的花费下降，晚的花费上升，合计在 10 s 处最低">
<line x1="52.0" y1="210.0" x2="452.0" y2="210.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="52.0" y1="210.0" x2="52.0" y2="17.6" style="stroke:var(--line);stroke-width:1.5"/><text x="54.0" y="14.0" font-size="14" text-anchor="start" style="fill:var(--muted)">花费（折合成晚几 s）</text><text x="44.0" y="215.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><text x="44.0" y="141.0" font-size="13" text-anchor="end" style="fill:var(--muted)">10</text><text x="44.0" y="67.0" font-size="13" text-anchor="end" style="fill:var(--muted)">20</text><line x1="52.0" y1="210.0" x2="52.0" y2="215.0" style="stroke:var(--line);stroke-width:1.5"/><text x="52.0" y="230.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="102.0" y1="210.0" x2="102.0" y2="215.0" style="stroke:var(--line);stroke-width:1.5"/><text x="102.0" y="230.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><line x1="152.0" y1="210.0" x2="152.0" y2="215.0" style="stroke:var(--line);stroke-width:1.5"/><text x="152.0" y="230.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10</text><line x1="252.0" y1="210.0" x2="252.0" y2="215.0" style="stroke:var(--line);stroke-width:1.5"/><text x="252.0" y="230.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">20</text><line x1="352.0" y1="210.0" x2="352.0" y2="215.0" style="stroke:var(--line);stroke-width:1.5"/><text x="352.0" y="230.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">30</text><line x1="452.0" y1="210.0" x2="452.0" y2="215.0" style="stroke:var(--line);stroke-width:1.5"/><text x="452.0" y="230.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">40</text><text x="468.0" y="248.0" font-size="14" text-anchor="end" style="fill:var(--muted)">间隔 <tspan font-style="italic">g</tspan>（s）</text><polyline points="72.0,25.0 74.5,45.6 77.0,62.0 79.5,75.5 82.0,86.7 84.5,96.2 87.0,104.3 89.5,111.3 92.0,117.5 94.5,122.9 97.0,127.8 99.5,132.1 102.0,136.0 104.5,139.5 107.0,142.7 109.5,145.7 112.0,148.3 114.5,150.8 117.0,153.1 119.5,155.2 122.0,157.1 124.5,159.0 127.0,160.7 129.5,162.3 132.0,163.8 134.5,165.2 137.0,166.5 139.5,167.7 142.0,168.9 144.5,170.0 147.0,171.1 149.5,172.1 152.0,173.0 154.5,173.9 157.0,174.8 159.5,175.6 162.0,176.4 164.5,177.1 167.0,177.8 169.5,178.5 172.0,179.2 174.5,179.8 177.0,180.4 179.5,181.0 182.0,181.5 184.5,182.1 187.0,182.6 189.5,183.1 192.0,183.6 194.5,184.0 197.0,184.5 199.5,184.9 202.0,185.3 204.5,185.7 207.0,186.1 209.5,186.5 212.0,186.9 214.5,187.2 217.0,187.6 219.5,187.9 222.0,188.2 224.5,188.6 227.0,188.9 229.5,189.2 232.0,189.4 234.5,189.7 237.0,190.0 239.5,190.3 242.0,190.5 244.5,190.8 247.0,191.0 249.5,191.3 252.0,191.5 254.5,191.7 257.0,192.0 259.5,192.2 262.0,192.4 264.5,192.6 267.0,192.8 269.5,193.0 272.0,193.2 274.5,193.4 277.0,193.6 279.5,193.7 282.0,193.9 284.5,194.1 287.0,194.3 289.5,194.4 292.0,194.6 294.5,194.7 297.0,194.9 299.5,195.1 302.0,195.2 304.5,195.3 307.0,195.5 309.5,195.6 312.0,195.8 314.5,195.9 317.0,196.0 319.5,196.2 322.0,196.3 324.5,196.4 327.0,196.5 329.5,196.7 332.0,196.8 334.5,196.9 337.0,197.0 339.5,197.1 342.0,197.2 344.5,197.4 347.0,197.5 349.5,197.6 352.0,197.7 354.5,197.8 357.0,197.9 359.5,198.0 362.0,198.1 364.5,198.2 367.0,198.3 369.5,198.3 372.0,198.4 374.5,198.5 377.0,198.6 379.5,198.7 382.0,198.8 384.5,198.9 387.0,199.0 389.5,199.0 392.0,199.1 394.5,199.2 397.0,199.3 399.5,199.4 402.0,199.4 404.5,199.5 407.0,199.6 409.5,199.7 412.0,199.7 414.5,199.8 417.0,199.9 419.5,199.9 422.0,200.0 424.5,200.1 427.0,200.1 429.5,200.2 432.0,200.3 434.5,200.3 437.0,200.4 439.5,200.5 442.0,200.5 444.5,200.6 447.0,200.6 449.5,200.7 452.0,200.8" style="fill:none;stroke:var(--accent);stroke-width:2"/><polyline points="72.0,202.6 74.5,201.7 77.0,200.8 79.5,199.8 82.0,198.9 84.5,198.0 87.0,197.1 89.5,196.1 92.0,195.2 94.5,194.3 97.0,193.3 99.5,192.4 102.0,191.5 104.5,190.6 107.0,189.7 109.5,188.7 112.0,187.8 114.5,186.9 117.0,185.9 119.5,185.0 122.0,184.1 124.5,183.2 127.0,182.2 129.5,181.3 132.0,180.4 134.5,179.5 137.0,178.6 139.5,177.6 142.0,176.7 144.5,175.8 147.0,174.8 149.5,173.9 152.0,173.0 154.5,172.1 157.0,171.2 159.5,170.2 162.0,169.3 164.5,168.4 167.0,167.4 169.5,166.5 172.0,165.6 174.5,164.7 177.0,163.8 179.5,162.8 182.0,161.9 184.5,161.0 187.0,160.1 189.5,159.1 192.0,158.2 194.5,157.3 197.0,156.3 199.5,155.4 202.0,154.5 204.5,153.6 207.0,152.7 209.5,151.7 212.0,150.8 214.5,149.9 217.0,148.9 219.5,148.0 222.0,147.1 224.5,146.2 227.0,145.2 229.5,144.3 232.0,143.4 234.5,142.5 237.0,141.6 239.5,140.6 242.0,139.7 244.5,138.8 247.0,137.8 249.5,136.9 252.0,136.0 254.5,135.1 257.0,134.1 259.5,133.2 262.0,132.3 264.5,131.4 267.0,130.4 269.5,129.5 272.0,128.6 274.5,127.7 277.0,126.8 279.5,125.8 282.0,124.9 284.5,124.0 287.0,123.0 289.5,122.1 292.0,121.2 294.5,120.3 297.0,119.3 299.5,118.4 302.0,117.5 304.5,116.6 307.0,115.6 309.5,114.7 312.0,113.8 314.5,112.9 317.0,111.9 319.5,111.0 322.0,110.1 324.5,109.2 327.0,108.2 329.5,107.3 332.0,106.4 334.5,105.5 337.0,104.5 339.5,103.6 342.0,102.7 344.5,101.8 347.0,100.8 349.5,99.9 352.0,99.0 354.5,98.1 357.0,97.1 359.5,96.2 362.0,95.3 364.5,94.4 367.0,93.4 369.5,92.5 372.0,91.6 374.5,90.7 377.0,89.8 379.5,88.8 382.0,87.9 384.5,87.0 387.0,86.0 389.5,85.1 392.0,84.2 394.5,83.3 397.0,82.3 399.5,81.4 402.0,80.5 404.5,79.6 407.0,78.7 409.5,77.7 412.0,76.8 414.5,75.9 417.0,74.9 419.5,74.0 422.0,73.1 424.5,72.2 427.0,71.2 429.5,70.3 432.0,69.4 434.5,68.5 437.0,67.5 439.5,66.6 442.0,65.7 444.5,64.8 447.0,63.8 449.5,62.9 452.0,62.0" style="fill:none;stroke:var(--warn);stroke-width:2"/><polyline points="72.0,17.6 74.5,37.2 77.0,52.8 79.5,65.3 82.0,75.6 84.5,84.1 87.0,91.3 89.5,97.5 92.0,102.7 94.5,107.2 97.0,111.1 99.5,114.5 102.0,117.5 104.5,120.1 107.0,122.4 109.5,124.4 112.0,126.1 114.5,127.7 117.0,129.0 119.5,130.2 122.0,131.2 124.5,132.1 127.0,132.9 129.5,133.6 132.0,134.1 134.5,134.6 137.0,135.0 139.5,135.3 142.0,135.6 144.5,135.8 147.0,135.9 149.5,136.0 152.0,136.0 154.5,136.0 157.0,135.9 159.5,135.8 162.0,135.7 164.5,135.5 167.0,135.3 169.5,135.0 172.0,134.8 174.5,134.5 177.0,134.1 179.5,133.8 182.0,133.4 184.5,133.1 187.0,132.6 189.5,132.2 192.0,131.8 194.5,131.3 197.0,130.8 199.5,130.3 202.0,129.8 204.5,129.3 207.0,128.8 209.5,128.2 212.0,127.7 214.5,127.1 217.0,126.5 219.5,125.9 222.0,125.3 224.5,124.7 227.0,124.1 229.5,123.5 232.0,122.8 234.5,122.2 237.0,121.5 239.5,120.9 242.0,120.2 244.5,119.6 247.0,118.9 249.5,118.2 252.0,117.5 254.5,116.8 257.0,116.1 259.5,115.4 262.0,114.7 264.5,114.0 267.0,113.2 269.5,112.5 272.0,111.8 274.5,111.0 277.0,110.3 279.5,109.6 282.0,108.8 284.5,108.1 287.0,107.3 289.5,106.5 292.0,105.8 294.5,105.0 297.0,104.2 299.5,103.5 302.0,102.7 304.5,101.9 307.0,101.1 309.5,100.4 312.0,99.6 314.5,98.8 317.0,98.0 319.5,97.2 322.0,96.4 324.5,95.6 327.0,94.8 329.5,94.0 332.0,93.2 334.5,92.4 337.0,91.6 339.5,90.8 342.0,89.9 344.5,89.1 347.0,88.3 349.5,87.5 352.0,86.7 354.5,85.8 357.0,85.0 359.5,84.2 362.0,83.4 364.5,82.5 367.0,81.7 369.5,80.9 372.0,80.0 374.5,79.2 377.0,78.4 379.5,77.5 382.0,76.7 384.5,75.8 387.0,75.0 389.5,74.2 392.0,73.3 394.5,72.5 397.0,71.6 399.5,70.8 402.0,69.9 404.5,69.1 407.0,68.2 409.5,67.4 412.0,66.5 414.5,65.7 417.0,64.8 419.5,64.0 422.0,63.1 424.5,62.2 427.0,61.4 429.5,60.5 432.0,59.7 434.5,58.8 437.0,57.9 439.5,57.1 442.0,56.2 444.5,55.3 447.0,54.5 449.5,53.6 452.0,52.8" style="fill:none;stroke:var(--fg);stroke-width:3"/><line x1="152.0" y1="136.0" x2="152.0" y2="210.0" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:3 4"/><circle cx="152.0" cy="136.0" r="6" style="fill:var(--ok)"/><text x="152.0" y="122.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">10 s 最省</text><text x="382.0" y="47.2" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">合计</text><text x="412.0" y="110.1" font-size="14.5" text-anchor="middle" style="fill:var(--warn)">晚的花费</text><text x="382.0" y="187.8" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">问的花费</text>
</svg>
<figcaption>图 7　蓝线是问的花费，间隔越长越少；橙线是晚的花费，间隔越长越多。黑线是两者之和，绿点是最低处，正好在蓝线和橙线相交的地方。</figcaption>
</figure>

三个里 10 s 最省，而且那里两项正好相等。这不是巧合。把两项乘起来：

$$
\frac{50}{g} \times \frac{g}{2} = 25
$$

$g$ 约掉了，不管间隔取多少，乘积都是 25。两个数的乘积固定时，越接近，和越小：$2.5 \times 10$ 的和是 12.5，$5 \times 5$ 的和是 10。（因为对任意两个数，$(\text{和})^2 = (\text{差})^2 + 4 \times \text{乘积}$，乘积不变，差越小，和就越小，差为 0 时最小。）

所以最划算的间隔，就是让两项相等的那个：

$$
\frac{aT}{g} = \frac{g}{2}
$$

两边都乘以 $2g$，左边剩 $2aT$，右边是 $g^2$，再开平方：

$$
\begin{aligned}
g &= \sqrt{2aT} \\
&= \sqrt{2 \times 0.4 \times 125} = \sqrt{100} = 10\ \text{s}
\end{aligned}
$$

式子里有根号，意思是任务变长，间隔也该变长，但不用成比例。任务换成 20 min，也就是 $T = 1{,}200$ s，将近 10 倍长，最划算的间隔是 $\sqrt{2 \times 0.4 \times 1{,}200} = \sqrt{ 960 } \approx 31$ s，只有 3 倍。

这个公式有个前提：间隔要明显比任务短。「平均晚半个间隔」是把许多个间隔平均出来的，间隔和任务差不多长的时候就不准了，实验 03 里能看到它从哪里开始偏。

## 不知道要多久：间隔一次比一次长

上面的公式要先知道 $T$ 大概是多少。现实里常常连大概都不知道：同一个「跑测试」，小项目 8 s，我们的 125 s，大项目 20 min。间隔定短了，长任务要问一百多次；定长了，8 s 的任务要让人等上 1 min。

常用的折中是**间隔翻倍**：先歇 5 s，再歇 10 s、20 s、40 s，到 60 s 封顶，以后都歇 60 s。

<figure class="fig">
<svg viewBox="0 0 480 134" role="img" aria-label="间隔一次比一次长：5、10、20、40、60 s">
<rect x="24.0" y="14.0" width="387.5" height="20.0" rx="3" style="fill:var(--line)"/><text x="216.2" y="29.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">测试 125 s</text><line x1="411.5" y1="10.0" x2="411.5" y2="92.0" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:3 4"/><line x1="24.0" y1="78.0" x2="442.5" y2="78.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="411.5" y1="78.0" x2="442.5" y2="78.0" style="stroke:var(--warn);stroke-width:5"/><circle cx="39.5" cy="78.0" r="4.5" style="fill:var(--accent)"/><text x="31.8" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">5</text><text x="39.5" y="102.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><circle cx="70.5" cy="78.0" r="4.5" style="fill:var(--accent)"/><text x="55.0" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">10</text><text x="70.5" y="102.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">15</text><circle cx="132.5" cy="78.0" r="4.5" style="fill:var(--accent)"/><text x="101.5" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">20</text><text x="132.5" y="102.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">35</text><circle cx="256.5" cy="78.0" r="4.5" style="fill:var(--accent)"/><text x="194.5" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">40</text><text x="256.5" y="102.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">75</text><circle cx="442.5" cy="78.0" r="5.5" style="fill:var(--ok)"/><text x="349.5" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">60</text><text x="442.5" y="102.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">135</text><text x="442.5" y="124.0" font-size="15" text-anchor="end" style="fill:var(--warn)">第 135 s 得知，晚 10 s</text>
</svg>
<figcaption>图 8　点与点之间的蓝字是每次歇多久，下面的灰字是问的时刻。前面问得密，后面越来越疏。</figcaption>
</figure>

我们的测试问了 5 次，第 135 s 得知，晚 10 s。把三种任务、三种问法都跑一遍：

| <span style="white-space:nowrap">任务长</span> | 每 10 s | 每 60 s | 间隔翻倍 |
| --- | --- | --- | --- |
| 8 s | <span style="white-space:nowrap">1 次，</span><wbr><span style="white-space:nowrap">晚 2 s</span> | <span style="white-space:nowrap">1 次，</span><wbr><span style="white-space:nowrap">晚 52 s</span> | <span style="white-space:nowrap">2 次，</span><wbr><span style="white-space:nowrap">晚 7 s</span> |
| 125 s | <span style="white-space:nowrap">13 次，</span><wbr><span style="white-space:nowrap">晚 5 s</span> | <span style="white-space:nowrap">3 次，</span><wbr><span style="white-space:nowrap">晚 55 s</span> | <span style="white-space:nowrap">5 次，</span><wbr><span style="white-space:nowrap">晚 10 s</span> |
| <span style="white-space:nowrap">1,204 s</span> | <span style="white-space:nowrap">121 次，</span><wbr><span style="white-space:nowrap">晚 6 s</span> | <span style="white-space:nowrap">21 次，</span><wbr><span style="white-space:nowrap">晚 56 s</span> | <span style="white-space:nowrap">23 次，</span><wbr><span style="white-space:nowrap">晚 11 s</span> |

（1,204 s 是 20 min 多一点。）每 60 s 问一次，8 s 的任务要多等 52 s；每 10 s 问一次，长任务要问 121 次。间隔翻倍在每一行里，次数不是最少，晚得也不是最短，但没有哪一行很糟。（长任务那一行只晚 11 s，有点运气：封顶以后每 60 s 才问一次，平均要晚 30 s。）

为什么是翻倍，而不是每次加 5 s？看图 8 的数：第 35 s 问完，下一次要歇 40 s；第 15 s 问完，下一次歇 20 s。**下一次歇的，总是已经等过的时间再加 5 s。** 所以封顶之前，最多晚「已经等过的时间加 5 s」：等过十几 s 的任务，最多再晚 20 s；等过半分钟的，晚个半分钟也说得过去。封顶 60 s，保证任务再长，也不会晚过 1 min。

有两点补充：

- **对方给了建议，就听对方的。** 它更清楚自己的任务一般要多久、受得住多少人来问。MCP 的任务会带一个 `pollIntervalMs` 字段，就是干这个的。
- 以后讲多模型网关时，还会看到一种越歇越久的做法，叫退避。那是**失败了**再试；这里每一次都问成功了，只是答案是「还没好」。

## 谁去问：模型，还是程序

到这里，「等」和「问」都是一段普通的代码在做。还有一种常见的写法：把 `check_task` 也做成一个工具，让模型自己隔一会儿查一次。看起来更省事，来算一笔账。

模型问一次，要写一张便条，程序查完填回一个结果：

```json
{"name": "check_task", "arguments": {"id": "t_1"}}
{"id": "t_1", "status": "working", "message": "跑完了 2/25 个文件"}
```

按 Agent Loop 那一讲的数法，便条 23 个 token，结果连同标记 40 个，合起来每问一次，数组多 $d = 23 + 40 = 63$ 个。

但贵的不是这 63 个。每写一张便条，都要调一次模型，而每调一次模型，整个消息数组都要从头发一遍。假设跑测试之前，这个 Agent 已经干了一阵活，数组里有 $c_0 = 10{,}000$ 个 token（示意）。用那一讲的公式，问 $n = 13$ 次一共要发：

$$
\begin{aligned}
S_{13} &= n\,c_0 + d \cdot \frac{n(n-1)}{2} \\
&= 13 \times 10{,}000 + 63 \times 78 \\
&= 130{,}000 + 4{,}914 = 134{,}914
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 198" role="img" aria-label="让模型来问和让程序来问，各要重发多少 token">
<text x="86.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--accent)">13 次请求，每次重发 10,000 个以上，共 134,914 个 token</text><text x="76.0" y="62.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">模型</text><text x="76.0" y="81.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">来问</text><rect x="89.0" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="116.5" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="116.5" y="38.0" width="21.5" height="0.4" rx="0" style="fill:var(--accent)"/><rect x="144.0" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="144.0" y="37.6" width="21.5" height="0.7" rx="0" style="fill:var(--accent)"/><rect x="171.5" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="171.5" y="37.3" width="21.5" height="1.1" rx="0" style="fill:var(--accent)"/><rect x="199.0" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="199.0" y="36.9" width="21.5" height="1.5" rx="0" style="fill:var(--accent)"/><rect x="226.5" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="226.5" y="36.5" width="21.5" height="1.8" rx="0" style="fill:var(--accent)"/><rect x="254.0" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="254.0" y="36.2" width="21.5" height="2.2" rx="0" style="fill:var(--accent)"/><rect x="281.5" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="281.5" y="35.8" width="21.5" height="2.5" rx="0" style="fill:var(--accent)"/><rect x="309.0" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="309.0" y="35.5" width="21.5" height="2.9" rx="0" style="fill:var(--accent)"/><rect x="336.5" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="336.5" y="35.1" width="21.5" height="3.3" rx="0" style="fill:var(--accent)"/><rect x="364.0" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="364.0" y="34.7" width="21.5" height="3.6" rx="0" style="fill:var(--accent)"/><rect x="391.5" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="391.5" y="34.4" width="21.5" height="4.0" rx="0" style="fill:var(--accent)"/><rect x="419.0" y="38.4" width="21.5" height="57.6" rx="1" style="fill:var(--line)"/><rect x="419.0" y="34.0" width="21.5" height="4.4" rx="0" style="fill:var(--accent)"/><line x1="86.0" y1="96.0" x2="449.0" y2="96.0" style="stroke:var(--line);stroke-width:1.5"/><text x="76.0" y="130.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">程序来问</text><circle cx="113.5" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="141.0" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="168.5" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="196.0" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="223.5" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="251.0" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="278.5" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="306.0" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="333.5" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="361.0" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="388.5" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="416.0" cy="125.0" r="4.5" style="fill:var(--muted)"/><circle cx="443.5" cy="125.0" r="4.5" style="fill:var(--ok)"/><text x="86.0" y="154.0" font-size="14" text-anchor="start" style="fill:var(--fg)">13 个小请求，模型一个 token 都没有读</text><line x1="86.0" y1="172.0" x2="416.0" y2="172.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="86.0" y1="172.0" x2="86.0" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="86.0" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="168.5" y1="172.0" x2="168.5" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="168.5" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">30</text><line x1="251.0" y1="172.0" x2="251.0" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="251.0" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">60</text><line x1="333.5" y1="172.0" x2="333.5" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="333.5" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">90</text><line x1="416.0" y1="172.0" x2="416.0" y2="177.0" style="stroke:var(--line);stroke-width:1.5"/><text x="416.0" y="192.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">120 s</text>
</svg>
<figcaption>图 9　上面每根柱子是一次模型请求：灰色是原来就有的 10,000 个，蓝色是问出来的，一次比一次厚，整根都要从头发一遍。下面每个点是程序自己发的一次小查询。</figcaption>
</figure>

134,914 个 token，换来 12 句「还没好」和 1 句「好了」。换成程序来问，也是 13 次，问的过程里模型一个 token 都不用读，只在最后读一次结果。

开了 prompt cache 会便宜很多。按 Agent Loop 那一讲查到的价目（Claude Sonnet 5.6），原来的 $10{,}000$ 个已经在 cache 里，每次重读付 0.05 倍；每次新增的 63 个写进 cache，付 1.25 倍。问 13 次折合成原价：

$$
\begin{aligned}
&0.05 \times (10{,}000 + S_{12}) \\
&\quad + 1.25 \times 63 \times 12 \\
&= 0.05 \times 134{,}158 + 945 \\
&\approx 6{,}708 + 945 = 7{,}653
\end{aligned}
$$

（第 1 次重读 $10{,}000$ 个；第 2 到第 13 次，每次重读上一次发过的全部内容，加起来是前 12 次的发送总量 $S_{12} = 124{,}158$。）只剩 7,653 个，可还是比 0 多，而且还没算模型写那 13 张便条的输出。12 次白问留下的 $12 \times 63 = 756$ 个 token，也从此一直占着上下文。

还有一个更根本的毛病：**模型没有钟。** 上面的 13 次，是假设有人替它隔开了 10 s。它自己写完一张便条，下一次醒来就是读到结果的时候，中间过了多久，它感觉不到，也没有办法自己歇 10 s。没有人替它歇着，它就会一张接一张地写。假设一来一回 3 s，125 s 里要问 $\lceil 125 \div 3 \rceil = 42$ 次。

所以规矩很简单：**等和问都交给程序，有了结果再叫模型。**

```python
def run_tool(name, args):
    if name == "run_tests":
        task = http_post("/tasks", args)      # 拿到编号
        task = wait_for(task["id"], 10)       # 等和问都在这里
        return json.dumps(task, ensure_ascii=False)
```

模型那边什么都没变：写一张 `run_tests` 的便条，读到一个结果，和查天气一样。中间等了多久、问了几次，它都不知道。

什么时候值得让模型中途看一眼？要等的东西会改变它下一步怎么做的时候。比如测试才跑到一半，已经有 50 条没过，就不必等到跑完了。这时也不要定时叫醒它，而是由程序盯着，**出现了新情况才叫**。

<details class="pause"><summary>停一下：任务换成 20 min。Claude 的 prompt cache 默认只留 5 min，等测试跑完，那 10,000 个 token 早就过期了，要按 1.25 倍重新写一遍。那让模型每 10 s 问一次，好让 cache 一直热着，划算吗？</summary>

不划算。

- 让它过期：醒来那一次重新写入，$10{,}000 \times 1.25 = 12{,}500$ 个。
- 每 10 s 问一次：20 min 是 1,200 s，问 120 次，光是重读开头就要 $120 \times 10{,}000 \times 0.05 = 60{,}000$ 个，还没算新增的部分。

真想让 cache 热着，也该由程序来做，而且 5 min 之内碰一次就够，不用 10 s 一次。比如第 4、8、12、16 min 各碰一次，加上第 20 min 醒来的那一次，一共重读 5 次，$5 \times 10{,}000 \times 0.05 = 2{,}500$ 个，比过期重写还省。Claude 的文档给的办法是把上一次的请求原样再发一遍，把 `max_tokens` 设成 0，只续 cache，不让模型写字。

</details>

## 反过来：做完了来通知

轮询 13 次，有 12 次是白问。换个方向：开任务的时候留一个地址，对方做完了，自己找上门来。这叫**回调**，网页服务里通常叫 **webhook**。

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="回调：做完之后由对方主动发来通知">
<rect x="64.0" y="6.0" width="96.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="112.0" y="27.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">你的程序</text><line x1="112.0" y1="36.0" x2="112.0" y2="296.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><rect x="324.0" y="6.0" width="96.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="372.0" y="27.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">测试服务</text><line x1="372.0" y1="36.0" x2="372.0" y2="296.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="8.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--muted)">0 s</text><line x1="117.0" y1="68.0" x2="359.0" y2="68.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M367.0 68.0 L357.9 72.1 L357.9 63.9 z" style="fill:var(--accent)"/><text x="242.0" y="60.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">POST /tasks，附上回调地址</text><line x1="367.0" y1="104.0" x2="125.0" y2="104.0" style="stroke:var(--fg);stroke-width:2.2"/><path d="M117.0 104.0 L126.1 99.9 L126.1 108.1 z" style="fill:var(--fg)"/><text x="242.0" y="96.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">202　编号 t_1</text><rect x="365.0" y="104.0" width="14.0" height="72.0" rx="3" style="fill:var(--line)"/><text x="386.0" y="145.0" font-size="14" text-anchor="start" style="fill:var(--muted)">跑测试</text><text x="8.0" y="184.0" font-size="14" text-anchor="start" style="fill:var(--muted)">125 s</text><line x1="367.0" y1="180.0" x2="125.0" y2="180.0" style="stroke:var(--ok);stroke-width:2.2"/><path d="M117.0 180.0 L126.1 175.9 L126.1 184.1 z" style="fill:var(--ok)"/><text x="242.0" y="172.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">POST /hooks：t_1 完成了</text><line x1="117.0" y1="216.0" x2="359.0" y2="216.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M367.0 216.0 L357.9 220.1 L357.9 211.9 z" style="fill:var(--accent)"/><text x="242.0" y="208.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">200　收到</text><line x1="117.0" y1="250.0" x2="359.0" y2="250.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M367.0 250.0 L357.9 254.1 L357.9 245.9 z" style="fill:var(--accent)"/><text x="242.0" y="242.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">GET /tasks/t_1，来取结果</text><line x1="367.0" y1="284.0" x2="125.0" y2="284.0" style="stroke:var(--ok);stroke-width:2.2"/><path d="M117.0 284.0 L126.1 279.9 L126.1 288.1 z" style="fill:var(--ok)"/><text x="242.0" y="276.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">200　completed，结果</text>
</svg>
<figcaption>图 10　绿色箭头反过来了：这一次是测试服务主动找你的程序。</figcaption>
</figure>

开任务时多带一个字段：

```text
POST /tasks
{"command": "pytest", "callback": "https://agent.example.com/hooks"}
```

第 125 s，测试服务往这个地址发一个请求（编号和签名是示意）：

```text
POST /hooks
webhook-id: msg_7f3a
webhook-timestamp: 1798452125
webhook-signature: v1,K5oZfzN9…

{"type": "task.completed", "data": {"id": "t_1"}}
```

不用白问，也几乎不晚。这三个请求头的名字来自一份公开的约定 Standard Webhooks，OpenAI 发通知用的就是它：`webhook-id` 是这条通知的编号，另外两个用来核对「真的是对方发的，不是别人冒充」。

正文里只有任务编号，没有测试结果。收到以后，还要拿编号去取一次。这样做，就算有人伪造了一条通知，最多是骗你多问一次，骗不进来一份假结果。

它有一个前提：**你得有一个对方找得到的地址。** 跑在服务器上的程序有，跑在你自己电脑上的通常没有，外面的请求进不来。所以桌面上的 Agent 往往还是轮询。

### 通知会丢，也会来两遍

第 125 s 那一刻，如果你的程序正好在重启，通知就没人接。还有一种更常见的情形：

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="回执丢了，同一条通知又来一遍">
<rect x="64.0" y="6.0" width="96.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="112.0" y="27.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">你的程序</text><line x1="112.0" y1="36.0" x2="112.0" y2="256.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><rect x="324.0" y="6.0" width="96.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="372.0" y="27.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">测试服务</text><line x1="372.0" y1="36.0" x2="372.0" y2="256.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="8.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--muted)">125 s</text><line x1="367.0" y1="68.0" x2="125.0" y2="68.0" style="stroke:var(--ok);stroke-width:2.2"/><path d="M117.0 68.0 L126.1 63.9 L126.1 72.1 z" style="fill:var(--ok)"/><text x="242.0" y="60.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">t_1 完成了</text><text x="102.0" y="98.0" font-size="14" text-anchor="end" style="fill:var(--accent)">交给模型</text><line x1="117.0" y1="116.0" x2="236.0" y2="116.0" style="stroke:var(--accent);stroke-width:2.2"/><line x1="242.0" y1="110.0" x2="254.0" y2="122.0" style="stroke:var(--warn);stroke-width:2.6"/><line x1="242.0" y1="122.0" x2="254.0" y2="110.0" style="stroke:var(--warn);stroke-width:2.6"/><text x="168.0" y="108.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">200　收到</text><text x="262.0" y="121.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">丢在路上</text><text x="384.0" y="150.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">没回音，</text><text x="384.0" y="168.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">再发一次</text><text x="8.0" y="194.0" font-size="14" text-anchor="start" style="fill:var(--muted)">130 s</text><line x1="367.0" y1="190.0" x2="125.0" y2="190.0" style="stroke:var(--ok);stroke-width:2.2"/><path d="M117.0 190.0 L126.1 185.9 L126.1 194.1 z" style="fill:var(--ok)"/><text x="242.0" y="182.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">t_1 完成了（同一条）</text><text x="102.0" y="220.0" font-size="14" text-anchor="end" style="fill:var(--accent)">办过，不交</text><line x1="117.0" y1="240.0" x2="359.0" y2="240.0" style="stroke:var(--accent);stroke-width:2.2"/><path d="M367.0 240.0 L357.9 244.1 L357.9 235.9 z" style="fill:var(--accent)"/><text x="242.0" y="232.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">200　收到</text>
</svg>
<figcaption>图 11　第一次的「收到」丢在路上，测试服务分不清你收到没有，只好再发。第二次认出编号办过，不再交给模型，但照样回「收到」。</figcaption>
</figure>

测试服务没等到「收到」，它的处境和开头的你一模一样：分不清是通知没送到，还是送到了、回信丢了。它只能选一边，选的是**宁可多发，不可漏发**。OpenAI 的文档写得很具体：几秒之内没有收到 `2xx` 的响应，就会重发，间隔越来越长，最多持续 72 h；少数情况下，同一个事件也可能送来两份。

如果没有准备，Agent 就会被叫醒两次。第二次它又看到「2 条没通过」，又去修一遍，又提交一次。

办法是**记住办过哪些，再来就不办**。一个任务只会完成一次，所以拿任务编号来认就行：

```python
handled = set()                               # 已经交给模型的任务编号
inbox = []                                    # 等着交给模型的结果

def deliver(tid):                             # 不管从哪条路得知，都走这里
    task = http_get(f"/tasks/{tid}")          # 拿编号去取结果
    if task["status"] in DONE and tid not in handled:
        handled.add(tid)                      # 先记下来，再交
        inbox.append(task)

def on_webhook(headers, body):                # 对方发来通知
    tid = body["data"]["id"]
    threading.Thread(target=deliver, args=(tid,)).start()    # 另开一条线去取
    return 200                                # 马上回「收到」
```

`deliver` 把结果交出去之前，先看两眼：**真的做完了吗**（`DONE` 是前面写过的那三个终点），**以前交过吗**。把同一条通知喂进去两遍，`inbox` 里只有一份结果；测试还在跑的时候喂一条伪造的「t_1 完成了」，取回来的状态是 `working`，什么也不交。

`on_webhook` 那边什么都不等，马上回 200。取结果要花一点时间，让对方等久了，它会以为你没收到，又发一遍。重复的通知也一样回 200。

（代码里省了两件事，正式用的时候要补上：核对签名；几条线同时进来时，「看一眼有没有交过」和「记下来」中间不能被别的线插队。另外，不同种类的事件可能说的是同一个编号，那时改用 `webhook-id` 来认。）

那丢了的呢？对方重发也有放弃的时候。所以再配一个**慢轮询兜底**：每 60 s 自己也调一次 `deliver`，直到交出去为止。没做完，它什么也不交；和通知撞在一起也不怕，同一个编号只交一次。

算算兜底值多少。故意往坏里设：通知有 $\frac{1}{10}$ 的可能丢掉，而且对方不重发（示意）。

- 没丢：第 125 s 得知，晚 0 s。这之前在第 60、120 s 各问过一次，共 2 次。
- 丢了：要等到第 180 s 那次才问到，晚 55 s，共 3 次。

按 0.9 和 0.1 平均：

$$
\begin{aligned}
\text{平均问} &= 0.9 \times 2 + 0.1 \times 3 = 2.1\ \text{次} \\
\text{平均晚} &= 0.9 \times 0 + 0.1 \times 55 = 5.5\ \text{s}
\end{aligned}
$$

和每 10 s 问一次（13 次，晚 5 s）比，晚得差不多，次数不到六分之一。（收到通知以后去取结果的那一次没有算进来；算上它，两种情形都是 3 次，也还不到四分之一。）通知负责快，慢轮询负责不漏。

还剩一个窄缝：编号刚记进 `handled`，结果还没交给模型，你的程序自己断电了。这属于「自己这边断了」，也留给《Agent 跑到一半断电了》。

<details class="pause"><summary>停一下：只有通知，没有兜底，1,000 个任务里大约有多少个永远等不到结果？有了兜底呢？</summary>

没有兜底：大约 $1{,}000 \times 0.1 = 100$ 个。它们早就做完了，可是没人知道，Agent 会一直等下去。

有兜底：0 个。那 100 个会在下一次慢轮询时被发现，最多晚 60 s。

</details>

## 等的时候，干点别的

测试要跑 125 s，这期间模型闲着。假设用户还让它改安装文档，要 80 s（示意）：

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="先等测试再改文档要 205 s，边等边改只要 125 s">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">先等完，再改</text><rect x="62.0" y="30.0" width="243.8" height="24.0" rx="3" style="fill:var(--line)"/><text x="183.9" y="47.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">测试 125 s</text><rect x="305.8" y="30.0" width="156.0" height="24.0" rx="3" style="fill:var(--accent)"/><text x="383.8" y="72.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">改文档 80 s</text><text x="8.0" y="104.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">边等边改</text><rect x="62.0" y="114.0" width="243.8" height="24.0" rx="3" style="fill:var(--line)"/><text x="183.9" y="131.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">测试 125 s</text><rect x="62.0" y="144.0" width="156.0" height="24.0" rx="3" style="fill:var(--accent)"/><text x="226.0" y="161.0" font-size="14" text-anchor="start" style="fill:var(--accent)">改文档 80 s</text><line x1="305.8" y1="108.0" x2="305.8" y2="182.0" style="stroke:var(--ok);stroke-width:1.6;stroke-dasharray:4 4"/><line x1="461.8" y1="24.0" x2="461.8" y2="182.0" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 4"/><line x1="62.0" y1="182.0" x2="461.8" y2="182.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="62.0" y1="182.0" x2="62.0" y2="187.0" style="stroke:var(--line);stroke-width:1.5"/><text x="62.0" y="202.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="218.0" y1="182.0" x2="218.0" y2="187.0" style="stroke:var(--line);stroke-width:1.5"/><text x="218.0" y="202.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">80</text><line x1="305.8" y1="182.0" x2="305.8" y2="187.0" style="stroke:var(--line);stroke-width:1.5"/><text x="305.8" y="202.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">125</text><line x1="461.8" y1="182.0" x2="461.8" y2="187.0" style="stroke:var(--line);stroke-width:1.5"/><text x="461.8" y="202.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">205 s</text>
</svg>
<figcaption>图 12　灰条是测试，蓝条是模型在改文档。下半图里两条叠在同一段时间里，省下的正好是蓝条的长度。</figcaption>
</figure>

先等完再改，是 $125 + 80 = 205$ s；边等边改，是两者里长的那个，125 s，省下 80 s。前提是两件事**互不影响**：改安装文档可以，改正在被测的代码不行，那样测出来的是改到一半的样子。

要做到边等边改，得先解决一个格式问题。Agent Loop 那一讲说过，API 要求每张便条后面**紧跟着**它的结果。测试还没跑完，结果还没有，模型就动不了。

办法是分两次交。先马上交一个「已经开始了」，让模型接着干活；等真的有了结果，再补一次：

<figure class="fig">
<svg viewBox="0 0 480 314" role="img" aria-label="消息数组里，同一张便条先有一个已开始的结果，后来又补上真正的结果">
<text x="48.0" y="28.0" font-size="14" text-anchor="end" style="fill:var(--muted)">用户</text><rect x="58.0" y="8.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="70.0" y="27.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">跑一遍测试，顺便改安装文档</text><text x="48.0" y="62.0" font-size="14" text-anchor="end" style="fill:var(--muted)">模型</text><rect x="58.0" y="42.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="70.0" y="61.5" font-size="14.5" text-anchor="start" style="fill:var(--accent)">便条 A：run_tests</text><text x="48.0" y="96.0" font-size="14" text-anchor="end" style="fill:var(--muted)">程序</text><rect x="58.0" y="76.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><text x="70.0" y="95.5" font-size="14.5" text-anchor="start" style="fill:var(--warn)">A 的结果：已开始，编号 t_1</text><text x="48.0" y="130.0" font-size="14" text-anchor="end" style="fill:var(--muted)">模型</text><rect x="58.0" y="110.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="70.0" y="129.5" font-size="14.5" text-anchor="start" style="fill:var(--accent)">便条 B：改文档</text><text x="48.0" y="164.0" font-size="14" text-anchor="end" style="fill:var(--muted)">程序</text><rect x="58.0" y="144.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="70.0" y="163.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">B 的结果：改好了</text><text x="48.0" y="198.0" font-size="14" text-anchor="end" style="fill:var(--muted)">模型</text><rect x="58.0" y="178.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="70.0" y="197.5" font-size="14.5" text-anchor="start" style="fill:var(--accent)">便条 C：wait，我没别的事了</text><text x="48.0" y="232.0" font-size="14" text-anchor="end" style="fill:var(--muted)">程序</text><rect x="58.0" y="212.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="70.0" y="231.5" font-size="14.5" text-anchor="start" style="fill:var(--fg)">C 的结果：有结果了</text><text x="48.0" y="262.0" font-size="14" text-anchor="end" style="fill:var(--muted)"></text><rect x="58.0" y="242.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="70.0" y="261.5" font-size="14.5" text-anchor="start" style="fill:var(--ok)">A 的结果：226 条过，2 条没过</text><text x="48.0" y="296.0" font-size="14" text-anchor="end" style="fill:var(--muted)">模型</text><rect x="58.0" y="276.0" width="292.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="70.0" y="295.5" font-size="14.5" text-anchor="start" style="fill:var(--accent)">回答用户</text><line x1="352.0" y1="56.0" x2="372.0" y2="56.0" style="stroke:var(--warn);stroke-width:1.8"/><line x1="372.0" y1="56.0" x2="372.0" y2="90.0" style="stroke:var(--warn);stroke-width:1.8"/><line x1="372.0" y1="90.0" x2="361.0" y2="90.0" style="stroke:var(--warn);stroke-width:1.8"/><path d="M353.0 90.0 L362.1 85.9 L362.1 94.1 z" style="fill:var(--warn)"/><text x="378.0" y="78.0" font-size="14" text-anchor="start" style="fill:var(--warn)">马上回</text><line x1="352.0" y1="56.0" x2="440.0" y2="56.0" style="stroke:var(--ok);stroke-width:1.8"/><line x1="440.0" y1="56.0" x2="440.0" y2="256.0" style="stroke:var(--ok);stroke-width:1.8"/><line x1="440.0" y1="256.0" x2="361.0" y2="256.0" style="stroke:var(--ok);stroke-width:1.8"/><path d="M353.0 256.0 L362.1 251.9 L362.1 260.1 z" style="fill:var(--ok)"/><text x="446.0" y="163.0" font-size="14" text-anchor="start" style="fill:var(--ok)">后补</text>
</svg>
<figcaption>图 13　从上到下是消息数组。便条 A 有两个结果：橙色的马上回，绿色的等测试跑完再补。</figcaption>
</figure>

Claude 的 API 已经把它做成了正式功能，文档里叫 async tools（2026-12-28 查）。第一次交的结果带上 `"status": "running"`：

```json
{"role": "user", "content": [
  {"type": "tool_result", "tool_use_id": "toolu_A", "status": "running",
   "content": "已开始，编号 t_1，测试还在跑。"}
]}
```

125 s 以后，用**同一个** `tool_use_id` 再交一次，这回是真的结果：

```json
{"role": "user", "content": [
  {"type": "tool_result", "tool_use_id": "toolu_C", "content": "有结果了。"},
  {"type": "tool_result", "tool_use_id": "toolu_A",
   "content": "t_1：226 条通过，2 条没通过：test_login、test_refund"}
]}
```

第 2 段里的 `toolu_C` 是什么？文档改完了，测试还没好，模型没别的事可做。前面说过它没有钟，不会自己等。所以这个功能要求在工具清单里多放一个 `{"type": "wait_20261101", "name": "wait"}`。模型写一张 `wait` 的便条，意思是「我没事了，有消息叫我」。程序把这张便条**压着不答**，直到有了结果，再把两个答案一起交回去。等的动作还是程序在做。

没有这个功能的 API 也能做：把「已开始，编号 t_1」当作普通结果交回去，跑完以后，再把「t_1 跑完了：……」作为一条新的用户消息发进去。

<details class="pause"><summary>停一下：安装文档要改 200 s，比测试还长。一共要多久？测试的结果在第 125 s 到了，这时模型正在写字，怎么交给它？</summary>

一共 200 s，两者里长的那个；先等完再改要 $125 + 200 = 325$ s，省下的是短的那段，125 s。

模型正在写的时候插不进去，程序先把结果留着。等这次回复写完，下一次请求里本来就要交改文档的结果，把测试的结果放进同一条消息，一起交。

</details>

## 取消：只是提出请求

跑到第 42 s，用户说：「别跑了。」

直接不理它、不再去问，是没有用的，测试服务照样会跑完。得发一个请求过去：`POST /tasks/t_1/cancel`。服务那一边是这样写的：

```python
def work(tid, files):                         # 25 个测试文件，一个 5 s
    for i, file in enumerate(files):
        if tasks[tid].get("cancel"):          # 每跑一个之前，看一眼旗子
            tasks[tid] = {"id": tid, "status": "cancelled",
                          "message": f"跑完了 {i}/{len(files)} 个文件"}
            return
        run_file(file)
    tasks[tid] = {"id": tid, "status": "completed"}

def cancel(tid):                              # 有人要取消
    tasks[tid]["cancel"] = True               # 只是插一面旗子
```

`cancel` 只是在那一格里插一面旗子。真正停下来，要等 `work` 自己看见。它一个文件一个文件地跑，每跑一个之前看一眼：

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="两个时刻发出取消，一个停在第 45 s，一个照样跑完">
<text x="24.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 42 s 要求取消</text><rect x="25.0" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="42.2" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="59.5" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="76.8" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="94.0" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="111.2" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="128.5" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="145.8" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="163.0" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="180.2" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="197.5" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="214.8" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="232.0" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="249.2" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="266.5" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="283.8" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="301.0" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="318.2" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="335.5" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="352.8" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="370.0" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="387.2" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="404.5" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="421.8" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><rect x="439.0" y="46.0" width="15.2" height="22.0" rx="2" style="fill:var(--line);opacity:0.55"/><line x1="168.9" y1="26.0" x2="168.9" y2="36.0" style="stroke:var(--warn);stroke-width:2.4"/><path d="M168.9 44.0 L164.8 34.9 L173.0 34.9 z" style="fill:var(--warn)"/><text x="187.2" y="86.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">第 45 s 停下：cancelled，跑完了 9/25</text><line x1="179.2" y1="44.0" x2="179.2" y2="80.0" style="stroke:var(--warn);stroke-width:1.6"/><text x="24.0" y="122.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 124 s 要求取消</text><rect x="25.0" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="42.2" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="59.5" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="76.8" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="94.0" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="111.2" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="128.5" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="145.8" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="163.0" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="180.2" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="197.5" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="214.8" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="232.0" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="249.2" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="266.5" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="283.8" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="301.0" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="318.2" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="335.5" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="352.8" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="370.0" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="387.2" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="404.5" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="421.8" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><rect x="439.0" y="148.0" width="15.2" height="22.0" rx="2" style="fill:var(--ok)"/><line x1="451.8" y1="128.0" x2="451.8" y2="138.0" style="stroke:var(--warn);stroke-width:2.4"/><path d="M451.8 146.0 L447.7 136.9 L455.9 136.9 z" style="fill:var(--warn)"/><text x="455.2" y="190.0" font-size="14.5" text-anchor="end" style="fill:var(--ok)">第 125 s 跑完：completed</text><line x1="24.0" y1="200.0" x2="455.2" y2="200.0" style="stroke:var(--line);stroke-width:1.5"/><line x1="24.0" y1="200.0" x2="24.0" y2="205.0" style="stroke:var(--line);stroke-width:1.5"/><text x="24.0" y="220.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="110.2" y1="200.0" x2="110.2" y2="205.0" style="stroke:var(--line);stroke-width:1.5"/><text x="110.2" y="220.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">25</text><line x1="196.5" y1="200.0" x2="196.5" y2="205.0" style="stroke:var(--line);stroke-width:1.5"/><text x="196.5" y="220.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">50</text><line x1="282.8" y1="200.0" x2="282.8" y2="205.0" style="stroke:var(--line);stroke-width:1.5"/><text x="282.8" y="220.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">75</text><line x1="369.0" y1="200.0" x2="369.0" y2="205.0" style="stroke:var(--line);stroke-width:1.5"/><text x="369.0" y="220.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">100</text><line x1="455.2" y1="200.0" x2="455.2" y2="205.0" style="stroke:var(--line);stroke-width:1.5"/><text x="455.2" y="220.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">125 s</text>
</svg>
<figcaption>图 14　一格是一个测试文件，绿色是跑完的，橙色箭头是取消送到的时刻。它只在两格之间看一眼有没有人要取消。</figcaption>
</figure>

第 42 s 要求取消时，第 9 个文件跑到一半（它从第 40 s 开始）。跑完这个文件是第 45 s，看见旗子，停下。问回来的是：

```json
{"id": "t_1", "status": "cancelled", "message": "跑完了 9/25 个文件"}
```

第二种情形，第 124 s 才要求取消。最后一个文件从第 120 s 就开始了，跑完是第 125 s，后面没有文件，也就没有再看旗子的机会。结果是 `completed`，测试完整地跑完了。

所以取消之后，要记住三件事：

- **它是请求，不是命令。** 对方答应了「收到」，不等于已经停了。停得多快，看它隔多久看一眼。
- **最后的状态，以问回来的为准。** 不要自己先记成「已取消」。它可能还在 `working`，也可能已经 `completed`。
- **取消不是撤销。** 那 9 个文件往测试数据库里写过的东西，还留在那里。

真实的服务也这么写。MCP 的规范说，server 只保证确认收到取消，不保证停下来，任务最后完全可能是 `completed`。Claude 的批处理接口收到取消后，先进入一个叫 `canceling` 的状态，已经在跑的请求可能照样跑完。

## 对上真实产品里的名字

现在可以看懂真实的接口了。名字各不相同，做的都是同样几件事（2026-12-28 查的文档）：

| | MCP 的 Tasks 扩展 | OpenAI 的后台模式 |
| --- | --- | --- |
| <span style="white-space:nowrap">开任务</span> | 照常 `tools/call` | 请求里加 `"background": true` |
| <span style="white-space:nowrap">编号</span> | `taskId` | `id` |
| <span style="white-space:nowrap">去问</span> | `tasks/get` | <code>GET /v1/<wbr>responses/<wbr>{id}</code> |
| <span style="white-space:nowrap">还没完</span> | `working` <code>input_<wbr>required</code> | `queued` `in_progress` |
| <span style="white-space:nowrap">终点</span> | `completed` `failed` `cancelled` | 同左，另有 `incomplete` |
| <span style="white-space:nowrap">通知</span> | `notifications/tasks` | webhook，<code>response.<wbr>completed</code> 等 |
| <span style="white-space:nowrap">取消</span> | `tasks/cancel` | <code>POST /v1/<wbr>responses/<wbr>{id}/cancel</code> |

**MCP** 那一讲里，`tools/call` 的结果开头有一个 `resultType`：办完了是 `"complete"`，缺用户的信息是 `"input_required"`。双方都支持 Tasks 扩展时，还多一种 `"task"`。同样是我们的例子，server 会先回这样一条：

```json
{
  "jsonrpc": "2.0", "id": 3,
  "result": {
    "resultType": "task",
    "taskId": "t_1", "status": "working",
    "createdAt": "2026-12-28T10:00:00Z",
    "lastUpdatedAt": "2026-12-28T10:00:00Z",
    "ttlMs": 3600000, "pollIntervalMs": 10000
  }
}
```

`pollIntervalMs` 是建议的间隔，这里是 10 s。`ttlMs` 是这个任务从创建起保留多久，这里是 1 h，过了时间，server 可以把结果扔掉。要不要变成任务，由 server 一次一次决定：同一个工具，小项目直接给结果，大项目给编号。前提是 client 在请求里说过自己支持这个扩展，没说过的，server 不许回编号。它目前是扩展，不在核心规范里，不是每个应用都支持。

**OpenAI 的后台模式**是给模型请求本身用的：一个要想很久的回答，也可以先拿编号。

**Claude Code** 跑命令时，默认最多等 2 min，我们这 125 s 的测试正好超出一点。到点以后，它可以把命令挪到后台，交给模型一个任务编号和输出文件的位置；模型也可以一开始就写明 `run_in_background`，拿了编号先去干别的，跑完再收到一条通知。另有一个 `Monitor` 工具，在后台跑一小段脚本，脚本每输出一行，就交给模型一行。脚本只在有新情况时输出，就是前面说的「出现了新情况才叫」。

## 实验里讲了什么

0. **直接等**：拖测试的时长、网关的时限和发送的次数，看断在哪里，跑了几份，拿到几份；再切到「先拿编号」对照。
1. **亲手当一回客户端**：页面里有一个真的在跑的测试服务，时间快 10 倍。自己开任务、来问、回答它的问题、取消，看每次收到什么。
2. **四种问法**：每 10 s、每 60 s、间隔翻倍、等通知，拖任务的时长，数次数，看晚多久。
3. **最划算的间隔**：图 7 的交互版。每个点都由 2,000 个长短不一的任务真的问出来，再和公式对照，看公式什么时候不准。
4. **谁去问**：同一个任务，模型来问和程序来问各要读多少 token，可以开 prompt cache，也可以试试「没有钟」。
5. **通知会丢，也会来两遍**：20,000 个任务，调丢失和重复的概率，把去重和兜底分别关掉，看少了谁会出什么事。

## 和前后两讲的关系

上一讲《流式输出》解决的是「一边做一边看」：连接一直开着，做出一点就送来一点。这一讲解决的是连接留不住的情形：先把编号拿到手，断了也不怕。两者可以一起用：编号管结果不丢，流管进度好看。

下一讲《实时语音对话》把时间尺度反过来：这里一等就是几分钟，那里一来一回要按几百 ms 来计较。

等待还有另外两种麻烦，留在后面讲。对方失败了要不要重试、等多久再试，在《多模型网关与多 Agent 编排》；等到一半，自己这边断电了怎么接着跑，在《Agent 跑到一半断电了》。

## 延伸阅读

- MCP，[Tasks](https://modelcontextprotocol.io/extensions/tasks/overview)（为什么不一直等、五种状态）与 [SEP-2663](https://modelcontextprotocol.io/seps/2663-tasks-extension)（字段、轮询间隔、取消的完整规定）。
- Anthropic，[Async tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/async-tools) 与 [Make tool calls async](https://platform.claude.com/docs/en/agents-and-tools/tool-use/make-tool-calls-async)（先交「还在跑」，后补结果；`wait` 工具）。
- OpenAI，[Background mode](https://developers.openai.com/api/docs/guides/background) 与 [Webhooks](https://developers.openai.com/api/docs/guides/webhooks)（重发 72 h、按编号去重）。
- [Standard Webhooks](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md)。通知该带哪些头、怎么签名、怎么重发的公开约定。
- Claude Code，[Tools reference](https://code.claude.com/docs/en/tools-reference)（命令的时限、后台命令、Monitor）。
- 三个默认时限：nginx 的 [proxy_read_timeout](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_read_timeout)、AWS 的 [Application Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/application-load-balancers.html)、Cloudflare 的 [Error 524](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/)。
