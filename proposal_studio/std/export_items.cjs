// HTML 쪽 → 도형·표·글 목록(JSON) + 배경 조각 그림. node ex.cjs <html> <outdir> <from> <to>
const {chromium}=require('playwright'),fs=require('fs'),cr=require('crypto');
(async()=>{const [,,html,out,a,z]=process.argv;fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch(),p=await b.newPage({viewport:{width:794,height:1123},deviceScaleFactor:2});
await p.goto('file://'+html,{waitUntil:'networkidle'});await p.waitForSelector('body[data-ready="1"]',{state:'attached',timeout:90000});
await p.addStyleTag({content:'.__solo{visibility:visible!important;color:transparent!important}.__solo *{visibility:hidden!important}.__all,.__all *{visibility:visible!important}body.__h *{visibility:hidden}body.__h defs *,body.__h symbol,body.__h symbol *,body.__h pattern,body.__h pattern *{visibility:visible}body.__h{background:transparent!important}'});
const pg=await p.$$('.pg');
for(let n=+a;n<=Math.min(+z,pg.length);n++){await p.evaluate(n=>{document.querySelectorAll('.pg').forEach((g,i)=>{g.style.position=i===n-1?'relative':'absolute';g.style.left=i===n-1?'0':'-6000px';g.style.top='0'});scrollTo(0,0)},n);
 const items=await pg[n-1].evaluate((P,N)=>{
  const o=P.getBoundingClientRect(),out=[],late=[];let id=0;
  const C=c=>{const m=c.match(/[\d.]+/g);if(!m)return null;const a=m[3]===undefined?1:+m[3];if(!a)return null;const w=v=>Math.round(+v*a+255*(1-a));return[w(m[0]),w(m[1]),w(m[2])]};
  const R=r=>[r.left-o.left,r.top-o.top,r.width,r.height];
  const zoom=e=>e.currentCSSZoom||1;
  const mark=(e,all)=>{const k='x'+N+'_'+(id++);e.dataset.x=((e.dataset.x||'')+' '+k).trim();return{t:'img',k,all,r:R(e.getBoundingClientRect())}};
  const pv=(e,q)=>{const s=getComputedStyle(e,q);if(s.content==='none'||s.content==='normal')return 0;const tx=s.content.replace(/^"|"$/g,'');if(tx)return tx;return 1};
  const inl=e=>[...e.childNodes].every(c=>c.nodeType!==1||c.tagName==='BR'||(/^inline/.test(getComputedStyle(c).display)&&!c.querySelector('img,svg,table')&&!['IMG','svg'].includes(c.tagName)&&inl(c)));
  const runs=(e)=>{const ps=[[]];const w=(c,s)=>{for(const d of c.childNodes){if(d.nodeType===3){const pre=/pre/.test(getComputedStyle(c).whiteSpace);const t=pre?d.data:d.data.replace(/\s+/g,' ');if(t)t.split(pre?'\n':'\u0001').forEach((q,i)=>{if(i)ps.push([]);if(q)ps[ps.length-1].push({s:q,b:+s.fontWeight>=600,c:C(s.color),z:parseFloat(s.fontSize)*zoom(c),f:/Pen/.test(s.fontFamily.split(',')[0])?'pen':/Myeong/.test(s.fontFamily.split(',')[0])?'my':'go'})})}else if(d.tagName==='BR')ps.push([]);else if(d.nodeType===1&&getComputedStyle(d).display!=='none')w(d,getComputedStyle(d))}};w(e,getComputedStyle(e));
   for(const q of ps){if(q[0])q[0].s=q[0].s.replace(/^ /,'');if(q.length)q[q.length-1].s=q[q.length-1].s.replace(/ $/,'')}return ps};
  const text=(e)=>{const s=getComputedStyle(e),r=e.getBoundingClientRect(),g=document.createRange();g.selectNodeContents(e);const t=g.getBoundingClientRect();if(!t.width)return;const zz=zoom(e),pl=parseFloat(s.paddingLeft)*zz||0,pr=parseFloat(s.paddingRight)*zz||0;let al=s.textAlign;let x=r.left+pl,w=r.width-pl-pr;if(/flex/.test(s.display)){x=t.left;w=t.width;}
   const vert=/vertical/.test(s.writingMode);if(vert||(new DOMMatrix(s.transform).b)){out.push(mark(e,1));return}
   const LH=(parseFloat(s.lineHeight)||parseFloat(s.fontSize)*1.35)*zz,nl=Math.max(1,Math.round(t.height/LH)),of=(LH-(t.height-(nl-1)*LH))/2+.3*LH-.345*parseFloat(s.fontSize)*zz;if(/Pen/.test(s.fontFamily.split(',')[0])){out.push(mark(e,1));return}out.push({t:'tx',r:[x-o.left,t.top-o.top-of,w,nl*LH],p:runs(e),a:al,l:LH,one:t.height<(parseFloat(s.lineHeight)||20)*zz*1.4,nw:s.whiteSpace==='nowrap'})};
  const box=(e,s)=>{const r=e.getBoundingClientRect(),z=zoom(e),bg=C(s.backgroundColor);const B=['Top','Right','Bottom','Left'].map(k=>[parseFloat(s['border'+k+'Width'])*z,C(s['border'+k+'Color']),s['border'+k+'Style']]).map(v=>v[2]==='none'||!v[0]?null:v);
   const same=B.every(v=>v&&B[0]&&v[0]===B[0][0]&&String(v[1])===String(B[0][1]));if(!bg&&!B.some(Boolean))return;
   const rad=Math.min(parseFloat(s.borderTopLeftRadius)*(/%/.test(s.borderTopLeftRadius)?r.width/100:z)||0,r.width/2,r.height/2);
   out.push({t:'box',r:R(r),f:bg,ln:same?B[0]:null,rad});if(!same){const [T,Rr,Bo,L]=B,q=R(r);if(T)out.push({t:'ln',p:[q[0],q[1],q[0]+q[2],q[1]],w:T[0],c:T[1],d:T[2]});if(Bo)out.push({t:'ln',p:[q[0],q[1]+q[3],q[0]+q[2],q[1]+q[3]],w:Bo[0],c:Bo[1],d:Bo[2]});if(L)out.push({t:'ln',p:[q[0],q[1],q[0],q[1]+q[3]],w:L[0],c:L[1],d:L[2]});if(Rr)out.push({t:'ln',p:[q[0]+q[2],q[1],q[0]+q[2],q[1]+q[3]],w:Rr[0],c:Rr[1],d:Rr[2]})}};
  const paint=(svg,v,op)=>{if(!v||v==='none')return null;const m=v.match(/url\("?#([^")]+)/);if(m){const g=document.getElementById(m[1]);const st=g&&g.querySelectorAll('stop');if(!st||!st.length)return null;return C(getComputedStyle(st[st.length>>1]).stopColor)}const c=C(v);return c&&op<1?c.map(q=>Math.round(q*op+255*(1-op))):c};
  const svgw=(svg)=>{const all=svg.querySelectorAll('rect,circle,ellipse,path,polygon,polyline,line,text,image');
   for(const e of all){if(e.closest('defs,symbol,clipPath,marker'))continue;const s=getComputedStyle(e);if(s.visibility==='hidden')continue;let op=1;for(let q=e;q&&q!==svg.parentNode;q=q.parentNode)op*=+getComputedStyle(q).opacity;const M=e.getScreenCTM(),sc=Math.hypot(M.a,M.b),bb=e.getBoundingClientRect();
    if(e.tagName==='image'){out.push(mark(e,1));continue}
    if(e.tagName==='text'){if(Math.abs(M.b)>.02){out.push({t:'stx',rot:Math.atan2(M.b,M.a)*180/Math.PI,r:R(bb),p:[[{s:e.textContent,b:+s.fontWeight>=600,c:paint(svg,s.fill,op),z:parseFloat(s.fontSize)*sc,f:'go'}]],a:'center'});continue}
     const ps=[[]];for(const d of e.childNodes){const ds=d.nodeType===1?getComputedStyle(d):s;ps[0].push({s:d.textContent,b:+ds.fontWeight>=600,c:paint(svg,ds.fill,op),z:parseFloat(ds.fontSize)*sc,f:'go'})}
     out.push({t:'stx',r:R(bb),p:ps,a:s.textAnchor==='middle'?'center':s.textAnchor==='end'?'right':'left'});continue}
    const f=paint(svg,s.fill,op*(+s.fillOpacity)),st=paint(svg,s.stroke,op*(+s.strokeOpacity)),w=st?parseFloat(s.strokeWidth)*sc:0;if(!f&&!st)continue;const da=s.strokeDasharray!=='none';
    if(e.tagName==='rect'&&Math.abs(M.b)<.01){const q=e.getBBox(),A=new DOMPoint(q.x,q.y).matrixTransform(M);out.push({t:'box',r:[A.x-o.left,A.y-o.top,q.width*M.a,q.height*M.d],f,ln:w?[w,st,da?'dashed':'solid']:null,rad:Math.min((e.rx.baseVal.value||0)*sc,q.width*sc/2,q.height*sc/2)});continue}
    if(/circle|ellipse/.test(e.tagName)&&!da){const q=e.getBBox(),A=new DOMPoint(q.x,q.y).matrixTransform(M);out.push({t:'el',r:[A.x-o.left,A.y-o.top,q.width*sc,q.height*sc],f,ln:w?[w,st,'solid']:null});continue}
    if(/circle/.test(e.tagName)&&da){const m=mark(e,1),q=w/2+1;m.r=[m.r[0]-q,m.r[1]-q,m.r[2]+2*q,m.r[3]+2*q];out.push(m);continue}
    let subs;if(e.tagName==='path'){subs=(e.getAttribute('d')||'').split(/(?=M)/).filter(x=>x.trim());if((e.getAttribute('d')||'').match(/m/))subs=[e.getAttribute('d')]}else subs=[null];
    const polys=[];for(const d of subs){let g=e;if(d&&subs.length>1){g=e.cloneNode();g.setAttribute('d',d);e.parentNode.appendChild(g)}const L=g.getTotalLength();const curved=!d||/[CcQqSsTtAa]/.test(d);let pts=[];
      if(e.tagName==='polygon'||e.tagName==='polyline')pts=[...e.points].map(q=>[q.x,q.y]);else if(e.tagName==='line')pts=[[e.x1.baseVal.value,e.y1.baseVal.value],[e.x2.baseVal.value,e.y2.baseVal.value]];
      else if(!curved){let x=0,y=0,sx=0,sy=0;for(const m of d.matchAll(/([MLHVZmlhvz])([^MLHVZmlhvz]*)/g)){const v=(m[2].match(/-?\d*\.?\d+(?:e-?\d+)?/g)||[]).map(Number),c=m[1],rel=c===c.toLowerCase();if(/z/i.test(c)){pts.push([sx,sy]);x=sx;y=sy;continue}const st=/[hv]/i.test(c)?1:2;for(let i=0;i<v.length;i+=st){if(/h/i.test(c))x=rel?x+v[i]:v[i];else if(/v/i.test(c))y=rel?y+v[i]:v[i];else{x=rel?x+v[i]:v[i];y=rel?y+v[i+1]:v[i+1]}if(/m/i.test(c)&&!i){sx=x;sy=y}pts.push([x,y])}}}
      else{const N=Math.min(90,Math.max(14,Math.round(L/4)));for(let i=0;i<=N;i++){const q=g.getPointAtLength(L*i/N);pts.push([q.x,q.y])}}
      if(g!==e)g.remove();polys.push({pts:pts.map(q=>{const A=new DOMPoint(...q).matrixTransform(M);return[A.x-o.left,A.y-o.top]}),cl:/z\s*$/i.test(d||'')||e.tagName==='polygon'})}
    out.push({t:'fr',g:polys,f,ln:w?[w,st,da?'dashed':'solid']:null})}};
  const plain=(tb)=>!tb.querySelector('table,img,svg')&&![...tb.querySelectorAll('td *')].some(e=>{const s=getComputedStyle(e);return s.clipPath!=='none'||C(s.backgroundColor)||s.position==='absolute'||(getComputedStyle(e,'::after').content!=='none')});
  const table=(tb)=>{const rows=[...tb.rows];const xs=new Set,ys=new Set,cs=[];for(const c of tb.querySelectorAll('td,th')){const r=R(c.getBoundingClientRect());xs.add(Math.round(r[0]));xs.add(Math.round(r[0]+r[2]));ys.add(Math.round(r[1]));ys.add(Math.round(r[1]+r[3]))}
   const un=s=>[...s].sort((a,b)=>a-b).filter((v,i,A)=>!i||v-A[i-1]>2);const X=un(xs),Y=un(ys),ix=(A,v)=>A.reduce((m,q,i)=>Math.abs(q-v)<Math.abs(A[m]-v)?i:m,0);
   for(const c of tb.querySelectorAll('td,th')){const s=getComputedStyle(c),r=R(c.getBoundingClientRect());let ps=[];const rec=e=>{if(inl(e)){const q=runs(e).filter((v,i,A)=>v.length||A.length>1);const bf=e.tagName==='LI'?pv(e,'::before'):0;if(typeof bf==='string'&&q[0])q[0].unshift({s:bf+' ',b:false,c:q[0][0]?q[0][0].c:[0,0,0],z:q[0][0]?q[0][0].z:12,f:'go'});ps.push(...q)}else for(const d of e.childNodes)if(d.nodeType===1)rec(d);else if(d.data.trim())ps.push([{s:d.data.trim(),b:+s.fontWeight>=600,c:C(s.color),z:parseFloat(s.fontSize)*zoom(c),f:'go'}])};rec(c);
     let bg=C(s.backgroundColor)||C(getComputedStyle(c.parentNode).backgroundColor);cs.push({x0:ix(X,r[0]),x1:ix(X,r[0]+r[2]),y0:ix(Y,r[1]),y1:ix(Y,r[1]+r[3]),bg,p:ps,a:s.textAlign,l:(parseFloat(s.lineHeight)||0)*zoom(c),bc:C(s.borderBottomColor)||[150,150,150],va:s.verticalAlign,pl:parseFloat(s.paddingLeft)*zoom(c)})}
   out.push({t:'tbl',X,Y,cs})};
  const walk=(e)=>{const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden')return;const tag=e.tagName;if(/SCRIPT|STYLE/.test(tag))return;
   if(tag==='svg'){if(e.closest('.in')&&!e.closest('.ribbon'))svgw(e);else out.push(mark(e,1));return}
   if(tag==='IMG'){out.push(mark(e,1));return}
   if(s.transform!=='none'&&e.classList.contains('stamp')){late.push(mark(e,1));return}
   if(tag==='TABLE'&&plain(e)){table(e);return}
   if(e!==P){const bf=pv(e,'::before'),af=pv(e,'::after');if(bf===1||af===1||s.clipPath!=='none'||(!e.textContent.trim()&&/^matrix/.test(s.transform)&&Math.abs(+s.transform.slice(7).split(',')[1])>.01)||/gradient|url/.test(s.backgroundImage)){const r=e.getBoundingClientRect();const m=mark(e,0);m.r=[r.left-o.left-14,r.top-o.top-14,r.width+28,r.height+28];m.pad=1;out.push(m)}else box(e,s);
     if(typeof bf==='string'&&bf.length<4){const r=e.getBoundingClientRect(),z=zoom(e);out.push({t:'tx',r:[r.left-o.left,r.top-o.top+parseFloat(s.paddingTop)*z,30,parseFloat(s.lineHeight)*z||18],p:[[{s:bf,b:false,c:C(getComputedStyle(e,'::before').color)||[0,0,0],z:parseFloat(s.fontSize)*z,f:'go'}]],a:'left',l:parseFloat(s.lineHeight)*z||18,one:1})}}
   else if(/gradient|url/.test(s.backgroundImage)){out.push(mark(e,0))}else{const c=C(s.backgroundColor);if(c&&String(c)!=='255,255,255')out.push({t:'box',r:R(o),f:c,rad:0})}
   if(e.textContent.trim()&&inl(e)&&[...e.childNodes].some(c=>c.nodeType===3&&c.data.trim()||c.nodeType===1&&c.textContent.trim())){for(const c of e.querySelectorAll('*'))if(C(getComputedStyle(c).backgroundColor))box(c,getComputedStyle(c));text(e);return}
   let gr=[];const flush=()=>{if(gr.some(c=>c.textContent.trim())){const g=document.createRange();g.setStartBefore(gr[0]);g.setEndAfter(gr[gr.length-1]);const t=g.getBoundingClientRect(),z=zoom(e),er=e.getBoundingClientRect(),LH=(parseFloat(s.lineHeight)||parseFloat(s.fontSize)*1.35)*z;const f=document.createElement('span');gr.forEach(c=>f.appendChild(c.cloneNode(true)));gr[0].parentNode.insertBefore(f,gr[0]);const ps=runs(f);f.remove();while(ps.length&&!ps[ps.length-1].length)ps.pop();const nl=Math.max(1,Math.round(t.height/LH)),fx=/flex/.test(s.display),pl=parseFloat(s.paddingLeft)*z||0,pr=parseFloat(s.paddingRight)*z||0;const x=fx?t.left:er.left+pl,w=fx?t.width:er.width-pl-pr;out.push({t:'tx',r:[x-o.left,t.top-o.top-(LH-(t.height-(nl-1)*LH))/2-.3*LH+.345*parseFloat(s.fontSize)*z,w,nl*LH],p:ps,a:fx?'left':s.textAlign,l:LH,one:nl===1})}gr=[]};
   for(const c of [...e.childNodes]){const il=c.nodeType===3||(c.nodeType===1&&(c.tagName==='BR'||(getComputedStyle(c).display==='inline'&&getComputedStyle(c).position==='static'&&inl(c)&&c.tagName!=='IMG'&&c.tagName!=='svg')));if(il&&!/flex|grid/.test(s.display))gr.push(c);else{flush();if(c.nodeType===1)walk(c);else if(c.nodeType===3&&c.data.trim()){gr=[c];flush()}}}flush()};
  walk(P);return out.concat(late)},n);
 const bb=await pg[n-1].boundingBox();
 for(const it of items)if(it.t==='img'){const el=await pg[n-1].$(`[data-x~="${it.k}"]`);const r=it.r;if(r[2]<1||r[3]<1){it.f=null;continue}
  await p.evaluate(([k,all])=>{document.body.classList.add('__h');document.querySelector(`[data-x~="${k}"]`).classList.add(all?'__all':'__solo')},[it.k,it.all]);
  const x=Math.max(0,r[0]),y=Math.max(0,r[1]),w=Math.min(794,r[0]+r[2])-x,h=Math.min(1123,r[1]+r[3])-y;it.r=[x,y,w,h];
  const buf=await p.screenshot({clip:{x:bb.x+x,y:bb.y+y,width:Math.max(1,w),height:Math.max(1,h)},omitBackground:true,fullPage:true});
  const f=cr.createHash('md5').update(buf).digest('hex').slice(0,16)+'.png';fs.writeFileSync(out+'/'+f,buf);it.f=f;
  await p.evaluate(([k])=>{document.body.classList.remove('__h');document.querySelector(`[data-x~="${k}"]`).classList.remove('__all','__solo')},[it.k])}
 fs.writeFileSync(`${out}/${String(n).padStart(3,'0')}.json`,JSON.stringify(items))}
await b.close()})()
