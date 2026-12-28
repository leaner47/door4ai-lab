# computer-anatomy 源码

一组规格、两样产物：文章和实验页的数字都来自 `toy.py` 顶部的常量（写进 `toy.json`），改数字只改那里，再按下面的顺序重跑。

## 文章

`python3 labs-src/computer-anatomy/toy.py` 把 `article.src.md` 里的 `{{figN}}`（分镜图）和 `{{n:名字}}`（数字）填好，生成 `src/content/blog/computer-anatomy.md`，并写出 `toy.json`。改文章改 `article.src.md`，不要改生成的 .md。

## 实验页

`public/labs/computer-anatomy/index.html` 由这里的脚本生成（等距 SVG 图解，基于 Anthropic 的 Anatomy skill 的 kit）。

1. 先跑一次 `toy.py`（`build.mjs` 要读 `toy.json`）。
2. 把 Anatomy skill 的 `kit/` 和 `scripts/` 两个目录复制到本目录（不入库）。
3. 在本目录 `node build.mjs` → 生成 `index.html`，复制到 `public/labs/computer-anatomy/index.html`。
4. 改过图的几何时检查线端：先在 `public/` 起一个静态服务（页面要从 `/vendor/katex/` 加载公式库，直接打开文件会报错），再 `CHROME_PATH=<chromium> node scripts/lines.mjs http://127.0.0.1:<端口>/labs/computer-anatomy/index.html --select "#f1-stage"`（f1–f5 各跑一次，应为 `line ends: 0`）。
5. 删掉复制来的 `kit/`、`scripts/` 和本目录的 `index.html`。

文件：`common.mjs`（几何小工具、读 `toy.json`）、`fig1`（CPU/GPU）、`fig2`+`fig3`+`sec23`（内存/显存/统一内存，共用滑块）、`fig4`+`sec4`（Docker 集装箱船）、`fig5`+`sec5`（服务器与个人电脑）、`sec6`（换成自己的电脑）、`page.js`（页面端的公式、读数格式和折线图，原样内联）、`build.mjs`（页面外壳、样式、开头两节正文）。

配色与文章一致：蓝 = CPU 和内存，橙 = GPU 和显存，绿 = 统一内存（Docker 一节里是容器），灰 = 硬盘。
