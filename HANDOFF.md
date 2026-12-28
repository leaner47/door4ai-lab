# HANDOFF — Door4AI Lab (lab.door4ai.com)

> 这份文件是本项目的唯一交接入口。任何 AI 或人接手时**先读完本文件**，再动手。
> 任何一次工作结束前，**必须**按文末「更新协议」更新本文件并提交。没有更新 HANDOFF 的工作视为未完成。

最后更新：2026-12-28 07:43 America/New_York · 更新者：Claude（重写旧讲的主会话）

---

## 1. 项目是什么

- **目标**：周业闰（Yerun Zhou，GitHub `leaner47`）的个人 AI 教学博客。每篇文章配一个可交互实验页（拖滑块、改参数、看真实计算），而不是静态示意图。
- **商业意图**：内容将来打包成付费课程出售。因此仓库 **不加任何开源 license**（保留所有权利）。仓库目前是 public，若内容量上来后可考虑转 private。
- **语言**：全部中文；英文和数字字体用 Times New Roman，中文用苹方/黑体（PingFang SC → Heiti SC → Microsoft YaHei → Noto Sans SC）。
- **第一篇文章**：《KV Cache 为什么能压、怎么压》，含「KV Cache 压缩实验室」六个交互实验（哪些数要重算 / 量化网格 / 注意力容忍度 / K-V 分组 / 显存计算器 / MLA）。

## 2. 基础设施（已全部搭好，可用）

| 项 | 值 |
|---|---|
| 线上地址 | https://lab.door4ai.com （也可 https://door4ai-lab.pages.dev） |
| 代码仓库 | https://github.com/leaner47/door4ai-lab ，生产分支 `main` |
| 托管 | Cloudflare Pages，项目名 `door4ai-lab`，账号 ID `7d240087365af7f41b02e5fd0d25b474` |
| 构建 | Framework preset: None；Build command `npm run build`；Output `dist`；Node 22 |
| 部署触发 | push 到 `main` 自动构建部署，约 1–2 分钟 |
| DNS | `door4ai.com` zone 内一条 CNAME：`lab` → `door4ai-lab.pages.dev`（Proxied）。**其余记录（admin/api/app/grafana/pay-api/@ 等）属于 door4ai.com 上正在运行的其他业务，绝对不要动。** |
| 登录/访问控制 | **自建账号系统（2026-10-14 起生效）**：邮箱验证码 / Passkey / 可选两步验证，每账号 1 个会话，门禁规则见第 4 节。旧 Access 应用「Door4AI Lab」及其学员白名单已删除。**加学员 = 后台 /admin →「用户 → 开通课程」**。Cloudflare Access 只保留应用 **Door4AI Lab Admin**（`lab.door4ai.com/admin` + `/api/admin`，策略 Only me）。`*.pages.dev` 仍由 `functions/_middleware.ts` 301 到 `lab.door4ai.com`。不要改 grafana / AI Gateway Admin 两个应用和「Only me」策略。 |
| 安装包镜像 | R2 桶 `door4ai-lab-dl`（APAC 位置提示，私有），绑定到 Pages 项目为 `DL`；Pages 环境变量 `SYNC_KEY`（手动同步口令，值只在 Cloudflare 设置里）。下载走 `/dl/<app>/<platform>`（在 Access 保护内），状态看 `/dl/manifest.json`；手动同步 `GET /sync-dl?key=<SYNC_KEY>[&app=flclash\|claude\|codex][&force=1]`（/sync-dl 不在 Access 内，靠口令保护）。下载时若某项超过 24h 未同步会在后台自动刷新。 |
| GitHub App | Cloudflare Workers and Pages 已授权仓库：`door4ai-lab`、`door4ai-site`（后者是别的项目，不要动） |
| 自建账号（第 0 期，代码已上线、**默认关闭**） | 开关：Pages 环境变量 `AUTH_ENABLED=1` **且** 绑定了 D1（binding 名 `DB`，库名 `door4ai-lab`）才启用；否则中间件什么都不做，仍由上面的 Cloudflare Access 把关。其他变量：`ADMIN_EMAILS`（逗号分隔，这些邮箱视为拥有全部权益）、`RESEND_API_KEY`（Secret）+ `MAIL_FROM`（发验证码邮件，建议在 Resend 验证 `lab.door4ai.com` 子域，避免动根域名记录）、`TURNSTILE_SITE_KEY` + `TURNSTILE_SECRET`（Secret，登录页人机校验）、`TOTP_ENC_KEY`（Secret，base64 的 32 字节随机数，加密存储两步验证密钥；不设则不提供两步验证；**设了之后不能换，换了已开启两步验证的用户全部失效**）、`ACCESS_TEAM_DOMAIN`（如 `xxx.cloudflareaccess.com`）+ `ACCESS_AUD`（/admin 所在 Access 应用的 AUD Tag）。**后台 `/admin`**：必须在 Access 应用里保护 `/admin` 路径（只放行本人），中间件再验 Access JWT 并核对 `ADMIN_EMAILS`，两层都过才进。表结构 `migrations/0001_init.sql`，用 `npx wrangler d1 execute door4ai-lab --remote --file migrations/0001_init.sql` 建表。启用并验证后，再从 Access 应用里移除 `/ai` `/resources` `/posts` `/labs` `/dl`（顺序反了课程会短暂公开）。**仓库里不能放 wrangler.toml**：它会覆盖控制台里的 `DL`、`SYNC_KEY` 等绑定；本地测试脚本只临时生成、退出即删（已加入 .gitignore）。 |
| 本机副本 | `~/Documents/Agents/door4ai-lab`（Mac），是 GitHub 仓库的 clone |

账号登录：Cloudflare 和 GitHub 都由本人登录；AI 不持有、不输入任何密码。需要 sudo/passkey 验证时交给本人操作。

## 3. 技术栈与目录结构

Astro 5 静态站，无 UI 框架，无 Tailwind。依赖只有 `astro`、`@astrojs/rss`、`@astrojs/sitemap`、`qrcode`（构建时生成 WhatsApp 群二维码 SVG），以及公式排版用的 `remark-math` + `rehype-katex` + `katex@0.16.47`。

**公式（2026-10-19 起）**：文章 markdown 里写 LaTeX，行内 `$...$`、独立 `$$...$$`，构建时由 rehype-katex 渲染；**正文里的美元金额必须写成 `\$`**（否则会被当成公式）。实验页用本站自带的 KaTeX：`<link rel="stylesheet" href="/vendor/katex/katex.min.css">` + `/vendor/katex/katex.min.js` + `auto-render.min.js`，分隔符 `\( \)`（行内）与 `\[ \]`（独立），JS 里拼出的公式用 `katex.renderToString`。`public/vendor/katex/` 是从 `node_modules/katex/dist` 复制的（只留 woff2 字体，CSS 里删了 woff/ttf 引用），**版本必须与 rehype-katex 依赖的 katex 一致**（现为 0.16.47；版本不一致时文章里的上下标会错位）。升级 rehype-katex 后要重新复制。`src/rehype-katex-punct.mjs`（2026-12-28）：构建时把短的行内公式和紧跟的中文标点包在一起不换行，避免手机上标点单独掉到行首。

```
door4ai-lab/
├── HANDOFF.md              ← 本文件
├── .claude/skills/write-lesson/ ← 项目专用 skill「写一讲教材」：SKILL.md + templates/（lab.html、scene.py、article.md）
├── labs-src/<slug>/        ← 每讲的生成脚本与正文源：toy.py（算例、SVG、数字）+ article.src.md → src/content/blog/<slug>.md；`_backlog/topics.md` 是待写选题库
├── manim-src/              ← 只剩共用的 door4ai_style.py、manim.cfg（各讲动画已换成静态图，不再做视频）
├── CLAUDE.md / AGENTS.md   ← 指向本文件的强制说明（给各家 AI 工具读）
├── README.md               ← 面向人的简短说明
├── astro.config.mjs        ← site: https://lab.door4ai.com, sitemap（排除 /login/ /account/）
├── migrations/0001_init.sql ← D1 全部表（账号、Passkey、会话、来源、商品、订单、支付、权益、审计）
├── scripts/check-lesson.mjs ← 单讲检查：`node scripts/check-lesson.mjs . <slug> [--no-build] [--shots 目录]`，查 1440 浅 / 390 深 / 1512 浅三种视口的横向滚动、脚本错误、KaTeX、公式溢出、图内文字重叠与出画布，可截图
├── scripts/gen-access-map.mjs ← 构建前运行：从文章 frontmatter 生成 functions/_lib/access-map.ts（门禁用）
├── scripts/test-auth.sh + test-auth-e2e.mjs + test-admin-jwt.mjs ← 账号系统本地测试：端到端 43 项（Passkey 虚拟验证器、单会话踢下线、两步验证与防重放、恢复码、后台开通/撤销/下线/渠道码）+ Access JWT 校验 9 项。运行：`CHROMIUM_PATH=… bash scripts/test-auth.sh`
├── src/
│   ├── content.config.ts   ← 文章 schema：title, description, pubDate, updatedDate?, tags[], lab?, series?, order?, access?（free = 登录即可看；不写则课程文章需购买）
│   ├── content/blog/*.md   ← 文章正文（markdown）
│   ├── components/HoloCard.astro ← 全息卡片（移植自 React Bits HoloCard，MIT + Commons Clause）；卡面是由 props 生成的 SVG
│   ├── scripts/holo-card.js / .css ← HoloCard 的 WebGL 着色器与交互（原版去 React 化）
│   ├── data/course.ts      ← 课程分篇（基础篇 / 模型篇），按 order 区间自动归篇；新开一篇在这里加
│   ├── data/community.ts   ← WhatsApp 交流群名称与邀请链接（url 置空 = 全站隐藏入口）
│   ├── components/WhatsAppJoin.astro ← 群入口：menu（头像下拉菜单里的可展开项，电脑端带二维码，登录后才显示）/ inline（课程文章末尾一行）
│   ├── data/resources.ts   ← Resource 页的条目（link.dl = 镜像 id 走 /dl/，link.url = 外链）
│   ├── layouts/Base.astro  ← 全站布局 + 导航 + 全部 CSS；右上角头像按钮下拉菜单（邮箱 / 个人资料 / 外观 / 退出登录，未登录时首项为「登录」），登录状态先调 /api/me（自建账号启用时用它），否则回退到 /cdn-cgi/access/get-identity；全局 `[hidden]{display:none!important}`；prop `full` 让 main 占满宽度（首页用）
│   └── pages/
│       ├── index.astro         ← 首页：只有居中的一句 motto，入口全在导航
│       ├── ai/apply.astro      ← /ai/apply/「AI账号申请」：学员填表 + 我的申请；管理员看全部并改状态（同一页）
│       ├── ai.astro            ← 「AI 从入门到精通」课程目录：series == 'ai-mastery' 的文章按 order 排序
│       ├── resources.astro     ← Resource 资源库，数据来自 src/data/resources.ts
│       ├── admin.astro         ← 后台：概览（注册数、来源与转化、问卷、每日注册）/ 用户（搜索、详情、开通/撤销、强制下线、停用、重置两步验证）/ 渠道码（链接 + 二维码 + 注册/付费统计）/ 操作日志
│       ├── login.astro / account.astro / pricing.astro ← 登录（邮箱验证码 + Passkey + 两步验证）/ 我的账号（两步验证开关、恢复码、Passkey 管理、已购课程、推荐链接、来源问卷）/ 购买页（支付未开放，占位）
│       ├── posts/[...slug].astro ← 文章页；frontmatter 有 lab 时整宽无边框嵌入实验（实验自带标题），下面接正文
│       └── rss.xml.js
├── functions/              ← Cloudflare Pages Functions（随仓库自动部署）
│   ├── _lib/sources.ts     ← 镜像源：每个 target 的 resolve()（FlClash=GitHub latest；Claude=官方 latest 重定向 + apt 索引；Codex=codex-app-prod/ChatGPT.dmg）
│   ├── _lib/mirror.ts      ← 同步逻辑：解析→下载→流式写入 R2→更新 manifest.json
│   ├── ai/apply/api.ts     ← AI账号申请接口（GET 列表 / POST 提交 / PATCH 管理员改状态），记录存 R2 `DL` 的 `apply/<id>.json`
│   ├── dl/[[path]].ts      ← /dl/manifest.json 与 /dl/<app>/<platform> 下载（支持 Range 断点续传）
│   ├── sync-dl.ts          ← 手动同步入口
│   ├── _middleware.ts      ← pages.dev 跳转 + 自建账号门禁（AUTH_ENABLED 时）+ 注册来源 Cookie
│   ├── _lib/auth/          ← totp（RFC 6238 + AES-GCM 加密存储 + 恢复码）、mfa（邮箱验证码后的第二步票据）、admin（Access JWT 校验）、util（ID/哈希/Cookie/限流）、session（单会话、用户、权益）、attribution、gate（路径→要求）、webauthn、mail（Resend）、turnstile
│   ├── _lib/access-map.ts  ← 自动生成，勿手改
│   └── api/auth/*、api/me/*、api/admin/* ← otp / verify / mfa / logout / config / passkey 四个端点；me、me/passkeys/[id]、me/survey、me/totp/[setup|enable|disable|recovery]；admin/[stats|users|user|grant|revoke|ban|logout|totp-reset|channels|channel|audit|whoami]
└── public/
    ├── favicon.svg
    └── labs/<name>/index.html  ← 独立实验页，完整 HTML，自带全部 CSS/JS
```

### 写一篇新文章的标准流程
**本人提出一个问题要写成教材时，按项目 skill `.claude/skills/write-lesson/SKILL.md` 做**（一小步一小步的图文讲解 + 实验页 + 上线 + 更新本文件；不做视频）。样板：注意力一讲——`labs-src/<slug>/toy.py` 算出贯穿全文的小例子、生成静态 SVG 图，并把 `article.src.md` 里的 `{{figN}}` 填好写到 `src/content/blog/<slug>.md`；改文章改 `article.src.md` 后重跑 `python3 labs-src/<slug>/toy.py`，不要直接改生成的 .md。实验页的玩具实验用同一组数字。下面是简版：
1. 实验页：写成单文件 HTML（内联 CSS/JS，可用 cdnjs 等 CDN 加载库），放到 `public/labs/<slug>/index.html`。
2. 文章：`src/content/blog/<slug>.md`，frontmatter 写 `lab: /labs/<slug>/`；属于课程的写 `series: ai-mastery` 和 `order: <数字>`（10、20、30… 留空隙便于插入）。不写 series 的文章不会出现在课程目录里。
   - 加资源：编辑 `src/data/resources.ts`，不需要新建页面。**Resource 页只放本人明确指定的条目，AI 不得自行添加。**
3. 本地 `npm run build` 必须通过。
4. commit → push `main` → 等 1–2 分钟 → 打开 https://lab.door4ai.com 验证文章页和实验页都能打开。
5. 更新本文件第 5、6 节。

### 实验页设计规范（沿用第一篇）
- 颜色用 CSS token（`--bg --paper --fg --muted --line --accent --warn --ok`），深浅色都要定义，`body` 必须有显式背景色。**背景色定稿：深色 `#000` 纯黑（卡片 `#111214`），浅色 `#f7f3ea` 米白（卡片 `#fffdf8`）**，站点和实验页保持一致。
- 字体栈同上（Times New Roman 在前，中文回退到苹方/黑体）。
- 每个实验 = 控件条（滑块/分段按钮）→ 画图区（SVG 或 canvas）→ 读数行（大数字 + 小标签）→ 一句「注意看什么」的 note。
- 真实计算，不画假数据；数值用公开架构参数（如 Llama-3-70B：80 层 × 8 KV 头 × 128 维）。
- 手机宽度（~400px）不能横向滚动。
- **有实验的文章页 = 实验页本身的样子**（2026-10-15 本人要求，参照单独打开实验页的截图）：不加边框/底色/外框，iframe 占满页面宽度、随内容自动长高；文章页不再渲染自己的日期/标题/简介/标签（标题保留为读屏用的 `sr-only` h1），开头就是实验页自己的 eyebrow + 大标题 + 导语；实验下面接文章正文（`.post-body`，宽度与实验 `.wrap` 对齐：max 892px、左右 16px）。实验页标题区仍带 `class="lab-intro"` 和嵌入检测片段（`html.embedded` 类 + 读 `d4a-theme`），但**嵌入时不再隐藏**。没有实验的文章仍是原来的标题 + 正文版式。

## 4. 已做的关键决定（不要反复讨论）

- **Manim 可视化（2026-10-16）**：动画源码放 `manim-src/<slug>/scenes.py`，统一导入 `manim-src/door4ai_style.py`（背景 `#111214`、强调色 `#6f9cf0`、中文苹方/Noto CJK、数字 Times New Roman）。产物 `public/videos/<slug>/<Scene>.webm` + 同名 `.png` 海报，用 `<figure class="clip"><video …>` 嵌入文章或实验页（`Base.astro` 与实验页模板都有 `.clip` 样式）。渲染在云端工作区装 Manim（Python 3.12 + `libpango1.0-dev` + `dvisvgm`，步骤见 skill）；本人 Mac 的 `~/.venvs/manim` 不在可用 shell 里。参考文档：claude.ai 项目里的 `manim/使用说明.md`。
- **【总规矩】公式按标准数学排版**（2026-10-19 本人要求：公式一定要跟平时书写见到的一样，不要让用户去想式子写出来是什么样子）：用 KaTeX 写成教科书里的样子（分数线、上下标、根号、求和号、斜体变量），不要用 `QKᵀ/√d`、`W<sub>Q</sub>·x`、`e^s / Σ e^s` 这类纯文本或 HTML 拼法。SVG 图里的变量用斜体 tspan（`mt()` 小工具），带下标的用 baseline 偏移。窄屏放不下的长公式拆成两行（`aligned` 或两个独立公式）。写法见第 3 节。全部讲已迁完（2026-12-28）。
- **【总规矩】图文为主、一小步一小步讲（2026-10-21 本人纠正）**：「3b1b 风格」指画面风格——图干净、同一概念同一颜色、文章里的图与实验交互图同一套画法——**不是插视频**。本人偏好图文：学习需要思考，思考需要停顿。讲解要细到读者不用自己推演：一步只引入一个新东西、推导不跳步、每个公式配真实数字算例且整讲沿用同一组数字、先具体后一般、每步配一张静态分镜图（内联 SVG，颜色只用 CSS 变量）、关键处可放 `<details class="pause">` 「停一下」。完整规范见 skill `write-lesson` 第 4、5 节，模板 `templates/figure.svg`。`Base.astro` 已加 `--warn/--ok` 色、`figure.fig`（最宽 760px、最高一屏 62%）与 `details.pause` 样式。**新课不再做 Manim 视频**；全部旧讲已按新标准改写，视频与各讲的 Manim 源码都已删除（2026-12-28），`manim-src/` 只留共用的 `door4ai_style.py` 与 `manim.cfg`。
- **【总规矩】不用横线分隔内容**（2026-10-17 本人：线分割太生硬，深色背景下尤其难看）：页面分段、列表项之间靠留白区分；需要强调某一项时用圆角浅底（`var(--paper)`）而不是加线。页眉、页脚、课程列表、翻页、Resource 分组都已去掉分隔线。表格行线、菜单内分隔、卡片外框不算分隔线。
- **【总规矩】科学单位一律用英文缩写**（2026-10-16 本人要求）：s、ms、μs、m、km、kg、Hz、W 等，数字与单位空一格（`300 s`、`204 km/ms`、`1 TB/s`、`token/s`）；正文、实验页、JS 拼出的读数、Manim 画面都一样。「秒级」这类量级说法可保留。
- **【总规矩】教材里不出现指向本人的个人信息**（2026-10-16 本人要求）：不用本人所在/家乡城市（如扬州、高邮、波士顿）、学校、真名、GitHub 用户名、邮箱、自家设备/服务器等做例子。需要城市就用北京、上海、合肥、纽约这类中性城市；需要用户名用 `your-name`；本站域名 `lab.door4ai.com` 作为课程网站自身的例子可以用。
- **【总规矩】保持简洁，不要主动加说明性小字**（2026-10-16 本人明确要求）：不加 eyebrow 小标签、副标题、导语/说明句、计数（如「第一篇 · 4 讲」）、注释类灰字，除非本人要求进一步补充说明。新页面、新组件默认只放标题和必要内容。
- `door4ai-lab.pages.dev` 及预览地址一律跳转到 `lab.door4ai.com`（代码里的中间件实现，不在控制台配置），避免绕过登录。
- 术语「token」直接用英文，不译成「词」「词元」。
- 课程顺序：硬件入门讲（computer-anatomy，order 2）放在注意力（order 5）之前，作为零基础第一课。
- 生成型实验页（由脚本产出的 HTML）把生成脚本放在 `labs-src/<slug>/`，产物仍放 `public/labs/<slug>/index.html`。
- 域名用子域名 `lab.door4ai.com`（door4ai.com 根域名有正在运行的业务；matrix-tech-inyz.com 留给公司）。
- 博客放子域名而非 `blog.`，取 `lab` 呼应「实验室」定位。
- 不加 license；仓库 public。
- 用 Astro + Cloudflare Pages，不自建服务器。
- 实验页用独立 HTML + iframe 嵌入，而不是做成 Astro 组件——便于把同一个 HTML 作为 Claude artifact 预览、也便于全屏分享。
- **Resource 页只放本人指定的内容**（目前：FlClash、Codex、Claude 的下载入口 + door4ai.com）。下载链接必须同时覆盖 macOS 和 Windows，有 Linux 版的也要列出。不要往里放论文、教程等「推荐阅读」。
- **首页只有一句「Attention is *all* you need」**（2026-10-14 本人要求）：没有页眉、导航、头像菜单和页脚（`Base` 的 `bare` prop），整页是一个指向 `/ai/` 的链接，点任意位置进入课程目录。不要再往首页加任何东西。顶部导航只有「AI从入门到精通」；**Resource 入口在右上角头像菜单里**（本人要求，不放顶部导航），登录/退出也在头像菜单里（无「关于」页）。新增板块 = 新增一个页面 + 导航里加一项 + 若需登录则在 Access 应用里加该路径。
- 课程与资源页必须登录才能看（Cloudflare Access），首页公开。
- Resource 页顺序固定：**Codex → Claude → FlClash → door4ai.com**（`src/data/resources.ts` 的数组顺序）。**Resource 页没有页面大标题**（去掉了居中的「Resource」h1）；**每个软件名居中显示**；**不写任何介绍文字**：没有页面导语、没有软件说明段、卡片下方没有版本/大小小字（版本与大小只放在卡片 title 悬停提示里）。`resources.ts` 里的 `note` 字段保留但页面不渲染。每个软件的卡片在一行里平铺（`.cardrow`：flex + 横向滚动 + scroll-snap，放得下时居中，放不下时左右平滑滑动）。**不要再做 3D 转盘**，本人已明确否决。
- Resource 页：每个软件一个分组（标题 + 说明），**每个平台的下载按钮本身是一张 HoloCard 全息卡**：卡面布局：顶部小号软件 logo + 软件名，中间**大号平台图标**（macOS 苹果 / Windows 田字 / Linux 企鹅 / Android 机器人，`public/logos/apple|windows|linux|android.svg`，取自 Font Awesome Free 6，CC BY 4.0），图标下平台名，底部「点击下载」。软件 logo：flclash.png 来自 FlClash 仓库，openai.svg / claude.svg 来自 @lobehub/icons-static-svg（MIT），door4ai.com 的卡片 logo 是文字「AI」（`public/logos/ai-text.svg`，Times New Roman 粗体，本人指定，不用 favicon）。平台→图标的映射在 `resources.astro` 的 `platformLogo()`；没有匹配平台（如 door4ai 的「打开」）时中间放软件 logo。箔纹颜色跟随品牌色：`look` 表里每个软件配 logo / preset / accent（光晕、边框）/ foil（箔片色）/ intensity / tint。**Codex 定稿为黑金**（黑底 + 金色箔纹，accent #9a7a2a，foil #f6d27a，intensity 0.55，tint 0.95），本人明确要求。**箔纹统一用 `shards`（碎片纹）**：本人否决了 glitter 的细碎点阵，Codex / Claude / FlClash 三者纹路必须一致（door4ai.com 用 gold）。着色器新增 `uTint`（data-tint，默认 0.65）把彩虹箔向品牌色拉。卡下小字显示版本 · 大小 · 同步日期。
- **Safari / iOS 注意（全息层只画在卡片左上角一小块）**：真正的原因是 WebKit 的 `texImage2D()` 从 SVG `<img>` 上传纹理时，用的是该 SVG 在页面上**显示尺寸**（170px 海报图）的栅格缓存，而不是 SVG 固有尺寸 630×880，于是整张卡面被塞进纹理左上角约 27%（=170/630）的区域。iPhone `#debug` 数据证明 CSS 盒、drawingBuffer、viewport 全部正确，所以**不是尺寸问题，别再在 CSS/resize 上找**。修法在 `holo-card.js` 的 `img.onload`：先把 SVG `drawImage()` 到一张 630×880 的 2D canvas，再把这张 canvas 交给 `texImage2D`（drawImage 对 SVG 总是按目标尺寸重新渲染）。保留的防御措施：画布缓冲区在标记里固定为 CSS 尺寸 2 倍（`<canvas width height>`），JS 不在首次绘制后改 canvas.width/height。Safari 对 HTML 缓存很顽固，看不到新版本先 ⌘⇧R / iPhone 清站点数据。
- 安装包由本站 R2 镜像、仅登录用户可下（/dl 在 Access 内）。Codex 桌面版已并入新版 ChatGPT 桌面应用：macOS 镜像 `codex-app-prod/ChatGPT.dmg`，Windows 只有 Microsoft Store（不镜像，外链），Linux 为 CLI（外链）。新增镜像目标 = 在 `functions/_lib/sources.ts` 加一个 target，并在 `src/data/resources.ts` 加 `dl:` 按钮。
- **WhatsApp 交流群「AI学习」**：**入口在右上角头像菜单里**（「WhatsApp 交流群 ›」，点开显示二维码 + 加入按钮；手机宽度只显示按钮；只在登录后显示）+ 属于课程的文章末尾一行。课程目录页不再放群卡片（本人要求移进菜单）。链接用干净的邀请地址（去掉 `?s=cl&p=i…` 分享参数）。入群需管理员审核（WhatsApp 里设置）。**重置群链接后只需改 `src/data/community.ts` 再推送**，二维码会随构建自动更新。
- 文章页实验 iframe **必须随内容自动长高、不得有内部滚动条**，也不要「全屏打开」条（本人要求）。实验页本身别用 100vh 之类固定高度。
- **右上角账号区（2026-10-14 本人要求，仿常见 SaaS 样式）**：导航链接之后只有一个圆角方形头像按钮（**不要「支持」入口**，本人已明确去掉）；点开下拉菜单：已登录时顶部显示邮箱，下面「个人资料」（仅自建账号启用时显示，链 /account/）、「Resource」（链 /resources/，登录与否都显示）、「AI账号申请」（链 /ai/apply/）、「WhatsApp 交流群 ›」（登录后才显示）、「外观 ›」（展开为 跟随系统 / 浅色 / 深色）、分隔线、「退出登录」；未登录时首项为「登录」。截图里的 Language / View mode 没做（站点只有中文、无其他视图），需要时再加。Esc 和点外部关闭。
- **外观切换**：存 localStorage `d4a-theme`（light / dark，缺省 = 跟随系统），`<head>` 里内联脚本在渲染前设 `<html data-theme>`，避免闪烁。CSS token 写法：`@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){…} }` + `:root[data-theme="dark"]{…}`，**新增的深色样式都要照此两段写**。实验页同源，加载时读同一个键；切换时父页面直接改 iframe 的 `data-theme`（实验页已有 MutationObserver 重绘画布）。
- **AI账号申请（2026-10-14 本人要求）**：学员申请 ChatGPT / Claude 等账号（选项：ChatGPT Plus / ChatGPT Pro / Claude Pro / Claude Max / Gemini Advanced / 其他，选项列表在 `functions/ai/apply/api.ts` 与 `src/pages/ai/apply.astro` 两处，改时同步）。必填：账号、用途（≥10 字）、WhatsApp 或微信；备注可选；邮箱取登录身份（Access 的 `cf-access-authenticated-user-email` 头，自建账号启用后取会话）。同一邮箱 24h 最多 5 条。状态：待处理 / 已开通 / 未通过 + 一句回复（学员可见）。**管理员 = Pages 环境变量 `ADMIN_EMAILS` 里的邮箱**，同一页面看到全部申请并改状态；（已随账号系统启用设好）；也可在 R2 桶 `door4ai-lab-dl` 的 `apply/` 前缀下直接看 JSON。路径放在 `/ai/` 下是为了直接受现有 Access 保护；`gate.ts` 加了 `ai/apply → 需登录`。D1 开通后可把 R2 记录迁成表。没有邮件通知（Resend 未配置）。
- **排版统一（2026-10-16 本人要求「新章节多了，优化整体排版」）**：
  - **图形不能比屏幕大（2026-10-16 本人反馈 14 寸 MacBook Pro 上实验占比太大）**：所有实验页 `</body>` 前有一段「图形尺寸上限」脚本——每张图按宽高比收窄居中，高度 ≤ 视口 62%（最多 620px；在文章 iframe 里取外层视口），画布尺寸变了会触发一次 `resize` 让实验重画。文章正文里的 `.clip` 视频用 CSS 同样封顶。文字仍铺满。新实验页从 skill 模板起步自带这段，不要删。
  - **版面铺满（2026-10-16 本人要求）**：文字从左到右铺满，不设 max-width（不要 68ch / 892px 之类），只留左右页边距 `clamp(16px,3vw,40px)`，与页眉「Door4AI Lab」左边线对齐。`Base` 的 `main`、文章页 `.post-body`、所有实验页 `.wrap`（computer-anatomy 是 `main`）都按此。**新实验页 `.wrap{box-sizing:border-box;padding-inline:clamp(16px,3vw,40px);padding-block:40px 80px}`，开头 = `.eyebrow` + `h1`（`clamp(28px,5vw,40px)`，700）+ `.lede`，都带 `lab-intro` 类。** 表单页（登录、账号、购买、AI账号申请的表单）保留自己的窄宽度。
  - 课程目录按篇分组（**每篇只显示篇名**，没有「第 N 篇 · M 讲」、副标题和说明；页面顶部也没有 COURSE 和导语，只有大标题 + 学习记录面板）：`src/data/course.ts` 的 `PARTS`（order < 4 基础篇：电脑、网络、Git、Cloudflare；其余模型篇）。讲号全课程连续编号。
  - 文章页：有实验 → 整宽实验（自带标题）+ 正文；没实验 → 同一版心的标题区（eyebrow = 标签用 · 连接，h1 冒号后换行，lede = description）+ 正文。两种都不显示日期。
  - 每讲末尾：WhatsApp 一行 + 「← 上一讲 / 下一讲 →」翻页卡（同 series 按 order）。
- 课程目录 /ai：**每讲只显示大号编号 + 标题**（2026-10-16 本人要求：不要「第 N 讲 · 日期 · 含实验」元信息行、不要「从这里开始 / 已读 / 下一讲」标签、不要文章标签，也不要 description）。**不再有「已读」概念**（不记 d4a-read、编号不变灰不高亮）。顶部是 GitHub 贡献图式的「学习记录」面板：localStorage `d4a-activity` = {本地日期: 次数}，文章页每打开一次 +1，**重复读也算**；格子深浅 0 / 1 / 2–3 / 4–6 / 7+；汇总「过去一年学习 X 次 · Y 天 · 连续 Z 天」。只存本机浏览器，不做账号级记录。 面板宽度 = 格子宽度（`width:fit-content`），不铺满整行。
- 课程顺序：网络讲（internet-basics，order 2.5）放在硬件讲之后、Git 讲之前：先懂电脑，再懂电脑怎么连网，再讲 Git/GitHub。order 可以用小数插队。
- 网络讲的 DNS 污染部分直接点名「防火长城」（2026-10-15 本人决定），只讲原理和可观察的现象，不提供翻墙教程。
- 课程顺序：Token 讲（tokenizer-llm，order 4）放在硬件讲（2）和注意力讲（5）之间：先知道文字怎么变成 token、模型整体怎么跑，再拆开注意力。
- 课程顺序：数学讲（vectors-softmax，order 4.5）放在 Token 讲与注意力讲之间（2026-10-22 本人指定）：给没学过线性代数和概率的读者补齐点积、矩阵形状、softmax。**它的贯穿算例与注意力讲 `labs-src/attention-qkv/toy.py` 完全相同**（4 个 token、x、W_Q、W_K，分数 1.6 / 0.48 / 0.08 / 1.0，T = √2 即注意力的 ÷√d_k），改其中一讲的数字时两讲要一起改。
- 需要大数据表的实验（如分词器词表）把打包好的 JS 放在实验页同目录（`public/labs/<slug>/xxx.js`），同源、受同样的门禁保护；不依赖外部 CDN，国内访问更稳。
- 课程顺序：注意力 QKV（order 5）在前，KV Cache（order 10）在后，因为 KV cache 建立在 Q/K/V 概念上。
- 课程顺序（2026-10-22 本人指定）：推理服务（13）在量化（12）与 MoE（15）之间；过拟合（22）在梯度下降（20）与残差（25）之间；分布式训练（39）在 Scaling Laws（38）与 LoRA（40）之间；蒸馏（44）在推理模型（43）与模型评测（45）之间；扩散模型（50）为模型篇最后一讲；Agent 安全预定 132（Trace 与 Eval 130 与网关 135 之间）。
- **几讲共用同一组数据，改一处要一起改**（2026-12-28）：`vectors-softmax` / `attention-qkv` / `positional-encoding` / `multihead-gqa` / `mlp` / `kv-cache-quantization` 共用注意力那组数；`post-training` 与 `policy-gradient-ppo` 共用「17 × 3」；`reasoning-models` 与 `on-policy-distillation` 共用「12 个一箱」；`weight-quantization` 的 2 × 4 矩阵被 `model-files` 读取；`agent-harness` 的小网店被 `code-search` 扩用；`tool-calling` 的 token 数被 `streaming`、`mcp` 等读取；`cloudflare-basics` / `http-api-json` / `database-basics` / `deployment` 共用留言网站；会话编号 1868 在 `program-process` 与 `mcp` 里相同。
- 课程顺序：残差连接（order 25）紧接梯度下降（20）：讲深网络为什么训不动。
- 课程顺序：梯度下降（order 20）放在 KV Cache 之后：前面几讲讲推理，从这一讲开始讲训练（参数从哪来）；后续训练相关的讲（反向传播、LoRA 等）接在 20 之后。课程目录的「第 N 讲」由 order 排序自动生成。
- **MCP 讲按 2026-07-28 规范写**（2026-12-28 再次核对仍是当前版本）：无状态，去掉了 `initialize` 握手与 `Mcp-Session-Id`，新增 `server/discover`，结果必带 `resultType`，Streamable HTTP 请求必带 `Mcp-Method` / `Mcp-Name` 头；实验 01 可切回 2025-11-25 握手式对照。规范再更新时改 `labs-src/mcp/weather_server.py` 与 `article.src.md` 后重跑 `toy.py`（文章和实验页的报文都由它生成）。
- **课程文章里的表格与行内代码**（2026-10-19）：`Base.astro` 里 `.prose table` 在 ≤720px 时变为块级、表内横向滚动；行内 `code` 允许任意处断行（`overflow-wrap:anywhere`），避免长 API 名把手机页面撑宽。
- **课程三篇结构（2026-10-16 本人决定）**：基础篇（order < 4）→ 模型篇（4 ≤ order < 99）→ **Agent 篇（order ≥ 99）**（2026-10-22 起由 ≥ 100 改为 ≥ 99：`prompt-engineering` 排 99，作为 Agent 篇第一讲；`src/data/course.ts` 模型篇 `until: 99`）。Agent 篇的骨架参考了市面上一门 Agent 工程课的目录顺序（工具调用 → Loop → 上下文/记忆 → RAG → MCP → 流式 → Trace/Eval → 网关与编排 → 框架全景），采用的是"先手写、后看框架"的顺序，**不吸收**它的 Node/前端工程内容。本人决定：先立项写出全部讲，缺什么等他自学时发现再补；模型篇先补齐（反向传播 30、LayerNorm 35、LoRA 40、模型评测 45）再写 Agent 篇。

- **账号与计费（2026-10-14 本人确认）**：自建账号，D1 不用 PG；不设密码，Passkey 为主、邮箱验证码注册与兜底、TOTP 可选（未做）；每账号同一时间只允许 1 个会话，新登录踢掉旧会话；只做买断，不做订阅；买全套包含以后新增的讲；收款复用 door4ai.com 的 pay-api（接口文档待本人提供）；记录注册来源（首次/最后触达 UTM、ref 渠道码、来源问卷）。设计文档：https://claude.ai/code/artifact/9679fc7a-0fe4-4323-86f1-65cbb1cc005f
- 两步验证只在「邮箱验证码登录」时要求；Passkey 登录不需要（Passkey 本身就是强认证）。新注册的第一次登录不要求（还没开）。
- 后台不做自建管理员账号：身份来自 Cloudflare Access + `ADMIN_EMAILS`，所有写操作记 `audit_log`。
- 门禁规则：`/admin/` 走后台校验；`/` `/ai/` `/login/` `/pricing/` 公开；`/resources/` `/dl/` `/account/` 需登录；`/posts/<slug>/` 与对应 `/labs/<name>/` 按文章：`access: free` 登录即可，属于 series 的需要 `series:<name>` 或 `post:<slug>` 权益（或 `all`，或 ADMIN_EMAILS）。

## 5. 当前状态

- [x] **按新标准重写还停在旧标准的 28 讲**（2026-12-28 本人放行；图文、一小步一小步、贯穿算例、静态分镜 SVG、「停一下」、KaTeX、无视频，标准见 skill `write-lesson` 第 4、5 节，样板 `attention-qkv` 与 `tool-calling`）。按课程顺序分 4 批，每讲一个写手 + 一个审校，各在独立 git worktree 里写，一批合并、验收、推送完再开下一批：
  - [x] 第 1 批 基础篇：`computer-anatomy` 2 · `internet-basics` 2.5 · `git-github` 3 · `cloudflare-basics` 3.5 · `ai-coding-tools` 3.8（2026-12-28）
  - [x] 第 2 批 模型篇：`tokenizer-llm` 4 · `multihead-gqa` 7 · `mlp` 8 · `kv-cache-quantization` 10 · `weight-quantization` 12 · `mixture-of-experts` 15（2026-12-28）
  - [x] 第 3 批 模型篇：`gradient-descent` 20 · `residual-connection` 25 · `backpropagation` 30 · `layernorm` 35 · `lora` 40 · `rlhf-alignment` 42 · `model-evaluation` 45（2026-12-28）
  - [x] 第 4 批 Agent 篇：`agent-loop` 105 · `agent-harness` 107 · `context-window` 110 · `rag-embedding` 115 · `mcp` 120 · `browser-computer-use` 122 · `streaming` 125 · `trace-eval` 130 · `gateway-orchestration` 135 · `agent-frameworks` 140（2026-12-28）

- [x] 仓库、Pages、域名、首篇文章全部上线（2026-10-13）
- [x] 本机 `~/Documents/Agents/door4ai-lab` 已与 GitHub 同步
- [x] 首页改为入口模块布局；新增 /ai/ 课程目录与 /resources/ 资源库（2026-10-13）
- [x] 安装包镜像上线并验证：12 个文件（FlClash v0.9.0 ×6、Claude 2.37337.1 ×5、Codex/ChatGPT.dmg ×1），登录后点击即下，支持断点续传（2026-10-14）
- [x] 新增《注意力里的 Q、K、V 到底在干什么》+「注意力实验室」六个实验，排为第 1 讲（order 5），KV Cache 顺延为第 2 讲（2026-10-14）
- [x] 注意力讲重写为一词多义主线 + Qwen3-0.6B 真实数据（00–07 八个实验 + 动画 ScaledDotProduct）；多头、参数量、MLP 移出，新增《MLP：注意力之后，每个词自己查一查》(order 8，4 实验)；全站接入 KaTeX（2026-10-19）
- [x] 用 HTML/Unicode 拼的公式全部迁移到 KaTeX（2026-12-28，随重写完成）
- [x] 新增入门讲《电脑里到底有什么：CPU、GPU、内存、显存与 Docker》+ 五个等距图解实验，排在课程最前（order 2）（2026-10-14）
- [x] 新增《Token 是什么：一句话是怎么进出大模型的》+「Token 实验室」七个实验（00–06），排为第 2 讲（order 4，在硬件讲与注意力讲之间）（2026-10-14）
- [x] 新增入门讲《Git 和 GitHub：代码的时光机与云端仓库》+「Git 实验室」五个实验，排为 order 3（硬件讲之后、Token 讲之前）（2026-10-15）
- [x] 新增入门讲《我们是怎么连上互联网的：IP、DNS、路由与 DNS 污染》+「网络实验室」七部分（00 比方 + 01–06 实验），order 2.5（2026-10-15）
- [x] 新增纯文字讲《Cloudflare 是做什么的：一张全球网络上的五类功能》（order 3.5，网络讲(2.5)与 Git 讲之后、Token 讲之前；无实验页，正文内嵌一张请求路径 SVG 图）（2026-10-16）
- [x] 新增《梯度下降是什么：模型是怎么把参数一点点调对的》+「梯度下降实验室」五个实验 + 两段 Manim 动画（Descent1D、Gradient2D），order 20，排在 KV Cache 之后，作为训练相关内容的第一讲（2026-10-16）
- [x] 新增《残差连接为什么必不可少：深网络是怎么训得动的》+「残差连接实验室」00–04 + 两段 Manim 动画（GradientHighway、ResidualStream），order 25，梯度下降之后（2026-10-16）
- [x] 模型篇补齐 4 讲（2026-10-16）：《反向传播是怎么算梯度的》(order 30，5 实验 + 2 动画)、《LayerNorm 为什么必需》(35，6 实验 + 2 动画)、《LoRA 为什么省参数》(40，6 实验 + 2 动画)、《模型怎么评测》(45，6 实验 + 2 动画)
- [x] Agent 篇前三讲（2026-10-19）：《大模型怎么调用工具》(order 100，6 实验 + 2 动画)、《Agent Loop》(105，6 实验 + 2 动画)、《上下文窗口是 Agent 的工作记忆》(110，6 实验 + 2 动画)
- [x] Agent 篇第 4–7 讲（2026-10-19）：《Embedding 与 RAG》(115)、《MCP》(120)、《流式输出》(125)、《Trace 与 Eval》(130)，各 6 实验 + 2 动画
- [x] 课程规划 14 讲全部上线（2026-10-19）：最后一批《AI 写代码是怎么回事》(3.8，5 实验 + 1 动画)、《多模型网关与多 Agent 编排》(135，6 实验 + 2 动画)、《Agent 框架全景》(140，纯文字)
- [x] 模型篇补充四讲（2026-10-19）：《多头注意力与 GQA》(order 7)、《模型量化》(12)、《MoE 混合专家》(15)、《RLHF 与偏好对齐》(42)，各 6 实验 + 2 动画
- [x] 新增《Harness 是什么：模型外面那层替它动手的程序》（order 107，Agent Loop 之后、上下文窗口之前，作为 Agent 篇总纲；5 实验 + 2 动画）；RLHF 讲末尾加「Agent 的强化学习」一节 + 实验 06（2026-10-19）
- [x] 新增《Scaling Laws：模型、数据、算力该怎么配》（order 38，预训练之后、LoRA 之前；按新标准图文写，8 张分镜图 + 实验 01–06；无视频）（2026-10-22）
- [x] 新增《后训练是什么：只会续写的基座模型，是怎么变成助手的》（order 41，LoRA 之后、RLHF 之前；按新标准图文写，贯穿算例「17 × 3」，7 张分镜图 + 实验 01–05；无视频）（2026-10-22）
- [x] 新增《推理模型：为什么让模型多想一会儿，答案会更好》（order 43，RLHF 之后、模型评测之前；按新标准图文写，贯穿算例「12 个一箱 × 3 箱 − 7」，9 张分镜图 + 实验 01–06；无视频）（2026-10-22）
- [x] 新增《Prompt 工程：怎么跟模型把话说清楚》（order 99，Agent 篇第一讲；按新标准图文写，贯穿算例「网店评论分好评 / 中评 / 差评」，8 张分镜图 + 实验 01–05；无视频）（2026-10-22）
- [x] 新增《AI 怎么浏览网页、操作电脑：眼睛、手和权限》（order 122，MCP 之后、流式输出之前；5 实验 + 1 动画）（2026-10-19）
- [x] 新增《向量、矩阵乘法与 softmax：读懂大模型需要的全部数学》（order 4.5，Token 讲之后、注意力讲之前；按新标准图文写，15 步、12 张分镜图、5 个「停一下」+ 6 个实验，无视频）（2026-10-22）
- [x] 新增《模型是怎么看图的：一张图怎样变成一串 token》（order 48，模型篇最后一讲；按新标准图文写，10 张分镜图 + 6 个实验，无视频）（2026-10-22）
- [x] 新增《位置编码与 RoPE：注意力怎么知道谁在前谁在后》（order 6，注意力讲之后、多头 GQA 讲之前；按新标准图文写，沿用注意力讲的四个 token，11 张分镜图 + 实验 01–05；无视频）（2026-10-22）
- [x] 新增《预训练是什么：模型是怎么从一大堆文字里学会说话的》（order 37，LayerNorm 之后、Scaling Laws(38) 与 LoRA 之前；按新标准图文写，贯穿算例「我爱吃米饭。」+ 7 token bigram，13 张分镜图、3 个「停一下」+ 实验 01–06，含页内真实训练的字符级小模型；无视频）（2026-10-22）
- [x] 并行补写模型篇三讲（2026-10-22，按新标准图文写，无视频）：《推理服务：一张卡怎么同时伺候几百个用户》(order 13，12 张分镜图 + 实验 01–05)、《过拟合与泛化：模型背熟了训练题，为什么还是会考砸》(22，17 张分镜图 + 实验 01–07)、《分布式训练：一张卡放不下的模型是怎么训出来的》(39，12 张分镜图 + 实验 01–05)
- [x] 并行补写第二批（2026-10-22，按新标准图文写，无视频）：《蒸馏：小模型怎么向大模型学》(order 44，9 张分镜图 + 实验 01–05，含页内老师→学生 MLP 真训)、《扩散模型：AI 是怎么从一片噪声里画出图的》(50，模型篇最后一讲，15 张分镜图 + 实验 01–06，含页内小网络真训与解析最优预测对照)
- [ ] **Agent 安全（agent-security，order 132）未完成**：写手中途一次回复被安全分类器拦下，主会话没有让别的写手接着生成，等本人决定重写（可收窄为防御分层与权限设计）还是不做。半成品（model.js、article.src.md 草稿）未入库，只在当时会话的临时目录里。
- [x] reasoning-models（43）末段的「下一讲」已改为蒸馏，再下一讲模型评测（2026-12-28）
- [ ] 待补查（重写第 1 批留下的；正文里都已写明是示意、假设或推算）：
  - computer-anatomy：RTX 4090（Ada）单次乘加延迟官方没公布，沿用 Volta 一代公布的 4 拍；macOS 给 GPU 的统一内存比例苹果没有公布；docker build / push / run 没有实跑（本机 Docker 未启动）
  - internet-basics：绕远系数 1.5（公开 ping 反推约 1.63）；加密 DNS 服务器被封的测量只查到 2020–2021 年
  - git-github：命令输出来自 git 2.56.0，官网最新是 2.98.0，换版本后重跑 `toy.py` 核对；真实 GitHub 上没有推送或开过 PR，PR 页面按官方文档写
  - cloudflare-basics：普通套餐的大陆访问者被带到哪个节点，没有官方说明；价格表是 2026-12-28 的快照，R2 新价 2027-01-01 生效
  - ai-coding-tools：各工具的权限模式名与默认值变化很快，下次改这讲要重新核对（Cursor 已于 2026-11-30 改名 Grok Build，`docs.cursor.com` 跳转到 `docs.grok.com/build`）
- [ ] 待补查（重写第 2 批留下的；正文里都已写明是示意、假设或推算）：
  - tokenizer-llm：5 个候选的分数是示意，没有真跑 Llama-3-8B；Llama 3 的切分按公开词表自己实现，没有用 Meta 官方分词器对照
  - mlp：真实神经元数据沿用 `mlp-data.js`，没有下载权重重跑；SwiGLU 的提升来自「门」是从论文表格读出来的，论文自己没下结论
  - kv-cache-quantization：每组 scale、zero 各占 16 位是假设（KIVI 没写存储格式）；DeepSeek-V2 少 93.3% 的拆法是按公开参数推算
  - weight-quantization：llama.cpp README 的 29.2 → 71.9 token/s 没写测试机器；GPTQ 手算是只对一个 x 的简化版
  - mixture-of-experts：专家并集（222 / 256 等）假设 token 均匀随机选专家，没有真实路由的统计
- [ ] 待补查（重写第 3 批留下的；正文里都已写明是示意、假设或推算）：
  - gradient-descent：「损失突然飙升常见原因是学习率相对曲率太大」是由 2/a 推出的通行说法；两篇 Hessian 谱论文（Sagun、Ghorbani）只核对了摘要
  - residual-connection：GPT-2 的 N = 24 按 nanoGPT 的写法推，论文没说明怎么数；30 层网络删层的具体数字只对实验页这份代码成立（换 6 组随机数，差别一直在）
  - backpropagation：186 天假设一次前向 1 ms；本机没装 PyTorch，autograd 的描述只对照了官方文档和源码
  - layernorm：「常见开源大模型都用 RMSNorm」每家只核对了部分版本，DeepSeek-V4 的 config 没取到；实验 04、05 的结论只对 16 维小网络成立
  - lora：显存 16.3 GB / 5.9 GB 是权重 + 优化器状态的推算，没有实测训练显存
  - rlhf-alignment：Codex 官方提示指南里「模型在 apply_patch 格式上训练过」那句 2026-12-28 已找不到，正文改成不引用它
  - model-evaluation：Terminal-Bench 官网没写误差条算法，「只算了作答的随机」是从宽度推断；benchmark 状态表是 2026-12-28 的快照，下次改这讲要重新核对
- [ ] 待补查（重写第 4 批留下的；正文里都已写明是示意、假设或推算）：
  - 模型名、价格、缓存倍率（Claude Sonnet 5.6：输入 $2、输出 $10、读 0.05 倍、写 1.25 倍）是 2026-12-28 的快照；`agent-loop`、`agent-harness`、`context-window` 三讲用同一组倍率，改一处要一起改
  - 十讲都没有用真实 API 密钥发过请求，模型那一侧的便条和回答是沿用或按规则写好的，正文已说明；agent-frameworks 的框架代码只查了语法和官方源码，没有安装运行
  - browser-computer-use：Playwright MCP 的工具数、清单格式按 1.64.1 实测，升级 playwright 后重跑 `measure.mjs`；Claude 的分辨率档位与防护数字会变
  - trace-eval：OpenTelemetry GenAI 约定仍是 Development 状态，字段名会改
  - gateway-orchestration：三档模型的正确率、自报把握的分布、可用率与限流比例都是示意；状态页的 99.84% / 99.92% 是 2026-12-28 的滚动值
- [ ] 待补查（第一批并行写手标注的）：INT8 按每权重 8.125 位（组 128 + FP16 scale）是写手自设；Orca / SGLang 论文出处凭记忆。分布式训练讲 405B 气泡 48%（假设 m = 16）与每卡 6.7 GB 是推算；激活值 34sbh 按 GPT 结构，对 Llama 为量级估算
- [x] **新写 36 讲，全部上线**（2026-12-28，本人要求继续挖掘话题、至少 20 个子 agent 同时写）；课程共 79 讲：
  - 基础篇：`program-process` 2.3 · `http-api-json` 2.6 · `command-line` 2.8 · `reading-code` 3.1 · `database-basics` 3.4 · `deployment` 3.6
  - 模型篇：`random-variance` 4.8 · `two-layer-induction` 8.5 · `sparse-attention` 11 · `linear-attention-hybrid` 11.5 · `model-files` 12.5 · `llm-nondeterminism` 13.5 · `muon-optimizer` 36 · `policy-gradient-ppo` 41.5 · `on-policy-distillation` 44.5 · `hallucination` 45.5 · `ai-text-detection` 45.6 · `superposition-sae` 46 · `image-autoencoder` 49 · `flow-matching` 51 · `video-generation` 54 · `sound-to-tokens` 55 · `speech-recognition` 56 · `audio-tokens-tts` 58
  - Agent 篇：`tool-design` 102 · `agent-memory` 116 · `code-search` 117 · `web-search-deep-research` 117.5 · `text-to-sql` 118 · `code-as-action` 121 · `agent-skills` 121.5 · `agent-sandbox` 123 · `async-tasks` 126 · `realtime-voice` 127 · `long-running-agents` 136 · `durable-agent` 137
- [ ] 待补查（新写 36 讲留下的；正文里都已写明是示意、假设或推算）：
  - 产品行为、价格、模型名、接口字段都是 2026-12-28 的快照，改到相关讲时重新核对：`http-api-json`、`async-tasks`、`code-as-action`、`agent-skills`、`agent-sandbox`、`agent-memory`、`video-generation`、`hallucination`（SimpleQA / AA-Omniscience 排名）、`text-to-sql`（Spider 2.0-Lite）、`ai-text-detection`（查重平台实测）
  - Agent 篇新讲都没有用真实 API 密钥调过模型，模型写的便条按规则模拟，正文已说明；`command-line`、`program-process`、`agent-sandbox` 的命令只在 macOS 上实跑过
  - 声音类（`sound-to-tokens`、`speech-recognition`、`audio-tokens-tts`、`realtime-voice`）的播放和麦克风只在无头 Chrome 里确认能用，没有人耳听过，也没有在 Safari / iPhone 上试过
  - `linear-attention-hybrid`、`two-layer-induction`、`image-autoencoder`、`superposition-sae` 等讲页内训练得出的数字只对那份代码和随机种子成立
- [ ] 全部新稿只在 Chrome 里看过，没有在 Safari、Firefox 和真手机上测过
- [ ] 本人自学时发现缺口再补
- [ ] 没有统计/分析（可考虑 Cloudflare Web Analytics，免费，一行脚本）
- [x] 账号系统第 0 期代码完成并推送（默认关闭，线上行为不变）：邮箱验证码注册/登录、Passkey、单会话、注册来源、门禁、登录/账号/购买占位页；本地端到端 22/22 通过（2026-10-14）
- [x] **启用账号系统**（2026-10-14，Claude 在内置浏览器操作，登录由本人完成）：D1 `door4ai-lab`（APAC，id 34ef8e2c-d102-4a24-9acd-7f209f4ce41e）建表 17 张并绑定 `DB`；Turnstile 小组件「Door4AI Lab login」（主机名 door4ai.com，含子域）；Access 新应用「Door4AI Lab Admin」保护 `lab.door4ai.com/admin` 与 `/api/admin`，策略 Only me；Resend 用已验证的 door4ai.com 发信（发件人 login@door4ai.com，API key「door4ai-lab login codes」仅发送权限、仅 door4ai.com）；Pages 变量：AUTH_ENABLED=1、ADMIN_EMAILS、MAIL_FROM、TURNSTILE_SITE_KEY、ACCESS_TEAM_DOMAIN、ACCESS_AUD 为文本，RESEND_API_KEY、TURNSTILE_SECRET、TOTP_ENC_KEY 为 Secret。Cloudflare Email Sending 需 Workers 付费版，未开。
- [x] 本人线上登录验证通过（邮箱验证码，注册 + 欢迎页 + 问卷），随后经本人同意删除旧 Access 应用「Door4AI Lab」；匿名访问课程 / 实验页已确认跳转本站登录页，课程目录公开（2026-10-14）
- [x] `SYNC_KEY` 已改为 Secret（值不变）（2026-10-14）
- [ ] 加学员（支付上线前）：启用后台后直接在 /admin「用户 → 开通课程」里填邮箱（对方没注册也行）；未启用后台时执行 `npx wrangler d1 execute door4ai-lab --remote --command "INSERT INTO entitlements (id,user_id,scope,source,starts_at) SELECT lower(hex(randomblob(13))), id, 'series:ai-mastery', 'grant', unixepoch()*1000 FROM users WHERE email='学员邮箱'"`
- [x] 两步验证（TOTP，Apple 密码可直接添加）+ 10 个恢复码 + 防重放；后台 /admin（概览、用户、渠道码、日志）。本地 43/43 + 9/9 通过（2026-10-14）
- [x] 启用后台：`/admin` 的 Access 应用与三个变量已随账号系统一起启用（2026-10-14，见上）
- [x] 第 1 期 买断支付代码完成并上线（2026-10-15，已合入 main）：课程站直连支付宝（本人决定，不经 pay-api / yz-pay）；电脑走 `alipay.trade.page.pay`、手机走 `alipay.trade.wap.pay`；异步通知验签 + 金额核对 + 幂等开通；回跳页轮询、通知丢失时主动查单补单；后台「订单」（筛选、退款并收回权限）与「渠道 → 价格」（默认价 + 渠道专属价）。**价格按学员首次触达的渠道码定，注册后固定**（本人：抖音来的 399，中小学家长群来的 1299 等）。本地模拟支付宝端到端 30/30，账号 43/43、JWT 9/9 全过。
- [x] 线上 D1 已执行 `migrations/0002_payments.sql`（2026-10-15，本人授权，Claude 经控制台会话执行；默认价 399 已种入）
- [ ] 支付宝凭据（本人提供，设为 Pages **Secret**）：`ALIPAY_APP_ID`、`ALIPAY_PRIVATE_KEY`（应用私钥）、`ALIPAY_PUBLIC_KEY`（**支付宝公钥**，不是应用公钥），在 ECS `/etc/yz-pay.env`。需确认：应用是「公钥模式」不是「证书模式」；已签约「电脑网站支付」「手机网站支付」。三个变量不全时购买页显示「在线购买即将开放」，不影响其它功能。
- [ ] 上线前：/admin 建渠道码（如抖音、家长群）并设价；先用 0.01 元真实付一笔 + 后台退款走通。
- [ ] 可选：对账定时任务（Pages 没有 cron，需单独 Worker）。
- [ ] 哪几讲免费试听未定（在文章 frontmatter 写 `access: free` 即可）

## 6. 工作日志（倒序，每次工作追加一条）

- **2026-12-28 · Claude（新写 36 讲，课程 43 → 79 讲）** — 本人要求「话题继续挖掘，至少 20 个子 agent 一起写」。做法：10 个只读 agent 从不同角度挖出 97 个候选（没入选的 33 题存进 `labs-src/_backlog/topics.md`）→ 选 36 讲，写总目录划清「管什么 / 不管什么」→ 24 路并行，每讲一个写手 + 一个审校，各在独立 worktree → 12 个只看成稿的事实审计查了 1964 条，挑出 78 处问题（17 处写错）→ 10 个统稿人各管相邻约 8 讲，改审计问题、157 处衔接句、重复与叫法，再各配一个复核 → 主会话看图、合并、全量检查。生成方式都是 `python3 labs-src/<slug>/toy.py`（只用标准库，多数另需 node），例外写在各讲 toy.py 开头：
  - `program-process`（2.3）：从 0 数到 3 的四行程序翻成 7 种玩具指令、跑 17 条；同一程序开两份、关掉后丢什么、父子进程、端口占用、两台机器的会话。14 图、6 个「停一下」、6 个实验。
  - `http-api-json`（2.6）：留言网站的一次 GET（75 B）和一次 POST（146 B）逐字节拆开，Content-Length 写错会怎样、状态码、谁该重试、密钥放哪，最后套到一次大模型调用。15 图、5 个「停一下」、5 个实验。
  - `command-line`（2.8）：6 行、91 B 的 app.log，`grep ERROR app.log | cut … | sort | uniq -c` 一站站走；拆词、引号、星号、PATH、三个口、退出码、危险命令。toy.py 在临时文件夹里真跑命令。17 图、8 个「停一下」、6 个实验。
  - `reading-code`（3.1）：15 行的奶茶店单子走 15 步得 61；变量、列表、字典、循环、函数、报错怎么读、JavaScript 对照，毕业题是 Agent Loop 的真代码。13 图、7 个「停一下」、6 个实验。
  - `database-basics`（3.4）：8 行留言表：四句 SQL、索引、100 万行实测、两人同时点赞丢一个、事务与断电、两表相连、参数化。实测重跑用 `measure.py`。15 图、6 个「停一下」、6 个实验。
  - `deployment`（3.6）：给留言板加「AI 帮我润色」：localhost、构建、密钥、流水线、换版本时 40 个请求丢几个、回滚与改表。14 图、6 个「停一下」、6 个实验。
  - `random-variance`（4.8）：一枚 ±1 的硬币从抛 1 次到 128 次：方差、标准差、√n、正态、平均的 1/√n、点积的 √d、初始化取多大。12 图、5 个「停一下」、6 个实验。
  - `two-layer-induction`（8.5）：「叫张伟来了，张」用手搭的两层注意力猜出「伟」（0.898），一层做不到；归纳头，页内真训一层与两层小模型。12 图、4 个「停一下」、6 个实验。
  - `sparse-attention`（11）：12 个 token 的消息里找「密码 7」：全看 78 对、窗口 42 对、挑 2 个、先合并再挑；七个公开模型的两笔账。各模型比例由公开 config 推算。12 图、5 个「停一下」、6 个实验。
  - `linear-attention-hybrid`（11.5）：2 × 2 的本子写三条消息：只加不减读出 (8, 1.2)，先减再写读出 (5, 0)；遗忘、容量、混合比例。18 图、4 个「停一下」、6 个实验。
  - `model-files`（12.5）：把量化讲的 2 × 4 矩阵写成 82 B 的 safetensors，再对账真的 Qwen3-0.6B 文件夹；分片、GGUF。`facts.py` 联网重取文件头（不取权重）。14 图、7 个「停一下」、6 个实验。
  - `llm-nondeterminism`（13.5）：「上海在」后面三个候选：两遍抽中同一个的机会 38%；温度 0 时 128 + 0.5 + 0.5 − 120 按不同顺序加得 8 或 9。14 图、5 个「停一下」、6 个实验。
  - `muon-optimizer`（36）：更新量 (5, 4; 4, 5) 两个方向是 9 倍和 1 倍，Adam 丢掉一个方向，1.5x − 0.5x³ 反复套八次把两边都拉到 1。toy.py 要跑 30–95 s。13 图、4 个「停一下」、6 个实验。
  - `policy-gradient-ppo`（41.5）：沿用后训练的「17 × 3」：ln p 从哪来、基准线把方差 0.0961 降到 0.0205、新旧概率之比、裁剪、PPO 对 GRPO。11 图、4 个「停一下」、5 个实验。
  - `on-policy-distillation`（44.5）：「12 × 3 =」后面老师 0.95 / 0.05、学生 0.70 / 0.30：逐字得分、反向 KL、两个方向的脾气、多个老师。13 图、6 个「停一下」、6 个实验。
  - `hallucination`（45.5）：20 句生日语料，只出现一次的占 20%；考试规则怎样鼓励瞎猜、扣分门槛 t/(1 − t)、校准、四类对策。12 图、4 个「停一下」、6 个实验。
  - `ai-text-detection`（45.6）：甲乙两句逐 token 的意外程度、1000 篇作文里标红的四个有三个冤枉、绿名单水印（16 个里 11 个绿）。页内语料约 440 KB。15 图、5 个「停一下」、5 个实验。
  - `superposition-sae`（46）：三个意思挤进 2 个数（互隔 120°），稀疏时读得回、一起来就丢；2 → 4 → 2 的稀疏自编码器把方向找回来。15 图、4 个「停一下」、6 个实验。
  - `image-autoencoder`（49）：两像素的图压成一个数再还原；VAE 的那一项、发糊、码本与编号。改了 core.js 先跑 `train.mjs`。14 图、5 个「停一下」、6 个实验。
  - `flow-matching`（51）：一个像素、黑白两张图、噪声 0.5：1 步落在 0、2 步 0.46、4 步 1.0；重新配对、少步蒸馏。实验页由 `lab.src.html` 生成。13 图、4 个「停一下」、6 个实验。
  - `video-generation`（54）：5 帧 4 × 4 的白点压成 8 个 token；三维位置、全看与分开看、Wan 2.1 480p 的 32,760 个 token 与时长价格。实验页由 `lab.src.html` 生成。15 图、5 个「停一下」、6 个实验。
  - `sound-to-tokens`（55）：8 个采样点逐条和余弦做点积得 0、8、0、4、0；混叠、频谱图、mel、Whisper 的 30 s → 1,500 个 token。17 图、6 个「停一下」、6 个实验。
  - `speech-recognition`（56）：4 帧里 15 种写法压成「你好」，加起来 0.5686，填表得同一个数；CTC 对编码器加解码器、错误率。16 图、6 个「停一下」、6 个实验。
  - `audio-tokens-tts`（58）：(2.3, −0.8) 过三层码本，误差 1.53 → 0.53 → 0.13；k-means、错开写、流式播放。改了 core.js 的编码部分先跑 `train.mjs`（约 4 min）。12 图、5 个「停一下」、6 个实验。
  - `tool-design`（102）：「小王上周买的耳机到哪了？」用三版工具各跑一遍；合并接口、字段、编号、报错写法，12 个小任务评一次。12 图、4 个「停一下」、6 个实验。
  - `agent-memory`（116）：30 天四次会话、四条记忆，相关 + 时近 + 重要三项打分，写入前对账、失效日期、常驻与按需、180 天模拟。13 图、5 个「停一下」、6 个实验。
  - `code-search`（117）：五个文件的小网店、三个问题；grep、三字母索引、符号表、代码地图、向量、哈希树更新。15 图、4 个「停一下」、5 个实验。
  - `web-search-deep-research`（117.5）：12 个虚构网页的小互联网，「周日哪座图书馆关得晚」；来源去重、冲突、何时停、引用覆盖与准确。12 图、4 个「停一下」、5 个实验。
  - `text-to-sql`（118）：同一句「一共卖了多少」得到 280 / 200 / 560；给模型看什么、三道自查、只读账号、按结果评。9 图、5 个「停一下」、6 个实验。
  - `code-as-action`（121）：「谁的差旅超了预算」从 7 次调用变成 2 次；中间结果不进上下文、写错再改、权限在门口逐次查。12 图、4 个「停一下」、6 个实验。
  - `agent-skills`（121.5）：写周报的 skill 走五次请求看哪个文件何时进上下文；用 10 句话考那一行说明的精确率和召回率。11 图、4 个「停一下」、5 个实验。
  - `agent-sandbox`（123）：tidy.py 的六个动作逐个过内核门口的表；路径化简、读写分开、网络代理、三种隔离层级。只讲失手，不讲攻击。`real_run.py` 只能在 macOS 上重跑。13 图、5 个「停一下」、5 个实验。
  - `async-tasks`（126）：125 s 的测试碰上 60 s 断开的网关：任务编号、轮询间隔的账、谁来问、回调去重、取消。14 图、5 个「停一下」、6 个实验。
  - `realtime-voice`（127）：一句带两次停顿的话：等 100 / 300 / 500 ms 各误切几次、按内容判断、1,200 ms 的链路、插话与历史、回声消除。14 图、5 个「停一下」、6 个实验。
  - `long-running-agents`（136）：六项功能的记账网页：不留交接 48 万 token，留交接 23.2 万；功能清单、进度文件、每项一次提交、压缩还是重置。14 图、5 个「停一下」、6 个实验。
  - `durable-agent`（137）：查酒店、付 480 元、发邮件，6 个断点：从头再来 3 个会付两遍，记日志剩 1 个，加编号 0 个；等人批准、按能不能重复分三类。12 图、6 个「停一下」、6 个实验。
  - 统稿：78 处审计问题全部改好（例如 HTTP 讲「500 再试一两次」区分 GET 与 POST，命令行讲补上 zsh 窗口默认不认 `#` 注释，稀疏注意力讲去掉一条有反例的定论）；157 处衔接句逐条处理；「上一讲 / 下一讲 / 再下一讲」按目录逐条核对。跨讲统一：H100 的 BF16 算力都用 989.4 TFLOPS，「数学那一讲」改称「向量那一讲」，`prompt-engineering` 的 GSM8K 数字按 Wei 等 2022 原表改为 17.9% → 56.9%。`vectors-softmax` 标题由「读懂大模型需要的全部数学」改为「读懂大模型要反复用到的几种运算」（后面多了方差一讲；本人若要改回，只动 `article.src.md` 的 title）。示例报文里的模型名仍有 claude-sonnet-5-5 与 5-6 两种，都有效，没有统一
  - 验收：`npm run build` 通过（88 页）；79 讲文章页与实验页 1440 浅色 / 390 深色 / 1512 浅色无横向滚动、无脚本错误、KaTeX 无报错，图内文字无重叠（扩散讲 ε̂ 的帽子和推理模型讲的美元金额是误报）；个人信息检索 0
  - 线上核对（Chrome 登录状态）：课程目录 79 讲、顺序正确；79 讲正文与 77 个实验页逐字对照本地构建，154 页完全一致，`git-github` 与 `cloudflare-basics` 只差 Cloudflare 的邮箱混淆；77 个实验页在线上按 390 / 1440 宽各加载一遍，无横向滚动、无公式报错。

- **2026-12-28 · Claude（重写旧讲，第 4 批：Agent 篇 10 讲；28 讲全部重写完）** — 做法同第 1 批。slug、order 不变，现有实验全部保留；各讲视频与 Manim 源码已删除。全部只用 Python 标准库 + node：
  - `agent-loop`（105）：「北京和上海现在哪个更热？」三圈 193 / 258 / 323 = 774 token，发送总量按圈数平方涨，prompt cache 之后几乎成直线；ReAct、三道兜底、重试与成功率。13 图、6 个「停一下」、6 个实验。
  - `agent-harness`（107）：把端口从 8080 改成 9090 的 8 次调用，逐个拆掉六个部件看怎么坏；前缀缓存逐 token 对齐、三种编辑格式。13 图、4 个「停一下」、5 个实验。`harness.js` 是文章和实验页共用的单一来源，改它后重跑 `toy.py`。
  - `context-window`（110）：订北京到上海出差的 15 圈对话对 6,000 的输入上限，四种压缩各丢什么、各花多少钱；注意力追上乘参数的点按只算看得见的一半格子是约 10.8 万（旧口径 5.4 万在实验 01 可切换）。16 图、4 个「停一下」、6 个实验。
  - `rag-embedding`（115）：虚构的 40 条咖啡馆手册，「牛奶开封后能放多久」；余弦、对比学习、切块、BM25、RRF、rerank。13 图、4 个「停一下」、8 个实验（新增 06、07）。改了实验页 `/*CORE*/` 段要重跑 `toy.py`。
  - `mcp`（120）：真的跑一个 166 行的天气 server，六步十条报文、两种传输、两种出错、审批。17 图、5 个「停一下」、7 个实验（新增 06）。
  - `browser-computer-use`（122）：1280 × 800 的模拟商城交给真的 Playwright MCP 跑；三种看法、三只手、坐标换算、五层权限。14 图、6 个「停一下」、5 个实验。
  - `streaming`（125）：19 个 token 的时间线，SSE 三块切在「海」字中间，半截 JSON，点停止。13 图、5 个「停一下」、8 个实验（新增 06、07）。依赖 `labs-src/tool-calling/toy.json`。
  - `trace-eval`（130）：11 个 span、6,000 ms 的一次运行，三层判分，裁判偏差，30 题成对比较。17 图、5 个「停一下」、7 个实验（新增 06）。
  - `gateway-orchestration`（135）：每天 10,000 个请求在三档模型之间分（全小 $3.50 答对 7,850，全大 $140 答对 9,630，先小后大 $38.57 答对 9,405）；重试、超时、备用与两种缓存；三座城市的任务拆不拆子 Agent（22 s 对 35 s，一圈查三城只要 17 s）。17 图、7 个「停一下」、6 个实验。文章里的网关代码由 `gateway.py` 真执行。
  - `agent-frameworks`（140，无实验页）：把手写循环一块块搬进 LangChain，再看图、存档、隐藏的提示词、怎么选。14 图、5 个「停一下」、5 道练习。`check_sources.py` 联网核对各框架源码里的类名与默认值。
  - 衔接句：`prompt-engineering`（17 处讲号改讲名，四处没变粗的小标题修好，两条宽公式拆行）、`tool-calling`（讲号改讲名；实验 03 手机上工具名被截、实验 04 两处文字重叠修好）。
  - 按本人要求修掉三讲旧瑕疵：`pretraining`（图 5 的「平均」与图 10 的刻度出画布，实验 05 两个标签重叠）、`distillation`（手机上 12 条超宽公式拆行；「隐藏单元」统一叫「神经元」）；`post-training` 那一条是检查脚本把「容易得多」误当成跳步用语，正文没有问题。
  - 43 讲总检查时一并修掉的旧瑕疵：`attention-qkv`（手机上 7 条超宽公式、图 6 标签、实验 07 标题）、`positional-encoding`（图 3、图 4 与实验 02 的标签，实验 03 公式）、`inference-serving`（手机上 12 条超宽公式）、`diffusion-models`（图 4 标签）、`reasoning-models`（实验 04 图例、「8 秒」改「8 s」）。总检查剩下的报警都是误报：扩散讲的 ε̂ 是故意叠上去的帽子，推理模型讲的「\$8,450 对 \$30」是美元金额。
  - 新增 `src/rehype-katex-punct.mjs`（见第 3 节）。
  - 验收：`npm run build` 通过；十讲文章页与实验页 1440 浅色 / 390 深色 / 1512 浅色无横向滚动、无脚本错误、KaTeX 无报错，图内文字无重叠；个人信息检索 0。
  - 线上核对（本人在 Chrome 登录后）：43 讲文章正文与 41 个实验页逐字对照本地构建，82 页完全一致；`git-github`、`cloudflare-basics` 两讲只差 Cloudflare 自动加的邮箱混淆（页面脚本会还原，读者看到的是正常邮箱）。41 个实验页在线上按 390 / 1440 宽各加载一遍，无横向滚动、无公式报错。

更早的日志（2026-10-13 至 2026-12-28 重写旧讲第 3 批）原文在 [HANDOFF_ARCHIVE.md](HANDOFF_ARCHIVE.md)，平时不用读，按需检索。

## 7. 下一步建议（接手者可直接挑一个做）

1. **课程规划（2026-10-16 立项，2026-10-19 全部写完上线）**：
   - 基础篇：`ai-coding-tools` 3.8 AI Coding 入门（Claude Code / Codex 怎么用，接 Resource 页）
   - 模型篇：`backpropagation` 30 反向传播 · `layernorm` 35 LayerNorm · `lora` 40 LoRA · `model-evaluation` 45 模型评测
   - Agent 篇：`tool-calling` 100 工具调用 · `agent-loop` 105 Agent Loop 与 ReAct · `context-window` 110 上下文与记忆 · `rag-embedding` 115 Embedding 与 RAG · `mcp` 120 MCP · `streaming` 125 流式输出（SSE）· `trace-eval` 130 Trace 与 Eval · `gateway-orchestration` 135 多模型网关与多 Agent 编排 · `agent-frameworks` 140 框架全景（14 张分镜图，无实验页）
   - 补充（2026-10-22）：`post-training` 41 后训练总览 · `scaling-laws` 38 Scaling Laws · `pretraining` 37 预训练 · `positional-encoding` 6 位置编码与 RoPE · `reasoning-models` 43 推理模型
   - 补充（2026-10-22）：`prompt-engineering` 99 Prompt 工程（Agent 篇第一讲）
   - 补充（2026-10-22 已写）：`vision-tokens` 48 模型怎么看图
   - 补充（2026-10-22 已写，并行）：`inference-serving` 13 推理服务 · `overfitting` 22 过拟合与泛化 · `distributed-training` 39 分布式训练 · `distillation` 44 蒸馏 · `diffusion-models` 50 扩散模型（`agent-security` 132 未完成）
   - 补充（2026-10-22 已写）：`vectors-softmax` 4.5 向量、矩阵乘法与 softmax（数学讲）
   - 补充（2026-10-19 已写）：`multihead-gqa` 7 · `weight-quantization` 12 · `mixture-of-experts` 15 · `rlhf-alignment` 42 · `agent-harness` 107 · `browser-computer-use` 122
2. **选题库**：`labs-src/_backlog/topics.md`，2026-12-28 由十个角度的只读调研挖出，33 题待写（每题带贯穿例子、步骤、实验和边界），另有 118 条「现有某讲该补一两句」的建议。优先级高的：`build-a-gpt`（把零件装成一个 GPT）、`word-vectors`、`decoding-strategies`、`calibration`、`logit-lens`、`synthetic-data`、`multi-token-prediction`、`training-stability`、`sycophancy`、`knowledge-cutoff`、`teaching-new-knowledge`、`image-editing`、`agent-reflection`、`packages-dependencies`。写完一题就从那个文件里删掉。
3. 给文章列表加按 tag 过滤。
4. 加 Cloudflare Web Analytics。

---

## 更新协议（强制）

每次工作结束前，接手的 AI 必须：

1. 更新顶部「最后更新」时间和更新者。
2. 第 5 节「当前状态」：勾掉完成项，补新待办。
3. 第 6 节「工作日志」：在最上方追加一条，格式 `**日期 · 谁** — 做了什么、改了哪些文件、线上是否验证`。
4. 若改了基础设施（DNS、Pages 设置、仓库授权、依赖版本），同步改第 2、3 节。
5. 若做了新的方向性决定，写进第 4 节。
6. 把 HANDOFF.md 和代码一起 commit、push 到 `main`。

本人（周业闰）口头或书面要求的变更优先级高于本文件；但变更后仍须回写本文件。
