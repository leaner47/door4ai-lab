---
title: "Agent Loop：为什么一个 while 循环就是 Agent"
description: "工具调用那一讲只走了一个来回。把它放进一个 while 循环，就得到了 Agent。用「北京和上海现在哪个更热？」从头走到尾：循环代码逐行讲，消息数组一圈一圈变长；再用同一组 token 数算出发送总量为什么按圈数的平方增长、prompt cache 能压下来多少；最后是 ReAct、三道兜底、失败重试的概率，以及 workflow 和 agent 的区别。六个实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Agent", "Agent Loop", "ReAct", "工具调用", "Prompt Cache"]
lab: /labs/agent-loop/
series: ai-mastery
order: 105
---

<!-- 本文由 labs-src/agent-loop/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

Agent 没有新部件。它是前面讲过的工具调用，外面套一个 `while` 循环（上一讲里，模型能一连写好几张便条，靠的就是它）：

1. 把到目前为止的全部消息发给模型。
2. 模型的回复里有便条（工具调用），程序就去执行，把结果追加到消息后面，回到第 1 步。
3. 回复里没有便条，说明模型已经在回答了，循环结束。

决定「要不要再查一次」的是模型。执行工具、追加结果、在模型停不下来时强行叫停的，是模型外面的那段程序。

这一讲用一个问题走到底：**「北京和上海现在哪个更热？」** 工具还是《大模型怎么调用工具》里那个 `get_weather(city)`，一次只能查一个城市。

## 一个来回不够用

工具调用那一讲的问题是「上海现在天气怎么样？」，走了一个来回：模型写便条，程序执行，模型读到结果，回答。如果把程序就写成这固定的三步，换成今天的问题会怎样？

模型写便条查北京，程序查到 19 ℃，模型拿着这一个气温就得回答。上海的气温它没查过，只能编。

那把程序改成固定查两次？下一个用户问三个城市，又不够了；再下一个用户问「水的沸点是多少」，一次都不用查。看三个问题各要查几次：

| 用户的问题 | 要查几次 | 要调模型几次 |
| --- | --- | --- |
| 水的沸点是多少？ | 0 | 1 |
| 上海现在天气怎么样？ | 1 | 2 |
| 北京和上海现在哪个更热？ | 2 | 3 |

最后一列总比前一列多 1，因为查完之后，还要再调一次模型来写回答。

问题在于：**写程序的时候，不知道用户会问哪一种。** 要查几次，得读懂问题才知道，而读懂问题的是模型。所以程序不能写死次数，只能写成：「只要模型还在写便条，就再来一圈。」在代码里，「只要……就再来一次」就是 `while`。

## 循环的代码

先是准备工作：连上模型，写好工具函数。这一段和循环无关，扫一眼就行（代码怎么一行行读，见《读懂代码》那一讲）。

```python
import json
import anthropic

client = anthropic.Anthropic()    # API key 从环境变量里读

WEATHER = {    # 示例数据；真的程序在这里请求天气接口
    "北京": {"temperature": 19, "unit": "C", "condition": "小雨", "humidity": 86},
    "上海": {"temperature": 24, "unit": "C", "condition": "多云", "humidity": 71},
}

def run_tool(name, args):
    if name == "get_weather":
        city = args["city"]
        return json.dumps({"city": city, **WEATHER[city]}, ensure_ascii=False)
    return json.dumps({"error": f"没有叫 {name} 的工具"}, ensure_ascii=False)
```

真正的 Agent 是下面这一段。`TOOLS` 就是工具调用那一讲「API 里长什么样」一节的 `tools` 字段：`get_weather` 的名字、说明、参数。

```python
messages = [{"role": "user", "content": "北京和上海现在哪个更热？"}]    # ①

while True:
    out = client.messages.create(    # ②
        model="claude-sonnet-5-6", max_tokens=1024,
        tools=TOOLS, messages=messages)
    messages.append({"role": "assistant", "content": out.content})    # ③
    if out.stop_reason != "tool_use":    # ④
        break
    results = []
    for block in out.content:    # ⑤
        if block.type == "tool_use":
            text = run_tool(block.name, block.input)
            results.append({"type": "tool_result",
                            "tool_use_id": block.id, "content": text})
    messages.append({"role": "user", "content": results})    # ⑥

print(out.content[-1].text)
```

按序号逐行看：

- **① 消息数组。** `messages` 是一个列表，开始时只有一条：用户的问题。整个过程中它只会变长，不会改动已有的内容。
- **② 调一次模型。** 把工具清单和**整个** `messages` 发出去，拿回模型的回复 `out`。
- **③ 把回复追加进数组。** 不管回复里是便条还是答案，先原样记下来。
- **④ 要不要停。** 工具调用那一讲说过，模型写了便条，`stop_reason` 就是 `tool_use`。不是 `tool_use`，说明没有便条要办，`break` 跳出循环。
- **⑤ 执行工具。** 从回复里挑出每一张便条，按名字和参数调用真正的函数。用 `for` 是因为一次回复里可能有好几张便条。`tool_use_id` 照抄便条上的编号，让模型知道哪个结果对应哪张便条。
- **⑥ 把结果追加进数组。** 然后回到 `while True`，再转一圈。

把这六步画成图：

<figure class="fig">
<svg viewBox="0 0 480 322" role="img" aria-label="循环的流程图：把整个数组发给模型，有便条就执行并追加结果再转一圈，没有便条就退出">
<rect x="10.0" y="57.0" width="460.0" height="257.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:5 5"/><text x="460.0" y="304.0" font-size="14" text-anchor="end" style="fill:var(--muted)">模型外面的程序</text><rect x="150.0" y="11.0" width="200.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="250.0" y="35.5" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">模型写出回复</text><rect x="150.0" y="103.0" width="200.0" height="38.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:2"/><text x="250.0" y="127.5" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--fg)">④ 有便条吗？</text><rect x="150.0" y="181.0" width="200.0" height="38.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="250.0" y="205.5" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--ok)">⑤ 程序执行工具</text><rect x="150.0" y="259.0" width="200.0" height="38.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:2"/><text x="250.0" y="283.5" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--fg)">⑥ 结果追加进数组</text><line x1="250.0" y1="49.0" x2="250.0" y2="95.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M250.0 103.0 L245.9 93.9 L254.1 93.9 z" style="fill:var(--muted)"/><text x="260.0" y="80.0" font-size="14" text-anchor="start" style="fill:var(--muted)">③ 回复追加进数组</text><line x1="250.0" y1="141.0" x2="250.0" y2="173.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M250.0 181.0 L245.9 171.9 L254.1 171.9 z" style="fill:var(--muted)"/><text x="260.0" y="165.0" font-size="14" text-anchor="start" style="fill:var(--muted)">有</text><line x1="250.0" y1="219.0" x2="250.0" y2="251.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M250.0 259.0 L245.9 249.9 L254.1 249.9 z" style="fill:var(--muted)"/><line x1="150.0" y1="278.0" x2="34.0" y2="278.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><line x1="34.0" y1="278.0" x2="34.0" y2="30.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><line x1="33.0" y1="30.0" x2="142.0" y2="30.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M150.0 30.0 L140.9 34.1 L140.9 25.9 z" style="fill:var(--muted)"/><line x1="34.0" y1="4.0" x2="34.0" y2="19.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M34.0 27.0 L29.9 17.9 L38.1 17.9 z" style="fill:var(--muted)"/><text x="44.0" y="17.0" font-size="14" text-anchor="start" style="fill:var(--muted)">① 用户的问题</text><text x="44.0" y="172.0" font-size="14" text-anchor="start" style="fill:var(--muted)">② 把整个</text><text x="44.0" y="192.0" font-size="14" text-anchor="start" style="fill:var(--muted)">数组发给</text><text x="44.0" y="212.0" font-size="14" text-anchor="start" style="fill:var(--muted)">模型</text><line x1="350.0" y1="122.0" x2="376.0" y2="122.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M384.0 122.0 L374.9 126.1 L374.9 117.9 z" style="fill:var(--warn)"/><text x="366.0" y="112.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">没有</text><rect x="384.0" y="103.0" width="78.0" height="38.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="423.0" y="127.5" font-size="15" text-anchor="middle" font-weight="600"  style="fill:var(--warn)">退出</text>
</svg>
<figcaption>图 1　序号和代码里的一一对应。左边那条一直往上的灰线就是「再转一圈」。虚线框里全是程序做的事，模型只负责最上面那一格。</figcaption>
</figure>

去掉空行和准备工作，循环只有十几行。Agent = 模型 + 工具 + 这个循环，再没有别的了。下面让它真的跑起来，一圈一圈看 `messages` 里有什么。

## 第 1 圈：查北京

进入循环时，数组里只有第 1 条：

```json
{"role": "user", "content": "北京和上海现在哪个更热？"}
```

第 ② 行把它发给模型。模型读完，发现要比较两个城市，而手上一个气温都没有，于是写了一张查北京的便条。第 ③ 行把这条回复追加进数组，成为第 2 条（编号 `toolu_01` 是示意，真实的编号长得多）：

```json
{"role": "assistant", "content": [
  {"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "北京"}}
]}
```

<figure class="fig">
<svg viewBox="0 0 480 148" role="img" aria-label="第 1 圈模型写完之后的消息数组">
<text x="44.0" y="21.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">第 1 圈发出去：176 + 17 = 193 token</text><path d="M36 34 H28 V104 H36" style="stroke:var(--warn);stroke-width:2;fill:none"/><rect x="44.0" y="34.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="55.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--muted)">程序</text><text x="96.0" y="55.0" font-size="15" text-anchor="start" style="fill:var(--fg)">系统提示和工具清单</text><text x="462.0" y="55.0" font-size="14" text-anchor="end" style="fill:var(--muted)">176</text><rect x="44.0" y="72.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="93.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">用户</text><text x="96.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京和上海现在哪个更热？</text><text x="462.0" y="93.0" font-size="14" text-anchor="end" style="fill:var(--muted)">17</text><rect x="44.0" y="110.0" width="428.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2.4"/><text x="22.0" y="131.0" font-size="16" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">③</text><text x="54.0" y="131.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">模型</text><text x="96.0" y="131.0" font-size="15" text-anchor="start" style="fill:var(--fg)">便条：查北京</text><text x="462.0" y="131.0" font-size="14" text-anchor="end" style="fill:var(--muted)">21</text>
</svg>
<figcaption>图 2　第 1 圈，模型写完。橙色括号圈住的是这一圈发给模型的内容，蓝框是模型刚写的、由第 ③ 行追加进来的那一条。右边的数字是 token 数。</figcaption>
</figure>

图里最上面那行「系统提示和工具清单」不在 `messages` 里，是单独的字段，但每次请求都要带上，所以画在一起。它的 176 个 token 就是工具调用那一讲数过的那段。用户的问题连同对话模板的标记是 17 个，合起来第 1 圈发出去 $176 + 17 = 193$ 个 token。（数法也和那一讲一样：按 Qwen 那种对话模板写成一串，再用分词器数。换一家模型，这些数字会变，后面的规律不变。）

第 ④ 行检查：`stop_reason` 是 `tool_use`，不停。第 ⑤ 行执行 `get_weather("北京")`。第 ⑥ 行把结果追加进去，成为第 3 条：

```json
{"role": "user", "content": [
  {"type": "tool_result", "tool_use_id": "toolu_01",
   "content": "{\"city\": \"北京\", \"temperature\": 19, \"unit\": \"C\", \"condition\": \"小雨\", \"humidity\": 86}"}
]}
```

<figure class="fig">
<svg viewBox="0 0 480 186" role="img" aria-label="第 1 圈程序填完结果之后的消息数组">
<text x="44.0" y="21.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">第 1 圈发出去：176 + 17 = 193 token</text><path d="M36 34 H28 V104 H36" style="stroke:var(--warn);stroke-width:2;fill:none"/><rect x="44.0" y="34.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="55.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--muted)">程序</text><text x="96.0" y="55.0" font-size="15" text-anchor="start" style="fill:var(--fg)">系统提示和工具清单</text><text x="462.0" y="55.0" font-size="14" text-anchor="end" style="fill:var(--muted)">176</text><rect x="44.0" y="72.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="93.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">用户</text><text x="96.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京和上海现在哪个更热？</text><text x="462.0" y="93.0" font-size="14" text-anchor="end" style="fill:var(--muted)">17</text><rect x="44.0" y="110.0" width="428.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2.4"/><text x="22.0" y="131.0" font-size="16" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">③</text><text x="54.0" y="131.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">模型</text><text x="96.0" y="131.0" font-size="15" text-anchor="start" style="fill:var(--fg)">便条：查北京</text><text x="462.0" y="131.0" font-size="14" text-anchor="end" style="fill:var(--muted)">21</text><rect x="44.0" y="148.0" width="428.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2.4"/><text x="22.0" y="169.0" font-size="16" text-anchor="middle" font-weight="600"  style="fill:var(--ok)">⑥</text><text x="54.0" y="169.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--ok)">工具</text><text x="96.0" y="169.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京 19 ℃，小雨，湿度 86%</text><text x="462.0" y="169.0" font-size="14" text-anchor="end" style="fill:var(--muted)">44</text>
</svg>
<figcaption>图 3　第 1 圈，程序执行完。比图 2 只多了绿框那一条：工具的结果，由第 ⑥ 行追加。</figcaption>
</figure>

第 1 圈结束。数组从 1 条变成 3 条：模型写了一条，程序填了一条。

## 第 2 圈：查上海

回到第 ② 行。这次发出去的是**现在的整个数组**，3 条全发。为什么不能只发新的那条「北京 19 ℃」？

因为模型不记得上一圈。Token 那一讲说过，模型是一个函数：读进一串 token，输出下一个 token 的概率，参数在回答问题时不会变。上一圈算完，它身上什么都没留下。它这一圈能知道「用户问了什么」「我刚才查了北京」，全靠程序把这些内容原样再发一遍。

所以第 2 圈发出去的是：第 1 圈发过的 193 个，加上便条 21 个，加上结果 44 个，一共 $193 + 21 + 44 = 258$ 个 token。（结果的 44 个里，JSON 正文占 31 个，其余是 `<tool_response>` 这类标记。）

模型从头读一遍：问题要比较两个城市，北京已经有了，还缺上海。它写第二张便条，程序执行，数组又多了两条：

```json
{"role": "assistant", "content": [
  {"type": "tool_use", "id": "toolu_02", "name": "get_weather", "input": {"city": "上海"}}
]}
{"role": "user", "content": [
  {"type": "tool_result", "tool_use_id": "toolu_02",
   "content": "{\"city\": \"上海\", \"temperature\": 24, \"unit\": \"C\", \"condition\": \"多云\", \"humidity\": 71}"}
]}
```

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="第 2 圈结束时的消息数组">
<text x="44.0" y="21.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">第 2 圈发出去：176 + 17 + 21 + 44 = 258 token</text><path d="M36 34 H28 V180 H36" style="stroke:var(--warn);stroke-width:2;fill:none"/><rect x="44.0" y="34.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="55.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--muted)">程序</text><text x="96.0" y="55.0" font-size="15" text-anchor="start" style="fill:var(--fg)">系统提示和工具清单</text><text x="462.0" y="55.0" font-size="14" text-anchor="end" style="fill:var(--muted)">176</text><rect x="44.0" y="72.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="93.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">用户</text><text x="96.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京和上海现在哪个更热？</text><text x="462.0" y="93.0" font-size="14" text-anchor="end" style="fill:var(--muted)">17</text><rect x="44.0" y="110.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="131.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">模型</text><text x="96.0" y="131.0" font-size="15" text-anchor="start" style="fill:var(--fg)">便条：查北京</text><text x="462.0" y="131.0" font-size="14" text-anchor="end" style="fill:var(--muted)">21</text><rect x="44.0" y="148.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="169.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--ok)">工具</text><text x="96.0" y="169.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京 19 ℃，小雨，湿度 86%</text><text x="462.0" y="169.0" font-size="14" text-anchor="end" style="fill:var(--muted)">44</text><rect x="44.0" y="186.0" width="428.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2.4"/><text x="22.0" y="207.0" font-size="16" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">③</text><text x="54.0" y="207.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">模型</text><text x="96.0" y="207.0" font-size="15" text-anchor="start" style="fill:var(--fg)">便条：查上海</text><text x="462.0" y="207.0" font-size="14" text-anchor="end" style="fill:var(--muted)">21</text><rect x="44.0" y="224.0" width="428.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2.4"/><text x="22.0" y="245.0" font-size="16" text-anchor="middle" font-weight="600"  style="fill:var(--ok)">⑥</text><text x="54.0" y="245.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--ok)">工具</text><text x="96.0" y="245.0" font-size="15" text-anchor="start" style="fill:var(--fg)">上海 24 ℃，多云，湿度 71%</text><text x="462.0" y="245.0" font-size="14" text-anchor="end" style="fill:var(--muted)">44</text>
</svg>
<figcaption>图 4　第 2 圈。看橙色括号：第 1 圈新增的两条，这一圈也要一起发出去。</figcaption>
</figure>

## 第 3 圈：回答

第三次发出整个数组，$258 + 21 + 44 = 323$ 个 token。这一次两个气温都在里面了，模型不用再查，直接写回答：

```json
{"role": "assistant", "content": [
  {"type": "text", "text": "上海更热：上海 24 ℃，北京 19 ℃，高 5 ℃。"}
]}
```

<figure class="fig">
<svg viewBox="0 0 480 328" role="img" aria-label="第 3 圈模型直接回答，循环退出">
<text x="44.0" y="21.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">第 3 圈发出去：176 + 17 + 21 + 44 + 21 + 44 = 323 token</text><path d="M36 34 H28 V256 H36" style="stroke:var(--warn);stroke-width:2;fill:none"/><rect x="44.0" y="34.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="55.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--muted)">程序</text><text x="96.0" y="55.0" font-size="15" text-anchor="start" style="fill:var(--fg)">系统提示和工具清单</text><text x="462.0" y="55.0" font-size="14" text-anchor="end" style="fill:var(--muted)">176</text><rect x="44.0" y="72.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="93.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">用户</text><text x="96.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京和上海现在哪个更热？</text><text x="462.0" y="93.0" font-size="14" text-anchor="end" style="fill:var(--muted)">17</text><rect x="44.0" y="110.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="131.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">模型</text><text x="96.0" y="131.0" font-size="15" text-anchor="start" style="fill:var(--fg)">便条：查北京</text><text x="462.0" y="131.0" font-size="14" text-anchor="end" style="fill:var(--muted)">21</text><rect x="44.0" y="148.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="169.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--ok)">工具</text><text x="96.0" y="169.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京 19 ℃，小雨，湿度 86%</text><text x="462.0" y="169.0" font-size="14" text-anchor="end" style="fill:var(--muted)">44</text><rect x="44.0" y="186.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="207.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">模型</text><text x="96.0" y="207.0" font-size="15" text-anchor="start" style="fill:var(--fg)">便条：查上海</text><text x="462.0" y="207.0" font-size="14" text-anchor="end" style="fill:var(--muted)">21</text><rect x="44.0" y="224.0" width="428.0" height="32.0" rx="6" style="fill:var(--line);fill-opacity:0.38"/><text x="54.0" y="245.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--ok)">工具</text><text x="96.0" y="245.0" font-size="15" text-anchor="start" style="fill:var(--fg)">上海 24 ℃，多云，湿度 71%</text><text x="462.0" y="245.0" font-size="14" text-anchor="end" style="fill:var(--muted)">44</text><rect x="44.0" y="262.0" width="428.0" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2.4"/><text x="22.0" y="283.0" font-size="16" text-anchor="middle" font-weight="600"  style="fill:var(--accent)">③</text><text x="54.0" y="283.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">模型</text><text x="96.0" y="283.0" font-size="15" text-anchor="start" style="fill:var(--fg)">上海更热：上海 24 ℃，北京 19 ℃，高 5 ℃。</text><text x="462.0" y="283.0" font-size="14" text-anchor="end" style="fill:var(--muted)">20</text><text x="22.0" y="317.0" font-size="16" text-anchor="middle" font-weight="600"  style="fill:var(--warn)">④</text><text x="54.0" y="317.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">没有便条，退出循环</text>
</svg>
<figcaption>图 5　第 3 圈。模型写的这一条里没有便条，第 ④ 行判断成立，循环退出。</figcaption>
</figure>

这条回复里没有便条，`stop_reason` 是 `end_turn`。第 ④ 行的条件成立，`break`，程序把这句话显示给用户。

总结一下这次运行：3 圈，调了 3 次模型，执行了 2 次工具，数组最后有 6 条。没有哪一行代码写着「要查两次」，两次是模型一圈一圈决定出来的。

<details class="pause"><summary>停一下：同一段代码不改，用户问「水的沸点是多少？」，循环会转几圈？数组最后有几条？</summary>

转 1 圈。第 ② 行发出问题，模型自己知道答案，直接写「标准大气压下是 100 ℃」，没有便条。第 ③ 行把它追加进去，第 ④ 行就 `break` 了，第 ⑤、⑥ 行一次都没执行。数组最后有 2 条：问题和回答。

所以「普通聊天」只是这个循环转 1 圈的特例。

</details>

<details class="pause"><summary>停一下：工具调用那一讲说过，模型可以在一次回复里连写几张便条。如果它第 1 圈就把北京和上海两张便条一起写了，会少发多少 token？</summary>

查北京和查上海互不依赖，真实的模型很可能就会这么做（上面让它一次写一张，是为了把循环看清楚）。这时第 ⑤ 行的 `for` 执行两次，两个结果一起放进第 ⑥ 行追加的那条消息里。

第 1 圈照样发 193 个。第 2 圈在它后面多了两样东西：两张便条，$2 \times 21 = 42$ 个；两个结果，80 个。结果不是 $2 \times 44 = 88$ 个，因为两个结果装在同一条消息里，对话标记只写一遍，省了 8 个。所以第 2 圈发 $193 + 42 + 80 = 315$ 个，模型读完直接回答。一共 2 圈，$193 + 315 = 508$ 个 token。

一次写一张时是 $193 + 258 + 323 = 774$ 个。少了 $774 - 508 = 266$ 个，因为少转了一圈，就少重发了一遍前面的内容。

</details>

## 每一圈都从头发：账怎么算

把三圈发出去的量并排放在一起：

<figure class="fig">
<svg viewBox="0 0 480 206" role="img" aria-label="三圈各自发出去的 token">
<text x="8.0" y="32.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 圈</text><rect x="66.0" y="12.0" width="197.2" height="28.0" rx="3" style="fill:var(--line)"/><text x="164.6" y="31.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">193</text><text x="271.2" y="32.0" font-size="16" text-anchor="start" font-weight="600"  style="fill:var(--warn)">193</text><text x="8.0" y="78.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 2 圈</text><rect x="66.0" y="58.0" width="197.2" height="28.0" rx="3" style="fill:var(--line)"/><text x="164.6" y="77.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">193</text><rect x="264.7" y="58.0" width="20.0" height="28.0" rx="3" style="fill:var(--accent)"/><rect x="286.1" y="58.0" width="43.5" height="28.0" rx="3" style="fill:var(--ok)"/><text x="337.6" y="78.0" font-size="16" text-anchor="start" font-weight="600"  style="fill:var(--warn)">258</text><text x="8.0" y="124.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 3 圈</text><rect x="66.0" y="104.0" width="197.2" height="28.0" rx="3" style="fill:var(--line)"/><text x="164.6" y="123.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">193</text><rect x="264.7" y="104.0" width="20.0" height="28.0" rx="3" style="fill:var(--accent)"/><rect x="286.1" y="104.0" width="43.5" height="28.0" rx="3" style="fill:var(--ok)"/><rect x="331.1" y="104.0" width="20.0" height="28.0" rx="3" style="fill:var(--accent)"/><rect x="352.5" y="104.0" width="43.5" height="28.0" rx="3" style="fill:var(--ok)"/><text x="404.0" y="124.0" font-size="16" text-anchor="start" font-weight="600"  style="fill:var(--warn)">323</text><text x="8.0" y="168.0" font-size="15" text-anchor="start" style="fill:var(--fg)">合计</text><text x="66.0" y="168.0" font-size="16" text-anchor="start" font-weight="600"  style="fill:var(--warn)">193 + 258 + 323 = 774 token</text><rect x="8.0" y="183.0" width="13.0" height="13.0" rx="2" style="fill:var(--line)"/><text x="27.0" y="194.5" font-size="14" text-anchor="start" style="fill:var(--muted)">系统提示 + 问题</text><rect x="158.0" y="183.0" width="13.0" height="13.0" rx="2" style="fill:var(--accent)"/><text x="177.0" y="194.5" font-size="14" text-anchor="start" style="fill:var(--muted)">便条 21</text><rect x="258.0" y="183.0" width="13.0" height="13.0" rx="2" style="fill:var(--ok)"/><text x="277.0" y="194.5" font-size="14" text-anchor="start" style="fill:var(--muted)">结果 44</text>
</svg>
<figcaption>图 6　三圈各发出去多少。每往下一行，右边就多一段蓝加绿（65 个），左边已经发过的部分原样再发一遍。</figcaption>
</figure>

最后一圈只有 323 个 token，但三圈加起来发了 774 个。灰色那 193 个发了 3 遍，查北京的那段发了 2 遍。圈数多了会怎样？先把规律写成公式。

### 第 $i$ 圈发多少

给三个量起名字：

- $c_0$：第 1 圈发的量，也就是系统提示、工具清单和问题。这里 $c_0 = 193$。
- $m$：模型每圈写的便条，这里 $m = 21$。
- $k$：每圈的工具结果（连同标记），这里 $k = 44$。

每转一圈，数组多出一张便条和一个结果，合起来记作 $d$：

$$
d = m + k = 21 + 44 = 65
$$

第 1 圈发 $c_0$，第 2 圈发 $c_0 + d$，第 3 圈发 $c_0 + 2d$。第几圈，就多发「圈数减 1」份。第 $i$ 圈发的量记作 $c_i$：

$$
c_i = c_0 + (i - 1)\,d
$$

用第 3 圈验算：$193 + 2 \times 65 = 323$，对得上。

### $n$ 圈一共发多少

把第 1 圈到第 $n$ 圈加起来，记作 $S_n$。每一圈都有一个 $c_0$，$n$ 圈就是 $n\,c_0$。剩下的是多发的份数：第 1 圈 0 份，第 2 圈 1 份，一直到第 $n$ 圈 $n - 1$ 份：

$$
\begin{aligned}
S_n = {}& n\,c_0 \\
&+ d\,\bigl(0 + 1 + 2 + \cdots + (n-1)\bigr)
\end{aligned}
$$

括号里这一串怎么加？拿 5 圈来看，$0 + 1 + 2 + 3 + 4$ 画成格子是一个楼梯：

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="五圈里多发的份数排成楼梯，两个楼梯拼成长方形">
<rect x="63.0" y="151.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><rect x="63.0" y="113.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><rect x="63.0" y="75.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><rect x="63.0" y="37.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><text x="79.0" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="100.0" y="150.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="101.0" y="113.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><rect x="101.0" y="75.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><rect x="101.0" y="37.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><text x="117.0" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="138.0" y="150.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="138.0" y="112.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="139.0" y="75.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><rect x="139.0" y="37.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><text x="155.0" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="176.0" y="150.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="176.0" y="112.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="176.0" y="74.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="177.0" y="37.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:4 3"/><text x="193.0" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><rect x="214.0" y="150.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="214.0" y="112.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="214.0" y="74.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><rect x="214.0" y="36.0" width="34.0" height="34.0" rx="4" style="fill:var(--warn)"/><text x="231.0" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="50.0" y="206.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第</text><text x="258.0" y="206.0" font-size="14" text-anchor="start" style="fill:var(--muted)">圈</text><text x="276.0" y="62.0" font-size="15" text-anchor="start" style="fill:var(--fg)">长方形：5 列 × 4 行</text><text x="276.0" y="86.0" font-size="15" text-anchor="start" style="fill:var(--fg)">一共 20 格</text><text x="276.0" y="122.0" font-size="15" text-anchor="start" style="fill:var(--warn)">橙色正好占一半：</text><text x="276.0" y="146.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">20 ÷ 2 = 10 格</text><text x="60.0" y="22.0" font-size="14" text-anchor="start" style="fill:var(--muted)">一格 = 65 个 token</text>
</svg>
<figcaption>图 7　转 5 圈。橙色：第 1 圈多发 0 份，第 2 圈 1 份……第 5 圈 4 份。虚线是把同样的楼梯倒过来扣上去，正好拼成长方形。</figcaption>
</figure>

两个一样的楼梯拼成一个 5 列、4 行的长方形，一共 20 格，所以一个楼梯是 $20 \div 2 = 10$ 格。直接加也是 $0 + 1 + 2 + 3 + 4 = 10$。

换成 $n$ 圈，长方形是 $n$ 列、$n - 1$ 行，楼梯是它的一半：

$$
0 + 1 + \cdots + (n-1) = \frac{n(n-1)}{2}
$$

放回上面的式子：

$$
S_n = n\,c_0 + d \cdot \frac{n(n-1)}{2}
$$

用 $n = 3$ 验算：

$$
\begin{aligned}
S_3 &= 3 \times 193 + 65 \times \frac{3 \times 2}{2} \\
&= 579 + 195 = 774
\end{aligned}
$$

和三圈直接相加的结果一样。

### 20 圈、50 圈

改一个 bug、查一份资料，转几十圈很平常。假设每圈还是多 65 个 token，转 20 圈：

$$
\begin{aligned}
S_{20} &= 20 \times 193 + 65 \times \frac{20 \times 19}{2} \\
&= 3{,}860 + 65 \times 190 \\
&= 3{,}860 + 12{,}350 = 16{,}210
\end{aligned}
$$

转 50 圈：

$$
\begin{aligned}
S_{50} &= 50 \times 193 + 65 \times \frac{50 \times 49}{2} \\
&= 9{,}650 + 65 \times 1{,}225 \\
&= 9{,}650 + 79{,}625 = 89{,}275
\end{aligned}
$$

第 50 圈那一次请求只有 3,378 个 token，50 圈加起来却是它的 26 倍。

看公式里的两项。前一项 $n\,c_0$ 随圈数成正比，圈数翻倍它就翻倍。后一项里有 $n(n-1)$，$n$ 大的时候差不多就是 $n^2$，圈数翻倍，它变成大约 4 倍。圈数越多，后一项占得越多，所以说**发送总量按圈数的平方增长**。

<details class="pause"><summary>停一下：从 20 圈翻倍到 40 圈，发送总量变成几倍？</summary>

先算 40 圈：$40 \times 193 = 7{,}720$；$40 \times 39 / 2 = 780$，$65 \times 780 = 50{,}700$；加起来 $S_{40} = 58{,}420$。

除以 20 圈的 16,210，是 3.6 倍。只看后一项，是 $780 / 190 = 4.1$ 倍。总量没到 4 倍，是因为前一项只翻了 2 倍，把平均值拉低了一点。

</details>

## Prompt cache：重发的部分打折

每圈重发的内容，和上一圈的开头一字不差。推理服务那一讲讲过，开头完全相同，算出来的 K、V 就完全相同，服务器可以把它们留着，下次直接用，这叫 prefix caching。API 厂商把它做成了计费规则，叫 **prompt cache**：命中的部分按很低的价格收。

2026-12-28 查两家的价目表，Claude Sonnet 5.6 和 GPT-6.2 Sol 正好是同一组价，每百万个输入 token：

| | 价格 | 是原价的几倍 |
| --- | --- | --- |
| 普通输入 | \$2.00 | 1 |
| 第一次写进 cache | \$2.50 | 1.25 |
| 从 cache 里读 | \$0.10 | 0.05 |

写进去比原价贵一点，读出来只要原价的二十分之一。cache 不会一直留着：Claude 默认留 5&nbsp;min，GPT-6.2 Sol 默认留 30&nbsp;min，每读一次就重新计时，所以只要循环还在一圈接一圈地转，它就一直在。表里的写入价就是按这个默认时长收的。（这两家的其他新型号，默认时长的写入也是 1.25 倍，读取在 0.025 到 0.1 倍之间。）

用法上有一处不同：OpenAI 默认就开着；Claude 要在请求里加一个 `cache_control` 字段才会缓存，上面那段循环代码没有加。

### 三圈重新算一遍

规则是：上一圈整个请求已经在 cache 里，这一圈读它，付 0.05 倍；这一圈新增的 $d$ 个写进 cache，付 1.25 倍。（新增的 $d$ 个里包括模型上一圈写的便条：它是上一圈的输出，不在上一圈发出去的内容里，所以这一圈才第一次写进 cache。）把第 1、2、3 圈各折合成多少个原价 token，记作 $b_1$、$b_2$、$b_3$：

$$
\begin{aligned}
b_1 &= 193 \times 1.25 = 241.25 \\
b_2 &= 193 \times 0.05 + 65 \times 1.25 = 90.90 \\
b_3 &= 258 \times 0.05 + 65 \times 1.25 = 94.15
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 186" role="img" aria-label="有 prompt cache 时三圈的计价">
<text x="8.0" y="32.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 圈</text><rect x="66.0" y="12.0" width="149.4" height="28.0" rx="3" style="fill:var(--warn)"/><text x="223.4" y="31.5" font-size="14" text-anchor="start" style="fill:var(--warn)">193 × 1.25</text><text x="472.0" y="31.5" font-size="15" text-anchor="end" font-weight="600"  style="fill:var(--fg)">= 241.25</text><text x="8.0" y="82.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 2 圈</text><rect x="66.0" y="62.0" width="147.9" height="28.0" rx="3" style="fill:var(--line)"/><text x="140.7" y="81.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">193 × 0.05</text><rect x="215.4" y="62.0" width="50.3" height="28.0" rx="3" style="fill:var(--warn)"/><text x="273.7" y="81.5" font-size="14" text-anchor="start" style="fill:var(--warn)">65 × 1.25</text><text x="472.0" y="81.5" font-size="15" text-anchor="end" font-weight="600"  style="fill:var(--fg)">= 90.90</text><text x="8.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 3 圈</text><rect x="66.0" y="112.0" width="198.2" height="28.0" rx="3" style="fill:var(--line)"/><text x="165.8" y="131.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">258 × 0.05</text><rect x="265.7" y="112.0" width="50.3" height="28.0" rx="3" style="fill:var(--warn)"/><text x="324.0" y="131.5" font-size="14" text-anchor="start" style="fill:var(--warn)">65 × 1.25</text><text x="472.0" y="131.5" font-size="15" text-anchor="end" font-weight="600"  style="fill:var(--fg)">= 94.15</text><rect x="8.0" y="163.0" width="13.0" height="13.0" rx="2" style="fill:var(--line)"/><text x="27.0" y="174.5" font-size="14" text-anchor="start" style="fill:var(--muted)">上一圈发过，从 cache 里读</text><rect x="228.0" y="163.0" width="13.0" height="13.0" rx="2" style="fill:var(--warn)"/><text x="247.0" y="174.5" font-size="14" text-anchor="start" style="fill:var(--muted)">这一圈新增，写进 cache</text>
</svg>
<figcaption>图 8　同样三圈，按 cache 计价。灰色是上一圈已经发过的开头，按 0.05 倍算；橙色是新增的，按 1.25 倍算。右边是折合成多少个原价 token。</figcaption>
</figure>

加起来是 426.3，原来是 774，只剩 $55.1\%$。

（真实的 API 还有一条门槛：开头太短就不缓存。Claude Sonnet 5.6 至少要 512 个 token，GPT-6.2 Sol 要 1,024 个。我们这三圈都不够长，这里先当作没有门槛，只为把算法看清楚。）

### $n$ 圈的总价

把所有圈的橙色部分放在一起看：第 1 圈的 193 个，加上后面每圈新增的 65 个，正好拼成**最后一圈的整个数组** $c_n$。也就是说，每个 token 只按 1.25 倍付一次。

再把灰色部分放在一起：第 2 圈重读 $c_1$，第 3 圈重读 $c_2$，一直到第 $n$ 圈重读 $c_{n-1}$。加起来就是前 $n - 1$ 圈的发送总量 $S_{n-1}$，按 0.05 倍付。

所以有 cache 时的总价（折合成原价 token）是：

$$
B_n = 1.25\,c_n + 0.05\,S_{n-1}
$$

用 $n = 3$ 验算。前 2 圈一共发了 $S_2 = 193 + 258 = 451$，所以 $1.25 \times 323 + 0.05 \times 451 = 403.75 + 22.55 = 426.3$，和逐圈相加一样。

代入 20 圈。先用前面的两个公式算出要用的数：

$$
\begin{aligned}
c_{20} &= 193 + 19 \times 65 = 1{,}428 \\
S_{19} &= 19 \times 193 + 65 \times \frac{19 \times 18}{2} \\
&= 3{,}667 + 11{,}115 = 14{,}782
\end{aligned}
$$

再代进 $B_n$：

$$
\begin{aligned}
B_{20} &= 1.25 \times 1{,}428 + 0.05 \times 14{,}782 \\
&= 1{,}785 + 739.1 \approx 2{,}524
\end{aligned}
$$

50 圈同样算，$c_{50} = 193 + 49 \times 65 = 3{,}378$，$S_{49}$ 就是 $S_{50}$ 去掉最后一圈，$89{,}275 - 3{,}378 = 85{,}897$：

$$
\begin{aligned}
B_{50} &= 1.25 \times 3{,}378 + 0.05 \times 85{,}897 \\
&= 4{,}222.5 + 4{,}294.85 \approx 8{,}517
\end{aligned}
$$

没有 cache 时，这两个数是 16,210 和 89,275。

<figure class="fig">
<svg viewBox="0 0 480 270" role="img" aria-label="累计发送的 token 随圈数的变化，有无 prompt cache">
<line x1="58.0" y1="224.0" x2="454.0" y2="224.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="229.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><line x1="58.0" y1="182.4" x2="454.0" y2="182.4" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="187.4" font-size="13" text-anchor="end" style="fill:var(--muted)">2 万</text><line x1="58.0" y1="140.8" x2="454.0" y2="140.8" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="145.8" font-size="13" text-anchor="end" style="fill:var(--muted)">4 万</text><line x1="58.0" y1="99.2" x2="454.0" y2="99.2" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="104.2" font-size="13" text-anchor="end" style="fill:var(--muted)">6 万</text><line x1="58.0" y1="57.6" x2="454.0" y2="57.6" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="62.6" font-size="13" text-anchor="end" style="fill:var(--muted)">8 万</text><line x1="58.0" y1="16.0" x2="454.0" y2="16.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="21.0" font-size="13" text-anchor="end" style="fill:var(--muted)">10 万</text><text x="58.0" y="243.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="137.2" y="243.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10</text><text x="216.4" y="243.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">20</text><text x="295.6" y="243.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">30</text><text x="374.8" y="243.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">40</text><text x="454.0" y="243.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">50</text><polyline points="65.9,223.6 73.8,223.1 81.8,222.4 89.7,221.6 97.6,220.6 105.5,219.6 113.4,218.4 121.4,217.0 129.3,215.5 137.2,213.9 145.1,212.1 153.0,210.3 161.0,208.2 168.9,206.1 176.8,203.8 184.7,201.4 192.6,198.8 200.6,196.1 208.5,193.3 216.4,190.3 224.3,187.2 232.2,183.9 240.2,180.6 248.1,177.1 256.0,173.4 263.9,169.6 271.8,165.7 279.8,161.7 287.7,157.5 295.6,153.1 303.5,148.7 311.4,144.1 319.4,139.4 327.3,134.5 335.2,129.5 343.1,124.4 351.0,119.1 359.0,113.7 366.9,108.2 374.8,102.5 382.7,96.7 390.6,90.7 398.6,84.7 406.5,78.4 414.4,72.1 422.3,65.6 430.2,59.0 438.2,52.2 446.1,45.3 454.0,38.3" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><polyline points="65.9,223.5 73.8,223.3 81.8,223.1 89.7,222.9 97.6,222.7 105.5,222.5 113.4,222.3 121.4,222.0 129.3,221.8 137.2,221.6 145.1,221.3 153.0,221.0 161.0,220.8 168.9,220.5 176.8,220.2 184.7,220.0 192.6,219.7 200.6,219.4 208.5,219.1 216.4,218.7 224.3,218.4 232.2,218.1 240.2,217.8 248.1,217.4 256.0,217.1 263.9,216.7 271.8,216.4 279.8,216.0 287.7,215.6 295.6,215.3 303.5,214.9 311.4,214.5 319.4,214.1 327.3,213.7 335.2,213.3 343.1,212.9 351.0,212.4 359.0,212.0 366.9,211.6 374.8,211.1 382.7,210.7 390.6,210.2 398.6,209.7 406.5,209.3 414.4,208.8 422.3,208.3 430.2,207.8 438.2,207.3 446.1,206.8 454.0,206.3" style="stroke:var(--fg);stroke-width:2.5;fill:none"/><circle cx="216.4" cy="190.3" r="4.5" style="fill:var(--warn)"/><circle cx="216.4" cy="218.7" r="4.5" style="fill:var(--fg)"/><circle cx="454.0" cy="38.3" r="4.5" style="fill:var(--warn)"/><circle cx="454.0" cy="206.3" r="4.5" style="fill:var(--fg)"/><text x="208.4" y="180.3" font-size="14" text-anchor="end" style="fill:var(--warn)">16,210</text><text x="442.0" y="39.3" font-size="14" text-anchor="end" style="fill:var(--warn)">89,275</text><text x="216.4" y="208.7" font-size="14" text-anchor="middle" style="fill:var(--fg)">2,524</text><text x="454.0" y="194.3" font-size="14" text-anchor="end" style="fill:var(--fg)">8,517</text><text x="287.7" y="131.5" font-size="15" text-anchor="end" style="fill:var(--warn)">没有 cache</text><text x="303.5" y="202.9" font-size="15" text-anchor="middle" style="fill:var(--fg)">有 cache</text><text x="454.0" y="262.0" font-size="14" text-anchor="end" style="fill:var(--muted)">圈数</text>
</svg>
<figcaption>图 9　纵轴是累计要付多少个原价 token。橙线越来越陡；黑线（深色背景下是白线）几乎是直的。</figcaption>
</figure>

黑线为什么几乎是直的？$B_n$ 的第一项 $1.25\,c_n$，每多一圈就固定多 $1.25 \times 65 = 81.25$，画出来是直线。平方增长的那一项还在，但乘了 0.05，缩小到二十分之一。用我们的数字，要到第 50 圈，重读的钱才追上写入的钱；在那之前，直线那一项占大头。

所以准确的说法是：prompt cache 没有消灭平方增长，它把平方项压到很小，让几十圈以内的花费**接近**线性。

### 换成真实的规模

我们的例子很小。换一组接近写代码 Agent 的数（示意）：系统提示和工具清单 $c_0 = 10{,}000$，每圈读一段文件，结果 $k = 2{,}000$，便条还是 21 个，每圈一共多 $d = 2{,}021$ 个。转 50 圈：

$$
\begin{aligned}
S_{50} &= 50 \times 10{,}000 + 2{,}021 \times 1{,}225 \\
&= 500{,}000 + 2{,}475{,}725 \\
&= 2{,}975{,}725
\end{aligned}
$$

将近 298 万个 token，按每百万 2 美元算，要 5.95 美元。有 cache 时，$c_{50} = 109{,}029$，$S_{49} = 2{,}866{,}696$，折合 $1.25 \times 109{,}029 + 0.05 \times 2{,}866{,}696 \approx 279{,}621$ 个，要 0.56 美元。同一个任务，差了 10 倍多。（这里只算输入，没算模型写出来的部分。）

<details class="pause"><summary>停一下：有了 prompt cache，第 50 圈发给模型的内容变短了吗？</summary>

没有。第 50 圈的数组还是 3,378 个 token（换成真实规模是 109,029 个），模型还是要在这么长的内容里找信息。连「发」这一步也没省：数组照样整份发过去，服务器要靠它认出开头和上次一样。省掉的是把开头重新算一遍，所以更便宜，也更快开始回答；长度一个 token 都没少。

模型一次能读的长度是有上限的，数组一直变长，早晚会装不下。怎么办，是「上下文窗口」那一讲的内容。

</details>

## ReAct：写便条之前，先写一句想法

上面的模型每圈只写一张便条，为什么要查这个城市，它没说。2022 年 10 月的论文 ReAct（Yao 等）让模型多写一样东西：**动手之前，先用一句话写下现在知道什么、还缺什么。** 名字是 Reason（推理）和 Act（行动）拼起来的。

同一个任务，按 ReAct 的格式写出来是这样：

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="ReAct 格式的一条完整轨迹">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--fg)">Question</text><text x="116.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京和上海现在哪个更热？</text><text x="8.0" y="53.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">Thought 1</text><text x="116.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--fg)">要比较两个城市，先查北京的气温。</text><text x="8.0" y="84.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">Action 1</text><text x="116.0" y="84.0" font-size="15" text-anchor="start" style="fill:var(--fg)">get_weather[北京]</text><text x="8.0" y="115.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--ok)">Observation 1</text><text x="116.0" y="115.0" font-size="15" text-anchor="start" style="fill:var(--fg)">19 ℃，小雨</text><text x="8.0" y="146.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">Thought 2</text><text x="116.0" y="146.0" font-size="15" text-anchor="start" style="fill:var(--fg)">北京 19 ℃，还差上海，再查上海。</text><text x="8.0" y="177.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">Action 2</text><text x="116.0" y="177.0" font-size="15" text-anchor="start" style="fill:var(--fg)">get_weather[上海]</text><text x="8.0" y="208.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--ok)">Observation 2</text><text x="116.0" y="208.0" font-size="15" text-anchor="start" style="fill:var(--fg)">24 ℃，多云</text><text x="8.0" y="239.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--accent)">Thought 3</text><text x="116.0" y="239.0" font-size="15" text-anchor="start" style="fill:var(--fg)">两个气温都齐了，可以回答。</text><text x="8.0" y="270.0" font-size="15" text-anchor="start" font-weight="600"  style="fill:var(--warn)">Action 3</text><text x="116.0" y="270.0" font-size="15" text-anchor="start" style="fill:var(--fg)">Finish[上海更热，高 5 ℃]</text><path d="M398 38 H406 V120 H398" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="414.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 1 圈</text><path d="M398 131 H406 V213 H398" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="414.0" y="177.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 2 圈</text><path d="M398 224 H406 V275 H398" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="414.0" y="254.5" font-size="14" text-anchor="start" style="fill:var(--muted)">第 3 圈</text>
</svg>
<figcaption>图 10　同一个任务写成 ReAct 的格式。蓝色两行（想法、动作）是模型一口气写出来的，绿色一行由程序填；最后的 Finish 就是「没有便条」。</figcaption>
</figure>

三种行轮流出现：

- **Thought**（想法）：模型写的推理。
- **Action**（动作）：模型写的便条。那时还没有 `tool_use` 这种 API，格式是「工具名[参数]」。
- **Observation**（观察）：程序执行后填进去的结果。

它就是我们的循环，一组 Thought、Action、Observation 正好是一圈。作者公开的代码也是这么写的：一个最多转 7 次的 `for` 循环。第 1 圈让模型从「Thought 1:」往下写，写到「Observation 1:」就截断，由程序去执行动作，把真实结果拼上，再转第 2 圈；动作是 `Finish[…]` 就退出。截断这一步，就是工具调用那一讲说的「写完便条必须停下」，不停的话模型会自己编一个观察结果。

### 多写一句，有什么用

论文拿 PaLM-540B 做了对照。「只行动」是去掉 Thought、只留 Action 和 Observation；「只推理」是 Prompt 工程那一讲的思维链，不能查资料：

| 任务（分数越高越好） | 只推理 | 只行动 | ReAct |
| --- | --- | --- | --- |
| HotpotQA，多步问答，正确率 % | 29.4 | 25.7 | 27.4 |
| FEVER，核查说法真假，正确率 % | 56.3 | 58.9 | 60.9 |
| ALFWorld，文字游戏，成功率 % | — | 45 | 71 |
| WebShop，网上购物，成功率 % | — | 30.1 | 40.0 |

（ALFWorld 一行是 6 次试验里最好的一次。）从这组数看两件事：

- 后两列，四个任务都是 ReAct 高于只行动。ALFWorld 差得最大，论文在那里观察到，不写想法的模型会忘记自己做到哪一步了。
- 但它并不总是赢过只推理。HotpotQA 上 ReAct 低了 2 个百分点。论文人工看了一批答错的例子：只推理的错误里 56% 是编造事实，ReAct 是 0；可 ReAct 有 47% 是推理走错，其中一种常见的样子是**反复写同一句想法、同一个动作，跳不出来**。这个毛病下一节就会遇到。

### 今天的 ReAct 在哪里

现在的 API 把它收进了结构里。模型的回复是一个列表，想法是列表里的一段文字，便条是另一段：

```json
{"role": "assistant", "content": [
  {"type": "text", "text": "要比较两个城市，先查北京的气温。"},
  {"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "北京"}}
]}
```

会先思考再回答的模型（推理模型那一讲），想法放在单独的 `thinking` 块里，读完每个工具结果都可以再想一段。Anthropic 的文档要求把这些块原样放回数组。我们的代码不用改：第 ③ 行追加的是整个 `out.content`，里面有什么就记什么。

想法也是 token，也要每圈重发。上面两句想法各是 12 个 token，于是每圈新增从 65 变成 $65 + 12 = 77$。转 20 圈，多发的份数还是前面算过的 190 份，每份 12 个，就是 $12 \times 190 = 2{,}280$ 个，比原来的 16,210 多 $14\%$。这是为了让模型少走弯路付的钱。

## 什么时候停

第 ④ 行是循环唯一的出口：模型不再写便条。那如果模型一直写呢？

看一条常见的坏轨迹。第 1 圈查北京，正常。第 2 圈查上海，天气接口出了故障，程序等了 10 s，把下面这条当作结果填回去：

```json
{"error": "timeout", "message": "天气接口 10 s 内没有响应，没有查到上海的天气，请稍后重试。"}
```

（真实的程序里，`run_tool` 要把异常接住，转成这样一条结果，并像工具调用那一讲那样加上 `is_error: true`；接不住，循环自己会先崩掉。）

第 3 圈，模型读到「请稍后重试」，于是又写了一张一模一样的便条，还是超时。第 4 圈、第 5 圈……接口不恢复，模型就不停，代码里的 `while True` 会一直转下去，每圈都比上一圈贵。

模型不停，就得由程序来停。常用的兜底有三道，加到代码里是这样：

```python
MAX_STEPS, BUDGET, SAME = 10, 3000, 3
sent, calls, reason = 0, [], "步数用完"

for step in range(MAX_STEPS):    # 兜底一：最多转 10 圈
    out = client.messages.create(
        model="claude-sonnet-5-6", max_tokens=1024,
        tools=TOOLS, messages=messages)
    sent += out.usage.input_tokens
    messages.append({"role": "assistant", "content": out.content})
    if out.stop_reason != "tool_use":
        reason = "模型写完了"
        break
    if sent > BUDGET:    # 兜底二：累计发送超过 3,000 token
        reason = "预算用完"
        break
    calls.append([(b.name, b.input) for b in out.content if b.type == "tool_use"])
    if calls[-SAME:] == [calls[-1]] * SAME:    # 兜底三：连续 3 圈同一张便条
        reason = "重复"
        break
    results = [{"type": "tool_result", "tool_use_id": b.id,
                "content": run_tool(b.name, b.input)}
               for b in out.content if b.type == "tool_use"]
    messages.append({"role": "user", "content": results})
```

`out.usage.input_tokens` 是 API 随回复一起返回的，写着这次请求读了多少个 token。（开了 prompt cache 时，它只算既没读 cache、也没写 cache 的那部分，另外两部分在 `cache_read_input_tokens` 和 `cache_creation_input_tokens` 里，要一起加上。）

在这条轨迹上分别试。为了好算，那条超时信息特意写得和正常的天气结果一样长，也是 31 个 token，所以每圈发多少，还是用上面的 $c_i$ 和 $S_n$：

<figure class="fig">
<svg viewBox="0 0 480 310" role="img" aria-label="卡住的轨迹每一圈的累计发送量，以及三道兜底各在哪一圈停下">
<line x1="56.0" y1="242.0" x2="472.0" y2="242.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="247.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><line x1="56.0" y1="183.3" x2="472.0" y2="183.3" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="188.3" font-size="13" text-anchor="end" style="fill:var(--muted)">2,000</text><line x1="56.0" y1="124.7" x2="472.0" y2="124.7" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="129.7" font-size="13" text-anchor="end" style="fill:var(--muted)">4,000</text><line x1="56.0" y1="66.0" x2="472.0" y2="66.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="49.0" y="71.0" font-size="13" text-anchor="end" style="fill:var(--muted)">6,000</text><text x="74.9" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1</text><text x="112.7" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2</text><text x="150.5" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3</text><text x="188.4" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">4</text><text x="226.2" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><text x="264.0" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">6</text><text x="301.8" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">7</text><text x="339.6" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">8</text><text x="377.5" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">9</text><text x="415.3" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10</text><text x="453.1" y="261.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">11</text><rect x="61.3" y="236.3" width="27.2" height="5.7" rx="2" style="fill:var(--warn)"/><text x="74.9" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">北京</text><text x="74.9" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">✓</text><rect x="99.1" y="228.8" width="27.2" height="13.2" rx="2" style="fill:var(--warn)"/><text x="112.7" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="112.7" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="136.9" y="219.3" width="27.2" height="22.7" rx="2" style="fill:var(--warn)"/><text x="150.5" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="150.5" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="174.7" y="207.9" width="27.2" height="34.1" rx="2" style="fill:var(--warn)"/><text x="188.4" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="188.4" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="212.6" y="194.6" width="27.2" height="47.4" rx="2" style="fill:var(--warn)"/><text x="226.2" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="226.2" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="250.4" y="179.4" width="27.2" height="62.6" rx="2" style="fill:var(--warn)"/><text x="264.0" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="264.0" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="288.2" y="162.3" width="27.2" height="79.7" rx="2" style="fill:var(--warn)"/><text x="301.8" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="301.8" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="326.0" y="143.3" width="27.2" height="98.7" rx="2" style="fill:var(--warn)"/><text x="339.6" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="339.6" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="363.8" y="122.4" width="27.2" height="119.6" rx="2" style="fill:var(--warn)"/><text x="377.5" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="377.5" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="401.7" y="99.6" width="27.2" height="142.4" rx="2" style="fill:var(--warn)"/><text x="415.3" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="415.3" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><rect x="439.5" y="74.9" width="27.2" height="167.1" rx="2" style="fill:var(--line)"/><text x="453.1" y="282.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">上海</text><text x="453.1" y="300.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">超时</text><line x1="56.0" y1="154.0" x2="472.0" y2="154.0" style="stroke:var(--fg);stroke-width:1.6;stroke-dasharray:6 4;fill:none"/><text x="60.0" y="147.0" font-size="14" text-anchor="start" style="fill:var(--fg)">预算 3,000</text><line x1="188.4" y1="30.0" x2="188.4" y2="204.9" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M188.4 205.9 L184.3 196.8 L192.4 196.8 z" style="fill:var(--fg)"/><text x="188.4" y="22.0" font-size="14" text-anchor="middle" font-weight="600"  style="fill:var(--fg)">重复 3 次</text><line x1="339.6" y1="30.0" x2="339.6" y2="140.3" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M339.6 141.3 L335.6 132.2 L343.7 132.2 z" style="fill:var(--fg)"/><text x="339.6" y="22.0" font-size="14" text-anchor="middle" font-weight="600"  style="fill:var(--fg)">超预算</text><line x1="415.3" y1="30.0" x2="415.3" y2="96.6" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M415.3 97.6 L411.2 88.5 L419.4 88.5 z" style="fill:var(--fg)"/><text x="415.3" y="22.0" font-size="14" text-anchor="middle" font-weight="600"  style="fill:var(--fg)">10 圈到头</text><text x="48.0" y="282.0" font-size="13" text-anchor="end" style="fill:var(--muted)">便条查</text><text x="48.0" y="300.0" font-size="13" text-anchor="end" style="fill:var(--muted)">结果</text><text x="48.0" y="261.0" font-size="13" text-anchor="end" style="fill:var(--muted)">圈数</text>
</svg>
<figcaption>图 11　橙色柱子是到这一圈为止累计发送的 token。下面两行是每一圈的便条和结果。三个箭头是三道兜底各自单独用时，会在哪一圈停下。</figcaption>
</figure>

- **步数上限**：最多 10 圈。转满 10 圈停下，发了 $S_{10} = 4{,}855$ 个。
- **预算**：累计不超过 3,000 个。$S_7 = 2{,}716$，没超；$S_8 = 3{,}364$，超了，在第 8 圈停下。注意它超出了 364 个：一次请求花了多少，要等它返回才知道，所以这种写法最多会多花一圈。
- **重复检测**：连续 3 圈写了同一张便条就停。第 2、3、4 圈都是查上海，在第 4 圈停下，只发了 1,162 个。

三道一起开，最早触发的那道说了算，这里是重复检测。它最灵敏，但只认得「一模一样」：模型如果每次换个写法，比如「上海」「上海市」「Shanghai」，它就看不出来。这时要靠步数和预算这两道，它们不管模型在干什么，到点一定停。所以三道要一起用。

现成的工具里也有前两道。Claude Agent SDK 有 `max_turns`（圈数）和 `max_budget_usd`（美元预算），默认都不限；预算同样是等回复到了再比。OpenAI Agents SDK 的 `max_turns` 默认是 10，超了就抛出 `MaxTurnsExceeded`。

上限定多少？看成功的任务通常用几圈。ReAct 论文在 HotpotQA 上把上限定为 7，因为加大也不会更好：最后答对的轨迹里，真的用满 7 步的只占 0.84%。

<details class="pause"><summary>停一下：如果天气接口在第 5 圈恢复了，三道兜底单独用，各会怎样？</summary>

第 5 圈查到上海 24 ℃，第 6 圈模型写出回答，正常结束，一共发 $S_6 = 2{,}133$ 个 token。

- 步数上限 10：还没到，任务完成。
- 预算 3,000：2,133 没超，任务完成。
- 重复检测：第 4 圈就停了，等不到第 5 圈。

所以越灵敏的兜底，越容易误伤。要是任务本来就需要反复查同一个东西（比如隔一会儿看看编译跑完没有），重复检测就要放宽次数，或者对那个工具关掉。更好的做法是别让模型反复去问，由程序等到有结果再叫它，《工具要跑二十分钟，谁来等》那一讲会算这笔账。

</details>

停下来之后，别让用户看到一片空白。至少说清楚为什么停、已经查到了什么。ReAct 的代码最简单：到了 7 步还没结束，就当作交了白卷。

更好的做法是最后再调一次模型，让它用手上的信息作答，并说明哪部分没查到。这里有两个细节：

- **先把没办的便条补上结果。** 被预算或重复检测拦下时，数组最后一条是模型刚写的便条，还没有结果。API 要求每张便条后面紧跟着它的结果，缺了就报错，所以先补一条「已停止，没有执行」。
- **工具清单照旧带着，用 `tool_choice` 禁止写便条。** 把它设成 `{"type": "none"}`，这一次模型就只能写文字。不要直接删掉工具清单：清单在请求的最前面，一删，整个 cache 作废，数组里带着 `thinking` 块时还可能直接报错。改 `tool_choice` 只会让消息那一段的 cache 作废。

还有一种停法要分清。第 ④ 行判断的是「不是 `tool_use`」，而 `stop_reason` 还可能是 `max_tokens`，意思是回复写到长度上限被截断了。这时循环也会退出，但答案不完整。只有 `end_turn` 才是模型自己写完的。而模型写完了，答案对不对又是另一回事，那是「Trace 与 Eval」那一讲的问题。

以上都是循环停下。删文件、付钱这类动作还有另一种停：执行之前先暂停，等人点头再继续。那属于权限，下一讲讲。

## 工具会失败：重试值多少

前面说过，工具出错时，把错误当成结果发回去，模型下一圈可以改正；上一讲还看到，报错写得越清楚，改得越快。这一节算一算，这么做值多少。

设每次查询成功的概率是 $p = 0.9$，也就是 10 次里有 1 次失败，各次互不影响（示意）。

**不重试**：任何一次失败，整个任务就失败。我们的任务要查两次，两次都得成功。第一次成功的概率是 0.9；在这 0.9 里，第二次又有 0.9 成功：

$$
0.9 \times 0.9 = 0.9^2 = 0.81
$$

每多一步，就再乘一个 0.9。要连着做对 $n$ 步，概率是 $p^n$：

$$
0.9^{10} = 0.349, \qquad 0.9^{20} = 0.122
$$

单步 90% 看着不错，连做 10 步就只剩三分之一，20 步只有八分之一。

**失败了重试一次**：一步要彻底失败，得两次都失败，概率是 $0.1 \times 0.1 = 0.01$。所以这一步最终成功的概率是：

$$
1 - (1 - p)^2 = 1 - 0.01 = 0.99
$$

再连做 $n$ 步：

$$
\begin{aligned}
0.99^{2} &= 0.980 \\
0.99^{10} &= 0.904 \\
0.99^{20} &= 0.818
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 257" role="img" aria-label="单步成功率 0.9 时，连着做对 n 步的概率">
<line x1="58.0" y1="212.0" x2="454.0" y2="212.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="217.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="58.0" y1="163.0" x2="454.0" y2="163.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="168.0" font-size="13" text-anchor="end" style="fill:var(--muted)">25%</text><line x1="58.0" y1="114.0" x2="454.0" y2="114.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="119.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="58.0" y1="65.0" x2="454.0" y2="65.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="70.0" font-size="13" text-anchor="end" style="fill:var(--muted)">75%</text><line x1="58.0" y1="16.0" x2="454.0" y2="16.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="51.0" y="21.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><text x="58.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="157.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><text x="256.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10</text><text x="355.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">15</text><text x="454.0" y="231.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">20</text><polyline points="58.0,16.0 77.8,35.6 97.6,53.2 117.4,69.1 137.2,83.4 157.0,96.3 176.8,107.8 196.6,118.3 216.4,127.6 236.2,136.1 256.0,143.7 275.8,150.5 295.6,156.6 315.4,162.2 335.2,167.2 355.0,171.6 374.8,175.7 394.6,179.3 414.4,182.6 434.2,185.5 454.0,188.2" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><polyline points="58.0,16.0 77.8,18.0 97.6,19.9 117.4,21.8 137.2,23.7 157.0,25.6 176.8,27.5 196.6,29.3 216.4,31.1 236.2,33.0 256.0,34.7 275.8,36.5 295.6,38.3 315.4,40.0 335.2,41.7 355.0,43.4 374.8,45.1 394.6,46.8 414.4,48.4 434.2,50.1 454.0,51.7" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="97.6" cy="53.2" r="4.5" style="fill:var(--warn)"/><circle cx="97.6" cy="19.9" r="4.5" style="fill:var(--accent)"/><circle cx="256.0" cy="143.7" r="4.5" style="fill:var(--warn)"/><circle cx="256.0" cy="34.7" r="4.5" style="fill:var(--accent)"/><circle cx="454.0" cy="188.2" r="4.5" style="fill:var(--warn)"/><circle cx="454.0" cy="51.7" r="4.5" style="fill:var(--accent)"/><text x="264.0" y="137.7" font-size="14" text-anchor="start" style="fill:var(--warn)">34.9%</text><text x="454.0" y="177.2" font-size="14" text-anchor="end" style="fill:var(--warn)">12.2%</text><text x="106.6" y="59.2" font-size="14" text-anchor="start" style="fill:var(--warn)">81%</text><text x="256.0" y="55.7" font-size="14" text-anchor="middle" style="fill:var(--accent)">90.4%</text><text x="454.0" y="72.7" font-size="14" text-anchor="end" style="fill:var(--accent)">81.8%</text><text x="161.0" y="133.6" font-size="15" text-anchor="end" style="fill:var(--warn)">不重试</text><text x="355.0" y="31.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">失败了重试一次</text><text x="454.0" y="249.0" font-size="14" text-anchor="end" style="fill:var(--muted)">要连着做对几步</text>
</svg>
<figcaption>图 12　每一步的成功率都是 0.9。橙线：一步失败就全盘失败；蓝线：每步失败后允许重试一次。</figcaption>
</figure>

10 步的任务，从 34.9% 升到 90.4%。代价是什么？每步有 0.1 的概率要多查一次，10 步平均大约多查 $10 \times 0.1 = 1$ 次，也就是多转 1 圈。查 10 次本来要转 11 圈，发 $S_{11} = 5{,}698$ 个 token；转 12 圈是 $S_{12} = 6{,}606$ 个，多了 $16\%$。

一般地，允许重试 $R$ 次，一步要连着失败 $R + 1$ 次才算彻底失败，$n$ 步全成的概率是 $\bigl(1 - (1-p)^{R+1}\bigr)^n$。

这笔账有三个前提：

- **失败要互不影响。** 网络偶尔抖一下，再试一次多半就好。但上一节那种接口整个挂掉的情况，第二次几乎一定还是失败，重试只是白转。所以重试要限次数（上一节的重复检测就是一种：写到第 3 张相同的便条才停，前 2 张都执行了，正好允许重试一次），几次不行就换一条路，比如换一个备用工具，或者直接告诉用户查不到。
- **失败要看得见。** 超时、报错，程序知道，模型也读得到。如果模型把「上海」写成了「上饶」，工具照样返回一个正常的气温，没有任何报错，重试也就无从谈起。
- **多做一遍要没有后果。** 查天气查两次没关系；付款超时了再付一次，可能就付了两笔。这种工具怎么重试，留给《Agent 跑到一半断电了》那一讲。

<details class="pause"><summary>停一下：把单步成功率从 0.9 提高到 0.95，10 步全对的概率是多少？再加上重试一次呢？</summary>

不重试：$0.95^{10} = 0.599$，比 0.349 高了不少，但还是不到六成。

重试一次：一步彻底失败的概率是 $0.05 \times 0.05 = 0.0025$，成功是 0.9975，10 步是 $0.9975^{10} = 0.975$。

单步只提高 5 个百分点，10 步之后就从 34.9% 变成 59.9%，差出 25 个百分点。Agent 的步数越多，每一步的可靠程度就越要紧。

</details>

## 步骤由谁来定：workflow 和 agent

开头说过，程序不能写死查几次，因为不知道用户会问什么。那如果知道呢？

假设你做的是一个「两城气温对比」的小功能，输入永远是两个城市名。这时完全可以不要循环：程序直接查第一个，查第二个，最后调一次模型写回答。Anthropic 在 2024 年 12 月的《Building effective agents》里把这两种做法分开命名：

- **workflow**：模型和工具按**预先写好的代码路径**走。Prompt 工程那一讲的多步提示链，就是最简单的一种。
- **agent**：由**模型自己**决定下一步做什么、用哪个工具。

拿这个功能比一比。把「查一次」或「写一次回答」都算一步，对 agent 来说，一步就是一圈。

**workflow** 永远是 $2 + 1 = 3$ 步。而且前两步由程序直接去查，不用问模型，只有最后写回答时调一次。

**agent** 的步数不固定。用户有时会直接写「上海 24 ℃，北京呢，哪个更热？」，聪明的模型就只查北京；有时它又会不放心，把同一个城市再查一遍。用两个示意的概率来描述：每个城市有 0.3 的可能已经写在问题里，不用查；要查的时候，有 0.2 的可能多查一遍；两个城市互不影响。那么一个城市要花：

$$
\begin{aligned}
\text{0 步：}& 0.3 \\
\text{1 步：}& 0.7 \times 0.8 = 0.56 \\
\text{2 步：}& 0.7 \times 0.2 = 0.14
\end{aligned}
$$

平均每个城市 $0 \times 0.3 + 1 \times 0.56 + 2 \times 0.14 = 0.84$ 步。两个城市，加上最后的回答：

$$
2 \times 0.84 + 1 = 2.68
$$

平均比 workflow 的 3 步少。但平均值盖住了起伏。把两个城市的各种情况配对相乘，可以算出每种步数的概率。最后的回答固定占 1 步，所以：

- **1 步**：两个城市都不用查，$0.3 \times 0.3 = 0.09$。
- **2 步**：一个不用查，另一个查一遍。哪个城市不用查有两种可能，所以乘 2：$2 \times 0.3 \times 0.56 = 0.336$。
- **3 步**：两个各查一遍，或者一个不用查、另一个查两遍：$0.56 \times 0.56 + 2 \times 0.3 \times 0.14 = 0.3976$。
- **4 步**：一个查一遍，另一个查两遍，$2 \times 0.56 \times 0.14 = 0.1568$。
- **5 步**：两个都查两遍，$0.14 \times 0.14 = 0.0196$。

五个数加起来正好是 1。画成图：

<figure class="fig">
<svg viewBox="0 0 480 228" role="img" aria-label="workflow 和 agent 完成同一个任务所用步数的分布">
<line x1="50.0" y1="198.0" x2="470.0" y2="198.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="43.0" y="203.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0%</text><line x1="50.0" y1="113.0" x2="470.0" y2="113.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="43.0" y="118.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><line x1="50.0" y1="28.0" x2="470.0" y2="28.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="43.0" y="33.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><rect x="95.4" y="182.7" width="31.9" height="15.3" rx="3" style="fill:var(--accent)"/><text x="111.3" y="175.7" font-size="14" text-anchor="middle" style="fill:var(--accent)">9.0%</text><text x="92.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1 步</text><rect x="179.4" y="140.9" width="31.9" height="57.1" rx="3" style="fill:var(--accent)"/><text x="195.3" y="133.9" font-size="14" text-anchor="middle" style="fill:var(--accent)">33.6%</text><text x="176.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2 步</text><rect x="223.0" y="28.0" width="31.9" height="170.0" rx="3" style="fill:var(--muted);fill-opacity:0.75"/><text x="239.0" y="21.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">100%</text><rect x="263.4" y="130.4" width="31.9" height="67.6" rx="3" style="fill:var(--accent)"/><text x="279.3" y="123.4" font-size="14" text-anchor="middle" style="fill:var(--accent)">39.8%</text><text x="260.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3 步</text><rect x="347.4" y="171.3" width="31.9" height="26.7" rx="3" style="fill:var(--accent)"/><text x="363.3" y="164.3" font-size="14" text-anchor="middle" style="fill:var(--accent)">15.7%</text><text x="344.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">4 步</text><rect x="431.4" y="194.7" width="31.9" height="3.3" rx="3" style="fill:var(--accent)"/><text x="447.3" y="187.7" font-size="14" text-anchor="middle" style="fill:var(--accent)">2.0%</text><text x="428.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">5 步</text><rect x="60.0" y="8.0" width="13.0" height="13.0" rx="2" style="fill:var(--muted);fill-opacity:0.75"/><text x="79.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">workflow</text><rect x="150.0" y="8.0" width="13.0" height="13.0" rx="2" style="fill:var(--accent)"/><text x="169.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--accent)">agent</text>
</svg>
<figcaption>图 13　两个城市的任务。灰色 workflow 永远是 3 步；蓝色 agent 平均 2.68 步，但有时 1 步，有时 5 步。</figcaption>
</figure>

蓝色的 4 步和 5 步加起来是 17.6%：每六次里大约有一次，agent 比 workflow 还慢。换来的是灵活：用户改问三个城市，workflow 要改代码，agent 不用。

文章给的建议很直接：先找最简单的办法。能调一次模型解决，就不要搭系统；步骤固定，用 workflow，它的快慢和花费都可以预料；只有步骤多少、走哪条路事先真的说不准时，才用 agent。真要做 agent，文章给了三条原则：设计保持简单，让用户看得见它打算怎么做，认真写好、测好工具的说明（怎么写、怎么测，就是上一讲的内容）。

还有一种更大的搭法：工具本身也可以是另一个 agent。一个主 agent 把任务拆开，派给几个子 agent，它们各转各的循环，最后只把结论当作工具结果交回来。循环还是这个循环，细节在「多模型网关与多 Agent 编排」那一讲。

到这里，循环外面已经长出了不少东西：执行工具、三道兜底、失败怎么回填、重试几次。这层包在模型外面的程序有个名字，叫 **harness**，下一讲专门讲它。

## 实验里讲了什么

0. **最小的 Agent Loop**：选两个城市，一步一步播放。图 1 的流程图和代码同时亮起正在执行的那一步，下面是消息数组和每圈发出去的 token。可以打开「先写一句想法」，看 ReAct 多花多少。
1. **发送总量**：拖工具结果的长度、圈数、cache 的读写倍率，看每圈多长、累计多少，图 9 的两条线怎么变。
2. **终止条件**：图 11 的那条轨迹，三道兜底都可以调，看谁先拦住它；取消「模型卡住」看正常结束的样子。
3. **失败处理**：直接放弃、回给模型重试、换备用工具，三种做法用 20,000 次模拟和公式对照。
4. **Workflow 与 Agent**：城市数和两个概率都可以拖，看图 13 的分布怎么变胖。
5. **读一条 ReAct 轨迹**：点图 10 的任意一行，看它对应循环的哪一步、在消息数组里是什么角色。

## 和前后两讲的关系

《大模型怎么调用工具》讲清了一个来回：便条长什么样，谁执行，结果怎么填回去。上一讲《给模型写工具》讲怎样把工具写得让模型好用，那里已经要连写几张便条才能办完一件事。这一讲把一个来回套进 `while`，来回几次由模型自己决定，就成了 Agent。

下一讲《Harness 是什么》把循环外面的这层程序当作一个整体来看：除了循环，还有权限、上下文管理、记忆，缺了哪一个，任务会坏在哪里。数组一直变长、早晚装不下，则留给再后面的《上下文窗口是 Agent 的工作记忆》。

## 延伸阅读

- Shunyu Yao 等，[*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629)（2022）。原论文；[作者的代码](https://github.com/ysymyth/ReAct)里 `hotpotqa.ipynb` 的 `webthink` 函数就是那个最多 7 圈的循环。
- Erik S.、Barry Zhang，[*Building effective agents*](https://www.anthropic.com/engineering/building-effective-agents)，Anthropic（2024-12-19）。workflow 与 agent 的区分。
- Anthropic，[How tool use works](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works)（官方文档里的同一个循环）与 [Stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)（`stop_reason` 的全部取值）。
- Anthropic，[Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)；OpenAI，[Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)。读写倍率和最短长度。
