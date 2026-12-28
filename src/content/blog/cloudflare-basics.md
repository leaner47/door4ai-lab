---
title: "Cloudflare 是做什么的：一张全球网络上的五类功能"
description: "Cloudflare 站在网站和访问者之间。用一个个人小网站从头走到尾：没有它时打开一次要 708 ms，然后依次加上 DNS、代理、缓存、防护规则、Workers，每次只改一处，重新算一遍等待时间、源站请求数和费用。再按网络与性能、应用安全、开发者平台、Zero Trust、实用工具五类讲清每个模块，最后给出常见场景的组合、大陆访问注意事项与选型。"
pubDate: 2026-10-16
updatedDate: 2026-12-28
tags: ["入门", "工具", "Cloudflare", "部署", "网络"]
series: ai-mastery
order: 3.5
---

<!-- 本文由 labs-src/cloudflare-basics/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

Cloudflare 是一张覆盖全球 300 多个城市的网络，它**站在网站和访问者中间**。访问者先到离自己近的 Cloudflare 节点，节点能办的事当场办掉：挡住攻击、递上存好的副本、运行你写的代码；办不了的，才去找你的服务器。你现在看的这个课程网站，就托管在 Cloudflare 上。

它的产品有几十个，一上来背名字记不住。这一讲先拿一个个人小网站当例子，从「没有 Cloudflare」开始，**一次只加一样东西**，每加一样就重新算三个数：访问者要等多少 ms、服务器一天被请求多少次、一个月花多少钱。走完六步，大部分产品名都会落在这条路的某一站上。然后再按五大类，把模块逐个过一遍。

读完这一讲，你应该能：

1. 说清 Cloudflare 的核心工作方式：反向代理 + 全球边缘网络。
2. 按五大类说出主要模块和各自的用途。
3. 为博客、API、内网服务等常见场景选出合适的组合。
4. 知道在中国大陆使用时的限制。

## 贯穿的例子：一个个人小网站

还是 HTTP 和数据库那两讲的留言网站，域名是 `example.com`。打开首页要拿到三样东西：

| 内容 | 地址 | 大小 | 谁来看都一样吗 |
| --- | --- | --- | --- |
| 首页 | `/` | 20 KB | 一样 |
| 一张照片 | `/photo.jpg` | 400 KB | 一样 |
| 留言列表 | `/api/messages` | 2 KB | 随时有新留言，每次都要现查 |

前两样叫**静态内容**：是一个写好的文件，谁来要都给同一份。第三样叫**动态内容**：由一段程序现场生成，这里是去数据库里查最新的 20 条留言，也就是 HTTP 那一讲里取留言的那个接口。这个区别后面会一直用到。

网站跑在你租的一台服务器上，机器在洛杉矶。内容真正所在的这台服务器，叫**源站**（origin）。访问者在合肥。每天有 10,000 次访问，一次访问就是打开一次首页，把三样东西都拿到。文件大小和访问量都是为了好算而设的示意数字。

一次访问，源站要发出：

$$
20 + 400 + 2 = 422\ \text{KB}
$$

## 没有 Cloudflare：打开一次要 708 ms

### 先算一个来回要多久

网络那一讲算过：光在光纤里每 1 ms 走 204 km，光缆又不走直线，所以一个来回的时间（RTT）是「距离 × 2 ÷ 204 × 绕远系数」。合肥到洛杉矶的直线距离是 10,670 km，绕远系数（实际线路是直线的多少倍）照旧取 1.5：

$$
\begin{aligned}
\text{RTT} &= \frac{2 \times 10{,}670}{204} \times 1.5 \\
&\approx 156.9 \approx 157\ \text{ms}
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 160" role="img" aria-label="访问者在合肥，源站在洛杉矶">
<line x1="72.9" y1="63.7" x2="399.2" y2="115.0" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M407.1 116.3 L397.5 118.9 L398.7 110.8 z" style="fill:var(--warn)"/><circle cx="62.0" cy="62.0" r="6" style="fill:var(--fg)"/><text x="62.0" y="48.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">合肥：访问者</text><circle cx="418.0" cy="118.0" r="6" style="fill:var(--warn)"/><text x="418.0" y="146.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">洛杉矶：源站</text><text x="250.0" y="70.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">10,670 km</text><text x="232.0" y="116.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">一个来回 157 ms</text>
</svg>
<figcaption>图 1　没有 Cloudflare：合肥的访问者直接和洛杉矶的源站说话，一个来回 157 ms。</figcaption>
</figure>

### 再数要几个来回

打开这个网页，浏览器按顺序做四件事。DNS 先当作已经查好了，不算在内。

1. **TCP 握手**，和服务器建立连接：1 个来回，157 ms。
2. **TLS 握手**，商量好怎么加密：按现在通行的 TLS 1.3，1 个来回，157 ms。
3. **取首页**：1 个来回，加上源站准备内容的时间。这个时间取 40 ms（示意，和网络那一讲的实验一样），所以是 $157 + 40 = 197$ ms。
4. **取照片和留言**：首页到手，浏览器读到里面写着「还要一张照片、还要留言列表」，于是在刚才那条建好的连接上**同时**发出两个请求，不用再握手。每个都是 197 ms，一起出发、一起到，所以这一步只等 197 ms，不是两倍。

四件事一件接一件，加起来：

$$
157 + 157 + 197 + 197 = 708\ \text{ms}
$$

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="没有 Cloudflare 时一次访问的时间线">
<rect x="86.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="106.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">去洛杉矶源站</text><line x1="86.0" y1="34.0" x2="86.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="86.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="182.5" y1="34.0" x2="182.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="182.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">200</text><line x1="279.0" y1="34.0" x2="279.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="279.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">400</text><line x1="375.5" y1="34.0" x2="375.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="375.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">600</text><line x1="472.0" y1="34.0" x2="472.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="472.0" y="232.0" font-size="13" text-anchor="end" style="fill:var(--muted)">800 ms</text><line x1="427.6" y1="34.0" x2="427.6" y2="216.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="76.0" y="57.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TCP 握手</text><rect x="86.0" y="42.0" width="75.8" height="22.0" rx="2" style="fill:var(--warn)"/><text x="168.8" y="58.0" font-size="14" text-anchor="start" style="fill:var(--fg)">157 ms</text><text x="76.0" y="91.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TLS 握手</text><rect x="161.8" y="76.0" width="75.8" height="22.0" rx="2" style="fill:var(--warn)"/><text x="244.5" y="92.0" font-size="14" text-anchor="start" style="fill:var(--fg)">157 ms</text><text x="76.0" y="125.5" font-size="15" text-anchor="end" style="fill:var(--fg)">首页</text><rect x="237.5" y="110.0" width="95.1" height="22.0" rx="2" style="fill:var(--warn)"/><text x="339.6" y="126.0" font-size="14" text-anchor="start" style="fill:var(--fg)">197 ms</text><text x="76.0" y="159.5" font-size="15" text-anchor="end" style="fill:var(--fg)">照片</text><rect x="332.6" y="144.0" width="95.1" height="22.0" rx="2" style="fill:var(--warn)"/><text x="325.6" y="160.0" font-size="14" text-anchor="end" style="fill:var(--fg)">197 ms</text><text x="76.0" y="193.5" font-size="15" text-anchor="end" style="fill:var(--fg)">留言</text><rect x="332.6" y="178.0" width="95.1" height="22.0" rx="2" style="fill:var(--warn)"/><text x="325.6" y="194.0" font-size="14" text-anchor="end" style="fill:var(--fg)">197 ms</text><text x="427.6" y="256.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--fg)">共 708 ms</text>
</svg>
<figcaption>图 2　每一行是一件事，横轴是从点开网址算起的时间。照片和留言同时出发，所以并排。五段全是橙色：每一趟都要跨太平洋。</figcaption>
</figure>

这里只算了来回和处理，没有算文件本身的传输时间，也没有算 DNS，所以真实的等待会更长。后面每一步都用同样的算法，比较才公平。

### 源站一天有多忙，一个月花多少流量费

一次访问 3 个请求，一天就是 $3 \times 10{,}000 = 30{,}000$ 个请求，全部由源站接。

一个月按 30 天算，访问 300,000 次，每次 422 KB，源站一共流出：

$$
300{,}000 \times 422 = 126{,}600{,}000\ \text{KB}
$$

1 GB 是 1,000,000 KB，所以就是 126.6 GB。

多数云服务器对「流出去」的流量另外收费。拿 AWS 在美国北加州的公开标价来算：每月前 100 GB 免费，之后每 GB \$0.09。所以：

$$
(126.6 - 100) \times 0.09 \approx 2.39\ \text{美元}
$$

不多。但如果网站火了，访问量涨到 50 倍（每天 500,000 次），流量也涨到 50 倍，变成 6,330 GB：

$$
(6{,}330 - 100) \times 0.09 = 560.70\ \text{美元}
$$

「50 倍」这种情况后面也会重算。现在三个数都有了：等 **708 ms**，源站每天 **30,000 个请求**，流量费 **\$2.39**（50 倍时 \$560.70）。开始往上加东西。

## 第 1 步：把域名的 DNS 交给 Cloudflare

DNS 是互联网的查号台：你问「`example.com` 的 IP 是多少」，它回答一串数字。网络那一讲说过，每个域名的最终答案由它的权威服务器给出。权威服务器是谁，写在域名的 **NS 记录**（name server）里。

第 1 步要做的，就是到买域名的地方，把 NS 记录改成 Cloudflare 给你的那几台服务器。然后在 Cloudflare 的后台填一条记录：

| 类型 | 名称 | 内容 | 代理状态 |
| --- | --- | --- | --- |
| A | `example.com` | `198.51.100.25`（源站的 IP） | 仅 DNS（灰色云） |

从此有人问这个域名，由 Cloudflare 回答：`198.51.100.25`。浏览器拿到的还是源站的 IP，于是照旧直接连到洛杉矶。

三个数变了吗？**都没变**：还是 708 ms、30,000 个请求、\$2.39。变的只是「由谁来回答」。

但这是后面所有事情的前提。只有由 Cloudflare 来回答，它才有机会说出**另一个**地址，把访问者领到别的地方去。

## 第 2 步：打开橙色云，让 Cloudflare 站到中间

### 同一条记录，换一种回答

每条记录旁边有一朵云的图标。点一下，灰色变成橙色，状态从「仅 DNS」变成「代理」。记录里写的 `198.51.100.25` 一个字没改，变的是 Cloudflare 对外的回答：它不再说出源站的 IP，而是报上**自己的** IP。

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="同一条 DNS 记录在灰色云和橙色云下的两种回答">
<path d="M14 21 a6 6 0 0 1 1 -11.6 a8 8 0 0 1 15 -1.6 a6.6 6.6 0 0 1 4 13.2 z" style="fill:var(--muted)"/><text x="44.0" y="22.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">灰色云：仅 DNS</text><text x="16.0" y="48.0" font-size="15" text-anchor="start" style="fill:var(--muted)">DNS 回答：</text><text x="104.0" y="48.0" font-size="15" text-anchor="start" style="fill:var(--warn)">198.51.100.25（源站的 IP）</text><rect x="12.0" y="62.0" width="84.0" height="34.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="54.0" y="84.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">访问者</text><line x1="98.0" y1="79.0" x2="370.0" y2="79.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M378.0 79.0 L368.9 83.1 L368.9 74.9 z" style="fill:var(--warn)"/><rect x="380.0" y="62.0" width="84.0" height="34.0" rx="7" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="422.0" y="84.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">源站</text><path d="M14 139 a6 6 0 0 1 1 -11.6 a8 8 0 0 1 15 -1.6 a6.6 6.6 0 0 1 4 13.2 z" style="fill:var(--warn)"/><text x="44.0" y="140.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">橙色云：代理</text><text x="16.0" y="166.0" font-size="15" text-anchor="start" style="fill:var(--muted)">DNS 回答：</text><text x="104.0" y="166.0" font-size="15" text-anchor="start" style="fill:var(--accent)">104.16.1.1（Cloudflare 的 IP）</text><rect x="12.0" y="180.0" width="84.0" height="34.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="54.0" y="202.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">访问者</text><line x1="98.0" y1="197.0" x2="150.0" y2="197.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M158.0 197.0 L148.9 201.1 L148.9 192.9 z" style="fill:var(--accent)"/><rect x="160.0" y="180.0" width="140.0" height="34.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="230.0" y="202.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Cloudflare 节点</text><line x1="302.0" y1="197.0" x2="370.0" y2="197.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M378.0 197.0 L368.9 201.1 L368.9 192.9 z" style="fill:var(--warn)"/><rect x="380.0" y="180.0" width="84.0" height="34.0" rx="7" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="422.0" y="202.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">源站</text>
</svg>
<figcaption>图 3　同一条记录，两种回答。灰色云说出源站的 IP，访问者直接过去；橙色云说出 Cloudflare 的 IP，访问者先到节点。</figcaption>
</figure>

访问者拿到这个 IP，连上的就是 Cloudflare 的机器。这个 IP 有一点特别：全球所有节点同时在用它，互联网的路由会把访问者带到「走起来最近」的那个节点。这种做法叫 anycast。

三个名词在这里一次说清：

- 站在网站前面、替网站接待访问者的中间层，叫**反向代理**。
- 分布在各地、离访问者近的节点，叫**边缘**（edge）。
- 节点自己办不了，转身去找源站，叫**回源**。

可以把它想成一栋大楼的前台。访客先到前台：可疑的人拦下，常见的问题当场回答，能办的业务直接办掉，实在办不了，才打电话叫楼上的你。

### 路分成了两段

假设合肥的访问者被带到了香港节点（实际不一定是香港，后面专门讲）。用同样的公式，把两段路各算一次：

合肥到香港 1,099 km：

$$
\frac{2 \times 1{,}099}{204} \times 1.5 \approx 16.2 \approx 16\ \text{ms}
$$

香港到洛杉矶 11,650 km：

$$
\frac{2 \times 11{,}650}{204} \times 1.5 \approx 171.3 \approx 171\ \text{ms}
$$

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="打开代理后，路分成两段">
<line x1="67.5" y1="71.5" x2="108.4" y2="141.6" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M112.5 148.5 L104.3 142.7 L111.4 138.6 z" style="fill:var(--accent)"/><line x1="128.9" y1="156.5" x2="399.2" y2="120.5" style="stroke:var(--warn);stroke-width:2.6;fill:none"/><path d="M407.1 119.5 L398.6 124.7 L397.5 116.6 z" style="fill:var(--warn)"/><circle cx="62.0" cy="62.0" r="6" style="fill:var(--fg)"/><text x="62.0" y="48.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">合肥：访问者</text><circle cx="118.0" cy="158.0" r="6" style="fill:var(--accent)"/><text x="118.0" y="188.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">香港：Cloudflare 节点</text><circle cx="418.0" cy="118.0" r="6" style="fill:var(--warn)"/><text x="418.0" y="146.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">洛杉矶：源站</text><text x="100.0" y="108.0" font-size="15" text-anchor="start" style="fill:var(--accent)">1,099 km，来回 16 ms</text><text x="280.0" y="171.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">11,650 km，来回 171 ms</text>
</svg>
<figcaption>图 4　打开代理之后路分成两段：短的一段（蓝）16 ms，长的一段（橙）171 ms。访问者只和香港节点说话。</figcaption>
</figure>

### 重新算一次访问

先看最不利的情况：节点上什么副本都没有，三样东西全部要回源。

**握手**现在是和香港节点握，不用跨太平洋：TCP 16 ms，TLS 16 ms。

**每个请求**要走完两段路，再加上节点处理的 5 ms（也是示意）和源站处理的 40 ms：

$$
16 + 5 + 171 + 40 = 232\ \text{ms}
$$

节点到源站也需要连接，这里假设它平时就一直保持着（很多访问者共用），不用为你重新握手。

首页一个 232 ms，照片和留言并排一个 232 ms，加上两次握手：

$$
16 + 16 + 232 + 232 = 496\ \text{ms}
$$

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="打开代理后一次访问的时间线">
<rect x="86.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="106.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">和香港节点之间</text><rect x="228.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="248.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">节点去洛杉矶源站</text><line x1="86.0" y1="34.0" x2="86.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="86.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="182.5" y1="34.0" x2="182.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="182.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">200</text><line x1="279.0" y1="34.0" x2="279.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="279.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">400</text><line x1="375.5" y1="34.0" x2="375.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="375.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">600</text><line x1="472.0" y1="34.0" x2="472.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="472.0" y="232.0" font-size="13" text-anchor="end" style="fill:var(--muted)">800 ms</text><line x1="427.6" y1="34.0" x2="427.6" y2="238.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:3 4;fill:none"/><line x1="325.3" y1="34.0" x2="325.3" y2="238.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="76.0" y="57.5" font-size="15" text-anchor="end" font-weight="700" style="fill:var(--fg)">TCP 握手</text><rect x="86.0" y="42.0" width="7.7" height="22.0" rx="2" style="fill:var(--accent)"/><text x="100.7" y="58.0" font-size="14" text-anchor="start" font-weight="700" style="fill:var(--fg)">16 ms</text><text x="76.0" y="91.5" font-size="15" text-anchor="end" font-weight="700" style="fill:var(--fg)">TLS 握手</text><rect x="93.7" y="76.0" width="7.7" height="22.0" rx="2" style="fill:var(--accent)"/><text x="108.4" y="92.0" font-size="14" text-anchor="start" font-weight="700" style="fill:var(--fg)">16 ms</text><text x="76.0" y="125.5" font-size="15" text-anchor="end" style="fill:var(--fg)">首页</text><rect x="101.4" y="110.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><rect x="111.6" y="110.0" width="101.8" height="22.0" rx="2" style="fill:var(--warn)"/><text x="220.4" y="126.0" font-size="14" text-anchor="start" style="fill:var(--fg)">232 ms</text><text x="76.0" y="159.5" font-size="15" text-anchor="end" style="fill:var(--fg)">照片</text><rect x="213.4" y="144.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><rect x="223.5" y="144.0" width="101.8" height="22.0" rx="2" style="fill:var(--warn)"/><text x="332.3" y="160.0" font-size="14" text-anchor="start" style="fill:var(--fg)">232 ms</text><text x="76.0" y="193.5" font-size="15" text-anchor="end" style="fill:var(--fg)">留言</text><rect x="213.4" y="178.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><rect x="223.5" y="178.0" width="101.8" height="22.0" rx="2" style="fill:var(--warn)"/><text x="332.3" y="194.0" font-size="14" text-anchor="start" style="fill:var(--fg)">232 ms</text><text x="325.3" y="256.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--fg)">共 496 ms</text><text x="427.6" y="256.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">上一步 708 ms</text>
</svg>
<figcaption>图 5　两次握手从 157 ms 缩成 16 ms（左上角两小段蓝色）。每个请求反而长了一点，因为要在香港中转。</figcaption>
</figure>

<details class="pause"><summary>停一下：什么都没缓存，每个请求照样要去洛杉矶，路还更绕了，为什么反而快了 212 ms？</summary>

把变短的和变长的分开算。

变短的是两次握手。每次从 157 ms 变成 16 ms，省 $157 - 16 = 141$ ms，两次省 282 ms。

变长的是请求。每个从 197 ms 变成 232 ms，多 35 ms。首页一轮、照片和留言并排一轮，一共两轮，多 70 ms。

一减一加：$282 - 70 = 212$ ms，正好是 $708 - 496$。所以光是「就近握手」这一件事，就够抵掉绕路还有富余。

</details>

另外两个数没变：三个请求都回源了，源站还是每天 30,000 个请求，流量费也还是 \$2.39。

不过多了一个看不见的好处：别人查 `example.com` 只能查到 Cloudflare 的 IP，**源站的真实地址藏起来了**。想直接攻击你的服务器，得先知道它在哪。

### 节点有机会在三处做事

现在每个请求都要经过节点，节点就有机会在它去源站之前做点什么。依次有三站：

<figure class="fig">
<svg viewBox="0 0 480 350" role="img" aria-label="一个请求在节点上依次经过安全检查、Workers 和缓存">
<rect x="20.0" y="6.0" width="150.0" height="34.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="95.0" y="28.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">请求来了</text><rect x="8.0" y="58.0" width="464.0" height="214.0" rx="10" style="stroke:var(--accent);stroke-width:2;fill:none"/><text x="462.0" y="80.0" font-size="15" text-anchor="end" font-weight="700" style="fill:var(--accent)">Cloudflare 节点</text><line x1="95.0" y1="40.0" x2="95.0" y2="78.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M95.0 86.0 L90.9 76.9 L99.1 76.9 z" style="fill:var(--muted)"/><rect x="20.0" y="88.0" width="150.0" height="38.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="95.0" y="112.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">① 安全检查</text><line x1="172.0" y1="107.0" x2="198.0" y2="107.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M206.0 107.0 L196.9 111.1 L196.9 102.9 z" style="fill:var(--muted)"/><rect x="208.0" y="88.0" width="166.0" height="38.0" rx="7" style="stroke:var(--line);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><text x="291.0" y="112.5" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">恶意请求：拦下</text><text x="462.0" y="112.5" font-size="14.5" text-anchor="end" style="fill:var(--muted)">第 5 步</text><line x1="95.0" y1="126.0" x2="95.0" y2="140.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M95.0 148.0 L90.9 138.9 L99.1 138.9 z" style="fill:var(--muted)"/><rect x="20.0" y="150.0" width="150.0" height="38.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="95.0" y="174.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">② Workers</text><line x1="172.0" y1="169.0" x2="198.0" y2="169.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M206.0 169.0 L196.9 173.1 L196.9 164.9 z" style="fill:var(--muted)"/><rect x="208.0" y="150.0" width="166.0" height="38.0" rx="7" style="stroke:var(--line);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><text x="291.0" y="174.5" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">有代码接手：当场回答</text><text x="462.0" y="174.5" font-size="14.5" text-anchor="end" style="fill:var(--muted)">第 6 步</text><line x1="95.0" y1="188.0" x2="95.0" y2="202.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M95.0 210.0 L90.9 200.9 L99.1 200.9 z" style="fill:var(--muted)"/><rect x="20.0" y="212.0" width="150.0" height="38.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="95.0" y="236.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">③ 缓存</text><line x1="172.0" y1="231.0" x2="198.0" y2="231.0" style="stroke:var(--muted);stroke-width:1.8;fill:none"/><path d="M206.0 231.0 L196.9 235.1 L196.9 226.9 z" style="fill:var(--muted)"/><rect x="208.0" y="212.0" width="166.0" height="38.0" rx="7" style="stroke:var(--line);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><text x="291.0" y="236.5" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">有副本：直接返回</text><text x="462.0" y="236.5" font-size="14.5" text-anchor="end" style="fill:var(--muted)">第 3、4 步</text><line x1="95.0" y1="250.0" x2="95.0" y2="298.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M95.0 306.0 L90.9 296.9 L99.1 296.9 z" style="fill:var(--warn)"/><rect x="20.0" y="308.0" width="150.0" height="36.0" rx="7" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="95.0" y="331.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">源站</text><text x="182.0" y="331.0" font-size="15" text-anchor="start" style="fill:var(--warn)">三站都没办成的，才回源</text>
</svg>
<figcaption>图 6　请求从上往下走。虚线框是在节点上就结束的三种结局；只有三站都没办成的请求，才沿橙色箭头去源站。</figcaption>
</figure>

1. **安全检查**：看这个请求像不像攻击，像就拦下。
2. **Workers**：如果你在这里放了代码，就运行它。代码可以直接给出答案，也可以放请求继续往下走。
3. **缓存**：如果有存好的副本，直接返回。

三站都没办成，才回源。后面的每个模块，其实都是给这条路上的某一站加功能。我们先打开第三站，因为它最省事。

## 第 3 步：把照片存一份在节点上

第一位访问者要照片时，香港节点手里没有，只能去洛杉矶取。取回来之后，它顺手**存了一份副本**。这次叫**未命中**（MISS）。

第二位访问者再来要同一张照片，节点直接把副本给他，不用回源。这次叫**命中**（HIT）。

这件事在响应头里看得见（在浏览器里按 F12，打开「网络」面板，点一下照片那个请求）：

```
第一位访问者
  HTTP/2 200
  content-type: image/jpeg
  cf-cache-status: MISS
  cf-ray: 9b1f0c2e7a5d4c3b-HKG

35 s 之后，第二位访问者
  HTTP/2 200
  content-type: image/jpeg
  cf-cache-status: HIT
  age: 35
  cf-ray: 9b1f0d0a1c2e4f5a-HKG
```

`cf-cache-status` 是命中情况，`age` 是副本已经存了多少 s，`cf-ray` 末尾的三个字母是节点代号，`HKG` 就是香港。

命中时照片只要走一小段路：$16 + 5 = 21$ ms，原来是 232 ms。

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="照片被缓存后一次访问的时间线">
<rect x="86.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="106.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">和香港节点之间</text><rect x="228.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="248.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">节点去洛杉矶源站</text><line x1="86.0" y1="34.0" x2="86.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="86.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="182.5" y1="34.0" x2="182.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="182.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">200</text><line x1="279.0" y1="34.0" x2="279.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="279.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">400</text><line x1="375.5" y1="34.0" x2="375.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="375.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">600</text><line x1="472.0" y1="34.0" x2="472.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="472.0" y="232.0" font-size="13" text-anchor="end" style="fill:var(--muted)">800 ms</text><line x1="325.3" y1="34.0" x2="325.3" y2="238.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="76.0" y="57.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TCP 握手</text><rect x="86.0" y="42.0" width="7.7" height="22.0" rx="2" style="fill:var(--accent)"/><text x="100.7" y="58.0" font-size="14" text-anchor="start" style="fill:var(--fg)">16 ms</text><text x="76.0" y="91.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TLS 握手</text><rect x="93.7" y="76.0" width="7.7" height="22.0" rx="2" style="fill:var(--accent)"/><text x="108.4" y="92.0" font-size="14" text-anchor="start" style="fill:var(--fg)">16 ms</text><text x="76.0" y="125.5" font-size="15" text-anchor="end" style="fill:var(--fg)">首页</text><rect x="101.4" y="110.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><rect x="111.6" y="110.0" width="101.8" height="22.0" rx="2" style="fill:var(--warn)"/><text x="220.4" y="126.0" font-size="14" text-anchor="start" style="fill:var(--fg)">232 ms</text><text x="76.0" y="159.5" font-size="15" text-anchor="end" font-weight="700" style="fill:var(--fg)">照片</text><rect x="213.4" y="144.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><text x="230.5" y="160.0" font-size="14" text-anchor="start" font-weight="700" style="fill:var(--fg)">21 ms</text><text x="76.0" y="193.5" font-size="15" text-anchor="end" style="fill:var(--fg)">留言</text><rect x="213.4" y="178.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><rect x="223.5" y="178.0" width="101.8" height="22.0" rx="2" style="fill:var(--warn)"/><text x="332.3" y="194.0" font-size="14" text-anchor="start" style="fill:var(--fg)">232 ms</text><text x="325.3" y="256.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--fg)">共 496 ms</text>
</svg>
<figcaption>图 7　只有「照片」这一行变了：橙色那段消失，从 232 ms 变成 21 ms。总时间没变，因为还要等留言。</figcaption>
</figure>

照片在第 285 ms 就到了，比原来的 496 ms 早很多。但**整次访问还是 496 ms**，因为留言和照片同时出发，留言还是要 232 ms，得等慢的那个。并排做的事，缩短其中一件不一定让总时间变短，要看它是不是最慢的那件。

### 副本能放多久，源站还要接多少请求

如果源站没有特别说明，Cloudflare 对成功的响应默认存 120 min。这个时长和 DNS 记录的 TTL 是一个意思：到点作废。过期后，下一个来要的人触发一次回源，再存 120 min。一天有 $24 \times 60 = 1440$ min，所以一个节点一天最多为这张照片回源：

$$
\frac{1440}{120} = 12\ \text{次}
$$

（很久没人要的文件，节点会提前清掉腾地方。这张照片一天被要 10,000 次，轮不到它。）

10,000 次访问里只有 12 次要回源，**命中率**是：

$$
\frac{ 10{,}000 - 12 }{ 10{,}000 } = 99.88\%
$$

源站现在每天要接的是首页 10,000 个、留言 10,000 个、照片 12 个，一共 **20,012** 个，比原来少了三分之一。

流量降得更狠，因为照片最大。照片原来一个月流出 120 GB，现在只有 $30 \times 12 = 360$ 次回源，每次 400 KB，合计 0.144 GB。加上首页和留言的 6.6 GB，源站一个月只流出 6.744 GB，在免费的 100 GB 之内，流量费是 \$0。50 倍访问量时是 330.144 GB：

$$
(330.144 - 100) \times 0.09 \approx 20.71\ \text{美元}
$$

原来是 \$560.70。Cloudflare 的网站套餐是固定月费，从缓存发给访问者的流量不另外按量收费。这就是 **CDN**（内容分发网络）做的事：把内容搬到用户家门口。

有一条边界要知道：服务条款写明，免费版、Pro、Business 的缓存是给**网页**用的。拿它主要去发视频、大批图片或大文件，可能被限制，那种情况要用后面讲的 R2、Images、Stream。

<details class="pause"><summary>停一下：如果访问者不全在合肥，而是分散到 5 个不同的节点，照片一天最多回源几次？</summary>

每个节点各存各的副本，互相不知道。每个节点一天最多回源 12 次，5 个就是 $5 \times 12 = 60$ 次。

对每天 10,000 次访问来说还是很少。但节点越多、文件越冷门，这个数就越可观。所以 Cloudflare 还有一个叫 Tiered Cache 的功能：节点没有副本时，先去问一个「上级节点」，上级也没有才回源。这样不管有多少个节点，真正找到源站的只有上级那一处。

</details>

### 改了照片，访问者却还看到旧的

副本存着，就带来一个新问题：你在 10:30 换了一张照片，节点并不知道。它手里那份 10:00 存的副本要到 12:00 才过期，这中间来的人看到的都是旧照片。

<figure class="fig">
<svg viewBox="0 0 480 244" role="img" aria-label="缓存副本什么时候过期、清除缓存有什么用">
<text x="8.0" y="22.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">不管它</text><rect x="60.0" y="34.0" width="193.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:.24;stroke:var(--muted);stroke-width:1.4"/><text x="158.0" y="52.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">返回旧照片</text><rect x="256.0" y="34.0" width="193.0" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:.24;stroke:var(--ok);stroke-width:1.4"/><text x="354.0" y="52.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">返回新照片</text><line x1="60.0" y1="84.0" x2="60.0" y2="71.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M60.0 63.0 L64.1 72.1 L55.9 72.1 z" style="fill:var(--warn)"/><text x="60.0" y="100.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">回源</text><line x1="256.0" y1="84.0" x2="256.0" y2="71.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M256.0 63.0 L260.1 72.1 L251.9 72.1 z" style="fill:var(--warn)"/><text x="256.0" y="100.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">过期，回源</text><text x="8.0" y="132.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">点了 Purge</text><rect x="60.0" y="144.0" width="46.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:.24;stroke:var(--muted);stroke-width:1.4"/><text x="84.5" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">旧</text><rect x="109.0" y="144.0" width="193.0" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:.24;stroke:var(--ok);stroke-width:1.4"/><text x="207.0" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">返回新照片</text><rect x="305.0" y="144.0" width="144.0" height="26.0" rx="3" style="fill:var(--ok);fill-opacity:.24;stroke:var(--ok);stroke-width:1.4"/><text x="378.5" y="162.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">返回新照片</text><line x1="60.0" y1="194.0" x2="60.0" y2="181.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M60.0 173.0 L64.1 182.1 L55.9 182.1 z" style="fill:var(--warn)"/><text x="60.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">回源</text><line x1="109.0" y1="194.0" x2="109.0" y2="181.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M109.0 173.0 L113.1 182.1 L104.9 182.1 z" style="fill:var(--warn)"/><text x="109.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">回源</text><line x1="305.0" y1="194.0" x2="305.0" y2="181.0" style="stroke:var(--warn);stroke-width:2;fill:none"/><path d="M305.0 173.0 L309.1 182.1 L300.9 182.1 z" style="fill:var(--warn)"/><text x="305.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">过期，回源</text><line x1="109.0" y1="26.0" x2="109.0" y2="172.0" style="stroke:var(--fg);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><text x="117.0" y="24.0" font-size="14" text-anchor="start" style="fill:var(--fg)">10:30 你换了照片</text><text x="60.0" y="236.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">10:00</text><text x="158.0" y="236.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">11:00</text><text x="256.0" y="236.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">12:00</text><text x="354.0" y="236.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">13:00</text><text x="452.0" y="236.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">14:00</text>
</svg>
<figcaption>图 8　一个节点上那份照片的一生。副本存 120 min；中途换了照片，节点并不知道，要等过期，或者你主动清除。</figcaption>
</figure>

两种办法：

- **清除缓存**（Purge Cache）：在后台告诉 Cloudflare「把 `/photo.jpg` 的副本扔掉」，下一个来的人就会触发回源，拿到新的。免费版也能按网址清除。
- **换个文件名**：新照片叫 `photo-v2.jpg`。对缓存来说这是一个没见过的地址，自然会回源去取。很多前端工具打包时给文件名加一串哈希（Git 那一讲见过的那种指纹），就是这个用意。

要注意清除的是**节点上**的副本。访问者自己的浏览器可能也存了一份，那份清不到，得让他强制刷新。

## 第 4 步：让首页也进缓存

照片是自动进缓存的，首页却没有。因为 Cloudflare 默认**按文件扩展名**决定存不存：图片、CSS、JS、字体、PDF 这类会存，HTML 和 JSON 不存。

为什么 HTML 默认不存？因为很多网站的 HTML 是因人而异的。假如页面上写着「你好，小王」，存下来之后发给下一位访问者，小李就会看到小王的页面。

我们的首页谁来看都一样，可以放心存。做法是写一条 **Cache Rule**：

```
当  网址路径 等于 /
则  可以缓存，存 120 min
```

首页从 232 ms 变成 21 ms。它一到手，照片和留言就能出发，所以后面的事也整体提前了：

$$
16 + 16 + 21 + 232 = 285\ \text{ms}
$$

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="首页也被缓存后一次访问的时间线">
<rect x="86.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="106.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">和香港节点之间</text><rect x="228.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="248.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">节点去洛杉矶源站</text><line x1="86.0" y1="34.0" x2="86.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="86.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="182.5" y1="34.0" x2="182.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="182.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">200</text><line x1="279.0" y1="34.0" x2="279.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="279.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">400</text><line x1="375.5" y1="34.0" x2="375.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="375.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">600</text><line x1="472.0" y1="34.0" x2="472.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="472.0" y="232.0" font-size="13" text-anchor="end" style="fill:var(--muted)">800 ms</text><line x1="325.3" y1="34.0" x2="325.3" y2="238.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:3 4;fill:none"/><line x1="223.5" y1="34.0" x2="223.5" y2="238.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="76.0" y="57.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TCP 握手</text><rect x="86.0" y="42.0" width="7.7" height="22.0" rx="2" style="fill:var(--accent)"/><text x="100.7" y="58.0" font-size="14" text-anchor="start" style="fill:var(--fg)">16 ms</text><text x="76.0" y="91.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TLS 握手</text><rect x="93.7" y="76.0" width="7.7" height="22.0" rx="2" style="fill:var(--accent)"/><text x="108.4" y="92.0" font-size="14" text-anchor="start" style="fill:var(--fg)">16 ms</text><text x="76.0" y="125.5" font-size="15" text-anchor="end" font-weight="700" style="fill:var(--fg)">首页</text><rect x="101.4" y="110.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><text x="118.6" y="126.0" font-size="14" text-anchor="start" font-weight="700" style="fill:var(--fg)">21 ms</text><text x="76.0" y="159.5" font-size="15" text-anchor="end" style="fill:var(--fg)">照片</text><rect x="111.6" y="144.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><text x="128.7" y="160.0" font-size="14" text-anchor="start" style="fill:var(--fg)">21 ms</text><text x="76.0" y="193.5" font-size="15" text-anchor="end" style="fill:var(--fg)">留言</text><rect x="111.6" y="178.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><rect x="121.7" y="178.0" width="101.8" height="22.0" rx="2" style="fill:var(--warn)"/><text x="230.5" y="194.0" font-size="14" text-anchor="start" style="fill:var(--fg)">232 ms</text><text x="223.5" y="256.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--fg)">共 285 ms</text><text x="325.3" y="256.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">上一步 496 ms</text>
</svg>
<figcaption>图 9　「首页」这一行也没有橙色了，后面的照片和留言因此提前 211 ms 出发。只剩留言还要跨太平洋。</figcaption>
</figure>

源站每天只剩留言 10,000 个、首页和照片各 12 个，一共 **10,024** 个。一个月流出 0.751 GB；50 倍访问量时是 30.151 GB，也在免费的 100 GB 之内。两种情况的流量费都是 \$0。

购物车、个人主页、登录后的页面**不要**这样设。拿不准的时候，就让它保持默认的不缓存。

## 第 5 步：加一条防护规则

网站还有第四个地址：`/api/post`，访问者在这里提交新留言。有人写了个脚本，对着它每 1 s 发 20 条垃圾留言，持续 60 s，一共 $20 \times 60 = 1{,}200$ 个请求。

缓存帮不上忙，每条留言内容都不同，也不该存。这 1,200 个请求会全部到达源站，写进数据库。

于是打开第一站「安全检查」，加一条**限流规则**（Rate Limiting）：

```
当  网址路径 等于 /api/post
且  同一个 IP 在 10 s 内超过 10 个请求
则  拦下它，持续 10 s
```

跟着时间走一遍。脚本每 1 s 发 20 个，所以前 10 个只用了 0.5 s，都放过。第 11 个来的时候超了，规则触发，接下来 10 s 的请求全部在香港拦下。到 10.5 s 解封，再放过 10 个，再拦 10 s……放过的时刻是 0、10.5、21、31.5、42、52.5 s，一共 6 批：

$$
6 \times 10 = 60\ \text{个}，\qquad \frac{ 60 }{1200} = 5\%
$$

<figure class="fig">
<svg viewBox="0 0 480 156" role="img" aria-label="限流规则下，60 s 的攻击里有哪些请求被放过">
<text x="24.0" y="20.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--warn)">没有规则：1,200 个全部到达源站</text><rect x="24.0" y="30.0" width="432.0" height="28.0" rx="3" style="fill:var(--warn)"/><text x="24.0" y="92.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">有规则：只放过 6 批，每批 10 个</text><rect x="24.0" y="102.0" width="432.0" height="28.0" rx="3" style="fill:var(--line)"/><rect x="24.0" y="102.0" width="3.6" height="28.0" rx="1" style="fill:var(--warn)"/><text x="25.8" y="148.0" font-size="13" text-anchor="middle" style="fill:var(--warn)">0</text><rect x="99.6" y="102.0" width="3.6" height="28.0" rx="1" style="fill:var(--warn)"/><text x="101.4" y="148.0" font-size="13" text-anchor="middle" style="fill:var(--warn)">10.5</text><rect x="175.2" y="102.0" width="3.6" height="28.0" rx="1" style="fill:var(--warn)"/><text x="177.0" y="148.0" font-size="13" text-anchor="middle" style="fill:var(--warn)">21</text><rect x="250.8" y="102.0" width="3.6" height="28.0" rx="1" style="fill:var(--warn)"/><text x="252.6" y="148.0" font-size="13" text-anchor="middle" style="fill:var(--warn)">31.5</text><rect x="326.4" y="102.0" width="3.6" height="28.0" rx="1" style="fill:var(--warn)"/><text x="328.2" y="148.0" font-size="13" text-anchor="middle" style="fill:var(--warn)">42</text><rect x="402.0" y="102.0" width="3.6" height="28.0" rx="1" style="fill:var(--warn)"/><text x="403.8" y="148.0" font-size="13" text-anchor="middle" style="fill:var(--warn)">52.5</text><text x="63.8" y="121.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">拦 10 s</text><text x="139.4" y="121.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">拦 10 s</text><text x="215.0" y="121.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">拦 10 s</text><text x="290.6" y="121.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">拦 10 s</text><text x="366.2" y="121.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">拦 10 s</text><text x="456.0" y="148.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">60 s</text>
</svg>
<figcaption>图 10　横轴是攻击开始后的时间。橙色是到达源站的请求：有了规则之后只剩 6 条细缝，共 60 个。</figcaption>
</figure>

真实的计数会有延迟，官方文档说可能到几秒，所以实际漏过去的会比 60 个多一些。限流的目的是把洪水压成细流，不是精确数到 10。

对正常访问者来说什么都没变：他打开一次首页，等的还是 285 ms。防护规则不让网站变快，它保证网站在被打的时候还活着。

<details class="pause"><summary>停一下：如果把规则写在取留言的 /api/messages 上，一个机房里 40 名学生同时打开网站，会发生什么？</summary>

网络那一讲说过 NAT：一个机房、一个家庭里的设备，出门时共用**同一个公网 IP**。在 Cloudflare 看来，这 40 名学生是「同一个 IP」。

40 个人各打开一次首页，就有 40 个 `/api/messages` 请求在几秒之内从同一个 IP 发来，超过了 10 个。于是前 10 个人看到留言，后面 30 个人被拦下。

所以限流要写在**正常人不会频繁触发**的地址上，比如提交留言、登录、发验证码，而且门槛要给「很多人共用一个 IP」留余地。

</details>

## 第 6 步：把留言接口搬到节点上

现在一次访问 285 ms，其中 232 ms 花在留言上，这 232 ms 里又有 171 ms 是在跨太平洋。缓存用不上，因为留言要现查。那就换个思路：不搬内容，**搬程序**。

**Workers** 就是干这个的。你写一个函数交给 Cloudflare，它在全球每个节点上都备着；请求到了哪个节点，就在哪个节点上运行，不经过你的服务器。这种「自己不管服务器、只交一个函数」的做法叫 **Serverless**。

节点怎么知道哪些请求该交给它？你再填一条**路由**：凡是 `example.com/api/messages` 的请求，都交给这个 Worker。首页和照片不在这条路由里，照旧走缓存。

程序搬走了，数据也得跟着搬。**D1** 是 Cloudflare 提供的数据库，用上一讲学过的 SQL 查询，和服务器上常用的数据库用法相近。它和 Workers 不同，主库只有一处，不是每个节点都有。你建库时可以指定大致的区域（比如亚太），具体在哪个城市由 Cloudflare 定。这里假设在东京。

取留言的接口搬过去之后，代码是这样：

```js
export default {
  async fetch(request, env) {
    // env.DB 就是那个 D1 数据库
    const { results } = await env.DB
      .prepare(`SELECT name, body
                FROM messages
                ORDER BY id DESC LIMIT 20`)
      .all();
    return Response.json(results);
  },
};
```

中间那句 SQL 就是上一讲取「最新的两条」的那一句，只是把 2 换成了 20：从 `messages` 表里取名字和内容，按编号从新到旧排，只要前 20 条。

浏览器收到的和以前一模一样（这里只列前两条）：

```json
[
  {"name": "阿敏", "body": "等更新"},
  {"name": "小陈", "body": "周末去过了，很值"}
]
```

路线变成了合肥 → 香港 → 东京：

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="留言请求只到香港和东京">
<line x1="67.5" y1="71.5" x2="108.4" y2="141.6" style="stroke:var(--accent);stroke-width:2.6;fill:none"/><path d="M112.5 148.5 L104.3 142.7 L111.4 138.6 z" style="fill:var(--accent)"/><line x1="126.9" y1="151.5" x2="216.7" y2="85.3" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><path d="M223.1 80.5 L218.2 89.2 L213.4 82.7 z" style="fill:var(--ok)"/><circle cx="62.0" cy="62.0" r="6" style="fill:var(--fg)"/><text x="62.0" y="48.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">合肥：访问者</text><circle cx="118.0" cy="158.0" r="6" style="fill:var(--accent)"/><text x="118.0" y="188.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">香港：运行 Worker</text><circle cx="232.0" cy="74.0" r="6" style="fill:var(--ok)"/><text x="232.0" y="60.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--ok)">东京：D1 数据库</text><circle cx="418.0" cy="118.0" r="6" style="fill:var(--line)"/><text x="418.0" y="146.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">洛杉矶：不用去了</text><text x="62.0" y="116.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">16 ms</text><text x="196.0" y="134.0" font-size="15" text-anchor="start" style="fill:var(--ok)">2,879 km，来回 42 ms</text>
</svg>
<figcaption>图 11　取留言的路：合肥到香港，香港的 Worker 去东京查数据库。最长的那段跨太平洋的路没有了。</figcaption>
</figure>

香港到东京 2,879 km，来回 42 ms。查数据库算 5 ms（示意）。取一次留言：

$$
16 + 5 + 42 + 5 = 68\ \text{ms}
$$

原来是 232 ms。整次访问：

$$
16 + 16 + 21 + 68 = 121\ \text{ms}
$$

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="留言接口搬到 Workers 后一次访问的时间线">
<rect x="86.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="106.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">和香港节点之间</text><rect x="228.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok)"/><text x="248.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">节点去东京 D1</text><line x1="86.0" y1="34.0" x2="86.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="86.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="182.5" y1="34.0" x2="182.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="182.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">200</text><line x1="279.0" y1="34.0" x2="279.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="279.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">400</text><line x1="375.5" y1="34.0" x2="375.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="375.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">600</text><line x1="472.0" y1="34.0" x2="472.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="472.0" y="232.0" font-size="13" text-anchor="end" style="fill:var(--muted)">800 ms</text><line x1="223.5" y1="34.0" x2="223.5" y2="238.0" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:3 4;fill:none"/><line x1="144.4" y1="34.0" x2="144.4" y2="238.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="76.0" y="57.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TCP 握手</text><rect x="86.0" y="42.0" width="7.7" height="22.0" rx="2" style="fill:var(--accent)"/><text x="151.4" y="58.0" font-size="14" text-anchor="start" style="fill:var(--fg)">16 ms</text><text x="76.0" y="91.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TLS 握手</text><rect x="93.7" y="76.0" width="7.7" height="22.0" rx="2" style="fill:var(--accent)"/><text x="151.4" y="92.0" font-size="14" text-anchor="start" style="fill:var(--fg)">16 ms</text><text x="76.0" y="125.5" font-size="15" text-anchor="end" style="fill:var(--fg)">首页</text><rect x="101.4" y="110.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><text x="151.4" y="126.0" font-size="14" text-anchor="start" style="fill:var(--fg)">21 ms</text><text x="76.0" y="159.5" font-size="15" text-anchor="end" style="fill:var(--fg)">照片</text><rect x="111.6" y="144.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><text x="151.4" y="160.0" font-size="14" text-anchor="start" style="fill:var(--fg)">21 ms</text><text x="76.0" y="193.5" font-size="15" text-anchor="end" font-weight="700" style="fill:var(--fg)">留言</text><rect x="111.6" y="178.0" width="10.1" height="22.0" rx="2" style="fill:var(--accent)"/><rect x="121.7" y="178.0" width="22.7" height="22.0" rx="2" style="fill:var(--ok)"/><text x="151.4" y="194.0" font-size="14" text-anchor="start" font-weight="700" style="fill:var(--fg)">68 ms</text><text x="144.4" y="256.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--fg)">共 121 ms</text><text x="236.4" y="256.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">上一步 285 ms</text>
</svg>
<figcaption>图 12　留言那一行的橙色换成了绿色：不再去洛杉矶，只去东京的数据库。整次访问 121 ms。</figcaption>
</figure>

源站每天只剩首页和照片的 24 次回源。再往前走半步，把剩下的也搬走：

- 首页和照片这两个文件，可以跟 Worker 一起上传，叫**静态资源**（static assets），由节点直接给出。
- 提交留言的 `/api/post`，也照样写成 Worker 里的一段代码，往 D1 里写。

这样源站一个请求都收不到，**那台洛杉矶的服务器可以退租了**。

### 这一步花多少钱

Workers 免费版每天能处理 100,000 个请求。我们每天 10,000 个留言请求，够用；取静态文件不计入请求数。

D1 按「读了多少行」计。`id` 是这张表的主键，数据库能直接从最后一条往回数，所以一次只读 20 行（要是按一个没建索引的列来排，就得先把整张表读一遍，每一行都算，上一讲算过这笔账）。一天 $10{,}000 \times 20 = 200{,}000$ 行，是免费额度 5,000,000 行的 4%。所以现在的费用是 **\$0**。

访问量涨到 50 倍，每天 500,000 个请求，超过了免费额度，要换付费版，每月 \$5 起。一个月 15 M 个请求（M 是百万）：

- 请求：付费版含 10 M 个，超出的 5 M 个每 M 个 \$0.30，合 $5 \times 0.30 = 1.50$ 美元。
- CPU 时间，也就是代码真正在运算的时间，等数据库的时间不算：按官方给的平均值，每个请求用 2.2 ms，一共 $15 \times 2.2 = 33$ M ms。含 30 M ms，超出 3 M ms，每 M ms \$0.02，合 0.06 美元。
- D1：读 300 M 行，付费版含 25,000 M 行，不用加钱。

$$
5 + 1.50 + 0.06 = 6.56\ \text{美元}
$$

同样的访问量，没有 Cloudflare 时光流量费就要 \$560.70，另外还要租服务器。

<details class="pause"><summary>停一下：留言列表改成每 10 s 自动刷新一次，每个访问者平均停留 1 min，免费版每天最多撑住多少次访问？</summary>

打开时取 1 次，之后 1 min 内每 10 s 再取 1 次，是 6 次，一次访问一共 $1 + 6 = 7$ 个 Workers 请求。

$100{,}000 \div 7 \approx 14{,}285.7$，所以最多撑住 14,285 次访问。原来能撑 100,000 次，一个「自动刷新」就让它缩到七分之一。

所以按请求数计费时，要先想清楚页面会自己发多少请求。这种「一有新内容就通知大家」的需求，后面会看到更合适的 Durable Objects：保持一条连接，有新留言才推送。

</details>

## 六步放在一起

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="每一步的等待时间与源站请求数">
<text x="140.0" y="20.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--accent)">一次访问等多久</text><text x="312.0" y="20.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--warn)">源站每天收到的请求</text><text x="132.0" y="49.0" font-size="14" text-anchor="end" style="fill:var(--fg)">0 没有 Cloudflare</text><rect x="140.0" y="32.0" width="104.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="250.0" y="49.0" font-size="14" text-anchor="start" style="fill:var(--fg)">708 ms</text><rect x="312.0" y="32.0" width="104.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="422.0" y="49.0" font-size="14" text-anchor="start" style="fill:var(--fg)">30,000</text><text x="132.0" y="83.0" font-size="14" text-anchor="end" style="fill:var(--fg)">1 只用 DNS</text><rect x="140.0" y="66.0" width="104.0" height="22.0" rx="3" style="fill:var(--accent)"/><text x="250.0" y="83.0" font-size="14" text-anchor="start" style="fill:var(--fg)">708 ms</text><rect x="312.0" y="66.0" width="104.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="422.0" y="83.0" font-size="14" text-anchor="start" style="fill:var(--fg)">30,000</text><text x="132.0" y="117.0" font-size="14" text-anchor="end" style="fill:var(--fg)">2 打开代理</text><rect x="140.0" y="100.0" width="72.9" height="22.0" rx="3" style="fill:var(--accent)"/><text x="218.9" y="117.0" font-size="14" text-anchor="start" style="fill:var(--fg)">496 ms</text><rect x="312.0" y="100.0" width="104.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="422.0" y="117.0" font-size="14" text-anchor="start" style="fill:var(--fg)">30,000</text><text x="132.0" y="151.0" font-size="14" text-anchor="end" style="fill:var(--fg)">3 缓存照片</text><rect x="140.0" y="134.0" width="72.9" height="22.0" rx="3" style="fill:var(--accent)"/><text x="218.9" y="151.0" font-size="14" text-anchor="start" style="fill:var(--fg)">496 ms</text><rect x="312.0" y="134.0" width="69.4" height="22.0" rx="3" style="fill:var(--warn)"/><text x="387.4" y="151.0" font-size="14" text-anchor="start" style="fill:var(--fg)">20,012</text><text x="132.0" y="185.0" font-size="14" text-anchor="end" style="fill:var(--fg)">4 缓存首页</text><rect x="140.0" y="168.0" width="41.9" height="22.0" rx="3" style="fill:var(--accent)"/><text x="187.9" y="185.0" font-size="14" text-anchor="start" style="fill:var(--fg)">285 ms</text><rect x="312.0" y="168.0" width="34.7" height="22.0" rx="3" style="fill:var(--warn)"/><text x="352.7" y="185.0" font-size="14" text-anchor="start" style="fill:var(--fg)">10,024</text><text x="132.0" y="219.0" font-size="14" text-anchor="end" style="fill:var(--fg)">6 留言搬到 Worker</text><rect x="140.0" y="202.0" width="17.8" height="22.0" rx="3" style="fill:var(--accent)"/><text x="163.8" y="219.0" font-size="14" text-anchor="start" style="fill:var(--fg)">121 ms</text><rect x="312.0" y="202.0" width="1.0" height="22.0" rx="3" style="fill:var(--warn)"/><text x="318.1" y="219.0" font-size="14" text-anchor="start" style="fill:var(--fg)">24</text>
</svg>
<figcaption>图 13　左边是访问者等的时间，右边是源站每天要接的请求。第 5 步的防护规则不影响正常访问者，所以没有单列。</figcaption>
</figure>

| 步骤 | 加了什么 | 等多久 | 源站每天的请求 | 每月费用 | 访问量 50 倍时 |
| --- | --- | --- | --- | --- | --- |
| 0 | 没有 Cloudflare | 708 ms | 30,000 | \$2.39 | \$560.70 |
| 1 | DNS（灰色云） | 708 ms | 30,000 | \$2.39 | \$560.70 |
| 2 | 代理（橙色云） | 496 ms | 30,000 | \$2.39 | \$560.70 |
| 3 | 缓存照片 | 496 ms | 20,012 | \$0 | \$20.71 |
| 4 | 缓存首页 | 285 ms | 10,024 | \$0 | \$0 |
| 5 | 限流规则 | 285 ms | 10,024 | \$0 | \$0 |
| 6 | Workers + D1 | 121 ms | 24 | \$0 | \$6.56 |

费用在第 0–5 步是源站的流量费，第 6 步是 Workers 和 D1 的费用，服务器的租金都没有算进去。时间是按「访问者到香港节点、照片和首页命中缓存」推算的，不是实测。

从 708 ms 到 121 ms，等待时间只剩原来的 17%，靠的是三招：

- **就近**：握手在近处做（第 2 步）。
- **不去**：已经有副本的，不再回源（第 3、4 步）。
- **搬过来**：非现算不可的，把程序和数据挪近（第 6 步）。

下面按五大类，把每一类的模块过一遍。已经见过的只提一句，没见过的多说几句。价格、额度和产品名都是 2026-12-28 查的官方页面，这些东西变得快，用之前再看一眼。

## 一、网络与性能：让网站更快

这一类解决一个问题：让访问者更快、更稳地拿到内容。DNS 是入口，缓存是主力，其余是锦上添花。

| 模块 | 解决什么问题 | 一句话原理 | 谁能用 |
| --- | --- | --- | --- |
| DNS | 把域名翻译成 IP | 第 1 步。灰色云只解析，橙色云走代理 | 免费 |
| CDN 与缓存 | 源站远、流量贵 | 第 3、4 步。静态文件自动存，HTML 用 Cache Rules 打开 | 免费 |
| Purge Cache | 改了内容，访问者还看到旧的 | 把节点上的副本扔掉 | 免费 |
| Tiered Cache | 节点太多，各自回源 | 没有副本时先问上级节点。现在和下一项一起归入 Smart Shield | 所有套餐可开 |
| Argo Smart Routing | 节点回源的路拥堵 | 实时挑当前最快的一条路 | 付费 |
| Load Balancing | 一台服务器挂了，站就挂了 | 在多个源站之间分流，健康检查失败自动切换 | 付费 |
| Speed 设置 | 前端资源太大、太慢 | HTTP/3、Early Hints（所有套餐）；图片压缩 Polish（Pro 起） | 多数是一键开关 |
| Registrar | 域名续费被加价 | 按注册局的成本价卖域名，不加价 | 所有人 |

其中几个放回我们的例子里看：

- **Argo** 缩短的是香港到洛杉矶那一段。假如它找到一条不那么绕的路，绕远系数从 1.5 降到 1.3，这一段就从 171 ms 变成 148 ms（示意）。只有必须回源的请求多，它才值得买；走到第 4 步，每次访问只剩一个回源请求了。
- **Load Balancing** 要求你至少有两台源站，比如洛杉矶一台、东京一台。Cloudflare 每隔一段时间去探一下，洛杉矶没反应，就把请求都送到东京。
- **HTTP/3** 在网络那一讲见过：它把 TCP 和 TLS 两次握手合成一次。访问者离香港近，一次握手 16 ms，省下的就是这 16 ms；要是直连洛杉矶，能省 157 ms。
- **Early Hints** 是在源站还在准备首页时，节点先告诉浏览器「你等会儿要用到这张照片」，浏览器就能提前去取，不用干等首页到手。

小结：DNS 决定流量进不进 Cloudflare，缓存决定多少请求不必回源。个人项目用免费的 DNS + 缓存就够了。

## 二、应用安全：让网站不被打

网站一公开，就会遇到三类威胁：用**流量**压垮你（DDoS）、用**恶意内容**攻破你（上一讲的 SQL 注入；还有 XSS：往页面里塞恶意脚本）、用**机器人**薅羊毛（刷接口、抓数据、拿泄露的密码挨个试登录）。模块正好对应这三层。

| 威胁 | 模块 | 做什么 | 免费版 |
| --- | --- | --- | --- |
| 流量 | DDoS 防护 | 自动识别并吸收大流量攻击，不限量、不另外收费 | 有 |
| 流量 | Rate Limiting | 第 5 步。限制同一个 IP 的请求频率 | 1 条规则，窗口固定 10 s |
| 内容 | WAF（Web 应用防火墙） | 按规则检查请求内容，拦下攻击；可以自己写规则 | 5 条自定义规则 + 一套基础的托管规则；完整的托管规则集从 Pro 起 |
| 内容 | SSL/TLS | 发放 HTTPS 证书并自动续期，加密传输 | 有 |
| 机器人 | Bot Management | 区分好机器人（搜索引擎）和坏机器人（爬虫、刷单） | 简化版 Bot Fight Mode |
| 机器人 | Turnstile | 代替图片验证码的人机验证，多数人不用点任何东西 | 有，不用 Cloudflare 代理的网站也能装 |

第一站「安全检查」里，这些模块按固定次序过一遍：DDoS 防护 → 你写的自定义规则 → 限流 → 托管规则 → 机器人检查。前面任何一关拦下，后面的就不用看了，源站更不会知道。（排在最后的是 Pro 起才有的 Super Bot Fight Mode；免费版的 Bot Fight Mode 单独运行，不在这个次序里。）

### WAF 规则长什么样

一条规则就是「当……则……」：条件写成一行表达式，再选一个动作。三个常见的例子：

**只让中国和美国的 IP 访问后台。** 动作选「拦下」：

```
http.request.uri.path contains "/admin"
  and not ip.src.country in {"CN" "US"}
```

**自称 Googlebot、但没通过验证的，拦下。** `cf.client.bot` 的意思是「Cloudflare 核实过的好机器人」：

```
http.user_agent contains "Googlebot"
  and not cf.client.bot
```

**保护登录接口。** 动作选「托管质询」（Managed Challenge）：可疑的人先过一道验证，正常人几乎无感：

```
http.request.uri.path eq "/login"
```

「托管规则」是 Cloudflare 的安全团队替你写好、持续更新的规则，用来认出各种攻击写法。比如有人在留言框里填 `'); DROP TABLE messages; --`，想让数据库把这段文字当命令执行、删掉整张表，这就是 SQL 注入，完整的托管规则集里就有专门认这类写法的规则。不过规则是外面的一层网，你自己的代码也要用上一讲的参数化查询，不能只靠它。

### SSL/TLS 的几种模式：新手最常踩的坑

打开代理之后，路分成了两段，于是「加密」也要分两段说：访问者到 Cloudflare 加不加密，Cloudflare 到源站加不加密。`https` 是加密的，`http` 不加密，叫明文。

加密之外还有一问：对方是不是真的？这靠**证书**：由公认的机构签发，证明「这台服务器确实是 `example.com`」。没有证书，或者有证书却不去查，就可能是在和一个冒充者加密通话。

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="SSL 四种模式下两段路各自是否加密">
<text x="132.0" y="20.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--fg)">访问者</text><text x="286.0" y="20.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--accent)">Cloudflare</text><text x="440.0" y="20.0" font-size="15" text-anchor="middle" font-weight="700" style="fill:var(--warn)">源站</text><text x="6.0" y="63.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">Off</text><line x1="141.0" y1="58.0" x2="277.0" y2="58.0" style="stroke:var(--muted);stroke-width:2.4;stroke-dasharray:5 5;fill:none"/><text x="209.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">明文</text><line x1="295.0" y1="58.0" x2="431.0" y2="58.0" style="stroke:var(--muted);stroke-width:2.4;stroke-dasharray:5 5;fill:none"/><text x="363.0" y="49.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">明文</text><circle cx="132.0" cy="58.0" r="5" style="fill:var(--fg)"/><circle cx="286.0" cy="58.0" r="5" style="fill:var(--accent)"/><circle cx="440.0" cy="58.0" r="5" style="fill:var(--warn)"/><text x="6.0" y="109.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">Flexible</text><line x1="141.0" y1="104.0" x2="277.0" y2="104.0" style="stroke:var(--ok);stroke-width:4;fill:none"/><text x="209.0" y="95.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">加密</text><line x1="295.0" y1="104.0" x2="431.0" y2="104.0" style="stroke:var(--muted);stroke-width:2.4;stroke-dasharray:5 5;fill:none"/><text x="363.0" y="95.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">明文</text><circle cx="132.0" cy="104.0" r="5" style="fill:var(--fg)"/><circle cx="286.0" cy="104.0" r="5" style="fill:var(--accent)"/><circle cx="440.0" cy="104.0" r="5" style="fill:var(--warn)"/><text x="6.0" y="155.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">Full</text><line x1="141.0" y1="150.0" x2="277.0" y2="150.0" style="stroke:var(--ok);stroke-width:4;fill:none"/><text x="209.0" y="141.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">加密</text><line x1="295.0" y1="150.0" x2="431.0" y2="150.0" style="stroke:var(--ok);stroke-width:2.4;fill:none"/><text x="363.0" y="141.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">加密，不查证书</text><circle cx="132.0" cy="150.0" r="5" style="fill:var(--fg)"/><circle cx="286.0" cy="150.0" r="5" style="fill:var(--accent)"/><circle cx="440.0" cy="150.0" r="5" style="fill:var(--warn)"/><text x="6.0" y="201.0" font-size="15" text-anchor="start" font-weight="700" style="fill:var(--fg)">Full (strict)</text><line x1="141.0" y1="196.0" x2="277.0" y2="196.0" style="stroke:var(--ok);stroke-width:4;fill:none"/><text x="209.0" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">加密</text><line x1="295.0" y1="196.0" x2="431.0" y2="196.0" style="stroke:var(--ok);stroke-width:4;fill:none"/><text x="363.0" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--ok)">加密，查证书</text><circle cx="132.0" cy="196.0" r="5" style="fill:var(--fg)"/><circle cx="286.0" cy="196.0" r="5" style="fill:var(--accent)"/><circle cx="440.0" cy="196.0" r="5" style="fill:var(--warn)"/>
</svg>
<figcaption>图 14　一次访问有两段路，每种模式就是对这两段路的四种安排。绿色实线是加密，灰色虚线是明文。</figcaption>
</figure>

| 模式 | 什么时候用 |
| --- | --- |
| Off | 不建议 |
| Flexible | 源站装不了证书时的临时办法。浏览器显示小锁，但后半段是明文；还容易引起下面说的循环 |
| Full | 源站用自己签的证书。加密了，但不验证对方是不是真的源站 |
| Full (strict) | **推荐**。加密并且验证。证书可以用 Cloudflare 免费发的 Origin CA |

新加的域名默认是「自动」：Cloudflare 定期检测源站，能升级到更安全的模式就分步升上去，不会往下降。手动选了某个模式，自动升级就停了。

下面是新手最常遇到的一个错误：源站设置了「凡是 http 来的，都让他改用 https」，Cloudflare 这边却选了 Flexible。跟着请求走一圈：

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="Flexible 模式遇到强制 HTTPS 的源站时的重定向循环">
<rect x="12.0" y="6.0" width="96.0" height="32.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="60.0" y="27.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">浏览器</text><line x1="60.0" y1="38.0" x2="60.0" y2="262.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="198.0" y="6.0" width="96.0" height="32.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="246.0" y="27.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">香港节点</text><line x1="246.0" y1="38.0" x2="246.0" y2="262.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="372.0" y="6.0" width="96.0" height="32.0" rx="7" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="420.0" y="27.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">源站</text><line x1="420.0" y1="38.0" x2="420.0" y2="262.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="65.0" y1="76.0" x2="233.0" y2="76.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M241.0 76.0 L231.9 80.1 L231.9 71.9 z" style="fill:var(--fg)"/><text x="153.0" y="67.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">① 我要 https 版的首页</text><text x="153.0" y="94.0" font-size="13.5" text-anchor="middle" style="fill:var(--muted)">加密</text><line x1="251.0" y1="122.0" x2="407.0" y2="122.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M415.0 122.0 L405.9 126.1 L405.9 117.9 z" style="fill:var(--accent)"/><text x="333.0" y="113.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">② 我要 http 版的首页</text><text x="333.0" y="140.0" font-size="13.5" text-anchor="middle" style="fill:var(--muted)">明文</text><line x1="415.0" y1="172.0" x2="259.0" y2="172.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M251.0 172.0 L260.1 167.9 L260.1 176.1 z" style="fill:var(--warn)"/><text x="333.0" y="163.0" font-size="14.5" text-anchor="middle" style="fill:var(--warn)">③ 请改用 https</text><line x1="241.0" y1="214.0" x2="73.0" y2="214.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M65.0 214.0 L74.1 209.9 L74.1 218.1 z" style="fill:var(--accent)"/><text x="153.0" y="205.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">④ 请改用 https</text><path d="M55 218 C 14 214, 14 84, 46 77" style="stroke:var(--warn);stroke-width:2.2;stroke-dasharray:5 4;fill:none"/><path d="M54 76 l-12 -3 l3 10 z" style="fill:var(--warn)"/><text x="70.0" y="246.0" font-size="15" text-anchor="start" style="fill:var(--warn)">浏览器照做，又回到 ①</text>
</svg>
<figcaption>图 15　Flexible 模式遇上强制 HTTPS 的源站。问题出在 ②：浏览器明明用的是 https，节点却用 http 去问源站。</figcaption>
</figure>

1. 浏览器用 https 请求首页，到了香港节点。
2. 模式是 Flexible，节点按规定用 **http** 去问源站。
3. 源站一看是 http，回答：请改用 https 再来。
4. 节点把这句话原样转给浏览器。
5. 浏览器照做，用 https 再请求一次，又回到第 1 步。

浏览器自己从头到尾用的都是 https，所以它永远没法「改对」。首页没进缓存时，转一圈就是一次回源，232 ms。浏览器的标准规定，同一个请求最多跟着重定向 20 次，再遇到就放弃，报「重定向次数过多」。最初的 1 次加上跟着走的 20 次，一共发了 21 次请求：

$$
21 \times 232\ \text{ms} = 4{,}872\ \text{ms} \approx 4.9\ \text{s}
$$

<details class="pause"><summary>停一下：要打断这个圈，可以改哪一处？哪种改法更好？</summary>

圈里有两处可以改。

一是改第 2 步：把模式从 Flexible 换成 Full (strict)，节点就会用 https 去问源站，源站不再要求改道，直接给出首页。

二是改第 3 步：关掉源站的强制跳转，让它接受 http。圈也断了，但香港到洛杉矶这一段仍然是明文，路上的人能看到内容。

所以选第一种。想让访问者的 http 自动变 https，可以在 Cloudflare 这边打开「始终使用 HTTPS」，在第一段路上就跳转好，不需要源站来做。

</details>

小结：个人网站用免费的 DDoS 防护 + SSL Full (strict) + 几条 WAF 自定义规则，已经是不错的基线。有表单的页面再加上 Turnstile，本站的登录页就用了它。

## 三、开发者平台：在边缘上写应用

第 6 步已经走进了这一类。这是 Cloudflare 这些年最重要的转变：从「帮你转发流量」，变成**把整个应用放在它的网络上**。可以把它看成一套完整的云平台，和 AWS Lambda、Vercel、Supabase 做的是同类的事。

### 计算：代码在哪里跑

| 模块 | 是什么 | 典型用途 |
| --- | --- | --- |
| Workers | 第 6 步。在节点上运行的函数，用 JS / TS / Python / Rust 写，其他语言可以编译成 WebAssembly（一种通用的二进制代码） | API、改写请求、A/B 测试（给两组人看两个版本，比哪个好）、全栈应用的后端 |
| Workers 静态资源 | 和 Worker 一起上传的网页、图片等文件，请求免费、不限量 | 博客、文档站、前端 |
| Pages | 更早的静态站托管，连上 Git 就自动构建部署。官方现在建议**新项目直接用 Workers** | 已有的站点；本站就是 |
| Durable Objects | 带记忆的 Worker：每个对象全球只有一个，自带存储 | 聊天室、协同编辑、游戏房间，以及一直开着的双向连接（WebSocket） |
| Workflows | 把多个步骤串起来，失败自动重试，可以停下来等几天再继续 | 订单处理、要等人审批的流程、AI 长任务 |
| Queues | 消息队列：先应答用户，活儿放进队列慢慢干 | 发邮件、处理视频、把一瞬间的高峰摊平 |
| Cron Triggers | 到点自动运行 Worker | 每日报表、定时抓取 |
| Containers | 在 Cloudflare 上跑 Docker 镜像，也就是把程序和它需要的环境打成的一个包（付费版才有） | Workers 跑不了的重计算、现成的程序 |

有两处要多说几句。

**为什么 Workers 几乎没有冷启动。** 传统的云函数，每个函数要先启动一个容器，再启动一个语言运行环境，久没人用之后第一次调用就要等，这叫冷启动。Workers 不启动容器，它让很多人的函数跑在同一个已经启动好的 V8 引擎里（Chrome 用的那个 JavaScript 引擎），互相隔开，每一份叫一个 isolate。按官方文档的说法，开一个 isolate 比启动一个容器里的 Node 进程快约 100 倍。

代价是限制：免费版每个请求最多用 10 ms CPU 时间，内存 128 MB。注意是 **CPU 时间**，等数据库、等网络的时间不算。第 6 步那个查留言的函数大部分时间都在等，官方统计一般的 Worker 平均只用 2.2 ms。

**为什么还需要 Durable Objects。** 普通的 Worker 没有记忆：同一个函数在几百个节点上各跑各的，合肥的访问者连着香港那份，纽约的访问者连着纽约那份，两份互不相识，没法把一个人发的消息转给另一个人。Durable Object 给每个「房间」起一个全球唯一的名字，所有人不管从哪进来，都被带到**同一个**对象那里，它自然知道房间里有谁、说过什么。

### 存储：数据放在哪里

| 模块 | 存什么 | 写完别处马上读得到吗 | 最适合 |
| --- | --- | --- | --- |
| R2 | 文件（对象存储，兼容亚马逊 S3 的接口） | 马上（强一致） | 图片、视频、备份、数据集。最大卖点是**流出流量免费** |
| D1 | 表格（基于 SQLite 的关系数据库） | 主库马上；可以加只读副本 | 中小型应用的业务数据 |
| KV | 键和值，在各地节点有缓存 | 要等，可能 60 s 或更久（最终一致） | 配置、功能开关等读多写少的数据 |
| Durable Objects 存储 | 每个对象自带一个 SQLite | 马上（强一致） | 要协调的状态：计数器、房间 |
| Hyperdrive | 自己不存数据：事先和你的数据库建好一批连接供大家轮流用，并缓存查询结果 | 看你的数据库 | 让 Workers 高效访问已有的 Postgres / MySQL |

选型口诀：**文件用 R2，表格用 D1，配置用 KV，协作用 DO，老库用 Hyperdrive。**

**最终一致**是这张表里最容易出错的地方。用一个例子走一遍：网站顶部有一行公告，存在 KV 里，内容是「正常」。纽约的节点刚被人读过一次，手里留了一份副本，默认 60 s 有效。就在这时，你在东京把它改成了「维护中」。

<figure class="fig">
<svg viewBox="0 0 480 156" role="img" aria-label="KV 写入之后，另一个节点要过一段时间才读到新值">
<text x="96.3" y="63.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">东京节点</text><rect x="108.0" y="44.0" width="348.0" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:.24;stroke:var(--ok);stroke-width:1.4"/><text x="283.5" y="63.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">读到「维护中」</text><text x="96.3" y="111.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--fg)">纽约节点</text><rect x="108.0" y="92.0" width="231.0" height="28.0" rx="3" style="fill:var(--muted);fill-opacity:.24;stroke:var(--muted);stroke-width:1.4"/><text x="225.0" y="111.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">还是读到「正常」</text><rect x="342.0" y="92.0" width="114.0" height="28.0" rx="3" style="fill:var(--ok);fill-opacity:.24;stroke:var(--ok);stroke-width:1.4"/><text x="400.5" y="111.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">「维护中」</text><line x1="108.0" y1="30.0" x2="108.0" y2="128.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="108.0" y="22.0" font-size="14.5" text-anchor="start" style="fill:var(--fg)">0 s：在东京把公告改成「维护中」</text><text x="342.0" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">60 s：旧副本过期</text><line x1="342.0" y1="122.0" x2="342.0" y2="130.0" style="stroke:var(--fg);stroke-width:1.6;fill:none"/>
</svg>
<figcaption>图 16　同一个键，两个节点。写入之前纽约刚读过一次，手里那份副本要到 60 s 才过期，这段时间读到的是旧值。</figcaption>
</figure>

东京的节点通常马上读到新值。纽约的节点还拿着旧副本，这 60 s 里来的人看到的仍是「正常」，过期之后才去取新的。数据没有坏，只是**各地知道的时间不一样**。

所以公告、开关这种晚一会儿没关系的，放 KV，读起来极快；余额、库存这种读到旧值就会出错的，放 D1 或 Durable Objects。

再用我们的网站算一笔 **R2**：允许留言带一张照片，每天 200 张，每张 400 KB，一天存 0.08 GB。免费额度是 10 GB，够存 $10 \div 0.08 = 125$ 天。存满一年是 $365 \times 0.08 = 29.2$ GB。假设之后就停在这么多，每个月超出免费额度 19.2 GB，按整 GB 进位算 20 GB，每 GB 每月 \$0.0185：

$$
20 \times 0.0185 = 0.37\ \text{美元/月}
$$

被看多少次都不加流量费。读取的次数另算，每月前 10 M 次免费，之后每 M 次 \$0.36。

存储的单价正好在调整：\$0.0185 是 2027-01-01 起新订阅的价格；在那之前订阅的，到 2027-03-15 为止仍按 \$0.015。

### AI：模型、检索和网关

| 模块 | 做什么 |
| --- | --- |
| Workers AI | 在 Cloudflare 的 GPU 上调用开源模型（对话、语音识别、把文字变成向量等），按用量计费，每天有免费额度 |
| Vectorize | 向量数据库。向量就是一串数，模型能把一段文字变成一串数，意思相近的文字，数也相近；存下来就能按意思找相近的内容，是 RAG 的核心部件 |
| AI Gateway | 架在 OpenAI、Anthropic 等模型 API 前面的代理：缓存、限流、日志、重试、切换备用模型、统计花费 |
| AI Search（原 AutoRAG） | 托管的检索：把文档交给它，自动切块、变成向量、建索引，直接用自然语言搜 |
| Agents SDK | 在 Workers + Durable Objects 上写有状态的 AI Agent，也能部署远程 MCP 服务器 |
| Browser Run（原 Browser Rendering） | 云端没有界面的浏览器（无头浏览器），由代码或 Agent 操控，用来截图、抓取网页、自动操作 |

AI Gateway 和前面的反向代理是同一个思路：站在中间，才有机会缓存、限流、记账。RAG、MCP、Agent 这些词后面都有专门的讲，这里只要知道它们在 Cloudflare 上有对应的模块。

### 媒体

| 模块 | 做什么 |
| --- | --- |
| Images | 图片存储；按网址里的参数实时裁剪、缩放；自动转成 WebP / AVIF（两种更省空间的图片格式） |
| Stream | 视频上传、转码、按网速自动换清晰度播放、直播 |
| Realtime（原 Calls） | 实时音视频通话的基础设施，基于 WebRTC（浏览器之间实时传声音和画面的标准） |

### 用命令行部署

写好的代码用命令行工具发布。以前是 `wrangler`，现在官方推荐**新项目用 `cf`**，已有的项目继续用 `wrangler` 就行，也可以用 `cf migrate` 迁过去。最短的一次发布是这几条命令：

```
npm install --global cf
cf auth login
cf init my-worker
cd my-worker && cf deploy
```

小结：一个典型的全栈应用可以完全跑在 Cloudflare 上。前端用 Workers 静态资源或 Pages，API 用 Workers，数据用 D1 + R2，AI 功能用 Workers AI + Vectorize。本站就是这样搭的：页面在 Pages 上，账号数据在 D1，安装包镜像在 R2。

## 四、Zero Trust：保护内部网络

前三类保护的是对外公开的网站，这一类保护的是**只给自己人用**的服务。

**零信任**（Zero Trust）的意思是：不再因为「你在公司内网里」就信任你，每一次访问都要验证你是谁、用什么设备、能不能进这个应用。它要取代的是传统的 VPN：以前连上 VPN 就等于进了大院，院里的门都不锁；现在每扇门前都查一次证件。Cloudflare 把这一类产品合起来叫 Cloudflare One。

### Tunnel + Access：最值得学的组合

接着我们的例子。留言需要审核，你写了一个管理后台，跑在家里的电脑上，地址是 `localhost:8080`（`localhost` 的意思是「这台电脑自己」，所以只有坐在这台电脑前才打得开，下一讲细讲）。你想在外面也能打开它，但家里没有公网 IP，也不想让全世界都能打开。

先看难在哪：

<figure class="fig">
<svg viewBox="0 0 480 160" role="img" aria-label="路由器挡住外面主动进来的连接，但不挡里面主动出去的连接">
<rect x="8.0" y="34.0" width="104.0" height="34.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="60.0" y="56.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">外面的人</text><rect x="236.0" y="8.0" width="232.0" height="144.0" rx="10" style="stroke:var(--muted);stroke-width:1.6;stroke-dasharray:6 5;fill:none"/><text x="352.0" y="30.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">家里的网络</text><rect x="300.0" y="82.0" width="156.0" height="38.0" rx="7" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="378.0" y="106.5" font-size="14.5" text-anchor="middle" font-weight="600" style="fill:var(--warn)">localhost:8080</text><rect x="228.0" y="8.0" width="12.0" height="144.0" rx="3" style="fill:var(--muted)"/><text x="220.0" y="146.0" font-size="14" text-anchor="end" style="fill:var(--muted)">路由器</text><line x1="114.0" y1="51.0" x2="192.0" y2="51.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M200.0 51.0 L190.9 55.1 L190.9 46.9 z" style="fill:var(--warn)"/><line x1="205.0" y1="44.0" x2="219.0" y2="58.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><line x1="205.0" y1="58.0" x2="219.0" y2="44.0" style="stroke:var(--warn);stroke-width:3;fill:none"/><text x="158.0" y="40.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">想主动连进来</text><rect x="8.0" y="87.0" width="104.0" height="34.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="60.0" y="109.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Cloudflare</text><line x1="298.0" y1="104.0" x2="124.0" y2="104.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M116.0 104.0 L125.1 99.9 L125.1 108.1 z" style="fill:var(--accent)"/><text x="170.0" y="126.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">由里向外：可以</text>
</svg>
<figcaption>图 17　粗竖条是家里的路由器。外面主动进来的连接找不到该交给谁（橙色叉）；家里主动连出去没有问题（蓝色箭头）。</figcaption>
</figure>

网络那一讲说过，家里的设备共用路由器的公网地址，路由器只在「里面先发起」时记下这笔往来，好把回信送对人。外面突然来一个连接，路由器不知道该交给家里哪台设备，只能扔掉。但由里向外发起的连接，一直是可以的。

**Tunnel** 就利用这一点：在家里那台电脑上装一个小程序 `cloudflared`，由它**主动向外**连到 Cloudflare，并且一直不挂断。以后外面来的请求，就沿着这条已经打通的连接送进来。

**Access** 是装在 Cloudflare 那一头的门禁：没证明身份的，不给进隧道。做起来四步：

1. 在家里的电脑上安装 `cloudflared`，建一条 Tunnel。
2. 把 `admin.example.com` 对应到 `http://localhost:8080`。
3. 在 Access 里给这个域名建一条策略：只允许你自己的邮箱。
4. 选好登录方式：邮箱验证码、Google、GitHub，或者 Cloudflare 账号。

然后你在外面打开 `admin.example.com`，发生的是：

<figure class="fig">
<svg viewBox="0 0 480 344" role="img" aria-label="Tunnel 加 Access 的七步">
<rect x="12.0" y="6.0" width="108.0" height="32.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="66.0" y="27.5" font-size="14.5" text-anchor="middle" font-weight="600" style="fill:var(--fg)">你，在外面</text><line x1="66.0" y1="38.0" x2="66.0" y2="338.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="192.0" y="6.0" width="108.0" height="32.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="246.0" y="27.5" font-size="14.5" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Cloudflare</text><line x1="246.0" y1="38.0" x2="246.0" y2="338.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="364.0" y="6.0" width="108.0" height="32.0" rx="7" style="stroke:var(--warn);stroke-width:1.8;fill:none"/><text x="418.0" y="27.5" font-size="14.5" text-anchor="middle" font-weight="600" style="fill:var(--warn)">家里的电脑</text><line x1="418.0" y1="38.0" x2="418.0" y2="338.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="413.0" y1="76.0" x2="259.0" y2="76.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M251.0 76.0 L260.1 71.9 L260.1 80.1 z" style="fill:var(--warn)"/><text x="332.0" y="67.0" font-size="14.5" text-anchor="middle" style="fill:var(--warn)">① cloudflared 连出去</text><rect x="250" y="84" width="164" height="218" style="fill:var(--accent)" opacity=".10"/><text x="332.0" y="108.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">隧道一直开着</text><line x1="71.0" y1="130.0" x2="233.0" y2="130.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M241.0 130.0 L231.9 134.1 L231.9 125.9 z" style="fill:var(--fg)"/><text x="156.0" y="121.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">② 打开后台网址</text><line x1="241.0" y1="174.0" x2="79.0" y2="174.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M71.0 174.0 L80.1 169.9 L80.1 178.1 z" style="fill:var(--accent)"/><text x="156.0" y="165.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">③ 先证明你是谁</text><line x1="71.0" y1="218.0" x2="233.0" y2="218.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M241.0 218.0 L231.9 222.1 L231.9 213.9 z" style="fill:var(--fg)"/><text x="156.0" y="209.0" font-size="14.5" text-anchor="middle" style="fill:var(--fg)">④ 邮箱验证码</text><line x1="251.0" y1="256.0" x2="405.0" y2="256.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M413.0 256.0 L403.9 260.1 L403.9 251.9 z" style="fill:var(--accent)"/><text x="332.0" y="247.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">⑤ 对了，送进去</text><line x1="413.0" y1="294.0" x2="259.0" y2="294.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M251.0 294.0 L260.1 289.9 L260.1 298.1 z" style="fill:var(--warn)"/><text x="332.0" y="285.0" font-size="14.5" text-anchor="middle" style="fill:var(--warn)">⑥ 后台页面</text><line x1="241.0" y1="326.0" x2="79.0" y2="326.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M71.0 326.0 L80.1 321.9 L80.1 330.1 z" style="fill:var(--accent)"/><text x="156.0" y="317.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">⑦ 转给你</text>
</svg>
<figcaption>图 18　第 ① 步最先发生，而且是由家里连出去的。身份检查（③④）在 Cloudflare 那里做完，没通过的人走不到右边。</figcaption>
</figure>

陌生人也能走到第 ③ 步，看到登录页，但他拿不出你邮箱里的验证码，就停在那里。他的请求从来没有进过隧道，家里的电脑完全不知道有人来过。你家的网络对外也没有开任何一个端口，扫描你的公网地址，扫不到这个后台。

### 这一类的全部模块

| 模块 | 做什么 | 个人能用吗 |
| --- | --- | --- |
| Tunnel（`cloudflared`） | 由里向外打通一条连接，不开端口、不需要公网 IP，就能把内网服务发布到域名上 | 能，免费 |
| Access | 给应用加一道身份门 | 能，50 人以内免费 |
| Gateway | 上网的过滤网关：在 DNS 和 HTTP 层决定设备能访问哪些网站，拦下钓鱼和恶意软件 | 能，同上 |
| WARP 与 Cloudflare One Client | 设备上的客户端。个人版叫 WARP，加密你的上网流量；企业版原来也叫 WARP，现在叫 Cloudflare One Client，把设备接入公司的 Zero Trust | 能 |
| Cloudflare Mesh | 给每台电脑、手机、服务器一个私有地址，互相直接访问。只是想连通自己的几台设备时，官方推荐用它 | 能 |
| Browser Isolation | 网页在云端的浏览器里运行，本地只收到画面，恶意代码碰不到电脑 | 付费版的附加项 |
| CASB / DLP | CASB 扫描 Google Workspace、GitHub 等在线应用的配置风险；DLP 防止敏感数据外泄 | 免费版有少量功能，主要面向企业 |
| Magic Transit | 保护企业的整个 IP 网段不受 DDoS 攻击 | 企业版 |
| Cloudflare WAN（原 Magic WAN） | 用 Cloudflare 的网络代替专线，连接各个分支机构 | 企业版 |

小结：企业用这一套代替 VPN；个人开发者至少应该学会 Tunnel + Access，这是把家里的服务和内部工具发布出去最安全、也最省事的办法。

## 五、其他实用工具

这些模块不属于前面任何一类，但大多免费、几分钟就能开好。

| 模块 | 做什么 | 典型用法 |
| --- | --- | --- |
| Email Routing | 把 `任意名@你的域名` 的来信转发到你平时用的邮箱 | 对外公开 `hello@example.com`，实际收在 Gmail |
| Email Sending（测试阶段） | 从程序里发验证码、通知邮件。它和上一项现在合称 Email Service；免费版只能发给自己验证过的地址，发给任意收件人要 Workers 付费版 | 注册验证码 |
| Web Analytics | 不收集访问者个人数据的访问统计：浏览量、来源、页面加载速度 | 代替 Google Analytics；不用代理也能装 |
| Zaraz | 把统计、广告像素等第三方脚本搬到节点上加载，减轻浏览器的负担 | 营销网站提速 |
| 1.1.1.1 | 面向个人的公共 DNS 解析服务。承诺不出售数据，查询日志 25 h 内删除；另有 1.1.1.2（拦恶意软件）和 1.1.1.3（再加拦成人内容） | 把电脑或路由器的 DNS 改成 1.1.1.1 |
| Radar | 公开的互联网趋势数据：流量、攻击、断网、爬虫占比 | 做研究、写文章时查数据 |

1.1.1.1 和第 1 步里的 DNS 是查号台的两头，别弄混。第 1 步的是权威服务器，管的是「由谁来**回答**我的域名」；1.1.1.1 是网络那一讲说的递归解析器，管的是「我上网时**向谁打听**别人的域名」。

小结：Email Routing 和 Web Analytics 是个人站长的必开项，全免费。

## 价格和免费额度

前面用到的和常用的都在这里（官方页面，2026-12-28 查）：

| 项目 | 免费版 | 付费 |
| --- | --- | --- |
| 网站套餐（DNS、缓存、DDoS、证书） | \$0 | Pro \$25/月<br>Business \$250/月<br>按年付，分别合每月 20 和 200 美元 |
| Workers 请求 | 100,000 次/天，每次最多 10 ms CPU | 每月 \$5 起，含 10 M 次 + 30 M ms CPU<br>超出的请求 \$0.30/M 次<br>超出的 CPU \$0.02/M ms |
| Workers 静态资源 | 免费，不限量 | 同左 |
| Pages 构建 | 500 次/月 | Pro 5,000 次/月 |
| D1 | 每天读 5 M 行、写 100,000 行，共 5 GB | 每月含读 25,000 M 行、写 50 M 行、5 GB |
| KV | 每天读 100,000 次、写 1,000 次，1 GB | 每月含读 10 M 次、写 1 M 次、1 GB |
| R2 | 10 GB，每月写 1 M 次、读 10 M 次，流出免费 | 存储 \$0.0185/GB/月，流出免费<br>超出的写操作 \$4.50/M 次<br>超出的读操作 \$0.36/M 次 |
| Queues | 10,000 次操作/天 | 每月含 1 M 次 |
| Workers AI | 10,000 Neurons/天（它自己的算力计量单位） | \$0.011/1,000 Neurons |
| Turnstile | 20 个组件，验证次数不限 | 企业版另议 |
| Zero Trust | 50 人以内 | 每人每月 \$7 |

超过免费额度时，免费版的 Workers、D1、KV 会报错停用到第二天（按 UTC 0 点重置），不会悄悄扣钱。R2 不一样：开通时要走一遍付款流程，超出免费额度的部分照价收费。

## 六、实战：场景组合与选型

学模块是为了组合。五个常见场景：

| 场景 | 推荐组合 | 关键理由 |
| --- | --- | --- |
| 个人博客 / 文档站 | Registrar + DNS + Workers 静态资源（或 Pages）+ Web Analytics + Email Routing | 除了域名本身全免费，Git push 就发布 |
| 全栈 Web 应用 | Workers + D1 + R2 + KV，有登录表单加 Turnstile | 不用管服务器，按量付费 |
| AI 应用（RAG / Agent） | Workers + Workers AI 或 AI Gateway + Vectorize + R2 + Durable Objects | 模型调用、检索、状态都在一个平台 |
| 发布家里的服务 / 内部工具 | Tunnel + Access | 不开端口、不要公网 IP，带身份验证 |
| 已有服务器的业务站 | DNS（橙色云）+ 缓存 + WAF + SSL Full (strict) | 不改代码，就能加速和防攻击，也就是前面的第 1–5 步 |

### 选型决策路径

<figure class="fig">
<svg viewBox="0 0 480 272" role="img" aria-label="从三个问题选出该用哪一类">
<rect x="8.0" y="8.0" width="186.0" height="40.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="101.0" y="33.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">只给自己人用？</text><line x1="196.0" y1="28.0" x2="260.0" y2="28.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M268.0 28.0 L258.9 32.1 L258.9 23.9 z" style="fill:var(--accent)"/><text x="230.0" y="20.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">是</text><rect x="270.0" y="8.0" width="202.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="371.0" y="33.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Tunnel + Access</text><line x1="101.0" y1="50.0" x2="101.0" y2="70.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M101.0 78.0 L96.9 68.9 L105.1 68.9 z" style="fill:var(--fg)"/><text x="112.0" y="70.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">不是</text><rect x="8.0" y="80.0" width="186.0" height="40.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="101.0" y="105.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">已经有自己的服务器？</text><line x1="196.0" y1="100.0" x2="260.0" y2="100.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M268.0 100.0 L258.9 104.1 L258.9 95.9 z" style="fill:var(--accent)"/><text x="230.0" y="92.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">有</text><rect x="270.0" y="80.0" width="202.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="371.0" y="105.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">橙色云 + 缓存 + WAF</text><line x1="101.0" y1="122.0" x2="101.0" y2="142.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M101.0 150.0 L96.9 140.9 L105.1 140.9 z" style="fill:var(--fg)"/><text x="112.0" y="142.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">没有</text><rect x="8.0" y="152.0" width="186.0" height="40.0" rx="7" style="stroke:var(--fg);stroke-width:1.8;fill:none"/><text x="101.0" y="177.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">要跑代码、存数据？</text><line x1="196.0" y1="172.0" x2="260.0" y2="172.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M268.0 172.0 L258.9 176.1 L258.9 167.9 z" style="fill:var(--accent)"/><text x="230.0" y="164.0" font-size="14.5" text-anchor="middle" style="fill:var(--accent)">不要</text><rect x="270.0" y="152.0" width="202.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="371.0" y="177.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Workers 静态资源 / Pages</text><line x1="101.0" y1="194.0" x2="101.0" y2="214.0" style="stroke:var(--fg);stroke-width:2.2;fill:none"/><path d="M101.0 222.0 L96.9 212.9 L105.1 212.9 z" style="fill:var(--fg)"/><text x="112.0" y="214.0" font-size="14.5" text-anchor="start" style="fill:var(--muted)">要</text><rect x="8.0" y="224.0" width="464.0" height="40.0" rx="7" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><text x="240.0" y="249.5" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">Workers + 按数据类型选存储：D1 / R2 / KV / DO</text>
</svg>
<figcaption>图 19　从左上角开始往下问，答案在右边就停下。</figcaption>
</figure>

1. 先问：这是给**自己人**用的，还是对外公开的？自己人 → 第四类，Tunnel + Access。
2. 对外公开的：**已经有服务器**吗？有 → 第一、二类，代理 + 缓存 + 安全。
3. 没有服务器、从零开始：要不要跑代码、存数据？不要 → 纯静态，Workers 静态资源或 Pages。要 → Workers，再按口诀选存储。
4. 最后检查：访问者在哪里？大陆的多 → 看下一节。

### 在中国大陆访问，要注意什么

前面所有的数字都假设合肥的访问者被带到**香港**节点。这个假设不总是成立。

**普通套餐没有大陆节点。** 大陆的访问者一定要出境，至于落到哪个节点，由运营商之间的路由决定，官方文档没有写会是哪里。使用者反映较多的是香港、日本，也有被带到美国西岸的，不同运营商、不同时段都可能不一样。如果被带到洛杉矶，把第 6 步那个最快的配置重新算一次：

- 握手和洛杉矶做：每次 157 ms，两次。
- 首页命中缓存，但缓存在洛杉矶：$157 + 5 = 162$ ms。
- 留言：先到洛杉矶，Worker 再从洛杉矶去东京查数据库，来回 130 ms：$157 + 5 + 130 + 5 = 297$ ms。

$$
157 + 157 + 162 + 297 = 773\ \text{ms}
$$

<figure class="fig">
<svg viewBox="0 0 480 264" role="img" aria-label="访问者被带到洛杉矶节点时一次访问的时间线">
<rect x="86.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="106.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">和洛杉矶节点之间</text><rect x="242.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok)"/><text x="262.0" y="20.5" font-size="14" text-anchor="start" style="fill:var(--muted)">节点去东京 D1</text><line x1="86.0" y1="34.0" x2="86.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="86.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><line x1="182.5" y1="34.0" x2="182.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="182.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">200</text><line x1="279.0" y1="34.0" x2="279.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="279.0" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">400</text><line x1="375.5" y1="34.0" x2="375.5" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="375.5" y="232.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">600</text><line x1="472.0" y1="34.0" x2="472.0" y2="214.0" style="stroke:var(--line);stroke-width:1;fill:none"/><text x="472.0" y="232.0" font-size="13" text-anchor="end" style="fill:var(--muted)">800 ms</text><line x1="459.0" y1="34.0" x2="459.0" y2="216.0" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><text x="76.0" y="57.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TCP 握手</text><rect x="86.0" y="42.0" width="75.8" height="22.0" rx="2" style="fill:var(--accent)"/><text x="168.8" y="58.0" font-size="14" text-anchor="start" style="fill:var(--fg)">157 ms</text><text x="76.0" y="91.5" font-size="15" text-anchor="end" style="fill:var(--fg)">TLS 握手</text><rect x="161.8" y="76.0" width="75.8" height="22.0" rx="2" style="fill:var(--accent)"/><text x="244.5" y="92.0" font-size="14" text-anchor="start" style="fill:var(--fg)">157 ms</text><text x="76.0" y="125.5" font-size="15" text-anchor="end" style="fill:var(--fg)">首页</text><rect x="237.5" y="110.0" width="78.2" height="22.0" rx="2" style="fill:var(--accent)"/><text x="322.7" y="126.0" font-size="14" text-anchor="start" style="fill:var(--fg)">162 ms</text><text x="76.0" y="159.5" font-size="15" text-anchor="end" style="fill:var(--fg)">照片</text><rect x="315.7" y="144.0" width="78.2" height="22.0" rx="2" style="fill:var(--accent)"/><text x="400.8" y="160.0" font-size="14" text-anchor="start" style="fill:var(--fg)">162 ms</text><text x="76.0" y="193.5" font-size="15" text-anchor="end" style="fill:var(--fg)">留言</text><rect x="315.7" y="178.0" width="78.2" height="22.0" rx="2" style="fill:var(--accent)"/><rect x="393.8" y="178.0" width="65.1" height="22.0" rx="2" style="fill:var(--ok)"/><text x="308.7" y="194.0" font-size="14" text-anchor="end" style="fill:var(--fg)">297 ms</text><text x="436.0" y="256.0" font-size="16" text-anchor="middle" font-weight="700" style="fill:var(--fg)">共 773 ms</text>
</svg>
<figcaption>图 20　网站一个字没改，只是访问者被带到了洛杉矶节点：773 ms，比不用 Cloudflare 的 708 ms 还慢。</figcaption>
</figure>

同样的网站、同样的配置，121 ms 变成 773 ms，比完全不用 Cloudflare 还多 65 ms。多在哪？握手一样远，一点没省；首页不用等源站准备，从 197 ms 变成 162 ms，省 35 ms；留言到了洛杉矶还要折回东京查数据库，从 197 ms 变成 297 ms，多 100 ms。一减一加，$100 - 35 = 65$ ms。

「就近」是前面三招的地基，节点不近，后面的都打折扣。何况跨境线路高峰时会拥堵丢包，这里还没有算。

想知道自己被带到了哪里，打开任何一个用了 Cloudflare 代理的网站，在域名后面加上 `/cdn-cgi/trace`，看 `colo=` 后面的三个字母：`HKG` 是香港，`NRT` 是东京，`LAX` 是洛杉矶，`SJC` 是圣何塞。

其他几点：

- **China Network**：Cloudflare 和京东云合作，有大陆境内的节点，但只对企业版开放，要单独订阅，域名还要先完成 ICP 备案（在大陆开网站要做的登记）。
- **`*.workers.dev`、`*.pages.dev` 在大陆靠不住。** 公开的网络测量项目 OONI 从 2025-06 到 2026-12 在中国大陆测了 `workers.dev` 150 次，147 次异常；测 `pages.dev` 70 次，65 次异常。「异常」不等于每次都确认被封锁，但比例这么高，不能指望它打得开。这两个是 Cloudflare 送的默认域名，面向大陆访问者时，一定要绑自己的域名。
- **免费版 Turnstile 没有大陆境内的服务**，那是企业版才有的。登录页用了它，大陆访问者可能要多等一会儿甚至加载不出来，要准备别的验证方式。
- **怎么取舍**：读者主要在海外，放心用。读者主要在大陆，考虑「备案域名 + 国内 CDN」，或者大陆和海外分开解析：大陆的请求走国内 CDN，海外的走 Cloudflare。

## 课后练习

**概念题**

1. 橙色云和灰色云的区别是什么？哪种情况下 WAF 不生效？
2. 源站已强制 HTTPS，浏览器却报「重定向次数过多」，最可能是哪个设置错了？
3. 为什么 KV 不适合存银行账户余额？应该改用什么？
4. Tunnel 为什么不需要公网 IP？

**选型题**

5. 你要做一个「上传 PDF → 向 AI 提问」的小应用，写出所需的 Cloudflare 模块，并说明每个的作用。
6. 一个面向大陆中学生的学习网站，是否适合用 Cloudflare 免费版？给出理由和替代方案。

**动手题**

- 用 `npm create cloudflare@latest` 或 `cf init` 创建一个 Worker，返回访问者所在的国家（提示：`request.cf.country`）。
- 给你的域名开启 Email Routing，把一个地址转发到自己的邮箱。
- 用 Tunnel 把本机的一个 `localhost` 服务发布到子域名，再用 Access 限制为只有你的邮箱可以登录。

<details>
<summary>参考答案</summary>

1. 灰色云只回答 IP，访问者直接连源站，流量不经过 Cloudflare；橙色云让流量先到节点。WAF 装在节点上，所以灰色云时 WAF 和缓存都不生效。
2. SSL 模式设成了 Flexible。节点用 http 去问源站，源站要求改用 https，来回转圈。改成 Full (strict)。
3. KV 是最终一致的，写入之后别的节点可能在 60 s 甚至更久之内读到旧值。余额读到旧值，就可能让人把同一笔钱花两次。应该用 D1 或 Durable Objects。
4. 连接是由家里的 `cloudflared` 主动向外建立的，请求沿着这条已经打通的连接送进来，不需要外面的人能找到你家的地址。
5. R2（存 PDF 原件）+ Workers（接收上传、提供 API）+ Workers AI（把文字变成向量，并回答问题）+ Vectorize（存向量，找出和问题最相关的段落）。也可以直接用 AI Search，它把切块、变成向量、建索引、检索都包了。
6. 不太适合。普通套餐没有大陆节点，访问者可能被带到很远的地方，线路也不稳；免费版 Turnstile 在大陆没有节点。建议用备案域名 + 国内 CDN。

</details>

## 术语表

| 术语 | 解释 |
| --- | --- |
| 源站（Origin） | 你自己的服务器，内容的原始来源 |
| 边缘（Edge） | Cloudflare 分布在全球、离访问者近的节点 |
| 反向代理 | 站在服务器前面接收请求的中间层，访问者看不到真实的服务器 |
| 回源 | 节点自己办不了，去源站取内容 |
| 命中 / 未命中 | 节点上有 / 没有可用的副本（HIT / MISS） |
| CDN | 内容分发网络：把内容的副本放到各地，用户就近取 |
| anycast | 很多地方的机器共用同一个 IP，由路由把人带到近的那台 |
| Serverless | 不管理服务器，只写函数，按执行次数计费 |
| WebSocket | 浏览器和服务器之间一直开着的双向连接 |
| 冷启动 | 函数很久没被调用，再次调用时的启动等待 |
| isolate | V8 引擎里隔开的一小块运行环境，Workers 用它代替容器 |
| 强一致 / 最终一致 | 写完别处马上读到新值 / 要过一段时间才读到 |
| 出口流量（Egress） | 数据从云平台传出去的量，多数云厂商对它收费 |
| WAF | Web 应用防火墙，按规则检查请求内容 |
| DDoS | 用海量请求压垮一个网站的攻击 |
| RAG | 检索增强生成：先检索相关资料，再交给大模型回答 |
| Zero Trust | 不默认信任任何网络位置，每次访问都验证身份 |
| `cf` / `wrangler` | Cloudflare 的命令行工具，前者是新的，后者是原来的 |

## 和前后两讲的关系

上一讲讲了数据库内部怎么查得快、怎么不丢，这一讲把同一个留言网站的数据放进 D1，挪到离访问者近的地方。Git 那一讲的仓库也接上了：把它连到 Cloudflare，每次 `git push` 之后，Cloudflare 就自动拉代码、构建、发布到全球节点，这个课程网站就是这样更新的。网络那一讲给了我们「来回时间 × 来回次数」这把尺子，这一讲的每一步都是在用它量。

下一讲讲部署：代码从你的电脑走到线上，中间到底经过哪几步，密钥放在哪，换版本时正在访问的人怎么办，发坏了怎么退回。

## 延伸阅读

- [Cloudflare 官方文档](https://developers.cloudflare.com/)：每个模块的说明、限制和价格都在这里
- [Workers 价格](https://developers.cloudflare.com/workers/platform/pricing/)、[R2 价格](https://developers.cloudflare.com/r2/pricing/)、[网站套餐](https://www.cloudflare.com/plans/)
- [缓存的默认行为](https://developers.cloudflare.com/cache/concepts/default-cache-behavior/)：哪些扩展名会自动缓存、默认存多久
- [SSL/TLS 加密模式](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/)
- [Cloudflare China Network](https://developers.cloudflare.com/china-network/)
- [OONI Explorer](https://explorer.ooni.org/)：各国网络连通性的公开测量数据
