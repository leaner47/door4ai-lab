// Section 6: the reader's own computer — parameters × bits, two pools with their own size and bandwidth.
import { TOY } from "./common.mjs";
const R = TOY.ram;
const machines = [
  ["RTX 4090 + 64 GB 内存", TOY.vram.gb, TOY.vram.bw, R.gb, R.bw],
  ["RTX 5090 + 64 GB 内存", TOY.r5090.gb, TOY.r5090.bw, R.gb, R.bw],
  ["没有显卡，64 GB 内存", 0, TOY.vram.bw, R.gb, R.bw],
  ["M4 Max，128 GB 统一内存", TOY.mac.gb, TOY.mac.bw, 0, R.bw],
  ["M5 Max，128 GB 统一内存", 128, 614, 0, R.bw],
];
const row = (id, label, min, max, step, v, unit) => `<label class="slider">${label} <input type="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${v}" aria-label="${label}"><output id="${id}-o">${v} ${unit}</output></label>`;
export function html() {
  return `
<p>最后把数换成你自己的。要填的只有三样，都能在规格表里查到：</p>
<ul>
  <li><b>模型多大</b>：参数个数 × 每个参数的字节数。16 位是 2 字节，8 位是 1 字节，4 位是 0.5 字节。</li>
  <li><b class="cW">快的那一池</b>：显卡的显存容量和带宽。用统一内存的电脑，填统一内存。</li>
  <li><b class="cA">慢的那一池</b>：内存的容量和带宽。双通道 DDR5-5600 是 89.6 GB/s。两池都放不下的部分，按每秒 ${TOY.ssd.bw} GB 的硬盘来读。</li>
</ul>
<p>怎么玩：先点一台现成的电脑，再改参数个数和位数，看模型什么时候刚好装进快的那一池。下面两条横条的画法和文章图 10 一样：上面是参数放在哪，下面是时间花在哪。</p>
<div class="controls"><div class="presets" id="f6-m">${machines.map(([t], i) => `<button data-m="${i}">${t}</button>`).join("")}</div></div>
<div class="controls two">
  ${row("f6-n", "参数个数", 10, 1000, 10, 150, "亿")}
  <span class="seg" role="group" aria-label="每个参数的位数"><button data-b="2" aria-pressed="true">16 位</button><button data-b="1" aria-pressed="false">8 位</button><button data-b="0.5" aria-pressed="false">4 位</button></span>
  ${row("f6-vg", "快的一池：容量", 0, 192, 2, 24, "GB")}
  ${row("f6-vb", "快的一池：带宽", 100, 3400, 2, 1008, "GB/s")}
  ${row("f6-rg", "慢的一池：容量", 0, 256, 8, 64, "GB")}
  ${row("f6-rb", "慢的一池：带宽", 20, 300, 0.2, 89.6, "GB/s")}
</div>
<figure class="chart"><svg id="f6-svg" viewBox="0 0 480 156" role="img" aria-label="参数放在哪与时间花在哪"></svg></figure>
<div class="readrow">
  <div><div class="big" id="f6-v">—</div><div class="lab-of">每秒最多写的 token</div></div>
  <div><div class="big mid" id="f6-s">—</div><div class="lab-of">模型大小</div></div>
  <div><div class="big mid" id="f6-w">—</div><div class="lab-of">装得下吗</div></div>
</div>
<div class="eq" id="f6-eq"></div>
<div class="note"><b>注意看：</b>默认是文章里那个 30 GB 的例子，每秒约 11 个 token。只把 16 位改成 8 位，模型变成 15 GB，全部装进显存，速度变成每秒 67 个：模型小了一半，速度却快了 6 倍，因为慢的那一池不用了。</div>`;
}
export const LIVE = `
{
  const M = ${JSON.stringify(machines)}, SSD = ${TOY.ssd.bw};
  const el = { n: $id("f6-n"), vg: $id("f6-vg"), vb: $id("f6-vb"), rg: $id("f6-rg"), rb: $id("f6-rb") }, unit = { n: "亿", vg: "GB", vb: "GB/s", rg: "GB", rb: "GB/s" };
  let bytes = 2;
  function run() {
    const v = Object.fromEntries(Object.entries(el).map(([k, e]) => [k, +e.value]));
    for (const k in el) $id("f6-" + k + "-o").textContent = v[k] + " " + unit[k];
    const S = v.n * bytes / 10, a = Math.min(S, v.vg), b = Math.min(S - a, v.rg), d = Math.max(0, S - a - b);
    const parts = [{ gb: a, bw: v.vb, c: cW, col: "warn", nm: "快" }, { gb: b, bw: v.rb, c: cA, col: "accent", nm: "慢" }, { gb: d, bw: SSD, c: cM, col: "muted", nm: "硬盘" }];
    const ts = parts.map((p) => p.gb / p.bw * 1000), t = ts.reduce((x, y) => x + y, 0);
    const T = (x, y, s, col, an, w) => '<text x="' + x.toFixed(1) + '" y="' + y + '" font-size="15" text-anchor="' + an + '" font-weight="' + (w || 400) + '" style="fill:var(--' + col + ')">' + s + '</text>';
    const bar = (y, title, vals, lab) => { let x = 8, o = T(8, y, title, "fg", "start"); const sum = vals.reduce((p, q) => p + q, 0);
      vals.forEach((q, i) => { if (q <= 0) return; const w = 464 * q / sum, s = lab(q, i); o += '<rect x="' + x.toFixed(1) + '" y="' + (y + 10) + '" width="' + Math.max(w - 2, 1).toFixed(1) + '" height="38" rx="4" style="fill:var(--' + parts[i].col + ');fill-opacity:.85"/>'; if (w > s.length * 8.5 + 8) o += T(x + w / 2, y + 34, s, "bg", "middle", 600); x += w; }); return o; };
    const show = (q) => q >= 1000 ? (q / 1000).toFixed(1) + " s" : q.toFixed(1) + " ms";
    $id("f6-svg").innerHTML = bar(20, "参数放在哪（共 " + num(S) + " GB）", parts.map((p) => p.gb), (q, i) => parts[i].nm + " " + num(q) + " GB") + bar(98, "时间花在哪（共 " + show(t) + "）", ts, show);
    $id("f6-v").textContent = "≈ " + fmtV(1000 / t) + " token/s"; $id("f6-v").classList.toggle("warn", 1000 / t < 5);
    $id("f6-s").textContent = num(S) + " GB";
    $id("f6-w").textContent = d > 0 ? "两池都装满了，剩下的在硬盘" : b > 0 ? "快的一池不够，用到了慢的" : "全在快的一池里";
    tex("f6-eq", eqSum(parts));
    document.querySelectorAll("[data-m]").forEach((q) => { const m = M[q.dataset.m]; q.setAttribute("aria-pressed", String(m[1] === v.vg && (m[1] === 0 || m[2] === v.vb) && m[3] === v.rg && (m[3] === 0 || m[4] === v.rb))); });
  }
  Object.values(el).forEach((e) => e.addEventListener("input", run));
  document.querySelectorAll("[data-m]").forEach((q) => q.addEventListener("click", () => { const m = M[q.dataset.m]; el.vg.value = m[1]; el.vb.value = m[2]; el.rg.value = m[3]; el.rb.value = m[4]; run(); }));
  document.querySelectorAll("[data-b]").forEach((q) => q.addEventListener("click", () => { bytes = +q.dataset.b; document.querySelectorAll("[data-b]").forEach((x) => x.setAttribute("aria-pressed", String(x === q))); run(); }));
  run();
}
`;
