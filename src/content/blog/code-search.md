---
title: "几千个文件里，Agent 怎么找到该改的那一行：grep、符号、代码地图和向量"
description: "Agent 看不见你的仓库，要改一行，得先找到那一行。用一个 5 个文件的小网店和三个问题从头走到尾：grep 为什么会漏、三字母索引怎么求交集、符号表怎么分清定义和调用、代码地图怎么挤进固定的 token 预算、代码改了之后索引怎么只重算一小块，最后算清每条路线要读多少 token。五个可交互实验。"
pubDate: 2026-12-28
tags: ["Agent", "代码搜索", "grep", "代码地图"]
lab: /labs/code-search/
series: ai-mastery
order: 117
---

<!-- 本文由 labs-src/code-search/toy.py 从 article.src.md 生成，搜索输出、图和数字都由脚本真的跑一遍得到。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

模型看不见你的仓库。它要改一行代码，得先有程序把那一行找出来，放进上下文。找的办法主要有四种，每一种都把代码看成一样不同的东西：

- **grep**：一串字符。你给几个字母，它把含有这几个字母的行全部交回来。
- **符号表**：一个个有名有姓的函数。能回答「`total` 在哪定义、谁调用了它」。
- **代码地图**：只留每个函数的第一行，先给模型一份目录。
- **向量**：一串数，用来比「说的事情像不像」。

<figure class="fig">
<svg viewBox="0 0 480 276" role="img" aria-label="四种办法各把同一个函数看成什么">
<rect x="8.0" y="8.0" width="464.0" height="98.0" rx="8" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="462.0" y="28.0" font-size="14" text-anchor="end" style="fill:var(--muted)">price.js</text><text x="38.0" y="32.0" font-size="13" text-anchor="end" style="fill:var(--muted)">5</text><text x="48.0" y="32.0" font-size="13.5" textLength="176.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">function total(cart) {</text><text x="38.0" y="53.0" font-size="13" text-anchor="end" style="fill:var(--muted)">6</text><text x="64.0" y="53.0" font-size="13.5" textLength="200.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">const s = subtotal(cart);</text><text x="38.0" y="74.0" font-size="13" text-anchor="end" style="fill:var(--muted)">7</text><text x="64.0" y="74.0" font-size="13.5" textLength="232.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">return s &gt;= 200 ? s - 20 : s;</text><text x="38.0" y="95.0" font-size="13" text-anchor="end" style="fill:var(--muted)">8</text><text x="48.0" y="95.0" font-size="13.5" textLength="8.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">}</text><rect x="8.0" y="122.0" width="82.0" height="30.0" rx="6" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.6"/><text x="49.0" y="142.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">grep</text><text x="104.0" y="142.5" font-size="15" text-anchor="start" style="fill:var(--fg)">一串字符</text><text x="186.0" y="142.5" font-size="15" text-anchor="start" style="fill:var(--muted)">t-o-t-a-l，5 个文件里有 12 行出现它</text><rect x="8.0" y="160.0" width="82.0" height="30.0" rx="6" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.6"/><text x="49.0" y="180.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">符号表</text><text x="104.0" y="180.5" font-size="15" text-anchor="start" style="fill:var(--fg)">一个名字</text><text x="186.0" y="180.5" font-size="15" text-anchor="start" style="fill:var(--muted)">1 处定义，3 处调用</text><rect x="8.0" y="198.0" width="82.0" height="30.0" rx="6" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.6"/><text x="49.0" y="218.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">代码地图</text><text x="104.0" y="218.5" font-size="15" text-anchor="start" style="fill:var(--fg)">一行签名</text><text x="186.0" y="218.5" font-size="13.5" textLength="160.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">function total(cart)</text><rect x="8.0" y="236.0" width="82.0" height="30.0" rx="6" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.6"/><text x="49.0" y="256.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">向量</text><text x="104.0" y="256.5" font-size="15" text-anchor="start" style="fill:var(--fg)">一串数</text><text x="186.0" y="256.5" font-size="15" text-anchor="start" style="fill:var(--muted)">和「优惠在哪算」的余弦 0.52，第 1 名</text>
</svg>
<figcaption>图 1　同一个函数，四种办法看到的是四样东西。数字都来自这一讲的小仓库，后面逐个算。</figcaption>
</figure>

今天常见的编程 Agent 以 grep 为主：搜错了，就换个词再搜。其他几种用来补它的短处。这一讲把四种办法在同一个小仓库上各跑一遍，看每种擅长回答什么问题、会漏掉什么、要花多少 token。

## 同一个小网店，三个问题

Harness 那一讲里有个细节。Agent 要改端口，先搜 `port`，找到配置文件和一堆旧日志；`app.js` 里写死的那一处没搜到，直到测试失败，它换了个词搜 `listen` 才找着。那一讲没有解释搜索是怎么工作的，为什么会漏。这一讲从这里接着往下讲。

还是那个小网店，现在多了下单、算价和测试，一共 5 个文件、81 行。左边是行号。

`config.json`，和以前一样：

```json
{
  "host": "0.0.0.0",
  "port": 8080,
  "workers": 4
}
```

`app.js`，比以前多了下单，`listen` 那一行挪到了第 32 行：

```
 1  const cfg = require("./config.json");
 2  const http = require("http");
 3  const { createOrder, receipt } = require("./order.js");
 4
 5  const items = [
 6    { id: 8080, name: "耳机", price: 199 },
 7    { id: 8081, name: "键盘", price: 329 },
 8  ];
 9
10  function send(res, code, body) {
11    res.writeHead(code, { "Content-Type": "application/json" });
12    res.end(JSON.stringify(body));
13  }
14
15  function findItem(url) {
16    const id = Number(url.split("/").pop());
17    return items.find((it) => it.id === id);
18  }
19
20  function handle(req, res) {
21    if (req.url === "/healthz") return send(res, 200, { ok: true });
22    if (req.url === "/api/items") return send(res, 200, items);
23    const it = findItem(req.url);
24    if (!it) return send(res, 404, { error: "not found" });
25    if (!req.url.startsWith("/buy/")) return send(res, 200, it);
26    const order = createOrder([{ ...it, qty: 1 }]);
27    return send(res, 200, { text: receipt(order) });
28  }
29
30  function start() {
31    const server = http.createServer(handle);
32    server.listen(8080);
33    return server;
34  }
35
36  start();
```

`order.js`，存订单、写收据：

```
 1  const { total, format } = require("./price.js");
 2
 3  const orders = [];
 4
 5  // 下单。total 由 price.js 算，这里只管存
 6  function createOrder(cart) {
 7    const id = orders.length + 1;
 8    const order = { id, cart, total: total(cart) };
 9    orders.push(order);
10    return order;
11  }
12
13  function receipt(order) {
14    return "共 " + format(order.total);
15  }
16
17  module.exports = { createOrder, receipt };
```

`price.js`，算价：

```
 1  function subtotal(cart) {
 2    return cart.reduce((s, it) => s + it.price * it.qty, 0);
 3  }
 4
 5  function total(cart) {
 6    const s = subtotal(cart);
 7    return s >= 200 ? s - 20 : s;
 8  }
 9
10  function format(yuan) {
11    return "¥" + yuan.toFixed(2);
12  }
13
14  module.exports = { subtotal, total, format };
```

`test.js`，测试：

```
 1  const assert = require("assert");
 2  const { subtotal, total } = require("./price.js");
 3
 4  const cart = [{ id: 8081, price: 540, qty: 2 }];
 5
 6  assert.equal(subtotal(cart), 1080);
 7  assert.equal(total(cart), 1060);
 8  assert.equal(total([{ id: 8081, price: 90, qty: 1 }]), 90);
 9  console.log("3 passed");
```

要回答三个问题：

1. 端口是在哪写死的？
2. 要给 `total` 加一个运费参数，哪些地方要跟着改？
3. 满 200 减 20 的优惠是在哪算的？

先别往下看，用眼睛找一找。

<details class="pause"><summary>找到了吗？三个问题的答案</summary>

1. `app.js` 第 32 行：`server.listen(8080);`。
2. 四处。`price.js` 第 5 行是 `total` 的定义；`order.js` 第 8 行、`test.js` 第 7 行和第 8 行调用了它。
3. `price.js` 第 7 行：`s >= 200 ? s - 20 : s`，意思是 `s` 满 200 就返回 `s - 20`，否则返回 `s`。注意整个仓库里没有「优惠」这两个字。

</details>

你找得到，是因为你把 81 行全看了一遍。仓库有几千个文件时，人不会这么做，Agent 也不该这么做。

## 第一种办法：grep，一行一行比

**grep** 是命令行那一讲用过的老程序，做的事很简单：给它一串字符，它打开每个文件，一行一行比，把含有这串字符的行全部交回来，前面标上文件名和行号。它不懂代码，只比字符。（有的 Agent 自带一个 `grep` 工具，这些都已经配好。直接在命令行里用，要写成 `grep -rn port .`：`-r` 是把文件夹里的文件都翻一遍，`-n` 是标上行号，不写就没有。）

搜 `port`，得到 3 行：

```
config.json:3:  "port": 8080,
order.js:17:module.exports = { createOrder, receipt };
price.js:14:module.exports = { subtotal, total, format };
```

<figure class="fig">
<svg viewBox="0 0 480 251" role="img" aria-label="搜 port 时五个文件里命中的行">
<text x="48.0" y="16.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">config.json</text><rect x="6.0" y="26.0" width="84.0" height="39.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="11.0" y="31.6" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="13.3" y="37.4" width="20.7" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="8.0" y="41.8" width="80.0" height="5.4" rx="1" style="fill:var(--accent)"/><rect x="13.3" y="49.0" width="13.8" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="11.0" y="54.8" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><text x="144.0" y="16.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">app.js</text><rect x="102.0" y="26.0" width="84.0" height="218.8" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="107.0" y="31.6" width="42.5" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="37.4" width="33.3" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="43.2" width="63.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="54.8" width="17.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="60.6" width="42.5" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="66.4" width="42.5" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="72.2" width="2.3" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="83.8" width="36.8" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="89.6" width="69.0" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="95.4" width="34.5" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="101.2" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="112.8" width="27.6" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="118.6" width="46.0" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="124.4" width="46.0" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="130.2" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="141.8" width="31.0" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="147.6" width="71.7" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="153.4" width="67.8" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="159.2" width="33.3" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="165.0" width="63.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="170.8" width="69.0" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="176.6" width="54.0" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="182.4" width="55.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="188.2" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="199.8" width="20.7" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="109.3" y="205.6" width="47.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="104.5" y="210.0" width="79.0" height="5.6" rx="1" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><rect x="109.3" y="217.2" width="16.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="223.0" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="107.0" y="234.6" width="9.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><text x="240.0" y="16.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">order.js</text><rect x="198.0" y="26.0" width="84.0" height="108.6" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="203.0" y="31.6" width="55.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="203.0" y="43.2" width="20.7" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="203.0" y="54.8" width="34.5" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="203.0" y="60.6" width="32.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="205.3" y="66.4" width="33.3" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="205.3" y="72.2" width="54.0" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="205.3" y="78.0" width="21.8" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="205.3" y="83.8" width="14.9" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="203.0" y="89.6" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="203.0" y="101.2" width="28.7" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="205.3" y="107.0" width="39.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="203.0" y="112.8" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="200.0" y="123.0" width="80.0" height="5.4" rx="1" style="fill:var(--accent)"/><text x="336.0" y="16.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">price.js</text><rect x="294.0" y="26.0" width="84.0" height="91.2" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="299.0" y="31.6" width="28.7" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="301.3" y="37.4" width="64.4" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="299.0" y="43.2" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="299.0" y="54.8" width="25.3" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="301.3" y="60.6" width="28.7" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="301.3" y="66.4" width="33.3" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="299.0" y="72.2" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="299.0" y="83.8" width="26.4" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="301.3" y="89.6" width="33.3" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="299.0" y="95.4" width="1.1" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="296.0" y="105.6" width="80.0" height="5.4" rx="1" style="fill:var(--accent)"/><text x="432.0" y="16.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">test.js</text><rect x="390.0" y="26.0" width="84.0" height="62.2" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.2"/><rect x="395.0" y="31.6" width="37.9" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="395.0" y="37.4" width="57.5" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="395.0" y="49.0" width="55.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="395.0" y="60.6" width="40.2" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="395.0" y="66.4" width="36.8" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="395.0" y="72.2" width="67.8" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><rect x="395.0" y="78.0" width="27.6" height="2.6" rx="1" style="fill:var(--muted);fill-opacity:0.45"/><line x1="262.0" y1="214.8" x2="198.2" y2="214.8" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M191.0 214.8 L199.2 211.1 L199.2 218.5 z" style="fill:var(--warn)"/><text x="268.0" y="210.8" font-size="15" text-anchor="start" style="fill:var(--warn)">app.js 第 32 行才是</text><text x="268.0" y="230.8" font-size="15" text-anchor="start" style="fill:var(--warn)">要找的，没有被搜到</text>
</svg>
<figcaption>图 2　五个文件的缩略图，每根灰条是一行代码。蓝色是搜 port 命中的 3 行；橙框是漏掉的那一行，端口写死在那里，可是它里面没有 port 这几个字母。</figcaption>
</figure>

这个结果同时犯了两种错：

- **漏了。** 真正写死端口的 `server.listen(8080)` 里没有 port 这几个字母，所以不在结果里。
- **多了。** 后两行是 `module.exports`。exports 这个词中间正好有 p、o、r、t 四个连着的字母，grep 不认单词，照样算命中。

「多了」好办，读一眼就能排除。也可以要求它**整词匹配**（`grep -w`）：前后不能再连着字母、数字或下划线，这样就只剩 `config.json` 那一行。

「漏了」才麻烦：结果里不会写「还有一行没搜到」。Harness 那一讲里，是测试失败才把它暴露出来的。

补救的办法是换一个词。从 `config.json` 知道端口是 8080，那就搜 `8080`：

```
config.json:3:  "port": 8080,
app.js:6:  { id: 8080, name: "耳机", price: 199 },
app.js:32:  server.listen(8080);
```

三行里，第一行是配置，第二行是耳机的商品编号，第三行就是要找的。问题一答完了。

### 交回去多少字

grep 的结果要放进上下文，每个 token 都占地方。拿搜 `listen` 来比，它只命中一行：

<figure class="fig">
<svg viewBox="0 0 480 160" role="img" aria-label="四种交回方式的 token 数">
<text x="160.0" y="28.0" font-size="15" text-anchor="end" style="fill:var(--fg)">整个仓库</text><rect x="170.0" y="8.0" width="262.0" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:0.7"/><text x="440.0" y="28.0" font-size="15" text-anchor="start" style="fill:var(--fg)">607</text><text x="160.0" y="66.0" font-size="15" text-anchor="end" style="fill:var(--fg)">整个 app.js</text><rect x="170.0" y="46.0" width="126.9" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:0.7"/><text x="304.9" y="66.0" font-size="15" text-anchor="start" style="fill:var(--fg)">294</text><text x="160.0" y="104.0" font-size="15" text-anchor="end" style="fill:var(--fg)">那一行，上下各带 2 行</text><rect x="170.0" y="84.0" width="21.1" height="28.0" rx="3" style="fill:var(--accent)"/><text x="199.1" y="104.0" font-size="15" text-anchor="start" style="fill:var(--accent)">49</text><text x="160.0" y="142.0" font-size="15" text-anchor="end" style="fill:var(--fg)">只有那一行</text><rect x="170.0" y="122.0" width="5.2" height="28.0" rx="3" style="fill:var(--accent)"/><text x="183.2" y="142.0" font-size="15" text-anchor="start" style="fill:var(--accent)">12</text>
</svg>
<figcaption>图 3　搜 listen 之后，交回给模型多少 token。都是用 o200k 分词器数的，全文前面各带一行文件名。</figcaption>
</figure>

整个仓库是 607 个 token，那一行只有 12 个。上下各带 2 行，49 个，就能看出它在 `start` 函数里。

命中的行多了，账就不一样了。搜 `total` 命中 12 行，分布在 3 个文件里：

| 交回什么 | token |
| --- | --- |
| 只列出 3 个文件名 | 8 |
| 文件名，加上各命中几行 | 14 |
| 命中的 12 行 | 193 |
| 命中的行，上下各带 2 行 | 412 |
| 3 个文件的全文 | 280 |

看最后两行：带上下文反而比给全文还贵。因为命中的行挨得近，前后各带 2 行，3 个文件一共 40 行就带上了 35 行，而且每一行前面还多一个文件名和行号。

所以常见的做法是**先窄后宽**：先问哪些文件里有，再挑一个打开看。Claude Code 的 Grep 工具就是这样：默认只交回文件名，要看内容得另外说明。（这个工具在 Windows 上默认启用；在 macOS 和 Linux 上，模型直接在命令行里用 grep。）

## 仓库大一千倍，grep 慢在哪

grep 每搜一次，都要把所有文件从头读到尾。`listen` 只在 `app.js` 里有，它也把另外 4 个文件读完了，一共 2,020 B。

仓库大一千倍会怎样？5,000 个文件，约 2.02 MB。grep 有个很快的同类叫 ripgrep，GitHub 的工程师测过它的速度：8 核的机器，13 GB 的内容已经在内存里，搜一遍 2.769 s。每秒能读：

$$
\frac{13\ \text{GB}}{2.769\ \text{s}} \approx 4.7\ \text{GB/s}
$$

照这个速度，读完我们这 2.02 MB 要：

$$
\frac{2.02 \times 10^{6}\ \text{B}}{4.7 \times 10^{9}\ \text{B/s}} \approx 0.4\ \text{ms}
$$

（这是推算，没有算打开 5,000 个文件的时间，实际会久一些。）我们的文件特别小，平均才 404 B。就算每个文件有 20 KB，5,000 个是 100 MB，照同样的速度也只要约 21 ms。所以**几千个文件，grep 一点也不慢**。

慢的是更大的仓库。Cursor 在 2026 年 3 月的一篇文章里说，他们的一些大公司客户，仓库大到 ripgrep 搜一次常常超过 15 s。Agent 做一个任务要搜很多次，每次都等 15 s，就很难用了。

原因就是那句话：每次都从头读到尾。要省，就得提前做一份目录。

## 三字母索引：先查目录，再翻原文

书后面常有一份索引：想找某个词，先查它在哪几页，再翻到那几页。代码也可以这样做，提前记下「什么内容出现在哪些文件里」。这种表叫**倒排索引**：平时是从文件查内容，它反过来，从内容查文件。

以什么为单位来记？按单词记不行。grep 搜的是任意一串字符，可能是半个词，也可能带着括号，比如 `listen(80`。所以换一种切法：不管单词，**每 3 个连着的字符算一个片段**。这种片段叫 trigram（三字母组）。

### 第一步：把要搜的词拆开

`listen` 有 6 个字母。从第 1 个字母开始取 3 个，往右挪一格再取 3 个，一直取到末尾：

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="listen 拆成四个三字母片段">
<rect x="24.0" y="10.0" width="36.0" height="34.0" rx="5" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.8"/><text x="37.0" y="33.0" font-size="17" textLength="10.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">l</text><rect x="64.0" y="10.0" width="36.0" height="34.0" rx="5" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.8"/><text x="77.0" y="33.0" font-size="17" textLength="10.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">i</text><rect x="104.0" y="10.0" width="36.0" height="34.0" rx="5" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.8"/><text x="117.0" y="33.0" font-size="17" textLength="10.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">s</text><rect x="144.0" y="10.0" width="36.0" height="34.0" rx="5" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.8"/><text x="157.0" y="33.0" font-size="17" textLength="10.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">t</text><rect x="184.0" y="10.0" width="36.0" height="34.0" rx="5" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.8"/><text x="197.0" y="33.0" font-size="17" textLength="10.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">e</text><rect x="224.0" y="10.0" width="36.0" height="34.0" rx="5" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:1.8"/><text x="237.0" y="33.0" font-size="17" textLength="10.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">n</text><rect x="24.0" y="58.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="37.2" y="77.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">l</text><rect x="64.0" y="58.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="77.2" y="77.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">i</text><rect x="104.0" y="58.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="117.2" y="77.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">s</text><line x1="272.0" y1="72.0" x2="300.8" y2="72.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M308.0 72.0 L299.8 75.7 L299.8 68.3 z" style="fill:var(--accent)"/><text x="318.0" y="77.5" font-size="15" text-anchor="start" style="fill:var(--accent)">app.js</text><rect x="64.0" y="94.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="77.2" y="113.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">i</text><rect x="104.0" y="94.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="117.2" y="113.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">s</text><rect x="144.0" y="94.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="157.2" y="113.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">t</text><line x1="272.0" y1="108.0" x2="300.8" y2="108.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M308.0 108.0 L299.8 111.7 L299.8 104.3 z" style="fill:var(--accent)"/><text x="318.0" y="113.5" font-size="15" text-anchor="start" style="fill:var(--accent)">app.js</text><rect x="104.0" y="130.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="117.2" y="149.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">s</text><rect x="144.0" y="130.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="157.2" y="149.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">t</text><rect x="184.0" y="130.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="197.2" y="149.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">e</text><line x1="272.0" y1="144.0" x2="300.8" y2="144.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M308.0 144.0 L299.8 147.7 L299.8 140.3 z" style="fill:var(--accent)"/><text x="318.0" y="149.5" font-size="15" text-anchor="start" style="fill:var(--accent)">app.js</text><rect x="144.0" y="166.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="157.2" y="185.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">t</text><rect x="184.0" y="166.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="197.2" y="185.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">e</text><rect x="224.0" y="166.0" width="36.0" height="28.0" rx="5" style="fill:none;stroke:var(--fg);stroke-width:1.3"/><text x="237.2" y="185.5" font-size="15.5" textLength="9.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">n</text><line x1="272.0" y1="180.0" x2="300.8" y2="180.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M308.0 180.0 L299.8 183.7 L299.8 176.3 z" style="fill:var(--accent)"/><text x="318.0" y="185.5" font-size="15" text-anchor="start" style="fill:var(--accent)">app.js</text><text x="318.0" y="33.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">在哪些文件里</text>
</svg>
<figcaption>图 4　三个字母一段，每次往右挪一个。右边是目录里查到的名单：这四段都只在 app.js 里出现。</figcaption>
</figure>

一共 $6 - 3 + 1 = 4$ 个片段。5 个文件事先也这样切过一遍，每个片段对应一张名单，写着哪些文件里有它。查四张名单，都只有 `app.js`。

### 第二步：几张名单求交集

`listen` 太顺利了，换成 `total`。它拆成 $5 - 3 + 1 = 3$ 个片段：tot、ota、tal。

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="搜 total 时三张名单求交集">
<text x="160.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">config</text><text x="230.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">app.js</text><text x="300.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">order.js</text><text x="370.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">price.js</text><text x="440.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">test.js</text><text x="51.8" y="51.0" font-size="15.5" textLength="28.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tot</text><rect x="129.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="199.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="269.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="339.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="409.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><text x="51.8" y="87.0" font-size="15.5" textLength="28.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">ota</text><rect x="129.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="199.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="269.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="339.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="409.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><text x="51.8" y="123.0" font-size="15.5" textLength="28.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">tal</text><rect x="129.0" y="102.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="199.0" y="102.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="269.0" y="102.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="339.0" y="102.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="409.0" y="102.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><text x="66.0" y="165.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">三段都有</text><rect x="129.0" y="144.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="199.0" y="144.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="269.0" y="144.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="300.0" y="164.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">候选</text><rect x="339.0" y="144.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="370.0" y="164.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">候选</text><rect x="409.0" y="144.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="440.0" y="164.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">候选</text><text x="66.0" y="207.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">回原文核对</text><rect x="269.0" y="186.0" width="62.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="300.0" y="206.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4 行</text><rect x="339.0" y="186.0" width="62.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="370.0" y="206.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4 行</text><rect x="409.0" y="186.0" width="62.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="440.0" y="206.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">4 行</text>
</svg>
<figcaption>图 5　蓝格表示这个片段的名单里有这个文件。三行都是蓝的才算候选，app.js 和 config.json 不用打开。最后一行是回原文逐行核对的结果。</figcaption>
</figure>

看横着的三行蓝格。一个文件里如果有 `total`，就一定有 tot，有 ota，也有 tal。反过来说，**只要缺一个片段，这个文件里就一定没有这个词**，不用打开。`config.json` 和 `app.js` 就这样排除了。

三张名单里都有的，只剩 3 个文件。打开它们逐行比，一共读 956 B，另外 1,064 B 不用读。

省一半看着不起眼，那是因为仓库太小。放到 5,000 个文件里，如果只有 3 个文件里有这个词，那么要读的差不多还是这 3 个，不会跟着仓库涨一千倍。（会多读几个假候选，下一步就讲。）

### 第三步：回原文核对

候选文件为什么还要再逐行比一遍？因为上面那句话反过来不成立：三段都有，不等于它们连在一起。

搜 `8080` 就会碰上。它拆成 808 和 080：

<figure class="fig">
<svg viewBox="0 0 480 232" role="img" aria-label="搜 8080 时 test.js 是一个假候选">
<text x="160.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">config</text><text x="230.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">app.js</text><text x="300.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">order.js</text><text x="370.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">price.js</text><text x="440.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">test.js</text><text x="51.8" y="51.0" font-size="15.5" textLength="28.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">808</text><rect x="129.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="199.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="269.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="339.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="409.0" y="30.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><text x="51.8" y="87.0" font-size="15.5" textLength="28.5" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">080</text><rect x="129.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="199.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><rect x="269.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="339.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="409.0" y="66.0" width="62.0" height="30.0" rx="5" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.6"/><text x="66.0" y="129.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">两段都有</text><rect x="129.0" y="108.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="160.0" y="128.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">候选</text><rect x="199.0" y="108.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="230.0" y="128.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">候选</text><rect x="269.0" y="108.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="339.0" y="108.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.1"/><rect x="409.0" y="108.0" width="62.0" height="30.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:2.2"/><text x="440.0" y="128.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">候选</text><text x="66.0" y="171.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">回原文核对</text><rect x="129.0" y="150.0" width="62.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="160.0" y="170.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">1 行</text><rect x="199.0" y="150.0" width="62.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="230.0" y="170.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">2 行</text><rect x="409.0" y="150.0" width="62.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.14;stroke:var(--warn);stroke-width:2"/><text x="440.0" y="170.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">0 行</text><text x="66.0" y="217.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">test.js 里</text><rect x="164.0" y="199.0" width="30.6" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.3;stroke:var(--warn);stroke-width:1.4"/><text x="128.0" y="217.0" font-size="15.5" textLength="76.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">id: 8081</text><rect x="413.2" y="199.0" width="30.8" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.3;stroke:var(--warn);stroke-width:1.4"/><text x="252.0" y="217.0" font-size="15.5" textLength="190.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">subtotal(cart), 1080</text>
</svg>
<figcaption>图 6　test.js 两段都有，却不是同一处的：808 来自 8081，080 来自 1080。拼不成 8080，核对时剔掉。</figcaption>
</figure>

`test.js` 两段都有，但 808 来自商品编号 8081，080 来自金额 1080，两处隔着好几行，拼不出 8080。回原文一比，一行都没有，剔掉。

所以索引有一个重要的性质：**它可能多给，但不会漏给**。多给的，靠最后这一步核对剔掉。

<details class="pause"><summary>停一下：搜 start，拆成 sta、tar、art。一个文件里没有 start，却三段都有，它里面可能写着哪两个常见的词？</summary>

比如 `star` 和 `cart`。`star` 里有 sta 和 tar，`cart` 里有 art，三段凑齐了，但没有 start。

在我们的仓库里，art 的名单很长：`app.js`、`order.js`、`price.js`、`test.js` 都有，后三个是因为 `cart`。可是 sta 和 tar 只有 `app.js` 有，所以交集里还是只剩 `app.js`，这次没有假候选。

</details>

### 为什么是 3 个，不是 2 个或 4 个

把同一个仓库按 2 个、3 个、4 个字符各切一遍：

| 几个字符一段 | 小仓库里有几种片段 | 平均每张名单有几个文件 | 搜 8080 的候选 |
| --- | --- | --- | --- |
| 2 | 427 | 1.77 | 3 个 |
| 3 | 771 | 1.41 | 3 个 |
| 4 | 991 | 1.30 | 2 个 |

片段越长，每张名单越短，候选越准：4 个一段时，8080 自己就是一个片段，`test.js` 不会混进来。但目录也越来越厚。真实的索引多半按 byte 切，一个 byte 有 256 种，片段最多有这么多种：

$$
\begin{aligned}
256^2 &= 65{,}536 \\
256^3 &= 16{,}777{,}216 \\
256^4 &= 4{,}294{,}967{,}296
\end{aligned}
$$

2 个一段，只有 6 万多种，仓库一大，每张名单都长得没法用。4 个一段，最多有 42 亿种，目录本身就太大。3 个正好在中间。

目录要占多少地方？Google 早年的代码搜索是 Russ Cox 参与做的，他后来写过一个小版本：给 420 MB 的 Linux 源码建三字母索引，得到 77 MB，约为原文的 18%。GitHub 的代码搜索和 Grok Build（原来的 Cursor）走得更远，片段不再固定是 3 个，而是有长有短，让每张名单都短一些，原理相同。

索引也有用不上的时候。搜的内容不到 3 个字符，比如 `id`，一个片段都拆不出来，只能退回去从头读。模型还常常用**正则表达式**来搜，这是一种描述「文字长什么样」的写法，比如 `listen\(\d+\)` 表示 listen 后面的括号里有一串数字。这时从固定不变的部分拆片段，这里就是 `listen(`，拆出来照样求交集。

## 文字一样，不等于是同一个东西

换第二个问题：给 `total` 加一个运费参数，哪些地方要跟着改？

搜 `total`，得到 12 行。一行不漏，但它们不是一回事：

<figure class="fig">
<svg viewBox="0 0 480 308" role="img" aria-label="搜 total 得到的 12 行各是什么">
<text x="72.0" y="23.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">导入</text><text x="86.0" y="23.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">order.js:1</text><text x="170.0" y="23.0" font-size="13" textLength="288.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">const { total, format } = require(".…</text><text x="72.0" y="48.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">注释</text><text x="86.0" y="48.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">order.js:5</text><text x="170.0" y="48.0" font-size="13" textLength="280.8" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">// 下单。total 由 price.js 算，这里…</text><rect x="4.0" y="56.0" width="472.0" height="23.0" rx="4" style="fill:var(--ok);fill-opacity:0.13"/><text x="72.0" y="73.0" font-size="14.5" text-anchor="end" font-weight="600" style="fill:var(--ok)">调用</text><text x="86.0" y="73.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">order.js:8</text><text x="170.0" y="73.0" font-size="13" textLength="226.2" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">… cart, total: total(cart) };</text><text x="72.0" y="98.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">属性名</text><text x="86.0" y="98.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">order.js:14</text><text x="170.0" y="98.0" font-size="13" textLength="273.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">return "共 " + format(order.total);</text><text x="72.0" y="123.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">更长的词</text><text x="86.0" y="123.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">price.js:1</text><text x="170.0" y="123.0" font-size="13" textLength="195.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">function subtotal(cart) {</text><rect x="4.0" y="131.0" width="472.0" height="23.0" rx="4" style="fill:var(--ok);fill-opacity:0.13"/><text x="72.0" y="148.0" font-size="14.5" text-anchor="end" font-weight="600" style="fill:var(--ok)">定义</text><text x="86.0" y="148.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">price.js:5</text><text x="170.0" y="148.0" font-size="13" textLength="171.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">function total(cart) {</text><text x="72.0" y="173.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">更长的词</text><text x="86.0" y="173.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">price.js:6</text><text x="170.0" y="173.0" font-size="13" textLength="195.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">const s = subtotal(cart);</text><text x="72.0" y="198.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">导出</text><text x="86.0" y="198.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">price.js:14</text><text x="170.0" y="198.0" font-size="13" textLength="288.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">module.exports = { subtotal, total, …</text><text x="72.0" y="223.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">导入</text><text x="86.0" y="223.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">test.js:2</text><text x="170.0" y="223.0" font-size="13" textLength="288.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">const { subtotal, total } = require(…</text><text x="72.0" y="248.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">更长的词</text><text x="86.0" y="248.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">test.js:6</text><text x="170.0" y="248.0" font-size="13" textLength="273.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">assert.equal(subtotal(cart), 1080);</text><rect x="4.0" y="256.0" width="472.0" height="23.0" rx="4" style="fill:var(--ok);fill-opacity:0.13"/><text x="72.0" y="273.0" font-size="14.5" text-anchor="end" font-weight="600" style="fill:var(--ok)">调用</text><text x="86.0" y="273.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">test.js:7</text><text x="170.0" y="273.0" font-size="13" textLength="249.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">assert.equal(total(cart), 1060);</text><rect x="4.0" y="281.0" width="472.0" height="23.0" rx="4" style="fill:var(--ok);fill-opacity:0.13"/><text x="72.0" y="298.0" font-size="14.5" text-anchor="end" font-weight="600" style="fill:var(--ok)">调用</text><text x="86.0" y="298.0" font-size="13.5" text-anchor="start" style="fill:var(--muted)">test.js:8</text><text x="170.0" y="298.0" font-size="13" textLength="288.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">assert.equal(total([{ id: 8081, pric…</text>
</svg>
<figcaption>图 7　搜 total 得到的 12 行。改参数时真正要动的只有绿色的 4 行：1 处定义，3 处调用。「更长的词」是 subtotal。</figcaption>
</figure>

要改的只有 4 行，其余 8 行是陪跑的。12 行可以让模型自己逐行看。要是仓库里有几百行 `total`，逐行看就又贵又容易看漏。

能不能让程序来分？可以，因为代码的写法有规矩。

### 看左右邻居

第一步，把代码切成一个个词，标点也算。第二步，看每个 `total` 前后是什么：

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="同样写作 total，看左右邻居就知道是什么">
<text x="8.0" y="20.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">order.js 第 8 行</text><rect x="8.0" y="30.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="14.0" y="50.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{</text><rect x="32.4" y="30.0" width="28.8" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="38.4" y="50.5" font-size="14.5" textLength="16.8" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">id</text><rect x="65.2" y="30.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="71.2" y="50.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">,</text><rect x="89.6" y="30.0" width="45.6" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="95.6" y="50.5" font-size="14.5" textLength="33.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">cart</text><rect x="139.2" y="30.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="145.2" y="50.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">,</text><rect x="163.6" y="30.0" width="54.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.14;stroke:var(--warn);stroke-width:2.2"/><text x="169.6" y="50.5" font-size="14.5" textLength="42.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">total</text><rect x="221.6" y="30.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="227.6" y="50.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">:</text><rect x="246.0" y="30.0" width="54.0" height="30.0" rx="5" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2.2"/><text x="252.0" y="50.5" font-size="14.5" textLength="42.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">total</text><rect x="304.0" y="30.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="310.0" y="50.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">(</text><rect x="328.4" y="30.0" width="45.6" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="334.4" y="50.5" font-size="14.5" textLength="33.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">cart</text><rect x="378.0" y="30.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="384.0" y="50.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">)</text><rect x="402.4" y="30.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="408.4" y="50.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">}</text><line x1="190.6" y1="62.0" x2="190.6" y2="80.0" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="196.6" y="98.0" font-size="15" text-anchor="end" style="fill:var(--warn)">后面是冒号：属性名</text><line x1="273.0" y1="62.0" x2="273.0" y2="80.0" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="267.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--ok)">后面是左括号：调用</text><text x="8.0" y="138.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">order.js 第 14 行</text><rect x="8.0" y="148.0" width="62.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="14.0" y="168.5" font-size="14.5" textLength="50.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">format</text><rect x="74.4" y="148.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="80.4" y="168.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">(</text><rect x="98.8" y="148.0" width="54.0" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="104.8" y="168.5" font-size="14.5" textLength="42.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">order</text><rect x="156.8" y="148.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="162.8" y="168.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">.</text><rect x="181.2" y="148.0" width="54.0" height="30.0" rx="5" style="fill:var(--warn);fill-opacity:0.14;stroke:var(--warn);stroke-width:2.2"/><text x="187.2" y="168.5" font-size="14.5" textLength="42.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">total</text><rect x="239.2" y="148.0" width="20.4" height="30.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="245.2" y="168.5" font-size="14.5" textLength="8.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">)</text><line x1="208.2" y1="180.0" x2="208.2" y2="198.0" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="208.2" y="216.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">前面是点：取一个属性</text>
</svg>
<figcaption>图 8　代码先被切成一个个词，再看每个 total 的左右邻居。同一行里的两个 total，一个是属性名，一个才是调用。</figcaption>
</figure>

规则可以写得很死。从上往下看，先符合哪一条，就算哪一条：

1. 整段在注释或引号里：不算代码。
2. 是 subtotal 的一部分：那是另一个词，切词的时候就分开了。
3. 前面是 `function`：这是**定义**。
4. 在 `= require(…)` 前面的花括号里：这是**导入**，把别的文件里的名字拿过来用。
5. 在 `module.exports =` 后面的花括号里：这是**导出**，允许别的文件来拿。
6. 前面是一个点：取某个对象的属性，不是这个函数。
7. 后面是冒号：这是对象里的一个**属性名**，碰巧同名。
8. 后面是左括号：这是**调用**。

拿这 8 条去对图 7 的 12 行，每一个 total 都能归进一类。

真实的程序不只看左右两个词，而是按这门语言的完整语法，把整个文件整理成一棵**语法树**，每个词处在什么位置都清清楚楚。做这件事的程序叫**解析器**，tree-sitter 是很常用的一个，支持很多种语言。

### 是哪一个 total

还差一步。`order.js` 第 8 行调用了 `total`，是哪一个 `total`？别的文件里完全可能有另一个同名的函数。

答案在 `order.js` 第 1 行：`const { total, format } = require("./price.js")`，说明这个名字是从 `price.js` 拿来的。于是把这处调用连到 `price.js` 第 5 行。`test.js` 的两处同样这样连：

<figure class="fig">
<svg viewBox="0 0 480 214" role="img" aria-label="total 的一处定义和三处调用">
<rect x="302.0" y="78.0" width="170.0" height="62.0" rx="8" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2.4"/><text x="387.0" y="102.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">定义</text><text x="387.0" y="126.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">price.js 第 5 行</text><rect x="8.0" y="8.0" width="158.0" height="54.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="87.0" y="30.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">order.js 第 8 行</text><text x="87.0" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">在 createOrder 里</text><line x1="170.0" y1="35.0" x2="291.4" y2="89.1" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M298.0 92.0 L289.0 92.0 L292.0 85.3 z" style="fill:var(--ok)"/><rect x="8.0" y="82.0" width="158.0" height="54.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="87.0" y="104.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">test.js 第 7 行</text><text x="87.0" y="124.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">不在函数里</text><line x1="170.0" y1="109.0" x2="290.8" y2="109.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M298.0 109.0 L289.8 112.7 L289.8 105.3 z" style="fill:var(--ok)"/><rect x="8.0" y="156.0" width="158.0" height="54.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="87.0" y="178.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">test.js 第 8 行</text><text x="87.0" y="198.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">不在函数里</text><line x1="170.0" y1="183.0" x2="291.4" y2="128.9" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M298.0 126.0 L292.0 132.7 L289.0 126.0 z" style="fill:var(--ok)"/><text x="230.0" y="34.0" font-size="15" text-anchor="start" style="fill:var(--ok)">调用</text>
</svg>
<figcaption>图 9　符号表里 total 的定义和调用：一处定义，三处调用。改了定义，就顺着箭头往回找。</figcaption>
</figure>

把所有名字都这样整理好，就得到一张**符号表**：每个函数在哪定义，在哪被用到。（代码里起的名字，统称**符号**。）导入和导出也记在里面，只是加参数时用不着改。现在问「`total` 在哪定义，谁调用了它」，它直接交回 4 行：

```
order.js:8:  const order = { id, cart, total: total(cart) };
price.js:5:function total(cart) {
test.js:7:assert.equal(total(cart), 1060);
test.js:8:assert.equal(total([{ id: 8081, price: 90, qty: 1 }]), 90);
```

72 个 token。grep 那 12 行是 193 个，还得自己挑。

你在编辑器里用过的「跳到定义」「查找所有引用」，背后就是这张表。维护它的程序叫**语言服务器**，通常每种语言用各自的一个。编程 Agent 也能接上它：Claude Code 装上对应语言的语言服务器和代码智能插件之后，模型就多一个查定义、查引用的工具。

### 它回答不了什么

- **没有名字的东西。** 问题一里的 8080 是一个数字，问题三里的优惠是一个算式，符号表里都没有。
- **注释和字符串。** `order.js` 第 5 行的注释里写着 total，改名时你可能也想改它，得靠 grep。
- **运行时才拼出来的名字。** 有的程序把函数名存成文字，运行时再按文字去找函数。只读代码，看不出它会调用谁。
- **读不懂的文件。** 每种语言要有自己的解析器；代码写到一半、括号还没配齐时，也可能认不全。

<details class="pause"><summary>停一下：不加参数，而是把 total 整个改名叫 payable，要改几行？图 7 里的 12 行，哪些要动？</summary>

一定要改的有 7 行：定义 1 行，调用 3 行，再加上导入 2 行、导出 1 行，因为导入和导出写的也是这个函数的名字。这 7 行符号表里都有。

注释 1 行，不改程序也能跑，但最好改，这一行要靠 grep 找。

剩下 4 行不能动。3 行是 `subtotal`，另一个函数；还有一行是 `order.js` 第 14 行的 `order.total`，那是订单里存的一个数，不是这个函数。如果拿编辑器的「全部替换」把 total 换成 payable，`subtotal` 会变成 `subpayable`。好在它每一处都会一起变，程序碰巧还能跑，只是谁也不知道 subpayable 是什么。

（`order.js` 第 8 行里有两个 total，只改后一个。）

</details>

## 名字对不上怎么办

第三个问题：满 200 减 20 的优惠是在哪算的？

搜 `优惠`，没有匹配。写代码的人只写了 `s >= 200 ? s - 20 : s`，用户说的话和代码里写的字对不上。grep 只认字，符号表要先知道名字，两样都卡住了。

### 办法一：让模型换个词

grep 是笨的，但用它的是模型。模型读过大量代码，知道别人多半会怎么写。下面是一次完整的过程（模型这几步写什么是事先写好的示意，搜索和读文件是真的执行）：

```
第 1 次调用（输入 476 token）
模型  先按用户的原话搜。
模型  grep("优惠")
工具  没有匹配

第 2 次调用（输入 493 token）
模型  代码里多半写英文，换个词。
模型  grep("discount")
工具  没有匹配

第 3 次调用（输入 513 token）
模型  那就搜数字：满 200，代码里总要写出 200。
模型  grep("200")
工具  app.js:21:  if (req.url === "/healthz") return send(res, 200, { ok: true });
工具  app.js:22:  if (req.url === "/api/items") return send(res, 200, items);
工具  app.js:25:  if (!req.url.startsWith("/buy/")) return send(res, 200, it);
工具  app.js:27:  return send(res, 200, { text: receipt(order) });
工具  price.js:7:  return s >= 200 ? s - 20 : s;

第 4 次调用（输入 652 token）
模型  前 4 行的 200 都是 HTTP 状态码。price.js 第 7 行像是答案，读它所在的函数。
模型  read("price.js", 5, 8)
工具  5  function total(cart) {
工具  6    const s = subtotal(cart);
工具  7    return s >= 200 ? s - 20 : s;
工具  8  }

第 5 次调用（输入 730 token）
模型  price.js 第 7 行，在 total 里：小计 s 满 200 就返回 s - 20，不满就返回 s。
```

看第 3 次：5 行里有 4 行的 200 是 HTTP 状态码，200 表示「成功」。模型读得懂，直接跳过，挑出最后一行。这就是换词搜索能成立的原因：**grep 负责不漏字，模型负责看懂和换词。**

仓库大了，`200` 会命中几百行。这时要把词写得更具体，比如搜 `>= 200`，在我们的仓库里就只剩 `price.js` 第 7 行。

代价是多绕了几圈。这条路一共调用了 5 次模型。

### 办法二：用向量

RAG 那一讲讲过：把一段文字变成一串数，意思相近的，方向也相近，算余弦、排名次。代码也能这样做。按函数来切，一个函数一块，函数外面零散的几行合成一块，5 个文件一共 14 块。

实验页里有一个真的小模型，做法和 RAG 那一讲相同，训练它的是 48 句写代码时常说的话，比如「优惠就是少收钱，折扣和满减都是优惠」。（这些句子是为这一讲写的，不含仓库里的原文。模型很小，只能看个大概。）拿后两个问题去搜：

<figure class="fig">
<svg viewBox="0 0 480 311" role="img" aria-label="两个问题下各代码块的余弦排名">
<text x="8.0" y="16.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">问题三：满 200 减 20 的优惠是在哪算的？</text><text x="170.0" y="43.0" font-size="14.5" text-anchor="end" style="fill:var(--ok)">price.js：total</text><rect x="180.0" y="26.0" width="124.2" height="21.0" rx="3" style="fill:var(--ok)"/><text x="312.2" y="42.0" font-size="14.5" text-anchor="start" style="fill:var(--ok)">0.52</text><text x="170.0" y="70.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">price.js（函数外）</text><rect x="180.0" y="53.0" width="113.8" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><text x="301.8" y="69.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">0.47</text><text x="170.0" y="97.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">test.js（全文）</text><rect x="180.0" y="80.0" width="56.8" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><text x="244.8" y="96.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">0.24</text><text x="170.0" y="124.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">app.js：handle</text><rect x="180.0" y="107.0" width="43.1" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><text x="231.1" y="123.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">0.18</text><text x="8.0" y="166.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">问题二：要给 total 加一个运费参数，哪些地方要跟着改？</text><text x="170.0" y="193.0" font-size="14.5" text-anchor="end" style="fill:var(--ok)">price.js：total</text><rect x="180.0" y="176.0" width="183.2" height="21.0" rx="3" style="fill:var(--ok)"/><text x="371.2" y="192.0" font-size="14.5" text-anchor="start" style="fill:var(--ok)">0.76</text><text x="170.0" y="220.0" font-size="14.5" text-anchor="end" style="fill:var(--ok)">test.js（全文）</text><rect x="180.0" y="203.0" width="165.1" height="21.0" rx="3" style="fill:var(--ok)"/><text x="353.1" y="219.0" font-size="14.5" text-anchor="start" style="fill:var(--ok)">0.69</text><text x="170.0" y="247.0" font-size="14.5" text-anchor="end" style="fill:var(--ok)">order.js：createOrder</text><rect x="180.0" y="230.0" width="165.1" height="21.0" rx="3" style="fill:var(--ok)"/><text x="353.1" y="246.0" font-size="14.5" text-anchor="start" style="fill:var(--ok)">0.69</text><text x="170.0" y="274.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">order.js：receipt</text><rect x="180.0" y="257.0" width="145.7" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><text x="333.7" y="273.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">0.61</text><text x="170.0" y="301.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">price.js（函数外）</text><rect x="180.0" y="284.0" width="138.7" height="21.0" rx="3" style="fill:var(--muted);fill-opacity:0.5"/><text x="326.7" y="300.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">0.58</text>
</svg>
<figcaption>图 10　每个函数算一块，按余弦从高到低排。绿色是真正相关的块。上面：第 1 名就是答案。下面：前 3 名碰巧全对，但第 4 名紧跟在后面，分数上看不出该在哪里停。</figcaption>
</figure>

看上半张。问题三，`total` 那一块排第一，一次就找到了，没有猜词。

再看下半张，问题二。前 3 块恰好都对，可是第 4 块 `receipt` 紧跟在后面，它只是用到了 `order.total`，根本没有调用这个函数。向量交回的是一个**名次**，它不会告诉你「到第 3 名为止，后面都不是」。RAG 那一讲也见过这个毛病：检索总会交出前 $k$ 条，不管该不该有这么多。（问题一没有画：第 1 名是 `config.json`，写死端口的 `start` 排第 2。）

查资料时，漏一条、多一条，影响有限。改函数参数时漏掉一处调用，程序就是错的。所以「找全」的问题，不能交给向量。

### 为什么现在的编程 Agent 多半不靠向量

很多人会想：RAG 不是标准做法吗，为什么不把整个仓库切块、做成向量？有两家真的做过，后来都改了主意；也有人专门测过：

- **Claude Code** 早期试过本地的向量库，也试过别的几种建索引的办法，最后留下的是「按文件名找」加 grep，由模型自己决定搜什么。The Pragmatic Engineer 对主要开发者的访谈里说，这一种效果最好，其他几种各有毛病：索引会过期，权限管起来复杂。
- **Cursor** 在 2025 年 11 月公布过测试：在 grep 之外再加上语义搜索（也就是向量），在他们自己的题库上，回答的准确率平均高 12.5%，不同模型从 6.5% 到 23.5%。到了 2026 年 7 月，团队又在官方论坛上说，新模型用 grep 已经很熟练，单独的语义搜索不再有明显帮助，于是停掉了。现在改名后的 Grok Build，文档里写明不再为搜索保存代码的向量。
- 2026 年 11 月的一篇论文 *Embeddings vs. Grep* 专门查了向量的优势从哪来。结论是两处：一处是评测的办法偏向它；另一处是问题里**缺少代码里的那些独特的名字**。让模型先写出几个可能的名字，加进搜索词，再用 BM25（RAG 那一讲的关键词检索）去搜，在他们所有的 Python 测试集上都追平了向量。作者并没有说不要向量，他们的建议是两种一起用。

最后一条说的，正是上面的「让模型换个词」。

这不等于向量没有用。上面都是各家在自己的数据上测的，只隔几个月，Cursor 的做法就变了一次。问题说得含糊、代码里的名字又起得古怪时，按意思找仍然是一条路。

## 代码地图：先看目录，再决定翻哪一页

换词要靠猜。如果模型一开始就知道仓库里有哪些函数，就不用猜了。

把每个函数的里面全部去掉，只留第一行，也就是名字和参数，叫作**签名**。五个文件剩下这些：

```
app.js:
  function send(res, code, body)
  function findItem(url)
  function handle(req, res)
  function start()
order.js:
  function createOrder(cart)
  function receipt(order)
price.js:
  function subtotal(cart)
  function total(cart)
  function format(yuan)
```

这就是**代码地图**，62 个 token，约为整个仓库（607）的十分之一。把它和问题一起交给模型。问「优惠在哪算」，模型看到 `price.js` 里有 `total(cart)`，直接打开这个文件，第 2 次调用就能回答：

```
第 1 次调用（输入 538 token）
模型  地图里 price.js 有 total(cart)，打开看。
模型  read("price.js", 1, 14)
工具  1  function subtotal(cart) {
工具  2    return cart.reduce((s, it) => s + it.price * it.qty, 0);
工具  3  }
工具  4  
工具  5  function total(cart) {
工具  6    const s = subtotal(cart);
工具  7    return s >= 200 ? s - 20 : s;
工具  8  }
工具  9  
工具  10  function format(yuan) {
工具  11    return "¥" + yuan.toFixed(2);
工具  12  }
工具  13  
工具  14  module.exports = { subtotal, total, format };

第 2 次调用（输入 671 token）
模型  price.js 第 7 行，在 total 里：小计 s 满 200 就返回 s - 20，不满就返回 s。
```

仓库大了，地图也会跟着变大。照现在的比例，5,000 个文件的地图要 $62 \times 1000 = 62{,}000$ 个 token，每次请求都带着，太浪费。所以要定一个预算，只放最值得放的。哪些最值得放？

### 被别的文件用得多的，先留下

先数一数每个函数被**别的文件**调用了几次。自己文件里用自己的不算，因为地图是给还没打开这个文件的人看的。

| 函数 | 被别的文件调用几次 |
| --- | --- |
| `total` | 3 |
| `createOrder`、`receipt`、`format`、`subtotal` | 各 1 |
| `send`、`findItem`、`handle`、`start` | 0 |

`total` 第一，没有疑问。可是后面四个并列。预算只够再放一个，放谁？

### 谁投的票，分量不一样

被一个到处都用的文件调用，和被一个没人用的文件调用，分量应该不同。办法是先给**文件**打分，再把分数传给它调用的函数。这就是网页搜索里著名的 PageRank：被重要的网页链接，自己也更重要。

规则有两条：

1. 每个文件都有 0.15 分的底分。
2. 每个文件把自己分数的 0.85 倍，按调用次数分给它调用的文件。

0.85 和 0.15 是 PageRank 的惯用值，两个数加起来是 1。

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="四个代码文件之间的调用和各自的分数">
<rect x="6.0" y="16.0" width="100.0" height="56.0" rx="8" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="56.0" y="39.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--fg)">app.js</text><text x="56.0" y="61.0" font-size="15.5" text-anchor="middle" style="fill:var(--accent)">0.15</text><rect x="186.0" y="16.0" width="100.0" height="56.0" rx="8" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="236.0" y="39.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--fg)">order.js</text><text x="236.0" y="61.0" font-size="15.5" text-anchor="middle" style="fill:var(--accent)">0.278</text><rect x="362.0" y="82.0" width="100.0" height="56.0" rx="8" style="fill:var(--accent);fill-opacity:0.14;stroke:var(--accent);stroke-width:2.2"/><text x="412.0" y="105.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--fg)">price.js</text><text x="412.0" y="127.0" font-size="15.5" text-anchor="middle" style="fill:var(--accent)">0.513</text><rect x="6.0" y="148.0" width="100.0" height="56.0" rx="8" style="fill:none;stroke:var(--fg);stroke-width:1.6"/><text x="56.0" y="171.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--fg)">test.js</text><text x="56.0" y="193.0" font-size="15.5" text-anchor="middle" style="fill:var(--accent)">0.15</text><line x1="108.0" y1="44.0" x2="175.8" y2="44.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M183.0 44.0 L174.8 47.7 L174.8 40.3 z" style="fill:var(--fg)"/><text x="146.0" y="30.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">2 次</text><line x1="288.0" y1="54.0" x2="352.7" y2="88.6" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M359.0 92.0 L350.0 91.4 L353.5 84.9 z" style="fill:var(--fg)"/><text x="332.0" y="58.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">2 次</text><line x1="108.0" y1="170.0" x2="351.9" y2="123.4" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M359.0 122.0 L351.6 127.1 L350.2 119.9 z" style="fill:var(--fg)"/><text x="236.0" y="172.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">3 次</text>
</svg>
<figcaption>图 11　箭头是「谁调用了谁」，旁边是调用次数，方框里是算出来的分数。price.js 收到的最多，分数最高。</figcaption>
</figure>

从没有人调用的文件开始算。`app.js` 和 `test.js` 收不到分，都是 0.15。

`order.js` 只被 `app.js` 调用，而 `app.js` 只调用它一个，所以 0.85 倍全给它：

$$
0.15 + 0.85 \times 0.15 = 0.2775
$$

`price.js` 被 `order.js` 和 `test.js` 调用，这两个文件也都只调用它：

$$
\begin{aligned}
&0.15 + 0.85 \times (0.2775 + 0.15) \\
&= 0.15 + 0.85 \times 0.4275 \approx 0.513
\end{aligned}
$$

再把文件的分数落到函数上，按调用次数分。`order.js` 调用了 `price.js` 两次，一次 `total`，一次 `format`，各得一半。`test.js` 调用了三次，两次是 `total`，一次是 `subtotal`。所以：

$$
\begin{aligned}
\text{total：}& 0.2775 \times \tfrac{1}{2} + 0.15 \times \tfrac{2}{3} \\
&\approx 0.239 \\
\text{format：}& 0.2775 \times \tfrac{1}{2} \approx 0.139 \\
\text{subtotal：}& 0.15 \times \tfrac{1}{3} = 0.050
\end{aligned}
$$

`createOrder` 和 `receipt` 平分 `app.js` 的 0.15，各 0.075。

并列解开了：同样被调用一次，`format` 的分数高于 `createOrder`，因为用它的 `order.js` 自己也有人用。（完整的 PageRank 还会把 `price.js` 这种不调用别人的文件的分数重新分出去，数值会变，在这个例子里名次不变。）

### 装进预算

从分数最高的开始，一行一行往里装，再装就要超过预算时停下。预算定为 30 个 token：

<figure class="fig">
<svg viewBox="0 0 480 289" role="img" aria-label="九个函数签名按分数排序后装进 30 token 的预算">
<text x="8.0" y="20.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">按分数从高到低</text><text x="330.0" y="20.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">分数</text><text x="472.0" y="20.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">累计 token</text><text x="8.0" y="47.0" font-size="13.5" textLength="88.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">total(cart)</text><rect x="212.0" y="32.0" width="70.0" height="19.0" rx="3" style="fill:var(--accent)"/><text x="330.0" y="47.0" font-size="14.5" text-anchor="end" style="fill:var(--accent)">0.239</text><text x="472.0" y="47.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">8</text><text x="8.0" y="74.0" font-size="13.5" textLength="96.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">format(yuan)</text><rect x="212.0" y="59.0" width="40.7" height="19.0" rx="3" style="fill:var(--accent)"/><text x="330.0" y="74.0" font-size="14.5" text-anchor="end" style="fill:var(--accent)">0.139</text><text x="472.0" y="74.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">14</text><text x="8.0" y="101.0" font-size="13.5" textLength="136.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">createOrder(cart)</text><rect x="212.0" y="86.0" width="22.0" height="19.0" rx="3" style="fill:var(--accent)"/><text x="330.0" y="101.0" font-size="14.5" text-anchor="end" style="fill:var(--accent)">0.075</text><text x="472.0" y="101.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">23</text><text x="8.0" y="128.0" font-size="13.5" textLength="112.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">receipt(order)</text><rect x="212.0" y="113.0" width="22.0" height="19.0" rx="3" style="fill:var(--accent)"/><text x="330.0" y="128.0" font-size="14.5" text-anchor="end" style="fill:var(--accent)">0.075</text><text x="472.0" y="128.0" font-size="14.5" text-anchor="end" style="fill:var(--fg)">28</text><text x="8.0" y="169.0" font-size="13.5" textLength="112.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">subtotal(cart)</text><rect x="212.0" y="154.0" width="14.7" height="19.0" rx="3" style="fill:var(--accent);fill-opacity:0.4"/><text x="330.0" y="169.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">0.050</text><text x="472.0" y="169.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">33</text><text x="8.0" y="196.0" font-size="13.5" textLength="168.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">send(res, code, body)</text><text x="330.0" y="196.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">0</text><text x="472.0" y="196.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">45</text><text x="8.0" y="223.0" font-size="13.5" textLength="104.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">findItem(url)</text><text x="330.0" y="223.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">0</text><text x="472.0" y="223.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">51</text><text x="8.0" y="250.0" font-size="13.5" textLength="128.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">handle(req, res)</text><text x="330.0" y="250.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">0</text><text x="472.0" y="250.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">58</text><text x="8.0" y="277.0" font-size="13.5" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">start()</text><text x="330.0" y="277.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">0</text><text x="472.0" y="277.0" font-size="14.5" text-anchor="end" style="fill:var(--muted)">62</text><line x1="8.0" y1="143.0" x2="372.0" y2="143.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><text x="472.0" y="148.0" font-size="14.5" text-anchor="end" style="fill:var(--warn)">预算 30</text>
</svg>
<figcaption>图 12　从分数最高的开始往里装，再装一行就会超过 30 时停下。留下 4 个，后面 5 个被挤掉。token 数包含文件名那几行。</figcaption>
</figure>

这套做法来自开源工具 Aider。它从 2023 年起用 tree-sitter 取出签名，用 PageRank 排序，默认预算约 1,000 个 token。实际的权重比我们多几条：用户在对话里提到过的名字乘 10，正在编辑的文件里用到的函数乘 50，这样地图会跟着当前的任务变。

地图的短处也写在图 12 里。分数为 0 的最先被挤掉，`start` 就在其中，而它正是问题一的答案所在。就算没有挤掉，签名 `start()` 里也看不出端口是 8080。

## 代码一改，目录就旧了

三字母索引、符号表、代码地图、向量，都是提前算好的。可是 Agent 的工作就是改代码。

现在动手做问题二，把 `price.js` 里的 `total` 改成：

```
function total(cart, ship) {
  const s = subtotal(cart);
  return (s >= 200 ? s - 20 : s) + ship;
}
```

改完，Agent 想确认一下，搜 `ship`。如果索引还是改之前的那份会怎样？`ship` 拆成 shi 和 hip，旧目录里这两个片段都没有名单，交集是空的，结果是「没有匹配」。可是文件里明明有 2 行，还是它自己刚写的。

旧目录会犯两种错，轻重完全不同：

- **名单里多了一个文件**：回原文核对时会剔掉，只是白读一次。
- **名单里少了一个文件**：直接漏掉，没有任何提示。

所以找文字的索引必须跟上每一次修改。向量宽松一些：函数里改一两行，意思没怎么变，旧向量还能指到差不多的地方，可以晚一点再重算（Cursor 讲片段索引的那篇文章里也是这么说的）。grep 没有目录，每次都读原文，永远不会过期。这是它除了简单之外的另一个好处。

### 怎么知道哪几块要重算

一有改动就全部重做一遍，太慢。怎样很快知道哪些变了？用 Git 那一讲的办法：给内容算哈希，也就是一个编号，内容变了，编号就变。

给每一块代码算一个编号；一个文件里各块的编号合在一起，再算出文件的编号；各文件的编号合在一起，再算出整个仓库的编号。这样就得到一棵**哈希树**（也叫 Merkle 树）：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="改了 total 之后哈希树里哪几个编号变了">
<rect x="170.0" y="6.0" width="140.0" height="46.0" rx="8" style="fill:var(--warn);fill-opacity:0.14;stroke:var(--warn);stroke-width:2.2"/><text x="240.0" y="25.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">整个仓库</text><text x="212.0" y="44.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">86bd39f</text><line x1="240.0" y1="52.0" x2="50.0" y2="84.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="6.0" y="84.0" width="88.0" height="46.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="50.0" y="103.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">config.json</text><text x="22.0" y="122.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">f81fd44</text><text x="50.0" y="147.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">1 块</text><line x1="240.0" y1="52.0" x2="145.0" y2="84.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="101.0" y="84.0" width="88.0" height="46.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="145.0" y="103.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">app.js</text><text x="117.0" y="122.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">70c39ae</text><text x="145.0" y="147.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">5 块</text><line x1="240.0" y1="52.0" x2="240.0" y2="84.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><rect x="196.0" y="84.0" width="88.0" height="46.0" rx="8" style="fill:var(--warn);fill-opacity:0.14;stroke:var(--warn);stroke-width:2.2"/><text x="240.0" y="103.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">price.js</text><text x="212.0" y="122.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">614845c</text><line x1="240.0" y1="52.0" x2="335.0" y2="84.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="291.0" y="84.0" width="88.0" height="46.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="335.0" y="103.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">order.js</text><text x="307.0" y="122.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">ccd7f17</text><text x="335.0" y="147.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">3 块</text><line x1="240.0" y1="52.0" x2="430.0" y2="84.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="386.0" y="84.0" width="88.0" height="46.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="430.0" y="103.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">test.js</text><text x="402.0" y="122.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">d6b6c94</text><text x="430.0" y="147.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">1 块</text><line x1="240.0" y1="130.0" x2="66.0" y2="192.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="14.0" y="192.0" width="104.0" height="46.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="66.0" y="211.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">subtotal</text><text x="38.0" y="230.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">cd88d79</text><line x1="240.0" y1="130.0" x2="182.0" y2="192.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><rect x="130.0" y="192.0" width="104.0" height="46.0" rx="8" style="fill:var(--warn);fill-opacity:0.14;stroke:var(--warn);stroke-width:2.2"/><text x="182.0" y="211.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">total</text><text x="154.0" y="230.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">29e976e</text><line x1="240.0" y1="130.0" x2="298.0" y2="192.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="246.0" y="192.0" width="104.0" height="46.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="298.0" y="211.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">format</text><text x="270.0" y="230.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">7ebe2ae</text><line x1="240.0" y1="130.0" x2="414.0" y2="192.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="362.0" y="192.0" width="104.0" height="46.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.4"/><text x="414.0" y="211.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">函数外</text><text x="386.0" y="230.0" font-size="13" textLength="56.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">f7889cc</text>
</svg>
<figcaption>图 13　改完 total 之后的编号。橙色的三个变了，绿色的和改之前一样。从上往下比，绿色的整枝都不用再看。</figcaption>
</figure>

（最下面一层就是 Git 给内容算编号的算法。上面两层，是把下一层的「名字 编号」一行一行写下来，再算一次 SHA-1；五个文件按 config、app、order、price、test 的顺序写，图里为了好画，把 price.js 放到了中间。没变的四个文件，图里只写了各有几块。）

改动从下往上传：`total` 这一块从 `b972a3c` 变成 `29e976e`；`price.js` 里写着它的编号，所以从 `5e6d232` 变成 `614845c`；整个仓库从 `aa79342` 变成 `86bd39f`。

检查时反过来，从上往下比新旧两棵树：

1. 比根：不同，说明有改动。比了 1 次。
2. 比 5 个文件：只有 `price.js` 不同。其余 4 个，连同它们下面的块，都不用再看。比了 5 次。
3. 比 `price.js` 的 4 块：只有 `total` 不同。比了 4 次。

$$
1 + 5 + 4 = 10
$$

比 10 次，就知道 14 块里只有 1 块要重新算向量。三字母索引也只处理 `price.js` 一个文件：在 17 个新出现的片段的名单里加上它，从 2 个消失的片段的名单里去掉它。

文件越多越划算。Cursor 还在给代码做向量的时候，用的就是这种树：5 万个文件，光是文件名和编号就有约 3.2 MB，没有树，每次同步都要整个传一遍；有了树，只沿着变了的那几枝往下走。他们现在给 grep 加速的索引换了一种办法：以某一次 Git 提交为底，提交之后的修改单独记一层，叠在上面。

<details class="pause"><summary>停一下：把 price.js 里的 format 整个挪到 total 前面，每个函数里面一个字都不改。哪几个编号会变？有几块要重新算向量？</summary>

`price.js` 的编号会变，因为各块的顺序变了，往上整个仓库的编号也变。

可是每一块自己的编号都没变：编号只由内容决定，和它在第几行没有关系。拿每一块的编号去旧的记录里查，都查得到，所以要重算的是 0 块，直接用存好的向量。

这和 Git 那一讲里「两个内容相同的文件只存一份」是同一个道理。

</details>

## 合起来：什么问题用什么办法

把四种办法和三个问题排在一起：

<figure class="fig">
<svg viewBox="0 0 480 282" role="img" aria-label="四种办法回答三个问题的结果">
<text x="140.0" y="20.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--fg)">问题一</text><text x="140.0" y="39.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">端口写死在哪</text><text x="272.0" y="20.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--fg)">问题二</text><text x="272.0" y="39.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">total 改参数</text><text x="404.0" y="20.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--fg)">问题三</text><text x="404.0" y="39.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">优惠在哪算</text><text x="66.0" y="81.0" font-size="15.5" text-anchor="end" font-weight="600" style="fill:var(--fg)">grep</text><rect x="78.0" y="50.0" width="124.0" height="50.0" rx="7" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="140.0" y="71.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">搜 8080</text><text x="140.0" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3 行里有它</text><rect x="210.0" y="50.0" width="124.0" height="50.0" rx="7" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="272.0" y="71.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">搜 total</text><text x="272.0" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">12 行里有 4 行</text><rect x="342.0" y="50.0" width="124.0" height="50.0" rx="7" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="404.0" y="71.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">搜 200</text><text x="404.0" y="90.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">5 行里有它</text><text x="66.0" y="139.0" font-size="15.5" text-anchor="end" font-weight="600" style="fill:var(--fg)">符号表</text><rect x="78.0" y="108.0" width="124.0" height="50.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="140.0" y="138.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">没有名字可查</text><rect x="210.0" y="108.0" width="124.0" height="50.0" rx="7" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="272.0" y="129.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">正好 4 行</text><text x="272.0" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">不多不少</text><rect x="342.0" y="108.0" width="124.0" height="50.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="404.0" y="138.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">没有名字可查</text><text x="66.0" y="197.0" font-size="15.5" text-anchor="end" font-weight="600" style="fill:var(--fg)">代码地图</text><rect x="78.0" y="166.0" width="124.0" height="50.0" rx="7" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="140.0" y="187.0" font-size="14.5" text-anchor="middle" style="fill:var(--muted)">签名里没有</text><text x="140.0" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">端口</text><rect x="210.0" y="166.0" width="124.0" height="50.0" rx="7" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="272.0" y="196.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">只看到定义</text><rect x="342.0" y="166.0" width="124.0" height="50.0" rx="7" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="404.0" y="187.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">看名字猜到</text><text x="404.0" y="206.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">price.js 的 total</text><text x="66.0" y="255.0" font-size="15.5" text-anchor="end" font-weight="600" style="fill:var(--fg)">向量</text><rect x="78.0" y="224.0" width="124.0" height="50.0" rx="7" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="140.0" y="245.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">排第 2</text><text x="140.0" y="264.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 1 是配置</text><rect x="210.0" y="224.0" width="124.0" height="50.0" rx="7" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="272.0" y="245.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">前 3 块全对</text><text x="272.0" y="264.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">但不知道停在 3</text><rect x="342.0" y="224.0" width="124.0" height="50.0" rx="7" style="fill:var(--ok);fill-opacity:0.14;stroke:var(--ok);stroke-width:2"/><text x="404.0" y="254.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">排第 1</text>
</svg>
<figcaption>图 14　绿格是这个问题上最省事的办法，蓝框是找得到但要再读、再筛，灰框是帮不上忙。没有哪一行三格全绿。</figcaption>
</figure>

怎么选，看你手里有什么：

- 手里有**一串确切的字**，比如报错信息、数字、配置项：grep。
- 手里有**一个名字**，要找全所有用到它的地方：符号表。没有符号表，就 grep 整词，再自己筛。
- 什么都没有，想先知道**仓库里有些什么**：代码地图，或者列出文件名。
- 只有**一个意思**，猜不出代码里会怎么写：先让模型换几个词 grep，还不行，再用向量。

它们可以接着用：看地图决定打开哪个文件，用 grep 找到那一行，改之前用符号表查一遍谁在用。

### 每条路要读多少 token

拿问题三算账。Agent Loop 那一讲讲过，模型不记事，每一圈都要把前面的内容重新发一遍，所以要把每次请求的输入加起来。

三条路线的开头都一样：系统提示、工具说明和问题。这里借用 Harness 那一讲第一次请求的大小，476 个 token。

- **边搜边读**：就是前面那 5 次调用。
- **先给地图**：请求里先放 62 个 token 的地图，再打开一个文件。
- **整仓塞进去**：把 5 个文件的全文都放进第一次请求，一次答完。

<figure class="fig">
<svg viewBox="0 0 480 154" role="img" aria-label="三条路线累计输入的 token">
<text x="88.0" y="32.0" font-size="15" text-anchor="end" style="fill:var(--fg)">边搜边读</text><rect x="96.0" y="10.0" width="49.9" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.25;stroke:var(--accent);stroke-width:1.4"/><text x="120.9" y="31.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">476</text><rect x="145.9" y="10.0" width="51.6" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.25;stroke:var(--accent);stroke-width:1.4"/><text x="171.7" y="31.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">493</text><rect x="197.5" y="10.0" width="53.7" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.25;stroke:var(--accent);stroke-width:1.4"/><text x="224.4" y="31.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">513</text><rect x="251.2" y="10.0" width="68.3" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.25;stroke:var(--accent);stroke-width:1.4"/><text x="285.4" y="31.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">652</text><rect x="319.5" y="10.0" width="76.5" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.25;stroke:var(--accent);stroke-width:1.4"/><text x="357.8" y="31.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">730</text><text x="404.0" y="31.5" font-size="15.5" text-anchor="start" font-weight="600" style="fill:var(--accent)">2,864</text><text x="88.0" y="82.0" font-size="15" text-anchor="end" style="fill:var(--fg)">先给地图</text><rect x="96.0" y="60.0" width="56.4" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.25;stroke:var(--accent);stroke-width:1.4"/><text x="124.2" y="81.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">538</text><rect x="152.4" y="60.0" width="70.3" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.25;stroke:var(--accent);stroke-width:1.4"/><text x="187.5" y="81.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">671</text><text x="230.6" y="81.5" font-size="15.5" text-anchor="start" font-weight="600" style="fill:var(--accent)">1,209</text><text x="88.0" y="132.0" font-size="15" text-anchor="end" style="fill:var(--fg)">整仓塞进去</text><rect x="96.0" y="110.0" width="113.4" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.25;stroke:var(--accent);stroke-width:1.4"/><text x="152.7" y="131.5" font-size="14" text-anchor="middle" style="fill:var(--fg)">1,083</text><text x="217.4" y="131.5" font-size="15.5" text-anchor="start" font-weight="600" style="fill:var(--accent)">1,083</text>
</svg>
<figcaption>图 15　回答问题三，三条路线各发了几次请求、每次输入多少 token，右边是合计。这时仓库只有 5 个文件。</figcaption>
</figure>

（只数了内容，没有算对话标记和缓存折扣。）

$$
\begin{aligned}
\text{边搜边读：}& 476 + 493 + 513 \\
&{} + 652 + 730 = 2{,}864 \\
\text{先给地图：}& 538 + 671 = 1{,}209 \\
\text{整仓塞进去：}& 476 + 607 = 1{,}083
\end{aligned}
$$

最省的是整仓塞进去。没有算错：仓库只有 5 个文件时，搜来搜去还不如全读一遍。这和 RAG 那一讲「资料少就直接全放进去」是一个道理。

仓库变大之后呢？平均一个文件 $607 \div 5 = 121.4$ 个 token。边搜边读的花费只和「搜到多少、读了几段」有关；整仓塞进去，每多一个文件就多 121.4 个。设有 $n$ 个文件，两边相等时：

$$
\begin{aligned}
476 + 121.4\,n &= 2{,}864 \\
n &= \frac{2{,}388}{121.4} \approx 19.7
\end{aligned}
$$

所以到第 20 个文件，整仓塞进去就不如边搜边读了。

先给地图这条路呢？它发两次请求，每次都带着开头和地图；第 2 次还多出模型写的那一步和读回来的 `price.js`，一共 $671 - 538 = 133$ 个。地图平均每个文件 $62 \div 5 = 12.4$ 个 token，涨得慢，所以从第 7 个文件起，它就是三条里最省的：

$$
\begin{aligned}
\text{地图：}& 2 \times (476 + 12.4 \times 7) + 133 \\
&= 1{,}258.6 \\
\text{整仓：}& 476 + 121.4 \times 7 = 1{,}325.8
\end{aligned}
$$

等地图涨满 1,000 个 token 的预算，就不再变大，合计是 $2 \times (476 + 1000) + 133 = 3{,}085$，和边搜边读差不多。

到 5,000 个文件，整仓是 $607{,}000$ 个 token，一次就占掉 1M 窗口的六成。真实的文件通常比我们这几个长得多，多半放不下。

这个推算有一个前提：仓库变大，搜到的行数不变。搜得准，这个前提才成立。要是搜 `200` 命中了几千行，边搜边读也会被撑爆，实验 04 里可以试。

### 真实的工具现在怎么做

2026 年 12 月 28 日查各家文档和源码：

| 工具 | 怎么找代码 |
| --- | --- |
| Claude Code | grep 和按文件名查找，模型自己决定搜什么；装了代码智能插件，可以查定义和引用 |
| Codex | 多数模型的系统提示里写着：搜索优先用 ripgrep |
| Grok Build（原来的 Cursor） | 在你的电脑上建一份片段索引来加速 grep；不再做代码的向量 |
| Aider | tree-sitter 加 PageRank 的代码地图，默认约 1,000 个 token |
| GitHub 代码搜索 | 片段索引，另外给符号名建了索引 |

大的搜索还有一种常见的安排：派一个子 Agent 去搜，它在自己的窗口里翻几十个文件，只把结论交回来，主 Agent 的上下文保持干净。多 Agent 编排那一讲会细讲。

## 实验里讲了什么

1. **三字母索引**：输入任意一个词，看它拆成哪几段、每段的名单、交集和回查；5 个文件都能直接改，还可以换成 2 个或 4 个字符一段。
2. **四种找法，三个问题**：同一个问题换四种办法，看各自交回哪几行、找全了没有、多带回几行。
3. **代码地图的预算**：拖 token 上限，看哪些签名先被挤掉；切换按次数排和按 PageRank 排。
4. **找到那一行要花多少**：拖仓库的文件数，看三条路线的累计 token 在哪里交叉；再把「别的文件里也有这个词」调高，看边搜边读什么时候也撑不住。
5. **改一处，重算几块**：改动 `price.js`，看哈希树里哪几个编号变了；再用旧索引和新索引各搜一次。

## 和前后两讲的关系

RAG 那一讲在一本手册里找答案，上一讲《Agent 的长期记忆》在自己记下的笔记里找。它们找的都是人话，换个说法很常见，所以常常要靠向量。这一讲找的是代码：名字是确切的，常常要求找全，而且一直在变，所以主角换成了精确匹配和结构。找到之后怎么改，是 Harness 那一讲的内容。

下一讲把范围再放大：到整个互联网上去找。那里没有仓库那样确定的边界，找到的内容还可能是错的，除了「找得到」，还得问「信不信得过」。

## 延伸阅读

- Russ Cox，[Regular Expression Matching with a Trigram Index](https://swtch.com/~rsc/regexp/regexp4.html)（2012）。三字母索引的经典介绍，正则怎么拆成片段也在里面。
- GitHub，[The technology behind GitHub's new code search](https://github.blog/engineering/architecture-optimization/the-technology-behind-githubs-new-code-search/)（2023）。文中 ripgrep 的速度来自这里。
- Cursor，[Fast regex search: indexing text for agent tools](https://cursor.com/blog/fast-regex-search)（2026-03-23）；[Improving agent with semantic search](https://cursor.com/blog/semsearch)（2025-11-06）；[Securely indexing large codebases](https://cursor.com/blog/secure-codebase-indexing)（2026-01-27），哈希树的用法。
- Cursor 官方论坛，[关于去掉代码语义索引的说明](https://forum.cursor.com/t/what-do-you-think-about-cursor-removing-the-codebase-indexing-settings/165899)（2026-07）；Grok Build 文档，[Search](https://docs.grok.com/build/agents-window/agent/tools/search)。
- Aider，[Repository map](https://aider.chat/docs/repomap.html) 与 [Building a better repository map with tree sitter](https://aider.chat/2023/10/22/repomap.html)（2023）。
- Claude Code 文档，[Tools reference](https://code.claude.com/docs/en/tools-reference) 与 [Code intelligence plugins](https://code.claude.com/docs/en/plugins/code-intelligence)。
- The Pragmatic Engineer，[Building Claude Code with Boris Cherny](https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny)（2026）。
- [Embeddings vs. Grep: Rethinking the Dense Advantage in Code Search](https://arxiv.org/abs/2611.20455)（2026）。
