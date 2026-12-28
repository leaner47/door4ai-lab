// 取出实验页里 ==LOGIC== 到 ==END== 的计算，按各实验的默认值（和正文提到的几种设置）跑一遍，输出 JSON 给 toy.py 核对。
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(here, '../../public/labs/gateway-orchestration/index.html'), 'utf8');
const src = html.slice(html.indexOf('// ==LOGIC=='), html.indexOf('// ==END=='));
const L = new Function(src + '; return { single, cascade, succ, hitDown, simFail, simCache, timeline, isolate, splitSim, slow };')();
const d1 = { a: 0.99, q: 0.1, R: 2, timeout: 10 }, p = ({ lat, ...o }) => o, c = ({ cum, ...o }) => o;
const curve = Array.from({ length: 21 }, (_, i) => L.splitSim(3, i / 20, 0).speed);
console.log(JSON.stringify({
  small: L.single(0, .3), mid: L.single(1, .3), big: L.single(2, .3), casc: L.cascade({}), noisy: L.cascade({ noise: 1 }), three: L.cascade({ path: 1 }), midbig: L.cascade({ path: 2 }),
  sweep: Array.from({ length: 21 }, (_, i) => L.cascade({ tau: i / 20 })).map((o) => [o.usd, o.ok]),
  succ: L.succ(d1), succ3: L.succ({ ...d1, timeout: 3 }), down: L.hitDown(d1), down3: L.hitDown({ ...d1, timeout: 3 }), slow3: L.slow(3),
  simOne: p(L.simFail({ ...d1, backup: false })), simTwo: p(L.simFail({ ...d1, backup: true })), simTwo3: p(L.simFail({ ...d1, timeout: 3, backup: true })), simOne3: p(L.simFail({ ...d1, timeout: 3, backup: false })),
  cache: c(L.simCache(.3, 60)), cache5: c(L.simCache(.3, 5)), cache24: c(L.simCache(.3, 1440)),
  tl: L.timeline({}), tl4: L.timeline({ n: 4 }), tl1: L.timeline({ n: 1 }), iso: (({ one, sub, ...o }) => o)(L.isolate({})), iso15: (({ one, sub, ...o }) => o)(L.isolate({ tool: 1500 })),
  chain: L.splitSim(3, 1, 0), free: L.splitSim(3, 0, 0), curve, lossy: L.splitSim(3, 1, .2), ten: L.splitSim(10, 0, 0),
}));
