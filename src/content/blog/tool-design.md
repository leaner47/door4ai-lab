---
title: "给模型写工具：同一个功能，换个写法为什么就好用了"
description: "工具的使用者是模型：它读结果要一个 token 一个 token 地读，抄编号可能抄错，看到「400」不知道怎么改。用网店客服的一句话「小王上周买的耳机到哪了？」把同一个功能写三版：先把三个现成接口原样包成工具，再合并成一个，最后把参数名、返回字段、截断提示和报错都写给模型看，再用 12 个小任务量一量改好了多少。六个实验。"
pubDate: 2026-12-28
tags: ["Agent", "工具设计", "tool use", "评测"]
lab: /labs/tool-design/
series: ai-mastery
order: 102
---

<!-- 本文由 labs-src/tool-design/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

给别的程序写接口，和给模型写工具，是两件事。程序和模型擅长的正好相反：

| 要做的事 | 交给程序 | 交给模型 |
| --- | --- | --- |
| 从 40 张订单里挑 1 张 | 一个循环 | 把 5,966 个 token 从头读到尾 |
| 抄一个 32 位的编号 | 不会错 | 每个 token 都可能抄错 |
| 收到 `400 invalid date`（日期无效） | 程序员去翻文档 | 只能换个写法再猜 |

所以写工具的办法是：程序擅长的事留在程序里做完；交给模型的，只有它下一步用得上、而且读得懂的东西。

这一讲用网店客服的一句话走到底：**「小王上周买的耳机到哪了？」** 同一个功能写三版，每一版都在同一份数据上真的跑一遍。

## 例子：一家小网店

店员在聊天框里打字问，客服助手去后台查。先把条件说全：

- 今天是 2026-12-28，周一。模型自己不知道今天几号，所以系统提示里写着这一句。「上周」就是 12-21 到 12-27。
- 店里有 12 位顾客、40 张订单，都是这个月下的，今天还没有新订单。（数据是编的。）
- 后台早就有三个接口，店里的网页一直在用：`list_customers()` 给出全部顾客，`list_orders()` 给出全部订单，`get_shipping(id)` 按订单编号查物流。

token 的数法和上一讲一样：工具清单、便条、结果都写进那套对话模板，用同一个分词器数。

还有一点要先讲明白。这一讲里的「模型」是**一段写死的规则**，它在每一步写什么便条，是按规则推出来的，不是真模型的输出；五条规则在后面的评测一节列出。工具、数据、报错和 token 数都是真的执行、真的数出来的。

## 第一版：把三个接口原样包成工具

最省事的做法，是接口有什么就包什么。工具清单里是这三条，一行一个，加起来 144 个 token（数的时候带上了模板要求的外壳 `{"type": "function", …}`，这里省去没写）：

```json
{"name": "list_customers", "description": "返回全部顾客。", "parameters": {"type": "object", "properties": {}, "required": []}}
{"name": "list_orders", "description": "返回全部订单。", "parameters": {"type": "object", "properties": {}, "required": []}}
{"name": "get_shipping", "description": "查询物流。", "parameters": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}}
```

上一讲只走了一个来回。这个问题一张便条不够：模型读完结果，发现还缺东西，就再写一张，程序再办一次，直到它觉得可以回答了。（这个过程怎么写成一段循环，是下一讲的内容。）

<figure class="fig">
<svg viewBox="0 0 480 426" role="img" aria-label="第一版工具完整跑一遍，四张便条和四次返回">
<rect x="24.0" y="6.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="62.0" y="27.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="62.0" y1="36.0" x2="62.0" y2="392.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="380.0" y="6.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="418.0" y="27.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">程序</text><line x1="418.0" y1="36.0" x2="418.0" y2="392.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="70.0" y1="70.0" x2="402.0" y2="70.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M410.0 70.0 L400.9 74.1 L400.9 65.9 z" style="fill:var(--accent)"/><text x="240.0" y="61.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">① list_customers()</text><line x1="410.0" y1="110.0" x2="78.0" y2="110.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M70.0 110.0 L79.1 105.9 L79.1 114.1 z" style="fill:var(--ok)"/><text x="240.0" y="101.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">12 位顾客，697 token</text><line x1="70.0" y1="158.0" x2="402.0" y2="158.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M410.0 158.0 L400.9 162.1 L400.9 153.9 z" style="fill:var(--accent)"/><text x="240.0" y="149.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">② list_orders()</text><line x1="410.0" y1="198.0" x2="78.0" y2="198.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M70.0 198.0 L79.1 193.9 L79.1 202.1 z" style="fill:var(--ok)"/><text x="240.0" y="189.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">40 张订单，5,966 token</text><line x1="70.0" y1="246.0" x2="402.0" y2="246.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M410.0 246.0 L400.9 250.1 L400.9 241.9 z" style="fill:var(--accent)"/><text x="240.0" y="237.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">③ get_shipping("6c59b9f5b3…")</text><line x1="410.0" y1="286.0" x2="78.0" y2="286.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M70.0 286.0 L79.1 281.9 L79.1 290.1 z" style="fill:var(--warn)"/><text x="240.0" y="277.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">404 Not Found</text><line x1="70.0" y1="334.0" x2="402.0" y2="334.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M410.0 334.0 L400.9 338.1 L400.9 329.9 z" style="fill:var(--accent)"/><text x="240.0" y="325.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">④ get_shipping("6c59b9f593…")</text><line x1="410.0" y1="374.0" x2="78.0" y2="374.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M70.0 374.0 L79.1 369.9 L79.1 378.1 z" style="fill:var(--ok)"/><text x="240.0" y="365.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">这张订单的物流，115 token</text><text x="24.0" y="416.0" font-size="15" text-anchor="start" style="fill:var(--accent)">回答：小王上周买的耳机在运输中，已经到上海转运中心。</text>
</svg>
<figcaption>图 1　第一版跑一遍。蓝色是模型写的便条，绿色是工具返回，橙色是出错。看第 ③ 张：编号抄错了一位。</figcaption>
</figure>

一张一张看：

1. 模型手里只有「小王」两个字，而订单是按顾客编号记的。它先要顾客名单，从 12 行里找到小王，编号是 `4538990f…`。
2. 它再要订单。40 张全部返回，5,966 个 token。它要从里面找出顾客编号对得上、商品是耳机、下单时间在上周的那一张。
3. 订单里没有物流信息，要拿订单编号去问 `get_shipping`。这个编号有 32 位，模型得把它抄进便条。它把第 9 位的 `9` 抄成了 `b`，程序回了一句 `404 Not Found`，意思是没有这样东西。
4. 报错只说没找到，没说为什么。模型重抄一遍，这次对了。

最后的回答没有错。再看花了多少。工具一共返回：

$$
697 + 5,966 + 3 + 115 = 6,781
$$

其中用得上的只有三处：顾客名单里小王那一行（59 个）、那张耳机订单（153 个）、它的物流（115 个）：

$$
\frac{ 59 + 153 + 115 }{ 6,781 } = \frac{ 327 }{ 6,781 } = 4.8\%
$$

一百个 token 里，有九十五个是白读的。

## 程序觉得便宜的事，模型觉得贵

而且不是只读一遍。上一讲数过，每次请求都要把前面的全部内容再发一次。四张便条加最后的回答，一共五次请求：

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="五次请求各读了多少 token，其中订单列表占多少">
<text x="86.0" y="58.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 1 次</text><rect x="96.0" y="40.0" width="11.1" height="24.0" rx="3" style="fill:var(--muted)"/><text x="117.1" y="58.0" font-size="15" text-anchor="start" style="fill:var(--fg)">268</text><text x="86.0" y="94.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 2 次</text><rect x="96.0" y="76.0" width="41.4" height="24.0" rx="3" style="fill:var(--muted)"/><text x="147.4" y="94.0" font-size="15" text-anchor="start" style="fill:var(--fg)">995</text><text x="86.0" y="130.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 3 次</text><rect x="96.0" y="112.0" width="42.6" height="24.0" rx="3" style="fill:var(--muted)"/><rect x="140.1" y="112.0" width="248.0" height="24.0" rx="3" style="fill:var(--ok)"/><text x="396.6" y="130.0" font-size="15" text-anchor="start" style="fill:var(--fg)">6,990</text><text x="86.0" y="166.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 4 次</text><rect x="96.0" y="148.0" width="45.0" height="24.0" rx="3" style="fill:var(--muted)"/><rect x="142.5" y="148.0" width="248.0" height="24.0" rx="3" style="fill:var(--ok)"/><text x="399.0" y="166.0" font-size="15" text-anchor="start" style="fill:var(--fg)">7,048</text><text x="86.0" y="202.0" font-size="15" text-anchor="end" style="fill:var(--fg)">第 5 次</text><rect x="96.0" y="184.0" width="52.0" height="24.0" rx="3" style="fill:var(--muted)"/><rect x="149.5" y="184.0" width="248.0" height="24.0" rx="3" style="fill:var(--ok)"/><text x="406.0" y="202.0" font-size="15" text-anchor="start" style="fill:var(--fg)">7,216</text><rect x="96.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok)"/><text x="116.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--fg)">40 张订单，每次 5,966</text><rect x="322.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--muted)"/><text x="342.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--fg)">其余内容</text>
</svg>
<figcaption>图 2　五次请求各读了多少 token。看绿色那一段：同一份订单列表，后三次请求各读了一遍。</figcaption>
</figure>

第 1 次读的 268 个，是系统提示、工具清单和店员的话。第 2 次多了 $995 - 268 = 727$ 个：顾客名单 697 个，剩下 30 个是第一张便条和包着结果的标记。后面几次也是这样一段一段加上去的。五次加起来：

$$
\begin{aligned}
&268 + 995 + 6,990 \\
&\quad + 7,048 + 7,216 = 22,517
\end{aligned}
$$

订单列表从第 3 次请求开始出现，读了 3 遍，$3 \times 5,966 = 17,898$ 个，占总数的 $79\%$。

`list_orders()` 对程序来说是个好接口：数据全给你，要哪张自己挑。挑的动作是一个循环，40 张和 1 张几乎一样快。换成模型，挑的动作变成了**读**：每张订单都要变成 token 送进去，之后每次请求还要再付一次。同一个接口，换了使用者，贵的地方就变了。

<details class="pause"><summary>停一下：如果店里有 400 张订单而不是 40 张，第一版回答同一句话，光是订单列表就要读多少 token？</summary>

订单多到 10 倍，列表也大约长到 10 倍：$10 \times 5,966 = 59,660$ 个 token。它还是要读 3 遍，合起来是 $3 \times 59,660 = 178,980$ 个。

答案仍然只在其中一张订单里。店开得越久，这个工具越难用，而用户问的话一个字都没变。

</details>

## 第一刀：把连着用的几步合成一个

回头看那几张便条：由名字找到编号，由编号找到订单，由订单找到物流。每一步的结果直接就是下一步的参数，中间没有哪一步需要模型拿主意。这样的几步可以交给程序一口气做完：

```python
def find_orders(user=None, since=None, status=None):
    check(since, status)                      # 日期、状态写得不对就报错
    rows = list_orders()
    if user:                                  # 名字换成编号，只留他的
        cid = customer_id_of(user)
        rows = [o for o in rows if o["customer_id"] == cid]
    if since:                                 # 只留从这一天起的
        rows = [o for o in rows if o["created_at"][:10] >= since]
    rows = [with_shipping(o) for o in rows]   # 每张补上物流
    if status:                                # 只留这种状态的
        rows = [o for o in rows if o["status"] == status]
    return [brief(o) for o in rows]           # 删掉用不上的字段
```

原来的三个接口一个都没删，只是改由程序去调。`customer_id_of` 里面调的就是 `list_customers`，`with_shipping` 里面调的是 `get_shipping`。

<figure class="fig">
<svg viewBox="0 0 480 338" role="img" aria-label="合并后的工具在程序里从 40 张订单挑到 2 张">
<rect x="8.0" y="8.0" width="464.0" height="262.0" rx="10" style="fill:none;stroke:var(--line);stroke-width:1.6"/><text x="24.0" y="34.0" font-size="15" text-anchor="start" style="fill:var(--fg)">list_orders()：40 张</text><rect x="24.0" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="34.8" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="45.6" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="56.4" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="67.2" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="78.0" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="88.8" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="99.6" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="110.4" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="121.2" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="132.0" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="142.8" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="153.6" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="164.4" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="175.2" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="186.0" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="196.8" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="207.6" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="218.4" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="229.2" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="240.0" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="250.8" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="261.6" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="272.4" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="283.2" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="294.0" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="304.8" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="315.6" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="326.4" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="337.2" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="348.0" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="358.8" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="369.6" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="380.4" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="391.2" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="402.0" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="412.8" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="423.6" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="434.4" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><rect x="445.2" y="44.0" width="8.6" height="18.0" rx="2" style="fill:var(--muted)"/><text x="24.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--fg)">list_customers() 换出编号，只留小王的：3 张</text><rect x="24.5" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.3" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="46.1" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="56.9" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="67.2" y="108.0" width="8.6" height="18.0" rx="2" style="fill:var(--ok)"/><rect x="78.5" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="89.3" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="100.1" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="110.9" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="121.7" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="132.5" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="143.3" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="154.1" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="164.9" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="175.7" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="186.5" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="197.3" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="208.1" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="218.9" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="229.7" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="240.5" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="251.3" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="262.1" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.9" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="283.7" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="294.5" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="305.3" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="315.6" y="108.0" width="8.6" height="18.0" rx="2" style="fill:var(--ok)"/><rect x="326.9" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="337.7" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="348.5" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="358.8" y="108.0" width="8.6" height="18.0" rx="2" style="fill:var(--ok)"/><rect x="370.1" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="380.9" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="391.7" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="402.5" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="413.3" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="424.1" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="434.9" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="445.7" y="108.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="24.0" y="162.0" font-size="15" text-anchor="start" style="fill:var(--fg)">只留从 12-21 起的：2 张</text><rect x="24.5" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="35.3" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="46.1" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="56.9" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="67.7" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="78.5" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="89.3" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="100.1" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="110.9" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="121.7" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="132.5" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="143.3" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="154.1" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="164.9" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="175.7" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="186.5" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="197.3" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="208.1" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="218.9" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="229.7" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="240.5" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="251.3" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="262.1" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.9" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="283.7" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="294.5" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="305.3" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="315.6" y="172.0" width="8.6" height="18.0" rx="2" style="fill:var(--ok)"/><rect x="326.9" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="337.7" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="348.5" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="358.8" y="172.0" width="8.6" height="18.0" rx="2" style="fill:var(--ok)"/><rect x="370.1" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="380.9" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="391.7" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="402.5" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="413.3" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="424.1" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="434.9" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="445.7" y="172.5" width="7.6" height="17" rx="2" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="24.0" y="226.0" font-size="15" text-anchor="start" style="fill:var(--fg)">get_shipping() 调 2 次，补上物流，删掉用不上的字段</text><text x="456.0" y="256.0" font-size="15" text-anchor="end" style="fill:var(--muted)">以上都在程序里做</text><line x1="240.0" y1="272.0" x2="240.0" y2="298.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M240.0 306.0 L235.9 296.9 L244.1 296.9 z" style="fill:var(--ok)"/><text x="240.0" y="328.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">交给模型：2 张，101 token</text>
</svg>
<figcaption>图 3　find_orders 的里面。一格是一张订单，从旧到新排。40 张在程序里挑到只剩 2 张，模型只看见最后这 2 张。</figcaption>
</figure>

怎么看出哪几步该合？两个条件都满足就合：

- **总是连着用。** OpenAI 的函数调用指南写得很直接：总是接连调用的函数，就合成一个。
- **中间不用模型拿主意。** 「查订单」和「退款」也常常连着用，但退不退、退多少，要看查到了什么再决定，所以不能合。

Anthropic 那篇讲写工具的文章举了个例子：要让模型约会议，不必给它 `list_users`、`list_events`、`create_event` 三个工具，给一个 `schedule_event`，由它自己去找空档、建日程。说到底，接口是按**数据怎么存**来分的，工具要按**人想办什么事**来分。

## 第二刀：只返回下一步用得上的

合并之后，还剩最后一行的 `brief(o)` 没讲：一张订单该给模型看什么。原始的订单长这样：

```json
{
  "id": "6c59b9f593912b12a43c39bbaadbb2ed",
  "customer_id": "4538990f0bcb1a15663a82145cfc2f51",
  "sku": "EP-220-BK",
  "product_name": "耳机",
  "quantity": 1,
  "unit_price": 299,
  "discount": 0,
  "total": 299,
  "currency": "CNY",
  "warehouse_id": "WH-03",
  "channel": "web",
  "image_url": "https://img.example.com/p/ep-220-bk_256.jpg",
  "created_at": "2026-12-24T09:29:07+08:00",
  "updated_at": "2026-12-27T14:34:02+08:00"
}
```

（程序返回时写成一行，不带空格和换行，是 153 个 token；这里分行是为了好读。）

逐个字段问一句：**模型写下一张便条，或者写回答，用得上它吗？**

<figure class="fig">
<svg viewBox="0 0 480 360" role="img" aria-label="一张原始订单的 14 个字段各占多少 token，以及怎么处理">
<text x="108.0" y="23.0" font-size="15" text-anchor="end" style="fill:var(--fg)">id</text><rect x="118.0" y="8.0" width="161.0" height="19.0" rx="3" style="fill:var(--ok)"/><text x="286.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--ok)">23</text><text x="330.0" y="23.0" font-size="15" text-anchor="start" style="fill:var(--ok)">换成 A-1042</text><text x="108.0" y="48.0" font-size="15" text-anchor="end" style="fill:var(--fg)">customer_id</text><rect x="118.0" y="33.0" width="168.0" height="19.0" rx="3" style="fill:var(--ok)"/><text x="293.0" y="48.0" font-size="15" text-anchor="start" style="fill:var(--ok)">24</text><text x="330.0" y="48.0" font-size="15" text-anchor="start" style="fill:var(--ok)">换成名字「小王」</text><text x="108.0" y="73.0" font-size="15" text-anchor="end" style="fill:var(--muted)">sku</text><rect x="118.0" y="58.0" width="63.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="188.0" y="73.0" font-size="15" text-anchor="start" style="fill:var(--muted)">9</text><text x="330.0" y="73.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="98.0" font-size="15" text-anchor="end" style="fill:var(--fg)">product_name</text><rect x="118.0" y="83.0" width="49.0" height="19.0" rx="3" style="fill:var(--ok)"/><text x="174.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--ok)">7</text><text x="330.0" y="98.0" font-size="15" text-anchor="start" style="fill:var(--ok)">留下</text><text x="108.0" y="123.0" font-size="15" text-anchor="end" style="fill:var(--muted)">quantity</text><rect x="118.0" y="108.0" width="35.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="160.0" y="123.0" font-size="15" text-anchor="start" style="fill:var(--muted)">5</text><text x="330.0" y="123.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="148.0" font-size="15" text-anchor="end" style="fill:var(--muted)">unit_price</text><rect x="118.0" y="133.0" width="42.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="167.0" y="148.0" font-size="15" text-anchor="start" style="fill:var(--muted)">6</text><text x="330.0" y="148.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="173.0" font-size="15" text-anchor="end" style="fill:var(--muted)">discount</text><rect x="118.0" y="158.0" width="35.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="160.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--muted)">5</text><text x="330.0" y="173.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="198.0" font-size="15" text-anchor="end" style="fill:var(--muted)">total</text><rect x="118.0" y="183.0" width="35.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="160.0" y="198.0" font-size="15" text-anchor="start" style="fill:var(--muted)">5</text><text x="330.0" y="198.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="223.0" font-size="15" text-anchor="end" style="fill:var(--muted)">currency</text><rect x="118.0" y="208.0" width="42.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="167.0" y="223.0" font-size="15" text-anchor="start" style="fill:var(--muted)">6</text><text x="330.0" y="223.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="248.0" font-size="15" text-anchor="end" style="fill:var(--muted)">warehouse_id</text><rect x="118.0" y="233.0" width="56.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="181.0" y="248.0" font-size="15" text-anchor="start" style="fill:var(--muted)">8</text><text x="330.0" y="248.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="273.0" font-size="15" text-anchor="end" style="fill:var(--muted)">channel</text><rect x="118.0" y="258.0" width="35.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="160.0" y="273.0" font-size="15" text-anchor="start" style="fill:var(--muted)">5</text><text x="330.0" y="273.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="298.0" font-size="15" text-anchor="end" style="fill:var(--muted)">image_url</text><rect x="118.0" y="283.0" width="140.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="265.0" y="298.0" font-size="15" text-anchor="start" style="fill:var(--muted)">20</text><text x="330.0" y="298.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text><text x="108.0" y="323.0" font-size="15" text-anchor="end" style="fill:var(--fg)">created_at</text><rect x="118.0" y="308.0" width="147.0" height="19.0" rx="3" style="fill:var(--ok)"/><text x="272.0" y="323.0" font-size="15" text-anchor="start" style="fill:var(--ok)">21</text><text x="330.0" y="323.0" font-size="15" text-anchor="start" style="fill:var(--ok)">只留日期</text><text x="108.0" y="348.0" font-size="15" text-anchor="end" style="fill:var(--muted)">updated_at</text><rect x="118.0" y="333.0" width="147.0" height="19.0" rx="3" style="fill:var(--line)"/><text x="272.0" y="348.0" font-size="15" text-anchor="start" style="fill:var(--muted)">21</text><text x="330.0" y="348.0" font-size="15" text-anchor="start" style="fill:var(--muted)">去掉</text>
</svg>
<figcaption>图 4　A-1042 这张订单的 14 个字段各占多少 token（连同字段名和标点）。绿色的留下或换个写法，灰色的去掉。</figcaption>
</figure>

最占地方的五个是两个编号、一个图片地址、两个精确到秒的时间：

$$
23 + 24 + 20 + 21 + 21 = 109
$$

14 个字段单独数，加起来是 165 个（拆开数比整条的 153 个略多，因为相邻的标点原本会并成一个 token）。五个字段就占了 $109 / 165 = 66\%$，店员的问题却几乎用不上它们。处理办法有四种：

- **用不上的去掉**：货号、仓库、渠道、图片地址等 10 个。
- **换一种写法**：顾客编号看不懂，换成名字；下单时间精确到了秒，只留日期。
- **缺的补上**：状态和最新一条物流，本来在另一个接口里。
- **编号换成短的**：程序自己记一张对照表，`A-1042` 对应那个 32 位的编号。

结果是 6 个字段，55 个 token，只有原来的三分之一多一点：

```json
{
  "order_id": "A-1042",
  "customer": "小王",
  "item": "耳机",
  "ordered_on": "2026-12-24",
  "status": "运输中",
  "latest": "12-27 到达上海转运中心，预计 12-29 送达"
}
```

### 编号为什么要短

省 token 是一个理由，更要紧的是**抄得对**。合并以后，查物流不用再抄编号了，可是退款、改地址这些别的工具，还得靠它指明是哪一张订单。编号要由模型抄进那张便条，而模型抄编号是一个 token 一个 token 写出来的。

假设每抄一个 token，抄对的概率是 0.99（这个数是示意，真模型的要自己测）。32 位的编号被切成 20 个 token，要全部抄对，就得连着对 20 次：

$$
\begin{aligned}
0.99^{10} &= 0.9044 \\
0.99^{ 20 } &= 0.9044 \times 0.9044 = 0.818
\end{aligned}
$$

平均每抄 5.5 次就有 1 次抄错。`A-1042` 只有 4 个 token：

$$
0.99^{ 4 } = 0.961
$$

<figure class="fig">
<svg viewBox="0 0 480 238" role="img" aria-label="32 位编号和短编号各切成多少 token，以及抄对的概率">
<text x="10.0" y="22.0" font-size="16" text-anchor="start" style="fill:var(--accent)">32 位内部编号：20 个 token</text><rect x="10.0" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="20.5" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">6</text><rect x="36.0" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="46.4" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">c</text><rect x="61.9" y="34.0" width="28.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="76.4" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">59</text><rect x="95.8" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="106.3" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">b</text><rect x="121.8" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="132.2" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">9</text><rect x="147.7" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="158.2" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">f</text><rect x="173.7" y="34.0" width="36.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="192.1" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">593</text><rect x="215.5" y="34.0" width="36.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="233.9" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">912</text><rect x="257.4" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="267.8" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">b</text><rect x="283.3" y="34.0" width="28.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="297.8" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">12</text><rect x="317.2" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="327.7" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">a</text><rect x="343.1" y="34.0" width="28.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="357.6" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">43</text><rect x="377.0" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="387.5" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">c</text><rect x="403.0" y="34.0" width="28.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="417.4" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">39</text><rect x="436.9" y="34.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="447.4" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">b</text><rect x="10.0" y="72.0" width="28.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="24.4" y="92.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">ba</text><rect x="43.9" y="72.0" width="28.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="58.3" y="92.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">ad</text><rect x="77.8" y="72.0" width="28.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="92.2" y="92.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">bb</text><rect x="111.7" y="72.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="122.2" y="92.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><rect x="137.6" y="72.0" width="28.9" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.6"/><text x="152.1" y="92.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">ed</text><text x="10.0" y="128.0" font-size="15" text-anchor="start" style="fill:var(--accent)">全部抄对的概率 0.99 连乘 20 次 = 0.818</text><text x="10.0" y="160.0" font-size="16" text-anchor="start" style="fill:var(--ok)">短编号：4 个 token</text><rect x="10.0" y="172.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="20.5" y="192.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">A</text><rect x="36.0" y="172.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="46.4" y="192.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">-</text><rect x="61.9" y="172.0" width="36.9" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="80.3" y="192.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">104</text><rect x="103.8" y="172.0" width="20.9" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.6"/><text x="114.2" y="192.5" font-size="15" text-anchor="middle" style="fill:var(--fg)">2</text><text x="10.0" y="228.0" font-size="15" text-anchor="start" style="fill:var(--ok)">全部抄对的概率 0.99 连乘 4 次 = 0.961</text>
</svg>
<figcaption>图 5　同一张订单的两种编号，一个框是一个 token。框越多，抄错的机会越多（每个 token 抄对的概率取 0.99，示意）。</figcaption>
</figure>

短编号平均抄 25 次才错 1 次。把 0.99 换成别的数，具体的概率会变，「越长越容易抄错」不变。Anthropic 在检索任务上也看到了类似的结果：把乱码似的编号换成有意义的名字，哪怕只换成从 0 开始的序号，准确率都明显提高，因为模型编造的内容少了。

<details class="pause"><summary>停一下：短编号也有坏处。把 A-1042 抄成 A-1043，会发生什么？和 32 位编号抄错一位比，哪个更麻烦？</summary>

32 位编号抄错一位，几乎不可能撞上另一张真的订单，所以程序会回 404，模型知道错了。

`A-1043` 是真有的，它是小赵买的台灯。程序查得到，不会报错，模型接下来看的、改的都是**别人的订单**。这比报错更麻烦。

补救的办法有两个。一是返回里带上顾客名和商品名，模型读到「小赵，台灯」，就有机会发现不对。二是退款这类会改动东西的工具，让便条里同时写订单号和顾客名，程序核对两样一致才执行。

</details>

## 第二版跑一遍：读得少了，来回没少几次

合并成一个工具，字段减到 6 个，这就是第二版。它的工具清单只有一条，70 个 token。为了不让返回太长，写的人还顺手加了一条：最多返回 10 张。

```json
{
  "name": "find_orders",
  "description": "查询订单。",
  "parameters": {
    "type": "object",
    "properties": {
      "user": {"type": "string"},
      "since": {"type": "string"},
      "status": {"type": "string"}
    },
    "required": []
  }
}
```

还是那句话，跑一遍：

<figure class="fig">
<svg viewBox="0 0 480 338" role="img" aria-label="第二版工具完整跑一遍，日期写错两次">
<rect x="24.0" y="6.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="62.0" y="27.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">模型</text><line x1="62.0" y1="36.0" x2="62.0" y2="304.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><rect x="380.0" y="6.0" width="76.0" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="418.0" y="27.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">程序</text><line x1="418.0" y1="36.0" x2="418.0" y2="304.0" style="stroke:var(--line);stroke-width:1.5;stroke-dasharray:4 4;fill:none"/><line x1="70.0" y1="70.0" x2="402.0" y2="70.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M410.0 70.0 L400.9 74.1 L400.9 65.9 z" style="fill:var(--accent)"/><text x="240.0" y="61.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">① user: 小王，since: 上周</text><line x1="410.0" y1="110.0" x2="78.0" y2="110.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M70.0 110.0 L79.1 105.9 L79.1 114.1 z" style="fill:var(--warn)"/><text x="240.0" y="101.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">400 invalid date</text><line x1="70.0" y1="158.0" x2="402.0" y2="158.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M410.0 158.0 L400.9 162.1 L400.9 153.9 z" style="fill:var(--accent)"/><text x="240.0" y="149.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">② user: 小王，since: 12-21</text><line x1="410.0" y1="198.0" x2="78.0" y2="198.0" style="stroke:var(--warn);stroke-width:2.2;fill:none"/><path d="M70.0 198.0 L79.1 193.9 L79.1 202.1 z" style="fill:var(--warn)"/><text x="240.0" y="189.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">400 invalid date</text><line x1="70.0" y1="246.0" x2="402.0" y2="246.0" style="stroke:var(--accent);stroke-width:2.2;fill:none"/><path d="M410.0 246.0 L400.9 250.1 L400.9 241.9 z" style="fill:var(--accent)"/><text x="240.0" y="237.0" font-size="15" text-anchor="middle" style="fill:var(--accent)">③ user: 小王，since: 2026-12-21</text><line x1="410.0" y1="286.0" x2="78.0" y2="286.0" style="stroke:var(--ok);stroke-width:2.2;fill:none"/><path d="M70.0 286.0 L79.1 281.9 L79.1 290.1 z" style="fill:var(--ok)"/><text x="240.0" y="277.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">2 张订单，101 token</text><text x="24.0" y="328.0" font-size="15" text-anchor="start" style="fill:var(--accent)">回答：小王上周买的耳机在运输中，已经到上海转运中心。</text>
</svg>
<figcaption>图 6　第二版跑一遍，三张便条调的都是 find_orders。看两条橙色箭头：日期写错两次，多跑了两个来回。</figcaption>
</figure>

四次请求读了 $194 + 239 + 285 + 432 = 1,150$ 个 token，比第一版的 22,517 少了 95%。合并和精简的效果很大。

但便条写了三张。`since` 这个参数只写了类型是字符串，没说要什么样的字符串，模型就照店员的原话填了「上周」；报错的 `400` 意思是请求写得不对，后面只说日期无效，没说对的长什么样，它又猜了一次 `12-21`，第三次才猜中。合并省下的来回，被猜日期吃掉了大半。

（能力强的真模型，多半第一次就会写成 `2026-12-21`，因为这种写法最常见。可是换成一个不常见的约定，比如顾客等级要写 `L3`，它也只能猜。）

所以第三版查订单的办法不变，主要改**写法**：参数怎么说明、报错写什么、截断了怎么说。返回里也会补上几样小东西：符合条件的总数、查不到人时名字相近的顾客，还有一个可选的详细档。

## 参数：别让它猜

### 名字里写明要的是哪一种

`user` 这个名字，写代码的人知道是顾客的名字，因为代码是他写的。读到它的人呢？

<figure class="fig">
<svg viewBox="0 0 480 220" role="img" aria-label="参数叫 user 时可能填四种东西，叫 customer_name 时只剩一种">
<rect x="10.0" y="62.0" width="110.0" height="34.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="65.0" y="85.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">user</text><line x1="120.0" y1="79.0" x2="190.0" y2="19.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="198.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--ok)">小王　（顾客的名字）</text><line x1="120.0" y1="79.0" x2="190.0" y2="57.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><text x="198.0" y="62.0" font-size="16" text-anchor="start" style="fill:var(--warn)">4538990f…　（顾客编号）</text><line x1="120.0" y1="79.0" x2="190.0" y2="95.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><text x="198.0" y="100.0" font-size="16" text-anchor="start" style="fill:var(--warn)">138****7732　（手机号）</text><line x1="120.0" y1="79.0" x2="190.0" y2="133.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><text x="198.0" y="138.0" font-size="16" text-anchor="start" style="fill:var(--warn)">正在问话的店员自己</text><rect x="10.0" y="176.0" width="140.0" height="34.0" rx="6" style="fill:none;stroke:var(--accent);stroke-width:2"/><text x="80.0" y="199.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">customer_name</text><line x1="150.0" y1="193.0" x2="190.0" y2="193.0" style="stroke:var(--ok);stroke-width:1.8;fill:none"/><text x="198.0" y="199.0" font-size="16" text-anchor="start" style="fill:var(--ok)">小王　（顾客的名字）</text>
</svg>
<figcaption>图 7　同一个参数的两个名字，和读到它的人可能会填的东西。绿色是程序要的那种，橙色都会查不到。</figcaption>
</figure>

在这家店里，`user` 说成哪一种都通。改叫 `customer_name`，就只剩一种读法。Anthropic 的文章举的也是这个参数：不要叫 `user`，要叫 `user_id`。它要的是编号，我们要的是名字，道理一样：在名字里写明要的是哪一种。

### 格式要写出来，最好带一个例子

`since` 加一句说明：「从哪天起下的单，写成 YYYY-MM-DD，例如 2026-12-21」。前半句讲意思，后半句讲写法，例子让写法没有歧义。

### 只有几种取值，就列出来

店员会说「没发货」「在路上」，数据里存的是「未发货」「运输中」「已签收」。JSON Schema 里的 `enum` 就是把允许的值列成一张表。模型读得到这张表，会自己把「在路上」对到「运输中」。Prompt 工程那一讲讲过受约束解码，打开它，表以外的值根本写不出来。

### 程序已经知道的，不要问模型

比如店铺编号。客服助手是在哪家店里打开的，程序登录时就知道，执行时自己填进去就行。让模型填，只是多了一处可能填错的地方。

这几条的思路一样：**与其提醒它小心，不如改到它很难写错。** Anthropic 做改代码的 Agent 时遇到过一件事：模型换了目录之后，用相对路径（从当前目录算起的路径）写的文件位置就常常出错。他们的办法是把工具改成只收绝对路径（从最顶层写起的完整路径），之后模型就没再用错。

## 报错：写给模型看的下一步

说明写清楚了，还是会有写错的时候。这时模型能读到的只有报错。同一张写错的便条，只换报错的文字，各跑一遍：

<figure class="fig">
<svg viewBox="0 0 480 254" role="img" aria-label="三种报错文字之后，模型的下一张便条各写成什么">
<text x="20.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">报错写「400 Bad Request」</text><rect x="20.0" y="34.0" width="46.0" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="43.0" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">上周</text><line x1="69.0" y1="49.0" x2="83.0" y2="49.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M91.0 49.0 L81.9 53.1 L81.9 44.9 z" style="fill:var(--muted)"/><rect x="94.0" y="34.0" width="46.0" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="117.0" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">上周</text><line x1="143.0" y1="49.0" x2="157.0" y2="49.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M165.0 49.0 L155.9 53.1 L155.9 44.9 z" style="fill:var(--muted)"/><rect x="168.0" y="34.0" width="106.0" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="221.0" y="54.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">放弃：查不到</text><text x="20.0" y="102.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">报错写「400 invalid date」</text><rect x="20.0" y="114.0" width="46.0" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="43.0" y="134.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">上周</text><line x1="69.0" y1="129.0" x2="83.0" y2="129.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M91.0 129.0 L81.9 133.1 L81.9 124.9 z" style="fill:var(--muted)"/><rect x="94.0" y="114.0" width="55.8" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="121.9" y="134.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">12-21</text><line x1="152.8" y1="129.0" x2="166.8" y2="129.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M174.8 129.0 L165.6 133.1 L165.6 124.9 z" style="fill:var(--muted)"/><rect x="177.8" y="114.0" width="95.5" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="225.5" y="134.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">2026-12-21</text><text x="20.0" y="182.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">报错写「since 要写成 YYYY-MM-DD，例如 2026-12-21。</text><text x="52.0" y="204.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">你写的是「上周」。今天是 2026-12-28，周一。」</text><rect x="20.0" y="216.0" width="46.0" height="30.0" rx="6" style="fill:none;stroke:var(--warn);stroke-width:1.8"/><text x="43.0" y="236.5" font-size="15" text-anchor="middle" style="fill:var(--warn)">上周</text><line x1="69.0" y1="231.0" x2="83.0" y2="231.0" style="stroke:var(--muted);stroke-width:1.6;fill:none"/><path d="M91.0 231.0 L81.9 235.1 L81.9 226.9 z" style="fill:var(--muted)"/><rect x="94.0" y="216.0" width="95.5" height="30.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="141.8" y="236.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">2026-12-21</text>
</svg>
<figcaption>图 8　第一张便条都把 since 写成「上周」，只换报错的文字。框里是每张便条填的日期，橙色被退回，绿色查到了（示意模型）。</figcaption>
</figure>

- 第一种只有一个 400，连哪个参数不对都没说。模型原样再试一次，还是错，只好放弃。
- 第二种说了是日期不对。模型换写法去猜，第三张才对，一共读了 1,150 个 token。
- 第三种说了三样：**哪个参数错了、你写的是什么、对的长什么样**。第二张就对了，一共读了 885 个 token。（上一讲那句「参数 city 必须是字符串，收到的是数字 21」已经有了这三样。）

第三种报错有 36 个 token，比第二种的 3 个多 33 个。多写这几十个，少了一次请求，总数反而少 $1,150 - 885 = 265$ 个。

报错里还带了今天的日期。因为要把「上周」换成 12-21，光知道格式不够，还得知道今天是几号、周几。（我们的系统提示里写过日期，可是工具不知道是谁在用它。换一个系统提示没写日期的助手，光有格式还是换算不出来。）**缺什么信息才会写错，就在报错里补上什么。**

### 查不到，也要说清楚是哪一种

店员打错一个字，问的是「小**汪**的耳机到哪了」。第二版在程序里找不到叫小汪的人，返回一个空列表 `[]`。模型读到的意思是「小汪没有下过单」，就这样回答了。可真实情况是店里没有这位顾客。

第三版返回的是：

> 没有叫「小汪」的顾客。名字相近的有：小王。

（程序拿拼音比一下，就能找出相近的名字。）模型于是会反问一句：「您说的是不是小王？」空结果不报错，也不会引起注意，所以比报错更容易被漏掉。

<details class="pause"><summary>停一下：便条里写了 status: "在路上"。照上面的三样，这条报错该怎么写？</summary>

哪个参数错了、你写的是什么、对的长什么样，三样写全就是：

> status 只能是 未发货、运输中、已签收 之一。你写的是「在路上」。

「对的长什么样」对日期来说是一个格式，对这种只有几个取值的参数来说，就是把取值全列出来。模型读完，能自己把「在路上」对到「运输中」。

</details>

## 太多时怎么截

换一个问题：「上周一共有多少张订单？」正确答案是 14 张。第二版最多返回 10 张，多出来的 4 张它没有返回，**也没有说**：

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="全给、悄悄截、截了说清楚三种返回和模型的回答">
<text x="10.0" y="24.0" font-size="16" text-anchor="start" style="fill:var(--fg)">全给：699 token</text><rect x="10.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="29.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="48.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="67.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="86.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="105.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="124.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="143.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="162.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="181.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="200.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="219.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="238.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="257.0" y="36.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><text x="290.0" y="54.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">模型答：14 张　对</text><text x="10.0" y="100.0" font-size="16" text-anchor="start" style="fill:var(--fg)">悄悄截到 10 张：514 token</text><rect x="10.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="29.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="48.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="67.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="86.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="105.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="124.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="143.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="162.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="181.0" y="112.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="200.5" y="112.5" width="14" height="23" rx="3" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="219.5" y="112.5" width="14" height="23" rx="3" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="238.5" y="112.5" width="14" height="23" rx="3" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="257.5" y="112.5" width="14" height="23" rx="3" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><text x="290.0" y="130.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">模型答：10 张　错</text><text x="10.0" y="176.0" font-size="16" text-anchor="start" style="fill:var(--fg)">截到 10 张，并写明一共 14 张：554 token</text><rect x="10.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="29.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="48.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="67.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="86.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="105.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="124.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="143.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="162.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="181.0" y="188.0" width="15.0" height="24.0" rx="3" style="fill:var(--ok)"/><rect x="200.5" y="188.5" width="14" height="23" rx="3" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="219.5" y="188.5" width="14" height="23" rx="3" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="238.5" y="188.5" width="14" height="23" rx="3" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><rect x="257.5" y="188.5" width="14" height="23" rx="3" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 3;fill:none"/><text x="290.0" y="206.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">模型答：14 张　对</text>
</svg>
<figcaption>图 9　「上周一共有多少张订单？」一格是一张订单，绿色是返回了的，虚线是没返回的。正确答案是 14 张。</figcaption>
</figure>

模型看到 10 张，就回答 10 张。截断的时候没有报错，回答也很通顺，只有去后台数一遍才知道错了。

全部返回当然不会错，可遇到几千张订单时又回到了第一版的老路。第三版还是只给 10 张，但加了两样东西。一个是 `total`，写着符合条件的总数；另一个是一句提示：

> 这里只列了最近的 10 张，一共 14 张。要看其余的，用 customer_name、since、status 缩小范围。

这句话写了三样：给了多少，一共多少，想看其余的该怎么做。代价是多 $554 - 514 = 40$ 个 token。

真实的工具也常设这样一道上限。Claude Code 对外接的工具（MCP，后面有一讲专门讲），默认一次最多收 25,000 个 token 的返回。2024 年的论文 SWE-agent 给模型做了一套改代码用的工具，其中的搜索最多给 50 条结果，超过就一条都不列，只提示把搜索词写得更具体。

这篇论文还做了一组对照：模型不变（GPT-4 Turbo），只换搜索工具，去修同样的 300 个真实问题。

| 搜索工具 | 修好的比例 |
| --- | --- |
| 一次列出全部命中，太多就提示改写 | 18.0% |
| 不给专门的搜索工具 | 15.7% |
| 一条一条往下翻 | 12.0% |

最后一行是仿照人用的编辑器做的：看一条，按「下一条」。这样的界面人用着顺手，看几条觉得不对就会停；论文里的模型在结果很多时，却常常一条一条翻到底，这样可能把预算或上下文窗口耗光。**做得不合适的工具，可能比不给还差。**

## 详细和精简，让模型自己选

再换一个问题：「小孙的鼠标垫花了多少钱？」第二版答不出来，因为金额在精简字段的时候去掉了。

把金额加回去？那每张订单、每次请求都要带着它，可十个问题里也许只有一两个问钱。常用的办法是分两档，让模型在便条里选：

- `brief`（默认）：上面那 6 个字段，一张订单 55 个 token。
- `full`：再加上数量、金额、快递单号和全部物流记录，一张 114 个 token。

小王上周的两张订单，精简档返回 107 个 token（第二版是 101 个，多出来的是上一节加的 `total`），详细档 222 个。Anthropic 给 Slack 做的工具也这样分：同一段讨论，精简档 72 个 token，只有对话内容；详细档 206 个，多出来的主要是各种编号，下一步还要拿编号去调别的工具（比如取出这段讨论下面的全部回复）时才用得上。

## 第三版：完整的定义

把前面的改动合在一起，工具清单变成这样：

```json
{
  "name": "find_orders",
  "description": "查订单和它的最新物流，从新到旧，最多列 10 张，total 是符合条件的总数。几个条件可以只填一部分，同时填就是都要满足。只能查，不能改订单。",
  "parameters": {
    "type": "object",
    "properties": {
      "customer_name": {
        "type": "string",
        "description": "顾客登记的名字，例如 小王。不填就查所有顾客"
      },
      "since": {
        "type": "string",
        "description": "从哪天起下的单，写成 YYYY-MM-DD，例如 2026-12-21"
      },
      "status": {
        "type": "string",
        "enum": ["未发货", "运输中", "已签收"],
        "description": "只看这种状态的订单"
      },
      "detail": {
        "type": "string",
        "enum": ["brief", "full"],
        "description": "默认 brief。填 full 时多给数量、金额、快递单号和全部物流记录"
      }
    },
    "required": []
  },
  "input_examples": [
    {"customer_name": "小王", "since": "2026-12-21"},
    {"status": "未发货"}
  ]
}
```

最上面那段 `description` 写了四件事：做什么、返回什么、最多给多少、不能做什么。Anthropic 的文档说，说明写得够不够细，是影响工具好不好用的头号因素，建议每个工具至少写三四句。OpenAI 的指南给了一个简单的检查办法：把这份定义拿给一个新来的实习生，不许问别的，看他能不能用对。他会问的问题，就是说明里缺的内容。

### schema 说不清的，给一两个例子

最后的 `input_examples` 是新的。schema 能说清每个参数是什么类型，说不清几个参数**怎么搭配**：四个参数都不是必填，那到底填哪几个？说明里已经用文字讲了一句，例子再演示一遍：一个填了顾客和日期，一个只填状态。两个例子一共 32 个 token。（`input_examples` 是 Claude API 里的字段。没有这个字段的接口，把例子写进说明文字里也行。）

Anthropic 在内部测试里，给参数复杂的工具加上例子，参数填对的比例从 72% 升到 90%，建议每个工具给 1 到 5 个。OpenAI 的指南则提醒，对会先思考再回答的推理模型，加例子有时反而会变差。所以加不加，要自己量一下，下面就讲怎么量。

### 三版放在一起

第三版跑同一句话，一张便条就查到了：说明里写了格式，模型第一次就填了 `2026-12-21`。两次请求，$388 + 542 = 930$ 个 token。

| | 第一版 | 第二版 | 第三版 |
| --- | --- | --- | --- |
| 工具清单的 token | 144 | 70 | 264 |
| 便条 | 4 | 3 | 1 |
| 报错 | 1 | 2 | 0 |
| 工具返回的 token（含报错） | 6,781 | 107 | 107 |
| 一共读的 token | 22,517 | 1,150 | 930 |

看第一行：第三版的清单比第二版长了 $264 - 70 = 194$ 个 token，而且每次请求都要付。它仍然更省，是因为少了两次请求。（第四行的两个 107 是碰巧相等：第二版是两条报错 $2 \times 3 = 6$ 个，加上订单 101 个；第三版没有报错，订单外面多了一个 `total`。）

## 两个工具长得太像

店里又接了一个工具 `track_package(tracking_no)`：给它快递单号，它去查包裹到哪了。如果两个工具的说明各写一句「查询订单信息」「查询包裹信息」，店员问「小王的耳机到哪了」，该用哪个？

<figure class="fig">
<svg viewBox="0 0 480 256" role="img" aria-label="两个工具说明太像和划清界线之后，问题各会走到哪个工具">
<text x="10.0" y="20.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">说明写「查询订单信息」「查询包裹信息」</text><text x="10.0" y="55.0" font-size="16" text-anchor="start" style="fill:var(--fg)">小王的耳机到哪了</text><rect x="340.0" y="34.0" width="130.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="405.0" y="55.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">find_orders</text><text x="10.0" y="103.0" font-size="16" text-anchor="start" style="fill:var(--fg)">单号 YT9615… 到哪了</text><rect x="340.0" y="82.0" width="130.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="405.0" y="103.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">track_package</text><line x1="182.0" y1="50.0" x2="326.0" y2="50.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><path d="M334.0 50.0 L324.9 54.1 L324.9 45.9 z" style="fill:var(--warn)"/><line x1="182.0" y1="50.0" x2="326.4" y2="95.6" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><path d="M334.0 98.0 L324.1 99.1 L326.5 91.4 z" style="fill:var(--warn)"/><line x1="182.0" y1="98.0" x2="326.4" y2="52.4" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><path d="M334.0 50.0 L326.5 56.6 L324.1 48.9 z" style="fill:var(--warn)"/><line x1="182.0" y1="98.0" x2="326.0" y2="98.0" style="stroke:var(--warn);stroke-width:1.8;stroke-dasharray:5 4;fill:none"/><path d="M334.0 98.0 L324.9 102.1 L324.9 93.9 z" style="fill:var(--warn)"/><text x="10.0" y="150.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--fg)">说明写清各自什么时候用</text><text x="10.0" y="185.0" font-size="16" text-anchor="start" style="fill:var(--fg)">小王的耳机到哪了</text><rect x="340.0" y="164.0" width="130.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="405.0" y="185.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">find_orders</text><text x="10.0" y="233.0" font-size="16" text-anchor="start" style="fill:var(--fg)">单号 YT9615… 到哪了</text><rect x="340.0" y="212.0" width="130.0" height="32.0" rx="6" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="405.0" y="233.5" font-size="16" text-anchor="middle" style="fill:var(--ok)">track_package</text><line x1="182.0" y1="180.0" x2="326.0" y2="180.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M334.0 180.0 L324.9 184.1 L324.9 175.9 z" style="fill:var(--accent)"/><line x1="182.0" y1="228.0" x2="326.0" y2="228.0" style="stroke:var(--accent);stroke-width:1.8;fill:none"/><path d="M334.0 228.0 L324.9 232.1 L324.9 223.9 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 10　上半边，两个问题走哪个工具都说得通；下半边，一个问题只有一条路。</figcaption>
</figure>

两个都说得通，模型就可能选错：它挑了 `track_package`，却没有单号可填。划清界线的办法，是在说明里写明**什么时候用我，什么时候用另一个**：

- `find_orders`：……已经有快递单号时，改用 `track_package`。
- `track_package`：手里已经有快递单号时用。只知道顾客名字或商品时，先用 `find_orders`。

如果你自己写不出这两句话，说明它们不该是两个工具。

工具来自好几个系统时，名字前面加上来源，比如 `orders_find`、`shipping_track`，也能帮着分清。Anthropic 试过把来源写在前面和写在后面，效果有差别，而且不同的模型差别还不一样，也得靠量。至于几十个工具一起放不下怎么办，是「Harness 是什么」那一讲的内容。

## 怎么知道改好了：12 个小任务

到这里，每一处改动都只拿一句话试过。Prompt 工程那一讲说过，一条上的改进可能在另外几条上变坏，所以要准备一组题，每改一版都全部跑一遍。这里准备了 12 个，正确答案直接从数据里算：

| | 店员的话 | 正确答案 |
| --- | --- | --- |
| 1 | 小王上周买的耳机到哪了？ | 上海转运中心 |
| 2 | 小李的键盘签收了吗？ | 签收了 |
| 3 | 小赵买的台灯什么时候能到？ | 12-29 送达 |
| 4 | 小王上周一共下了几张订单？ | 2 张 |
| 5 | 上周一共有多少张订单？ | 14 张 |
| 6 | 现在没发货的订单有几张？ | 5 张 |
| 7 | 上周的订单里，签收了几张？ | 4 张 |
| 8 | 小吴在路上的订单有几张？ | 2 张 |
| 9 | 小孙的鼠标垫花了多少钱？ | 65 元 |
| 10 | 小汪的耳机到哪了？ | 没有这位顾客 |
| 11 | 最贵的一张订单是谁买的？ | 小高 |
| 12 | 帮我写一句感谢顾客的话。 | 不用查 |

第 10 题要答出「没有这位顾客」，答「没下过单」算错。第 12 题一个工具都不该用。

跑任务的「模型」是下面五条规则，三版工具用同一套：

1. **填参数**：说明里写了格式或取值，就照着写；没写，就照店员的原话写。
2. **读报错**：写了怎么改，就照着改；只说哪里错，就换一种写法再猜；什么都没说，就原样再试一次，还不行就放弃。
3. **抄 32 位编号**：每个 token 有 1% 的可能抄错。
4. **没写的事它不知道**：没说截断，就当作是全部；没说查无此人，就当作没下过单；没有金额，就答不出金额。
5. **一次写一张便条，一个任务最多写 10 张。**

<figure class="fig">
<svg viewBox="0 0 480 448" role="img" aria-label="12 个小任务上三版工具各自的对错、便条数、报错数和 token">
<text x="258.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第一版</text><text x="340.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第二版</text><text x="422.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">第三版</text><text x="26.0" y="46.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1</text><text x="34.0" y="46.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小王上周的耳机到哪了</text><text x="258.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　4 张</text><text x="340.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　3 张</text><text x="422.0" y="46.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="71.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2</text><text x="34.0" y="71.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小李的键盘签收了吗</text><text x="258.0" y="71.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　3 张</text><text x="340.0" y="71.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="422.0" y="71.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="96.0" font-size="15" text-anchor="end" style="fill:var(--muted)">3</text><text x="34.0" y="96.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小赵的台灯几时到</text><text x="258.0" y="96.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　3 张</text><text x="340.0" y="96.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="422.0" y="96.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="121.0" font-size="15" text-anchor="end" style="fill:var(--muted)">4</text><text x="34.0" y="121.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小王上周几张订单</text><text x="258.0" y="121.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　2 张</text><text x="340.0" y="121.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　3 张</text><text x="422.0" y="121.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="146.0" font-size="15" text-anchor="end" style="fill:var(--muted)">5</text><text x="34.0" y="146.0" font-size="15" text-anchor="start" style="fill:var(--fg)">上周一共几张</text><text x="258.0" y="146.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="340.0" y="146.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错　3 张</text><text x="422.0" y="146.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="171.0" font-size="15" text-anchor="end" style="fill:var(--muted)">6</text><text x="34.0" y="171.0" font-size="15" text-anchor="start" style="fill:var(--fg)">没发货的有几张</text><text x="258.0" y="171.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错　10 张</text><text x="340.0" y="171.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　2 张</text><text x="422.0" y="171.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="196.0" font-size="15" text-anchor="end" style="fill:var(--muted)">7</text><text x="34.0" y="196.0" font-size="15" text-anchor="start" style="fill:var(--fg)">上周的签收了几张</text><text x="258.0" y="196.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错　5 张</text><text x="340.0" y="196.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　4 张</text><text x="422.0" y="196.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="221.0" font-size="15" text-anchor="end" style="fill:var(--muted)">8</text><text x="34.0" y="221.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小吴在路上的几张</text><text x="258.0" y="221.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　7 张</text><text x="340.0" y="221.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　2 张</text><text x="422.0" y="221.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="246.0" font-size="15" text-anchor="end" style="fill:var(--muted)">9</text><text x="34.0" y="246.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小孙的鼠标垫多少钱</text><text x="258.0" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　2 张</text><text x="340.0" y="246.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错　1 张</text><text x="422.0" y="246.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="271.0" font-size="15" text-anchor="end" style="fill:var(--muted)">10</text><text x="34.0" y="271.0" font-size="15" text-anchor="start" style="fill:var(--fg)">小汪的耳机到哪了</text><text x="258.0" y="271.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="340.0" y="271.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错　1 张</text><text x="422.0" y="271.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　1 张</text><text x="26.0" y="296.0" font-size="15" text-anchor="end" style="fill:var(--muted)">11</text><text x="34.0" y="296.0" font-size="15" text-anchor="start" style="fill:var(--fg)">最贵的一张是谁买的</text><text x="258.0" y="296.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　2 张</text><text x="340.0" y="296.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错　1 张</text><text x="422.0" y="296.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">错　1 张</text><text x="26.0" y="321.0" font-size="15" text-anchor="end" style="fill:var(--muted)">12</text><text x="34.0" y="321.0" font-size="15" text-anchor="start" style="fill:var(--fg)">写一句感谢的话</text><text x="258.0" y="321.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　0 张</text><text x="340.0" y="321.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　0 张</text><text x="422.0" y="321.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">对　0 张</text><text x="34.0" y="360.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">做对几个</text><text x="258.0" y="360.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">10</text><text x="340.0" y="360.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">8</text><text x="422.0" y="360.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">11</text><text x="34.0" y="386.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">便条一共几张</text><text x="258.0" y="386.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">40</text><text x="340.0" y="386.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">22</text><text x="422.0" y="386.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">11</text><text x="34.0" y="412.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">报错几次</text><text x="258.0" y="412.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">3</text><text x="340.0" y="412.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">11</text><text x="422.0" y="412.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">0</text><text x="34.0" y="438.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">读了多少 token</text><text x="258.0" y="438.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">240,099</text><text x="340.0" y="438.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">10,126</text><text x="422.0" y="438.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">11,893</text>
</svg>
<figcaption>图 11　12 个小任务，三版工具各跑一遍（示意模型，不是真模型的成绩）。「对 / 错」后面是这一题写了几张便条。</figcaption>
</figure>

### 先看哪题错了，再看总数

**第一版**错在第 6、7 题。第 6 题问没发货的有几张，状态不在订单里，要对 40 张订单逐张查物流，写满 10 张便条也没查完。第 7 题也要逐张查，查到第 3 张时，编号连着两次抄错，放弃了；就算没抄错，上周的 14 张也超过了 10 张便条的上限。

**第二版**读的 token 只有第一版的零头，**做对的却更少**，错在第 5、9、10、11 题：悄悄截断（5）、金额被删掉（9、11）、查无此人说成没下单（10）。这四题，第一版全都做对了。省 token 的改动也会把题改错，不跑一遍看不出来。

**第三版**对了 11 题，没有一次报错。错的第 11 题问最贵的一张是谁买的：它只能给出最近 10 张，工具又不能按金额排序，所以答不出来。第一版反而能答对，因为它把 40 张全读了。

再看下面几行。第三版读的 token 比第二版还多一点，主要多在工具清单更长；和第一版比，是它的 $1/20$。

### 每一处改动各管什么

从第二版出发，一次只改一处，12 题全部重跑：

| 只改这一处 | 做对 | 便条 | 报错 | 读 token |
| --- | --- | --- | --- | --- |
| 什么都不改（第二版） | 8 | 22 | 11 | 10,126 |
| 参数名、格式和例子 | 8 | 11 | 0 | 10,068 |
| 报错的文字 | 8 | 18 | 7 | 9,208 |
| 截断和空结果说清楚 | 10 | 22 | 11 | 10,284 |
| 加一个详细档 | 9 | 22 | 11 | 11,978 |
| 全改（第三版） | 11 | 11 | 0 | 11,893 |

从 8 题涨到 11 题，多对的 3 题都来自返回里补上的东西：第四行补了总数和「没有这位顾客」的提示，多对 2 题；第五行补了金额，多对 1 题。

再看第二、三行，这两处只改说明和报错，做对的题数一道没涨。只盯着成功率，会以为这两处白改了；其实便条少了，报错也少了。（第二行的 token 几乎没动，是因为清单写长了，每次请求都要多付，和少掉的那些请求大致抵消。）所以四个数要一起看，每个数都指着一处该改的地方：

- **报错多**：参数没说清楚，或者格式太特别。
- **便条多**：几步总是连着用，该合并；或者返回里缺了东西，逼它再查一次。
- **token 多**：返回的太长，该删字段、该截断。
- **题做错了，却没有报错**：返回里有话没说，去查截断和空结果。

### 换成真模型

把五条规则换成一次次真的 API 调用，这套评测就能直接用。有三点不同：

- **同一个任务要跑好几遍。** 真模型每次写的不一样。这里的第一版也有随机的成分（抄错编号），上面是其中一次的结果；换 1,000 个随机种子各跑一遍，平均做对 9.8 题，写 43.7 张便条，报错 4.2 次。
- **12 题太少。** 第三版比第二版多对 3 题，没有一题变差。按 Prompt 工程那一讲抛硬币的算法，就算两版其实一样好，三题碰巧都朝同一边变的可能也有 $2 \times \left(\tfrac{1}{2}\right)^3 = 0.25$，所以还不能说一定更好。小题组的用处是找毛病。
- **留一组题不看。** 照着这 12 题改工具，很容易改成只会做这 12 题。过拟合那一讲的办法在这里也适用：另外留一组平时不看的题，最后才拿出来量。Anthropic 优化自己的 Slack 和 Asana 工具时，就是在留出来的题上确认效果的。

## 合并过头也不行

第 11 题还错着。给 `find_orders` 加一个按金额排序的参数就能修好。但如果每碰到一个新问题就加一个参数、加一种动作，最后会得到一个什么都管的工具：

```
shop(action, customer_name, since, status, detail, tracking_no,
     order_id, amount, reason, new_address, item, quantity)
```

<figure class="fig">
<svg viewBox="0 0 480 298" role="img" aria-label="一个什么都管的工具，每个动作用得上哪些参数">
<text x="166.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">查订单</text><text x="234.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">查包裹</text><text x="302.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">退款</text><text x="370.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">改地址</text><text x="438.0" y="20.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--fg)">补货</text><text x="122.0" y="46.0" font-size="15" text-anchor="end" style="fill:var(--fg)">customer_name</text><rect x="136.0" y="32.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="204.5" y="32.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.5" y="32.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="340.5" y="32.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.5" y="32.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="70.0" font-size="15" text-anchor="end" style="fill:var(--fg)">since</text><rect x="136.0" y="56.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="204.5" y="56.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.5" y="56.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="340.5" y="56.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.5" y="56.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="94.0" font-size="15" text-anchor="end" style="fill:var(--fg)">status</text><rect x="136.0" y="80.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="204.5" y="80.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.5" y="80.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="340.5" y="80.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.5" y="80.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="118.0" font-size="15" text-anchor="end" style="fill:var(--fg)">detail</text><rect x="136.0" y="104.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="204.5" y="104.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.5" y="104.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="340.5" y="104.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.5" y="104.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="142.0" font-size="15" text-anchor="end" style="fill:var(--fg)">tracking_no</text><rect x="136.5" y="128.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="204.0" y="128.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="272.5" y="128.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="340.5" y="128.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.5" y="128.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="166.0" font-size="15" text-anchor="end" style="fill:var(--fg)">order_id</text><rect x="136.5" y="152.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="204.5" y="152.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.0" y="152.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="340.0" y="152.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="408.5" y="152.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="190.0" font-size="15" text-anchor="end" style="fill:var(--fg)">amount</text><rect x="136.5" y="176.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="204.5" y="176.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.0" y="176.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="340.5" y="176.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.5" y="176.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="214.0" font-size="15" text-anchor="end" style="fill:var(--fg)">reason</text><rect x="136.5" y="200.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="204.5" y="200.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.0" y="200.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="340.5" y="200.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.5" y="200.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="238.0" font-size="15" text-anchor="end" style="fill:var(--fg)">new_address</text><rect x="136.5" y="224.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="204.5" y="224.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.5" y="224.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="340.0" y="224.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><rect x="408.5" y="224.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="122.0" y="262.0" font-size="15" text-anchor="end" style="fill:var(--fg)">item</text><rect x="136.5" y="248.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="204.5" y="248.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.5" y="248.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="340.5" y="248.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.0" y="248.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/><text x="122.0" y="286.0" font-size="15" text-anchor="end" style="fill:var(--fg)">quantity</text><rect x="136.5" y="272.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="204.5" y="272.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="272.5" y="272.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="340.5" y="272.5" width="59" height="17" rx="3" style="stroke:var(--line);stroke-width:1.2;fill:none"/><rect x="408.0" y="272.0" width="60.0" height="18.0" rx="3" style="fill:var(--ok)"/>
</svg>
<figcaption>图 12　把五件事合成一个工具，每个动作（一列）用得上的参数是绿格。55 格里只有 12 格有用。</figcaption>
</figure>

5 种动作、11 个参数，一共 $5 \times 11 = 55$ 个格子，用得上的只有 12 个，占 $22\%$。它有三个毛病：

- **说不清必填。** 退款必须写金额，查订单不用。放在一个工具里，必填的只能写 `action` 一项，其余全靠模型记住。前面刚把「让它猜」去掉，这里又加了回来。
- **说明变成一本手册。** 每个参数都要交代哪几种动作要填、哪几种不填，五件事的规矩挤在一起，读的时候容易看串。拆成五个工具，总字数未必少，但每份说明只讲自己的事。
- **分不清危险。** 查订单可以随便查，退款应该先问人。拆成两个工具，程序看名字就知道该不该拦；合在一起，就得去翻参数。权限怎么拦，Harness 那一讲会讲。

那带 `action` 的工具就不能用吗？也不是。Anthropic 的文档就建议把 `create_pr`、`review_pr`、`merge_pr`（建立、审查、合并一个 Pull Request）合成一个带 `action` 的工具，理由是工具少了，选起来不容易混。两边都有道理：合，选工具容易；分，参数和权限清楚。拿下面三条对一对：

| | 合 | 分 |
| --- | --- | --- |
| 参数 | 大半相同 | 各用各的 |
| 顺序 | 总是连着用，中间不用拿主意 | 要看了上一步的结果才决定 |
| 后果 | 都只是查，或者都一样要紧 | 有的只查，有的会花钱、会改东西 |

还拿不准，就两种都写出来，在那组任务上各跑一遍。

<details class="pause"><summary>停一下：店里想加两个功能，「取消订单」和「查退款进度」。各自该并进 find_orders，还是单独做成工具？</summary>

按上面的表对一遍。

**取消订单**：参数是订单号和原因，和 `find_orders` 的条件不一样；要先查到是哪一张才决定取不取消；取消了就改动了数据。三条都落在「分」这一边，单独做一个工具，而且执行前先问人。

**查退款进度**：也是按顾客、日期去查，参数大半相同；只是查，不改东西；店员问「到哪了」和「退款到哪了」是同一类事。可以并进 `find_orders`，在详细档里多带一个退款进度的字段。加完之后把 12 个任务再跑一遍，看有没有哪题变错。

</details>

## 实验里讲了什么

1. **三版工具对打**：同一句话在页内的订单上真的执行，一张便条一张便条地看返回和累计的 token；可以换问题，也可以把订单加到 400 张。
2. **字段开关**：自己勾选返回哪些字段、用哪种编号，看一次返回多少 token，以及店员接着问的六件事还答不答得出。
3. **太多时怎么截**：拖动上限，对比全给、悄悄截、截了说清楚三种返回，看示意模型数出几张。
4. **报错改写**：自己写一个错的日期或状态，三种报错并排，看下一张便条各写成什么。
5. **抄编号**：填任意一种编号，看它切成几个 token、抄对的概率是多少。
6. **自己评一次**：12 个任务，五个开关，任意组合出一版工具，马上看到成绩单。

## 和前后两讲的关系

上一讲《大模型怎么调用工具》讲便条怎么写、模型怎么学会写，用的是一个只有一个参数的 `get_weather`。这一讲接着它的工具清单往下走：真要自己动手做工具时，做几个、参数叫什么、返回多少、报错写什么。

这一讲里，模型要写好几张便条才能办完一件事，我们只是一张一张看过去。下一讲《Agent Loop》把这个过程写成一段循环，并算清楚圈数多了之后，重复读的 token 会涨得多快。那时再回头看，把几张便条合成一张、把几千 token 的返回砍到一百来个，省下的比这里看到的还要多。

有两件相邻的事留给后面：几十个工具怎么按需放进上下文，在「Harness 是什么」那一讲；让模型写一段程序去调工具，中间结果根本不进上下文，在「让模型写代码来调工具」那一讲。

## 延伸阅读

- Anthropic，[Writing effective tools for AI agents](https://www.anthropic.com/engineering/writing-tools-for-agents)（2025-09-11）。这一讲的多数原则都能在这里找到，包括合并、命名、两档返回、截断和评测。
- Anthropic，[Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)（工具定义的写法与 `input_examples`）与 [Introducing advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use)（2025-11-24，例子带来的 72% → 90%）。
- Anthropic，[Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)（2024-12-19）附录 2，绝对路径的例子出自这里。
- John Yang 等，[SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering](https://arxiv.org/abs/2405.15793)（2024）。搜索工具的对照实验在表 3。
- OpenAI，[Function calling](https://developers.openai.com/api/docs/guides/function-calling)（「定义函数的最佳做法」一节）；Google ADK，[Function tools](https://adk.dev/tools-custom/function-tools/)（返回值与报错要写给模型看）。
