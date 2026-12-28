---
title: "Git 和 GitHub：代码的时光机与云端仓库"
description: "Git 是装在你电脑上的版本管理工具，GitHub 是存放 Git 仓库、方便协作的网站。用一个只有两个小文件的仓库从头走到尾：三个区域、提交编号是怎么算出来的、分支与合并、冲突、push 被拒绝时发生了什么、Pull Request。13 个提交，每条命令都附上真实输出。"
pubDate: 2026-10-15
updatedDate: 2026-12-28
tags: ["入门", "工具", "Git", "GitHub", "版本管理"]
lab: /labs/git-github/
series: ai-mastery
order: 3
---

<!-- 本文由 labs-src/git-github/toy.py 从 article.src.md 生成，命令输出、哈希和图都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

**Git 是一个软件，GitHub 是一个网站。**

Git 装在你的电脑上。你每说一次「存一下」，它就给文件夹拍一张快照（只拍你交给它管的文件），叫一个**提交**。每个提交有一个由内容算出来的编号，还记着上一个提交的编号，于是所有快照连成一条线，随时能回到任何一张。

GitHub 在云端也存一份同样的快照，再加上多人协作的功能：同步、在线审阅、合并。

这一讲只用一个仓库讲完：文件夹叫 `demo`，里面最多两个小文件，从第一条命令开始，一共 13 个提交，最后变成 GitHub 上的 `your-name/demo`。

## 为什么需要它

没用过版本管理的人，文件夹里往往是这样的：`报告_v2.docx`、`报告_final.docx`、`报告_final_改.docx`、`报告_真的最终版.docx`。哪一版能用、两版差在哪、想退回三天前怎么办，全靠记性。

Git 把这件事做成了工具。它诞生于 2005 年，由 Linux 的作者 Linus Torvalds 带头写成，最初是给开发 Linux 系统的程序员们用的。它不需要联网，所有历史都存在你自己的硬盘上。

GitHub 是后来出现的网站（2018 年被微软收购）。它不是 Git 的一部分，只是一个很好用的存放 Git 仓库的地方。同类的网站还有 GitLab、Bitbucket、Gitee。

## 开始之前：两行设置

Git 要先安装，到官网 git-scm.com 下载。下面的命令都在**终端**里输入。终端是一个用打字来指挥电脑的窗口：macOS 自带，就叫「终端」；Windows 装好 Git 之后会多出一个「Git Bash」，用它就行。

代码框里以 `$` 开头的行是你输入的命令（`$` 本身不用输入），其余的行是电脑的回答。

第一次用 Git，先告诉它你是谁（引号里换成你自己的名字和邮箱）：

```
$ git config --global user.name "your-name"
$ git config --global user.email "you@example.com"
```

这两样会写进你的每一个提交。以后把提交推到公开仓库，邮箱也就公开了；不想公开的话，GitHub 会给每个账号提供一个专用的 noreply 邮箱，填它即可。

## 第一步：把文件夹变成仓库

新建一个文件夹 `demo`，进去，运行 `git init`：

```
$ mkdir demo
$ cd demo
$ git init -b main
Initialized empty Git repository in /Users/your-name/demo/.git/
```

回答的意思是：在 `demo/.git/` 里建好了一个空的仓库。`.git` 是一个隐藏文件夹，Git 要记的所有东西都放在里面。`demo` 里的其他文件和以前一样，照常打开、照常编辑。

`-b main` 是给第一个分支起名叫 main（分支是什么，第八步再讲，现在当成一个名字就行）。不写它的话，名字取决于你装的是哪一份 Git：官方版现在默认叫 master，苹果开发工具自带的那份已经改成了 main。官方也宣布了从 Git 3.0 起默认改成 main，但截至 2026 年 12 月 3.0 还没有发布。GitHub 上新建的仓库用的是 main，所以我们也用 main，明确写出来就不会弄混。

## 第二步：第一个提交，走过三个区域

写第一个文件。下面这条命令的作用是新建 `hello.txt`，里面只有一行 `hello`（用普通的编辑器新建也一样）。`echo` 是「把这句话打出来」，`>` 是「不要打在屏幕上，写进右边这个文件」：

```
$ echo "hello" > hello.txt
```

现在 `demo` 里有了一个文件，但 Git 还没有替你保存它。Git 眼里有三个区域：

- **工作区**：你看得见、能编辑的文件夹。
- **暂存区**：下一张快照的草稿。
- **仓库**：已经拍好的快照，也就是提交。

<figure class="fig">
<svg viewBox="0 0 480 178" role="img" aria-label="刚建好文件：工作区有 hello.txt，暂存区和仓库都是空的">
<rect x="4.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="78.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--warn)">工作区</text><rect x="166.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="240.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--accent)">暂存区</text><rect x="328.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="402.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--ok)">仓库</text><rect x="12.0" y="76.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="21.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="21.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">hello</text><text x="240.0" y="100.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">空</text><text x="402.0" y="100.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">还没有提交</text>
</svg>
<figcaption>图 1　文件刚写好，只在工作区里。橙框表示：工作区里的这份内容和暂存区不一样，还没有 add。</figcaption>
</figure>

用 `git status` 问 Git 现在是什么情况。这是最常用的一条命令，不确定的时候就运行它：

```
$ git status
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	hello.txt

nothing added to commit but untracked files present (use "git add" to track)
```

`Untracked files` 的意思是「有个文件我没管过」。它也告诉了你下一步该做什么：`git add`。

照做：

```
$ git add hello.txt
$ git status
On branch main

No commits yet

Changes to be committed:
  (use "git rm --cached <file>..." to unstage)
	new file:   hello.txt
```

<figure class="fig">
<svg viewBox="0 0 480 178" role="img" aria-label="git add 之后暂存区里也有了 hello.txt">
<rect x="4.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="78.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--warn)">工作区</text><rect x="166.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="240.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--accent)">暂存区</text><rect x="328.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="402.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--ok)">仓库</text><rect x="12.0" y="76.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="21.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="21.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><rect x="174.0" y="76.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="183.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="183.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--accent);font-family:var(--mono)">hello</text><text x="402.0" y="100.0" font-size="16" text-anchor="middle" style="fill:var(--muted)">还没有提交</text><line x1="78.0" y1="32.0" x2="232.0" y2="32.0" style="stroke:var(--accent);stroke-width:2.4"/><path d="M240.0 32.0L231.0 27.7L231.0 36.3z" style="fill:var(--accent)"/><text x="159.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono)">git add hello.txt</text>
</svg>
<figcaption>图 2　和上一张比，只多了中间那张蓝框卡片：<code>git add</code> 把文件此刻的内容抄了一份到暂存区。蓝框表示：暂存区里的这份内容和最新的提交不一样，等着提交。</figcaption>
</figure>

`git add` 没有输出，没有输出就是成功了。再看 `git status`，`hello.txt` 换到了 `Changes to be committed`（等着提交的改动）下面。

草稿准备好了，拍第一张快照。`-m` 后面是说明，写给以后的自己看：

```
$ git commit -m "加入 hello.txt"
[main (root-commit) 5bdc07e] 加入 hello.txt
 1 file changed, 1 insertion(+)
 create mode 100644 hello.txt
```

<figure class="fig">
<svg viewBox="0 0 480 178" role="img" aria-label="git commit 之后仓库里有了第 1 个提交">
<rect x="4.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="78.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--warn)">工作区</text><rect x="166.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="240.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--accent)">暂存区</text><rect x="328.0" y="42.0" width="148.0" height="132.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="402.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--ok)">仓库</text><rect x="12.0" y="76.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="21.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="21.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><rect x="174.0" y="76.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="183.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="183.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><circle cx="352.0" cy="89.0" r="11.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="352.0" y="93.0" font-size="12.3" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="370.0" y="94.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">5bdc07e</text><rect x="336.0" y="106.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="345.0" y="126.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="345.0" y="146.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><line x1="240.0" y1="32.0" x2="394.0" y2="32.0" style="stroke:var(--ok);stroke-width:2.4"/><path d="M402.0 32.0L393.0 27.7L393.0 36.3z" style="fill:var(--ok)"/><text x="321.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">git commit</text>
</svg>
<figcaption>图 3　右边多了第 1 个提交（绿框），编号 5bdc07e。三个区域里的内容一模一样，所以左边没有橙框，中间也没有蓝框。</figcaption>
</figure>

读一下回答的第一行：`[main (root-commit) 5bdc07e]`。

- `main`：提交到了 main 分支。
- `root-commit`：这是整个仓库的第一个提交，前面没有别的提交。
- `5bdc07e`：这个提交的编号。它是怎么来的，第五步会一个 byte 一个 byte 地算。

再问一次状态：

```
$ git status
On branch main
nothing to commit, working tree clean
```

「没有东西要提交，工作区是干净的。」注意图 3 里的暂存区**没有被清空**，它里面还是那份 `hello.txt`。那 Git 凭什么说「没有东西要提交」？因为 `git status` 其实做了两次对比：

1. 暂存区和最新的提交比：不一样的，就是「等着提交的改动」。
2. 工作区和暂存区比：不一样的，就是「还没放进暂存区的改动」。

现在三个区域内容相同，两次对比都没有差别，所以是干净的。

## 第三步：第二个提交，暂存区有什么用

接着干活。给 `hello.txt` 加上第二行 `world`；同时新建一个 `README.md`（仓库的说明书，GitHub 会把它显示在仓库首页），只写了标题 `# demo`，还没写完。

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="改了 hello.txt 又新建了 README.md，两处改动都在工作区">
<rect x="4.0" y="42.0" width="148.0" height="186.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="78.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--warn)">工作区</text><rect x="166.0" y="42.0" width="148.0" height="186.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="240.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--accent)">暂存区</text><rect x="328.0" y="42.0" width="148.0" height="186.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="402.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--ok)">仓库</text><rect x="12.0" y="76.0" width="132.0" height="72.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="21.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="21.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><text x="21.0" y="136.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">world</text><rect x="12.0" y="156.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="21.0" y="176.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">README.md</text><text x="21.0" y="196.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)"># demo</text><rect x="174.0" y="76.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="183.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="183.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><circle cx="352.0" cy="89.0" r="11.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="352.0" y="93.0" font-size="12.3" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="370.0" y="94.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">5bdc07e</text><rect x="336.0" y="106.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="345.0" y="126.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="345.0" y="146.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text>
</svg>
<figcaption>图 4　看左边两张橙框卡片：hello.txt 多了一行，README.md 是新文件。中间和右边都没有变。</figcaption>
</figure>

想看自己到底改了哪几行，用 `git diff`。它比的是工作区和暂存区：

```
$ git diff
diff --git a/hello.txt b/hello.txt
index ce01362..94954ab 100644
--- a/hello.txt
+++ b/hello.txt
@@ -1 +1,2 @@
 hello
+world
```

这种格式叫 diff，以后在 GitHub 上、在 AI 编程工具里会天天见到。只要看懂最后几行：

- 开头是空格的行没变：`hello`。
- 开头是 `+` 的行是新加的：`world`。
- 开头是 `-` 的行是删掉的，这次没有。

`README.md` 没有出现，因为它还没被 add 过，暂存区里没有它，没有东西可比。

现在的问题是：`hello.txt` 改好了，`README.md` 还是半成品。我们只想提交前一个。这就是暂存区的用处：**挑选这次要提交哪些改动。** 只 add 一个文件：

```
$ git add hello.txt
$ git status
On branch main
Changes to be committed:
  (use "git restore --staged <file>..." to unstage)
	modified:   hello.txt

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	README.md
```

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="只把 hello.txt 放进暂存区">
<rect x="4.0" y="42.0" width="148.0" height="186.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="78.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--warn)">工作区</text><rect x="166.0" y="42.0" width="148.0" height="186.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="240.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--accent)">暂存区</text><rect x="328.0" y="42.0" width="148.0" height="186.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="402.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--ok)">仓库</text><rect x="12.0" y="76.0" width="132.0" height="72.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="21.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="21.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><text x="21.0" y="136.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">world</text><rect x="12.0" y="156.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="21.0" y="176.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">README.md</text><text x="21.0" y="196.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)"># demo</text><rect x="174.0" y="76.0" width="132.0" height="72.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="183.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="183.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><text x="183.0" y="136.0" font-size="14" text-anchor="start" style="fill:var(--accent);font-family:var(--mono)">world</text><circle cx="352.0" cy="89.0" r="11.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="352.0" y="93.0" font-size="12.3" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="370.0" y="94.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">5bdc07e</text><rect x="336.0" y="106.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="345.0" y="126.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="345.0" y="146.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><line x1="78.0" y1="32.0" x2="232.0" y2="32.0" style="stroke:var(--accent);stroke-width:2.4"/><path d="M240.0 32.0L231.0 27.7L231.0 36.3z" style="fill:var(--accent)"/><text x="159.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent);font-family:var(--mono)">git add hello.txt</text>
</svg>
<figcaption>图 5　暂存区里的 hello.txt 换成了两行的版本。README.md 没有 add，仍然只在工作区。</figcaption>
</figure>

提交：

```
$ git commit -m "加上第二行 world"
[main a3a29af] 加上第二行 world
 1 file changed, 1 insertion(+)
```

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="第 2 个提交只包含 hello.txt 的新内容">
<rect x="4.0" y="42.0" width="148.0" height="246.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="78.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--warn)">工作区</text><rect x="166.0" y="42.0" width="148.0" height="246.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="240.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--accent)">暂存区</text><rect x="328.0" y="42.0" width="148.0" height="246.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="402.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--ok)">仓库</text><rect x="12.0" y="76.0" width="132.0" height="72.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="21.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="21.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><text x="21.0" y="136.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">world</text><rect x="12.0" y="156.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="21.0" y="176.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">README.md</text><text x="21.0" y="196.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)"># demo</text><rect x="174.0" y="76.0" width="132.0" height="72.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="183.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="183.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><text x="183.0" y="136.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">world</text><circle cx="352.0" cy="89.0" r="11.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="352.0" y="93.0" font-size="12.3" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><text x="370.0" y="94.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">a3a29af</text><rect x="336.0" y="106.0" width="132.0" height="72.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="345.0" y="126.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="345.0" y="146.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><text x="345.0" y="166.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">world</text><circle cx="352.0" cy="203.0" r="11.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="352.0" y="207.0" font-size="12.3" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="370.0" y="208.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">5bdc07e</text><rect x="336.0" y="220.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="345.0" y="240.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="345.0" y="260.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><line x1="240.0" y1="32.0" x2="394.0" y2="32.0" style="stroke:var(--ok);stroke-width:2.4"/><path d="M402.0 32.0L393.0 27.7L393.0 36.3z" style="fill:var(--ok)"/><text x="321.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">git commit</text>
</svg>
<figcaption>图 6　仓库里多了第 2 个提交，第 1 个原样留着。README.md 不在任何一个提交里。</figcaption>
</figure>

看图 6 右边：第 2 个提交里是整份 `hello.txt`，不是只有新加的那一行。**提交存的是快照，不是改动。** 平时看到的「改了哪几行」，是 Git 拿前后两张快照当场比出来的。

<details class="pause"><summary>停一下：add 之后、commit 之前，你又给 hello.txt 加了第三行，这时候直接 commit，提交里有第三行吗？</summary>

没有。`git add` 做的事是把文件**那一刻**的内容抄进暂存区，之后你在工作区里再改，暂存区里的那一份不会跟着变。`git commit` 只看暂存区，所以提交里只有两行。

这时运行 `git status`，会看到 `hello.txt` 同时出现在两个标题下面：暂存区和最新提交不同（第二行等着提交），工作区和暂存区也不同（第三行还没暂存）。想把第三行也带上，再 `git add hello.txt` 一次。

</details>

## 第四步：回到过去

看看有哪些提交，新的在上面：

```
$ git log --oneline
a3a29af (HEAD -> main) 加上第二行 world
5bdc07e 加入 hello.txt
```

最新一行括号里的 `HEAD -> main` 表示「你现在在 main 上」，第八步会讲到。

想看某个文件在旧提交里的样子，写「编号:文件名」：

```
$ git show 5bdc07e:hello.txt
hello
```

只有一行，是第 1 个提交时的内容。这条命令只是给你看，什么都没改。

想真的把旧内容拿回来用，用 `git restore`，`--source` 后面写从哪个提交里取。下面第二条命令 `cat` 和 Git 无关，作用是把文件内容打印到屏幕上，用来看一眼结果：

```
$ git restore --source=5bdc07e hello.txt
$ cat hello.txt
hello
```

<figure class="fig">
<svg viewBox="0 0 480 292" role="img" aria-label="从第 1 个提交里取回旧的 hello.txt">
<rect x="4.0" y="42.0" width="148.0" height="246.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="78.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--warn)">工作区</text><rect x="166.0" y="42.0" width="148.0" height="246.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="240.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--accent)">暂存区</text><rect x="328.0" y="42.0" width="148.0" height="246.0" rx="8" style="fill:var(--paper);stroke:var(--line);stroke-width:1.6"/><text x="402.0" y="64.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--ok)">仓库</text><rect x="12.0" y="76.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="21.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="21.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">hello</text><rect x="12.0" y="136.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2.2"/><text x="21.0" y="156.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">README.md</text><text x="21.0" y="176.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)"># demo</text><rect x="174.0" y="76.0" width="132.0" height="72.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="183.0" y="96.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="183.0" y="116.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><text x="183.0" y="136.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">world</text><circle cx="352.0" cy="89.0" r="11.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="352.0" y="93.0" font-size="12.3" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><text x="370.0" y="94.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">a3a29af</text><rect x="336.0" y="106.0" width="132.0" height="72.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="345.0" y="126.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="345.0" y="146.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><text x="345.0" y="166.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">world</text><circle cx="352.0" cy="203.0" r="11.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="352.0" y="207.0" font-size="12.3" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="370.0" y="208.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">5bdc07e</text><rect x="336.0" y="220.0" width="132.0" height="52.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2.2"/><text x="345.0" y="240.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="345.0" y="260.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">hello</text><line x1="402.0" y1="32.0" x2="86.0" y2="32.0" style="stroke:var(--warn);stroke-width:2.4"/><path d="M78.0 32.0L87.0 36.3L87.0 27.7z" style="fill:var(--warn)"/><text x="240.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--warn);font-family:var(--mono)">git restore --source=5bdc07e</text>
</svg>
<figcaption>图 7　箭头反过来了：从第 1 个提交里取出旧内容，写回工作区。hello.txt 又变成橙框，因为它和暂存区里两行的版本不一样了。仓库里的两个提交都没有动。</figcaption>
</figure>

工作区里的 `hello.txt` 变回了一行。第 2 个提交没有消失，还在仓库里。这一步其实就是一次普通的编辑，只不过内容来自旧快照。

我们只是试试，现在把它变回两行。不写 `--source` 时，`git restore` 从暂存区取内容，那里还是两行的版本：

```
$ git restore hello.txt
$ cat hello.txt
hello
world
```

有一点要小心：`git restore` 会直接盖掉工作区里的内容。如果你改了半天还没有 add，也没有 commit，盖掉之后 Git 也找不回来，因为它从来没有存过。**提交过的东西才安全。**

## 第五步：编号是怎么算出来的

`5bdc07e` 这样的编号不是按顺序发的，也不是随机的，是从内容**算**出来的。先看最简单的情况：Git 怎么给一个文件的内容算编号。

算编号用的是**哈希函数**：不管送进去多长的内容，都算出一个固定长度的数；内容一样，结果一定一样。Git 用的哈希函数叫 SHA-1，结果是 40 位 16 进制数。平时写数用十进制，每一位有 0–9 十种写法；16 进制每一位有 16 种：0–9 用完以后，接着用 a、b、c、d、e、f 表示 10–15。

送进去的内容是什么？在电脑里，文件就是一串 **byte**，每个 byte 是 0–255 之间的一个数，正好写成两位 16 进制（$16 \times 16 = 256$ 种）。比如字母 `h` 存成 104，因为 $104 = 6 \times 16 + 8$，所以写成 `68`。

拿第 1 个提交里的 `hello.txt` 来数。文件里是 `hello` 加一个换行：

- `h`、`e`、`l`、`l`、`o`：5 个 byte（一个英文字母占 1 个 byte）。
- 换行，写作 `\n`：1 个 byte。

一共 $5 + 1 = 6$ 个 byte。Git 不直接拿这 6 个 byte 去算，它先在前面加一段头部：单词 `blob`（意思是「一份文件内容」）、一个空格、内容的长度 `6`、一个值为 0 的 byte（写作 `\0`，表示头部到此为止）。头部的长度是：

$$
4 + 1 + 1 + 1 = 7
$$

头部 7 个 byte 加上内容 6 个 byte，一共 13 个 byte，送进 SHA-1：

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="13 个 byte 送进 SHA-1 得到 40 位哈希">
<rect x="2.0" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="19.3" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted);font-family:var(--mono)">b</text><text x="19.3" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">62</text><rect x="38.5" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="55.8" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted);font-family:var(--mono)">l</text><text x="55.8" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">6c</text><rect x="75.0" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="92.3" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted);font-family:var(--mono)">o</text><text x="92.3" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">6f</text><rect x="111.5" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="128.8" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted);font-family:var(--mono)">b</text><text x="128.8" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">62</text><rect x="148.0" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="165.3" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted);font-family:var(--mono)">␣</text><text x="165.3" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">20</text><rect x="184.5" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="201.8" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted);font-family:var(--mono)">6</text><text x="201.8" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">36</text><rect x="221.0" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="238.3" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--muted);font-family:var(--mono)">\0</text><text x="238.3" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">00</text><rect x="257.5" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="274.8" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">h</text><text x="274.8" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">68</text><rect x="294.0" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="311.3" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">e</text><text x="311.3" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">65</text><rect x="330.5" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="347.8" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">l</text><text x="347.8" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">6c</text><rect x="367.0" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="384.3" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">l</text><text x="384.3" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">6c</text><rect x="403.5" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="420.8" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">o</text><text x="420.8" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">6f</text><rect x="440.0" y="2.0" width="34.5" height="48.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="457.3" y="22.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">\n</text><text x="457.3" y="42.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">0a</text><text x="129.8" y="74.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">头部 7 byte</text><text x="367.0" y="74.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">文件内容 6 byte</text><line x1="240.0" y1="84.0" x2="240.0" y2="105.6" style="stroke:var(--muted);stroke-width:2"/><path d="M240.0 112.0L243.5 104.8L236.5 104.8z" style="fill:var(--muted)"/><rect x="190.0" y="114.0" width="100.0" height="32.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="240.0" y="136.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">SHA-1</text><line x1="240.0" y1="148.0" x2="240.0" y2="169.6" style="stroke:var(--muted);stroke-width:2"/><path d="M240.0 176.0L243.5 168.8L236.5 168.8z" style="fill:var(--muted)"/><text x="240" y="198" font-size="18" text-anchor="middle" textLength="456" lengthAdjust="spacing" style="font-family:var(--mono);fill:var(--muted)"><tspan font-weight="700" style="fill:var(--ok)">ce01362</tspan>5030ba8dba906f756967f9e9ca394464a</text>
</svg>
<figcaption>图 8　上排每格是一个 byte：大字是字符，小字是它的 16 进制值。灰色 7 格是 Git 加的头部，后面 6 格是文件内容。最下面是算出来的 40 位编号，绿色是平时显示的前 7 位。</figcaption>
</figure>

自己验证一下。`shasum` 是 macOS 自带的计算器，默认算的就是 SHA-1（Linux 上常用的是 `sha1sum`），它完全不知道 Git 的存在。把这 13 个 byte 原样交给它，再和 Git 自己算的比。`printf` 和 `echo` 一样是把字打出来，只是能写 `\0`、`\n` 这样的特殊 byte；竖线 `|` 的意思是「左边打出来的东西不上屏幕，直接交给右边的命令」；`git hash-object --stdin` 是「给交过来的内容算编号」：

```
$ printf 'blob 6\0hello\n' | shasum
ce013625030ba8dba906f756967f9e9ca394464a  -
$ echo "hello" | git hash-object --stdin
ce013625030ba8dba906f756967f9e9ca394464a
```

一模一样。你在自己的电脑上做，得到的也一定是 `ce01362…`，因为内容相同，编号就相同。第二步里运行 `git add` 时，Git 就已经算出了这个编号，并用它当文件名把内容存进了 `.git`（前两位当文件夹名，后 38 位当文件名）。那时候如果让电脑列出 `.git/objects` 里的所有文件，会看到只有这一个：

```
$ find .git/objects -type f
.git/objects/ce/013625030ba8dba906f756967f9e9ca394464a
```

### 改一个字母会怎样

把 `hello` 改成 `Hello`，只差一个字母：

```
$ echo "Hello" | git hash-object --stdin
e965047ad7c57865823c7d992b1d046ea66edf78
```

和原来的 `ce01362…` 逐位对比，40 位里有 38 位不同。剩下 2 位相同只是碰巧：每一位有 16 种可能，随便两个编号平均也会有 $40 \div 16 = 2.5$ 位撞上。

所以编号像内容的**指纹**：内容变一点，编号就面目全非；编号一样，就可以认定内容一样。会不会有两份不同的内容碰巧撞上同一个编号？40 位、每位 16 种，一共有

$$
16^{40} = (2^4)^{40} = 2^{160} \approx 1.46 \times 10^{48}
$$

种编号，碰巧撞上的机会小到可以不考虑。

平时只写前 7 位，是因为 7 位已经够区分一个小仓库里的东西了：

$$
16^{7} = 268,435,456
$$

约 2.7 亿种。仓库很大时，Git 会自动多显示几位。

<details class="pause"><summary>停一下：把 hello.txt 复制一份叫 copy.txt，两个文件都 add，Git 会存几份内容？</summary>

一份。回头看图 8 里的 13 个 byte：里面有内容和长度，**没有文件名**。两个文件内容相同，送进 SHA-1 的 byte 就相同，编号都是 `ce01362…`。Git 发现这个编号已经存过，就不再存第二份。

那文件名记在哪里？记在下一步要讲的「目录」里。

</details>

## 第六步：一个提交里有什么

文件内容有了编号，提交呢？让 Git 把第 1 个提交原样打印出来：

```
$ git cat-file -p 5bdc07e
tree aaa96ced2d9a1c8e72c56b253a0e2fe78393feb7
author your-name <you@example.com> 1767578400 +0800
committer your-name <you@example.com> 1767578400 +0800

加入 hello.txt
```

一个提交就是这么几行字，一共 171 个 byte：

- `tree aaa96ce…`：这张快照里整个文件夹的编号。
- `author` 和 `committer`：谁写的、谁提交的，后面的 `1767578400` 是时间，表示从 1970 年 1 月 1 日算起的第几秒，`+0800` 是北京时间的时区。
- 空一行，然后是你写的说明。

`tree` 指向的是**目录**：一张「文件名 → 内容编号」的表。打开它看（`5bdc07e^{tree}` 的意思是「提交 5bdc07e 指向的那个目录」）：

```
$ git cat-file -p 5bdc07e^{tree}
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	hello.txt
```

`hello.txt` 对应的正是刚才算出的 `ce01362…`。前面的 `100644` 表示这是一个普通文件。

提交自己的编号怎么算？和文件一模一样的办法：在这 171 个 byte 前面加上头部 `commit 171\0`，送进 SHA-1，得到 `5bdc07e…`。

再看第 2 个提交：

```
$ git cat-file -p a3a29af
tree b2ebf159fb11cd612e1c3e62636be14ce60424ad
parent 5bdc07ef8cc6f3a7b7305f106859532b5c7177ae
author your-name <you@example.com> 1767579000 +0800
committer your-name <you@example.com> 1767579000 +0800

加上第二行 world
```

比第 1 个多了一行 `parent`，后面正是第 1 个提交的编号。**每个提交都写着上一个提交是谁**，快照就是这样连成一条线的。

把两个提交里的编号画成箭头：

<figure class="fig">
<svg viewBox="0 0 480 280" role="img" aria-label="两个提交各自指向目录，目录指向文件内容，第 2 个提交还指向第 1 个">
<text x="72.0" y="18.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--ok)">提交</text><text x="240.0" y="18.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--fg)">目录</text><text x="408.0" y="18.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--fg)">文件内容</text><rect x="4.0" y="30.0" width="136.0" height="92.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="13.0" y="50.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">5bdc07e</text><text x="13.0" y="70.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">tree aaa96ce</text><text x="13.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">名字和时间</text><text x="13.0" y="110.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">加入 hello.txt</text><rect x="172.0" y="30.0" width="136.0" height="72.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="181.0" y="50.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">aaa96ce</text><text x="181.0" y="70.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="181.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">→ ce01362</text><rect x="340.0" y="30.0" width="136.0" height="52.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="349.0" y="50.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">ce01362</text><text x="349.0" y="70.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">hello</text><line x1="143.0" y1="65.0" x2="162.6" y2="65.0" style="stroke:var(--muted);stroke-width:2"/><path d="M169.0 65.0L161.8 61.5L161.8 68.5z" style="fill:var(--muted)"/><line x1="311.0" y1="65.0" x2="330.6" y2="65.0" style="stroke:var(--muted);stroke-width:2"/><path d="M337.0 65.0L329.8 61.5L329.8 68.5z" style="fill:var(--muted)"/><rect x="4.0" y="162.0" width="136.0" height="112.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="13.0" y="182.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">a3a29af</text><text x="13.0" y="202.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">tree b2ebf15</text><text x="13.0" y="222.0" font-size="14" text-anchor="start" style="fill:var(--ok);font-family:var(--mono)">parent 5bdc07e</text><text x="13.0" y="242.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">名字和时间</text><text x="13.0" y="262.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">加上第二行 world</text><rect x="172.0" y="162.0" width="136.0" height="72.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="181.0" y="182.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">b2ebf15</text><text x="181.0" y="202.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">hello.txt</text><text x="181.0" y="222.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">→ 94954ab</text><rect x="340.0" y="162.0" width="136.0" height="72.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="349.0" y="182.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--fg);font-family:var(--mono)">94954ab</text><text x="349.0" y="202.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">hello</text><text x="349.0" y="222.0" font-size="14" text-anchor="start" style="fill:var(--fg);font-family:var(--mono)">world</text><line x1="143.0" y1="197.0" x2="162.6" y2="197.0" style="stroke:var(--muted);stroke-width:2"/><path d="M169.0 197.0L161.8 193.5L161.8 200.5z" style="fill:var(--muted)"/><line x1="311.0" y1="197.0" x2="330.6" y2="197.0" style="stroke:var(--muted);stroke-width:2"/><path d="M337.0 197.0L329.8 193.5L329.8 200.5z" style="fill:var(--muted)"/><line x1="72.0" y1="159.0" x2="72.0" y2="133.0" style="stroke:var(--ok);stroke-width:2.4"/><path d="M72.0 125.0L67.7 134.0L76.3 134.0z" style="fill:var(--ok)"/><text x="84.0" y="148.0" font-size="15" text-anchor="start" style="fill:var(--ok)">上一个提交</text>
</svg>
<figcaption>图 9　每张卡片是 Git 存的一个对象，第一行是它的编号。横向看：提交指向目录，目录指向内容。看绿色箭头：第 2 个提交里还写着第 1 个提交的编号。</figcaption>
</figure>

顺着图可以把编号的来历说完整：内容决定内容的编号；内容的编号写在目录里，决定目录的编号；目录的编号、上一个提交的编号、你的名字、时间、说明写在提交里，决定提交的编号。

<details class="pause"><summary>停一下：你照着这一讲做一遍，得到的第 1 个提交的编号会是 5bdc07e 吗？</summary>

几乎不会。提交里写着名字、邮箱和时间，你的名字和提交时间跟这里不同，那几行字就不同，算出来的编号也不同。

但是 `ce01362…`（内容的编号）和 `aaa96ce…`（目录的编号）会相同，因为它们只由文件内容和文件名决定，里面没有名字和时间。

</details>

## 第七步：改一个旧提交，后面全变

假设有人想偷偷改历史：把第 1 个提交里的 `hello` 换成 `Hello`，第 2、第 3 个提交的文件都不动。（第 3 个提交下一步才会做，这里先借来用，它的编号是 `89eb15b`。）一步一步看会牵动什么：

1. 第 1 个提交的文件内容变了，内容编号从 `ce01362` 变成 `e965047`。
2. 目录里写着内容编号，所以目录的编号从 `aaa96ce` 变成 `8c3c7fb`。
3. 提交里写着目录的编号，所以第 1 个提交从 `5bdc07e` 变成 `4c12371`。
4. 第 2 个提交的文件没动，目录编号还是 `b2ebf15`。但它的 `parent` 一行写着第 1 个提交的编号，这一行变了，所以它从 `a3a29af` 变成 `eb6c41e`。
5. 第 3 个提交的 `parent` 又写着第 2 个的编号，也跟着变，从 `89eb15b` 变成 `fd02f83`。

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="改动第 1 个提交后三个提交的编号全部改变">
<text x="4.0" y="14.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">原来：第 1 个提交里是 hello</text><rect x="4.0" y="24.0" width="148.0" height="72.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="13.0" y="44.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">1  5bdc07e</text><text x="13.0" y="64.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">tree aaa96ce</text><text x="13.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">没有 parent</text><rect x="166.0" y="24.0" width="148.0" height="72.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="175.0" y="44.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">2  a3a29af</text><text x="175.0" y="64.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">tree b2ebf15</text><text x="175.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">parent 5bdc07e</text><line x1="165.0" y1="38.0" x2="159.4" y2="38.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M153.0 38.0L160.2 41.5L160.2 34.5z" style="fill:var(--muted)"/><rect x="328.0" y="24.0" width="148.0" height="72.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:2"/><text x="337.0" y="44.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--ok);font-family:var(--mono)">3  89eb15b</text><text x="337.0" y="64.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">tree 0b905fe</text><text x="337.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">parent a3a29af</text><line x1="327.0" y1="38.0" x2="321.4" y2="38.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M315.0 38.0L322.2 41.5L322.2 34.5z" style="fill:var(--muted)"/><text x="4.0" y="142.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">改动：第 1 个提交里换成 Hello</text><rect x="4.0" y="152.0" width="148.0" height="72.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="13.0" y="172.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--warn);font-family:var(--mono)">1  4c12371</text><text x="13.0" y="192.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">tree 8c3c7fb</text><text x="13.0" y="212.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">没有 parent</text><rect x="166.0" y="152.0" width="148.0" height="72.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="175.0" y="172.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--warn);font-family:var(--mono)">2  eb6c41e</text><text x="175.0" y="192.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">tree b2ebf15</text><text x="175.0" y="212.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">parent 4c12371</text><line x1="165.0" y1="166.0" x2="159.4" y2="166.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M153.0 166.0L160.2 169.5L160.2 162.5z" style="fill:var(--muted)"/><rect x="328.0" y="152.0" width="148.0" height="72.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="337.0" y="172.0" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--warn);font-family:var(--mono)">3  fd02f83</text><text x="337.0" y="192.0" font-size="14" text-anchor="start" style="fill:var(--muted);font-family:var(--mono)">tree 0b905fe</text><text x="337.0" y="212.0" font-size="14" text-anchor="start" style="fill:var(--warn);font-family:var(--mono)">parent eb6c41e</text><line x1="327.0" y1="166.0" x2="321.4" y2="166.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M315.0 166.0L322.2 169.5L322.2 162.5z" style="fill:var(--muted)"/>
</svg>
<figcaption>图 10　橙色是变了的编号。第 1 个提交变，是因为 tree 变了；第 2、第 3 个的 tree 没变，变的是 parent 那一行，编号还是跟着全变。</figcaption>
</figure>

这就是「历史没法悄悄改」的意思：不是不能改，而是动了一处，从它往后的每一个编号都会变。任何人手里只要有一份旧的副本，比一下最后一个编号，就知道有没有被动过。

反过来也提醒一件事：已经推送给别人的提交不要再去改写。你这边编号全变了，别人那边还是旧的，两份历史就对不上了。

这套办法的可靠程度取决于哈希函数。2017 年，研究人员造出了两份内容不同、SHA-1 却相同的 PDF，说明 SHA-1 可以被人**故意**撞上（和「碰巧」是两回事，要花极大的计算量）。Git 从 2.13 版起换用了加固过的 SHA-1，能识别这种攻击；官方还计划从 Git 3.0 起，让新仓库默认改用更强的 SHA-256。到那时编号会从 40 位变成 64 位，这一步讲的道理一点不变。

## 第八步：分支，一个会往前走的名字

现在来写完 `README.md`。它还是半成品，最好不要影响 main 上能用的版本。开一个**分支**（`README.md` 还没有交给 Git 管，切换分支时会原样留在工作区里）：

```
$ git switch -c readme
Switched to a new branch 'readme'
$ git branch -v
  main   a3a29af 加上第二行 world
* readme a3a29af 加上第二行 world
```

`git switch -c readme` 的意思是新建（create）一个叫 readme 的分支，并切换过去。`git branch -v` 列出所有分支：两个分支后面的编号是**同一个** `a3a29af`。

<figure class="fig">
<svg viewBox="0 0 480 114" role="img" aria-label="main 和 readme 两个标签贴在同一个提交上">
<line x1="225.0" y1="92.0" x2="152.4" y2="92.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M146.0 92.0L153.2 95.5L153.2 88.5z" style="fill:var(--muted)"/><circle cx="130.0" cy="92.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="130.0" y="97.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="130.0" y="70.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">5bdc07e</text><circle cx="240.0" cy="92.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="240.0" y="97.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><text x="240.0" y="70.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">a3a29af</text><rect x="215.1" y="31.0" width="49.7" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="240.0" y="46.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">main</text><rect x="206.7" y="5.0" width="66.6" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="240.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">readme</text>
</svg>
<figcaption>图 11　圆点是提交，箭头指向它的上一个提交，胶囊形的是分支名。新建 readme 只多了一个标签；实心的标签是你现在所在的分支。</figcaption>
</figure>

**分支就是一个名字，指着某个提交。** 新建分支没有复制任何文件，只是多记了一个名字，所以几乎不花时间。Git 还记着你现在在哪个分支上（上面带 `*` 的那个，图里是实心的），这个「你现在的位置」叫 **HEAD**，后面的报错里会见到它。

把 `README.md` 写完，变成两行：`# demo` 和「练习 Git 用的仓库」。提交：

```
$ git add README.md
$ git commit -m "加入 README"
[readme 89eb15b] 加入 README
 1 file changed, 2 insertions(+)
 create mode 100644 README.md
$ git branch -v
  main   a3a29af 加上第二行 world
* readme 89eb15b 加入 README
```

<figure class="fig">
<svg viewBox="0 0 480 88" role="img" aria-label="在 readme 上提交后 readme 标签前移">
<line x1="225.0" y1="66.0" x2="152.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M146.0 66.0L153.2 69.5L153.2 62.5z" style="fill:var(--muted)"/><line x1="335.0" y1="66.0" x2="263.2" y2="66.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M256.0 66.0L264.1 69.9L264.1 62.1z" style="fill:var(--ok)"/><circle cx="130.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="130.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="130.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">5bdc07e</text><circle cx="240.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="240.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><text x="240.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">a3a29af</text><circle cx="350.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="350.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">3</text><text x="350.0" y="44.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">89eb15b</text><rect x="215.1" y="5.0" width="49.7" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="240.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">main</text><rect x="316.7" y="5.0" width="66.6" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="350.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">readme</text>
</svg>
<figcaption>图 12　多了第 3 个提交，只有 readme 跟着往前走，main 留在原地。</figcaption>
</figure>

第 3 个提交接在第 2 个后面，readme 这个名字跟着挪到新提交上。main 没有动，还指着 `a3a29af`。规则就一条：**你提交一次，当前分支的名字就往前挪一步，别的分支不动。**

切回 main，看看文件夹里有什么：

```
$ git switch main
Switched to branch 'main'
$ ls
hello.txt
```

`README.md` 不见了。它没有丢：切换分支时，Git 会把工作区换成那个分支指着的快照，而 main 指着的第 2 个提交里本来就没有 `README.md`。

README 写得没问题，把它**合并**进 main：

```
$ git merge readme
Updating a3a29af..89eb15b
Fast-forward
 README.md | 2 ++
 1 file changed, 2 insertions(+)
 create mode 100644 README.md
```

<figure class="fig">
<svg viewBox="0 0 480 114" role="img" aria-label="快进合并后 main 移到第 3 个提交">
<line x1="225.0" y1="92.0" x2="152.4" y2="92.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M146.0 92.0L153.2 95.5L153.2 88.5z" style="fill:var(--muted)"/><line x1="335.0" y1="92.0" x2="262.4" y2="92.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M256.0 92.0L263.2 95.5L263.2 88.5z" style="fill:var(--muted)"/><circle cx="130.0" cy="92.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="130.0" y="97.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="130.0" y="70.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">5bdc07e</text><circle cx="240.0" cy="92.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="240.0" y="97.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><text x="240.0" y="70.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">a3a29af</text><circle cx="350.0" cy="92.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="350.0" y="97.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">3</text><text x="350.0" y="70.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">89eb15b</text><rect x="316.7" y="31.0" width="66.6" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="350.0" y="46.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">readme</text><rect x="325.1" y="5.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="350.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text>
</svg>
<figcaption>图 13　圆点一个没多，只是 main 挪到了第 3 个提交上。</figcaption>
</figure>

`Fast-forward` 是**快进**：main 从 `a3a29af` 直接挪到了 `89eb15b`。为什么这么简单？因为你在 readme 上干活的时候，main 一步都没动过，readme 的历史里已经包含了 main 的全部内容。Git 只要把名字往前挪，不需要造新的提交。这时再运行 `ls`，main 上也有 `README.md` 了。

readme 这个名字用完了，可以删掉：

```
$ git branch -d readme
Deleted branch readme (was 89eb15b).
```

<details class="pause"><summary>停一下：删掉 readme 分支，第 3 个提交会不会跟着消失？</summary>

不会。删掉的只是一个名字。第 3 个提交现在由 main 指着，从 main 出发还能走到它。`git branch -d` 的小写 `-d` 也会替你把关：如果分支上有还没合并的提交，它会拒绝删除。

</details>

<details class="pause"><summary>停一下：到现在有三个提交，Git 一共存了几份文件内容？</summary>

三份。第 1 个提交里是一行的 `hello.txt`，第 2 个提交里是两行的 `hello.txt`，第 3 个提交里 `hello.txt` 没有变，只多了一个 `README.md`。没变的那份内容编号还是 `94954ab`，第 3 个提交的目录里写上这个编号就行，不用再存一遍。

可以让 Git 数一数它存的东西，按种类统计，`blob` 是文件内容，`tree` 是目录：

```
$ git cat-file --batch-all-objects --batch-check='%(objecttype)' | sort | uniq -c
   3 blob
   3 commit
   3 tree
```

所以「每个提交都是完整的快照」并不浪费：没变的文件只存一次。

</details>

## 第九步：两边都往前走了，怎么合

快进是最简单的情况。更常见的是：你在分支上干活时，main 也有了新提交。

新开一个分支 greet，把 `hello.txt` 第二行的 `world` 换成 `Git`。（`-am` 是把「add 所有改过的文件」和「commit」并成一步，只对 Git 已经管着的文件有效，新文件还是要先 add。）

```
$ git switch -c greet
Switched to a new branch 'greet'
$ git commit -am "把 world 换成 Git"
[greet 9c8ca81] 把 world 换成 Git
 1 file changed, 1 insertion(+), 1 deletion(-)
```

然后切回 main，给 `README.md` 加上第三行「作者：your-name」：

```
$ git switch main
Switched to branch 'main'
$ git commit -am "README 写上作者"
[main 7832198] README 写上作者
 1 file changed, 1 insertion(+)
```

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="main 和 greet 从第 3 个提交分叉">
<line x1="99.0" y1="66.0" x2="62.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M56.0 66.0L63.2 69.5L63.2 62.5z" style="fill:var(--muted)"/><line x1="173.0" y1="66.0" x2="136.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M130.0 66.0L137.2 69.5L137.2 62.5z" style="fill:var(--muted)"/><line x1="251.4" y1="129.4" x2="204.4" y2="82.4" style="stroke:var(--ok);stroke-width:2.6"/><path d="M199.3 77.3L202.3 85.8L207.8 80.3z" style="fill:var(--ok)"/><line x1="321.0" y1="66.0" x2="211.2" y2="66.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M204.0 66.0L212.1 69.9L212.1 62.1z" style="fill:var(--ok)"/><circle cx="40.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="40.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="40.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">5bdc07e</text><circle cx="114.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="114.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><text x="114.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">a3a29af</text><circle cx="188.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="188.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">3</text><text x="188.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">89eb15b</text><circle cx="262.0" cy="140.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="262.0" y="145.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">4</text><text x="262.0" y="171.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">9c8ca81</text><circle cx="336.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="336.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">5</text><text x="336.0" y="44.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">7832198</text><rect x="311.1" y="5.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="336.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text><rect x="232.9" y="178.0" width="58.1" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="262.0" y="193.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">greet</text>
</svg>
<figcaption>图 14　从第 3 个提交开始分成两条线：上面是 main，下面是 greet。</figcaption>
</figure>

现在 main 不在 greet 的历史里，greet 也不在 main 的历史里，挪名字解决不了问题。合并 greet 时，Git 会找出三份快照来比：

- 两条线**分开的地方**，也就是第 3 个提交。
- 当前分支 main 的最新提交，第 5 个。
- 要合进来的 greet 的最新提交，第 4 个。

然后逐个文件看，和分开的地方比，哪边改过：

| 文件 | main（第 5 个）改了吗 | greet（第 4 个）改了吗 | 合并后用谁的 |
| --- | --- | --- | --- |
| `hello.txt` | 没有 | 改了：`world` → `Git` | greet 的 |
| `README.md` | 改了：加了作者 | 没有 | main 的 |

规则很自然：**只有一边改过，就用改过的那边。** 如果两边改的是同一个文件，就再细到一段一段地比，规则一样。

```
$ git merge greet --no-edit
Merge made by the 'ort' strategy.
 hello.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
```

（`--no-edit` 是「合并说明用默认的就好」。不加的话，Git 会打开一个编辑器让你改说明，直接保存退出也行。）

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="第 6 个提交有两个父提交">
<line x1="99.0" y1="66.0" x2="62.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M56.0 66.0L63.2 69.5L63.2 62.5z" style="fill:var(--muted)"/><line x1="173.0" y1="66.0" x2="136.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M130.0 66.0L137.2 69.5L137.2 62.5z" style="fill:var(--muted)"/><line x1="251.4" y1="129.4" x2="203.8" y2="81.8" style="stroke:var(--muted);stroke-width:1.8"/><path d="M199.3 77.3L201.9 84.9L206.9 79.9z" style="fill:var(--muted)"/><line x1="321.0" y1="66.0" x2="210.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M204.0 66.0L211.2 69.5L211.2 62.5z" style="fill:var(--muted)"/><line x1="391.0" y1="66.0" x2="359.2" y2="66.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M352.0 66.0L360.1 69.9L360.1 62.1z" style="fill:var(--ok)"/><line x1="393.0" y1="74.5" x2="282.8" y2="129.6" style="stroke:var(--ok);stroke-width:2.6"/><path d="M276.3 132.8L285.3 132.7L281.8 125.7z" style="fill:var(--ok)"/><circle cx="40.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="40.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><text x="40.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">5bdc07e</text><circle cx="114.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="114.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><text x="114.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">a3a29af</text><circle cx="188.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="188.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">3</text><text x="188.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">89eb15b</text><circle cx="262.0" cy="140.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="262.0" y="145.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">4</text><text x="262.0" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">9c8ca81</text><circle cx="336.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="336.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">5</text><text x="336.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">7832198</text><circle cx="410.0" cy="66.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="410.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="410.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><text x="410.0" y="44.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">eafd6d6</text><rect x="385.1" y="5.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="410.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text><rect x="232.9" y="178.0" width="58.1" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="262.0" y="193.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">greet</text>
</svg>
<figcaption>图 15　第 6 个提交有两根箭头，分别指向 5 和 4。外面多一圈的圆点表示合并提交。</figcaption>
</figure>

这次多了第 6 个提交，叫**合并提交**。打印出来看（`HEAD` 是你现在的位置，此刻就是第 6 个提交），它有**两行** `parent`：

```
$ git cat-file -p HEAD
tree 70ce31999253d2c53cd658ff95ec48c6c8499ec6
parent 7832198f08423e7b951a99a7dbab3f070b605bb5
parent 9c8ca8187b3b6670db7e046552cfd19df9a148bb
author your-name <you@example.com> 1767581400 +0800
committer your-name <you@example.com> 1767581400 +0800

Merge branch 'greet'
```

顺着两根箭头，两条线上的历史都能走到，一个都没有丢。

### 两边改了同一行：冲突

上面的规则漏了一种情况：同一个地方，两边**都**改了，而且改得不一样。

假设第 5 个提交改的不是 `README.md`，而是也把 `hello.txt` 的第二行 `world` 换掉，换成了 `everyone`。main 说是 `everyone`，greet 说是 `Git`，Git 没法判断该听谁的，就停下来请你决定：

```
$ git merge greet --no-edit
Auto-merging hello.txt
CONFLICT (content): Merge conflict in hello.txt
Automatic merge failed; fix conflicts and then commit the result.
```

打开 `hello.txt`，Git 把两种写法都摆在了里面：

```
$ cat hello.txt
hello
<<<<<<< HEAD
everyone
=======
Git
>>>>>>> greet
```

三行记号把有争议的地方隔成两段：

- `<<<<<<< HEAD` 到 `=======` 之间：你现在所在的分支（main）的写法。
- `=======` 到 `>>>>>>> greet` 之间：要合进来的分支的写法。

解决冲突就是普通的编辑：把这一段改成你想要的最终样子，**三行记号全部删掉**，然后 `git add hello.txt`，再 `git commit`。比如改成一行 `Git everyone`，或者只留其中一行，都可以。不想合了，`git merge --abort` 会退回合并之前。

冲突不是出错，它只是 Git 在说：这里要人来拿主意。

（冲突这一小段是在仓库的副本里做的。下面继续用没有冲突的第 6 个提交，greet 这个名字也已经用 `git branch -d greet` 删掉了。）

## 第十步：GitHub 上的另一份

到这里为止，六个提交都只在你的电脑上，硬盘坏了就全没了。现在把它放到 GitHub 上。

在 GitHub 网站上新建一个空仓库 `your-name/demo`（不要勾选自动加 README 之类的选项，否则 GitHub 上一开始就有一个你本地没有的提交），网页会给出它的地址。然后告诉本地的 Git 这个地址，并把 main 推上去：

```
$ git remote add origin git@github.com:your-name/demo.git
$ git push -u origin main
To github.com:your-name/demo.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
```

逐个看：

- `git remote add origin …`：给那个地址起个短名字 `origin`。这是约定俗成的叫法，换成别的也行。
- `git push origin main`：把 main 和它的全部历史送到 origin。
- `-u`：记住「本地的 main 对应 origin 的 main」，以后直接写 `git push` 就行。
- 回答里的 `[new branch] main -> main`：GitHub 上原来没有 main，新建了一个。

（为了能重复演示，这里和后面的「GitHub」其实是本机上的一个空仓库，提交的编号和 Git 打印的这几行都是真的。你在终端里推送、克隆的时候，前面还会多几行传输进度。）

GitHub 得先确认你是你。上面这种 `git@github.com:…` 的地址用 SSH 密钥认证。密钥是一对文件：私钥只留在你的电脑上，公钥加到你的 GitHub 账号里；连接时，你的电脑用私钥证明自己和那把公钥是一对。另一种 `https://github.com/…` 的地址，可以装 GitHub CLI 或 Git Credential Manager，由它们替你登录并记住。在命令行里直接输账号密码，GitHub 已经不支持了。

<figure class="fig">
<svg viewBox="0 0 480 274" role="img" aria-label="第一次推送后你的电脑和 GitHub 上各有一份完整历史">
<text x="4.0" y="78.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">你的电脑</text><line x1="169.0" y1="72.0" x2="142.4" y2="72.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M136.0 72.0L143.2 75.5L143.2 68.5z" style="fill:var(--muted)"/><line x1="229.0" y1="72.0" x2="202.4" y2="72.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M196.0 72.0L203.2 75.5L203.2 68.5z" style="fill:var(--muted)"/><line x1="291.7" y1="110.1" x2="258.2" y2="84.4" style="stroke:var(--muted);stroke-width:1.8"/><path d="M253.1 80.5L256.7 87.7L260.9 82.1z" style="fill:var(--muted)"/><line x1="349.0" y1="72.0" x2="262.4" y2="72.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M256.0 72.0L263.2 75.5L263.2 68.5z" style="fill:var(--muted)"/><line x1="405.0" y1="72.0" x2="382.4" y2="72.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M376.0 72.0L383.2 75.5L383.2 68.5z" style="fill:var(--muted)"/><line x1="406.1" y1="78.1" x2="321.0" y2="110.7" style="stroke:var(--muted);stroke-width:1.8"/><path d="M315.1 113.0L323.0 113.7L320.6 107.2z" style="fill:var(--muted)"/><circle cx="122.0" cy="72.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="122.0" y="76.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><circle cx="182.0" cy="72.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="182.0" y="76.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><circle cx="242.0" cy="72.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="242.0" y="76.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">3</text><circle cx="302.0" cy="118.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="302.0" y="122.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">4</text><circle cx="362.0" cy="72.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="362.0" y="76.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">5</text><circle cx="422.0" cy="72.0" r="16.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="422.0" cy="72.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="422.0" y="76.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><rect x="397.1" y="29.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="422.0" y="44.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text><rect x="367.6" y="3.0" width="108.7" height="22" rx="11" style="fill:none;stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3"/><text x="422.0" y="18.9" font-size="14" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">origin/main</text><text x="4.0" y="206.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">GitHub</text><line x1="169.0" y1="200.0" x2="142.4" y2="200.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M136.0 200.0L143.2 203.5L143.2 196.5z" style="fill:var(--muted)"/><line x1="229.0" y1="200.0" x2="202.4" y2="200.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M196.0 200.0L203.2 203.5L203.2 196.5z" style="fill:var(--muted)"/><line x1="291.7" y1="238.1" x2="258.2" y2="212.4" style="stroke:var(--muted);stroke-width:1.8"/><path d="M253.1 208.5L256.7 215.7L260.9 210.1z" style="fill:var(--muted)"/><line x1="349.0" y1="200.0" x2="262.4" y2="200.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M256.0 200.0L263.2 203.5L263.2 196.5z" style="fill:var(--muted)"/><line x1="405.0" y1="200.0" x2="382.4" y2="200.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M376.0 200.0L383.2 203.5L383.2 196.5z" style="fill:var(--muted)"/><line x1="406.1" y1="206.1" x2="321.0" y2="238.7" style="stroke:var(--muted);stroke-width:1.8"/><path d="M315.1 241.0L323.0 241.7L320.6 235.2z" style="fill:var(--muted)"/><circle cx="122.0" cy="200.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="122.0" y="204.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><circle cx="182.0" cy="200.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="182.0" y="204.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><circle cx="242.0" cy="200.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="242.0" y="204.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">3</text><circle cx="302.0" cy="246.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="302.0" y="250.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">4</text><circle cx="362.0" cy="200.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="362.0" y="204.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">5</text><circle cx="422.0" cy="200.0" r="16.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="422.0" cy="200.0" r="12.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="422.0" y="204.3" font-size="13.4" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><rect x="397.1" y="157.0" width="49.7" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="422.0" y="172.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">main</text>
</svg>
<figcaption>图 16　两边各有一份完整的历史。虚线标签 origin/main 是你的电脑上的一条记录：上次联系时，GitHub 的 main 在哪里。</figcaption>
</figure>

两边现在各有一份**完整**的仓库，六个提交都在。它们是两份独立的副本，不会自动同步：你在本地提交，GitHub 不知道；GitHub 上变了，你的电脑也不知道。只有运行 `git push`、`git fetch`、`git pull` 的那一刻，两边才联系一次。

所以图里有一个虚线的 `origin/main`：它是你的电脑记的一笔账，写着「上次联系时，GitHub 的 main 在哪里」。

一位同学要一起改这个仓库（你在 GitHub 上把他加成了协作者）。他用 `git clone` 把整个仓库连同六个提交一次复制下来：

```
$ git clone git@github.com:your-name/demo.git
Cloning into 'demo'...
```

## 第十一步：push 被拒绝

这一幕很容易让新手慌。先看它是怎么发生的。

同学手快，给 `README.md` 加了一行用法，提交并推送：

```
$ git commit -am "README 写上用法"
[main d24fb9f] README 写上用法
 1 file changed, 1 insertion(+)
$ git push
To github.com:your-name/demo.git
   eafd6d6..d24fb9f  main -> main
```

`eafd6d6..d24fb9f  main -> main` 的意思是：GitHub 的 main 从第 6 个提交挪到了第 7 个。

你不知道这件事，在自己的电脑上给 `hello.txt` 加了第三行 `bye`，也提交了：

```
$ git commit -am "加上第三行 bye"
[main 90e345d] 加上第三行 bye
 1 file changed, 1 insertion(+)
```

<figure class="fig">
<svg viewBox="0 0 480 298" role="img" aria-label="你有提交 8，GitHub 和同学有提交 7，两边在提交 6 之后分叉">
<text x="4.0" y="72.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">你的电脑</text><line x1="126.0" y1="66.0" x2="146.0" y2="66.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="239.0" y1="66.0" x2="189.2" y2="66.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M182.0 66.0L190.1 69.9L190.1 62.1z" style="fill:var(--ok)"/><circle cx="162.0" cy="66.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="162.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="162.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><text x="162.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">eafd6d6</text><circle cx="254.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">8</text><text x="254.0" y="44.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">90e345d</text><rect x="107.6" y="5.0" width="108.7" height="22" rx="11" style="fill:none;stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3"/><text x="162.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">origin/main</text><rect x="229.1" y="5.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="254.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text><text x="296.0" y="72.0" font-size="15" text-anchor="start" style="fill:var(--muted)">8 只有你有</text><text x="4.0" y="174.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">GitHub</text><line x1="126.0" y1="168.0" x2="146.0" y2="168.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="239.0" y1="168.0" x2="189.2" y2="168.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M182.0 168.0L190.1 171.9L190.1 164.1z" style="fill:var(--ok)"/><circle cx="162.0" cy="168.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="162.0" cy="168.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="162.0" y="173.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><text x="162.0" y="146.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">eafd6d6</text><circle cx="254.0" cy="168.0" r="14.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="173.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--ok)">7</text><text x="254.0" y="146.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">d24fb9f</text><rect x="229.1" y="107.0" width="49.7" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="254.0" y="122.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">main</text><text x="296.0" y="174.0" font-size="15" text-anchor="start" style="fill:var(--warn)">7 你还没有</text><text x="4.0" y="276.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">同学的电脑</text><line x1="126.0" y1="270.0" x2="146.0" y2="270.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="239.0" y1="270.0" x2="188.4" y2="270.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M182.0 270.0L189.2 273.5L189.2 266.5z" style="fill:var(--muted)"/><circle cx="162.0" cy="270.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="162.0" cy="270.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="162.0" y="275.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><text x="162.0" y="248.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">eafd6d6</text><circle cx="254.0" cy="270.0" r="14.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="275.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--ok)">7</text><text x="254.0" y="248.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">d24fb9f</text><rect x="229.1" y="209.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="254.0" y="224.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text>
</svg>
<figcaption>图 17　实心圆点是你的提交，空心是同学的。你和 GitHub 都从 6 往前走了一步，走的方向不同。你电脑上的 origin/main 还停在 6，它不知道 7 的存在。</figcaption>
</figure>

现在你推送：

```
$ git push
To github.com:your-name/demo.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to 'github.com:your-name/demo.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. This is usually caused by another repository pushing to
hint: the same ref. If you want to integrate the remote changes, use
hint: 'git pull' before pushing again.
hint: See the 'Note about fast-forwards' in 'git push --help' for details.
```

`[rejected]` 就是被拒绝了。`hint` 几行说得很清楚：远程（remote，指 origin 那份仓库，这里就是 GitHub）有你本地没有的提交，通常是别人往同一个地方推送过，先 `git pull` 再推。

GitHub 为什么不直接收下？设想它收下了：GitHub 的 main 会从第 7 个提交挪到你的第 8 个。从 8 沿着箭头往回走是 6、5、4……**走不到 7**。没有任何名字再指着 7，同学刚推的提交就等于从 main 上消失了。所以 `git push` 默认只允许「快进」：你推上去的历史里，必须已经包含 GitHub 现在的 main。

办法就在这句话里：先让你的历史包含 7。

### 先取下来

`git fetch` 把 GitHub 上的新提交下载下来，**只下载，不动你的文件**：

```
$ git fetch
From github.com:your-name/demo
   eafd6d6..d24fb9f  main       -> origin/main
```

<figure class="fig">
<svg viewBox="0 0 480 304" role="img" aria-label="git fetch 之后提交 7 到了你的电脑上">
<text x="4.0" y="72.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">你的电脑</text><line x1="126.0" y1="66.0" x2="146.0" y2="66.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="239.0" y1="66.0" x2="188.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M182.0 66.0L189.2 69.5L189.2 62.5z" style="fill:var(--muted)"/><line x1="241.6" y1="119.6" x2="184.6" y2="81.2" style="stroke:var(--ok);stroke-width:2.6"/><path d="M178.6 77.2L183.1 85.0L187.5 78.5z" style="fill:var(--ok)"/><circle cx="162.0" cy="66.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="162.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="162.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><text x="162.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">eafd6d6</text><circle cx="254.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">8</text><text x="254.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">90e345d</text><circle cx="254.0" cy="128.0" r="14.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="133.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--ok)">7</text><text x="254.0" y="159.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">d24fb9f</text><rect x="229.1" y="5.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="254.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text><rect x="199.6" y="166.0" width="108.7" height="22" rx="11" style="fill:none;stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3"/><text x="254.0" y="181.9" font-size="14" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">origin/main</text><text x="4.0" y="282.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">GitHub</text><line x1="126.0" y1="276.0" x2="146.0" y2="276.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="239.0" y1="276.0" x2="188.4" y2="276.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M182.0 276.0L189.2 279.5L189.2 272.5z" style="fill:var(--muted)"/><circle cx="162.0" cy="276.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="162.0" cy="276.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="162.0" y="281.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><text x="162.0" y="254.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">eafd6d6</text><circle cx="254.0" cy="276.0" r="14.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="281.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--ok)">7</text><text x="254.0" y="254.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">d24fb9f</text><rect x="229.1" y="215.0" width="49.7" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="254.0" y="230.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">main</text>
</svg>
<figcaption>图 18　提交 7 下载到了你的电脑，origin/main 挪了过去。你自己的 main 没有动，工作区的文件也没有变。</figcaption>
</figure>

你的电脑现在知道 7 的存在了，`origin/main` 挪到了 7。`git status` 也会如实告诉你，两边从同一个地方分开，各有 1 个对方没有的提交：

```
$ git status
On branch main
Your branch and 'origin/main' have diverged,
and have 1 and 1 different commits each, respectively.
  (use "git pull" if you want to integrate the remote branch with yours)

nothing to commit, working tree clean
```

### 再合起来

图 18 上半部分和图 14 是同一种形状：两条线分叉了。合并就行。「先 `git fetch`，再 `git merge`」有一条合二为一的命令，就是 `git pull`。

直接运行它，新版 Git 会停下来问你：

```
$ git pull
hint: You have divergent branches and need to specify how to reconcile them.
hint: You can do so by running one of the following commands sometime before
hint: your next pull:
hint:
hint:   git config pull.rebase false  # merge
hint:   git config pull.rebase true   # rebase
hint:   git config pull.ff only       # fast-forward only
hint:
hint: You can replace "git config" with "git config --global" to set a default
hint: preference for all repositories. You can also pass --rebase, --no-rebase,
hint: or --ff-only on the command line to override the configured default per
hint: invocation.
fatal: Need to specify how to reconcile divergent branches.
```

它说的是：两边分叉了，合起来有不止一种办法，请你先选。`merge` 是我们刚学过的合并提交；`rebase` 是把你的提交重新接到对方后面，编号会变，以后再学；`ff only` 是「只要分叉就别动」。我们选合并。`--no-rebase` 就是选合并的意思：

```
$ git pull --no-rebase --no-edit
Merge made by the 'ort' strategy.
 README.md | 1 +
 1 file changed, 1 insertion(+)
```

（想让以后的 `git pull` 都用合并，不用每次写，运行一次 `git config --global pull.rebase false`。）

现在你的历史里有了 7，再推一次：

```
$ git push
To github.com:your-name/demo.git
   d24fb9f..1f12f59  main -> main
```

<figure class="fig">
<svg viewBox="0 0 480 386" role="img" aria-label="合并出提交 9 并推送后两边一致">
<text x="4.0" y="98.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">你的电脑</text><line x1="126.0" y1="92.0" x2="146.0" y2="92.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="239.0" y1="92.0" x2="188.4" y2="92.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M182.0 92.0L189.2 95.5L189.2 88.5z" style="fill:var(--muted)"/><line x1="241.6" y1="145.6" x2="183.9" y2="106.8" style="stroke:var(--muted);stroke-width:1.8"/><path d="M178.6 103.2L182.6 110.1L186.5 104.3z" style="fill:var(--muted)"/><line x1="327.0" y1="92.0" x2="277.2" y2="92.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M270.0 92.0L278.1 95.9L278.1 88.1z" style="fill:var(--ok)"/><line x1="330.2" y1="102.6" x2="273.2" y2="141.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M267.3 145.1L276.2 143.8L271.8 137.3z" style="fill:var(--ok)"/><circle cx="162.0" cy="92.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="162.0" cy="92.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="162.0" y="97.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><text x="162.0" y="70.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">eafd6d6</text><circle cx="254.0" cy="92.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="97.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">8</text><text x="254.0" y="70.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">90e345d</text><circle cx="254.0" cy="154.0" r="14.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="159.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--ok)">7</text><text x="254.0" y="185.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">d24fb9f</text><circle cx="346.0" cy="92.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="346.0" cy="92.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="346.0" y="97.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">9</text><text x="346.0" y="70.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">1f12f59</text><rect x="321.1" y="31.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="346.0" y="46.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text><rect x="291.6" y="5.0" width="108.7" height="22" rx="11" style="fill:none;stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3"/><text x="346.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">origin/main</text><text x="4.0" y="282.0" font-size="16" text-anchor="start" font-weight="700" style="fill:var(--fg)">GitHub</text><line x1="126.0" y1="276.0" x2="146.0" y2="276.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="239.0" y1="276.0" x2="188.4" y2="276.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M182.0 276.0L189.2 279.5L189.2 272.5z" style="fill:var(--muted)"/><line x1="241.6" y1="329.6" x2="183.9" y2="290.8" style="stroke:var(--muted);stroke-width:1.8"/><path d="M178.6 287.2L182.6 294.1L186.5 288.3z" style="fill:var(--muted)"/><line x1="327.0" y1="276.0" x2="277.2" y2="276.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M270.0 276.0L278.1 279.9L278.1 272.1z" style="fill:var(--ok)"/><line x1="330.2" y1="286.6" x2="273.2" y2="325.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M267.3 329.1L276.2 327.8L271.8 321.3z" style="fill:var(--ok)"/><circle cx="162.0" cy="276.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="162.0" cy="276.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="162.0" y="281.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><text x="162.0" y="254.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">eafd6d6</text><circle cx="254.0" cy="276.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="281.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">8</text><text x="254.0" y="254.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">90e345d</text><circle cx="254.0" cy="338.0" r="14.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="254.0" y="343.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--ok)">7</text><text x="254.0" y="369.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">d24fb9f</text><circle cx="346.0" cy="276.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="346.0" cy="276.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="346.0" y="281.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">9</text><text x="346.0" y="254.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">1f12f59</text><rect x="321.1" y="215.0" width="49.7" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="346.0" y="230.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">main</text>
</svg>
<figcaption>图 19　提交 9 把 8 和 7 接到了一起。从 9 沿箭头往回走，能走到 GitHub 原来的 7，所以这次 push 被接受了。</figcaption>
</figure>

成功了。第 9 个提交的两行 `parent` 分别是 8 和 7，你和同学的改动都在。同学那边再运行一次 `git pull`，三份仓库就又一致了。

<details class="pause"><summary>停一下：网上有人说，push 被拒绝时加上 --force 就好了。加上会发生什么？</summary>

`--force` 是强行推送：不检查，直接把 GitHub 的 main 挪到你的第 8 个提交上。就是刚才设想的那种情况，第 7 个提交不再被 main 指着，同学的工作从 GitHub 的 main 上消失。

所以在多人共用的分支上，不要用 `--force`。被拒绝不是 Git 在找麻烦，是它在保护别人的提交。

</details>

## 第十二步：Pull Request，合并之前先给人看

多人项目里，通常不让人直接往 main 推送，而是走一个流程：在自己的分支上改好，请别人看过，再合进 main。这个「请求把我的分支合进去」就叫 **Pull Request**，简称 **PR**。它是 GitHub 网站上的功能，发生在网页里，不是在你的终端里。

正好有件小事要改：同学写的那行用法是「打开 helo.txt」，少了一个字母 l。

**1. 开分支，改好，提交。** 这些都学过了。开好分支之后，在编辑器里把 `helo.txt` 改成 `hello.txt`，用 `git diff` 核对一眼，再提交：

```
$ git switch -c fix-readme
Switched to a new branch 'fix-readme'
$ git diff
diff --git a/README.md b/README.md
index 71a7f98..1749d1a 100644
--- a/README.md
+++ b/README.md
@@ -1,4 +1,4 @@
 # demo
 练习 Git 用的仓库
 作者：your-name
-用法：打开 helo.txt
+用法：打开 hello.txt
$ git commit -am "修正 README 的文件名"
[fix-readme 3a36779] 修正 README 的文件名
 1 file changed, 1 insertion(+), 1 deletion(-)
```

**2. 把分支推上去。** 推的是 fix-readme，GitHub 的 main 没有变（真的 GitHub 通常还会多回几行 `remote:` 开头的话，里面有一个直接开 PR 的网址）：

```
$ git push -u origin fix-readme
To github.com:your-name/demo.git
 * [new branch]      fix-readme -> fix-readme
branch 'fix-readme' set up to track 'origin/fix-readme'.
```

**3. 开 PR。** 打开仓库网页，会看到一个「Compare & pull request」按钮。点它，选好从 fix-readme 合进 main，写上标题和说明，点「Create pull request」。PR 页面会列出改了哪几行，就是上面那段 diff。

**4. 审阅。** 同学在网页上逐行看，留言说：第 2 行末尾少了句号，顺手补上吧。

**5. 补提交。** 不用重开 PR，在同一个分支上继续提交、继续推送，PR 会自动更新：

```
$ git commit -am "补上句号"
[fix-readme 53aac91] 补上句号
 1 file changed, 1 insertion(+), 1 deletion(-)
$ git push
To github.com:your-name/demo.git
   3a36779..53aac91  fix-readme -> fix-readme
```

与此同时，同学的另一处改动先进了 main，是第 12 个提交，把 `hello.txt` 里的 `bye` 换成了 `see you`。这很正常，main 不会停下来等你。

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="Pull Request 合并之前">
<line x1="26.0" y1="66.0" x2="46.0" y2="66.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="142.3" y1="130.6" x2="82.6" y2="82.5" style="stroke:var(--muted);stroke-width:1.8"/><path d="M77.6 78.5L81.0 85.8L85.4 80.3z" style="fill:var(--muted)"/><line x1="231.0" y1="140.0" x2="176.4" y2="140.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M170.0 140.0L177.2 143.5L177.2 136.5z" style="fill:var(--muted)"/><line x1="323.0" y1="66.0" x2="88.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M82.0 66.0L89.2 69.5L89.2 62.5z" style="fill:var(--muted)"/><circle cx="62.0" cy="66.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="62.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="62.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">9</text><text x="62.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">1f12f59</text><circle cx="154.0" cy="140.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="154.0" y="145.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">10</text><text x="154.0" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">3a36779</text><circle cx="246.0" cy="140.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="246.0" y="145.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">11</text><text x="246.0" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">53aac91</text><circle cx="338.0" cy="66.0" r="14.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="338.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--ok)">12</text><text x="338.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">f5642a6</text><rect x="313.1" y="5.0" width="49.7" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="338.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">main</text><rect x="195.9" y="178.0" width="100.3" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="246.0" y="193.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">fix-readme</text>
</svg>
<figcaption>图 20　GitHub 上的样子。PR 问的是：能不能把下面 fix-readme 的 10 和 11 合进上面的 main？</figcaption>
</figure>

**6. 合并。** 同学点了通过（Approve），你点「Merge pull request」，再点一次确认。GitHub 在它那边造出一个合并提交，和第九步里你自己做的 `git merge` 是同一回事：

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="Pull Request 合并之后">
<line x1="26.0" y1="66.0" x2="46.0" y2="66.0" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/><line x1="142.3" y1="130.6" x2="82.6" y2="82.5" style="stroke:var(--muted);stroke-width:1.8"/><path d="M77.6 78.5L81.0 85.8L85.4 80.3z" style="fill:var(--muted)"/><line x1="231.0" y1="140.0" x2="176.4" y2="140.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M170.0 140.0L177.2 143.5L177.2 136.5z" style="fill:var(--muted)"/><line x1="323.0" y1="66.0" x2="88.4" y2="66.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M82.0 66.0L89.2 69.5L89.2 62.5z" style="fill:var(--muted)"/><line x1="411.0" y1="66.0" x2="361.2" y2="66.0" style="stroke:var(--ok);stroke-width:2.6"/><path d="M354.0 66.0L362.1 69.9L362.1 62.1z" style="fill:var(--ok)"/><line x1="412.4" y1="73.1" x2="267.5" y2="131.3" style="stroke:var(--ok);stroke-width:2.6"/><path d="M260.8 134.0L269.8 134.6L266.9 127.4z" style="fill:var(--ok)"/><circle cx="62.0" cy="66.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="62.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="62.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">9</text><text x="62.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">1f12f59</text><circle cx="154.0" cy="140.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="154.0" y="145.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">10</text><text x="154.0" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">3a36779</text><circle cx="246.0" cy="140.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="246.0" y="145.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">11</text><text x="246.0" y="171.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">53aac91</text><circle cx="338.0" cy="66.0" r="14.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="338.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--ok)">12</text><text x="338.0" y="44.0" font-size="13" text-anchor="middle" style="fill:var(--muted);font-family:var(--mono)">f5642a6</text><circle cx="430.0" cy="66.0" r="18.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="430.0" cy="66.0" r="14.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="430.0" y="71.0" font-size="15.7" text-anchor="middle" font-weight="600" style="fill:var(--bg)">13</text><text x="430.0" y="44.0" font-size="13" text-anchor="middle" font-weight="700" style="fill:var(--ok);font-family:var(--mono)">a6ef487</text><rect x="405.1" y="5.0" width="49.7" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="430.0" y="20.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">main</text><rect x="195.9" y="178.0" width="100.3" height="22" rx="11" style="fill:none;stroke:var(--fg);stroke-width:1.5"/><text x="246.0" y="193.9" font-size="14" text-anchor="middle" style="fill:var(--fg);font-family:var(--mono)">fix-readme</text>
</svg>
<figcaption>图 21　点下合并按钮，main 上多了第 13 个提交，两根箭头分别指向 12 和 11。</figcaption>
</figure>

有一点小区别：GitHub 的这个按钮**总是**造一个合并提交，哪怕 main 没动过、本来可以快进，也照样造一个，这样历史里能看出「这是一个 PR 合进来的」。按钮旁边的小箭头里还有另外两种合并方式：「Squash and merge」把 PR 里的几个提交压成一个；「Rebase and merge」把它们一个个重新接到 main 后面。用哪种看项目的习惯。

（真实的 GitHub 会在合并提交里写上它自己的名字和签名，所以第 13 个提交的编号会和这里演示的不同。）

**7. 收尾。** 切回 main，把合并好的结果拉下来，删掉用完的分支。分支名有两份，你的电脑上一份，GitHub 上一份，最后一条命令删的是 GitHub 上那份（在 PR 页面上点「Delete branch」也可以）：

```
$ git switch main
Switched to branch 'main'
Your branch is up to date with 'origin/main'.
$ git pull
From github.com:your-name/demo
   1f12f59..a6ef487  main       -> origin/main
Updating 1f12f59..a6ef487
Fast-forward
 README.md | 4 ++--
 hello.txt | 2 +-
 2 files changed, 3 insertions(+), 3 deletions(-)
$ git branch -d fix-readme
Deleted branch fix-readme (was 53aac91).
$ git push origin --delete fix-readme
To github.com:your-name/demo.git
 - [deleted]         fix-readme
```

这次 `git pull` 没有停下来问，因为你本地的 main 没有新提交，直接快进就行。

怎么保证没人绕过 PR 直接往 main 推？仓库管理员可以在 GitHub 的设置里给 main 加**分支保护**：要求必须通过 PR 合并、必须有人审阅过。

## 回头看整条线

全部历史在一条命令里：

```
$ git log --oneline --graph
*   a6ef487 (HEAD -> main, origin/main, origin/HEAD) Merge pull request #1 from your-name/fix-readme
|\  
| * 53aac91 补上句号
| * 3a36779 修正 README 的文件名
* | f5642a6 把 bye 换成 see you
|/  
*   1f12f59 Merge branch 'main' of github.com:your-name/demo
|\  
| * d24fb9f README 写上用法
* | 90e345d 加上第三行 bye
|/  
*   eafd6d6 Merge branch 'greet'
|\  
| * 9c8ca81 把 world 换成 Git
* | 7832198 README 写上作者
|/  
* 89eb15b 加入 README
* a3a29af 加上第二行 world
* 5bdc07e 加入 hello.txt
```

<figure class="fig">
<svg viewBox="0 0 480 132" role="img" aria-label="整个仓库的 13 个提交">
<line x1="57.4" y1="47.0" x2="45.4" y2="47.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M39.0 47.0L46.2 50.5L46.2 43.5z" style="fill:var(--muted)"/><line x1="104.8" y1="47.0" x2="92.8" y2="47.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M86.4 47.0L93.6 50.5L93.6 43.5z" style="fill:var(--muted)"/><line x1="157.7" y1="97.9" x2="131.8" y2="64.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M127.9 58.9L129.5 66.8L135.0 62.5z" style="fill:var(--muted)"/><line x1="152.2" y1="47.0" x2="140.2" y2="47.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M133.8 47.0L141.0 50.5L141.0 43.5z" style="fill:var(--muted)"/><line x1="195.6" y1="47.0" x2="187.6" y2="47.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M181.2 47.0L188.4 50.5L188.4 43.5z" style="fill:var(--muted)"/><line x1="202.7" y1="61.3" x2="179.2" y2="92.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M175.3 97.1L182.4 93.5L176.9 89.2z" style="fill:var(--muted)"/><line x1="252.5" y1="97.9" x2="229.0" y2="67.2" style="stroke:var(--muted);stroke-width:1.8"/><path d="M225.1 62.1L226.8 69.9L232.3 65.7z" style="fill:var(--muted)"/><line x1="247.0" y1="47.0" x2="239.0" y2="47.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M232.6 47.0L239.8 50.5L239.8 43.5z" style="fill:var(--muted)"/><line x1="290.4" y1="47.0" x2="282.4" y2="47.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M276.0 47.0L283.2 50.5L283.2 43.5z" style="fill:var(--muted)"/><line x1="297.5" y1="61.3" x2="274.0" y2="92.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M270.1 97.1L277.2 93.5L271.7 89.2z" style="fill:var(--muted)"/><line x1="347.3" y1="97.9" x2="323.8" y2="67.2" style="stroke:var(--muted);stroke-width:1.8"/><path d="M319.9 62.1L321.6 69.9L327.1 65.7z" style="fill:var(--muted)"/><line x1="389.2" y1="109.0" x2="377.2" y2="109.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M370.8 109.0L378.0 112.5L378.0 105.5z" style="fill:var(--muted)"/><line x1="389.2" y1="47.0" x2="333.8" y2="47.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M327.4 47.0L334.6 50.5L334.6 43.5z" style="fill:var(--muted)"/><line x1="432.6" y1="47.0" x2="424.6" y2="47.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M418.2 47.0L425.4 50.5L425.4 43.5z" style="fill:var(--muted)"/><line x1="439.7" y1="61.3" x2="416.2" y2="92.0" style="stroke:var(--muted);stroke-width:1.8"/><path d="M412.3 97.1L419.4 93.5L413.9 89.2z" style="fill:var(--muted)"/><circle cx="24.0" cy="47.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="24.0" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">1</text><circle cx="71.4" cy="47.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="71.4" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">2</text><circle cx="118.8" cy="47.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="118.8" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">3</text><circle cx="166.2" cy="109.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="166.2" y="113.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">4</text><circle cx="166.2" cy="47.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="166.2" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">5</text><circle cx="213.6" cy="47.0" r="17.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="213.6" cy="47.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="213.6" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">6</text><circle cx="261.0" cy="109.0" r="13.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="261.0" y="113.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--ok)">7</text><circle cx="261.0" cy="47.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="261.0" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">8</text><circle cx="308.4" cy="47.0" r="17.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="308.4" cy="47.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="308.4" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">9</text><circle cx="355.8" cy="109.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="355.8" y="113.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">10</text><circle cx="403.2" cy="109.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="403.2" y="113.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">11</text><circle cx="403.2" cy="47.0" r="13.0" style="fill:var(--bg);stroke:var(--ok);stroke-width:2.2"/><text x="403.2" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--ok)">12</text><circle cx="450.6" cy="47.0" r="17.0" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><circle cx="450.6" cy="47.0" r="13.0" style="fill:var(--ok);stroke:var(--ok);stroke-width:2.2"/><text x="450.6" y="51.7" font-size="14.6" text-anchor="middle" font-weight="600" style="fill:var(--bg)">13</text><rect x="425.7" y="3.0" width="49.7" height="22" rx="11" style="fill:var(--fg);stroke:var(--fg);stroke-width:1.5"/><text x="450.6" y="18.9" font-size="14" text-anchor="middle" style="fill:var(--bg);font-family:var(--mono)">main</text>
</svg>
<figcaption>图 22　这一讲的全部历史：13 个提交，其中 6、9、13 是合并，空心的 7 和 12 是同学写的。</figcaption>
</figure>

每个 `*` 是一个提交，最新的在最上面。第一行括号里是正指着它的名字：你的 main，和记账用的 origin/main（`origin/HEAD` 表示 GitHub 上的默认分支，可以不管）。图和文字说的是同一件事：13 个提交，每个都记着它前面是谁，从 main 出发可以走到每一个。

到这里可以把几个词再对一遍：

| 词 | 它是什么 |
| --- | --- |
| 提交 commit | 交给 Git 管的全部文件的一张快照，加上「前一张是谁」 |
| 编号（哈希） | 由提交的内容算出来的 40 位 16 进制数 |
| 分支 branch | 指着某个提交的名字，提交时自己往前挪 |
| 合并 merge | 把两条线接到一起；能快进就只挪名字，否则造一个有两行 `parent` 的提交 |
| origin | GitHub 上那份仓库的短名字 |
| push / fetch / pull | 送上去 / 取下来 / 取下来再合并 |
| Pull Request | 在 GitHub 上请人审阅并合并一个分支 |

## 实验里讲了什么

0. **先说清楚。** Git 是软件，GitHub 是网站，各管什么。
1. **三个区域。** 自己编辑、`add`、`commit`、`restore`，看三个区域怎么变。`git status` 的文字和真实 Git 一致；点任何一个旧提交，看当时的文件。照文章的顺序点，编号会和文章里一样。
2. **哈希指纹。** 改文件里的任何一个字符，看送进 SHA-1 的每个 byte、40 位编号变了几位，以及后面四个提交的编号怎么一个接一个跟着变。
3. **分支与合并。** 新建分支、提交、切换、合并、删除，看提交图；下面还有一个冲突实验，两边各填一行字，亲手解决一次冲突。
4. **push 与 pull。** 你、GitHub、同学三份仓库，重现 push 被拒绝，再用 fetch 和 pull 解决。
5. **Pull Request。** 十步走完一个 PR，同时看提交图、终端和 PR 页面。

## 和前后两讲的关系

上一讲讲了数据怎么在网络上从一台电脑到另一台。`git push` 就是一个例子：你的电脑先查 `github.com` 的 IP 地址，再把新提交送过去。

下一讲讲 Cloudflare。这个课程网站本身就是一个 GitHub 仓库：每次往 main 推送，Cloudflare 都会收到通知，取走最新的提交，自动重新发布网站。

再往后，AI 编程工具会直接在你的仓库里改文件、自己运行 `git commit`。那时候最有用的正是这一讲的几样东西：看 `git diff` 知道它改了什么，看提交记录知道它做到哪一步，不满意就回到之前的提交。

## 延伸阅读

- [Pro Git](https://git-scm.com/book/zh/v2)：官方网站上的免费书，有中文版。「Git 内部原理」一章对应这一讲的第五、第六步。
- [GitHub 文档：Pull request 快速入门](https://docs.github.com/en/pull-requests/get-started/pull-request-quickstart)
- [Git 官方文档：Git 3.0 的不兼容改动](https://git-scm.com/docs/BreakingChanges)
