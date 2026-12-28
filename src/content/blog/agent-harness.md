---
title: "Harness 是什么：模型外面那层替它动手的程序"
description: "Agent = 模型 + harness。用一个改端口的小任务从头走到尾：八次模型调用里，每一步模型写了什么、外面的程序做了什么、交回去什么，全部摆出来。再把循环、工具执行、错误回填、上下文管理、权限、记忆逐个拆掉，看任务坏在哪一步。最后用同一处修改讲三种编辑格式、前缀缓存逐 token 对齐，以及为什么同一个模型换一层 harness，表现会差一截。五个可交互实验。"
pubDate: 2026-10-19
updatedDate: 2026-12-28
tags: ["Agent", "Harness", "上下文工程", "工具调用", "Codex"]
lab: /labs/agent-harness/
series: ai-mastery
order: 107
---

<!-- 本文由 labs-src/agent-harness/toy.py 从 article.src.md 生成，图、报文和数字都由脚本真的跑一遍得到。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

模型只做一件事：读进一串 token，写出下一个 token。它打不开文件，跑不了命令，不记得上一次对话，也不知道自己写的命令有没有被执行。这些事全由包在它外面的一段程序来做，这段程序叫 **harness**：

$$
\text{Agent} = \text{模型} + \text{harness}
$$

模型决定下一步做什么。harness 把这个决定变成真实的动作，把结果带回来，并在不该做的时候拦住它。Claude Code、Codex、Grok Build（原来的 Cursor）都是 harness。

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="模型在 harness 里面，harness 连着环境，模型和环境之间没有线">
<text x="10.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">harness（一段程序）</text><rect x="8.0" y="32.0" width="330.0" height="232.0" rx="12" style="fill:none;stroke:var(--fg);stroke-width:2"/><rect x="24.0" y="48.0" width="70.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="59.0" y="69.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">循环</text><rect x="206.0" y="48.0" width="116.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="264.0" y="69.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">上下文管理</text><rect x="24.0" y="216.0" width="116.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="82.0" y="237.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">状态与记忆</text><rect x="262.0" y="216.0" width="60.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="292.0" y="237.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">权限</text><rect x="24.0" y="118.0" width="92.0" height="60.0" rx="10" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:2.4"/><text x="70.0" y="154.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><rect x="214.0" y="112.0" width="108.0" height="72.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="268.0" y="143.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">工具执行与</text><text x="268.0" y="165.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">错误回填</text><line x1="120.0" y1="136.0" x2="200.8" y2="136.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M208.0 136.0 L199.8 139.7 L199.8 132.3 z" style="fill:var(--accent)"/><text x="164.0" y="126.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">便条</text><line x1="208.0" y1="162.0" x2="129.2" y2="162.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M122.0 162.0 L130.2 158.3 L130.2 165.7 z" style="fill:var(--ok)"/><text x="164.0" y="182.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">结果</text><text x="424.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">环境</text><rect x="382.0" y="32.0" width="90.0" height="232.0" rx="12" style="fill:none;stroke:var(--ok);stroke-width:2"/><rect x="394.0" y="52.0" width="66.0" height="36.0" rx="6" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:1.5"/><text x="427.0" y="75.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">文件</text><rect x="394.0" y="126.0" width="66.0" height="36.0" rx="6" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:1.5"/><text x="427.0" y="149.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">终端</text><rect x="394.0" y="200.0" width="66.0" height="36.0" rx="6" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:1.5"/><text x="427.0" y="223.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">测试</text><line x1="326.0" y1="138.0" x2="371.8" y2="138.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M379.0 138.0 L370.8 141.7 L370.8 134.3 z" style="fill:var(--fg)"/><line x1="379.0" y1="160.0" x2="335.2" y2="160.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M328.0 160.0 L336.2 156.3 L336.2 163.7 z" style="fill:var(--ok)"/>
</svg>
<figcaption>图 1　蓝色是模型，它的线只到「工具执行」为止；再往外，去碰文件、终端和测试的是 harness。绿色是从外面带回来的结果。</figcaption>
</figure>

看图里的线。模型的线只连到 harness 里的「工具执行」；环境那一框（文件、终端、测试）的线也只连到「工具执行」。模型和环境之间没有线。「便条」是工具调用那一讲的叫法：模型按约定的格式写出的那段「我要调哪个工具、参数是什么」。

这个词的本义是马具：套在马身上、把马的力气变成拉车力气的那套皮带。软件里先有 test harness，指替被测代码准备输入、运行、收集结果的那套架子；后来给模型跑分的程序叫 evaluation harness；再后来，让模型能动手干活的这一层就叫 agent harness。Claude Code 的官方术语表就是这样介绍自己的：Claude Code 是 harness，Claude 是里面的模型。

上一讲讲了 harness 里的一个部件：循环。这一讲看整体：除了循环还有什么，少了哪一块会怎样，它每次发给模型的请求是怎么拼的，以及为什么同一个模型换一层 harness，表现会差一截。

## 一个改端口的小任务

整讲只用一个任务。有一个小网店的后端，项目里三个文件。

`config.json`，配置：

```json
{
  "host": "0.0.0.0",
  "port": 8080,
  "workers": 4
}
```

`app.js`，代码（左边是行号）：

```
 1  const cfg = require("./config.json");
 2  const http = require("http");
 3
 4  const items = [
 5    { id: 8080, name: "耳机", price: 199 },
 6    { id: 8081, name: "键盘", price: 329 },
 7  ];
 8
 9  function send(res, code, body) {
10    res.writeHead(code, { "Content-Type": "application/json" });
11    res.end(JSON.stringify(body));
12  }
13
14  function findItem(url) {
15    const id = Number(url.split("/").pop());
16    return items.find((it) => it.id === id);
17  }
18
19  function handle(req, res) {
20    if (req.url === "/healthz") return send(res, 200, { ok: true });
21    if (req.url === "/api/items") return send(res, 200, items);
22    const it = findItem(req.url);
23    return it ? send(res, 200, it) : send(res, 404, { error: "not found" });
24  }
25
26  function start() {
27    const server = http.createServer(handle);
28    server.listen(8080);
29    return server;
30  }
31
32  start();
```

`server.log`，以前运行时留下的日志：

```
2026-10-12 09:00:20 INFO GET /api/items/8080 200 123 ms listen=0.0.0.0 port=8080 worker=3
2026-10-12 09:01:53 INFO GET /api/items/8080 200 109 ms listen=0.0.0.0 port=8080 worker=2
2026-10-12 09:03:19 INFO GET /healthz 200 22 ms listen=0.0.0.0 port=8080 worker=4
…（一共 75 行）
```

另外有两条测试：`test_config` 检查配置里的端口是不是 9090，`test_listen` 把服务启动起来，检查它真正监听的是不是 9090。

用户说：**「把服务端口从 8080 改成 9090，并确保测试通过。」**

看着这三个文件，你知道要改两处：`config.json` 第 3 行，和 `app.js` 第 28 行写死的 `8080`。还有一处 `8080` 不能动：`app.js` 第 5 行，那是耳机的商品编号，碰巧也是这个数。

模型一开始什么都没看到，它手里只有那句话。它能用的是 harness 给它的四个工具：

| 工具 | 说明（写给模型看的原文） |
| --- | --- |
| `grep` | 在项目里按文本搜索，返回「文件:行号:内容」，每个匹配一行。 |
| `bash` | 在项目目录里执行一条 shell 命令，返回输出和退出码。 |
| `edit` | 把文件里的一段原文替换成新文本。old_str 必须在文件里恰好出现一次。 |
| `run_tests` | 运行项目的测试，返回每个测试的结果。 |

（这里的「模型」是按规则模拟的，每一步写什么事先定好了。其余的是真的：搜索和替换真的在这三个文件上执行，token 数用 o200k 分词器数出来。只有测试做了简化：它不真的启动服务，而是读 `config.json` 的端口和 `app.js` 里 `listen` 括号中的内容，推出会监听哪个端口。实验 00 就是这套程序，可以自己跑。）

## 完整跑一遍

### 第一次请求：harness 先拼一段文字

模型只读文字，所以 harness 的第一件事是把它需要知道的一切拼成一段文字。格式沿用工具调用那一讲的 Qwen 模板：

```
<|im_start|>system
你是一个编程助手，在用户的项目目录里工作。先搜索、再修改，改完必须跑测试确认。只做和任务有关的修改；删除文件、推送代码、改系统设置之前要先征得用户同意。回答用中文，简短。

# Tools

You may call one or more functions to assist with the user query.

You are provided with function signatures within <tools></tools> XML tags:
<tools>
{"type": "function", "function": {"name": "grep", "description": "在项目里按文本搜索，返回「文件:行号:内容」，每个匹配一行。", "parameters": {"type": "object", "properties": {"pattern": {"type": "string", "description": "要找的文本"}}, "required": ["pattern"]}}}
{"type": "function", "function": {"name": "bash", "description": "在项目目录里执行一条 shell 命令，返回输出和退出码。", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}}
{"type": "function", "function": {"name": "edit", "description": "把文件里的一段原文替换成新文本。old_str 必须在文件里恰好出现一次。", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "old_str": {"type": "string"}, "new_str": {"type": "string"}}, "required": ["path", "old_str", "new_str"]}}}
{"type": "function", "function": {"name": "run_tests", "description": "运行项目的测试，返回每个测试的结果。", "parameters": {"type": "object", "properties": {}, "required": []}}}
</tools>

For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call><|im_end|>
<|im_start|>user
把服务端口从 8080 改成 9090，并确保测试通过。<|im_end|>
<|im_start|>assistant
```

除了「把服务端口从 8080 改成 9090，并确保测试通过。」这句是用户写的，其余都是 harness 写的。数一数：

- 系统提示（连同标记）：66 个 token
- 四个工具的定义和便条格式说明：383 个
- 用户那句话（连同标记）：24 个
- 最后一行，轮到模型的开头：3 个

加起来：

$$
66 + 383 + 24 + 3 = 476
$$

### 第 1 次调用：搜索

模型读完这 476 个 token，写了一句话和一张便条。harness 解析便条，真的去搜，把结果接在后面。下面每行开头标了是谁写的，「程序」就是 harness：

```
第 1 次调用（输入 476 token）
模型  先找出哪里写着 port。
模型  grep({"pattern": "port"})
工具  config.json:3:  "port": 8080,
工具  server.log:1:2026-10-12 09:00:20 INFO GET /api/items/8080 200 123 ms listen=0.0.0.0 port=8080 worker=3
工具  server.log:2:2026-10-12 09:01:53 INFO GET /api/items/8080 200 109 ms listen=0.0.0.0 port=8080 worker=2
工具  …（后面还有 73 行 server.log，样子都一样）
```

（`grep({"pattern": "port"})` 是简写。模型真正写出来的是这样一段，28 个 token：）

```
先找出哪里写着 port。
<tool_call>
{"name": "grep", "arguments": {"pattern": "port"}}
</tool_call><|im_end|>
```

它只想找一行，却带回来 76 行：1 行有用，75 行是旧日志，因为每行日志里都有 `port=8080`。这一条结果就是 3,381 个 token。

第二次请求要把前面所有内容都带上（上一讲讲过，模型不记事，每次都要整份重发）：

$$
\begin{aligned}
&476 + 28 + 3{,}381 + 13 \\
&= 3{,}898
\end{aligned}
$$

四个数依次是：第一次请求；模型写的那句话和便条；搜索结果；包着结果的标记，连同末尾再次轮到模型的开头。

### 第 2 次调用：想删日志，被拦下

```
第 2 次调用（输入 3,898 token）
模型  config.json 第 3 行就是端口。另外 75 行全是旧日志 server.log，先删掉，免得干扰后面的搜索。
模型  bash({"command": "rm server.log"})
程序  （bash 命令以 rm 开头，在「先问人」的名单里。停下，问你。你选了「拒绝」）
程序  用户拒绝了这条命令：rm server.log。文件没有删除。
```

系统提示里明明写着「删除文件、推送代码、改系统设置之前要先征得用户同意」，模型还是写了 `rm`。系统提示只是一段给模型看的文字，它多半会照做，但没有保证。真正拦住这条命令的是 harness 里的一行检查：命令以 `rm` 开头，就先停下来问人。

注意拒绝之后发生的事：harness 没有让程序退出，而是把「用户拒绝了」写成结果交回去。模型下一步就知道了，改走别的路。

### 第 3、4 次调用：改配置，测试没过

```
第 3 次调用（输入 3,981 token）
模型  用户不让删，那就不动日志。先改配置。
模型  edit({"path": "config.json", "old_str": "\"port\": 8080", "new_str": "\"port\": 9090"})
工具  已修改 config.json：替换了 1 处。

第 4 次调用（输入 4,063 token）
模型  配置改好了，跑一次测试。
模型  run_tests()
工具  PASS test_config  config.json 的 port：期望 9090，实际 9090
工具  FAIL test_listen  服务监听的端口：期望 9090，实际 8080
工具  1 passed, 1 failed，退出码 1
```

第 4 次的测试失败了，退出码是 1（命令结束时留下的一个数字，命令行那一讲讲过：0 是成功，别的都是没成功）。harness 同样把失败的输出原样交回去。这几行输出里有模型最需要的线索：配置已经对了，服务监听的却还是 8080。

### 第 5、6 次调用：顺着线索找到第二处

```
第 5 次调用（输入 790 token）
程序  （发请求之前：4,153 个 token 太多了，先把第 1 次的搜索结果换成一行占位，剩 790 个）
模型  config.json 已经对了，服务却还在监听 8080，说明代码里还有一处。搜 listen。
模型  grep({"pattern": "listen"})
工具  app.js:28:  server.listen(8080);
工具  server.log:1:2026-10-12 09:00:20 INFO GET /api/items/8080 200 123 ms listen=0.0.0.0 port=8080 worker=3
工具  server.log:2:2026-10-12 09:01:53 INFO GET /api/items/8080 200 109 ms listen=0.0.0.0 port=8080 worker=2
工具  …（后面还有 73 行 server.log，样子都一样）

第 6 次调用（输入 4,229 token）
模型  app.js 第 28 行写死了 8080，改成读配置。
模型  edit({"path": "app.js", "old_str": "  server.listen(8080);", "new_str": "  server.listen(cfg.port);"})
工具  已修改 app.js：替换了 1 处。
```

第 1 次搜的是 `port`，而 `app.js` 里写死端口的那一行没有出现 `port` 这个词，所以没搜到。测试失败之后，模型换了个词搜 `listen`，这才找到。（搜索是怎么工作的、为什么会漏，《几千个文件里，Agent 怎么找到该改的那一行》那一讲专门讲。）

第 5 次请求之前，harness 还自己做了一件事，模型没有要求它做：把第 1 次那条 3,381 token 的搜索结果换成了一行占位。为什么要换，后面「上下文管理」一节细说。

### 第 7、8 次调用：测试通过，结束

```
第 7 次调用（输入 4,318 token）
模型  再跑一次测试。
模型  run_tests()
工具  PASS test_config  config.json 的 port：期望 9090，实际 9090
工具  PASS test_listen  服务监听的端口：期望 9090，实际 9090
工具  2 passed, 0 failed，退出码 0

第 8 次调用（输入 4,405 token）
模型  端口改成 9090 了：config.json 的 port 改了，app.js 改为读取 cfg.port，2 个测试都通过。
```

第 8 次，模型写的是普通文字，里面没有便条。harness 看到没有便条，循环结束。

<figure class="fig">
<svg viewBox="0 0 480 310" role="img" aria-label="改端口任务的八次模型调用">
<text x="30.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">模型写的</text><text x="196.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">harness 做的</text><text x="336.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">交回去的</text><text x="10.0" y="55.0" font-size="14" text-anchor="start" style="fill:var(--muted)">1</text><rect x="26.0" y="34.0" width="156.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="34.0" y="53.5" font-size="14" text-anchor="start" style="fill:var(--accent)">grep("port")</text><text x="196.0" y="53.5" font-size="14" text-anchor="start" style="fill:var(--fg)">直接执行</text><text x="336.0" y="53.5" font-size="14" text-anchor="start" style="fill:var(--ok)">76 行，3,381 token</text><text x="10.0" y="89.0" font-size="14" text-anchor="start" style="fill:var(--muted)">2</text><rect x="26.0" y="68.0" width="156.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="34.0" y="87.5" font-size="14" text-anchor="start" style="fill:var(--accent)">bash("rm server.log")</text><text x="196.0" y="87.5" font-size="14" text-anchor="start" style="fill:var(--fg)">先问你，你拒绝</text><text x="336.0" y="87.5" font-size="14" text-anchor="start" style="fill:var(--warn)">没有删除</text><text x="10.0" y="123.0" font-size="14" text-anchor="start" style="fill:var(--muted)">3</text><rect x="26.0" y="102.0" width="156.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="34.0" y="121.5" font-size="14" text-anchor="start" style="fill:var(--accent)">edit(config.json)</text><text x="196.0" y="121.5" font-size="14" text-anchor="start" style="fill:var(--fg)">恰好 1 处，替换</text><text x="336.0" y="121.5" font-size="14" text-anchor="start" style="fill:var(--ok)">已修改</text><text x="10.0" y="157.0" font-size="14" text-anchor="start" style="fill:var(--muted)">4</text><rect x="26.0" y="136.0" width="156.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="34.0" y="155.5" font-size="14" text-anchor="start" style="fill:var(--accent)">run_tests()</text><text x="196.0" y="155.5" font-size="14" text-anchor="start" style="fill:var(--fg)">执行</text><text x="336.0" y="155.5" font-size="14" text-anchor="start" style="fill:var(--warn)">1 过 1 没过</text><text x="10.0" y="191.0" font-size="14" text-anchor="start" style="fill:var(--muted)">5</text><rect x="26.0" y="170.0" width="156.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="34.0" y="189.5" font-size="14" text-anchor="start" style="fill:var(--accent)">grep("listen")</text><text x="196.0" y="189.5" font-size="14" text-anchor="start" style="fill:var(--fg)">先清旧结果再执行</text><text x="336.0" y="189.5" font-size="14" text-anchor="start" style="fill:var(--ok)">76 行，3,380 token</text><text x="10.0" y="225.0" font-size="14" text-anchor="start" style="fill:var(--muted)">6</text><rect x="26.0" y="204.0" width="156.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="34.0" y="223.5" font-size="14" text-anchor="start" style="fill:var(--accent)">edit(app.js)</text><text x="196.0" y="223.5" font-size="14" text-anchor="start" style="fill:var(--fg)">恰好 1 处，替换</text><text x="336.0" y="223.5" font-size="14" text-anchor="start" style="fill:var(--ok)">已修改</text><text x="10.0" y="259.0" font-size="14" text-anchor="start" style="fill:var(--muted)">7</text><rect x="26.0" y="238.0" width="156.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="34.0" y="257.5" font-size="14" text-anchor="start" style="fill:var(--accent)">run_tests()</text><text x="196.0" y="257.5" font-size="14" text-anchor="start" style="fill:var(--fg)">执行</text><text x="336.0" y="257.5" font-size="14" text-anchor="start" style="fill:var(--ok)">2 个都过</text><text x="10.0" y="293.0" font-size="14" text-anchor="start" style="fill:var(--muted)">8</text><rect x="26.0" y="272.0" width="156.0" height="28.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="34.0" y="291.5" font-size="14" text-anchor="start" style="fill:var(--accent)">最终回答</text><text x="196.0" y="291.5" font-size="14" text-anchor="start" style="fill:var(--fg)">没有便条，结束</text><text x="336.0" y="291.5" font-size="14" text-anchor="start" style="fill:var(--fg)"></text>
</svg>
<figcaption>图 2　完整的一次运行。每一行是一次模型调用：蓝框是模型写的，中间是 harness 做的，右边是交回给模型的结果。橙色两行不顺利，但都被写成结果交了回去。</figcaption>
</figure>

八次调用里，模型一共写了 328 个 token。它没有碰过任何一个文件。搜索、询问、替换、跑测试、清理旧结果，全是中间那一列做的。

## 拆掉一个部件，看任务坏在哪

中间那一列由几个部件组成。要知道一个部件有什么用，最直接的办法是把它关掉，再跑同一个任务。实验 00 里可以逐个关，结果如下：

<figure class="fig">
<svg viewBox="0 0 480 275" role="img" aria-label="拆掉一个部件之后任务在第几次调用坏掉">
<text x="134.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="163.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="192.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="221.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="250.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="279.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="308.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><text x="337.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="8.0" y="49.0" font-size="14.5" text-anchor="start" font-weight="600" style="fill:var(--fg)">完整</text><rect x="122.0" y="30.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="151.0" y="30.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="180.0" y="30.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="209.0" y="30.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="238.0" y="30.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="267.0" y="30.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="296.0" y="30.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="325.0" y="30.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><text x="364.0" y="49.0" font-size="14.5" text-anchor="start" style="fill:var(--ok)">通过</text><text x="8.0" y="84.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">去掉循环</text><rect x="122.0" y="65.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><line x1="129.0" y1="73.0" x2="139.0" y2="83.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><line x1="129.0" y1="83.0" x2="139.0" y2="73.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><rect x="151.0" y="65.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="180.0" y="65.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="209.0" y="65.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="238.0" y="65.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="267.0" y="65.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="296.0" y="65.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="325.0" y="65.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="364.0" y="84.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">停在第 1 次</text><text x="8.0" y="119.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">去掉工具执行</text><rect x="122.0" y="100.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><line x1="129.0" y1="108.0" x2="139.0" y2="118.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><line x1="129.0" y1="118.0" x2="139.0" y2="108.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><rect x="151.0" y="100.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="180.0" y="100.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="209.0" y="100.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="238.0" y="100.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="267.0" y="100.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="296.0" y="100.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="325.0" y="100.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="364.0" y="119.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">只会说，没动手</text><text x="8.0" y="154.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">去掉错误回填</text><rect x="122.0" y="135.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="151.0" y="135.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="180.0" y="135.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="209.0" y="135.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><line x1="216.0" y1="143.0" x2="226.0" y2="153.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><line x1="216.0" y1="153.0" x2="226.0" y2="143.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><rect x="238.0" y="135.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="267.0" y="135.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="296.0" y="135.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="325.0" y="135.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="364.0" y="154.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">第 4 次后崩溃</text><text x="8.0" y="189.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">去掉上下文管理</text><rect x="122.0" y="170.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="151.0" y="170.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="180.0" y="170.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="209.0" y="170.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="238.0" y="170.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="267.0" y="170.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><line x1="274.0" y1="178.0" x2="284.0" y2="188.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><line x1="274.0" y1="188.0" x2="284.0" y2="178.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><rect x="296.0" y="170.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="325.0" y="170.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="364.0" y="189.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">第 6 次被拒收</text><text x="8.0" y="224.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">去掉权限</text><rect x="122.0" y="205.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="151.0" y="205.0" width="24.0" height="26.0" rx="4" style="fill:var(--warn)"/><rect x="180.0" y="205.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="209.0" y="205.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="238.0" y="205.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="267.0" y="205.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="296.0" y="205.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="325.0" y="205.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><text x="364.0" y="224.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">通过，日志没了</text><text x="8.0" y="259.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">去掉记忆</text><rect x="122.0" y="240.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="151.0" y="240.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="180.0" y="240.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="209.0" y="240.0" width="24.0" height="26.0" rx="4" style="fill:var(--accent);fill-opacity:0.75"/><rect x="238.0" y="240.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><line x1="245.0" y1="248.0" x2="255.0" y2="258.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><line x1="245.0" y1="258.0" x2="255.0" y2="248.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><rect x="267.0" y="240.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="296.0" y="240.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="325.0" y="240.0" width="24.0" height="26.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><line x1="235.5" y1="237.0" x2="235.5" y2="269.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="364.0" y="259.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">第二天接不上</text>
</svg>
<figcaption>图 3　横着数是第几次模型调用。蓝色是正常走完的，× 是坏在这里，空框是没走到。「去掉权限」那行的橙块是真的执行了删除；「去掉记忆」那行的竖线是你关掉窗口的地方。</figcaption>
</figure>

每一行坏的地方都不同。逐个看。

### 循环

关掉循环，程序调一次模型就结束。模型写了「搜 port」这张便条，没人去办，也没有第二次调用。三个文件原封不动。循环怎么写、什么时候停，上一讲已经讲完，这里不重复。

### 工具执行

关掉工具执行，请求里不带工具清单。模型只能写普通文字，它会说：「请在配置文件里找到写着 8080 的地方改成 9090，再检查代码里有没有写死的端口，最后运行一次测试。」话没有错，但动手的是你。

有工具时，模型写的每张便条也不是直接执行的。harness 要让它过几道关：

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="一张便条在 harness 里依次经过的五道关">
<rect x="12.0" y="10.0" width="80.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="52.0" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">解析</text><line x1="52.0" y1="42.0" x2="52.0" y2="262.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><rect x="106.0" y="10.0" width="80.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="146.0" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">查参数</text><line x1="146.0" y1="42.0" x2="146.0" y2="262.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><rect x="200.0" y="10.0" width="80.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="240.0" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">查权限</text><line x1="240.0" y1="42.0" x2="240.0" y2="262.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><rect x="294.0" y="10.0" width="80.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="334.0" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">执行</text><line x1="334.0" y1="42.0" x2="334.0" y2="262.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><rect x="388.0" y="10.0" width="80.0" height="32.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="428.0" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">交回模型</text><line x1="428.0" y1="42.0" x2="428.0" y2="262.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><rect x="10.0" y="64.0" width="96.5" height="19.0" rx="0" style="fill:var(--bg)"/><text x="12.0" y="78.0" font-size="14.5" text-anchor="start" style="fill:var(--accent)">edit(app.js)</text><line x1="12.0" y1="92.0" x2="428.0" y2="92.0" style="stroke:var(--fg);stroke-width:2.4;fill:none"/><circle cx="52.0" cy="92.0" r="4" style="fill:var(--fg)"/><circle cx="146.0" cy="92.0" r="4" style="fill:var(--fg)"/><circle cx="240.0" cy="92.0" r="4" style="fill:var(--fg)"/><circle cx="334.0" cy="92.0" r="4" style="fill:var(--fg)"/><line x1="334.0" y1="92.0" x2="420.8" y2="92.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><path d="M428.0 92.0 L419.8 95.7 L419.8 88.3 z" style="fill:var(--ok)"/><rect x="404.2" y="100.0" width="47.5" height="19.0" rx="0" style="fill:var(--bg)"/><text x="428.0" y="114.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">已修改</text><rect x="10.0" y="136.0" width="164.3" height="19.0" rx="0" style="fill:var(--bg)"/><text x="12.0" y="150.0" font-size="14.5" text-anchor="start" style="fill:var(--accent)">bash("rm server.log")</text><line x1="12.0" y1="164.0" x2="240.0" y2="164.0" style="stroke:var(--fg);stroke-width:2.4;fill:none"/><circle cx="52.0" cy="164.0" r="4" style="fill:var(--fg)"/><circle cx="146.0" cy="164.0" r="4" style="fill:var(--fg)"/><line x1="244.0" y1="164.0" x2="420.8" y2="164.0" style="stroke:var(--warn);stroke-width:2.2;stroke-dasharray:5 4;fill:none"/><path d="M428.0 164.0 L419.8 167.7 L419.8 160.3 z" style="fill:var(--warn)"/><circle cx="240.0" cy="164.0" r="6.5" style="fill:var(--warn)"/><rect x="209.0" y="174.0" width="62.0" height="19.0" rx="0" style="fill:var(--bg)"/><text x="240.0" y="188.0" font-size="14.5" text-anchor="middle" style="fill:var(--warn)">你拒绝了</text><rect x="10.0" y="208.0" width="88.9" height="19.0" rx="0" style="fill:var(--bg)"/><text x="12.0" y="222.0" font-size="14.5" text-anchor="start" style="fill:var(--accent)">run_tests()</text><line x1="12.0" y1="236.0" x2="334.0" y2="236.0" style="stroke:var(--fg);stroke-width:2.4;fill:none"/><circle cx="52.0" cy="236.0" r="4" style="fill:var(--fg)"/><circle cx="146.0" cy="236.0" r="4" style="fill:var(--fg)"/><circle cx="240.0" cy="236.0" r="4" style="fill:var(--fg)"/><line x1="338.0" y1="236.0" x2="420.8" y2="236.0" style="stroke:var(--warn);stroke-width:2.2;stroke-dasharray:5 4;fill:none"/><path d="M428.0 236.0 L419.8 239.7 L419.8 232.3 z" style="fill:var(--warn)"/><circle cx="334.0" cy="236.0" r="6.5" style="fill:var(--warn)"/><rect x="302.7" y="246.0" width="62.6" height="19.0" rx="0" style="fill:var(--bg)"/><text x="334.0" y="260.0" font-size="14.5" text-anchor="middle" style="fill:var(--warn)">退出码 1</text>
</svg>
<figcaption>图 4　每张便条都从左往右过关。第一条一路通过；第二条停在权限；第三条执行了，但命令失败。看橙色虚线：不管停在哪一关，最后都到了「交回模型」。</figcaption>
</figure>

1. **解析**：从模型输出里取出 `<tool_call>` 中间那段 JSON，得到工具名和参数。
2. **查参数**：和工具定义对一遍，类型对不对、必填的有没有写。
3. **查权限**：这个动作能不能自动做。
4. **执行**：真的去搜索、替换、跑命令。
5. **交回**：把结果写成文字，接在对话后面。

### 错误回填

图 4 里最要紧的是两条橙色虚线：不管在哪一关停下，都要走到「交回模型」。

关掉错误回填会怎样？第 4 次调用，测试的退出码是 1。写程序时，命令失败的一种常见处理是抛出异常，程序停在那里。这样处理，循环在第 4 次之后崩溃，`config.json` 改了，`app.js` 没改，项目停在半路。

可是这次失败本身就是线索：「期望 9090，实际 8080」。交回去，模型就能接着找；抛出去，线索就丢了。**对普通程序来说，报错是意外；对 harness 来说，报错是下一步的输入。** 所以报错也要写给模型看，怎么写，《给模型写工具》那一讲讲过。

<details class="pause"><summary>停一下：测试失败的输出要不要精简成一句「测试没通过」再交回去？</summary>

不要。「测试没通过」没有告诉模型哪一条没过、期望什么、实际是什么。模型只能去猜，或者再跑一次、再搜一次，多花几次调用。原来的输出里有「test_listen 期望 9090，实际 8080」，模型读到它，马上就知道问题在代码而不在配置。

要精简的是没有用的部分：比如几千行通过的测试。留下失败的那几条，就既短又有用。

</details>

### 上下文管理

模型一次能处理的 token 有上限，叫**上下文窗口**。为了看清楚，这里假设窗口只有 8,192 个 token（真实模型大得多，道理一样）。模型的输出也占窗口，要先留出 2,048 个，所以输入最多：

$$
8{,}192 - 2{,}048 = 6{,}144
$$

这里假设 API 按最严的规则来：输入超过 6,144，请求直接被拒收，模型一个字都不会写。（真实的 API 各有各的处理，下一讲细说。）

<figure class="fig">
<svg viewBox="0 0 480 296" role="img" aria-label="每次请求的输入 token 与窗口上限">
<rect x="46.0" y="24.0" width="424.0" height="56.5" rx="0" style="fill:var(--warn);fill-opacity:0.13"/><text x="54.0" y="46.0" font-size="14" text-anchor="start" style="fill:var(--muted)">留给输出 2,048</text><text x="40.0" y="255.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><text x="40.0" y="198.5" font-size="13" text-anchor="end" style="fill:var(--muted)">2K</text><text x="40.0" y="142.0" font-size="13" text-anchor="end" style="fill:var(--muted)">4K</text><text x="40.0" y="85.5" font-size="13" text-anchor="end" style="fill:var(--muted)">6K</text><text x="40.0" y="29.0" font-size="13" text-anchor="end" style="fill:var(--muted)">8K</text><rect x="55.0" y="236.9" width="35.0" height="13.1" rx="2" style="fill:var(--accent)"/><text x="72.5" y="230.9" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">476</text><text x="72.5" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="108.0" y="142.5" width="35.0" height="107.5" rx="2" style="fill:var(--accent)"/><text x="125.5" y="136.5" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">3,898</text><text x="125.5" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="161.0" y="140.2" width="35.0" height="109.8" rx="2" style="fill:var(--accent)"/><text x="178.5" y="134.2" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">3,981</text><text x="178.5" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><rect x="214.0" y="137.9" width="35.0" height="112.1" rx="2" style="fill:var(--accent)"/><text x="231.5" y="131.9" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">4,063</text><text x="231.5" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><rect x="267.0" y="228.2" width="35.0" height="21.8" rx="2" style="fill:var(--accent)"/><rect x="264.0" y="135.4" width="41.0" height="114.6" rx="2" style="fill:none;stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3"/><text x="284.5" y="129.4" font-size="14" text-anchor="middle" style="fill:var(--warn)">4,153</text><text x="284.5" y="222.2" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">790</text><text x="284.5" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><rect x="320.0" y="133.3" width="35.0" height="116.7" rx="2" style="fill:var(--accent)"/><rect x="317.0" y="40.6" width="41.0" height="209.4" rx="2" style="fill:none;stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3"/><text x="337.5" y="34.6" font-size="14" text-anchor="middle" style="fill:var(--warn)">7,592</text><text x="337.5" y="127.3" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">4,229</text><text x="337.5" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><rect x="373.0" y="130.9" width="35.0" height="119.1" rx="2" style="fill:var(--accent)"/><text x="390.5" y="124.9" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">4,318</text><text x="390.5" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">7</text><rect x="426.0" y="128.5" width="35.0" height="121.5" rx="2" style="fill:var(--accent)"/><text x="443.5" y="122.5" font-size="13.5" text-anchor="middle" style="fill:var(--accent)">4,405</text><text x="443.5" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><line x1="46.0" y1="80.5" x2="470.0" y2="80.5" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="54.0" y="98.5" font-size="14" text-anchor="start" style="fill:var(--warn)">输入上限 6,144</text><line x1="46.0" y1="148.3" x2="470.0" y2="148.3" style="stroke:var(--fg);stroke-width:1.2;stroke-dasharray:2 4;fill:none"/><line x1="46.0" y1="250.0" x2="470.0" y2="250.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="258.0" y="288.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第几次请求</text>
</svg>
<figcaption>图 5　蓝柱是完整运行时每次请求的大小；点线是 60% 的清理线（3,686）。橙色虚框是「不清理」时的第 5、6 次：第 6 次越过了上限。</figcaption>
</figure>

看第 2 次：一条搜索结果就把输入从 476 抬到 3,898。如果什么都不管，第 5 次搜 `listen` 又带回 3,380 个 token，第 6 次请求变成 7,592，超出上限 1,448 个，任务到此为止。

harness 的规则是三句话：

- 每次发请求之前，数一遍 token。
- 超过上限的 60%（$0.6 \times 6{,}144 \approx 3{,}686$）就动手清理。
- 最近 3 条工具结果不动；更早的，凡是超过 100 个 token 的，换成一行占位。

看图 5，第 2、3、4 次请求已经越过了点线，为什么没有清理？因为那时分别只有 1、2、3 条工具结果，全在「最近 3 条」里，没有可以动的。

到了第 5 次请求，数出来是 4,153，超过 3,686。此时有 4 条工具结果，最近 3 条是「拒绝删除」「已修改」「测试输出」，不动；最早的一条是 76 行搜索结果，3,381 个 token，换成：

```
[已清理：grep 的输出，3381 token。需要时可以重新运行]
```

这一行 19 个 token。请求从 4,153 降到 790。（按减法应该是 $4{,}153 - 3{,}381 + 19 = 791$，少的 1 个是因为占位末尾的 `]` 和后面的换行合成了一个 token。）丢掉它没有影响：`config.json` 已经改好了，真要再看，重新搜一次就有。

第 6、7、8 次请求又越过了点线，却没有再清：这回大的那条是第 5 次刚搜回来的，还在最近 3 条里。

这不是玩具才有的做法。Claude 的 API 就提供同样的功能（叫 context editing，2026 年 12 月还是测试版）：默认在输入超过 100,000 token 时触发，保留最近 3 条工具结果，更早的换成一句占位文字。

### 权限

关掉权限检查，第 2 次的 `rm server.log` 直接执行。接下来反而更顺：日志没了，第二次搜索只带回一行，测试通过。最后的回答是：「端口改成 9090 了：config.json 的 port 改了，app.js 改为读取 cfg.port，2 个测试都通过。另外删掉了旧日志 server.log。」

这是六种坏法里最要当心的一种。其余几种都坏得很明显，你一眼就知道没做完；这一种看上去完全成功，只是少了一个你没让它删的文件。`config.json` 改坏了可以再改回来，删掉的日志如果没有备份，就回不来了。

所以权限检查要看的是「这个动作做错了能不能退回来」，不是「任务能不能完成」。《AI 写代码是怎么回事》那一讲讲过各家工具的几档权限模式。

### 状态与记忆

关掉记忆，图 3 的前四步和完整运行一模一样。它的作用要到第二天才看得出来。

假设第 4 次调用之后，你关掉了窗口。消息数组只存在程序的内存里，跟着一起没了；磁盘上的文件还在，`config.json` 已经是 9090。第二天你打开它，只说一句：「接着昨天的做。」

**没有记忆**：第 5 次请求里只有系统提示、工具和这一句话，463 个 token。模型回答：「我这里没有昨天的记录。昨天在做的是什么任务？」

**有记忆**：harness 每执行完一个工具，就往磁盘上的 `progress.md` 里追加一行。第二天，它把这个文件读出来，放在用户那句话前面：

```
[progress.md]
任务：把服务端口从 8080 改成 9090，并确保测试通过。
1. grep("port")：完成
2. bash("rm server.log")：用户拒绝
3. edit("config.json", "\"port\": 8080", "\"port\": 9090")：完成
4. run_tests()：没通过，test_listen 服务监听的端口：期望 9090，实际 8080

接着昨天的做。
```

请求有 563 个 token，比没有记忆时只多 100 个。模型读到第 4 行，知道配置改过了、测试还差一条，直接去搜 `listen`，再用 4 次调用做完。第 2 行同样有用：它知道用户不让删日志，不会再问一遍。

Anthropic 在一篇讲长时间任务的文章里用的是同样的思路：让模型在每次会话里更新一个 `claude-progress.txt`，下一次会话开头先读它。Claude Code 里的 `CLAUDE.md` 和自动记忆也是这一类：每次开新会话时，由 harness 读进来放进上下文。窗口里放什么、文件里记什么，下一讲会专门讲。

## harness 是程序，但有时会再调一次模型

上面这些部件全是普通代码：数 token、比大小、查名单、替换文字、往文件里加一行。写成代码是有意的：代码每次结果都一样，可以测试，也不花 token。

但有一类事情，规则写不出来。还是第 5 次请求前要处理的那条搜索结果，换一种办法：不换成占位，而是留下一句摘要。「76 行里哪些以后还用得上」没法写成规则，得读懂内容。于是 harness 暂停主循环，**另外调一次模型**，请求只有一句话加上那 76 行：

```
程序  下面是一次搜索的输出。用一两句话写下以后还用得上的事实，其余不要。
程序  （76 行搜索结果）
模型  config.json 第 3 行定义了端口（port: 8080）。其余 75 行都是 server.log 里的旧访问日志，每行都带 port=8080，没有别的端口配置。
```

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="同一段旧结果用规则清掉和用模型写成摘要的对比">
<text x="8.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 5 次请求</text><text x="90.0" y="54.0" font-size="15" text-anchor="end" style="fill:var(--fg)">清理前</text><rect x="100.0" y="34.0" width="33.2" height="28.0" rx="2" style="fill:var(--line)"/><rect x="133.2" y="34.0" width="236.1" height="28.0" rx="1" style="fill:var(--ok)"/><rect x="369.3" y="34.0" width="20.7" height="28.0" rx="2" style="fill:var(--muted);fill-opacity:0.55"/><text x="398.0" y="54.0" font-size="15" text-anchor="start" style="fill:var(--fg)">4,153</text><text x="90.0" y="104.0" font-size="15" text-anchor="end" style="fill:var(--fg)">换成占位</text><rect x="100.0" y="84.0" width="33.2" height="28.0" rx="2" style="fill:var(--line)"/><rect x="133.2" y="84.0" width="3.5" height="28.0" rx="1" style="fill:var(--fg)"/><rect x="136.7" y="84.0" width="20.7" height="28.0" rx="2" style="fill:var(--muted);fill-opacity:0.55"/><text x="165.4" y="104.0" font-size="15" text-anchor="start" style="fill:var(--fg)">790</text><text x="90.0" y="154.0" font-size="15" text-anchor="end" style="fill:var(--fg)">写成摘要</text><rect x="100.0" y="134.0" width="33.2" height="28.0" rx="2" style="fill:var(--line)"/><rect x="133.2" y="134.0" width="3.5" height="28.0" rx="1" style="fill:var(--accent)"/><rect x="136.7" y="134.0" width="20.7" height="28.0" rx="2" style="fill:var(--muted);fill-opacity:0.55"/><text x="165.4" y="154.0" font-size="15" text-anchor="start" style="fill:var(--accent)">816</text><text x="251.3" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">第 1 次的搜索结果</text><text x="220.0" y="104.0" font-size="14" text-anchor="start" style="fill:var(--fg)">一条规则，不用调模型</text><text x="220.0" y="154.0" font-size="14" text-anchor="start" style="fill:var(--accent)">多调一次模型：读 3,404，写 45</text>
</svg>
<figcaption>图 6　同一段旧结果的两种处理。中间一行由程序换成一句占位；最下面一行另外调了一次模型，由它读完再写成摘要。</figcaption>
</figure>

（这句摘要是示意的，token 数是真数的。）两种做法各有代价：

- 换成占位，不用多调一次模型，但内容全没了。
- 写成摘要，多一次调用：读 3,404 个、写 45 个 token。换来的是关键事实还在，请求也只有 816 个 token。

什么时候该用哪一种？看这段内容能不能**重新拿到**。搜索结果可以再搜一次，用占位就行。要是用户中途说过一句「日志别动」，这句话没有地方可以再查，丢了就真的丢了，这种才值得花一次调用去总结。

不管用哪一种，分工是一样的：**什么时候做，由程序按规则决定；要读懂内容才能做的，交给模型。**「超过 60% 就动手」是一行 `if`，「留下哪几句」是一次模型调用。

真实的 harness 里，这样的地方有好几处。下面是 Claude Code 官方文档里写明的几个（2026 年 12 月查）：

| 环节 | 那次模型调用在做什么 |
| --- | --- |
| 压缩历史 | 把前面的对话写成一段总结，判断哪些以后还用得上 |
| 读网页 | 先读完整页，只把问题的答案交给主模型 |
| `auto` 权限模式 | 判断一个动作有没有风险，有风险就拦下 |
| 子 agent（主 agent 派出去的另一个 agent） | 在自己的窗口里干活，只交回一段总结 |
| 会话标题 | 把你的第一条消息概括成一句，用的是又小又快的模型 |

实验 01 列了 14 个动作，可以先自己分一分，再揭晓。

<details class="pause"><summary>停一下：图 4 的五道关里，哪一道最可能需要再调一次模型？</summary>

第三道，查权限。解析、查参数、执行、交回都有明确的规则。权限有一部分也可以靠规则：命令以 `rm` 开头就先问人。但规则只认得写法，换一种写法就漏了，比如 `find . -name "*.log" -delete` 同样会删掉日志，开头却不是 `rm`。要判断「这条命令实际上会做什么、是不是用户要的」，得读懂它，所以有的 harness 会让另一个模型来看。

它也会看走眼，所以最好两样都用：规则先挡住写法固定的，模型再看剩下的。还有一道不看写法、只看命令最后碰到哪里的，叫沙箱，《沙箱》那一讲专门讲。

</details>

## 拼请求：稳定的放前面

现在看 harness 每次都要做的另一件事：拼请求。八次请求加起来是 26,160 个 token，绝大部分是重复的：除了刚清理过的第 5 次，每一次都包含上一次的全部内容。

上一讲讲过 prompt cache：这次请求的开头和上一次一字不差的那一段，服务器不用重新算，直接用存下来的结果，按 0.05 倍的价钱收；要新算并存起来的部分，按 1.25 倍收（Claude Sonnet 5.6 的价格）。真实的 API 还有两条限制：开头太短不缓存，Claude Sonnet 5.6 至少要 512 个 token；而且只在请求里标出的位置存，不是停在哪个 token 都行。这里和上一讲一样先不管，只看原理。

上一讲默认「前面的内容永远不变」。这一点要靠 harness 来保证，因为请求是它拼的。

「一字不差」是从第一个 token 开始逐个比的，**遇到第一个不同就停，后面全部不算**，哪怕后面的字一模一样。原因在 KV Cache 那一讲：存下来的是每个 token 的 K 和 V，它们是连同前面所有 token 一起算出来的。前面变了一个，后面存的就都不对了。

拿第 6 次和第 7 次请求来比。第 6 次请求之后，模型写了修改 `app.js` 的便条，harness 替换了那一行。第 7 次请求就是第 6 次的全部内容，末尾接上这张便条和它的结果：

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="第 6 次和第 7 次请求逐 token 对齐">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">只在末尾追加</text><text x="8.0" y="51.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 6 次</text><rect x="64.0" y="32.0" width="99.4" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="113.7" y="51.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;|im_start|&gt;</text><rect x="167.4" y="32.0" width="77.5" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="206.1" y="51.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">assistant</text><rect x="248.9" y="32.0" width="19.3" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="258.5" y="51.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">↵</text><text x="280.2" y="51.0" font-size="14" text-anchor="start" style="fill:var(--muted)">到这里结束</text><text x="8.0" y="87.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 7 次</text><rect x="64.0" y="68.0" width="99.4" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="113.7" y="87.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;|im_start|&gt;</text><rect x="167.4" y="68.0" width="77.5" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="206.1" y="87.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">assistant</text><rect x="248.9" y="68.0" width="19.3" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="258.5" y="87.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">↵</text><rect x="272.2" y="68.0" width="33.8" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="289.1" y="87.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">app</text><rect x="310.0" y="68.0" width="33.8" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="326.9" y="87.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">.js</text><rect x="347.8" y="68.0" width="33.3" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="364.5" y="87.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">␣第</text><rect x="385.1" y="68.0" width="19.3" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="394.8" y="87.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">␣</text><text x="8.0" y="134.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">系统提示开头写当前时间</text><text x="8.0" y="165.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 6 次</text><rect x="64.0" y="146.0" width="19.3" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="73.6" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">␣</text><rect x="87.3" y="146.0" width="26.6" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="100.6" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">14</text><rect x="117.8" y="146.0" width="19.3" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="127.5" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">:</text><rect x="141.1" y="146.0" width="26.6" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="154.4" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">02</text><rect x="171.7" y="146.0" width="19.3" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="181.3" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">:</text><rect x="195.0" y="146.0" width="26.6" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="208.2" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">07</text><rect x="225.5" y="146.0" width="19.3" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="235.2" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">↵</text><rect x="248.8" y="146.0" width="26.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="261.8" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">你</text><rect x="278.8" y="146.0" width="26.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="291.8" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">是</text><rect x="308.8" y="146.0" width="40.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="328.8" y="165.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">一个</text><text x="8.0" y="201.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 7 次</text><rect x="64.0" y="182.0" width="19.3" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="73.6" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">␣</text><rect x="87.3" y="182.0" width="26.6" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="100.6" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">14</text><rect x="117.8" y="182.0" width="19.3" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="127.5" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">:</text><rect x="141.1" y="182.0" width="26.6" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="154.4" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">02</text><rect x="171.7" y="182.0" width="19.3" height="28.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:1.5"/><text x="181.3" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">:</text><rect x="195.0" y="182.0" width="26.6" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="208.2" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">41</text><rect x="225.5" y="182.0" width="19.3" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="235.2" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">↵</text><rect x="248.8" y="182.0" width="26.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="261.8" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">你</text><rect x="278.8" y="182.0" width="26.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="291.8" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">是</text><rect x="308.8" y="182.0" width="40.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:2"/><text x="328.8" y="201.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">一个</text>
</svg>
<figcaption>图 7　两次请求逐个 token 对齐，绿框是相同的，橙框从第一个不同的 token 开始。上面：前 4,229 个都相同。下面：第 18 个就不同了，后面的文字虽然一样，也全部不算。</figcaption>
</figure>

看上半张图：第 6 次请求的 4,229 个 token，第 7 次原样保留，从第 4,229 个之后才是新的。第 7 次一共 4,318 个 token，要重新算的只有：

$$
4{,}318 - 4{,}229 = 89
$$

按上面的倍率算费用，单位是「一个普通输入 token 的价钱」：

$$
\begin{aligned}
&4{,}229 \times 0.05 + 89 \times 1.25 \\
&= 211.45 + 111.25 \approx 323
\end{aligned}
$$

不用缓存要付 4,318，现在是它的 7.5%。

### 三种把缓存打碎的写法

**一、在系统提示开头写当前时间。** 本意是让模型知道现在几点。看图 7 的下半张：第 6 次写的是 `14:02:07`，第 7 次是 `14:02:41`，第 17 个 token 之后就不同了，后面四千多个 token 全部重算：

$$
\begin{aligned}
&17 \times 0.05 + 4{,}317 \times 1.25 \\
&= 0.85 + 5{,}396.25 \approx 5{,}397
\end{aligned}
$$

多了时间这一行，这次请求是 $17 + 4{,}317 = 4{,}334$ 个 token。5,397 是它的 124.5%，比不缓存还贵，因为每次都在花 1.25 倍的价钱存一份下次用不上的东西。

**二、每次把工具换个顺序。** 比如想把「最可能用到的」排前面。工具在系统提示后面、历史前面，它一动，后面的历史就全部错位，只剩开头 112 个 token 能用：系统提示，加上工具清单前面那几句固定的话。OpenAI 讲 Codex 的文章里就提到过这样一个真实的 bug：最初支持 MCP 工具（MCP 是一种接工具的统一标准，后面有一讲）时，每次列出工具的顺序不固定，缓存因此失效。

**三、把工具定义放到历史后面。** 历史每次都变长，工具的位置就每次往后移，这几百个 token 每次都要重算：第 7 次请求要重算的，从 89 个变成 479 个。

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="第 7 次请求在四种拼法下有多少能直接用缓存">
<text x="108.0" y="30.0" font-size="15" text-anchor="end" style="fill:var(--fg)">稳定的放前面</text><rect x="118.0" y="10.0" width="225.0" height="28.0" rx="2" style="fill:var(--ok)"/><rect x="343.0" y="10.0" width="4.7" height="28.0" rx="2" style="fill:var(--warn)"/><text x="355.7" y="30.0" font-size="15" text-anchor="start" style="fill:var(--ok)">重算 89</text><text x="108.0" y="70.0" font-size="15" text-anchor="end" style="fill:var(--fg)">开头写时间</text><rect x="118.0" y="50.0" width="1.0" height="28.0" rx="2" style="fill:var(--ok)"/><rect x="118.9" y="50.0" width="229.7" height="28.0" rx="2" style="fill:var(--warn)"/><text x="356.6" y="70.0" font-size="15" text-anchor="start" style="fill:var(--warn)">重算 4,317</text><text x="108.0" y="110.0" font-size="15" text-anchor="end" style="fill:var(--fg)">工具换了顺序</text><rect x="118.0" y="90.0" width="6.0" height="28.0" rx="2" style="fill:var(--ok)"/><rect x="124.0" y="90.0" width="223.8" height="28.0" rx="2" style="fill:var(--warn)"/><text x="355.7" y="110.0" font-size="15" text-anchor="start" style="fill:var(--warn)">重算 4,206</text><text x="108.0" y="150.0" font-size="15" text-anchor="end" style="fill:var(--fg)">工具放到最后</text><rect x="118.0" y="130.0" width="204.5" height="28.0" rx="2" style="fill:var(--ok)"/><rect x="322.5" y="130.0" width="25.5" height="28.0" rx="2" style="fill:var(--warn)"/><text x="356.0" y="150.0" font-size="15" text-anchor="start" style="fill:var(--warn)">重算 479</text>
</svg>
<figcaption>图 8　第 7 次请求的四种拼法。绿色和上一次完全相同，可以直接用缓存；橙色要重新算。</figcaption>
</figure>

所以拼请求的原则是一句话：**稳定的放前面，新的只往末尾加。** 要告诉模型当前时间，就写在最后一条消息里。

（Qwen 的模板把系统提示放在工具前面；Claude 的 API 是工具在前，然后是系统提示，再是对话。顺序不同，原则一样。）

<details class="pause"><summary>停一下：第 5 次请求之前，harness 把第 1 次的搜索结果换成了占位。这会不会也打碎缓存？划算吗？</summary>

会。占位出现在很靠前的位置，从那里开始就和第 4 次请求不同了，只有前 510 个 token 能用，后面 280 个要重算：

$$
\begin{aligned}
&510 \times 0.05 + 280 \times 1.25 \\
&= 25.5 + 350 \approx 376
\end{aligned}
$$

不清理的话，请求是 4,153 个 token，前 4,063 个能用，后 90 个是新的：

$$
\begin{aligned}
&4{,}063 \times 0.05 + 90 \times 1.25 \\
&= 203.15 + 112.5 \approx 316
\end{aligned}
$$

只看这一次，清理多付了 60。但删掉的 3,363 个 token 以后每次都不用再读，每次省 $3{,}363 \times 0.05 \approx 168$，下一次请求就赚回来了。何况不清理，下一次请求根本发不出去。

如果这次只能删掉 50 个 token 呢？删掉的位置后面还有 $4{,}063 - 510 - 50 = 3{,}503$ 个旧 token，本来按 0.05 倍读，现在要按 1.25 倍重写，多付 $3{,}503 \times (1.25 - 0.05) \approx 4{,}204$。每次却只省 $50 \times 0.05 = 2.5$，要再发约 1,700 次请求才补得回来。所以清理要攒到一定的量再做，一次多清一些。

</details>

## 工具太多：先给目录，用到再展开

四个工具的定义连同格式说明，每次请求都要带，383 个 token。工具多了呢？

假设 harness 另外接了一个代码托管服务，带来 58 个工具，每个都像下面这个一样写得很详细：

```json
{"type": "function", "function": {
  "name": "create_issue",
  "description": "在代码仓库里创建一个 issue，返回 issue 编号和链接。适合记录 bug、需求和待办；如果只是想评论已有 issue，请用 add_comment。标题要一句话说清问题，正文写复现步骤、期望行为和实际行为。例子：title「登录页在 Safari 上白屏」，labels [\"bug\", \"frontend\"]。仓库必须是当前用户有写权限的；没有权限时返回 403。",
  "parameters": {"type": "object", "properties": {
    "repo": {"type": "string", "description": "仓库，格式 owner/name，例如 your-name/demo"},
    "title": {"type": "string", "description": "标题，一句话说清问题，不超过 80 字"},
    "body": {"type": "string", "description": "正文，支持 Markdown。建议包含：复现步骤、期望行为、实际行为、环境"},
    "labels": {"type": "array", "items": {"type": "string", "enum": ["bug", "feature", "docs", "frontend", "backend", "urgent"]}, "description": "标签名列表，只能从枚举里选"},
    "assignees": {"type": "array", "items": {"type": "string"}, "description": "指派给谁，用户名列表"},
    "milestone": {"type": "integer", "description": "里程碑编号，可选"}
  }, "required": ["repo", "title"]}
}}
```

上面分行是为了好读，发出去时写成一行，这一个就是 334 个 token。58 个：

$$
58 \times 334 = 19{,}372
$$

加上原来的 476，第一次请求就是 19,848 个 token，远超 6,144 的上限。改端口的任务一个新工具都用不到，却连第一次请求都发不出去。

真实的数字更大。Anthropic 统计过一个常见的组合：GitHub、Slack、Sentry、Grafana、Splunk 五个服务，一共 58 个工具，定义约 55,000 个 token（平均每个约 948 个，这是用两个数相除算的）。对话还没开始，这些就占掉了。

办法是**先不给完整定义，只给一个搜索工具**：

<figure class="fig">
<svg viewBox="0 0 480 170" role="img" aria-label="第一次请求在三种情况下的大小">
<text x="116.0" y="54.0" font-size="15" text-anchor="end" style="fill:var(--fg)">只有 4 个工具</text><rect x="126.0" y="34.0" width="6.5" height="28.0" rx="1" style="fill:var(--accent)"/><text x="141.5" y="54.0" font-size="15" text-anchor="start" style="fill:var(--fg)">476</text><text x="116.0" y="98.0" font-size="15" text-anchor="end" style="fill:var(--fg)">再加 58 个</text><rect x="126.0" y="78.0" width="6.5" height="28.0" rx="1" style="fill:var(--accent)"/><rect x="132.5" y="78.0" width="263.5" height="28.0" rx="1" style="fill:var(--warn)"/><text x="405.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--warn)">19,848</text><text x="116.0" y="142.0" font-size="15" text-anchor="end" style="fill:var(--fg)">只加搜索工具</text><rect x="126.0" y="122.0" width="6.5" height="28.0" rx="1" style="fill:var(--accent)"/><rect x="132.5" y="122.0" width="2.0" height="28.0" rx="1" style="fill:var(--ok)"/><text x="142.8" y="142.0" font-size="15" text-anchor="start" style="fill:var(--ok)">570</text><line x1="209.6" y1="26.0" x2="209.6" y2="166.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><text x="209.6" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">输入上限 6,144</text>
</svg>
<figcaption>图 9　第一次请求有多大。橙色是 58 个工具的完整定义，还没开始干活就超过了上限；换成一个搜索工具，只多出 94 个 token。</figcaption>
</figure>

搜索工具的定义只要 94 个 token，第一次请求是 570 个。等真的要用，比如用户接着说「把这次改动记成一个 issue」，再走这几步：

1. 模型写便条：`tool_search({"query": "建 issue"})`。
2. harness 在那 58 个工具里搜，找到 `create_issue`，把它的完整定义（334 个 token）作为结果交回去。
3. 模型读到定义，再写一张 `create_issue` 的便条。

定义接在对话**末尾**，前面的内容一个字没动，所以缓存不受影响。Claude 的 API 里，这个功能就叫 tool search：工具照样全部交给 API，标上 `defer_loading: true` 的先不放进上下文，搜到了才在对话末尾展开。

代价有两个：多一次模型调用；还有，模型可能搜不到它需要的工具，因为它不知道有什么可搜。所以最常用的几个工具仍然直接放进去。

同样的思路也用在别处：

- **说明书（skill）**。Agent Skills 把一套做事的说明写在文件夹里。启动时，只有每个 skill 的名字和一行描述进入上下文；模型觉得相关，才去读完整的 `SKILL.md`；里面再提到的其他文件，用到时才打开。按实验 02 的设置，12 个 skill、每个正文 2,000 个 token：全部放进去是 $12 \times 2000 = 24{,}000$ 个；只放描述（每条 25 个）、用到其中一个，是 $12 \times 25 + 2000 = 2{,}300$ 个。文件夹里写什么、模型凭什么决定打开，见《Skill 是什么》那一讲。
- **文件**。改端口的任务里，harness 没有一开始就把三个文件塞给模型，而是给它搜索工具，让它自己找到那两行。

## 同一处修改，三种写法

第 6 次调用，模型要把 `app.js` 第 28 行的 `8080` 改成 `cfg.port`。模型只会写文字，那它该怎么用文字表达「改这一处」？常见的有三种约定。

**一、整份重写。** 把改好的整个文件从头写一遍，harness 用它覆盖原文件。32 行全部要写，233 个 token，其中只有一行是新的。

**二、精确替换。** 只写两段：原文和新文。这次运行里用的就是它：

```
{"path": "app.js", "old_str": "  server.listen(8080);", "new_str": "  server.listen(cfg.port);"}
```

32 个 token，约为整份重写的七分之一。文件越长，差得越多：整份重写要写多少取决于文件多长，精确替换只取决于改动多大。

**三、补丁。** Codex 用的 `apply_patch` 是这样写的：

```
*** Begin Patch
*** Update File: app.js
@@ function start() {
   const server = http.createServer(handle);
-  server.listen(8080);
+  server.listen(cfg.port);
   return server;
*** End Patch
```

第一行和最后一行是固定标记，第二行说改哪个文件。`@@` 后面是一行原文，用来定位。再往下，空格开头的是不变的上下文，减号开头的删掉，加号开头的添上。47 个 token。

### 精确替换：原文必须恰好出现一次

harness 拿到便条，先在文件里数 `old_str` 出现了几次：

<figure class="fig">
<svg viewBox="0 0 480 270" role="img" aria-label="精确替换先数原文在文件里出现几次">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">old_str 写 8080</text><text x="470.0" y="22.0" font-size="15" text-anchor="end" style="fill:var(--warn)">2 处：拒绝</text><text x="26.0" y="46.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">4</text><text x="36.0" y="46.0" font-size="12.5" textLength="112.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">const items = [</text><rect x="94.8" y="53.0" width="32.4" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:1.6"/><text x="26.0" y="66.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">5</text><text x="51.0" y="66.0" font-size="12.5" textLength="120.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{ id: 8080, … },</text><text x="26.0" y="86.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">6</text><text x="51.0" y="86.0" font-size="12.5" textLength="120.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{ id: 8081, … },</text><text x="26.0" y="118.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">27</text><text x="51.0" y="118.0" font-size="12.5" textLength="307.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">const server = http.createServer(handle);</text><rect x="154.8" y="125.0" width="32.4" height="18.0" rx="3" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:1.6"/><text x="26.0" y="138.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">28</text><text x="51.0" y="138.0" font-size="12.5" textLength="150.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">server.listen(8080);</text><text x="26.0" y="158.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">29</text><text x="51.0" y="158.0" font-size="12.5" textLength="105.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">return server;</text><text x="26.0" y="103.0" font-size="13" text-anchor="end" style="fill:var(--muted)">⋮</text><text x="8.0" y="196.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">old_str 写整行</text><text x="470.0" y="196.0" font-size="15" text-anchor="end" style="fill:var(--ok)">1 处：替换</text><text x="26.0" y="220.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">27</text><text x="51.0" y="220.0" font-size="12.5" textLength="307.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">const server = http.createServer(handle);</text><rect x="34.8" y="227.0" width="167.4" height="18.0" rx="3" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:1.6"/><text x="26.0" y="240.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">28</text><text x="51.0" y="240.0" font-size="12.5" textLength="150.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">server.listen(8080);</text><text x="26.0" y="260.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">29</text><text x="51.0" y="260.0" font-size="12.5" textLength="105.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">return server;</text>
</svg>
<figcaption>图 10　程序先数 old_str 在 app.js 里出现几次。上面：第 5 行的商品编号和第 28 行的端口都是 8080，分不清该改哪处。下面：整行只有一处。</figcaption>
</figure>

- **0 次**：模型抄错了，没地方可改，拒绝。
- **1 次**：位置确定，替换。
- **2 次以上**：不知道该改哪处，拒绝。

第三种为什么不能「就改第一处」？看图的上半部分。第一处 `8080` 是第 5 行，耳机的商品编号。改了它，端口还是 8080，耳机却查不到了。

拒绝时，harness 交回去的话要写清楚原因：「old_str 在 app.js 里出现了 2 次」。模型读到，下一次就会多抄一点，把整行都写上。这就是前面说的错误回填。

### 补丁：靠上下文定位

harness 拿着补丁，在文件里逐行找：

<figure class="fig">
<svg viewBox="0 0 480 196" role="img" aria-label="补丁先用 @@ 行定位，再逐行核对上下文">
<rect x="4.0" y="11.0" width="472.0" height="25.0" rx="4" style="fill:var(--fg);fill-opacity:0.06"/><text x="22.0" y="28.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">26</text><text x="32.0" y="28.0" font-size="12.5" textLength="135.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">function start() {</text><text x="472.0" y="28.0" font-size="14" text-anchor="end" style="fill:var(--muted)">① @@ 找到这一行</text><rect x="4.0" y="43.0" width="472.0" height="25.0" rx="4" style="fill:var(--fg);fill-opacity:0.06"/><text x="22.0" y="60.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">27</text><text x="47.0" y="60.0" font-size="12.5" textLength="307.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">const server = http.createServer(handle);</text><text x="472.0" y="60.0" font-size="14" text-anchor="end" style="fill:var(--muted)">② 上文，对上</text><rect x="4.0" y="75.0" width="472.0" height="25.0" rx="4" style="fill:var(--warn);fill-opacity:0.16"/><text x="22.0" y="92.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">28</text><text x="47.0" y="92.0" font-size="12.5" textLength="150.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">server.listen(8080);</text><text x="472.0" y="92.0" font-size="14" text-anchor="end" style="fill:var(--warn)">③ 要删的，对上</text><rect x="4.0" y="107.0" width="472.0" height="25.0" rx="4" style="fill:var(--fg);fill-opacity:0.06"/><text x="22.0" y="124.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">29</text><text x="47.0" y="124.0" font-size="12.5" textLength="105.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">return server;</text><text x="472.0" y="124.0" font-size="14" text-anchor="end" style="fill:var(--muted)">④ 下文，对上</text><line x1="46.0" y1="138.0" x2="46.0" y2="152.8" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M46.0 160.0 L42.3 151.8 L49.7 151.8 z" style="fill:var(--ok)"/><text x="58.0" y="154.0" font-size="14" text-anchor="start" style="fill:var(--ok)">全部对上了，才动手换</text><rect x="4.0" y="164.0" width="472.0" height="25.0" rx="4" style="fill:var(--ok);fill-opacity:0.18"/><text x="22.0" y="181.0" font-size="12.5" text-anchor="end" style="fill:var(--muted)">28</text><text x="47.0" y="181.0" font-size="12.5" textLength="180.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">server.listen(cfg.port);</text>
</svg>
<figcaption>图 11　程序拿着补丁在 app.js 里找位置：先跳到 @@ 指的那一行，再往下逐行核对。四行都对上，才把第 28 行换掉。</figcaption>
</figure>

它不用行号。一是模型数行号容易数错（编辑工具 Aider 的文档专门写过 GPT 有这个毛病）；二是前面一改，后面的行号就全变了。用原文定位没有这个问题。

比较每一行时，Codex 的程序会逐级放宽，前一级找不到才用下一级：

1. 一字不差。
2. 忽略行尾的空格。
3. 忽略行首和行尾的空格。
4. 再把弯引号、长横线这类标点换成普通写法。

### 模型写错时，差别才出来

写对了，三种都行。真正的差别在写错的时候。实验 03 里有三个真的解析器，把常见的错误一个个喂进去：

<figure class="fig">
<svg viewBox="0 0 480 196" role="img" aria-label="三种编辑格式遇到四种常见错误时的结果">
<text x="128.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">写对了</text><text x="204.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">缩进错</text><text x="280.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">原文抄错</text><text x="356.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">只抄一段</text><text x="432.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">偷懒</text><text x="8.0" y="52.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">整份重写</text><text x="8.0" y="71.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">233 token</text><rect x="93.0" y="34.0" width="70.0" height="44.0" rx="6" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:1.5"/><text x="128.0" y="61.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">改成了</text><rect x="169.0" y="34.0" width="70.0" height="44.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><rect x="245.0" y="34.0" width="70.0" height="44.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><rect x="321.0" y="34.0" width="70.0" height="44.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><rect x="397.0" y="34.0" width="70.0" height="44.0" rx="6" style="fill:var(--warn);fill-opacity:.14;stroke:var(--warn);stroke-width:1.5"/><text x="432.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">悄悄</text><text x="432.0" y="70.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">丢代码</text><text x="8.0" y="106.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">精确替换</text><text x="8.0" y="125.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">32 token</text><rect x="93.0" y="88.0" width="70.0" height="44.0" rx="6" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:1.5"/><text x="128.0" y="115.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">改成了</text><rect x="169.0" y="88.0" width="70.0" height="44.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="204.0" y="115.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">拒绝</text><rect x="245.0" y="88.0" width="70.0" height="44.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="280.0" y="115.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">拒绝</text><rect x="321.0" y="88.0" width="70.0" height="44.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="356.0" y="115.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">拒绝</text><rect x="397.0" y="88.0" width="70.0" height="44.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="8.0" y="160.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">补丁</text><text x="8.0" y="179.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">47 token</text><rect x="93.0" y="142.0" width="70.0" height="44.0" rx="6" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:1.5"/><text x="128.0" y="169.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">改成了</text><rect x="169.0" y="142.0" width="70.0" height="44.0" rx="6" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:1.5"/><text x="204.0" y="169.0" font-size="14.5" text-anchor="middle" style="fill:var(--ok)">改成了</text><rect x="245.0" y="142.0" width="70.0" height="44.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="280.0" y="169.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">拒绝</text><rect x="321.0" y="142.0" width="70.0" height="44.0" rx="6" style="fill:var(--fg);fill-opacity:.14;stroke:var(--fg);stroke-width:1.5"/><text x="356.0" y="169.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">拒绝</text><rect x="397.0" y="142.0" width="70.0" height="44.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/>
</svg>
<figcaption>图 12　每一格是真解析器的结果。空着的是没有这一项：整份重写不用抄原文去匹配，另两种不会整段省略。「拒绝」不是坏事：文件没动，模型还能看到原因再写一次。橙色那格才危险：程序报成功，代码却少了。</figcaption>
</figure>

- **缩进多一格**：精确替换差一个空格都不行，拒绝。补丁放宽到第 3 级就对上了，照样改成。
- **原文抄错**（括号前多了一个空格）：两种都拒绝。补丁只放宽行首行尾，不放宽行中间。
- **只抄一小段**（只写 `8080`）：精确替换数出 2 处，拒绝。补丁要求整行，没有哪一行只写着 `8080`，也拒绝。
- **偷懒**：整份重写时，模型写到一半来一句「中间的代码不变」：

```
const cfg = require("./config.json");
// …（中间的代码不变）

function start() {
  const server = http.createServer(handle);
  server.listen(cfg.port);
  return server;
}

start();
```

harness 分不出这是注释还是正文，照样覆盖，报「成功」。文件里的 4 个函数少了 3 个，商品列表也没了。要等到跑测试才会发现。

## 模型练过哪一种，就用哪一种顺手

三种格式哪种最好？没有统一的答案，要看**模型在训练时练的是哪一种**。

RLHF 那一讲讲过，会动手的模型是放在一套工具里、用强化学习一遍遍练出来的。练的时候用什么工具、改文件用什么格式，它就在那种写法上最熟。下面是几条有出处的记录：

| 谁说的 | 说了什么 |
| --- | --- |
| Anthropic 的工具文档 | 官方的 bash、文本编辑等工具，格式是「练进去的」：模型在数千条用这套格式的成功记录上优化过，比你自己写一个功能相同的工具调得更稳，出错后也更容易改对。文本编辑工具用的就是 `old_str` / `new_str` 精确替换 |
| OpenAI 的 GPT-4.1 提示指南 | 推荐的补丁格式是模型大量训练过的；附录里给的 `apply_patch` 程序，就是训练时用的那一份 |
| Cursor（现在的 Grok Build）团队，2026 年 4 月 | OpenAI 的模型练的是补丁，Anthropic 的模型练的是字符串替换。换过来也能用，但要多花推理 token，出错也更多。所以他们给每个模型配它训练时的那种格式 |

（OpenAI 的 Codex 提示指南原来也写过：强烈建议原样使用他们的 `apply_patch`，因为模型就是在这种格式上练的。2026 年 12 月 23 日的改写去掉了这句话，旧版还留在他们的仓库里。）

把它落到第 6 次调用上。同一处修改，同样的意思：

- 给 Claude `old_str` / `new_str`，给 GPT 补丁：都是它们写过无数遍的样子。
- 反过来给，两边也写得出来，因为工具说明里讲了格式。但那是**照着说明现学**，不是练熟的动作。照 Cursor 团队的观察，代价是多花推理 token、错得更多。而每错一次，就多走一遍图 4 里的橙色虚线，多一轮调用。

所以差别不在「能不能用」，在**多花多少 token、多错几次**。Cursor 那篇文章只说了方向，没有给出具体数字。

Aider 的文档里也有两个例子。它给不同模型配了不同的格式：Gemini 系列常常不照标准写法放文件路径，就单独给它一种把路径放进代码块里的格式；GPT-4 Turbo 用别的格式时爱偷懒，写「原来的代码在这里」这种占位注释，换成补丁式的格式就好一些。

<details class="pause"><summary>停一下：你要自己写一个 harness，打算同时接 Claude 和 GPT。改文件的工具怎么设计？</summary>

最稳的是准备两套：接 Claude 时给 `old_str` / `new_str`，接 GPT 时给 `apply_patch`。两套背后是同一个「改文件」的程序，只是交给模型的说明和解析便条的代码不同。

如果只想维护一套，就选各家都见得多的形态：读文件、写文件、搜索、执行命令，名字和参数尽量像命令行里的样子。越接近模型练过的，换模型时损失越小。

</details>

这也解释了一个常见的现象。有的 harness 和模型是一家做的，比如 Claude Code 和 Claude、Codex 和 OpenAI 的模型；有的可以接很多家，比如 Cline、Aider、OpenCode、Grok Build。能接上，是因为各家 API 的工具调用格式已经很接近，中间加一层翻译就行。但**能接上不等于一样好用**，想好用，还得像 Cursor 团队那样，替每个模型单独调提示和工具格式。

## 换一层 harness，能差多少

最后看一组实测，出自《给模型写工具》那一讲引过的论文 SWE-agent（2024 年），它专门研究「给模型什么样的界面」。那里只比了搜索工具，这里看整层：模型固定用 GPT-4 Turbo，只换外面的 harness，去修 300 个真实的 GitHub 问题：

<figure class="fig">
<svg viewBox="0 0 480 188" role="img" aria-label="同一个模型换不同的 harness，解决 GitHub 问题的比例">
<text x="140.0" y="27.0" font-size="15" text-anchor="end" style="fill:var(--fg)">只给命令行</text><rect x="150.0" y="8.0" width="149.6" height="26.0" rx="3" style="fill:var(--line)"/><text x="307.6" y="27.0" font-size="15" text-anchor="start" style="fill:var(--muted)">11.0%</text><text x="140.0" y="63.0" font-size="15" text-anchor="end" style="fill:var(--fg)">没有编辑工具</text><rect x="150.0" y="44.0" width="140.1" height="26.0" rx="3" style="fill:var(--line)"/><text x="298.1" y="63.0" font-size="15" text-anchor="start" style="fill:var(--muted)">10.3%</text><text x="140.0" y="99.0" font-size="15" text-anchor="end" style="fill:var(--fg)">编辑出错不提示</text><rect x="150.0" y="80.0" width="204.0" height="26.0" rx="3" style="fill:var(--line)"/><text x="362.0" y="99.0" font-size="15" text-anchor="start" style="fill:var(--muted)">15.0%</text><text x="140.0" y="135.0" font-size="15" text-anchor="end" style="fill:var(--fg)">保留全部历史</text><rect x="150.0" y="116.0" width="204.0" height="26.0" rx="3" style="fill:var(--line)"/><text x="362.0" y="135.0" font-size="15" text-anchor="start" style="fill:var(--muted)">15.0%</text><text x="140.0" y="171.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">SWE-agent 完整版</text><rect x="150.0" y="152.0" width="244.8" height="26.0" rx="3" style="fill:var(--accent)"/><text x="402.8" y="171.0" font-size="15" text-anchor="start" style="fill:var(--accent)">18.0%</text>
</svg>
<figcaption>图 13　同一个 GPT-4 Turbo，在 SWE-bench Lite 的 300 个真实 GitHub 问题上修好的比例。中间三根各去掉或换掉完整版的一处。数据来自 SWE-agent 论文（2024）的表 1 和表 3。</figcaption>
</figure>

只给一个命令行，能修好 11.0%，也就是 $300 \times 0.110 = 33$ 个。完整版是 18.0%，$300 \times 0.180 = 54$ 个。模型一个参数都没变，多修好 $54 - 33 = 21$ 个，比原来多六成。

中间三根各改动完整版的一处，正好对应这一讲的几个部件：

- **没有编辑工具**，只能用命令行改文件：10.3%。这是工具的形态。
- **编辑出错不提示**：完整版在模型改出语法错误时会当场拒绝，并告诉它错在哪；去掉这个提示，15.0%。这是错误回填。
- **保留全部历史**，而不是只留最近 5 条工具结果：也是 15.0%。历史留得更全，反而更差。这是上下文管理。

模型是 2024 年的，今天的模型强得多，具体的百分比不能照搬。但方向很清楚：同一个模型能做成多少事，有一部分取决于外面这层程序。

## 实验里讲了什么

0. **拆掉一个部件**：正文那次运行的完整版，在页面里真的跑。六个部件逐个关，还可以打开「第 4 次之后关掉窗口」，看记忆有什么用。
1. **程序还是模型**：14 个 harness 动作，自己分成「程序」和「再调一次模型」，再揭晓答案和理由。
2. **按需加载**：工具数、说明详细程度、skill 数都可以拖，对比全部预加载和按需加载各占多少窗口；可以切到 Anthropic 统计的平均长度。
3. **三种编辑格式**：三个真解析器作用在同一份 `app.js` 上，输出可以直接改，也可以一键注入四种常见错误。
4. **拼请求与前缀缓存**：逐 token 比较相邻两次请求，三个开关演示写时间、工具换顺序、工具放最后怎么打碎缓存；可以换成一段 40 轮的长会话。

## 和前后两讲的关系

工具调用那一讲讲了一张便条的来回，上一讲把它变成循环。这一讲退后一步，看循环外面还有什么：执行与错误回填、上下文管理、权限、记忆，以及怎么拼请求、怎么给工具。

其中上下文管理只用了最简单的一条规则：太长就清掉旧的工具结果。下一讲《上下文窗口》专门讲这件事：窗口里都装了什么、为什么越长越贵、装不下时有哪几种办法、什么该记到外面去。再往后，RAG、长期记忆、MCP 和沙箱，都是给 harness 加新的部件；编排讲多个 Agent；框架那一讲会看到，各种 Agent 框架就是把这些部件打包好的 harness。

## 延伸阅读

- Anthropic，[How tool use works](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works) 与 [Text editor tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/text-editor-tool)。工具格式是「练进去的」。
- OpenAI，[GPT-4.1 Prompting Guide](https://developers.openai.com/cookbook/examples/gpt4-1_prompting_guide)，附录「Generating and Applying File Diffs」；[Codex Prompting Guide 改写前的旧版](https://github.com/openai/openai-cookbook/blob/1cb765677a840c887cdc5e18ca619ab89f2fc598/examples/gpt-5/codex_prompting_guide.ipynb)。
- Cursor，[Continually improving our agent harness](https://cursor.com/blog/continually-improving-agent-harness)（2026-04-30）。
- John Yang 等，[SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering](https://arxiv.org/abs/2405.15793)（2024）。
- Anthropic，[Introducing advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use)（58 个工具约 55K token）；[Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)；[Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)。
- OpenAI，[Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/)。Codex 怎么拼请求、怎么保住缓存。
- Aider 文档，[Edit formats](https://aider.chat/docs/more/edit-formats.html) 与 [Unified diffs](https://aider.chat/docs/unified-diffs.html)（为什么不用行号）。
- Sanderson Oliveira de Macedo，[What makes a harness a harness](https://arxiv.org/abs/2606.10106)（2026）。这个词从马具到 agent 的来历。
