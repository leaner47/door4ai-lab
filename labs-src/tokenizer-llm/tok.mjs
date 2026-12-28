// 用实验页同源的分词器（public/labs/tokenizer-llm/tiktoken.js，含 gpt2 与 o200k）真算编号和字节。toy.py 调用它。
// 输入 stdin：{"texts":[...], "ids":[...]}
// 输出：每段文字在两套分词器里的 [编号, 十六进制字节] 列表；ids 在两套词表里各代表什么；两套词表里「整块都是汉字」的 token 数
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
const TK = window.TK, td = new TextDecoder('utf-8', { fatal: false });
const q = JSON.parse(fs.readFileSync(0, 'utf8')), ENC = ['gpt2', 'o200k'];
const out = { enc: {}, dec: {}, vocab: {}, han: {} };
for (const e of ENC) {
  out.vocab[e] = TK[e].vocab;
  out.enc[e] = Object.fromEntries((q.texts || []).map((s) => [s, TK[e].encode(s).map((id) => [id, Buffer.from(TK[e].bytes(id)).toString('hex')])]));
  out.dec[e] = Object.fromEntries((q.ids || []).map((id) => [id, id < TK[e].vocab ? td.decode(TK[e].bytes(id)) : null]));
  let n = 0; for (let i = 0; i < TK[e].vocab; i++) if (/^ ?[\u4e00-\u9fff]+$/.test(td.decode(TK[e].bytes(i)))) n++;
  out.han[e] = n;
}
console.log(JSON.stringify(out));
