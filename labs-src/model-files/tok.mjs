// 用实验页同源的分词器（public/labs/tokenizer-llm/tiktoken.js，含 gpt2 与 o200k）查编号。toy.py 调用它。
// 输入 stdin：{"ids":[...], "texts":[...]}；输出：每个编号在两份词表里是什么（超出词表为 null），每段文字切成的编号，词表大小
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
const TK = window.TK, td = new TextDecoder('utf-8', { fatal: false }), q = JSON.parse(fs.readFileSync(0, 'utf8')), out = {};
for (const e of ['gpt2', 'o200k']) out[e] = { vocab: TK[e].vocab, dec: q.ids.map((i) => i < TK[e].vocab ? td.decode(TK[e].bytes(i)) : null), enc: q.texts.map((t) => TK[e].encode(t)) };
console.log(JSON.stringify(out));
