// 把字符串切成 o200k 的 token 片段（用于文章里的 token 条）。输入 stdin：字符串数组 JSON；输出：每个字符串的片段数组。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
const enc = window.TK.o200k, td = new TextDecoder('utf-8', { fatal: false });
const xs = JSON.parse(fs.readFileSync(0, 'utf8'));
// 一个字被切到两个 token 里时，把字节攒到能完整解码为止，合成一个片段（tokens 记合并了几个）
console.log(JSON.stringify(xs.map((s) => { const ids = enc.encode(s); const out = []; let buf = []; let k = 0;
  for (const id of ids) { buf.push(...enc.bytes(id)); k++; const t = new TextDecoder('utf-8', { fatal: false }).decode(new Uint8Array(buf)); if (!t.includes('\ufffd')) { out.push([t, k]); buf = []; k = 0; } }
  return { n: ids.length, pieces: out }; })));
