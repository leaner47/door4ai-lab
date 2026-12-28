---
title: "部署：为什么在你电脑上能打开，别人却打不开"
description: "给留言板加一个「AI 帮我润色」按钮，在自己电脑上好好的，把地址发给朋友却打不开。从 localhost 是什么讲起，一步步走到别人能用：监听哪个地址、构建做了什么、密钥放在哪、推送之后谁在替你发布、换版本时丢多少个请求、发坏了怎么退回。六个可交互实验。"
pubDate: 2026-12-28
tags: ["入门", "部署", "工具", "网站"]
lab: /labs/deployment/
series: ai-mastery
order: 3.6
---

<!-- 本文由 labs-src/deployment/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

在你电脑上能打开，是因为 `localhost` 的意思就是「这台电脑自己」。别人点开同一个地址，找的是**他自己的**电脑。**部署，就是把程序搬到一台一直开着、外面找得到的电脑上，让它在那里跑起来。**

难的不是搬第一次，是以后每改一行都要再搬一次。所以要讲清楚四件事：搬什么过去，什么绝对不能送出去，搬的那一刻正在访问的人怎么办，搬坏了怎么退回来。

## 贯穿的例子：留言板加一个「AI 帮我润色」

还是 HTTP 那一讲的留言板。这次多一个按钮：小林写下「照片拍得真好！」，点一下「AI 帮我润色」，框里的字换成模型改过的一句，满意了再提交。

程序分成两半：

- **网页**：`index.html`、`style.css`，还有两个 JavaScript 文件 `app.js` 和 `api.js`。它们送到访问者的浏览器里运行。按钮按下去，网页把这句话发给 `/api/polish`。
- **后端**：`server.js`，在服务器上运行。有人打开网站，它把上面那些网页文件送过去；有人要润色，它带上密钥去问大模型，再把回答交回网页。

为什么要绕一下后端？HTTP 那一讲说过：网页的代码访问者看得见，密钥不能放在里面。

你在自己的电脑上把后端跑起来（`node` 就是「读懂代码」那一讲见过的 Node.js，负责在浏览器外面运行 JavaScript），它说：

```
$ node server.js
在 127.0.0.1:3000 等着
```

浏览器打开 `http://localhost:3000`，一切正常。你高兴地把这个地址发给小陈。小陈说：打不开。

## 第一步：localhost 是「这台电脑自己」

`localhost` 看着像一个网站的名字，其实是一个固定的约定：不管在哪台电脑上，它对应的地址都是 `127.0.0.1`。这个地址是专门留出来的，意思是**发给我自己**。写着它的数据不会离开这台电脑，连网线都碰不到，系统在内部转一圈就交给本机上的程序。（有时你会看到 `::1`，那是同一个意思的 IPv6 写法。）

所以同一行 `localhost:3000`，在谁的电脑上打开，找的就是谁：

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="同一个 localhost:3000，在两台电脑上打开，各自找的是自己">
<text x="120.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">你的电脑</text><rect x="6.0" y="32.0" width="228.0" height="186.0" rx="12" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="120.0" y="58.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">浏览器打开</text><rect x="40.0" y="68.0" width="160.0" height="30.0" rx="15" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="120.0" y="88.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">localhost:3000</text><line x1="120.0" y1="102.0" x2="120.0" y2="134.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M120.0 142.0 L115.9 132.9 L124.1 132.9 z" style="fill:var(--ok)"/><text x="130.0" y="128.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok)">自己的 3000 号</text><rect x="40.0" y="146.0" width="160.0" height="54.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="120.0" y="169.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent)">留言板</text><text x="120.0" y="189.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">在 3000 等着</text><text x="360.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">小陈的电脑</text><rect x="246.0" y="32.0" width="228.0" height="186.0" rx="12" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="360.0" y="58.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">浏览器打开</text><rect x="280.0" y="68.0" width="160.0" height="30.0" rx="15" style="fill:none;stroke:var(--fg);stroke-width:1.4"/><text x="360.0" y="88.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">localhost:3000</text><line x1="360.0" y1="102.0" x2="360.0" y2="134.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M360.0 142.0 L355.9 132.9 L364.1 132.9 z" style="fill:var(--warn)"/><text x="370.0" y="128.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">自己的 3000 号</text><rect x="280.0" y="146.0" width="160.0" height="54.0" rx="8" style="fill:none;stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4"/><text x="360.0" y="178.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">这里没有程序</text>
</svg>
<figcaption>图 1　两台电脑之间没有任何连线：同一个地址，各找各的。</figcaption>
</figure>

小陈的电脑很听话地去找了「自己的 3000 号端口」。那里没有程序在等，于是连不上。在他的电脑上用命令行试，会看到：

```
$ curl http://localhost:3000
curl: (7) Failed to connect to localhost port 3000 after 0 ms: Could not connect to server
```

他没点错，你的程序也没坏。只是这个地址根本没有提到你的电脑。

## 第二步：门朝里开，还是朝外开

小陈来你家做客，连上了同一个 Wi-Fi。网络那一讲说过，家里每台设备都有一个内网地址，你的电脑是 `192.168.1.10`。这回地址里有你的电脑了，再试 `http://192.168.1.10:3000`：

```
$ curl http://192.168.1.10:3000
curl: (7) Failed to connect to 192.168.1.10 port 3000 after 2 ms: Could not connect to server
```

还是连不上。为什么？

「程序与进程」那一讲说过，程序想收数据，要先向系统登记一个端口，这叫**监听**（下面也简单说成「听」）。那里提过一句：登记的其实是「电脑的哪个地址 + 哪个端口」。现在这半句要用上了。

你的电脑这时有两个地址：`127.0.0.1` 只有自己能用，`192.168.1.10` 是 Wi-Fi 上的别人能用的。好比一间屋子有两扇门，一扇通里屋，一扇朝街。刚才 `server.js` 启动时说的是「在 127.0.0.1:3000 等着」，它只守着通里屋的那扇。小陈敲的是朝街的门，没人应。

要让两扇门都有人应，把监听的地址改成 `0.0.0.0`。它的意思是「这台电脑的所有地址」：

```js
// 只收自己电脑上来的
server.listen(3000, '127.0.0.1');

// 哪个地址来的都收
server.listen(3000, '0.0.0.0');
```

<figure class="fig">
<svg viewBox="0 0 480 312" role="img" aria-label="程序只听 127.0.0.1 时小陈进不来，改听 0.0.0.0 后两条路都通">
<text x="100.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent)">程序听 127.0.0.1:3000</text><rect x="96.0" y="30.0" width="378.0" height="116.0" rx="12" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="464.0" y="50.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">你的电脑</text><rect x="352.0" y="58.0" width="112.0" height="76.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="408.0" y="102.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent)">留言板</text><text x="110.0" y="75.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">你自己</text><text x="162.0" y="75.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">127.0.0.1</text><line x1="236.0" y1="70.0" x2="340.0" y2="70.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M348.0 70.0 L338.9 74.1 L338.9 65.9 z" style="fill:var(--ok)"/><text x="8.0" y="121.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">小陈</text><line x1="44.0" y1="116.0" x2="96.0" y2="116.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><rect x="92.0" y="104.0" width="8.0" height="24.0" rx="2" style="fill:var(--warn)"/><text x="110.0" y="121.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">192.168.1.10</text><line x1="206.0" y1="116.0" x2="262.0" y2="116.0" style="stroke:var(--warn);stroke-width:2.2;stroke-dasharray:5 4;fill:none"/><path d="M270.0 110.0 l12.0 12.0 M282.0 110.0 l-12.0 12.0" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><text x="292.0" y="121.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">没人应</text><text x="100.0" y="178.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent)">程序听 0.0.0.0:3000</text><rect x="96.0" y="188.0" width="378.0" height="116.0" rx="12" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="464.0" y="208.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">你的电脑</text><rect x="352.0" y="216.0" width="112.0" height="76.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="408.0" y="260.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent)">留言板</text><text x="110.0" y="233.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">你自己</text><text x="162.0" y="233.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">127.0.0.1</text><line x1="236.0" y1="228.0" x2="340.0" y2="228.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M348.0 228.0 L338.9 232.1 L338.9 223.9 z" style="fill:var(--ok)"/><text x="8.0" y="279.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">小陈</text><line x1="44.0" y1="274.0" x2="96.0" y2="274.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><rect x="92.0" y="262.0" width="8.0" height="24.0" rx="2" style="fill:var(--ok)"/><text x="110.0" y="279.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">192.168.1.10</text><line x1="206.0" y1="274.0" x2="340.0" y2="274.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M348.0 274.0 L338.9 278.1 L338.9 269.9 z" style="fill:var(--ok)"/>
</svg>
<figcaption>图 2　上：只守着里屋的门，小陈敲朝街的门没人应。下：两扇门都守着。</figcaption>
</figure>

看图 2 的橙色叉和它下面的绿色箭头：小陈的请求走的是同一条路，变的只是程序守不守那扇门。

`0.0.0.0` 是写给程序看的，不是给人打开的地址。别人还是要用 `192.168.1.10`。改了还不通，再看一眼电脑自带的防火墙（系统里管着外面谁能连进来的一道关卡），它可能也拦了一道。

很多开发工具默认只听本机。比如做网页常用的 Vite，监听的地址默认就是 `localhost`，要给别人看得专门加 `--host`。这是有意的：程序还没写好，先别让外面碰到。

<details class="pause"><summary>停一下：留言存在数据库里，数据库也跑在这台电脑上，只有后端会去问它。它该监听 127.0.0.1 还是 0.0.0.0？</summary>

监听 `127.0.0.1`。

后端和数据库在同一台电脑上，后端走 `127.0.0.1` 就能找到它。别的电脑没有理由直接连数据库，那就不给它们这扇门。以后换到服务器上，道理一样：能不朝外的，就不朝外。

</details>

## 第三步：家里的地址，外面找不到

小陈回了自己家，`192.168.1.10` 又打不开了。这是内网地址，只在你家里有效。你家对外只有路由器上的那一个公网地址，而路由器只认「里面先发起」的往来；外面突然来一个找 3000 号端口的，它的表里没有这一行，只能丢掉（网络那一讲的 NAT）。

就算想办法让路由器放行，你也得保证电脑永远不合盖、不断网、不重启。所以换个思路：把程序搬到一台**有公网地址、一直开着**的机器上，也就是服务器。假设租来的这台，公网地址是 `198.51.100.25`，域名 `example.com` 指向它。

把三种情况和三个人排成一张表，每一格写的是他该用哪个地址、能不能打开（`203.0.113.7` 是你家路由器的公网地址）：

<figure class="fig">
<svg viewBox="0 0 480 274" role="img" aria-label="程序在哪、听哪个地址，决定三个人各能不能打开">
<text x="208.0" y="32.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">你自己</text><text x="317.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">同一个</text><text x="317.0" y="40.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">Wi-Fi 的人</text><text x="426.0" y="32.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">外面的人</text><text x="8.0" y="81.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">在你的电脑上</text><text x="8.0" y="102.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">听 127.0.0.1</text><rect x="156.0" y="54.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><path d="M202.1 71.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="208.0" y="93.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">localhost</text><text x="208.0" y="110.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">打开了</text><rect x="265.0" y="54.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><path d="M311.9 65.9 l10.2 10.2 M322.1 65.9 l-10.2 10.2" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><text x="317.0" y="93.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">192.168.1.10</text><text x="317.0" y="110.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">那扇门没人应</text><rect x="374.0" y="54.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><path d="M420.9 65.9 l10.2 10.2 M431.1 65.9 l-10.2 10.2" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><text x="426.0" y="93.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">203.0.113.7</text><text x="426.0" y="110.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">路由器丢掉</text><text x="8.0" y="153.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">在你的电脑上</text><text x="8.0" y="174.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">听 0.0.0.0</text><rect x="156.0" y="126.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><path d="M202.1 143.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="208.0" y="165.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">localhost</text><text x="208.0" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">打开了</text><rect x="265.0" y="126.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><path d="M311.1 143.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="317.0" y="165.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">192.168.1.10</text><text x="317.0" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">打开了</text><rect x="374.0" y="126.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--warn);stroke-width:1.6"/><path d="M420.9 137.9 l10.2 10.2 M431.1 137.9 l-10.2 10.2" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><text x="426.0" y="165.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">203.0.113.7</text><text x="426.0" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">路由器丢掉</text><text x="8.0" y="225.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent)">在服务器上</text><text x="8.0" y="246.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">听 0.0.0.0</text><rect x="156.0" y="198.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><path d="M202.1 215.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="208.0" y="237.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">example.com</text><text x="208.0" y="254.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">打开了</text><rect x="265.0" y="198.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><path d="M311.1 215.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="317.0" y="237.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">example.com</text><text x="317.0" y="254.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">打开了</text><rect x="374.0" y="198.0" width="104.0" height="62.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><path d="M420.1 215.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="426.0" y="237.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">example.com</text><text x="426.0" y="254.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">打开了</text>
</svg>
<figcaption>图 3　每一格是这个人该用的地址（端口都是 3000）和结果。每改一处，绿色多一格。</figcaption>
</figure>

从上往下看，每改一处，绿色就多一格。最下面一行全绿，就是部署要做到的事。

（平时打开网站不用写 `:3000`，因为 `https` 默认去找 443 号端口。真的上线时，会有一层程序守着 443，再把请求转给后面的 3000。托管平台替你放好了这一层，第九步会看到它在做什么。这里先把端口写明，看得清楚些。）

（只想让朋友看一眼，不必租服务器：Cloudflare 那一讲的 Tunnel 能从你的电脑往外打通一条路。电脑一合上，路就断了。）

租来的可以是一整台云服务器，自己装 Node.js、自己启动程序；也可以是一个**托管平台**，你交代码，它替你找机器、替你启动。下面讲的几步，两种都一样要走，只是平台替你做掉了几步。

有一处特别容易踩。在托管平台上，请求先到平台的入口，那往往是另一台机器，再从那里转给你的程序，所以程序必须听 `0.0.0.0`。Render 和 Fly.io 是两家常见的托管平台，文档里都专门写了这一条。日志里写着「在 127.0.0.1 等着」，网站却打不开，多半就是它。

## 第四步：搬之前，先构建

代码是写给人看的：分成好几个文件，有注释，有缩进。浏览器不需要这些。从写给人看的代码，生成一份送给浏览器的，这一步叫**构建**（build）。生成的文件放在一个单独的文件夹里，习惯上叫 `dist`。

拿 `app.js` 和 `api.js` 走一遍，四个动作，每一步都数字节。

**一、合并。** `app.js` 里有一行 `import { polish } from './api.js'`，意思是「我要用那个文件里的 polish」。构建工具顺着这一行找过去，把两个文件接成一个。都在一个文件里了，`import` 那一行（35 B）和 `api.js` 里对应的 `export`（连空格 7 B）就用不上了，少了 42 B：两个文件原来一共 $376 + 353 = 729$ B，合并后是 687 B。

**二、去掉注释和空白。** 浏览器不看注释，也不看缩进。687 B 变成 413 B。

**三、压缩。** 送出去之前用 gzip 再压一次，浏览器收到后自动还原。413 B 变成 278 B。（这一步常常不归构建工具管，由服务器或平台在送出文件时顺手做，效果一样。）

<figure class="fig">
<svg viewBox="0 0 480 192" role="img" aria-label="两个 JavaScript 文件经过合并、去空白、压缩后的字节数">
<text x="134.0" y="25.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--fg)">写给人看的</text><text x="134.0" y="43.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">2 个文件</text><rect x="146.0" y="10.0" width="236.0" height="32.0" rx="4" style="fill:var(--line)"/><text x="390.0" y="32.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">729 B</text><text x="134.0" y="71.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--fg)">合并</text><text x="134.0" y="89.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">1 个文件</text><rect x="146.0" y="56.0" width="222.4" height="32.0" rx="4" style="fill:var(--line)"/><text x="376.4" y="78.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">687 B</text><text x="134.0" y="124.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--fg)">去掉注释和空白</text><rect x="146.0" y="102.0" width="133.7" height="32.0" rx="4" style="fill:var(--line)"/><text x="287.7" y="124.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">413 B</text><text x="134.0" y="170.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--fg)">压缩，上路</text><rect x="146.0" y="148.0" width="90.0" height="32.0" rx="4" style="fill:var(--accent)"/><text x="244.0" y="170.0" font-size="16" text-anchor="start" xml:space="preserve" style="fill:var(--accent)">278 B</text>
</svg>
<figcaption>图 4　app.js 和 api.js 走完三个动作，从 729 B 变成 278 B。</figcaption>
</figure>

最后路上走的是原来的 $\dfrac{ 278 }{ 729 } \approx 38\%$。

真的工具还会把 `button` 这样的名字改短成一个字母。拿同样两个文件交给 esbuild（一个常用的构建工具），得到 331 B，压缩后 252 B。文件大了，省的字节就可观：这个课程网站用来排公式的程序 KaTeX，写给人看的是 618,563 B，构建后 272,537 B，再压缩只剩 76,171 B，大约八分之一。

合并还有一个好处，不在字节上，在**来回的次数**上。浏览器拿到 `index.html`，才知道要 `app.js`；拿到 `app.js`，读到 `import`，才知道还要 `api.js`。一层一层，每一层都要等一个来回。用 Cloudflare 那一讲的合肥到洛杉矶，一个来回 157 ms：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="分开的文件要三个来回，合并之后两个来回">
<text x="8.0" y="26.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">分开的文件</text><text x="128.0" y="49.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">index.html</text><rect x="136.0" y="34.0" width="94.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="128.0" y="73.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">app.js</text><rect x="232.0" y="58.0" width="94.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="128.0" y="97.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">style.css</text><rect x="232.0" y="82.0" width="94.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="128.0" y="121.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">api.js</text><rect x="328.0" y="106.0" width="94.0" height="19.0" rx="3" style="fill:var(--line)"/><line x1="424.0" y1="32.0" x2="424.0" y2="130.0" style="stroke:var(--fg);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><text x="420.0" y="26.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--fg)">3 个来回，471 ms</text><text x="8.0" y="160.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent)">构建之后</text><text x="128.0" y="183.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">index.html</text><rect x="136.0" y="168.0" width="94.0" height="19.0" rx="3" style="fill:var(--accent)"/><text x="128.0" y="207.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">app.7a52117f.js</text><rect x="232.0" y="192.0" width="94.0" height="19.0" rx="3" style="fill:var(--accent)"/><text x="128.0" y="231.0" font-size="14" text-anchor="end" xml:space="preserve" style="fill:var(--muted)">style.5e675898.css</text><rect x="232.0" y="216.0" width="94.0" height="19.0" rx="3" style="fill:var(--accent)"/><line x1="328.0" y1="166.0" x2="328.0" y2="240.0" style="stroke:var(--fg);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><text x="336.0" y="202.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">2 个来回，314 ms</text>
</svg>
<figcaption>图 5　每一条从发出请求画到拿到文件。api.js 要等 app.js 到了才知道要取，合并之后这一层就没有了。</figcaption>
</figure>

少了一层，省 157 ms。真实的项目有几百个文件，层数更多，省得也更多。（只算来回，没算握手和处理。）

**四、给文件名加上指纹。** Git 那一讲见过：把内容送进哈希函数，得到一个编号，内容变一点，编号就面目全非。构建工具取编号的前几位，写进文件名：

```
app.js    →  app.7a52117f.js
style.css →  style.5e675898.css
```

再把 `index.html` 里引用的名字一起改掉。

为什么要这样？Cloudflare 那一讲说过，节点和浏览器会把文件存一份副本，你改了内容，它们不知道。现在内容一变，名字就变，对它们来说是一个没见过的新文件，自然会来取；内容没变，名字也没变，接着用副本。

它们又怎么知道新名字？看 `index.html`。它自己不改名，改了网址就变了。所以对它要另外交代：别直接用副本。Cloudflare 那一讲说过，节点默认不存 HTML；浏览器手里那份，Cloudflare Pages 默认也要求每次先来问一声有没有更新。于是打开网页拿到的总是最新的 `index.html`，里面写着新的文件名。

把 `app.js` 里的 `'click'` 改成 `'dblclick'`（双击才润色）再构建一次，名字变成 `app.58ad6733.js`。

<details class="pause"><summary>停一下：只改了 <code>app.js</code> 里的一句注释，再构建一次，文件名会变吗？</summary>

不会，还是 `app.7a52117f.js`。

指纹是对**构建之后**的内容算的。注释在第二步已经去掉了，改不改它，去掉之后的内容一模一样，算出来的编号也就一样。访问者一个字节都不用重新下载。

</details>

## 第五步：送到访问者手里的，谁都能看

构建完，东西分成了两堆：

- `dist/` 里的网页文件，每个访问者都会拿到一份。
- `server.js` 和它要用的东西，留在服务器上，谁也不送。

密钥必须在第二堆。这个道理 HTTP 那一讲讲过。可是真的做起来，有一种写法很容易骗过自己：听说「密钥要放进环境变量」，就在**网页代码**里这样写：

```js
'Authorization':
  'Bearer ' + import.meta.env.VITE_API_KEY
```

代码里确实没有密钥了。但浏览器在别人的电脑上，读不到你的环境变量，构建工具只有一个办法：在构建的时候，**把这一处换成它的值**。于是送出去的文件里，密钥原原本本地写在那里：

<figure class="fig">
<svg viewBox="0 0 480 290" role="img" aria-label="两种写法构建出同一个文件，密钥原样在里面，送给每一个访问者">
<text x="120.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">直接写</text><rect x="6.0" y="30.0" width="228.0" height="34.0" rx="8" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="120.0" y="51.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">'Bearer ' + 'sk-demo-1234'</text><text x="360.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">写成「环境变量」</text><rect x="246.0" y="30.0" width="228.0" height="34.0" rx="8" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="360.0" y="51.0" font-size="13" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">… + import.meta.env.VITE_API_KEY</text><line x1="120.0" y1="70.0" x2="163.0" y2="94.1" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M170.0 98.0 L160.0 97.1 L164.0 90.0 z" style="fill:var(--muted)"/><line x1="360.0" y1="70.0" x2="317.0" y2="94.1" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M310.0 98.0 L316.0 90.0 L320.0 97.1 z" style="fill:var(--muted)"/><text x="240.0" y="88.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">构建</text><rect x="28.0" y="102.0" width="424.0" height="128.0" rx="10" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="42.0" y="125.0" font-size="15" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--accent)">dist/app.37fc96ee.js</text><text x="42.0" y="151.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">…headers:{'Content-Type':'application/json',</text><text x="42.0" y="176.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">'Authorization':'Bearer '+</text><rect x="40.0" y="185.0" width="126.4" height="22.0" rx="4" opacity="0.22" style="fill:var(--warn)"/><text x="43.0" y="201.0" font-size="14" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--warn);font-family:var(--mono)">'sk-demo-1234'</text><text x="169.4" y="201.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:var(--mono)">,'anthropic-version'…</text><line x1="240.0" y1="234.0" x2="240.0" y2="254.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M240.0 262.0 L235.9 252.9 L244.1 252.9 z" style="fill:var(--warn)"/><text x="240.0" y="281.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--warn)">每一个访问者</text>
</svg>
<figcaption>图 6　两种写法，构建出来是同一个文件。橙色的是密钥，每个访问者都会拿到。</figcaption>
</figure>

上面两种写法，构建出来的文件一个字节都不差，连指纹都一样：`app.37fc96ee.js`。从第 176 个字符开始，就是那把密钥。

这不是工具的毛病，文档写得很清楚：Vite 里名字以 `VITE_` 开头的变量会写进网页，不能放密钥；另一个常用的工具 Next.js，以 `NEXT_PUBLIC_` 开头的也一样。**凡是会写进网页的变量，值就等于公开了。**

自己查一遍很容易：构建之后，在 `dist/` 里搜密钥的开头几个字符（`-r` 是把文件夹里的文件都搜一遍）。

```
$ grep -r "sk-demo" dist/
```

什么都没搜到，也别马上放心：把密钥拆成几段、运行时再拼起来，搜是搜不到，可浏览器发请求时总要拼成完整的一行头，在开发者工具里一眼就看见。真正可靠的只有一种写法：网页只跟自己的后端说话，密钥从头到尾不出服务器。Anthropic 的文档也是这样要求的：从自己的后端去问模型，不要从网页里直接问。

## 第六步：密钥放在服务器的环境变量里

那服务器上的密钥写在哪？也不写进 `server.js`。代码要提交到 Git，提交过的东西会一直留在历史里，仓库一公开，密钥就跟着公开了。安全公司 GitGuardian 专门扫描公开的 GitHub 提交，光 2025 年就新发现了 2,865 万条写在代码里的密钥。

办法是命令行那一讲的**环境变量**：启动程序时交过去的一张表，每行是「名字=值」。代码里只写「去表里读 `API_KEY` 这一行」：

```js
const key = process.env.API_KEY;
const port = process.env.PORT ?? 3000;
```

（`process.env` 就是那张表；`?? 3000` 的意思是「表里没有的话，就用 3000」。）

同一份代码，在两个地方读到两张不同的表：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="同一份 server.js，在两台机器上读到两张不同的环境变量表">
<text x="120.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">你的电脑</text><rect x="6.0" y="32.0" width="228.0" height="96.0" rx="8" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="18.0" y="56.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">API_KEY</text><text x="110.0" y="56.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">sk-demo-1234</text><text x="18.0" y="84.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">PORT</text><text x="110.0" y="84.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">3000</text><text x="18.0" y="112.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">DATABASE</text><text x="110.0" y="112.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">dev.db</text><line x1="120.0" y1="134.0" x2="154.2" y2="166.5" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M160.0 172.0 L150.6 168.7 L156.2 162.8 z" style="fill:var(--muted)"/><text x="360.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">服务器</text><rect x="246.0" y="32.0" width="228.0" height="96.0" rx="8" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="258.0" y="56.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">API_KEY</text><text x="350.0" y="56.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--warn)">另一把密钥</text><text x="258.0" y="84.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">PORT</text><text x="350.0" y="84.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">8080</text><text x="258.0" y="112.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">DATABASE</text><text x="350.0" y="112.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">线上的数据库</text><line x1="360.0" y1="134.0" x2="325.8" y2="166.5" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M320.0 172.0 L323.8 162.8 L329.4 168.7 z" style="fill:var(--muted)"/><rect x="90.0" y="176.0" width="300.0" height="62.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="240.0" y="201.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent)">server.js</text><text x="240.0" y="224.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--accent);font-family:var(--mono)">process.env.API_KEY</text>
</svg>
<figcaption>图 7　代码一个字不改，读到的值跟着机器走。这几行只是示意。</figcaption>
</figure>

自己电脑上的这张表，通常写在项目里一个叫 `.env` 的文件里，启动时让 Node.js 去读：

```
$ node --env-file=.env server.js
```

`.env` 里有真的密钥，**不能提交**。仓库里可以放一个叫 `.gitignore` 的文本文件，每行写一个名字，写在里面的，Git 就当没看见。在里面加一行 `.env`，而且要赶在第一次提交之前：已经提交过的文件，再写进去也不管用了。服务器上的那张表，在托管平台的设置页面里填，常叫 Environment Variables 或 Secrets。

除了密钥，凡是「两个地方不一样」的东西都放进这张表：听哪个端口、连哪个数据库。在自己电脑上测试时连一个练手用的数据库，就不会把真的留言弄坏。

它也带来部署时最常见的一种失败：代码搬过去了，表忘了填。所以程序一启动就该检查，缺了就说清楚、马上退出，别等到有人点按钮才出错：

```
$ node server.js
缺少 API_KEY，退出
```

<details class="pause"><summary>停一下：密钥换了新的，你改好了 <code>.env</code>，程序一直开着没动。这时它用的是新的还是旧的？</summary>

旧的。实测也是这样：启动时是 `sk-demo-1234`，把文件改成 `sk-demo-5678`，再问程序，它手里还是 `sk-demo-1234`；重启之后才变成 `sk-demo-5678`。

命令行那一讲说过，这张表是启动时**抄一份**交给程序的。抄完之后，原件怎么改都与它无关。所以改了环境变量，要重启程序；如果是构建时写进网页的那种，还得重新构建。

</details>

## 第七步：推送一次，机器替你搬一次

到这里，搬一次要做五件事：取最新的代码、装依赖（依赖就是你的代码用到的、别人写好的库）、跑测试（测试是专门检查代码对不对的一小段程序）、构建、把旧程序换成新的。每改一行都手动做一遍，迟早会漏一步。

漏一步能有多贵？2012 年，美国的股票交易公司 Knight Capital 更新程序，要把新代码拷到 8 台服务器上，技术员漏了 1 台，也没有第二个人复核。开盘后，漏掉的那台还在跑旧代码，45 min 里不停地发出错误的订单，最后亏了 4.6 亿多美元。

所以把这五件事写成一张清单，放在仓库里，交给另一台机器做。你一推送，GitHub 就通知它，它从第一条做到最后一条。这叫**流水线**，英文缩写 CI/CD。

```
git clone …      # 取代码
npm ci           # 装依赖
npm test         # 跑测试
npm run build    # 构建
（启动新的，换下旧的）
```

（`npm` 是 Node.js 自带的工具，既管装库，也管跑这些事先起好名字的命令。`npm ci` 装的版本严格照着仓库里的 `package-lock.json`，所以每次装出来都一样。）

规矩只有一条：**哪一步的退出码不是 0，就停在那里，后面的都不做。** 命令行那一讲说过，0 是成功，别的都是没成功。

举个例子。后端的 `limit.js` 里有一个小函数，管着哪些留言可以拿去问模型：空的不问，超过 200 个字的也不问。测试有三条，专门检查它。有一天你改代码，把 `<= 200` 手滑写成了 `>= 200`，测试这一步会打出：

```
$ npm test
✓ 空的留言，不去问模型
✗ 7 个字的留言，可以问（应该是 true，得到 false）
✗ 201 个字的留言，不去问（应该是 false，得到 true）
```

最后留下的退出码是 1（npm 自己还会打几行，这里没抄）。构建和替换都不会发生，网站上还是上一版，访问者什么都不知道。

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="四次推送：只有五步全过，线上才换成 v2">
<text x="128.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">取代码</text><text x="186.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">装依赖</text><text x="244.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">测试</text><text x="302.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">构建</text><text x="360.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">替换</text><text x="446.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">线上</text><text x="8.0" y="62.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">没问题</text><line x1="149.0" y1="56.0" x2="165.0" y2="56.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="108.0" y="38.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M122.0 56.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="207.0" y1="56.0" x2="223.0" y2="56.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="166.0" y="38.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M180.1 56.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="265.0" y1="56.0" x2="281.0" y2="56.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="224.0" y="38.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M238.1 56.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="323.0" y1="56.0" x2="339.0" y2="56.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="282.0" y="38.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M296.1 56.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><rect x="340.0" y="38.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M354.1 56.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><rect x="418.0" y="39.0" width="56.0" height="34.0" rx="6" style="fill:var(--accent)"/><text x="446" y="62" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--paper)">v2</text><text x="8.0" y="112.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">测试没过</text><line x1="149.0" y1="106.0" x2="165.0" y2="106.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="108.0" y="88.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M122.0 106.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="207.0" y1="106.0" x2="223.0" y2="106.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="166.0" y="88.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M180.1 106.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="265.0" y1="106.0" x2="281.0" y2="106.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="224.0" y="88.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><path d="M238.9 100.9 l10.2 10.2 M249.1 100.9 l-10.2 10.2" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><line x1="323.0" y1="106.0" x2="339.0" y2="106.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="282.0" y="88.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><rect x="340.0" y="88.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><rect x="418.0" y="89.0" width="56.0" height="34.0" rx="6" style="fill:var(--line)"/><text x="446" y="112" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><text x="8.0" y="162.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">网页写错</text><line x1="149.0" y1="156.0" x2="165.0" y2="156.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="108.0" y="138.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M122.0 156.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="207.0" y1="156.0" x2="223.0" y2="156.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="166.0" y="138.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M180.1 156.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="265.0" y1="156.0" x2="281.0" y2="156.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="224.0" y="138.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M238.1 156.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="323.0" y1="156.0" x2="339.0" y2="156.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="282.0" y="138.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><path d="M296.9 150.9 l10.2 10.2 M307.1 150.9 l-10.2 10.2" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><rect x="340.0" y="138.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4"/><rect x="418.0" y="139.0" width="56.0" height="34.0" rx="6" style="fill:var(--line)"/><text x="446" y="162" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><text x="8.0" y="212.0" font-size="15" text-anchor="start" xml:space="preserve" style="fill:var(--fg)">起不来</text><line x1="149.0" y1="206.0" x2="165.0" y2="206.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="108.0" y="188.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M122.0 206.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="207.0" y1="206.0" x2="223.0" y2="206.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="166.0" y="188.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M180.1 206.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="265.0" y1="206.0" x2="281.0" y2="206.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="224.0" y="188.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M238.1 206.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><line x1="323.0" y1="206.0" x2="339.0" y2="206.0" style="stroke:var(--line);stroke-width:2;fill:none"/><rect x="282.0" y="188.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><path d="M296.1 206.0 l4.2 5.1 l8.5 -10.2" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><rect x="340.0" y="188.0" width="40.0" height="36.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><path d="M354.9 200.9 l10.2 10.2 M365.1 200.9 l-10.2 10.2" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><rect x="418.0" y="189.0" width="56.0" height="34.0" rx="6" style="fill:var(--line)"/><text x="446" y="212" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text>
</svg>
<figcaption>图 8　四次推送。橙叉是出错的那一步，虚线框是没有做的。</figcaption>
</figure>

竖着看最右边一列：只有五步全过，线上才换成 v2。不管停在哪一步，线上都是好好的 v1。（中间两次停下时，还没有碰到线上的程序。最后一次已经在换了，v1 凭什么还在？这要看怎么换，第八、九步讲。）

流水线还顺手治好了「在我电脑上明明能跑」。它每次都从一台**空的**机器开始，仓库里没有的，它就没有。所以常见的几种失败，原因都是「你电脑上有，仓库里没有」：

- 新建了一个文件，忘了 `git add`。
- 装过一个库，忘了提交记着它的 `package.json` 和 `package-lock.json`。
- 代码里写的是 `Limit.js`，文件其实叫 `limit.js`。Mac 和 Windows 通常不分大小写，服务器用的 Linux 分。
- 需要的环境变量，只写在你自己的 `.env` 里。

<details class="pause"><summary>停一下：有人嫌测试打出来的字太多，把那一行改成 <code>npm test | tail -n 1</code>，只看最后一行。测试失败时，流水线还会停吗？</summary>

多半不会停。

命令行那一讲说过，一条管道只报**最后一个**程序的退出码。`npm test` 失败了，但 `tail` 顺利地打出了最后一行，留下的是 0。流水线以为成功了，接着去构建。实测也是如此。

GitHub Actions 默认就是这样执行每一步的。在配置里写明 `shell: bash`，它才会加上一个叫 `pipefail` 的开关，让管道里任何一个失败都算失败，这时就停得住了。

</details>

## 第八步：换上新版本的那 8 s

五步里，前四步都在别的机器上做，不影响正在访问的人。只有最后一步碰得到他们。

线上正跑着 v1，听着 3000 号端口。「程序与进程」那一讲说过，一个端口只登记给一个进程，v1 不退，v2 就登记不上。最直接的做法是：停掉 v1，再启动 v2。

可是 v2 启动要时间：读代码、连数据库、做些准备。假设要 8 s。这 8 s 里，3000 号端口后面没有人。

再假设网站每 1 s 来 5 个请求（和 8 s 一样，都是示意）。每 0.2 s 来一个，画成一根竖线：

<figure class="fig">
<svg viewBox="0 0 480 142" role="img" aria-label="停旧开新：v2 启动的 8 s 里 40 个请求全部失败">
<text x="8.0" y="34.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">请求</text><line x1="47.0" y1="18" x2="47.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="53.1" y1="18" x2="53.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="59.2" y1="18" x2="59.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="65.3" y1="18" x2="65.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="71.4" y1="18" x2="71.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="77.5" y1="18" x2="77.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="83.6" y1="18" x2="83.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="89.6" y1="18" x2="89.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="95.7" y1="18" x2="95.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="101.8" y1="18" x2="101.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="107.9" y1="12" x2="107.9" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="114.0" y1="12" x2="114.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="120.1" y1="12" x2="120.1" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="126.2" y1="12" x2="126.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="132.2" y1="12" x2="132.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="138.3" y1="12" x2="138.3" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="144.4" y1="12" x2="144.4" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="150.5" y1="12" x2="150.5" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="156.6" y1="12" x2="156.6" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="162.7" y1="12" x2="162.7" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="168.8" y1="12" x2="168.8" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="174.8" y1="12" x2="174.8" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="180.9" y1="12" x2="180.9" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="187.0" y1="12" x2="187.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="193.1" y1="12" x2="193.1" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="199.2" y1="12" x2="199.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="205.3" y1="12" x2="205.3" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="211.4" y1="12" x2="211.4" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="217.4" y1="12" x2="217.4" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="223.5" y1="12" x2="223.5" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="229.6" y1="12" x2="229.6" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="235.7" y1="12" x2="235.7" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="241.8" y1="12" x2="241.8" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="247.9" y1="12" x2="247.9" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="254.0" y1="12" x2="254.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="260.0" y1="12" x2="260.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="266.1" y1="12" x2="266.1" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="272.2" y1="12" x2="272.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="278.3" y1="12" x2="278.3" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="284.4" y1="12" x2="284.4" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="290.5" y1="12" x2="290.5" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="296.6" y1="12" x2="296.6" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="302.6" y1="12" x2="302.6" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="308.7" y1="12" x2="308.7" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="314.8" y1="12" x2="314.8" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="320.9" y1="12" x2="320.9" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="327.0" y1="12" x2="327.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="333.1" y1="12" x2="333.1" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="339.2" y1="12" x2="339.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="345.2" y1="12" x2="345.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="351.3" y1="18" x2="351.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="357.4" y1="18" x2="357.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="363.5" y1="18" x2="363.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="369.6" y1="18" x2="369.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="375.7" y1="18" x2="375.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="381.8" y1="18" x2="381.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="387.8" y1="18" x2="387.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="393.9" y1="18" x2="393.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="400.0" y1="18" x2="400.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="406.1" y1="18" x2="406.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="412.2" y1="18" x2="412.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="418.3" y1="18" x2="418.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="424.4" y1="18" x2="424.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="430.4" y1="18" x2="430.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="436.5" y1="18" x2="436.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="442.6" y1="18" x2="442.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="448.7" y1="18" x2="448.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="454.8" y1="18" x2="454.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="460.9" y1="18" x2="460.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="467.0" y1="18" x2="467.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><text x="8.0" y="87.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)"></text><rect x="44.8" y="62.0" width="59.3" height="38.0" rx="5" style="fill:var(--line)"/><text x="74.4" y="87" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><rect x="106.5" y="63.0" width="240.2" height="36.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4"/><text x="226.6" y="87.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">v2 启动</text><rect x="349.1" y="62.0" width="120.1" height="38.0" rx="5" style="fill:var(--accent)"/><text x="409.1" y="87" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--paper)">v2</text><line x1="44.0" y1="112.0" x2="470.0" y2="112.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="104.9" y1="108.0" x2="104.9" y2="117.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="104.9" y="134.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">0 s</text><line x1="226.6" y1="108.0" x2="226.6" y2="117.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="226.6" y="134.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">4 s</text><line x1="348.3" y1="108.0" x2="348.3" y2="117.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="348.3" y="134.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">8 s</text>
</svg>
<figcaption>图 9　每根竖线是一个请求。第 0 s 停掉 v1，第 8 s v2 才接上，中间的橙色竖线正好 40 根。</figcaption>
</figure>

橙色的都落了空。数一数有多少根，就是每 1 s 的个数乘上空着的时间。用 $r$ 表示每 1 s 来几个请求，$T$ 表示新版本启动要几 s：

$$
r \times T = 5 \times 8 = 40\ \text{个}
$$

这 40 个请求，得到的都是「无法访问此网站」。要是一天发布 10 次，就是 400 个。

## 第九步：两份轮流换，先问一声「好了吗」

空着，是因为只有一份程序。那就开两份。

两份都要听端口，用不同的号码：A 听 3001，B 听 3002。它们前面放一个**转发器**，由它守着外面的门，每来一个请求，就轮流交给 A 或 B。（Cloudflare 那一讲把这种站在前面替网站接待的程序叫反向代理。）A 和 B 只需要听 `127.0.0.1`，朝外的只剩转发器。

换版本时，一份一份来：

1. 转发器先不给 A 派活。B 一个人接全部请求。
2. 等 A 把手上的请求答完，停掉它的 v1，启动 v2。
3. 转发器每 1 s 问 A 一次：「好了吗？」问的办法是请求一个专门的地址，比如 `/health`。连不上，或者回的不是 200，就是还没好。
4. 第 8 s，A 回了 200。转发器重新给它派活。
5. 对 B 再做一遍。

<figure class="fig">
<svg viewBox="0 0 480 190" role="img" aria-label="两份轮流换：任何时刻都有一份在接请求">
<text x="8.0" y="34.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">请求</text><line x1="45.9" y1="18" x2="45.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="49.8" y1="18" x2="49.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="53.7" y1="18" x2="53.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="57.6" y1="18" x2="57.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="61.4" y1="18" x2="61.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="65.3" y1="18" x2="65.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="69.2" y1="18" x2="69.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="73.0" y1="18" x2="73.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="76.9" y1="18" x2="76.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="80.8" y1="18" x2="80.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="84.7" y1="18" x2="84.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="88.5" y1="18" x2="88.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="92.4" y1="18" x2="92.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="96.3" y1="18" x2="96.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="100.2" y1="18" x2="100.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="104.0" y1="18" x2="104.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="107.9" y1="18" x2="107.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="111.8" y1="18" x2="111.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="115.6" y1="18" x2="115.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="119.5" y1="18" x2="119.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="123.4" y1="18" x2="123.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="127.3" y1="18" x2="127.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="131.1" y1="18" x2="131.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="135.0" y1="18" x2="135.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="138.9" y1="18" x2="138.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="142.8" y1="18" x2="142.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="146.6" y1="18" x2="146.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="150.5" y1="18" x2="150.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="154.4" y1="18" x2="154.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="158.2" y1="18" x2="158.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="162.1" y1="18" x2="162.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="166.0" y1="18" x2="166.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="169.9" y1="18" x2="169.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="173.7" y1="18" x2="173.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="177.6" y1="18" x2="177.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="181.5" y1="18" x2="181.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="185.4" y1="18" x2="185.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="189.2" y1="18" x2="189.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="193.1" y1="18" x2="193.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="197.0" y1="18" x2="197.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="200.8" y1="18" x2="200.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="204.7" y1="18" x2="204.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="208.6" y1="18" x2="208.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="212.5" y1="18" x2="212.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="216.3" y1="18" x2="216.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="220.2" y1="18" x2="220.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="224.1" y1="18" x2="224.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="228.0" y1="18" x2="228.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="231.8" y1="18" x2="231.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="235.7" y1="18" x2="235.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="239.6" y1="18" x2="239.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="243.4" y1="18" x2="243.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="247.3" y1="18" x2="247.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="251.2" y1="18" x2="251.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="255.1" y1="18" x2="255.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="258.9" y1="18" x2="258.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="262.8" y1="18" x2="262.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="266.7" y1="18" x2="266.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="270.6" y1="18" x2="270.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="274.4" y1="18" x2="274.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="278.3" y1="18" x2="278.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="282.2" y1="18" x2="282.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="286.0" y1="18" x2="286.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="289.9" y1="18" x2="289.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="293.8" y1="18" x2="293.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="297.7" y1="18" x2="297.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="301.5" y1="18" x2="301.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="305.4" y1="18" x2="305.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="309.3" y1="18" x2="309.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="313.2" y1="18" x2="313.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="317.0" y1="18" x2="317.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="320.9" y1="18" x2="320.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="324.8" y1="18" x2="324.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="328.6" y1="18" x2="328.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="332.5" y1="18" x2="332.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="336.4" y1="18" x2="336.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="340.3" y1="18" x2="340.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="344.1" y1="18" x2="344.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="348.0" y1="18" x2="348.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="351.9" y1="18" x2="351.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="355.8" y1="18" x2="355.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="359.6" y1="18" x2="359.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="363.5" y1="18" x2="363.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="367.4" y1="18" x2="367.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="371.2" y1="18" x2="371.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="375.1" y1="18" x2="375.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="379.0" y1="18" x2="379.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="382.9" y1="18" x2="382.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="386.7" y1="18" x2="386.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="390.6" y1="18" x2="390.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="394.5" y1="18" x2="394.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="398.4" y1="18" x2="398.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="402.2" y1="18" x2="402.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="406.1" y1="18" x2="406.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="410.0" y1="18" x2="410.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="413.8" y1="18" x2="413.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="417.7" y1="18" x2="417.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="421.6" y1="18" x2="421.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="425.5" y1="18" x2="425.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="429.3" y1="18" x2="429.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="433.2" y1="18" x2="433.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="437.1" y1="18" x2="437.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="441.0" y1="18" x2="441.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="444.8" y1="18" x2="444.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="448.7" y1="18" x2="448.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="452.6" y1="18" x2="452.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="456.4" y1="18" x2="456.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="460.3" y1="18" x2="460.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="464.2" y1="18" x2="464.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="468.1" y1="18" x2="468.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><text x="8.0" y="87.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">A</text><rect x="44.8" y="62.0" width="37.1" height="38.0" rx="5" style="fill:var(--line)"/><text x="63.4" y="87" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><rect x="84.3" y="63.0" width="151.7" height="36.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4"/><text x="160.2" y="87.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">v2 启动</text><rect x="238.4" y="62.0" width="230.8" height="38.0" rx="5" style="fill:var(--accent)"/><text x="353.8" y="87" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--paper)">v2</text><text x="8.0" y="135.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">B</text><rect x="44.8" y="110.0" width="192.0" height="38.0" rx="5" style="fill:var(--line)"/><text x="140.8" y="135" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><rect x="239.2" y="111.0" width="151.7" height="36.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4"/><text x="315.1" y="135.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">v2 启动</text><rect x="393.3" y="110.0" width="75.9" height="38.0" rx="5" style="fill:var(--accent)"/><text x="431.3" y="135" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--paper)">v2</text><line x1="44.0" y1="160.0" x2="470.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="82.7" y1="156.0" x2="82.7" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="82.7" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">0 s</text><line x1="237.6" y1="156.0" x2="237.6" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="237.6" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">8 s</text><line x1="392.5" y1="156.0" x2="392.5" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="392.5" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">16 s</text>
</svg>
<figcaption>图 10　A 换的时候 B 在接，B 换的时候 A 在接。竖线全是绿的。</figcaption>
</figure>

看上面那排竖线，一根橙色都没有。A 空着的 8 s，B 在；B 空着的 8 s，A 在。一共用了 $8 + 8 = 16$ s，失败 **0** 个。

第 3 步那一问，叫**健康检查**。它看着不起眼，去掉试试：转发器启动了 A 就当它好了，马上给它派活，又马上去换 B。于是两份同时在启动：

<figure class="fig">
<svg viewBox="0 0 480 190" role="img" aria-label="没有健康检查：两份同时在启动，8 s 里请求全部失败">
<text x="8.0" y="34.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">请求</text><line x1="47.0" y1="18" x2="47.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="53.1" y1="18" x2="53.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="59.2" y1="18" x2="59.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="65.3" y1="18" x2="65.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="71.4" y1="18" x2="71.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="77.5" y1="18" x2="77.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="83.6" y1="18" x2="83.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="89.6" y1="18" x2="89.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="95.7" y1="18" x2="95.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="101.8" y1="18" x2="101.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="107.9" y1="12" x2="107.9" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="114.0" y1="12" x2="114.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="120.1" y1="12" x2="120.1" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="126.2" y1="12" x2="126.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="132.2" y1="12" x2="132.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="138.3" y1="12" x2="138.3" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="144.4" y1="12" x2="144.4" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="150.5" y1="12" x2="150.5" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="156.6" y1="12" x2="156.6" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="162.7" y1="12" x2="162.7" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="168.8" y1="12" x2="168.8" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="174.8" y1="12" x2="174.8" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="180.9" y1="12" x2="180.9" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="187.0" y1="12" x2="187.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="193.1" y1="12" x2="193.1" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="199.2" y1="12" x2="199.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="205.3" y1="12" x2="205.3" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="211.4" y1="12" x2="211.4" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="217.4" y1="12" x2="217.4" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="223.5" y1="12" x2="223.5" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="229.6" y1="12" x2="229.6" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="235.7" y1="12" x2="235.7" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="241.8" y1="12" x2="241.8" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="247.9" y1="12" x2="247.9" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="254.0" y1="12" x2="254.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="260.0" y1="12" x2="260.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="266.1" y1="12" x2="266.1" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="272.2" y1="12" x2="272.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="278.3" y1="12" x2="278.3" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="284.4" y1="12" x2="284.4" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="290.5" y1="12" x2="290.5" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="296.6" y1="12" x2="296.6" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="302.6" y1="12" x2="302.6" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="308.7" y1="12" x2="308.7" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="314.8" y1="12" x2="314.8" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="320.9" y1="12" x2="320.9" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="327.0" y1="12" x2="327.0" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="333.1" y1="12" x2="333.1" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="339.2" y1="12" x2="339.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="345.2" y1="12" x2="345.2" y2="46" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><line x1="351.3" y1="18" x2="351.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="357.4" y1="18" x2="357.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="363.5" y1="18" x2="363.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="369.6" y1="18" x2="369.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="375.7" y1="18" x2="375.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="381.8" y1="18" x2="381.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="387.8" y1="18" x2="387.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="393.9" y1="18" x2="393.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="400.0" y1="18" x2="400.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="406.1" y1="18" x2="406.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="412.2" y1="18" x2="412.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="418.3" y1="18" x2="418.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="424.4" y1="18" x2="424.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="430.4" y1="18" x2="430.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="436.5" y1="18" x2="436.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="442.6" y1="18" x2="442.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="448.7" y1="18" x2="448.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="454.8" y1="18" x2="454.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="460.9" y1="18" x2="460.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="467.0" y1="18" x2="467.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><text x="8.0" y="87.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">A</text><rect x="44.8" y="62.0" width="59.3" height="38.0" rx="5" style="fill:var(--line)"/><text x="74.4" y="87" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><rect x="106.5" y="63.0" width="240.2" height="36.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4"/><text x="226.6" y="87.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">v2 启动</text><rect x="349.1" y="62.0" width="120.1" height="38.0" rx="5" style="fill:var(--accent)"/><text x="409.1" y="87" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--paper)">v2</text><text x="8.0" y="135.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">B</text><rect x="44.8" y="110.0" width="59.3" height="38.0" rx="5" style="fill:var(--line)"/><text x="74.4" y="135" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><rect x="106.5" y="111.0" width="240.2" height="36.0" rx="5" style="fill:none;stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4"/><text x="226.6" y="135.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">v2 启动</text><rect x="349.1" y="110.0" width="120.1" height="38.0" rx="5" style="fill:var(--accent)"/><text x="409.1" y="135" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--paper)">v2</text><line x1="44.0" y1="160.0" x2="470.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="104.9" y1="156.0" x2="104.9" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="104.9" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">0 s</text><line x1="226.6" y1="156.0" x2="226.6" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="226.6" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">4 s</text><line x1="348.3" y1="156.0" x2="348.3" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="348.3" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">8 s</text>
</svg>
<figcaption>图 11　没有问「好了吗」，A、B 同时在启动，又空出了 8 s。</figcaption>
</figure>

失败的又是 40 个，和停旧开新一样。**开两份，但不问一声，等于没开。**

健康检查还管另一件事。假设 v2 忘了配 `API_KEY`，一启动就退出：

<figure class="fig">
<svg viewBox="0 0 480 190" role="img" aria-label="v2 起不来：A 一直没有通过检查，B 上的 v1 接下全部请求">
<text x="8.0" y="34.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted)">请求</text><line x1="45.9" y1="18" x2="45.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="49.8" y1="18" x2="49.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="53.7" y1="18" x2="53.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="57.6" y1="18" x2="57.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="61.4" y1="18" x2="61.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="65.3" y1="18" x2="65.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="69.2" y1="18" x2="69.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="73.0" y1="18" x2="73.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="76.9" y1="18" x2="76.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="80.8" y1="18" x2="80.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="84.7" y1="18" x2="84.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="88.5" y1="18" x2="88.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="92.4" y1="18" x2="92.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="96.3" y1="18" x2="96.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="100.2" y1="18" x2="100.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="104.0" y1="18" x2="104.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="107.9" y1="18" x2="107.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="111.8" y1="18" x2="111.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="115.6" y1="18" x2="115.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="119.5" y1="18" x2="119.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="123.4" y1="18" x2="123.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="127.3" y1="18" x2="127.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="131.1" y1="18" x2="131.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="135.0" y1="18" x2="135.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="138.9" y1="18" x2="138.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="142.8" y1="18" x2="142.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="146.6" y1="18" x2="146.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="150.5" y1="18" x2="150.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="154.4" y1="18" x2="154.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="158.2" y1="18" x2="158.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="162.1" y1="18" x2="162.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="166.0" y1="18" x2="166.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="169.9" y1="18" x2="169.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="173.7" y1="18" x2="173.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="177.6" y1="18" x2="177.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="181.5" y1="18" x2="181.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="185.4" y1="18" x2="185.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="189.2" y1="18" x2="189.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="193.1" y1="18" x2="193.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="197.0" y1="18" x2="197.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="200.8" y1="18" x2="200.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="204.7" y1="18" x2="204.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="208.6" y1="18" x2="208.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="212.5" y1="18" x2="212.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="216.3" y1="18" x2="216.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="220.2" y1="18" x2="220.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="224.1" y1="18" x2="224.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="228.0" y1="18" x2="228.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="231.8" y1="18" x2="231.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="235.7" y1="18" x2="235.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="239.6" y1="18" x2="239.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="243.4" y1="18" x2="243.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="247.3" y1="18" x2="247.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="251.2" y1="18" x2="251.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="255.1" y1="18" x2="255.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="258.9" y1="18" x2="258.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="262.8" y1="18" x2="262.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="266.7" y1="18" x2="266.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="270.6" y1="18" x2="270.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="274.4" y1="18" x2="274.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="278.3" y1="18" x2="278.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="282.2" y1="18" x2="282.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="286.0" y1="18" x2="286.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="289.9" y1="18" x2="289.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="293.8" y1="18" x2="293.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="297.7" y1="18" x2="297.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="301.5" y1="18" x2="301.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="305.4" y1="18" x2="305.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="309.3" y1="18" x2="309.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="313.2" y1="18" x2="313.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="317.0" y1="18" x2="317.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="320.9" y1="18" x2="320.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="324.8" y1="18" x2="324.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="328.6" y1="18" x2="328.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="332.5" y1="18" x2="332.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="336.4" y1="18" x2="336.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="340.3" y1="18" x2="340.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="344.1" y1="18" x2="344.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="348.0" y1="18" x2="348.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="351.9" y1="18" x2="351.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="355.8" y1="18" x2="355.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="359.6" y1="18" x2="359.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="363.5" y1="18" x2="363.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="367.4" y1="18" x2="367.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="371.2" y1="18" x2="371.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="375.1" y1="18" x2="375.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="379.0" y1="18" x2="379.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="382.9" y1="18" x2="382.9" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="386.7" y1="18" x2="386.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="390.6" y1="18" x2="390.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="394.5" y1="18" x2="394.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="398.4" y1="18" x2="398.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="402.2" y1="18" x2="402.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="406.1" y1="18" x2="406.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="410.0" y1="18" x2="410.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="413.8" y1="18" x2="413.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="417.7" y1="18" x2="417.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="421.6" y1="18" x2="421.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="425.5" y1="18" x2="425.5" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="429.3" y1="18" x2="429.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="433.2" y1="18" x2="433.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="437.1" y1="18" x2="437.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="441.0" y1="18" x2="441.0" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="444.8" y1="18" x2="444.8" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="448.7" y1="18" x2="448.7" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="452.6" y1="18" x2="452.6" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="456.4" y1="18" x2="456.4" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="460.3" y1="18" x2="460.3" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="464.2" y1="18" x2="464.2" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="468.1" y1="18" x2="468.1" y2="46" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><text x="8.0" y="87.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">A</text><rect x="44.8" y="62.0" width="37.1" height="38.0" rx="5" style="fill:var(--line)"/><text x="63.4" y="87" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><rect x="84.3" y="63.0" width="384.1" height="36.0" rx="5" style="fill:none;stroke:var(--warn);stroke-width:1.6;stroke-dasharray:5 4"/><text x="276.4" y="87.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">v2 起不来</text><text x="8.0" y="135.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">B</text><rect x="44.8" y="110.0" width="424.4" height="38.0" rx="5" style="fill:var(--line)"/><text x="257.0" y="135" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">v1</text><line x1="44.0" y1="160.0" x2="470.0" y2="160.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="82.7" y1="156.0" x2="82.7" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="82.7" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">0 s</text><line x1="237.6" y1="156.0" x2="237.6" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="237.6" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">8 s</text><line x1="392.5" y1="156.0" x2="392.5" y2="165.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="392.5" y="182.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">16 s</text>
</svg>
<figcaption>图 12　v2 起不来，流量一直没有切过去，访问者什么都没察觉。</figcaption>
</figure>

A 一直没有回 200，转发器就一直不给它派活，也不会去动 B。等了一阵还不好，这次发布就宣告失败。B 上的 v1 从头接到尾，失败的还是 0 个。要是停旧开新，v1 已经没了，网站会一直断到有人发现。

这几种换法，用真的 Node.js 进程和一个小转发器在电脑上各跑了一遍：

| 换法 | 算出来失败 | 实测失败 |
| --- | --- | --- |
| 停旧开新 | 40 | 41 |
| 两份轮流，有健康检查 | 0 | 0 |
| 两份轮流，没有健康检查 | 40 | 42 |
| 两份轮流，v2 起不来 | 0 | 0 |

多出来的一两个有来历：除了设定的 8 s，进程自己启动也要一点时间。停旧开新的那一次，v2 到第 8.23 s 才真的开始收请求，$5 \times 8.23 \approx 41.2$。

<details class="pause"><summary>停一下：如果每一份每 1 s 最多只能接 4 个请求，两份轮流换，还是 0 个失败吗？</summary>

不是。平时两份一起，每 1 s 能接 $4 + 4 = 8$ 个，来的只有 5 个，够用。

换的时候只剩一份，每 1 s 来 5 个，接 4 个，多出来 1 个（假设接不下的就算失败）。一共换 16 s，所以失败 $1 \times 16 = 16$ 个。

开三份就好了：换的时候还剩两份，每 1 s 能接 8 个，够用，失败 0 个，只是要换三轮，用 24 s。所以开几份，要按「少一份的时候够不够」来算。

</details>

### 只租得起一份怎么办

顺序反过来：**先多开一份 v2，等它好了，再把流量切过去，最后停掉 v1。** 平时只有一份，换的那 8 s 里临时有两份，失败同样是 0 个，代价是那几 s 里要多用一份内存。

很多托管平台就是这样做的。常用来管理大批程序的 Kubernetes，默认规则是最多多开 25%（往上取整）、最多停掉 25%（往下取整）。平时开两份，$2 \times 25\% = 0.5$，往上取整是多开 1 份，往下取整是停掉 0 份，也就是先开新的，再停旧的。

如果网站只有网页文件，没有后端，就更省事：没有程序要启动，平台把新文件全部传好，再一下子切过去。

### 换的时候，两个版本同时在线

轮流换的那 16 s 里，前一半的请求由 v1 接，后一半由 v2 接；要是开了三份，中间还有一段，两个版本同时在接。还有人几分钟前就打开了网页，浏览器里跑的是旧网页，点按钮时找的却已经是新后端。

所以新版本不能不管旧版本。比如把 `/api/polish` 改名叫 `/api/rewrite`，旧网页的按钮马上就坏了。要改，就先让新后端两个地址都认，过些日子再去掉旧的。

## 第十步：发坏了，先退回去

v2 顺利上线。几天后你想做得更好：把原文和润色后的两句都存下来，于是有了 v3。测试过了，健康检查也过了，上线。然后有人说：点「润色」，出错了。

代码里有一处把 `text` 写成了 `txt`。测试没有测到这个按钮，`/health` 也不会去点它。**健康检查只能查出「起不来」，查不出「写错了」。**

这时候先别急着找 bug。v2 构建好的文件都还在，把最后一步再做一遍就行。还是一份一份轮流换，这次换上去的是 v2：

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="退回：转发器从 v3 指回 v2">
<text x="240.0" y="24.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">访问者</text><line x1="240.0" y1="32.0" x2="240.0" y2="46.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M240.0 54.0 L235.9 44.9 L244.1 44.9 z" style="fill:var(--muted)"/><rect x="160.0" y="58.0" width="160.0" height="36.0" rx="8" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="240.0" y="82.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">转发器</text><rect x="18.0" y="154.0" width="132.0" height="62.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.6"/><text x="84.0" y="180.0" font-size="18" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--muted)">v1</text><text x="84.0" y="203.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--muted)">最早的一版</text><rect x="174.0" y="154.0" width="132.0" height="62.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="240.0" y="180.0" font-size="18" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--accent)">v2</text><text x="240.0" y="203.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">上一版，好的</text><rect x="330.0" y="154.0" width="132.0" height="62.0" rx="8" style="fill:none;stroke:var(--warn);stroke-width:2"/><text x="396.0" y="180.0" font-size="18" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--warn)">v3</text><text x="396.0" y="203.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">润色出错</text><line x1="296.0" y1="98.0" x2="372.0" y2="144.0" style="stroke:var(--warn);stroke-width:2.2;stroke-dasharray:5 4;fill:none"/><path d="M328.0 115.0 l12.0 12.0 M340.0 115.0 l-12.0 12.0" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><line x1="240.0" y1="98.0" x2="240.0" y2="142.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M240.0 150.0 L235.9 140.9 L244.1 140.9 z" style="fill:var(--ok)"/><text x="230.0" y="130.0" font-size="15" text-anchor="end" xml:space="preserve" style="fill:var(--ok)">指回来</text>
</svg>
<figcaption>图 13　退回，就是让转发器重新指向 v2。v1、v2 的文件一直都在。</figcaption>
</figure>

取代码、装依赖、测试、构建，v2 都做过了，不用再做。按前面的数，退回去只要 16 s。而改好再发一版，要先找到错在哪，改完还得走完整条流水线：每步的时间取示意值，$3 + 15 + 6 + 8 + 16 = 48$ s，这还没算你找 bug 的时间。

先退回，再慢慢找。找到之后别忘了把代码也改好：仓库里最新的还是坏的 v3，下一次推送会把它再带上去。

### 数据不会跟着退

退回换的是程序。v3 上线期间，访问者写下的留言还在数据库里，那是真的数据，不能一起退掉。

麻烦在于 v3 动过那张表。数据库那一讲的 `messages` 表，原来有一列 `body` 放留言。为了存两句话，v3 把 `body` 改名叫 `original`（原文），又加了一列 `polished`（润色后）。v3 自己用着没问题。退回 v2，v2 还照老样子去查 `body`。用那一讲见过的 SQLite 真的跑一遍：

```
v2：SELECT name, body FROM messages
SQLite：no such column: body
```

这下连留言都显示不出来了，比退回之前更糟。

换一种改法：`body` 原样不动，只**加**一列 `polished`。v3 照样能存两句；退回 v2，v2 查的 `body` 还在，多出来的一列它根本不看。

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="两种改表的办法：改名之后 v2 找不到 body，只加一列两个版本都能用">
<text x="8.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">改名，再加一列</text><rect x="8.0" y="36.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="24.0" y="57.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">id</text><rect x="44.0" y="36.0" width="54.0" height="32.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="71.0" y="57.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">name</text><rect x="102.0" y="36.0" width="74.0" height="32.0" rx="4" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="139.0" y="57.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">original</text><rect x="180.0" y="36.0" width="76.0" height="32.0" rx="4" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="218.0" y="57.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">polished</text><rect x="282.0" y="12.0" width="92.0" height="82.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="328.0" y="34.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">v3</text><path d="M321.7 54.0 l4.5 5.4 l9.0 -10.8" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="328.0" y="83.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">查得到</text><rect x="382.0" y="12.0" width="92.0" height="82.0" rx="8" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="428.0" y="34.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">v2</text><path d="M422.6 48.6 l10.8 10.8 M433.4 48.6 l-10.8 10.8" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><text x="428.0" y="83.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--warn)">找不到 body</text><text x="8.0" y="142.0" font-size="16" text-anchor="start" font-weight="600" xml:space="preserve" style="fill:var(--fg)">只加一列</text><rect x="8.0" y="154.0" width="32.0" height="32.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="24.0" y="175.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">id</text><rect x="44.0" y="154.0" width="54.0" height="32.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="71.0" y="175.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">name</text><rect x="102.0" y="154.0" width="70.0" height="32.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.5"/><text x="137.0" y="175.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg)">body</text><rect x="176.0" y="154.0" width="76.0" height="32.0" rx="4" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="214.0" y="175.0" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--accent)">polished</text><rect x="282.0" y="130.0" width="92.0" height="82.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="328.0" y="152.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">v3</text><path d="M321.7 172.0 l4.5 5.4 l9.0 -10.8" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="328.0" y="201.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">查得到</text><rect x="382.0" y="130.0" width="92.0" height="82.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="428.0" y="152.0" font-size="16" text-anchor="middle" font-weight="600" xml:space="preserve" style="fill:var(--fg)">v2</text><path d="M421.7 172.0 l4.5 5.4 l9.0 -10.8" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="428.0" y="201.0" font-size="14" text-anchor="middle" xml:space="preserve" style="fill:var(--ok)">查得到</text>
</svg>
<figcaption>图 14　蓝色是 v3 动过的列。右边两格：这张表，v3 和 v2 各能不能用。</figcaption>
</figure>

规矩可以记成一句话：**一次发布只加不改，上一版就还退得回去。** 新加的列要允许空着，不然 v2 存留言时没填它，数据库会拒收。旧的列真的不想要了，等新版本稳定用了一阵、确定不会再退，再单独发一版把它删掉。

（最好的做法还是动表之前先备份一次。备份是另一条退路，管的是「数据被写坏了」。）

<details class="pause"><summary>停一下：v3 用的是「改名」那种办法，但它没有 bug，不需要退回。发布的时候会出事吗？</summary>

会。表要在换程序之前先改好，不然 v3 一起来就找不到新的列。所以轮流换的头 8 s 里，A 正在换成 v3，全部请求都由 B 接，而 B 还是 v2。表已经改过名了，v2 去查 `body`，得到的就是上面那句报错。

假设每个请求都要读留言，这 8 s 的 $5 \times 8 = 40$ 个全部失败。健康检查也不会提醒你，因为 B 一直回着 200。

所以「只加不改」不只是为了退回，也是为了换的时候两个版本能同时用一张表。

</details>

## 第十一步：出了错，去哪看

在自己电脑上，程序出错，报错就打在眼前的终端里。搬到服务器上，它照样打，只是打在那台机器上。访问者只看到一个 500，你什么也看不到。

程序打出来的这些字，叫**日志**。托管平台会替你收着，在它的网页上能翻到。刚才 v3 的那个错，两边看到的是：

```
访问者的浏览器：500
服务器的日志：  TypeError: Cannot read properties of undefined (reading 'trim')
```

日志里那句话的意思是：想对一个不存在的东西做 `trim`。再往下一行会写着是哪个文件的第几行。

看到什么现象，先去哪看：

| 看到的 | 多半是 | 先看 |
| --- | --- | --- |
| 连不上，等都没等 | 没有程序在听这个地址和端口 | 启动日志里写着听在哪 |
| 502 | 转发器在，它后面的程序不在 | 启动日志的最后几行 |
| 500 | 程序在，处理这个请求时出错 | 那个时刻的日志 |
| 改了没变化 | 流水线停在了某一步 | 流水线的页面 |

（502 是「我前面这一层没事，后面的程序没给我一个像样的回答」。）

写日志时留意一点：密钥和访问者的隐私不要打进去。能看日志的人，往往比能看密钥的人多。

## 真实的平台上，这些叫什么

名字不同，做的还是上面这几件事（2026 年 12 月查的官方文档）：

- **流水线**：GitHub 自带的叫 Actions，清单写在仓库的 `.github/workflows/` 里。Cloudflare、Vercel、Render 这类平台，连上仓库就自带一条。它们跑的是你填的构建命令，测试要自己加进去，比如填 `npm test && npm run build`。
- **环境变量**：GitHub、Cloudflare 把要保密的叫 Secrets，Vercel、Render 叫 Environment Variables。
- **健康检查**：Render 叫 Health Checks，你填一个地址，比如 `/health`；Kubernetes 叫 readiness probe。新的一份 15 min 内没有好，Render 就取消这次发布，流量继续给旧的。
- **退回**：Cloudflare Pages 叫 Rollback，Vercel 叫 Instant Rollback，Kubernetes 是一条命令 `kubectl rollout undo`，默认留着最近 10 个旧版本。它们换回的都是程序，数据库都要自己负责。

你正在看的这个课程网站，走的也是这条路：每次往 main 推送，Cloudflare 取走代码、构建、换上新的一版。

### 发给别人之前，问这六句

让 AI 替你部署时，也可以把这六句原样问它：

1. 程序听的是 `127.0.0.1` 还是 `0.0.0.0`？请求是谁转给它的？
2. 在送给浏览器的文件里搜一遍，搜得到密钥吗？
3. 线上需要的环境变量，都填了吗？缺了会怎样？
4. 测试没过，发布会停下来吗？
5. 新版本起不来，旧版本还在接请求吗？
6. 怎么退回上一版？这一版动过数据库的表吗？

## 实验里讲了什么

1. **谁能打开。** 选程序在哪、听哪个地址，再替三个人各输一个地址，看请求走到哪一步断掉。
2. **构建前后。** 页内真的合并、去空白、压缩、算指纹。改代码，看字节数和文件名怎么变。
3. **找密钥。** 同一个功能四种写法，构建之后在送出去的文件里搜，再看浏览器发出去的那条请求。
4. **发布流水线。** 弄坏测试、构建或环境变量，推送，看停在哪一步、线上是哪个版本；再关掉「出错就停」试试。
5. **换版本时丢几个请求。** 调请求数、启动时间、份数、健康检查，一个一个请求地模拟。
6. **退回上一版。** 发到 v3 再退回 v2，看代码、网页和数据各回到了什么样子。

## 和前后两讲的关系

上一讲讲 Cloudflare：站在网站前面的一层，能替你做什么。这一讲讲网站本身怎么从你的电脑走到线上，平台换成谁都成立。更早的几讲在这里都用上了：内网地址和 NAT、端口、环境变量和退出码、哈希指纹、状态码。

下一讲讲 AI 写代码的工具。它改完代码、你点头推送，后面就是这一讲的流水线。所以那一讲会反复强调两件事：动手之前先存档，推送之前先看清改了什么。

## 延伸阅读

- [Packaging and Shipping Code](https://missing.csail.mit.edu/2026/shipping-code/)：MIT「计算机教育中缺失的一课」2026 年版里的一讲，讲怎么把代码交到别人的机器上
- [The Twelve-Factor App：Config](https://12factor.net/config)：为什么配置要放在环境变量里。它给的检验办法很好用：这份代码现在公开，会不会泄露任何密钥
- [GitGuardian：The State of Secrets Sprawl 2026](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2026/)：2025 年公开的 GitHub 提交里新增了多少条密钥，都漏在哪里
- [Vite：环境变量与模式](https://vite.dev/guide/env-and-mode.html)：`VITE_` 开头的变量会写进网页
- [Render：Web Services](https://render.com/docs/web-services)、[Deploys](https://render.com/docs/deploys)：监听 `0.0.0.0`、不中断发布的完整顺序
- [Kubernetes：Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)、[Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/)：滚动更新、退回和三种探测
- 美国证监会对 Knight Capital 的[处罚文件](https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf)和[新闻稿](https://www.sec.gov/newsroom/press-releases/2013-222)：第 15、16 段写了漏掉的那台服务器
- `localhost` 和 `127.0.0.1` 的约定：[RFC 6761](https://www.rfc-editor.org/rfc/rfc6761)、[RFC 1122](https://www.rfc-editor.org/rfc/rfc1122)
