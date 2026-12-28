// 用 node 跑实验页里的同一份 core.js 和同源的 o200k 分词器。stdin 收 toy.py 给的参数，stdout 回结果。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
globalThis.window = globalThis; globalThis.dispatchEvent = () => {}; globalThis.Event = class {};
(0, eval)(fs.readFileSync(path.join(here, '../../public/labs/tokenizer-llm/tiktoken.js'), 'utf8'));
(0, eval)(fs.readFileSync(path.join(here, 'core.js'), 'utf8') + ';globalThis.RV = RV;');
const I = JSON.parse(fs.readFileSync(0, 'utf8')); const O = {};
const dec = new TextDecoder(); O.pieces = window.TK.o200k.encode(I.reply).map((i) => dec.decode(new Uint8Array(window.TK.o200k.bytes(i))));
const x = RV.synth(I.syl, I.total, { f0: 150, seed: 7 }); O.rms = RV.frames(x);
O.seg = I.hangs.map((h) => RV.endpoint(O.rms, I.thr, I.need, h).seg); O.cnt = RV.endpoint(O.rms, I.thr, 1, I.hangs.at(-1)).cnt;
const y = RV.addClicks(RV.synth(I.syl, I.total, { f0: 150, seed: 7 }), I.clicks); const ey = RV.frames(y);
O.click = { n1: RV.endpoint(ey, I.thr, 1, 500).seg, n3: RV.endpoint(ey, I.thr, 3, 500).seg };
O.p = I.texts.map((s) => RV.prob(s, I.M)); O.batch = I.ths.map((t) => { const b = RV.batch(I.sents, 1, () => t); return [t, b.cutSent, b.cutPause]; });
const c = RV.batch(I.sents, 1, (s) => RV.waitOf(RV.prob(s, I.M))); O.content = [c.cutSent, c.cutPause, c.wait]; O.rowsHit = c.rows.filter((r) => r.hit >= 0).map((r) => r.cuts[r.hit].pre);
O.chain = I.chains.map((k) => RV.chain(k).first); O.barge = RV.barge(I.stopAt, { ...I.R, pieces: O.pieces });
let h = [0, 0]; O.lms = I.X.map((v, i) => { const s = RV.lmsStep(h, [v, i ? I.X[i - 1] : 0], I.Y[i], I.eta); h = s.h; return s; });
console.log(JSON.stringify(O));
