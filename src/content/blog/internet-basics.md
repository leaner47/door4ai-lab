---
title: "我们是怎么连上互联网的：IP、DNS、路由与 DNS 污染"
description: "跟着一次访问走到底：在上海的一台电脑上，打开放在洛杉矶服务器上的网页。包怎么切、地址怎么查、路由器怎么改写和转发、握手要跑几趟，每一步都写出真实的输入、输出和耗时，最后加成 718 ms。再用同一套算法看 DNS 污染：为什么假答案总是先到，为什么换 8.8.8.8 没用。七个可交互实验。"
pubDate: 2026-10-15
updatedDate: 2026-12-28
tags: ["入门", "网络", "DNS", "路由", "IP"]
lab: /labs/internet-basics/
series: ai-mastery
order: 2.5
---

<!-- 本文由 labs-src/internet-basics/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

**网络只认 IP 地址，人只记域名；DNS 把域名翻译成 IP，路由器把数据一站一站送到那个 IP。** 打开一个网页，就是先问清地址，再隔着很远的距离来回跑几趟。你等待的时间，绝大部分花在这些来回上：距离决定跑一趟要多久，协议决定要跑几趟。

这一讲跟着**一次访问**走到底：在上海的一台电脑上，打开放在洛杉矶一台服务器上的网页 `https://blog.example.com`。每一步都写出真实的输入、输出和耗时，最后加起来，看从按下回车到网页到手一共要多少 ms。

## 先看一眼全程

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="一次访问经过的设备：电脑、路由器、上海、海底光缆、洛杉矶、服务器">
<line x1="83.0" y1="118.0" x2="98.0" y2="118.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><line x1="186.0" y1="118.0" x2="201.0" y2="118.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><polyline points="251.0,118.0 252.2,119.5 253.4,120.9 254.6,122.0 255.7,122.8 256.9,123.0 258.1,122.8 259.3,122.0 260.5,120.9 261.6,119.5 262.8,118.0 264.0,116.5 265.2,115.1 266.4,114.0 267.6,113.2 268.8,113.0 269.9,113.2 271.1,114.0 272.3,115.1 273.5,116.5 274.7,118.0 275.9,119.5 277.0,120.9 278.2,122.0 279.4,122.8 280.6,123.0 281.8,122.8 282.9,122.0 284.1,120.9 285.3,119.5 286.5,118.0 287.7,116.5 288.9,115.1 290.1,114.0 291.2,113.2 292.4,113.0 293.6,113.2 294.8,114.0 296.0,115.1 297.1,116.5 298.3,118.0 299.5,119.5 300.7,120.9 301.9,122.0 303.1,122.8 304.2,123.0 305.4,122.8 306.6,122.0 307.8,120.9 309.0,119.5 310.2,118.0 311.4,116.5 312.5,115.1 313.7,114.0 314.9,113.2 316.1,113.0 317.3,113.2 318.4,114.0 319.6,115.1 320.8,116.5 322.0,118.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><line x1="382.0" y1="118.0" x2="407.0" y2="118.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><rect x="5.0" y="100.0" width="78.0" height="36.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="44.0" y="124.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">你的电脑</text><text x="44.0" y="158.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">192.168.1.10</text><rect x="98.0" y="100.0" width="88.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="142.0" y="124.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">家用路由器</text><text x="142.0" y="158.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">203.0.113.7</text><rect x="201.0" y="100.0" width="50.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="226.0" y="124.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">上海</text><rect x="322.0" y="100.0" width="60.0" height="36.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="352.0" y="124.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">洛杉矶</text><rect x="407.0" y="100.0" width="62.0" height="36.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="438.0" y="124.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">服务器</text><text x="436.0" y="158.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">198.51.100.25</text><text x="289.0" y="104.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">海底光缆</text><text x="289.0" y="144.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10,435 km</text><rect x="166.0" y="12.0" width="120.0" height="34.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="226.0" y="34.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">DNS 解析器</text><text x="294.0" y="34.0" font-size="14" text-anchor="start" style="fill:var(--muted)">203.0.113.53</text><line x1="226.0" y1="46.0" x2="226.0" y2="100.0" style="stroke:var(--ok);stroke-width:2;stroke-dasharray:4 4;fill:none"/><text x="150.0" y="34.0" font-size="15" text-anchor="end" style="fill:var(--fg)">① 问地址</text><text x="142.0" y="86.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">② 换地址</text><text x="352.0" y="82.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">③ 一站一站转发</text><line x1="14.0" y1="190.0" x2="458.0" y2="190.0" style="stroke:var(--accent);stroke-width:2;fill:none"/><path d="M466.0 190.0 L456.9 194.1 L456.9 185.9 z" style="fill:var(--accent)"/><line x1="466.0" y1="198.0" x2="22.0" y2="198.0" style="stroke:var(--ok);stroke-width:2;fill:none"/><path d="M14.0 198.0 L23.1 193.9 L23.1 202.1 z" style="fill:var(--ok)"/><text x="240.0" y="220.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">④ 握手　⑤ 请求网页，网页回来</text>
</svg>
<figcaption>图 1　一次访问要经过的地方和要做的五件事。上面是设备，下面的灰字是它们的地址。</figcaption>
</figure>

从左往右看图 1，蓝线就是这次访问走的路。要做的事一共五件，后面一件一件讲：

1. **问地址。** 电脑只知道名字 `blog.example.com`，先问 DNS：它的 IP 地址是多少？
2. **换地址。** 数据出家门时，路由器把上面写的「家里的地址」换成一个外面认得的地址。
3. **转发。** 沿途的路由器接力，把数据送过太平洋。
4. **握手。** 电脑和服务器确认彼此听得到，再商量好怎么加密。
5. **请求网页。** 电脑说要哪个页面，服务器把网页发回来。

图里出现的地址，整讲一直用这几个：

| 谁 | 地址 | 在哪 |
| --- | --- | --- |
| 你的电脑 | <code style="white-space:nowrap">192.168.1.10</code> | 上海，你家里 |
| 家用路由器 | <code style="white-space:nowrap">203.0.113.7</code> | 上海，你家里 |
| DNS 解析器 | <code style="white-space:nowrap">203.0.113.53</code> | 上海，运营商机房 |
| `example.com` 的 DNS 服务器 | <code style="white-space:nowrap">198.51.100.53</code> | 洛杉矶 |
| 网页服务器 | <code style="white-space:nowrap">198.51.100.25</code> | 洛杉矶 |

`example.com` 是专门留给教材举例的域名，`203.0.113.` 和 `198.51.100.` 开头的地址也是专门留给文档举例的，所以不会撞上任何真实的网站。

地址是什么、为什么长这样，先不用管。第一个要弄清的问题更基本：线路上传的「数据」到底是什么样子？

## 数据要切成小块，叫「包」

线路上传的不是一整个网页，而是一个个小块，每块叫一个**包**（packet）。为什么要切？

- 线路是很多人共用的。切小之后，大家的包可以穿插着走，不会因为一个人传大文件，别人就得一直等。
- 包在路上可能丢。丢了一块，只要重发那一块，不用整个重来。

一个包最多多大？以太网（网线和家用路由器用的标准）规定是 1500 B。B 就是字节，一个英文字母占 1 B。

包里不能全装内容。每个包前面都要贴一张「运单」，写清从哪来、到哪去。运单由两部分组成：

- **IP 头**，20 B：写着发件和收件的地址。
- **TCP 头**，20 B：写着这一块的编号，用来排好顺序、发现丢失；还写着上一讲见过的「端口」。

剩下能装内容的是：

$$
1500 - 20 - 20 = 1460\ \text{B}
$$

我们要打开的网页很小，假设是 $12{,}000$ B。切成几个包？

$$
12{,}000 \div 1460 \approx 8.22
$$

先装满 8 个，用掉 $8 \times 1460 = 11{,}680$ B，还剩 $12{,}000 - 11{,}680 = 320$ B，再装一个。一共 **9 个包**。

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="一个 12000 字节的网页切成 9 个包，每个包前面有 IP 头和 TCP 头">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">网页 12,000 B</text><rect x="9.0" y="32.0" width="54.5" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:2.2"/><text x="36.2" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="65.5" y="32.0" width="54.5" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="92.7" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">2</text><rect x="121.9" y="32.0" width="54.5" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="149.1" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">3</text><rect x="178.4" y="32.0" width="54.5" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="205.6" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">4</text><rect x="234.8" y="32.0" width="54.5" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="262.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">5</text><rect x="291.3" y="32.0" width="54.5" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="318.5" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">6</text><rect x="347.7" y="32.0" width="54.5" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="374.9" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">7</text><rect x="404.2" y="32.0" width="54.5" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="431.4" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">8</text><rect x="460.6" y="32.0" width="10.4" height="32.0" rx="3" style="fill:none;stroke:var(--accent);stroke-width:1.4"/><text x="467.0" y="84.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第 9 块只有 320 B</text><line x1="9.0" y1="66.0" x2="8.0" y2="112.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4;fill:none"/><line x1="64.5" y1="66.0" x2="472.0" y2="112.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4;fill:none"/><rect x="8.0" y="114.0" width="84.0" height="52.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:2"/><text x="50.0" y="137.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">IP 头</text><text x="50.0" y="157.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20 B</text><rect x="92.0" y="114.0" width="84.0" height="52.0" rx="4" style="fill:none;stroke:var(--fg);stroke-width:2"/><text x="134.0" y="137.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">TCP 头</text><text x="134.0" y="157.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20 B</text><rect x="176.0" y="114.0" width="296.0" height="52.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:2"/><text x="324.0" y="137.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">网页的第 1 块</text><text x="324.0" y="157.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">1,460 B</text><text x="8.0" y="190.0" font-size="14" text-anchor="start" style="fill:var(--muted)">写着从哪来、到哪去</text><text x="472.0" y="190.0" font-size="15" text-anchor="end" style="fill:var(--fg)">一个包共 1,500 B</text>
</svg>
<figcaption>图 2　上：12,000 B 的网页切成 9 块。下：第 1 块放大，前面贴上 40 B 的「运单」，合起来是一个包（下面一排没有按比例画）。</figcaption>
</figure>

看图 2 下面那一排：每个包都带着自己的运单。这一点很要紧，因为它意味着**每个包都能独立上路**。沿途的设备只看运单上的地址，不关心这是谁的第几个包，也不需要知道其余 8 个包在哪。

（真实的网页还会加密，加密会让每块多出一点点字节，这里不计。）

<details class="pause"><summary>停一下：如果网页是 14,000 B，要切成几个包？最后一个包里装多少内容？</summary>

$14{,}000 \div 1460 \approx 9.59$，所以先装满 9 个，用掉 $9 \times 1460 = 13{,}140$ B。

还剩 $14{,}000 - 13{,}140 = 860$ B，装进第 10 个包。一共 10 个包，最后一个装 860 B 内容，加上 40 B 运单是 900 B。

</details>

## 运单上的地址：IP

运单上写的地址叫 **IP 地址**。现在最常用的一种是 IPv4，它是一个 **32 位的二进制数**。一「位」只有两种取值：0 或 1。

32 个 0 和 1 连着写，人没法读。所以约定这样写：

1. 每 8 位切一段，32 位正好 4 段。
2. 每一段换算成平时用的十进制数。
3. 四个数之间加点。

换算怎么做？8 位里的每个位置都代表一个固定的数，从左到右是 128、64、32、16、8、4、2、1，后一个是前一个的一半。哪个位置是 1，就把那个数加上；是 0，就不加。

拿服务器地址的第一段 `11000110` 来算。第 1、2、6、7 个位置是 1：

$$
128 + 64 + 4 + 2 = 198
$$

<figure class="fig">
<svg viewBox="0 0 480 194" role="img" aria-label="198.51.100.25 的 32 个二进制位，和第一段 198 的算法">
<text x="60.8" y="24.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--accent)">198</text><text x="120.6" y="24.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">.</text><rect x="8.0" y="36.0" width="13.2" height="24.0" rx="0" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.2"/><text x="14.6" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="21.2" y="36.0" width="13.2" height="24.0" rx="0" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.2"/><text x="27.8" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="34.4" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--accent);stroke-width:1.2"/><text x="41.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="47.6" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--accent);stroke-width:1.2"/><text x="54.2" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="60.8" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--accent);stroke-width:1.2"/><text x="67.4" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="74.0" y="36.0" width="13.2" height="24.0" rx="0" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.2"/><text x="80.6" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="87.2" y="36.0" width="13.2" height="24.0" rx="0" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.2"/><text x="93.8" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">1</text><rect x="100.4" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--accent);stroke-width:1.2"/><text x="107.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="180.4" y="24.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--fg)">51</text><text x="240.2" y="24.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">.</text><rect x="127.6" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="134.2" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="140.8" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="147.4" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="154.0" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="160.6" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="167.2" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="173.8" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="180.4" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="187.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="193.6" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="200.2" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="206.8" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="213.4" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="220.0" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="226.6" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><text x="300.0" y="24.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--fg)">100</text><text x="359.8" y="24.0" font-size="20" text-anchor="middle" style="fill:var(--muted)">.</text><rect x="247.2" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="253.8" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="260.4" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="267.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="273.6" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="280.2" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="286.8" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="293.4" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="300.0" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="306.6" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="313.2" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="319.8" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="326.4" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="333.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="339.6" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="346.2" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="419.6" y="24.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--fg)">25</text><rect x="366.8" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="373.4" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="380.0" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="386.6" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="393.2" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="399.8" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="406.4" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="413.0" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="419.6" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="426.2" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="432.8" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="439.4" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="446.0" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="452.6" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><rect x="459.2" y="36.0" width="13.2" height="24.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="465.8" y="53.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1</text><line x1="8.0" y1="62.0" x2="8.0" y2="96.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4;fill:none"/><line x1="113.6" y1="62.0" x2="472.0" y2="96.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:3 4;fill:none"/><text x="37.0" y="114.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">128</text><rect x="8.0" y="122.0" width="58.0" height="34.0" rx="0" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:2"/><text x="37.0" y="145.0" font-size="18" text-anchor="middle" style="fill:var(--accent)">1</text><text x="95.0" y="114.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">64</text><rect x="66.0" y="122.0" width="58.0" height="34.0" rx="0" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:2"/><text x="95.0" y="145.0" font-size="18" text-anchor="middle" style="fill:var(--accent)">1</text><text x="153.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">32</text><rect x="124.0" y="122.0" width="58.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="153.0" y="145.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">0</text><text x="211.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">16</text><rect x="182.0" y="122.0" width="58.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="211.0" y="145.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">0</text><text x="269.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">8</text><rect x="240.0" y="122.0" width="58.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="269.0" y="145.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">0</text><text x="327.0" y="114.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">4</text><rect x="298.0" y="122.0" width="58.0" height="34.0" rx="0" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:2"/><text x="327.0" y="145.0" font-size="18" text-anchor="middle" style="fill:var(--accent)">1</text><text x="385.0" y="114.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">2</text><rect x="356.0" y="122.0" width="58.0" height="34.0" rx="0" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:2"/><text x="385.0" y="145.0" font-size="18" text-anchor="middle" style="fill:var(--accent)">1</text><text x="443.0" y="114.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">1</text><rect x="414.0" y="122.0" width="58.0" height="34.0" rx="0" style="fill:none;stroke:var(--line);stroke-width:1.2"/><text x="443.0" y="145.0" font-size="18" text-anchor="middle" style="fill:var(--muted)">0</text><text x="240.0" y="182.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--accent)">128 + 64 + 4 + 2 = 198</text>
</svg>
<figcaption>图 3　上：198.51.100.25 的 32 个位，每 8 位一段。下：把第一段放大，每个位置代表一个数，是 1 的位置才加上。</figcaption>
</figure>

其余三段一样算：

$$
\begin{aligned}
00110011 &\to 32 + 16 + 2 + 1 = 51 \\
01100100 &\to 64 + 32 + 4 = 100 \\
00011001 &\to 16 + 8 + 1 = 25
\end{aligned}
$$

合起来就是 `198.51.100.25`。一段全是 0 时最小，是 0；全是 1 时最大，$128+64+32+16+8+4+2+1 = 255$。所以每段只会在 0–255 之间，看到 `300.1.2.3` 就知道写错了。

### 一共有多少个地址

每一位有 2 种取值，32 位就有

$$
2^{32} = 4{,}294{,}967{,}296 \approx 43\ \text{亿个}
$$

够用吗？国际电信联盟（ITU）估计，2025 年全世界约 60 亿人上网。$43 \div 60 \approx 0.72$，平均每人分不到一个，而一个人往往有手机、电脑好几台设备。管理全球地址的机构 IANA 在 2011 年 2 月 3 日就把手里最后几块地址分完了。

不够怎么办，讲到「出家门」那一步时再说。

### 地址是一段一段分的

地址不是一个一个零散地发，而是成段地分给运营商和机构。一段的写法是 `198.51.100.0/24`，`/24` 的意思是：**前 24 位固定，后面的位随便编**。

32 位里固定了 24 位，还剩 $32 - 24 = 8$ 位可以变，这一段就有 $2^8 = 256$ 个地址：从 `198.51.100.0` 到 `198.51.100.255`。

网页服务器 `198.51.100.25` 和那台 DNS 服务器 `198.51.100.53` 前三段一样，都在这一段里。记住「段」这个概念，路由器转发时看的就是它。

## 同一台机器上找哪个程序：端口

IP 地址能把包送到一台机器。但一台机器上同时有好多程序在联网：浏览器、邮件、聊天软件。包到了，该交给谁？

运单上还有一个数，就是上一讲说过的**端口**，用来区分同一台机器上的不同程序。它是 16 位的二进制数，所以一共有 $2^{16} = 65{,}536$ 个，从 0 到 65535。

端口分两种用法：

- **服务器那边是约定好的。** 加密网页（HTTPS）是 443，DNS 是 53。大家都知道，所以网址里不用写。
- **电脑这边是临时给的。** 浏览器每开一条连接，系统就挑一个没人用的大号码给它，比如这次是 52001，用完收回。

<figure class="fig">
<svg viewBox="0 0 480 168" role="img" aria-label="电脑上的浏览器用 52001 端口，连到服务器的 443 端口">
<rect x="8.0" y="8.0" width="186.0" height="150.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="101.0" y="32.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">你的电脑</text><text x="101.0" y="52.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">192.168.1.10</text><rect x="286.0" y="8.0" width="186.0" height="150.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="379.0" y="32.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">服务器</text><text x="379.0" y="52.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">198.51.100.25</text><rect x="20.0" y="66.0" width="162.0" height="34.0" rx="5" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:2"/><text x="30.0" y="88.0" font-size="15" text-anchor="start" style="fill:var(--fg)">浏览器</text><text x="172.0" y="88.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">52001</text><rect x="20.0" y="110.0" width="162.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="30.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--muted)">邮件程序</text><text x="172.0" y="132.0" font-size="15" text-anchor="end" style="fill:var(--muted)">52002</text><rect x="298.0" y="66.0" width="162.0" height="34.0" rx="5" style="fill:var(--ok);fill-opacity:.15;stroke:var(--ok);stroke-width:2"/><text x="308.0" y="88.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">443</text><text x="450.0" y="88.0" font-size="15" text-anchor="end" style="fill:var(--fg)">网页服务</text><rect x="298.0" y="110.0" width="162.0" height="34.0" rx="5" style="fill:none;stroke:var(--line);stroke-width:1.3"/><text x="308.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--muted)">22</text><text x="450.0" y="132.0" font-size="15" text-anchor="end" style="fill:var(--muted)">远程登录</text><line x1="186.0" y1="78.0" x2="286.0" y2="78.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M294.0 78.0 L284.9 82.1 L284.9 73.9 z" style="fill:var(--accent)"/><line x1="294.0" y1="90.0" x2="194.0" y2="90.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M186.0 90.0 L195.1 85.9 L195.1 94.1 z" style="fill:var(--ok)"/>
</svg>
<figcaption>图 4　IP 地址找到机器，端口找到机器上的程序。这次访问是 52001 和 443 这两扇门之间的一问一答。</figcaption>
</figure>

看图 4 的两支箭头。于是一张运单上最要紧的就是四个数，写成「地址:端口」的样子：

```
发件人  192.168.1.10:52001
收件人  198.51.100.25:443
```

服务器回信时，把两行对调就行：发件人写自己，收件人写 `192.168.1.10:52001`。（这里先当作能这么写，到「出家门」那一步会发现还差一点。）

## 一个包跑一趟要多久

包有了，运单也有了。在上路之前先算一笔账：上海到洛杉矶，一个包跑一趟要多少时间？后面每一步的耗时都从这个数来。

### 光在光纤里有多快

长途线路是光纤，里面跑的是光。光在真空里每秒走 $299{,}792$ km；在玻璃里要慢一些，慢多少由玻璃的**折射率**决定，通信光纤大约是 1.468：

$$
\frac{299{,}792}{1.468} \approx 204{,}000\ \text{km/s}
$$

网络里的时间都用 ms（毫秒，千分之一秒）计，所以换一下单位，除以 1000：

$$
204{,}000 \div 1000 = 204\ \text{km/ms}
$$

也就是 1 ms 走 204 km。记住这个数，它决定了后面的一切。

### 直线：谁也快不过它

上海到洛杉矶，沿地球表面的最短距离是 $10{,}435$ km（由两座城市的经纬度算出）。时间等于距离除以速度：

$$
\frac{10{,}435}{204} \approx 51.2\ \text{ms}
$$

这是单程。发出去还要等回信，一来一回是 $2 \times 51.2 = 102.4$ ms。

一去一回的时间有个专门的名字：**RTT**（round-trip time，往返时间）。102.4 ms 是上海到洛杉矶 RTT 的物理下限：信号不可能比光更快，花多少钱都买不到更短。

### 实际的线路要绕远

光缆不会笔直地铺。它要绕开陆地和海沟，在几个登陆点之间中转，上岸后还要沿公路、铁路走。把「实际线路长度 ÷ 直线距离」叫做**绕远系数**，这一讲取 1.5（示意）：

$$
\begin{aligned}
10{,}435 \times 1.5 &= 15{,}652.5\ \text{km} \\
15{,}652.5 \div 204 &\approx 76.7\ \text{ms（单程）} \\
2 \times 76.7 &= 153.4\ \text{ms（往返）}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 170" role="img" aria-label="上海到洛杉矶的四个时间：单程直线、往返直线、往返绕远、往返实测">
<text x="158.0" y="29.0" font-size="15" text-anchor="end" style="fill:var(--fg)">单程，走直线</text><rect x="168.0" y="10.0" width="72.4" height="26.0" rx="4" style="fill:var(--line)"/><text x="248.4" y="29.0" font-size="15" text-anchor="start" style="fill:var(--muted)">51.2 ms</text><text x="158.0" y="69.0" font-size="15" text-anchor="end" style="fill:var(--fg)">往返，走直线</text><rect x="168.0" y="50.0" width="144.7" height="26.0" rx="4" style="fill:var(--accent)"/><text x="320.7" y="69.0" font-size="15" text-anchor="start" style="fill:var(--accent)">102.4 ms，下限</text><text x="158.0" y="109.0" font-size="15" text-anchor="end" style="fill:var(--fg)">往返，绕远 1.5 倍</text><rect x="168.0" y="90.0" width="216.8" height="26.0" rx="4" style="fill:var(--accent)"/><text x="392.8" y="109.0" font-size="15" text-anchor="start" style="fill:var(--accent)">153.4 ms</text><text x="158.0" y="149.0" font-size="15" text-anchor="end" style="fill:var(--fg)">往返，实测</text><rect x="168.0" y="130.0" width="236.0" height="26.0" rx="4" style="fill:var(--line)"/><text x="412.0" y="149.0" font-size="15" text-anchor="start" style="fill:var(--muted)">167 ms</text>
</svg>
<figcaption>图 5　上海到洛杉矶一趟要多久。前三条是算出来的；最后一条是公开的 ping 测量（2026-12-28 查到的平均值）。</figcaption>
</figure>

1.5 取得合不合理？图 5 最后一条是公开的实测：[WonderNetwork](https://wondernetwork.com/pings/Shanghai/Los%20Angeles) 每小时从上海 ping 一次洛杉矶，往返平均约 167 ms。除以下限 102.4 ms，绕远系数约 1.63，和 1.5 差不多（路由器转发也占了其中一点时间）。一项对美国境内的研究也给出相近的范围：照光缆地图量出来的最短路，绕远约 1.3 倍；实际测到的延迟约相当于 2.1 倍，因为数据常常不走最短的那条。

所以从现在起，**上海和洛杉矶之间一个来回按 153 ms 算**。

<details class="pause"><summary>停一下：北京到上海约 1,067 km，绕远系数也取 1.5，往返要多少 ms？</summary>

先算实际线路：$1067 \times 1.5 = 1600.5$ km。

单程：$1600.5 \div 204 \approx 7.8$ ms。

往返：$2 \times 7.8 = 15.6$ ms。大约是到洛杉矶的十分之一，因为距离也差不多是十分之一。

</details>

## 第一步：问地址（DNS）

现在正式开始这次访问。你在浏览器里输入 `https://blog.example.com`，按下回车。

包的运单上只能写 IP，不能写名字。所以第一件事是把名字换成地址。做这件事的系统叫 **DNS**（Domain Name System），可以把它当成一个查号台。

全世界注册的域名有 4 亿多个，还天天在变，靠一台机器记下全部不现实。所以 DNS 是**分层**的：每一层只管一小块，并且知道下一层该问谁。

域名本身就写着层次，要**从右往左**读：

- 最右边其实还有一个平时省略的点，代表**根**，它管着所有的顶级域。
- `com`：一个顶级域，管着所有 `.com` 结尾的域名。
- `example.com`：某个人或公司注册的域名，由他自己指定的 DNS 服务器管。这台服务器叫**权威服务器**，因为它说的就是最终答案。
- `blog.example.com`：这个域名下的一个名字，对应我们要找的那台机器。

你的电脑不会亲自一层层问，它把活交给一台**递归解析器**：替你跑腿问到底的 DNS 服务器，通常由运营商提供。下面按顺序看，每一步问了谁、对方答了什么。

<figure class="fig">
<svg viewBox="0 0 480 352" role="img" aria-label="电脑问解析器，解析器依次问根、.com、权威服务器">
<line x1="46.0" y1="40.0" x2="46.0" y2="344.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="14.0" y="8.0" width="64.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="46.0" y="28.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">电脑</text><line x1="172.0" y1="40.0" x2="172.0" y2="344.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="140.0" y="8.0" width="64.0" height="30.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="172.0" y="28.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">解析器</text><line x1="272.0" y1="40.0" x2="272.0" y2="344.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="240.0" y="8.0" width="64.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="272.0" y="28.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">根</text><line x1="362.0" y1="40.0" x2="362.0" y2="344.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="330.0" y="8.0" width="64.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="362.0" y="28.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">.com</text><line x1="440.0" y1="40.0" x2="440.0" y2="344.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="408.0" y="8.0" width="64.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="440.0" y="28.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">权威</text><line x1="50.0" y1="70.0" x2="160.0" y2="70.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M168.0 70.0 L158.9 74.1 L158.9 65.9 z" style="fill:var(--accent)"/><text x="109.0" y="63.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">blog.example.com？</text><line x1="176.0" y1="112.0" x2="260.0" y2="112.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M268.0 112.0 L258.9 116.1 L258.9 107.9 z" style="fill:var(--accent)"/><text x="222.0" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round"></text><line x1="268.0" y1="140.0" x2="184.0" y2="140.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M176.0 140.0 L185.1 135.9 L185.1 144.1 z" style="fill:var(--ok)"/><text x="222.0" y="133.0" font-size="14" text-anchor="middle" style="fill:var(--ok);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">去问 .com</text><text x="160.0" y="132.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">20 ms</text><line x1="176.0" y1="178.0" x2="350.0" y2="178.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M358.0 178.0 L348.9 182.1 L348.9 173.9 z" style="fill:var(--accent)"/><text x="267.0" y="171.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round"></text><line x1="358.0" y1="206.0" x2="184.0" y2="206.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M176.0 206.0 L185.1 201.9 L185.1 210.1 z" style="fill:var(--ok)"/><text x="267.0" y="199.0" font-size="14" text-anchor="middle" style="fill:var(--ok);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">去问 198.51.100.53</text><text x="160.0" y="198.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">30 ms</text><line x1="176.0" y1="244.0" x2="428.0" y2="244.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M436.0 244.0 L426.9 248.1 L426.9 239.9 z" style="fill:var(--accent)"/><text x="306.0" y="237.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round"></text><line x1="436.0" y1="272.0" x2="184.0" y2="272.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M176.0 272.0 L185.1 267.9 L185.1 276.1 z" style="fill:var(--ok)"/><text x="306.0" y="265.0" font-size="14" text-anchor="middle" style="fill:var(--ok);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">它在 198.51.100.25，记 300 s</text><text x="160.0" y="264.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">153 ms</text><line x1="168.0" y1="322.0" x2="58.0" y2="322.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M50.0 322.0 L59.1 317.9 L59.1 326.1 z" style="fill:var(--ok)"/><text x="109.0" y="315.0" font-size="14" text-anchor="middle" style="fill:var(--ok);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">198.51.100.25</text><text x="109.0" y="344.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--fg)">10 ms</text><text x="186.0" y="344.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">一共 10 + 20 + 30 + 153 = 213 ms</text>
</svg>
<figcaption>图 6　从上往下读。蓝色是问，绿色是答，左边的数是这一问一答花的时间（10 ms 是电脑和解析器之间的那一趟，包括最上和最下两个箭头）。</figcaption>
</figure>

**先翻自己的记录**，0 ms。浏览器和操作系统会把最近查过的域名记一会儿。我们假设是第一次访问，两处都没有。

**电脑 → 解析器**，来回 10 ms。电脑发出一个包，收件人是 `203.0.113.53:53`，内容只有一句话：

```
blog.example.com 的 A 记录是什么？
```

「A 记录」就是「这个域名对应的 IPv4 地址」。DNS 查询通常用 **UDP** 发，它是比 TCP 简单得多的一种规矩：一问一个包，一答一个包，不用先打招呼，也不给包编号，没等到回音就再问一遍。解析器也没记过这个名字，于是从根问起。

**解析器 → 根**，来回 20 ms：

```
问：blog.example.com 的 A 记录？
答：不归我管。.com 归这 13 个管，去问它们：
    a.gtld-servers.net … m.gtld-servers.net
```

根服务器自己碰巧也是 13 个名字（a 到 m），背后是分布在世界各地的 2,060 个实例（2026-12-28 查），所以总能就近问到一个。

**解析器 → .com**，来回 30 ms：

```
问：blog.example.com 的 A 记录？
答：不归我管。example.com 归
    198.51.100.53 管，去问它。
```

**解析器 → 权威服务器**，来回 153 ms。这台服务器在洛杉矶，所以用的就是上一节算出来的那个数：

```
问：blog.example.com 的 A 记录？
答：
blog.example.com. 300 IN A 198.51.100.25
```

终于拿到了答案。最后一行从左到右是：域名、可以记多久（300 s）、IN（互联网）、记录类型 A、地址。

解析器把答案交还给电脑，时间已经算在第一趟的 10 ms 里了。加起来：

$$
10 + 20 + 30 + 153 = 213\ \text{ms}
$$

（10、20、30 是示意的典型值，除了路上的时间，也包括对方处理的时间；153 是算出来的。）最贵的一趟是问远在洛杉矶的那一台。

### 记下来，下次不用再问

答案里的 300 叫 **TTL**（time to live）：「这个答案可以记 300 s」。解析器、操作系统、浏览器都会记一份，叫**缓存**。于是同一个域名再查时，情况就不同了：

<figure class="fig">
<svg viewBox="0 0 480 170" role="img" aria-label="四种情况下查一次域名要多久">
<text x="200.0" y="29.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第一次查</text><rect x="210.0" y="10.0" width="190.0" height="26.0" rx="4" style="fill:var(--accent)"/><text x="408.0" y="29.0" font-size="15" text-anchor="start" style="fill:var(--accent)">213 ms</text><text x="200.0" y="69.0" font-size="15" text-anchor="end" style="fill:var(--fg)">300 s 内再打开</text><rect x="210.0" y="50.0" width="2.0" height="26.0" rx="4" style="fill:var(--ok)"/><text x="220.0" y="69.0" font-size="15" text-anchor="start" style="fill:var(--ok)">0 ms</text><text x="200.0" y="109.0" font-size="15" text-anchor="end" style="fill:var(--fg)">过期了，别人刚查过</text><rect x="210.0" y="90.0" width="8.9" height="26.0" rx="4" style="fill:var(--accent)"/><text x="226.9" y="109.0" font-size="15" text-anchor="start" style="fill:var(--accent)">10 ms</text><text x="200.0" y="149.0" font-size="15" text-anchor="end" style="fill:var(--fg)">过期了，没人查过</text><rect x="210.0" y="130.0" width="145.4" height="26.0" rx="4" style="fill:var(--accent)"/><text x="363.4" y="149.0" font-size="15" text-anchor="start" style="fill:var(--accent)">163 ms</text>
</svg>
<figcaption>图 7　同一个域名，查四次，花的时间差很多。差别全在「谁还记着答案」。</figcaption>
</figure>

- **300 s 内再打开**：浏览器自己就记着，一个包都不用发，0 ms。
- **过期了，但别人刚查过**：解析器替很多人服务，别人刚问过同一个域名，它就还记着。只需要你和解析器之间的一趟，10 ms。
- **过期了，也没人查过**：解析器忘了最终答案，但还记得「`example.com` 归 `198.51.100.53` 管」，因为 `.com` 给的这类名单 TTL 是 $172{,}800$ s，也就是 2 天。所以它跳过根和 `.com`，直接问权威：$10 + 153 = 163$ ms。

缓存也有代价：域名改指到新服务器之后，旧答案还会在各处留到过期为止。TTL 是 300 s，就意味着改完最多 300 s 内，还有人会被带到旧地址。

现在电脑手里有了 `198.51.100.25`。运单可以写了。

## 第二步：出家门（NAT）

电脑写好了第一个包的运单：

```
发件人  192.168.1.10:52001
收件人  198.51.100.25:443
```

这里有个问题。前面算过，43 亿个地址不够分，所以有一条变通的规定：划出三段地址，**谁都可以在自己家里、公司里随便用，但不许出现在公网上**。

| 地址段 | 能变的位数 | 有多少个 |
| --- | --- | --- |
| <code style="white-space:nowrap">10.0.0.0/8</code> | $32 - 8 = 24$ | $2^{24} = 16{,}777{,}216$ |
| <code style="white-space:nowrap">172.16.0.0/12</code> | $32 - 12 = 20$ | $2^{20} = 1{,}048{,}576$ |
| <code style="white-space:nowrap">192.168.0.0/16</code> | $32 - 16 = 16$ | $2^{16} = 65{,}536$ |

这叫**内网地址**（私有地址）。`192.168.1.10` 就在第三段里。你家有一台 `192.168.1.10`，邻居家也可以有一台，互不影响。

可是这样一来，服务器收到包，看到发件人是 `192.168.1.10`，它没法回信：全世界有无数个 `192.168.1.10`。

解决办法是，家用路由器手里有**一个**真正的公网地址 `203.0.113.7`，由运营商分给它（运营商的公网地址也不够时，会在自己机房里再做一次同样的改写，道理一样）。每个包出门时，路由器动手把发件人改掉。这叫 **NAT**（network address translation，网络地址转换）。顺着图 8 看四步：

<figure class="fig">
<svg viewBox="0 0 480 336" role="img" aria-label="NAT 改写前后的发件人与收件人地址">
<text x="8.0" y="18.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">① 电脑发出的包，到达家里的路由器</text><rect x="8.0" y="26.0" width="230.0" height="34.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="18.0" y="48.0" font-size="14" text-anchor="start" style="fill:var(--muted)">发件人</text><text x="228.0" y="48.0" font-size="15" text-anchor="end" style="fill:var(--accent)">192.168.1.10:52001</text><rect x="242.0" y="26.0" width="230.0" height="34.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="252.0" y="48.0" font-size="14" text-anchor="start" style="fill:var(--muted)">收件人</text><text x="462.0" y="48.0" font-size="15" text-anchor="end" style="fill:var(--ok)">198.51.100.25:443</text><text x="8.0" y="90.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">② 路由器改写发件人，再发出去</text><rect x="8.0" y="98.0" width="230.0" height="34.0" rx="4" style="fill:var(--warn);fill-opacity:.15;stroke:var(--warn);stroke-width:2.4"/><text x="18.0" y="120.0" font-size="14" text-anchor="start" style="fill:var(--muted)">发件人</text><text x="228.0" y="120.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">203.0.113.7:40001</text><rect x="242.0" y="98.0" width="230.0" height="34.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="252.0" y="120.0" font-size="14" text-anchor="start" style="fill:var(--muted)">收件人</text><text x="462.0" y="120.0" font-size="15" text-anchor="end" style="fill:var(--ok)">198.51.100.25:443</text><rect x="8.0" y="150.0" width="464.0" height="38.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.6;stroke-dasharray:5 4"/><text x="18.0" y="174.0" font-size="14" text-anchor="start" style="fill:var(--muted)">NAT 表记下</text><text x="462.0" y="174.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--warn)">40001  ↔  192.168.1.10:52001</text><text x="8.0" y="214.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">③ 服务器的回信，寄到路由器</text><rect x="8.0" y="222.0" width="230.0" height="34.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="18.0" y="244.0" font-size="14" text-anchor="start" style="fill:var(--muted)">发件人</text><text x="228.0" y="244.0" font-size="15" text-anchor="end" style="fill:var(--ok)">198.51.100.25:443</text><rect x="242.0" y="222.0" width="230.0" height="34.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="252.0" y="244.0" font-size="14" text-anchor="start" style="fill:var(--muted)">收件人</text><text x="462.0" y="244.0" font-size="15" text-anchor="end" style="fill:var(--warn)">203.0.113.7:40001</text><text x="8.0" y="286.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">④ 路由器查表，把收件人改回来，转进家里</text><rect x="8.0" y="294.0" width="230.0" height="34.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="18.0" y="316.0" font-size="14" text-anchor="start" style="fill:var(--muted)">发件人</text><text x="228.0" y="316.0" font-size="15" text-anchor="end" style="fill:var(--ok)">198.51.100.25:443</text><rect x="242.0" y="294.0" width="230.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:2.4"/><text x="252.0" y="316.0" font-size="14" text-anchor="start" style="fill:var(--muted)">收件人</text><text x="462.0" y="316.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--accent)">192.168.1.10:52001</text>
</svg>
<figcaption>图 8　同一个包的运单，改写前后对照。蓝色是电脑的内网地址，橙色是路由器换上去的公网地址，绿色是服务器，从头到尾没变过。</figcaption>
</figure>

1. 包到达路由器，发件人是电脑的内网地址。
2. 路由器把发件人改成自己的公网地址 `203.0.113.7`，端口也换成一个自己没用过的号码 40001，再发出去。同时在表里记一行：**40001 号对应 `192.168.1.10:52001`**。
3. 服务器收到的是改过的包。它按运单回信，收件人写的是 `203.0.113.7:40001`。
4. 回信到了路由器。它查表：40001 号是家里的 `192.168.1.10:52001`，于是把收件人改回去，转给电脑。

电脑和服务器都不知道中间改过。看图里绿色的 `198.51.100.25:443`，从头到尾没有动过，动的只有代表「你家」的那一栏。

为什么端口也要换，只换 IP 不行吗？因为家里不止一台设备。如果手机碰巧也用了 52001 号端口，两边的回信就都寄给 `203.0.113.7:52001`，路由器分不清该给谁。每条连接换一个不重复的号码，就能分清了。

顺带说一句，刚才查 DNS 的那个包，出门时也同样被改写过。

<details class="pause"><summary>停一下：外面有一台陌生机器，主动给 203.0.113.7:8080 发了一个包。路由器会怎么处理？</summary>

它查表找 8080 号。表里只有家里设备主动连出去时记下的行，没有 8080。

不知道该给谁，只好丢掉。这就是为什么在家里的电脑上开一个网站，外面的人连不进来。它顺带挡掉了一些不请自来的连接，但设计 NAT 的初衷是省地址，不是防护。

</details>

更彻底的办法是换一种更长的地址。IPv6 地址有 128 位，$2^{128} \approx 3.4 \times 10^{38}$ 个，每台设备都能分到自己的公网地址，不必再为省地址而改写。现在两种地址同时在用，这一讲只看 IPv4。

## 第三步：上路（路由）

改写好的包离开你家。从这里到洛杉矶，没有哪一台设备知道完整的路线。

每个路口有一台**路由器**，它手里只有一张**路由表**，每行写着：「去某一段地址，交给哪个邻居」。包到了，它看一眼收件地址落在哪一段，就交给对应的邻居，然后这个包就和它没关系了。

<figure class="fig">
<svg viewBox="0 0 480 416" role="img" aria-label="家用路由器、上海、洛杉矶三台路由器依次查表转发">
<text x="60.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">TTL 64</text><rect x="8.0" y="26.0" width="104.0" height="64.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="60.0" y="63.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">家用路由器</text><rect x="132.0" y="26.0" width="340.0" height="64.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="146.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--muted)">192.168.1.0/24</text><text x="300.0" y="50.0" font-size="15" text-anchor="start" style="fill:var(--muted)">→ 家里</text><rect x="136" y="58" width="332" height="26" rx="4" style="fill:var(--accent);fill-opacity:.15"/><text x="146.0" y="76.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">其他所有地址</text><text x="300.0" y="76.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">→ 上海</text><line x1="60.0" y1="92.0" x2="60.0" y2="122.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><path d="M60.0 130.0 L55.9 120.9 L64.1 120.9 z" style="fill:var(--accent)"/><text x="74.0" y="116.0" font-size="15" text-anchor="start" style="fill:var(--fg)">TTL 63　+ 1.0 ms</text><rect x="8.0" y="134.0" width="104.0" height="90.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="60.0" y="184.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">上海路由器</text><rect x="132.0" y="134.0" width="340.0" height="90.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="146.0" y="158.0" font-size="15" text-anchor="start" style="fill:var(--muted)">203.0.113.0/24</text><text x="300.0" y="158.0" font-size="15" text-anchor="start" style="fill:var(--muted)">→ 本地用户</text><text x="146.0" y="184.0" font-size="15" text-anchor="start" style="fill:var(--muted)">192.0.2.0/24</text><text x="300.0" y="184.0" font-size="15" text-anchor="start" style="fill:var(--muted)">→ 东京</text><rect x="136" y="192" width="332" height="26" rx="4" style="fill:var(--accent);fill-opacity:.15"/><text x="146.0" y="210.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">198.51.100.0/24</text><text x="300.0" y="210.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">→ 洛杉矶</text><line x1="60.0" y1="226.0" x2="60.0" y2="256.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><path d="M60.0 264.0 L55.9 254.9 L64.1 254.9 z" style="fill:var(--accent)"/><text x="74.0" y="250.0" font-size="15" text-anchor="start" style="fill:var(--fg)">TTL 62　+ 76.7 ms</text><rect x="8.0" y="268.0" width="104.0" height="64.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="60.0" y="305.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">洛杉矶路由器</text><rect x="132.0" y="268.0" width="340.0" height="64.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4"/><rect x="136" y="274" width="332" height="26" rx="4" style="fill:var(--accent);fill-opacity:.15"/><text x="146.0" y="292.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">198.51.100.0/24</text><text x="300.0" y="292.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">→ 本机房的服务器</text><text x="146.0" y="318.0" font-size="15" text-anchor="start" style="fill:var(--muted)">其他所有地址</text><text x="300.0" y="318.0" font-size="15" text-anchor="start" style="fill:var(--muted)">→ 上海</text><line x1="60.0" y1="334.0" x2="60.0" y2="364.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><path d="M60.0 372.0 L55.9 362.9 L64.1 362.9 z" style="fill:var(--accent)"/><text x="74.0" y="358.0" font-size="15" text-anchor="start" style="fill:var(--fg)">TTL 61　几乎不花时间</text><rect x="8.0" y="376.0" width="104.0" height="32.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="60.0" y="397.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">服务器</text><text x="132.0" y="397.0" font-size="15" text-anchor="start" style="fill:var(--ok)">198.51.100.25</text>
</svg>
<figcaption>图 9　收件地址 198.51.100.25 一路没变。每台路由器只查自己的表，蓝底那一行是它选中的一行。</figcaption>
</figure>

从上往下看图 9：

1. **家用路由器。** 收件地址是 `198.51.100.25`，不在 `192.168.1.` 这一段里，所以落到「其他所有地址」这一行，交给运营商在上海的路由器。这一段很近，设备收发要花一点时间，取 1.0 ms（示意）。
2. **上海的路由器。** 逐行对：`198.51.100.25` 的前 24 位是 `198.51.100`，对上了 `198.51.100.0/24` 这一行，交给洛杉矶。这一跳要过太平洋，就是前面算的单程 76.7 ms。
3. **洛杉矶的路由器。** 这里有两行都对得上：`198.51.100.0/24` 和「其他所有地址」。规定是选固定位数最多、也就是最具体的那一行，所以选 `/24`。这一段就在本机房，直接交给服务器。

单程加起来是 $1.0 + 76.7 = 77.7$ ms，往返 $2 \times 77.7 = 155.4$ ms。比前面的 153 ms 多了 2 ms，多在你家到机房这一小段。**从现在起，你的电脑和服务器之间一个来回按 155 ms 算。**

地址成段分配的好处在这里看出来了：上海的路由器不需要给 256 台机器各记一行，一行 `/24` 就管了整段。

### 包也有寿命

图 9 左边还有一个一路在减的数：TTL 64、63、62、61。它写在 IP 头里，意思是「最多还能再过几台路由器」。起点由发包的电脑定，64 是常见的默认值。每过一台减 1，减到 0 就被丢掉。这样即使路由表出错、包在两台路由器之间来回打转，也不会永远转下去。

（DNS 里也有一个 TTL，那个是「答案还能记几 s」。名字一样，是两回事。）

这个机制有个巧妙的用处：**故意发寿命很短的包，把路线问出来。** 包的寿命减到 0 时，丢掉它的那台路由器会回一封信说「超时了」，信上有它自己的地址。于是发一个 TTL 为 1 的包，第 1 台路由器回信；发一个 TTL 为 2 的，第 2 台回信……命令 `traceroute` 就是这么做的，对这次访问，它的输出大致是这样（示意）：

```
$ traceroute blog.example.com
 1     <1 ms   你家路由器
 2    2.0 ms   上海路由器
 3  155.4 ms   洛杉矶路由器
 4  155.4 ms   198.51.100.25
```

从第 2 行到第 3 行，时间一下跳了 150 多 ms。看到这样一跳，就知道那里过了海。

### 线路断了怎么办

真实的网络不是一条线，而是一张网。把上海通往洛杉矶的那条线剪断，看会发生什么：

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="上海到洛杉矶的线路断开后，改走东京">
<line x1="34.0" y1="112.0" x2="130.0" y2="112.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="82.0" y="104.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">1.0</text><line x1="130.0" y1="112.0" x2="112.0" y2="206.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="100.0" y="164.0" font-size="14" text-anchor="middle" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">8.9</text><line x1="130.0" y1="112.0" x2="236.0" y2="48.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="170.0" y="70.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">12.9</text><line x1="112.0" y1="206.0" x2="206.0" y2="218.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="160.0" y="232.0" font-size="14" text-anchor="middle" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">1.0</text><line x1="206.0" y1="218.0" x2="236.0" y2="48.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="240.0" y="150.0" font-size="14" text-anchor="middle" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">21.2</text><line x1="206.0" y1="218.0" x2="300.0" y2="232.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="250.0" y="246.0" font-size="14" text-anchor="middle" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">19.0</text><line x1="236.0" y1="48.0" x2="436.0" y2="118.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="348.0" y="72.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">64.8</text><line x1="130.0" y1="112.0" x2="436.0" y2="118.0" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:2 5;fill:none"/><text x="283.0" y="121.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">✕</text><line x1="300.0" y1="232.0" x2="436.0" y2="118.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="390.0" y="190.0" font-size="14" text-anchor="middle" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">103.8</text><circle cx="34" cy="112" r="9" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="34.0" y="140.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">你家</text><circle cx="130" cy="112" r="9" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="142.0" y="137.0" font-size="15" text-anchor="start" style="fill:var(--fg)">上海</text><circle cx="236" cy="48" r="9" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="236.0" y="32.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">东京</text><circle cx="112" cy="206" r="9" style="fill:var(--bg);stroke:var(--muted);stroke-width:1.6"/><text x="112.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">广州</text><circle cx="206" cy="218" r="9" style="fill:var(--bg);stroke:var(--muted);stroke-width:1.6"/><text x="206.0" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">香港</text><circle cx="300" cy="232" r="9" style="fill:var(--bg);stroke:var(--muted);stroke-width:1.6"/><text x="300.0" y="260.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">新加坡</text><circle cx="436" cy="118" r="9" style="fill:var(--ok);stroke:var(--ok);stroke-width:1.6"/><text x="436.0" y="101.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">洛杉矶</text>
</svg>
<figcaption>图 10　线上的数字是单程延迟（ms）。橙色虚线是断掉的线路，蓝色是新的路：绕到东京，往返从 155.4 ms 变成 157.4 ms。</figcaption>
</figure>

上海的路由器发现这条线不通，就把「去洛杉矶」那一行改成交给东京，东京再交给洛杉矶：

$$
\begin{aligned}
&1.0 + 12.9 + 64.8 = 78.7\ \text{ms} \\
&2 \times 78.7 = 157.4\ \text{ms}
\end{aligned}
$$

只多了 2.0 ms。平面图上看着拐了个弯，其实地球是圆的，东京几乎就在上海到洛杉矶的最短路线上：经过东京是 10,575 km，只比直飞多 140 km。

再剪断东京到洛杉矶：

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="东京到洛杉矶也断开后，改走广州、香港、新加坡">
<line x1="34.0" y1="112.0" x2="130.0" y2="112.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="82.0" y="104.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">1.0</text><line x1="130.0" y1="112.0" x2="112.0" y2="206.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="100.0" y="164.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">8.9</text><line x1="130.0" y1="112.0" x2="236.0" y2="48.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="170.0" y="70.0" font-size="14" text-anchor="middle" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">12.9</text><line x1="112.0" y1="206.0" x2="206.0" y2="218.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="160.0" y="232.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">1.0</text><line x1="206.0" y1="218.0" x2="236.0" y2="48.0" style="stroke:var(--line);stroke-width:2;fill:none"/><text x="240.0" y="150.0" font-size="14" text-anchor="middle" style="fill:var(--muted);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">21.2</text><line x1="206.0" y1="218.0" x2="300.0" y2="232.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="250.0" y="246.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">19.0</text><line x1="236.0" y1="48.0" x2="436.0" y2="118.0" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:2 5;fill:none"/><text x="336.0" y="89.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">✕</text><line x1="130.0" y1="112.0" x2="436.0" y2="118.0" style="stroke:var(--warn);stroke-width:2;stroke-dasharray:2 5;fill:none"/><text x="283.0" y="121.0" font-size="18" text-anchor="middle" font-weight="700" style="fill:var(--warn);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">✕</text><line x1="300.0" y1="232.0" x2="436.0" y2="118.0" style="stroke:var(--accent);stroke-width:3.4;fill:none"/><text x="390.0" y="190.0" font-size="14" text-anchor="middle" style="fill:var(--accent);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round">103.8</text><circle cx="34" cy="112" r="9" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="34.0" y="140.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">你家</text><circle cx="130" cy="112" r="9" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="142.0" y="137.0" font-size="15" text-anchor="start" style="fill:var(--fg)">上海</text><circle cx="236" cy="48" r="9" style="fill:var(--bg);stroke:var(--muted);stroke-width:1.6"/><text x="236.0" y="32.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">东京</text><circle cx="112" cy="206" r="9" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="112.0" y="234.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">广州</text><circle cx="206" cy="218" r="9" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="206.0" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">香港</text><circle cx="300" cy="232" r="9" style="fill:var(--accent);stroke:var(--accent);stroke-width:1.6"/><text x="300.0" y="260.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">新加坡</text><circle cx="436" cy="118" r="9" style="fill:var(--ok);stroke:var(--ok);stroke-width:1.6"/><text x="436.0" y="101.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">洛杉矶</text>
</svg>
<figcaption>图 11　再断一条。蓝色的路绕到了赤道边上，往返 267.4 ms，网页照样能打开，只是慢。</figcaption>
</figure>

$$
\begin{aligned}
&1.0 + 8.9 + 1.0 + 19.0 + 103.8 \\
&= 133.7\ \text{ms（单程）} \\
&2 \times 133.7 = 267.4\ \text{ms（往返）}
\end{aligned}
$$

比最初多了 112 ms，但还是通的。电脑和服务器什么都不用做，只是觉得慢了。

路由表是谁改的？路由器自己。相邻的路由器不停地互相通报「哪些地址段从我这里能到」；一条线断了，两头就撤回通报，邻居们各自改选。不同运营商之间用的通报规则叫 **BGP**。每台路由器只和邻居说话，合在一起，全世界的地址就都能到。

（这里和实验里都按延迟最短来选路，是简化。真实的运营商之间选路，常常先看商业合作关系，再看远近，这也是绕远系数会大于 1 的原因之一。）

## 第四、五步：握手，然后要网页（TCP 和 TLS）

包能送到洛杉矶了。但电脑还不能直接说「给我网页」，要先办两件事，每件都要跑一个来回。

<figure class="fig">
<svg viewBox="0 0 480 367" role="img" aria-label="电脑和服务器之间三次来回：TCP 握手、TLS 握手、请求网页">
<line x1="92.0" y1="36.0" x2="92.0" y2="361.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="56.0" y="6.0" width="72.0" height="28.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="92.0" y="26.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">电脑</text><line x1="326.0" y1="36.0" x2="326.0" y2="361.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="290.0" y="6.0" width="72.0" height="28.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="326.0" y="26.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">服务器</text><line x1="96.0" y1="48.0" x2="314.2" y2="92.9" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M322.0 94.5 L312.2 96.7 L313.9 88.7 z" style="fill:var(--accent)"/><text transform="translate(224.4 67.2) rotate(11.2)" font-size="14" text-anchor="middle" style="fill:var(--accent)">听得到吗？（SYN）</text><line x1="322.0" y1="94.5" x2="103.8" y2="139.4" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M96.0 141.0 L104.1 135.2 L105.8 143.2 z" style="fill:var(--ok)"/><text transform="translate(193.6 113.7) rotate(-11.2)" font-size="14" text-anchor="middle" style="fill:var(--ok)">听得到，你呢（SYN-ACK）</text><line x1="96.0" y1="141.0" x2="314.2" y2="185.9" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M322.0 187.5 L312.2 189.7 L313.9 181.7 z" style="fill:var(--accent)"/><text transform="translate(224.4 160.2) rotate(11.2)" font-size="14" text-anchor="middle" style="fill:var(--accent)">听得到。我要访问 blog…</text><line x1="322.0" y1="187.5" x2="103.8" y2="232.4" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M96.0 234.0 L104.1 228.2 L105.8 236.2 z" style="fill:var(--ok)"/><text transform="translate(193.6 206.7) rotate(-11.2)" font-size="14" text-anchor="middle" style="fill:var(--ok)">证书、算钥匙的材料</text><line x1="96.0" y1="234.0" x2="314.2" y2="278.9" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M322.0 280.5 L312.2 282.7 L313.9 274.7 z" style="fill:var(--accent)"/><text transform="translate(224.4 253.2) rotate(11.2)" font-size="14" text-anchor="middle" style="fill:var(--accent)">请给我首页（已加密）</text><line x1="322.0" y1="304.5" x2="103.8" y2="349.4" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M96.0 351.0 L104.1 345.2 L105.8 353.2 z" style="fill:var(--ok)"/><text transform="translate(193.6 323.7) rotate(-11.2)" font-size="14" text-anchor="middle" style="fill:var(--ok)">9 个包的网页（已加密）</text><rect x="321" y="280.5" width="10" height="24.0" style="fill:var(--muted)"/><text x="80.0" y="53.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0 ms</text><text x="80.0" y="146.0" font-size="14" text-anchor="end" style="fill:var(--muted)">155 ms</text><text x="80.0" y="239.0" font-size="14" text-anchor="end" style="fill:var(--muted)">310 ms</text><text x="80.0" y="356.0" font-size="14" text-anchor="end" style="fill:var(--muted)">505 ms</text><path d="M344 51.0 h6 V138.0 h-6" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="360.0" y="91.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">TCP 握手</text><text x="360.0" y="111.5" font-size="14" text-anchor="start" style="fill:var(--muted)">155 ms</text><path d="M344 144.0 h6 V231.0 h-6" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="360.0" y="184.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">TLS 握手</text><text x="360.0" y="204.5" font-size="14" text-anchor="start" style="fill:var(--muted)">155 ms</text><path d="M344 237.0 h6 V348.0 h-6" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="360.0" y="289.5" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">请求网页</text><text x="360.0" y="309.5" font-size="14" text-anchor="start" style="fill:var(--muted)">155 + 40 ms</text>
</svg>
<figcaption>图 12　从上往下是时间。每根斜线是一个单程，77.5 ms；三个来回加上服务器的 40 ms，第 505 ms 网页到手。</figcaption>
</figure>

图 12 从上往下是时间，每根斜线是一个单程，约 77.5 ms（155 的一半）。

### 确认听得到：TCP

包在路上会丢，也会因为走了不同的路而乱序。网页少一块、错一块都不行，所以需要一套规则来保证「不丢、不乱」。这套规则叫 **TCP**：给每个字节编号，收到了就回一声「收到第几号」，没收到回音就重发。

开始之前，双方要先确认彼此都听得到，并且交换各自从几号开始编。这就是图里最上面的两根线：

- 电脑：「听得到吗？」（这个包叫 SYN）
- 服务器：「听得到，你听得到我吗？」（SYN-ACK）
- 电脑：「听得到。」

电脑收到服务器的回音就知道两边都通了，所以第三句不用单独等，跟着下一件事一起发出去。这一步花 1 个来回：155 ms。

### 商量钥匙：TLS

一路上的每台设备都看得到包的内容。要想只有服务器看得懂，就得加密，而且双方要先商量好用什么钥匙。网址开头的 `https` 就表示要做这一步，规则叫 **TLS**。

- 电脑：「我要访问 `blog.example.com`，这是我这边算钥匙用的材料。」
- 服务器：「这是我的**证书**，证明我真的是 `blog.example.com`；这是我这边的材料。」

有三点要记住，后面讲 DNS 污染时会用到：

- **证书**由浏览器信任的机构签发。证书谁都能抄一份，但它配有一把只有网站自己才有的私钥，服务器要当场用私钥签一次名才算数。别的服务器没有这把私钥，冒充不了 `blog.example.com`。
- **钥匙旁听不到。** 双方各自先取一个秘密数，用它算出一份材料发给对方，秘密数自己留着。再用「自己的秘密数 + 对方的材料」去算，两边会得到同一把钥匙。旁听的人两份材料都看得到，但一个秘密数也没有，所以算不出来。
- **域名默认是明文。** 电脑说的第一句话里就写着要访问哪个域名，而这时候还没有钥匙，所以路上的设备都看得到。

又是 1 个来回，155 ms。

### 要网页

现在可以说正事了：电脑请求首页，服务器准备 40 ms（示意），把网页发回来。12,000 B 的网页是 9 个包，服务器可以一口气全发出来（为什么可以，后面「网页大一些」那一节再说），所以还是 1 个来回，再加上服务器的 40 ms。

三个来回加处理时间：

$$
3 \times 155 + 40 = 505\ \text{ms}
$$

### 新协议在改进什么：少跑几趟

上面用的是 TLS 1.3（2018 年）。拿它和前后两种做法比：

- **更早的 TLS 1.2**：商量钥匙要 2 个来回。第 1 个来回先定下用哪种算法，服务器给出证书和材料；第 2 个来回电脑才交出自己的材料，双方确认。TLS 1.3 让电脑在第一句话里就把材料带上，省掉 1 个来回。
- **更新的 HTTP/3**：不再用 TCP，改用建在 UDP 上的一套新规则 **QUIC**。它的第一个包就带着钥匙材料，「确认听得到」和「商量钥匙」在同一个来回里做完，又省掉 1 个。

<figure class="fig">
<svg viewBox="0 0 480 148" role="img" aria-label="三种协议各要几个来回">
<text x="100.0" y="32.0" font-size="16" text-anchor="end" style="fill:var(--fg)">TLS 1.2</text><rect x="113.0" y="10.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="146.1" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">TCP</text><rect x="181.2" y="10.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="214.3" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">TLS</text><rect x="249.4" y="10.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="282.5" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">TLS</text><rect x="317.6" y="10.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="350.7" y="31.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">请求</text><rect x="385.8" y="10.0" width="15.6" height="32.0" rx="4" style="fill:var(--line)"/><text x="410.4" y="32.0" font-size="15" text-anchor="start" style="fill:var(--fg)">660 ms</text><text x="100.0" y="78.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">TLS 1.3</text><rect x="113.0" y="56.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="146.1" y="77.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">TCP</text><rect x="181.2" y="56.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="214.3" y="77.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">TLS</text><rect x="249.4" y="56.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="282.5" y="77.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">请求</text><rect x="317.6" y="56.0" width="15.6" height="32.0" rx="4" style="fill:var(--line)"/><text x="342.2" y="78.0" font-size="15" text-anchor="start" style="fill:var(--fg)">505 ms</text><text x="100.0" y="124.0" font-size="16" text-anchor="end" style="fill:var(--fg)">HTTP/3</text><rect x="113.0" y="102.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="146.1" y="123.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">握手</text><rect x="181.2" y="102.0" width="66.2" height="32.0" rx="4" style="fill:var(--accent);fill-opacity:.15;stroke:var(--accent);stroke-width:1.8"/><text x="214.3" y="123.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">请求</text><rect x="249.4" y="102.0" width="15.6" height="32.0" rx="4" style="fill:var(--line)"/><text x="274.0" y="124.0" font-size="15" text-anchor="start" style="fill:var(--fg)">350 ms</text>
</svg>
<figcaption>图 13　一个蓝框是一个来回（155 ms），灰块是服务器处理的 40 ms。协议越新，框越少。</figcaption>
</figure>

数一数每行有几个蓝框，用同一个式子算：

$$
\begin{aligned}
\text{TLS 1.2：}\ & 4 \times 155 + 40 = 660\ \text{ms} \\
\text{TLS 1.3：}\ & 3 \times 155 + 40 = 505\ \text{ms} \\
\text{HTTP/3：}\ & 2 \times 155 + 40 = 350\ \text{ms}
\end{aligned}
$$

服务器没变快，线路也没变短，只是少跑一趟，就省下 155 ms。

<details class="pause"><summary>停一下：服务器搬到离你很近的地方，RTT 只有 20 ms。TLS 1.2 和 HTTP/3 的差别还有多大？</summary>

TLS 1.2：$4 \times 20 + 40 = 120$ ms。HTTP/3：$2 \times 20 + 40 = 80$ ms。

只差 40 ms，因为每一趟都很便宜。隔着太平洋时差 $660 - 350 = 310$ ms。**离得越远，少跑一趟越值钱。**

</details>

## 总账：718 ms

把五段加起来：

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="五段耗时首尾相接，一共 718 ms">
<text x="90.0" y="28.0" font-size="15" text-anchor="end" style="fill:var(--fg)">问 DNS</text><rect x="100.0" y="11.0" width="108.6" height="24.0" rx="3" style="fill:var(--accent)"/><text x="214.6" y="28.0" font-size="15" text-anchor="start" style="fill:var(--muted)">213</text><text x="90.0" y="62.0" font-size="15" text-anchor="end" style="fill:var(--fg)">TCP 握手</text><rect x="208.6" y="45.0" width="79.0" height="24.0" rx="3" style="fill:var(--accent)"/><text x="293.6" y="62.0" font-size="15" text-anchor="start" style="fill:var(--muted)">155</text><text x="90.0" y="96.0" font-size="15" text-anchor="end" style="fill:var(--fg)">TLS 握手</text><rect x="287.6" y="79.0" width="79.0" height="24.0" rx="3" style="fill:var(--accent)"/><text x="372.6" y="96.0" font-size="15" text-anchor="start" style="fill:var(--muted)">155</text><text x="90.0" y="130.0" font-size="15" text-anchor="end" style="fill:var(--fg)">请求与回来</text><rect x="366.6" y="113.0" width="79.0" height="24.0" rx="3" style="fill:var(--accent)"/><text x="360.6" y="130.0" font-size="15" text-anchor="end" style="fill:var(--muted)">155</text><text x="90.0" y="164.0" font-size="15" text-anchor="end" style="fill:var(--fg)">服务器处理</text><rect x="445.6" y="147.0" width="20.4" height="24.0" rx="3" style="fill:var(--muted)"/><text x="439.6" y="164.0" font-size="15" text-anchor="end" style="fill:var(--muted)">40</text><line x1="100.0" y1="182.0" x2="466.0" y2="182.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="100.0" y="202.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="466.0" y="202.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--accent)">718 ms</text>
</svg>
<figcaption>图 14　从回车到网页到手的总账（单位 ms）。每一段都要等上一段做完才能开始，所以是首尾相接地加。</figcaption>
</figure>

$$
213 + 155 + 155 + 155 + 40 = 718\ \text{ms}
$$

其中隔着太平洋来回的，是 DNS 的 153 ms 和后面 3 趟：$153 + 3 \times 155 = 618$ ms，占 86%。

服务器处理只占 40 ms。那会不会是带宽不够？也不是。假设你家的宽带是 100 Mbit/s，也就是每秒 1 亿位，网页有 $12{,}000 \times 8 = 96{,}000$ 位：

$$
\frac{96{,}000}{100{,}000{,}000} = 0.00096\ \text{s} \approx 1\ \text{ms}
$$

约 1 ms 就传完了，小到可以忽略，所以上面没有单独计。这个网页慢，就是因为**远**。

所以加快网页的办法也就那么几种：

- **少问一次 DNS。** 300 s 内再打开，省下 213 ms，剩 505 ms。
- **少跑几趟。** 换新协议。
- **每趟缩短。** 把网页提前复制到各地的机房，让用户去离自己最近的那个取，这叫 **CDN**。假设最近的机房 RTT 是 20 ms，网页已经在那里存好，处理只要 5 ms；管这个域名的 DNS 服务器也在附近，那一趟从 153 ms 降到 15 ms：

$$
\begin{aligned}
&(10 + 20 + 30 + 15) + 3 \times 20 + 5 \\
&= 75 + 60 + 5 = 140\ \text{ms}
\end{aligned}
$$

从 718 ms 降到 140 ms，只有原来的五分之一左右（$718 \div 140 \approx 5.1$）。跑的趟数一样，每趟都变短了。

## 网页大一些，还要多跑几趟

刚才 9 个包一趟就送完了。如果网页有 $100{,}000$ B 呢？$100{,}000 \div 1460 \approx 68.5$，要 69 个包。

服务器不会一口气全发。它不知道这条路能承受多少，一下子发太多，会把中间的线路塞满，丢掉一大片。所以 TCP 先试探：第一趟最多发 10 个，收到确认，说明没问题，下一趟翻倍，发 20 个，再下一趟 40 个。这叫**慢启动**。

<figure class="fig">
<svg viewBox="0 0 480 130" role="img" aria-label="69 个包分三趟送完：10、20、39">
<text x="66.0" y="29.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 1 趟</text><rect x="76.0" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="85.6" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="95.2" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="104.8" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="114.4" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="124.0" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="133.6" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="143.2" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="152.8" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="162.4" y="13" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><text x="178.0" y="29.0" font-size="15" text-anchor="start" style="fill:var(--ok)">10 个</text><text x="66.0" y="71.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 2 趟</text><rect x="76.0" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="85.6" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="95.2" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="104.8" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="114.4" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="124.0" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="133.6" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="143.2" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="152.8" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="162.4" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="172.0" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="181.6" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="191.2" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="200.8" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="210.4" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="220.0" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="229.6" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="239.2" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="248.8" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="258.4" y="55" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><text x="274.0" y="71.0" font-size="15" text-anchor="start" style="fill:var(--ok)">20 个</text><text x="66.0" y="113.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 3 趟</text><rect x="76.0" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="85.6" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="95.2" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="104.8" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="114.4" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="124.0" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="133.6" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="143.2" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="152.8" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="162.4" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="172.0" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="181.6" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="191.2" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="200.8" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="210.4" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="220.0" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="229.6" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="239.2" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="248.8" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="258.4" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="268.0" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="277.6" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="287.2" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="296.8" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="306.4" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="316.0" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="325.6" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="335.2" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="344.8" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="354.4" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="364.0" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="373.6" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="383.2" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="392.8" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="402.4" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="412.0" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="421.6" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="431.2" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><rect x="440.8" y="97" width="7.6" height="22" rx="1.5" style="fill:var(--ok)"/><text x="474.0" y="90.0" font-size="15" text-anchor="end" style="fill:var(--ok)">39 个</text>
</svg>
<figcaption>图 15　100,000 B 的网页是 69 个包，一个绿块一个包。每收到一轮确认，服务器下一趟就敢多发一倍。</figcaption>
</figure>

$10 + 20 + 39 = 69$，正好第 3 趟送完。比小网页多跑 2 趟，多花 $2 \times 155 = 310$ ms，总时间变成 $718 + 310 = 1{,}028$ ms。

（这里假设没有丢包，每趟正好翻倍。）

<details class="pause"><summary>停一下：300,000 B 的网页是 206 个包，要几趟送完？</summary>

每趟依次是 10、20、40、80，加起来 $10 + 20 + 40 + 80 = 150$ 个，还剩 $206 - 150 = 56$ 个。第 5 趟最多能发 160 个，装得下。

所以是 5 趟，比一趟送完多 4 趟，多花 $4 \times 155 = 620$ ms。

</details>

## DNS 污染：抢答的假答案

到这里，一次正常的访问讲完了。最后看一种不正常的情况。用的还是上面这些零件：明文的 DNS 查询、路上的设备、来回的时间。

### 谁在路上听

普通的 DNS 查询是**明文**的：包里就写着「某某域名的 A 记录？」，经过的每一台设备都看得到。

中国大陆的网络通往境外的出口处，部署着一套过滤系统，通常叫**防火长城**（GFW）。对它的公开学术测量有很多。和 DNS 有关的结论是：

- **位置**：2014 年的一项测量从国内外两侧探测，发现 DNS 干扰基本只发生在国际边界上。
- **方式**：对 DNS，它是**旁听**的。线路上每过一个包，它拿到一份拷贝；它能往线路里塞新的包，但不会拦下、也不会改动原来的包。
- **规模**：2020 年 4–12 月的一项测量试了 5.34 亿个域名，其中约 31.1 万个会触发干扰。

发现有人在查被封锁的域名时，它就立刻伪造一个回复发回去，里面是一个错误的 IP。这叫 **DNS 污染**。

原来的查询没被拦，照样走到真正的 DNS 服务器，真答案照样会回来。那电脑为什么会上当？因为假答案**先到**。

### 算一算谁先到

例子：你的电脑查一个被封锁的域名 `www.google.com`，直接问境外的公共解析器 `8.8.8.8`。假设查询从上海经广州出境，`8.8.8.8` 落在香港（它在世界各地都有机房，共用这一个地址，查询会被送到近处的一个）。延迟用图 11 里的数：

- 你家到国际出口：$1.0 + 8.9 = 9.9$ ms。
- 你家到香港：$9.9 + 1.0 = 10.9$ ms。

<figure class="fig">
<svg viewBox="0 0 480 335" role="img" aria-label="查询在国际出口被看到，伪造的回复比真回复先到">
<line x1="96.0" y1="46.0" x2="96.0" y2="325.4" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><text x="96.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">你的电脑</text><text x="96.0" y="38.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">上海</text><line x1="290.0" y1="46.0" x2="290.0" y2="325.4" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><text x="290.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">国际出口</text><text x="290.0" y="38.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">防火长城在旁听</text><line x1="420.0" y1="46.0" x2="420.0" y2="325.4" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><text x="420.0" y="18.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">8.8.8.8</text><text x="420.0" y="38.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">假设在香港</text><line x1="96.0" y1="58.0" x2="283.1" y2="164.9" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><path d="M290.0 168.9 L280.0 167.9 L284.1 160.8 z" style="fill:var(--accent)"/><text transform="translate(196.5 107.4) rotate(29.7)" font-size="15" text-anchor="middle" style="fill:var(--accent)">www.google.com？</text><line x1="290.0" y1="168.9" x2="412.0" y2="179.4" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><path d="M420.0 180.1 L410.6 183.4 L411.3 175.2 z" style="fill:var(--accent)"/><line x1="290.0" y1="168.9" x2="102.9" y2="275.8" style="stroke:var(--warn);stroke-width:2.4;fill:none"/><path d="M96.0 279.8 L101.9 271.7 L106.0 278.8 z" style="fill:var(--warn)"/><text transform="translate(189.5 218.2) rotate(-29.7)" font-size="15" text-anchor="middle" style="fill:var(--warn)">伪造的回复</text><line x1="420.0" y1="191.3" x2="290.0" y2="202.5" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><line x1="290.0" y1="202.5" x2="102.9" y2="309.4" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><path d="M96.0 313.4 L101.9 305.3 L106.0 312.4 z" style="fill:var(--ok)"/><text transform="translate(201.9 273.5) rotate(-29.7)" font-size="15" text-anchor="middle" style="fill:var(--ok)">真的回复</text><text x="86.0" y="63.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0 ms</text><text x="86.0" y="281.8" font-size="14" text-anchor="end" font-weight="600" style="fill:var(--warn)">19.8 ms</text><text x="86.0" y="322.4" font-size="14" text-anchor="end" style="fill:var(--ok)">22.8 ms</text><text x="302.0" y="154.9" font-size="14" text-anchor="start" style="fill:var(--muted)">9.9 ms</text><text x="428.0" y="174.1" font-size="14" text-anchor="start" style="fill:var(--muted)">10.9 ms</text><text x="299.0" y="265.8" font-size="14" text-anchor="start" font-weight="600" style="fill:var(--warn)">假的先到，被收下</text><text x="299.0" y="289.8" font-size="14" text-anchor="start" style="fill:var(--ok)">真的晚到，被丢弃</text>
</svg>
<figcaption>图 16　从上往下是时间。橙线从半路就折返，所以在第 19.8 ms 先到；绿线多走了出口到香港的来回，第 22.8 ms 才到。</figcaption>
</figure>

**假答案**：查询在第 9.9 ms 到达出口，被看到，伪造的回复原路返回，又走 9.9 ms：

$$
9.9 + 9.9 = 19.8\ \text{ms}
$$

**真答案**：查询在第 10.9 ms 到达 `8.8.8.8`，处理 1 ms（示意），再走 10.9 ms 回来：

$$
10.9 + 1.0 + 10.9 = 22.8\ \text{ms}
$$

假的早到 $22.8 - 19.8 = 3.0$ ms。这不是碰巧。**要去境外，必须先经过出口**，所以出口永远比境外的任何服务器离你近。差出来的时间，就是「出口到服务器」的来回加上服务器的处理时间，$2 \times 1.0 + 1.0 = 3.0$ ms，总是正的。

实测也是如此。前面那项 2020 年的研究从一台放在国内的机器上查被封锁的域名，超过 99.9% 的查询都拿到了假答案；99% 的假答案抢在真答案前面，领先不超过 364 ms。

<details class="pause"><summary>停一下：如果把查询发给一台在洛杉矶的 DNS 服务器，从上海直接出境，假答案会领先多少？</summary>

出口就在上海，离你家 1.0 ms。假答案在 $2 \times 1.0 = 2.0$ ms 就到了。

真答案要跑完去洛杉矶的来回，155.4 ms，加上处理 1 ms，是 156.4 ms。

领先 $156.4 - 2.0 = 154.4$ ms。服务器越远，假答案领先得越多。

</details>

### 电脑为什么分不出真假

电脑收到一个 DNS 回复时，会核对四样东西：问题是不是我刚问的、查询编号（每次随机取的一个 16 位数）对不对、发件人是不是我问的那台、收件端口对不对。四样都对，就收下。

这四样全写在查询包里，而查询包是明文的，出口设备刚刚看过，照抄一遍就行。包括发件人：它在假回复上写的发件人就是 `8.8.8.8`。

规则还规定：**第一个对得上的回复就算数**。假的先到，被收下，这次查询就结束了。3.0 ms 之后真的到了，电脑已经没有在等这个问题的答案，就把它丢掉。

所以可以观察到这样几个现象：

- `nslookup` 能查到结果，不报错，但那个 IP 和要访问的网站无关。测量发现，伪造回复里用的多是真实存在、属于别家公司的地址。
- 一次查询有时会收到两三个互相矛盾的回复。
- 即使发往一台根本没有开 DNS 服务的境外机器，也会收到「回答」，因为回答的本来就不是它。

### 换成 8.8.8.8 为什么没用

很多人的第一反应是：运营商的 DNS 不好，换一个。这要分清两种情况：

- **DNS 劫持**：你用的那台解析器**自己**给假答案。换一台解析器就好了。
- **DNS 污染**：解析器没问题，答案是在**路上**被抢答的。图 16 里问的就是 `8.8.8.8`，它老老实实给出了真答案，只是到得晚。只要查询还是明文、还要经过那个出口，换谁都一样。

那问国内的解析器呢？它离你近，查询不出境。但它自己不知道答案，要替你去境外问，**它的查询同样要过出口**，同样被抢答。而且它会把假答案记进缓存，接下来所有来问的人都直接拿到假的。前面那项 2014 年的测量探测了国内约 15 万台开放的解析器，超过 99.85% 给出的是被污染的答案。

### 加密 DNS 为什么能防伪造

抢答要成功，得满足两个条件：看得见你问的是什么，并且造得出一个你会相信的回复。加密 DNS 同时拿掉了这两个条件。它有两种常见的标准，DNS over TLS（DoT）和 DNS over HTTPS（DoH），做法都是先和解析器做一次前面讲过的 TLS 握手，再把问题和答案都加密了传。

<figure class="fig">
<svg viewBox="0 0 480 154" role="img" aria-label="出口设备看到的普通 DNS 查询和加密 DNS 查询">
<text x="8.0" y="18.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">普通 DNS：内容是明文</text><rect x="8.0" y="26.0" width="178.0" height="40.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="18.0" y="51.0" font-size="14" text-anchor="start" style="fill:var(--muted)">收件人</text><text x="176.0" y="51.0" font-size="15" text-anchor="end" style="fill:var(--fg)">8.8.8.8:53</text><rect x="190.0" y="26.0" width="282.0" height="40.0" rx="4" style="fill:var(--warn);fill-opacity:.15;stroke:var(--warn);stroke-width:2.2"/><text x="331.0" y="51.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">www.google.com 的地址？</text><text x="8.0" y="98.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">加密 DNS：只有解析器能解开</text><rect x="8.0" y="106.0" width="178.0" height="40.0" rx="4" style="fill:none;stroke:var(--line);stroke-width:1.4"/><text x="18.0" y="131.0" font-size="14" text-anchor="start" style="fill:var(--muted)">收件人</text><text x="176.0" y="131.0" font-size="15" text-anchor="end" style="fill:var(--fg)">8.8.8.8:443</text><rect x="190.0" y="106.0" width="282.0" height="40.0" rx="4" style="fill:var(--ok);fill-opacity:.15;stroke:var(--ok);stroke-width:2.2"/><text x="331.0" y="131.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">a7 3f 0c 91 5e d2 88 1b 6d …</text>
</svg>
<figcaption>图 17　同一个问题，出口设备看到的两个样子。收件地址总是看得见的，看不看得见问的是什么，取决于有没有加密。</figcaption>
</figure>

- **看不见。** 出口设备只看到你在和 `8.8.8.8` 通信，看不到问的是哪个域名，也就不知道该对哪一次查询动手。
- **造不出。** 就算它硬塞一个假回复，没有钥匙，写不出能被正确解开的密文，电脑一解就知道不对，直接丢弃。
- **也冒充不了。** 握手时解析器要出示证书、用私钥签名，出口设备没有这把私钥。

代价是第一次要多跑握手的那几趟。

### 地址对了，也不一定连得上

DNS 只是访问的第一步，后面每一步都可能单独被阻断：

| 哪一步 | 路上的设备看到什么 | 它做什么 | 你观察到什么 |
| --- | --- | --- | --- |
| 问 DNS | 明文的域名 | 抢答一个假地址 | 查到不相干的 IP |
| TCP 握手 | 收件人的 IP | 让发给这个 IP 的包有去无回 | 一直转圈，最后超时 |
| TLS 握手 | 第一句话里明文的域名（SNI） | 伪造一个「断开」的包 | 连接被重置 |

这几种手段是叠加使用的。2019 年的一项测量在访问量最大的 100 万个网站里找到约 4.7 万个被封锁的，其中 84.5% 的 IP 本身也被封了。各项测量用的名单不同，比例差别很大：2021 年发表的另一项测量里，最常见的是按明文域名（SNI）阻断，封 IP 的少得多。知名的加密 DNS 服务器也是目标：2020 年 12 月到 2021 年 1 月，从国内一台云主机上测，`1.1.1.1` 和 `8.8.8.8` 的 DoH 服务每次都连接超时。所以只弄对 DNS，并不等于网站就能打开。

<details class="pause"><summary>停一下：假设假答案把你带到了一台真实存在、但属于别家公司的服务器。你访问的是 https 网址，浏览器会显示那家公司的网页吗？</summary>

不会直接显示。TLS 握手时，服务器要拿出证书，证明自己是 `www.google.com`。那台服务器只有自己公司的证书，拿不出这一张。

浏览器一核对，名字对不上，就会停下来显示「您的连接不是私密连接」之类的警告。这也是判断 DNS 被动过手脚的一个线索：域名没打错，却看到了证书错误。

</details>

## 连不上时，先看断在哪一步

这一讲的五步，也是排查问题的顺序。打不开网页时，从前往后问：

| 问什么 | 用什么看 | 怎么判断 |
| --- | --- | --- |
| 名字查得到地址吗 | <code style="white-space:nowrap">nslookup</code> | 查不到，或查到不相干的 IP：问题在 DNS |
| 到那个地址的路通吗 | <code style="white-space:nowrap">ping</code> | 有回音就通，还能看到 RTT（有的服务器故意不回 ping） |
| 慢在哪一段 | <code style="white-space:nowrap">traceroute</code> | 看哪一行的时间突然跳高 |
| 握手和请求正常吗 | <code style="white-space:nowrap">curl -v</code> | 停在连接、停在 TLS，还是服务器返回了错误码 |

这些命令都在终端里敲（怎么敲，「命令行」那一讲从头讲）。用的时候，在命令后面写上域名，例如 `nslookup lab.door4ai.com`；`curl` 要写完整网址，`curl -v https://lab.door4ai.com`，不写 `https://` 就不会走 TLS 那一步。Windows 上 `traceroute` 叫 `tracert`。

## 实验里讲了什么

0. **四个比方**：IP 是门牌号，域名是店名，DNS 是查号台，路由是快递分拣。
1. **距离就是延迟**：选出发地和服务器所在的城市，调绕远系数，看 RTT。默认就是上海到洛杉矶的 153 ms。
2. **IP 与 NAT**：输入任意 IP，看它的 32 位、每段怎么加出来、属于哪一段；再让家里几台设备轮流上网，看路由器怎么改写运单、怎么查表。
3. **DNS 逐级查询**：一步一步走完图 6，可以切到过期后、别人刚查过、再次访问三种情况，也可以换成本站自己的域名看看。
4. **路由**：点任意一条线把它剪断，看路由自动绕路；点一个城市，看它的路由表。
5. **DNS 污染**：同一个查询，用四种方式各查一遍，看时间线上谁先到。
6. **打开一个网页要来回几趟**：拖 RTT、换协议、开关 DNS 缓存，看总账怎么变。默认就是 718 ms。
7. **网页切成几个包、分几趟送完**：拖网页大小，看包数和趟数。

## 和前后两讲的关系

前两讲看的是一台电脑：CPU、内存、显存之间的通道决定了它有多快，程序跑起来是一个个进程。这一讲把电脑连到网上，换成了更长的通道，道理是一样的：**数据搬一次要多久，要搬几次。**

下一讲讲 HTTP、API 与 JSON：这一讲把字节送到了服务器，下一讲看送过去的字节写的是什么。再往后，用 `git push` 把代码送到 GitHub、把网站部署到 Cloudflare、调用大模型的 API，走的也都是这条路；遇到「连不上」「很慢」，就按上面那张表一步步看。

## 延伸阅读

- 协议原文：IP [RFC 791](https://www.rfc-editor.org/rfc/rfc791)、DNS [RFC 1034](https://www.rfc-editor.org/rfc/rfc1034)、内网地址 [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918)、TCP [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293)、TLS 1.3 [RFC 9846](https://www.rfc-editor.org/rfc/rfc9846)（2026 年 7 月，取代 2018 年的 RFC 8446）、QUIC [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000)、BGP [RFC 4271](https://www.rfc-editor.org/rfc/rfc4271)
- DNS 回复要核对哪些字段：[RFC 5452](https://www.rfc-editor.org/rfc/rfc5452)；加密 DNS：[RFC 7858](https://www.rfc-editor.org/rfc/rfc7858)（DoT）、[RFC 8484](https://www.rfc-editor.org/rfc/rfc8484)（DoH）
- 绕远系数的测量：[Dissecting Latency in the Internet's Fiber Infrastructure](https://arxiv.org/abs/1811.10737)（Bozkurt 等，2018）
- DNS 污染的大规模测量：[How Great is the Great Firewall?](https://www.usenix.org/conference/usenixsecurity21/presentation/hoang)（Hoang 等，USENIX Security 2021）；位置与机制：[Towards a Comprehensive Picture of the Great Firewall's DNS Censorship](https://www.usenix.org/conference/foci14/workshop-program/presentation/anonymous)（FOCI 2014）
- SNI 与 IP 封锁的比例：[On the Importance of Encrypted-SNI to Censorship Circumvention](https://www.usenix.org/conference/foci19/presentation/chai)（Chai 等，FOCI 2019）；加密 DNS 的可达性：[Measuring DoT/DoH Blocking Using OONI Probe](https://ooni.org/post/2022-doh-dot-paper-dnsprivacy21/)（Basso，2021）、[Understanding the Impact of Encrypted DNS on Internet Censorship](https://par.nsf.gov/servlets/purl/10311670)（Jin 等，WWW 2021）
