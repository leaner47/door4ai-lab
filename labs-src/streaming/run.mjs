// 真的运行文章里的接收代码（client.js），并用同样的三块字节跑两种错误做法。
// 输入 stdin：{ stream: 整段 SSE 文本, cuts: [切口的字节位置], json: 要逐段解析的 JSON 片段 }；输出：每一步的状态。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const readStream = (0, eval)('(' + fs.readFileSync(path.join(here, 'client.js'), 'utf8') + ')');
const { stream, cuts, json, full } = JSON.parse(fs.readFileSync(0, 'utf8'));
const B = new TextEncoder().encode(stream);
const chunks = [0, ...cuts].map((a, i) => B.subarray(a, i < cuts.length ? cuts[i] : B.length));
const mk = (cs) => new Response(new ReadableStream({ start(c) { cs.forEach((x) => c.enqueue(x)); c.close(); } }));
// 正确做法：整段跑一遍，再逐块重放以记录中间状态
const shown = []; await readStream(mk(chunks), (t) => shown.push(t));
const dec = new TextDecoder(); let buffer = ''; const steps = []; let screen = '';
for (const c of chunks) {
  const got = dec.decode(c, { stream: true }); buffer += got;
  // 解码器里留着的字节：这一块末尾凑不成字的部分
  const done = new TextEncoder().encode(got).length; const evs = []; let end;
  const before = buffer;
  while ((end = buffer.indexOf('\n\n')) >= 0) { const b = buffer.slice(0, end); buffer = buffer.slice(end + 2); const d = JSON.parse(b.split('\n').find((l) => l.startsWith('data:')).slice(5)); evs.push(d.delta.text); screen += d.delta.text; }
  steps.push({ bytes: c.length, got, before, after: buffer, evs, screen });
}
// 错误做法一：每块直接按行解析
let failA = 0, outA = ''; const logA = [];
for (const c of chunks) for (const line of new TextDecoder().decode(c).split('\n')) {
  if (!line.startsWith('data:')) continue;
  try { outA += JSON.parse(line.slice(5)).delta.text; } catch (e) { failA++; logA.push(e.message); }
}
// 错误做法二：有缓冲区，但每块用新的解码器
let bufB = '', outB = '', failB = 0;
for (const c of chunks) { bufB += new TextDecoder().decode(c); let end; while ((end = bufB.indexOf('\n\n')) >= 0) { const b = bufB.slice(0, end); bufB = bufB.slice(end + 2); try { outB += JSON.parse(b.split('\n').find((l) => l.startsWith('data:')).slice(5)).delta.text; } catch { failB++; } } }
// 整段回答逐字节切碎也要拼得回来
const F = new TextEncoder().encode(full), one = []; await readStream(mk([...F].map((_, i) => F.subarray(i, i + 1))), (t) => one.push(t));
let acc = ''; const parse = json.map((p) => { acc += p; try { JSON.parse(acc); return true; } catch { return false; } });
console.log(JSON.stringify({ steps, shown, failA, outA, logA, outB, failB, oneByOne: one.join(''), parse, chunkText: chunks.map((c) => new TextDecoder().decode(c)) }));
