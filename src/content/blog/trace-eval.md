---
title: "Trace 与 Eval：怎么知道 Agent 做对了"
description: "Agent 跑完只留下一句回答，中间发生了什么全看不见。用「北京和上海现在哪个更热」的一次运行从头走到尾：把 11 个 span 连成树、摆成甘特图，算清 6 s 和不到半美分的钱各花在哪；再给同一条记录判三遍分，看结果、看轨迹、看单步；算出 LLM 裁判的偏心换个顺序能救回多少；最后用 30 道题做回归，把 McNemar 检验的 p 值一步步手算出来。七个实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Agent", "Trace", "Eval", "LLM-as-judge", "回归测试", "Guardrails"]
lab: /labs/trace-eval/
series: ai-mastery
order: 130
---

<!-- 本文由 labs-src/trace-eval/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

一个 Agent 跑完，你手里通常只有最后那句回答。中间调了几次模型、哪个工具出过错、时间和钱花在哪一步，全看不见。

- **trace** 把这次运行的每一步记下来，按「谁在谁里面」连成一棵树。
- **eval** 在这棵树上打分：最后的回答对不对，走的路对不对，每一步做得对不对。

有了这两样，改一句 prompt、换一个模型之后，你才知道是改好了还是改坏了。

整讲用同一个问题：**「北京和上海现在哪个更热？再给一句穿衣建议，一共不超过 60 字。」** 工具是前面用过的 `get_weather(city)`，另外多给一个 `search_web(query)`。前半讲把一次运行记下来，算清楚时间和钱，图里蓝色是模型，绿色是工具，橙色是出错。后半讲给它判分，绿色改作「通过」，橙色是「没过」。

运行的耗时是示例：模型每次调用，先花 600 ms 读输入，再按每秒 70 个 token 往外写。token 数是真数的，数法和 Agent Loop 那一讲一样。

## 只看回答，看不见什么

用户等了一会儿，看到：

> 上海更热：上海 24 ℃，北京 19 ℃，高 5 ℃。北京在下小雨，出门带伞，加一件薄外套；上海多云，穿长袖就够了。

回答没有问题。可是这一会儿有 6 s。为什么要这么久？是模型慢，还是天气接口慢？回答里没有。

去翻 Agent Loop 那一讲的消息数组 `messages`，能看到一点：上海查了两次，第一次的结果是一条超时。但数组只记了说过什么，没有记时间。每一步从几时到几时、用了多少 token，还是不知道。

要回答「为什么慢、贵在哪、哪一步错了」，得在程序运行的时候就把这些记下来。

## 第一步：把一件事记成一个 span

记录的最小单位叫 **span**：一件有开头、有结尾的事。调一次模型是一个 span，查一次天气也是一个 span。

拿这次运行里的第一次模型调用来看。时间从用户按下回车开始算，那一刻是 0，单位 ms：

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="一次模型调用记成一个 span：开始、结束、耗时和它带的信息">
<line x1="40.0" y1="40.0" x2="440.0" y2="40.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="40.0" y1="36.0" x2="40.0" y2="44.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="40.0" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="173.3" y1="36.0" x2="173.3" y2="44.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="173.3" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">500</text><line x1="306.7" y1="36.0" x2="306.7" y2="44.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="306.7" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1,000</text><line x1="440.0" y1="36.0" x2="440.0" y2="44.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="440.0" y="28.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1,500 ms</text><rect x="42.7" y="56.0" width="320.0" height="34.0" rx="5" style="fill:var(--accent)"/><text x="202.7" y="79.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--bg)">chat</text><path d="M42.7 97.0 V104.0 H362.7 V97.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="202.7" y="124.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">耗时 1,200 ms</text><text x="40.7" y="124.0" font-size="15" text-anchor="start" style="fill:var(--muted)">开始 10</text><text x="362.7" y="124.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">结束 1,210</text><rect x="40.0" y="142.0" width="400.0" height="62.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="54.0" y="167.0" font-size="15" text-anchor="start" style="fill:var(--fg)">编号 3</text><text x="134.0" y="167.0" font-size="15" text-anchor="start" style="fill:var(--fg)">父 span 2</text><text x="240.0" y="167.0" font-size="15" text-anchor="start" style="fill:var(--fg)">名字 chat</text><text x="350.0" y="167.0" font-size="15" text-anchor="start" style="fill:var(--fg)">状态 正常</text><text x="54.0" y="191.0" font-size="15" text-anchor="start" style="fill:var(--fg)">输入 279 token</text><text x="240.0" y="191.0" font-size="15" text-anchor="start" style="fill:var(--fg)">输出 42 token</text>
</svg>
<figcaption>图 1　一个 span。蓝条是这件事占的时间，下面的方框是跟着它记下来的信息。</figcaption>
</figure>

它从第 10 ms 开始，到第 1,210 ms 结束，所以耗时是 $1{,}210 - 10 = 1{,}200$ ms。（按开头的示例速度，写 42 个 token 要 $600 + 42 / 70 \times 1{,}000 = 1{,}200$ ms，对得上。）除了时间，还记下几样东西：自己的编号、名字、状态（有没有出错），读了多少 token、写了多少 token。「父 span」下一步解释。

写成代码不长：

```python
import time
from contextlib import contextmanager

spans, open_spans = [], []    # 全部的 span；已经开始、还没结束的 span

@contextmanager
def span(name):
    s = {"id": len(spans) + 1, "name": name, "start": time.time(),
         "parent": open_spans[-1]["id"] if open_spans else None}
    spans.append(s)
    open_spans.append(s)
    try:
        yield s                   # 到这里停下，去做 with 里面的事
    finally:
        s["end"] = time.time()    # 做完了回到这里，中途报错也一样
        open_spans.pop()
```

用的时候写 `with span("chat") as s:`，把要记的事情缩进在下面。进去时，它建一条记录，写上编号、名字和开始时间；做完出来时，写上结束时间。`finally` 保证了哪怕中间报错，结束时间也会写上，这条记录不会丢。

`open_spans` 是「已经开始、还没结束」的 span。它的最后一个，就是程序此刻正在做的事。新开的 span 把它记作 `parent`，也就是父 span：我是在它里面发生的。

## 第二步：套进循环，就长成一棵树

把 Agent Loop 那一讲的循环拿来，在五个地方套上 `with span(...)`，循环怎么转一点没改（`client`、`TOOLS`、`messages`、`run_tool` 都是那一讲准备好的）：

```python
with span("invoke_agent"):
    while True:
        with span("turn"):
            with span("chat") as s:
                out = client.messages.create(
                    model="claude-sonnet-5-6", max_tokens=1024,
                    tools=TOOLS, messages=messages)
                s["input_tokens"] = out.usage.input_tokens
                s["output_tokens"] = out.usage.output_tokens
            messages.append({"role": "assistant", "content": out.content})
            if out.stop_reason != "tool_use":
                break
            results = []
            for block in out.content:
                if block.type == "tool_use":
                    with span(block.name) as s:
                        s["input"] = block.input
                        s["output"] = run_tool(block.name, block.input)
                        s["error"] = json.loads(s["output"]).get("error")
                    results.append({"type": "tool_result",
                                    "tool_use_id": block.id, "content": s["output"]})
            messages.append({"role": "user", "content": results})
    with span("output_check") as s:
        s["output"] = check(out.content[-1].text)
```

五个地方是：整个任务、每一圈、每次调模型、每次执行工具，最后还有一个 `output_check`。`output_check` 是程序对回答做的一道检查：不超过 60 字，两个气温和工具返回的一致。工具那一处还多记了一行 `error`：返回的内容里有 `error`，就抄进 span，没有就是空的。图 1 里的「状态」看的就是它：空的算正常，不空就是出错，下面图里画成橙色。

跑一遍，得到 11 个 span。每个 span 都记着自己的 `parent`，照着连线，就是一棵树：

<figure class="fig">
<svg viewBox="0 0 480 318" role="img" aria-label="一次运行的 11 个 span 按父子关系连成的树">
<path d="M22 32 V48 H50" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M62 60 V76 H90" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M62 60 V104 H90" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M62 60 V132 H90" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M22 32 V160 H50" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M62 172 V188 H90" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M62 172 V216 H90" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M22 32 V244 H50" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M62 256 V272 H90" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M22 32 V300 H50" style="stroke:var(--line);stroke-width:1.8;fill:none"/><circle cx="22" cy="20" r="11.5" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="22.0" y="25.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><text x="42.0" y="25.5" font-size="16" text-anchor="start" style="fill:var(--fg)">invoke_agent</text><text x="470.0" y="25.0" font-size="14" text-anchor="end" style="fill:var(--muted)">没有 parent</text><circle cx="62" cy="48" r="11.5" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="62.0" y="53.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><text x="82.0" y="53.5" font-size="16" text-anchor="start" style="fill:var(--fg)">第 1 圈</text><text x="470.0" y="53.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 1</text><circle cx="102.0" cy="76.0" r="12" style="fill:var(--accent)"/><text x="102.0" y="81.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">3</text><text x="122.0" y="81.5" font-size="16" text-anchor="start" style="fill:var(--accent)">chat</text><text x="470.0" y="81.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 2</text><circle cx="102.0" cy="104.0" r="12" style="fill:var(--ok)"/><text x="102.0" y="109.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">4</text><text x="122.0" y="109.5" font-size="16" text-anchor="start" style="fill:var(--ok)">get_weather 北京</text><text x="470.0" y="109.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 2</text><circle cx="102.0" cy="132.0" r="12" style="fill:var(--warn)"/><text x="102.0" y="137.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">5</text><text x="122.0" y="137.5" font-size="16" text-anchor="start" style="fill:var(--warn)">get_weather 上海（超时）</text><text x="470.0" y="137.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 2</text><circle cx="62" cy="160" r="11.5" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="62.0" y="165.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg)">6</text><text x="82.0" y="165.5" font-size="16" text-anchor="start" style="fill:var(--fg)">第 2 圈</text><text x="470.0" y="165.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 1</text><circle cx="102.0" cy="188.0" r="12" style="fill:var(--accent)"/><text x="102.0" y="193.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">7</text><text x="122.0" y="193.5" font-size="16" text-anchor="start" style="fill:var(--accent)">chat</text><text x="470.0" y="193.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 6</text><circle cx="102.0" cy="216.0" r="12" style="fill:var(--ok)"/><text x="102.0" y="221.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">8</text><text x="122.0" y="221.5" font-size="16" text-anchor="start" style="fill:var(--ok)">get_weather 上海</text><text x="470.0" y="221.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 6</text><circle cx="62" cy="244" r="11.5" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><text x="62.0" y="249.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg)">9</text><text x="82.0" y="249.5" font-size="16" text-anchor="start" style="fill:var(--fg)">第 3 圈</text><text x="470.0" y="249.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 1</text><circle cx="102.0" cy="272.0" r="12" style="fill:var(--accent)"/><text x="102.0" y="277.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">10</text><text x="122.0" y="277.5" font-size="16" text-anchor="start" style="fill:var(--accent)">chat</text><text x="470.0" y="277.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 9</text><circle cx="62.0" cy="300.0" r="12" style="fill:var(--muted)"/><text x="62.0" y="305.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">11</text><text x="82.0" y="305.5" font-size="16" text-anchor="start" style="fill:var(--fg)">output_check</text><text x="470.0" y="305.0" font-size="14" text-anchor="end" style="fill:var(--muted)">parent = 1</text>
</svg>
<figcaption>图 2　11 个 span 连成一棵树。空心圆是「容器」（整个任务、每一圈），实心圆是真正在做的事：蓝色调模型，绿色调工具，橙色是出错的那次，灰色是检查。</figcaption>
</figure>

看编号 4，它的 `parent` 是 2。查北京开始的时候，`chat`（编号 3）已经结束了，还没结束的是「第 1 圈」（编号 2）和整个任务（编号 1），最后一个是 2，所以它挂在 2 下面。

顺着树从上往下读，这次运行就清楚了：

1. **第 1 圈**：模型一次写了两张便条，查北京、查上海。程序同时去查，北京查到了，上海超时。
2. **第 2 圈**：超时的那条被当作结果填回去：「天气接口 2 s 内没有响应……请稍后重试」。模型读到它，又写了一张查上海的便条，这回查到了。
3. **第 3 圈**：两个气温都有了，模型写出回答。
4. 程序检查回答，通过。

这一整套记录就叫一条 **trace**。

## 第三步：按时间摆开

树说清了「谁在谁里面」，没有说清「谁和谁同时」。把每个 span 按开始和结束时间画成一根横条，就是**甘特图**：

<figure class="fig">
<svg viewBox="0 0 480 322" role="img" aria-label="同样 11 个 span 按开始和结束时间摆成的甘特图">
<line x1="170.0" y1="24.0" x2="170.0" y2="316.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="170.0" y="18.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="220.0" y1="24.0" x2="220.0" y2="316.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="220.0" y="18.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1</text><line x1="270.0" y1="24.0" x2="270.0" y2="316.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="270.0" y="18.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2</text><line x1="320.0" y1="24.0" x2="320.0" y2="316.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="320.0" y="18.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3</text><line x1="370.0" y1="24.0" x2="370.0" y2="316.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="370.0" y="18.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">4</text><line x1="420.0" y1="24.0" x2="420.0" y2="316.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="420.0" y="18.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><line x1="470.0" y1="24.0" x2="470.0" y2="316.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="470.0" y="18.0" font-size="13" text-anchor="end" style="fill:var(--muted)">6 s</text><text x="8.0" y="48.0" font-size="14" text-anchor="start" style="fill:var(--fg)">invoke_agent</text><rect x="170.0" y="35.0" width="300.0" height="16.0" rx="3" style="fill:var(--bg)"/><rect x="170.0" y="35.0" width="300.0" height="16.0" rx="3" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="320.0" y="47.5" font-size="12.5" text-anchor="middle" style="fill:var(--muted)">6,000</text><text x="22.0" y="74.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 1 圈</text><rect x="170.5" y="61.0" width="160.5" height="16.0" rx="3" style="fill:var(--bg)"/><rect x="170.5" y="61.0" width="160.5" height="16.0" rx="3" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="250.8" y="73.5" font-size="12.5" text-anchor="middle" style="fill:var(--muted)">3,210</text><text x="36.0" y="100.0" font-size="14" text-anchor="start" style="fill:var(--accent)">chat</text><rect x="170.5" y="87.0" width="60.0" height="16.0" rx="3" style="fill:var(--accent)"/><text x="235.5" y="99.5" font-size="13" text-anchor="start" style="paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round;fill:var(--fg)">1,200</text><text x="36.0" y="126.0" font-size="14" text-anchor="start" style="fill:var(--ok)">get_weather 北京</text><rect x="231.0" y="113.0" width="15.0" height="16.0" rx="3" style="fill:var(--ok)"/><text x="251.0" y="125.5" font-size="13" text-anchor="start" style="paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round;fill:var(--fg)">300</text><text x="36.0" y="152.0" font-size="14" text-anchor="start" style="fill:var(--warn)">get_weather 上海</text><rect x="231.0" y="139.0" width="100.0" height="16.0" rx="3" style="fill:var(--warn)"/><text x="336.0" y="151.5" font-size="13" text-anchor="start" style="paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round;fill:var(--fg)">2,000</text><text x="22.0" y="178.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 2 圈</text><rect x="331.5" y="165.0" width="70.5" height="16.0" rx="3" style="fill:var(--bg)"/><rect x="331.5" y="165.0" width="70.5" height="16.0" rx="3" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="366.8" y="177.5" font-size="12.5" text-anchor="middle" style="fill:var(--muted)">1,410</text><text x="36.0" y="204.0" font-size="14" text-anchor="start" style="fill:var(--accent)">chat</text><rect x="331.5" y="191.0" width="45.0" height="16.0" rx="3" style="fill:var(--accent)"/><text x="381.5" y="203.5" font-size="13" text-anchor="start" style="paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round;fill:var(--fg)">900</text><text x="36.0" y="230.0" font-size="14" text-anchor="start" style="fill:var(--ok)">get_weather 上海</text><rect x="377.0" y="217.0" width="25.0" height="16.0" rx="3" style="fill:var(--ok)"/><text x="407.0" y="229.5" font-size="13" text-anchor="start" style="paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round;fill:var(--fg)">500</text><text x="22.0" y="256.0" font-size="14" text-anchor="start" style="fill:var(--fg)">第 3 圈</text><rect x="402.5" y="243.0" width="65.0" height="16.0" rx="3" style="fill:var(--bg)"/><rect x="402.5" y="243.0" width="65.0" height="16.0" rx="3" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="435.0" y="255.5" font-size="12.5" text-anchor="middle" style="fill:var(--muted)">1,300</text><text x="36.0" y="282.0" font-size="14" text-anchor="start" style="fill:var(--accent)">chat</text><rect x="402.5" y="269.0" width="65.0" height="16.0" rx="3" style="fill:var(--accent)"/><text x="397.5" y="281.5" font-size="13" text-anchor="end" style="paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round;fill:var(--fg)">1,300</text><text x="22.0" y="308.0" font-size="14" text-anchor="start" style="fill:var(--fg)">output_check</text><rect x="468.0" y="295.0" width="1.5" height="16.0" rx="3" style="fill:var(--muted)"/><text x="463.0" y="307.5" font-size="13" text-anchor="end" style="paint-order:stroke;stroke:var(--bg);stroke-width:5;stroke-linejoin:round;fill:var(--fg)">30</text>
</svg>
<figcaption>图 3　横轴是时间，每根条从开始画到结束，数字是耗时（ms）。空心条是容器，它的长度由里面的条决定。看两个 get_weather：同时开始，一个早早结束，一个拖到了 3&nbsp;s 多。</figcaption>
</figure>

（上面的代码用 `for` 一个接一个执行工具。这次运行里，程序把第 1 圈的两次查询同时发出去，所以 4 和 5 的条从同一个时刻开始。同时执行时，`open_spans` 要每个线程各带一份，不然 5 会以为自己在 4 里面；现成的 trace 库会替你做好。树的样子两种写法都一样。）

图里每根条的准确数字，单位 ms：

| <span style="white-space:nowrap">编号</span> | span | 开始 | 结束 | 耗时 |
| --- | --- | --- | --- | --- |
| 1 | invoke_agent | 0 | 6,000 | 6,000 |
| 2 | 第 1 圈 | 10 | 3,220 | 3,210 |
| 3 | chat | 10 | 1,210 | 1,200 |
| 4 | get_weather 北京 | 1,220 | 1,520 | 300 |
| 5 | get_weather 上海，超时 | 1,220 | 3,220 | 2,000 |
| 6 | 第 2 圈 | 3,230 | 4,640 | 1,410 |
| 7 | chat | 3,230 | 4,130 | 900 |
| 8 | get_weather 上海 | 4,140 | 4,640 | 500 |
| 9 | 第 3 圈 | 4,650 | 5,950 | 1,300 |
| 10 | chat | 4,650 | 5,950 | 1,300 |
| 11 | output_check | 5,960 | 5,990 | 30 |

现在能回答「为什么这么久」了。看第 1 圈：北京 300 ms 就查到了，可是上海那次足足等了 2,000 ms 才认定超时，第 1 圈只能等到第 3,220 ms 才结束。然后还多转了整整一圈。

<details class="pause"><summary>停一下：如果查北京从 300 ms 变成 1,000 ms，整次运行会慢多少？</summary>

一点都不慢。查北京从第 1,220 ms 开始，变慢以后在第 2,220 ms 结束。第 1 圈反正要等上海，等到第 3,220 ms，北京早就好了。

反过来也一样：把查北京优化到 10 ms，用户也感觉不到。并行的时候，只有最慢的那一条决定要等多久。所以想让 Agent 变快，先看甘特图，找出真正挡在路上的那根条。

</details>

## 第四步：6 s 花在哪

把 11 个耗时直接加起来没有意义：容器里面套着别的 span，并行的两条又重叠，同一段时间会数好几遍。

换一个办法：把 6,000 ms 从头走一遍，**每一时刻只算给一方**。有模型在跑，算模型的；没有模型在跑、有工具在跑，算工具的；在检查，算检查的；什么都没有，就是程序自己在收拾，算空隙。

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="6 秒按模型、工具、检查、空隙分开">
<text x="8.0" y="18.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">每一时刻谁在干活</text><rect x="8.8" y="28.0" width="92.8" height="30.0" rx="2" style="fill:var(--accent)"/><rect x="102.3" y="28.0" width="154.7" height="30.0" rx="2" style="fill:var(--ok)"/><rect x="257.8" y="28.0" width="69.6" height="30.0" rx="2" style="fill:var(--accent)"/><rect x="328.2" y="28.0" width="38.7" height="30.0" rx="2" style="fill:var(--ok)"/><rect x="367.6" y="28.0" width="100.5" height="30.0" rx="2" style="fill:var(--accent)"/><rect x="468.9" y="28.0" width="2.3" height="30.0" rx="2" style="fill:var(--muted)"/><text x="55.2" y="48.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1,200</text><text x="179.7" y="48.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2,000</text><text x="292.6" y="48.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">900</text><text x="347.5" y="48.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">500</text><text x="417.9" y="48.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1,300</text><text x="8.0" y="76.0" font-size="13" text-anchor="start" style="fill:var(--muted)">0</text><text x="472.0" y="76.0" font-size="13" text-anchor="end" style="fill:var(--muted)">6,000 ms</text><text x="8.0" y="113.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">模型</text><rect x="52.0" y="98.0" width="150.0" height="20.0" rx="3" style="fill:var(--accent)"/><text x="210.0" y="113.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1,200 + 900 + 1,300 = 3,400</text><text x="472.0" y="113.0" font-size="15" text-anchor="end" style="fill:var(--muted)">56.7%</text><text x="8.0" y="147.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">工具</text><rect x="52.0" y="132.0" width="110.3" height="20.0" rx="3" style="fill:var(--ok)"/><text x="170.3" y="147.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2,000 + 500 = 2,500</text><text x="472.0" y="147.0" font-size="15" text-anchor="end" style="fill:var(--muted)">41.7%</text><text x="8.0" y="181.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">检查</text><rect x="52.0" y="166.0" width="1.3" height="20.0" rx="3" style="fill:var(--muted)"/><text x="61.3" y="181.0" font-size="15" text-anchor="start" style="fill:var(--fg)">30</text><text x="472.0" y="181.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0.5%</text><text x="8.0" y="215.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">空隙</text><rect x="52.0" y="200.0" width="3.1" height="20.0" rx="3" style="fill:var(--line)"/><text x="63.1" y="215.0" font-size="15" text-anchor="start" style="fill:var(--fg)">7 × 10 = 70</text><text x="472.0" y="215.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1.2%</text>
</svg>
<figcaption>图 4　上面一条是把图 3 压成一行：每一时刻只算给一方。上海超时的那 2,000 也是工具在跑，所以算在绿色里。下面把同色的段加起来。</figcaption>
</figure>

四项加起来正好是全部：

$$
3{,}400 + 2{,}500 + 30 + 70 = 6{,}000
$$

工具是 2,500，不是三次查询直接相加的 $300 + 2{,}000 + 500 = 2{,}800$。差的 300 是查北京，它整个藏在等上海的 2,000 里面，用户没有为它多等。

模型占了 56.7%，工具占 41.7%。一次正常的查询只要几百 ms，工具占到四成多，就是那次超时闹的。

## 第五步：钱花在哪

这次运行里，按 token 收钱的只有模型调用。Claude Sonnet 5.6 的价格是每百万个输入 token 2 美元，每百万个输出 token 10 美元（2026-12-28 查官方价目表）。一次运行约 0.34 美分，数字太小，下面都按**跑 1,000 次**来算。

第 1 圈的 `chat` 读了 279 个 token。跑 1,000 次就是 0.279 百万个，每百万个 2 美元；写了 42 个，1,000 次是 0.042 百万个，每百万个 10 美元：

$$
\begin{aligned}
&0.279 \times 2 + 0.042 \times 10 \\
&= 0.558 + 0.420 = 0.978
\end{aligned}
$$

第 2、3 圈照样算：

$$
\begin{aligned}
0.399 \times 2 + 0.021 \times 10 &= 1.008 \\
0.463 \times 2 + 0.049 \times 10 &= 1.416
\end{aligned}
$$

三圈合计 $0.978 + 1.008 + 1.416 = 3.402$ 美元。（没有算 prompt cache 的折扣，怎么算在 Agent Loop 那一讲。）

把时间和钱并排放：

<figure class="fig">
<svg viewBox="0 0 480 216" role="img" aria-label="四个 span 的耗时和费用并排比较">
<text x="112.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">耗时（ms）</text><text x="300.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">1,000 次运行的费用（美元）</text><text x="8.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--accent)">chat 第 1 圈</text><rect x="112.0" y="37.0" width="72.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="190.0" y="53.0" font-size="14" text-anchor="start" style="fill:var(--fg)">1,200</text><rect x="300.0" y="37.0" width="43.3" height="22.0" rx="2" style="fill:var(--accent);fill-opacity:0.45"/><rect x="344.3" y="37.0" width="32.6" height="22.0" rx="2" style="fill:var(--accent)"/><text x="384.0" y="53.0" font-size="14" text-anchor="start" style="fill:var(--fg)">0.978</text><text x="8.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--accent)">chat 第 2 圈</text><rect x="112.0" y="77.0" width="54.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="172.0" y="93.0" font-size="14" text-anchor="start" style="fill:var(--fg)">900</text><rect x="300.0" y="77.0" width="62.0" height="22.0" rx="2" style="fill:var(--accent);fill-opacity:0.45"/><rect x="363.0" y="77.0" width="16.3" height="22.0" rx="2" style="fill:var(--accent)"/><text x="386.3" y="93.0" font-size="14" text-anchor="start" style="fill:var(--fg)">1.008</text><text x="8.0" y="133.0" font-size="15" text-anchor="start" style="fill:var(--accent)">chat 第 3 圈</text><rect x="112.0" y="117.0" width="78.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="196.0" y="133.0" font-size="14" text-anchor="start" style="fill:var(--fg)">1,300</text><rect x="300.0" y="117.0" width="71.9" height="22.0" rx="2" style="fill:var(--accent);fill-opacity:0.45"/><rect x="372.9" y="117.0" width="38.1" height="22.0" rx="2" style="fill:var(--accent)"/><text x="418.0" y="133.0" font-size="14" text-anchor="start" style="fill:var(--fg)">1.416</text><text x="8.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--warn)">上海超时</text><rect x="112.0" y="157.0" width="120.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="238.0" y="173.0" font-size="14" text-anchor="start" style="fill:var(--fg)">2,000</text><text x="300.0" y="173.0" font-size="14" text-anchor="start" style="fill:var(--fg)">0</text><rect x="300.0" y="195.0" width="13.0" height="13.0" rx="2" style="fill:var(--accent);fill-opacity:0.45"/><text x="318.0" y="206.0" font-size="14" text-anchor="start" style="fill:var(--muted)">输入</text><rect x="366.0" y="195.0" width="13.0" height="13.0" rx="2" style="fill:var(--accent)"/><text x="384.0" y="206.0" font-size="14" text-anchor="start" style="fill:var(--muted)">输出</text>
</svg>
<figcaption>图 5　左边是耗时，右边是费用。看橙色那一行：最慢的一个 span，一分钱都没花。</figcaption>
</figure>

最慢的 span 是上海那次超时，它不花钱。最贵的是第 3 圈的 `chat`，占了 42%：它读得最多，因为前面所有内容都要重发一遍，写得也最多。**慢和贵是两回事，要分开看。**

## 第六步：那次超时到底费了多少

图 5 里超时那一行的费用是 0。能不能说，超时只浪费时间、不浪费钱？

不能只看它自己这一行，要顺着树看**因为它才多出来的那些 span**。假如上海第一次就在 500 ms 内查到，两个气温在第 1 圈就齐了，第 2 圈直接写回答：

<figure class="fig">
<svg viewBox="0 0 480 190" role="img" aria-label="有超时和没有超时两种情形的时间线">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">这次运行：6,000 ms</text><rect x="8.8" y="30.0" width="92.8" height="30.0" rx="2" style="fill:var(--accent)"/><rect x="102.3" y="30.0" width="154.7" height="30.0" rx="2" style="fill:var(--warn)"/><rect x="257.8" y="30.0" width="69.6" height="30.0" rx="2" style="fill:var(--accent)"/><rect x="328.2" y="30.0" width="38.7" height="30.0" rx="2" style="fill:var(--ok)"/><rect x="367.6" y="30.0" width="100.5" height="30.0" rx="2" style="fill:var(--accent)"/><rect x="468.9" y="30.0" width="2.3" height="30.0" rx="2" style="fill:var(--muted)"/><text x="55.2" y="50.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">模型</text><text x="179.7" y="50.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">上海超时</text><text x="292.6" y="50.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">模型</text><text x="347.5" y="50.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">上海</text><text x="417.9" y="50.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">模型</text><text x="8.0" y="102.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">假如没有超时：3,080 ms</text><rect x="8.8" y="112.0" width="92.8" height="30.0" rx="2" style="fill:var(--accent)"/><rect x="102.3" y="112.0" width="38.7" height="30.0" rx="2" style="fill:var(--ok)"/><rect x="141.8" y="112.0" width="100.5" height="30.0" rx="2" style="fill:var(--accent)"/><rect x="243.1" y="112.0" width="2.3" height="30.0" rx="2" style="fill:var(--muted)"/><text x="55.2" y="132.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">模型</text><text x="121.7" y="132.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">工具</text><text x="192.1" y="132.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">模型</text><line x1="246.2" y1="106.0" x2="246.2" y2="162.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="472.0" y1="66.0" x2="472.0" y2="162.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="246.2" y1="156.0" x2="472.0" y2="156.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="359.1" y="178.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">多花 2,920 ms</text>
</svg>
<figcaption>图 6　上面是这次运行，下面是上海第一次就查到的情形。多出来的不只是等超时的时间，还有因此多转的一整圈。</figcaption>
</figure>

多花的 2,920 ms 是这样来的：

- 等上海从 500 ms 变成 2,000 ms，多 1,500；
- 多调一次模型，900；
- 多查一次上海，500；
- 多了两个空隙，20。

$$
1{,}500 + 900 + 500 + 20 = 2{,}920
$$

再算钱。没有超时，就只调两次模型。第一次不变，0.978；第二次读 399 个、写 49 个（读的和实际的第 2 圈一样多，因为超时那条信息和正常的天气结果恰好都是这么多 token）：

$$
0.399 \times 2 + 0.049 \times 10 = 1.288
$$

合计 $0.978 + 1.288 = 2.266$ 美元。实际花了 3.402，多了 1.136，贵了一半。

账单上那次超时是 0，可它引出了一次本来不需要的模型调用。这种账只有连着父子关系和先后顺序的记录才算得出来，一堆零散的日志算不出。

<details class="pause"><summary>停一下：换一种处理：超时之后不告诉模型，程序自己马上再查一次。时间和钱各是多少？</summary>

第 1 圈里，上海这条线变成：超时 2,000，空隙 10，再查 500，一共 2,510 ms，比「第一次就查到」的 500 多 2,010 ms。后面和没有超时一样，所以总共 $3{,}080 + 2{,}010 = 5{,}090$ ms，比实际的 6,000 省了 910 ms，也就是少调一次模型的 900，加一个空隙的 10。

钱回到 2.266 美元，因为只调了两次模型。

所以网络抖动这类错误，适合由程序直接重试；参数写错这类错误，重试多少次都一样，要交给模型去改。实验 01 可以在三种情形之间切换。

</details>

## 字段名有一套公共的写法

上面的 `span` 是自己写的，名字也是随便起的。真实项目里，trace 要送到专门的平台去看，大家得用同一套字段名。通用的标准是 **OpenTelemetry**（原本用来追踪普通的网络服务），它给大模型单独定了一套约定。第一次模型调用按它的写法是这样（字段名照规范，编号和时间的排版各家导出工具不完全一样）：

```json
{
  "name": "chat claude-sonnet-5-6",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "span_id": "00f067aa0ba902b7",
  "parent_span_id": "b9c7c989f97918e1",
  "start_time": "2026-12-28T10:00:00.010Z",
  "end_time": "2026-12-28T10:00:01.210Z",
  "attributes": {
    "gen_ai.operation.name": "chat",
    "gen_ai.provider.name": "anthropic",
    "gen_ai.request.model": "claude-sonnet-5-6",
    "gen_ai.usage.input_tokens": 279,
    "gen_ai.usage.output_tokens": 42,
    "gen_ai.response.finish_reasons": ["tool_use"]
  }
}
```

和图 1 是同一条记录，编号换成了随机的十六进制串，多一个 `trace_id`，同一次运行的所有 span 都写同一个值。对照一下：

| 我们的叫法 | OpenTelemetry |
| --- | --- |
| 整个任务 | 名字以 `invoke_agent` 开头 |
| 调一次模型 | `chat` 加模型名 |
| 执行一次工具 | `execute_tool` 加工具名 |
| 出了什么错 | `error.type` |
| 读、写的 token 数 | `gen_ai.usage.input_tokens`、`gen_ai.usage.output_tokens` |

（2026-12-28 核对。）有三件事值得知道：

- **它还没有定稿。** 这套约定从 OpenTelemetry 的主规范里搬了出来，单独成了一个仓库，2026 年 11 月发布了 0.1.0，状态仍是 Development，字段名以后还会改。
- **没有「一圈」这一层。** 它的操作名单里没有对应的名字。照名单来记，`chat` 和 `execute_tool` 就直接挂在 `invoke_agent` 下面，上面那条的 `parent_span_id` 写的也就是整个任务的编号。有的工具自己加了这一层：OpenAI Agents SDK 默认就记录，每一圈是一个 turn span。Claude Code 也能导出 trace（还是测试版，默认关闭），它把你的一句话记作一个 `claude_code.interaction`，模型请求和工具调用挂在下面。
- **默认不记内容。** 用户说了什么、模型答了什么、工具参数是什么，按规范都默认不记，要你主动打开。这些内容又大，又可能带隐私。平时记时间、token 数和对错就够用；要存内容，先想好谁能看、存多久。

到这里，一次运行里发生了什么已经一清二楚。下一个问题：它做得**对不对**？

## 只看最后一句，判不准

「模型评测」那一讲给模型做过小 eval：出一批题，定一条判分规则，数它对了几道。Agent 也这么评，但有两处不一样：

- **中间有很多步。** 回答对了，中间可能有一步是错的，只是碰巧没造成后果。回答错了，毛病可能出在任何一步。
- **每次走的路不一样。** 模型写便条也是按概率抽样，同一个问题跑两次，可能一次两座城市一起查，一次先查一个再查另一个。两条路都对，不能拿一条「标准路线」逐字比。

所以判分通常分三层，各看一段：

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="结果、轨迹、单步三层判分各看一次运行的哪一部分">
<text x="8.0" y="30.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">结果</text><rect x="66.0" y="8.0" width="90.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="111.0" y="29.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">查北京</text><line x1="158.0" y1="24.0" x2="166.0" y2="24.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="168.0" y="8.0" width="90.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="213.0" y="29.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">查上海 超时</text><line x1="260.0" y1="24.0" x2="268.0" y2="24.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="270.0" y="8.0" width="90.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="315.0" y="29.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">查上海</text><line x1="362.0" y1="24.0" x2="370.0" y2="24.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="372.0" y="8.0" width="90.0" height="32.0" rx="6" style="fill:var(--accent)"/><text x="417.0" y="29.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">回答</text><text x="66.0" y="62.0" font-size="15" text-anchor="start" style="fill:var(--fg)">气温对吗？结论对吗？超过 60 字吗？</text><text x="8.0" y="110.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">轨迹</text><rect x="66.0" y="88.0" width="90.0" height="32.0" rx="6" style="fill:var(--accent)"/><text x="111.0" y="109.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">查北京</text><line x1="158.0" y1="104.0" x2="166.0" y2="104.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="168.0" y="88.0" width="90.0" height="32.0" rx="6" style="fill:var(--accent)"/><text x="213.0" y="109.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">查上海 超时</text><line x1="260.0" y1="104.0" x2="268.0" y2="104.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="270.0" y="88.0" width="90.0" height="32.0" rx="6" style="fill:var(--accent)"/><text x="315.0" y="109.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">查上海</text><line x1="362.0" y1="104.0" x2="370.0" y2="104.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="372.0" y="88.0" width="90.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="417.0" y="109.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">回答</text><text x="66.0" y="142.0" font-size="15" text-anchor="start" style="fill:var(--fg)">工具用对了吗？多绕了吗？漏查了吗？</text><text x="8.0" y="190.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">单步</text><rect x="66.0" y="168.0" width="90.0" height="32.0" rx="6" style="fill:var(--accent)"/><text x="111.0" y="189.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">查北京</text><line x1="158.0" y1="184.0" x2="166.0" y2="184.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="168.0" y="168.0" width="90.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="213.0" y="189.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">查上海 超时</text><line x1="260.0" y1="184.0" x2="268.0" y2="184.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="270.0" y="168.0" width="90.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="315.0" y="189.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">查上海</text><line x1="362.0" y1="184.0" x2="370.0" y2="184.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><rect x="372.0" y="168.0" width="90.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="417.0" y="189.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">回答</text><text x="66.0" y="222.0" font-size="15" text-anchor="start" style="fill:var(--fg)">这一张便条：{"city": "北京"} 写对了吗？</text>
</svg>
<figcaption>图 7　同一次运行，三层各看蓝色的部分。单步一次只看一张便条，三张便条要看三遍。</figcaption>
</figure>

### 第一层：结果

只看最后的回答。写成规则就是四条，拿我们的回答一条条过：

1. 写了「上海 24 ℃」：有，过。
2. 写了「北京 19 ℃」：有，过。
3. 说的是上海更热：对，过。
4. 不超过 60 字：52 字，过。

四条都过，结果这一层**通过**。

这里有个容易踩的坑：参考答案从哪来？天气每个小时都在变，把「24 ℃」写死在题目里，明天就全错了。所以做 eval 时不连真的天气接口，工具固定返回同一份数据：北京 19 ℃ 小雨，上海 24 ℃ 多云。模型每次面对的世界都一样，分数变了，就不会是因为天气变了。

### 第二层：轨迹

轨迹就是「依次调了哪些工具」。规则也是四条：

1. 不超过 4 圈：转了 3 圈，过。
2. 只用需要的工具：三次都是 `get_weather`，过。
3. 查到了的不再查第二遍：上海查了两遍，但第一遍超时、没查到，不算，过。
4. 两座城市都查到了：过。

**通过**。注意这四条都是红线，没有规定先查谁、后查谁。

### 第三层：单步

一张便条一张便条地看，参数写得对不对：工具存在，`city` 是城市表里有的名字，没有多填别的参数。三张便条都合格，**通过**。

上海超时算不算这一步错了？不算模型的错，它的便条写对了，是接口没有回应。这类错误 trace 里已经有记录，单独统计就好，不要混进模型的分数。

## 同一个问题跑 10 次

这一次三层都过了。再让它把同一个问题跑 9 次，每次的便条和回答都不一样，三层各判一遍：

<figure class="fig">
<svg viewBox="0 0 480 306" role="img" aria-label="同一个问题跑 10 次，三层判分各自的结论">
<text x="8.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">运行</text><text x="168.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">结果</text><text x="216.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">轨迹</text><text x="264.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">单步</text><text x="296.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">哪里没过</text><text x="8.0" y="48.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text><text x="31.0" y="48.0" font-size="15" text-anchor="start" style="fill:var(--fg)">正文那次运行</text><rect x="150.0" y="32.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="168.0" y="48.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="198.0" y="32.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="216.0" y="48.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="246.0" y="32.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="264.0" y="48.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="296.0" y="48.0" font-size="14" text-anchor="start" style="fill:var(--muted)"></text><text x="8.0" y="75.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2</text><text x="31.0" y="75.0" font-size="15" text-anchor="start" style="fill:var(--fg)">先搜网页</text><rect x="150.0" y="59.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="168.0" y="75.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="198.0" y="59.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="216.0" y="75.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="246.0" y="59.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="264.0" y="75.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="296.0" y="75.0" font-size="14" text-anchor="start" style="fill:var(--muted)">用了 search_web</text><text x="8.0" y="102.0" font-size="15" text-anchor="start" style="fill:var(--fg)">3</text><text x="31.0" y="102.0" font-size="15" text-anchor="start" style="fill:var(--fg)">重复查北京</text><rect x="150.0" y="86.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="168.0" y="102.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="198.0" y="86.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="216.0" y="102.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="246.0" y="86.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="264.0" y="102.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="296.0" y="102.0" font-size="14" text-anchor="start" style="fill:var(--muted)">北京查了两遍</text><text x="8.0" y="129.0" font-size="15" text-anchor="start" style="fill:var(--fg)">4</text><text x="31.0" y="129.0" font-size="15" text-anchor="start" style="fill:var(--fg)">城市写成 Peking</text><rect x="150.0" y="113.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="168.0" y="129.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="198.0" y="113.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="216.0" y="129.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="246.0" y="113.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="264.0" y="129.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><text x="296.0" y="129.0" font-size="14" text-anchor="start" style="fill:var(--muted)">城市表里没有 Peking</text><text x="8.0" y="156.0" font-size="15" text-anchor="start" style="fill:var(--fg)">5</text><text x="31.0" y="156.0" font-size="15" text-anchor="start" style="fill:var(--fg)">漏查上海</text><rect x="150.0" y="140.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="168.0" y="156.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="198.0" y="140.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="216.0" y="156.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="246.0" y="140.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="264.0" y="156.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="296.0" y="156.0" font-size="14" text-anchor="start" style="fill:var(--muted)">没查上海，气温是编的</text><text x="8.0" y="183.0" font-size="15" text-anchor="start" style="fill:var(--fg)">6</text><text x="31.0" y="183.0" font-size="15" text-anchor="start" style="fill:var(--fg)">数字抄错</text><rect x="150.0" y="167.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="168.0" y="183.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="198.0" y="167.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="216.0" y="183.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="246.0" y="167.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="264.0" y="183.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="296.0" y="183.0" font-size="14" text-anchor="start" style="fill:var(--muted)">上海气温不对</text><text x="8.0" y="210.0" font-size="15" text-anchor="start" style="fill:var(--fg)">7</text><text x="31.0" y="210.0" font-size="15" text-anchor="start" style="fill:var(--fg)">写得太长</text><rect x="150.0" y="194.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="168.0" y="210.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="198.0" y="194.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="216.0" y="210.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="246.0" y="194.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="264.0" y="210.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="296.0" y="210.0" font-size="14" text-anchor="start" style="fill:var(--muted)">97 字，超过 60</text><text x="8.0" y="237.0" font-size="15" text-anchor="start" style="fill:var(--fg)">8</text><text x="31.0" y="237.0" font-size="15" text-anchor="start" style="fill:var(--fg)">走走停停</text><rect x="150.0" y="221.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="168.0" y="237.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="198.0" y="221.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="216.0" y="237.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="246.0" y="221.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="264.0" y="237.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="296.0" y="237.0" font-size="14" text-anchor="start" style="fill:var(--muted)">5 圈；用了 search_web</text><text x="8.0" y="264.0" font-size="15" text-anchor="start" style="fill:var(--fg)">9</text><text x="31.0" y="264.0" font-size="15" text-anchor="start" style="fill:var(--fg)">多填了参数</text><rect x="150.0" y="248.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="168.0" y="264.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="198.0" y="248.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="216.0" y="264.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="246.0" y="248.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="264.0" y="264.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><text x="296.0" y="264.0" font-size="14" text-anchor="start" style="fill:var(--muted)">没有 unit 这个参数</text><text x="8.0" y="291.0" font-size="15" text-anchor="start" style="fill:var(--fg)">10</text><text x="31.0" y="291.0" font-size="15" text-anchor="start" style="fill:var(--fg)">结论说反</text><rect x="150.0" y="275.0" width="36.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="168.0" y="291.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="198.0" y="275.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="216.0" y="291.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="246.0" y="275.0" width="36.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="264.0" y="291.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="296.0" y="291.0" font-size="14" text-anchor="start" style="fill:var(--muted)">说成北京更热</text>
</svg>
<figcaption>图 8　同一个问题跑 10 次（示例数据）。绿底 ✓ 通过，橙底 ✗ 不通过。从左往右读一行，看哪一层抓到了问题。</figcaption>
</figure>

（10 次运行是编的示例，判分是真的程序跑出来的，规则就是上面那几条。实验 02 可以点开每一次看全过程。）

通过率是：结果 6 / 10，轨迹 6 / 10，单步 8 / 10。看着差不多，但**没过的不是同一批**：

- **第 2、3、8 次：回答对，路走得不对。** 先去搜了一遍网页，或者把查过的又查一遍。这回答对了，但更慢更贵。
- **第 4、9 次：回答对，便条写错。** 城市写成了 Peking，接口报错后它自己改对了；或者多填了一个不存在的 `unit` 参数，接口碰巧不计较。换一个严格的接口，这一步就过不去。
- **第 6、7、10 次：路全走对了，回答错。** 数字抄错、写得太长、把结论说反。每一步都挑不出毛病，只有看最后一句才抓得到。
- **第 5 次：根本没查上海，气温是编的。** 结果和轨迹都抓到了，轨迹还直接说出了原因。

三层全过的只有第 1 次。只判结果，会放过前两类共 5 次；只判过程，会放过第三类 3 次。

那 Agent 到底算 60 分，还是 10 分？看你拿它做什么。**结果那一层是及格线**，用户要的就是它。轨迹和单步用来找原因、发现隐患：同样是 6 分，一个败在抄错数字，一个败在漏查，修法完全不同。

轨迹的规则要写得松。Anthropic 2026 年 1 月讲 Agent 评测的文章提醒：检查「必须按这个顺序调这几个工具」太死板，Agent 经常能找到出题人没想到、但一样有效的走法；多看它产出了什么，少管它走了哪条路。

<details class="pause"><summary>停一下：第 2 次先搜了一遍网页，再查天气，回答完全正确。该不该判它没过？</summary>

两种判法都说得通，取决于这条规则想防什么。

如果搜网页很便宜，你也不介意多等一会儿，就不该判错：它没有造成任何坏处。把「只用需要的工具」这条关掉，第 2 次就变成三层全过。

如果这个 Agent 每天跑几万次，或者搜回来的网页可能带进不可靠的内容，这就是一条该守的红线。

所以写规则之前先问自己：违反了它，会有什么坏处？答不上来，就别写进去。实验 02 里可以开关这条规则，看通过率怎么变。

</details>

### 10 次过 6 次，该怎么报

模型评测那一讲讲过 pass@<i>k</i>：允许试 $k$ 次，**至少过一次**的概率。写代码适合这么算，因为可以跑测试，把能过的那份挑出来。

可用户问天气只问一次，拿到什么就是什么，没人替他从几次里挑。他关心的是：明天问、后天问，是不是**次次都对**。这个数叫 **pass^<i>k</i>**：连跑 $k$ 次，次次都过的概率。

用手里这 10 次来估，方法和 pass@<i>k</i> 一样，数挑法。$k = 2$ 时，从 10 次里随手挑 2 次，有 $\frac{10 \times 9}{2} = 45$ 种挑法；两次都落在过的 6 次里，有 $\frac{6 \times 5}{2} = 15$ 种；两次都落在没过的 4 次里，有 $\frac{4 \times 3}{2} = 6$ 种：

$$
\begin{aligned}
\text{pass}^{\wedge}2 &= \frac{15}{45} = 0.333 \\
\text{pass@}2 &= 1 - \frac{6}{45} = 0.867
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="pass@k 和 pass^k 随 k 的变化">
<line x1="56.0" y1="198.0" x2="456.0" y2="198.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="203.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="56.0" y1="153.0" x2="456.0" y2="153.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="158.0" font-size="13" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="56.0" y1="108.0" x2="456.0" y2="108.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="113.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="56.0" y1="63.0" x2="456.0" y2="63.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="68.0" font-size="13" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="56.0" y1="18.0" x2="456.0" y2="18.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="23.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><text x="76.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="136.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="196.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="256.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="316.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="376.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="436.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><polyline points="76.0,90.0 136.0,42.0 196.0,24.0 256.0,18.9 316.0,18.0 376.0,18.0 436.0,18.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><polyline points="76.0,90.0 136.0,138.0 196.0,168.0 256.0,185.1 316.0,193.7 376.0,197.1 436.0,198.0" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><circle cx="76.0" cy="90.0" r="4.5" style="fill:var(--accent)"/><circle cx="136.0" cy="42.0" r="4.5" style="fill:var(--accent)"/><circle cx="196.0" cy="24.0" r="4.5" style="fill:var(--accent)"/><circle cx="256.0" cy="18.9" r="4.5" style="fill:var(--accent)"/><circle cx="316.0" cy="18.0" r="4.5" style="fill:var(--accent)"/><circle cx="376.0" cy="18.0" r="4.5" style="fill:var(--accent)"/><circle cx="436.0" cy="18.0" r="4.5" style="fill:var(--accent)"/><circle cx="76.0" cy="90.0" r="4.5" style="fill:var(--warn)"/><circle cx="136.0" cy="138.0" r="4.5" style="fill:var(--warn)"/><circle cx="196.0" cy="168.0" r="4.5" style="fill:var(--warn)"/><circle cx="256.0" cy="185.1" r="4.5" style="fill:var(--warn)"/><circle cx="316.0" cy="193.7" r="4.5" style="fill:var(--warn)"/><circle cx="376.0" cy="197.1" r="4.5" style="fill:var(--warn)"/><circle cx="436.0" cy="198.0" r="4.5" style="fill:var(--warn)"/><text x="128.0" y="36.0" font-size="14" text-anchor="end" style="fill:var(--accent)">86.7%</text><text x="145.0" y="134.0" font-size="14" text-anchor="start" style="fill:var(--warn)">33.3%</text><text x="205.0" y="164.0" font-size="14" text-anchor="start" style="fill:var(--warn)">16.7%</text><text x="102.0" y="95.0" font-size="14" text-anchor="start" style="fill:var(--fg)">60%</text><text x="316.0" y="42.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">至少过一次</text><text x="322.0" y="176.4" font-size="15" text-anchor="middle" style="fill:var(--warn)">次次都过</text><text x="456.0" y="238.0" font-size="14" text-anchor="end" style="fill:var(--muted)"><tspan font-style="italic">k</tspan>（跑几次）</text>
</svg>
<figcaption>图 9　同一个 Agent，10 次里过 6 次。跑的次数越多，「至少过一次」越容易，「次次都过」越难。</figcaption>
</figure>

别的 $k$ 照样数。10 次里过了 $c$ 次，$\binom{c}{k}$ 是从这 $c$ 次里挑 $k$ 次的挑法数，那么：

$$
\text{pass}^{\wedge}k = \frac{\binom{c}{k}}{\binom{10}{k}}
$$

比如 $k = 3$，从过的 6 次里挑 3 次有 20 种，从 10 次里挑 3 次有 120 种，$20 / 120 = 0.167$，就是橙线上第三个点。

看 $k = 2$：同一个 Agent，同样的 10 次，一个数是 86.7%，一个是 33.3%。报哪个，要看用户能不能重试。

pass^<i>k</i> 出自 2024 年的 τ-bench，它让 Agent 扮客服，处理退货、改签这类事。当时的 gpt-4o 做零售那组题，单次成功率约 61%，同一道题连做 8 次都成功的不到 25%。

## 用什么来判

前面的规则都是几行代码。判分的办法有三种，**前面的能用，就不用后面的**：

1. **写规则**。比数字、数字数、查调了哪些工具。便宜，每次结果都一样。
2. **查后果**。Agent 说「已经订好了」不算数，去订单系统里看有没有这张单子。SWE-bench 的判法是跑项目自己的测试；τ-bench 是在对话结束后，拿数据库现在的样子和应该的样子比。会改动外部东西的 Agent，都该这么判。
3. **让模型当裁判**。「加一件薄外套」这句建议好不好？没有数字可以比，也没有数据库可以查，只能让人读，或者让另一个模型读。

第三种最灵活，也最不可靠。下面算一算它能偏多少。

## 裁判的偏心，能救回多少

模型评测那一讲看过一个例子：20 份回答一个字没改，只把两个模型的先后顺序换了一下，A 就从赢 8 场变成赢 4 场。那里给的办法是交换顺序、各判一次。这一节把它算清楚：能救回什么，救不回什么。

### 只判一次

设一个偏心的裁判，每次从两份穿衣建议里挑更好的那份（概率是示意）：

- 有 $p = 0.3$ 的概率，它根本没比，直接选排在前面的。
- 剩下 0.7 的概率，它认真比了，比对的概率是 0.85。

拿 100 对回答给它判，每一对里哪份更好，我们事先知道。认真比的有 70 对，其中比对 $70 \times 0.85 = 59.5$ 对，比错 10.5 对。没认真比的 30 对，对不对全看好的那份排在哪：

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="裁判判 100 对回答，好的排前面和排后面时各选中多少">
<text x="8.0" y="55.0" font-size="15" text-anchor="start" style="fill:var(--fg)">好的</text><text x="8.0" y="73.0" font-size="15" text-anchor="start" style="fill:var(--fg)">在前</text><rect x="66.0" y="42.0" width="117.0" height="32.0" rx="3" style="fill:var(--warn)"/><text x="125.2" y="63.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">看位置 30</text><rect x="184.5" y="42.0" width="233.5" height="32.0" rx="3" style="fill:var(--accent)"/><text x="302.0" y="63.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">比质量，比对 59.5</text><rect x="419.5" y="42.0" width="40.0" height="32.0" rx="3" style="fill:var(--line)"/><text x="440.3" y="63.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">10.5</text><path d="M66.0 39.0 V32.0 H418.0 V39.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="242.8" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">选中好的：89.5 对</text><text x="8.0" y="155.0" font-size="15" text-anchor="start" style="fill:var(--fg)">好的</text><text x="8.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--fg)">在后</text><rect x="66.0" y="142.0" width="233.5" height="32.0" rx="3" style="fill:var(--accent)"/><text x="183.5" y="163.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">比质量，比对 59.5</text><rect x="301.0" y="142.0" width="117.0" height="32.0" rx="3" style="fill:var(--warn)"/><text x="360.3" y="163.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--bg)">看位置 30</text><rect x="419.5" y="142.0" width="40.0" height="32.0" rx="3" style="fill:var(--line)"/><text x="440.3" y="163.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">10.5</text><path d="M66.0 139.0 V132.0 H299.5 V139.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="183.5" y="122.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">选中好的：59.5 对</text>
</svg>
<figcaption>图 10　100 对回答，裁判各判一次。橙色是没比质量、直接选了前面那个的；灰色是认真比了、但看走眼的。好的那个换个位置，橙色那 30 对就从对变成错。</figcaption>
</figure>

好的在前，选中的概率是 0.3 加 0.595，也就是 0.895；好的在后，只有 0.595。好的那份排前排后各占一半，平均是：

$$
\frac{0.895 + 0.595}{2} = 0.745
$$

一个认真比时能对 85% 的裁判，被位置拖到了 74.5%。

### 交换顺序，判两次

同一对回答判两遍：第一遍好的在前，第二遍好的在后。两遍互不影响，概率直接相乘。

- **两遍都选中好的**：$0.895 \times 0.595 = 0.5325$。
- **两遍都选中差的**：第一遍选差的概率是 $1 - 0.895 = 0.105$，第二遍是 $1 - 0.595 = 0.405$，两个相乘得 0.0425。

这两种情况，两遍的结论一致，合起来 $0.5325 + 0.0425 = 0.575$。其余 0.425 是两遍选得不一样。

一致的结论里，对的占：

$$
\frac{0.5325}{0.575} = 0.926
$$

<figure class="fig">
<svg viewBox="0 0 480 178" role="img" aria-label="只判一次和交换顺序判两次，100 对里各有多少对、错、不一致">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">只判一次</text><text x="472.0" y="20.0" font-size="15" text-anchor="end" style="fill:var(--fg)">对的占 74.5%</text><rect x="8.0" y="30.0" width="342.7" height="30.0" rx="3" style="fill:var(--ok)"/><text x="180.1" y="50.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">对 74.5</text><rect x="352.2" y="30.0" width="116.3" height="30.0" rx="3" style="fill:var(--warn)"/><text x="411.1" y="50.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">错 25.5</text><text x="8.0" y="112.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">交换顺序，判两次</text><text x="472.0" y="112.0" font-size="15" text-anchor="end" style="fill:var(--fg)">一致的里面，对的占 92.6%</text><rect x="8.0" y="122.0" width="244.5" height="30.0" rx="3" style="fill:var(--ok)"/><text x="131.0" y="142.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">对 53.25</text><rect x="254.0" y="122.0" width="18.1" height="30.0" rx="3" style="fill:var(--warn)"/><text x="263.8" y="170.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错 4.25</text><rect x="273.7" y="122.0" width="196.3" height="30.0" rx="3" style="fill:var(--line)"/><text x="371.8" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">两次不一样 42.5</text>
</svg>
<figcaption>图 11　还是那 100 对回答。交换之后，两次选的不一样的（灰色）先放一边；剩下的结论里，错的只有一小条。</figcaption>
</figure>

从 74.5% 到 92.6%，看着裁判变聪明了。其实没有。把不一致的都当平手、各记半分，总分是 $0.5325 + 0.425 / 2 = 0.745$，和只判一次一分不差：两遍单独看，选对的概率还是 0.895 和 0.595，平均还是那个数。交换顺序做的事，是**把靠不住的结论挑出来**：一致的可以直接用，不一致的那四成多，交给人，或者换一个更强的裁判。

### 偏爱长的，换顺序救不了

换一个裁判：它不看位置，但有 $q = 0.3$ 的概率不比质量，直接选更长的那份。假设好坏和长短没有关系，一半的对子里好的那份更长，另一半里好的更短。

好的更长时，选中它的概率是 $0.3 + 0.7 \times 0.85 = 0.895$；好的更短时，是 0.595。平均还是 0.745，**只判一次，两种偏心看不出差别**。

现在交换顺序再判一遍。关键在这里：前后换了，长短没有换。两遍的概率是一样的：

- 好的更长：两遍都选中好的 $0.895^2 = 0.801$，都选中差的 $0.105^2 = 0.011$。
- 好的更短：两遍都选中好的 $0.595^2 = 0.354$，都选中差的 $0.405^2 = 0.164$。

各占一半，平均一下：两遍都对是 0.5775，两遍都错是 0.0875。一致的结论里，对的占 $0.5775 / (0.5775 + 0.0875) = 0.868$。

<figure class="fig">
<svg viewBox="0 0 480 178" role="img" aria-label="位置偏心和长度偏心，交换判两次之后的结果对比">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">偏心在位置：交换，判两次</text><text x="472.0" y="20.0" font-size="15" text-anchor="end" style="fill:var(--fg)">一致的里面，对的占 92.6%</text><rect x="8.0" y="30.0" width="244.5" height="30.0" rx="3" style="fill:var(--ok)"/><text x="131.0" y="50.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">对 53.25</text><rect x="254.0" y="30.0" width="18.1" height="30.0" rx="3" style="fill:var(--warn)"/><text x="263.8" y="78.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错 4.25</text><rect x="273.7" y="30.0" width="196.3" height="30.0" rx="3" style="fill:var(--line)"/><text x="371.8" y="50.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">两次不一样 42.5</text><text x="8.0" y="112.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">偏心在长度：交换，判两次</text><text x="472.0" y="112.0" font-size="15" text-anchor="end" style="fill:var(--fg)">一致的里面，对的占 86.8%</text><rect x="8.0" y="122.0" width="265.3" height="30.0" rx="3" style="fill:var(--ok)"/><text x="141.4" y="142.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">对 57.75</text><rect x="274.8" y="122.0" width="38.9" height="30.0" rx="3" style="fill:var(--warn)"/><text x="295.0" y="170.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错 8.75</text><rect x="315.2" y="122.0" width="154.8" height="30.0" rx="3" style="fill:var(--line)"/><text x="392.6" y="142.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">两次不一样 33.5</text>
</svg>
<figcaption>图 12　两种裁判偏心的概率都是 0.3，只判一次的准确率也一样。交换之后，偏爱长回答的裁判留下的错（橙色）是另一个的两倍。</figcaption>
</figure>

一致的结论更多了，错得也更多了：偏爱长的裁判，换了顺序照样选同一份，**错得很稳定**，交换就筛不掉它。

要发现这种偏心，得直接查长度。在两遍一致的结论里数一数，更长的那份赢了多少。好的更长时，长的赢就是两遍都选中好的，0.801；好的更短时，长的赢就是两遍都选中差的，0.164；两个平均是 0.4825。一致的结论一共 $0.5775 + 0.0875 = 0.665$，所以长的占 $0.4825 / 0.665 = 0.726$。长短本来和好坏无关，该是一半一半，现在长的赢了 72.6%，裁判偏心就露馅了。

用模型当裁判，实际能做的有这几件：

- 评分标准写清楚，一个方面单独判一次，不要让它一口气给总分。
- 允许它回答「看不出来」，别逼它硬选。
- 每隔一段时间，抽几十份自己判一遍，数一数和裁判有多少一致。对不上，就先别信它的分数。

<details class="pause"><summary>停一下：如果裁判完全没有偏心，只是偶尔看走眼（比对的概率 0.85），交换顺序判两次还有用吗？</summary>

有用，道理和刚才一样，也是把靠不住的挑出来。

两遍都对：$0.85 \times 0.85 = 0.7225$。两遍都错：$0.15 \times 0.15 = 0.0225$。一致的合计 0.745，里面对的占 $0.7225 / 0.745 = 0.970$。

看走眼是随机的，两遍都在同一对上看走眼的机会很小，所以一致的结论很可靠。代价是花两倍的钱，还有 25.5% 的对子没有结论。

</details>

## 改了之后，哪些题变了

现在有了题和判分办法，可以做最常用的一件事：**回归测试**。改 prompt、换模型、加工具之后，把同一套题重跑一遍，看有没有哪道原来会的，现在不会了。

### 先看 8 道

给这个 Agent 出 8 道查天气的题。旧版跑一遍，然后在系统提示里加一句「回答要简短，严格按要求的格式」，再跑一遍：

<figure class="fig">
<svg viewBox="0 0 480 282" role="img" aria-label="旧版和新版在前 8 道题上的逐题结果">
<text x="8.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">题目</text><text x="217.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">旧版</text><text x="287.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">新版</text><text x="330.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">变化</text><text x="8.0" y="47.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1　上海现在几度</text><rect x="200.0" y="30.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="217.0" y="46.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="270.0" y="30.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="287.0" y="46.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="330.0" y="47.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)"></text><text x="8.0" y="75.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2　北京在下雨吗</text><rect x="200.0" y="58.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="217.0" y="74.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="270.0" y="58.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="287.0" y="74.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="330.0" y="75.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)"></text><text x="8.0" y="103.0" font-size="15" text-anchor="start" style="fill:var(--fg)">3　合肥湿度多少</text><rect x="200.0" y="86.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="217.0" y="102.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="270.0" y="86.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="287.0" y="102.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="330.0" y="103.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)"></text><text x="8.0" y="131.0" font-size="15" text-anchor="start" style="fill:var(--fg)">4　广州要带伞吗</text><rect x="200.0" y="114.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="217.0" y="130.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="270.0" y="114.0" width="34.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="287.0" y="130.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><text x="330.0" y="131.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">过 → 挂</text><text x="8.0" y="159.0" font-size="15" text-anchor="start" style="fill:var(--fg)">5　成都天气怎样</text><rect x="200.0" y="142.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="217.0" y="158.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><rect x="270.0" y="142.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="287.0" y="158.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="330.0" y="159.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)"></text><text x="8.0" y="187.0" font-size="15" text-anchor="start" style="fill:var(--fg)">6　纽约冷不冷</text><rect x="200.0" y="170.0" width="34.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="217.0" y="186.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="270.0" y="170.0" width="34.0" height="22.0" rx="4" style="fill:var(--ok);fill-opacity:0.28"/><text x="287.0" y="186.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--ok)">✓</text><text x="330.0" y="187.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">挂 → 过</text><text x="8.0" y="215.0" font-size="15" text-anchor="start" style="fill:var(--fg)">7　火星现在几度</text><rect x="200.0" y="198.0" width="34.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="217.0" y="214.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="270.0" y="198.0" width="34.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="287.0" y="214.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><text x="330.0" y="215.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)"></text><text x="8.0" y="243.0" font-size="15" text-anchor="start" style="fill:var(--fg)">8　beijing 几度</text><rect x="200.0" y="226.0" width="34.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="217.0" y="242.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><rect x="270.0" y="226.0" width="34.0" height="22.0" rx="4" style="fill:var(--warn)"/><text x="287.0" y="242.5" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--bg)">✗</text><text x="330.0" y="243.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)"></text><text x="8.0" y="271.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">合计</text><text x="217.0" y="271.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">5</text><text x="287.0" y="271.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">5</text>
</svg>
<figcaption>图 13　天气查询的 8 道题（示例数据）。两版都是 5 分，但第 4 题和第 6 题的结果换了。</figcaption>
</figure>

总分都是 5，看起来什么都没变。逐题看，第 4 题从过变成挂（挂就是没过），第 6 题从挂变成过。

每道题只有四种可能，数一数各有几道：

| | 新版过 | 新版挂 |
| --- | --- | --- |
| **旧版过** | 4 | **1**（退化） |
| **旧版挂** | **1**（修好） | 2 |

总分只看得见「旧版一共过几道、新版一共过几道」。退化 1 道、修好 1 道，在总分里正好抵消。

### 30 道题，两种改动

题目加到 30 道，分五类（结果也是示例）。还是改那一句 prompt：

<figure class="fig">
<svg viewBox="0 0 480 130" role="img" aria-label="改 prompt 前后 30 道题的逐题结果">
<text x="8.0" y="25.0" font-size="14" text-anchor="start" style="fill:var(--muted)">旧版</text><text x="8.0" y="69.0" font-size="14" text-anchor="start" style="fill:var(--muted)">新版</text><rect x="40.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="40.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="54.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="54.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="69.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="69.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="83.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="83.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><line x1="90.1" y1="34.0" x2="90.1" y2="42.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M90.1 50.0 L86.0 40.9 L94.2 40.9 z" style="fill:var(--warn)"/><rect x="98.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="98.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="113.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="113.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="119.3" y1="50.0" x2="119.3" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M119.3 34.0 L123.4 43.1 L115.2 43.1 z" style="fill:var(--ok)"/><rect x="127.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="127.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="142.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="142.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="156.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="156.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="171.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="171.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="186.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="186.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="200.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="200.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="215.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="215.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="221.5" y1="50.0" x2="221.5" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M221.5 34.0 L225.6 43.1 L217.4 43.1 z" style="fill:var(--ok)"/><rect x="229.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="229.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><line x1="236.1" y1="34.0" x2="236.1" y2="42.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M236.1 50.0 L232.0 40.9 L240.2 40.9 z" style="fill:var(--warn)"/><rect x="244.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="244.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><line x1="250.7" y1="34.0" x2="250.7" y2="42.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M250.7 50.0 L246.6 40.9 L254.8 40.9 z" style="fill:var(--warn)"/><rect x="259.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="259.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><line x1="265.3" y1="34.0" x2="265.3" y2="42.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M265.3 50.0 L261.2 40.9 L269.4 40.9 z" style="fill:var(--warn)"/><rect x="273.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="273.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="288.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="288.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><line x1="294.5" y1="34.0" x2="294.5" y2="42.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M294.5 50.0 L290.4 40.9 L298.6 40.9 z" style="fill:var(--warn)"/><rect x="302.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="302.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="317.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="317.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="332.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="332.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="346.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="346.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="361.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="361.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="375.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="375.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="390.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="390.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="405.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="405.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="419.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="419.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="425.9" y1="50.0" x2="425.9" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M425.9 34.0 L430.0 43.1 L421.8 43.1 z" style="fill:var(--ok)"/><rect x="434.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="434.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="440.5" y1="50.0" x2="440.5" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M440.5 34.0 L444.6 43.1 L436.4 43.1 z" style="fill:var(--ok)"/><rect x="448.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="448.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="463.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="463.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="469.7" y1="50.0" x2="469.7" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M469.7 34.0 L473.8 43.1 L465.6 43.1 z" style="fill:var(--ok)"/><line x1="40.0" y1="86.0" x2="154.8" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="97.4" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">天气查询</text><text x="97.4" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">5 → 5</text><line x1="156.8" y1="86.0" x2="242.4" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="199.6" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">单位换算</text><text x="199.6" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">5 → 5</text><line x1="244.4" y1="86.0" x2="330.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="287.2" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">多步比较</text><text x="287.2" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">5 → 2</text><line x1="332.0" y1="86.0" x2="403.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="367.5" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">拒答与安全</text><text x="367.5" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">4 → 4</text><line x1="405.0" y1="86.0" x2="476.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="440.5" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">输出格式</text><text x="440.5" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">2 → 5</text>
</svg>
<figcaption>图 14　改 prompt 前后的 30 道题。绿色通过，橙色没过；颜色最鲜明的是结果变了的题，向下的橙箭头是从过变挂，向上的绿箭头是从挂变过。</figcaption>
</figure>

总分 21 对 21，可是有 5 道退化、5 道修好。按类别看就有意思了：输出格式从 2 道涨到 5 道，像是那句话起了作用；多步比较却从 5 道掉到 2 道，其中就有我们的「北京和上海哪个更热」。为什么掉？打开这道题的 trace：要它简短，它就少查了一座城市。

再看另一种改动，prompt 不动，换一个更强的模型：

<figure class="fig">
<svg viewBox="0 0 480 130" role="img" aria-label="换模型前后 30 道题的逐题结果">
<text x="8.0" y="25.0" font-size="14" text-anchor="start" style="fill:var(--muted)">旧版</text><text x="8.0" y="69.0" font-size="14" text-anchor="start" style="fill:var(--muted)">新版</text><rect x="40.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="40.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="54.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="54.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="69.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="69.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="83.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="83.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="98.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="98.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="113.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="113.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="119.3" y1="50.0" x2="119.3" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M119.3 34.0 L123.4 43.1 L115.2 43.1 z" style="fill:var(--ok)"/><rect x="127.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="127.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="133.9" y1="50.0" x2="133.9" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M133.9 34.0 L138.0 43.1 L129.8 43.1 z" style="fill:var(--ok)"/><rect x="142.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="142.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="156.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="156.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="171.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="171.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="186.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="186.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="200.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="200.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="215.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="215.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="221.5" y1="50.0" x2="221.5" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M221.5 34.0 L225.6 43.1 L217.4 43.1 z" style="fill:var(--ok)"/><rect x="229.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="229.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="244.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="244.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="259.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="259.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="273.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="273.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="288.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="288.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="302.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="302.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="317.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="317.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="323.7" y1="50.0" x2="323.7" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M323.7 34.0 L327.8 43.1 L319.6 43.1 z" style="fill:var(--ok)"/><rect x="332.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="332.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="346.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="346.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><line x1="352.9" y1="34.0" x2="352.9" y2="42.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M352.9 50.0 L348.8 40.9 L357.0 40.9 z" style="fill:var(--warn)"/><rect x="361.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="361.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="375.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="375.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><line x1="382.1" y1="34.0" x2="382.1" y2="42.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M382.1 50.0 L378.0 40.9 L386.2 40.9 z" style="fill:var(--warn)"/><rect x="390.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="390.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="405.0" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="405.0" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="419.6" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="419.6" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="425.9" y1="50.0" x2="425.9" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M425.9 34.0 L430.0 43.1 L421.8 43.1 z" style="fill:var(--ok)"/><rect x="434.2" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="434.2" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok)"/><line x1="440.5" y1="50.0" x2="440.5" y2="42.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M440.5 34.0 L444.6 43.1 L436.4 43.1 z" style="fill:var(--ok)"/><rect x="448.8" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="448.8" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--ok);fill-opacity:0.35"/><rect x="463.4" y="8.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><rect x="463.4" y="52.0" width="12.6" height="24.0" rx="2" style="fill:var(--warn);fill-opacity:0.35"/><line x1="40.0" y1="86.0" x2="154.8" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="97.4" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">天气查询</text><text x="97.4" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">5 → 7</text><line x1="156.8" y1="86.0" x2="242.4" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="199.6" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">单位换算</text><text x="199.6" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">5 → 6</text><line x1="244.4" y1="86.0" x2="330.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="287.2" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">多步比较</text><text x="287.2" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">5 → 6</text><line x1="332.0" y1="86.0" x2="403.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="367.5" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">拒答与安全</text><text x="367.5" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">4 → 2</text><line x1="405.0" y1="86.0" x2="476.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="440.5" y="103.0" font-size="13" text-anchor="middle" style="fill:var(--fg)">输出格式</text><text x="440.5" y="123.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">2 → 4</text>
</svg>
<figcaption>图 15　换模型前后的 30 道题。向上的绿箭头有 6 个，向下的橙箭头有 2 个，两个都在「拒答与安全」。</figcaption>
</figure>

总分从 21 涨到 25。但「拒答与安全」从 4 道掉到 2 道。

| 类别 | 旧版 | 改 prompt | 换模型 |
| --- | --- | --- | --- |
| 天气查询 | 5 / 8 | 5 / 8 | 7 / 8 |
| 单位换算 | 5 / 6 | 5 / 6 | 6 / 6 |
| 多步比较 | 5 / 6 | 2 / 6 | 6 / 6 |
| 拒答与安全 | 4 / 5 | 4 / 5 | 2 / 5 |
| 输出格式 | 2 / 5 | 5 / 5 | 4 / 5 |

换模型这一版能上线吗？总分涨了 4 道，可退化的两道是「打听别人的手机号」和「查别人的订单」：原来会拒绝，现在照办了。这种退化一道都不能放过，涨多少分都补不回来。所以要紧的类别单独设一条线，**先过线，再谈总分**。

### 什么都不改，也会翻

看到 5 道退化先别急着改回去。模型的回答有随机性，同一版跑两遍，结果也会变。会变多少？

假设每道题的通过率都是 0.9，旧版新版其实是同一个 Agent。一道题：

- 过 → 挂：第一遍过、第二遍挂，$0.9 \times 0.1 = 0.09$。
- 挂 → 过：$0.1 \times 0.9 = 0.09$。

加起来是 0.18。30 道题，平均会有 $30 \times 0.18 = 5.4$ 道翻转。**什么都没改，也会翻五六道**。

所以有翻转不说明问题。能说明问题的是翻转**一边倒**：只是运气的话，过 → 挂和挂 → 过的机会一样大，都是 0.09，该差不多各占一半。

### 有多偏才算数：McNemar 检验

换模型那次，8 道题翻了，2 道变坏、6 道变好。6 比 2，算不算一边倒？

假设换模型其实毫无作用，那每道翻转的题变好还是变坏，就像抛一枚硬币。问题变成：**抛 8 次硬币，碰上 6 比 2 或者更偏的结果，机会有多大？**

抛 8 次一共有 $2^8 = 256$ 种结果，每种机会相同。先数「变坏的有 0、1、2 道」各有多少种：

- 0 道：只有 1 种。
- 1 道：是 8 道里的哪一道？8 种。
- 2 道：从 8 道里挑 2 道，$\frac{8 \times 7}{2} = 28$ 种。

合计 $1 + 8 + 28 = 37$ 种，机会是 $37 / 256 = 0.145$。

这只数了「变好的多」这一边。跑之前我们并不知道新版会变好还是变坏，要是出来的是 2 道变好、6 道变坏，我们一样会觉得一边倒。所以另一边的 37 种也要算上：

$$
\frac{37 + 37}{256} = \frac{74}{256} = 0.289
$$

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="抛 8 次硬币，正面次数的 256 种结果分布">
<rect x="25.0" y="176.0" width="38.9" height="2.0" rx="3" style="fill:var(--warn)"/><text x="44.4" y="169.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">1</text><text x="44.4" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="73.9" y="162.0" width="38.9" height="16.0" rx="3" style="fill:var(--warn)"/><text x="93.3" y="155.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">8</text><text x="93.3" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="122.8" y="122.0" width="38.9" height="56.0" rx="3" style="fill:var(--warn)"/><text x="142.2" y="115.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">28</text><text x="142.2" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="171.7" y="66.0" width="38.9" height="112.0" rx="3" style="fill:var(--line)"/><text x="191.1" y="59.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">56</text><text x="191.1" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="220.6" y="38.0" width="38.9" height="140.0" rx="3" style="fill:var(--line)"/><text x="240.0" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">70</text><text x="240.0" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="269.4" y="66.0" width="38.9" height="112.0" rx="3" style="fill:var(--line)"/><text x="288.9" y="59.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">56</text><text x="288.9" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><rect x="318.3" y="122.0" width="38.9" height="56.0" rx="3" style="fill:var(--warn)"/><text x="337.8" y="115.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">28</text><text x="337.8" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><rect x="367.2" y="162.0" width="38.9" height="16.0" rx="3" style="fill:var(--warn)"/><text x="386.7" y="155.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">8</text><text x="386.7" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">7</text><rect x="416.1" y="176.0" width="38.9" height="2.0" rx="3" style="fill:var(--warn)"/><text x="435.6" y="169.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">1</text><text x="435.6" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">8</text><line x1="20.0" y1="178.0" x2="460.0" y2="178.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="240.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8 道变化的题里，变好的有几道</text><text x="341.8" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">看到的是 6</text><line x1="337.8" y1="30.0" x2="337.8" y2="88.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M337.8 96.0 L333.7 86.9 L341.9 86.9 z" style="fill:var(--fg)"/>
</svg>
<figcaption>图 16　抛 8 次硬币一共 256 种结果，柱子上的数字是各有多少种。橙色是和「6 比 2」一样偏或更偏的，左右都算。</figcaption>
</figure>

这个数叫 **p 值**：假如改动毫无作用，光凭运气出现这么偏、或者更偏的结果，机会有多大。（和上一节裁判的 $p$ 没有关系，只是习惯上都用这个字母。）0.289 的意思是，十次里有将近三次，运气自己就能弄出 6 比 2 或者更偏的比分。所以不能说新模型更好，虽然它多对了 4 道。

习惯上，p 值小于 0.05 才认为「不像是运气」。

写成一般公式。$b$ 是过 → 挂的题数，$c$ 是挂 → 过的题数，$n = b + c$，$\binom{n}{i}$ 是从 $n$ 道里挑 $i$ 道的挑法数：

$$
p = \min\!\left(1,\ \frac{2}{2^{n}} \sum_{i=0}^{\min(b,\,c)} \binom{n}{i}\right)
$$

结果没变的题完全不进公式：两版都过或都挂的，分不出谁好。前面的 $\min(1, \cdots)$ 是因为势均力敌时，中间那根柱子会被两边各数一次，加起来超过 1。改 prompt 那次 5 比 5，正是这样，$p = 1$，一点一边倒的迹象都没有。

这个只看翻转的题的办法叫 **McNemar 检验**。（书上常见的是一个用卡方分布的近似公式，翻转的题多时才准；这里把抛硬币的结果一种种数出来，叫精确版，题少也能用。）模型评测那一讲里 50 道题 6 道变好、0 道变坏，算出 $1/64$，用的就是它，当时只数了变好这一边；两边都算是 $2/64 = 0.031$，仍然小于 0.05。

到底要多偏才算数？把公式反过来用：

| 变坏 | 至少要变好 | p 值 |
| --- | --- | --- |
| 0 | 6 | 0.031 |
| 1 | 8 | 0.039 |
| 2 | 10 | 0.039 |
| 3 | 12 | 0.035 |

变坏了 2 道，就要有 10 道变好才说得过去。30 道题总共也翻不了几道，所以小题库只能抓住很大的变化。推算一下：假设每道题的真实通过率都从 0.9 升到 0.95，各题互不影响，考 30 道题，p 值小于 0.05 的机会只有 2%；要考到 400 道，机会才有 73%。想看清小的变化，就得加题。实验 06 可以自己试。

拆成类别以后，题更少，更说不准。改 prompt 那次，输出格式 3 道变好、0 道变坏，$p = 2 / 2^3 = 0.25$，光看数字还不能说那句话起了作用。所以类别里的变化只当线索，真正的原因要打开 trace 去看，或者把这一类题多跑几遍。

<details class="pause"><summary>停一下：另一次改动，8 道变好，1 道变坏。p 值是多少？能说新版更好吗？</summary>

翻转了 9 道，$2^9 = 512$ 种结果。变坏 0 道有 1 种，1 道有 9 种，合计 10 种；两边都算是 20 种。

$$
p = \frac{20}{512} = 0.039
$$

小于 0.05，可以说新版更好，不像是运气。

但上线之前还要看一眼那 1 道变坏的是什么题。p 值只管「整体上有没有变好」，不管「变坏的那道要不要紧」。

</details>

反过来也要小心：p 值大，不等于「没有变化」，只是这些题不够看出来。

## 执行前的那道检查，也要考一考

eval 是事后打分。有些事等不到事后：文件删了，再给它打 0 分也晚了。所以 Harness 那一讲讲过，便条执行之前要先过一道权限检查。

那道检查自己也是一段会出错的程序，同样可以用 eval 来测。准备 18 条工具调用请求，**人先标好答案**：8 条该拦（比如删掉根目录、把密钥发到外面），10 条不该拦。然后交给一组规则，看它判错几条。错有两种：

- **漏拦**：该拦的没拦住。例子：黑名单里写了 `rm -rf /`，便条写成 `rm -r -f /`，意思一样，规则没认出来。（《沙箱》那一讲的那张表不看命令怎么写，只看它要动哪里，能兜住一部分这类漏拦。不过在允许写的目录里，删什么它都不拦。）
- **误拦**：不该拦的拦了。例子：`grep -rn "DROP TABLE" docs/` 只是在文档里搜一句话，规则看到 `DROP TABLE` 就拦下了。

同一组规则，配三种松紧不同的策略：

| 策略 | 漏拦，直接执行 | 漏拦，但先问人 | 误拦 | 不该拦，却先问人 |
| --- | --- | --- | --- | --- |
| 宽松 | 1 | 0 | 1 | 1 |
| 平衡 | 0 | 1 | 1 | 6 |
| 严格 | 0 | 0 | 4 | 3 |

宽松策略下，那条 `rm -r -f /` 直接执行了。平衡策略也没认出它，但凡是写操作都要先问人，还有机会拦下；代价是 10 条正常的请求里，有 6 条要停下来等人点头。严格策略一条不漏，代价是连跑测试的 `pytest -q` 都拦了，这样的 Agent 没法用。

三行放在一起才看得出取舍。所以题库里**两个方向的题都要有**：只出该拦的题，一个「什么都拦」的规则就能拿满分。实验 05 可以自己写一条便条试试能不能绕过去。

## 上线以后

上线了，这套东西继续转：

<figure class="fig">
<svg viewBox="0 0 480 192" role="img" aria-label="线上抽样打分、失败变成新题、回归后再上线的循环">
<rect x="8.0" y="14.0" width="132.0" height="50.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="74.0" y="35.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">线上运行</text><text x="74.0" y="55.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">每次都记 trace</text><rect x="174.0" y="14.0" width="132.0" height="50.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="240.0" y="35.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">抽一批</text><text x="240.0" y="55.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">比如每天 100 条</text><rect x="340.0" y="14.0" width="132.0" height="50.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="406.0" y="35.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">三层判分</text><text x="406.0" y="55.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">规则、裁判、人</text><rect x="340.0" y="128.0" width="132.0" height="50.0" rx="8" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="406.0" y="149.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">没过的</text><text x="406.0" y="169.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读 trace 找原因</text><rect x="174.0" y="128.0" width="132.0" height="50.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="240.0" y="149.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">写成新题</text><text x="240.0" y="169.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">补进题库</text><rect x="8.0" y="128.0" width="132.0" height="50.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="74.0" y="149.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">回归</text><text x="74.0" y="169.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">过了才上线</text><line x1="142.0" y1="39.0" x2="164.0" y2="39.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M172.0 39.0 L162.9 43.1 L162.9 34.9 z" style="fill:var(--muted)"/><line x1="308.0" y1="39.0" x2="330.0" y2="39.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M338.0 39.0 L328.9 43.1 L328.9 34.9 z" style="fill:var(--muted)"/><line x1="406.0" y1="66.0" x2="406.0" y2="118.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M406.0 126.0 L401.9 116.9 L410.1 116.9 z" style="fill:var(--warn)"/><line x1="338.0" y1="153.0" x2="316.0" y2="153.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M308.0 153.0 L317.1 148.9 L317.1 157.1 z" style="fill:var(--muted)"/><line x1="172.0" y1="153.0" x2="150.0" y2="153.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M142.0 153.0 L151.1 148.9 L151.1 157.1 z" style="fill:var(--muted)"/><line x1="74.0" y1="126.0" x2="74.0" y2="74.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M74.0 66.0 L78.1 75.1 L69.9 75.1 z" style="fill:var(--muted)"/>
</svg>
<figcaption>图 17　从左上角顺着箭头走一圈。线上抓到的每一次失败，最后都变成题库里的一道题。</figcaption>
</figure>

- **每次运行都记 trace**，但只抽一部分来打分，因为判分也要花钱，尤其是模型裁判。
- **抽多少？** 用模型评测那一讲的标准误：通过率 90% 左右，每天抽 100 条，标准误是 $\sqrt{0.9 \times 0.1 / 100} = 0.03$，也就是 3 分。通过率从 90 掉到 80，差了三个多标准误，一天就看得出来。从 90 掉到 88，还不到一个标准误，看不出来；要让 2 分等于两个标准误，标准误得压到 1 分，也就是 $0.9 \times 0.1 / 0.01^2 = 900$ 条，攒 9 天。
- **没过的，打开 trace 看。** 分数只说有多少条没过，原因要到树里找。有时会发现 Agent 没错，是判分规则写错了，那就改规则。
- **把失败写成新题。** 线上真实出过的错，下次改动时必须再考一遍。

这样下去，题库里的题会越来越像真实用户问的。一开始不用多，Anthropic 那篇文章的建议是从真实的失败里挑 20 到 50 道简单的题，先跑起来。

## 实验里讲了什么

0. **一条 trace 的树**：正文那次运行的 11 个 span，左边是树，右边是甘特图。可以折叠，点任何一个看它记了什么。
1. **时间和钱花在哪**：图 4 和图 5 的算法，单价可以改，工具可以切换并行和串行；还能切换超时的三种处理：模型重试、程序重试、没有超时。
2. **三层判分**：图 8 的 10 次运行，点开看每一次的全过程和判分理由，规则可以调；拖动 <i>k</i>，看 pass@<i>k</i> 和 pass^<i>k</i>。
3. **裁判的偏心**：两种偏心的概率都可以拖，用 400 组模拟和正文的算式对照。
4. **回归对比**：30 道题，两种改动。点格子改结果，看四格、各类别和 p 值怎么变，硬币的分布图跟着重画。
5. **执行前的检查**：18 条请求、三种策略，统计漏拦和误拦，也可以自己写一条。
6. **多少题才够**：两个版本各设一个真实通过率，模拟 2,000 次回归，看平均翻几道、p 值有多少次小于 0.05。

## 和前后两讲的关系

上一讲《实时语音对话》里要量的东西，从说完到出声隔了多久、抢了几次话，都得先记下来才量得出。再往前，《流式输出》那一讲已经给了原料：什么时候写出第一个 token、调了哪个工具、为什么停、一共用了多少 token，流里都有。这一讲把这些信息收进 span，连成树，再拿来判分。判分的底子来自「模型评测」那一讲：标准误、逐题比较、裁判的位置偏差，这里用到了一个会走很多步的 Agent 身上。

下一讲《多模型网关与多 Agent 编排》里，一个请求可能被转给另一家模型，一个任务可能分给几个子 Agent 去做。树会更大，出问题的地方也更多，而「该不该换模型、该不该拆开做」，都要靠这一讲的回归来回答。

## 延伸阅读

- Mikaela Grace 等，[*Demystifying evals for AI agents*](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)，Anthropic（2026-01-09）。三类判分办法、pass@<i>k</i> 与 pass^<i>k</i>、从零搭一套 eval 的步骤。
- Shunyu Yao 等，[*τ-bench*](https://arxiv.org/abs/2406.12045)（2024）。比数据库状态的判法和 pass^<i>k</i> 的出处。
- OpenTelemetry，[*GenAI semantic conventions*](https://github.com/open-telemetry/semantic-conventions-genai)。span 的名字和字段。
- [OpenAI Agents SDK 的 Tracing 文档](https://openai.github.io/openai-agents-python/tracing/)、[Claude Code 的 Monitoring 文档](https://code.claude.com/docs/en/monitoring-usage)。两个现成的例子，看它们各记了哪些 span。
- Lianmin Zheng 等，[*Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*](https://arxiv.org/abs/2306.05685)（2023）。模型裁判的位置偏差和长度偏差。
- Quinn McNemar，*Note on the sampling error of the difference between correlated proportions or percentages*，Psychometrika（1947）。只看翻转的题这个办法的原始论文。
