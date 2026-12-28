---
title: "Agent 框架全景：LangChain、LangGraph、Agent SDK 替你做了什么"
description: "用「北京和上海现在哪个更热？」走到底：把手写的 Agent 一块一块搬进框架，看每一行跑到哪去了；再把循环画成图，看断点续跑和等人批准是怎么来的；然后比较同一个工具、同一个异常，各家框架让模型读到的有什么不同。最后是十个问题的对照表、怎么选、代价在哪，以及整个 Agent 篇的回顾。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Agent", "框架", "LangChain", "LangGraph", "Agent SDK", "复盘"]
series: ai-mastery
order: 140
---

<!-- 本文由 labs-src/agent-frameworks/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

Agent 框架没有新原理。它把前面几讲一个个拆开讲过的部件（工具清单、循环、消息数组、压缩、检索、MCP、流式、trace、重试、断点续跑）**事先写好、起好名字、接好线**，你剩下要写的，是工具函数和几行配置。

所以学框架不用从头学。带着前面几讲的问题去找就行：它的循环在哪？什么时候停？消息数组存在哪？工具报错了，模型读到什么？

这一讲还是用 **「北京和上海现在哪个更热？」**。先把手写的代码一块一块搬进框架，再把循环画成图，然后看框架实际让模型读到了什么，最后讲怎么选、代价在哪。

框架改得很快。文中的类名、默认值和版本，都在 2026-12-28 对照官方文档和官方仓库的源码核对过。手写部分的代码和所有 token 数是脚本真跑出来的；框架部分的代码照官方文档写成，只检查了语法，没有安装运行。

## 手写的那一份

先把 Agent Loop 那一讲的代码拿回来，①–⑥ 的序号也照旧。这次换个看法，把它分成五块。

**第一块，工具函数**，真正去查天气的代码：

```python
{{n:code_tool}}
```

**第二块，工具清单**，写给模型看的说明。它随每次请求发出去，模型靠它知道有什么工具、参数怎么填：

```python
{{n:code_schema}}
```

剩下的代码是一整段：`run_tool` 按名字找到函数并执行，`while` 反复调模型。

```python
{{n:code_run}}

{{n:code_loop}}
```

这一段再分成三块，按等会儿搬走的先后排：

- **⑤⑥ 执行，追加结果**：办模型写的便条（用到 `run_tool`），把结果放回数组。
- **②③④ 调模型，判断停**：发出整个数组，记下回复，没有便条就退出。
- **① 消息数组**：从头到尾一直变长的那个列表。

把这五块画在左边，右边留给框架：

{{fig1}}

绿色是和工具有关的，蓝色是和模型有关的，灰色是程序的其他部分。颜色在整讲里不变：一块代码搬到右边，还是原来的颜色。

## 一次搬走一块

用 LangChain 来搬。它不绑定哪一家模型，而且搬走之后每一块都有自己的名字，看得清楚。

### 第一次：工具清单

第二块代码里写的东西，其实在函数里都有：函数名就是工具名，参数名和类型就是 `properties`，说明可以写成函数开头的注释（docstring，就是 `def` 下面那段三引号文字）。所以框架让你只写函数，清单由它读函数生成：

```python
{{n:code_deco}}
```

`@tool` 是一个装饰器：写在函数上面，表示「把这个函数交给 `tool` 加工一遍」。加工的结果是函数加上自动生成的清单。

{{fig2}}

<details class="pause"><summary>停一下：如果 docstring 只写「查天气」三个字，程序会报错吗？会坏在哪里？</summary>

不会报错。清单照样生成，只是 `description` 变成了「查天气」。

坏在模型那一头。原来的说明告诉它三件事：返回什么、`city` 用中文、例子是「北京」。现在这些都没了，它可能写 `Beijing`，而我们的字典里只有「北京」，查不到。

所以用了框架以后，docstring 就不再是写给同事看的注释了，它会原样发给模型。

</details>

### 第二次：执行，追加结果

有了清单，框架就知道 `get_weather` 这个名字对应哪个函数。`run_tool` 里那个 `if` 不用写了，⑤⑥ 两步也可以交出去：找到便条，按名字执行，把结果包成消息放回数组。在 LangChain 和 LangGraph 里，做这件事的类叫 `ToolNode`。

{{fig3}}

### 第三次：调模型，判断停

接着是 `while` 本身。`create_agent` 收下模型的名字和工具，交回一个做好的循环：

```python
agent = create_agent("anthropic:claude-sonnet-5-6", tools=[get_weather])
```

「没有便条就停」这个判断也在里面。它的官方说明是这样写的：反复调用模型和工具，直到回复里不再有工具调用。

{{fig4}}

### 第四次：消息数组

最后是 `messages`。它现在放在框架的 `state`（状态）里，由框架负责往后追加。你只在开头给它第一条，结束时把整个数组拿回来：

```python
result = agent.invoke({"messages": [{"role": "user", "content": "北京和上海现在哪个更热？"}]})
```

{{fig5}}

左边只剩工具函数。它搬不走，因为框架不可能知道你的天气数据从哪来。

搬完以后，`result["messages"]` 里有几条？只要模型还是一次写一张便条，就和手写版一样是 6 条，只是每条有了类名：

| 第几条 | 手写版里是 | LangChain 里的类 |
| --- | --- | --- |
| 1 | 用户的问题 | `HumanMessage` |
| 2 | 便条：查北京 | `AIMessage` |
| 3 | 结果：19 ℃ | `ToolMessage` |
| 4 | 便条：查上海 | `AIMessage` |
| 5 | 结果：24 ℃ | `ToolMessage` |
| 6 | 回答 | `AIMessage` |

你的代码里没有了 `while` 和 `append`，但循环照样要转 3 圈，数组照样从 1 条长到 6 条。它们换了个地方，没有消失。

### 剩下的部件

前面几讲还讲过压缩、检索、流式这些部件。它们也各有对应的名字，用的时候加一行配置：

{{fig6}}

右边那一栏，就是你引入框架时买到的东西，也是以后出了问题要一层层翻进去看的东西。

## 三种写法，逐行对应

现在把 LangChain 的完整代码写出来，再看另外两家怎么写同一件事。`WEATHER` 和前面一样，`import json`、`import asyncio` 这种 Python 自带的也省略不写。

### LangChain

```python
{{n:code_lc}}
```

模型名写成「厂商:型号」，换一家只改这个字符串，再装上那一家对应的小包（Claude 的是 `langchain-anthropic`）。下表里的「节点」和「条件边」，下一节画图时会讲，现在先当名字看：

| 手写版的 | 到哪去了 |
| --- | --- |
| 工具清单 | `@tool` 从函数生成 |
| ① 消息数组 | `invoke` 的参数，之后在 `state` 里 |
| ②③ 调模型，记下回复 | 名叫 `model` 的节点 |
| ④ 判断停 | `model` 后面的条件边 |
| ⑤⑥ 执行，追加结果 | 名叫 `tools` 的节点，就是 `ToolNode` |

### OpenAI Agents SDK

OpenAI 自己出的框架。`Agent` 只是一份配置，`Runner` 才是循环：

```python
{{n:code_oa}}
```

| 手写版的 | 到哪去了 |
| --- | --- |
| 工具清单 | `@tool` 从函数生成（它是 `@function_tool` 的别名，旧代码里多写后者） |
| ① 消息数组 | `run_sync` 的第二个参数，跑完用 `result.to_input_list()` 拿回 |
| ②–⑥ | 都在 `Runner` 里 |

### Claude Agent SDK

Anthropic 出的框架，里面跑的就是 Claude Code 的那个循环，安装包自带 Claude Code 的程序。它的工具写法不一样：

```python
{{n:code_ca}}
```

| 手写版的 | 到哪去了 |
| --- | --- |
| 工具清单 | `@tool` 的三个参数：名字、说明、参数类型 |
| ① 消息数组 | `prompt`，之后在 Claude Code 里，并在本机磁盘上存一份记录 |
| ②–⑥ | 都在 Claude Code 里，它是另一个进程 |

`create_sdk_mcp_server` 这个名字应该眼熟。这个 SDK 没有另造一套工具协议，直接用了 MCP：你的函数被包成一个 MCP server，只是不用另起进程，就跑在你的程序里。所以模型看到的工具名带着前缀 `mcp__weather__get_weather`，这正是 MCP 那一讲说的「把 server 的代号拼在前面」。`allowed_tools` 是权限：列在里面的工具，执行前不用再问人。

### 省下了多少行

不算天气数据、`import` 和空行，手写版 {{n:l_hand}} 行，LangChain 和 OpenAI 的写法都是 {{n:l_lc}} 行，Claude 的写法 {{n:l_ca}} 行。

省了十几到二十来行。可这些你已经会写了，只为省它们，不值得引入一个框架。框架真正值钱的地方，要把循环画成图才看得见。

## 把循环画成图

LangGraph 和 LangChain 是同一家的。`create_agent` 在内部做的事，就是替你画好一张 LangGraph 的图。现在自己画一遍。要用到四个词，一个一个来。

- **state（状态）**：大家共用的一个盒子。我们的盒子里只放一样东西，`messages`。
- **node（节点）**：干活的一步。它读 `state`，干完活，交回要往 `state` 里加什么。
- **edge（边）**：这个节点干完了，下一个轮到谁。
- **conditional edge（条件边）**：下一个轮到谁不固定，要看一眼 `state` 才知道。

手写循环里，②③ 是调模型，记作节点 `model`；⑤⑥ 是执行工具，记作节点 `tools`。④ 那个 `if` 决定去哪，它就是条件边：

{{fig7}}

`START` 和 `END` 不干活，只表示从哪里进、到哪里停。

这种东西有个通用的名字，叫**状态机**：任何时刻都停在某一个节点上，下一步去哪，只由当前的状态决定。

### 先自己写一个

先不用 LangGraph，自己写，看清楚里面没有魔法。把手写循环的六步拆进三个函数：

```python
{{n:code_nodes}}
```

再写一个小引擎，照着边一站一站地走（最后那个 `save` 留到后面讲，现在当它什么都不做）：

```python
{{n:code_mini}}
```

`while` 又出现了。画成图没有去掉循环，只是把「干什么」和「接下来去哪」分开写：干什么在 `nodes` 里，去哪在 `edges` 里。

跑一遍，从 `model` 开始，一共走 5 步：

{{fig8}}

从左往右看。第 1 步 `model` 写了便条，条件边说去 `tools`。第 2 步 `tools` 查到 19 ℃，固定的边说回 `model`。第 3、4 步又来一遍，查到上海。第 5 步 `model` 写的是回答，里面没有便条，条件边说去 `END`，结束。最后一列的 6 条，和手写版的数组一字不差。

<details class="pause"><summary>停一下：如果把 <code>tools</code> 后面的那条边写错了，没有回 <code>model</code>，而是指到了 <code>END</code>，会发生什么？</summary>

`tools` 干完活，边说去 `END`，图就到此结束。只走了 2 步，`state` 里有 3 条：问题、查北京的便条、19 ℃。没有报错，但也没有回答。

「回 `model`」的那条边就是「再转一圈」。少了它，图里就没有圈，也就不是 Agent 了，只剩工具调用那一讲里的半个来回。

</details>

### LangGraph 的写法

有了这四个词，LangGraph 的代码就能直接读：

```python
{{n:code_lg}}
```

`call_model` 和 `next_step` 就是刚才那两个函数。`ToolNode` 是框架写好的 `call_tools`。`MessagesState` 是只放一个 `messages` 的盒子，新消息自动往后追加。

新面孔有三个。`bind_tools` 把工具清单附在模型上，之后每次 `invoke` 都会带着它发出去。`tool_calls` 是 LangChain 放便条的地方，没有便条就是空的。`add_conditional_edges` 的三个参数依次是：从哪个节点出来、用哪个函数判断、可能去哪几处。最后，`compile()` 把画好的图变成能运行的引擎，用法和 `create_agent` 交回来的那个一样：`agent.invoke(...)`。

比 `create_agent` 多写了十几行，换来的是图归你画：想在 `tools` 前面加一个「先检查」的节点，或者让两个节点同时跑，加节点、加边就行，不用改别的。（几个节点同时跑，是 LangGraph 比普通状态机多出来的本事。）

## 图的好处：每走一步都能存

小引擎里有一行还没说：`save(state, at)`。每走完一步，它存下两样东西：现在的 `state`，和下一站是谁。

有这两样就够接着跑了。因为下一步去哪、要用到什么，全写在里面，不需要知道前面是怎么走到这里的。这样的一份存档叫 **checkpoint（检查点）**。上一讲的日志是一件事记一行，重启以后一行行照抄，把数组重新攒出来；检查点存的是已经攒好的整个 `state`，读最后一份就行。

假设第 4 步正在查上海，机器断电了：

{{fig9}}

手写版不记日志，数组只在内存里，断电就没了。重启以后只能从头来：再问一次模型，再查一次北京，再问一次模型。前两圈的请求白发了一遍，${{n:c1}} + {{n:c2}} = {{n:redo}}$ 个 token。

有存档的那边，最后一份存档是第 3 步之后存的：4 条消息，下一站 `tools`。把它读出来，从 `tools` 接着跑，两步就到终点。算上断电前的，模型一共调了 {{n:ck_calls}} 次；手写版调了 {{n:hand_calls}} 次。

在我们的例子里，多花几百个 token 不算什么。换成上一讲那种中间已经付过钱的任务，从头再来就不行了。

LangGraph 里打开存档只要一个参数：

```python
{{n:code_ckpt}}
```

`SqliteSaver` 把存档写进本机的一个数据库文件，要另装一个小包 `langgraph-checkpoint-sqlite`；正式的服务一般用 `PostgresSaver`。`thread_id` 是存档的编号，读档时靠它找到是哪一次对话。

有两点要留意：

- **做到一半的那一步会重做。** 存档只在两步之间存。第 4 步查到一半断的电，重启后第 4 步从头执行，上海会再查一次。查天气重复一次没关系，付款就不行。这就是上一讲里日志救不了的那个断点，框架也不会替你堵：付款要带一个固定的编号，让对方认出是同一笔；对方不认编号，就先查再做。
- **默认是边跑边存。** 下一步开始时，上一步的存档可能还没写完，这时断电会多丢一步。要求「存好了才往下走」，在 `invoke` 里加 `durability="sync"`，代价是慢一点。

### 停下来等人

能存档，就能停下来等人，等多久都行，道理和上一讲等人批准一样。假设天气接口按次收费，查之前要有人点头（示意）。图还是上面那张，照样带着 `checkpointer` 编译，只在工具里加一句 `interrupt`：

```python
{{n:code_ask}}
```

跑到 `interrupt`，图就停住，把 `state` 存好，把那句问话交给你的程序。你的程序可以关掉，第二天等人答复了再启动：

```python
{{n:code_resume}}
```

人的答复放在 `Command(resume=…)` 里，它会成为 `interrupt(...)` 的返回值，于是 `answer` 等于「同意」，北京查到了，图接着往下走。

到了第 4 步，要查上海，又会碰到 `interrupt`，再停一次。所以这个问题要批准两回，最后那一行也要再执行一遍。

这里有一个容易踩的坑。恢复的时候，**这个节点从头重新执行**，不是从 `interrupt` 那一行接着走。官方文档专门写了这一条：`interrupt` 前面的代码会再跑一遍。

<details class="pause"><summary>停一下：如果在 <code>interrupt</code> 的上一行写了「扣 1 毛钱」，人批准一次，会扣几次？</summary>

两次。第一次跑到这里，先扣钱，再碰到 `interrupt` 停下。第二天恢复，`tools` 节点从头执行，又扣一次，然后 `interrupt` 直接返回「同意」，接着往下走。

把扣钱那行移到 `interrupt` 后面，就只会在批准以后扣一次。

</details>

另外两家也能停下来等人，只是做法不同。OpenAI Agents SDK 给工具加上 `needs_approval=True`，运行就会暂停，把暂停时的状态变成一段 JSON 存起来，人答复之后读回来继续。Claude Agent SDK 会调用你写的回调函数 `can_use_tool`，停在那里等它返回；要等很久、进程不能一直开着的，改用 `PreToolUse` hook 返回 `defer`，程序先退出，等有了答复再用 `resume` 接着跑。它们解决的是同一个问题：**把循环的状态放到循环外面**。

## 模型实际读到了什么

框架替你写的代码，会替你做一些决定。模型看不见你的 Python，它只看得见发过去的文字。下面用同一个工具，看这些文字被改成了什么样。

### 同一个函数，两份清单

前面那个带 docstring 的 `get_weather`，交给 LangChain，发出去的清单是这样（按它的源码推出来的，下同）：

```json
{{n:js_lc}}
```

交给 OpenAI Agents SDK，是这样：

```json
{{n:js_oa}}
```

找「城市名，例如 北京」这句话。手写版里，它在 `city` 参数的 `description` 里。LangChain 默认不拆 docstring，把整段当成工具的说明，所以它跑到了上面，`city` 自己没有说明。OpenAI 会拆，所以它在参数里，还多了 `"strict": true`，要求模型写的参数必须严格符合格式。

前面 Claude Agent SDK 的写法里，参数只写了 `{"city": str}`，这句话根本没有发出去。想要它，得写成 `{"city": Annotated[str, "城市名，例如 北京"]}`。

这几份清单，模型多半都看得懂。要紧的是：**你以为写给模型的话，不一定在你以为的位置，甚至不一定在。** 工具写好以后，把清单打印出来看一眼。

### 同一个异常，三种下场

Agent Loop 那一讲有一条坏轨迹：查上海的时候，接口 10 s 没有响应。在 Python 里，这通常表现为函数抛出一个异常。手写版不接住它，程序就崩了；接住了，就可以把错误写成一条结果交给模型。

框架替你选了哪一种？（图里最后一行的 LlamaIndex 是另一个常用的框架，专长是检索，后面的对照表里还会见到。）

{{fig10}}

- **LangChain 和 LangGraph**：默认不接。异常一路往外抛，整次运行停下，和手写版没接住时一样。要让模型知道，得加 `ToolErrorMiddleware`。
- **OpenAI Agents SDK**：接住了，但交给模型的是一句固定的话，意思是「运行这个工具时出错了」。为什么错、能不能重试，都没说。这是有意的：源码的注释写着，不把异常暴露给模型。异常里有时会带着内部地址、密钥这类东西。
- **Claude Agent SDK、LlamaIndex**：接住了，把异常的原文交给模型。

Harness 那一讲说过，对 harness 来说，报错是下一步的输入。同一个工具、同一次超时，模型拿到的「下一步的输入」完全不同，而你的代码里看不出任何区别。

有一个办法可以不受默认值影响：在工具函数里自己接住异常，返回一段写好的文字。这样换哪个框架，模型读到的都一样。

### 加一行配置，每圈多发 {{n:e}} 个

LangChain 有一个现成的部件叫 `TodoListMiddleware`，让模型在复杂任务里先列一张待办清单。用起来只有一行：

```python
agent = create_agent("anthropic:claude-sonnet-5-6", tools=[get_weather],
                     middleware=[TodoListMiddleware()])
```

`middleware`（中间件）是插在循环里的一段代码，每次调模型之前、之后，它都可以改动要发的内容。这一个改的是：在系统提示里加一段英文，{{n:ts}} 个 token；再多给一个工具 `write_todos`，光说明文字就有 {{n:tt}} 个 token。合起来（没算 `write_todos` 的参数格式，所以实际还要再多一点）：

$$
{{n:ts}} + {{n:tt}} = {{n:e}}
$$

系统提示和工具清单每次请求都要带上，所以每一圈都至少多这么多（数法和 Agent Loop 那一讲相同，换一家模型数字会变）：

{{fig11}}

第 1 圈原来是 {{n:c1}} 个，现在是 ${{n:c1}} + {{n:e}} = {{n:w1}}$ 个，{{n:w1x}} 倍。三圈合起来，原来是 {{n:s3}} 个，多了 $3 \times {{n:e}} = {{n:e3}}$ 个，变成 {{n:ws3}} 个。

这段英文自己就写着：不到 3 步的简单任务，最好别用这个工具。我们的问题查两次就完，模型多半不会去用它，可这 {{n:e}} 个 token 每圈照发。

部件本身没有错，任务复杂时它值这个价。这个例子要说的是：**代码里的一行，和请求里的一行，不是一回事。**

<details class="pause"><summary>停一下：换成转 20 圈的任务，这一行总共多发多少？它会像 Agent Loop 那一讲的数组一样，按圈数的平方增长吗？</summary>

多发 $20 \times {{n:e}} = {{n:e20}}$ 个。

不会按平方增长。数组按平方增长，是因为它每圈都变长，后面的圈要重发前面所有圈攒下的内容。这两段英文不会变长，每圈都是 {{n:e}} 个，所以是圈数乘以一个固定的数，成正比。用那一讲的公式说，它只让 $c_0$ 变大了。

开了 prompt cache，第 2 圈起这部分按很低的读取价收费。但它还是占着上下文窗口。

</details>

### Claude Agent SDK 默认带着什么

我们那段 Claude Agent SDK 的代码只给了一个工具。但按官方文档，默认设置下，模型读到的还有：

- 一段精简的系统提示。
- 内置工具的清单：`Bash`、`Read`、`Edit` 这些核心工具，每次请求都带着。
- 你启动程序的那个目录里的 `CLAUDE.md`，和用户目录里的那份。

另外，自定义工具默认是**按需加载**的，Harness 那一讲讲过这个办法：模型先看到工具的名字，要用时再搜一次，把完整说明取回来。工具多的时候很省；只有一个工具时，反而多一个来回。官方文档也说，不到 10 个工具时，一开始就全给通常更快。

这些加起来是多少 token，官方没有给出固定的数字，这里就不写了。想让它尽量接近手写版，在 `options` 里加上这几个参数：

```python
tools=[],                               # 不带内置工具
setting_sources=[],                     # 不读 CLAUDE.md 和本机设置
env={"ENABLE_TOOL_SEARCH": "false"},    # 工具说明一开始就全给
max_turns=10,                           # 默认没有上限
```

### 自己看一眼

不用记住每家的默认值，会看就行：

- **Claude Agent SDK**：`ClaudeSDKClient` 的 `get_context_usage()` 按类别列出窗口里各占多少 token。
- **OpenAI Agents SDK**：调用 `enable_verbose_stdout_logging()`，再把环境变量 `OPENAI_AGENTS_DONT_LOG_MODEL_DATA` 设成 `0`，发出去的内容就会打印出来。
- **LangChain、LangGraph**：接上它们自家的 trace 平台 LangSmith，每次模型调用的完整输入和输出都记在里面。
- **哪家都行的办法**：把请求地址（base URL）指到自己机器上的一个小服务，让它先打印请求，再转发给真的 API。

## 带着十个问题去查

现在把五个框架放在一起。前面用过四个：LangChain、LangGraph、OpenAI Agents SDK、Claude Agent SDK。再加上刚才图里出现过的 LlamaIndex。

下面每张表是一个问题，格子里是这个框架给出的类或参数。「—」表示它自己没有对应的东西，或者官方文档里没查到。这不代表做不到，自己写进工具里总是可以的。

### 工具怎么定义？（工具调用那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain | `@tool`，或者直接传普通函数 |
| LangGraph | 同上，再放进 `ToolNode` |
| LlamaIndex | 普通函数，或 `FunctionTool`、`QueryEngineTool` |
| OpenAI Agents SDK | `@tool`；另有在 OpenAI 服务器上运行的 `WebSearchTool`、`FileSearchTool`、`CodeInterpreterTool` |
| Claude Agent SDK | `@tool` + `create_sdk_mcp_server()`；自带 `Read`、`Edit`、`Bash`、`Grep`、`WebSearch` 等 |

### 循环在哪？默认最多转多少？（Agent Loop 那一讲）

| 框架 | 循环 | 默认上限 |
| --- | --- | --- |
| LangChain | `create_agent()` | 9,999 步 |
| LangGraph | 自己用 `StateGraph` 连 | 10,007 步 |
| LlamaIndex | `FunctionAgent` 等的 `run()` | 20 圈 |
| OpenAI Agents SDK | `Runner.run()` | 10 圈 |
| Claude Agent SDK | `query()` | 没有上限 |

前两行的单位是「步」，走一个节点算一步，所以我们的 3 圈是 5 步，9,999 步大约是 5,000 圈。这么大的数，等于没有兜底。Agent Loop 那一讲的步数上限要自己加：LangChain 用 `ModelCallLimitMiddleware`，LangGraph 传 `recursion_limit`，Claude Agent SDK 设 `max_turns`，它还可以用 `max_budget_usd` 按花费来停。

### 消息数组存在哪？（上下文窗口那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain、LangGraph | `state`；加了 checkpointer，就按 `thread_id` 存进数据库。跨对话的长期记忆放在 `store` |
| LlamaIndex | `Memory`；旧的 `ChatMemoryBuffer` 已弃用 |
| OpenAI Agents SDK | `SQLiteSession`、`RedisSession`、`SQLAlchemySession` 等 |
| Claude Agent SDK | 自动在本机磁盘存一份，用 `resume` 接着聊，用 `fork_session` 分出一支 |

### 太长了，谁来压？（上下文窗口那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain | `SummarizationMiddleware`（写摘要）、`ContextEditingMiddleware`（清工具结果），要自己加；前一个还要设 `trigger` |
| LangGraph | — |
| LlamaIndex | `Memory` 的 `token_limit`，超出的旧消息移走，配了长期记忆块就交给它 |
| OpenAI Agents SDK | `OpenAIResponsesCompactionSession`，要自己加 |
| Claude Agent SDK | 默认就开着，快满时自动写摘要 |

### 检索呢？（RAG 那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain | 向量库的 `as_retriever()`，切块用 `langchain-text-splitters` |
| LangGraph | — |
| LlamaIndex | 看家本领：`VectorStoreIndex`、retriever、query engine，一整套 |
| OpenAI Agents SDK | `FileSearchTool`，资料放在 OpenAI 的平台上 |
| Claude Agent SDK | —（用 `Grep`、`Glob` 现找） |

最后一格不是缺了什么。编程 Agent 为什么多半现找、不先建向量库，《几千个文件里，Agent 怎么找到该改的那一行》那一讲讲过。

### 怎么接 MCP server？（MCP 那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain | `langchain.mcp` 里的 `MCPAdapter`，还是 beta |
| LangGraph | — |
| LlamaIndex | 单独的包 `llama-index-tools-mcp`：`BasicMCPClient`、`McpToolSpec` |
| OpenAI Agents SDK | `MCPServerStdio`、`MCPServerStreamableHttp`；`HostedMCPTool` 由 OpenAI 的服务器去连 |
| Claude Agent SDK | `mcp_servers` 参数，本机、远程、进程内都行 |

### 怎么一段段收？（流式输出那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain、LangGraph | `agent.stream(stream_mode=…)`：`"updates"` 每步给一次，`"messages"` 逐 token |
| LlamaIndex | `handler.stream_events()` |
| OpenAI Agents SDK | `Runner.run_streamed()`，再读 `stream_events()` |
| Claude Agent SDK | `query()` 本来就逐条给；加 `include_partial_messages=True` 才逐 token |

### 过程记在哪？（Trace 与 Eval 那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain、LangGraph | LangSmith，设环境变量 `LANGSMITH_TRACING=true` 才开 |
| LlamaIndex | `instrumentation` 模块，接别家的平台 |
| OpenAI Agents SDK | **默认开着，并且上传到 OpenAI 的平台** |
| Claude Agent SDK | OpenTelemetry，用环境变量打开；`ResultMessage` 里有花费、用量和圈数 |

OpenAI 这一格要多看一眼。不写一行代码就有 trace，很方便；但上传的内容默认包含模型和工具的输入输出，也就是你用户的原话。不想传，调用 `set_tracing_disabled(True)`，或者设环境变量 `OPENAI_AGENTS_DISABLE_TRACING=1`。

### 动手之前怎么拦？（Harness 那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain | `HumanInTheLoopMiddleware`，或自己写 `wrap_tool_call` |
| LangGraph | `interrupt()` + `Command(resume=…)` |
| LlamaIndex | `InputRequiredEvent`、`HumanResponseEvent` 两个事件 |
| OpenAI Agents SDK | 工具的 `needs_approval`，以及检查输入输出的 guardrails |
| Claude Agent SDK | `permission_mode`、`can_use_tool` 回调、`PreToolUse` hook |

### 换模型、多个 Agent 呢？（网关与编排那一讲）

| 框架 | 用什么 |
| --- | --- |
| LangChain | 改 `"anthropic:…"` 这个字符串就换一家；`ModelFallbackMiddleware`；子 Agent 当工具用 |
| LangGraph | 图里套图；`Send` 让几个节点同时跑 |
| LlamaIndex | `AgentWorkflow`，几个 Agent 之间互相交接 |
| OpenAI Agents SDK | handoff（整个对话交给另一个 Agent）、`Agent.as_tool()`；接别家模型一般要装扩展 |
| Claude Agent SDK | 只跑 Claude；`fallback_model`；子 Agent 用 `agents` 参数定义 |

LangGraph 那几个「—」不是缺陷。它只管节点怎么连、状态怎么存、在哪停，检索、MCP 这些部件交给 LangChain 或你自己。

### 语言和版本

| 框架 | Python | TypeScript |
| --- | --- | --- |
| LangChain | 1.7.1 | 1.6.14 |
| LangGraph | 1.3.6 | 1.8.2 |
| LlamaIndex | 0.14.26 | 已停止维护 |
| OpenAI Agents SDK | 0.30.0 | 0.25.0 |
| Claude Agent SDK | 0.2.205 | 0.3.358 |

版本号来自 PyPI 和 npm，2026-12-28 查。同一个框架两种语言的版本号对不上，功能也不一定同时有，要分别看文档。

## 怎么选

{{fig13}}

图里的五个问题，背后是三件事。

**第一，状态要不要活得比进程久。** 问一句、转几圈、答一句，手写循环加上三道兜底就够了，用框架只是省那二十来行。要是中途得停下来等人、隔天再接着跑，或者机器挂了不能从头来，就要存档。存档自己也能写，但要写对很费功夫：什么时候存、恢复时哪些步骤会重做、重做了会不会重复付款。这是框架最值钱的地方，LangGraph 把它做得很细：每一步都存，还能退回到以前的任意一步重跑。

**第二，绑不绑定一家模型。** 这是最难反悔的一条。Claude Agent SDK 只跑 Claude。OpenAI Agents SDK 能经扩展接别家，但 `FileSearchTool`、`HostedMCPTool` 这些工具要靠 OpenAI 的服务器，换了模型就没有了。LangChain、LangGraph、LlamaIndex 不绑定。

**第三，你的活主要是什么。** 读写文件、跑命令，Claude Agent SDK 把工具和权限都备好了，几乎不用自己写工具。查大量文档是 LlamaIndex 的老本行，切块、索引、检索都有现成的。

还有两个问题也常被问到，但它们一般不改变选择：

- **做原型还是上线？** 原型选示例最接近你任务的那个，选错了代价小。上线要看另一些东西：出了事查不查得清，升级时会不会坏，trace 能不能接进公司现有的系统。
- **团队用什么语言？** 除了 LlamaIndex 只剩 Python，其余四个都有 Python 和 TypeScript 两种。

<details class="pause"><summary>停一下：每天早上查 5 个固定城市的天气，写成一封邮件发出去。该选哪个框架？</summary>

哪个都不用，连 Agent 都不用。

查哪几个城市、按什么顺序做，写程序的时候就全知道了。Agent Loop 那一讲把这种叫 workflow：一个普通的 `for` 循环查 5 次，把结果交给模型写成邮件，一共只调 1 次模型。没有「转几圈由模型决定」这件事，也就没有框架要替你管的循环。

</details>

## 用框架的代价

Anthropic 在 2024 年 12 月的《Building effective agents》里专门有一节讲框架，意思是：框架让人很快上手，但多出来的抽象层会挡住真正的 prompt 和回复，出了问题更难查，也容易让人在简单办法就够的时候把系统搭复杂。它的建议是先直接用模型的 API；真要用框架，得弄懂底下的代码。（这篇文章开头现在加了一句说明：其中讲到的工具，两年里已经变了很多。）

落到具体的事上，代价有三样。

### 一、它替你做的决定，你未必知道

前面看过三个：清单里的说明挪了位置，异常变成一句固定的话，一行配置多发 {{n:e}} 个 token。再看一个更隐蔽的，压缩。

上下文窗口那一讲说过，写摘要会磨掉细节。磨掉哪些，要看写摘要的模型读到了什么。

LangChain 的 `SummarizationMiddleware` 有三个默认值。第一，加上它以后，默认**一次都不会压**：什么时候动手，要你用 `trigger` 设，比如输入满 100,000 个 token。第二，动手时，默认保留最近 {{n:keep}} 条消息，更早的交给模型写成摘要。第三个藏得最深：交给模型之前，先把要压缩的这一段截短，**只留最后约 {{n:trim}} 个 token**。

假设要压缩的历史有 10,000 个 token（示意），你在第一条消息里说过「只查国内城市」。写摘要的模型只读到最后 {{n:trim}} 个，前面 {{n:unread}} 个它根本没看见，那句话就这么没了。把 `trim_tokens_to_summarize` 设成 `None`，它才会读全部。

Claude Agent SDK 的文档也直接提醒：自动压缩以后，对话开头说过的具体要求可能保不住，长期有效的规则要写进 `CLAUDE.md`，因为它每次请求都会重新带上。

### 二、出了问题，要翻好几层

{{fig12}}

手写版出错，要看的就是你那三十行。LangChain 这边，API 退回一个 400 错误（请求的格式不对），问题可能出在任何一层：是你的参数写错了，还是某个中间件改坏了消息，还是 `langchain-anthropic` 翻译成 Anthropic 格式时漏了字段？Claude Agent SDK 层数少，但中间隔着一个进程，错误信息要从那边传过来。

### 三、升级会改变行为

最近一年多真实发生过的几件：

- **2025-09-28，Claude Code SDK 改名为 Claude Agent SDK**：从 0.1.0 起，默认不再带 Claude Code 的完整系统提示。改个 `import` 和类名就能跑，模型的表现却变了。
- **2025-10-17，LangChain 1.0**：原来 LangGraph 里的 `create_react_agent` 换成 `create_agent`，旧的 chains、retrievers 搬进单独的包 `langchain-classic`，`import` 都要改。
- **2025-12，LlamaIndex 的 TypeScript 版**：发了最后一个版本，仓库现在标着停止维护。
- **2026-10-02，OpenAI Agents SDK 0.23**：工具抛异常时，模型原来读到的是「出错了，请重试」加上异常原文；这一版起，原文没有了。11 月 18 日的 0.25 又去掉了「请重试」，就成了前面图里那一句。

最后一条最值得记。你的代码一个字没动，也不会报错，升级之后 Agent 遇到超时却可能不再重试了。它在 GitHub 的版本说明里，只是「Bug Fixes」下面的一行；官方文档那份「破坏性变更」清单里没有。

两家模型公司的 SDK 都还是 0.x 版。OpenAI 在文档里写明，中间那一位数字变大就可能有不兼容的改动；从 2026 年初到现在，它从 0.6 走到了 0.30。

框架底下的协议也在变。MCP 已经弃用了早期的 HTTP+SSE 传输，各家框架里对应的类（比如 OpenAI 的 `MCPServerSse`）早晚要跟着换。

应对的办法很朴素：把版本号写死，升级前把版本说明逐行读一遍，升级后把 Trace 与 Eval 那一讲的回归题重跑一遍。

## 建议：从最少的抽象开始

1. **先用手写版跑通。** 一个循环、一份工具清单、一个数组、一个步数上限。这一步是为了让你知道每次发出去的是什么、收回来的是什么。
2. **缺哪块补哪块。** 窗口快满了，加压缩；看不清过程，加 trace。每加一块，你都知道它改了什么。
3. **出现这三种需要时，再上框架**：状态要存下来、断了能接着跑；要停下来等人，可能等很久；流程有分支、并行，画出来是一张图而不是一条线。
4. **上了框架，也只用需要的那一层。** 只要存档，就只用 LangGraph 的图和 checkpointer，模型调用、检索照旧用自己的。

判断的标准始终是同一个：**你能不能说清楚，框架在这一步往模型的上下文里放了什么。** 说得清，放心用。说不清，先把请求打印出来。

## 回顾整个 Agent 篇

模型篇讲模型里面，Agent 篇讲的是**模型外面的那个程序**。把主要的几讲放回一张图里：

{{fig14}}

每一讲都在回答一个问题，多半是前面留下来的：

- **Prompt 工程**：模型只会接着往下写，怎么把要求说清楚，让它写出你要的？
- **大模型怎么调用工具**：它只会写字，怎么动手？让它按约定写一张便条，程序照着办。
- **给模型写工具**：便条会写了，可还是选错工具、填错参数，怎么办？改工具的名字、参数、返回和报错，让它读得懂、抄得对。
- **Agent Loop**：一张便条不够怎么办？外面套一个 `while`，由模型决定转几圈。
- **Harness 是什么**：循环外面还需要什么？执行、报错回填、权限、记忆，合起来就是模型外面的这层程序。
- **上下文窗口**：数组越来越长，装不下怎么办？截断、写摘要、清工具结果，要紧的写到外面去。
- **Embedding 与 RAG**：资料多到根本放不进窗口怎么办？留在外面，按问题取回最相关的几段。
- **Agent 的长期记忆**：会话一结束就全忘了怎么办？挑值得记的写到外面，有变化就改，下次再挑出来放回窗口。
- **几千个文件里，Agent 怎么找到该改的那一行**：要找的是代码，怎么办？以搜原字为主，符号表、代码地图和向量补它的短处。
- **AI 联网搜索与深度研究**：资料得上网现找，说法还打架，怎么办？分清来源，知道什么时候停，每句话连上出处。
- **用大白话查数据库**：答案要把很多行数据加起来才算得出，怎么办？模型写查询，数据库来算，再查一查算的是不是你问的那个数。
- **MCP**：每个应用都给每个工具写一遍对接，太重复怎么办？定一个统一的插口。
- **让模型写代码来调工具**：一件事要来回调几十次工具怎么办？写一段程序一次做完，中间结果不进上下文。
- **Skill 是什么**：同一套做法每次都要重讲一遍怎么办？写成文件夹，用到时才展开。
- **AI 怎么浏览网页、操作电脑**：没有接口的东西怎么用？给它眼睛和手，再管住手。
- **沙箱**：让它自己跑命令，怎么保证碰不到不该碰的文件？在内核门口贴一张表，表上不许的不办。
- **流式输出**：要等好几秒，用户对着空白怎么办？写出一点就送一点。
- **工具要跑二十分钟，谁来等**：要等的不是几秒，是几十分钟，怎么办？先拿一个任务编号，等和问都交给程序。
- **实时语音对话**：开口说话，没有「发送」键怎么办？自己判断你说完没有，你一插话就停。
- **Trace 与 Eval**：跑完了，怎么知道对不对、慢在哪？每一步记下来，再出题打分。
- **多模型网关与多 Agent 编排**：一个模型、一个 Agent 不够用怎么办？在中间转发，或者拆开分工。
- **一个窗口做不完的活**：活太长，换了窗口就什么都不记得，怎么办？清单、进度和每项一次提交，都写在文件里交给下一个窗口。
- **Agent 跑到一半断电了**：程序断在半路怎么办？照着日志接着跑，付款带上固定的编号。

这一讲是最后一个问题：这些都要自己写吗？大部分不用，框架写好了。但你已经知道每一块里面是什么，换哪个框架，都只是去找它把这一块放在了哪里。

## 练习

**1.** Agent Loop 那一讲有三道兜底：步数上限、预算、重复检测。在 OpenAI Agents SDK 和 Claude Agent SDK 里，它们分别是什么？查不到的，怎么自己补？

<details>
<summary>参考答案</summary>

**步数上限**：两家都是 `max_turns`。OpenAI 默认 10，超了抛出 `MaxTurnsExceeded`；Claude 默认不限，要自己设。

**预算**：Claude 有 `max_budget_usd`，每次回复到了以后才比较，所以可能超出一次请求的钱。OpenAI 的文档里没有查到直接对应的参数，可以自己累加每次回复里的用量，超了就停。

**重复检测**：两家都没有查到现成的。可以在执行工具之前插一段检查：OpenAI 用工具级的 guardrail，Claude 用 `PreToolUse` hook，记下最近几次的工具名和参数，连续三次一样就拒绝，并把原因写给模型。

</details>

**2.** 一个用 Claude Agent SDK 写的代码助手，用户在第一条消息里说「不要修改 `migrations/` 目录」。跑到第 40 圈，它改了那个目录下的文件。最可能的原因是什么？至少给出两种修法。

<details>
<summary>参考答案</summary>

最可能是窗口快满时发生了自动压缩，第一条消息被换成摘要，这条规则在摘要里丢了。可以核对：压缩发生时，消息流里会有一条 `compact_boundary`。

修法：

- 把规则写进 `CLAUDE.md`。它每次请求都会重新带上，不受压缩影响。
- 不靠模型记住，用权限拦。写一个 `PreToolUse` hook，检查 `Edit`、`Write` 的路径，碰到 `migrations/` 就拒绝；或者直接在权限规则里禁止写这个目录。
- 在 `CLAUDE.md` 里写明，压缩时必须保留哪些要求。

第二种最可靠，因为它不依赖模型有没有看见。但也别忘了 `Bash` 同样能改文件，要一起管。

</details>

**3.** 你要做一个报销审核 Agent：它查发票、算金额，超过 5,000 元的单子必须停下来等主管批准，主管可能第二天才处理。服务每天夜里会重启一次。用手写版、LangGraph、OpenAI Agents SDK 分别怎么实现「停下来、隔天接着跑」？

<details>
<summary>参考答案</summary>

三种做法的共同点，是把循环的状态存到进程外面。

**手写**：碰到需要批准的便条，把整个消息数组和这张还没办的便条写进数据库，标上「待审批」，结束这次运行。批准以后，从数据库读回数组，执行那张便条，把结果追加进去，再进入循环。

**LangGraph**：用 `PostgresSaver` 存档，在提交报销的工具里、真正提交之前调用 `interrupt()`。第二天用同一个 `thread_id` 调 `invoke(Command(resume=批准结果), config)`。恢复时那个节点从头执行，所以 `interrupt()` 前面不要放提交、付款这类动作。

**OpenAI Agents SDK**：给提交报销的工具设 `needs_approval`。运行暂停后，用 `result.to_state()` 拿到状态，`to_json()` 存进数据库。第二天读回来，`approve()` 或 `reject()`，再交给 `Runner.run` 继续。

</details>

**4.** 公司规定只能调用自己机房部署的开源模型（提供 OpenAI 兼容接口），并且所有 trace 不能离开内网。五个框架里哪些可以直接排除？剩下的要注意什么？

<details>
<summary>参考答案</summary>

Claude Agent SDK 直接排除，它是给 Claude 模型用的。

OpenAI Agents SDK 可以接兼容接口，但有两件事要处理。`WebSearchTool`、`FileSearchTool`、`HostedMCPTool` 都靠 OpenAI 的服务器，用不了。trace 默认上传到 OpenAI，要先关掉，或者用 `set_trace_processors()` 换成写到内网的。

LangChain、LangGraph、LlamaIndex 不绑定模型，更合适。前两个的 trace 去 LangSmith，要设环境变量才会开，确认部署环境里没有设 `LANGSMITH_TRACING`。LlamaIndex 用 `instrumentation` 接内网自己的系统。

</details>

**5.** 你把 LangChain 从 1.3 升到 1.7 之后，同一套 30 道题的总分没变，但用户反馈「有些问题它以前会查知识库，现在不查了」。按 Trace 与 Eval 那一讲的方法，怎么定位？

<details>
<summary>参考答案</summary>

总分没变不代表没有退化：退化几道、修好几道，在总分里会抵消。先逐题比，找出「旧版过、新版挂」的题，看是不是集中在要查知识库的题上。

再拿其中一道，对比新旧两版的 trace，看模型那一圈读到的东西一不一样：工具清单里检索工具还在不在、说明的文字有没有变、系统提示有没有多出别的内容。然后看模型有没有写出调用检索工具的便条。

找到差异以后，要么退回旧版本，要么把那部分配置写死，不用默认值。最后把这几道题补进回归题里。

</details>

## 和上一讲的关系

上一讲讲了断电以后怎么接着跑：记日志，再重放，付款带编号。那是最后一个部件。这一讲没有新部件，只是回头看前面这些部件在框架里叫什么；上一讲的日志，在 LangGraph 里对应的就是检查点。

后面没有下一讲了。最好的练习，是把 Agent Loop 那一讲的循环抄下来跑通，再照这一讲的顺序，一块一块换成你选中的框架，每换一块，就把发出去的请求打印出来比一比。

## 延伸阅读

- Erik S.、Barry Zhang，[Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)，Anthropic（2024-12-19）。「When and how to use frameworks」一节。
- LangChain：[Agents](https://docs.langchain.com/oss/python/langchain/agents)、[现成的中间件](https://docs.langchain.com/oss/python/langchain/middleware/built-in)、[v1 发布说明](https://docs.langchain.com/oss/python/releases/langchain-v1)。
- LangGraph：[Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)、[Checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers)、[Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)。
- OpenAI Agents SDK：[文档首页](https://openai.github.io/openai-agents-python/)、[Running agents](https://openai.github.io/openai-agents-python/running_agents/)、[Tracing](https://openai.github.io/openai-agents-python/tracing/)、[版本规则与破坏性变更](https://openai.github.io/openai-agents-python/release/)、[GitHub 上的版本说明](https://github.com/openai/openai-agents-python/releases)。
- Claude Agent SDK：[Overview](https://code.claude.com/docs/en/agent-sdk/overview)、[How the agent loop works](https://code.claude.com/docs/en/agent-sdk/agent-loop)、[Custom tools](https://code.claude.com/docs/en/agent-sdk/custom-tools)。
- LlamaIndex：[Agents](https://developers.llamaindex.ai/python/framework/module_guides/deploying/agents/)、[Memory](https://developers.llamaindex.ai/python/framework/module_guides/deploying/agents/memory/)、[Human in the loop](https://developers.llamaindex.ai/python/framework/understanding/agent/human_in_the_loop/)。
