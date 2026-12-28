// 端到端检查：像用户一样操作网页，再看屏幕上是什么。每条返回空串（通过）或一句「应该怎样，实际怎样」。
const BUY = [['2026-11-28', 45.5, '餐饮', '火锅'], ['2026-12-01', 6, '交通', '地铁'], ['2026-12-02', 12.8, '餐饮', '午饭']];
const buy = page => { for (const b of BUY) { page.add(...b); if (page.totals) page.totals(); } return page; };
const same = (got, want) => JSON.stringify(got) === JSON.stringify(want) ? '' : `应该是 ${JSON.stringify(want)}，实际是 ${JSON.stringify(got)}`;
const notes = page => page.lines().map(s => s.split('  ')[3]);
const CHECKS = [
  ['记一笔', () => same(notes(buy(open({}))), ['火锅', '地铁', '午饭'])],
  ['删一笔', () => { const p = buy(open({})); p.remove(1); return same(notes(p), ['火锅', '午饭']); }],
  ['按月份筛选', () => { const p = buy(open({})); p.pick('2026-12'); p.remove(0); const a = notes(p); p.pick('全部'); return same([a, notes(p)], [['午饭'], ['火锅', '午饭']]); }],
  ['分类合计', () => same(buy(open({})).totals(), ['交通  6.00', '餐饮  58.30'])],
  ['关掉再打开，账还在', () => { const s = {}; buy(open(s)); return same(notes(open(s)), ['火锅', '地铁', '午饭']); }],
  ['导出 CSV，Excel 打开不乱码', () => { const t = buy(open({})).csv(); return t.startsWith('\uFEFF') ? same(t.split('\n').length, 4) : '开头少了 BOM 标记，Excel 打开会乱码'; }],
];
// 单元测试：只试那一个函数自己对不对，不管页面有没有用上它。
const UNITS = [
  ['记一笔', () => { const p = open({}); p.add(...BUY[0]); return same(p.lines().length, 1); }],
  ['删一笔', () => { const p = open({}); p.add(...BUY[0]); p.remove(0); return same(p.lines().length, 0); }],
  ['按月份筛选', () => { const p = open({}); p.add(...BUY[0]); p.add(...BUY[1]); p.pick('2026-12'); return same(p.lines().length, 1); }],
  ['分类合计', () => { const p = open({}); p.add(...BUY[0]); return same(p.totals(), ['餐饮  45.50']); }],
  ['save() 存进去，load() 读出来', () => { const p = open({}); p.add(...BUY[0]); p.save(); p.load(); return same(p.lines().length, 1); }],
  ['csv() 有表头，行数对', () => { const p = open({}); p.add(...BUY[0]); return same(p.csv().split('\n').length, 2); }],
];
const run = (list, only) => list.map(([name, f], i) => { if (only && only !== i + 1) return null; let r; try { r = f(); } catch (e) { r = '还没做'; } return { id: i + 1, name, ok: !r, why: r }; }).filter(Boolean);
