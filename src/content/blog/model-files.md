---
title: "下载一个模型，下载到的是什么：把模型文件夹一个个打开"
description: "前面几讲代入真实模型时，用的都是它公开的配置，这一讲把写着这些数的文件夹打开。先把一个 2 × 4 的小矩阵写成 82 B 的权重文件，逐字节读回来；再打开真的 Qwen3-0.6B：从 config.json 里的几个数推出每个矩阵的形状和文件大小，和真文件对账，对出多存的一份词表；然后看分词器、对话模板、分片、GGUF 和 Q4_K_M 这个名字，以及旧格式为什么不安全。六个可交互实验。"
pubDate: 2026-12-28
tags: ["模型文件", "safetensors", "config.json", "GGUF"]
lab: /labs/model-files/
series: ai-mastery
order: 12.5
---

<!-- 本文由 labs-src/model-files/toy.py 从 article.src.md 生成，图和数字都由脚本算出。改文章请改 article.src.md 再运行脚本。 -->

## 一句话版本

下载一个开源模型，得到的是一个文件夹，里面主要是三类东西。**权重文件**装着前面几讲那些矩阵里的数，占了几乎全部体积。**config.json** 是一张小表，写着向量多长、有几层、几个头，每个矩阵有多大都由它定。**分词器那几个文件**管文字怎么变成编号，一问一答怎么排成一串。

文件夹里没有「会说话的程序」。跑模型的程序是另外装的，它读这三类文件，照着小表把矩阵搭起来，把数填进去，再一个 token 一个 token 往外写。

## 从一个问题开始

前面几讲代入真实模型时，用的都是「公开的配置」：Qwen3-0.6B 的向量有 1024 个数，MLP 中间有 3072 路；Llama-3-70B 有 80 层，8 个 KV 头。这一讲就去看这些数写在哪里，再自己加一遍，和文件大小对账。

分两段走。先拿模型量化那一讲的 2 × 4 小矩阵，亲手写一个最小的权重文件，一共 82 B，每个字节都认得出来。再打开真的：Qwen3-0.6B，注意力和 MLP 两讲都用过它。它放在 Hugging Face 上，那是大家发布模型的网站，一个模型就是一个文件夹。（文中真实文件的内容和大小，都是 2026-12-28 从那里查到的。）

## 第一步：先看有哪些文件，各有多大

<figure class="fig">
<svg viewBox="0 0 480 269" role="img" aria-label="Qwen3-0.6B 文件夹里的 9 个文件和大小">
<text x="6.0" y="24.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">model.safetensors</text><text x="246.0" y="24.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1.503 GB</text><rect x="258.0" y="10.0" width="216.0" height="18.0" rx="4" style="fill:var(--accent);fill-opacity:1"/><text x="270.0" y="24.0" font-size="14" text-anchor="start" style="fill:var(--muted)"></text><text x="6.0" y="53.0" font-size="15" text-anchor="start" style="fill:var(--fg)">tokenizer.json</text><text x="246.0" y="53.0" font-size="15" text-anchor="end" style="fill:var(--muted)">11.42 MB</text><rect x="258.0" y="39.0" width="1.6" height="18.0" rx="0.8206255323853026" style="fill:var(--muted);fill-opacity:1"/><text x="270.0" y="53.0" font-size="14" text-anchor="start" style="fill:var(--muted)">文字怎么切、编成几号</text><text x="6.0" y="82.0" font-size="15" text-anchor="start" style="fill:var(--fg)">vocab.json</text><text x="246.0" y="82.0" font-size="15" text-anchor="end" style="fill:var(--muted)">2.78 MB</text><rect x="258.0" y="68.0" width="0.8" height="18.0" rx="0.19949304767264042" style="fill:var(--muted);fill-opacity:1"/><text x="270.0" y="82.0" font-size="14" text-anchor="start" style="fill:var(--muted)">词表（旧写法）</text><text x="6.0" y="111.0" font-size="15" text-anchor="start" style="fill:var(--fg)">merges.txt</text><text x="246.0" y="111.0" font-size="15" text-anchor="end" style="fill:var(--muted)">1.67 MB</text><rect x="258.0" y="97.0" width="0.8" height="18.0" rx="0.12010914960699723" style="fill:var(--muted);fill-opacity:1"/><text x="270.0" y="111.0" font-size="14" text-anchor="start" style="fill:var(--muted)">合并规则（旧写法）</text><text x="6.0" y="140.0" font-size="15" text-anchor="start" style="fill:var(--muted)">README.md</text><text x="246.0" y="140.0" font-size="15" text-anchor="end" style="fill:var(--muted)">14.0 KB</text><rect x="258.0" y="126.0" width="0.8" height="18.0" rx="0.0010032725809396618" style="fill:var(--muted);fill-opacity:1"/><text x="270.0" y="140.0" font-size="14" text-anchor="start" style="fill:var(--muted)">说明书</text><text x="6.0" y="169.0" font-size="15" text-anchor="start" style="fill:var(--muted)">LICENSE</text><text x="246.0" y="169.0" font-size="15" text-anchor="end" style="fill:var(--muted)">11.3 KB</text><rect x="258.0" y="155.0" width="0.8" height="18.0" rx="0.0008149030351305823" style="fill:var(--muted);fill-opacity:1"/><text x="270.0" y="169.0" font-size="14" text-anchor="start" style="fill:var(--muted)">许可证</text><text x="6.0" y="198.0" font-size="15" text-anchor="start" style="fill:var(--fg)">tokenizer_config.json</text><text x="246.0" y="198.0" font-size="15" text-anchor="end" style="fill:var(--muted)">9.7 KB</text><rect x="258.0" y="184.0" width="0.8" height="18.0" rx="0.0006991656826140199" style="fill:var(--muted);fill-opacity:1"/><text x="270.0" y="198.0" font-size="14" text-anchor="start" style="fill:var(--muted)">特殊 token、对话模板</text><text x="6.0" y="227.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">config.json</text><text x="246.0" y="227.0" font-size="15" text-anchor="end" style="fill:var(--muted)">726 B</text><rect x="258.0" y="213.0" width="0.8" height="18.0" rx="5.215724266109519e-05" style="fill:var(--ok);fill-opacity:1"/><text x="270.0" y="227.0" font-size="14" text-anchor="start" style="fill:var(--muted)">矩阵多大、搭几层</text><text x="6.0" y="256.0" font-size="15" text-anchor="start" style="fill:var(--ok)">generation_config.json</text><text x="246.0" y="256.0" font-size="15" text-anchor="end" style="fill:var(--muted)">239 B</text><rect x="258.0" y="242.0" width="0.8" height="18.0" rx="1.717022175757817e-05" style="fill:var(--ok);fill-opacity:1"/><text x="270.0" y="256.0" font-size="14" text-anchor="start" style="fill:var(--muted)">抽 token 的默认设置</text>
</svg>
<figcaption>图 1　Qwen3-0.6B 的文件夹。条的长度按真实大小画：权重文件一个占了 99.0%，其余 8 个短得看不出来。</figcaption>
</figure>

9 个文件一共 1.52 GB，`model.safetensors` 一个占了 99.0%。前面几讲说的「16 位存，每个参数 2 字节」，指的就是这个文件里的数。

其余几个分一下工：

- `config.json` 和 `generation_config.json`：几百字节的小表，第七步和第十步打开。
- `tokenizer.json`、`tokenizer_config.json`：分词器，第九步和第十步打开。`vocab.json` 和 `merges.txt` 是同一套词表和规则的旧写法，留给老程序用。
- `README.md` 是说明书。`LICENSE` 是许可证，能不能商用、能不能改，以它为准。（页面上还有一个给 Git 用的 `.gitattributes`，和模型无关，没有列。）

先拆最大的那个。真文件有 15 亿字节，没法一个个看，所以先做一个小的。

## 第二步：16 个字节，光有数不够

模型量化那一讲的 $W$ 有 2 行 4 列，8 个数。每个数用 BF16 存，占 2 B，一共 16 B。

拿 −0.32 来看。那一讲已经把它拆成了 16 位：符号 1，指数 01111101，尾数 0100100，连起来是 1011111010100100。每 4 位写成一个十六进制字符（Token 那一讲讲过）：1011 是 11，写作 B；1110 是 14，写作 E；1010 是 10，写作 A；0100 是 4。合起来是 **BEA4**，也就是 BE 和 A4 两个字节。

写进文件时还有一个约定：**低位的字节放前面**。所以文件里先是 `a4`，后是 `be`。倒过来的只是字节的先后，一个字节里的两个字符不倒，A4 还是 `a4`。

<figure class="fig">
<svg viewBox="0 0 480 218" role="img" aria-label="负 0.32 的 16 位每 4 位写成一个十六进制字符，得到 BEA4，存进文件时低位字节在前">
<text x="18.0" y="20.0" font-size="15" text-anchor="start" style="fill:var(--muted)">−0.32 的 16 位（BF16）</text><rect x="19.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="31.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="45.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="57.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="71.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="83.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="97.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="109.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="132.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="144.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="158.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="170.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="184.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="196.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="210.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="222.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="245.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="257.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="271.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="283.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="297.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="309.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="323.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="335.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="358.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="370.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="384.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="396.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">1</text><rect x="410.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="422.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><rect x="436.0" y="30.0" width="24.0" height="30.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="448.0" y="51.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">0</text><line x1="70.0" y1="64.0" x2="70.0" y2="81.0" style="stroke:var(--muted);stroke-width:1.6"/><path d="M70.0 88.0 L73.0 81.7 L67.0 81.7 z" style="fill:var(--muted)"/><text x="70.0" y="109.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--accent)">B</text><line x1="183.0" y1="64.0" x2="183.0" y2="81.0" style="stroke:var(--muted);stroke-width:1.6"/><path d="M183.0 88.0 L186.0 81.7 L180.0 81.7 z" style="fill:var(--muted)"/><text x="183.0" y="109.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--accent)">E</text><line x1="296.0" y1="64.0" x2="296.0" y2="81.0" style="stroke:var(--muted);stroke-width:1.6"/><path d="M296.0 88.0 L299.0 81.7 L293.0 81.7 z" style="fill:var(--muted)"/><text x="296.0" y="109.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--accent)">A</text><line x1="409.0" y1="64.0" x2="409.0" y2="81.0" style="stroke:var(--muted);stroke-width:1.6"/><path d="M409.0 88.0 L412.0 81.7 L406.0 81.7 z" style="fill:var(--muted)"/><text x="409.0" y="109.0" font-size="20" text-anchor="middle" font-weight="600" style="fill:var(--accent)">4</text><text x="126.5" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">高位字节</text><text x="352.5" y="109.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">低位字节</text><line x1="126.5" y1="122.0" x2="344.7" y2="166.4" style="stroke:var(--accent);stroke-width:2"/><path d="M352.5 168.0 L346.1 163.2 L344.7 170.0 z" style="fill:var(--accent)"/><line x1="352.5" y1="122.0" x2="134.3" y2="166.4" style="stroke:var(--accent);stroke-width:2"/><path d="M126.5 168.0 L134.3 170.0 L132.9 163.2 z" style="fill:var(--accent)"/><rect x="92.5" y="174.0" width="68.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--accent);stroke-width:1.5"/><text x="126.5" y="197.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--fg)">a4</text><rect x="318.5" y="174.0" width="68.0" height="34.0" rx="4" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--accent);stroke-width:1.5"/><text x="352.5" y="197.0" font-size="18" text-anchor="middle" font-weight="600" style="fill:var(--fg)">be</text><text x="239.5" y="197.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">文件里</text>
</svg>
<figcaption>图 2　每 4 位写成一个字符，得到 BEA4。看两条交叉的箭头：存进文件时，低位的字节 A4 放在前面。</figcaption>
</figure>

8 个数都这样写，先第一行的 4 个，再第二行的 4 个，得到 16 个字节：

```
fb 3e a4 be b3 3f 1f bf
0f 3e a4 3d 57 be 2e 3e
```

（这里折成两行只是为了好看，上面是 $W$ 的第一行，下面是第二行。文件里它们一个接一个，没有换行。）第 3、第 4 个字节就是 −0.32 的 `a4 be`。

现在把这 16 个字节发给别人，不附任何说明，他能还原出 $W$ 吗？

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="同样的 16 个字节按三种方式读出三个不同的矩阵">
<rect x="8.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="21.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">fb</text><rect x="37.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="50.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3e</text><rect x="66.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="79.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">a4</text><rect x="95.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="108.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">be</text><rect x="124.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="137.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">b3</text><rect x="153.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="166.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3f</text><rect x="182.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="195.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">1f</text><rect x="211.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="224.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">bf</text><rect x="240.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="253.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0f</text><rect x="269.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="282.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3e</text><rect x="298.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="311.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">a4</text><rect x="327.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="340.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3d</text><rect x="356.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="369.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">57</text><rect x="385.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="398.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">be</text><rect x="414.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="427.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2e</text><rect x="443.0" y="8.0" width="27.0" height="28.0" rx="4" style="fill:var(--accent);fill-opacity:0.22"/><text x="456.5" y="27.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3e</text><text x="8.0" y="72.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">BF16，2 行 4 列</text><rect x="8.0" y="82.0" width="34.0" height="25.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="25.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">0.49</text><rect x="44.0" y="82.0" width="34.0" height="25.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="61.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−0.32</text><rect x="80.0" y="82.0" width="34.0" height="25.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="97.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">1.40</text><rect x="116.0" y="82.0" width="34.0" height="25.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="133.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−0.62</text><rect x="8.0" y="109.0" width="34.0" height="25.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="25.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">0.14</text><rect x="44.0" y="109.0" width="34.0" height="25.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="61.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">0.08</text><rect x="80.0" y="109.0" width="34.0" height="25.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="97.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−0.21</text><rect x="116.0" y="109.0" width="34.0" height="25.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="133.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">0.17</text><text x="170.0" y="72.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">BF16，4 行 2 列</text><rect x="170.0" y="82.0" width="50.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="195.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">0.49</text><rect x="222.0" y="82.0" width="50.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="247.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−0.32</text><rect x="170.0" y="109.0" width="50.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="195.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">1.40</text><rect x="222.0" y="109.0" width="50.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="247.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−0.62</text><rect x="170.0" y="136.0" width="50.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="195.0" y="154.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">0.14</text><rect x="222.0" y="136.0" width="50.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="247.0" y="154.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">0.08</text><rect x="170.0" y="163.0" width="50.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="195.0" y="181.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−0.21</text><rect x="222.0" y="163.0" width="50.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="247.0" y="181.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">0.17</text><text x="328.0" y="72.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">FP16，2 行 4 列</text><rect x="328.0" y="82.0" width="34.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="345.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">1.75</text><rect x="364.0" y="82.0" width="34.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="381.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−1.66</text><rect x="400.0" y="82.0" width="34.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="417.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">1.92</text><rect x="436.0" y="82.0" width="34.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="453.0" y="100.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−1.78</text><rect x="328.0" y="109.0" width="34.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="345.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">1.51</text><rect x="364.0" y="109.0" width="34.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="381.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">1.41</text><rect x="400.0" y="109.0" width="34.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="417.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">−1.58</text><rect x="436.0" y="109.0" width="34.0" height="25.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="453.0" y="127.0" font-size="13.5" text-anchor="middle" style="fill:var(--fg)">1.54</text><text x="8.0" y="212.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">对</text><text x="170.0" y="212.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">数对，位置乱了</text><text x="328.0" y="212.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">没一个对</text>
</svg>
<figcaption>图 3　上面是同一串 16 个字节，下面是三种读法。右边那种每个数都像模像样，光看数字发现不了读错了。</figcaption>
</figure>

不能。看中间那种读法：每个数都对，可是当成了 4 行 2 列，位置全乱了。再看右边：如果当成 FP16 来读（同样 16 位，只是三段的分法不同），8 个数没有一个对。更麻烦的是，读错了也没有任何报错，出来的还是一堆正常大小的数。

所以数据旁边必须写清楚三件事：叫什么名字，每个数是什么格式，几行几列。

<details class="pause"><summary>停一下：如果把这 16 个字节当成 FP32 来读，会读出几个数？第 1 个数大概是多少？</summary>

FP32 每个数占 4 B，$16 \div 4 = 4$ 个数。

第 1 个数用掉前 4 个字节 `fb 3e a4 be`。低位在前，倒过来是 BEA43EFB。量化那一讲说过，BF16 就是 FP32 砍掉后 16 位，所以反过来看，这个 FP32 的前 16 位正好是 BEA4，也就是 −0.32；后面的 3EFB 只影响更靠后的小数。算出来是 −0.3208，和真正的第 1 个数 0.49 毫无关系。

</details>

## 第三步：在前面加一段目录

说明用 JSON 来写。HTTP、API 与 JSON 那一讲讲过，它是一种人和程序都能照着拆开的写法。我们的矩阵写出来是这样：

```
{"W":{"dtype":"BF16","shape":[2,4],"data_offsets":[0,16]}}
```

逐项看：

- `"W"`：矩阵的名字。
- `"dtype":"BF16"`：每个数的格式。
- `"shape":[2,4]`：2 行 4 列。
- `"data_offsets":[0,16]`：它的数据从数据区的第 0 个字节开始，到第 16 个字节之前结束，一共 $16 - 0 = 16$ B。位置都从 0 数起。

这几项可以互相核对：$2 \times 4$ 个数，每个 2 B，是 $2 \times 4 \times 2 = 16$ B，和最后一项对得上。如果对不上，程序就知道文件坏了。

文件里有很多矩阵时，每个矩阵都在这段 JSON 里占一项。所以它相当于一本书的**目录**：每一章叫什么，从第几页到第几页。

## 第四步：最前面写上目录有多长

目录放在数据前面。可是程序从头往后读，怎么知道目录到哪里结束，数据从哪里开始？

办法是在最前面固定留 8 个字节，专门写目录有多少个字节。数一下上面那段 JSON，是 58 个字符，都是英文字母、数字和符号，各占 1 B，所以是 58 B。$58 = 3 \times 16 + 10$，十六进制写作 3A。还是低位在前，后面用 0 补满 8 个字节：

```
3a 00 00 00 00 00 00 00
```

三段拼起来，$8 + 58 + 16 = 82$ B。整个文件就在这里：

<figure class="fig">
<svg viewBox="0 0 480 252" role="img" aria-label="82 个字节的权重文件，每行 16 个字节">
<text x="26.0" y="27.0" font-size="13" text-anchor="end" style="fill:var(--muted)">0</text><text x="26.0" y="68.0" font-size="13" text-anchor="end" style="fill:var(--muted)">16</text><text x="26.0" y="109.0" font-size="13" text-anchor="end" style="fill:var(--muted)">32</text><text x="26.0" y="150.0" font-size="13" text-anchor="end" style="fill:var(--muted)">48</text><text x="26.0" y="191.0" font-size="13" text-anchor="end" style="fill:var(--muted)">64</text><text x="26.0" y="232.0" font-size="13" text-anchor="end" style="fill:var(--muted)">80</text><rect x="33.8" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="46.9" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3a</text><rect x="61.6" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="74.7" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">00</text><rect x="89.4" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="102.5" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">00</text><rect x="117.2" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="130.3" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">00</text><rect x="145.0" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="158.1" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">00</text><rect x="172.8" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="185.9" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">00</text><rect x="200.6" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="213.7" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">00</text><rect x="228.4" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><text x="241.5" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">00</text><rect x="256.2" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="269.3" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">7b</text><text x="269.3" y="38.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">{</text><rect x="284.0" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="297.1" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="297.1" y="38.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="311.8" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="324.9" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">57</text><text x="324.9" y="38.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">W</text><rect x="339.6" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="352.7" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="352.7" y="38.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="367.4" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="380.5" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3a</text><text x="380.5" y="38.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">:</text><rect x="395.2" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="408.3" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">7b</text><text x="408.3" y="38.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">{</text><rect x="423.0" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="436.1" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="436.1" y="38.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="450.8" y="6.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="463.9" y="23.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">64</text><text x="463.9" y="38.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">d</text><rect x="33.8" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="46.9" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">74</text><text x="46.9" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">t</text><rect x="61.6" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="74.7" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">79</text><text x="74.7" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">y</text><rect x="89.4" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="102.5" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">70</text><text x="102.5" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">p</text><rect x="117.2" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="130.3" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">65</text><text x="130.3" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">e</text><rect x="145.0" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="158.1" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="158.1" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="172.8" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="185.9" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3a</text><text x="185.9" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">:</text><rect x="200.6" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="213.7" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="213.7" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="228.4" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="241.5" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">42</text><text x="241.5" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">B</text><rect x="256.2" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="269.3" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">46</text><text x="269.3" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">F</text><rect x="284.0" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="297.1" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">31</text><text x="297.1" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">1</text><rect x="311.8" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="324.9" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">36</text><text x="324.9" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">6</text><rect x="339.6" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="352.7" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="352.7" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="367.4" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="380.5" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2c</text><text x="380.5" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">,</text><rect x="395.2" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="408.3" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="408.3" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="423.0" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="436.1" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">73</text><text x="436.1" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">s</text><rect x="450.8" y="47.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="463.9" y="64.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">68</text><text x="463.9" y="79.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">h</text><rect x="33.8" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="46.9" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">61</text><text x="46.9" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">a</text><rect x="61.6" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="74.7" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">70</text><text x="74.7" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">p</text><rect x="89.4" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="102.5" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">65</text><text x="102.5" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">e</text><rect x="117.2" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="130.3" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="130.3" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="145.0" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="158.1" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3a</text><text x="158.1" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">:</text><rect x="172.8" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="185.9" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">5b</text><text x="185.9" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">[</text><rect x="200.6" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="213.7" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">32</text><text x="213.7" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">2</text><rect x="228.4" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="241.5" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2c</text><text x="241.5" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">,</text><rect x="256.2" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="269.3" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">34</text><text x="269.3" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">4</text><rect x="284.0" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="297.1" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">5d</text><text x="297.1" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">]</text><rect x="311.8" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="324.9" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2c</text><text x="324.9" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">,</text><rect x="339.6" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="352.7" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="352.7" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="367.4" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="380.5" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">64</text><text x="380.5" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">d</text><rect x="395.2" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="408.3" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">61</text><text x="408.3" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">a</text><rect x="423.0" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="436.1" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">74</text><text x="436.1" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">t</text><rect x="450.8" y="88.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="463.9" y="105.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">61</text><text x="463.9" y="120.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">a</text><rect x="33.8" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="46.9" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">5f</text><text x="46.9" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">_</text><rect x="61.6" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="74.7" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">6f</text><text x="74.7" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">o</text><rect x="89.4" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="102.5" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">66</text><text x="102.5" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">f</text><rect x="117.2" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="130.3" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">66</text><text x="130.3" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">f</text><rect x="145.0" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="158.1" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">73</text><text x="158.1" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">s</text><rect x="172.8" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="185.9" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">65</text><text x="185.9" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">e</text><rect x="200.6" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="213.7" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">74</text><text x="213.7" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">t</text><rect x="228.4" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="241.5" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">73</text><text x="241.5" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">s</text><rect x="256.2" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="269.3" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">22</text><text x="269.3" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">"</text><rect x="284.0" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="297.1" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3a</text><text x="297.1" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">:</text><rect x="311.8" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="324.9" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">5b</text><text x="324.9" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">[</text><rect x="339.6" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="352.7" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">30</text><text x="352.7" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">0</text><rect x="367.4" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="380.5" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2c</text><text x="380.5" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">,</text><rect x="395.2" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="408.3" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">31</text><text x="408.3" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">1</text><rect x="423.0" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="436.1" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">36</text><text x="436.1" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">6</text><rect x="450.8" y="129.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="463.9" y="146.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">5d</text><text x="463.9" y="161.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">]</text><rect x="33.8" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="46.9" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">7d</text><text x="46.9" y="202.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">}</text><rect x="61.6" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="74.7" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">7d</text><text x="74.7" y="202.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--ok)">}</text><rect x="89.4" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="102.5" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">fb</text><rect x="117.2" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="130.3" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3e</text><rect x="145.0" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="158.1" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">a4</text><rect x="172.8" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="185.9" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">be</text><rect x="200.6" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="213.7" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">b3</text><rect x="228.4" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="241.5" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3f</text><rect x="256.2" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="269.3" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">1f</text><rect x="284.0" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="297.1" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">bf</text><rect x="311.8" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="324.9" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">0f</text><rect x="339.6" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="352.7" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3e</text><rect x="367.4" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="380.5" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">a4</text><rect x="395.2" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="408.3" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3d</text><rect x="423.0" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="436.1" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">57</text><rect x="450.8" y="170.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="463.9" y="187.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">be</text><rect x="33.8" y="211.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="46.9" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">2e</text><rect x="61.6" y="211.0" width="26.2" height="37.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="74.7" y="228.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">3e</text><text x="102.6" y="235.0" font-size="14" text-anchor="start" style="fill:var(--muted)">橙：目录多长（8 B）　绿：目录（58 B）　蓝：数据（16 B）</text>
</svg>
<figcaption>图 4　整个文件，一格一个字节，左边是行首的位置（从 0 数）。绿色格子下面写着这个字节代表的字符，连起来就是那段 JSON。</figcaption>
</figure>

这种格式叫 **safetensors**，规定就是这三段：8 B 的长度，一段 JSON 目录，然后是数据。

（如果用官方的 safetensors 库来存，得到的会是 88 B。它习惯在目录末尾补几个空格，凑成 8 的倍数，这里补 6 个，58 变成 64。补不补，读出来都一样。）

## 第五步：把一个数读回来

现在换到读的一边。手里只有这 82 个字节，要读出第 1 行第 2 个数：

<figure class="fig">
<svg viewBox="0 0 480 250" role="img" aria-label="分三步从文件里读出第 1 行第 2 个数">
<text x="9.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">① 读最前面 8 B，得到 58</text><rect x="9.7" y="28.0" width="43.7" height="20.0" rx="3" style="fill:var(--warn);fill-opacity:0.9"/><rect x="54.8" y="28.0" width="325.4" height="20.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><rect x="381.6" y="28.0" width="88.7" height="20.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="9.0" y="80.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">② 再读 58 B：W 是 BF16，2 行 4 列，从数据区第 0 B 开始</text><rect x="9.7" y="88.0" width="43.7" height="20.0" rx="3" style="fill:var(--warn);fill-opacity:0.22"/><rect x="54.8" y="88.0" width="325.4" height="20.0" rx="3" style="fill:var(--ok);fill-opacity:0.9"/><rect x="381.6" y="88.0" width="88.7" height="20.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="9.0" y="126.0" font-size="13" text-anchor="start" style="fill:var(--muted)">0</text><text x="54.1" y="126.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">8</text><text x="380.9" y="126.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">66</text><text x="471.0" y="126.0" font-size="13" text-anchor="end" style="fill:var(--muted)">82</text><text x="9.0" y="158.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">③ 前面有 1 个数，每个 2 B：66 + 1 × 2 = 68</text><rect x="9.8" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="23.4" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">fb</text><text x="23.4" y="214.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">66</text><rect x="38.7" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="52.3" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3e</text><rect x="67.6" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><text x="81.2" y="188.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">a4</text><text x="81.2" y="214.0" font-size="13" text-anchor="middle" font-weight="600" style="fill:var(--accent)">68</text><rect x="96.5" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.75"/><text x="110.1" y="188.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">be</text><rect x="125.4" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="139.0" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">b3</text><text x="139.0" y="214.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">70</text><rect x="154.3" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="167.9" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3f</text><rect x="183.2" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="196.8" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">1f</text><text x="196.8" y="214.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">72</text><rect x="212.1" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="225.7" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">bf</text><rect x="241.0" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="254.6" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">0f</text><text x="254.6" y="214.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">74</text><rect x="269.9" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="283.5" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3e</text><rect x="298.8" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="312.4" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">a4</text><text x="312.4" y="214.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">76</text><rect x="327.7" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="341.3" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3d</text><rect x="356.6" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="370.2" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">57</text><text x="370.2" y="214.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">78</text><rect x="385.5" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="399.1" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">be</text><rect x="414.4" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="428.0" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">2e</text><text x="428.0" y="214.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">80</text><rect x="443.3" y="168.0" width="27.3" height="30.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="456.9" y="188.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">3e</text><text x="66.8" y="240.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">a4 be → BEA4 → −0.3203125</text>
</svg>
<figcaption>图 5　三步读出一个数。上面两条是整个文件，按真实比例画；最下面是放大后的数据区，数字是字节的位置。</figcaption>
</figure>

1. 读最前面 8 B，得到 58。所以目录从第 8 个字节开始，到 $8 + 58 = 66$ 之前结束，数据区从第 66 个字节开始。
2. 读这 58 B，得到：W 是 BF16，2 行 4 列，从数据区的第 0 个字节开始。
3. 数是一行一行排的，第 1 行第 2 个数前面有 1 个数，每个占 2 B，所以它在 $66 + 0 + 1 \times 2 = 68$。读第 68、69 两个字节，是 `a4 be`，倒过来是 BEA4，还原成 $-0.3203125$。这正是量化那一讲读回来的数。

写成一般的式子。行号 $r$ 和列号 $c$ 都从 0 数起，一行有 $C$ 个数，每个数占 $s$ 个字节，目录长 $N$，这个矩阵在数据区的起点是 $b$：

$$
\begin{aligned}
\text{位置} =\ & 8 + N + b \\
& + (r \times C + c) \times s
\end{aligned}
$$

刚才那个数，$r = 0$，$c = 1$，$C = 4$，$s = 2$，$N = 58$，$b = 0$：

$$
8 + 58 + 0 + (0 \times 4 + 1) \times 2 = 68
$$

**要哪个数，就能直接算出它在第几个字节**，不用从头读到尾。这一点马上就有用。

<details class="pause"><summary>停一下：第 2 行第 3 个数（−0.21）在第几个字节？</summary>

第 2 行是 $r = 1$，第 3 个是 $c = 2$。它前面有 $1 \times 4 + 2 = 6$ 个数，所以位置是 $66 + 6 \times 2 = 78$。

到图 4 里看第 78、79 两个字节，是 `57 be`，倒过来是 BE57，还原成 −0.2099609375，就是 −0.21 存成 BF16 之后的样子。

</details>

## 第六步：不下载整个文件，也能知道里面有什么

现在打开真的。`model.safetensors` 有 1,503,300,328 B，全下载要等一会儿。可是目录就在最前面，我们只要最前面那一点。

向服务器要文件时，可以只要其中一段，HTTP 里这叫 Range（范围）。先只要前 8 个字节：

```
$ curl -sL -r 0-7 https://huggingface.co/Qwen/Qwen3-0.6B/resolve/main/model.safetensors | xxd
00000000: e08a 0000 0000 0000                      ........
```

`curl` 是 HTTP 那一讲用过的小工具，替你发请求。`-r 0-7` 表示只要第 0 到第 7 个字节；`-sL` 是不显示进度，网址跳到别处就跟过去。竖线是命令行那一讲的管道，把收到的字节交给 `xxd`，由它显示成十六进制。

读法和刚才一样。`e0 8a` 倒过来是 8AE0，每一位代表 16 的几次方，换成平常的数：

$$
\begin{aligned}
& 8 \times 4096 + 10 \times 256 + 14 \times 16 + 0 \\
& \quad = 35{,}552
\end{aligned}
$$

目录有 35,552 B。再要第 8 到第 35,559 个字节，就是整个目录，开头是这样（换行是为了好读加的）：

```
{"__metadata__":{"format":"pt"},
"lm_head.weight":
  {"dtype":"BF16","shape":[151936,1024],
   "data_offsets":[0,311164928]},
"model.embed_tokens.weight":
  {"dtype":"BF16","shape":[151936,1024],
   "data_offsets":[311164928,622329856]},
"model.layers.0.input_layernorm.weight":
  {"dtype":"BF16","shape":[1024],
   "data_offsets":[622329856,622331904]},
…
```

第一项 `__metadata__` 是留给附注的，`pt` 表示这份文件是从 PyTorch 存出来的。后面和我们的 `W` 一模一样：名字、格式、形状、起止位置，一共 311 项。

<figure class="fig">
<svg viewBox="0 0 480 234" role="img" aria-label="Qwen3-0.6B 权重文件的布局，目录和各个矩阵的位置">
<text x="9.0" y="20.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--ok)">目录 35,552 B，列着 311 个矩阵，开头几个是：</text><rect x="9.0" y="30.0" width="462.0" height="98.0" rx="6" style="fill:var(--ok);fill-opacity:0.1"/><text x="18.0" y="50.0" font-size="14" text-anchor="start" style="fill:var(--fg)">lm_head</text><text x="232.0" y="50.0" font-size="14" text-anchor="start" style="fill:var(--muted)">[151936, 1024]</text><text x="462.0" y="50.0" font-size="14" text-anchor="end" style="fill:var(--muted)">0 起</text><text x="18.0" y="71.0" font-size="14" text-anchor="start" style="fill:var(--fg)">embed_tokens</text><text x="232.0" y="71.0" font-size="14" text-anchor="start" style="fill:var(--muted)">[151936, 1024]</text><text x="462.0" y="71.0" font-size="14" text-anchor="end" style="fill:var(--muted)">311,164,928 起</text><text x="18.0" y="92.0" font-size="14" text-anchor="start" style="fill:var(--fg)">layers.0.input_layernorm</text><text x="232.0" y="92.0" font-size="14" text-anchor="start" style="fill:var(--muted)">[1024]</text><text x="462.0" y="92.0" font-size="14" text-anchor="end" style="fill:var(--muted)">622,329,856 起</text><text x="18.0" y="113.0" font-size="14" text-anchor="start" style="fill:var(--fg)">layers.0.mlp.down_proj</text><text x="232.0" y="113.0" font-size="14" text-anchor="start" style="fill:var(--muted)">[1024, 3072]</text><text x="462.0" y="113.0" font-size="14" text-anchor="end" style="fill:var(--muted)">622,331,904 起</text><line x1="9.0" y1="170.0" x2="9.0" y2="131.0" style="stroke:var(--ok);stroke-width:2"/><text x="17.0" y="158.0" font-size="14" text-anchor="start" style="fill:var(--ok)">目录在这条细线里</text><rect x="9.5" y="170.0" width="94.6" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.85"/><text x="56.8" y="224.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">lm_head</text><rect x="105.1" y="170.0" width="94.6" height="34.0" rx="2" style="fill:var(--accent);fill-opacity:0.6"/><text x="152.5" y="224.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">embed_tokens</text><rect x="200.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="210.4" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="316.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="403.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="413.5" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="423.2" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="432.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="442.5" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="452.2" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="461.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="220.1" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="229.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="239.4" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="249.1" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="258.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="268.5" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="278.1" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="287.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="297.5" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="307.1" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="326.5" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="336.1" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="345.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="355.5" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="365.1" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="374.8" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="384.5" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><rect x="394.1" y="170.0" width="8.7" height="34.0" rx="1" style="fill:var(--accent);fill-opacity:0.3"/><text x="335.6" y="224.0" font-size="14" text-anchor="middle" style="fill:var(--accent)">28 层，每层 31.5 MB</text>
</svg>
<figcaption>图 6　1,503,300,328 B 的文件，下面的长条按真实比例画。目录短到只剩左端一条细线，却说清了后面每一段是什么。</figcaption>
</figure>

我们只读了 $8 + 35{,}552 = 35{,}560$ B，是整个文件的 0.0024%，就知道了里面每个矩阵叫什么、多大、放在哪里。很多张卡一起跑一个模型时，程序也可以这样做：每张卡先读目录，再只取自己要的那几段，不用人人都把整个文件读一遍。

## 第七步：config.json：几个数，定下每个矩阵的形状

`config.json` 全文只有 726 B。和矩阵大小有关的是这几行：

| 字段 | 值 | 前面几讲的记号 |
| --- | --- | --- |
| `hidden_size` | 1024 | 向量长度 $d$ |
| `num_hidden_layers` | 28 | 层数 $L$ |
| `num_attention_heads` | 16 | 查询头数 $h$ |
| `num_key_value_heads` | 8 | KV 头数 $g$ |
| `head_dim` | 128 | 每个头几个数 $d_h$ |
| `intermediate_size` | 3072 | MLP 中间几路 $d_{ff}$ |
| `vocab_size` | 151936 | 词表几行 |
| `torch_dtype` | bfloat16 | 每个数 2 B |

剩下的字段大多不影响大小，只管算的时候怎么算。比如 `rope_theta` 是位置编码那一讲的底数，`hidden_act` 是 MLP 那一讲的激活函数。有一行是例外，第八步对账时会碰到它。

拿 $W_Q$ 来推一次。它把 1024 个数的向量变成 16 个头、每头 128 个数的 $q$，也就是 $16 \times 128 = 2048$ 个数。矩阵的一行算出输出的一个数，所以要 2048 行；一行要和输入的 1024 个数一一相乘，所以有 1024 列。去目录里查：

```
"model.layers.0.self_attn.q_proj.weight":
  {"dtype":"BF16","shape":[2048,1024],…}
```

对上了。名字要从左往右读：第 0 层（从 0 数起），自注意力，`q_proj` 就是 $W_Q$。一层里的 7 个大矩阵都能这样推：

| 文件里的名字 | 形状 | 个数 |
| --- | --- | --- |
| `q_proj` $W_Q$ | 2048 × 1024 | 2,097,152 |
| `k_proj` $W_K$ | 1024 × 1024 | 1,048,576 |
| `v_proj` $W_V$ | 1024 × 1024 | 1,048,576 |
| `o_proj` $W_O$ | 1024 × 2048 | 2,097,152 |
| `gate_proj` $W_{\text{gate}}$ | 3072 × 1024 | 3,145,728 |
| `up_proj` $W_{\text{up}}$ | 3072 × 1024 | 3,145,728 |
| `down_proj` $W_{\text{down}}$ | 1024 × 3072 | 3,145,728 |

<figure class="fig">
<svg viewBox="0 0 480 200" role="img" aria-label="一层里 7 个矩阵的形状">
<rect x="14.0" y="70.0" width="33.0" height="66.0" rx="2" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.4"/><text x="30.5" y="156.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">q</text><text x="30.5" y="175.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2048 行</text><text x="30.5" y="191.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 列</text><rect x="71.5" y="103.0" width="33.0" height="33.0" rx="2" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.4"/><text x="88.0" y="156.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">k</text><text x="88.0" y="175.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 行</text><text x="88.0" y="191.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 列</text><rect x="129.0" y="103.0" width="33.0" height="33.0" rx="2" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.4"/><text x="145.5" y="156.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">v</text><text x="145.5" y="175.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 行</text><text x="145.5" y="191.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 列</text><rect x="180.5" y="103.0" width="66.0" height="33.0" rx="2" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.4"/><text x="213.5" y="156.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">o</text><text x="213.5" y="175.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 行</text><text x="213.5" y="191.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">2048 列</text><rect x="265.0" y="37.0" width="33.0" height="99.0" rx="2" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.4"/><text x="281.5" y="156.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">gate</text><text x="281.5" y="175.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3072 行</text><text x="281.5" y="191.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 列</text><rect x="322.5" y="37.0" width="33.0" height="99.0" rx="2" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.4"/><text x="339.0" y="156.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">up</text><text x="339.0" y="175.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3072 行</text><text x="339.0" y="191.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 列</text><rect x="374.0" y="103.0" width="99.0" height="33.0" rx="2" style="fill:var(--accent);fill-opacity:0.3;stroke:var(--accent);stroke-width:1.4"/><text x="423.5" y="156.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">down</text><text x="423.5" y="175.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">1024 行</text><text x="423.5" y="191.0" font-size="13" text-anchor="middle" style="fill:var(--muted)">3072 列</text><text x="122.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">注意力</text><text x="382.5" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">MLP</text>
</svg>
<figcaption>图 7　一层里的 7 个矩阵，按同一比例画。高是行数，宽是列数，全部由 config 里的 1024、3072、16、8、128 定下来。</figcaption>
</figure>

前 4 个是注意力，合计 $6{,}291{,}456$；后 3 个是 MLP，合计 $9{,}437{,}184$。这两个数，MLP 那一讲算过。那一讲还说，归一化的系数没算进去，这里补上：每层有两个 1024 个数的（注意力和 MLP 前面各一个），两个 128 个数的（$q$ 和 $k$ 各一个），共 $2{,}304$ 个（归一化是什么，LayerNorm 那一讲讲）。一层合计：

$$
\begin{aligned}
& 6{,}291{,}456 + 9{,}437{,}184 + 2{,}304 \\
& \quad = 15{,}730{,}944
\end{aligned}
$$

## 第八步：加起来，和文件大小对账

28 层，加上词表，再加上最后一个归一化的 1024 个系数：

$$
\begin{aligned}
28 \times 15{,}730{,}944 &= 440{,}466{,}432 \\
151{,}936 \times 1024 &= 155{,}582{,}464 \\
\text{最后的归一化} &= 1{,}024 \\
\text{合计} &= 596{,}049{,}920
\end{aligned}
$$

约 6 亿，就是名字里的 0.6B。每个 2 B：

$$
596{,}049{,}920 \times 2 = 1{,}192{,}099{,}840\ \text{B}
$$

是 1.19 GB。可是第一步看到，真文件有 1.50 GB。差得不少，去找原因。先算差多少：

$$
\begin{aligned}
& 1{,}503{,}300{,}328 - 1{,}192{,}099{,}840 \\
& \quad = 311{,}200{,}488\ \text{B}
\end{aligned}
$$

里面有 35,560 B 是开头的长度和目录。减掉以后，除以 2，换成参数的个数：

$$
\begin{aligned}
311{,}200{,}488 - 35{,}560 &= 311{,}164{,}928 \\
311{,}164{,}928 \div 2 &= 155{,}582{,}464
\end{aligned}
$$

这个数刚刚见过，就是词表的 $151{,}936 \times 1024$。文件里多存了一整张词表。

<figure class="fig">
<svg viewBox="0 0 480 174" role="img" aria-label="config 推出来的大小和真实文件大小的对账">
<text x="10.0" y="22.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">config 算出来的：1.192 GB</text><rect x="10.7" y="31.0" width="267.0" height="36.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="144.2" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">28 层 881 MB</text><rect x="279.1" y="31.0" width="93.4" height="36.0" rx="3" style="fill:var(--accent);fill-opacity:0.5"/><text x="325.8" y="54.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">词表 311 MB</text><text x="10.0" y="98.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--fg)">真的文件：1.503 GB</text><rect x="10.7" y="107.0" width="267.0" height="36.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="144.2" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">28 层 881 MB</text><rect x="279.1" y="107.0" width="93.4" height="36.0" rx="3" style="fill:var(--accent);fill-opacity:0.5"/><text x="325.8" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">embed_tokens</text><rect x="373.9" y="107.0" width="93.4" height="36.0" rx="3" style="fill:var(--accent);fill-opacity:0.5"/><text x="420.6" y="130.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">lm_head</text><line x1="373.2" y1="67.0" x2="373.2" y2="107.0" style="stroke:var(--warn);stroke-width:1.5;stroke-dasharray:4 3"/><line x1="376.2" y1="49.0" x2="459.0" y2="49.0" style="stroke:var(--warn);stroke-width:2"/><path d="M467.0 49.0 L459.8 45.5 L459.8 52.5 z" style="fill:var(--warn)"/><line x1="465.0" y1="49.0" x2="382.2" y2="49.0" style="stroke:var(--warn);stroke-width:2"/><path d="M374.2 49.0 L381.4 52.5 L381.4 45.5 z" style="fill:var(--warn)"/><text x="420.6" y="40.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">差 311 MB</text><text x="420.6" y="164.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">又存了一份词表</text>
</svg>
<figcaption>图 8　上面是由 config 推出的大小，下面是文件里真有的。多出来的那一段，正好和词表一样长。</figcaption>
</figure>

回头看第六步的目录，第一项 `lm_head.weight` 就是它，形状和 `embed_tokens` 一样。Token 那一讲说过，模型两头各有一张和词表一样大的表：入口的一张，把编号换成向量（`embed_tokens`）；出口的一张，给每个候选打分（`lm_head`）。Llama-3-8B 的两张各存各的。Qwen3-0.6B 的 config 里却有一行：

```
"tie_word_embeddings": true
```

意思是出口直接用入口那张表。所以数参数时只算一张，但这个文件存的时候把两处都写了出来。把它算上，再加开头的 35,560 B，就一个字节都不差：

$$
\begin{aligned}
& (596{,}049{,}920 + 155{,}582{,}464) \times 2 \\
& \quad + 35{,}560 = 1{,}503{,}300{,}328
\end{aligned}
$$

这也解释了一个小疑问：模型叫 0.6B，Hugging Face 的页面上却标着 0.8B params。它是照着目录加的，751,632,384 个，词表算了两遍。

config 里的几个数还能算出 KV cache。用 KV Cache 那一讲的式子，每个 token 要存 $2\,L\,g\,d_h$ 个数：

$$
2 \times 28 \times 8 \times 128 = 57{,}344
$$

每个 2 B，是 $114{,}688$ B，约 115 KB。config 里写的最大长度是 40,960 个 token，全写满就是 4.70 GB，是模型本身的 3.9 倍。

<details class="pause"><summary>停一下：Qwen3-8B 的 config 是 36 层、向量长 4096、32 个查询头、8 个 KV 头、每头 128、MLP 中间 12288，词表一样大，<code>tie_word_embeddings</code> 是 false。它有多少参数？</summary>

一步步来。查询头合起来是 $32 \times 128 = 4096$，KV 头合起来是 $8 \times 128 = 1024$。

- $W_Q$、$W_O$：各 $4096 \times 4096 = 16{,}777{,}216$
- $W_K$、$W_V$：各 $1024 \times 4096 = 4{,}194{,}304$
- MLP 三个：各 $12288 \times 4096 = 50{,}331{,}648$
- 归一化：$2 \times 4096 + 2 \times 128 = 8{,}448$

一层是 $33{,}554{,}432 + 8{,}388{,}608 + 150{,}994{,}944 + 8{,}448 = 192{,}946{,}432$。

这次是 false，两张表都要算：

- 36 层：$36 \times 192{,}946{,}432 = 6{,}946{,}071{,}552$
- 两张词表：$2 \times 151{,}936 \times 4096 = 1{,}244{,}659{,}712$
- 最后的归一化：$4{,}096$

合计 $8{,}190{,}735{,}360$ 个，和文件目录里加出来的一个不差。这一次，页面上写的也是 8B。

</details>

## 第九步：分词器：编号就是行号

权重文件里只有数，没有一个字。文字和这些数是怎么接上的？

靠 `tokenizer.json`。它装着 Token 那一讲的两样东西：一张词表，151,643 项；一串按先后排好的合并规则，151,387 条。另外还有 26 个特殊 token，比如 `<|im_start|>`。「小猫坐在」按它的规则切成 3 块，编号是 30709、100472、104427。

拿到编号以后，**编号是几，就去 `embed_tokens` 里取第几行**（从 0 数起）。「猫」是 100472，用第五步的式子就能算出它在文件里的位置（要整行，就从这一行的第一个数算起，$c = 0$）。一行 1024 个数，每个 2 B，是 2,048 B；`embed_tokens` 在数据区的起点是 $311{,}164{,}928$：

$$
\begin{aligned}
& 35{,}560 + 311{,}164{,}928 \\
& + 100{,}472 \times 2048 \\
& \quad = 516{,}967{,}144
\end{aligned}
$$

从这里起的 2,048 个字节，就是「猫」的向量。但是文件里没有任何地方写着这一行是「猫」。只有 `tokenizer.json` 知道。

所以这两个文件必须配套。假如有人把 `tokenizer.json` 换成了 GPT-4o 的词表：

<figure class="fig">
<svg viewBox="0 0 480 178" role="img" aria-label="小猫坐在的三个编号对应词表的三行，换成 GPT-4o 的词表读出别的意思">
<text x="74.0" y="20.0" font-size="14" text-anchor="end" style="fill:var(--muted)">编号</text><text x="166.0" y="20.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">embed_tokens 的这一行</text><text x="306.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--accent)">自己的词表</text><text x="414.0" y="20.0" font-size="14" text-anchor="middle" font-weight="600" style="fill:var(--warn)">GPT-4o 的词表</text><text x="74.0" y="56.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">30709</text><rect x="86.0" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.2"/><rect x="99.4" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.4"/><rect x="112.8" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.55"/><rect x="126.2" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.7"/><rect x="139.6" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.45"/><rect x="153.0" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="166.4" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.6"/><rect x="179.8" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.35"/><rect x="193.2" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.25"/><rect x="206.6" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.3"/><rect x="220.0" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.3"/><rect x="233.4" y="38.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.2"/><rect x="262.0" y="34.0" width="88.0" height="33.0" rx="6" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--accent);stroke-width:1.5"/><text x="306.0" y="56.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">小</text><rect x="368.0" y="34.0" width="92.0" height="33.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.5"/><text x="414.0" y="56.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">მას</text><text x="166.0" y="79.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">⋮</text><text x="74.0" y="108.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">100472</text><rect x="86.0" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.2"/><rect x="99.4" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.2"/><rect x="112.8" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.4"/><rect x="126.2" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.55"/><rect x="139.6" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.7"/><rect x="153.0" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.45"/><rect x="166.4" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="179.8" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.6"/><rect x="193.2" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.35"/><rect x="206.6" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.25"/><rect x="220.0" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.3"/><rect x="233.4" y="90.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.3"/><rect x="262.0" y="86.0" width="88.0" height="33.0" rx="6" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--accent);stroke-width:1.5"/><text x="306.0" y="108.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">猫</text><rect x="368.0" y="86.0" width="92.0" height="33.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.5"/><text x="414.0" y="108.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">oyote</text><text x="166.0" y="131.0" font-size="14" text-anchor="middle" style="fill:var(--muted)">⋮</text><text x="74.0" y="160.0" font-size="16" text-anchor="end" font-weight="600" style="fill:var(--fg)">104427</text><rect x="86.0" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.3"/><rect x="99.4" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.2"/><rect x="112.8" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.2"/><rect x="126.2" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.4"/><rect x="139.6" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.55"/><rect x="153.0" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.7"/><rect x="166.4" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.45"/><rect x="179.8" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.5"/><rect x="193.2" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.6"/><rect x="206.6" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.35"/><rect x="220.0" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.25"/><rect x="233.4" y="142.0" width="11.6" height="25.0" rx="2" style="fill:var(--accent);fill-opacity:0.3"/><rect x="262.0" y="138.0" width="88.0" height="33.0" rx="6" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--accent);stroke-width:1.5"/><text x="306.0" y="160.0" font-size="17" text-anchor="middle" style="fill:var(--fg)">坐在</text><rect x="368.0" y="138.0" width="92.0" height="33.0" rx="6" style="fill:var(--warn);fill-opacity:0.1;stroke:var(--warn);stroke-width:1.5"/><text x="414.0" y="160.0" font-size="16" text-anchor="middle" style="fill:var(--fg)">_allowed</text>
</svg>
<figcaption>图 9　编号只说「第几行」。同样三行数，按 Qwen3 自己的词表读是「小」「猫」「坐在」，按 GPT-4o 的词表读，是右边三个不相干的片段。（中间蓝格的深浅是示意。）</figcaption>
</figure>

模型想说「猫」，写出编号 100472，程序拿错的词表去查，屏幕上出现的是 `oyote`。反过来，你打的字也会被编成别的行号，模型读到的就是另外一串东西。

麻烦在于**程序通常不会报错**。行号没有超出范围，每一行也都取得到数，只是意思全错了。只有编号大过词表的行数时才会出错：GPT-4o 的词表有 199,998 项，而 Qwen3 这张表的行号只到 151,935，编号再大就取不到了。

<details class="pause"><summary>停一下：词表 151,643 项，加上 26 个特殊 token，是 151,669。可是 config 里的 <code>vocab_size</code> 是 151,936。多出来的 267 行是干什么的？</summary>

不干什么。没有任何 token 的编号会指到那 267 行。

$151{,}936 = 128 \times 1187$，正好是 128 的倍数。Qwen 的开发者在 Hugging Face 的讨论区里解释过（问的是早一代同样大的词表）：凑成 128 的倍数，显卡算起来更快，多出来的行不用。

</details>

## 第十步：对话模板和默认设置，也在文件夹里

模型只会接着一串 token 往下写，它分不出哪句是你说的、现在该轮到谁说。所以训练的最后一段会教它一种固定的写法：每段话前后都加上标记，写明这段是谁说的；轮到模型时，也有专门的标记。这种写法叫**对话模板**（怎么教，后训练那一讲讲）。平时用的时候，程序也要先把你的话照同一个模板排好，再送进模型。

模板就放在 `tokenizer_config.json` 里，字段名叫 `chat_template`，是一段带空位的文字，外加几条简单的规则（比如来回聊了好几轮时怎么接着排）。用户说「上海现在天气怎么样？」，填进去得到：

```
<|im_start|>user
上海现在天气怎么样？<|im_end|>
<|im_start|>assistant
```

`<|im_start|>` 和 `<|im_end|>` 是特殊 token，词表里各占一个编号，不会被切开。（最后的 assistant 后面还有一个换行，图 10 里画成 ↵。）

那么，拿 Llama 3 的模板来套同一句话会怎样？它用的是另一套标记：

```
<|begin_of_text|><|start_header_id|>user<|end_header_id|>

上海现在天气怎么样？<|eot_id|><|start_header_id|>assistant<|end_header_id|>
```

Qwen3 的词表里没有这些标记，只好当普通文字切：

<figure class="fig">
<svg viewBox="0 0 480 260" role="img" aria-label="同一个问题套两种模板，被 Qwen3 的分词器切成的 token">
<text x="8.0" y="18.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--accent)">Qwen3 自己的模板：13 个 token</text><rect x="8.0" y="28.0" width="96.0" height="26.0" rx="5" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--accent);stroke-width:1.3"/><text x="56.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;|im_start|&gt;</text><rect x="108.0" y="28.0" width="40.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="128.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">user</text><rect x="152.0" y="28.0" width="26.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="165.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">↵</text><rect x="182.0" y="28.0" width="40.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="202.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">上海</text><rect x="226.0" y="28.0" width="40.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="246.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">现在</text><rect x="270.0" y="28.0" width="40.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="290.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">天气</text><rect x="314.0" y="28.0" width="54.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="341.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">怎么样</text><rect x="372.0" y="28.0" width="26.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="385.0" y="46.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">？</text><rect x="8.0" y="60.0" width="82.0" height="26.0" rx="5" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--accent);stroke-width:1.3"/><text x="49.0" y="78.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;|im_end|&gt;</text><rect x="94.0" y="60.0" width="26.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="107.0" y="78.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">↵</text><rect x="124.0" y="60.0" width="96.0" height="26.0" rx="5" style="fill:var(--accent);fill-opacity:0.22;stroke:var(--accent);stroke-width:1.3"/><text x="172.0" y="78.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;|im_start|&gt;</text><rect x="224.0" y="60.0" width="75.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="261.5" y="78.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">assistant</text><rect x="303.0" y="60.0" width="26.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="316.0" y="78.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">↵</text><text x="8.0" y="120.0" font-size="15" text-anchor="start" font-weight="600" style="fill:var(--warn)">换成 Llama 3 的模板：47 个 token</text><rect x="8.0" y="130.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="17.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;</text><rect x="31.0" y="130.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="40.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="54.0" y="130.0" width="47.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="77.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">begin</text><rect x="105.0" y="130.0" width="33.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="121.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_of</text><rect x="142.0" y="130.0" width="47.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="165.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_text</text><rect x="193.0" y="130.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="202.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="216.0" y="130.0" width="26.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="229.0" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&gt;&lt;</text><rect x="246.0" y="130.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="255.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="269.0" y="130.0" width="47.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="292.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">start</text><rect x="320.0" y="130.0" width="61.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="350.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_header</text><rect x="385.0" y="130.0" width="33.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="401.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_id</text><rect x="422.0" y="130.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="431.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="445.0" y="130.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="454.5" y="148.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&gt;</text><rect x="8.0" y="162.0" width="40.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="28.0" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">user</text><rect x="52.0" y="162.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="61.5" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;</text><rect x="75.0" y="162.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="84.5" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="98.0" y="162.0" width="33.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="114.5" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">end</text><rect x="135.0" y="162.0" width="61.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="165.5" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_header</text><rect x="200.0" y="162.0" width="33.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="216.5" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_id</text><rect x="237.0" y="162.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="246.5" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="260.0" y="162.0" width="47.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="283.5" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&gt;↵↵</text><rect x="311.0" y="162.0" width="40.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="331.0" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">上海</text><rect x="355.0" y="162.0" width="40.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="375.0" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">现在</text><rect x="399.0" y="162.0" width="40.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="419.0" y="180.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">天气</text><rect x="8.0" y="194.0" width="54.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="35.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">怎么样</text><rect x="66.0" y="194.0" width="26.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="79.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">？</text><rect x="96.0" y="194.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="105.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;</text><rect x="119.0" y="194.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="128.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="142.0" y="194.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="151.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">e</text><rect x="165.0" y="194.0" width="26.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="178.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">ot</text><rect x="195.0" y="194.0" width="33.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="211.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_id</text><rect x="232.0" y="194.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="241.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="255.0" y="194.0" width="26.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="268.0" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&gt;&lt;</text><rect x="285.0" y="194.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="294.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="308.0" y="194.0" width="47.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="331.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">start</text><rect x="359.0" y="194.0" width="61.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="389.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_header</text><rect x="424.0" y="194.0" width="33.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="440.5" y="212.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_id</text><rect x="8.0" y="226.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="17.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="31.0" y="226.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="40.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&gt;</text><rect x="54.0" y="226.0" width="75.0" height="26.0" rx="5" style="fill:var(--line);fill-opacity:0.35"/><text x="91.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">assistant</text><rect x="133.0" y="226.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="142.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&lt;</text><rect x="156.0" y="226.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="165.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="179.0" y="226.0" width="33.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="195.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">end</text><rect x="216.0" y="226.0" width="61.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="246.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_header</text><rect x="281.0" y="226.0" width="33.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="297.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">_id</text><rect x="318.0" y="226.0" width="19.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="327.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">|</text><rect x="341.0" y="226.0" width="47.0" height="26.0" rx="5" style="fill:var(--warn);fill-opacity:0.22;stroke:var(--warn);stroke-width:1.3"/><text x="364.5" y="244.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">&gt;↵↵</text>
</svg>
<figcaption>图 10　同一句话，都用 Qwen3 的分词器切。蓝框是特殊 token，一个标记只占一格；橙框是 Llama 3 的标记，Qwen3 不认识，切成了碎块。（↵ 是换行。）</figcaption>
</figure>

从 13 个 token 变成 47 个，其中 40 个是标记的碎块。多花几个 token 还是小事。要紧的是，模型学到的是「看到 `<|im_start|>assistant` 就该我回答」，现在这个信号没有了，换成了一堆碎块，训练时教的不是这一套。Hugging Face 的文档说得很直接：控制 token 用错了，模型的表现会大幅变差。

最后一个小文件是 `generation_config.json`，写着抽 token 时的默认设置：

- `temperature` 0.6，`top_p` 0.95：Token 那一讲讲过的两个。
- `top_k` 20：先只留概率最高的 20 个候选。
- `eos_token_id` 151645 和 151643：模型写出这两个编号中的任何一个，就停下。151645 正是 `<|im_end|>`。

这些只是默认值，用的时候可以改。

<details class="pause"><summary>停一下：同一个模型，在一个软件里答得好好的，换一个软件就胡言乱语。先查什么？</summary>

权重是同一份，那就查权重以外的东西：两个软件真正送进模型的那串 token 是不是一样。

先看对话模板用的是不是文件夹里那一份，再看停止编号对不对（不对的话，模型该停的时候不停，可能接着自问自答），最后看温度这些设置。它们都不在权重文件里，换个软件就可能换了一套。

</details>

## 第十一步：一个文件太大，就切成几片

Qwen3-8B 有 8,190,735,360 个参数，每个 2 B，是 16.38 GB。它没有存成一个文件，而是切成了 5 个，叫 `model-00001-of-00005.safetensors` 到 `model-00005-of-00005.safetensors`。

每一片都是一个完整的 safetensors 文件，有自己的 8 B 长度、自己的目录、自己的数据。那要找的矩阵在哪一片？文件夹里另有一张对照表 `model.safetensors.index.json`，399 个矩阵，每个后面写着它在哪一片。摘两个（同样为了好读加了换行）：

```
"model.layers.7.self_attn.q_proj.weight":
  "model-00001-of-00005.safetensors",
"model.layers.7.self_attn.o_proj.weight":
  "model-00002-of-00005.safetensors",
```

同是第 7 层的矩阵，`q_proj` 在第 1 片，`o_proj` 却在第 2 片。看图里每一片的大小就明白了：每片最多装 4 GB，再放一个矩阵就要超过时，换到下一片，不管这一层有没有装完：

<figure class="fig">
<svg viewBox="0 0 480 222" role="img" aria-label="Qwen3-8B 的 5 个分片各装了哪些层">
<rect x="56.0" y="8.0" width="342.0" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.28"/><rect x="56.0" y="52.0" width="341.7" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.28"/><rect x="56.0" y="96.0" width="338.9" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.28"/><rect x="56.0" y="140.0" width="272.8" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.28"/><rect x="56.0" y="184.0" width="106.5" height="32.0" rx="3" style="fill:var(--accent);fill-opacity:0.28"/><rect x="393.7" y="8.0" width="4.3" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.75"/><rect x="56.0" y="52.0" width="28.7" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.75"/><rect x="381.9" y="52.0" width="15.8" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.75"/><rect x="56.0" y="96.0" width="17.2" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.75"/><rect x="370.5" y="96.0" width="24.4" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.75"/><rect x="56.0" y="140.0" width="8.6" height="32.0" rx="2" style="fill:var(--warn);fill-opacity:0.75"/><text x="6.0" y="30.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 1 片</text><text x="227.0" y="29.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">embed、第 0–6 层</text><text x="474.0" y="29.0" font-size="14" text-anchor="end" style="fill:var(--muted)">4.00 GB</text><text x="6.0" y="74.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 2 片</text><text x="226.9" y="73.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 8–16 层</text><text x="474.0" y="73.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3.99 GB</text><text x="6.0" y="118.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 3 片</text><text x="225.4" y="117.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 18–26 层</text><text x="474.0" y="117.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3.96 GB</text><text x="6.0" y="162.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 4 片</text><text x="192.4" y="161.0" font-size="14" text-anchor="middle" style="fill:var(--fg)">第 28–35 层、norm</text><text x="474.0" y="161.0" font-size="14" text-anchor="end" style="fill:var(--muted)">3.19 GB</text><text x="6.0" y="206.0" font-size="15" text-anchor="start" style="fill:var(--fg)">第 5 片</text><text x="66.0" y="205.0" font-size="14" text-anchor="start" style="fill:var(--fg)">lm_head</text><text x="474.0" y="205.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1.24 GB</text>
</svg>
<figcaption>图 11　Qwen3-8B 的 5 个文件（层从 0 数）。橙色是被切开的层：第 7、17、27 层，一部分矩阵在上一片，剩下的在下一片。</figcaption>
</figure>

照样能对账。5 个文件加起来 16,381,516,776 B，减去 5 份目录共 46,016 B，再减去 5 个 8 B 的长度，剩 16,381,470,720 B，正好是 8,190,735,360 的 2 倍。

切开的好处是下载时断了，只要重下那一片；也可以几片同时下、同时读。坏处是一片都不能少，少了一片，对照表里就有一批矩阵找不到。

## 第十二步：GGUF：全部装进一个文件

在自己电脑上跑模型，更常见的是另一种格式：不是文件夹，而是一个 `.gguf` 文件。llama.cpp 和建在它上面的软件用的就是它。

思路和 safetensors 一样，先目录，后数据。不同的是，它把 config、词表、对话模板也写进了开头。拿 Qwen3-0.6B 的一个 Q4_K_M 文件来看，这是 unsloth 转好放在 Hugging Face 上的（Qwen 官方只放了 Q8_0）。开头摘几行：

```
qwen3.block_count              28
qwen3.embedding_length         1024
qwen3.attention.head_count_kv  8
tokenizer.ggml.tokens          151936 项
tokenizer.ggml.merges          151387 项
tokenizer.chat_template        一段文字
```

都是刚才在别的文件里见过的数，只是换了名字。（词表这里写 151,936 项，因为它把没用到的 267 行也各起了一个占位的名字，和矩阵的行数对齐。）

<figure class="fig">
<svg viewBox="0 0 480 280" role="img" aria-label="文件夹里的几个文件装进一个 GGUF 文件">
<text x="84.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">原来的文件夹</text><text x="350.0" y="20.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">一个 .gguf 文件</text><rect x="8.0" y="44.0" width="152.0" height="32.0" rx="5" style="fill:var(--ok);fill-opacity:0.22"/><text x="84.0" y="65.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">config.json</text><rect x="8.0" y="86.0" width="152.0" height="32.0" rx="5" style="fill:var(--muted);fill-opacity:0.22"/><text x="84.0" y="107.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">tokenizer.json</text><rect x="8.0" y="128.0" width="152.0" height="32.0" rx="5" style="fill:var(--muted);fill-opacity:0.22"/><text x="84.0" y="149.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">对话模板</text><rect x="8.0" y="170.0" width="152.0" height="32.0" rx="5" style="fill:var(--ok);fill-opacity:0.22"/><text x="84.0" y="191.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">权重的目录</text><rect x="8.0" y="222.0" width="152.0" height="32.0" rx="5" style="fill:var(--accent);fill-opacity:0.22"/><text x="84.0" y="243.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">权重的数据</text><rect x="226.0" y="34.0" width="248.0" height="26.0" rx="3" style="fill:var(--muted);fill-opacity:0.22"/><text x="234.0" y="52.0" font-size="14" text-anchor="start" style="fill:var(--fg)">GGUF、版本、有几项</text><text x="467.0" y="52.0" font-size="14" text-anchor="end" style="fill:var(--muted)">24 B</text><rect x="226.0" y="62.0" width="248.0" height="30.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="234.0" y="82.0" font-size="14" text-anchor="start" style="fill:var(--fg)">参数表：28 层、1024 …</text><text x="467.0" y="82.0" font-size="14" text-anchor="end" style="fill:var(--muted)">1.3 KB</text><rect x="226.0" y="94.0" width="248.0" height="38.0" rx="3" style="fill:var(--muted);fill-opacity:0.22"/><text x="234.0" y="118.0" font-size="14" text-anchor="start" style="fill:var(--fg)">词表和合并规则</text><text x="467.0" y="118.0" font-size="14" text-anchor="end" style="fill:var(--muted)">5.93 MB</text><rect x="226.0" y="134.0" width="248.0" height="30.0" rx="3" style="fill:var(--muted);fill-opacity:0.22"/><text x="234.0" y="154.0" font-size="14" text-anchor="start" style="fill:var(--fg)">对话模板</text><text x="467.0" y="154.0" font-size="14" text-anchor="end" style="fill:var(--muted)">4.9 KB</text><rect x="226.0" y="166.0" width="248.0" height="30.0" rx="3" style="fill:var(--ok);fill-opacity:0.22"/><text x="234.0" y="186.0" font-size="14" text-anchor="start" style="fill:var(--fg)">310 个矩阵的目录</text><text x="467.0" y="186.0" font-size="14" text-anchor="end" style="fill:var(--muted)">18.3 KB</text><rect x="226.0" y="198.0" width="248.0" height="74.0" rx="3" style="fill:var(--accent);fill-opacity:0.22"/><text x="234.0" y="240.0" font-size="14" text-anchor="start" style="fill:var(--fg)">权重（已压成 4 位、6 位）</text><text x="467.0" y="240.0" font-size="14" text-anchor="end" style="fill:var(--muted)">390.8 MB</text><line x1="163.0" y1="60.0" x2="214.3" y2="74.8" style="stroke:var(--ok);stroke-width:1.8"/><path d="M222.0 77.0 L216.0 71.7 L214.1 78.3 z" style="fill:var(--ok)"/><line x1="163.0" y1="102.0" x2="214.1" y2="111.5" style="stroke:var(--muted);stroke-width:1.8"/><path d="M222.0 113.0 L215.6 108.3 L214.3 115.1 z" style="fill:var(--muted)"/><line x1="163.0" y1="144.0" x2="214.0" y2="148.3" style="stroke:var(--muted);stroke-width:1.8"/><path d="M222.0 149.0 L215.1 144.9 L214.5 151.9 z" style="fill:var(--muted)"/><line x1="163.0" y1="186.0" x2="214.0" y2="181.7" style="stroke:var(--ok);stroke-width:1.8"/><path d="M222.0 181.0 L214.5 178.1 L215.1 185.1 z" style="fill:var(--ok)"/><line x1="163.0" y1="238.0" x2="214.0" y2="235.4" style="stroke:var(--accent);stroke-width:1.8"/><path d="M222.0 235.0 L214.6 231.9 L215.0 238.8 z" style="fill:var(--accent)"/>
</svg>
<figcaption>图 12　Qwen3-0.6B 的 Q4_K_M。左边这几样东西，都搬进了右边一个文件。右边的高度没按大小画，数字是真实大小。</figcaption>
</figure>

图里的矩阵是 310 个，比 safetensors 的 311 个少 1 个。少的就是第八步那张重复的 `lm_head`：既然出口用的是入口那张表，这里就只存一份。

开头一共 5.95 MB，比 safetensors 的 35,552 B 大得多，因为词表和合并规则占了 5.93 MB。

矩阵的名字也短了，`model.layers.0.self_attn.q_proj.weight` 在这里叫 `blk.0.attn_q.weight`，意思一样。

## 第十三步：Q4_K_M 这个名字怎么读

模型量化那一讲讲过 Q4_K：每 256 个权重合成一大组，编号、scale、起点全算上，平均每个权重 4.5 位。名字拆开是三段：

- **Q4**：主要用 4 位。
- **K**：用的是那种大组套小组的压法。
- **M**：一个文件里混着用几种格式。S、M、L 是混法的档位，从小到大，越往后，留给关键矩阵的位数越多。

M 到底怎么混？哪几个矩阵多给几位，是 llama.cpp 里定好的配方。目录里每个矩阵都写着自己的格式，画出来就清楚了：

<figure class="fig">
<svg viewBox="0 0 480 249" role="img" aria-label="Q4_K_M 文件里每一层每个矩阵用的格式">
<text x="54.0" y="21.0" font-size="15" text-anchor="end" style="fill:var(--fg)">词表</text><rect x="62.0" y="6.0" width="407.3" height="20.0" rx="3" style="fill:var(--accent);fill-opacity:0.92"/><text x="54.0" y="52.5" font-size="15" text-anchor="end" style="fill:var(--fg)">q</text><rect x="62.0" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="76.6" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="91.2" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="105.8" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="120.4" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="135.0" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="149.6" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="164.2" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="178.8" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="193.4" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="208.0" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="222.6" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="237.2" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="251.8" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="266.4" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="281.0" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="295.6" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="310.2" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="324.8" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="339.4" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="354.0" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="368.6" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="383.2" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="397.8" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="412.4" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="427.0" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="441.6" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="456.2" y="38.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><text x="54.0" y="75.5" font-size="15" text-anchor="end" style="fill:var(--fg)">k</text><rect x="62.0" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="76.6" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="91.2" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="105.8" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="120.4" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="135.0" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="149.6" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="164.2" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="178.8" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="193.4" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="208.0" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="222.6" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="237.2" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="251.8" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="266.4" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="281.0" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="295.6" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="310.2" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="324.8" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="339.4" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="354.0" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="368.6" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="383.2" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="397.8" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="412.4" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="427.0" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="441.6" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="456.2" y="61.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><text x="54.0" y="98.5" font-size="15" text-anchor="end" style="fill:var(--fg)">v</text><rect x="62.0" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="76.6" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="91.2" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="105.8" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="120.4" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="135.0" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="149.6" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="164.2" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="178.8" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="193.4" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="208.0" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="222.6" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="237.2" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="251.8" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="266.4" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="281.0" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="295.6" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="310.2" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="324.8" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="339.4" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="354.0" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="368.6" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="383.2" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="397.8" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="412.4" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="427.0" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="441.6" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="456.2" y="84.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><text x="54.0" y="121.5" font-size="15" text-anchor="end" style="fill:var(--fg)">o</text><rect x="62.0" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="76.6" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="91.2" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="105.8" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="120.4" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="135.0" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="149.6" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="164.2" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="178.8" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="193.4" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="208.0" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="222.6" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="237.2" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="251.8" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="266.4" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="281.0" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="295.6" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="310.2" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="324.8" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="339.4" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="354.0" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="368.6" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="383.2" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="397.8" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="412.4" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="427.0" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="441.6" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="456.2" y="107.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><text x="54.0" y="144.5" font-size="15" text-anchor="end" style="fill:var(--fg)">gate</text><rect x="62.0" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="76.6" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="91.2" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="105.8" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="120.4" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="135.0" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="149.6" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="164.2" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="178.8" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="193.4" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="208.0" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="222.6" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="237.2" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="251.8" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="266.4" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="281.0" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="295.6" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="310.2" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="324.8" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="339.4" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="354.0" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="368.6" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="383.2" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="397.8" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="412.4" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="427.0" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="441.6" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="456.2" y="130.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><text x="54.0" y="167.5" font-size="15" text-anchor="end" style="fill:var(--fg)">up</text><rect x="62.0" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="76.6" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="91.2" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="105.8" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="120.4" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="135.0" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="149.6" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="164.2" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="178.8" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="193.4" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="208.0" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="222.6" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="237.2" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="251.8" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="266.4" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="281.0" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="295.6" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="310.2" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="324.8" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="339.4" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="354.0" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="368.6" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="383.2" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="397.8" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="412.4" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="427.0" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="441.6" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="456.2" y="153.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><text x="54.0" y="190.5" font-size="15" text-anchor="end" style="fill:var(--fg)">down</text><rect x="62.0" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="76.6" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="91.2" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="105.8" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="120.4" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="135.0" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="149.6" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="164.2" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="178.8" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="193.4" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="208.0" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="222.6" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="237.2" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="251.8" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="266.4" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="281.0" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="295.6" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="310.2" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="324.8" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="339.4" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="354.0" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="368.6" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="383.2" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><rect x="397.8" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="412.4" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="427.0" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="441.6" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><rect x="456.2" y="176.0" width="13.1" height="19.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><text x="62.0" y="213.0" font-size="14" text-anchor="start" style="fill:var(--muted)">第 0 层</text><text x="469.3" y="213.0" font-size="14" text-anchor="end" style="fill:var(--muted)">第 27 层</text><rect x="140.0" y="225.0" width="18.0" height="16.0" rx="2" style="fill:var(--accent);fill-opacity:0.92"/><text x="164.0" y="238.0" font-size="15" text-anchor="start" style="fill:var(--fg)">Q6_K</text><rect x="250.0" y="225.0" width="18.0" height="16.0" rx="2" style="fill:var(--accent);fill-opacity:0.24"/><text x="274.0" y="238.0" font-size="15" text-anchor="start" style="fill:var(--fg)">Q4_K</text>
</svg>
<figcaption>图 13　一格是一个矩阵。大多数是 4 位的 Q4_K；实心蓝格是 6 位的 Q6_K：整张词表，再加 14 层里的 v 和 down。</figcaption>
</figure>

28 层里有 14 层的 v 和 down 用了 6 位，就是量化那一讲说的「一半的层」。词表也是 6 位：那一讲说最后的输出投影用 6 位，而这个模型的出口和入口是同一张表，所以整张词表都跟着用 6 位。

按格式把目录加一遍：

| 格式（每个参数几位） | 参数个数 | 占多少 B |
| --- | --- | --- |
| Q4_K（4.5） | 381,681,664 | 214,695,936 |
| Q6_K（6.5625） | 214,302,720 | 175,795,200 |
| FP32（32） | 65,536 | 262,144 |
| 合计 | 596,049,920 | 390,753,280 |

FP32 的是归一化的系数，本来就没几个，干脆不压。加上开头的 5,952,192 B，是 396,705,472 B，和真文件一个字节不差。

平均下来，每个参数是：

$$
\frac{ 390{,}753{,}280 \times 8 }{ 596{,}049{,}920 } = 5.24\ \text{位}
$$

量化那一讲说 Llama-3.1-8B 的 Q4_K_M 平均是 4.89 位，这里怎么多了？单算 28 层，平均是 4.78 位，和 Llama 差不多。多出来的是词表：它用 6 位，在这个小模型里又占了 26% 的参数，把平均数拉高了。**同一个名字说的是同一套混法，平均几位还要看模型。**

别的名字照样读。同一个模型，同一个发布者：

| 名字 | 文件大小 | 平均每个参数 |
| --- | --- | --- |
| Q8_0 | 639 MB | 8.50 位 |
| Q6_K | 495 MB | 6.57 位 |
| Q5_K_M | 444 MB | 5.88 位 |
| Q4_K_M | 397 MB | 5.24 位 |
| Q4_K_S | 383 MB | 5.06 位 |
| Q2_K | 296 MB | 3.90 位 |

Q8_0 没有 K，是更早的压法，不套大组。每 32 个权重一组，每组只配一个 16 位的 scale，所以是 $8 + 16 \div 32 = 8.5$ 位。末尾的 0 说的就是「只有 scale，没有起点」。

<details class="pause"><summary>停一下：不下载，先估一下 Qwen3-8B 的 Q4_K_M 文件有多大。</summary>

它有 8,190,735,360 个参数。先借用量化那一讲的平均 4.89 位：

$$
\begin{aligned}
& 8.19 \times 10^9 \times 4.89 \div 8 \\
& \quad \approx 5.01 \times 10^9\ \text{B}
\end{aligned}
$$

约 5.01 GB。Qwen 官方放出来的那个文件是 5,027,783,488 B，5.03 GB，只差 21 MB。

所以看名字和参数个数，就能估出它要多少显存。模型本身放得下以后，别忘了再给第八步算的 KV cache 留地方。

</details>

## 第十四步：旧格式为什么不安全

早几年的模型，权重文件叫 `pytorch_model.bin`，或者以 `.pt`、`.pth` 结尾。里面用的是 Python 的 **pickle**。它存的不只是数，还有**一串指令**，写着怎样一步步把原来的东西重新造出来。读文件，就是照着指令做一遍。

指令里有一条是「调用这个函数」。亲手试一下，让它调用 `print`：

```python
import pickle

class Demo:
    # 告诉 pickle：读回来时，去调用 print
    def __reduce__(self):
        text = "读文件的时候，我被执行了"
        return (print, (text,))

data = pickle.dumps(Demo())  # 存成一串字节
pickle.loads(data)           # 读
```

我们没有写「运行」，只写了「读」。屏幕上却出现了：

```
读文件的时候，我被执行了
```

这里只是打印一行字。可是存文件的人写的是哪个函数，读文件的电脑就调用哪个函数。Python 的官方文档因此专门警告：只读取你信得过的 pickle 数据，因为有人可以造出一份，在读取时执行任意代码。

<figure class="fig">
<svg viewBox="0 0 480 212" role="img" aria-label="pickle 和 safetensors 的读法对比">
<text x="118.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--warn)">旧格式（pickle）</text><text x="362.0" y="22.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--accent)">safetensors</text><rect x="12.0" y="34.0" width="212.0" height="34.0" rx="6" style="fill:var(--warn);fill-opacity:0.22"/><text x="118.0" y="56.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">找到函数 print</text><line x1="118.0" y1="69.0" x2="118.0" y2="73.0" style="stroke:var(--muted);stroke-width:1.4"/><path d="M118.0 79.0 L120.6 73.6 L115.4 73.6 z" style="fill:var(--muted)"/><rect x="12.0" y="80.0" width="212.0" height="34.0" rx="6" style="fill:var(--warn);fill-opacity:0.22"/><text x="118.0" y="102.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">准备参数</text><line x1="118.0" y1="115.0" x2="118.0" y2="119.0" style="stroke:var(--muted);stroke-width:1.4"/><path d="M118.0 125.0 L120.6 119.6 L115.4 119.6 z" style="fill:var(--muted)"/><rect x="12.0" y="126.0" width="212.0" height="34.0" rx="6" style="fill:var(--warn);fill-opacity:0.8"/><text x="118.0" y="148.0" font-size="15" text-anchor="middle" font-weight="600" style="fill:var(--bg)">调用它</text><line x1="118.0" y1="161.0" x2="118.0" y2="165.0" style="stroke:var(--muted);stroke-width:1.4"/><path d="M118.0 171.0 L120.6 165.6 L115.4 165.6 z" style="fill:var(--muted)"/><rect x="12.0" y="172.0" width="212.0" height="34.0" rx="6" style="fill:var(--warn);fill-opacity:0.22"/><text x="118.0" y="194.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">接着做下一条</text><rect x="246.0" y="34.0" width="230.0" height="34.0" rx="6" style="fill:var(--warn);fill-opacity:0.22"/><text x="361.0" y="56.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">读 8 B：目录多长</text><line x1="361.0" y1="69.0" x2="361.0" y2="73.0" style="stroke:var(--muted);stroke-width:1.4"/><path d="M361.0 79.0 L363.6 73.6 L358.4 73.6 z" style="fill:var(--muted)"/><rect x="246.0" y="80.0" width="230.0" height="34.0" rx="6" style="fill:var(--ok);fill-opacity:0.22"/><text x="361.0" y="102.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">读目录：名字、形状、位置</text><line x1="361.0" y1="115.0" x2="361.0" y2="119.0" style="stroke:var(--muted);stroke-width:1.4"/><path d="M361.0 125.0 L363.6 119.6 L358.4 119.6 z" style="fill:var(--muted)"/><rect x="246.0" y="126.0" width="230.0" height="34.0" rx="6" style="fill:var(--accent);fill-opacity:0.22"/><text x="361.0" y="148.0" font-size="15" text-anchor="middle" style="fill:var(--fg)">把字节搬进内存</text><text x="361.0" y="194.0" font-size="15" text-anchor="middle" style="fill:var(--muted)">没有「调用」这一步</text>
</svg>
<figcaption>图 14　左边是照着文件里的指令一条条做，实心橙色那条就是在运行代码。右边三步都只是搬数。</figcaption>
</figure>

safetensors 就是为了去掉这一步而设计的。回想第五步，读它只做三件事：读 8 个字节的长度，读目录，搬数据。目录里只能写名字、格式、形状、位置和几句附注，没有地方写「去调用某个函数」。

旧格式也在补救。PyTorch 从 2.6 版起，读这类文件默认只允许重建权重需要的那几种东西，但它的文档同时说明，这样只是缩小了风险，没有完全消除。所以两种都有时，选 safetensors。

还有一种情况要留意：有些模型的文件夹里带着 `.py` 文件，加载时要你写上 `trust_remote_code=True`。这等于同意在自己的电脑上运行别人写的程序，写之前先看看那几个文件。

<details class="pause"><summary>停一下：有人把 safetensors 文件里的几个权重偷偷改了，读的时候发现得了吗？</summary>

发现不了。格式只检查目录和数据对不对得上，不检查数值本身。改过的文件照样读得出来，也不会执行什么代码，只是模型的表现可能变了。

要确认文件没被动过，用的是 Git 那一讲的办法：算指纹。Hugging Face 给每个大文件都列出了一个指纹（用的算法叫 SHA-256），下载完自己算一遍，两边一样，就说明一个字节都没变。

</details>

## 合起来：一句话从头走到尾

你打了一句「上海现在天气怎么样？」，每个文件在这时候各干什么：

| 步骤 | 用到的文件 | 得到什么 |
| --- | --- | --- |
| 搭架子 | `config.json` | 每个矩阵的形状 |
| 填数 | `model.safetensors` | 596,049,920 个参数 |
| 套模板 | `tokenizer_config.json` | 带标记的一段文字 |
| 切成 token | `tokenizer.json` | 13 个编号 |
| 抽下一个 | `generation_config.json` | 1 个编号 |
| 变回文字 | `tokenizer.json` | 屏幕上的字 |

前两步只在启动时做一次，后面四步每次对话都要做，其中最后两步每写一个 token 做一次。

## 实验里讲了什么

1. **82 个字节。** 点任意一个字节，看它属于长度、目录还是哪个权重；改掉一个字节，看程序会在哪一步发现，还是根本发现不了。
2. **自己做一个文件。** 改矩阵里的数，换格式，当场生成文件并读回来，还可以下载到电脑上。
3. **打开真文件的目录。** 内置 Qwen3-0.6B 的 safetensors 和 GGUF，也可以选本机的文件，只在浏览器里读开头，列出所有矩阵。
4. **config 计算器。** 改层数、头数、词表，看参数个数、文件大小、KV cache 怎么变，和 4 个公开模型的真文件对账。
5. **故意配错。** 换一份词表，看同一串编号变成什么字；换一套对话模板，看标记怎么碎掉。
6. **GGUF 的混法。** 在 7 种压法之间切换，看每一层用了几位，按格式加起来和真文件对账。

## 和前后两讲的关系

上一讲讲权重怎么压到 4 位，这一讲看压好的文件里装了什么、Q4_K_M 这个名字怎么读，也把 Token、多头注意力、MLP 几讲数出来的参数，在一个真的文件夹里对上了账。

下一讲推理服务，从「权重 16.06 GB」这样的数开始。现在你知道它是怎么来的：config 里的几个数，乘上每个数占几个字节。

## 延伸阅读

- safetensors 的格式说明：仓库 `huggingface/safetensors` 的 README，Format 一节
- GGUF 的格式说明：仓库 `ggml-org/ggml` 的 `docs/gguf.md`
- Qwen3-0.6B 的文件夹：`huggingface.co/Qwen/Qwen3-0.6B/tree/main`
- Python 文档 `pickle` 一页开头的警告；PyTorch 文档 *Serialization semantics* 里 `weights_only` 一节
- Hugging Face 文档 *Pickle Scanning*：为什么读 pickle 会执行代码
