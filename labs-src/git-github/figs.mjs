// 画文章的全部分镜图。由 toy.py 调用：stdin 是 toy.json 的内容，stdout 是 {fig1: '<figure>…</figure>', …}
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
const core = readFileSync(join(here, 'core.js'), 'utf8');
const { tx, rc, arrow, graph, card, dot, byteStrip, mkCommit, blobId } = new Function(core + ';return {tx,rc,arrow,graph,card,dot,byteStrip,mkCommit,blobId}')();
const D = JSON.parse(readFileSync(0, 'utf8'));
const C = D.commits;                                   // 编号 → {h, tree, parents, who, msg, files}
// 迷你 Git（JS）与 hashlib / 真实 git 的哈希必须一致
for (const [n, c] of Object.entries(C)) { const m = mkCommit({ files: c.files, parents: c.parents.map((p) => C[p].h), who: c.who, k: +n, msg: c.msg }); if (m.h !== c.h) throw new Error('提交 ' + n + ' 的哈希对不上：' + m.h + ' ≠ ' + c.h); }
const s7 = (n) => C[n].h.slice(0, 7);
const out = {}; let no = 0;
const fig = (key, w, h, label, body, cap) => { no++; out[key] = `<figure class="fig">\n<svg viewBox="0 0 ${w} ${Math.ceil(h)}" role="img" aria-label="${label}">\n${body}\n</svg>\n<figcaption>图 ${no}　${cap}</figcaption>\n</figure>`; };

/* ———— 三个区域 ———— */
const ZX = [4, 166, 328], ZW = 148;
function zones({ work, index, commits, act, H = 236 }) {
  let s = '';
  [['工作区', 'warn'], ['暂存区', 'accent'], ['仓库', 'ok']].forEach(([t, c], i) => { s += rc(ZX[i], 42, ZW, H - 44, { stroke: 'line', fill: 'paper', rx: 8 }) + tx(ZX[i] + ZW / 2, 64, t, { col: c, size: 16, anchor: 'middle', weight: 700 }); });
  const files = (x, list, y = 76) => { list.forEach(([name, rows, col]) => { const k = card(x + 8, y, ZW - 16, name, rows, { stroke: col || 'line', sw: col ? 2.2 : 1.4 }); s += k.svg; y += k.h + 8; }); return y; };
  files(ZX[0], work); if (index.length) files(ZX[1], index); else s += tx(ZX[1] + ZW / 2, 100, '空', { col: 'muted', anchor: 'middle' });
  if (!commits.length) s += tx(ZX[2] + ZW / 2, 100, '还没有提交', { col: 'muted', anchor: 'middle' });
  let y = 76; commits.forEach(([n, rows]) => { s += dot(ZX[2] + 24, y + 13, n, { r: 11 }) + tx(ZX[2] + 42, y + 18, s7(n), { col: 'ok', size: 14, mono: true, weight: 600 }); y += 30; y = files(ZX[2], rows, y) + 4; });
  if (act) { const [a, b, t, col] = act, xa = ZX[a] + ZW / 2, xb = ZX[b] + ZW / 2; s += arrow(xa, 32, xb, 32, { col, w: 2.4, head: 10 }) + tx((xa + xb) / 2, 20, t, { size: 14, mono: true, col, anchor: 'middle', weight: 600 }); }
  return s;
}
const V1 = ['hello'], V2 = ['hello', 'world'], RD = ['# demo'];
const up = (rows, c, k = 1) => rows.map((r, i) => i >= rows.length - k ? [r, c] : [r, 'muted']);
fig('fig1', 480, 178, '刚建好文件：工作区有 hello.txt，暂存区和仓库都是空的', zones({ work: [['hello.txt', up(V1, 'warn'), 'warn']], index: [], commits: [], H: 176 }), '文件刚写好，只在工作区里。橙框表示：工作区里的这份内容和暂存区不一样，还没有 add。');
fig('fig2', 480, 178, 'git add 之后暂存区里也有了 hello.txt', zones({ work: [['hello.txt', V1]], index: [['hello.txt', up(V1, 'accent'), 'accent']], commits: [], act: [0, 1, 'git add hello.txt', 'accent'], H: 176 }), '和上一张比，只多了中间那张蓝框卡片：<code>git add</code> 把文件此刻的内容抄了一份到暂存区。蓝框表示：暂存区里的这份内容和最新的提交不一样，等着提交。');
fig('fig3', 480, 178, 'git commit 之后仓库里有了第 1 个提交', zones({ work: [['hello.txt', V1]], index: [['hello.txt', V1]], commits: [[1, [['hello.txt', V1, 'ok']]]], act: [1, 2, 'git commit', 'ok'], H: 176 }), '右边多了第 1 个提交（绿框），编号 ' + s7(1) + '。三个区域里的内容一模一样，所以左边没有橙框，中间也没有蓝框。');
fig('fig4', 480, 232, '改了 hello.txt 又新建了 README.md，两处改动都在工作区', zones({ work: [['hello.txt', up(V2, 'warn'), 'warn'], ['README.md', up(RD, 'warn'), 'warn']], index: [['hello.txt', V1]], commits: [[1, [['hello.txt', V1]]]], H: 230 }), '看左边两张橙框卡片：hello.txt 多了一行，README.md 是新文件。中间和右边都没有变。');
fig('fig5', 480, 232, '只把 hello.txt 放进暂存区', zones({ work: [['hello.txt', V2], ['README.md', up(RD, 'warn'), 'warn']], index: [['hello.txt', up(V2, 'accent'), 'accent']], commits: [[1, [['hello.txt', V1]]]], act: [0, 1, 'git add hello.txt', 'accent'], H: 230 }), '暂存区里的 hello.txt 换成了两行的版本。README.md 没有 add，仍然只在工作区。');
fig('fig6', 480, 292, '第 2 个提交只包含 hello.txt 的新内容', zones({ work: [['hello.txt', V2], ['README.md', up(RD, 'warn'), 'warn']], index: [['hello.txt', V2]], commits: [[2, [['hello.txt', V2, 'ok']]], [1, [['hello.txt', V1]]]], act: [1, 2, 'git commit', 'ok'], H: 290 }), '仓库里多了第 2 个提交，第 1 个原样留着。README.md 不在任何一个提交里。');
fig('fig7', 480, 292, '从第 1 个提交里取回旧的 hello.txt', zones({ work: [['hello.txt', up(V1, 'warn'), 'warn'], ['README.md', up(RD, 'warn'), 'warn']], index: [['hello.txt', V2]], commits: [[2, [['hello.txt', V2]]], [1, [['hello.txt', V1, 'ok']]]], act: [2, 0, 'git restore --source=' + s7(1), 'warn'], H: 290 }), '箭头反过来了：从第 1 个提交里取出旧内容，写回工作区。hello.txt 又变成橙框，因为它和暂存区里两行的版本不一样了。仓库里的两个提交都没有动。');

/* ———— 13 个 byte 与哈希 ———— */
{ const b = byteStrip('hello\n', { W: 480, cell: 35.5 }); const h = blobId('hello\n');
  let s = b.svg + tx(2 + 3.5 * 36.5, 74, '头部 7 byte', { col: 'muted', anchor: 'middle', size: 15 }) + tx(2 + 10 * 36.5, 74, '文件内容 6 byte', { anchor: 'middle', size: 15 });
  s += arrow(240, 84, 240, 112, { col: 'muted' }) + rc(190, 114, 100, 32, { stroke: 'fg' }) + tx(240, 136, 'SHA-1', { anchor: 'middle', weight: 600 }) + arrow(240, 148, 240, 176, { col: 'muted' });
  s += `<text x="240" y="198" font-size="18" text-anchor="middle" textLength="456" lengthAdjust="spacing" style="font-family:var(--mono);fill:var(--muted)"><tspan font-weight="700" style="fill:var(--ok)">${h.slice(0, 7)}</tspan>${h.slice(7)}</text>`;
  fig('fig8', 480, 210, '13 个 byte 送进 SHA-1 得到 40 位哈希', s, '上排每格是一个 byte：大字是字符，小字是它的 16 进制值。灰色 7 格是 Git 加的头部，后面 6 格是文件内容。最下面是算出来的 40 位编号，绿色是平时显示的前 7 位。'); }

/* ———— 对象：提交 → 目录 → 内容 ———— */
{ const X = [4, 172, 340], W = 136; let s = '';
  ['提交', '目录', '文件内容'].forEach((t, i) => { s += tx(X[i] + W / 2, 18, t, { anchor: 'middle', weight: 700, col: i ? 'fg' : 'ok' }); });
  const row = (y, n, extra, lines_) => { const c = C[n], tr = c.tree.slice(0, 7), bl = blobId(c.files['hello.txt']).slice(0, 7);
    const k1 = card(X[0], y, W, s7(n), [['tree ' + tr, 'fg'], ...extra, ['名字和时间', 'muted'], [c.msg, 'muted']], { stroke: 'ok', titleCol: 'ok', sw: 2 }), k2 = card(X[1], y, W, tr, [['hello.txt', 'fg'], ['→ ' + bl, 'fg']], {}), k3 = card(X[2], y, W, bl, lines_.map((l) => [l, 'fg']), {});
    s += k1.svg + k2.svg + k3.svg + arrow(X[0] + W + 3, y + 35, X[1] - 3, y + 35) + arrow(X[1] + W + 3, y + 35, X[2] - 3, y + 35); return k1.h; };
  const h1 = row(30, 1, [], ['hello']), y2 = 30 + h1 + 40, h2 = row(y2, 2, [['parent ' + s7(1), 'ok']], ['hello', 'world']);
  s += arrow(X[0] + W / 2, y2 - 3, X[0] + W / 2, 30 + h1 + 3, { col: 'ok', w: 2.4, head: 10 }) + tx(X[0] + W / 2 + 12, y2 - 14, '上一个提交', { col: 'ok', size: 15 });
  fig('fig9', 480, y2 + h2 + 6, '两个提交各自指向目录，目录指向文件内容，第 2 个提交还指向第 1 个', s, '每张卡片是 Git 存的一个对象，第一行是它的编号。横向看：提交指向目录，目录指向内容。看绿色箭头：第 2 个提交里还写着第 1 个提交的编号。'); }

/* ———— 改一个旧提交，后面全变 ———— */
{ const A = D.alt; let s = '';
  const row = (y, title, get, base) => { s += tx(4, y + 14, title, { weight: 600, size: 15, col: base ? 'warn' : 'fg' });
    [1, 2, 3].forEach((n, i) => { const g = get(n), o = base && base(n); const cc = (a, b) => (o && a !== b ? 'warn' : 'muted');
      s += card(ZX[i], y + 24, ZW, `${n}  ${g.h}`, [['tree ' + g.tree, cc(g.tree, o && o.tree)], [g.parent ? 'parent ' + g.parent : '没有 parent', cc(g.parent, o && o.parent)]], { stroke: o && g.h !== o.h ? 'warn' : 'ok', titleCol: o && g.h !== o.h ? 'warn' : 'ok', sw: 2 }).svg;
      if (i) s += arrow(ZX[i] - 1, y + 38, ZX[i - 1] + ZW + 1, y + 38, { col: 'muted', w: 1.8, head: 8 }); }); };
  const og = (n) => ({ h: s7(n), tree: C[n].tree.slice(0, 7), parent: n > 1 ? s7(n - 1) : '' }), al = (n) => ({ h: A[n].h.slice(0, 7), tree: A[n].tree.slice(0, 7), parent: n > 1 ? A[n - 1].h.slice(0, 7) : '' });
  row(0, '原来：第 1 个提交里是 hello', og); row(128, '改动：第 1 个提交里换成 Hello', al, og);
  fig('fig10', 480, 230, '改动第 1 个提交后三个提交的编号全部改变', s, '橙色是变了的编号。第 1 个提交变，是因为 tree 变了；第 2、第 3 个的 tree 没变，变的是 parent 那一行，编号还是跟着全变。'); }

/* ———— 提交图 ———— */
const node = (n, col, lane = 0, isNew = false) => ({ id: n, n, col, lane, h: C[n].h, who: C[n].who, merge: C[n].parents.length > 1, isNew });
const edgesOf = (ns) => ns.flatMap((o) => C[o.id].parents.map((p) => [o.id, p]));
const G = (ns, labels, o = {}) => graph({ nodes: ns, edges: edgesOf(ns), labels, ...o });
const L = (name, at, kind = 'branch') => ({ name, at, kind });
const gfig = (key, ns, labels, aria, cap, o = {}) => { const g = G(ns, labels, o); fig(key, 480, g.h, aria, g.svg, cap); };
const c3 = [node(1, 0), node(2, 1)];
gfig('fig11', c3, [L('main', 2), L('readme', 2, 'head')], 'main 和 readme 两个标签贴在同一个提交上', '圆点是提交，箭头指向它的上一个提交，胶囊形的是分支名。新建 readme 只多了一个标签；实心的标签是你现在所在的分支。', { x0: 130, dx: 110 });
gfig('fig12', [...c3, node(3, 2, 0, true)], [L('main', 2), L('readme', 3, 'head')], '在 readme 上提交后 readme 标签前移', '多了第 3 个提交，只有 readme 跟着往前走，main 留在原地。', { x0: 130, dx: 110 });
gfig('fig13', [...c3, node(3, 2)], [L('readme', 3), L('main', 3, 'head')], '快进合并后 main 移到第 3 个提交', '圆点一个没多，只是 main 挪到了第 3 个提交上。', { x0: 130, dx: 110 });
const c5 = [node(1, 0), node(2, 1), node(3, 2)];
gfig('fig14', [...c5, node(4, 3, 1, true), node(5, 4, 0, true)], [L('main', 5, 'head'), L('greet', 4)], 'main 和 greet 从第 3 个提交分叉', '从第 3 个提交开始分成两条线：上面是 main，下面是 greet。');
gfig('fig15', [...c5, node(4, 3, 1), node(5, 4), node(6, 5, 0, true)], [L('main', 6, 'head'), L('greet', 4)], '第 6 个提交有两个父提交', '第 6 个提交有两根箭头，分别指向 5 和 4。外面多一圈的圆点表示合并提交。');

/* ———— 几台电脑上的同一个仓库 ———— */
function places(rows) { let s = '', y = 0; for (const r of rows) { const g = G(r.ns, r.labels, { y0: y, x0: 162, dx: 92, gap: 62, cut: true, ...(r.o || {}) }); s += tx(4, g.Y[0] + 6, r.title, { weight: 700 }) + g.svg; if (r.note) s += tx(r.nx || 300, g.Y[r.nl || 0] + 6, r.note, { col: r.nc || 'muted', size: 15 }); y = g.h + 14; } return [s, y - 8]; }
{ const all = (o) => [node(1, 0), node(2, 1), node(3, 2), node(4, 3, 1), node(5, 4), node(6, 5)]; const o = { x0: 122, dx: 60, gap: 46, r: 12, hash: false, cut: false };
  const [s, h] = places([{ title: '你的电脑', ns: all(), labels: [L('main', 6, 'head'), L('origin/main', 6, 'remote')], o }, { title: 'GitHub', ns: all(), labels: [L('main', 6)], o }]);
  fig('fig16', 480, h, '第一次推送后你的电脑和 GitHub 上各有一份完整历史', s, '两边各有一份完整的历史。虚线标签 origin/main 是你的电脑上的一条记录：上次联系时，GitHub 的 main 在哪里。'); }
{ const [s, h] = places([{ title: '你的电脑', ns: [node(6, 0), node(8, 1, 0, true)], labels: [L('origin/main', 6, 'remote'), L('main', 8, 'head')], note: '8 只有你有', nx: 296 }, { title: 'GitHub', ns: [node(6, 0), node(7, 1, 0, true)], labels: [L('main', 7)], note: '7 你还没有', nx: 296, nc: 'warn' }, { title: '同学的电脑', ns: [node(6, 0), node(7, 1)], labels: [L('main', 7, 'head')] }]);
  fig('fig17', 480, h, '你有提交 8，GitHub 和同学有提交 7，两边在提交 6 之后分叉', s, '实心圆点是你的提交，空心是同学的。你和 GitHub 都从 6 往前走了一步，走的方向不同。你电脑上的 origin/main 还停在 6，它不知道 7 的存在。'); }
{ const [s, h] = places([{ title: '你的电脑', ns: [node(6, 0), node(8, 1), node(7, 1, 1, true)], labels: [L('main', 8, 'head'), L('origin/main', 7, 'remote')] }, { title: 'GitHub', ns: [node(6, 0), node(7, 1)], labels: [L('main', 7)] }]);
  fig('fig18', 480, h, 'git fetch 之后提交 7 到了你的电脑上', s, '提交 7 下载到了你的电脑，origin/main 挪了过去。你自己的 main 没有动，工作区的文件也没有变。'); }
{ const n4 = (x) => [node(6, 0), node(8, 1), node(7, 1, 1), node(9, 2, 0, x)];
  const [s, h] = places([{ title: '你的电脑', ns: n4(true), labels: [L('main', 9, 'head'), L('origin/main', 9, 'remote')] }, { title: 'GitHub', ns: n4(true), labels: [L('main', 9)] }]);
  fig('fig19', 480, h, '合并出提交 9 并推送后两边一致', s, '提交 9 把 8 和 7 接到了一起。从 9 沿箭头往回走，能走到 GitHub 原来的 7，所以这次 push 被接受了。'); }
gfig('fig20', [node(9, 0), node(10, 1, 1), node(11, 2, 1), node(12, 3, 0)], [L('main', 12), L('fix-readme', 11)], 'Pull Request 合并之前', 'GitHub 上的样子。PR 问的是：能不能把下面 fix-readme 的 10 和 11 合进上面的 main？', { x0: 62, dx: 92, cut: true });
gfig('fig21', [node(9, 0), node(10, 1, 1), node(11, 2, 1), node(12, 3, 0), node(13, 4, 0, true)], [L('main', 13), L('fix-readme', 11)], 'Pull Request 合并之后', '点下合并按钮，main 上多了第 13 个提交，两根箭头分别指向 12 和 11。', { x0: 62, dx: 92, cut: true });
{ const lane1 = new Set([4, 7, 10, 11]), col = { 1: 0, 2: 1, 3: 2, 4: 3, 5: 3, 6: 4, 7: 5, 8: 5, 9: 6, 10: 7, 11: 8, 12: 8, 13: 9 };   // 并行的两个提交上下对齐，省出画箭头的地方
  gfig('fig22', Object.keys(C).map((n) => node(+n, col[n], lane1.has(+n) ? 1 : 0)), [L('main', 13, 'head')], '整个仓库的 13 个提交', '这一讲的全部历史：13 个提交，其中 6、9、13 是合并，空心的 7 和 12 是同学写的。', { x0: 24, dx: 47.4, r: 13, hash: false, gap: 62 }); }
process.stdout.write(JSON.stringify(out));
