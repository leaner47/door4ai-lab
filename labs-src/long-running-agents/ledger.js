// 贯穿全讲的记账网页。open(store) 相当于打开一次网页，store 相当于浏览器替这个网页存东西的地方。
// 行尾的标记给 build.mjs 用：@3 表示做到第 3 项才有这一行，@3-4 表示只在第 3 到第 4 项之间有，
// @half 只在「第 3 项做了一半」时有，@sort 只在「第 4 项碰坏了排序」时有，@nosave、@nobom 是交付版里的两处毛病。
function open(store) {
  let rows = [];
  let month;                                                              //@half
  let month = '全部';                                                     //@3
  const shown = () => rows;                                               //@0-2
  const shown = () => rows.filter(r => r.date.startsWith(month));         //@half
  const shown = () => rows.filter(r => month === '全部' || r.date.startsWith(month));  //@3
  const money = fen => (fen / 100).toFixed(2);
  const save = () => { store.ledger = JSON.stringify(rows); };            //@5
  const load = () => { rows = JSON.parse(store.ledger || '[]'); };        //@5
  load();                                                                 //@5
  return {
    add(date, yuan, kind, note) {
      rows.push({ date, fen: Math.round(yuan * 100), kind, note });       //@1
      save();                                                             //@5 !nosave
    },
    lines: () => shown().map(r => `${r.date}  ${r.kind}  ${money(r.fen)}  ${r.note}`),
    remove(i) {                                                           //@2
      rows.splice(i, 1);                                                  //@2-2
      rows.splice(rows.indexOf(shown()[i]), 1);                           //@3
      save();                                                             //@5
    },                                                                    //@2
    pick(m) { month = m; },                                               //@3
    totals() {                                                            //@4
      const sum = {};                                                     //@4
      const list = rows.sort((a, b) => a.kind < b.kind ? -1 : 1);         //@sort
      const list = [...rows].sort((a, b) => a.kind < b.kind ? -1 : 1);    //@4 !sort
      for (const r of list) sum[r.kind] = (sum[r.kind] || 0) + r.fen;     //@4
      return Object.entries(sum).map(([k, fen]) => `${k}  ${money(fen)}`);  //@4
    },                                                                    //@4
    save, load,                                                           //@5
    csv() {                                                               //@6
      const head = '日期,分类,金额,备注\n';                               //@6 nobom
      const head = '\uFEFF日期,分类,金额,备注\n';                         //@6 !nobom
      return head + rows.map(r => [r.date, r.kind, money(r.fen), r.note].join(',')).join('\n');  //@6
    },                                                                    //@6
  };
}
