---
title: "AI 写代码是怎么回事：Claude Code、Codex 这类工具在做什么"
description: "用一个只有两个文件的小仓库从头走到尾：平均分算错了，让 AI 修好。从你说一句话，到它读文件、提出修改、跑测试、改错了再改、你看 diff、commit，每一步真实的输入和输出都摆出来。再手算一张表看 diff 是怎么来的，数一数三种权限模式各要你点几次头，看清先存档和不存档差在哪。五个可交互实验。"
pubDate: 2026-10-17
updatedDate: 2026-12-28
tags: ["入门", "工具", "AI 编程", "Claude Code", "Codex", "Agent"]
lab: /labs/ai-coding-tools/
series: ai-mastery
order: 3.8
---

<!-- 本文由 labs-src/ai-coding-tools/toy.py 从 article.src.md 生成，图、命令输出和数字都由脚本跑出来。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

以前用 AI 写代码，是在聊天框里描述问题，把它给的代码复制回自己的文件，运行，报错了再把报错贴回去。Claude Code、Codex 这类工具把搬运交给了程序：**模型说要读哪个文件、改哪几行、跑什么命令，程序照着做，把结果交回给模型，模型看了再决定下一步，一圈一圈转，直到做完。** 你从「搬运工」变成了「提需求和验收的人」。

验收靠三样本事：看得懂 diff，知道哪些动作该先问你，动手之前先 commit。这一讲用一个很小的 bug（程序里的错误），把它们全部走一遍。

## 贯穿的例子：一个算错的平均分

仿照 Git 那一讲，建一个小仓库 `demo`，这次里面放两个文件。第一个是 `score.js`，作用是算平均分：

```js
export function average(list) {
  let sum = 0;
  for (const x of list) sum += x;
  return sum / 2;
}
```

这是 JavaScript，《读懂代码》那一讲对照过它的写法。一共五行，逐行说：

1. 定义一个函数，名字叫 `average`（平均）：交给它一个列表 `list`，比如 `[4, 6]`，它算完交回一个数。`export` 的意思是「别的文件也可以用它」。
2. 准备一个 `sum`（总和），从 0 开始。
3. 把列表里的数一个一个取出来，每取出一个（叫它 `x`），就加到 `sum` 上。
4. 交回 `sum` 除以 2 的结果。
5. 右花括号，函数到此为止。

问题出在第 4 行：写它的人当时只试过两个数，就把「除以 2」写死了。

第二个文件是 `test.js`，专门检查 `average` 算得对不对，也就是上一讲流水线里跑的那种**测试**：

```js
import { average } from './score.js';

check([4, 6], 5);
check([3, 5, 4], 4);

function check(list, want) {
  const got = average(list);
  const mark = got === want ? '✓' : '✗';
  console.log(mark, list, '得到', got, '应该是', want);
}
```

只要看中间两行。`check([4, 6], 5)` 说的是「4 和 6 的平均分应该是 5」，`check([3, 5, 4], 4)` 说的是「3、5、4 的平均分应该是 4」。下面那一段负责比较：算出来的数和应该得到的数一样就打 ✓，不一样就打 ✗。

用 Node.js 运行它（命令是 `node`）：

```
$ node test.js
✓ [ 4, 6 ] 得到 5 应该是 5
✗ [ 3, 5, 4 ] 得到 6 应该是 4
```

第二条错了。手算一遍，看看错在哪：

$$
\begin{aligned}
4 + 6 &= 10, & 10 \div 2 &= 5 \\
3 + 5 + 4 &= 12, & 12 \div 2 &= 6
\end{aligned}
$$

三个数的平均分应该除以 3，$12 \div 3 = 4$，它却还是除以 2。

<figure class="fig">
<svg viewBox="0 0 480 128" role="img" aria-label="两组分数各自怎么算：两个数时除以 2 正好对，三个数时除以 2 就错">
<rect x="10.0" y="12.0" width="34.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="27.0" y="36.1" font-size="17" text-anchor="middle" style="fill:var(--fg)">4</text><rect x="50.0" y="12.0" width="34.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="67.0" y="36.1" font-size="17" text-anchor="middle" style="fill:var(--fg)">6</text><line x1="136.0" y1="30.0" x2="156.0" y2="30.0" style="stroke:var(--muted);stroke-width:2"/><path d="M164.0 30.0 L154.9 34.1 L154.9 25.9 z" style="fill:var(--muted)"/><text x="172.0" y="36.0" font-size="16" text-anchor="start" style="fill:var(--fg)">和 10</text><line x1="222.0" y1="30.0" x2="242.0" y2="30.0" style="stroke:var(--muted);stroke-width:2"/><path d="M250.0 30.0 L240.9 34.1 L240.9 25.9 z" style="fill:var(--muted)"/><rect x="258.0" y="12.0" width="48.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="282.0" y="35.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">÷ 2</text><line x1="314.0" y1="30.0" x2="334.0" y2="30.0" style="stroke:var(--muted);stroke-width:2"/><path d="M342.0 30.0 L332.9 34.1 L332.9 25.9 z" style="fill:var(--muted)"/><rect x="350.0" y="12.0" width="36.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="368.0" y="36.1" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--ok)">5</text><text x="396.0" y="36.0" font-size="15" text-anchor="start" style="fill:var(--muted)">应该是 5</text><rect x="10.0" y="78.0" width="34.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="27.0" y="102.1" font-size="17" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="50.0" y="78.0" width="34.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="67.0" y="102.1" font-size="17" text-anchor="middle" style="fill:var(--fg)">5</text><rect x="90.0" y="78.0" width="34.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="107.0" y="102.1" font-size="17" text-anchor="middle" style="fill:var(--fg)">4</text><line x1="136.0" y1="96.0" x2="156.0" y2="96.0" style="stroke:var(--muted);stroke-width:2"/><path d="M164.0 96.0 L154.9 100.1 L154.9 91.9 z" style="fill:var(--muted)"/><text x="172.0" y="102.0" font-size="16" text-anchor="start" style="fill:var(--fg)">和 12</text><line x1="222.0" y1="96.0" x2="242.0" y2="96.0" style="stroke:var(--muted);stroke-width:2"/><path d="M250.0 96.0 L240.9 100.1 L240.9 91.9 z" style="fill:var(--muted)"/><rect x="258.0" y="78.0" width="48.0" height="36.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><text x="282.0" y="101.8" font-size="16" text-anchor="middle" style="fill:var(--warn)">÷ 2</text><line x1="314.0" y1="96.0" x2="334.0" y2="96.0" style="stroke:var(--muted);stroke-width:2"/><path d="M342.0 96.0 L332.9 100.1 L332.9 91.9 z" style="fill:var(--muted)"/><rect x="350.0" y="78.0" width="36.0" height="36.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><text x="368.0" y="102.1" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--warn)">6</text><text x="396.0" y="102.0" font-size="15" text-anchor="start" style="fill:var(--muted)">应该是 4</text>
</svg>
<figcaption>图 1　看橙色的「÷ 2」。上面一组正好两个数，除以 2 是对的；下面一组有三个数，还是除以 2，就算成了 6。</figcaption>
</figure>

这两个文件已经 commit 过一次，提交编号是 `9a78bb6`。现在的任务是：让 AI 把这个 bug 修好。

（下面模型说的话是为讲课写的示意；代码、运行结果、diff 和提交编号，都是在一个真的仓库里跑出来的。）

## 在聊天框里修，和让工具修

先想想在聊天框里怎么修。你把 `score.js` 复制过去（第 ① 趟），把它给的新代码贴回文件（②），自己运行一遍（③）。如果还是不对，再把报错复制过去（④），把第二版贴回来（⑤），再运行（⑥）。

<figure class="fig">
<svg viewBox="0 0 480 364" role="img" aria-label="在聊天框里修代码时人要来回搬六次，用工具时来回由程序完成">
<text x="8.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">在聊天框里修：每一趟都是你在搬</text><rect x="8.0" y="34.0" width="104.0" height="186.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="60.0" y="123.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">聊天框</text><text x="60.0" y="145.0" font-size="16" text-anchor="middle" style="fill:var(--accent)">里的 AI</text><rect x="368.0" y="34.0" width="104.0" height="186.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="420.0" y="123.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">你的项目</text><text x="420.0" y="145.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">文件夹</text><text x="240.0" y="51.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">① 复制代码，贴过去</text><line x1="360.0" y1="58.0" x2="128.0" y2="58.0" style="stroke:var(--fg);stroke-width:1.6"/><path d="M120.0 58.0 L129.1 53.9 L129.1 62.1 z" style="fill:var(--fg)"/><text x="240.0" y="81.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">② 把答案贴回文件</text><line x1="120.0" y1="88.0" x2="352.0" y2="88.0" style="stroke:var(--fg);stroke-width:1.6"/><path d="M360.0 88.0 L350.9 92.1 L350.9 83.9 z" style="fill:var(--fg)"/><text x="240.0" y="111.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">③ 自己运行，出错了</text><text x="240.0" y="141.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">④ 复制报错，贴过去</text><line x1="360.0" y1="148.0" x2="128.0" y2="148.0" style="stroke:var(--fg);stroke-width:1.6"/><path d="M120.0 148.0 L129.1 143.9 L129.1 152.1 z" style="fill:var(--fg)"/><text x="240.0" y="171.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">⑤ 再贴回文件</text><line x1="120.0" y1="178.0" x2="352.0" y2="178.0" style="stroke:var(--fg);stroke-width:1.6"/><path d="M360.0 178.0 L350.9 182.1 L350.9 173.9 z" style="fill:var(--fg)"/><text x="240.0" y="201.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">⑥ 自己再运行一次</text><text x="8.0" y="254.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">交给工具修：来回由程序跑</text><rect x="8.0" y="268.0" width="104.0" height="56.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="60.0" y="301.8" font-size="16" text-anchor="middle" style="fill:var(--accent)">模型</text><rect x="188.0" y="268.0" width="104.0" height="56.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="240.0" y="292.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">程序</text><text x="240.0" y="313.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">读 · 改 · 跑</text><rect x="368.0" y="268.0" width="104.0" height="56.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="420.0" y="302.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">你的项目</text><line x1="118.0" y1="287.0" x2="174.0" y2="287.0" style="stroke:var(--accent);stroke-width:2"/><path d="M182.0 287.0 L172.9 291.1 L172.9 282.9 z" style="fill:var(--accent)"/><line x1="182.0" y1="306.0" x2="126.0" y2="306.0" style="stroke:var(--muted);stroke-width:2"/><path d="M118.0 306.0 L127.1 301.9 L127.1 310.1 z" style="fill:var(--muted)"/><line x1="298.0" y1="287.0" x2="354.0" y2="287.0" style="stroke:var(--muted);stroke-width:2"/><path d="M362.0 287.0 L352.9 291.1 L352.9 282.9 z" style="fill:var(--muted)"/><line x1="362.0" y1="306.0" x2="306.0" y2="306.0" style="stroke:var(--muted);stroke-width:2"/><path d="M298.0 306.0 L307.1 301.9 L307.1 310.1 z" style="fill:var(--muted)"/><text x="240.0" y="352.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">你：说需求，点同意，最后看 diff</text>
</svg>
<figcaption>图 2　上半边的六趟全是你的手工活；下半边同样的来回还在，只是换成了程序在跑。</figcaption>
</figure>

麻烦不只是累。聊天框里的 AI 看不到你的文件夹，也没法在你的项目里运行代码，它知道的只有你贴过去的那几行。你漏贴一个文件，它就少知道一件事；你不把报错贴回去，它就不知道自己写错了。

看图 2 的下半边。工具在模型和项目之间多放了一个**程序**，也就是你安装的 Claude Code、Codex 本身。程序和模型约定好几样动作：读文件、改文件、搜索、跑命令。模型想做哪一样，就用文字写出来，比如「我要读 `score.js`」；程序看到后真的去读，把内容交回给模型。

注意，模型和你的项目之间没有线。**模型自己碰不到你的电脑，每个动作都要经过程序。** 所以程序也是把关的地方：它可以照做，也可以先停下来问你。

## 三样东西：模型、工具、循环

把图 2 的下半边拆开，这类工具一共就三样东西：

1. **一个大模型**：读懂需求，决定下一步做什么，写出代码。
2. **几样工具**：读文件、改文件、搜索、跑命令，由程序执行。
3. **一个循环**：每做完一个动作，结果交回给模型，模型看了再决定下一个动作。

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="读文件、改文件、跑命令、看结果组成的循环，模型在中间">
<path d="M300.0 36.0 Q386.0 42.0 393.2 107.0" style="fill:none;stroke:var(--muted);stroke-width:2.2"/><path d="M394.0 114.0 L388.9 105.4 L397.0 104.5 z" style="fill:var(--muted)"/><path d="M394.0 190.0 Q384.0 246.0 309.0 249.7" style="fill:none;stroke:var(--muted);stroke-width:2.2"/><path d="M302.0 250.0 L310.9 245.5 L311.3 253.6 z" style="fill:var(--muted)"/><path d="M178.0 250.0 Q92.0 246.0 85.5 216.8" style="fill:none;stroke:var(--muted);stroke-width:2.2"/><path d="M84.0 210.0 L90.0 218.0 L82.0 219.8 z" style="fill:var(--muted)"/><path d="M84.0 114.0 Q92.0 42.0 171.0 36.5" style="fill:none;stroke:var(--muted);stroke-width:2.2"/><path d="M178.0 36.0 L169.2 40.7 L168.6 32.6 z" style="fill:var(--muted)"/><circle cx="240" cy="140" r="33" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="240.0" y="146.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="149.0" y1="140.0" x2="196.0" y2="140.0" style="stroke:var(--accent);stroke-width:1.8"/><path d="M202.0 140.0 L194.7 143.3 L194.7 136.7 z" style="fill:var(--accent)"/><path d="M143.0 140.0 L150.3 136.7 L150.3 143.3 z" style="fill:var(--accent)"/><line x1="284.0" y1="140.0" x2="331.0" y2="140.0" style="stroke:var(--accent);stroke-width:1.8"/><path d="M337.0 140.0 L329.7 143.3 L329.7 136.7 z" style="fill:var(--accent)"/><path d="M278.0 140.0 L285.3 136.7 L285.3 143.3 z" style="fill:var(--accent)"/><line x1="240.0" y1="84.0" x2="240.0" y2="97.0" style="stroke:var(--accent);stroke-width:1.8"/><path d="M240.0 103.0 L236.7 95.7 L243.3 95.7 z" style="fill:var(--accent)"/><path d="M240.0 78.0 L243.3 85.3 L236.7 85.3 z" style="fill:var(--accent)"/><line x1="240.0" y1="183.0" x2="240.0" y2="194.0" style="stroke:var(--accent);stroke-width:1.8"/><path d="M240.0 200.0 L236.7 192.7 L243.3 192.7 z" style="fill:var(--accent)"/><path d="M240.0 177.0 L243.3 184.3 L236.7 184.3 z" style="fill:var(--accent)"/><rect x="188.0" y="12.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:2"/><text x="240.0" y="36.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">读文件</text><text x="240.0" y="70.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">看清现状</text><rect x="344.0" y="120.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:2"/><text x="396.0" y="144.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">改文件</text><text x="396.0" y="180.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">动手</text><rect x="188.0" y="228.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:2"/><text x="240.0" y="252.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">跑命令</text><text x="240.0" y="218.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">真的运行一次</text><rect x="32.0" y="120.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="84.0" y="144.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">看结果</text><text x="84.0" y="180.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">对了就停，</text><text x="84.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">不对再来一圈</text>
</svg>
<figcaption>图 3　工具的工作循环。看蓝色的双向箭头：读、改、跑由程序去做，每做完一样，结果都交回给中间的模型，由它决定下一步。</figcaption>
</figure>

模型 + 工具 + 循环，就叫 **Agent**。它和聊天机器人的区别是：能自己动手，能看到动手的结果，再决定下一步。

顺序不是死的。模型可以连读三个文件再改，也可以先跑一遍测试再读。下面就跟着它转几圈。

## 从头走一遍

打开终端，先进到项目文件夹里，再启动工具：

```
$ cd demo
$ claude
```

（这是 Claude Code。Codex 的命令是 `codex`。原来的 Cursor 现在改名叫 Grok Build，命令是 `grok`。用桌面应用或编辑器插件时，对应的动作是「打开这个文件夹」。）

先 `cd` 再启动很重要：**你在哪个文件夹里启动它，它就把哪个文件夹当成项目。** 要是在用户主文件夹里启动，它面前的「项目」就是你的全部文件。

下面一共 14 步，编号和后面的图 7、实验 00 一样。

### 第 1 步：你说一句话

> score.js 里的 average 算错了：average([3, 5, 4]) 得到 6，应该是 4。请找出原因并修好。只改 score.js，函数名不变，不要引入新的库。先读文件，告诉我你打算怎么改，我同意后再动手。改完运行 node test.js，两条都通过才算完成。

为什么要写这么细，后面专门有一节讲。

### 第 2、3 步：它读文件

模型手里现在只有你这句话，没有代码。它写出第一个请求：读 `score.js`。程序去读，把那 5 行代码交回给它。接着它请求读 `test.js`，程序又交回 10 行。

读文件不会改变任何东西，所以工具通常不来问你，直接就读了。

### 第 4 步：它先把错误跑出来

模型请求运行 `node test.js`。命令能做的事太多，所以工具先停下来问你一句。（工具有好几档模式，这里用的是每一步都问你的那一档，后面细讲。）问的话大致是这样，各家的措辞不同：

```
要运行：node test.js
  1. 同意
  2. 同意，这条命令以后不用再问
  3. 不同意
```

你选了 1。程序在你的电脑上真的运行它，把屏幕上打出来的字原样交回给模型：

```
✓ [ 4, 6 ] 得到 5 应该是 5
✗ [ 3, 5, 4 ] 得到 6 应该是 4
```

先跑一遍有两个用处。第一，确认问题真的存在，和你说的一样。第二，有了一个明确的终点：等这个 ✗ 变成 ✓，并且另一条还是 ✓，就算修好了。

### 第 5、6 步：它说打算，你点头

你要求过「告诉我你打算怎么改」，所以它这时不动手，先说话：

> average 把总和固定除以 2，所以只有正好两个数时才对。[3, 5, 4] 有三个数，应该除以 3。我打算把 score.js 第 4 行的 2 改成 3，可以吗？

<details class="pause"><summary>停一下：你会同意吗？把 2 换成 3 之后，两条检查各会得到多少？</summary>

第二条：$3 + 5 + 4 = 12$，$12 \div 3 = 4$，对了。

第一条：$4 + 6 = 10$，$10 \div 3 \approx 3.33$，应该是 5，错了。

修好一条，弄坏一条。没看出来也很正常，接着往下看它是怎么被拦住的。

</details>

假设你没有细算，听着有道理，就回了一句「可以，改吧」。

### 第 7 步：它提出修改

改一个已有的文件时，模型一般不会把整个文件重写一遍。它交给程序的是两段文字：在文件里找到哪一段，换成哪一段。

<figure class="fig">
<svg viewBox="0 0 480 84" role="img" aria-label="模型提出的修改由两段文字组成：要找的原文和要换成的新文">
<text x="10.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--muted)">找到这一段</text><rect x="10.0" y="34.0" width="206.0" height="40.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.6"/><text x="24.0" y="60.0" font-size="16" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">return sum / 2;</text><line x1="224.0" y1="54.0" x2="248.0" y2="54.0" style="stroke:var(--muted);stroke-width:2.2"/><path d="M256.0 54.0 L246.9 58.1 L246.9 49.9 z" style="fill:var(--muted)"/><text x="264.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--muted)">换成这一段</text><rect x="264.0" y="34.0" width="206.0" height="40.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="278.0" y="60.0" font-size="16" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">return sum / 3;</text>
</svg>
<figcaption>图 4　模型提出的修改只有两段文字。程序在 <code>score.js</code> 里找到左边这段，换成右边这段，其余地方一个字不动。</figcaption>
</figure>

Claude Code 的编辑工具就是这样工作的：要找的那一段必须和文件里的原文一字不差，默认还只能出现一次，对不上就不执行。这样改的是哪里清清楚楚，不会改错地方。

改文件之前，工具又停下来，把要改的地方拿给你看：

```diff
-  return sum / 2;
+  return sum / 3;
```

你点了同意，程序把文件改掉。

### 第 8、9 步：跑一遍，还是错

模型请求再跑一遍检查。工具照样先问，你点了同意：

```
$ node test.js
✗ [ 4, 6 ] 得到 3.3333333333333335 应该是 5
✓ [ 3, 5, 4 ] 得到 4 应该是 4
```

第二条对了，第一条却坏了：$10 \div 3 \approx 3.33$，应该是 5。（屏幕上那一长串 3 的末尾多出一个 5，是电脑用有限的位数存小数留下的误差，不用管。）

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="第二圈：改成除以 3，运行后第一条检查出错">
<path d="M300.0 36.0 Q386.0 42.0 393.2 107.0" style="fill:none;stroke:var(--line);stroke-width:1.6"/><path d="M394.0 114.0 L388.9 105.4 L397.0 104.5 z" style="fill:var(--line)"/><path d="M394.0 190.0 Q384.0 246.0 309.0 249.7" style="fill:none;stroke:var(--muted);stroke-width:2.2"/><path d="M302.0 250.0 L310.9 245.5 L311.3 253.6 z" style="fill:var(--muted)"/><path d="M178.0 250.0 Q92.0 246.0 85.5 216.8" style="fill:none;stroke:var(--muted);stroke-width:2.2"/><path d="M84.0 210.0 L90.0 218.0 L82.0 219.8 z" style="fill:var(--muted)"/><path d="M84.0 114.0 Q92.0 42.0 171.0 36.5" style="fill:none;stroke:var(--line);stroke-width:1.6"/><path d="M178.0 36.0 L169.2 40.7 L168.6 32.6 z" style="fill:var(--line)"/><circle cx="240" cy="140" r="33" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="240.0" y="146.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="279.0" y1="140.0" x2="331.0" y2="140.0" style="stroke:var(--accent);stroke-width:2.4"/><path d="M339.0 140.0 L329.9 144.1 L329.9 135.9 z" style="fill:var(--accent)"/><rect x="188.0" y="12.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="240.0" y="36.8" font-size="16" text-anchor="middle" style="fill:var(--muted)">读文件</text><rect x="344.0" y="120.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="396.0" y="144.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">改文件</text><text x="396.0" y="180.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">÷ 2 换成 ÷ 3</text><rect x="188.0" y="228.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="240.0" y="252.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">跑命令</text><text x="240.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">[4, 6] 得到 3.33</text><text x="240.0" y="218.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">应该是 5</text><rect x="32.0" y="120.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="84.0" y="144.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">看结果</text><text x="84.0" y="180.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">÷ 3 也不对，</text><text x="84.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">再改</text>
</svg>
<figcaption>图 5　第 7 步到第 9 步。改成除以 3 之后，原来对的那一条反而错了，模型看到结果，决定再改。</figcaption>
</figure>

这几行字又交回给了模型。它看到新的 ✗，重新想：除数不该是一个固定的数，列表里有几个数，就该除以几。在 JavaScript 里，`list.length` 就是列表的长度。

这是整个过程里最要紧的一步。模型提出 `/ 3` 的时候，说得同样有条有理。错误不是靠它更小心发现的，而是**真的运行了一次，并且运行结果回到了它手里**。在聊天框里，这一趟要靠你来跑。

### 第 10、11 步：再改，再跑

它提出第二次修改，你点同意：

```diff
-  return sum / 3;
+  return sum / list.length;
```

再跑一遍，同样先问你、你点同意：

```
$ node test.js
✓ [ 4, 6 ] 得到 5 应该是 5
✓ [ 3, 5, 4 ] 得到 4 应该是 4
```

$10 \div 2 = 5$，$12 \div 3 = 4$，两条都对了。

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="第三圈：改成除以个数，两条检查都通过">
<path d="M300.0 36.0 Q386.0 42.0 393.2 107.0" style="fill:none;stroke:var(--line);stroke-width:1.6"/><path d="M394.0 114.0 L388.9 105.4 L397.0 104.5 z" style="fill:var(--line)"/><path d="M394.0 210.0 Q384.0 246.0 309.0 249.7" style="fill:none;stroke:var(--muted);stroke-width:2.2"/><path d="M302.0 250.0 L310.9 245.5 L311.3 253.6 z" style="fill:var(--muted)"/><path d="M178.0 250.0 Q92.0 246.0 85.5 216.8" style="fill:none;stroke:var(--muted);stroke-width:2.2"/><path d="M84.0 210.0 L90.0 218.0 L82.0 219.8 z" style="fill:var(--muted)"/><path d="M84.0 114.0 Q92.0 42.0 171.0 36.5" style="fill:none;stroke:var(--line);stroke-width:1.6"/><path d="M178.0 36.0 L169.2 40.7 L168.6 32.6 z" style="fill:var(--line)"/><circle cx="240" cy="140" r="33" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="240.0" y="146.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="279.0" y1="140.0" x2="331.0" y2="140.0" style="stroke:var(--accent);stroke-width:2.4"/><path d="M339.0 140.0 L329.9 144.1 L329.9 135.9 z" style="fill:var(--accent)"/><rect x="188.0" y="12.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="240.0" y="36.8" font-size="16" text-anchor="middle" style="fill:var(--muted)">读文件</text><rect x="344.0" y="120.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="396.0" y="144.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">改文件</text><text x="396.0" y="180.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">÷ 3 换成</text><text x="396.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">÷ 数的个数</text><rect x="188.0" y="228.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="240.0" y="252.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">跑命令</text><text x="240.0" y="218.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">两条都对</text><rect x="32.0" y="120.0" width="104.0" height="38.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="84.0" y="144.8" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">看结果</text><text x="84.0" y="180.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">都对了，</text><text x="84.0" y="200.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">停下来汇报</text>
</svg>
<figcaption>图 6　第 10 步和第 11 步。这一圈两条检查都通过，循环停下。</figcaption>
</figure>

### 第 12 步：它汇报

> 修好了。原因：average 把总和固定除以 2，只有两个数时才对。改法：score.js 第 4 行改成除以 list.length。两条检查都通过。只改了这一行，请看一下 diff 再提交。

汇报是它的说法。你要验收的是改动本身。

### 第 13 步：你看 diff

Git 那一讲学过 `git diff`：它比的是工作区和暂存区。这次还没有 `git add` 过，暂存区里就是最近一次提交的内容，所以看到的正是「存档之后变了哪几行」。

```diff
$ git diff
diff --git a/score.js b/score.js
index 48058d8..a3e816f 100644
--- a/score.js
+++ b/score.js
@@ -1,5 +1,5 @@
 export function average(list) {
   let sum = 0;
   for (const x of list) sum += x;
-  return sum / 2;
+  return sum / list.length;
 }
```

前四行说的是哪个文件、从哪一份变到哪一份。`@@` 开头的那行下一节讲。要看的是最后六行：开头是空格的四行没变，`-` 开头、红色的一行是删掉的，`+` 开头、绿色的一行是加上的。改一行，在 diff 里就是一减一加。

对着 diff 问三个问题：

- 它动了哪些文件？只有 `score.js`，符合要求。
- 它动了哪些地方？只有第 4 行，没有顺手改别的。
- 新的这一行我看得懂吗？总和除以个数，对。

还有一处值得注意：中间那次 `/ 3` 没有出现。`git diff` 只比较开头和结尾，走过的弯路不算。

### 第 14 步：你存档

三个问题都答得上来，提交。`-am` 是 Git 那一讲用过的写法，把改过的文件一次 add 并提交：

```
$ git commit -am "修复平均分：除以实际个数"
[main 19f9133] 修复平均分：除以实际个数
 1 file changed, 1 insertion(+), 1 deletion(-)
```

把 14 步放在一起看：

<figure class="fig">
<svg viewBox="0 0 480 456" role="img" aria-label="一次修改的 14 步，按你、模型、程序三方排列">
<text x="62.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">你</text><line x1="62.0" y1="30.0" x2="62.0" y2="444.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 5"/><text x="218.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="218.0" y1="30.0" x2="218.0" y2="444.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 5"/><text x="399.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">程序</text><line x1="399.0" y1="30.0" x2="399.0" y2="444.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 5"/><rect x="4.0" y="36" width="116" height="28" rx="6" style="fill:var(--bg);stroke:var(--fg);stroke-width:1.6"/><text x="62.0" y="55.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">1 说需求</text><rect x="145.0" y="74" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="93.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">2 读 score.js</text><rect x="324.0" y="74" width="150" height="28" rx="6" style="fill:var(--bg);stroke:var(--muted);stroke-width:1.6"/><text x="399.0" y="93.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">交回 5 行代码</text><line x1="294.0" y1="88.0" x2="313.0" y2="88.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M321.0 88.0 L311.9 92.1 L311.9 83.9 z" style="fill:var(--muted)"/><rect x="145.0" y="112" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="131.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">3 读 test.js</text><rect x="324.0" y="112" width="150" height="28" rx="6" style="fill:var(--bg);stroke:var(--muted);stroke-width:1.6"/><text x="399.0" y="131.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">交回 10 行代码</text><line x1="294.0" y1="126.0" x2="313.0" y2="126.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M321.0 126.0 L311.9 130.1 L311.9 121.9 z" style="fill:var(--muted)"/><rect x="145.0" y="150" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="169.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">4 跑检查</text><rect x="324.0" y="150" width="150" height="28" rx="6" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.6"/><text x="399.0" y="169.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">6，应该是 4</text><line x1="294.0" y1="164.0" x2="313.0" y2="164.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M321.0 164.0 L311.9 168.1 L311.9 159.9 z" style="fill:var(--muted)"/><rect x="4.0" y="188" width="116" height="28" rx="6" style="fill:var(--bg);stroke:var(--fg);stroke-width:1.6"/><text x="62.0" y="207.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">6 可以，改吧</text><rect x="145.0" y="188" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="207.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">5 说打算怎么改</text><line x1="142.0" y1="202.0" x2="131.0" y2="202.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M123.0 202.0 L132.1 197.9 L132.1 206.1 z" style="fill:var(--muted)"/><rect x="145.0" y="226" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">7 改成 ÷ 3</text><rect x="324.0" y="226" width="150" height="28" rx="6" style="fill:var(--bg);stroke:var(--muted);stroke-width:1.6"/><text x="399.0" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">已改</text><line x1="294.0" y1="240.0" x2="313.0" y2="240.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M321.0 240.0 L311.9 244.1 L311.9 235.9 z" style="fill:var(--muted)"/><rect x="145.0" y="264" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="283.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">8 跑检查</text><rect x="324.0" y="264" width="150" height="28" rx="6" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.6"/><text x="399.0" y="283.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">3.33，应该是 5</text><line x1="294.0" y1="278.0" x2="313.0" y2="278.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M321.0 278.0 L311.9 282.1 L311.9 273.9 z" style="fill:var(--muted)"/><rect x="145.0" y="302" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="321.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">9 想，10 改成 ÷ 个数</text><rect x="324.0" y="302" width="150" height="28" rx="6" style="fill:var(--bg);stroke:var(--muted);stroke-width:1.6"/><text x="399.0" y="321.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">已改</text><line x1="294.0" y1="316.0" x2="313.0" y2="316.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M321.0 316.0 L311.9 320.1 L311.9 311.9 z" style="fill:var(--muted)"/><rect x="145.0" y="340" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="359.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">11 跑检查</text><rect x="324.0" y="340" width="150" height="28" rx="6" style="fill:var(--bg);stroke:var(--ok);stroke-width:1.6"/><text x="399.0" y="359.5" font-size="14" text-anchor="middle" style="fill:var(--ok)">两条都对</text><line x1="294.0" y1="354.0" x2="313.0" y2="354.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M321.0 354.0 L311.9 358.1 L311.9 349.9 z" style="fill:var(--muted)"/><rect x="4.0" y="378" width="116" height="28" rx="6" style="fill:var(--bg);stroke:var(--fg);stroke-width:1.6"/><text x="62.0" y="397.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">13 看 diff</text><rect x="145.0" y="378" width="146" height="28" rx="6" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.6"/><text x="218.0" y="397.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">12 汇报</text><line x1="142.0" y1="392.0" x2="131.0" y2="392.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M123.0 392.0 L132.1 387.9 L132.1 396.1 z" style="fill:var(--muted)"/><rect x="4.0" y="416" width="116" height="28" rx="6" style="fill:var(--bg);stroke:var(--fg);stroke-width:1.6"/><text x="62.0" y="435.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">14 commit</text>
</svg>
<figcaption>图 7　整个过程 14 步，从上往下读，编号和实验 00 一样。箭头从中间往右，是模型请程序做一件事，一共 7 次；右边框里是程序交回的结果。</figcaption>
</figure>

数一下，模型一共请程序做了 7 件事：读 2 次，改 2 次，跑 3 次。你做的是另外几件：说需求、点头、看 diff、存档。

（为了让你看清循环，这里特意安排它第一次改错。这么小的 bug，模型很可能一次就改对；任务大了，第一次没改对很平常，靠的还是同一个循环。）

## diff 是怎么算出来的

你每次验收看的都是 diff，值得花几分钟弄清它是怎么来的。电脑手里只有两份文件：旧的 5 行，新的 5 行。没有人告诉它「改的是第 4 行」，它得自己比出来。

### 最直接的办法：按位置比

第 1 行对第 1 行，第 2 行对第 2 行，一直对到最后，不同的就标出来。

<figure class="fig">
<svg viewBox="0 0 480 306" role="img" aria-label="按位置逐行比较：只改一行时有四行相同，顶上多一行注释后没有一行相同">
<text x="4.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">只改了一行</text><text x="4.0" y="44.0" font-size="14" text-anchor="start" style="fill:var(--muted)">旧</text><text x="126.0" y="44.0" font-size="14" text-anchor="start" style="fill:var(--muted)">新</text><rect x="4.0" y="52.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="14.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">1 function</text><rect x="4.0" y="90.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="14.0" y="110.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">2 sum = 0</text><rect x="4.0" y="128.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="14.0" y="148.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">3 for</text><rect x="4.0" y="166.0" width="100.0" height="30.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.6"/><text x="14.0" y="186.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">4 ÷ 2</text><rect x="4.0" y="204.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="14.0" y="224.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">5 }</text><rect x="126.0" y="52.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="136.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">1 function</text><rect x="126.0" y="90.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="136.0" y="110.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">2 sum = 0</text><rect x="126.0" y="128.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="136.0" y="148.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">3 for</text><rect x="126.0" y="166.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="136.0" y="186.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">4 ÷ 个数</text><rect x="126.0" y="204.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="136.0" y="224.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">5 }</text><text x="115.0" y="72.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><text x="115.0" y="110.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><text x="115.0" y="148.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><text x="115.0" y="186.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">≠</text><text x="115.0" y="224.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">=</text><text x="4.0" y="296.0" font-size="15" text-anchor="start" style="fill:var(--fg)">4 行相同</text><text x="254.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">又多了一行注释</text><text x="254.0" y="44.0" font-size="14" text-anchor="start" style="fill:var(--muted)">旧</text><text x="376.0" y="44.0" font-size="14" text-anchor="start" style="fill:var(--muted)">新</text><rect x="254.0" y="52.0" width="100.0" height="30.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.6"/><text x="264.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">1 function</text><rect x="254.0" y="90.0" width="100.0" height="30.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.6"/><text x="264.0" y="110.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">2 sum = 0</text><rect x="254.0" y="128.0" width="100.0" height="30.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.6"/><text x="264.0" y="148.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">3 for</text><rect x="254.0" y="166.0" width="100.0" height="30.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.6"/><text x="264.0" y="186.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">4 ÷ 2</text><rect x="254.0" y="204.0" width="100.0" height="30.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.6"/><text x="264.0" y="224.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">5 }</text><rect x="376.0" y="52.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="386.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">1 // 平均分</text><rect x="376.0" y="90.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="386.0" y="110.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">2 function</text><rect x="376.0" y="128.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="386.0" y="148.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">3 sum = 0</text><rect x="376.0" y="166.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="386.0" y="186.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">4 for</text><rect x="376.0" y="204.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="386.0" y="224.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">5 ÷ 个数</text><rect x="376.0" y="242.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="386.0" y="262.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">6 }</text><text x="365.0" y="72.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">≠</text><text x="365.0" y="110.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">≠</text><text x="365.0" y="148.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">≠</text><text x="365.0" y="186.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">≠</text><text x="365.0" y="224.0" font-size="16" text-anchor="middle" style="fill:var(--warn)">≠</text><text x="254.0" y="296.0" font-size="15" text-anchor="start" style="fill:var(--warn)">0 行相同</text>
</svg>
<figcaption>图 8　按位置比。左边没问题：只有第 4 行不同。右边在最上面多了一行，下面每一行都错开一格，明明没动过的四行全被判成「不同」。</figcaption>
</figure>

图 8 左边是我们这次修改，按位置比完全够用。右边假设 AI 顺手在最上面多加了一行注释 `// 平均分`。只多了一行，从第 1 行起就全部错开：旧的 5 行全算删掉，新的 6 行全算加上。这样的 diff 没法看。

### 换一个问法：最多能留下几行

于是把问题换成：从旧文件里挑出一些行，从新文件里也挑出一些行，要求两边一行一行都相同，而且先后顺序不乱。**最多能挑出几行？**

挑出来的就是「没变的行」。剩下的，旧文件那边的是删掉的，新文件那边的是加上的。

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="把相同的四行按顺序连起来，剩下旧文件一行、新文件两行没有连上">
<text x="110.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">旧</text><text x="270.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">新</text><line x1="212.0" y1="47.0" x2="268.0" y2="85.0" style="stroke:var(--accent);stroke-width:2"/><line x1="212.0" y1="85.0" x2="268.0" y2="123.0" style="stroke:var(--accent);stroke-width:2"/><line x1="212.0" y1="123.0" x2="268.0" y2="161.0" style="stroke:var(--accent);stroke-width:2"/><line x1="212.0" y1="199.0" x2="268.0" y2="237.0" style="stroke:var(--accent);stroke-width:2"/><rect x="110.0" y="32.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="120.0" y="52.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">1 function</text><rect x="110.0" y="70.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="120.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">2 sum = 0</text><rect x="110.0" y="108.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="120.0" y="128.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">3 for</text><rect x="110.0" y="146.0" width="100.0" height="30.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.6"/><text x="120.0" y="166.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">4 ÷ 2</text><rect x="110.0" y="184.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="120.0" y="204.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">5 }</text><rect x="270.0" y="32.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="280.0" y="52.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">1 // 平均分</text><rect x="270.0" y="70.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="280.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">2 function</text><rect x="270.0" y="108.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="280.0" y="128.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">3 sum = 0</text><rect x="270.0" y="146.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="280.0" y="166.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">4 for</text><rect x="270.0" y="184.0" width="100.0" height="30.0" rx="6" style="fill:var(--ok);fill-opacity:0.1;stroke:var(--ok);stroke-width:1.6"/><text x="280.0" y="204.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">5 ÷ 个数</text><rect x="270.0" y="222.0" width="100.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="280.0" y="242.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">6 }</text><text x="100.0" y="166.0" font-size="15" text-anchor="end" style="fill:var(--warn)">删 −</text><text x="380.0" y="52.0" font-size="15" text-anchor="start" style="fill:var(--ok)">＋ 加</text><text x="380.0" y="204.0" font-size="15" text-anchor="start" style="fill:var(--ok)">＋ 加</text>
</svg>
<figcaption>图 9　同样两份代码，允许错开来连。蓝线连着没变的四行；剩下没连上的，旧的那行是删掉的，新的两行是加上的。</figcaption>
</figure>

挑出来的这一串，有个名字叫**最长公共子序列**（longest common subsequence，LCS）。为什么要「最多」？因为留下的越多，标成红绿的就越少，你要看的就越少。

图 9 用眼睛就能连好。电脑没有眼睛，它的办法是填一张表。

### 填表的规则

回到只改了一行的那次修改。先给两份文件的每一行编上号：

| 行号 | 旧文件 | 新文件 |
| --- | --- | --- |
| 1 | `export function average(list) {` | 相同 |
| 2 | `let sum = 0;` | 相同 |
| 3 | `for (const x of list) sum += x;` | 相同 |
| 4 | `return sum / 2;` | `return sum / list.length;` |
| 5 | `}` | 相同 |

再给要算的数起个名字。用 $L_{i,j}$ 表示：**只看旧文件的第 $i$ 行到最后一行，和新文件的第 $j$ 行到最后一行，最多能留下几行。** 这里 $i$ 是旧文件的行号，$j$ 是新文件的行号。最后想知道的是 $L_{1,1}$，也就是两份文件都从头看到尾。

从最后一行开始算，因为那里剩下的行最少，最简单。

**情况一：两行相同。** 比如旧第 5 行和新第 5 行，都是 `}`。把它们配成一对，留下 1 行，再加上它们后面的行最多能留下的行数。

相同就直接配上，不会吃亏。假如不让它们俩互相配，那么它们当中最多只有一行能去配后面的行：两行都往后配，图 9 那样的连线就会交叉，先后顺序就乱了。既然最多占一对，不如换成它们俩这一对，留下的行数不会变少。写成式子：

$$
L_{i,j} = 1 + L_{i+1,\,j+1}
$$

代入 $i = 5$、$j = 5$。第 5 行后面已经没有行了，没有行就留下 0 行，所以 $L_{6,6} = 0$：

$$
L_{5,5} = 1 + L_{6,6} = 1 + 0 = 1
$$

**情况二：两行不同。** 比如旧第 4 行和新第 4 行。它们配不成一对，又不能两行都往后配（连线会交叉），所以至少要放弃其中一行。放弃旧第 4 行，剩下的问题是 $L_{5,4}$；放弃新第 4 行，剩下的问题是 $L_{4,5}$。两种都试，取大的那个（$\max$ 就是「取最大」）：

$$
L_{i,j} = \max\left(L_{i+1,\,j},\ L_{i,\,j+1}\right)
$$

代入 $i = 4$、$j = 4$，先看后面两个数各是多少：

- $L_{5,4}$ 是旧文件的 `}` 对新文件的第 4、5 行，能留下 `}` 这 1 行，等于 1。
- $L_{4,5}$ 是旧文件的第 4、5 行对新文件的 `}`，也能留下 1 行，等于 1。

$$
L_{4,4} = \max(1,\ 1) = 1
$$

规则就这两条。把所有的 $L_{i,j}$ 排成一张表：旧文件的行从上往下排，新文件的行从左往右排，最右一列和最下一行表示「已经没有行了」，全填 0。每一格只用到它下边、右边和右下方的格子，所以从右下角开始，一行一行往上填。

先填最下面的旧第 5 行，从右往左：和新第 5 行相同，刚才算过，是 1；和新第 4 行不同，下边是 0，右边是 1，取大的，是 1；再往左也都不同，下边是 0，右边是 1，全是 1。旧第 4 行和新文件的哪一行都不相同，同样一格一格取大的，也全是 1。填到第 3 行，才出现新的情况：

<figure class="fig">
<svg viewBox="0 0 480 258" role="img" aria-label="表格从右下角填起，填到旧第 3 行、新第 3 列">
<text x="155.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新 1</text><text x="209.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新 2</text><text x="263.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新 3</text><text x="317.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">新 4</text><text x="371.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新 5</text><text x="425.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)"></text><text x="8.0" y="57.0" font-size="14" text-anchor="start" style="fill:var(--fg)">旧 1 function</text><text x="8.0" y="93.0" font-size="14" text-anchor="start" style="fill:var(--fg)">旧 2 sum = 0</text><text x="8.0" y="129.0" font-size="14" text-anchor="start" style="fill:var(--fg)">旧 3 for</text><text x="8.0" y="165.0" font-size="14" text-anchor="start" style="fill:var(--warn)">旧 4 ÷ 2</text><text x="8.0" y="201.0" font-size="14" text-anchor="start" style="fill:var(--fg)">旧 5 }</text><rect x="128.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="182.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="236.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="290.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="344.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="398.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="58.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="182.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="236.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="290.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="344.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="398.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="182.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="236.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="130.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><rect x="290.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:var(--muted);fill-opacity:0.22;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="130.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><rect x="344.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="398.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="182.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="236.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="290.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="344.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="398.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="182.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="236.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="290.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="344.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="398.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="182.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="236.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="290.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="344.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="398.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="306.2" y1="152.8" x2="280.5" y2="135.6" style="stroke:var(--accent);stroke-width:2"/><path d="M273.8 131.2 L283.7 132.9 L279.2 139.7 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 10　填到一半的样子，顺序是从下往上、每行从右往左。蓝格：两行相同，用斜下方的 1 再加 1，得 2。灰格：两行不同，右边是 1，下边是 1，取大的，得 1。</figcaption>
</figure>

看蓝格，它对应旧第 3 行和新第 3 行，都是 `for` 那一行，相同，用情况一：$L_{3,3} = 1 + L_{4,4} = 1 + 1 = 2$。它右边的灰格对应旧第 3 行和新第 4 行，不同，用情况二：$L_{3,4} = \max(L_{4,4},\ L_{3,5}) = \max(1,\ 1) = 1$。

照这样填满：

<figure class="fig">
<svg viewBox="0 0 480 258" role="img" aria-label="填满的表格和从左上角走到右下角的路线">
<text x="155.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新 1</text><text x="209.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新 2</text><text x="263.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新 3</text><text x="317.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">新 4</text><text x="371.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新 5</text><text x="425.0" y="24.0" font-size="15" text-anchor="middle" style="fill:var(--fg)"></text><text x="8.0" y="57.0" font-size="14" text-anchor="start" style="fill:var(--fg)">旧 1 function</text><text x="8.0" y="93.0" font-size="14" text-anchor="start" style="fill:var(--fg)">旧 2 sum = 0</text><text x="8.0" y="129.0" font-size="14" text-anchor="start" style="fill:var(--fg)">旧 3 for</text><text x="8.0" y="165.0" font-size="14" text-anchor="start" style="fill:var(--warn)">旧 4 ÷ 2</text><text x="8.0" y="201.0" font-size="14" text-anchor="start" style="fill:var(--fg)">旧 5 }</text><rect x="128.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="58.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">4</text><rect x="182.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="58.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="236.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="58.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="290.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="58.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="344.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="58.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="398.0" y="34.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="58.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="182.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="94.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3</text><rect x="236.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="290.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="344.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="398.0" y="70.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="94.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="182.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="236.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="130.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><rect x="290.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="344.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="398.0" y="106.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="130.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="182.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="236.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="290.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="166.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><rect x="344.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="398.0" y="142.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="166.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="182.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="236.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="290.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:var(--ok);fill-opacity:0.22;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="202.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><rect x="344.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="202.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><rect x="398.0" y="178.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="202.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="128.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="155.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="182.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="209.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="236.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="263.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="290.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="317.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="344.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="371.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="398.0" y="214.0" width="54.0" height="36.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="425.0" y="238.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="165.8" y1="59.2" x2="191.5" y2="76.4" style="stroke:var(--accent);stroke-width:2"/><path d="M198.2 80.8 L188.3 79.1 L192.8 72.3 z" style="fill:var(--accent)"/><line x1="219.8" y1="95.2" x2="245.5" y2="112.4" style="stroke:var(--accent);stroke-width:2"/><path d="M252.2 116.8 L242.3 115.1 L246.8 108.3 z" style="fill:var(--accent)"/><line x1="273.8" y1="131.2" x2="299.5" y2="148.4" style="stroke:var(--accent);stroke-width:2"/><path d="M306.2 152.8 L296.3 151.1 L300.8 144.3 z" style="fill:var(--accent)"/><line x1="317.0" y1="171.0" x2="317.0" y2="177.0" style="stroke:var(--warn);stroke-width:2"/><path d="M317.0 185.0 L312.9 175.9 L321.1 175.9 z" style="fill:var(--warn)"/><line x1="328.0" y1="196.0" x2="352.0" y2="196.0" style="stroke:var(--ok);stroke-width:2"/><path d="M360.0 196.0 L350.9 200.1 L350.9 191.9 z" style="fill:var(--ok)"/><line x1="381.8" y1="203.2" x2="407.5" y2="220.4" style="stroke:var(--accent);stroke-width:2"/><path d="M414.2 224.8 L404.3 223.1 L408.8 216.3 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 11　填满之后，从左上角的 4 出发往右下走。蓝色斜着走是「没变」，橙色往下走是「删掉旧 4」，绿色往右走是「加上新 4」。</figcaption>
</figure>

左上角是 $L_{1,1} = 4$：两份文件最多能留下 4 行。

### 从表里读出 diff

表填好了，diff 就藏在里面。从左上角出发，每到一格，看这一格对应的两行：

- **相同**：斜着往右下走一格，记一行「没变」。
- **不同**：看下边和右边哪个数大，就往哪边走。往下走，记「删掉旧的这一行」；往右走，记「加上新的这一行」。两个数一样大时，走哪边留下的行数都一样多，这里约定先往下走，于是改一行时先写删掉的，再写加上的，和 `git diff` 的习惯一致。

沿着图 11 的箭头走一遍：

1. 旧 1 和新 1 相同，没变。
2. 旧 2 和新 2 相同，没变。
3. 旧 3 和新 3 相同，没变。
4. 旧 4 和新 4 不同。下边是 1，右边也是 1，一样大，往下走：**删掉旧 4**。
5. 现在是旧 5 和新 4，不同。下边是 0，右边是 1，往右走：**加上新 4**。
6. 旧 5 和新 5 相同，没变。走完了。

把这 6 条按顺序写下来，就是第 13 步看到的最后六行：三行没变，一行 `-`，一行 `+`，一行没变。

删了几行、加了几行，也不用数。旧文件一共 5 行，留下 4 行，其余就是删掉的；新文件也是 5 行，留下同样的 4 行，其余就是加上的：

$$
\begin{aligned}
\text{删掉} &= 5 - L_{1,1} = 5 - 4 = 1 \\
\text{加上} &= 5 - L_{1,1} = 5 - 4 = 1
\end{aligned}
$$

多了一行注释的那个版本，用同样的办法填表，$L_{1,1}$ 还是 4，正是图 9 里连上的那四行。旧文件 5 行，新文件 6 行，所以删掉 $5 - 4 = 1$ 行，加上 $6 - 4 = 2$ 行。按位置比，得到的是删 5 行、加 6 行。

<details class="pause"><summary>停一下：如果 AI 什么都没修，只在最上面加了一行注释，<i>L</i><sub>1,1</sub> 是多少？diff 里有几行 -，几行 +？</summary>

旧文件的 5 行在新文件里全都还在，顺序也没变，所以 5 行都能留下，$L_{1,1} = 5$。

删掉 $5 - 5 = 0$ 行，加上 $6 - 5 = 1$ 行。diff 里只有一行 `+ // 平均分`。

</details>

### 开头那行 @@ 是什么

`@@ -1,5 +1,5 @@` 是位置说明。减号后面说旧文件：从第 1 行开始的 5 行。加号后面说新文件：也是从第 1 行开始的 5 行。

真实的文件可能有几千行，`git diff` 不会全部印出来，只印改动的地方，前后各带 3 行没变的，方便你认出是哪里。每印一处，开头就有这么一行 `@@`。我们的文件一共才 5 行，改动在第 4 行，前面 3 行、后面 1 行都带上，正好是整个文件。

（Git 默认用的是 Myers 算法，目标同样是用尽量少的增删把旧文件变成新文件，只是不必把整张表填满，所以更快。遇到很复杂的改动，它不保证增删一定最少，加上 `--minimal` 才会多花时间去找最少的。这一讲里的几份 diff，Git 给出的和我们填表得到的一模一样。）

## 哪些动作要先问你

刚才工具停下来问过你好几次。哪些该问，哪些不用问？可以用一句话判断：**做错了，能不能退回来。**

- **读文件**：什么都没变，不用退。
- **改项目里的文件**：Git 能退回来，前提是存过档，下一节细讲。
- **跑命令**：要看是什么命令。`node test.js` 只是算几个数，但一条命令也可以删文件、联网、改系统设置。
- **推送、发布、删掉项目外面的东西**：退不回来，或者退回来之前别人已经看到了。上一讲说过，往 main 推送之后，流水线会自动跑起来，把网站换成新的一版。一条 `git push`，所有访客就看到了。

所以每个工具都有几档**权限模式**，决定哪些动作自动做、哪些先问你。下面是三档示意，和实验 02 的规则一样：

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="三种模式下，各种动作是自动执行、先问你还是拒绝">
<text x="258.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">每步都问</text><text x="348.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">自动改文件</text><text x="438.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">放手干</text><text x="8.0" y="54.0" font-size="15" text-anchor="start" style="fill:var(--fg)">读文件 × 2</text><rect x="222.0" y="34.0" width="72.0" height="28.0" rx="14" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.6"/><text x="258.0" y="53.4" font-size="15" text-anchor="middle" style="fill:var(--ok)">自动</text><rect x="312.0" y="34.0" width="72.0" height="28.0" rx="14" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.6"/><text x="348.0" y="53.4" font-size="15" text-anchor="middle" style="fill:var(--ok)">自动</text><rect x="402.0" y="34.0" width="72.0" height="28.0" rx="14" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.6"/><text x="438.0" y="53.4" font-size="15" text-anchor="middle" style="fill:var(--ok)">自动</text><text x="8.0" y="92.0" font-size="15" text-anchor="start" style="fill:var(--fg)">改文件 × 2</text><rect x="222.0" y="72.0" width="72.0" height="28.0" rx="14" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.6"/><text x="258.0" y="91.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">问你</text><rect x="312.0" y="72.0" width="72.0" height="28.0" rx="14" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.6"/><text x="348.0" y="91.4" font-size="15" text-anchor="middle" style="fill:var(--ok)">自动</text><rect x="402.0" y="72.0" width="72.0" height="28.0" rx="14" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.6"/><text x="438.0" y="91.4" font-size="15" text-anchor="middle" style="fill:var(--ok)">自动</text><text x="8.0" y="130.0" font-size="15" text-anchor="start" style="fill:var(--fg)">跑 node test.js × 3</text><rect x="222.0" y="110.0" width="72.0" height="28.0" rx="14" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.6"/><text x="258.0" y="129.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">问你</text><rect x="312.0" y="110.0" width="72.0" height="28.0" rx="14" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.6"/><text x="348.0" y="129.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">问你</text><rect x="402.0" y="110.0" width="72.0" height="28.0" rx="14" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.6"/><text x="438.0" y="129.4" font-size="15" text-anchor="middle" style="fill:var(--ok)">自动</text><text x="8.0" y="212.0" font-size="15" text-anchor="start" style="fill:var(--fg)">git push</text><rect x="222.0" y="192.0" width="72.0" height="28.0" rx="14" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.6"/><text x="258.0" y="211.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">问你</text><rect x="312.0" y="192.0" width="72.0" height="28.0" rx="14" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.6"/><text x="348.0" y="211.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">问你</text><rect x="402.0" y="192.0" width="72.0" height="28.0" rx="14" style="fill:var(--accent);fill-opacity:0.12;stroke:var(--accent);stroke-width:1.6"/><text x="438.0" y="211.4" font-size="15" text-anchor="middle" style="fill:var(--accent)">问你</text><text x="8.0" y="250.0" font-size="15" text-anchor="start" style="fill:var(--fg)">rm -rf ~/</text><rect x="222.0" y="230.0" width="72.0" height="28.0" rx="14" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:1.6"/><text x="258.0" y="249.4" font-size="15" text-anchor="middle" style="fill:var(--warn)">拒绝</text><rect x="312.0" y="230.0" width="72.0" height="28.0" rx="14" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:1.6"/><text x="348.0" y="249.4" font-size="15" text-anchor="middle" style="fill:var(--warn)">拒绝</text><rect x="402.0" y="230.0" width="72.0" height="28.0" rx="14" style="fill:var(--warn);fill-opacity:0.12;stroke:var(--warn);stroke-width:1.6"/><text x="438.0" y="249.4" font-size="15" text-anchor="middle" style="fill:var(--warn)">拒绝</text><text x="8.0" y="170.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">这次修改一共问你</text><text x="258.0" y="170.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">5 次</text><text x="348.0" y="170.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">3 次</text><text x="438.0" y="170.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0 次</text>
</svg>
<figcaption>图 12　前三行是这次修改里的 7 次工具调用，它们在三种模式下分别要问你 5 次、3 次、0 次。最后两行是另外两种动作，做错了退不回来。</figcaption>
</figure>

拿这次修改的 7 次调用数一数：

- **每步都问**：读 2 次不用问，改 2 次、跑 3 次都要问，一共 $2 + 3 = 5$ 次。
- **自动改文件**：只剩跑命令要问，3 次。
- **放手干**：0 次。

图里最后两行不属于这次修改。`git push` 刚才说过；`rm -rf ~/` 的意思是把你的用户主文件夹整个删光。这两样做错了都退不回来，所以示意规则里，哪一档都不让它们自动执行。

问得越少越省事，但每少问一次，就少一次把它拦下来的机会。「放手干」也不是完全没人管，现在的工具大多会让**另一个模型**在旁边审查有风险的动作，看着危险的就拦下来。不过审查的也是模型，也会看走眼，不能当成保险。

<details class="pause"><summary>停一下：在「每步都问」模式下，如果第 4 步问你的时候，你选的是「同意，这条命令以后不用再问」，这次修改一共要你同意几次？</summary>

跑 `node test.js` 一共 3 次，只有第一次问，后两次不再问，算 1 次。改文件 2 次照样要问。一共 $1 + 2 = 3$ 次。

所以对「跑测试」这种命令选「以后不用再问」很划算：它反复要跑，又不会弄坏什么。对 `git push` 就不要这样选。

</details>

### 真实的工具里叫什么

下面是 2026 年 12 月 28 日查官方文档得到的，版本更新后名字可能会变。

**Claude Code** 的模式是一档一档的，在终端里按 `Shift+Tab` 切换（最后一档 `bypassPermissions` 要在启动时专门打开才会出现）：

| 名字 | 不用问你就能做的事 |
| --- | --- |
| Manual（配置里写 `default` 或 `manual`） | 读项目里的文件 |
| `acceptEdits` | 再加上改文件，以及 `mkdir`、`mv`、`rm` 这类文件操作（限项目文件夹内） |
| `plan` | 读文件、跑命令了解情况、写计划；你批准了计划，才动手改文件 |
| `auto` | 几乎都可以；有风险的动作由另一个模型在后台审查，危险的拦下 |
| `bypassPermissions` | 几乎不再检查，官方只建议在容器或虚拟机里用（和你的电脑隔开的一块地方，弄坏了可以整个扔掉） |

（另外还有一档 `dontAsk`，凡是要问的一律拒绝，给无人值守的脚本用。）

**Codex** 拆成了两个旋钮。一个是**沙箱**，规定命令碰得到什么：`read-only`（只能读）、`workspace-write`（只能写项目文件夹，默认不能联网）、`danger-full-access`（不限制）。另一个是**审批**，规定什么时候停下来问。如果项目文件夹已经用 Git 管理，它推荐的默认组合是：在文件夹里读、改、跑都不问，要写到外面或者要联网时才问；没有用 Git 管理的文件夹，默认只能读。要问的时候，可以选由你来答（Ask for approval），也可以选由另一个模型来答（Approve for me）。命令行里用 `/permissions` 切换。

**Grok Build**（就是原来的 Cursor）的桌面应用有三档：Auto-review（另一个模型审查）、Allowlist（只有你列进名单的动作自动做）、Run Everything（全部放行）。

名字各不相同，问的是同两件事：**它碰得到什么，以及什么时候停下来问你。**

有一点要留意：到 2026 年底，默认设置大多是「让另一个模型审查」，而不是每步都问你。Claude Code 从 2.1.283 版起，在终端和 VS Code（一款写代码用的编辑器）里新开的会话只要条件支持就默认是 `auto`；ChatGPT 桌面应用里的 Codex 默认是 Approve for me；Grok Build 的命令行默认也是自动审查。而且 Claude Code 的 `auto` 模式默认允许它往当前仓库推送，包括 main 分支。刚开始学的时候，建议先切到每步都问的那一档，看清它每一步要干什么，熟悉了再放开：

```
$ claude --permission-mode manual
```

## 先 commit，再让它动手

接着往下做。平均分修好了，也存了档。你自己动手，在 `score.js` 的末尾又写了一个函数，算最高分：

```js
export function highest(list) {
  return Math.max(...list);
}
```

（`Math.max` 是 JavaScript 自带的「取最大」，`...list` 是把列表里的数逐个交给它。）

现在文件一共 9 行：`average` 5 行，空行 1 行，`highest` 3 行。

然后你让 AI「把 average 写短一点」。它确实写短了，但顺手把 `highest` 当成没人用的代码删掉了。整个文件变成两行：

```js
export const average = (list) =>
  list.reduce((a, b) => a + b) / list.length;
```

（`reduce` 在这里的作用是把所有的数加起来，再除以 `list.length`，和原来一样，只是写法更短。）

跑一遍测试：

```
$ node test.js
✓ [ 4, 6 ] 得到 5 应该是 5
✓ [ 3, 5, 4 ] 得到 4 应该是 4
```

全部通过，因为没有哪一条测试用到 `highest`。所以光看测试，你不会知道少了东西。

能不能发现，能不能救回来，取决于**让 AI 动手之前，你有没有 commit**。

### 路线 A：先存档，再让它改

```
$ git commit -am "加 highest：最高分"
[main ed647ad] 加 highest：最高分
 1 file changed, 4 insertions(+)
```

`highest` 进了第 3 个提交。然后 AI 改，改完你看 diff：

```diff
$ git diff
diff --git a/score.js b/score.js
index b9839c9..a8d42ca 100644
--- a/score.js
+++ b/score.js
@@ -1,9 +1,2 @@
-export function average(list) {
-  let sum = 0;
-  for (const x of list) sum += x;
-  return sum / list.length;
-}
-
-export function highest(list) {
-  return Math.max(...list);
-}
+export const average = (list) =>
+  list.reduce((a, b) => a + b) / list.length;
```

一共减 9 行、加 2 行。你只让它改 `average`，减号里却有 `highest` 的三行，一眼就看出它多动了东西。不要这次改动了，退回去：

```
$ git restore score.js
```

没有输出就是成功了。`score.js` 回到第 3 个提交里的 9 行，`highest` 还在。

### 路线 B：没存档，直接让它改

同样的改动，这次你忘了先 commit。看 diff：

```diff
$ git diff
diff --git a/score.js b/score.js
index a3e816f..a8d42ca 100644
--- a/score.js
+++ b/score.js
@@ -1,5 +1,2 @@
-export function average(list) {
-  let sum = 0;
-  for (const x of list) sum += x;
-  return sum / list.length;
-}
+export const average = (list) =>
+  list.reduce((a, b) => a + b) / list.length;
```

减 5 行、加 2 行，干干净净，**一个字都没提 `highest`**。因为 Git 拿来比的是存过的那份，也就是第 2 个提交，那里面本来就没有 `highest`。它从来没被存过，Git 根本不知道有过这么一个函数。

这时候再运行 `git restore score.js`，会回到第 2 个提交的 5 行。`highest` 没了，Git 也找不回来。

<figure class="fig">
<svg viewBox="0 0 480 356" role="img" aria-label="先存档和不存档两条路线，AI 改坏之后回退的结果">
<text x="6.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">路线 A：先 commit，再让 AI 改</text><text x="48.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">存档 2</text><rect x="6.0" y="54.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><rect x="13.0" y="62.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="48.0" y="78.7" font-size="13" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">average</text><rect x="13.0" y="92.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 4"/><text x="144.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">你写完</text><rect x="102.0" y="54.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><rect x="109.0" y="62.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="144.0" y="78.7" font-size="13" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">average</text><rect x="109.0" y="92.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="144.0" y="108.7" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">highest</text><line x1="91.0" y1="89.0" x2="101.0" y2="89.0" style="stroke:var(--line);stroke-width:1.6"/><text x="240.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">存档 3</text><rect x="198.0" y="54.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><rect x="205.0" y="62.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="240.0" y="78.7" font-size="13" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">average</text><rect x="205.0" y="92.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="240.0" y="108.7" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">highest</text><line x1="187.0" y1="89.0" x2="197.0" y2="89.0" style="stroke:var(--line);stroke-width:1.6"/><text x="336.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">AI 改完</text><rect x="294.0" y="54.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><rect x="301.0" y="62.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--accent);stroke-width:1.3"/><text x="336.0" y="78.7" font-size="13" text-anchor="middle" style="fill:var(--accent);font-family:var(--mono)">average</text><rect x="301.0" y="92.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 4"/><text x="336.0" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">没了</text><line x1="283.0" y1="89.0" x2="293.0" y2="89.0" style="stroke:var(--line);stroke-width:1.6"/><text x="432.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">restore</text><rect x="390.0" y="54.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><rect x="397.0" y="62.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="432.0" y="78.7" font-size="13" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">average</text><rect x="397.0" y="92.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="432.0" y="108.7" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">highest</text><line x1="379.0" y1="89.0" x2="389.0" y2="89.0" style="stroke:var(--line);stroke-width:1.6"/><path d="M240.0 127.0 Q336.0 168.0 421.6 129.8" style="fill:none;stroke:var(--ok);stroke-width:2"/><path d="M428.0 127.0 L421.3 134.4 L418.0 127.0 z" style="fill:var(--ok)"/><text x="336.0" y="168.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">取回存档 3</text><text x="6.0" y="200.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">路线 B：没存档，直接让 AI 改</text><text x="48.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">存档 2</text><rect x="6.0" y="234.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><rect x="13.0" y="242.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="48.0" y="258.7" font-size="13" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">average</text><rect x="13.0" y="272.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 4"/><text x="144.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">你写完</text><rect x="102.0" y="234.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><rect x="109.0" y="242.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="144.0" y="258.7" font-size="13" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">average</text><rect x="109.0" y="272.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="144.0" y="288.7" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">highest</text><line x1="91.0" y1="269.0" x2="101.0" y2="269.0" style="stroke:var(--line);stroke-width:1.6"/><line x1="194.0" y1="268.0" x2="286.0" y2="268.0" style="stroke:var(--line);stroke-width:1.8;stroke-dasharray:4 5"/><text x="240.0" y="258.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">没存档</text><text x="336.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">AI 改完</text><rect x="294.0" y="234.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><rect x="301.0" y="242.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--accent);stroke-width:1.3"/><text x="336.0" y="258.7" font-size="13" text-anchor="middle" style="fill:var(--accent);font-family:var(--mono)">average</text><rect x="301.0" y="272.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 4"/><text x="336.0" y="289.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">没了</text><text x="432.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">restore</text><rect x="390.0" y="234.0" width="84.0" height="70.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><rect x="397.0" y="242.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="432.0" y="258.7" font-size="13" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">average</text><rect x="397.0" y="272.0" width="70.0" height="24.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:1.4;stroke-dasharray:3 4"/><text x="432.0" y="289.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">没了</text><line x1="379.0" y1="269.0" x2="389.0" y2="269.0" style="stroke:var(--line);stroke-width:1.6"/><path d="M48.0 307.0 Q240.0 348.0 421.2 308.5" style="fill:none;stroke:var(--warn);stroke-width:2"/><path d="M428.0 307.0 L419.9 312.9 L418.2 305.0 z" style="fill:var(--warn)"/><text x="240.0" y="348.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">只能取回存档 2</text>
</svg>
<figcaption>图 13　每个方框是那一刻的 <code>score.js</code>，加粗的 <code>highest</code> 是你自己写的，蓝色的 <code>average</code> 是 AI 改过的。看最右边：路线 A 回得来，路线 B 回不来。</figcaption>
</figure>

所以先 commit 有两个作用：第一，退得回来；第二，**让 diff 说实话**，它显示的恰好就是 AI 这一次的改动，不多也不少。

养成一个固定的顺序就行：

1. 让 AI 动手之前，`git commit`。
2. 它改完，`git diff`，逐行看。
3. 满意，再 `git commit`；不满意，`git restore`。

（`git restore` 只管存过的文件。AI 新建的文件不会被它删掉，用 `git status` 能看到，自己删。）

<details class="pause"><summary>停一下：你走了路线 B，发现 highest 不见了，但还没有运行 <code>git restore</code>。还有救吗？</summary>

先别运行 `git restore`，它只会退到更旧的第 2 个提交。可以试这几样：

1. 直接告诉 AI：「你把 highest 删掉了，请原样加回来。」它改之前读过这个文件，内容还在对话里，多半能写回来，写完你自己核对一遍。
2. 用工具自带的回退。Claude Code 会给它编辑过的文件留快照，输入 `/rewind`（或者在输入框空着时连按两次 `Esc`）可以选一个时刻恢复；Grok Build 的桌面应用里叫 checkpoint。
3. 如果文件正开在编辑器里，试试编辑器的撤销。

这些都是补救。Claude Code 的文档写明，只被命令改过的文件不在快照里，快照也不能代替 Git。最稳的还是动手前先存档。

</details>

## 把需求说清楚

回头看第 1 步那句话。同一个 bug，也可以这样说：「平均分不对，修一下」。两种说法差在哪？把长的那句拆开：

| | 原话 | 不写的话，它只能猜 |
| --- | --- | --- |
| **目标** | average([3, 5, 4]) 得到 6，应该是 4。请找出原因并修好 | 哪里不对，对的应该是多少 |
| **范围** | 只改 score.js | 能不能动别的文件 |
| **约束** | 函数名不变，不要引入新的库 | 会不会改名，会不会为一行除法装一个库 |
| **验证** | 运行 node test.js，两条都通过才算完成 | 做到什么程度可以停 |

AI 不知道你脑子里的标准，你没说的，它就自己猜。OpenAI 给 Codex 写的官方建议里也列了四项：目标、背景（相关的文件和报错）、约束、怎么算完成。除了把「范围」换成了「背景」，和这张表一样。

<details class="pause"><summary>停一下：如果你只说「让 node test.js 全部通过」，没说只改 score.js，除了修好 average，还有什么办法能让两条都打 ✓？</summary>

把 `test.js` 里的 `check([3, 5, 4], 4)` 改成 `check([3, 5, 4], 6)`。算出来是 6，「应该是」也写成 6，于是打 ✓。测试全部通过，bug 原封不动。

所以范围要写清楚。看 diff 也能发现：里面会出现 `test.js`，而你没让它动这个文件。

</details>

再加三个习惯：

- **一次一件事。** 修 bug 就只修 bug，做完一件、验收一件、存一次档，再说下一件。混在一起，diff 就看不清了，退也没法只退一半。
- **先说打算，再动手。** 改动大的时候，先让它读代码、写出计划。计划不对，在它动手之前纠正，比改完再推翻省事得多。第 1 步那句话里的「先读文件，告诉我你打算怎么改，我同意后再动手」就是这个意思。
- **给它一条能自己跑的检查。** 第 8 步能发现 `/ 3` 错了，全靠有 `test.js`。没有检查，它就只能凭感觉说「改好了」。

### 每次都要说的话，写进文件

「用 `node test.js` 检查」「不要引入新的库」，这类话每次都一样。把它们写进项目根目录的一个文件，工具每次启动都会自动读进来，放在对话的最前面。比如我们的仓库可以放一个 `AGENTS.md`：

```md
# demo

- 检查：node test.js，两条都要通过
- 只用 JavaScript 自带的功能，不装库
- 不要改 test.js 里「应该是」的那个数，除非我说可以
```

文件叫什么名字，几家不太一样：

- **Codex** 读 `AGENTS.md`。
- **Claude Code** 读 `CLAUDE.md`；没有 `CLAUDE.md` 时，从 2.1.277 版起会去读 `AGENTS.md`。
- **Grok Build** 读 `AGENTS.md`。

所以只写一份 `AGENTS.md`，三家都能用。它要写得短，只写 AI 从代码里看不出来的东西。只在某一类任务里才用得上的做法，后面《Skill 是什么》那一讲有更合适的放法。

还要知道它管到什么程度：它和你说的话一样，都是给模型看的文字，模型多半会照做，但没有保证。真正不能碰的东西，要靠前面讲的权限规则去拦。

## 常见的几款工具

同样是模型 + 工具 + 循环，几款工具都不止一种形态（2026 年 12 月 28 日核对官方文档）：

| 工具 | 出自 | 在你电脑上用 | 在云端用 |
| --- | --- | --- | --- |
| Claude Code | Anthropic | 命令行 `claude`；VS Code、JetBrains 插件；Claude 桌面应用 | claude.ai/code，手机应用也能发起 |
| Codex | OpenAI | 命令行 `codex`；VS Code、JetBrains、Xcode 里的插件或集成；ChatGPT 桌面应用里的 Codex | Codex Cloud |
| Grok Build | SpaceX | 桌面应用，带编辑器；命令行 `grok` | Cloud Agents |

Cursor 这个名字你可能听过：它在 2026 年 8 月被 SpaceX 收购，11 月 30 日和 SpaceX 那边原有的编程工具合并，统一叫 Grok Build。原来的 Cursor，就是现在的 Grok Build 桌面应用。

**在你电脑上用**，它动的就是你硬盘上的文件，前面讲的都是这种。**在云端用**，它通常在一台远处的临时电脑上把你的 GitHub 仓库下载一份，在那里改、在那里跑，做完推一个分支或者开一个 Pull Request 交给你。验收的办法一样：看 diff，再决定合不合并。

Claude 桌面应用和 Codex 的安装包，在右上角头像菜单的 Resource 里可以下载。

## 三个常见的坑

**它会很有把握地说错。** 第 5 步提出 `/ 3` 的时候，它给的理由听起来完全成立。办法是跑起来，让结果说话。

**它会动你没让它动的地方。** 让它改 `average`，它删了 `highest`，测试还全过。办法是每次都看 diff，只收下你看得懂的改动。

**它会编出不存在的东西。** 比如它可能把第 4 行写成 `return list.average();`，看起来很自然，可是 JavaScript 的列表没有这个功能。一运行就露馅：

```
TypeError: list.average is not a function
```

意思是「`list.average` 不是一个函数」。办法还是跑起来。

三个坑，两招就够：**跑起来，看 diff。** 出了问题，靠存档退回去。

不过测试也有盲区，它只检查写进去的那几条：

<details class="pause"><summary>停一下：修好之后的 average，两条检查都过了。如果还没有人打分，列表是空的，<code>average([])</code> 会得到什么？测试发现了吗？</summary>

照着代码走：`sum` 从 0 开始，没有数可加，还是 0；`list.length` 是 0。于是要算 $0 \div 0$，这没有意义，JavaScript 会交回一个特殊的值 `NaN`（Not a Number，「不是一个数」）。放到网页上，用户看到的就是「平均分：NaN」。

测试没有发现，因为没有哪一条检查试过空列表。**测试全过，只说明试过的这几种都对。**

补上很容易：让 AI 加一条检查，再改代码。但空列表应该显示什么，是 0，还是「暂无评分」？这得由你来定，它不会知道。

</details>

工具越来越能干，但最后为代码负责的是你。

## 实验里讲了什么

0. **一次修改，从头到尾。** 一步一步回放这一讲的 14 步，看它读过、改过哪些文件，每一步的输入输出是什么。还可以换成另一个任务：给网页加深色模式按钮，要改三个文件。
1. **diff 怎么看。** 改右边的文本，diff 和 LCS 表格立刻重算；点表格里的任意一格，看它是怎么算出来的；切换「按位置比」，看多一行注释会错成什么样。
2. **它能执行什么：权限。** 修平均分的 7 次调用，在三种模式下各要点几次头；再看另外 12 种动作，也可以输入自己的命令。
3. **Git 安全网。** 亲手走一遍路线 A 和路线 B，看 `highest()` 还在不在，看 `git diff` 有没有说出来。
4. **需求写得好不好。** 用目标、范围、约束、验证四项给需求打分，看「平均分不对，修一下」缺了什么。

## 和前后两讲的关系

这一讲把前面几讲接了起来。Git 那一讲的提交、diff 和 `git restore`，在这里成了让 AI 动手的安全网。上一讲讲了 `git push` 之后流水线会自动换上新版本，所以 AI 改的代码离所有访客只差一次推送，推送之前看 diff 就更要紧。

到这里，基础篇讲完了：从电脑、程序、网络和 HTTP，到命令行、Git、读代码和数据库，再到 Cloudflare 和部署，最后是让 AI 写代码。这些工具里那个「模型」到底是怎么工作的，从下一讲开始拆开，第一个问题是：它看到的文字是什么样子的？这就要从 token 讲起。至于「模型 + 工具 + 循环」这个结构本身，课程最后的 Agent 篇会从工具调用开始，一步步自己搭出来。

## 延伸阅读

- Claude Code 官方文档：[工作原理](https://code.claude.com/docs/en/how-claude-code-works)、[权限模式](https://code.claude.com/docs/en/permission-modes)、[最佳实践](https://code.claude.com/docs/en/best-practices)
- Codex 官方文档：[命令行](https://learn.chatgpt.com/docs/codex/cli)、[审批与安全](https://learn.chatgpt.com/docs/agent-approvals-security)、[最佳实践](https://learn.chatgpt.com/guides/best-practices)
- Grok Build 官方文档：[概览](https://docs.grok.com/build)、[改名公告](https://grok.com/news/cursor-is-now-grok-build)
- [AGENTS.md](https://agents.md)：多家工具共用的项目说明文件格式
- [git diff 文档](https://git-scm.com/docs/git-diff)：`--diff-algorithm` 一节列出了 Git 支持的几种算法
