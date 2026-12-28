---
title: "数据库：为什么不能只用一个文件存数据"
description: "留言网站的 8 条留言，存成一个 JSON 文件也能用，直到三件麻烦找上门：越来越大、两个人同时改、写到一半断电。用这 8 行从头走到尾：四句 SQL 各做了什么，索引为什么让 100 万行只看 21 条，两个人点赞为什么会丢一个，事务怎么做到要么全做要么全不做，用户写的话为什么不能拼进命令里。六个可交互实验。"
pubDate: 2026-12-28
tags: ["入门", "数据库", "SQL", "索引"]
lab: /labs/database-basics/
series: ai-mastery
order: 3.4
---

<!-- 本文由 labs-src/database-basics/toy.py 从 article.src.md 生成，查询结果、报错和图都由脚本得到。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

**数据库是一个替你管数据的程序。** 数据还是存在硬盘上的文件里，但别的程序不再直接碰那个文件，而是交一句话给数据库，说要查什么、改什么。

多绕这一道，换来三件事：行再多也找得快，很多人一起改也不丢，写到一半断电也不会留下半截。

## 从一个 JSON 文件开始

接着用 HTTP 那一讲的留言网站。这阵子又来了几条留言，现在一共 8 条。最省事的存法是一个 JSON 文件：一个列表，里面装 8 个字典，每个字典是一条留言。

有人写了一条新留言，网站背后的程序就做这几行：

```python
import json
msgs = json.load(open("messages.json"))
new = {"id": 9, "name": "小林",
       "body": "再来看看", "likes": 0}
msgs.append(new)
with open("messages.json", "w") as f:
    json.dump(msgs, f, ensure_ascii=False)
```

`json.load` 把文件里的文字读成列表和字典，`json.dump` 反过来，把它们写成文字存进文件（`ensure_ascii=False` 上一讲见过，是让汉字照原样存）。`likes` 是这条留言有几个赞。一共三步：**整份读进来，加一条，整份写回去。**

8 条留言，文件才 578 个字节，这样做一点问题都没有。等网站热闹起来，三件麻烦会依次找上门。

**一，越来越大。** 我们造了 100 万条留言，存成一个 JSON 文件，是 101 MB。现在只想给其中一条多加一个赞，也得把这 101 MB 整份读进来，再整份写回去。在一台笔记本上试，每点一次赞，程序要忙约 3.6 s。

**二，两个人一起写。** 小林和小陈同时提交留言，由两个进程各自处理。两边都先读到 8 条，各自加上自己那条，再各自把 9 条写回去。后写的那份盖住了先写的那份，文件里只有 9 条，先写的那条不见了。

**三，写到一半断电。** `open` 后面那个 `"w"`，意思是「先把文件清空，准备从头写」。我们让程序正好在清空之后、写入之前被强行停掉，再去看那个文件：0 个字节。原来的 8 条也没了，再读它就是一句报错：

```
json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```

HTTP 那一讲说过，报「第 1 个字符就不对」，说明对面给的根本不是 JSON。这里是因为文件空了。

三件麻烦各有各的补法，但要自己全补齐，等于自己写一个数据库。不如用现成的：

<figure class="fig">
<svg viewBox="0 0 480 266" role="img" aria-label="左边两个程序直接改同一个文件，右边两个程序都把要求交给数据库，只有数据库碰文件">
<text x="112.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">几个程序直接改文件</text><text x="360.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">都先交给数据库</text><rect x="12.0" y="36.0" width="88.0" height="34.0" rx="6" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="56.0" y="58.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">程序 A</text><rect x="124.0" y="36.0" width="88.0" height="34.0" rx="6" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="168.0" y="58.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">程序 B</text><rect x="260.0" y="36.0" width="88.0" height="34.0" rx="6" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="304.0" y="58.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">程序 A</text><rect x="372.0" y="36.0" width="88.0" height="34.0" rx="6" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="416.0" y="58.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">程序 B</text><line x1="66.0" y1="74.0" x2="90.3" y2="182.2" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M92.0 190.0 L86.0 182.0 L94.0 180.2 z" style="fill:var(--warn)"/><line x1="158.0" y1="74.0" x2="133.7" y2="182.2" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M132.0 190.0 L130.0 180.2 L138.0 182.0 z" style="fill:var(--warn)"/><path d="M68 194 h72 l16 16 v44 h-88 z" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><path d="M140 194 v16 h16" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="112.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">文件</text><line x1="312.0" y1="74.0" x2="331.7" y2="105.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M336.0 112.0 L327.7 106.5 L334.6 102.1 z" style="fill:var(--fg)"/><line x1="408.0" y1="74.0" x2="388.3" y2="105.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M384.0 112.0 L385.4 102.1 L392.3 106.5 z" style="fill:var(--fg)"/><text x="318.0" y="100.0" font-size="14" text-anchor="end" style="fill:var(--muted)">一句话</text><text x="402.0" y="100.0" font-size="14" text-anchor="start" style="fill:var(--muted)">一句话</text><rect x="296.0" y="114.0" width="128.0" height="38.0" rx="6" style="fill:var(--accent);fill-opacity:0.14"/><rect x="296.0" y="114.0" width="128.0" height="38.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="360.0" y="138.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">数据库</text><line x1="360.0" y1="154.0" x2="360.0" y2="182.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M360.0 190.0 L355.9 180.9 L364.1 180.9 z" style="fill:var(--accent)"/><path d="M316 194 h72 l16 16 v44 h-88 z" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><path d="M388 194 v16 h16" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="360.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">文件</text>
</svg>
<figcaption>图 1　看箭头：左边谁都能直接改文件；右边只有数据库碰文件，别的程序只能递话。</figcaption>
</figure>

左边，两个程序都直接改文件，谁也不知道对方在干什么。右边，文件只有数据库一个程序去碰，所有要求都先交到它手里，由它决定先办谁的、怎么写才安全。

常见的数据库有 PostgreSQL、MySQL、SQLite。前两个是一直开着、等别人来找的独立进程，和《程序与进程》那一讲里的网页服务一样。SQLite 小巧得多，不单独开进程，而是一段装在你程序里的代码，浏览器和手机应用里到处都有它。角色是一样的：只有它碰那个文件。这一讲里的查询结果和报错，都是把句子交给真的 SQLite 运行得到的。

## 第一步：列表换成一张表

数据库里存的是**表**。那 8 条留言放进去是这样：

<figure class="fig">
<svg viewBox="0 0 480 293" role="img" aria-label="8 条留言存成一张 4 列 8 行的表">
<rect x="59.0" y="152.0" width="340.0" height="27.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="58.0" y="44.0" width="342.0" height="243.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="58.7" y="44.7" width="340.6" height="26.3" rx="4" style="fill:var(--line);fill-opacity:0.35"/><text x="80.0" y="62.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">id</text><text x="111.0" y="62.5" font-size="15" text-anchor="start" style="fill:var(--muted)">name</text><text x="183.0" y="62.5" font-size="15" text-anchor="start" style="fill:var(--muted)">body</text><text x="369.0" y="62.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">likes</text><text x="80.0" y="89.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="111.0" y="89.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈</text><text x="183.0" y="89.5" font-size="15" text-anchor="start" style="fill:var(--fg)">求拍摄地点</text><text x="369.0" y="89.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><text x="80.0" y="116.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><text x="111.0" y="116.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="183.0" y="116.5" font-size="15" text-anchor="start" style="fill:var(--fg)">照片拍得真好！</text><text x="369.0" y="116.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">10</text><text x="80.0" y="143.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">3</text><text x="111.0" y="143.5" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏</text><text x="183.0" y="143.5" font-size="15" text-anchor="start" style="fill:var(--fg)">是用手机拍的吗？</text><text x="369.0" y="143.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><text x="80.0" y="170.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">4</text><text x="111.0" y="170.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈</text><text x="183.0" y="170.5" font-size="15" text-anchor="start" style="fill:var(--fg)">天空的颜色真好看</text><text x="369.0" y="170.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><text x="80.0" y="197.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">5</text><text x="111.0" y="197.5" font-size="15" text-anchor="start" style="fill:var(--fg)">老周</text><text x="183.0" y="197.5" font-size="15" text-anchor="start" style="fill:var(--fg)">路过，点个赞</text><text x="369.0" y="197.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">0</text><text x="80.0" y="224.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">6</text><text x="111.0" y="224.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="183.0" y="224.5" font-size="15" text-anchor="start" style="fill:var(--fg)">下次一起去拍</text><text x="369.0" y="224.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="80.0" y="251.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">7</text><text x="111.0" y="251.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈</text><text x="183.0" y="251.5" font-size="15" text-anchor="start" style="fill:var(--fg)">周末去过了，很值</text><text x="369.0" y="251.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><text x="80.0" y="278.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">8</text><text x="111.0" y="278.5" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏</text><text x="183.0" y="278.5" font-size="15" text-anchor="start" style="fill:var(--fg)">等更新</text><text x="369.0" y="278.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><text x="80.0" y="32.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">主键</text><line x1="174.0" y1="36.0" x2="338.0" y2="36.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="174.0" y1="36.0" x2="174.0" y2="41.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="338.0" y1="36.0" x2="338.0" y2="41.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="256.0" y="28.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">一列</text><text x="410.0" y="170.5" font-size="15" text-anchor="start" style="fill:var(--accent)">一行</text>
</svg>
<figcaption>图 2　留言表 <code>messages</code>。横着读是一条留言，竖着读是同一种信息；蓝色的编号不重复。</figcaption>
</figure>

一横排叫一**行**，是一条留言；一竖排叫一**列**，每列有名字，每个格子只放一个值。HTTP 那一讲画过这种对应：一个对象变成一行，键变成列名。

最左边的 `id` 是编号，每行一个，**不许重复**，这样的列叫**主键**。有了它，才能准确地说「就是那一条」。名字做不了主键，小陈一个人就有 3 条。「第 4 条」也不行，前面删掉一条，后面全都往前挪，而编号跟着那一行走，不会变。

和 JSON 还有一处不同：有哪些列要**事先说好**。建这张表用的是这样一句话：

```sql
CREATE TABLE messages (
  id    INTEGER PRIMARY KEY,
  name  TEXT,
  body  TEXT,
  likes INTEGER
);
```

`CREATE TABLE` 是「建一张表」。括号里一行说一列：名字，再加上它装什么。`INTEGER` 是整数，`TEXT` 是文字，`PRIMARY KEY` 就是主键。以后想往一个没有的列里写东西，比如把 `name` 错打成 `nam`，数据库当场拒绝：

```
table messages has no column named nam
```

JSON 文件不会这样，它照单全收，等到读的时候才发现有一条少了名字。

## 第二步：四句话，够用一大半

刚才那句建表的话，用的是 **SQL**，跟数据库说话的语言。它和 Python 很不一样：Python 要写清楚怎么一步步做，SQL **只说要什么**，怎么找由数据库自己想办法。

平时用得最多的只有四种：查、加、改、删。

### 查

「小陈写过哪些留言？给我编号和内容。」

```sql
SELECT id, body
FROM messages
WHERE name = '小陈';
```

读的时候不要从第一个词读起，按这个顺序：

1. `FROM messages`：从哪张表里找。
2. `WHERE name = '小陈'`：留下哪些行。这里的一个等号是在问「相等吗」，和 Python 不一样。文字要用**单引号**括起来。
3. `SELECT id, body`：每行只要哪几列。

<figure class="fig">
<svg viewBox="0 0 480 311" role="img" aria-label="查询的三步：选定一张表，留下名字是小陈的三行，只取编号和内容两列">
<rect x="9.0" y="61.0" width="224.0" height="27.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="9.0" y="142.0" width="224.0" height="27.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="9.0" y="223.0" width="224.0" height="27.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="8.0" y="34.0" width="226.0" height="243.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="8.7" y="34.7" width="224.6" height="26.3" rx="4" style="fill:var(--line);fill-opacity:0.35"/><text x="24.0" y="52.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">id</text><text x="49.0" y="52.5" font-size="14" text-anchor="start" style="fill:var(--muted)">name</text><text x="103.0" y="52.5" font-size="14" text-anchor="start" style="fill:var(--muted)">body</text><text x="24.0" y="79.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><text x="49.0" y="79.5" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="103.0" y="79.5" font-size="14" text-anchor="start" style="fill:var(--accent)">求拍摄地点</text><text x="24.0" y="106.5" font-size="14" text-anchor="middle" opacity="0.75" style="fill:var(--muted)">2</text><text x="49.0" y="106.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">小林</text><text x="103.0" y="106.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">照片拍得真好！</text><text x="24.0" y="133.5" font-size="14" text-anchor="middle" opacity="0.75" style="fill:var(--muted)">3</text><text x="49.0" y="133.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">阿敏</text><text x="103.0" y="133.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">是用手机拍的吗？</text><text x="24.0" y="160.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">4</text><text x="49.0" y="160.5" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="103.0" y="160.5" font-size="14" text-anchor="start" style="fill:var(--accent)">天空的颜色真好看</text><text x="24.0" y="187.5" font-size="14" text-anchor="middle" opacity="0.75" style="fill:var(--muted)">5</text><text x="49.0" y="187.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">老周</text><text x="103.0" y="187.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">路过，点个赞</text><text x="24.0" y="214.5" font-size="14" text-anchor="middle" opacity="0.75" style="fill:var(--muted)">6</text><text x="49.0" y="214.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">小林</text><text x="103.0" y="214.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">下次一起去拍</text><text x="24.0" y="241.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">7</text><text x="49.0" y="241.5" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="103.0" y="241.5" font-size="14" text-anchor="start" style="fill:var(--accent)">周末去过了，很值</text><text x="24.0" y="268.5" font-size="14" text-anchor="middle" opacity="0.75" style="fill:var(--muted)">8</text><text x="49.0" y="268.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">阿敏</text><text x="103.0" y="268.5" font-size="14" text-anchor="start" opacity="0.75" style="fill:var(--muted)">等更新</text><rect x="296.0" y="88.0" width="172.0" height="108.0" rx="6" style="stroke:var(--accent);stroke-width:1.4;fill:none"/><rect x="296.7" y="88.7" width="170.6" height="26.3" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><text x="312.0" y="106.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">id</text><text x="337.0" y="106.5" font-size="14" text-anchor="start" style="fill:var(--muted)">body</text><text x="312.0" y="133.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><text x="337.0" y="133.5" font-size="14" text-anchor="start" style="fill:var(--fg)">求拍摄地点</text><text x="312.0" y="160.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">4</text><text x="337.0" y="160.5" font-size="14" text-anchor="start" style="fill:var(--fg)">天空的颜色真好看</text><text x="312.0" y="187.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">7</text><text x="337.0" y="187.5" font-size="14" text-anchor="start" style="fill:var(--fg)">周末去过了，很值</text><text x="8.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--fg)">① FROM：这张表</text><text x="296.0" y="58.0" font-size="15" text-anchor="start" style="fill:var(--fg)">③ SELECT：</text><text x="296.0" y="78.0" font-size="15" text-anchor="start" style="fill:var(--fg)">只要这两列</text><line x1="238.0" y1="155.5" x2="282.0" y2="155.5" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M290.0 155.5 L280.9 159.6 L280.9 151.4 z" style="fill:var(--accent)"/><text x="8.0" y="299.0" font-size="15" text-anchor="start" style="fill:var(--accent)">② WHERE：只留 name 是「小陈」的行（蓝色）</text>
</svg>
<figcaption>图 3　三步把一张大表变成一张小表：先选表，再留行，最后留列。</figcaption>
</figure>

数据库交回来的也是一张小表：

```
id  body
1   求拍摄地点
4   天空的颜色真好看
7   周末去过了，很值
```

大写只是习惯，写成 `select` 一样能用。`SELECT *` 表示所有列都要。末尾的分号表示这句话说完了。

再认两个词，用来排队和截短：

```sql
SELECT name, body FROM messages
ORDER BY id DESC LIMIT 2;
```

```
name  body
阿敏  等更新
小陈  周末去过了，很值
```

`ORDER BY id` 是按编号排，`DESC` 是从大到小，`LIMIT 2` 是只要头两行。合起来就是「最新的两条」。留言网站首页上的列表，背后就是这样一句。

### 加、改、删

```sql
INSERT INTO messages (name, body, likes)
VALUES ('小林', '再来看看', 0);
UPDATE messages SET likes = 11 WHERE id = 2;
DELETE FROM messages WHERE id = 5;
```

依次是：加一行；把编号 2 那行的 `likes` 改成 11；删掉编号 5 那行。`SET` 后面的等号是「把右边的值放进左边」，`WHERE` 后面的等号还是提问。第一句没有给 `id`，SQLite 看到主键是整数，就自动用下一个编号 9。（PostgreSQL、MySQL 要在建表时写明这一列自动编号，不然这句会报错。）三句做完，表变成这样：

<figure class="fig">
<svg viewBox="0 0 480 284" role="img" aria-label="三句话之后的表：编号 2 的赞变成 11，编号 5 被删掉，末尾多了编号 9">
<rect x="21.0" y="143.0" width="340.0" height="27.0" rx="0" style="fill:var(--warn);fill-opacity:0.12"/><rect x="21.0" y="251.0" width="340.0" height="26.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="301.0" y="62.0" width="60.0" height="27.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="20.0" y="8.0" width="342.0" height="270.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="20.7" y="8.7" width="340.6" height="26.3" rx="4" style="fill:var(--line);fill-opacity:0.35"/><text x="42.0" y="26.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">id</text><text x="73.0" y="26.5" font-size="15" text-anchor="start" style="fill:var(--muted)">name</text><text x="145.0" y="26.5" font-size="15" text-anchor="start" style="fill:var(--muted)">body</text><text x="331.0" y="26.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">likes</text><text x="42.0" y="53.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><text x="73.0" y="53.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈</text><text x="145.0" y="53.5" font-size="15" text-anchor="start" style="fill:var(--fg)">求拍摄地点</text><text x="331.0" y="53.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><text x="42.0" y="80.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="73.0" y="80.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="145.0" y="80.5" font-size="15" text-anchor="start" style="fill:var(--fg)">照片拍得真好！</text><text x="331.0" y="80.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">11</text><text x="42.0" y="107.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><text x="73.0" y="107.5" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏</text><text x="145.0" y="107.5" font-size="15" text-anchor="start" style="fill:var(--fg)">是用手机拍的吗？</text><text x="331.0" y="107.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">1</text><text x="42.0" y="134.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><text x="73.0" y="134.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈</text><text x="145.0" y="134.5" font-size="15" text-anchor="start" style="fill:var(--fg)">天空的颜色真好看</text><text x="331.0" y="134.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><text x="42.0" y="161.5" font-size="15" text-anchor="middle" text-decoration="line-through" style="fill:var(--warn)">5</text><text x="73.0" y="161.5" font-size="15" text-anchor="start" text-decoration="line-through" style="fill:var(--warn)">老周</text><text x="145.0" y="161.5" font-size="15" text-anchor="start" text-decoration="line-through" style="fill:var(--warn)">路过，点个赞</text><text x="331.0" y="161.5" font-size="15" text-anchor="middle" text-decoration="line-through" style="fill:var(--warn)">0</text><text x="42.0" y="188.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><text x="73.0" y="188.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="145.0" y="188.5" font-size="15" text-anchor="start" style="fill:var(--fg)">下次一起去拍</text><text x="331.0" y="188.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="42.0" y="215.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">7</text><text x="73.0" y="215.5" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈</text><text x="145.0" y="215.5" font-size="15" text-anchor="start" style="fill:var(--fg)">周末去过了，很值</text><text x="331.0" y="215.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><text x="42.0" y="242.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">8</text><text x="73.0" y="242.5" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏</text><text x="145.0" y="242.5" font-size="15" text-anchor="start" style="fill:var(--fg)">等更新</text><text x="331.0" y="242.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">4</text><text x="42.0" y="269.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">9</text><text x="73.0" y="269.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小林</text><text x="145.0" y="269.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">再来看看</text><text x="331.0" y="269.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">0</text><text x="372.0" y="80.5" font-size="15" text-anchor="start" style="fill:var(--accent)">改：10 → 11</text><text x="372.0" y="161.5" font-size="15" text-anchor="start" style="fill:var(--warn)">删</text><text x="372.0" y="269.5" font-size="15" text-anchor="start" style="fill:var(--accent)">加</text>
</svg>
<figcaption>图 4　三句话各动了一处。编号 5 删掉以后，后面的编号不会往前挪。</figcaption>
</figure>

（看完就把这三句的改动撤掉，后面还是用原来那 8 行。）

改和删都要靠 `WHERE` 说清是哪几行，这是最要小心的地方。

<details class="pause"><summary>停一下：只写 <code>DELETE FROM messages;</code>，会怎样？</summary>

没有 `WHERE`，就是没有限定哪几行，所以每一行都算。

真的运行一遍，8 行全部删掉，表还在，里面是空的。数据库不会问「你确定吗」，它认为你说得很清楚。`UPDATE` 也一样：`UPDATE messages SET likes = 0;` 会把 8 行的赞全部清零。

所以动手之前，先把 `DELETE` 换成 `SELECT *` 跑一次，看看会选中哪几行，对了再换回来。

</details>

## 第三步：交回几行，和看了几行，是两回事

现在看第一件麻烦：行多了怎么办。

「小陈的留言」交回 3 行。可是数据库动手之前，并不知道哪 3 行是。它只能从第 1 行开始，一行一行看名字，一直看到第 8 行：

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="按名字找要把 8 行全看一遍，按主键找只看一行">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">WHERE name = '小陈'</text><rect x="43.0" y="58.0" width="112.0" height="26.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="43.0" y="136.0" width="112.0" height="26.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="43.0" y="214.0" width="112.0" height="26.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="42.0" y="32.0" width="114.0" height="234.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="42.7" y="32.7" width="112.6" height="25.3" rx="4" style="fill:var(--line);fill-opacity:0.35"/><text x="62.0" y="50.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">id</text><text x="91.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--muted)">name</text><text x="62.0" y="76.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="91.0" y="76.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="62.0" y="102.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="91.0" y="102.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="62.0" y="128.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><text x="91.0" y="128.0" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏</text><text x="62.0" y="154.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">4</text><text x="91.0" y="154.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="62.0" y="180.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><text x="91.0" y="180.0" font-size="15" text-anchor="start" style="fill:var(--fg)">老周</text><text x="62.0" y="206.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><text x="91.0" y="206.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="62.0" y="232.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">7</text><text x="91.0" y="232.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="62.0" y="258.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">8</text><text x="91.0" y="258.0" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏</text><path d="M14 71.0 Q23 62.0 32 71.0 Q23 80.0 14 71.0 z" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><circle cx="23" cy="71.0" r="2.6" style="fill:var(--accent)"/><path d="M14 97.0 Q23 88.0 32 97.0 Q23 106.0 14 97.0 z" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><circle cx="23" cy="97.0" r="2.6" style="fill:var(--muted)"/><path d="M14 123.0 Q23 114.0 32 123.0 Q23 132.0 14 123.0 z" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><circle cx="23" cy="123.0" r="2.6" style="fill:var(--muted)"/><path d="M14 149.0 Q23 140.0 32 149.0 Q23 158.0 14 149.0 z" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><circle cx="23" cy="149.0" r="2.6" style="fill:var(--accent)"/><path d="M14 175.0 Q23 166.0 32 175.0 Q23 184.0 14 175.0 z" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><circle cx="23" cy="175.0" r="2.6" style="fill:var(--muted)"/><path d="M14 201.0 Q23 192.0 32 201.0 Q23 210.0 14 201.0 z" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><circle cx="23" cy="201.0" r="2.6" style="fill:var(--muted)"/><path d="M14 227.0 Q23 218.0 32 227.0 Q23 236.0 14 227.0 z" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><circle cx="23" cy="227.0" r="2.6" style="fill:var(--accent)"/><path d="M14 253.0 Q23 244.0 32 253.0 Q23 262.0 14 253.0 z" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><circle cx="23" cy="253.0" r="2.6" style="fill:var(--muted)"/><text x="164.0" y="76.0" font-size="14" text-anchor="start" style="fill:var(--accent)">是</text><text x="164.0" y="102.0" font-size="14" text-anchor="start" style="fill:var(--muted)">不是</text><text x="164.0" y="128.0" font-size="14" text-anchor="start" style="fill:var(--muted)">不是</text><text x="164.0" y="154.0" font-size="14" text-anchor="start" style="fill:var(--accent)">是</text><text x="164.0" y="180.0" font-size="14" text-anchor="start" style="fill:var(--muted)">不是</text><text x="164.0" y="206.0" font-size="14" text-anchor="start" style="fill:var(--muted)">不是</text><text x="164.0" y="232.0" font-size="14" text-anchor="start" style="fill:var(--accent)">是</text><text x="164.0" y="258.0" font-size="14" text-anchor="start" style="fill:var(--muted)">不是</text><text x="8.0" y="290.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">看 8 行，交回 3 行</text><text x="258.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">WHERE id = 5</text><rect x="293.0" y="162.0" width="112.0" height="26.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="292.0" y="32.0" width="114.0" height="234.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="292.7" y="32.7" width="112.6" height="25.3" rx="4" style="fill:var(--line);fill-opacity:0.35"/><text x="312.0" y="50.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">id</text><text x="341.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--muted)">name</text><text x="312.0" y="76.0" font-size="15" text-anchor="middle" opacity="0.5" style="fill:var(--muted)">1</text><text x="341.0" y="76.0" font-size="15" text-anchor="start" opacity="0.5" style="fill:var(--muted)">小陈</text><text x="312.0" y="102.0" font-size="15" text-anchor="middle" opacity="0.5" style="fill:var(--muted)">2</text><text x="341.0" y="102.0" font-size="15" text-anchor="start" opacity="0.5" style="fill:var(--muted)">小林</text><text x="312.0" y="128.0" font-size="15" text-anchor="middle" opacity="0.5" style="fill:var(--muted)">3</text><text x="341.0" y="128.0" font-size="15" text-anchor="start" opacity="0.5" style="fill:var(--muted)">阿敏</text><text x="312.0" y="154.0" font-size="15" text-anchor="middle" opacity="0.5" style="fill:var(--muted)">4</text><text x="341.0" y="154.0" font-size="15" text-anchor="start" opacity="0.5" style="fill:var(--muted)">小陈</text><text x="312.0" y="180.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">5</text><text x="341.0" y="180.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">老周</text><text x="312.0" y="206.0" font-size="15" text-anchor="middle" opacity="0.5" style="fill:var(--muted)">6</text><text x="341.0" y="206.0" font-size="15" text-anchor="start" opacity="0.5" style="fill:var(--muted)">小林</text><text x="312.0" y="232.0" font-size="15" text-anchor="middle" opacity="0.5" style="fill:var(--muted)">7</text><text x="341.0" y="232.0" font-size="15" text-anchor="start" opacity="0.5" style="fill:var(--muted)">小陈</text><text x="312.0" y="258.0" font-size="15" text-anchor="middle" opacity="0.5" style="fill:var(--muted)">8</text><text x="341.0" y="258.0" font-size="15" text-anchor="start" opacity="0.5" style="fill:var(--muted)">阿敏</text><path d="M264 175.0 Q273 166.0 282 175.0 Q273 184.0 264 175.0 z" style="stroke:var(--accent);stroke-width:1.5;fill:none"/><circle cx="273" cy="175.0" r="2.6" style="fill:var(--accent)"/><text x="414.0" y="180.0" font-size="14" text-anchor="start" style="fill:var(--accent)">是</text><text x="258.0" y="290.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">看 1 行，交回 1 行</text>
</svg>
<figcaption>图 5　数一数眼睛：按名字找，8 行都要看；按主键找，直接翻到第 5 行。</figcaption>
</figure>

所以它**看了 8 行，交回 3 行**。第 7 行找到之后也不能停，后面说不定还有。

换成 `WHERE id = 5` 就不一样。这张表的主键是整数，SQLite 就拿它当页码，按从小到大排好存着，像一本按页码装订的书，要第 5 页就直接翻过去，看 1 行就够了。

同一张表，四种问法，看的行数差很多：

| 要什么 | 交回 | 看了 |
| --- | --- | --- |
| 小陈的留言 | 3 行 | 8 行 |
| 编号是 5 的 | 1 行 | 1 行 |
| 最新的两条（按编号倒着排） | 2 行 | 2 行 |
| 赞最多的两条（按 `likes` 倒着排） | 2 行 | 8 行 |

第三行只看 2 行，因为表按编号排好了，从最后往回翻两行就行。第四行没有这个便宜可占：不看完 8 行，就不知道谁的赞最多。

8 行怎么看都快。换成 100 万行，其中小陈写了 20 条，交回 20 行，却要看 1,000,000 行。在同一台笔记本上实测，一次约 41 ms（换一台电脑，数字会变）。听上去不慢，可是如果 100 个人同时来查，一个 CPU 核一个一个地做，排在最后的要等 $100 \times 41 = 4{,}100$ ms，也就是 4.1 s。

## 第四步：索引，另外存一份排好序的目录

书后面常有一份按拼音排的名词索引：先在索引里找到词，看它在第几页，再翻过去。数据库也能这么做：

```sql
CREATE INDEX idx_name ON messages(name);
```

`CREATE INDEX` 是「建一份索引」，给它起名叫 `idx_name`，内容是 `messages` 这张表的 `name` 列。数据库把每一行的名字和编号抄出来，**按名字排好序**，另外存一份：

<figure class="fig">
<svg viewBox="0 0 480 288" role="img" aria-label="左边是按名字排好序的索引，右边是原来的表，小陈的三条索引各指向表里的一行">
<text x="28.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">索引 idx_name</text><text x="250.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">表 messages</text><rect x="29.0" y="114.0" width="118.0" height="28.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="29.0" y="142.0" width="118.0" height="28.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="29.0" y="170.0" width="118.0" height="28.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="251.0" y="58.0" width="218.0" height="28.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="251.0" y="142.0" width="218.0" height="28.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="251.0" y="226.0" width="218.0" height="28.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="28.0" y="30.0" width="120.0" height="252.0" rx="6" style="stroke:var(--ok);stroke-width:1.4;fill:none"/><rect x="28.7" y="30.7" width="118.6" height="27.3" rx="4" style="fill:var(--ok);fill-opacity:0.16"/><text x="37.0" y="49.0" font-size="15" text-anchor="start" style="fill:var(--muted)">name</text><text x="123.0" y="49.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">id</text><text x="37.0" y="77.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="123.0" y="77.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="37.0" y="105.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="123.0" y="105.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><text x="37.0" y="133.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="123.0" y="133.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">1</text><text x="37.0" y="161.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="123.0" y="161.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">4</text><text x="37.0" y="189.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈</text><text x="123.0" y="189.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">7</text><text x="37.0" y="217.0" font-size="15" text-anchor="start" style="fill:var(--fg)">老周</text><text x="123.0" y="217.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><text x="37.0" y="245.0" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏</text><text x="123.0" y="245.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3</text><text x="37.0" y="273.0" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏</text><text x="123.0" y="273.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">8</text><text x="20.0" y="77.0" font-size="13" text-anchor="end" style="fill:var(--muted)">1</text><text x="20.0" y="105.0" font-size="13" text-anchor="end" style="fill:var(--muted)">2</text><text x="20.0" y="133.0" font-size="13" text-anchor="end" style="fill:var(--muted)">3</text><text x="20.0" y="161.0" font-size="13" text-anchor="end" style="fill:var(--muted)">4</text><text x="20.0" y="189.0" font-size="13" text-anchor="end" style="fill:var(--muted)">5</text><text x="20.0" y="217.0" font-size="13" text-anchor="end" style="fill:var(--muted)">6</text><text x="20.0" y="245.0" font-size="13" text-anchor="end" style="fill:var(--muted)">7</text><text x="20.0" y="273.0" font-size="13" text-anchor="end" style="fill:var(--muted)">8</text><rect x="250.0" y="30.0" width="220.0" height="252.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="250.7" y="30.7" width="218.6" height="27.3" rx="4" style="fill:var(--line);fill-opacity:0.35"/><text x="266.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">id</text><text x="291.0" y="49.0" font-size="14" text-anchor="start" style="fill:var(--muted)">name</text><text x="343.0" y="49.0" font-size="14" text-anchor="start" style="fill:var(--muted)">body</text><text x="266.0" y="77.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><text x="291.0" y="77.0" font-size="14" text-anchor="start" style="fill:var(--accent)">小陈</text><text x="343.0" y="77.0" font-size="14" text-anchor="start" style="fill:var(--accent)">求拍摄地点</text><text x="266.0" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="291.0" y="105.0" font-size="14" text-anchor="start" style="fill:var(--muted)">小林</text><text x="343.0" y="105.0" font-size="14" text-anchor="start" style="fill:var(--muted)">照片拍得真好！</text><text x="266.0" y="133.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="291.0" y="133.0" font-size="14" text-anchor="start" style="fill:var(--muted)">阿敏</text><text x="343.0" y="133.0" font-size="14" text-anchor="start" style="fill:var(--muted)">是用手机拍的吗？</text><text x="266.0" y="161.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">4</text><text x="291.0" y="161.0" font-size="14" text-anchor="start" style="fill:var(--accent)">小陈</text><text x="343.0" y="161.0" font-size="14" text-anchor="start" style="fill:var(--accent)">天空的颜色真好看</text><text x="266.0" y="189.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="291.0" y="189.0" font-size="14" text-anchor="start" style="fill:var(--muted)">老周</text><text x="343.0" y="189.0" font-size="14" text-anchor="start" style="fill:var(--muted)">路过，点个赞</text><text x="266.0" y="217.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">6</text><text x="291.0" y="217.0" font-size="14" text-anchor="start" style="fill:var(--muted)">小林</text><text x="343.0" y="217.0" font-size="14" text-anchor="start" style="fill:var(--muted)">下次一起去拍</text><text x="266.0" y="245.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">7</text><text x="291.0" y="245.0" font-size="14" text-anchor="start" style="fill:var(--accent)">小陈</text><text x="343.0" y="245.0" font-size="14" text-anchor="start" style="fill:var(--accent)">周末去过了，很值</text><text x="266.0" y="273.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8</text><text x="291.0" y="273.0" font-size="14" text-anchor="start" style="fill:var(--muted)">阿敏</text><text x="343.0" y="273.0" font-size="14" text-anchor="start" style="fill:var(--muted)">等更新</text><line x1="151.0" y1="128.0" x2="240.1" y2="76.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M247.0 72.0 L241.2 80.1 L237.1 73.1 z" style="fill:var(--accent)"/><line x1="151.0" y1="156.0" x2="239.0" y2="156.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M247.0 156.0 L237.9 160.1 L237.9 151.9 z" style="fill:var(--accent)"/><line x1="151.0" y1="184.0" x2="240.1" y2="236.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M247.0 240.0 L237.1 238.9 L241.2 231.9 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 6　左边的索引（绿框）按名字排好序。同名的挨在一起，顺着编号回到右边的表。</figcaption>
</figure>

看图 6 左边，绿色的就是索引。同名的挨在一起，每一条后面记着编号，顺着编号就能回到右边的表里。往后把索引里的一条简写成「名字 编号」，比如「小陈 4」就是小陈写的 4 号留言。

（谁排前谁排后？电脑里每个字都有一个编号，按编号比大小。「林」是 26,519 号，「陈」是 38,472 号；「小」是 23,567 号，「老」是 32,769 号，「阿」是 38,463 号，所以是小林、小陈、老周、阿敏。索引只要求有一个固定的顺序，这个顺序顺不顺眼没关系。）

为什么排了序就快？因为可以**对半查**。每次看剩下部分正中间的那一条，就能扔掉一半。要找的是**头一条**小陈：

<figure class="fig">
<svg viewBox="0 0 480 286" role="img" aria-label="对半查找头一条小陈：先看第 4 条，再看第 2 条，最后看第 3 条">
<text x="86.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第 1 次</text><rect x="30.0" y="34.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="44.0" y="51.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林 2</text><text x="24.0" y="51.0" font-size="13" text-anchor="end" style="fill:var(--muted)">1</text><rect x="30.0" y="62.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="44.0" y="79.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林 6</text><text x="24.0" y="79.0" font-size="13" text-anchor="end" style="fill:var(--muted)">2</text><rect x="30.0" y="90.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="44.0" y="107.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈 1</text><text x="24.0" y="107.0" font-size="13" text-anchor="end" style="fill:var(--muted)">3</text><rect x="30.0" y="118.0" width="112.0" height="24.0" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><rect x="30.0" y="118.0" width="112.0" height="24.0" rx="4" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="44.0" y="135.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈 4</text><text x="24.0" y="135.0" font-size="13" text-anchor="end" style="fill:var(--muted)">4</text><text x="134.0" y="135.0" font-size="13" text-anchor="end" style="fill:var(--accent)">看</text><rect x="30.0" y="146.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="44.0" y="163.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈 7</text><text x="24.0" y="163.0" font-size="13" text-anchor="end" style="fill:var(--muted)">5</text><rect x="30.0" y="174.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="44.0" y="191.0" font-size="15" text-anchor="start" style="fill:var(--fg)">老周 5</text><text x="24.0" y="191.0" font-size="13" text-anchor="end" style="fill:var(--muted)">6</text><rect x="30.0" y="202.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="44.0" y="219.0" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏 3</text><text x="24.0" y="219.0" font-size="13" text-anchor="end" style="fill:var(--muted)">7</text><rect x="30.0" y="230.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="44.0" y="247.0" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏 8</text><text x="24.0" y="247.0" font-size="13" text-anchor="end" style="fill:var(--muted)">8</text><text x="86.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">小陈，往上找</text><text x="242.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第 2 次</text><rect x="186.0" y="34.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="200.0" y="51.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林 2</text><text x="180.0" y="51.0" font-size="13" text-anchor="end" style="fill:var(--muted)">1</text><rect x="186.0" y="62.0" width="112.0" height="24.0" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><rect x="186.0" y="62.0" width="112.0" height="24.0" rx="4" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="200.0" y="79.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小林 6</text><text x="180.0" y="79.0" font-size="13" text-anchor="end" style="fill:var(--muted)">2</text><text x="290.0" y="79.0" font-size="13" text-anchor="end" style="fill:var(--accent)">看</text><rect x="186.0" y="90.0" width="112.0" height="24.0" rx="4" style="stroke:var(--ok);stroke-width:1.3;fill:none"/><text x="200.0" y="107.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈 1</text><text x="180.0" y="107.0" font-size="13" text-anchor="end" style="fill:var(--muted)">3</text><text x="200.0" y="135.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">小陈 4</text><text x="180.0" y="135.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">4</text><text x="200.0" y="163.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">小陈 7</text><text x="180.0" y="163.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">5</text><text x="200.0" y="191.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">老周 5</text><text x="180.0" y="191.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">6</text><text x="200.0" y="219.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">阿敏 3</text><text x="180.0" y="219.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">7</text><text x="200.0" y="247.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">阿敏 8</text><text x="180.0" y="247.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">8</text><text x="242.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">小林，往下找</text><text x="398.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第 3 次</text><text x="356.0" y="51.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">小林 2</text><text x="336.0" y="51.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">1</text><text x="356.0" y="79.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">小林 6</text><text x="336.0" y="79.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">2</text><rect x="342.0" y="90.0" width="112.0" height="24.0" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><rect x="342.0" y="90.0" width="112.0" height="24.0" rx="4" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="356.0" y="107.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">小陈 1</text><text x="336.0" y="107.0" font-size="13" text-anchor="end" style="fill:var(--muted)">3</text><text x="446.0" y="107.0" font-size="13" text-anchor="end" style="fill:var(--accent)">看</text><text x="356.0" y="135.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">小陈 4</text><text x="336.0" y="135.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">4</text><text x="356.0" y="163.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">小陈 7</text><text x="336.0" y="163.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">5</text><text x="356.0" y="191.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">老周 5</text><text x="336.0" y="191.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">6</text><text x="356.0" y="219.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">阿敏 3</text><text x="336.0" y="219.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">7</text><text x="356.0" y="247.0" font-size="15" text-anchor="start" opacity="0.45" style="fill:var(--muted)">阿敏 8</text><text x="336.0" y="247.0" font-size="13" text-anchor="end" opacity="0.45" style="fill:var(--muted)">8</text><text x="398.0" y="276.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">小陈，就是它</text>
</svg>
<figcaption>图 7　绿框是还没排除的部分，蓝框是正在看的那一条。每看一次，至少扔掉一半。</figcaption>
</figure>

1. 剩下第 1–8 条，看中间的第 4 条（第 4、第 5 条都算正中间，取前面那条），是小陈。头一条要么就是它，要么在它前面，后面的不用看了。
2. 剩下第 1–3 条，看中间的第 2 条，是小林，排在小陈前面。所以头一条在它后面。
3. 剩下第 3 条，看一眼，是小陈。它前面已经没有别的可能，头一条就是它。

看 3 次就找到了。同名的都挨着，接下来往下顺着读：第 3、4、5 条都是小陈，第 6 条是老周，停。最后拿着编号 1、4、7，回表里取那 3 行。表里只看了 3 行，不是 8 行。

### 行数翻倍，只多看一次

8 条时，差别不大。关键在于它怎么增长。图 7 里剩下的是 8、3、1 条，每次都少了一半还多。要问**最多**看几次，就按最倒霉的算，每次只少一半，到最后 1 条也看完为止：

$$
8 \to 4 \to 2 \to 1 \to 0
$$

四个箭头，所以最多看 4 次。100 万条呢？

$$
\begin{aligned}
1{,}000{,}000 &\to 500{,}000 \to 250{,}000 \\
&\to \cdots \to 1 \to 0
\end{aligned}
$$

一直除下去，一共 20 个箭头，**最多看 20 次**。从头看到尾，8 条变 100 万条，要看的行数是原来的 125,000 倍；对半查，只从 4 次变成 20 次。

还是那 100 万行，还是「小陈的留言」，建好索引再跑一次：从 41 ms 变成 0.013 ms，快了约 3,100 倍。查询的那句话一个字都没改，走哪条路是数据库自己选的。

想知道它选了哪条路，在句子前面加上 `EXPLAIN QUERY PLAN`（说说你打算怎么查），它会回答：

```
SCAN messages
SEARCH messages USING INDEX idx_name (name=?)
```

第一行是建索引之前，`SCAN` 是从头看到尾；第二行是之后，`SEARCH … USING INDEX` 是用索引去找。

<details class="pause"><summary>停一下：索引 <code>idx_name</code> 建好了。查「内容里带『拍』字的留言」，它帮得上忙吗？</summary>

帮不上。这份索引是按**名字**排的，它里面连内容都没有，还是得把 8 行从头看到尾。

那给 `body` 也建一份呢？多半还是不行。目录按内容的**开头**排序，而「拍」字可能出现在中间，它前面可以是任何字，不知道该往哪一半去找。这就像拿一本按拼音排的字典，去查「所有含有某个部首的字」。

</details>

## 第五步：做成树，100 万行只翻 3 页

还能更省。索引也存在硬盘上，而硬盘不是一条一条读的，一次至少读一**页**，SQLite 默认一页 4 KB。对半查的头十几次，每次都跳到很远的地方，每次都要另读一页，却只用了那一页里的一条，太浪费。

既然一页已经搬进来了，就把整页都用上。假设一页放得下 3 条，8 条就分成 3 页。再另写一页「目录的目录」，记下每一页的最后一条：

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="8 条索引分成 3 页，上面再加一页记着每一页的最后一条，找老周只要读两页">
<rect x="167.0" y="8.0" width="146.0" height="86.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="181.0" y="30.0" font-size="15" text-anchor="start" style="fill:var(--fg)">…到 小陈 1</text><rect x="171.0" y="39.0" width="138.0" height="24.0" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><text x="181.0" y="56.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">…到 老周 5</text><text x="181.0" y="82.0" font-size="15" text-anchor="start" style="fill:var(--fg)">…到 阿敏 8</text><text x="328.0" y="46.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 1 层</text><text x="8.0" y="134.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 2 层</text><rect x="8.0" y="146.0" width="126.0" height="86.0" rx="6" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="22.0" y="168.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林 2</text><text x="22.0" y="194.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林 6</text><text x="22.0" y="220.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈 1</text><rect x="177.0" y="146.0" width="126.0" height="86.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="191.0" y="168.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈 4</text><text x="191.0" y="194.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈 7</text><rect x="181.0" y="203.0" width="118.0" height="24.0" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><text x="191.0" y="220.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">老周 5</text><rect x="346.0" y="146.0" width="126.0" height="60.0" rx="6" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="360.0" y="168.0" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏 3</text><text x="360.0" y="194.0" font-size="15" text-anchor="start" style="fill:var(--fg)">阿敏 8</text><line x1="192.0" y1="97.0" x2="103.2" y2="139.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M96.0 143.0 L102.5 135.4 L106.0 142.7 z" style="fill:var(--line)"/><line x1="288.0" y1="97.0" x2="376.8" y2="139.5" style="stroke:var(--line);stroke-width:1.5;fill:none"/><path d="M384.0 143.0 L374.0 142.7 L377.5 135.4 z" style="fill:var(--line)"/><line x1="240.0" y1="97.0" x2="240.0" y2="135.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><path d="M240.0 143.0 L235.9 133.9 L244.1 133.9 z" style="fill:var(--accent)"/><text x="71.0" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 1 页</text><text x="240.0" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">第 2 页</text><text x="409.0" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">第 3 页</text>
</svg>
<figcaption>图 8　最上面一页记着「每一页到哪里为止」。找老周：先看上面，再进第 2 页，一共读 2 页。</figcaption>
</figure>

找老周，从最上面那页开始：

1. 小陈 1 排在老周前面，所以不在第一页；老周 5 不在老周前面，所以就在第二页。
2. 翻到第二页，找到老周 5。

读 2 页就到了。（在一页里面怎么找？整页已经在内存里，再对半查就是了，快得可以不算。）这种一层一层往下的形状叫**树**，很多数据库用的这一种叫 **B+ 树**。（SQLite 的索引用的是它的近亲 B 树，差别很小，不影响这里算的数。）

真实的一页远不止放 3 条。按一页 100 条算，每往下一层，能管的条数就乘 100：

$$
\begin{aligned}
\text{1 层：}& \ 100 \\
\text{2 层：}& \ 100 \times 100 = 10{,}000 \\
\text{3 层：}& \ 100 \times 100 \times 100 = 1{,}000{,}000
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="每页放 100 条时，三层就能管一百万条，查找一次只读三页">
<rect x="130.0" y="10.0" width="70.0" height="36.0" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><rect x="130.0" y="10.0" width="70.0" height="36.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="165.0" y="33.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><text x="330.0" y="26.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">1 页</text><text x="330.0" y="46.0" font-size="14" text-anchor="start" style="fill:var(--muted)">管 100 条</text><rect x="20.0" y="96.0" width="44.0" height="36.0" rx="6" style="stroke:var(--ok);stroke-width:1.4;fill:none"/><text x="42.0" y="119.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="80.0" y="96.0" width="44.0" height="36.0" rx="6" style="stroke:var(--ok);stroke-width:1.4;fill:none"/><text x="102.0" y="119.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><rect x="150.0" y="96.0" width="44.0" height="36.0" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><rect x="150.0" y="96.0" width="44.0" height="36.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="172.0" y="119.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">37</text><rect x="262.0" y="96.0" width="44.0" height="36.0" rx="6" style="stroke:var(--ok);stroke-width:1.4;fill:none"/><text x="284.0" y="119.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">100</text><text x="137.0" y="119.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">…</text><text x="228.0" y="119.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">…</text><text x="330.0" y="112.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">100 页</text><text x="330.0" y="132.0" font-size="14" text-anchor="start" style="fill:var(--muted)">管 10,000 条</text><rect x="8.0" y="182.0" width="40.0" height="36.0" rx="6" style="stroke:var(--ok);stroke-width:1.4;fill:none"/><text x="28.0" y="205.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="92.0" y="182.0" width="60.0" height="36.0" rx="4" style="fill:var(--accent);fill-opacity:0.16"/><rect x="92.0" y="182.0" width="60.0" height="36.0" rx="6" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="122.0" y="205.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">3,642</text><rect x="240.0" y="182.0" width="70.0" height="36.0" rx="6" style="stroke:var(--ok);stroke-width:1.4;fill:none"/><text x="275.0" y="205.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10,000</text><text x="70.0" y="205.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">…</text><text x="196.0" y="205.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">…</text><text x="330.0" y="198.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">10,000 页</text><text x="330.0" y="218.0" font-size="14" text-anchor="start" style="fill:var(--muted)">管 1,000,000 条</text><line x1="165.0" y1="48.0" x2="169.9" y2="85.1" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><path d="M171.0 93.0 L165.8 84.5 L173.8 83.4 z" style="fill:var(--accent)"/><line x1="164.0" y1="134.0" x2="133.0" y2="172.8" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><path d="M128.0 179.0 L130.5 169.3 L136.9 174.4 z" style="fill:var(--accent)"/><line x1="165.0" y1="48.0" x2="42.0" y2="94.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="165.0" y1="48.0" x2="102.0" y2="94.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><line x1="165.0" y1="48.0" x2="284.0" y2="94.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/>
</svg>
<figcaption>图 9　蓝色是一次查找走过的路：每层只读 1 页，共 3 页，其余的页碰都不用碰。</figcaption>
</figure>

所以 100 万条，读 3 页就能找到。拿真的 SQLite 文件核对：给 100 万行的 `name` 建索引，拆开文件一层层数，也是 3 层，从上到下是 1、29、4,879 页。它一页平均放了两百来条，比我们假设的 100 还多。

<details class="pause"><summary>停一下：留言涨到 1 亿条，还是一页 100 条，要读几页？</summary>

3 层最多管 $100^3 = 1{,}000{,}000$ 条，不够。再加一层：

$$
100^4 = 100{,}000{,}000
$$

正好 1 亿，所以是 4 层，读 4 页。留言多了 100 倍，只多读 1 页。

</details>

## 第六步：索引不是白来的

索引这么好，给每一列都建一份行不行？可以，但有代价。

**写的时候更累。** 索引是另外一份东西，表改了，它也要跟着改，不然目录就对不上了。加一条留言，要在表里写一行，再在 `idx_name` 里找到该插的位置，写一条。有 $k$ 份索引，加一行就要写 $1 + k$ 处：1 份索引写 2 处，5 份索引写 6 处。只改 `likes` 倒是不用动 `idx_name`，因为名字没变。

**还占地方。** 上面那 100 万行，表是 61.2 MB，加上索引一共 81.3 MB，多了 20.1 MB，差不多是表的三分之一。

所以只给**经常出现在 `WHERE`、`ORDER BY` 后面**的列建。主键不用另外建，按它找本来就快。只有几百行的表也不用建，从头看一遍也就一眨眼。

## 第七步：两个人同时点赞，少了一个

第二件麻烦：一起改。不用文件，用上了数据库，它就自动消失了吗？

小林那条「照片拍得真好！」现在有 10 个赞。有人点赞时，网站的程序这样做：

```python
q1 = "SELECT likes FROM messages WHERE id = 2"
q2 = "UPDATE messages SET likes = ? WHERE id = 2"
row = db.execute(q1).fetchone()
n = row[0] + 1
db.execute(q2, (n,))
```

头两行是两句 SQL，先起个名字放着。`db` 是打开好的数据库：前面已经用 Python 自带的 `sqlite3` 写过一句 `db = sqlite3.connect("site.db", isolation_level=None)`，括号里第二个参数的用处，第九步讲。`db.execute` 是把一句 SQL 交给数据库，`fetchone` 是取回一行，`row[0]` 是这一行的第 0 个值。`q2` 里的问号是给 `n` 留的位置，为什么要这样写，第十一步讲；`(n,)` 是要填进去的值，只有一个时，Python 规定后面也要带个逗号。后三行就是三步：**读出来，加一，写回去。**

现在阿敏和老周同时点了赞，两个进程各走一遍这三步。如果碰巧按这个顺序进行：

<figure class="fig">
<svg viewBox="0 0 480 314" role="img" aria-label="阿敏和老周都读到 10，都写回 11，第二次写盖住了第一次">
<rect x="24.0" y="8.0" width="84.0" height="30.0" rx="6" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="66.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">阿敏</text><line x1="66.0" y1="38.0" x2="66.0" y2="278.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="198.0" y="8.0" width="84.0" height="30.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="240.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">数据库</text><line x1="240.0" y1="38.0" x2="240.0" y2="278.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="372.0" y="8.0" width="84.0" height="30.0" rx="6" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="414.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">老周</text><line x1="414.0" y1="38.0" x2="414.0" y2="278.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="218" y="52" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--fg);stroke-width:1.5"/><text x="240.0" y="71.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">10</text><line x1="214.0" y1="66.0" x2="80.0" y2="66.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M72.0 66.0 L81.1 61.9 L81.1 70.1 z" style="fill:var(--fg)"/><text x="143.0" y="58.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">读到 10</text><text x="74.0" y="92.0" font-size="14" text-anchor="start" style="fill:var(--muted)">10 + 1 = 11</text><line x1="266.0" y1="116.0" x2="400.0" y2="116.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M408.0 116.0 L398.9 120.1 L398.9 111.9 z" style="fill:var(--fg)"/><text x="337.0" y="108.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">读到 10</text><rect x="218" y="102" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--fg);stroke-width:1.5"/><text x="240.0" y="121.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">10</text><text x="406.0" y="142.0" font-size="14" text-anchor="end" style="fill:var(--muted)">10 + 1 = 11</text><line x1="72.0" y1="180.0" x2="206.0" y2="180.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M214.0 180.0 L204.9 184.1 L204.9 175.9 z" style="fill:var(--warn)"/><text x="143.0" y="172.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">改成 11</text><rect x="218" y="166" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="240.0" y="185.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">11</text><line x1="408.0" y1="244.0" x2="274.0" y2="244.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M266.0 244.0 L275.1 239.9 L275.1 248.1 z" style="fill:var(--accent)"/><text x="337.0" y="236.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">改成 11</text><rect x="218" y="230" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.5"/><text x="240.0" y="249.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">11</text><text x="270.0" y="206.0" font-size="15" text-anchor="start" style="fill:var(--warn)">盖住了</text><line x1="240.0" y1="228.0" x2="240.0" y2="205.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M240.0 197.0 L244.1 206.1 L235.9 206.1 z" style="fill:var(--warn)"/><text x="240.0" y="300.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">两个人点赞，只多了 1 个</text>
</svg>
<figcaption>图 10　从上往下是时间，中间方框是格子里的数。橙色的 11 刚写进去，就被另一个 11 盖住。</figcaption>
</figure>

看图 10，阿敏读到 10。她还没写回去，老周也读，读到的还是 10。两边各自算出 11，各自写回 11。第二次写下去的 11，把第一次的 11 盖住了。

两个人点赞，10 变成了 11。**没有任何报错**，每一句 SQL 都执行成功。这种毛病叫**丢失更新**。

有多容易碰上？每个人要和数据库打两次交道，一读一写，自己的读一定在自己的写前面。两个人合起来，先后一共 6 种：

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="两个人读和写的 6 种先后，只有头尾两种得到 12">
<text x="94.0" y="18.0" font-size="14" text-anchor="start" style="fill:var(--muted)">先 → 后</text><text x="400.0" y="18.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">最后</text><text x="16.0" y="48.0" font-size="14" text-anchor="start" style="fill:var(--muted)">1</text><rect x="40.0" y="28.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="75.0" y="47.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏读</text><rect x="118.0" y="28.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="153.0" y="47.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏写</text><rect x="196.0" y="28.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="196.0" y="28.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="231.0" y="47.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周读</text><rect x="274.0" y="28.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="274.0" y="28.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="309.0" y="47.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周写</text><text x="400.0" y="48.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">12</text><text x="424.0" y="48.0" font-size="14" text-anchor="start" style="fill:var(--accent)">对</text><text x="16.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--muted)">2</text><rect x="40.0" y="64.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="75.0" y="83.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏读</text><rect x="118.0" y="64.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="118.0" y="64.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="153.0" y="83.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周读</text><rect x="196.0" y="64.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="231.0" y="83.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏写</text><rect x="274.0" y="64.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="274.0" y="64.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="309.0" y="83.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周写</text><text x="400.0" y="84.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">11</text><text x="424.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--warn)">丢了</text><text x="16.0" y="120.0" font-size="14" text-anchor="start" style="fill:var(--muted)">3</text><rect x="40.0" y="100.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="75.0" y="119.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏读</text><rect x="118.0" y="100.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="118.0" y="100.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="153.0" y="119.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周读</text><rect x="196.0" y="100.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="196.0" y="100.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="231.0" y="119.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周写</text><rect x="274.0" y="100.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="309.0" y="119.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏写</text><text x="400.0" y="120.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">11</text><text x="424.0" y="120.0" font-size="14" text-anchor="start" style="fill:var(--warn)">丢了</text><text x="16.0" y="156.0" font-size="14" text-anchor="start" style="fill:var(--muted)">4</text><rect x="40.0" y="136.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="40.0" y="136.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="75.0" y="155.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周读</text><rect x="118.0" y="136.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="153.0" y="155.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏读</text><rect x="196.0" y="136.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="231.0" y="155.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏写</text><rect x="274.0" y="136.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="274.0" y="136.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="309.0" y="155.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周写</text><text x="400.0" y="156.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">11</text><text x="424.0" y="156.0" font-size="14" text-anchor="start" style="fill:var(--warn)">丢了</text><text x="16.0" y="192.0" font-size="14" text-anchor="start" style="fill:var(--muted)">5</text><rect x="40.0" y="172.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="40.0" y="172.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="75.0" y="191.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周读</text><rect x="118.0" y="172.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="153.0" y="191.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏读</text><rect x="196.0" y="172.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="196.0" y="172.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="231.0" y="191.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周写</text><rect x="274.0" y="172.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="309.0" y="191.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏写</text><text x="400.0" y="192.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">11</text><text x="424.0" y="192.0" font-size="14" text-anchor="start" style="fill:var(--warn)">丢了</text><text x="16.0" y="228.0" font-size="14" text-anchor="start" style="fill:var(--muted)">6</text><rect x="40.0" y="208.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="40.0" y="208.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="75.0" y="227.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周读</text><rect x="118.0" y="208.0" width="70.0" height="28.0" rx="4" style="fill:var(--line);fill-opacity:0.5"/><rect x="118.0" y="208.0" width="70.0" height="28.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="153.0" y="227.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">老周写</text><rect x="196.0" y="208.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="231.0" y="227.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏读</text><rect x="274.0" y="208.0" width="70.0" height="28.0" rx="6" style="stroke:var(--fg);stroke-width:1.4;fill:none"/><text x="309.0" y="227.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">阿敏写</text><text x="400.0" y="228.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">12</text><text x="424.0" y="228.0" font-size="14" text-anchor="start" style="fill:var(--accent)">对</text>
</svg>
<figcaption>图 11　两人各读一次、写一次，一共 6 种先后。中间 4 种，两次读都在两次写之前，都丢了一个赞。</figcaption>
</figure>

只有第一种和最后一种是对的，也就是一个人读完写完，另一个才开始。只要两次读都赶在两次写之前，就会丢。

自己一个人测试，永远是一个做完才点下一个，怎么试都对。真的让两个进程同时跑，各点 1,000 次，最后应该是 $10 + 2{,}000 = 2{,}010$。我们试了 6 次，最后的赞数在 1,010 到 1,023 之间，2,000 个赞里丢了差不多一半。

## 第八步：说「加一」，别说「改成 11」

毛病出在哪？「改成 11」这句话，是根据**早先读到的** 10 算出来的，轮到它执行时，10 已经过时了。

那就不要自己先读，把算的事也交给数据库：

```sql
UPDATE messages SET likes = likes + 1 WHERE id = 2;
```

`likes + 1` 里的 `likes`，是执行到这一刻，格子里的那个数。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="两句加一先后执行，10 变 11 再变 12">
<rect x="24.0" y="8.0" width="84.0" height="30.0" rx="6" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="66.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">阿敏</text><line x1="66.0" y1="38.0" x2="66.0" y2="214.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="198.0" y="8.0" width="84.0" height="30.0" rx="6" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="240.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">数据库</text><line x1="240.0" y1="38.0" x2="240.0" y2="214.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="372.0" y="8.0" width="84.0" height="30.0" rx="6" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="414.0" y="29.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">老周</text><line x1="414.0" y1="38.0" x2="414.0" y2="214.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="218" y="52" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--fg);stroke-width:1.5"/><text x="240.0" y="71.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">10</text><line x1="72.0" y1="110.0" x2="206.0" y2="110.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M214.0 110.0 L204.9 114.1 L204.9 105.9 z" style="fill:var(--accent)"/><text x="143.0" y="102.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">likes + 1</text><rect x="218" y="96" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--accent);stroke-width:1.5"/><text x="240.0" y="115.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">11</text><line x1="408.0" y1="110.0" x2="274.0" y2="110.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M266.0 110.0 L275.1 105.9 L275.1 114.1 z" style="fill:var(--fg)"/><text x="337.0" y="102.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">likes + 1</text><text x="406.0" y="136.0" font-size="14" text-anchor="end" style="fill:var(--muted)">等前一句做完</text><line x1="240.0" y1="126.0" x2="240.0" y2="156.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M240.0 164.0 L235.9 154.9 L244.1 154.9 z" style="fill:var(--accent)"/><text x="228.0" y="152.0" font-size="15" text-anchor="end" style="fill:var(--accent)">再加 1</text><rect x="218" y="166" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--accent);stroke-width:2.2"/><text x="240.0" y="185.5" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">12</text>
</svg>
<figcaption>图 12　两句同时送到，数据库一句一句做。第二句看到的已经是 11。</figcaption>
</figure>

读、算、写三步，现在在数据库里面一口气做完，中间插不进别人。阿敏这句先到，10 变 11；老周这句等一等，轮到它时，格子里是 11，加一得 12。同样两个进程各点 1,000 次，6 次都是 2,010。

让后来的等一等，靠的是**锁**：正在改的那一处先锁上，改完才放开。PostgreSQL 锁的是那一行，改别的行的人不受影响；SQLite 简单些，整个文件同一时刻只让一个人写，好在每次只要几 ms，轮着来通常够用。

<details class="pause"><summary>停一下：有时新的值很难算，一句 SQL 写不下，只能读出来自己算。这时可以写成 <code>UPDATE messages SET likes = 11 WHERE id = 2 AND likes = 10;</code>。两个人都这样写，后到的那句会改几行？</summary>

0 行。

先到的那句，编号是 2、赞是 10，两个条件都成立，改成了 11。后到的那句再看，编号还是 2，赞已经不是 10 了，没有一行符合条件，什么都没改。

数据库会告诉程序「改了 0 行」。程序看到 0，就知道有人抢先了，于是重新读一次，得到 11，再算再写。这样也不会丢。

</details>

## 第九步：事务，要么全做，要么全不做

第三件麻烦：做到一半停了。

留言网站加了一个新功能，读者可以用积分打赏。于是多了一张用户表 `users`，一行一个人，`points` 是他有多少积分。小陈有 30，小林有 5。小陈打赏小林 10 分，要改两行，是两句话：

```sql
UPDATE users SET points = points - 10
WHERE id = 1;
UPDATE users SET points = points + 10
WHERE id = 2;
```

直接对数据库说 SQL，平时每一句做完就各自算数，写进硬盘。如果程序正好在两句之间停掉呢？我们真的让它在这里被强行停掉，再打开数据库看：小陈 20，小林 5。原来两人一共 $30 + 5 = 35$ 分，现在是 $20 + 5 = 25$ 分。10 分从小陈那里扣掉了，没到小林手里，凭空消失。

办法是告诉数据库：这两句是一件事。

```sql
BEGIN;
UPDATE users SET points = points - 10
WHERE id = 1;
UPDATE users SET points = points + 10
WHERE id = 2;
COMMIT;
```

`BEGIN` 是开始，`COMMIT` 是「都说完了，算数」，常叫**提交**（和 Git 的提交同名，是两回事）。夹在中间的几句合起来叫一个**事务**：要么全做，要么全不做。同样在两句之间停掉，再打开看：小陈 30，小林 5，和没开始一样，一分没少。

（用 Python 时要留心：自带的 `sqlite3` 默认会在改动之前替你悄悄说一句 `BEGIN`，要自己再写一句 `db.commit()` 才算数。忘了写，程序一结束，改动就没了，也不报错。第七步那个 `isolation_level=None` 就是关掉这个默认，让每一句各自算数。）

### 它是怎么做到的

写硬盘总有先后，两行不可能在同一瞬间改完。SQLite 默认的办法是先留一条后路：**改之前，把旧的样子抄到另一个文件里**，这个文件叫**日志**。（命令行那一讲的 `app.log` 也叫日志，那是给人看的流水账，和这个不是一回事。）

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="事务的五个时刻，每个时刻停电后重开得到的积分">
<text x="8.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">做完这一步</text><text x="116.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">日志</text><text x="214.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">数据文件</text><text x="332.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">停在这里，重开后</text><text x="8.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--fg)">1 开始</text><rect x="116.0" y="32.0" width="80.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.3;stroke-dasharray:4 4;fill:none"/><text x="156.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">没有</text><rect x="214.0" y="32.0" width="100.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:none"/><text x="242.0" y="53.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">30</text><text x="286.0" y="53.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><text x="332.0" y="53.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">30 和 5</text><text x="398.0" y="53.0" font-size="14" text-anchor="start" style="fill:var(--ok)"></text><text x="8.0" y="95.0" font-size="15" text-anchor="start" style="fill:var(--fg)">2 抄旧值</text><rect x="116.0" y="74.0" width="80.0" height="32.0" rx="4" style="fill:var(--ok);fill-opacity:0.14"/><rect x="116.0" y="74.0" width="80.0" height="32.0" rx="6" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="156.0" y="95.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">30、5</text><rect x="214.0" y="74.0" width="100.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:none"/><text x="242.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">30</text><text x="286.0" y="95.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">5</text><text x="332.0" y="95.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">30 和 5</text><text x="398.0" y="95.0" font-size="14" text-anchor="start" style="fill:var(--ok)">照日志退回</text><text x="8.0" y="137.0" font-size="15" text-anchor="start" style="fill:var(--fg)">3 改小陈</text><rect x="116.0" y="116.0" width="80.0" height="32.0" rx="4" style="fill:var(--ok);fill-opacity:0.14"/><rect x="116.0" y="116.0" width="80.0" height="32.0" rx="6" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="156.0" y="137.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">30、5</text><rect x="214.0" y="116.0" width="100.0" height="32.0" rx="6" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="242.0" y="137.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">20</text><text x="286.0" y="137.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">5</text><text x="332.0" y="137.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">30 和 5</text><text x="398.0" y="137.0" font-size="14" text-anchor="start" style="fill:var(--ok)">照日志退回</text><text x="8.0" y="179.0" font-size="15" text-anchor="start" style="fill:var(--fg)">4 改小林</text><rect x="116.0" y="158.0" width="80.0" height="32.0" rx="4" style="fill:var(--ok);fill-opacity:0.14"/><rect x="116.0" y="158.0" width="80.0" height="32.0" rx="6" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="156.0" y="179.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">30、5</text><rect x="214.0" y="158.0" width="100.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:none"/><text x="242.0" y="179.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">20</text><text x="286.0" y="179.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">15</text><text x="332.0" y="179.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">30 和 5</text><text x="398.0" y="179.0" font-size="14" text-anchor="start" style="fill:var(--ok)">照日志退回</text><text x="8.0" y="221.0" font-size="15" text-anchor="start" style="fill:var(--fg)">5 删日志</text><rect x="116.0" y="200.0" width="80.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.3;stroke-dasharray:4 4;fill:none"/><text x="156.0" y="221.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">没有</text><rect x="214.0" y="200.0" width="100.0" height="32.0" rx="6" style="stroke:var(--line);stroke-width:1.6;fill:none"/><text x="242.0" y="221.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">20</text><text x="286.0" y="221.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">15</text><text x="332.0" y="221.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">20 和 15</text><text x="398.0" y="221.0" font-size="14" text-anchor="start" style="fill:var(--ok)"></text>
</svg>
<figcaption>图 13　数字依次是小陈、小林的积分。绿色是日志里抄着的旧值；日志还在，就照它退回。</figcaption>
</figure>

看图 13，一行是一个时刻（真实的 SQLite 抄的是整页，而且先在内存里改好、最后一起写进数据文件，道理一样）：

1. 开始时没有日志，积分是 30 和 5。
2. 先把旧值 30 和 5 抄进日志，确认它真的写到了硬盘上（用的就是「程序与进程」那一讲说的 `fsync`）。
3. 改小陈，30 变 20。
4. 改小林，5 变 15，也确认写到硬盘上。
5. 删掉日志。**删掉的那一刻，就是提交。**

不管停在哪一刻，下次打开时，数据库只看一件事：日志还在不在。

- 日志还在，说明上次没做完，里面抄着旧值，照着写回去，再把日志删掉。第 2、3、4 刻停下，都回到 30 和 5。
- 日志不在，说明要么还没开始，要么已经做完，什么都不用管。

看最右边一列，只有两种结果，30 和 5，或者 20 和 15，加起来都是 35。没有「做了一半」这种结果，因为「删掉一个文件」只有删了和没删两种可能。

<details class="pause"><summary>停一下：如果断电正好发生在第 2 刻，日志自己才抄到一半，怎么办？</summary>

没关系。日志抄完之前，数据一个字都没动，还是 30 和 5，本来就是对的，不需要靠日志恢复。

剩下的问题是，别把半截日志当真。SQLite 在日志开头留了一个数，记着「里面一共有几页」，一开始写的是 0，等内容全部落到硬盘上，才把它改成真正的页数。打开时看到 0，就知道这份日志没写完，不理它。

</details>

也有倒过来做的：旧的不动，把新的样子先写进日志，写全了就算提交，回头再慢慢抄进数据文件。这叫**预写日志**（WAL），PostgreSQL 用的是这一种，SQLite 也可以切换过去。道理相同：任何时候，硬盘上都有一份完整的。

写到一半发现不对，比如小陈的积分不够，也可以自己说 `ROLLBACK;`，把 `BEGIN` 之后做的全部退回去，这叫**回滚**。

<b>事务不能代替第八步。</b>把点赞的「读」和「写」放进同一个事务，两个人照样可能都读到 10。我们在 PostgreSQL 18 上用默认设置试了，按图 10 的顺序，两边都提交成功，结果还是 11。（SQLite 会让其中一个报错 `database is locked`，不会悄悄丢掉，但得重做。）能一句说完的，就写成一句。

## 三件麻烦，各靠什么解决

| 麻烦 | 靠什么 |
| --- | --- |
| 行越来越多 | 索引：排好序，做成树，只读几页 |
| 几个人一起改 | 锁：一次只让一个人改；一句话说完，不先读再写 |
| 做到一半停了 | 事务：先记日志，要么全做，要么全退回 |

另外还有两件事，几乎每个用数据库的程序都会碰到。

## 第十步：名字只存一份，用时再连起来

现在「小陈」这个名字存在两张表里：`users` 里 1 处，`messages` 里 3 处。他想改名叫「陈一」，就要改 $1 + 3 = 4$ 处，漏掉一处，同一个人就有了两个名字。

办法是名字只存在 `users` 里，留言表不写名字，只写**是几号用户写的**。这一列叫 `user_id`：

<figure class="fig">
<svg viewBox="0 0 480 279" role="img" aria-label="留言表里记着用户编号，顺着编号到用户表里找到名字">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">留言 messages</text><text x="316.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">用户 users</text><rect x="9.0" y="246.0" width="238.0" height="27.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="317.0" y="138.0" width="154.0" height="27.0" rx="0" style="fill:var(--accent);fill-opacity:0.14"/><rect x="8.0" y="30.0" width="240.0" height="243.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="8.7" y="30.7" width="238.6" height="26.3" rx="4" style="fill:var(--line);fill-opacity:0.35"/><text x="23.0" y="48.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">id</text><text x="71.0" y="48.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">user_id</text><text x="113.0" y="48.5" font-size="14" text-anchor="start" style="fill:var(--muted)">body</text><text x="23.0" y="75.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="71.0" y="75.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="113.0" y="75.5" font-size="14" text-anchor="start" style="fill:var(--muted)">求拍摄地点</text><text x="23.0" y="102.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="71.0" y="102.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">2</text><text x="113.0" y="102.5" font-size="14" text-anchor="start" style="fill:var(--muted)">照片拍得真好！</text><text x="23.0" y="129.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="71.0" y="129.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">3</text><text x="113.0" y="129.5" font-size="14" text-anchor="start" style="fill:var(--muted)">是用手机拍的吗？</text><text x="23.0" y="156.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="71.0" y="156.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">1</text><text x="113.0" y="156.5" font-size="14" text-anchor="start" style="fill:var(--muted)">天空的颜色真好看</text><text x="23.0" y="183.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="71.0" y="183.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">4</text><text x="113.0" y="183.5" font-size="14" text-anchor="start" style="fill:var(--muted)">路过，点个赞</text><text x="23.0" y="210.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">6</text><text x="71.0" y="210.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg)">2</text><text x="113.0" y="210.5" font-size="14" text-anchor="start" style="fill:var(--fg)">下次一起去拍</text><text x="23.0" y="237.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">7</text><text x="71.0" y="237.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1</text><text x="113.0" y="237.5" font-size="14" text-anchor="start" style="fill:var(--fg)">周末去过了，很值</text><text x="23.0" y="264.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">8</text><text x="71.0" y="264.5" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">3</text><text x="113.0" y="264.5" font-size="14" text-anchor="start" style="fill:var(--accent)">等更新</text><rect x="316.0" y="57.0" width="156.0" height="135.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="316.7" y="57.7" width="154.6" height="26.3" rx="4" style="fill:var(--line);fill-opacity:0.35"/><text x="333.0" y="75.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">id</text><text x="359.0" y="75.5" font-size="14" text-anchor="start" style="fill:var(--muted)">name</text><text x="440.0" y="75.5" font-size="14" text-anchor="middle" style="fill:var(--muted)">points</text><text x="333.0" y="102.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><text x="359.0" y="102.5" font-size="14" text-anchor="start" style="fill:var(--fg)">小陈</text><text x="440.0" y="102.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">30</text><text x="333.0" y="129.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">2</text><text x="359.0" y="129.5" font-size="14" text-anchor="start" style="fill:var(--fg)">小林</text><text x="440.0" y="129.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">5</text><text x="333.0" y="156.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">3</text><text x="359.0" y="156.5" font-size="14" text-anchor="start" style="fill:var(--accent)">阿敏</text><text x="440.0" y="156.5" font-size="14" text-anchor="middle" style="fill:var(--accent)">12</text><text x="333.0" y="183.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">4</text><text x="359.0" y="183.5" font-size="14" text-anchor="start" style="fill:var(--fg)">老周</text><text x="440.0" y="183.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">8</text><line x1="251.0" y1="205.5" x2="308.1" y2="130.9" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><path d="M313.0 124.5 L310.7 134.2 L304.2 129.3 z" style="fill:var(--muted)"/><line x1="251.0" y1="232.5" x2="309.7" y2="104.8" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><path d="M313.0 97.5 L312.9 107.5 L305.5 104.1 z" style="fill:var(--muted)"/><line x1="251.0" y1="259.5" x2="309.0" y2="158.4" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M313.0 151.5 L312.0 161.4 L304.9 157.4 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 14　看蓝色那一行：8 号留言的 <code>user_id</code> 是 3，顺着箭头找到 3 号用户，是阿敏。</figcaption>
</figure>

以后改名，只改 `users` 里的 1 行。

可是列表上要显示名字，留言表里却没有了，怎么办？查的时候再把两张表接起来：

```sql
SELECT users.name, messages.body
FROM messages
JOIN users ON users.id = messages.user_id
ORDER BY messages.id DESC LIMIT 3;
```

`JOIN users` 是「接上 `users` 这张表」，`ON` 后面说怎么对上：这条留言的 `user_id`，等于谁的 `id`。两张表都有 `id`，所以要写成「表名.列名」。

跟着走一遍。最新的一条是 8 号，它的 `user_id` 是 3；拿 3 去 `users` 里找，是阿敏；两行接成一行。再看 7 号、6 号，一共三行：

```
name  body
阿敏  等更新
小陈  周末去过了，很值
小林  下次一起去拍
```

`users.id` 是主键，每次都能直接翻到，所以接起来不慢。

<details class="pause"><summary>停一下：HTTP 那一讲留了一个问题：一条留言下面可以有好几条回复，JSON 里是数组套数组，表格的一个格子里放不下。该怎么拆？</summary>

再开一张表 `replies`，一行一条回复，用 `message_id` 记着它回的是哪条留言：

| id | message_id | name | body |
| --- | --- | --- | --- |
| 1 | 2 | 站长 | 谢谢！ |

查 2 号留言下面的回复，就是 `SELECT name, body FROM replies WHERE message_id = 2;`。有 100 条回复，也只是多 100 行，不用改表的样子。（这里的 `name` 是为了和 HTTP 那一讲对得上。按这一步的办法，它也该换成 `user_id`。）

`message_id` 会经常出现在 `WHERE` 后面，按第六步的规矩，应该给它建一份索引。

</details>

有一处要留心：如果 2 号留言有 3 条回复，把 `messages` 和 `replies` 接起来，2 号留言会出现 3 次。这时把每一行的赞加起来，10 个赞就变成了 30 个。《用大白话查数据库》那一讲专门讲这个坑。

## 第十一步：用户写的话，不要拼进命令里

小林想留言：`It's 好看`。程序把他写的话拼进 SQL：

```python
body = "It's 好看"
q = ("INSERT INTO messages (name, body) "
     "VALUES ('小林', '" + body + "')")
db.execute(q)
```

`+` 把几段文字接起来；没提到的 `likes`，数据库会让它空着。拼出来，数据库收到的是这样一句：

```sql
INSERT INTO messages (name, body) VALUES ('小林', 'It's 好看')
```

SQL 用单引号表示「文字到此为止」。小林那句话里恰好有一个，于是数据库以为文字是 `It`，后面的 `s 好看` 就成了看不懂的命令：

```
near "s": syntax error
```

这还算走运，只是报错。问题的根子是：**拼在一起之后，数据库分不清哪些字是你写的命令，哪些字是用户写的内容。** 如果有人故意写一段话，先用引号把文字结束掉，再接上一句数据库看得懂的命令，数据库就可能照着执行。这叫 **SQL 注入**，很老的一种漏洞，到今天还常见。

正确的写法是分开送。命令里该放内容的地方写一个问号，内容另外交：

```python
q = ("INSERT INTO messages (name, body) "
     "VALUES (?, ?)")
db.execute(q, ("小林", body))
```

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="拼接时用户的话有一半被当成命令，参数化时命令和内容分开送">
<text x="8.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">拼在一起送</text><text x="11.0" y="51.5" font-size="14" text-anchor="start" style="fill:var(--fg)">… VALUES ('小林', '</text><rect x="145.4" y="32.0" width="27.1" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.15"/><text x="150.4" y="51.5" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--accent)">It</text><rect x="174.4" y="32.0" width="52.0" height="28.0" rx="4" style="fill:var(--warn);fill-opacity:0.15"/><text x="179.4" y="51.5" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--warn)">'s 好看</text><text x="231.4" y="51.5" font-size="14" text-anchor="start" style="fill:var(--fg)">')</text><text x="8.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--muted)">数据库以为：</text><text x="100.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--accent)">内容是 It，</text><text x="176.0" y="84.0" font-size="14" text-anchor="start" style="fill:var(--warn)">后面都是命令，可是看不懂，报错</text><text x="8.0" y="132.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">分开送</text><rect x="8.0" y="144.0" width="236.0" height="32.0" rx="6" style="stroke:var(--fg);stroke-width:1.5;fill:none"/><text x="18.0" y="165.0" font-size="15" text-anchor="start" style="fill:var(--fg)">… VALUES (?, ?)</text><text x="8.0" y="200.0" font-size="14" text-anchor="start" style="fill:var(--muted)">先读命令，意思定死</text><rect x="300.0" y="144.0" width="56.0" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:0.15"/><rect x="300.0" y="144.0" width="56.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="328.0" y="165.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">小林</text><rect x="368.0" y="144.0" width="100.0" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:0.15"/><rect x="368.0" y="144.0" width="100.0" height="32.0" rx="6" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="418.0" y="165.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">It's 好看</text><line x1="296.0" y1="160.0" x2="258.0" y2="160.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M250.0 160.0 L259.1 155.9 L259.1 164.1 z" style="fill:var(--accent)"/><text x="300.0" y="200.0" font-size="14" text-anchor="start" style="fill:var(--accent)">再填空，全是内容</text>
</svg>
<figcaption>图 15　蓝色是数据库当成内容的，橙色是本来是内容、却被当成命令的。分开送，就不会有橙色。</figcaption>
</figure>

数据库先读命令，这时还没有看到用户写的话。它弄清楚了：往 `messages` 加一行，两个空位等着填。命令的意思到这里已经定死，然后才把两个值放进空位。值里不管有什么引号、分号，都只是一串要存起来的字。运行结果，表里多了一行，内容是 `It's 好看`，一个字符不差。

这叫**参数化查询**。各种语言写法略有不同，有的写 `?`，有的写 `%s` 或 `$1`，要点都是两样东西分开送。问号只能代替值，不能代替表名和列名。

自己把引号替换掉行不行？不要这样做，要处理的情况很多，漏一种就是一个洞。让 AI 写操作数据库的代码时，也只要看一眼：用户给的东西，是在问号里，还是被加号、`f"…{body}…"` 拼进了 SQL。

## 第十二步：同一句查询，账单差多少

索引省下的不只是时间。Cloudflare 的数据库 D1，就按「读了多少行」收费，数的是**看了几行**，不是交回几行（2026 年 12 月查的）：

| | 免费版 | 付费版 |
| --- | --- | --- |
| 读 | 每天 5,000,000 行 | 每月含 25,000 M 行，超出每 M 行 \$0.001 |
| 写 | 每天 100,000 行 | 每月含 50 M 行，超出每 M 行 \$1.00 |

（M 是百万。）还是 100 万行的留言表，还是「小陈的留言」。在本机模拟的 D1 里跑，它自己报的读取行数是：没有索引 1,000,000 行，有索引 21 行。21 是小陈的 20 条，加上顺着读时多看的那一条：看到下一个名字，才知道小陈的读完了。（要排序又没有索引时，记的行数还会更多：第三步那句「赞最多的两条」看了 8 行，这个模拟的 D1 记了 16 行，排序那一遍也算。）

免费版一天能查几次？上面一行没有索引，下面一行有索引：

$$
\begin{aligned}
5{,}000{,}000 \div 1{,}000{,}000 &= 5\ \text{次} \\
5{,}000{,}000 \div 21 &\approx 238{,}095\ \text{次}
\end{aligned}
$$

假设每天有 10,000 人点开小陈的主页，一个月 30 天就是 300,000 次。没有索引，一个月读 $300{,}000 \times 1\ \text{M} = 300{,}000$ M 行，得用付费版，超出含的部分是

$$
\begin{aligned}
300{,}000 - 25{,}000 &= 275{,}000\ \text{M 行} \\
275{,}000 \times 0.001 &= 275\ \text{美元}
\end{aligned}
$$

付费版本身每月还有 5 美元的起步价，没算在里面。

有索引，一天只读 $10{,}000 \times 21 = 210{,}000$ 行，免费版都用不完。差别只在那一句 `CREATE INDEX`。

代价也照第六步说的算在写上：每加一条留言，记 2 行写入，表里一行，索引里一行。给这张 100 万行的表补建索引，要一次写 100 万行，超过了免费版一天的 100,000 行。所以想好了要按哪一列查，趁表还小的时候就建。

## 什么时候一个文件就够

只有一个程序在写、数据不多、丢了也能重来，一个 JSON 文件完全够用，比如自己用的小脚本的配置。三件麻烦里碰上任何一件，就换数据库。不想多开一个进程，先用 SQLite，数据库就是一个文件，拷走就能用；好几台服务器要一起读写同一份数据，再用 PostgreSQL、MySQL 或者 D1 这样单独开着的。

数据库里的索引还有别的种类。这一讲的索引按大小排序，找「等于」和「一段范围」很快。后面 RAG 那一讲会见到向量库，它也有索引，只是按「意思像不像」来找。

## 实验里讲了什么

1. **自己写 SQL**：在这两张表上真的执行，结果旁边同时写着交回几行、看了几行，看过的行会亮起来；建一份索引，再跑同一句。
2. **从 8 行到 100 万行**：拖动行数，看从头看到尾和对半查各要看多少次，换算成 D1 一天能查几次。
3. **B+ 树**：调一页放几条，看树有几层；点一个编号，看它一层层往下走。
4. **抢着点赞**：自己安排两个人读和写的先后，把 6 种都试一遍；换成一句 `UPDATE`，再试。
5. **断电**：选在哪一刻断电，比较有事务和没有事务时，两个人的积分对不对得上。
6. **留言里的引号**：同一句话，拼接和参数化两种送法，看数据库把每个字当成了命令还是内容。

## 和前后两讲的关系

上一讲的单子直接写在代码里，程序一结束就没了。这一讲给它找了一个长久的去处，而且你会发现，「列表里装字典」和「表」是同一种形状。代码里那些 `db.execute(…)`，现在也能读懂它送出去的是什么。

下一讲讲 Cloudflare。它会把这个留言网站搬到离访问者近的地方，留言放进 D1，取留言的那句 SQL 就是第二步里的 `ORDER BY id DESC LIMIT`，只是把 2 换成 20。那一讲还会讲到，有的存储为了到处都快，允许你短时间内读到旧的数据，哪些数据能这样放、哪些不能。

再往后，「Agent 跑到一半断电了」那一讲用的也是先记日志、再接着做的办法；《用大白话查数据库》让模型来写 SQL，那时你要能看出它写得对不对。

## 延伸阅读

- SQLite 文档，[Query Planning](https://sqlite.org/queryplanner.html)（一张 7 行的水果表，画出从头看到尾、按主键找、按索引找三种走法）
- SQLite 文档，[Atomic Commit In SQLite](https://sqlite.org/atomiccommit.html)（第九步那份日志的完整过程，每一步硬盘和内存各是什么样子）
- PostgreSQL 文档，[Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html)（默认设置下，两个事务能互相看到什么）
- OWASP，[SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)（各种语言里参数化查询怎么写）
- Markus Winand，[Use The Index, Luke](https://use-the-index-luke.com/)（写给开发者的索引教程，英文）
- SQLite 文档，[Most Widely Deployed SQL Database Engine](https://sqlite.org/mostdeployed.html)（SQLite 都藏在哪些软件里）
- Cloudflare 文档，[D1 Pricing](https://developers.cloudflare.com/d1/platform/pricing/)（按行收费的规则）
