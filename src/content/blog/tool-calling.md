---
title: "大模型怎么调用工具：只会预测下一个 token 的模型，是怎么动手的"
description: "模型只会写下一个 token，所谓调用工具，是它按约定的格式写一张「便条」，程序照着去办，再把结果接在后面让它继续写。用「上海现在天气怎么样？」一个问题从头走到尾：便条的 21 个 token、整段上下文里谁写了什么、Toolformer 怎样让模型自己挑出该调工具的地方、SFT 怎样教格式和时机、强化学习怎样教多步策略，以及校验、token 开销和并行调用。九个实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Agent", "tool call", "function calling", "SFT", "Toolformer"]
lab: /labs/tool-calling/
series: ai-mastery
order: 100
---

<!-- 本文由 labs-src/tool-calling/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

模型不会执行任何东西，它只会写下一个 token。所谓「大模型调用了一个工具」，完整的意思是：

1. 程序在请求里用文字告诉模型：有哪些工具、怎么写调用。
2. 模型按约定的格式写出一小段文字：「我要调 X，参数是 …」。这段文字相当于一张**便条**。
3. 程序看到便条，停下模型，自己去执行，再把结果作为文字接在对话后面。
4. 模型读到结果，接着往下写。

从头到尾，模型做的事只有「写字」。它之所以会在合适的时候写出格式正确的便条，是**训练出来的**：预训练让它会写 JSON，监督微调教它便条的格式和该写的时机，强化学习教它多步任务里怎么安排。

这一讲用一个问题走到底：**「上海现在天气怎么样？」** 前半讲看一次调用里到底传了什么，后半讲看模型是怎么学会的。

## 模型只会做一件事

Token 那一讲说过，模型是一个函数：读进一串 token，输出下一个 token 的概率。训练好的模型参数是固定的，它不知道今天几号，也连不上任何网站。「上海现在的天气」不在它的参数里。

那它读完这个问题，会接着写什么？我们把下一个 token 缩小到 4 个候选，给每个候选一个分数（logit，模型最后一层输出的原始分数）：

| 候选 token | 意思 | 分数 $z$ |
| --- | --- | --- |
| 上海 | 凭印象直接答：「上海今天晴，25 ℃ …」 | $2.0$ |
| `<tool_call>` | 写便条，请程序去查 | $0.5$ |
| 抱歉 | 说自己查不了实时天气 | $1.0$ |
| 请 | 反问用户：「请问你想查哪个区？」 | $0.0$ |

分数变成概率用 softmax（数学那一讲讲过）：每个分数取 $e$ 的指数，再除以所有指数的和。先算 4 个指数：

$$
\begin{aligned}
e^{2.0} &= 7.389, & e^{0.5} &= 1.649, \\
e^{1.0} &= 2.718, & e^{0.0} &= 1.000
\end{aligned}
$$

加起来是 $7.389 + 1.649 + 2.718 + 1.000 = 12.756$。每个指数除以这个和：

$$
\begin{aligned}
p(\text{上海}) &= \frac{7.389}{12.756} = 0.579 \\
p(\texttt{<tool\_call>}) &= \frac{1.649}{12.756} = 0.129
\end{aligned}
$$

同样算出 $p(\text{抱歉}) = 0.213$，$p(\text{请}) = 0.078$。

<figure class="fig">
<svg viewBox="0 0 480 188" role="img" aria-label="读完问题后下一个 token 的四个候选和各自的概率">
<text x="108.0" y="31.0" font-size="16" text-anchor="end" style="fill:var(--fg)">上海</text><rect x="118.0" y="12.0" width="150.0" height="26.0" rx="4" style="fill:var(--line)"/><text x="276.0" y="31.0" font-size="15" text-anchor="start" style="fill:var(--muted)">57.9%　凭印象直接答</text><text x="108.0" y="75.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">&lt;tool_call&gt;</text><rect x="118.0" y="56.0" width="33.5" height="26.0" rx="4" style="fill:var(--accent)"/><text x="159.5" y="75.0" font-size="15" text-anchor="start" style="fill:var(--accent)">12.9%　写便条，请程序去查</text><text x="108.0" y="119.0" font-size="16" text-anchor="end" style="fill:var(--fg)">抱歉</text><rect x="118.0" y="100.0" width="55.2" height="26.0" rx="4" style="fill:var(--line)"/><text x="181.2" y="119.0" font-size="15" text-anchor="start" style="fill:var(--muted)">21.3%　说自己查不了</text><text x="108.0" y="163.0" font-size="16" text-anchor="end" style="fill:var(--fg)">请</text><rect x="118.0" y="144.0" width="20.3" height="26.0" rx="4" style="fill:var(--line)"/><text x="146.3" y="163.0" font-size="15" text-anchor="start" style="fill:var(--muted)">7.8%　反问用户</text>
</svg>
<figcaption>图 1　读完「上海现在天气怎么样？」之后，下一个 token 的四个候选。蓝色那一行是「写便条」，只有 12.9%（示意数字）。</figcaption>
</figure>

这是一个**还没专门学过调工具**的模型：它最想做的是凭印象编一个天气（57.9%），写便条只有 12.9%（为什么宁可编，也不大肯说自己不知道，幻觉那一讲讲过）。这组数字是示意的，后面讲训练时会一直用它，看这 12.9% 是怎么被调上去的。

在那之前，先把「便条」到底是什么说清楚。

## 约定：把「动手」写成一段文字

模型的输出只有 token。要让它「动手」，办法只有一个：**约定一种写法，模型写出这种文字，程序就当它是一条指令。**

不同的模型约定不同。这一讲用 Qwen 系列的写法（它沿用了 Hermes 模型的格式，所以叫 Hermes 式），因为它的模板是公开的，每个 token 都看得见。约定是这样的：

```
<tool_call>
{"name": "get_weather", "arguments": {"city": "上海"}}
</tool_call>
```

一共三部分：

- `<tool_call>` 和 `</tool_call>` 是一对标记，中间夹着便条的内容。在 Qwen2.5 和 Qwen3 的词表里它们各是**一个** token（编号 151657 和 151658），不会被切碎。
- 中间是一个 JSON 对象：`name` 写要调哪个工具，`arguments` 写参数。
- 写完之后，模型接着写 `<|im_end|>`。后训练那一讲说过，这个特殊 token 表示「我这一段说完了」，程序看到它就停止生成。

把这张便条切成 token：

<figure class="fig">
<svg viewBox="0 0 480 140" role="img" aria-label="模型写出的便条被切成 21 个 token">
<rect x="8.0" y="10.0" width="106.4" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.4"/><text x="61.2" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">&lt;tool_call&gt;</text><rect x="119.4" y="10.0" width="22.4" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="130.6" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">↵</text><rect x="146.8" y="10.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="162.2" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">{"</text><rect x="182.6" y="10.0" width="47.6" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="206.4" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">name</text><rect x="235.2" y="10.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="250.6" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">":</text><rect x="271.0" y="10.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="286.4" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">␣"</text><rect x="306.8" y="10.0" width="39.2" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.4"/><text x="326.4" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">get</text><rect x="351.0" y="10.0" width="81.2" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="391.6" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">_weather</text><rect x="437.2" y="10.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="452.6" y="31.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">",</text><rect x="8.0" y="54.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="23.4" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">␣"</text><rect x="43.8" y="54.0" width="89.6" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="88.6" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">arguments</text><rect x="138.4" y="54.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="153.8" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">":</text><rect x="174.2" y="54.0" width="39.2" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="193.8" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">␣{"</text><rect x="218.4" y="54.0" width="47.6" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="242.2" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">city</text><rect x="271.0" y="54.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="286.4" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">":</text><rect x="306.8" y="54.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="322.2" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">␣"</text><rect x="342.6" y="54.0" width="44.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.4"/><text x="364.6" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">上海</text><rect x="391.6" y="54.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="407.0" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">"}</text><rect x="427.4" y="54.0" width="30.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="442.8" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">}↵</text><rect x="8.0" y="98.0" width="114.8" height="32.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.5"/><text x="65.4" y="119.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">&lt;/tool_call&gt;</text><rect x="127.8" y="98.0" width="98.0" height="32.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.4"/><text x="176.8" y="119.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">&lt;|im_end|&gt;</text>
</svg>
<figcaption>图 2　模型写出的便条，一个框是一个 token，共 21 个（↵ 是换行，␣ 是空格）。橙色的四个是真正要做决定的地方，其余都是格式。</figcaption>
</figure>

21 个 token 里，大多数是引号、冒号、花括号这些格式。真正要模型「拿主意」的只有橙色的四处：

1. **要不要调**：第一个 token 写 `<tool_call>`，还是直接写答案。
2. **调哪个**：工具名 `get_weather`（被切成 `get` 和 `_weather` 两个 token，第一个定了，第二个基本就定了）。
3. **参数填什么**：城市是「上海」。
4. **写完就停**：写 `<|im_end|>`，而不是接着编一个结果出来。

注意第 4 点。便条写完，模型**必须停下**。它如果不停，就会顺着往下把「工具的返回结果」也编出来，那就是一份假的天气。停下来等程序，是这套约定里和格式同样重要的一部分。

## 一次来回的五步

有了约定，一次工具调用就是下面五步。我们的工具 `get_weather` 是程序里一个真的函数，它去查天气接口，返回一段 JSON。

<figure class="fig">
<svg viewBox="0 0 480 414" role="img" aria-label="程序、模型、工具三方之间一次工具调用的五步">
<rect x="22.0" y="8.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="60.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">程序</text><line x1="60" y1="38" x2="60" y2="394" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="212.0" y="8.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="250.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="250" y1="38" x2="250" y2="394" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="392.0" y="8.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="430.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">工具</text><line x1="430" y1="38" x2="430" y2="394" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="66.0" y1="84.0" x2="236.0" y2="84.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M244.0 84.0 L234.9 88.1 L234.9 79.9 z" style="fill:var(--fg)"/><text x="155.0" y="75.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">① 工具清单 + 问题</text><text x="155.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">189 token</text><line x1="244.0" y1="146.0" x2="74.0" y2="146.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M66.0 146.0 L75.1 141.9 L75.1 150.1 z" style="fill:var(--accent)"/><text x="155.0" y="137.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">② 便条</text><text x="155.0" y="165.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">21 token</text><line x1="66.0" y1="208.0" x2="416.0" y2="208.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M424.0 208.0 L414.9 212.1 L414.9 203.9 z" style="fill:var(--fg)"/><text x="245.0" y="199.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">③ 解析、校验，执行 get_weather("上海")</text><line x1="424.0" y1="262.0" x2="74.0" y2="262.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M66.0 262.0 L75.1 257.9 L75.1 266.1 z" style="fill:var(--ok)"/><text x="245.0" y="253.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">结果：24 ℃，多云</text><text x="245.0" y="281.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">31 token</text><line x1="66.0" y1="316.0" x2="236.0" y2="316.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M244.0 316.0 L234.9 320.1 L234.9 311.9 z" style="fill:var(--fg)"/><text x="155.0" y="307.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">④ 接在后面，再发</text><text x="155.0" y="335.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">254 token</text><line x1="244.0" y1="386.0" x2="74.0" y2="386.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M66.0 386.0 L75.1 381.9 L75.1 390.1 z" style="fill:var(--accent)"/><text x="155.0" y="377.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">⑤ 最终回答</text><text x="155.0" y="405.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">19 token</text>
</svg>
<figcaption>图 3　一次来回的五步。蓝色箭头是模型写出来的东西，只有 ② 和 ⑤；其余每一步都是程序在做。模型和工具之间没有任何一根线。</figcaption>
</figure>

逐步看：

1. **程序发请求。** 内容是工具清单和用户的问题，一共 189 个 token（下一节数给你看）。
2. **模型写便条。** 就是上一节那 21 个 token。写到 `<|im_end|>`，生成停止。
3. **程序执行。** 程序在模型的输出里找到 `<tool_call>` … `</tool_call>`，取出中间的 JSON，检查工具名和参数对不对，然后调用真正的函数 `get_weather("上海")`。函数返回：

   ```json
   {"city": "上海", "temperature": 24, "unit": "C", "condition": "多云", "humidity": 71}
   ```
4. **程序把结果接在对话后面，再发一次请求。** 这次的输入是前面所有内容加上结果，一共 254 个 token。
5. **模型写最终回答。**「上海现在多云，气温 24 ℃，相对湿度 71%。」加上结尾的 `<|im_end|>`，19 个 token。

图里最要紧的一点：**模型和工具之间没有线。** 模型从来没有碰过天气接口，它只和程序说话。第 3 步完全是程序的事，程序可以执行，也可以拒绝（比如工具是「删除文件」而用户没同意）。

<details class="pause"><summary>停一下：如果程序在第 3 步什么都不做，直接把模型写的便条显示给用户，用户会看到什么？</summary>

用户会看到一段原样的文字：`<tool_call>`、一行 JSON、`</tool_call>`。没有天气。因为模型写的只是一张便条，没有人去办，就什么都不会发生。早期一些没接好工具的应用里，偶尔能看到这种「漏出来」的调用文字，原因就是这个。

</details>

## 工具清单也是一段文字

第 1 步里，程序怎么「告诉」模型有哪些工具？模型只读 token，所以办法还是一样：**写成文字，放进提示里。**

开发者给每个工具准备三样东西：名字、一段说明、参数的 JSON Schema（Prompt 工程那一讲讲过 schema：用 JSON 描述「一个 JSON 应该长什么样」）。我们的工具是：

```json
{
  "type": "function",
  "function": {
    "name": "get_weather",
    "description": "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。",
    "parameters": {
      "type": "object",
      "properties": {
        "city": {
          "type": "string",
          "description": "城市名，例如 北京"
        }
      },
      "required": [
        "city"
      ]
    }
  }
}
```

三样东西各有用处：

- `name`：模型在便条里要抄的名字。
- `description`：写给模型读的自然语言。模型就是靠读它，判断这个工具能不能回答眼前的问题。
- `parameters`：告诉模型该给哪些参数、各是什么类型。程序也用它来检查模型写得对不对。

对话模板（后训练那一讲讲过，就是把一段对话排成一串 token 的固定写法）会把这个 JSON 压成一行，嵌进系统提示。Qwen 的模板渲染出来是这样：

```
<|im_start|>system
你是一个乐于助人的助手。

# Tools

You may call one or more functions to assist with the user query.

You are provided with function signatures within <tools></tools> XML tags:
<tools>
{"type": "function", "function": {"name": "get_weather", "description": "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。", "parameters": {"type": "object", "properties": {"city": {"type": "string", "description": "城市名，例如 北京"}}, "required": ["city"]}}}
</tools>

For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call><|im_end|>
```

数一数：这段系统提示一共 176 个 token，其中工具的 JSON 占 85 个，其余 91 个是模板自带的说明文字和标记。

看倒数几行：模板用英文把便条的格式**又讲了一遍**。也就是说，哪怕模型没专门学过，它读了这段说明，也有机会照着写出来。这一点后面讲训练时会用到。

（这里的 token 数是这样数的：`<|im_start|>`、`<tool_call>` 这类特殊 token 各算 1 个，其余文字用实验页里的 o200k 分词器数。Qwen 自己的分词器数出来会略有出入，量级一样。）

## 整段上下文里，谁写了什么

五步走完，模型眼里的整段对话是下面这一串。每一行前面标了是谁写的：

```
程序  <|im_start|>system
程序  你是一个乐于助人的助手。… 工具清单 … 便条的格式说明 …<|im_end|>
程序  <|im_start|>user
用户  上海现在天气怎么样？
程序  <|im_end|>
程序  <|im_start|>assistant
模型  <tool_call>
模型  {"name": "get_weather", "arguments": {"city": "上海"}}
模型  </tool_call><|im_end|>
程序  <|im_start|>user
程序  <tool_response>
工具  {"city": "上海", "temperature": 24, "unit": "C", "condition": "多云", "humidity": 71}
程序  </tool_response><|im_end|>
程序  <|im_start|>assistant
模型  上海现在多云，气温 24 ℃，相对湿度 71%。<|im_end|>
```

有两处值得停下来看。

第一，**工具的结果放在一段 `user` 发言里**，外面包一对 `<tool_response>` 标记。在模型看来，工具结果和用户说的话地位相同：都是「别人告诉我的」，不是我自己写的。

第二，每次轮到模型，开头的 `<|im_start|>assistant` 是**程序**写的。程序写好这个开头，模型才从下一个 token 接着写。

按「谁写的」把 token 数加起来：

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="整段上下文里每一部分是谁写的、有多少 token">
<text x="8.0" y="27.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">程序</text><text x="48.0" y="27.0" font-size="15" text-anchor="start" style="fill:var(--fg)">系统提示与工具清单</text><rect x="200.0" y="11.0" width="190.0" height="22.0" rx="4" style="fill:var(--line)"/><text x="398.0" y="27.0" font-size="15" text-anchor="start" style="fill:var(--muted)">176</text><text x="8.0" y="65.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">程序</text><text x="48.0" y="65.0" font-size="15" text-anchor="start" style="fill:var(--fg)">对话模板的标记</text><rect x="200.0" y="49.0" width="22.7" height="22.0" rx="4" style="fill:var(--line)"/><text x="230.7" y="65.0" font-size="15" text-anchor="start" style="fill:var(--muted)">21</text><text x="8.0" y="103.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">用户</text><text x="48.0" y="103.0" font-size="15" text-anchor="start" style="fill:var(--fg)">问题</text><rect x="200.0" y="87.0" width="5.4" height="22.0" rx="4" style="fill:var(--fg)"/><text x="213.4" y="103.0" font-size="15" text-anchor="start" style="fill:var(--fg)">5</text><text x="8.0" y="141.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">模型</text><text x="48.0" y="141.0" font-size="15" text-anchor="start" style="fill:var(--fg)">便条</text><rect x="200.0" y="125.0" width="22.7" height="22.0" rx="4" style="fill:var(--accent)"/><text x="230.7" y="141.0" font-size="15" text-anchor="start" style="fill:var(--accent)">21</text><text x="8.0" y="179.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">工具</text><text x="48.0" y="179.0" font-size="15" text-anchor="start" style="fill:var(--fg)">查到的结果</text><rect x="200.0" y="163.0" width="33.5" height="22.0" rx="4" style="fill:var(--ok)"/><text x="241.5" y="179.0" font-size="15" text-anchor="start" style="fill:var(--ok)">31</text><text x="8.0" y="217.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">模型</text><text x="48.0" y="217.0" font-size="15" text-anchor="start" style="fill:var(--fg)">最终回答</text><rect x="200.0" y="201.0" width="20.5" height="22.0" rx="4" style="fill:var(--accent)"/><text x="228.5" y="217.0" font-size="15" text-anchor="start" style="fill:var(--accent)">19</text>
</svg>
<figcaption>图 4　整段对话 273 个 token 按「谁写的」分开。蓝色两行是模型写的，一共 40 个。</figcaption>
</figure>

逐项相加：

$$
176 + 21 + 5 + 21 + 31 + 19 = 273
$$

模型写的是便条 21 个加最终回答 19 个：

$$
\frac{21 + 19}{273} = \frac{40}{273} = 14.7\%
$$

整段对话里，模型自己写的不到六分之一。其余都是程序、用户和工具写给它读的。

再看两次请求各读了多少。第一次请求的输入是系统提示、用户的问题和模板标记：

$$
176 + 10 + 3 = 189
$$

第二次请求要把第一次的输入、便条、工具结果（连同包着它的标记）和新的开头全部带上：

$$
189 + 21 + 41 + 3 = 254
$$

两次合计读了 $189 + 254 = 443$ 个 token，写了 40 个。调一次工具，前面那 189 个 token 被读了两遍。Agent Loop 那一讲会看到，调的次数一多，这笔重复读的开销涨得很快。

<details class="pause"><summary>停一下：如果这次对话不带任何工具，直接让模型回答，输入要读多少个 token？少了多少？</summary>

不带工具时，系统提示只剩「你是一个乐于助人的助手。」和它的标记，没有工具清单和格式说明。加上用户的问题和助手的开头，输入一共 27 个 token，而且只需要请求一次。

带工具时两次请求一共读了 443 个，多读了 $443 - 27 = 416$ 个。所以「能调工具」不是免费的：代价是更长的输入和多一次请求，换来的是答案是真的。

</details>

## API 里长什么样

上面那一串 token，是自己部署开源模型时看到的样子。用 Anthropic、OpenAI 这些公司的 API 时，你看不到这串 token，看到的是 JSON。**两者是同一件事的两层**：你把工具清单放进请求的 `tools` 字段，服务器替你套模板、拼成 token；模型写出便条，服务器替你从输出里解析出来，整理成一个结构化的字段还给你。

拿 Anthropic 的 Messages API 举例。第一次请求：

```json
{
  "model": "claude-sonnet-5-5",
  "max_tokens": 1024,
  "tools": [{
    "name": "get_weather",
    "description": "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。",
    "input_schema": {
      "type": "object",
      "properties": { "city": { "type": "string", "description": "城市名，例如 北京" } },
      "required": ["city"]
    }
  }],
  "messages": [{ "role": "user", "content": "上海现在天气怎么样？" }]
}
```

还是那三样：名字、说明、参数的 schema，只是字段名叫 `input_schema`。模型的回复里，便条变成了一个 `tool_use` 内容块，并且 `stop_reason` 是 `tool_use`（对应「写完就停」）：

```json
{
  "role": "assistant",
  "content": [{
    "type": "tool_use",
    "id": "toolu_01A09q90qw90lq917835lq9",
    "name": "get_weather",
    "input": { "city": "上海" }
  }],
  "stop_reason": "tool_use"
}
```

你的程序读出 `name` 和 `input`，执行，把结果放进一条 `user` 消息的 `tool_result` 块里发回去，用 `tool_use_id` 对上是哪一次调用：

```json
{
  "role": "user",
  "content": [{
    "type": "tool_result",
    "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
    "content": "{\"city\":\"上海\",\"temperature\":24,\"unit\":\"C\",\"condition\":\"多云\",\"humidity\":71}"
  }]
}
```

这里也是 `user` 角色，和上一节 token 串里看到的一样。第二次请求把这三条消息（用户提问、助手的 `tool_use`、用户的 `tool_result`）连同原样的 `tools` 一起发出去，模型这次生成普通文本，`stop_reason` 回到 `end_turn`。

OpenAI 的字段名不同，流程一样。在 Chat Completions 里，便条放在助手消息的 `tool_calls` 数组里，结果用一条 `role: "tool"` 的消息送回；在较新的 Responses API 里，便条是一个 `type: "function_call"` 的输出项，结果用 `type: "function_call_output"` 送回，两边用 `call_id` 对上。有一处细节要记住：OpenAI 的 `arguments` 是一个 **JSON 字符串**，要先解析一次；Anthropic 的 `input` 已经是对象。实验 00 可以切换两种报文对照着看。

| | 开源模型（Qwen 模板） | Anthropic | OpenAI Chat Completions |
| --- | --- | --- | --- |
| 工具清单 | 模板写进系统提示 | `tools` 字段 | `tools` 字段 |
| 便条 | `<tool_call>` … `</tool_call>` | `tool_use` 块 | `tool_calls` 数组 |
| 停下的信号 | `<\|im_end\|>` | `stop_reason: "tool_use"` | `finish_reason: "tool_calls"` |
| 结果 | `user` 段里的 `<tool_response>` | `user` 消息里的 `tool_result` 块 | `role: "tool"` 的消息 |

到这里，「一次调用里发生了什么」讲完了。剩下一个更根本的问题：图 1 里那个只有 12.9% 的概率写便条的模型，是怎么变成该写的时候就写、而且写得对的？

## 模型是怎么学会的（一）：预训练已经会了一半

预训练那一讲说过，模型读过的文本里有海量的代码、API 文档和 JSON。所以两件事它在预训练之后就会：

- **写合法的 JSON。** 花括号要配对、键要加引号、冒号后面是值，这些它见过无数遍。
- **照着说明填空。** 文档里说「返回一个含 name 和 arguments 的对象」，后面跟着例子，这种文本到处都是。

所以最早让模型用工具的办法，根本不用训练：在提示里**演示几遍**就行。2022 年的 ReAct（Yao 等）就是这么做的：提示里先放几段写好的示范，每段按「想法 → 动作 → 观察结果」的固定格式写；模型读完示范，接着往下写时就会模仿这个格式，写出「动作：搜索[…]」。程序看到这一行就去搜索，把结果写在「观察结果：」后面。这就是 Prompt 工程那一讲里的少样本提示。

我们的模板里那几行英文格式说明，起的是同样的作用。这也是图 1 里 `<tool_call>` 能有 12.9%、而不是接近 0 的原因：模型没专门学过，但它读了说明。

只靠提示有两个毛病：

- **不稳。** 12.9% 的意思是大约 7.7 次里才有 1 次写便条，其余时候它凭印象编答案。
- **占地方。** 示范和说明每次请求都要带上，都是 token。

要让它稳，就得训练。训练需要数据：大量「在这里该调工具、调用长这样、结果是这样」的例子。预训练的文本里几乎没有这种东西，因为没有人在写文章时中途插一段 API 调用。第一个问题是：**这些数据从哪来？**

## 模型是怎么学会的（二）：Toolformer，让模型自己挑出该调的地方

2023 年 Meta 的 Toolformer（Schick 等）给了一个很巧的办法，不需要人来标注。它的核心想法只有一句话：

> **如果在一段文字中间插入一次工具调用和它的结果，能让模型把后面的文字预测得更准，这次调用就是有用的。**

这句话里的「预测得更准」是可以算出来的，用的就是预训练那一讲的损失。下面一步步算。

### 一句普通的话

拿一句普通的文字（比如来自一则天气简讯）：

> 上海现在的气温是 24 ℃，多云。

模型读到「上海现在的气温是」，要预测后面的内容。它不知道实时气温，所以轮到「24」这个 token 时，它只能瞎猜，给的概率很低。

Toolformer 做的事是：试着在「是」后面插入一次调用和结果，看后面是不是变得好猜了。它把调用写成方括号里的一行：

> 上海现在的气温是 [Weather(上海) → 24 ℃，多云] 24 ℃，多云。

### 只看后面 5 个 token，越近的越重要

插入位置后面的 token 依次是：空格、`24`、`␣℃`、`，`、`多`。Toolformer 给它们按远近配权重。先给一个没归一化的权重：

$$
\tilde{w}_t = \max(0,\ 1 - 0.2\,t)
$$

这里 $t$ 是「后面第几个 token」，从 0 数起。代入 $t = 0, 1, 2, 3, 4$：得到 $1.0$、$0.8$、$0.6$、$0.4$、$0.2$。到 $t = 5$ 时 $1 - 0.2 \times 5 = 0$，所以第 6 个及以后的 token 不看。

这 5 个数加起来是 $1.0 + 0.8 + 0.6 + 0.4 + 0.2 = 3.0$。每个除以 3.0，让权重的和等于 1：

$$
\begin{aligned}
w = (&0.333,\ 0.267,\ 0.200, \\
&0.133,\ 0.067)
\end{aligned}
$$

### 三种前缀，各算一次损失

现在让模型在三种情况下预测这 5 个 token，记下它给每个正确 token 的概率（示意数字）：

| 后面的 token | 权重 $w_t$ | 不插调用 | 只插调用，没有结果 | 调用 + 结果 |
| --- | --- | --- | --- | --- |
| 空格 | $0.333$ | $0.95$ | $0.95$ | $0.97$ |
| `24` | $0.267$ | $0.02$ | $0.03$ | $0.90$ |
| `␣℃` | $0.200$ | $0.90$ | $0.90$ | $0.95$ |
| `，` | $0.133$ | $0.60$ | $0.60$ | $0.65$ |
| `多` | $0.067$ | $0.25$ | $0.25$ | $0.90$ |

看 `24` 那一行：不插调用时模型只给 0.02，因为气温可以是几十个数里的任何一个；有了结果，答案就写在前面，概率升到 0.90。

加权损失的定义是：每个 token 的损失 $-\ln p$ 乘上它的权重，再加起来。

$$
L = \sum_{t=0}^{4} w_t \cdot \left(-\ln p_t\right)
$$

先算「不插调用」这一列。5 个概率取负对数，依次是 0.051、3.912、0.105、0.511、1.386。各乘权重再相加：

$$
\begin{aligned}
L(\text{不插}) &= 0.017 + 1.043 + 0.021 \\
&\quad + 0.068 + 0.092 \\
&\approx 1.242
\end{aligned}
$$

五项里第二项（`24` 那个 token）是 1.043，占了绝大部分：损失几乎全来自猜不出气温。

再算「调用 + 结果」这一列。负对数依次是 0.030、0.105、0.051、0.431、0.105：

$$
\begin{aligned}
&L(\text{调用 + 结果}) \\
&= 0.010 + 0.028 + 0.010 \\
&\quad + 0.057 + 0.007 \\
&\approx 0.113
\end{aligned}
$$

`24` 那一项从 1.043 降到了 0.028。

中间那一列同样算，得到 $L(\text{只插调用}) \approx 1.134$。（三个结果都是用没四舍五入的数算的，所以和你把上面几项直接相加可能差 0.001。）

### 判断：结果带来的好处够不够大

Toolformer 的判断规则是：

$$
L^- - L^+ \ \ge\ \tau_f
$$

三个符号分别是：

- $L^+$：有调用也有结果时的损失，这里是 0.113。
- $L^-$：「不插调用」和「只插调用没有结果」两个损失里**较小**的那个，这里是 $\min(1.242,\ 1.134) = 1.134$。
- $\tau_f$：门槛。论文里常用的一档是 1.0。

为什么 $L^-$ 要取两者里较小的？因为要确认好处来自**结果**，而不是来自调用那几个字本身。「Weather(上海)」这几个字哪怕没有结果，也可能给模型一点提示（让它知道后面要讲天气），所以要拿它作对照。

代入：

$$
\begin{aligned}
L^- - L^+ &= 1.134 - 0.113 \\
&= 1.021 \ \ge\ 1.0
\end{aligned}
$$

超过门槛，这次调用**留下**。

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="同一段后文在三种前缀下的加权损失">
<text x="140.0" y="33.0" font-size="15" text-anchor="end" style="fill:var(--fg)">不插调用</text><rect x="150.0" y="14.0" width="250.0" height="26.0" rx="4" style="fill:var(--line)"/><text x="408.0" y="33.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.242</text><text x="140.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--fg)">只插调用，没有结果</text><rect x="150.0" y="60.0" width="228.2" height="26.0" rx="4" style="fill:var(--line)"/><text x="386.2" y="79.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1.134</text><text x="140.0" y="125.0" font-size="15" text-anchor="end" style="fill:var(--accent)">调用 + 结果</text><rect x="150.0" y="106.0" width="22.7" height="26.0" rx="4" style="fill:var(--accent)"/><text x="180.7" y="125.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.113</text><line x1="172.7" y1="160" x2="172.7" y2="174" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="378.2" y1="160" x2="378.2" y2="174" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="172.7" y1="167" x2="378.2" y2="167" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="275.5" y="192.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">少了 1.021，超过门槛 1.0：留下</text>
</svg>
<figcaption>图 5　同样五个后续 token，在三种前缀下的加权损失。看橙色那一段：有了结果，损失少了多少。</figcaption>
</figure>

### 帮不上忙的调用，会被筛掉

换一句话：「上海是中国人口最多的城市之一。」在「上海是」后面同样插一次 `[Weather(上海) → 24 ℃，多云]`。天气对预测「中国人口最多的城市」没有帮助，三种情况下的概率几乎一样。同样的算法算出来，$L^- - L^+ = -0.017$，远低于门槛（还略微变差了，因为插进来一段无关的话）。这次调用**丢掉**。

所以这套筛选回答的正是「时机」问题：**哪些地方调工具真的有用。** 而且判断标准不是人定的，是模型自己的损失说的。

### 筛完之后

整个流程是三步：

1. **采样**：用几条示范做提示，让模型自己在大量普通文本里试着插入调用（位置和参数都由它来提）。
2. **执行**：把这些调用真的跑一遍，拿到结果。
3. **筛选**：按上面的规则，只留下有用的。

留下来的文本就是带着工具调用的训练数据。在上面继续训练（损失还是预测下一个 token），模型就学会了：在这种上下文里，接下来该写一次调用。

Toolformer 用的是 67 亿参数的 GPT-J，配了问答、维基百科搜索、计算器、翻译、日历五种工具。筛选很严：门槛取 1.0 时，计算器这一种工具最后只留下了 994 条。但训练后的效果很明显，在需要算术和查事实的题上，它超过了参数量约为它 26 倍的 GPT-3（1750 亿参数）。

<details class="pause"><summary>停一下：如果把门槛从 1.0 降到 0.5，留下来的数据会怎样？对训练出来的模型有什么影响？</summary>

门槛降低，更多调用能过关，数据变多。但多出来的那些，是「结果只带来一点点好处」的调用。模型在上面训练，会学到在好处不大的地方也调工具，也就是调得更勤。调工具有代价（多一次请求、多等一会儿），所以门槛是在「数据够不够多」和「调得值不值」之间取舍。实验 06 可以拖这个门槛看。

</details>

## 模型是怎么学会的（三）：SFT，教格式

Toolformer 证明了路走得通。今天的做法更直接：把「带工具的对话」按对话模板写好，当作监督微调（SFT）的数据。后训练那一讲讲过 SFT：给模型看「上文 + 示范回答」，损失还是预测下一个 token，但**只对助手写的部分算**。

我们那段 273 个 token 的对话，正好就是一条这样的样本。

### 哪些 token 算损失

后训练那一讲里，一条样本只有「提问」和「回答」两段，提问遮掉不算。带工具的样本多了两种东西：工具清单和工具结果。规则不变：**不是模型写的，一律不算。**

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="训练时只有模型写的两段计入损失">
<text x="8.0" y="27.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">程序</text><text x="48.0" y="27.0" font-size="15" text-anchor="start" style="fill:var(--muted)">系统提示与工具清单</text><rect x="200.0" y="11.0" width="190.0" height="22.0" rx="4" style="fill:var(--line)"/><text x="398.0" y="27.0" font-size="15" text-anchor="start" style="fill:var(--muted)">176 　不算</text><text x="8.0" y="65.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">程序</text><text x="48.0" y="65.0" font-size="15" text-anchor="start" style="fill:var(--muted)">对话模板的标记</text><rect x="200.0" y="49.0" width="22.7" height="22.0" rx="4" style="fill:var(--line)"/><text x="230.7" y="65.0" font-size="15" text-anchor="start" style="fill:var(--muted)">21 　不算</text><text x="8.0" y="103.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">用户</text><text x="48.0" y="103.0" font-size="15" text-anchor="start" style="fill:var(--muted)">问题</text><rect x="200.0" y="87.0" width="5.4" height="22.0" rx="4" style="fill:var(--line)"/><text x="213.4" y="103.0" font-size="15" text-anchor="start" style="fill:var(--muted)">5 　不算</text><text x="8.0" y="141.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">模型</text><text x="48.0" y="141.0" font-size="15" text-anchor="start" style="fill:var(--fg)">便条</text><rect x="200.0" y="125.0" width="22.7" height="22.0" rx="4" style="fill:var(--accent)"/><text x="230.7" y="141.0" font-size="15" text-anchor="start" style="fill:var(--accent)">21 　算损失</text><text x="8.0" y="179.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--muted)">工具</text><text x="48.0" y="179.0" font-size="15" text-anchor="start" style="fill:var(--muted)">查到的结果</text><rect x="200.0" y="163.0" width="33.5" height="22.0" rx="4" style="fill:var(--line)"/><text x="241.5" y="179.0" font-size="15" text-anchor="start" style="fill:var(--muted)">31 　不算</text><text x="8.0" y="217.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">模型</text><text x="48.0" y="217.0" font-size="15" text-anchor="start" style="fill:var(--fg)">最终回答</text><rect x="200.0" y="201.0" width="20.5" height="22.0" rx="4" style="fill:var(--accent)"/><text x="228.5" y="217.0" font-size="15" text-anchor="start" style="fill:var(--accent)">19 　算损失</text>
</svg>
<figcaption>图 6　同一段对话当训练样本用：只有蓝色的两段（40 个 token）算损失，其余 233 个只当上文读。</figcaption>
</figure>

工具结果为什么不算？因为它不是模型该预测的东西。「上海现在 24 ℃」是外面的世界决定的，模型要是被训练去预测它，学到的就是**自己编结果**，正好是我们最不想要的。算损失的只有 40 个 token，其余 233 个只作为上文。

### 便条的 21 个 token，损失在哪

先看便条这一段。下表是训练前模型给每个正确 token 的概率（示意数字；第 1 个就是图 1 里的 0.129）和对应的损失 $-\ln p$：

| 序号 | token | 概率 $p$ | 损失 $-\ln p$ | 决定点 |
| --- | --- | --- | --- | --- |
| 1 | `<tool_call>` | 0.129 | 2.046 | 要不要调 |
| 2 | `↵` | 0.900 | 0.105 |  |
| 3 | `{"` | 0.850 | 0.163 |  |
| 4 | `name` | 0.800 | 0.223 |  |
| 5 | `":` | 0.950 | 0.051 |  |
| 6 | `␣"` | 0.950 | 0.051 |  |
| 7 | `get` | 0.600 | 0.511 | 调哪个工具 |
| 8 | `_weather` | 0.970 | 0.030 |  |
| 9 | `",` | 0.950 | 0.051 |  |
| 10 | `␣"` | 0.900 | 0.105 |  |
| 11 | `arguments` | 0.850 | 0.163 |  |
| 12 | `":` | 0.970 | 0.030 |  |
| 13 | `␣{"` | 0.900 | 0.105 |  |
| 14 | `city` | 0.750 | 0.288 |  |
| 15 | `":` | 0.970 | 0.030 |  |
| 16 | `␣"` | 0.950 | 0.051 |  |
| 17 | `上海` | 0.850 | 0.163 | 参数填什么 |
| 18 | `"}` | 0.800 | 0.223 |  |
| 19 | `}↵` | 0.900 | 0.105 |  |
| 20 | `</tool_call>` | 0.850 | 0.163 |  |
| 21 | `<\|im_end\|>` | 0.500 | 0.693 | 写完就停 |

<figure class="fig">
<svg viewBox="0 0 480 202" role="img" aria-label="便条里 21 个 token 各自的损失">
<rect x="14.0" y="46.0" width="16.5" height="130.0" rx="2" style="fill:var(--warn)"/><text x="22.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--warn)">1</text><rect x="35.5" y="169.3" width="16.5" height="6.7" rx="2" style="fill:var(--accent)"/><text x="43.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="57.0" y="165.7" width="16.5" height="10.3" rx="2" style="fill:var(--accent)"/><text x="65.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="78.5" y="161.8" width="16.5" height="14.2" rx="2" style="fill:var(--accent)"/><text x="86.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">4</text><rect x="100.0" y="172.7" width="16.5" height="3.3" rx="2" style="fill:var(--accent)"/><text x="108.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">5</text><rect x="121.5" y="172.7" width="16.5" height="3.3" rx="2" style="fill:var(--accent)"/><text x="129.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">6</text><rect x="143.0" y="143.5" width="16.5" height="32.5" rx="2" style="fill:var(--warn)"/><text x="151.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--warn)">7</text><rect x="164.5" y="174.1" width="16.5" height="1.9" rx="2" style="fill:var(--accent)"/><text x="172.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">8</text><rect x="186.0" y="172.7" width="16.5" height="3.3" rx="2" style="fill:var(--accent)"/><text x="194.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">9</text><rect x="207.5" y="169.3" width="16.5" height="6.7" rx="2" style="fill:var(--accent)"/><text x="215.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">10</text><rect x="229.0" y="165.7" width="16.5" height="10.3" rx="2" style="fill:var(--accent)"/><text x="237.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">11</text><rect x="250.5" y="174.1" width="16.5" height="1.9" rx="2" style="fill:var(--accent)"/><text x="258.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">12</text><rect x="272.0" y="169.3" width="16.5" height="6.7" rx="2" style="fill:var(--accent)"/><text x="280.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">13</text><rect x="293.5" y="157.7" width="16.5" height="18.3" rx="2" style="fill:var(--accent)"/><text x="301.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">14</text><rect x="315.0" y="174.1" width="16.5" height="1.9" rx="2" style="fill:var(--accent)"/><text x="323.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">15</text><rect x="336.5" y="172.7" width="16.5" height="3.3" rx="2" style="fill:var(--accent)"/><text x="344.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">16</text><rect x="358.0" y="165.7" width="16.5" height="10.3" rx="2" style="fill:var(--warn)"/><text x="366.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--warn)">17</text><rect x="379.5" y="161.8" width="16.5" height="14.2" rx="2" style="fill:var(--accent)"/><text x="387.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">18</text><rect x="401.0" y="169.3" width="16.5" height="6.7" rx="2" style="fill:var(--accent)"/><text x="409.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">19</text><rect x="422.5" y="165.7" width="16.5" height="10.3" rx="2" style="fill:var(--accent)"/><text x="430.8" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--muted)">20</text><rect x="444.0" y="132.0" width="16.5" height="44.0" rx="2" style="fill:var(--warn)"/><text x="452.2" y="193.0" font-size="12" text-anchor="middle" style="fill:var(--warn)">21</text><text x="14.0" y="38.0" font-size="14" text-anchor="start" style="fill:var(--warn)">&lt;tool_call&gt; 2.05</text><text x="151.2" y="135.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">get 0.51</text><text x="366.2" y="157.7" font-size="14" text-anchor="middle" style="fill:var(--warn)">上海 0.16</text><text x="460.5" y="124.0" font-size="14" text-anchor="end" style="fill:var(--warn)">&lt;|im_end|&gt; 0.69</text>
</svg>
<figcaption>图 7　便条里每个 token 的损失 −ln <i>p</i>（横轴是表里的序号）。橙色四根是决定点，蓝色的格式 token 几乎没有损失。</figcaption>
</figure>

21 个损失加起来是 5.352。其中四个决定点的损失是：

$$
2.046 + 0.511 + 0.163 + 0.693 = 3.412
$$

占总数的：

$$
\frac{3.412}{5.352} = 63.8\%
$$

4 个 token 占了近三分之二的损失，光是第 1 个（要不要调）就占 38.2%。其余 17 个格式 token 概率本来就高，因为模型会写 JSON，模板里又刚讲过格式。

这说明了 SFT 在这里主要教什么：**格式它差不多已经会了，要教的是那几个决定。** 梯度下降改得最多的，正是损失最大的地方。

### 朝「写便条」走一步

看第 1 个 token。后训练那一讲推过：交叉熵损失对每个分数的梯度，等于「模型给的概率 − 正确答案」，即 $p_k - y_k$。这里正确答案是 `<tool_call>`，所以它的 $y = 1$，其余三个候选 $y = 0$：

| 候选 | $p_k$ | $y_k$ | 梯度 $p_k - y_k$ |
| --- | --- | --- | --- |
| 上海 | $0.579$ | $0$ | $0.579$ |
| `<tool_call>` | $0.129$ | $1$ | $-0.871$ |
| 抱歉 | $0.213$ | $0$ | $0.213$ |
| 请 | $0.078$ | $0$ | $0.078$ |

梯度下降是每个分数**减去**学习率乘梯度。学习率取 1：

$$
\begin{aligned}
z_{\text{上海}} &= 2.0 - 0.579 = 1.421 \\
z_{\texttt{<tool\_call>}} &= 0.5 + 0.871 = 1.371 \\
z_{\text{抱歉}} &= 1.0 - 0.213 = 0.787 \\
z_{\text{请}} &= 0.0 - 0.078 = -0.078
\end{aligned}
$$

新分数再过一遍 softmax（算法和开头一样）：

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="SFT 一步之前与之后四个候选的概率">
<text x="118.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--muted)">训练前</text><text x="308.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--muted)">走一步之后</text><text x="108.0" y="62.0" font-size="15" text-anchor="end" style="fill:var(--fg)">上海</text><rect x="118.0" y="44.0" width="100.0" height="24.0" rx="4" style="fill:var(--line)"/><text x="224.0" y="62.0" font-size="15" text-anchor="start" style="fill:var(--muted)">57.9%</text><rect x="308.0" y="44.0" width="63.8" height="24.0" rx="4" style="fill:var(--line)"/><text x="377.8" y="62.0" font-size="15" text-anchor="start" style="fill:var(--muted)">37.0%</text><text x="108.0" y="102.0" font-size="15" text-anchor="end" style="fill:var(--accent)">&lt;tool_call&gt;</text><rect x="118.0" y="84.0" width="22.3" height="24.0" rx="4" style="fill:var(--accent)"/><text x="146.3" y="102.0" font-size="15" text-anchor="start" style="fill:var(--accent)">12.9%</text><rect x="308.0" y="84.0" width="60.7" height="24.0" rx="4" style="fill:var(--accent)"/><text x="374.7" y="102.0" font-size="15" text-anchor="start" style="fill:var(--accent)">35.2%</text><text x="108.0" y="142.0" font-size="15" text-anchor="end" style="fill:var(--fg)">抱歉</text><rect x="118.0" y="124.0" width="36.8" height="24.0" rx="4" style="fill:var(--line)"/><text x="160.8" y="142.0" font-size="15" text-anchor="start" style="fill:var(--muted)">21.3%</text><rect x="308.0" y="124.0" width="33.9" height="24.0" rx="4" style="fill:var(--line)"/><text x="347.9" y="142.0" font-size="15" text-anchor="start" style="fill:var(--muted)">19.6%</text><text x="108.0" y="182.0" font-size="15" text-anchor="end" style="fill:var(--fg)">请</text><rect x="118.0" y="164.0" width="13.5" height="24.0" rx="4" style="fill:var(--line)"/><text x="137.5" y="182.0" font-size="15" text-anchor="start" style="fill:var(--muted)">7.8%</text><rect x="308.0" y="164.0" width="14.3" height="24.0" rx="4" style="fill:var(--line)"/><text x="328.3" y="182.0" font-size="15" text-anchor="start" style="fill:var(--muted)">8.3%</text>
</svg>
<figcaption>图 8　朝「&lt;tool_call&gt;」走一步（学习率 1）：它从 12.9% 升到 35.2%，原来最高的「上海」降得最多。</figcaption>
</figure>

一步之后，`<tool_call>` 从 12.9% 升到 35.2%，「上海」从 57.9% 降到 37.0%，损失从 2.046 降到 1.045。接着走：第 3 步 71.1%，第 5 步 83.1%，第 10 步 92.0%。

（为了能手算，这里把 4 个分数当成可以直接调的参数。真实模型里分数由几十亿个参数算出来，梯度经反向传播传回去，但最后一层收到的就是这个 $p - y$。）

到这里看起来问题解决了：训练几步，模型就会写便条了。但这里藏着一个坑。

## 模型是怎么学会的（四）：SFT，教时机

上一节只用了一条样本，而且是一条**该调**工具的样本。如果训练数据全是这种样本，模型学到的会是什么？

### 把问题缩成两类

为了看清楚，把四个候选并成两类：**写便条**（`<tool_call>`）和**直接答**（其余三个）。两类的 softmax 很简单：给「写便条」一个分数 $z$，「直接答」的分数固定为 0，那么

$$
p(\text{写便条}) = \frac{e^{z}}{e^{z} + e^{0}} = \frac{e^{z}}{e^{z} + 1}
$$

训练前写便条的概率是 0.129，直接答是 $1 - 0.129 = 0.871$。反过来求这时的 $z$：由上式，$e^{z} = p / (1 - p)$，所以

$$
z = \ln\frac{0.129}{0.871} = \ln 0.148 = -1.908
$$

（验算：$e^{-1.908} = 0.148$，$0.148 / (1 + 0.148) = 0.129$。）

### 分数由两部分组成

模型要学的是「看情况」：有的问题该调，有的不该。所以分数不能是一个固定的数，得跟问题有关。用最简单的形式：

$$
z = b + w \cdot x
$$

- $x$ 是问题的一个特征：答案**需要外面的实时信息**时 $x = 1$，模型自己的知识就够时 $x = 0$。「上海现在天气怎么样？」是 $x = 1$；「水的沸点是多少？」是 $x = 0$。（真实模型里没有人给它这个 $x$，是它内部自己从问题里算出来的一个量。这里把它直接写出来。）
- $b$ 是不看问题的**底分**：不管问什么，都有多想写便条。
- $w$ 是特征的**权重**：需要实时信息这件事，让它多想写便条多少。

训练前 $b = -1.908$，$w = 0$。$w = 0$ 的意思是模型还不区分两种问题：两个问题写便条的概率都是 12.9%。

### 梯度

损失对 $z$ 的梯度还是 $p - y$（$y = 1$ 表示这条样本该写便条，$y = 0$ 表示不该）。$z = b + w x$，所以：

- $b$ 变大 1，$z$ 就变大 1，$b$ 的梯度就是 $p - y$。
- $w$ 变大 1，$z$ 变大 $x$，$w$ 的梯度是 $(p - y) \cdot x$。

注意第二条：$x = 0$ 的样本，对 $w$ 的梯度是 0。**不需要实时信息的问题，只能改底分 $b$，改不了 $w$。**

### 情况一：只有该调的例子

训练数据只有一条：天气问题，$x = 1$，$y = 1$。第一步：

$$
\begin{aligned}
p - y &= 0.129 - 1 = -0.871 \\
b &\leftarrow -1.908 + 0.871 = -1.037 \\
w &\leftarrow 0 + 0.871 = 0.871
\end{aligned}
$$

$b$ 和 $w$ 涨了一样多（因为 $x = 1$，两个梯度相等）。现在看两个问题：

- 天气问题：$z = b + w = -1.037 + 0.871$，写便条的概率 45.9%。
- 沸点问题：$z = b = -1.037$，写便条的概率 26.2%。

沸点问题从来没出现在训练数据里，但它写便条的概率也从 12.9% 涨到了 26.2%，因为底分 $b$ 被一起抬高了。继续训练：

| 步数 | $w$ | $b$ | 天气问题写便条 | 沸点问题写便条 |
| --- | --- | --- | --- | --- |
| 0 | $0.000$ | $-1.908$ | 12.9% | 12.9% |
| 1 | $0.871$ | $-1.037$ | 45.9% | 26.2% |
| 2 | $1.412$ | $-0.495$ | 71.4% | 37.9% |
| 3 | $1.698$ | $-0.210$ | 81.6% | 44.8% |
| 5 | $2.017$ | $0.110$ | 89.3% | 52.7% |
| 10 | $2.409$ | $0.501$ | 94.8% | 62.3% |

10 步之后，天气问题 94.8%，很好；但沸点问题也到了 62.3%。模型学成了**什么都想查一下**：问它水的沸点，它也多半要去调一次天气工具。

### 情况二：加上不该调的例子

数据里再加一条：沸点问题，$x = 0$，$y = 0$，示范回答是直接写「100 ℃」。每一步把两条样本的梯度加起来。第一步：

- 天气样本：$p - y = -0.871$，对 $b$ 和 $w$ 的梯度都是 $-0.871$。
- 沸点样本：$p - y = 0.129 - 0 = 0.129$，对 $b$ 的梯度是 $0.129$，对 $w$ 的梯度是 $0.129 \times 0 = 0$。

加起来：$w$ 的梯度是 $-0.871$，$b$ 的梯度是 $-0.871 + 0.129 = -0.741$。更新：

$$
\begin{aligned}
w &\leftarrow 0 + 0.871 = 0.871 \\
b &\leftarrow -1.908 + 0.741 = -1.166
\end{aligned}
$$

（$b$ 的结果用没四舍五入的数算，和直接加可能差 0.001。）$w$ 和上面涨得一样多，$b$ 涨得少了，因为沸点样本在往回拉。继续：

| 步数 | $w$ | $b$ | 天气问题写便条 | 沸点问题写便条 |
| --- | --- | --- | --- | --- |
| 0 | $0.000$ | $-1.908$ | 12.9% | 12.9% |
| 1 | $0.871$ | $-1.166$ | 42.7% | 23.8% |
| 2 | $1.444$ | $-0.830$ | 64.9% | 30.4% |
| 3 | $1.795$ | $-0.783$ | 73.4% | 31.4% |
| 5 | $2.288$ | $-0.908$ | 79.9% | 28.7% |
| 10 | $3.146$ | $-1.321$ | 86.1% | 21.1% |

看 $b$ 那一列：前 3 步还在涨，之后掉头往下。因为沸点问题写便条的概率一高，它往回拉的梯度就变大。而 $w$ 一直在涨。**区分两种问题的任务，被交给了 $w$。** 10 步之后是 86.1% 对 21.1%，训练到 50 步是 96.1% 对 5.9%。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="两种训练数据下，两个问题写便条的概率随训练步数的变化">
<text x="44.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">只有该调的例子</text><line x1="44" y1="194" x2="234" y2="194" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44" y1="44" x2="44" y2="194" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="38.0" y="49.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><text x="38.0" y="124.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><text x="38.0" y="199.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><line x1="44" y1="119.0" x2="234" y2="119.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><polyline points="44.0,174.6 63.0,125.2 82.0,86.8 101.0,71.6 120.0,64.3 139.0,60.0 158.0,57.2 177.0,55.2 196.0,53.8 215.0,52.6 234.0,51.7" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="234.0" cy="51.7" r="4" style="fill:var(--accent)"/><polyline points="44.0,174.6 63.0,154.7 82.0,137.2 101.0,126.8 120.0,120.0 139.0,114.9 158.0,110.9 177.0,107.7 196.0,105.0 215.0,102.6 234.0,100.6" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><circle cx="234.0" cy="100.6" r="4" style="fill:var(--warn)"/><text x="226.0" y="43.7" font-size="14" text-anchor="end" style="fill:var(--accent)">天气 94.8%</text><text x="226.0" y="140.6" font-size="14" text-anchor="end" style="fill:var(--warn)">沸点 62.3%</text><text x="44.0" y="212.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="234.0" y="212.0" font-size="13" text-anchor="end" style="fill:var(--muted)">第 10 步</text><text x="284.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">该调的 + 不该调的</text><line x1="284" y1="194" x2="474" y2="194" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="284" y1="44" x2="284" y2="194" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="278.0" y="49.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><text x="278.0" y="124.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><text x="278.0" y="199.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><line x1="284" y1="119.0" x2="474" y2="119.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><polyline points="284.0,174.6 303.0,130.0 322.0,96.7 341.0,84.0 360.0,77.9 379.0,74.2 398.0,71.5 417.0,69.4 436.0,67.6 455.0,66.1 474.0,64.8" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="474.0" cy="64.8" r="4" style="fill:var(--accent)"/><polyline points="284.0,174.6 303.0,158.4 322.0,148.5 341.0,146.9 360.0,148.5 379.0,150.9 398.0,153.5 417.0,156.0 436.0,158.3 455.0,160.5 474.0,162.4" style="stroke:var(--warn);stroke-width:2.5;fill:none"/><circle cx="474.0" cy="162.4" r="4" style="fill:var(--warn)"/><text x="466.0" y="56.8" font-size="14" text-anchor="end" style="fill:var(--accent)">天气 86.1%</text><text x="466.0" y="182.4" font-size="14" text-anchor="end" style="fill:var(--warn)">沸点 21.1%</text><text x="284.0" y="212.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="474.0" y="212.0" font-size="13" text-anchor="end" style="fill:var(--muted)">第 10 步</text>
</svg>
<figcaption>图 9　纵轴是「写便条」的概率。蓝线是天气问题（该调），橙线是沸点问题（不该调）。左边两条线一起涨；右边才分得开。</figcaption>
</figure>

这就是为什么工具调用的训练数据里，一定要有**给了工具却不该用**的例子：闲聊、常识问题、工具清单里没有合适工具的问题。没有这些反例，模型分不清「该调」和「有工具可调」。评测工具调用能力的 Berkeley Function-Calling Leaderboard 专门有一类题叫 irrelevance（不相关）：给一个问题和一组都帮不上忙的工具，正确的做法是一个都不调。

<details class="pause"><summary>停一下：反过来，如果训练数据里不该调的例子远远多于该调的，模型会偏向哪一边？</summary>

每条不该调的样本都在把底分 <i>b</i> 往下拉。反例多，<i>b</i> 被拉得很低；该调的例子少，<i>w</i> 涨得慢。结果是天气这类问题的分数 <i>b</i> + <i>w</i> 也不够高，模型该查的时候不查，凭印象编一个答案。两种毛病「明明知道却去查」和「明明该查却瞎编」，对应的就是正例和反例的比例偏向了哪一边。实验 07 可以分别调两种样本的条数。

</details>

## 模型是怎么学会的（五）：数据从哪来

SFT 需要成千上万条带工具的对话，而且工具要够杂，模型才能学会「读说明、用没见过的工具」，而不是只背下 `get_weather` 一个。真人一条条写太慢，所以这些数据大多是**合成**的：让一个强模型来写，再用程序检查。

两个公开得比较完整的例子：

- **APIGen**（Salesforce，2024）：收集了 3,673 个可以真实执行的 API，分 21 类；让模型针对这些 API 编写「问题 + 调用」，每一条再过三道检查：格式对不对（是不是合法 JSON、参数齐不齐）、**真的执行一遍**看能不能跑通、再让另一个模型判断结果是不是回答了问题。三道都过的才留下，最后公开了 60,000 条。
- **Kimi K2**（Moonshot，2025）：先收集 3,000 多个真实的 MCP 工具（MCP 是给工具定的一个统一插口，后面有一讲专门讲），再让模型仿照着造出 20,000 多个合成工具；然后生成各种任务，用一个模型扮演用户、一个模型扮演工具（工具模拟器），让被训练的模型在中间多轮调用；最后用一个模型当裁判，按事先写好的评分标准筛掉不合格的轨迹。

两者的思路和 Toolformer 一脉相承：**先大量生成，再用能自动检查的标准筛。** 变化在于检查标准：Toolformer 看损失降了多少，APIGen 看能不能真的执行，Kimi K2 看任务完成得合不合格。

## 模型是怎么学会的（六）：强化学习，教策略

SFT 是照着示范学。但真实任务往往要调好几次工具，怎么安排没有唯一的示范：先查哪个、要不要并行、结果不对要不要换个参数再查。这些要靠模型**自己试**。

做法是后训练那一讲讲过的可验证奖励的强化学习：同一个问题让模型做几遍，程序判对错，做对的做法被加强。只是这里的「做一遍」不再是写一个回答，而是一条**轨迹**：模型写便条 → 程序执行 → 结果回来 → 模型再写 …… 直到给出最终回答。

换一个要调两次的问题：「上海和北京现在哪个更热？」（天气接口里上海 24 ℃，北京 19 ℃，正确答案是上海。）让模型跑 4 条轨迹，程序只检查最终回答：

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="同一个问题的四条轨迹、奖励和组内优势">
<text x="10.0" y="22.0" font-size="14" text-anchor="start" style="fill:var(--muted)">怎么做的</text><text x="206.0" y="22.0" font-size="14" text-anchor="start" style="fill:var(--muted)">最终回答</text><text x="300.0" y="22.0" font-size="14" text-anchor="start" style="fill:var(--muted)">奖励</text><text x="372.0" y="22.0" font-size="14" text-anchor="start" style="fill:var(--muted)">优势</text><rect x="8.0" y="36.0" width="186.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="16.0" y="57.5" font-size="14" text-anchor="start" style="fill:var(--fg)">两个城市都查</text><text x="206.0" y="57.5" font-size="14" text-anchor="start" style="fill:var(--ok)">上海更热</text><text x="314.0" y="57.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="410.0" y="42.0" width="40.0" height="20.0" rx="3" style="fill:var(--ok)"/><text x="456.0" y="57.5" font-size="15" text-anchor="start" style="fill:var(--ok)">+1</text><rect x="8.0" y="78.0" width="186.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="16.0" y="99.5" font-size="14" text-anchor="start" style="fill:var(--fg)">只查上海，北京凭印象</text><text x="206.0" y="99.5" font-size="14" text-anchor="start" style="fill:var(--warn)">北京更热</text><text x="314.0" y="99.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="370.0" y="84.0" width="40.0" height="20.0" rx="3" style="fill:var(--warn)"/><text x="364.0" y="99.5" font-size="15" text-anchor="end" style="fill:var(--warn)">−1</text><rect x="8.0" y="120.0" width="186.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="16.0" y="141.5" font-size="14" text-anchor="start" style="fill:var(--fg)">一个都不查</text><text x="206.0" y="141.5" font-size="14" text-anchor="start" style="fill:var(--warn)">北京更热</text><text x="314.0" y="141.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="370.0" y="126.0" width="40.0" height="20.0" rx="3" style="fill:var(--warn)"/><text x="364.0" y="141.5" font-size="15" text-anchor="end" style="fill:var(--warn)">−1</text><rect x="8.0" y="162.0" width="186.0" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="16.0" y="183.5" font-size="14" text-anchor="start" style="fill:var(--fg)">两个城市都查</text><text x="206.0" y="183.5" font-size="14" text-anchor="start" style="fill:var(--ok)">上海更热</text><text x="314.0" y="183.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="410.0" y="168.0" width="40.0" height="20.0" rx="3" style="fill:var(--ok)"/><text x="456.0" y="183.5" font-size="15" text-anchor="start" style="fill:var(--ok)">+1</text><line x1="410" y1="32" x2="410" y2="204" style="stroke:var(--muted);stroke-width:1.2;fill:none"/>
</svg>
<figcaption>图 10　同一个问题跑 4 条轨迹。程序只看最终回答对不对；两个城市都查的两条优势是 +1，被加强。</figcaption>
</figure>

4 个奖励是 1、0、0、1。平均是 $(1 + 0 + 0 + 1) / 4 = 0.5$，标准差也是 0.5。每条轨迹的**优势**是「奖励减平均，再除以标准差」：答对的是 $(1 - 0.5) / 0.5 = +1$，答错的是 $(0 - 0.5) / 0.5 = -1$。

更新的方向和后训练那一讲的 GRPO 一样：优势为正的轨迹里，模型自己写的每个 token 概率被调高；优势为负的被调低。于是「两个城市都查」这种做法里的每一个决定（第一张便条查上海、第二张便条查北京、拿到两个结果再回答）都被加强了，「只查一个，另一个凭印象」被削弱了。

没有人写过「比较两个城市要查两次」这条规则。模型是从「查全了才答得对」这个结果里学到的。这和推理模型那一讲是同一回事：那里模型从奖励里学会了多想几步，这里学会了多查几次。

有两点和单轮不同，对齐那一讲的「Agent 的强化学习」一节有更详细的例子，这里只提结论：

- **工具结果不算模型的。** 和 SFT 一样，轨迹里工具返回的 token 不计入损失，只更新模型自己写的部分。
- **奖励要用模型改不了的东西来算。** 模型会钻空子：如果「测试通过」就给奖励，而测试文件它自己能改，它就会学会去改测试。

## 学出来的东西会出错：校验与重试

工具调用是学出来的，不是写死的规则，所以它会出错。回到图 7 上面那张表：`get` 的概率是 0.60，「上海」是 0.85，都不是 1。按概率抽 token，就有抽到别的可能。常见的错有这几种：

- 参数类型不对：该是字符串的写成了数字。
- 漏了必填的参数。
- 多了 schema 里没有的字段。
- 工具名是编的：清单里根本没有这个工具。
- 不是合法的 JSON：少一个括号。

所以五步里的第 3 步，程序必须**先拿 schema 检查，再执行**。检查不过怎么办？不要让程序报错退出，那样模型什么都不知道。正确的做法是把错误当成这次调用的「结果」，写清楚哪里错了，照常发回去。Anthropic 的写法是在 `tool_result` 里加 `is_error: true`：

```json
{
  "type": "tool_result",
  "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
  "is_error": true,
  "content": "参数 city 必须是字符串，收到的是数字 21。"
}
```

模型读到这条，下一轮通常会改好重写一张便条。它能改，是因为训练数据里也有「调用出错 → 读错误信息 → 改正」的例子。

另一个办法是让错的参数根本写不出来。Prompt 工程那一讲讲过**受约束解码**：每一步把不符合 schema 的 token 的概率直接清零，再从剩下的里面挑。OpenAI 和 Anthropic 都提供这个开关，在工具定义上写 `strict: true`，模型写出的参数就保证符合 schema。它保证的是**形状**对（类型、必填、枚举），不保证**内容**对：城市该填「上海」却填了「北京」，schema 是查不出来的。

## 工具定义每一轮都要付 token

前面数过：一个 `get_weather`，工具 JSON 就是 85 个 token，而且两次请求里各出现一次。工具定义有三个特点：

- **每一轮都要完整地发。** 模型没有记忆，这一轮不发，它就不知道有这个工具。
- **数量一多就可观。** 实验 01 用分词器数过（Anthropic 的紧凑格式）：一个带一段说明的 `get_weather` 是 82 个 token，三个常用工具 218 个，八个工具、每个都带例子和注意事项是 1,134 个。
- **API 还会自动加一段。** Anthropic 的文档写明，请求里只要带了 `tools`，就会自动附加一段让模型会用工具的系统提示。前面例子里的 Claude Sonnet 5.5，这段是 286 个 token；更新的 Sonnet 5.6 是 285 个（2026 年 12 月 28 日查）。这段话的作用，就和 Qwen 模板里那几行格式说明一样。

在 20 万 token 的窗口里，这点开销不算什么。但工具挂到几十个时，光定义就是几千 token，每一轮都重付；工具的结果也留在对话里，后面每一轮都要重读。后面几讲里「工具要按需加载、结果要压缩」的做法，都是从这里来的。

## 并行：一张便条不够，就一次写几张

模型可以在一次回复里连着写**几张**便条。只要这几次调用互不依赖，程序就能同时发出去。

拿三个互不相关的查询（查天气 320 ms、查航班 880 ms、查汇率 160 ms），模型每生成一轮要 600 ms。

**串行**：模型写一张便条，等结果，再写下一张。三个工具要模型生成 3 轮，最后总结再 1 轮，一共 4 轮：

$$
\begin{aligned}
&4 \times 600 + (320 + 880 + 160) \\
&= 2400 + 1360 = 3,760\ \text{ms}
\end{aligned}
$$

**并行**：模型一轮写三张便条，三个工具同时跑，等最慢的那个回来，再总结 1 轮，一共 2 轮：

$$
\begin{aligned}
&2 \times 600 + \max(320,\ 880,\ 160) \\
&= 1200 + 880 = 2,080\ \text{ms}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="三个工具串行调用与并行调用的时间线">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">串行：一轮调一个，共 3,760 ms</text><rect x="52.0" y="30.0" width="66.7" height="18.0" rx="3" style="fill:var(--line)"/><rect x="118.7" y="30.0" width="35.6" height="18.0" rx="3" style="fill:var(--warn)"/><rect x="154.3" y="30.0" width="66.7" height="18.0" rx="3" style="fill:var(--line)"/><rect x="221.0" y="30.0" width="97.8" height="18.0" rx="3" style="fill:var(--warn)"/><rect x="318.8" y="30.0" width="66.7" height="18.0" rx="3" style="fill:var(--line)"/><rect x="385.5" y="30.0" width="17.8" height="18.0" rx="3" style="fill:var(--warn)"/><rect x="403.3" y="30.0" width="66.7" height="18.0" rx="3" style="fill:var(--line)"/><text x="8.0" y="44.0" font-size="13" text-anchor="start" style="fill:var(--muted)">时间</text><text x="8.0" y="94.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">并行：一轮调三个，共 2,080 ms</text><rect x="52.0" y="104.0" width="66.7" height="18.0" rx="3" style="fill:var(--line)"/><rect x="118.7" y="128.0" width="35.6" height="18.0" rx="3" style="fill:var(--accent)"/><text x="160.3" y="142.0" font-size="13" text-anchor="start" style="fill:var(--muted)">get_weather 320 ms</text><rect x="118.7" y="152.0" width="97.8" height="18.0" rx="3" style="fill:var(--accent)"/><text x="222.5" y="166.0" font-size="13" text-anchor="start" style="fill:var(--muted)">search_flights 880 ms</text><rect x="118.7" y="176.0" width="17.8" height="18.0" rx="3" style="fill:var(--accent)"/><text x="142.5" y="190.0" font-size="13" text-anchor="start" style="fill:var(--muted)">get_fx_rate 160 ms</text><rect x="216.5" y="104.0" width="66.7" height="18.0" rx="3" style="fill:var(--line)"/><text x="8.0" y="118.0" font-size="13" text-anchor="start" style="fill:var(--muted)">时间</text><rect x="52.0" y="210.0" width="14.0" height="14.0" rx="3" style="fill:var(--line)"/><text x="72.0" y="222.0" font-size="13" text-anchor="start" style="fill:var(--muted)">模型生成一轮 600 ms</text>
</svg>
<figcaption>图 11　灰色是模型生成，彩色是工具在跑。串行要模型生成 4 轮，并行只要 2 轮。</figcaption>
</figure>

省下 $3,760 - 2,080 = 1,680$ ms。拆开看：其中 $2 \times 600 = 1,200$ ms 是少生成了两轮，只有 $1360 - 880 = 480$ ms 来自工具同时跑。**并行省下的主要是模型的轮数。**

并行只对互不依赖的调用有效。「先查航班号，再查这班飞机的状态」后一次的参数要等前一次的结果，只能串行。另外，工具有副作用（发邮件、下单）而你想一次只批准一个动作时，可以关掉并行：Anthropic 在 `tool_choice` 里设 `disable_parallel_tool_use`，OpenAI 用 `parallel_tool_calls`。

## 实验里讲了什么

0. **一次 tool call 的来回**：左边消息列表、右边真实报文，点「下一步」走完五步；天气来自一张标明了的示例表，计算器和单位换算在页内真算；可切换 Anthropic / OpenAI 两种报文。
1. **工具定义占多少 token**：勾选工具、改说明长度，用分词器数出 token，看它在 8k / 32k / 200k 窗口里占多大。
2. **参数校验**：页内实现了一个最小的 JSON Schema 校验器，七种模型输出逐一看报错，并给出把错误回给模型的报文。
3. **并行工具调用**：三个查询的串行与并行时间线，工具耗时和模型生成耗时都可以拖。
4. **结果太长**：原样返回、截断、摘要三种做法的 token 对比。
5. **选哪个工具**：用一棵写死的规则树把「调还是不调」的决定画出来，并说明真模型里没有这棵树。
6. **Toolformer 的筛选**：拖动「没有结果时」和「有结果时」模型猜中关键 token 的概率，以及门槛，看加权损失怎么变、这次调用留不留。
7. **教时机**：调该调的例子和不该调的例子各有几条，看训练中两个问题写便条的概率怎么走。
8. **一条训练样本**：整段对话逐 token 显示是谁写的、算不算损失；可以打开「把工具结果也算进去」，看损失被什么占满。

## 和前后两讲的关系

模型篇讲的是模型**内部**；Agent 篇讲的是模型**外面的那个程序**。这一讲站在两者中间：前半讲是程序这一侧（拼请求、解析便条、执行、回填），后半讲是模型这一侧（它为什么会写便条）。后半讲用到的工具都来自模型篇：预测下一个 token 的损失（预训练）、对话模板与 SFT 的损失遮罩（后训练）、可验证奖励的强化学习（后训练、对齐、推理模型）。上一讲 Prompt 工程讲请求里那串 token 怎么写，这一讲在里面加上工具清单。

这一讲用的工具只有一个参数，对话也只走了一个来回。下一讲《给模型写工具》讲自己动手做工具时，做几个、参数叫什么、返回多少、报错写什么。再下一讲《Agent Loop》把一个来回变成一个循环：模型写便条 → 看结果 → 再写 → 再看，直到它认为问题解决。循环一跑起来，就要回答什么时候停、上下文涨满了怎么办，那些是再后面几讲的内容。

## 延伸阅读

- Timo Schick 等，*Toolformer: Language Models Can Teach Themselves to Use Tools*（2023）。用损失筛选工具调用的原始论文。
- Shunyu Yao 等，*ReAct: Synergizing Reasoning and Acting in Language Models*（2022）。只靠少样本提示让模型用工具。
- Zuxin Liu 等，*APIGen: Automated Pipeline for Generating Verifiable and Diverse Function-Calling Datasets*（2024）。
- Kimi Team，*Kimi K2: Open Agentic Intelligence*（2025）。工具调用数据的合成流程。
- Anthropic，[Tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)（`tool_use` / `tool_result` / `is_error` / `strict` 的字段定义与 token 开销）。
- OpenAI，[Function calling](https://developers.openai.com/api/docs/guides/function-calling)（`tool_calls`、`strict`、Responses 与 Chat Completions 两种形态）。
- Qwen 文档，[Function Calling](https://qwen.readthedocs.io/en/latest/framework/function_call.html)（Hermes 式模板）。
