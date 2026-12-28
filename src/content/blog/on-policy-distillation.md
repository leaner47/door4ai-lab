---
title: "在线蒸馏：老师不写范文，只给学生自己写的每个字打分"
description: "蒸馏的另一种分工：学生自己写，老师一个字都不写，只给每个字打分。用「12 × 3 写成 36 还是 32」一个位置从头算到尾：为什么抄范文学不会回头改错，一个字的得分怎么算，平均起来为什么正好是反方向的 KL，两个方向的脾气差在哪，怎么把几位专科老师合成一个学生；最后看 Qwen3、DeepSeek-V4、Kimi K3 等公开报告把它放在哪一段。六个可交互实验。"
pubDate: 2026-12-28
tags: ["在线蒸馏", "KL 散度", "后训练", "强化学习"]
lab: /labs/on-policy-distillation/
series: ai-mastery
order: 44.5
---

<!-- 本文由 labs-src/on-policy-distillation/toy.py 从 article.src.md 生成，图和数字都由脚本算出（训练结果来自实验页里的同一份 core.js）。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

上一讲的蒸馏，是老师写范文、学生照着抄。**在线蒸馏**（on-policy distillation）把分工倒过来：**学生自己写，老师一个字都不写，只给学生写出来的每个字打分**。老师比学生更想写这个字，加分；老师几乎不会写这个字，重重扣分。

这样做有两个好处。学生练的正是它自己会走到的地方，包括写错之后该怎么办；而且每个字都有分，不像强化学习那样，整篇只有一个对错。把这些得分平均起来，正好是 KL 散度的相反数，只是方向和上一讲相反。2025 年以来，Qwen3、MiMo-V2-Flash、GLM-5、DeepSeek-V4、Kimi K3 的公开报告都用了它，其中几家还用它把好几位专科老师合成一个学生。

## 从上一讲的做法开始

上一讲讲了序列级蒸馏：老师写出大量回答，学生拿来做 SFT，一个字一个字照抄。这一讲只改两件事：**文字由谁来写**，**KL 往哪边算**。

题目沿用推理模型那一讲的苹果题：

> 一箱有 12 个苹果。买了 3 箱，吃掉 7 个，还剩几个？

写对的样子是：「3 箱是 12 × 3 = 36。吃掉 7 个，36 − 7 = 29。答案是 29。」

先只盯住一个位置：写完「12 × 3 =」之后的下一个字。（为了顺口，这一讲说的「一个字」就是一个 token，「36」也算一个字。）把候选缩小到两个，写对的「36」和算错的「32」。上一讲用 $p$ 表示老师的概率、$q$ 表示学生的概率，这里照旧：

| 下一个字 | 老师 $p$ | 学生 $q$ |
| --- | --- | --- |
| 36 | $0.95$ | $0.70$ |
| 32 | $0.05$ | $0.30$ |

老师偶尔也会错，学生错得多。这组数字是示意的，会一直用到最后。下面的图里，老师是蓝色，学生是绿色，写错的地方是橙色。

## 第一步：数一数，写错之后的那条路有几篇

按上一讲的做法，请老师把这道题写 100 篇。写成「32」的概率是 0.05，所以大约有

$$
100 \times 0.05 = 5\ \text{篇}
$$

第一步写成了「12 × 3 = 32」。换成让学生自己写 100 篇：

$$
100 \times 0.30 = 30\ \text{篇}
$$

<figure class="fig">
<svg viewBox="0 0 480 274" role="img" aria-label="老师和学生各写一百篇，写成 32 的分别是五篇和三十篇">
<text x="22.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">老师写 100 篇</text><rect x="22.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="142.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="162.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="182.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="202.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="22.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="42.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="62.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="82.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="102.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="122.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="142.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="162.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="182.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="202.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><text x="22.0" y="262.0" font-size="16" text-anchor="start" style="fill:var(--warn)">写成「32」的：5 篇</text><text x="258.0" y="22.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">学生写 100 篇</text><rect x="258.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="278.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="298.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="318.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="338.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="358.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="378.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="398.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="418.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="438.0" y="36.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="258.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="278.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="298.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="318.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="338.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="358.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="378.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="398.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="418.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="438.0" y="56.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="258.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="278.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="298.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="318.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="338.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="358.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="378.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="398.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="418.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="438.0" y="76.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="258.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="278.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="298.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="318.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="338.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="358.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="378.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="398.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="418.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="438.0" y="96.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="258.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="278.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="298.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="318.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="338.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="358.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="378.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="398.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="418.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="438.0" y="116.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="258.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="278.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="298.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="318.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="338.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="358.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="378.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="398.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="418.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="438.0" y="136.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="258.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="278.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="298.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="318.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="338.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="358.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="378.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="398.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="418.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="438.0" y="156.0" width="16.0" height="16.0" rx="3" style="fill:var(--line)"/><rect x="258.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="278.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="298.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="318.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="338.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="358.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="378.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="398.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="418.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="438.0" y="176.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="258.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="278.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="298.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="318.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="338.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="358.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="378.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="398.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="418.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="438.0" y="196.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="258.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="278.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="298.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="318.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="338.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="358.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="378.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="398.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="418.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><rect x="438.0" y="216.0" width="16.0" height="16.0" rx="3" style="fill:var(--warn)"/><text x="258.0" y="262.0" font-size="16" text-anchor="start" style="fill:var(--warn)">写成「32」的：30 篇</text>
</svg>
<figcaption>图 1　一格是一篇，橙色是第一步写成「32」的。右边学生会遇到 30 次的情形，左边的范文里只有 5 次。</figcaption>
</figure>

写完「12 × 3 = 32」，接下来最好的写法是停下来改：「？不对，应该是 36。」这个本事也要学。可是老师的 100 篇里，只有 5 篇走到了这一步，能示范的机会就这么几次；学生自己上场的时候，却有 30 次会站在这里。

这就是抄范文的毛病：**练的是老师常走的路，考的是学生自己常走的路。**

## 第二步：走偏以后没人教，错就一直错下去

假设学生抄得很好，每一步写对的概率已经和老师一样，都是 0.95。唯一没学会的，是写错以后回头改。一道题要写好几步，看看会怎样。

一步都不能错，才算没有错。两步都写对的概率是

$$
0.95 \times 0.95 = 0.9025
$$

写 10 步，是 10 个 0.95 相乘，$0.95^{10} = 0.599$；写 20 步，$0.95^{20} = 0.358$。每一步都有 95% 的把握，20 步下来，三篇里有两篇是带着错交卷的。

老师每一步也只有 0.95，但它写错以后会回头看：假设下一步有 0.9 的概率把错改过来。这时「写完第 2 步，卷面上没有错」有两种来路：

- 第 1 步对，第 2 步也对：$0.95 \times 0.95 = 0.9025$
- 第 1 步错了，第 2 步改过来：$0.05 \times 0.9 = 0.0450$

加起来是 $0.9475$，还有错的概率是 $1 - 0.9475 = 0.0525$。第 3 步照样分两种来路：

$$
\begin{aligned}
&0.9475 \times 0.95 + 0.0525 \times 0.9 \\
&= 0.900125 + 0.04725 \\
&= 0.947375
\end{aligned}
$$

和第 2 步几乎一样。往后再写多少步，都稳在 94.7%。

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="两条曲线：会回头改的稳在百分之九十四点七，不会回头改的一路降到百分之三十五点八">
<line x1="52.0" y1="190.0" x2="392.0" y2="190.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.0" y1="20.0" x2="52.0" y2="190.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="46.0" y="25.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100%</text><text x="46.0" y="110.0" font-size="14" text-anchor="end" style="fill:var(--muted)">50%</text><text x="46.0" y="195.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><line x1="52.0" y1="105.0" x2="392.0" y2="105.0" style="stroke:var(--line);stroke-width:1;stroke-dasharray:3 4;fill:none"/><text x="52.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="137.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">5</text><text x="222.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">10</text><text x="307.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">15</text><text x="392.0" y="210.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20</text><text x="406.0" y="210.0" font-size="14" text-anchor="start" style="fill:var(--muted)">步</text><polyline points="52.0,20.0 69.0,28.5 86.0,28.9 103.0,28.9 120.0,28.9 137.0,28.9 154.0,28.9 171.0,28.9 188.0,28.9 205.0,28.9 222.0,28.9 239.0,28.9 256.0,28.9 273.0,28.9 290.0,28.9 307.0,28.9 324.0,28.9 341.0,28.9 358.0,28.9 375.0,28.9 392.0,28.9" style="stroke:var(--accent);stroke-width:2.5;fill:none"/><circle cx="52.0" cy="20.0" r="2.6" style="fill:var(--accent)"/><circle cx="69.0" cy="28.5" r="2.6" style="fill:var(--accent)"/><circle cx="86.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="103.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="120.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="137.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="154.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="171.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="188.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="205.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="222.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="239.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="256.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="273.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="290.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="307.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="324.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="341.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="358.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="375.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><circle cx="392.0" cy="28.9" r="2.6" style="fill:var(--accent)"/><text x="400.0" y="24.9" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">94.7%</text><text x="400.0" y="43.9" font-size="14" text-anchor="start" style="fill:var(--accent)">会回头改</text><polyline points="52.0,20.0 69.0,28.5 86.0,36.6 103.0,44.2 120.0,51.5 137.0,58.5 154.0,65.0 171.0,71.3 188.0,77.2 205.0,82.9 222.0,88.2 239.0,93.3 256.0,98.1 273.0,102.7 290.0,107.1 307.0,111.2 324.0,115.2 341.0,118.9 358.0,122.5 375.0,125.8 392.0,129.1" style="stroke:var(--ok);stroke-width:2.5;fill:none"/><circle cx="52.0" cy="20.0" r="2.6" style="fill:var(--ok)"/><circle cx="69.0" cy="28.5" r="2.6" style="fill:var(--ok)"/><circle cx="86.0" cy="36.6" r="2.6" style="fill:var(--ok)"/><circle cx="103.0" cy="44.2" r="2.6" style="fill:var(--ok)"/><circle cx="120.0" cy="51.5" r="2.6" style="fill:var(--ok)"/><circle cx="137.0" cy="58.5" r="2.6" style="fill:var(--ok)"/><circle cx="154.0" cy="65.0" r="2.6" style="fill:var(--ok)"/><circle cx="171.0" cy="71.3" r="2.6" style="fill:var(--ok)"/><circle cx="188.0" cy="77.2" r="2.6" style="fill:var(--ok)"/><circle cx="205.0" cy="82.9" r="2.6" style="fill:var(--ok)"/><circle cx="222.0" cy="88.2" r="2.6" style="fill:var(--ok)"/><circle cx="239.0" cy="93.3" r="2.6" style="fill:var(--ok)"/><circle cx="256.0" cy="98.1" r="2.6" style="fill:var(--ok)"/><circle cx="273.0" cy="102.7" r="2.6" style="fill:var(--ok)"/><circle cx="290.0" cy="107.1" r="2.6" style="fill:var(--ok)"/><circle cx="307.0" cy="111.2" r="2.6" style="fill:var(--ok)"/><circle cx="324.0" cy="115.2" r="2.6" style="fill:var(--ok)"/><circle cx="341.0" cy="118.9" r="2.6" style="fill:var(--ok)"/><circle cx="358.0" cy="122.5" r="2.6" style="fill:var(--ok)"/><circle cx="375.0" cy="125.8" r="2.6" style="fill:var(--ok)"/><circle cx="392.0" cy="129.1" r="2.6" style="fill:var(--ok)"/><text x="400.0" y="125.1" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">35.8%</text><text x="400.0" y="144.1" font-size="14" text-anchor="start" style="fill:var(--ok)">不会回头改</text>
</svg>
<figcaption>图 2　纵轴是「写到第几步，卷面上还没有错」的概率。两条线每一步写对的概率都是 95%，差别只在写错以后会不会回头改。</figcaption>
</figure>

两条线每一步写对的概率完全相同，差别全在「错了以后会不会回来」。而这恰好是范文里最少见、学生最没机会练的一件事。文献里把它叫作误差累积（compounding error）。

抄范文并不是永远学不会回头改，只要篇数够多，那 5% 的机会也能攒起来。问题是太慢，第九步会真的训一次来比。

<details class="pause"><summary>停一下：真实的回答是一长串 token。假设每个 token 只有 1% 的机会走偏，而且走偏以后不会回来，写 100 个 token 还没走偏的概率是多少？</summary>

每个 token 不走偏的概率是 0.99，100 个连乘：$0.99^{100} = 0.366$，也就是 36.6%。1% 听起来很小，可是写到第 100 个 token，已经有六成以上的回答走偏了。推理模型一次要写几千个 token，会不会把自己拉回来就更要紧。

</details>

## 第三步：换个分工，学生写，老师批

既然学生要学的是「自己会走到的地方」，那就让它自己去走。分工改成这样：

1. **学生写。** 拿到题目，按自己现在的概率写完一整篇，对也好错也好。
2. **老师批。** 老师把这一篇从头读一遍，在每个位置上给出「换成我，写这个字的概率是多少」。它只读，不写。
3. **打分。** 把老师的概率和学生的概率一比，得到每个字的得分。
4. **学生改。** 按得分调一点参数，然后回到第 1 步，用改过的自己再写一篇。

<figure class="fig">
<svg viewBox="0 0 480 236" role="img" aria-label="离线蒸馏是老师写学生抄，在线蒸馏是学生写老师打分学生改再写">
<text x="10.0" y="24.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">离线：老师写，学生抄</text><rect x="10.0" y="38.0" width="118.0" height="40.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="69.0" y="63.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">老师写范文</text><line x1="132.0" y1="58.0" x2="168.0" y2="58.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M176.0 58.0 L166.9 62.1 L166.9 53.9 z" style="fill:var(--muted)"/><rect x="180.0" y="38.0" width="118.0" height="40.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="239.0" y="63.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">学生照抄</text><text x="10.0" y="122.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--ok)">在线：学生写，老师批</text><rect x="10.0" y="136.0" width="118.0" height="40.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="69.0" y="161.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">学生自己写</text><line x1="132.0" y1="156.0" x2="168.0" y2="156.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M176.0 156.0 L166.9 160.1 L166.9 151.9 z" style="fill:var(--muted)"/><rect x="180.0" y="136.0" width="118.0" height="40.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="239.0" y="161.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">老师逐字打分</text><line x1="302.0" y1="156.0" x2="338.0" y2="156.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M346.0 156.0 L336.9 160.1 L336.9 151.9 z" style="fill:var(--muted)"/><rect x="350.0" y="136.0" width="118.0" height="40.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="409.0" y="161.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">学生改一点</text><line x1="409.0" y1="180.0" x2="409.0" y2="206.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><line x1="409.0" y1="206.0" x2="69.0" y2="206.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><line x1="69.0" y1="206.0" x2="69.0" y2="189.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M69.0 181.0 L73.1 190.1 L64.9 190.1 z" style="fill:var(--muted)"/><text x="239.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">改完接着写，再批</text>
</svg>
<figcaption>图 3　蓝框是老师做的事，绿框是学生做的事。下面一行是一个圈：学生每改一次，写出来的东西就变一点，老师批的永远是它现在的样子。</figcaption>
</figure>

学生写成「32」的那 30 篇，现在每一篇都会有老师接着往下批：写完「32」以后，老师会怎么写，学生又写了什么。它错得越多的地方，练得也越多。

策略梯度那一讲把正在训练的模型叫作「策略」（policy）。训练用的文字由这个模型自己现写，叫 **on-policy**；由别的模型写，或者是以前存下来的，叫 **off-policy**。中文译法还没统一，「同策略」「在策略」「在线」都有人用，这一讲就叫「在线」和「离线」。上一讲的序列级蒸馏就是离线的。

（查资料时留意：早些年的论文里还有一种 online distillation，中文也叫在线蒸馏，说的是老师和学生同时训练，和这里不是一回事。）

老师这一趟也不贵。写 1000 个字要一个接一个地写，得过 1000 遍模型；读别人写好的 1000 个字，只要一遍，每个位置的概率就一起出来了（预训练那一讲讲过：因果遮罩让一句话的所有位置一次算完）。

## 第四步：一个字怎么打分

打分的办法只有一行：老师的概率除以学生的概率，再取对数。记作 $s$：

$$
s = \ln \frac{p}{q}
$$

学生写的是「36」时，$p = 0.95$，$q = 0.70$：

$$
s_{36} = \ln \frac{0.95}{0.70} = \ln 1.357 = +0.305
$$

学生写的是「32」时，$p = 0.05$，$q = 0.30$：

$$
s_{32} = \ln \frac{0.05}{0.30} = \ln 0.167 = -1.792
$$

<figure class="fig">
<svg viewBox="0 0 480 166" role="img" aria-label="36 和 32 两个字上老师和学生的概率，以及算出来的得分">
<rect x="76.0" y="10.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="95.0" y="22.0" font-size="14" text-anchor="start" style="fill:var(--accent)">老师</text><rect x="140.0" y="10.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok)"/><text x="159.0" y="22.0" font-size="14" text-anchor="start" style="fill:var(--ok)">学生</text><text x="386.0" y="22.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">得分</text><text x="62.0" y="66.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--fg)">36</text><rect x="76.0" y="38.0" width="142.5" height="19.0" rx="4" style="fill:var(--accent)"/><text x="225.5" y="53.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.95</text><rect x="76.0" y="61.0" width="105.0" height="19.0" rx="4" style="fill:var(--ok)"/><text x="188.0" y="76.0" font-size="15" text-anchor="start" style="fill:var(--ok)">0.70</text><rect x="386.0" y="47.0" width="13.4" height="24.0" rx="3" style="fill:var(--accent)"/><text x="406.4" y="65.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--accent)">+0.305</text><text x="62.0" y="136.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--fg)">32</text><rect x="76.0" y="108.0" width="7.5" height="19.0" rx="4" style="fill:var(--accent)"/><text x="90.5" y="123.0" font-size="15" text-anchor="start" style="fill:var(--accent)">0.05</text><rect x="76.0" y="131.0" width="45.0" height="19.0" rx="4" style="fill:var(--ok)"/><text x="128.0" y="146.0" font-size="15" text-anchor="start" style="fill:var(--ok)">0.30</text><rect x="307.2" y="117.0" width="78.8" height="24.0" rx="3" style="fill:var(--warn)"/><text x="394.0" y="135.0" font-size="16" text-anchor="start" font-weight="600" style="fill:var(--warn)">−1.792</text><line x1="386.0" y1="30.0" x2="386.0" y2="158.0" style="stroke:var(--muted);stroke-width:1.4;fill:none"/>
</svg>
<figcaption>图 4　左边是老师和学生写这个字的概率，右边是得分 ln(<i>p</i>/<i>q</i>)。蓝色向右是加分，橙色向左是扣分。</figcaption>
</figure>

正负号的意思很直接：

- 比值大于 1，老师比学生更想写这个字，得分是正的：以后多写。
- 比值等于 1，两个人看法一样，$\ln 1 = 0$，不加不减。
- 比值小于 1，学生写得比老师多，得分是负的：以后少写。

为什么要取对数？一是让加分和扣分对称：老师的概率是学生的 6 倍，得 $+1.792$；只有学生的 1/6，得 $-1.792$。二是一句话的概率是每个字的概率乘起来，取了对数，乘法变成加法，每个字的得分就能一个个分开看。

<details class="pause"><summary>停一下：如果学生写「36」的概率已经到了 0.99，比老师的 0.95 还高，它写出「36」会得几分？</summary>

$\ln(0.95/0.99) = -0.041$，扣一点点分。答案明明是对的，为什么还要扣？因为老师判的不是对错，它说的是「和我比，你写多了还是写少了」。学生比老师更有把握，也算不像老师。这一点会决定它最后停在哪里，第七步会看到。

</details>

## 第五步：沿着一整句打分，看见是哪个字开始错的

现在把学生写错的一篇从头批到尾。它一共 22 个字：

> 3 箱是 12 × 3 = 32。吃掉 7 个，32 − 7 = 25。答案是 25

每个位置都有老师和学生两个概率，照上一步的办法逐个算得分。先看图里左边那根彩色的柱子：

<figure class="fig">
<svg viewBox="0 0 480 268" role="img" aria-label="学生写的一篇解答，每个字的得分画成一根柱子">
<text x="8.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--fg)">老师打的分：</text><rect x="94.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--warn)"/><text x="113.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--warn)">扣</text><rect x="136.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="155.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--accent)">加</text><rect x="196.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--line)"/><text x="215.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">强化学习：整篇一个 −1</text><line x1="6.0" y1="68.0" x2="474.0" y2="68.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="27.2" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="28.2" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="14.2" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="69.6" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">箱</text><rect x="70.6" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="56.6" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="112.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">是</text><rect x="113.0" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="99.0" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="154.4" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">12</text><rect x="155.4" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="141.4" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="196.8" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">×</text><rect x="197.8" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="183.8" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="239.2" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">3</text><rect x="240.2" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="226.2" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="281.6" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">=</text><rect x="282.6" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="268.6" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="324.0" y="56.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">32</text><rect x="325.0" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="311.0" y="68.0" width="12.0" height="60.9" rx="2" style="fill:var(--warn)"/><text x="325.0" y="144.9" font-size="14" text-anchor="middle" style="fill:var(--warn)">−1.79</text><text x="366.4" y="56.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--warn)">。</text><rect x="367.4" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="353.4" y="68.0" width="12.0" height="76.5" rx="2" style="fill:var(--warn)"/><text x="367.4" y="160.5" font-size="14" text-anchor="middle" style="fill:var(--warn)">−2.25</text><text x="408.8" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">吃掉</text><rect x="409.8" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="395.8" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="451.2" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">7</text><rect x="452.2" y="68.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="438.2" y="66.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><line x1="6.0" y1="204.0" x2="474.0" y2="204.0" style="stroke:var(--line);stroke-width:1.2;fill:none"/><text x="27.2" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">个</text><rect x="28.2" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="14.2" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="69.6" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">，</text><rect x="70.6" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="56.6" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="112.0" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">32</text><rect x="113.0" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="99.0" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="154.4" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">−</text><rect x="155.4" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="141.4" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="196.8" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">7</text><rect x="197.8" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="183.8" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="239.2" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">=</text><rect x="240.2" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="226.2" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="281.6" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">25</text><rect x="282.6" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="268.6" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="282.6" y="254.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">+0.04</text><text x="324.0" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">。</text><rect x="325.0" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="311.0" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="366.4" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">答案</text><rect x="367.4" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="353.4" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="408.8" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">是</text><rect x="409.8" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="395.8" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/><text x="451.2" y="192.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">25</text><rect x="452.2" y="204.0" width="12.0" height="34.0" rx="2" style="fill:var(--line)"/><rect x="438.2" y="202.5" width="12.0" height="1.5" rx="2" style="fill:var(--accent)"/>
</svg>
<figcaption>图 5　学生写错的一篇，22 个字，每个字左边一根是老师打的分，右边灰色一根是强化学习给的。老师的分几乎全落在「32」和它后面的句号上；灰色的每根都一样长（各字的概率是示意数字）。</figcaption>
</figure>

三个地方值得停下来看。

**「32」：$-1.792$。** 上一步算过，这是错开始的地方。

**紧跟着的句号：$-2.251$，扣得更狠。** 老师读到「12 × 3 = 32」，有 0.9 的概率会写「？不对」回头改（第二步的那个数），写句号接着往下走的概率只有 0.10；学生却有 0.95 的概率直接写句号。所以 $\ln(0.10/0.95) = -2.251$。老师在说：错已经写下了，这时候不该往下走。

**最后算出来的「25」：$+0.042$，一点没扣。** 25 明明是错的答案。可是老师看到的前文是「32 − 7 =」，接下来写 25 就是对的：老师给 0.97，学生给 0.93，$\ln(0.97/0.93) = +0.042$。错是前面带来的，和这个字无关。

其余的字，老师和学生的概率差不多，得分只有 $+0.01$ 到 $+0.04$。所以老师的分数自己就把账算清了：**错从哪个字开始，分就扣在哪个字上。** Thinking Machines 的文章里放过一条真实的例子，看到的也是这样：扣分最重的是把思路带偏的那几个字，最后那个错误的答案反而没怎么扣。

### 和强化学习比一比

同样这一篇，换成后训练那一讲的强化学习会怎样？程序只看最后的答案：25 不等于 29，错。假设同一组里两对两错，那一讲算过，答错的优势是 $-1$。这个 $-1$ 会记到整篇的每一个字上，也就是图 5 里一样长的灰柱子：连写得好好的「12」「×」「吃掉」，也一起挨罚。

要靠它看出问题在「32」上，只能写很多很多篇：在答对的那些篇里，「12」「×」又会得到 $+1$，正负慢慢抵消，最后剩下只在错的篇里出现的那几个字一直在挨罚。就算到了这一步，「32」和后面没算错的「25」还是分不开，它们几乎总是一起出现。在线蒸馏不用等，一篇里就分清楚了。

其余的做法两者很像，都是自己写、打分、按得分调参数。所以强化学习的那套训练程序拿来就能用，把「优势」换成 $\ln(p/q)$ 就行。

## 第六步：平均起来，就是反方向的 KL

回到「12 × 3 =」后面那个位置。学生反复写很多次，平均每次得几分？写出「36」的机会是 0.70，每次得 $+0.305$；写出「32」的机会是 0.30，每次得 $-1.792$：

$$
\begin{aligned}
&0.70 \times 0.305 - 0.30 \times 1.792 \\
&= 0.214 - 0.538 = -0.324
\end{aligned}
$$

用符号写，就是每个字的得分乘上学生写它的概率，再加起来：

$$
\sum_i q_i \ln \frac{p_i}{q_i}
$$

把对数里的分子分母对调，正好变一个负号：

$$
\sum_i q_i \ln \frac{p_i}{q_i} = -\sum_i q_i \ln \frac{q_i}{p_i}
$$

右边那个求和是一个 KL 散度。上一讲的 KL 长这样：

$$
\mathrm{KL}(p \,\|\, q) = \sum_i p_i \ln \frac{p_i}{q_i}
$$

这里的是 $p$ 和 $q$ 换了位置：

$$
\mathrm{KL}(q \,\|\, p) = \sum_i q_i \ln \frac{q_i}{p_i}
$$

所以**平均得分就是 $-\mathrm{KL}(q \,\|\, p)$**：得分越高，这个 KL 越小。它在我们的例子里是 0.324。上一讲的那个方向，用同样的数字算一遍：

$$
\begin{aligned}
&\mathrm{KL}(p \,\|\, q) \\
&= 0.95 \times 0.305 - 0.05 \times 1.792 \\
&= 0.2901 - 0.0896 = 0.2005
\end{aligned}
$$

两个数不一样。两个方向的差别只有一处：**按谁的概率来加权。**

| | 写法 | 按谁加权 | 谁写的字 |
| --- | --- | --- | --- |
| 正向 KL | $\mathrm{KL}(p \,\Vert\, q)$ | 老师 | 老师写（上一讲） |
| 反向 KL | $\mathrm{KL}(q \,\Vert\, p)$ | 学生 | 学生写（这一讲） |

为什么会自动变成反向？因为字是学生写的，「36」出现的机会就是 $q$，不是 $p$。把手里这些字的得分直接取平均，权重只能是 $q$。

反过来的 KL 其实见过一次。RLHF 那一讲的绳子是 $\mathrm{KL}(\pi \,\|\, \pi_{\text{ref}})$：正在训练的模型写在前面，被参照的写在后面，和 $\mathrm{KL}(q \,\|\, p)$ 是同一个方向。区别在用法：那里参照的是训练前的自己，KL 是一根**绳子**，不让它跑远；这里参照的是老师，KL 本身就是**目标**，要它贴过去。

## 第七步：走一步，写错的概率减半

有了得分，怎么改参数？用策略梯度那一讲的办法：写出一个字，就用它的得分乘上 $y - q$，投一票。$y$ 是标记，写出来的是这个字就是 1，否则是 0。

先准备学生的分数（logit）。取 $z_{36} = 0.847$，$z_{32} = 0$，用 softmax 验算：$e^{0.847} = 2.333$，$e^0 = 1$，

$$
\frac{2.333}{2.333 + 1} = 0.700
$$

正好是学生写「36」的 0.70。

看「36」这一格会收到什么样的票。

| 学生写了 | 机会 | 得分 $s$ | $y - q$ | 投给「36」的票 |
| --- | --- | --- | --- | --- |
| 36 | $0.70$ | $+0.305$ | $1 - 0.70 = 0.30$ | $+0.092$ |
| 32 | $0.30$ | $-1.792$ | $0 - 0.70 = -0.70$ | $+1.254$ |

第二行是负负得正：写「32」被扣分，「32」的机会让出来，就等于把「36」往上推。按机会平均：

$$
\begin{aligned}
&0.70 \times 0.092 + 0.30 \times 1.254 \\
&= 0.064 + 0.376 = 0.440
\end{aligned}
$$

大部分推力来自写错的那三成。只有两个候选，「36」加多少，「32」就减多少，所以「32」那一格是 $-0.440$。

学习率取 1，把平均票加到分数上（这里多留一位小数）：

$$
\begin{aligned}
z_{36} &= 0.8473 + 0.4404 = 1.2877 \\
z_{32} &= 0 - 0.4404 = -0.4404
\end{aligned}
$$

再做一次 softmax。$e^{1.2877} = 3.624$，$e^{-0.4404} = 0.644$，加起来 $4.268$：

$$
\frac{3.624}{4.268} = 0.849
$$

<figure class="fig">
<svg viewBox="0 0 480 172" role="img" aria-label="更新前后学生写 36 和 32 的概率">
<text x="92.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">更新前</text><text x="292.0" y="22.0" font-size="15" text-anchor="start" style="fill:var(--muted)">走一步之后</text><text x="76.0" y="56.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--fg)">36</text><rect x="92.0" y="36.0" width="84.0" height="28.0" rx="4" style="fill:var(--ok)"/><line x1="206.0" y1="31.0" x2="206.0" y2="69.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><text x="168.0" y="56.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--bg)">70.0%</text><rect x="292.0" y="36.0" width="101.9" height="28.0" rx="4" style="fill:var(--ok)"/><line x1="406.0" y1="31.0" x2="406.0" y2="69.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><text x="385.9" y="56.0" font-size="15" text-anchor="end" font-weight="600" style="fill:var(--bg)">84.9%</text><text x="76.0" y="106.0" font-size="18" text-anchor="end" font-weight="600" style="fill:var(--fg)">32</text><rect x="92.0" y="86.0" width="36.0" height="28.0" rx="4" style="fill:var(--warn)"/><line x1="98.0" y1="81.0" x2="98.0" y2="119.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><text x="136.0" y="106.0" font-size="15" text-anchor="start" style="fill:var(--warn)">30.0%</text><rect x="292.0" y="86.0" width="18.1" height="28.0" rx="4" style="fill:var(--warn)"/><line x1="298.0" y1="81.0" x2="298.0" y2="119.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><text x="318.1" y="106.0" font-size="15" text-anchor="start" style="fill:var(--warn)">15.1%</text><line x1="92.0" y1="148.0" x2="92.0" y2="164.0" style="stroke:var(--accent);stroke-width:2.4;fill:none"/><text x="100.0" y="162.0" font-size="14" text-anchor="start" style="fill:var(--accent)">老师的概率</text>
</svg>
<figcaption>图 6　学生写「36」和「32」的概率，竖线是老师的概率。走一步，写错的概率从 30.0% 降到 15.1%。</figcaption>
</figure>

写错的概率从 30.0% 降到 15.1%。接着走，第 5 步写对 92.0%，第 10 步 93.7%，越来越慢，最后停在 95%。因为学生越像老师，$p/q$ 越接近 1，得分越接近 0，推力就没了。**终点是和老师一样，不是满分。**

<details class="pause"><summary>停一下：得分 ln(<i>p</i>/<i>q</i>) 里面也有学生自己的 <i>q</i>。训练程序求导时把得分当成一个固定的数，会不会算错？</summary>

不会。漏掉的那部分，是 $q$ 变了以后得分自己的变化。写出一个字，得分里的 $-\ln q$ 对「36」那一格的导数是 $-(y - q)$。按机会平均：

- 写「36」：$0.70 \times (-0.30) = -0.21$
- 写「32」：$0.30 \times 0.70 = +0.21$

加起来是 0。原因是概率之和永远等于 1，一个涨多少，其余的就跌多少，这部分平均下来总会抵消。所以 MiMo-V2-Flash、GLM-5、Kimi K3 的公式里都写明：得分当常数用，不对它求导（记作 sg，stop gradient）。DeepSeek-V4 不只看写出来的那个字，它拿整个词表直接算反向 KL，也就用不着这样处理，第八步会讲。

</details>

## 第八步：只看写出来的那个字，还是看整个词表

上一步用的是**平均**票 0.440。真训练的时候，学生在这个位置只写了一个字，手里只有一票：不是 0.092 就是 1.254，没有哪一票是 0.440。

只凭一票就走一步，会怎样？

- 写出来的是「36」：$z_{36}$ 加 0.092，$z_{32}$ 减 0.092，写对的概率从 70% 挪到 73.7%，几乎没动。
- 写出来的是「32」：加减的是 1.254，一下子到 96.6%，冲过了老师的 95%。

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="二十个学生各走二十步，只看写出来的字时曲线散开，看整个词表时只有一条线">
<text x="46.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">只看写出来的那个字</text><line x1="46.0" y1="184.0" x2="222.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="46.0" y1="44.0" x2="46.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="40.0" y="169.0" font-size="13" text-anchor="end" style="fill:var(--muted)">70%</text><text x="40.0" y="129.0" font-size="13" text-anchor="end" style="fill:var(--muted)">80%</text><text x="40.0" y="89.0" font-size="13" text-anchor="end" style="fill:var(--muted)">90%</text><text x="40.0" y="49.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><line x1="46.0" y1="64.0" x2="222.0" y2="64.0" style="stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,139.2 72.4,131.8 81.2,126.0 90.0,54.7 98.8,54.7 107.6,54.7 116.4,54.7 125.2,54.7 134.0,54.7 142.8,54.7 151.6,54.7 160.4,54.8 169.2,54.8 178.0,54.8 186.8,54.8 195.6,54.8 204.4,54.8 213.2,54.8 222.0,54.9" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,57.5 81.2,57.5 90.0,57.5 98.8,57.6 107.6,57.6 116.4,57.6 125.2,57.6 134.0,57.6 142.8,57.6 151.6,57.6 160.4,57.7 169.2,57.7 178.0,57.7 186.8,57.7 195.6,57.7 204.4,57.7 213.2,57.8 222.0,57.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,139.2 72.4,131.8 81.2,126.0 90.0,121.4 98.8,117.5 107.6,114.2 116.4,111.4 125.2,108.9 134.0,106.7 142.8,104.8 151.6,103.0 160.4,101.4 169.2,100.0 178.0,54.8 186.8,54.8 195.6,54.8 204.4,54.8 213.2,54.8 222.0,54.9" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,71.8 81.2,71.7 90.0,71.6 98.8,71.6 107.6,71.5 116.4,71.4 125.2,71.4 134.0,71.3 142.8,71.2 151.6,71.2 160.4,71.1 169.2,71.0 178.0,71.0 186.8,59.9 195.6,59.9 204.4,59.9 213.2,59.9 222.0,60.0" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,56.0 72.4,56.0 81.2,56.0 90.0,56.0 98.8,56.0 107.6,56.1 116.4,56.1 125.2,56.1 134.0,56.1 142.8,74.5 151.6,58.6 160.4,58.6 169.2,58.6 178.0,58.6 186.8,70.0 195.6,69.9 204.4,69.9 213.2,69.8 222.0,69.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,139.2 72.4,131.8 81.2,126.0 90.0,54.7 98.8,54.7 107.6,54.7 116.4,54.7 125.2,54.7 134.0,54.7 142.8,54.7 151.6,54.7 160.4,54.8 169.2,54.8 178.0,54.8 186.8,54.8 195.6,54.8 204.4,54.8 213.2,54.8 222.0,54.9" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,57.5 81.2,57.5 90.0,57.5 98.8,57.6 107.6,57.6 116.4,57.6 125.2,57.6 134.0,57.6 142.8,57.6 151.6,57.6 160.4,57.7 169.2,57.7 178.0,57.7 186.8,57.7 195.6,57.7 204.4,57.7 213.2,57.8 222.0,57.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,57.5 81.2,57.5 90.0,57.5 98.8,57.6 107.6,57.6 116.4,57.6 125.2,57.6 134.0,57.6 142.8,57.6 151.6,57.6 160.4,57.7 169.2,57.7 178.0,57.7 186.8,57.7 195.6,57.7 204.4,57.7 213.2,57.8 222.0,57.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,56.0 72.4,56.0 81.2,56.0 90.0,56.0 98.8,56.0 107.6,56.1 116.4,56.1 125.2,56.1 134.0,56.1 142.8,56.1 151.6,56.1 160.4,56.1 169.2,56.2 178.0,56.2 186.8,74.4 195.6,74.3 204.4,74.2 213.2,74.0 222.0,73.9" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,57.5 81.2,71.8 90.0,71.7 98.8,71.6 107.6,71.5 116.4,59.7 125.2,59.7 134.0,59.7 142.8,59.7 151.6,59.7 160.4,59.7 169.2,59.7 178.0,59.8 186.8,59.8 195.6,59.8 204.4,59.8 213.2,59.8 222.0,59.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,57.5 81.2,57.5 90.0,57.5 98.8,57.6 107.6,57.6 116.4,57.6 125.2,57.6 134.0,57.6 142.8,57.6 151.6,57.6 160.4,57.7 169.2,57.7 178.0,57.7 186.8,57.7 195.6,57.7 204.4,57.7 213.2,57.8 222.0,57.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,139.2 72.4,131.8 81.2,126.0 90.0,121.4 98.8,117.5 107.6,54.5 116.4,54.5 125.2,54.5 134.0,54.5 142.8,54.5 151.6,54.5 160.4,54.6 169.2,54.6 178.0,54.6 186.8,78.3 195.6,78.1 204.4,77.9 213.2,77.7 222.0,57.7" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,139.2 72.4,131.8 81.2,126.0 90.0,121.4 98.8,117.5 107.6,54.5 116.4,54.5 125.2,54.5 134.0,54.5 142.8,54.5 151.6,54.5 160.4,54.6 169.2,54.6 178.0,54.6 186.8,54.6 195.6,54.6 204.4,54.6 213.2,54.6 222.0,54.6" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,57.5 81.2,57.5 90.0,57.5 98.8,57.6 107.6,57.6 116.4,57.6 125.2,57.6 134.0,57.6 142.8,57.6 151.6,57.6 160.4,57.7 169.2,57.7 178.0,57.7 186.8,57.7 195.6,57.7 204.4,57.7 213.2,57.8 222.0,57.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,56.0 72.4,56.0 81.2,56.0 90.0,56.0 98.8,56.0 107.6,56.1 116.4,56.1 125.2,56.1 134.0,56.1 142.8,56.1 151.6,56.1 160.4,56.1 169.2,56.2 178.0,56.2 186.8,56.2 195.6,56.2 204.4,56.2 213.2,56.2 222.0,56.2" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,139.2 72.4,55.3 81.2,55.3 90.0,55.3 98.8,55.3 107.6,55.3 116.4,55.3 125.2,55.3 134.0,55.4 142.8,55.4 151.6,55.4 160.4,55.4 169.2,55.4 178.0,55.4 186.8,55.4 195.6,55.5 204.4,55.5 213.2,55.5 222.0,55.5" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,139.2 72.4,131.8 81.2,126.0 90.0,121.4 98.8,117.5 107.6,114.2 116.4,111.4 125.2,54.5 134.0,54.5 142.8,54.5 151.6,54.5 160.4,54.5 169.2,54.5 178.0,54.5 186.8,54.6 195.6,54.6 204.4,54.6 213.2,54.6 222.0,54.6" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,57.5 81.2,57.5 90.0,57.5 98.8,57.6 107.6,57.6 116.4,57.6 125.2,57.6 134.0,57.6 142.8,57.6 151.6,57.6 160.4,57.7 169.2,57.7 178.0,57.7 186.8,57.7 195.6,57.7 204.4,57.7 213.2,57.8 222.0,57.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,57.5 63.6,57.5 72.4,57.5 81.2,57.5 90.0,57.5 98.8,57.6 107.6,57.6 116.4,57.6 125.2,57.6 134.0,57.6 142.8,57.6 151.6,57.6 160.4,57.7 169.2,57.7 178.0,57.7 186.8,57.7 195.6,57.7 204.4,57.7 213.2,57.8 222.0,57.8" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><polyline points="46.0,164.0 54.8,149.2 63.6,139.2 72.4,55.3 81.2,55.3 90.0,55.3 98.8,55.3 107.6,55.3 116.4,55.3 125.2,55.3 134.0,55.4 142.8,55.4 151.6,55.4 160.4,55.4 169.2,55.4 178.0,55.4 186.8,55.4 195.6,55.5 204.4,55.5 213.2,55.5 222.0,55.5" style="stroke:var(--ok);stroke-width:1.4;stroke-opacity:0.75;fill:none"/><text x="46.0" y="203.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="222.0" y="203.0" font-size="13" text-anchor="end" style="fill:var(--muted)">20 步</text><text x="292.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">看整个词表</text><line x1="292.0" y1="184.0" x2="468.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="292.0" y1="44.0" x2="292.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="286.0" y="169.0" font-size="13" text-anchor="end" style="fill:var(--muted)">70%</text><text x="286.0" y="129.0" font-size="13" text-anchor="end" style="fill:var(--muted)">80%</text><text x="286.0" y="89.0" font-size="13" text-anchor="end" style="fill:var(--muted)">90%</text><text x="286.0" y="49.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><line x1="292.0" y1="64.0" x2="468.0" y2="64.0" style="stroke:var(--accent);stroke-width:1.6;stroke-dasharray:5 4;fill:none"/><polyline points="292.0,164.0 300.8,104.3 309.6,90.0 318.4,83.0 327.2,78.8 336.0,75.9 344.8,73.8 353.6,72.2 362.4,71.0 371.2,70.0 380.0,69.2 388.8,68.5 397.6,68.0 406.4,67.5 415.2,67.1 424.0,66.7 432.8,66.4 441.6,66.1 450.4,65.9 459.2,65.7 468.0,65.5" style="stroke:var(--ok);stroke-width:2.8;stroke-opacity:1;fill:none"/><text x="292.0" y="203.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">0</text><text x="468.0" y="203.0" font-size="13" text-anchor="end" style="fill:var(--muted)">20 步</text>
</svg>
<figcaption>图 7　20 个学生从 70% 出发，每步只写一个字。纵轴是写「36」的概率，虚线是老师的 95%。左边每个学生走的路都不一样，有的一步冲过头；右边 20 条线完全重合。</figcaption>
</figure>

让 20 个学生都从 70% 出发，各写各的，路线就散成图 7 左边的样子。平均是对的，单独一个学生会忽快忽慢、冲过头。

办法有两个。一个是多写几份再平均，误差按 $1/\sqrt N$ 缩小（随机数、平均与方差那一讲）。另一个办法更彻底：**干脆不抽。** 老师在这个位置本来就算出了整个词表的概率，学生也算出了自己的，每个字的机会和得分都知道，可以直接把平均票算出来，就像上一步那张表那样。图 7 右边，20 个学生走的是同一条线。（消掉的只是「这个位置写了哪个字」的运气；一篇走到哪些位置，仍然是学生自己写出来的。）

代价是数据量。词表有十几万个 token，每个位置都要拿到老师的整张概率表，而不是一个数。公开报告里两种都有人用：

- **DeepSeek-V4 看整个词表。** 报告的说法是，只看写出来的字省资源，但梯度抖得厉害，经常让训练不稳。为了省空间，他们不存概率表，只存老师最后一层算出的向量，用的时候再过一遍输出层，把概率算回来。
- **Kimi K3 只看写出来的字**，再把得分截断：太大的按上限算，太小的按下限算。它也试过让老师多给前几名的概率，收敛速度和最后效果都没看到明显好处。

两家的结论并不一致，这件事还没有定论。

## 第九步：真的训一次，抄范文和在线批改

前面说抄范文「学得到，但太慢」。慢多少，训一次看看。

题目改成要写 10 步的长题。学生只有两样本事：

- 前面没错的时候，这一步写对的概率，起点 0.70，老师是 0.95。
- 前面有错的时候，回头改过来的概率，起点 0.05，老师是 0.90。

10 步写完，卷面上没有错，就算做对。照第二步的算法，起点的学生做对的概率只有 15.4%，老师是 94.7%。

两个学生从同一个起点出发，学习率都是 0.1，每练一篇就改一次参数：

- **抄范文**：老师写一篇，学生在每个位置按 SFT 的 $y - q$ 学，$y$ 是老师写的那个字。
- **在线批改**：学生自己写一篇，老师给每个字打分，学生按 $s\,(y - q)$ 学。

<figure class="fig">
<svg viewBox="0 0 480 234" role="img" aria-label="两种训法下十步题做对率随篇数的变化">
<line x1="52.0" y1="206.0" x2="460.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="52.0" y1="16.0" x2="52.0" y2="206.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="46.0" y="21.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100%</text><text x="46.0" y="116.0" font-size="14" text-anchor="end" style="fill:var(--muted)">50%</text><text x="46.0" y="211.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="52.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">0</text><text x="133.6" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">20</text><text x="256.0" y="226.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">50</text><text x="460.0" y="226.0" font-size="14" text-anchor="end" style="fill:var(--muted)">100 篇</text><polygon points="52.0,176.7 56.1,156.9 60.2,138.3 64.2,123.0 68.3,110.6 72.4,102.2 76.5,96.1 80.6,89.0 84.6,83.9 88.7,78.8 92.8,73.9 96.9,70.2 101.0,67.0 105.0,64.2 109.1,60.5 113.2,58.0 117.3,55.3 121.4,54.0 125.4,52.2 129.5,50.3 133.6,48.0 137.7,46.7 141.8,44.9 145.8,44.3 149.9,43.1 154.0,41.8 158.1,40.0 162.2,39.2 166.2,38.9 170.3,37.8 174.4,36.9 178.5,35.7 182.6,35.3 186.6,34.5 190.7,33.9 194.8,33.9 198.9,33.4 203.0,32.7 207.0,31.9 211.1,31.4 215.2,31.2 219.3,30.5 223.4,30.3 227.4,29.9 231.5,29.6 235.6,29.8 239.7,29.4 243.8,28.9 247.8,28.9 251.9,28.5 256.0,28.4 260.1,27.8 264.2,27.5 268.2,27.2 272.3,27.3 276.4,26.9 280.5,26.7 284.6,26.4 288.6,26.3 292.7,26.1 296.8,26.0 300.9,26.0 305.0,26.0 309.0,26.0 313.1,25.7 317.2,25.5 321.3,25.7 325.4,25.5 329.4,25.2 333.5,25.2 337.6,25.0 341.7,25.2 345.8,24.8 349.8,24.6 353.9,24.7 358.0,24.6 362.1,24.3 366.2,24.5 370.2,24.4 374.3,24.2 378.4,24.3 382.5,24.3 386.6,24.4 390.6,24.3 394.7,24.3 398.8,24.2 402.9,24.0 407.0,23.9 411.0,24.3 415.1,23.9 419.2,23.9 423.3,23.9 427.4,23.8 431.4,24.1 435.5,24.0 439.6,23.9 443.7,23.9 447.8,24.0 451.8,24.1 455.9,23.9 460.0,23.9 460.0,31.9 455.9,32.2 451.8,32.8 447.8,32.2 443.7,32.9 439.6,32.9 435.5,32.1 431.4,32.7 427.4,33.1 423.3,32.9 419.2,32.3 415.1,32.9 411.0,32.7 407.0,32.0 402.9,32.1 398.8,32.6 394.7,32.5 390.6,32.4 386.6,32.8 382.5,33.2 378.4,32.7 374.3,33.1 370.2,33.3 366.2,33.0 362.1,33.5 358.0,33.6 353.9,33.0 349.8,33.4 345.8,33.0 341.7,33.2 337.6,33.4 333.5,33.5 329.4,33.7 325.4,34.1 321.3,33.4 317.2,33.9 313.1,33.6 309.0,33.7 305.0,34.8 300.9,35.0 296.8,34.8 292.7,35.6 288.6,35.8 284.6,35.3 280.5,36.3 276.4,36.3 272.3,36.8 268.2,37.7 264.2,37.4 260.1,38.0 256.0,37.5 251.9,38.5 247.8,38.3 243.8,37.4 239.7,38.5 235.6,38.9 231.5,39.7 227.4,40.1 223.4,41.6 219.3,41.5 215.2,42.3 211.1,42.0 207.0,44.3 203.0,44.2 198.9,45.2 194.8,45.1 190.7,44.9 186.6,46.6 182.6,48.2 178.5,49.5 174.4,50.9 170.3,52.2 166.2,53.3 162.2,53.8 158.1,54.1 154.0,55.4 149.9,55.7 145.8,57.8 141.8,59.6 137.7,60.9 133.6,62.8 129.5,64.6 125.4,66.6 121.4,69.1 117.3,72.0 113.2,74.5 109.1,77.1 105.0,81.1 101.0,83.6 96.9,87.2 92.8,92.6 88.7,95.6 84.6,100.6 80.6,107.2 76.5,114.4 72.4,121.6 68.3,129.6 64.2,140.0 60.2,150.4 56.1,164.9 52.0,176.7" style="fill:var(--accent);fill-opacity:0.16"/><polygon points="52.0,176.7 56.1,141.8 60.2,110.5 64.2,83.6 68.3,66.8 72.4,54.6 76.5,48.2 80.6,42.0 84.6,38.4 88.7,36.4 92.8,34.9 96.9,32.9 101.0,32.4 105.0,31.1 109.1,30.6 113.2,30.1 117.3,29.9 121.4,29.4 125.4,29.1 129.5,28.9 133.6,28.8 137.7,28.5 141.8,28.3 145.8,28.1 149.9,28.0 154.0,27.9 158.1,27.7 162.2,27.6 166.2,27.6 170.3,27.5 174.4,27.4 178.5,27.4 182.6,27.3 186.6,27.2 190.7,27.1 194.8,27.1 198.9,27.0 203.0,27.0 207.0,27.0 211.1,27.0 215.2,26.9 219.3,26.9 223.4,26.9 227.4,26.8 231.5,26.8 235.6,26.7 239.7,26.7 243.8,26.7 247.8,26.7 251.9,26.7 256.0,26.7 260.1,26.6 264.2,26.6 268.2,26.6 272.3,26.6 276.4,26.6 280.5,26.6 284.6,26.6 288.6,26.5 292.7,26.5 296.8,26.5 300.9,26.5 305.0,26.5 309.0,26.5 313.1,26.5 317.2,26.5 321.3,26.4 325.4,26.4 329.4,26.4 333.5,26.4 337.6,26.4 341.7,26.4 345.8,26.4 349.8,26.4 353.9,26.4 358.0,26.4 362.1,26.3 366.2,26.3 370.2,26.3 374.3,26.3 378.4,26.3 382.5,26.3 386.6,26.3 390.6,26.3 394.7,26.3 398.8,26.3 402.9,26.3 407.0,26.3 411.0,26.3 415.1,26.3 419.2,26.3 423.3,26.3 427.4,26.3 431.4,26.3 435.5,26.2 439.6,26.2 443.7,26.2 447.8,26.2 451.8,26.2 455.9,26.2 460.0,26.2 460.0,26.7 455.9,26.7 451.8,26.7 447.8,26.8 443.7,26.8 439.6,26.8 435.5,26.8 431.4,26.8 427.4,26.8 423.3,26.9 419.2,26.9 415.1,26.9 411.0,26.9 407.0,26.9 402.9,26.9 398.8,26.9 394.7,26.9 390.6,27.0 386.6,27.0 382.5,27.0 378.4,27.0 374.3,27.0 370.2,27.0 366.2,27.0 362.1,27.0 358.0,27.0 353.9,27.1 349.8,27.1 345.8,27.1 341.7,27.2 337.6,27.2 333.5,27.2 329.4,27.2 325.4,27.2 321.3,27.4 317.2,27.4 313.1,27.4 309.0,27.5 305.0,27.5 300.9,27.6 296.8,27.6 292.7,27.7 288.6,27.7 284.6,27.7 280.5,27.7 276.4,27.7 272.3,27.7 268.2,27.8 264.2,27.8 260.1,28.0 256.0,28.0 251.9,28.1 247.8,28.2 243.8,28.3 239.7,28.5 235.6,28.6 231.5,28.6 227.4,28.9 223.4,28.9 219.3,29.0 215.2,29.0 211.1,29.1 207.0,29.2 203.0,29.4 198.9,29.5 194.8,29.7 190.7,29.9 186.6,30.2 182.6,30.4 178.5,30.9 174.4,31.0 170.3,31.1 166.2,31.4 162.2,32.0 158.1,32.5 154.0,32.8 149.9,32.9 145.8,33.5 141.8,34.6 137.7,34.7 133.6,35.7 129.5,36.3 125.4,37.7 121.4,39.3 117.3,41.9 113.2,43.1 109.1,45.8 105.0,48.8 101.0,52.3 96.9,55.8 92.8,61.4 88.7,68.5 84.6,80.1 80.6,91.8 76.5,98.7 72.4,115.7 68.3,131.0 64.2,138.4 60.2,151.8 56.1,165.3 52.0,176.7" style="fill:var(--ok);fill-opacity:0.16"/><polyline points="52.0,176.7 56.1,159.7 60.2,143.7 64.2,131.3 68.3,120.4 72.4,111.8 76.5,104.5 80.6,97.9 84.6,92.2 88.7,87.3 92.8,82.4 96.9,78.3 101.0,75.0 105.0,71.8 109.1,68.9 113.2,66.3 117.3,63.7 121.4,61.7 125.4,59.6 129.5,57.5 133.6,55.5 137.7,53.8 141.8,52.1 145.8,50.7 149.9,49.2 154.0,47.8 158.1,46.7 162.2,46.0 166.2,45.3 170.3,44.2 174.4,43.1 178.5,42.1 182.6,41.2 186.6,40.5 190.7,39.6 194.8,39.2 198.9,38.6 203.0,38.1 207.0,37.7 211.1,36.8 215.2,36.4 219.3,35.7 223.4,35.3 227.4,34.7 231.5,34.3 235.6,34.0 239.7,33.6 243.8,33.1 247.8,32.9 251.9,32.6 256.0,32.4 260.1,32.3 264.2,32.0 268.2,31.7 272.3,31.5 276.4,31.3 280.5,31.0 284.6,30.9 288.6,30.7 292.7,30.4 296.8,30.3 300.9,30.1 305.0,30.0 309.0,29.8 313.1,29.7 317.2,29.5 321.3,29.3 325.4,29.5 329.4,29.2 333.5,29.2 337.6,29.2 341.7,29.2 345.8,29.0 349.8,28.8 353.9,28.7 358.0,28.7 362.1,28.7 366.2,28.5 370.2,28.4 374.3,28.3 378.4,28.3 382.5,28.2 386.6,28.3 390.6,28.2 394.7,28.1 398.8,28.1 402.9,28.0 407.0,27.8 411.0,27.8 415.1,27.7 419.2,27.8 423.3,27.9 427.4,27.9 431.4,27.8 435.5,27.8 439.6,28.0 443.7,27.9 447.8,27.8 451.8,27.7 455.9,27.6 460.0,27.6" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><circle cx="133.6" cy="55.5" r="4.5" style="fill:var(--accent)"/><polyline points="52.0,176.7 56.1,158.9 60.2,137.7 64.2,115.7 68.3,98.9 72.4,83.7 76.5,72.1 80.6,63.9 84.6,56.1 88.7,50.7 92.8,46.6 96.9,43.5 101.0,41.2 105.0,39.3 109.1,37.8 113.2,36.2 117.3,35.2 121.4,34.1 125.4,33.2 129.5,32.4 133.6,32.0 137.7,31.4 141.8,31.1 145.8,30.8 149.9,30.4 154.0,30.1 158.1,29.9 162.2,29.6 166.2,29.3 170.3,29.1 174.4,29.0 178.5,28.9 182.6,28.7 186.6,28.6 190.7,28.4 194.8,28.3 198.9,28.2 203.0,28.1 207.0,28.0 211.1,27.9 215.2,27.8 219.3,27.7 223.4,27.7 227.4,27.6 231.5,27.6 235.6,27.5 239.7,27.5 243.8,27.4 247.8,27.4 251.9,27.3 256.0,27.3 260.1,27.2 264.2,27.2 268.2,27.2 272.3,27.1 276.4,27.1 280.5,27.1 284.6,27.1 288.6,27.0 292.7,27.0 296.8,27.0 300.9,27.0 305.0,27.0 309.0,26.9 313.1,26.9 317.2,26.9 321.3,26.9 325.4,26.8 329.4,26.8 333.5,26.8 337.6,26.8 341.7,26.8 345.8,26.8 349.8,26.7 353.9,26.7 358.0,26.7 362.1,26.7 366.2,26.7 370.2,26.7 374.3,26.7 378.4,26.7 382.5,26.6 386.6,26.6 390.6,26.6 394.7,26.6 398.8,26.6 402.9,26.6 407.0,26.6 411.0,26.6 415.1,26.6 419.2,26.6 423.3,26.6 427.4,26.5 431.4,26.5 435.5,26.5 439.6,26.5 443.7,26.5 447.8,26.5 451.8,26.5 455.9,26.5 460.0,26.5" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><circle cx="133.6" cy="32.0" r="4.5" style="fill:var(--ok)"/><line x1="133.6" y1="63.5" x2="133.6" y2="206.0" style="stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 4;fill:none"/><text x="145.6" y="73.0" font-size="15" text-anchor="start" style="fill:var(--accent)">20 篇：抄范文 79.2%</text><text x="145.6" y="95.8" font-size="15" text-anchor="start" style="fill:var(--ok)">20 篇：在线批改 91.6%</text>
</svg>
<figcaption>图 8　横轴是练过的篇数，纵轴是 10 步的题最后做对的概率。蓝线抄老师的范文，绿线自己写、老师逐字打分。线是 200 个学生的平均，浅色带是中间 80% 的学生。</figcaption>
</figure>

练到 20 篇，抄范文的做对 79.2%，在线的做对 91.6%。把两个学生这时的本事拆开看：

| 练完 20 篇 | 抄范文 | 在线批改 |
| --- | --- | --- |
| 见过几次「前面有错」 | 9.7 | 41.6 |
| 每步写对 | 94.3% | 94.4% |
| 错了回头改 | 20.3% | 63.5% |

「每步写对」两边一样，差别全在「回头改」：在线的学生站在错处的次数是四倍多，这个本事就先练出来了。

这是「谁写」的功劳，还是「打分」的功劳？再加一个对照：还是学生自己写，但老师不打分，只在每个位置示范一个字，学生照 $y - q$ 学。20 篇之后做对 92.2%，和在线批改差不多。所以在这个玩具里，起作用的主要是**学生自己写**。

练到 200 篇，抄范文到 94.5%，在线到 94.7%，几乎追平：题目这么简单，5% 的机会攒够了也能学会。真实的回答长得多，走偏的方式数不清，范文覆盖不过来，差距就不容易自己补上。

（这是一个只有两个参数的玩具，用来看清原因；真实模型上的差距，看最后一节的公开数字。）

## 第十步：两个方向的脾气

第七步说，学到最后学生和老师一样。这时两个方向的 KL 都是 0，往哪边算没有区别。方向要紧，是在**学生太小、怎么学都学不像**的时候。

换一个位置来看。要写「3 箱一共多少个」，已经写了「12」，老师有两种都对的写法：

- 乘法：「12 × 3 = 36」，概率 0.48
- 加法：「12 + 12 + 12 = 36」，概率 0.48
- 剩下的 0.04 是把两种混着写：「12 + 3」或者「12 × 12」，都是错的

写法由「12」后面的两个字决定：先选符号，× 还是 +；再选数，3 还是 12。

假设学生很小，写第二个字的时候，记不住第一个字写了什么，只能两个字各写各的。设它写「×」的概率是 $t$，写「3」的概率也是 $t$（图 10 之后会说为什么可以取成一样）。两个字的概率相乘：

$$
\begin{aligned}
\text{乘法（× 配 3）} &= t \times t = t^2 \\
\text{加法（+ 配 12）} &= (1-t)^2 \\
\text{混写（配错）} &= 2\,t\,(1-t)
\end{aligned}
$$

它能调的只有 $t$。看两个学生：

- **甲**，$t = 0.5$，两种写法都照顾：乘法 $0.5^2 = 0.25$，加法 0.25，混写 $2 \times 0.5 \times 0.5 = 0.50$。
- **乙**，$t = 0.9$，认准乘法：乘法 $0.9^2 = 0.81$，加法 $0.1^2 = 0.01$，混写 $2 \times 0.9 \times 0.1 = 0.18$。

<figure class="fig">
<svg viewBox="0 0 480 204" role="img" aria-label="老师、学生甲、学生乙三种写法各自的概率">
<text x="74.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--accent)">老师</text><line x1="4.0" y1="176.0" x2="144.0" y2="176.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="11.0" y="99.2" width="36.0" height="76.8" rx="3" style="fill:var(--accent)"/><text x="29.0" y="93.2" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.48</text><text x="29.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">乘法</text><rect x="57.0" y="169.6" width="36.0" height="6.4" rx="3" style="fill:var(--warn)"/><text x="75.0" y="163.6" font-size="15" text-anchor="middle" style="fill:var(--warn)">0.04</text><text x="75.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">混写</text><rect x="103.0" y="99.2" width="36.0" height="76.8" rx="3" style="fill:var(--accent)"/><text x="121.0" y="93.2" font-size="15" text-anchor="middle" style="fill:var(--accent)">0.48</text><text x="121.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">加法</text><text x="238.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">学生甲</text><line x1="168.0" y1="176.0" x2="308.0" y2="176.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="175.0" y="136.0" width="36.0" height="40.0" rx="3" style="fill:var(--ok)"/><text x="193.0" y="130.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">0.25</text><text x="193.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">乘法</text><rect x="221.0" y="96.0" width="36.0" height="80.0" rx="3" style="fill:var(--warn)"/><text x="239.0" y="90.0" font-size="15" text-anchor="middle" style="fill:var(--warn)">0.50</text><text x="239.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">混写</text><rect x="267.0" y="136.0" width="36.0" height="40.0" rx="3" style="fill:var(--ok)"/><text x="285.0" y="130.0" font-size="15" text-anchor="middle" style="fill:var(--ok)">0.25</text><text x="285.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">加法</text><text x="402.0" y="20.0" font-size="16" text-anchor="middle" font-weight="600" style="fill:var(--ok)">学生乙</text><line x1="332.0" y1="176.0" x2="472.0" y2="176.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><rect x="339.0" y="46.4" width="36.0" height="129.6" rx="3" style="fill:var(--ok)"/><text x="357.0" y="40.4" font-size="15" text-anchor="middle" style="fill:var(--ok)">0.81</text><text x="357.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">乘法</text><rect x="385.0" y="147.2" width="36.0" height="28.8" rx="3" style="fill:var(--warn)"/><text x="403.0" y="141.2" font-size="15" text-anchor="middle" style="fill:var(--warn)">0.18</text><text x="403.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--warn)">混写</text><rect x="431.0" y="174.4" width="36.0" height="1.6" rx="3" style="fill:var(--ok)"/><text x="449.0" y="168.4" font-size="15" text-anchor="middle" style="fill:var(--ok)">0.01</text><text x="449.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">加法</text>
</svg>
<figcaption>图 9　三种写法的概率，中间橙色的「混写」是错的。老师几乎不混写；甲两种都想照顾，一半的时候写混了；乙认准乘法。</figcaption>
</figure>

谁学得更像老师？先按**正向 KL**，用老师的概率加权。甲：

| 写法 | 权重 $p$ | $\ln(p/q)$ | 乘起来 |
| --- | --- | --- | --- |
| 乘法 | $0.48$ | $\ln(0.48/0.25) = 0.652$ | $0.313$ |
| 混写 | $0.04$ | $\ln(0.04/0.50) = -2.526$ | $-0.101$ |
| 加法 | $0.48$ | $\ln(0.48/0.25) = 0.652$ | $0.313$ |

加起来 0.525。乙：

| 写法 | 权重 $p$ | $\ln(p/q)$ | 乘起来 |
| --- | --- | --- | --- |
| 乘法 | $0.48$ | $\ln(0.48/0.81) = -0.523$ | $-0.251$ |
| 混写 | $0.04$ | $\ln(0.04/0.18) = -1.504$ | $-0.060$ |
| 加法 | $0.48$ | $\ln(0.48/0.01) = 3.871$ | $1.858$ |

加起来 1.547。正向 KL 判**甲**更像。乙的问题全在加法那一行：老师有 0.48 的时候写加法，乙几乎不写，这一项就罚了 1.858。

再按**反向 KL**，用学生的概率加权。甲：

| 写法 | 权重 $q$ | $\ln(q/p)$ | 乘起来 |
| --- | --- | --- | --- |
| 乘法 | $0.25$ | $\ln(0.25/0.48) = -0.652$ | $-0.163$ |
| 混写 | $0.50$ | $\ln(0.50/0.04) = 2.526$ | $1.263$ |
| 加法 | $0.25$ | $\ln(0.25/0.48) = -0.652$ | $-0.163$ |

加起来 0.937。乙：

| 写法 | 权重 $q$ | $\ln(q/p)$ | 乘起来 |
| --- | --- | --- | --- |
| 乘法 | $0.81$ | $\ln(0.81/0.48) = 0.523$ | $0.424$ |
| 混写 | $0.18$ | $\ln(0.18/0.04) = 1.504$ | $0.271$ |
| 加法 | $0.01$ | $\ln(0.01/0.48) = -3.871$ | $-0.039$ |

加起来 0.656。反向 KL 判**乙**更像。甲的问题全在混写那一行：它一半的时候在混写，老师几乎不这么写，这一项就罚了 1.263。乙漏掉了加法，却不怎么受罚，因为它自己不写加法，那一行的权重只有 0.01。

两个方向各怕一件事：

- **正向 KL 怕漏掉。** 老师常写的，学生不能不写。
- **反向 KL 怕写出老师不写的。** 学生写了的，老师得认。

把 $t$ 从 0 到 1 都试一遍：

<figure class="fig">
<svg viewBox="0 0 480 242" role="img" aria-label="两个方向的 KL 随学生的写法变化，正向最低在中间，反向最低在两头">
<line x1="44.0" y1="214.0" x2="462.0" y2="214.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="34.0" x2="44.0" y2="214.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="36.0" y="219.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0</text><text x="36.0" y="137.2" font-size="14" text-anchor="end" style="fill:var(--muted)">1</text><text x="36.0" y="55.4" font-size="14" text-anchor="end" style="fill:var(--muted)">2</text><polyline points="64.9,35.2 67.0,42.5 69.1,49.2 71.2,55.3 73.3,60.9 75.3,66.1 77.4,71.0 79.5,75.5 81.6,79.7 83.7,83.7 85.8,87.4 87.9,91.0 90.0,94.3 92.1,97.5 94.2,100.5 96.2,103.4 98.3,106.1 100.4,108.7 102.5,111.2 104.6,113.6 106.7,115.9 108.8,118.1 110.9,120.2 113.0,122.3 115.1,124.2 117.1,126.1 119.2,127.9 121.3,129.7 123.4,131.3 125.5,133.0 127.6,134.5 129.7,136.0 131.8,137.5 133.9,138.9 136.0,140.2 138.1,141.6 140.1,142.8 142.2,144.0 144.3,145.2 146.4,146.4 148.5,147.5 150.6,148.6 152.7,149.6 154.8,150.6 156.9,151.6 158.9,152.5 161.0,153.4 163.1,154.3 165.2,155.2 167.3,156.0 169.4,156.8 171.5,157.5 173.6,158.3 175.7,159.0 177.8,159.7 179.8,160.3 181.9,161.0 184.0,161.6 186.1,162.2 188.2,162.8 190.3,163.3 192.4,163.8 194.5,164.3 196.6,164.8 198.7,165.3 200.8,165.7 202.8,166.2 204.9,166.6 207.0,167.0 209.1,167.3 211.2,167.7 213.3,168.0 215.4,168.3 217.5,168.6 219.6,168.9 221.7,169.2 223.7,169.4 225.8,169.6 227.9,169.8 230.0,170.0 232.1,170.2 234.2,170.4 236.3,170.5 238.4,170.6 240.5,170.7 242.5,170.8 244.6,170.9 246.7,171.0 248.8,171.0 250.9,171.0 253.0,171.0 255.1,171.0 257.2,171.0 259.3,171.0 261.4,170.9 263.5,170.8 265.5,170.7 267.6,170.6 269.7,170.5 271.8,170.4 273.9,170.2 276.0,170.0 278.1,169.8 280.2,169.6 282.3,169.4 284.4,169.2 286.4,168.9 288.5,168.6 290.6,168.3 292.7,168.0 294.8,167.7 296.9,167.3 299.0,167.0 301.1,166.6 303.2,166.2 305.2,165.7 307.3,165.3 309.4,164.8 311.5,164.3 313.6,163.8 315.7,163.3 317.8,162.8 319.9,162.2 322.0,161.6 324.1,161.0 326.2,160.3 328.2,159.7 330.3,159.0 332.4,158.3 334.5,157.5 336.6,156.8 338.7,156.0 340.8,155.2 342.9,154.3 345.0,153.4 347.1,152.5 349.1,151.6 351.2,150.6 353.3,149.6 355.4,148.6 357.5,147.5 359.6,146.4 361.7,145.2 363.8,144.0 365.9,142.8 367.9,141.6 370.0,140.2 372.1,138.9 374.2,137.5 376.3,136.0 378.4,134.5 380.5,133.0 382.6,131.3 384.7,129.7 386.8,127.9 388.8,126.1 390.9,124.2 393.0,122.3 395.1,120.2 397.2,118.1 399.3,115.9 401.4,113.6 403.5,111.2 405.6,108.7 407.7,106.1 409.8,103.4 411.8,100.5 413.9,97.5 416.0,94.3 418.1,91.0 420.2,87.4 422.3,83.7 424.4,79.7 426.5,75.5 428.6,71.0 430.7,66.1 432.7,60.9 434.8,55.3 436.9,49.2 439.0,42.5 441.1,35.2" style="stroke:var(--accent);stroke-width:2.8;fill:none"/><polyline points="46.1,156.5 48.2,158.0 50.3,159.0 52.4,159.8 54.5,160.4 56.5,160.9 58.6,161.2 60.7,161.5 62.8,161.6 64.9,161.7 67.0,161.8 69.1,161.8 71.2,161.7 73.3,161.6 75.3,161.5 77.4,161.3 79.5,161.1 81.6,160.9 83.7,160.6 85.8,160.3 87.9,160.0 90.0,159.7 92.1,159.4 94.2,159.1 96.2,158.7 98.3,158.4 100.4,158.0 102.5,157.6 104.6,157.2 106.7,156.8 108.8,156.4 110.9,156.0 113.0,155.6 115.1,155.2 117.1,154.7 119.2,154.3 121.3,153.9 123.4,153.5 125.5,153.1 127.6,152.6 129.7,152.2 131.8,151.8 133.9,151.4 136.0,150.9 138.1,150.5 140.1,150.1 142.2,149.7 144.3,149.3 146.4,148.9 148.5,148.5 150.6,148.1 152.7,147.7 154.8,147.3 156.9,146.9 158.9,146.5 161.0,146.1 163.1,145.8 165.2,145.4 167.3,145.0 169.4,144.7 171.5,144.4 173.6,144.0 175.7,143.7 177.8,143.4 179.8,143.0 181.9,142.7 184.0,142.4 186.1,142.1 188.2,141.9 190.3,141.6 192.4,141.3 194.5,141.1 196.6,140.8 198.7,140.6 200.8,140.3 202.8,140.1 204.9,139.9 207.0,139.7 209.1,139.5 211.2,139.3 213.3,139.1 215.4,138.9 217.5,138.7 219.6,138.6 221.7,138.4 223.7,138.3 225.8,138.2 227.9,138.1 230.0,137.9 232.1,137.8 234.2,137.8 236.3,137.7 238.4,137.6 240.5,137.5 242.5,137.5 244.6,137.4 246.7,137.4 248.8,137.4 250.9,137.4 253.0,137.4 255.1,137.4 257.2,137.4 259.3,137.4 261.4,137.4 263.5,137.5 265.5,137.5 267.6,137.6 269.7,137.7 271.8,137.8 273.9,137.8 276.0,137.9 278.1,138.1 280.2,138.2 282.3,138.3 284.4,138.4 286.4,138.6 288.5,138.7 290.6,138.9 292.7,139.1 294.8,139.3 296.9,139.5 299.0,139.7 301.1,139.9 303.2,140.1 305.2,140.3 307.3,140.6 309.4,140.8 311.5,141.1 313.6,141.3 315.7,141.6 317.8,141.9 319.9,142.1 322.0,142.4 324.1,142.7 326.2,143.0 328.2,143.4 330.3,143.7 332.4,144.0 334.5,144.4 336.6,144.7 338.7,145.0 340.8,145.4 342.9,145.8 345.0,146.1 347.1,146.5 349.1,146.9 351.2,147.3 353.3,147.7 355.4,148.1 357.5,148.5 359.6,148.9 361.7,149.3 363.8,149.7 365.9,150.1 367.9,150.5 370.0,150.9 372.1,151.4 374.2,151.8 376.3,152.2 378.4,152.6 380.5,153.1 382.6,153.5 384.7,153.9 386.8,154.3 388.8,154.7 390.9,155.2 393.0,155.6 395.1,156.0 397.2,156.4 399.3,156.8 401.4,157.2 403.5,157.6 405.6,158.0 407.7,158.4 409.8,158.7 411.8,159.1 413.9,159.4 416.0,159.7 418.1,160.0 420.2,160.3 422.3,160.6 424.4,160.9 426.5,161.1 428.6,161.3 430.7,161.5 432.7,161.6 434.8,161.7 436.9,161.8 439.0,161.8 441.1,161.7 443.2,161.6 445.3,161.5 447.4,161.2 449.5,160.9 451.6,160.4 453.6,159.8 455.7,159.0 457.8,158.0 459.9,156.5" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><circle cx="253.0" cy="171.0" r="6" style="fill:var(--accent)"/><circle cx="438.6" cy="161.8" r="6" style="fill:var(--ok)"/><circle cx="67.4" cy="161.8" r="6" style="fill:var(--ok)"/><text x="253.0" y="195.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">最低 0.525</text><text x="442.6" y="185.8" font-size="14" text-anchor="end" style="fill:var(--ok)">最低 0.638</text><text x="63.4" y="185.8" font-size="14" text-anchor="start" style="fill:var(--ok)">最低 0.638</text><text x="253.0" y="102.7" font-size="15" text-anchor="middle" style="fill:var(--accent)"><tspan>正向 KL(</tspan><tspan font-style="italic">p</tspan><tspan> ‖ </tspan><tspan font-style="italic">q</tspan><tspan>)</tspan></text><text x="253.0" y="129.7" font-size="15" text-anchor="middle" style="fill:var(--ok)"><tspan>反向 KL(</tspan><tspan font-style="italic">q</tspan><tspan> ‖ </tspan><tspan font-style="italic">p</tspan><tspan>)</tspan></text><text x="44.0" y="234.0" font-size="14" text-anchor="start" style="fill:var(--muted)">全写加法</text><text x="253.0" y="234.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">各一半（甲）</text><text x="462.0" y="234.0" font-size="14" text-anchor="end" style="fill:var(--muted)">全写乘法</text><text x="357.5" y="234.0" font-size="14" text-anchor="middle" style="fill:var(--muted)"><tspan font-style="italic">t</tspan><tspan> →</tspan></text>
</svg>
<figcaption>图 10　横轴是 <i>t</i>，学生按乘法写的倾向。蓝线（正向）的最低点在正中间；绿线（反向）的最低点在两头，中间反而是一个坎。</figcaption>
</figure>

正向 KL 的最低点在 $t = 0.5$，正好是甲：什么都会一点，一半的时候写混。反向 KL 的最低点在两头，$t = 0.944$ 或者对称的另一边：89.1% 写乘法，只有 10.6% 写混。书上把前者叫 mode-covering（每个峰都盖住），后者叫 mode-seeking（找一个峰站上去）。

（$t$ 为什么可以取成一样：老师的两种混写概率相等，把「写 ×」和「写 3」的概率分开调，两个方向的最低点也都落在两者相等的地方，这一点另外算过。）

所以，要的是答案对、一种写法就够的时候，反向的脾气更合适；要的是花样多的时候，它会丢掉一些写法。但有两点别说过头。第一，前提是学生装不下，学生够大时两个方向的终点相同。Wu 等人（2024）专门研究过大模型的蒸馏，认为训得足够久，两个方向会走到一处，差别在于先学哪一部分。第二，**「谁来写」和「往哪边算」是两个可以分开选的开关**：学生自己写、老师给出整张概率表时，用哪个方向都算得出来。Google 的 GKD 论文把几种组合都试过，哪个方向最好，要看任务。

<details class="pause"><summary>停一下：如果学生够大，写第二个字时记得住第一个字写了什么，两个方向的 KL 最低各是多少？</summary>

都是 0。记得住第一个字，写了「×」就接「3」，写了「+」就接「12」，三种写法想给多少就给多少，直接给成老师的 0.48、0.04、0.48。$q$ 和 $p$ 完全相同，每一行都是 $\ln 1 = 0$，两个方向都是 0，学生也不再需要取舍。

</details>

## 第十一步：老师不必更大，一科请一位

到这里，老师一直是一个更强的模型。可是得分只要求老师在这个位置上**更可靠**，没有要求它更大。于是有了另一种用法：把几个各有专长的模型合成一个。

### 为什么不直接一科一科地练

后训练要教的东西很多：数学、写代码、用工具。最直接的办法是练完一科再练一科，麻烦是练后一科会把前一科带偏。MiMo-V2-Flash 的报告把它叫作跷跷板。

用一个小例子看它怎么发生。两类题，好的开头不一样：数学题该先写步骤，代码题该直接写代码。为了简单，开头选对了，就算这道题做对。学生只有两个数：$b$ 是总的习惯，$u$ 是代码题专用的修正。「先写步骤」的分数，数学题是 $b$，代码题是 $b + u$，再过 sigmoid 变成概率（只有两个选择时的 softmax）。起点 $b = u = 0$，两类题都是五五开。每一步照第八步的第二种办法，看整张概率表、用平均票去推，学习率取 1。

**先练 50 步数学。** 老师是一个数学很强的模型，数学题上 0.95 的概率先写步骤。$b$ 涨到 2.888，数学题做对 94.7%。可是代码题的分数也是 $b + u = 2.888$，它跟着变成了先写步骤，做对率掉到 5.3%。

**再练 50 步代码。** 换一位代码老师，代码题上只有 0.05 的概率先写步骤。$b + u$ 要从 2.888 降到 −2.939，一共降 5.827。代码题的分数是两个数之和，推哪一个效果都一样，所以每一步 $b$ 和 $u$ 挪得一样多，各分担一半，都是 2.914。于是 $b$ 从 2.888 被拖回 0 附近（−0.026），数学题的做对率也跟着回到 49.4%，等于没练。

### 各练各的，再合起来

在线蒸馏的办法是：从同一个底子出发，复制几份，每份用强化学习专练一科，练出几位专科老师。它们和学生一样大。然后让学生把各科的题混着做，**题目是哪一科，就请哪一科的老师打分**：

<figure class="fig">
<svg viewBox="0 0 480 230" role="img" aria-label="数学题由数学老师打分，代码题由代码老师打分，改的是同一个学生">
<rect x="8.0" y="40.0" width="86.0" height="40.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="51.0" y="65.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">数学题</text><rect x="8.0" y="132.0" width="86.0" height="40.0" rx="8" style="fill:none;stroke:var(--muted);stroke-width:1.8"/><text x="51.0" y="157.5" font-size="15" text-anchor="middle" style="fill:var(--muted)">代码题</text><line x1="98.0" y1="64.0" x2="139.3" y2="91.6" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M146.0 96.0 L136.1 94.3 L140.7 87.5 z" style="fill:var(--muted)"/><line x1="98.0" y1="148.0" x2="139.2" y2="122.2" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M146.0 118.0 L140.4 126.3 L136.1 119.4 z" style="fill:var(--muted)"/><rect x="150.0" y="86.0" width="104.0" height="42.0" rx="8" style="fill:none;stroke:var(--ok);stroke-width:1.8"/><text x="202.0" y="112.5" font-size="15" text-anchor="middle" style="fill:var(--ok)">学生写</text><line x1="258.0" y1="98.0" x2="299.3" y2="70.4" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M306.0 66.0 L300.7 74.5 L296.1 67.7 z" style="fill:var(--muted)"/><line x1="258.0" y1="116.0" x2="299.3" y2="143.6" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M306.0 148.0 L296.1 146.3 L300.7 139.5 z" style="fill:var(--muted)"/><rect x="310.0" y="40.0" width="162.0" height="40.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="391.0" y="65.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">数学老师打分</text><rect x="310.0" y="132.0" width="162.0" height="40.0" rx="8" style="fill:none;stroke:var(--accent);stroke-width:1.8"/><text x="391.0" y="157.5" font-size="15" text-anchor="middle" style="fill:var(--accent)">代码老师打分</text><line x1="391.0" y1="36.0" x2="391.0" y2="12.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><line x1="391.0" y1="12.0" x2="202.0" y2="12.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><line x1="202.0" y1="12.0" x2="202.0" y2="73.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M202.0 81.0 L197.9 71.9 L206.1 71.9 z" style="fill:var(--muted)"/><line x1="391.0" y1="176.0" x2="391.0" y2="200.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><line x1="391.0" y1="200.0" x2="202.0" y2="200.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><line x1="202.0" y1="200.0" x2="202.0" y2="141.0" style="stroke:var(--muted);stroke-width:2.2;fill:none"/><path d="M202.0 133.0 L206.1 142.1 L197.9 142.1 z" style="fill:var(--muted)"/><text x="296.0" y="220.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">按得分改同一个学生</text>
</svg>
<figcaption>图 11　题目是哪一科，就请哪一科的老师打分。改的始终是中间那一个学生。</figcaption>
</figure>

还是刚才那两个数，总步数也还是 100，只是每一步两科各练半份：

<figure class="fig">
<svg viewBox="0 0 480 240" role="img" aria-label="先后练两科时数学掉回一半，混着练时两科一起涨">
<text x="44.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">先后练</text><line x1="44.0" y1="184.0" x2="222.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="44.0" y1="44.0" x2="44.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="39.0" y="49.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><text x="39.0" y="119.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><text x="39.0" y="189.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><line x1="133.0" y1="44.0" x2="133.0" y2="184.0" style="stroke:var(--line);stroke-width:1.4;stroke-dasharray:3 4;fill:none"/><text x="88.5" y="203.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">练数学</text><text x="177.5" y="203.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">练代码</text><polyline points="44.0,114.0 45.8,89.3 47.6,75.9 49.3,69.1 51.1,65.0 52.9,62.4 54.7,60.6 56.5,59.2 58.2,58.1 60.0,57.3 61.8,56.6 63.6,56.0 65.4,55.5 67.1,55.1 68.9,54.7 70.7,54.4 72.5,54.1 74.3,53.9 76.0,53.7 77.8,53.5 79.6,53.3 81.4,53.1 83.2,53.0 84.9,52.9 86.7,52.7 88.5,52.6 90.3,52.5 92.1,52.4 93.8,52.3 95.6,52.3 97.4,52.2 99.2,52.1 101.0,52.1 102.7,52.0 104.5,51.9 106.3,51.9 108.1,51.8 109.9,51.8 111.6,51.7 113.4,51.7 115.2,51.7 117.0,51.6 118.8,51.6 120.5,51.6 122.3,51.5 124.1,51.5 125.9,51.5 127.7,51.5 129.4,51.4 131.2,51.4 133.0,51.4 134.8,53.7 136.6,58.4 138.3,69.9 140.1,89.6 141.9,97.1 143.7,101.0 145.5,103.6 147.2,105.5 149.0,106.9 150.8,108.1 152.6,109.0 154.4,109.8 156.1,110.4 157.9,111.0 159.7,111.4 161.5,111.8 163.3,112.2 165.0,112.5 166.8,112.8 168.6,113.0 170.4,113.2 172.2,113.4 173.9,113.6 175.7,113.7 177.5,113.8 179.3,114.0 181.1,114.1 182.8,114.2 184.6,114.2 186.4,114.3 188.2,114.4 190.0,114.4 191.7,114.5 193.5,114.5 195.3,114.6 197.1,114.6 198.9,114.7 200.6,114.7 202.4,114.7 204.2,114.7 206.0,114.8 207.8,114.8 209.5,114.8 211.3,114.8 213.1,114.8 214.9,114.9 216.7,114.9 218.4,114.9 220.2,114.9 222.0,114.9" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><polyline points="44.0,114.0 45.8,138.7 47.6,152.1 49.3,158.9 51.1,163.0 52.9,165.6 54.7,167.4 56.5,168.8 58.2,169.9 60.0,170.7 61.8,171.4 63.6,172.0 65.4,172.5 67.1,172.9 68.9,173.3 70.7,173.6 72.5,173.9 74.3,174.1 76.0,174.3 77.8,174.5 79.6,174.7 81.4,174.9 83.2,175.0 84.9,175.1 86.7,175.3 88.5,175.4 90.3,175.5 92.1,175.6 93.8,175.7 95.6,175.7 97.4,175.8 99.2,175.9 101.0,175.9 102.7,176.0 104.5,176.1 106.3,176.1 108.1,176.2 109.9,176.2 111.6,176.3 113.4,176.3 115.2,176.3 117.0,176.4 118.8,176.4 120.5,176.4 122.3,176.5 124.1,176.5 125.9,176.5 127.7,176.5 129.4,176.6 131.2,176.6 133.0,176.6 134.8,171.3 136.6,157.2 138.3,116.8 140.1,71.0 141.9,62.2 143.7,58.8 145.5,56.9 147.2,55.7 149.0,54.8 150.8,54.2 152.6,53.7 154.4,53.3 156.1,53.0 157.9,52.7 159.7,52.5 161.5,52.3 163.3,52.1 165.0,52.0 166.8,51.9 168.6,51.8 170.4,51.7 172.2,51.6 173.9,51.6 175.7,51.5 177.5,51.5 179.3,51.4 181.1,51.4 182.8,51.3 184.6,51.3 186.4,51.3 188.2,51.2 190.0,51.2 191.7,51.2 193.5,51.2 195.3,51.2 197.1,51.1 198.9,51.1 200.6,51.1 202.4,51.1 204.2,51.1 206.0,51.1 207.8,51.1 209.5,51.1 211.3,51.1 213.1,51.1 214.9,51.1 216.7,51.0 218.4,51.0 220.2,51.0 222.0,51.0" style="stroke:var(--ok);stroke-width:2.4;stroke-dasharray:6 4;fill:none"/><text x="161.5" y="130.8" font-size="14" text-anchor="start" style="fill:var(--ok)">数学 49%</text><text x="68.9" y="163.0" font-size="14" text-anchor="start" style="fill:var(--ok)">代码 5%</text><text x="294.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">混着练，各找各的老师</text><line x1="294.0" y1="184.0" x2="472.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><line x1="294.0" y1="44.0" x2="294.0" y2="184.0" style="stroke:var(--line);stroke-width:1.5;fill:none"/><text x="289.0" y="49.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100%</text><text x="289.0" y="119.0" font-size="13" text-anchor="end" style="fill:var(--muted)">50%</text><text x="289.0" y="189.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><text x="472.0" y="203.0" font-size="13" text-anchor="end" style="fill:var(--muted)">100 步</text><polyline points="294.0,114.0 295.8,115.1 297.6,114.7 299.3,112.4 301.1,108.7 302.9,104.5 304.7,100.2 306.5,96.1 308.2,92.4 310.0,89.1 311.8,86.2 313.6,83.6 315.4,81.4 317.1,79.4 318.9,77.6 320.7,76.0 322.5,74.5 324.3,73.3 326.0,72.1 327.8,71.0 329.6,70.1 331.4,69.2 333.2,68.4 334.9,67.6 336.7,67.0 338.5,66.3 340.3,65.7 342.1,65.2 343.8,64.7 345.6,64.2 347.4,63.7 349.2,63.3 351.0,62.9 352.7,62.5 354.5,62.2 356.3,61.8 358.1,61.5 359.9,61.2 361.6,60.9 363.4,60.6 365.2,60.4 367.0,60.1 368.8,59.9 370.5,59.6 372.3,59.4 374.1,59.2 375.9,59.0 377.7,58.8 379.4,58.6 381.2,58.5 383.0,58.3 384.8,58.1 386.6,58.0 388.3,57.8 390.1,57.7 391.9,57.5 393.7,57.4 395.5,57.3 397.2,57.1 399.0,57.0 400.8,56.9 402.6,56.8 404.4,56.7 406.1,56.5 407.9,56.4 409.7,56.3 411.5,56.2 413.3,56.1 415.0,56.0 416.8,56.0 418.6,55.9 420.4,55.8 422.2,55.7 423.9,55.6 425.7,55.5 427.5,55.5 429.3,55.4 431.1,55.3 432.8,55.2 434.6,55.2 436.4,55.1 438.2,55.0 440.0,55.0 441.7,54.9 443.5,54.8 445.3,54.8 447.1,54.7 448.9,54.7 450.6,54.6 452.4,54.5 454.2,54.5 456.0,54.4 457.8,54.4 459.5,54.3 461.3,54.3 463.1,54.2 464.9,54.2 466.7,54.1 468.4,54.1 470.2,54.0 472.0,54.0" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><polyline points="294.0,114.0 295.8,99.1 297.6,88.0 299.3,81.2 301.1,77.1 302.9,74.6 304.7,72.9 306.5,71.5 308.2,70.3 310.0,69.3 311.8,68.4 313.6,67.5 315.4,66.7 317.1,65.9 318.9,65.3 320.7,64.6 322.5,64.0 324.3,63.5 326.0,62.9 327.8,62.4 329.6,62.0 331.4,61.6 333.2,61.2 334.9,60.8 336.7,60.5 338.5,60.1 340.3,59.8 342.1,59.5 343.8,59.2 345.6,59.0 347.4,58.7 349.2,58.5 351.0,58.3 352.7,58.1 354.5,57.9 356.3,57.7 358.1,57.5 359.9,57.3 361.6,57.1 363.4,57.0 365.2,56.8 367.0,56.7 368.8,56.5 370.5,56.4 372.3,56.3 374.1,56.1 375.9,56.0 377.7,55.9 379.4,55.8 381.2,55.7 383.0,55.6 384.8,55.5 386.6,55.4 388.3,55.3 390.1,55.2 391.9,55.1 393.7,55.0 395.5,54.9 397.2,54.9 399.0,54.8 400.8,54.7 402.6,54.6 404.4,54.6 406.1,54.5 407.9,54.4 409.7,54.4 411.5,54.3 413.3,54.2 415.0,54.2 416.8,54.1 418.6,54.1 420.4,54.0 422.2,54.0 423.9,53.9 425.7,53.9 427.5,53.8 429.3,53.8 431.1,53.7 432.8,53.7 434.6,53.6 436.4,53.6 438.2,53.5 440.0,53.5 441.7,53.5 443.5,53.4 445.3,53.4 447.1,53.3 448.9,53.3 450.6,53.3 452.4,53.2 454.2,53.2 456.0,53.2 457.8,53.1 459.5,53.1 461.3,53.1 463.1,53.0 464.9,53.0 466.7,53.0 468.4,52.9 470.2,52.9 472.0,52.9" style="stroke:var(--ok);stroke-width:2.4;stroke-dasharray:6 4;fill:none"/><text x="365.2" y="97.2" font-size="14" text-anchor="start" style="fill:var(--ok)">数学 93%</text><text x="365.2" y="118.2" font-size="14" text-anchor="start" style="fill:var(--ok)">代码 94%</text><line x1="150.0" y1="226.0" x2="180.0" y2="226.0" style="stroke:var(--ok);stroke-width:2.8;fill:none"/><text x="186.0" y="231.0" font-size="14" text-anchor="start" style="fill:var(--ok)">数学题</text><line x1="250.0" y1="226.0" x2="280.0" y2="226.0" style="stroke:var(--ok);stroke-width:2.4;stroke-dasharray:6 4;fill:none"/><text x="286.0" y="231.0" font-size="14" text-anchor="start" style="fill:var(--ok)">代码题</text>
</svg>
<figcaption>图 12　纵轴是做对率，实线是数学题，虚线是代码题。左边先练 50 步数学、再练 50 步代码，数学掉回一半；右边两科混在一起练，各由自己的老师打分。</figcaption>
</figure>

$b$ 停在 2.56，$u$ 停在 −5.26，两个数各管各的，数学 92.9%，代码 93.7%。因为两科一直同时在场，哪一科刚被带偏，它自己的老师马上就会扣分。

已经先后练完了怎么办？GLM-5 的做法是最后补一轮：把前面每个阶段结束时存下来的模型请回来当老师，专门找回忘掉的本事。实验 06 的第三档就是这个，数学从 49.4% 又回到 90.9%，代码还有 92.4%。

真实的结果可以看 MiMo-V2-Flash 的报告：

<figure class="fig">
<svg viewBox="0 0 480 286" role="img" aria-label="MiMo-V2-Flash 多老师在线蒸馏前后四项分数">
<rect x="150.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--line)"/><text x="169.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--muted)">合并前</text><rect x="232.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="251.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--accent)">最强的老师</text><rect x="342.0" y="8.0" width="14.0" height="14.0" rx="3" style="fill:var(--ok)"/><text x="361.0" y="20.0" font-size="14" text-anchor="start" style="fill:var(--ok)">合并后</text><text x="142.0" y="69.0" font-size="15" text-anchor="end" style="fill:var(--fg)">AIME 2025</text><rect x="150.0" y="38.0" width="241.1" height="14.0" rx="3" style="fill:var(--line)"/><text x="397.1" y="50.0" font-size="14" text-anchor="start" style="fill:var(--muted)">89.3</text><rect x="150.0" y="55.0" width="253.5" height="14.0" rx="3" style="fill:var(--accent)"/><text x="409.5" y="67.0" font-size="14" text-anchor="start" style="fill:var(--accent)">93.9</text><rect x="150.0" y="72.0" width="254.1" height="14.0" rx="3" style="fill:var(--ok)"/><text x="410.1" y="84.0" font-size="14" text-anchor="start" style="fill:var(--ok)">94.1</text><text x="142.0" y="131.0" font-size="15" text-anchor="end" style="fill:var(--fg)">LiveCodeBench</text><rect x="150.0" y="100.0" width="209.2" height="14.0" rx="3" style="fill:var(--line)"/><text x="365.2" y="112.0" font-size="14" text-anchor="start" style="fill:var(--muted)">77.5</text><rect x="150.0" y="117.0" width="223.0" height="14.0" rx="3" style="fill:var(--accent)"/><text x="379.0" y="129.0" font-size="14" text-anchor="start" style="fill:var(--accent)">82.6</text><rect x="150.0" y="134.0" width="224.6" height="14.0" rx="3" style="fill:var(--ok)"/><text x="380.6" y="146.0" font-size="14" text-anchor="start" style="fill:var(--ok)">83.2</text><text x="142.0" y="193.0" font-size="15" text-anchor="end" style="fill:var(--fg)">SWE-Bench Verified</text><rect x="150.0" y="162.0" width="183.1" height="14.0" rx="3" style="fill:var(--line)"/><text x="339.1" y="174.0" font-size="14" text-anchor="start" style="fill:var(--muted)">67.8</text><rect x="150.0" y="179.0" width="200.3" height="14.0" rx="3" style="fill:var(--accent)"/><text x="356.3" y="191.0" font-size="14" text-anchor="start" style="fill:var(--accent)">74.2</text><rect x="150.0" y="196.0" width="198.2" height="14.0" rx="3" style="fill:var(--ok)"/><text x="354.2" y="208.0" font-size="14" text-anchor="start" style="fill:var(--ok)">73.4</text><text x="142.0" y="255.0" font-size="15" text-anchor="end" style="fill:var(--fg)">BrowseComp</text><rect x="150.0" y="224.0" width="114.8" height="14.0" rx="3" style="fill:var(--line)"/><text x="270.8" y="236.0" font-size="14" text-anchor="start" style="fill:var(--muted)">42.5</text><rect x="150.0" y="241.0" width="139.6" height="14.0" rx="3" style="fill:var(--accent)"/><text x="295.6" y="253.0" font-size="14" text-anchor="start" style="fill:var(--accent)">51.7</text><rect x="150.0" y="258.0" width="122.6" height="14.0" rx="3" style="fill:var(--ok)"/><text x="278.6" y="270.0" font-size="14" text-anchor="start" style="fill:var(--ok)">45.4</text>
</svg>
<figcaption>图 13　MiMo-V2-Flash 技术报告表 7 里的四项分数。蓝条是这一项上最强的那位老师，绿条是合并之后的学生。</figcaption>
</figure>

数学和写代码（前三项），合并后的学生追到了最强那位老师附近，有的还略高一点。要说明的是，它默认还会把「答案对不对」的奖励一起加进得分里，所以高出来的部分不能全算在蒸馏头上。最后一项 BrowseComp（上网查资料）只学到一部分，离老师还有 6.3 分。

<details class="pause"><summary>停一下：请数学老师给所有题打分，代码题也归它，会怎样？</summary>

数学老师没练过代码，代码题上它也有 0.90 的概率先写步骤。学生会老老实实学到这一点：数学题没问题，代码题的做对率只有 9.1% 左右（这位老师自己做代码题，也只有 10%）。学生学的是老师的行为，老师在哪一科不行，学生就在哪一科不行，所以要按科目换人。

</details>

## 第十二步：要付什么代价，什么时候用不了

**要拿得到老师的概率，而且是给「别人写的字」的概率。** 自己部署的开源模型没有问题。闭源模型的 API 通常不行：以 OpenAI 的 Chat Completions 为例，只返回它自己写出来的 token 的概率，外加每个位置最多 20 个候选（2026-12-28 核对官方文档），没法请它给学生写的一篇逐字打分。上一讲的序列级蒸馏只要文字，没有这个限制。

**两边的分词器最好一样。** 学生写的是一串 token 编号，老师要在同一串编号上给概率。切法不同，「这个位置的下一个字」就对不上，得先按文字把两边对齐，再合并概率。已经有工具这么做（比如 Hugging Face TRL 的 GOLD，还标着实验性），但麻烦得多，对齐也会带来误差。上一讲的 token 级蒸馏也有同样的麻烦。请同一个底子练出来的专科老师，自然没有这个问题。

**学生得先写得出来。** 分是打在学生写出来的字上的，它从来不写的东西，就没有机会加分。所以在线蒸馏一般不从零开始：Qwen3 的小模型是先做一轮离线蒸馏打底，再做在线。

**学不到比老师更好。** 得分全是 0 的地方就是和老师一样的地方。想超过老师，得另外加上对错的奖励，回到强化学习。

**老师要一直在场。** 离线蒸馏的范文写一次，可以反复用；这里学生每改一次，写出来的东西都不同，老师每一篇都得重新读。

<details class="pause"><summary>停一下：有一种很好的写法，学生现在写它的概率只有 0.001。让它自己写 100 篇、只按写出来的字打分，这种写法平均会被加几次分？该怎么办？</summary>

$100 \times 0.001 = 0.1$ 次，也就是十轮里大概只碰到一次。就算碰到时得分很高，也要等很久。看整个词表会好一些：老师在那个位置给它的高概率，学生不用写出来也看得见；可是这要求学生先走到那个位置。

更直接的办法是先抄几篇范文，把这种写法的概率抬到「偶尔写得出来」，再换成自己写。先离线、后在线，两种蒸馏各管一段。

</details>

## 真实报告里，它放在哪一段

先看效果。Qwen3 的报告做过一次对照：同一个 8B 模型，先离线蒸馏打底，再分两路，一路做强化学习，一路做在线蒸馏，都只练数学和代码题。

| 做法 | AIME 2024 | 额外的 GPU 小时 |
| --- | --- | --- |
| 打底（离线蒸馏） | 55.0 | — |
| 再加强化学习 | 67.6 | 17,920 |
| 再加在线蒸馏 | **74.4** | 1,800 |

在线蒸馏分数更高，用的 GPU 小时约是强化学习的十分之一（$17920 / 1800 \approx 10.0$）。第五步说过原因：每个字都有分，一篇里能学到的东西多得多。但别忘了前提，这里有一位现成的、更强的老师。上一讲里 DeepSeek-R1 的对照，比的是蒸馏和从零做强化学习；这一次两边都已经蒸馏过，比的是接下来走哪条路更省。

再看它在流水线里的位置：

- **Qwen3**（2025 年 5 月）：用在小模型上。老师是 Qwen3-32B 或 235B-A22B，先离线，后在线。
- **MiMo-V2-Flash**（2026 年 1 月）：三段。SFT 打底；各科分头练出专科老师；最后多位老师在线蒸馏成一个。
- **GLM-5**（2026 年 2 月）：推理、Agent、通用三轮强化学习先后做，最后用在线蒸馏把前面各阶段的本事找回来。因为得分直接来自老师，不需要和同组的回答比，GRPO 里每道题的回答数从 32 个减到了 1 个。
- **DeepSeek-V4**（2026 年 4 月）：上一代流水线里「各种题混在一起做强化学习」的那一段，整个换成了在线蒸馏，十多位老师，用反向 KL，看整个词表。
- **Kimi K3**（2026 年 7 月）：三个领域，每个领域三档思考力度，一共九位老师，再合成一个。

后面四家的共同点是：强化学习没有消失，**在线蒸馏放在它后面收尾**。MiMo-V2-Flash、DeepSeek-V4、Kimi K3 先分头练出专科老师，再用它合并成一个；GLM-5 是一轮接一轮地练，最后用它把前面各阶段的本事找回来。

## 实验里讲了什么

1. **两叠卷子**：老师和学生各写 40 份，看橙色的「前面有错」各占多少；拖学生每步写对的概率、回头改的概率和步数，看带错交卷的比例怎么变。
2. **逐字批改**：点开学生写的一篇，看每个字的得分怎么算出来；换一个分叉，看扣分落到哪里；和强化学习整篇一个分对照。
3. **两个方向的 KL**：拖学生的 $t$ 和老师的三种写法，看两条曲线的最低点各落在哪。
4. **真的训一次**：抄范文和在线批改各训 200 个学生，看做对率、见过几次错、回头改的本事；可以换老师给信号的方式。
5. **抽一个字，还是看整个词表**：同一个位置，改每步写几份，看 20 个学生的路线散得多开。
6. **两位老师教一个学生**：先后练、混着练、先后练完再补一轮，看两科做对率的跷跷板。

## 和前后两讲的关系

上一讲的蒸馏讲清了 KL 是什么、软标签和序列级蒸馏怎么做，数据都是老师的。这一讲换成学生自己写，KL 跟着换了方向，训练程序则借用了策略梯度那一讲的投票；RLHF 那一讲的 KL 绳子，在这里变成了目标。下一讲是模型评测：这一讲引用的 AIME、SWE-Bench 分数，一两分的高低算不算数、题目有没有漏进训练数据，要用那一讲的办法去问。

## 延伸阅读

- Rishabh Agarwal et al., *On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes* (2023)，GKD，把「谁写」和「哪种距离」拆成两个可调的选项
- Yuxian Gu et al., *MiniLLM: On-Policy Distillation of Large Language Models* (2023)，主张用反向 KL
- Kevin Lu et al., *On-Policy Distillation* (Thinking Machines Lab, 2025)，做法讲得最清楚的一篇，附真实的逐字打分
- Taiqiang Wu et al., *Rethinking Kullback-Leibler Divergence in Knowledge Distillation for Large Language Models* (2024)，对「两个方向脾气不同」的质疑
- Qwen Team, *Qwen3 Technical Report* (2025)，表 21：同一起点的强化学习与在线蒸馏
- Xiaomi LLM-Core Team, *MiMo-V2-Flash Technical Report* (2026)，第 4 节与表 7
- GLM-5 Team, *GLM-5: from Vibe Coding to Agentic Engineering* (2026)，第 3.5 节：跨阶段在线蒸馏
- DeepSeek-AI, *DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence* (2026)，第 5.1.2 节：多老师、整个词表
- Kimi Team, *Kimi K3: Open Frontier Intelligence* (2026)，第 4.1.3 节：九位老师、截断的得分
