---
title: "HTTP、API 与 JSON：两个程序隔着网络，是怎么把一件事说清楚的"
description: "用一个留言小网站从头走到尾：取留言的 75 个字节、写留言的 146 个字节，一行一行拆开看；再看 JSON 怎么读、状态码说的是谁的错、哪些该重发、密钥放在哪，最后用同样的四部分读懂一次大模型调用。五个可交互实验。"
pubDate: 2026-12-28
tags: ["入门", "HTTP", "API", "JSON"]
lab: /labs/http-api-json/
series: ai-mastery
order: 2.6
---

<!-- 本文由 labs-src/http-api-json/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

**调用一个 API，就是按约定的格式写一段文字，发给另一台电脑上的程序，再读它回的一段文字。** 发过去的叫请求，回来的叫响应，写法的约定叫 HTTP。两段文字都分成四部分：第一行说要办什么（或者办得怎么样），接着几行说明，一个空行，最后是正文。正文通常写成 JSON，一种谁都能照着拆开的格式。

读完这一讲，打开任何一份接口文档，包括大模型的，你都知道哪个东西该填在哪个位置；出了错，也知道先看哪个数字、该改自己的还是该等一等。

## 从网络那一讲停下的地方接着讲

网络那一讲的最后一步是「电脑请求首页，服务器把网页发回来」。那里只算了时间，没有写出电脑到底**说了什么**。这一讲补上这一句。

所以下面都假定：地址查到了，握手也做完了。电脑和服务器之间有一条连接，这边往里写什么字节，那边就按同样的顺序收到什么字节。

贯穿的例子是一个很小的留言网站，域名还是用专门留给教材的 `example.com`。它的网页在背后用到两个地址：

| 要办的事 | 方法和路径 |
| --- | --- |
| 取留言 | `GET /api/messages` |
| 写一条留言 | `POST /api/post` |

像这样一个供程序来问的地址，常叫一个**接口**。`GET` 和 `POST` 是什么意思，马上就讲。网站刚开张，只有一条留言，是小陈写的「求拍摄地点」。小林打开网页，先看看有哪些留言，再写一条「照片拍得真好！」。我们就跟着这两件事走。

## 一问一答

<figure class="fig">
<svg viewBox="0 0 480 332" role="img" aria-label="客户端发出一条请求，服务器回一条响应，各是一段分成几部分的文字">
<rect x="6.0" y="8.0" width="88.0" height="300.0" rx="10" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="50.0" y="140.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">客户端</text><text x="50.0" y="164.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">小林</text><text x="50.0" y="182.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">打开的网页</text><rect x="386.0" y="8.0" width="88.0" height="300.0" rx="10" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="430.0" y="140.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">服务器</text><text x="430.0" y="164.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">管留言的</text><text x="430.0" y="182.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">程序</text><rect x="136.0" y="18.0" width="208.0" height="90.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="146.0" y="26.0" width="5.0" height="22.0" rx="2" style="fill:var(--accent)"/><text x="158.0" y="43.0" font-size="15" text-anchor="start" style="fill:var(--accent)">要办什么：取留言</text><rect x="146.0" y="52.0" width="5.0" height="22.0" rx="2" style="fill:var(--ok)"/><text x="158.0" y="69.0" font-size="15" text-anchor="start" style="fill:var(--ok)">几行说明</text><rect x="146.0" y="78.0" width="5.0" height="22.0" rx="2" style="fill:var(--line)"/><text x="158.0" y="95.0" font-size="15" text-anchor="start" style="fill:var(--muted)">空行</text><line x1="98.0" y1="126.0" x2="374.0" y2="126.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M382.0 126.0 L372.9 130.1 L372.9 121.9 z" style="fill:var(--fg)"/><text x="240.0" y="146.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">① 请求</text><rect x="136.0" y="168.0" width="208.0" height="116.0" rx="6" style="stroke:var(--line);stroke-width:1.4;fill:none"/><rect x="146.0" y="176.0" width="5.0" height="22.0" rx="2" style="fill:var(--accent)"/><text x="158.0" y="193.0" font-size="15" text-anchor="start" style="fill:var(--accent)">结果怎样：办成了</text><rect x="146.0" y="202.0" width="5.0" height="22.0" rx="2" style="fill:var(--ok)"/><text x="158.0" y="219.0" font-size="15" text-anchor="start" style="fill:var(--ok)">几行说明</text><rect x="146.0" y="228.0" width="5.0" height="22.0" rx="2" style="fill:var(--line)"/><text x="158.0" y="245.0" font-size="15" text-anchor="start" style="fill:var(--muted)">空行</text><rect x="146.0" y="254.0" width="5.0" height="22.0" rx="2" style="fill:var(--fg)"/><text x="158.0" y="271.0" font-size="15" text-anchor="start" style="fill:var(--fg)">正文：留言在这里</text><line x1="382.0" y1="302.0" x2="106.0" y2="302.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M98.0 302.0 L107.1 297.9 L107.1 306.1 z" style="fill:var(--fg)"/><text x="240.0" y="322.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">② 响应</text>
</svg>
<figcaption>图 1　一次来回。两段文字的结构一样，颜色整讲通用：蓝是第一行，绿是头，灰是空行，黑白的是正文。</figcaption>
</figure>

提问的一方叫**客户端**，这里是小林打开的网页；回答的一方叫**服务器**，这里是管留言的那个程序。规矩只有两条：

- 总是客户端先开口，服务器不会主动来找你。
- 一条请求，换一条响应。

能当客户端的不只是网页。手机 App、一段脚本、一个 Agent，只要能照格式往连接里写字，都可以问。

请求和响应该怎么写，有一份大家都遵守的约定，叫 **HTTP**。网址开头的 `https` 多出来的那个 s，表示先用网络那一讲的 TLS 加密再上路；两头解开之后，看到的还是下面这些文字。

## 请求的四部分

小林的网页要取留言，往连接里写的就是这样一段文字（真实的浏览器还会多带几行说明，比如自己是什么浏览器，结构不变，这里只留要讲的）：

```
GET /api/messages HTTP/1.1
Host: example.com
Accept: application/json

```

把它一行一行拆开：

<figure class="fig">
<svg viewBox="0 0 480 152" role="img" aria-label="取留言的请求逐行拆开，合计 75 字节">
<rect x="62.0" y="8.0" width="5.0" height="23.0" rx="2" style="fill:var(--accent)"/><text x="54.0" y="25.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">起始行</text><text x="76.0" y="24.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">GET /api/messages HTTP/1.1</text><text x="301.2" y="24.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="25.0" font-size="15" text-anchor="end" style="fill:var(--accent)">28 B</text><rect x="62.0" y="35.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="54.0" y="52.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">头</text><text x="76.0" y="51.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Host: example.com</text><text x="225.0" y="51.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="52.0" font-size="15" text-anchor="end" style="fill:var(--ok)">19 B</text><rect x="62.0" y="62.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="78.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Accept: application/json</text><text x="284.3" y="78.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--ok)">26 B</text><rect x="62.0" y="89.0" width="5.0" height="23.0" rx="2" style="fill:var(--line)"/><text x="54.0" y="106.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--muted)">空行</text><text x="76.0" y="105.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"></text><text x="81.0" y="105.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="106.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2 B</text><line x1="62.0" y1="120.0" x2="472.0" y2="120.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="76.0" y="141.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">合计</text><text x="472.0" y="141.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">75 B</text>
</svg>
<figcaption>图 2　取留言的整条请求。⏎ 是每行末尾看不见的两个字节。右边是每行的字节数，加起来 75 B。</figcaption>
</figure>

从上往下看：

1. **起始行**（蓝）。三个词，用空格隔开。`GET` 是**方法**，意思是「我要取一样东西」；`/api/messages` 是**路径**，说的是取哪一样；`HTTP/1.1` 是约定的版本。
2. **头**（绿，英文 header，请求里的也叫请求头）。每行一条说明，写法是 `名字: 值`。`Host` 说要找的是哪个网站，因为同一台服务器上可以放很多个网站，漏了这一行，服务器会直接拒绝；`Accept` 说「我想收到 JSON」。
3. **空行**（灰）。表示「头到此为止」。
4. **正文**（英文 body）。这条请求没有，因为光是取东西，不用附带内容。

每一行的末尾还有两个看不见的字节（回车和换行），用来表示「这一行写完了」，图里画成 ⏎。

现在数字节。英文字母、数字、标点、空格各占 1 个字节（1 B）。起始行有 26 个字符，加上行尾 2 个，是 28 B。`Host` 那行是 $17 + 2 = 19$ B，`Accept` 那行是 $24 + 2 = 26$ B，空行只有行尾的 2 B。合起来：

$$
28 + 19 + 26 + 2 = 75\ \text{B}
$$

网络那一讲算过，一个包最多装 1460 B 内容。这条请求一个包就装下了，还空着一大半。

<details class="pause"><summary>停一下：如果程序写请求时漏掉了最后那个空行，服务器会怎么样？</summary>

服务器不知道你打算写几行头，它是靠读到空行，才知道头写完了。没有空行，它就以为后面还有，一直等下一行。

而小林这边以为自己说完了，在等回答。两边互相等，谁也不动，看上去就是「卡住了」，直到有一方等得不耐烦、断开连接。

</details>

## 网址就是半条请求

平时上网没见过这段文字，是因为浏览器替你写了。你只给它一个网址，它把网址拆成五段，各有各的用处。这里把每一段都写全，并且在末尾加上「最多给我 1 条」：

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="把一个网址拆成协议、域名、端口、路径、参数，前三样决定怎么连过去，后两样抄进请求">
<text x="10.0" y="30" font-size="17" textLength="52.3" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">https</text><line x1="12.0" y1="40.0" x2="60.3" y2="40.0" style="stroke:var(--muted);stroke-width:2.5;fill:none"/><text x="36.1" y="60.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">协议</text><text x="62.3" y="30" font-size="17" textLength="31.4" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">://</text><text x="93.6" y="30" font-size="17" textLength="115.0" lengthAdjust="spacingAndGlyphs" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">example.com</text><line x1="95.6" y1="40.0" x2="206.6" y2="40.0" style="stroke:var(--ok);stroke-width:2.5;fill:none"/><text x="151.1" y="60.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">域名</text><text x="208.6" y="30" font-size="17" textLength="41.8" lengthAdjust="spacingAndGlyphs" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">:443</text><line x1="210.6" y1="40.0" x2="248.5" y2="40.0" style="stroke:var(--muted);stroke-width:2.5;fill:none"/><text x="229.5" y="60.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--muted)">端口</text><text x="250.5" y="30" font-size="17" textLength="135.9" lengthAdjust="spacingAndGlyphs" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">/api/messages</text><line x1="252.5" y1="40.0" x2="384.4" y2="40.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><text x="318.4" y="60.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">路径</text><text x="386.4" y="30" font-size="17" textLength="83.6" lengthAdjust="spacingAndGlyphs" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">?limit=1</text><line x1="388.4" y1="40.0" x2="468.0" y2="40.0" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><text x="428.2" y="60.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">参数</text><rect x="10.0" y="92.0" width="178.0" height="104.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="22.0" y="116.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">怎么连过去</text><text x="22.0" y="140.0" font-size="14" text-anchor="start" style="fill:var(--muted)">协议：要做 TLS 握手</text><text x="22.0" y="162.0" font-size="14" text-anchor="start" style="fill:var(--ok)">域名：去问 DNS</text><text x="22.0" y="184.0" font-size="14" text-anchor="start" style="fill:var(--muted)">端口：443 可以不写</text><rect x="204.0" y="92.0" width="268.0" height="104.0" rx="6" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="216.0" y="116.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">写进请求</text><text x="216.0" y="143.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">GET /api/messages?limit=1 …</text><text x="216.0" y="169.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Host: example.com</text><line x1="36.1" y1="68.0" x2="41.4" y2="82.5" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M44.1 90.0 L37.2 82.8 L44.8 80.0 z" style="fill:var(--muted)"/><line x1="137.1" y1="68.0" x2="146.0" y2="83.1" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><path d="M150.0 90.0 L141.9 84.2 L148.9 80.1 z" style="fill:var(--ok)"/><line x1="169.1" y1="68.0" x2="228.4" y2="87.5" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><path d="M236.0 90.0 L226.1 91.0 L228.6 83.3 z" style="fill:var(--ok)"/><line x1="318.4" y1="68.0" x2="326.3" y2="82.9" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><path d="M330.0 90.0 L322.1 83.8 L329.4 80.0 z" style="fill:var(--accent)"/><line x1="428.2" y1="68.0" x2="422.8" y2="82.5" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><path d="M420.0 90.0 L419.4 80.0 L427.0 82.9 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 3　一个网址拆成五段。灰和绿决定怎么连过去，蓝色两段原样抄进请求的第一行；绿色的域名用了两次。</figcaption>
</figure>

- **域名、端口、协议**决定怎么连过去，正好是网络那一讲的几步：拿域名去问 DNS，连上那台机器的 443 号端口，协议写着 `https`，就再做一次 TLS 握手。`https` 默认就是 443，所以平时不写。
- **路径和参数**原样抄进起始行。参数从问号开始，写成 `名字=值`，有好几个时用 `&` 隔开。
- 域名用了两次：除了问 DNS，还要抄进 `Host`。

网址里的汉字要多一道手续。起始行只能用一部分英文字符，所以汉字要先换成字节，每个字节写成一个 `%` 加两位**十六进制**（用 0–9 和 A–F 共 16 个符号记数，两位有 $16 \times 16 = 256$ 种写法，正好够一个字节的 256 种取值）。「小」是 3 个字节，写成 `%E5%B0%8F`；「小林」是 `%E5%B0%8F%E6%9E%97`。你复制网址时偶尔看到的那一长串百分号，就是这么来的。

## 响应也是四部分

服务器读完请求，找出留言，回这样一段：

```
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 44

[{"name":"小陈","body":"求拍摄地点"}]
```

<figure class="fig">
<svg viewBox="0 0 480 179" role="img" aria-label="服务器的响应逐行拆开，合计 115 字节">
<rect x="62.0" y="8.0" width="5.0" height="23.0" rx="2" style="fill:var(--accent)"/><text x="54.0" y="25.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">起始行</text><text x="76.0" y="24.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">HTTP/1.1 200 OK</text><text x="208.0" y="24.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="25.0" font-size="15" text-anchor="end" style="fill:var(--accent)">17 B</text><rect x="62.0" y="35.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="54.0" y="52.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">头</text><text x="76.0" y="51.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Content-Type: application/json</text><text x="335.1" y="51.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="52.0" font-size="15" text-anchor="end" style="fill:var(--ok)">32 B</text><rect x="62.0" y="62.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="78.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Content-Length: 44</text><text x="233.5" y="78.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--ok)">20 B</text><rect x="62.0" y="89.0" width="5.0" height="23.0" rx="2" style="fill:var(--line)"/><text x="54.0" y="106.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--muted)">空行</text><text x="76.0" y="105.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"></text><text x="81.0" y="105.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="106.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2 B</text><rect x="62.0" y="116.0" width="5.0" height="23.0" rx="2" style="fill:var(--fg)"/><text x="54.0" y="133.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">正文</text><text x="76.0" y="132.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">[{"name":"小陈","body":"求拍摄地点"}]</text><text x="472.0" y="133.0" font-size="15" text-anchor="end" style="fill:var(--fg)">44 B</text><line x1="62.0" y1="147.0" x2="472.0" y2="147.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="76.0" y="168.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">合计</text><text x="472.0" y="168.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">115 B</text>
</svg>
<figcaption>图 4　服务器的回答，还是同样四部分。第一行换成了状态码，正文 44 B 就是留言。</figcaption>
</figure>

和图 2 对着看，只有内容不同，结构一样：

1. **起始行**换成了版本加一个三位数，叫**状态码**。200 的意思是「办成了」，后面的 `OK` 是给人看的注释。
2. **头**。`Content-Type` 说正文是什么格式：`application/json` 是 JSON，网页会写 `text/html`，照片会写 `image/jpeg`。`Content-Length` 说正文有多少字节。
3. **空行**。
4. **正文**。留言就在这里。

真实的服务器还会多回几行头，比如当时的日期、服务器软件的名字，不影响这个结构。

正文那一行方括号、花括号、引号套在一起，就是 JSON。下一步把它读懂。

## JSON：两边都能拆开的写法

程序里的数据是有结构的：「一组留言，每条有名字和内容」。但连接里只能走一串字节，没有「一组」，也没有「名字那一栏」。所以要约定一种写法，这边把结构写成一串字符，那边再照原样拆回来。**JSON** 就是这样一种写法。

它只有六种值。网站后台看到的留言比网页上更全，小林那条（等一下才会写进去，先借来看）正好六种都用上了：

```json
{
  "id": 2,
  "name": "小林",
  "body": "照片拍得真好！",
  "approved": true,
  "photo": null,
  "replies": [
    {
      "name": "站长",
      "body": "谢谢！"
    }
  ]
}
```

| 种类 | 怎么写 | 上面哪一处 |
| --- | --- | --- |
| 字符串 | 用英文双引号括起来 | `"小林"` |
| 数字 | 直接写 | `2` |
| 真假 | `true` 或 `false` | `"approved": true`，审核通过了 |
| 空 | `null` | `"photo": null`，没有配照片 |
| 数组 | 方括号，里面用逗号隔开，有先后顺序 | `replies` 后面那一段 |
| 对象 | 花括号，里面是一对一对的 `"键": 值` | 整条留言 |

前四种就是单独一个值。后两种是**容器**，里面可以再放任何一种值，也包括容器自己，所以能一层套一层。画成树就清楚了：

<figure class="fig">
<svg viewBox="0 0 480 300" role="img" aria-label="一条完整留言的 JSON 画成树，六种值各在哪">
<text x="16.0" y="25.0" font-size="14" text-anchor="start" xml:space="preserve" font-weight="600" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{ }</text><text x="472.0" y="25.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">对象</text><line x1="21.0" y1="31.0" x2="21.0" y2="49.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="21.0" y1="49.0" x2="44.0" y2="49.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="54.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"id"</text><text x="94.4" y="54.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">2</text><text x="472.0" y="54.0" font-size="15" text-anchor="end" style="fill:var(--muted)">数字</text><line x1="21.0" y1="31.0" x2="21.0" y2="78.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="21.0" y1="78.0" x2="44.0" y2="78.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="83.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"name"</text><text x="111.6" y="83.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"小林"</text><text x="472.0" y="83.0" font-size="15" text-anchor="end" style="fill:var(--muted)">字符串</text><line x1="21.0" y1="31.0" x2="21.0" y2="107.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="21.0" y1="107.0" x2="44.0" y2="107.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="112.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"body"</text><text x="111.6" y="112.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"照片拍得真好！"</text><text x="472.0" y="112.0" font-size="15" text-anchor="end" style="fill:var(--muted)">字符串</text><line x1="21.0" y1="31.0" x2="21.0" y2="136.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="21.0" y1="136.0" x2="44.0" y2="136.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="141.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"approved"</text><text x="146.0" y="141.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">true</text><text x="472.0" y="141.0" font-size="15" text-anchor="end" style="fill:var(--muted)">真假</text><line x1="21.0" y1="31.0" x2="21.0" y2="165.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="21.0" y1="165.0" x2="44.0" y2="165.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="170.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"photo"</text><text x="120.2" y="170.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">null</text><text x="472.0" y="170.0" font-size="15" text-anchor="end" style="fill:var(--muted)">空</text><line x1="21.0" y1="31.0" x2="21.0" y2="194.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="21.0" y1="194.0" x2="44.0" y2="194.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="50.0" y="199.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"replies"</text><text x="137.4" y="199.0" font-size="14" text-anchor="start" xml:space="preserve" font-weight="600" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">[ ]</text><text x="472.0" y="199.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">数组</text><line x1="55.0" y1="205.0" x2="55.0" y2="223.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="55.0" y1="223.0" x2="78.0" y2="223.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="84.0" y="228.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 0 个</text><text x="136.0" y="228.0" font-size="14" text-anchor="start" xml:space="preserve" font-weight="600" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{ }</text><text x="472.0" y="228.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">对象</text><line x1="89.0" y1="234.0" x2="89.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="89.0" y1="252.0" x2="112.0" y2="252.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="118.0" y="257.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"name"</text><text x="179.6" y="257.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"站长"</text><text x="472.0" y="257.0" font-size="15" text-anchor="end" style="fill:var(--muted)">字符串</text><line x1="89.0" y1="234.0" x2="89.0" y2="281.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="89.0" y1="281.0" x2="112.0" y2="281.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="118.0" y="286.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"body"</text><text x="179.6" y="286.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"谢谢！"</text><text x="472.0" y="286.0" font-size="15" text-anchor="end" style="fill:var(--muted)">字符串</text>
</svg>
<figcaption>图 5　同一段 JSON 画成树。蓝色是键，右边一列是值的种类；只有对象和数组下面还能再长出东西。</figcaption>
</figure>

对象里的一对键和值，也常叫一个**字段**。

读 JSON 就是从外往里走：看到花括号，问「有哪些键」；看到方括号，问「有几个」。

要说「里面的某一个值」，通用的写法是用点接键名，用方括号接第几个，**从 0 数起**。站长这个名字在 `replies` 里的第 0 个对象的 `name` 下，写作 `replies[0].name`。接口文档里到处是这种写法。

<details class="pause"><summary>停一下：照这个写法，要取出「谢谢！」，该怎么写？</summary>

从外往里走三步：

1. 整条留言是一个对象，先找键 `replies`，得到一个数组。
2. 数组里只有一个元素，是第 0 个，写 `[0]`，得到一个对象。
3. 在这个对象里找键 `body`，得到「谢谢！」。

连起来是 `replies[0].body`。

</details>

### 一组对象就是一张表

取留言的响应里，正文是一个数组，里面每个元素是一个对象，键都一样。这种 JSON 和表格可以直接互换：

<figure class="fig">
<svg viewBox="0 0 480 166" role="img" aria-label="数组里的两个对象对应表格的两行，键对应列名">
<text x="8.0" y="30.0" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">[</text><text x="8.0" y="55.0" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">  {"name":"小林",</text><text x="8.0" y="80.0" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">   "body":"照片拍得真好！"},</text><text x="8.0" y="105.0" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">  {"name":"小陈",</text><text x="8.0" y="130.0" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">   "body":"求拍摄地点"}</text><text x="8.0" y="155.0" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">]</text><rect x="4.0" y="36.0" width="224.0" height="50.0" rx="6" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><rect x="4.0" y="87.0" width="224.0" height="50.0" rx="6" style="stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><text x="294.0" y="50.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">name</text><text x="356.0" y="50.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">body</text><line x1="286.0" y1="60.0" x2="472.0" y2="60.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="294.0" y="87.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小林</text><text x="356.0" y="87.0" font-size="15" text-anchor="start" style="fill:var(--fg)">照片拍得真好！</text><rect x="284.0" y="64.0" width="190.0" height="34.0" rx="6" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="294.0" y="125.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小陈</text><text x="356.0" y="125.0" font-size="15" text-anchor="start" style="fill:var(--fg)">求拍摄地点</text><rect x="284.0" y="102.0" width="190.0" height="34.0" rx="6" style="stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><line x1="236.0" y1="61.0" x2="272.5" y2="75.1" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M280.0 78.0 L270.0 78.5 L273.0 70.9 z" style="fill:var(--accent)"/><line x1="236.0" y1="112.0" x2="272.0" y2="115.3" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M280.0 116.0 L270.5 119.2 L271.3 111.1 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 6　左边数组里的一个对象，就是右边的一行；键就是列名。实线框对实线框，虚线框对虚线框。</figcaption>
</figure>

一个对象变成一行，键变成列名。反过来，把表格的每一行写成一个对象，也就得到了 JSON。

但 JSON 能写的比一张表多。`replies` 这个键的值是一个数组，要放进表格，就得在一个格子里再塞一张小表。数据库那一讲会讲怎么把它拆成两张表。

### JSON 一个字符都不能错

程序把 JSON 文字拆回数据，叫**解析**。它从第一个字符往后一个一个读，读到不合规矩的地方就停下来报错，不会猜你的意思。常见的错误都很小（第几个字符，这里从 1 数起）：

| 写成了 | 断在哪，为什么 |
| --- | --- |
| `{'name':"小林"}` | 第 2 个：键要用英文双引号，单引号不行 |
| `{“name”:"小林"}` | 第 2 个：“ 和 ” 是中文引号，JSON 不认 |
| `{"name":"小林",}` | 第 14 个：逗号后面还得有一对，最后一对后面不能留逗号 |
| `{"name":"小林" "body":"好"}` | 第 14 个：两对之间漏了逗号 |
| `{"body":"他说"好"了"}` | 第 13 个：字符串在「说」后面的双引号就结束了，后面多出一个「好」 |
| `{"name":"小林","body":"照` | 末尾：还没收尾，内容就没了（长度写错、网络断开） |
| `<!doctype html>` | 第 1 个：根本不是 JSON，是一张网页 |

看到解析报错，先找它说的那个位置，再往前看一两个字符，毛病多半就在那里（不同语言报的位置有时差一格，因为有的从 0 数起）。

最后一行很常见，也最容易误会。报错说「第 1 个字符就不对」，不是 JSON 写坏了，是对面根本没回 JSON，而是回了一张网页，比如一张写着「页面不存在」的错误页。这时该查的是网址和状态码。

第五行那句话要写对，得在里面的双引号前加一个反斜杠：`{"body":"他说\"好\"了"}`。`\"` 的意思是「这是内容里的引号，字符串还没完」。以后你会见到一长串 `{\"city\":\"上海\"}` 这样的东西，那是一段 JSON 被当成字符串，装进了另一段 JSON 里。

## 写一条留言：带正文的请求

小林看完，写下「照片拍得真好！」，点了提交。网页发出第二条请求：

```
POST /api/post HTTP/1.1
Host: example.com
Content-Type: application/json
Content-Length: 48

{"name":"小林","body":"照片拍得真好！"}
```

<figure class="fig">
<svg viewBox="0 0 480 206" role="img" aria-label="写留言的请求逐行拆开，头部 98 字节加正文 48 字节">
<rect x="62.0" y="8.0" width="5.0" height="23.0" rx="2" style="fill:var(--accent)"/><text x="54.0" y="25.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">起始行</text><text x="76.0" y="24.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">POST /api/post HTTP/1.1</text><text x="275.8" y="24.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="25.0" font-size="15" text-anchor="end" style="fill:var(--accent)">25 B</text><rect x="62.0" y="35.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="54.0" y="52.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">头</text><text x="76.0" y="51.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Host: example.com</text><text x="225.0" y="51.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="52.0" font-size="15" text-anchor="end" style="fill:var(--ok)">19 B</text><rect x="62.0" y="62.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="78.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Content-Type: application/json</text><text x="335.1" y="78.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--ok)">32 B</text><rect x="62.0" y="89.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="105.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Content-Length: 48</text><text x="233.5" y="105.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="106.0" font-size="15" text-anchor="end" style="fill:var(--ok)">20 B</text><rect x="62.0" y="116.0" width="5.0" height="23.0" rx="2" style="fill:var(--line)"/><text x="54.0" y="133.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--muted)">空行</text><text x="76.0" y="132.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"></text><text x="81.0" y="132.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="133.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2 B</text><rect x="62.0" y="143.0" width="5.0" height="23.0" rx="2" style="fill:var(--fg)"/><text x="54.0" y="160.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">正文</text><text x="76.0" y="159.5" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{"name":"小林","body":"照片拍得真好！"}</text><text x="472.0" y="160.0" font-size="15" text-anchor="end" style="fill:var(--fg)">48 B</text><line x1="62.0" y1="174.0" x2="472.0" y2="174.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="76.0" y="195.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">合计</text><text x="472.0" y="195.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">98 + 48 = 146 B</text>
</svg>
<figcaption>图 7　写留言的整条请求。比图 2 多了正文，也多了两行说明正文的头。</figcaption>
</figure>

和图 2 比，变了三处：

- **方法**是 `POST`，意思是「我交给你一样东西，请你处理」。（最常见的就是 `GET` 和 `POST`，另外还有 `DELETE`，意思是删掉，等几种。）
- 多了两行头，都是在说明正文：`Content-Type` 说格式，`Content-Length` 说长度。
- 空行下面有了**正文**，就是留言。

空行以及它上面的部分是 98 B，正文 48 B，一共 $98 + 48 = 146$ B。服务器把留言存好，回答：

```
HTTP/1.1 201 Created
Content-Type: application/json
Content-Length: 8

{"id":2}
```

201 也是「办成了」，而且多说了一句：新建了一样东西。正文里是它的编号。这时再发一次图 2 那条请求，还是同样的 75 B，回来的正文就有两条了，新的在前（原文是一行，这里折成两行）：

```json
[{"name":"小林","body":"照片拍得真好！"},
 {"name":"小陈","body":"求拍摄地点"}]
```

### 长度为什么是 48，不是 30

数一数正文，`{"name":"小林","body":"照片拍得真好！"}` 一共 30 个字符。可是 `Content-Length` 写的是 48。因为连接里走的是**字节**，长度按字节数。

文字变成字节，网上通用的规则叫 UTF-8：英文字母、数字和英文标点占 1 个字节，常用汉字和全角标点占 3 个字节。这段正文里：

- 汉字和全角标点有「小林」2 个、「照片拍得真好！」7 个，共 9 个。
- 其余 $30 - 9 = 21$ 个是英文字母和英文标点。

$$
21 \times 1 + 9 \times 3 = 21 + 27 = 48\ \text{B}
$$

<figure class="fig">
<svg viewBox="0 0 480 166" role="img" aria-label="正文的 30 个字符占 48 个字节，每个汉字占三格，第 30 个字节落在「片」字中间">
<rect x="7.8" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="16.7" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{</text><rect x="27.2" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="36.1" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"</text><rect x="46.6" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="55.5" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">n</text><rect x="66.0" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="74.9" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">a</text><rect x="85.4" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="94.3" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">m</text><rect x="104.8" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="113.7" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">e</text><rect x="124.2" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="133.1" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"</text><rect x="143.6" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="152.5" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">:</text><rect x="163.0" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="171.9" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"</text><line x1="201.0" y1="53.0" x2="201.0" y2="62.0" style="stroke:var(--muted);stroke-width:1;fill:none"/><line x1="220.4" y1="53.0" x2="220.4" y2="62.0" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="182.4" y="28.0" width="56.6" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="210.7" y="50.5" font-size="17" text-anchor="middle" style="fill:var(--fg)">小</text><line x1="259.2" y1="53.0" x2="259.2" y2="62.0" style="stroke:var(--muted);stroke-width:1;fill:none"/><line x1="278.6" y1="53.0" x2="278.6" y2="62.0" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="240.6" y="28.0" width="56.6" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="268.9" y="50.5" font-size="17" text-anchor="middle" style="fill:var(--fg)">林</text><rect x="298.8" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="307.7" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"</text><rect x="318.2" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="327.1" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">,</text><rect x="337.6" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="346.5" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"</text><rect x="357.0" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="365.9" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">b</text><rect x="376.4" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="385.3" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">o</text><rect x="395.8" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="404.7" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">d</text><rect x="415.2" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="424.1" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">y</text><rect x="434.6" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="443.5" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"</text><rect x="454.0" y="28.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="462.9" y="50.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">:</text><rect x="7.8" y="98.0" width="17.8" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="16.7" y="120.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"</text><line x1="45.8" y1="123.0" x2="45.8" y2="132.0" style="stroke:var(--muted);stroke-width:1;fill:none"/><line x1="65.2" y1="123.0" x2="65.2" y2="132.0" style="stroke:var(--muted);stroke-width:1;fill:none"/><rect x="27.2" y="98.0" width="56.6" height="34.0" rx="3" style="stroke:var(--muted);stroke-width:1.3;fill:none"/><text x="55.5" y="120.5" font-size="17" text-anchor="middle" style="fill:var(--fg)">照</text><line x1="104.0" y1="123.0" x2="104.0" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><line x1="123.4" y1="123.0" x2="123.4" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><rect x="85.4" y="98.0" width="56.6" height="34.0" rx="3" style="stroke:var(--warn);stroke-width:1.3;fill:none"/><text x="113.7" y="120.5" font-size="17" text-anchor="middle" style="fill:var(--warn)">片</text><line x1="162.2" y1="123.0" x2="162.2" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><line x1="181.6" y1="123.0" x2="181.6" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><rect x="143.6" y="98.0" width="56.6" height="34.0" rx="3" style="stroke:var(--warn);stroke-width:1.3;fill:none"/><text x="171.9" y="120.5" font-size="17" text-anchor="middle" style="fill:var(--warn)">拍</text><line x1="220.4" y1="123.0" x2="220.4" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><line x1="239.8" y1="123.0" x2="239.8" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><rect x="201.8" y="98.0" width="56.6" height="34.0" rx="3" style="stroke:var(--warn);stroke-width:1.3;fill:none"/><text x="230.1" y="120.5" font-size="17" text-anchor="middle" style="fill:var(--warn)">得</text><line x1="278.6" y1="123.0" x2="278.6" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><line x1="298.0" y1="123.0" x2="298.0" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><rect x="260.0" y="98.0" width="56.6" height="34.0" rx="3" style="stroke:var(--warn);stroke-width:1.3;fill:none"/><text x="288.3" y="120.5" font-size="17" text-anchor="middle" style="fill:var(--warn)">真</text><line x1="336.8" y1="123.0" x2="336.8" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><line x1="356.2" y1="123.0" x2="356.2" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><rect x="318.2" y="98.0" width="56.6" height="34.0" rx="3" style="stroke:var(--warn);stroke-width:1.3;fill:none"/><text x="346.5" y="120.5" font-size="17" text-anchor="middle" style="fill:var(--warn)">好</text><line x1="395.0" y1="123.0" x2="395.0" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><line x1="414.4" y1="123.0" x2="414.4" y2="132.0" style="stroke:var(--warn);stroke-width:1;fill:none"/><rect x="376.4" y="98.0" width="56.6" height="34.0" rx="3" style="stroke:var(--warn);stroke-width:1.3;fill:none"/><text x="404.7" y="120.5" font-size="17" text-anchor="middle" style="fill:var(--warn)">！</text><rect x="434.6" y="98.0" width="17.8" height="34.0" rx="3" style="stroke:var(--warn);stroke-width:1.3;fill:none"/><text x="443.5" y="120.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"</text><rect x="454.0" y="98.0" width="17.8" height="34.0" rx="3" style="stroke:var(--warn);stroke-width:1.3;fill:none"/><text x="462.9" y="120.5" font-size="15" text-anchor="middle" xml:space="preserve" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">}</text><line x1="123.4" y1="86.0" x2="123.4" y2="144.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><text x="130.4" y="151.0" font-size="15" text-anchor="start" style="fill:var(--warn)">写成 30 就断在这里：「片」的第 2 个字节后面</text><text x="7.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 1 个字节</text><text x="472.6" y="20.0" font-size="14" text-anchor="end" style="fill:var(--muted)">24</text><text x="7.0" y="90.0" font-size="14" text-anchor="start" style="fill:var(--muted)">25</text><text x="472.6" y="90.0" font-size="14" text-anchor="end" style="fill:var(--muted)">48</text>
</svg>
<figcaption>图 8　一格是一个字节。英文符号占 1 格，汉字和全角标点占 3 格。橙线是第 30 个字节的后面，它把「片」切开了。</figcaption>
</figure>

### 写错会怎样

头写完了有空行作记号，这条请求的正文写完了却没有记号。服务器读它，靠的就是 `Content-Length`：数够那么多字节就收手。（事先不知道总长时，另有一种边做边发的写法：每一段前面写明这一段多长，最后用一个长度为 0 的段表示结束。）

所以 `Content-Length` 写错，后果很具体。

**写小了。** 假设程序把字符数 30 填了进去。服务器数满 30 个字节就停，看图 8 的橙线：前面收到 `{"name":"小林","body":"照`，再加上「片」的前 2 个字节。引号没有合上，花括号也没有，JSON 解析失败，服务器回 400，意思是「你这条请求我看不懂」。

麻烦还没完。剩下的 $48 - 30 = 18$ 个字节还在连接里。同一条连接上往往接着发下一条请求，服务器就把这 18 个字节当成了**下一条请求的开头**：

<figure class="fig">
<svg viewBox="0 0 480 182" role="img" aria-label="长度写成 30 之后，剩下的 18 个字节被当成下一条请求的开头">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">连接里依次到达的字节</text><rect x="9.0" y="32.0" width="203.8" height="26.0" rx="3" style="fill:var(--ok);opacity:0.18"/><rect x="9.0" y="32.0" width="203.8" height="26.0" rx="3" style="stroke:var(--ok);stroke-width:1.6;fill:none"/><text x="110.9" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">起始行、头、空行 98</text><rect x="214.8" y="32.0" width="61.0" height="26.0" rx="3" style="fill:var(--fg);opacity:0.18"/><rect x="214.8" y="32.0" width="61.0" height="26.0" rx="3" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="245.2" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">30</text><rect x="277.7" y="32.0" width="35.8" height="26.0" rx="3" style="fill:var(--warn);opacity:0.18"/><rect x="277.7" y="32.0" width="35.8" height="26.0" rx="3" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="295.6" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">18</text><rect x="315.5" y="32.0" width="155.5" height="26.0" rx="3" style="fill:var(--accent);opacity:0.18"/><rect x="315.5" y="32.0" width="155.5" height="26.0" rx="3" style="stroke:var(--accent);stroke-width:1.6;fill:none"/><text x="393.3" y="50.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">下一条请求 75</text><line x1="9.0" y1="70.0" x2="274.7" y2="70.0" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><line x1="9.0" y1="65.0" x2="9.0" y2="75.0" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><line x1="274.7" y1="65.0" x2="274.7" y2="75.0" style="stroke:var(--fg);stroke-width:1.6;fill:none"/><text x="142.4" y="90.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">服务器以为的第 1 条：128 B</text><line x1="278.7" y1="70.0" x2="471.0" y2="70.0" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><line x1="278.7" y1="65.0" x2="278.7" y2="75.0" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><line x1="471.0" y1="65.0" x2="471.0" y2="75.0" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="373.9" y="90.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">服务器以为的第 2 条</text><text x="8.0" y="126.0" font-size="15" text-anchor="start" style="fill:var(--muted)">它读到的「起始行」是</text><rect x="8.0" y="136.0" width="464.0" height="36.0" rx="6" style="stroke:var(--warn);stroke-width:1.6;fill:none"/><text x="18.0" y="159.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--warn);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">▯拍得真好！"}</text><text x="117.6" y="159.0" font-size="14" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">GET /api/messages HTTP/1.1</text>
</svg>
<figcaption>图 9　长度写小了，橙色的 18 B 没人认领，粘到了下一条请求前面。▯ 是「片」剩下的那一个字节。</figcaption>
</figure>

下一条明明写得很好，却跟着错了。把这两条请求交给 Python 自带的 HTTP 服务器实测，第二条得到的回答是「不支持 `…拍得真好！"}GET` 这种方法」；Node.js 自带的服务器则回一个 400，然后断开连接。

**写大了。** 假设写成 60。服务器收到 48 个字节，还差 $60 - 48 = 12$ 个，于是接着等。如果后面没有别的请求，它会一直等到超时。如果有，那条请求的前 12 个字节就会被当成正文收走：第一条的 JSON 后面多出一截，解析失败；第二条缺了开头，也读不懂。两条都坏了。

好在平时不用自己填这个数，浏览器和各种现成的工具都会替你数。出事的多半是手写的代码，用「字符串长度」当字节数。只有英文的时候两个数一样，怎么测都对，等第一个用户写了中文才坏。

<details class="pause"><summary>停一下：正文换成 <code>{"name":"Tom","body":"好！"}</code>，Content-Length 该写多少？</summary>

先数字符：一共 26 个。其中全角的是「好」和「！」，2 个，其余 $26 - 2 = 24$ 个是英文字母和英文标点。

$$
24 \times 1 + 2 \times 3 = 30
$$

该写 30。

</details>

## 状态码：一个三位数，说清是谁的问题

前面见过 200、201 和 400。状态码有几十个，先只看**第一位**：

| 第一位 | 意思 | 该谁动手 |
| --- | --- | --- |
| 2 | 办成了 | 没事 |
| 3 | 多半是东西搬到别处了，去那里拿 | 浏览器通常自动跟过去 |
| 4 | 你这条请求我不能办 | 你 |
| 5 | 请求没毛病，是我这边坏了 | 服务器的主人 |

写成 4xx、5xx，就是说「4 开头的那一类」「5 开头的那一类」。这两类的分别最有用。看到 4 开头，就查自己发了什么；看到 5 开头，对着自己的代码找半天也找不出毛病。

再看具体的数。一条写留言的请求进了服务器，要一道一道过检查：

<figure class="fig">
<svg viewBox="0 0 480 308" role="img" aria-label="一条请求在服务器里依次过六道检查，每道没过各回一个状态码">
<text x="8.0" y="22.0" font-size="14.5" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">POST /api/post</text><line x1="40.0" y1="30.0" x2="40.0" y2="286.0" style="stroke:var(--line);stroke-width:3;fill:none"/><rect x="31.0" y="52.0" width="18.0" height="8.0" rx="2" style="fill:var(--fg)"/><text x="60.0" y="61.0" font-size="15.5" text-anchor="start" style="fill:var(--fg)">读得懂吗？</text><line x1="214.0" y1="56.0" x2="242.0" y2="56.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M250.0 56.0 L240.9 60.1 L240.9 51.9 z" style="fill:var(--warn)"/><text x="258.0" y="61.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--warn)">400</text><text x="296.0" y="61.0" font-size="14" text-anchor="start" style="fill:var(--muted)">看不懂</text><rect x="31.0" y="92.0" width="18.0" height="8.0" rx="2" style="fill:var(--fg)"/><text x="60.0" y="101.0" font-size="15.5" text-anchor="start" style="fill:var(--fg)">有这个地址吗？</text><line x1="214.0" y1="96.0" x2="242.0" y2="96.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M250.0 96.0 L240.9 100.1 L240.9 91.9 z" style="fill:var(--warn)"/><text x="258.0" y="101.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--warn)">404</text><text x="296.0" y="101.0" font-size="14" text-anchor="start" style="fill:var(--muted)">没有这个地址</text><rect x="31.0" y="132.0" width="18.0" height="8.0" rx="2" style="fill:var(--fg)"/><text x="60.0" y="141.0" font-size="15.5" text-anchor="start" style="fill:var(--fg)">你是谁？</text><line x1="214.0" y1="136.0" x2="242.0" y2="136.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M250.0 136.0 L240.9 140.1 L240.9 131.9 z" style="fill:var(--warn)"/><text x="258.0" y="141.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--warn)">401</text><text x="296.0" y="141.0" font-size="14" text-anchor="start" style="fill:var(--muted)">没证明身份</text><rect x="31.0" y="172.0" width="18.0" height="8.0" rx="2" style="fill:var(--fg)"/><text x="60.0" y="181.0" font-size="15.5" text-anchor="start" style="fill:var(--fg)">你能办这件事吗？</text><line x1="214.0" y1="176.0" x2="242.0" y2="176.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M250.0 176.0 L240.9 180.1 L240.9 171.9 z" style="fill:var(--warn)"/><text x="258.0" y="181.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--warn)">403</text><text x="296.0" y="181.0" font-size="14" text-anchor="start" style="fill:var(--muted)">身份对，但不允许</text><rect x="31.0" y="212.0" width="18.0" height="8.0" rx="2" style="fill:var(--fg)"/><text x="60.0" y="221.0" font-size="15.5" text-anchor="start" style="fill:var(--fg)">是不是来得太快？</text><line x1="214.0" y1="216.0" x2="242.0" y2="216.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M250.0 216.0 L240.9 220.1 L240.9 211.9 z" style="fill:var(--warn)"/><text x="258.0" y="221.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--warn)">429</text><text x="296.0" y="221.0" font-size="14" text-anchor="start" style="fill:var(--muted)">慢一点</text><rect x="31.0" y="252.0" width="18.0" height="8.0" rx="2" style="fill:var(--fg)"/><text x="60.0" y="261.0" font-size="15.5" text-anchor="start" style="fill:var(--fg)">我自己没出错吧？</text><line x1="214.0" y1="256.0" x2="242.0" y2="256.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><path d="M250.0 256.0 L240.9 260.1 L240.9 251.9 z" style="fill:var(--warn)"/><text x="258.0" y="261.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--warn)">500</text><text x="296.0" y="261.0" font-size="14" text-anchor="start" style="fill:var(--muted)">我这边坏了</text><line x1="40.0" y1="280.0" x2="40.0" y2="288.0" style="stroke:var(--accent);stroke-width:3;fill:none"/><path d="M40.0 296.0 L35.9 286.9 L44.1 286.9 z" style="fill:var(--accent)"/><text x="60.0" y="294.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">办成了：201</text><line x1="424.0" y1="46.0" x2="424.0" y2="232.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="432.0" y="136.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">4xx</text><text x="432.0" y="156.0" font-size="15" text-anchor="start" style="fill:var(--warn)">你改</text><line x1="424.0" y1="244.0" x2="424.0" y2="272.0" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="432.0" y="254.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">5xx</text><text x="432.0" y="273.0" font-size="15" text-anchor="start" style="fill:var(--warn)">我改</text>
</svg>
<figcaption>图 10　一条请求进了门，一道一道往下过，卡在哪一道就回哪个数（先后顺序是示意，各家服务器不完全一样）。</figcaption>
</figure>

放到留言网站上，每一个都有对应的事：

- **400**：JSON 少了后半截，就是刚才长度写错的那条。
- **404**：把 `/api/post` 写成了 `/api/posts`，没有这个地址。（地址对、方法不对，是 405。）
- **401**：删除留言的接口只给管理员用，而你没有带上能证明身份的东西（下面讲密钥时会看到它长什么样）。
- **403**：你证明了自己是普通成员，但普通成员不能删别人的留言。
- **429**：同一个 IP 在 10 s 里发来第 11 条留言，超过了网站定的上限。这种做法叫**限流**。
- **500**：存留言的那段代码有 bug，运行到一半崩了。

401 和 403 常被弄混。401 是「我还不知道你是谁」，403 是「我知道你是谁，答案是不行」。

还有两个 5 开头的也常见：**503** 是太忙或正在重启，过一会儿再来；**504** 是你问的那台服务器要再去问别的服务器，那边一直没回音。

不是每个服务器都守规矩，有的出了错也回 200，只在正文里写一句 `"error"`。所以先看状态码，再读正文。

## 谁该重试

出错之后，很多人的第一反应是再试一次。有没有用，问自己一句话就知道：**同一条请求，一个字不改再发一遍，结果会变吗？**

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="四条请求在 0、4、8、12 秒原样重发的结果">
<text x="176.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0 s</text><line x1="176.0" y1="28.0" x2="176.0" y2="212.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="263.3" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">4 s</text><line x1="263.3" y1="28.0" x2="263.3" y2="212.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="350.7" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">8 s</text><line x1="350.7" y1="28.0" x2="350.7" y2="212.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="438.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">12 s</text><line x1="438.0" y1="28.0" x2="438.0" y2="212.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="8.0" y="57.0" font-size="15" text-anchor="start" style="fill:var(--fg)">JSON 少了半截</text><rect x="154.0" y="38.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="176.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">400</text><rect x="241.3" y="38.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="263.3" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">400</text><rect x="328.7" y="38.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="350.7" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">400</text><rect x="416.0" y="38.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="438.0" y="57.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">400</text><text x="8.0" y="103.0" font-size="15" text-anchor="start" style="fill:var(--fg)">服务器代码有 bug</text><rect x="154.0" y="84.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="176.0" y="103.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">500</text><rect x="241.3" y="84.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="263.3" y="103.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">500</text><rect x="328.7" y="84.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="350.7" y="103.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">500</text><rect x="416.0" y="84.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="438.0" y="103.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">500</text><text x="8.0" y="149.0" font-size="15" text-anchor="start" style="fill:var(--fg)">来得太快</text><rect x="154.0" y="130.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="176.0" y="149.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">429</text><rect x="241.3" y="130.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="263.3" y="149.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">429</text><rect x="328.7" y="130.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="350.7" y="149.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">429</text><rect x="416.0" y="130.0" width="44.0" height="28.0" rx="5" style="fill:var(--accent)"/><text x="438.0" y="149.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">201</text><text x="8.0" y="195.0" font-size="15" text-anchor="start" style="fill:var(--fg)">服务器在重启</text><rect x="154.0" y="176.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="176.0" y="195.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">503</text><rect x="241.3" y="176.0" width="44" height="28" rx="5" style="fill:var(--bg);stroke:var(--warn);stroke-width:1.5"/><text x="263.3" y="195.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">503</text><rect x="328.7" y="176.0" width="44.0" height="28.0" rx="5" style="fill:var(--accent)"/><text x="350.7" y="195.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">200</text><rect x="416.0" y="176.0" width="44.0" height="28.0" rx="5" style="fill:var(--accent)"/><text x="438.0" y="195.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">200</text>
</svg>
<figcaption>图 11　同一条请求原样发四次。上两行怎么发都一样；下两行等一等就好了（示意：限流 10 s 后解除，重启用了 5 s）。</figcaption>
</figure>

- **400、401、403、404：不会变。** 服务器是照着请求的内容判断的，内容没变，判断就不会变。要先改对了再发。
- **429、503：会变。** 请求本身没毛病，变的是时间：上限过一会儿就解除，重启过一会儿就好。响应里常带一行头 `Retry-After: 10`，意思是「请等 10 s 再来」，照着等就行。
- **500：说不准。** 图里是代码有 bug，不修好就一直是 500。但也可能只是一次偶然的故障，所以 `GET` 这类只是取东西的请求，再试一两次是值得的，还不行就别试了。`POST` 要更小心，下面专门讲。

连着失败时每次等多久、什么时候彻底放弃，网关那一讲会算。

<details class="pause"><summary>停一下：小林的程序收到 400，写了个循环，每 1 s 原样重发一次，直到成功。会发生什么？</summary>

永远不会成功。每次发的都是那条少了半截的 JSON，服务器每次都读不懂。

还可能更糟：发得太密，触发了限流，后面回来的就变成 429。这时候再去看，会以为问题是「发太快」，真正的毛病反而被盖住了。

所以收到 4 开头的，正确的做法是停下来，把服务器的错误说明打印出来看。例外是 429，还有两个少见的：408（服务器等你把请求发完，等超时了）和 409（和别的操作撞上了），它们也可能过一会儿再发就好。

</details>

### 重发之前，想一想会不会办两次

最难判断的一种情况连状态码都没有：等了很久，什么回答都没等到。能不能再发一次？

先看是什么请求。取留言是 `GET`，取一次和取十次，网站上的留言都一样，放心重发。写留言是 `POST`，就要小心了：

<figure class="fig">
<svg viewBox="0 0 480 296" role="img" aria-label="写留言的响应丢了，重发一次，服务器存了两条">
<text x="70.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">小林的程序</text><text x="300.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">服务器</text><text x="424.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">小林的留言</text><line x1="70.0" y1="30.0" x2="70.0" y2="292.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="300.0" y1="30.0" x2="300.0" y2="292.0" style="stroke:var(--line);stroke-width:2;fill:none"/><line x1="74.0" y1="48.0" x2="288.1" y2="75.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M296.0 76.0 L286.4 78.9 L287.5 70.8 z" style="fill:var(--fg)"/><text x="185.0" y="50.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">写留言</text><text x="424.0" y="82.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">1 条</text><line x1="296.0" y1="92.0" x2="190.0" y2="105.5" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><line x1="177.0" y1="99.5" x2="191.0" y2="113.5" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><line x1="177.0" y1="113.5" x2="191.0" y2="99.5" style="stroke:var(--warn);stroke-width:2.8;fill:none"/><text x="238.0" y="126.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">201 丢在路上</text><line x1="56.0" y1="48.0" x2="56.0" y2="176.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><text x="48.0" y="104.0" font-size="14" text-anchor="end" style="fill:var(--warn)">一直</text><text x="48.0" y="122.0" font-size="14" text-anchor="end" style="fill:var(--warn)">没回音</text><line x1="74.0" y1="184.0" x2="288.1" y2="211.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M296.0 212.0 L286.4 214.9 L287.5 206.8 z" style="fill:var(--fg)"/><text x="185.0" y="186.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">原样再发一次</text><text x="424.0" y="218.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">2 条</text><line x1="296.0" y1="230.0" x2="81.9" y2="257.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M74.0 258.0 L82.5 252.8 L83.6 260.9 z" style="fill:var(--accent)"/><text x="185.0" y="268.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">201</text><text x="424.0" y="238.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">一模一样</text>
</svg>
<figcaption>图 12　从上往下是时间。第一次其实办成了，只是回答丢在路上；原样再发，就多出一条。</figcaption>
</figure>

第一条其实办成了，只是那句「201」在路上丢了。小林这边分不清「没办」和「办了但没告诉我」，再发一次，网站上就有了两条一模一样的留言。如果这条请求是付款，就是付了两次。

**没收到回答，不等于没办成。** 收到 500 或 504 也一样：可能是存好了留言之后才崩的，也可能是后面那台办完了，回音却没赶上。所以 HTTP 的规范写着：像 `POST` 这样重复会有后果的请求，客户端不该自动重发，除非有办法知道重复没关系，或者确认上一次没办成。具体有两种办法：先取一次留言，看看那条在不在；或者每次操作带一个独有的编号，服务器看到同一个编号就只办一次。后一种在讲 Agent 跑到一半断电的那一讲里细说。

把这一节收成一张表：

| 收到 | 原样再发 | 该做什么 |
| --- | --- | --- |
| 400、401、403、404 | 没用 | 改请求 |
| 429、503 | 等一等就有用 | 按 `Retry-After` 等，再发 |
| 500、504 | 说不准 | `GET` 试一两次，还不行就报给对方；`POST` 先查有没有办成 |
| 没有回答 | `GET` 可以，`POST` 可能办两次 | 先查有没有办成 |

## API：把约定写成一页纸

到这里，留言网站的接口我们都用过了。如果想让别人写的程序也能来留言，把约定写下来给他就行：

> **写一条留言**
>
> `POST https://example.com/api/post`
>
> 头：`Content-Type: application/json`
>
> 正文：`name`，字符串，必填，留言人的名字；`body`，字符串，必填，留言内容
>
> 成功：`201`，正文是 `{"id": 编号}`
>
> 失败：`400`，正文不是合法的 JSON，或者缺了字段；`429`，10 s 内超过 10 条

两个程序之间的这份约定，就叫 **API**（应用程序接口）；把它写下来的这一页纸，叫接口文档。它只说怎么问、会怎么答，不说服务器那边用什么语言写、数据存在哪。好处是两边可以各改各的：Cloudflare 那一讲会把这个网站的服务器整个换掉，网页上的代码一个字都不用动。

读任何一份接口文档，找的都是这五样：方法和路径，要带哪些头，正文有哪些字段，成功回什么，失败回什么。

### 同一条请求的三种写法

文档里很少直接给图 7 那样的原文，多半给一条 `curl` 命令。`curl` 是一个小工具，多数电脑自带，专门替你发 HTTP 请求（网络那一讲查「断在哪一步」时用过它）：

```bash
curl https://example.com/api/post \
  -H 'Content-Type: application/json' \
  -d '{"name":"小林","body":"照片拍得真好！"}'
```

网页里的代码则用浏览器自带的 `fetch`：

```js
fetch('https://example.com/api/post', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    name: '小林',
    body: '照片拍得真好！',
  }),
})
```

这段代码里有两个 `body`，不是一回事：外面那个是 HTTP 的正文，里面那个是留言网站自己起的键名，装的是留言内容。

两种写法和图 7 一一对得上：

| 四部分 | `curl` | `fetch` |
| --- | --- | --- |
| 方法 | 有 `-d` 就是 POST | `method` |
| 路径、Host | 网址 | 网址 |
| 头 | `-H` | `headers` |
| 正文 | `-d` | `body` |
| 长度 | 自动数 | 自动数 |

把 `curl` 真正发出的字节截下来看，就是图 7 的内容，`Content-Length` 它自己填了 48，另外还加了两行头，介绍自己是 `curl`、什么格式都收。

`JSON.stringify` 做的事是把程序里的数据写成一串 JSON 文字；反过来，把收到的文字拆回数据，叫 `JSON.parse`。

## 密钥放在哪

删留言不能谁都行，有的接口每用一次还要花钱，大模型就是。服务器怎么认人？最常见的办法是发给你一串很长的随机字符，叫 **API 密钥**（API key），以后每条请求都带上。它放在头里：

```
Authorization: Bearer sk-demo-1234
```

`Bearer` 是「持有人」。意思很直白：**谁拿着这串字符，谁就是你。** 服务器认密钥，不认人。（真的密钥要长得多，这里是编的。）没带或者带错，得到的就是 401。

所以要紧的是别让它落到别人手里。有两个地方不能放。

**不放在网址里。** 比如 `?key=sk-demo-1234`。`https` 在路上会把整条请求都加密，路径也不例外，所以问题不在路上，在两头：网址会留在浏览器的历史记录里，写进服务器的日志里，还会被你随手复制给别人。HTTP 规范说得很清楚，网址是用来分享的，不是用来保密的。

**不放在网页的代码里。** 网页的代码要先送到访问者的电脑上才能运行，送到了，他就看得见：

<figure class="fig">
<svg viewBox="0 0 480 258" role="img" aria-label="密钥写在网页里人人看得见，放在自己的服务器上再转发就看不见">
<text x="8.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">密钥写在网页里</text><rect x="8.0" y="32.0" width="146.0" height="56.0" rx="8" style="stroke:var(--warn);stroke-width:1.7;fill:none"/><text x="81.0" y="55.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">访问者的浏览器</text><text x="81.0" y="76.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">网页代码 + 密钥</text><rect x="330.0" y="32.0" width="142.0" height="56.0" rx="8" style="stroke:var(--fg);stroke-width:1.7;fill:none"/><text x="401.0" y="55.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">收费的接口</text><text x="401.0" y="76.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">只认密钥，不认人</text><line x1="158.0" y1="60.0" x2="318.0" y2="60.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M326.0 60.0 L316.9 64.1 L316.9 55.9 z" style="fill:var(--fg)"/><text x="242.0" y="52.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">带着密钥</text><text x="8.0" y="112.0" font-size="15" text-anchor="start" style="fill:var(--warn)">按 F12 就能看到这条请求的头，密钥也在里面。</text><text x="8.0" y="158.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">密钥留在自己的服务器上</text><rect x="8.0" y="170.0" width="128.0" height="56.0" rx="8" style="stroke:var(--fg);stroke-width:1.7;fill:none"/><text x="72.0" y="193.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">访问者的浏览器</text><text x="72.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">只有网页代码</text><rect x="176.0" y="170.0" width="128.0" height="56.0" rx="8" style="stroke:var(--accent);stroke-width:1.7;fill:none"/><text x="240.0" y="193.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">你的服务器</text><text x="240.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">密钥在这里</text><rect x="344.0" y="170.0" width="128.0" height="56.0" rx="8" style="stroke:var(--fg);stroke-width:1.7;fill:none"/><text x="408.0" y="193.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">收费的接口</text><text x="408.0" y="214.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">只认密钥</text><line x1="140.0" y1="198.0" x2="164.0" y2="198.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M172.0 198.0 L162.9 202.1 L162.9 193.9 z" style="fill:var(--fg)"/><line x1="308.0" y1="198.0" x2="332.0" y2="198.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M340.0 198.0 L330.9 202.1 L330.9 193.9 z" style="fill:var(--fg)"/><text x="156.0" y="248.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">不带密钥</text><text x="324.0" y="248.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">带着密钥</text>
</svg>
<figcaption>图 13　上：密钥跟着网页发到了每个访问者手里。下：中间多一台自己的服务器，密钥只出现在它和收费接口之间。</figcaption>
</figure>

在浏览器里按 F12 打开开发者工具，「网络」一栏列着这个网页发出的每一条请求，点开就是头和正文。把密钥拆成几段、换个变量名都没有用，因为最后总要拼成完整的一行头发出去。

正确的做法在图 13 下半边：网页只和你自己的服务器说话，密钥留在服务器上，由它加上密钥再去问收费的接口。密钥在服务器上怎么存，部署那一讲会讲。

万一漏出去了，马上到发密钥的网站上把它作废，换一把新的。只把代码里那一行删掉不够，看到过的人已经抄走了。

## 服务器不记得你

图 2 那条请求里，有没有一个地方写着「我就是刚才那个人」？没有。HTTP 的规矩是：**每条请求都要能单独看懂**，服务器不能假设两条请求来自同一个人，哪怕走的是同一条连接。这叫**无状态**。

这样做的好处是，服务器重启了、换了另一台来接，都不影响回答：你是谁、要什么，请求里写着；留言存在数据库里，哪台都能去查。没有一样东西是只有上一台服务器才知道的。

那网站怎么知道你登录过？靠每次都带上一张号码牌。登录成功时，服务器在响应里加一行头 `Set-Cookie: id=…`，发给你一个编号；浏览器存下来，以后给这个网站的每条请求都自动加一行 `Cookie: id=…`。服务器拿编号去数据库里一查，才知道是你。数据库里的这份记录，就是「程序与进程」那一讲说的会话。记性在数据库里，不在连接里；请求里不带编号，你就又是陌生人了。

## 同样的四部分，发给大模型

现在换一个对面：不再是留言网站，是一个大模型。以 Anthropic 的接口为例，从它的文档里找那五样（2026 年 12 月查的）：

| 找什么 | 文档里写的 |
| --- | --- |
| 方法和路径 | `POST https://api.anthropic.com/v1/messages` |
| 头 | `Authorization` 放密钥，`anthropic-version` 写接口版本，`Content-Type` |
| 正文 | `model` 用哪个模型，`max_tokens` 最多写多长，`messages` 说了什么 |
| 成功 | `200`，正文是一段 JSON |
| 失败 | `401` 密钥不对，`429` 太快，`500` 他们那边坏了…… |

小林对它说：「我叫小林，我养了一只猫，叫年糕。」

<figure class="fig">
<svg viewBox="0 0 480 341" role="img" aria-label="调用一次大模型的请求逐行拆开，还是同样四部分">
<rect x="62.0" y="8.0" width="5.0" height="23.0" rx="2" style="fill:var(--accent)"/><text x="54.0" y="25.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">起始行</text><text x="76.0" y="24.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--accent);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">POST /v1/messages HTTP/1.1</text><text x="293.4" y="24.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="25.0" font-size="15" text-anchor="end" style="fill:var(--accent)">28 B</text><rect x="62.0" y="35.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="54.0" y="52.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--ok)">头</text><text x="76.0" y="51.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Host: api.anthropic.com</text><text x="268.9" y="51.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="52.0" font-size="15" text-anchor="end" style="fill:var(--ok)">25 B</text><rect x="62.0" y="62.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="78.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Authorization: Bearer sk-demo-1234</text><text x="358.7" y="78.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="79.0" font-size="15" text-anchor="end" style="fill:var(--ok)">36 B</text><rect x="62.0" y="89.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="105.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">anthropic-version: 2026-10-21</text><text x="317.9" y="105.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="106.0" font-size="15" text-anchor="end" style="fill:var(--ok)">31 B</text><rect x="62.0" y="116.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="132.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Content-Type: application/json</text><text x="326.0" y="132.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="133.0" font-size="15" text-anchor="end" style="fill:var(--ok)">32 B</text><rect x="62.0" y="143.0" width="5.0" height="23.0" rx="2" style="fill:var(--ok)"/><text x="76.0" y="159.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--ok);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">Content-Length: 136</text><text x="236.2" y="159.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="160.0" font-size="15" text-anchor="end" style="fill:var(--ok)">21 B</text><rect x="62.0" y="170.0" width="5.0" height="23.0" rx="2" style="fill:var(--line)"/><text x="54.0" y="187.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--muted)">空行</text><text x="76.0" y="186.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"></text><text x="81.0" y="186.5" font-size="12" text-anchor="start" xml:space="preserve" style="fill:var(--muted);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">⏎</text><text x="472.0" y="187.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2 B</text><rect x="62.0" y="197.0" width="5.0" height="23.0" rx="2" style="fill:var(--fg)"/><text x="54.0" y="214.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">正文</text><text x="76.0" y="213.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{"model":"claude-sonnet-5-5",</text><text x="472.0" y="214.0" font-size="15" text-anchor="end" style="fill:var(--fg)">136 B</text><rect x="62.0" y="224.0" width="5.0" height="23.0" rx="2" style="fill:var(--fg)"/><text x="76.0" y="240.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"max_tokens":100,</text><rect x="62.0" y="251.0" width="5.0" height="23.0" rx="2" style="fill:var(--fg)"/><text x="76.0" y="267.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"messages":[{"role":"user",</text><rect x="62.0" y="278.0" width="5.0" height="23.0" rx="2" style="fill:var(--fg)"/><text x="76.0" y="294.5" font-size="13.5" text-anchor="start" xml:space="preserve" style="fill:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">"content":"我叫小林，我养了一只猫，叫年糕。"}]}</text><line x1="62.0" y1="309.0" x2="472.0" y2="309.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="76.0" y="330.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">合计</text><text x="472.0" y="330.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">175 + 136 = 311 B</text>
</svg>
<figcaption>图 14　调用一次大模型，发出去的整条请求。颜色和图 7 一样，四部分一个不多。（正文实际是一行，这里折成四行。）</figcaption>
</figure>

没有任何新东西。`messages` 是一个数组，每个元素是一个对象，`role` 说这句话是谁说的（`user` 是你），`content` 是内容。回来的响应，正文是这样（只留主要的几项，编号和用量是示意）：

```json
{
  "id": "msg_01",
  "type": "message",
  "role": "assistant",
  "model": "claude-sonnet-5-5",
  "content": [
    {
      "type": "text",
      "text": "你好，小林！记住了，你的猫叫年糕。"
    }
  ],
  "stop_reason": "end_turn",
  "usage": {
    "input_tokens": 16,
    "output_tokens": 17
  }
}
```

照前面的读法，模型的回答在 `content[0].text`。`stop_reason` 说它为什么停笔，`end_turn` 是自己说完了。`usage` 是用量：读了多少 token，写了多少 token，按这个收费。token 是模型读写文字的单位，Token 那一讲专门讲。

`content` 是数组，因为里面可以不止一块。很多模型会先想一会儿再答，那时回答前面会多出一块，`type` 是 `thinking`。所以程序里要找 `type` 是 `text` 的那一块，不要认死第 0 个。

出错时也是同一套状态码。Anthropic 还自己加了一个 529，标准的清单里没有，不过看第一位是 5，就知道是对方那边的事；文档写的意思是「暂时过载」，等一等再发。（调用大模型用的也是 `POST`，但这样一条请求只是让它写一段回答，不会改动什么，重发顶多多付一次钱。所以收到 500，或者没等到回答，也可以再试一两次。）

别家的接口字段名不一样，四部分一样。OpenAI 的 Responses 接口，路径是 `/v1/responses`，密钥也放在 `Authorization: Bearer` 这一行，正文里装对话的字段叫 `input`。（Anthropic 文档的 `curl` 例子里，密钥常写在 `x-api-key` 这一行，那是较早的写法，现在还能用，两种选一种。）

### 第二句话：它怎么忘了我的猫

小林接着问：「我的猫叫什么？」如果只把这一句发过去，会怎样？

<figure class="fig">
<svg viewBox="0 0 480 294" role="img" aria-label="第二句话只发新问题时模型答不出，把历史一起发时答得出">
<text x="6.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">只发新问题</text><rect x="6.0" y="32.0" width="228.0" height="184.0" rx="10" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="18.0" y="54.0" font-size="14" text-anchor="start" style="fill:var(--muted)">messages　正文共 109 B</text><rect x="16.0" y="64.0" width="208.0" height="43.0" rx="7" style="stroke:var(--fg);stroke-width:1.3;fill:none"/><text x="26.0" y="81.0" font-size="13" text-anchor="start" style="fill:var(--muted)">user</text><text x="26.0" y="100.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">我的猫叫什么？</text><line x1="120.0" y1="220.0" x2="120.0" y2="236.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M120.0 244.0 L115.9 234.9 L124.1 234.9 z" style="fill:var(--warn)"/><text x="120.0" y="264.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--warn)">你还没有告诉过我，</text><text x="120.0" y="285.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--warn)">你的猫叫什么。</text><text x="246.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">历史一起发</text><rect x="246.0" y="32.0" width="228.0" height="184.0" rx="10" style="stroke:var(--line);stroke-width:1.4;fill:none"/><text x="258.0" y="54.0" font-size="14" text-anchor="start" style="fill:var(--muted)">messages　正文共 271 B</text><rect x="256.0" y="64.0" width="208.0" height="43.0" rx="7" style="stroke:var(--fg);stroke-width:1.3;fill:none"/><text x="266.0" y="81.0" font-size="13" text-anchor="start" style="fill:var(--muted)">user</text><text x="266.0" y="100.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">我叫小林，…叫年糕。</text><rect x="256.0" y="113.0" width="208.0" height="43.0" rx="7" style="stroke:var(--fg);stroke-width:1.3;fill:none"/><text x="266.0" y="130.0" font-size="13" text-anchor="start" style="fill:var(--muted)">assistant</text><text x="266.0" y="149.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">…你的猫叫年糕。</text><rect x="256.0" y="162.0" width="208.0" height="43.0" rx="7" style="stroke:var(--fg);stroke-width:1.3;fill:none"/><text x="266.0" y="179.0" font-size="13" text-anchor="start" style="fill:var(--muted)">user</text><text x="266.0" y="198.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">我的猫叫什么？</text><line x1="360.0" y1="220.0" x2="360.0" y2="236.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M360.0 244.0 L355.9 234.9 L364.1 234.9 z" style="fill:var(--accent)"/><text x="360.0" y="264.0" font-size="15.5" text-anchor="middle" font-weight="600" style="fill:var(--accent)">你的猫叫年糕。</text>
</svg>
<figcaption>图 15　同一个问题「我的猫叫什么？」。左边模型只看得到这一句；右边三条都看得到。</figcaption>
</figure>

左边：模型答不上来。两个原因叠在一起。第一，接口是无状态的，服务器不会把上一条请求找出来接上。第二，模型自己也不会因为聊过一次就记住你，它的参数在训练完之后就固定了。它能看到的，只有这一条请求里的 `messages`。

右边才是聊天软件真正的做法：把前面说过的话**整份再发一遍**，新问题接在最后。

```json
[
  {
    "role": "user",
    "content": "我叫小林，我养了一只猫，叫年糕。"
  },
  {
    "role": "assistant",
    "content": "你好，小林！记住了，你的猫叫年糕。"
  },
  {
    "role": "user",
    "content": "我的猫叫什么？"
  }
]
```

第二个元素的 `role` 是 `assistant`，就是模型上一次的回答，由你的程序存着，原样放回去。

代价是正文变长了。只发新问题是 109 B，带上历史是 271 B，多了 $271 - 109 = 162$ B，而新问题本身只有 21 B。聊得越久，每次要重发的越多。这笔账 Agent Loop 和上下文窗口两讲会仔细算。

有的接口可以替你存着历史，比如 OpenAI 的 `previous_response_id`：下一条请求只要写上一次回答的编号。省的是你重发的字节。前面的话模型照样要看到，那些 token 也照样计费。

<details class="pause"><summary>停一下：聊到第 3 句提问时，<code>messages</code> 里应该有几个元素？</summary>

前两轮，每轮一问一答，是 $2 \times 2 = 4$ 个。加上第 3 句提问，一共 5 个。

推广一下：第 $n$ 句提问时，前面有 $n-1$ 轮，每轮 2 个，再加上这一句，是 $2(n-1) + 1 = 2n - 2 + 1 = 2n - 1$ 个。代入 $n = 2$，得 $2 \times 2 - 1 = 3$，和图 15 右边一致。

</details>

## 新版本的 HTTP 变了什么

上面写的都是 HTTP/1.1，一行一行全是文字，最适合用来看懂。现在很多连接用的是更新的 HTTP/2 和 HTTP/3，它们把头压缩成更紧凑的二进制，还能让好几条请求在一条连接里同时走，每一小段都带着编号，写明属于哪一条、有多长，不会像图 9 那样粘在一起。

方法、路径、头、状态码、正文的意思都没有变，几个版本共用同一份规范。你在开发者工具里看到 `:method`、`:path` 这样带冒号的名字，就是起始行里的那几个词换了个写法；`:authority` 则顶替了 `Host`。

## 实验里讲了什么

1. **请求组装台**：改方法、网址、头和正文，看连接里真正走的每一个字节；发给页内的小服务器，它真的会解析、存留言、回响应。
2. **长度写错一格**：拖动 `Content-Length`，看服务器收到哪里、剩下的字节怎么连累下一条请求。
3. **一个字符一个字符读 JSON**：边读边长出图 5 那样的树；换上表里的几种错误，看断在哪里。
4. **状态码分诊**：十条响应，先判断是谁的问题、该不该原样重发，再真的重发几次看结果。
5. **和大模型说两句话**：拼出请求发给页内的假模型；关掉历史再问一次，看它忘了什么，再看正文一轮一轮变多长。

## 和前后两讲的关系

上一讲讲字节怎么送到对面：地址、路由、握手，花了多少 ms。这一讲讲送过去的字节写的是什么。排查问题时正好接着用：连不上、一直转圈，查上一讲那五步；连上了、对面回了一个状态码，就查这一讲。

下一讲讲命令行。这一讲里那条 `curl` 命令，有空格、有单引号、有反斜杠，电脑是怎么把它拆成一段一段、又是怎么找到 `curl` 这个程序的，下一讲从头讲。

再往后，数据库那一讲管留言存在哪，Cloudflare 那一讲会让这个留言网站变快；到了 Agent 篇，工具调用、MCP、流式输出，全都建在这一讲的请求和响应上。

## 延伸阅读

- HTTP 的规范：各版本共用的语义 [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110)（状态码在第 15 节，哪些请求可以重发在 9.2.2，网址里别放秘密在 17.9），HTTP/1.1 的写法 [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112)，HTTP/2 [RFC 9113](https://www.rfc-editor.org/rfc/rfc9113)；429 出自 [RFC 6585](https://www.rfc-editor.org/rfc/rfc6585)
- JSON：[RFC 8259](https://www.rfc-editor.org/rfc/rfc8259)；网址：[RFC 3986](https://www.rfc-editor.org/rfc/rfc3986)
- MDN 的 [HTTP 教程](https://developer.mozilla.org/zh-CN/docs/Web/HTTP)和[状态码列表](https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Reference/Status)
- Anthropic 的 [Messages API](https://platform.claude.com/docs/en/build-with-claude/working-with-messages) 与[错误码](https://platform.claude.com/docs/en/api/errors)；OpenAI 的[对话状态](https://developers.openai.com/api/docs/guides/conversation-state)
