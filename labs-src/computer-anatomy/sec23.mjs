import { fig2, pcSplit, PC } from "./fig2.mjs";
import { fig3, macSplit, MAC } from "./fig3.mjs";
import { TOY } from "./common.mjs";

const presets = [
  [16, "80 亿 · 16 位"],
  [24, "120 亿 · 16 位"],
  [30, "150 亿 · 16 位"],
  [40, "200 亿 · 16 位"],
  [35, "700 亿 · 4 位"],
  [140, "700 亿 · 16 位"],
];
const control = (id) => `<div class="controls">
  <label class="slider">模型大小 <input type="range" min="1" max="160" step="1" value="16" data-size id="${id}" aria-label="模型大小（GB）"><output data-size-out>16 GB</output></label>
  <div class="presets">${presets.map(([v, t]) => `<button data-preset="${v}">${t} = ${v} GB</button>`).join("")}</div></div>`;

export function html2() {
  return `
<p>这一格看<b>搬</b>。参数要先从存放的地方搬到芯片里，才能算。每秒能搬多少，叫<b>带宽</b>，单位是 GB/s。图里是一台真实配置的台式机，参数可以放在三个地方：</p>
<ul>
  <li><b class="cW">显存</b>，在右边的显卡（RTX 4090）上，焊在 GPU 四周：24 GB，每秒搬 ${TOY.vram.bw} GB。</li>
  <li><b class="cA">内存</b>，左边主板上竖着的两条：64 GB，每秒搬 ${TOY.ram.bw} GB。</li>
  <li><b>硬盘</b>（SSD），左前方那一小条：很大，但每秒只能搬 ${TOY.ssd.bw} GB。</li>
</ul>
<p>模型先装显存，装不下的放内存，再装不下的留在硬盘。写一个 token 要把所有参数读一遍；模型是一层接一层往下算的，前一段算完才轮到后一段。所以把每个地方的「大小 ÷ 带宽」加起来，就是写一个 token 的时间，<span style="white-space:nowrap">记作 \\(t\\)。</span>1000 ms 除以 \\(t\\)，就是每秒最多写几个 token，<span style="white-space:nowrap">记作 \\(v\\)。</span></p>
<p>怎么玩：按顺序点 16、24、30、40 GB 四个按钮，每点一次看三处：哪些颗粒亮了，算式多了哪一项，折线上的圆点走到哪里。</p>
${control("f2-size")}
${fig2()}
<div class="readrow">
  <div><div class="big" id="f2-tps">—</div><div class="lab-of">每秒最多写的 token</div></div>
  <div><div class="big mid" id="f2-t">—</div><div class="lab-of">写一个 token 的时间</div></div>
  <div><div class="big mid" id="f2-where">—</div><div class="lab-of">模型放在哪里</div></div>
</div>
<div class="eq" id="f2-eq"></div>
<figure class="chart"><svg id="f2-chart" viewBox="0 0 480 316" role="img" aria-label="独立显卡电脑：写一个 token 的时间随模型大小变化，在 24 GB 处突然变陡"></svg></figure>
<div class="note"><b>注意看：</b>从 24 GB 到 30 GB，模型只大了四分之一，时间却从 23.8 ms 变成 90.8 ms。多出来的 6 GB 落在内存里，那里每搬 1 GB 要 11.2 ms，是显存的 11.25 倍。算出来的都是上限，真实速度会低一些。</div>`;
}

export function html3() {
  return `
<p>苹果的 M 系列芯片换了个办法：CPU 和 GPU 做在同一颗芯片上，内存颗粒贴在芯片旁边，两边共用同一池内存，这叫<b>统一内存</b>。图里是 M4 Max：<b class="cO">128 GB，每秒搬 ${TOY.mac.bw} GB</b>。它的带宽比 4090 的显存低，但没有 24 GB 那道坎。超过 128 GB 的部分，还是按上一个实验那块硬盘的速度读。</p>
<p>怎么玩：这里的滑块和上一个实验是同一个。先停在 16 GB，看谁快；再慢慢往右拖，找到两台电脑换名次的那一格。折线图里，绿色是统一内存，橙色接蓝色是上一个实验那台独立显卡的电脑。</p>
${control("f3-size")}
${fig3()}
<div class="readrow">
  <div><div class="big cO" id="f3-tps">—</div><div class="lab-of">统一内存，每秒最多写的 token</div></div>
  <div><div class="big" id="f2b-tps">—</div><div class="lab-of">独立显卡的电脑，同一个模型</div></div>
  <div><div class="big mid" id="f3-win">—</div><div class="lab-of">谁更快</div></div>
</div>
<div class="eq" id="f3-eq"></div>
<figure class="chart"><svg id="f3-chart" viewBox="0 0 480 316" role="img" aria-label="统一内存与独立显卡：写一个 token 的时间随模型大小变化，两条线在约 26 GB 处相交"></svg></figure>
<div class="note" id="f3-note"><b>注意看：</b>26 GB 时独立显卡还略快，27 GB 就被反超了。模型只要比显存大两三 GB，统一内存就更快，因为它不用把任何一部分放进慢的内存。另外，macOS 默认不让 GPU 用满全部内存，苹果没有公布比例，各人实测从三分之二到八成多都有，可以手动调高。</div>`;
}

export const LIVE = `
{
  const PC = ${JSON.stringify(PC)}, MAC = ${JSON.stringify(MAC)};
  const pcSplit = ${pcSplit.toString()};
  const macSplit = ${macSplit.toString()};
  const s2 = document.getElementById("f2-stage"), s3 = document.getElementById("f3-stage");
  const r2 = s2.closest(".iso-plate").querySelector("[data-readout]"), r3 = s3.closest(".iso-plate").querySelector("[data-readout]");
  const lit = (g, on) => { const el = g.querySelector(".iso-solid"); if (on) el.setAttribute("data-lit", ""); else el.removeAttribute("data-lit"); };
  const vram = [...s2.querySelectorAll("[data-vram]")].sort((a, b) => a.dataset.vram - b.dataset.vram);
  const ram = [...s2.querySelectorAll("[data-ram]")].sort((a, b) => a.dataset.ram - b.dataset.ram);
  const mem = [...s3.querySelectorAll("[data-mem]")].sort((a, b) => a.dataset.mem - b.dataset.mem);
  const units = [...s3.querySelectorAll('[data-unit="cpu"],[data-unit="gpu"]')];
  const pcT = (S) => 1000 / pcSplit(S).tps, macT = (S) => 1000 / macSplit(S).tps;
  const showT = (t) => t >= 1000 ? (t / 1000).toFixed(1) + " s" : t.toFixed(1) + " ms";
  function set(S) {
    S = +S;
    document.querySelectorAll("[data-size]").forEach(i => { if (+i.value !== S) i.value = S; });
    document.querySelectorAll("[data-size-out]").forEach(o => o.textContent = S + " GB");
    document.querySelectorAll("[data-preset]").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.preset === S)));
    const p = pcSplit(S), m = macSplit(S);
    vram.forEach((g, i) => lit(g, i < Math.ceil(p.v / 2 - 1e-9)));
    ram.forEach((g, i) => lit(g, i < Math.ceil(p.r / 4 - 1e-9)));
    lit(s2.querySelector('[data-part="ssd"]'), p.d > 0);
    lit(s2.querySelector('[data-part="gpu"]'), true);
    lit(s2.querySelector('[data-part="cpu"]'), p.r > 0);
    s2.querySelector('[data-part="bus"]').style.opacity = p.r > 0 ? 1 : 0;
    mem.forEach((g, i) => lit(g, i < Math.ceil(m.m / 16 - 1e-9)));
    units.forEach(g => lit(g, true));
    s3.querySelector('[data-part="mbus"]').style.opacity = 1;
    r2.textContent = "显存 " + p.v.toFixed(0) + "/24 · 内存 " + p.r.toFixed(0) + "/64" + (p.d > 0 ? " · 硬盘 " + p.d.toFixed(0) : "") + " GB";
    r3.textContent = "统一内存 " + m.m.toFixed(0) + "/128" + (m.d > 0 ? " · 硬盘 " + m.d.toFixed(0) : "") + " GB";
    const t2 = $id("f2-tps"), t3 = $id("f3-tps"), tb = $id("f2b-tps");
    t2.textContent = "≈ " + fmtV(p.tps) + " token/s"; t2.classList.toggle("warn", p.tps < 5);
    t3.textContent = "≈ " + fmtV(m.tps) + " token/s";
    tb.textContent = "≈ " + fmtV(p.tps) + " token/s";
    $id("f2-t").textContent = showT(1000 / p.tps);
    const q = m.tps / p.tps; $id("f3-win").textContent = Math.abs(q - 1) < .05 ? (q > 1 ? "差不多，统一内存略快" : "差不多，独立显卡略快") : m.tps > p.tps ? "统一内存，快 " + (m.tps / p.tps).toFixed(1) + " 倍" : "独立显卡，快 " + (p.tps / m.tps).toFixed(1) + " 倍";
    $id("f2-where").textContent = p.d > 0 ? "显存 + 内存 + 硬盘" : p.r > 0 ? "显存 + 内存" : "全在显存里";
    tex("f2-eq", eqSum([{ gb: p.v, bw: PC.vramBW, c: cW }, { gb: p.r, bw: PC.ramBW, c: cA }, { gb: p.d, bw: PC.ssdBW, c: cM }]));
    tex("f3-eq", eqSum([{ gb: m.m, bw: MAC.bw, c: cO }, { gb: m.d, bw: MAC.ssdBW, c: cM }]));
    chart("f2-chart", S, pcT, macT, false); chart("f3-chart", S, pcT, macT, true);
  }
  document.querySelectorAll("[data-size]").forEach(i => i.addEventListener("input", () => set(i.value)));
  document.querySelectorAll("[data-preset]").forEach(b => b.addEventListener("click", () => set(b.dataset.preset)));
  set(16);
}
`;
