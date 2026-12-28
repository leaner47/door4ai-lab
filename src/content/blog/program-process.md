---
title: "程序与进程：双击之后发生了什么，关掉之后什么会丢"
description: "用一个只有四行、从 0 数到 3 的小程序从头走到尾：它怎么变成 7 条小指令，CPU 怎么一条条做完 17 次，变量住在内存的哪一格；同一个程序开两份为什么互不影响，一个核怎么照顾好几个程序，关掉以后什么没了、什么还在，子进程是什么，端口为什么会「已被占用」。六个可交互实验。"
pubDate: 2026-12-28
tags: ["入门", "程序", "进程", "内存", "端口"]
lab: /labs/program-process/
series: ai-mastery
order: 2.3
---

<!-- 本文由 labs-src/program-process/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

**程序是硬盘上的一份文件，写着一步步的指令；进程是它跑起来以后的样子。** 启动一个程序时，操作系统的内核给它一块内存、一个编号，让 CPU 从第一条指令开始照着做。关掉它，内存和编号都收回：只放在内存里的东西当场就没了，写进文件的还在。

## 从四行代码开始

上一讲拆开看了电脑的零件。这一讲看零件上面跑的东西：程序。

整讲只用一个小程序。它从 0 数到 3，再把结果打印出来，存成一个文件，叫 `count.py`：

```python
n = 0
while n < 3:
    n = n + 1
print(n)
```

没写过代码也能读懂：

- `n = 0`：起一个名字叫 n，让它记住 0。这种「起了名字、记着一个数」的东西叫**变量**。
- `while n < 3:`：只要 n 比 3 小，就重复做下面缩进的那一行。
- `n = n + 1`：算出 n 加 1，再记回 n。
- `print(n)`：把 n 打印到屏幕上。

运行它，屏幕上出现一个 3（`$` 后面是敲进去的命令，下一行是电脑的回答；Mac 上常常要写 `python3`）：

```
$ python count.py
3
```

一眨眼就结束了。把它放慢，里面藏着五个问题：

1. 这四行字，是谁、怎么一步步做完的？
2. n 放在哪里？
3. 同时开两份，两个 n 会不会数乱？
4. 数到一半关掉，再打开，从几开始？
5. 有时程序明明没写错，启动时却报「端口已被占用」，被谁占了？

一个一个来。

## 第一步：文件自己不会动

先看它躺在硬盘上的样子。上一讲说过，1 字节能分清 256 个不同的数，我们把它们记作 0 到 255。文件就是一长串这样的数。英文字母、数字、空格和换行，各占 1 字节。第 1 行 `n = 0` 是这样存的：

<figure class="fig">
<svg viewBox="0 0 480 128" role="img" aria-label="count.py 第一行的 6 个字符和对应的 6 个字节">
<text x="8.0" y="47.0" font-size="15" text-anchor="start" style="fill:var(--muted)">你看到的</text><text x="8.0" y="107.0" font-size="15" text-anchor="start" style="fill:var(--muted)">硬盘上的</text><rect x="82.0" y="22.0" width="58.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="111.0" y="48.0" font-size="20" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">n</text><line x1="111.0" y1="63.0" x2="111.0" y2="78.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="82.0" y="81.0" width="58.0" height="38.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="111.0" y="106.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">110</text><rect x="148.0" y="22.0" width="58.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="177.0" y="48.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">空格</text><line x1="177.0" y1="63.0" x2="177.0" y2="78.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="148.0" y="81.0" width="58.0" height="38.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="177.0" y="106.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">32</text><rect x="214.0" y="22.0" width="58.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="243.0" y="48.0" font-size="20" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">=</text><line x1="243.0" y1="63.0" x2="243.0" y2="78.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="214.0" y="81.0" width="58.0" height="38.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="243.0" y="106.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">61</text><rect x="280.0" y="22.0" width="58.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="309.0" y="48.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">空格</text><line x1="309.0" y1="63.0" x2="309.0" y2="78.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="280.0" y="81.0" width="58.0" height="38.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="309.0" y="106.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">32</text><rect x="346.0" y="22.0" width="58.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="375.0" y="48.0" font-size="20" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">0</text><line x1="375.0" y1="63.0" x2="375.0" y2="78.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="346.0" y="81.0" width="58.0" height="38.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="375.0" y="106.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">48</text><rect x="412.0" y="22.0" width="58.0" height="38.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="441.0" y="48.0" font-size="20" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono);white-space:pre">↵</text><line x1="441.0" y1="63.0" x2="441.0" y2="78.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="412.0" y="81.0" width="58.0" height="38.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="441.0" y="106.0" font-size="17" text-anchor="middle" style="fill:var(--accent)">10</text>
</svg>
<figcaption>图 1　<code>count.py</code> 第 1 行在硬盘上的样子：6 个字符，6 个数，每个数占 1 字节（↵ 是换行）。</figcaption>
</figure>

`n` 存成 110，空格存成 32，`=` 存成 61。整个文件一共 42 字节，第 1 行占了 6 个，后面三行占 36 个。

就这么多，没有别的了。42 个数躺在硬盘上，放一年也不会自己数到 3。它像一张写好的菜谱，得有人照着做，菜才会出来。电脑里照着做的那位是 CPU。

可是 CPU 看不懂 `while`，得先翻译。

## 第二步：翻译成 CPU 会做的小动作

CPU 只会做很小的动作：往一个地方放一个数，比较两个数，加一下，跳到另一处接着做。一个小动作叫一条**指令**。

真实的 CPU 有几百上千种指令。这里先造一台玩具 CPU，只给它 7 种，刚好够翻译这四行：

<figure class="fig">
<svg viewBox="0 0 480 293" role="img" aria-label="四行代码翻译成七条指令的对应关系">
<text x="12.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">你写的 4 行</text><text x="226.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">CPU 要做的 7 条</text><rect x="226.0" y="34.0" width="246.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><circle cx="244.0" cy="49.0" r="11" style="fill:var(--accent)"/><text x="244.0" y="54.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">0</text><text x="264.0" y="55.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">赋值</text><text x="308.0" y="55.0" font-size="15" text-anchor="start" style="fill:var(--fg)">把 n 设成 0</text><rect x="226.0" y="71.0" width="246.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><circle cx="244.0" cy="86.0" r="11" style="fill:var(--accent)"/><text x="244.0" y="91.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">1</text><text x="264.0" y="92.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">比较</text><text x="308.0" y="92.0" font-size="15" text-anchor="start" style="fill:var(--fg)">比较 n 和 3</text><rect x="226.0" y="108.0" width="246.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><circle cx="244.0" cy="123.0" r="11" style="fill:var(--accent)"/><text x="244.0" y="128.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">2</text><text x="264.0" y="129.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">跳走</text><text x="308.0" y="129.0" font-size="15" text-anchor="start" style="fill:var(--fg)">不小于 3，就跳到 5</text><rect x="226.0" y="145.0" width="246.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><circle cx="244.0" cy="160.0" r="11" style="fill:var(--accent)"/><text x="244.0" y="165.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">3</text><text x="264.0" y="166.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">加 1</text><text x="308.0" y="166.0" font-size="15" text-anchor="start" style="fill:var(--fg)">n 加 1</text><rect x="226.0" y="182.0" width="246.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><circle cx="244.0" cy="197.0" r="11" style="fill:var(--accent)"/><text x="244.0" y="202.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">4</text><text x="264.0" y="203.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">跳回</text><text x="308.0" y="203.0" font-size="15" text-anchor="start" style="fill:var(--fg)">跳到 1</text><rect x="226.0" y="219.0" width="246.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><circle cx="244.0" cy="234.0" r="11" style="fill:var(--accent)"/><text x="244.0" y="239.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">5</text><text x="264.0" y="240.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">打印</text><text x="308.0" y="240.0" font-size="15" text-anchor="start" style="fill:var(--fg)">打印 n</text><rect x="226.0" y="256.0" width="246.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><circle cx="244.0" cy="271.0" r="11" style="fill:var(--accent)"/><text x="244.0" y="276.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">6</text><text x="264.0" y="277.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">停机</text><text x="308.0" y="277.0" font-size="15" text-anchor="start" style="fill:var(--fg)">停</text><rect x="10.0" y="34.0" width="178.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="20.0" y="54.5" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">n = 0</text><rect x="10.0" y="71.0" width="178.0" height="67.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="20.0" y="110.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">while n &lt; 3:</text><rect x="10.0" y="145.0" width="178.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="20.0" y="165.5" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">    n = n + 1</text><rect x="10.0" y="182.0" width="178.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:4 4"/><text x="20.0" y="202.5" font-size="15" text-anchor="start" style="fill:var(--muted)">缩进结束，回到 while</text><rect x="10.0" y="219.0" width="178.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="20.0" y="239.5" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">print(n)</text><rect x="10.0" y="256.0" width="178.0" height="30.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6;stroke-dasharray:4 4"/><text x="20.0" y="276.5" font-size="15" text-anchor="start" style="fill:var(--muted)">没有下一行了</text><line x1="190.0" y1="49.0" x2="215.0" y2="49.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M223.0 49.0 L213.9 53.1 L213.9 44.9 z" style="fill:var(--muted)"/><line x1="190.0" y1="86.0" x2="215.0" y2="86.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M223.0 86.0 L213.9 90.1 L213.9 81.9 z" style="fill:var(--muted)"/><line x1="190.0" y1="123.0" x2="215.0" y2="123.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M223.0 123.0 L213.9 127.1 L213.9 118.9 z" style="fill:var(--muted)"/><line x1="190.0" y1="160.0" x2="215.0" y2="160.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M223.0 160.0 L213.9 164.1 L213.9 155.9 z" style="fill:var(--muted)"/><line x1="190.0" y1="197.0" x2="215.0" y2="197.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M223.0 197.0 L213.9 201.1 L213.9 192.9 z" style="fill:var(--muted)"/><line x1="190.0" y1="234.0" x2="215.0" y2="234.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M223.0 234.0 L213.9 238.1 L213.9 229.9 z" style="fill:var(--muted)"/><line x1="190.0" y1="271.0" x2="215.0" y2="271.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M223.0 271.0 L213.9 275.1 L213.9 266.9 z" style="fill:var(--muted)"/>
</svg>
<figcaption>图 2　左边是代码，右边是翻译出来的指令。虚线框是代码里没有写出来、但必须有人做的动作。</figcaption>
</figure>

看图 2 里 `while` 那一行，它变成了两条：先比较（1 号），再根据结果决定要不要跳走（2 号）。

再看 4 号。CPU 没有「重复」这种动作，**重复是靠跳回去实现的**：做完加 1，跳回 1 号，再比较一次。代码里没写这一步，翻译的时候必须补上。最后的 6 号也是补上的，告诉 CPU 到此为止。

真实的 CPU 也是这么拆的。用 C 语言写一个同样的循环，翻译成 Intel 和 AMD 的 CPU 用的指令（这套指令叫 x86-64），文件里就是这些字节：

| 玩具指令 | 真实的字节 |
| --- | --- |
| 1 比较 | `83 7d fc 03` |
| 2 跳走 | `7d 0b` |
| 3 加 1 | `8b 45 fc`、`83 c0 01`、`89 45 fc` |
| 4 跳回 | `eb ef` |

（这里的字节用十六进制写，每两个字符是一个字节。）「加 1」在这份翻译里是三条：把 n 读出来、加 1、写回去。（x86-64 其实也有一条就做完的写法，用哪种由翻译的程序决定。）另外三种都是一条对一条。表里没有「打印」和「停机」，因为真实的程序自己做不了这两件事，要请操作系统帮忙，背后是很多条指令。

苹果芯片和手机用的是另一套指令，叫 ARM64。上面三条里中间那条 `83 c0 01`，在它那里写成 `08 05 00 11`。所以下载软件时，常常要在「x64」和「ARM64」、「Intel 芯片」和「Apple 芯片」之间选：它们是同一份代码翻成的两种指令。选错了，CPU 就认不出这些字节（有的系统会帮忙再翻译一遍，所以有时也能跑）。

### 谁来翻译，什么时候翻译

<figure class="fig">
<svg viewBox="0 0 480 206" role="img" aria-label="两种翻译方式：提前翻好和边跑边翻">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">提前翻好</text><text x="76.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">（C、Rust、Swift）</text><rect x="8.0" y="32.0" width="88.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="52.0" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">源代码</text><line x1="98.0" y1="50.0" x2="118.0" y2="50.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M126.0 50.0 L116.9 54.1 L116.9 45.9 z" style="fill:var(--muted)"/><rect x="128.0" y="32.0" width="88.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="172.0" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">编译器</text><line x1="218.0" y1="50.0" x2="238.0" y2="50.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M246.0 50.0 L236.9 54.1 L236.9 45.9 z" style="fill:var(--muted)"/><rect x="248.0" y="32.0" width="104.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="300.0" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">指令文件</text><line x1="354.0" y1="50.0" x2="380.0" y2="50.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M388.0 50.0 L378.9 54.1 L378.9 45.9 z" style="fill:var(--accent)"/><rect x="390.0" y="32.0" width="80.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="430.0" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">CPU</text><text x="172.0" y="88.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">翻一次</text><text x="372.0" y="88.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">以后直接跑</text><text x="8.0" y="128.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">边跑边翻</text><text x="76.0" y="128.0" font-size="14" text-anchor="start" style="fill:var(--muted)">（Python）</text><rect x="8.0" y="140.0" width="88.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.8"/><text x="52.0" y="163.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">源代码</text><line x1="98.0" y1="158.0" x2="154.0" y2="158.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M162.0 158.0 L152.9 162.1 L152.9 153.9 z" style="fill:var(--muted)"/><rect x="164.0" y="140.0" width="154.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="241.0" y="163.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">python 这个程序</text><line x1="320.0" y1="158.0" x2="380.0" y2="158.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M388.0 158.0 L378.9 162.1 L378.9 153.9 z" style="fill:var(--ok)"/><rect x="390.0" y="140.0" width="80.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="430.0" y="163.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">CPU</text><text x="241.0" y="196.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">每次运行，都由它看一步、做一步</text>
</svg>
<figcaption>图 3　上面：翻译在运行之前就做完了。下面：每次运行，都由 <code>python</code> 这个程序现场翻。</figcaption>
</figure>

**提前翻好。** 写代码的人先用一个叫**编译器**的程序，把代码一次翻完，得到一个装满指令的文件，再把这个文件发给别人。你双击打开的软件，大多是这样来的。

**边跑边翻。** Python 走的是这条路。运行 `python count.py` 时，CPU 真正在做的是 `python` 这个程序的指令，它自己是提前翻好的。它把 `count.py` 当成一份数据读进来，先在自己的内存里整理成一串更好处理的小步骤（叫**字节码**），再看一步、替你做一步。字节码不是 CPU 的指令，CPU 看不懂，只有 `python` 看得懂。

边跑边翻的好处是改完立刻能跑，不用先翻译。代价是慢，因为每一小步都要先看懂再做：把 3 改成一亿，同一台电脑上，C 版本用了约 0.07 s，Python 用了 4–5 s，差了几十倍（C 版本没让编译器做优化；各跑了几次，换一台电脑数字会变）。

往下讲时，我们就当 `count.py` 已经翻成了图 2 右边的 7 条指令。Python 真正做的动作更碎、更多，道理是一样的。

## 第三步：装进内存，每一格都有地址

指令还在硬盘上。上一讲说过，CPU 手边是内存，硬盘是远处的仓库。CPU 只从内存里取指令，够不着硬盘。所以运行之前，要先把指令从硬盘抄进内存。

内存可以想成长长一排格子，每一格有一个编号，叫**地址**。7 条指令放进 0 到 6 号格。n 也要有个地方住，给它 7 号格：

<figure class="fig">
<svg viewBox="0 0 480 206" role="img" aria-label="程序装进内存后的八个格子和 CPU 的两个小格子">
<rect x="12.0" y="10.0" width="190.0" height="74.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="22.0" y="30.0" font-size="14" text-anchor="start" style="fill:var(--muted)">CPU</text><text x="22.0" y="52.0" font-size="15" text-anchor="start" style="fill:var(--fg)">指令指针</text><text x="110.0" y="52.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--accent)">0</text><text x="22.0" y="74.0" font-size="15" text-anchor="start" style="fill:var(--fg)">比较结果</text><text x="110.0" y="74.0" font-size="15" text-anchor="start" style="fill:var(--muted)">还没有</text><line x1="41.0" y1="87.0" x2="41.0" y2="109.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M41.0 117.0 L36.9 107.9 L45.1 107.9 z" style="fill:var(--accent)"/><rect x="12.0" y="120.0" width="57.0" height="40.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="40.5" y="145.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">赋值</text><rect x="69.0" y="120.0" width="57.0" height="40.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="97.5" y="145.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">比较</text><rect x="126.0" y="120.0" width="57.0" height="40.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="154.5" y="145.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">跳走</text><rect x="183.0" y="120.0" width="57.0" height="40.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="211.5" y="145.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">加 1</text><rect x="240.0" y="120.0" width="57.0" height="40.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="268.5" y="145.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">跳回</text><rect x="297.0" y="120.0" width="57.0" height="40.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="325.5" y="145.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">打印</text><rect x="354.0" y="120.0" width="57.0" height="40.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="382.5" y="145.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">停机</text><rect x="411.0" y="120.0" width="57.0" height="40.0" rx="0" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:2.4"/><text x="439.5" y="145.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">n：空</text><text x="40.5" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="97.5" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="154.5" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="211.5" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="268.5" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="325.5" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="382.5" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="439.5" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">7</text><text x="211.5" y="198.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">七条指令</text><text x="439.5" y="198.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">留给 n</text><text x="466.0" y="112.0" font-size="14" text-anchor="end" style="fill:var(--muted)">内存</text>
</svg>
<figcaption>图 4　装好、还没开始的样子。下面的数字是地址。看蓝色两处：指针停在 0，n 住在 7 号格。</figcaption>
</figure>

（真实的内存里，一个地址是 1 字节，一条指令常常要占好几个地址。玩具里一格放一条，数起来方便。）

这就是第二个问题的答案：**n 住在内存里，是 7 号格。** 翻译完以后，n 这个名字就用不着了，3 号指令真正写的是「把地址 7 里的数加 1」。名字是给人看的，CPU 只认地址。

## 第四步：CPU 一条一条照着做

看图 4 里 CPU 手边的两个小格子：

- **指令指针**：下一条要做的指令在哪个地址。现在是 0。
- **比较结果**：刚才那次比较，结论是「小于」还是「不小于」。现在还没有。

CPU 芯片里这种极小、极快的格子叫**寄存器**。真实的 CPU 每个核心有几十个，玩具只要两个。

然后 CPU 就反复做同一套动作：

1. **取**：看指针，到那个地址把指令拿来。
2. **做**：照它说的做。
3. **指向下一条**：把指针加 1。如果刚做的是「跳」，就不加 1 了，直接把指针改成要跳去的那个地址。

前 6 次是这样的：

| 第几次 | 指针 | 做什么 | 做完后的 n | 指针变成 |
| --- | --- | --- | --- | --- |
| 1 | 0 | 赋值：把 0 写进 n | 0 | 1 |
| 2 | 1 | 比较：0 小于 3，记下「小于」 | 0 | 2 |
| 3 | 2 | 跳走：结果是「小于」，不跳 | 0 | 3 |
| 4 | 3 | 加 1：把 n 加 1 | 1 | 4 |
| 5 | 4 | 跳回：指针直接改成 1 | 1 | 1 |
| 6 | 1 | 比较：1 小于 3，记下「小于」 | 1 | 2 |

第 5 次把指针改回 1，所以第 6 次又做了一遍比较，只是这次 n 已经是 1 了。照这样做下去，直到停机：

<figure class="fig">
<svg viewBox="0 0 480 294" role="img" aria-label="十七次执行中每一次做的是哪条指令以及 n 的值">
<text x="73.0" y="24.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">开头</text><rect x="93.8" y="34.0" width="94.4" height="198.0" rx="0" style="fill:var(--line);fill-opacity:0.45"/><text x="141.0" y="24.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 1 圈</text><text x="235.4" y="24.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 2 圈</text><rect x="282.6" y="34.0" width="94.4" height="198.0" rx="0" style="fill:var(--line);fill-opacity:0.45"/><text x="329.8" y="24.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 3 圈</text><text x="424.2" y="24.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">收尾</text><text x="60.0" y="67.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0 赋值</text><line x1="70.2" y1="62.0" x2="471.4" y2="62.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="60.0" y="93.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1 比较</text><line x1="70.2" y1="88.0" x2="471.4" y2="88.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="60.0" y="119.0" font-size="14" text-anchor="end" style="fill:var(--muted)">2 跳走</text><line x1="70.2" y1="114.0" x2="471.4" y2="114.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="60.0" y="145.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3 加 1</text><line x1="70.2" y1="140.0" x2="471.4" y2="140.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="60.0" y="171.0" font-size="14" text-anchor="end" style="fill:var(--muted)">4 跳回</text><line x1="70.2" y1="166.0" x2="471.4" y2="166.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="60.0" y="197.0" font-size="14" text-anchor="end" style="fill:var(--muted)">5 打印</text><line x1="70.2" y1="192.0" x2="471.4" y2="192.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="60.0" y="223.0" font-size="14" text-anchor="end" style="fill:var(--muted)">6 停机</text><line x1="70.2" y1="218.0" x2="471.4" y2="218.0" style="stroke:var(--line);stroke-width:1;fill:none"/><polyline points="82.0,62.0 105.6,88.0 129.2,114.0 152.8,140.0 176.4,166.0 200.0,88.0 223.6,114.0 247.2,140.0 270.8,166.0 294.4,88.0 318.0,114.0 341.6,140.0 365.2,166.0 388.8,88.0 412.4,114.0 436.0,192.0 459.6,218.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><circle cx="82.0" cy="62.0" r="4.6" style="fill:var(--accent)"/><circle cx="105.6" cy="88.0" r="4.6" style="fill:var(--accent)"/><circle cx="129.2" cy="114.0" r="4.6" style="fill:var(--accent)"/><circle cx="152.8" cy="140.0" r="4.6" style="fill:var(--accent)"/><circle cx="176.4" cy="166.0" r="4.6" style="fill:var(--accent)"/><circle cx="200.0" cy="88.0" r="4.6" style="fill:var(--accent)"/><circle cx="223.6" cy="114.0" r="4.6" style="fill:var(--accent)"/><circle cx="247.2" cy="140.0" r="4.6" style="fill:var(--accent)"/><circle cx="270.8" cy="166.0" r="4.6" style="fill:var(--accent)"/><circle cx="294.4" cy="88.0" r="4.6" style="fill:var(--accent)"/><circle cx="318.0" cy="114.0" r="4.6" style="fill:var(--accent)"/><circle cx="341.6" cy="140.0" r="4.6" style="fill:var(--accent)"/><circle cx="365.2" cy="166.0" r="4.6" style="fill:var(--accent)"/><circle cx="388.8" cy="88.0" r="4.6" style="fill:var(--accent)"/><circle cx="412.4" cy="114.0" r="4.6" style="fill:var(--accent)"/><circle cx="436.0" cy="192.0" r="4.6" style="fill:var(--accent)"/><circle cx="459.6" cy="218.0" r="4.6" style="fill:var(--accent)"/><text x="60.0" y="260.0" font-size="15" text-anchor="end" style="fill:var(--fg)">n</text><rect x="71.2" y="244.0" width="68.8" height="22.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="105.6" y="260.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">0</text><rect x="142.0" y="244.0" width="92.4" height="22.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="188.2" y="260.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="236.4" y="244.0" width="92.4" height="22.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="282.6" y="260.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">2</text><rect x="330.8" y="244.0" width="139.6" height="22.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:1.6"/><text x="400.6" y="260.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">3</text><text x="82.0" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="176.4" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="270.8" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">9</text><text x="365.2" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">13</text><text x="459.6" y="286.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">17</text><text x="60.0" y="286.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第几次</text>
</svg>
<figcaption>图 5　从左到右一共 17 次，每个点是这一次做的那条指令。往上跳的长线就是「跳回」。底下一行是 n 的值。</figcaption>
</figure>

看图 5 里的三个大锯齿。每一个锯齿是一圈：比较、跳走、加 1、跳回。第 3 圈结束时 n 是 3，再比较一次，「3 小于 3」不成立，于是 2 号指令把指针改成 5，跳出循环，打印，停机。

CPU 从头到尾不知道自己在「数数」。它只是看一眼指针、做一条、再看一眼指针。

<details class="pause"><summary>停一下：如果 4 号指令写错了，把「跳到 1」写成「跳到 0」，会怎样？</summary>

0 号指令是「把 n 设成 0」。跳到 0，n 就又变回 0 了。

于是每一圈都是：n 设成 0，比较，不跳走，加到 1，再跳回 0。n 永远到不了 3，2 号指令永远不会跳出去，程序也就永远不停。

这叫**死循环**。软件「卡死」、点什么都没反应，很多时候就是这样：它没有停，它正一圈一圈忙得很，只是永远走不到下一步。

</details>

## 第五步：数一数，一共做了多少条

把图 5 上面的五段加起来。开头 1 条；每一圈 4 条，3 圈；收尾 4 条（比较、跳走、打印、停机）：

$$
1 + 4 \times 3 + 4 = 17
$$

如果不是数到 3，而是数到 $N$，变的只有圈数，从 3 圈变成 $N$ 圈：

$$
1 + 4 \times N + 4 = 4N + 5
$$

代进去检查：$N = 3$ 时是 $4 \times 3 + 5 = 17$，对得上。$N = 10$ 时是 $4 \times 10 + 5 = 45$。

数到十亿呢？$4 \times 10^9 + 5 = 4{,}000{,}000{,}005$ 条。上一讲那颗 CPU 每秒 55 亿拍，假设一拍正好做一条（真实的 CPU 有时一拍能做好几条，有时要等）：

$$
\frac{ 4{,}000{,}000{,}005 }{5.5 \times 10^9} \approx 0.73\ \text{s}
$$

四行代码，四十亿个动作，不到 1 s。电脑的每一步都很笨，它靠的是快。

<details class="pause"><summary>停一下：数到 100，一共要做多少条？其中真正在「加 1」的有几条？</summary>

一共 $4 \times 100 + 5 = 405$ 条。

每一圈里只有一条是加 1，100 圈就是 100 条，占 $100 \div 405 \approx 24.7\%$。其余的都在比较和跳来跳去。

</details>

## 第六步：跑起来的程序，叫进程

现在可以回答题目里的问题了：双击一个图标，发生了什么？

双击图标，或者敲一行命令，都是在请求内核：「启动这个程序。」内核是上一讲讲过的，操作系统里管硬件的那一部分。它接到请求，做五件事：

1. **划一块内存**给它。例子里是 8 格。
2. **抄指令**：把硬盘上的 7 条指令抄进 0–6 号格。
3. **登记**：在自己的表里加一行，发一个编号。
4. **设好指针**：指向第一条指令。
5. **排队**：等着轮到它用 CPU。

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="启动程序时内核做的事：划内存、抄指令、登记编号、设好指针">
<text x="8.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">硬盘</text><rect x="8.0" y="28.0" width="112.0" height="108.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="18.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">count</text><rect x="18.0" y="60.0" width="70.0" height="5.0" rx="2" style="fill:var(--line)"/><rect x="18.0" y="70.0" width="84.0" height="5.0" rx="2" style="fill:var(--line)"/><rect x="18.0" y="80.0" width="92.0" height="5.0" rx="2" style="fill:var(--line)"/><rect x="18.0" y="90.0" width="60.0" height="5.0" rx="2" style="fill:var(--line)"/><rect x="18.0" y="100.0" width="66.0" height="5.0" rx="2" style="fill:var(--line)"/><rect x="18.0" y="110.0" width="74.0" height="5.0" rx="2" style="fill:var(--line)"/><rect x="18.0" y="120.0" width="40.0" height="5.0" rx="2" style="fill:var(--line)"/><text x="8.0" y="160.0" font-size="14" text-anchor="start" style="fill:var(--fg)">程序：一份文件</text><text x="176.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">内存</text><rect x="176.0" y="28.0" width="108.0" height="184.0" rx="0" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="188.0" y="44.5" font-size="13" text-anchor="start" style="fill:var(--muted)">0</text><text x="236.0" y="44.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">赋值</text><line x1="176.0" y1="51.0" x2="284.0" y2="51.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="188.0" y="67.5" font-size="13" text-anchor="start" style="fill:var(--muted)">1</text><text x="236.0" y="67.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">比较</text><line x1="176.0" y1="74.0" x2="284.0" y2="74.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="188.0" y="90.5" font-size="13" text-anchor="start" style="fill:var(--muted)">2</text><text x="236.0" y="90.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">跳走</text><line x1="176.0" y1="97.0" x2="284.0" y2="97.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="188.0" y="113.5" font-size="13" text-anchor="start" style="fill:var(--muted)">3</text><text x="236.0" y="113.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">加 1</text><line x1="176.0" y1="120.0" x2="284.0" y2="120.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="188.0" y="136.5" font-size="13" text-anchor="start" style="fill:var(--muted)">4</text><text x="236.0" y="136.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">跳回</text><line x1="176.0" y1="143.0" x2="284.0" y2="143.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="188.0" y="159.5" font-size="13" text-anchor="start" style="fill:var(--muted)">5</text><text x="236.0" y="159.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">打印</text><line x1="176.0" y1="166.0" x2="284.0" y2="166.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="188.0" y="182.5" font-size="13" text-anchor="start" style="fill:var(--muted)">6</text><text x="236.0" y="182.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">停机</text><line x1="176.0" y1="189.0" x2="284.0" y2="189.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="188.0" y="205.5" font-size="13" text-anchor="start" style="fill:var(--muted)">7</text><text x="236.0" y="205.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">n：空</text><text x="340.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">内核的登记表</text><rect x="340.0" y="28.0" width="132.0" height="88.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="350.0" y="50.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">编号　4101</text><text x="350.0" y="74.0" font-size="14" text-anchor="start" style="fill:var(--fg)">内存　8 格</text><text x="350.0" y="98.0" font-size="14" text-anchor="start" style="fill:var(--fg)">打开的文件　无</text><text x="340.0" y="144.0" font-size="14" text-anchor="start" style="fill:var(--muted)">CPU</text><rect x="340.0" y="152.0" width="132.0" height="60.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="350.0" y="188.0" font-size="15" text-anchor="start" style="fill:var(--fg)">指令指针　0</text><line x1="122.0" y1="82.0" x2="165.0" y2="82.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M173.0 82.0 L163.9 86.1 L163.9 77.9 z" style="fill:var(--accent)"/><line x1="338.0" y1="180.0" x2="289.8" y2="48.5" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M287.0 41.0 L294.0 48.2 L286.3 51.0 z" style="fill:var(--accent)"/><text x="176.0" y="236.0" font-size="14" text-anchor="start" style="fill:var(--accent)">进程：正在跑的这一份</text><circle cx="268.0" cy="14.0" r="11" style="fill:var(--accent)"/><text x="268.0" y="19.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">1</text><circle cx="147.0" cy="62.0" r="11" style="fill:var(--accent)"/><text x="147.0" y="67.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">2</text><circle cx="456.0" cy="14.0" r="11" style="fill:var(--accent)"/><text x="456.0" y="19.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">3</text><circle cx="456.0" cy="138.0" r="11" style="fill:var(--accent)"/><text x="456.0" y="143.0" font-size="15" text-anchor="middle" style="fill:var(--bg)">4</text>
</svg>
<figcaption>图 6　启动一次 <code>count</code>（翻译好的那份指令文件）。蓝色圆圈和正文里的步骤号对应，第 5 步是排队等 CPU。</figcaption>
</figure>

（真实的内核会偷个懒：先不全抄，用到哪一块才去硬盘读哪一块。所以几百 MB 的软件也能很快打开。）

从登记上的那一刻起，就有了一个**进程**（process）：正在跑的这一份程序，加上它自己的内存、它的编号、它做到哪一条了、它打开着哪些文件。编号叫 **PID**（process ID），例子里是 4101。

用上一讲的厨房来比：程序是仓库里的一张菜谱；进程是照着菜谱正在做的这一道菜，占着一块操作台，做到了第几步。菜谱只有一张，菜可以同时做好几份。

一台普通电脑开着机，常常就有几百个进程。打开 Windows 的「任务管理器」或 Mac 的「活动监视器」，每一行就是一个。用命令也能看。先把 3 改得很大，让它多跑一会儿，再另开一个窗口敲（只留了有关的两行）：

```
$ ps a -o pid,ppid,command
  PID  PPID COMMAND
 3900  3899 zsh
 4101  3900 python count.py
```

PPID 那一列是「谁启动了它」，第十步会用到。（编号由内核发，每次运行都不一样，这一讲里统一写成好认的小号码。后面贴的其他输出都来自真实运行，只删掉了不相干的部分。）

## 第七步：同一个程序，同时开两份

再启动一次 `count.py`。菜谱还是那一张，内核又开了一份新的进程，编号 4102。

两个进程做的是同样的 7 条指令，3 号指令都写着「把地址 7 里的数加 1」。两边不会改到同一个 7 号格吗？

不会。因为**指令里写的地址，不是内存里真正的位置**。内核给每个进程记着一个**起点**。轮到哪个进程用 CPU，内核就把它的起点交给 CPU；CPU 每次去读写内存，都先把起点加上：

$$
\text{真正的位置} = \text{起点} + \text{地址}
$$

假设 4101 的起点是 100，4102 的起点是 200。同一个「地址 7」：

$$
\begin{aligned}
\text{进程 4101：}\ & 100 + 7 = 107 \\
\text{进程 4102：}\ & 200 + 7 = 207
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="两个进程各自的内存，同一个地址 7 落在两个不同的真实位置">
<rect x="8.0" y="22.0" width="136.0" height="62.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="18.0" y="44.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">进程 4101</text><text x="18.0" y="69.0" font-size="15" text-anchor="start" style="fill:var(--fg)">「地址 7 加 1」</text><rect x="184.0" y="46.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="202.0" y="68.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">赋值</text><rect x="220.0" y="46.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="238.0" y="68.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">比较</text><rect x="256.0" y="46.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="274.0" y="68.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">跳走</text><rect x="292.0" y="46.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="310.0" y="68.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">加 1</text><rect x="328.0" y="46.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="346.0" y="68.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">跳回</text><rect x="364.0" y="46.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="382.0" y="68.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">打印</text><rect x="400.0" y="46.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="418.0" y="68.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">停机</text><rect x="436.0" y="46.0" width="36.0" height="34.0" rx="0" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:2.4"/><text x="454.0" y="68.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><text x="202.0" y="98.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">100</text><text x="454.0" y="98.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">107</text><line x1="145.0" y1="34.0" x2="454.0" y2="34.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><line x1="454.0" y1="33.0" x2="454.0" y2="37.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M454.0 45.0 L449.9 35.9 L458.1 35.9 z" style="fill:var(--accent)"/><text x="310.0" y="25.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">起点 100，100 + 7 = 107</text><rect x="8.0" y="142.0" width="136.0" height="62.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="18.0" y="164.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">进程 4102</text><text x="18.0" y="189.0" font-size="15" text-anchor="start" style="fill:var(--fg)">「地址 7 加 1」</text><rect x="184.0" y="166.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="202.0" y="188.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">赋值</text><rect x="220.0" y="166.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="238.0" y="188.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">比较</text><rect x="256.0" y="166.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="274.0" y="188.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">跳走</text><rect x="292.0" y="166.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="310.0" y="188.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">加 1</text><rect x="328.0" y="166.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="346.0" y="188.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">跳回</text><rect x="364.0" y="166.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="382.0" y="188.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">打印</text><rect x="400.0" y="166.0" width="36.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="418.0" y="188.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">停机</text><rect x="436.0" y="166.0" width="36.0" height="34.0" rx="0" style="fill:var(--ok);fill-opacity:.14;stroke:var(--ok);stroke-width:2.4"/><text x="454.0" y="188.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0</text><text x="202.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">200</text><text x="454.0" y="218.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">207</text><line x1="145.0" y1="154.0" x2="454.0" y2="154.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><line x1="454.0" y1="153.0" x2="454.0" y2="157.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M454.0 165.0 L449.9 155.9 L458.1 155.9 z" style="fill:var(--ok)"/><text x="310.0" y="145.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">起点 200，200 + 7 = 207</text>
</svg>
<figcaption>图 7　两个进程写的都是「地址 7」。内核给它们不同的起点，于是一个落在 107，一个落在 207。最右边那一格是 n。</figcaption>
</figure>

看图 7 最右边的两格：4101 已经数到 2，4102 刚开始，还是 0。两个 n 在两个地方，谁也碰不到谁。

真的是这样吗？我们写了一个小程序，让它把自己复制成两份，第二份去数到 3，第一份什么都不做，然后各自说出 n 的地址和值：

```
第二份：地址 0x107269298  n = 3
第一份：地址 0x107269298  n = 0
```

地址一模一样，值却不一样。同一个地址，在两个进程里是两个地方。

（真实的内核不是整块地挪，而是把内存切成 4 KB 或 16 KB 的小页，每一页各有各的去处，由一张对照表来查。道理和加起点一样：程序里的地址，都要先换算，才是真正的位置。）

### 越界会怎样

4101 只有 8 格，地址 0 到 7。如果它的代码写错了，要去读地址 8 呢？

内核交给 CPU 的除了起点，还有大小。CPU 换算时发现 8 超出了范围，不会去读，而是立刻报告内核，内核把这个进程停掉。这就是**崩溃**的一种，在 Linux 和 Mac 上常常能看到一句 `Segmentation fault`（段错误）。

看上去很凶，其实是在保护别人：一个程序写错了，坏的只是它自己，隔壁的 4102 照样数它的数。

<details class="pause"><summary>停一下：4101 把地址 7 改成了 100。4102 的 n 会变成 100 吗？</summary>

不会。4101 的起点是 100，它改的是 $100 + 7 = 107$ 号位置。

4102 的 n 在 $200 + 7 = 207$ 号位置，还是原来的值。

不管 4101 写什么地址，只要在 0 到 7 之间，加上起点都落在 100 到 107；超出范围就会被拦下。它没有办法说出「207」这个位置。

</details>

### 顺便说清楚：线程

常和进程一起出现的还有**线程**（thread）。一个进程里可以有好几个指令指针，各走各的，同时照着同一份指令做，这每一路就叫一个线程。

- 两个**进程**：两块内存，两个 n，互相看不见。
- 两个**线程**：一块内存，同一个 n，都能看见，也都能改。

线程之间传东西方便，但一个线程越了界，整个进程一起被停掉。所以 Chrome 这类浏览器把不同的网站放进不同的进程（为了稳，也为了安全）：一个网页崩了，别的网页还在。你在任务管理器里看到浏览器有长长一串，就是这个原因。

## 第八步：一个核，怎么同时跑好几个

现在有两个进程，都想用 CPU。假设 CPU 只有 1 个核心，一次只能做一条指令。你却觉得它们在「同时」跑，这是怎么做到的？

办法是**轮流**。内核规定每人一次最多用多久，这一小段叫**时间片**。时间到了，不管做到哪，都换下一个。（真实的电脑有好几个核心，每个核心都这样轮流。）

还是用玩具来算。时间片定为 4 条指令，每换一次人，假设要花掉 1 条指令的时间：

<figure class="fig">
<svg viewBox="0 0 480 176" role="img" aria-label="一个核轮流执行两个进程的时间线">
<text x="54.0" y="48.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">4101</text><line x1="62.0" y1="56.0" x2="466.0" y2="56.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="54.0" y="84.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">4102</text><line x1="62.0" y1="92.0" x2="466.0" y2="92.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="54.0" y="120.0" font-size="15" text-anchor="end" style="fill:var(--warn)">换人</text><line x1="62.0" y1="128.0" x2="466.0" y2="128.0" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="62.0" y="30.0" width="36.6" height="26.0" rx="3" style="fill:var(--accent)"/><text x="80.8" y="48.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">4 条</text><rect x="99.6" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="109.0" y="66.0" width="36.6" height="26.0" rx="3" style="fill:var(--ok)"/><text x="127.8" y="84.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">4 条</text><rect x="146.6" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="156.0" y="30.0" width="36.6" height="26.0" rx="3" style="fill:var(--accent)"/><text x="174.7" y="48.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">4 条</text><rect x="193.5" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="202.9" y="66.0" width="36.6" height="26.0" rx="3" style="fill:var(--ok)"/><text x="221.7" y="84.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">4 条</text><rect x="240.5" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="249.9" y="30.0" width="36.6" height="26.0" rx="3" style="fill:var(--accent)"/><text x="268.7" y="48.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">4 条</text><rect x="287.5" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="296.9" y="66.0" width="36.6" height="26.0" rx="3" style="fill:var(--ok)"/><text x="315.7" y="84.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">4 条</text><rect x="334.5" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="343.9" y="30.0" width="36.6" height="26.0" rx="3" style="fill:var(--accent)"/><text x="362.7" y="48.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">4 条</text><rect x="381.4" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="390.8" y="66.0" width="36.6" height="26.0" rx="3" style="fill:var(--ok)"/><text x="409.6" y="84.5" font-size="14" text-anchor="middle" style="fill:var(--bg)">4 条</text><rect x="428.4" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="437.8" y="30.0" width="8.4" height="26.0" rx="3" style="fill:var(--accent)"/><rect x="447.2" y="104.0" width="8.4" height="24.0" rx="2" style="fill:var(--warn)"/><rect x="456.6" y="66.0" width="8.4" height="26.0" rx="3" style="fill:var(--ok)"/><line x1="99.6" y1="58.0" x2="99.6" y2="150.0" style="stroke:var(--muted);stroke-width:1.2;stroke-dasharray:3 3;fill:none"/><text x="97.6" y="166.0" font-size="14" text-anchor="start" style="fill:var(--fg)">这一刻内核替 4101 记下：指针 4，比较结果「小于」</text><text x="62.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="466.0" y="20.0" font-size="14" text-anchor="end" style="fill:var(--muted)">43</text><text x="264.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">时间（一格 = 做一条指令）</text>
</svg>
<figcaption>图 8　一个核，每人一次最多做 4 条。任何一个时刻只有一条在动。橙色是换人花掉的时间，一共 9 次。</figcaption>
</figure>

换人的时候最要紧的，是**别忘了做到哪**。看图 8 里的虚线：4101 做完 4 条，被换下来。这时 CPU 的两个小格子里装着它的指针 4、它的比较结果「小于」。4102 马上也要用这两个格子，所以内核先把它们抄下来，记在 4101 的那一行登记里；等轮到 4101 时，再抄回去，从 4 号指令接着做。

4101 对此一无所知。在它看来，自己一直在一条接一条地做。

算一算花了多少时间。两个进程各 17 条，一共 $17 \times 2 = 34$ 条；换了 9 次人，每次 1 条：

$$
34 + 9 \times 1 = 43
$$

花在换人上的是 $9 \div 43 \approx 20.9\%$。时间片越短，换得越勤，浪费越多：每次只做 1 条，要换 33 次，浪费 49.3%；一次给足 17 条，只换 1 次，浪费 2.9%。

那为什么不干脆让一个人做完再换？因为后面的人要等。

### 换成真实的数字

真实的 CPU 上，换一次人大约要 2 μs（有人在 Linux 上拿线程测过，是 1.2–2.2 μs）。时间片记作 $t$，换一次的时间记作 $s$，每一轮里浪费的比例是：

$$
\frac{s}{t + s}
$$

现在的 Linux 在 8 核或更多核的电脑上，默认设定的时间片是 2.8 ms，也就是 2800 μs。代进去：

$$
\frac{2}{2800 + 2} \approx 0.07\%
$$

几乎可以不计。如果把时间片缩到 10 μs，就是 $2 \div (10 + 2) \approx 16.7\%$，六分之一的时间都花在换人上。

再看等待。假设有 10 个进程都在抢这一个核，轮完一圈才回到你，中间要等另外 9 个，大约是 $9 \times (t + s)$：

| 时间片 | 花在换人上 | 等一圈 |
| --- | --- | --- |
| 10 μs | 16.7% | 0.11 ms |
| 100 μs | 2.0% | 0.92 ms |
| 2.8 ms | 0.07% | 25 ms |
| 20 ms | 0.01% | 180 ms |
| 200 ms | 0.001% | 1.8 s |

时间片 200 ms 时，点一下鼠标可能要等 1.8 s 才有反应，这就是「卡」。所以时间片取在中间：长到换人不心疼，短到人觉察不出。Linux 是几 ms，微软的文档说 Windows 大约是 20 ms。

两点补充。第一，电脑有几百个进程，却不会真的几百个一起抢。大多数进程绝大部分时间都在等：等你打字、等网络、等硬盘。等的时候不排队，也不占 CPU。第二，如果有个程序写错了，陷进死循环，也就是第四步的「停一下」里那种一圈圈转、永远不停的情形，它会不会占着 CPU 不放？不会。内核给硬件定时器上了闹钟，时间一到，CPU 被强制交回内核手里，由不得它。所以一个软件卡死了，你还能打开任务管理器把它关掉。

<details class="pause"><summary>停一下：如果时间片是 2 条指令，4101 正好在「比较」之后、「跳走」之前被换下来。内核只记指针、不记比较结果，会出什么事？</summary>

4101 做完 0 号和 1 号。1 号是比较，0 小于 3，比较结果是「小于」。指针是 2。

换成 4102，它也做自己的比较，把同一个「比较结果」格子改成了它自己的结论。

再换回 4101，指针恢复成 2，做「跳走」。这条指令要看比较结果，可格子里装的是 4102 的结论，不是它自己的。4102 得出的也是「小于」，就碰巧没事；要是 4102 早就开始数了，这时正好数完，得出「不小于」，4101 就会莫名其妙地提前跳出循环，打印出一个 0。

所以换人时，寄存器里的东西要**全部**抄下来，一个都不能少。

</details>

## 第九步：关掉之后，什么没了

4101 刚数到 2，你把它关掉了。内核做的事和启动时正好相反：内存收回，留给别人用；编号注销；它打开的文件全部关上。

n = 2 这件事，只写在那格内存里。内存一收回，就没有任何地方还记得它。再启动一次，是一个全新的进程，指针又从 0 号指令开始，第一件事就是把 n 设成 0。

这和程序是怎么结束的没有关系。正常做完、点了关闭、崩溃、被强行停掉、断电，内存都一样会没。

想让它活下来，就要在它还在的时候，抄一份到硬盘上。把程序改成这样：

```python
import os
n = 0
if os.path.exists("n.txt"):
    n = int(open("n.txt").read())
while n < 3:
    n = n + 1
    with open("n.txt", "w") as f:
        f.write(str(n))
print(n)
```

多了两处。开头：如果有 `n.txt` 这个文件，就从里面把 n 读回来。循环里：每加一次 1，就把 n 写进文件。

还是数到 2 时关掉：

<figure class="fig">
<svg viewBox="0 0 480 166" role="img" aria-label="进程关掉前后内存和硬盘各剩下什么">
<text x="10.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">关掉之前</text><text x="10.0" y="44.0" font-size="14" text-anchor="start" style="fill:var(--muted)">内存</text><rect x="10.0" y="52.0" width="96.0" height="56.0" rx="6" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:2"/><text x="58.0" y="86.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">n = 2</text><text x="124.0" y="44.0" font-size="14" text-anchor="start" style="fill:var(--muted)">硬盘</text><rect x="124.0" y="52.0" width="96.0" height="56.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="172.0" y="76.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">n.txt</text><text x="172.0" y="97.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><text x="10.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--fg)">编号 4101</text><text x="10.0" y="156.0" font-size="15" text-anchor="start" style="fill:var(--fg)">指针：做到哪了</text><line x1="228.0" y1="80.0" x2="248.0" y2="80.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M256.0 80.0 L246.9 84.1 L246.9 75.9 z" style="fill:var(--warn)"/><text x="264.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">关掉之后</text><text x="264.0" y="44.0" font-size="14" text-anchor="start" style="fill:var(--muted)">内存</text><rect x="264.0" y="52.0" width="96.0" height="56.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><text x="312.0" y="86.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">收回了</text><text x="378.0" y="44.0" font-size="14" text-anchor="start" style="fill:var(--muted)">硬盘</text><rect x="378.0" y="52.0" width="96.0" height="56.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="426.0" y="76.0" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono);white-space:pre">n.txt</text><text x="426.0" y="97.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><text x="264.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--muted)">编号收回</text><text x="264.0" y="156.0" font-size="15" text-anchor="start" style="fill:var(--muted)">指针没了</text>
</svg>
<figcaption>图 9　数到 2 时关掉。内存里的 n 跟着进程一起没了，硬盘上 <code>n.txt</code> 里的 2 还在。</figcaption>
</figure>

内存里的 2 没了，`n.txt` 里的 2 还在。再运行一次，它一开头就从文件里读到 2，只数了一下就到 3 了。

同一个道理，到处都是：文档写到一半没保存、游戏没存档、网页刷新后填了一半的表单没了，丢的都是只在内存里的那一份。后面会看到，AI 助手的对话也是这样：不存下来，程序一关就忘得干干净净。

### 每次都存，还是攒几次再存

写文件比加 1 慢得多。在同一台电脑上试，写一次这个小文件约 0.1 ms，这点时间 Python 能做上千次加 1。所以很多软件不是每改一下就存，而是隔一阵存一次。

代价是可能丢掉最后一小段。改成数到 20，每 5 次存一次，在数到 13 时关掉：

<figure class="fig">
<svg viewBox="0 0 480 214" role="img" aria-label="每数五次存一次文件，数到十三时关掉，重开后从十接着数">
<line x1="48.0" y1="186.0" x2="470.0" y2="186.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="48.0" y1="186.0" x2="48.0" y2="40.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="40.0" y="191.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="40.0" y="140.0" font-size="14" text-anchor="end" style="fill:var(--muted)">5</text><text x="40.0" y="89.0" font-size="14" text-anchor="end" style="fill:var(--muted)">10</text><text x="40.0" y="58.4" font-size="14" text-anchor="end" style="fill:var(--muted)">13</text><line x1="48.0" y1="135.0" x2="470.0" y2="135.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><line x1="48.0" y1="84.0" x2="470.0" y2="84.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><polyline points="48.0,186.0 67.6,175.8 87.2,165.6 106.8,155.4 126.4,145.2 146.0,135.0 165.6,124.8 185.2,114.6 204.8,104.4 224.4,94.2 244.0,84.0 263.6,73.8 283.2,63.6 302.8,53.4" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><polyline points="146.0,135.0 165.6,135.0 165.6,135.0 185.2,135.0 185.2,135.0 204.8,135.0 204.8,135.0 224.4,135.0 224.4,135.0 244.0,135.0 244.0,84.0 263.6,84.0 263.6,84.0 283.2,84.0 283.2,84.0 302.8,84.0 302.8,84.0 351.8,84.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><circle cx="302.8" cy="53.4" r="5" style="fill:var(--accent)"/><line x1="302.8" y1="40.0" x2="302.8" y2="186.0" style="stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><text x="302.8" y="32.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">关掉</text><line x1="351.8" y1="40.0" x2="351.8" y2="186.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 4;fill:none"/><text x="355.8" y="32.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">重开</text><line x1="351.8" y1="84.0" x2="449.8" y2="33.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><circle cx="351.8" cy="84.0" r="5" style="fill:var(--accent)"/><line x1="302.8" y1="84.0" x2="302.8" y2="53.4" style="stroke:var(--warn);stroke-width:4.5;fill:none"/><circle cx="302.8" cy="53.4" r="5" style="fill:var(--accent)"/><text x="359.8" y="104.0" font-size="14" text-anchor="start" style="fill:var(--accent)">从 10 接着数</text><text x="309.8" y="73.7" font-size="15" text-anchor="start" style="fill:var(--warn)">丢 3</text><text x="169.5" y="98.3" font-size="14" text-anchor="end" style="fill:var(--accent)">内存里的 n</text><text x="173.4" y="159.5" font-size="14" text-anchor="start" style="fill:var(--fg)">文件里的 n</text><text x="175.4" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">做了几次加 1</text><text x="302.8" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">13</text>
</svg>
<figcaption>图 10　蓝线是内存里的 n，深色台阶是文件里存着的 n。关掉那一刻两条线差多少，就丢多少。</figcaption>
</figure>

最近一次存是在 10，所以丢了 $13 - 10 = 3$ 次，重开后从 10 接着数。好处是只写了 2 次文件，每次都存就要写 13 次。

每 5 次存一次，最倒霉是在下一次存之前关掉，丢 4 次。一般地，每 $k$ 次存一次，只要不是正好断在存的那一下，最多丢 $k - 1$ 次。（断在存的那一下会更糟，连上次存好的都可能没了，数据库那一讲会看到。）软件里说「每 5 min 自动保存」，意思就是：最坏丢掉将近 5 min。

### 「写进文件」也要走三站

还有一个坑。代码里写了「写进文件」，那个数并不是马上就躺在硬盘上：

<figure class="fig">
<svg viewBox="0 0 480 148" role="img" aria-label="写文件经过的三站和每一站在进程停掉或断电时会不会丢">
<rect x="6.0" y="26.0" width="134.0" height="58.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.9"/><text x="73.0" y="51.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">程序自己的内存</text><text x="73.0" y="73.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">攒着，还没交出去</text><line x1="142.0" y1="55.0" x2="162.0" y2="55.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M170.0 55.0 L160.9 59.1 L160.9 50.9 z" style="fill:var(--muted)"/><rect x="172.0" y="26.0" width="134.0" height="58.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.9"/><text x="239.0" y="51.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">内核的内存</text><text x="239.0" y="73.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">收下了，等着写</text><line x1="308.0" y1="55.0" x2="328.0" y2="55.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M336.0 55.0 L326.9 59.1 L326.9 50.9 z" style="fill:var(--muted)"/><rect x="338.0" y="26.0" width="134.0" height="58.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.9"/><text x="405.0" y="51.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">硬盘</text><text x="405.0" y="73.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">真的写上了</text><text x="73.0" y="112.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">强行停掉：没了</text><text x="73.0" y="136.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">断电：没了</text><text x="239.0" y="112.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">强行停掉：还在</text><text x="239.0" y="136.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">断电：没了</text><text x="405.0" y="112.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">强行停掉：还在</text><text x="405.0" y="136.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">断电：还在</text>
</svg>
<figcaption>图 11　从写下一个数，到它真的躺在硬盘上，中间有两次交接。走到哪一站，决定了出事时丢不丢。</figcaption>
</figure>

看图 11 从左到右。第一站，数先攒在程序自己的内存里，攒够一批或者文件关上时，才一起交给内核。第二站，内核收下，先放在它的内存里，过一会儿再写。第三站，才是硬盘。

我们试了试：写一个 2，不关文件，马上把程序强行停掉，文件里是 0 字节；写完立刻交给内核，再强行停掉，文件里就有 1 字节。

所以要紧的数据，写完要立刻关上文件（上面代码里的 `with` 就会在这一小段结束时自动关上）。如果连断电都不能丢，还要专门请内核「现在就写到硬盘上」，这个请求叫 `fsync`，数据库就是这么做的。至于写到一半时断了怎么办、两个程序同时改一个文件怎么办，留给数据库那一讲。

<details class="pause"><summary>停一下：你在一个网站上和客服机器人聊天。网站的程序半夜重启了一次。第二天，聊天记录还在吗？</summary>

看它存在哪。

如果程序只把聊天记录放在自己的变量里，重启就是「关掉再开」：旧进程的内存收回，新进程从空的开始，记录没了。

如果每来一句就写进文件或者数据库，新进程启动后能读回来，记录还在。

所以遇到「重启之后丢了」这类问题，第一句要问的是：它原来放在内存里，还是硬盘上？

</details>

## 第十步：进程可以启动另一个进程

谁启动了 4101？前面 `ps` 的结果里，4101 的 PPID 是 3900，也就是 `zsh`，终端窗口里接收你打字的那个程序。**进程是由另一个进程请内核启动的**：启动别人的叫**父进程**，被启动的叫**子进程**。

自己写的程序也能这么做。`main.py` 启动 `count.py`，等它数完，把结果拿回来：

```python
import os, subprocess
print("我是父进程", os.getpid())
p = subprocess.Popen(
    ["python", "count.py"],
    stdout=subprocess.PIPE, text=True)
print("我启动了子进程", p.pid)
words = p.stdout.read().strip()
print("它交回来的话：", words)
print("它结束了，退出码", p.wait())
```

```
$ python main.py
我是父进程 4200
我启动了子进程 4201
它交回来的话： 3
它结束了，退出码 0
```

<figure class="fig">
<svg viewBox="0 0 480 142" role="img" aria-label="父进程启动子进程、收结果、停掉它">
<rect x="8.0" y="40.0" width="160.0" height="92.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="18.0" y="62.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">父进程 4200</text><text x="18.0" y="86.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">main.py</text><text x="18.0" y="114.0" font-size="14" text-anchor="start" style="fill:var(--muted)">有自己的内存</text><rect x="312.0" y="40.0" width="160.0" height="92.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="322.0" y="62.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">子进程 4201</text><text x="322.0" y="86.0" font-size="15" text-anchor="start" style="fill:var(--fg);font-family:var(--mono);white-space:pre">count.py</text><text x="322.0" y="114.0" font-size="14" text-anchor="start" style="fill:var(--muted)">有自己的内存</text><line x1="171.0" y1="60.0" x2="301.0" y2="60.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M309.0 60.0 L299.9 64.1 L299.9 55.9 z" style="fill:var(--accent)"/><text x="240.0" y="52.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">启动它</text><line x1="309.0" y1="88.0" x2="179.0" y2="88.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M171.0 88.0 L180.1 83.9 L180.1 92.1 z" style="fill:var(--ok)"/><text x="240.0" y="80.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">交回结果：3</text><line x1="171.0" y1="116.0" x2="301.0" y2="116.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M309.0 116.0 L299.9 120.1 L299.9 111.9 z" style="fill:var(--warn)"/><text x="240.0" y="108.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">不要了，停掉它</text>
</svg>
<figcaption>图 12　两个进程各有各的内存。它们之间只有这几根箭头，父进程看不见子进程的 n。</figcaption>
</figure>

子进程也是进程，有自己的内存，所以父进程不能直接看它的 n。它们之间能做的，是这样几件事：

- 父进程可以给它递文字，也可以收它打印出来的文字。`count.py` 打印的 3，这次没有上屏幕，而是交到了父进程手里。
- 父进程可以等它结束，拿到一个**退出码**。按习惯，0 是一切正常，别的数是出了问题。
- 父进程不想等了，可以停掉它。

文字具体是从哪个口进、哪个口出，「命令行」那一讲细说。为什么要在意子进程？因为 AI 助手干活就靠它：你让 AI 跑一条命令，就是助手这个程序启动了一个子进程，等它做完，再把它打印的文字拿回来看。

还有一件事容易出乎意料：**父进程没了，子进程不一定跟着没**。我们试了一次，父进程先结束，子进程还在跑，只是换了个「监护人」：

```
原来的父进程 4200，现在的父进程 1
```

1 号是系统开机时启动的第一个进程，没人管的一般都归它（Mac 和 Linux 是这样；Windows 不换监护人，但同样不会顺手停掉子进程）。你以为窗口关了、程序也关了，它可能还在后台好好地跑着。下一步马上就会碰到。

## 第十一步：端口，一个号码只登记给一个进程

有一类程序不是跑完就结束的，它一直开着，等别人来找。网页服务就是这样。Python 自带一个小的，能把当前文件夹变成一个网页：

```
$ python -m http.server 8080
```

8080 是什么？别的程序的数据送到这台电脑时，电脑上有几百个进程，该交给谁？所以约定：数据上写一个号码，叫**端口**，从 0 到 65535。想收数据的进程，先去跟内核说一声：「写着 8080 的，都给我。」这叫**监听** 8080。

内核在表里记一行：8080，进程 4300。以后来一份写着 8080 的数据，查表，交给 4300。

再开一个窗口，把同一条命令又敲了一遍：

```
$ python -m http.server 8080
……（前面几行省略）
OSError: [Errno 48] Address already in use
```

<figure class="fig">
<svg viewBox="0 0 480 188" role="img" aria-label="内核的端口登记表：一个端口只登记给一个进程">
<text x="176.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">内核的端口登记表</text><rect x="176.0" y="28.0" width="128.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="200.0" y="50.0" font-size="14" text-anchor="start" style="fill:var(--muted)">端口</text><text x="254.0" y="50.0" font-size="14" text-anchor="start" style="fill:var(--muted)">进程</text><rect x="176.0" y="100.0" width="128.0" height="38.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.6"/><rect x="176.0" y="62.0" width="128.0" height="38.0" rx="0" style="fill:var(--accent);fill-opacity:.14;stroke:var(--accent);stroke-width:2.2"/><text x="200.0" y="87.0" font-size="16" text-anchor="start" style="fill:var(--accent)">8080</text><text x="254.0" y="87.0" font-size="16" text-anchor="start" style="fill:var(--accent)">4300</text><rect x="8.0" y="56.0" width="118.0" height="48.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="18.0" y="76.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">进程 4300</text><text x="18.0" y="96.0" font-size="14" text-anchor="start" style="fill:var(--fg)">我要 8080</text><line x1="128.0" y1="80.0" x2="165.0" y2="80.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M173.0 80.0 L163.9 84.1 L163.9 75.9 z" style="fill:var(--accent)"/><rect x="8.0" y="130.0" width="118.0" height="48.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="18.0" y="150.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">进程 4301</text><text x="18.0" y="170.0" font-size="14" text-anchor="start" style="fill:var(--fg)">我也要 8080</text><line x1="128.0" y1="154.0" x2="167.6" y2="109.9" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:5 4;fill:none"/><path d="M173.0 104.0 L169.9 113.5 L163.9 108.1 z" style="fill:var(--warn)"/><text x="140.0" y="170.0" font-size="15" text-anchor="start" style="fill:var(--warn)">不行，8080 已被占用</text><text x="472.0" y="60.0" font-size="14" text-anchor="end" style="fill:var(--muted)">外面来的数据</text><rect x="376.0" y="68.0" width="96.0" height="28.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="424.0" y="87.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">送到 8080</text><line x1="374.0" y1="82.0" x2="315.0" y2="82.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M307.0 82.0 L316.1 77.9 L316.1 86.1 z" style="fill:var(--fg)"/>
</svg>
<figcaption>图 13　右边来的数据只写着 8080，内核要靠这张表查出该交给谁，所以一个端口只能有一行。</figcaption>
</figure>

看图 13 右边那支箭头。来的数据上只有一个 8080，没有别的线索。如果表里 8080 有两行，内核就不知道该交给谁了。所以**先到先得，后来的拒绝**。4301 没拿到端口，报错，结束。

这句话的意思就是「地址已被占用」。前面的号码各系统不同：Mac 是 48，Linux 是 98，Windows 是 10048。

（严格说，登记的是「电脑的哪个地址 + 哪个端口」，也有专门的设置能让几个进程共用一个端口。平时遇到的，就是上面这种情况。例外是在 Windows 上连开两份 `http.server`：Python 替它打开了一个这样的设置，第二份常常不报错，也能启动，可数据会交给哪一份就说不准了。换成别的程序，多半就会看到 10048。）

### 找到占着的那个，停掉它

常见的原因不是真有两个程序抢，而是上一次启动的那个还没停：窗口关了，它可能作为没人管的子进程还在后台跑，端口还登记在它名下。

办法有两个。一是换一个号码，比如 8081。二是查出是谁占着，停掉它。Mac 和 Linux 上是这两条命令：

```
$ lsof -i :8080
COMMAND   PID
Python   4300
$ kill 4300
```

第一条问「谁占着 8080」，查到是 4300（输出只留了前两列）；第二条把 4300 停掉。如果浏览器正开着这个网页，它也会被列出来，别停错了：占着端口的是行尾写着 `(LISTEN)` 的那一行。Windows 上，`netstat -ano` 列出全部端口，找写着 `:8080` 的那一行，最后一列就是 PID；然后用 `taskkill /PID 4300 /F` 停掉它。

进程一停，内核把它登记的端口也收回，8080 就空出来了。有时要稍等一会儿才放出来，再试一次就好。

停之前先看清楚是谁。`kill` 是客气地请它结束：程序要是写了收尾的代码，还来得及存盘；没写的话，照样当场就停，没存的一样丢。我们的 `count.py` 就没写。`taskkill /F` 和 `kill -9` 是强行停掉，写了收尾的代码也没有机会跑，结果就是第九步里说的那样。

<details class="pause"><summary>停一下：4300 占着 8080。它崩溃了，没有机会「归还」端口。8080 会一直被占着吗？</summary>

不会。端口登记在内核的表里，不在 4300 自己手里。进程一停，不管是怎么停的，内核都会把它名下的东西收回：内存、编号、端口。

如果端口一直占着，多半是那个进程其实还活着，只是你看不见它的窗口。

</details>

## 第十二步：两台电脑，两份内存

最后把「内存各管各的」再往前推一步。

你登录一个网站，网站的程序给你发一个编号 1868，并且在内存里记下：1868 是你，已经登录。以后你每次请求都带上 1868，它一查就认得你。这份记录叫**会话**。

用的人多了，网站开了两台服务器 A 和 B，运行同样的程序，前面有一个负责分发的程序，把请求轮流分给它们。你登录那次落在 A：

<figure class="fig">
<svg viewBox="0 0 480 188" role="img" aria-label="请求轮流分给两台机器，会话只记在机器 A 的内存里">
<text x="8.0" y="22.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第几次请求</text><text x="196.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><text x="244.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="292.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><text x="340.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><text x="388.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><text x="436.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><rect x="8.0" y="40.0" width="128.0" height="48.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="18.0" y="60.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">机器 A</text><text x="18.0" y="80.0" font-size="14" text-anchor="start" style="fill:var(--fg)">内存里有 1868</text><line x1="150.0" y1="64.0" x2="468.0" y2="64.0" style="stroke:var(--line);stroke-width:1;fill:none"/><rect x="8.0" y="102.0" width="128.0" height="48.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="18.0" y="122.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">机器 B</text><text x="18.0" y="142.0" font-size="14" text-anchor="start" style="fill:var(--fg)">内存里没有</text><line x1="150.0" y1="126.0" x2="468.0" y2="126.0" style="stroke:var(--line);stroke-width:1;fill:none"/><line x1="196.0" y1="30.0" x2="196.0" y2="50.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 3;fill:none"/><circle cx="196" cy="64" r="14" style="fill:var(--accent)"/><path d="M190 64 l4.5 5 l8 -10" style="stroke:var(--bg);stroke-width:2.6;fill:none"/><text x="196.0" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">登录</text><line x1="244.0" y1="30.0" x2="244.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 3;fill:none"/><circle cx="244" cy="126" r="14" style="fill:var(--warn)"/><path d="M239 121 l10 10 M249 121 l-10 10" style="stroke:var(--bg);stroke-width:2.6;fill:none"/><text x="244.0" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">不认得</text><line x1="292.0" y1="30.0" x2="292.0" y2="50.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 3;fill:none"/><circle cx="292" cy="64" r="14" style="fill:var(--accent)"/><path d="M286 64 l4.5 5 l8 -10" style="stroke:var(--bg);stroke-width:2.6;fill:none"/><text x="292.0" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">认得</text><line x1="340.0" y1="30.0" x2="340.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 3;fill:none"/><circle cx="340" cy="126" r="14" style="fill:var(--warn)"/><path d="M335 121 l10 10 M345 121 l-10 10" style="stroke:var(--bg);stroke-width:2.6;fill:none"/><text x="340.0" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">不认得</text><line x1="388.0" y1="30.0" x2="388.0" y2="50.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 3;fill:none"/><circle cx="388" cy="64" r="14" style="fill:var(--accent)"/><path d="M382 64 l4.5 5 l8 -10" style="stroke:var(--bg);stroke-width:2.6;fill:none"/><text x="388.0" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">认得</text><line x1="436.0" y1="30.0" x2="436.0" y2="112.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 3;fill:none"/><circle cx="436" cy="126" r="14" style="fill:var(--warn)"/><path d="M431 121 l10 10 M441 121 l-10 10" style="stroke:var(--bg);stroke-width:2.6;fill:none"/><text x="436.0" y="178.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">不认得</text>
</svg>
<figcaption>图 14　登录落在 A，会话 1868 记在 A 的内存里。轮到 B 的那几次，B 都不认得你。</figcaption>
</figure>

第 2 次请求轮到 B。B 是另一台电脑上的另一个进程，它的内存里从来没有过 1868，只好说：「不认得你，请重新登录。」6 次请求，A 接到 3 次，B 接到 3 次，3 次全都不认得。

程序没有写错，每台单独用都正常。错在把会话记在了一个别人看不见的地方。有两种改法：

- **总把同一个人送到同一台。** 你的请求全去 A，6 次都认得。但是 A 一重启，内存清空，所有落在 A 的人都要重新登录。
- **把会话记在大家都看得到的地方**，比如一个数据库。A 和 B 谁接到都去那里查，6 次都认得，哪台重启也没关系。

第二种更稳，也更常用。它和第九步是同一个道理：要活得比一个进程久的东西，就不要只放在那个进程的内存里。

## 合起来看

一个进程从生到死，手里有过这些东西：

| 东西 | 放在哪 | 进程停了以后 |
| --- | --- | --- |
| 程序文件 | 硬盘 | 还在，可以再启动 |
| 变量，比如 n | 进程自己的内存 | 没了 |
| 做到哪一条（指针） | CPU，换人时由内核代记 | 没了，下次从头开始 |
| 编号 PID | 内核的表 | 收回，下次换一个 |
| 端口 | 内核的表 | 收回，别人可以用 |
| 已经写好的文件 | 硬盘 | 还在 |
| 它启动的子进程 | 是另一个进程 | 不一定跟着停 |

一句话：**内核替进程保管的，进程一停就收回；只有写到硬盘上的留得下来。**

以后遇到「重启之后丢了」「换一台就不认得了」「端口被占用」，都可以先问同一个问题：这样东西，现在归哪个进程，放在哪里？

## 实验里讲了什么

1. **玩具 CPU。** 一条一条地走，看指针怎么跳、n 怎么变；改成数到 10，验证 45 条；再把 4 号指令写错，看死循环。
2. **两份内存。** 换起点、换地址，看同一个「地址 7」落到哪里；越过边界，看进程被停掉。
3. **一个核，几个进程。** 调时间片和换人的代价，看浪费和等待怎么一边少、一边多；点任意一段，看内核替它记下了什么。
4. **关掉再开。** 三种存法，随时关掉，看重开后剩下多少。
5. **端口登记处。** 复现「已被占用」，找到占着的进程，停掉它。
6. **两台机器的会话。** 换三种办法，再让 A 重启一次，看哪几次请求不认得你。

## 和前后两讲的关系

上一讲讲硬件：CPU 算、内存放、硬盘存。这一讲补上了它们之间的那一层：程序怎么被抄进内存、怎么被 CPU 一条条照做、关掉以后留下什么。上一讲的容器，里面跑的也是进程，只是内核让它们看不见箱子外面。

端口已经露了面：数据送到一台电脑以后，靠它找到进程。可是数据怎么从一台电脑走到另一台？这就是下一讲，互联网。

再往后，「命令行」那一讲细说怎么启动程序、怎么把一个程序的输出接到另一个上；「数据库」那一讲接着讲写文件不够用时怎么办；到了 Agent 篇，MCP 的工具常常就是助手启动的子进程；Harness 那一讲里关掉窗口就丢的对话记录，都是这一讲里的东西。

## 延伸阅读

- Remzi H. Arpaci-Dusseau、Andrea C. Arpaci-Dusseau，[Operating Systems: Three Easy Pieces](https://pages.cs.wisc.edu/~remzi/OSTEP/)（免费的操作系统教材，前几章讲进程、轮流用 CPU 和地址换算）
- Linux 手册，[fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html)、[_exit(2)](https://man7.org/linux/man-pages/man2/_exit.2.html)、[fsync(2)](https://man7.org/linux/man-pages/man2/fsync.2.html)（复制进程、进程结束时收回什么、写到硬盘）
- Linux 内核源码，[kernel/sched/fair.c](https://github.com/torvalds/linux/blob/master/kernel/sched/fair.c)（默认时间片的取值写在 `sysctl_sched_base_slice` 那几行）
- Microsoft Learn，[Multitasking](https://learn.microsoft.com/en-us/windows/win32/procthread/multitasking)（Windows 的时间片）
- Eli Bendersky，[Measuring context switching and memory overheads for Linux threads](https://eli.thegreenplace.net/2018/measuring-context-switching-and-memory-overheads-for-linux-threads/)（换一次人要多久的实测）
- Python 文档，[subprocess](https://docs.python.org/3/library/subprocess.html)（启动子进程）
