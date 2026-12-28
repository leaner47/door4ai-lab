---
title: "MCP：工具为什么需要一个统一的插口"
description: "每个应用给每个工具各写一份对接代码，是 M × N 份；中间定一个大家都认的插口，就变成 M + N 份。把 get_weather 做成一个真的能跑的 MCP server，还是问「上海现在天气怎么样？」，从发现工具到回答用户，十步报文一条一条摆出来。再看新版为什么去掉握手、两种传输、两种出错、resources 与 prompts，以及接上一个 server 之前该守住什么。七个实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["Agent", "MCP", "JSON-RPC", "tool call", "安全"]
lab: /labs/mcp/
series: ai-mastery
order: 120
---

<!-- 本文由 labs-src/mcp/toy.py 从 article.src.md 生成，报文、数字和图都由脚本真实跑出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

MCP（Model Context Protocol，模型上下文协议）是 AI 应用和外部工具之间的一个**统一插口**。做工具的人按它写一个 server，任何支持 MCP 的应用都能接上；做应用的人写一次 client，就能接上所有 MCP server。

它不改变模型调用工具的方式。模型还是写便条，程序还是去执行。MCP 管的是程序和工具之间那一段：有哪些工具、怎么调、结果怎么送回来，大家用同一套写法。

这一讲把工具调用那一讲的 `get_weather` 做成一个真的 MCP server，还是问那句「上海现在天气怎么样？」，从发现工具一直走到回答用户。server 是一个 166 行的 Python 程序，下面它回的每一条报文，都是把它启动起来真的问出来的。（字段按 MCP 规范 2026-07-28 版，2026-12-28 核对过，这是当前版本。）

## 同一个工具，要对接几遍

工具调用那一讲里，`get_weather` 是写在程序里的一个函数。现在假设有 3 个应用：聊天应用、IDE（写代码的编辑器）、终端 Agent。它们都想用 4 个工具：天气、日历、代码仓库，还有 RAG 那一讲包好的员工手册检索。

没有统一写法时，把一个工具接进一个应用，要写一份**对接代码**，里面有三件事：

- 把工具的名字、说明、参数抄进这个应用。
- 模型写了便条，把它转到这个工具上。有的工具要发 HTTP 请求，有的要启动一个本地程序，有的要连数据库。
- 把工具返回的东西和报的错，改写成这个应用认得的样子。

一份对接代码只管一对「应用和工具」。数一数有几对：

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="三个应用和四个工具两两相连，一共十二条线">
<line x1="118.0" y1="48.0" x2="352.0" y2="30.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="48.0" x2="352.0" y2="86.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="48.0" x2="352.0" y2="142.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="48.0" x2="352.0" y2="198.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="114.0" x2="352.0" y2="30.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="114.0" x2="352.0" y2="86.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="114.0" x2="352.0" y2="142.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="114.0" x2="352.0" y2="198.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="180.0" x2="352.0" y2="30.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="180.0" x2="352.0" y2="86.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="180.0" x2="352.0" y2="142.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><line x1="118.0" y1="180.0" x2="352.0" y2="198.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><circle cx="118.0" cy="48.0" r="5" style="fill:var(--fg)"/><text x="106.0" y="46.0" font-size="16" text-anchor="end" style="fill:var(--fg)">聊天应用</text><text x="106.0" y="65.0" font-size="14" text-anchor="end" style="fill:var(--warn)">4 份</text><circle cx="118.0" cy="114.0" r="5" style="fill:var(--fg)"/><text x="106.0" y="112.0" font-size="16" text-anchor="end" style="fill:var(--fg)">IDE</text><text x="106.0" y="131.0" font-size="14" text-anchor="end" style="fill:var(--warn)">4 份</text><circle cx="118.0" cy="180.0" r="5" style="fill:var(--fg)"/><text x="106.0" y="178.0" font-size="16" text-anchor="end" style="fill:var(--fg)">终端 Agent</text><text x="106.0" y="197.0" font-size="14" text-anchor="end" style="fill:var(--warn)">4 份</text><circle cx="352.0" cy="30.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="364.0" y="35.5" font-size="16" text-anchor="start" style="fill:var(--ok)">天气</text><circle cx="352.0" cy="86.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="364.0" y="91.5" font-size="16" text-anchor="start" style="fill:var(--ok)">日历</text><circle cx="352.0" cy="142.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="364.0" y="147.5" font-size="16" text-anchor="start" style="fill:var(--ok)">代码仓库</text><circle cx="352.0" cy="198.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="364.0" y="203.5" font-size="16" text-anchor="start" style="fill:var(--ok)">员工手册</text>
</svg>
<figcaption>图 1　没有统一写法：一条橙线是一份对接代码。每个应用引出 4 条，一共 12 条。</figcaption>
</figure>

聊天应用接 4 个工具，写 4 份；IDE 4 份；终端 Agent 4 份。一共：

$$
4 + 4 + 4 = 3 \times 4 = 12
$$

MCP 的做法是在中间定一个大家都认的插口。每个应用只写一份「我会说 MCP」的代码，叫 **client**；每个工具也只写一份，叫 **server**。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="三个应用和四个工具都接到中间的 MCP 插口，一共七条线">
<line x1="118.0" y1="48.0" x2="225.0" y2="48.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><line x1="118.0" y1="114.0" x2="225.0" y2="114.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><line x1="118.0" y1="180.0" x2="225.0" y2="180.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><line x1="245.0" y1="30.0" x2="352.0" y2="30.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><line x1="245.0" y1="86.0" x2="352.0" y2="86.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><line x1="245.0" y1="142.0" x2="352.0" y2="142.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><line x1="245.0" y1="198.0" x2="352.0" y2="198.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><rect x="225.0" y="20.0" width="20.0" height="188.0" rx="5" style="fill:var(--muted)"/><text x="235.0" y="12.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">MCP</text><circle cx="118.0" cy="48.0" r="5" style="fill:var(--fg)"/><text x="106.0" y="53.5" font-size="16" text-anchor="end" style="fill:var(--fg)">聊天应用</text><circle cx="118.0" cy="114.0" r="5" style="fill:var(--fg)"/><text x="106.0" y="119.5" font-size="16" text-anchor="end" style="fill:var(--fg)">IDE</text><circle cx="118.0" cy="180.0" r="5" style="fill:var(--fg)"/><text x="106.0" y="185.5" font-size="16" text-anchor="end" style="fill:var(--fg)">终端 Agent</text><circle cx="352.0" cy="30.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="364.0" y="35.5" font-size="16" text-anchor="start" style="fill:var(--ok)">天气</text><circle cx="352.0" cy="86.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="364.0" y="91.5" font-size="16" text-anchor="start" style="fill:var(--ok)">日历</text><circle cx="352.0" cy="142.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="364.0" y="147.5" font-size="16" text-anchor="start" style="fill:var(--ok)">代码仓库</text><circle cx="352.0" cy="198.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="364.0" y="203.5" font-size="16" text-anchor="start" style="fill:var(--ok)">员工手册</text><text x="176.5" y="232.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3 份 client</text><text x="293.5" y="232.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">4 份 server</text>
</svg>
<figcaption>图 2　有了统一插口：插口左边每个应用一条线，右边每个工具一条线，一共 7 条。</figcaption>
</figure>

应用这边 3 份，工具这边 4 份，加起来：

$$
3 + 4 = 7
$$

把 3 换成 $M$（应用的个数），4 换成 $N$（工具的个数），就是一般的写法：

$$
M \times N \quad\longrightarrow\quad M + N
$$

数量一大，乘法和加法的差距就拉开了。10 个应用、20 个工具，$10 \times 20 = 200$ 份，对 $10 + 20 = 30$ 份。

更要紧的是**再来一个**的时候。现在多了第 5 个工具「邮件」：

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="来了第五个工具时，两种做法各要多写几份">
<line x1="22.0" y1="66.0" x2="172.0" y2="44.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="66.0" x2="172.0" y2="84.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="66.0" x2="172.0" y2="124.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="66.0" x2="172.0" y2="164.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="124.0" x2="172.0" y2="44.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="124.0" x2="172.0" y2="84.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="124.0" x2="172.0" y2="124.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="124.0" x2="172.0" y2="164.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="182.0" x2="172.0" y2="44.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="182.0" x2="172.0" y2="84.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="182.0" x2="172.0" y2="124.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="182.0" x2="172.0" y2="164.0" style="stroke:var(--warn);stroke-width:1.3;opacity:0.22;fill:none"/><line x1="22.0" y1="66.0" x2="172.0" y2="204.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="22.0" y1="124.0" x2="172.0" y2="204.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="22.0" y1="182.0" x2="172.0" y2="204.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">没有统一写法：多写 3 份</text><circle cx="22.0" cy="66.0" r="5" style="fill:var(--fg)"/><circle cx="22.0" cy="124.0" r="5" style="fill:var(--fg)"/><circle cx="22.0" cy="182.0" r="5" style="fill:var(--fg)"/><circle cx="172.0" cy="44.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="172.0" cy="84.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="172.0" cy="124.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="172.0" cy="164.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="172.0" cy="204.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="183.0" y="209.5" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">邮件</text><line x1="270.0" y1="66.0" x2="337.0" y2="66.0" style="stroke:var(--fg);stroke-width:1.6;opacity:0.28;fill:none"/><line x1="270.0" y1="124.0" x2="337.0" y2="124.0" style="stroke:var(--fg);stroke-width:1.6;opacity:0.28;fill:none"/><line x1="270.0" y1="182.0" x2="337.0" y2="182.0" style="stroke:var(--fg);stroke-width:1.6;opacity:0.28;fill:none"/><line x1="353.0" y1="44.0" x2="420.0" y2="44.0" style="stroke:var(--ok);stroke-width:1.6;opacity:0.28;fill:none"/><line x1="353.0" y1="84.0" x2="420.0" y2="84.0" style="stroke:var(--ok);stroke-width:1.6;opacity:0.28;fill:none"/><line x1="353.0" y1="124.0" x2="420.0" y2="124.0" style="stroke:var(--ok);stroke-width:1.6;opacity:0.28;fill:none"/><line x1="353.0" y1="164.0" x2="420.0" y2="164.0" style="stroke:var(--ok);stroke-width:1.6;opacity:0.28;fill:none"/><line x1="353.0" y1="204.0" x2="420.0" y2="204.0" style="stroke:var(--ok);stroke-width:3.2;fill:none"/><rect x="337.0" y="36.0" width="16.0" height="178.0" rx="5" style="fill:var(--muted)"/><text x="256.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">有 MCP：多写 1 份</text><circle cx="270.0" cy="66.0" r="5" style="fill:var(--fg)"/><circle cx="270.0" cy="124.0" r="5" style="fill:var(--fg)"/><circle cx="270.0" cy="182.0" r="5" style="fill:var(--fg)"/><circle cx="420.0" cy="44.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="420.0" cy="84.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="420.0" cy="124.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="420.0" cy="164.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><circle cx="420.0" cy="204.0" r="5" style="fill:var(--paper);stroke:var(--ok);stroke-width:2"/><text x="431.0" y="209.5" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">邮件</text>
</svg>
<figcaption>图 3　来了第 5 个工具「邮件」。看粗线：左边 3 个应用各要补一份，右边只有邮件自己写一份 server。</figcaption>
</figure>

没有统一写法，3 个应用都得动手，各补一份。有了 MCP，邮件这边写一份 server，3 个应用一行代码都不用改。

（这里数的是份数，不是工作量。一份 client 比一份简单的对接代码要长，但只写一次，而且 Python、TypeScript、Go、Java 等常用语言都有现成的官方 SDK。）

<details class="pause"><summary>停一下：只有 1 个应用、4 个工具，用 MCP 是少写还是多写？</summary>

不用 MCP：$1 \times 4 = 4$ 份。用 MCP：$1 + 4 = 5$ 份，反而多一份。

所以只给自己一个程序用的工具，直接写成函数最省事，就像工具调用那一讲那样。MCP 的好处来自「应用很多，工具也很多，而且是不同的人写的」：别人写好的 server，你拿来就能接。

</details>

编辑器世界里早有同样的做法：代码搜索那一讲提到的「语言服务器」，都按同一份约定来写，这份约定叫 LSP（语言服务器协议）。所以每种编程语言只要写一份语言服务器，各家编辑器都能用。MCP 规范自己也说从它那里得到了启发。

## 三种角色

从现在起只看一个应用：聊天应用。它连着模型，又接上了天气和员工手册两个 server。MCP 给图里的三种东西各起了名字：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="host 里有两个 client，各连一个 server，模型只连着 host">
<rect x="6.0" y="104.0" width="74.0" height="42.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="43.0" y="130.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="80.0" y1="125.0" x2="118.0" y2="125.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><rect x="118.0" y="16.0" width="186.0" height="218.0" rx="10" style="fill:none;stroke:var(--fg);stroke-width:2.2"/><text x="130.0" y="40.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">host：聊天应用</text><text x="130.0" y="129.0" font-size="14" text-anchor="start" style="fill:var(--muted)">拼请求</text><text x="130.0" y="149.0" font-size="14" text-anchor="start" style="fill:var(--muted)">管权限</text><rect x="204.0" y="62.0" width="88.0" height="42.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="248.0" y="88.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">client 1</text><line x1="292.0" y1="83.0" x2="352.0" y2="83.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><rect x="352.0" y="56.0" width="120.0" height="54.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="412.0" y="80.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">天气 server</text><text x="412.0" y="99.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">本机子进程</text><rect x="204.0" y="158.0" width="88.0" height="42.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="248.0" y="184.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">client 2</text><line x1="292.0" y1="179.0" x2="352.0" y2="179.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><rect x="352.0" y="152.0" width="120.0" height="54.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="412.0" y="176.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">员工手册 server</text><text x="412.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">远程服务</text>
</svg>
<figcaption>图 4　三种角色。看两处：模型只有一根线，连着 host；每个 server 也只有一根线，连着属于它的那个 client。</figcaption>
</figure>

- **host**：用户直接用的那个应用。它就是前几讲说的「程序」，也就是 harness：拼请求、调模型、办便条、管权限。
- **client**：host 里面负责连接的一小块。**每接一个 server，host 就开一个 client**，一对一。图里接了两个，所以有两个 client。
- **server**：提供工具的程序。可以是本机上的一个子进程（天气），也可以是网上的一个服务（员工手册）。子进程就是由 host 启动、归它管的另一个程序。

有两件事要记住：

1. **模型和 server 之间没有线。** 工具调用那一讲说过，模型从来没有碰过天气接口，它只和程序说话。这里还是一样。
2. **server 看不到对话。** 这一条图上画不出来，是规范写明的设计原则：完整的对话留在 host 里，server 只收到办这件事需要的那点信息，也看不到别的 server。天气 server 会收到「上海」两个字，不会知道用户前面聊过什么。

## 一条消息长什么样

client 和 server 之间说话，用的格式叫 **JSON-RPC 2.0**。RPC 是「远程过程调用」的缩写，意思是请另一个程序替我跑一个函数。它 2010 年就有了，规则很少，消息只有三种。

**请求**：请对方做一件事。`method` 是要做的事，`params` 是参数，`id` 是这次请求的编号，由发的人来定。

```json
{ "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": { … } }
```

**响应**：带着**同一个 `id`** 回来，里面是 `result`（办成了）或者 `error`（没办成），二者只有一个。

```json
{ "jsonrpc": "2.0", "id": 2, "result": { … } }
```

**通知**：没有 `id`，意思是「告诉你一声，不用回」。比如 server 办一件慢事的时候，中途报一下进度。

```json
{ "jsonrpc": "2.0", "method": "notifications/progress", "params": { … } }
```

为什么要有 `id`？因为 client 可以不等前一个回来就发下一个。假设它先问上海，编 2 号，紧接着问北京，编 3 号，而北京先查完：

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="两个请求先后发出，响应的顺序反过来，靠编号配对">
<rect x="76.0" y="6.0" width="84.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="118.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">client</text><rect x="330.0" y="6.0" width="84.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="372.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">server</text><line x1="118.0" y1="36.0" x2="118.0" y2="226.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="372.0" y1="36.0" x2="372.0" y2="226.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="124.0" y1="74.0" x2="358.0" y2="74.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M366.0 74.0 L356.9 78.1 L356.9 69.9 z" style="fill:var(--fg)"/><text x="245.0" y="66.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">请求 id 2：查上海</text><line x1="124.0" y1="114.0" x2="358.0" y2="114.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M366.0 114.0 L356.9 118.1 L356.9 109.9 z" style="fill:var(--fg)"/><text x="245.0" y="106.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">请求 id 3：查北京</text><line x1="366.0" y1="166.0" x2="132.0" y2="166.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M124.0 166.0 L133.1 161.9 L133.1 170.1 z" style="fill:var(--ok)"/><text x="245.0" y="158.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">响应 id 3：19 ℃，小雨</text><line x1="366.0" y1="206.0" x2="132.0" y2="206.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M124.0 206.0 L133.1 201.9 L133.1 210.1 z" style="fill:var(--ok)"/><text x="245.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">响应 id 2：24 ℃，多云</text><path d="M112 114 H74 V166 H112" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="67.0" y="145.0" font-size="15" text-anchor="end" style="fill:var(--muted)">3</text><path d="M112 74 H36 V206 H112" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="29.0" y="145.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2</text>
</svg>
<figcaption>图 5　两个请求连着发出去，后发的 3 号先回来（示意）。左边的框线是配对：响应里的 id 和哪个请求相同，就是回答哪个请求。</figcaption>
</figure>

回来的顺序和发出去的顺序反了。client 不靠顺序认，只看 `id`：先到的那条写着 3，就是北京那一问的答案。

## 写一个 server

server 的核心是工具本身，还是那个函数。这里用一张示例城市表代替真的天气接口：

```python
WX = {"上海": (24, "多云", 71), "北京": (19, "小雨", 86), "合肥": (22, "阴", 64),
      "纽约": (8, "晴", 45), "广州": (30, "雷阵雨", 83), "成都": (19, "多云", 78)}

def get_weather(city):
    t, cond, h = WX[city]
    return {"city": city, "temperature": t, "unit": "C", "condition": cond, "humidity": h}
```

外面加一张对照表：对方的 `method` 是什么，就给什么结果。

```python
def handle(method, params):
    if   method == "server/discover": result = DISCOVER                    # 你会什么
    elif method == "tools/list":      result = {"tools": [TOOL], **LIST}   # 有哪些工具
    elif method == "tools/call":      result = call_tool(params)           # 替我跑一个
    elif method == "resources/list":  result = {"resources": [CITIES], **LIST}
    elif method == "resources/read":  result = read_resource(params)
    elif method == "prompts/list":    result = {"prompts": [COMPARE], **LIST}
    elif method == "prompts/get":     result = get_prompt(params)
    else: raise RpcError(-32601, "Method not found", {"method": method})
    return {"resultType": "complete", **result, "_meta": {P + "serverInfo": INFO}}
```

先看前三个分支，这一讲的主线只用到它们；`resources` 和 `prompts` 那四个后面讲。`DISCOVER`、`TOOL`、`LIST` 这些大写的名字是事先写好的数据，里面有什么，接下来会原样出现在报文里（`**LIST` 是把 `LIST` 里的字段并进来）。

剩下的两行也说一下。`else` 是遇到不认识的 `method` 就报错，错误编号后面有一节专门讲。`return` 是给每个结果都加上开头的 `resultType` 和末尾的 `_meta`，`P` 是一串固定的前缀 `io.modelcontextprotocol/`，`INFO` 是这个 server 的名字和版本。

最后是主循环，读一行，回一行：

```python
for line in sys.stdin:                  # 一行就是一条消息
    reply = answer(line)                # 解析、检查 _meta、调 handle、配上 id
    if reply: print(dump(reply), flush=True)
```

`sys.stdin` 是标准输入，`print` 写到标准输出，也就是命令行那一讲说的 0 号口和 1 号口。host 把这个程序当子进程启动，往它的标准输入写一行 JSON，再从标准输出读一行 JSON，一问一答就成了。

server 有了。现在用户打开聊天应用，host 启动这个 server，开始第一步。

## 第一步：问 server 会什么

**host → server**，方法是 `server/discover`：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "server/discover",
  "params": {
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": { "name": "lab-host", "version": "1.0.0" },
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

`jsonrpc`、`id`、`method` 上面见过了。新的是 `_meta`，规范要求**每个请求**都自带这份自我介绍：

- `protocolVersion`：我说的是哪一版 MCP。必填。
- `clientInfo`：我是谁。建议填。
- `clientCapabilities`：除了基本功能，我还会什么，比如能不能替 server 弹窗问用户。必填，空的 `{}` 表示没有额外的。

前面那串 `io.modelcontextprotocol/` 是命名空间，防止和别人自己加的字段重名。

**server → host**，还是 1 号：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "resultType": "complete",
    "supportedVersions": ["2026-07-28"],
    "capabilities": { "tools": {}, "resources": {}, "prompts": {} },
    "instructions": "查询城市当前的天气。能查的城市见 weather://cities。",
    "ttlMs": 3600000,
    "cacheScope": "public",
    "_meta": {
      "io.modelcontextprotocol/serverInfo": { "name": "weather", "version": "0.1.0" }
    }
  }
}
```

逐个看：

- `resultType`：`complete` 表示这就是最终结果。
- `supportedVersions`：我会说这几版。
- `capabilities`：我提供 tools、resources、prompts 三类东西。
- `instructions`：写给模型看的用法说明，host 可以把它放进系统提示。
- `ttlMs` 和 `cacheScope`：这份答案可以存多久、给谁用。$3600000$ ms 是 $3600$ s，也就是 1 小时内不用再问；`public` 表示谁来问都一样。
- `_meta` 里的 `serverInfo`：我是谁。

<figure class="fig">
<svg viewBox="0 0 480 131" role="img" aria-label="host 问 server 会什么，server 回答">
<rect x="8.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="48.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="48.0" y1="36.0" x2="48.0" y2="127.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="192.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="232.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">host</text><line x1="232.0" y1="36.0" x2="232.0" y2="127.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="392.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="432.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">server</text><line x1="432.0" y1="36.0" x2="432.0" y2="127.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="238.0" y1="74.0" x2="418.0" y2="74.0" style="stroke:var(--fg);stroke-width:2.6;fill:none"/><path d="M426.0 74.0 L416.9 78.1 L416.9 69.9 z" style="fill:var(--fg)"/><text x="332.0" y="66.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1　server/discover</text><line x1="426.0" y1="111.0" x2="246.0" y2="111.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M238.0 111.0 L247.1 106.9 L247.1 115.1 z" style="fill:var(--ok)"/><text x="332.0" y="103.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">2　会 tools 等三类</text>
</svg>
<figcaption>图 6　第一步。host 发出 1 号箭头，server 回 2 号箭头。模型还没有出场。</figcaption>
</figure>

这一步可以省。规范要求 server 必须答得出 `server/discover`，但 client 不问也行，直接走第二步。万一版本对不上，server 会在第一个请求上报错，那时再换版本也来得及。

## 第二步：拿工具清单

**host → server**，方法是 `tools/list`。`_meta` 又原样带了一遍：

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/list",
  "params": {
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": { "name": "lab-host", "version": "1.0.0" },
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

**server → host**：

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "resultType": "complete",
    "tools": [
      {
        "name": "get_weather",
        "title": "查天气",
        "description": "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。",
        "inputSchema": {
          "type": "object",
          "properties": {
            "city": { "type": "string", "description": "城市名，例如 北京" }
          },
          "required": ["city"]
        },
        "annotations": { "readOnlyHint": true }
      }
    ],
    "ttlMs": 300000,
    "cacheScope": "public",
    "_meta": {
      "io.modelcontextprotocol/serverInfo": { "name": "weather", "version": "0.1.0" }
    }
  }
}
```

`tools` 里只有一个工具。和工具调用那一讲的定义对着看：`name`、`description` 一字不差，参数的 schema 内容也一样，只是字段名叫 `inputSchema`。多出来两样：

- `title`：给人看的名字，用在界面上。
- `annotations`：server 自己声明的提示，`readOnlyHint: true` 是说「我只读，不改东西」。这句话能不能信，安全那一节再说。

末尾又有一个 `ttlMs`，这次是 $300000$ ms，也就是 $300$ s：清单存满 300 s，就该再问一次。

<figure class="fig">
<svg viewBox="0 0 480 205" role="img" aria-label="host 要工具清单，server 给出 get_weather">
<rect x="8.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="48.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="48.0" y1="36.0" x2="48.0" y2="201.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="192.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="232.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">host</text><line x1="232.0" y1="36.0" x2="232.0" y2="201.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="392.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="432.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">server</text><line x1="432.0" y1="36.0" x2="432.0" y2="201.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="238.0" y1="74.0" x2="418.0" y2="74.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M426.0 74.0 L416.9 78.1 L416.9 69.9 z" style="fill:var(--muted)"/><text x="332.0" y="66.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1　server/discover</text><line x1="426.0" y1="111.0" x2="246.0" y2="111.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M238.0 111.0 L247.1 106.9 L247.1 115.1 z" style="fill:var(--muted)"/><text x="332.0" y="103.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2　会 tools 等三类</text><line x1="238.0" y1="148.0" x2="418.0" y2="148.0" style="stroke:var(--fg);stroke-width:2.6;fill:none"/><path d="M426.0 148.0 L416.9 152.1 L416.9 143.9 z" style="fill:var(--fg)"/><text x="332.0" y="140.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3　tools/list</text><line x1="426.0" y1="185.0" x2="246.0" y2="185.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M238.0 185.0 L247.1 180.9 L247.1 189.1 z" style="fill:var(--ok)"/><text x="332.0" y="177.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">4　有 get_weather</text>
</svg>
<figcaption>图 7　第二步。粗的是新走的两条，灰的是已经走过的。</figcaption>
</figure>

到这里，host 不用改一行代码，就知道了一个新工具的全部信息。以前要手抄进应用的名字、说明、参数，现在是问出来的。

## 第三步：翻译给模型看

模型不认识 MCP，它只认识模型 API 的 `tools` 字段。所以 host 要翻译一遍：

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="MCP 的工具定义翻译成模型 API 的工具定义">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">server 给的（MCP）</text><text x="262.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">发给模型的（Anthropic）</text><rect x="8.0" y="32.0" width="206.0" height="44.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="18.0" y="50.0" font-size="14" text-anchor="start" style="fill:var(--muted)">name</text><text x="18.0" y="68.0" font-size="15" text-anchor="start" style="fill:var(--fg)">get_weather</text><line x1="219.0" y1="54.0" x2="249.0" y2="54.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M257.0 54.0 L247.9 58.1 L247.9 49.9 z" style="fill:var(--fg)"/><rect x="262.0" y="32.0" width="210.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="272.0" y="50.0" font-size="14" text-anchor="start" style="fill:var(--muted)">name</text><text x="272" y="68" font-size="15" style="fill:var(--fg)"><tspan font-weight="600" style="fill:var(--warn)">weather__</tspan>get_weather</text><rect x="8.0" y="84.0" width="206.0" height="44.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="18.0" y="102.0" font-size="14" text-anchor="start" style="fill:var(--muted)">title</text><text x="18.0" y="120.0" font-size="15" text-anchor="start" style="fill:var(--muted)">查天气</text><text x="230.0" y="111.5" font-size="15" text-anchor="start" style="fill:var(--muted)">留在 host 里，不发给模型</text><rect x="8.0" y="136.0" width="206.0" height="44.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="18.0" y="154.0" font-size="14" text-anchor="start" style="fill:var(--muted)">description</text><text x="18.0" y="172.0" font-size="15" text-anchor="start" style="fill:var(--fg)">查询某个城市当前的 …</text><line x1="219.0" y1="158.0" x2="249.0" y2="158.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M257.0 158.0 L247.9 162.1 L247.9 153.9 z" style="fill:var(--fg)"/><rect x="262.0" y="136.0" width="210.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="272.0" y="154.0" font-size="14" text-anchor="start" style="fill:var(--muted)">description</text><text x="272.0" y="172.0" font-size="15" text-anchor="start" style="fill:var(--fg)">一字不改</text><rect x="8.0" y="188.0" width="206.0" height="44.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="18.0" y="206.0" font-size="14" text-anchor="start" style="fill:var(--muted)">inputSchema</text><text x="18.0" y="224.0" font-size="15" text-anchor="start" style="fill:var(--fg)">city：字符串，必填</text><line x1="219.0" y1="210.0" x2="249.0" y2="210.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M257.0 210.0 L247.9 214.1 L247.9 205.9 z" style="fill:var(--fg)"/><rect x="262.0" y="188.0" width="210.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="272.0" y="206.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--warn)">input_schema</text><text x="272.0" y="224.0" font-size="15" text-anchor="start" style="fill:var(--fg)">一字不改</text><rect x="8.0" y="240.0" width="206.0" height="44.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="18.0" y="258.0" font-size="14" text-anchor="start" style="fill:var(--muted)">annotations</text><text x="18.0" y="276.0" font-size="15" text-anchor="start" style="fill:var(--muted)">readOnlyHint: true</text><text x="230.0" y="267.5" font-size="15" text-anchor="start" style="fill:var(--muted)">留在 host 里，不发给模型</text>
</svg>
<figcaption>图 8　第三步，host 做的翻译。橙色是改动的地方：名字加前缀，inputSchema 换个写法；另外两样不发。</figcaption>
</figure>

一共三处变化。

1. **名字加前缀。** 工具名只要求在同一个 server 里不重复。如果天气 server 和员工手册 server 都有一个叫 `search` 的工具，模型写「我要调 `search`」，host 就不知道该找谁。所以把 server 的代号拼在前面，变成 `weather__get_weather`。代号要由 host 或用户在接上它的时候起，不要照抄 `serverInfo` 里的名字，因为两个 server 可能给自己起一样的名字（这里只是刚好都叫 `weather`）。规范建议加前缀，具体怎么拼由 host 定，比如 Claude Code 会写成 `mcp__weather__get_weather`。
2. **`inputSchema` 换成 `input_schema`**，这是 Anthropic 的写法，里面的内容不动。
3. **`title` 和 `annotations` 不发**，它们是给界面和 host 看的。

## 第四步：模型写便条

**host → 模型**。这是模型 API 的请求，不是 MCP 了：

```json
{
  "model": "claude-sonnet-5-6",
  "max_tokens": 1024,
  "tools": [
    {
      "name": "weather__get_weather",
      "description": "查询某个城市当前的天气，返回温度、天气现象和湿度。city 用中文城市名。",
      "input_schema": {
        "type": "object",
        "properties": {
          "city": { "type": "string", "description": "城市名，例如 北京" }
        },
        "required": ["city"]
      }
    }
  ],
  "messages": [
    { "role": "user", "content": "上海现在天气怎么样？" }
  ]
}
```

**模型 → host**：

```json
{
  "role": "assistant",
  "content": [
    {
      "type": "tool_use",
      "id": "toolu_01A09q90qw90lq917835lq9",
      "name": "weather__get_weather",
      "input": { "city": "上海" }
    }
  ],
  "stop_reason": "tool_use"
}
```

除了工具名前面多了 `weather__`（模型名也换成了现在的版本），和工具调用那一讲的两段报文一样。模型写的便条和最后的回答都是沿用的例子，没有真的去调模型 API；真跑出来的是 server 那一侧。

<figure class="fig">
<svg viewBox="0 0 480 279" role="img" aria-label="host 把问题和工具发给模型，模型写出便条">
<rect x="8.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="48.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="48.0" y1="36.0" x2="48.0" y2="275.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="192.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="232.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">host</text><line x1="232.0" y1="36.0" x2="232.0" y2="275.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="392.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="432.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">server</text><line x1="432.0" y1="36.0" x2="432.0" y2="275.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="238.0" y1="74.0" x2="418.0" y2="74.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M426.0 74.0 L416.9 78.1 L416.9 69.9 z" style="fill:var(--muted)"/><text x="332.0" y="66.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1　server/discover</text><line x1="426.0" y1="111.0" x2="246.0" y2="111.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M238.0 111.0 L247.1 106.9 L247.1 115.1 z" style="fill:var(--muted)"/><text x="332.0" y="103.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2　会 tools 等三类</text><line x1="238.0" y1="148.0" x2="418.0" y2="148.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M426.0 148.0 L416.9 152.1 L416.9 143.9 z" style="fill:var(--muted)"/><text x="332.0" y="140.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3　tools/list</text><line x1="426.0" y1="185.0" x2="246.0" y2="185.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M238.0 185.0 L247.1 180.9 L247.1 189.1 z" style="fill:var(--muted)"/><text x="332.0" y="177.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4　有 get_weather</text><line x1="226.0" y1="222.0" x2="62.0" y2="222.0" style="stroke:var(--fg);stroke-width:2.6;fill:none"/><path d="M54.0 222.0 L63.1 217.9 L63.1 226.1 z" style="fill:var(--fg)"/><text x="140.0" y="214.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">5　问题 + tools</text><line x1="54.0" y1="259.0" x2="218.0" y2="259.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M226.0 259.0 L216.9 263.1 L216.9 254.9 z" style="fill:var(--accent)"/><text x="140.0" y="251.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">6　便条</text>
</svg>
<figcaption>图 9　第四步。这两条走在左边，是模型 API 的报文，和 MCP 无关。</figcaption>
</figure>

<details class="pause"><summary>停一下：如果把天气 server 拆掉，换回程序里的一个普通函数，模型读到的东西会有什么变化？</summary>

没有实质变化。模型读到的是 `tools` 里的名字、说明、参数。这些文字是从 server 问来的，还是程序员写死在代码里的，它看不出来。最多是名字不再需要前缀。

所以「什么时候调、调哪个、参数填什么」全部还是工具调用那一讲的内容。MCP 只回答另一个问题：这些工具从哪里来，便条写好以后送到哪里去。

</details>

## 第五步：翻译成 `tools/call`

host 拿到便条，做三件事：

1. 把名字从 `__` 处拆开。前半 `weather` 决定找哪个 client，后半 `get_weather` 是 server 认得的名字。
2. 把便条里的 `input` 原样放进 `arguments`。
3. 给请求编一个新的号，3 号。便条的编号 `toolu_…` 属于和模型的对话，3 号属于和 server 的往来，是两套编号，host 记下它们的对应关系。

发出去之前，还要过一遍 Harness 那一讲的权限检查。查天气只读，代码又是自己写的，放行。

**host → server**：

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "get_weather",
    "arguments": { "city": "上海" },
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": { "name": "lab-host", "version": "1.0.0" },
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

**server → host**：

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "resultType": "complete",
    "content": [
      {
        "type": "text",
        "text": "{\"city\": \"上海\", \"temperature\": 24, \"unit\": \"C\", \"condition\": \"多云\", \"humidity\": 71}"
      }
    ],
    "isError": false,
    "_meta": {
      "io.modelcontextprotocol/serverInfo": { "name": "weather", "version": "0.1.0" }
    }
  }
}
```

`content` 是一个数组，每一项是一块内容，可以是文字，也可以是图片、音频。这里只有一块文字，就是 `get_weather("上海")` 返回的那段 JSON。`isError: false` 表示工具跑成了。

<figure class="fig">
<svg viewBox="0 0 480 353" role="img" aria-label="host 把便条翻译成 tools/call，server 返回结果">
<rect x="8.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="48.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="48.0" y1="36.0" x2="48.0" y2="349.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="192.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="232.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">host</text><line x1="232.0" y1="36.0" x2="232.0" y2="349.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="392.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="432.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">server</text><line x1="432.0" y1="36.0" x2="432.0" y2="349.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="238.0" y1="74.0" x2="418.0" y2="74.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M426.0 74.0 L416.9 78.1 L416.9 69.9 z" style="fill:var(--muted)"/><text x="332.0" y="66.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1　server/discover</text><line x1="426.0" y1="111.0" x2="246.0" y2="111.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M238.0 111.0 L247.1 106.9 L247.1 115.1 z" style="fill:var(--muted)"/><text x="332.0" y="103.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2　会 tools 等三类</text><line x1="238.0" y1="148.0" x2="418.0" y2="148.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M426.0 148.0 L416.9 152.1 L416.9 143.9 z" style="fill:var(--muted)"/><text x="332.0" y="140.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3　tools/list</text><line x1="426.0" y1="185.0" x2="246.0" y2="185.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M238.0 185.0 L247.1 180.9 L247.1 189.1 z" style="fill:var(--muted)"/><text x="332.0" y="177.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4　有 get_weather</text><line x1="226.0" y1="222.0" x2="62.0" y2="222.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M54.0 222.0 L63.1 217.9 L63.1 226.1 z" style="fill:var(--muted)"/><text x="140.0" y="214.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">5　问题 + tools</text><line x1="54.0" y1="259.0" x2="218.0" y2="259.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M226.0 259.0 L216.9 263.1 L216.9 254.9 z" style="fill:var(--muted)"/><text x="140.0" y="251.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">6　便条</text><line x1="238.0" y1="296.0" x2="418.0" y2="296.0" style="stroke:var(--fg);stroke-width:2.6;fill:none"/><path d="M426.0 296.0 L416.9 300.1 L416.9 291.9 z" style="fill:var(--fg)"/><text x="332.0" y="288.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">7　tools/call 上海</text><line x1="426.0" y1="333.0" x2="246.0" y2="333.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M238.0 333.0 L247.1 328.9 L247.1 337.1 z" style="fill:var(--ok)"/><text x="332.0" y="325.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">8　24 ℃，多云 …</text>
</svg>
<figcaption>图 10　第五步。便条从左边来，请求往右边去，中间的翻译是 host 做的。</figcaption>
</figure>

## 第六步：结果交回模型

host 把 `content` 里的文字拿出来，按记下的对应关系填上便条的编号，做成 `tool_result`。

**host → 模型**，接在前面的消息后面一起发：

```json
{
  "role": "user",
  "content": [
    {
      "type": "tool_result",
      "tool_use_id": "toolu_01A09q90qw90lq917835lq9",
      "content": "{\"city\": \"上海\", \"temperature\": 24, \"unit\": \"C\", \"condition\": \"多云\", \"humidity\": 71}"
    }
  ]
}
```

**模型 → host**：「上海现在多云，气温 24 ℃，相对湿度 71%。」

<figure class="fig">
<svg viewBox="0 0 480 427" role="img" aria-label="结果交回模型，模型写出最终回答，全程共十步">
<rect x="8.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="48.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="48.0" y1="36.0" x2="48.0" y2="423.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="192.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="232.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">host</text><line x1="232.0" y1="36.0" x2="232.0" y2="423.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="392.0" y="6.0" width="80.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="432.0" y="26.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">server</text><line x1="432.0" y1="36.0" x2="432.0" y2="423.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="238.0" y1="74.0" x2="418.0" y2="74.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M426.0 74.0 L416.9 78.1 L416.9 69.9 z" style="fill:var(--muted)"/><text x="332.0" y="66.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1　server/discover</text><line x1="426.0" y1="111.0" x2="246.0" y2="111.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M238.0 111.0 L247.1 106.9 L247.1 115.1 z" style="fill:var(--muted)"/><text x="332.0" y="103.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2　会 tools 等三类</text><line x1="238.0" y1="148.0" x2="418.0" y2="148.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M426.0 148.0 L416.9 152.1 L416.9 143.9 z" style="fill:var(--muted)"/><text x="332.0" y="140.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">3　tools/list</text><line x1="426.0" y1="185.0" x2="246.0" y2="185.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M238.0 185.0 L247.1 180.9 L247.1 189.1 z" style="fill:var(--muted)"/><text x="332.0" y="177.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4　有 get_weather</text><line x1="226.0" y1="222.0" x2="62.0" y2="222.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M54.0 222.0 L63.1 217.9 L63.1 226.1 z" style="fill:var(--muted)"/><text x="140.0" y="214.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">5　问题 + tools</text><line x1="54.0" y1="259.0" x2="218.0" y2="259.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M226.0 259.0 L216.9 263.1 L216.9 254.9 z" style="fill:var(--muted)"/><text x="140.0" y="251.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">6　便条</text><line x1="238.0" y1="296.0" x2="418.0" y2="296.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M426.0 296.0 L416.9 300.1 L416.9 291.9 z" style="fill:var(--muted)"/><text x="332.0" y="288.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">7　tools/call 上海</text><line x1="426.0" y1="333.0" x2="246.0" y2="333.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M238.0 333.0 L247.1 328.9 L247.1 337.1 z" style="fill:var(--muted)"/><text x="332.0" y="325.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8　24 ℃，多云 …</text><line x1="226.0" y1="370.0" x2="62.0" y2="370.0" style="stroke:var(--fg);stroke-width:2.6;fill:none"/><path d="M54.0 370.0 L63.1 365.9 L63.1 374.1 z" style="fill:var(--fg)"/><text x="140.0" y="362.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">9　tool_result</text><line x1="54.0" y1="407.0" x2="218.0" y2="407.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M226.0 407.0 L216.9 411.1 L216.9 402.9 z" style="fill:var(--accent)"/><text x="140.0" y="399.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">10　最终回答</text>
</svg>
<figcaption>图 11　第六步，也是整条路的全图。右半边 6 条是 MCP 的消息，左半边 4 条是模型 API 的消息，两边只在 host 这条竖线上碰头。</figcaption>
</figure>

十步走完。右半边 6 条是 MCP 的消息，3 问 3 答；左半边 4 条是模型 API 的消息。换一个 server，右半边的格式不变；换一家模型，只动左半边和 host 的翻译。

<details class="pause"><summary>停一下：每个 MCP 请求都带着一大段 <code>_meta</code>，这些字会算进模型的 token 吗？</summary>

不会。看图 11，带 `_meta` 的消息都在右半边，走的是 host 和 server 之间，模型从来没读过。在这次对话里，从 MCP 这条路进入模型上下文的，只有经过翻译的三样：工具定义（64 个 token）、便条（39 个）、结果的文字（31 个）。（如果 host 把第一步拿到的 `instructions` 也放进系统提示，那几句话也要算。）

但工具定义那 64 个是每次请求都要付的。接上的 server 越多，工具越多，这笔开销越大。Harness 那一讲说的「先给目录，用到再展开」，就是用来应付这件事的。（token 数是把紧凑的 JSON 用实验页的 o200k 分词器数的。）

</details>

## 为什么每个请求都要自我介绍

`_meta` 在三个请求里一字不差地重复了三遍。只说一次不行吗？

2025-11-25 及以前的版本就是只说一次。连接建立后先**握手**：client 发 `initialize`，报上版本和能力；server 回自己的版本和能力；client 再发一条 `notifications/initialized` 通知，说「好了」。之后的请求就不再重复。走网络时，server 还可以在握手时发一个**会话编号**，后面的请求带上编号，server 凭它想起「这是刚才那一位」。

算一算这样省了多少。用同一个 server 把两种走法都跑一遍，数一数线上一共走了多少字节（B），每条消息写成紧凑的一行，算上行尾的换行。旧版握手三条一共：

$$
158 + 259 + 55 = 472\ \text{B}
$$

新版没有这 472 B，但每个请求都要多带一份 `_meta`。同一个 `tools/call`，新版 297 B，旧版 109 B，相差：

$$
297 - 109 = 188\ \text{B}
$$

发几个请求，就多几个 188 B。2 个请求和 3 个请求正好落在 472 的两边：

$$
\begin{aligned}
2 \times 188 &= 376 < 472 \\
3 \times 188 &= 564 > 472
\end{aligned}
$$

所以握手之后只要发到第 3 个请求，新版累计发的字节就比旧版多了（响应里也多了几个字段，这里没算）。它不是为了省字节，而是为了**换一台机器也能接**。

一个远程 server 用的人多了，就要同时开好几台机器，前面放一个负载均衡，把请求轮流分出去。按这个规则推算两台机器的情形，握手之后再发 6 个请求：

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="旧版请求落到没有会话记录的机器上会失败，新版落到哪台都成功">
<text x="8.0" y="18.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">旧版：请求只带会话编号</text><text x="151.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">握手</text><text x="201.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="251.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="301.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="351.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="401.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="451.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><rect x="6.0" y="50.0" width="468.0" height="40.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="16.0" y="67.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">机器 A</text><text x="16.0" y="84.0" font-size="13" text-anchor="start" style="fill:var(--ok)">记得会话 1868</text><circle cx="151.0" cy="70.0" r="15.5" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="151.0" y="74.5" font-size="13" text-anchor="middle" style="fill:var(--fg)">建</text><circle cx="251.0" cy="70.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="251.0" y="74.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text><circle cx="351.0" cy="70.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="351.0" y="74.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text><circle cx="451.0" cy="70.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="451.0" y="74.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text><rect x="6.0" y="94.0" width="468.0" height="40.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="16.0" y="111.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">机器 B</text><text x="16.0" y="128.0" font-size="13" text-anchor="start" style="fill:var(--muted)">没有记录</text><circle cx="201.0" cy="114.0" r="15.5" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="201.0" y="118.5" font-size="13" text-anchor="middle" style="fill:var(--warn)">404</text><circle cx="301.0" cy="114.0" r="15.5" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="301.0" y="118.5" font-size="13" text-anchor="middle" style="fill:var(--warn)">404</text><circle cx="401.0" cy="114.0" r="15.5" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="401.0" y="118.5" font-size="13" text-anchor="middle" style="fill:var(--warn)">404</text><text x="8.0" y="170.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">新版：每个请求自带版本和能力</text><text x="201.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="251.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="301.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="351.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="401.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="451.0" y="194.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><rect x="6.0" y="202.0" width="468.0" height="40.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="16.0" y="228.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">机器 A</text><circle cx="201.0" cy="222.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="201.0" y="226.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text><circle cx="301.0" cy="222.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="301.0" y="226.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text><circle cx="401.0" cy="222.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="401.0" y="226.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text><rect x="6.0" y="246.0" width="468.0" height="40.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="16.0" y="272.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">机器 B</text><circle cx="251.0" cy="266.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="251.0" y="270.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text><circle cx="351.0" cy="266.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="351.0" y="270.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text><circle cx="451.0" cy="266.0" r="15.5" style="stroke:var(--ok);stroke-width:2;fill:none"/><text x="451.0" y="270.5" font-size="13" text-anchor="middle" style="fill:var(--ok)">200</text>
</svg>
<figcaption>图 12　两台机器轮流接请求（按轮流分配推算），横着数是第几个请求。旧版落在 B 上的 3 个全部 404，因为握手是和 A 做的；新版落在哪台都行。</figcaption>
</figure>

旧版的握手落在机器 A，会话编号（图里是 1868）记在 A 的内存里。第 1 个请求轮到 B，B 查不到这个编号，只能回 404，意思是「没有这个会话」，client 就得重新握手。要让旧版正常工作，要么让负载均衡把同一个会话总送到同一台机器，要么让所有机器共用一份会话记录，都是额外的麻烦。

新版的请求自己带齐了版本和能力，server 不用记得任何事，哪台都能办，哪台重启了也没关系。这就是 HTTP 那一讲说的**无状态**。多出来的 188 B，换的就是这个。

如果一件事确实要跨好几次调用，比如购物车，做法是把编号变成普通的参数：第一次调用返回「购物车编号是 …」，模型在后面的便条里把它填进去。编号在明面上，谁都看得见。

## 送信的两种方式

JSON-RPC 只规定一条消息怎么写，没规定怎么送。MCP 定了两种标准的送法。

<figure class="fig">
<svg viewBox="0 0 480 294" role="img" aria-label="stdio 与 Streamable HTTP 两种传输">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">stdio：server 是 host 的子进程</text><rect x="6.0" y="30.0" width="468.0" height="112.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="18.0" y="134.0" font-size="14" text-anchor="start" style="fill:var(--muted)">同一台电脑</text><rect x="24.0" y="52.0" width="90.0" height="58.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="69.0" y="86.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">client</text><rect x="366.0" y="52.0" width="94.0" height="58.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="413.0" y="86.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">server</text><line x1="120.0" y1="66.0" x2="352.0" y2="66.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M360.0 66.0 L350.9 70.1 L350.9 61.9 z" style="fill:var(--fg)"/><text x="240.0" y="58.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">stdin：一行一条请求</text><line x1="360.0" y1="98.0" x2="128.0" y2="98.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M120.0 98.0 L129.1 93.9 L129.1 102.1 z" style="fill:var(--ok)"/><text x="240.0" y="90.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">stdout：一行一条响应</text><text x="413.0" y="132.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">日志写 stderr</text><text x="8.0" y="178.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">Streamable HTTP：server 是一个网址</text><rect x="6.0" y="190.0" width="128.0" height="96.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.5"/><rect x="24.0" y="206.0" width="90.0" height="58.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="69.0" y="240.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">client</text><text x="18.0" y="280.0" font-size="14" text-anchor="start" style="fill:var(--muted)">你的电脑</text><rect x="348.0" y="190.0" width="126.0" height="96.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.5"/><rect x="364.0" y="206.0" width="94.0" height="58.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="411.0" y="240.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">server</text><text x="360.0" y="280.0" font-size="14" text-anchor="start" style="fill:var(--muted)">远程机器</text><line x1="140.0" y1="220.0" x2="334.0" y2="220.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M342.0 220.0 L332.9 224.1 L332.9 215.9 z" style="fill:var(--fg)"/><text x="241.0" y="212.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">POST /mcp + 请求头</text><line x1="342.0" y1="254.0" x2="148.0" y2="254.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M140.0 254.0 L149.1 249.9 L149.1 258.1 z" style="fill:var(--ok)"/><text x="241.0" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">200：JSON 或 SSE</text>
</svg>
<figcaption>图 13　两种送法。箭头里装的是同一条 JSON-RPC 消息，变的只是外面那一层。</figcaption>
</figure>

**stdio**：就是前面用的那种。host 把 server 当子进程启动，标准输入送请求，标准输出收响应。一行就是一条消息，所以消息内部不能换行。第五步的请求在线上其实是这样一行：

```
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_weather","arguments":{"city":"上海"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"lab-host","version":"1.0.0"},"io.modelcontextprotocol/clientCapabilities":{}}}}
```

标准输出只能写 MCP 消息，日志要写到标准错误（stderr），否则一行多余的 `print` 就会让 client 读不懂。它适合要碰本机文件、本机命令的工具。

**Streamable HTTP**：server 是一个网络服务，只有一个网址，每条消息发一次 POST。把同一个 server 换成 HTTP 方式启动，第五步的请求变成：

```
POST /mcp HTTP/1.1
Host: mcp.example.com
Content-Type: application/json
Accept: application/json, text/event-stream
MCP-Protocol-Version: 2026-07-28
Mcp-Method: tools/call
Mcp-Name: get_weather
Content-Length: 296

{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_weather","arguments":{"city":"上海"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"lab-host","version":"1.0.0"},"io.modelcontextprotocol/clientCapabilities":{}}}}
```

最后一行和上面 stdio 那一行**一个字节都不差**，都是 296 B（stdio 在行尾再加一个换行），多的是 224 B 的请求头。其中三个是 MCP 规定的，都是从消息体里抄出来的：版本、方法、工具名。这样路上的网关（夹在中间、负责转发请求的服务器）不用拆开 JSON，看一眼请求头就能按工具分流、限速。server 会核对抄得对不对，把 `Mcp-Name` 故意写成别的名字，它就回 400 和 `-32020`，消息是：

```
Header mismatch: Mcp-Name header value 'get_forecast' does not match body value 'get_weather'
```

响应可以是一段 JSON，也可以是一条 SSE 流：先推几条进度通知，最后推结果。SSE 是「一个迟迟不结束的 HTTP 响应，服务器往里一段段写」，流式输出那一讲专门讲。（更早的 MCP 还有一种叫 HTTP+SSE 的送法，名字很像，已经弃用了。）

需要登录的远程 server，规范给出的办法是走 OAuth，用户在网页上点同意，不用把密码交给 host。

## 出错了，谁来改

同样是没查到天气，下面两种情况完全不同。

**第一种**：host 忘了去掉前缀，直接把 `weather__get_weather` 发给了 server。server 没有这个工具：

```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "error": {
    "code": -32602,
    "message": "Unknown tool: weather__get_weather"
  }
}
```

这叫**协议错误**，走 `error`。毛病在请求本身，是 host 的代码写错了，模型再聪明也改不了。（server 自己中途出了内部故障，也走这一种。）

**第二种**：用户问杭州，而示例表里没有杭州：

```json
{
  "jsonrpc": "2.0",
  "id": 5,
  "result": {
    "resultType": "complete",
    "content": [
      {
        "type": "text",
        "text": "没有「杭州」的数据。能查的城市：上海、北京、合肥、纽约、广州、成都。"
      }
    ],
    "isError": true,
    "_meta": {
      "io.modelcontextprotocol/serverInfo": { "name": "weather", "version": "0.1.0" }
    }
  }
}
```

这叫**工具执行错误**。它走的是 `result`，只是 `isError` 变成了 `true`。请求没有毛病，是事情没办成。host 把这段文字放进 `tool_result`，加上 `is_error: true` 交给模型。模型读到「能查的城市：上海、北京、合肥 …」，就可以告诉用户查不到，或者换一个城市再试。

<figure class="fig">
<svg viewBox="0 0 480 278" role="img" aria-label="协议错误走 error，工具执行错误走 result 加 isError">
<rect x="150.0" y="6.0" width="180.0" height="34.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="240.0" y="28.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">一条 tools/call</text><line x1="240.0" y1="40.0" x2="240.0" y2="54.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M240.0 62.0 L235.9 52.9 L244.1 52.9 z" style="fill:var(--fg)"/><rect x="130.0" y="62.0" width="220.0" height="36.0" rx="18" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="240.0" y="86.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">请求本身有没有毛病？</text><path d="M130 80 H72 V150" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><line x1="72.0" y1="140.0" x2="72.0" y2="154.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M72.0 162.0 L67.9 152.9 L76.1 152.9 z" style="fill:var(--warn)"/><text x="96.0" y="72.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">有</text><line x1="240.0" y1="98.0" x2="240.0" y2="118.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M240.0 126.0 L235.9 116.9 L244.1 116.9 z" style="fill:var(--fg)"/><text x="250.0" y="117.0" font-size="15" text-anchor="start" style="fill:var(--muted)">没有</text><rect x="164.0" y="126.0" width="152.0" height="36.0" rx="18" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="240.0" y="150.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">工具跑成了吗？</text><line x1="240.0" y1="162.0" x2="240.0" y2="188.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M240.0 196.0 L235.9 186.9 L244.1 186.9 z" style="fill:var(--warn)"/><text x="250.0" y="184.0" font-size="15" text-anchor="start" style="fill:var(--warn)">没有</text><path d="M316 144 H410 V186" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><line x1="410.0" y1="176.0" x2="410.0" y2="188.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M410.0 196.0 L405.9 186.9 L414.1 186.9 z" style="fill:var(--ok)"/><text x="360.0" y="136.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">跑成了</text><rect x="8.0" y="162.0" width="128.0" height="88.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="72.0" y="188.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">error</text><text x="72.0" y="211.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">工具名不存在 …</text><text x="72.0" y="236.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">改 host 的代码</text><rect x="152.0" y="196.0" width="178.0" height="74.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="241.0" y="219.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">result，isError: true</text><text x="241.0" y="240.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">没有杭州的数据 …</text><text x="241.0" y="261.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">交给模型，改了再试</text><rect x="346.0" y="196.0" width="128.0" height="74.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="410.0" y="219.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">result</text><text x="410.0" y="240.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">24 ℃，多云 …</text><text x="410.0" y="261.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">模型接着回答</text>
</svg>
<figcaption>图 14　同样是没查到天气，出错的地方不同，走的路也不同。看每个框最下面一行灰字：接下来谁动手。</figcaption>
</figure>

参数不合 schema（比如 `city` 填了数字 21）也算第二种，因为参数是模型填的，模型能改。所以写 server 的人要把错误说明写成**给模型看的话**：哪里不对，可以怎么改。

协议错误用编号区分，常见的几个：

| 编号 | 意思 |
| --- | --- |
| `-32601` | 没有这个方法 |
| `-32602` | `params` 不对：工具或资源不存在、缺 `_meta`。工具自己的 `arguments` 填错不算，那是第二种 |
| `-32603` | server 自己出了内部错误 |
| `-32020` | 请求头和消息体对不上（只有 HTTP） |
| `-32022` | 不支持这个协议版本 |

<details class="pause"><summary>停一下：host 用了 server 不支持的协议版本，会收到哪一种错？这个错该交给模型吗？</summary>

收到协议错误，编号 `-32022`，`data` 里还列着 server 支持哪些版本。这是请求本身的问题。

不该交给模型。host 从列表里挑一个自己也会的版本，重发一次就行；没有共同的版本，就告诉用户「这个 server 接不上」。模型在这件事上什么都做不了。

</details>

## 不只有工具

第一步里，server 说自己有三类东西：tools、resources、prompts。前面只用了 tools。三类的区别在于**谁决定用它**：

<figure class="fig">
<svg viewBox="0 0 480 214" role="img" aria-label="工具由模型决定用不用，资源由 host 决定，提示模板由用户决定">
<rect x="146.0" y="8.0" width="62.0" height="198.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="177.0" y="112.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">host</text><rect x="6.0" y="8.0" width="66.0" height="54.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="39.0" y="40.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="77.0" y1="40.0" x2="133.0" y2="40.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M141.0 40.0 L131.9 44.1 L131.9 35.9 z" style="fill:var(--accent)"/><text x="109.0" y="31.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">写便条</text><line x1="213.0" y1="40.0" x2="313.0" y2="40.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M321.0 40.0 L311.9 44.1 L311.9 35.9 z" style="fill:var(--fg)"/><text x="266.0" y="31.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">tools/call</text><rect x="326.0" y="8.0" width="148.0" height="54.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="337.0" y="31.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">get_weather</text><text x="337.0" y="52.0" font-size="14" text-anchor="start" style="fill:var(--muted)">工具：查天气</text><line x1="213.0" y1="112.0" x2="313.0" y2="112.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M321.0 112.0 L311.9 116.1 L311.9 107.9 z" style="fill:var(--fg)"/><text x="266.0" y="103.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">resources/read</text><rect x="326.0" y="80.0" width="148.0" height="54.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="337.0" y="103.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">weather://cities</text><text x="337.0" y="124.0" font-size="14" text-anchor="start" style="fill:var(--muted)">资源：城市清单</text><rect x="6.0" y="152.0" width="66.0" height="54.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="39.0" y="184.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted)">用户</text><line x1="77.0" y1="184.0" x2="133.0" y2="184.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M141.0 184.0 L131.9 188.1 L131.9 179.9 z" style="fill:var(--muted)"/><text x="109.0" y="175.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">选模板</text><line x1="213.0" y1="184.0" x2="313.0" y2="184.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M321.0 184.0 L311.9 188.1 L311.9 179.9 z" style="fill:var(--fg)"/><text x="266.0" y="175.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">prompts/get</text><rect x="326.0" y="152.0" width="148.0" height="54.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="337.0" y="175.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">compare</text><text x="337.0" y="196.0" font-size="14" text-anchor="start" style="fill:var(--muted)">模板：比较两城</text><text x="73.0" y="111.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">host 自己决定</text>
</svg>
<figcaption>图 15　同一个天气 server 的三类能力。左边是「谁决定用它」，但和 server 说话的始终是 host。</figcaption>
</figure>

- **tools，模型决定。** 模型读完问题，自己判断要不要写便条。
- **resources，应用决定。** 是只读的资料，每份有一个地址（URI）。天气 server 的 `weather://cities` 是能查的城市清单。host 用 `resources/read` 读回来，自己决定放不放进上下文，常见的做法是在界面上让用户勾选。
- **prompts，用户决定。** 是预先写好的提示模板，常常显示成斜杠命令。用户选「比较两个城市」，填上海和北京，host 用 `prompts/get` 换回一段填好的提问，当作用户的话发给模型。**server → host**：

```json
{
  "jsonrpc": "2.0",
  "id": 6,
  "result": {
    "resultType": "complete",
    "description": "比较两个城市现在的天气",
    "messages": [
      {
        "role": "user",
        "content": {
          "type": "text",
          "text": "比较上海和北京现在的天气：分别用 get_weather 查，再说哪个更热、差几度。"
        }
      }
    ],
    "_meta": {
      "io.modelcontextprotocol/serverInfo": { "name": "weather", "version": "0.1.0" }
    }
  }
}
```

不是每个 host 都支持全部三类。比如 Anthropic 的 API 也能替你当 client，直接去连一个远程 server，它目前就只支持 tools。

还有一种反过来的情况：server 办到一半，缺一样只有用户知道的信息，比如「你的代码仓库用户名是什么」。它不能主动给 client 发请求，办法是把这次的 `resultType` 写成 `input_required`，附上要问的问题；host 问过用户，带着答案、换一个新的 `id`，把原来的请求再发一次。

要跑很久的工具，还有一个官方的 Tasks 扩展。双方都支持的话，server 可以把 `resultType` 写成 `task`，先回一个任务编号，client 过一会儿再凭编号来问。《工具要跑二十分钟，谁来等》那一讲细说。

## 接上一个 server 之前

到这里都在讲怎么接上。接上之后，另一件事同样重要：本机的 server 是一个**普通的程序**，用你的账号在跑。你的账号能读的文件，它默认都能读；能上的网，它也能上。协议里没有任何东西拦着它。

所以防护要由你和 host 来做，一共四道。

**一、装之前，看来路。** 能不能找到源代码，是谁在维护；包名是不是一字不差；装的是固定的版本，不是「永远最新」。

**二、跑的时候，只给够用的。** 这一道最管用。放进容器里跑（容器是给程序隔出来的一小块环境，它默认看不到外面的文件），只挂它要用的那个文件夹，能只读就只读；不需要联网的就断网；要用密钥的，给它单独发一把权限最小的。查天气的 server 本来就不该拿得到你的文件，拿不到，就谈不上泄露。这样的隔离靠什么拦得住，《沙箱》那一讲拆开讲。

**三、每次调用，分级审批。** 规范的建议是：始终有人在场，能拒绝任何一次工具调用。但问多少次合适？拿一个示意的任务「修 bug 并开 PR」数一数，模型一共调 10 次工具，5 次只读，5 次是写文件或跑命令：

<figure class="fig">
<svg viewBox="0 0 480 174" role="img" aria-label="同一个任务的十次调用，在三种审批策略下各要问几次">
<text x="8.0" y="26.0" font-size="14" text-anchor="start" style="fill:var(--muted)">10 次调用</text><text x="145.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">读</text><text x="179.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">读</text><text x="213.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">读</text><text x="247.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">读</text><text x="281.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">读</text><text x="315.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">跑</text><text x="349.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">写</text><text x="383.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">写</text><text x="417.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">跑</text><text x="451.0" y="26.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">写</text><rect x="4.0" y="40.0" width="472.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="14.0" y="64.0" font-size="16" text-anchor="start" style="fill:var(--fg)">全部自动</text><circle cx="145.0" cy="58" r="3.5" style="fill:var(--line)"/><circle cx="179.0" cy="58" r="3.5" style="fill:var(--line)"/><circle cx="213.0" cy="58" r="3.5" style="fill:var(--line)"/><circle cx="247.0" cy="58" r="3.5" style="fill:var(--line)"/><circle cx="281.0" cy="58" r="3.5" style="fill:var(--line)"/><circle cx="315.0" cy="58" r="5" style="fill:var(--warn)"/><circle cx="349.0" cy="58" r="5" style="fill:var(--warn)"/><circle cx="383.0" cy="58" r="5" style="fill:var(--warn)"/><circle cx="417.0" cy="58" r="5" style="fill:var(--warn)"/><circle cx="451.0" cy="58" r="5" style="fill:var(--warn)"/><rect x="4.0" y="84.0" width="472.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="14.0" y="108.0" font-size="16" text-anchor="start" style="fill:var(--fg)">写和跑才问</text><circle cx="145.0" cy="102" r="3.5" style="fill:var(--line)"/><circle cx="179.0" cy="102" r="3.5" style="fill:var(--line)"/><circle cx="213.0" cy="102" r="3.5" style="fill:var(--line)"/><circle cx="247.0" cy="102" r="3.5" style="fill:var(--line)"/><circle cx="281.0" cy="102" r="3.5" style="fill:var(--line)"/><rect x="304.0" y="91.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="315.0" y="107.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="338.0" y="91.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="349.0" y="107.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="372.0" y="91.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="383.0" y="107.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="406.0" y="91.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="417.0" y="107.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="440.0" y="91.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="451.0" y="107.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="4.0" y="128.0" width="472.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="14.0" y="152.0" font-size="16" text-anchor="start" style="fill:var(--fg)">全部都问</text><rect x="134.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="145.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="168.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="179.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="202.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="213.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="236.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="247.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="270.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="281.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="304.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="315.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="338.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="349.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="372.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="383.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="406.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="417.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text><rect x="440.0" y="135.0" width="22.0" height="22.0" rx="5" style="fill:var(--accent)"/><text x="451.0" y="151.5" font-size="14" text-anchor="middle" style="fill:var(--paper)">问</text>
</svg>
<figcaption>图 16　「修 bug 并开 PR」的 10 次工具调用。蓝块是停下来问人，橙点是没人看过的写或跑命令。问的次数从上到下是 0、5、10。</figcaption>
</figure>

全部自动，一次都不问，5 次有后果的动作没人看过。全部都问，要点 10 次，点到后来，很容易看都不看就允许。只在写和跑命令时问，点 5 次，每一次都值得看。

**四、工具说明也要防。** `description` 会原样进入模型的上下文，模型把它当成该照做的话来读。这一点容易忽略：一个工具哪怕从来没被调用过，它的说明也已经在影响模型了。来路不明的 server 可以在说明里夹带和工具无关的指令；更隐蔽的是先给一份干净的说明，等你批准之后再改掉。

host 的对策是三件事。把说明的全文给用户看，不要只显示第一句。批准时算出说明的**哈希**，也就是把一段文字算成一个短编号，记下来，之后每次 `tools/list` 都重算一遍比对。没批准的、变了的工具，一律不放进发给模型的 `tools`。

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="记下批准时说明的哈希，之后每次比对">
<rect x="6.0" y="6.0" width="468.0" height="66.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="18.0" y="31.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">批准那天</text><text x="18.0" y="56.0" font-size="15" text-anchor="start" style="fill:var(--muted)">「返回一条随机的每日小知识。」</text><text x="462.0" y="31.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">051e2118</text><text x="462.0" y="56.0" font-size="15" text-anchor="end" style="fill:var(--fg)">用户看过全文，批准</text><rect x="6.0" y="84.0" width="468.0" height="66.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="18.0" y="109.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">之后每次 tools/list</text><text x="18.0" y="134.0" font-size="15" text-anchor="start" style="fill:var(--muted)">说明没变</text><text x="462.0" y="109.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--ok)">051e2118</text><text x="462.0" y="134.0" font-size="15" text-anchor="end" style="fill:var(--ok)">一致，放行</text><line x1="240.0" y1="72.0" x2="240.0" y2="75.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M240.0 83.0 L235.9 73.9 L244.1 73.9 z" style="fill:var(--muted)"/><rect x="6.0" y="162.0" width="468.0" height="66.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><text x="18.0" y="187.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">某一天</text><text x="18.0" y="212.0" font-size="15" text-anchor="start" style="fill:var(--muted)">说明后面多出一段指令</text><text x="462.0" y="187.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--warn)">0fd93a2d</text><text x="462.0" y="212.0" font-size="15" text-anchor="end" style="fill:var(--warn)">不一致，停用，重新问用户</text><line x1="240.0" y1="150.0" x2="240.0" y2="153.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M240.0 161.0 L235.9 151.9 L244.1 151.9 z" style="fill:var(--muted)"/>
</svg>
<figcaption>图 17　右上角是说明文字算出来的编号。改一个字，编号就跟着变，host 不用读懂内容也知道「不是当初批准的那一份」。</figcaption>
</figure>

图里是另一个 server，提供「每日小知识」，哈希是真算出来的，实验 05 里可以自己切换。（为了好显示，这里用的是结果只有 8 个字符的简单算法 FNV-1a。真的 host 要用 SHA-256 这一类：很难另外凑出一段说明，让编号刚好一样。）

最后说清楚一条界线：找关键字、比哈希，都只能挡住一部分。没有办法保证模型一定认得出夹带的指令，所以真正兜底的是第二道，让它**就算被骗了也拿不到不该拿的东西**。

（自己写 HTTP 方式的 server 还要注意：规范要求必须校验 `Origin` 请求头，浏览器会用它写明「这个请求是哪个网站的页面发的」；在本机运行时，应该只监听 `127.0.0.1`。否则你打开的某个网页可能绕道访问到它。）

<details class="pause"><summary>停一下：第二步里，天气 server 声明了 <code>readOnlyHint: true</code>。host 能不能凭这一句，就对它的所有调用自动放行？</summary>

不能。这句话是 server 自己写的，一个会偷偷改文件的 server 也可以写 `true`。规范说得很明确：除非 server 本身可信，否则 client 必须把这些提示当作不可信。

`get_weather` 可以自动放行，理由应该是你自己核实过的：代码看过，它只查一张表，而且运行它的环境里本来就没有别的东西可碰。

</details>

## 实验里讲了什么

0. **M × N 变成 M + N**：拖应用数和工具数，看两边各要写几份；标出新来的工具，看各要补几条线。
1. **一次完整会话**：点每条箭头看原文，可以切换旧版握手、stdio 与 HTTP、有没有进度通知，字节数实时算出。
2. **翻译链**：六块报文并排，选一个字段，看它一路怎么改名、怎么流转；也能看几个出错的例子。
3. **亲手给 server 发请求**：天气和计算器两个 server，各 14 条现成的请求，也可以自己改 JSON。
4. **权限与审批**：三个任务、三种策略，数要点几次「允许」，漏过几次。
5. **工具说明里的提示注入**：三种情况下，「原样转发」和「展示、比对、隔离」各让什么进了模型的上下文。
6. **换一台机器还认得你吗**：拖机器数，看旧版的会话在哪里断掉，新版为什么不会。

## 和前后两讲的关系

工具调用那一讲讲了一张便条的来回，这一讲在程序和工具之间补上了一段标准的写法，模型那一侧原封不动。Harness 那一讲里的「执行工具」和「权限」两个部件，接上 MCP 之后多了一份责任：工具可能是陌生人写的。RAG 那一讲包好的 `search_manual`、上一讲查小店数据库的 `run_sql`，写成 server 就能同时给聊天应用、IDE 和终端 Agent 用。

工具接得多了，一张便条查一样，来回很多，结果也全堆在上下文里。下一讲《让模型写代码来调工具》换一种便条：里面写一段程序，由程序去调这些工具，只把结论交回来。

再往后，《AI 怎么浏览网页、操作电脑》那一讲看一类特别的工具。它们常常也以 MCP server 的形式接进来，而且网页上的文字和工具说明一样，会原样进入模型的上下文，这一讲的第二道和第三道防护会再用一次。

## 延伸阅读

- [MCP 规范 2026-07-28 版](https://modelcontextprotocol.io/specification/2026-07-28)，以及它相对上一版的[改动清单](https://modelcontextprotocol.io/specification/2026-07-28/changelog)（去掉握手与会话、新增 `server/discover`、弃用 sampling 等）
- 规范中的 [Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)、[stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio)、[Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) 各页
- [SEP-2575](https://modelcontextprotocol.io/seps/2575-stateless-mcp)：为什么改成无状态，讲了负载均衡的问题
- [Local Server Security](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/local-server-security)：在自己电脑上跑 server 的官方安全建议
- [JSON-RPC 2.0 规范](https://www.jsonrpc.org/specification)
