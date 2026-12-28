// 行内公式后面紧跟的标点（，。、等）不许单独掉到下一行行首：
// 把短公式和标点包进同一个 white-space:nowrap 的 span。长公式不包，免得手机上放不下。
const PUNCT = /^[，。、；：）！？」』]+/;
const text = (n) => (n.type === 'text' ? n.value : (n.children || []).map(text).join(''));
const isInline = (n) => n.type === 'element' && [].concat(n.properties?.className || []).includes('katex');
const isDisplay = (n) => n.type === 'element' && [].concat(n.properties?.className || []).includes('katex-display');

export default function rehypeKatexPunct() {
  const walk = (node) => {
    const kids = node.children;
    if (!kids || isDisplay(node)) return;
    for (let i = 0; i < kids.length; i++) {
      const k = kids[i], next = kids[i + 1];
      if (isInline(k)) {
        const m = next?.type === 'text' && PUNCT.exec(next.value);
        if (!m || text(k).length > 24) continue;
        kids[i] = { type: 'element', tagName: 'span', properties: { style: 'white-space:nowrap' }, children: [k, { type: 'text', value: m[0] }] };
        next.value = next.value.slice(m[0].length);
      } else walk(k);
    }
  };
  return walk;
}
