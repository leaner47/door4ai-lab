import { writeFileSync, readFileSync, existsSync } from "node:fs";
import { k, TOY } from "./common.mjs";
import { kitScript } from "./scripts/inline-kit.mjs";
import { fig1, F1_LIVE } from "./fig1.mjs";

const figs = {};
figs.f1 = fig1();
const opt = async (name) => (existsSync(`./${name}.mjs`) ? await import(`./${name}.mjs`) : null);
const m23 = await opt("sec23"), m4 = await opt("sec4"), m5 = await opt("sec5"), m6 = await opt("sec6");

const light = k.ISO_CSS.match(/\.iso\[data-theme="light"\]\{([^}]*)\}/)[1];
const CSS = `
${k.ISO_CSS}
@media (prefers-color-scheme: light){:root:not([data-theme="dark"]) .iso{${light}}}
:root[data-theme="light"] .iso{${light}}
.iso{--anatomy-page:#000;--anatomy-card:#111214;--anatomy-paper:#111214;
  --bg:#000;--paper:#111214;--fg:#e8e6df;--muted:#9aa1ab;--line:#333941;--accent:#6f9cf0;--accent-soft:#23334f;--warn:#f08a56;--ok:#5ec48f;--chip:#1a1b1f;
  --hA1:#6f9cf0;--hA2:#3c63ab;--hA3:#c3d6fb;--hW1:#f08a56;--hW2:#a8562f;--hW3:#ffcdb3;--hO1:#5ec48f;--hO2:#347a58;--hO3:#bdeed5;--hM1:#8b919b;--hM2:#5a6069;--hM3:#d5d8dc}
@media (prefers-color-scheme: light){:root:not([data-theme="dark"]) .iso{--anatomy-page:#f7f3ea;--anatomy-card:#fffdf8;--anatomy-paper:#fffdf8;
  --bg:#f7f3ea;--paper:#fffdf8;--fg:#1d2126;--muted:#5f6670;--line:#d9d6cd;--accent:#1f5fd1;--accent-soft:#dfe8fb;--warn:#c2541b;--ok:#2a8a5c;--chip:#f1ebdd;
  --hA1:#7da4ee;--hA2:#3f74d6;--hA3:#153f91;--hW1:#ee9d72;--hW2:#cb6a3a;--hW3:#7d3310;--hO1:#7cc9a4;--hO2:#449b73;--hO3:#17593a;--hM1:#b9bcc2;--hM2:#878d96;--hM3:#3a3f46}}
:root[data-theme="light"] .iso{--anatomy-page:#f7f3ea;--anatomy-card:#fffdf8;--anatomy-paper:#fffdf8;
  --bg:#f7f3ea;--paper:#fffdf8;--fg:#1d2126;--muted:#5f6670;--line:#d9d6cd;--accent:#1f5fd1;--accent-soft:#dfe8fb;--warn:#c2541b;--ok:#2a8a5c;--chip:#f1ebdd;
  --hA1:#7da4ee;--hA2:#3f74d6;--hA3:#153f91;--hW1:#ee9d72;--hW2:#cb6a3a;--hW3:#7d3310;--hO1:#7cc9a4;--hO2:#449b73;--hO3:#17593a;--hM1:#b9bcc2;--hM2:#878d96;--hM3:#3a3f46}
*{box-sizing:border-box}
html{color-scheme:dark light}
body{margin:0;background:var(--bg);color:var(--fg);
  --sans:"Times New Roman",Times,"PingFang SC","Heiti SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif;font:17px/1.8 var(--sans);-webkit-font-smoothing:antialiased}
main{margin:40px clamp(18px,9vw - 16px,200px) 120px}
h1{font-size:clamp(28px,5vw,40px);line-height:1.2;margin:8px 0 12px;font-weight:700;text-wrap:balance}
.eyebrow{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
h2{font-size:22px;margin:72px 0 6px;font-weight:700;text-wrap:balance}
h2 .n{color:var(--accent);margin-right:10px;font-weight:600;font-size:18px}
h3{font-size:17px;margin:28px 0 4px}
p{margin:12px 0}
ul{padding-left:1.2em;margin:12px 0}
p code,li code{font-size:.88em;background:var(--accent-soft);padding:1px 5px;border-radius:3px}
.cA{color:var(--accent)}.cW{color:var(--warn)}.cO{color:var(--ok)}.cM{color:var(--muted)}
.eq{margin:14px 0;overflow-x:auto;overflow-y:hidden;padding:4px 0}.eq .katex-display{margin:0}.katex{font-size:1.08em}.eq .katex-display>.katex{font-size:1.15em}
figure.chart{margin:18px auto;max-width:760px}figure.chart svg{display:block;width:100%;height:auto}figure.chart svg text{font-family:var(--sans)}
.lede{color:var(--muted);margin:0}
em{color:var(--accent);font-style:normal}
b{font-weight:600}
.toc{display:flex;flex-wrap:wrap;gap:8px;margin:22px 0 8px;padding:0;list-style:none}
.toc a{display:inline-block;padding:4px 12px;border:1px solid var(--line);border-radius:999px;color:var(--fg);text-decoration:none;font-size:14px;background:var(--paper)}
.toc a:hover{border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:18px 0}
.tile{background:var(--paper);border:1px solid var(--line);padding:12px 14px;border-radius:10px}
.tile .w{font-size:13px;color:var(--muted)}
.tile .t{font-size:17px;font-weight:600;margin:2px 0}
.tile .d{font-size:14px;line-height:1.6}
.controls{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;margin:18px 0 12px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:999px;overflow:hidden;background:var(--paper)}
.seg button{font:inherit;font-size:14px;color:var(--muted);background:none;border:0;padding:6px 14px;cursor:pointer}
.seg button[aria-pressed="true"]{background:var(--accent);color:#fff}
button:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.btn{font:inherit;font-size:14px;color:var(--fg);background:var(--paper);border:1px solid var(--line);border-radius:999px;padding:6px 14px;cursor:pointer}
.btn:hover{border-color:var(--accent)}
.slider{display:flex;align-items:center;gap:12px;flex:1 1 280px;font-size:15px}
.slider input{flex:1;min-width:80px;accent-color:var(--accent)}
.controls.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:12px 36px}.controls.two .seg{justify-self:start}
.slider output{min-width:76px;text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
.presets{display:flex;flex-wrap:wrap;gap:6px;flex:1 1 100%}
.presets button{font:inherit;font-size:13px;padding:3px 10px;border-radius:999px;border:1px solid var(--line);background:var(--chip);color:var(--fg);cursor:pointer}
.presets button[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:#fff}
.race{margin:14px 0 4px;display:grid;grid-template-columns:52px 1fr 92px;gap:8px 12px;align-items:center;font-size:14px}
.race .bar{height:10px;border-radius:6px;background:var(--chip);overflow:hidden;border:1px solid var(--line)}
.race .bar i{display:block;height:100%;transform-origin:left;transform:scaleX(0)}
.race .bA{background:var(--accent)}.race .bW{background:var(--warn)}.race .bO{background:var(--ok)}
.race .v{text-align:right;font-variant-numeric:tabular-nums;color:var(--fg)}.race .v.warn{color:var(--warn)}
.readrow{display:flex;flex-wrap:wrap;gap:14px 36px;margin:16px 0;align-items:flex-end}
.big{font-size:28px;font-weight:600;font-variant-numeric:tabular-nums;line-height:1.1}
.big.warn{color:var(--warn)}.big.cO{color:var(--ok)}.big.mid{font-size:20px;line-height:1.3}
.lab-of{font-size:13px;color:var(--muted)}
.note{padding:12px 16px;margin:18px 0 0;background:var(--paper);border-radius:12px;font-size:15.5px}
.cmp{width:100%;border-collapse:collapse;font-size:14.5px;margin:16px 0;background:var(--paper)}
.cmp th,.cmp td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
.cmp th{font-weight:600;background:var(--chip)}
.cmp tbody th{white-space:nowrap}
.tablewrap{overflow-x:auto}
.iso-figure{margin:10px 0 0}
[data-part="bus"]{stroke-dasharray:2 6;animation:flow .7s linear infinite}
@keyframes flow{to{stroke-dashoffset:-8}}
@media (prefers-reduced-motion: reduce){[data-part="bus"]{animation:none}}
.iso{--hot-top:var(--hA1);--hot-side:var(--hA2);--hot-edge:var(--hA3)}
[data-core="gpu"],[data-vram],[data-part="gpu"],[data-unit="gpu"]{--hot-top:var(--hW1);--hot-side:var(--hW2);--hot-edge:var(--hW3)}
[data-mem],[data-slot]{--hot-top:var(--hO1);--hot-side:var(--hO2);--hot-edge:var(--hO3)}
[data-part="ssd"]{--hot-top:var(--hM1);--hot-side:var(--hM2);--hot-edge:var(--hM3)}
[data-hot] .iso-solid[data-lit]>.iso-top,[data-hot].iso-solid[data-lit]>.iso-top{fill:var(--hot-top)}
[data-hot] .iso-solid[data-lit]>.iso-shade,[data-hot].iso-solid[data-lit]>.iso-shade{fill:var(--hot-side)}
[data-hot] .iso-solid[data-lit]>.iso-edge,[data-hot].iso-solid[data-lit]>.iso-edge{stroke:var(--hot-edge)}
[data-hot] .iso-solid>.iso-top,[data-hot] .iso-solid>.iso-shade{transition:fill .25s}
.iso-plate{padding:46px 14px}
.iso-stage{outline:none}
.iso-legend{font-size:14px;line-height:1.6;color:var(--muted)}
.apps{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0;min-height:30px}
.app{font-size:13px;padding:3px 10px;border-radius:6px;background:var(--chip);border:1px solid var(--line)}
.app b{font-family:ui-monospace,"SF Mono",Menlo,monospace;font-weight:600;margin-right:4px}
.cmp td[data-col].on,.cmp th[data-col].on{background:color-mix(in srgb,var(--accent) 12%,var(--paper))}
.foot{margin-top:72px}
@media (max-width:520px){.iso-plate{padding:40px 6px}.race{grid-template-columns:44px 1fr 80px}h2{margin-top:56px}}
`;

const sec = (id, n, title, html) => `<section id="${id}"><h2><span class="n">${n}</span>${title}</h2>${html}</section>`;

const intro = `
<header class="lab-intro"><div class="eyebrow">CPU · GPU · 内存 · 显存 · Docker · 服务器</div>
<h1>电脑里到底有什么</h1>
<p class="lede">七个实验，从一颗芯片看到一间机房。每张图都是一台可以动手的小机器；硬件的数字来自公开规格，算式当场计算。</p></header>
<ul class="toc">
  <li><a href="#kitchen">零件和单位</a></li><li><a href="#cpu-gpu">CPU 与 GPU</a></li><li><a href="#memory">内存与显存</a></li>
  <li><a href="#unified">统一内存</a></li><li><a href="#docker">Docker</a></li><li><a href="#server">服务器</a></li><li><a href="#yours">换成你的电脑</a></li>
</ul>`;

const kitchen = sec("kitchen", "00", "先认零件，再认单位", `
<p>把电脑想成一间餐厅后厨，每个零件都能找到对应的角色。颜色后面一直不变：<b class="cA">蓝色是 CPU 和内存</b>，<b class="cW">橙色是 GPU 和显存</b>。</p>
<div class="grid">
  <div class="tile"><div class="w">CPU · 中央处理器</div><div class="t cA">几位大厨</div><div class="d">人少，每个都很能干，什么复杂的菜都会做，会随机应变。</div></div>
  <div class="tile"><div class="w">GPU · 图形处理器</div><div class="t cW">上万个帮厨</div><div class="d">每个只会简单动作，但人多，同时开工快得惊人。</div></div>
  <div class="tile"><div class="w">内存 RAM</div><div class="t cA">大厨的操作台</div><div class="d">正在做的菜放这里，拿取快；一断电台面就清空。</div></div>
  <div class="tile"><div class="w">显存 VRAM</div><div class="t cW">帮厨们的操作台</div><div class="d">就在 GPU 旁边，最快，但面积小。</div></div>
  <div class="tile"><div class="w">硬盘 SSD</div><div class="t">仓库</div><div class="d">容量大，断电不丢，但取一趟东西慢得多。</div></div>
</div>
<p>再认三个单位：</p>
<ul>
  <li><b>字节（B）</b>：8 个 0 或 1 连在一起，是存东西的基本单位。</li>
  <li><b>GB</b>：十亿字节，用来说一个东西有多大。</li>
  <li><b>GB/s</b>：每秒能搬多少 GB，用来说一条通道有多快。</li>
</ul>
<p>整页用同一个例子：一个 AI 模型，里面是 80 亿个数，叫参数，每个占 2 字节：</p>
<div class="eq">\\[ 8\\times10^9\\times2\\ \\text{B}=16\\times10^9\\ \\text{B}=16\\ \\text{GB} \\]</div>
<p>模型写字的单位叫 token，大约是一个词或一两个汉字。<b>它每写一个 token，就要把 80 亿个参数全部读一遍，每个参数做一次「乘一下、加一下」。</b>下面的实验就是看：这件事由谁来做，数放在哪里，各要多久。</p>`);

const s1 = sec("cpu-gpu", "01", "CPU 与 GPU：几个快手，一万个慢手", `
<p>这一格只看<b>算</b>。同样是 80 亿次「乘一下、加一下」，交给两颗芯片，谁先做完？图里是去掉外壳的两颗芯片：左边 CPU（Ryzen 7 9700X）有 8 个大核心，每秒 ${TOY.cpu.ghz * 10} 亿拍；右边 GPU（RTX 4090）有 128 组小核心，每组 128 个，一共 16,384 个，每秒 ${TOY.gpu.ghz * 10} 亿拍。</p>
<p>怎么玩：两个按钮是两种活，各点一次。</p>
<ul>
  <li><b>互不相干</b>：80 亿次计算谁先谁后都行，可以分给所有核心一起做。</li>
  <li><b>接力</b>：每一次都要用上一次的结果，只能一个核心从头做到尾，其他核心帮不上忙。</li>
</ul>
<p>先看图里有多少核心亮着，再看下面两条进度条谁先到头。</p>
<div class="controls"><span class="seg" role="group" aria-label="任务类型">
  <button data-f1="parallel" aria-pressed="true">互不相干（并行）</button>
  <button data-f1="serial" aria-pressed="false">接力（串行）</button></span></div>
${figs.f1.body}
<div class="race" aria-live="polite">
  <span class="cA">CPU</span><span class="bar"><i class="bA" id="f1-bar-cpu"></i></span><span class="v" id="f1-t-cpu">—</span>
  <span class="cW">GPU</span><span class="bar"><i class="bW" id="f1-bar-gpu"></i></span><span class="v" id="f1-t-gpu">—</span>
</div>
<p>右边的时间是这样算出来的。并行时，分母是「核心数 × 每个核心一拍做几次 × 每秒多少拍」；接力时只有一个核心、一次只算一个数。一次乘加从送进去到出结果要 4 拍：互不相干的活可以一拍送一件，挨着往里送；接力的活要等上一件出来才能送下一件，每 4 拍才做 1 件，所以分子多乘一个 4：</p>
<div class="eq" id="f1-eq"></div>
<div class="note"><b>注意看：</b>切到「接力」，GPU 的 128 组核心只剩一组亮着，从 0.194 ms 变成 12.7 s。活拆不开，人再多也没用。大模型写一个 token 的那 80 亿次计算大多互不相干，所以归 GPU；打开软件、点菜单这类一步等一步的活，归 CPU。时间按最高频率算，是上限。</div>
`);

const s2 = sec("memory", "02", "内存与显存：装不下的那一刻", m23.html2());
const s3 = sec("unified", "03", "统一内存：两个池子合成一个", m23.html3());
const s4 = sec("docker", "04", "Docker：把软件装进集装箱", m4.html());
const s5 = sec("server", "05", "服务器与个人电脑", m5.html());
const s6 = sec("yours", "06", "换成你自己的电脑算一遍", m6.html());

const outro = `<div class="foot note">
<b>一句话复习：</b>CPU 和 GPU 负责算，内存和显存负责放，通道负责搬。写一个 token 的时间，就是把每个地方的「大小 ÷ 带宽」加起来。模型装得进快的那一池就快，装不下就突然变慢。Docker 让软件换一台电脑照样跑，服务器是一直开着、替很多人干活的电脑。
</div>`;

const live = [readFileSync("./page.js", "utf8"), F1_LIVE, m23.LIVE, m4.LIVE, m5.LIVE, m6.LIVE].join("\n");
const html = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><title>电脑里到底有什么</title><link rel="stylesheet" href="/vendor/katex/katex.min.css"><style>${CSS}</style><script>if(window.self!==window.top)document.documentElement.classList.add("embedded");try{var t=localStorage.getItem("d4a-theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}</script></head>
<body class="iso"><main>${intro}${kitchen}${s1}${s2}${s3}${s4}${s5}${s6}${outro}</main>
<script src="/vendor/katex/katex.min.js"></script><script src="/vendor/katex/auto-render.min.js"></script>
<script>try{renderMathInElement(document.body,{delimiters:[{left:"\\\\[",right:"\\\\]",display:true},{left:"\\\\(",right:"\\\\)",display:false}],throwOnError:false})}catch(e){}</script>
<script type="module">${(kitScript() + "\n" + live).replace(/<\/(script)/gi, "<\\/$1")}</script><script>/* 图形尺寸上限：每张图按自身宽高比收窄并居中，高度不超过视口 62%（最多 620px）；文字、控件、读数仍铺满 */
(()=>{const sel='.lab svg,.lab canvas,figure svg,figure canvas,.clip video';
let busy=false;const fit=()=>{let redraw=false;let vh=innerHeight;try{if(window.top!==window)vh=window.top.innerHeight}catch(e){}const H=Math.min(vh*.62,620);document.querySelectorAll(sel).forEach(el=>{if(el.parentElement.closest('svg')||el.closest('button,label,.seg,.ro'))return;let w,h;if(el.tagName.toLowerCase()==='svg'){const vb=el.viewBox&&el.viewBox.baseVal;if(!vb||!vb.width)return;w=vb.width;h=vb.height}else if(el.tagName==='VIDEO'){w=16;h=9}else{w=el.width;h=el.height}if(!w||!h)return;const mw=Math.round(H*w/h)+'px';if(el.tagName==='CANVAS'&&el.style.maxWidth!==mw)redraw=true;el.style.maxWidth=mw;el.style.marginInline='auto';if(getComputedStyle(el).display==='inline')el.style.display='block'});
/* 画布的高度由实验自己按宽度算：尺寸变了就让实验重画一次 */if(redraw&&!busy){busy=true;dispatchEvent(new Event('resize'));busy=false}};
fit();addEventListener('load',fit);addEventListener('resize',fit);setTimeout(fit,600)})();</script>
</body></html>`;
writeFileSync("index.html", html);
console.log("wrote index.html", (html.length / 1024).toFixed(0) + " KB");
