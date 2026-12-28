// 用实验页同源的 o200k 分词器切 token。输入 stdin：字符串数组 JSON；
// 输出：每个字符串的 { n: token 数, pieces: [[文字, 合并了几个 token], …] }（一个字被切进几个 token 时，攒到能完整解码为止）。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
const enc = window.TK.o200k;
const xs = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(xs.map((s) => {
  const ids = enc.encode(s), out = []; let buf = [], k = 0;
  for (const id of ids) {
    buf.push(...enc.bytes(id)); k++;
    const t = new TextDecoder('utf-8').decode(new Uint8Array(buf));
    if (!t.includes('\ufffd')) { out.push([t, k]); buf = []; k = 0; }
  }
  return { n: ids.length, pieces: out };
})));
