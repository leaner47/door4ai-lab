---
title: "Agent 的长期记忆：记什么、什么时候改、下次怎么找回来"
description: "会话一结束，窗口就清空，关于你的事得写在外面。用一个生活助手 30 天里的四次会话从头走到尾：从对话里抽出几条，用相关、时近、重要三项打分，每个数都手算；取回来的却是两个互相矛盾的地址，于是在写入之前先对账，给旧地址标上失效日期，再把过敏改成每次必读；最后是记错了怎么查、用户怎么删干净。六个实验。"
pubDate: 2026-12-28
tags: ["Agent", "长期记忆", "记忆检索", "上下文工程"]
lab: /labs/agent-memory/
series: ai-mastery
order: 116
---

<!-- 本文由 labs-src/agent-memory/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

会话一结束，上下文窗口就清空，模型什么都不记得。所谓长期记忆，是程序替它写在外面的一份笔记：聊完之后**抽出**几条写进去，下次开始时**挑出**几条放回窗口。

第一次写很容易，难的是后来。笔记越来越多，要挑；你搬了家、改了主意，旧的那条要**改**；有时一开始就记错了，还得能查、能删。

这一讲跟着一个生活助手过 30 天，一共四次会话，只有四条记忆。先看它怎么记，再看它怎么找，会发现找回来的两条互相矛盾，然后一步步修好。

## 30 天，四次会话

上下文窗口那一讲把记忆分成三层，第二层是窗口外面的持久记忆：会话结束时写一个几行的 `memory.json`，下次整个读回来。那里讲的是**第一次写**。这一讲从写了好几次以后开始。

生活助手的四次会话是这样（示例数据）：

| 哪天 | 用户说 |
| --- | --- |
| 11 月 7 日，周六 | 我住上海，对花生过敏。今天下雨不想出门，晚上在家做什么菜好？ |
| 11 月 17 日，周二 | 我搬到杭州了，周末想收拾新家，帮我列个清单。 |
| 11 月 27 日，周五 | 下周三去北京出差，住一晚，帮我列个行李清单。 |
| 12 月 7 日，周一 | 帮我订今晚的餐厅，两个人。 |

四次都在上午 10 点，正好各隔 10 天，后面算时间会用到。

<figure class="fig">
<svg viewBox="0 0 480 208" role="img" aria-label="四次会话各是一个独立的窗口，窗口外面有一份共用的笔记">
<text x="61.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">11 月 7 日</text><rect x="6.0" y="28.0" width="110.0" height="74.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:5 4"/><text x="61.0" y="60.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">我住上海，</text><text x="61.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">对花生过敏</text><line x1="61.0" y1="106.0" x2="61.0" y2="140.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M61.0 148.0 L57.3 139.8 L64.7 139.8 z" style="fill:var(--muted)"/><text x="70.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--muted)">写</text><text x="180.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">11 月 17 日</text><rect x="125.0" y="28.0" width="110.0" height="74.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:5 4"/><text x="180.0" y="60.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">我搬到</text><text x="180.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">杭州了</text><line x1="180.0" y1="106.0" x2="180.0" y2="140.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M180.0 148.0 L176.3 139.8 L183.7 139.8 z" style="fill:var(--muted)"/><text x="189.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--muted)">写</text><text x="299.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">11 月 27 日</text><rect x="244.0" y="28.0" width="110.0" height="74.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.4;stroke-dasharray:5 4"/><text x="299.0" y="60.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">下周三去</text><text x="299.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">北京出差</text><line x1="299.0" y1="106.0" x2="299.0" y2="140.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M299.0 148.0 L295.3 139.8 L302.7 139.8 z" style="fill:var(--muted)"/><text x="308.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--muted)">写</text><text x="418.0" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">12 月 7 日</text><rect x="363.0" y="28.0" width="110.0" height="74.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="418.0" y="60.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">帮我订今晚</text><text x="418.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">的餐厅</text><line x1="418.0" y1="148.0" x2="418.0" y2="113.2" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M418.0 106.0 L421.7 114.2 L414.3 114.2 z" style="fill:var(--fg)"/><text x="427.0" y="132.0" font-size="15" text-anchor="start" style="fill:var(--fg)">读</text><rect x="6.0" y="152.0" width="467.0" height="50.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.6"/><text x="240.0" y="183.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">窗口外面的笔记：长期记忆</text>
</svg>
<figcaption>图 1　上面四个框是四个窗口，聊完就清空，彼此看不见。能从左边传到右边的，只有下面那份笔记。</figcaption>
</figure>

每一次都是一个全新的窗口。如果窗口外面什么都没写，12 月 7 日那天，模型收到的全部内容就是：

```
程序  你是一个生活助手，可以查餐厅、订位子。今天是 2026-12-07，周一。
用户  帮我订今晚的餐厅，两个人。
```

在哪个城市？有什么不能吃？用户都说过，但是这个窗口里没有。模型最多只能再问一遍。

最省事的补救，是把以前的对话原文全带上。假设每天聊一次，一次 3,000 个 token（示意），30 天就是 $30 \times 3{,}000 = 90{,}000$ 个，一年大约 110 万个，比现在一百万的窗口还长。而订这家餐厅真正需要的只有两句：「对花生过敏」「住在杭州」，一共 8 个 token。

所以要从对话里挑出要紧的几句，单独写成笔记。

## 先分清三样东西

不是用户问到的每件过去的事，都该去笔记里找：

| 用户问 | 去哪里找 | 为什么 |
| --- | --- | --- |
| 帮我订今晚的餐厅 | **记忆**：写好的几条笔记 | 住哪儿、忌口什么，以后会反复用到，提前写好 |
| 上个月你推荐的是哪道菜？ | **历史记录**：旧对话的原文 | 偶尔才问一次，问到时再去原文里搜 |
| 这家店今晚还有位子吗？ | **现查**：调工具 | 一直在变，写下来就过期 |

OpenAI 的 Agents API 就是这样分的：`memory` 放可以改的笔记，`history` 放旧会话的原文，至于「那张票现在订上了没有」这种问题，文档让你去查自己的系统。

这一讲只讲第一样。

## 第一步：从对话里抽出几条

第一次会话结束后，程序再调一次模型，把整段对话交给它：

```
程序  从下面的对话里，找出以后的会话还用得上的事。
程序  1. 只记用户说的事实和偏好，不记助手的建议。
程序  2. 一条只写一件事，单独拿出来也能看懂。
程序  3. 「今天」「下周三」换成具体日期。
程序  4. 随时能查到的、很快就没用的，不记。
程序  5. 每条附上：重要程度 1 到 10、哪天说的、原话。
程序  对话（2026-11-07，周六）：
用户  我住上海，对花生过敏。今天下雨不想出门，晚上在家做什么菜好？
模型  番茄牛腩吧，一锅就好……
```

模型写出（示意，下同）：

```json
[
  { "事": "对花生过敏", "重要": 9,
    "日期": "2026-11-07", "原话": "我住上海，对花生过敏" },
  { "事": "住在上海", "重要": 6,
    "日期": "2026-11-07", "原话": "我住上海，对花生过敏" }
]
```

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="一段对话里的四句，两句写成记忆，两句不记">
<text x="8.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">11 月 7 日的对话</text><text x="268.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">写进笔记的</text><rect x="6.0" y="34.0" width="178.0" height="36.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="16.0" y="57.5" font-size="16" text-anchor="start" style="fill:var(--fg)">我住上海</text><line x1="192.0" y1="52.0" x2="250.8" y2="52.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M258.0 52.0 L249.8 55.7 L249.8 48.3 z" style="fill:var(--fg)"/><rect x="266.0" y="34.0" width="122.0" height="36.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="327.0" y="57.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">住在上海</text><text x="400.0" y="57.5" font-size="16" text-anchor="start" style="fill:var(--warn)">重要 6</text><rect x="6.0" y="82.0" width="178.0" height="36.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="16.0" y="105.5" font-size="16" text-anchor="start" style="fill:var(--fg)">对花生过敏</text><line x1="192.0" y1="100.0" x2="250.8" y2="100.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M258.0 100.0 L249.8 103.7 L249.8 96.3 z" style="fill:var(--fg)"/><rect x="266.0" y="82.0" width="122.0" height="36.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="327.0" y="105.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">对花生过敏</text><text x="400.0" y="105.5" font-size="16" text-anchor="start" style="fill:var(--warn)">重要 9</text><rect x="6.0" y="130.0" width="178.0" height="36.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="16.0" y="153.5" font-size="16" text-anchor="start" style="fill:var(--muted)">今天下雨不想出门</text><text x="268.0" y="153.5" font-size="16" text-anchor="start" style="fill:var(--muted)">不记：明天就没用了</text><rect x="6.0" y="178.0" width="178.0" height="36.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="16.0" y="201.5" font-size="16" text-anchor="start" style="fill:var(--muted)">番茄牛腩吧（模型）</text><text x="268.0" y="201.5" font-size="16" text-anchor="start" style="fill:var(--muted)">不记：不是用户的事</text>
</svg>
<figcaption>图 2　用户一口气说的前两句，拆成了两条。橙色是模型给的重要分，后面排序要用。</figcaption>
</figure>

有三件事要注意，前两件看图。

**一句话拆成了两条。** 「我住上海，对花生过敏」是一口气说的，但其中一半会变，另一半不会。以后搬了家，只要改「住在上海」这一条。如果两件事写在一条里，改地址的时候就得连过敏一起动，动错一次，过敏就没了。

**有两句没记。** 「今天下雨」明天就没用了。「番茄牛腩」是助手的建议，不是关于用户的事；真要问起，去旧对话里搜。

**日期要换算。** 第一次会话里没有这种情况，看第三次。11 月 27 日是周五，用户说「下周三去北京出差」，指的是 12 月 2 日。照抄「下周三」，等到 12 月 7 日（周一）再读，就成了 12 月 16 日。所以写下来的是「12 月 2 日去北京出差，住一晚」。

同一件事还有别的写法，放在一起比：

| 写法 | 写成什么 | token | 问题在哪 |
| --- | --- | --- | --- |
| 原话 | 用户说的整段 | 25 | 几件事混在一起，长 |
| 一条一件事 | 对花生过敏 / 住在上海 | 8 | 抽错了，就一直错下去 |
| 总结 | 一位注意饮食的上海用户 | 8 | 「花生」两个字磨没了 |

中间那种最好用，它的毛病靠附带的「原话」来补：哪天怀疑记错了，翻出原话一对就知道。后面会用到。

### 记多少合适

写下一条记忆，等于**预测**它以后还会用到。什么都记，等于什么都没预测，一样会出麻烦。

Anthropic 在 2026 年 11 月的一篇文章里给了一对例子：让两个模型玩同一款《宝可梦 红》，各看走到大约第 1 万步时的记忆文件夹。Claude Sonnet 3.7 什么都记，常常每场战斗、每件道具各写一个文件，一共 413 个，拿到 1 枚徽章；游戏里的情况一直在变，它得不停地回头翻找、整理旧文件。Claude Fable 5 只写了 10 个文件，记的是屏幕上看不到的东西，比如目标、计划和试出来的规律，拿到 4 枚。（各只有一次运行，两个模型本身的能力也差很多，不能全算在记忆头上。）

所以有两个好用的问题：**下次还成立吗？不记的话，还能不能从别处知道？** 位置和钱数，屏幕上随时看得到，不用记。

### 什么时候写

| 时机 | 好处 | 会漏什么 |
| --- | --- | --- |
| 用户说「记住」才写 | 不乱记 | 顺口说的。很少有人会说「请记住我搬家了」 |
| 聊的时候当场写 | 马上能用，也能当场告诉用户 | 要分心；只看得到到目前为止的话 |
| 会话结束后再整理 | 不拖慢回答，看得到整段 | 整理完之前新开的会话读不到 |

三种可以一起用。LangGraph 的文档把后两种分别叫 hot path 和 background；Claude 的聊天产品是一边聊一边存，个人付费方案（Pro、Max、Ultra）还会不时在后台合并整理。

<details class="pause"><summary>停一下：第二次会话的那句「我搬到杭州了，周末想收拾新家，帮我列个清单」，该抽出哪几条？</summary>

一条：「住在杭州」，重要 6，日期 2026-11-17。

「周末想收拾新家」过了这个周末就没用了，不记。清单是助手写的，留在旧对话里。

「搬到」这个动作也不用单独记一条。以后要用的是结果：现在住在哪。

</details>

## 先试最省事的：只往里加

抽出来的新条目怎么放进笔记？最省事的做法是直接加在末尾，不看以前写过什么。三次会话之后，笔记里有四条：

| 记忆 | 哪天说的 | 重要 |
| --- | --- | --- |
| 对花生过敏 | 11 月 7 日 | 9 |
| 住在上海 | 11 月 7 日 | 6 |
| 住在杭州 | 11 月 17 日 | 6 |
| 12 月 2 日去北京出差，住一晚 | 11 月 27 日 | 3 |

重要程度是抽取的时候由模型打的分，1 分是可有可无，10 分是绝不能忘。

只有四条，全放进窗口也行。可是用上半年就是几百条，每次全带就太多了。为了能用手算，这里规定**只能带两条**，看看怎么挑。

## 找回来（一）：只看像不像

RAG 那一讲的办法现成：把问题和每条记忆各变成一个向量，算余弦，取最高的两条。用「帮我订今晚的餐厅」去比，得到四个余弦（示意数字），下面把它叫**相关**：

<figure class="fig">
<svg viewBox="0 0 480 198" role="img" aria-label="只按相关度给四条记忆排序，取前两条">
<text x="12.0" y="33.0" font-size="17" text-anchor="start" style="fill:var(--muted)">过敏</text><rect x="62.0" y="15.0" width="229.4" height="24.0" rx="2" style="fill:var(--accent)"/><text x="299.4" y="33.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.62</text><text x="470.0" y="33.0" font-size="16" text-anchor="end" style="fill:var(--muted)">第 3</text><rect x="0.0" y="54.0" width="480.0" height="42.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="12.0" y="81.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--fg)">上海</text><rect x="62.0" y="63.0" width="259.0" height="24.0" rx="2" style="fill:var(--accent)"/><text x="329.0" y="81.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.70</text><text x="470.0" y="81.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">第 2</text><rect x="0.0" y="102.0" width="480.0" height="42.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="12.0" y="129.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--fg)">杭州</text><rect x="62.0" y="111.0" width="262.7" height="24.0" rx="2" style="fill:var(--accent)"/><text x="332.7" y="129.0" font-size="16" text-anchor="start" style="fill:var(--fg)">0.71</text><text x="470.0" y="129.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">第 1</text><text x="12.0" y="177.0" font-size="17" text-anchor="start" style="fill:var(--muted)">出差</text><rect x="62.0" y="159.0" width="129.5" height="24.0" rx="2" style="fill:var(--accent)"/><text x="199.5" y="177.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.35</text><text x="470.0" y="177.0" font-size="16" text-anchor="end" style="fill:var(--muted)">第 4</text>
</svg>
<figcaption>图 3　蓝条是和「帮我订今晚的餐厅」的余弦（示意）。浅底是取中的两条：两个互相矛盾的住址。</figcaption>
</figure>

取回来的是「住在杭州」0.71 和「住在上海」0.70。两个毛病一起出现了：

- **互相矛盾。** 用户只住在一个地方。这两句话只差两个字，只要问题里没提到是哪个城市，两条的余弦就差不多，要来就一起来。
- **过敏没进来。** 订餐厅最不能漏的就是它，可是「对花生过敏」和「订餐厅」说的不是一件事，要多想一步才知道有关系，余弦只有 0.62，排第三。

RAG 那本咖啡馆手册不会这样：手册是别人写好的，每一条此刻都成立，挑最像的就行。记忆是关于一个人的，有先后，也有轻重。相似度看不见这两样，得另外加进来。

## 找回来（二）：加上时近

先加时间。想要的效果是：刚说的分高，越久越低。做法是每过 1 h，就只留下 99.5%。用 $h$ 表示说过多少小时：

$$
\text{时近} = 0.995^{\,h}
$$

过 1 h 是 $0.995$，过 2 h 是 $0.995 \times 0.995 \approx 0.990$，过一天是 $0.995^{24} \approx 0.887$。四条记忆到 12 月 7 日各过了多久：

- 出差，10 天，240 h：$0.995^{240} \approx 0.300$
- 杭州，20 天，480 h：$0.995^{480} \approx 0.090$
- 过敏和上海，30 天，720 h：$0.995^{720} \approx 0.027$

<figure class="fig">
<svg viewBox="0 0 480 234" role="img" aria-label="时近随时间衰减的曲线">
<line x1="44.0" y1="204.0" x2="464.0" y2="204.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="24.0" x2="44.0" y2="204.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="36.0" y="209.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><text x="36.0" y="119.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0.5</text><text x="36.0" y="29.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1</text><text x="176.6" y="225.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">10 天</text><line x1="176.6" y1="204.0" x2="176.6" y2="209.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="309.3" y="225.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">20 天</text><line x1="309.3" y1="204.0" x2="309.3" y2="209.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="441.9" y="225.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">30 天</text><line x1="441.9" y1="204.0" x2="441.9" y2="209.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="114.0" x2="120.3" y2="114.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><line x1="120.3" y1="114.0" x2="120.3" y2="204.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:4 4;fill:none"/><polyline points="44.0,24.0 46.2,27.6 48.4,31.1 50.6,34.5 52.8,37.9 55.1,41.2 57.3,44.4 59.5,47.6 61.7,50.7 63.9,53.7 66.1,56.7 68.3,59.6 70.5,62.5 72.7,65.3 74.9,68.1 77.2,70.8 79.4,73.4 81.6,76.0 83.8,78.5 86.0,81.0 88.2,83.5 90.4,85.9 92.6,88.2 94.8,90.5 97.1,92.8 99.3,95.0 101.5,97.1 103.7,99.2 105.9,101.3 108.1,103.4 110.3,105.4 112.5,107.3 114.7,109.2 116.9,111.1 119.2,113.0 121.4,114.8 123.6,116.5 125.8,118.3 128.0,120.0 130.2,121.6 132.4,123.3 134.6,124.9 136.8,126.5 139.1,128.0 141.3,129.5 143.5,131.0 145.7,132.4 147.9,133.9 150.1,135.2 152.3,136.6 154.5,137.9 156.7,139.3 158.9,140.5 161.2,141.8 163.4,143.0 165.6,144.2 167.8,145.4 170.0,146.6 172.2,147.7 174.4,148.9 176.6,149.9 178.8,151.0 181.1,152.1 183.3,153.1 185.5,154.1 187.7,155.1 189.9,156.1 192.1,157.0 194.3,158.0 196.5,158.9 198.7,159.8 200.9,160.6 203.2,161.5 205.4,162.4 207.6,163.2 209.8,164.0 212.0,164.8 214.2,165.6 216.4,166.3 218.6,167.1 220.8,167.8 223.1,168.5 225.3,169.2 227.5,169.9 229.7,170.6 231.9,171.3 234.1,171.9 236.3,172.5 238.5,173.2 240.7,173.8 242.9,174.4 245.2,175.0 247.4,175.5 249.6,176.1 251.8,176.7 254.0,177.2 256.2,177.7 258.4,178.3 260.6,178.8 262.8,179.3 265.1,179.8 267.3,180.2 269.5,180.7 271.7,181.2 273.9,181.6 276.1,182.1 278.3,182.5 280.5,182.9 282.7,183.4 284.9,183.8 287.2,184.2 289.4,184.6 291.6,184.9 293.8,185.3 296.0,185.7 298.2,186.1 300.4,186.4 302.6,186.8 304.8,187.1 307.1,187.4 309.3,187.8 311.5,188.1 313.7,188.4 315.9,188.7 318.1,189.0 320.3,189.3 322.5,189.6 324.7,189.9 326.9,190.2 329.2,190.4 331.4,190.7 333.6,191.0 335.8,191.2 338.0,191.5 340.2,191.7 342.4,192.0 344.6,192.2 346.8,192.5 349.1,192.7 351.3,192.9 353.5,193.1 355.7,193.3 357.9,193.6 360.1,193.8 362.3,194.0 364.5,194.2 366.7,194.4 368.9,194.6 371.2,194.7 373.4,194.9 375.6,195.1 377.8,195.3 380.0,195.5 382.2,195.6 384.4,195.8 386.6,196.0 388.8,196.1 391.1,196.3 393.3,196.4 395.5,196.6 397.7,196.7 399.9,196.9 402.1,197.0 404.3,197.1 406.5,197.3 408.7,197.4 410.9,197.5 413.2,197.7 415.4,197.8 417.6,197.9 419.8,198.0 422.0,198.2 424.2,198.3 426.4,198.4 428.6,198.5 430.8,198.6 433.1,198.7 435.3,198.8 437.5,198.9 439.7,199.0 441.9,199.1 444.1,199.2 446.3,199.3 448.5,199.4 450.7,199.5 452.9,199.6 455.2,199.7 457.4,199.8 459.6,199.8 461.8,199.9 464.0,200.0" style="stroke:var(--ok);stroke-width:2.6;fill:none"/><circle cx="120.3" cy="114.0" r="4.5" style="fill:var(--fg)"/><text x="132.3" y="110.0" font-size="16" text-anchor="start" style="fill:var(--fg)">138 h，剩一半</text><circle cx="176.6" cy="149.9" r="5.5" style="fill:var(--ok)"/><circle cx="309.3" cy="187.8" r="5.5" style="fill:var(--ok)"/><circle cx="441.9" cy="199.1" r="5.5" style="fill:var(--ok)"/><text x="186.6" y="143.9" font-size="16" text-anchor="start" style="fill:var(--ok)">出差 0.300</text><text x="309.3" y="174.8" font-size="16" text-anchor="middle" style="fill:var(--ok)">杭州 0.090</text><text x="476.0" y="165.1" font-size="16" text-anchor="end" style="fill:var(--ok)">过敏、上海</text><text x="476.0" y="185.1" font-size="16" text-anchor="end" style="fill:var(--ok)">0.027</text>
</svg>
<figcaption>图 4　横轴是说过之后过了多久，纵轴是时近。前几天掉得快，后面越来越平。</figcaption>
</figure>

另一种读法是**半衰期**：过多久剩一半。$0.995^{138} \approx 0.501$，大约 138 h，不到 6 天。

现在有了两个分数，但不能直接相加，因为尺度不一样：相关在 0.35 到 0.71 之间，时近在 0.027 到 0.300 之间，后面还要加的重要是 1 到 10。直接加，差得最开的那一项说了算，别的几项几乎不起作用。所以先把每一项都拉到 0 到 1：**最小的变成 0，最大的变成 1，中间的按比例放**。

$$
x' = \frac{x - x_{\min}}{x_{\max} - x_{\min}}
$$

拿杭州的时近算一次。最小的是 0.027，最大的是 0.300：

$$
\begin{aligned}
x' &= \frac{ 0.0902 - 0.0271 }{ 0.3003 - 0.0271 } \\[6pt]
&= \frac{ 0.0631 }{ 0.2732 } \approx 0.231
\end{aligned}
$$

<figure class="fig">
<svg viewBox="0 0 480 226" role="img" aria-label="把三个时近值按比例拉到 0 到 1 之间">
<text x="320.0" y="48.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">原来的时近</text><line x1="60.0" y1="62.0" x2="440.0" y2="62.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><text x="50.0" y="67.0" font-size="15" text-anchor="end" style="fill:var(--muted)">0</text><text x="450.0" y="67.0" font-size="15" text-anchor="start" style="fill:var(--muted)">1</text><text x="292.0" y="160.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">拉到 0 到 1 以后</text><line x1="60.0" y1="172.0" x2="440.0" y2="172.0" style="stroke:var(--muted);stroke-width:1.5;fill:none"/><line x1="70.3" y1="68.0" x2="60.0" y2="166.0" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><circle cx="70.3" cy="62" r="6" style="fill:var(--ok)"/><circle cx="60.0" cy="172" r="6" style="fill:var(--ok)"/><text x="74.3" y="48.0" font-size="16" text-anchor="end" style="fill:var(--ok)">0.027</text><text x="60.0" y="197.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">0</text><text x="60.0" y="217.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">过敏、上海</text><line x1="94.3" y1="68.0" x2="147.8" y2="166.0" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><circle cx="94.3" cy="62" r="6" style="fill:var(--ok)"/><circle cx="147.8" cy="172" r="6" style="fill:var(--ok)"/><text x="90.3" y="48.0" font-size="16" text-anchor="start" style="fill:var(--ok)">0.090</text><text x="147.8" y="197.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">0.231</text><text x="147.8" y="217.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">杭州</text><line x1="174.1" y1="68.0" x2="440.0" y2="166.0" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:4 4;fill:none"/><circle cx="174.1" cy="62" r="6" style="fill:var(--ok)"/><circle cx="440.0" cy="172" r="6" style="fill:var(--ok)"/><text x="174.1" y="48.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">0.300</text><text x="440.0" y="197.0" font-size="16" text-anchor="middle" style="fill:var(--ok)">1</text><text x="440.0" y="217.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">出差</text>
</svg>
<figcaption>图 5　上面三个点挤在 0 到 0.3 之间，拉开以后占满 0 到 1。先后没变，间隔的比例也没变。</figcaption>
</figure>

相关也这样处理。最小的是出差 0.35，最大的是杭州 0.71，过敏就是：

$$
\frac{ 0.62 - 0.35 }{ 0.71 - 0.35 } = \frac{0.27}{0.36} = 0.75
$$

上海同样算，$(0.70 - 0.35) / 0.36 \approx 0.972$。然后每条把两项相加：

- 过敏：$0.75 + 0 = 0.750$
- 上海：$0.972 + 0 = 0.972$
- 杭州：$1 + 0.231 = 1.231$
- 出差：$0 + 1 = 1.000$

（写出来的数四舍五入过，相加用的是舍入之前的数，末位可能差 1，下同。）

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="相关加时近之后的四条得分">
<text x="12.0" y="33.0" font-size="17" text-anchor="start" style="fill:var(--muted)">过敏</text><rect x="62.0" y="15.0" width="123.8" height="24.0" rx="2" style="fill:var(--accent)"/><text x="193.8" y="33.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.750</text><text x="470.0" y="33.0" font-size="16" text-anchor="end" style="fill:var(--muted)">第 4</text><text x="12.0" y="81.0" font-size="17" text-anchor="start" style="fill:var(--muted)">上海</text><rect x="62.0" y="63.0" width="160.4" height="24.0" rx="2" style="fill:var(--accent)"/><text x="230.4" y="81.0" font-size="16" text-anchor="start" style="fill:var(--muted)">0.972</text><text x="470.0" y="81.0" font-size="16" text-anchor="end" style="fill:var(--muted)">第 3</text><rect x="0.0" y="102.0" width="480.0" height="42.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="12.0" y="129.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--fg)">杭州</text><rect x="62.0" y="111.0" width="165.0" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="227.0" y="111.0" width="38.1" height="24.0" rx="2" style="fill:var(--ok)"/><text x="273.1" y="129.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1.231</text><text x="470.0" y="129.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">第 1</text><rect x="0.0" y="150.0" width="480.0" height="42.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="12.0" y="177.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--fg)">出差</text><rect x="62.0" y="159.0" width="165.0" height="24.0" rx="2" style="fill:var(--ok)"/><text x="235.0" y="177.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1.000</text><text x="470.0" y="177.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">第 2</text><rect x="62.0" y="204.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="82.0" y="216.5" font-size="15" text-anchor="start" style="fill:var(--muted)">相关</text><rect x="154.0" y="204.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok)"/><text x="174.0" y="216.5" font-size="15" text-anchor="start" style="fill:var(--muted)">时近</text>
</svg>
<figcaption>图 6　加上绿色的时近。上海没有绿条，被挤到第三；出差只靠绿条就进了前两名。</figcaption>
</figure>

上海从第二掉到第三：它是最早说的，时近拉完是 0，一分没加；出差是最近说的，加了整整 1 分，排到了它前面。

矛盾没了，可是补上来的出差和订餐厅没什么关系，只是说得最近。过敏还是没进来，反而掉到了最后。

## 找回来（三）：加上重要

有些事说得再早也要紧。抽取时模型给每条打过重要分：9、6、6、3。同样拉到 0 到 1：过敏 $1$，两个地址都是 $(6 - 3)/(9 - 3) = 0.5$，出差 $0$。三项相加：

| | 相关 | 时近 | 重要 | 得分 |
| --- | --- | --- | --- | --- |
| 过敏 | 0.75 | 0 | 1 | **1.750** |
| 杭州 | 1 | 0.231 | 0.5 | **1.731** |
| 上海 | 0.972 | 0 | 0.5 | 1.472 |
| 出差 | 0 | 1 | 0 | 1.000 |

<figure class="fig">
<svg viewBox="0 0 480 224" role="img" aria-label="相关、时近、重要三项相加之后的四条得分">
<rect x="0.0" y="6.0" width="480.0" height="42.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="12.0" y="33.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--fg)">过敏</text><rect x="62.0" y="15.0" width="123.8" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="185.8" y="15.0" width="165.0" height="24.0" rx="2" style="fill:var(--warn)"/><text x="358.8" y="33.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1.750</text><text x="470.0" y="33.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">第 1</text><text x="12.0" y="81.0" font-size="17" text-anchor="start" style="fill:var(--muted)">上海</text><rect x="62.0" y="63.0" width="160.4" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="222.4" y="63.0" width="82.5" height="24.0" rx="2" style="fill:var(--warn)"/><text x="312.9" y="81.0" font-size="16" text-anchor="start" style="fill:var(--muted)">1.472</text><text x="470.0" y="81.0" font-size="16" text-anchor="end" style="fill:var(--muted)">第 3</text><rect x="0.0" y="102.0" width="480.0" height="42.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="12.0" y="129.0" font-size="17" text-anchor="start" font-weight="600" style="fill:var(--fg)">杭州</text><rect x="62.0" y="111.0" width="165.0" height="24.0" rx="2" style="fill:var(--accent)"/><rect x="227.0" y="111.0" width="38.1" height="24.0" rx="2" style="fill:var(--ok)"/><rect x="265.1" y="111.0" width="82.5" height="24.0" rx="2" style="fill:var(--warn)"/><text x="355.6" y="129.0" font-size="16" text-anchor="start" style="fill:var(--fg)">1.731</text><text x="470.0" y="129.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">第 2</text><text x="12.0" y="177.0" font-size="17" text-anchor="start" style="fill:var(--muted)">出差</text><rect x="62.0" y="159.0" width="165.0" height="24.0" rx="2" style="fill:var(--ok)"/><text x="235.0" y="177.0" font-size="16" text-anchor="start" style="fill:var(--muted)">1.000</text><text x="470.0" y="177.0" font-size="16" text-anchor="end" style="fill:var(--muted)">第 4</text><rect x="62.0" y="204.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="82.0" y="216.5" font-size="15" text-anchor="start" style="fill:var(--muted)">相关</text><rect x="154.0" y="204.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok)"/><text x="174.0" y="216.5" font-size="15" text-anchor="start" style="fill:var(--muted)">时近</text><rect x="246.0" y="204.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="266.0" y="216.5" font-size="15" text-anchor="start" style="fill:var(--muted)">重要</text>
</svg>
<figcaption>图 7　再加上橙色的重要。过敏没有绿条，靠最长的橙条升到第一；出差没有橙条，掉到最后。</figcaption>
</figure>

前两名是过敏和杭州，正好是订餐厅需要的两条。三张图连起来看，每一项各管一件事：蓝色找出沾边的，绿色在新旧之间偏向新的，橙色把要紧的托住。

写成一般的式子，三项前面各有一个权重，表示更看重哪一项。上面三个权重都是 1：

$$
\begin{aligned}
\text{得分} = \ & w_1 \cdot \text{相关} + w_2 \cdot \text{时近} \\
& + w_3 \cdot \text{重要}
\end{aligned}
$$

这个办法出自 2023 年的 Generative Agents。论文让 25 个由模型扮演的居民住在一个虚拟小镇里，每人的见闻一条条存下来，要做决定时就用这三项挑出几条。0.995、重要 1 到 10 分、权重都取 1，都是论文正文里的写法。

有两处和我们不一样。第一，论文的 $h$ 从这条记忆**上一次被取出来**算起，不是从说的那天：常用的一直新鲜，没人提的慢慢沉下去。第二，权重是要调的：作者公开的代码里，相关、时近、重要实际用的是 3、0.5、2。

<details class="pause"><summary>停一下：换成 3、0.5、2 这组权重，前两名会变吗？</summary>

不会。

过敏：$3 \times 0.75 + 0.5 \times 0 + 2 \times 1 = 4.25$。

杭州：$3 \times 1 + 0.5 \times 0.231 + 2 \times 0.5 \approx 4.115$。

上海：$3 \times 0.972 + 0 + 2 \times 0.5 \approx 3.917$。

出差：$0 + 0.5 \times 1 + 0 = 0.5$。

顺序一样，但上海离杭州近了：原来差 0.259，占杭州得分的 15%；现在差 0.199，只占 5%。时近的权重小了，新旧就更难分开。

</details>

<details class="pause"><summary>停一下：0.995 对这个助手来说忘得太快了，30 天就只剩 0.027。想让 30 天正好剩一半，系数该取多少？</summary>

30 天是 720 h。要找一个数，720 个它连乘正好等于 0.5，也就是 0.5 开 720 次方：

$$
0.5^{1/720} \approx 0.99904
$$

和 0.995 看上去只差千分之四，连乘几百次，差别就很大了。0.995 是给小镇用的，那里一天要发生很多事；你的系统多久用一次，系数就该跟着调。

</details>

## 放进窗口的是什么

把挑出来的两条接在系统提示后面，12 月 7 日的请求变成：

```
程序  你是一个生活助手，可以查餐厅、订位子。今天是 2026-12-07，周一。
程序  关于用户的记忆：
程序  - 对花生过敏（2026-11-07）
程序  - 住在杭州（2026-11-17）
用户  帮我订今晚的餐厅，两个人。
```

只多了 33 个 token（标题那行 6 个，两条是 14 个和 13 个），模型就知道该在杭州找，还要避开花生。

每条后面都带着日期。这几个 token 不能省，原因马上就看得到。

## 排第三的那条，已经不成立了

现在多带一条，取前三。第三名是「住在上海」，1.472 分。窗口里又同时出现了两个地址。

这时日期能帮上忙：模型看到 11 月 7 日和 11 月 17 日，多半会信后一个。没有日期，它就只能猜。

可是只要数字稍微动一动，情况会更糟。重要分是模型打的，同一句「住在上海」，这次打 6 分，下次可能打 8 分。换成 8 分，重要这一项从 0.5 变成 $(8 - 3)/(9 - 3) \approx 0.833$，它的得分是

$$
0.972 + 0 + 0.833 \approx 1.806
$$

超过了杭州的 1.731，也超过了过敏的 1.750，**旧地址排到了第一**。

打分只排先后，不管真假。「住在上海」已经不成立了，再怎么调权重，它也还在那里等着被取出来。要治本，得在**写**的时候处理。

## 第二步：写入之前先对账

回到 11 月 17 日，抽取刚交出一条「住在杭州」。这次不直接加，先做两件事。

**先找相近的旧条目。** 拿新的这条去和已有的比相似度，取最像的几条。这时笔记里只有两条，全拿出来。（Mem0 的论文里取 10 条。）

**再问模型怎么处理。** 把新的和旧的放在一起，让它从四种里选一种：

```
程序  新的一条：住在杭州（2026-11-17）
程序  已有的相近条目：
程序  [1] 住在上海（2026-11-07）
程序  [2] 对花生过敏（2026-11-07）
程序  怎么处理？从「新增、更新、作废、不动」里选，
程序  写出编号和理由。
```

模型写出：

```json
{ "处理": "作废", "编号": 1,
  "理由": "同一个人的住址，新的说法取代旧的" }
```

程序照着办：把第 1 条作废，再把新的一条加进去。

<figure class="fig">
<svg viewBox="0 0 480 260" role="img" aria-label="新的一条住在杭州写入之前先和旧条目对账">
<text x="8.0" y="26.0" font-size="15" text-anchor="start" style="fill:var(--muted)">新来的一条</text><rect x="150.0" y="6.0" width="150.0" height="34.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="225.0" y="28.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">住在杭州</text><line x1="225.0" y1="44.0" x2="225.0" y2="60.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M225.0 68.0 L221.3 59.8 L228.7 59.8 z" style="fill:var(--muted)"/><text x="236.0" y="61.0" font-size="15" text-anchor="start" style="fill:var(--muted)">找相近的</text><text x="8.0" y="92.0" font-size="15" text-anchor="start" style="fill:var(--muted)">已有的</text><rect x="100.0" y="72.0" width="150.0" height="34.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="175.0" y="94.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">[1] 住在上海</text><rect x="262.0" y="72.0" width="150.0" height="34.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="337.0" y="94.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">[2] 对花生过敏</text><line x1="225.0" y1="110.0" x2="225.0" y2="126.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M225.0 134.0 L221.3 125.8 L228.7 125.8 z" style="fill:var(--muted)"/><text x="236.0" y="127.0" font-size="15" text-anchor="start" style="fill:var(--muted)">问模型：作废 [1]，再加新的</text><text x="8.0" y="160.0" font-size="15" text-anchor="start" style="fill:var(--muted)">笔记变成</text><rect x="100.0" y="140.0" width="150.0" height="34.0" rx="6" style="fill:none;stroke:var(--line);stroke-width:1.4;stroke-dasharray:5 4"/><text x="175.0" y="162.8" font-size="16" text-anchor="middle" style="fill:var(--muted)">住在上海</text><text x="264.0" y="162.5" font-size="16" text-anchor="start" style="fill:var(--muted)">到 11 月 17 日为止</text><rect x="100.0" y="180.0" width="150.0" height="34.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="175.0" y="202.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">对花生过敏</text><rect x="100.0" y="220.0" width="150.0" height="34.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="175.0" y="242.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">住在杭州</text><text x="264.0" y="242.5" font-size="16" text-anchor="start" style="fill:var(--muted)">11 月 17 日起</text>
</svg>
<figcaption>图 8　写入之前多走两步：找相近的，问怎么处理。虚线框的那条作废了，但还留着。</figcaption>
</figure>

四种处理各有各的用处：

| 用户说 | 已有的 | 处理 |
| --- | --- | --- |
| 下周三去北京出差 | 没有相近的 | **新增** |
| 花生酱也不能吃 | 对花生过敏 | **更新**：改成「对花生过敏，花生酱也不能吃」 |
| 我搬到杭州了 | 住在上海 | **作废**旧的，再加新的 |
| 我对花生过敏，别忘了 | 对花生过敏 | **不动** |

更新和作废容易混。区别是：旧的那条还对，只是不全，就**更新**；旧的不再成立了，就**作废**。

对账靠模型判断，会判错。「下周在上海住两晚」不是搬家，它要是当成搬家，就把「住在杭州」作废了。所以作废的条目不该真的删掉，下一节讲怎么留着。

也有人反过来做。Mem0 的论文（2025 年）就是上面这套四选一，只是它的「作废」是直接删掉；2026 年 4 月它换了新算法，写入时**只加不改**，旧的一条不动，等到取的时候再按时间排出哪条是现在的。两边各有代价：写时对账，判错一次就改坏一条；只加不改，什么都不会丢，但每次读都要重新分辨新旧。这件事还没有定论。像住址这样同一时间只有一个值的，写的时候对掉更省事。

## 旧的别盖掉，标上失效日期

「作废」具体怎么做？最直接的是用新的盖掉旧的。盖掉之后，12 月 7 日用户问了一句：

> 11 月 10 日我下的那单，寄到哪个地址了？

那时他还住在上海。可是笔记里的住址只剩「住在杭州」一条，再早住在哪，已经没有记录了。助手手里只有这一个地址，多半就照着答杭州，答错了。

换个做法，每条带两个日期：从哪天起成立，到哪天为止。搬家那天，旧的那条不删，只填上「到 11 月 17 日为止」：

<figure class="fig">
<svg viewBox="0 0 480 262" role="img" aria-label="盖掉旧地址和给旧地址标失效日期两种做法的对比">
<text x="8.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">盖掉旧的：只剩一条</text><text x="8.0" y="74.0" font-size="16" text-anchor="start" style="fill:var(--fg)">住在杭州</text><rect x="210.4" y="56" width="251.6" height="26" rx="4" style="fill:color-mix(in srgb,var(--fg) 16%,transparent);stroke:var(--fg);stroke-width:1.3"/><text x="456.0" y="74.5" font-size="15" text-anchor="end" style="fill:var(--fg)">→</text><text x="138.3" y="74.5" font-size="15" text-anchor="start" style="fill:var(--muted)">没有记录</text><text x="8.0" y="128.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">标上失效日期：两条都在</text><text x="8.0" y="182.0" font-size="16" text-anchor="start" style="fill:var(--fg)">住在上海</text><rect x="96.0" y="164" width="114.4" height="26" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.3"/><text x="8.0" y="218.0" font-size="16" text-anchor="start" style="fill:var(--fg)">住在杭州</text><rect x="210.4" y="200" width="251.6" height="26" rx="4" style="fill:color-mix(in srgb,var(--fg) 16%,transparent);stroke:var(--fg);stroke-width:1.3"/><text x="456.0" y="218.5" font-size="15" text-anchor="end" style="fill:var(--fg)">→</text><line x1="130.3" y1="46.0" x2="130.3" y2="88.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="130.3" y="40.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">11 月 10 日</text><line x1="439.1" y1="46.0" x2="439.1" y2="88.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="439.1" y="40.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">12 月 7 日</text><line x1="130.3" y1="154.0" x2="130.3" y2="232.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="130.3" y="148.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">11 月 10 日</text><line x1="439.1" y1="154.0" x2="439.1" y2="232.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="439.1" y="148.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">12 月 7 日</text><line x1="210.4" y1="226.0" x2="210.4" y2="238.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/><text x="210.4" y="254.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">11 月 17 日搬家</text>
</svg>
<figcaption>图 9　两条竖线是两个问题问的日子。上半边，11 月 10 日那条线什么也碰不到；下半边，它碰到的是上海。带箭头的表示还没有截止日期。</figcaption>
</figure>

问哪一天的事，就找那一天成立的那条：起始日期不晚于那天，截止日期晚于那天。

- 11 月 10 日：上海是 11 月 7 日到 11 月 17 日，包含；杭州从 11 月 17 日开始，不包含。答**上海**。
- 12 月 7 日：上海已经截止；杭州没有截止日期。答**杭州**。

一条都没丢，两个问题都答对了。万一对账时判错，把截止日期去掉就恢复了。

Zep（它的开源部分叫 Graphiti）就是这样存的：新的事实和旧的冲突时，把旧的失效时间设成新的生效时间。它还多记一对日期：系统在哪天知道的、在哪天改掉的。要分开记，是因为「哪天成立」和「哪天说的」可以不是同一天，下面就是一个例子。

<details class="pause"><summary>停一下：12 月 7 日用户又说：「其实我 11 月 14 日就搬了，只是 17 日才告诉你。」笔记里要改哪几处？</summary>

两处。「住在上海」的截止日期从 11 月 17 日改成 11 月 14 日；「住在杭州」的起始日期从 11 月 17 日改成 11 月 14 日。

「哪天说的」不用改，还是 11 月 17 日。

改完之后，再问「11 月 15 日住在哪」，答案就从上海变成了杭州。

</details>

## 有的事，写的时候就知道哪天过期

还有一条没处理：12 月 2 日的出差。到了 12 月 7 日，人早就回来了，它却还占着位置。前面只算相关和时近的那次，两个名额里就有一个给了它。

它不用等别人来作废。住一晚，12 月 3 日就结束，写进去的时候就能把截止日期填好。每次取之前，先把已经截止的去掉，再打分：

<figure class="fig">
<svg viewBox="0 0 480 194" role="img" aria-label="四条记忆各自成立的时间段，12 月 7 日只剩两条">
<text x="8.0" y="53.0" font-size="17" text-anchor="start" style="fill:var(--fg)">过敏</text><rect x="96.0" y="34" width="366.0" height="26" rx="4" style="fill:color-mix(in srgb,var(--fg) 16%,transparent);stroke:var(--fg);stroke-width:1.3"/><text x="456.0" y="52.5" font-size="15" text-anchor="end" style="fill:var(--fg)">→</text><text x="8.0" y="93.0" font-size="17" text-anchor="start" style="fill:var(--muted)">上海</text><rect x="96.0" y="74" width="114.4" height="26" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.3"/><text x="218.4" y="92.5" font-size="15" text-anchor="start" style="fill:var(--muted)">到 11 月 17 日</text><text x="8.0" y="133.0" font-size="17" text-anchor="start" style="fill:var(--fg)">杭州</text><rect x="210.4" y="114" width="251.6" height="26" rx="4" style="fill:color-mix(in srgb,var(--fg) 16%,transparent);stroke:var(--fg);stroke-width:1.3"/><text x="456.0" y="132.5" font-size="15" text-anchor="end" style="fill:var(--fg)">→</text><text x="8.0" y="173.0" font-size="17" text-anchor="start" style="fill:var(--muted)">出差</text><rect x="381.9" y="154" width="11.4" height="26" rx="4" style="fill:none;stroke:var(--muted);stroke-width:1.3"/><text x="373.9" y="172.5" font-size="15" text-anchor="end" style="fill:var(--muted)">12 月 2 日到 3 日</text><line x1="439.1" y1="26.0" x2="439.1" y2="188.0" style="stroke:var(--fg);stroke-width:2;fill:none"/><text x="439.1" y="18.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">12 月 7 日</text>
</svg>
<figcaption>图 10　每一横条是这条记忆成立的时间。在竖线左边就到头的两条，今天不参加排名。</figcaption>
</figure>

看竖线左边：上海和出差都已经到头，去掉。剩下过敏和杭州，正好都有用。

去掉的只是**已经截止**的，还没开始的要留着。比如 11 月 30 日问「这几天要准备什么」，出差还没开始，却正用得上。这也是为什么它只管几天，仍然值得记。

按「什么时候会失效」，要记的事可以分成四种：

| 哪一种 | 例子 | 写的时候 |
| --- | --- | --- |
| 一直成立 | 对花生过敏 | 不填截止日期 |
| 会变，不知道哪天变 | 住在杭州 | 不填，等新的说法来作废它 |
| 知道哪天结束 | 12 月 2 日出差 | 当场填好截止日期 |
| 随时在变 | 气温、余票 | 不记，用的时候现查 |

## 半年以后：几百条

四条的问题都修好了。现在放大。假设每天新增 3 条，半年 180 天是 540 条，加上最早的过敏，一共 541 条，而且都没有过期。

一条平均 16 个 token（按上面四条算），全部带上是 $541 \times 16 = 8{,}656$ 个，每次请求都要带，其中绝大多数和眼前的问题无关。只取前 5 条，是 80 个。

取前 5 条够不够？让程序模拟一遍。假设新增的条目里八分之一和吃有关（余弦在 0.55 到 0.85 之间随机），其余和吃无关（0.10 到 0.45），重要分在 1 到 6 之间随机；过敏那条还是余弦 0.62、重要 9。每天都问一次「帮我订今晚的餐厅」，用三项打分，看过敏排第几：

<figure class="fig">
<svg viewBox="0 0 480 228" role="img" aria-label="半年里过敏这条记忆每天的排名">
<rect x="58.0" y="8.0" width="412.0" height="109.2" rx="3" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><line x1="58.0" y1="117.2" x2="470.0" y2="117.2" style="stroke:var(--fg);stroke-width:1.2;stroke-dasharray:5 4;fill:none"/><text x="50.0" y="21.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 1</text><text x="50.0" y="66.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 3</text><text x="50.0" y="111.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 5</text><text x="50.0" y="156.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 7</text><text x="50.0" y="201.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 9</text><polyline points="58.0,38.5 60.3,38.5 62.6,61.0 64.9,61.0 67.2,38.5 69.5,61.0 71.8,83.5 74.1,61.0 76.4,38.5 78.7,61.0 81.0,83.5 83.3,61.0 85.6,83.5 87.9,106.0 90.2,83.5 92.5,128.5 94.8,128.5 97.1,128.5 99.4,128.5 101.7,106.0 104.0,106.0 106.3,83.5 108.6,106.0 110.9,83.5 113.2,83.5 115.5,61.0 117.8,61.0 120.1,83.5 122.4,38.5 124.7,38.5 127.1,61.0 129.4,61.0 131.7,106.0 134.0,128.5 136.3,61.0 138.6,106.0 140.9,83.5 143.2,61.0 145.5,83.5 147.8,83.5 150.1,128.5 152.4,173.5 154.7,173.5 157.0,196.0 159.3,151.0 161.6,61.0 163.9,61.0 166.2,83.5 168.5,106.0 170.8,128.5 173.1,128.5 175.4,106.0 177.7,83.5 180.0,128.5 182.3,128.5 184.6,106.0 186.9,61.0 189.2,38.5 191.5,61.0 193.8,61.0 196.1,83.5 198.4,83.5 200.7,16.0 203.0,38.5 205.3,83.5 207.6,106.0 209.9,128.5 212.2,151.0 214.5,151.0 216.8,151.0 219.1,173.5 221.4,196.0 223.7,106.0 226.0,128.5 228.3,151.0 230.6,106.0 232.9,106.0 235.2,128.5 237.5,106.0 239.8,106.0 242.1,83.5 244.4,106.0 246.7,61.0 249.0,106.0 251.3,128.5 253.6,128.5 255.9,151.0 258.2,196.0 260.5,196.0 262.8,173.5 265.2,128.5 267.5,151.0 269.8,128.5 272.1,61.0 274.4,38.5 276.7,61.0 279.0,106.0 281.3,83.5 283.6,106.0 285.9,83.5 288.2,106.0 290.5,106.0 292.8,83.5 295.1,83.5 297.4,61.0 299.7,61.0 302.0,83.5 304.3,128.5 306.6,83.5 308.9,128.5 311.2,106.0 313.5,83.5 315.8,61.0 318.1,83.5 320.4,83.5 322.7,106.0 325.0,106.0 327.3,128.5 329.6,128.5 331.9,61.0 334.2,61.0 336.5,61.0 338.8,61.0 341.1,83.5 343.4,61.0 345.7,83.5 348.0,106.0 350.3,128.5 352.6,106.0 354.9,106.0 357.2,106.0 359.5,128.5 361.8,106.0 364.1,106.0 366.4,128.5 368.7,128.5 371.0,151.0 373.3,173.5 375.6,151.0 377.9,128.5 380.2,128.5 382.5,128.5 384.8,128.5 387.1,61.0 389.4,61.0 391.7,61.0 394.0,83.5 396.3,83.5 398.6,106.0 400.9,106.0 403.3,151.0 405.6,106.0 407.9,128.5 410.2,128.5 412.5,151.0 414.8,128.5 417.1,128.5 419.4,106.0 421.7,106.0 424.0,83.5 426.3,128.5 428.6,128.5 430.9,128.5 433.2,128.5 435.5,128.5 437.8,83.5 440.1,106.0 442.4,106.0 444.7,61.0 447.0,61.0 449.3,83.5 451.6,83.5 453.9,61.0 456.2,38.5 458.5,106.0 460.8,106.0 463.1,83.5 465.4,83.5 467.7,106.0 470.0,173.5" style="stroke:var(--line);stroke-width:1;fill:none"/><circle cx="58.0" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="60.3" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="62.6" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="64.9" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="67.2" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="69.5" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="71.8" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="74.1" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="76.4" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="78.7" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="81.0" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="83.3" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="85.6" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="87.9" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="90.2" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="92.5" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="94.8" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="97.1" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="99.4" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="101.7" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="104.0" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="106.3" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="108.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="110.9" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="113.2" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="115.5" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="117.8" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="120.1" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="122.4" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="124.7" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="127.1" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="129.4" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="131.7" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="134.0" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="136.3" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="138.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="140.9" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="143.2" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="145.5" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="147.8" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="150.1" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="152.4" cy="173.5" r="3.2" style="fill:var(--fg)"/><circle cx="154.7" cy="173.5" r="3.2" style="fill:var(--fg)"/><circle cx="157.0" cy="196.0" r="3.2" style="fill:var(--fg)"/><circle cx="159.3" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="161.6" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="163.9" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="166.2" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="168.5" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="170.8" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="173.1" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="175.4" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="177.7" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="180.0" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="182.3" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="184.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="186.9" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="189.2" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="191.5" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="193.8" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="196.1" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="198.4" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="200.7" cy="16.0" r="2.2" style="fill:var(--muted)"/><circle cx="203.0" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="205.3" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="207.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="209.9" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="212.2" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="214.5" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="216.8" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="219.1" cy="173.5" r="3.2" style="fill:var(--fg)"/><circle cx="221.4" cy="196.0" r="3.2" style="fill:var(--fg)"/><circle cx="223.7" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="226.0" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="228.3" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="230.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="232.9" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="235.2" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="237.5" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="239.8" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="242.1" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="244.4" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="246.7" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="249.0" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="251.3" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="253.6" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="255.9" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="258.2" cy="196.0" r="3.2" style="fill:var(--fg)"/><circle cx="260.5" cy="196.0" r="3.2" style="fill:var(--fg)"/><circle cx="262.8" cy="173.5" r="3.2" style="fill:var(--fg)"/><circle cx="265.2" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="267.5" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="269.8" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="272.1" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="274.4" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="276.7" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="279.0" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="281.3" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="283.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="285.9" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="288.2" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="290.5" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="292.8" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="295.1" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="297.4" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="299.7" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="302.0" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="304.3" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="306.6" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="308.9" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="311.2" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="313.5" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="315.8" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="318.1" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="320.4" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="322.7" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="325.0" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="327.3" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="329.6" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="331.9" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="334.2" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="336.5" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="338.8" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="341.1" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="343.4" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="345.7" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="348.0" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="350.3" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="352.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="354.9" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="357.2" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="359.5" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="361.8" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="364.1" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="366.4" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="368.7" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="371.0" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="373.3" cy="173.5" r="3.2" style="fill:var(--fg)"/><circle cx="375.6" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="377.9" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="380.2" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="382.5" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="384.8" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="387.1" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="389.4" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="391.7" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="394.0" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="396.3" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="398.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="400.9" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="403.3" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="405.6" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="407.9" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="410.2" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="412.5" cy="151.0" r="3.2" style="fill:var(--fg)"/><circle cx="414.8" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="417.1" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="419.4" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="421.7" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="424.0" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="426.3" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="428.6" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="430.9" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="433.2" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="435.5" cy="128.5" r="3.2" style="fill:var(--fg)"/><circle cx="437.8" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="440.1" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="442.4" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="444.7" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="447.0" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="449.3" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="451.6" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="453.9" cy="61.0" r="2.2" style="fill:var(--muted)"/><circle cx="456.2" cy="38.5" r="2.2" style="fill:var(--muted)"/><circle cx="458.5" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="460.8" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="463.1" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="465.4" cy="83.5" r="2.2" style="fill:var(--muted)"/><circle cx="467.7" cy="106.0" r="2.2" style="fill:var(--muted)"/><circle cx="470.0" cy="173.5" r="3.2" style="fill:var(--fg)"/><text x="58.0" y="222.0" font-size="15" text-anchor="start" style="fill:var(--muted)">第 1 天</text><text x="193.8" y="222.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 60 天</text><text x="331.9" y="222.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">第 120 天</text><text x="470.0" y="222.0" font-size="15" text-anchor="end" style="fill:var(--muted)">第 180 天</text>
</svg>
<figcaption>图 11　每个点是一天。虚线以上进了前 5，虚线以下的 59 个大点，是没取到过敏的日子。</figcaption>
</figure>

它的排名一直在上下跳：最近几天要是正好聊了好几次吃的，那几条又新又像，就把它挤到后面。180 天里有 **59 天**排在第 5 名之后，那几天助手不知道你过敏。（换 200 组随机数再算，平均是 46 天。这些比例都是假设的，换一组假设，天数会变。）

麻烦的是它**时灵时不灵**。昨天还记得，今天忘了，你很难发现。

调权重有用。换成 3、0.5、2，同样的 180 天一天都没漏。可是换个说法，问「帮我点一份下午茶」，假设过敏的余弦只有 0.30，同一组权重又漏掉 167 天。对一个问题调好了，换个问题未必还行。

## 有些事不参加排名

漏一次就可能出事的，不该去碰运气。把它从排名里拿出来，**每次都读**：

<figure class="fig">
<svg viewBox="0 0 480 246" role="img" aria-label="常驻的几条整份读进窗口，按需的几百条打分取前五条">
<rect x="8.0" y="12.0" width="178.0" height="84.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.8"/><text x="97.0" y="38.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">常驻</text><text x="97.0" y="62.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">对花生过敏</text><text x="97.0" y="84.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">住在杭州</text><rect x="8.0" y="114.0" width="178.0" height="124.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.5"/><text x="97.0" y="140.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">按需</text><text x="97.0" y="167.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">其余几百条</text><text x="97.0" y="193.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">先去掉失效的</text><text x="97.0" y="217.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">再打分排名</text><line x1="192.0" y1="60.0" x2="303.3" y2="104.3" style="stroke:var(--fg);stroke-width:2;fill:none"/><path d="M310.0 107.0 L301.0 107.4 L303.7 100.5 z" style="fill:var(--fg)"/><text x="248.0" y="62.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">整份读</text><line x1="192.0" y1="176.0" x2="303.0" y2="152.5" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M310.0 151.0 L302.7 156.3 L301.2 149.1 z" style="fill:var(--muted)"/><text x="248.0" y="192.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">取前 5 条</text><rect x="302.0" y="12.0" width="170.0" height="226.0" rx="6" style="fill:none;stroke:var(--fg);stroke-width:1.8"/><text x="387.0" y="38.0" font-size="17" text-anchor="middle" font-weight="600" style="fill:var(--fg)">这次的窗口</text><rect x="316.0" y="52.0" width="142.0" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.3"/><text x="387.0" y="74.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">系统提示</text><rect x="316.0" y="95.0" width="142.0" height="34.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.3"/><text x="387.0" y="117.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">常驻的 2 条</text><rect x="316.0" y="138.0" width="142.0" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.3"/><text x="387.0" y="160.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">取来的 5 条</text><rect x="316.0" y="181.0" width="142.0" height="34.0" rx="6" style="fill:none;stroke:var(--muted);stroke-width:1.3"/><text x="387.0" y="203.5" font-size="16" text-anchor="middle" style="fill:var(--fg)">用户的话</text>
</svg>
<figcaption>图 12　上面一路不打分，每次都在；下面一路参加排名，取到哪几条看问题。</figcaption>
</figure>

- **常驻**：很少的几条，每次会话开头固定放进去。标准有三条：管得久、很多问题都用得上、漏掉的代价大。过敏在里面，现在的住址也可以在里面。
- **按需**：其余几百条留在外面，打分取前几条。

常驻两条加按需五条，一共 $14 + 13 + 80 = 107$ 个 token，过敏一天都不会漏。

常驻不能贪多。每一条都要在每一次请求里付钱，而且内容一长，模型就不那么照着做了，Claude Code 的文档也这样提醒。它的自动记忆给常驻部分定了上限：每次开头只读 `MEMORY.md` 的前 200 行或前 25 KB，先到哪个算哪个；这个文件主要当目录用，细节写在别的文件里，用到时再打开。

笔记怎么存，也有两种做法。LangGraph 的文档分别叫 profile 和 collection：

| | 档案（profile） | 条目（collection） |
| --- | --- | --- |
| 长什么样 | 一份固定的表：住址、忌口…… | 一条一条，数量不限 |
| 怎么改 | 改对应的那一格 | 新增、更新、作废 |
| 怎么读 | 整份读 | 打分取几条 |
| 容易出什么错 | 越写越长，重写一遍时丢了某一格 | 重复、矛盾、找不到 |

常驻的就那么几格，每次整份读，适合写成档案；按需的有几百条，每次只挑几条，适合写成条目。

## 记错了怎么办

前面都假设写进去的是对的。换一个新例子。11 月 24 日用户说：

> 给我妈订个蛋糕，她不吃芒果。

抽取的时候丢了主语，写成了「不吃芒果」。从这天起，每次推荐吃的，助手都替**用户**避开芒果。

<figure class="fig">
<svg viewBox="0 0 480 260" role="img" aria-label="一条抽错的记忆怎样一次次被用到，又怎样靠对照原话改过来">
<text x="8.0" y="26.0" font-size="15" text-anchor="start" style="fill:var(--muted)">原话</text><rect x="74.0" y="6.0" width="300.0" height="34.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent)"/><text x="86.0" y="29.0" font-size="16" text-anchor="start" style="fill:var(--fg)">给我妈订个蛋糕，她不吃芒果</text><line x1="150.0" y1="44.0" x2="150.0" y2="64.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M150.0 72.0 L146.3 63.8 L153.7 63.8 z" style="fill:var(--muted)"/><text x="162.0" y="64.0" font-size="15" text-anchor="start" style="fill:var(--muted)">抽取时丢了「我妈」</text><text x="8.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--muted)">笔记</text><rect x="74.0" y="76.0" width="152.0" height="36.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="150.0" y="99.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">不吃芒果</text><line x1="150.0" y1="116.0" x2="137.1" y2="143.5" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M134.0 150.0 L134.2 141.0 L140.8 144.1 z" style="fill:var(--muted)"/><rect x="74.0" y="154.0" width="124.0" height="54.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="136.0" y="175.9" font-size="15" text-anchor="middle" style="fill:var(--fg)">11 月 27 日</text><text x="136.0" y="196.9" font-size="14" text-anchor="middle" style="fill:var(--muted)">替用户避开芒果</text><line x1="176.0" y1="116.0" x2="261.2" y2="147.5" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M268.0 150.0 L259.0 150.6 L261.6 143.7 z" style="fill:var(--muted)"/><rect x="208.0" y="154.0" width="124.0" height="54.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="270.0" y="175.9" font-size="15" text-anchor="middle" style="fill:var(--fg)">12 月 1 日</text><text x="270.0" y="196.9" font-size="14" text-anchor="middle" style="fill:var(--muted)">替用户避开芒果</text><line x1="202.0" y1="116.0" x2="394.9" y2="148.8" style="stroke:var(--muted);stroke-width:2;fill:none"/><path d="M402.0 150.0 L393.3 152.2 L394.5 145.0 z" style="fill:var(--muted)"/><rect x="342.0" y="154.0" width="124.0" height="54.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="404.0" y="175.9" font-size="15" text-anchor="middle" style="fill:var(--fg)">12 月 7 日</text><text x="404.0" y="196.9" font-size="14" text-anchor="middle" style="fill:var(--muted)">替用户避开芒果</text><path d="M382 23 H440 V94 H240" style="stroke:var(--fg);stroke-width:1.8;stroke-dasharray:6 4;fill:none"/><path d="M232 94 l10 -5 v10 z" style="fill:var(--fg)"/><text x="336.0" y="86.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">后台对照原话</text><text x="8.0" y="240.0" font-size="15" text-anchor="start" style="fill:var(--muted)">改成</text><rect x="74.0" y="220.0" width="152.0" height="34.0" rx="6" style="fill:color-mix(in srgb,var(--fg) 7%,transparent);stroke:var(--fg);stroke-width:1.4"/><text x="150.0" y="242.8" font-size="16" text-anchor="middle" style="fill:var(--fg)">妈妈不吃芒果</text>
</svg>
<figcaption>图 13　从上往下看：抽错一次，后面每次都照着错。虚线是补救的办法：拿笔记回去对原话。</figcaption>
</figure>

这种错很难自己消失。它不会报错，用户最多觉得奇怪，怎么从来不推荐芒果；助手每次都照着它做，看起来一切正常。如果时近是从上一次取出来算起，它越被用到就越新鲜，排名还会越来越靠前。

要发现它，得拿它去对**原话**。这就是抽取时要附上原话的原因。对照可以放在后台做：隔一段时间，让模型把条目和当时的原话一条条比，「不吃芒果」对上「她不吃芒果」，就看得出少了主语，改成「妈妈不吃芒果」。

Anthropic 把这种后台整理叫 dreaming。前面那篇文章里有一个例子：Claude 玩宝可梦时，把一座建筑在地图的哪一边记反了，照着这条笔记走，三次掉回同一条路，最后没走到下一座城市；让它对照会话记录查一遍，笔记改对了，就一路走了过去。

真实产品会错在哪里？LongMemEval 是 2024 年的一套测试，专门考聊天助手的长期记忆。作者在 2024 年 8 月用 97 个问题试了两个产品。同样是 GPT-4o，直接读完全部对话再回答，对 91.8%；用 ChatGPT 当时的记忆功能，对 57.7%；用 Coze 的，对 33.0%。看原因，Coze 多半是**没记下来**，ChatGPT 是记下来了，后来**改写时弄丢了**。正好是这一讲的两步：抽取和对账。（产品早已更新，这组数字只说明错会出在哪里。）

## 看得见，改得了，删得掉

记忆是关于用户的，用户说了算。至少要做到三件事。

**看得见。** 有一页能列出记了哪些，每条附上原话和日期。用户自己就是最好的检查员，「不吃芒果」他看一眼就知道不对。

**改得了。** 用户改过的，优先于模型写的，下次整理时不许改回去。

**删得掉。** 这一件最容易做一半。假设用户删掉了「对花生过敏」这一条，一共有几处要处理？

1. 条目本身，包括标了失效日期、平时看不见的那些。
2. 从它抄出去的：常驻的那几行、写过的摘要、向量库里的那个向量。
3. 旧对话的原文。11 月 7 日那句话还在，下次后台整理读到它，会**重新抽取一遍**，删掉的又回来了。

现在的产品也要分开删。按 OpenAI 的帮助文档，删掉聊天不会同时删掉由它存下来的记忆，要去掉一条，记忆和当初说起它的那次聊天都得删；删掉的记忆，日志可能再保留最多 30 天。

还有一样要先问过用户再记：敏感信息。Claude 的聊天产品默认不把健康、宗教、政治倾向这类内容写进记忆，要用户自己打开开关。过敏正是健康信息：这一讲里最有用的一条，也是最该先问一句「要我记住吗」的一条。

<details class="pause"><summary>停一下：用户删掉了「住在上海」这条，第二天又在记忆页里看到它。最可能是哪一处没处理？</summary>

旧对话的原文。11 月 7 日的对话里还写着「我住上海」，后台整理时又读到它，当成新的事实抽了出来。

办法是把那次对话也删掉，或者记下「用户删过这一条」，以后抽到同样的内容就跳过。

如果是从向量库或摘要里漏出来的，助手的回答里可能还会带出它，但记忆页上不会多出一条。

</details>

## 实验里讲了什么

1. **记什么**：九句话，自己勾要记的，看后来的六个问题能答对几个，哪一条记了反而答错。
2. **忘得多快**：拖衰减系数，看每条记忆还剩多少、半衰期是几天；打开「用到就重新计时」，看论文里的算法。
3. **打分台**：四条记忆，换问题、换日期、拖三个权重。默认就是正文的 1.750 和 1.731；把「住在上海」的重要分改成 8，看旧地址怎么排到第一。
4. **写入对账**：依次来八句话，先自己选怎么处理，再看只新增、覆盖、标失效日期三种做法各答对哪几问。
5. **半年以后**：每天新增几条、取前几条自己定，看过敏那条哪些天漏掉，再打开常驻。
6. **查一遍记忆**：六条记忆，对着原话找出记错的、过期的、不该记的，再把其中一条删干净。

## 和前后两讲的关系

上一讲的 RAG 从一批写好的资料里找答案，资料自己不会变。这一讲借用了它的向量和余弦，多出来的全是「会变」带来的事：时间、轻重、对账、失效、删除。

这里的记忆是关于**用户**的，跨越不同的任务。同一个任务太长，一个窗口做不完，要交接给下一个窗口，是另一回事，留给《一个窗口做不完的活》那一讲。

下一讲换一样东西找：几千个代码文件里，Agent 怎么找到该改的那一行。代码里的名字是确切的，除了比意思，还可以一个字一个字地比。

## 延伸阅读

- Joon Sung Park et al., *Generative Agents: Interactive Simulacra of Human Behavior* (2023)，三项打分的出处；权重 3、0.5、2 见作者公开代码里的 `retrieve.py`
- Prateek Chhikara et al., *Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory* (2025)，新增、更新、删除、不动四选一；只加不改的新算法见 Mem0 仓库的 README（2026 年 4 月）
- Preston Rasmussen et al., *Zep: A Temporal Knowledge Graph Architecture for Agent Memory* (2025)，失效日期与两条时间线
- Di Wu et al., *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory* (2024)
- Anthropic, *The components of agent memory* (2026)，宝可梦的两个例子和后台整理
- LangChain 文档 *Memory overview*，profile 与 collection、hot path 与 background
- Claude Code 文档的 *Auto memory* 一节，OpenAI 的 *Reuse memory and history across sessions*，以及 ChatGPT、Claude 帮助中心关于记忆的页面（2026 年 12 月 28 日查）
