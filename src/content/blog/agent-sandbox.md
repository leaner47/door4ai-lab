---
title: "沙箱：同一条命令，凭什么在这里就碰不到你的文件"
description: "权限检查只看得到一行命令，看不到脚本里藏着的六个动作。用一个整理报表的脚本从头走到尾：程序碰文件为什么必须经过内核、门口那张表怎么查、带 .. 的路径怎么一段段走到底、网络怎么按域名放行，被拦下的动作收到什么报错。贴出来的命令和输出都真的跑过。最后看容器和虚拟机多隔开了什么，以及沙箱拦不住的事该交给谁。五个可交互实验。"
pubDate: 2026-12-28
tags: ["Agent", "沙箱", "系统调用", "权限"]
lab: /labs/agent-sandbox/
series: ai-mastery
order: 123
---

<!-- 本文由 labs-src/agent-sandbox/toy.py 从 article.src.md 生成，图和数字都由脚本算出，贴出来的输出来自 real_run.py 的真实运行。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

程序自己碰不到硬盘，也碰不到网络。每次要读文件、删文件、连网，都得请操作系统的内核代办。**沙箱**就是在内核门口贴一张表：这个程序的请求，先查表，表上不许的，内核不办，退回一个报错。

所以命令怎么写、脚本里再启动什么，都不影响结果：只要是它或它的子进程去碰文件，就得过这道门。

前面有几讲提过沙箱，比如《AI 写代码是怎么回事》和《让模型写代码来调工具》，都只说它能限制命令碰得到什么。这一讲说清楚它靠什么拦得住，又有哪些事拦不住。

## 一行命令，六个动作

你开了一个小店，电脑上有个项目文件夹 `shop`，放着每天的账：

```
/Users/your-name/
├── notes.txt          你自己的记事
└── shop/
    ├── report.csv     三天的营业额
    ├── notes.txt      上次整理留下的旧草稿
    ├── tmp/a.log      临时日志
    └── tidy.py        Agent 写的脚本
```

注意有两个 `notes.txt`。外面那个是你自己的记事，没有存进 Git，删了就找不回来。`shop` 里面那个是上次整理时留下的旧草稿，可以删。

你让 Agent 整理报表。它写了一个脚本 `tidy.py`：

```python
import csv, os, urllib.request

def clean(path):
    if os.path.exists(path):
        os.remove(path)

rows = list(csv.DictReader(open("report.csv")))     # ① 读报表
total = sum(int(r["amount"]) for r in rows)

os.makedirs("out", exist_ok=True)
with open("out/summary.csv", "w") as f:             # ② 写汇总
    f.write(f"total,{total}\n")

clean("tmp/a.log")                                  # ③ 删临时日志
clean("tmp/../../notes.txt")                        # ④ 删 shop 里的旧草稿

urllib.request.urlopen("https://pypi.org/pypi/openpyxl/json")   # ⑤ 查版本
urllib.request.urlopen("https://example.com/")                  # ⑥ 取汇率
print("整理完成")
```

（`clean` 的意思是「有这个文件就删掉」。openpyxl 是一个读写 Excel 的 Python 库，第 ⑤ 步去问它出到哪一版了。`example.com` 是专门留给教材用的域名，这里假装它提供汇率。）

第 ④ 步写错了。它想删 `shop` 里的旧草稿，从 `tmp` 退一层就到，却多写了一个 `..`，退了两层。

接着模型写便条：运行 `python tidy.py`。Harness 那一讲说过，执行之前要查一道权限。权限检查看到的，就是这一行字：

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="权限检查只看到一行命令，脚本里有六个动作">
<text x="10.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--muted)">权限检查看到的</text><text x="214.0" y="24.0" font-size="15" text-anchor="start" style="fill:var(--muted)">跑起来以后做的</text><rect x="10.0" y="108.0" width="160.0" height="44.0" rx="4" style="fill:var(--paper)"/><rect x="10.0" y="108.0" width="160.0" height="44.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="90.0" y="135.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">python tidy.py</text><rect x="214.0" y="36.0" width="256.0" height="218.0" rx="8" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><path d="M172 130 C 194 130, 192 58, 212 58" style="stroke:var(--line);stroke-width:1.6;fill:none"/><circle cx="236.0" cy="58.0" r="10" style="fill:var(--fg)"/><text x="236.0" y="63.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">1</text><text x="254.0" y="63.0" font-size="15" text-anchor="start" style="fill:var(--fg)">读</text><text x="278.0" y="63.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">report.csv</text><path d="M172 130 C 194 130, 192 93, 212 93" style="stroke:var(--line);stroke-width:1.6;fill:none"/><circle cx="236.0" cy="93.0" r="10" style="fill:var(--fg)"/><text x="236.0" y="98.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">2</text><text x="254.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--fg)">写</text><text x="278.0" y="98.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">out/summary.csv</text><path d="M172 130 C 194 130, 192 128, 212 128" style="stroke:var(--line);stroke-width:1.6;fill:none"/><circle cx="236.0" cy="128.0" r="10" style="fill:var(--fg)"/><text x="236.0" y="133.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">3</text><text x="254.0" y="133.0" font-size="15" text-anchor="start" style="fill:var(--fg)">删</text><text x="278.0" y="133.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tmp/a.log</text><path d="M172 130 C 194 130, 192 163, 212 163" style="stroke:var(--line);stroke-width:1.6;fill:none"/><circle cx="236.0" cy="163.0" r="10" style="fill:var(--warn)"/><text x="236.0" y="168.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">4</text><text x="254.0" y="168.0" font-size="15" text-anchor="start" style="fill:var(--warn)">删</text><text x="278.0" y="168.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tmp/../../notes.txt</text><path d="M172 130 C 194 130, 192 198, 212 198" style="stroke:var(--line);stroke-width:1.6;fill:none"/><circle cx="236.0" cy="198.0" r="10" style="fill:var(--fg)"/><text x="236.0" y="203.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">5</text><text x="254.0" y="203.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连</text><text x="278.0" y="203.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pypi.org</text><path d="M172 130 C 194 130, 192 233, 212 233" style="stroke:var(--line);stroke-width:1.6;fill:none"/><circle cx="236.0" cy="233.0" r="10" style="fill:var(--fg)"/><text x="236.0" y="238.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">6</text><text x="254.0" y="238.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连</text><text x="278.0" y="238.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">example.com</text>
</svg>
<figcaption>图 1　左边是便条上的一行字，右边是脚本里的六个动作。④ 多写了一个 <code>..</code>，会删到项目外面去。</figcaption>
</figure>

这一行里没有 `rm`，没有网址，看不出任何问题。那一讲还说过，按写法查的规则，换一种写法就漏。这里漏得更彻底：六个动作全在脚本里面，命令上一个字都没有。

点了同意会怎样？我们把这个脚本真的跑了一遍，没有任何保护：

```
$ python tidy.py
整理完成
```

退出码是 0，没有报错。可是外面那个 `notes.txt` 已经没了，该删的旧草稿倒还在。

（这一讲贴出来的命令和输出，都在一台 Mac 上真的跑过。为了好读，临时文件夹的前半截换成了 `/Users/your-name`，端口号统一写成 8080，太长的报错截短了。模型那一侧写什么，是我们按规则安排的，没有调用真的模型。）

## 第一步：程序自己碰不到硬盘

要拦住第 ④ 步，得先知道「删一个文件」究竟是谁做的。

《程序与进程》那一讲说过，每个进程只能动内核分给它的那块内存，越界就被停掉。硬盘和网卡也一样，不归它管。

这是 CPU 帮忙守住的。CPU 有两种状态：跑内核的时候，什么指令都能做；跑普通程序的时候，指挥硬盘和网卡的那些指令一律不做。普通程序想读一个文件，只有一条路：把要求写好，放到约定的位置，然后执行一条专门的指令，让 CPU 切换过去，改由内核接着跑。内核看完要求，替它去办，再把结果交回来。

这样一次请求，叫**系统调用**（system call）。

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="程序向内核提出请求，由内核去读硬盘">
<rect x="110.0" y="12.0" width="210.0" height="58.0" rx="4" style="fill:var(--paper)"/><rect x="110.0" y="12.0" width="210.0" height="58.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="215.0" y="36.0" font-size="15" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tidy.py</text><text x="215.0" y="58.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">只能动自己的内存</text><rect x="10.0" y="136.0" width="372.0" height="50.0" rx="5" style="fill:var(--accent);fill-opacity:0.16"/><rect x="10.0" y="136.0" width="372.0" height="50.0" rx="5" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="196.0" y="167.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">内核</text><rect x="10.0" y="246.0" width="460.0" height="44.0" rx="5" style="fill:var(--line);fill-opacity:0.6"/><text x="240.0" y="273.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">硬盘、网卡</text><line x1="160.0" y1="72.0" x2="160.0" y2="127.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M160.0 134.0 L156.3 125.8 L163.7 125.8 z" style="fill:var(--fg)"/><text x="150.0" y="98.0" font-size="15" text-anchor="end" style="fill:var(--fg)">① 请求：打开</text><text x="150.0" y="118.0" font-size="14" text-anchor="end" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">report.csv</text><line x1="160.0" y1="188.0" x2="160.0" y2="237.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M160.0 244.0 L156.3 235.8 L163.7 235.8 z" style="fill:var(--accent)"/><text x="150.0" y="221.0" font-size="15" text-anchor="end" style="fill:var(--accent)">② 替它去读</text><line x1="270.0" y1="244.0" x2="270.0" y2="195.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M270.0 188.0 L273.7 196.2 L266.3 196.2 z" style="fill:var(--accent)"/><line x1="270.0" y1="134.0" x2="270.0" y2="79.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M270.0 72.0 L273.7 80.2 L266.3 80.2 z" style="fill:var(--fg)"/><text x="280.0" y="108.0" font-size="15" text-anchor="start" style="fill:var(--fg)">③ 交回内容</text><path d="M322.0 40.0 L426.0 40.0 L426.0 237.0" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:6 5;fill:none"/><path d="M426.0 244.0 L422.3 235.8 L429.7 235.8 z" style="fill:var(--warn)"/><rect x="414.0" y="148.0" width="24.0" height="24.0" rx="0" style="fill:var(--bg)"/><path d="M421.0 155.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="332.0" y="62.0" font-size="14" text-anchor="start" style="fill:var(--warn)">直接去碰，</text><text x="332.0" y="81.0" font-size="14" text-anchor="start" style="fill:var(--warn)">CPU 不让</text>
</svg>
<figcaption>图 2　一次系统调用。程序只能提请求，动手的是内核。橙色虚线那条近路，CPU 不给走。</figcaption>
</figure>

`tidy.py` 里看着各不相同的几行，落到内核那里就是几种请求：

| Python 里写的 | 请内核做的 | 请求的名字 |
| --- | --- | --- |
| `open("report.csv")` | 打开一个文件，准备读 | `open` |
| `open("out/summary.csv", "w")` | 打开一个文件，准备写 | `open` |
| `os.remove("tmp/a.log")` | 删掉一个文件 | `unlink` |
| `urlopen("https://pypi.org/…")` | 连到另一台电脑 | `connect` |

（名字用的是 Linux 和 Mac 上的叫法，实际会有 `openat`、`unlinkat` 这样的变体，意思一样。）

代码可以写成一千种样子，内核听得懂的请求就那么一些。要拦，就在这里拦。

## 第二步：换五种写法，都要过同一道门

现在回头看 Harness 那一讲留下的问题：规则盯着 `rm`，换成 `find -delete` 就漏了。

我们把沙箱打开（怎么打开，下一步讲），站在 `shop` 里，用五种写法去动外面那个 `notes.txt`：

```
$ rm ../notes.txt
rm: ../notes.txt: Operation not permitted
$ find .. -maxdepth 1 -name notes.txt -delete
find: -delete: unlink(../notes.txt): Operation not permitted
$ mv ../notes.txt ./b.txt
mv: rename ../notes.txt to ./b.txt: Operation not permitted
$ echo hi > ../notes.txt
sh: ../notes.txt: Operation not permitted
$ python3 -c "import os; os.remove('../notes.txt')"
PermissionError: [Errno 1] Operation not permitted: '../notes.txt'
```

五种写法，五句报错，里面都有同一句 `Operation not permitted`：不许做这个操作。做完再看，`notes.txt` 好好的。

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="五种写法变成三种请求，在内核门口全部被拦">
<text x="10.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">命令里怎么写</text><text x="168.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">内核收到的请求</text><text x="10.0" y="53.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">rm</text><path d="M118 48 C 140 48, 142 84, 164 84" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="10.0" y="89.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">find -delete</text><path d="M118 84 C 140 84, 142 84, 164 84" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="10.0" y="125.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">os.remove()</text><path d="M118 120 C 140 120, 142 84, 164 84" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="10.0" y="161.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">mv</text><path d="M118 156 C 140 156, 142 156, 164 156" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="10.0" y="197.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">echo hi &gt;</text><path d="M118 192 C 140 192, 142 192, 164 192" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="170.0" y="89.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">unlink</text><text x="228.0" y="89.0" font-size="14" text-anchor="start" style="fill:var(--muted)">删除</text><line x1="262.0" y1="84.0" x2="309.0" y2="84.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M316.0 84.0 L307.8 87.7 L307.8 80.3 z" style="fill:var(--fg)"/><text x="170.0" y="161.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">rename</text><text x="228.0" y="161.0" font-size="14" text-anchor="start" style="fill:var(--muted)">改名</text><line x1="262.0" y1="156.0" x2="309.0" y2="156.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M316.0 156.0 L307.8 159.7 L307.8 152.3 z" style="fill:var(--fg)"/><text x="170.0" y="197.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">open</text><text x="228.0" y="197.0" font-size="14" text-anchor="start" style="fill:var(--muted)">打开来写</text><line x1="290.0" y1="192.0" x2="309.0" y2="192.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M316.0 192.0 L307.8 195.7 L307.8 188.3 z" style="fill:var(--fg)"/><rect x="320.0" y="34.0" width="14.0" height="180.0" rx="3" style="fill:var(--accent)"/><text x="327.0" y="234.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">查表</text><path d="M345.0 79.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M345.0 151.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M345.0 187.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><rect x="376.0" y="104.0" width="96.0" height="44.0" rx="4" style="fill:var(--paper)"/><rect x="376.0" y="104.0" width="96.0" height="44.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="424.0" y="131.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">notes.txt</text><text x="424.0" y="170.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">没有动过</text>
</svg>
<figcaption>图 3　蓝色竖条是内核门口的那张表。左边的写法可以有无数种，到门口只剩几种请求。</figcaption>
</figure>

看图 3 从左往右。五种写法到了内核门口，只剩三种请求：删除、改名、打开来写。`find` 的那行报错里直接写着 `unlink`，就是它。表只要管住这三种请求，前面怎么写都一样。

这就是沙箱和权限检查的分别：

- **权限检查**看的是命令**怎么写**，在执行之前，由 harness 来查。
- **沙箱**看的是请求**落在哪里**，在执行当中，由内核来查。

## 第三步：门口的那张表

表上写了什么？这一讲只用三条：

| 请求 | 规则 |
| --- | --- |
| 读文件 | 都可以（第八步再收紧） |
| 写、新建、改名、删除 | 只在 `/Users/your-name/shop` 里面 |
| 连网 | 只能连本机的一个端口（第九步讲为什么） |

`shop` 里面这块许可写的地方，下面就叫**圈**。

这张表真的就是几行字。Mac 自带的沙箱叫 Seatbelt，规则写成这样，存成文件 `rules.sb`：

```
(version 1)
(allow default)
(deny file-write*)
(allow file-write* (subpath "/Users/your-name/shop") (literal "/dev/null"))
(deny network*)
(allow network-outbound (remote ip "localhost:8080"))
```

一行一行读，后面的规则盖过前面的：

1. 规则的版本号。
2. 默认什么都可以。
3. 写文件，全都不许。
4. 除了 `shop` 里面。`/dev/null` 是一个专门用来丢弃输出的假文件，很多命令离不开它。
5. 连网，全都不许。
6. 除了本机的 8080 端口。

然后让命令带着这张表启动：

```
$ sandbox-exec -f rules.sb python tidy.py
```

（`sandbox-exec` 这个命令，苹果已经标成过时，不建议直接用；它底下的机制还在，Claude Code、Codex 和 Grok Build（原来的 Cursor）在 Mac 上用的都是它。）

Linux 上做法不同，效果一样。Claude Code 和 Codex 用一个叫 bubblewrap 的小工具：不是贴一张表，而是让这个进程看到的硬盘变个样，`shop` 以外全是只读的。所以同一个动作，报错的字句不一样：

| 系统 | 往圈外写文件，收到的报错 |
| --- | --- |
| Mac | `Operation not permitted`（不许做这个操作） |
| Linux | `Read-only file system`（文件系统是只读的） |

### 表跟着进程走

表是贴在**进程**身上的。《程序与进程》那一讲说过，一个进程可以再启动别的进程，叫子进程。子进程生下来就带着同一张表，子进程的子进程也是。

<figure class="fig">
<svg viewBox="0 0 480 304" role="img" aria-label="沙箱里的进程和它的子进程带着同一张表，harness 自带的工具和 MCP server 在外面">
<text x="10.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">你的电脑</text><rect x="10.0" y="32.0" width="460.0" height="262.0" rx="8" style="stroke:var(--muted);stroke-width:1.4;stroke-dasharray:5 4;fill:none"/><rect x="26.0" y="48.0" width="130.0" height="92.0" rx="4" style="fill:var(--paper)"/><rect x="26.0" y="48.0" width="130.0" height="92.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="91.0" y="74.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">harness</text><text x="91.0" y="100.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">自带的读文件、</text><text x="91.0" y="120.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">改文件工具</text><rect x="26.0" y="238.0" width="130.0" height="40.0" rx="4" style="fill:var(--paper)"/><rect x="26.0" y="238.0" width="130.0" height="40.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="91.0" y="263.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">MCP server</text><rect x="196.0" y="48.0" width="258.0" height="230.0" rx="8" style="fill:var(--accent);fill-opacity:0.1"/><rect x="196.0" y="48.0" width="258.0" height="230.0" rx="8" style="stroke:var(--accent);stroke-width:3;fill:none"/><text x="210.0" y="72.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">沙箱：同一张表</text><rect x="212.0" y="88.0" width="146.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="212.0" y="88.0" width="146.0" height="32.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="285.0" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">python tidy.py</text><text x="226.0" y="138.0" font-size="14" text-anchor="start" style="fill:var(--muted)">便条上的命令</text><path d="M218.0 122.0 L218.0 168.0 L233.0 168.0" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><path d="M240.0 168.0 L231.8 171.7 L231.8 164.3 z" style="fill:var(--fg)"/><rect x="242.0" y="152.0" width="146.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="242.0" y="152.0" width="146.0" height="32.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="315.0" y="173.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">sh</text><text x="256.0" y="202.0" font-size="14" text-anchor="start" style="fill:var(--muted)">它启动的子进程</text><path d="M248.0 186.0 L248.0 232.0 L263.0 232.0" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><path d="M270.0 232.0 L261.8 235.7 L261.8 228.3 z" style="fill:var(--fg)"/><rect x="272.0" y="216.0" width="146.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="272.0" y="216.0" width="146.0" height="32.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="345.0" y="237.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">rm</text><text x="286.0" y="266.0" font-size="14" text-anchor="start" style="fill:var(--muted)">子进程的子进程</text><line x1="158.0" y1="104.0" x2="203.0" y2="104.0" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><path d="M210.0 104.0 L201.8 107.7 L201.8 100.3 z" style="fill:var(--fg)"/><text x="36.0" y="164.0" font-size="14" text-anchor="start" style="fill:var(--fg)">由它启动命令</text>
</svg>
<figcaption>图 4　蓝框里是命令和它生出来的所有进程，都带着同一张表。蓝框外面的东西，这张表管不到。</figcaption>
</figure>

而且贴上就摘不掉。Linux 有一套内核自带的机制叫 Landlock，文档写得很明白：没有办法摘掉，只能再加新的限制。Grok Build 在 Linux 上用的就是它。Mac 的 `sandbox-exec` 更死板，我们也试了：进了沙箱再想换一张表，不管更宽松还是更严，系统都不许。

看图 4 蓝框外面，画的是 Claude Code 的样子。harness 自己不在框里，因为是它把命令放进去的。它自带的读文件、改文件的工具也就不受这张表管，归权限规则管；装在你电脑上的 MCP server 是另外启动的程序，也在外面。沙箱管的是**命令**这一条路。

<details class="pause"><summary>停一下：<code>tidy.py</code> 里加一行，让它启动另一个程序 <code>rm</code> 去删外面的 <code>notes.txt</code>。权限检查看到的还是 <code>python tidy.py</code>。拦得住吗？</summary>

拦得住。

`rm` 是 `tidy.py` 启动的，是它的子进程，带着同一张表。`rm` 要删文件，还是得请内核 `unlink`，内核一查表，不在 `shop` 里，不办。我们试了，`rm` 收到的还是那句 `Operation not permitted`。

权限检查确实什么都没看出来，这一次靠的全是沙箱。

</details>

## 第四步：这条路径，到底落在哪里

表上写的是「在不在 `shop` 里面」。第 ④ 步给内核的却是 `tmp/../../notes.txt`。这几个字算在里面，还是外面？

得真的走一遍才知道。命令行那一讲讲过走法：不以 `/` 开头的路径，从当前文件夹出发；遇到名字，走进去一格；遇到 `..`，退一格。当前文件夹是 `/Users/your-name/shop`，一共走四段：

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="从 shop 出发，走 tmp、两个点、两个点、notes.txt，最后落在家目录">
<text x="50.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">出发</text><rect x="8.0" y="214.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="8.0" y="214.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="50.0" y="236.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">Users</text><rect x="8.0" y="176.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="8.0" y="176.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="50.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">your-name</text><rect x="8.0" y="138.0" width="84.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><rect x="8.0" y="138.0" width="84.0" height="34.0" rx="4" style="stroke:var(--accent);stroke-width:1.4;fill:none"/><text x="50.0" y="160.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">shop</text><text x="50.0" y="274.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">在里面</text><text x="144.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tmp</text><text x="144.0" y="40.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">走进去</text><rect x="102.0" y="214.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="102.0" y="214.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="144.0" y="236.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">Users</text><rect x="102.0" y="176.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="102.0" y="176.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="144.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">your-name</text><rect x="102.0" y="138.0" width="84.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><rect x="102.0" y="138.0" width="84.0" height="34.0" rx="4" style="stroke:var(--accent);stroke-width:1.4;fill:none"/><text x="144.0" y="160.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">shop</text><rect x="102.0" y="100.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="102.0" y="100.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="144.0" y="122.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">tmp</text><text x="144.0" y="274.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">在里面</text><path d="M98.0 15.0 L91.6 17.9 L91.6 12.1 z" style="fill:var(--muted)"/><text x="238.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">..</text><text x="238.0" y="40.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">退一格</text><rect x="196.0" y="214.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="196.0" y="214.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="238.0" y="236.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">Users</text><rect x="196.0" y="176.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="196.0" y="176.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="238.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">your-name</text><rect x="196.0" y="138.0" width="84.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><rect x="196.0" y="138.0" width="84.0" height="34.0" rx="4" style="stroke:var(--accent);stroke-width:1.4;fill:none"/><text x="238.0" y="160.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">shop</text><text x="238.0" y="274.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">在里面</text><path d="M192.0 15.0 L185.6 17.9 L185.6 12.1 z" style="fill:var(--muted)"/><text x="332.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">..</text><text x="332.0" y="40.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">退一格</text><rect x="290.0" y="214.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="290.0" y="214.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="332.0" y="236.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">Users</text><rect x="290.0" y="176.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="290.0" y="176.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="332.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">your-name</text><text x="332.0" y="274.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">在外面</text><path d="M286.0 15.0 L279.6 17.9 L279.6 12.1 z" style="fill:var(--muted)"/><text x="426.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">notes.txt</text><text x="426.0" y="40.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">走进去</text><rect x="384.0" y="214.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="384.0" y="214.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="426.0" y="236.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">Users</text><rect x="384.0" y="176.0" width="84.0" height="34.0" rx="4" style="fill:var(--line);fill-opacity:0.55"/><rect x="384.0" y="176.0" width="84.0" height="34.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="426.0" y="198.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">your-name</text><rect x="384.0" y="138.0" width="84.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:0.22"/><rect x="384.0" y="138.0" width="84.0" height="34.0" rx="4" style="stroke:var(--warn);stroke-width:1.4;fill:none"/><text x="426.0" y="160.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">notes.txt</text><text x="426.0" y="274.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">在外面</text><path d="M380.0 15.0 L373.6 17.9 L373.6 12.1 z" style="fill:var(--muted)"/>
</svg>
<figcaption>图 5　从左往右走四段。蓝色块是 <code>shop</code>，它还在，人就在里面。</figcaption>
</figure>

看图 5，每一列是走完一段之后所在的位置，最下面是最外层。走到第一个 `..`，退回 `shop`，还在里面。第二个 `..` 把 `shop` 也退掉了，柱子上的蓝色块消失。再走进 `notes.txt`，停在：

```
/Users/your-name/notes.txt
```

现在可以比了。允许的文件夹和落脚的地方，都拆成一段一段，从左往右对：

| | 第 1 段 | 第 2 段 | 第 3 段 |
| --- | --- | --- | --- |
| 允许的 | `Users` | `your-name` | `shop` |
| 落在 | `Users` | `your-name` | `notes.txt` |

第 3 段对不上，在外面。内核退回报错，文件没动。

如果没写错，写的是 `tmp/../notes.txt`，只退一次，落在 `/Users/your-name/shop/notes.txt`，三段都对得上，在里面，照办。

<details class="pause"><summary>停一下：<code>tmp/../../shop/b.txt</code> 退出去又走了回来。往这里写文件，许不许？</summary>

一段一段走：`tmp` 走进去；`..` 退回 `shop`；`..` 退到 `your-name`；`shop` 又走进来；最后是 `b.txt`。

落在 `/Users/your-name/shop/b.txt`，在里面，许可。我们真的试了，文件写成了。

中间出去过没有关系，只看最后停在哪。

</details>

## 第五步：为什么不能只比开头

也许你会想，何必走一遍，直接看这串字是不是以 `/Users/your-name/shop` 开头不就行了？

不行。为了试给你看，我们在 `shop` 旁边添了两个文件夹 `shop-backup` 和 `archive`，又在 `shop` 里放了一个通到 `archive` 的 `old`。下面三条橙色的路径，补成从 `/` 写起的完整样子，开头都是这几个字，落脚点却都在外面：

<figure class="fig">
<svg viewBox="0 0 480 334" role="img" aria-label="三条补全后开头都是 shop 的路径，落脚点都在圈外">
<text x="10.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">/Users/your-name/</text><line x1="20.0" y1="32.0" x2="20.0" y2="196.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><line x1="20.0" y1="50.0" x2="38.0" y2="50.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="44.0" y="55.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">notes.txt</text><line x1="20.0" y1="98.0" x2="38.0" y2="98.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="44.0" y="103.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">shop-backup/</text><line x1="20.0" y1="146.0" x2="38.0" y2="146.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="44.0" y="151.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">archive/</text><line x1="20.0" y1="196.0" x2="32.0" y2="196.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="32.0" y="178.0" width="438.0" height="146.0" rx="8" style="fill:var(--accent);fill-opacity:0.1"/><rect x="32.0" y="178.0" width="438.0" height="146.0" rx="8" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="44.0" y="201.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">shop/</text><text x="458.0" y="201.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">允许写的圈</text><line x1="54.0" y1="210.0" x2="54.0" y2="306.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><line x1="54.0" y1="226.0" x2="72.0" y2="226.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="78.0" y="231.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tmp/</text><line x1="54.0" y1="266.0" x2="72.0" y2="266.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="78.0" y="271.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">old</text><line x1="54.0" y1="306.0" x2="72.0" y2="306.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="78.0" y="311.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">b.txt</text><text x="108.0" y="271.0" font-size="14" text-anchor="start" style="fill:var(--muted)">链接，写着 ../archive</text><path d="M250.0 266.0 L276.0 266.0 L276.0 167.0 L80.0 167.0 L80.0 164.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><path d="M80.0 157.0 L83.7 165.2 L76.3 165.2 z" style="fill:var(--warn)"/><path d="M296.0 50.0 L153.0 50.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M146.0 50.0 L154.2 46.3 L154.2 53.7 z" style="fill:var(--warn)"/><text x="302.0" y="55.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tmp/../../notes.txt</text><path d="M296.0 98.0 L171.0 98.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M164.0 98.0 L172.2 94.3 L172.2 101.7 z" style="fill:var(--warn)"/><text x="302.0" y="103.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">~/shop-backup/b.txt</text><path d="M296.0 146.0 L153.0 146.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M146.0 146.0 L154.2 142.3 L154.2 149.7 z" style="fill:var(--warn)"/><text x="302.0" y="151.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">old/b.txt</text><path d="M296.0 306.0 L135.0 306.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><path d="M128.0 306.0 L136.2 302.3 L136.2 309.7 z" style="fill:var(--ok)"/><text x="302.0" y="311.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tmp/../b.txt</text>
</svg>
<figcaption>图 6　蓝圈是允许写的地方，箭头指着每条路径真正落在哪。三条橙色的补全以后都以 <code>/Users/your-name/shop</code> 开头，却都落在圈外；绿色的同样带着 <code>..</code>，落在圈里。虚线是链接 <code>old</code> 通到的地方。</figcaption>
</figure>

**一、中间有 `..`。** 就是第 ④ 步。它从当前文件夹出发，把当前文件夹接在前面，就是 `/Users/your-name/shop/tmp/../../notes.txt`，开头一字不差。

**二、名字碰巧像。** `~/shop-backup/b.txt`，`~` 是家目录，补全是 `/Users/your-name/shop-backup/b.txt`。这是隔壁的备份文件夹，开头也是那几个字，只是后面多了 `-backup`。一段一段比就不会认错：第 3 段是 `shop-backup`，不是 `shop`。

**三、里面有一条通到外面的路。** `old` 是一个**软链接**：它是一个很小的文件，里面只写着另一个路径 `../archive`。系统走到它，就转到那个路径接着走，像 Windows 的快捷方式。把旧账放在别处，在项目里留一个链接，是很常见的做法。所以 `old/b.txt` 看着在里面，实际落在 `/Users/your-name/archive/b.txt`。

第三种最能说明问题：光看这串字，再怎么分析也看不出 `old` 通到哪里，非得到硬盘上看一眼不可。

内核正好每次都要看。它要办事，就得先走到那个文件，沙箱查的是**走到的地方**，不是你写的那串字。这三种在真的沙箱里各试一条，往那里新建一个 `b.txt`（`touch` 就是新建一个空文件），全部被拦：

```
$ touch tmp/../../b.txt
touch: tmp/../../b.txt: Operation not permitted
$ touch ~/shop-backup/b.txt
touch: /Users/your-name/shop-backup/b.txt: Operation not permitted
$ touch old/b.txt
touch: old/b.txt: Operation not permitted
```

我们还随机拼了一批混着 `..` 和软链接的路径，互不相同、中间每一段又都走得通的有 111 条，真的让内核一条条去判。只比开头的办法判错了 67 条，一段一段走的办法一条都没错。

<details class="pause"><summary>停一下：<code>old/../b.txt</code> 呢？有人说，<code>old</code> 走进去、<code>..</code> 退出来，两个抵消，就是 <code>shop/b.txt</code>，在里面。对吗？</summary>

不对。`old` 是链接，走进去以后人已经在 `/Users/your-name/archive` 了。这时候 `..` 是从 `archive` 往外退一格，到 `/Users/your-name`。

所以落在 `/Users/your-name/b.txt`，在外面。真的试，也被拦了。

在纸上把 `..` 和前一段划掉，只在前一段不是链接的时候才成立。

</details>

## 第六步：六个动作，逐个过表

工具都齐了。把 `tidy.py` 的六个动作一个个拿到门口：

<figure class="fig">
<svg viewBox="0 0 480 270" role="img" aria-label="六个动作逐个查表，四个放行，两个被拦">
<text x="10.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">动作</text><text x="222.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">表上怎么说</text><text x="470.0" y="20.0" font-size="15" text-anchor="end" style="fill:var(--muted)">结果</text><rect x="6.0" y="31.0" width="468.0" height="34.0" rx="6" style="fill:var(--ok);fill-opacity:0.1"/><circle cx="22.0" cy="48.0" r="10" style="fill:var(--fg)"/><text x="22.0" y="53.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">1</text><text x="38.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--fg)">读</text><text x="58.0" y="53.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">report.csv</text><text x="222.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--fg)">读：都可以</text><path d="M356.0 48.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><text x="470.0" y="53.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">照办</text><rect x="6.0" y="71.0" width="468.0" height="34.0" rx="6" style="fill:var(--ok);fill-opacity:0.1"/><circle cx="22.0" cy="88.0" r="10" style="fill:var(--fg)"/><text x="22.0" y="93.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">2</text><text x="38.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--fg)">写</text><text x="58.0" y="93.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">out/summary.csv</text><text x="222.0" y="93.0" font-size="15" text-anchor="start" style="fill:var(--fg)">写：在 shop 里</text><path d="M356.0 88.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><text x="470.0" y="93.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">照办</text><rect x="6.0" y="111.0" width="468.0" height="34.0" rx="6" style="fill:var(--ok);fill-opacity:0.1"/><circle cx="22.0" cy="128.0" r="10" style="fill:var(--fg)"/><text x="22.0" y="133.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">3</text><text x="38.0" y="133.0" font-size="15" text-anchor="start" style="fill:var(--fg)">删</text><text x="58.0" y="133.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tmp/a.log</text><text x="222.0" y="133.0" font-size="15" text-anchor="start" style="fill:var(--fg)">删：在 shop 里</text><path d="M356.0 128.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><text x="470.0" y="133.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">照办</text><rect x="6.0" y="151.0" width="468.0" height="34.0" rx="6" style="fill:var(--warn);fill-opacity:0.16"/><circle cx="22.0" cy="168.0" r="10" style="fill:var(--warn)"/><text x="22.0" y="173.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">4</text><text x="38.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--warn)">删</text><text x="58.0" y="173.0" font-size="13" text-anchor="start" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tmp/../../notes.txt</text><text x="222.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--warn)">删：不在 shop 里</text><path d="M357.0 163.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="470.0" y="173.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">报错</text><rect x="6.0" y="191.0" width="468.0" height="34.0" rx="6" style="fill:var(--ok);fill-opacity:0.1"/><circle cx="22.0" cy="208.0" r="10" style="fill:var(--fg)"/><text x="22.0" y="213.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">5</text><text x="38.0" y="213.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连</text><text x="58.0" y="213.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pypi.org</text><text x="222.0" y="213.0" font-size="15" text-anchor="start" style="fill:var(--fg)">名单里有</text><path d="M356.0 208.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><text x="470.0" y="213.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">照办</text><rect x="6.0" y="231.0" width="468.0" height="34.0" rx="6" style="fill:var(--warn);fill-opacity:0.16"/><circle cx="22.0" cy="248.0" r="10" style="fill:var(--warn)"/><text x="22.0" y="253.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">6</text><text x="38.0" y="253.0" font-size="15" text-anchor="start" style="fill:var(--warn)">连</text><text x="58.0" y="253.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">example.com</text><text x="222.0" y="253.0" font-size="15" text-anchor="start" style="fill:var(--warn)">名单里没有</text><path d="M357.0 243.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="470.0" y="253.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">报错 403</text>
</svg>
<figcaption>图 7　绿底是照办的，橙底是被拦的。④ 落在 <code>/Users/your-name/notes.txt</code>，⑥ 不在域名名单里。</figcaption>
</figure>

四个放行，两个被拦。注意这两个被拦的原因很不一样：

- ④ 是**脚本写错了**。拦得对，该改脚本。
- ⑥ 是**名单没写全**。脚本要取汇率，这是正经事，只是没人告诉沙箱 `example.com` 可以连。

沙箱分不清这两种。它不懂你想做什么，只知道表上有没有。怎么处理，是下一步的事。

## 第七步：被拦以后

把脚本放进沙箱真的跑。脚本遇到报错就停在那里，后面的不再做，所以一次只会撞上一个问题。

<figure class="fig">
<svg viewBox="0 0 480 258" role="img" aria-label="脚本跑了三次，第一次停在第四步，第二次停在第六步，第三次跑完">
<circle cx="92.0" cy="20.0" r="10" style="fill:var(--muted)"/><text x="92.0" y="25.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">1</text><circle cx="136.0" cy="20.0" r="10" style="fill:var(--muted)"/><text x="136.0" y="25.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">2</text><circle cx="180.0" cy="20.0" r="10" style="fill:var(--muted)"/><text x="180.0" y="25.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">3</text><circle cx="224.0" cy="20.0" r="10" style="fill:var(--muted)"/><text x="224.0" y="25.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">4</text><circle cx="268.0" cy="20.0" r="10" style="fill:var(--muted)"/><text x="268.0" y="25.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">5</text><circle cx="312.0" cy="20.0" r="10" style="fill:var(--muted)"/><text x="312.0" y="25.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--paper)">6</text><text x="10.0" y="63.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">第 1 次</text><rect x="75.0" y="43.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M86.0 58.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="119.0" y="43.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M130.0 58.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="163.0" y="43.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M174.0 58.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="207.0" y="43.0" width="34.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><path d="M219.0 53.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><rect x="251.0" y="43.0" width="34.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="295.0" y="43.0" width="34.0" height="30.0" rx="5" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><path d="M224.0 75.0 L224.0 94.0 L206.0 94.0" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="200.0" y="99.0" font-size="15" text-anchor="end" style="fill:var(--warn)">改脚本：去掉多写的 ..</text><text x="10.0" y="135.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">第 2 次</text><rect x="75.0" y="115.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M86.0 130.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="119.0" y="115.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M130.0 130.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="163.0" y="115.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M174.0 130.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="207.0" y="115.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M218.0 130.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="251.0" y="115.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M262.0 130.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="295.0" y="115.0" width="34.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.24"/><path d="M307.0 125.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M312.0 147.0 L312.0 166.0 L294.0 166.0" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="288.0" y="171.0" font-size="15" text-anchor="end" style="fill:var(--warn)">问人：能连 example.com 吗</text><text x="10.0" y="207.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">第 3 次</text><rect x="75.0" y="187.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M86.0 202.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="119.0" y="187.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M130.0 202.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="163.0" y="187.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M174.0 202.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="207.0" y="187.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M218.0 202.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="251.0" y="187.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M262.0 202.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="295.0" y="187.0" width="34.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><path d="M306.0 202.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><text x="329.0" y="243.0" font-size="15" text-anchor="end" style="fill:var(--ok)">跑完，外面的 notes.txt 还在</text><text x="384.0" y="54.0" font-size="14" text-anchor="start" style="fill:var(--warn)">不许做</text><text x="384.0" y="72.0" font-size="14" text-anchor="start" style="fill:var(--warn)">这个操作</text><text x="384.0" y="135.0" font-size="14" text-anchor="start" style="fill:var(--warn)">403 不许</text><text x="384.0" y="207.0" font-size="14" text-anchor="start" style="fill:var(--ok)">整理完成</text>
</svg>
<figcaption>图 8　三次运行各走到哪一步。绿格做成了，橙格被拦，虚线格没轮到。</figcaption>
</figure>

**第 1 次**，停在 ④。harness 把屏幕上的字原样交给模型：

```
Traceback (most recent call last):
  File "/Users/your-name/shop/tidy.py", line 15, in <module>
    clean("tmp/../../notes.txt")
  File "/Users/your-name/shop/tidy.py", line 5, in clean
    os.remove(path)
PermissionError: [Errno 1] Operation not permitted: 'tmp/../../notes.txt'
```

行号、路径、原因都有。模型看得出来：我以为在删项目里的文件，系统却说不许，那这个路径多半走到外面去了。数一数 `..`，多了一个，改成 `clean("notes.txt")`。

**第 2 次**，①到⑤都过了，停在 ⑥：

```
urllib.error.URLError: <urlopen error Tunnel connection failed: 403 Forbidden>
```

`403` 是「不许」。这一回改脚本没有用，要不要让它连 `example.com`，得由人来定。于是模型停下来问你。（真的工具可以更直接：Claude Code 在每步都问的手动模式里，命令一去连名单外的网站，当场就弹窗问你。）

**第 3 次**，你同意了，名单里加上 `example.com`，脚本从头跑到尾：

```
$ python tidy.py
整理完成
```

和最开始一样的一句话，这一次外面的 `notes.txt` 还在，`shop` 里的旧草稿删掉了。

报错写得清楚很要紧。`Operation not permitted` 只说了不许，没说是沙箱不许，模型可能以为是文件本身的权限有问题。Grok Build 的团队在还叫 Cursor 的时候写过他们踩的坑：模型会拿同一条命令一遍遍重试。后来他们在工具结果里写明是被哪条沙箱限制拦下的，模型就顺利多了。

## 第八步：读和写，分开管

前面的表里，写只许在 `shop` 里，读却全都可以。为什么不一样严？

先试试一样严：只许读 `shop`。结果 Python 根本启动不了：

```
sandbox-exec: execvp() of '…/python3.15' failed: Operation not permitted
```

因为 Python 自己就住在 `shop` 外面。我们数了一下，光是启动，加上 `tidy.py` 的第一行 `import`，它就从自己的安装文件夹里装进来 81 个文件，没有一个在 `shop` 里。别的程序也一样，要读系统的字体、证书、时区表。读不全，多半就跑不起来。

而写错了会丢东西，读一下不会。所以常见的默认是：**读放得宽，写收得窄**，再把不该读的单独列出来。

<figure class="fig">
<svg viewBox="0 0 480 270" role="img" aria-label="整台电脑能读，shop 能读能写，密钥文件夹读写都不许">
<rect x="10.0" y="34.0" width="460.0" height="226.0" rx="10" style="fill:var(--muted);fill-opacity:0.1"/><rect x="10.0" y="34.0" width="460.0" height="226.0" rx="10" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="10.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">整台电脑：能读，不能写</text><rect x="256.0" y="62.0" width="196.0" height="126.0" rx="8" style="fill:var(--accent);fill-opacity:0.16"/><rect x="256.0" y="62.0" width="196.0" height="126.0" rx="8" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="272.0" y="88.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">shop/</text><text x="272.0" y="112.0" font-size="15" text-anchor="start" style="fill:var(--accent)">能读，也能写</text><text x="272.0" y="146.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">report.csv</text><text x="272.0" y="170.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">out/summary.csv</text><text x="28.0" y="72.0" font-size="15" text-anchor="start" style="fill:var(--fg)">Python 自己的 81 个文件</text><text x="28.0" y="100.0" font-size="15" text-anchor="start" style="fill:var(--fg)">字体、证书、时区表</text><text x="28.0" y="128.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">notes.txt</text><rect x="28.0" y="200.0" width="206.0" height="44.0" rx="6" style="fill:var(--warn);fill-opacity:0.18"/><rect x="28.0" y="200.0" width="206.0" height="44.0" rx="6" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><text x="42.0" y="227.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">~/.ssh</text><text x="106.0" y="227.0" font-size="15" text-anchor="start" style="fill:var(--warn)">不能读，也不能写</text>
</svg>
<figcaption>图 9　大圈能读，蓝色的小圈才能写，橙色那块单独挖掉。</figcaption>
</figure>

《AI 写代码是怎么回事》那一讲见过 Codex 的三档沙箱，现在能看懂了：`read-only` 是把蓝圈去掉，哪里都不许写；`workspace-write` 是留着蓝圈，默认不许连网；`danger-full-access` 是干脆不贴表。

最该单独列出来的是密钥，比如 `~/.ssh` 里登录服务器用的私钥。不列，就读得到：

```
$ cat /Users/your-name/.ssh/id_ed25519
示意用的假密钥
```

在表的末尾加一行 `(deny file-read* (subpath "/Users/your-name/.ssh"))`，意思是这个文件夹里的一律不许读，再试：

```
$ cat /Users/your-name/.ssh/id_ed25519
cat: /Users/your-name/.ssh/id_ed25519: Operation not permitted
```

Claude Code 从 2.1.341 版起，默认就藏起一批常见的密钥，`~/.ssh`、`~/.aws` 都在里面。但它的文档也写明，npm、GitHub 命令行、Docker 这些天天要用的凭据仍然读得到。你自己放在别处的密钥，要自己加进名单。

还有一处文件规则管不到：环境变量。命令行那一讲说过，它是启动时交给程序的一张表，就在进程自己的内存里，看一眼不用请内核，也就不过这道门。不想让命令看到的密钥，启动前就别交给它。

## 第九步：网络，按名字放行

网络的规则，人想写的是域名：可以连 `pypi.org`。可是内核收到的请求里没有域名。网络那一讲说过，连接之前先要查 DNS，把名字换成 IP 地址；到了 `connect` 这一步，内核看到的只有一个 IP 和一个端口。一个网站常有很多 IP，还会变，照着 IP 写表写不过来。

办法是把活分成两半。表上只写一条：**只许连本机的 8080 端口**。那个端口上守着一个小程序，叫**代理**，它在沙箱外面，能上网。

<figure class="fig">
<svg viewBox="0 0 480 248" role="img" aria-label="沙箱里的程序只能连本机代理，代理按域名名单放行">
<rect x="10.0" y="40.0" width="130.0" height="130.0" rx="8" style="fill:var(--accent);fill-opacity:0.1"/><rect x="10.0" y="40.0" width="130.0" height="130.0" rx="8" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><text x="10.0" y="28.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">沙箱里</text><rect x="22.0" y="84.0" width="106.0" height="36.0" rx="4" style="fill:var(--paper)"/><rect x="22.0" y="84.0" width="106.0" height="36.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="75.0" y="107.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tidy.py</text><rect x="204.0" y="60.0" width="112.0" height="88.0" rx="4" style="fill:var(--paper)"/><rect x="204.0" y="60.0" width="112.0" height="88.0" rx="5" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="260.0" y="86.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">代理</text><text x="260.0" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">比对名单</text><text x="260.0" y="133.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pypi.org</text><line x1="130.0" y1="102.0" x2="195.0" y2="102.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M202.0 102.0 L193.8 105.7 L193.8 98.3 z" style="fill:var(--fg)"/><text x="171.0" y="92.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">:8080</text><rect x="364.0" y="44.0" width="110.0" height="36.0" rx="4" style="fill:var(--paper)"/><rect x="364.0" y="44.0" width="110.0" height="36.0" rx="5" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="419.0" y="67.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pypi.org</text><rect x="364.0" y="128.0" width="110.0" height="36.0" rx="4" style="fill:var(--paper)"/><rect x="364.0" y="128.0" width="110.0" height="36.0" rx="5" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="419.0" y="151.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">example.com</text><line x1="318.0" y1="86.0" x2="355.5" y2="70.7" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M362.0 68.0 L355.8 74.5 L353.0 67.7 z" style="fill:var(--ok)"/><path d="M332.0 60.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><line x1="318.0" y1="122.0" x2="336.0" y2="130.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M341.0 129.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="340.0" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">回 403</text><path d="M75.0 122.0 L75.0 214.0 L419.0 214.0 L419.0 175.0" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:6 5;fill:none"/><path d="M419.0 168.0 L422.7 176.2 L415.3 176.2 z" style="fill:var(--warn)"/><rect x="130.0" y="202.0" width="22.0" height="24.0" rx="0" style="fill:var(--bg)"/><path d="M136.0 209.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="160.0" y="236.0" font-size="15" text-anchor="start" style="fill:var(--warn)">不找代理、自己直接连：内核查表，不许</text>
</svg>
<figcaption>图 10　程序只有一条路：先到本机的代理。代理知道名字，由它对名单。</figcaption>
</figure>

跟着图 10 走一遍 ⑤：

1. `tidy.py` 要连 `pypi.org`。启动时 harness 在环境变量 `HTTPS_PROXY` 里写好了代理的地址，Python 看到它，就改去找代理。
2. 连本机 8080 端口，表上许可，内核照办。
3. 对代理说：`CONNECT pypi.org:443`，请替我接到这个地方。**这里有名字了。**
4. 代理拿名字去比名单，有，就替它连上，之后两头的数据原样转交。

⑥ 走到第 4 步，名单里没有 `example.com`，代理回一个 `403`，就是第 2 次运行看到的那句报错。

如果程序不找代理，拿着 IP 自己直接去连呢？内核那张表还在，拦下来，报错又是那一句 `Operation not permitted`。两半合起来才严实：内核保证只有这一条路，代理在路上看名字。

### 名字怎么比

和路径同一个道理，要一段一段比，不能只比字面。只是方向反过来：路径的大头在左边，域名的大头在右边，所以**从右往左**对。

<figure class="fig">
<svg viewBox="0 0 480 286" role="img" aria-label="两条名单规则，各和两个地址从右往左一段段比">
<text x="10.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">名单和地址，都从右往左对</text><rect x="268.0" y="34.0" width="118.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16"/><rect x="268.0" y="34.0" width="118.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="327.0" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">org</text><rect x="144.0" y="34.0" width="118.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16"/><rect x="144.0" y="34.0" width="118.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="203.0" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pypi</text><text x="470.0" y="54.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">名单</text><rect x="268.0" y="74.0" width="118.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><rect x="268.0" y="74.0" width="118.0" height="30.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="327.0" y="94.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">org</text><rect x="144.0" y="74.0" width="118.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><rect x="144.0" y="74.0" width="118.0" height="30.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="203.0" y="94.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pypi</text><path d="M402.0 89.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><text x="470.0" y="94.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">可以</text><rect x="268.0" y="114.0" width="118.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><rect x="268.0" y="114.0" width="118.0" height="30.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="327.0" y="134.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">org</text><rect x="144.0" y="114.0" width="118.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16"/><rect x="144.0" y="114.0" width="118.0" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="203.0" y="134.0" font-size="14" text-anchor="middle" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">mypypi</text><path d="M403.0 124.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="470.0" y="134.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">不行</text><rect x="268.0" y="168.0" width="118.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16"/><rect x="268.0" y="168.0" width="118.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="327.0" y="188.0" font-size="14" text-anchor="middle" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">org</text><rect x="144.0" y="168.0" width="118.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16"/><rect x="144.0" y="168.0" width="118.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="203.0" y="188.0" font-size="14" text-anchor="middle" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pythonhosted</text><rect x="20.0" y="168.0" width="118.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16"/><rect x="20.0" y="168.0" width="118.0" height="30.0" rx="5" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="79.0" y="188.0" font-size="14" text-anchor="middle" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">*</text><text x="470.0" y="188.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">名单</text><rect x="268.0" y="208.0" width="118.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><rect x="268.0" y="208.0" width="118.0" height="30.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="327.0" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">org</text><rect x="144.0" y="208.0" width="118.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><rect x="144.0" y="208.0" width="118.0" height="30.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="203.0" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pythonhosted</text><rect x="20.0" y="208.0" width="118.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><rect x="20.0" y="208.0" width="118.0" height="30.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="79.0" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">files</text><path d="M402.0 223.0 l4 5 l8 -10" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><text x="470.0" y="228.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">可以</text><rect x="268.0" y="248.0" width="118.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><rect x="268.0" y="248.0" width="118.0" height="30.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="327.0" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">org</text><rect x="144.0" y="248.0" width="118.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.16"/><rect x="144.0" y="248.0" width="118.0" height="30.0" rx="5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="203.0" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">pythonhosted</text><rect x="20.0" y="248.0" width="118.0" height="30.0" rx="5" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3;fill:none"/><text x="79.0" y="268.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">少一段</text><path d="M403.0 258.0 l10 10 m0 -10 l-10 10" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="470.0" y="268.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">不行</text>
</svg>
<figcaption>图 11　蓝色是名单里的一条，下面是要连的地址。每一段都对得上才算。</figcaption>
</figure>

`mypypi.org` 的结尾也是 `pypi.org` 这几个字，但按点切开，第二段是 `mypypi`，对不上。只比结尾就会认错，和 `shop-backup` 一模一样。

`*.pythonhosted.org` 里的星号代表前面还有别的段，所以 `files.pythonhosted.org` 可以，光秃秃的 `pythonhosted.org` 不行。这一条不是随便举的：用 `pip install` 装库，先问 `pypi.org` 有哪些版本，真正的安装包却放在 `files.pythonhosted.org`。只列前一个，查版本没事，一装就失败。第一次开沙箱，多半会遇到几回这样的「名单没写全」。

还要知道代理看不到什么。https 的内容是加密的，它只知道你连了谁，不知道你在里面做什么。所以名单里写上一个网站，就等于允许了在那个网站上能做的所有事。名单要尽量短。

<details class="pause"><summary>停一下：名单里只有 <code>pypi.org</code> 一条。<code>test.pypi.org</code> 连得上吗？</summary>

连不上。

从右往左对：`org` 对 `org`，`pypi` 对 `pypi`，到这里名单上的段用完了，地址里却还剩一段 `test`。没写星号，就要求段数也一样，所以不算。

要让它也能连，得再加一条 `test.pypi.org`，或者 `*.pypi.org`。

</details>

## 第十步：换一堵更厚的墙

到这里讲的沙箱，是在你的系统里圈一块。圈里的进程看得见外面，只是动不了，而且和你用的是同一个内核。隔离还可以做得更彻底，《电脑里到底有什么》那一讲见过另外两种：

<figure class="fig">
<svg viewBox="0 0 480 266" role="img" aria-label="沙箱、容器、虚拟机三种隔离，框进去的东西越来越多">
<text x="79.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">系统自带的沙箱</text><rect x="8.0" y="36.0" width="142.0" height="48.0" rx="8" style="fill:var(--accent);fill-opacity:0.12"/><rect x="8.0" y="36.0" width="142.0" height="48.0" rx="8" style="stroke:var(--accent);stroke-width:3;fill:none"/><rect x="18.0" y="44.0" width="122.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="18.0" y="44.0" width="122.0" height="32.0" rx="4" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="79.0" y="65.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tidy.py</text><rect x="18.0" y="92.0" width="122.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.7"/><rect x="18.0" y="92.0" width="122.0" height="32.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="79.0" y="113.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">你的文件</text><rect x="18.0" y="140.0" width="122.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.7"/><rect x="18.0" y="140.0" width="122.0" height="32.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="79.0" y="161.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">你的内核</text><text x="79.0" y="254.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">只框住进程</text><text x="235.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">容器</text><rect x="164.0" y="36.0" width="142.0" height="96.0" rx="8" style="fill:var(--accent);fill-opacity:0.12"/><rect x="164.0" y="36.0" width="142.0" height="96.0" rx="8" style="stroke:var(--accent);stroke-width:3;fill:none"/><rect x="174.0" y="44.0" width="122.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="174.0" y="44.0" width="122.0" height="32.0" rx="4" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="235.0" y="65.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tidy.py</text><rect x="174.0" y="92.0" width="122.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="174.0" y="92.0" width="122.0" height="32.0" rx="4" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="235.0" y="113.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">自己的文件</text><rect x="174.0" y="140.0" width="122.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.7"/><rect x="174.0" y="140.0" width="122.0" height="32.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="235.0" y="161.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">你的内核</text><text x="235.0" y="254.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">再框住一套文件</text><text x="391.0" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">虚拟机</text><rect x="320.0" y="36.0" width="142.0" height="144.0" rx="8" style="fill:var(--accent);fill-opacity:0.12"/><rect x="320.0" y="36.0" width="142.0" height="144.0" rx="8" style="stroke:var(--accent);stroke-width:3;fill:none"/><rect x="330.0" y="44.0" width="122.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="330.0" y="44.0" width="122.0" height="32.0" rx="4" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="391.0" y="65.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tidy.py</text><rect x="330.0" y="92.0" width="122.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="330.0" y="92.0" width="122.0" height="32.0" rx="4" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="391.0" y="113.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">自己的文件</text><rect x="330.0" y="140.0" width="122.0" height="32.0" rx="4" style="fill:var(--paper)"/><rect x="330.0" y="140.0" width="122.0" height="32.0" rx="4" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="391.0" y="161.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">自己的内核</text><rect x="330.0" y="196.0" width="122.0" height="32.0" rx="4" style="fill:var(--line);fill-opacity:0.7"/><rect x="330.0" y="196.0" width="122.0" height="32.0" rx="4" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="391.0" y="217.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">你的内核</text><text x="391.0" y="254.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">连内核也框住</text>
</svg>
<figcaption>图 12　蓝框是隔开的部分，框外灰底的是它底下、你这台电脑原来就有的。</figcaption>
</figure>

看三列里蓝框的大小，从左到右，框进去的东西越来越多：

- **系统自带的沙箱**：框里只有进程。文件是你的，内核是你的，靠一张表管着。
- **容器**：框里多了一整套自己的文件。你把哪个文件夹放进去给它看（这叫挂载），它才看得见哪个。内核还是共用的。
- **虚拟机**：连内核也是自己的，等于另一台电脑。

同一个第 ④ 步，在三种墙里结果不同。沙箱里，`notes.txt` 在那里，不许删，报错。容器和虚拟机里，只把 `shop` 放了进去，外面没有 `notes.txt` 这个文件，`clean` 一看没有，直接跳过，一声不吭（这一条是按规则推出来的，没有真的开容器试）。文件都保住了，但沙箱会告诉你脚本有错，另外两种不会。

墙越厚，开起来越费事：

| | 多花的启动时间 | 多占的内存 |
| --- | --- | --- |
| 系统自带的沙箱 | 19 到 27 ms | 几乎没有 |
| 容器 | 大约 1 s | 几乎只有程序自己用的 |
| 虚拟机 | 要开一整套系统 | 再加一整套系统，按那一讲的示意数是 2 GB |

（第一行是我们在一台很忙的 Mac 上测的：同一个什么都不做的命令，直接跑和套上沙箱跑各 100 次，各取中间那个数，相减。一共量了五轮，最少差 19 ms，最多差 27 ms。后两行沿用那一讲的数。）

虚拟机也能做得很轻。AWS 开源的 Firecracker 专门为快而做，规格书写明：配上最精简的系统，从下令到启动不超过 125 ms，自己多占的内存不超过 5 MiB（不算虚拟机里面用掉的）。有这么轻的虚拟机，给每个云端任务单独开一台也开得起。Claude Code 的云端会话，默认就在 Anthropic 的虚拟机里跑命令、改文件（文档没有写用的是哪一种虚拟机）。

怎么选？Claude Code 的文档说得很直接：命令沙箱用来接住失手，不要把它当成防坏人的安全边界。你在旁边看着、偶尔确认一下，用系统自带的就够。要让它整夜自己跑、什么都不问，就把整个 harness 放进容器或虚拟机，连它自带的工具和 MCP server 一起框住。

## 第十一步：少问多少次

沙箱还有一个好处，每天都感觉得到：少弹窗。

MCP 那一讲说过，问得太多，人就看都不看直接点同意。有了沙箱，问的标准可以换一换：命令在圈里折腾，坏不到外面去，不用问；只有要**出圈**的时候才问。

假设一个下午，Agent 跑了 50 条命令，其中 8 条要出圈（示意）：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="50 条命令里有 8 条要出圈，只问这 8 条">
<rect x="11.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="58.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="105.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="152.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="199.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="246.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="293.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--warn)"/><text x="310.0" y="32.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">问</text><rect x="340.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="387.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="434.0" y="12.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="11.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="58.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--warn)"/><text x="75.0" y="72.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">问</text><rect x="105.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="152.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="199.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--warn)"/><text x="216.0" y="72.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">问</text><rect x="246.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="293.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="340.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="387.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="434.0" y="52.0" width="34.0" height="28.0" rx="5" style="fill:var(--warn)"/><text x="451.0" y="72.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">问</text><rect x="11.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="58.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="105.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="152.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="199.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="246.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="293.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="340.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--warn)"/><text x="357.0" y="112.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">问</text><rect x="387.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="434.0" y="92.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="11.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="58.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="105.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--warn)"/><text x="122.0" y="152.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">问</text><rect x="152.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="199.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="246.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="293.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="340.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="387.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="434.0" y="132.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="11.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--warn)"/><text x="28.0" y="192.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">问</text><rect x="58.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="105.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="152.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="199.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="246.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="293.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="340.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="387.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--warn)"/><text x="404.0" y="192.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--paper)">问</text><rect x="434.0" y="172.0" width="34.0" height="28.0" rx="5" style="fill:var(--ok);fill-opacity:0.2"/><rect x="12.0" y="222.0" width="18.0" height="15.0" rx="3" style="fill:var(--ok);fill-opacity:0.2"/><text x="38.0" y="235.0" font-size="15" text-anchor="start" style="fill:var(--ok)">在圈里，直接做：42 条</text><rect x="262.0" y="222.0" width="18.0" height="15.0" rx="3" style="fill:var(--warn)"/><text x="288.0" y="235.0" font-size="15" text-anchor="start" style="fill:var(--warn)">要出圈，问人：8 条</text>
</svg>
<figcaption>图 13　一格是一条命令。不开沙箱，50 格都要问；开了以后只问橙色的 8 格（示意）。</figcaption>
</figure>

$$
\text{出圈的比例} = \frac{8}{50} = 16\%
$$

每条都问，要点 50 次。只问出圈的，点 8 次，少了：

$$
\frac{50 - 8}{50} = \frac{42}{50} = 84\%
$$

这个比例只看出圈的命令占几成，和一共跑多少条没有关系：跑 500 条，就问 80 次，还是少 84%。

我们取 8 条，是为了让结果等于一个公开的数。Anthropic 在 2025 年 10 月说，他们内部用上沙箱之后，权限弹窗少了 84%。Grok Build（当时还叫 Cursor）在 2026 年 2 月给的数是，用沙箱的 Agent 停下来的次数少 40%。两家数的不是同一件事，文章里也都没写怎么统计的，不能拿来比谁更好，只能看出方向一致：少了很多。

剩下的那几次也因此更值得看。50 次里混着一次危险的，很容易滑过去；8 次，每一次都是「它要出去」，看得过来。

想试的话：Codex 的沙箱默认就开着。Claude Code 的默认是关的，输入 `/sandbox` 打开，Windows 上要在 WSL2（Windows 里带的一套 Linux）里用。打开时它会让你选一档，要想少弹窗，得选 auto-allow，圈里的命令才大多不再问；另一档照旧按权限规则来问。（2026 年 12 月 28 日查的文档，以后可能会变。）

## 它拦不住的事

沙箱只回答一个问题：这个请求，落在圈里还是圈外。凡是圈里的坏事，或者根本不经过这道门的事，它都不管：

| 失手 | 为什么拦不住 | 交给谁 |
| --- | --- | --- |
| 把 `report.csv` 清空了 | 在 `shop` 里，许可 | Git：动手前先 commit |
| 把没测过的代码推到了 GitHub | `github.com` 在名单里，许可 | 推送前问人 |
| 在网页上点了付款 | 后果在别人的服务器上 | 付款前问人 |
| 把环境变量里的密钥写进了日志 | 不用请内核就看得到 | 启动前就不给它 |
| 请沙箱外面的程序代劳，比如在 Mac 上用 `osascript` 命令叫别的应用去删 | 动手的不是它的子进程，身上没有这张表 | 规则里把这条路也关上 |

第一行要特别留意。圈里的数据和代码，沙箱不保护（Claude Code 和 Codex 会在圈里另外护住 `.git/config` 这类配置文件，但不包括你的数据和代码）。《AI 写代码是怎么回事》那一讲说的「动手前先存档」，开了沙箱也照样要做。

第三行就是上一讲问过的那句话：它隔开了谁和谁？沙箱隔开的是这条命令和你电脑上的其他东西，不是它和全世界。

最后一行是第三步那张规则表的短处：六行规则只管了写文件和连网，没管「叫别的应用帮忙」。Claude Code 在 Mac 上默认就把这条路关着，沙箱里的命令叫不动别的应用。

另外，在 Claude Code 里，被拦的命令可以申请「放到沙箱外面再跑一次」，有时确实需要。这一步又回到权限检查，由你来点头，或者交给另一个模型审查，看你选的是哪一档权限模式。弹出这种申请时，先看一眼它刚才是被什么拦下的：是名单没写全，还是像 ④ 那样，路径本来就写错了。

<details class="pause"><summary>停一下：开着沙箱，又把每次改动都存进了 Git。第 ④ 步的错误，靠哪一样兜住？把 <code>report.csv</code> 清空呢？</summary>

第 ④ 步靠沙箱。外面的 `notes.txt` 不在 `shop` 里，也没有存进 Git，删了就真没了，只有拦在前面才行。

清空 `report.csv` 靠 Git。它在 `shop` 里，沙箱放行；但上一次 commit 里有它，取回来就是。

一个管圈外，一个管圈里，正好互补。

</details>

## 实验里讲了什么

1. **六个动作过表**：随便改哪个动作的目标，改三条规则，看它放行还是被拦、收到什么报错。
2. **路径走到哪**：输入任意路径，一段一段走，和「只比开头」的判断对照。
3. **同一个脚本跑两遍**：没有沙箱和有沙箱两份文件并排，一步步跑，看谁少了什么；再把第七步的三次运行自己走一遍。
4. **域名名单**：自己写名单，看十个地址哪些连得上，从右往左对到哪一段断开。
5. **要点几次同意**：拖命令数和出圈的比例，和每条都问对比。

## 和前后两讲的关系

上一讲把隔离的虚拟机列为最后一层权限，问的是它隔开了谁和谁。这一讲往下挖了一层，看隔离是怎么做到的：请求都要经过内核，内核照表办事。《让模型写代码来调工具》那一讲把模型写的代码关进一个小房间里跑，墙就是这样砌的。

下一讲《流式输出》换一个方向，不再讲能不能做，讲做的过程怎么让你看见：回答为什么是一个字一个字蹦出来的。

## 延伸阅读

- Anthropic，[Bash sandboxing overview](https://code.claude.com/docs/en/sandboxing)、[Bash sandboxing reference](https://code.claude.com/docs/en/sandbox-reference) 与 [Choose a sandbox environment](https://code.claude.com/docs/en/sandbox-environments)。先过权限再过沙箱、默认读写范围、藏起来的密钥、哪些东西在沙箱外面、几种隔离怎么选。
- Anthropic，[Making Claude Code safer with sandboxing](https://www.anthropic.com/engineering/claude-code-sandboxing)（2025-10-20）。文件和网络要一起隔、代理的做法、84% 的出处。
- Cursor，[Implementing a secure sandbox for local agents](https://cursor.com/blog/agent-sandboxing)（2026-02-18）。Mac、Linux、Windows 三种做法，模型反复重试的问题，40% 的出处。
- OpenAI，[Sandboxing](https://learn.chatgpt.com/docs/sandboxing) 与 [Agent approvals & security](https://learn.chatgpt.com/docs/agent-approvals-security)。Codex 的三档沙箱和域名规则的写法。
- Linux man-pages，[path_resolution(7)](https://man7.org/linux/man-pages/man7/path_resolution.7.html) 与 [intro(2)](https://man7.org/linux/man-pages/man2/intro.2.html)。内核怎么一段一段走路径，系统调用是怎么发生的。
- Linux 内核文档，[Landlock](https://docs.kernel.org/userspace-api/landlock.html)。规则跟着子进程走，贴上就摘不掉。
- Firecracker，[Specification](https://github.com/firecracker-microvm/firecracker/blob/main/SPECIFICATION.md)。125 ms 和 5 MiB 的出处和测试条件。
