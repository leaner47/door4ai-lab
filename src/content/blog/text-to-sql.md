---
title: "用大白话查数据库：AI 写的 SQL 能跑，为什么数还是错的"
description: "问一句「一共卖了多少」，AI 能替你写出查询，数据库也交回一个数，可这个数不一定对。用 4 张订单、7 行明细从头走到尾：三条都能跑通的查询给出 280、200、560，只有一个是对的。看模型动手前该看见什么、「卖了多少」到底怎么算、连上另一张表为什么会翻倍，再学三道自查、只读权限，以及怎么用几份数据识破碰巧对了的查询。六个实验。"
pubDate: 2026-12-28
tags: ["Agent", "SQL", "text-to-SQL", "数据分析"]
lab: /labs/text-to-sql/
series: ai-mastery
order: 118
---

<!-- 本文由 labs-src/text-to-sql/toy.py 从 article.src.md 生成，查询结果、报错和图都由脚本真实跑出；PostgreSQL 那几句由同目录的 pg_check.sh 跑出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

有一类问题，答案不在任何一段文字里，得把很多行数据加起来才有，比如「一共卖了多少」。这类问题的做法是分工：**模型写查询，数据库来算。** 查询用 SQL 写，所以这件事叫 text-to-SQL。

难的地方不在写不出来，也不在报错。报错会告诉你哪里错了。难的是**查询跑通了，数是错的，没有任何提示**。错的来源主要有两个：没人告诉模型「卖了多少」按什么规矩算；连上另一张表以后，同一笔钱被加了好几遍。

这一讲用两张小表和一个问题走到底：**「一共卖了多少？」** 表小到每个数都能心算，所以错在哪一步，你能亲眼看见。

## 一个问题，三个数

RAG 那一讲里的青竹咖啡馆，开了一个网上小店（店和数据都是虚构的）。订单存在表 `orders` 里，一共 4 行：

| id | customer | city | amount | status |
| --- | --- | --- | --- | --- |
| 1 | 小林 | 上海 | 100 | paid |
| 2 | 小林 | 上海 | 60 | paid |
| 3 | 阿敏 | 北京 | 80 | refunded |
| 4 | 老吴 | 上海 | 40 | paid |

五列依次是订单号、谁买的、哪个城市、金额（元）、状态。`paid` 是已付款，`refunded` 是已退款：3 号订单的 80 元已经退回去了。

每张订单里买了什么，存在另一张表 `order_items` 里，一共 7 行：

| order_id | product | price |
| --- | --- | --- |
| 1 | 咖啡豆 | 55 |
| 1 | 滤纸 | 15 |
| 1 | 马克杯 | 30 |
| 2 | 手冲壶 | 60 |
| 3 | 咖啡豆 | 55 |
| 3 | 挂耳 | 25 |
| 4 | 电子秤 | 40 |

`order_id` 说明这一行属于哪张订单。1 号订单有 3 样，价钱是 $55 + 15 + 30 = 100$，正好等于上面表里的金额；另外三张也对得上。

店主问：「一共卖了多少？」模型每次写出的查询不一定相同，下面三条都有可能（查询是为这一讲安排好的，结果是在 SQLite 里真的跑出来的）：

```sql
-- 第一条：得到 280
SELECT SUM(amount) FROM orders;

-- 第二条：得到 200
SELECT SUM(amount) FROM orders
WHERE status = 'paid';

-- 第三条：得到 560
SELECT SUM(o.amount)
FROM orders AS o
JOIN order_items AS i
  ON i.order_id = o.id;
```

三条都没有报错，三个数差得很远。对的是 200：3 号订单退了款，钱没有留下来。写法现在看不懂没关系，后面一条一条拆开，看另外两个数是怎么来的。

## 为什么不能用检索

先回答一个更靠前的问题：RAG 那一讲已经会从资料里找东西了，为什么不直接拿来用？

把 4 张订单各写成一句话，当成 4 块资料，问「一共卖了多少」。检索会按像不像排个序，交回前 $k$ 块。取 $k = 3$，模型就只看见 3 张订单，第 4 张它连有没有都不知道。

<figure class="fig">
<svg viewBox="0 0 480 210" role="img" aria-label="检索只交回三行，查询会把四行都过一遍">
<text x="8.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">检索：交回最像的 3 行</text><rect x="8.0" y="38.0" width="78.0" height="40.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="47.0" y="64.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 号 100</text><rect x="94.0" y="38.0" width="78.0" height="40.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="133.0" y="64.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2 号 60</text><rect x="180.0" y="38.0" width="78.0" height="40.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="219.0" y="64.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3 号 80</text><rect x="394.0" y="38.0" width="78.0" height="40.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.6;stroke-dasharray:4 4"/><text x="433.0" y="64.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">4 号 40</text><line x1="266.0" y1="58.0" x2="290.0" y2="58.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M298.0 58.0 L288.9 62.1 L288.9 53.9 z" style="fill:var(--muted)"/><text x="306.0" y="64.0" font-size="16" text-anchor="start" style="fill:var(--warn)">总数？</text><text x="472.0" y="100.0" font-size="15" text-anchor="end" style="fill:var(--warn)">这一行没交回来</text><text x="8.0" y="146.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">查询：每一行都过一遍</text><rect x="8.0" y="160.0" width="78.0" height="40.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="47.0" y="186.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">1 号 100</text><rect x="94.0" y="160.0" width="78.0" height="40.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="133.0" y="186.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2 号 60</text><rect x="180.0" y="160.0" width="78.0" height="40.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="219.0" y="186.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3 号 80</text><rect x="266.0" y="160.0" width="78.0" height="40.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="305.0" y="186.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">4 号 40</text><line x1="352.0" y1="180.0" x2="376.0" y2="180.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M384.0 180.0 L374.9 184.1 L374.9 175.9 z" style="fill:var(--muted)"/><text x="392.0" y="186.0" font-size="16" text-anchor="start" style="fill:var(--fg)">一个数</text>
</svg>
<figcaption>图 1　上面是检索：取前 3 行，第 4 行模型根本没看见。下面是查询：由数据库把 4 行全部过一遍，只交回一个数。</figcaption>
</figure>

找一段话，漏掉别的没关系；求总数，**漏一行就错**。检索的本事是「挑出最像的几条」，求总数要的是「一条都不能少」，两件事方向相反。

2024 年有一篇论文（TAG）拿一批数据库上的问题比过这两条路，题目除了查数，还故意要求一点常识或推理。检索的做法一道都没答对；让模型写 SQL 的，平均答对 17%。后者也不高，论文说推理题尤其难：比如「挑出最讽刺的 3 条评论」，SQL 自己判断不了什么叫讽刺。而检索的 0，论文给的解释是它把精确计算全推给了模型。

<details class="pause"><summary>停一下：不检索，把表里所有的行全塞给模型，让它自己加，行不行？</summary>

4 行当然行。换成 10 万张订单算一下：一行写成 `1 | 小林 | 上海 | 100 | paid`，平均 12 个 token（用 Token 那一讲实验页里的 o200k 分词器数的，下同），10 万行就是

$$
100\,000 \times 12 = 1\,200\,000
$$

也就是 120 万个 token，每问一次都要重付一遍。就算窗口放得下，模型也是一个 token 一个 token 往下写的，让它心算 10 万个数的和，中间错一位都不会有提示。数据库做这件事又快又准，这正是它的本行。

</details>

## 一条查询是怎么算的

数据库那一讲讲过 `FROM`、`WHERE`、`SELECT`。这里只多一个词 `SUM`，意思是「加起来」。拿第二条查询来看，还是从 `FROM` 读起：

1. `FROM orders`：拿来 `orders` 这张表，4 行。
2. `WHERE status = 'paid'`：一行一行问「状态是不是 `paid`」，答「是」的留下，剩 3 行。
3. `SELECT SUM(amount)`：把留下的行的 `amount` 加起来。

<figure class="fig">
<svg viewBox="0 0 480 202" role="img" aria-label="一条查询的三步：四行、三行、一个数">
<text x="6.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">① FROM orders</text><text x="206.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">② WHERE 留下已付款的</text><text x="396.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">③ SUM</text><rect x="6.0" y="36.0" width="164.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="16.0" y="57.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="88.0" y="57.5" font-size="15" text-anchor="end" style="fill:var(--fg)">100</text><text x="100.0" y="57.5" font-size="15" text-anchor="start" style="fill:var(--fg)">paid</text><line x1="174.0" y1="52.0" x2="194.0" y2="52.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M202.0 52.0 L192.9 56.1 L192.9 47.9 z" style="fill:var(--muted)"/><rect x="206.0" y="36.0" width="164.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="216.0" y="57.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="288.0" y="57.5" font-size="15" text-anchor="end" style="fill:var(--fg)">100</text><text x="300.0" y="57.5" font-size="15" text-anchor="start" style="fill:var(--fg)">paid</text><rect x="6.0" y="76.0" width="164.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="16.0" y="97.5" font-size="15" text-anchor="start" style="fill:var(--fg)">2 号</text><text x="88.0" y="97.5" font-size="15" text-anchor="end" style="fill:var(--fg)">60</text><text x="100.0" y="97.5" font-size="15" text-anchor="start" style="fill:var(--fg)">paid</text><line x1="174.0" y1="92.0" x2="194.0" y2="92.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M202.0 92.0 L192.9 96.1 L192.9 87.9 z" style="fill:var(--muted)"/><rect x="206.0" y="76.0" width="164.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="216.0" y="97.5" font-size="15" text-anchor="start" style="fill:var(--fg)">2 号</text><text x="288.0" y="97.5" font-size="15" text-anchor="end" style="fill:var(--fg)">60</text><text x="300.0" y="97.5" font-size="15" text-anchor="start" style="fill:var(--fg)">paid</text><rect x="6.0" y="116.0" width="164.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="16.0" y="137.5" font-size="15" text-anchor="start" style="fill:var(--fg)">3 号</text><text x="88.0" y="137.5" font-size="15" text-anchor="end" style="fill:var(--fg)">80</text><text x="100.0" y="137.5" font-size="15" text-anchor="start" style="fill:var(--fg)">refunded</text><line x1="174.0" y1="132.0" x2="194.0" y2="132.0" style="stroke:var(--line);stroke-width:1.8;fill:none"/><path d="M202.0 132.0 L192.9 136.1 L192.9 127.9 z" style="fill:var(--line)"/><rect x="206.0" y="116.0" width="164.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.6;stroke-dasharray:4 4"/><text x="288.0" y="137.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">拿掉了</text><rect x="6.0" y="156.0" width="164.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="16.0" y="177.5" font-size="15" text-anchor="start" style="fill:var(--fg)">4 号</text><text x="88.0" y="177.5" font-size="15" text-anchor="end" style="fill:var(--fg)">40</text><text x="100.0" y="177.5" font-size="15" text-anchor="start" style="fill:var(--fg)">paid</text><line x1="174.0" y1="172.0" x2="194.0" y2="172.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M202.0 172.0 L192.9 176.1 L192.9 167.9 z" style="fill:var(--muted)"/><rect x="206.0" y="156.0" width="164.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="216.0" y="177.5" font-size="15" text-anchor="start" style="fill:var(--fg)">4 号</text><text x="288.0" y="177.5" font-size="15" text-anchor="end" style="fill:var(--fg)">40</text><text x="300.0" y="177.5" font-size="15" text-anchor="start" style="fill:var(--fg)">paid</text><line x1="374.0" y1="112.0" x2="394.0" y2="112.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M402.0 112.0 L392.9 116.1 L392.9 107.9 z" style="fill:var(--muted)"/><rect x="406.0" y="92.0" width="66.0" height="40.0" rx="5" style="fill:var(--ok);fill-opacity:0.16;stroke:var(--ok);stroke-width:2"/><text x="439.0" y="118.0" font-size="19" text-anchor="middle" font-weight="600" style="fill:var(--ok)">200</text>
</svg>
<figcaption>图 2　同一条查询分三步看：4 行，留下 3 行，加成 1 个数。中间那个虚线框就是被 <code>WHERE</code> 拿掉的 3 号订单。</figcaption>
</figure>

$$
100 + 60 + 40 = 200
$$

记住这个顺序：**先凑出一堆行，再筛，最后才加**。后面两个错都出在「加」之前：一个是该筛掉的没筛掉，一个是凑出来的行变多了。

## 第一次：列名是猜的

现在让模型来写。它只有两个工具：`get_schema` 看表结构，`run_sql` 执行一条查询、把结果交回来。便条怎么写、程序怎么执行，工具调用那一讲都讲过，这里只看内容。

开始时，系统提示里只有一句话：「数据库里有两张表：orders、order_items。」模型没有先看表结构，直接写了一条：

```
模型  run_sql("SELECT SUM(total) FROM orders;")
工具  错误：no such column: total
```

`total` 是它猜的。很多系统里订单金额确实叫 `total`，可这张表里叫 `amount`。数据库找不到这一列，就把话说得很明白：没有 `total` 这一列。

程序把这句报错原样交回去，模型下一圈就知道该先看看表：

```
模型  get_schema()
工具  （两张表的列名，加上每张表的前 3 行，下一节给出原文）
模型  run_sql("SELECT SUM(amount) FROM orders;")
工具  280
模型  一共卖了 280 元。
```

报错、交回去、改对，这个圈就是 Agent Loop 那一讲讲的循环。LangChain 的 SQL Agent 教程也是这么走的：列出表，读表结构，写查询，执行，报错就改。

这一圈修好的是列名。**光靠报错来改，能改好的只有会报错的错。** 最后那个 280 没有报错，所以循环到这里就停了，把错的数交了出去。

## 第二次：跑通了，是 280

280 是这么来的：

$$
100 + 60 + 80 + 40 = 280
$$

中间那个 80 是 3 号订单，已经退款了。模型看得见 `status` 这一列，但没有人告诉它，算「卖了多少」要不要去掉退款。

这件事表里确实没写，它是店里的规矩，叫**口径**：一个词到底按什么算。「卖了多少」可以有好几种口径，每一种都说得通：

- 所有下过的单，退没退都算：280。
- 只算钱真的留下来的：200。
- 按发货算、按签收算、扣掉运费算……

该用哪一种，只有店主知道。所以要写下来，放到模型看得见的地方。最顺手的位置就是 `get_schema` 交回的内容里，跟在表结构后面。加上之后，模型动手前看见的是三样东西。

第一样是**列名**：

```sql
CREATE TABLE orders (
  id INTEGER, customer TEXT, city TEXT,
  amount INTEGER, status TEXT
);
CREATE TABLE order_items (
  order_id INTEGER, product TEXT, price INTEGER
);
```

第二样是**几行样例**：

```
orders 的前 3 行：
  1 | 小林 | 上海 | 100 | paid
  2 | 小林 | 上海 | 60 | paid
  3 | 阿敏 | 北京 | 80 | refunded
order_items 的前 3 行：
  1 | 咖啡豆 | 55
  1 | 滤纸 | 15
  1 | 马克杯 | 30
```

第三样是**口径**：

> 口径：「卖了多少」只算已付款的订单，把订单金额加起来；已退款的、还没付款的都不算。

三样各管一件事，少了哪样，错法都不一样：

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="看见的东西越全，查询结果越接近对">
<text x="40.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">列名</text><text x="98.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">样例</text><text x="156.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">口径</text><text x="200.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">token</text><text x="268.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">数据库交回</text><rect x="8.0" y="34.0" width="464.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><line x1="34.0" y1="51.0" x2="46.0" y2="51.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="92.0" y1="51.0" x2="104.0" y2="51.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="150.0" y1="51.0" x2="162.0" y2="51.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="200.0" y="56.5" font-size="15" text-anchor="start" style="fill:var(--fg)">12</text><text x="268.0" y="56.5" font-size="15" text-anchor="start" style="fill:var(--muted)">报错：没有 total 这一列</text><rect x="8.0" y="74.0" width="464.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><path d="M34.0 91.0 L38.5 96.0 L47.0 85.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="92.0" y1="91.0" x2="104.0" y2="91.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="150.0" y1="91.0" x2="162.0" y2="91.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="200.0" y="96.5" font-size="15" text-anchor="start" style="fill:var(--fg)">51</text><text x="268.0" y="96.5" font-size="15" text-anchor="start" style="fill:var(--warn)">280　混进了退款</text><rect x="8.0" y="114.0" width="464.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><path d="M34.0 131.0 L38.5 136.0 L47.0 125.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><path d="M92.0 131.0 L96.5 136.0 L105.0 125.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="150.0" y1="131.0" x2="162.0" y2="131.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="200.0" y="136.5" font-size="15" text-anchor="start" style="fill:var(--fg)">142</text><text x="268.0" y="136.5" font-size="15" text-anchor="start" style="fill:var(--warn)">280　混进了退款</text><rect x="8.0" y="154.0" width="464.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><path d="M34.0 171.0 L38.5 176.0 L47.0 165.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="92.0" y1="171.0" x2="104.0" y2="171.0" style="stroke:var(--line);stroke-width:2;fill:none"/><path d="M150.0 171.0 L154.5 176.0 L163.0 165.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><text x="200.0" y="176.5" font-size="15" text-anchor="start" style="fill:var(--fg)">82</text><text x="268.0" y="176.5" font-size="15" text-anchor="start" style="fill:var(--warn)">空的　没有一行对得上</text><rect x="8.0" y="194.0" width="464.0" height="34.0" rx="5" style="fill:var(--ok);fill-opacity:0.12;stroke:var(--ok);stroke-width:1.8"/><path d="M34.0 211.0 L38.5 216.0 L47.0 205.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><path d="M92.0 211.0 L96.5 216.0 L105.0 205.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><path d="M150.0 211.0 L154.5 216.0 L163.0 205.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><text x="200.0" y="216.5" font-size="15" text-anchor="start" style="fill:var(--fg)">174</text><text x="268.0" y="216.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">200</text>
</svg>
<figcaption>图 3　打勾的是给模型看的东西。五行里只有最下面一行对，中间三行都没有报错。</figcaption>
</figure>

从上往下看：

- **什么都没有**：列名靠猜，报错。
- **有列名**：不报错了，可是得到 280。
- **再加样例**：能看见有一行写着 `refunded`，但还是没人说要去掉它，仍然是 280。
- **有列名和口径，没有样例**：模型知道只算已付款的，却不知道表里把「已付款」写成 `paid`，于是写成 `status = '已付款'`。没有一行对得上，结果是空的。
- **三样都有**：写成 `status = 'paid'`，得到 200。

第四行要多看一眼。0 行加起来，SQL 交回的不是 0，而是 `NULL`，意思是「没有值」。同样没有报错，程序要是把它当成 0，就会告诉店主「一分钱都没卖出去」。

连同开头那句话，三样加起来一共 174 个 token，其中口径只占 32 个，却是从 280 到 200 的关键。这个现象在大规模测试里也看得到：2023 年的 BIRD 测试集给每道题配了一小段「外部知识」（口径、公式、某个值在表里怎么写），GPT-4 不看这段话，在开发集（公开出来给大家调试用的那部分题）上答对 30.90%；看了，答对 46.35%。

<details class="pause"><summary>停一下：有人把口径写成了 <code>status &lt;&gt; 'refunded'</code>（状态不是已退款），在这 4 张订单上算出来是多少？这样写有没有问题？</summary>

也是 200。4 张订单里只有 3 号是 `refunded`，去掉它，剩下的 3 张正好都是 `paid`。

问题在以后。哪天有人下了单还没付款，状态是 `pending`，这张订单「不是已退款」，会被算进来，可钱还没到。口径说的是「只算已付款」，查询就该写成 `status = 'paid'`，不要写成「去掉已退款」。现在两种写法碰巧相等，后面讲怎么评的时候，会专门让它露馅。

</details>

### 口径写在哪里

小店写一句话就够。公司里的口径散落在各处，OpenAI 在 2026 年 1 月介绍过他们内部的数据 Agent，给模型准备了六层上下文，依次是：表结构和过去别人写过的查询、专家写的表和列的说明、生成这张表的那段代码、公司文档里的指标定义、用户纠正过它的话、临时去表里看一眼。其中大半都是在回答同一个问题：**这一列、这个词，到底是什么意思。**

如果口径没写，或者有两种都说得通，模型应该问一句：「退款的算不算？」这比给出一个看起来很确定的数好得多。

## 第三次：多连一张表，变成 560

有了口径，是不是就没事了？再看第三条查询。这次店主问的是：「一共卖了多少？都卖了哪些东西？」商品名在明细表里，模型就把两张表连了起来。列完商品，它又在连好的这堆行上顺手求了总数：

```sql
SELECT SUM(o.amount)
FROM orders AS o
JOIN order_items AS i
  ON i.order_id = o.id;
```

`AS o` 是给表起个短名字，`o.amount` 就是订单表的 `amount`。`JOIN … ON` 在数据库那一讲见过，意思是：拿每一张订单，去明细表里找 `order_id` 等于它的行，**找到几行，就拼出几行**。那时一条留言只对得上一个用户，行数不变；这次一张订单能对上好几行明细。那一讲还提醒过一句：留言连上回复再数赞，会数多。这次就把这个坑从头走一遍。

这里先不管退款，只看连表这一步。逐张订单走一遍：

1. 1 号订单在明细里找到 3 行，于是拼出 3 行。订单自己的那几列，每一行都照抄一份，包括金额 100。
2. 2 号找到 1 行，拼出 1 行，金额 60。
3. 3 号找到 2 行，拼出 2 行，金额 80 抄了两遍。
4. 4 号找到 1 行，拼出 1 行，金额 40。

<figure class="fig">
<svg viewBox="0 0 480 288" role="img" aria-label="四张订单连上明细以后变成七行，金额跟着重复">
<text x="6.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">orders：4 行</text><text x="262.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">连起来以后：7 行</text><rect x="6.0" y="70.0" width="132.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="16.0" y="90.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="86.0" y="90.5" font-size="15" text-anchor="end" style="fill:var(--fg)">100</text><line x1="140.0" y1="85.0" x2="260.0" y2="49.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><rect x="262.0" y="34.0" width="212.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="272.0" y="54.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="322.0" y="54.5" font-size="15" text-anchor="start" style="fill:var(--fg)">咖啡豆</text><text x="462.0" y="54.5" font-size="15" text-anchor="end" style="fill:var(--fg)">100</text><line x1="140.0" y1="85.0" x2="260.0" y2="85.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><rect x="262.0" y="70.0" width="212.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="272.0" y="90.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="322.0" y="90.5" font-size="15" text-anchor="start" style="fill:var(--fg)">滤纸</text><text x="462.0" y="90.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">100</text><line x1="140.0" y1="85.0" x2="260.0" y2="121.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><rect x="262.0" y="106.0" width="212.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="272.0" y="126.5" font-size="15" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="322.0" y="126.5" font-size="15" text-anchor="start" style="fill:var(--fg)">马克杯</text><text x="462.0" y="126.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">100</text><rect x="6.0" y="142.0" width="132.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="16.0" y="162.5" font-size="15" text-anchor="start" style="fill:var(--fg)">2 号</text><text x="86.0" y="162.5" font-size="15" text-anchor="end" style="fill:var(--fg)">60</text><line x1="140.0" y1="157.0" x2="260.0" y2="157.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><rect x="262.0" y="142.0" width="212.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="272.0" y="162.5" font-size="15" text-anchor="start" style="fill:var(--fg)">2 号</text><text x="322.0" y="162.5" font-size="15" text-anchor="start" style="fill:var(--fg)">手冲壶</text><text x="462.0" y="162.5" font-size="15" text-anchor="end" style="fill:var(--fg)">60</text><rect x="6.0" y="196.0" width="132.0" height="30.0" rx="5" style="fill:var(--muted);fill-opacity:0.16;stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 3"/><text x="16.0" y="216.5" font-size="15" text-anchor="start" style="fill:var(--fg)">3 号</text><text x="86.0" y="216.5" font-size="15" text-anchor="end" style="fill:var(--fg)">80</text><text x="96.0" y="216.5" font-size="14" text-anchor="start" style="fill:var(--muted)">退款</text><line x1="140.0" y1="211.0" x2="260.0" y2="193.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><rect x="262.0" y="178.0" width="212.0" height="30.0" rx="5" style="fill:var(--muted);fill-opacity:0.16;stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 3"/><text x="272.0" y="198.5" font-size="15" text-anchor="start" style="fill:var(--fg)">3 号</text><text x="322.0" y="198.5" font-size="15" text-anchor="start" style="fill:var(--fg)">咖啡豆</text><text x="462.0" y="198.5" font-size="15" text-anchor="end" style="fill:var(--fg)">80</text><line x1="140.0" y1="211.0" x2="260.0" y2="229.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><rect x="262.0" y="214.0" width="212.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3"/><text x="272.0" y="234.5" font-size="15" text-anchor="start" style="fill:var(--fg)">3 号</text><text x="322.0" y="234.5" font-size="15" text-anchor="start" style="fill:var(--fg)">挂耳</text><text x="462.0" y="234.5" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">80</text><rect x="6.0" y="250.0" width="132.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="16.0" y="270.5" font-size="15" text-anchor="start" style="fill:var(--fg)">4 号</text><text x="86.0" y="270.5" font-size="15" text-anchor="end" style="fill:var(--fg)">40</text><line x1="140.0" y1="265.0" x2="260.0" y2="265.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><rect x="262.0" y="250.0" width="212.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="272.0" y="270.5" font-size="15" text-anchor="start" style="fill:var(--fg)">4 号</text><text x="322.0" y="270.5" font-size="15" text-anchor="start" style="fill:var(--fg)">电子秤</text><text x="462.0" y="270.5" font-size="15" text-anchor="end" style="fill:var(--fg)">40</text>
</svg>
<figcaption>图 4　每张订单有几样商品，就被抄成几行，金额也跟着抄几遍。橙色的三行是多抄出来的，灰色虚线框是退款的那张。</figcaption>
</figure>

4 行变成了 $3 + 1 + 2 + 1 = 7$ 行。然后轮到 `SUM`。它不知道哪几行是抄出来的，只管一行一行往上加：

$$
\begin{aligned}
&\;100 + 100 + 100 + 60 \\
&+ 80 + 80 + 40 = 560
\end{aligned}
$$

把同一张订单的几行合在一起写，更容易看清：

$$
\begin{aligned}
&\;100 \times 3 + 60 \times 1 \\
&+ 80 \times 2 + 40 \times 1 = 560
\end{aligned}
$$

一张订单有几样商品，它的金额就被算几遍。用 $a_i$ 表示第 $i$ 张订单的金额，$n_i$ 表示它有几样商品，一般的写法就是：

$$
\begin{aligned}
\text{想要的} &= \sum_i a_i \\
\text{得到的} &= \sum_i a_i\, n_i
\end{aligned}
$$

只有每张订单都恰好 1 样商品（$n_i = 1$）时，两个数才相等。这种错在英文里叫 fan-out（扇出）：一行散开成好几行。

560 正好是 280 的两倍，这是凑巧。1 号多算 2 遍 100，3 号多算 1 遍 80，合起来多了 $200 + 80 = 280$。要是 1 号买了 4 样，就会得到 $400 + 60 + 160 + 40 = 660$，大约 2.4 倍。所以不能指望「除以 2」来补救。

### 两个错会叠在一起

忘了去退款是一个错，连表翻倍是另一个错，互不相干。把口径加进第三条查询，写上 `WHERE o.status = 'paid'`，得到的是：

$$
100 \times 3 + 60 \times 1 + 40 \times 1 = 400
$$

退款去掉了，翻倍还在。四种组合摆在一起：

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="四种写法各加了哪些数">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--fg)">去掉退款：</text><text x="83.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">200</text><rect x="8.8" y="28.0" width="81.3" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="49.4" y="47.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">100</text><rect x="91.7" y="28.0" width="48.1" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="115.7" y="47.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">60</text><rect x="141.4" y="28.0" width="31.5" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="157.1" y="47.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">40</text><text x="8.0" y="86.0" font-size="15" text-anchor="start" style="fill:var(--fg)">没去退款：</text><text x="83.0" y="86.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">280</text><rect x="8.8" y="94.0" width="81.3" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="49.4" y="113.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">100</text><rect x="91.7" y="94.0" width="48.1" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="115.7" y="113.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">60</text><rect x="141.4" y="94.0" width="64.7" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.16;stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 3"/><text x="173.7" y="113.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">80</text><rect x="207.7" y="94.0" width="31.5" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="223.4" y="113.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">40</text><text x="8.0" y="152.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连了明细，去掉退款：</text><text x="158.0" y="152.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">400</text><rect x="8.8" y="160.0" width="81.3" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="49.4" y="179.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">100</text><rect x="91.7" y="160.0" width="81.3" height="28.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="132.3" y="179.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">100</text><rect x="174.5" y="160.0" width="81.3" height="28.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="215.1" y="179.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">100</text><rect x="257.4" y="160.0" width="48.1" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="281.4" y="179.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">60</text><rect x="307.1" y="160.0" width="31.5" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="322.9" y="179.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">40</text><text x="8.0" y="218.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连了明细，没去退款：</text><text x="158.0" y="218.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">560</text><rect x="8.8" y="226.0" width="81.3" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="49.4" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">100</text><rect x="91.7" y="226.0" width="81.3" height="28.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="132.3" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">100</text><rect x="174.5" y="226.0" width="81.3" height="28.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6"/><text x="215.1" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">100</text><rect x="257.4" y="226.0" width="48.1" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="281.4" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">60</text><rect x="307.1" y="226.0" width="64.7" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.16;stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 3"/><text x="339.4" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">80</text><rect x="373.4" y="226.0" width="64.7" height="28.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.6;stroke-dasharray:4 3"/><text x="405.7" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">80</text><rect x="439.7" y="226.0" width="31.5" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="455.4" y="245.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">40</text>
</svg>
<figcaption>图 5　每一格是加进去的一个数，长度和金额成比例。蓝色是该算的，四条里都正好是 200；灰色虚线是没去掉的退款，橙色是连表抄出来的重复。</figcaption>
</figure>

四条里的蓝色都是 $100 + 60 + 40 = 200$，多出来的就是灰色和橙色。灰色是第一个错，橙色是第二个错，要各改各的。**只改对一个，数也会小下去一截，很容易以为已经改好了。**

<details class="pause"><summary>停一下：假如 1 号订单只买了 1 样东西，第三条查询会得到多少？假如四张订单都只有 1 样呢？</summary>

1 号从 3 遍变成 1 遍：

$$
\begin{aligned}
&\;100 \times 1 + 60 \times 1 \\
&+ 80 \times 2 + 40 \times 1 = 360
\end{aligned}
$$

四张都只有 1 样时，$100 + 60 + 80 + 40 = 280$，和不连表一模一样，看不出任何问题。

这就是它难防的地方：小店刚开张，每单只卖一样东西，连表这一处一直看不出毛病。直到有一天有人一单买了两样，数字开始悄悄变大，而查询一个字都没改过。

</details>

## 先问一行代表什么

怎么防？先弄清楚一件事：**手上这张表，一行代表什么。** 这叫表的粒度。

- `orders` 一行是一张订单，`amount` 是这张订单的钱。
- `order_items` 一行是订单里的一样商品，`price` 是这样商品的钱。
- 两张表连起来以后，一行是**一样商品**，不再是一张订单。

`amount` 属于订单，却在「一行一样商品」的表上求和，所以会重复。规矩可以写成一句话：**求和的那一列，要和一行代表的东西对得上。** 按这个规矩，有三种改法。

**一、不需要就不连。** 只问总数，商品名用不上，回到第二条查询，200。

**二、连了，就加明细自己的钱。** 一行是一样商品，那就加这样商品的 `price`：

```sql
SELECT SUM(i.price)
FROM orders AS o
JOIN order_items AS i
  ON i.order_id = o.id
WHERE o.status = 'paid';
```

$$
\underbrace{55 + 15 + 30}_{1\ \text{号}} + \underbrace{60}_{2\ \text{号}} + \underbrace{40}_{4\ \text{号}} = 200
$$

这样写有个前提：每张订单的明细加起来正好等于订单金额。要是还有运费、满减，两边就会差出这一部分。

**三、先把明细收成一张订单一行，再连。** 既想要总金额，又想要一共几样商品时用它：

```sql
SELECT SUM(o.amount), SUM(c.n)
FROM orders AS o
JOIN (SELECT order_id, COUNT(*) AS n
      FROM order_items GROUP BY order_id) AS c
  ON c.order_id = o.id
WHERE o.status = 'paid';
```

括号里先跑：`GROUP BY order_id` 把订单号相同的行归成一组，`COUNT(*)` 数出每组几行。`AS n` 给数出来的这一列起名叫 `n`，`AS c` 给括号里的结果起名叫 `c`，后面就能把它当成一张表来连。7 行收成 4 行，每张订单正好 1 行，再去连，就不会散开了。

<figure class="fig">
<svg viewBox="0 0 480 274" role="img" aria-label="先把明细按订单数成四行，再和订单表连接，仍然是四行">
<text x="6.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">明细：7 行</text><text x="176.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">先数好：4 行</text><text x="340.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">再连：还是 4 行</text><rect x="6.0" y="34.0" width="118.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="53.5" font-size="14" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="54.0" y="53.5" font-size="14" text-anchor="start" style="fill:var(--fg)">咖啡豆</text><line x1="126.0" y1="48.0" x2="174.0" y2="82.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="6.0" y="68.0" width="118.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="87.5" font-size="14" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="54.0" y="87.5" font-size="14" text-anchor="start" style="fill:var(--fg)">滤纸</text><line x1="126.0" y1="82.0" x2="174.0" y2="82.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="6.0" y="102.0" width="118.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="121.5" font-size="14" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="54.0" y="121.5" font-size="14" text-anchor="start" style="fill:var(--fg)">马克杯</text><line x1="126.0" y1="116.0" x2="174.0" y2="82.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="176.0" y="68.0" width="110.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="186.0" y="87.5" font-size="14" text-anchor="start" style="fill:var(--fg)">1 号　3 样</text><line x1="290.0" y1="82.0" x2="328.0" y2="82.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M336.0 82.0 L326.9 86.1 L326.9 77.9 z" style="fill:var(--accent)"/><rect x="340.0" y="68.0" width="134.0" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="350.0" y="87.5" font-size="14" text-anchor="start" style="fill:var(--fg)">1 号</text><text x="416.0" y="87.5" font-size="14" text-anchor="end" style="fill:var(--fg)">100</text><text x="428.0" y="87.5" font-size="14" text-anchor="start" style="fill:var(--fg)">3 样</text><rect x="6.0" y="136.0" width="118.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="155.5" font-size="14" text-anchor="start" style="fill:var(--fg)">2 号</text><text x="54.0" y="155.5" font-size="14" text-anchor="start" style="fill:var(--fg)">手冲壶</text><line x1="126.0" y1="150.0" x2="174.0" y2="150.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="176.0" y="136.0" width="110.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="186.0" y="155.5" font-size="14" text-anchor="start" style="fill:var(--fg)">2 号　1 样</text><line x1="290.0" y1="150.0" x2="328.0" y2="150.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M336.0 150.0 L326.9 154.1 L326.9 145.9 z" style="fill:var(--accent)"/><rect x="340.0" y="136.0" width="134.0" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="350.0" y="155.5" font-size="14" text-anchor="start" style="fill:var(--fg)">2 号</text><text x="416.0" y="155.5" font-size="14" text-anchor="end" style="fill:var(--fg)">60</text><text x="428.0" y="155.5" font-size="14" text-anchor="start" style="fill:var(--fg)">1 样</text><rect x="6.0" y="170.0" width="118.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="189.5" font-size="14" text-anchor="start" style="fill:var(--fg)">3 号</text><text x="54.0" y="189.5" font-size="14" text-anchor="start" style="fill:var(--fg)">咖啡豆</text><line x1="126.0" y1="184.0" x2="174.0" y2="201.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="6.0" y="204.0" width="118.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="223.5" font-size="14" text-anchor="start" style="fill:var(--fg)">3 号</text><text x="54.0" y="223.5" font-size="14" text-anchor="start" style="fill:var(--fg)">挂耳</text><line x1="126.0" y1="218.0" x2="174.0" y2="201.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="176.0" y="187.0" width="110.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="186.0" y="206.5" font-size="14" text-anchor="start" style="fill:var(--fg)">3 号　2 样</text><line x1="290.0" y1="201.0" x2="328.0" y2="201.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M336.0 201.0 L326.9 205.1 L326.9 196.9 z" style="fill:var(--accent)"/><rect x="340.0" y="187.0" width="134.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.16;stroke:var(--muted);stroke-width:1.6;stroke-dasharray:4 3"/><text x="350.0" y="206.5" font-size="14" text-anchor="start" style="fill:var(--fg)">3 号</text><text x="416.0" y="206.5" font-size="14" text-anchor="end" style="fill:var(--fg)">80</text><text x="428.0" y="206.5" font-size="14" text-anchor="start" style="fill:var(--fg)">2 样</text><rect x="6.0" y="238.0" width="118.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="14.0" y="257.5" font-size="14" text-anchor="start" style="fill:var(--fg)">4 号</text><text x="54.0" y="257.5" font-size="14" text-anchor="start" style="fill:var(--fg)">电子秤</text><line x1="126.0" y1="252.0" x2="174.0" y2="252.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><rect x="176.0" y="238.0" width="110.0" height="28.0" rx="5" style="fill:var(--muted);fill-opacity:0.08;stroke:var(--muted);stroke-width:1.2"/><text x="186.0" y="257.5" font-size="14" text-anchor="start" style="fill:var(--fg)">4 号　1 样</text><line x1="290.0" y1="252.0" x2="328.0" y2="252.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M336.0 252.0 L326.9 256.1 L326.9 247.9 z" style="fill:var(--accent)"/><rect x="340.0" y="238.0" width="134.0" height="28.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.6"/><text x="350.0" y="257.5" font-size="14" text-anchor="start" style="fill:var(--fg)">4 号</text><text x="416.0" y="257.5" font-size="14" text-anchor="end" style="fill:var(--fg)">40</text><text x="428.0" y="257.5" font-size="14" text-anchor="start" style="fill:var(--fg)">1 样</text>
</svg>
<figcaption>图 6　先在明细表里把每张订单数成一行，再去连。每张订单只对上一行，金额就只出现一次。</figcaption>
</figure>

去掉退款之后，金额是 200，商品是 $3 + 1 + 1 = 5$ 样，一次都拿到了。

这样写也有个前提：每张订单在明细里至少有一行。假如又来一张 60 元的已付款订单，明细还没录，该得的是 260，这条查询交回的却还是 200：普通的 `JOIN` 在明细那边找不到能拼的行，就把整张订单丢掉了，同样不报错。把 `JOIN` 换成 `LEFT JOIN`，左边的订单一张都不丢，对不上的地方空着，得到 260。

还有一种常见的补法，**不要用**：`SUM(DISTINCT o.amount)`，意思是「一样的数只加一次」。重复的 100 确实只剩一个，配上去退款的条件，加的是 $100 + 60 + 40$，在这 4 张订单上也得到 200。但它分不清「同一张订单抄了三遍」和「三张订单碰巧都是 100 元」，后面会看到它怎么错。

## 三道自查

规矩讲了，模型还是会写错，人也会。好在这类错有办法自己查出来。每一道都是再多跑一条小查询。把它们写进系统提示，让模型交答案之前先跑一遍，那个「出错就改」的圈里，就多了一种不靠报错也能发现的错。

**第一道，数行数。** 求和之前，参加求和的有几行？里面有几张不同的订单？第三条查询这样查：

```sql
SELECT COUNT(*), COUNT(DISTINCT o.id)
FROM orders AS o
JOIN order_items AS i
  ON i.order_id = o.id;
```

得到 7 和 4。7 行里只有 4 张订单，说明有订单被抄了好几遍，这时去加订单金额一定会重复。加的是订单的钱，就要一张订单一行，两个数相等才放心。（换成改法二，加的是明细的 `price`，本来就该一样商品一行，行数比订单多不算错。）如果得到 0 行，也要停下来，八成是条件写错了，就像前面那个 `'已付款'`。还要看一眼不同的订单有几张：拿同样的条件直接在 `orders` 上数一遍，那边要是更多，就是有订单没连上，整张丢了。

**第二道，换条路再算一遍。** 同一个数，用另一张表再算一次：条件不变，把 `amount` 换成明细表的 `price`。第三条查询得 560，换条路得 $55 + 15 + 30 + 60 + 55 + 25 + 40 = 280$。对不上，至少有一条是错的。（前提和改法二一样：明细加起来等于订单金额。）

**第三道，拆开看分项。** 按 `status` 分组，把总数拆成几份：

```sql
SELECT status, SUM(amount)
FROM orders GROUP BY status;
```

得到 `paid` 200，`refunded` 80。先看加起来是不是等于总数：$200 + 80 = 280$，等于。再看**每一份该不该算进来**：口径说只算已付款的，这里却有一份 `refunded`。第一条查询的错就这样露出来了。

前面见过的能跑通的查询里挑五条，再加一条新的，叫它「只看上海」：

```sql
SELECT SUM(amount) FROM orders
WHERE city = '上海';
```

开头的第一、二、三条，图里依次叫「直接加」「去退款」「连明细」。六条各过一遍三道自查：

<figure class="fig">
<svg viewBox="0 0 480 274" role="img" aria-label="六条查询过三道自查的结果">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">查询</text><text x="206.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">数行数</text><text x="288.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">换条路</text><text x="370.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">拆分项</text><text x="444.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">得数</text><text x="8.0" y="56.0" font-size="15" text-anchor="start" style="fill:var(--fg)">直接加</text><rect x="170.0" y="34.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="206.0" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><rect x="252.0" y="34.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="288.0" y="55.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><rect x="334.0" y="34.0" width="72.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="370.0" y="55.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">抓到</text><text x="444.0" y="56.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">280</text><text x="8.0" y="96.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连明细</text><rect x="170.0" y="74.0" width="72.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="206.0" y="95.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">抓到</text><rect x="252.0" y="74.0" width="72.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="288.0" y="95.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">抓到</text><rect x="334.0" y="74.0" width="72.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="370.0" y="95.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">抓到</text><text x="444.0" y="96.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">560</text><text x="8.0" y="136.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连明细，去退款</text><rect x="170.0" y="114.0" width="72.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="206.0" y="135.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">抓到</text><rect x="252.0" y="114.0" width="72.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="288.0" y="135.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">抓到</text><rect x="334.0" y="114.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="370.0" y="135.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><text x="444.0" y="136.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">400</text><text x="8.0" y="176.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连明细，DISTINCT</text><rect x="170.0" y="154.0" width="72.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="206.0" y="175.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">抓到</text><rect x="252.0" y="154.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="288.0" y="175.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><rect x="334.0" y="154.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="370.0" y="175.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><text x="444.0" y="176.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">200</text><text x="8.0" y="216.0" font-size="15" text-anchor="start" style="fill:var(--fg)">只看上海</text><rect x="170.0" y="194.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="206.0" y="215.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><rect x="252.0" y="194.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="288.0" y="215.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><rect x="334.0" y="194.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="370.0" y="215.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><text x="444.0" y="216.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">200</text><text x="8.0" y="256.0" font-size="15" text-anchor="start" style="fill:var(--fg)">去退款</text><rect x="170.0" y="234.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="206.0" y="255.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><rect x="252.0" y="234.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="288.0" y="255.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><rect x="334.0" y="234.0" width="72.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="370.0" y="255.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">没事</text><text x="444.0" y="256.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">200</text>
</svg>
<figcaption>图 7　六条查询都不报错。「抓到」说明这道自查发现了问题。留意倒数第二行：三道都说没事，可它答的是另一个问题。</figcaption>
</figure>

横着看，有三件事：

- **每一道都会漏。** 第一条「直接加」，前两道都说没事，因为它的毛病不是重复，只有拆分项才抓得到。「连明细，去退款」正好反过来，前两道抓到，第三道说没事。所以不能只做一道。「换条路」在这六条里抓到的，「数行数」也都抓到了，它的长处在别处：订单金额录错了，或者明细少了一行，数行数看不出来，两条路的得数却会对不上。
- **「连明细，DISTINCT」数是对的，第一道仍然报警。** 警报没有错：写法有隐患，只是这一批数据还没让它发作。
- **「只看上海」三道全过，得数也是 200，可它是错的。** 它筛的是城市，和退款没有任何关系。只因为唯一的退款订单在北京，留下的恰好是同样的 3 张。

最后这条，光看这批数据算出来的数字，发现不了。能发现它的办法有两个：读一眼 `WHERE` 写了什么；或者换一份数据再跑，后面会讲。

所以一个好的回答不该只有一个数。让模型把**怎么算的**一起说出来：

> 一共卖了 200 元。只算已付款的订单，共 3 张；另有 1 张 80 元已退款，没有算进来。

店主不懂 SQL 也能看出这句话对不对。如果它写的是「上海的 3 张订单」，一眼就露馅了。

## 有几百张表的时候

两张表的说明是 174 个 token，平均一张表 87 个。公司里有 500 张表，全放进去就是

$$
87 \times 500 = 43\,500
$$

个 token（按这两张小表推算；真实的表动辄几十上百列，只会更多）。而且一大半和问题无关。

办法是分两步：先找表，再写查询。给每张表写几句说明，把**说明**做成向量存起来；问题来了，先检索出最像的几张表，只把这几张的结构交给模型。这就是 RAG，只不过找的不是答案，而是「答案该去哪张表里算」。OpenAI 那个内部 Agent 面对的是 7 万个数据集，走的就是这条路。

说明写得好不好，直接决定找不找得对。他们的员工抱怨说，很多表长得差不多，有的包含没登录的用户，有的不包含，光看列名分不出来。所以一张表的说明至少要有三样：**一行代表什么，哪些行不在里面，多久更新一次。** 第一样就是前面说的粒度，写在这里，模型在动手连表之前就能看到：

> orders 一行是一张订单；order_items 一行是订单里的一样商品。

## 只给它一个只读账号

模型写什么，程序就执行什么，这件事本身有风险：它要是写了一条 `DELETE FROM orders`，订单就没了。它不一定是使坏，也可能只是理解错了「把退款的清掉」。

容易想到的办法是查开头：只有以 `SELECT` 或者 `WITH` 开头的才执行（正常的查询也常用 `WITH` 开头，先起个名字，后面再用）。这样**不够**，原因有两个：

- 一段文字里可以有两条语句，用分号隔开：`SELECT 1; DELETE FROM orders;`。开头那条是 `SELECT`，后面那条不是。有的数据库接口一次只肯执行一条，有的会一口气全执行。
- 在 PostgreSQL（一种常用的数据库）里，`WITH` 里面可以放删除。这是官方文档写明的正常用法：删掉一批行，再把删掉的内容交给后面那一句用。

第二种情况写出来是这样，`RETURNING amount` 是「把删掉的那些行的金额交出来」：

```sql
WITH gone AS (
  DELETE FROM orders RETURNING amount
)
SELECT SUM(amount) FROM gone;
```

在 PostgreSQL 18 里真的跑一遍，它交回 280，看着就是一条普通的求和；再去数 `orders`，剩 0 行。

可靠的办法是不看它写了什么，而是**从根上不给它改的权力**：在数据库里专门开一个账号，只允许查这几张表。这样不管语句长什么样，只要是它自己直接去改数据，都执行不了（还剩函数这一个缺口，下面会说）。换成这样的账号，再跑上面那条 `WITH`，PostgreSQL 回的是：

```
ERROR:  permission denied for table orders
```

意思是「对 `orders` 这张表没有权限」，表里还是 4 行。SQLite 没有账号，办法是用只读方式打开数据库文件，这时执行 `DELETE`，它回的是 `attempt to write a readonly database`，意思是「试图往只读的数据库里写」。

两种办法放在一起看：

<figure class="fig">
<svg viewBox="0 0 480 202" role="img" aria-label="四种语句分别遇到查开头和只读账号两种防护">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">模型写的语句</text><text x="312.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">只查开头</text><text x="420.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">只读账号</text><text x="8.0" y="56.0" font-size="15" text-anchor="start" style="fill:var(--fg)">SELECT …</text><rect x="264.0" y="34.0" width="96.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="312.0" y="56.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">放行</text><rect x="372.0" y="34.0" width="96.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="420.0" y="56.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">放行</text><text x="8.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--fg)">DELETE …</text><rect x="264.0" y="76.0" width="96.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="312.0" y="98.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">拦下</text><rect x="372.0" y="76.0" width="96.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="420.0" y="98.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">拦下</text><text x="8.0" y="140.0" font-size="15" text-anchor="start" style="fill:var(--fg)">SELECT …; DELETE …</text><rect x="264.0" y="118.0" width="96.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="312.0" y="140.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">放过去了</text><rect x="372.0" y="118.0" width="96.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="420.0" y="140.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">拦下</text><text x="8.0" y="182.0" font-size="15" text-anchor="start" style="fill:var(--fg)">WITH … DELETE … SELECT …</text><rect x="264.0" y="160.0" width="96.0" height="34.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="312.0" y="182.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">放过去了</text><rect x="372.0" y="160.0" width="96.0" height="34.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="420.0" y="182.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">拦下</text>
</svg>
<figcaption>图 8　只看开头是不是 <code>SELECT</code> 或 <code>WITH</code>，下面两条会被放过去，数据就没了。只读账号不看写法，图里这几种改数据的都执行不了。</figcaption>
</figure>

OpenAI 有一个数据分析的示例项目，说明里也是这么建议的：账号只给查询的权限，能调用的函数也要收紧（用 `SELECT` 调一个函数，函数里面照样可能删数据，而 PostgreSQL 里新建的函数，默认谁都能调用）；只检查 SQL 的开头，管不住权限。

只读还不够，查询也可能把数据库拖垮。再加两道上限：

**时间上限。** 连两张表时忘了写怎么对上，只写了 `FROM orders, order_items`，数据库会把每张订单和每一行明细都配一遍。我们的小表是 $4 \times 7 = 28$ 行，每张订单的金额都被加了 7 遍，得到 $280 \times 7 = 1960$。换成 10 万张订单、30 万行明细：

$$
10^5 \times (3 \times 10^5) = 3 \times 10^{10} \ \text{行}
$$

假设数据库每秒能处理 $10^7$ 行（示意），要跑

$$
\frac{ 3 \times 10^{10} }{10^7} = 3000\ \text{s} = 50\ \text{min}
$$

一条写错的查询就能占住数据库这么久。所以要规定超过多长时间就掐断，上面那个示例项目定的是每条最多 30 s。

**行数上限。** `SELECT * FROM orders` 会把整张表交回来。10 万行，一行约 12 个 token，就是 120 万个 token，窗口一下就满了。程序应该只交回前面几十行，并且说清楚一共有多少行、后面的没有给。

<details class="pause"><summary>停一下：只读账号配好了，时间和行数也限制了，能不能放心让它查存着顾客电话和地址的表？</summary>

不能。只读管的是「改不了」，管不了「看得见」。它查出来的每一行都会进入模型的上下文，还可能出现在回答里；用的如果是别人家的模型，这些行也就发给了那家公司。

要限制看什么，得在给账号授权的时候做：只授权它能查的表，敏感的列干脆不给。常见的做法是另建一张只含安全列的「视图」，账号只能查视图。

</details>

## 怎么知道它平时对不对

上线之前总要测一测。准备一批问题，每个问题由人写好一条**标准查询**，再看模型写的和它一不一样。问题是，怎么算「一样」？

**比文字，会冤枉对的。** 标准查询是 `SELECT SUM(amount) FROM orders WHERE status = 'paid'`。模型写成 `SELECT SUM(o.amount) FROM orders AS o WHERE o.status IN ('paid')`，文字不同，意思完全相同，按文字比就判错了。

**比结果，会放过错的。** 把两条都执行一遍，数一样就算对。这是现在最常用的办法，叫执行准确率。但我们刚刚见过「只看上海」：它也是 200。

补救的办法是**多准备几份数据**。两条查询，如果意思真的一样，换到哪份数据上结果都该一样。我们在原来 4 张的基础上各加一张 5 号订单，做出另外两份：

- 第二份多一张：阿敏，北京，60 元，已付款。标准查询是 $200 + 60 = 260$。
- 第三份多一张：老吴，上海，30 元，还没付款（`pending`）。标准查询仍然是 200。

<figure class="fig">
<svg viewBox="0 0 480 234" role="img" aria-label="同样的查询在三份数据上的结果">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">查询</text><text x="212.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">原来的</text><text x="316.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">多一张 60</text><text x="420.0" y="22.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">多一张待付</text><text x="8.0" y="56.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">标准查询</text><rect x="166.0" y="34.0" width="92.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.8"/><text x="212.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">200</text><rect x="270.0" y="34.0" width="92.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.8"/><text x="316.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">260</text><rect x="374.0" y="34.0" width="92.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.16;stroke:var(--accent);stroke-width:1.8"/><text x="420.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">200</text><text x="8.0" y="96.0" font-size="15" text-anchor="start" style="fill:var(--fg)">换个写法</text><rect x="166.0" y="74.0" width="92.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="212.0" y="96.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">200</text><rect x="270.0" y="74.0" width="92.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="316.0" y="96.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">260</text><rect x="374.0" y="74.0" width="92.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="420.0" y="96.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">200</text><text x="8.0" y="136.0" font-size="15" text-anchor="start" style="fill:var(--fg)">只看上海</text><rect x="166.0" y="114.0" width="92.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="212.0" y="136.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">200</text><rect x="270.0" y="114.0" width="92.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="316.0" y="136.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">200</text><rect x="374.0" y="114.0" width="92.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="420.0" y="136.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">230</text><text x="8.0" y="176.0" font-size="15" text-anchor="start" style="fill:var(--fg)">连明细，DISTINCT</text><rect x="166.0" y="154.0" width="92.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="212.0" y="176.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">200</text><rect x="270.0" y="154.0" width="92.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="316.0" y="176.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">200</text><rect x="374.0" y="154.0" width="92.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="420.0" y="176.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">200</text><text x="8.0" y="216.0" font-size="15" text-anchor="start" style="fill:var(--fg)">只排除退款</text><rect x="166.0" y="194.0" width="92.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="212.0" y="216.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">200</text><rect x="270.0" y="194.0" width="92.0" height="32.0" rx="5" style="fill:var(--line);fill-opacity:0;stroke:var(--line);stroke-width:1.2"/><text x="316.0" y="216.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">260</text><rect x="374.0" y="194.0" width="92.0" height="32.0" rx="5" style="fill:var(--warn);fill-opacity:0.16;stroke:var(--warn);stroke-width:1.8"/><text x="420.0" y="216.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">230</text>
</svg>
<figcaption>图 9　橙色的格子和标准查询的结果不一样。第一份数据上四条全对；换两份数据，三条错的都露出来了，写法不同但意思一样的那条始终对。</figcaption>
</figure>

一条一条看：

- **换个写法**：三份都相等，它确实是对的。
- **只看上海**：第二份里北京多了 60 元，它没算进去；第三份里上海多了一张没付款的，它算了进去。两份都露馅。
- **连明细，DISTINCT**：第二份里有两张 60 元的订单，它当成重复只加一次，得 $100 + 60 + 40 = 200$，少了 60。
- **只排除退款**：第三份里没付款的 30 元「不是已退款」，被算了进来，多了 30。

<details class="pause"><summary>停一下：能不能只加一张订单，就让后面三条错的同时露馅？</summary>

不能。「连明细，DISTINCT」要露馅，新订单必须是**已付款**的，而且金额和原来某张已付款的相同，这样才会被少加一次。「只排除退款」要露馅，新订单必须是**待付款**的。一张订单不可能既已付款又待付款。

所以测试数据要准备好几份，每一份专门对付一种错。实验 05 里可以自己试。

</details>

2020 年有一篇论文就是这么做的：先随机造出大量数据库，再从里面挑出一小批最能分辨对错的，拿它们来评分，叫 test suite。论文用它回头检查一个常用测试集上的 21 个模型：按写法比，平均有 2.5% 的查询意思对却被判错；只在一份数据上比结果，最坏的情况下有 8% 的查询是错的却被判对。

再说几个数字，免得期望太高（都是 2026-12-28 查到的）：

- Spider 2.0 是模拟真实公司数据库的测试集，数据库常有上千列，一条查询往往超过 100 行。它有两张主要的榜，题量一样，差别却很大：Lite 榜首答对 76.23%，Snow 榜首报到 96.70%。先别急着信后一个数，看下一条。
- 连标准答案本身都会错。2026 年的一篇论文逐条检查了两个测试集里的一部分题（BIRD 的 498 道，Spider 2.0 Snow 的 121 道），发现标准查询写错了，或者题目自己就说不清的，分别占 52.8% 和 62.8%。

第二条是个提醒：给自己的业务准备标准查询时，也要有第二个人核对一遍，口径错了，后面全白测。更一般的评测方法在 Trace 与 Eval 那一讲。

## 查表、检索、联网，怎么分

三种办法都是「模型自己不知道，去外面拿」，看答案长在哪里就能分清：

| 店主问 | 答案在哪 | 用什么 |
| --- | --- | --- |
| 牛奶开封后能放多久？ | 手册里的一句话 | 检索（RAG） |
| 一共卖了多少？ | 要把很多行加起来 | 写查询 |
| 附近新开的店口碑怎样？ | 别人写的网页 | 联网搜索 |
| 退款最多的商品，按规定能退吗？ | 先算出是哪个商品，再翻规定 | 先查询，再检索 |

一个简单的判断：**如果少看一条资料，答案就会变，那多半该写查询。** 最后一行说明两样可以接着用，对 Agent 来说，它们不过是工具清单里的两个工具。

## 实验里讲了什么

1. **两张表上的小数据库**：自己改 SQL，看凑行、筛选、汇总三步之后各剩什么；写错列名会看到和 SQLite 一样的报错。
2. **翻倍现场**：改每张订单有几样商品、换连接的办法，看 4 行怎样散成 7 行，总数怎样跟着变。
3. **给模型看多少**：列名、样例、口径逐项开关，看八种组合各写出什么查询、得到什么数、花多少 token。
4. **三道自查**：六条都能跑通的查询，选一条，看每道自查实际跑了什么、抓到没有。
5. **碰巧对了**：自己设计 5 号订单，看哪几条错的查询会露馅，试试能不能一次全抓住。
6. **四道防护**：六种语句，逐个打开查开头、只读账号、时间上限、行数上限，看哪一道能拦住哪一条。

## 和前后两讲的关系

上一讲联网搜索，和更前面的 RAG、代码搜索一样，答案总写在某个地方，难的是找到它、信不信它。这一讲的答案哪儿都没写，要现算，难的变成了**算的规矩对不对**。报错再改的循环来自 Agent Loop 那一讲，两个工具怎么写得好用，见《给模型写工具》。

这一讲的 `get_schema` 和 `run_sql` 是写死在自己程序里的。如果聊天应用、编辑器、终端里的 Agent 都想查这家店的数据库，难道每个都写一遍对接？下一讲 MCP 讲的就是给工具定一个统一的插口。

## 延伸阅读

- Asim Biswal et al., [*Text2SQL is Not Enough: Unifying AI and Databases with TAG*](https://arxiv.org/abs/2408.14717) (2024)，检索与写 SQL 两条路的对比
- Bonnie Xu, Aravind Suresh, Emma Tang, [*Inside OpenAI's in-house data agent*](https://openai.com/index/inside-our-in-house-data-agent/) (2026-01-29)，六层上下文、找表、用标准查询做评测
- OpenAI Cookbook, [*Build a data analyst with the Agents API*](https://developers.openai.com/cookbook/examples/agents_api/apps/data_analyst/readme)，8 行示例数据、口径文件、只读账号与 30 s 上限
- LangChain, [*Build a SQL agent*](https://docs.langchain.com/oss/python/langchain/sql-agent)；Hugging Face smolagents, [*Text-to-SQL*](https://huggingface.co/docs/smolagents/examples/text_to_sql)，两个可以照着搭的教程
- Jinyang Li et al., [*Can LLM Already Serve as A Database Interface?*](https://arxiv.org/abs/2305.03111) (2023)，BIRD，有没有外部知识差多少
- Ruiqi Zhong, Tao Yu, Dan Klein, [*Semantic Evaluation for Text-to-SQL with Distilled Test Suites*](https://arxiv.org/abs/2010.02840) (EMNLP 2020)，用多份数据识破碰巧对了的查询
- Tengjun Jin et al., [*Pervasive Annotation Errors Break Text-to-SQL Benchmarks and Leaderboards*](https://arxiv.org/abs/2601.08778) (2026)，标准查询自己的错；[Spider 2.0 榜单](https://spider2-sql.github.io/)
- Brett Sauve, [*The problem of SQL fanouts*](https://discuss.google.dev/t/the-problem-of-sql-fanouts/119220) (2022)，连表翻倍；PostgreSQL 文档：[WITH 里的删除](https://www.postgresql.org/docs/current/queries-with.html)、[statement_timeout](https://www.postgresql.org/docs/current/runtime-config-client.html)
