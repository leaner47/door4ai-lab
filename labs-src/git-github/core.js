/* Git 一讲的公用代码：迷你 Git（真实的 blob / tree / commit 哈希）+ 提交图画法。
   文章的分镜图（figs.mjs）与实验页共用这一份；toy.py 把它抄进实验页的 CORE 标记之间。改这里，不要改实验页里的副本。 */
const ENC=new TextEncoder();
function sha1(b){
  const l=b.length,n=((l+8)>>6)+1<<4,w=new Uint32Array(n);
  for(let i=0;i<l;i++)w[i>>2]|=b[i]<<(24-(i&3)*8);
  w[l>>2]|=0x80<<(24-(l&3)*8);w[n-1]=l*8;
  let h0=0x67452301,h1=0xEFCDAB89,h2=0x98BADCFE,h3=0x10325476,h4=0xC3D2E1F0;
  const W=new Uint32Array(80);
  for(let i=0;i<n;i+=16){
    for(let t=0;t<16;t++)W[t]=w[i+t];
    for(let t=16;t<80;t++){const x=W[t-3]^W[t-8]^W[t-14]^W[t-16];W[t]=(x<<1)|(x>>>31)}
    let a=h0,b2=h1,c=h2,d=h3,e=h4;
    for(let t=0;t<80;t++){
      let f,k;
      if(t<20){f=(b2&c)|(~b2&d);k=0x5A827999}else if(t<40){f=b2^c^d;k=0x6ED9EBA1}
      else if(t<60){f=(b2&c)|(b2&d)|(c&d);k=0x8F1BBCDC}else{f=b2^c^d;k=0xCA62C1D6}
      const tmp=(((a<<5)|(a>>>27))+f+e+k+W[t])>>>0;
      e=d;d=c;c=((b2<<30)|(b2>>>2))>>>0;b2=a;a=tmp;
    }
    h0=(h0+a)>>>0;h1=(h1+b2)>>>0;h2=(h2+c)>>>0;h3=(h3+d)>>>0;h4=(h4+e)>>>0;
  }
  return [h0,h1,h2,h3,h4].map(x=>x.toString(16).padStart(8,'0')).join('');
}
const cat=(...a)=>{const o=new Uint8Array(a.reduce((s,x)=>s+x.length,0));let p=0;for(const x of a){o.set(x,p);p+=x.length}return o};
const hex2=h=>Uint8Array.from(h.match(/../g),x=>parseInt(x,16));
const objId=(kind,body)=>sha1(cat(ENC.encode(kind+' '+body.length+'\0'),body));
const blobId=s=>objId('blob',ENC.encode(s));
const treeId=f=>objId('tree',cat(...Object.keys(f).sort().map(n=>cat(ENC.encode('100644 '+n+'\0'),hex2(blobId(f[n]))))));
const T0=1767578400,when=k=>T0+600*(k-1);            /* 第 k 个提交的时间：2026-01-05 10:00 +0800 起，每个晚 10 min */
const WHO={you:'your-name <you@example.com>',mate:'classmate <classmate@example.com>'};
const commitText=c=>'tree '+c.tree+'\n'+c.parents.map(p=>'parent '+p+'\n').join('')+'author '+WHO[c.who]+' '+c.t+' +0800\ncommitter '+WHO[c.who]+' '+c.t+' +0800\n\n'+c.msg+'\n';
/* 造一个提交：parents 是完整哈希，k 决定时间 */
function mkCommit({files,parents,who='you',k,msg}){const c={files:{...files},parents,who,t:when(k),k,msg,tree:treeId(files)};c.h=objId('commit',ENC.encode(commitText(c)));return c}

/* ---------- 逐行对比（最长公共子序列），用来生成 git 的改动统计 ---------- */
const lines=s=>s?s.replace(/\n$/,'').split('\n'):[];
function lineDiff(a,b){
  const A=lines(a),B=lines(b),n=A.length,m=B.length,L=Array.from({length:n+1},()=>new Array(m+1).fill(0));
  for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)L[i][j]=A[i]===B[j]?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
  const out=[];let i=0,j=0;
  while(i<n||j<m){if(i<n&&j<m&&A[i]===B[j]){out.push([' ',A[i]]);i++;j++}else if(i<n&&(j>=m||L[i+1][j]>=L[i][j+1])){out.push(['-',A[i]]);i++}else{out.push(['+',B[j]]);j++}}
  return out;
}
function stat(f0,f1){
  const names=[...new Set([...Object.keys(f0),...Object.keys(f1)])].sort().filter(n=>f0[n]!==f1[n]);
  const per=names.map(n=>{const d=lineDiff(f0[n],f1[n]);return {n,ins:d.filter(x=>x[0]==='+').length,del:d.filter(x=>x[0]==='-').length,neu:f0[n]===undefined}});
  const I=per.reduce((s,x)=>s+x.ins,0),D=per.reduce((s,x)=>s+x.del,0),pl=(v,w)=>v+' '+w+(v===1?'':'s');
  const sum=' '+pl(per.length,'file')+' changed'+(I||!D?', '+pl(I,'insertion')+'(+)':'')+(D?', '+pl(D,'deletion')+'(-)':'');
  const made=per.filter(x=>x.neu).map(x=>'\n create mode 100644 '+x.n).join('');
  const wn=Math.max(0,...per.map(x=>x.n.length)),wd=Math.max(0,...per.map(x=>String(x.ins+x.del).length));
  const table=per.map(x=>' '+x.n.padEnd(wn)+' | '+String(x.ins+x.del).padStart(wd)+' '+'+'.repeat(x.ins)+'-'.repeat(x.del)).join('\n');
  return {names,sum,made,table};
}
/* git status 的原样输出 */
function statusText({work,index,head,branch='main',track=null}){
  const all=[...new Set([...Object.keys(work),...Object.keys(index),...Object.keys(head||{})])].sort(),H=head||{};
  const staged=all.filter(n=>index[n]!==H[n]),mod=all.filter(n=>n in index&&work[n]!==index[n]),un=all.filter(n=>!(n in index)&&n in work);
  const o=[['','On branch '+branch]];if(track)track.forEach(x=>o.push(x));
  if(!head)o.push(['',''],['','No commits yet'],['','']);
  const sec=(title,hints,rows,cls)=>{o.push(['',title]);hints.forEach(h=>o.push(['m','  '+h]));rows.forEach(r=>o.push([cls,'\t'+r]));o.push(['',''])};
  if(staged.length)sec('Changes to be committed:',[head?'(use "git restore --staged <file>..." to unstage)':'(use "git rm --cached <file>..." to unstage)'],staged.map(n=>(H[n]===undefined?'new file:   ':'modified:   ')+n),'p');
  if(mod.length)sec('Changes not staged for commit:',['(use "git add <file>..." to update what will be committed)','(use "git restore <file>..." to discard changes in working directory)'],mod.map(n=>'modified:   '+n),'r');
  if(un.length)sec('Untracked files:',['(use "git add <file>..." to include in what will be committed)'],un,'r');
  if(!staged.length){
    if(mod.length)o.push(['','no changes added to commit (use "git add" and/or "git commit -a")']);
    else if(un.length)o.push(['','nothing added to commit but untracked files present (use "git add" to track)']);
    else o.push(['',head?'nothing to commit, working tree clean':'nothing to commit (create/copy files and use "git add" to track)']);
  }
  while(o.length&&o[o.length-1][1]==='')o.pop();
  return o;
}
/* ---------- 祖先、共同祖先、三方合并（commits 是 哈希 → 提交） ---------- */
function ancestors(cs,h){const s=new Set(),st=[h];while(st.length){const x=st.pop();if(!x||s.has(x))continue;s.add(x);st.push(...cs[x].parents)}return s}
function mergeBase(cs,a,b){const A=ancestors(cs,a),B=ancestors(cs,b);const both=[...A].filter(x=>B.has(x));return both.filter(x=>!both.some(y=>y!==x&&ancestors(cs,y).has(x)))[0]}
function mergeFiles(o,a,b){const r={},conflicts=[];for(const n of new Set([...Object.keys(o),...Object.keys(a),...Object.keys(b)])){let v;if(a[n]===b[n])v=a[n];else if(a[n]===o[n])v=b[n];else if(b[n]===o[n])v=a[n];else{conflicts.push(n);v=a[n]}if(v!==undefined)r[n]=v}return {files:r,conflicts}}

/* 每个提交画在第几行：main 沿第一个父提交走的那条线在第 0 行；别的分支只有真的分叉了才另起一行，空出来的行可以再用。
   list 是按先后排好的哈希，branches 是 名字 → 哈希。返回 {哈希: 行号} */
function layLanes(cs,list,branches){
  const lane={},col=Object.fromEntries(list.map((h,i)=>[h,i])),used=[[]];
  const walk=h=>{const c=[];while(h&&!(h in lane)){c.push(h);h=cs[h].parents[0]}return [c,h]};
  const put=(tip,endCol)=>{const [c,stop]=walk(tip);if(!c.length)return;
    const a=stop?col[stop]:-1,b=Math.max(col[tip],endCol??-1);
    let l=0;const straight=!stop||(endCol==null&&!Object.keys(lane).some(h=>lane[h]===lane[stop]&&col[h]>a));
    if(straight)l=stop?lane[stop]:0;else{l=1;while((used[l]||[]).some(([p,q])=>a<q&&p<b))l++}
    c.forEach(h=>lane[h]=l);(used[l]=used[l]||[]).push([a,b])};
  if(branches.main)put(branches.main);
  Object.keys(branches).forEach(n=>put(branches[n]));
  for(let i=list.length-1;i>=0;i--){const c=cs[list[i]];c.parents.slice(1).forEach(p=>put(p,i))}
  list.forEach(h=>{if(!(h in lane))put(h,col[h]+1)});
  return lane;
}

/* ---------- 画图：颜色只用 CSS 变量，文章与实验同一套 ---------- */
const MONO='font-family:var(--mono)';
const xesc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const F=v=>(+v).toFixed(1);
function tx(x,y,s,{col='fg',size=16,anchor='start',weight,mono}={}){return `<text x="${F(x)}" y="${F(y)}" font-size="${size}" text-anchor="${anchor}"${weight?` font-weight="${weight}"`:''} style="fill:var(--${col})${mono?';'+MONO:''}">${xesc(s)}</text>`}
const tw=(s,size,mono)=>[...String(s)].reduce((a,c)=>a+(c.codePointAt(0)>0x2e7f?size:size*(mono?.602:.52)),0);
function rc(x,y,w,h,{stroke='line',fill,sw=1.6,rx=6,dash}={}){return `<rect x="${F(x)}" y="${F(y)}" width="${F(w)}" height="${F(h)}" rx="${rx}" style="fill:${fill?`var(--${fill})`:'none'};stroke:${stroke?`var(--${stroke})`:'none'};stroke-width:${sw}${dash?';stroke-dasharray:'+dash:''}"/>`}
function arrow(x1,y1,x2,y2,{col='muted',w=2,head=8,dash}={}){
  const a=Math.atan2(y2-y1,x2-x1),k=.45,bx=x2-head*.8*Math.cos(a),by=y2-head*.8*Math.sin(a);
  const p=s=>F(x2-head*Math.cos(a+s*k))+' '+F(y2-head*Math.sin(a+s*k));
  return `<line x1="${F(x1)}" y1="${F(y1)}" x2="${F(bx)}" y2="${F(by)}" style="stroke:var(--${col});stroke-width:${w}${dash?';stroke-dasharray:'+dash:''}"/><path d="M${F(x2)} ${F(y2)}L${p(1)}L${p(-1)}z" style="fill:var(--${col})"/>`;
}
/* 分支标签：head = 你现在所在的分支（实心），branch = 其他分支（空心），remote = origin/…（虚线） */
function pill(cx,y,name,kind,size=14,h=22){
  const w=tw(name,size,true)+16;
  return `<rect x="${F(cx-w/2)}" y="${F(y)}" width="${F(w)}" height="${h}" rx="${h/2}" style="fill:${kind==='head'?'var(--fg)':'none'};stroke:var(--${kind==='remote'?'muted':'fg'});stroke-width:1.5${kind==='remote'?';stroke-dasharray:4 3':''}"/>`
    +`<text x="${F(cx)}" y="${F(y+h/2+size*.35)}" font-size="${size}" text-anchor="middle" style="fill:var(--${kind==='head'?'bg':kind==='remote'?'muted':'fg'});${MONO}">${xesc(name)}</text>`;
}
/* 提交的圆点：你的提交实心，同学的空心，合并提交外面多一圈 */
function dot(x,y,n,{who='you',merge=false,r=14}={}){
  return (merge?`<circle cx="${F(x)}" cy="${F(y)}" r="${F(r+4)}" style="fill:none;stroke:var(--ok);stroke-width:1.6"/>`:'')
    +`<circle cx="${F(x)}" cy="${F(y)}" r="${F(r)}" style="fill:var(--${who==='you'?'ok':'bg'});stroke:var(--ok);stroke-width:2.2"/>`
    +(r>=8?`<text x="${F(x)}" y="${F(y+r*.36)}" font-size="${F(Math.min(16,r*1.12))}" text-anchor="middle" font-weight="600" style="fill:var(--${who==='you'?'bg':'ok'})">${n}</text>`:'');
}
/* 提交图。
   nodes: [{id,n,col,lane,h,who,merge,isNew}]，edges 由 parents 给出：[子, 父]；labels: [{name,at,kind}]
   第 0 行的哈希与标签在圆点上方，其余各行在下方（避开两行之间的连线）。箭头从提交指向它的父提交。 */
function graph({nodes,edges,labels=[],x0=40,dx=74,y0=0,gap=74,r=14,hash=true,cut=false,laneNames=null}){
  const by=Object.fromEntries(nodes.map(o=>[o.id,o])),lanes=Math.max(...nodes.map(o=>o.lane))+1,HS=13,PH=22,LS=dx<46?12:14;
  const X=o=>x0+o.col*dx;
  const placed=Array.from({length:lanes},()=>[]),lab=labels.filter(l=>by[l.at]).map(l=>({...l,o:by[l.at]}));
  lab.forEach(l=>{const w=tw(l.name,LS,true)+16,x=X(l.o);let cx=Math.max(w/2+2,x);let lv=0;while(placed[l.o.lane].some(p=>p.lv===lv&&Math.abs(p.cx-cx)<(p.w+w)/2+5))lv++;l.cx=cx;l.lv=lv;l.w=w;placed[l.o.lane].push(l)});
  const lev=placed.map(p=>p.length?Math.max(...p.map(l=>l.lv))+1:0),hh=hash?18:0;
  const Y=[];let y=y0+lev[0]*(PH+4)+hh+r+8;
  for(let i=0;i<lanes;i++){Y.push(y);y+=gap+(i>0?lev[i]*(PH+4):0)}
  const last=lanes-1,bottom=last===0?Y[0]+r+8:Y[last]+r+4+hh+lev[last]*(PH+4)+6;
  let s='';
  if(cut){const o=nodes[0];s+=`<line x1="${F(X(o)-r-22)}" y1="${F(Y[o.lane])}" x2="${F(X(o)-r-2)}" y2="${F(Y[o.lane])}" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:2 4"/>`}
  edges.forEach(([c,p])=>{const a=by[c],b=by[p];if(!a||!b)return;const xa=X(a),ya=Y[a.lane],xb=X(b),yb=Y[b.lane],g=Math.atan2(yb-ya,xb-xa),ra=r+(a.merge?5:1),rb=r+(b.merge?6:2);
    s+=arrow(xa+ra*Math.cos(g),ya+ra*Math.sin(g),xb-rb*Math.cos(g),yb-rb*Math.sin(g),a.isNew?{col:'ok',w:2.6,head:r<10?6:9}:{col:'muted',w:1.8,head:r<10?5:8})});
  nodes.forEach(o=>{s+=dot(X(o),Y[o.lane],o.n,{who:o.who,merge:o.merge,r});
    if(hash)s+=tx(X(o),o.lane===0?Y[0]-r-8:Y[o.lane]+r+17,o.h.slice(0,7),{col:o.isNew?'ok':'muted',size:HS,anchor:'middle',mono:true,weight:o.isNew?700:undefined})});
  lab.forEach(l=>{const k=l.o.lane;const yy=k===0?Y[0]-r-8-hh-PH-l.lv*(PH+4)+(hash?1:-1):Y[k]+r+6+hh+l.lv*(PH+4);s+=pill(l.cx,yy,l.name,l.kind,LS,PH)});
  return {svg:s,h:bottom,Y,X};
}
/* 一行一行摆出内容的小卡片：mark 是要上色的行号 */
function card(x,y,w,title,rows,{stroke='line',titleCol='fg',sw=1.5,size=14,lh=20,fill}={}){
  let s=rc(x,y,w,28+rows.length*lh+4,{stroke,sw,fill});
  s+=tx(x+9,y+20,title,{size,mono:true,col:titleCol,weight:600});
  rows.forEach((r,i)=>{const [t,c]=Array.isArray(r)?r:[r,'muted'];s+=tx(x+9,y+20+(i+1)*lh,t,{size,mono:true,col:c})});
  return {svg:s,h:32+rows.length*lh};
}
/* 把要算哈希的字节一格一格画出来：头部灰色，内容前景色 */
function byteStrip(text,{W=480,cell=33,max=40}={}){
  const body=ENC.encode(text),head=ENC.encode('blob '+body.length+'\0'),all=[...head,...body],per=Math.max(4,Math.floor((W-4)/(cell+1)));
  const show=all.slice(0,max);let s='';
  const chars=[];{let i=0;for(const ch of 'blob '+body.length+'\0'+text){const n=ENC.encode(ch).length;for(let k=0;k<n;k++)chars[i++]=k===0?ch:'·'}}
  show.forEach((b,i)=>{const x=2+(i%per)*(cell+1),y=2+Math.floor(i/per)*56,c=chars[i],g=c==='\n'?'\\n':c==='\0'?'\\0':c===' '?'␣':c;const isB=i>=head.length;
    s+=rc(x,y,cell-1,48,{stroke:isB?'fg':'line',sw:isB?1.8:1.4,rx:4})+tx(x+(cell-1)/2,y+20,g,{size:16,anchor:'middle',mono:true,col:isB?'fg':'muted',weight:600})+tx(x+(cell-1)/2,y+40,b.toString(16).padStart(2,'0'),{size:13,anchor:'middle',mono:true,col:'muted'})});
  const rows=Math.ceil(show.length/per);
  return {svg:s,h:rows*56,more:all.length-show.length,headLen:head.length,bodyLen:body.length};
}
