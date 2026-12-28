import { fig4, f4Live } from "./fig4.mjs";
import { TOY } from "./common.mjs";
const F = fig4(), S = TOY.svc;
export function html() {
  return `
<p>前面都是硬件，这一格看软件。你写了一个程序，在自己电脑上跑得好好的，放到服务器上却报错：Python 版本不对，或者少装了某个库。程序没变，它下面垫着的东西变了。</p>
<p><b>Docker</b> 的办法和海运一样。以前码头上的货物大小不一，每条船都要人工一件件码放；后来有了标准集装箱，里面装什么都行，外面是同样尺寸的铁箱，吊车、货船、卡车都能直接搬。Docker 把<b>程序和它需要的全部文件</b>（Python、各种库、配置）装进一个箱子，搬的时候搬整个箱子。</p>
<div class="grid">
  <div class="tile"><div class="w">镜像 image</div><div class="t">打包好的箱子</div><div class="d">一个只读的文件包，存在镜像仓库里。码头上那几堆箱子就是它。</div></div>
  <div class="tile"><div class="w">容器 container</div><div class="t">装上船、正在运行的箱子</div><div class="d">从镜像启动出来的程序。同一个镜像可以启动很多个。</div></div>
  <div class="tile"><div class="w">内核 kernel</div><div class="t">大家共用的甲板</div><div class="d">操作系统里直接管硬件的那部分。船上所有容器共用这一个。</div></div>
</div>
<p>怎么玩：点「装一个箱子」，看吊车从码头吊起一个箱子放到甲板上，这就是 <code>docker run</code>；再点「卸一个箱子」把它吊走。想直接看 10 个的情况，点「直接摆 10 个」。</p>
<div class="controls">
  <button class="btn" id="f4-run">＋ 装一个箱子（docker run）</button>
  <button class="btn" id="f4-stop">－ 卸一个箱子（docker stop）</button>
  <button class="btn" id="f4-ten">直接摆 10 个</button>
</div>
${F.body}
<div class="apps" id="f4-list" aria-live="polite"></div>
<h3>为什么不直接用虚拟机？</h3>
<p>虚拟机也能把软件隔开，但它是在电脑里模拟出另一台完整的电脑，每台都要装一整套操作系统，好比每运一个箱子就新造一条小船。下面按这个假设来算（两个数都是示意）：每个程序自己用 ${S.app} GB 内存，每台虚拟机的操作系统另外占 ${S.os} GB。整条横条代表那台电脑的 ${TOY.ram.gb} GB 内存。</p>
<div class="race">
  <span class="cO">容器</span><span class="bar"><i class="bO" id="f4-ct"></i></span><span class="v" id="f4-ct-v">—</span>
  <span class="cA">虚拟机</span><span class="bar"><i class="bA" id="f4-vm"></i></span><span class="v" id="f4-vm-v">—</span>
</div>
<div class="eq" id="f4-eq"></div>
<p id="f4-fit"></p>
<div class="note"><b>注意看：</b>箱子每多一个，容器那条只多 ${S.app} GB，虚拟机那条多 ${(S.app + S.os).toFixed(1)} GB，差的就是一份操作系统。装到第 30 个时，虚拟机要用的内存超过了 ${TOY.ram.gb} GB。代价是容器隔离得没有虚拟机彻底，因为大家踩在同一个内核上。</div>`;
}
export const LIVE = f4Live(F.P, F.S);
