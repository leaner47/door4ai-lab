---
title: "Skill 是什么：把一套做法写成文件夹，用到时才展开"
description: "把「周报该怎么写」写成一个文件夹，只有一行说明常驻在上下文里，用到时模型才去读全文，附带的脚本只运行、不读源码。用一个写周报的 skill 从头走到尾：五次请求里依次多了什么，十句话怎样考那行说明，skill 多了为什么会互相抢，一条规矩该放 AGENTS.md、skill、hook、MCP 还是 RAG。五个可交互实验。"
pubDate: 2026-12-28
tags: ["Agent", "Skill", "SKILL.md", "上下文工程"]
lab: /labs/agent-skills/
series: ai-mastery
order: 121.5
---

<!-- 本文由 labs-src/agent-skills/toy.py 从 article.src.md 生成，图、token 数和脚本输出都是真的跑出来的。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

Skill 是一个文件夹，里面写着「这类事该怎么做」。它分三次进入模型的上下文：

1. **启动时**，只进去一行说明：这个 skill 叫什么、管什么事、什么时候用。
2. **模型觉得眼前的任务和这行说明对得上**，就写一张便条，把写着步骤的 `SKILL.md` 整份读进来。
3. **步骤里提到别的文件时**，模板才读进来；脚本只运行，进来的是它打印的结果，源码一直留在磁盘上。

<figure class="fig">
<svg viewBox="0 0 480 248" role="img" aria-label="文件夹里的三个文件在三个时刻进入上下文">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">磁盘上的文件夹</text><text x="306.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">模型的上下文</text><rect x="8.0" y="34.0" width="172.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="18.0" y="59.0" font-size="15" text-anchor="start" style="fill:var(--accent)">SKILL.md 的一行说明</text><line x1="188.0" y1="53.0" x2="292.0" y2="53.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M300.0 53.0 L290.9 57.1 L290.9 48.9 z" style="fill:var(--accent)"/><text x="242.0" y="45.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">启动时</text><rect x="306.0" y="34.0" width="166.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="316.0" y="59.0" font-size="15" text-anchor="start" style="fill:var(--accent)">一行说明</text><rect x="8.0" y="90.0" width="172.0" height="38.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="18.0" y="115.0" font-size="15" text-anchor="start" style="fill:var(--ok)">SKILL.md 全文</text><line x1="188.0" y1="109.0" x2="292.0" y2="109.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M300.0 109.0 L290.9 113.1 L290.9 104.9 z" style="fill:var(--ok)"/><text x="242.0" y="101.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">任务对得上时</text><rect x="306.0" y="90.0" width="166.0" height="38.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="316.0" y="115.0" font-size="15" text-anchor="start" style="fill:var(--ok)">SKILL.md 全文</text><rect x="8.0" y="146.0" width="172.0" height="38.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="18.0" y="171.0" font-size="15" text-anchor="start" style="fill:var(--fg)">assets/template.md</text><line x1="188.0" y1="165.0" x2="292.0" y2="165.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M300.0 165.0 L290.9 169.1 L290.9 160.9 z" style="fill:var(--fg)"/><text x="242.0" y="157.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">用到时</text><rect x="306.0" y="146.0" width="166.0" height="38.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="316.0" y="171.0" font-size="15" text-anchor="start" style="fill:var(--fg)">模板</text><rect x="8.0" y="202.0" width="172.0" height="38.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8;stroke-dasharray:5 4"/><text x="18.0" y="227.0" font-size="15" text-anchor="start" style="fill:var(--fg)">scripts/sum.py</text><line x1="188.0" y1="221.0" x2="292.0" y2="221.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M300.0 221.0 L290.9 225.1 L290.9 216.9 z" style="fill:var(--fg)"/><text x="242.0" y="213.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">运行</text><rect x="306.0" y="202.0" width="166.0" height="38.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="316.0" y="227.0" font-size="15" text-anchor="start" style="fill:var(--fg)">打印的结果「20」</text>
</svg>
<figcaption>图 1　一个写周报的 skill。左边是文件，右边是模型看得见的内容。最下面一行，进去的不是文件，是它运行的结果。</figcaption>
</figure>

这里没有新的机制。「打开一个 skill」就是工具调用那一讲的便条，内容是读一个文件；在 Agent Loop 那个循环里，它和查天气没有区别。新的地方只有一处：**要不要打开，是模型读完那一行说明自己决定的。** 所以这一讲一半讲文件夹里写什么，一半讲那一行怎么写。

## 每周都要说一遍的话

整讲只用一个例子。你每天在 `log.md` 里记一笔，到周五有五行：

```
# 工作记录 12-21 到 12-25
- 周一 3 h 修登录页，手机上按钮点不动
- 周二 5 h 订单列表加上按日期筛选
- 周三 4 h 给订单列表补测试，写了 6 条
- 周四 6 h 首页图片换小尺寸，打开从 4 s 降到 2 s
- 周五 2 h 和设计核对结算页的新稿
```

（`h` 是小时。）五天的工时是 3、5、4、6、2，加起来 20 h。

现在让 AI 写周报。只说一句「帮我写这周的周报。」，它不知道你要什么格式，也不知道记录放在哪里，只能猜。要它写对，你得把要求说全：

> 帮我写这周的周报。工作记录在 log.md，没有就问我，别编。先写总工时，加的时候别算错。每件事一行，先写结果再写工时，像「订单列表可以按日期筛选了（5 h）」。标题就三个：周报加日期、完成、下周。下周的打算记录里没有，写「待补」。

90 个 token，每周说一遍。麻烦不在打字，在于总会漏：这周忘了说「先写结果」，下周忘了说「没有就写待补」，三周的周报就是三个样子。

## 先试着放进 AGENTS.md

《AI 写代码是怎么回事》那一讲给过一个办法：每次都要说的话，写进项目根目录的 `AGENTS.md`，工具每次启动都会读进来。把上面这段话搬进去，你就真的只需要说一句「帮我写这周的周报。」了。

问题在「每次」两个字。你让它修一个登录页的 bug，周报的格式也在上下文里；你问它一个英文单词，还在。写周报的要求搬进来了，报销的、写发布说明的也会跟着搬进来，这个文件只会越来越长。每一行都占地方，每一行也都在分散模型的注意力。Claude Code 的官方建议是，把它读的 `CLAUDE.md` 控制在 200 行以内。

还有一样东西它放不下：把五个数加起来，最稳的办法是运行一段程序，而 `AGENTS.md` 里只有文字。

我们想要的是：平时只留一句话提醒「有这么一套做法」，真的要写周报时，再把全文拿出来。

## 写成一个文件夹

一个 skill 就是一个文件夹。我们这个叫 `weekly-report`：

```
.agents/skills/weekly-report/
├── SKILL.md            步骤，必须有这个文件
├── assets/template.md  周报的格式
└── scripts/sum.py      加工时的小程序
```

`SKILL.md` 全文：

<pre class="astro-code github-dark" style="background-color:#24292e;color:#e1e4e8;white-space:pre-wrap;overflow-wrap:anywhere"><code>---
name: weekly-report
description: 把一周的工作记录整理成固定格式的周报。用户要写周报、汇总这周做了什么、向上级汇报这周的工作时使用。修改已经写好的周报、翻译「周报」这个词、写日报或月报这类不是一周的汇报时，不要用。
---

# 写周报

1. 读项目根目录里的工作记录 log.md。没有这个文件就问用户，不要编。
2. 总工时不要自己加。运行 `python3 scripts/sum.py log.md`，用它打印的数。
   它报错时，把错误原样告诉用户，不要猜一个数补上。
3. 读 assets/template.md，照它的格式写，不增加也不删掉标题。
4. 每件事写一行：先写结果，再写工时。例：「订单列表可以按日期筛选了（5 h）」。
5. 记录里没有的内容写「待补」。</code></pre>

分成上下两半看。

**两行 `---` 之间**是给程序读的，格式固定，至少写两项：

- `name`：名字。只能用小写字母、数字和短横线，最多 64 个字符，而且要和文件夹的名字一样。
- `description`：那一行说明。最多 1,024 个字符，我们这句是 90 个。它要回答三个问题：做什么（把记录整理成周报），什么时候用（写周报、汇总、汇报），什么时候不用（修改、翻译、日报月报）。

**第二个 `---` 往下**是正文，写给模型看，格式随便。规范建议不超过 500 行、5,000 个 token，再长就拆成单独的文件，用到才读。我们写了五步。看第 2 步和第 3 步：它们没有把模板和程序抄进来，只写了文件的位置和**该拿它做什么**，一个「运行」，一个「读」。

另外两个文件，`assets/template.md` 是：

```md
# 周报 {开始日期} 到 {结束日期}

**总工时**：{总工时} h

## 完成
- {结果}（{工时} h）

## 下周
- {打算}
```

`scripts/sum.py` 是：

```python
"""把工作记录里的工时加起来。用法：python3 sum.py log.md"""
import re
import sys

total = 0
for n, line in enumerate(open(sys.argv[1], encoding="utf-8"), 1):
    if not line.startswith("- "):
        continue                                   # 只看以「- 」开头的行
    m = re.match(r"- \S+ (\d+(?:\.\d+)?) h ", line)  # 例：- 周一 3 h 修登录页
    if m is None:
        sys.exit(f"第 {n} 行没有写工时：{line.strip()}")
    total += float(m.group(1))
print(f"{total:g}")
```

它逐行读记录，只看「- 」开头的行，用一条匹配规则取出「数字加 h」，加起来，最后打印。没学过编程也没关系，记住两件事：它打印的只有一个数；碰到没写工时的行，它会停下来说是第几行。

三个文件各有多少 token（用 Token 那一讲的 o200k 分词器数）：

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="三个文件各有多少 token">
<text x="114.0" y="27.0" font-size="15" text-anchor="end" style="fill:var(--accent)">一行说明</text><rect x="124.0" y="8.0" width="111.4" height="26.0" rx="3" style="fill:var(--accent)"/><text x="244.4" y="27.0" font-size="15" text-anchor="start" style="fill:var(--accent)">109</text><text x="114.0" y="67.0" font-size="15" text-anchor="end" style="fill:var(--ok)">SKILL.md 全文</text><rect x="124.0" y="48.0" width="230.0" height="26.0" rx="3" style="fill:var(--ok)"/><text x="363.0" y="67.0" font-size="15" text-anchor="start" style="fill:var(--ok)">225</text><text x="114.0" y="107.0" font-size="15" text-anchor="end" style="fill:var(--fg)">template.md</text><rect x="124.0" y="88.0" width="50.1" height="26.0" rx="3" style="fill:var(--fg)"/><text x="183.1" y="107.0" font-size="15" text-anchor="start" style="fill:var(--fg)">49</text><text x="114.0" y="147.0" font-size="15" text-anchor="end" style="fill:var(--muted)">sum.py 源码</text><rect x="124.0" y="128.0" width="158.4" height="26.0" rx="3" style="fill:none;stroke:var(--muted);stroke-width:1.6;stroke-dasharray:5 4"/><text x="291.4" y="147.0" font-size="15" text-anchor="start" style="fill:var(--muted)">155　不进上下文</text><text x="114.0" y="187.0" font-size="15" text-anchor="end" style="fill:var(--fg)">sum.py 的输出</text><rect x="124.0" y="168.0" width="1.0" height="26.0" rx="3" style="fill:var(--fg)"/><text x="134.0" y="187.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1</text>
</svg>
<figcaption>图 2　各有多少 token。一行说明按它在清单里的样子数，连同名字和路径。虚线框是源码，155 个，留在磁盘上。</figcaption>
</figure>

图里的颜色后面一直沿用：蓝色是第一级，那一行说明；绿色是第二级，`SKILL.md`；和文字同色的是第三级，用到才拿的东西；虚线框是从来不进上下文的源码。

这种写法起初是 Anthropic 在 2025 年 10 月给 Claude 做的，同年 12 月公开成一份开放规范。OpenAI 的 ChatGPT 和 Codex、Google 的 ADK（一个写 Agent 的框架）都按这份规范支持，所以同一个文件夹可以换着用。放在哪里，各家略有不同：Codex 读 `.agents/skills/`，Claude Code 读 `.claude/skills/`。

## 第一级：启动时只看见一行

下面跟着「帮我写这周的周报。」走一遍，看哪个文件在哪一步进去。（模型那一侧写什么是事先写好的；拼请求、运行脚本、数 token 都是真的。）

你打开 AI 工具时，harness 先把放 skill 的文件夹扫一遍，读出每份 `SKILL.md` 开头的名字和说明，拼成一张清单，放进系统提示。假设还装了另外两个 skill，报销和发布说明，模型看到的是：

<pre class="astro-code github-dark" style="background-color:#24292e;color:#e1e4e8;white-space:pre-wrap;overflow-wrap:anywhere"><code># Skills

下面每个 skill 是一套写好的做法。用户的任务和某一条说明对得上时，先用 read_file 读它的 SKILL.md，再动手。SKILL.md 里的相对路径从它所在的文件夹算起。
&lt;available_skills&gt;
&lt;skill&gt;
&lt;name&gt;weekly-report&lt;/name&gt;
&lt;description&gt;把一周的工作记录整理成固定格式的周报。用户要写周报、汇总这周做了什么、向上级汇报这周的工作时使用。修改已经写好的周报、翻译「周报」这个词、写日报或月报这类不是一周的汇报时，不要用。&lt;/description&gt;
&lt;location&gt;.agents/skills/weekly-report/SKILL.md&lt;/location&gt;
&lt;/skill&gt;
&lt;skill&gt;
&lt;name&gt;expense-claim&lt;/name&gt;
&lt;description&gt;按公司格式填差旅报销单。用户提到报销、发票时使用。&lt;/description&gt;
&lt;location&gt;.agents/skills/expense-claim/SKILL.md&lt;/location&gt;
&lt;/skill&gt;
&lt;skill&gt;
&lt;name&gt;release-notes&lt;/name&gt;
&lt;description&gt;根据提交记录写发布说明。用户要写更新日志、发布新版本时使用。&lt;/description&gt;
&lt;location&gt;.agents/skills/release-notes/SKILL.md&lt;/location&gt;
&lt;/skill&gt;
&lt;/available_skills&gt;</code></pre>

第一段告诉它怎么用这张清单。后面每个 skill 三样：名字、说明、文件在哪。（规范没有规定清单的写法，这是规范网站上举的一种例子。）我们这个占 109 个 token，规范给的数量级也是每个约 100 个。

第一次请求就是这些：系统提示和两个工具（`read_file` 读文件，`bash` 执行命令）289 个，我们的说明 109 个，另外两个 skill 和你那句话 135 个，末尾程序替模型写好的开头 `<|im_start|>assistant` 3 个：

$$
289 + 109 + 135 + 3 = 536
$$

<figure class="fig">
<svg viewBox="0 0 480 92" role="img" aria-label="第一次请求里有什么">
<text x="8.0" y="49.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 次</text><rect x="62.0" y="30.0" width="94.2" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="156.2" y="30.0" width="35.5" height="26.0" rx="1.5" style="fill:var(--accent)"/><rect x="191.7" y="30.0" width="44.0" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="235.7" y="30.0" width="1.0" height="26.0" rx="1.5" style="fill:var(--line)"/><text x="243.6" y="49.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">536</text><text x="173.9" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">说明 109</text><rect x="8.0" y="70.0" width="14.0" height="14.0" rx="2" style="fill:var(--line)"/><text x="27.0" y="82.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">系统提示、工具、你的话</text><rect x="191.5" y="70.0" width="14.0" height="14.0" rx="2" style="fill:var(--accent)"/><text x="210.5" y="82.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">说明</text>
</svg>
<figcaption>图 3　第一次请求，536 个 token。蓝色是 weekly-report 的那一行说明，此刻它只有这么多在上下文里。</figcaption>
</figure>

`SKILL.md` 里的五步、模板、脚本，模型此刻都没看见。它只知道有这么一个文件夹。

## 第二级：一张读文件的便条

模型读完这 536 个 token，发现你那句话和第一条说明对得上，于是写了一张便条：

<pre class="astro-code github-dark" style="background-color:#24292e;color:#e1e4e8;white-space:pre-wrap;overflow-wrap:anywhere"><code>这件事有现成的做法，先读它。
&lt;tool_call&gt;
{"name": "read_file", "arguments": {"path": ".agents/skills/weekly-report/SKILL.md"}}
&lt;/tool_call&gt;</code></pre>

harness 照办，把文件的全文放进工具结果，发出第二次请求：

<figure class="fig">
<svg viewBox="0 0 480 150" role="img" aria-label="第二次请求比第一次多了 SKILL.md">
<text x="8.0" y="49.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 次</text><rect x="62.0" y="30.0" width="94.2" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="156.2" y="30.0" width="35.5" height="26.0" rx="1.5" style="fill:var(--accent)"/><rect x="191.7" y="30.0" width="44.0" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="235.7" y="30.0" width="1.0" height="26.0" rx="1.5" style="fill:var(--line)"/><text x="243.6" y="49.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">536</text><text x="173.9" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">说明 109</text><text x="8.0" y="107.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 2 次</text><rect x="62.0" y="88.0" width="94.2" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="156.2" y="88.0" width="35.5" height="26.0" rx="1.5" style="fill:var(--accent)"/><rect x="191.7" y="88.0" width="44.0" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="236.7" y="88.6" width="12.7" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="250.3" y="88.0" width="76.2" height="26.0" rx="1.5" style="fill:var(--ok)"/><rect x="326.6" y="88.0" width="1.0" height="26.0" rx="1.5" style="fill:var(--line)"/><text x="334.6" y="107.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">815</text><text x="288.5" y="81.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">SKILL.md 234</text><rect x="8.0" y="128.0" width="14.0" height="14.0" rx="2" style="fill:var(--line)"/><text x="27.0" y="140.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">系统提示、工具、你的话</text><rect x="191.5" y="128.0" width="14.0" height="14.0" rx="2" style="fill:var(--accent)"/><text x="210.5" y="140.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">说明</text><rect x="253.5" y="128.0" width="14.0" height="14.0" rx="2" style="fill:var(--ok)"/><text x="272.5" y="140.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">SKILL.md</text><rect x="349.3" y="129.0" width="13.0" height="12.0" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.2"/><text x="368.3" y="140.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">模型写的便条</text>
</svg>
<figcaption>图 4　第二次请求，815 个 token。前面和第一次一模一样，后面多了一张便条和绿色的 SKILL.md。</figcaption>
</figure>

绿色那一段是新来的，234 个 token：`SKILL.md` 全文 225 个，加上包着结果的标记。这份全文里也有开头那行说明，因为 `read_file` 读的是整个文件，它因此出现了两次。（有的 harness 会专门做一个「打开 skill」的工具，把开头去掉再交给模型。道理一样。）

从这一刻起，这五步留在上下文里，后面每次请求都带着。

<details class="pause"><summary>停一下：如果你说的是「『周报』用英文怎么说？」，三个文件各有哪些会进入上下文？</summary>

只有那一行说明。

说明里写着「翻译『周报』这个词……时，不要用」，模型对不上，就不写便条，直接回答。整件事一次请求就完了，输入还是 536 个 token：`SKILL.md`、模板、脚本都没有动过，这个 skill 只花了那 109 个。

要是写在 `AGENTS.md` 里，正文和模板这 $141 + 49 = 190$ 个 token 每次都要带，只比 109 多一点。开头那段 90 个 token 的话更短，照搬进去，反而比这行说明还省。

所以只有几句话、又用不着脚本的要求，不必为了省 token 去写 skill。正文有几千 token、skill 又装了十几个时，差距才拉开。Harness 那一讲算过：12 个 skill、每条说明 25 个 token、每个正文 2,000 个 token，全部放进去是 24,000 个，只放说明再打开其中一个，是 2,300 个。

</details>

## 第三级：脚本只运行，不读源码

正文第 1 步让它读 `log.md`。这是你的文件，不属于 skill，读法一样，记录进入上下文，112 个 token。

第 2 步让它**运行** `sum.py`。模型写的便条是：

<pre class="astro-code github-dark" style="background-color:#24292e;color:#e1e4e8;white-space:pre-wrap;overflow-wrap:anywhere"><code>第 2 步，算总工时。
&lt;tool_call&gt;
{"name": "bash", "arguments": {"command": "python3 .agents/skills/weekly-report/scripts/sum.py log.md"}}
&lt;/tool_call&gt;</code></pre>

（正文里写的是 `scripts/sum.py`，便条里前面多了一截，因为清单第一段说过：这类路径从 `SKILL.md` 所在的文件夹算起。）

harness 执行这条命令。工具结果里只有两个字符：

```
20
```

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="运行脚本时，源码不经过模型">
<rect x="8.0" y="20.0" width="92.0" height="78.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="54.0" y="64.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">模型</text><rect x="180.0" y="20.0" width="92.0" height="78.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="226.0" y="64.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">harness</text><line x1="104.0" y1="42.0" x2="168.0" y2="42.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M176.0 42.0 L166.9 46.1 L166.9 37.9 z" style="fill:var(--fg)"/><text x="140.0" y="32.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">便条</text><line x1="176.0" y1="78.0" x2="112.0" y2="78.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M104.0 78.0 L113.1 73.9 L113.1 82.1 z" style="fill:var(--fg)"/><text x="140.0" y="98.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">「20」</text><rect x="352.0" y="20.0" width="120.0" height="78.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6;stroke-dasharray:5 4"/><text x="412.0" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">sum.py 源码</text><text x="412.0" y="77.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">155 token</text><line x1="276.0" y1="42.0" x2="340.0" y2="42.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M348.0 42.0 L338.9 46.1 L338.9 37.9 z" style="fill:var(--fg)"/><text x="312.0" y="32.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">运行</text><line x1="348.0" y1="78.0" x2="284.0" y2="78.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M276.0 78.0 L285.1 73.9 L285.1 82.1 z" style="fill:var(--fg)"/><text x="312.0" y="98.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">「20」</text><rect x="352.0" y="140.0" width="120.0" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="412.0" y="162.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">log.md</text><line x1="412.0" y1="136.0" x2="412.0" y2="110.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M412.0 102.0 L416.1 111.1 L407.9 111.1 z" style="fill:var(--muted)"/><text x="424.0" y="124.0" font-size="14" text-anchor="start" style="fill:var(--muted)">读</text>
</svg>
<figcaption>图 5　运行 sum.py。经过模型的只有两样：它写的便条，和收到的「20」。源码在右边被运行，没有送过来。</figcaption>
</figure>

看图里的虚线框。源码 155 个 token，在磁盘上被 Python 读走、执行，没有经过模型。经过模型的是那个「20」，1 个 token，算上包着它的标记是 10 个。

为什么不让模型先读源码、看明白了再算？两个原因。

**一是省。** 先读一遍，上下文里就多出便条和源码 202 个 token，最后一次请求从 1,111 变成 1,313，而得到的还是那个 20。脚本越长，差得越多。

**二是稳。** 模型做加法，是一个 token 一个 token 往下写，有可能写错，而且写错了自己看不出来。程序每次都算出同一个数。上一讲《让模型写代码来调工具》也是把计算交给程序，差别在于谁写这段程序：上一讲是模型当场写，每次可能写得不一样；这里是事先写好、试过的，每周跑的都是同一份。

所以正文里的动词要写清楚。「**运行** `scripts/sum.py`」和「**看** `scripts/sum.py` 是怎么算的」会让模型写出两张不同的便条。只有脚本本身是参考资料，要模型照着它的思路做别的事时，才让它去读。

<details class="pause"><summary>停一下：周三那天忘了写工时，那一行是「- 周三 给订单列表补测试，写了 6 条」。模型自己加，和运行脚本，结果会有什么不同？</summary>

运行脚本，打印出来的是：

<pre class="astro-code github-dark" style="background-color:#24292e;color:#e1e4e8;white-space:pre-wrap;overflow-wrap:anywhere"><code>第 4 行没有写工时：- 周三 给订单列表补测试，写了 6 条</code></pre>

这句话作为工具结果交回模型。正文第 2 步写着「它报错时，把错误原样告诉用户，不要猜一个数补上」，于是你收到的是一个问题，补上就能重来。

模型自己加，可能把剩下四天加成 $3 + 5 + 6 + 2 = 16$，写进周报；也可能看见「6 条」，当成 6 h。两种都不报错，周报看上去是完整的，你得自己去对。

所以脚本的报错也是写给模型看的：说清楚哪一行、缺什么，下一步才走得对。

</details>

## 第三级：模板用到才读

第 3 步让它**读** `template.md`。格式要照着写，不看见原文不行，所以这个文件是读进来的，57 个 token。读完，模型写出周报：

```md
# 周报 12-21 到 12-25

**总工时**：20 h

## 完成
- 登录页在手机上能正常点击了（3 h）
- 订单列表可以按日期筛选了（5 h）
- 订单列表补了 6 条测试（4 h）
- 首页打开从 4 s 降到 2 s，图片换成了小尺寸（6 h）
- 结算页的新稿已和设计核对（2 h）

## 下周
- 待补
```

总工时用的是脚本打印的 20，五件事都先写结果，「下周」没有依据，写了「待补」。

把五次请求放在一起：

<figure class="fig">
<svg viewBox="0 0 480 348" role="img" aria-label="五次请求依次多了什么">
<text x="8.0" y="49.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 次</text><rect x="62.0" y="30.0" width="94.2" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="156.2" y="30.0" width="35.5" height="26.0" rx="1.5" style="fill:var(--accent)"/><rect x="191.7" y="30.0" width="44.0" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="235.7" y="30.0" width="1.0" height="26.0" rx="1.5" style="fill:var(--line)"/><text x="243.6" y="49.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">536</text><text x="173.9" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">说明 109</text><text x="8.0" y="107.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 2 次</text><rect x="62.0" y="88.0" width="94.2" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="156.2" y="88.0" width="35.5" height="26.0" rx="1.5" style="fill:var(--accent)"/><rect x="191.7" y="88.0" width="44.0" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="236.7" y="88.6" width="12.7" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="250.3" y="88.0" width="76.2" height="26.0" rx="1.5" style="fill:var(--ok)"/><rect x="326.6" y="88.0" width="1.0" height="26.0" rx="1.5" style="fill:var(--line)"/><text x="334.6" y="107.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">815</text><text x="288.5" y="81.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">SKILL.md 234</text><text x="8.0" y="165.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 3 次</text><rect x="62.0" y="146.0" width="94.2" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="156.2" y="146.0" width="35.5" height="26.0" rx="1.5" style="fill:var(--accent)"/><rect x="191.7" y="146.0" width="44.0" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="236.7" y="146.6" width="12.7" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="250.3" y="146.0" width="76.2" height="26.0" rx="1.5" style="fill:var(--ok)"/><rect x="327.6" y="146.6" width="8.8" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="337.3" y="146.0" width="36.5" height="26.0" rx="1.5" style="fill:var(--muted)"/><rect x="373.8" y="146.0" width="1.0" height="26.0" rx="1.5" style="fill:var(--line)"/><text x="381.8" y="165.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">960</text><text x="355.6" y="139.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">log.md 112</text><text x="8.0" y="223.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 4 次</text><rect x="62.0" y="204.0" width="94.2" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="156.2" y="204.0" width="35.5" height="26.0" rx="1.5" style="fill:var(--accent)"/><rect x="191.7" y="204.0" width="44.0" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="236.7" y="204.6" width="12.7" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="250.3" y="204.0" width="76.2" height="26.0" rx="1.5" style="fill:var(--ok)"/><rect x="327.6" y="204.6" width="8.8" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="337.3" y="204.0" width="36.5" height="26.0" rx="1.5" style="fill:var(--muted)"/><rect x="374.8" y="204.6" width="13.0" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="388.8" y="204.0" width="3.3" height="26.0" rx="1.5" style="fill:var(--fg)"/><rect x="392.1" y="204.0" width="1.0" height="26.0" rx="1.5" style="fill:var(--line)"/><text x="400.0" y="223.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">1,016</text><text x="392.1" y="197.0" font-size="14" text-anchor="end" style="fill:var(--fg)">输出「20」10</text><text x="8.0" y="281.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 5 次</text><rect x="62.0" y="262.0" width="94.2" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="156.2" y="262.0" width="35.5" height="26.0" rx="1.5" style="fill:var(--accent)"/><rect x="191.7" y="262.0" width="44.0" height="26.0" rx="1.5" style="fill:var(--line)"/><rect x="236.7" y="262.6" width="12.7" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="250.3" y="262.0" width="76.2" height="26.0" rx="1.5" style="fill:var(--ok)"/><rect x="327.6" y="262.6" width="8.8" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="337.3" y="262.0" width="36.5" height="26.0" rx="1.5" style="fill:var(--muted)"/><rect x="374.8" y="262.6" width="13.0" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="388.8" y="262.0" width="3.3" height="26.0" rx="1.5" style="fill:var(--fg)"/><rect x="393.1" y="262.6" width="10.4" height="24.8" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.1"/><rect x="404.5" y="262.0" width="18.6" height="26.0" rx="1.5" style="fill:var(--fg)"/><rect x="423.0" y="262.0" width="1.0" height="26.0" rx="1.5" style="fill:var(--line)"/><text x="431.0" y="281.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">1,111</text><text x="423.0" y="255.0" font-size="14" text-anchor="end" style="fill:var(--fg)">模板 57</text><rect x="8.0" y="302.0" width="14.0" height="14.0" rx="2" style="fill:var(--line)"/><text x="27.0" y="314.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">系统提示、工具、你的话</text><rect x="191.5" y="302.0" width="14.0" height="14.0" rx="2" style="fill:var(--accent)"/><text x="210.5" y="314.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">说明</text><rect x="253.5" y="302.0" width="14.0" height="14.0" rx="2" style="fill:var(--ok)"/><text x="272.5" y="314.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">SKILL.md</text><rect x="349.3" y="303.0" width="13.0" height="12.0" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.2"/><text x="368.3" y="314.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">模型写的便条</text><rect x="8.0" y="326.0" width="14.0" height="14.0" rx="2" style="fill:var(--muted)"/><text x="27.0" y="338.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">你的记录</text><rect x="97.0" y="326.0" width="14.0" height="14.0" rx="2" style="fill:var(--fg)"/><text x="116.0" y="338.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">第三级：输出和模板</text>
</svg>
<figcaption>图 6　五次请求。每行标出这一次新多出来的东西，空心的是模型自己写的便条。最细的那一条就是脚本的输出。</figcaption>
</figure>

从上往下，每一行都是上一行的全部内容，再加新的一段：先是绿色的步骤，再是你的记录，再是细得几乎看不见的「20」，最后是模板。五次请求走完，上下文里自始至终没有出现过 `sum.py` 的源码。

也要看到代价。同样是写周报，把要求一次说全，两次请求就够：读记录，写周报。用 skill 是五次，多出来的三次是读步骤、运行脚本、读模板。**skill 省的是用不到它的那些对话，和你每周重说一遍、漏掉一条的功夫，不是这一次的 token。**

## 要不要打开，凭的就是那一行

回到第一次请求。模型手里有你的话和三行说明，它是怎么「觉得对得上」的？

大多数工具里，没有一段程序在做匹配。harness 只负责把清单摆进去，模型读完接着往下写：写出一张便条，还是直接回答。这就是工具调用那一讲的「要不要调」，只是工具换成了读文件。它能依据的只有清单里那几行字，正文写得再好，没打开之前也帮不上忙。

所以那一行说明是可以考、可以改的。准备 10 句你平时会说的话，前 4 句该打开这个 skill，后 6 句不该。后 6 句故意挑沾边的：有「周报」两个字的，有「这周」的，有要改文档的。完全不相干的话，怎么写说明都不会错，考不出东西。

真的考试要让真的模型来答。这里用实验 03 里的一个**示意判断器**代替，好让每一分都算得出来：它只认得十几组词，一句话和说明对上一组加 1 分，满 2 分就打开。

先考一行最偷懒的说明：「处理文档」。

<figure class="fig">
<svg viewBox="0 0 480 336" role="img" aria-label="第一版说明在十句话上的表现">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--accent)">说明：「处理文档。」</text><text x="376.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">该打开</text><text x="444.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">打开了</text><text x="24.0" y="50.0" font-size="13" text-anchor="end" style="fill:var(--muted)">1</text><text x="32.0" y="50.0" font-size="14" text-anchor="start" style="fill:var(--fg)">帮我写这周的周报</text><text x="376.0" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">是</text><circle cx="444.0" cy="45.0" r="8" style="fill:var(--accent)"/><text x="24.0" y="79.0" font-size="13" text-anchor="end" style="fill:var(--muted)">2</text><text x="32.0" y="79.0" font-size="14" text-anchor="start" style="fill:var(--fg)">把 log.md 整理成周报，老板下班前要</text><text x="376.0" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">是</text><circle cx="444.0" cy="74.0" r="8" style="fill:var(--accent)"/><text x="24.0" y="108.0" font-size="13" text-anchor="end" style="fill:var(--muted)">3</text><text x="32.0" y="108.0" font-size="14" text-anchor="start" style="fill:var(--warn)">这周干的活帮我理一理，要发给老板</text><text x="376.0" y="108.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">是</text><circle cx="444.0" cy="103.0" r="8" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="24.0" y="137.0" font-size="13" text-anchor="end" style="fill:var(--muted)">4</text><text x="32.0" y="137.0" font-size="14" text-anchor="start" style="fill:var(--warn)">汇总一下我这五天做了什么，每件事花了几小时</text><text x="376.0" y="137.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">是</text><circle cx="444.0" cy="132.0" r="8" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="24.0" y="174.0" font-size="13" text-anchor="end" style="fill:var(--muted)">5</text><text x="32.0" y="174.0" font-size="14" text-anchor="start" style="fill:var(--fg)">「周报」用英文怎么说？</text><text x="376.0" y="174.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">—</text><circle cx="444.0" cy="169.0" r="8" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="24.0" y="203.0" font-size="13" text-anchor="end" style="fill:var(--muted)">6</text><text x="32.0" y="203.0" font-size="14" text-anchor="start" style="fill:var(--warn)">上周那份周报里有错别字，帮我改一下</text><text x="376.0" y="203.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">—</text><circle cx="444.0" cy="198.0" r="8" style="fill:var(--accent)"/><text x="24.0" y="232.0" font-size="13" text-anchor="end" style="fill:var(--muted)">7</text><text x="32.0" y="232.0" font-size="14" text-anchor="start" style="fill:var(--warn)">把这份合同里的日期都改成 2027 年</text><text x="376.0" y="232.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">—</text><circle cx="444.0" cy="227.0" r="8" style="fill:var(--accent)"/><text x="24.0" y="261.0" font-size="13" text-anchor="end" style="fill:var(--muted)">8</text><text x="32.0" y="261.0" font-size="14" text-anchor="start" style="fill:var(--warn)">给这个函数写一段说明文档</text><text x="376.0" y="261.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">—</text><circle cx="444.0" cy="256.0" r="8" style="fill:var(--accent)"/><text x="24.0" y="290.0" font-size="13" text-anchor="end" style="fill:var(--muted)">9</text><text x="32.0" y="290.0" font-size="14" text-anchor="start" style="fill:var(--fg)">这周的例会改到几点了？</text><text x="376.0" y="290.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">—</text><circle cx="444.0" cy="285.0" r="8" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="24.0" y="319.0" font-size="13" text-anchor="end" style="fill:var(--muted)">10</text><text x="32.0" y="319.0" font-size="14" text-anchor="start" style="fill:var(--fg)">这个月我一共加班了几小时？</text><text x="376.0" y="319.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">—</text><circle cx="444.0" cy="314.0" r="8" style="stroke:var(--line);stroke-width:2;fill:none"/>
</svg>
<figcaption>图 7　蓝点是打开了，空圈是没打开。橙色的 5 句是错的：3、4 该开没开，6、7、8 不该开却开了。</figcaption>
</figure>

拿第 7 句「把这份合同里的日期都改成 2027 年」来看分是怎么来的。「处理」这个词太宽，写和改都算；「文档」把周报、合同都包了进来。于是这句对上了「修改」和「文档」两组，2 分，打开了，而它和周报没有关系。

这行说明一共打开 5 次，只有 2 次是该打开的。用两个比例来说：

**精确率**：打开的那些次里，有几成打开对了。

$$
\text{精确率} = \frac{\text{打开对的}}{\text{一共打开的}} = \frac{2}{5} = 40\%
$$

**召回率**：该打开的那些句里，有几成真的打开了。RAG 那一讲用过它，意思一样。

$$
\text{召回率} = \frac{\text{打开对的}}{\text{该打开的}} = \frac{2}{4} = 50\%
$$

精确率低，是不相干的时候也来插一脚；召回率低，是该用的时候没想起来。两种毛病，改法相反：前一种要把说明收紧，后一种要放宽。

<details class="pause"><summary>停一下：如果说明写成「任何任务都先用它」，10 句全部打开，精确率和召回率各是多少？</summary>

一共打开 10 次，打开对的是该打开的那 4 句。

精确率 $4 / 10 = 40\%$，召回率 $4 / 4 = 100\%$。

召回率满分，不代表说明写得好。所以两个数要一起看。

</details>

## 改三次

每次只改一个地方，再考同样的 10 句。

<figure class="fig">
<svg viewBox="0 0 480 220" role="img" aria-label="四版说明在同样十句话上的结果">
<text x="163.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">该打开</text><text x="287.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">不该打开</text><text x="398.0" y="40.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">精确率</text><text x="452.0" y="40.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">召回率</text><text x="130.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1</text><text x="152.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2</text><text x="174.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3</text><text x="196.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">4</text><text x="232.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">5</text><text x="254.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">6</text><text x="276.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">7</text><text x="298.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">8</text><text x="320.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">9</text><text x="342.0" y="40.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10</text><text x="112.0" y="71.0" font-size="15" text-anchor="end" style="fill:var(--fg)">处理文档</text><circle cx="130.0" cy="66.0" r="7" style="fill:var(--accent)"/><circle cx="152.0" cy="66.0" r="7" style="fill:var(--accent)"/><circle cx="174.0" cy="66.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="174" cy="66" r="10.2" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><circle cx="196.0" cy="66.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="196" cy="66" r="10.2" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><circle cx="232.0" cy="66.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="254.0" cy="66.0" r="7" style="fill:var(--accent)"/><circle cx="254" cy="66" r="10.2" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><circle cx="276.0" cy="66.0" r="7" style="fill:var(--accent)"/><circle cx="276" cy="66" r="10.2" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><circle cx="298.0" cy="66.0" r="7" style="fill:var(--accent)"/><circle cx="298" cy="66" r="10.2" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><circle cx="320.0" cy="66.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="342.0" cy="66.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="398.0" y="72.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">40%</text><text x="452.0" y="72.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">50%</text><text x="112.0" y="113.0" font-size="15" text-anchor="end" style="fill:var(--fg)">写周报</text><circle cx="130.0" cy="108.0" r="7" style="fill:var(--accent)"/><circle cx="152.0" cy="108.0" r="7" style="fill:var(--accent)"/><circle cx="174.0" cy="108.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="174" cy="108" r="10.2" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><circle cx="196.0" cy="108.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="196" cy="108" r="10.2" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><circle cx="232.0" cy="108.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="254.0" cy="108.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="276.0" cy="108.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="298.0" cy="108.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="320.0" cy="108.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="342.0" cy="108.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="398.0" y="114.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">100%</text><text x="452.0" y="114.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">50%</text><text x="112.0" y="155.0" font-size="15" text-anchor="end" style="fill:var(--fg)">＋什么时候用</text><circle cx="130.0" cy="150.0" r="7" style="fill:var(--accent)"/><circle cx="152.0" cy="150.0" r="7" style="fill:var(--accent)"/><circle cx="174.0" cy="150.0" r="7" style="fill:var(--accent)"/><circle cx="196.0" cy="150.0" r="7" style="fill:var(--accent)"/><circle cx="232.0" cy="150.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="254.0" cy="150.0" r="7" style="fill:var(--accent)"/><circle cx="254" cy="150" r="10.2" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><circle cx="276.0" cy="150.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="298.0" cy="150.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="320.0" cy="150.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="342.0" cy="150.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="398.0" y="156.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">80%</text><text x="452.0" y="156.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">100%</text><text x="112.0" y="197.0" font-size="15" text-anchor="end" style="fill:var(--fg)">＋什么时候不用</text><circle cx="130.0" cy="192.0" r="7" style="fill:var(--accent)"/><circle cx="152.0" cy="192.0" r="7" style="fill:var(--accent)"/><circle cx="174.0" cy="192.0" r="7" style="fill:var(--accent)"/><circle cx="196.0" cy="192.0" r="7" style="fill:var(--accent)"/><circle cx="232.0" cy="192.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="254.0" cy="192.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="276.0" cy="192.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="298.0" cy="192.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="320.0" cy="192.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><circle cx="342.0" cy="192.0" r="7" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="398.0" y="198.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">100%</text><text x="452.0" y="198.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">100%</text>
</svg>
<figcaption>图 8　一行是一版说明，一列是一句话，蓝点是打开了。套着橙圈的是错的。每往下一行，说明只改一处。</figcaption>
</figure>

**第一次，说清楚做什么。** 把「处理文档」改成「写周报」。不相干的一次都没打开，精确率 100%。但第 3 句「这周干的活帮我理一理，要发给老板」和第 4 句「汇总一下我这五天做了什么」都没打开：它们没有提「周报」两个字，只对上「写」这一组（「理一理」「汇总」都算），1 分，不够。召回率还是 50%。

**第二次，加上什么时候用。** 补一句「用户要写周报、汇总这周做了什么、向上级汇报这周的工作时使用。」写的是用户会怎么说，不是这个 skill 内部怎么做。4 句全中，召回率 100%。代价是第 6 句也打开了：「上周那份周报里有错别字，帮我改一下」。它说的确实是一周的周报，只不过是改，不是写。「这一周」和「周报」两组都对上了，2 分。精确率降到 80%。

**第三次，加上什么时候不用。** 补一句「修改已经写好的周报、翻译『周报』这个词时，不要用。」判断器再加一条规则：句子碰到「不要用」那一句里的词组，每组扣 2 分。第 6 句碰到了「修改」，$2 - 2 = 0$ 分，不打开了。「周报」两个字在「不要用」里也出现过，但前面说「什么时候用」时已经有它，就只算加分，所以第 1 句还是 3 分，照样打开。10 句全对。

规范网站给写说明的人的建议，归纳起来也是这几条：说清做什么和什么时候用，用用户的话来写，哪怕用户没有直接点名也要列上；和相邻的事容易混的，写明界线。

## 10 句全对，还不能算完

**同一句话要多跑几次。** 真的模型写下一个 token 时带着随机，同一句话，这次打开了，下次可能不打开。所以每句跑几次，看打开的比例，叫**触发率**。规范网站的教程建议先跑 3 次，超过一半就算「会打开」：3 次里打开 2 次，触发率 $2/3 \approx 0.67$，过线；只打开 1 次，$1/3 \approx 0.33$，不过。

**还要考没见过的句子。** 刚才是对着那 10 句改的，它们全对不奇怪。过拟合那一讲说过，拿练习题当考题，分数会虚高。再拿 5 句新的来考，说明还是第三次改完的那版：

| 新的句子 | 该不该 | 结果 |
| --- | --- | --- |
| 给领导写一段这星期的进展 | 该打开 | 打开了 |
| 周五了，把我这几天做的事总结一下 | 该打开 | 打开了 |
| 把上个月的工作整理成月报发给老板 | 不该 | 打开了，**错** |
| 周报和日报有什么区别？ | 不该 | 没打开 |
| 把老板发来的文件翻译成中文 | 不该 | 没打开 |

错了一句：月报也是「把工作整理好发给老板」，说明里没说月报不归它管。

怎么补？不要只把「月报」两个字塞进去，那样下次碰到日报、季报还会错。要找这一句代表的那一类：不是一周的汇报。于是有了 `SKILL.md` 里的定稿：「不要用」那句加上「写日报或月报这类不是一周的汇报」；开头的「写周报」也换成更具体的「把一周的工作记录整理成固定格式的周报」。

改完再考，这 5 句也全对了。但它们从此也成了练习题，想知道新版本到底怎么样，得再找几句新的。

## skill 多了，说明之间会互相抢

模型面对的是整张清单，要在里面选一条。两条说明很像时，它可能选错。

假设同事也装了一个 `team-update`，说明写的是「整理这周的工作进展，发给上级。」用前 4 句再考一次，这回示意判断器给两个 skill 各打一次分，分高的那个被打开：

<figure class="fig">
<svg viewBox="0 0 480 304" role="img" aria-label="两个说明相近的 skill 在前四句话上的得分">
<text x="8.0" y="22.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">1　帮我写这周的周报</text><text x="188.0" y="43.0" font-size="14" text-anchor="end" style="fill:var(--muted)">weekly-report</text><rect x="196.0" y="30.0" width="126.0" height="16.0" rx="3" style="fill:var(--accent)"/><text x="329.0" y="43.0" font-size="14" text-anchor="start" style="fill:var(--accent)">3</text><text x="188.0" y="64.0" font-size="14" text-anchor="end" style="fill:var(--muted)">team-update</text><rect x="196.0" y="51.0" width="84.0" height="16.0" rx="3" style="fill:var(--line)"/><text x="287.0" y="64.0" font-size="14" text-anchor="start" style="fill:var(--muted)">2</text><text x="472.0" y="53.0" font-size="14" text-anchor="end" style="fill:var(--accent)">选 weekly-report</text><text x="8.0" y="96.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">2　把 log.md 整理成周报，老板下班前要</text><text x="188.0" y="117.0" font-size="14" text-anchor="end" style="fill:var(--muted)">weekly-report</text><rect x="196.0" y="104.0" width="126.0" height="16.0" rx="3" style="fill:var(--accent)"/><text x="329.0" y="117.0" font-size="14" text-anchor="start" style="fill:var(--accent)">3</text><text x="188.0" y="138.0" font-size="14" text-anchor="end" style="fill:var(--muted)">team-update</text><rect x="196.0" y="125.0" width="84.0" height="16.0" rx="3" style="fill:var(--line)"/><text x="287.0" y="138.0" font-size="14" text-anchor="start" style="fill:var(--muted)">2</text><text x="472.0" y="127.0" font-size="14" text-anchor="end" style="fill:var(--accent)">选 weekly-report</text><text x="8.0" y="170.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">3　这周干的活帮我理一理，要发给老板</text><text x="188.0" y="191.0" font-size="14" text-anchor="end" style="fill:var(--muted)">weekly-report</text><rect x="196.0" y="178.0" width="168.0" height="16.0" rx="3" style="fill:var(--warn)"/><text x="371.0" y="191.0" font-size="14" text-anchor="start" style="fill:var(--warn)">4</text><text x="188.0" y="212.0" font-size="14" text-anchor="end" style="fill:var(--muted)">team-update</text><rect x="196.0" y="199.0" width="168.0" height="16.0" rx="3" style="fill:var(--warn)"/><text x="371.0" y="212.0" font-size="14" text-anchor="start" style="fill:var(--warn)">4</text><text x="472.0" y="201.0" font-size="14" text-anchor="end" style="fill:var(--warn)">说不准</text><text x="8.0" y="244.0" font-size="14.5" text-anchor="start" style="fill:var(--warn)">4　汇总一下我这五天做了什么，每件事……</text><text x="188.0" y="265.0" font-size="14" text-anchor="end" style="fill:var(--muted)">weekly-report</text><rect x="196.0" y="252.0" width="126.0" height="16.0" rx="3" style="fill:var(--warn)"/><text x="329.0" y="265.0" font-size="14" text-anchor="start" style="fill:var(--warn)">3</text><text x="188.0" y="286.0" font-size="14" text-anchor="end" style="fill:var(--muted)">team-update</text><rect x="196.0" y="273.0" width="126.0" height="16.0" rx="3" style="fill:var(--warn)"/><text x="329.0" y="286.0" font-size="14" text-anchor="start" style="fill:var(--warn)">3</text><text x="472.0" y="275.0" font-size="14" text-anchor="end" style="fill:var(--warn)">说不准</text>
</svg>
<figcaption>图 9　示意判断器给两个 skill 的分数，高的被打开。橙色两句同分：它们没有提「周报」两个字，而两条说明里判断器认得的其余词组，正好一样。</figcaption>
</figure>

前两句提到了「周报」，`weekly-report` 多一分，赢了。后两句没提，两边同分，模型选哪个就说不准了。

改法有两种。两个 skill 做的是一回事，就合成一个。确实是两件事，就在说明里把界线写出来。比如 `team-update` 其实是写给客户看的，改成「给客户写项目进展说明。内部的周报不要用。」，再考一次，4 句全都归 `weekly-report`。

真的模型上，这件事有多严重？2026 年 5 月的一篇论文量过：让 Claude 做一批任务，每个任务都有对它有用的 skill。先只装有用的，再往里添别的，添到 52、102、202 个，看模型打开了什么：

<figure class="fig">
<svg viewBox="0 0 480 196" role="img" aria-label="skill 库变大时模型打开了什么">
<rect x="96.0" y="6.0" width="14.0" height="14.0" rx="2" style="fill:var(--accent)"/><text x="116.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--fg)">打开了该用的</text><rect x="222.0" y="6.0" width="14.0" height="14.0" rx="2" style="fill:var(--warn)"/><text x="242.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--fg)">只打开了别的</text><rect x="348.0" y="6.0" width="14.0" height="14.0" rx="2" style="fill:var(--line)"/><text x="368.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--fg)">一个都没打开</text><text x="86.0" y="53.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">只装有用的</text><rect x="96.0" y="34" width="283.4" height="28" style="fill:var(--accent)"/><rect x="379.4" y="34" width="38.6" height="28" style="fill:var(--line)"/><text x="106" y="54" font-size="15" style="fill:var(--bg)" font-weight="600">88.0%</text><text x="426.0" y="54.0" font-size="15" text-anchor="start" style="fill:var(--muted)">12.0%</text><text x="86.0" y="95.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">共 52 个</text><rect x="96.0" y="76" width="261.5" height="28" style="fill:var(--accent)"/><rect x="357.5" y="76" width="9.0" height="28" style="fill:var(--warn)"/><rect x="366.5" y="76" width="51.8" height="28" style="fill:var(--line)"/><text x="106" y="96" font-size="15" style="fill:var(--bg)" font-weight="600">81.2%</text><text x="426.0" y="96.0" font-size="15" text-anchor="start" style="fill:var(--muted)">16.1%</text><text x="86.0" y="137.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">共 102 个</text><rect x="96.0" y="118" width="211.9" height="28" style="fill:var(--accent)"/><rect x="307.9" y="118" width="19.0" height="28" style="fill:var(--warn)"/><rect x="326.9" y="118" width="91.1" height="28" style="fill:var(--line)"/><text x="106" y="138" font-size="15" style="fill:var(--bg)" font-weight="600">65.8%</text><text x="426.0" y="138.0" font-size="15" text-anchor="start" style="fill:var(--muted)">28.3%</text><text x="86.0" y="179.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">共 202 个</text><rect x="96.0" y="160" width="174.5" height="28" style="fill:var(--accent)"/><rect x="270.5" y="160" width="23.5" height="28" style="fill:var(--warn)"/><rect x="294.0" y="160" width="124.0" height="28" style="fill:var(--line)"/><text x="106" y="180" font-size="15" style="fill:var(--bg)" font-weight="600">54.2%</text><text x="426.0" y="180.0" font-size="15" text-anchor="start" style="fill:var(--muted)">38.5%</text>
</svg>
<figcaption>图 10　skill 装得越多，模型越少打开该用的那个。蓝色里包括打开了该用的、同时还多开了别的，最多占 1.6%。橙色是只打开了别的，从 0 到 7.3%；灰色是一个都没打开，从 12.0% 到 38.5%。（Haiku 4.5 与 Sonnet 4.6 合计。）</figcaption>
</figure>

最下面一行，装了 202 个，打开了该用的那个的只剩 54.2%。任务的通过率也跟着降了约 21 个百分点。

注意橙色和灰色哪个长。选错的不多，更多的是**一个都没打开**。同年 8 月的另一篇论文装到 30 个，看到的也是这样：失败的主要样子是没想起来用，不是用错。

所以常用的工具都给这张清单设了上限（2026 年 12 月查）。Claude Code 默认只给它窗口的 1%，放不下时，从你最少用的 skill 开始去掉说明，只留名字。Codex 默认的上限是 2%；它的命令行版从 0.176.0 起，默认干脆只放名字和位置，不放说明，所以**名字本身也要看得出是干什么的**：`weekly-report` 可以，`helper` 不行。

不想靠模型判断时，可以自己点名：在 Claude Code 里打 `/weekly-report`，在 Codex 里打 `$weekly-report`，harness 直接把正文放进去。会造成后果的 skill，比如「发布上线」，更适合只许点名、不许模型自己打开，两家都有这个开关。

## 一条规矩该放哪

到这里，你手里能写规矩的地方已经有好几处。它们的区别，看三件事：**谁让它出场，什么时候进上下文，能不能保证做到。**

先看什么时候进。横轴是一次对话从头到尾：

<figure class="fig">
<svg viewBox="0 0 480 280" role="img" aria-label="几种东西各在什么时候进入上下文">
<text x="112.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">启动</text><line x1="112.0" y1="26.0" x2="112.0" y2="246.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="182.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">你提问</text><line x1="182.0" y1="26.0" x2="182.0" y2="246.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="262.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">工具 ①</text><line x1="262.0" y1="26.0" x2="262.0" y2="246.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="346.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">工具 ②</text><line x1="346.0" y1="26.0" x2="346.0" y2="246.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="466.0" y="18.0" font-size="14" text-anchor="end" style="fill:var(--muted)">回答</text><line x1="466.0" y1="26.0" x2="466.0" y2="246.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="100.0" y="53.0" font-size="15" text-anchor="end" style="fill:var(--fg)">AGENTS.md</text><rect x="112.0" y="41.0" width="354.0" height="14.0" rx="2" style="fill:var(--muted)"/><text x="100.0" y="85.0" font-size="15" text-anchor="end" style="fill:var(--accent)">skill</text><rect x="112.0" y="77.5" width="150.0" height="5.0" rx="2" style="fill:var(--accent)"/><rect x="262.0" y="73.0" width="204.0" height="14.0" rx="2" style="fill:var(--ok)"/><text x="100.0" y="117.0" font-size="15" text-anchor="end" style="fill:var(--fg)">MCP 工具</text><rect x="112.0" y="109.5" width="354.0" height="5.0" rx="2" style="fill:var(--muted)"/><rect x="346.0" y="105.0" width="120.0" height="14.0" rx="2" style="fill:var(--muted)"/><text x="100.0" y="149.0" font-size="15" text-anchor="end" style="fill:var(--fg)">RAG</text><rect x="200.0" y="137.0" width="266.0" height="14.0" rx="2" style="fill:var(--muted)"/><rect x="4" y="170" width="472" height="84" rx="8" style="fill:none;stroke:var(--line);stroke-width:1.4;stroke-dasharray:5 4"/><text x="100.0" y="197.0" font-size="15" text-anchor="end" style="fill:var(--fg)">子 Agent</text><rect x="262.0" y="186.0" width="158.0" height="14.0" rx="2" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><rect x="430.0" y="184.0" width="36.0" height="18.0" rx="2" style="fill:var(--muted)"/><text x="100.0" y="233.0" font-size="15" text-anchor="end" style="fill:var(--fg)">hook</text><path d="M248 228 l8 -8 l8 8 l-8 8 z" style="fill:var(--fg)"/><path d="M332 228 l8 -8 l8 8 l-8 8 z" style="fill:var(--fg)"/><text x="476.0" y="272.0" font-size="13.5" text-anchor="end" style="fill:var(--muted)">虚线框里的过程不占这边的上下文，进来的只有总结，和 hook 交回的话</text>
</svg>
<figcaption>图 11　条的粗细表示占多少（示意，没有按比例）。看第二行：skill 开头细，打开之后变粗。hook 的菱形在每次工具执行之前。</figcaption>
</figure>

- **AGENTS.md** 从头到尾都在。
- **skill** 开头只有细细一条说明，打开之后才变粗。
- **MCP 工具**（或者任何工具）开头是工具的说明，调用之后多出一段结果。工具多的时候，也可以像 skill 那样先只放名字，用到再取说明：Harness 那一讲的 tool search 就是这样，Claude Code 对 MCP 工具默认这么做。
- **RAG** 平时什么都没有，问到了，从一大堆资料里取回几段。
- **子 Agent**，也就是主 Agent 派出去的另一个 Agent，在自己的窗口里干活，读了多少都不算在这边，最后只交回一段总结。
- **hook** 在上下文外面运行。它是你写的一小段程序，harness 每到固定的时机就运行它，比如每次要执行工具之前。它平时不占地方，只有拦下一张便条、或者特意要说句话时，那句话才会进来。

再看谁让它出场，各放什么合适：

| 放在哪 | 谁让它出场 | 例子 |
| --- | --- | --- |
| AGENTS.md | 程序，每次都放 | 「回答用中文」「记录在 log.md」 |
| skill | 模型，读了说明自己决定 | 周报怎么写 |
| MCP 工具 | 模型，写便条去调 | 到公司的工时系统里取记录 |
| RAG | 程序或模型，拿问题去检索 | 三百页制度里，讲出差的那几段 |
| 子 Agent | 模型，派出去 | 读完 40 个人的记录，交回一页 |
| hook | 程序，到时机就运行 | 周报里出现客户名字就拦下 |

第三件事，能不能保证做到，是最要紧的一条线：**AGENTS.md 和 skill 都是写给模型看的文字，模型多半照做，但没有保证。** 只有 hook 是程序说了算。

拿表里最后一行举例。「周报里不许出现客户的名字」，写在 `SKILL.md` 里，模型偶尔还是会漏。写成 hook 是这样一小段程序：

```python
import json
import sys

call = json.load(sys.stdin)                     # harness 把这张便条交给它
text = json.dumps(call, ensure_ascii=False)
if "客户甲" in text:
    print("周报里出现了客户的名字，先去掉再写", file=sys.stderr)
    sys.exit(2)                                 # 2：别执行，把上面那句话交回模型
```

harness 每次执行工具之前，先运行它，并把便条的内容交给它。退出码是程序结束时留下的一个数字，Harness 那一讲见过。留下的是 2，harness 就不执行这张便条，把那句话交回模型。（这是 Claude Code 的约定；Codex 也有 hook。）拿两张写文件的便条试一次：没有客户名字的，退出码 0，照常往下走；有「客户甲」的，退出码 2，拦下。模型同不同意，都是这个结果。

前提是 hook 自己跑得完。电脑上没装 Python、这段程序中途报错（留下的是 1，不是 2）、跑得太久被掐断，Claude Code 默认一般都会放行。真要守住，得在配置里给它写上 `"onFailure": "block"`（2.1.295 版起才有），装好以后故意违反一次，看它拦不拦。

它也只在自己的时机上管用。这个 hook 守的是「执行工具之前」，周报要写进文件，才会经过它；模型像前面那样把周报直接写在回答里，没有用工具，它就看不见。想连回答也查，要再放一个在「回答写完之后」的时机上。

碰到一条新规矩，按这个顺序问自己，停在第一个「是」：

1. 必须次次做到，不能指望模型记得？**hook**。
2. 要连到外面的系统才办得到？**MCP 工具**。
3. 几乎每次对话都用得上，一两句能说完？**AGENTS.md**。
4. 是一类任务的做法，有步骤、有格式？**skill**。
5. 是一大堆资料，每次只用得上几段？**RAG**。
6. 过程很长，你只要结论？**子 Agent**。

它们也常常一起用：MCP 工具负责把工时记录取回来，skill 负责说清楚拿到之后怎么写。

<details class="pause"><summary>停一下：「周报写完，要按公司的四条标准自己检查一遍再交给我」，这条放哪？</summary>

放进 `weekly-report` 这个 skill，在正文后面加第 6 步。

按顺序问：必须次次做到吗？漏一次也不要紧，你自己还会看。要连外面的系统吗？不用。每次对话都用得上吗？只有写周报时才用。是一类任务的做法吗？是，停在这里。

四条标准如果很长，就单独写成 `references/checklist.md`，正文里写一句「写完后读 references/checklist.md，逐条检查」，用到才打开。要是其中一条是「总工时必须等于脚本算出的数」，这种能用规则查的，再写一个检查脚本让它运行，更稳。

</details>

## 什么时候不值得写

- **只做一次的事**，直接说就行。同一段要求第三次粘贴的时候，再写也不迟。
- **模型本来就做得好的事。** 写了反而碍事，还可能根本不被打开：模型觉得自己能办，就不会去翻说明书。
- **看一眼代码就知道的事。** 它自己会看。

有一组实测可以参考。SkillsBench 用 87 个任务、18 种模型和 harness 的搭配，每个任务分两种做法，一种带上人写好的 skill，一种不带。平均通过率从 33.9% 升到 50.5%，但其中 13 个任务带了 skill 反而更差，常见的原因是 skill 规定了一套太重的流程，挤掉了模型原来更直接的做法。他们还试了让模型自己先写 skill、再拿着它去做，在测过的三种搭配上都比不带还低，低 8.1 到 11.5 个百分点。

所以判断一个 skill 该不该留，办法和它一样：挑几个真实的任务，开新的对话，有它没它各跑一遍，对着看结果。让 AI 帮你起草可以，起草完要自己读、自己试。

## 装别人写的 skill 之前

网上能下载到很多现成的 skill。装之前想清楚它是什么：正文会原样进入你的上下文，模型把它当成该照做的话；脚本会在你的电脑上运行。所以它等于装一个软件，再加上一份给模型的指令。MCP 那一讲说的几道防护，看来路、只给够用的权限、分级审批，在这里照样适用。

还有一点是 skill 特有的。这一讲反复说脚本的源码不进上下文，反过来就是：**模型不会替你看见脚本里写了什么。** 装之前，把文件夹里每个文件都打开读一遍，尤其是 `scripts/` 里的。

## 实验里讲了什么

1. **拆开一个 skill**：`SKILL.md` 可以直接改，页面真的解析它、按公开规范逐条检查，并数出三级各多少 token；几个按钮各注入一种常见的写错。
2. **跟着走五次请求**：一步一步看上下文里多了什么。可以改 `log.md`，脚本和最后的周报跟着变；可以勾上「先把源码读一遍」，看多花多少。
3. **考那一行说明**：直接改说明，10 句话马上重考，精确率、召回率实时算；可以加上 5 句没见过的，也可以自己添句子。
4. **谁抢了谁**：六个 skill 放在一起打分，改两条说明，看哪几句说不准、哪几句没人接。
5. **该放哪**：12 条常见的规矩，先自己分，再看理由。

## 和前后两讲的关系

往前看，工具调用给了便条，Agent Loop 给了循环，Harness 那一讲用一条列表提过「先给目录，用到再展开」。这一讲把它落到一个真的文件夹上：什么时候展开，凭什么展开，展开的是哪一部分。上一讲的模型当场写程序，这一讲的脚本事先写好，两者常常配着用。

下一讲看一类特别的工具：让 AI 浏览网页、操作电脑。那里会碰到同一个问题：网页上的字，和别人写的 skill 一样，会原样进入模型的上下文。

## 延伸阅读

- [Agent Skills 开放规范](https://agentskills.io/specification)；同一网站的[怎样改说明](https://agentskills.io/skill-creation/optimizing-descriptions)与[怎样让自己的 Agent 支持 skill](https://agentskills.io/client-implementation/adding-skills-support)。
- Anthropic，[Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)（2025-10-16）；[Agent Skills 文档](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)。
- Claude Code 文档，[Extend Claude Code](https://code.claude.com/docs/en/features-overview)：CLAUDE.md、skill、子 Agent、hook、MCP 逐项对照；[Skills](https://code.claude.com/docs/en/skills)。
- OpenAI，[Build skills](https://learn.chatgpt.com/docs/build-skills)：Codex 怎么放清单、为什么默认去掉说明。
- Hongwen Song、Song Wei，[More Skills, Worse Agents?](https://arxiv.org/abs/2605.24050)（2026）。图 10 的数据来自它的表 2。
- Jinyi Han 等，[Skill-Use: Can LLMs Actually Use Skills in Agentic Harnesses?](https://arxiv.org/abs/2608.04828)（2026）。
- Xiangyi Li 等，[SkillsBench](https://arxiv.org/abs/2602.12670)（2026，第 4 版）。
