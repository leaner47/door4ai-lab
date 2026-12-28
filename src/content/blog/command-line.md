---
title: "命令行：你打的一行字，电脑是怎么拆开、找到、跑起来的"
description: "用一份 6 行的日志从头走到尾，看一行命令怎么数出哪个模块报错最多：一行字怎么按空格拆成词，星号为什么在命令看到之前就被换掉，PATH 怎么决定找到哪个程序，三个口怎么接成管道，退出码怎么决定下一条跑不跑。最后逐词读懂一条 AI 想在你电脑上运行的命令。六个可交互实验，页内就能敲命令。"
pubDate: 2026-12-28
tags: ["入门", "工具", "命令行", "shell"]
lab: /labs/command-line/
series: ai-mastery
order: 2.8
---

<!-- 本文由 labs-src/command-line/toy.py 从 article.src.md 生成，命令输出和图都由脚本跑出来。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

你在终端里打一行字，按回车，读它的是一个叫 **shell** 的程序。它做三件事：把这行字**拆开**成几个词；按第一个词**找到**要运行的程序；把所有的词交给这个程序，让它**跑起来**。程序跑完留下一个数字，0 表示成功。

AI 编程工具最常用的一双手也是它：模型写出一行命令，工具交给 shell 去跑，有时会先停下来问你同不同意。读得懂这一行，才知道该不该点「同意」。

## 从一行命令开始

一个小网站每做一件事，就在文件 `app.log` 里记一行。这种文件叫**日志**。今天早上它记了 6 行（示意数据）：

```
09:00 INFO app
09:01 ERROR db
09:02 INFO web
09:03 ERROR net
09:04 ERROR db
09:05 INFO web
```

每行三段，用空格隔开：时间、级别、模块。`INFO` 是普通记录，`ERROR` 是出错了。模块有四个：`app` 是主程序，`web` 是网页，`db` 是数据库，`net` 是网络。

问题：**哪个模块报错最多？** 6 行可以用眼睛数，`db` 两次，`net` 一次。换成 600 万行就数不动了。在命令行里，不管多少行都是同一句话：

```
$ grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c
   2 db
   1 net
```

以 `$` 开头的行是你打的（`$` 本身不用打），其余是电脑的回答。

现在读不懂没有关系。这一行一共 51 个字符，读完这一讲，每一个字符是给谁看的、起什么作用，你都说得出来。

## 第一步：终端和 shell 是两样东西

先把终端打开。macOS 自带一个叫「终端」的应用；Linux 也自带；Windows 装好 Git 以后会多出一个 Git Bash（下一讲会装 Git，在那之前可以先用上面的实验 01）。

窗口里其实有两样东西：

- **终端**是那个窗口。它只管两件事：把你按的键送进去，把收到的字显示出来。它不懂命令。
- **shell** 是在窗口里跑着的一个程序。它读你打的那行字，弄明白意思，再去启动别的程序。

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="终端窗口、shell 和 grep 三者的关系">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">终端：一个窗口</text><rect x="8.0" y="32.0" width="210.0" height="178.0" rx="10" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><circle cx="22" cy="46" r="4" style="fill:var(--line)"/><circle cx="36" cy="46" r="4" style="fill:var(--line)"/><circle cx="50" cy="46" r="4" style="fill:var(--line)"/><text x="20.0" y="78.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">$ </text><text x="36.9" y="78.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">grep ERROR app.log</text><text x="20.0" y="104.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">09:01 ERROR db</text><text x="20.0" y="128.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">09:03 ERROR net</text><text x="20.0" y="152.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">09:04 ERROR db</text><text x="20.0" y="176.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">$</text><rect x="352.0" y="50.0" width="118.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="411.0" y="78.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">shell</text><rect x="352.0" y="160.0" width="118.0" height="44.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="411.0" y="187.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">grep</text><line x1="222.0" y1="73.0" x2="340.0" y2="73.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M348.0 73.0 L338.9 77.1 L338.9 68.9 z" style="fill:var(--fg)"/><text x="285.0" y="62.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">① 你打的字</text><line x1="411.0" y1="96.0" x2="411.0" y2="149.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M411.0 157.0 L406.9 147.9 L415.1 147.9 z" style="fill:var(--accent)"/><text x="402.0" y="132.0" font-size="15" text-anchor="end" style="fill:var(--accent)">② 找到并启动</text><line x1="348.0" y1="183.0" x2="230.0" y2="183.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M222.0 183.0 L231.1 178.9 L231.1 187.1 z" style="fill:var(--ok)"/><text x="285.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">③ 结果</text>
</svg>
<figcaption>图 1　左边是窗口，右边是两个程序。shell 读懂你打的字，再去启动 <code>grep</code>；<code>grep</code> 的结果直接打在窗口里。</figcaption>
</figure>

shell 一直在绕同一个圈：打出一个 `$`，表示「轮到你了」；等你打一行字、按回车；照着做；等程序结束；再打出一个 `$`。

图里的 `grep` 不是 shell 的一部分。它是硬盘上另一个独立的程序，和你下载的软件没有本质区别，只是没有窗口。用「程序与进程」那一讲的话说：shell 是父进程，`grep` 是它启动的子进程。

shell 不止一种。macOS 默认的叫 zsh，大多数 Linux 和 Git Bash 用的是 bash。这一讲的写法两种都认，不同的地方会单独指出来。最先看到的不同是提示符：zsh 打出来的是 `%`，不是 `$`。真的窗口里，它前面多半还有一截，写着用户名、电脑名和当前文件夹，也是 shell 打出来的。Windows 自带的 PowerShell 是另一套写法，这里不讲。

下面的输出都是在 macOS 上用 bash 真跑出来的，只把路径里的用户名换成了 `your-name`。在 Linux 和 Git Bash 里，个别空格、报错的措辞会不一样，中文文件名排在前面还是后面也要看系统的语言设置，道理完全相同。

## 第二步：你站在哪个文件夹

电脑里的文件夹一层套一层。shell 时刻记着其中一个，叫**当前文件夹**，可以理解成「你现在站在哪」。用两条命令看清楚：`pwd` 问自己站在哪，`ls` 列出身边有什么。

```
$ pwd
/Users/your-name/work
$ ls
app.log   old   todo.txt   我的 笔记.txt
```

`old` 是一个文件夹，另外三个是文件。

`/Users/your-name/work` 这种写法叫**路径**。最前面的 `/` 是最外层，后面每个 `/` 往里走一层：`Users`，`your-name`，`work`。（Linux 上通常是 `/home/your-name/work`。）

<figure class="fig">
<svg viewBox="0 0 480 288" role="img" aria-label="文件夹一层套一层，同一个文件有绝对路径和相对路径两种写法">
<path d="M30.0 33.0 V51.0 H63.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M76.0 60.0 V78.0 H109.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M122.0 87.0 V105.0 H155.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M122.0 87.0 V132.0 H155.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M168.0 141.0 V159.0 H201.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M168.0 141.0 V186.0 H201.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M214.0 195.0 V213.0 H247.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M168.0 141.0 V240.0 H201.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M168.0 141.0 V267.0 H201.0" style="stroke:var(--line);stroke-width:1.6;fill:none"/><path d="M30.0 33.0 V51.0 H63.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M76.0 60.0 V78.0 H109.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M122.0 87.0 V132.0 H155.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M168.0 141.0 V159.0 H201.0" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M173.0 142.0 V164.0 H201.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><rect x="157.0" y="120.0" width="46.1" height="23" rx="5" style="fill:var(--accent-soft)"/><text x="24.0" y="29.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">/</text><text x="70.0" y="56.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">Users</text><text x="116.0" y="83.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">your-name</text><text x="162.0" y="110.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">photos</text><text x="162.0" y="137.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">work</text><text x="208.0" y="164.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">app.log</text><text x="208.0" y="191.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">old</text><text x="254.0" y="218.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">last.log</text><text x="208.0" y="245.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">todo.txt</text><text x="208.0" y="272.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">我的 笔记.txt</text><text x="214.0" y="137.0" font-size="15" text-anchor="start" style="fill:var(--fg)">你在这里</text><text x="212.0" y="83.0" font-size="15" text-anchor="start" style="fill:var(--muted)">也写作 ~</text><text x="212.0" y="24.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">/Users/your-name/work/app.log</text><text x="212.0" y="46.0" font-size="14" text-anchor="start" style="fill:var(--accent)">绝对路径：从最外层走过来</text><text x="300.0" y="164.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">app.log</text><text x="300.0" y="185.0" font-size="14" text-anchor="start" style="fill:var(--ok)">相对路径：从这里走</text>
</svg>
<figcaption>图 2　蓝线从最外层的 <code>/</code> 一路走到 <code>app.log</code>，绿线从你站的地方走过去。两种写法指的是同一个文件。</figcaption>
</figure>

同一个文件有两种写法：

- **绝对路径**以 `/` 开头，从最外层写起：`/Users/your-name/work/app.log`。站在哪里写，它都指同一个文件。
- **相对路径**不以 `/` 开头。电脑把它接在当前文件夹后面，再去找：`/Users/your-name/work` 加上 `/` 加上 `app.log`，得到的还是上面那一串。

相对路径短，代价是它指到哪里要看你站在哪里。用 `cd` 走进 `old`，再试两次（`cat` 的作用是把文件内容打到屏幕上）：

```
$ cd old
$ cat todo.txt
cat: todo.txt: No such file or directory
$ cat ../todo.txt
1. 查 db 为什么报错
2. 写周报
```

第一次的 `todo.txt` 接在当前文件夹后面，成了 `/Users/your-name/work/old/todo.txt`，那里没有这个文件，所以报「没有这样的文件或文件夹」。第二次多写了 `..`，意思是「上一层」，从 `old` 退回 `work`，就找到了。

有三个缩写天天见：

| 写法 | 意思 | 站在 `work` 里时，指的是 |
| --- | --- | --- |
| `.` | 当前文件夹 | `/Users/your-name/work` |
| `..` | 上一层 | `/Users/your-name` |
| `~` | 你的家目录 | `/Users/your-name` |

**家目录**是你这个用户自己的那个文件夹，桌面、文稿、下载都在它里面。`cd ~` 不管从哪里出发，都回到这里。

<details class="pause"><summary>停一下：站在 <code>old</code> 里，<code>../../photos</code> 指的是哪个文件夹？</summary>

一段一段走。

1. 出发：`/Users/your-name/work/old`
2. 第一个 `..`，退一层：`/Users/your-name/work`
3. 第二个 `..`，再退一层：`/Users/your-name`
4. `photos`，走进去：`/Users/your-name/photos`

</details>

## 第三步：一行字，按空格切成词

先用 `cd ..` 走回 `work`。后面每一步都从这里、从原来那四样东西开始；前面的例子删掉、改掉了什么，都算复原了。

现在让 shell 干活。`grep` 的作用是在文件里找一个词，把含有这个词的行打出来：

```
$ grep ERROR app.log
09:01 ERROR db
09:03 ERROR net
09:04 ERROR db
```

shell 拿到的只是 `grep ERROR app.log` 这 18 个字符。它做的第一件事是**按空格切开**：

<figure class="fig">
<svg viewBox="0 0 480 146" role="img" aria-label="一行 18 个字符按空格切成三个词">
<rect x="15.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="27.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">g</text><rect x="40.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="52.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">r</text><rect x="65.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="77.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">e</text><rect x="90.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="102.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">p</text><rect x="115.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:var(--line);stroke:var(--line);stroke-width:1.2"/><text x="127.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">␣</text><rect x="140.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="152.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">E</text><rect x="165.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="177.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">R</text><rect x="190.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="202.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">R</text><rect x="215.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="227.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">O</text><rect x="240.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="252.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">R</text><rect x="265.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:var(--line);stroke:var(--line);stroke-width:1.2"/><text x="277.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">␣</text><rect x="290.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="302.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">a</text><rect x="315.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="327.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">p</text><rect x="340.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="352.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">p</text><rect x="365.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="377.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">.</text><rect x="390.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="402.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">l</text><rect x="415.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="427.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">o</text><rect x="440.0" y="10.0" width="25.0" height="28.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="452.5" y="29.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">g</text><line x1="65.0" y1="44.0" x2="65.0" y2="66.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M65.0 74.0 L60.9 64.9 L69.1 64.9 z" style="fill:var(--accent)"/><rect x="32.7" y="80.0" width="64.5" height="34.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="65.0" y="102.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">grep</text><text x="65.0" y="136.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">0　命令名</text><line x1="202.5" y1="44.0" x2="202.5" y2="66.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M202.5 74.0 L198.4 64.9 L206.6 64.9 z" style="fill:var(--muted)"/><rect x="165.4" y="80.0" width="74.2" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="202.5" y="102.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">ERROR</text><text x="202.5" y="136.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1　参数</text><line x1="377.5" y1="44.0" x2="377.5" y2="66.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M377.5 74.0 L373.4 64.9 L381.6 64.9 z" style="fill:var(--muted)"/><rect x="330.8" y="80.0" width="93.4" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="377.5" y="102.0" font-size="16" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">app.log</text><text x="377.5" y="136.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">2　参数</text>
</svg>
<figcaption>图 3　18 个字符，在两个空格处切开，得到 3 个词。第 0 个是命令名，后面的是交给它的参数。</figcaption>
</figure>

第 0 个词是**命令名**，决定启动哪个程序。后面的叫**参数**，是交给这个程序的话。`grep` 收到这张编了号的词表，按自己的规矩理解：1 号是要找的词，从 2 号起是文件名。换一个程序，规矩可能就不同，shell 不管这些，它只负责切。

以 `-` 开头的参数习惯上叫**选项**，用来调整做法。比如 `-c`（count）让 `grep` 不打出那些行，只说有几行：

```
$ grep -c ERROR app.log
3
```

对 shell 来说，`-c` 没什么特别，只是又一个词。

### 文件名里有空格怎么办

文件夹里有个文件叫 `我的 笔记.txt`，中间有一个空格。照直写：

```
$ cat 我的 笔记.txt
cat: 我的: No such file or directory
cat: 笔记.txt: No such file or directory
```

报了两次错。shell 看到空格就切，`cat` 收到的是两个文件名，一个叫 `我的`，一个叫 `笔记.txt`，两个都不存在。

办法是加引号，告诉 shell「这里面的空格不要切」：

```
$ cat '我的 笔记.txt'
第 3 列是模块名
```

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="有没有引号，切出来的词不一样">
<text x="8.0" y="28.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">cat 我的 笔记.txt</text><line x1="184.0" y1="23.0" x2="204.0" y2="23.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M212.0 23.0 L202.9 27.1 L202.9 18.9 z" style="fill:var(--muted)"/><rect x="222.0" y="8.0" width="45.1" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="231.0" y="28.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">cat</text><text x="244.5" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="275.1" y="8.0" width="48.0" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="284.1" y="28.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">我的</text><text x="299.1" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--warn)">1</text><rect x="331.1" y="8.0" width="84.1" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="340.1" y="28.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">笔记.txt</text><text x="373.1" y="55.0" font-size="13" text-anchor="middle" style="fill:var(--warn)">2</text><text x="222.0" y="74.0" font-size="15" text-anchor="start" style="fill:var(--warn)">cat 去找两个文件</text><text x="8.0" y="120.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">cat '我的 笔记.txt'</text><line x1="184.0" y1="115.0" x2="204.0" y2="115.0" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M212.0 115.0 L202.9 119.1 L202.9 110.9 z" style="fill:var(--muted)"/><rect x="222.0" y="100.0" width="45.1" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="231.0" y="120.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">cat</text><text x="244.5" y="147.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="275.1" y="100.0" width="123.2" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="284.1" y="120.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">我的 笔记.txt</text><text x="336.7" y="147.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">1</text><text x="222.0" y="166.0" font-size="15" text-anchor="start" style="fill:var(--ok)">cat 去找一个文件</text>
</svg>
<figcaption>图 4　上：空格把文件名切成两半。下：引号里的空格不切，引号本身切完就被拿掉。</figcaption>
</figure>

引号是写给 shell 看的。切完以后 shell 就把它拿掉，`cat` 收到的词里没有引号。

引号不一定要包住整个词。开头那条命令里的 `cut -d' ' -f3`，引号只包住了 `-d` 后面的一个空格。切出来是三个词：`cut`、`-d` 加一个空格、`-f3`。第八步会用到它。

另一种写法是反斜杠：`我的\ 笔记.txt`。`\` 让紧跟在它后面的那一个字符失去特殊作用，这里就是让空格不再切词。真打字的时候两种都不用记：打出文件名的前几个字，按 `Tab` 键，shell 会替你补全，该加的 `\` 也会加上。

<details class="pause"><summary>停一下：想找含有「ERROR db」的行，直接写 <code>grep ERROR db app.log</code>，会得到什么？</summary>

shell 切成 4 个词，`grep` 收到的 1 号词是 `ERROR`，2 号和 3 号都成了文件名。它要去 `db` 和 `app.log` 两个文件里找 `ERROR`：

```
$ grep ERROR db app.log
grep: db: No such file or directory
app.log:09:01 ERROR db
app.log:09:03 ERROR net
app.log:09:04 ERROR db
```

没有叫 `db` 的文件，报错；`app.log` 里 3 行 `ERROR` 全打出来了，`net` 那行也在里面。（要找的文件不止一个时，`grep` 会在每行前面写上来自哪个文件。）

把 `ERROR db` 用引号包成一个词就对了：

```
$ grep 'ERROR db' app.log
09:01 ERROR db
09:04 ERROR db
```

</details>

<details class="pause"><summary>停一下：上一讲那条发留言的 <code>curl</code> 命令，切成几个词？</summary>

命令是这样的（正文缩短了一点）：

```
curl https://example.com/api/post \
  -H 'Content-Type: application/json' \
  -d '{"name": "小林"}'
```

行尾的 `\` 后面紧跟着换行，换行失去作用，所以三行其实是一行。连续几个空格和一个空格一样，只切一刀。切出来是 6 个词：

```
0  curl
1  https://example.com/api/post
2  -H
3  Content-Type: application/json
4  -d
5  {"name": "小林"}
```

单引号里的冒号、空格、双引号、花括号全都原样留着，一起交给 `curl`。3 号词和 5 号词里，冒号后面的空格都没有切开，靠的就是外面那对单引号。

</details>

## 第四步：星号，在命令看到之前就被换掉了

想列出所有 `.txt` 文件，不用一个个写名字：

```
$ ls *.txt
todo.txt   我的 笔记.txt
```

`*` 代表「任意多个字符」，这样的符号叫**通配符**。`*.txt` 就是「不管前面是什么，只要以 `.txt` 结尾」。

是谁把 `*.txt` 变成文件名的？不是 `ls`，是 shell：

<figure class="fig">
<svg viewBox="0 0 480 266" role="img" aria-label="shell 把星号换成对得上的文件名">
<text x="8.0" y="27.0" font-size="15" text-anchor="start" style="fill:var(--muted)">切好的词</text><rect x="96.0" y="8.0" width="36.1" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="105.0" y="28.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">ls</text><rect x="140.1" y="8.0" width="63.1" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="149.1" y="28.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">*.txt</text><line x1="171.6" y1="44.0" x2="171.6" y2="58.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M171.6 66.0 L167.6 56.9 L175.7 56.9 z" style="fill:var(--warn)"/><rect x="96.0" y="70.0" width="250.0" height="112.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="8.0" y="90.0" font-size="15" text-anchor="start" style="fill:var(--muted)">shell 去看</text><text x="8.0" y="110.0" font-size="15" text-anchor="start" style="fill:var(--muted)">当前文件夹</text><text x="110.0" y="92.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">app.log</text><text x="262.0" y="92.0" font-size="14" text-anchor="start" style="fill:var(--muted)">对不上</text><text x="110.0" y="117.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">old</text><text x="262.0" y="117.0" font-size="14" text-anchor="start" style="fill:var(--muted)">对不上</text><text x="110.0" y="142.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">todo.txt</text><text x="262.0" y="142.0" font-size="14" text-anchor="start" style="fill:var(--ok)">对得上</text><text x="110.0" y="167.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">我的 笔记.txt</text><text x="262.0" y="167.0" font-size="14" text-anchor="start" style="fill:var(--ok)">对得上</text><line x1="171.6" y1="186.0" x2="171.6" y2="200.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M171.6 208.0 L167.6 198.9 L175.7 198.9 z" style="fill:var(--ok)"/><text x="8.0" y="232.0" font-size="15" text-anchor="start" style="fill:var(--muted)">ls 收到的</text><rect x="96.0" y="212.0" width="36.1" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="105.0" y="232.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">ls</text><text x="114.0" y="259.0" font-size="13" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="140.1" y="212.0" width="90.2" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="149.1" y="232.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">todo.txt</text><text x="185.2" y="259.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">1</text><rect x="238.3" y="212.0" width="123.2" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="247.3" y="232.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">我的 笔记.txt</text><text x="299.9" y="259.0" font-size="13" text-anchor="middle" style="fill:var(--ok)">2</text>
</svg>
<figcaption>图 5　<code>*.txt</code> 在 <code>ls</code> 启动之前就被换成了两个文件名。<code>ls</code> 从头到尾没见过星号。</figcaption>
</figure>

切好词以后，shell 发现 1 号词里有一个没被引号包住的 `*`。它把当前文件夹里的名字挨个拿来比，对得上的留下，放进词表，顶替原来那个词。做完这些，才启动 `ls`。

可以验证。`echo` 是最老实的命令，收到什么参数就原样打出什么，中间隔一个空格：

```
$ echo *.txt
todo.txt 我的 笔记.txt
$ echo '*.txt'
*.txt
```

第一次，`echo` 收到的是两个文件名。第二次加了引号，shell 不动它，`echo` 才收到真正的星号。所以拿不准一个星号会换成什么，就先把命令名改成 `echo` 跑一遍，只看不做。

还有四个小规矩：

- 切词在前，换星号在后，换完不再切。所以换进去的 `我的 笔记.txt` 虽然带空格，仍然是一个词。
- `*` 不包括以 `.` 开头的名字。这类文件叫隐藏文件，`ls` 平时也不列，`ls -a` 才列。
- 一个都对不上时，bash 把 `*.txt` 原样交给命令；zsh 直接报 `no matches found`，命令不会启动。
- `?` 也是通配符，代表恰好一个字符。上一讲说过，网址里的参数从 `?` 开始，所以把带参数的网址写进命令时，要用引号包起来。

<details class="pause"><summary>停一下：<code>rm</code> 是删除文件的命令。想删掉所有 <code>.txt</code>，手一抖打成了 <code>rm * .txt</code>，多了一个空格，会怎样？</summary>

多出来的空格把 `*.txt` 切成了两个词：`*` 和 `.txt`。

单独一个 `*` 对得上文件夹里所有的名字，于是 `rm` 收到的词是：`rm`、`app.log`、`old`、`todo.txt`、`我的 笔记.txt`、`.txt`。它照单全删：

```
$ rm * .txt
rm: old: is a directory
rm: .txt: No such file or directory
$ ls
old
```

`old` 是文件夹，`rm` 默认不删文件夹，报了一句，留了下来；没有叫 `.txt` 的文件，又报了一句。三个文件都没了，日志也在里面。屏幕上的两句报错说的恰好是**没删成**的那两个，删成的一句都不提。

（macOS 的 zsh 在你亲手敲 `rm *` 时会多问一句「真的要全删吗」。bash 不问。）

</details>

## 第五步：去哪里找 grep

词切好了，该换的也换了，第 0 个词是 `grep`。shell 要找到一个叫这个名字的程序文件。硬盘上的文件太多，它不会全翻一遍，只去几个指定的文件夹里找。这份名单叫 **PATH**：

```
$ echo $PATH
/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
```

名单里的文件夹用冒号隔开，这里有 5 个（你的电脑上一般更长）。`$PATH` 的意思是「把 PATH 的内容换到这里」，下一步细讲。

shell 从左到右一个个问：这里面有没有叫 `grep` 的？

<figure class="fig">
<svg viewBox="0 0 480 228" role="img" aria-label="shell 按 PATH 的顺序逐个文件夹找命令">
<text x="8.0" y="16.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">grep</text><text x="56.5" y="16.0" font-size="15" text-anchor="start" style="fill:var(--muted)">在不在这里面？</text><rect x="8.0" y="30.0" width="130.0" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="14.0" y="51.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/usr/local/bin</text><text x="73.0" y="82.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">没有</text><rect x="148.0" y="30.0" width="79.4" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="154.0" y="51.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">/usr/bin</text><text x="187.7" y="82.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">有</text><rect x="237.4" y="30.0" width="45.7" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4"/><text x="243.4" y="51.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/bin</text><text x="260.3" y="82.0" font-size="15" text-anchor="middle" style="fill:var(--line)"></text><rect x="293.1" y="30.0" width="87.9" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4"/><text x="299.1" y="51.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/usr/sbin</text><text x="337.1" y="82.0" font-size="15" text-anchor="middle" style="fill:var(--line)"></text><rect x="391.0" y="30.0" width="54.1" height="32.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4"/><text x="397.0" y="51.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/sbin</text><text x="418.0" y="82.0" font-size="15" text-anchor="middle" style="fill:var(--line)"></text><text x="212.0" y="82.0" font-size="15" text-anchor="start" style="fill:var(--ok)">停，后面不用看</text><text x="8.0" y="122.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">gerp</text><text x="56.5" y="122.0" font-size="15" text-anchor="start" style="fill:var(--muted)">在不在这里面？</text><rect x="8.0" y="136.0" width="130.0" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="14.0" y="157.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/usr/local/bin</text><text x="73.0" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">没有</text><rect x="148.0" y="136.0" width="79.4" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="154.0" y="157.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/usr/bin</text><text x="187.7" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">没有</text><rect x="237.4" y="136.0" width="45.7" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="243.4" y="157.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/bin</text><text x="260.3" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">没有</text><rect x="293.1" y="136.0" width="87.9" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="299.1" y="157.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/usr/sbin</text><text x="337.1" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">没有</text><rect x="391.0" y="136.0" width="54.1" height="32.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="397.0" y="157.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/sbin</text><text x="418.0" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">没有</text><text x="8.0" y="218.0" font-size="15" text-anchor="start" style="fill:var(--warn)">找完了都没有：</text><text x="116.0" y="218.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">command not found</text>
</svg>
<figcaption>图 6　从左到右逐个文件夹问。<code>grep</code> 在第 2 个里找到就停；打错成 <code>gerp</code>，问完 5 个都没有。</figcaption>
</figure>

第 1 个文件夹 `/usr/local/bin` 里没有；第 2 个 `/usr/bin` 里有，停下，运行 `/usr/bin/grep`。用 `which` 可以问出它停在哪里：

```
$ which grep
/usr/bin/grep
```

把 `grep` 打成 `gerp`，5 个文件夹都问完了，一个都没有：

```
$ gerp ERROR app.log
bash: gerp: command not found
```

（zsh 的词序不同，写成 `zsh: command not found: gerp`，意思一样。）

这是新手最常见的报错。它的意思很窄：**名单里的那几个文件夹，都没有叫这个名字的程序**。所以原因也只有三种：名字打错了；没装；装了，但装在名单以外的文件夹里。

第三种很容易让人发懵。比如 Claude Code 的安装程序把 `claude` 放在 `~/.local/bin` 里，如果 PATH 里没有这一项，明明刚装好，一打 `claude` 却是 command not found。官方给新手的安装说明里，排在第一条的故障就是它。办法是把这个文件夹加进名单，下一步就讲怎么加。

### 同名的程序，左边的赢

假设你自己装了一个新的 Python，放在 `/usr/local/bin`，系统自带的旧版在 `/usr/bin`，两个都叫 `python3`。用到哪一个，只看哪个文件夹排在前面：

<figure class="fig">
<svg viewBox="0 0 480 184" role="img" aria-label="两个文件夹里都有 python3，排在左边的那个被用到">
<rect x="8.0" y="8.0" width="140.0" height="76.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="78.0" y="73.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">有，就用它</text><text x="78.0" y="30.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">/usr/local/bin</text><text x="78.0" y="52.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">python3</text><rect x="160.0" y="8.0" width="140.0" height="76.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4"/><text x="230.0" y="73.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">不用问了</text><text x="230.0" y="30.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/usr/bin</text><text x="230.0" y="52.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">python3</text><line x1="308.0" y1="46.0" x2="328.0" y2="46.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M336.0 46.0 L326.9 50.1 L326.9 41.9 z" style="fill:var(--ok)"/><text x="344.0" y="51.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">用到 3.13 版</text><rect x="8.0" y="100.0" width="140.0" height="76.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="78.0" y="165.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">有，就用它</text><text x="78.0" y="122.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">/usr/bin</text><text x="78.0" y="144.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">python3</text><rect x="160.0" y="100.0" width="140.0" height="76.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4"/><text x="230.0" y="165.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">不用问了</text><text x="230.0" y="122.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">/usr/local/bin</text><text x="230.0" y="144.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">python3</text><line x1="308.0" y1="138.0" x2="328.0" y2="138.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M336.0 138.0 L326.9 142.1 L326.9 133.9 z" style="fill:var(--ok)"/><text x="344.0" y="143.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">用到 3.9 版</text>
</svg>
<figcaption>图 7　文件一个没动，只是把两个文件夹的先后换了一下，同样打 <code>python3</code>，跑起来的就不是同一个（版本号是示意）。</figcaption>
</figure>

「明明升级了，版本号却没变」多半就是这个原因，运行 `which python3` 一问就知道。

### 两个例外

- 第 0 个词里带 `/` 的，不查名单，直接当成路径。`./run.sh` 的意思是「就运行当前文件夹里的 `run.sh`」。当前文件夹不在名单里，所以前面的 `./` 不能省。
- 有几个命令 shell 自己动手，不去找程序文件，叫**内建命令**。`cd` 就是，用 `type` 可以问出来：

```
$ type cd
cd is a shell builtin
```

`cd` 只能这样做。每个进程各自记着自己的当前文件夹，如果 `cd` 是另一个程序，它走来走去，挪动的只是它自己，它一结束，shell 还站在原地。

## 第六步：环境变量，启动时交过去的一张表

PATH 到底是什么？它是一个**环境变量**。shell 手里有一张小表，每一行是「名字=值」，PATH 是其中一行，家目录 `HOME` 是另一行。

在命令里写 `$名字`，shell 会在启动程序之前把它换成值。这和星号一样，命令看不到 `$`：

```
$ echo $HOME
/Users/your-name
$ echo "家在 $HOME"
家在 /Users/your-name
$ echo '家在 $HOME'
家在 $HOME
```

后两条说明了两种引号的差别。它们都能挡住空格和星号；但是**双引号里的 `$` 照样换，单引号里的什么都不换**。

往表里加一行，用 `export`（等号两边不能有空格，一有空格就被切开了）：

```
$ export API_KEY=demo-123
$ printenv API_KEY
demo-123
```

`printenv` 是一个独立的程序，它打印的是自己手里那张表。它能打出 `demo-123`，说明表真的交到了它手里。（如果当初没写 `export`，只写 `API_KEY=demo-123`，这一行就只有 shell 自己知道，不会交给别的程序，`printenv` 什么都打不出来。）

<figure class="fig">
<svg viewBox="0 0 480 168" role="img" aria-label="shell 启动程序时把环境变量表抄一份给它">
<rect x="2.0" y="34.0" width="202.0" height="100.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="103.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">shell</text><text x="12.0" y="62.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">HOME=/Users/your-name</text><text x="12.0" y="90.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">PATH=/usr/local/bin:…</text><text x="12.0" y="118.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">API_KEY=demo-123</text><rect x="276.0" y="34.0" width="202.0" height="100.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="377.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">printenv</text><text x="286.0" y="62.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">HOME=/Users/your-name</text><text x="286.0" y="90.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">PATH=/usr/local/bin:…</text><text x="286.0" y="118.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">API_KEY=demo-123</text><line x1="208.0" y1="84.0" x2="264.0" y2="84.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M272.0 84.0 L262.9 88.1 L262.9 79.9 z" style="fill:var(--fg)"/><text x="240.0" y="74.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">抄一份</text><text x="105.0" y="158.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">关掉窗口，这张表就没了</text><text x="375.0" y="158.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">改这一份，左边不变</text>
</svg>
<figcaption>图 8　shell 启动程序时，把整张表抄一份交过去。橙色那行是刚才 <code>export</code> 加进去的。</figcaption>
</figure>

shell 每启动一个程序，除了词表，还把这张表**抄一份**给它。「抄一份」带来两个结果：

- 程序改自己那一份，改不到 shell 的。
- 关掉窗口，这个 shell 结束，表也就没了。新开的窗口里是另一个 shell，它有自己的一张表。

所以想让一行长期有效，要写进 shell 每次启动时都会读的文件：zsh 是 `~/.zshrc`，Linux 上的 bash 是 `~/.bashrc`。上一步那个找不到 `claude` 的问题，就是在这个文件里加一行：

```
export PATH="$HOME/.local/bin:$PATH"
```

从右往左读：`$PATH` 换成原来的名单；前面加一个冒号，再加上 `/Users/your-name/.local/bin`；拼好的一长串，重新存进 PATH。新的文件夹排在最左边，所以最先被问到。改完要**开一个新窗口**才生效，因为旧窗口里的 shell 早就读过那个文件了。

### 为什么总写成 `"$名字"`

上面那一行里，`$HOME` 和 `$PATH` 外面套着一对双引号，AI 写的命令里也到处是这样的写法。原因是：不加引号的 `$名字`，bash 换成值以后，会把换出来的字**再按空格切一次**。这一点和星号不同。

```
$ export NOTE='我的 笔记.txt'
$ cat $NOTE
cat: 我的: No such file or directory
cat: 笔记.txt: No such file or directory
$ cat "$NOTE"
第 3 列是模块名
```

`NOTE` 的值里有一个空格。第二条没加引号，又被切成了两个词，和第三步那个毛病一模一样；第三条加了引号，才是一个词。（zsh 换完不再切，两种写法结果相同。但很多脚本是交给 bash 跑的，所以习惯上一律加上。）

### API 密钥为什么常放在这里

上一讲说过，拿着密钥的人就能冒充你。直接写进代码，代码发给谁，密钥就跟着给了谁。放在环境变量里，代码里只写「去表里读 `API_KEY` 这一行」，代码随便给人看，密钥只在你这台电脑上。很多 AI 的程序都这样约定，比如 Anthropic 的程序库会自己去读一个叫 `ANTHROPIC_API_KEY` 的环境变量。

也要知道它不是保险箱：从这个 shell 启动的**每一个**程序都会拿到一份，包括 AI 工具；除非工具特意把它去掉，AI 替你跑的每条命令也都拿得到。

最后认识一种写法。把「名字=值」写在命令名前面，只对这一条命令有效：

```
$ API_KEY=demo-456 printenv API_KEY
demo-456
$ printenv API_KEY
demo-123
```

第二条又变回了 `demo-123`，因为 shell 自己那张表没有动过。AI 写的命令里常有这样的开头，读的时候跳过它，后面第一个不带等号的词才是命令名。

<details class="pause"><summary>停一下：你开着两个终端窗口，在左边那个里 <code>export</code> 了 API_KEY，到右边那个里运行 <code>printenv API_KEY</code>，会打印什么？</summary>

什么都不打印。两个窗口里是两个 shell，各有各的表。左边加的一行，右边不知道。

想两边都有，要写进 `~/.zshrc`（或 `~/.bashrc`），再各开一个新窗口。

</details>

## 第七步：一个程序有三个口

「程序与进程」那一讲留了一个问题：父进程和子进程递文字，具体从哪个口进、哪个口出？

每个程序一启动，就有三个现成的口，编号 0、1、2：

<figure class="fig">
<svg viewBox="0 0 480 162" role="img" aria-label="一个程序有三个口：标准输入、标准输出、标准错误">
<rect x="176.0" y="30.0" width="112.0" height="120.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="232.0" y="95.0" font-size="18" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">cat</text><rect x="8.0" y="72.0" width="66.0" height="36.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="41.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">键盘</text><line x1="78.0" y1="90.0" x2="164.0" y2="90.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M172.0 90.0 L162.9 94.1 L162.9 85.9 z" style="fill:var(--fg)"/><text x="124.0" y="80.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0 标准输入</text><line x1="292.0" y1="52.0" x2="384.0" y2="52.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M392.0 52.0 L382.9 56.1 L382.9 47.9 z" style="fill:var(--ok)"/><text x="340.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">1 标准输出</text><line x1="292.0" y1="128.0" x2="384.0" y2="128.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M392.0 128.0 L382.9 132.1 L382.9 123.9 z" style="fill:var(--warn)"/><text x="340.0" y="118.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">2 标准错误</text><rect x="396.0" y="32.0" width="76.0" height="116.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="434.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">屏幕</text>
</svg>
<figcaption>图 9　每个程序都有三个口。平时 1 号和 2 号都接在屏幕上，所以看不出是两个口。</figcaption>
</figure>

- **0 号，标准输入**：从这里读字进来，平时接着键盘。
- **1 号，标准输出**：正经的结果从这里出去，平时接着屏幕。
- **2 号，标准错误**：报错和提示从这里出去，平时也接着屏幕。

1 号和 2 号都接在屏幕上，混在一起，平时看不出是两个口。让 `cat` 读两个文件，一个存在，一个不存在，两个口就都有字出来：

```
$ cat todo.txt missing.txt
1. 查 db 为什么报错
2. 写周报
cat: missing.txt: No such file or directory
```

前两行走的是 1 号口，最后一行走的是 2 号口。现在用 `>` 把 1 号口改接到一个文件：

```
$ cat todo.txt missing.txt > out.txt
cat: missing.txt: No such file or directory
$ cat out.txt
1. 查 db 为什么报错
2. 写周报
```

<figure class="fig">
<svg viewBox="0 0 480 162" role="img" aria-label="大于号把标准输出改接到文件">
<rect x="176.0" y="30.0" width="112.0" height="120.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="232.0" y="95.0" font-size="18" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">cat</text><rect x="8.0" y="72.0" width="66.0" height="36.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="41.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">键盘</text><line x1="78.0" y1="90.0" x2="164.0" y2="90.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M172.0 90.0 L162.9 94.1 L162.9 85.9 z" style="fill:var(--fg)"/><text x="124.0" y="80.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0 标准输入</text><line x1="292.0" y1="52.0" x2="384.0" y2="52.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M392.0 52.0 L382.9 56.1 L382.9 47.9 z" style="fill:var(--ok)"/><text x="340.0" y="42.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">1 标准输出</text><line x1="292.0" y1="128.0" x2="384.0" y2="128.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M392.0 128.0 L382.9 132.1 L382.9 123.9 z" style="fill:var(--warn)"/><text x="340.0" y="118.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">2 标准错误</text><rect x="396.0" y="32.0" width="76.0" height="40.0" rx="3" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="434.0" y="57.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">out.txt</text><rect x="396.0" y="108.0" width="76.0" height="40.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="434.0" y="133.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">屏幕</text>
</svg>
<figcaption>图 10　加上 <code>&gt; out.txt</code>：只有绿色的 1 号口被改接到文件，橙色的 2 号口还接在屏幕上。</figcaption>
</figure>

内容进了 `out.txt`，报错还留在屏幕上。这就看出是两个口了：`>` 只挪 1 号，2 号没动。

要挪 2 号口，写 `2>`：

```
$ cat todo.txt missing.txt > out.txt 2> err.txt
$ cat err.txt
cat: missing.txt: No such file or directory
```

第一条命令什么都没打出来，两个口都接到文件里去了。

为什么要分成两个？因为结果经常要存起来，或者交给别的程序接着处理，混进一句报错就乱了。分开以后，结果干干净净，报错还能被人看见。

注意 `> out.txt` **不是参数**。shell 切词的时候把 `>` 和它后面的词收走，自己留着用。`cat` 收到的只有 `cat`、`todo.txt`、`missing.txt` 三个词，它根本不知道自己写出去的字进了文件。（用引号包起来的 `'>'` 就没有这个作用了，只是一个普通字符。）

还有几种相近的写法：

| 写法 | 做什么 |
| --- | --- |
| `> 文件` | 1 号口接到文件，**先把文件清空** |
| `>> 文件` | 1 号口接到文件末尾，原来的内容留着 |
| `2> 文件` | 2 号口接到文件，同样先清空 |
| `2>&1` | 2 号口接到 1 号口此刻接着的地方 |
| `< 文件` | 0 号口改成从文件读 |

AI 跑命令时常在末尾写 `> out.txt 2>&1`。从左往右读：1 号口接到 `out.txt`；2 号口也接到 1 号口去的地方，还是 `out.txt`。结果和报错就都进了同一个文件。

## 第八步：管道，把一个程序的出口接到下一个的入口

`>` 是把 1 号口接到文件。`|` 更进一步：把左边程序的 1 号口，接到右边程序的 0 号口。这叫**管道**。它也是 shell 收走的符号：shell 先在每个 `|` 处把一行分成几条命令，每条再各自切词、各自去找程序。

现在可以回到开头那条命令，一站一站看：

```
grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c
```

**第一站**是 `grep ERROR app.log`，留下含 `ERROR` 的行。6 行进，3 行出。

**第二站**是 `cut -d' ' -f3`，`cut` 是「剪」。`-d' '` 说每行用空格隔成几段（delimiter，分隔符），`-f3` 说只要第 3 段（field，字段）。它后面没有写文件名，很多命令在这种时候就从 0 号口读，而 0 号口正接着 `grep`。3 行进，3 行出，每行只剩一个词。

<figure class="fig">
<svg viewBox="0 0 480 183" role="img" aria-label="grep 留下三行，cut 留下第三列">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">6 行</text><text x="222.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">3 行</text><text x="434.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">3 行</text><text x="8.0" y="46.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">09:00 INFO app</text><text x="8.0" y="71.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">09:01 ERROR db</text><text x="8.0" y="96.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">09:02 INFO web</text><text x="8.0" y="121.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">09:03 ERROR net</text><text x="8.0" y="146.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">09:04 ERROR db</text><text x="8.0" y="171.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">09:05 INFO web</text><text x="222.0" y="83.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">09:01 ERROR </text><text x="323.1" y="83.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><text x="434.0" y="83.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><text x="222.0" y="108.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">09:03 ERROR </text><text x="323.1" y="108.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">net</text><text x="434.0" y="108.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">net</text><text x="222.0" y="133.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">09:04 ERROR </text><text x="323.1" y="133.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><text x="434.0" y="133.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><line x1="144.0" y1="103.5" x2="206.0" y2="103.5" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M214.0 103.5 L204.9 107.6 L204.9 99.4 z" style="fill:var(--accent)"/><text x="179.0" y="75.5" font-size="14" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">grep</text><text x="179.0" y="92.5" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">ERROR</text><line x1="356.0" y1="103.5" x2="418.0" y2="103.5" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M426.0 103.5 L416.9 107.6 L416.9 99.4 z" style="fill:var(--accent)"/><text x="391.0" y="75.5" font-size="14" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">cut</text><text x="391.0" y="92.5" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">-f3</text>
</svg>
<figcaption>图 11　前两站。绿色是留下来往右走的内容：<code>grep</code> 留下 3 行，<code>cut</code> 只留每行的第 3 段。</figcaption>
</figure>

**第三站** `sort` 按字母顺序排，**第四站** `uniq -c` 把**挨在一起**的相同行并成一行，`-c` 让它在前面写上并了几行：

<figure class="fig">
<svg viewBox="0 0 480 112" role="img" aria-label="sort 让相同的行挨在一起，uniq 把它们并成一行">
<text x="20.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">3 行</text><text x="20.0" y="48.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><text x="20.0" y="73.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">net</text><text x="20.0" y="98.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><line x1="84.0" y1="68.0" x2="156.0" y2="68.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M164.0 68.0 L154.9 72.1 L154.9 63.9 z" style="fill:var(--accent)"/><text x="124.0" y="56.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">sort</text><text x="184.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">3 行</text><text x="184.0" y="48.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><text x="184.0" y="73.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><text x="184.0" y="98.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">net</text><line x1="256.0" y1="68.0" x2="338.0" y2="68.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M346.0 68.0 L336.9 72.1 L336.9 63.9 z" style="fill:var(--accent)"/><text x="301.0" y="56.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">uniq -c</text><text x="372.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">2 行</text><text x="372.0" y="48.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">2 db</text><text x="372.0" y="73.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">1 net</text><path d="M218 37 h8 v38 h-8" style="stroke:var(--ok);stroke-width:2;fill:none"/>
</svg>
<figcaption>图 12　后两站。<code>sort</code> 让两个 <code>db</code> 挨在一起，<code>uniq -c</code> 才能把它们并成一行，写上 2。</figcaption>
</figure>

3 行变成 2 行，答案出来了：`db` 2 次，`net` 1 次。`sort` 和 `uniq` 都没有文件名，都是从 0 号口读的。

### 为什么中间要有 sort

`uniq` 很省事，它读到一行，只和**上一行**比，不会记住更早的。去掉 `sort` 试试：

```
$ grep ERROR app.log | cut -d' ' -f3 | uniq -c
   1 db
   1 net
   1 db
```

<figure class="fig">
<svg viewBox="0 0 480 112" role="img" aria-label="不排序时两个 db 不相邻，uniq 并不起来">
<text x="20.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">3 行</text><text x="20.0" y="48.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><text x="20.0" y="73.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">net</text><text x="20.0" y="98.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">db</text><line x1="256.0" y1="68.0" x2="338.0" y2="68.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M346.0 68.0 L336.9 72.1 L336.9 63.9 z" style="fill:var(--accent)"/><text x="301.0" y="56.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">uniq -c</text><text x="372.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">3 行</text><text x="372.0" y="48.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">1 db</text><text x="372.0" y="73.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">1 net</text><text x="372.0" y="98.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">1 db</text><path d="M64 42 h10 v24 h-10" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="84.0" y="59.0" font-size="14" text-anchor="start" style="fill:var(--muted)">不一样，不并</text><path d="M64 67 h10 v24 h-10" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><text x="84.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--muted)">不一样，不并</text>
</svg>
<figcaption>图 13　去掉 <code>sort</code>：<code>uniq</code> 只和上一行比，两个 <code>db</code> 中间隔着 <code>net</code>，结果 <code>db</code> 出现了两次。</figcaption>
</figure>

`db` 被拆成了两行。先排序，相同的才会挨在一起，这就是 `sort` 站在那里的原因。

这几个程序，每个只会一件小事，谁都不知道「统计报错」是什么。换掉一两站，就能回答别的问题。比如只想知道一共几行报错，把后三站换成数行数的 `wc -l`（word count，`-l` 表示数行）：

```
$ grep ERROR app.log | wc -l
       3
```

再比如，把 `ERROR` 换成 `INFO`，数一数普通记录：

```
$ grep INFO app.log | cut -d' ' -f3 | sort | uniq -c
   1 app
   2 web
$ grep INFO app.log | cut -d' ' -f3 | sort | uniq -c | sort -rn
   2 web
   1 app
```

第一条的结果里，`web` 有 2 次，却排在 `app` 后面：`uniq` 不管次数，行的先后还是 `sort` 按名字排出来的那个。开头那条命令里 `db` 在第一行，只是因为 d 排在 n 前面。模块一多，就像第二条那样在末尾再接一站 `sort -rn`，按每行开头的数字从大到小排（`-n` 按数字比，`-r` 倒过来），次数最多的就在第一行。

还有两点：

- 报错不进管道，因为 `|` 只接 1 号口。中间哪一站出了错，那句话会直接出现在屏幕上。
- 管道里的程序是同时跑着的，左边写出一点，右边就能读一点。几个 GB 的日志，`grep` 也不用先整个读进内存。（`sort` 例外，它得等最后一行到了才知道谁排第一。）

<details class="pause"><summary>停一下：想知道 <code>INFO</code> 和 <code>ERROR</code> 各有几行，命令怎么改？</summary>

级别是每行的第 2 段，而且这次不用先挑行，所以去掉 `grep`，把 `-f3` 改成 `-f2`，文件名直接写给 `cut`：

```
$ cut -d' ' -f2 app.log | sort | uniq -c
   3 ERROR
   3 INFO
```

`sort` 还是不能少，因为日志里两种级别是交错的。

</details>

## 第九步：退出码，程序留下的最后一个数

程序结束时会留下一个数字，就是「程序与进程」那一讲见过的**退出码**：**0 是成功，别的都是没成功。** 它不会显示在屏幕上，用 `$?` 可以看上一条命令的：

```
$ grep ERROR app.log > out.txt
$ echo $?
0
$ grep FATAL app.log
$ echo $?
1
$ gerp ERROR app.log
bash: gerp: command not found
$ echo $?
127
```

（第一条把结果存进文件，只是免得占屏幕。第三条在找 `FATAL`，「致命错误」，日志里没有，所以什么都没打出来。）

三个数各有来历。`grep` 找到了，留下 0；一行都没找到，留下 1；`gerp` 连程序都没找到，这个 127 是 shell 替它写的，专指「找不到这个命令」。非 0 的数具体代表什么，由每个程序自己定，读的时候先分「0」和「不是 0」就够了。

屏幕上的字是给人看的，退出码是给程序看的。它有两个用处。

### 用处一：决定下一条跑不跑

一行里可以写好几条命令，中间用不同的符号连：

| 写法 | 什么时候跑 B |
| --- | --- |
| `A && B` | A 的退出码是 0 才跑 |
| `A \|\| B` | A 的退出码不是 0 才跑 |
| `A ; B` | 不管 A 怎样，都跑 |

```
$ grep FATAL app.log || echo 没有致命错误
没有致命错误
```

`grep` 没找到，退出码 1，`||` 右边的 `echo` 就跑了。

### 用处二：AI 靠它知道测试过没过

AI 改完代码，会跑一条测试命令。工具把命令打出来的字和退出码一起交回给模型：0 就是通过了，不是 0 就是还没改好，接着改。

这里有个坑。管道里每个程序都有自己的退出码，整条命令只报**最后一个**的：

<figure class="fig">
<svg viewBox="0 0 480 126" role="img" aria-label="管道的退出码是最后一个程序的退出码">
<rect x="8.0" y="10.0" width="184.5" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="100.3" y="34.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">grep FATAL app.log</text><rect x="204.5" y="16.0" width="22.4" height="26" rx="13" style="fill:var(--line)"/><text x="215.8" y="34.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">|</text><rect x="239.0" y="10.0" width="67.2" height="38.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="272.5" y="34.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">wc -l</text><line x1="100.3" y1="52.0" x2="100.3" y2="70.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M100.3 78.0 L96.2 68.9 L104.3 68.9 z" style="fill:var(--warn)"/><text x="100.3" y="98.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">退出码 1</text><text x="100.3" y="118.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">（没找到）</text><line x1="272.5" y1="52.0" x2="272.5" y2="70.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M272.5 78.0 L268.5 68.9 L276.6 68.9 z" style="fill:var(--ok)"/><text x="272.5" y="98.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">退出码 0</text><line x1="312.5" y1="93.0" x2="364.0" y2="93.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M372.0 93.0 L362.9 97.1 L362.9 88.9 z" style="fill:var(--ok)"/><text x="380.0" y="98.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">整条命令 0</text>
</svg>
<figcaption>图 14　管道里每个程序都有自己的退出码，整条命令只报最后一个。前面那个 1 被丢掉了。</figcaption>
</figure>

```
$ grep FATAL app.log | wc -l
       0
$ echo $?
0
```

所以看到 AI 写 `测试命令 | tail -n 5`（只看输出的最后 5 行）要留神：留下来的是 `tail` 的退出码。测试失败了，它照样是 0。这时要看打出来的字，不能只看「成功」两个字。

## 第十步：三类动手前要看懂的命令

大多数命令只是读一读、打几行字，跑错了也没有损失。有三类不一样。

### 一、删除

`rm`（remove）删掉的东西不进废纸篓，直接没有了。它有两个常一起出现的选项：`-r` 连文件夹和里面的一切一起删，`-f` 不提问、找不到也不吭声。合起来写成 `rm -rf`。

`rm -rf` 本身很常用，清理临时文件都靠它。危险在于**后面那个路径，换完之后指到哪里**：

- `rm -rf old` 删掉 `old` 这一个文件夹。
- `rm -rf ~/` 里的 `~` 换成 `/Users/your-name`，整个家目录都没了。
- `rm -rf "$TMP_DIR"/*`，如果 TMP_DIR 没有设过，`$TMP_DIR` 换成空的，剩下 `/*`：从最外层开始，每一个文件夹。

最后一种真的发生过。2015 年 1 月，有人在 Linux 版 Steam（一个游戏平台）的问题区报告：他把 Steam 的文件夹挪到另一块硬盘，再打开 Steam，他名下的文件全没了，连接在电脑上的备份硬盘也没剩下。大家在启动脚本里找到了这一行：

```
rm -rf "$STEAMROOT/"*
```

写的人知道这一行危险，在它上面注了一句「Scary!」（吓人），却没有检查 `STEAMROOT` 是不是空的。讨论里的分析是：它在某些情况下会变成空的，这一行就等于 `rm -rf /*`。

<details class="pause"><summary>停一下：AI 想清空 <code>build</code> 文件夹，可以写 <code>cd build ; rm -rf *</code>，也可以写 <code>cd build && rm -rf *</code>。如果根本没有 <code>build</code> 这个文件夹，两种写法各会怎样？</summary>

`cd build` 会失败，你还站在 `work` 里。差别在下一步。

用分号：不管成败都往下走。`rm -rf *` 在 `work` 里跑了，`*` 换成 `work` 里的每一个名字，全删：

```
$ cd build ; rm -rf *
bash: cd: build: No such file or directory
$ ls
```

最后的 `ls` 什么都没打出来，文件夹空了。

用 `&&`：`cd` 的退出码不是 0，到此为止，`rm` 没有跑：

```
$ cd build && rm -rf *
bash: cd: build: No such file or directory
$ ls
app.log   old   todo.txt   我的 笔记.txt
```

</details>

### 二、覆盖

`>` 会先把文件清空，而且是在程序**启动之前**。想给日志排个序，存回原来的文件：

```
$ wc -c app.log
      91 app.log
$ sort app.log > app.log
$ wc -c app.log
       0 app.log
```

（`wc -c` 数的是字节，一个英文字母或数字是 1 个字节，写作 1 B。）一句报错都没有，91 B 的日志成了 0 B。

<figure class="fig">
<svg viewBox="0 0 480 160" role="img" aria-label="大于号先把文件清空，sort 启动时已经没有内容可读">
<text x="74.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">① 还没按回车</text><rect x="8.0" y="34.0" width="132.0" height="92.0" rx="4" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="74.0" y="60.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">app.log</text><text x="74.0" y="86.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">6 行</text><text x="74.0" y="110.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">91 B</text><line x1="144.0" y1="80.0" x2="162.0" y2="80.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M170.0 80.0 L160.9 84.1 L160.9 75.9 z" style="fill:var(--muted)"/><text x="240.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">② shell 接好口</text><rect x="174.0" y="34.0" width="132.0" height="92.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="240.0" y="60.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">app.log</text><text x="240.0" y="86.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0 行</text><text x="240.0" y="110.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0 B</text><line x1="310.0" y1="80.0" x2="328.0" y2="80.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M336.0 80.0 L326.9 84.1 L326.9 75.9 z" style="fill:var(--muted)"/><text x="406.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">③ sort 启动</text><rect x="340.0" y="34.0" width="132.0" height="92.0" rx="4" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="406.0" y="60.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">app.log</text><text x="406.0" y="86.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0 行</text><text x="406.0" y="110.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0 B</text><text x="240.0" y="150.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">文件先被清空</text><text x="406.0" y="150.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">读到空文件，写出空</text>
</svg>
<figcaption>图 15　<code>sort app.log &gt; app.log</code> 的三个时刻。第 ② 步发生在 <code>sort</code> 启动之前，91 B 已经没了。</figcaption>
</figure>

等 `sort` 启动、打开 `app.log`，里面已经空了。它把 0 行排好序，写出 0 行。正确的写法是换一个文件名：`sort app.log > sorted.txt`。

连命令名打错了也照样清空，因为接口在找程序之前就接好了。第四步说过，拿不准时可以把命令名换成 `echo` 看一眼，这个办法也管不了 `>`：`echo` 还没开始干活，`>` 后面的文件已经空了。

会盖掉文件的不止 `>`。`cp`（复制）和 `mv`（移动、改名）遇到同名的文件，默认也直接盖掉，不问一句。

被盖掉、删掉的东西还能不能找回来？如果提前交给 Git 存过，就能。这正是下一讲要讲的。

### 三、把网上的东西直接交给 shell

安装软件时常会看到这种命令。这是 Claude Code 官方的安装命令：

```
curl -fsSL https://claude.ai/install.sh | bash
```

用学过的来拆。`curl` 去取这个网址，把内容写到 1 号口（`-fsSL` 是四个选项：出错就停、不显示进度、但要显示报错、网址搬家了就跟过去）。`|` 把它接到 `bash` 的 0 号口。而 `bash` 是一个 shell，它从 0 号口读到的每一行，都当作命令去执行。

也就是说：**那个网址里写了什么，你的电脑就做什么。** 命令本身很短，读得再仔细，也看不出它会碰到哪些文件。

这不等于不能用，很多软件的官方安装都是这样写的。要问的是：这个网址是不是软件自己的官网？你信不信它？拿不准，就拆成三步，先存下来，看过了再跑（`-o` 是存成文件）：

```
$ curl -fsSL https://claude.ai/install.sh -o install.sh
$ cat install.sh
$ bash install.sh
```

另外认识一个词：`sudo`。写在命令最前面，意思是「用管理员的身份跑」。很多平时你删不动、也改不动的东西，比如别的用户的文件、整台电脑共用的程序和设置，加上它就可以了。（macOS 自带的那些核心文件另有一层保护，加了也动不了；Linux 上一般没有这层保护，整个系统都能删掉。）看见 `sudo`，前面三类的后果都要往大了想。

## 第十一步：读一条 AI 想跑的命令

你对 AI 说：「统计一下哪个模块报错最多，结果存成文件。」它停下来请求运行：

```
cd ~/work && grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c > report.txt && rm -rf old
```

一个「同意」，管的是这一整行。分三遍读。

**第一遍，切成段。** 找没被引号包住的 `&&`、`||`、`;`。这里有两个 `&&`，切成三段：

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="把一条长命令按两个与号切成三段">
<rect x="8.0" y="8.0" width="95.9" height="36.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:2"/><text x="18.0" y="31.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">cd ~/work</text><text x="117.9" y="31.0" font-size="15" text-anchor="start" style="fill:var(--muted)">换位置</text><rect x="8.0" y="52.0" width="30.9" height="26" rx="13" style="fill:var(--line)"/><text x="23.4" y="70.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">&amp;&amp;</text><text x="54.0" y="70.0" font-size="14" text-anchor="start" style="fill:var(--muted)">上一段成功才往下</text><rect x="8.0" y="86.0" width="306.6" height="60.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="18.0" y="109.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">grep ERROR app.log | cut -d' ' -f3</text><text x="18.0" y="132.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">| sort | uniq -c &gt; report.txt</text><text x="328.0" y="112.0" font-size="15" text-anchor="start" style="fill:var(--ok)">读 app.log</text><text x="328.0" y="134.0" font-size="15" text-anchor="start" style="fill:var(--ok)">写 report.txt</text><rect x="8.0" y="154.0" width="30.9" height="26" rx="13" style="fill:var(--line)"/><text x="23.4" y="172.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">&amp;&amp;</text><text x="54.0" y="172.0" font-size="14" text-anchor="start" style="fill:var(--muted)">上一段成功才往下</text><rect x="8.0" y="188.0" width="104.3" height="36.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="18.0" y="211.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">rm -rf old</text><text x="126.3" y="211.0" font-size="15" text-anchor="start" style="fill:var(--warn)">删掉整个 old</text>
</svg>
<figcaption>图 16　先在 <code>&amp;&amp;</code> 处切开，得到三段。第三段和「统计报错」没有关系。</figcaption>
</figure>

**第二遍，看每段的命令名。** 每段的第 0 个词，管道里则是每一站的第 0 个词：`cd`；`grep`、`cut`、`sort`、`uniq`；`rm`。看到 `rm` 就要停一下。

**第三遍，看每段会碰到什么。** 把路径在心里换好：

| 段 | 读 | 写 | 删 |
| --- | --- | --- | --- |
| `cd ~/work` | 无 | 无 | 无 |
| `grep … > report.txt` | `app.log` | `report.txt`，原来有内容会先清空 | 无 |
| `rm -rf old` | 无 | 无 | `old` 和里面的一切 |

前两段正是你要的。第三段和「统计报错」没有关系，你也没有提过 `old`。而且 `&&` 保证了：只要前面成功，就一定会轮到它。所以这条不该同意，回它一句「不要删 old，只做统计」。

真按了同意，会是这样：

```
$ cd ~/work && grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c > report.txt && rm -rf old
$ cat report.txt
   2 db
   1 net
$ ls
app.log   report.txt   todo.txt   我的 笔记.txt
```

结果是对的，`old` 没了，屏幕上一个字都没提。

工具什么时候停下来问你、什么时候自己就跑了，每家有好几档设置，「AI 写代码」那一讲再讲。这里只要记住：它把一行命令摆在你面前时，你能读出它会碰到什么。

## 合起来看：一行字的六步

我们是按好懂的顺序讲的。shell 真正动手的顺序是这样：

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="shell 处理一行字的六步">
<circle cx="20" cy="22" r="13" style="fill:var(--line)"/><text x="20.0" y="27.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><text x="42.0" y="27.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">拆</text><rect x="84.0" y="6.0" width="51.7" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="93.0" y="26.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">sort</text><rect x="143.7" y="6.0" width="60.1" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="152.7" y="26.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">*.log</text><rect x="217.9" y="8.0" width="73.0" height="26" rx="13" style="fill:var(--line)"/><text x="254.3" y="26.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">&gt; s.txt</text><text x="300.8" y="27.0" font-size="14" text-anchor="start" style="fill:var(--muted)">灰的归 shell</text><circle cx="20" cy="66" r="13" style="fill:var(--line)"/><text x="20.0" y="71.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><text x="42.0" y="71.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">换</text><rect x="84.0" y="50.0" width="51.7" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="93.0" y="70.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">sort</text><rect x="143.7" y="50.0" width="77.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="152.7" y="70.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">app.log</text><text x="234.7" y="71.0" font-size="14" text-anchor="start" style="fill:var(--muted)">星号换成文件名</text><circle cx="20" cy="110" r="13" style="fill:var(--line)"/><text x="20.0" y="115.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3</text><text x="42.0" y="115.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">接</text><text x="84.0" y="115.0" font-size="15" text-anchor="start" style="fill:var(--ok)">1 号口接到</text><text x="162.0" y="115.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:var(--mono)">s.txt</text><text x="212.0" y="115.0" font-size="15" text-anchor="start" style="fill:var(--fg)">，先把它清空</text><circle cx="20" cy="154" r="13" style="fill:var(--line)"/><text x="20.0" y="159.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">4</text><text x="42.0" y="159.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">找</text><text x="84.0" y="159.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">/usr/bin/sort</text><text x="212.0" y="159.0" font-size="15" text-anchor="start" style="fill:var(--fg)">，在 PATH 的第 2 个文件夹里</text><circle cx="20" cy="198" r="13" style="fill:var(--line)"/><text x="20.0" y="203.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">5</text><text x="42.0" y="203.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">跑</text><text x="84.0" y="203.0" font-size="15" text-anchor="start" style="fill:var(--fg)">把词表和环境变量交给它，等它结束</text><circle cx="20" cy="242" r="13" style="fill:var(--line)"/><text x="20.0" y="247.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">6</text><text x="42.0" y="247.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">记</text><text x="84.0" y="247.0" font-size="15" text-anchor="start" style="fill:var(--fg)">退出码 0，决定</text><text x="188.0" y="247.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:var(--mono)">&amp;&amp;</text><text x="214.0" y="247.0" font-size="15" text-anchor="start" style="fill:var(--fg)">后面的要不要跑</text>
</svg>
<figcaption>图 17　<code>sort *.log &gt; s.txt</code> 从按下回车到结束的六步。前四步都发生在程序启动之前。</figcaption>
</figure>

第 3 步排在第 4 步前面，就是命令名打错、文件照样被清空的原因。第 2 步排在第 5 步前面，就是命令看不到星号和 `$` 的原因。

符号汇总在这里，忘了回来查：

| 写法 | 意思 |
| --- | --- |
| `'…'` | 里面什么都不换，也不切 |
| `"…"` | 里面不切，`$` 照样换 |
| `\` | 让后面一个字符失去特殊作用 |
| `*`、`?` | 换成对得上的文件名：任意多个字符、恰好一个字符 |
| `~`、`.`、`..` | 家目录、当前文件夹、上一层 |
| `$名字`、`$?` | 换成环境变量的值、上一条的退出码 |
| `>`、`>>`、`2>`、`<` | 改接 1 号口、接到末尾、改接 2 号口、改接 0 号口 |
| `\|` | 左边的 1 号口接右边的 0 号口 |
| `&&`、`\|\|`、`;` | 成功才往下、失败才往下、都往下 |

还有三个这一讲没用到，但 AI 写的命令里会有：`$(…)` 是先跑括号里的命令，把它打出来的字换到这里；末尾单独一个 `&` 是放到后台跑，不等它结束；`#` 后面到行尾是注释，不执行。（脚本里、bash 的窗口里都是这样。macOS 的 zsh 窗口默认不认它，会把 `#` 和后面的字也当成参数交给命令，所以粘贴命令时别把注释一起带进去。）

不认识的命令，`man 命令名` 可以打开它的说明书，按 `q` 退出；没有说明书的，试试 `命令名 --help`。卡住不动的命令，按 `Ctrl+C` 停掉。

<details class="pause"><summary>停一下：开头那条命令一共 51 个字符。其中有几个是 shell 自己用掉的，没有交给任何程序？</summary>

`grep ERROR app.log | cut -d' ' -f3 | sort | uniq -c`

shell 自己用掉的有三种：3 个 `|`，用来接口；2 个单引号，切完就拿掉；11 个空格，只用来切词。一共 $3 + 2 + 11 = 16$ 个。

剩下 $51 - 16 = 35$ 个字符，就是四个程序收到的词，一行一个程序：

| 收到的词 | 字符数 |
| --- | --- |
| `grep`、`ERROR`、`app.log` | $4 + 5 + 7 = 16$ |
| `cut`、`-d` 加一个空格、`-f3` | $3 + 3 + 3 = 9$ |
| `sort` | 4 |
| `uniq`、`-c` | $4 + 2 = 6$ |

$16 + 9 + 4 + 6 = 35$，对上了。整行其实有 12 个空格，引号里的那 1 个没有被用来切词，交给了 `cut`。

</details>

## 实验里讲了什么

1. **在网页里敲命令。** 一个假的文件夹加一个会真的执行的小 shell，把文章里的命令按步骤跑一遍，看文件夹怎么变，随便删。
2. **拆词器。** 输入任意一行，看它切成几个词、星号和 `$` 换成了什么、哪些符号被 shell 收走了。
3. **PATH。** 拖动文件夹的先后，看同一个 `python3` 找到的是哪一个；拿掉一个文件夹，复现 command not found。
4. **三个口。** 1 号口和 2 号口各接到哪里由你选，看屏幕、`out.txt`、`err.txt` 里各剩什么。
5. **管道流水线。** 每一站进来几行、出去几行；把 `sort` 挪到后面，看结果为什么错；再换成 600 行的日志。
6. **该不该点同意。** 十条命令，先判断它会读、会写还是会删，再看它在假文件夹里实际做了什么。

## 和前后两讲的关系

上一讲讲两个程序隔着网络怎么说话，用的是 HTTP。这一讲讲同一台电脑上的程序怎么说话，用的是三个口和管道，再加上退出码。

下一讲讲 Git。它就是一条叫 `git` 的命令，后面跟不同的参数，全部在终端里用。那里的 `cd`、`>`、`|`，都是这一讲里的意思。

再往后，「部署」那一讲把密钥放进服务器的环境变量；到了 Agent 篇，MCP 有一种连接方式，请求从 0 号口进、回答从 1 号口出，所以日志只能写到 2 号口；Harness 那一讲靠退出码判断一步做没做成。

## 延伸阅读

- MIT 公开课 [The Missing Semester of Your CS Education](https://missing.csail.mit.edu/)：2026 年版的头两讲就是 shell 和命令行环境
- Claude Code 官方的[终端新手指南](https://code.claude.com/docs/en/terminal-guide)，带 `command not found` 的处理办法
- POSIX 标准里的 [Shell Command Language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)：各种 shell 共同遵守的规则，127 的含义、星号对不上时怎么办都在里面
- Steam 那次事故的[原始报告](https://github.com/ValveSoftware/steam-for-linux/issues/3671)
