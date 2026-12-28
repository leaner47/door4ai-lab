import { fig5, F5_LIVE } from "./fig5.mjs";
import { TOY } from "./common.mjs";
import { PC, pcSplit } from "./fig2.mjs";
const rows = [
  ["给谁用", "很多人、很多程序同时通过网络访问", "通常就一个人坐在前面用"],
  ["开机时间", "一直开着。承诺 99.99% 可用的话，一年最多停 52.6 min", "用完就关，或者睡眠"],
  ["长什么样", "扁平的盒子插在机柜里（1 U = 44.45 mm 高），没有屏幕和键盘", "机箱或笔记本，配显示器、键盘、鼠标"],
  ["怎么操作", "从远处登录；带独立的管理芯片，系统死机了也能远程重启", "直接看屏幕、点鼠标"],
  ["坏了一个零件", "两个电源、纠错内存、硬盘存双份：照样运行，开着机就能换", "停机，送修"],
  ["规模", "常见 2 颗 CPU、几十到上百个核心，内存几百 GB 到数 TB，AI 服务器插 8 块 GPU", "1 颗 CPU、8 到 24 个核心，内存 16 到 128 GB，一块显卡"],
  ["系统", "大多是 Linux，不装图形桌面", "Windows、macOS，图形界面"],
  ["放在哪", "机房：恒温、防尘、不断电，风扇很吵", "家里、办公室，要求安静"],
];
export function html() {
  return `
<p><b>服务器也是电脑</b>，里面还是 CPU、GPU、内存、显存、硬盘这五样。不同的是它的任务：一直开着，替很多人干活。你刷的网页、用的 App、和你聊天的 AI，背后都是机房里成排的服务器在响应。</p>
<p>怎么玩：点「服务器」和「个人电脑」来回切换，看图里高亮的是哪一边，再看下面的算式：同一个 700 亿参数、140 GB 的模型，两边写一个 token 各要多久。服务器按 8 块 H100 来算，每块 80 GB 显存、每秒搬 3350 GB，把模型的每一层都平分成 8 份，8 块 GPU 各算一份、同时开工，所以只算一块的时间，不用加起来。个人电脑那边，三个地方一段接一段，时间要加起来。</p>
<div class="controls"><span class="seg" role="group" aria-label="高亮">
  <button data-f5="server" aria-pressed="true">服务器</button><button data-f5="pc" aria-pressed="false">个人电脑</button></span></div>
${fig5()}
<div class="readrow">
  <div><div class="big" id="f5-t">—</div><div class="lab-of">140 GB 的模型，写一个 token 的时间</div></div>
  <div><div class="big mid" id="f5-v">—</div><div class="lab-of">每秒最多写的 token</div></div>
</div>
<div class="eq" id="f5-eq"></div>
<div class="tablewrap"><table class="cmp">
<thead><tr><th></th><th data-col="server">服务器</th><th data-col="pc">个人电脑</th></tr></thead>
<tbody>${rows.map(([a, b, c]) => `<tr><th>${a}</th><td data-col="server">${b}</td><td data-col="pc">${c}</td></tr>`).join("")}</tbody></table></div>
<div class="note"><b>串起来看：</b>一台 AI 服务器就是机柜里的一个大盒子，里面有 2 颗 CPU、8 块各带显存的 GPU、几 TB 内存；上面跑着 Linux，各种程序装在 Docker 容器里。你在网页上和 AI 聊天，请求就是顺着网线到了这样一台机器上。服务器那个 5.2 ms 是推算的上限，没有算 8 块 GPU 之间互相传结果的时间。</div>`;
}
export const LIVE = `
function showBig(who) {
  const pc = ${JSON.stringify(PC)}, srv = ${JSON.stringify(TOY.srv)}, p = ${JSON.stringify(pcSplit(140))};
  const parts = who === "server" ? [{ gb: 140 / srv.n, bw: srv.bw, c: cW }] : [{ gb: p.v, bw: pc.vramBW, c: cW }, { gb: p.r, bw: pc.ramBW, c: cA }, { gb: p.d, bw: pc.ssdBW, c: cM }];
  const t = parts.reduce((a, x) => a + x.gb / x.bw, 0);
  $id("f5-t").textContent = t >= 1 ? t.toFixed(1) + " s" : (t * 1000).toFixed(1) + " ms";
  $id("f5-v").textContent = "≈ " + fmtV(1 / t) + " token/s";
  tex("f5-eq", eqSum(parts));
}
` + F5_LIVE;
