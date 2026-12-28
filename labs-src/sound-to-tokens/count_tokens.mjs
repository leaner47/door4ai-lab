// 用本站同源的 o200k 分词器（public/labs/tokenizer-llm/tiktoken.js）数 token。输入：stdin 一个字符串；输出：token 数。toy.py 调用它。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
console.log(window.TK.o200k.encode(fs.readFileSync(0, 'utf8')).length);
