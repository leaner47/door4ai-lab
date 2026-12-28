/* 页面端共用的小工具：KaTeX 公式、读数格式、折线图。由 build.mjs 原样内联；规格常量 TOY 来自 toy.json（toy.py 生成） */
const $id = (id) => document.getElementById(id);
const tex = (id, s) => { const el = $id(id); if (el) el.innerHTML = katex.renderToString(s, { displayMode: true, throwOnError: false, trust: (c) => c.command === "\\htmlClass", strict: false }); };
const fmtT = (s) => s >= 1 ? s.toPrecision(3) + " s" : (s * 1000).toPrecision(3) + " ms";
const texT = (s) => fmtT(s).replace(" ", "\\ \\text{") + "}";
const ms1 = (t) => t.toFixed(1);
const fmtV = (v) => v >= 10 ? v.toFixed(0) : v >= 1 ? v.toFixed(1) : v.toFixed(2);
const cA = (s) => "\\htmlClass{cA}{" + s + "}", cW = (s) => "\\htmlClass{cW}{" + s + "}", cO = (s) => "\\htmlClass{cO}{" + s + "}", cM = (s) => "\\htmlClass{cM}{" + s + "}";
const num = (v) => String(+v.toFixed(2));

function eqRace(mode, C, G, M) {
  const E = "\\times10^9";
  return mode === "parallel"
    ? `\\begin{aligned}${cA("\\text{CPU：}")}&\\ \\frac{8${E}}{${C.cores}\\times${C.lanes}\\times${C.ghz}${E}}\\ \\text{s}=${texT(M.parallel.cpu)}\\\\[10pt]${cW("\\text{GPU：}")}&\\ \\frac{8${E}}{${G.cores}\\times${G.ghz}${E}}\\ \\text{s}=${texT(M.parallel.gpu)}\\end{aligned}`
    : `\\begin{aligned}${cA("\\text{CPU：}")}&\\ \\frac{8${E}\\times${C.lat}}{${C.ghz}${E}}\\ \\text{s}=${texT(M.serial.cpu)}\\\\[10pt]${cW("\\text{GPU：}")}&\\ \\frac{8${E}\\times${G.lat}}{${G.ghz}${E}}\\ \\text{s}=${texT(M.serial.gpu)}\\end{aligned}`;
}

/* parts: [{ gb, bw, c }]，按显存 → 内存 → 硬盘排好；放不到东西的部分不写 */
function eqSum(parts, name = "t") {
  const p = parts.filter((x) => x.gb > 0), ts = p.map((x) => x.gb / x.bw * 1000), t = ts.reduce((a, b) => a + b, 0);
  const frac = p.map((x) => x.c(`\\frac{${num(x.gb)}}{${num(x.bw)}}`)).join("+");
  const many = p.length > 1 ? `\\\\[4pt]&=(${p.map((x, i) => x.c(ms1(ts[i]))).join("+")})\\ \\text{ms}` : "";
  /* 各项四舍五入后相加若和总数差 0.1，就写约等号 */
  const eq = Math.abs(ts.reduce((a, b) => a + +ms1(b), 0) - +ms1(t)) < .05 ? "=" : "\\approx";
  const v = p.length > 1 ? `\\frac{1000}{${ms1(t)}}` : p[0].c(`\\frac{${num(p[0].bw)}}{${num(p[0].gb)}}`);
  return `\\begin{aligned}${name}&=${frac}\\ \\text{s}${many}\\\\[4pt]&${eq}${ms1(t)}\\ \\text{ms}\\\\[10pt]v&=${v}\\approx${fmtV(1000 / t)}\\end{aligned}`;
}
const eqDocker = (n, S) => `\\begin{aligned}${cO("\\text{容器：}")}&\\ ${n}\\times${S.app}=${(n * S.app).toFixed(1)}\\ \\text{GB}\\\\${cA("\\text{虚拟机：}")}&\\ ${n}\\times(${S.app}+${S.os})=${(n * (S.app + S.os)).toFixed(1)}\\ \\text{GB}\\end{aligned}`;

/* 折线图：与文章图 11 同一套画法。S = 模型大小（GB），withMac = 是否画统一内存那条线 */
function chart(id, S, pcT, macT, withMac) {
  const small = S <= 44, xm = small ? 44 : 160, ym = small ? 250 : 11000, u = small ? 1 : 1000;
  const x0 = 58, y0 = 268, w = 396, h = 236, X = (g) => x0 + w * g / xm, Y = (t) => y0 - h * t / ym;
  const L = (a, b, c, d, col, sw = 1.5, dash = "") => `<line x1="${a.toFixed(1)}" y1="${b.toFixed(1)}" x2="${c.toFixed(1)}" y2="${d.toFixed(1)}" style="stroke:var(--${col});stroke-width:${sw};stroke-dasharray:${dash || "none"}"/>`;
  const T = (x, y, s, col, size = 14, an = "start", wt = 400) => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-size="${size}" text-anchor="${an}" font-weight="${wt}" style="fill:var(--${col})">${s}</text>`;
  let o = L(x0, y0, x0 + w + 8, y0, "line") + L(x0, y0, x0, y0 - h - 8, "line");
  for (const t of small ? [50, 100, 150, 200, 250] : [2000, 4000, 6000, 8000, 10000]) o += L(x0, Y(t), x0 + w, Y(t), "line", 1, "2 5") + T(x0 - 8, Y(t) + 5, t / u, "muted", 13, "end");
  for (const g of small ? [0, 8, 16, 24, 32, 40] : [0, 24, 88, 128, 160]) o += T(X(g), y0 + 20, g, "muted", 13, "middle");
  o += T(x0 + 8, y0 - h - 6, "每个 token 的时间（" + (small ? "ms" : "s") + "）", "muted") + T(x0 + w, y0 + 40, "模型大小（GB）", "muted", 14, "end");
  o += L(X(24), y0, X(24), Y(ym * .82), "muted", 1.2, "4 4") + (small ? T(X(24) - 8, Y(ym * .67), "显存满了", "muted", 14, "end") : T(X(24) + 6, Y(ym * .752), "显存满了", "muted"));
  if (!small) o += L(X(88), y0, X(88), Y(ym * .82), "muted", 1.2, "4 4") + T(X(88) - 6, Y(ym * .56), "内存也满了", "muted", 14, "end");
  if (withMac) { const k = Math.min(xm, 128); o += L(X(0), Y(0), X(k), Y(macT(k)), "ok", 2.8); if (!small) o += L(X(128), Y(macT(128)), X(160), Y(macT(160)), "muted", 2.8); }
  o += L(X(0), Y(0), X(24), Y(pcT(24)), "warn", 3.2);
  if (small) o += L(X(24), Y(pcT(24)), X(44), Y(pcT(44)), "accent", 3.2);
  else o += L(X(24), Y(pcT(24)), X(88), Y(pcT(88)), "accent", 3.2) + L(X(88), Y(pcT(88)), X(160), Y(pcT(160)), "muted", 3.2);
  const dot = (t, col) => `<circle cx="${X(S).toFixed(1)}" cy="${Y(t).toFixed(1)}" r="6" style="fill:var(--${col});stroke:var(--paper);stroke-width:2"/>`;
  if (withMac) o += dot(macT(S), S > 128 ? "muted" : "ok");
  o += dot(pcT(S), S <= 24 ? "warn" : S <= 88 ? "accent" : "muted");
  $id(id).innerHTML = o;
}
